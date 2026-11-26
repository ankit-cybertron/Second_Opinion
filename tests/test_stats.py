"""
Tests for statistical math and distributions kernel.
"""

import math
import unittest
from second_opinion.stats.math_utils import (
    normal_cdf,
    normal_quantile,
    chi2_sf,
    wilson_score_interval,
    newcombe_interval,
    betainc,
)
from second_opinion.stats.srm import check_srm, check_contingency_independence
from second_opinion.stats.bayes import analyze_beta_binomial, prob_guardrail_exceeds_tolerance
from second_opinion.stats.freq import two_proportion_z_test, benjamini_hochberg
from second_opinion.stats.sequential import compute_msprt_likelihood_ratio, check_sequential_stopping


class TestStats(unittest.TestCase):
    def test_normal_distribution(self):
        self.assertTrue(math.isclose(normal_cdf(0.0), 0.5, abs_tol=1e-7))
        self.assertTrue(math.isclose(normal_cdf(1.95996), 0.975, abs_tol=1e-4))
        self.assertTrue(math.isclose(normal_quantile(0.975), 1.95996, abs_tol=1e-4))
        self.assertTrue(math.isclose(normal_quantile(0.5), 0.0, abs_tol=1e-7))

    def test_chi2_survival(self):
        p_val = chi2_sf(3.84146, 1)
        self.assertTrue(math.isclose(p_val, 0.05, abs_tol=1e-3))
        self.assertTrue(chi2_sf(500.0, 1) < 1e-10)

    def test_intervals(self):
        l, u = wilson_score_interval(50, 100, alpha=0.05)
        self.assertTrue(0.40 < l < 0.41)
        self.assertTrue(0.59 < u < 0.60)

        diff_l, diff_u = newcombe_interval(100, 1000, 150, 1000)
        self.assertTrue(diff_l > 0.02)
        self.assertTrue(diff_u < 0.08)

    def test_srm_check(self):
        res_pass = check_srm({"control": 5000, "treatment": 5000})
        self.assertEqual(res_pass.status, "PASS")
        self.assertTrue(res_pass.p_value > 0.05)

        res_block = check_srm({"control": 7000, "treatment": 3000})
        self.assertEqual(res_block.status, "BLOCKER")
        self.assertTrue(res_block.p_value < 0.001)

        res_skip = check_srm({"control": 30, "treatment": 30})
        self.assertEqual(res_skip.status, "SKIPPED")

    def test_contingency_independence(self):
        table = [[500, 500], [500, 500]]
        chi2, p_val, df = check_contingency_independence(table)
        self.assertTrue(math.isclose(chi2, 0.0, abs_tol=1e-5))
        self.assertTrue(math.isclose(p_val, 1.0, abs_tol=1e-5))

    def test_bayes_beta_binomial(self):
        res = analyze_beta_binomial(
            control_conversions=400,
            control_total=5000,
            variant_conversions=500,
            variant_total=5000,
        )
        self.assertTrue(res.chance_to_win > 0.99)
        self.assertTrue(res.relative_lift > 0.20)
        self.assertTrue(res.expected_loss < 0.001)

    def test_guardrail_exceedance(self):
        p_harm = prob_guardrail_exceeds_tolerance(60, 3000, 90, 3000, tolerance=0.10)
        self.assertTrue(p_harm > 0.90)

    def test_benjamini_hochberg(self):
        p_vals = [0.001, 0.02, 0.04, 0.20, 0.80]
        sig = benjamini_hochberg(p_vals, q=0.10)
        self.assertTrue(sig[0])
        self.assertFalse(sig[-1])


if __name__ == "__main__":
    unittest.main()
