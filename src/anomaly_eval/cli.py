"""Command-line interface for bayesian-anomaly-evaluator."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Sequence

from anomaly_eval.bayesian import (
    CalibrationConfig,
    evaluate_case,
    run_sensitivity_analysis,
)
from anomaly_eval.io import format_markdown, load_case, result_to_dict


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="anomaly-eval",
        description=(
            "Evaluate extraordinary scientific claims / technosignature candidates "
            "using the 10-criterion Rio 2.0 + calibrated Bayesian LR framework."
        ),
    )
    parser.add_argument(
        "case_file",
        type=Path,
        help="Path to a JSON or YAML case-study definition file.",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format (default: markdown).",
    )
    parser.add_argument(
        "--prior",
        type=float,
        default=None,
        help="Override prior probability P(H1) in (0, 1).",
    )
    parser.add_argument(
        "--damping",
        type=float,
        default=0.75,
        help="Correlation damping factor rho in (0, 1] (default: 0.75).",
    )
    parser.add_argument(
        "--sensitivity",
        action="store_true",
        help="Include prior sweep, leave-one-out, and Monte Carlo sensitivity analysis.",
    )
    parser.add_argument(
        "--mc-samples",
        type=int,
        default=2000,
        help="Number of Monte Carlo samples when --sensitivity is set (default: 2000).",
    )
    parser.add_argument(
        "--sigma",
        type=float,
        default=1.0,
        help="Gaussian score uncertainty sigma for Monte Carlo (default: 1.0).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Deterministic RNG seed for Monte Carlo (default: 42).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional file path to write the rendered output.",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    case = load_case(args.case_file)
    if args.prior is not None:
        case.prior_probability = args.prior
        case.validate()

    cfg = CalibrationConfig(correlation_damping=args.damping)
    cfg.validate()

    result = evaluate_case(case, calibration=cfg)
    sensitivity = (
        run_sensitivity_analysis(
            case,
            score_sigma=args.sigma,
            n_samples=args.mc_samples,
            seed=args.seed,
            calibration=cfg,
        )
        if args.sensitivity
        else None
    )

    if args.format == "json":
        text = json.dumps(result_to_dict(result, sensitivity), indent=2, ensure_ascii=False)
    else:
        text = format_markdown(result, sensitivity)

    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text + ("\n" if not text.endswith("\n") else ""))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
