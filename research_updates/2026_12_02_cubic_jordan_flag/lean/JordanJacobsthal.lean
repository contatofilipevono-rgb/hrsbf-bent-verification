import Mathlib

/-! First lemmas for the Jordan–Jacobsthal formalization. -/

namespace JordanJacobsthal

section Flags

variable {A : Type*} [AddCommGroup A]

/-- Layer condition used in the Jordan construction, written with subtraction
so this lemma works for any abelian group. -/
def StrictPerturbation (V : ℕ → AddSubgroup A) (f : A → A) : Prop :=
  ∀ r t h, h ∈ V (r + 1) → f (t + h) - f t - h ∈ V r

theorem injective_of_strictPerturbation
    (V : ℕ → AddSubgroup A) (f : A → A)
    (hV : ∀ h : A, h ≠ 0 → ∃ r, h ∈ V (r + 1) ∧ h ∉ V r)
    (hf : StrictPerturbation V f) : Function.Injective f := by
  intro x y hxy
  by_contra hne
  have hn : x - y ≠ 0 := sub_ne_zero.mpr hne
  obtain ⟨r, hr, hr'⟩ := hV (x - y) hn
  have h := hf r y (x - y) hr
  have hs : y + (x - y) = x := by abel
  rw [hs, hxy, sub_self, zero_sub] at h
  exact hr' (by simpa only [neg_neg] using (V r).neg_mem h)

theorem injective_of_exhaustiveFlag
    (V : ℕ → AddSubgroup A) (f : A → A)
    (hzero : V 0 = ⊥) (hex : ∀ h : A, ∃ r, h ∈ V r)
    (hf : StrictPerturbation V f) : Function.Injective f := by
  classical
  apply injective_of_strictPerturbation V f _ hf
  intro h hn
  have hm : h ∈ V (Nat.find (hex h)) := Nat.find_spec (hex h)
  cases he : Nat.find (hex h) with
  | zero =>
      rw [he, hzero] at hm
      exact (hn (by simpa using hm)).elim
  | succ r =>
      refine ⟨r, ?_, ?_⟩
      · simpa only [he, Nat.succ_eq_add_one] using hm
      · intro hr
        have hle := Nat.find_min' (hex h) hr
        omega

end Flags

section Walsh

open scoped BigOperators

variable {A B : Type*} [Fintype A] [Fintype B] [DecidableEq A]

/-- Once the sum in the first fibre is evaluated, a unique image under the
slope permutation leaves a single signed contribution. -/
theorem walsh_from_fibre
    (f : B → A) (χ : A → A → ℤ) (ε : B → ℤ)
    (hf : Function.Bijective f)
    (hχ : ∀ u v, (∑ x, χ x u * χ x v) =
      if u = v then (Fintype.card A : ℤ) else 0)
    (u : A) :
    ∃ y : B, f y = u ∧
      (∑ z, (∑ x, χ x u * χ x (f z)) * ε z) =
        (Fintype.card A : ℤ) * ε y := by
  classical
  obtain ⟨y, hy⟩ := hf.2 u
  refine ⟨y, hy, ?_⟩
  calc
    _ = (∑ z : B, if z = y then (Fintype.card A : ℤ) * ε z else 0) := by
      apply Finset.sum_congr rfl
      intro z _
      rw [hχ]
      by_cases hz : z = y
      · subst z
        simp [hy]
      · have hne : u ≠ f z := by
          intro he
          exact hz (hf.1 (he.symm.trans hy.symm))
        simp [hz, hne]
    _ = _ := by simp

end Walsh

section Filtration

open scoped BigOperators

/-- The dimension argument used to remove possible hidden filtration jumps. -/
theorem equal_layers_of_equal_sum {ι : Type*} [Fintype ι]
    (a b : ι → ℕ) (hle : ∀ i, a i ≤ b i)
    (hsum : (∑ i, a i) = ∑ i, b i) : a = b := by
  classical
  funext i
  apply le_antisymm (hle i)
  by_contra hn
  have hlt : a i < b i := by omega
  have hs : (∑ j, a j) < ∑ j, b j :=
    Finset.sum_lt_sum (fun j _ => hle j) ⟨i, Finset.mem_univ i, hlt⟩
  omega

end Filtration

/-- Arithmetic assembly with the denominators cleared. The geometric
dimension and its component ranks are inputs to this lemma. -/
theorem scaled_dimension
    (m s linear quadratic rank phase : ℤ)
    (hl : 2 * linear = m - 2)
    (hq : 4 * quadratic = m * (m - 2))
    (hr : 12 * rank = m ^ 2 - 4 * m + 2 + 2 * s)
    (hp : 6 * phase = m ^ 2 + 14) :
    6 * (linear + quadratic - rank + phase) = 2 * m ^ 2 + 2 * m + 7 - s := by
  linarith only [hl, hq, hr, hp]

#print axioms injective_of_exhaustiveFlag
#print axioms walsh_from_fibre
#print axioms equal_layers_of_equal_sum
#print axioms scaled_dimension

section BinaryWalsh

open scoped BigOperators

abbrev Word (m : ℕ) := Fin m → ZMod 2

def dot {m : ℕ} (x u : Word m) : ZMod 2 := ∑ i, x i * u i

def sign (x : ZMod 2) : ℤ := if x = 0 then 1 else -1

theorem sign_add (x y : ZMod 2) : sign (x + y) = sign x * sign y := by
  fin_cases x <;> fin_cases y <;> decide

theorem dot_add_left {m : ℕ} (x y u : Word m) :
    dot (x + y) u = dot x u + dot y u := by
  simp only [dot, Pi.add_apply, add_mul, Finset.sum_add_distrib]

theorem dot_add_right {m : ℕ} (x u v : Word m) :
    dot x (u + v) = dot x u + dot x v := by
  simp only [dot, Pi.add_apply, mul_add, Finset.sum_add_distrib]

theorem char_sum {m : ℕ} (u : Word m) :
    (∑ x : Word m, sign (dot x u)) =
      if u = 0 then (Fintype.card (Word m) : ℤ) else 0 := by
  classical
  by_cases hu : u = 0
  · simp [hu, dot, sign]
  · have hx : ∃ i : Fin m, u i ≠ 0 := by
      by_contra! hn
      exact hu (funext hn)
    obtain ⟨i, hi⟩ := hx
    let w : Word m := fun j => if j = i then 1 else 0
    have hwi : dot w u = u i := by
      simp [dot, w, ite_mul]
    have hw : sign (dot w u) = -1 := by simp [hwi, sign, hi]
    let e : Word m ≃ Word m := Equiv.addRight w
    have hs : (∑ x : Word m, sign (dot x u)) =
        -(∑ x : Word m, sign (dot x u)) := by
      calc
        _ = ∑ x : Word m, sign (dot (e x) u) :=
          (e.sum_comp (fun x => sign (dot x u))).symm
        _ = _ := by
          change (∑ x : Word m, sign (dot (x + w) u)) = _
          simp [dot_add_left, sign_add, hw]
    simp only [if_neg hu]
    omega

theorem character_orthogonality {m : ℕ} (u v : Word m) :
    (∑ x : Word m, sign (dot x u) * sign (dot x v)) =
      if u = v then (Fintype.card (Word m) : ℤ) else 0 := by
  classical
  have h : u + v = 0 ↔ u = v := by
    constructor
    · intro h
      funext i
      have hi : u i + v i = 0 := congrFun h i
      revert hi
      generalize u i = a
      generalize v i = b
      fin_cases a <;> fin_cases b <;> decide
    · rintro rfl
      funext i
      change u i + u i = 0
      generalize u i = a
      fin_cases a <;> decide
  simpa only [← sign_add, ← dot_add_right, char_sum, h]

/-- Absolute value of the actual binary Walsh sum of the fibre construction. -/
theorem binary_mm_abs {m : ℕ} (f : Word m → Word m) (c : Word m → ZMod 2)
    (hf : Function.Bijective f) (u v : Word m) :
    |∑ t : Word m, ∑ s : Word m, sign (dot s u + dot s (f t) + (c t + dot t v))| =
      (Fintype.card (Word m) : ℤ) := by
  classical
  have hfib := walsh_from_fibre f (fun x p => sign (dot x p))
    (fun t => sign (c t + dot t v)) hf character_orthogonality u
  obtain ⟨y, _, hy⟩ := hfib
  have hs : (∑ t : Word m, ∑ s : Word m,
      sign (dot s u + dot s (f t) + (c t + dot t v))) =
      (Fintype.card (Word m) : ℤ) * sign (c y + dot y v) := by
    simpa only [sign_add, Finset.sum_mul] using hy
  rw [hs, abs_mul, abs_of_nonneg (by positivity : (0 : ℤ) ≤ Fintype.card (Word m))]
  by_cases h : c y + dot y v = 0 <;> simp [sign, h]

end BinaryWalsh

#print axioms binary_mm_abs

end JordanJacobsthal
