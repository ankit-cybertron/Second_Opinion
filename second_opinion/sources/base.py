"""
Base abstractions and data models for event sources.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class RawEvent:
    environment_key: str
    event: str
    feature_name: str | None
    timestamp: int  # epoch milliseconds
    identifier: str
    value: str | None
    traits: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    sdk_language: str | None = None
    sdk_version: str | None = None


@dataclass
class IdentitySummary:
    identifier: str
    first_variant: str
    first_exposure_ts: int
    all_variants_seen: set[str] = field(default_factory=set)
    is_quarantined: bool = False
    traits: dict[str, Any] = field(default_factory=dict)
    # metric -> list of (ts, value)
    metric_events: dict[str, list[tuple[int, float | None]]] = field(default_factory=dict)


@dataclass
class ArmMetrics:
    variant: str
    identity_count: int = 0
    # metric_name -> count of converting identities
    conversions: dict[str, int] = field(default_factory=dict)
    # metric_name -> sum of numeric values
    metric_sums: dict[str, float] = field(default_factory=dict)
    # trait_key -> trait_val -> count of identities
    segment_counts: dict[str, dict[str, int]] = field(default_factory=dict)
    # trait_key -> trait_val -> metric_name -> count of converting identities
    segment_conversions: dict[str, dict[str, dict[str, int]]] = field(default_factory=dict)
    # Novelty tracking: window -> metric_name -> count
    # e.g. "first_24h" -> metric -> count, "day_2_to_3" -> metric -> count
    novelty_conversions: dict[str, dict[str, int]] = field(default_factory=dict)
    novelty_identities: dict[str, int] = field(default_factory=dict)


@dataclass
class EventQualityStats:
    total_events: int = 0
    total_exposures: int = 0
    total_conversions: int = 0
    unmatched_conversions: int = 0
    duplicate_events: int = 0
    quarantined_identities: int = 0
    total_unique_identities: int = 0
    case_whitespace_anomalies: list[dict[str, Any]] = field(default_factory=list)
    empty_hours: list[int] = field(default_factory=list)
    data_hash: str = ""


@dataclass
class ExperimentData:
    feature_name: str
    environment_key: str
    variants: list[str]
    arms: dict[str, ArmMetrics]
    identities: dict[str, IdentitySummary]
    quality_stats: EventQualityStats
    flagsmith_reported_exposures: dict[str, int] | None = None
    flagsmith_reported_results: dict[str, Any] | None = None


class BaseEventSource:
    """Abstract base class for event data sources."""

    def load_experiment_data(
        self,
        environment_key: str,
        feature_name: str,
        primary_metric: str,
        guardrail_metrics: list[str] | None = None,
        segment_keys: list[str] | None = None,
    ) -> ExperimentData:
        raise NotImplementedError
