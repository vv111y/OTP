import unittest
from unittest.mock import patch

from experiments.communications.files import file_pair
from experiments.communications.media_voice import Packet, replay, voice, voice_trace
from reference.communications.interop import public_fixture
from reference.communications.message import Context


def run_trace(packets, **kwargs):
    args = dict(object_bytes=88, deadline_ms=150, max_unrecovered=0,
                data_pool=1840, auth_pool=41650)
    return replay(packets, **(args | kwargs))


class VoiceTests(unittest.TestCase):
    def test_named_trace_both_directions(self):
        results = voice()
        for name, losses, allowed in [('a_to_b', 1800, True), ('b_to_a', 3600, False)]:
            r = results[name]
            self.assertEqual((r.generated, r.sent, r.initial_loss, r.network_drops, r.attempts),
                             (180000, 180000, losses, losses, 180000 - losses))
            self.assertEqual((r.deadline_ms, r.late, r.deadline_misses, r.peak_jitter_ms,
                              r.reordered, r.within_loss_limit), (150, 180, losses + 180, 111, 1260, allowed))
            self.assertEqual((r.abandoned, r.slots, r.data_bytes, r.auth_bytes, r.wire_bytes),
                             (200, 180200, 33156800, 750533000, 42660000))
            self.assertEqual((r.first_depletion_ms, r.budget_drops), (None, 0))

    def test_no_loss_exact_deadline_and_actual_record_cost(self):
        r = run_trace(Packet(t, t + 150) for t in range(0, 200, 20))
        self.assertEqual((r.sent, r.attempts, r.deadline_misses, r.peak_jitter_ms, r.reordered),
                         (10, 10, 0, 0, 0))
        context = Context(bytes(16), 'binary/1', (184, 184), (1, 1), (1, 1))
        with file_pair(context, public_fixture(context.data_bytes, context.slots, b'voice')) as (a, b):
            a.start(bytes(88))
            raw = a.send(0)
            self.assertEqual(b.receive(raw).reason, 'complete')
            usage = a.state()[1]
            self.assertEqual((r.data_bytes, r.auth_bytes, r.wire_bytes),
                             (10 * usage.data_bytes, 10 * usage.auth_bytes, 10 * len(raw)))

    def test_either_pool_limits_after_abandonment(self):
        for pool in [dict(data_pool=3 * 184 - 1), dict(auth_pool=3 * 4165 - 1)]:
            r = run_trace(voice_trace(4, 20, 0), abandoned=1, **pool)
            self.assertEqual((r.first_depletion_ms, r.slots, r.sent, r.budget_drops,
                              r.deadline_misses, r.within_loss_limit), (20, 2, 1, 3, 3, False))
            self.assertEqual((r.data_bytes, r.auth_bytes, r.wire_bytes), (368, 8330, 237))
        with self.assertRaises(ValueError):
            run_trace([], abandoned=1, data_pool=0)

    def test_retry_order_and_refused_fresh_repeat(self):
        trace = [Packet(0, 151, 'saved'), Packet(10, None), Packet(30, 40, 'fresh')]
        r = run_trace(trace, object_bytes=1)
        self.assertEqual((r.initial_loss, r.saved, r.fresh, r.network_drops, r.reordered,
                          r.peak_jitter_ms, r.deadline_misses), (3, 1, 1, 1, 1, 141, 2))
        self.assertEqual((r.attempts, r.slots, r.data_bytes, r.wire_bytes), (2, 4, 272, 605))
        r = run_trace(trace, object_bytes=1, data_pool=204)
        self.assertEqual((r.attempts, r.slots, r.data_bytes, r.wire_bytes), (1, 3, 204, 484))
        self.assertEqual((r.first_depletion_ms, r.network_drops, r.budget_drops,
                          r.fresh, r.deadline_misses), (30, 1, 1, 0, 3))

    def test_malformed_and_bounded(self):
        for trace in [[Packet(5, 4)], [Packet(2, 3), Packet(1, 2)], [Packet(0, None, 'fresh')],
                      [Packet(0, 1, 'other')], [Packet(True, 3)], voice_trace(1, 2, 3)]:
            with self.assertRaises(ValueError):
                run_trace(trace)
        with self.assertRaises(ValueError):
            run_trace([], object_bytes=3025)
        with patch('experiments.communications.media_voice.MAX_PACKETS', 2):
            with self.assertRaises(ValueError):
                run_trace(Packet(i, i) for i in range(3))
