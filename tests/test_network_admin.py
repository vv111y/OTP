from dataclasses import replace
import unittest

from workloads.network_admin import ADMIN, Event, Hop, compare, count


class NetworkAdminTests(unittest.TestCase):
    def test_identical_trace_and_accounting(self):
        results = compare(ADMIN, slots_per_direction=3)
        self.assertEqual(set(results), {'hybrid-ssh', 'wireguard', 'wireguard-psk', 'pad'})
        for item in results.values():
            self.assertEqual(item.endpoints, ('admin client', 'managed host'))
            self.assertEqual(item.application_bytes, (480, 16872))
            self.assertEqual((item.peer_changes, item.restarts, item.state_losses), (1, 2, 1))
            self.assertIsNone(item.refusal)
        pad = results['pad']
        self.assertEqual(pad.pad_records, (4, 6))
        self.assertEqual(pad.pad_data_bytes, (512, 16920))
        self.assertEqual(pad.pad_auth_bytes, (16660, 24990))
        self.assertEqual((pad.pairing_trips, pad.refill_trips, pad.restart_trips), (2, 1, 1))
        self.assertEqual(pad.pad_supply_bytes, 198264)
        self.assertEqual((results['wireguard-psk'].psk_bytes, results['wireguard-psk'].trips), (64, 2))
        for mode in ('hybrid-ssh', 'wireguard'):
            self.assertEqual((results[mode].trips, results[mode].pad_supply_bytes, results[mode].psk_bytes), (0, 0, 0))

    def test_idle_and_restart_events(self):
        for item in compare(replace(ADMIN, events=())).values():
            self.assertEqual((item.trips, item.application_bytes), (0, (0, 0)))
        idle = replace(ADMIN, events=(Event('start'), Event('restart'), Event('rollback')))
        pad = count(idle, 'pad')
        self.assertEqual((pad.trips, pad.restarts, pad.restart_trips), (2, 2, 1))
        self.assertEqual((pad.pad_data_bytes, pad.pad_auth_bytes), ((0, 0), (0, 0)))
        self.assertEqual(count(idle, 'wireguard-psk').trips, 1)

    def test_joint_refill_and_fresh_pools(self):
        hop = Hop('a', 'b', (Event('start', 4088, 4088), Event('traffic', 1, 1)))
        pad = count(hop, 'pad', slots_per_direction=1)
        self.assertEqual((pad.pad_records, pad.refill_trips, pad.trips), ((2, 2), 1, 2))
        self.assertEqual(count(hop, 'pad', slots_per_direction=2).refill_trips, 0)
        loss = replace(hop, events=(Event('start', 1), Event('loss', 4089)))
        fresh = count(loss, 'pad', slots_per_direction=2)
        self.assertEqual((fresh.peer_changes, fresh.lost_devices, fresh.trips, fresh.refill_trips), (1, 1, 2, 0))
        self.assertEqual(count(loss, 'wireguard-psk').psk_bytes, 64)

    def test_refusals_preserve_required_demand(self):
        for mode, item in compare(replace(ADMIN, offline=False), slots_per_direction=3).items():
            self.assertEqual(item.application_bytes, (480, 16872))
            self.assertEqual(item.refusal is not None, mode in ('pad', 'wireguard-psk'))
        for item in compare(replace(ADMIN, verified=False)).values():
            self.assertEqual(item.refusal, 'unverified identity')

    def test_invalid_schema(self):
        for events in ((Event('start', True),), (Event('start', 0, -1),), (Event('change'),),
                       (Event('start'), Event('start')), (Event('start'), Event('unknown'))):
            with self.assertRaises(ValueError):
                compare(replace(ADMIN, events=events))
        for bad in (0, True, -1, 2.5):
            with self.assertRaises(ValueError):
                count(ADMIN, 'pad', slots_per_direction=bad)
        with self.assertRaises(ValueError):
            compare(Hop('a', 'a', ()))
        with self.assertRaises(ValueError):
            count(ADMIN, 'unknown')
