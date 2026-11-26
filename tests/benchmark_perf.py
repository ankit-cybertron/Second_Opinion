"""
Performance benchmark test (WP12).
Times end-to-end data loading and execution of all 7 checks on 50,000 identities.
Target: Under 10.0 seconds on standard laptop hardware.
"""

import time
import tempfile
import os
import csv
import json
import random
import sys
import os

sys.path.insert(0, os.path.abspath("."))

from second_opinion.sources import get_event_source
from second_opinion.config import ExperimentConfig, PrimaryMetricConfig
from second_opinion.cli import run_analysis_for_experiment


def benchmark_50k_identities():
    print("=" * 60)
    print("SECOND OPINION PERFORMANCE BENCHMARK (50,000 Identities)")
    print("=" * 60)

    n_identities = 50_000
    base_ts = 1716940800000
    day_ms = 86_400_000
    rng = random.Random(42)

    print(f"Generating synthetic dataset with {n_identities:,} identities...")
    gen_start = time.perf_counter()

    events = []
    for i in range(n_identities):
        arm = "control" if i < n_identities // 2 else "treatment"
        ident = f"user_{i}"
        exp_ts = base_ts + rng.randint(0, 3 * day_ms)
        platform = "desktop" if rng.random() < 0.5 else "mobile"
        plan = "free" if rng.random() < 0.7 else "pro"

        events.append({
            "environment_key": "Development",
            "event": "$flag_exposure",
            "feature_name": "checkout_button",
            "timestamp": str(exp_ts),
            "identifier": ident,
            "value": arm,
            "traits": json.dumps({"platform": platform, "plan": plan}),
            "metadata": "{}",
            "sdk_language": "python",
            "sdk_version": "6.3.0",
        })

        # 8% control, 10% treatment conversion
        conv_prob = 0.08 if arm == "control" else 0.10
        if rng.random() < conv_prob:
            conv_ts = exp_ts + rng.randint(1000, 3600_000)
            events.append({
                "environment_key": "Development",
                "event": "purchase",
                "feature_name": "",
                "timestamp": str(conv_ts),
                "identifier": ident,
                "value": "49.99",
                "traits": "{}",
                "metadata": "{}",
                "sdk_language": "python",
                "sdk_version": "6.3.0",
            })

    gen_time = time.perf_counter() - gen_start
    print(f"Generated {len(events):,} event rows in {gen_time:.2f}s.")

    # Write to temp CSV
    with tempfile.NamedTemporaryFile(suffix=".csv", mode="w", delete=False, newline="") as tf:
        fieldnames = [
            "environment_key", "event", "feature_name", "timestamp",
            "identifier", "value", "traits", "metadata", "sdk_language", "sdk_version"
        ]
        writer = csv.DictWriter(tf, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(events)
        temp_csv = tf.name

    try:
        # Measure analysis time
        print("Starting analysis on 50,000 identities across all 7 checks...")
        analysis_start = time.perf_counter()

        source = get_event_source(temp_csv)
        data = source.load_experiment_data(
            environment_key="Development",
            feature_name="checkout_button",
            primary_metric="purchase",
            guardrail_metrics=[],
            segment_keys=["platform", "plan"],
        )

        exp_cfg = ExperimentConfig(
            name="checkout_button",
            environment="Development",
            primary=PrimaryMetricConfig(event="purchase"),
            segments=["platform", "plan"],
            expected_split={"control": 0.5, "treatment": 0.5},
        )

        verdict_res = run_analysis_for_experiment(data, exp_cfg, [])
        analysis_time = time.perf_counter() - analysis_start

        print(f"\nBenchmark Result:")
        print(f"  Total Processed Identities: {n_identities:,}")
        print(f"  Total Event Rows Analyzed:  {len(events):,}")
        print(f"  Execution Time:             {analysis_time:.2f} seconds")
        print(f"  Target Threshold:           < 10.0 seconds")
        print(f"  Result Verdict:             {verdict_res.verdict.value} (Exit Code {verdict_res.exit_code})")

        assert analysis_time < 10.0, f"Analysis took {analysis_time:.2f}s, exceeding 10.0s threshold!"
        print(f"\n[PASS] Performance benchmark PASSED ({analysis_time:.2f}s < 10.0s)")

    finally:
        if os.path.exists(temp_csv):
            os.remove(temp_csv)


if __name__ == "__main__":
    benchmark_50k_identities()
