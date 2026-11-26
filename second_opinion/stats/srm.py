"""
Sample Ratio Mismatch (SRM) and Trait Balance tests.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from second_opinion.stats.math_utils import chi2_sf


@dataclass
class SRMResult:
    statistic: float
    p_value: float
    degrees_of_freedom: int
    observed: Dict[str, int]
    expected: Dict[str, float]
    status: str  # "PASS", "WARNING", "BLOCKER", "SKIPPED"
    message: str
    details: Dict[str, Any] = field(default_factory=dict)


def check_srm(
    observed: Dict[str, int],
    expected_split: Optional[Dict[str, float]] = None,
    min_total_identities: int = 100,
) -> SRMResult:
    """
    Check for Sample Ratio Mismatch using Chi-Square Goodness-of-Fit.

    Fails when:
      p < 0.001: BLOCKER
      p < 0.01: WARNING
      total < 100: SKIPPED
    """
    variants = sorted(list(observed.keys()))
    k = len(variants)
    total_observed = sum(observed.values())

    if k < 2 or total_observed < min_total_identities:
        return SRMResult(
            statistic=0.0,
            p_value=1.0,
            degrees_of_freedom=max(0, k - 1),
            observed=observed,
            expected={},
            status="SKIPPED",
            message=f"Total identities ({total_observed}) below minimum threshold ({min_total_identities}) for SRM check.",
            details={"total_observed": total_observed, "min_required": min_total_identities},
        )

    # If no expected split is given, assume uniform split
    if not expected_split:
        expected_split = {v: 1.0 / k for v in variants}
    else:
        # Normalize weights
        split_sum = sum(expected_split.get(v, 0.0) for v in variants)
        if split_sum <= 0:
            expected_split = {v: 1.0 / k for v in variants}
        else:
            expected_split = {v: expected_split.get(v, 0.0) / split_sum for v in variants}

    chi2 = 0.0
    expected_counts: Dict[str, float] = {}
    for v in variants:
        exp_count = total_observed * expected_split[v]
        expected_counts[v] = exp_count
        if exp_count > 0:
            obs = observed[v]
            chi2 += ((obs - exp_count) ** 2) / exp_count

    df = k - 1
    p_val = chi2_sf(chi2, df)

    if p_val < 0.001:
        status = "BLOCKER"
        msg = f"Severe Sample Ratio Mismatch (chi2={chi2:.2f}, df={df}, p={p_val:.2e} < 0.001). Traffic assignment is broken."
    elif p_val < 0.01:
        status = "WARNING"
        msg = f"Potential Sample Ratio Mismatch (chi2={chi2:.2f}, df={df}, p={p_val:.4f} < 0.01)."
    else:
        status = "PASS"
        msg = f"Sample ratio matches expected split (chi2={chi2:.2f}, df={df}, p={p_val:.4f})."

    return SRMResult(
        statistic=chi2,
        p_value=p_val,
        degrees_of_freedom=df,
        observed=observed,
        expected=expected_counts,
        status=status,
        message=msg,
        details={
            "expected_split": expected_split,
            "total_observed": total_observed,
        },
    )


def check_contingency_independence(
    table: List[List[int]],
) -> Tuple[float, float, int]:
    """
    Chi-square test of independence for an R x C contingency table.
    Used for trait-mix balance across arms.
    Returns: (chi2_statistic, p_value, df)
    """
    r = len(table)
    if r == 0:
        return (0.0, 1.0, 0)
    c = len(table[0])
    if c == 0:
        return (0.0, 1.0, 0)

    row_sums = [sum(row) for row in table]
    col_sums = [sum(table[i][j] for i in range(r)) for j in range(c)]
    total = sum(row_sums)

    if total == 0:
        return (0.0, 1.0, (r - 1) * (c - 1))

    chi2 = 0.0
    for i in range(r):
        for j in range(c):
            expected = (row_sums[i] * col_sums[j]) / total
            if expected > 0:
                obs = table[i][j]
                chi2 += ((obs - expected) ** 2) / expected

    df = (r - 1) * (c - 1)
    if df <= 0:
        return (0.0, 1.0, 0)

    p_val = chi2_sf(chi2, df)
    return (chi2, p_val, df)
