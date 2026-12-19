from os import getpid
import unittest
from unittest.mock import patch

from allocation import Exhausted
from experiments.authentication.receiver import Decision
from experiments.authentication.restart import Snapshot
from experiments.communications.codec import HEADER, MAX_PAYLOAD, decode
from reference.authentication.tags import AUTH_SLOT_BYTES
from reference.communications.exchange import Partition, Usage
from reference.communications.interop import process_pair, public_fixture

CONTEXT = bytes(range(16))
# Independently calculated by XOR with the fixture slices and indexed row
# parity K[33063 + row - column] for every set input bit; then mask XOR.
AB = bytes.fromhex('010100000102030405060708090a0b0c0d0e0f00000000000000000000000000000000000356a5e8aeb743cee4089a522d52abc6b7dfc188')
BA = bytes.fromhex('010101000102030405060708090a0b0c0d0e0f00000000000000000000000000000000000336b38aff57b63457e047a07d18a43b8ec27e56')


def pair_for(data=(12, 12), slots=(2, 2), attempts=(3, 3), label=b'demo'):
    return process_pair(CONTEXT, public_fixture(data, slots, label),
                        data_bytes=data, slots=slots, attempts=attempts)


class InteropTests(unittest.TestCase):
    def test_separate_processes_actual_wire_and_refusals(self):
        with pair_for() as pair:
            a, b = pair.a, pair.b
            pid_a, pid_b = a.state()[0], b.state()[0]
            self.assertEqual(len({getpid(), pid_a, pid_b}), 3)
            self.assertEqual(pair.partitions, (Partition((0, 12), (12, 8342)),
                                               Partition((8342, 8354), (8354, 16684))))
            frame = a.send('v1!')
            self.assertEqual(frame, AB)
            self.assertEqual(a.state(), (pid_a, Usage(3, 1), Snapshot(3)))
            self.assertEqual(a.state()[1].auth_bytes, AUTH_SLOT_BYTES)
            self.assertEqual(b.state(), (pid_b, Usage(), Snapshot(3)))

            edited_cipher = frame[:HEADER.size] + bytes([frame[HEADER.size] ^ 1]) + frame[HEADER.size + 1:]
            edited_tag = frame[:-1] + bytes([frame[-1] ^ 1])
            self.assertEqual(a.receive(frame), Decision('wrong domain', 3))
            self.assertEqual(b.receive(frame[:-1]), Decision('malformed', 3))
            for edited, remaining in ((edited_cipher, 2), (edited_tag, 1)):
                self.assertEqual(b.receive(edited), Decision('invalid tag', remaining))
                self.assertEqual(b.state()[2], Snapshot(remaining))
            self.assertEqual(b.receive(frame), Decision('accepted', 0, ('A', 'v1!')))
            committed = Snapshot(0, ((0, (0, 3)),))
            self.assertEqual(b.state()[2], committed)
            retry = a.retry()
            self.assertEqual(retry, frame)
            self.assertEqual(b.receive(retry), Decision('replay', 0))
            self.assertEqual(b.state()[2], committed)
            self.assertEqual(a.state()[1], Usage(3, 1))
            self.assertEqual(b.receive(a.send('z')), Decision('exhausted', 0))
            self.assertEqual(b.state()[2], committed)

            response = b.send('✓')
            self.assertEqual(response, BA)
            self.assertEqual(a.receive(response), Decision('accepted', 2, ('B', '✓')))
            self.assertEqual(a.receive(b.retry()), Decision('replay', 2))
            self.assertEqual(a.state(), (pid_a, Usage(4, 2), Snapshot(2, ((0, (0, 3)),))))
            self.assertEqual(b.state(), (pid_b, Usage(3, 1), committed))

    def test_out_of_order_variable_unicode_and_distinct_allocation(self):
        messages = ('x', '🦉?', 'Ω ')
        lengths = tuple(len(s.encode('utf-8')) for s in messages)
        with pair_for(data=(sum(lengths), 0), slots=(3, 0), attempts=(3, 0), label=b'variable') as pair:
            a, b = pair.a, pair.b
            frames = tuple(a.send(s) for s in messages)
            for i, raw in enumerate(frames):
                f = decode(raw).frame
                self.assertEqual((f.sequence, f.offset, len(f.ciphertext)), (i, sum(lengths[:i]), lengths[i]))
            for count, i in enumerate((2, 0, 1), 1):
                self.assertEqual(b.receive(frames[i]), Decision('accepted', 3 - count, ('A', messages[i])))
            self.assertEqual(b.state()[2], Snapshot(0, tuple(
                (i, (sum(lengths[:i]), sum(lengths[:i + 1]))) for i in (2, 0, 1))))
            self.assertEqual(a.state()[1], Usage(sum(lengths), 3))
            self.assertEqual(a.retry(), frames[-1])
            with self.assertRaises(Exhausted):
                a.send('z')

    def test_no_first_release_oracle(self):
        # Deliberate negative control: publicly known fixture allows external
        # calculation of a valid frame. Do not emit from A in this trial.
        with pair_for() as pair:
            self.assertEqual(pair.a.state()[1], Usage())
            self.assertEqual(pair.b.receive(AB), Decision('accepted', 2, ('A', 'v1!')))
            self.assertEqual(pair.a.state()[1], Usage())
            self.assertEqual(pair.b.receive(AB), Decision('replay', 2))

    def test_bad_candidates_exhaust_attempts_without_consuming_data(self):
        with pair_for(attempts=(2, 1), label=b'exhaustion') as pair:
            raw = pair.a.send('x')
            changed = raw[:-1] + bytes([raw[-1] ^ 1])
            for remaining in (1, 0):
                self.assertEqual(pair.b.receive(changed), Decision('invalid tag', remaining))
                self.assertEqual(pair.b.state()[2], Snapshot(remaining))
            self.assertEqual(pair.b.receive(raw), Decision('exhausted', 0))
            self.assertEqual(pair.b.state()[2], Snapshot(0))

    def test_sender_limits_and_invalid_inputs(self):
        for data, slots in (((1, 1), (2, 1)), ((4, 1), (1, 1))):
            with self.subTest(data=data, slots=slots), pair_for(data=data, slots=slots, label=b'limits') as pair:
                a = pair.a
                with self.assertRaises(ValueError):
                    a.retry()
                for bad in ('', b'x', '\ud800', 'x' * (MAX_PAYLOAD + 1)):
                    with self.assertRaises(ValueError):
                        a.send(bad)
                self.assertEqual(a.state()[1], Usage())
                raw = a.send('x')
                with self.assertRaises(Exhausted):
                    a.send('y')
                self.assertEqual(a.retry(), raw)
                self.assertEqual(a.state()[1], Usage(1, 1))
                self.assertEqual(pair.b.state()[1], Usage())

    def test_maximum_payload_and_wrong_provisioned_material(self):
        with pair_for(data=(MAX_PAYLOAD, 0), slots=(1, 0), label=b'large') as first:
            data = 'a' * MAX_PAYLOAD
            raw = first.a.send(data)
            self.assertEqual(len(raw), HEADER.size + MAX_PAYLOAD + 16)
            self.assertEqual(first.b.receive(raw), Decision('accepted', 2, ('A', data)))
        # Isolated counterfactual: change fixture material, not the record.
        with pair_for(data=(MAX_PAYLOAD, 0), slots=(1, 0), label=b'large-other') as other:
            self.assertEqual(other.b.receive(raw), Decision('invalid tag', 2))
            self.assertEqual(other.b.state()[2], Snapshot(2))

    def test_invalid_provisioning_refused_before_spawn(self):
        for data, slots, attempts in (((1, 1), (0, 0), (1, 1)),
                                       ((True, 0), (0, 0), (1, 1)),
                                       ((0, 0), (-1, 0), (1, 1)),
                                       ((0, 0), (0, 0), (1,))):
            with self.assertRaises(ValueError), process_pair(CONTEXT, b'x', data_bytes=data,
                                                              slots=slots, attempts=attempts):
                self.fail('invalid provision reached process startup')

    def test_interrupted_test_command_cannot_reuse_queued_reply(self):
        with pair_for(label=b'interrupted-command') as pair:
            poll = pair.a._results.poll

            def interrupt_after_reply_available(timeout):
                self.assertTrue(poll(timeout))
                raise KeyboardInterrupt

            with patch.object(pair.a._results, 'poll', side_effect=interrupt_after_reply_available):
                with self.assertRaises(KeyboardInterrupt):
                    pair.a.send('already sent')
            with self.assertRaises(RuntimeError):
                pair.a.send('subsequent')
            with self.assertRaises(RuntimeError):
                pair.a.retry()
            self.assertEqual(pair.b.state()[2], Snapshot(3))

    def test_real_child_loss_has_no_automatic_restart(self):
        with pair_for(data=(20, 12), label=b'process-loss') as pair:
            raw = pair.a.send('already emitted')
            pair.a._process.terminate()
            pair.a._process.join(2)
            self.assertFalse(pair.a._process.is_alive())
            with self.assertRaises((EOFError, OSError)):
                pair.a.send('new')
            with self.assertRaises(RuntimeError):
                pair.a.retry()
            # The observer owns the previously emitted immutable bytes.
            # Surviving B can still accept them once independently of A.
            self.assertEqual(pair.b.receive(raw), Decision('accepted', 2, ('A', 'already emitted')))
            self.assertEqual(pair.b.receive(raw), Decision('replay', 2))


if __name__ == '__main__':
    unittest.main()
