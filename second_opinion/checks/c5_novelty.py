"""
Check C5: Novelty and Primacy Effect Decay.
Compares conversion lift in the first 24h vs days 2-3 among users observed >= 72h.
"""

from __future__ import annotations
from typing import Dict, Any, Optional
from second_opinion.checks.base import CheckResult
from second_opinion.sources.base import ExperimentData
from second_opinion.stats.bayes import analyze_beta_binomial


def check_novelty_decay(
    data: ExperimentData,
    primary_metric: str,
    control_variant: Optional[str] = None,
) -> CheckResult:
    variants = [v for v in data.variants if v in data.arms]
    ctrl_v = control_variant
    if not ctrl_v or ctrl_v not in data.arms:
        candidates = [v for v in variants if "control" in v.lower() or "base" in v.lower()]
        ctrl_v = candidates[0] if candidates else (variants[0] if variants else "")

    treatment_variants = [v for v in variants if v != ctrl_v]
    if not ctrl_v or not treatment_variants:
        return CheckResult(
            check_id="C5",
            name="Novelty Decay",
            status="SKIPPED",
            severity="NONE",
            message="Need control and treatment variants for novelty check.",
            evidence={},
        )

    ctrl_arm = data.arms[ctrl_v]
    ctrl_n_day1 = ctrl_arm.novelty_identities.get("day_1", 0)
    ctrl_n_late = ctrl_arm.novelty_identities.get("days_2_3", 0)

    # If insufficient identities observed >= 72h, skip check
    if ctrl_n_late < 100:
        return CheckResult(
            check_id="C5",
            name="Novelty Decay",
            status="SKIPPED",
            severity="NONE",
            message=f"Insufficient identities observed >= 72h ({ctrl_n_late} < 100) to evaluate novelty decay.",
            evidence={"ctrl_n_late": ctrl_n_late},
        )

    evidence: Dict[str, Any] = {}
    vetoes = []
    warnings = []

    ctrl_conv_day1 = ctrl_arm.novelty_conversions.get("day_1", {}).get(primary_metric, 0)
    ctrl_conv_late = ctrl_arm.novelty_conversions.get("days_2_3", {}).get(primary_metric, 0)

    # Check if later window has sufficient conversions to analyze decay
    if ctrl_conv_late < 10:
        return CheckResult(
            check_id="C5",
            name="Novelty Decay",
            status="SKIPPED",
            severity="NONE",
            message=f"Insufficient conversions in later observation window ({ctrl_conv_late} < 10) to evaluate novelty decay.",
            evidence={"ctrl_conv_late": ctrl_conv_late},
        )

    for trt_v in treatment_variants:
        trt_arm = data.arms[trt_v]
        trt_n_day1 = trt_arm.novelty_identities.get("day_1", 0)
        trt_n_late = trt_arm.novelty_identities.get("days_2_3", 0)

        trt_conv_day1 = trt_arm.novelty_conversions.get("day_1", {}).get(primary_metric, 0)
        trt_conv_late = trt_arm.novelty_conversions.get("days_2_3", {}).get(primary_metric, 0)

        # Early window analysis (Day 1)
        early_res = analyze_beta_binomial(
            control_conversions=ctrl_conv_day1,
            control_total=ctrl_n_day1,
            variant_conversions=trt_conv_day1,
            variant_total=trt_n_day1,
        )

        # Later window analysis (Days 2-3)
        late_res = analyze_beta_binomial(
            control_conversions=ctrl_conv_late,
            control_total=ctrl_n_late,
            variant_conversions=trt_conv_late,
            variant_total=trt_n_late,
        )

        evidence[trt_v] = {
            "early_window": {
                "control_rate": early_res.control_rate,
                "variant_rate": early_res.variant_rate,
                "relative_lift": early_res.relative_lift,
                "chance_to_win": early_res.chance_to_win,
            },
            "later_window": {
                "control_rate": late_res.control_rate,
                "variant_rate": late_res.variant_rate,
                "relative_lift": late_res.relative_lift,
                "chance_to_win": late_res.chance_to_win,
            },
        }

        # Rules:
        # Early is strong win (>= 90%), but later window collapses / is not a win (< 70% win prob or <= 5% lift)
        if early_res.chance_to_win >= 0.90 and (late_res.chance_to_win < 0.70 or late_res.relative_lift <= 0.05):
            vetoes.append(
                f"Variant '{trt_v}' suffered novelty decay: Day 1 lift +{early_res.relative_lift*100:.1f}% (win prob {early_res.chance_to_win*100:.1f}%), but Days 2-3 lift faded to {late_res.relative_lift*100:+.1f}% (win prob {late_res.chance_to_win*100:.1f}%)."
            )
        elif early_res.chance_to_win >= 0.90 and late_res.chance_to_win < 0.85:
            warnings.append(
                f"Variant '{trt_v}' shows declining novelty lift: Day 1 win prob {early_res.chance_to_win*100:.1f}% vs Days 2-3 win prob {late_res.chance_to_win*100:.1f}%."
            )

    if vetoes:
        return CheckResult(
            check_id="C5",
            name="Novelty Decay",
            status="VETO",
            severity="CRITICAL",
            message="VETO: " + "; ".join(vetoes),
            evidence=evidence,
        )

    if warnings:
        return CheckResult(
            check_id="C5",
            name="Novelty Decay",
            status="WARNING",
            severity="WARNING",
            message="WARNING: " + "; ".join(warnings),
            evidence=evidence,
        )

    return CheckResult(
        check_id="C5",
        name="Novelty Decay",
        status="PASS",
        severity="NONE",
        message="No evidence of novelty or primacy decay; treatment effect remains stable over time.",
        evidence=evidence,
    )
