import unittest

from experiments.lifecycle.live import first_reuse
from experiments.lifecycle.search import ORDINARY, replay, search


class SearchTests(unittest.TestCase):
    def test_progress_under_ordinary_load(self):
        for split in (False, True):
            trial = replay(ORDINARY, split=split, size=3, capacity=6)
            self.assertFalse(trial.refused)
            self.assertEqual([e.packet.interval for e in trial.outputs], [(0, 3), (3, 6)])
            self.assertFalse(any(e.retransmission for e in trial.outputs))
            self.assertEqual(trial.positions(), (6, 0, 0))

    def test_copies_are_counted_once_until_last_live_copy_is_lost(self):
        trace = (("A", "reserve"), ("A", "check"), ("A", "clone"))
        for split in (False, True):
            self.assertEqual(replay(trace, split=split).positions(), (0, 2, 0))
            one = trace + (("A", "restart"),)
            self.assertEqual(replay(one, split=split).positions(), (0, 2, 0))
            self.assertEqual(replay(one + (("B", "restart"),), split=split).positions(), (0, 0, 2))

    def test_loss_after_claim_leaves_only_split_copy_usable(self):
        trace = (("A", "reserve"), ("A", "check"), ("A", "clone"), ("A", "lose-output"))
        self.assertEqual(replay(trace, split=False).positions(), (0, 0, 2))
        self.assertEqual(replay(trace, split=True).positions(), (0, 2, 0))
        retry = trace + (("B", "emit"),)
        self.assertTrue(replay(retry, split=False).refused)
        self.assertEqual(replay(retry, split=True).positions(), (2, 0, 0))

    def test_unchecked_copy_left_after_split_claim_is_stale(self):
        trace = (("A", "reserve"), ("A", "clone"), ("A", "check"), ("A", "restart"))
        self.assertEqual(replay(trace, split=True).positions(), (0, 0, 2))
        self.assertTrue(replay(trace + (("B", "check"),), split=True).refused)
        self.assertEqual(replay(trace, split=False).positions(), (0, 2, 0))

    def test_saved_output_survives_lost_reply_and_copy(self):
        trace = (("A", "reserve"), ("A", "check"), ("A", "lose-reply"),
                 ("A", "clone"), ("A", "restart"), ("B", "retransmit"))
        for split in (False, True):
            trial = replay(trace, split=split)
            self.assertEqual([e.retransmission for e in trial.outputs], [False, True])
            self.assertIsNone(first_reuse(trial.outputs))
            self.assertEqual(trial.positions(), (2, 0, 0))

    def test_first_reuse_requires_five_steps_in_matched_search(self):
        self.assertEqual(search(4)[1].reuse, 0)
        independent, split = search(5)
        self.assertEqual((independent.reuse, split.reuse), (0, 16))
        self.assertEqual(len(split.shortest), 5)
        self.assertTrue(replay(split.shortest, split=False).refused)
        trial = replay(split.shortest, split=True)
        first, second = first_reuse(trial.outputs)
        self.assertNotEqual(first.operation, second.operation)
        self.assertEqual(first.interval, second.interval)
        self.assertEqual(trial.positions(), (2, 0, 0))

    def test_matched_search_counts(self):
        independent, split = search()
        self.assertEqual((independent.paths, split.paths), (6134, 6134))
        self.assertEqual((independent.reuse, split.reuse), (0, 176))
        self.assertEqual((independent.progress, split.progress), (3428, 3500))
        self.assertEqual((independent.refused, split.refused), (460, 200))
        self.assertEqual((independent.released, independent.pending, independent.wasted), (7032, 5384, 8988))
        self.assertEqual((split.released, split.pending, split.wasted), (7176, 5272, 8956))
