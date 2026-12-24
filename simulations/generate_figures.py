#!/usr/bin/env python3
"""Generate publication-quality figures for the Bayesian Anomaly Evaluator paper.

Outputs vector PDF and 300-DPI PNG figures under `simulations/figures/`.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from anomaly_eval import CalibrationConfig, evaluate_case, prior_sweep
from anomaly_eval.io import load_case

FIG_DIR = REPO_ROOT / "simulations" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

PALETTE = {
    "wow-1977": "#1f4e79",
    "oumuamua-2017": "#c55a11",
    "tabbys-star-2016": "#2e7d32",
    "blc1-2020": "#7b2cbf",
}

SHORT_LABELS = {
    "wow-1977": "Wow! Signal (1977)",
    "oumuamua-2017": "1I/'Oumuamua (2017)",
    "tabbys-star-2016": "Tabby's Star (2016)",
    "blc1-2020": "blc1 (2020/2021)",
}


def load_all_cases():
    files = [
        REPO_ROOT / "examples" / "wow_signal.json",
        REPO_ROOT / "examples" / "oumuamua.json",
        REPO_ROOT / "examples" / "tabbys_star.yaml",
        REPO_ROOT / "examples" / "blc1.json",
    ]
    return [load_case(f) for f in files]


def configure_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 11.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "legend.fontsize": 9,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.25,
            "grid.linestyle": "--",
        }
    )


def plot_sequential_bf_trajectory(cases) -> None:
    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    x = np.arange(0, 11)
    x_labels = ["Prior"] + [f"C{i:02d}" for i in range(1, 11)]

    for case in cases:
        res = evaluate_case(case)
        y = [0.0] + [u.cumulative_log10_bf for u in res.updates]
        ax.plot(
            x,
            y,
            marker="o",
            linewidth=2.0,
            markersize=5,
            color=PALETTE[case.case_id],
            label=f"{SHORT_LABELS[case.case_id]} (final {y[-1]:+.2f})",
        )

    ax.axhline(0.0, color="#444444", linewidth=1.0, linestyle=":")
    ax.axhspan(-0.434, 0.434, color="#999999", alpha=0.10, label="Kass & Raftery 'barely worth mentioning'")
    ax.set_xticks(x)
    ax.set_xticklabels(x_labels, fontsize=9)
    ax.set_ylabel(r"Cumulative Calibrated $\log_{10}(\mathrm{BF}_{10})$")
    ax.set_xlabel("Sequential Rubric Criterion")
    ax.set_title("Sequential Bayesian Evidence Trajectory Across Illustrative Cases")
    ax.legend(loc="best", frameon=True, facecolor="white", framealpha=0.9)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig1_sequential_bf.pdf")
    fig.savefig(FIG_DIR / "fig1_sequential_bf.png", dpi=300)
    plt.close(fig)


def plot_prior_sensitivity(cases) -> None:
    priors = np.logspace(-9, -1, 60)
    fig, ax = plt.subplots(figsize=(7.2, 4.4))

    for case in cases:
        rows = prior_sweep(case, priors=priors)
        x = [r["log10_prior"] for r in rows]
        y = [r["posterior"] for r in rows]
        ax.plot(
            x,
            y,
            linewidth=2.1,
            color=PALETTE[case.case_id],
            label=SHORT_LABELS[case.case_id],
        )

    ax.axvline(-5, color="#333333", linewidth=1.0, linestyle="--", alpha=0.7)
    ax.text(-4.85, 0.87, r"Default prior $10^{-5}$", fontsize=8.5, color="#333333")
    ax.set_xlabel(r"$\log_{10} P(H_1)$ (Prior Probability)")
    ax.set_ylabel(r"Posterior Probability $P(H_1 \mid D)$")
    ax.set_ylim(-0.02, 1.02)
    ax.set_title("Prior-Probability Sensitivity (Base-Rate Dependence)")
    ax.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.9)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig2_prior_sensitivity.pdf")
    fig.savefig(FIG_DIR / "fig2_prior_sensitivity.png", dpi=300)
    plt.close(fig)


def plot_consequence_vs_credibility(cases) -> None:
    fig, ax = plt.subplots(figsize=(6.8, 4.4))
    cfg_raw = CalibrationConfig(correlation_damping=1.0, per_item_log10_cap=10.0, total_log10_cap=20.0)
    cfg_cal = CalibrationConfig(correlation_damping=0.75, per_item_log10_cap=1.5, total_log10_cap=8.0)

    for case in cases:
        r_raw = evaluate_case(case, calibration=cfg_raw)
        r_cal = evaluate_case(case, calibration=cfg_cal)
        color = PALETTE[case.case_id]
        ax.scatter(
            r_raw.raw_total_log10_bf,
            r_raw.rio2_q,
            s=85,
            facecolors="none",
            edgecolors=color,
            linewidths=1.8,
            zorder=3,
        )
        ax.scatter(
            r_cal.calibrated_log10_bf,
            r_cal.rio2_q,
            s=95,
            color=color,
            label=SHORT_LABELS[case.case_id],
            zorder=4,
        )
        ax.annotate(
            "",
            xy=(r_cal.calibrated_log10_bf, r_cal.rio2_q),
            xytext=(r_raw.raw_total_log10_bf, r_raw.rio2_q),
            arrowprops=dict(arrowstyle="->", color=color, lw=1.2, alpha=0.8),
        )

    ax.axvline(0.0, color="#444444", linewidth=1.0, linestyle=":")
    ax.set_xlabel(r"$\log_{10}(\mathrm{BF}_{10})$ (Open: Raw, Filled: Calibrated $\rho=0.75$)")
    ax.set_ylabel(r"Rio 2.0 Consequence Axis $Q$ (0–10)")
    ax.set_ylim(0, 5.2)
    ax.set_title("Effect of Correlation Damping on Evidential Strength vs. Consequence")
    ax.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.9)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig3_consequence_vs_bf.pdf")
    fig.savefig(FIG_DIR / "fig3_consequence_vs_bf.png", dpi=300)
    plt.close(fig)


def main() -> int:
    configure_style()
    cases = load_all_cases()
    plot_sequential_bf_trajectory(cases)
    plot_prior_sensitivity(cases)
    plot_consequence_vs_credibility(cases)
    print(f"Generated figures in {FIG_DIR}")
    for p in sorted(FIG_DIR.glob("*")):
        print(f"  - {p.name} ({p.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
