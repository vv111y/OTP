import json
from dataclasses import replace
from hashlib import shake_256
from pathlib import Path
import unittest
from unittest.mock import patch

from experiments.authentication.receiver import Decision, Inbound
from experiments.authentication.restart import Fault, RestartableReceiver, SimulatedCrash, Snapshot, Store
from experiments.communications.codec import Frame, HEADER, MAX_PAYLOAD, TAG_SIZE, U64_LIMIT, decode, encode
from reference.authentication.tags import AUTH_SLOT_BYTES, MATRIX_KEY_BYTES, SlotMaterial, TagDomain
from reference.communications.exchange import AUTH_SLOT_BYTES as ACCOUNTED_SLOT_BYTES, xor_bytes

ROOT = Path(__file__).resolve().parents[1]
CONTEXT = bytes(range(16))
OTHER_CONTEXT = bytes(range(16, 32))


def disposable_partition(label, data_size, slot_count):
    # Public deterministic fixture only: disjoint physical positions in one
    # synthetic block, not evidence of independence or a provisioning scheme.
    backing = shake_256(b'A3.2 public test only: ' + label).digest(
        data_size + slot_count * AUTH_SLOT_BYTES)
    data = backing[:data_size]
    slots = {i: SlotMaterial.from_packed(backing[data_size + i * AUTH_SLOT_BYTES:
                                                data_size + (i + 1) * AUTH_SLOT_BYTES])
             for i in range(slot_count)}
    return data, slots


def signed_record(domain, sequence, offset, ciphertext):
    frame = Frame(domain.direction, domain.context_id, sequence, offset, ciphertext, bytes(TAG_SIZE))
    tag_input = encode(frame)[:-TAG_SIZE]
    return tag_input + domain.generate(tag_input)


class ReferenceTagTests(unittest.TestCase):
    def test_all_frozen_vectors(self):
        fixture = json.loads((ROOT / 'reference/authentication/vectors.json').read_text())
        keys = {k['id']: SlotMaterial(bytes.fromhex(k['matrix_key_hex']), bytes.fromhex(k['mask_hex']))
                for k in fixture['keys']}
        for v in fixture['vectors']:
            with self.subTest(vector=v['id']):
                header, ciphertext, wire_tag = (bytes.fromhex(v[k]) for k in
                                                ('header_hex', 'ciphertext_hex', 'wire_tag_hex'))
                _, _, direction, context, seq, _, _ = HEADER.unpack(header)
                domain = TagDomain(context, direction, {seq: keys[v['key_id']]})
                tag_input = header + ciphertext
                if v['expected'] == 'structural_refusal':
                    with patch('reference.authentication.tags._masked_tag') as calculation:
                        self.assertFalse(domain.verify(tag_input, wire_tag))
                        with self.assertRaises(ValueError):
                            domain.generate(tag_input)
                        calculation.assert_not_called()
                else:
                    tag = domain.generate(tag_input)
                    self.assertEqual(tag.hex(), v['computed_tag_hex'])
                    self.assertEqual(xor_bytes(tag, keys[v['key_id']].mask).hex(), v['unmasked_hash_hex'])
                    self.assertEqual(domain.verify(tag_input, wire_tag), v['expected'] == 'tag_match')

    def test_packed_key_and_trusted_slot_map(self):
        self.assertEqual((MATRIX_KEY_BYTES, AUTH_SLOT_BYTES), (4149, 4165))
        self.assertEqual(AUTH_SLOT_BYTES, ACCOUNTED_SLOT_BYTES)
        _, slots = disposable_partition(b'packing', 1, 1)
        d = TagDomain(CONTEXT, 0, slots)
        raw = signed_record(d, 0, 0, b'x')
        material = slots[0]
        flipped_unused_bit = material.matrix_key[:-1] + bytes([material.matrix_key[-1] ^ 1])
        same_bits = SlotMaterial.from_packed(flipped_unused_bit + material.mask)
        self.assertTrue(TagDomain(CONTEXT, 0, {0: same_bits}).verify(raw[:-16], raw[-16:]))
        slots.clear()
        self.assertTrue(d.verify(raw[:-16], raw[-16:]))
        with self.assertRaises(TypeError):
            d.slots[0] = same_bits
        for bad in (bytes(AUTH_SLOT_BYTES - 1), bytes(AUTH_SLOT_BYTES + 1), bytearray(AUTH_SLOT_BYTES)):
            with self.subTest(size=len(bad)), self.assertRaises(ValueError):
                SlotMaterial.from_packed(bad)
        for k, r in ((b'', material.mask), (material.matrix_key, b'')):
            with self.assertRaises(ValueError):
                SlotMaterial(k, r)
        for mapping in ({-1: material}, {U64_LIMIT: material}, {True: material}, {0: b'data'}):
            with self.assertRaises(ValueError):
                TagDomain(CONTEXT, 0, mapping)
        for context, direction in ((b'short', 0), (CONTEXT, 2), (CONTEXT, True)):
            with self.assertRaises(ValueError):
                TagDomain(context, direction, {})

    def test_all_bound_fields_and_precalculation_refusal(self):
        _, slots = disposable_partition(b'fields', 8, 2)
        domain = TagDomain(CONTEXT, 0, slots)
        raw = signed_record(domain, 0, 2, b'abc')
        data, tag = raw[:-TAG_SIZE], raw[-TAG_SIZE:]
        frame = decode(raw).frame
        # Offset, ciphertext, structurally valid length and different
        # provisioned slot all keep the old tag and must fail this fixture.
        for changed in (replace(frame, offset=3), replace(frame, ciphertext=b'xbc'),
                        replace(frame, ciphertext=b'abcd'), replace(frame, sequence=1)):
            with self.subTest(field=changed):
                self.assertFalse(domain.verify(encode(changed)[:-16], tag))
        self.assertFalse(domain.verify(data, bytes([tag[0] ^ 1]) + tag[1:]))
        # Invalid type/version/direction, context or missing slot, length
        # disagreement/empty/oversize, overflowing offset and wrong tag width.
        malformed = [
            bytes([2]) + data[1:], data[:1] + b'\x02' + data[2:],
            data[:2] + b'\x02' + data[3:],
            encode(replace(frame, context_id=OTHER_CONTEXT))[:-16],
            encode(replace(frame, direction=1))[:-16],
            encode(replace(frame, sequence=2))[:-16],
            data[:-1], data + b'x', data[:35] + b'\0\0', bytes(HEADER.size + MAX_PAYLOAD + 1),
            data[:27] + (U64_LIMIT - 2).to_bytes(8, 'big') + data[35:],
            bytearray(data),
        ]
        with patch('reference.authentication.tags._masked_tag') as calculation:
            for bad in malformed:
                with self.subTest(size=len(bad)):
                    self.assertFalse(domain.verify(bad, tag))
                    with self.assertRaises(ValueError):
                        domain.generate(bad)
            for bad_tag in (b'', tag[:-1], tag + b'x', bytearray(tag)):
                self.assertFalse(domain.verify(data, bad_tag))
            calculation.assert_not_called()

    def test_last_addressable_slot_and_interval(self):
        _, slots = disposable_partition(b'boundary', 1, 1)
        d = TagDomain(CONTEXT, 0, {U64_LIMIT - 1: slots[0]})
        raw = signed_record(d, U64_LIMIT - 1, U64_LIMIT - 1, b'x')
        self.assertTrue(d.verify(raw[:-16], raw[-16:]))
        with self.assertRaises(ValueError):
            Frame(0, CONTEXT, U64_LIMIT, 0, b'x', bytes(16))

    def test_context_direction_slot_and_purpose_domains(self):
        # Separate public backing regions for each (context,direction) and
        # separate data/slot regions within each. Distinct fixture values
        # show wrong-domain refusal, not statistical independence.
        data_size = AUTH_SLOT_BYTES
        region_size = data_size + 2 * AUTH_SLOT_BYTES
        backing = shake_256(b'A3.2 public domain fixtures').digest(4 * region_size)
        entries = {}
        for i, (context, direction) in enumerate((c, d) for c in (CONTEXT, OTHER_CONTEXT) for d in (0, 1)):
            start = i * region_size
            data = backing[start:start + data_size]
            slots = {j: SlotMaterial.from_packed(backing[start + data_size + j * AUTH_SLOT_BYTES:
                                                        start + data_size + (j + 1) * AUTH_SLOT_BYTES])
                     for j in range(2)}
            domain = TagDomain(context, direction, slots)
            records = []
            for seq in (0, 1):
                # Different sequence in this fixture also gets disjoint data bytes.
                ciphertext = xor_bytes(b'v1!', data[3 + seq * 3:6 + seq * 3])
                raw = signed_record(domain, seq, 3 + seq * 3, ciphertext)
                records.append(raw)
                self.assertTrue(domain.verify(raw[:-16], raw[-16:]))
                # Accidentally authenticating with the other slot or with
                # data-purpose bytes is detectable for these test values.
                wrong_slot = TagDomain(context, direction, {seq: slots[1 - seq]})
                wrong_purpose = TagDomain(context, direction, {seq: SlotMaterial.from_packed(data)})
                self.assertFalse(wrong_slot.verify(raw[:-16], raw[-16:]))
                self.assertFalse(wrong_purpose.verify(raw[:-16], raw[-16:]))
            entries[context, direction] = (domain, records)
        _, records = entries[CONTEXT, 0]
        raw = records[0]
        frame = decode(raw).frame
        for key, (target, _) in entries.items():
            if key == (CONTEXT, 0):
                continue
            self.assertFalse(target.verify(raw[:-16], raw[-16:]))
            edited = replace(frame, context_id=target.context_id, direction=target.direction)
            self.assertFalse(target.verify(encode(edited)[:-16], frame.tag))
            # The same addressed input under accidentally substituted
            # foreign authentication material must fail in the fixture.
            wrong_allocation = TagDomain(CONTEXT, 0, {0: target.slots[0]})
            self.assertFalse(wrong_allocation.verify(raw[:-16], raw[-16:]))


class ReceiverWitnessTests(unittest.TestCase):
    def setUp(self):
        self.pad, slots = disposable_partition(b'receiver', 32, 2)
        # Distinct TagDomain objects represent the already-provisioned matching pair.
        self.sender = TagDomain(CONTEXT, 0, slots)
        self.verifier = TagDomain(CONTEXT, 0, slots)
        self.raw = signed_record(self.sender, 0, 5, xor_bytes(b'v1!', self.pad[5:8]))
        self.inbound = Inbound(CONTEXT, 0, 'A', slots=2, data_bytes=len(self.pad), records=2, attempts=2)

    def receiver(self, store, history):
        def verify(tag_input, tag):
            before = store.snapshot
            result = self.verifier.verify(tag_input, tag)
            history.append(('verify', before, result))
            return result

        def decrypt(frame):
            history.append(('decrypt', store.snapshot))
            end = frame.offset + len(frame.ciphertext)
            return xor_bytes(frame.ciphertext, self.pad[frame.offset:end])

        def display(text):
            history.append(('display', store.snapshot, text))

        return RestartableReceiver(store, verify, decrypt, display)

    def test_no_preverification_release_actual_tags(self):
        store, history = Store.fresh(self.inbound), []
        receiver = self.receiver(store, history)
        frame = decode(self.raw).frame
        self.assertEqual(receiver.receive(self.raw[:-1]), Decision('malformed', 2))
        self.assertEqual(receiver.receive(encode(replace(frame, direction=1))), Decision('wrong domain', 2))
        self.assertEqual(history, [])
        self.assertEqual(store.snapshot, Snapshot(2))
        # A genuine XOR ciphertext altered in transit retains the original tag.
        changed = replace(frame, ciphertext=bytes([frame.ciphertext[0] ^ 1]) + frame.ciphertext[1:])
        self.assertEqual(receiver.receive(encode(changed)), Decision('invalid tag', 1))
        self.assertEqual(history, [('verify', Snapshot(1), False)])
        self.assertEqual(store.snapshot, Snapshot(1))
        # Genuine record after a fresh wrapper (same durable-modeled state).
        receiver = self.receiver(store, history)
        self.assertEqual(receiver.receive(self.raw), Decision('accepted', 0, ('A', 'v1!')))
        committed = Snapshot(0, ((0, (5, 8)),))
        self.assertEqual(history, [('verify', Snapshot(1), False), ('verify', Snapshot(0), True),
                                   ('decrypt', committed), ('display', committed, ('A', 'v1!'))])
        self.assertEqual(store.snapshot, committed)
        self.assertEqual(self.receiver(store, history).receive(self.raw), Decision('replay', 0))
        fresh = signed_record(self.sender, 1, 8, xor_bytes(b'x', self.pad[8:9]))
        self.assertEqual(receiver.receive(fresh), Decision('exhausted', 0))
        self.assertEqual(len(history), 4)

    def test_interrupted_precommit_and_postcommit(self):
        for fault, before_retry, reason, before_events, after_events in (
            (Fault.AFTER_DEBIT, Snapshot(1), 'accepted', (), ('verify', 'decrypt', 'display')),
            (Fault.AFTER_VERIFICATION, Snapshot(1), 'accepted', ('verify',), ('verify', 'verify', 'decrypt', 'display')),
            (Fault.AFTER_COMMIT, Snapshot(1, ((0, (5, 8)),)), 'replay', ('verify',), ('verify',)),
        ):
            with self.subTest(fault=fault):
                store, history = Store.fresh(self.inbound), []
                with self.assertRaises(SimulatedCrash):
                    self.receiver(store, history).receive(self.raw, fault)
                self.assertEqual(tuple(event[0] for event in history), before_events)
                self.assertEqual(store.snapshot, before_retry)
                self.assertEqual(self.receiver(store, history).receive(self.raw).reason, reason)
                self.assertEqual(tuple(event[0] for event in history), after_events)
                self.assertEqual(store.snapshot.spent, ((0, (5, 8)),))
                self.assertEqual(store.snapshot.remaining, 1 if reason == 'replay' else 0)

    def test_two_bad_checks_exhaust_budget_without_payload_release(self):
        store, history = Store.fresh(self.inbound), []
        receiver = self.receiver(store, history)
        bad = self.raw[:-1] + bytes([self.raw[-1] ^ 1])
        self.assertEqual(receiver.receive(bad), Decision('invalid tag', 1))
        self.assertEqual(receiver.receive(bad), Decision('invalid tag', 0))
        self.assertEqual(receiver.receive(self.raw), Decision('exhausted', 0))
        self.assertEqual(store.snapshot, Snapshot(0))
        self.assertEqual(history, [('verify', Snapshot(1), False), ('verify', Snapshot(0), False)])


if __name__ == '__main__':
    unittest.main()
