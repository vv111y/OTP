import io
import json
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from epochs import dispatch, main, read_plan, resource_confirmations
from roadmap import read_tasks

PLAN = Path(__file__).resolve().parents[1] / 'docs/sprints/sprint-3.json'
RESOURCE_DEPENDENT = {'D2.1', 'D2.2', 'D3.1', 'D3.2', 'D3.3', 'D3.4',
                      'E2.2', 'E3.2', 'L3.2', 'L3.3', 'H2.2', 'H3.2',
                      'B3.1', 'B3.2', 'V2.2', 'V3.1', 'V3.2'}


class Sprint3PlanTests(unittest.TestCase):
    def setUp(self):
        self.tasks = read_tasks()
        self.plan = read_plan(PLAN, self.tasks)
        self.ranked = [key for wave in self.plan['epochs'] for key in wave['tasks']]
        self.reserve = self.plan['reserve']
        self.tail = [key for wave in self.plan['completion_epochs'] for key in wave['tasks']]
        self.all_ids = set(self.ranked + self.reserve + self.tail)
        self.gates = self.plan['resource_gates']
        for key in self.plan['completed_before']:
            self.set_state(key, 'done')
        for key in self.all_ids:
            self.set_state(key, 'open')

    def set_state(self, key, state):
        self.tasks[key] = replace(self.tasks[key], state=state)

    def finish_available(self, parked=(), confirmed=()):
        completed = set()
        while True:
            index, ranked, reserve = dispatch(self.plan, self.tasks, confirmed)
            if not ranked and not reserve:
                return completed
            for key in ranked + reserve:
                self.assertTrue(self.tasks[key].ready(self.tasks))
                if key in parked:
                    self.set_state(key, 'hold')
                else:
                    completed.add(key)
                    self.set_state(key, 'done')

    def test_finite_plan_release(self):
        self.assertEqual(len(self.all_ids), 56)
        self.assertEqual(len(self.plan['completed_before']), 42)
        self.assertEqual(set(self.tasks), self.all_ids | set(self.plan['completed_before']))
        self.assertEqual(len(self.ranked), 34)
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
        self.assertEqual(dispatch(self.plan, self.tasks), (9, ['B3.4'], []))
        self.set_state('B3.4', 'hold')
        self.assertEqual(dispatch(self.plan, self.tasks), (10, ['V3.3'], []))
        self.set_state('B3.4', 'done')
        self.assertEqual(dispatch(self.plan, self.tasks), (10, ['V3.3'], []))
        self.set_state('V3.3', 'done')
        self.assertEqual(dispatch(self.plan, self.tasks), (None, [], []))
        self.assertEqual({k for k in self.all_ids if self.tasks[k].state != 'done'}, RESOURCE_DEPENDENT)

    def test_candidate_rejection_does_not_unlock_recovery_and_hybrid(self):
        completed = self.finish_available(parked={'R2.2', 'I3.1'})
        self.assertTrue({'C4.4', 'V2.3', 'V2.4', 'B2.3', 'I3.3', 'H3.1', 'B3.4', 'V3.3'} <= completed)
        self.assertTrue({'R2.1', 'I2.2'} <= completed)
        self.assertEqual(len(completed), 33)
        self.assertEqual(self.all_ids - completed, RESOURCE_DEPENDENT | {
            'R2.2', 'R3.1', 'R3.2', 'I3.1', 'I3.4', 'I3.2'})
        for key in ['R3.1', 'R3.2', 'I3.4', 'I3.2']:
            self.assertTrue(self.tasks[key].blocked_by(self.tasks))

    def test_resource_confirmations_do_not_bypass_dependencies(self):
        completed = self.finish_available()
        self.assertEqual(len(completed), 39)
        self.assertTrue(self.tasks['D2.1'].ready(self.tasks))
        self.assertTrue(self.tasks['E2.2'].ready(self.tasks))
        self.assertEqual(dispatch(self.plan, self.tasks), (None, [], []))
        self.assertEqual(dispatch(self.plan, self.tasks, {'D2.2'}), (None, [], []))
        self.assertEqual(dispatch(self.plan, self.tasks, {'D2.1'}), (11, ['D2.1'], []))
        self.set_state('D2.1', 'hold')
        self.assertEqual(dispatch(self.plan, self.tasks, {'D2.1', 'D2.2', 'E2.2'}), (11, ['E2.2'], []))
        self.set_state('E2.2', 'done')
        # B3.1 needs measured inputs, not an invented extra resource authorization.
        self.assertEqual(dispatch(self.plan, self.tasks, {'D2.2'}), (12, ['B3.1'], []))
        self.assertFalse(self.tasks['D2.2'].ready(self.tasks))
        self.assertFalse(self.tasks['L3.2'].ready(self.tasks))

    def test_complete_scope_when_all_gates_verified(self):
        self.assertEqual(self.finish_available(confirmed=set(self.gates)), self.all_ids)
        self.assertEqual(dispatch(self.plan, self.tasks), (None, [], []))

    def test_reopened_and_active_gates_remain_visible(self):
        self.finish_available()
        self.set_state('D2.1', 'active')
        self.set_state('A3.2', 'hold')
        with redirect_stdout(io.StringIO()) as out, patch('epochs.read_tasks', return_value=self.tasks):
            main([str(PLAN)])
        self.assertIn('Epoch D2.1 (active)', out.getvalue())
        self.assertIn('Prior completed task reopened A3.2', out.getvalue())
        self.assertIn('Resource confirmation required D2.1', out.getvalue())
        self.assertNotIn('Epoch E2.2 (ready)', out.getvalue())

    def test_gate_links_and_plan_validation(self):
        link = 'D2.1=https://github.com/vv111y/OTP/issues/123'
        self.assertEqual(resource_confirmations([link], self.gates), {'D2.1'})
        for values in ([link, link], ['D2.1'], ['D2.1=https://example.com/1'],
                       ['B3.1=https://github.com/vv111y/OTP/issues/123']):
            with self.subTest(values=values), self.assertRaises(ValueError):
                resource_confirmations(values, self.gates)
        with self.assertRaises(ValueError):
            dispatch(self.plan, self.tasks, {'B3.1'})
        for update in ({'completed_before': self.plan['completed_before'][:-1]},
                       {'resource_gates': {'C4.6': 'wrong phase'}},
                       {'resource_gates': {'D2.1': ''}},
                       {'completion_epochs': self.plan['completion_epochs'][:-1]}):
            with self.subTest(update=update), TemporaryDirectory() as d:
                f = Path(d) / 'plan.json'
                f.write_text(json.dumps({**self.plan, **update}))
                with self.assertRaises(ValueError):
                    read_plan(f, self.tasks)

    def test_original_resource_acceptance_dependencies_preserved(self):
        self.assertIn('E2.2', self.tasks['B3.1'].needs)
        self.assertIn('D2.1', self.tasks['L3.2'].needs)
        self.assertIn('L3.3', self.tasks['V2.2'].needs)
        self.assertIn('H2.2', self.tasks['V2.2'].needs)
        self.assertTrue({'H2.2', 'E3.2'} <= set(self.tasks['H3.2'].needs))
        self.assertFalse({'H2.2', 'E3.2'} & set(self.tasks['H3.1'].needs))
        self.assertEqual(set(self.gates), {'D2.1', 'D2.2', 'E2.2', 'E3.2', 'L3.2',
                                            'H2.2', 'H3.2', 'V2.2', 'D3.2', 'D3.3',
                                            'D3.4', 'V3.1'})
        self.assertTrue(set(self.gates) <= RESOURCE_DEPENDENT)
