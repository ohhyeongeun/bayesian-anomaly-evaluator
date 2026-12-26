"""I/O utilities for loading JSON/YAML anomaly cases and formatting reports."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from anomaly_eval.bayesian import EvaluationResult, SensitivityResult
from anomaly_eval.rubric import AnomalyCase, ConsequenceInputs, CriterionScore


def load_case(path: str | Path) -> AnomalyCase:
    """Load an AnomalyCase from a JSON or YAML file."""
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() in {".yaml", ".yml"}:
        data = yaml.safe_load(text)
    elif p.suffix.lower() == ".json":
        data = json.loads(text)
    else:
        raise ValueError(f"Unsupported case file extension: {p.suffix} (use .json or .yaml)")

    if not isinstance(data, dict):
        raise ValueError(f"Case file {p} must contain a top-level mapping/object.")

    c_raw = data["consequence"]
    consequence = ConsequenceInputs(
        q1_distance=float(c_raw["q1_distance"]),
        q2_communication=float(c_raw["q2_communication"]),
        q3_awareness=float(c_raw["q3_awareness"]),
    )

    scores: List[CriterionScore] = []
    for item in data["scores"]:
        scores.append(
            CriterionScore(
                criterion_id=str(item["criterion_id"]),
                score=float(item["score"]),
                weight=float(item.get("weight", 1.0)),
                rationale=str(item.get("rationale", "")),
            )
        )

    case = AnomalyCase(
        case_id=str(data["case_id"]),
        title=str(data["title"]),
        category=str(data.get("category", "general")),
        summary=str(data.get("summary", "")),
        consequence=consequence,
        scores=scores,
        prior_probability=float(data.get("prior_probability", 1e-5)),
        references=[str(r) for r in data.get("references", [])],
        notes=str(data.get("notes", "")),
        is_illustrative=bool(data.get("is_illustrative", True)),
    )
    case.validate()
    return case


def result_to_dict(
    result: EvaluationResult,
    sensitivity: Optional[SensitivityResult] = None,
) -> Dict[str, Any]:
    """Convert EvaluationResult (and optional SensitivityResult) to JSON-serializable dict."""
    payload: Dict[str, Any] = {
        "case_id": result.case_id,
        "title": result.title,
        "category": result.category,
        "is_illustrative": result.is_illustrative,
        "prior_probability": result.prior_probability,
        "prior_log10_odds": result.prior_log10_odds,
        "rio2": {
            "Q": result.rio2_q,
            "A": result.rio2_a,
            "B": result.rio2_b,
            "C": result.rio2_c,
            "J": result.rio2_j,
            "delta": result.rio2_delta,
            "R": result.rio2_score,
        },
        "bayesian": {
            "raw_total_log10_bf": result.raw_total_log10_bf,
            "reality_log10_lr": result.reality_log10_lr,
            "origin_log10_lr": result.origin_log10_lr,
            "calibrated_log10_bf": result.calibrated_log10_bf,
            "calibrated_bf": result.calibrated_bf,
            "two_ln_bf": result.two_ln_bf,
            "evidence_grade": result.bf_evidence_grade,
            "posterior_log10_odds": result.posterior_log10_odds,
            "posterior_probability": result.posterior_probability,
            "bayes_rio_j": result.bayes_rio_j,
            "bayes_rio_R": result.bayes_rio_score,
        },
        "calibration": dataclasses.asdict(result.calibration),
        "updates": [dataclasses.asdict(u) for u in result.updates],
        "warnings": list(result.warnings),
    }
    if sensitivity is not None:
        payload["sensitivity"] = {
            "prior_sweep": sensitivity.prior_sweep,
            "leave_one_out": sensitivity.leave_one_out,
            "mc_summary": sensitivity.mc_summary,
        }
    return payload


def format_markdown(
    result: EvaluationResult,
    sensitivity: Optional[SensitivityResult] = None,
) -> str:
    """Render an evaluation report as clean Markdown."""
    lines: List[str] = [
        f"# Anomaly Evaluation Report: {result.title}",
        "",
        f"- **Case ID:** `{result.case_id}` | **Category:** `{result.category}`",
    ]
    if result.is_illustrative:
        lines.append(
            "- **Status:** Illustrative historical demonstration (not an official community consensus score)"
        )
    lines.extend(
        [
            "",
            "## Summary Metrics",
            "",
            "| Metric | Value |",
            "| :--- | :--- |",
            f"| Prior probability $P(H_1)$ | `{result.prior_probability:.3e}` |",
            f"| Rio 2.0 consequence $Q$ | `{result.rio2_q:.2f}` / 10 |",
            f"| Rio 2.0 section means ($A / B / C$) | `{result.rio2_a:.2f} / {result.rio2_b:.2f} / {result.rio2_c:.2f}` |",
            f"| Rio 2.0 $J$ / $\\delta$ / $R = Q \\times \\delta$ | `{result.rio2_j:.2f}` / `{result.rio2_delta:.3e}` / `{result.rio2_score:.3e}` |",
            f"| Raw total $\\log_{{10}}(\\mathrm{{BF}})$ | `{result.raw_total_log10_bf:+.3f}` |",
            f"| Reality evidence, real vs. artifact, $\\log_{{10}}(\\mathrm{{LR}})$ | `{result.reality_log10_lr:+.3f}` |",
            f"| Origin evidence, technological vs. natural, $\\log_{{10}}(\\mathrm{{LR}})$ | `{result.origin_log10_lr:+.3f}` |",
            f"| Calibrated $\\log_{{10}}(\\mathrm{{BF}})$ ($\\rho={result.calibration.correlation_damping:.2f}$) | `{result.calibrated_log10_bf:+.3f}` (`2 ln BF = {result.two_ln_bf:+.2f}`) |",
            f"| Evidence grade (Kass & Raftery 1995) | {result.bf_evidence_grade} |",
            f"| Posterior probability $P(H_1 \\mid D)$ | `{result.posterior_probability:.3e}` |",
            f"| Bayesian-Calibrated Rio Index ($R_{{Bayes}}$) | `{result.bayes_rio_score:.3e}` (`J_Bayes = {result.bayes_rio_j:.2f}`) |",
            "",
            "## 10-Criterion Sequential Update Trace",
            "",
            "| ID | Sec | Role | Criterion | Score | Weight | Damped $\\log_{10}(\\mathrm{LR})$ | Cum. $\\log_{10}(\\mathrm{BF})$ | Cum. $P(H_1 \\mid D)$ |",
            "| :--- | :---: | :---: | :--- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )

    for u in result.updates:
        cap_flag = "*" if u.was_capped else ""
        lines.append(
            f"| {u.criterion_id} | {u.section} | {u.role} | {u.name} | {u.score:.1f} | {u.weight:.2f} | "
            f"{u.damped_log10_lr:+.3f}{cap_flag} | {u.cumulative_log10_bf:+.3f} | `{u.cumulative_posterior:.2e}` |"
        )

    if result.warnings:
        lines.extend(["", "## Calibration Warnings", ""])
        for w in result.warnings:
            lines.append(f"- {w}")

    if sensitivity is not None:
        mc = sensitivity.mc_summary
        lines.extend(
            [
                "",
                "## Sensitivity Analysis",
                "",
                f"- **Monte Carlo ($N={int(mc['n_samples'])}$, $\\sigma_s={mc['score_sigma']:.2f}$):** "
                f"Posterior median `{mc['posterior_median']:.2e}` "
                f"(90% interval: `[{mc['posterior_p05']:.2e}, {mc['posterior_p95']:.2e}]`), "
                f"$\\log_{{10}}(\\mathrm{{BF}})$ median `{mc['log10_bf_median']:+.2f}` "
                f"(`[{mc['log10_bf_p05']:+.2f}, {mc['log10_bf_p95']:+.2f}]`).",
                "",
                "### Top Leave-One-Out Influences",
                "",
                "| ID | Criterion | $\\Delta \\log_{10}(\\mathrm{BF})$ |",
                "| :--- | :--- | ---: |",
            ]
        )
        for row in sensitivity.leave_one_out[:5]:
            lines.append(
                f"| {row['criterion_id']} | {row['name']} | {float(row['delta_log10_bf']):+.3f} |"
            )

    lines.append("")
    return "\n".join(lines)
