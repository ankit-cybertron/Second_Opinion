"""
Flagsmith Statistical Replica.
Exact reproduction of Flagsmith's Delta Method estimator from api/experimentation/stats.py.
Computes relative lift, delta method standard error, 95% interval, and chance to win.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import NormalDist

_STANDARD_NORMAL = NormalDist()
_Z_95 = 1.959963984540054


@dataclass(frozen=True)
class FlagsmithVariantStats:
    n: int
    sum: float
    sum_squares: float

    @property
    def mean(self) -> float:
        return self.sum / self.n if self.n > 0 else 0.0

    @property
    def variance(self) -> float:
        if self.n <= 1:
            return 0.0
        return max(0.0, (self.sum_squares - self.sum**2 / self.n) / (self.n - 1))


@dataclass(frozen=True)
class FlagsmithInference:
    lift: float
    ci_low: float
    ci_high: float
    chance_to_win: float


def flagsmith_compare_to_control(
    control: FlagsmithVariantStats,
    treatment: FlagsmithVariantStats,
) -> FlagsmithInference | None:
    """Exact Delta Method comparison from Flagsmith api/experimentation/stats.py."""
    if control.n < 2 or treatment.n < 2 or control.mean <= 0:
        return None

    lift = (treatment.mean - control.mean) / control.mean
    variance = treatment.variance / (
        treatment.n * control.mean**2
    ) + treatment.mean**2 * control.variance / (control.n * control.mean**4)
    standard_error = math.sqrt(variance)

    if standard_error == 0:
        certainty = 0.5 if lift == 0 else float(lift > 0)
        return FlagsmithInference(lift=lift, ci_low=lift, ci_high=lift, chance_to_win=certainty)

    return FlagsmithInference(
        lift=lift,
        ci_low=lift - _Z_95 * standard_error,
        ci_high=lift + _Z_95 * standard_error,
        chance_to_win=_STANDARD_NORMAL.cdf(lift / standard_error),
    )
