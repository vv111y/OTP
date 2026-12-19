import json
import unittest
from pathlib import Path

from experiments.communications.codec import OVERHEAD
from experiments.communications.pairwise_groups import Group, small_rd_team
from reference.authentication.tags import AUTH_SLOT_BYTES


class GroupCostTests(unittest.TestCase):
    def test_fixed_team_counts_one_upload_per_shared_record(self):
        path = Path(__file__).resolve().parents[1] / 'workloads/messages.json'
        team = next(p for p in json.loads(path.read_text(encoding='utf-8'))['scenarios']
                    if p['id'] == 'small_rd_team')
        n = len(team['participants'])
        self.assertEqual(team['senders'], team['participants'])
        days = team['distribution']['active_days']
        blocks = team['routine'], team['burst']
        slots = days * sum(b['count_per_sender'] for b in blocks)
        data = days * sum(b['count_per_sender'] * b['payload_bytes'] for b in blocks)
        limits = team['rejection_limits']
        self.assertLessEqual(slots, limits['max_auth_slots_per_direction'])
        self.assertLessEqual(data, limits['max_data_bytes_per_direction'])
        issued = n * (limits['max_data_bytes_per_direction']
                      + limits['max_auth_slots_per_direction'] * AUTH_SLOT_BYTES)
        shared = n * slots, n * data, n * slots * AUTH_SLOT_BYTES, n * (data + slots * OVERHEAD), issued
        self.assertEqual(shared, (280, 200704, 1166200, 215544, 1594944))
        pair = small_rd_team().totals()
        self.assertEqual((pair.frames, pair.data_bytes, pair.auth_bytes, pair.wire_bytes,
                          pair.provisioned_bytes), tuple(x * (n - 1) for x in shared))
        self.assertEqual((pair.authored, pair.authored_bytes, pair.demands), (280, 200704, 840))
        self.assertEqual((issued * n, pair.provisioned_bytes * 2), (6379776, 9569664))

    def test_full_replacement_cost_at_each_roster_transition(self):
        g = Group(('A', 'B', 'C'), data_bytes=12, slots=2)
        unique = copied = 0
        for step, (pairs, streams, copies) in enumerate(((3, 3, 9), (6, 7, 25), (6, 10, 34),
                                                         (9, 14, 50), (12, 18, 66), (15, 22, 82))):
            if step == 0:
                g.send('A', 'xyz')
            elif step == 1:
                g.join('D')
            elif step == 2:
                g.depart('C')
                g.send('B', '✓')
            elif step == 3:
                g.join('C')
            elif step == 4:
                g.replace('D', 'E')
            else:
                g.replace('B', 'B')
            members = len(g.members)
            fresh = members * (12 + 2 * AUTH_SLOT_BYTES)
            unique += fresh
            copied += members * fresh
            self.assertEqual(g.totals().provisioned_bytes, pairs * 16684)
            self.assertEqual((unique, copied), (streams * 8342, copies * 8342))
        pair = g.totals()
        self.assertEqual((unique, copied, 2 * pair.provisioned_bytes), (183524, 684044, 500520))
        self.assertEqual((pair.frames, pair.wire_bytes), (4, 224))
        self.assertEqual(pair.authored_bytes + pair.authored * OVERHEAD, 112)
