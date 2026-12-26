# Integrating the Rio 2.0 Scale with Calibrated Sequential Bayesian Updating for Evaluating Extraordinary Scientific Claims

- **Author:** Hyeon-Geun Oh (오현근)
- **Affiliation:** Department of Land Management, College of Humanities and Social Sciences, Cheongju University, Cheongju, Republic of Korea
- **ORCID:** https://orcid.org/0009-0007-6327-2520
- **Version:** `0.2.0` (`2026-12-25`; no version-specific DOI assigned; the v0.1.0 DOI points to the previous model)
- **Repository:** https://github.com/ohhyeongeun/bayesian-anomaly-evaluator
- **License:** Dual — `MIT` (software/code/tests) + `CC-BY-4.0` (paper/documentation/figures)

## Abstract

Claims of extraterrestrial technosignatures and extraordinary scientific anomalies often suffer from base-rate neglect, confirmation bias, and conflation of impact with credibility. Building on the Rio 2.0 scale (Forgan et al., 2019), we present `bayesian-anomaly-evaluator`, an open-source Python package and companion paper that formalizes a 10-criterion anomaly evaluation rubric mapped to capped, correlation-damped **elicited pseudo-Bayes factors** in a three-class model (artifact, natural, technological) (ordinal/linear rubric mappings, not generative forward-model likelihood ratios). Classical Rio 2.0 section values ($A, B, C$) are computed as weighted-mean proxies over the custom 10-criterion rubric rather than verbatim Forgan et al. (2019) questionnaire scores. Independent per-criterion Monte Carlo draws likely underestimate inter-rater spread under correlated rater bias, and any companion Lean 4 formalization certifies **internal logical invariants** only rather than external empirical validity. Starting from an explicit prior probability $P(H_1)$, the framework computes both classical Rio 2.0 indices ($Q, J, \delta, R$) and a Bayesian-Calibrated Rio Index ($R_{\mathrm{Bayes}} = Q \times P(H_1 \mid D)$), accompanied by prior sweeps, leave-one-out criterion influence, and deterministic Monte Carlo uncertainty intervals.

## 한국어 요약 (Korean Summary)

본 연구와 오픈소스 소프트웨어 `bayesian-anomaly-evaluator`는 외계 기술서명(technosignature) 및 비범한 과학적 이상 현상(anomaly) 주장을 객관적이고 재현 가능하게 평가하기 위해 **Rio 2.0 척도**(Forgan et al., 2019)와 **보정된 순차적 베이지안 우도비(likelihood ratio) 갱신**을 결합한 10개 기준 평가 프레임워크를 제시합니다.

- **영향도($Q$)와 신뢰도($\delta$)의 분리:** Rio 2.0의 구조를 유지하면서 기존 섹션 A(현상의 실재성), B(기기 오류 배제), C(자연·인위적 요인 배제)에 더해 섹션 D(사전등록·다중비교 보정 및 반증 가능성, Ioannidis 2005; Wagenmakers et al. 2011)를 추가하여 총 10개 평가 기준(`C01`–`C10`)을 정형화했습니다.
- **3계층 모형(v0.1.0 이후 개정):** 신호의 실재성 증거(`C01`–`C06`, `C09`)와 기술적 기원 증거(`C07`, `C08`)를 분리합니다. 실재성 증거는 자연 기원과 기술 기원을 구별하지 않습니다. 다만 오류·간섭을 포함하는 복합 귀무가설과 비교하면, 기원 증거가 중립일 때 기본값 $f_A=0.5$에서 유사 베이즈 인자를 최대 2배까지 높일 수 있습니다. 반증 가능성(`C10`)은 표시만 하고 증거로 세지 않습니다.
- **편향 방지 보정:** 항목별 $\log_{10}(\mathrm{LR})$ 상한(`per_item_log10_cap = 1.5`), 기준 간 상관성을 반영한 감쇠 계수(`correlation_damping = 0.75`), 축별 상한(`total_log10_cap = 8.0`)을 적용하여 이중 계산과 과신을 완화합니다.
- **민감도 분석:** 사전확률 스윕($10^{-9} \sim 10^{-1}$), 하나 제외(LOO) 영향도 분석, 결정론적 몬테카를로 불확실성 전파($N=2000$, $\sigma_s=1.0$)를 기본 제공합니다.
- **역사적 예시 사례 결과($p_0 = 10^{-5}$, $\rho = 0.75$):**

| Case Study | $Q$ | $R_{\mathrm{Rio2}}$ | 실재성 $\log_{10}L_R$ | 기원 $\log_{10}L_O$ | $\log_{10}\mathrm{BF}_{\mathrm{cal}}$ | $2\ln\mathrm{BF}$ | $P(H_1 \mid D)$ |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Wow! Signal (1977) | 1.50 | `9.57e-09` | `-1.346` | `+0.468` | `-0.596` | `-2.74` | `2.54e-06` |
| 1I/'Oumuamua (2017) | 3.50 | `3.85e-05` | `+2.219` | `-0.405` | `-0.107` | `-0.49` | `7.82e-06` |
| Tabby's Star (2016) | 1.50 | `7.66e-05` | `+3.293` | `-0.900` | `-0.599` | `-2.76` | `2.52e-06` |
| blc1 (2020/2021) | 4.50 | `1.42e-09` | `-1.073` | `-1.170` | `-1.977` | `-9.10` | `1.06e-07` |

**$f_A$ 민감도:** $f_A = 0.5$는 실증값이 아닌 중립 가정이며, $\log_{10}\mathrm{BF}$의 부호가 뒤집힐 수 있습니다.

| Case | $f_A=0.1$ | $0.25$ | $0.5$ | $0.75$ | $0.9$ |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Wow! Signal | `-0.03` | `-0.33` | `-0.60` | `-0.76` | `-0.83` |
| 1I/'Oumuamua | `-0.36` | `-0.28` | `-0.11` | `+0.19` | `+0.57` |
| Tabby's Star | `-0.85` | `-0.78` | `-0.60` | `-0.30` | `+0.10` |
| blc1 | `-1.49` | `-1.74` | `-1.98` | `-2.13` | `-2.20` |

`C09`(사전등록·다중비교)는 품질 축이 아니라 실재성 축에 둡니다. 시행 횟수(trial factor)는 거짓 경보, 즉 인공물 확률을 부풀리므로 이를 통제하는 것은 $A$에 대한 반대 증거이기 때문입니다. 다만 $N$ 대 $T$에 대해서는 아무것도 말하지 않습니다.

기본 보정값($f_A=0.5$)에서 네 사례 모두 복합 귀무가설 대비 기술 기원의 유사 베이즈 인자가 1보다 작았습니다. 이 결과는 오류·간섭의 비중에 의존합니다. $f_A=0.9$에서는 오우무아무아와 태비의 별이 1을 넘지만, 이는 자연 기원과 기술 기원을 직접 구분하는 새로운 관측 증거가 아닙니다. 모든 기준을 한 값으로 더하던 v0.1.0에서는 먼지로 설명되는 Tabby's Star가 기술 기원의 "매우 강한 증거"($2\ln\mathrm{BF} = +12.23$)로 판정되는 오류가 있었습니다.

## Full Manuscript & Bibliography

- LaTeX source: `paper/paper.tex`
- Verified BibTeX bibliography (22 entries): `paper/references.bib`
- Reproducible figures: `python3 simulations/generate_figures.py` → `simulations/figures/fig1_sequential_bf.pdf`, `fig2_prior_sensitivity.pdf`, `fig3_consequence_vs_bf.pdf`

## AI-Assistance Disclosure

Generative AI tools assisted with software implementation scaffolding, unit-test authoring, BibTeX formatting, and bilingual drafting/editing. All scientific framing, citation verification, code review, and final approval remain the sole responsibility of the author (**Hyeon-Geun Oh**).

In the revision of 26 December 2026, Claude (Anthropic) was used to check the bibliographic records against Crossref, to compile the Lean file (Lean 4.37.1, exit code 0), and to draft the added source notes.
