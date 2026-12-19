import unittest
from dataclasses import replace
from fractions import Fraction
from math import ceil

from workloads.break_even import Workshop
from workloads.networks import matched


TIE = Workshop(14_878_584, 111_589_380)


class BreakEvenTests(unittest.TestCase):
    def test_encoded_days_and_fleet(self):
        days = Workshop().media()
        for name, fresh, service, units, rate in (
            ('file', 10_026_000 * (1400 + 4165), '31113.2388', '5001.32388', 14_936_285),
            ('voice', 360_400 * (184 + 4165), '2915.037392', '2181.5037392', 404_895),
            ('video', 1_801_500 * 5897 + 1_800_500 * 4897, '12209.05688', '3110.905688', 5_080_625),
        ):
            row = days[name]
            self.assertEqual((row.fresh_bytes, row.visits, row.labour_seconds), (fresh, 1, 2100))
            self.assertEqual((row.service_seconds, row.units), (Fraction(service), Fraction(units)))
            self.assertEqual(ceil(row.min_entropy_bits_per_second), rate)
            self.assertTrue(row.within_window)
            self.assertEqual(row.comparable_units is None, name == 'voice')
        self.assertEqual(days['voice'].barriers, ('b_to_a exceeds loss limit',))
        fleet = Workshop().media(200_000, pairs=2, stock_days=3)['file']
        self.assertEqual((fleet.fresh_bytes, fleet.visits, fleet.window_seconds), (223_178_760_000, 2, 86_400))
        self.assertEqual(fleet.service_seconds, Fraction('120252.9552'))
        self.assertEqual(ceil(fleet.min_entropy_bits_per_second), 22_967_742)
        self.assertIsNone(fleet.min_copy_bytes_per_second)
        self.assertFalse(fleet.within_window)
        pacing = Workshop().media(200_000, stock_days=3, reserve_days=2)['file']
        self.assertEqual(pacing.window_seconds, 86_400)

    def test_two_sides_and_tie(self):
        for entropy, copy, seconds, units in (
            (29_757_168, 111_589_380, 18_100, 3700),
            (14_878_584, 223_178_760, 32_600, 5150),
            (14_878_584, 111_589_380, 33_100, 5200),
            (14_878_584, 55_794_690, 34_100, 5300),
            (7_439_292, 111_589_380, 63_100, 8200),
        ):
            with self.subTest(entropy=entropy, copy=copy):
                shop = Workshop(entropy, copy)
                row = shop.media()['file']
                self.assertEqual((row.service_seconds, row.units), (seconds, units))
                self.assertEqual(row.within_window, seconds <= 33_100)
                self.assertEqual(row.comparable_units is None, seconds > 33_100)
                self.assertEqual(entropy >= row.min_entropy_bits_per_second, row.within_window)
                self.assertEqual(copy >= row.min_copy_bytes_per_second if row.min_copy_bytes_per_second
                                 else False, row.within_window)
                self.assertEqual(shop.media(86_400)['file'].comparable_units - 5200, units - 5200)
        exact = TIE.media()['file']
        self.assertEqual((exact.min_entropy_bits_per_second, exact.min_copy_bytes_per_second),
                         (14_878_584, 111_589_380))

    def test_time_and_price_are_distinct(self):
        for field in ('handling_seconds', 'trip_seconds'):
            for step in (-1, 1):
                row = replace(TIE, **{field: getattr(TIE, field) + step}).media()['file']
                self.assertEqual((row.service_seconds, row.units), (33_100 + step, 5200 + step))
        late = TIE.media(33_099)['file']
        self.assertEqual(late.units, 5200)
        self.assertIsNone(late.comparable_units)
        expensive = replace(TIE, labour_units_per_second=2).media()['file']
        self.assertEqual(expensive.comparable_units, 7300)
        self.assertIsNone(TIE.media(3100)['file'].min_entropy_bits_per_second)
        self.assertIsNone(TIE.media(32_100)['file'].min_copy_bytes_per_second)

    def test_finite_network_requirements_and_premiums(self):
        shop = Workshop()
        rows = matched(b_offline=True)
        for name, visits, psk, premium in (
            ('admin', 3, 2, '2101.319641856'),
            ('site', 6, 3, '6302.639285376'),
            ('web', 3, 3, '1.319640192'),
        ):
            pad = shop.network(rows[name]['pad'])
            alt = shop.network(rows[name]['wireguard-psk'])
            self.assertEqual((pad.fresh_bytes, pad.visits), (visits * 1024 * 8261, visits))
            self.assertEqual((alt.fresh_bytes, alt.visits), (32 * psk, psk))
            margins = shop.network_premiums(name, b_offline=True)
            self.assertEqual(margins, {'wireguard-psk': Fraction(premium), 'hybrid-ssh': pad.units,
                                       'wireguard': pad.units})
            self.assertEqual(alt.units + Fraction(premium), pad.units)
        gap = shop.network_premiums('site')['wireguard-psk']
        self.assertLess(6302, gap)
        self.assertGreater(6303, gap)
        self.assertEqual(shop.network(rows['site']['pad']).service_seconds, Fraction('12626.39290368'))

    def test_no_ranking_across_refusals_or_missed_windows(self):
        shop = Workshop()
        for name, options in (('web', {}), ('web', {'b_offline': True, 'b_verified': False}),
                              ('admin', {'unattended': True}), ('site', {'unattended': True}),
                              ('site', {'deadline_seconds': 12_600})):
            self.assertEqual(set(shop.network_premiums(name, **options).values()), {None})
        web = matched()['web']
        for mode, demand in web.items():
            row = shop.network(demand)
            self.assertTrue(row.within_window)
            self.assertEqual(bool(row.barriers), mode in ('pad', 'wireguard-psk'))
        short = shop.network(matched()['site']['pad'], 12_600)
        self.assertIsNone(short.min_entropy_bits_per_second)
        self.assertIsNone(short.min_copy_bytes_per_second)

    def test_zero_rates_and_invalid_inputs(self):
        admin = matched()['admin']
        for shop in (Workshop(0, 0), Workshop(0, 1), Workshop(1, 0)):
            for row in (shop.media()['file'], shop.network(admin['pad']), shop.network(admin['wireguard-psk'])):
                self.assertIsNone(row.service_seconds)
                self.assertIsNone(row.units)
                self.assertIsNone(row.comparable_units)
            self.assertEqual(shop.network(admin['wireguard'], 0).comparable_units, 0)
            self.assertEqual(set(shop.network_premiums('admin').values()), {None})
        for invalid in (-1, True, 0.1, None):
            for field in vars(TIE):
                with self.assertRaises(ValueError):
                    replace(TIE, **{field: invalid})
            with self.assertRaises(ValueError):
                TIE.media(invalid)
            with self.assertRaises(ValueError):
                TIE.network(admin['pad'], invalid)
