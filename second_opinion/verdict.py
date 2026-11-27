"""
Verdict Engine for Second Opinion.
Applies deterministic decision rules and maps outcomes to exit codes and structured reasons.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from second_opinion.checks.base import CheckResult
from second_opinion.sources.base import ExperimentData


class VerdictStatus(str, Enum):
    SHIP = "SHIP"
    HOLD = "HOLD"
    DONT_SHIP = "DON'T SHIP"
    INSUFFICIENT_DATA = "INSUFFICIENT DATA"
    ERROR = "ERROR"


VERDICT_EXIT_CODES = {
    VerdictStatus.SHIP: 0,
    VerdictStatus.HOLD: 10,
    VerdictStatus.DONT_SHIP: 20,
    VerdictStatus.INSUFFICIENT_DATA: 30,
    VerdictStatus.ERROR: 2,
}


@dataclass
class VerdictReason:
    severity: str  # "VETO", "BLOCKER", "WARNING", "INFO", "OK"
    check_id: str
    message: str


@dataclass
class VerdictResult:
    feature_name: str
    environment_key: str
    verdict: VerdictStatus
    exit_code: int
    flagsmith_comparison: dict[str, Any]
    reasons: list[VerdictReason]
    checks: list[CheckResult]
    data_hash: str
    raw_summary: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "feature_name": self.feature_name,
            "environment_key": self.environment_key,
            "verdict": self.verdict.value,
            "exit_code": self.exit_code,
            "flagsmith_comparison": self.flagsmith_comparison,
            "reasons": [
                {"severity": r.severity, "check_id": r.check_id, "message": r.message}
                for r in self.reasons
            ],
            "checks": [
                {
                    "check_id": c.check_id,
                    "name": c.name,
                    "status": c.status,
                    "severity": c.severity,
                    "message": c.message,
                    "evidence": c.evidence,
                }
                for c in self.checks
            ],
            "data_hash": self.data_hash,
            "raw_summary": self.raw_summary,
        }


def evaluate_verdict(
    data: ExperimentData,
    checks: list[CheckResult],
    min_arm_identities: int = 50,
    min_arm_conversions: int = 5,
    primary_metric: str = "conversion",
) -> VerdictResult:
    """
    Evaluates final verdict based on check results and sample thresholds.
    Rules:
      1. INSUFFICIENT DATA (code 30): Any arm < 50 identities or < 5 conversions
      2. DON'T SHIP (code 20): Any VETO or BLOCKER
      3. HOLD (code 10): Sequential check not safe, estimator disagreement, or non-fatal quality issues
      4. SHIP (code 0): C2 is a win, sequential safe, no vetoes or blockers
    """
    reasons: list[VerdictReason] = []

    # 1. Check for insufficient data
    arms = data.arms
    if len(arms) < 2:
        reasons.append(
            VerdictReason(
                severity="BLOCKER",
                check_id="INIT",
                message=f"Experiment has only {len(arms)} arm(s). At least 2 variants are required.",
            )
        )
        return VerdictResult(
            feature_name=data.feature_name,
            environment_key=data.environment_key,
            verdict=VerdictStatus.INSUFFICIENT_DATA,
            exit_code=VERDICT_EXIT_CODES[VerdictStatus.INSUFFICIENT_DATA],
            flagsmith_comparison={},
            reasons=reasons,
            checks=checks,
            data_hash=data.quality_stats.data_hash,
        )

    for v, arm in arms.items():
        conv = arm.conversions.get(primary_metric, 0)
        if arm.identity_count < min_arm_identities or conv < min_arm_conversions:
            reasons.append(
                VerdictReason(
                    severity="INFO",
                    check_id="C0",
                    message=f"Arm '{v}' has {arm.identity_count} identities and {conv} conversions (below minimum {min_arm_identities} ids / {min_arm_conversions} convs).",
                )
            )

    if reasons:
        return VerdictResult(
            feature_name=data.feature_name,
            environment_key=data.environment_key,
            verdict=VerdictStatus.INSUFFICIENT_DATA,
            exit_code=VERDICT_EXIT_CODES[VerdictStatus.INSUFFICIENT_DATA],
            flagsmith_comparison={},
            reasons=reasons,
            checks=checks,
            data_hash=data.quality_stats.data_hash,
        )

    # 2. Check for VETO and BLOCKER
    vetoes: list[VerdictReason] = []
    c7_blockers: list[VerdictReason] = []
    warnings: list[VerdictReason] = []
    holds: list[VerdictReason] = []
    passes: list[VerdictReason] = []

    for c in checks:
        if c.check_id == "C7" and c.status == "BLOCKER":
            c7_blockers.append(VerdictReason(severity="BLOCKER", check_id=c.check_id, message=c.message))
        elif c.status in ("VETO", "BLOCKER"):
            vetoes.append(VerdictReason(severity=c.status, check_id=c.check_id, message=c.message))
        elif c.status == "HOLD":
            holds.append(VerdictReason(severity="INFO", check_id=c.check_id, message=c.message))
        elif c.status == "WARNING":
            warnings.append(VerdictReason(severity="WARNING", check_id=c.check_id, message=c.message))
        elif c.status == "PASS":
            passes.append(VerdictReason(severity="OK", check_id=c.check_id, message=c.message))

    # Priority 2: DON'T SHIP if any VETO exists (C1 blocker, C4 mix blocker, C3 veto, C4 harm, C5 veto, chance_to_win <= 0.05)
    if vetoes:
        all_reasons = vetoes + c7_blockers + warnings + holds + passes
        return VerdictResult(
            feature_name=data.feature_name,
            environment_key=data.environment_key,
            verdict=VerdictStatus.DONT_SHIP,
            exit_code=VERDICT_EXIT_CODES[VerdictStatus.DONT_SHIP],
            flagsmith_comparison=_extract_flagsmith_comparison(data, checks),
            reasons=all_reasons,
            checks=checks,
            data_hash=data.quality_stats.data_hash,
        )

    # Priority 3: HOLD if sequential check is not safe, C2 estimators disagree, or C7 blocker fired
    c6 = next((c for c in checks if c.check_id == "C6"), None)
    c2 = next((c for c in checks if c.check_id == "C2"), None)

    is_c6_hold = c6 and c6.status == "HOLD"
    is_c2_warning = c2 and c2.status == "WARNING"

    if is_c6_hold or is_c2_warning or holds or c7_blockers:
        all_reasons = c7_blockers + holds + warnings + passes
        return VerdictResult(
            feature_name=data.feature_name,
            environment_key=data.environment_key,
            verdict=VerdictStatus.HOLD,
            exit_code=VERDICT_EXIT_CODES[VerdictStatus.HOLD],
            flagsmith_comparison=_extract_flagsmith_comparison(data, checks),
            reasons=all_reasons,
            checks=checks,
            data_hash=data.quality_stats.data_hash,
        )

    # Priority 4: SHIP
    all_reasons = passes + warnings
    return VerdictResult(
        feature_name=data.feature_name,
        environment_key=data.environment_key,
        verdict=VerdictStatus.SHIP,
        exit_code=VERDICT_EXIT_CODES[VerdictStatus.SHIP],
        flagsmith_comparison=_extract_flagsmith_comparison(data, checks),
        reasons=all_reasons,
        checks=checks,
        data_hash=data.quality_stats.data_hash,
    )


def _extract_flagsmith_comparison(data: ExperimentData, checks: list[CheckResult]) -> dict[str, Any]:
    c2 = next((c for c in checks if c.check_id == "C2"), None)
    if not c2 or not c2.evidence:
        return {}

    # Extract primary treatment variant stats
    first_trt = next(iter(c2.evidence.keys()), None)
    if not first_trt:
        return {}

    ev = c2.evidence[first_trt]
    ctrl_v = ev.get("control_variant", "control")

    from second_opinion.stats.flagsmith_replica import (
        FlagsmithVariantStats,
        flagsmith_compare_to_control,
    )

    ctrl_arm = data.arms.get(ctrl_v) or data.arms.get("control")
    trt_arm = data.arms.get(first_trt)

    ctrl_n = ev.get("control_n", ctrl_arm.identity_count if ctrl_arm else 0)
    ctrl_conv = ev.get("control_conversions", 0)
    trt_n = ev.get("treatment_n", trt_arm.identity_count if trt_arm else 0)
    trt_conv = ev.get("treatment_conversions", 0)

    # Exact delta-method replica matching live Flagsmith results API
    ctrl_stats = FlagsmithVariantStats(n=ctrl_n, sum=float(ctrl_conv), sum_squares=float(ctrl_conv))
    trt_stats = FlagsmithVariantStats(n=trt_n, sum=float(trt_conv), sum_squares=float(trt_conv))
    replica_inf = flagsmith_compare_to_control(ctrl_stats, trt_stats)

    if replica_inf is not None:
        rel_lift = replica_inf.lift
        chance_win = replica_inf.chance_to_win
    else:
        rel_lift = ev.get("relative_lift", 0.0)
        chance_win = ev.get("chance_to_win", 0.0)

    dashboard_status = "Winning" if chance_win >= 0.95 else ("Losing" if chance_win <= 0.05 else "Inconclusive")

    return {
        "treatment_variant": first_trt,
        "flagsmith_dashboard_status": dashboard_status,
        "flagsmith_chance_to_win": chance_win,
        "flagsmith_lift": rel_lift,
        "second_opinion_expected_loss": ev.get("expected_loss", 0.0),
        "second_opinion_frequentist_p": ev.get("frequentist_p_value", 1.0),
    }
