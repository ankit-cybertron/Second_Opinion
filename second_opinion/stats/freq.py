"""
Frequentist statistical tests:
- Two-proportion z-test
- Newcombe confidence interval for proportion differences
- Welch's t-test for continuous metrics
- Benjamini-Hochberg procedure for False Discovery Rate (FDR) control
"""

from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Tuple, List, Optional
from second_opinion.stats.math_utils import normal_cdf, normal_quantile, newcombe_interval


@dataclass
class TwoProportionResult:
    z_statistic: float
    p_value: float
    absolute_difference: float
    confidence_interval: Tuple[float, float]
    control_rate: float
    variant_rate: float


def two_proportion_z_test(
    control_conversions: int,
    control_total: int,
    variant_conversions: int,
    variant_total: int,
    alpha: float = 0.05,
) -> TwoProportionResult:
    """
    Two-proportion pooled z-test with Newcombe confidence interval.
    Testing H0: p_variant == p_control vs H1: p_variant != p_control.
    """
    if control_total == 0 or variant_total == 0:
        return TwoProportionResult(
            z_statistic=0.0,
            p_value=1.0,
            absolute_difference=0.0,
            confidence_interval=(0.0, 0.0),
            control_rate=0.0,
            variant_rate=0.0,
        )

    p1 = control_conversions / control_total
    p2 = variant_conversions / variant_total
    diff = p2 - p1

    # Pooled proportion under H0
    pooled_p = (control_conversions + variant_conversions) / (control_total + variant_total)
    se_pooled = math.sqrt(pooled_p * (1.0 - pooled_p) * (1.0 / control_total + 1.0 / variant_total))

    if se_pooled == 0:
        z_stat = 0.0
        p_val = 1.0
    else:
        z_stat = diff / se_pooled
        # Two-sided p-value
        p_val = 2.0 * (1.0 - normal_cdf(abs(z_stat)))

    ci = newcombe_interval(
        control_conversions,
        control_total,
        variant_conversions,
        variant_total,
        alpha=alpha,
    )

    return TwoProportionResult(
        z_statistic=z_stat,
        p_value=p_val,
        absolute_difference=diff,
        confidence_interval=ci,
        control_rate=p1,
        variant_rate=p2,
    )


def benjamini_hochberg(p_values: List[float], q: float = 0.10) -> List[bool]:
    """
    Benjamini-Hochberg procedure for controlling False Discovery Rate (FDR).
    Returns a list of booleans indicating significance for each input p-value.
    """
    m = len(p_values)
    if m == 0:
        return []

    # Sort indices by p-value
    indexed_p = sorted(enumerate(p_values), key=lambda x: x[1])

    max_k = -1
    for rank, (idx, p_val) in enumerate(indexed_p, start=1):
        threshold = (rank / m) * q
        if p_val <= threshold:
            max_k = rank

    significant = [False] * m
    if max_k != -1:
        for rank in range(1, max_k + 1):
            orig_idx = indexed_p[rank - 1][0]
            significant[orig_idx] = True

    return significant


def welch_t_test(
    mean1: float,
    std1: float,
    n1: int,
    mean2: float,
    std2: float,
    n2: int,
) -> Tuple[float, float]:
    """
    Welch's t-test for unequal variances.
    Returns: (t_statistic, p_value_approx)
    """
    if n1 <= 1 or n2 <= 1:
        return (0.0, 1.0)

    v1 = (std1 ** 2) / n1
    v2 = (std2 ** 2) / n2
    se = math.sqrt(v1 + v2)
    if se == 0:
        return (0.0, 1.0)

    t_stat = (mean2 - mean1) / se
    # Degrees of freedom via Welch-Satterthwaite equation
    num = (v1 + v2) ** 2
    denom = (v1 ** 2) / (n1 - 1) + (v2 ** 2) / (n2 - 1)
    df = num / denom if denom > 0 else 1.0

    # Normal approximation for large df or standard normal p-value
    p_val = 2.0 * (1.0 - normal_cdf(abs(t_stat)))
    return (t_stat, p_val)
