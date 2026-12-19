import unittest
from dataclasses import replace
from unittest.mock import patch

from experiments.communications.relay import Transit, profile_first_day, run_trial
from experiments.endpoints.markers import matches, trial


class MarkerTests(unittest.TestCase):
    def test_control_restart_and_replay(self):
        for suffix in (6401, 7):
            result = trial(suffix)
            self.assertTrue(result.control_detected)
            self.assertEqual((result.records_checked, result.decisions), (4, ('accepted', 'replay')))
            self.assertEqual((result.marker_hits, result.stale_control_hits), ((), ()))
            self.assertEqual(result.outcome, 'marker unseen in captured bytes')
            for changes in (dict(control_detected=False), dict(records_checked=0),
                            dict(decisions=('replay', 'replay')),
                            dict(stale_control_hits=((0, 'diagnostic', 1),))):
                self.assertEqual(replace(result, **changes).outcome, 'inconclusive')

    def test_unavailable_observation_and_bad_inputs(self):
        with patch('experiments.endpoints.markers.Relay.release_through', return_value=()):
            with self.assertRaises(RuntimeError):
                trial(9)
        for suffix in (True, -1, 10000):
            with self.assertRaises(ValueError):
                trial(suffix)
        with self.assertRaises(ValueError):
            matches('', (), (), b'')

    def test_marker_in_each_surface_and_actual_reordered_trace(self):
        profile, _ = profile_first_day('personal')
        marker = 'dummy✓3412'
        trace = run_trial(profile, ((0, marker), (1, 'other')), ((2, 3), (1,)),
                          attempts=2, context=bytes(range(16)))
        self.assertEqual([event.ingress for event in trace.outgoing], [1, 0, 0])
        self.assertEqual([d.decision.display for d in trace.local],
                         [('A', 'other'), ('A', marker), None])
        self.assertEqual(matches(marker, trace.incoming, trace.outgoing, b'clean'), ())
        leaked = Transit(4, 2, b'prefix' + marker.encode())
        self.assertEqual(matches(marker, trace.incoming + (leaked,), (leaked,), b'log=' + marker.encode()),
                         (('ingress', 2), ('release', 0), ('diagnostic', 4)))
