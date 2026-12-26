"""Formal 10-criterion anomaly evaluation rubric and Rio 2.0 consequence axis.

References:
    - Almar & Tarter (2011), Acta Astronautica 68, 358-361.
    - Forgan et al. (2019), International Journal of Astrobiology 18(4), 336-344.
    - Sheikh et al. (2021), Nature Astronomy 5(11), 1153-1162.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class CriterionDef:
    """Definition of a single criterion in the 10-criterion rubric."""

    id: str
    section: str  # "A", "B", "C", or "D"
    name: str
    name_ko: str
    description: str
    max_log10_lr: float  # Alpha_i: max |log10(LR)| at score 0 or 10 with weight 1.0
    # Which comparison the criterion informs:
    #   "reality": real astrophysical signal vs. artifact/RFI
    #   "origin":  technological vs. natural origin, given a real signal
    #   "quality": how testable the claim is; reported, but it is not evidence for H1
    role: str = "reality"


CRITERIA: Tuple[CriterionDef, ...] = (
    # Section A: Phenomenological Reality & Reproducibility
    CriterionDef(
        id="C01",
        section="A",
        name="Signal-to-Noise & Measurement Precision",
        name_ko="신호대잡음비 및 측정 정밀도",
        description=(
            "Statistical significance, calibrated uncertainty budget, and "
            "robustness of detection relative to baseline noise."
        ),
        max_log10_lr=0.8,
    ),
    CriterionDef(
        id="C02",
        section="A",
        name="Temporal Persistence & Repeatability",
        name_ko="시간적 지속성 및 재현성",
        description=(
            "Consistency across multiple epochs or sustained observation windows "
            "rather than a single transient detection."
        ),
        max_log10_lr=1.0,
    ),
    CriterionDef(
        id="C03",
        section="A",
        name="Independent Multi-Instrument Verification",
        name_ko="독립적 다중 관측기기 검증",
        description=(
            "Confirmation by independent facilities, detectors, or research teams "
            "using distinct instrumental systematics."
        ),
        max_log10_lr=1.2,
    ),
    # Section B: Instrumental & Data-Pipeline Exclusion
    CriterionDef(
        id="C04",
        section="B",
        name="Instrumental Diagnostics & Control Checks",
        name_ko="기기 진단 및 대조군 검증",
        description=(
            "On-source/off-source cadence tests, calibration logs, sidelobe "
            "modeling, and blank-sky control checks."
        ),
        max_log10_lr=1.0,
    ),
    CriterionDef(
        id="C05",
        section="B",
        name="Data-Pipeline Transparency & Reproducibility",
        name_ko="데이터 파이프라인 투명성 및 재현성",
        description=(
            "Availability of raw data, open reduction code, and independent "
            "re-analysis ruling out software or processing artifacts."
        ),
        max_log10_lr=0.7,
    ),
    # Section C: Natural & Anthropogenic Exclusion
    CriterionDef(
        id="C06",
        section="C",
        name="Anthropogenic & RFI Exclusion",
        name_ko="인위적 간섭(RFI) 배제",
        description=(
            "Exclusion of terrestrial radio-frequency interference, satellites, "
            "aircraft, intermodulation combs, and local electronic leakage."
        ),
        max_log10_lr=1.3,
    ),
    CriterionDef(
        id="C07",
        section="C",
        name="Natural-Model Exhaustion",
        name_ko="기존 자연 현상 모델 배제",
        description=(
            "Degree of quantitative tension between observations and all known "
            "astrophysical, geophysical, or biological baseline models."
        ),
        max_log10_lr=1.2,
        role="origin",
    ),
    CriterionDef(
        id="C08",
        section="C",
        name="Extraordinary-Hypothesis Specificity",
        name_ko="가설 특이성 및 형태학적 일치도",
        description=(
            "Specificity with which the observed morphology matches predictions "
            "of the extraordinary/technosignature hypothesis over ad hoc tweaks."
        ),
        max_log10_lr=1.0,
        role="origin",
    ),
    # Section D: Epistemic Calibration & Bias Controls
    # C09 stays on the reality axis (not "quality" like C10): the trials factor
    # inflates the false-alarm (artifact) probability, so controlling it is
    # evidence against A, even though it says nothing about N vs. T.
    CriterionDef(
        id="C09",
        section="D",
        name="Pre-Registration & Look-Elsewhere Control",
        name_ko="사전등록 및 다중비교 보정",
        description=(
            "Explicit correction for trials factor, exploratory data selection, "
            "and confirmation-bias risks (Ioannidis 2005; Wagenmakers et al. 2011)."
        ),
        max_log10_lr=0.9,
    ),
    CriterionDef(
        id="C10",
        section="D",
        name="Falsifiability & Discriminative Predictions",
        name_ko="반증 가능성 및 판별적 예측력",
        description=(
            "Clarity of sharp, pre-committed follow-up predictions that cleanly "
            "discriminate H1 (extraordinary) from H0 (mundane/natural)."
        ),
        max_log10_lr=0.7,
        role="quality",
    ),
)

CRITERIA_BY_ID: Dict[str, CriterionDef] = {c.id: c for c in CRITERIA}


@dataclass(frozen=True)
class ConsequenceInputs:
    """Rio 2.0 consequence (Q) components (Forgan et al., 2019).

    Attributes:
        q1_distance: Estimated distance score in [0, 4].
            4 = < 1 light-day (Solar System), 3 = light-days to ~1 ly,
            2 = 1 to tens of ly, 1 = hundreds to thousands of ly, 0 = longer/unknown.
        q2_communication: Prospects for study/communication in [0, 4].
        q3_awareness: Sender awareness/intent of humanity in [-1, 2].
    """

    q1_distance: float
    q2_communication: float
    q3_awareness: float

    def validate(self) -> None:
        if not (0.0 <= self.q1_distance <= 4.0):
            raise ValueError(f"q1_distance must be in [0, 4], got {self.q1_distance}")
        if not (0.0 <= self.q2_communication <= 4.0):
            raise ValueError(
                f"q2_communication must be in [0, 4], got {self.q2_communication}"
            )
        if not (-1.0 <= self.q3_awareness <= 2.0):
            raise ValueError(f"q3_awareness must be in [-1, 2], got {self.q3_awareness}")


def compute_rio2_q(consequence: ConsequenceInputs) -> float:
    """Compute clipped Rio 2.0 consequence score Q in [0, 10]."""
    consequence.validate()
    raw = consequence.q1_distance + consequence.q2_communication + consequence.q3_awareness
    return max(0.0, min(10.0, float(raw)))


def rio2_credibility_from_abc(a_score: float, b_score: float, c_score: float) -> Tuple[float, float]:
    """Compute Rio 2.0 J and delta from section scores A, B, C in [0, 10].

    Following Forgan et al. (2019):
        J = A + B + C - 20
        2 * log10(delta) + 10 = J  =>  delta = 10^((J - 10) / 2)
    Here delta is clipped to [0.0, 1.0] and J to [-inf, 10.0] (with floor 0 for reporting
    compatibility when A + B + C <= 20, while retaining exact delta = 10^((J-10)/2)).
    """
    for label, val in (("A", a_score), ("B", b_score), ("C", c_score)):
        if not (0.0 <= val <= 10.0):
            raise ValueError(f"Rio 2.0 section {label} must be in [0, 10], got {val}")
    j_raw = (a_score + b_score + c_score) - 20.0
    delta = 10.0 ** ((j_raw - 10.0) / 2.0)
    delta = max(0.0, min(1.0, delta))
    return j_raw, delta


@dataclass(frozen=True)
class CriterionScore:
    """Evaluator score for one rubric criterion."""

    criterion_id: str
    score: float  # [0, 10], where 5.0 is evidentially neutral
    weight: float = 1.0  # [0, 1], availability/reliability weight (0 = untested/missing)
    rationale: str = ""

    def validate(self) -> None:
        if self.criterion_id not in CRITERIA_BY_ID:
            raise ValueError(f"Unknown criterion_id: {self.criterion_id}")
        if not (0.0 <= self.score <= 10.0):
            raise ValueError(
                f"Score for {self.criterion_id} must be in [0, 10], got {self.score}"
            )
        if not (0.0 <= self.weight <= 1.0):
            raise ValueError(
                f"Weight for {self.criterion_id} must be in [0, 1], got {self.weight}"
            )


@dataclass
class AnomalyCase:
    """Complete input specification for an anomaly/signal evaluation."""

    case_id: str
    title: str
    category: str
    summary: str
    consequence: ConsequenceInputs
    scores: List[CriterionScore]
    prior_probability: float = 1e-5
    references: List[str] = field(default_factory=list)
    notes: str = ""
    is_illustrative: bool = True

    def validate(self) -> None:
        self.consequence.validate()
        if not (0.0 < self.prior_probability < 1.0):
            raise ValueError(
                f"prior_probability must be strictly in (0, 1), got {self.prior_probability}"
            )
        seen = set()
        for cs in self.scores:
            cs.validate()
            if cs.criterion_id in seen:
                raise ValueError(f"Duplicate criterion_id: {cs.criterion_id}")
            seen.add(cs.criterion_id)
        missing = sorted(set(CRITERIA_BY_ID.keys()) - seen)
        if missing:
            raise ValueError(f"Missing required criteria: {missing}")

    def score_map(self) -> Dict[str, CriterionScore]:
        return {cs.criterion_id: cs for cs in self.scores}
