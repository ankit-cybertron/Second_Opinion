"""
Benchmark and Compare: Real Flagsmith Math/Results vs Second Opinion Verdicts
Runs across all 7 scenarios using canonical data and Flagsmith's exact Bayesian engine.
"""

from second_opinion.sim.generator import generate_scenario_events
from second_opinion.sources.csv_source import CSVEventSource
from second_opinion.cli import run_analysis_for_experiment
from second_opinion.config import ExperimentConfig, PrimaryMetricConfig, GuardrailConfig
from second_opinion.sim.scenarios import SCENARIO_CONFIGS

# Flagsmith exact statistics functions from api/experimentation/stats.py
from flagsmith_stats_reference import compare_to_control, VariantStats, srm_p_value

def run_benchmark():
    results = []

    print("=" * 80)
    print("SECOND OPINION vs FLAGSMITH EXPERIMENTATION COMPARISON")
    print("=" * 80)

    for scenario_name, sc_info in SCENARIO_CONFIGS.items():
        # 1. Load scenario events
        events = generate_scenario_events(scenario_name, seed=42)

        # Temporary CSV loader to get canonical ExperimentData
        import tempfile
        import csv

        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
            writer = csv.DictWriter(f, fieldnames=list(events[0].keys()))
            writer.writeheader()
            writer.writerows(events)
            tmp_path = f.name

        source = CSVEventSource(tmp_path)
        data = source.load_experiment_data(
            environment_key="Development",
            feature_name="checkout_button",
            primary_metric=sc_info["primary_metric"],
            guardrail_metrics=[g["event"] for g in sc_info.get("guardrails", [])],
            segment_keys=sc_info.get("segments", []),
        )

        # 2. Run Flagsmith Engine Math
        primary = sc_info["primary_metric"]
        ctrl_arm = data.arms.get("control")
        treat_arm = data.arms.get("treatment")

        fs_chance_win = None
        fs_lift = None
        fs_srm = None

        if ctrl_arm and treat_arm:
            ctrl_n = ctrl_arm.identity_count
            ctrl_conv = ctrl_arm.conversions.get(primary, 0)
            ctrl_stats = VariantStats(n=ctrl_n, sum=float(ctrl_conv), sum_squares=float(ctrl_conv))

            treat_n = treat_arm.identity_count
            treat_conv = treat_arm.conversions.get(primary, 0)
            treat_stats = VariantStats(n=treat_n, sum=float(treat_conv), sum_squares=float(treat_conv))

            inf = compare_to_control(ctrl_stats, treat_stats)
            if inf:
                fs_lift = inf.lift
                fs_chance_win = inf.chance_to_win

            # SRM in Flagsmith
            fs_srm = srm_p_value([ctrl_n, treat_n], [0.5, 0.5])

        # 3. Run Second Opinion
        guardrail_cfgs = [
            GuardrailConfig(
                event=g["event"],
                tolerance=g.get("tolerance", 0.10),
                direction=g.get("direction", "down"),
            )
            for g in sc_info.get("guardrails", [])
        ]

        exp_cfg = ExperimentConfig(
            name=scenario_name,
            environment="Development",
            primary=PrimaryMetricConfig(event=primary),
            guardrails=guardrail_cfgs,
            segments=sc_info.get("segments", []),
            expected_split={"control": 0.5, "treatment": 0.5},
            control_variant="control",
            min_arm_identities=50,
            min_arm_conversions=5,
            expected_loss_cap=0.001,
        )

        so_res = run_analysis_for_experiment(data, exp_cfg, [g.__dict__ for g in guardrail_cfgs])

        entry = {
            "scenario": scenario_name,
            "flagsmith_chance_to_win": f"{fs_chance_win * 100:.1f}%" if fs_chance_win is not None else "N/A",
            "flagsmith_lift": f"{fs_lift * 100:+.1f}%" if fs_lift is not None else "N/A",
            "flagsmith_srm_p": f"{fs_srm:.4e}" if fs_srm is not None else "N/A",
            "second_opinion_verdict": so_res.verdict.value,
            "second_opinion_exit_code": so_res.exit_code,
            "key_reason": so_res.reasons[0].message if so_res.reasons else "All checks passed",
        }
        results.append(entry)

        print(f"\nScenario: {scenario_name.upper()}")
        print(f"  Flagsmith Dashboard: Lift = {entry['flagsmith_lift']}, Chance to Win = {entry['flagsmith_chance_to_win']}, SRM p = {entry['flagsmith_srm_p']}")
        print(f"  Second Opinion:     Verdict = {entry['second_opinion_verdict']} (Exit {entry['second_opinion_exit_code']})")
        print(f"  Primary Reason:     {entry['key_reason']}")

    return results

if __name__ == "__main__":
    run_benchmark()
