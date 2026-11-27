"""
Statistical math utilities and distributions implemented in pure Python,
with automatic fallback to / acceleration from scipy/numpy if available.
"""

from __future__ import annotations

import math
import os
import statistics

try:
    import numpy as np
    from scipy import stats as sp_stats
    HAS_SCIPY = True
except ImportError:
    np = None  # type: ignore
    sp_stats = None  # type: ignore
    HAS_SCIPY = False


def is_pure_python_forced() -> bool:
    """Returns True if SO_PURE_PYTHON environment variable is set."""
    return os.environ.get("SO_PURE_PYTHON", "").lower() in ("1", "true", "yes")


def normal_cdf(x: float) -> float:
    """Standard normal cumulative distribution function Phi(x)."""
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def normal_quantile(p: float) -> float:
    """
    Inverse standard normal CDF (probit function).
    Uses Python standard library NormalDist().inv_cdf (exact to machine precision).
    """
    if p <= 0.0 or p >= 1.0:
        if p == 0.0:
            return -float("inf")
        if p == 1.0:
            return float("inf")
        raise ValueError("p must be in (0, 1)")

    return statistics.NormalDist().inv_cdf(p)


def _gammainc_series(a: float, x: float) -> float:
    """Lower incomplete gamma series representation P(a, x) = gamma(a, x)/Gamma(a)."""
    if x <= 0.0:
        return 0.0
    gln = math.lgamma(a)
    ap = a
    sum_val = 1.0 / a
    delta = sum_val
    for _ in range(200):
        ap += 1.0
        delta *= x / ap
        sum_val += delta
        if abs(delta) < abs(sum_val) * 1e-15:
            break
    return sum_val * math.exp(-x + a * math.log(x) - gln)


def _gammainc_cf(a: float, x: float) -> float:
    """Upper incomplete gamma continued fraction Q(a, x) = Gamma(a, x)/Gamma(a). Returns 1 - Q."""
    gln = math.lgamma(a)
    b = x + 1.0 - a
    c = 1.0 / 1e-30
    d = 1.0 / b
    h = d
    for i in range(1, 200):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < 1e-30:
            d = 1e-30
        c = b + an / c
        if abs(c) < 1e-30:
            c = 1e-30
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-15:
            break
    q = math.exp(-x + a * math.log(x) - gln) * h
    return 1.0 - q


def gammainc(a: float, x: float) -> float:
    """Regularized lower incomplete gamma function P(a, x)."""
    if x < 0.0 or a <= 0.0:
        return 0.0
    if x == 0.0:
        return 0.0
    if x < a + 1.0:
        return min(1.0, max(0.0, _gammainc_series(a, x)))
    return min(1.0, max(0.0, _gammainc_cf(a, x)))


def chi2_sf(x: float, df: int) -> float:
    """Survival function (p-value, 1 - CDF) for Chi-Square distribution with df degrees of freedom."""
    if x <= 0.0:
        return 1.0
    if HAS_SCIPY and not is_pure_python_forced():
        return float(sp_stats.chi2.sf(x, df))

    # Exact survival recurrence for integer degrees of freedom
    if isinstance(df, int) or df.is_integer():
        d_int = int(df)
        y = x / 2.0
        if d_int % 2:
            a = 0.5
            survival = math.erfc(math.sqrt(y))
        else:
            a = 1.0
            survival = math.exp(-y)
        while a + 1.0 <= d_int / 2.0:
            survival += math.exp(a * math.log(y) - y - math.lgamma(a + 1.0))
            a += 1.0
        return max(0.0, min(1.0, survival))

    cdf = gammainc(df / 2.0, x / 2.0)
    return max(0.0, min(1.0, 1.0 - cdf))


def _betainc_cf(a: float, b: float, x: float) -> float:
    """Continued fraction approximation of incomplete beta function."""
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < 1e-30:
        d = 1e-30
    d = 1.0 / d
    h = d
    for m in range(1, 200):
        m2 = 2 * m
        # Even step
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < 1e-30:
            d = 1e-30
        c = 1.0 + aa / c
        if abs(c) < 1e-30:
            c = 1e-30
        d = 1.0 / d
        h *= d * c

        # Odd step
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < 1e-30:
            d = 1e-30
        c = 1.0 + aa / c
        if abs(c) < 1e-30:
            c = 1e-30
        d = 1.0 / d
        del_val = d * c
        h *= del_val
        if abs(del_val - 1.0) < 1e-15:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    if HAS_SCIPY and not is_pure_python_forced():
        return float(sp_stats.beta.cdf(x, a, b))

    ln_beta = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    # Use symmetry relation for faster/stable continued fraction convergence
    if x < (a + 1.0) / (a + b + 2.0):
        front = math.exp(a * math.log(x) + b * math.log(1.0 - x) - ln_beta) / a
        return min(1.0, max(0.0, front * _betainc_cf(a, b, x)))
    else:
        front = math.exp(b * math.log(1.0 - x) + a * math.log(x) - ln_beta) / b
        return min(1.0, max(0.0, 1.0 - front * _betainc_cf(b, a, 1.0 - x)))


def student_t_two_tailed_p(t: float, df: float) -> float:
    """
    Two-tailed p-value P(|T| >= |t|) for Student's t distribution with df degrees of freedom.
    Computed exactly via the regularized incomplete beta function I_{df/(df+t^2)}(df/2, 1/2).
    """
    if df <= 0.0:
        raise ValueError("df must be positive")
    if t == 0.0:
        return 1.0
    x = df / (df + t * t)
    return min(1.0, max(0.0, betainc(df / 2.0, 0.5, x)))


def student_t_sf(t: float, df: float) -> float:
    """
    Survival function (one-tailed upper probability P(T >= t)) for Student's t distribution.
    """
    two_tail = student_t_two_tailed_p(t, df)
    return 0.5 * two_tail if t >= 0 else 1.0 - 0.5 * two_tail


def wilson_score_interval(successes: int, total: int, alpha: float = 0.05) -> tuple[float, float]:
    """Wilson score confidence interval for a single proportion."""
    if total == 0:
        return (0.0, 0.0)
    p_hat = successes / total
    z = normal_quantile(1.0 - alpha / 2.0)
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p_hat + z2 / (2.0 * total)) / denom
    margin = (z * math.sqrt((p_hat * (1.0 - p_hat) + z2 / (4.0 * total)) / total)) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def newcombe_interval(
    x1: int, n1: int, x2: int, n2: int, alpha: float = 0.05
) -> tuple[float, float]:
    """
    Newcombe hybrid score confidence interval for the difference of two independent proportions (p2 - p1).
    Far superior to simple Wald intervals, especially for moderate or extreme proportions.
    """
    if n1 == 0 or n2 == 0:
        return (0.0, 0.0)
    p1 = x1 / n1
    p2 = x2 / n2
    d = p2 - p1
    l1, u1 = wilson_score_interval(x1, n1, alpha=alpha)
    l2, u2 = wilson_score_interval(x2, n2, alpha=alpha)

    lower = d - math.sqrt((p2 - l2) ** 2 + (u1 - p1) ** 2)
    upper = d + math.sqrt((u2 - p2) ** 2 + (p1 - l1) ** 2)
    return (lower, upper)
