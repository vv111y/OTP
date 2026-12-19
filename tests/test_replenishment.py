import unittest
from fractions import Fraction

from workloads.media import profile_counts, read_profiles
from workloads.replenishment import replenish


PLAN = dict(bytes_per_pair_period=51_864_498_000, period_seconds=86_400, stock_periods=3,
            refill_at_periods=1, pairs=2, custody_copies=2, entropy_bits_per_second=16_000_000,
            copy_bytes_per_second=100_000_000, labour_seconds_per_pair=300, trip_seconds_per_pair=1800)


def run_batch(**changes):
    return replenish(**(PLAN | changes))


class ReplenishmentTests(unittest.TestCase):
    def test_media_batches(self):
        profiles = read_profiles()
        cases = {p['id']: p for p in profiles['scenarios']}
        for name, daily, fresh, copied, generation, copying, service, on_time in (
            ('file', 51_864_498_000, 207_457_992_000, 414_915_984_000,
             '103728.996', '4149.15984', '112078.15584', False),
            ('voice', 1_535_664_400, 6_142_657_600, 12_285_315_200,
             '3071.3288', '122.853152', '7394.181952', True),
        ):
            with self.subTest(workload=name):
                counts = profile_counts(profiles['accounting'], profiles['pools'], cases[name])
                self.assertEqual(sum(d['data_secret_bytes'] + d['auth_secret_bytes']
                                     for d in counts['directions'].values()), daily)
                batch = run_batch(bytes_per_pair_period=daily)
                self.assertEqual((batch.fresh_bytes, batch.copied_bytes), (fresh, copied))
                self.assertEqual((batch.trips, batch.handling_seconds, batch.travel_seconds), (2, 600, 3600))
                self.assertEqual((batch.labour_seconds, batch.reserve_seconds, batch.interval_seconds),
                                 (4200, 86_400, 172_800))
                self.assertEqual(batch.generation_seconds, Fraction(generation))
                self.assertEqual(batch.copy_seconds, Fraction(copying))
                self.assertEqual(batch.service_seconds, Fraction(service))
                self.assertTrue(batch.keeps_pace)
                self.assertEqual(batch.meets_reserve, on_time)
                self.assertEqual(batch.feasible, on_time)

    def test_file_entropy_bound(self):
        bound = Fraction(3_457_633_200_000_000, 162_605_917)
        exact = run_batch(entropy_bits_per_second=bound)
        self.assertEqual(exact.service_seconds, 86_400)
        self.assertTrue(exact.feasible)
        self.assertFalse(run_batch(entropy_bits_per_second=bound - Fraction(1, 10**20)).feasible)
        self.assertFalse(run_batch(entropy_bits_per_second=21_263_883).feasible)
        self.assertTrue(run_batch(entropy_bits_per_second=21_263_884).feasible)
        self.assertEqual(run_batch(entropy_bits_per_second=32_000_000).service_seconds,
                         Fraction('60213.65784'))

    def test_reserve_does_not_guarantee_sustainable_service(self):
        plan = dict(bytes_per_pair_period=1, period_seconds=1, stock_periods=3, refill_at_periods=2,
                    pairs=1, entropy_bits_per_second=16, copy_bytes_per_second=4,
                    labour_seconds_per_pair=0, trip_seconds_per_pair=0)
        exact = run_batch(**plan)
        self.assertEqual((exact.fresh_bytes, exact.service_seconds, exact.interval_seconds), (1, 1, 1))
        self.assertTrue(exact.feasible)
        extra = run_batch(**plan, custody_copies=3)
        self.assertEqual((extra.fresh_bytes, extra.copied_bytes, extra.trips), (1, 3, 1))
        self.assertEqual(extra.service_seconds, Fraction(5, 4))
        self.assertTrue(extra.meets_reserve)
        self.assertFalse(extra.keeps_pace)
        self.assertFalse(extra.feasible)
        empty = run_batch(**(plan | dict(refill_at_periods=0)))
        self.assertTrue(empty.keeps_pace)
        self.assertFalse(empty.meets_reserve)

    def test_zero_and_insufficient_rates(self):
        for entropy, copy in ((0, 0), (0, 100), (100, 0), (1, 100_000_000), (32_000_000, 1)):
            with self.subTest(entropy=entropy, copy=copy):
                batch = run_batch(entropy_bits_per_second=entropy, copy_bytes_per_second=copy)
                self.assertEqual(batch.generation_seconds is None, entropy == 0)
                self.assertEqual(batch.copy_seconds is None, copy == 0)
                self.assertEqual(batch.service_seconds is None, not (entropy and copy))
                self.assertFalse(batch.meets_reserve)
                self.assertFalse(batch.keeps_pace)
                self.assertFalse(batch.feasible)

    def test_reject_invalid_inputs_even_with_unavailable_rate(self):
        for name in PLAN:
            for value in (-1, True, 1.5, float('nan'), float('inf'), '2', None):
                with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                    run_batch(**{'entropy_bits_per_second': 0, name: value})
        for name, value in (('pairs', 0), ('custody_copies', 1), ('stock_periods', 0),
                            ('bytes_per_pair_period', 0), ('period_seconds', 0),
                            ('refill_at_periods', 3), ('refill_at_periods', 4),
                            ('refill_at_periods', Fraction(1, 2))):
            with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                run_batch(**{name: value})
