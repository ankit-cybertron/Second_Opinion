"""
Golden tests asserting verdicts and exit codes across the seven planted-trap scenarios.
"""

import unittest
from second_opinion.sources import get_event_source
from second_opinion.config import ExperimentConfig, PrimaryMetricConfig
from second_opinion.cli import run_analysis_for_experiment
from second_opinion.sim.scenarios import SCENARIO_CONFIGS
from second_opinion.verdict import VerdictStatus


class TestGoldenScenarios(unittest.TestCase):
    SCENARIOS = [
        ("honest-win", VerdictStatus.SHIP, 0, None),
        ("srm", VerdictStatus.DONT_SHIP, 20, "C1"),
        ("hidden-harm", VerdictStatus.DONT_SHIP, 20, "C4"),
        ("novelty", VerdictStatus.DONT_SHIP, 20, "C5"),
        ("guardrail", VerdictStatus.DONT_SHIP, 20, "C3"),
        ("dirty-events", VerdictStatus.DONT_SHIP, 20, "C7"),
        ("peeking-aa", VerdictStatus.HOLD, 10, "C6"),
    ]

    def test_all_scenarios(self):
        for scenario_name, expected_verdict, expected_code, failing_check in self.SCENARIOS:
            with self.subTest(scenario=scenario_name):
                cfg_data = SCENARIO_CONFIGS[scenario_name]
                csv_file = f"fixtures/{scenario_name}.csv"
                source = get_event_source(csv_file)

                primary_m = cfg_data["primary_metric"]
                guardrails = cfg_data.get("guardrails", [])
                segments = cfg_data.get("segments", [])

                data = source.load_experiment_data(
                    environment_key="Development",
                    feature_name="checkout_button",
                    primary_metric=primary_m,
                    guardrail_metrics=[g["event"] for g in guardrails],
                    segment_keys=segments,
                )

                exp_cfg = ExperimentConfig(
                    name="checkout_button",
                    environment="Development",
                    primary=PrimaryMetricConfig(event=primary_m),
                    segments=segments,
                    expected_split=cfg_data.get("expected_split", {}),
                )

                result = run_analysis_for_experiment(data, exp_cfg, guardrails)

                self.assertEqual(
                    result.verdict, expected_verdict, f"Scenario {scenario_name} verdict mismatch"
                )
                self.assertEqual(
                    result.exit_code, expected_code, f"Scenario {scenario_name} exit code mismatch"
                )

                if failing_check:
                    failed_ids = [
                        r.check_id
                        for r in result.reasons
                        if r.severity in ("VETO", "BLOCKER", "INFO") and r.check_id == failing_check
                    ]
                    self.assertIn(
                        failing_check,
                        failed_ids,
                        f"Expected check {failing_check} to trigger in {scenario_name}",
                    )


if __name__ == "__main__":
    unittest.main()
