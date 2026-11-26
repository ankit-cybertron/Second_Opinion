"""
Check C3: Guardrail Metrics Protection.
Validates that secondary guardrails (e.g. error rate, refunds, latency) did not regress beyond tolerance.
"""

from __future__ import annotations
from typing import Dict, List, Any, Optional
from second_opinion.checks.base import CheckResult
from second_opinion.sources.base import ExperimentData
from second_opinion.stats.bayes import prob_guardrail_exceeds_tolerance


def check_guardrails(
    data: ExperimentData,
    guardrail_configs: List[Dict[str, Any]],
    control_variant: Optional[str] = None,
) -> CheckResult:
    if not guardrail_configs:
        return CheckResult(
            check_id="C3",
            name="Guardrail Protection",
            status="PASS",
            severity="NONE",
            message="No guardrail metrics configured.",
            evidence={},
        )

    variants = [v for v in data.variants if v in data.arms]
    ctrl_v = control_variant
    if not ctrl_v or ctrl_v not in data.arms:
        candidates = [v for v in variants if "control" in v.lower() or "base" in v.lower()]
        ctrl_v = candidates[0] if candidates else (variants[0] if variants else "")

    treatment_variants = [v for v in variants if v != ctrl_v]
    if not ctrl_v or not treatment_variants:
        return CheckResult(
            check_id="C3",
            name="Guardrail Protection",
            status="SKIPPED",
            severity="NONE",
            message="Cannot evaluate guardrails without distinct control and treatment variants.",
            evidence={},
        )

    ctrl_arm = data.arms[ctrl_v]
    ctrl_n = ctrl_arm.identity_count

    evidence: Dict[str, Any] = {}
    vetoes = []
    warnings = []

    for cfg in guardrail_configs:
        event_name = cfg["event"]
        direction = cfg.get("direction", "down")  # default 'down': lower is better
        tolerance = float(cfg.get("tolerance", 0.10))

        ctrl_conv = ctrl_arm.conversions.get(event_name, 0)
        ctrl_rate = ctrl_conv / ctrl_n if ctrl_n > 0 else 0.0

        for trt_v in treatment_variants:
            trt_arm = data.arms[trt_v]
            trt_n = trt_arm.identity_count
            trt_conv = trt_arm.conversions.get(event_name, 0)
            trt_rate = trt_conv / trt_n if trt_n > 0 else 0.0

            prob_harm = prob_guardrail_exceeds_tolerance(
                control_conversions=ctrl_conv,
                control_total=ctrl_n,
                variant_conversions=trt_conv,
                variant_total=trt_n,
                tolerance=tolerance,
                direction=direction,
            )

            rel_change = (trt_rate - ctrl_rate) / ctrl_rate if ctrl_rate > 0 else 0.0

            key = f"{event_name}:{trt_v}"
            evidence[key] = {
                "guardrail_event": event_name,
                "variant": trt_v,
                "control_rate": ctrl_rate,
                "variant_rate": trt_rate,
                "relative_change": rel_change,
                "tolerance": tolerance,
                "direction": direction,
                "prob_harm_exceeds_tolerance": prob_harm,
            }

            if prob_harm >= 0.90:
                vetoes.append(
                    f"Guardrail '{event_name}' regressed on '{trt_v}' (prob of harm > {tolerance*100:.0f}% tolerance is {prob_harm*100:.1f}%, relative change {rel_change*100:+.1f}%)"
                )
            elif prob_harm >= 0.70:
                warnings.append(
                    f"Guardrail '{event_name}' on '{trt_v}' elevated risk (prob of harm > tolerance is {prob_harm*100:.1f}%)"
                )

    if vetoes:
        return CheckResult(
            check_id="C3",
            name="Guardrail Protection",
            status="VETO",
            severity="CRITICAL",
            message="VETO: " + "; ".join(vetoes),
            evidence=evidence,
        )

    if warnings:
        return CheckResult(
            check_id="C3",
            name="Guardrail Protection",
            status="WARNING",
            severity="WARNING",
            message="WARNING: " + "; ".join(warnings),
            evidence=evidence,
        )

    return CheckResult(
        check_id="C3",
        name="Guardrail Protection",
        status="PASS",
        severity="NONE",
        message="All guardrail metrics remain safely within allowed tolerance bounds.",
        evidence=evidence,
    )
