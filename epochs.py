"""Read-only, dependency-aware dispatch queue for a maintainer-approved plan."""
import argparse
import json
import re
from pathlib import Path

from roadmap import read_tasks


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f'duplicate plan key: {key}')
        obj[key] = value
    return obj


def read_plan(path, tasks):
    plan = json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=unique_object)
    basic = {'baseline', 'epochs', 'reserve'}
    completion = {'completed_before', 'completion_epochs', 'resource_gates'}
    if not isinstance(plan, dict) or set(plan) not in (basic, basic | completion):
        raise ValueError('plan must contain baseline, epochs and reserve, optionally the complete completion plan')
    waves, reserve = plan['epochs'], plan['reserve']
    tail = plan.get('completion_epochs', [])
    if (not isinstance(waves, list) or not waves or not isinstance(reserve, list)
            or not isinstance(tail, list) or ('completion_epochs' in plan and not tail)):
        raise ValueError('expected nonempty epoch list and reserve list; completion tail must be nonempty if supplied')
    for wave in waves + tail:
        if (not isinstance(wave, dict) or set(wave) != {'goal', 'tasks'}
                or not isinstance(wave['goal'], str) or not wave['goal'].strip()
                or not isinstance(wave['tasks'], list) or not wave['tasks']):
            raise ValueError('epoch must have a goal and nonempty task list')
    planned = [key for wave in waves + tail for key in wave['tasks']] + reserve
    if any(not isinstance(key, str) for key in planned):
        raise ValueError('task list must contain IDs')
    seen = set()
    raw_baseline = plan['baseline']
    if (not isinstance(raw_baseline, list)
            or any(not isinstance(key, str) or key not in tasks or key in planned for key in raw_baseline)
            or len(set(raw_baseline)) != len(raw_baseline)):
        raise ValueError('invalid external prerequisite baseline')
    baseline = set(raw_baseline)
    prior = baseline.copy()

    def validate(keys, permitted):
        for key in keys:
            if key not in tasks or key in seen:
                raise ValueError(f'unknown or repeated task: {key}')
            if missing := set(tasks[key].needs) - permitted:
                raise ValueError(f'{key} unplanned or non-prior dependencies: {sorted(missing)}')
            seen.add(key)

    for wave in waves:
        validate(wave['tasks'], prior)
        prior.update(wave['tasks'])
    validate(reserve, baseline)
    prior.update(reserve)
    for wave in tail:
        validate(wave['tasks'], prior)
        prior.update(wave['tasks'])
    if tail:
        tail_ids = {key for wave in tail for key in wave['tasks']}
        gates = plan['resource_gates']
        if (not isinstance(gates, dict)
                or any(key not in tail_ids or not isinstance(reason, str) or not reason.strip()
                       for key, reason in gates.items())):
            raise ValueError('resource gates must be nonempty reasons for completion-tail tasks')
        completed = plan['completed_before']
        if (not isinstance(completed, list)
                or any(not isinstance(key, str) or key not in tasks or key in seen for key in completed)
                or len(set(completed)) != len(completed)
                or set(completed) | seen != set(tasks)):
            raise ValueError('completion scope must cover every task exactly once, including the prior completed snapshot')
    if baseline != {need for key in planned for need in tasks[key].needs if need not in seen}:
        raise ValueError('baseline must list exactly the external prerequisites')
    return plan


def dispatch(plan, tasks, confirmed_resources=()):
    """Use merged states and explicit gate confirmation; never treat a hold as done."""
    gates = plan.get('resource_gates', {})
    confirmed = set(confirmed_resources)
    if confirmed - gates.keys():
        raise ValueError(f'unknown resource confirmation: {sorted(confirmed - gates.keys())}')

    def eligible(key):
        return (tasks[key].state == 'active'
                or (tasks[key].ready(tasks) and (key not in gates or key in confirmed)))

    reserve = [key for key in plan['reserve'] if eligible(key)]
    for i, wave in enumerate(plan['epochs'], 1):
        if any(eligible(key) for key in wave['tasks']):
            return i, [key for key in wave['tasks'] if eligible(key)], reserve
    if reserve:
        return None, [], reserve
    for i, wave in enumerate(plan.get('completion_epochs', []), len(plan['epochs']) + 1):
        if any(eligible(key) for key in wave['tasks']):
            return i, [key for key in wave['tasks'] if eligible(key)], []
    return None, [], []


def resource_confirmations(values, gates):
    """Check link syntax, not remote evidence. The supervisor must verify actual availability."""
    confirmed = set()
    for value in values:
        key, sep, url = value.partition('=')
        if (not sep or key not in gates or key in confirmed
                or not re.fullmatch(r'https://github\.com/vv111y/OTP/(issues|pull)/[1-9][0-9]*(?:#[-a-zA-Z0-9_]+)?', url)):
            raise ValueError('resource confirmation must be a unique gated TASK=https://github.com/vv111y/OTP/issues/NUMBER (or pull/NUMBER)')
        confirmed.add(key)
    return confirmed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('--check', action='store_true', help='validate plan only')
    parser.add_argument('--confirm-resource', action='append', default=[], metavar='TASK=ISSUE_URL',
                        help='supervisor-confirmed resource evidence already verified on GitHub; does not validate evidence remotely')
    args = parser.parse_args(argv)
    try:
        tasks = read_tasks()
        plan = read_plan(args.plan, tasks)
        gates = plan.get('resource_gates', {})
        confirmed = resource_confirmations(args.confirm_resource, gates)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if args.check:
        print('Valid epoch plan')
        return
    index, current, reserve = dispatch(plan, tasks, confirmed)
    waves = plan['epochs'] + plan.get('completion_epochs', [])
    if index is not None:
        print(f"Epoch {index}: {waves[index-1]['goal']}")
    else:
        print('No eligible epoch; reserve only if listed below')
    for label, keys in [('Epoch', current), ('Reserve', reserve)]:
        for key in keys:
            task = tasks[key]
            state = 'ready' if task.ready(tasks) else task.state
            print(f'{label} {key} ({state})  {task.output}  {task.check}')
    for key, task in tasks.items():
        if task.state == 'active' and key not in current and key not in reserve:
            print(f'Other active {key}: check ownership and supervisor capacity')
    for key in plan.get('completed_before', []):
        if tasks[key].state != 'done':
            print(f'Prior completed task reopened {key}: senior review required; not automatically assigned')
    for key in [key for wave in waves for key in wave['tasks']] + plan['reserve']:
        task = tasks[key]
        if task.state == 'hold' or (task.state == 'open' and task.blocked_by(tasks)):
            print(f'Hold/pending dependency {key}: {", ".join(task.blocked_by(tasks)) or "hold"}')
        if key in gates and key not in confirmed and task.state != 'done':
            print(f'Resource confirmation required {key}: {gates[key]}')
    if not current and not reserve:
        print('No approved dispatch. Stop or obtain senior replanning.')


if __name__ == '__main__':
    main()
