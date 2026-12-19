from contextlib import contextmanager
import unittest

from allocation import Exhausted
from experiments.communications.codec import decode
from experiments.communications.requests import Outcome, Requests
from reference.communications.interop import public_fixture
from reference.communications.message import Context, Field
from reference.communications.structured_interop import structured_pairs


@contextmanager
def endpoints(limit=8, reverse=8):
    c = Context(bytes(range(16)), 'message/1', (4096, 4096), (8, reverse), (9, reverse))
    with structured_pairs((c,), public_fixture(c.data_bytes, c.slots, b'C4.8')) as (pair,):
        yield Requests(pair, 0, limit=limit), Requests(pair, 1, limit=limit), pair


class RequestTests(unittest.TestCase):
    def test_observed_clock_contradiction_closes_reply(self):
        with endpoints() as (a, b, pair):
            for field in (2, 3):
                raw = pair.a.send((Field(1, '!', 'clock'), Field(field, '!', '7'),
                                   Field(4, '!', '10'), Field(5, '!', 'device')))
                ref = b.receive(raw).reference
                with self.assertRaisesRegex(ValueError, 'inconsistent'):
                    b.respond(ref, consent=True, trusted_interval=(6, 6))
                with self.assertRaisesRegex(ValueError, 'no open request'):
                    b.respond(ref, consent=True, trusted_interval=(8, 8))
            self.assertEqual(pair.b.state()[1].slots, 0)

    def test_types_bidirectional_and_independent_allocation(self):
        with endpoints() as (a, b, pair):
            refs = []
            for sender, receiver, kind, body in ((a, b, 'device', ''), (b, a, 'recipient', ''),
                                                  (a, b, 'substantive', 'a\n✓')):
                ref, raw = sender.ask('report', kind)
                refs.append(ref)
                self.assertEqual(receiver.receive(raw).reference, ref)
                direction = 1 - decode(raw).frame.direction
                peer = (pair.a, pair.b)[direction]
                before = peer.state()[1]
                with self.assertRaises(ValueError):
                    receiver.respond(ref, body=body)
                with self.assertRaises(ValueError):
                    receiver.respond(ref, consent=True, body='' if body else 'x')
                self.assertEqual(peer.state()[1], before)
                reply = receiver.respond(ref, consent=True, body=body)
                frame = decode(reply).frame
                self.assertEqual((frame.direction, frame.offset, frame.sequence),
                                 (direction, before.data_bytes, before.slots))
                after = peer.state()[1]
                self.assertEqual(after.auth_bytes - before.auth_bytes, 4165)
                self.assertEqual(after.data_bytes - before.data_bytes, len(reply) - 53)
                self.assertEqual(sender.receive(reply).event, 'matched')
                self.assertEqual(sender.status(ref), Outcome(kind, 'no deadline', body))
                self.assertEqual(sender.receive(reply).decision.reason, 'replay')
                with self.assertRaises(ValueError):
                    receiver.respond(ref, consent=True, body=body)
            self.assertEqual(len(set(refs)), 3)

    def test_loss_uncertainty_and_delayed_arrival(self):
        with endpoints() as (a, b, pair):
            lost, _ = a.ask('lost', 'device', deadline=5)
            self.assertEqual(a.status(lost, trusted_interval=(6, 6)).status, 'overdue, receipt unknown')
            for t, expectation in (((5, 5), 'on time'), ((6, 6), 'late'), ((5, 6), 'timing unknown')):
                ref, raw = a.ask('report', 'device', deadline=5, expiry=10)
                b.receive(raw, trusted_interval=(4, 4))
                with self.assertRaises(ValueError):
                    b.respond(ref, consent=True, trusted_interval=(5, 6))
                reply = b.respond(ref, consent=True, trusted_interval=(5, 5))
                self.assertEqual(a.status(ref, trusted_interval=t), a.status(lost, trusted_interval=t))
                a.receive(reply, trusted_interval=t)
                self.assertEqual(a.status(ref, trusted_interval=(99, 99)).status, expectation)
            ref, raw = a.ask('old', 'recipient', deadline=12, expiry=5)
            b.receive(raw, trusted_interval=(5, 5))
            with self.assertRaises(ValueError):
                b.respond(ref, consent=True, trusted_interval=(6, 6))
            self.assertEqual(pair.b.state()[1].slots, 3)

    def test_expired_on_arrival_cannot_revive(self):
        with endpoints() as (a, b, pair):
            for limits in (dict(deadline=5), dict(expiry=5)):
                ref, raw = a.ask('old', 'device', **limits)
                b.receive(raw, trusted_interval=(6, 6))
                with self.assertRaises(ValueError):
                    b.respond(ref, consent=True, trusted_interval=(5, 5))
            self.assertEqual(pair.b.state()[1].slots, 0)
            ref, raw = a.ask('uncertain', 'device', deadline=5)
            b.receive(raw, trusted_interval=(5, 6))
            with self.assertRaises(ValueError):
                b.respond(ref, consent=True)
            self.assertEqual(a.receive(b.respond(ref, consent=True, trusted_interval=(5, 5))).event,
                             'matched')

    def test_expired_attempt_cannot_revive(self):
        with endpoints() as (a, b, pair):
            for limits in (dict(deadline=5), dict(expiry=5), dict(expiry=7, deadline=5)):
                ref, raw = a.ask('report', 'device', **limits)
                b.receive(raw, trusted_interval=(4, 4))
                for interval in ((6, 6), (5, 5)):
                    with self.assertRaises(ValueError):
                        b.respond(ref, consent=True, trusted_interval=interval)
            self.assertEqual(pair.b.state()[1].slots, 0)

    def test_concurrent_requests_and_fresh_duplicate(self):
        with endpoints() as (a, b, pair):
            r1, first = a.ask('first', 'substantive')
            r2, second = a.ask('second', 'substantive')
            b.receive(second)
            b.receive(first)
            a.receive(b.respond(r2, consent=True, body='two'))
            second_reply = pair.b.send((Field(1, '!', 'OTP-REPLY/1 substantive\nchanged'),
                                        Field(7, '!', r2)))
            self.assertEqual(a.receive(second_reply).event, 'already matched')
            self.assertEqual(a.status(r2).body, 'two')
            self.assertEqual(a.status(r1).status, 'receipt unknown')
            a.receive(b.respond(r1, consent=True, body='one'))
            self.assertEqual(a.status(r1).body, 'one')

    def test_no_return_and_capacity(self):
        with endpoints(limit=1, reverse=0) as (a, b, pair):
            ref, raw = a.ask('report', 'device')
            self.assertEqual(b.receive(raw).event, 'requested')
            with self.assertRaises(Exhausted):
                b.respond(ref, consent=True)
            self.assertEqual(a.status(ref).status, 'receipt unknown')
            with self.assertRaises(ValueError):
                a.ask('second', 'recipient')
            another = pair.a.send((Field(1, '!', 'again'), Field(5, '!', 'device')))
            self.assertEqual(b.receive(another).event, 'capacity reached')
            self.assertEqual(pair.b.state()[1].slots, 0)

    def test_genuine_wrong_replies_do_not_settle_or_recurse(self):
        with endpoints() as (a, b, pair):
            ref, raw = a.ask('report', 'device')
            self.assertEqual(b.receive(raw).reference, ref)
            answer = 'OTP-REPLY/1 device\n'
            for target, label in (('f' * 32 + ref[32:], answer), (ref.replace('/0/', '/1/'), answer),
                                  (ref[:-1] + '1', answer), (ref, 'ordinary update'),
                                  (ref, 'OTP-REPLY/1 recipient\n')):
                bad = pair.b.send((Field(1, '!', label), Field(7, '!', target)))
                self.assertEqual(a.receive(bad).event, 'unmatched')
            recursive = pair.b.send((Field(1, '!', answer), Field(5, '!', 'device'), Field(7, '!', ref)))
            self.assertEqual(a.receive(recursive).event, 'recursive or ambiguous')
            self.assertEqual(pair.a.state()[1].slots, 1)
            valid = b.respond(ref, consent=True)
            edited = valid[:-1] + bytes([valid[-1] ^ 1])
            self.assertEqual(a.receive(edited).decision.reason, 'invalid tag')
            self.assertEqual(a.status(ref).status, 'receipt unknown')
            self.assertEqual(a.receive(valid).event, 'matched')
            self.assertEqual(pair.a.state()[2].remaining, 0)
