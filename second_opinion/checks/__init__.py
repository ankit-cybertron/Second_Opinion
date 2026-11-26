"""
Second Opinion experiment checks (C1 to C7).
"""

from second_opinion.checks.base import CheckResult
from second_opinion.checks.c1_srm import check_sample_ratio
from second_opinion.checks.c2_primary import check_primary_effect
from second_opinion.checks.c3_guardrails import check_guardrails
from second_opinion.checks.c4_segments import check_segments
from second_opinion.checks.c5_novelty import check_novelty_decay
from second_opinion.checks.c6_sequential import check_sequential_validity
from second_opinion.checks.c7_event_quality import check_event_quality

__all__ = [
    "CheckResult",
    "check_sample_ratio",
    "check_primary_effect",
    "check_guardrails",
    "check_segments",
    "check_novelty_decay",
    "check_sequential_validity",
    "check_event_quality",
]
