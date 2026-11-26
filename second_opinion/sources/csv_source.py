"""
CSV event source implementation.
Reads raw events from CSV files conforming to Flagsmith's events table schema,
processes exposures, quarantines, metric conversions, segments, and novelty windows.
"""

from __future__ import annotations
import csv
import hashlib
import json
from collections import defaultdict
from typing import Dict, List, Optional, Set, Any, Tuple

from second_opinion.sources.base import (
    BaseEventSource,
    RawEvent,
    IdentitySummary,
    ArmMetrics,
    EventQualityStats,
    ExperimentData,
)


def levenshtein_distance(s1: str, s2: str) -> int:
    """Compute Levenshtein distance between two strings."""
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)

    previous_row = list(range(len(s2) + 1))
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
    return previous_row[-1]


class CSVEventSource(BaseEventSource):
    """Loads events from a CSV file matching Flagsmith schema."""

    def __init__(self, file_path: str):
        self.file_path = file_path

    def load_experiment_data(
        self,
        environment_key: str,
        feature_name: str,
        primary_metric: str,
        guardrail_metrics: Optional[List[str]] = None,
        segment_keys: Optional[List[str]] = None,
    ) -> ExperimentData:
        guardrails = guardrail_metrics or []
        tracked_metrics = set([primary_metric] + guardrails)
        segments = segment_keys or []

        raw_events: List[RawEvent] = []
        hasher = hashlib.sha256()

        seen_event_signatures: Set[Tuple[str, str, int, Optional[str]]] = set()
        duplicate_count = 0
        all_event_names: Set[str] = set()

        with open(self.file_path, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                env = row.get("environment_key", "").strip()
                if env and env != environment_key:
                    continue

                event_name = row.get("event", "").strip()
                all_event_names.add(event_name)

                f_name = row.get("feature_name", "").strip() or None
                ts_str = row.get("timestamp", "0").strip()
                try:
                    ts = int(ts_str)
                except ValueError:
                    try:
                        ts = int(float(ts_str))
                    except ValueError:
                        ts = 0

                identifier = row.get("identifier", "").strip()
                val = row.get("value", "").strip() or None

                traits_str = row.get("traits", "").strip()
                traits_dict = {}
                if traits_str:
                    try:
                        traits_dict = json.loads(traits_str)
                    except Exception:
                        traits_dict = {}

                meta_str = row.get("metadata", "").strip()
                meta_dict = {}
                if meta_str:
                    try:
                        meta_dict = json.loads(meta_str)
                    except Exception:
                        meta_dict = {}

                sig = (identifier, event_name, ts, val)
                if sig in seen_event_signatures:
                    duplicate_count += 1
                else:
                    seen_event_signatures.add(sig)

                # Hash row content
                row_bytes = f"{env}|{event_name}|{f_name}|{ts}|{identifier}|{val}".encode("utf-8")
                hasher.update(row_bytes)

                raw_events.append(
                    RawEvent(
                        environment_key=env,
                        event=event_name,
                        feature_name=f_name,
                        timestamp=ts,
                        identifier=identifier,
                        value=val,
                        traits=traits_dict,
                        metadata=meta_dict,
                        sdk_language=row.get("sdk_language"),
                        sdk_version=row.get("sdk_version"),
                    )
                )

        # Separate exposures and metric conversions
        # An identity's exposures to this feature
        identity_exposures: Dict[str, List[RawEvent]] = defaultdict(list)
        metric_events_by_id: Dict[str, List[RawEvent]] = defaultdict(list)

        for ev in raw_events:
            if ev.event == "$flag_exposure" and ev.feature_name == feature_name:
                identity_exposures[ev.identifier].append(ev)
            elif ev.event in tracked_metrics or any(levenshtein_distance(ev.event, m) <= 2 for m in tracked_metrics):
                metric_events_by_id[ev.identifier].append(ev)

        # Build Identity summaries
        identities: Dict[str, IdentitySummary] = {}
        quarantined_identities: Set[str] = set()
        variants_seen: Set[str] = set()

        for ident, exposures in identity_exposures.items():
            # Sort by timestamp
            exposures.sort(key=lambda x: x.timestamp)
            first_exp = exposures[0]
            first_variant = first_exp.value or "unknown"
            first_ts = first_exp.timestamp
            all_vars = set(e.value for e in exposures if e.value)

            is_quar = len(all_vars) > 1
            if is_quar:
                quarantined_identities.add(ident)
            else:
                variants_seen.add(first_variant)

            # Consolidate traits (prefer traits from exposure event)
            traits = {}
            for e in exposures:
                traits.update(e.traits)

            identities[ident] = IdentitySummary(
                identifier=ident,
                first_variant=first_variant,
                first_exposure_ts=first_ts,
                all_variants_seen=all_vars,
                is_quarantined=is_quar,
                traits=traits,
            )

        # Detect case / whitespace anomalies in event names
        case_anomalies = []
        for name in all_event_names:
            if name in tracked_metrics or name == "$flag_exposure":
                continue
            for target_m in tracked_metrics:
                dist = levenshtein_distance(name.lower().strip(), target_m.lower().strip())
                if (name != target_m) and (dist <= 2 or name.lower() == target_m.lower()):
                    case_anomalies.append({
                        "found_event": name,
                        "matched_metric": target_m,
                        "distance": dist,
                    })

        # Process Metric Conversions & Event Quality
        unmatched_conversions = 0
        pre_exposure_conversions = 0
        total_conversions = 0

        # Max timestamp in dataset for novelty observation horizon check
        max_ts = max((e.timestamp for e in raw_events), default=0)
        day_ms = 86_400_000  # 24 hours in ms
        horizon_72h = 3 * day_ms

        # Initialize arm metrics
        arms: Dict[str, ArmMetrics] = {}
        for v in variants_seen:
            arms[v] = ArmMetrics(variant=v)

        for ident, summary in identities.items():
            if summary.is_quarantined:
                continue
            v = summary.first_variant
            if v not in arms:
                arms[v] = ArmMetrics(variant=v)
            arms[v].identity_count += 1

            # Segments counting
            for seg_k in segments:
                val = str(summary.traits.get(seg_k, "unknown"))
                if seg_k not in arms[v].segment_counts:
                    arms[v].segment_counts[seg_k] = defaultdict(int)
                arms[v].segment_counts[seg_k][val] += 1

            # Novelty: check if identity has been in study for at least 72 hours
            obs_duration = max_ts - summary.first_exposure_ts
            eligible_for_novelty = obs_duration >= horizon_72h
            if eligible_for_novelty:
                arms[v].novelty_identities["day_1"] = arms[v].novelty_identities.get("day_1", 0) + 1
                arms[v].novelty_identities["days_2_3"] = arms[v].novelty_identities.get("days_2_3", 0) + 1

        # Process conversions for each identity
        for ident, ev_list in metric_events_by_id.items():
            if ident not in identities:
                # Identity never had an exposure to this feature
                unmatched_conversions += len(ev_list)
                continue

            summary = identities[ident]
            if summary.is_quarantined:
                continue

            v = summary.first_variant
            first_ts = summary.first_exposure_ts

            converted_metrics_for_id: Set[str] = set()
            novelty_converted: Dict[str, Set[str]] = defaultdict(set)

            for ev in ev_list:
                total_conversions += 1
                if ev.timestamp < first_ts:
                    # Conversion happened before first exposure!
                    pre_exposure_conversions += 1
                    continue

                m_name = ev.event
                if m_name in tracked_metrics:
                    converted_metrics_for_id.add(m_name)
                    # Sum values
                    if ev.value is not None:
                        try:
                            num_val = float(ev.value)
                            arms[v].metric_sums[m_name] = arms[v].metric_sums.get(m_name, 0.0) + num_val
                        except ValueError:
                            pass

                    # Check novelty window
                    dt = ev.timestamp - first_ts
                    if 0 <= dt < day_ms:
                        novelty_converted["day_1"].add(m_name)
                    elif day_ms <= dt < 3 * day_ms:
                        novelty_converted["days_2_3"].add(m_name)

            # Credit unique identity conversion
            for m_name in converted_metrics_for_id:
                arms[v].conversions[m_name] = arms[v].conversions.get(m_name, 0) + 1

                # Segment conversions
                for seg_k in segments:
                    seg_val = str(summary.traits.get(seg_k, "unknown"))
                    if seg_k not in arms[v].segment_conversions:
                        arms[v].segment_conversions[seg_k] = defaultdict(lambda: defaultdict(int))
                    arms[v].segment_conversions[seg_k][seg_val][m_name] += 1

            # Credit novelty conversions only for identities observed >= 72h
            if (max_ts - first_ts) >= horizon_72h:
                for win_name, m_set in novelty_converted.items():
                    if win_name not in arms[v].novelty_conversions:
                        arms[v].novelty_conversions[win_name] = defaultdict(int)
                    for m_name in m_set:
                        arms[v].novelty_conversions[win_name][m_name] += 1

        quality_stats = EventQualityStats(
            total_events=len(raw_events),
            total_exposures=sum(len(exps) for exps in identity_exposures.values()),
            total_conversions=total_conversions,
            unmatched_conversions=unmatched_conversions,
            duplicate_events=duplicate_count,
            quarantined_identities=len(quarantined_identities),
            total_unique_identities=len(identities),
            case_whitespace_anomalies=case_anomalies,
            empty_hours=[],
            data_hash=hasher.hexdigest(),
        )

        variants_list = sorted(list(arms.keys()))

        return ExperimentData(
            feature_name=feature_name,
            environment_key=environment_key,
            variants=variants_list,
            arms=arms,
            identities=identities,
            quality_stats=quality_stats,
        )
