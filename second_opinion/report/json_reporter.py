"""
JSON reporter for Second Opinion.
"""

from __future__ import annotations
import json
from typing import Dict, Any
from second_opinion.verdict import VerdictResult


def format_json_report(verdict_result: VerdictResult, indent: int = 2) -> str:
    """Format verdict result as structured JSON."""
    return json.dumps(verdict_result.to_dict(), indent=indent)
