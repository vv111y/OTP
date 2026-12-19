import unittest
from dataclasses import replace
from os import getpid
from unittest.mock import patch

from allocation import Exhausted
from experiments.authentication.restart import Snapshot
from experiments.communications.files import CHUNK, Delivery, Limits, chunks, file_pair
from reference.communications.exchange import Usage
from reference.communications.interop import public_fixture
from reference.communications.message import Context


SPEC = Context(bytes(range(16)), 'binary/1', (26000, 4096), (12, 3), (12, 3))
DATA = bytes(range(256)) * 24


def peers(label, limits=Limits(), context=SPEC):
    return file_pair(context, public_fixture(context.data_bytes, context.slots, label), limits=limits)


class FileTests(unittest.TestCase):
    def test_missing_reordered_duplicate_fresh_and_saved_retries(self):
        with peers(b'order') as (a, b):
            self.assertEqual(len({a.state()[0], b.state()[0], getpid()}), 3)
            self.assertEqual(a.start(DATA), 0)
            first, lost, last = (a.send(i) for i in range(3))
            self.assertEqual(list(map(len, (first, lost, last))), [4149, 4149, 245])
            self.assertEqual(b.receive(last), Delivery('pending', 11, 0))
            self.assertEqual(a.retry(), last)
            self.assertEqual(b.receive(a.retry()), Delivery('replay', 11))
            self.assertEqual(b.receive(first), Delivery('pending', 10, 0))
            self.assertEqual(b.receive(a.send(0)), Delivery('duplicate', 9, 0))
            self.assertEqual(b.assembly(), dict(parses=3, staged=3120, pending=1, terminal=0))
            fresh = a.send(1)
            self.assertNotEqual(lost, fresh)
            with patch('experiments.communications.files._parse', side_effect=AssertionError('parent parse')):
                self.assertEqual(b.receive(fresh), Delivery('complete', 8, 0, DATA))
            self.assertEqual(b.receive(lost), Delivery('terminal', 7, 0))
            self.assertEqual(b.assembly(), dict(parses=5, staged=0, pending=0, terminal=1))
            self.assertEqual(a.state()[1], Usage(16576, 5))
            self.assertEqual(a.state()[1].auth_bytes, 20825)
            self.assertEqual(b.state()[2], Snapshot(7, ((2, (8192, 8384)), (0, (0, 4096)),
                                                       (3, (8384, 12480)), (4, (12480, 16576)),
                                                       (1, (4096, 8192)))))

    def test_empty_short_and_directional_ids(self):
        with peers(b'short') as (a, b):
            for sender, receiver, data, cost, left in ((a, b, b'', 64, 11), (b, a, b'\0\xff\x80', 68, 2)):
                sender.start(data)
                raw = sender.send(0)
                self.assertEqual(len(raw), cost + 53)
                self.assertEqual(receiver.receive(raw), Delivery('complete', left, 0, data))
                self.assertEqual(sender.state()[1], Usage(cost, 1))
            self.assertEqual(a.start(b'x'), 1)
            self.assertEqual(b.receive(a.send(0)), Delivery('complete', 10, 1, b'x'))
            self.assertEqual(b.receive(a.cancel()), Delivery('terminal', 9, 1))

    def test_cancel_before_or_during_and_late_data(self):
        with peers(b'cancel') as (a, b):
            for i in (0, 1):
                self.assertEqual(a.start(DATA), i)
                raw = a.send(0)
                if i:
                    self.assertEqual(b.receive(a.send(2)).reason, 'pending')
                cancel = a.cancel()
                self.assertEqual((len(cancel), a.retry()), (117, cancel))
                self.assertEqual(b.receive(cancel).reason, 'cancelled')
                self.assertEqual(b.receive(raw).reason, 'terminal')
                self.assertEqual(b.assembly()['staged'], 0)
                with self.assertRaises(ValueError):
                    a.send(0)

    def test_distinguish_core_and_inner_refusals(self):
        with peers(b'bad') as (a, b):
            a.start(b'\0')
            good = a.send(0)
            bad = good[:-1] + bytes([good[-1] ^ 1])
            self.assertEqual(b.receive(bad), Delivery('invalid tag', 11))
            self.assertEqual(b.state()[2], Snapshot(11))
            self.assertEqual(b.assembly()['parses'], 0)
            header = 'OTP-BIN/1 D 0000000000000000 0000000000000001 00000001 00000000\n'
            invalid = (header+'AB==', header+'AA', header+'AA==\n', header+'-A==',
                       header.replace(' D ', ' C '), header.replace(' 00000001 ', ' 00000002 ')+'AA==',
                       header.replace('00000000\n', '00000001\n')+'AA==', header+'✓', 'ordinary text')
            for i, text in enumerate(invalid, 1):
                self.assertEqual(b.receive(a._channel.send(text)), Delivery('profile refused', 11-i))
            self.assertEqual(b.assembly(), dict(parses=9, pending=0, staged=0, terminal=0))
            self.assertEqual(len(b.state()[2].spent), 9)
            self.assertEqual(b.receive(good), Delivery('complete', 1, 0, b'\0'))

    def test_conflicting_fresh_bytes_or_dimensions_invalidate(self):
        with peers(b'conflict') as (a, b):
            for key, change in enumerate((b'X' * len(DATA), DATA + b'x')):
                a.start(DATA)
                self.assertEqual(b.receive(a.send(0)).reason, 'pending')
                with patch.object(a, '_source', change):
                    self.assertEqual(b.receive(a.send(0)).reason, 'conflict')
                self.assertEqual(b.receive(a.send(1)).reason, 'terminal')
                self.assertEqual(b.assembly()['terminal'], key + 1)
                self.assertEqual(b.assembly()['staged'], 0)

    def test_capacity_keeps_previous_state_and_halts_on_id_exhaustion(self):
        with peers(b'capacity', Limits(pending=1, ids=2)) as (a, b):
            a.start(DATA)
            first, middle, last = (a.send(i) for i in range(3))
            self.assertEqual(b.receive(first).reason, 'pending')
            a.start(b'a')
            self.assertEqual(b.receive(a.send(0)).reason, 'capacity')
            self.assertEqual(b.receive(middle).reason, 'pending')
            self.assertEqual(b.receive(last).content, DATA)
            self.assertEqual(b.receive(a.send(0)).reason, 'terminal')
            a.start(b'b')
            self.assertEqual(b.receive(a.send(0)).reason, 'halted')
            before = b.state()
            self.assertEqual(b.receive(a.send(0)).reason, 'halted')
            self.assertEqual(b.state(), before)
            with self.assertRaises(ValueError):
                b._channel.send('halted')

    def test_aggregate_pressure_preserves_pending_objects(self):
        with peers(b'stage', Limits(staged_bytes=len(DATA))) as (a, b):
            a.start(DATA)
            first, cancel = a.send(0), a.cancel()
            a.start(DATA)
            self.assertEqual(b.receive(first).reason, 'pending')
            self.assertEqual(b.receive(a.send(0)).reason, 'pending')
            self.assertEqual(b.receive(a.send(1)).reason, 'capacity')
            self.assertEqual(b.assembly(), dict(parses=3, pending=2, staged=6048, terminal=0))
            self.assertEqual(b.receive(a.retry()).reason, 'replay')
            self.assertEqual(b.receive(cancel).reason, 'cancelled')
            self.assertEqual(b.assembly()['staged'], CHUNK)
            self.assertEqual(b.receive(a.send(1)).reason, 'pending')
            self.assertEqual(b.receive(a.send(2)), Delivery('complete', 6, 1, DATA))

    def test_validation_and_pool_exhaustion(self):
        self.assertEqual(chunks(CHUNK * 0xffffffff), 0xffffffff)
        with self.assertRaises(ValueError):
            chunks(CHUNK * 0xffffffff + 1)
        with self.assertRaises(ValueError), peers(b'text', context=replace(SPEC, profile='text/1')):
            self.fail('remapped text')
        with peers(b'limit', Limits(object_bytes=3), replace(SPEC, data_bytes=(68, 0))) as (a, b):
            for bad in (b'four', bytearray(b'a'), 'text'):
                with self.assertRaises(ValueError):
                    a.start(bad)
            self.assertEqual(a.start(b'a'), 0)
            for bad in (True, -1, 1):
                with self.assertRaises(ValueError):
                    a.send(bad)
            self.assertEqual(a.state()[1], Usage())
            raw = a.send(0)
            with self.assertRaises(Exhausted):
                a.send(0)
            self.assertEqual(b.receive(a.retry()).content, b'a')
            self.assertEqual(raw, a.retry())
