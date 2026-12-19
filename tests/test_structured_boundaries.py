from base64 import b64encode
from hashlib import shake_256
from struct import pack
import unittest

from experiments.communications.coordination import Coordinator
from experiments.communications.files import file_pair
from experiments.communications.negotiation import Refused
from reference.communications.message import Context
from reference.communications.structured_interop import structured_pairs


TEXT, MSG, FILE = (bytes([i]) * 16 for i in (41, 42, 43))
REQUEST = 'OTP-MSG/1\n1 ! 3\nAé\n4 ! 2\n90\n5 ! 6\ndevice\n'.encode()


def fixture(context, capacity, slots):
    return shake_256(b'V2.3 public fixture ' + context).digest(capacity + slots * 4165)


def expected(context, block, capacity, slot, offset, plain):
    header = pack('>BBB16sQQH', 1, 1, 0, context, slot, offset, len(plain))
    body = header + bytes(b ^ block[offset + i] for i, b in enumerate(plain))
    start = capacity + slot * 4165
    matrix = ''.join(f'{b:08b}' for b in block[start:start + 4149])
    mask = int.from_bytes(block[start + 4149:start + 4165], 'big')
    columns = [33063 - j for j in range(len(body) * 8) if body[j // 8] & (128 >> (j % 8))]
    for row in range(128):
        parity = sum(matrix[j + row] == '1' for j in columns) % 2
        mask ^= parity << (127 - row)
    return body + mask.to_bytes(16, 'big')


class BoundaryTests(unittest.TestCase):
    def balance(self, peer, data, slots):
        usage = peer.state()[1]
        self.assertEqual((usage.data_bytes, usage.slots, usage.auth_bytes), (data, slots, slots * 4165))

    def received(self, peer, remaining, spent):
        state = peer.state()[2]
        self.assertEqual((state.remaining, state.spent), (remaining, spent))

    def test_profile_commit_and_interrupted_request(self):
        for cut in ('before effect', 'after effect'):
            with self.subTest(cut=cut):
                self.request_trial(cut)

    def request_trial(self, cut):
        legacy = Context(TEXT, 'text/1', (42, 0), (1, 0), (1, 0))
        current = Context(MSG, 'message/1', (125, 0), (3, 0), (4, 0))
        old, block = fixture(TEXT, 42, 1), fixture(MSG, 125, 3)
        with structured_pairs((legacy, current), old + block) as pairs:
            text, msg = pairs
            a, b = (Coordinator(b'V2.3 association', role, pairs, TEXT, limit=3) for role in 'AB')
            literal = text.a.send(REQUEST.decode())
            self.assertEqual(literal, expected(TEXT, old, 42, 0, 0, REQUEST))
            stale = b.checkpoint()
            p = a.propose(MSG, consent=True)
            a.confirm(b.agree(p, authenticated_peer='A', consent=True), authenticated_peer='B')
            latest = b.checkpoint()
            self.assertEqual(stale.revision, latest.revision)
            ref, raw = a.ask('Aé', 'device', expiry=90)
            self.assertEqual(raw, expected(MSG, block, 125, 0, 0, REQUEST))
            with self.assertRaisesRegex(Refused, 'stale checkpoint'):
                b.restart(stale)
            with self.assertRaisesRegex(Refused, 'halted'):
                b.receive(MSG, raw)
            self.received(msg.b, 4, ())
            self.assertEqual(msg.b.decode_trace(), (0, None, None))
            b.restart(latest)
            shown = b.receive(TEXT, literal).decision.presentation
            self.assertEqual((shown.content, shown.metadata), (REQUEST.decode(), None))
            self.received(text.b, 0, ((0, (0, 42)),))
            self.assertEqual(text.b.decode_trace(), (0, None, None))
            self.balance(text.a, 42, 1)

            bad = b.receive(MSG, raw[:-1] + bytes([raw[-1] ^ 1]))
            self.assertEqual((bad.decision.reason, bad.decision.presentation), ('invalid tag', None))
            self.received(msg.b, 3, ())
            self.assertEqual(msg.b.decode_trace(), (0, None, None))
            with self.assertRaises(Refused):
                b.outcome(ref)
            accepted = b.receive(MSG, raw, trusted_interval=(80, 80))
            self.assertEqual((accepted.event, accepted.reference, b.outcome(ref)), ('requested', ref, 'pending'))
            self.assertEqual(accepted.decision.reason, 'accepted')
            shown = accepted.decision.presentation
            self.assertEqual((shown.content, shown.metadata.request, shown.metadata.expiry), ('Aé', 'device', 90))
            spent = ((0, (0, 42)),)
            self.received(msg.b, 2, spent)
            pid, _, snapshot = msg.b.state()
            self.assertEqual(msg.b.decode_trace(), (1, pid, snapshot))

            second, copy = a.ask('Aé', 'device', expiry=90)
            self.assertNotEqual(ref, second)
            self.assertEqual(copy, expected(MSG, block, 125, 1, 42, REQUEST))
            delivered = b.receive(MSG, copy, trusted_interval=(81, 81))
            self.assertEqual(delivered.event, 'duplicate logical request')
            spent += ((1, (42, 84)),)
            self.received(msg.b, 1, spent)
            self.assertEqual(msg.b.decode_trace(), (2, pid, msg.b.state()[2]))
            with self.assertRaises(Refused):
                b.act(second, consent=True, trusted_interval=(81, 81))
            malformed = msg.a._channel.send(REQUEST[:-1].decode())
            self.assertEqual(malformed, expected(MSG, block, 125, 2, 84, REQUEST[:-1]))
            refused = b.receive(MSG, malformed).decision
            self.assertEqual((refused.reason, refused.presentation), ('profile refused', None))
            spent += ((2, (84, 125)),)
            self.received(msg.b, 0, spent)
            self.assertEqual(msg.b.decode_trace(), (3, pid, msg.b.state()[2]))
            self.balance(msg.a, 125, 3)

            result = b.act(ref, consent=True, trusted_interval=(82, 82), interrupt=cut)
            self.assertEqual((result.result, result.simulated_effect), ('interrupted', cut == 'after effect'))
            b.restart(b.checkpoint())
            self.assertEqual(b.outcome(ref), 'uncertain')
            with self.assertRaises(Refused):
                b.act(ref, consent=True, trusted_interval=(83, 83))
            self.received(msg.b, 0, spent)
            self.balance(msg.b, 0, 0)

    def test_tail_first_all_octets(self):
        spec = Context(FILE, 'binary/1', (4164, 0), (2, 0), (2, 0))
        block = fixture(FILE, 4164, 2)
        data = (bytes(range(256)) * 12)[:3024] + b'\xff'
        prefix = b'OTP-BIN/1 D 0000000000000000 0000000000000bd1 00000002 '
        with file_pair(spec, block) as (a, b):
            self.assertEqual(a.start(data), 0)
            head, tail = a.send(0), a.send(1)
            self.assertEqual(head, expected(FILE, block, 4164, 0, 0, prefix + b'00000000\n' + b64encode(data[:3024])))
            self.assertEqual(tail, expected(FILE, block, 4164, 1, 4096, prefix + b'00000001\n/w=='))
            self.assertEqual((len(head), len(tail)), (4149, 121))
            partial = b.receive(tail)
            self.assertEqual((partial.reason, partial.content), ('pending', None))
            retry = a.retry()
            self.assertEqual(retry, tail)
            self.assertEqual(b.receive(retry).reason, 'replay')
            self.received(b, 1, ((1, (4096, 4164)),))
            self.assertEqual(b.assembly(), dict(parses=1, pending=1, staged=1, terminal=0))
            complete = b.receive(head)
            self.assertEqual((complete.reason, complete.object_id, complete.content), ('complete', 0, data))
            self.received(b, 0, ((1, (4096, 4164)), (0, (0, 4096))))
            self.assertEqual(b.assembly(), dict(parses=2, pending=0, staged=0, terminal=1))
            self.balance(a, 4164, 2)


if __name__ == '__main__':
    unittest.main()
