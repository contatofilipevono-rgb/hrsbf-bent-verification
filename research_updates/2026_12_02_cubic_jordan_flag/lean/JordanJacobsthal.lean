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

end JordanJacobsthal
