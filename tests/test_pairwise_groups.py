import unittest
from itertools import combinations

from experiments.communications.pairwise_groups import Group, Totals, small_rd_team
from reference.communications.interop import process_pair, public_fixture


class PairwiseTests(unittest.TestCase):
    def test_team_cycle_and_scaling(self):
        team = small_rd_team()
        self.assertEqual(team.totals(), Totals(280, 200704, 840, 840, 0, 602112, 3498600, 646632, 6, 0, 4784832))
        for n in (2, 4, 5):
            g = team if n == 4 else small_rd_team(tuple(map(str, range(n))))
            contexts = set()
            for a, b in combinations(g.members, 2):
                ab, ba = g.route(a, b), g.route(b, a)
                self.assertEqual((ab.direction, ba.direction, ab.context), (0, 1, ba.context))
                self.assertNotIn(ab.context, contexts)
                contexts.add(ab.context)
                for route in (ab, ba):
                    self.assertEqual((route.data_bytes, route.slots), (50176, 70))
            t = g.totals()
            self.assertEqual((len(contexts), t.authored, t.frames, t.data_bytes, t.provisioned_bytes),
                             (n * (n - 1) // 2, n * 70, n * (n - 1) * 70,
                              n * (n - 1) * 50176, n * (n - 1) * 398736))

    def test_match_actual_pair(self):
        g = Group(('A', 'B'), data_bytes=12, slots=2)
        material = public_fixture((12, 12), (2, 2))
        with process_pair(bytes(range(16)), material, data_bytes=(12, 12), slots=(2, 2), attempts=(3, 3)) as pair:
            wire = 0
            for name, peer, text in [('A', pair.a, 'v1!'), ('B', pair.b, '✓')]:
                g.send(name, text)
                wire += len(peer.send(text))
            a, b = pair.a.state()[1], pair.b.state()[1]
        t = g.totals()
        self.assertEqual((t.data_bytes, t.auth_bytes, t.wire_bytes, t.provisioned_bytes),
                         (a.data_bytes + b.data_bytes, a.auth_bytes + b.auth_bytes, wire, len(material)))
        self.assertEqual((t.data_bytes, t.auth_bytes, t.wire_bytes, t.provisioned_bytes), (6, 8330, 112, 16684))

    def test_churn_preserves_survivors_and_retires_both_directions(self):
        g = Group(('A', 'B', 'C'), data_bytes=12, slots=2)
        g.send('A', 'xyz')
        ab, ac = g.route('A', 'B'), g.route('A', 'C')
        g.join('D')
        self.assertEqual((g.route('A', 'B'), g.route('A', 'D').slots), (ab, 0))
        g.depart('C')
        with self.assertRaises(KeyError):
            g.route('C', 'A')
        with self.assertRaises(ValueError):
            g.send('C', 'x')
        self.assertEqual(g.send('B', '✓'), {'A': 'sent', 'D': 'sent'})
        g.join('C')
        self.assertNotEqual(g.route('A', 'C').context, ac.context)
        self.assertEqual(g.route('A', 'C').data_bytes, 0)
        old = {p: g.route('D', p).context for p in ('A', 'B', 'C')}
        g.replace('D', 'E')
        self.assertNotIn('D', g.members)
        for peer, context in old.items():
            self.assertNotEqual(g.route('E', peer).context, context)
            self.assertEqual(g.route(peer, 'E').slots, 0)
        self.assertEqual(g.route('A', 'B'), ab)
        self.assertEqual(g.totals(), Totals(2, 6, 4, 4, 0, 12, 16660, 224, 12, 6, 200208))
        previous = g.route('B', 'A')
        g.replace('B', 'B')
        self.assertNotEqual(g.route('B', 'A').context, previous.context)
        self.assertEqual((g.route('A', 'B').slots, g.route('B', 'A').slots), (0, 0))
        self.assertEqual((g.totals().issued_pairs, g.totals().retired_pairs), (15, 9))

    def test_exhaustion_is_local_and_atomic_per_copy(self):
        for data, slots, reason in [(3, 2, 'data exhausted'), (12, 1, 'slots exhausted')]:
            g = Group(('A', 'B'), data_bytes=data, slots=slots)
            g.send('A', 'xyz')
            ab = g.route('A', 'B')
            g.join('C')
            self.assertEqual(g.send('A', 'x'), {'B': reason, 'C': 'sent'})
            self.assertEqual(g.route('A', 'B'), ab)
            self.assertEqual(g.send('B', 'x'), {'A': 'sent', 'C': 'sent'})
            t = g.totals()
            self.assertEqual((t.demands, t.frames, t.data_bytes, t.wire_bytes), (5, 4, 6, 218))

    def test_unavailable_after_emission_is_not_a_refund(self):
        g = Group(('A', 'B', 'C'), data_bytes=12, slots=1)
        self.assertEqual(g.send('A', 'x', unavailable={'B'}), {'B': 'unavailable', 'C': 'sent'})
        self.assertEqual(g.send('A', 'x'), {'B': 'slots exhausted', 'C': 'slots exhausted'})
        t = g.totals()
        self.assertEqual((t.demands, t.frames, t.unavailable, t.data_bytes, t.auth_bytes, t.wire_bytes),
                         (4, 2, 1, 2, 8330, 108))

    def test_invalid_operations_precede_debits(self):
        g = Group(('A', 'B'), data_bytes=12, slots=2)
        t = g.totals()
        for operation in (lambda: g.join('B'), lambda: g.replace('A', 'B'), lambda: g.depart('X'),
                          lambda: g.send('A', 'x', unavailable={'X'}), lambda: g.send('A', ''),
                          lambda: g.send('A', '✓' * 1400)):
            with self.assertRaises(ValueError):
                operation()
            self.assertEqual((g.members, g.totals()), (('A', 'B'), t))
