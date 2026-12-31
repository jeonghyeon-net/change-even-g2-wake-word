"""Checks for the stock-structure head tools (head66, train66); synthetic inputs only."""
import unittest
from importlib.util import find_spec
from pathlib import Path

LAB = (find_spec('numpy') and find_spec('espeakng_loader') and
       Path('data/codec.bin').is_file() and
       any(Path('.').glob('LAB_ONLY_f2ef0e6b*.fwpk.test')))
if LAB:
    import numpy as np
    from check31 import FIELDS
    from head66 import Head
    import train66 as t


@unittest.skipUnless(LAB, 'requires restored lab fixtures and Python dependencies')
class HeadTools(unittest.TestCase):
    def test_stock_patch_roundtrip(self):
        h = Head()
        patch = h.patch()
        self.assertEqual(len(patch), sum(n for _, n in FIELDS))
        self.assertEqual(Head().patch(), patch)
        q = h.quantised()
        for k in ('E', 'M', 'q', 'taps', 'bias'):
            np.testing.assert_array_equal(getattr(q, k), getattr(h, k))

    def test_masks_kept(self):
        h = Head()
        rng = np.random.default_rng(1)
        h.E += rng.normal(0, 30, h.E.shape)
        h.M += rng.normal(0, 30, h.M.shape)
        q = h.quantised()
        self.assertFalse(q.E[~h.Eon.astype(bool)].any())
        self.assertFalse(q.M[~h.Mon.astype(bool)].any())
        self.assertTrue(q.E.min() >= -127 and q.E.max() <= 128)
        self.assertTrue(q.M.min() >= -128 and q.M.max() <= 127)

    def test_stream_start_rows_are_empty(self):
        rng = np.random.default_rng(2)
        front = rng.normal(0, 3, (40, 42)).astype('f')
        first = np.zeros(40, int)
        idx = np.arange(40)
        fh, valid = t.history(front, idx, first)
        self.assertEqual(valid[0].sum(), 1)
        self.assertTrue(valid[12].all())
        h = Head()
        _, (hist, *_rest) = t.forward(h, (fh, valid))
        self.assertFalse(hist[0, :-1].any())
        np.testing.assert_allclose(t.scores(h, front, idx[10:], first=first),
                                   t.scores(h, front, idx[10:]), rtol=0, atol=0)

    def test_gradients(self):
        rng = np.random.default_rng(3)
        front = rng.normal(0, 3, (30, 42))
        idx = np.arange(8, 30)
        first = np.zeros(30, int)
        h = Head()
        for k in ('E', 'taps', 'M', 'q', 'bias', 'B', 'b'):
            setattr(h, k, getattr(h, k).astype(np.float64))
        g = rng.normal(size=(len(idx), 2))
        fh = t.history(front, idx, first)
        s, cache = t.forward(h, fh)
        grad = t.grads(h, fh, cache, g)
        for key, pos in (('E', (3, 5)), ('M', (7, 9)), ('q', (11, 0)), ('taps', (4, 2))):
            p = getattr(h, key)
            if key in ('E', 'M') and not (h.Eon if key == 'E' else h.Mon)[pos]:
                continue
            eps = 1e-3
            old = p[pos]
            p[pos] = old+eps
            up = (t.forward(h, fh)[0]*g).sum()
            p[pos] = old-eps
            down = (t.forward(h, fh)[0]*g).sum()
            p[pos] = old
            self.assertAlmostEqual(float(grad[key][pos]), float((up-down)/(2*eps)), delta=1e-6+1e-4*abs(grad[key][pos]))

    def test_decision_matches_cpu_probe(self):
        rng = np.random.default_rng(4)
        for _ in range(20):
            p = np.clip(rng.random((120, 2))*np.array([.75, .7]), 0, 1).astype('f')
            p[rng.random(120) < .6] = 0
            self.assertEqual(t.decide(p), t.decide_exact(p))


if __name__ == '__main__':
    unittest.main()
