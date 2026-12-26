# Bayesian Anomaly Evaluator (`bayesian-anomaly-evaluator`)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25418467.svg)](https://doi.org/10.5281/zenodo.25418467)
[![License: MIT](https://img.shields.io/badge/Code-MIT-blue.svg)](LICENSE)
[![Paper: CC BY 4.0](https://img.shields.io/badge/Paper%20%26%20Figures-CC--BY--4.0-lightgrey.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-green.svg)](pyproject.toml)

An open-source Python framework and companion academic paper integrating the **Rio 2.0 scale** (Forgan et al., 2019) with **calibrated three-class Bayesian updating** to evaluate extraordinary scientific claims and technosignature candidates.

- **Author:** Hyeon-Geun Oh (오현근)
- **Affiliation:** Department of Land Management, College of Humanities and Social Sciences, Cheongju University, Cheongju, Republic of Korea
- **ORCID:** [https://orcid.org/0009-0007-6327-2520](https://orcid.org/0009-0007-6327-2520)
- **Version:** `0.2.0` (`2026-12-25`; no version-specific DOI assigned; the v0.1.0 DOI points to the previous model)

---

## 한국어 소개

`bayesian-anomaly-evaluator`는 외계 신호(SETI technosignature) 및 비범한 과학적 이상 현상 주장을 평가하기 위한 **10개 기준 루브릭 + 순차적 베이지안 우도비(LR) 계산기**입니다.

- Rio 2.0의 **영향도($Q$)와 신뢰도($\delta$) 분리 원칙**을 유지합니다.
- 사전등록·다중비교 보정(`C09`) 및 반증 가능성(`C10`) 기준을 추가하고, 상관성 감쇠 계수($\rho = 0.75$)와 항목별/축별 상한을 통해 과신과 이중 계산을 방지합니다.
- 역사적 공개 사례 4건(Wow! Signal, 1I/'Oumuamua, Tabby's Star, `blc1`)을 JSON/YAML 템플릿으로 제공하며, 민감도 분석(사전확률 스윕, LOO, 몬테카를로)과 논문 원고(`paper/paper.tex`, `PAPER.md`)를 포함합니다.

> **v0.2.0:** `artifact_share` ($f_A$, default 0.5) is a neutral assumption, not an empirical estimate; `artifact_share_sweep` over $f_A \in \{0.1, 0.25, 0.5, 0.75, 0.9\}$ is part of the default sensitivity output because the sign of $\log_{10}\mathrm{BF}$ can flip across that grid. C09 stays on the reality axis: the trials factor inflates the false-alarm (artifact) probability, so controlling it is evidence against artifacts, while saying nothing about natural vs. technological origin. Positive evidence against the composite null is not necessarily evidence for technology over natural origin. The DOI below identifies only v0.1.0.
>
> **Changed since v0.1.0:** evidence that a signal is real (C01–C06, C09) and evidence that it is technological (C07, C08) are now separate axes of a three-class model (artifact, natural, technological). C10 is reported but no longer counts as evidence. The archived v0.1.0 release summed all criteria and graded Tabby's Star, a dust-explained case, as "very strong evidence" for technology.

---

## Installation

```bash
git clone https://github.com/ohhyeongeun/bayesian-anomaly-evaluator.git
cd bayesian-anomaly-evaluator
python3 -m pip install -e ".[dev]"
```

## CLI Usage

Evaluate any JSON or YAML case file:

```bash
# Markdown report (default)
anomaly-eval examples/wow_signal.json

# Include prior sweep, leave-one-out, and Monte Carlo sensitivity analysis
anomaly-eval examples/tabbys_star.yaml --sensitivity

# Export structured JSON with custom prior and correlation damping
anomaly-eval examples/oumuamua.json --prior 1e-4 --damping 0.70 --format json --output out.json
```

## Running Tests & Reproducing Figures

```bash
# Run pytest suite
PYTHONPATH=src pytest -v

# Reproduce all publication figures (PDF + 300-DPI PNG)
python3 simulations/generate_figures.py
```

## Building the Companion Paper (LaTeX / arXiv)

```bash
# Generate figures first (required for \includegraphics)
python3 simulations/generate_figures.py

# Compile paper with pdflatex + bibtex (3 passes)
cd paper
pdflatex -interaction=nonstopmode paper.tex
bibtex paper
pdflatex -interaction=nonstopmode paper.tex
pdflatex -interaction=nonstopmode paper.tex
```

For an **arXiv** submission tarball, bundle `paper/paper.tex`, `paper/references.bib` (or generated `paper.bbl`), and `simulations/figures/*.pdf` preserving relative paths.

## Repository Structure

```text
bayesian-anomaly-evaluator/
├── src/anomaly_eval/          # Core rubric, Bayesian engine, I/O, and CLI
├── examples/                  # Illustrative JSON/YAML case studies (Wow!, 'Oumuamua, Tabby's Star, blc1)
├── tests/test_evaluator.py    # Comprehensive pytest suite
├── simulations/
│   ├── generate_figures.py    # Deterministic figure reproduction script
│   └── figures/               # Vector PDF & PNG figures
├── paper/
│   ├── paper.tex              # Companion academic paper (LaTeX)
│   └── references.bib         # Verified BibTeX bibliography (22 entries)
├── PAPER.md                   # Markdown manuscript with Korean summary
├── submission/
│   └── PREPRINT_CHECKLIST.md  # arXiv / Zenodo readiness checklist
├── CITATION.cff               # Software/paper citation metadata (CC-BY-4.0)
├── LICENSE                    # Dual license (MIT code + CC-BY-4.0 paper/figures)
└── pyproject.toml
```

## How to Cite

> Oh, H.-G. (2026). *Bayesian Anomaly Evaluator: Integrating the Rio 2.0 Scale with Calibrated Sequential Likelihood-Ratio Updating* (Version v0.1.0). Zenodo. https://doi.org/10.5281/zenodo.25418467

```bibtex
@software{oh2026bayesiananomaly,
  author       = {Oh, Hyeon-Geun},
  title        = {Bayesian Anomaly Evaluator: Integrating the Rio 2.0 Scale with Calibrated Sequential Likelihood-Ratio Updating},
  year         = {2026},
  version      = {v0.1.0},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.25418467},
  url          = {https://doi.org/10.5281/zenodo.25418467}
}
```

## License

This repository uses a **dual license** (see [LICENSE](LICENSE)):
- **MIT License** for software, CLI, tests, scripts, and example templates (`src/`, `tests/`, `simulations/*.py`, `examples/`, `pyproject.toml`).
- **CC-BY-4.0** for the academic paper, documentation, and generated figures (`paper/`, `PAPER.md`, `simulations/figures/`, `submission/`).

## AI-Assistance Disclosure

Generative AI tools were used to assist with Python scaffolding, unit-test authoring, BibTeX formatting, and bilingual drafting/editing. All scientific framing, citation verification, code review, and final approval remain the sole responsibility of the author (**Hyeon-Geun Oh**).

## Formal Verification (Lean 4)

Core mathematical invariants of the Rio 2.0 axis (`src/anomaly_eval/rubric.py`) and Bayesian updating engine (`src/anomaly_eval/bayesian.py`) are formally verified in pure Lean 4 core (`leanprover/lean4:v4.37.1`, zero Mathlib dependency, zero `sorry`, zero custom `axiom`):

- File: [`Formalization/BayesianRioInvariants.lean`](Formalization/BayesianRioInvariants.lean)
- Key theorems: calibration clamping and neutral-score zeroing (`clampInt_bounds`, `clampInt_mono`, `centered_neutral_zero`), Rio 2.0 `R = Q × δ` bounds and monotonicity (`rio2Score_bounds`, `rio2Score_mono_Q`, `rio2Score_mono_delta`), open-interval posterior bounds (`bayesUpdate_in_open_unit`), identity at `BF = 1`, weak and strict monotonicity in Bayes factor and prior (`bayesUpdate_mono_bf`, `bayesUpdate_strict_mono_bf`, `bayesUpdate_mono_prior`), sequential multiplicativity and commutativity (`bayesUpdate_sequential_mul`, `bayesUpdate_sequential_comm`), and complement symmetry (`bayesUpdate_complement_symmetry`).
- Verify locally: `lean Formalization/BayesianRioInvariants.lean`

---

**중국어판 / 中文译本:** [PDF](paper/paper.zh.pdf) · [LaTeX](paper/paper.zh.tex) — 내용이 다르면 영어판을 따릅니다. 内容如有出入，以英文版为准。
