import unittest
from dataclasses import replace
from pathlib import Path

from epochs import dispatch, read_plan
from roadmap import read_tasks

PLAN = Path(__file__).resolve().parents[1] / 'docs/sprints/sprint-3.json'


class Sprint3PlanTests(unittest.TestCase):
    def setUp(self):
        self.tasks = read_tasks()
        self.plan = read_plan(PLAN, self.tasks)
        self.ranked = [key for wave in self.plan['epochs'] for key in wave['tasks']]
        self.reserve = self.plan['reserve']
        for key in self.plan['baseline']:
            self.set_state(key, 'done')
        for key in self.ranked + self.reserve:
            self.set_state(key, 'open')

    def set_state(self, key, state):
        self.tasks[key] = replace(self.tasks[key], state=state)

    def test_finite_plan_release(self):
        self.assertEqual(len(self.ranked), 33)
        self.assertEqual(len(self.reserve), 3)
        self.assertEqual(dispatch(self.plan, self.tasks),
                         (1, ['V2.1', 'C4.6', 'E3.1'], self.reserve))
        for i, wave in enumerate(self.plan['epochs'], 1):
            index, ranked, reserve = dispatch(self.plan, self.tasks)
            self.assertEqual((index, ranked), (i, wave['tasks']))
            self.assertEqual(reserve, self.reserve)
            for key in ranked:
                self.assertTrue(self.tasks[key].ready(self.tasks))
                self.set_state(key, 'done')
        self.assertEqual(dispatch(self.plan, self.tasks), (None, [], self.reserve))
        for key in self.reserve:
            self.set_state(key, 'done')
        self.assertEqual(dispatch(self.plan, self.tasks), (None, [], []))

    def test_unavailable_candidate_does_not_unlock_dependent_recovery(self):
        parked = {'R2.2', 'I3.1'}
        completed = set()
        while True:
            index, ranked, reserve = dispatch(self.plan, self.tasks)
            if not ranked and not reserve:
                break
            for key in ranked + reserve:
                self.assertTrue(self.tasks[key].ready(self.tasks))
                if key in parked:
                    self.set_state(key, 'hold')
                else:
                    completed.add(key)
                    self.set_state(key, 'done')
        self.assertTrue({'C4.4', 'V2.3', 'V2.4', 'B2.3', 'I3.3'} <= completed)
        self.assertTrue({'R2.1', 'I2.2'} <= completed)
        self.assertEqual(set(self.ranked + self.reserve) - completed,
                         {'R2.2', 'R3.1', 'R3.2', 'I3.1', 'I3.4', 'I3.2'})
        for key in ['R3.1', 'R3.2', 'I3.4', 'I3.2']:
            self.assertTrue(self.tasks[key].blocked_by(self.tasks))

    def test_physical_work_not_in_offline_plan(self):
        physical = {'D2.1', 'D2.2', 'D3.1', 'D3.2', 'D3.3', 'D3.4',
                    'E2.2', 'E3.2', 'L3.2', 'L3.3', 'H2.2', 'H3.1', 'H3.2',
                    'B3.1', 'B3.2', 'V2.2', 'V3.1', 'V3.2'}
        self.assertFalse(physical & set(self.ranked + self.reserve))
        self.assertIn('E2.2', self.tasks['B3.1'].needs)
        self.assertIn('D2.1', self.tasks['L3.2'].needs)
        self.assertIn('L3.3', self.tasks['V2.2'].needs)
        self.assertIn('H2.2', self.tasks['V2.2'].needs)
