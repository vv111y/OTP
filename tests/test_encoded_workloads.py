import unittest

from experiments.communications.files import CANCEL, CHUNK, file_pair
from reference.communications.interop import public_fixture
from reference.communications.message import Context
from workloads.encoded import Cost, object_cost, packet_cost
from workloads.media import direction_counts, read_profiles


class EncodedWorkloads(unittest.TestCase):
    def test_matched_packets_and_deltas(self):
        profiles = read_profiles()
        accounting = profiles['accounting']
        expected = {
            ('file', 'a_to_b'): (14036400000, 14675300000, 3930192000, 3959200000),
            ('file', 'b_to_a'): (0, 0, 0, 0),
            ('voice', 'a_to_b'): (33156800, 42660000, 15857600, 15840000),
            ('voice', 'b_to_a'): (33156800, 42660000, 15857600, 15840000),
            ('video', 'a_to_b'): (3120198000, 3220140000, 853911000, 855096000),
            ('video', 'b_to_a'): (1317966000, 1414570000, 403312000, 403648000),
        }
        for profile in profiles['scenarios']:
            for direction, stream in profile['directions'].items():
                old = direction_counts(accounting, stream)
                new = packet_cost(accounting, stream)
                self.assertEqual(new.auth_bytes, old['auth_secret_bytes'])
                self.assertEqual((new.data_bytes, new.wire_bytes, new.data_bytes - old['data_secret_bytes'],
                                  new.wire_bytes - old['wire_bytes']), expected.pop((profile['id'], direction)))
        self.assertFalse(expected)

    def test_packet_boundary_and_whole_object(self):
        self.assertEqual(object_cost(0), Cost(1, 64, 117))
        for n in (1, 2, 3):
            self.assertEqual(object_cost(n), Cost(1, 68, 121))
        self.assertEqual(object_cost(3024), Cost(1, 4096, 4149))
        self.assertEqual(object_cost(3025), Cost(2, 4164, 4270))
        self.assertEqual(object_cost(10**10), Cost(3306879, 13544973592, 13720238179))
        self.assertEqual(object_cost(10**10).auth_bytes, 13773151035)
        self.assertEqual(object_cost(CHUNK * CANCEL), Cost(CANCEL, 4096 * CANCEL, 4149 * CANCEL))
        with self.assertRaises(ValueError):
            object_cost(CHUNK * CANCEL + 1)
        p = read_profiles()
        stream = next(x for x in p['scenarios'] if x['id'] == 'file')['directions']['a_to_b']
        with self.assertRaises(ValueError):
            packet_cost(p['accounting'], dict(stream, coded_bits_per_second=3025 * 8000))

    def test_feedback_allowance_in_opposite_direction(self):
        unit = object_cost(16)
        expected = {'file': ((0, 0, 0), (8800000, 416500000, 14100000)),
                    'voice': ((0, 0, 0), (0, 0, 0)),
                    'video': ((176000, 8330000, 282000), (352000, 16660000, 564000))}
        for profile in read_profiles()['scenarios']:
            forward, reverse = (profile['directions'][d] for d in ('a_to_b', 'b_to_a'))
            for source, charge in zip((reverse, forward), expected[profile['id']]):
                count = source['saved_retries'] + source['fresh_retries']
                self.assertEqual((count * unit.data_bytes, count * unit.auth_bytes, count * unit.wire_bytes),
                                 charge)

    def test_measured_synthetic_record_lengths_and_cancel(self):
        ctx = Context(bytes(16), 'binary/1', (12000, 88), (5, 1), (5, 1))
        with file_pair(ctx, public_fixture(ctx.data_bytes, ctx.slots, b'encoded-cost')) as (a, b):
            for n in (1000, 928):
                a.start(bytes(n))
                raw = a.send(0)
                self.assertEqual(len(raw), object_cost(n).wire_bytes)
                self.assertEqual(b.receive(raw).reason, 'complete')
            a.start(bytes(3025))
            head = a.send(0)
            self.assertEqual(b.receive(head).reason, 'pending')
            cancel = a.cancel()
            self.assertEqual(b.receive(cancel).reason, 'cancelled')
            self.assertEqual((len(head), len(cancel), a.retry()), (4149, 117, cancel))
            used = a.state()[1]
            self.assertEqual((used.data_bytes, used.auth_bytes), (1400 + 1304 + 4160, 4 * 4165))
            b.start(bytes(16))
            sample = b.send(0)
            self.assertEqual(a.receive(sample).reason, 'complete')
            reverse = b.state()[1]
            self.assertEqual((reverse.data_bytes, reverse.auth_bytes, len(sample)), (88, 4165, 141))
