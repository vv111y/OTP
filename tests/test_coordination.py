from contextlib import contextmanager
import unittest

from allocation import Exhausted
from experiments.communications.coordination import Coordinator, Observation
from experiments.communications.negotiation import Refused
from reference.communications.interop import public_fixture
from reference.communications.message import Context, Field
from reference.communications.structured_interop import structured_pairs

OLD, CURRENT, NEXT = (bytes([n]) * 16 for n in range(3))


@contextmanager
def endpoints(*bindings, limit=8, reverse=8):
    specs = tuple(Context(cid, profile, (4096, 4096), (8, reverse), (9, reverse))
                  for cid, profile in bindings or [(CURRENT, 'message/1')])
    material = b''.join(public_fixture(c.data_bytes, c.slots, c.context_id) for c in specs)
    with structured_pairs(specs, material) as pairs:
        a, b = (Coordinator(b'synthetic-pair01', role, pairs, specs[0].context_id, limit=limit)
                for role in ('A', 'B'))
        yield a, b, pairs


class CoordinationTests(unittest.TestCase):
    def test_lost_agreement_delayed_text_and_mapping_rollback(self):
        with endpoints((OLD, 'text/1'), (CURRENT, 'message/1')) as (a, b, (old, new)):
            delayed = old.a.send('literal')
            p = a.propose(CURRENT, consent=True)
            saved = a.checkpoint()
            receipt = b.agree(p, authenticated_peer='A', consent=True)
            ref, record = b.ask('early', 'recipient', expiry=10)
            before = new.a.state()
            with self.assertRaises(Refused):
                a.receive(CURRENT, record)
            with self.assertRaises(Refused):
                a.ask('premature', 'device')
            self.assertEqual(new.a.state(), before)
            a.confirm(receipt, authenticated_peer='B')
            latest = a.checkpoint()
            with self.assertRaises(Refused):
                a.confirm(receipt, authenticated_peer='B')
            with self.assertRaises(Refused):
                a.restart(saved)
            with self.assertRaises(Refused):
                a.receive(CURRENT, record)
            a.restart(latest)
            self.assertEqual(a.receive(CURRENT, record).reference, ref)
            literal = b.receive(OLD, delayed).decision.presentation
            self.assertEqual((literal.content, literal.metadata), ('literal', None))
            self.assertTrue(a.act(ref, trusted_interval=(8, 9), consent=True).simulated_effect)

    def test_action_instant_and_independent_deadline(self):
        with endpoints() as (a, b, (pair,)):
            ref, record = a.ask('alert', 'device', expiry=90, deadline=85)
            d = b.receive(CURRENT, record, trusted_interval=(80, 80)).decision
            self.assertEqual(d.presentation.metadata.validity, 'within-validity')
            before = pair.b.state()
            for interval in (None, (90, 91), (91, 90), (True, 90)):
                with self.assertRaises(Refused):
                    b.act(ref, consent=True, trusted_interval=interval)
            with self.assertRaises(Refused):
                b.act(ref, trusted_interval=(90, 90))
            with self.assertRaises(ValueError):
                b.respond(ref, consent=True, trusted_interval=(90, 90))
            self.assertEqual(b.act(ref, consent=True, trusted_interval=(89, 90)),
                             Observation('committed', True))
            b.restart(b.checkpoint())
            with self.assertRaises(Refused):
                b.act(ref, consent=True, trusted_interval=(90, 90))
            self.assertEqual(pair.b.state(), before)
            self.assertEqual(a.status(ref, trusted_interval=(91, 91)).status, 'overdue, receipt unknown')

    def test_expired_unknown_and_inconsistent(self):
        with endpoints() as (a, b, (pair,)):
            for content, expiry, arrival in [('delay', 5, (4, 4)), ('old', 5, (6, 6)), ('none', None, None)]:
                ref, record = a.ask(content, 'device', expiry=expiry)
                b.receive(CURRENT, record, trusted_interval=arrival)
                for t in ((6, 6), (5, 5)):
                    with self.assertRaises(Refused):
                        b.act(ref, consent=True, trusted_interval=t)
            for first, second in ((b.act, b.respond), (b.respond, b.act)):
                record = pair.a.send((Field(1, '!', first.__name__), Field(3, '!', '7'),
                                      Field(4, '!', '10'), Field(5, '!', 'device')))
                ref = b.receive(CURRENT, record).reference
                stale = b.checkpoint()
                with self.assertRaisesRegex(Refused, 'inconsistent'):
                    first(ref, consent=True, trusted_interval=(6, 6))
                latest = b.checkpoint()
                with self.assertRaises(Refused):
                    b.restart(stale)
                b.restart(latest)
                for operation in (second, first):
                    with self.assertRaisesRegex(Refused, 'inconsistent'):
                        operation(ref, consent=True, trusted_interval=(8, 8))
            self.assertEqual(pair.b.state()[1].slots, 0)

    def test_reordering_fresh_duplicates_and_retirement(self):
        with endpoints((CURRENT, 'message/1'), (NEXT, 'message/1')) as (a, b, (first, second)):
            older, x = a.ask('event-1', 'device', expiry=12)
            newer, y = a.ask('event-1', 'device', expiry=9)
            self.assertEqual(b.receive(CURRENT, y).reference, newer)
            self.assertEqual(b.receive(CURRENT, x).event, 'duplicate logical request')
            self.assertEqual(b.receive(CURRENT, y).decision.reason, 'replay')
            state = first.b.state()[2]
            self.assertEqual((state.remaining, len(state.spent)), (7, 2))
            with self.assertRaises(Refused):
                b.respond(older, consent=True, trusted_interval=(7, 7))
            p = a.propose(NEXT, consent=True)
            a.confirm(b.agree(p, authenticated_peer='A', consent=True), authenticated_peer='B')
            saved = b.checkpoint()
            b.retire(CURRENT)
            latest = b.checkpoint()
            with self.assertRaises(Refused):
                b.restart(saved)
            with self.assertRaises(Refused):
                b.act(newer, consent=True, trusted_interval=(8, 8))
            b.restart(latest)
            with self.assertRaisesRegex(Refused, 'retired'):
                b.act(newer, consent=True, trusted_interval=(8, 8))
            with self.assertRaisesRegex(Refused, 'retired'):
                b.respond(newer, consent=True, trusted_interval=(8, 8))
            again, z = a.ask('event-1', 'recipient', expiry=20)
            self.assertEqual(b.receive(NEXT, z).event, 'duplicate logical request')
            with self.assertRaises(Refused):
                b.act(again, consent=True, trusted_interval=(8, 8))
            self.assertEqual(first.b.state()[2], state)
            self.assertEqual(len(second.b.state()[2].spent), 1)

    def test_interruption_before_and_after_effect(self):
        with endpoints() as (a, b, (pair,)):
            for point, effect in (('before effect', False), ('after effect', True)):
                ref, record = a.ask(point, 'device', expiry=10)
                b.receive(CURRENT, record)
                before = pair.b.state()
                stale = b.checkpoint()
                seen = b.act(ref, consent=True, trusted_interval=(8, 8), interrupt=point)
                self.assertEqual(seen, Observation('interrupted', effect))
                latest = b.checkpoint()
                with self.assertRaises(Refused):
                    b.act(ref, consent=True, trusted_interval=(8, 8))
                with self.assertRaises(Refused):
                    b.restart(stale)
                b.restart(latest)
                self.assertEqual(b.outcome(ref), 'uncertain')
                with self.assertRaises(Refused):
                    b.act(ref, consent=True, trusted_interval=(9, 9))
                self.assertEqual(pair.b.state(), before)
                self.assertEqual(b.receive(CURRENT, record).decision.reason, 'replay')

    def test_lost_request_and_mismatched_reply(self):
        with endpoints() as (a, b, (pair,)):
            lost, _ = a.ask('missing', 'device', deadline=8)
            ref, record = a.ask('present', 'recipient', deadline=8, expiry=10)
            b.receive(CURRENT, record)
            wrong = pair.b.send((Field(1, '!', 'OTP-REPLY/1 device\n'), Field(7, '!', ref)))
            self.assertEqual(a.receive(CURRENT, wrong).event, 'unmatched')
            self.assertEqual(a.status(ref).status, 'receipt unknown')
            reply = b.respond(ref, consent=True, trusted_interval=(8, 8))
            self.assertEqual(a.receive(CURRENT, reply, trusted_interval=(9, 9)).event, 'matched')
            self.assertEqual(a.status(ref).status, 'late')
            self.assertEqual(a.status(lost, trusted_interval=(9, 9)).status, 'overdue, receipt unknown')
            self.assertEqual(b.outcome(ref), 'pending')
            self.assertEqual(pair.b.state()[1].slots, 2)

    def test_no_return_path_and_capacity(self):
        with endpoints(limit=1, reverse=0) as (a, b, (pair,)):
            ref, record = a.ask('one', 'recipient', expiry=12)
            b.receive(CURRENT, record)
            with self.assertRaises(Exhausted):
                b.respond(ref, consent=True, trusted_interval=(9, 9))
            self.assertEqual(a.status(ref).status, 'receipt unknown')
            with self.assertRaises(ValueError):
                a.ask('two', 'recipient')
            raw = pair.a.send((Field(1, '!', 'two'), Field(5, '!', 'device')))
            self.assertEqual(b.receive(CURRENT, raw).event, 'capacity reached')
            self.assertEqual(len(pair.b.state()[2].spent), 2)
            self.assertEqual(pair.b.state()[1].slots, 0)
            self.assertTrue(b.act(ref, consent=True, trusted_interval=(9, 9)).simulated_effect)
