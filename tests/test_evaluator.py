"""Comprehensive unit and CLI tests for bayesian-anomaly-evaluator."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from anomaly_eval import (
    CRITERIA,
    AnomalyCase,
    CalibrationConfig,
    ConsequenceInputs,
    CriterionScore,
    artifact_share_sweep,
    combine_log10_bf,
    compute_rio2_q,
    evaluate_case,
    interpret_bayes_factor,
    leave_one_out_sensitivity,
    monte_carlo_uncertainty,
    prior_sweep,
    rio2_credibility_from_abc,
)
from anomaly_eval.cli import main as cli_main
from anomaly_eval.io import format_markdown, load_case, result_to_dict

REPO_ROOT = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = REPO_ROOT / "examples"


def _make_uniform_case(
    score: float = 5.0,
    weight: float = 1.0,
    prior: float = 1e-5,
) -> AnomalyCase:
    return AnomalyCase(
        case_id="synthetic-uniform",
        title="Synthetic Uniform Case",
        category="test",
        summary="All 10 criteria set to identical score and weight.",
        consequence=ConsequenceInputs(q1_distance=2.0, q2_communication=2.0, q3_awareness=0.0),
        scores=[CriterionScore(criterion_id=c.id, score=score, weight=weight) for c in CRITERIA],
        prior_probability=prior,
    )


def test_rubric_has_exact_ten_criteria() -> None:
    assert len(CRITERIA) == 10
    ids = [c.id for c in CRITERIA]
    assert ids == [f"C{i:02d}" for i in range(1, 11)]


def test_rio2_consequence_bounds_and_clipping() -> None:
    assert compute_rio2_q(ConsequenceInputs(4.0, 4.0, 2.0)) == pytest.approx(10.0)
    assert compute_rio2_q(ConsequenceInputs(0.0, 0.0, -1.0)) == pytest.approx(0.0)
    assert compute_rio2_q(ConsequenceInputs(3.0, 2.0, 1.0)) == pytest.approx(6.0)

    with pytest.raises(ValueError):
        compute_rio2_q(ConsequenceInputs(5.0, 0.0, 0.0))
    with pytest.raises(ValueError):
        compute_rio2_q(ConsequenceInputs(0.0, -0.5, 0.0))
    with pytest.raises(ValueError):
        compute_rio2_q(ConsequenceInputs(0.0, 0.0, 3.0))


def test_rio2_credibility_formula() -> None:
    # A=B=C=10 => J=10 => delta=1.0
    j, delta = rio2_credibility_from_abc(10.0, 10.0, 10.0)
    assert j == pytest.approx(10.0)
    assert delta == pytest.approx(1.0)

    # A=B=C=9 => J=7 => delta=10^(-1.5)
    j, delta = rio2_credibility_from_abc(9.0, 9.0, 9.0)
    assert j == pytest.approx(7.0)
    assert delta == pytest.approx(10.0 ** (-1.5))


def test_neutral_evidence_leaves_prior_unchanged() -> None:
    case = _make_uniform_case(score=5.0, weight=1.0, prior=1e-4)
    res = evaluate_case(case)
    assert res.raw_total_log10_bf == pytest.approx(0.0, abs=1e-12)
    assert res.calibrated_log10_bf == pytest.approx(0.0, abs=1e-12)
    assert res.calibrated_bf == pytest.approx(1.0, abs=1e-12)
    assert res.posterior_probability == pytest.approx(1e-4, rel=1e-9)
    assert "Barely worth mentioning" in res.bf_evidence_grade


def test_monotonicity_higher_score_increases_posterior() -> None:
    low = evaluate_case(_make_uniform_case(score=2.0))
    mid = evaluate_case(_make_uniform_case(score=5.0))
    high = evaluate_case(_make_uniform_case(score=8.5))
    assert low.calibrated_log10_bf < mid.calibrated_log10_bf < high.calibrated_log10_bf
    assert low.posterior_probability < mid.posterior_probability < high.posterior_probability


def test_anti_bias_capping_and_damping() -> None:
    extreme_case = _make_uniform_case(score=10.0, weight=1.0, prior=1e-5)
    strict_cfg = CalibrationConfig(
        correlation_damping=0.5,
        per_item_log10_cap=0.8,
        total_log10_cap=2.0,
    )
    res = evaluate_case(extreme_case, calibration=strict_cfg)
    assert all(abs(u.capped_log10_lr) <= 0.8 + 1e-12 for u in res.updates)
    assert abs(res.reality_log10_lr) <= 2.0 + 1e-12
    assert abs(res.origin_log10_lr) <= 2.0 + 1e-12
    assert any("capped" in w.lower() for w in res.warnings)


def test_zero_weight_criteria_do_not_update() -> None:
    case = _make_uniform_case(score=10.0, weight=0.0, prior=1e-3)
    res = evaluate_case(case)
    assert res.calibrated_log10_bf == pytest.approx(0.0)
    assert res.posterior_probability == pytest.approx(1e-3, rel=1e-9)


def test_validation_rejects_missing_or_duplicate_criteria() -> None:
    bad = _make_uniform_case()
    bad.scores.pop()
    with pytest.raises(ValueError, match="Missing required criteria"):
        bad.validate()

    dup = _make_uniform_case()
    dup.scores[-1] = CriterionScore(criterion_id="C01", score=5.0)
    with pytest.raises(ValueError, match="Duplicate criterion_id"):
        dup.validate()


def test_kass_raftery_interpretation_thresholds() -> None:
    assert "Barely" in interpret_bayes_factor(0.1)
    assert "Positive" in interpret_bayes_factor(1.0)  # 2 ln BF = 4.6
    assert "Strong" in interpret_bayes_factor(1.8)    # 2 ln BF = 8.29
    assert "Very strong" in interpret_bayes_factor(3.0)
    assert "for H0" in interpret_bayes_factor(-2.0)


def test_sensitivity_analysis_deterministic_and_ordered() -> None:
    case = _make_uniform_case(score=7.0, prior=1e-5)
    sweep = prior_sweep(case, priors=(1e-8, 1e-5, 1e-2))
    assert len(sweep) == 3
    assert sweep[0]["posterior"] < sweep[1]["posterior"] < sweep[2]["posterior"]

    loo = leave_one_out_sensitivity(case)
    assert len(loo) == 10
    mags = [abs(float(r["delta_log10_bf"])) for r in loo]
    assert mags == sorted(mags, reverse=True)

    mc1 = monte_carlo_uncertainty(case, score_sigma=0.8, n_samples=500, seed=123)
    mc2 = monte_carlo_uncertainty(case, score_sigma=0.8, n_samples=500, seed=123)
    assert mc1 == mc2
    assert mc1["posterior_p05"] <= mc1["posterior_median"] <= mc1["posterior_p95"]


def test_artifact_share_sweep_grid_and_sign_flip() -> None:
    case = _make_uniform_case(score=7.0, prior=1e-5)
    rows = artifact_share_sweep(case)
    assert [r["artifact_share"] for r in rows] == [0.1, 0.25, 0.5, 0.75, 0.9]
    # Larger artifact share => reality evidence can raise BF further.
    bfs = [r["log10_bf"] for r in rows]
    assert bfs == sorted(bfs)
    # Saturation bound: log10 BF <= origin - log10(1 - f_A) is checked via
    # combine_log10_bf directly at extreme reality evidence.
    for f in (0.1, 0.5, 0.9):
        bound = 0.3 - math.log10(1.0 - f)
        assert combine_log10_bf(50.0, 0.3, f) <= bound + 1e-9


@pytest.mark.parametrize(
    "filename",
    ["wow_signal.json", "oumuamua.json", "tabbys_star.yaml", "blc1.json"],
)
def test_example_case_studies_load_and_evaluate(filename: str) -> None:
    case = load_case(EXAMPLES_DIR / filename)
    res = evaluate_case(case)
    assert 0.0 <= res.rio2_q <= 10.0
    assert 0.0 <= res.rio2_score <= 10.0
    assert 0.0 < res.posterior_probability < 1.0
    assert 0.0 <= res.bayes_rio_score <= 10.0
    assert len(res.updates) == 10

    md = format_markdown(res)
    assert case.title in md
    payload = result_to_dict(res)
    assert payload["case_id"] == case.case_id


def test_blc1_scores_lower_than_neutral_prior() -> None:
    """blc1 was conclusively resolved as terrestrial RFI and must lower odds."""
    case = load_case(EXAMPLES_DIR / "blc1.json")
    res = evaluate_case(case)
    assert res.calibrated_log10_bf < 0.0
    assert res.posterior_probability < case.prior_probability


def _case_with(scores: dict, default: float = 5.0) -> AnomalyCase:
    case = _make_uniform_case(score=default)
    case.scores = [CriterionScore(c.id, scores.get(c.id, default)) for c in CRITERIA]
    return case


def test_reality_evidence_alone_cannot_support_technology() -> None:
    """A perfectly measured natural object must not become evidence for technology."""
    reality_ids = [c.id for c in CRITERIA if c.role == "reality"]
    res = evaluate_case(_case_with({i: 10.0 for i in reality_ids}))
    # Bounded by ruling out artifacts: log10(1 / (1 - f_A)) = log10(2) for f_A = 0.5.
    assert 0.0 < res.calibrated_log10_bf <= math.log10(2.0) + 1e-12
    assert "Barely worth mentioning" in res.bf_evidence_grade


def test_quality_criterion_is_not_evidence() -> None:
    assert evaluate_case(_case_with({"C10": 10.0})).calibrated_log10_bf == pytest.approx(0.0)


def test_combine_matches_explicit_three_class_posterior() -> None:
    p_t, f_a, lr_r, lr_o = 1e-3, 0.3, 40.0, 0.2
    p_a, p_n = (1 - p_t) * f_a, (1 - p_t) * (1 - f_a)
    post = p_t * lr_r * lr_o / (p_a + p_n * lr_r + p_t * lr_r * lr_o)
    bf = 10 ** combine_log10_bf(math.log10(lr_r), math.log10(lr_o), f_a)
    odds = p_t / (1 - p_t) * bf
    assert odds / (1 + odds) == pytest.approx(post, rel=1e-12)


@pytest.mark.parametrize("filename", ["tabbys_star.yaml", "oumuamua.json"])
def test_real_but_natural_cases_do_not_favor_technology(filename: str) -> None:
    res = evaluate_case(load_case(EXAMPLES_DIR / filename))
    assert res.reality_log10_lr > 0.0
    assert res.origin_log10_lr < 0.0
    assert res.calibrated_log10_bf < 0.0


def test_cli_json_and_markdown_output(tmp_path: Path) -> None:
    out_json = tmp_path / "wow.json"
    rc = cli_main(
        [
            str(EXAMPLES_DIR / "wow_signal.json"),
            "--format",
            "json",
            "--sensitivity",
            "--mc-samples",
            "200",
            "--output",
            str(out_json),
        ]
    )
    assert rc == 0
    data = json.loads(out_json.read_text(encoding="utf-8"))
    assert data["case_id"] == "wow-1977"
    assert "sensitivity" in data
    assert math.isfinite(data["bayesian"]["calibrated_log10_bf"])

    out_md = tmp_path / "tabby.md"
    rc2 = cli_main([str(EXAMPLES_DIR / "tabbys_star.yaml"), "--output", str(out_md)])
    assert rc2 == 0
    assert "Tabby's Star" in out_md.read_text(encoding="utf-8")
