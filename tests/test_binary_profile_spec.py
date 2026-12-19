import base64
import re
import unittest

from experiments.communications.codec import HEADER, MAX_PAYLOAD, TAG_SIZE


class BinaryProfileVectors(unittest.TestCase):
    def test_fixed_header_and_limits(self):
        header = b'OTP-BIN/1 D 0000000000000001 0000000000000003 00000001 00000000\n'
        self.assertEqual(len(header), 64)
        self.assertEqual(header[55:], b'00000000\n')
        self.assertEqual(base64.b64encode(bytes.fromhex('00ff80')), b'AP+A')
        size = lambda n: len(header) + len(base64.b64encode(bytes(n)))
        limit = max(n for n in range(MAX_PAYLOAD + 1) if size(n) <= MAX_PAYLOAD)
        self.assertEqual(limit, 3024)
        self.assertEqual(limit * (2**32 - 1), 12_987_981_100_080)
        for length, wire in ((0, 117), (1, 121), (2, 121), (3, 121), (1000, 1453),
                             (3024, 4149), (3025, 4270)):
            chunks = [min(limit, length - i) for i in range(0, length, limit)] or [0]
            total = sum(size(n) for n in chunks)
            self.assertEqual(total, 64 * len(chunks) + 4 * ((length + 2) // 3))
            self.assertEqual(total + (HEADER.size + TAG_SIZE) * len(chunks), wire)
        full, tail = divmod(10**10, limit)
        self.assertEqual((full + 1, full * size(limit) + size(tail)), (3_306_879, 13_544_973_592))

    def test_canonical_records(self):
        def valid(record):
            match = re.fullmatch(rb'OTP-BIN/1 ([DC]) [0-9a-f]{16} ([0-9a-f]{16}) ([0-9a-f]{8}) ([0-9a-f]{8})\n([^\n]*)', record)
            if not match or len(record) > MAX_PAYLOAD:
                return False
            length, count, index = (int(x, 16) for x in match.group(2, 3, 4))
            if count != max(1, (length + 3023) // 3024):
                return False
            body = match[5]
            if match[1] == b'C':
                return index == 0xffffffff and not body
            try:
                data = base64.b64decode(body, validate=True)
            except ValueError:
                return False
            return (index < count and len(data) == min(3024, length - index * 3024)
                    and base64.b64encode(data) == body)

        one = b'OTP-BIN/1 D 0000000000000001 0000000000000001 00000001 00000000\nAA=='
        cancel = b'OTP-BIN/1 C 0000000000000001 0000000000000003 00000001 ffffffff\n'
        empty = b'OTP-BIN/1 D 0000000000000001 0000000000000000 00000001 00000000\n'
        three = b'OTP-BIN/1 D 0000000000000001 0000000000000003 00000001 00000000\nAP+A'
        for record in (one, cancel, empty, three):
            self.assertTrue(valid(record))
        for record in (one[:-4] + b'AB==', one[:-2], one + b'\n', cancel + b'AA==',
                       cancel.replace(b'ffffffff', b'00000000'), empty.replace(b' D ', b' C '),
                       three.replace(b'+', b'-'), three.replace(b' 00000001 ', b' 00000002 '),
                       three.replace(b'00000000\n', b'00000001\n'), three[:-4]):
            self.assertFalse(valid(record), record)
