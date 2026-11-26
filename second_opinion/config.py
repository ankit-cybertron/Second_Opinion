"""
Configuration schema and loader for second-opinion.yml.
"""

from __future__ import annotations
import os
try:
    import yaml
    HAS_YAML = True
except ImportError:
    yaml = None  # type: ignore
    HAS_YAML = False
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any


@dataclass
class GuardrailConfig:
    event: str
    aggregation: str = "occurrence"  # occurrence, sum, mean
    direction: str = "down"  # down (lower is better), up (higher is better)
    tolerance: float = 0.10


@dataclass
class PrimaryMetricConfig:
    event: str
    aggregation: str = "occurrence"
    direction: str = "up"


@dataclass
class ExperimentConfig:
    name: str
    environment: str = "Development"
    primary: PrimaryMetricConfig = field(default_factory=lambda: PrimaryMetricConfig(event="conversion"))
    guardrails: List[GuardrailConfig] = field(default_factory=list)
    segments: List[str] = field(default_factory=list)
    expected_split: Dict[str, float] = field(default_factory=dict)
    control_variant: Optional[str] = None
    min_arm_identities: int = 50
    min_arm_conversions: int = 5
    expected_loss_cap: float = 0.001


@dataclass
class FlagsmithAPIConfig:
    api_url: str = "http://localhost:8000"
    api_key_env: str = "FLAGSMITH_API_KEY"

    @property
    def api_key(self) -> Optional[str]:
        return os.environ.get(self.api_key_env)


@dataclass
class SecondOpinionConfig:
    source: str = "postgres://flagsmith:password@localhost:5432/flagsmith"
    flagsmith: FlagsmithAPIConfig = field(default_factory=FlagsmithAPIConfig)
    experiments: Dict[str, ExperimentConfig] = field(default_factory=dict)


def load_config(config_path: str = "second-opinion.yml") -> SecondOpinionConfig:
    """Load and parse second-opinion.yml configuration file."""
    if not os.path.exists(config_path):
        return SecondOpinionConfig()

    with open(config_path, "r", encoding="utf-8") as f:
        if HAS_YAML and yaml:
            data = yaml.safe_load(f) or {}
        else:
            # Simple fallback parser for basic key-value config
            import json
            content = f.read().strip()
            if content.startswith("{"):
                data = json.loads(content)
            else:
                data = {}

    source = data.get("source", "postgres://flagsmith:password@localhost:5432/flagsmith")

    # Flagsmith API
    fs_dict = data.get("flagsmith", {})
    fs_cfg = FlagsmithAPIConfig(
        api_url=fs_dict.get("api_url", "http://localhost:8000"),
        api_key_env=fs_dict.get("api_key_env", "FLAGSMITH_API_KEY"),
    )

    # Experiments
    exps: Dict[str, ExperimentConfig] = {}
    for name, exp_data in data.get("experiments", {}).items():
        prim_data = exp_data.get("primary", {})
        if isinstance(prim_data, str):
            prim_cfg = PrimaryMetricConfig(event=prim_data)
        else:
            prim_cfg = PrimaryMetricConfig(
                event=prim_data.get("event", "conversion"),
                aggregation=prim_data.get("aggregation", "occurrence"),
                direction=prim_data.get("direction", "up"),
            )

        guardrails = []
        for g in exp_data.get("guardrails", []):
            if isinstance(g, str):
                guardrails.append(GuardrailConfig(event=g))
            else:
                guardrails.append(
                    GuardrailConfig(
                        event=g.get("event", "guardrail"),
                        aggregation=g.get("aggregation", "occurrence"),
                        direction=g.get("direction", "down"),
                        tolerance=float(g.get("tolerance", 0.10)),
                    )
                )

        exps[name] = ExperimentConfig(
            name=name,
            environment=exp_data.get("environment", "Development"),
            primary=prim_cfg,
            guardrails=guardrails,
            segments=exp_data.get("segments", []),
            expected_split=exp_data.get("expected_split", {}),
            control_variant=exp_data.get("control_variant"),
            min_arm_identities=exp_data.get("min_arm_identities", 50),
            min_arm_conversions=exp_data.get("min_arm_conversions", 5),
            expected_loss_cap=float(exp_data.get("expected_loss_cap", 0.001)),
        )

    return SecondOpinionConfig(
        source=source,
        flagsmith=fs_cfg,
        experiments=exps,
    )
