import unittest
from unittest.mock import call, patch

from experiments.entropy.conditioning import Conditioner
from experiments.entropy.health import Limits
from reference.entropy.extractor import extract


WINDOW = b'\x55' * 128
SEED = '01' * 639 + '0'


class ConditioningTests(unittest.TestCase):
    def assert_closed(self, model):
        for operation in (model.finish, model.interrupt, lambda: model.feed(WINDOW)):
            with self.assertRaises(RuntimeError):
                operation()
        for row in model.ledger:
            self.assertEqual(row.conditioned_bytes,
                             row.staged_bytes + row.quarantined_bytes + row.released_bytes)

    def test_fragmented_input_startup_excluded_and_exact_extraction(self):
        limits = Limits(repetition=5, window=16, proportion=13, startup_windows=2)
        model = Conditioner(limits, output_bytes=1)
        seeds = ('10' * 11 + '0', '01' * 11 + '1')
        model.begin('complete', seeds)
        with patch('experiments.entropy.conditioning.extract', wraps=extract) as operation:
            for part in (b'\x55', b'\x55' * 3, b'\x33'):
                self.assertEqual(model.feed(part).conditioned_bytes, 0)
            self.assertEqual(model.feed(b'\x66\xaa').staged_bytes, 1)
            row = model.feed(b'\x55')
            self.assertEqual((row.staged_bytes, row.released_bytes), (2, 0))
            self.assertEqual(operation.call_args_list, [
                call('0011001101100110', seeds[0], m=8), call('1010101001010101', seeds[1], m=8)])
        final = model.finish()
        self.assertEqual((final.raw_bytes, final.startup_bytes, final.tested_bits), (8, 4, 64))
        self.assertEqual((final.released_bytes, final.quarantined_raw_bytes), (2, 0))
        self.assert_closed(model)
        with self.assertRaises(ValueError):
            model.begin('complete', seeds, cleared=True)
        model.begin('second', seeds)
        self.assertEqual(model.feed(b'\x55' * 4).conditioned_bytes, 0)

    def test_whole_batch_repetition_and_proportion_quarantine(self):
        for suffix, reason, bits in [(b'\xff' * 8, 'repetition', 21),
                                     (b'\xee' * 128, 'proportion', 785)]:
            model = Conditioner(output_bytes=32)
            model.begin('fault', (SEED,) * 3)
            staged = model.feed(WINDOW * 2 + b'\xaa' * 128)
            self.assertEqual((staged.staged_bytes, staged.released_bytes), (64, 0))
            failure = model.feed(suffix)
            raw = 384 + (bits + 7) // 8
            self.assertEqual((failure.reason, failure.tested_bits), (reason, 3072 + bits))
            self.assertEqual((failure.raw_bytes, failure.quarantined_raw_bytes), (raw, raw))
            self.assertEqual((failure.staged_bytes, failure.quarantined_bytes, failure.released_bytes),
                             (0, 64, 0))
            self.assert_closed(model)
            with self.assertRaises(RuntimeError):
                model.begin('new', (SEED,))
            with self.assertRaises(ValueError):
                model.begin('fault', (SEED,), cleared=True)

    def test_interrupted_restart_requires_clearance_identity_and_new_startup(self):
        model = Conditioner(output_bytes=32)
        model.begin('first', (SEED,) * 2)
        model.feed(WINDOW * 2 + WINDOW[:7])
        with self.assertRaises(RuntimeError):
            model.begin('replacement', (SEED,), cleared=True)
        failure = model.interrupt()
        self.assertEqual((failure.reason, failure.raw_bytes, failure.tested_bits,
                          failure.quarantined_bytes, failure.released_bytes),
                         ('interrupted', 263, 2104, 32, 0))
        self.assert_closed(model)
        with self.assertRaises(ValueError):
            model.begin('first', (SEED,), cleared=True)
        with self.assertRaises(RuntimeError):
            model.begin('replacement', (SEED,))
        model.begin('replacement', (SEED,), cleared=True)
        self.assertEqual(model.feed(WINDOW).staged_bytes, 0)
        model.feed(WINDOW)
        final = model.finish()
        self.assertEqual((final.raw_bytes, final.released_bytes), (256, 32))
        self.assertEqual(model.ledger, (failure, final))
        self.assert_closed(model)
        with self.assertRaises(ValueError):
            model.begin('first', (SEED,), cleared=True)

    def test_startup_alarm_and_cross_window_repetition(self):
        model = Conditioner(output_bytes=32)
        model.begin('stuck', (SEED,))
        stuck = model.feed(bytes(16))
        self.assertEqual((stuck.startup_bytes, stuck.tested_bits, stuck.quarantined_raw_bytes,
                          stuck.conditioned_bytes), (3, 21, 3, 0))
        model.begin('boundary', (SEED,), cleared=True)
        failed = model.feed(WINDOW + b'\xff' * 20)
        self.assertEqual((failed.reason, failed.tested_bits, failed.released_bytes),
                         ('repetition', 1024 + 20, 0))
        self.assert_closed(model)

    def test_no_partial_or_excess_commit_and_bad_seed(self):
        for seeds, data, reason in [((SEED, SEED), WINDOW * 2, 'incomplete batch'),
                                    ((SEED,), WINDOW * 2 + b'x', 'excess input'),
                                    ((SEED, 'invalid'), WINDOW * 3, 'invalid extraction input')]:
            model = Conditioner(output_bytes=32)
            model.begin('batch', seeds)
            row = model.feed(data)
            if row.state == 'active':
                row = model.finish()
            self.assertEqual((row.reason, row.quarantined_bytes, row.released_bytes), (reason, 32, 0))
            self.assert_closed(model)

    def test_bounds_and_zero_output(self):
        for output in (-1, True, 129):
            with self.assertRaises(ValueError):
                Conditioner(output_bytes=output)
        with self.assertRaises(ValueError):
            Conditioner(Limits(window=1023), output_bytes=1)
        model = Conditioner(output_bytes=0)
        with self.assertRaises(ValueError):
            model.begin('empty', ())
        model.begin('zero', ('',))
        model.feed(WINDOW * 2)
        self.assertEqual(model.finish().released_bytes, 0)
        self.assert_closed(model)
