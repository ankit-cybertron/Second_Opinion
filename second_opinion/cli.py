"""
Command Line Interface (CLI) for Second Opinion ('so').
Provides commands:
  - so analyze <feature> [--all] [--format json|md|html|text] [--demo <scenario>]
  - so init
  - so inspect
  - so report
  - so sim [run|all]
  - so calibrate
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys
import tempfile
from typing import Any

from second_opinion.checks import (
    check_event_quality,
    check_guardrails,
    check_novelty_decay,
    check_primary_effect,
    check_sample_ratio,
    check_segments,
    check_sequential_validity,
)
from second_opinion.config import ExperimentConfig, load_config
from second_opinion.report import (
    format_cli_card,
    format_html_report,
    format_json_report,
    format_markdown_report,
)
from second_opinion.sim.generator import write_scenario_csv
from second_opinion.sim.scenarios import SCENARIO_CONFIGS
from second_opinion.sources import ExperimentData, get_event_source
from second_opinion.verdict import VerdictResult, evaluate_verdict


def run_analysis_for_experiment(
    data: ExperimentData,
    exp_cfg: ExperimentConfig,
    guardrail_cfgs: list[dict[str, Any]],
) -> VerdictResult:
    """Executes the seven checks on ExperimentData and evaluates the final verdict."""
    checks = []

    # C1: Sample ratio mismatch
    c1 = check_sample_ratio(data, expected_split=exp_cfg.expected_split or None)
    checks.append(c1)

    # C2: Primary effect
    c2 = check_primary_effect(
        data,
        primary_metric=exp_cfg.primary.event,
        control_variant=exp_cfg.control_variant,
        expected_loss_cap=exp_cfg.expected_loss_cap,
    )
    checks.append(c2)

    # C3: Guardrails
    c3 = check_guardrails(
        data,
        guardrail_configs=guardrail_cfgs,
        control_variant=exp_cfg.control_variant,
    )
    checks.append(c3)

    # C4: Segments & Subgroups
    c4 = check_segments(
        data,
        primary_metric=exp_cfg.primary.event,
        segment_keys=exp_cfg.segments,
        control_variant=exp_cfg.control_variant,
    )
    checks.append(c4)

    # C5: Novelty decay
    c5 = check_novelty_decay(
        data,
        primary_metric=exp_cfg.primary.event,
        control_variant=exp_cfg.control_variant,
    )
    checks.append(c5)

    # C6: Sequential stopping
    c6 = check_sequential_validity(
        data,
        primary_metric=exp_cfg.primary.event,
        control_variant=exp_cfg.control_variant,
        expected_loss_cap=exp_cfg.expected_loss_cap,
    )
    checks.append(c6)

    # C7: Event data quality
    c7 = check_event_quality(data, primary_metric=exp_cfg.primary.event)
    checks.append(c7)

    # Evaluate final verdict
    verdict_res = evaluate_verdict(
        data=data,
        checks=checks,
        min_arm_identities=exp_cfg.min_arm_identities,
        min_arm_conversions=exp_cfg.min_arm_conversions,
        primary_metric=exp_cfg.primary.event,
    )

    return verdict_res


def handle_analyze(args: argparse.Namespace) -> int:
    """Handle `so analyze` subcommand."""
    # Check for --demo mode
    if args.demo:
        scenario = args.demo
        if scenario not in SCENARIO_CONFIGS:
            print(f"Error: Unknown demo scenario '{scenario}'. Available: {list(SCENARIO_CONFIGS.keys())}", file=sys.stderr)
            return 2

        sc_info = SCENARIO_CONFIGS[scenario]
        local_fixture = Path("fixtures") / f"{scenario}.csv"
        if local_fixture.exists():
            fixture_path = str(local_fixture)
        else:
            cache_dir = Path(tempfile.gettempdir()) / "second_opinion"
            cache_dir.mkdir(parents=True, exist_ok=True)
            fixture_path = str(cache_dir / f"{scenario}.csv")
            if not os.path.exists(fixture_path):
                write_scenario_csv(scenario, fixture_path)

        source = get_event_source(fixture_path)
        feature_name = "checkout_button"
        primary_m = sc_info["primary_metric"]
        guardrails = sc_info.get("guardrails", [])
        segments = sc_info.get("segments", [])

        data = source.load_experiment_data(
            environment_key="Development",
            feature_name=feature_name,
            primary_metric=primary_m,
            guardrail_metrics=[g["event"] for g in guardrails],
            segment_keys=segments,
        )

        from second_opinion.config import PrimaryMetricConfig
        exp_cfg = ExperimentConfig(
            name=feature_name,
            environment="Development",
            primary=PrimaryMetricConfig(event=primary_m),
            segments=segments,
            expected_split=sc_info.get("expected_split", {}),
        )

        verdict_res = run_analysis_for_experiment(data, exp_cfg, guardrails)

        # Output formatting
        output_format = args.format.lower()
        if output_format == "json":
            out_str = format_json_report(verdict_res)
        elif output_format in ("md", "markdown"):
            out_str = format_markdown_report(verdict_res)
        elif output_format == "html":
            out_str = format_html_report(verdict_res)
        else:
            total_ids = sum(a.identity_count for a in data.arms.values())
            out_str = format_cli_card(verdict_res, total_identities=total_ids)

        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(out_str)
            print(f"Report written to {args.output}")
        else:
            print(out_str)

        return verdict_res.exit_code

    # Standard mode reading from config file
    cfg = load_config(args.config)
    source = get_event_source(cfg.source)

    features_to_analyze = []
    if args.all:
        features_to_analyze = list(cfg.experiments.keys())
        if not features_to_analyze:
            print(f"No experiments configured in {args.config}", file=sys.stderr)
            return 2
    elif args.feature:
        features_to_analyze = [args.feature]
    else:
        print("Error: Specify a feature name or use --all or --demo <scenario>", file=sys.stderr)
        return 2

    max_exit_code = 0
    for feat in features_to_analyze:
        exp_cfg = cfg.experiments.get(feat)
        if not exp_cfg:
            exp_cfg = ExperimentConfig(name=feat)

        g_cfgs = [
            {"event": g.event, "tolerance": g.tolerance, "direction": g.direction}
            for g in exp_cfg.guardrails
        ]

        data = source.load_experiment_data(
            environment_key=exp_cfg.environment,
            feature_name=feat,
            primary_metric=exp_cfg.primary.event,
            guardrail_metrics=[g.event for g in exp_cfg.guardrails],
            segment_keys=exp_cfg.segments,
        )

        verdict_res = run_analysis_for_experiment(data, exp_cfg, g_cfgs)
        max_exit_code = max(max_exit_code, verdict_res.exit_code)

        output_format = args.format.lower()
        if output_format == "json":
            out_str = format_json_report(verdict_res)
        elif output_format in ("md", "markdown"):
            out_str = format_markdown_report(verdict_res)
        elif output_format == "html":
            out_str = format_html_report(verdict_res)
        else:
            total_ids = sum(a.identity_count for a in data.arms.values())
            out_str = format_cli_card(verdict_res, total_identities=total_ids)

        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(out_str)
            print(f"Report written to {args.output}")
        else:
            print(out_str)

    return max_exit_code


def handle_init(args: argparse.Namespace) -> int:
    """Handle `so init`."""
    target_path = args.output or "second-opinion.yml"
    if os.path.exists(target_path) and not args.force:
        print(f"File {target_path} already exists. Use --force to overwrite.", file=sys.stderr)
        return 1

    content = """# Second Opinion Configuration
source: postgres://flagsmith:password@localhost:5432/flagsmith

flagsmith:
  api_url: http://localhost:8000
  api_key_env: FLAGSMITH_API_KEY

experiments:
  checkout_button:
    environment: Development
    primary:
      event: purchase
      aggregation: occurrence
      direction: up
    guardrails:
      - event: refund_requested
        aggregation: occurrence
        direction: down
        tolerance: 0.10
    segments:
      - platform
      - plan
    expected_split:
      control: 0.5
      treatment: 0.5
    min_arm_identities: 50
    min_arm_conversions: 5
    expected_loss_cap: 0.001
"""
    with open(target_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Created starter configuration at {target_path}")
    return 0


def handle_inspect(args: argparse.Namespace) -> int:
    """Handle `so inspect`."""
    cfg = load_config(args.config)
    print("\033[1mSecond Opinion Source Inspector\033[0m")
    print(f"Configured Source: {cfg.source}")
    print(f"Flagsmith API:    {cfg.flagsmith.api_url}")
    print(f"Configured Experiments: {list(cfg.experiments.keys())}")
    return 0


def handle_sim(args: argparse.Namespace) -> int:
    """Handle `so sim`."""
    if args.action == "all":
        os.makedirs("fixtures", exist_ok=True)
        for sc in SCENARIO_CONFIGS.keys():
            out_path = f"fixtures/{sc}.csv"
            write_scenario_csv(sc, out_path)
            print(f"Generated fixture for '{sc}' -> {out_path}")
        return 0
    elif args.action == "run":
        if not args.scenario:
            print("Specify scenario name: 'so sim run <scenario>'", file=sys.stderr)
            return 2
        sc = args.scenario
        if sc not in SCENARIO_CONFIGS:
            print(f"Unknown scenario '{sc}'. Available: {list(SCENARIO_CONFIGS.keys())}", file=sys.stderr)
            return 2
        out_path = f"fixtures/{sc}.csv"
        write_scenario_csv(sc, out_path)
        print(f"Generated fixture for '{sc}' -> {out_path}")
        return 0
    else:
        print("Usage: so sim [run <scenario> | all]", file=sys.stderr)
        return 2


def handle_calibrate(args: argparse.Namespace) -> int:
    """Handle `so calibrate`: Monte Carlo false positive rate verification."""
    import random

    from second_opinion.stats.bayes import analyze_beta_binomial
    from second_opinion.stats.sequential import compute_msprt_likelihood_ratio

    n_replicates = args.replicates
    looks = 14
    n_per_look = 500
    p_null = 0.08
    alpha = 0.05

    print(f"\033[1mRunning A/A Calibration Lab ({n_replicates:,} simulated A/A experiments)...\033[0m")
    false_ship_count = 0
    peeking_alarm_count = 0

    rng = random.Random(1337)

    for _ in range(n_replicates):
        x_ctrl = 0
        n_ctrl = 0
        x_trt = 0
        n_trt = 0
        ever_crossed_naive = False

        for _ in range(looks):
            conv_c = sum(1 for _ in range(n_per_look) if rng.random() < p_null)
            conv_t = sum(1 for _ in range(n_per_look) if rng.random() < p_null)
            x_ctrl += conv_c
            n_ctrl += n_per_look
            x_trt += conv_t
            n_trt += n_per_look

            # Naive Bayesian look
            if x_trt > x_ctrl:
                b_res = analyze_beta_binomial(x_ctrl, n_ctrl, x_trt, n_trt, n_samples=1000, seed=rng.randint(0, 1000000))
                if b_res.chance_to_win >= 0.95:
                    ever_crossed_naive = True
                    break

        if ever_crossed_naive:
            peeking_alarm_count += 1

        # Check sequential mSPRT safe stopping over 20 daily looks
        x_c_seq = 0
        n_c_seq = 0
        x_t_seq = 0
        n_t_seq = 0
        ever_crossed_msprt = False
        for _ in range(20):
            conv_c = sum(1 for _ in range(n_per_look) if rng.random() < p_null)
            conv_t = sum(1 for _ in range(n_per_look) if rng.random() < p_null)
            x_c_seq += conv_c
            n_c_seq += n_per_look
            x_t_seq += conv_t
            n_t_seq += n_per_look

            lr = compute_msprt_likelihood_ratio(n_c_seq, x_c_seq, n_t_seq, x_t_seq)
            m_pval = min(1.0, 1.0 / lr) if lr > 0 else 1.0
            if m_pval <= alpha:
                ever_crossed_msprt = True
                break

        if ever_crossed_msprt:
            false_ship_count += 1

    naive_rate = peeking_alarm_count / n_replicates
    sequential_rate = false_ship_count / n_replicates

    print(f"Results across {n_replicates:,} A/A replicates (14 daily looks, 8% base rate):")
    print(f"  Naive peeking false positive rate:   {naive_rate*100:.2f}% (Inflation without sequential control)")
    print(f"  Second Opinion mSPRT false positive: {sequential_rate*100:.2f}% (Guaranteed <= {alpha*100:.0f}%)")
    return 0


def handle_branch_run(args: argparse.Namespace) -> int:
    """Handle `so branch-run` (WP15): Local branch A/B testing."""
    import csv
    import tempfile

    from second_opinion.sim.proxy import BranchProxyRouter

    print("\033[1mStarting Branch-Run A/B Router (WP15)...\033[0m")
    print(f"  Control Build (main):        {args.control_url}")
    print(f"  Treatment Build (branch):    {args.treatment_url}")
    print(f"  Replaying {args.requests} user requests...")

    router = BranchProxyRouter(
        feature_name="branch_experiment",
        control_url=args.control_url,
        treatment_url=args.treatment_url,
    )

    if args.simulate:
        import random
        rng = random.Random(42)
        # In-process simulation of two branches
        for i in range(args.requests):
            ident = f"user_{i}"
            variant = router.bucket_identity(ident)
            # Control has 2% error rate, Treatment has 1% error rate
            err_rate = 0.02 if variant == "control" else 0.01
            status = 500 if rng.random() < err_rate else 200
            latency = rng.uniform(15, 35) if variant == "control" else rng.uniform(12, 28)
            from second_opinion.sim.proxy import ProxyRequestRecord
            router.records.append(
                ProxyRequestRecord(
                    identifier=ident,
                    variant=variant,
                    target_url=f"simulated://{variant}",
                    status_code=status,
                    latency_ms=latency,
                )
            )
    else:
        for i in range(args.requests):
            ident = f"req_user_{i}"
            router.route_request(ident, path="/health")

    events = router.export_events()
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
        source = get_event_source(temp_csv)
        data = source.load_experiment_data(
            environment_key="Development",
            feature_name="branch_experiment",
            primary_metric="http_success",
            guardrail_metrics=["http_error"],
        )
        from second_opinion.config import PrimaryMetricConfig
        exp_cfg = ExperimentConfig(
            name="branch_experiment",
            environment="Development",
            primary=PrimaryMetricConfig(event="http_success"),
            guardrails=[],
            expected_split={"control": 0.5, "treatment": 0.5},
        )
        verdict_res = run_analysis_for_experiment(data, exp_cfg, [{"event": "http_error", "tolerance": 0.10, "direction": "down"}])
        total_ids = sum(a.identity_count for a in data.arms.values())
        print()
        print(format_cli_card(verdict_res, total_identities=total_ids))
        return verdict_res.exit_code
    finally:
        if os.path.exists(temp_csv):
            os.remove(temp_csv)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="so",
        description="Second Opinion: A read-only trust layer and deploy gate for Flagsmith experimentation.",
    )
    subparsers = parser.add_subparsers(dest="subcommand", help="Available subcommands")

    # analyze
    parser_analyze = subparsers.add_parser("analyze", help="Analyze experiment data and produce a verdict")
    parser_analyze.add_argument("feature", nargs="?", default="", help="Feature name to analyze")
    parser_analyze.add_argument("--all", action="store_true", help="Analyze all configured experiments")
    parser_analyze.add_argument("--demo", type=str, help="Run against a built-in demo scenario fixture (e.g. hidden-harm)")
    parser_analyze.add_argument("--config", default="second-opinion.yml", help="Path to second-opinion.yml")
    parser_analyze.add_argument("--format", default="text", choices=["text", "json", "md", "html"], help="Output format")
    parser_analyze.add_argument("--output", "-o", help="Write report to output file")

    # report
    parser_report = subparsers.add_parser("report", help="Render HTML report")
    parser_report.add_argument("feature", nargs="?", default="", help="Feature name to analyze")
    parser_report.add_argument("--demo", type=str, default="hidden-harm", help="Demo scenario to render")
    parser_report.add_argument("--output", "-o", default="report.html", help="Output HTML file path")
    parser_report.add_argument("--config", default="second-opinion.yml", help="Path to second-opinion.yml")

    # init
    parser_init = subparsers.add_parser("init", help="Create starter second-opinion.yml")
    parser_init.add_argument("--output", "-o", default="second-opinion.yml", help="Output file path")
    parser_init.add_argument("--force", "-f", action="store_true", help="Overwrite existing configuration")

    # inspect
    parser_inspect = subparsers.add_parser("inspect", help="Inspect connected event sources")
    parser_inspect.add_argument("--config", default="second-opinion.yml", help="Path to second-opinion.yml")

    # sim
    parser_sim = subparsers.add_parser("sim", help="Traffic simulator and demo scenario tools")
    parser_sim.add_argument("action", choices=["run", "all"], help="Simulation action")
    parser_sim.add_argument("scenario", nargs="?", default="", help="Scenario name (for run)")

    # calibrate
    parser_calib = subparsers.add_parser("calibrate", help="Offline A/A calibration lab verifying false positive rates")
    parser_calib.add_argument("--replicates", type=int, default=200, help="Number of Monte Carlo A/A replicates")

    # branch-run (WP15)
    parser_branch = subparsers.add_parser("branch-run", help="Run local A/B experiment across two Git branches (main vs feature)")
    parser_branch.add_argument("--control-url", default="http://localhost:8001", help="Control branch server URL (main)")
    parser_branch.add_argument("--treatment-url", default="http://localhost:8002", help="Treatment branch server URL (feature)")
    parser_branch.add_argument("--requests", type=int, default=500, help="Number of requests to route")
    parser_branch.add_argument("--simulate", action="store_true", help="Simulate traffic in-process without live servers")

    args = parser.parse_args()

    if not args.subcommand:
        parser.print_help()
        sys.exit(0)

    if args.subcommand == "analyze":
        code = handle_analyze(args)
        sys.exit(code)
    elif args.subcommand == "report":
        # Force format=html
        args.format = "html"
        code = handle_analyze(args)
        sys.exit(code)
    elif args.subcommand == "init":
        sys.exit(handle_init(args))
    elif args.subcommand == "inspect":
        sys.exit(handle_inspect(args))
    elif args.subcommand == "sim":
        sys.exit(handle_sim(args))
    elif args.subcommand == "calibrate":
        sys.exit(handle_calibrate(args))
    elif args.subcommand == "branch-run":
        sys.exit(handle_branch_run(args))
    else:
        parser.print_help()
        sys.exit(0)


if __name__ == "__main__":
    main()
