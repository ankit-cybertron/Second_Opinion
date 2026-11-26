"""
Statistics kernel for Second Opinion.
"""

from second_opinion.stats.srm import check_srm, check_contingency_independence, SRMResult
from second_opinion.stats.bayes import (
    analyze_beta_binomial,
    prob_guardrail_exceeds_tolerance,
    BetaBinomialResult,
)
from second_opinion.stats.freq import (
    two_proportion_z_test,
    benjamini_hochberg,
    welch_t_test,
    TwoProportionResult,
)
from second_opinion.stats.sequential import (
    check_sequential_stopping,
    compute_msprt_likelihood_ratio,
    SequentialResult,
)

__all__ = [
    "check_srm",
    "check_contingency_independence",
    "SRMResult",
    "analyze_beta_binomial",
    "prob_guardrail_exceeds_tolerance",
    "BetaBinomialResult",
    "two_proportion_z_test",
    "benjamini_hochberg",
    "welch_t_test",
    "TwoProportionResult",
    "check_sequential_stopping",
    "compute_msprt_likelihood_ratio",
    "SequentialResult",
]
