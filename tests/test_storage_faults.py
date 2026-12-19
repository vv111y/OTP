from dataclasses import replace
import unittest

from experiments.lifecycle.storage_faults import PAIR, Store, Write, packet, replay
from experiments.provisioning.manifest import Refused, layout


class StorageFaultTests(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.store = Store(self.events.append)

    def check_halt(self, store):
        before = list(self.events)
        for _ in range(2):
            self.assertFalse(store.restart())
            self.assertFalse(store.send(1))
            self.assertFalse(store.receive(packet()))
        self.assertTrue(store.inhibited)
        self.assertEqual(self.events, before)

    def test_pairing_interrupted_after_first_activation(self):
        s = Store(self.events.append, interrupt_pairing=True)
        self.assertEqual(s.ledger.status(PAIR.batch), 'quarantined')
        for role, device in zip(('A', 'B'), PAIR.devices):
            with self.assertRaises(Refused):
                s.ledger.ready(PAIR.batch, role, device, PAIR, compared=True,
                               confirmed=True, initialized=True)
        self.check_halt(s)

    def test_binding_checks_even_when_capacities_match(self):
        b = self.store.pool
        swapped = PAIR.regions[2:] + PAIR.regions[:2]
        for wrong in (replace(b, outbound=1), replace(b, generation=0),
                      replace(b, manifest=replace(PAIR, regions=swapped)),
                      replace(b, manifest=replace(PAIR, profile='message/1'))):
            s = Store(self.events.append)
            s.pool = wrong
            self.check_halt(s)
            s.pool = b
            self.check_halt(s)

    def test_matching_values_with_wrong_types_are_not_exact_images(self):
        s = self.store
        s.image = replace(s.image, offset=False)
        self.check_halt(s)
        s = Store(self.events.append)
        m = replace(PAIR, context=bytearray(PAIR.context))
        s.pool = replace(s.pool, manifest=m)
        self.check_halt(s)
        s = Store(self.events.append)
        self.assertTrue(s.receive(packet()))
        s.image = replace(s.image, spent=((False, (0, 3)),))
        self.check_halt(s)

    def test_torn_staging_does_not_fall_back(self):
        for fault, cursors in ((Write.DATA_ONLY, (3, 0)), (Write.SLOT_ONLY, (0, 1))):
            s = Store(self.events.append)
            original = s.image
            self.assertFalse(s.send(3, fault))
            self.assertEqual((s.staged.offset, s.staged.slot), cursors)
            self.assertTrue(s.updating)
            self.assertEqual(s.image, original)
            self.check_halt(s)
        self.assertEqual(self.events, [])

    def test_confirmed_reservation_burns_both_pools(self):
        for prefix in (0, 1, 3):
            events = []
            s = Store(events.append)
            self.assertFalse(s.send(3, cut_after=prefix))
            self.assertEqual(events, [('release', 0, 0, prefix)] if prefix else [])
            self.assertEqual((s.image.offset, s.image.slot), (3, 1))
            self.assertTrue(s.restart())
            self.assertTrue(s.send(3))
            self.assertEqual(events[-1], ('release', 1, 3, 6))
            self.assertFalse(s.send(1))
            self.assertEqual((s.image.offset, s.image.slot), (6, 2))
        self.assertTrue(self.store.send(12))
        self.assertFalse(self.store.send(1))
        self.assertEqual(self.store.image.slot, 1)

    def test_asymmetric_direction_and_structure(self):
        m = replace(PAIR, data_bytes=(3, 1), slots=(1, 0), usable=4169,
                    regions=layout((3, 1), (1, 0)))
        s = Store(self.events.append, manifest=m, outbound=1)
        self.assertFalse(s.send(1))
        for bad in (b'', packet(), packet(offset=1, direction=0), packet(sequence=1, direction=0)):
            self.assertFalse(s.receive(bad))
        self.assertEqual(self.events, [])
        self.assertTrue(s.receive(packet(direction=0)))

    def test_full_storage_and_revision_headroom(self):
        s = self.store
        self.assertTrue(s.receive(packet()))
        prior = s.image
        s.full = True
        self.assertFalse(s.receive(packet(1, 3)))
        self.assertFalse(s.send(3))
        self.assertFalse(s.retire())
        s.full = False
        self.check_halt(s)
        self.assertEqual(s.image, prior)
        self.assertEqual(self.events, [('verify', 1), ('display', 0)])
        s = Store(self.events.append, last_revision=1)
        self.assertFalse(s.receive(packet()))
        self.assertEqual(s.image.debits, 0)
        self.assertTrue(s.send(1))
        self.assertFalse(s.send(1))
        self.assertEqual(s.image.revision, 1)

    def test_uncertainty_before_each_dependent_effect(self):
        for phase in ('send', 'debit', 'spend'):
            for fault in (Write.LOST, Write.STORED):
                with self.subTest(phase=phase, fault=fault):
                    self.events.clear()
                    s = Store(self.events.append)
                    if phase == 'send':
                        self.assertFalse(s.send(3, fault))
                    else:
                        self.assertFalse(s.receive(packet(), **{phase: fault}))
                    stored = int(fault == Write.STORED)
                    self.assertEqual((s.image.offset, s.image.slot),
                                     (3 * stored, stored) if phase == 'send' else (0, 0))
                    self.assertEqual(s.image.debits, dict(send=0, debit=stored, spend=1)[phase])
                    self.assertEqual(len(s.image.spent), stored if phase == 'spend' else 0)
                    self.assertEqual(self.events, [('verify', 1)] if phase == 'spend' else [])
                    self.check_halt(s)

    def test_denied_or_interrupted_verification(self):
        for kwargs, debits, checks in ((dict(debit=Write.BEFORE), 0, 0),
                                       (dict(debit=Write.AFTER), 1, 0),
                                       (dict(spend=Write.BEFORE), 1, 1),
                                       (dict(valid=False), 1, 1)):
            events = []
            s = Store(events.append)
            self.assertFalse(s.receive(packet(), **kwargs))
            self.assertTrue(s.restart())
            self.assertEqual((s.image.debits, s.image.spent), (debits, ()))
            self.assertEqual(events, [('verify', 1)] * checks)
            self.assertTrue(s.receive(packet()))
            self.assertEqual(events[-2:], [('verify', debits + 1), ('display', 0)])

    def test_no_replay_after_committed_spend_without_display(self):
        s = self.store
        self.assertFalse(s.receive(packet(), spend=Write.AFTER))
        self.assertTrue(s.restart())
        self.assertEqual(s.image.spent, ((0, (0, 3)),))
        self.assertFalse(s.receive(packet()))
        self.assertFalse(s.receive(packet(1, 2)))
        self.assertEqual((s.image.debits, self.events), (1, [('verify', 1)]))

    def test_budget_and_out_of_order(self):
        s = self.store
        for _ in range(3):
            self.assertFalse(s.receive(packet(), valid=False))
        self.assertTrue(s.restart())
        self.assertFalse(s.receive(packet()))
        self.assertEqual(self.events, [('verify', n) for n in (1, 2, 3)])
        self.assertEqual(s.image.spent, ())
        s = Store(self.events.append)
        self.assertFalse(s.receive(packet(), valid=False))
        self.assertTrue(s.receive(packet(1, 3)))
        self.assertTrue(s.restart())
        self.assertTrue(s.receive(packet()))
        self.assertEqual((s.image.debits, len(s.image.spent)), (3, 2))

    def test_mixed_images_same_revision(self):
        for changes in (dict(debits=0), dict(spent=()), dict(offset=0), dict(slot=0)):
            s = Store(self.events.append)
            self.assertTrue(s.send(3))
            self.assertTrue(s.receive(packet()))
            s.image = replace(s.image, **changes)
            self.check_halt(s)

    def test_retirement_and_fresh_issue(self):
        new = replace(PAIR, batch='P2', context=bytes(16))
        for stale in ('image', 'pool', None):
            s = Store(self.events.append)
            image, pool = s.image, s.pool
            self.assertTrue(s.retire())
            self.assertEqual(s.ledger.status(PAIR.batch), 'retired')
            self.assertFalse(s.restart())
            self.assertFalse(s.send(1))
            s.reissue(new)
            self.assertEqual(s.ledger.status(PAIR.batch), 'retired')
            self.assertEqual(s.ledger.status(new.batch), 'active')
            self.assertTrue(s.restart())
            if stale:
                setattr(s, stale, image if stale == 'image' else pool)
                self.check_halt(s)
            else:
                self.assertTrue(s.send(1))
                self.assertFalse(s.receive(packet()))
                self.assertTrue(s.retire())
                with self.assertRaises(Refused):
                    s.reissue(PAIR)

    def test_observer_checks_actual_commits_and_rollback_control(self):
        def record(event):
            image = s.image
            if event[0] == 'release':
                self.assertEqual((image.slot, image.offset), (event[1] + 1, event[3]))
            elif event[0] == 'verify':
                self.assertEqual(event[1], image.debits)
                self.assertEqual(image.spent, ())
            elif event[0] == 'display':
                self.assertEqual(image.spent, ((event[1], (0, 3)),))
            self.events.append(event)

        s = Store(record)
        self.assertTrue(s.send(3))
        self.assertTrue(s.receive(packet()))
        expected = [('release', 0, 0, 3), ('verify', 1), ('display', 0)]
        self.assertEqual(self.events, expected)
        self.assertEqual(replay(False), expected)
        self.assertEqual(replay(True), expected * 2)
