import copy
import unittest
from unittest.mock import patch

from allocation import Exhausted
from experiments.authentication.receiver import Decision
from experiments.authentication.restart import Fault, SimulatedCrash, Snapshot
from experiments.communications.codec import HEADER, MAX_PAYLOAD, decode
from reference.communications.exchange import (AUTH_SLOT_BYTES, Partition, SendFault,
                                               SyntheticPair, Usage, xor_bytes)

CONTEXT = bytes(range(16))
# Independently fixed v1 fields, expected XOR ciphertext and dummy tags.
AB = bytes.fromhex(
    '010100000102030405060708090a0b0c0d0e0f'
    '0000000000000000' '0000000000000000' '0003'
    'a1b2c3' '00000000000000000000000000000000')
BA = bytes.fromhex(
    '010101000102030405060708090a0b0c0d0e0f'
    '0000000000000000' '0000000000000000' '0003'
    'e39e90' '00000000000000000000000000000000')


def make_pair(data=(bytes.fromhex('d783e2010203'), bytes.fromhex('010203040506')),
              slots=(2, 2), attempts=(3, 3)):
    material = (data[0] + b'A' * (AUTH_SLOT_BYTES * slots[0])
                + data[1] + b'B' * (AUTH_SLOT_BYTES * slots[1]))
    return SyntheticPair(CONTEXT, material, data_bytes=tuple(map(len, data)),
                         slots=slots, attempts=attempts)


class ExchangeTests(unittest.TestCase):
    def test_fixed_known_answers_both_directions(self):
        pair = make_pair()
        self.assertEqual(pair.partitions, (Partition((0, 6), (6, 8336)),
                                           Partition((8336, 8342), (8342, 16672))))
        self.assertEqual(pair.a.send('v1!'), AB)
        self.assertEqual(pair.b.send('✓'), BA)
        self.assertEqual(pair.wire.records, (AB, BA))
        self.assertEqual(pair.b.receive(AB), Decision('accepted', 2, ('A', 'v1!')))
        self.assertEqual(pair.a.receive(BA), Decision('accepted', 2, ('B', '✓')))
        self.assertEqual(pair.a.usage, Usage(3, 1))
        self.assertEqual(pair.b.usage, Usage(3, 1))
        self.assertEqual(pair.a.usage.auth_bytes, 4165)

    def test_lost_reply_and_retry_do_not_allocate(self):
        pair = make_pair()
        with self.assertRaisesRegex(TimeoutError, '^no receipt$'):
            pair.a.send('v1!', fault=SendFault.LOSE_REPLY)
        self.assertEqual(pair.wire.records, (AB,))
        self.assertEqual(pair.a.usage, Usage(3, 1))
        self.assertEqual(pair.a.retry(), AB)
        self.assertEqual(pair.a.usage, Usage(3, 1))
        self.assertEqual(pair.wire.records, (AB, AB))
        self.assertEqual(pair.b.receive(pair.wire.records[-1]),
                         Decision('accepted', 2, ('A', 'v1!')))
        self.assertEqual(pair.b.receive(pair.wire.records[0]), Decision('replay', 2))
        pair.a.restart_sender()
        with self.assertRaisesRegex(ValueError, 'no saved frame'):
            pair.a.retry()
        frame, _ = decode(pair.a.send('abc'))
        self.assertEqual((frame.offset, frame.sequence, frame.ciphertext), (3, 1, bytes.fromhex('606060')))
        self.assertEqual(pair.a.usage, Usage(6, 2))

    def test_abandon_burns_both_and_next_use_is_disjoint(self):
        pair = make_pair()
        with self.assertRaisesRegex(TimeoutError, '^no receipt$'):
            pair.a.send('v1!', fault=SendFault.ABANDON)
        self.assertEqual(pair.wire.records, ())
        self.assertEqual(pair.a.usage, Usage(3, 1))
        with self.assertRaisesRegex(ValueError, 'no saved frame'):
            pair.a.retry()
        pair.a.restart_sender()
        frame = pair.a.send('abc')
        self.assertEqual(frame, bytes.fromhex(
            '010100000102030405060708090a0b0c0d0e0f'
            '0000000000000001' '0000000000000003' '0003'
            '606060' '00000000000000000000000000000000'))
        self.assertEqual(pair.b.receive(frame), Decision('accepted', 2, ('A', 'abc')))
        with self.assertRaises(Exhausted):
            pair.a.send('z')
        self.assertEqual(pair.a.usage, Usage(6, 2))
        self.assertEqual(pair.a.retry(), frame)

    def test_handle_copy_cannot_duplicate_pending_permission(self):
        pair = make_pair()
        first = copy.copy(pair.a)
        second = copy.deepcopy(pair.a)
        self.assertEqual(first.send('v1!'), AB)
        second_frame, _ = decode(second.send('abc'))
        self.assertEqual((second_frame.sequence, second_frame.offset), (1, 3))
        self.assertEqual(pair.a.usage, Usage(6, 2))
        self.assertEqual(pair.a.retry(), pair.wire.records[1])
        self.assertEqual(len(pair.wire.records), 3)

    def test_exhaustions_are_distinct_and_fail_without_output(self):
        for pair in (make_pair(data=(b'\x00', b'a'), slots=(2, 2)),
                     make_pair(data=(b'abc', b'def'), slots=(1, 2))):
            with self.subTest(pair=pair):
                record = pair.a.send('x')
                with self.assertRaises(Exhausted):
                    pair.a.send('y')
                self.assertEqual(pair.a.usage, Usage(1, 1))
                self.assertEqual(pair.wire.records, (record,))
                self.assertEqual(pair.a.retry(), record)
                self.assertEqual(pair.b.usage, Usage())

    def test_wire_is_opaque_and_cannot_enroll_altered_or_unreleased_bytes(self):
        pair = make_pair(attempts=(4, 3))
        pair.wire.publish(AB)  # known answer, but not yet genuinely emitted
        self.assertEqual(pair.b.receive(AB), Decision('invalid tag', 3))
        original = pair.a.send('v1!')
        altered = original[:HEADER.size] + bytes([original[HEADER.size] ^ 1]) + original[HEADER.size+1:]
        pair.wire.publish(altered)
        self.assertEqual(pair.b.receive(altered), Decision('invalid tag', 2))
        self.assertEqual(pair.b.receive_state, Snapshot(2))
        self.assertEqual(pair.a.receive(original), Decision('wrong domain', 3))
        self.assertEqual(pair.b.receive(original[:-1]), Decision('malformed', 2))
        self.assertEqual(pair.b.receive(original), Decision('accepted', 1, ('A', 'v1!')))
        self.assertEqual(pair.b.receive_state, Snapshot(1, ((0, (0, 3)),)))
        self.assertEqual(pair.wire.records, (AB, original, altered))
        self.assertTrue(all(type(item) is bytes for item in pair.wire.records))

    def test_debit_precedes_verify_commit_precedes_xor_and_local_handoff(self):
        pair = make_pair()
        record = pair.a.send('v1!')
        receiver = pair.b._receiver
        verify, decrypt = receiver._oracle.verify, receiver._plaintext
        observations = []

        def check_verify(*args):
            observations.append(('verify', pair.b.receive_state))
            return verify(*args)

        def check_decrypt(*args):
            observations.append(('xor', pair.b.receive_state))
            return decrypt(*args)

        with patch.object(receiver._oracle, 'verify', check_verify), patch.object(receiver, '_plaintext', check_decrypt):
            local = pair.b.receive(record)
        self.assertEqual(observations, [('verify', Snapshot(2)),
                                        ('xor', Snapshot(2, ((0, (0, 3)),)))])
        self.assertEqual(local, Decision('accepted', 2, ('A', 'v1!')))
        # No implicit UI and no receipt on the wire. Caller decides presentation.
        self.assertEqual(pair.wire.records, (record,))

    def test_crash_after_commit_cannot_present_or_decrypt(self):
        pair = make_pair()
        record = pair.a.send('v1!')
        presented = []
        with patch.object(pair.b._receiver, '_plaintext', wraps=pair.b._receiver._plaintext) as decrypt:
            with self.assertRaises(SimulatedCrash):
                presented.append(pair.b.receive(record, fault=Fault.AFTER_COMMIT).display)
            decrypt.assert_not_called()
        self.assertEqual(presented, [])
        self.assertEqual(pair.b.receive_state, Snapshot(2, ((0, (0, 3)),)))
        self.assertEqual(pair.b.receive(record), Decision('replay', 2))
        self.assertEqual(pair.wire.records, (record,))

    def test_bad_committed_utf8_never_reaches_local_handoff(self):
        pair = make_pair()
        record = pair.a.send('v1!')
        # Negative control simulates a trusted provisioning fault, not an API
        # for changing the pad: a1 XOR 5e = ff (invalid UTF-8).
        with patch.object(pair.b._receiver, '_data_pad', bytes.fromhex('5eb2c3010203')):
            self.assertEqual(pair.b.receive(record), Decision('invalid UTF-8', 2))
        self.assertEqual(pair.b.receive_state, Snapshot(2, ((0, (0, 3)),)))
        self.assertEqual(pair.b.receive(record), Decision('replay', 2))

    def test_invalid_text_provisioning_xor_and_size_bounds(self):
        pair = make_pair()
        for bad in ('', b'x', '\ud800', 'x' * (MAX_PAYLOAD + 1)):
            with self.subTest(bad=type(bad)):
                with self.assertRaises(ValueError):
                    pair.a.send(bad)
        self.assertEqual(pair.a.usage, Usage())
        self.assertEqual(pair.wire.records, ())
        with self.assertRaises(ValueError):
            SyntheticPair(CONTEXT, b'x', data_bytes=(1, 1), slots=(0, 0), attempts=(1, 1))
        with self.assertRaises(ValueError):
            xor_bytes(b'a', bytes.fromhex('606060'))
        self.assertEqual(xor_bytes(bytes.fromhex('7653'), bytes.fromhex('d783')), bytes.fromhex('a1d0'))
        large = make_pair(data=(bytes(MAX_PAYLOAD), b'x'))
        record = large.a.send('x' * MAX_PAYLOAD)
        self.assertEqual(large.b.receive(record).display, ('A', 'x' * MAX_PAYLOAD))


if __name__ == '__main__':
    unittest.main()
