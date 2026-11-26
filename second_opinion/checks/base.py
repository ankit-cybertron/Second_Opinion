"""
Base classes for Second Opinion experiment checks.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Any, Optional


@dataclass
class CheckResult:
    check_id: str
    name: str
    status: str  # "PASS", "WARNING", "VETO", "BLOCKER", "SKIPPED"
    severity: str  # "NONE", "INFO", "WARNING", "HIGH", "CRITICAL"
    message: str
    evidence: Dict[str, Any] = field(default_factory=dict)

    @property
    def is_veto(self) -> bool:
        return self.status in ("VETO", "BLOCKER")
