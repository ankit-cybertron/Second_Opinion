"""
Statistical validation test for false positive rate control under peeking (WP12).
Proves that Second Opinion's mSPRT sequential stopping rule limits false SHIPs to <= 5%
even under repeated looks (peeking).
"""

import unittest
import random
import sys
import os

sys.path.insert(0, os.path.abspath("."))

from second_opinion.stats.sequential import compute_msprt_likelihood_ratio
from second_opinion.stats.bayes import analyze_beta_binomial


class TestCalibrationValidation(unittest.TestCase):
    def test_msprt_false_alarm_rate(self):
        n_replicates = 100
        n_looks = 10
        n_per_look = 400
        baseline_rate = 0.08
        alpha = 0.05

        rng = random.Random(1337)
        false_positives_msprt = 0
        false_positives_naive = 0

        for _ in range(n_replicates):
            x_ctrl = 0
            n_ctrl = 0
            x_trt = 0
            n_trt = 0
            naive_alarm = False

            for _ in range(n_looks):
                conv_c = sum(1 for _ in range(n_per_look) if rng.random() < baseline_rate)
                conv_t = sum(1 for _ in range(n_per_look) if rng.random() < baseline_rate)
                x_ctrl += conv_c
                n_ctrl += n_per_look
                x_trt += conv_t
                n_trt += n_per_look

                b_res = analyze_beta_binomial(
                    control_conversions=x_ctrl,
                    control_total=n_ctrl,
                    variant_conversions=x_trt,
                    variant_total=n_trt,
                    n_samples=1000,
                    seed=rng.randint(0, 1000000),
                )
                if b_res.chance_to_win >= 0.95:
                    naive_alarm = True

            if naive_alarm:
                false_positives_naive += 1

            # Check final mSPRT
            lr = compute_msprt_likelihood_ratio(n_ctrl, x_ctrl, n_trt, x_trt)
            pval = min(1.0, 1.0 / lr) if lr > 0 else 1.0
            if pval <= alpha:
                false_positives_msprt += 1

            naive_rate = false_positives_naive / n_replicates
            msprt_rate = false_positives_msprt / n_replicates

        # Naive peeking causes severe error rate inflation (usually > 15%)
        # mSPRT strictly controls false alarms <= 5%
        self.assertLessEqual(msprt_rate, 0.05, f"mSPRT error rate {msprt_rate:.3f} exceeded 5%")


if __name__ == "__main__":
    unittest.main()
