"""
Check C6: Sequential Analysis and Safe Stopping (mSPRT).
Validates whether sufficient sample size has been collected under continuous monitoring (peeking).
"""

from __future__ import annotations
from typing import Dict, Any, Optional
from second_opinion.checks.base import CheckResult
from second_opinion.sources.base import ExperimentData
from second_opinion.stats.sequential import check_sequential_stopping
from second_opinion.stats.bayes import analyze_beta_binomial


def check_sequential_validity(
    data: ExperimentData,
    primary_metric: str,
    control_variant: Optional[str] = None,
    alpha: float = 0.05,
    expected_loss_cap: float = 0.001,
) -> CheckResult:
    variants = [v for v in data.variants if v in data.arms]
    ctrl_v = control_variant
    if not ctrl_v or ctrl_v not in data.arms:
        candidates = [v for v in variants if "control" in v.lower() or "base" in v.lower()]
        ctrl_v = candidates[0] if candidates else (variants[0] if variants else "")

    treatment_variants = [v for v in variants if v != ctrl_v]
    if not ctrl_v or not treatment_variants:
        return CheckResult(
            check_id="C6",
            name="Sequential Stopping",
            status="SKIPPED",
            severity="NONE",
            message="Need control and treatment variants for sequential analysis.",
            evidence={},
        )

    ctrl_arm = data.arms[ctrl_v]
    ctrl_n = ctrl_arm.identity_count
    ctrl_conv = ctrl_arm.conversions.get(primary_metric, 0)

    evidence: Dict[str, Any] = {}
    any_safe = False
    messages = []

    for trt_v in treatment_variants:
        trt_arm = data.arms[trt_v]
        trt_n = trt_arm.identity_count
        trt_conv = trt_arm.conversions.get(primary_metric, 0)

        bayes_res = analyze_beta_binomial(
            control_conversions=ctrl_conv,
            control_total=ctrl_n,
            variant_conversions=trt_conv,
            variant_total=trt_n,
        )

        seq_res = check_sequential_stopping(
            n_control=ctrl_n,
            x_control=ctrl_conv,
            n_variant=trt_n,
            x_variant=trt_conv,
            expected_loss=bayes_res.expected_loss,
            loss_threshold=expected_loss_cap,
            alpha=alpha,
        )

        evidence[trt_v] = {
            "is_safe_to_stop": seq_res.is_safe_to_stop,
            "always_valid_p_value": seq_res.always_valid_p_value,
            "likelihood_ratio": seq_res.likelihood_ratio,
            "expected_loss": seq_res.expected_loss,
            "loss_threshold": seq_res.loss_threshold,
        }

        if seq_res.is_safe_to_stop:
            any_safe = True
            messages.append(f"Variant '{trt_v}' is safe to stop (mSPRT p={seq_res.always_valid_p_value:.4f} <= {alpha}).")
        else:
            messages.append(f"Variant '{trt_v}' not safe to stop (mSPRT p={seq_res.always_valid_p_value:.4f} > {alpha}).")

    if any_safe:
        return CheckResult(
            check_id="C6",
            name="Sequential Stopping",
            status="PASS",
            severity="NONE",
            message="; ".join(messages),
            evidence=evidence,
        )

    return CheckResult(
        check_id="C6",
        name="Sequential Stopping",
        status="HOLD",
        severity="INFO",
        message="; ".join(messages),
        evidence=evidence,
    )
