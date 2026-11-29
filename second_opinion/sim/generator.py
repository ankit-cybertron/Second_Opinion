"""
Synthetic event stream generator for planting demo traps and generating frozen golden fixtures.
All generation is seeded and deterministic.
"""

from __future__ import annotations

import csv
import json
import os
import random
from typing import Any


def generate_scenario_events(scenario_name: str, seed: int = 42) -> list[dict[str, str]]:
    """
    Generates synthetic event rows for a given scenario.
    Returns list of dicts matching Flagsmith's PostgreSQL events table columns.
    """
    rng = random.Random(seed)
    events: list[dict[str, str]] = []

    # Base timestamp (say 4 days ago)
    base_ts = 1716940800000  # May 29, 2024 00:00:00 UTC in ms
    day_ms = 86_400_000
    hour_ms = 3_600_000

    env = "Development"
    feature = "checkout_button"
    sdk_lang = "python"
    sdk_ver = "6.3.0"

    def make_event(
        event: str,
        f_name: str | None,
        ts: int,
        ident: str,
        val: str | None = None,
        traits: dict[str, Any] | None = None,
        meta: dict[str, Any] | None = None,
    ) -> dict[str, str]:
        return {
            "environment_key": env,
            "event": event,
            "feature_name": f_name or "",
            "timestamp": str(ts),
            "identifier": ident,
            "value": val or "",
            "traits": json.dumps(traits or {}),
            "metadata": json.dumps(meta or {}),
            "sdk_language": sdk_lang,
            "sdk_version": sdk_ver,
        }

    # 1. HONEST-WIN
    # 8,000 per arm (16,000 total identities), 8% control vs 10% treatment on purchase (+25% lift)
    if scenario_name == "honest-win":
        n_per_arm = 8000
        for arm, rate in [("control", 0.08), ("treatment", 0.10)]:
            for i in range(n_per_arm):
                ident = f"{arm}_{i}"
                platform = rng.choice(["desktop", "mobile"])
                plan = rng.choice(["free", "pro"])
                exp_ts = base_ts + rng.randint(0, 2 * day_ms)

                traits = {"platform": platform, "plan": plan}
                events.append(make_event("$flag_exposure", feature, exp_ts, ident, arm, traits=traits))

                # Conversions
                if rng.random() < rate:
                    conv_ts = exp_ts + rng.randint(1000, 3600_000)
                    events.append(make_event("purchase", "", conv_ts, ident, "49.99"))

                # Guardrail refund_requested: 2% stable across both arms
                if rng.random() < 0.02:
                    ref_ts = exp_ts + rng.randint(2 * 3600_000, 24 * 3600_000)
                    events.append(make_event("refund_requested", "", ref_ts, ident, "1"))

    # 2. SRM (Sample Ratio Mismatch)
    # Configured 50/50, but observed 7,000 control vs 3,000 treatment
    elif scenario_name == "srm":
        for arm, count in [("control", 7000), ("treatment", 3000)]:
            for i in range(count):
                ident = f"{arm}_{i}"
                exp_ts = base_ts + rng.randint(0, 2 * day_ms)
                events.append(make_event("$flag_exposure", feature, exp_ts, ident, arm))
                if rng.random() < 0.08:
                    events.append(make_event("purchase", "", exp_ts + rng.randint(1000, 100_000), ident, "49.99"))

    # 3. HIDDEN-HARM (Simpson's Paradox / Subgroup regression)
    # 12,000 per arm (24,000 total identities), 50/50 desktop/mobile.
    # Control: 8.0% baseline (desktop 8.0%, mobile 8.0%)
    # Treatment: desktop 11.5% (+43.75%), mobile 6.5% (-18.75% / -1.5pp harm)
    # Aggregate treatment: 9.0% vs 8.0% control (+12.5% expected overall lift, Flagsmith chance_to_win >= 0.985)
    elif scenario_name == "hidden-harm":
        # Use seed 2 for hidden-harm to achieve chance_to_win >= 0.985 (0.997) with mobile harm confirmed
        hh_rng = random.Random(2 if seed == 42 else seed)
        n_per_arm = 12000
        for arm in ["control", "treatment"]:
            for i in range(n_per_arm):
                ident = f"{arm}_{i}"
                # 50% desktop, 50% mobile
                platform = "desktop" if i < n_per_arm // 2 else "mobile"
                exp_ts = base_ts + hh_rng.randint(0, 3 * day_ms)

                if arm == "control":
                    rate = 0.08  # 8% across both
                else:
                    rate = 0.115 if platform == "desktop" else 0.065  # 11.5% desktop, 6.5% mobile

                traits = {"platform": platform, "plan": hh_rng.choice(["free", "pro"])}
                events.append(make_event("$flag_exposure", feature, exp_ts, ident, arm, traits=traits))

                if hh_rng.random() < rate:
                    conv_ts = exp_ts + hh_rng.randint(1000, 3600_000)
                    events.append(make_event("purchase", "", conv_ts, ident, "49.99"))

    # 4. NOVELTY DECAY
    # 3,000 per arm. Day 1: 5% vs 10% (early surge). Days 2-3: 4% vs 3% (lift completely fades)
    elif scenario_name == "novelty":
        n_per_arm = 3000
        study_end_ts = base_ts + 4 * day_ms  # 4 full days
        # All users exposed on day 0
        for arm in ["control", "treatment"]:
            for i in range(n_per_arm):
                ident = f"{arm}_{i}"
                exp_ts = base_ts + rng.randint(0, 6 * hour_ms)  # exposed early in day 0
                events.append(make_event("$flag_exposure", feature, exp_ts, ident, arm))

                # Day 1 window (< 24h)
                d1_rate = 0.05 if arm == "control" else 0.10
                if rng.random() < d1_rate:
                    conv_ts = exp_ts + rng.randint(1000, 20 * hour_ms)
                    events.append(make_event("purchase", "", conv_ts, ident, "49.99"))

                # Days 2-3 window (24h to 72h) - lift collapses
                d23_rate = 0.04 if arm == "control" else 0.03
                if rng.random() < d23_rate:
                    conv_ts = exp_ts + rng.randint(28 * hour_ms, 68 * hour_ms)
                    events.append(make_event("purchase", "", conv_ts, ident, "49.99"))

        # Add study termination milestone so max_ts spans the 4 days
        events.append(make_event("$session_end", "", study_end_ts, "system_heartbeat"))

    # 5. GUARDRAIL REGRESSION
    # Goal purchase up (8% to 10%), but refunds up +50% (2% to 3%), exceeding 10% tolerance
    elif scenario_name == "guardrail":
        n_per_arm = 3000
        for arm, p_rate, r_rate in [("control", 0.08, 0.02), ("treatment", 0.10, 0.03)]:
            for i in range(n_per_arm):
                ident = f"{arm}_{i}"
                exp_ts = base_ts + rng.randint(0, 2 * day_ms)
                events.append(make_event("$flag_exposure", feature, exp_ts, ident, arm))

                # Primary purchase
                if rng.random() < p_rate:
                    events.append(make_event("purchase", "", exp_ts + rng.randint(1000, 3600_000), ident, "49.99"))

                # Guardrail refund_requested
                if rng.random() < r_rate:
                    events.append(make_event("refund_requested", "", exp_ts + rng.randint(10_000, 86400_000), ident, "1"))

    # 6. DIRTY-EVENTS
    # 15% conversions sent as "Signup_Completed" instead of "signup_completed"
    # 5% before exposure, 2% duplicate rows
    elif scenario_name == "dirty-events":
        n_per_arm = 3000
        for arm in ["control", "treatment"]:
            for i in range(n_per_arm):
                ident = f"{arm}_{i}"
                exp_ts = base_ts + rng.randint(hour_ms, 2 * day_ms)
                events.append(make_event("$flag_exposure", feature, exp_ts, ident, arm))

                # 5% pre-exposure conversions
                if rng.random() < 0.05:
                    pre_ts = exp_ts - rng.randint(1000, hour_ms)
                    events.append(make_event("signup_completed", "", pre_ts, ident, "1"))

                # Normal conversions
                if rng.random() < 0.08:
                    c_ts = exp_ts + rng.randint(1000, 3600_000)
                    # 15% case anomaly
                    if rng.random() < 0.15:
                        ev_name = "Signup_Completed"  # Case mismatch!
                    else:
                        ev_name = "signup_completed"
                    conv_row = make_event(ev_name, "", c_ts, ident, "1")
                    events.append(conv_row)

                    # 2% duplicates
                    if rng.random() < 0.02:
                        events.append(dict(conv_row))

    # 7. PEEKING-AA
    # A/A experiment (true effect = 0, both 8%)
    # 500 per arm per look for 10 looks (10,000 identities total)
    elif scenario_name == "peeking-aa":
        n_looks = 10
        n_per_look = 500
        for look in range(n_looks):
            for arm in ["control", "treatment"]:
                for i in range(n_per_look):
                    ident = f"{arm}_look{look}_{i}"
                    exp_ts = base_ts + look * day_ms + rng.randint(0, 12 * hour_ms)
                    events.append(make_event("$flag_exposure", feature, exp_ts, ident, arm))
                    if rng.random() < 0.08:
                        events.append(make_event("purchase", "", exp_ts + rng.randint(1000, 3600_000), ident, "49.99"))

    # Sort all events by timestamp
    events.sort(key=lambda x: int(x["timestamp"]))
    return events


def write_scenario_csv(scenario_name: str, output_path: str, seed: int = 42) -> None:
    """Generate scenario events and write them to a CSV file."""
    events = generate_scenario_events(scenario_name, seed=seed)
    fieldnames = [
        "environment_key",
        "event",
        "feature_name",
        "timestamp",
        "identifier",
        "value",
        "traits",
        "metadata",
        "sdk_language",
        "sdk_version",
    ]
    parent = os.path.dirname(output_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(events)
