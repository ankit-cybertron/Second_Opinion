"""
Scenario registry and expected verdict definitions for Second Opinion.
"""

from typing import Dict, Any

SCENARIO_CONFIGS: Dict[str, Dict[str, Any]] = {
    "honest-win": {
        "description": "Clean experiment with authentic +25% lift (8% to 10%) across 6,000 identities.",
        "primary_metric": "purchase",
        "guardrails": [{"event": "refund_requested", "tolerance": 0.10, "direction": "down"}],
        "segments": ["platform", "plan"],
        "expected_split": {"control": 0.5, "treatment": 0.5},
        "expected_verdict": "SHIP",
        "expected_exit_code": 0,
        "failing_check": None,
    },
    "srm": {
        "description": "Sample Ratio Mismatch assignment bug (observed 70/30 split on a 50/50 flag).",
        "primary_metric": "purchase",
        "guardrails": [],
        "segments": [],
        "expected_split": {"control": 0.5, "treatment": 0.5},
        "expected_verdict": "DON'T SHIP",
        "expected_exit_code": 20,
        "failing_check": "C1",
    },
    "hidden-harm": {
        "description": "Simpson's Paradox: Aggregate 99% win hides severe harm in mobile users (-25% lift).",
        "primary_metric": "purchase",
        "guardrails": [],
        "segments": ["platform"],
        "expected_split": {"control": 0.5, "treatment": 0.5},
        "expected_verdict": "DON'T SHIP",
        "expected_exit_code": 20,
        "failing_check": "C4",
    },
    "novelty": {
        "description": "Novelty effect: Early Day 1 surge (+80% lift) completely collapses by Days 2-3.",
        "primary_metric": "purchase",
        "guardrails": [],
        "segments": [],
        "expected_split": {"control": 0.5, "treatment": 0.5},
        "expected_verdict": "DON'T SHIP",
        "expected_exit_code": 20,
        "failing_check": "C5",
    },
    "guardrail": {
        "description": "Primary goal converts (+25%), but refund requests spike +50% beyond tolerance.",
        "primary_metric": "purchase",
        "guardrails": [{"event": "refund_requested", "tolerance": 0.10, "direction": "down"}],
        "segments": [],
        "expected_split": {"control": 0.5, "treatment": 0.5},
        "expected_verdict": "DON'T SHIP",
        "expected_exit_code": 20,
        "failing_check": "C3",
    },
    "dirty-events": {
        "description": "Instrumentation defects: 15% of conversions dropped due to case anomaly ('Signup_Completed').",
        "primary_metric": "signup_completed",
        "guardrails": [],
        "segments": [],
        "expected_split": {"control": 0.5, "treatment": 0.5},
        "expected_verdict": "DON'T SHIP",
        "expected_exit_code": 20,
        "failing_check": "C7",
    },
    "peeking-aa": {
        "description": "True A/A experiment under continuous monitoring (peeking). Safe stopping holds rollout.",
        "primary_metric": "purchase",
        "guardrails": [],
        "segments": [],
        "expected_split": {"control": 0.5, "treatment": 0.5},
        "expected_verdict": "HOLD",
        "expected_exit_code": 10,
        "failing_check": "C6",
    },
}
