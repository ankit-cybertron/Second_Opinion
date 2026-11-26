"""
PostgreSQL event source.
Executes canonical aggregation queries directly on Flagsmith's PostgreSQL events table.
"""

from __future__ import annotations
import json
import logging
from collections import defaultdict
from typing import Dict, List, Optional, Any, Set

from second_opinion.sources.base import (
    BaseEventSource,
    ArmMetrics,
    EventQualityStats,
    ExperimentData,
    IdentitySummary,
)

logger = logging.getLogger(__name__)

try:
    import psycopg
    HAS_PSYCOPG = True
except ImportError:
    HAS_PSYCOPG = False


class PostgresEventSource(BaseEventSource):
    """Reads events from PostgreSQL database."""

    def __init__(self, connection_string: str, table_name: str = "events"):
        self.connection_string = connection_string
        self.table_name = table_name

    def load_experiment_data(
        self,
        environment_key: str,
        feature_name: str,
        primary_metric: str,
        guardrail_metrics: Optional[List[str]] = None,
        segment_keys: Optional[List[str]] = None,
    ) -> ExperimentData:
        if not HAS_PSYCOPG:
            raise ImportError(
                "psycopg is not installed. Install with 'pip install psycopg[binary]' or use CSV source."
            )

        guardrails = guardrail_metrics or []
        tracked_metrics = [primary_metric] + guardrails
        segments = segment_keys or []

        # Canonical query:
        # 1. First exposure per identity
        # 2. Exclude quarantined identities with > 1 distinct variants
        # 3. Join with metric conversions where timestamp >= first exposure timestamp
        with psycopg.connect(self.connection_string) as conn:
            with conn.cursor() as cur:
                # Arm counts and conversions
                arms_query = f"""
                WITH ex AS (
                    SELECT identifier, value AS variant, "timestamp" AS ts, traits
                    FROM {self.table_name}
                    WHERE environment_key = %s AND event = '$flag_exposure' AND feature_name = %s
                ), first_exp AS (
                    SELECT identifier,
                           (array_agg(variant ORDER BY ts ASC))[1] AS variant,
                           min(ts) AS t0,
                           count(DISTINCT variant) AS n_variants,
                           (array_agg(traits ORDER BY ts ASC))[1] AS traits
                    FROM ex
                    GROUP BY identifier
                ), valid_arms AS (
                    SELECT * FROM first_exp WHERE n_variants = 1
                )
                SELECT
                    a.variant,
                    count(*) AS n_identities
                FROM valid_arms a
                GROUP BY a.variant;
                """
                cur.execute(arms_query, (environment_key, feature_name))
                arm_counts = {row[0]: row[1] for row in cur.fetchall()}

                # Quarantined count
                quar_query = f"""
                WITH ex AS (
                    SELECT identifier, count(DISTINCT value) AS n_variants
                    FROM {self.table_name}
                    WHERE environment_key = %s AND event = '$flag_exposure' AND feature_name = %s
                    GROUP BY identifier
                )
                SELECT count(*) FROM ex WHERE n_variants > 1;
                """
                cur.execute(quar_query, (environment_key, feature_name))
                quarantined_count = cur.fetchone()[0] or 0

                arms: Dict[str, ArmMetrics] = {}
                for v, cnt in arm_counts.items():
                    arms[v] = ArmMetrics(variant=v, identity_count=cnt)

                # Conversions per arm per metric
                for m in tracked_metrics:
                    conv_query = f"""
                    WITH ex AS (
                        SELECT identifier, value AS variant, "timestamp" AS ts
                        FROM {self.table_name}
                        WHERE environment_key = %s AND event = '$flag_exposure' AND feature_name = %s
                    ), first_exp AS (
                        SELECT identifier,
                               (array_agg(variant ORDER BY ts ASC))[1] AS variant,
                               min(ts) AS t0,
                               count(DISTINCT variant) AS n_variants
                        FROM ex
                        GROUP BY identifier
                    ), valid_arms AS (
                        SELECT * FROM first_exp WHERE n_variants = 1
                    )
                    SELECT
                        a.variant,
                        count(DISTINCT e.identifier) AS n_conversions,
                        coalesce(sum(CASE WHEN e.value ~ '^[0-9.]+$' THEN e.value::numeric ELSE 0 END), 0) AS total_val
                    FROM valid_arms a
                    JOIN {self.table_name} e
                      ON e.environment_key = %s
                     AND e.event = %s
                     AND e.identifier = a.identifier
                     AND e."timestamp" >= a.t0
                    GROUP BY a.variant;
                    """
                    cur.execute(conv_query, (environment_key, feature_name, environment_key, m))
                    for row in cur.fetchall():
                        v, convs, tot_val = row[0], row[1], float(row[2])
                        if v in arms:
                            arms[v].conversions[m] = convs
                            arms[v].metric_sums[m] = tot_val

                # Segment breakdowns
                for seg in segments:
                    seg_query = f"""
                    WITH ex AS (
                        SELECT identifier, value AS variant, "timestamp" AS ts, traits
                        FROM {self.table_name}
                        WHERE environment_key = %s AND event = '$flag_exposure' AND feature_name = %s
                    ), first_exp AS (
                        SELECT identifier,
                               (array_agg(variant ORDER BY ts ASC))[1] AS variant,
                               min(ts) AS t0,
                               count(DISTINCT variant) AS n_variants,
                               (array_agg(traits ORDER BY ts ASC))[1] AS traits
                    FROM ex
                    GROUP BY identifier
                    ), valid_arms AS (
                        SELECT * FROM first_exp WHERE n_variants = 1
                    )
                    SELECT
                        a.variant,
                        coalesce(a.traits::jsonb ->> %s, 'unknown') AS seg_val,
                        count(*) AS n_identities
                    FROM valid_arms a
                    GROUP BY a.variant, seg_val;
                    """
                    cur.execute(seg_query, (environment_key, feature_name, seg))
                    for row in cur.fetchall():
                        v, sval, scnt = row[0], row[1], row[2]
                        if v in arms:
                            if seg not in arms[v].segment_counts:
                                arms[v].segment_counts[seg] = {}
                            arms[v].segment_counts[seg][sval] = scnt

                quality_stats = EventQualityStats(
                    quarantined_identities=quarantined_count,
                    total_unique_identities=sum(arm_counts.values()) + quarantined_count,
                )

                return ExperimentData(
                    feature_name=feature_name,
                    environment_key=environment_key,
                    variants=sorted(list(arms.keys())),
                    arms=arms,
                    identities={},
                    quality_stats=quality_stats,
                )
