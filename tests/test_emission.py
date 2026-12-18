import unittest

from experiments.lifecycle.emission import Emission, Spent
from experiments.lifecycle.live import Output, Packet, first_reuse


class EmissionTests(unittest.TestCase):
    def test_live_copy_trace_with_independent_emitter(self):
        m = Emission(6, split=False)
        events = []
        m.reserve("A", 3)
        m.clone("A")
        m.emit("A", "first", events.append)
        with self.assertRaises(Spent):
            m.emit("B", "second", events.append)
        m.reserve("B", 3)
        m.emit("B", "retry", events.append)
        self.assertEqual(events, [Output(Packet((0, 3), "first")), Output(Packet((3, 6), "retry"))])
        self.assertIsNone(first_reuse(events))

    def test_copy_after_check(self):
        for split in (False, True):
            with self.subTest(split=split):
                m = Emission(6, split=split)
                events = []
                m.reserve("A", 3)
                m.check("A")
                m.clone("A")
                m.emit("A", "first", events.append)
                m.restart("A")
                if split:
                    m.emit("B", "second", events.append)
                    self.assertEqual(first_reuse(events),
                                     (Packet((0, 3), "first"), Packet((0, 3), "second")))
                else:
                    with self.assertRaises(Spent):
                        m.emit("B", "second", events.append)
                    self.assertEqual(events, [Output(Packet((0, 3), "first"))])
                    self.assertIsNone(first_reuse(events))
                self.assertEqual(m.ledger.cursor, 3)
                self.assertEqual(m.emitter.spent, {(0, 3)})

    def test_split_requires_check_and_cannot_claim_twice(self):
        m = Emission(3, split=True)
        events = []
        m.reserve("A", 3)
        m.clone("A")
        with self.assertRaises(ValueError):
            m.emit("A", "unchecked", events.append)
        m.check("A")
        with self.assertRaises(Spent):
            m.check("B")
        m.emit("A", "first", events.append)
        self.assertEqual(events, [Output(Packet((0, 3), "first"))])

    def test_lost_response_and_exact_retransmission(self):
        for split in (False, True):
            with self.subTest(split=split):
                m = Emission(3, split=split)
                events = []
                m.reserve("A", 3)
                m.check("A")
                with self.assertRaises(TimeoutError):
                    m.emit("A", "first", events.append, lose_reply=True)
                with self.assertRaises(ValueError):
                    m.emit("A", "again", events.append)
                m.retransmit("A", events.append)
                packet = Packet((0, 3), "first")
                self.assertEqual(events, [Output(packet), Output(packet, retransmission=True)])
                self.assertIsNone(first_reuse(events))
                self.assertEqual(m.ledger.cursor, 3)

    def test_timeout_before_output_burns_the_reservation(self):
        m = Emission(6, split=False)
        events = []
        m.reserve("B", 2)
        m.clone("B")
        with self.assertRaises(TimeoutError):
            m.emit("B", "first", events.append, lose_output=True)
        m.restart("B")
        with self.assertRaises(Spent):
            m.emit("A", "late", events.append)
        self.assertEqual(events, [])
        m.reserve("B", 4)
        m.emit("B", "retry", events.append)
        self.assertEqual(events, [Output(Packet((2, 6), "retry"))])
