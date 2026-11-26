"""
Unit tests for the seven individual checks (C1 to C7).
"""

import unittest

from second_opinion.checks import (
    check_event_quality,
    check_guardrails,
    check_primary_effect,
    check_sample_ratio,
)
from second_opinion.sources.base import ArmMetrics, EventQualityStats, ExperimentData


class TestChecks(unittest.TestCase):
    def _make_dummy_data(self, ctrl_n=1000, trt_n=1000, ctrl_conv=80, trt_conv=100):
        arms = {
            "control": ArmMetrics(variant="control", identity_count=ctrl_n, conversions={"purchase": ctrl_conv}),
            "treatment": ArmMetrics(variant="treatment", identity_count=trt_n, conversions={"purchase": trt_conv}),
        }
        return ExperimentData(
            feature_name="checkout_button",
            environment_key="Development",
            variants=["control", "treatment"],
            arms=arms,
            identities={},
            quality_stats=EventQualityStats(total_events=ctrl_n + trt_n, total_unique_identities=ctrl_n + trt_n),
        )

    def test_c1_srm(self):
        d_pass = self._make_dummy_data(1000, 1000)
        c1 = check_sample_ratio(d_pass)
        self.assertEqual(c1.status, "PASS")

        d_fail = self._make_dummy_data(1500, 500)
        c1_fail = check_sample_ratio(d_fail)
        self.assertEqual(c1_fail.status, "BLOCKER")

    def test_c2_primary(self):
        d_win = self._make_dummy_data(5000, 5000, 400, 500)
        c2 = check_primary_effect(d_win, "purchase")
        self.assertEqual(c2.status, "PASS")

        d_worse = self._make_dummy_data(5000, 5000, 500, 300)
        c2_worse = check_primary_effect(d_worse, "purchase")
        self.assertEqual(c2_worse.status, "VETO")

    def test_c3_guardrails(self):
        data = self._make_dummy_data(3000, 3000)
        data.arms["control"].conversions["refund_requested"] = 60
        data.arms["treatment"].conversions["refund_requested"] = 90

        c3 = check_guardrails(
            data,
            guardrail_configs=[{"event": "refund_requested", "tolerance": 0.10, "direction": "down"}],
        )
        self.assertEqual(c3.status, "VETO")

    def test_c7_event_quality(self):
        data = self._make_dummy_data(1000, 1000)
        data.quality_stats.case_whitespace_anomalies = [
            {"found_event": "Purchase", "matched_metric": "purchase", "distance": 1}
        ]
        c7 = check_event_quality(data)
        self.assertEqual(c7.status, "BLOCKER")


if __name__ == "__main__":
    unittest.main()
