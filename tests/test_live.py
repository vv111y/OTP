import unittest

from allocation import Exhausted
from experiments.lifecycle.live import Live, Output, Packet, first_reuse


class LiveTests(unittest.TestCase):
    def setUp(self):
        self.model = Live(6)
        self.events = []

    def test_pending_copy_reuses_one_monotonic_reservation(self):
        m = self.model
        m.reserve("A", 3)
        m.clone("A")
        m.emit("A", "first", self.events.append)
        self.assertIsNone(first_reuse(self.events))
        m.emit("B", "second", self.events.append)
        self.assertEqual(m.ledger.cursor, 3)
        self.assertEqual(first_reuse(self.events),
                         (Packet((0, 3), "first"), Packet((0, 3), "second")))

    def test_unshared_reservations_are_disjoint(self):
        m = self.model
        m.clone("A")
        m.reserve("B", 2)
        m.reserve("A", 4)
        m.emit("A", "first", self.events.append)
        m.emit("B", "second", self.events.append)
        self.assertEqual([e.packet.interval for e in self.events], [(2, 6), (0, 2)])
        self.assertIsNone(first_reuse(self.events))
        with self.assertRaises(Exhausted):
            m.reserve("B", 1)

    def test_lost_reply_and_saved_output(self):
        m = self.model
        m.reserve("B", 2)
        with self.assertRaises(TimeoutError):
            m.emit("B", "first", self.events.append, lose_reply=True)
        with self.assertRaises(ValueError):
            m.emit("B", "again", self.events.append)
        m.clone("B")
        m.retransmit("A", self.events.append)
        self.assertEqual(self.events, [Output(Packet((0, 2), "first")),
                                       Output(Packet((0, 2), "first"), retransmission=True)])
        self.assertIsNone(first_reuse(self.events))
        self.assertEqual(m.ledger.cursor, 2)

    def test_restart_loses_local_state_only(self):
        m = self.model
        m.reserve("A", 2)
        m.emit("A", "first", self.events.append)
        m.reserve("A", 3)
        m.restart("A")
        with self.assertRaises(ValueError):
            m.emit("A", "lost", self.events.append)
        with self.assertRaises(ValueError):
            m.retransmit("A", self.events.append)
        m.reserve("A", 1)
        m.emit("A", "second", self.events.append)
        self.assertEqual([e.packet.interval for e in self.events], [(0, 2), (5, 6)])
        self.assertIsNone(first_reuse(self.events))

    def test_observer_uses_event_kind_and_checks_saved_output(self):
        fresh = Output(Packet((1, 4), "x"))
        self.assertIsNotNone(first_reuse([fresh, fresh]))
        overlap = Packet((0, 2), "y")
        self.assertEqual(first_reuse([fresh, Output(overlap)]), (fresh.packet, overlap))
        with self.assertRaises(ValueError):
            first_reuse([fresh, Output(overlap, retransmission=True)])
