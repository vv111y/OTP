import unittest
from dataclasses import replace

from workloads.network_admin import ADMIN, compare
from workloads.networks import matched
from workloads.site_tunnel import site_tunnel


class MatchedNetworkTests(unittest.TestCase):
    def test_common_demand_and_pair_events(self):
        rows = matched()
        for case, app, byte_hops, changes, restarts, losses, rollbacks, psk in (
            ('admin', (480, 16872), 17352, 1, 2, 0, 1, 2),
            ('site', (7000000, 8000000), 15000000, 2, 2, 1, 1, 3),
            ('web', (10089, 24530), 69238, 0, 2, 0, 0, 3),
        ):
            for mode, d in rows[case].items():
                with self.subTest(case=case, mode=mode):
                    self.assertEqual((d.application_bytes, d.byte_hops), (app, byte_hops))
                    self.assertEqual(sum(c.peer_changes for c in d.pairs), changes)
                    self.assertEqual(sum(c.restarts for c in d.pairs), restarts)
                    self.assertEqual(sum(c.lost_devices for c in d.pairs), losses)
                    self.assertEqual(sum(c.state_losses for c in d.pairs), rollbacks)
                    if case == 'web':
                        a, b = (c.application_bytes for c in d.pairs[1:])
                        self.assertEqual((a[0] + b[0], a[1] + b[1]), app)
                    if mode != 'pad':
                        trips = psk if mode == 'wireguard-psk' else 0
                        self.assertEqual((d.trips, d.supply_bytes), (trips, 32 * trips))

    def test_directional_peaks_per_pair_period(self):
        peaks = {'admin': (4, 1, 1), 'site': (735, 734, 490, 245), 'web': (8, 5, 3)}
        for s in (1, 3, 4, 5, 8, 64, 245, 490, 512, 733, 734, 735, 1024):
            for case, modes in matched(s).items():
                d = modes['pad']
                trips = sum(1 + (n - 1) // s for n in peaks[case])
                self.assertEqual((d.trips, d.supply_bytes), (trips, trips * 2 * s * 8261))
                self.assertEqual(sum(c.refill_trips for c in d.pairs), trips - len(peaks[case]))
        for case, records, data, auth in (('admin', 10, 17432, 41650),
                                          ('site', 3674, 15029392, 15302210),
                                          ('web', 26, 69446, 108290)):
            pairs = matched()[case]['pad'].pairs
            self.assertEqual(sum(sum(c.pad_records) for c in pairs), records)
            self.assertEqual(sum(sum(c.pad_data_bytes) for c in pairs), data)
            self.assertEqual(sum(sum(c.pad_auth_bytes) for c in pairs), auth)

    def test_keep_unmet_web_demand_and_failure_location(self):
        for s in (4, 512, 1024):
            possible = matched(s, b_offline=True)['web']
            unknown = matched(s, b_offline=True, b_verified=False)['web']
            for mode, d in matched(s)['web'].items():
                self.assertFalse(possible[mode].refusals)
                self.assertEqual(unknown[mode].refusals, ((('gateway', 'origin B'), 'unverified identity'),))
                refusal = ((('gateway', 'origin B'), 'offline provisioning unavailable'),)
                self.assertEqual(d.refusals, refusal if mode in ('pad', 'wireguard-psk') else ())
                self.assertEqual((d.byte_hops, d.trips, d.supply_bytes),
                                 (possible[mode].byte_hops, possible[mode].trips, possible[mode].supply_bytes))

    def test_same_visit_total_can_hide_a_required_reissue(self):
        rows = matched()
        for case, hop, clean_trips, refills in (('admin', ADMIN, 2, 0), ('site', site_tunnel(), 6, 3)):
            clean = replace(hop, events=hop.events[:-1] + (replace(hop.events[-1], kind='restart'),))
            for mode, c in compare(clean, slots_per_direction=512).items():
                original, = rows[case][mode].pairs
                self.assertEqual((c.application_bytes, c.pad_records), (original.application_bytes, original.pad_records))
                if mode == 'pad':
                    self.assertEqual((original.restart_trips, c.restart_trips), (1, 0))
                    self.assertEqual((c.trips, c.refill_trips), (clean_trips, refills))
                else:
                    self.assertEqual(c.trips, original.trips)
        for mode, d in matched(b_offline=True, web_restart='rollback')['web'].items():
            self.assertEqual(d.trips, 5 if mode == 'pad' else rows['web'][mode].trips)
            self.assertEqual(sum(c.restart_trips for c in d.pairs), 2 if mode == 'pad' else 0)
