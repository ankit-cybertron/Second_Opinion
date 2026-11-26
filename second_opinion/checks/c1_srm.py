"""
Check C1: Sample Ratio Mismatch (SRM).
Validates that traffic was split according to configured weights.
"""

from __future__ import annotations
from typing import Dict, Optional, Any
from second_opinion.checks.base import CheckResult
from second_opinion.sources.base import ExperimentData
from second_opinion.stats.srm import check_srm


def check_sample_ratio(
    data: ExperimentData,
    expected_split: Optional[Dict[str, float]] = None,
) -> CheckResult:
    observed_counts = {v: data.arms[v].identity_count for v in data.variants if v in data.arms}

    srm_res = check_srm(observed_counts, expected_split=expected_split)

    if srm_res.status == "BLOCKER":
        severity = "CRITICAL"
    elif srm_res.status == "WARNING":
        severity = "WARNING"
    else:
        severity = "NONE"

    evidence = {
        "observed_counts": observed_counts,
        "expected_counts": srm_res.expected,
        "chi2_statistic": srm_res.statistic,
        "degrees_of_freedom": srm_res.degrees_of_freedom,
        "p_value": srm_res.p_value,
    }

    return CheckResult(
        check_id="C1",
        name="Sample Ratio Mismatch",
        status=srm_res.status,
        severity=severity,
        message=srm_res.message,
        evidence=evidence,
    )
