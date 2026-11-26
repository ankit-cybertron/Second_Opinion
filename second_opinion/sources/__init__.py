"""
Event sources for Second Opinion.
"""

from typing import Union
from second_opinion.sources.base import BaseEventSource, ExperimentData, ArmMetrics, EventQualityStats
from second_opinion.sources.csv_source import CSVEventSource
from second_opinion.sources.postgres import PostgresEventSource
from second_opinion.sources.clickhouse import ClickHouseEventSource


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
    "BaseEventSource",
    "ExperimentData",
    "ArmMetrics",
    "EventQualityStats",
    "CSVEventSource",
    "PostgresEventSource",
    "ClickHouseEventSource",
    "get_event_source",
]
