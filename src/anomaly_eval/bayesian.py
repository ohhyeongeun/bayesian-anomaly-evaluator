"""Calibrated three-class Bayesian updating and sensitivity analysis.

Hypotheses: A = instrumental artifact or terrestrial interference, N = real signal of
natural origin, T = real signal of technological origin (H1). H0 is the union of A and N.

Evidence that a signal is real separates {N, T} from A. It says nothing about N vs. T, so
it can raise P(T) only by the factor gained from ruling out A. Only the "origin" criteria
(C07, C08) separate T from N. With L_R the reality and L_O the origin likelihood ratio and
f_A the share of the null prior held by A:

    BF(T : H0) = L_R * L_O / (f_A + (1 - f_A) * L_R)

References:
    - Jeffreys (1961), Theory of Probability, 3rd ed.
    - Kass & Raftery (1995), J. Am. Stat. Assoc. 90(430), 773-795.
    - Jaynes (2003), Probability Theory: The Logic of Science.
    - Ioannidis (2005), PLoS Medicine 2(8), e124.
    - Wagenmakers et al. (2011), J. Pers. Soc. Psychol. 100(3), 426-432.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from anomaly_eval.rubric import (
    CRITERIA,
    CRITERIA_BY_ID,
    AnomalyCase,
    compute_rio2_q,
    rio2_credibility_from_abc,
)


@dataclass(frozen=True)
class CalibrationConfig:
    """Anti-bias calibration parameters for sequential Bayes factor aggregation."""

    neutral_score: float = 5.0
    correlation_damping: float = 0.75  # rho in (0, 1] accounting for criterion correlation
    per_item_log10_cap: float = 1.5  # max |log10(LR_i)| per single criterion
    total_log10_cap: float = 8.0  # max |log10| of each evidence axis (reality, origin)
    artifact_share: float = 0.5  # f_A: share of the null prior P(H0) held by artifacts/RFI

    def validate(self) -> None:
        if not (0.0 < self.neutral_score < 10.0):
            raise ValueError("neutral_score must be in (0, 10)")
        if not (0.0 < self.correlation_damping <= 1.0):
            raise ValueError("correlation_damping must be in (0, 1]")
        if self.per_item_log10_cap <= 0.0:
            raise ValueError("per_item_log10_cap must be > 0")
        if self.total_log10_cap <= 0.0:
            raise ValueError("total_log10_cap must be > 0")
        if not (0.0 < self.artifact_share < 1.0):
            raise ValueError("artifact_share must be in (0, 1)")


@dataclass(frozen=True)
class CriterionUpdate:
    """Per-criterion Bayesian evidence update record."""

    criterion_id: str
    section: str
    name: str
    score: float
    weight: float
    raw_log10_lr: float
    capped_log10_lr: float
    was_capped: bool
    damped_log10_lr: float  # contribution on this criterion's own axis (see role)
    role: str
    cumulative_log10_bf: float
    cumulative_posterior: float


@dataclass(frozen=True)
class EvaluationResult:
    """Full output of evaluating an AnomalyCase."""

    case_id: str
    title: str
    category: str
    is_illustrative: bool
    prior_probability: float
    prior_log10_odds: float
    # Rio 2.0 outputs
    rio2_q: float
    rio2_a: float
    rio2_b: float
    rio2_c: float
    rio2_j: float
    rio2_delta: float
    rio2_score: float
    # Bayesian outputs
    raw_total_log10_bf: float
    reality_log10_lr: float
    origin_log10_lr: float
    calibrated_log10_bf: float
    calibrated_bf: float
    two_ln_bf: float
    bf_evidence_grade: str
    posterior_log10_odds: float
    posterior_probability: float
    # Integrated Rio-Bayes index
    bayes_rio_j: float
    bayes_rio_score: float
    # Detailed trace
    updates: List[CriterionUpdate]
    calibration: CalibrationConfig
    warnings: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class SensitivityResult:
    """Sensitivity analysis summary for an evaluated case."""

    prior_sweep: List[Dict[str, float]]
    artifact_share_sweep: List[Dict[str, float]]
    leave_one_out: List[Dict[str, object]]
    mc_summary: Dict[str, float]


def prob_to_log10_odds(p: float) -> float:
    """Convert probability p in (0, 1) to log10(p / (1 - p))."""
    if not (0.0 < p < 1.0):
        raise ValueError(f"Probability must be in (0, 1), got {p}")
    return math.log10(p) - math.log10(1.0 - p)


def log10_odds_to_prob(log10_odds: float) -> float:
    """Numerically stable inverse of prob_to_log10_odds."""
    if log10_odds >= 30.0:
        return 1.0 - 1e-15
    if log10_odds <= -30.0:
        return 1e-15
    if log10_odds >= 0.0:
        z = 10.0 ** (-log10_odds)
        return 1.0 / (1.0 + z)
    z = 10.0**log10_odds
    return z / (1.0 + z)


def combine_log10_bf(reality_log10_lr, origin_log10_lr, artifact_share: float):
    """log10 Bayes factor of technological origin against the composite null.

    Accepts floats or numpy arrays. As reality evidence grows the result saturates at
    origin_log10_lr - log10(1 - artifact_share).
    """
    null_log10 = np.logaddexp(
        math.log(artifact_share),
        math.log(1.0 - artifact_share) + np.asarray(reality_log10_lr) * math.log(10.0),
    ) / math.log(10.0)
    out = np.asarray(reality_log10_lr) + np.asarray(origin_log10_lr) - null_log10
    return float(out) if np.ndim(out) == 0 else out


def interpret_bayes_factor(log10_bf: float) -> str:
    """Interpret Bayes factor strength following Kass & Raftery (1995) / Jeffreys (1961).

    Uses 2 * ln(BF10) = 2 * ln(10) * log10(BF10):
        [0, 2):   Not worth more than a bare mention / weak
        [2, 6):   Positive evidence
        [6, 10):  Strong evidence
        [10, inf): Very strong evidence
    """
    two_ln_bf = 2.0 * math.log(10.0) * log10_bf
    mag = abs(two_ln_bf)
    direction = "for H1" if two_ln_bf > 0 else ("for H0" if two_ln_bf < 0 else "neutral")
    if mag < 2.0:
        return f"Barely worth mentioning ({direction})"
    if mag < 6.0:
        return f"Positive evidence ({direction})"
    if mag < 10.0:
        return f"Strong evidence ({direction})"
    return f"Very strong evidence ({direction})"


def _section_weighted_mean(case: AnomalyCase, section: str) -> float:
    """Compute weight-averaged score on [0, 10] for a Rio 2.0 section (A, B, or C).

    If all criteria in a section have zero weight (completely untested), defaults
    to neutral-cautious 0.0 (no established credibility).
    """
    smap = case.score_map()
    weighted_sum = 0.0
    total_w = 0.0
    for cdef in CRITERIA:
        if cdef.section == section:
            cs = smap[cdef.id]
            weighted_sum += cs.score * cs.weight
            total_w += cs.weight
    if total_w == 0.0:
        return 0.0
    return max(0.0, min(10.0, weighted_sum / total_w))


def evaluate_case(
    case: AnomalyCase,
    calibration: Optional[CalibrationConfig] = None,
) -> EvaluationResult:
    """Evaluate an AnomalyCase using both Rio 2.0 and calibrated three-class updating."""
    case.validate()
    cfg = calibration or CalibrationConfig()
    cfg.validate()

    prior_p = case.prior_probability
    prior_log10_odds = prob_to_log10_odds(prior_p)

    # Rio 2.0 axis
    rio2_q = compute_rio2_q(case.consequence)
    rio2_a = _section_weighted_mean(case, "A")
    rio2_b = _section_weighted_mean(case, "B")
    rio2_c = _section_weighted_mean(case, "C")
    rio2_j, rio2_delta = rio2_credibility_from_abc(rio2_a, rio2_b, rio2_c)
    rio2_score = rio2_q * rio2_delta

    # Sequential Bayesian updating
    smap = case.score_map()
    updates: List[CriterionUpdate] = []
    warnings: List[str] = []

    raw_axis = {"reality": 0.0, "origin": 0.0, "quality": 0.0}
    axis = {"reality": 0.0, "origin": 0.0, "quality": 0.0}

    def clip_total(x: float) -> float:
        return max(-cfg.total_log10_cap, min(cfg.total_log10_cap, x))

    for cdef in CRITERIA:
        cs = smap[cdef.id]
        centered = (cs.score - cfg.neutral_score) / 5.0
        raw_l = cdef.max_log10_lr * cs.weight * centered
        capped_l = max(-cfg.per_item_log10_cap, min(cfg.per_item_log10_cap, raw_l))
        was_capped = abs(raw_l) > cfg.per_item_log10_cap + 1e-12
        damped_l = cfg.correlation_damping * capped_l

        raw_axis[cdef.role] += raw_l
        axis[cdef.role] += damped_l
        cum_log10_bf_clipped = combine_log10_bf(
            clip_total(axis["reality"]), clip_total(axis["origin"]), cfg.artifact_share
        )
        cum_post = log10_odds_to_prob(prior_log10_odds + cum_log10_bf_clipped)

        updates.append(
            CriterionUpdate(
                criterion_id=cdef.id,
                section=cdef.section,
                name=cdef.name,
                score=cs.score,
                weight=cs.weight,
                raw_log10_lr=raw_l,
                capped_log10_lr=capped_l,
                was_capped=was_capped,
                damped_log10_lr=damped_l,
                role=cdef.role,
                cumulative_log10_bf=cum_log10_bf_clipped,
                cumulative_posterior=cum_post,
            )
        )

    raw_total = combine_log10_bf(raw_axis["reality"], raw_axis["origin"], cfg.artifact_share)
    reality_l = clip_total(axis["reality"])
    origin_l = clip_total(axis["origin"])
    cal_log10_bf = combine_log10_bf(reality_l, origin_l, cfg.artifact_share)
    for name in ("reality", "origin"):
        if abs(axis[name]) > cfg.total_log10_cap + 1e-12:
            warnings.append(
                f"The {name} log10(LR) was capped at +/-{cfg.total_log10_cap:.1f} "
                f"(uncapped {axis[name]:.2f})."
            )
    if reality_l > 0.0 and origin_l <= 0.0:
        warnings.append(
            "The evidence supports a real signal but not a technological origin "
            "(reality log10(LR) > 0, origin log10(LR) <= 0)."
        )

    if smap["C09"].score < 4.0 and cal_log10_bf > 0.0:
        warnings.append(
            "Low pre-registration / look-elsewhere score (C09 < 4.0) alongside positive "
            "log10(BF): high risk of multiple-testing or confirmation bias."
        )
    if smap["C03"].weight == 0.0 or smap["C03"].score < 3.0:
        warnings.append(
            "Independent multi-instrument verification (C03) is absent or weak; "
            "posterior remains provisional."
        )

    cal_bf = 10.0**cal_log10_bf
    two_ln_bf = 2.0 * math.log(10.0) * cal_log10_bf
    grade = interpret_bayes_factor(cal_log10_bf)

    post_log10_odds = prior_log10_odds + cal_log10_bf
    post_p = log10_odds_to_prob(post_log10_odds)

    bayes_rio_j = max(0.0, min(10.0, 2.0 * math.log10(max(post_p, 1e-30)) + 10.0))
    bayes_rio_score = rio2_q * post_p

    return EvaluationResult(
        case_id=case.case_id,
        title=case.title,
        category=case.category,
        is_illustrative=case.is_illustrative,
        prior_probability=prior_p,
        prior_log10_odds=prior_log10_odds,
        rio2_q=rio2_q,
        rio2_a=rio2_a,
        rio2_b=rio2_b,
        rio2_c=rio2_c,
        rio2_j=rio2_j,
        rio2_delta=rio2_delta,
        rio2_score=rio2_score,
        raw_total_log10_bf=raw_total,
        reality_log10_lr=reality_l,
        origin_log10_lr=origin_l,
        calibrated_log10_bf=cal_log10_bf,
        calibrated_bf=cal_bf,
        two_ln_bf=two_ln_bf,
        bf_evidence_grade=grade,
        posterior_log10_odds=post_log10_odds,
        posterior_probability=post_p,
        bayes_rio_j=bayes_rio_j,
        bayes_rio_score=bayes_rio_score,
        updates=updates,
        calibration=cfg,
        warnings=warnings,
    )


def prior_sweep(
    case: AnomalyCase,
    priors: Sequence[float] = (1e-9, 1e-7, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1),
    calibration: Optional[CalibrationConfig] = None,
) -> List[Dict[str, float]]:
    """Compute posterior probability and Bayesian Rio score across a grid of priors."""
    cfg = calibration or CalibrationConfig()
    base = evaluate_case(case, cfg)
    rows: List[Dict[str, float]] = []
    for p0 in priors:
        p0_f = float(p0)
        lo_post = prob_to_log10_odds(p0_f) + base.calibrated_log10_bf
        p_post = log10_odds_to_prob(lo_post)
        rows.append(
            {
                "prior": p0_f,
                "log10_prior": math.log10(p0_f),
                "posterior": p_post,
                "log10_posterior": math.log10(max(p_post, 1e-30)),
                "bayes_rio_score": base.rio2_q * p_post,
            }
        )
    return rows


def artifact_share_sweep(
    case: AnomalyCase,
    shares: Sequence[float] = (0.1, 0.25, 0.5, 0.75, 0.9),
    calibration: Optional[CalibrationConfig] = None,
) -> List[Dict[str, float]]:
    """Sweep f_A, the artifact share of the null prior.

    f_A = 0.5 is a neutral modelling assumption, not an empirical estimate, and
    the sign of log10(BF) can flip across this grid, so the sweep is part of
    the default sensitivity output rather than an optional extra.
    """
    from dataclasses import replace

    cfg = calibration or CalibrationConfig()
    rows: List[Dict[str, float]] = []
    for share in shares:
        res = evaluate_case(case, replace(cfg, artifact_share=float(share)))
        rows.append(
            {
                "artifact_share": float(share),
                "log10_bf": res.calibrated_log10_bf,
                "posterior": res.posterior_probability,
            }
        )
    return rows


def leave_one_out_sensitivity(
    case: AnomalyCase,
    calibration: Optional[CalibrationConfig] = None,
) -> List[Dict[str, object]]:
    """Measure influence of each criterion by neutralizing it (weight = 0)."""
    from anomaly_eval.rubric import CriterionScore

    cfg = calibration or CalibrationConfig()
    base = evaluate_case(case, cfg)
    smap = case.score_map()
    impacts: List[Dict[str, object]] = []

    for cdef in CRITERIA:
        modified_scores = []
        for cs in case.scores:
            if cs.criterion_id == cdef.id:
                modified_scores.append(
                    CriterionScore(
                        criterion_id=cs.criterion_id,
                        score=cs.score,
                        weight=0.0,
                        rationale=cs.rationale,
                    )
                )
            else:
                modified_scores.append(cs)
        mod_case = AnomalyCase(
            case_id=case.case_id,
            title=case.title,
            category=case.category,
            summary=case.summary,
            consequence=case.consequence,
            scores=modified_scores,
            prior_probability=case.prior_probability,
            references=case.references,
            notes=case.notes,
            is_illustrative=case.is_illustrative,
        )
        mod_res = evaluate_case(mod_case, cfg)
        impacts.append(
            {
                "criterion_id": cdef.id,
                "name": cdef.name,
                "original_score": smap[cdef.id].score,
                "delta_log10_bf": base.calibrated_log10_bf - mod_res.calibrated_log10_bf,
                "delta_posterior": base.posterior_probability - mod_res.posterior_probability,
            }
        )

    impacts.sort(key=lambda r: abs(float(r["delta_log10_bf"])), reverse=True)
    return impacts


def monte_carlo_uncertainty(
    case: AnomalyCase,
    score_sigma: float = 1.0,
    n_samples: int = 2000,
    seed: int = 42,
    calibration: Optional[CalibrationConfig] = None,
) -> Dict[str, float]:
    """Propagate Gaussian evaluator score uncertainty via deterministic Monte Carlo."""
    case.validate()
    if score_sigma < 0.0:
        raise ValueError("score_sigma must be >= 0")
    if n_samples < 10:
        raise ValueError("n_samples must be >= 10")

    cfg = calibration or CalibrationConfig()
    rng = np.random.default_rng(seed)
    smap = case.score_map()

    prior_lo = prob_to_log10_odds(case.prior_probability)
    q_val = compute_rio2_q(case.consequence)

    axes = {k: np.zeros(n_samples, dtype=float) for k in ("reality", "origin", "quality")}
    for cdef in CRITERIA:
        cs = smap[cdef.id]
        sampled_scores = np.clip(
            rng.normal(loc=cs.score, scale=score_sigma, size=n_samples), 0.0, 10.0
        )
        raw_l = cdef.max_log10_lr * cs.weight * ((sampled_scores - cfg.neutral_score) / 5.0)
        capped_l = np.clip(raw_l, -cfg.per_item_log10_cap, cfg.per_item_log10_cap)
        axes[cdef.role] += cfg.correlation_damping * capped_l

    log10_bfs = combine_log10_bf(
        np.clip(axes["reality"], -cfg.total_log10_cap, cfg.total_log10_cap),
        np.clip(axes["origin"], -cfg.total_log10_cap, cfg.total_log10_cap),
        cfg.artifact_share,
    )
    post_los = prior_lo + log10_bfs
    post_ps = np.array([log10_odds_to_prob(float(lo)) for lo in post_los], dtype=float)
    rio_bayes = q_val * post_ps

    return {
        "n_samples": float(n_samples),
        "score_sigma": float(score_sigma),
        "log10_bf_p05": float(np.percentile(log10_bfs, 5)),
        "log10_bf_median": float(np.percentile(log10_bfs, 50)),
        "log10_bf_p95": float(np.percentile(log10_bfs, 95)),
        "posterior_p05": float(np.percentile(post_ps, 5)),
        "posterior_median": float(np.percentile(post_ps, 50)),
        "posterior_p95": float(np.percentile(post_ps, 95)),
        "bayes_rio_p05": float(np.percentile(rio_bayes, 5)),
        "bayes_rio_median": float(np.percentile(rio_bayes, 50)),
        "bayes_rio_p95": float(np.percentile(rio_bayes, 95)),
    }


def run_sensitivity_analysis(
    case: AnomalyCase,
    score_sigma: float = 1.0,
    n_samples: int = 2000,
    seed: int = 42,
    calibration: Optional[CalibrationConfig] = None,
) -> SensitivityResult:
    """Run prior sweep, leave-one-out influence, and Monte Carlo uncertainty."""
    cfg = calibration or CalibrationConfig()
    return SensitivityResult(
        prior_sweep=prior_sweep(case, calibration=cfg),
        artifact_share_sweep=artifact_share_sweep(case, calibration=cfg),
        leave_one_out=leave_one_out_sensitivity(case, calibration=cfg),
        mc_summary=monte_carlo_uncertainty(
            case,
            score_sigma=score_sigma,
            n_samples=n_samples,
            seed=seed,
            calibration=cfg,
        ),
    )
