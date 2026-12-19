from hashlib import shake_256
from os import getpid
from struct import pack
import unittest

from allocation import Exhausted
from reference.communications.interop import process_pair


CONTEXT = bytes(range(16))
MATERIAL = shake_256(b'C2.3 public disposable test fixture: demo').digest(16684)


def expected_wire(direction, slot, offset, text):
    start = direction * 8342
    plain = text.encode('utf-8')
    data = MATERIAL[start + offset:start + offset + len(plain)]
    cipher = bytes(x ^ y for x, y in zip(plain, data, strict=True))
    body = pack('>BBB16sQQH', 1, 1, direction, CONTEXT, slot, offset, len(plain)) + cipher
    auth = start + 12 + slot * 4165
    key = int.from_bytes(MATERIAL[auth:auth + 4149], 'big')
    tag = int.from_bytes(MATERIAL[auth + 4149:auth + 4165], 'big')
    for j in range(8 * len(body)):
        if body[j // 8] & (128 >> (j % 8)):
            tag ^= (key >> (j + 1)) & ((1 << 128) - 1)
    return body + tag.to_bytes(16, 'big')


class IndependentInteropTests(unittest.TestCase):
    def check_delivery(self, peer, frame, result, remaining, display=None):
        decision = peer.receive(frame)
        self.assertEqual((decision.reason, decision.remaining, decision.display),
                         (result, remaining, display))

    def exercise(self, tamper_diagnostics):
        with process_pair(CONTEXT, MATERIAL, data_bytes=(12, 12), slots=(2, 2),
                          attempts=(3, 3)) as pair:
            a, b = pair.a, pair.b
            ab, ba = a.send('v1!'), b.send('✓')
            self.assertEqual(ab, expected_wire(0, 0, 0, 'v1!'))
            self.assertEqual(ba, expected_wire(1, 0, 0, '✓'))
            for receiver, reflected, genuine, display in (
                (a, ab, ba, ('B', '✓')), (b, ba, ab, ('A', 'v1!'))
            ):
                self.check_delivery(receiver, reflected, 'wrong domain', 3)
                relabeled = reflected[:2] + bytes([1 - reflected[2]]) + reflected[3:]
                self.check_delivery(receiver, relabeled, 'invalid tag', 2)
                self.check_delivery(receiver, genuine, 'accepted', 1, display)

            if tamper_diagnostics:
                for peer in (a, b):
                    _, usage, snapshot = peer.state()
                    self.assertEqual((usage.data_bytes, usage.slots, snapshot.remaining,
                                      snapshot.spent), (3, 1, 1, ((0, (0, 3)),)))
                    object.__setattr__(usage, 'data_bytes', 0)
                    object.__setattr__(usage, 'slots', 0)
                    object.__setattr__(snapshot, 'remaining', 0)
                    object.__setattr__(snapshot, 'spent', ())
                    self.assertEqual((usage.data_bytes, usage.slots, snapshot.remaining,
                                      snapshot.spent), (0, 0, 0, ()))

            self.assertEqual((a.retry(), b.retry()), (ab, ba))
            self.check_delivery(b, ab, 'replay', 1)
            self.check_delivery(a, ba, 'replay', 1)
            second_ab, second_ba = a.send('é'), b.send('x')
            self.assertEqual(second_ab, expected_wire(0, 1, 3, 'é'))
            self.assertEqual(second_ba, expected_wire(1, 1, 3, 'x'))
            self.check_delivery(b, second_ab, 'accepted', 0, ('A', 'é'))
            self.check_delivery(a, second_ba, 'accepted', 0, ('B', 'x'))
            pids = {getpid()}
            for peer, sent, received in ((a, 5, 4), (b, 4, 5)):
                with self.assertRaises(Exhausted):
                    peer.send('z')
                pid, usage, snapshot = peer.state()
                pids.add(pid)
                self.assertEqual((usage.data_bytes, usage.slots, usage.auth_bytes), (sent, 2, 8330))
                self.assertEqual((snapshot.remaining, snapshot.spent),
                                 (0, ((0, (0, 3)), (1, (3, received)))))
            self.assertEqual(len(pids), 3)
            return ab, ba, second_ab, second_ba

    def test_cross_direction_and_detached_observer(self):
        self.assertEqual(self.exercise(False), self.exercise(True))


if __name__ == '__main__':
    unittest.main()
