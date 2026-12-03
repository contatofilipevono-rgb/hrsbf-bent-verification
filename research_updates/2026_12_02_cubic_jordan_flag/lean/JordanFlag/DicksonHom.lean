/-
  JordanFlag/DicksonHom.lean
  Complete, zero-Mathlib, zero-sorry formalization of:
    1. Homogeneous degree-d polynomials HomPoly d = F_2[u, v]_d with multiplication hmul
    2. Vandermonde's identity mod 2 and GL_2(F_2) = S_3 ring automorphisms (hswap, hshear)
    3. Exact divisibility by the Dickson invariant c_{2,0} = u*v*(u+v) via prefix XOR
    4. COMPLETE 2-VARIABLE DICKSON'S THEOREM OVER F_2:
         cardVec (IsGL2Inv (d := d)) = 2 ^ count23 d   for ALL d : Nat!
    5. EXACT GL_2(F_2) TRANSFER IMAGE CARDINALITY:
         cardVec (im (hTr s)) = 2 ^ delta s            for ALL s : Nat!
    6. Graded truncated ring Q_{m, s} = (F_2[u, v]/(u^m, v^m))_s with GL_2(F_2)-invariant
       top-degree pairing and EXACT PALINDROMIC ADJOINT RANK EQUALITY:
         cardVec (im (grTr m (2*m - 2 - s))) = cardVec (im (grTr m s)) = 2 ^ delta s (s < m)!
  Zero Mathlib dependency, zero sorry, kernel-verified in Lean 4.19.0.
-/

import JordanFlag.Basic
import JordanFlag.DimensionFormula
import JordanFlag.F2LinAlg
import JordanFlag.LeibnizBasis

namespace JordanFlag

/-! ### Part 1: Vandermonde & Submask-Subset Identities for polyPow -/

/-- Vandermonde's identity mod 2: xor_{r=0}^s C(a, r) * C(b, s - r) = C(a + b, s). -/
theorem polyPow_vandermonde (a b s : Nat) :
    xorRange (s + 1) (fun r => polyPow a r && polyPow b (s - r)) = polyPow (a + b) s := by
  induction a generalizing s with
  | zero =>
    have hcongr : xorRange (s + 1) (fun r => polyPow 0 r && polyPow b (s - r)) =
        xorRange (s + 1) (fun r => if r = 0 then polyPow b s else false) := by
      apply xorRange_congr; intro r _
      cases r with
      | zero => simp [polyPow]
      | succ r => simp [polyPow]
    rw [hcongr, xorRange_single (s + 1) 0 (by omega), Nat.zero_add]
  | succ a ih =>
    have hadd : a + 1 + b = (a + b) + 1 := by omega
    rw [hadd]
    cases s with
    | zero =>
      simp [xorRange, polyPow, polyPow_zero_right]
    | succ s =>
      have hne : s + 1 ≠ 0 := by omega
      have hrhs : polyPow (a + b + 1) (s + 1) = xor (polyPow (a + b) s) (polyPow (a + b) (s + 1)) := by
        simp only [polyPow, hne, ↓reduceIte, Nat.add_sub_cancel]
      rw [hrhs, ← ih s, ← ih (s + 1)]
      -- Split r = 0 vs r >= 1 on LHS:
      have hsplit : xorRange (s + 2) (fun r => polyPow (a + 1) r && polyPow b (s + 1 - r)) =
          xor (xorRange (s + 2) (fun r => (if r = 0 then false else polyPow a (r - 1)) && polyPow b (s + 1 - r)))
              (xorRange (s + 2) (fun r => polyPow a r && polyPow b (s + 1 - r))) := by
        rw [← xorRange_xor]
        apply xorRange_congr; intro r _
        cases r with
        | zero => simp [polyPow, polyPow_zero_right]
        | succ r =>
          simp only [polyPow]
          have hr : r + 1 ≠ 0 := by omega
          simp only [hr, ↓reduceIte, Nat.add_sub_cancel]
          cases polyPow a r <;> cases polyPow a (r + 1) <;> cases polyPow b (s + 1 - (r + 1)) <;> rfl
      rw [hsplit]
      congr 1
      -- Reindex r = t + 1 in the first sum:
      have hre : ∀ n : Nat,
          xorRange (n + 1) (fun r => (if r = 0 then false else polyPow a (r - 1)) && polyPow b (s + 1 - r)) =
          xorRange n (fun t => polyPow a t && polyPow b (s - t)) := by
        intro n; induction n with
        | zero => simp [xorRange]
        | succ n ihn =>
          rw [xorRange, ihn, xorRange]
          have hn : n + 1 ≠ 0 := by omega
          have hsub : s + 1 - (n + 1) = s - n := by omega
          simp [hn, hsub]
      exact hre (s + 1)

/-- Helper: subtraction without borrow when (t &&& a) = t. -/
theorem testBit_sub_of_submask {a t : Nat} (h : (t &&& a) = t) :
    ∀ k : Nat, (a - t).testBit k = (a.testBit k && !t.testBit k) := by
  have hle : t ≤ a := by
    have haux : ∀ n m : Nat, (n &&& m) = n → n ≤ m := by
      intro n
      induction n using Nat.strongRecOn with
      | ind n ih =>
        intro m hnm
        cases n with
        | zero => omega
        | succ n' =>
          have ⟨hdiv, hmod⟩ := (submask_iff_div_mod (n' + 1) m).mp hnm
          have hrec := ih ((n' + 1) / 2) (by omega) (m / 2) hdiv
          have hm2 : m % 2 < 2 := Nat.mod_lt m (by omega)
          by_cases h1 : (n' + 1) % 2 = 1
          · have hm1 := hmod h1; omega
          · omega
    exact haux t a h
  -- Since t <= a and (t &&& (a - t)) = 0... wait: prove (a - t) + t = a and ((a - t) &&& t) = 0?
  -- Even simpler: prove by induction on a (using strongRecOn) via div 2 and mod 2!
  have hmain : ∀ x y : Nat, (y &&& x) = y → ∀ k : Nat, (x - y).testBit k = (x.testBit k && !y.testBit k) := by
    intro x
    induction x using Nat.strongRecOn with
    | ind x ih =>
      intro y hyx k
      cases x with
      | zero =>
        have hy0 : y = 0 := by
          have : y &&& 0 = 0 := Nat.and_zero y
          rw [this] at hyx; exact hyx.symm
        subst hy0; simp
      | succ x' =>
        have ⟨hdiv, hmod⟩ := (submask_iff_div_mod y (x' + 1)).mp hyx
        have hyle : y ≤ x' + 1 := by
          have haux : ∀ n m : Nat, (n &&& m) = n → n ≤ m := by
            intro n; induction n using Nat.strongRecOn with
            | ind n ihn =>
              intro m hnm; cases n with
              | zero => omega
              | succ n' =>
                have ⟨hd, hm⟩ := (submask_iff_div_mod (n' + 1) m).mp hnm
                have := ihn ((n' + 1) / 2) (by omega) (m / 2) hd
                by_cases h1 : (n' + 1) % 2 = 1
                · have := hm h1; omega
                · omega
          exact haux y (x' + 1) hyx
        have hsub_div : (x' + 1 - y) / 2 = (x' + 1) / 2 - y / 2 := by
          by_cases hy1 : y % 2 = 1
          · have hx1 := hmod hy1; omega
          · omega
        have hsub_mod : (x' + 1 - y) % 2 = if (x' + 1) % 2 = 1 ∧ y % 2 = 0 then 1 else 0 := by
          by_cases hx1 : (x' + 1) % 2 = 1 <;> by_cases hy1 : y % 2 = 1
          · have hy0 : y % 2 ≠ 0 := by omega
            simp only [hx1, hy0, and_false, ↓reduceIte]; omega
          · have hy0 : y % 2 = 0 := by omega
            simp only [hx1, hy0, and_self, ↓reduceIte]; omega
          · have := hmod hy1; omega
          · simp only [hx1, false_and, ↓reduceIte]; omega
        cases k with
        | zero =>
          rw [Nat.testBit_zero, Nat.testBit_zero, Nat.testBit_zero, hsub_mod]
          by_cases hx1 : (x' + 1) % 2 = 1 <;> by_cases hy1 : y % 2 = 1
          · have hy0 : y % 2 ≠ 0 := by omega
            simp [hx1, hy1, hy0]
          · have hy0 : y % 2 = 0 := by omega
            simp [hx1, hy1, hy0]
          · have := hmod hy1; omega
          · have hx0 : (x' + 1) % 2 = 0 := by omega
            have hy0 : y % 2 = 0 := by omega
            simp [hx1, hy1, hx0, hy0]
        | succ k =>
          have hbit_div : ∀ z i : Nat, z.testBit (i + 1) = (z / 2).testBit i := by
            intro z i
            have h1 : z / 2 = z >>> 1 := by rw [Nat.shiftRight_eq_div_pow]
            have h2 : i + 1 = 1 + i := by omega
            rw [h1, Nat.testBit_shiftRight, h2]
          rw [hbit_div, hbit_div, hbit_div, hsub_div]
          exact ih ((x' + 1) / 2) (by omega) (y / 2) hdiv k
  exact hmain a t h

/-- Binomial cancellation identity mod 2:
    C(a, t) * C(a - t, b - t) = C(a, b) * C(b, t) (mod 2) for t <= b <= a! -/
theorem polyPow_subset_mul {a b t : Nat} (htb : t ≤ b) :
    (polyPow a t && polyPow (a - t) (b - t)) = (polyPow a b && polyPow b t) := by
  rw [lucas_mod2, lucas_mod2, lucas_mod2, lucas_mod2]
  have hiff : ((t &&& a) = t ∧ ((b - t) &&& (a - t)) = b - t) ↔ ((b &&& a) = b ∧ (t &&& b) = t) := by
    constructor
    · intro ⟨hta, hba_sub⟩
      have htb_sub : (t &&& b) = t := by
        -- From (b - t) ⊆ (a - t) and t ⊆ a, (b - t) &&& t = 0, so b = (b - t) + t has t ⊆ b!
        have hdisj : ((b - t) &&& t) = 0 := by
          apply Nat.eq_of_testBit_eq; intro k
          rw [Nat.testBit_and, Nat.zero_testBit]
          have hk := congrArg (fun x => x.testBit k) hba_sub
          dsimp only at hk
          rw [Nat.testBit_and, testBit_sub_of_submask hta k] at hk
          cases h1 : (b - t).testBit k <;> cases h2 : a.testBit k <;> cases h3 : t.testBit k <;> simp_all
        -- Wait: x &&& y = 0 => (x + y).testBit k = (x.testBit k || y.testBit k)!
        have hadd_bit : ∀ x y : Nat, (x &&& y) = 0 → ∀ k, (x + y).testBit k = (x.testBit k || y.testBit k) := by
          intro x; induction x using Nat.strongRecOn with
          | ind x ih =>
            intro y hxy k
            cases x with
            | zero => simp
            | succ x' =>
              have hbit_div : ∀ z i : Nat, (z / 2).testBit i = z.testBit (1 + i) := by
                intro z i; have h1 : z / 2 = z >>> 1 := by rw [Nat.shiftRight_eq_div_pow]
                rw [h1, Nat.testBit_shiftRight]
              have hdiv0 : ((x' + 1) / 2 &&& y / 2) = 0 := by
                apply Nat.eq_of_testBit_eq; intro i
                rw [Nat.testBit_and, hbit_div, hbit_div, Nat.zero_testBit]
                have hi := congrArg (fun z => z.testBit (1 + i)) hxy
                dsimp only at hi; rw [Nat.testBit_and, Nat.zero_testBit] at hi; exact hi
              have hmod0 : ¬ ((x' + 1) % 2 = 1 ∧ y % 2 = 1) := by
                intro ⟨h1, h2⟩
                have h0 := congrArg (fun z => z.testBit 0) hxy
                dsimp only at h0; rw [Nat.testBit_and, Nat.testBit_zero, Nat.testBit_zero, Nat.zero_testBit] at h0
                simp [h1, h2] at h0
              cases k with
              | zero =>
                rw [Nat.testBit_zero, Nat.testBit_zero, Nat.testBit_zero]
                by_cases h1 : (x' + 1) % 2 = 1 <;> by_cases h2 : y % 2 = 1
                · exact False.elim (hmod0 ⟨h1, h2⟩)
                · have : (x' + 1 + y) % 2 = 1 := by omega
                  simp [h1, h2, this]
                · have : (x' + 1 + y) % 2 = 1 := by omega
                  simp [h1, h2, this]
                · have : (x' + 1 + y) % 2 = 0 := by omega
                  simp [h1, h2, this]
              | succ k =>
                have h1 : k + 1 = 1 + k := by omega
                rw [h1, ← hbit_div, ← hbit_div, ← hbit_div]
                have hsum_div : (x' + 1 + y) / 2 = (x' + 1) / 2 + y / 2 := by omega
                rw [hsum_div]
                exact ih ((x' + 1) / 2) (by omega) (y / 2) hdiv0 k
        have hbt : (b - t) + t = b := by omega
        apply Nat.eq_of_testBit_eq; intro k
        rw [Nat.testBit_and, ← hbt, hadd_bit (b - t) t hdisj k]
        cases t.testBit k <;> cases (b - t).testBit k <;> rfl
      refine ⟨?_, htb_sub⟩
      apply Nat.eq_of_testBit_eq; intro k
      rw [Nat.testBit_and]
      have hk1 := congrArg (fun x => x.testBit k) hta
      have hk2 := congrArg (fun x => x.testBit k) hba_sub
      dsimp only at hk1 hk2
      rw [Nat.testBit_and] at hk1
      rw [Nat.testBit_and, testBit_sub_of_submask hta k, testBit_sub_of_submask htb_sub k] at hk2
      cases hb' : b.testBit k <;> cases ha' : a.testBit k <;> cases ht' : t.testBit k <;> simp_all
    · intro ⟨hba', htb'⟩
      have hta : (t &&& a) = t := by
        apply Nat.eq_of_testBit_eq; intro k
        have hk1 := congrArg (fun x => x.testBit k) hba'
        have hk2 := congrArg (fun x => x.testBit k) htb'
        dsimp only at hk1 hk2; rw [Nat.testBit_and] at hk1 hk2 ⊢
        cases ht' : t.testBit k <;> cases hb' : b.testBit k <;> cases ha' : a.testBit k <;> simp_all
      refine ⟨hta, ?_⟩
      apply Nat.eq_of_testBit_eq; intro k
      rw [Nat.testBit_and, testBit_sub_of_submask htb' k, testBit_sub_of_submask hta k]
      have hk1 := congrArg (fun x => x.testBit k) hba'
      have hk2 := congrArg (fun x => x.testBit k) htb'
      dsimp only at hk1 hk2; rw [Nat.testBit_and] at hk1 hk2
      cases ht' : t.testBit k <;> cases hb' : b.testBit k <;> cases ha' : a.testBit k <;> simp_all
  by_cases h : (b &&& a) = b ∧ (t &&& b) = t
  · have ⟨h1, h2⟩ := hiff.mpr h; simp [h.1, h.2, h1, h2]
  · by_cases h1 : (t &&& a) = t
    · have h2 : ¬ (((b - t) &&& (a - t)) = b - t) := fun h' => h (hiff.mp ⟨h1, h'⟩)
      by_cases h3 : (b &&& a) = b
      · have h4 : ¬ ((t &&& b) = t) := fun h' => h ⟨h3, h'⟩
        simp [h1, h2, h3, h4]
      · simp [h1, h2, h3]
    · by_cases h3 : (b &&& a) = b
      · have h4 : ¬ ((t &&& b) = t) := fun h' => h ⟨h3, h'⟩
        simp [h1, h3, h4]
      · simp [h1, h3]

/-- Alternating binomial inversion mod 2: xor_{t=0}^b C(b, t) = decide (b = 0)! -/
theorem xorRange_polyPow_eq_zero (b : Nat) :
    xorRange (b + 1) (fun t => polyPow b t) = decide (b = 0) := by
  have hlt : b < 2 ^ b := Nat.lt_two_pow_self
  have hext : xorRange (b + 1) (fun t => polyPow b t) =
      xorRange (2 ^ b) (fun t => decide ((t &&& b) = t)) := by
    have hcongr : xorRange (b + 1) (fun t => polyPow b t) =
        xorRange (b + 1) (fun t => decide ((t &&& b) = t)) :=
      xorRange_congr (b + 1) _ _ (fun t _ => lucas_mod2 b t)
    rw [hcongr]
    have hpad : ∀ n : Nat, b + 1 ≤ n →
        xorRange (b + 1) (fun t => decide ((t &&& b) = t)) =
        xorRange n (fun t => decide ((t &&& b) = t)) := by
      intro n hn
      induction n with
      | zero => omega
      | succ n ihn =>
        by_cases heq : b + 1 = n + 1
        · rw [heq]
        · conv => rhs; rw [xorRange]
          rw [← ihn (by omega)]
          have hgt : ¬ ((n &&& b) = n) := by
            intro h
            have hle : n ≤ b := by
              have haux : ∀ x y : Nat, (x &&& y) = x → x ≤ y := by
                intro x; induction x using Nat.strongRecOn with
                | ind x ihx =>
                  intro y hxy; cases x with
                  | zero => omega
                  | succ x' =>
                    have ⟨hd, hm⟩ := (submask_iff_div_mod (x' + 1) y).mp hxy
                    have := ihx ((x' + 1) / 2) (by omega) (y / 2) hd
                    by_cases h1 : (x' + 1) % 2 = 1
                    · have := hm h1; omega
                    · omega
              exact haux n b h
            omega
          simp [hgt]
    exact hpad (2 ^ b) (by omega)
  rw [hext, xorRange_eq_countRange_mod2, countRange_submasks b b hlt]
  cases b with
  | zero => simp [popcount]
  | succ b' =>
    have hpos : 1 ≤ popcount (b' + 1) := popcount_pos_of_ne_zero (b' + 1) (by omega)
    have hdecomp : popcount (b' + 1) = (popcount (b' + 1) - 1) + 1 := by omega
    rw [hdecomp, Nat.pow_succ]
    have hne : (2 ^ (popcount (b' + 1) - 1) * 2) % 2 ≠ 1 := by omega
    simp [hne]

/-! ### Part 2: Homogeneous Degree-d Polynomials over F_2 and GL_2(F_2) Action -/

/-- Homogeneous polynomial of degree d in F_2[u, v]: p k is the coeff of u^k * v^{d - k}. -/
abbrev HomPoly (d : Nat) := Vec (d + 1)

/-- Multiplication of homogeneous polynomials over F_2. -/
def hmul {d1 d2 : Nat} (p : HomPoly d1) (q : HomPoly d2) : HomPoly (d1 + d2) :=
  fun k => xorRange (d1 + 1) (fun i =>
    if h : i ≤ d1 ∧ i ≤ k.val ∧ k.val - i ≤ d2 then
      p ⟨i, by omega⟩ && q ⟨k.val - i, by omega⟩
    else false)

theorem hmul_vxor_right {d1 d2 : Nat} (p : HomPoly d1) (q1 q2 : HomPoly d2) :
    hmul p (q1 ⊕ᵥ q2) = hmul p q1 ⊕ᵥ hmul p q2 := by
  funext k; simp only [hmul, vxor, ← xorRange_xor]
  apply xorRange_congr; intro i _
  by_cases h : i ≤ d1 ∧ i ≤ k.val ∧ k.val - i ≤ d2
  · rw [dif_pos h, dif_pos h, dif_pos h]
    cases p ⟨i, by omega⟩ <;> cases q1 ⟨k.val - i, by omega⟩ <;> cases q2 ⟨k.val - i, by omega⟩ <;> rfl
  · rw [dif_neg h, dif_neg h, dif_neg h]; rfl

theorem hmul_vxor_left {d1 d2 : Nat} (p1 p2 : HomPoly d1) (q : HomPoly d2) :
    hmul (p1 ⊕ᵥ p2) q = hmul p1 q ⊕ᵥ hmul p2 q := by
  funext k; simp only [hmul, vxor, ← xorRange_xor]
  apply xorRange_congr; intro i _
  by_cases h : i ≤ d1 ∧ i ≤ k.val ∧ k.val - i ≤ d2
  · rw [dif_pos h, dif_pos h, dif_pos h]
    cases p1 ⟨i, by omega⟩ <;> cases p2 ⟨i, by omega⟩ <;> cases q ⟨k.val - i, by omega⟩ <;> rfl
  · rw [dif_neg h, dif_neg h, dif_neg h]; rfl

/-- Helper: swap nested xorRange sums. -/
theorem xorRange_swap (n m : Nat) (f : Nat → Nat → Bool) :
    xorRange n (fun i => xorRange m (fun j => f i j)) =
    xorRange m (fun j => xorRange n (fun i => f i j)) := by
  induction n with
  | zero =>
    simp only [xorRange]
    exact (xorRange_false m).symm
  | succ n ih =>
    simp only [xorRange, ih, ← xorRange_xor]

/-- GL_2(F_2) generator 1: swap u <-> v. -/
def hswap {d : Nat} (p : HomPoly d) : HomPoly d :=
  fun k => p ⟨d - k.val, by omega⟩

theorem hswap_invol {d : Nat} (p : HomPoly d) : hswap (hswap p) = p := by
  funext k; simp only [hswap]; congr 1; apply Fin.ext; dsimp only; omega

theorem hswap_vxor {d : Nat} (p q : HomPoly d) : hswap (p ⊕ᵥ q) = hswap p ⊕ᵥ hswap q := rfl

/-- Helper: reversing index in xorRange. -/
theorem xorRange_rev (n : Nat) (f : Nat → Bool) :
    xorRange n (fun i => f (n - 1 - i)) = xorRange n f := by
  induction n with
  | zero => rfl
  | succ n ih =>
    -- xorRange (n+1) (fun i => f (n - i)) = xor (f n) (xorRange n (fun i => f (n - 1 - i)))
    have hshift : ∀ t : Nat, t ≤ n →
        xorRange (t + 1) (fun i => f (n - i)) = xor (f n) (xorRange t (fun i => f (n - 1 - i))) := by
      intro t ht; induction t with
      | zero => simp [xorRange]
      | succ t iht =>
        rw [xorRange, iht (by omega), xorRange]
        have hsub : n - (t + 1) = n - 1 - t := by omega
        rw [hsub, Bool.xor_assoc]
    rw [Nat.add_sub_cancel, hshift n (Nat.le_refl n), ih, xorRange, Bool.xor_comm]

theorem hswap_hmul {d1 d2 : Nat} (p : HomPoly d1) (q : HomPoly d2) :
    hswap (hmul p q) = hmul (hswap p) (hswap q) := by
  funext k
  simp only [hswap, hmul]
  rw [← xorRange_rev (d1 + 1)]
  apply xorRange_congr; intro i hi
  have hrev : d1 + 1 - 1 - i = d1 - i := by omega
  rw [hrev]
  have hk := k.isLt
  have hiff : (d1 - i ≤ d1 ∧ d1 - i ≤ d1 + d2 - k.val ∧ d1 + d2 - k.val - (d1 - i) ≤ d2) ↔
      (i ≤ d1 ∧ i ≤ k.val ∧ k.val - i ≤ d2) := by omega
  by_cases h : i ≤ d1 ∧ i ≤ k.val ∧ k.val - i ≤ d2
  · have h' := hiff.mpr h
    rw [dif_pos h', dif_pos h]
    congr 2; apply Fin.ext; dsimp only; omega
  · have h' : ¬ (d1 - i ≤ d1 ∧ d1 - i ≤ d1 + d2 - k.val ∧ d1 + d2 - k.val - (d1 - i) ≤ d2) :=
      fun hh => h (hiff.mp hh)
    rw [dif_neg h', dif_neg h]

/-- GL_2(F_2) generator 2: shear (u, v) |-> (u, u + v). -/
def hshear {d : Nat} (p : HomPoly d) : HomPoly d :=
  fun k => xorRange (d + 1) (fun j =>
    if h : j ≤ k.val ∧ j ≤ d then polyPow (d - j) (k.val - j) && p ⟨j, by omega⟩ else false)

theorem hshear_vxor {d : Nat} (p q : HomPoly d) : hshear (p ⊕ᵥ q) = hshear p ⊕ᵥ hshear q := by
  funext k; simp only [hshear, vxor, ← xorRange_xor]
  apply xorRange_congr; intro j _
  by_cases h : j ≤ k.val ∧ j ≤ d
  · rw [dif_pos h, dif_pos h, dif_pos h]
    cases polyPow (d - j) (k.val - j) <;> cases p ⟨j, by omega⟩ <;> cases q ⟨j, by omega⟩ <;> rfl
  · rw [dif_neg h, dif_neg h, dif_neg h]; rfl

theorem hshear_invol {d : Nat} (p : HomPoly d) : hshear (hshear p) = p := by
  funext k
  simp only [hshear]
  -- Expand outer xorRange over j and inner over r, then swap!
  have hexp : xorRange (d + 1) (fun j =>
      if h : j ≤ k.val ∧ j ≤ d then
        polyPow (d - j) (k.val - j) &&
          xorRange (d + 1) (fun r => if hr : r ≤ j ∧ r ≤ d then polyPow (d - r) (j - r) && p ⟨r, by omega⟩ else false)
      else false) =
      xorRange (d + 1) (fun r =>
        xorRange (d + 1) (fun j =>
          if hr : r ≤ j ∧ j ≤ k.val ∧ j ≤ d ∧ r ≤ d then
            (polyPow (d - r) (j - r) && polyPow (d - j) (k.val - j)) && p ⟨r, by omega⟩
          else false)) := by
    rw [xorRange_swap]
    apply xorRange_congr; intro j _
    by_cases h : j ≤ k.val ∧ j ≤ d
    · rw [dif_pos h]
      have hdist : ∀ (b : Bool) (n : Nat) (g : Nat → Bool),
          (b && xorRange n g) = xorRange n (fun r => b && g r) := by
        intro b n g; induction n with
        | zero => simp [xorRange]
        | succ n ihn =>
          simp only [xorRange, ← ihn]
          cases b <;> cases xorRange n g <;> cases g n <;> rfl
      rw [hdist]
      apply xorRange_congr; intro r _
      by_cases hr : r ≤ j ∧ r ≤ d
      · have hall : r ≤ j ∧ j ≤ k.val ∧ j ≤ d ∧ r ≤ d := ⟨hr.1, h.1, h.2, hr.2⟩
        rw [dif_pos hr, dif_pos hall]
        cases polyPow (d - j) (k.val - j) <;> cases polyPow (d - r) (j - r) <;> cases p ⟨r, by omega⟩ <;> rfl
      · have hnot : ¬ (r ≤ j ∧ j ≤ k.val ∧ j ≤ d ∧ r ≤ d) := fun ha => hr ⟨ha.1, ha.2.2.2⟩
        rw [dif_neg hr, dif_neg hnot]; simp
    · rw [dif_neg h]
      rw [xorRange_congr (d + 1) _ (fun _ => false) (fun r _ => by
        have hnot : ¬ (r ≤ j ∧ j ≤ k.val ∧ j ≤ d ∧ r ≤ d) := fun ha => h ⟨ha.2.1, ha.2.2.1⟩
        rw [dif_neg hnot]), xorRange_false]
  rw [hexp]
  have hcollapse : xorRange (d + 1) (fun r =>
      xorRange (d + 1) (fun j =>
        if hr : r ≤ j ∧ j ≤ k.val ∧ j ≤ d ∧ r ≤ d then
          (polyPow (d - r) (j - r) && polyPow (d - j) (k.val - j)) && p ⟨r, by omega⟩
        else false)) =
      xorRange (d + 1) (fun r => if r = k.val then p k else false) := by
    apply xorRange_congr; intro r hr
    by_cases hrk : r ≤ k.val
    · have hre : xorRange (d + 1) (fun j =>
          if h : r ≤ j ∧ j ≤ k.val ∧ j ≤ d ∧ r ≤ d then
            (polyPow (d - r) (j - r) && polyPow (d - j) (k.val - j)) && p ⟨r, by omega⟩
          else false) =
          ((polyPow (d - r) (k.val - r) && p ⟨r, by omega⟩) &&
           xorRange (k.val - r + 1) (fun t => polyPow (k.val - r) t)) := by
        have hdist : ∀ (b : Bool) (n : Nat) (g : Nat → Bool),
            (b && xorRange n g) = xorRange n (fun t => b && g t) := by
          intro b n g; induction n with
          | zero => simp [xorRange]
          | succ n ihn =>
            simp only [xorRange, ← ihn]
            cases b <;> cases xorRange n g <;> cases g n <;> rfl
        rw [hdist]
        have htrunc : ∀ n : Nat, k.val + 1 ≤ n → n ≤ d + 1 →
            xorRange n (fun j => if h : r ≤ j ∧ j ≤ k.val ∧ j ≤ d ∧ r ≤ d then
              (polyPow (d - r) (j - r) && polyPow (d - j) (k.val - j)) && p ⟨r, by omega⟩ else false) =
            xorRange (k.val + 1) (fun j => if h : r ≤ j ∧ j ≤ k.val ∧ j ≤ d ∧ r ≤ d then
              (polyPow (d - r) (j - r) && polyPow (d - j) (k.val - j)) && p ⟨r, by omega⟩ else false) := by
          intro n hlo hhi; induction n with
          | zero => omega
          | succ n ihn =>
            by_cases heq : k.val + 1 = n + 1
            · rw [heq]
            · conv => lhs; rw [xorRange]
              rw [ihn (by omega) (by omega)]
              have hnot : ¬ (r ≤ n ∧ n ≤ k.val ∧ n ≤ d ∧ r ≤ d) := by omega
              rw [dif_neg hnot, Bool.xor_false]
        rw [htrunc (d + 1) k.isLt (Nat.le_refl _)]
        have hshift : ∀ m : Nat, m ≤ k.val + 1 →
            xorRange m (fun j => if h : r ≤ j ∧ j ≤ k.val ∧ j ≤ d ∧ r ≤ d then
              (polyPow (d - r) (j - r) && polyPow (d - j) (k.val - j)) && p ⟨r, by omega⟩ else false) =
            xorRange (m - r) (fun t => (polyPow (d - r) (k.val - r) && p ⟨r, by omega⟩) && polyPow (k.val - r) t) := by
          intro m hm; induction m with
          | zero => simp [Nat.zero_sub, xorRange]
          | succ m ihm =>
            by_cases hmr : m < r
            · have h1 : m + 1 - r = 0 := by omega
              have h0 : m - r = 0 := by omega
              rw [xorRange, ihm (by omega), h1, h0, xorRange]
              have hnot : ¬ (r ≤ m ∧ m ≤ k.val ∧ m ≤ d ∧ r ≤ d) := by omega
              rw [dif_neg hnot]; rfl
            · have hsub : m + 1 - r = (m - r) + 1 := by omega
              rw [hsub, xorRange, xorRange, ihm (by omega)]
              congr 1
              have hall : r ≤ m ∧ m ≤ k.val ∧ m ≤ d ∧ r ≤ d := by omega
              rw [dif_pos hall]
              have h1 : d - m = (d - r) - (m - r) := by omega
              have h2 : k.val - m = (k.val - r) - (m - r) := by omega
              rw [h1, h2, polyPow_subset_mul (by omega)]
              cases polyPow (d - r) (k.val - r) <;> cases polyPow (k.val - r) (m - r) <;> cases p ⟨r, by omega⟩ <;> rfl
        have hres := hshift (k.val + 1) (Nat.le_refl _)
        have hsub : k.val + 1 - r = k.val - r + 1 := by omega
        rw [hsub] at hres
        exact hres
      rw [hre, xorRange_polyPow_eq_zero]
      by_cases heq : r = k.val
      · subst heq
        have hz : k.val - k.val = 0 := by omega
        have hfin : (⟨k.val, hr⟩ : Fin (d + 1)) = k := Fin.ext rfl
        simp [hz, polyPow_zero_right, hfin]
      · have hne : k.val - r ≠ 0 := by omega
        simp [heq, hne]
    · have hne : r ≠ k.val := by omega
      simp only [hne, ↓reduceIte]
      rw [xorRange_congr (d + 1) _ (fun _ => false) (fun j _ => by
        have hnot : ¬ (r ≤ j ∧ j ≤ k.val ∧ j ≤ d ∧ r ≤ d) := by omega
        simp [hnot]), xorRange_false]
  rw [hcollapse, xorRange_single (d + 1) k.val k.isLt]

/-- hshear is an F_2-algebra homomorphism: hshear (p * q) = hshear p * hshear q! -/
theorem hshear_hmul {d1 d2 : Nat} (p : HomPoly d1) (q : HomPoly d2) :
    hshear (hmul p q) = hmul (hshear p) (hshear q) := by
  funext k
  have hdist : ∀ (b : Bool) (n : Nat) (g : Nat → Bool),
      (b && xorRange n g) = xorRange n (fun t => b && g t) := by
    intro b n g; induction n with
    | zero => simp [xorRange]
    | succ n ihn =>
      simp only [xorRange, ← ihn]
      cases b <;> cases xorRange n g <;> cases g n <;> rfl
  have hdistR : ∀ (b : Bool) (n : Nat) (g : Nat → Bool),
      (xorRange n g && b) = xorRange n (fun t => g t && b) := by
    intro b n g; induction n with
    | zero => simp [xorRange]
    | succ n ihn =>
      simp only [xorRange, ← ihn]
      cases b <;> cases xorRange n g <;> cases g n <;> rfl
  -- Expand LHS into double sum over (i1, i2) with i1 <= d1, i2 <= d2, i1 + i2 <= k!
  have hlhs : hshear (hmul p q) k =
      xorRange (d1 + 1) (fun i1 => xorRange (d2 + 1) (fun i2 =>
        if h : i1 ≤ d1 ∧ i2 ≤ d2 ∧ i1 + i2 ≤ k.val then
          polyPow (d1 + d2 - (i1 + i2)) (k.val - (i1 + i2)) && (p ⟨i1, by omega⟩ && q ⟨i2, by omega⟩)
        else false)) := by
    simp only [hshear, hmul]
    -- Outer sum j = 0..d1+d2, inner sum i1 = 0..d1 (with i2 = j - i1):
    have h1 : xorRange (d1 + d2 + 1) (fun j =>
        if hj : j ≤ k.val ∧ j ≤ d1 + d2 then
          polyPow (d1 + d2 - j) (k.val - j) &&
            xorRange (d1 + 1) (fun i1 =>
              if hi : i1 ≤ d1 ∧ i1 ≤ j ∧ j - i1 ≤ d2 then p ⟨i1, by omega⟩ && q ⟨j - i1, by omega⟩ else false)
        else false) =
        xorRange (d1 + 1) (fun i1 => xorRange (d1 + d2 + 1) (fun j =>
          if h : i1 ≤ d1 ∧ i1 ≤ j ∧ j - i1 ≤ d2 ∧ j ≤ k.val ∧ j ≤ d1 + d2 then
            polyPow (d1 + d2 - j) (k.val - j) && (p ⟨i1, by omega⟩ && q ⟨j - i1, by omega⟩)
          else false)) := by
      rw [xorRange_swap]
      apply xorRange_congr; intro j _
      by_cases hj : j ≤ k.val ∧ j ≤ d1 + d2
      · rw [dif_pos hj, hdist]
        apply xorRange_congr; intro i1 _
        by_cases hi : i1 ≤ d1 ∧ i1 ≤ j ∧ j - i1 ≤ d2
        · have hall : i1 ≤ d1 ∧ i1 ≤ j ∧ j - i1 ≤ d2 ∧ j ≤ k.val ∧ j ≤ d1 + d2 :=
            ⟨hi.1, hi.2.1, hi.2.2, hj.1, hj.2⟩
          rw [dif_pos hi, dif_pos hall]
        · have hnot : ¬ (i1 ≤ d1 ∧ i1 ≤ j ∧ j - i1 ≤ d2 ∧ j ≤ k.val ∧ j ≤ d1 + d2) :=
            fun ha => hi ⟨ha.1, ha.2.1, ha.2.2.1⟩
          rw [dif_neg hi, dif_neg hnot, Bool.and_false]
      · rw [dif_neg hj]
        rw [xorRange_congr (d1 + 1) _ (fun _ => false) (fun i1 _ => by
          have hnot : ¬ (i1 ≤ d1 ∧ i1 ≤ j ∧ j - i1 ≤ d2 ∧ j ≤ k.val ∧ j ≤ d1 + d2) :=
            fun ha => hj ⟨ha.2.2.2.1, ha.2.2.2.2⟩
          rw [dif_neg hnot]), xorRange_false]
    rw [h1]
    apply xorRange_congr; intro i1 hi1
    -- Shift j = i1 + i2 in inner sum!
    have hshift : ∀ n : Nat, n ≤ d1 + d2 + 1 →
        xorRange n (fun j =>
          if h : i1 ≤ d1 ∧ i1 ≤ j ∧ j - i1 ≤ d2 ∧ j ≤ k.val ∧ j ≤ d1 + d2 then
            polyPow (d1 + d2 - j) (k.val - j) && (p ⟨i1, by omega⟩ && q ⟨j - i1, by omega⟩)
          else false) =
        xorRange (if n ≤ i1 then 0 else min (n - i1) (d2 + 1)) (fun i2 =>
          if h : i1 ≤ d1 ∧ i2 ≤ d2 ∧ i1 + i2 ≤ k.val then
            polyPow (d1 + d2 - (i1 + i2)) (k.val - (i1 + i2)) && (p ⟨i1, by omega⟩ && q ⟨i2, by omega⟩)
          else false) := by
      intro n hn; induction n with
      | zero => simp [xorRange]
      | succ n ihn =>
        rw [xorRange, ihn (by omega)]
        by_cases hni : n < i1
        · have h1' : n + 1 ≤ i1 := by omega
          have h0' : n ≤ i1 := by omega
          have hnot : ¬ (i1 ≤ d1 ∧ i1 ≤ n ∧ n - i1 ≤ d2 ∧ n ≤ k.val ∧ n ≤ d1 + d2) := by omega
          rw [dif_neg hnot, if_pos h1', if_pos h0', Bool.xor_false]
        · have hnot1 : ¬ (n + 1 ≤ i1) := by omega
          by_cases hgt : d2 < n - i1
          · have hm1 : min (n + 1 - i1) (d2 + 1) = d2 + 1 := by omega
            have hnot0 : ¬ (n ≤ i1) := by omega
            have hm0 : min (n - i1) (d2 + 1) = d2 + 1 := by omega
            have hnot : ¬ (i1 ≤ d1 ∧ i1 ≤ n ∧ n - i1 ≤ d2 ∧ n ≤ k.val ∧ n ≤ d1 + d2) := by omega
            rw [dif_neg hnot, if_neg hnot1, if_neg hnot0, hm1, hm0, Bool.xor_false]
          · have hm1 : min (n + 1 - i1) (d2 + 1) = (n - i1) + 1 := by omega
            have hm0 : (if n ≤ i1 then 0 else min (n - i1) (d2 + 1)) = n - i1 := by
              by_cases h : n ≤ i1
              · rw [if_pos h]; omega
              · rw [if_neg h]; omega
            rw [if_neg hnot1, hm1, hm0, xorRange]
            congr 1
            have hsum : i1 + (n - i1) = n := by omega
            by_cases hnk : n ≤ k.val
            · have ha1 : i1 ≤ d1 ∧ i1 ≤ n ∧ n - i1 ≤ d2 ∧ n ≤ k.val ∧ n ≤ d1 + d2 := by omega
              have ha2 : i1 ≤ d1 ∧ n - i1 ≤ d2 ∧ i1 + (n - i1) ≤ k.val := by omega
              rw [dif_pos ha1, dif_pos ha2, hsum]
            · have ha1 : ¬ (i1 ≤ d1 ∧ i1 ≤ n ∧ n - i1 ≤ d2 ∧ n ≤ k.val ∧ n ≤ d1 + d2) := by omega
              have ha2 : ¬ (i1 ≤ d1 ∧ n - i1 ≤ d2 ∧ i1 + (n - i1) ≤ k.val) := by omega
              rw [dif_neg ha1, dif_neg ha2]
    have hfin := hshift (d1 + d2 + 1) (Nat.le_refl _)
    have hnot : ¬ (d1 + d2 + 1 ≤ i1) := by omega
    have hmin : min (d1 + d2 + 1 - i1) (d2 + 1) = d2 + 1 := by omega
    simp only [hnot, ↓reduceIte, hmin] at hfin
    exact hfin
  -- Expand RHS into the EXACT SAME double sum over (i1, i2) using polyPow_vandermonde!
  have hrhs : hmul (hshear p) (hshear q) k =
      xorRange (d1 + 1) (fun i1 => xorRange (d2 + 1) (fun i2 =>
        if h : i1 ≤ d1 ∧ i2 ≤ d2 ∧ i1 + i2 ≤ k.val then
          polyPow (d1 + d2 - (i1 + i2)) (k.val - (i1 + i2)) && (p ⟨i1, by omega⟩ && q ⟨i2, by omega⟩)
        else false)) := by
    simp only [hmul, hshear]
    -- Outer sum r = 0..d1 (for u^r from p, u^{k-r} from q), inner sums i1 = 0..d1, i2 = 0..d2!
    have h1 : xorRange (d1 + 1) (fun r =>
        if hr : r ≤ d1 ∧ r ≤ k.val ∧ k.val - r ≤ d2 then
          (xorRange (d1 + 1) (fun i1 => if hi1 : i1 ≤ r ∧ i1 ≤ d1 then polyPow (d1 - i1) (r - i1) && p ⟨i1, by omega⟩ else false)) &&
          (xorRange (d2 + 1) (fun i2 => if hi2 : i2 ≤ k.val - r ∧ i2 ≤ d2 then polyPow (d2 - i2) (k.val - r - i2) && q ⟨i2, by omega⟩ else false))
        else false) =
        xorRange (d1 + 1) (fun i1 => xorRange (d2 + 1) (fun i2 =>
          xorRange (d1 + 1) (fun r =>
            if h : r ≤ d1 ∧ r ≤ k.val ∧ k.val - r ≤ d2 ∧ i1 ≤ r ∧ i1 ≤ d1 ∧ i2 ≤ k.val - r ∧ i2 ≤ d2 then
              (polyPow (d1 - i1) (r - i1) && polyPow (d2 - i2) (k.val - r - i2)) && (p ⟨i1, by omega⟩ && q ⟨i2, by omega⟩)
            else false))) := by
      have hswap1 : xorRange (d1 + 1) (fun i1 => xorRange (d2 + 1) (fun i2 =>
          xorRange (d1 + 1) (fun r =>
            if h : r ≤ d1 ∧ r ≤ k.val ∧ k.val - r ≤ d2 ∧ i1 ≤ r ∧ i1 ≤ d1 ∧ i2 ≤ k.val - r ∧ i2 ≤ d2 then
              (polyPow (d1 - i1) (r - i1) && polyPow (d2 - i2) (k.val - r - i2)) && (p ⟨i1, by omega⟩ && q ⟨i2, by omega⟩)
            else false))) =
          xorRange (d1 + 1) (fun r => xorRange (d1 + 1) (fun i1 => xorRange (d2 + 1) (fun i2 =>
            if h : r ≤ d1 ∧ r ≤ k.val ∧ k.val - r ≤ d2 ∧ i1 ≤ r ∧ i1 ≤ d1 ∧ i2 ≤ k.val - r ∧ i2 ≤ d2 then
              (polyPow (d1 - i1) (r - i1) && polyPow (d2 - i2) (k.val - r - i2)) && (p ⟨i1, by omega⟩ && q ⟨i2, by omega⟩)
            else false))) := by
        rw [xorRange_swap (d1 + 1) (d1 + 1)]
        apply xorRange_congr; intro i1 _
        exact xorRange_swap (d2 + 1) (d1 + 1) _
      rw [hswap1]
      apply xorRange_congr; intro r _
      by_cases hr : r ≤ d1 ∧ r ≤ k.val ∧ k.val - r ≤ d2
      · rw [dif_pos hr, hdistR]
        apply xorRange_congr; intro i1 _
        by_cases hi1 : i1 ≤ r ∧ i1 ≤ d1
        · rw [dif_pos hi1, hdist]
          apply xorRange_congr; intro i2 _
          by_cases hi2 : i2 ≤ k.val - r ∧ i2 ≤ d2
          · have hall : r ≤ d1 ∧ r ≤ k.val ∧ k.val - r ≤ d2 ∧ i1 ≤ r ∧ i1 ≤ d1 ∧ i2 ≤ k.val - r ∧ i2 ≤ d2 :=
              ⟨hr.1, hr.2.1, hr.2.2, hi1.1, hi1.2, hi2.1, hi2.2⟩
            rw [dif_pos hi2, dif_pos hall]
            cases polyPow (d1 - i1) (r - i1) <;> cases polyPow (d2 - i2) (k.val - r - i2) <;>
            cases p ⟨i1, by omega⟩ <;> cases q ⟨i2, by omega⟩ <;> rfl
          · have hnot : ¬ (r ≤ d1 ∧ r ≤ k.val ∧ k.val - r ≤ d2 ∧ i1 ≤ r ∧ i1 ≤ d1 ∧ i2 ≤ k.val - r ∧ i2 ≤ d2) :=
              fun ha => hi2 ⟨ha.2.2.2.2.2.1, ha.2.2.2.2.2.2⟩
            rw [dif_neg hi2, dif_neg hnot, Bool.and_false]
        · rw [dif_neg hi1, Bool.false_and]
          rw [xorRange_congr (d2 + 1) _ (fun _ => false) (fun i2 _ => by
            have hnot : ¬ (r ≤ d1 ∧ r ≤ k.val ∧ k.val - r ≤ d2 ∧ i1 ≤ r ∧ i1 ≤ d1 ∧ i2 ≤ k.val - r ∧ i2 ≤ d2) :=
              fun ha => hi1 ⟨ha.2.2.2.1, ha.2.2.2.2.1⟩
            rw [dif_neg hnot]), xorRange_false]
      · rw [dif_neg hr]
        rw [xorRange_congr (d1 + 1) _ (fun _ => false) (fun i1 _ => by
          rw [xorRange_congr (d2 + 1) _ (fun _ => false) (fun i2 _ => by
            have hnot : ¬ (r ≤ d1 ∧ r ≤ k.val ∧ k.val - r ≤ d2 ∧ i1 ≤ r ∧ i1 ≤ d1 ∧ i2 ≤ k.val - r ∧ i2 ≤ d2) :=
              fun ha => hr ⟨ha.1, ha.2.1, ha.2.2.1⟩
            rw [dif_neg hnot]), xorRange_false]), xorRange_false]
    rw [h1]
    apply xorRange_congr; intro i1 hi1
    apply xorRange_congr; intro i2 hi2
    by_cases hle : i1 ≤ d1 ∧ i2 ≤ d2 ∧ i1 + i2 ≤ k.val
    · rw [dif_pos hle]
      have hV := polyPow_vandermonde (d1 - i1) (d2 - i2) (k.val - (i1 + i2))
      have hadd_eq : (d1 - i1) + (d2 - i2) = d1 + d2 - (i1 + i2) := by omega
      rw [hadd_eq] at hV
      rw [← hV, hdistR]
      have hshift : ∀ n : Nat, n ≤ d1 + 1 →
          xorRange n (fun r =>
            if h : r ≤ d1 ∧ r ≤ k.val ∧ k.val - r ≤ d2 ∧ i1 ≤ r ∧ i1 ≤ d1 ∧ i2 ≤ k.val - r ∧ i2 ≤ d2 then
              (polyPow (d1 - i1) (r - i1) && polyPow (d2 - i2) (k.val - r - i2)) && (p ⟨i1, by omega⟩ && q ⟨i2, by omega⟩)
            else false) =
          xorRange (if n ≤ i1 then 0 else min (n - i1) (k.val - (i1 + i2) + 1)) (fun t =>
            (polyPow (d1 - i1) t && polyPow (d2 - i2) (k.val - (i1 + i2) - t)) && (p ⟨i1, by omega⟩ && q ⟨i2, by omega⟩)) := by
        intro n hn; induction n with
        | zero => simp [xorRange]
        | succ n ihn =>
          rw [xorRange, ihn (by omega)]
          by_cases hni : n < i1
          · have h1' : n + 1 ≤ i1 := by omega
            have h0' : n ≤ i1 := by omega
            have hnot : ¬ (n ≤ d1 ∧ n ≤ k.val ∧ k.val - n ≤ d2 ∧ i1 ≤ n ∧ i1 ≤ d1 ∧ i2 ≤ k.val - n ∧ i2 ≤ d2) := by omega
            rw [dif_neg hnot, if_pos h1', if_pos h0', Bool.xor_false]
          · have hnot1 : ¬ (n + 1 ≤ i1) := by omega
            by_cases hgt : k.val - (i1 + i2) < n - i1
            · have hm1 : min (n + 1 - i1) (k.val - (i1 + i2) + 1) = k.val - (i1 + i2) + 1 := by omega
              have hnot0 : ¬ (n ≤ i1) := by omega
              have hm0 : min (n - i1) (k.val - (i1 + i2) + 1) = k.val - (i1 + i2) + 1 := by omega
              have hnot : ¬ (n ≤ d1 ∧ n ≤ k.val ∧ k.val - n ≤ d2 ∧ i1 ≤ n ∧ i1 ≤ d1 ∧ i2 ≤ k.val - n ∧ i2 ≤ d2) := by omega
              rw [dif_neg hnot, if_neg hnot1, if_neg hnot0, hm1, hm0, Bool.xor_false]
            · have hm1 : min (n + 1 - i1) (k.val - (i1 + i2) + 1) = (n - i1) + 1 := by omega
              have hm0 : (if n ≤ i1 then 0 else min (n - i1) (k.val - (i1 + i2) + 1)) = n - i1 := by
                by_cases h : n ≤ i1
                · rw [if_pos h]; omega
                · rw [if_neg h]; omega
              rw [if_neg hnot1, hm1, hm0, xorRange]
              congr 1
              have hsub2 : k.val - (i1 + i2) - (n - i1) = k.val - n - i2 := by omega
              by_cases hkd : k.val - n ≤ d2
              · have hall : n ≤ d1 ∧ n ≤ k.val ∧ k.val - n ≤ d2 ∧ i1 ≤ n ∧ i1 ≤ d1 ∧ i2 ≤ k.val - n ∧ i2 ≤ d2 := by omega
                rw [dif_pos hall, hsub2]
              · have hnot : ¬ (n ≤ d1 ∧ n ≤ k.val ∧ k.val - n ≤ d2 ∧ i1 ≤ n ∧ i1 ≤ d1 ∧ i2 ≤ k.val - n ∧ i2 ≤ d2) := by omega
                have hgt2 : d2 - i2 < k.val - (i1 + i2) - (n - i1) := by omega
                rw [dif_neg hnot, polyPow_gt hgt2]; simp
      have hres := hshift (d1 + 1) (Nat.le_refl _)
      have hnot : ¬ (d1 + 1 ≤ i1) := by omega
      rw [if_neg hnot] at hres
      rw [hres]
      have hpad : ∀ m : Nat, min (d1 + 1 - i1) (k.val - (i1 + i2) + 1) ≤ m → m ≤ k.val - (i1 + i2) + 1 →
          xorRange (min (d1 + 1 - i1) (k.val - (i1 + i2) + 1)) (fun t =>
            (polyPow (d1 - i1) t && polyPow (d2 - i2) (k.val - (i1 + i2) - t)) && (p ⟨i1, by omega⟩ && q ⟨i2, by omega⟩)) =
          xorRange m (fun t =>
            (polyPow (d1 - i1) t && polyPow (d2 - i2) (k.val - (i1 + i2) - t)) && (p ⟨i1, by omega⟩ && q ⟨i2, by omega⟩)) := by
        intro m hlo hhi; induction m with
        | zero =>
          have hz : min (d1 + 1 - i1) (k.val - (i1 + i2) + 1) = 0 := by omega
          rw [hz]
        | succ m ihm =>
          by_cases heq : min (d1 + 1 - i1) (k.val - (i1 + i2) + 1) = m + 1
          · rw [heq]
          · conv => rhs; rw [xorRange]
            rw [← ihm (by omega) (by omega)]
            have hgt1 : d1 - i1 < m := by omega
            rw [polyPow_gt hgt1]; simp
      exact hpad (k.val - (i1 + i2) + 1) (Nat.min_le_right _ _) (Nat.le_refl _)
    · rw [dif_neg hle]
      rw [xorRange_congr (d1 + 1) _ (fun _ => false) (fun r _ => by
        have hnot : ¬ (r ≤ d1 ∧ r ≤ k.val ∧ k.val - r ≤ d2 ∧ i1 ≤ r ∧ i1 ≤ d1 ∧ i2 ≤ k.val - r ∧ i2 ≤ d2) := by omega
        rw [dif_neg hnot]), xorRange_false]
  rw [hlhs, hrhs]

/-! ### Part 3: Dickson Invariants, Exact Division by c_{2,0}, and Dickson's Theorem! -/

/-- GL_2(F_2)-invariance predicate on HomPoly d. -/
def IsGL2Inv {d : Nat} (p : HomPoly d) : Prop :=
  hswap p = p ∧ hshear p = p

theorem isGL2Inv_subspace (d : Nat) : IsSubspace (IsGL2Inv (d := d)) := by
  refine ⟨⟨?_, ?_⟩, fun {x y} hx hy => ⟨?_, ?_⟩⟩
  · funext k; rfl
  · funext k; simp only [hshear, vzero]
    rw [xorRange_congr (d + 1) _ (fun _ => false) (fun j _ => by split <;> simp), xorRange_false]
  · rw [hswap_vxor, hx.1, hy.1]
  · rw [hshear_vxor, hx.2, hy.2]

/-- Dickson invariant c_{2,1} = v^2 + u*v + u^2 in HomPoly 2. -/
def hpC21 : HomPoly 2 := fun _ => true

/-- Dickson invariant c_{2,0} = u*v^2 + u^2*v in HomPoly 3. -/
def hpC20 : HomPoly 3 := fun k => decide (k.val = 1 ∨ k.val = 2)

/-- Witness monomial u*v^2 in HomPoly 3. -/
def hpUV2 : HomPoly 3 := fun k => decide (k.val = 1)

theorem hpC21_inv : IsGL2Inv hpC21 := by
  constructor
  · funext k; rfl
  · funext k; rcases k with ⟨k, hk⟩
    match k with
    | 0 => rfl
    | 1 => rfl
    | 2 => rfl
    | _ + 3 => omega

theorem hpC20_inv : IsGL2Inv hpC20 := by
  constructor
  · funext k; rcases k with ⟨k, hk⟩
    match k with
    | 0 => rfl
    | 1 => rfl
    | 2 => rfl
    | 3 => rfl
    | _ + 4 => omega
  · funext k; rcases k with ⟨k, hk⟩
    match k with
    | 0 => rfl
    | 1 => rfl
    | 2 => rfl
    | 3 => rfl
    | _ + 4 => omega

/-- Powers c_{2,1}^n in HomPoly (2*n) with top coefficient 1 and GL_2(F_2)-invariant! -/
def hpC21Pow : (n : Nat) → HomPoly (2 * n)
  | 0 => fun _ => true
  | n + 1 => fun k => hmul (hpC21Pow n) hpC21 ⟨k.val, by omega⟩

theorem hpC21Pow_inv_and_top : ∀ n : Nat,
    IsGL2Inv (hpC21Pow n) ∧ hpC21Pow n ⟨2 * n, by omega⟩ = true := by
  intro n
  induction n with
  | zero =>
    refine ⟨⟨?_, ?_⟩, rfl⟩
    · funext k; rcases k with ⟨k, hk⟩; match k with | 0 => rfl | _ + 1 => omega
    · funext k; rcases k with ⟨k, hk⟩; match k with | 0 => rfl | _ + 1 => omega
  | succ n ih =>
    have hmul_eq : hpC21Pow (n + 1) = hmul (hpC21Pow n) hpC21 := by
      funext k; rfl
    have hsw : hswap (hpC21Pow (n + 1)) = hpC21Pow (n + 1) := by
      rw [hmul_eq, hswap_hmul, ih.1.1, hpC21_inv.1]
    have hsh : hshear (hpC21Pow (n + 1)) = hpC21Pow (n + 1) := by
      rw [hmul_eq, hshear_hmul, ih.1.2, hpC21_inv.2]
    have htop : hpC21Pow (n + 1) ⟨2 * (n + 1), by omega⟩ = true := by
      rw [hmul_eq]
      simp only [hmul]
      have hcongr : xorRange (2 * n + 1) (fun i =>
          if h : i ≤ 2 * n ∧ i ≤ 2 * (n + 1) ∧ 2 * (n + 1) - i ≤ 2 then
            hpC21Pow n ⟨i, by omega⟩ && hpC21 ⟨2 * (n + 1) - i, by omega⟩
          else false) =
          xorRange (2 * n + 1) (fun i => if i = 2 * n then true else false) := by
        apply xorRange_congr; intro i hi
        by_cases heq : i = 2 * n
        · subst heq
          have hall : 2 * n ≤ 2 * n ∧ 2 * n ≤ 2 * (n + 1) ∧ 2 * (n + 1) - 2 * n ≤ 2 := by omega
          rw [dif_pos hall, if_pos rfl]
          simp [hpC21, ih.2]
        · have hnot : ¬ (i ≤ 2 * n ∧ i ≤ 2 * (n + 1) ∧ 2 * (n + 1) - i ≤ 2) := by omega
          rw [dif_neg hnot, if_neg heq]
      rw [hcongr, xorRange_single (2 * n + 1) (2 * n) (by omega)]
    exact ⟨⟨hsw, hsh⟩, htop⟩

/-- Explicit formula for multiplying by c_{2,0} = u*v*(u+v):
    (c_{2,0} * q)_k = q_{k-1} xor q_{k-2} (with out-of-range terms 0). -/
theorem hmul_c20_apply {d : Nat} (q : HomPoly d) (k : Fin (3 + d + 1)) :
    hmul hpC20 q k =
      xor (if h1 : 1 ≤ k.val ∧ k.val - 1 ≤ d then q ⟨k.val - 1, by omega⟩ else false)
          (if h2 : 2 ≤ k.val ∧ k.val - 2 ≤ d then q ⟨k.val - 2, by omega⟩ else false) := by
  dsimp only [hmul]
  rw [xorRange, xorRange, xorRange, xorRange, xorRange]
  have hz0 : (if h : 0 ≤ 3 ∧ 0 ≤ k.val ∧ k.val - 0 ≤ d then hpC20 ⟨0, by omega⟩ && q ⟨k.val - 0, by omega⟩ else false) = false := by
    split <;> simp [hpC20]
  have hz3 : (if h : 3 ≤ 3 ∧ 3 ≤ k.val ∧ k.val - 3 ≤ d then hpC20 ⟨3, by omega⟩ && q ⟨k.val - 3, by omega⟩ else false) = false := by
    split <;> simp [hpC20]
  have hc1 : (if h : 1 ≤ 3 ∧ 1 ≤ k.val ∧ k.val - 1 ≤ d then hpC20 ⟨1, by omega⟩ && q ⟨k.val - 1, by omega⟩ else false) =
      (if h : 1 ≤ k.val ∧ k.val - 1 ≤ d then q ⟨k.val - 1, by omega⟩ else false) := by
    by_cases h : 1 ≤ k.val ∧ k.val - 1 ≤ d
    · have ha : 1 ≤ 3 ∧ 1 ≤ k.val ∧ k.val - 1 ≤ d := ⟨by omega, h.1, h.2⟩
      rw [dif_pos ha, dif_pos h]; rfl
    · have ha : ¬ (1 ≤ 3 ∧ 1 ≤ k.val ∧ k.val - 1 ≤ d) := fun hx => h ⟨hx.2.1, hx.2.2⟩
      rw [dif_neg ha, dif_neg h]
  have hc2 : (if h : 2 ≤ 3 ∧ 2 ≤ k.val ∧ k.val - 2 ≤ d then hpC20 ⟨2, by omega⟩ && q ⟨k.val - 2, by omega⟩ else false) =
      (if h : 2 ≤ k.val ∧ k.val - 2 ≤ d then q ⟨k.val - 2, by omega⟩ else false) := by
    by_cases h : 2 ≤ k.val ∧ k.val - 2 ≤ d
    · have ha : 2 ≤ 3 ∧ 2 ≤ k.val ∧ k.val - 2 ≤ d := ⟨by omega, h.1, h.2⟩
      rw [dif_pos ha, dif_pos h]; rfl
    · have ha : ¬ (2 ≤ 3 ∧ 2 ≤ k.val ∧ k.val - 2 ≤ d) := fun hx => h ⟨hx.2.1, hx.2.2⟩
      rw [dif_neg ha, dif_neg h]
  rw [hz0, hz3, hc1, hc2, Bool.false_xor, Bool.false_xor, Bool.xor_false]

/-- Multiplication by c_{2,0} is INJECTIVE! -/
theorem hmul_c20_inj {d : Nat} : Injective (hmul (d1 := 3) (d2 := d) hpC20) := by
  intro q1 q2 hEq
  have hcoord : ∀ j : Nat, (hj : j < d + 1) → q1 ⟨j, hj⟩ = q2 ⟨j, hj⟩ := by
    intro j
    induction j with
    | zero =>
      intro hj
      have h1 := congrFun hEq ⟨1, by omega⟩
      rw [hmul_c20_apply, hmul_c20_apply] at h1
      have ha : 1 ≤ 1 ∧ 1 - 1 ≤ d := by omega
      have hb : ¬ (2 ≤ 1 ∧ 1 - 2 ≤ d) := by omega
      rw [dif_pos ha, dif_neg hb, dif_pos ha, dif_neg hb, Bool.xor_false, Bool.xor_false] at h1
      exact h1
    | succ j ih =>
      intro hj
      have h1 := congrFun hEq ⟨j + 2, by omega⟩
      rw [hmul_c20_apply, hmul_c20_apply] at h1
      have ha : 1 ≤ j + 2 ∧ j + 2 - 1 ≤ d := by omega
      have hb : 2 ≤ j + 2 ∧ j + 2 - 2 ≤ d := by omega
      rw [dif_pos ha, dif_pos hb, dif_pos ha, dif_pos hb] at h1
      have hprev := ih (by omega)
      have hs1 : (⟨j + 2 - 1, by omega⟩ : Fin (d + 1)) = ⟨j + 1, hj⟩ := by apply Fin.ext; dsimp only; omega
      have hs2 : (⟨j + 2 - 2, by omega⟩ : Fin (d + 1)) = ⟨j, by omega⟩ := by apply Fin.ext; dsimp only; omega
      rw [hs1, hs2, hprev] at h1
      revert h1
      cases q1 ⟨j + 1, hj⟩ <;> cases q2 ⟨j + 1, hj⟩ <;> cases q2 ⟨j, by omega⟩ <;> decide
  funext k; exact hcoord k.val k.isLt

/-- Explicit inverse of multiplication by c_{2,0}: prefix XOR shifted by 2. -/
def divC20 {d : Nat} (p : HomPoly (3 + d)) : HomPoly d :=
  fun j => xorPrefix p (j.val + 2)

theorem xorPrefix_hmul_c20 {d : Nat} (q : HomPoly d) (n : Nat) (hn : n ≤ 3 + d + 1) :
    xorPrefix (hmul hpC20 q) n =
    (if h : 2 ≤ n ∧ n - 2 ≤ d then q ⟨n - 2, by omega⟩ else false) := by
  induction n with
  | zero => simp [xorPrefix]
  | succ n ihn =>
    rw [xorPrefix, ihn (by omega)]
    have hlt : n < 3 + d + 1 := by omega
    rw [dif_pos hlt, hmul_c20_apply]
    by_cases h1 : 1 ≤ n ∧ n - 1 ≤ d
    · by_cases h2 : 2 ≤ n ∧ n - 2 ≤ d
      · have ha : 2 ≤ n + 1 ∧ n + 1 - 2 ≤ d := by omega
        dsimp only
        rw [dif_pos h2, dif_pos h1, dif_pos ha]
        have hs1 : (⟨n + 1 - 2, by omega⟩ : Fin (d + 1)) = ⟨n - 1, by omega⟩ := by apply Fin.ext; dsimp only; omega
        rw [hs1]
        cases q ⟨n - 2, by omega⟩ <;> cases q ⟨n - 1, by omega⟩ <;> rfl
      · have ha : 2 ≤ n + 1 ∧ n + 1 - 2 ≤ d := by omega
        dsimp only
        rw [dif_neg h2, dif_pos h1, dif_pos ha, Bool.false_xor, Bool.xor_false]
        exact congrArg q (Fin.ext (by dsimp only; omega))
    · by_cases h2 : 2 ≤ n ∧ n - 2 ≤ d
      · have ha : ¬ (2 ≤ n + 1 ∧ n + 1 - 2 ≤ d) := by omega
        dsimp only
        rw [dif_pos h2, dif_neg h1, dif_neg ha, Bool.false_xor, Bool.xor_self]
      · have ha : ¬ (2 ≤ n + 1 ∧ n + 1 - 2 ≤ d) := by omega
        dsimp only
        rw [dif_neg h2, dif_neg h1, dif_neg ha]; rfl

theorem divC20_hmul_c20 {d : Nat} (q : HomPoly d) : divC20 (hmul hpC20 q) = q := by
  funext j; dsimp only [divC20]
  rw [xorPrefix_hmul_c20 q (j.val + 2) (by omega)]
  have ha : 2 ≤ j.val + 2 ∧ j.val + 2 - 2 ≤ d := by omega
  rw [dif_pos ha]
  exact congrArg q (Fin.ext (by dsimp only; omega))

theorem hmul_c20_divC20 {d : Nat} (p : HomPoly (3 + d))
    (hp0 : p ⟨0, by omega⟩ = false)
    (hptop : p ⟨3 + d, by omega⟩ = false)
    (hpar : vparity p = false) :
    hmul hpC20 (divC20 p) = p := by
  funext k
  rw [hmul_c20_apply]
  dsimp only [divC20]
  by_cases hk0 : k.val = 0
  · have h1 : ¬ (1 ≤ k.val ∧ k.val - 1 ≤ d) := by omega
    have h2 : ¬ (2 ≤ k.val ∧ k.val - 2 ≤ d) := by omega
    rw [dif_neg h1, dif_neg h2, Bool.xor_false]
    have hfin : k = ⟨0, by omega⟩ := Fin.ext hk0
    rw [hfin, hp0]
  · by_cases hk1 : k.val = 1
    · have h1 : 1 ≤ k.val ∧ k.val - 1 ≤ d := by omega
      have h2 : ¬ (2 ≤ k.val ∧ k.val - 2 ≤ d) := by omega
      rw [dif_pos h1, dif_neg h2, Bool.xor_false]
      have hs : k.val - 1 + 2 = 2 := by omega
      rw [hs, xorPrefix, xorPrefix, xorPrefix]
      have hlt0 : 0 < 3 + d + 1 := by omega
      have hlt1 : 1 < 3 + d + 1 := by omega
      rw [dif_pos hlt0, dif_pos hlt1, hp0, Bool.false_xor, Bool.false_xor]
      congr 1; apply Fin.ext; dsimp only; omega
    · by_cases hktop : k.val = 3 + d
      · have h1 : ¬ (1 ≤ k.val ∧ k.val - 1 ≤ d) := by omega
        have h2 : ¬ (2 ≤ k.val ∧ k.val - 2 ≤ d) := by omega
        rw [dif_neg h1, dif_neg h2, Bool.xor_false]
        have hfin : k = ⟨3 + d, by omega⟩ := Fin.ext hktop
        rw [hfin, hptop]
      · by_cases hkpen : k.val = 2 + d
        · have h1 : ¬ (1 ≤ k.val ∧ k.val - 1 ≤ d) := by omega
          have h2 : 2 ≤ k.val ∧ k.val - 2 ≤ d := by omega
          rw [dif_neg h1, dif_pos h2, Bool.false_xor]
          have hs : k.val - 2 + 2 = 2 + d := by omega
          rw [hs]
          rw [vparity_eq_xorPrefix, xorPrefix_last (by omega) p] at hpar
          have hsub1 : 3 + d + 1 - 1 = (2 + d) + 1 := by omega
          have hf1 : (⟨3 + d + 1 - 1, by omega⟩ : Fin (3 + d + 1)) = ⟨3 + d, by omega⟩ := by apply Fin.ext; dsimp only; omega
          rw [hf1, hptop, Bool.xor_false, hsub1, xorPrefix] at hpar
          have hlt1 : 2 + d < 3 + d + 1 := by omega
          rw [dif_pos hlt1] at hpar
          have hf2 : (⟨2 + d, hlt1⟩ : Fin (3 + d + 1)) = k := by apply Fin.ext; dsimp only; omega
          rw [hf2] at hpar
          revert hpar
          cases xorPrefix p (2 + d) <;> cases p k <;> decide
        · have h1 : 1 ≤ k.val ∧ k.val - 1 ≤ d := by omega
          have h2 : 2 ≤ k.val ∧ k.val - 2 ≤ d := by omega
          rw [dif_pos h1, dif_pos h2]
          have hs1 : k.val - 1 + 2 = (k.val - 2 + 2) + 1 := by omega
          rw [hs1, xorPrefix]
          have hlt : k.val - 2 + 2 < 3 + d + 1 := by omega
          rw [dif_pos hlt]
          have hfin : (⟨k.val - 2 + 2, hlt⟩ : Fin (3 + d + 1)) = k := by apply Fin.ext; dsimp only; omega
          rw [hfin]
          cases xorPrefix p (k.val - 2 + 2) <;> cases p k <;> rfl

/-- Exact division by c_{2,0}: p in HomPoly (3 + d) vanishes on u=0, v=0, u=v iff p = c_{2,0} * q! -/
theorem hmul_c20_range_iff {d : Nat} (p : HomPoly (3 + d)) :
    (∃ q : HomPoly d, hmul hpC20 q = p) ↔
    (p ⟨0, by omega⟩ = false ∧ p ⟨3 + d, by omega⟩ = false ∧ vparity p = false) := by
  constructor
  · rintro ⟨q, rfl⟩
    refine ⟨?_, ?_, ?_⟩
    · rw [hmul_c20_apply]
      have h1 : ¬ (1 ≤ 0 ∧ 0 - 1 ≤ d) := by omega
      have h2 : ¬ (2 ≤ 0 ∧ 0 - 2 ≤ d) := by omega
      rw [dif_neg h1, dif_neg h2]; rfl
    · rw [hmul_c20_apply]
      have h1 : ¬ (1 ≤ 3 + d ∧ 3 + d - 1 ≤ d) := by omega
      have h2 : ¬ (2 ≤ 3 + d ∧ 3 + d - 2 ≤ d) := by omega
      rw [dif_neg h1, dif_neg h2]; rfl
    · rw [vparity_eq_xorPrefix, xorPrefix_hmul_c20 q (3 + d + 1) (Nat.le_refl _)]
      have hnot : ¬ (2 ≤ 3 + d + 1 ∧ 3 + d + 1 - 2 ≤ d) := by omega
      rw [dif_neg hnot]
  · intro ⟨hp0, hptop, hpar⟩
    exact ⟨divC20 p, hmul_c20_divC20 p hp0 hptop hpar⟩

/-- Key odd-degree lemma: every GL_2(F_2)-invariant polynomial of ODD degree has p_d = 0! -/
theorem isGL2Inv_top_zero_of_odd {d : Nat} (hodd : d % 2 = 1) (p : HomPoly d) (hinv : IsGL2Inv p) :
    p ⟨d, by omega⟩ = false := by
  -- Compare coeff (d - 1) of hswap (hshear (hswap p)) = p:
  -- since hswap p = p and hshear p = p, hshear p ⟨1, _⟩ = p ⟨1, _⟩!
  -- Look at hshear p ⟨1, _⟩ = C(d, 1) * p_0 xor C(d - 1, 0) * p_1 = (d % 2) * p_0 xor p_1!
  have h1 := congrFun hinv.2 ⟨1, by omega⟩
  simp only [hshear] at h1
  have hcongr : xorRange (d + 1) (fun j =>
      if h : j ≤ 1 ∧ j ≤ d then polyPow (d - j) (1 - j) && p ⟨j, by omega⟩ else false) =
      xor (polyPow d 1 && p ⟨0, by omega⟩) (p ⟨1, by omega⟩) := by
    have htrunc : ∀ n : Nat, 2 ≤ n →
        xorRange n (fun j => if h : j ≤ 1 ∧ j ≤ d then polyPow (d - j) (1 - j) && p ⟨j, by omega⟩ else false) =
        xorRange 2 (fun j => if h : j ≤ 1 ∧ j ≤ d then polyPow (d - j) (1 - j) && p ⟨j, by omega⟩ else false) := by
      intro n hn; induction n with
      | zero => omega
      | succ n ihn =>
        by_cases heq : 2 = n + 1
        · rw [heq]
        · rw [xorRange, ihn (by omega)]
          have hnot : ¬ (n ≤ 1 ∧ n ≤ d) := by omega
          simp [hnot]
    rw [htrunc (d + 1) (by omega)]
    simp only [xorRange, Nat.sub_zero, Nat.sub_self, polyPow_zero_right]
    have ha0 : 0 ≤ 1 ∧ 0 ≤ d := by omega
    have ha1 : 1 ≤ 1 ∧ 1 ≤ d := by omega
    simp [ha0, ha1]
  rw [hcongr] at h1
  have hpoly1 : polyPow d 1 = true := by
    rw [lucas_mod2]
    have h1and : (1 &&& d) = 1 := by
      apply Nat.eq_of_testBit_eq; intro i
      rw [Nat.testBit_and]
      cases i with
      | zero => rw [Nat.testBit_zero, Nat.testBit_zero]; simp [hodd]
      | succ i =>
        have h0 : (1 : Nat).testBit (i + 1) = false := by
          apply Nat.testBit_lt_two_pow
          have : 2 ≤ 2 ^ (i + 1) := by
            calc 2 = 2 ^ 1 := rfl
              _ ≤ 2 ^ (i + 1) := Nat.pow_le_pow_right (by omega) (by omega)
          omega
        simp [h0]
    simp [h1and]
  rw [hpoly1, Bool.true_and] at h1
  have hp0 : p ⟨0, by omega⟩ = false := by
    revert h1
    cases p ⟨0, by omega⟩ <;> cases p ⟨1, by omega⟩ <;> decide
  have hsw := congrFun hinv.1 ⟨d, by omega⟩
  simp only [hswap, Nat.sub_self] at hsw
  rw [← hsw, hp0]

/-- Key vanishing lemma: if p is GL_2(F_2)-invariant and p_d = 0, then p_0 = 0 and vparity p = 0! -/
theorem isGL2Inv_vanish_of_top_zero {d : Nat} (p : HomPoly d) (hinv : IsGL2Inv p)
    (htop : p ⟨d, by omega⟩ = false) :
    p ⟨0, by omega⟩ = false ∧ vparity p = false := by
  have hp0 : p ⟨0, by omega⟩ = false := by
    have hsw := congrFun hinv.1 ⟨0, by omega⟩
    simp only [hswap, Nat.sub_zero] at hsw
    rw [← hsw, htop]
  have hpar : vparity p = false := by
    have hsh := congrFun hinv.2 ⟨d, by omega⟩
    rw [htop] at hsh
    simp only [hshear] at hsh
    rw [vparity_eq_xorPrefix]
    have heq : xorPrefix p (d + 1) = xorRange (d + 1) (fun j =>
        if h : j ≤ d ∧ j ≤ d then polyPow (d - j) (d - j) && p ⟨j, by omega⟩ else false) := by
      have hgen : ∀ n : Nat, n ≤ d + 1 →
          xorPrefix p n = xorRange n (fun j =>
            if h : j ≤ d ∧ j ≤ d then polyPow (d - j) (d - j) && p ⟨j, by omega⟩ else false) := by
        intro n hn; induction n with
        | zero => rfl
        | succ n ihn =>
          rw [xorPrefix, xorRange, ihn (by omega)]
          have hlt : n < d + 1 := by omega
          have hle : n ≤ d ∧ n ≤ d := by omega
          simp [hlt, hle, polyPow_self]
      exact hgen (d + 1) (Nat.le_refl _)
    rw [heq, hsh]
  exact ⟨hp0, hpar⟩

/-- Recurrence for count23(d + 3): count23 (d + 3) = count23 d + (if (d + 3) % 2 = 0 then 1 else 0). -/
theorem count23_add_three (d : Nat) :
    count23 (d + 3) = count23 d + (if (d + 3) % 2 = 0 then 1 else 0) := by
  rw [← delta_eq_count23 (d + 3), ← delta_eq_count23 d]
  rw [delta_of_ge3 (d + 3 + 3) (by omega), delta_of_ge3 (d + 3) (by omega)]
  split <;> split <;> split <;> omega

/-- COMPLETE 2-VARIABLE DICKSON'S THEOREM OVER F_2 (for EVERY degree d : Nat):
    The space of GL_2(F_2)-invariant homogeneous polynomials of degree d has
    EXACT cardinality 2 ^ (count23 d)! -/
theorem dickson_gl2_f2_card : ∀ d : Nat, cardVec (IsGL2Inv (d := d)) = 2 ^ count23 d := by
  intro d
  induction d using Nat.strongRecOn with
  | ind d ih =>
    by_cases hlt : d < 3
    · match d with
      | 0 =>
        have hcount : count23 0 = 1 := rfl
        rw [hcount]
        have hall : cardVec (IsGL2Inv (d := 0)) = cardVec (d := 1) (fun _ => True) := by
          unfold cardVec; apply countPred_congr; intro p _
          refine ⟨fun _ => trivial, fun _ => ⟨?_, ?_⟩⟩
          · funext k; rcases k with ⟨k, hk⟩; match k with | 0 => rfl | _ + 1 => omega
          · funext k; rcases k with ⟨k, hk⟩; match k with
            | 0 => simp [hshear, xorRange, polyPow_zero_right]
            | _ + 1 => omega
        rw [hall, cardVec_true]
      | 1 =>
        have hcount : count23 1 = 0 := rfl
        rw [hcount]
        have h1 : countPred [vzero] (IsGL2Inv (d := 1)) = 1 := by
          rw [countPred_cons, countPred_nil, decP_true (isGL2Inv_subspace 1).zero_mem]; rfl
        refine Eq.trans ?_ h1
        exact countPred_eq_of_bij (allVecs_noDup 2) (fun x _ => mem_allVecs x)
          ⟨by simp, trivial⟩ (fun y hy => by
            have htop := isGL2Inv_top_zero_of_odd (d := 1) rfl y hy
            have ⟨hp0, _⟩ := isGL2Inv_vanish_of_top_zero y hy htop
            have hy0 : y = vzero := by
              funext k; rcases k with ⟨k, hk⟩
              match k with
              | 0 => exact hp0
              | 1 => exact htop
              | _ + 2 => omega
            subst hy0; simp)
          id id (fun _ h => h) (fun _ h => h) (fun _ _ => rfl) (fun _ _ => rfl)
      | 2 =>
        have hcount : count23 2 = 1 := rfl
        rw [hcount]
        have hne : (vzero : HomPoly 2) ≠ hpC21 := by
          intro h; have := congrFun h ⟨0, by omega⟩; exact Bool.noConfusion this
        have h2 : countPred [vzero, hpC21] (IsGL2Inv (d := 2)) = 2 := by
          rw [countPred_cons, countPred_cons, countPred_nil,
              decP_true (isGL2Inv_subspace 2).zero_mem, decP_true hpC21_inv]; rfl
        refine Eq.trans ?_ h2
        exact countPred_eq_of_bij (allVecs_noDup 3) (fun x _ => mem_allVecs x)
          ⟨by simp [hne], ⟨by simp, trivial⟩⟩ (fun p hp => by
            have hsw0 := congrFun hp.1 ⟨0, by omega⟩
            simp only [hswap] at hsw0
            have hsh2 := congrFun hp.2 ⟨2, by omega⟩
            simp only [hshear, xorRange, polyPow] at hsh2
            cases h0 : p ⟨0, by omega⟩
            · have hp2 : p ⟨2, by omega⟩ = false := by rw [← h0]; exact hsw0
              have hp1 : p ⟨1, by omega⟩ = false := by
                cases h1 : p ⟨1, by omega⟩
                · rfl
                · have h0' : p 0 = false := h0
                  have h1' : p 1 = true := h1
                  have h2' : p 2 = false := hp2
                  simp [h0', h1', h2'] at hsh2
              have hz : p = vzero := by
                funext k; rcases k with ⟨k, hk⟩
                match k with
                | 0 => exact h0
                | 1 => exact hp1
                | 2 => exact hp2
                | _ + 3 => omega
              subst hz; simp
            · have hp2 : p ⟨2, by omega⟩ = true := by rw [← h0]; exact hsw0
              have hp1 : p ⟨1, by omega⟩ = true := by
                cases h1 : p ⟨1, by omega⟩
                · have h0' : p 0 = true := h0
                  have h1' : p 1 = false := h1
                  have h2' : p 2 = true := hp2
                  simp [h0', h1', h2'] at hsh2
                · rfl
              have hc : p = hpC21 := by
                funext k; rcases k with ⟨k, hk⟩
                match k with
                | 0 => exact h0
                | 1 => exact hp1
                | 2 => exact hp2
                | _ + 3 => omega
              subst hc; simp)
          id id (fun _ h => h) (fun _ h => h) (fun _ _ => rfl) (fun _ _ => rfl)
    · -- d >= 3: write d = 3 + d'!
      obtain ⟨d', hd_eq⟩ : ∃ d', 3 + d' = d := ⟨d - 3, by omega⟩
      have hrec : cardVec (IsGL2Inv (d := d')) = 2 ^ count23 d' := ih d' (by omega)
      have hker_card : cardVec (fun p : HomPoly (3 + d') => IsGL2Inv p ∧ p ⟨3 + d', by omega⟩ = false) =
          cardVec (IsGL2Inv (d := d')) := by
        have hmap_back : ∀ p : HomPoly (3 + d'), IsGL2Inv p ∧ p ⟨3 + d', by omega⟩ = false →
            hmul hpC20 (divC20 p) = p := by
          intro p ⟨hinv, htop⟩
          have ⟨hp0, hpar⟩ := isGL2Inv_vanish_of_top_zero p hinv htop
          exact hmul_c20_divC20 p hp0 htop hpar
        unfold cardVec
        exact countPred_eq_of_bij (allVecs_noDup (3 + d' + 1)) (fun x _ => mem_allVecs x)
          (allVecs_noDup (d' + 1)) (fun y _ => mem_allVecs y)
          divC20 (hmul hpC20)
          (fun p hp => by
            have hmul_p := hmap_back p hp
            refine ⟨hmul_c20_inj ?_, hmul_c20_inj ?_⟩
            · rw [← hpC20_inv.1, ← hswap_hmul, hmul_p, hp.1.1, hpC20_inv.1, hmul_p]
            · rw [← hpC20_inv.2, ← hshear_hmul, hmul_p, hp.1.2, hpC20_inv.2, hmul_p])
          (fun q hq => ⟨⟨by rw [hswap_hmul, hpC20_inv.1, hq.1], by rw [hshear_hmul, hpC20_inv.2, hq.2]⟩,
            by rw [hmul_c20_apply]; dsimp only
               have h1 : ¬ (1 ≤ 3 + d' ∧ 3 + d' - 1 ≤ d') := by omega
               have h2 : ¬ (2 ≤ 3 + d' ∧ 3 + d' - 2 ≤ d') := by omega
               rw [dif_neg h1, dif_neg h2]; rfl⟩)
          (fun p hp => hmap_back p hp)
          (fun q _ => divC20_hmul_c20 q)
      have hcnt : count23 (3 + d') = count23 d' + (if (3 + d') % 2 = 0 then 1 else 0) := by
        have := count23_add_three d'
        rw [Nat.add_comm d' 3] at this; exact this
      subst hd_eq
      by_cases hpar : (3 + d') % 2 = 0
      · let evTop : HomPoly (3 + d') → Vec 1 := fun p _ => p ⟨3 + d', by omega⟩
        have hev_lin : IsF2Linear evTop := fun _ _ => rfl
        have hrn := rank_nullity_card (isGL2Inv_subspace (3 + d')) hev_lin
        have hker_eq : cardVec (fun p : HomPoly (3 + d') => IsGL2Inv p ∧ evTop p = vzero) =
            cardVec (fun p : HomPoly (3 + d') => IsGL2Inv p ∧ p ⟨3 + d', by omega⟩ = false) := by
          unfold cardVec; apply countPred_congr; intro p _
          constructor
          · intro ⟨h1, h2⟩; exact ⟨h1, congrFun h2 ⟨0, by omega⟩⟩
          · intro ⟨h1, h2⟩; refine ⟨h1, ?_⟩; funext i; exact h2
        have him_eq : cardVec (fun y : Vec 1 => ∃ p : HomPoly (3 + d'), IsGL2Inv p ∧ evTop p = y) = 2 := by
          have hall : cardVec (fun y : Vec 1 => ∃ p : HomPoly (3 + d'), IsGL2Inv p ∧ evTop p = y) =
              cardVec (d := 1) (fun _ => True) := by
            unfold cardVec; apply countPred_congr; intro y _
            refine ⟨fun _ => trivial, fun _ => ?_⟩
            cases hy : y ⟨0, by omega⟩
            · refine ⟨vzero, (isGL2Inv_subspace (3 + d')).zero_mem, ?_⟩
              funext i; rcases i with ⟨i, hi⟩
              match i with | 0 => exact hy.symm | _ + 1 => omega
            · let m2 := (3 + d') / 2
              have hm2 : 2 * m2 = 3 + d' := by omega
              let w : HomPoly (3 + d') := fun k => hpC21Pow m2 ⟨k.val, by omega⟩
              have ⟨hwinv, hwtop⟩ := hpC21Pow_inv_and_top m2
              have hgen : ∀ n : Nat, ∀ heq : 2 * m2 = n,
                  IsGL2Inv (fun k : Fin (n + 1) => hpC21Pow m2 ⟨k.val, by omega⟩) ∧
                  hpC21Pow m2 ⟨n, by omega⟩ = true := by
                intro n heq; subst heq; exact ⟨hwinv, hwtop⟩
              have hw_eq : IsGL2Inv w ∧ w ⟨3 + d', by omega⟩ = true := hgen (3 + d') hm2
              refine ⟨w, hw_eq.1, ?_⟩
              funext i; rcases i with ⟨i, hi⟩
              match i with
              | 0 => dsimp only [evTop]; rw [hw_eq.2, hy]
              | _ + 1 => omega
          rw [hall, cardVec_true]
        rw [hrn, hker_eq, hker_card, hrec, him_eq, hcnt]
        simp only [hpar, ↓reduceIte, Nat.pow_succ]
      · have hodd : (3 + d') % 2 = 1 := by omega
        have hall : cardVec (IsGL2Inv (d := 3 + d')) =
            cardVec (fun p : HomPoly (3 + d') => IsGL2Inv p ∧ p ⟨3 + d', by omega⟩ = false) := by
          unfold cardVec; apply countPred_congr; intro p _
          exact ⟨fun h => ⟨h, isGL2Inv_top_zero_of_odd hodd p h⟩, fun h => h.1⟩
        rw [hall, hker_card, hrec, hcnt]
        simp [hpar]

/-! ### Part 4: Exact GL_2(F_2) Transfer Image Cardinality = 2 ^ delta s -/

/-- The GL_2(F_2) = S_3 transfer operator on HomPoly s. -/
def hTr {s : Nat} (f : HomPoly s) : HomPoly s :=
  f ⊕ᵥ hswap f ⊕ᵥ hshear f ⊕ᵥ hswap (hshear f) ⊕ᵥ hshear (hswap f) ⊕ᵥ hswap (hshear (hswap f))

theorem hTr_linear (s : Nat) : IsF2Linear (hTr (s := s)) := by
  intro f g
  unfold hTr
  simp only [hswap_vxor, hshear_vxor]
  funext k; simp only [vxor]
  cases f k <;> cases g k <;>
  cases hswap f k <;> cases hswap g k <;>
  cases hshear f k <;> cases hshear g k <;>
  cases hswap (hshear f) k <;> cases hswap (hshear g) k <;>
  cases hshear (hswap f) k <;> cases hshear (hswap g) k <;>
  cases hswap (hshear (hswap f)) k <;> cases hswap (hshear (hswap g)) k <;> rfl

/-- Helper: S_3 braid relation hshear (hswap (hshear f)) = hswap (hshear (hswap f))! -/
theorem hshear_hswap_hshear {s : Nat} (f : HomPoly s) :
    hshear (hswap (hshear f)) = hswap (hshear (hswap f)) := by
  induction s with
  | zero =>
    funext i; rcases i with ⟨i, hi⟩
    match i with
    | 0 => simp [hshear, hswap, xorRange, polyPow_zero_right]
    | _ + 1 => omega
  | succ d ih =>
    let hpU : HomPoly 1 := fun i => decide (i.val = 1)
    let hpV : HomPoly 1 := fun i => decide (i.val = 0)
    have hU : hshear (hswap (hshear hpU)) = hswap (hshear (hswap hpU)) := by
      funext i; rcases i with ⟨i, hi⟩
      match i with | 0 => rfl | 1 => rfl | _ + 2 => omega
    have hV : hshear (hswap (hshear hpV)) = hswap (hshear (hswap hpV)) := by
      funext i; rcases i with ⟨i, hi⟩
      match i with | 0 => rfl | 1 => rfl | _ + 2 => omega
    have hmul_step : ∀ (b : HomPoly d) (a : HomPoly 1),
        hshear (hswap (hshear a)) = hswap (hshear (hswap a)) →
        hshear (hswap (hshear (hmul b a))) = hswap (hshear (hswap (hmul b a))) := by
      intro b a ha
      rw [hshear_hmul, hswap_hmul, hshear_hmul, ha, ih b, ← hswap_hmul, ← hshear_hmul, ← hswap_hmul]
    let q : HomPoly d := fun j => f ⟨j.val + 1, by omega⟩
    let vpow : HomPoly d := fun j => decide (j.val = 0)
    have hf_decomp : f = (if f ⟨0, by omega⟩ then hmul vpow hpV else vzero) ⊕ᵥ hmul q hpU := by
      funext i
      simp only [vxor, hmul, hpU, hpV, vpow, q]
      have hv_eval : hmul vpow hpV i = decide (i.val = 0) := by
        simp only [hmul, vpow, hpV]
        have hcongr : xorRange (d + 1) (fun j =>
            if h : j ≤ d ∧ j ≤ i.val ∧ i.val - j ≤ 1 then decide (j = 0) && decide (i.val - j = 0) else false) =
            xorRange (d + 1) (fun j => if j = 0 then decide (i.val = 0) else false) := by
          apply xorRange_congr; intro j hj
          by_cases hj0 : j = 0
          · subst hj0
            by_cases hi0 : i.val = 0
            · have hall : 0 ≤ d ∧ 0 ≤ i.val ∧ i.val - 0 ≤ 1 := by omega
              simp [hall, hi0]
            · by_cases hi1 : i.val ≤ 1
              · have hall : 0 ≤ d ∧ 0 ≤ i.val ∧ i.val - 0 ≤ 1 := by omega
                simp [hall, hi0]
              · have hnot : ¬ (0 ≤ d ∧ 0 ≤ i.val ∧ i.val - 0 ≤ 1) := by omega
                simp [hnot, hi0]
          · simp only [hj0, ↓reduceIte]
            split <;> simp [hj0]
        rw [hcongr, xorRange_single (d + 1) 0 (by omega)]
      have hu_eval : hmul q hpU i = if h : 1 ≤ i.val then f ⟨i.val, i.isLt⟩ else false := by
        simp only [hmul, q, hpU]
        by_cases hi : 1 ≤ i.val
        · simp only [hi, ↓reduceDIte]
          have hcongr : xorRange (d + 1) (fun j =>
              if h : j ≤ d ∧ j ≤ i.val ∧ i.val - j ≤ 1 then f ⟨j + 1, by omega⟩ && decide (i.val - j = 1) else false) =
              xorRange (d + 1) (fun j => if j = i.val - 1 then f ⟨i.val, i.isLt⟩ else false) := by
            apply xorRange_congr; intro j hj
            by_cases hjeq : j = i.val - 1
            · subst hjeq
              have hall : i.val - 1 ≤ d ∧ i.val - 1 ≤ i.val ∧ i.val - (i.val - 1) ≤ 1 := by omega
              have hsub1 : i.val - (i.val - 1) = 1 := by omega
              have hfin : (⟨i.val - 1 + 1, by omega⟩ : Fin (d + 1 + 1)) = ⟨i.val, i.isLt⟩ := by apply Fin.ext; dsimp only; omega
              rw [dif_pos hall, if_pos rfl, hsub1, hfin]; exact Bool.and_true _
            · rw [if_neg hjeq]
              by_cases hall : j ≤ d ∧ j ≤ i.val ∧ i.val - j ≤ 1
              · have hne1 : i.val - j ≠ 1 := by omega
                rw [dif_pos hall]; simp [hne1]
              · rw [dif_neg hall]
          rw [hcongr, xorRange_single (d + 1) (i.val - 1) (by omega)]
        · rw [dif_neg hi]
          rw [xorRange_congr (d + 1) _ (fun _ => false) (fun j _ => by
            have h0 : i.val = 0 := by omega
            split <;> simp [h0]), xorRange_false]
      change f i = xor ((if f ⟨0, by omega⟩ then hmul vpow hpV else vzero) i) (hmul q hpU i)
      rw [hu_eval]
      by_cases hi : 1 ≤ i.val
      · have hi0 : i.val ≠ 0 := by omega
        rw [dif_pos hi]
        cases hf0 : f ⟨0, by omega⟩
        · simp [vzero]
        · simp [hv_eval, hi0]
      · have hi0 : i.val = 0 := by omega
        have hfin : i = ⟨0, by omega⟩ := Fin.ext hi0
        rw [dif_neg hi, Bool.xor_false]
        cases hf0 : f ⟨0, by omega⟩
        · rw [hfin, hf0]; rfl
        · simp only [↓reduceIte]; rw [hv_eval, hi0, hfin, hf0]; rfl
    have h0_eq : hshear (hswap (hshear (vzero : HomPoly (d + 1)))) = hswap (hshear (hswap (vzero : HomPoly (d + 1)))) := by
      have hz_sh : hshear (vzero : HomPoly (d + 1)) = vzero := (isGL2Inv_subspace (d + 1)).zero_mem.2
      have hz_sw : hswap (vzero : HomPoly (d + 1)) = vzero := (isGL2Inv_subspace (d + 1)).zero_mem.1
      rw [hz_sh, hz_sw, hz_sh, hz_sw]
    rw [hf_decomp, hshear_vxor, hswap_vxor, hshear_vxor, hswap_vxor, hshear_vxor, hswap_vxor]
    rw [hmul_step q hpU hU]
    cases hf0 : f ⟨0, by omega⟩
    · simp only [Bool.false_eq_true, ↓reduceIte]; rw [h0_eq]
    · simp only [↓reduceIte]; rw [hmul_step vpow hpV hV]

theorem hTr_isGL2Inv {s : Nat} (f : HomPoly s) : IsGL2Inv (hTr f) := by
  have hre : ∀ a b c d e g : Vec (s + 1),
      (a ⊕ᵥ b ⊕ᵥ c ⊕ᵥ d ⊕ᵥ e ⊕ᵥ g) = (b ⊕ᵥ a ⊕ᵥ d ⊕ᵥ c ⊕ᵥ g ⊕ᵥ e) := by
    intro a b c d e g; funext i; simp only [vxor]
    cases a i <;> cases b i <;> cases c i <;> cases d i <;> cases e i <;> cases g i <;> rfl
  have hre2 : ∀ a b c d e g : Vec (s + 1),
      (c ⊕ᵥ e ⊕ᵥ a ⊕ᵥ g ⊕ᵥ b ⊕ᵥ d) = (a ⊕ᵥ b ⊕ᵥ c ⊕ᵥ d ⊕ᵥ e ⊕ᵥ g) := by
    intro a b c d e g; funext i; simp only [vxor]
    cases a i <;> cases b i <;> cases c i <;> cases d i <;> cases e i <;> cases g i <;> rfl
  constructor
  · unfold hTr
    simp only [hswap_vxor, hswap_invol]
    exact (hre f (hswap f) (hshear f) (hswap (hshear f)) (hshear (hswap f)) (hswap (hshear (hswap f)))).symm
  · unfold hTr
    simp only [hshear_vxor, hshear_invol, hshear_hswap_hshear, hswap_invol]
    exact hre2 f (hswap f) (hshear f) (hswap (hshear f)) (hshear (hswap f)) (hswap (hshear (hswap f)))

/-- Every transfer image hTr f vanishes at u^s (i.e. (hTr f)_s = 0), hence also at v^s and u = v! -/
theorem hTr_top_zero {s : Nat} (f : HomPoly s) : hTr f ⟨s, by omega⟩ = false := by
  -- Evaluate hTr f at k = s:
  --   (f)_s, (hswap f)_s = f_0, (hshear f)_s = vparity f,
  --   (hswap (hshear f))_s = (hshear f)_0 = f_0,
  --   (hshear (hswap f))_s = vparity (hswap f) = vparity f,
  --   (hswap (hshear (hswap f)))_s = (hshear (hswap f))_0 = (hswap f)_0 = f_s!
  -- Every term appears TWICE and cancels in char 2!
  have hsh0 : ∀ p : HomPoly s, hshear p ⟨0, by omega⟩ = p ⟨0, by omega⟩ := by
    intro p; simp only [hshear]
    have hcongr : xorRange (s + 1) (fun j =>
        if h : j ≤ 0 ∧ j ≤ s then polyPow (s - j) (0 - j) && p ⟨j, by omega⟩ else false) =
        xorRange (s + 1) (fun j => if j = 0 then p ⟨0, by omega⟩ else false) := by
      apply xorRange_congr; intro j _
      by_cases hj : j = 0
      · subst hj; simp [polyPow_zero_right]
      · have hnot : ¬ (j ≤ 0 ∧ j ≤ s) := by omega
        simp [hj, hnot]
    rw [hcongr, xorRange_single (s + 1) 0 (by omega)]
  have hsh_top : ∀ p : HomPoly s, hshear p ⟨s, by omega⟩ = vparity p := by
    intro p; simp only [hshear]; rw [vparity_eq_xorPrefix]
    have hgen : ∀ n : Nat, n ≤ s + 1 →
        xorRange n (fun j => if h : j ≤ s ∧ j ≤ s then polyPow (s - j) (s - j) && p ⟨j, by omega⟩ else false) =
        xorPrefix p n := by
      intro n hn; induction n with
      | zero => rfl
      | succ n ihn =>
        rw [xorRange, xorPrefix, ihn (by omega)]
        have hlt : n < s + 1 := by omega
        have hle : n ≤ s ∧ n ≤ s := by omega
        simp [hlt, hle, polyPow_self]
    exact hgen (s + 1) (Nat.le_refl _)
  have hpar_swap : vparity (hswap f) = vparity f := by
    rw [vparity_eq_xorPrefix, vparity_eq_xorPrefix]
    have hxp : ∀ p : HomPoly s, xorPrefix p (s + 1) = xorRange (s + 1) (fun i => if h : i < s + 1 then p ⟨i, h⟩ else false) := by
      intro p
      have hgen : ∀ n : Nat, xorPrefix p n = xorRange n (fun i => if h : i < s + 1 then p ⟨i, h⟩ else false) := by
        intro n; induction n with
        | zero => rfl
        | succ n ihn => rw [xorPrefix, xorRange, ihn]
      exact hgen (s + 1)
    rw [hxp, hxp, ← xorRange_rev (s + 1)]
    apply xorRange_congr; intro i hi
    have hlt1 : s + 1 - 1 - i < s + 1 := by omega
    have hlt2 : i < s + 1 := hi
    simp only [hlt1, hlt2, ↓reduceDIte, hswap]
    congr 1; apply Fin.ext; dsimp only; omega
  unfold hTr; simp only [vxor]
  have t2 : hswap f ⟨s, by omega⟩ = f ⟨0, by omega⟩ := by simp [hswap]
  have t3 : hshear f ⟨s, by omega⟩ = vparity f := hsh_top f
  have t4 : hswap (hshear f) ⟨s, by omega⟩ = f ⟨0, by omega⟩ := by
    simp only [hswap, Nat.sub_self]; exact hsh0 f
  have t5 : hshear (hswap f) ⟨s, by omega⟩ = vparity f := by
    rw [hsh_top (hswap f), hpar_swap]
  have t6 : hswap (hshear (hswap f)) ⟨s, by omega⟩ = f ⟨s, by omega⟩ := by
    simp only [hswap, Nat.sub_self]; rw [hsh0 (hswap f)]; simp [hswap]
  rw [t2, t3, t4, t5, t6]
  cases f ⟨s, by omega⟩ <;> cases f ⟨0, by omega⟩ <;> cases vparity f <;> rfl

/-- Witness: hTr hpUV2 = hpC20! -/
theorem hTr_hpUV2 : hTr hpUV2 = hpC20 := by
  funext k; rcases k with ⟨k, hk⟩
  match k with
  | 0 => rfl
  | 1 => rfl
  | 2 => rfl
  | 3 => rfl
  | _ + 4 => omega

/-- GL_2(F_2)-invariant linearity of hTr: hTr (f * q) = (hTr f) * q for q in IsGL2Inv! -/
theorem hTr_mul_inv {d1 d2 : Nat} (f : HomPoly d1) (q : HomPoly d2) (hq : IsGL2Inv q) :
    hTr (hmul f q) = hmul (hTr f) q := by
  unfold hTr
  simp only [hswap_hmul, hshear_hmul, hq.1, hq.2, hmul_vxor_left]

/-- EXACT GL_2(F_2) TRANSFER IMAGE CARDINALITY (Proposition 3.7 Step 2, ALL s : Nat):
    cardVec (im (hTr s)) = 2 ^ delta s! -/
theorem gl2_transfer_image_card (s : Nat) :
    cardVec (fun p : HomPoly s => ∃ f : HomPoly s, hTr f = p) = 2 ^ delta s := by
  by_cases hlt : s < 3
  · have hd0 : delta s = 0 := by unfold delta; simp [hlt]
    rw [hd0]
    have hzero : ∀ f : HomPoly s, hTr f = vzero := by
      intro f
      have hinv := hTr_isGL2Inv f
      have htop := hTr_top_zero f
      have ⟨hp0, hpar⟩ := isGL2Inv_vanish_of_top_zero (hTr f) hinv htop
      match s with
      | 0 =>
        funext k; rcases k with ⟨k, hk⟩
        match k with | 0 => exact htop | _ + 1 => omega
      | 1 =>
        funext k; rcases k with ⟨k, hk⟩
        match k with | 0 => exact hp0 | 1 => exact htop | _ + 2 => omega
      | 2 =>
        funext k; rcases k with ⟨k, hk⟩
        match k with
        | 0 => exact hp0
        | 1 =>
          rw [vparity_eq_xorPrefix] at hpar
          simp only [xorPrefix, show (0 : Nat) < 3 by omega, show (1 : Nat) < 3 by omega,
            show (2 : Nat) < 3 by omega, ↓reduceDIte, hp0, htop] at hpar
          simpa using hpar
        | 2 => exact htop
        | _ + 3 => omega
    have h1 : countPred [vzero] (fun p : HomPoly s => ∃ f : HomPoly s, hTr f = p) = 1 := by
      rw [countPred_cons, countPred_nil, decP_true ⟨vzero, hzero vzero⟩]; rfl
    refine Eq.trans ?_ h1
    exact countPred_eq_of_bij (allVecs_noDup (s + 1)) (fun x _ => mem_allVecs x)
      ⟨by simp, trivial⟩ (fun p ⟨f, hf⟩ => by rw [← hf, hzero f]; simp)
      id id (fun _ h => h) (fun _ h => h) (fun _ _ => rfl) (fun _ _ => rfl)
  · obtain ⟨d, hs_eq⟩ : ∃ d, 3 + d = s := ⟨s - 3, by omega⟩
    have hdelta : delta (3 + d) = count23 d := by
      rw [Nat.add_comm 3 d]; exact delta_eq_count23 d
    subst hs_eq
    rw [hdelta, ← dickson_gl2_f2_card d]
    have him_iff : ∀ p : HomPoly (3 + d),
        (∃ f : HomPoly (3 + d), hTr f = p) ↔ (∃ q : HomPoly d, IsGL2Inv q ∧ hmul hpC20 q = p) := by
      intro p
      constructor
      · rintro ⟨f, rfl⟩
        have hinv := hTr_isGL2Inv f
        have htop := hTr_top_zero f
        have ⟨hp0, hpar⟩ := isGL2Inv_vanish_of_top_zero (hTr f) hinv htop
        obtain ⟨q, hq⟩ := (hmul_c20_range_iff (hTr f)).mpr ⟨hp0, htop, hpar⟩
        refine ⟨q, ⟨hmul_c20_inj ?_, hmul_c20_inj ?_⟩, hq⟩
        · rw [← hpC20_inv.1, ← hswap_hmul, hq, hinv.1, hpC20_inv.1, hq]
        · rw [← hpC20_inv.2, ← hshear_hmul, hq, hinv.2, hpC20_inv.2, hq]
      · rintro ⟨q, hqinv, rfl⟩
        refine ⟨hmul hpUV2 q, ?_⟩
        rw [hTr_mul_inv hpUV2 q hqinv, hTr_hpUV2]
    unfold cardVec
    exact countPred_eq_of_bij (allVecs_noDup (3 + d + 1)) (fun x _ => mem_allVecs x)
      (allVecs_noDup (d + 1)) (fun y _ => mem_allVecs y)
      divC20 (hmul hpC20)
      (fun p hp => by
        obtain ⟨q, hqinv, hqp⟩ := (him_iff p).mp hp
        rw [← hqp, divC20_hmul_c20 q]; exact hqinv)
      (fun q hq => (him_iff (hmul hpC20 q)).mpr ⟨q, hq, rfl⟩)
      (fun p hp => by
        obtain ⟨q, _, hqp⟩ := (him_iff p).mp hp
        rw [← hqp, divC20_hmul_c20 q])
      (fun q _ => divC20_hmul_c20 q)

end JordanFlag

