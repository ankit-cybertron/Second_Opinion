"""
Read-only client for Flagsmith Management API.
Discovers experiments, variants, and fetches Flagsmith-reported dashboard stats for cross-validation.
"""

from __future__ import annotations
import os
import logging
from typing import Dict, List, Optional, Any

try:
    import httpx
    HAS_HTTPX = True
except ImportError:
    HAS_HTTPX = False

logger = logging.getLogger(__name__)


class FlagsmithClient:
    """Read-only client for Flagsmith API."""

    def __init__(self, api_url: str = "http://localhost:8000", api_key: Optional[str] = None):
        self.api_url = api_url.rstrip("/")
        self.api_key = api_key or os.environ.get("FLAGSMITH_API_KEY")

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def get_headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Token {self.api_key}"
        return headers

    def get_experiments(self) -> List[Dict[str, Any]]:
        """List active experiments across environments."""
        if not HAS_HTTPX or not self.api_key:
            return []
        try:
            with httpx.Client(timeout=5.0) as client:
                resp = client.get(
                    f"{self.api_url}/api/v1/features/",
                    headers=self.get_headers(),
                )
                if resp.status_code == 200:
                    data = resp.json()
                    results = data.get("results", data) if isinstance(data, dict) else data
                    # Filter features that have multivariate options / experiments
                    return [f for f in results if f.get("multivariate_options")]
        except Exception as e:
            logger.debug(f"Failed to fetch features from Flagsmith API: {e}")
        return []

    def get_experiment_results(self, feature_id: int, environment_key: str) -> Optional[Dict[str, Any]]:
        """Fetch Flagsmith's own computed experiment results for comparison."""
        if not HAS_HTTPX or not self.api_key:
            return None
        try:
            with httpx.Client(timeout=5.0) as client:
                url = f"{self.api_url}/api/v1/environments/{environment_key}/features/{feature_id}/results/"
                resp = client.get(url, headers=self.get_headers())
                if resp.status_code == 200:
                    return resp.json()
        except Exception as e:
            logger.debug(f"Failed to fetch experiment results from Flagsmith API: {e}")
        return None
