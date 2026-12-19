import unittest
from dataclasses import FrozenInstanceError, replace
from unittest.mock import patch

from allocation import Exhausted
from experiments.authentication.restart import Fault, SimulatedCrash, Snapshot
from experiments.communications.codec import HEADER, decode
from reference.communications import message
from reference.communications.exchange import AUTH_SLOT_BYTES, SendFault, Usage
from reference.communications.message import (Context, Field, MessageDecision, Presentation,
                                              ProfileError, decode_message, encode_message, provision)
from test_message_profile_spec import PLAIN, STRUCTURED, PREFIX

MAX_TIME = (1 << 64) - 1
CONTEXT_OLD = bytes(16)
CONTEXT_NEW = bytes(range(16))


def fields(**kw):
    ids = dict(creation=2, sent=3, expiry=4, request=5, response_deadline=6, reference=7)
    return (Field(1, '!', 'Hi ✓'), *(Field(ids[k], '!', str(v)) for k, v in
                                     sorted(kw.items(), key=lambda item: ids[item[0]]) if v is not None))


def make_contexts(*, slots=12, attempts=16, size=8192):
    specs = (Context(CONTEXT_OLD, 'text/1', (size, size), (slots, slots), (attempts, attempts)),
             Context(CONTEXT_NEW, 'message/1', (size, size), (slots, slots), (attempts, attempts)))
    return provision(specs, material_for(specs))


def material_for(specs):
    size = sum(sum(c.data_bytes) + AUTH_SLOT_BYTES * sum(c.slots) for c in specs)
    return bytes(i % 251 for i in range(size))


class CodecTests(unittest.TestCase):
    def test_canonical_examples_and_round_trip(self):
        reference = '000102030405060708090a0b0c0d0e0f/0/0000000000000007'
        examples = (
            PLAIN, STRUCTURED, PLAIN + b'7 ! 51\n' + reference.encode() + b'\n',
            PLAIN + b'65535 ? 1\nx\n', PREFIX + b'1 ! 5\nx\n\x00\xc3\xa9\n',
            PLAIN + b'4 ! 20\n18446744073709551615\n', PLAIN + b'4 ! 1\n0\n',
        )
        for payload in examples:
            with self.subTest(payload=payload):
                self.assertEqual(encode_message(decode_message(payload)), payload)
        self.assertEqual(decode_message(STRUCTURED), fields(creation=1797631200, sent=1797631201,
                         expiry=1797631291, request='recipient', response_deadline=1797631300))
        self.assertEqual(decode_message(examples[4]), (Field(1, '!', 'x\n\x00é'),))
        # Exact scalar sequence, not normalization.
        self.assertNotEqual(encode_message((Field(1, '!', 'é'),)),
                            encode_message((Field(1, '!', 'e\u0301'),)))

    def test_refuse_all_documented_bad_examples_and_bounds(self):
        examples = (
            PLAIN + b'65535 ! 1\nx\n', PLAIN + b'1 ! 1\nx\n', PLAIN + b'4 ? 1\n0\n',
            PLAIN + b'6 ! 1\n0\n', PLAIN + b'4 ! 2\n01\n', PLAIN + b'4 ! 20\n18446744073709551616\n',
            PREFIX + b'01 ! 1\na\n', PREFIX + b'1 ! 01\na\n', PREFIX + b'1 ! 1\na',
            PREFIX + b'1 ! 1\n\xc3\xa9\n', PREFIX + b'1 ! 1\n\xff\n', PREFIX + b'2 ! 1\n0\n',
            PREFIX + b'2 ! 1\n0\n1 ! 1\na\n', PLAIN + b'x', PLAIN.replace(b'/1', b'/2', 1),
            PLAIN + b'8 ? 1\nx\n8 ? 1\ny\n', PLAIN + b'8 ? 1\n\xff\n', PLAIN + b'65536 ? 1\nx\n',
            PREFIX + b'1 ! 4097\n', PREFIX + b'1 ! 0\n\n', PREFIX, b'ordinary text',
            PLAIN.replace(b'1 !', b'1  !'), PLAIN.replace(b'\n', b'\r\n'),
            PLAIN + b'5 ! 6\nDevice\n', PLAIN + b'4 ! 2\n+1\n', PLAIN + b'4 ! 2\n\xd9\xa1\n',
            PLAIN + b'7 ! 51\n000102030405060708090A0b0c0d0e0f/0/0000000000000007\n',
            PLAIN + b'4 ! 21\n184467440737095516150\n', PLAIN + b'4 ! 1\n-\n',
        )
        for payload in examples:
            with self.subTest(payload=payload), self.assertRaises(ProfileError):
                decode_message(payload)

    def test_maximum_payload_and_field_count(self):
        for n, byte_count in ((1, 18), (4076, 4096)):
            payload = encode_message((Field(1, '!', 'x' * n),))
            self.assertEqual(len(payload), byte_count)
            self.assertEqual(decode_message(payload), (Field(1, '!', 'x' * n),))
        with self.assertRaises(ProfileError):
            encode_message((Field(1, '!', 'x' * 4077),))
        many = (Field(1, '!', 'x'),) + tuple(Field(i, '?', 'x') for i in range(8, 71))
        payload = encode_message(many)
        self.assertEqual(len(many), 64)
        self.assertEqual(decode_message(payload), many)
        with self.assertRaises(ProfileError):
            encode_message(many + (Field(71, '?', 'y'),))
        with self.assertRaises(ProfileError):
            decode_message(payload + b'71 ? 1\ny\n')
        self.assertEqual(decode_message(encode_message((Field(1, '!', '✓' * 1358),))),
                         (Field(1, '!', '✓' * 1358),))
        with self.assertRaises(ProfileError):
            encode_message((Field(1, '!', '✓' * 1359),))

    def test_encoder_rejects_bad_field_collections(self):
        for bad in ((), [Field(1, '!', 'x')], (Field(True, '!', 'x'),), (Field(1, '?', 'x'),),
                    (Field(1, '!', ''),), (Field(1, '!', '\ud800'),), (Field(1, '!', b'x'),),
                    (Field(1, '!', 'x'), Field(2, '!', '00')),
                    (Field(1, '!', 'x'), Field(6, '!', '1')),
                    (Field(1, '!', 'x'), Field(8, '!', 'x')),
                    (Field(1, '!', 'x'), Field(1, '!', 'x')),
                    (Field(8, '?', 'x'), Field(1, '!', 'x'))):
            with self.subTest(bad=bad), self.assertRaises(ProfileError):
                encode_message(bad)


class ProtectedMessageTests(unittest.TestCase):
    def test_immutable_profile_and_delayed_prior_message(self):
        old, new = make_contexts()
        # Old frame was released first, but arrives after a new-profile delivery.
        old_frame = old.a.send(PLAIN.decode())
        new_frame = new.a.send(decode_message(PLAIN))
        self.assertEqual(new.b.receive(old_frame), MessageDecision('wrong domain', 16))
        self.assertEqual(new.b.receive(new_frame).presentation.content, 'Hello')
        result = old.b.receive(old_frame, trusted_interval=(91, 91), permit_action=True)
        self.assertEqual(result, MessageDecision('accepted', 15, Presentation('A', PLAIN.decode())))
        self.assertEqual(old.b.receive(old_frame).reason, 'replay')
        reply = new.b.send((Field(1, '!', 'ordinary syntax within a structured reply'),))
        self.assertEqual(new.a.receive(reply).presentation.peer, 'B')
        with self.assertRaises(FrozenInstanceError):
            old.b.profile = 'message/1'
        with self.assertRaises(TypeError):
            replace(old.b, _profile='message/1')
        spec = Context(CONTEXT_OLD, 'text/1', (1, 1), (1, 1), (1, 1))
        duplicate = (spec, replace(spec, profile='message/1'))
        with self.assertRaises(ProfileError):
            provision(duplicate, material_for(duplicate))
        delayed = old.a.send('old context expires before delivery')
        old.b._core._receiver.store.expired = True
        self.assertEqual(old.b.receive(delayed), MessageDecision('expired', 15))

    def test_metadata_counts_and_changed_authored_message(self):
        old, new = make_contexts()
        plain = old.a.send('Hi ✓')
        self.assertEqual((len(plain), old.a.usage, old.a.usage.auth_bytes), (59, Usage(6, 1), 4165))
        self.assertEqual(old.b.receive(plain).presentation, Presentation('A', 'Hi ✓'))
        payload = decode_message(STRUCTURED)
        raw = new.a.send(payload)
        self.assertEqual((len(raw), new.a.usage, new.a.usage.auth_bytes), (164, Usage(111, 1), 4165))
        self.assertEqual(new.a.retry(), raw)
        self.assertEqual(new.a.usage, Usage(111, 1))
        # Change one ciphertext byte corresponding to expiration metadata before delivery.
        expiry_offset = STRUCTURED.index(b'1797631291')
        i = HEADER.size + expiry_offset
        forged = raw[:i] + bytes([raw[i] ^ 1]) + raw[i+1:]
        self.assertEqual(new.b.receive(forged, trusted_interval=(1797631291, 1797631291), permit_action=True),
                         MessageDecision('invalid tag', 15))
        self.assertEqual(new.b.receive_state, Snapshot(15))
        first = new.b.receive(raw, trusted_interval=(1797631291, 1797631291), permit_action=True)
        self.assertEqual((first.presentation.content, first.presentation.metadata.expiry,
                          first.presentation.metadata.validity, first.action_eligible),
                         ('Hi ✓', 1797631291, 'within-validity', True))
        updated = tuple(replace(f, value='1797631290') if f.id == 4 else f for f in payload)
        changed = new.a.send(updated)
        frame, _ = decode(changed)
        self.assertEqual((frame.sequence, frame.offset, len(frame.ciphertext)), (1, 111, 111))
        second = new.b.receive(changed, trusted_interval=(1797631291, 1797631291), permit_action=True)
        self.assertEqual((second.presentation.metadata.expiry, second.presentation.metadata.validity,
                          second.action_eligible), (1797631290, 'expired', False))
        self.assertEqual(new.b.receive(raw), MessageDecision('replay', 13))
        self.assertEqual(new.b.receive_state, Snapshot(13, ((0, (0, 111)), (1, (111, 222)))))
        self.assertEqual(new.a.usage, Usage(222, 2))
        self.assertEqual(new.a.usage.auth_bytes + new.a.usage.data_bytes, 8552)
        self.assertEqual(new.b.usage, Usage())
        self.assertEqual(new.wire.records, (raw, raw, changed))  # no implicit response

    def test_postcommit_semantic_refusals_and_optional_extensions(self):
        _, new = make_contexts()
        cases = (PLAIN + b'8 ! 1\nx\n', PLAIN + b'4 ? 1\n0\n', PLAIN.replace(b'/1', b'/2', 1),
                 PLAIN + b'6 ! 1\n0\n', PLAIN + b'8 ? 1\nx\n8 ? 1\ny\n', 'ordinary text'.encode())
        spent, offset = [], 0
        for seq, payload in enumerate(cases):
            # Negative control: trusted peer's lower-level sender authored a
            # valid core frame but unsupported/malformed inner representation.
            raw = new.a._core.send(payload.decode())
            state_at_parse = []
            def observe(data):
                state_at_parse.append(new.b.receive_state)
                return decode_message(data)
            spent.append((seq, (offset, offset + len(payload))))
            offset += len(payload)
            expected_state = Snapshot(15 - seq, tuple(spent))
            with patch.object(message, 'decode_message', side_effect=observe):
                refusal = new.b.receive(raw, trusted_interval=(0, 0), permit_action=True)
            self.assertEqual(refusal, MessageDecision('profile refused', 15 - seq))
            self.assertEqual(state_at_parse, [expected_state])
            self.assertEqual(new.b.receive_state, expected_state)
            with patch.object(message, 'decode_message', side_effect=AssertionError('parser before commit')):
                self.assertEqual(new.b.receive(raw), MessageDecision('replay', 15 - seq))
        optional = (Field(1, '!', 'visible'), Field(65535, '?', 'never shown\n✓'))
        raw = new.a.send(optional)
        ok = new.b.receive(raw, permit_action=True)
        self.assertEqual(ok.presentation.content, 'visible')
        self.assertEqual(ok.presentation.metadata.validity, 'no-declared-expiry')
        self.assertFalse(ok.action_eligible)
        self.assertNotIn('never shown', repr(ok))
        self.assertEqual(len(new.wire.records), len(cases) + 1)
        self.assertEqual(new.b.usage, Usage())

    def test_preallocation_validation_and_core_failure_order(self):
        _, new = make_contexts(slots=2, attempts=3)
        for bad in ('not a field collection', (Field(1, '!', 'x'), Field(8, '!', 'x')),
                    (Field(1, '!', 'x' * 4077),)):
            with self.assertRaises(ProfileError):
                new.a.send(bad)
        self.assertEqual(new.a.usage, Usage())
        self.assertEqual(new.wire.records, ())
        with self.assertRaises(TimeoutError):
            new.a.send(decode_message(PLAIN), fault=SendFault.ABANDON)
        self.assertEqual(new.a.usage, Usage(22, 1))
        with self.assertRaises(ValueError):
            new.a.retry()
        raw = new.a.send(decode_message(PLAIN))
        self.assertEqual(new.a.usage, Usage(44, 2))
        with self.assertRaises(Exhausted):
            new.a.send(decode_message(PLAIN))
        with patch.object(message, 'decode_message', side_effect=AssertionError('parser after core only')):
            self.assertEqual(new.b.receive(raw[:-1]), MessageDecision('malformed', 3))
            with self.assertRaises(SimulatedCrash):
                new.b.receive(raw, fault=Fault.AFTER_COMMIT)
            self.assertEqual(new.b.receive(raw), MessageDecision('replay', 2))
        self.assertEqual(new.b.receive_state, Snapshot(2, ((1, (22, 44)),)))

    def test_invalid_utf8_and_broken_local_binding_fail_closed(self):
        _, new = make_contexts()
        raw = new.a.send(decode_message(PLAIN))
        frame, _ = decode(raw)
        # Trusted provisioning fault, not a way to alter a genuine frame.
        receiver = new.b._core._receiver
        corrupt = bytes([frame.ciphertext[0] ^ 255]) + receiver._data_pad[1:]
        with patch.object(receiver, '_data_pad', corrupt), patch.object(message, 'decode_message',
                                                                      side_effect=AssertionError('UTF-8 first')):
            self.assertEqual(new.b.receive(raw), MessageDecision('invalid UTF-8', 15))
        # Negative control: unknown/missing trusted local profile (impossible
        # through provision). It must not make malformed or ordinary fallback UI.
        for remaining, bad_profile in ((14, 'missing/9'), (13, None)):
            delayed = new.a.send(decode_message(PLAIN))
            with patch.object(message.ProfiledEndpoint, 'profile', bad_profile):
                self.assertEqual(new.b.receive(delayed), MessageDecision('profile refused', remaining))
        # Core still verifies the original context/direction but a conflicting
        # trusted local peer association cannot reinterpret its accepted data.
        delayed = new.a.send(decode_message(PLAIN))
        with patch.object(receiver.store, 'inbound', replace(receiver.store.inbound, peer='wrong peer')):
            self.assertEqual(new.b.receive(delayed), MessageDecision('profile refused', 12))
        self.assertEqual(new.b.receive_state, Snapshot(12, ((0, (0, 22)), (1, (22, 44)), (2, (44, 66)),
                                                           (3, (66, 88)))))
        self.assertEqual(new.b.receive(delayed), MessageDecision('replay', 12))

    def test_actual_receive_policy_table(self):
        _, new = make_contexts(slots=24, attempts=24)
        cases = (
            (0, 0, None, None, 'no-declared-expiry', False, False),
            (0, 0, 90, None, 'time-unknown', False, False),
            (0, 0, 90, (88, 89), 'within-validity', False, True),
            (0, 0, 90, (89, 90), 'within-validity', False, True),
            (0, 0, 90, (90, 90), 'within-validity', False, True),
            (0, 0, 90, (91, 91), 'expired', False, False),
            (0, 0, 90, (90, 91), 'time-unknown', False, False),
            (0, 91, 90, (92, 92), 'expired', False, False),
            (2, 1, 90, (80, 80), 'within-validity', True, False),
            (0, 100, 90, (89, 90), 'within-validity', True, False),
            (2, 1, 90, None, 'time-unknown', True, False),
            (0, 90, 90, (89, 90), 'within-validity', False, True),
            (2, 1, None, (80, 80), 'no-declared-expiry', True, False),
            (None, None, 0, (0, 0), 'within-validity', False, True),
            (None, None, MAX_TIME, (MAX_TIME - 1, MAX_TIME), 'within-validity', False, True),
            (None, None, MAX_TIME, (MAX_TIME, MAX_TIME + 1), 'time-unknown', False, False),
        )
        for creation, sent, expiry, interval, status, warning, eligible in cases:
            raw = new.a.send(fields(creation=creation, sent=sent, expiry=expiry))
            with self.subTest(creation=creation, sent=sent, expiry=expiry, interval=interval):
                out = new.b.receive(raw, trusted_interval=interval, permit_action=True)
                self.assertEqual(out.reason, 'accepted')
                self.assertEqual(out.presentation.content, 'Hi ✓')
                self.assertEqual(out.presentation.metadata.expiry, expiry)
                self.assertEqual(out.presentation.metadata.validity, status)
                self.assertEqual(out.presentation.metadata.inconsistent_time, warning)
                self.assertEqual(out.action_eligible, eligible)
        for permission in (False, 1, None):
            out = new.b.receive(new.a.send(fields(expiry=90)), trusted_interval=(90, 90), permit_action=permission)
            self.assertFalse(out.action_eligible)
        self.assertEqual(new.b.usage, Usage())
        self.assertEqual(len(new.wire.records), 19)

    def test_invalid_clock_evidence_does_not_infer_age(self):
        _, new = make_contexts(slots=16)
        for interval in (None, (), (90,), (-1, 90), (90, 89), (True, 90), (89, 90.0),
                         (MAX_TIME, MAX_TIME + 1), '90', (89, 90, 91)):
            raw = new.a.send(fields(creation=0, sent=90, expiry=90))
            out = new.b.receive(raw, trusted_interval=interval, permit_action=True)
            self.assertEqual(out.presentation.metadata.validity, 'time-unknown')
            self.assertFalse(out.presentation.metadata.inconsistent_time)
            self.assertFalse(out.action_eligible)

    def test_request_deadline_independent_and_reference_no_action(self):
        _, new = make_contexts()
        reference = '000102030405060708090a0b0c0d0e0f/0/0000000000000007'
        for expiry, deadline, status, response_status, eligible in (
            (90, 89, 'within-validity', 'expired', True),
            (89, 90, 'expired', 'within-validity', False),
            (None, None, 'no-declared-expiry', 'no-declared-deadline', False),
        ):
            raw = new.a.send(fields(expiry=expiry, request='recipient', response_deadline=deadline, reference=reference))
            out = new.b.receive(raw, trusted_interval=(90, 90), permit_action=True)
            m = out.presentation.metadata
            self.assertEqual((m.validity, m.response_validity, m.reference, out.action_eligible),
                             (status, response_status, reference, eligible))
        self.assertEqual(new.b.usage, Usage())
        self.assertEqual(len(new.wire.records), 3)


if __name__ == '__main__':
    unittest.main()
