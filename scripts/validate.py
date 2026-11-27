"""
Validation script (WP12 / Prompt A Requirement 3).
Simulates 2,000 A/A experiments and measures:
  (a) Naive 95% chance-to-win peeking false win rate over 14 daily looks.
  (b) mSPRT always-valid false alarm rate over 20 daily looks.
  (c) False SHIP rate of the full verdict engine over 2,000 A/A runs.
Saves measured results to docs/validation.json and prints summary.
"""

import json
import os
import random
import sys
import time

sys.path.insert(0, os.path.abspath("."))

from second_opinion.cli import run_analysis_for_experiment
from second_opinion.config import ExperimentConfig, PrimaryMetricConfig
from second_opinion.sources.base import ArmMetrics, EventQualityStats, ExperimentData
from second_opinion.stats.bayes import analyze_beta_binomial
from second_opinion.stats.sequential import compute_msprt_likelihood_ratio
from second_opinion.verdict import VerdictStatus


def run_validation(replicates=2000, seed=1337):
    print("=" * 65)
    print(f"RUNNING STATISTICAL VALIDATION ({replicates:,} Replicates)")
    print("=" * 65)

    rng = random.Random(seed)
    p_baseline = 0.08
    n_per_look = 500

    # (a) Naive 95% rule over 14 daily looks
    # At each look, check if chance_to_win >= 0.95
    print(f"(a) Simulating {replicates:,} A/A tests (14 daily looks, 500/arm/day)...")
    t0 = time.time()
    naive_false_wins = 0

    for rep in range(replicates):
        x_c = 0
        n_c = 0
        x_t = 0
        n_t = 0
        ever_crossed_naive = False

        for look in range(14):
            # Binomial random variates
            conv_c = sum(1 for _ in range(n_per_look) if rng.random() < p_baseline)
            conv_t = sum(1 for _ in range(n_per_look) if rng.random() < p_baseline)
            x_c += conv_c
            n_c += n_per_look
            x_t += conv_t
            n_t += n_per_look

            # Fast beta posterior comparison
            # With conjugate Beta(1,1), evaluate P(p_t > p_c)
            # Analytical or quick sampling
            b_res = analyze_beta_binomial(
                x_c, n_c, x_t, n_t, n_samples=2000, seed=rng.randint(0, 1000000)
            )
            if b_res.chance_to_win >= 0.95:
                ever_crossed_naive = True
                break  # Stopped early and shipped falsely!

        if ever_crossed_naive:
            naive_false_wins += 1

    naive_rate = naive_false_wins / replicates
    print(f"    Naive 95% Peeking False Win Rate: {naive_rate * 100:.2f}% ({naive_false_wins}/{replicates}) [elapsed: {time.time()-t0:.1f}s]")

    # (b) mSPRT always-valid false alarm rate over 20 daily looks
    print(f"(b) Simulating {replicates:,} A/A tests under mSPRT (20 daily looks)...")
    t0 = time.time()
    msprt_false_alarms = 0

    for rep in range(replicates):
        x_c = 0
        n_c = 0
        x_t = 0
        n_t = 0
        ever_crossed_msprt = False

        for look in range(20):
            conv_c = sum(1 for _ in range(n_per_look) if rng.random() < p_baseline)
            conv_t = sum(1 for _ in range(n_per_look) if rng.random() < p_baseline)
            x_c += conv_c
            n_c += n_per_look
            x_t += conv_t
            n_t += n_per_look

            lr = compute_msprt_likelihood_ratio(n_c, x_c, n_t, x_t)
            pval = min(1.0, 1.0 / lr) if lr > 0 else 1.0
            if pval <= 0.05:
                ever_crossed_msprt = True
                break

        if ever_crossed_msprt:
            msprt_false_alarms += 1

    msprt_rate = msprt_false_alarms / replicates
    print(f"    mSPRT Always-Valid False Alarm Rate: {msprt_rate * 100:.2f}% ({msprt_false_alarms}/{replicates}) [elapsed: {time.time()-t0:.1f}s]")

    # (c) False SHIP rate of the full verdict engine over 2,000 A/A runs
    print(f"(c) Evaluating full verdict engine over {replicates:,} A/A runs...")
    t0 = time.time()
    engine_false_ships = 0
    total_samples = 5000  # typical completed experiment

    for rep in range(replicates):
        x_c = sum(1 for _ in range(total_samples) if rng.random() < p_baseline)
        x_t = sum(1 for _ in range(total_samples) if rng.random() < p_baseline)

        arms = {
            "control": ArmMetrics(variant="control", identity_count=total_samples, conversions={"purchase": x_c}),
            "treatment": ArmMetrics(variant="treatment", identity_count=total_samples, conversions={"purchase": x_t}),
        }
        data = ExperimentData(
            feature_name="aa_test",
            environment_key="Development",
            variants=["control", "treatment"],
            arms=arms,
            identities={},
            quality_stats=EventQualityStats(total_events=2*total_samples, total_unique_identities=2*total_samples),
        )
        exp_cfg = ExperimentConfig(
            name="aa_test",
            environment="Development",
            primary=PrimaryMetricConfig(event="purchase"),
            expected_split={"control": 0.5, "treatment": 0.5},
        )
        res = run_analysis_for_experiment(data, exp_cfg, [])
        if res.verdict == VerdictStatus.SHIP:
            engine_false_ships += 1

    engine_false_ship_rate = engine_false_ships / replicates
    print(f"    Full Engine False SHIP Rate: {engine_false_ship_rate * 100:.2f}% ({engine_false_ships}/{replicates}) [elapsed: {time.time()-t0:.1f}s]")

    # (d) Statistical Power / True Positive Detection Rate (Part 1 Requirement 5)
    # 200 seeds each of:
    # 1) 8% -> 10% lift at 8,000 identities/arm
    # 2) 8% -> 11% lift at 5,000 identities/arm
    print("(d) Evaluating statistical power / true positive detection (200 seeds each)...")
    power_evals = [
        {"name": "8% -> 10% (8k/arm)", "n": 8000, "p_c": 0.08, "p_t": 0.10, "seeds": 200},
        {"name": "8% -> 11% (5k/arm)", "n": 5000, "p_c": 0.08, "p_t": 0.11, "seeds": 200},
    ]
    power_results = {}
    for p_cfg in power_evals:
        t0 = time.time()
        n_arm = p_cfg["n"]
        p_c = p_cfg["p_c"]
        p_t = p_cfg["p_t"]
        n_seeds = p_cfg["seeds"]
        ships = 0
        for s_idx in range(n_seeds):
            sim_rng = random.Random(seed + 10000 + s_idx)
            x_c = sum(1 for _ in range(n_arm) if sim_rng.random() < p_c)
            x_t = sum(1 for _ in range(n_arm) if sim_rng.random() < p_t)
            arms = {
                "control": ArmMetrics(variant="control", identity_count=n_arm, conversions={"purchase": x_c}),
                "treatment": ArmMetrics(variant="treatment", identity_count=n_arm, conversions={"purchase": x_t}),
            }
            data = ExperimentData(
                feature_name="power_test",
                environment_key="Development",
                variants=["control", "treatment"],
                arms=arms,
                identities={},
                quality_stats=EventQualityStats(total_events=2*n_arm, total_unique_identities=2*n_arm),
            )
            exp_cfg = ExperimentConfig(
                name="power_test",
                environment="Development",
                primary=PrimaryMetricConfig(event="purchase"),
                expected_split={"control": 0.5, "treatment": 0.5},
            )
            res = run_analysis_for_experiment(data, exp_cfg, [])
            if res.verdict == VerdictStatus.SHIP:
                ships += 1
        det_rate = ships / n_seeds
        power_results[p_cfg["name"]] = {
            "n_per_arm": n_arm,
            "control_rate": p_c,
            "treatment_rate": p_t,
            "seeds": n_seeds,
            "ships": ships,
            "detection_rate": det_rate,
            "detection_percent": round(det_rate * 100, 2),
            "elapsed_seconds": round(time.time() - t0, 2),
        }
        print(f"    Power [{p_cfg['name']}]: {det_rate * 100:.2f}% detection ({ships}/{n_seeds}) [elapsed: {time.time()-t0:.1f}s]")

    results = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
        "replicates": replicates,
        "parameters": {
            "p_baseline": p_baseline,
            "n_per_look": n_per_look,
            "naive_looks": 14,
            "msprt_looks": 20,
            "full_engine_sample_size": total_samples,
        },
        "measurements": {
            "naive_peeking_false_win_rate": naive_rate,
            "naive_peeking_false_win_percent": round(naive_rate * 100, 2),
            "msprt_always_valid_false_alarm_rate": msprt_rate,
            "msprt_always_valid_false_alarm_percent": round(msprt_rate * 100, 2),
            "full_engine_false_ship_rate": engine_false_ship_rate,
            "full_engine_false_ship_percent": round(engine_false_ship_rate * 100, 2),
            "power_detection": power_results,
        },
        "target_guarantees": {
            "msprt_target": "<= 5.0%",
            "full_engine_target": "<= 5.0%",
            "power_8k_target": ">= 80.0%",
        },
        "status": "PASSED" if (msprt_rate <= 0.05 and engine_false_ship_rate <= 0.05 and power_results["8% -> 10% (8k/arm)"]["detection_rate"] >= 0.80) else "FAILED",
    }

    os.makedirs("docs", exist_ok=True)
    out_path = "docs/validation.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print(f"\nSaved empirical validation results to {out_path}")
    print("=" * 65)
    return results


if __name__ == "__main__":
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    run_validation(replicates=reps)
