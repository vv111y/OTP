from collections import Counter, defaultdict
from fractions import Fraction
import unittest

from experiments.communications.codec import HEADER
from experiments.communications.relay import profile_first_day, run_trial


def observation(sizes, middle, padded):
    profile, _ = profile_first_day('personal')
    times = (0, middle, 60)
    messages = []
    for time, size in zip(times, sizes, strict=True):
        text = 'x' * size
        if padded:
            text = (f'{size:02}' + text).ljust(32)
        messages.append((time, text))
    result = run_trial(profile, messages, [(t,) for t in times], attempts=3, context=bytes(16))
    return tuple((e.at, e.record[:HEADER.size], len(e.record)) for e in result.incoming)


class MetadataTests(unittest.TestCase):
    def test_ordered_headers_and_cost(self):
        for sizes in ((8, 24, 16), (24, 8, 16)):
            for padded in (False, True):
                trace = observation(sizes, 10, padded)
                lengths = (32, 32, 32) if padded else sizes
                for i, (_, header, size) in enumerate(trace):
                    self.assertEqual(HEADER.unpack(header), (1, 1, 0, bytes(16), i, sum(lengths[:i]), lengths[i]))
                    self.assertEqual(size, 53 + lengths[i])
                self.assertEqual(sum(e[2] for e in trace), 255 if padded else 207)

    def test_increment_over_prior(self):
        for padded, fixed, expected in ((False, False, 12), (True, False, 9), (True, True, 8)):
            groups = defaultdict(Counter)
            for name, sizes, weights in (('A', (8, 24, 16), (6, 2)), ('B', (24, 8, 16), (1, 3))):
                for time, weight in zip((10, 40), weights, strict=True):
                    groups[observation(sizes, 10 if fixed else time, padded)][name] += weight
            self.assertEqual(sum(max(g.values()) for g in groups.values()), expected)
            if padded and not fixed:
                posterior = {obs[1][0]: Fraction(g['A'], g.total()) for obs, g in groups.items()}
                self.assertEqual(posterior, {10: Fraction(6, 7), 40: Fraction(2, 5)})
