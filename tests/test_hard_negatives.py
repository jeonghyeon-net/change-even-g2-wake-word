import unittest

from g2lab.hard_negatives import checkpoint_key, mine


class NegativeGroups(unittest.TestCase):
    def test_quota_includes_easy_group_and_nonzero_offsets(self):
        idx = mine([-9, -2, -3, 5, 6, 4, 2, 3], [3, 3, 2], 2)
        self.assertEqual([sorted(idx[i:i+2]) for i in (0, 2, 4)],
                         [[1, 2], [3, 4], [6, 7]])

    def test_invalid_training_batch(self):
        for sizes in ([], [1], [2, 1], [0, 2], [1.5, 0.5]):
            with self.assertRaises(ValueError):
                mine([0, 0], sizes, 1)
        with self.assertRaises(ValueError):
            mine([0, float('nan')], [2], 1)
        with self.assertRaises(ValueError):
            mine([0, 0], [2], 0)

    def test_background_failures_cannot_be_bought_with_recall(self):
        def rank(a, w):
            return checkpoint_key(a, [-1], w, margin=2, positive=1)

        self.assertLess(rank([-1], [-1] * 500), rank([0.4], [2] * 500))
        self.assertLess(rank([-1], [2]), rank([-2], [-1]))
        self.assertLess(rank([-2], [2]), rank([-1], [2]))
        for invalid in ([], [float('inf')], [[0]]):
            with self.assertRaises(ValueError):
                rank(invalid, [1])
