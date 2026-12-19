from itertools import combinations
import unittest

from reference.entropy.extractor import MAX_BLOCK_BITS, extract


class ExtractorTests(unittest.TestCase):
    def test_hand_matrix(self):
        rows = ('010110', '001011', '100101', '110010')
        block = '101011'
        answer = ''.join(str(sum(int(a) * int(b) for a, b in zip(row, block, strict=True)) % 2)
                         for row in rows)
        self.assertEqual(answer, '1100')
        self.assertEqual(extract(block, '011010011', m=4), answer)

    def test_small_family(self):
        blocks = [f'{x:03b}' for x in range(8)]
        results = {x: [extract(x, f'{s:04b}', m=2) for s in range(16)] for x in blocks}
        for x in blocks:
            self.assertEqual(results[x][0], '00')
            for s, value in enumerate(results[x]):
                seed = f'{s:04b}'
                expected = ''.join(str(sum(int(x[j]) * int(seed[2+i-j]) for j in range(3)) % 2)
                                   for i in range(2))
                self.assertEqual(value, expected)
        for a, b in combinations(blocks, 2):
            self.assertEqual(sum(u == v for u, v in zip(results[a], results[b], strict=True)), 4)

    def test_limits_and_no_output(self):
        self.assertEqual(extract('1', '1', m=1), '1')
        self.assertEqual(extract('101', '', m=0), '')
        self.assertEqual(extract('1' + '0' * (MAX_BLOCK_BITS - 1),
                                 '0' * (MAX_BLOCK_BITS - 1) + '10010110', m=8), '10010110')

    def test_reject_malformed(self):
        for x, s, m in (('', '', 0), ('1' * (MAX_BLOCK_BITS + 1), '', 0), (b'1', '1', 1),
                        ('1', 1, 1), ('2', '1', 1), ('1', '０', 1), ('1 ', '01', 1),
                        ('0', '0', True), ('0', '0', 1.0), ('0', '', -1), ('0', '00', 2),
                        ('0', '0', 0), ('x', '', 0), ('11', '1', 1), ('11', '111', 1)):
            with self.subTest(x_length=len(x), seed=s, m=m), self.assertRaises(ValueError):
                extract(x, s, m=m)
