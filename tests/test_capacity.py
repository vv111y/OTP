import unittest

from capacity import GB, IDEAL, TB, Direction, complete_days, voice_example


class CapacityTests(unittest.TestCase):
    def test_decimal_baselines(self):
        self.assertEqual(TB, 1_000_000_000_000)
        self.assertEqual(GB, 1_000_000_000)
        self.assertEqual([n for _, n in IDEAL], [100_000, 10_000_000, 14_400_000, 2_250_000_000, 10_000_000_000])
        self.assertEqual([complete_days(TB, Direction(TB, 0, n)) for _, n in IDEAL],
                         [10_000_000, 100_000, 69_444, 444, 100])

    def test_voice_authentication_limits_duration(self):
        d = voice_example()
        self.assertEqual((d.daily_data, d.daily_auth), (19_200_000, 3_200_000))
        self.assertEqual(complete_days(900 * GB, d, d), 15_625)
        with self.assertRaises(ValueError):
            complete_days(900 * GB - 1, d, d)

    def test_directions_cannot_borrow(self):
        a = Direction(10, 0, 3)
        b = Direction(90, 0, 1)
        self.assertEqual(complete_days(100, a, b), 3)
        self.assertEqual(complete_days(100, Direction(100, 0, 4)), 25)

    def test_no_demand_and_missing_pool(self):
        self.assertIsNone(complete_days(0, Direction(0, 0, 0)))
        self.assertEqual(complete_days(9, Direction(9, 0, 1, authentication=1)), 0)
        self.assertEqual(complete_days(9, Direction(0, 9, 0, discarded_auth=2)), 4)

    def test_reject_invalid_byte_counts(self):
        for n in (-1, 0.5, True, "2"):
            with self.assertRaises(ValueError):
                Direction(1, 0, 1, padding=n)
            with self.assertRaises(ValueError):
                complete_days(n, Direction(0, 0, 0))
