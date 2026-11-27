"""
Cross-validation of pure-Python statistical implementations against SciPy references.
Asserts numerical precision and reports maximum absolute error across 50+ random trials each.
Guaranteed to test the pure-Python implementations by enforcing SO_PURE_PYTHON=1.
"""

import os
import random
import unittest

# Enforce pure-Python execution for all math utilities in this test suite
os.environ["SO_PURE_PYTHON"] = "1"

import numpy as np
import scipy.special as sp_special
import scipy.stats as sp_stats

from second_opinion.stats.freq import benjamini_hochberg, welch_t_test
from second_opinion.stats.math_utils import (
    betainc,
    chi2_sf,
    is_pure_python_forced,
    normal_cdf,
    normal_quantile,
)


class TestMathVsSciPy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["SO_PURE_PYTHON"] = "1"
        assert is_pure_python_forced(), "SO_PURE_PYTHON must be active for this test suite"

    def setUp(self):
        self.rng = random.Random(42)
        np.random.seed(42)

    def test_pure_python_flag_enforced(self):
        self.assertTrue(is_pure_python_forced())

    def test_normal_cdf_vs_scipy(self):
        max_err = 0.0
        test_vals = [self.rng.uniform(-4.5, 4.5) for _ in range(100)]
        for x in test_vals:
            py_val = normal_cdf(x)
            sp_val = float(sp_stats.norm.cdf(x))
            err = abs(py_val - sp_val)
            max_err = max(max_err, err)
            self.assertLess(err, 1e-12, f"normal_cdf({x}) error {err} exceeds tolerance")
        print(f"\n[Math vs SciPy (Pure-Python Forced)] normal_cdf max abs error: {max_err:.2e}")

    def test_normal_quantile_vs_scipy(self):
        max_err = 0.0
        test_probs = [self.rng.uniform(0.0001, 0.9999) for _ in range(100)]
        for p in test_probs:
            py_val = normal_quantile(p)
            sp_val = float(sp_stats.norm.ppf(p))
            err = abs(py_val - sp_val)
            max_err = max(max_err, err)
            self.assertLess(err, 1e-12, f"normal_quantile({p}) error {err} exceeds tolerance")
        print(f"[Math vs SciPy (Pure-Python Forced)] normal_quantile max abs error: {max_err:.2e}")

    def test_chi2_sf_vs_scipy(self):
        max_err = 0.0
        trials = []
        for df in [1, 2, 3, 4, 5, 8, 10, 20, 50]:
            for _ in range(15):
                x = self.rng.uniform(0.01, 40.0)
                trials.append((x, df))

        for x, df in trials:
            py_val = chi2_sf(x, df)
            sp_val = float(sp_stats.chi2.sf(x, df))
            err = abs(py_val - sp_val)
            max_err = max(max_err, err)
            self.assertLess(err, 1e-12, f"chi2_sf({x}, {df}) error {err} exceeds tolerance")
        print(f"[Math vs SciPy (Pure-Python Forced)] chi2_sf max abs error: {max_err:.2e}")

    def test_betainc_vs_scipy(self):
        max_err = 0.0
        for _ in range(100):
            a = self.rng.uniform(0.5, 50.0)
            b = self.rng.uniform(0.5, 50.0)
            x = self.rng.uniform(0.01, 0.99)

            py_val = betainc(a, b, x)
            sp_val = float(sp_special.betainc(a, b, x))
            err = abs(py_val - sp_val)
            max_err = max(max_err, err)
            self.assertLess(err, 1e-10, f"betainc({a}, {b}, {x}) error {err} exceeds tolerance")
        print(f"[Math vs SciPy (Pure-Python Forced)] betainc max abs error: {max_err:.2e}")

    def test_welch_t_test_vs_scipy(self):
        max_t_err = 0.0
        max_p_err = 0.0
        for _ in range(100):
            n1 = self.rng.randint(15, 250)
            n2 = self.rng.randint(15, 250)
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
            self.assertLess(t_err, 1e-12, f"Welch t-stat error {t_err} exceeds 1e-12")
            # Exact Student-t via incomplete beta tightened to 1e-9
            self.assertLess(p_err, 1e-9, f"Welch p-value error {p_err} exceeds 1e-9")
        print(f"[Math vs SciPy (Pure-Python Forced)] welch_t_test max t error: {max_t_err:.2e}, max p error: {max_p_err:.2e}")

    def test_benjamini_hochberg_vs_scipy(self):
        for _ in range(50):
            m = self.rng.randint(10, 50)
            p_vals = [self.rng.uniform(0.0001, 0.5) for _ in range(m)]
            q = 0.10

            py_sig = benjamini_hochberg(p_vals, q=q)
            # Compare with reference rank calculation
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
        print("[Math vs SciPy (Pure-Python Forced)] benjamini_hochberg: 50 random trial lists matched reference exactly (max error 0).")


if __name__ == "__main__":
    unittest.main()
