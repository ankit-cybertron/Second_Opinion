"""
Check C7: Event Data Quality and Schema Reconciliation Lint.
Detects dropped events, name case anomalies, duplicates, and Flagsmith count discrepancies.
"""

from __future__ import annotations

from second_opinion.checks.base import CheckResult
from second_opinion.sources.base import ExperimentData


def check_event_quality(
    data: ExperimentData,
    unmatched_threshold: float = 0.05,
    discrepancy_threshold: float = 0.01,
    primary_metric: str = "conversion",
) -> CheckResult:
    stats = data.quality_stats
    total_events = stats.total_events
    total_conversions = stats.total_conversions
    unmatched_conversions = stats.unmatched_conversions
    quarantined = stats.quarantined_identities
    total_ids = stats.total_unique_identities or 1

    blockers = []
    warnings = []

    # 1. Unmatched conversions check
    unmatched_ratio = (unmatched_conversions / total_conversions) if total_conversions > 0 else 0.0
    if unmatched_ratio > unmatched_threshold:
        blockers.append(
            f"High rate of unmatched conversion events: {unmatched_ratio*100:.1f}% ({unmatched_conversions}/{total_conversions}) conversion events have no prior flag exposure."
        )
    elif unmatched_ratio > 0.01:
        warnings.append(
            f"{unmatched_ratio*100:.1f}% ({unmatched_conversions}) conversion events occurred without preceding exposure."
        )

    # 2. Case and whitespace variants
    if stats.case_whitespace_anomalies:
        anomalies_str = ", ".join(
            f"'{a['found_event']}' -> '{a['matched_metric']}'" for a in stats.case_whitespace_anomalies
        )
        blockers.append(
            f"Event naming case/whitespace mismatches detected ({anomalies_str}). Flagsmith silently drops or ignores unmatched event names!"
        )

    # 3. Quarantined identities (exposed to multiple variants)
    quar_ratio = quarantined / total_ids
    if quar_ratio > 0.05:
        blockers.append(
            f"Severe identity contamination: {quar_ratio*100:.1f}% ({quarantined}/{total_ids}) identities were exposed to multiple distinct variants."
        )
    elif quar_ratio > 0.01:
        warnings.append(
            f"{quar_ratio*100:.1f}% ({quarantined}) identities observed multiple variants (quarantined)."
        )

    # 4. Duplicate events check
    if stats.duplicate_events > 0:
        dup_ratio = stats.duplicate_events / (total_events or 1)
        if dup_ratio > 0.05:
            blockers.append(
                f"High event duplication rate: {dup_ratio*100:.1f}% ({stats.duplicate_events}) duplicate events detected."
            )
        else:
            warnings.append(f"{stats.duplicate_events} duplicate events detected in event stream.")

    # 5. Reconciliation against Flagsmith reported exposures
    if data.flagsmith_reported_exposures:
        for v, reported_count in data.flagsmith_reported_exposures.items():
            our_count = data.arms.get(v, None)
            actual_count = our_count.identity_count if our_count else 0
            if reported_count > 0:
                diff_pct = abs(actual_count - reported_count) / reported_count
                if diff_pct > discrepancy_threshold:
                    blockers.append(
                        f"Exposure reconciliation discrepancy for variant '{v}': Flagsmith reports {reported_count}, event table has {actual_count} ({diff_pct*100:.1f}% diff > 1%)."
                    )

    # 6. Statistical reconciliation against Flagsmith results API
    if data.flagsmith_reported_results:
        from second_opinion.stats.flagsmith_replica import (
            FlagsmithVariantStats,
            flagsmith_compare_to_control,
        )

        ctrl_arm = data.arms.get("control")
        if ctrl_arm:
            ctrl_stats = FlagsmithVariantStats(
                n=ctrl_arm.identity_count,
                sum=float(ctrl_arm.conversions.get(primary_metric, 0)),
                sum_squares=float(ctrl_arm.conversions.get(primary_metric, 0)),
            )
            for v, arm in data.arms.items():
                if v == "control":
                    continue
                treat_stats = FlagsmithVariantStats(
                    n=arm.identity_count,
                    sum=float(arm.conversions.get(primary_metric, 0)),
                    sum_squares=float(arm.conversions.get(primary_metric, 0)),
                )
                replica_inf = flagsmith_compare_to_control(ctrl_stats, treat_stats)
                reported_v = data.flagsmith_reported_results.get(v)
                if replica_inf and reported_v:
                    rep_lift = reported_v.get("lift")
                    rep_ctw = reported_v.get("chance_to_win")
                    if rep_lift is not None and abs(replica_inf.lift - rep_lift) > 1e-6:
                        blockers.append(
                            f"Flagsmith replica lift discrepancy for '{v}': replica={replica_inf.lift:.6f}, reported={rep_lift:.6f}"
                        )
                    if rep_ctw is not None and abs(replica_inf.chance_to_win - rep_ctw) > 1e-6:
                        blockers.append(
                            f"Flagsmith replica chance_to_win discrepancy for '{v}': replica={replica_inf.chance_to_win:.6f}, reported={rep_ctw:.6f}"
                        )

    evidence = {
        "total_events": total_events,
        "total_conversions": total_conversions,
        "unmatched_conversions": unmatched_conversions,
        "unmatched_ratio": unmatched_ratio,
        "quarantined_identities": quarantined,
        "quarantined_ratio": quar_ratio,
        "duplicate_events": stats.duplicate_events,
        "case_whitespace_anomalies": stats.case_whitespace_anomalies,
        "data_hash": stats.data_hash,
    }

    if blockers:
        return CheckResult(
            check_id="C7",
            name="Event Data Quality",
            status="BLOCKER",
            severity="CRITICAL",
            message="BLOCKER: " + "; ".join(blockers),
            evidence=evidence,
        )

    if warnings:
        return CheckResult(
            check_id="C7",
            name="Event Data Quality",
            status="WARNING",
            severity="WARNING",
            message="WARNING: " + "; ".join(warnings),
            evidence=evidence,
        )

    return CheckResult(
        check_id="C7",
        name="Event Data Quality",
        status="PASS",
        severity="NONE",
        message="Event data quality verified: clean schemas, zero naming anomalies, high integrity.",
        evidence=evidence,
    )
