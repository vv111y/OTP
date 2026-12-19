from dataclasses import FrozenInstanceError, replace
import json
from os import getpid
import unittest
from unittest.mock import patch

from allocation import Exhausted
from experiments.authentication.restart import Snapshot
from experiments.communications.codec import HEADER
from reference.communications import message, structured_interop
from reference.communications.exchange import Usage
from reference.communications.interop import public_fixture
from reference.communications.message import (Context, Field, MessageDecision, Presentation, ProfileError,
                                              encode_message)
from reference.communications.structured_interop import structured_pairs

TEXT = Context(bytes(range(16)), 'text/1', (12, 12), (2, 2), (3, 3))
MSG = Context(bytes(range(16, 32)), 'message/1', (512, 128), (8, 2), (9, 3))
FIELDS = (Field(1, '!', 'Hi ✓'), Field(4, '!', '90'), Field(5, '!', 'device'))


def material(context, label):
    return public_fixture(context.data_bytes, context.slots, label)


class StructuredInteropTests(unittest.TestCase):
    def test_text_vectors_and_bidirectional_accounting(self):
        # Frozen C2.3 records, with the same exact synthetic partitions.
        ab = bytes.fromhex('010100000102030405060708090a0b0c0d0e0f00000000000000000000000000000000000356a5e8aeb743cee4089a522d52abc6b7dfc188')
        ba = bytes.fromhex('010101000102030405060708090a0b0c0d0e0f00000000000000000000000000000000000336b38aff57b63457e047a07d18a43b8ec27e56')
        with structured_pairs((TEXT,), material(TEXT, b'demo')) as (pair,):
            a, b = pair.a, pair.b
            self.assertEqual(len({getpid(), a.state()[0], b.state()[0]}), 3)
            for sender, receiver, peer, text, expected in ((a, b, 'A', 'v1!', ab), (b, a, 'B', '✓', ba)):
                self.assertEqual(sender.send(text), expected)
                self.assertEqual(receiver.receive(expected, permit_action=True),
                                 MessageDecision('accepted', 2, Presentation(peer, text)))
                self.assertEqual(sender.retry(), expected)
                self.assertEqual(receiver.receive(sender.retry()), MessageDecision('replay', 2))
                self.assertEqual(sender.state()[1], Usage(3, 1))
                self.assertEqual(sender.state()[1].auth_bytes, 4165)
                self.assertEqual(receiver.state()[2], Snapshot(2, ((0, (0, 3)),)))
                self.assertEqual(receiver.decode_trace(), (0, None, None))

    def test_genuine_malformed_and_altered_paths_are_distinct(self):
        context = replace(MSG, attempts=(3, 3))
        with structured_pairs((context,), material(context, b'paths')) as (pair,):
            a, b = pair.a, pair.b
            pid = b.state()[0]
            self.assertNotIn(pid, (getpid(), a.state()[0]))
            valid = encode_message(FIELDS).decode()
            # Genuine nonconforming sender via the lower-level C2.3 path.
            bad = a._channel.send(valid + '8 ! 1\nx\n')
            self.assertEqual(a.state()[1], Usage(53, 1))
            self.assertEqual(a.receive(bad), MessageDecision('wrong domain', 3))
            self.assertEqual(a.decode_trace(), (0, None, None))
            self.assertEqual(b.receive(bad[:-1]), MessageDecision('malformed', 3))
            edited = bad[:-1] + bytes([bad[-1] ^ 1])
            self.assertEqual(b.receive(edited), MessageDecision('invalid tag', 2))
            self.assertEqual(b.state()[2], Snapshot(2))
            self.assertEqual(b.decode_trace(), (0, None, None))

            # Observe child output itself, before the driver's reconstruction.
            replies, request = [], b._channel._request
            def observe(raw):
                reply = request(raw)
                replies.append(json.loads(reply))
                return reply
            with patch.object(b._channel, '_request', side_effect=observe):
                refusal = b.receive(bad, trusted_interval=(90, 90), permit_action=True)
            self.assertEqual(refusal, MessageDecision('profile refused', 1))
            self.assertEqual(replies, [dict(reason='profile refused', remaining=1,
                                            presentation=None, action_eligible=False)])
            first = Snapshot(1, ((0, (0, 53)),))
            self.assertEqual(b.state()[2], first)
            self.assertEqual(b.decode_trace(), (1, pid, first))
            self.assertEqual(b.receive(a.retry()), MessageDecision('replay', 1))
            self.assertEqual(b.decode_trace(), (1, pid, first))
            malformed = a._channel.send(valid[:-1])
            self.assertEqual(b.receive(malformed, permit_action=True), MessageDecision('profile refused', 0))
            final = Snapshot(0, ((0, (0, 53)), (1, (53, 97))))
            self.assertEqual(b.state()[2], final)
            self.assertEqual(b.receive(a.send(FIELDS)), MessageDecision('exhausted', 0))
            self.assertEqual(b.decode_trace(), (2, pid, final))
            self.assertEqual(b.state()[1:], (Usage(), final))

    def test_child_interprets_expiry_after_commit_without_automatic_response(self):
        cases = (((90, 90), True, 'within-validity', True), ((91, 91), True, 'expired', False),
                 ((90, 91), True, 'time-unknown', False), (None, True, 'time-unknown', False),
                 ((False, 90), True, 'time-unknown', False), ((90, 90), 1, 'within-validity', False))
        with structured_pairs((MSG,), material(MSG, b'time')) as (pair,):
            a, b = pair.a, pair.b
            for i, (interval, permit, label, eligible) in enumerate(cases, 1):
                raw = a.send(FIELDS)
                self.assertEqual((len(raw), a.retry()), (98, raw))
                self.assertEqual(a.state()[1], Usage(45 * i, i))
                self.assertEqual(a.state()[1].auth_bytes, 4165 * i)
                if i == 1:
                    j = HEADER.size + encode_message(FIELDS).index(b'90')
                    changed = raw[:j] + bytes([raw[j] ^ 1]) + raw[j+1:]
                    self.assertEqual(b.receive(changed), MessageDecision('invalid tag', 8))
                    self.assertEqual(b.decode_trace(), (0, None, None))
                with patch.object(message, 'decode_message', side_effect=AssertionError('parent decode')), \
                     patch.object(structured_interop, 'decode_message', side_effect=AssertionError('parent decode')):
                    result = b.receive(raw, trusted_interval=interval, permit_action=permit)
                self.assertEqual((result.reason, result.remaining, result.presentation.content,
                                  result.presentation.metadata.validity, result.action_eligible),
                                 ('accepted', 8 - i, 'Hi ✓', label, eligible))
                committed = Snapshot(8 - i, tuple((k, (45 * k, 45 * (k + 1))) for k in range(i)))
                self.assertEqual(b.receive(raw), MessageDecision('replay', 8 - i))
                self.assertEqual(b.decode_trace(), (i, b.state()[0], committed))
                self.assertEqual(b.state()[1:], (Usage(), committed))
            reply = b.send((Field(1, '!', '✓'),))
            self.assertEqual(b.state()[1], Usage(20, 1))
            result = a.receive(reply, trusted_interval=(0, 0), permit_action=True)
            self.assertEqual((result.presentation.peer, result.presentation.content,
                              result.presentation.metadata.validity, result.action_eligible),
                             ('B', '✓', 'no-declared-expiry', False))
            self.assertEqual(a.decode_trace(), (1, a.state()[0], Snapshot(2, ((0, (0, 20)),))))

    def test_delayed_literal_binding_and_independent_allocations(self):
        old = replace(TEXT, data_bytes=(45, 0), slots=(1, 0))
        with structured_pairs((old, MSG), material(old, b'old') + material(MSG, b'new')) as (prior, current):
            literal = encode_message(FIELDS).decode()
            delayed = prior.a.send(literal)
            with self.assertRaises(Exhausted):
                prior.a.send('a')
            with self.assertRaises(FrozenInstanceError):
                prior.b.profile = 'message/1'
            self.assertEqual(current.b.receive(delayed), MessageDecision('wrong domain', 9))
            self.assertEqual(current.b.decode_trace(), (0, None, None))
            now = current.a.send(FIELDS)
            self.assertEqual(current.b.receive(now).presentation.content, 'Hi ✓')
            self.assertEqual(prior.b.receive(delayed, trusted_interval=(90, 90), permit_action=True),
                             MessageDecision('accepted', 2, Presentation('A', literal)))
            self.assertEqual(prior.b.decode_trace(), (0, None, None))
            self.assertEqual(prior.b.receive(prior.a.retry()), MessageDecision('replay', 2))
            self.assertEqual((prior.a.state()[1], current.a.state()[1]), (Usage(45, 1), Usage(45, 1)))
        with self.assertRaises(RuntimeError):
            current.a.retry()

    def test_invalid_bindings_and_sender_validation_before_allocation(self):
        with patch.object(structured_interop, 'ProcessPeer', side_effect=AssertionError('premature spawn')):
            for bad in (replace(MSG, context_id=TEXT.context_id), replace(MSG, profile='message/2')):
                with self.assertRaises(ProfileError), structured_pairs((TEXT, bad), material(TEXT, b'old') +
                                                                     material(MSG, b'new')):
                    self.fail('binding accepted')
            with self.assertRaises(ValueError), structured_pairs((MSG,), material(MSG, b'extra') + b'x'):
                self.fail('surplus accepted')
        with structured_pairs((MSG,), material(MSG, b'sender')) as (pair,):
            for bad in ('text', FIELDS + (Field(8, '!', 'x'),), (Field(1, '!', 'a' * 4077),)):
                with self.assertRaises(ProfileError):
                    pair.a.send(bad)
            self.assertEqual(pair.a.state()[1], Usage())
            with self.assertRaises(ValueError):
                pair.a.retry()
            with self.assertRaises(ValueError):
                pair.b.receive(bytearray(b'bad'))


if __name__ == '__main__':
    unittest.main()
