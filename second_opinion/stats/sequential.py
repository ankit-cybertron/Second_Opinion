"""
Sequential analysis and always-valid inference (mSPRT).
Protects against false positives caused by continuous monitoring and peeking.
Based on Johari, Pekelis & Walsh (2017).
"""

from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Optional, List, Tuple


@dataclass
class SequentialResult:
    always_valid_p_value: float
    likelihood_ratio: float
    is_safe_to_stop: bool
    expected_loss: float
    loss_threshold: float
    alpha: float
    message: str


def compute_msprt_likelihood_ratio(
    n_control: int,
    x_control: int,
    n_variant: int,
    x_variant: int,
    tau_squared: Optional[float] = None,
) -> float:
    """
    Computes the mixture sequential probability ratio Lambda_n for two proportions.
    """
    if n_control <= 0 or n_variant <= 0:
        return 1.0

    p_ctrl = x_control / n_control
    p_var = x_variant / n_variant
    delta_hat = p_var - p_ctrl

    # Effective sample size per arm (harmonic mean equivalent for balanced comparison)
    n_eff = 2.0 / (1.0 / n_control + 1.0 / n_variant)

    # Pooled conversion rate
    p_pooled = (x_control + x_variant) / (n_control + n_variant)
    sigma_sq = p_pooled * (1.0 - p_pooled)

    if sigma_sq <= 1e-9:
        return 1.0

    # Prior variance for true effect delta: default to (0.2 * baseline)^2
    if tau_squared is None or tau_squared <= 0:
        baseline = max(p_pooled, 0.01)
        tau_squared = (0.2 * baseline) ** 2

    # Lambda_n formula:
    # 2*sigma^2 / (2*sigma^2 + n*tau^2)
    denom_v = 2.0 * sigma_sq + n_eff * tau_squared
    if denom_v <= 0:
        return 1.0

    prefactor = math.sqrt(2.0 * sigma_sq / denom_v)
    exponent = ( (n_eff ** 2) * tau_squared * (delta_hat ** 2) ) / ( 4.0 * sigma_sq * denom_v )

    # Guard against overflow in exp
    if exponent > 700:
        return float("inf")

    lambda_n = prefactor * math.exp(exponent)
    return lambda_n


def check_sequential_stopping(
    n_control: int,
    x_control: int,
    n_variant: int,
    x_variant: int,
    expected_loss: float,
    loss_threshold: float = 0.001,  # 0.1 percentage point
    alpha: float = 0.05,
    tau_squared: Optional[float] = None,
    history_lambdas: Optional[List[float]] = None,
) -> SequentialResult:
    """
    Evaluates whether the experiment has collected enough evidence to safely stop.
    Rule:
      1. Always-valid p-value <= alpha (mSPRT)
      2. Expected loss <= loss_threshold
    """
    current_lambda = compute_msprt_likelihood_ratio(
        n_control, x_control, n_variant, x_variant, tau_squared=tau_squared
    )

    all_lambdas = (history_lambdas or []) + [current_lambda]
    max_lambda = max(all_lambdas) if all_lambdas else 1.0

    if max_lambda <= 0:
        p_val = 1.0
    else:
        p_val = min(1.0, 1.0 / max_lambda)

    # Safe to stop if evidence is conclusive (always valid p <= alpha) and risk is low
    loss_ok = expected_loss <= loss_threshold
    p_ok = p_val <= alpha
    is_safe = p_ok and loss_ok

    if is_safe:
        msg = f"Safe to stop: always-valid p={p_val:.4f} <= {alpha} and expected loss {expected_loss:.4f} <= {loss_threshold}."
    elif not p_ok and not loss_ok:
        msg = f"Not safe to stop: always-valid p={p_val:.4f} > {alpha} and expected loss {expected_loss:.4f} > {loss_threshold}."
    elif not p_ok:
        msg = f"Not safe to stop: always-valid p={p_val:.4f} > {alpha} (needs more sample size under peeking)."
    else:
        msg = f"Not safe to stop: expected loss {expected_loss:.4f} > {loss_threshold} (decision risk too high)."

    return SequentialResult(
        always_valid_p_value=p_val,
        likelihood_ratio=current_lambda,
        is_safe_to_stop=is_safe,
        expected_loss=expected_loss,
        loss_threshold=loss_threshold,
        alpha=alpha,
        message=msg,
    )
