/-
  JordanFlag/F2LinAlg.lean
  Self-contained finite F_2-vector space cardinality, Rank-Nullity,
  character-orthogonality adjoint rank equality, and cyclic coboundary lemmas.
  Zero Mathlib dependency, zero sorry, kernel-verified in Lean 4.19.0.
-/

import JordanFlag.Basic
import JordanFlag.Bentness

namespace JordanFlag

/-- Uniform classical Bool decision (avoids Decidable instance mismatches). -/
noncomputable def decP (P : Prop) : Bool := @decide P (Classical.propDecidable P)

/-- Uniform classical 0/1 Int indicator. -/
noncomputable def indP (P : Prop) : Int := @ite Int P (Classical.propDecidable P) 1 0

theorem decP_true {P : Prop} (h : P) : decP P = true := by
  unfold decP; exact @decide_eq_true P (Classical.propDecidable P) h

theorem decP_false {P : Prop} (h : ¬ P) : decP P = false := by
  unfold decP; exact @decide_eq_false P (Classical.propDecidable P) h

theorem of_decP_true {P : Prop} (h : decP P = true) : P := by
  unfold decP at h; exact @of_decide_eq_true P (Classical.propDecidable P) h

theorem indP_true {P : Prop} (h : P) : indP P = 1 := by
  unfold indP; exact if_pos h

theorem indP_false {P : Prop} (h : ¬ P) : indP P = 0 := by
  unfold indP; exact if_neg h

theorem indP_congr {P Q : Prop} (h : P ↔ Q) : indP P = indP Q := by
  by_cases hp : P
  · rw [indP_true hp, indP_true (h.mp hp)]
  · rw [indP_false hp, indP_false (fun hq => hp (h.mpr hq))]

/-- Classical decidable cardinality of a predicate on a finite list. -/
noncomputable def countPred {α : Type} (l : List α) (P : α → Prop) : Nat :=
  (l.filter (fun x => decP (P x))).length

/-- Cardinality of a predicate on Vec d. -/
noncomputable def cardVec {d : Nat} (P : Vec d → Prop) : Nat :=
  countPred (allVecs d) P

theorem countPred_nil {α : Type} (P : α → Prop) : countPred [] P = 0 := rfl

theorem countPred_cons {α : Type} (x : α) (xs : List α) (P : α → Prop) :
    countPred (x :: xs) P = (if decP (P x) then 1 else 0) + countPred xs P := by
  unfold countPred
  simp only [List.filter_cons]
  cases h : decP (P x) <;> simp [Nat.add_comm]

theorem countPred_append {α : Type} (l1 l2 : List α) (P : α → Prop) :
    countPred (l1 ++ l2) P = countPred l1 P + countPred l2 P := by
  unfold countPred
  rw [List.filter_append, List.length_append]

theorem countPred_congr {α : Type} {l : List α} {P Q : α → Prop}
    (h : ∀ x ∈ l, P x ↔ Q x) : countPred l P = countPred l Q := by
  induction l with
  | nil => rfl
  | cons x xs ih =>
    rw [countPred_cons, countPred_cons]
    have hx : P x ↔ Q x := h x (List.mem_cons_self ..)
    have hxs : countPred xs P = countPred xs Q :=
      ih (fun y hy => h y (List.mem_cons_of_mem x hy))
    rw [hxs]
    by_cases hp : P x
    · rw [decP_true hp, decP_true (hx.mp hp)]
    · rw [decP_false hp, decP_false (fun hq => hp (hx.mpr hq))]

theorem countPred_true {α : Type} (l : List α) : countPred l (fun _ => True) = l.length := by
  induction l with
  | nil => rfl
  | cons x xs ih =>
    rw [countPred_cons, decP_true trivial, ih]; simp [Nat.add_comm]

theorem countPred_false {α : Type} (l : List α) : countPred l (fun _ => False) = 0 := by
  induction l with
  | nil => rfl
  | cons x xs ih =>
    rw [countPred_cons, decP_false id, ih]; rfl

theorem cardVec_true (d : Nat) : cardVec (d := d) (fun _ => True) = 2 ^ d := by
  unfold cardVec
  rw [countPred_true, allVecs_length]

/-- Helper: Int sum of 0/1 indicator equals countPred cast to Int. -/
theorem sumList_indP_eq_countPred {α : Type} (l : List α) (P : α → Prop) :
    sumList (fun x => indP (P x)) l = (countPred l P : Int) := by
  induction l with
  | nil => rfl
  | cons x xs ih =>
    rw [sumList, countPred_cons, ih]
    by_cases hx : P x
    · rw [indP_true hx, decP_true hx]; simp
    · rw [indP_false hx, decP_false hx]; simp

theorem sumList_congr {α : Type} {l : List α} {f g : α → Int} (h : ∀ x ∈ l, f x = g x) :
    sumList f l = sumList g l := by
  induction l with
  | nil => rfl
  | cons x xs ih =>
    simp only [sumList]
    rw [h x (List.mem_cons_self ..), ih (fun y hy => h y (List.mem_cons_of_mem x hy))]

/-- Helper: swapping two nested sumList over finite lists. -/
theorem sumList_swap {α β : Type} (la : List α) (lb : List β) (F : α → β → Int) :
    sumList (fun a => sumList (fun b => F a b) lb) la =
    sumList (fun b => sumList (fun a => F a b) la) lb := by
  induction la with
  | nil =>
    simp only [sumList]
    induction lb with
    | nil => rfl
    | cons b bs ihb => simp [sumList, ← ihb]
  | cons a as iha =>
    simp only [sumList, iha]
    rw [← sumList_add]

/-- Helper: filter preserves NoDup. -/
theorem noDup_filter {α : Type} (p : α → Bool) :
    ∀ {l : List α}, NoDup l → NoDup (l.filter p)
  | [], _ => trivial
  | x :: xs, ⟨hnot, hnd⟩ => by
    simp only [List.filter_cons]
    cases hp : p x
    · exact noDup_filter p hnd
    · refine ⟨?_, noDup_filter p hnd⟩
      intro hmem
      exact hnot (List.mem_filter.mp hmem).1

/-- Injection between two predicates on NoDup complete lists implies countPred <= countPred! -/
theorem countPred_le_of_inj {α β : Type}
    {la : List α} {lb : List β} {P : α → Prop} {Q : β → Prop}
    (hnda : NoDup la) (hcompb : ∀ y, Q y → y ∈ lb)
    (f : α → β)
    (hmap : ∀ x, P x → Q (f x))
    (hinj : ∀ x1 x2, P x1 → P x2 → f x1 = f x2 → x1 = x2) :
    countPred la P ≤ countPred lb Q := by
  unfold countPred
  let fa := la.filter (fun x => decP (P x))
  let fb := lb.filter (fun y => decP (Q y))
  have hnd_fa : NoDup fa := noDup_filter _ hnda
  have hnd_map : NoDup (fa.map f) := by
    have hgen : ∀ l : List α, NoDup l → (∀ x ∈ l, P x) → NoDup (l.map f) := by
      intro l
      induction l with
      | nil => intro _ _; trivial
      | cons x xs ih =>
        intro ⟨hnot, hnd⟩ hP
        refine ⟨?_, ih hnd (fun y hy => hP y (List.mem_cons_of_mem x hy))⟩
        intro hmem
        rcases List.mem_map.mp hmem with ⟨y, hy, hyx⟩
        have hPx : P x := hP x (List.mem_cons_self ..)
        have hPy : P y := hP y (List.mem_cons_of_mem x hy)
        have hEq : y = x := hinj y x hPy hPx hyx
        rw [hEq] at hy
        exact hnot hy
    exact hgen fa hnd_fa (fun x hx => of_decP_true (List.mem_filter.mp hx).2)
  have hsub : ∀ y, y ∈ fa.map f → y ∈ fb := by
    intro y hy
    rcases List.mem_map.mp hy with ⟨x, hx, rfl⟩
    have hPx : P x := of_decP_true (List.mem_filter.mp hx).2
    have hQfx : Q (f x) := hmap x hPx
    exact List.mem_filter.mpr ⟨hcompb (f x) hQfx, decP_true hQfx⟩
  have hle := noDup_length_le hnd_map hsub
  rw [List.length_map] at hle
  exact hle

/-- Equal countPred via bijection between P on la and Q on lb. -/
theorem countPred_eq_of_bij {α β : Type}
    {la : List α} {lb : List β} {P : α → Prop} {Q : β → Prop}
    (hnda : NoDup la) (hcompa : ∀ x, P x → x ∈ la)
    (hndb : NoDup lb) (hcompb : ∀ y, Q y → y ∈ lb)
    (f : α → β) (g : β → α)
    (hmap : ∀ x, P x → Q (f x))
    (hmap' : ∀ y, Q y → P (g y))
    (hfg : ∀ x, P x → g (f x) = x)
    (hgf : ∀ y, Q y → f (g y) = y) :
    countPred la P = countPred lb Q := by
  have h1 : countPred la P ≤ countPred lb Q :=
    countPred_le_of_inj hnda hcompb f hmap (fun x1 x2 h1 h2 hEq => by
      have := congrArg g hEq; rw [hfg x1 h1, hfg x2 h2] at this; exact this)
  have h2 : countPred lb Q ≤ countPred la P :=
    countPred_le_of_inj hndb hcompa g hmap' (fun y1 y2 h1 h2 hEq => by
      have := congrArg f hEq; rw [hgf y1 h1, hgf y2 h2] at this; exact this)
  omega

/-- Subspace predicate on Vec d: contains vzero and closed under vxor. -/
structure IsSubspace {d : Nat} (W : Vec d → Prop) : Prop where
  zero_mem : W vzero
  xor_mem  : ∀ {x y}, W x → W y → W (x ⊕ᵥ y)

/-- Linear map predicate over F_2. -/
def IsF2Linear {a b : Nat} (f : Vec a → Vec b) : Prop :=
  ∀ x y : Vec a, f (x ⊕ᵥ y) = f x ⊕ᵥ f y

theorem isF2Linear_zero {a b : Nat} {f : Vec a → Vec b} (hf : IsF2Linear f) :
    f vzero = vzero := by
  have h := hf vzero vzero
  rw [vxor_self, vxor_self] at h
  exact h

/-- Affine coset of a subspace has the exact same cardinality! -/
theorem cardVec_shift {d : Nat} (W : Vec d → Prop) (x0 : Vec d) :
    cardVec (fun x => W (x ⊕ᵥ x0)) = cardVec W := by
  unfold cardVec
  exact countPred_eq_of_bij (allVecs_noDup d) (fun x _ => mem_allVecs x)
    (allVecs_noDup d) (fun y _ => mem_allVecs y)
    (fun x => x ⊕ᵥ x0) (fun y => y ⊕ᵥ x0)
    (fun _ hx => hx)
    (fun y hy => by dsimp only; rw [vxor_assoc, vxor_self, vxor_zero_right]; exact hy)
    (fun x _ => by dsimp only; rw [vxor_assoc, vxor_self, vxor_zero_right])
    (fun y _ => by dsimp only; rw [vxor_assoc, vxor_self, vxor_zero_right])

/-- Sum of countPred over fibers equals countPred of total space. -/
theorem sumVec_fiber_card {a b : Nat} (U : Vec a → Prop) (f : Vec a → Vec b) :
    sumVec (fun y => (cardVec (fun x => U x ∧ f x = y) : Int)) = (cardVec U : Int) := by
  change sumList (fun y => (countPred (allVecs a) (fun x => U x ∧ f x = y) : Int)) (allVecs b) = (countPred (allVecs a) U : Int)
  rw [sumList_congr (fun y _ => (sumList_indP_eq_countPred (allVecs a) (fun x => U x ∧ f x = y)).symm)]
  rw [sumList_swap]
  rw [← sumList_indP_eq_countPred]
  apply sumList_congr
  intro x _
  by_cases hx : U x
  · rw [indP_true hx]
    have hdelta := sumList_delta (fun _ => (1 : Int)) (f x) (allVecs b) (allVecs_noDup b) (mem_allVecs (f x))
    dsimp only at hdelta
    rw [← hdelta]
    apply sumList_congr
    intro y _
    open Classical in
    by_cases hy : y = f x
    · subst hy; rw [indP_true ⟨hx, rfl⟩]; simp
    · have hne : f x ≠ y := fun h => hy h.symm
      rw [indP_false (fun h => hne h.2)]; simp [hy]
  · rw [indP_false hx]
    rw [sumList_congr (fun y _ => indP_false (fun h => hx h.1))]
    exact sumList_zero (allVecs b)

/-- Multiplicative Rank-Nullity Theorem over F_2 (for arbitrary linear map f on any subspace U):
      cardVec(U) = cardVec(U ∩ ker f) * cardVec(f(U)). -/
theorem rank_nullity_card {a b : Nat} {U : Vec a → Prop} (hU : IsSubspace U)
    {f : Vec a → Vec b} (hf : IsF2Linear f) :
    cardVec U = cardVec (fun x => U x ∧ f x = vzero) * cardVec (fun y => ∃ x, U x ∧ f x = y) := by
  have hfib : ∀ y : Vec b,
      (cardVec (fun x => U x ∧ f x = y) : Int) =
      (cardVec (fun x => U x ∧ f x = vzero) : Int) * indP (∃ x, U x ∧ f x = y) := by
    intro y
    by_cases hy : ∃ x, U x ∧ f x = y
    · rw [indP_true hy, Int.mul_one]
      rcases hy with ⟨x0, hx0U, hx0f⟩
      have heq : cardVec (fun x => U x ∧ f x = y) = cardVec (fun x => U x ∧ f x = vzero) := by
        rw [← cardVec_shift (fun x => U x ∧ f x = vzero) x0]
        unfold cardVec
        apply countPred_congr
        intro x _
        constructor
        · intro ⟨hxU, hxf⟩
          refine ⟨hU.xor_mem hxU hx0U, ?_⟩
          rw [hf, hxf, hx0f, vxor_self]
        · intro ⟨hxorU, hxorf⟩
          have hxU : U x := by
            have := hU.xor_mem hxorU hx0U
            rw [vxor_assoc, vxor_self, vxor_zero_right] at this
            exact this
          refine ⟨hxU, ?_⟩
          rw [hf, hx0f] at hxorf
          exact (vxor_eq_zero_iff (f x) y).mp hxorf
      exact congrArg Int.ofNat heq
    · rw [indP_false hy, Int.mul_zero]
      have hzero : cardVec (fun x => U x ∧ f x = y) = 0 := by
        unfold cardVec
        rw [← countPred_false (allVecs a)]
        apply countPred_congr
        intro x _
        exact ⟨fun ⟨hxU, hxf⟩ => hy ⟨x, hxU, hxf⟩, False.elim⟩
      exact congrArg Int.ofNat hzero
  have hsum := sumVec_fiber_card U f
  have hsum2 : sumVec (fun y => (cardVec (fun x => U x ∧ f x = y) : Int)) =
      (cardVec (fun x => U x ∧ f x = vzero) : Int) * (cardVec (fun y => ∃ x, U x ∧ f x = y) : Int) := by
    unfold sumVec
    rw [sumList_congr (fun y _ => hfib y), sumList_const_mul, sumList_indP_eq_countPred]
    rfl
  rw [hsum] at hsum2
  exact Int.ofNat.inj hsum2

/-- Concatenation / splitting of Vec (a + b) into Vec a x Vec b. -/
def vsplitL {a b : Nat} (v : Vec (a + b)) : Vec a :=
  fun i => v ⟨i.val, by omega⟩

def vsplitR {a b : Nat} (v : Vec (a + b)) : Vec b :=
  fun j => v ⟨a + j.val, by omega⟩

def vappend {a b : Nat} (x : Vec a) (y : Vec b) : Vec (a + b) :=
  fun i => if h : i.val < a then x ⟨i.val, h⟩ else y ⟨i.val - a, by omega⟩

theorem vsplitL_vappend {a b : Nat} (x : Vec a) (y : Vec b) : vsplitL (vappend x y) = x := by
  funext i; simp [vsplitL, vappend, i.isLt]

theorem vsplitR_vappend {a b : Nat} (x : Vec a) (y : Vec b) : vsplitR (vappend x y) = y := by
  funext j
  simp only [vsplitR, vappend]
  have hnot : ¬ (a + j.val < a) := by omega
  simp only [hnot, ↓reduceDIte]
  congr 1; apply Fin.ext; dsimp only; omega

theorem vappend_vsplit {a b : Nat} (v : Vec (a + b)) : vappend (vsplitL v) (vsplitR v) = v := by
  funext i
  simp only [vappend, vsplitL, vsplitR]
  split
  · rfl
  · congr 1; apply Fin.ext; dsimp only; omega

/-- Product cardinality on Vec (a + b). -/
theorem cardVec_prod {a b : Nat} (P : Vec a → Prop) (Q : Vec b → Prop) :
    cardVec (fun v : Vec (a + b) => P (vsplitL v) ∧ Q (vsplitR v)) = cardVec P * cardVec Q := by
  have hfib := sumVec_fiber_card (fun v : Vec (a + b) => P (vsplitL v) ∧ Q (vsplitR v)) vsplitL
  have hterm : ∀ x : Vec a,
      (cardVec (fun v : Vec (a + b) => (P (vsplitL v) ∧ Q (vsplitR v)) ∧ vsplitL v = x) : Int) =
      (cardVec Q : Int) * indP (P x) := by
    intro x
    by_cases hx : P x
    · rw [indP_true hx, Int.mul_one]
      have heq : cardVec (fun v : Vec (a + b) => (P (vsplitL v) ∧ Q (vsplitR v)) ∧ vsplitL v = x) = cardVec Q := by
        unfold cardVec
        exact countPred_eq_of_bij (allVecs_noDup (a + b)) (fun v _ => mem_allVecs v)
          (allVecs_noDup b) (fun y _ => mem_allVecs y)
          vsplitR (vappend x)
          (fun _ h => h.1.2)
          (fun y hy => ⟨⟨by rw [vsplitL_vappend]; exact hx, by rw [vsplitR_vappend]; exact hy⟩, vsplitL_vappend x y⟩)
          (fun v h => by rw [← h.2, vappend_vsplit])
          (fun y _ => vsplitR_vappend x y)
      exact congrArg Int.ofNat heq
    · rw [indP_false hx, Int.mul_zero]
      have hz : cardVec (fun v : Vec (a + b) => (P (vsplitL v) ∧ Q (vsplitR v)) ∧ vsplitL v = x) = 0 := by
        unfold cardVec
        rw [← countPred_false (allVecs (a + b))]
        apply countPred_congr
        intro v _
        exact ⟨fun ⟨⟨hP, _⟩, hL⟩ => hx (hL ▸ hP), False.elim⟩
      exact congrArg Int.ofNat hz
  have hsum2 : sumVec (fun x : Vec a => (cardVec (fun v : Vec (a + b) => (P (vsplitL v) ∧ Q (vsplitR v)) ∧ vsplitL v = x) : Int)) =
      (cardVec Q : Int) * (cardVec P : Int) := by
    unfold sumVec
    rw [sumList_congr (fun x _ => hterm x), sumList_const_mul, sumList_indP_eq_countPred]
    rfl
  rw [hfib] at hsum2
  have hnat := Int.ofNat.inj hsum2
  rw [Nat.mul_comm] at hnat
  exact hnat

theorem natCast_two_pow (n : Nat) : ((2 ^ n : Nat) : Int) = (2 ^ n : Int) := by
  induction n with
  | zero => rfl
  | succ k ihk =>
    have h1 : ((2 ^ (k + 1) : Nat) : Int) = ((2 ^ k : Nat) : Int) * 2 := by
      rw [Nat.pow_succ]; exact Int.natCast_mul (2 ^ k) 2
    rw [h1, ihk]; rfl

/-- Character-orthogonality Adjoint Rank Equality over F_2:
    Given ANY non-degenerate bilinear pairing `pair : Vec d -> Vec d -> Bool`
    and two F_2-linear maps `A, B : Vec d -> Vec d` with `pair (A x) y = pair x (B y)`,
    we have `cardVec (im A) = cardVec (im B)`! -/
theorem adjoint_im_card_eq {d : Nat}
    (pair : Vec d → Vec d → Bool)
    (hpair_l : ∀ x1 x2 y, pair (x1 ⊕ᵥ x2) y = xor (pair x1 y) (pair x2 y))
    (hpair_r : ∀ x y1 y2, pair x (y1 ⊕ᵥ y2) = xor (pair x y1) (pair x y2))
    (hnd_l : ∀ x, (∀ y, pair x y = false) → x = vzero)
    (hnd_r : ∀ y, (∀ x, pair x y = false) → y = vzero)
    (A B : Vec d → Vec d)
    (hA : IsF2Linear A) (hB : IsF2Linear B)
    (hadj : ∀ x y, pair (A x) y = pair x (B y)) :
    cardVec (fun u => ∃ x, A x = u) = cardVec (fun v => ∃ y, B y = v) := by
  have hchar : ∀ L : Vec d → Bool, (∀ u v, L (u ⊕ᵥ v) = xor (L u) (L v)) →
      sumVec (fun u => sign (L u)) = (2 ^ d : Int) * indP (∀ u, L u = false) := by
    intro L hL
    by_cases hzero : ∀ u, L u = false
    · rw [indP_true hzero, Int.mul_one]
      have h1 : ∀ l : List (Vec d), sumList (fun u => sign (L u)) l = (l.length : Int) := by
        intro l; induction l with
        | nil => rfl
        | cons u us ih =>
          rw [sumList, hzero u, ih, List.length_cons]
          change (1 : Int) + (us.length : Int) = ((us.length + 1 : Nat) : Int)
          omega
      unfold sumVec; rw [h1, allVecs_length]
      exact natCast_two_pow d
    · rw [indP_false hzero, Int.mul_zero]
      have hex : ∃ u0 : Vec d, L u0 = true := by
        apply Classical.byContradiction
        intro hno; apply hzero; intro u
        cases hu : L u
        · rfl
        · exact False.elim (hno ⟨u, hu⟩)
      rcases hex with ⟨u0, hu0⟩
      have hdecomp : ∀ F : Vec d → Bool,
          sumVec (fun u => sign (F u)) =
          (cardVec (fun u => F u = false) : Int) - (cardVec (fun u => F u = true) : Int) := by
        intro F
        unfold sumVec cardVec
        rw [← sumList_indP_eq_countPred, ← sumList_indP_eq_countPred]
        have hgen : ∀ l : List (Vec d),
            sumList (fun u => sign (F u)) l =
            sumList (fun u => indP (F u = false)) l - sumList (fun u => indP (F u = true)) l := by
          intro l; induction l with
          | nil => rfl
          | cons u us ih =>
            simp only [sumList, ih]
            cases hFu : F u
            · rw [indP_true rfl, indP_false (by decide)]; change 1 + _ = _; omega
            · rw [indP_false (by decide), indP_true rfl]; change -1 + _ = _; omega
        exact hgen (allVecs d)
      have hshift : sumVec (fun u => sign (L (u ⊕ᵥ u0))) = sumVec (fun u => sign (L u)) := by
        rw [hdecomp (fun u => L (u ⊕ᵥ u0)), hdecomp L]
        rw [cardVec_shift (fun u => L u = false) u0, cardVec_shift (fun u => L u = true) u0]
      have hneg : sumVec (fun u => sign (L (u ⊕ᵥ u0))) = (-1 : Int) * sumVec (fun u => sign (L u)) := by
        unfold sumVec
        rw [← sumList_const_mul]
        apply sumList_congr
        intro u _
        rw [hL u u0, hu0, sign_xor]
        change sign (L u) * (-1) = (-1) * sign (L u)
        omega
      omega
  have hpair_zero_l : ∀ y, pair vzero y = false := by
    intro y
    have h0 := hpair_l vzero vzero y
    rw [vxor_self] at h0
    cases hp : pair vzero y <;> simp_all
  have hpair_zero_r : ∀ x, pair x vzero = false := by
    intro x
    have h0 := hpair_r x vzero vzero
    rw [vxor_self] at h0
    cases hp : pair x vzero <;> simp_all
  have hS_A : sumVec (fun x => sumVec (fun y => sign (pair (A x) y))) =
      (2 ^ d : Int) * (cardVec (fun x => A x = vzero) : Int) := by
    unfold sumVec
    have h1 : ∀ x ∈ allVecs d,
        sumList (fun y => sign (pair (A x) y)) (allVecs d) = (2 ^ d : Int) * indP (A x = vzero) := by
      intro x _
      change sumVec (fun y => sign (pair (A x) y)) = _
      rw [hchar (fun y => pair (A x) y) (fun y1 y2 => hpair_r (A x) y1 y2)]
      congr 1
      apply indP_congr
      exact ⟨fun hall => hnd_l (A x) hall, fun hAx y => by rw [hAx]; exact hpair_zero_l y⟩
    rw [sumList_congr h1, sumList_const_mul, sumList_indP_eq_countPred]
    rfl
  have hS_B : sumVec (fun y => sumVec (fun x => sign (pair x (B y)))) =
      (2 ^ d : Int) * (cardVec (fun y => B y = vzero) : Int) := by
    unfold sumVec
    have h1 : ∀ y ∈ allVecs d,
        sumList (fun x => sign (pair x (B y))) (allVecs d) = (2 ^ d : Int) * indP (B y = vzero) := by
      intro y _
      change sumVec (fun x => sign (pair x (B y))) = _
      rw [hchar (fun x => pair x (B y)) (fun x1 x2 => hpair_l x1 x2 (B y))]
      congr 1
      apply indP_congr
      exact ⟨fun hall => hnd_r (B y) hall, fun hBy x => by rw [hBy]; exact hpair_zero_r x⟩
    rw [sumList_congr h1, sumList_const_mul, sumList_indP_eq_countPred]
    rfl
  have hswap : sumVec (fun x => sumVec (fun y => sign (pair (A x) y))) =
      sumVec (fun y => sumVec (fun x => sign (pair x (B y)))) := by
    unfold sumVec
    rw [sumList_congr (fun x _ => sumList_congr (fun y _ => congrArg sign (hadj x y)))]
    exact sumList_swap (allVecs d) (allVecs d) (fun x y => sign (pair x (B y)))
  have hker_int : (2 ^ d : Int) * (cardVec (fun x => A x = vzero) : Int) =
      (2 ^ d : Int) * (cardVec (fun y => B y = vzero) : Int) := by
    rw [← hS_A, ← hS_B, hswap]
  have h2pos : 0 < 2 ^ d := Nat.pow_pos (by omega)
  have hker : cardVec (fun x => A x = vzero) = cardVec (fun y => B y = vzero) := by
    rw [← natCast_two_pow d, ← Int.natCast_mul, ← Int.natCast_mul] at hker_int
    exact Nat.eq_of_mul_eq_mul_left h2pos (Int.ofNat.inj hker_int)
  have hU : IsSubspace (d := d) (fun _ => True) := ⟨trivial, fun _ _ => trivial⟩
  have hA_rn := rank_nullity_card hU hA
  have hB_rn := rank_nullity_card hU hB
  have hkerA_eq : cardVec (fun x => True ∧ A x = vzero) = cardVec (fun x => A x = vzero) :=
    countPred_congr (fun _ _ => ⟨fun h => h.2, fun h => ⟨trivial, h⟩⟩)
  have hkerB_eq : cardVec (fun y => True ∧ B y = vzero) = cardVec (fun y => B y = vzero) :=
    countPred_congr (fun _ _ => ⟨fun h => h.2, fun h => ⟨trivial, h⟩⟩)
  have himA_eq : cardVec (fun u => ∃ x, True ∧ A x = u) = cardVec (fun u => ∃ x, A x = u) :=
    countPred_congr (fun _ _ => ⟨fun ⟨x, _, h⟩ => ⟨x, h⟩, fun ⟨x, h⟩ => ⟨x, trivial, h⟩⟩)
  have himB_eq : cardVec (fun v => ∃ y, True ∧ B y = v) = cardVec (fun v => ∃ y, B y = v) :=
    countPred_congr (fun _ _ => ⟨fun ⟨y, _, h⟩ => ⟨y, h⟩, fun ⟨y, h⟩ => ⟨y, trivial, h⟩⟩)
  rw [hkerA_eq, himA_eq] at hA_rn
  rw [hkerB_eq, himB_eq] at hB_rn
  have hker_pos : 0 < cardVec (fun x => A x = vzero) := by
    have h0 : A vzero = vzero := isF2Linear_zero hA
    have h1 : countPred [vzero] (fun x => A x = vzero) = 1 := by
      rw [countPred_cons, countPred_nil, decP_true h0]; rfl
    have hle : 1 ≤ cardVec (fun x => A x = vzero) := by
      rw [← h1]
      exact countPred_le_of_inj ⟨by simp, trivial⟩ (fun y _ => mem_allVecs y) id (fun _ h => h) (fun _ _ _ _ h => h)
    omega
  rw [hker] at hA_rn
  rw [hA_rn] at hB_rn
  have hker_posB : 0 < cardVec (fun y => B y = vzero) := by rw [← hker]; exact hker_pos
  exact Nat.eq_of_mul_eq_mul_left hker_posB hB_rn

/-- Helper: prefix XOR of a Vec L up to index k. -/
def xorPrefix {L : Nat} (v : Vec L) : Nat → Bool
  | 0 => false
  | k + 1 => xor (xorPrefix v k) (if h : k < L then v ⟨k, h⟩ else false)

theorem xorPrefix_last {L : Nat} (hL : 0 < L) (v : Vec L) :
    xorPrefix v L = xor (xorPrefix v (L - 1)) (v ⟨L - 1, by omega⟩) := by
  cases L with
  | zero => omega
  | succ m => simp [xorPrefix]

theorem vparity_eq_xorPrefix : ∀ (L : Nat) (v : Vec L), vparity v = xorPrefix v L := by
  intro L
  induction L with
  | zero => intro v; rfl
  | succ m ih =>
    intro v
    have hvtail : vparity v = xor (v ⟨0, Nat.zero_lt_succ m⟩) (vparity (vtail v)) := by
      unfold vparity; simp only [vdot, vone, Bool.true_and]; rfl
    rw [hvtail, ih (vtail v)]
    have hstep : ∀ k : Nat, k ≤ m →
        xorPrefix v (k + 1) = xor (v ⟨0, Nat.zero_lt_succ m⟩) (xorPrefix (vtail v) k) := by
      intro k hk
      induction k with
      | zero =>
        simp [xorPrefix, Nat.zero_lt_succ]
      | succ k ihk =>
        rw [xorPrefix, ihk (by omega), xorPrefix]
        have hk1 : k + 1 < m + 1 := by omega
        have hk0 : k < m := by omega
        simp only [hk1, hk0, ↓reduceDIte, vtail, Bool.xor_assoc]
    exact (hstep m (Nat.le_refl m)).symm

/-- Exact coboundary theorem on a cyclic orbit of length L >= 1:
    There exists c : Vec L with N c = g if and only if vparity g = false (sum of bits = 0). -/
theorem cyclic_coboundary_iff {L : Nat} (hL : 0 < L) (g : Vec L) :
    (∃ c : Vec L, N c = g) ↔ vparity g = false := by
  have hpar_rot : ∀ v : Vec L, vparity (rot v) = vparity v := by
    intro v
    rw [vparity_eq_xorPrefix, vparity_eq_xorPrefix]
    have hshift : ∀ k : Nat, k ≤ L - 1 →
        xorPrefix v (k + 1) = xor (v ⟨0, hL⟩) (xorPrefix (rot v) k) := by
      intro k hk
      induction k with
      | zero => simp [xorPrefix, hL]
      | succ k ihk =>
        rw [xorPrefix, ihk (by omega), xorPrefix]
        have hk1 : k + 1 < L := by omega
        have hk0 : k < L := by omega
        simp only [hk1, hk0, ↓reduceDIte]
        have hrot : rot v ⟨k, hk0⟩ = v ⟨k + 1, hk1⟩ := by
          simp only [rot]; congr 1; apply Fin.ext; dsimp only; exact Nat.mod_eq_of_lt hk1
        rw [hrot, Bool.xor_assoc]
    have hL1 : L = (L - 1) + 1 := by omega
    have hrot_last : rot v ⟨L - 1, by omega⟩ = v ⟨0, hL⟩ := by
      simp only [rot]; congr 1; apply Fin.ext; dsimp only
      have : L - 1 + 1 = L := by omega
      rw [this, Nat.mod_self]
    have h1 : xorPrefix v L = xor (v ⟨0, hL⟩) (xorPrefix (rot v) (L - 1)) := by
      have h0 := hshift (L - 1) (Nat.le_refl _)
      have hL1' : L - 1 + 1 = L := by omega
      rw [hL1'] at h0
      exact h0
    have h2 : xorPrefix (rot v) L = xor (xorPrefix (rot v) (L - 1)) (v ⟨0, hL⟩) := by
      rw [xorPrefix_last hL (rot v), hrot_last]
    rw [h2, h1, Bool.xor_comm]
  constructor
  · rintro ⟨c, rfl⟩
    unfold N vparity
    rw [vdot_vxor_right]
    have := hpar_rot c
    unfold vparity at this
    rw [this, Bool.xor_self]
  · intro hpar
    let c : Vec L := fun i => xorPrefix g i.val
    refine ⟨c, ?_⟩
    funext i
    simp only [N, rot, vxor, c]
    by_cases hlast : i.val + 1 < L
    · have hmod : (i.val + 1) % L = i.val + 1 := Nat.mod_eq_of_lt hlast
      simp only [hmod, xorPrefix, i.isLt, ↓reduceDIte]
      rw [Bool.xor_comm, ← Bool.xor_assoc, Bool.xor_self, Bool.false_xor]
    · have hi : i.val = L - 1 := by omega
      have hmod : (i.val + 1) % L = 0 := by
        have : i.val + 1 = L := by omega
        rw [this, Nat.mod_self]
      simp only [hmod, xorPrefix, Bool.false_xor]
      rw [vparity_eq_xorPrefix, xorPrefix_last hL g] at hpar
      have hfin : (⟨L - 1, by omega⟩ : Fin L) = i := Fin.ext hi.symm
      rw [hfin] at hpar
      rw [hi]
      revert hpar
      cases xorPrefix g (L - 1) <;> cases g i <;> decide

end JordanFlag
