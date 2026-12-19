import unittest

from experiments.entropy.health import HealthMonitor, Limits, feed_trace, toy_false_alarms


ALTERNATING = (0, 1) * 512


class TestEntropyHealth(unittest.TestCase):
    def test_startup_discard_and_continuous_window(self):
        monitor = HealthMonitor()
        monitor.begin("candidate")
        status = feed_trace(monitor, ALTERNATING[:-1])
        self.assertEqual((status.phase, status.startup_discarded, status.candidate_samples),
                         ("startup", 1023, 0))
        status = monitor.feed(ALTERNATING[-1])
        self.assertEqual((status.phase, status.startup_discarded, status.candidate_samples),
                         ("continuous", 1024, 0))
        status = feed_trace(monitor, ALTERNATING[:-1])
        self.assertEqual((status.pending_samples, status.candidate_samples), (1023, 0))
        status = monitor.feed(ALTERNATING[-1])
        self.assertEqual((status.pending_samples, status.candidate_samples), (0, 1024))
        self.assertEqual(status.tested, 2048)

    def test_repetition_cutoff_inclusive_and_startup_stuck(self):
        monitor = HealthMonitor()
        monitor.begin("stuck")
        self.assertEqual(feed_trace(monitor, (0,) * 20).phase, "startup")
        failed = monitor.feed(0)
        self.assertEqual((failed.phase, failed.tested, failed.reason, failed.candidate_samples),
                         ("quarantined", 21, "repetition", 0))
        with self.assertRaises(RuntimeError):
            monitor.feed(1)

    def test_repetition_persists_across_startup_boundary(self):
        monitor = HealthMonitor()
        monitor.begin("cross-boundary")
        startup = ALTERNATING[:1014] + (0,) + (1,) * 9
        self.assertEqual(len(startup), 1024)
        self.assertEqual(feed_trace(monitor, startup).phase, "continuous")
        self.assertEqual(feed_trace(monitor, (1,) * 11).phase, "continuous")
        failed = monitor.feed(1)
        self.assertEqual((failed.reason, failed.tested), ("repetition", 1036))
        self.assertEqual(monitor.quarantines[-1].unfinished_samples, 12)

    def test_proportion_inclusive_bias_without_long_run(self):
        monitor = HealthMonitor()
        monitor.begin("bias")
        feed_trace(monitor, ALTERNATING)
        self.assertEqual(feed_trace(monitor, (1, 1, 1, 0) * 196).phase, "continuous")
        failed = monitor.feed(1)
        self.assertEqual((failed.phase, failed.reason, failed.tested),
                         ("quarantined", "proportion", 1024 + 785))
        self.assertEqual(monitor.quarantines[-1].unfinished_samples, 785)
        self.assertEqual(failed.candidate_samples, 0)

    def test_first_symbol_is_anchor_and_windows_do_not_overlap(self):
        monitor = HealthMonitor(Limits(repetition=99, window=8, proportion=6))
        monitor.begin("anchored")
        # Seven ones would fail a majority-symbol test, but the anchor is zero.
        self.assertEqual(feed_trace(monitor, (0, 1, 1, 1, 1, 1, 1, 1)).phase, "continuous")
        # The new window chooses a different anchor; no carryover of APT counts.
        self.assertEqual(feed_trace(monitor, (1, 1, 1, 0, 1, 1)).phase, "continuous")
        self.assertEqual(monitor.feed(1).reason, "proportion")

    def test_restart_quarantine_and_predictable_negative_control(self):
        monitor = HealthMonitor()
        monitor.begin("first")
        # Every bit, including the first after startup, is known and periodic.
        before = feed_trace(monitor, ALTERNATING * 2 + (0, 1, 0))
        self.assertEqual((before.phase, before.candidate_samples, before.pending_samples),
                         ("continuous", 1024, 3))
        with self.assertRaises(RuntimeError):
            monitor.begin("second")
        monitor.interrupt()
        after = monitor.status
        self.assertEqual((after.phase, after.candidate_samples, after.pending_samples),
                         ("quarantined", 0, 0))
        first = monitor.quarantines[0]
        self.assertEqual((first.batch, first.reason, first.staged_samples, first.unfinished_samples),
                         ("first", "interrupted", 1024, 3))
        with self.assertRaises(ValueError):
            monitor.begin("first", cleared=True)
        with self.assertRaises(RuntimeError):
            monitor.begin("second")
        monitor.begin("second", cleared=True)
        self.assertEqual((monitor.status.phase, monitor.status.tested), ("startup", 0))
        repeated = feed_trace(monitor, ALTERNATING * 2)
        self.assertEqual((repeated.phase, repeated.candidate_samples), ("continuous", 1024))
        self.assertEqual(monitor.quarantines, (first,))

    def test_invalid_sample_quarantines_even_previously_staged_samples(self):
        monitor = HealthMonitor()
        monitor.begin("invalid")
        feed_trace(monitor, ALTERNATING * 2)
        status = monitor.feed(True)
        self.assertEqual((status.reason, status.tested, status.candidate_samples),
                         ("invalid sample", 2048, 0))
        self.assertEqual(monitor.quarantines[0].staged_samples, 1024)

    def test_exact_toy_false_alarm_denominator(self):
        predicates, alarm = toy_false_alarms()
        self.assertEqual(predicates, {"rct_only": 54, "apt_only": 18, "both": 40, "neither": 144})
        self.assertEqual(alarm, 112)
        self.assertEqual(sum(predicates.values()), 256)

    def test_limits_and_startup_multiple_windows(self):
        for kwargs in ({"repetition": 1}, {"window": 1}, {"proportion": 1025},
                       {"startup_windows": 0}, {"proportion": True}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                Limits(**kwargs)
        monitor = HealthMonitor(Limits(startup_windows=2))
        monitor.begin("two-window")
        self.assertEqual(feed_trace(monitor, ALTERNATING).phase, "startup")
        status = feed_trace(monitor, ALTERNATING)
        self.assertEqual((status.phase, status.startup_discarded, status.candidate_samples),
                         ("continuous", 2048, 0))
