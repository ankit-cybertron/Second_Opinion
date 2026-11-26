"""
Check C2: Primary Effect Evaluation.
Combines Bayesian Beta-Binomial and Frequentist z-test cross-validation.
"""

from __future__ import annotations
from typing import Dict, Any, Optional
from second_opinion.checks.base import CheckResult
from second_opinion.sources.base import ExperimentData
from second_opinion.stats.bayes import analyze_beta_binomial
from second_opinion.stats.freq import two_proportion_z_test


def check_primary_effect(
    data: ExperimentData,
    primary_metric: str,
    control_variant: Optional[str] = None,
    expected_loss_cap: float = 0.001,
) -> CheckResult:
    variants = [v for v in data.variants if v in data.arms]
    if len(variants) < 2:
        return CheckResult(
            check_id="C2",
            name="Primary Effect",
            status="SKIPPED",
            severity="NONE",
            message="Not enough variants to analyze primary effect.",
            evidence={},
        )

    # Determine control variant
    ctrl_v = control_variant
    if not ctrl_v or ctrl_v not in data.arms:
        # Default: variant containing 'control', 'baseline', or first alphabetically
        candidates = [v for v in variants if "control" in v.lower() or "base" in v.lower()]
        ctrl_v = candidates[0] if candidates else variants[0]

    treatment_variants = [v for v in variants if v != ctrl_v]
    if not treatment_variants:
        return CheckResult(
            check_id="C2",
            name="Primary Effect",
            status="SKIPPED",
            severity="NONE",
            message="No treatment variant found distinct from control.",
            evidence={"control": ctrl_v},
        )

    ctrl_arm = data.arms[ctrl_v]
    ctrl_n = ctrl_arm.identity_count
    ctrl_conv = ctrl_arm.conversions.get(primary_metric, 0)

    # For multi-armed tests, analyze each treatment vs control
    evidence_variants = {}
    any_veto = False
    any_win = False
    disagreements = []
    messages = []

    for trt_v in treatment_variants:
        trt_arm = data.arms[trt_v]
        trt_n = trt_arm.identity_count
        trt_conv = trt_arm.conversions.get(primary_metric, 0)

        # Bayesian analysis
        bayes_res = analyze_beta_binomial(
            control_conversions=ctrl_conv,
            control_total=ctrl_n,
            variant_conversions=trt_conv,
            variant_total=trt_n,
            variant_name=trt_v,
            control_name=ctrl_v,
        )

        # Frequentist analysis
        freq_res = two_proportion_z_test(
            control_conversions=ctrl_conv,
            control_total=ctrl_n,
            variant_conversions=trt_conv,
            variant_total=trt_n,
        )

        evidence_variants[trt_v] = {
            "control_variant": ctrl_v,
            "control_n": ctrl_n,
            "control_conversions": ctrl_conv,
            "control_rate": bayes_res.control_rate,
            "treatment_n": trt_n,
            "treatment_conversions": trt_conv,
            "treatment_rate": bayes_res.variant_rate,
            "relative_lift": bayes_res.relative_lift,
            "absolute_lift": bayes_res.absolute_lift,
            "chance_to_win": bayes_res.chance_to_win,
            "expected_loss": bayes_res.expected_loss,
            "credible_interval_95": bayes_res.credible_interval_95,
            "frequentist_p_value": freq_res.p_value,
            "frequentist_z_stat": freq_res.z_statistic,
            "frequentist_ci_diff": freq_res.confidence_interval,
        }

        # Check conditions
        # 1. Credibly worse -> VETO
        if bayes_res.chance_to_win <= 0.05 or (freq_res.p_value < 0.05 and bayes_res.absolute_lift < 0):
            any_veto = True
            messages.append(
                f"Variant '{trt_v}' is credibly worse than control (chance to win {bayes_res.chance_to_win*100:.1f}%, lift {bayes_res.relative_lift*100:.1f}%)."
            )
            continue

        # 2. Check for win: chance to win >= 95% AND p < 0.05
        bayes_win = bayes_res.chance_to_win >= 0.95
        freq_win = freq_res.p_value < 0.05 and bayes_res.absolute_lift > 0

        if bayes_win and freq_win:
            any_win = True
            messages.append(
                f"Variant '{trt_v}' demonstrates solid win: chance to win {bayes_res.chance_to_win*100:.1f}%, frequentist p={freq_res.p_value:.4f}, lift +{bayes_res.relative_lift*100:.1f}%."
            )
        elif bayes_win != freq_win:
            disagreements.append(trt_v)
            messages.append(
                f"Variant '{trt_v}' has estimator disagreement: Bayesian chance to win {bayes_res.chance_to_win*100:.1f}%, but frequentist p={freq_res.p_value:.4f}."
            )
        else:
            messages.append(
                f"Variant '{trt_v}' is inconclusive: chance to win {bayes_res.chance_to_win*100:.1f}%, p={freq_res.p_value:.4f}."
            )

    if any_veto:
        return CheckResult(
            check_id="C2",
            name="Primary Effect",
            status="VETO",
            severity="CRITICAL",
            message="; ".join(messages),
            evidence=evidence_variants,
        )

    if disagreements:
        return CheckResult(
            check_id="C2",
            name="Primary Effect",
            status="WARNING",
            severity="WARNING",
            message="; ".join(messages),
            evidence=evidence_variants,
        )

    if any_win:
        return CheckResult(
            check_id="C2",
            name="Primary Effect",
            status="PASS",
            severity="NONE",
            message="; ".join(messages),
            evidence=evidence_variants,
        )

    return CheckResult(
        check_id="C2",
        name="Primary Effect",
        status="PASS",
        severity="NONE",
        message="; ".join(messages),
        evidence=evidence_variants,
    )
