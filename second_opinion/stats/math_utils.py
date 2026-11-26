"""
Statistical math utilities and distributions implemented in pure Python,
with automatic fallback to / acceleration from scipy/numpy if available.
"""

from __future__ import annotations
import math
import random
from typing import Tuple, List

try:
    import numpy as np
    from scipy import stats as sp_stats
    HAS_SCIPY = True
except ImportError:
    np = None  # type: ignore
    sp_stats = None  # type: ignore
    HAS_SCIPY = False


def normal_cdf(x: float) -> float:
    """Standard normal cumulative distribution function Phi(x)."""
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def normal_quantile(p: float) -> float:
    """
    Inverse standard normal CDF (probit function).
    Wichura's AS 241 rational approximation (accurate to machine precision).
    """
    if p <= 0.0 or p >= 1.0:
        if p == 0.0:
            return -float("inf")
        if p == 1.0:
            return float("inf")
        raise ValueError("p must be in (0, 1)")

    q = p - 0.5
    if abs(q) <= 0.425:
        r = 0.180625 - q * q
        return (
            q
            * (
                (
                    (
                        (
                            (
                                (
                                    (2.5090809287301226727e3 * r + 3.3430575583588128105e4)
                                    * r
                                    + 6.7265770927008700853e4
                                )
                                * r
                                + 4.5921953931549871457e4
                            )
                            * r
                            + 1.3731693765509461125e4
                        )
                        * r
                        + 1.6213895745666901887e3
                    )
                    * r
                    + 5.0685233159938838e1
                )
                * r
                + 1.0
            )
            / (
                (
                    (
                        (
                            (
                                (
                                    (
                                        (5.2264952788528545610e3 * r + 2.8729085735721942674e4)
                                        * r
                                        + 3.9307895800092710610e4
                                    )
                                    * r
                                    + 2.1213794301586595867e4
                                )
                                * r
                                + 5.3941960214247511077e3
                            )
                            * r
                            + 6.8718700749205790830e2
                        )
                        * r
                        + 4.2313330701600911252e1
                    )
                    * r
                    + 1.0
                )
            )
        )

    r = p if q < 0 else 1.0 - p
    r = math.sqrt(-math.log(r))
    if r <= 5.0:
        r = r - 1.6
        val = (
            (
                (
                    (
                        (
                            (
                                (
                                    (7.74545014278341407640e-4 * r + 2.2723844989269775814e-2)
                                    * r
                                    + 2.41780725177450611770e-1
                                )
                                * r
                                + 1.27045825245236838258e0
                            )
                            * r
                            + 3.64784832476320460504e0
                        )
                        * r
                        + 5.76949722146069140550e0
                    )
                    * r
                    + 4.63033784615654529590e0
                )
                * r
                + 1.42343711074968357734e0
            )
            / (
                (
                    (
                        (
                            (
                                (
                                    (
                                        (
                                            1.05075007164441684324e-9 * r
                                            + 5.47593808499534494600e-4
                                        )
                                        * r
                                        + 1.51986665636164571966e-2
                                    )
                                    * r
                                    + 1.48103976427480292923e-1
                                )
                                * r
                                + 6.89949434429742831810e-1
                            )
                            * r
                            + 1.67638483018380384940e0
                        )
                        * r
                        + 2.05319162663775882187e0
                    )
                    * r
                    + 1.0
                )
            )
        )
    else:
        r = r - 5.0
        val = (
            (
                (
                    (
                        (
                            (
                                (
                                    (2.01033439929228813265e-7 * r + 2.71155556874348757815e-5)
                                    * r
                                    + 1.24266120338027786395e-3
                                )
                                * r
                                + 2.65321895265761230229e-2
                            )
                            * r
                            + 2.96560571828504891230e-1
                        )
                        * r
                        + 1.78482653991729133580e0
                    )
                    * r
                    + 5.46378491116411436990e0
                )
                * r
                + 6.65790464350110377720e0
            )
            / (
                (
                    (
                        (
                            (
                                (
                                    (
                                        (
                                            2.04426310338993978564e-15 * r
                                            + 1.42151175831644588870e-7
                                        )
                                        * r
                                        + 1.84631838364100528437e-5
                                    )
                                    * r
                                    + 7.86869131145613259100e-4
                                )
                                * r
                                + 1.48753612908506148525e-2
                            )
                            * r
                            + 1.36929880922735805310e-1
                        )
                        * r
                        + 5.99832206555887937690e-1
                    )
                    * r
                    + 1.0
                )
            )
        )
    return -val if q < 0 else val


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
    if HAS_SCIPY:
        return float(sp_stats.chi2.sf(x, df))
    # Chi2 CDF with k degrees of freedom is P(k/2, x/2)
    # Survival function is 1 - CDF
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
    if HAS_SCIPY:
        return float(sp_stats.beta.cdf(x, a, b))

    ln_beta = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    front = math.exp(a * math.log(x) + b * math.log(1.0 - x) - ln_beta) / a

    # Use symmetry relation for faster/stable convergence
    if x < (a + 1.0) / (a + b + 2.0):
        return min(1.0, max(0.0, front * _betainc_cf(a, b, x)))
    else:
        return min(1.0, max(0.0, 1.0 - (math.exp(b * math.log(1.0 - x) + a * math.log(x) - ln_beta) / b) * _betainc_cf(b, a, 1.0 - x)))


def wilson_score_interval(successes: int, total: int, alpha: float = 0.05) -> Tuple[float, float]:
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
) -> Tuple[float, float]:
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
