import unittest
from dataclasses import replace
from itertools import permutations
from unittest.mock import Mock, call

from experiments.authentication.receiver import Decision, Inbound, Receiver
from experiments.communications.codec import Frame, encode

FRAME = Frame(0, bytes(range(16)), 7, 32, bytes.fromhex('a1b2c3'), bytes(range(240, 256)))
RAW = encode(FRAME)
BAD = RAW[:-1] + b'\xfe'
INBOUND = Inbound(FRAME.context_id, 0, 'A', slots=9, data_bytes=38, records=4, attempts=2)


class ReceiverTests(unittest.TestCase):
    def setUp(self):
        self.verify = Mock(return_value=True)
        self.plaintext = Mock(return_value='✓'.encode())

    def receiver(self, **changes):
        return Receiver(replace(INBOUND, **changes), self.verify, self.plaintext)

    def test_walkthrough_and_order(self):
        receiver = self.receiver()
        trace = []

        def verify(data, tag):
            trace.append(('verify', receiver.remaining, receiver.spent.copy()))
            return (data, tag) == (RAW[:40], RAW[40:])

        def plaintext(frame):
            trace.append(('plaintext', receiver.remaining, receiver.spent.copy()))
            return '✓'.encode()

        self.verify.side_effect = verify
        self.plaintext.side_effect = plaintext
        self.assertEqual(receiver.receive(encode(replace(FRAME, direction=1))), Decision('wrong domain', 2))
        self.assertEqual(receiver.receive(BAD), Decision('invalid tag', 1))
        self.assertEqual(receiver.spent, {})
        self.assertEqual(receiver.receive(RAW), Decision('accepted', 0, ('A', '✓')))
        self.assertEqual(receiver.receive(RAW), Decision('replay', 0))
        self.assertEqual(receiver.receive(encode(replace(FRAME, sequence=8, offset=34))), Decision('overlap', 0))
        self.assertEqual(receiver.receive(encode(replace(FRAME, sequence=6, offset=29))), Decision('exhausted', 0))
        self.assertEqual(trace, [('verify', 1, {}), ('verify', 0, {}), ('plaintext', 0, {7: (32, 35)})])
        self.assertEqual(self.verify.call_args_list, [call(BAD[:40], BAD[40:]), call(RAW[:40], RAW[40:])])
        self.plaintext.assert_called_once_with(FRAME)

    def test_invalid_inputs_cost_nothing(self):
        receiver = self.receiver()
        cases = [(RAW + b'x', 'malformed'), (RAW[:36] + b'\x04' + RAW[37:], 'malformed'),
                 (encode(replace(FRAME, context_id=bytes(16))), 'wrong domain'),
                 (encode(replace(FRAME, sequence=9)), 'outside pool'),
                 (encode(replace(FRAME, offset=36)), 'outside pool')]
        for raw, reason in cases:
            with self.subTest(reason=reason):
                self.assertEqual(receiver.receive(raw), Decision(reason, 2))
        self.verify.assert_not_called()
        self.plaintext.assert_not_called()
        self.assertEqual(receiver.spent, {})

    def test_reordering_never_spends_gaps(self):
        for order in permutations((6, 7, 8)):
            with self.subTest(order=order):
                receiver = self.receiver(attempts=3)
                expected = {}
                for seq in order:
                    start = 32 + (seq - 7) * 3
                    raw = encode(replace(FRAME, sequence=seq, offset=start))
                    expected[seq] = (start, start + 3)
                    self.assertEqual(receiver.receive(raw), Decision('accepted', 3-len(expected), ('A', '✓')))
                    self.assertEqual(receiver.spent, expected)
                    self.assertEqual(receiver.receive(raw), Decision('replay', 3-len(expected)))
        self.assertEqual(self.verify.call_count, 18)
        self.assertEqual(self.plaintext.call_count, 18)

    def test_sequence_and_interval_are_independent_checks(self):
        receiver = self.receiver()
        self.assertIsNotNone(receiver.receive(RAW).display)
        self.assertEqual(receiver.receive(encode(replace(FRAME, offset=0))), Decision('replay', 1))
        for left, right in ((30, 33), (32, 35), (33, 34), (34, 37), (31, 36)):
            raw = encode(replace(FRAME, sequence=8, offset=left, ciphertext=bytes(right-left)))
            with self.subTest(interval=(left, right)):
                self.assertEqual(receiver.receive(raw), Decision('overlap', 1))
        self.assertEqual(receiver.spent, {7: (32, 35)})
        self.verify.assert_called_once()
        self.plaintext.assert_called_once()

    def test_bad_tag_can_deny_delivery_without_spending_a_range(self):
        self.verify.return_value = False
        receiver = self.receiver()
        self.assertEqual(receiver.receive(BAD), Decision('invalid tag', 1))
        self.assertEqual(receiver.receive(BAD), Decision('invalid tag', 0))
        self.verify.return_value = True
        self.assertEqual(receiver.receive(RAW), Decision('exhausted', 0))
        self.assertEqual(self.verify.call_count, 2)
        self.assertEqual(receiver.spent, {})
        self.plaintext.assert_not_called()

    def test_interrupted_check_keeps_only_the_debit(self):
        receiver = self.receiver()
        self.verify.side_effect = [InterruptedError(), True]
        self.assertEqual(receiver.receive(RAW), Decision('interrupted', 1))
        self.assertEqual(receiver.spent, {})
        self.plaintext.assert_not_called()
        self.assertEqual(receiver.receive(RAW), Decision('accepted', 0, ('A', '✓')))

    def test_no_eviction_when_records_fill(self):
        receiver = self.receiver(records=1)
        self.assertIsNotNone(receiver.receive(RAW).display)
        fresh = encode(replace(FRAME, sequence=6, offset=29))
        self.assertEqual(receiver.receive(fresh), Decision('records full', 1))
        self.assertEqual(receiver.receive(RAW), Decision('replay', 1))
        self.assertEqual(receiver.spent, {7: (32, 35)})
        self.verify.assert_called_once()

    def test_local_expiry_and_uncertainty(self):
        for flag in ('expired', 'halted'):
            for stage in ('arrival', 'verify', 'plaintext'):
                with self.subTest(flag=flag, stage=stage):
                    receiver = self.receiver()

                    def verify(data, tag):
                        if stage == 'verify':
                            setattr(receiver, flag, True)
                        return True

                    def plaintext(frame):
                        if stage == 'plaintext':
                            setattr(receiver, flag, True)
                        return b'abc'

                    self.verify.side_effect = verify
                    self.plaintext.side_effect = plaintext
                    if stage == 'arrival':
                        setattr(receiver, flag, True)
                    refusal = Decision(flag, 2 if stage == 'arrival' else 1)
                    self.assertEqual(receiver.receive(RAW), refusal)
                    self.assertEqual(receiver.receive(RAW), refusal)
                    self.assertEqual(receiver.spent, {7: (32, 35)} if stage == 'plaintext' else {})
        self.assertEqual(self.verify.call_count, 4)
        self.assertEqual(self.plaintext.call_count, 2)

    def test_bad_plaintext_stays_spent(self):
        for data, reason in ((b'\xed\xa0\x80', 'invalid UTF-8'), (b'ok', 'invalid plaintext')):
            with self.subTest(reason=reason):
                receiver = self.receiver()
                self.plaintext.return_value = data
                self.assertEqual(receiver.receive(RAW), Decision(reason, 1))
                self.assertEqual(receiver.receive(RAW), Decision('replay', 1))
                self.assertEqual(receiver.spent, {7: (32, 35)})

    def test_observer_detects_a_tag_only_verifier(self):
        for altered in (replace(FRAME, offset=31), replace(FRAME, ciphertext=b'xyz')):
            raw = encode(altered)
            with self.subTest(altered=altered):
                self.verify.side_effect = lambda data, tag: (data, tag) == (RAW[:40], RAW[40:])
                receiver = self.receiver()
                self.assertEqual(receiver.receive(raw), Decision('invalid tag', 1))
                self.assertEqual(receiver.receive(RAW), Decision('accepted', 0, ('A', '✓')))
                self.verify.side_effect = lambda data, tag: tag == FRAME.tag
                broken = self.receiver()
                self.assertEqual(broken.receive(raw).display, ('A', '✓'))
                self.assertIsNone(broken.receive(RAW).display)

    def test_inclusive_pool_sizes_and_opposite_inbound_direction(self):
        limit = 2**64
        receiver = self.receiver(peer='B', direction=1, slots=limit, data_bytes=limit)
        raw = encode(replace(FRAME, direction=1, sequence=limit-1, offset=limit-3))
        self.assertEqual(receiver.receive(raw), Decision('accepted', 1, ('B', '✓')))
        self.assertEqual(receiver.spent, {limit-1: (limit-3, limit)})

    def test_reject_invalid_provisioning(self):
        for field, value in (('attempts', -1), ('attempts', float('inf')), ('records', False),
                             ('data_bytes', -1), ('slots', 2**64+1), ('direction', True),
                             ('context_id', bytes(15)), ('peer', '')):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.receiver(**{field: value})
