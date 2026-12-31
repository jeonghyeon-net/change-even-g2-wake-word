"""Regression checks for stock64 using public synthetic inputs only."""
import unittest
from importlib.util import find_spec
from pathlib import Path

LAB = (find_spec('numpy') and find_spec('espeakng_loader') and
       Path('data/codec.bin').is_file() and
       any(Path('.').glob('LAB_ONLY_f2ef0e6b*.fwpk.test')))
if LAB:
    import numpy as np
    import stock64 as s


@unittest.skipUnless(LAB, 'requires restored lab fixtures and Python dependencies')
class StockControls(unittest.TestCase):
    def test_inputs(self):
        image = s.reference()
        self.assertEqual(image[s.OFFSET-256:s.OFFSET-247], b'hey_even\0')
        pcm, labels = s.frozen()
        self.assertEqual(sum(row[4] in s.ENGLISH for row in labels), 42)
        self.assertEqual(len(pcm), 4760320)

    def test_split_noise_and_quarters(self):
        pcm = np.zeros(2560)
        pcm[100:1100] = pcm[1500:2500] = 500
        original = pcm.copy()
        labels = [(0, 2, '', 0, 'Hey Even', ''), (2, 4, '', 0, 'other', '')]
        samples = dict(s.perturbations(pcm, labels))
        np.testing.assert_array_equal(pcm, original)
        inside = pcm != 0
        for name, mask in [('inside10', inside), ('outside10', ~inside)]:
            np.testing.assert_array_equal(samples[name][mask], samples['noise10'][mask])
            np.testing.assert_array_equal(samples[name][~mask], pcm[~mask])
        for q in range(4):
            lo = 100 + 250*q
            y = samples[f'mute{q+1}']
            np.testing.assert_array_equal(y[:lo], pcm[:lo])
            np.testing.assert_array_equal(y[lo+250:], pcm[lo+250:])
            self.assertFalse(y[lo+80:lo+170].any())
        counts = s.summarize([(0, 5, '', 0, 'Hey Even', '')], [(0, 0), (1, 0)])
        self.assertEqual(counts['duplicate'], 1)

    def test_erased_readout_keeps_second_output(self):
        import relearn65 as r
        head = r.process(s.reference())
        zero = r.replace(head, np.zeros(125), 0)
        other = r.replace(head, np.full(125, -127), 2.5)
        self.assertEqual(r.replace(other, np.zeros(125), 0), zero)
        self.assertEqual(zero[:2], bytes(2))
        self.assertEqual(head[2:516], zero[2:516])
        mask = np.frombuffer(head[4:516], '<u4')
        index = 516
        for row in mask:
            if row & 128:
                self.assertEqual(zero[index], 127)
                index += 1
            if row & 64:
                self.assertEqual(zero[index], head[index])
                index += 1
        self.assertEqual(index, len(head))

    def test_relearn_alignment(self):
        import relearn65 as r
        self.assertTrue(set(r.TRAIN).isdisjoint(r.TEST))
        labels = [(2320, 3120, 'Hey Even'), (10000, 11200, 'Hi Even')]
        hits, counts = r.score({(0, 100), (1, 100), (10, 101), (12, 101)}, labels)
        self.assertEqual(hits, {(0, 100), (1, 101)})
        self.assertEqual(counts['repeat', 100], 1)
        self.assertEqual(counts['outside', 101], 1)

    @unittest.skipUnless(Path('/tmp/csky-tc/bin/csky-abiv2-elf-objdump').is_file(),
                         'requires the optional C-SKY toolchain')
    def test_queue_and_loser_suppression(self):
        import queue13
        probe = s.Probe(s.stock)
        code = queue13.get(s.stock)
        for adjustment in (0, 150):
            for gap in (9, 10):
                probe.reset()
                both = probe.step((.90, .85), adjustment=adjustment)
                self.assertEqual([e[1] for e in both], [100, 101])
                self.assertEqual(queue13.batch(code, probe.raw, both)[1], 101)
                for _ in range(gap-1):
                    self.assertFalse(probe.step((0, 0), adjustment=adjustment))
                later = probe.step((.90, 0), adjustment=adjustment)
                self.assertEqual([e[1] for e in later], [] if gap == 9 else [100])
