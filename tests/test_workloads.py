import json
import unittest
from pathlib import Path

from experiments.communications.codec import MAX_PAYLOAD, OVERHEAD


class WorkloadTests(unittest.TestCase):
    def test_text_accounting(self):
        path = Path(__file__).resolve().parents[1] / 'workloads/messages.json'
        profiles = json.loads(path.read_text(encoding='utf-8'))['scenarios']
        self.assertCountEqual([p['id'] for p in profiles], ['personal', 'small_rd_team', 'emergency'])
        for p in profiles:
            with self.subTest(profile=p['id']):
                dist, limits = p['distribution'], p['rejection_limits']
                self.assertEqual(dist['idle_days'] + dist['active_days'], dist['next_refill_day'])
                self.assertTrue(set(p['senders']) <= set(p['participants']))
                authors, copies = len(p['senders']), len(p['participants']) - 1
                count = payload = 0
                for block in (p['routine'], p['burst']):
                    n, size = block['count_per_sender'], block['payload_bytes']
                    self.assertTrue(n > 0 and 1 <= size <= MAX_PAYLOAD)
                    last = block['start_seconds'] + (n - 1) * block['spacing_seconds']
                    self.assertTrue(0 <= block['start_seconds'] <= last < 86400)
                    count += n
                    payload += n * size
                self.assertEqual(p['active_day'], dict(
                    authored_messages=count * authors, authored_payload_bytes=payload * authors,
                    frames=count * authors * copies, pairwise_payload_bytes=payload * authors * copies,
                    frame_bytes=(payload + count * OVERHEAD) * authors * copies))
                self.assertLessEqual(count * dist['active_days'], limits['max_auth_slots_per_direction'])
                self.assertLessEqual(payload * dist['active_days'], limits['max_data_bytes_per_direction'])
