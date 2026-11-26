"""
Event sources for Second Opinion.
"""

from second_opinion.sources.base import (
    ArmMetrics,
    BaseEventSource,
    EventQualityStats,
    ExperimentData,
)
from second_opinion.sources.clickhouse import ClickHouseEventSource
from second_opinion.sources.csv_source import CSVEventSource
from second_opinion.sources.postgres import PostgresEventSource


def get_event_source(uri: str) -> BaseEventSource:
    """Factory to instantiate the appropriate event source based on connection URI."""
    if uri.startswith("csv://"):
        path = uri[len("csv://"):]
        return CSVEventSource(file_path=path)
    elif uri.endswith(".csv"):
        return CSVEventSource(file_path=uri)
    elif uri.startswith("postgres://") or uri.startswith("postgresql://"):
        return PostgresEventSource(connection_string=uri)
    elif uri.startswith("clickhouse://"):
        # clickhouse://host:port/database
        return ClickHouseEventSource()
    else:
        # Default assume local CSV file path
        return CSVEventSource(file_path=uri)


__all__ = [
    "ArmMetrics",
    "BaseEventSource",
    "CSVEventSource",
    "ClickHouseEventSource",
    "EventQualityStats",
    "ExperimentData",
    "PostgresEventSource",
    "get_event_source",
]
