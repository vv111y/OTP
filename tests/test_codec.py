import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

from experiments.communications.codec import Frame, decode, encode

SPEC = Path(__file__).resolve().parents[1] / 'specs/communications/envelope.md'
EXAMPLE = bytes.fromhex(SPEC.read_text(encoding='utf-8').split('```text\n', 1)[1].split('```', 1)[0])
FRAME = Frame(0, bytes(range(16)), 7, 32, bytes.fromhex('a1b2c3'), bytes(range(240, 256)))


class CodecTests(unittest.TestCase):
    def test_published_example(self):
        self.assertEqual(len(EXAMPLE), 56)
        decoded = decode(EXAMPLE)
        self.assertEqual(decoded.frame, FRAME)
        self.assertEqual(decoded.tag_input, EXAMPLE[:40])
        self.assertEqual(encode(decoded.frame), EXAMPLE)

    def test_exact_boundaries(self):
        for size in (1, 4096):
            frame = replace(FRAME, direction=1, sequence=2**64-1, offset=2**64-size, ciphertext=b'\xff'*size)
            raw = encode(frame)
            self.assertEqual(len(raw), 53+size)
            self.assertEqual(raw[35:37], size.to_bytes(2, 'big'))
            self.assertEqual(decode(raw).frame, frame)
            self.assertEqual(decode(raw).tag_input, raw[:-16])
        self.assertEqual(decode(encode(replace(FRAME, offset=0, sequence=0))).frame.offset, 0)

    def test_malformed_records_never_reach_consumer(self):
        consume = Mock()
        invalid = [EXAMPLE[:end] for end in range(len(EXAMPLE))]
        invalid += [EXAMPLE + b'\x00', EXAMPLE*2, bytearray(EXAMPLE)]
        invalid += [EXAMPLE[:i] + bytes([value]) + EXAMPLE[i+1:]
                    for i, value in ((0, 2), (1, 0), (2, 2), (36, 2), (36, 4))]
        invalid += [EXAMPLE[:35] + n.to_bytes(2, 'big') + bytes(n) + FRAME.tag for n in (0, 4097)]
        invalid += [EXAMPLE[:27] + (2**64-2).to_bytes(8, 'big') + EXAMPLE[35:]]
        for i, raw in enumerate(invalid):
            with self.subTest(case=i), self.assertRaises(ValueError):
                consume(decode(raw))
        consume.assert_not_called()
        consume(decode(EXAMPLE))
        consume.assert_called_once()

    def test_opaque_bytes_are_unverified(self):
        changed = EXAMPLE[:-1] + b'\xfe'
        decoded = decode(changed)
        self.assertEqual(decoded.tag_input, EXAMPLE[:40])
        self.assertNotEqual(decoded.frame.tag, FRAME.tag)
        self.assertEqual(encode(decoded.frame), changed)

    def test_reject_invalid_construction_without_truncating(self):
        invalid = dict(context_id=(bytes(15), bytes(17)), sequence=(-1, 2**64, True),
                       offset=(-1, 2**64-2), direction=(2, False), ciphertext=(b'', bytes(4097)),
                       tag=(bytes(15), bytes(17), bytearray(16)))
        for name, values in invalid.items():
            for value in values:
                with self.subTest(field=name), self.assertRaises(ValueError):
                    replace(FRAME, **{name: value})
