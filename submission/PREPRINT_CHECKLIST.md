# Preprint & Archival Submission Checklist

Repository: `https://github.com/ohhyeongeun/bayesian-anomaly-evaluator`
Author: Hyeon-Geun Oh (오현근), Department of Land Management, College of Humanities and Social Sciences, Cheongju University
ORCID: `https://orcid.org/0009-0007-6327-2520`
Version: `0.1.0` | Date: `2026-12-19`

## Pre-Submission Verification

- [x] `pyproject.toml` configured with `anomaly-eval` CLI entry point.
- [x] 10-criterion rubric formalized in `src/anomaly_eval/rubric.py` (Rio 2.0 + Section D epistemic controls).
- [x] Calibrated Bayesian updating & sensitivity analysis implemented in `src/anomaly_eval/bayesian.py`.
- [x] Illustrative historical case studies created (`examples/wow_signal.json`, `oumuamua.json`, `tabbys_star.yaml`, `blc1.json`).
- [x] `pytest -v` passes 100% locally.
- [x] Figures reproducible via `python3 simulations/generate_figures.py`.
- [x] All references in `paper/references.bib` verified against primary/official sources (zero fabricated citations).
- [x] `paper/paper.tex` compiles cleanly via `pdflatex` + `bibtex` + `pdflatex` × 2 (0 errors, 0 undefined citations).
- [x] Canonical author metadata consistent across `paper/paper.tex`, `PAPER.md`, `README.md`, and `CITATION.cff`.
- [x] `CITATION.cff` uses single SPDX string `license: "CC-BY-4.0"`.
- [x] Dual license (`MIT` code + `CC-BY-4.0` paper/figures) documented in `LICENSE` and `README.md`.
- [x] Explicit AI-assistance disclosure included in `paper/paper.tex`, `PAPER.md`, and `README.md`.

## Pending Manual Steps (Not Executed Automatically)

- [ ] Review PDF layout visually before uploading to arXiv / EarthArXiv / Astro-ph.IM.
- [ ] Run `python3 simulations/generate_figures.py` locally if bundling figures into an arXiv submission tarball.
- [ ] Enable GitHub–Zenodo integration and tag `v0.1.0` release when ready to mint a persistent DOI (**do not publish Zenodo yet**).
- [ ] Optionally solicit independent peer scoring on the 4 illustrative cases to quantify inter-rater reliability ($\kappa$ / ICC).
