"""C4.1 byte-count witness only; no message parser or authentication implementation."""
import unittest

from experiments.communications.codec import Frame, decode, encode
from reference.communications.exchange import AUTH_SLOT_BYTES


PREFIX = b"OTP-MSG/1\n"
PLAIN = PREFIX + b"1 ! 5\nHello\n"
STRUCTURED = (
    PREFIX + b"1 ! 6\nHi \xe2\x9c\x93\n"
    b"2 ! 10\n1797631200\n3 ! 10\n1797631201\n"
    b"4 ! 10\n1797631291\n5 ! 9\nrecipient\n"
    b"6 ! 10\n1797631300\n"
)


class MessageProfileSizing(unittest.TestCase):
    @staticmethod
    def frame(payload):
        # Use bytes of the stated size as dummy ciphertext to test actual v1
        # framing, not encryption or interpretation of a structured payload.
        return Frame(0, bytes(range(16)), 7, 32, payload, bytes(16))

    def test_documented_example_sizes(self):
        for payload, data_bytes, frame_bytes, pool_bytes in (
            ("Hi ✓".encode(), 6, 59, 4171),
            (PLAIN, 22, 75, 4187),
            (STRUCTURED, 111, 164, 4276),
        ):
            with self.subTest(payload=payload):
                self.assertEqual(payload.decode("utf-8").encode("utf-8"), payload)
                self.assertEqual(len(payload), data_bytes)
                frame = self.frame(payload)
                record = encode(frame)
                self.assertEqual(len(record), frame_bytes)
                self.assertEqual(decode(record).frame, frame)
                self.assertEqual(len(decode(record).tag_input), 37 + data_bytes)
                self.assertEqual(data_bytes + AUTH_SLOT_BYTES, pool_bytes)

    def test_byte_length_and_field_overhead(self):
        value = "Hi ✓".encode()
        self.assertEqual(len(value), 6)
        self.assertEqual(len(value.decode()), 4)
        self.assertEqual(len(b"1 ! 6\n" + value + b"\n"), 1 + 1 + 6 + 5)
        reference = b"000102030405060708090a0b0c0d0e0f/0/0000000000000007"
        self.assertEqual(len(reference), 51)
        self.assertEqual(len(PLAIN + b"7 ! 51\n" + reference + b"\n"), 22 + 59)

    def test_content_only_boundaries(self):
        for n, expected in ((1, 18), (4076, 4096), (4077, 4097)):
            with self.subTest(n=n):
                value = b"x" * n
                payload = PREFIX + b"1 ! " + str(n).encode() + b"\n" + value + b"\n"
                self.assertEqual(len(payload), expected)
                if n == 4077:
                    with self.assertRaises(ValueError):
                        encode(self.frame(payload))
                else:
                    record = encode(self.frame(payload))
                    self.assertEqual(len(record), expected + 53)
                    self.assertEqual(decode(record).frame.ciphertext, payload)
        self.assertEqual(4096 + AUTH_SLOT_BYTES, 8261)
