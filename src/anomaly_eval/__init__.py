"""Bayesian Anomaly Evaluator (bayesian-anomaly-evaluator).

Integrates the Rio 2.0 scale (Forgan et al., 2019) with calibrated sequential
Bayesian likelihood-ratio updating for evaluating extraordinary scientific
claims and technosignature candidates.
"""

from anomaly_eval.bayesian import (
    CalibrationConfig,
    CriterionUpdate,
    EvaluationResult,
    SensitivityResult,
    artifact_share_sweep,
    combine_log10_bf,
    evaluate_case,
    interpret_bayes_factor,
    leave_one_out_sensitivity,
    monte_carlo_uncertainty,
    prior_sweep,
)
from anomaly_eval.rubric import (
    CRITERIA,
    AnomalyCase,
    ConsequenceInputs,
    CriterionDef,
    CriterionScore,
    compute_rio2_q,
    rio2_credibility_from_abc,
)

__version__ = "0.2.0"
__all__ = [
    "__version__",
    "CRITERIA",
    "AnomalyCase",
    "CalibrationConfig",
    "ConsequenceInputs",
    "CriterionDef",
    "CriterionScore",
    "CriterionUpdate",
    "EvaluationResult",
    "SensitivityResult",
    "artifact_share_sweep",
    "combine_log10_bf",
    "compute_rio2_q",
    "evaluate_case",
    "interpret_bayes_factor",
    "leave_one_out_sensitivity",
    "monte_carlo_uncertainty",
    "prior_sweep",
    "rio2_credibility_from_abc",
]
