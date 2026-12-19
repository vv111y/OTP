import unittest
from dataclasses import replace
from unittest.mock import Mock

from experiments.authentication.receiver import Decision, Inbound, Receiver
from experiments.authentication.restart import Fault, RestartableReceiver, SimulatedCrash, Snapshot, Store
from experiments.communications.codec import Frame, encode

FRAME = Frame(0, bytes(range(16)), 7, 32, bytes.fromhex('a1b2c3'), bytes(range(240, 256)))
RAW = encode(FRAME)
OTHER = encode(replace(FRAME, sequence=6, offset=29))
BAD = encode(replace(FRAME, sequence=8, offset=0, ciphertext=b'bad', tag=bytes(16)))
SPENT = ((7, (32, 35)),)
INBOUND = Inbound(FRAME.context_id, 0, 'A', slots=9, data_bytes=38, records=4, attempts=2)


class RestartTests(unittest.TestCase):
    def setUp(self):
        self.visible = []
        self.verify = Mock(side_effect=lambda data, tag: data + tag in (RAW, OTHER))
        self.plaintext = Mock(return_value=b'v1!')

    def fresh(self, attempts=2):
        return Store.fresh(replace(INBOUND, attempts=attempts))

    def receiver(self, store):
        return RestartableReceiver(store, self.verify, self.plaintext, self.visible.append)

    def test_trusted_rollback_repeats_plaintext_and_attempt(self):
        store = self.fresh(1)
        backup = store.snapshot
        self.assertEqual(self.receiver(store).receive(RAW).reason, 'accepted')
        self.assertEqual(store.snapshot, Snapshot(0, SPENT))
        restored = replace(store, snapshot=backup)
        self.assertEqual(restored.snapshot.remaining, 1)
        self.assertEqual(self.receiver(restored).receive(RAW).reason, 'accepted')
        self.assertEqual(self.visible, [('A', 'v1!'), ('A', 'v1!')])
        self.assertEqual(self.verify.call_count, 2)
        self.assertEqual(self.plaintext.call_count, 2)

    def test_surviving_state_refuses_replay_overlap_and_exhaustion_after_restart(self):
        store = self.fresh()
        self.assertEqual(self.receiver(store).receive(RAW).reason, 'accepted')
        self.assertEqual(self.receiver(store).receive(RAW), Decision('replay', 1))
        overlap = encode(replace(FRAME, sequence=8, offset=34))
        self.assertEqual(self.receiver(store).receive(overlap), Decision('overlap', 1))
        self.assertEqual(self.receiver(store).receive(OTHER).reason, 'accepted')
        fresh = encode(replace(FRAME, sequence=5, offset=0))
        self.assertEqual(self.receiver(store).receive(fresh), Decision('exhausted', 0))
        self.assertEqual(store.snapshot, Snapshot(0, SPENT + ((6, (29, 32)),)))
        self.assertEqual(self.verify.call_count, 2)
        self.assertEqual(len(self.visible), 2)

    def test_possible_rollback_halts_even_when_snapshot_looks_valid(self):
        store = self.fresh(1)
        backup = store.snapshot
        self.assertEqual(self.receiver(store).receive(RAW).reason, 'accepted')
        for snapshot in (backup, store.snapshot):
            with self.subTest(snapshot=snapshot):
                uncertain = replace(store, snapshot=snapshot, trusted=False)
                for record in (RAW, OTHER):
                    self.assertEqual(self.receiver(uncertain).receive(record),
                                     Decision('halted', snapshot.remaining))
                self.assertEqual(uncertain.snapshot, snapshot)
        self.assertEqual(len(self.visible), 1)
        self.assertEqual(self.verify.call_count, 1)

    def test_crash_boundaries(self):
        cases = [
            (Fault.BEFORE_DEBIT, Snapshot(2), 0, 0, 0, 'accepted', 1),
            (Fault.AFTER_DEBIT, Snapshot(1), 0, 0, 0, 'accepted', 1),
            (Fault.AFTER_VERIFICATION, Snapshot(1), 1, 0, 0, 'accepted', 1),
            (Fault.AFTER_COMMIT, Snapshot(1, SPENT), 1, 0, 0, 'replay', 0),
            (Fault.AFTER_DISPLAY, Snapshot(1, SPENT), 1, 1, 1, 'replay', 1),
        ]
        for fault, surviving, checks, decrypts, displays, retry, final_displays in cases:
            with self.subTest(fault=fault):
                self.setUp()
                store = self.fresh()
                with self.assertRaises(SimulatedCrash):
                    self.receiver(store).receive(RAW, fault)
                self.assertEqual(store.snapshot, surviving)
                self.assertEqual(self.verify.call_count, checks)
                self.assertEqual(self.plaintext.call_count, decrypts)
                self.assertEqual(len(self.visible), displays)
                result = self.receiver(store).receive(RAW)
                self.assertEqual(result.reason, retry)
                self.assertEqual(len(self.visible), final_displays)
                self.assertEqual(dict(store.snapshot.spent), dict(SPENT))
                self.assertEqual(store.snapshot.remaining,
                                 surviving.remaining - (retry == 'accepted'))

    def test_uncertain_writes_stop_with_both_possible_surviving_states(self):
        cases = [
            (Fault.UNCERTAIN_DEBIT_LOST, Snapshot(2), 0),
            (Fault.UNCERTAIN_DEBIT_STORED, Snapshot(1), 0),
            (Fault.UNCERTAIN_COMMIT_LOST, Snapshot(1), 1),
            (Fault.UNCERTAIN_COMMIT_STORED, Snapshot(1, SPENT), 1),
        ]
        for fault, surviving, checks in cases:
            with self.subTest(fault=fault):
                self.setUp()
                store = self.fresh()
                self.assertEqual(self.receiver(store).receive(RAW, fault),
                                 Decision('halted', surviving.remaining))
                self.assertEqual(store.snapshot, surviving)
                self.assertFalse(store.trusted)
                for record in (RAW, OTHER):
                    self.assertEqual(self.receiver(store).receive(record),
                                     Decision('halted', surviving.remaining))
                self.assertEqual(store.snapshot, surviving)
                self.assertEqual(self.verify.call_count, checks)
                self.plaintext.assert_not_called()
                self.assertEqual(self.visible, [])

    def test_invalid_and_interrupted_checks_retain_debit_not_data(self):
        store = self.fresh(attempts=3)
        self.assertEqual(self.receiver(store).receive(BAD), Decision('invalid tag', 2))
        self.assertEqual(store.snapshot, Snapshot(2))
        self.verify.side_effect = InterruptedError()
        self.assertEqual(self.receiver(store).receive(OTHER), Decision('interrupted', 1))
        self.assertEqual(store.snapshot, Snapshot(1))
        self.assertEqual(self.visible, [])
        self.plaintext.assert_not_called()
        self.verify.side_effect = lambda data, tag: data + tag in (RAW, OTHER)
        self.assertEqual(self.receiver(store).receive(OTHER).reason, 'accepted')
        self.assertEqual(store.snapshot, Snapshot(0, ((6, (29, 32)),)))
        self.assertEqual(self.receiver(store).receive(RAW), Decision('exhausted', 0))
        self.assertEqual(self.verify.call_count, 3)
        self.assertEqual(len(self.visible), 1)

    def test_commit_precedes_decryption_and_debit_precedes_verification(self):
        store = self.fresh()

        def verify(data, tag):
            self.assertEqual(store.snapshot, Snapshot(1))
            self.assertEqual(data + tag, RAW)
            return True

        def plaintext(frame):
            self.assertEqual(store.snapshot, Snapshot(1, SPENT))
            self.assertEqual(frame, FRAME)
            return b'v1!'

        self.verify.side_effect = verify
        self.plaintext.side_effect = plaintext
        self.assertEqual(self.receiver(store).receive(RAW).reason, 'accepted')

    def test_local_expiry_after_commit_and_invalid_utf8_do_not_restore_spent(self):
        for condition in ('invalid UTF-8', 'expired'):
            with self.subTest(condition=condition):
                self.setUp()
                store = self.fresh()

                def plaintext(_):
                    if condition == 'expired':
                        store.expired = True
                        return b'v1!'
                    return b'\xffxx'

                self.plaintext.side_effect = plaintext
                self.assertEqual(self.receiver(store).receive(RAW), Decision(condition, 1))
                self.assertEqual(store.snapshot, Snapshot(1, SPENT))
                self.assertEqual(self.receiver(store).receive(RAW),
                                 Decision('expired' if store.expired else 'replay', 1))
                self.assertEqual(self.visible, [])
                self.verify.assert_called_once()

    def test_status_change_during_verification_retains_only_debit(self):
        for flag, value, reason in (('trusted', False, 'halted'), ('expired', True, 'expired')):
            with self.subTest(flag=flag):
                self.setUp()
                store = self.fresh()

                def verify(data, tag):
                    setattr(store, flag, value)
                    return True

                self.verify.side_effect = verify
                self.assertEqual(self.receiver(store).receive(RAW), Decision(reason, 1))
                self.assertEqual(store.snapshot, Snapshot(1))
                self.assertEqual(self.receiver(store).receive(RAW), Decision(reason, 1))
                self.plaintext.assert_not_called()
                self.verify.assert_called_once()
                self.assertEqual(self.visible, [])

    def test_normal_trace_matches_symbolic_receiver(self):
        store = self.fresh(4)
        baseline = Receiver(store.inbound, self.verify, self.plaintext)
        cases = (b'bad frame', encode(replace(FRAME, direction=1)),
                 encode(replace(FRAME, offset=36)), BAD, RAW, RAW, OTHER,
                 encode(replace(FRAME, sequence=8, offset=34)))
        for raw in cases:
            with self.subTest(raw=raw):
                expected = baseline.receive(raw)
                self.assertEqual(self.receiver(store).receive(raw), expected)
                self.assertEqual(store.snapshot,
                                 Snapshot(baseline.remaining, tuple(baseline.spent.items())))
        self.assertEqual(self.visible, [('A', 'v1!'), ('A', 'v1!')])


if __name__ == '__main__':
    unittest.main()
