"""
Base abstractions and data models for event sources.
"""

from __future__ import annotations
import json
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Any


@dataclass
class RawEvent:
    environment_key: str
    event: str
    feature_name: Optional[str]
    timestamp: int  # epoch milliseconds
    identifier: str
    value: Optional[str]
    traits: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    sdk_language: Optional[str] = None
    sdk_version: Optional[str] = None


@dataclass
class IdentitySummary:
    identifier: str
    first_variant: str
    first_exposure_ts: int
    all_variants_seen: Set[str] = field(default_factory=set)
    is_quarantined: bool = False
    traits: Dict[str, Any] = field(default_factory=dict)
    # metric -> list of (ts, value)
    metric_events: Dict[str, List[Tuple[int, Optional[float]]]] = field(default_factory=dict)


@dataclass
class ArmMetrics:
    variant: str
    identity_count: int = 0
    # metric_name -> count of converting identities
    conversions: Dict[str, int] = field(default_factory=dict)
    # metric_name -> sum of numeric values
    metric_sums: Dict[str, float] = field(default_factory=dict)
    # trait_key -> trait_val -> count of identities
    segment_counts: Dict[str, Dict[str, int]] = field(default_factory=dict)
    # trait_key -> trait_val -> metric_name -> count of converting identities
    segment_conversions: Dict[str, Dict[str, Dict[str, int]]] = field(default_factory=dict)
    # Novelty tracking: window -> metric_name -> count
    # e.g. "first_24h" -> metric -> count, "day_2_to_3" -> metric -> count
    novelty_conversions: Dict[str, Dict[str, int]] = field(default_factory=dict)
    novelty_identities: Dict[str, int] = field(default_factory=dict)


@dataclass
class EventQualityStats:
    total_events: int = 0
    total_exposures: int = 0
    total_conversions: int = 0
    unmatched_conversions: int = 0
    duplicate_events: int = 0
    quarantined_identities: int = 0
    total_unique_identities: int = 0
    case_whitespace_anomalies: List[Dict[str, Any]] = field(default_factory=list)
    empty_hours: List[int] = field(default_factory=list)
    data_hash: str = ""


@dataclass
class ExperimentData:
    feature_name: str
    environment_key: str
    variants: List[str]
    arms: Dict[str, ArmMetrics]
    identities: Dict[str, IdentitySummary]
    quality_stats: EventQualityStats
    flagsmith_reported_exposures: Optional[Dict[str, int]] = None
    flagsmith_reported_results: Optional[Dict[str, Any]] = None


class BaseEventSource:
    """Abstract base class for event data sources."""

    def load_experiment_data(
        self,
        environment_key: str,
        feature_name: str,
        primary_metric: str,
        guardrail_metrics: Optional[List[str]] = None,
        segment_keys: Optional[List[str]] = None,
    ) -> ExperimentData:
        raise NotImplementedError
