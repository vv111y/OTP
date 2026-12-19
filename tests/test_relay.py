import unittest

from experiments.communications.codec import decode
from experiments.communications.relay import (Relay, Transit, emergency_trial,
                                              personal_trial, profile_first_day)
from reference.communications.exchange import Usage


class RelayTests(unittest.TestCase):
    def test_arbitrary_opaque_records_schedule(self):
        relay = Relay()
        # Not envelopes: relay must neither parse nor edit bytes.
        relay.ingest(0, b'\xfffirst', (4, 6))
        relay.ingest(1, b'lost\x00', ())
        relay.ingest(2, b'\x01third', (2,))
        self.assertEqual(relay.release_through(3), (Transit(2, 2, b'\x01third'),))
        self.assertEqual(relay.release_through(4), (Transit(4, 0, b'\xfffirst'),))
        self.assertEqual(relay.release_through(6), (Transit(6, 0, b'\xfffirst'),))
        self.assertEqual(relay.release_through(7), ())
        self.assertEqual(relay.incoming,
                         (Transit(0, 0, b'\xfffirst'), Transit(1, 1, b'lost\x00'),
                          Transit(2, 2, b'\x01third')))
        self.assertEqual(relay.outgoing, (Transit(2, 2, b'\x01third'),
                                          Transit(4, 0, b'\xfffirst'),
                                          Transit(6, 0, b'\xfffirst')))

    def test_schedule_rejects_impossible_or_mutable_inputs(self):
        relay = Relay()
        for at, data, times in ((3, b'x', (2,)), (3, bytearray(b'x'), (3,)),
                                (3, b'x', [3]), (-1, b'x', (3,)),
                                (3, b'x', (True,))):
            with self.subTest(at=at, data=data, times=times):
                with self.assertRaises(ValueError):
                    relay.ingest(at, data, times)
        self.assertEqual(relay.incoming, ())
        relay.ingest(3, b'x', (3, 3))
        self.assertEqual(relay.release_through(3), (Transit(3, 0, b'x'), Transit(3, 0, b'x')))
        with self.assertRaises(ValueError):
            relay.ingest(3, b'y', (4,))
        with self.assertRaises(ValueError):
            relay.release_through(2)

    def assert_encoded_arrivals(self, result, expected_lengths, expected_offsets):
        for seq, event in enumerate(result.incoming):
            frame = decode(event.record).frame
            self.assertEqual((frame.sequence, frame.direction, frame.offset, len(frame.ciphertext)),
                             (seq, 0, expected_offsets[seq], expected_lengths[seq]))
            self.assertEqual(len(event.record), expected_lengths[seq] + 53)
        for event in result.outgoing:
            self.assertEqual(event.record, result.incoming[event.ingress].record)
            self.assertGreaterEqual(event.at, result.incoming[event.ingress].at)
        self.assertEqual(tuple(d.transit for d in result.local), result.outgoing)

    def test_personal_profile_direct_then_loss_delay_duplicate_reorder(self):
        _, messages = profile_first_day('personal')
        self.assertEqual([(t, len(m), m[:2]) for t, m in messages[:4]],
                         [(28800, 160, '0.'), (32400, 160, '2.'),
                          (36000, 160, '4.'), (39600, 160, '6.')])
        base, bad = personal_trial(), personal_trial(True)
        self.assertEqual(base.incoming, bad.incoming)
        for result in (base, bad):
            self.assert_encoded_arrivals(result, (160,) * 4, (0, 160, 320, 480))
            self.assertEqual(sum(len(e.record) for e in result.incoming), 852)
            self.assertEqual(sum(len(e.record) for e in result.outgoing), 852)
            self.assertEqual(result.usage, Usage(640, 4))
        self.assertEqual([(d.transit.ingress, d.decision.reason) for d in base.local],
                         [(0, 'accepted'), (1, 'accepted'), (2, 'accepted'), (3, 'accepted')])
        self.assertEqual(base.first_display_ages, (0, 0, 0, 0))
        self.assertEqual((base.misses, base.stale, base.attempts_left), (0, 0, 0))
        self.assertEqual([(e.at, e.ingress) for e in bad.outgoing],
                         [(32400, 1), (32401, 0), (32402, 1), (39600, 3)])
        self.assertEqual([d.decision.reason for d in bad.local],
                         ['accepted', 'accepted', 'replay', 'accepted'])
        self.assertEqual([d.decision.display for d in bad.local],
                         [('A', messages[1][1]), ('A', messages[0][1]),
                          None, ('A', messages[3][1])])
        self.assertEqual(bad.first_display_ages, (3601, 0, None, 0))
        self.assertEqual((bad.misses, bad.stale, bad.attempts_left), (2, 1, 1))

    def test_emergency_boundary_same_bytes_and_acceptance_different_time_score(self):
        _, messages = profile_first_day('emergency')
        self.assertEqual([(t, len(m), m[:2]) for t, m in messages],
                         [(0, 120, '0.'), (15, 120, '1.'), (30, 120, '2.'),
                          (3600, 240, '3.')])
        ontime, late = emergency_trial(), emergency_trial(late=True)
        self.assertEqual(ontime.incoming, late.incoming)
        self.assertEqual(tuple(e.record for e in ontime.outgoing),
                         tuple(e.record for e in late.outgoing))
        self.assertEqual(tuple(d.decision for d in ontime.local),
                         tuple(d.decision for d in late.local))
        for result, age in ((ontime, 90), (late, 91)):
            self.assert_encoded_arrivals(result, (120, 120, 120, 240), (0, 120, 240, 360))
            self.assertEqual([(e.at, e.ingress) for e in result.outgoing],
                             [(15, 1), (30, 2), (age, 0), (age + 1, 0), (3600, 3)])
            self.assertEqual([d.decision.reason for d in result.local],
                             ['accepted', 'accepted', 'accepted', 'replay', 'accepted'])
            self.assertEqual([d.decision.display for d in result.local],
                             [('A', messages[1][1]), ('A', messages[2][1]),
                              ('A', messages[0][1]), None, ('A', messages[3][1])])
            self.assertEqual([d.decision.remaining for d in result.local], [3, 2, 1, 1, 0])
            self.assertEqual(result.usage, Usage(600, 4))
            self.assertEqual(sum(len(e.record) for e in result.incoming), 812)
            self.assertEqual(sum(len(e.record) for e in result.outgoing), 985)
            self.assertEqual(result.first_display_ages, (age, 0, 0, 0))
        self.assertEqual((ontime.misses, ontime.stale), (0, 0))
        self.assertEqual((late.misses, late.stale), (1, 1))


if __name__ == '__main__':
    unittest.main()
