"""Read-only, dependency-aware dispatch queue for a maintainer-approved plan."""
import argparse
import json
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
    if not isinstance(plan, dict) or set(plan) != {'baseline', 'epochs', 'reserve'}:
        raise ValueError('plan must contain baseline, epochs and reserve')
    waves, reserve = plan['epochs'], plan['reserve']
    if not isinstance(waves, list) or not waves or not isinstance(reserve, list):
        raise ValueError('expected nonempty epoch list and reserve list')
    for wave in waves:
        if (not isinstance(wave, dict) or set(wave) != {'goal', 'tasks'}
                or not isinstance(wave['goal'], str) or not wave['goal'].strip()
                or not isinstance(wave['tasks'], list) or not wave['tasks']):
            raise ValueError('epoch must have a goal and nonempty task list')
    planned = [key for wave in waves for key in wave['tasks']] + reserve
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
    if baseline != {need for key in planned for need in tasks[key].needs if need not in seen}:
        raise ValueError('baseline must list exactly the external prerequisites')
    return plan


def dispatch(plan, tasks):
    """Use merged task states only; a hold never satisfies a dependency."""
    eligible = lambda key: tasks[key].ready(tasks) or tasks[key].state == 'active'
    for i, wave in enumerate(plan['epochs'], 1):
        if any(eligible(key) for key in wave['tasks']):
            return i, [key for key in wave['tasks'] if eligible(key)], [
                key for key in plan['reserve'] if eligible(key)]
    return None, [], [key for key in plan['reserve'] if eligible(key)]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('--check', action='store_true', help='validate plan only')
    args = parser.parse_args(argv)
    try:
        tasks = read_tasks()
        plan = read_plan(args.plan, tasks)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if args.check:
        print('Valid epoch plan')
        return
    index, current, reserve = dispatch(plan, tasks)
    if index is not None:
        print(f"Epoch {index}: {plan['epochs'][index-1]['goal']}")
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
    for key in [key for wave in plan['epochs'] for key in wave['tasks']] + plan['reserve']:
        task = tasks[key]
        if task.state == 'hold' or (task.state == 'open' and task.blocked_by(tasks)):
            print(f'Hold/pending dependency {key}: {", ".join(task.blocked_by(tasks)) or "hold"}')
    if not current and not reserve:
        print('No approved dispatch. Stop or obtain senior replanning.')


if __name__ == '__main__':
    main()
