from dataclasses import replace
from struct import pack
import unittest

from experiments.lifecycle.storage_faults import Binding, Image, Store, Write
from experiments.provisioning.manifest import Manifest, Refused, Region


DEVICES = ('fixture-a', 'fixture-b')
PAIR = Manifest('trial', b'V2.4-fixture-001', 'meeting', DEVICES, 'text/1', 'dummy',
                (10, 10), (2, 3), (4, 2), 20845,
                (Region(0, 'data', 0, 10), Region(0, 'authentication', 10, 8340),
                 Region(1, 'data', 8340, 8350), Region(1, 'authentication', 8350, 20845)))


def inbound(sequence, offset, size):
    return pack('>BBB16sQQH', 1, 1, 0, PAIR.context, sequence, offset, size) + bytes(size + 16)


EARLY = inbound(0, 0, 3)
LATE = inbound(1, 3, 2)
LOCAL = Binding(PAIR, 1, 1)
CHECKPOINT = Image(LOCAL, 2, 2, 1, 1)
COMMITTED = Image(LOCAL, 5, 6, 2, 2, ((1, (3, 5)),))
PREFIX = [('release', 0, 0, 1), ('verify', 1)]
BURST = [('release', 1, 2, 6), ('verify', 2), ('display', 1)]


class SoftwareFaultBoundaries(unittest.TestCase):
    def halted(self, store):
        for _ in range(2):
            self.assertFalse(store.restart())
            self.assertFalse(store.send(1))
            self.assertFalse(store.receive(EARLY))
            self.assertTrue(store.inhibited)

    def test_interrupted_activation_cannot_be_completed(self):
        events = []
        store = Store(events.append, manifest=PAIR, outbound=1, interrupt_pairing=True)
        self.assertEqual(store.ledger.status(PAIR.batch), 'quarantined')
        with self.assertRaises(Refused):
            store.ledger.activate(PAIR.batch, 'B', staging_cleared=True)
        self.halted(store)
        self.assertEqual(store.image, Image(LOCAL))
        self.assertEqual(events, [])

    def test_swapped_refill_cannot_be_reissued(self):
        events = []
        store = Store(events.append, manifest=PAIR, outbound=1)
        self.assertTrue(store.retire())
        refill = replace(PAIR, batch='refill', context=b'V2.4-fixture-002')
        left, first, right, second = refill.regions
        swapped = replace(refill, regions=(replace(right, direction=0), first,
                                           replace(left, direction=1), second))
        store.ledger.reserve(refill, DEVICES, source_released=True)
        flags = dict(compared=True, confirmed=True, initialized=True)
        store.ledger.ready('refill', 'A', DEVICES[0], refill, **flags)
        with self.assertRaises(Refused):
            store.ledger.ready('refill', 'B', DEVICES[1], swapped, **flags)
        self.assertEqual(store.ledger.status('refill'), 'quarantined')
        with self.assertRaises(Refused):
            store.reissue(refill)
        self.assertFalse(store.restart())
        self.assertFalse(store.send(1))
        self.assertEqual(store.ledger.status('trial'), 'retired')
        self.assertEqual(events, [])
        store.reissue(replace(PAIR, batch='fresh', context=b'V2.4-fixture-003'))
        self.assertTrue(store.send(1))
        self.assertFalse(store.receive(EARLY))
        self.assertEqual(events, [('release', 0, 0, 1)])

    def begin(self, observe, rollbackable=False):
        store = Store(observe, manifest=PAIR, outbound=1, rollbackable=rollbackable)
        self.assertEqual(store.ledger.status('trial'), 'active')
        self.assertFalse(store.send(2, cut_after=1))
        self.assertFalse(store.receive(LATE, valid=False))
        self.assertEqual(store.image, CHECKPOINT)
        return store

    def test_recovery_and_detached_observation(self):
        spent = ((1, (3, 5)), (0, (0, 3)))
        fill_gap = [('verify', 3), ('display', 0)]
        for mode in ('clean', 'stale', 'mixed', 'rollback'):
            enabled = mode in ('clean', 'rollback')
            expected, extra = {
                'clean': (Image(LOCAL, 8, 10, 3, 3, spent), [('release', 2, 6, 10)] + fill_gap),
                'stale': (COMMITTED, []),
                'mixed': (COMMITTED, []),
                'rollback': (Image(LOCAL, 7, 6, 2, 3, spent), BURST + fill_gap)
            }[mode]
            events, notes = [], []

            def dissent(event):
                notes.append(event)
                return False

            for observe in (lambda event: None, events.append, lambda event: True, dissent):
                with self.subTest(mode=mode, observer=observe):
                    store = self.begin(observe, mode == 'rollback')
                    saved = store.image
                    self.assertTrue(store.send(4))
                    self.assertTrue(store.receive(LATE))
                    self.assertEqual(store.image, COMMITTED)
                    if observe is dissent:
                        self.assertEqual(notes, PREFIX + BURST)
                        notes[:] = [('verify', 999)]
                    if mode in ('stale', 'rollback'):
                        store.image = saved
                    elif mode == 'mixed':
                        store.image = replace(store.image, spent=saved.spent)
                    self.assertEqual(store.restart(), enabled)
                    self.assertEqual(store.send(4), enabled)
                    self.assertEqual(store.receive(LATE), mode == 'rollback')
                    self.assertEqual(store.receive(EARLY), enabled)
                    if not enabled:
                        self.assertTrue(store.inhibited)
                        store.image = COMMITTED
                        self.halted(store)
                    self.assertEqual(store.image, expected)
                    self.assertEqual(store._current, expected)
                    self.assertEqual(store.ledger.status('trial'), 'active')
                    if observe is dissent:
                        self.assertEqual(notes, [('verify', 999)] + extra)
            self.assertEqual(events, PREFIX + BURST + extra)
            for event in events:
                self.assertIs(type(event), tuple)
                self.assertIs(type(event[0]), str)
                self.assertTrue(all(type(n) is int for n in event[1:]))

    def test_uncertain_writes_after_partial_release_and_failed_check(self):
        for phase in ('send', 'debit', 'spend'):
            for fault in (Write.LOST, Write.STORED):
                with self.subTest(phase=phase, fault=fault):
                    events = []
                    store = self.begin(events.append)
                    if phase == 'send':
                        self.assertFalse(store.send(4, fault))
                    else:
                        self.assertFalse(store.receive(LATE, **{phase: fault}))
                    charged = Image(LOCAL, 3, 2, 1, 2)
                    before, after = {
                        'send': (CHECKPOINT, Image(LOCAL, 3, 6, 2, 1)),
                        'debit': (CHECKPOINT, charged),
                        'spend': (charged, Image(LOCAL, 4, 2, 1, 2, ((1, (3, 5)),)))
                    }[phase]
                    expected = before if fault == Write.LOST else after
                    self.halted(store)
                    self.assertEqual(store.image, expected)
                    self.assertEqual(store._current, expected)
                    self.assertEqual(store.updating, fault == Write.LOST)
                    self.assertEqual(events, PREFIX + ([('verify', 2)] if phase == 'spend' else []))


if __name__ == '__main__':
    unittest.main()
