import unittest

from workloads.network_admin import Event, compare, count
from workloads.onward_web import onward_web


class OnwardWebTests(unittest.TestCase):
    def test_matched_request_response_and_contexts(self):
        access, a, b = onward_web()
        self.assertEqual(access.events, (a.events[0], a.events[1], Event('traffic', 3000, 8177), a.events[2]))
        self.assertEqual([e.kind for e in a.events], ['start', 'restart', 'traffic'])
        self.assertEqual([e.kind for e in b.events], ['start'])
        for hop, endpoints, demand, restarts in (
            (access, ('user', 'gateway'), (10089, 24530), 1),
            (a, ('gateway', 'origin A'), (7089, 16353), 1),
            (b, ('gateway', 'origin B'), (3000, 8177), 0),
        ):
            for c in compare(hop, slots_per_direction=4).values():
                self.assertEqual((c.endpoints, c.application_bytes, c.restarts), (endpoints, demand, restarts))
                self.assertEqual((c.peer_changes, c.state_losses), (0, 0))

    def test_directional_costs_and_refill_boundaries(self):
        access, a, b = onward_web(b_offline=True)
        for hop, records, data, auth, refills in (
            (access, (5, 8), (10129, 24594), (20825, 33320), 1),
            (a, (4, 5), (7121, 16393), (16660, 20825), 1),
            (b, (1, 3), (3008, 8201), (4165, 12495), 0),
        ):
            results = compare(hop, slots_per_direction=4)
            self.assertTrue(all(c.refusal is None for c in results.values()))
            c = results['pad']
            self.assertEqual((c.pad_records, c.pad_data_bytes, c.pad_auth_bytes), (records, data, auth))
            self.assertEqual((c.pairing_trips, c.restart_trips, c.refill_trips), (1, 0, refills))
            self.assertEqual(c.pad_supply_bytes, (1 + refills) * 66088)
            self.assertEqual((results['wireguard-psk'].psk_bytes, results['wireguard-psk'].trips), (32, 1))
            for mode in ('wireguard', 'hybrid-ssh'):
                self.assertEqual(results[mode].trips, 0)
        for slots, total in [(4, 5), (5, 4), (8, 3)]:
            self.assertEqual(sum(count(h, 'pad', slots_per_direction=slots).trips for h in (access, a, b)), total)

    def test_missing_provisioning_and_identity(self):
        access, a, b = onward_web()
        self.assertTrue(all(c.refusal is None for h in (access, a) for c in compare(h).values()))
        for mode, c in compare(b, slots_per_direction=4).items():
            self.assertEqual(c.application_bytes, (3000, 8177))
            expected = 'offline provisioning unavailable' if mode in ('pad', 'wireguard-psk') else None
            self.assertEqual(c.refusal, expected)
        unknown = onward_web(b_verified=False)[2]
        self.assertTrue(all(c.refusal == 'unverified identity' for c in compare(unknown).values()))

    def test_uncertain_restart_requires_two_new_bindings(self):
        hops = onward_web(restart='rollback', b_offline=True)
        costs = [count(h, 'pad', slots_per_direction=4) for h in hops]
        self.assertEqual([c.restart_trips for c in costs], [1, 1, 0])
        self.assertEqual([c.trips for c in costs], [3, 2, 1])
        self.assertEqual([count(h, 'wireguard-psk').trips for h in hops], [1, 1, 1])
