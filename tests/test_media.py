import unittest

from experiments.communications.files import file_pair
from experiments.communications.media import compare, replay_stream
from experiments.communications.media_voice import voice
from reference.communications.interop import public_fixture
from reference.communications.message import Context
from workloads.media import read_profiles


class MatchedMediaTests(unittest.TestCase):
    def setUp(self):
        profiles = read_profiles()
        self.accounting, self.pools = profiles['accounting'], profiles['pools']
        self.streams = {p['id']: p['directions'] for p in profiles['scenarios']}

    def test_full_hour(self):
        reports = compare()
        self.assertEqual(reports['voice'], voice())
        for name, size, saved, fresh, reordered in (
                ('a_to_b', 1732, 3000, 1000, 584128), ('b_to_a', 732, 2000, 0, 343328)):
            r = reports['video'][name]
            lost = 18000 - saved - fresh
            slots = 1800000 + fresh + 500
            self.assertEqual((r.generated, r.sent, r.initial_loss, r.saved, r.fresh),
                             (1800000, 1800000, 18000, saved, fresh))
            self.assertEqual((r.network_drops, r.attempts, r.late, r.deadline_misses),
                             (lost, 1800000 - lost, saved + fresh, 18000))
            self.assertTrue(r.within_loss_limit)
            self.assertEqual((r.reordered, r.peak_jitter_ms), (reordered, 261))
            self.assertEqual((r.abandoned, r.slots, r.data_bytes, r.auth_bytes, r.wire_bytes),
                             (500, slots, slots * size, slots * 4165, (1800000 + saved + fresh) * (size + 53)))
            self.assertEqual((r.first_depletion_ms, r.budget_drops), (None, 0))

    def test_retry_deadline_and_loss_boundary(self):
        stream = dict(self.streams['video']['a_to_b'], duration_ms=3600, initial_lost_packets=18,
                      saved_retries=3, fresh_retries=1, max_unrecovered_packets=18, abandoned_reservations=0)
        exact = replay_stream(self.accounting, stream, self.pools, retry_ms=300)
        late = replay_stream(self.accounting, stream, self.pools, retry_ms=301)
        self.assertEqual((exact.deadline_misses, late.deadline_misses), (14, 18))
        self.assertEqual((exact.slots, exact.wire_bytes, exact.attempts),
                         (late.slots, late.wire_bytes, late.attempts))
        worse = replay_stream(self.accounting, dict(stream, initial_lost_packets=23), self.pools)
        self.assertEqual((worse.network_drops, worse.late), (19, 4))
        self.assertFalse(worse.within_loss_limit)

    def test_actual_video_record_and_pool_boundaries(self):
        for kind, name, payload, protected in (
                ('voice', 'a_to_b', 88, 184), ('video', 'a_to_b', 1250, 1732), ('video', 'b_to_a', 500, 732)):
            stream = self.streams[kind][name]
            interval = stream['packet_interval_ms']
            stream = dict(stream, duration_ms=3 * interval, initial_lost_packets=0, saved_retries=0,
                          fresh_retries=0, abandoned_reservations=1, max_unrecovered_packets=0)
            context = Context(bytes(16), 'binary/1', (protected,) * 2, (1, 1), (1, 1))
            with file_pair(context, public_fixture(context.data_bytes, context.slots, b'media')) as peers:
                sender, receiver = peers if name == 'a_to_b' else peers[::-1]
                sender.start(bytes(payload))
                raw = sender.send(0)
                self.assertEqual(receiver.receive(raw).reason, 'complete')
                usage = sender.state()[1]
            full = replay_stream(self.accounting, stream, self.pools)
            self.assertEqual((full.data_bytes, full.auth_bytes, full.wire_bytes, full.deadline_misses),
                             (4 * usage.data_bytes, 4 * usage.auth_bytes, 3 * len(raw), 0))
            for field, cost in [('data_bytes_per_direction', protected), ('auth_bytes_per_direction', 4165)]:
                r = replay_stream(self.accounting, stream, self.pools | {field: 4 * cost - 1})
                self.assertEqual((r.sent, r.slots, r.first_depletion_ms, r.budget_drops, r.deadline_misses),
                                 (2, 3, 2 * interval, 1, 1))
                self.assertFalse(r.within_loss_limit)

    def test_reject_invalid_or_multichunk(self):
        stream = self.streams['video']['a_to_b']
        for rate in (5_000_001, 12_100_000):
            with self.assertRaises(ValueError):
                replay_stream(self.accounting, dict(stream, coded_bits_per_second=rate), self.pools)
        with self.assertRaises(ValueError):
            replay_stream(self.accounting, stream, self.pools, retry_ms=-1)
