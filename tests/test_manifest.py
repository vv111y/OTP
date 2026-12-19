from dataclasses import replace
import unittest

from experiments.provisioning.manifest import Ledger, Manifest, Refused, Region, layout


PAIR = ('unit-1', 'unit-2')
P1 = Manifest('P1', bytes(range(16)), 'S1', PAIR, 'text/1', 'eligible-1',
              (12, 12), (2, 2), (3, 3), 16684,
              (Region(0, 'data', 0, 12), Region(0, 'authentication', 12, 8342),
               Region(1, 'data', 8342, 8354), Region(1, 'authentication', 8354, 16684)))
P2 = replace(P1, batch='P2', context=bytes(16), profile='message/1')
CHECKS = dict(compared=True, confirmed=True, initialized=True)


def stage(book, m):
    book.reserve(m, m.devices, source_released=True)
    for role, device in zip(('A', 'B'), m.devices):
        book.ready(m.batch, role, device, m, **CHECKS)


def finish(book, m):
    for role in ('A', 'B'):
        book.activate(m.batch, role, staging_cleared=True)


class ManifestTests(unittest.TestCase):
    def test_ceremony_and_asymmetric_refill(self):
        book = Ledger()
        self.assertEqual(layout(P1.data_bytes, P1.slots), P1.regions)
        stage(book, P1)
        self.assertEqual(book.status('P1'), 'staging')
        book.activate('P1', 'B', staging_cleared=True)
        self.assertEqual(book.status('P1'), 'staging')
        book.activate('P1', 'A', staging_cleared=True)
        self.assertEqual(book.status('P1'), 'active')
        with self.assertRaises(Refused):
            book.activate('P1', 'A', staging_cleared=True)
        m = replace(P2, data_bytes=(3, 0), slots=(1, 0), attempts=(7, 0),
                    usable=4168, regions=layout((3, 0), (1, 0)))
        stage(book, m)
        finish(book, m)
        self.assertEqual((book.status('P1'), book.status('P2')), ('active', 'active'))

    def test_direction_purpose_and_length_even_if_displays_agree(self):
        first, auth, second, last = P1.regions
        for regions in ((replace(first, direction=1), auth, replace(second, direction=0), last),
                        (replace(first, purpose='authentication'), replace(auth, purpose='data'), second, last),
                        (replace(first, start=8342, end=8354), auth, replace(second, start=0, end=12), last),
                        (replace(first, direction=False), auth, second, last),
                        (first, replace(auth, start=13), second, last),
                        (first, replace(auth, start=11), second, last), (first,)):
            with self.assertRaises(Refused):
                replace(P1, regions=regions).validate()
        for change in [dict(usable=16683), dict(usable=16685), dict(attempts=(True, 3)),
                       dict(slots=(0, -1)), dict(data_bytes=(2**64 + 1, 0)),
                       dict(devices=('x', 'x')), dict(context=bytes(15)), dict(envelope='v2')]:
            with self.assertRaises(Refused):
                replace(P1, **change).validate()

    def test_mismatch_or_missing_check_quarantines_both(self):
        for report, role, device, checks in [
                (P1, 'A', PAIR[0], CHECKS), (P1, 'B', PAIR[0], CHECKS),
                (replace(P1, profile='message/1'), 'B', PAIR[1], CHECKS),
                (replace(P1, devices=('unit-1', 'other')), 'B', PAIR[1], CHECKS),
                (replace(P1, regions=P1.regions[::-1]), 'B', PAIR[1], CHECKS),
                (P2, 'B', PAIR[1], CHECKS), (None, 'B', PAIR[1], CHECKS),
                *((P1, 'B', PAIR[1], {**CHECKS, flag: False}) for flag in CHECKS)]:
            book = Ledger()
            book.reserve(P1, PAIR, source_released=True)
            book.ready('P1', 'A', PAIR[0], P1, **CHECKS)
            with self.assertRaises(Refused):
                book.ready('P1', role, device, report, **checks)
            self.assertEqual(book.status('P1'), 'quarantined')
            with self.assertRaises(Refused):
                book.ready('P1', 'B', PAIR[1], P1, **CHECKS)

    def test_interruption_and_no_revival(self):
        for steps in range(4):
            book = Ledger()
            book.reserve(P1, PAIR, source_released=True)
            for role, device in list(zip(('A', 'B'), PAIR))[:steps]:
                book.ready('P1', role, device, P1, **CHECKS)
            if steps == 3:
                book.activate('P1', 'A', staging_cleared=True)
            book.interrupt('P1')
            for retry in (P1, replace(P2, batch='P1'), replace(P2, context=P1.context)):
                with self.assertRaises(Refused):
                    book.reserve(retry, PAIR, source_released=True)
            with self.assertRaises(Refused):
                book.activate('P1', 'B', staging_cleared=True)
            self.assertEqual(book.status('P1'), 'quarantined')

    def test_conflicts_and_loss(self):
        book = Ledger()
        stage(book, P1)
        finish(book, P1)
        stage(book, P2)
        with self.assertRaises(Refused):
            book.reserve(replace(P2, context=P1.context), PAIR, source_released=True)
        self.assertEqual((book.status('P1'), book.status('P2')), ('retired', 'quarantined'))
        book = Ledger()
        stage(book, P1)
        finish(book, P1)
        stage(book, P2)
        book.lose(PAIR[1])
        self.assertEqual((book.status('P1'), book.status('P2')), ('retired', 'quarantined'))
        for m in (P1, P2):
            with self.assertRaises(Refused):
                finish(book, m)
        fresh = replace(P1, batch='P3', context=bytes([3])*16)
        with self.assertRaises(Refused):
            stage(book, fresh)
        replacement = replace(fresh, devices=(PAIR[0], 'unit-3'))
        stage(book, replacement)
        finish(book, replacement)
        self.assertEqual(book.status('P3'), 'active')
        with self.assertRaises(Refused):
            stage(book, replace(replacement, batch='P1', context=bytes([4])*16))

    def test_stale_live_binding_in_device_report(self):
        book = Ledger()
        stage(book, P1)
        finish(book, P1)
        book.reserve(P2, PAIR, source_released=True)
        with self.assertRaises(Refused):
            book.ready('P2', 'A', PAIR[0], P1, **CHECKS)
        self.assertEqual((book.status('P1'), book.status('P2')), ('retired', 'quarantined'))

    def test_inventory_release_and_interlock(self):
        book = Ledger()
        with self.assertRaises(Refused):
            book.reserve(P1, PAIR[::-1], source_released=True)
        with self.assertRaises(Refused):
            book.reserve(P1, PAIR)
        self.assertEqual(book.status('P1'), 'quarantined')
        for ready, cleared in ((False, True), (True, False)):
            book = Ledger()
            if ready:
                stage(book, P1)
            else:
                book.reserve(P1, PAIR, source_released=True)
            with self.assertRaises(Refused):
                book.activate('P1', 'A', staging_cleared=cleared)
            self.assertEqual(book.status('P1'), 'quarantined')
