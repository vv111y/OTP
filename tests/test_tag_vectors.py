"""A3.1 fixture checks; deliberately not a production verifier."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

from experiments.communications.codec import decode, encode

N = 33064
ROOT = Path(__file__).resolve().parents[1]


def direct_rows(matrix_key, padded_input):
    # Independent of the fixture producer's XOR of packed column windows.
    key_bits = [(byte >> (7 - bit)) & 1 for byte in matrix_key for bit in range(8)]
    columns = [j for j in range(N) if padded_input[j // 8] & (128 >> (j % 8))]
    output = bytearray(16)
    for row in range(128):
        parity = sum(key_bits[N - 1 + row - column] for column in columns) % 2
        output[row // 8] |= parity << (7 - row % 8)
    return bytes(output)


def parts(vector):
    return tuple(bytes.fromhex(vector[field]) for field in
                 ('header_hex', 'ciphertext_hex', 'wire_tag_hex'))


class TagVectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads((ROOT / 'reference/authentication/vectors.json').read_text())
        cls.keys = {key['id']: key for key in cls.fixture['keys']}
        cls.vectors = {vector['id']: vector for vector in cls.fixture['vectors']}

    def test_key_packing_and_distinct_positive_slots(self):
        self.assertTrue(self.fixture['synthetic'])
        self.assertEqual(len(self.keys), 2)
        self.assertEqual(len(self.keys), len(self.fixture['keys']))
        key_material, masks = [], []
        for obj in self.keys.values():
            k, r = (bytes.fromhex(obj[name]) for name in ('matrix_key_hex', 'mask_hex'))
            self.assertEqual(len(k), 4149)
            self.assertEqual(len(r), 16)
            self.assertEqual(k[-1] & 1, 0)
            self.assertGreater(len(set(k)), 2)
            self.assertGreater(len(set(r)), 2)
            key_material.append(k)
            masks.append(r)
        self.assertNotEqual(*key_material)
        self.assertNotEqual(*masks)
        short, long = (self.vectors[name] for name in ('one-byte', 'max-length'))
        self.assertNotEqual(short['key_id'], long['key_id'])
        # The slot is addressed by context, direction and sequence (bytes 2:27).
        self.assertNotEqual(parts(short)[0][2:27], parts(long)[0][2:27])

    def test_structural_and_tag_vectors(self):
        self.assertEqual(len(self.vectors), len(self.fixture['vectors']))
        self.assertEqual(set(self.vectors), {
            'one-byte', 'max-length', 'changed-offset', 'changed-tag', 'empty-ciphertext'})
        expected = {
            'one-byte': (1, 54, 'tag_match'),
            'max-length': (4096, 4149, 'tag_match'),
            'changed-offset': (1, 54, 'tag_mismatch'),
            'changed-tag': (1, 54, 'tag_mismatch'),
            'empty-ciphertext': (0, 53, 'structural_refusal'),
        }
        for name, vector in self.vectors.items():
            with self.subTest(vector=name):
                header, ciphertext, supplied_tag = parts(vector)
                self.assertEqual(len(header), 37)
                self.assertEqual(len(supplied_tag), 16)
                record = header + ciphertext + supplied_tag
                length, total, verdict = expected[name]
                self.assertEqual(vector['expected'], verdict)
                self.assertEqual(len(ciphertext), length)
                self.assertEqual(int.from_bytes(header[35:37], 'big'), length)
                self.assertEqual(len(record), total)
                self.assertEqual(vector['record_bytes'], total)
                if verdict == 'structural_refusal':
                    with self.assertRaises(ValueError):
                        decode(record)
                    for field in ('hash_input_sha256', 'unmasked_hash_hex', 'computed_tag_hex'):
                        self.assertNotIn(field, vector)
                    continue
                decoded = decode(record)
                self.assertEqual(decoded.tag_input, header + ciphertext)
                self.assertEqual(decoded.frame.tag, supplied_tag)
                self.assertEqual(encode(decoded.frame), record)
                padded = header + ciphertext + bytes(4096 - length)
                self.assertEqual(len(padded), 4133)
                self.assertEqual(sha256(padded).hexdigest(), vector['hash_input_sha256'])
                key = self.keys[vector['key_id']]
                result = direct_rows(bytes.fromhex(key['matrix_key_hex']), padded)
                self.assertEqual(result.hex(), vector['unmasked_hash_hex'])
                mask = bytes.fromhex(key['mask_hex'])
                tag = bytes(a ^ b for a, b in zip(result, mask))
                self.assertEqual(tag.hex(), vector['computed_tag_hex'])
                self.assertEqual(tag == supplied_tag, verdict == 'tag_match')

    def test_negative_variants_isolate_fields(self):
        positive = self.vectors['one-byte']
        altered_offset = self.vectors['changed-offset']
        altered_tag = self.vectors['changed-tag']
        empty = self.vectors['empty-ciphertext']
        h, c, t = parts(positive)
        h2, c2, t2 = parts(altered_offset)
        self.assertEqual(h2[:27], h[:27])
        self.assertEqual(h2[35:], h[35:])
        self.assertEqual(int.from_bytes(h2[27:35], 'big'),
                         int.from_bytes(h[27:35], 'big') + 1)
        self.assertEqual((c2, t2), (c, t))
        self.assertEqual(altered_offset['key_id'], positive['key_id'])
        self.assertNotEqual(altered_offset['unmasked_hash_hex'], positive['unmasked_hash_hex'])
        self.assertEqual(parts(altered_tag), (h, c, t[:-1] + bytes([t[-1] ^ 1])))
        self.assertEqual(altered_tag['key_id'], positive['key_id'])
        self.assertEqual(altered_tag['unmasked_hash_hex'], positive['unmasked_hash_hex'])
        self.assertEqual(parts(empty), (h[:35] + b'\x00\x00', b'', t))
