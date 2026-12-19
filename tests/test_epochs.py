import io
import json
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from epochs import dispatch, main, read_plan
from roadmap import Task, read_tasks

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / 'docs/sprints/sprint-2.json'


class EpochTests(unittest.TestCase):
    def setUp(self):
        needs = {'A2.1': (), 'A2.2': ('A2.1',), 'B2.2': (), 'D1.2': (), 'C2.1': ('A2.2',),
                 'F3.1': (), 'E1.2': (), 'C2.2': ('C2.1',), 'A3.1': ('A2.2', 'F3.1'),
                 'C4.1': (), 'A3.2': ('A3.1',), 'E2.1': ('E1.2',), 'C4.5': ('C4.1',),
                 'C2.3': ('C2.2', 'A3.2'), 'C4.2': ('C4.5', 'C2.1'), 'I2.1': (),
                 'R1.2': (), 'F2.2': (), 'C4.3': ('C4.2',)}
        self.tasks = {key: Task(key, 'open', deps, key + '.py', 'check', '', '', '')
                      for key, deps in needs.items()}
        self.set_states(A2_1='done')
        self.plan = {'baseline': ['A2.1'], 'epochs': [{'goal': 'Test', 'tasks': ids} for ids in [
            ['A2.2', 'B2.2', 'D1.2'], ['C2.1', 'F3.1', 'E1.2'],
            ['C2.2', 'A3.1', 'C4.1'], ['A3.2', 'E2.1', 'C4.5'], ['C2.3', 'C4.2']]],
            'reserve': ['I2.1', 'R1.2', 'F2.2']}

    def set_states(self, **states):
        for key, state in states.items():
            key = key.replace('_', '.')
            self.tasks[key] = replace(self.tasks[key], state=state)

    def test_current_plan_valid(self):
        read_plan(PLAN, read_tasks())

    def test_rank_and_scope(self):
        self.assertEqual(dispatch(self.plan, self.tasks), (
            1, ['A2.2', 'B2.2', 'D1.2'], ['I2.1', 'R1.2', 'F2.2']))
        self.assertTrue(self.tasks['C4.1'].ready(self.tasks))
        self.assertNotIn('C4.1', dispatch(self.plan, self.tasks)[1])

    def test_no_early_release_and_parked_dependency(self):
        self.set_states(A2_2='active', B2_2='done', D1_2='done')
        self.assertEqual(dispatch(self.plan, self.tasks)[:2], (1, ['A2.2']))
        self.set_states(A2_2='hold')
        self.assertEqual(dispatch(self.plan, self.tasks)[:2], (2, ['F3.1', 'E1.2']))
        self.set_states(F3_1='done', E1_2='done')
        self.assertEqual(dispatch(self.plan, self.tasks)[:2], (3, ['C4.1']))
        self.assertFalse(self.tasks['C2.1'].ready(self.tasks))

    def test_reopened_external_prerequisite(self):
        with TemporaryDirectory() as d:
            file = Path(d) / 'plan.json'
            file.write_text(json.dumps(self.plan), encoding='utf-8')
            self.set_states(A2_1='hold')
            plan = read_plan(file, self.tasks)
            self.assertEqual(dispatch(plan, self.tasks)[:2], (1, ['B2.2', 'D1.2']))
            self.tasks['A2.2'] = replace(self.tasks['A2.2'], needs=('A2.1', 'R1.2'))
            with self.assertRaises(ValueError):
                read_plan(file, self.tasks)

    def test_reopened_wave_reports_other_active(self):
        self.set_states(A2_2='hold', B2_2='done', D1_2='done', F3_1='active')
        self.assertEqual(dispatch(self.plan, self.tasks)[0], 2)
        self.set_states(A2_2='open')
        self.assertEqual(dispatch(self.plan, self.tasks)[0], 1)
        with TemporaryDirectory() as d:
            file = Path(d) / 'plan.json'
            file.write_text(json.dumps(self.plan), encoding='utf-8')
            out = io.StringIO()
            with patch('epochs.read_tasks', return_value=self.tasks), redirect_stdout(out):
                main([str(file)])
            self.assertIn('Other active F3.1', out.getvalue())
            self.assertNotIn('Epoch F3.1 (ready)', out.getvalue())

    def test_duplicate_json_keys(self):
        with TemporaryDirectory() as d:
            file = Path(d) / 'plan.json'
            file.write_text(json.dumps(self.plan).replace('"baseline":', '"baseline": [], "baseline":', 1),
                            encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'duplicate plan key'):
                read_plan(file, self.tasks)

    def test_completion_and_reserve_only(self):
        approved = [key for wave in self.plan['epochs'] for key in wave['tasks']]
        for key in approved:
            self.tasks[key] = replace(self.tasks[key], state='done')
        self.assertEqual(dispatch(self.plan, self.tasks), (None, [], self.plan['reserve']))
        for key in self.plan['reserve']:
            self.tasks[key] = replace(self.tasks[key], state='done')
        self.assertEqual(dispatch(self.plan, self.tasks), (None, [], []))
        self.assertTrue(self.tasks['C4.3'].ready(self.tasks))

    def test_invalid_plans(self):
        def wave(*keys):
            return {'goal': 'Example', 'tasks': list(keys)}
        cases = [
            {'epochs': [wave('A9.99')], 'reserve': []},
            {'epochs': [wave('A2.2')], 'reserve': ['A2.2']},
            {'epochs': [wave('A2.2', 'C2.1')], 'reserve': []},
            {'epochs': [wave('C2.1'), wave('A2.2')], 'reserve': []},
            {'epochs': [wave('C2.1')], 'reserve': []},
            {'epochs': [wave('A2.2')], 'reserve': ['C2.1']},
            {'epochs': [wave()], 'reserve': []},
            {'epochs': [wave(1)], 'reserve': []},
            {'epochs': [], 'reserve': []},
            {'epochs': [wave('A2.2')], 'reserve': 'R1.2'},
            {'epochs': [wave('A2.2')]}
        ]
        with TemporaryDirectory() as d:
            file = Path(d) / 'plan.json'
            for bad in cases:
                with self.subTest(bad=bad):
                    file.write_text(json.dumps({'baseline': ['A2.1'] if 'A2.2' in str(bad) else [], **bad}), encoding='utf-8')
                    with self.assertRaises(ValueError):
                        read_plan(file, self.tasks)
            self.set_states(A2_2='done', C2_1='done')
            file.write_text(json.dumps({'baseline': ['A2.1'], **cases[2]}), encoding='utf-8')
            with self.assertRaises(ValueError):
                read_plan(file, self.tasks)
