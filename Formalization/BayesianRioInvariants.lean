/-
  BayesianRioInvariants.lean
  ==========================
  Pure core Lean 4 formalization of the Rio 2.0 consequence/credibility axis
  (`src/anomaly_eval/rubric.py`) and calibrated sequential Bayesian updating
  (`src/anomaly_eval/bayesian.py`).

  Design fidelity:
  - Exact rational/integer arithmetic — zero floating-point approximations,
    zero Mathlib dependency, zero `sorry`, zero custom `axiom`.
  - Proves Rio 2.0 `R = Q × δ` bounds, monotonicity, and boundary identities.
  - Proves Bayesian posterior bounds in `(0, 1)`, identity at `BF = 1`,
    monotonicity and strict monotonicity in Bayes factor / likelihood ratio,
    monotonicity in prior probability, commutativity & multiplicativity of
    sequential updates, complement symmetry, and calibration capping bounds.

  Author: Hyeon-Geun Oh (오현근)
  Affiliation: Department of Land Management, College of Humanities and Social Sciences, Cheongju University
  ORCID: https://orcid.org/0009-0007-6327-2520
  License: MIT
-/

namespace BayesianRio

/-! ### 1. Generic Clamping & Calibration Capping -/

/-- Clamp an integer `x` into `[lo, hi]`. -/
def clampInt (lo hi x : Int) : Int :=
  if x ≤ lo then lo
  else if x ≥ hi then hi
  else x

theorem clampInt_bounds {lo hi : Int} (h : lo ≤ hi) (x : Int) :
    lo ≤ clampInt lo hi x ∧ clampInt lo hi x ≤ hi := by
  unfold clampInt
  split
  · exact ⟨Int.le_refl lo, h⟩
  · split
    · exact ⟨h, Int.le_refl hi⟩
    · constructor <;> omega

theorem clampInt_mono {lo hi x y : Int} (hlo : lo ≤ hi) (hxy : x ≤ y) :
    clampInt lo hi x ≤ clampInt lo hi y := by
  unfold clampInt
  split
  · split
    · omega
    · split <;> omega
  · split
    · split <;> (try split) <;> omega
    · split <;> (try split) <;> omega

theorem clampInt_symm_bounds {cap : Int} (hcap : 0 ≤ cap) (x : Int) :
    -cap ≤ clampInt (-cap) cap x ∧ clampInt (-cap) cap x ≤ cap :=
  clampInt_bounds (by omega) x

/-- Per-item or total `log10(LR)` capping preserves zero at neutral score. -/
theorem clampInt_zero {cap : Int} (hcap : 0 ≤ cap) :
    clampInt (-cap) cap 0 = 0 := by
  unfold clampInt
  split <;> (try split) <;> omega

/-- Centered criterion contribution vanishes at `score = neutral_score`. -/
theorem centered_neutral_zero (maxLr weight neutral : Int) :
    maxLr * weight * (neutral - neutral) = 0 := by
  simp

/-- Correlation damping `ρ ∈ [0, 1]` (scaled as `rhoNum / rhoDen`) weakly
    shrinks absolute contribution magnitude toward zero. -/
theorem damping_shrinks_nat (rhoNum rhoDen mag : Nat) (hrho : rhoNum ≤ rhoDen) :
    rhoNum * mag ≤ rhoDen * mag :=
  Nat.mul_le_mul_right mag hrho

/-! ### 2. Rio 2.0 Consequence Axis `Q` and Score `R = Q × δ` -/

/-- Clipped Rio 2.0 consequence score `Q ∈ [0, 10]` from `q1 + q2 + q3`. -/
def computeRio2Q (q1 q2 q3 : Int) : Int :=
  clampInt 0 10 (q1 + q2 + q3)

theorem computeRio2Q_bounds (q1 q2 q3 : Int) :
    0 ≤ computeRio2Q q1 q2 q3 ∧ computeRio2Q q1 q2 q3 ≤ 10 :=
  clampInt_bounds (by omega) _

theorem computeRio2Q_mono {q1 q2 q3 q1' q2' q3' : Int}
    (h1 : q1 ≤ q1') (h2 : q2 ≤ q2') (h3 : q3 ≤ q3') :
    computeRio2Q q1 q2 q3 ≤ computeRio2Q q1' q2' q3' :=
  clampInt_mono (by omega) (by omega)

/-- Exact credibility factor `δ = num / den ∈ [0, 1]`. -/
structure Delta where
  num  : Nat
  den  : Nat
  hpos : 0 < den
  hle  : num ≤ den

/-- Exact consequence score `Q = num / den ∈ [0, 10]`. -/
structure ConsequenceQ where
  num  : Nat
  den  : Nat
  hpos : 0 < den
  hle  : num ≤ 10 * den

/-- Rio 2.0 score `R = Q × δ` as an exact rational value. -/
structure RioScore where
  num  : Nat
  den  : Nat
  hpos : 0 < den

def rio2Score (q : ConsequenceQ) (d : Delta) : RioScore :=
  ⟨q.num * d.num, q.den * d.den, Nat.mul_pos q.hpos d.hpos⟩

def rioLe (r1 r2 : RioScore) : Prop :=
  r1.num * r2.den ≤ r2.num * r1.den

/-- `R = Q × δ` is bounded in `[0, 10]`. -/
theorem rio2Score_bounds (q : ConsequenceQ) (d : Delta) :
    0 ≤ (rio2Score q d).num ∧ (rio2Score q d).num ≤ 10 * (rio2Score q d).den := by
  unfold rio2Score
  dsimp
  constructor
  · exact Nat.zero_le _
  · have h := Nat.mul_le_mul q.hle d.hle
    have hassoc : 10 * q.den * d.den = 10 * (q.den * d.den) := Nat.mul_assoc 10 q.den d.den
    omega

/-- `R = Q × δ` is weakly increasing in consequence `Q`. -/
theorem rio2Score_mono_Q {q1 q2 : ConsequenceQ} (d : Delta)
    (h : q1.num * q2.den ≤ q2.num * q1.den) :
    rioLe (rio2Score q1 d) (rio2Score q2 d) := by
  unfold rioLe rio2Score
  dsimp
  have h1 : (q1.num * q2.den) * (d.num * d.den) ≤
            (q2.num * q1.den) * (d.num * d.den) :=
    Nat.mul_le_mul_right (d.num * d.den) h
  have hl : (q1.num * d.num) * (q2.den * d.den) =
            (q1.num * q2.den) * (d.num * d.den) := by ac_rfl
  have hr : (q2.num * d.num) * (q1.den * d.den) =
            (q2.num * q1.den) * (d.num * d.den) := by ac_rfl
  omega

/-- `R = Q × δ` is weakly increasing in credibility `δ`. -/
theorem rio2Score_mono_delta (q : ConsequenceQ) {d1 d2 : Delta}
    (h : d1.num * d2.den ≤ d2.num * d1.den) :
    rioLe (rio2Score q d1) (rio2Score q d2) := by
  unfold rioLe rio2Score
  dsimp
  have h1 : (q.num * q.den) * (d1.num * d2.den) ≤
            (q.num * q.den) * (d2.num * d1.den) :=
    Nat.mul_le_mul_left (q.num * q.den) h
  have hl : (q.num * d1.num) * (q.den * d2.den) =
            (q.num * q.den) * (d1.num * d2.den) := by ac_rfl
  have hr : (q.num * d2.num) * (q.den * d1.den) =
            (q.num * q.den) * (d2.num * d1.den) := by ac_rfl
  omega

/-- Zero consequence or zero credibility yields zero Rio 2.0 score. -/
theorem rio2Score_zero_Q (q : ConsequenceQ) (d : Delta) (hq : q.num = 0) :
    (rio2Score q d).num = 0 := by
  simp [rio2Score, hq]

theorem rio2Score_zero_delta (q : ConsequenceQ) (d : Delta) (hd : d.num = 0) :
    (rio2Score q d).num = 0 := by
  simp [rio2Score, hd]

/-! ### 3. Exact Bayesian Odds & Posterior Updating -/

/-- Strictly interior probability `p = num / den ∈ (0, 1)`. -/
structure OpenProb where
  num : Nat
  den : Nat
  hgt : 0 < num
  hlt : num < den

namespace OpenProb

def le (p q : OpenProb) : Prop := p.num * q.den ≤ q.num * p.den
def lt (p q : OpenProb) : Prop := p.num * q.den < q.num * p.den
def eqRat (p q : OpenProb) : Prop := p.num * q.den = q.num * p.den

/-- Complement `1 - p ∈ (0, 1)`. -/
def compl (p : OpenProb) : OpenProb :=
  ⟨p.den - p.num, p.den, Nat.sub_pos_of_lt p.hlt, Nat.sub_lt (Nat.lt_trans p.hgt p.hlt) p.hgt⟩

theorem compl_involutive (p : OpenProb) : eqRat (compl (compl p)) p := by
  unfold eqRat compl
  dsimp
  have h : p.den - (p.den - p.num) = p.num := by
    have := p.hlt
    omega
  rw [h]

end OpenProb

/-- Strictly positive Bayes factor / likelihood ratio `BF = num / den > 0`. -/
structure PosBF where
  num  : Nat
  den  : Nat
  hnum : 0 < num
  hden : 0 < den

namespace PosBF

def one : PosBF := ⟨1, 1, by omega, by omega⟩

def mul (b1 b2 : PosBF) : PosBF :=
  ⟨b1.num * b2.num, b1.den * b2.den,
   Nat.mul_pos b1.hnum b2.hnum,
   Nat.mul_pos b1.hden b2.hden⟩

def inv (b : PosBF) : PosBF := ⟨b.den, b.num, b.hden, b.hnum⟩

def le (b1 b2 : PosBF) : Prop := b1.num * b2.den ≤ b2.num * b1.den
def lt (b1 b2 : PosBF) : Prop := b1.num * b2.den < b2.num * b1.den

end PosBF

/-- Exact Bayesian posterior probability update:
    `P(H1 | E) = (p * BF) / (p * BF + (1 - p))`
              `= (p.num * bf.num) / (p.num * bf.num + (p.den - p.num) * bf.den)`. -/
def bayesUpdate (p : OpenProb) (bf : PosBF) : OpenProb :=
  let a := p.num * bf.num
  let b := (p.den - p.num) * bf.den
  { num := a
    den := a + b
    hgt := Nat.mul_pos p.hgt bf.hnum
    hlt := by
      have hb : 0 < b := Nat.mul_pos (Nat.sub_pos_of_lt p.hlt) bf.hden
      omega }

/-- Posterior always lies strictly inside `(0, 1)`. -/
theorem bayesUpdate_in_open_unit (p : OpenProb) (bf : PosBF) :
    0 < (bayesUpdate p bf).num ∧ (bayesUpdate p bf).num < (bayesUpdate p bf).den :=
  ⟨(bayesUpdate p bf).hgt, (bayesUpdate p bf).hlt⟩

/-- Identity property: updating with `BF = 1` leaves the prior unchanged. -/
theorem bayesUpdate_identity (p : OpenProb) :
    OpenProb.eqRat (bayesUpdate p PosBF.one) p := by
  unfold OpenProb.eqRat bayesUpdate PosBF.one
  dsimp
  have h1 : p.num * 1 = p.num := Nat.mul_one p.num
  have h2 : (p.den - p.num) * 1 = p.den - p.num := Nat.mul_one _
  rw [h1, h2]
  have hsum : p.num + (p.den - p.num) = p.den := Nat.add_sub_of_le (Nat.le_of_lt p.hlt)
  rw [hsum]

/-- Weak monotonicity in Bayes factor / likelihood ratio:
    `BF1 ≤ BF2 → P(H1 | E1) ≤ P(H1 | E2)`. -/
theorem bayesUpdate_mono_bf (p : OpenProb) {b1 b2 : PosBF} (hb : PosBF.le b1 b2) :
    OpenProb.le (bayesUpdate p b1) (bayesUpdate p b2) := by
  unfold OpenProb.le bayesUpdate PosBF.le at *
  dsimp
  let x := p.num
  let y := p.den - p.num
  have hxy : 0 ≤ x * y := Nat.zero_le _
  have h1 : x * y * (b1.num * b2.den) ≤ x * y * (b2.num * b1.den) :=
    Nat.mul_le_mul_left (x * y) hb
  have hleft : x * b1.num * (x * b2.num + y * b2.den) =
               x * b1.num * (x * b2.num) + x * y * (b1.num * b2.den) := by
    rw [Nat.mul_add]
    congr 1
    ac_rfl
  have hright : x * b2.num * (x * b1.num + y * b1.den) =
                x * b1.num * (x * b2.num) + x * y * (b2.num * b1.den) := by
    rw [Nat.mul_add]
    congr 1
    · ac_rfl
    · ac_rfl
  change x * b1.num * (x * b2.num + y * b2.den) ≤ x * b2.num * (x * b1.num + y * b1.den)
  rw [hleft, hright]
  exact Nat.add_le_add_left h1 _

/-- Strict monotonicity in Bayes factor / likelihood ratio:
    `BF1 < BF2 → P(H1 | E1) < P(H1 | E2)`. -/
theorem bayesUpdate_strict_mono_bf (p : OpenProb) {b1 b2 : PosBF} (hb : PosBF.lt b1 b2) :
    OpenProb.lt (bayesUpdate p b1) (bayesUpdate p b2) := by
  unfold OpenProb.lt bayesUpdate PosBF.lt at *
  dsimp
  let x := p.num
  let y := p.den - p.num
  have hy : 0 < y := Nat.sub_pos_of_lt p.hlt
  have hxy : 0 < x * y := Nat.mul_pos p.hgt hy
  have h1 : x * y * (b1.num * b2.den) < x * y * (b2.num * b1.den) :=
    Nat.mul_lt_mul_of_pos_left hb hxy
  have hleft : x * b1.num * (x * b2.num + y * b2.den) =
               x * b1.num * (x * b2.num) + x * y * (b1.num * b2.den) := by
    rw [Nat.mul_add]
    congr 1
    ac_rfl
  have hright : x * b2.num * (x * b1.num + y * b1.den) =
                x * b1.num * (x * b2.num) + x * y * (b2.num * b1.den) := by
    rw [Nat.mul_add]
    congr 1
    · ac_rfl
    · ac_rfl
  change x * b1.num * (x * b2.num + y * b2.den) < x * b2.num * (x * b1.num + y * b1.den)
  rw [hleft, hright]
  exact Nat.add_lt_add_left h1 _

/-- Monotonicity in prior probability: `p1 ≤ p2 → P1(H1 | E) ≤ P2(H1 | E)`. -/
theorem bayesUpdate_mono_prior {p1 p2 : OpenProb} (bf : PosBF) (hp : OpenProb.le p1 p2) :
    OpenProb.le (bayesUpdate p1 bf) (bayesUpdate p2 bf) := by
  unfold OpenProb.le bayesUpdate at *
  dsimp
  let x1 := p1.num
  let x2 := p2.num
  let y1 := p1.den - p1.num
  let y2 := p2.den - p2.num
  have h1 : x1 * p2.den = x1 * (x2 + y2) := by
    congr 1; exact (Nat.add_sub_of_le (Nat.le_of_lt p2.hlt)).symm
  have h2 : x2 * p1.den = x2 * (x1 + y1) := by
    congr 1; exact (Nat.add_sub_of_le (Nat.le_of_lt p1.hlt)).symm
  have hxy : x1 * y2 ≤ x2 * y1 := by
    rw [h1, h2, Nat.mul_add, Nat.mul_add] at hp
    have hcomm : x1 * x2 = x2 * x1 := Nat.mul_comm x1 x2
    omega
  have hmul : (bf.num * bf.den) * (x1 * y2) ≤ (bf.num * bf.den) * (x2 * y1) :=
    Nat.mul_le_mul_left (bf.num * bf.den) hxy
  have hleft : x1 * bf.num * (x2 * bf.num + y2 * bf.den) =
               (x1 * bf.num) * (x2 * bf.num) + (bf.num * bf.den) * (x1 * y2) := by
    rw [Nat.mul_add]
    congr 1
    ac_rfl
  have hright : x2 * bf.num * (x1 * bf.num + y1 * bf.den) =
                (x1 * bf.num) * (x2 * bf.num) + (bf.num * bf.den) * (x2 * y1) := by
    rw [Nat.mul_add]
    congr 1
    · ac_rfl
    · ac_rfl
  change x1 * bf.num * (x2 * bf.num + y2 * bf.den) ≤ x2 * bf.num * (x1 * bf.num + y1 * bf.den)
  rw [hleft, hright]
  exact Nat.add_le_add_left hmul _

/-- Multiplicativity: sequential updating with `BF1` then `BF2` equals a single
    update with `BF1 * BF2`. -/
theorem bayesUpdate_sequential_mul (p : OpenProb) (b1 b2 : PosBF) :
    OpenProb.eqRat (bayesUpdate (bayesUpdate p b1) b2)
                   (bayesUpdate p (PosBF.mul b1 b2)) := by
  unfold OpenProb.eqRat bayesUpdate PosBF.mul
  dsimp
  have hsub : p.num * b1.num + (p.den - p.num) * b1.den - p.num * b1.num =
              (p.den - p.num) * b1.den := by omega
  rw [hsub]
  have hden : (p.den - p.num) * b1.den * b2.den = (p.den - p.num) * (b1.den * b2.den) :=
    Nat.mul_assoc _ _ _
  have hnum : p.num * b1.num * b2.num = p.num * (b1.num * b2.num) :=
    Nat.mul_assoc _ _ _
  rw [hden, hnum]

/-- Order-invariance (commutativity) of sequential Bayesian updating. -/
theorem bayesUpdate_sequential_comm (p : OpenProb) (b1 b2 : PosBF) :
    OpenProb.eqRat (bayesUpdate (bayesUpdate p b1) b2)
                   (bayesUpdate (bayesUpdate p b2) b1) := by
  unfold OpenProb.eqRat bayesUpdate
  dsimp
  have hsub1 : p.num * b1.num + (p.den - p.num) * b1.den - p.num * b1.num =
               (p.den - p.num) * b1.den := by omega
  have hsub2 : p.num * b2.num + (p.den - p.num) * b2.den - p.num * b2.num =
               (p.den - p.num) * b2.den := by omega
  rw [hsub1, hsub2]
  have hl : p.num * b1.num * b2.num = p.num * b2.num * b1.num := by ac_rfl
  have hr : (p.den - p.num) * b1.den * b2.den = (p.den - p.num) * b2.den * b1.den := by ac_rfl
  rw [hl, hr]

/-- Complement symmetry: updating `1 - p` with `BF⁻¹` gives `1 - P(H1 | E)`. -/
theorem bayesUpdate_complement_symmetry (p : OpenProb) (bf : PosBF) :
    OpenProb.eqRat (bayesUpdate (OpenProb.compl p) (PosBF.inv bf))
                   (OpenProb.compl (bayesUpdate p bf)) := by
  unfold OpenProb.eqRat bayesUpdate OpenProb.compl PosBF.inv
  dsimp
  have h1 : p.den - (p.den - p.num) = p.num := by
    have := p.hlt
    omega
  have h2 : p.num * bf.num + (p.den - p.num) * bf.den - p.num * bf.num =
            (p.den - p.num) * bf.den := by omega
  rw [h1, h2]
  rw [Nat.add_comm ((p.den - p.num) * bf.den) (p.num * bf.num)]


/-! ### 4. Three-Class Combination: Saturation Bound and Monotonicity

    `threeClassBF f lr lo = lr * lo / (f + (1 - f) * lr)` in exact rationals,
    where `f = f.num / f.den` is the artifact share of the null prior.
    In log10 terms the saturation bound below is
    `log10 BF <= log10 lo - log10 (1 - f)`. -/

/-- Exact three-class Bayes factor `L_R * L_O / (f_A + (1 - f_A) * L_R)`. -/
def threeClassBF (f : OpenProb) (lr lo : PosBF) : PosBF :=
  ⟨f.den * lr.num * lo.num,
   lo.den * (f.num * lr.den + (f.den - f.num) * lr.num),
   Nat.mul_pos (Nat.mul_pos (Nat.lt_trans f.hgt f.hlt) lr.hnum) lo.hnum,
   Nat.mul_pos lo.hden (Nat.add_pos_left (Nat.mul_pos f.hgt lr.hden) _)⟩

/-- Saturation bound: `BF <= L_O / (1 - f_A)`, however strong the reality
    evidence `L_R` is. -/
theorem threeClassBF_le_saturation (f : OpenProb) (lr lo : PosBF) :
    PosBF.le (threeClassBF f lr lo)
      ⟨lo.num * f.den, lo.den * (f.den - f.num),
       Nat.mul_pos lo.hnum (Nat.lt_trans f.hgt f.hlt),
       Nat.mul_pos lo.hden (Nat.sub_pos_of_lt f.hlt)⟩ := by
  unfold PosBF.le threeClassBF
  dsimp
  have hcore : lr.num * (f.den - f.num) ≤
      f.num * lr.den + (f.den - f.num) * lr.num := by
    have h : lr.num * (f.den - f.num) = (f.den - f.num) * lr.num := Nat.mul_comm _ _
    omega
  have hmul := Nat.mul_le_mul_left (f.den * lo.num * lo.den) hcore
  have hleft : f.den * lr.num * lo.num * (lo.den * (f.den - f.num)) =
      (f.den * lo.num * lo.den) * (lr.num * (f.den - f.num)) := by ac_rfl
  have hright : lo.num * f.den *
        (lo.den * (f.num * lr.den + (f.den - f.num) * lr.num)) =
      (f.den * lo.num * lo.den) *
        (f.num * lr.den + (f.den - f.num) * lr.num) := by ac_rfl
  rw [hleft, hright]
  exact hmul

/-- Monotonicity in reality evidence: stronger `L_R` never lowers the
    three-class Bayes factor. -/
theorem threeClassBF_mono_reality (f : OpenProb) {lr1 lr2 : PosBF} (lo : PosBF)
    (h : PosBF.le lr1 lr2) :
    PosBF.le (threeClassBF f lr1 lo) (threeClassBF f lr2 lo) := by
  unfold PosBF.le threeClassBF at *
  dsimp
  have hcore : lr1.num * (f.num * lr2.den + (f.den - f.num) * lr2.num) ≤
      lr2.num * (f.num * lr1.den + (f.den - f.num) * lr1.num) := by
    have h1 : f.num * (lr1.num * lr2.den) ≤ f.num * (lr2.num * lr1.den) :=
      Nat.mul_le_mul_left f.num h
    have e1 : lr1.num * (f.num * lr2.den + (f.den - f.num) * lr2.num) =
        f.num * (lr1.num * lr2.den) + (f.den - f.num) * (lr1.num * lr2.num) := by
      rw [Nat.mul_add]; congr 1 <;> ac_rfl
    have e2 : lr2.num * (f.num * lr1.den + (f.den - f.num) * lr1.num) =
        f.num * (lr2.num * lr1.den) + (f.den - f.num) * (lr1.num * lr2.num) := by
      rw [Nat.mul_add]; congr 1 <;> ac_rfl
    rw [e1, e2]
    exact Nat.add_le_add_right h1 _
  have hmul := Nat.mul_le_mul_left (f.den * lo.num * lo.den) hcore
  have hleft : f.den * lr1.num * lo.num *
        (lo.den * (f.num * lr2.den + (f.den - f.num) * lr2.num)) =
      (f.den * lo.num * lo.den) *
        (lr1.num * (f.num * lr2.den + (f.den - f.num) * lr2.num)) := by ac_rfl
  have hright : f.den * lr2.num * lo.num *
        (lo.den * (f.num * lr1.den + (f.den - f.num) * lr1.num)) =
      (f.den * lo.num * lo.den) *
        (lr2.num * (f.num * lr1.den + (f.den - f.num) * lr1.num)) := by ac_rfl
  rw [hleft, hright]
  exact hmul

end BayesianRio
