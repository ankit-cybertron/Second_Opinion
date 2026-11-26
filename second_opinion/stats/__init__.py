"""
Statistics kernel for Second Opinion.
"""

from second_opinion.stats.bayes import (
    BetaBinomialResult,
    analyze_beta_binomial,
    prob_guardrail_exceeds_tolerance,
)
from second_opinion.stats.freq import (
    TwoProportionResult,
    benjamini_hochberg,
    two_proportion_z_test,
    welch_t_test,
)
from second_opinion.stats.sequential import (
    SequentialResult,
    check_sequential_stopping,
    compute_msprt_likelihood_ratio,
)
from second_opinion.stats.srm import (
    SRMResult,
    check_contingency_independence,
    check_srm,
)

__all__ = [
    "BetaBinomialResult",
    "SRMResult",
    "SequentialResult",
    "TwoProportionResult",
    "analyze_beta_binomial",
    "benjamini_hochberg",
    "check_contingency_independence",
    "check_sequential_stopping",
    "check_srm",
    "compute_msprt_likelihood_ratio",
    "prob_guardrail_exceeds_tolerance",
    "two_proportion_z_test",
    "welch_t_test",
]
