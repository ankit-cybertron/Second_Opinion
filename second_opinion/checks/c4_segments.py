"""
Check C4: Segment Analysis and Hidden Harm / Simpson's Paradox Detection.
Analyzes subgroup treatment effects and validates covariate trait balance across arms.
"""

from __future__ import annotations
from typing import Dict, List, Any, Optional
from second_opinion.checks.base import CheckResult
from second_opinion.sources.base import ExperimentData
from second_opinion.stats.srm import check_contingency_independence
from second_opinion.stats.bayes import analyze_beta_binomial
from second_opinion.stats.freq import two_proportion_z_test, benjamini_hochberg


def check_segments(
    data: ExperimentData,
    primary_metric: str,
    segment_keys: List[str],
    control_variant: Optional[str] = None,
    min_segment_identities: int = 200,
) -> CheckResult:
    if not segment_keys:
        return CheckResult(
            check_id="C4",
            name="Subgroup & Segment Harm",
            status="PASS",
            severity="NONE",
            message="No segment trait keys configured for subgroup analysis.",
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
            check_id="C4",
            name="Subgroup & Segment Harm",
            status="SKIPPED",
            severity="NONE",
            message="Need control and treatment variants for segment analysis.",
            evidence={},
        )

    evidence: Dict[str, Any] = {"trait_balance": {}, "subgroups": {}}
    mix_blockers = []
    harm_vetoes = []
    warnings = []

    # 1. Trait Mix Balance Check across arms
    for seg_k in segment_keys:
        # Collect all observed values for this trait
        all_vals = set()
        for v in variants:
            counts = data.arms[v].segment_counts.get(seg_k, {})
            all_vals.update(counts.keys())

        if len(all_vals) <= 1:
            continue

        val_list = sorted(list(all_vals))
        table = []
        for val in val_list:
            row = [data.arms[v].segment_counts.get(seg_k, {}).get(val, 0) for v in variants]
            table.append(row)

        chi2, p_val, df = check_contingency_independence(table)
        evidence["trait_balance"][seg_k] = {
            "values": val_list,
            "contingency_table": table,
            "chi2": chi2,
            "p_value": p_val,
            "df": df,
        }

        if p_val < 0.001:
            mix_blockers.append(f"Trait '{seg_k}' has severe mix imbalance across arms (chi2={chi2:.2f}, p={p_val:.2e} < 0.001)")
        elif p_val < 0.01:
            warnings.append(f"Trait '{seg_k}' has slight mix imbalance across arms (p={p_val:.4f} < 0.01)")

    # 2. Subgroup Treatment Effects and Harm Check
    ctrl_arm = data.arms[ctrl_v]
    for trt_v in treatment_variants:
        trt_arm = data.arms[trt_v]
        p_values_for_fdr = []
        subgroup_entries = []

        for seg_k in segment_keys:
            all_vals = set(ctrl_arm.segment_counts.get(seg_k, {}).keys()) | set(trt_arm.segment_counts.get(seg_k, {}).keys())

            for val in sorted(list(all_vals)):
                c_n = ctrl_arm.segment_counts.get(seg_k, {}).get(val, 0)
                t_n = trt_arm.segment_counts.get(seg_k, {}).get(val, 0)

                c_conv = ctrl_arm.segment_conversions.get(seg_k, {}).get(val, {}).get(primary_metric, 0)
                t_conv = trt_arm.segment_conversions.get(seg_k, {}).get(val, {}).get(primary_metric, 0)

                # Only evaluate harm when sample size is sufficient
                if c_n < min_segment_identities or t_n < min_segment_identities:
                    continue

                bayes_res = analyze_beta_binomial(
                    control_conversions=c_conv,
                    control_total=c_n,
                    variant_conversions=t_conv,
                    variant_total=t_n,
                    variant_name=f"{trt_v}_{seg_k}_{val}",
                    control_name=f"{ctrl_v}_{seg_k}_{val}",
                )

                freq_res = two_proportion_z_test(c_conv, c_n, t_conv, t_n)
                p_values_for_fdr.append(freq_res.p_value)

                entry = {
                    "trait": seg_k,
                    "value": val,
                    "control_n": c_n,
                    "control_conv": c_conv,
                    "variant_n": t_n,
                    "variant_conv": t_conv,
                    "relative_lift": bayes_res.relative_lift,
                    "chance_to_win": bayes_res.chance_to_win,
                    "ci_95": bayes_res.credible_interval_95,
                    "p_value": freq_res.p_value,
                }
                subgroup_entries.append(entry)

        # Apply Benjamini-Hochberg FDR
        significant_mask = benjamini_hochberg(p_values_for_fdr, q=0.10)
        for entry, is_sig in zip(subgroup_entries, significant_mask):
            entry["fdr_significant"] = is_sig
            seg_key_name = f"{entry['trait']}={entry['value']}"
            evidence["subgroups"][seg_key_name] = entry

            # Credible harm rule:
            # Lift is negative AND credible interval upper bound < 0 (or chance to win <= 0.05)
            # with >= min_segment_identities per arm
            if entry["relative_lift"] < 0 and (entry["chance_to_win"] <= 0.05 or entry["ci_95"][1] < 0):
                harm_vetoes.append(
                    f"Segment '{entry['trait']}={entry['value']}': lift {entry['relative_lift']*100:.1f}%, 95% interval ({entry['ci_95'][0]*100:.1f}%, {entry['ci_95'][1]*100:.1f}%), {entry['variant_n']} identities/arm"
                )

    if mix_blockers:
        return CheckResult(
            check_id="C4",
            name="Subgroup & Segment Harm",
            status="BLOCKER",
            severity="CRITICAL",
            message="BLOCKER: " + "; ".join(mix_blockers),
            evidence=evidence,
        )

    if harm_vetoes:
        return CheckResult(
            check_id="C4",
            name="Subgroup & Segment Harm",
            status="VETO",
            severity="CRITICAL",
            message="VETO: Credible harm detected in subgroup: " + "; ".join(harm_vetoes),
            evidence=evidence,
        )

    if warnings:
        return CheckResult(
            check_id="C4",
            name="Subgroup & Segment Harm",
            status="WARNING",
            severity="WARNING",
            message="WARNING: " + "; ".join(warnings),
            evidence=evidence,
        )

    return CheckResult(
        check_id="C4",
        name="Subgroup & Segment Harm",
        status="PASS",
        severity="NONE",
        message="No subgroup harm detected; trait mix is balanced across arms.",
        evidence=evidence,
    )
