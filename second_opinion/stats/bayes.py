"""
Bayesian estimation for AB testing (Beta-Binomial model).
Recomputes chance to win, credible intervals, and calculates expected loss.
"""

from __future__ import annotations
import math
import random
from dataclasses import dataclass, field
from typing import Dict, Any, Tuple, Optional, List

from second_opinion.stats.math_utils import betainc

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    np = None  # type: ignore
    HAS_NUMPY = False


@dataclass
class BetaBinomialResult:
    variant: str
    control_variant: str
    control_rate: float
    variant_rate: float
    absolute_lift: float
    relative_lift: float
    chance_to_win: float  # P(variant > control)
    credible_interval_95: Tuple[float, float]  # relative lift 95% CI
    expected_loss: float  # E[max(control - variant, 0)]
    control_samples_summary: Dict[str, float] = field(default_factory=dict)
    variant_samples_summary: Dict[str, float] = field(default_factory=dict)


def sample_beta(alpha: float, beta: float, size: int, seed: Optional[int] = None) -> List[float]:
    """Sample from Beta(alpha, beta) distribution."""
    if HAS_NUMPY:
        rng = np.random.default_rng(seed)
        return rng.beta(alpha, beta, size=size).tolist()

    # Pure Python generator using gamma variates
    prng = random.Random(seed)
    samples = []
    for _ in range(size):
        ga = prng.gammavariate(alpha, 1.0)
        gb = prng.gammavariate(beta, 1.0)
        total = ga + gb
        samples.append(ga / total if total > 0 else 0.5)
    return samples


def analyze_beta_binomial(
    control_conversions: int,
    control_total: int,
    variant_conversions: int,
    variant_total: int,
    prior_alpha: float = 1.0,
    prior_beta: float = 1.0,
    n_samples: int = 100_000,
    seed: int = 42,
    variant_name: str = "treatment",
    control_name: str = "control",
) -> BetaBinomialResult:
    """
    Computes Bayesian statistics for two arms:
    - Control posterior ~ Beta(prior_alpha + x_c, prior_beta + n_c - x_c)
    - Variant posterior ~ Beta(prior_alpha + x_v, prior_beta + n_v - x_v)
    """
    a_ctrl = prior_alpha + control_conversions
    b_ctrl = prior_beta + (control_total - control_conversions)

    a_var = prior_alpha + variant_conversions
    b_var = prior_beta + (variant_total - variant_conversions)

    p_ctrl_mean = a_ctrl / (a_ctrl + b_ctrl)
    p_var_mean = a_var / (a_var + b_var)

    abs_lift = p_var_mean - p_ctrl_mean
    rel_lift = abs_lift / p_ctrl_mean if p_ctrl_mean > 0 else 0.0

    if HAS_NUMPY:
        rng = np.random.default_rng(seed)
        samples_ctrl = rng.beta(a_ctrl, b_ctrl, size=n_samples)
        samples_var = rng.beta(a_var, b_var, size=n_samples)

        wins = np.sum(samples_var > samples_ctrl)
        chance_to_win = float(wins / n_samples)

        # Expected loss of choosing variant B
        # Loss if choosing B is max(p_A - p_B, 0)
        loss = np.maximum(samples_ctrl - samples_var, 0.0)
        expected_loss = float(np.mean(loss))

        # Relative lift distribution
        safe_ctrl = np.where(samples_ctrl > 0, samples_ctrl, 1e-9)
        rel_samples = (samples_var - samples_ctrl) / safe_ctrl
        ci_lower = float(np.percentile(rel_samples, 2.5))
        ci_upper = float(np.percentile(rel_samples, 97.5))
    else:
        samples_ctrl = sample_beta(a_ctrl, b_ctrl, size=n_samples, seed=seed)
        samples_var = sample_beta(a_var, b_var, size=n_samples, seed=seed + 1)

        wins = 0
        total_loss = 0.0
        rel_diffs = []
        for p_c, p_v in zip(samples_ctrl, samples_var):
            if p_v > p_c:
                wins += 1
            if p_c > p_v:
                total_loss += (p_c - p_v)
            p_c_safe = p_c if p_c > 0 else 1e-9
            rel_diffs.append((p_v - p_c) / p_c_safe)

        chance_to_win = wins / n_samples
        expected_loss = total_loss / n_samples

        rel_diffs.sort()
        idx_lower = int(0.025 * n_samples)
        idx_upper = int(0.975 * n_samples)
        ci_lower = rel_diffs[idx_lower]
        ci_upper = rel_diffs[idx_upper]

    return BetaBinomialResult(
        variant=variant_name,
        control_variant=control_name,
        control_rate=p_ctrl_mean,
        variant_rate=p_var_mean,
        absolute_lift=abs_lift,
        relative_lift=rel_lift,
        chance_to_win=chance_to_win,
        credible_interval_95=(ci_lower, ci_upper),
        expected_loss=expected_loss,
        control_samples_summary={
            "posterior_alpha": a_ctrl,
            "posterior_beta": b_ctrl,
            "mean": p_ctrl_mean,
        },
        variant_samples_summary={
            "posterior_alpha": a_var,
            "posterior_beta": b_var,
            "mean": p_var_mean,
        },
    )


def prob_guardrail_exceeds_tolerance(
    control_conversions: int,
    control_total: int,
    variant_conversions: int,
    variant_total: int,
    tolerance: float = 0.10,
    direction: str = "down",  # "down" means lower is better, so increase > tolerance is harmful
    n_samples: int = 50_000,
    seed: int = 42,
) -> float:
    """
    Computes posterior probability that the variant worsens the guardrail beyond tolerance.
    If direction == 'down' (e.g. refunds, error rate), regression means variant > control * (1 + tolerance).
    If direction == 'up' (e.g. engagement, retention), regression means variant < control * (1 - tolerance).
    """
    a_ctrl = 1.0 + control_conversions
    b_ctrl = 1.0 + (control_total - control_conversions)
    a_var = 1.0 + variant_conversions
    b_var = 1.0 + (variant_total - variant_conversions)

    if HAS_NUMPY:
        rng = np.random.default_rng(seed)
        samples_ctrl = rng.beta(a_ctrl, b_ctrl, size=n_samples)
        samples_var = rng.beta(a_var, b_var, size=n_samples)

        if direction == "down":
            # harmful if variant rate is higher than control * (1 + tolerance)
            harmful = samples_var > (samples_ctrl * (1.0 + tolerance))
        else:
            # harmful if variant rate is lower than control * (1 - tolerance)
            harmful = samples_var < (samples_ctrl * (1.0 - tolerance))
        return float(np.mean(harmful))
    else:
        samples_ctrl = sample_beta(a_ctrl, b_ctrl, size=n_samples, seed=seed)
        samples_var = sample_beta(a_var, b_var, size=n_samples, seed=seed + 1)
        harmful_count = 0
        for sc, sv in zip(samples_ctrl, samples_var):
            if direction == "down":
                if sv > (sc * (1.0 + tolerance)):
                    harmful_count += 1
            else:
                if sv < (sc * (1.0 - tolerance)):
                    harmful_count += 1
        return harmful_count / n_samples
