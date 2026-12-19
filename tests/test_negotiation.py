from dataclasses import replace
import unittest

from experiments.communications.negotiation import Agreement, Negotiator, Refused
from reference.communications.interop import public_fixture
from reference.communications.message import Context, Field, encode_message
from reference.communications.structured_interop import structured_pairs


PAIR, OLD, NEW, OTHER, PLAIN, NEXT = (bytes([i]) * 16 for i in range(6))
BINDINGS = ((OLD, 'text/1'), (NEW, 'message/1'), (OTHER, 'message/1'), (PLAIN, 'text/1'),
            (NEXT, 'message/1'))


def peers():
    return tuple(Negotiator(PAIR, role, BINDINGS, OLD) for role in ('A', 'B'))


class NegotiationTests(unittest.TestCase):
    def test_lost_and_reordered_controls_restart_and_stale_serial(self):
        a, b = peers()
        first = a.propose(NEW, consent=True)
        a.restart(a.checkpoint())
        self.assertEqual(a.checkpoint().pending, first)
        self.assertEqual((a.preferred, b.preferred), (OLD, OLD))
        with self.assertRaises(Refused):
            a.propose(OTHER, consent=True)
        ack = b.agree(first, authenticated_peer='A', consent=True)
        b.restart(b.checkpoint())
        self.assertEqual((a.preferred, b.preferred), (OLD, NEW))
        with self.assertRaises(Refused):
            a.profile_for(NEW)
        later = b.propose(OTHER, consent=True)
        with self.assertRaises(Refused):
            a.agree(later, authenticated_peer='B', consent=True)
        self.assertEqual(b.checkpoint().receipt, ack)
        a.confirm(b.checkpoint().receipt, authenticated_peer='B')
        with self.assertRaises(Refused):
            a.confirm(ack, authenticated_peer='B')
        second = a.agree(later, authenticated_peer='B', consent=True)
        b.confirm(second, authenticated_peer='A')
        self.assertEqual((a.preferred, b.preferred), (OTHER, OTHER))
        for stale in (first, replace(first, source=OTHER, target=NEXT)):
            with self.assertRaises(Refused):
                b.agree(stale, authenticated_peer='A', consent=True)

    def test_simultaneous_in_either_delivery_order(self):
        for a_first in (False, True):
            a, b = peers()
            pa, pb = a.propose(NEW, consent=True), b.propose(OTHER, consent=True)
            self.assertNotEqual(pa.exchange_id, pb.exchange_id)
            if a_first:
                ack = b.agree(pa, authenticated_peer='A', consent=True)
            with self.assertRaises(Refused):
                a.agree(pb, authenticated_peer='B', consent=True)
            if not a_first:
                ack = b.agree(pa, authenticated_peer='A', consent=True)
            self.assertIsNone(b.checkpoint().pending)
            a.confirm(ack, authenticated_peer='B')
            self.assertEqual((a.preferred, b.preferred), (NEW, NEW))
            with self.assertRaises(Refused):
                b.confirm(Agreement(pb), authenticated_peer='A')
            next_offer = b.propose(OTHER, consent=True)
            self.assertEqual(next_offer.serial, pb.serial + 1)

    def test_consent_identity_binding_and_transcript(self):
        a, b = peers()
        with self.assertRaises(Refused):
            a.propose(NEW)
        p = a.propose(NEW, consent=True)
        before = b.checkpoint()
        for peer, consent in ((None, True), ('B', True), ('A', 1)):
            with self.assertRaises(Refused):
                b.agree(p, authenticated_peer=peer, consent=consent)
        for changes in (dict(association=NEW), dict(initiator='B'), dict(serial=True),
                        dict(source=OTHER), dict(profile='message/2'), dict(profile='text/1'),
                        dict(target=OLD), dict(target=bytes([8]) * 16)):
            with self.assertRaises(Refused):
                b.agree(replace(p, **changes), authenticated_peer='A', consent=True)
        self.assertEqual(b.checkpoint(), before)
        ack = b.agree(p, authenticated_peer='A', consent=True)
        with self.assertRaises(Refused):
            a.confirm(ack)
        for changed in (replace(p, target=OTHER), replace(p, serial=2), replace(p, serial=True)):
            with self.assertRaises(Refused):
                a.confirm(Agreement(changed), authenticated_peer='B')
        self.assertEqual(a.preferred, OLD)
        a.confirm(ack, authenticated_peer='B')
        for invalid in (OLD, NEW, PLAIN):
            with self.assertRaises(Refused):
                a.propose(invalid, consent=True)
        with self.assertRaises(Refused):
            Negotiator(PAIR, 'A', BINDINGS + ((OLD, 'message/1'),), OLD)

    def test_rollback_halts_until_exact_trusted_restore(self):
        a, b = peers()
        initial = a.checkpoint()
        p = a.propose(NEW, consent=True)
        pending = a.checkpoint()
        a.confirm(b.agree(p, authenticated_peer='A', consent=True), authenticated_peer='B')
        current = a.checkpoint()
        for bad in (None, initial, pending, replace(current, issued=0), b.checkpoint()):
            with self.assertRaises(Refused):
                a.restart(bad)
            with self.assertRaises(Refused):
                a.profile_for(OLD)
            with self.assertRaises(Refused):
                a.propose(OTHER, consent=True)
            a.restart(current)
            self.assertEqual(a.preferred, NEW)

    def test_prior_delayed_literal_with_committed_child_handoffs(self):
        a, b = peers()
        specs = tuple(Context(cid, profile, (64, 0), (1, 0), (1, 0)) for cid, profile in BINDINGS[:2])
        material = b''.join(public_fixture(s.data_bytes, s.slots, s.context_id) for s in specs)
        with structured_pairs(specs, material) as (old, new):
            fields = (Field(1, '!', 'example'),)
            literal = encode_message(fields).decode()
            delayed = old.a.send(literal)
            a.confirm(b.agree(a.propose(NEW, consent=True), authenticated_peer='A', consent=True),
                      authenticated_peer='B')
            current = new.b.receive(new.a.send(fields))
            prior = old.b.receive(delayed)
            self.assertEqual((b.profile_for(new.context_id), current.presentation.content),
                             ('message/1', 'example'))
            self.assertEqual((b.profile_for(old.context_id), prior.presentation.content),
                             ('text/1', literal))
            self.assertEqual((old.b.decode_trace()[0], new.b.decode_trace()[0]), (0, 1))
