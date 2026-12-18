import argparse
import re
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

PROJECTS = Path(__file__).resolve().parent / 'docs' / 'projects'
HEADER = ['Task', 'State', 'Needs', 'Output', 'Acceptance check']
TASK_ID = re.compile(r'[A-Z][1-9][0-9]*\.[1-9][0-9]*')


@dataclass(frozen=True)
class Task:
    key: str
    state: str
    needs: tuple[str, ...]
    output: str
    check: str
    project: str
    milestone: str
    source: str

    def blocked_by(self, tasks):
        return [key for key in self.needs if tasks[key].state != 'done']

    def ready(self, tasks):
        return self.state == 'open' and not self.blocked_by(tasks)


def parse_project(path, tasks, projects, milestones):
    lines = path.read_text(encoding='utf-8').splitlines()
    project = milestone = ''
    rows = last_row = 0
    for number, raw in enumerate(lines, 1):
        line = raw.strip()
        source = f'docs/projects/{path.name}:{number}'
        if line.startswith('# '):
            match = re.fullmatch(r'# ([A-Z]) · (.+)', line)
            if not match or project or match[1] in projects:
                raise ValueError(f'{source} invalid or duplicate project heading')
            project = line[2:]
            projects.add(match[1])
        elif line.startswith('## '):
            match = re.fullmatch(r'## ([A-Z][1-9][0-9]*) · (.+)', line)
            if not project or not match or match[1][0] != project[0] or match[1] in milestones:
                raise ValueError(f'{source} invalid or duplicate milestone heading')
            if milestone and rows < 3:
                raise ValueError(f'{source} missing task table for {milestone}')
            milestone = line[3:]
            milestones.add(match[1])
            rows = 0
        elif '|' in line:
            cells = [cell.strip() for cell in line[1:-1].split('|')]
            if rows and number != last_row + 1:
                raise ValueError(f'{source} table interrupted in {milestone}')
            last_row = number
            if (not milestone or not line.startswith('|') or not line.endswith('|')
                    or len(cells) != len(HEADER) or not all(cells)):
                raise ValueError(f'{source} malformed table row')
            rows += 1
            if rows == 1:
                if cells != HEADER:
                    raise ValueError(f'{source} expected task table header')
                continue
            if rows == 2:
                if not all(re.fullmatch(r':?-+:?', cell) for cell in cells):
                    raise ValueError(f'{source} invalid table separator')
                continue
            key, state, raw_needs, output, check = cells
            if not TASK_ID.fullmatch(key) or key.partition('.')[0] != milestone.split()[0] or key in tasks:
                raise ValueError(f'{source} invalid or duplicate task {key}')
            if state not in ('open', 'active', 'done', 'hold'):
                raise ValueError(f'{source} invalid state {state}')
            needs = () if raw_needs == '-' else tuple(part.strip() for part in raw_needs.split(','))
            if len(set(needs)) != len(needs) or not all(map(TASK_ID.fullmatch, needs)):
                raise ValueError(f'{source} invalid dependencies for {key}')
            tasks[key] = Task(key, state, needs, output, check, project, milestone, source)
    if not milestone or rows < 3:
        raise ValueError(f'{path.name} missing milestone or task table')


def read_tasks(directory=PROJECTS):
    tasks, projects, milestones = {}, set(), set()
    for path in sorted(directory.glob('*.md')):
        parse_project(path, tasks, projects, milestones)
    if not tasks:
        raise ValueError('empty project registry')
    for task in tasks.values():
        for key in task.needs:
            if key not in tasks:
                raise ValueError(f'{task.source} {task.key} needs unknown task {key}')
    graph = TopologicalSorter({key: task.needs for key, task in tasks.items()})
    try:
        graph.prepare()
    except CycleError as exc:
        raise ValueError('dependency cycle ' + ' -> '.join(exc.args[1])) from exc
    for task in tasks.values():
        if task.state in ('active', 'done') and (blocked := task.blocked_by(tasks)):
            raise ValueError(f'{task.source} {task.key} requires unfinished {", ".join(blocked)}')
    return tasks


def main(argv=None, directory=PROJECTS):
    parser = argparse.ArgumentParser(description='Check the project roadmap or list ready work.')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='validate and print totals only')
    mode.add_argument('--ready', action='store_true', help='list unblocked open tasks (default)')
    mode.add_argument('task', nargs='?', help='show one task, e.g. L2.1')
    args = parser.parse_args(argv)
    try:
        tasks = read_tasks(directory)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if args.task is not None and args.task not in tasks:
        parser.error(f'unknown task {args.task}')
    ready = [t for t in tasks.values() if t.ready(tasks)]
    done = sum(t.state == 'done' for t in tasks.values())
    projects = len({t.project for t in tasks.values()})
    milestones = len({t.milestone for t in tasks.values()})
    print(f'{projects} projects, {milestones} milestones, {len(tasks)} tasks, {len(ready)} ready, {done} done')
    if args.task:
        task = tasks[args.task]
        status = 'ready' if task.ready(tasks) else task.state
        print(f'{task.project} / {task.milestone} / {task.key} ({status})')
        print(f'Source  {task.source}')
        print('Needs   ' + (', '.join(f'{k} ({tasks[k].state})' for k in task.needs) or 'none'))
        if blocked := task.blocked_by(tasks):
            print('Blocked by  ' + ', '.join(blocked))
        print(f'Output  {task.output}\nCheck   {task.check}')
    elif not args.check:
        for task in ready:
            print(f'{task.key}  {task.output}  {task.check}')


if __name__ == '__main__':
    main()
