"""
ClickHouse event source implementation.
"""

from __future__ import annotations
import logging
from typing import Dict, List, Optional, Any

from second_opinion.sources.base import (
    BaseEventSource,
    ArmMetrics,
    EventQualityStats,
    ExperimentData,
)

logger = logging.getLogger(__name__)

try:
    import clickhouse_connect
    HAS_CLICKHOUSE = True
except ImportError:
    HAS_CLICKHOUSE = False


class ClickHouseEventSource(BaseEventSource):
    """Reads events from ClickHouse database."""

    def __init__(self, host: str = "localhost", port: int = 8123, database: str = "default", table_name: str = "events"):
        self.host = host
        self.port = port
        self.database = database
        self.table_name = table_name

    def load_experiment_data(
        self,
        environment_key: str,
        feature_name: str,
        primary_metric: str,
        guardrail_metrics: Optional[List[str]] = None,
        segment_keys: Optional[List[str]] = None,
    ) -> ExperimentData:
        if not HAS_CLICKHOUSE:
            raise ImportError("clickhouse-connect is not installed. Install with 'pip install clickhouse-connect'.")

        client = clickhouse_connect.get_client(host=self.host, port=self.port, database=self.database)
        # ClickHouse queries use argMin(value, timestamp) and uniqExact
        query = f"""
        SELECT
            argMin(value, timestamp) AS first_variant,
            uniqExact(identifier) AS identities
        FROM {self.table_name}
        WHERE environment_key = %(env)s AND event = '$flag_exposure' AND feature_name = %(feat)s
        GROUP BY first_variant
        """
        res = client.query(query, parameters={"env": environment_key, "feat": feature_name})
        arms: Dict[str, ArmMetrics] = {}
        for row in res.result_rows:
            v, cnt = row[0], row[1]
            arms[v] = ArmMetrics(variant=v, identity_count=cnt)

        return ExperimentData(
            feature_name=feature_name,
            environment_key=environment_key,
            variants=sorted(list(arms.keys())),
            arms=arms,
            identities={},
            quality_stats=EventQualityStats(),
        )
