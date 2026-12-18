import unittest
from concurrent.futures import ThreadPoolExecutor
from itertools import product

from allocation import Crash, Exhausted, Interrupted, Ledger, Sender


def check_outputs(capacity, outputs):
    previous_stop = 0
    for start, stop in sorted(outputs):
        if not 0 <= start < stop <= capacity:
            raise AssertionError(f"out of bounds: {(start, stop)}")
        if start < previous_stop:
            raise AssertionError(f"reuse at {start}")
        previous_stop = stop


class AllocationTests(unittest.TestCase):
    def test_crash_and_retry(self):
        for independent, fault in product((False, True), Crash):
            with self.subTest(independent=independent, fault=fault):
                sender = Sender(Ledger(6), independent)
                outputs = []
                with self.assertRaises(Interrupted):
                    sender.send(3, outputs.append, fault)
                self.assertEqual(outputs, [(0, 3)] if fault is Crash.AFTER_OUTPUT else [])
                start = 0 if fault is Crash.BEFORE_RESERVE else 3
                self.assertEqual(sender.ledger.cursor, start)
                restarted = sender.snapshot()
                self.assertEqual(restarted.send(3, outputs.append), (start, start + 3))
                self.assertEqual(outputs[-1], (start, start + 3))
                check_outputs(6, outputs)

    def test_validation_and_exhaustion(self):
        sender = Sender(Ledger(5), independent=True)
        outputs = []
        for size in (0, -1, 0.5, True, "2", None):
            with self.assertRaises(ValueError):
                sender.send(size, outputs.append)
        with self.assertRaises(Exhausted):
            sender.send(6, outputs.append)
        self.assertEqual(sender.ledger.cursor, 0)
        self.assertEqual(outputs, [])
        sender.send(2, outputs.append)
        sender.send(3, outputs.append)
        with self.assertRaises(Exhausted):
            sender.send(1, outputs.append)
        self.assertEqual(outputs, [(0, 2), (2, 5)])
        self.assertEqual(sender.ledger.cursor, 5)

    def test_negative_control_local_rollback(self):
        sender = Sender(Ledger(8))
        backup = sender.snapshot()
        outputs = []
        sender.send(4, outputs.append)
        backup.snapshot().send(2, outputs.append)
        self.assertEqual(outputs, [(0, 4), (0, 2)])
        with self.assertRaisesRegex(AssertionError, "reuse at 0"):
            check_outputs(8, outputs)

    def test_negative_control_authority_rollback(self):
        ledger = Ledger(8)
        sender = Sender(ledger, independent=True)
        outputs = []
        sender.send(2, outputs.append)
        old_cursor = ledger.cursor
        sender.send(4, outputs.append)
        ledger.cursor = old_cursor
        sender.snapshot().send(3, outputs.append)
        self.assertEqual(outputs, [(0, 2), (2, 6), (2, 5)])
        with self.assertRaisesRegex(AssertionError, "reuse at 2"):
            check_outputs(8, outputs)

    def test_unavailable_authority(self):
        ledger = Ledger(8)
        sender = Sender(ledger, independent=True)
        outputs = []
        sender.send(3, outputs.append)
        ledger.available = False
        with self.assertRaises(ConnectionError):
            sender.snapshot().send(2, outputs.append)
        self.assertEqual(outputs, [(0, 3)])
        self.assertEqual(ledger.cursor, 3)
        ledger.available = True
        self.assertEqual(sender.send(2, outputs.append), (3, 5))

    def test_concurrent_clones(self):
        sender = Sender(Ledger(128), independent=True)
        clones = [sender.snapshot() for _ in range(2)]
        outputs = []
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(clones[i % 2].send, 2, outputs.append) for i in range(64)]
            intervals = [f.result() for f in futures]
        self.assertCountEqual(outputs, intervals)
        self.assertEqual(len(outputs), 64)
        check_outputs(128, outputs)

    def test_four_step_schedules(self):
        events = ("save", "restore", "clone", "send", "peer", *Crash)
        for schedule in product(events, repeat=4):
            with self.subTest(schedule=schedule):
                ledger = Ledger(6)
                sender = Sender(ledger, independent=True)
                backup, peer = sender.snapshot(), sender.snapshot()
                outputs, expected = [], []
                cursor = 0
                for event in schedule:
                    if event == "save":
                        backup = sender.snapshot()
                    elif event == "restore":
                        sender = backup.snapshot()
                    elif event == "clone":
                        peer = sender.snapshot()
                    else:
                        actor = peer if event == "peer" else sender
                        fault = event if isinstance(event, Crash) else None
                        size = 1 if event == "peer" else 2
                        stop = cursor + size
                        if fault is not Crash.BEFORE_RESERVE and stop > 6:
                            with self.assertRaises(Exhausted):
                                actor.send(size, outputs.append, fault)
                        else:
                            if fault is None:
                                self.assertEqual(actor.send(size, outputs.append), (cursor, stop))
                            else:
                                with self.assertRaises(Interrupted):
                                    actor.send(size, outputs.append, fault)
                                sender = sender.snapshot()
                            if fault in (None, Crash.AFTER_OUTPUT):
                                expected.append((cursor, stop))
                            if fault is not Crash.BEFORE_RESERVE:
                                cursor = stop
                    self.assertEqual(outputs, expected)
                    self.assertEqual(ledger.cursor, cursor)
                    check_outputs(6, outputs)


if __name__ == "__main__":
    unittest.main()
