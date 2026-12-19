from dataclasses import replace
import unittest

from workloads.network_admin import Event, compare, count
from workloads.site_tunnel import site_tunnel


class SiteTunnelTests(unittest.TestCase):
    def test_matched_endpoints_demand_and_visits(self):
        results = compare(site_tunnel(), slots_per_direction=512)
        for item in results.values():
            self.assertEqual(item.endpoints, ('west gateway', 'east gateway'))
            self.assertEqual(item.application_bytes, (7_000_000, 8_000_000))
            self.assertEqual((item.peer_changes, item.lost_devices, item.restarts, item.state_losses),
                             (2, 1, 2, 1))
            self.assertIsNone(item.refusal)
        pad = results['pad']
        self.assertEqual(pad.pad_records, (1715, 1959))
        self.assertEqual(pad.pad_data_bytes, (7_013_720, 8_015_672))
        self.assertEqual(pad.pad_auth_bytes, (7_142_975, 8_159_235))
        self.assertEqual((pad.pairing_trips, pad.refill_trips, pad.restart_trips), (3, 2, 1))
        self.assertEqual((pad.trips, pad.pad_supply_bytes), (6, 50_755_584))
        psk = results['wireguard-psk']
        self.assertEqual((psk.trips, psk.psk_bytes), (3, 96))
        for mode in ('wireguard', 'hybrid-ssh'):
            self.assertEqual(results[mode].trips, 0)

    def test_refill_boundary_and_uncertain_restart_cost(self):
        hop = site_tunnel()
        def measure(slots):
            return count(hop, 'pad', slots_per_direction=slots)
        self.assertEqual([measure(s).refill_trips for s in (733, 734, 735)], [2, 1, 0])
        self.assertEqual((measure(1024).trips, measure(1024).pad_supply_bytes), (4, 67_674_112))
        clean = replace(hop, events=hop.events[:-1] + (replace(hop.events[-1], kind='restart'),))
        recovered = count(clean, 'pad', slots_per_direction=1024)
        self.assertEqual((recovered.trips, recovered.pad_records), (3, measure(1024).pad_records))

    def test_directional_parameter_and_unavailable_visits(self):
        hop = site_tunnel(0, 4088, offline=False)
        self.assertEqual(hop.events[2], Event('loss', 0, 12264))
        results = compare(hop, slots_per_direction=2)
        self.assertEqual(results['pad'].pad_records, (0, 8))
        for mode, item in results.items():
            self.assertEqual(item.application_bytes, (0, 32704))
            self.assertEqual(item.refusal is not None, mode in ('pad', 'wireguard-psk'))
        self.assertTrue(all(c.refusal for c in compare(site_tunnel(verified=False)).values()))
        for bad in (-1, True, 1.5):
            with self.assertRaises(ValueError):
                site_tunnel(bad)
