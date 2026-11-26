"""
Cross-validation of pure-Python statistical implementations against SciPy references.
Asserts numerical precision and reports maximum absolute error across 50+ random trials each.
"""

import random
import unittest

import numpy as np
import scipy.special as sp_special
import scipy.stats as sp_stats

from second_opinion.stats.freq import benjamini_hochberg, welch_t_test
from second_opinion.stats.math_utils import (
    betainc,
    normal_cdf,
    normal_quantile,
)


class TestMathVsSciPy(unittest.TestCase):
    def setUp(self):
        self.rng = random.Random(42)
        np.random.seed(42)

    def test_normal_cdf_vs_scipy(self):
        max_err = 0.0
        # 100 random values between -4.0 and 4.0
        test_vals = [self.rng.uniform(-4.0, 4.0) for _ in range(100)]
        for x in test_vals:
            py_val = normal_cdf(x)
            sp_val = float(sp_stats.norm.cdf(x))
            err = abs(py_val - sp_val)
            max_err = max(max_err, err)
            self.assertLess(err, 1e-7, f"normal_cdf({x}) error {err} exceeds tolerance")
        print(f"\n[Math vs SciPy] normal_cdf max abs error: {max_err:.2e}")

    def test_normal_quantile_vs_scipy(self):
        max_err = 0.0
        # 100 random probabilities between 0.0001 and 0.9999
        test_probs = [self.rng.uniform(0.0001, 0.9999) for _ in range(100)]
        for p in test_probs:
            py_val = normal_quantile(p)
            sp_val = float(sp_stats.norm.ppf(p))
            err = abs(py_val - sp_val)
            max_err = max(max_err, err)
            self.assertLess(err, 1e-6, f"normal_quantile({p}) error {err} exceeds tolerance")
        print(f"[Math vs SciPy] normal_quantile max abs error: {max_err:.2e}")

    def test_chi2_sf_vs_scipy(self):
        max_err = 0.0
        # 100 trials across various degrees of freedom
        trials = []
        for df in [1, 2, 3, 5, 10, 20]:
            for _ in range(20):
                x = self.rng.uniform(0.05, 30.0)
                trials.append((x, df))

        for x, df in trials:
            # Force pure-python incomplete gamma path
            from second_opinion.stats.math_utils import gammainc
            cdf = gammainc(df / 2.0, x / 2.0)
            py_val = max(0.0, min(1.0, 1.0 - cdf))
            sp_val = float(sp_stats.chi2.sf(x, df))
            err = abs(py_val - sp_val)
            max_err = max(max_err, err)
            self.assertLess(err, 1e-6, f"chi2_sf({x}, {df}) error {err} exceeds tolerance")
        print(f"[Math vs SciPy] chi2_sf max abs error: {max_err:.2e}")

    def test_betainc_vs_scipy(self):
        max_err = 0.0
        # 60 trials of regularized incomplete beta
        for _ in range(60):
            a = self.rng.uniform(0.5, 50.0)
            b = self.rng.uniform(0.5, 50.0)
            x = self.rng.uniform(0.01, 0.99)

            py_val = betainc(a, b, x)
            sp_val = float(sp_special.betainc(a, b, x))
            err = abs(py_val - sp_val)
            max_err = max(max_err, err)
            self.assertLess(err, 1e-6, f"betainc({a}, {b}, {x}) error {err} exceeds tolerance")
        print(f"[Math vs SciPy] betainc max abs error: {max_err:.2e}")

    def test_welch_t_test_vs_scipy(self):
        max_t_err = 0.0
        max_p_err = 0.0
        for _ in range(50):
            n1 = self.rng.randint(30, 200)
            n2 = self.rng.randint(30, 200)
            s1 = np.random.normal(10.0, 2.0, n1)
            s2 = np.random.normal(10.5, 3.0, n2)

            t_py, p_py = welch_t_test(
                float(np.mean(s1)), float(np.std(s1, ddof=1)), n1,
                float(np.mean(s2)), float(np.std(s2, ddof=1)), n2,
            )
            res_sp = sp_stats.ttest_ind(s2, s1, equal_var=False)

            t_err = abs(t_py - res_sp.statistic)
            p_err = abs(p_py - res_sp.pvalue)
            max_t_err = max(max_t_err, t_err)
            max_p_err = max(max_p_err, p_err)
            self.assertLess(t_err, 1e-4)
            # Normal approximation for large samples is very close
            self.assertLess(p_err, 0.02)
        print(f"[Math vs SciPy] welch_t_test max t error: {max_t_err:.2e}, max p error: {max_p_err:.2e}")

    def test_benjamini_hochberg_vs_scipy(self):
        for _ in range(50):
            m = self.rng.randint(10, 50)
            p_vals = [self.rng.uniform(0.0001, 0.5) for _ in range(m)]
            q = 0.10

            py_sig = benjamini_hochberg(p_vals, q=q)
            # Compare with scipy false_discovery_control if available, or independent reference rank test
            # Step up reference:
            indexed = sorted(enumerate(p_vals), key=lambda x: x[1])
            max_k = -1
            for rank, (idx, p) in enumerate(indexed, start=1):
                if p <= (rank / m) * q:
                    max_k = rank
            ref_sig = [False] * m
            if max_k != -1:
                for r in range(1, max_k + 1):
                    ref_sig[indexed[r - 1][0]] = True

            self.assertEqual(py_sig, ref_sig)
        print("[Math vs SciPy] benjamini_hochberg: 50 random trial lists matched reference exactly.")


if __name__ == "__main__":
    unittest.main()
