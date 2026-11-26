"""
Branch-Run Proxy and Traffic Replayer (WP15).
Enables A/B testing two Git branches locally before merging.
Routes requests across control (main branch) and treatment (feature branch),
measures latency and error rates, emits experiment events, and evaluates verdict.
"""

from __future__ import annotations
import time
import hashlib
import json
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError


@dataclass
class ProxyRequestRecord:
    identifier: str
    variant: str
    target_url: str
    status_code: int
    latency_ms: float
    error: Optional[str] = None


class BranchProxyRouter:
    """
    Deterministic identity bucketing and traffic router across two branch servers.
    """

    def __init__(
        self,
        feature_name: str = "branch_experiment",
        control_url: str = "http://localhost:8001",
        treatment_url: str = "http://localhost:8002",
        split_ratio: float = 0.5,
    ):
        self.feature_name = feature_name
        self.control_url = control_url.rstrip("/")
        self.treatment_url = treatment_url.rstrip("/")
        self.split_ratio = split_ratio
        self.records: List[ProxyRequestRecord] = []

    def bucket_identity(self, identifier: str) -> str:
        """Deterministically bucket an identifier into 'control' or 'treatment'."""
        h = hashlib.sha256(f"{self.feature_name}:{identifier}".encode("utf-8")).hexdigest()
        norm = int(h[:8], 16) / 0xFFFFFFFF
        return "control" if norm < self.split_ratio else "treatment"

    def route_request(self, identifier: str, path: str = "/", method: str = "GET", headers: Optional[Dict[str, str]] = None) -> ProxyRequestRecord:
        """Route request to target branch and record exposure and performance metrics."""
        variant = self.bucket_identity(identifier)
        base_url = self.control_url if variant == "control" else self.treatment_url
        target = f"{base_url}{path}"

        start_time = time.perf_counter()
        status_code = 200
        err_msg = None

        try:
            req = Request(target, method=method, headers=headers or {})
            with urlopen(req, timeout=2.0) as resp:
                status_code = resp.status
        except HTTPError as e:
            status_code = e.code
            err_msg = str(e)
        except Exception as e:
            status_code = 502
            err_msg = str(e)

        latency = (time.perf_counter() - start_time) * 1000.0

        rec = ProxyRequestRecord(
            identifier=identifier,
            variant=variant,
            target_url=target,
            status_code=status_code,
            latency_ms=latency,
            error=err_msg,
        )
        self.records.append(rec)
        return rec

    def export_events(self) -> List[Dict[str, str]]:
        """Converts routed traffic into Flagsmith-compatible event rows."""
        events: List[Dict[str, str]] = []
        base_ts = int(time.time() * 1000)

        for i, rec in enumerate(self.records):
            ts = base_ts + i * 50
            # Exposure event
            events.append({
                "environment_key": "Development",
                "event": "$flag_exposure",
                "feature_name": self.feature_name,
                "timestamp": str(ts),
                "identifier": rec.identifier,
                "value": rec.variant,
                "traits": json.dumps({"branch": "main" if rec.variant == "control" else "feature"}),
                "metadata": json.dumps({"status": rec.status_code}),
                "sdk_language": "python",
                "sdk_version": "6.3.0",
            })

            # Metric: http_success or http_error
            if rec.status_code < 400:
                events.append({
                    "environment_key": "Development",
                    "event": "http_success",
                    "feature_name": "",
                    "timestamp": str(ts + 5),
                    "identifier": rec.identifier,
                    "value": "1",
                    "traits": "{}",
                    "metadata": "{}",
                    "sdk_language": "python",
                    "sdk_version": "6.3.0",
                })
            else:
                events.append({
                    "environment_key": "Development",
                    "event": "http_error",
                    "feature_name": "",
                    "timestamp": str(ts + 5),
                    "identifier": rec.identifier,
                    "value": "1",
                    "traits": "{}",
                    "metadata": "{}",
                    "sdk_language": "python",
                    "sdk_version": "6.3.0",
                })

        return events
