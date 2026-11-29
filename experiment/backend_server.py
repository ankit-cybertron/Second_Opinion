#!/usr/bin/env python3
"""
Second Opinion Backend Server for Experiment & Live Feature Flag Demos.
Connects the React Frontend (feature-flag-studio) to Second Opinion's Python Engine,
Flagsmith Replica math, and Golden Fixture Scenarios.
"""

from __future__ import annotations

import json
import logging
import os
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

# Ensure repository root is on sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from second_opinion.cli import run_analysis_for_experiment
from second_opinion.config import ExperimentConfig, PrimaryMetricConfig
from second_opinion.report import format_json_report
from second_opinion.sim.generator import write_scenario_csv
from second_opinion.sim.scenarios import SCENARIO_CONFIGS
from second_opinion.sources import get_event_source

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("second_opinion.backend")

# In-memory storage for live blog events emitted during interactive testing
LIVE_BLOG_EVENTS: list[dict[str, Any]] = []

BLOG_POSTS = [
    {
        "id": "1",
        "slug": "why-high-velocity-teams-need-release-gates",
        "title": "Why High-Velocity Engineering Teams Need Automated Release Gates",
        "category": "SYSTEMS ARCHITECTURE",
        "author": "Elena Rostova",
        "readTime": "6 min read",
        "date": "Nov 29, 2026",
        "views": "14.2k",
        "excerpt": "Flagsmith makes feature flags and experimentation effortless. But shipping whenever an aggregate metric card turns green can quietly crash mobile revenue.",
        "content": (
            "In modern microservice architectures, experimentation is essential. "
            "However, aggregate conversion metrics often conceal fatal regressions. "
            "When traffic is divided between control and treatment, changes in user mix "
            "can trigger Simpson's Paradox: overall conversion looks up +13.3%, while "
            "mobile devices experience a severe -16.2% collapse."
        ),
    },
    {
        "id": "2",
        "slug": "sample-ratio-mismatch-silent-killer",
        "title": "Sample Ratio Mismatch: The Silent Killer of A/B Experiments",
        "category": "DATA INTEGRITY",
        "author": "Marcus Vance",
        "readTime": "4 min read",
        "date": "Nov 27, 2026",
        "views": "8.9k",
        "excerpt": "If your 50/50 flag split quietly delivers 70/30 traffic, your statistical p-values are compromised. Here is how Second Opinion's chi-square gate halts deployment.",
        "content": (
            "A sample ratio mismatch (SRM) indicates that assignment mechanisms are biased. "
            "Whether due to CDN caching, redirect loops, or bot filtering discrepancies, "
            "failing to detect SRM turns every subsequent conversion calculation into noise."
        ),
    },
    {
        "id": "3",
        "slug": "sequential-testing-and-peeking-bias",
        "title": "Continuous Monitoring without the Peeking Penalty: mSPRT in Action",
        "category": "APPLIED STATISTICS",
        "author": "Sarah Jenkins",
        "readTime": "8 min read",
        "date": "Nov 24, 2026",
        "views": "19.5k",
        "excerpt": "Checking your Flagsmith experiment dashboard every morning inflates false positive rates to 19-20%. How mixture sequential probability ratio tests protect you.",
        "content": (
            "Traditional fixed-horizon t-tests require waiting until the exact predetermined sample size is reached. "
            "Peeking every day and stopping when p < 0.05 turns a 5% alpha into a 20% trap. "
            "By implementing mSPRT sequential boundaries, Second Opinion provides always-valid p-values."
        ),
    },
]


def run_scenario_evaluation(scenario_id: str) -> dict[str, Any]:
    """Execute Second Opinion's Python analysis on a scenario fixture."""
    if scenario_id not in SCENARIO_CONFIGS:
        raise ValueError(f"Unknown scenario: {scenario_id}. Available: {list(SCENARIO_CONFIGS.keys())}")

    sc_info = SCENARIO_CONFIGS[scenario_id]
    fixture_path = str(REPO_ROOT / f"fixtures/{scenario_id}.csv")
    if not os.path.exists(fixture_path):
        write_scenario_csv(scenario_id, fixture_path)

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

    exp_cfg = ExperimentConfig(
        name=feature_name,
        environment="Development",
        primary=PrimaryMetricConfig(event=primary_m),
        segments=segments,
        expected_split=sc_info.get("expected_split", {}),
    )

    verdict_res = run_analysis_for_experiment(data, exp_cfg, guardrails)
    report_json = json.loads(format_json_report(verdict_res))

    # Add scenario metadata for frontend
    total_ids = sum(a.identity_count for a in data.arms.values())
    report_json["scenario_id"] = scenario_id
    report_json["total_identities"] = total_ids
    return report_json


class ApiHandler(BaseHTTPRequestHandler):
    """CORS-enabled REST API handler for the Second Opinion frontend."""

    def _set_cors_headers(self, status: int = 200, content_type: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Content-Type", content_type)
        self.end_headers()

    def do_OPTIONS(self) -> None:
        self._set_cors_headers(HTTPStatus.NO_CONTENT)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            self._set_cors_headers()
            self.wfile.write(json.dumps({"status": "ok", "service": "Second Opinion Backend"}).encode())
            return

        if path == "/api/scenarios":
            self._set_cors_headers()
            data = []
            for sc_id in SCENARIO_CONFIGS:
                try:
                    res = run_scenario_evaluation(sc_id)
                    data.append(res)
                except Exception as e:
                    logger.error("Failed scenario %s: %s", sc_id, e)
            self.wfile.write(json.dumps(data, indent=2).encode())
            return

        if path.startswith("/api/scenario/"):
            sc_id = path.replace("/api/scenario/", "").strip()
            try:
                res = run_scenario_evaluation(sc_id)
                self._set_cors_headers()
                self.wfile.write(json.dumps(res, indent=2).encode())
            except Exception as e:
                self._set_cors_headers(HTTPStatus.BAD_REQUEST)
                self.wfile.write(json.dumps({"error": str(e)}).encode())
            return

        if path == "/api/blog/posts":
            self._set_cors_headers()
            self.wfile.write(json.dumps({
                "posts": BLOG_POSTS,
                "active_flag": "newsletter_cta",
                "variants": ["control", "variant_a", "variant_b"],
                "live_events_count": len(LIVE_BLOG_EVENTS),
            }).encode())
            return

        if path == "/api/blog/events":
            self._set_cors_headers()
            self.wfile.write(json.dumps(LIVE_BLOG_EVENTS[-50:]).encode())
            return

        self._set_cors_headers(HTTPStatus.NOT_FOUND)
        self.wfile.write(json.dumps({"error": "Endpoint not found"}).encode())

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"

        try:
            payload = json.loads(body)
        except Exception:
            payload = {}

        if path == "/api/simulate":
            scenario_id = payload.get("scenario", "honest-win")
            try:
                result = run_scenario_evaluation(scenario_id)
                self._set_cors_headers()
                self.wfile.write(json.dumps(result, indent=2).encode())
            except Exception as e:
                self._set_cors_headers(HTTPStatus.BAD_REQUEST)
                self.wfile.write(json.dumps({"error": str(e)}).encode())
            return

        if path == "/api/blog/event":
            event_name = payload.get("event", "$flag_exposure")
            variant = payload.get("variant", "control")
            platform = payload.get("platform", "desktop")
            identity = payload.get("identity", "anon-user")

            record = {
                "event": event_name,
                "variant": variant,
                "platform": platform,
                "identity": identity,
                "timestamp": payload.get("timestamp"),
            }
            LIVE_BLOG_EVENTS.append(record)
            logger.info("Logged live blog event: %s (%s, %s)", event_name, variant, platform)

            self._set_cors_headers(HTTPStatus.CREATED)
            self.wfile.write(json.dumps({
                "status": "recorded",
                "total_events": len(LIVE_BLOG_EVENTS),
                "event": record,
            }).encode())
            return

        self._set_cors_headers(HTTPStatus.NOT_FOUND)
        self.wfile.write(json.dumps({"error": "Endpoint not found"}).encode())


def run_server(port: int = 8787) -> None:
    server_address = ("127.0.0.1", port)
    httpd = ThreadingHTTPServer(server_address, ApiHandler)
    logger.info("Second Opinion API Server running on http://127.0.0.1:%d", port)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down server...")
        httpd.shutdown()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8787
    run_server(port)
