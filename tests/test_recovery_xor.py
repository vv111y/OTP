import unittest

from experiments.recovery.xor import compatible_keys, enumerate_sharing


class RecoveryXorTests(unittest.TestCase):
    def test_every_uniform_conditional_distribution_and_reconstruction(self):
        for bits in (1, 2, 4, 8):
            with self.subTest(bits=bits):
                size = 1 << bits
                evidence = enumerate_sharing(bits)
                self.assertEqual(evidence.trials, size * size)
                self.assertEqual(evidence.exact_reconstructions, size * size)
                # Check each key separately, not only an aggregate over a uniform prior.
                self.assertEqual(evidence.a, ((1,) * size,) * size)
                self.assertEqual(evidence.b, ((1,) * size,) * size)

    def test_losing_either_share_leaves_every_key_compatible(self):
        evidence = enumerate_sharing(4)
        for matrix in (evidence.a, evidence.b):
            for value in range(16):
                self.assertEqual(compatible_keys(matrix, value), tuple(range(16)))

    def test_high_bit_biased_control_discloses_key_bit_only_from_b(self):
        evidence = enumerate_sharing(4, range(8))
        self.assertEqual((evidence.exact_reconstructions, evidence.trials), (128, 128))
        # A is independent of the key but not uniform on the full domain.
        self.assertEqual(evidence.a, ((1,) * 8 + (0,) * 8,) * 16)
        for key, row in enumerate(evidence.b):
            expected = tuple(int((value >> 3) == (key >> 3)) for value in range(16))
            self.assertEqual(row, expected)
        for value in range(16):
            expected_a = tuple(range(16)) if value < 8 else ()
            expected_b = tuple(range(0, 8)) if value < 8 else tuple(range(8, 16))
            self.assertEqual(compatible_keys(evidence.a, value), expected_a)
            self.assertEqual(compatible_keys(evidence.b, value), expected_b)
        # B's uniform marginal under a uniform key prior masks its conditional leakage.
        self.assertEqual(tuple(sum(row[v] for row in evidence.b) for v in range(16)),
                         (8,) * 16)

    def test_repeated_mask_samples_are_counted(self):
        evidence = enumerate_sharing(2, (0, 0, 1, 2))
        self.assertEqual(evidence.a, ((2, 1, 1, 0),) * 4)
        self.assertEqual(evidence.b[1], (1, 2, 0, 1))
        self.assertEqual((evidence.exact_reconstructions, evidence.trials), (16, 16))

    def test_out_of_domain_rejected(self):
        for bits in (-1, 0, 9, 1.5, True):
            with self.subTest(bits=bits), self.assertRaises(ValueError):
                enumerate_sharing(bits)
        for masks in ((), (4,), (-1,), (True,), (0,) * 5, "00"):
            with self.subTest(masks=masks), self.assertRaises(ValueError):
                enumerate_sharing(2, masks)
        evidence = enumerate_sharing(2)
        for value in (-1, 4, True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                compatible_keys(evidence.a, value)


if __name__ == "__main__":
    unittest.main()
