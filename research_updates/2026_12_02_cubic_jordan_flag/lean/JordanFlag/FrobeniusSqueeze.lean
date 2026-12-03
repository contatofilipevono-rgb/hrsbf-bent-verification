/-
  JordanFlag/FrobeniusSqueeze.lean
  Complete, zero-Mathlib, zero-sorry formalization of Proposition 3.7 (all k >= 2, m = 2^{k-1}):
    1. Modular binomial identities over F_2 for m = 2^r:
       1D Pascal involution, circular Vandermonde, shifted-Pascal sum, and exact s23Kernel recurrence.
    2. Group algebra B_m = F_2[Z_m^2] ~ F_2[u_1, u_2]/(u_1^m, u_2^m) with 2D Pascal involution P2
       and Frobenius pairing tau_0(f * g) = gpair (P2 f) (P2 g):
         upair e_{a,b} e_{c,d} = decide (a + c < m && b + d < m).
    3. Exact S_3-action on B_m, self-adjointness of uAlt under upair, filtration stability
         uAlt(I_s) subseteq I_s, and exact graded identification:
         - Low degrees 0 <= s <= m - 1: gr_s(uAlt) = hTr s, image card = 2 ^ delta s.
         - High degrees t = 2m - 2 - s (0 <= s <= m - 2): grTrHi m s is vdot-adjoint to hTr s,
           hence image card = 2 ^ delta s by adjoint_im_card_eq.
    4. Exact free S_3-orbit count on {(i,j) in Z_m^2 : i != 0, j != 0, i != j} (3 nmid 2^r),
       yielding upper bound cardVec (im uAlt) <= 2 ^ ((m - 1) * (m - 2) / 6).
    5. Exact Frobenius Squeeze Theorem (Proposition 3.7 end-to-end):
         cardVec (uAlt (I_m))     = 2 ^ sumDelta (m - 1)
         cardVec (uAlt (I_{m-1})) = 2 ^ (sumDelta (m - 1) + delta (m - 1))
         cardVec (uAlt (B_m))     = 2 ^ ((m - 1) * (m - 2) / 6).
  Zero Mathlib dependency, zero sorry, kernel-verified in Lean 4.19.0.
-/

import JordanFlag.Basic
import JordanFlag.DimensionFormula
import JordanFlag.F2LinAlg
import JordanFlag.LeibnizBasis
import JordanFlag.DicksonHom

namespace JordanFlag

/-! ### Part 1: Modular Binomial Identities over F_2 for m = 2^r -/

theorem cardVec_mono {d : Nat} {P Q : Vec d → Prop} (h : ∀ x, P x → Q x) :
    cardVec P ≤ cardVec Q := by
  unfold cardVec
  have hgen : ∀ l : List (Vec d), countPred l P ≤ countPred l Q := by
    intro l; induction l with
    | nil => simp [countPred]
    | cons x xs ih =>
      rw [countPred_cons, countPred_cons]
      by_cases hxP : P x
      · rw [decP_true hxP, decP_true (h x hxP)]; simp only [↓reduceIte]; omega
      · rw [decP_false hxP]; simp only [Bool.false_eq_true, ↓reduceIte]
        by_cases hxQ : Q x
        · rw [decP_true hxQ]; simp only [↓reduceIte]; omega
        · rw [decP_false hxQ]; simp only [Bool.false_eq_true, ↓reduceIte]; omega
  exact hgen (allVecs d)

theorem cardVec_eq_one_of_unique {d : Nat} {P : Vec d → Prop}
    (h0 : P vzero) (huniq : ∀ x, P x → x = vzero) : cardVec P = 1 := by
  have h1 : countPred [vzero] P = 1 := by
    rw [countPred_cons, countPred_nil, decP_true h0]; rfl
  refine Eq.trans ?_ h1
  unfold cardVec
  exact countPred_eq_of_bij (allVecs_noDup d) (fun x _ => mem_allVecs x)
    ⟨by simp, trivial⟩ (fun x hx => by rw [huniq x hx]; simp)
    id id (fun _ h => h) (fun _ h => h) (fun _ _ => rfl) (fun _ _ => rfl)

theorem xorRange_and_left (b : Bool) (n : Nat) (f : Nat → Bool) :
    (b && xorRange n f) = xorRange n (fun i => b && f i) := by
  induction n with
  | zero => simp [xorRange]
  | succ n ih =>
    simp only [xorRange, ← ih]
    cases b <;> cases xorRange n f <;> cases f n <;> rfl

theorem xorRange_and_right (b : Bool) (n : Nat) (f : Nat → Bool) :
    (xorRange n f && b) = xorRange n (fun i => f i && b) := by
  induction n with
  | zero => simp [xorRange]
  | succ n ih =>
    simp only [xorRange, ← ih]
    cases b <;> cases xorRange n f <;> cases f n <;> rfl

theorem xorRange_shift_one {m : Nat} (hm : 0 < m) (f : Nat → Bool) :
    xorRange m (fun i => f ((i + 1) % m)) = xorRange m f := by
  have hsplit : ∀ t : Nat, t < m →
      xorRange t (fun i => f ((i + 1) % m)) = xorRange t (fun i => f (i + 1)) := by
    intro t ht; apply xorRange_congr; intro i hi
    rw [Nat.mod_eq_of_lt (by omega)]
  have hstep : ∀ n : Nat, xorRange (n + 1) f = xor (f 0) (xorRange n (fun i => f (i + 1))) := by
    intro n; induction n with
    | zero => simp [xorRange]
    | succ n ih => rw [xorRange, ih, xorRange, Bool.xor_assoc]
  have hm1 : m = (m - 1) + 1 := by omega
  have h1 : xorRange m (fun i => f ((i + 1) % m)) =
      xor (xorRange (m - 1) (fun i => f ((i + 1) % m))) (f ((m - 1 + 1) % m)) := by
    conv => lhs; arg 1; rw [hm1]
    rfl
  have h2 : xorRange m f = xor (f 0) (xorRange (m - 1) (fun i => f (i + 1))) := by
    conv => lhs; arg 1; rw [hm1]
    exact hstep (m - 1)
  rw [h1, h2, hsplit (m - 1) (by omega)]
  have hlast : (m - 1 + 1) % m = 0 := by
    have : m - 1 + 1 = m := by omega
    rw [this, Nat.mod_self]
  rw [hlast, Bool.xor_comm]

theorem xorRange_shift_add {m : Nat} (hm : 0 < m) (s : Nat) (f : Nat → Bool) :
    xorRange m (fun i => f ((i + s) % m)) = xorRange m f := by
  induction s with
  | zero =>
    apply xorRange_congr; intro i hi
    rw [Nat.add_zero, Nat.mod_eq_of_lt hi]
  | succ s ih =>
    have h1 : xorRange m (fun i => f ((i + (s + 1)) % m)) =
        xorRange m (fun i => f ((((i + 1) % m) + s) % m)) := by
      apply xorRange_congr; intro i _
      have heq : (((i + 1) % m) + s) % m = (i + (s + 1)) % m := by
        rw [Nat.add_mod, Nat.mod_mod, ← Nat.add_mod]; congr 1; omega
      rw [heq]
    rw [h1, xorRange_shift_one hm (fun i => f ((i + s) % m)), ih]

theorem xorRange_neg_mod {m : Nat} (hm : 0 < m) (f : Nat → Bool) :
    xorRange m (fun i => f ((m - i) % m)) = xorRange m f := by
  have hm1 : m = (m - 1) + 1 := by omega
  have hstep : ∀ g : Nat → Bool,
      xorRange m g = xor (g 0) (xorRange (m - 1) (fun i => g (i + 1))) := by
    intro g
    have haux : ∀ n : Nat, xorRange (n + 1) g = xor (g 0) (xorRange n (fun i => g (i + 1))) := by
      intro n; induction n with
      | zero => simp [xorRange]
      | succ n ih => rw [xorRange, ih, xorRange, Bool.xor_assoc]
    conv => lhs; rw [hm1]
    exact haux (m - 1)
  rw [hstep (fun i => f ((m - i) % m)), hstep f]
  have h0 : (m - 0) % m = 0 := by simp [Nat.mod_self]
  rw [h0]
  congr 1
  rw [← xorRange_rev (m - 1)]
  apply xorRange_congr; intro i hi
  have h1 : (m - (m - 1 - 1 - i + 1)) % m = i + 1 := by
    have h2 : m - (m - 1 - 1 - i + 1) = i + 1 := by omega
    rw [h2, Nat.mod_eq_of_lt (by omega)]
  rw [h1]

/-- 1D Pascal involution identity over F_2:
    xor_{k=0}^{m-1} C(a, k) * C(k, c) = decide (a = c) for a, c < m. -/
theorem polyPow_pascal_inv {m a c : Nat} (ha : a < m) (hc : c < m) :
    xorRange m (fun k => polyPow a k && polyPow k c) = decide (a = c) := by
  by_cases hca : c ≤ a
  · have hrewrite : xorRange m (fun k => polyPow a k && polyPow k c) =
        (polyPow a c && xorRange (a - c + 1) (fun t => polyPow (a - c) t)) := by
      rw [xorRange_and_left]
      have hpad : xorRange m (fun k => polyPow a k && polyPow k c) =
          xorRange (a + 1) (fun k => polyPow a k && polyPow k c) := by
        have hgen : ∀ n : Nat, a + 1 ≤ n →
            xorRange n (fun k => polyPow a k && polyPow k c) =
            xorRange (a + 1) (fun k => polyPow a k && polyPow k c) := by
          intro n hn; induction n with
          | zero => omega
          | succ n ihn =>
            by_cases heq : n + 1 = a + 1
            · rw [heq]
            · rw [xorRange, ihn (by omega), @polyPow_gt a n (by omega)]; simp
        exact hgen m (by omega)
      rw [hpad]
      have hshift : ∀ n : Nat, n ≤ a - c + 1 →
          xorRange (c + n) (fun k => polyPow a k && polyPow k c) =
          xorRange n (fun t => polyPow a c && polyPow (a - c) t) := by
        intro n hn; induction n with
        | zero =>
          simp only [Nat.add_zero, xorRange]
          rw [xorRange_congr c _ (fun _ => false) (fun k hk => by
            rw [@polyPow_gt k c hk]; simp), xorRange_false]
        | succ n ihn =>
          have hcn : c + (n + 1) = (c + n) + 1 := by omega
          rw [hcn, xorRange, ihn (by omega), xorRange]
          congr 1
          have hle : c ≤ c + n := by omega
          have hsub := polyPow_subset_mul (a := a) (b := c + n) (t := c) hle
          have hsub2 : c + n - c = n := by omega
          rw [hsub2] at hsub
          exact hsub.symm
      have hca_eq : c + (a - c + 1) = a + 1 := by omega
      rw [← hca_eq]
      exact hshift (a - c + 1) (Nat.le_refl _)
    rw [hrewrite, xorRange_polyPow_eq_zero]
    by_cases heq : a = c
    · subst heq; simp [polyPow_self]
    · have hne : a - c ≠ 0 := by omega
      simp [heq, hne]
  · have hne : a ≠ c := by omega
    rw [decide_eq_false hne]
    rw [xorRange_congr m _ (fun _ => false) (fun k _ => by
      by_cases hka : k ≤ a
      · rw [@polyPow_gt k c (by omega)]; simp
      · rw [@polyPow_gt a k (by omega)]; simp), xorRange_false]

/-- For m = 2^r, C((i + 1) % m, c) = if c = 0 then true else C(i, c) ^^ C(i, c - 1) for i, c < m. -/
theorem polyPow_mod_shift {r i c : Nat} (hi : i < 2 ^ r) (hc : c < 2 ^ r) :
    polyPow ((i + 1) % 2 ^ r) c =
      if c = 0 then true else xor (polyPow i c) (polyPow i (c - 1)) := by
  by_cases hc0 : c = 0
  · subst hc0; simp [polyPow_zero_right]
  · simp only [hc0, ↓reduceIte]
    by_cases hlt : i + 1 < 2 ^ r
    · rw [Nat.mod_eq_of_lt hlt]
      simp only [polyPow, hc0, ↓reduceIte, Bool.xor_comm]
    · have hi_eq : i = 2 ^ r - 1 := by omega
      have hmod0 : (i + 1) % 2 ^ r = 0 := by
        have : i + 1 = 2 ^ r := by omega
        rw [this, Nat.mod_self]
      rw [hmod0, hi_eq, polyPow_pow_two_sub_one r c hc,
          polyPow_pow_two_sub_one r (c - 1) (by omega), polyPow_gt (by omega)]
      rfl

/-- Circular Vandermonde identity mod 2 for m = 2^r:
    xor_{i=0}^{m-1} C(a, i) * C(c, (m - i) % m) = decide (a + c < m) for a, c < m! -/
theorem polyPow_circ_vander {r a c : Nat} (hr : 1 ≤ r) (ha : a < 2 ^ r) (hc : c < 2 ^ r) :
    xorRange (2 ^ r) (fun i => polyPow a i && polyPow c ((2 ^ r - i) % 2 ^ r)) =
      decide (a + c < 2 ^ r) := by
  have _ := hr
  let m := 2 ^ r
  have hm_pos : 0 < m := Nat.pow_pos (by omega)
  have hm1 : m = (m - 1) + 1 := by omega
  have hstep : ∀ g : Nat → Bool,
      xorRange m g = xor (g 0) (xorRange (m - 1) (fun i => g (i + 1))) := by
    intro g
    have haux : ∀ n : Nat, xorRange (n + 1) g = xor (g 0) (xorRange n (fun i => g (i + 1))) := by
      intro n; induction n with
      | zero => simp [xorRange]
      | succ n ih => rw [xorRange, ih, xorRange, Bool.xor_assoc]
    conv => lhs; rw [hm1]
    exact haux (m - 1)
  rw [hstep]
  have h0 : (m - 0) % m = 0 := by simp [Nat.mod_self]
  rw [h0, polyPow_zero_right, polyPow_zero_right]
  have htail : xorRange (m - 1) (fun i => polyPow a (i + 1) && polyPow c ((m - (i + 1)) % m)) =
      xorRange (m + 1) (fun i => polyPow a i && polyPow c (m - i)) := by
    rw [xorRange, @polyPow_gt a m ha, Bool.false_and, Bool.xor_false]
    rw [hstep (fun i => polyPow a i && polyPow c (m - i))]
    rw [Nat.sub_zero, @polyPow_gt c m hc, Bool.and_false, Bool.false_xor]
    apply xorRange_congr; intro i hi
    rw [Nat.mod_eq_of_lt (by omega)]
  rw [htail, polyPow_vandermonde a c m, lucas_mod2]
  by_cases hsum : a + c < 2 ^ r
  · have hne : (2 ^ r &&& (a + c)) ≠ 2 ^ r := by
      intro heq
      have hle : ∀ x y : Nat, (x &&& y) = x → x ≤ y := by
        intro x; induction x using Nat.strongRecOn with
        | ind x ih =>
          intro y hxy; cases x with
          | zero => omega
          | succ x' =>
            have ⟨hd, hmd⟩ := (submask_iff_div_mod (x' + 1) y).mp hxy
            have := ih ((x' + 1) / 2) (by omega) (y / 2) hd
            by_cases h1 : (x' + 1) % 2 = 1
            · have := hmd h1; omega
            · omega
      have := hle (2 ^ r) (a + c) heq; omega
    simp [m, hsum, hne]
  · have heq : (2 ^ r &&& (a + c)) = 2 ^ r := by
      apply Nat.eq_of_testBit_eq; intro k
      rw [Nat.testBit_and]
      have hmk : (2 ^ r).testBit k = decide (r = k) := Nat.testBit_two_pow
      by_cases hkr : r = k
      · subst hkr
        rw [hmk]; simp only [decide_true, Bool.true_and]
        have hdiv : (a + c) / 2 ^ r = 1 := by
          have h0 : (a + c - 2 ^ r) / 2 ^ r = 0 := Nat.div_eq_of_lt (by omega)
          have h1 : a + c = (a + c - 2 ^ r) + 2 ^ r := by omega
          rw [h1, Nat.add_div_right _ (Nat.pow_pos (by omega)), h0]
        rw [Nat.testBit, Nat.shiftRight_eq_div_pow, hdiv]; rfl
      · rw [hmk]; simp [hkr]
    simp [m, hsum, heq]

/-- Inner shifted-Pascal sum over Z_m (m = 2^r):
    xor_{k=0}^{m-1} C((j + k) % m, c) * C(a, k) = if a <= c then C(j, c - a) else false. -/
theorem polyPow_shift_inner {r a c j : Nat} (ha : a < 2 ^ r) (hc : c < 2 ^ r) (hj : j < 2 ^ r) :
    xorRange (2 ^ r) (fun k => polyPow ((j + k) % 2 ^ r) c && polyPow a k) =
      if a ≤ c then polyPow j (c - a) else false := by
  induction j generalizing c with
  | zero =>
    have hcongr : xorRange (2 ^ r) (fun k => polyPow ((0 + k) % 2 ^ r) c && polyPow a k) =
        xorRange (2 ^ r) (fun k => polyPow a k && polyPow k c) := by
      apply xorRange_congr; intro k hk
      rw [Nat.zero_add, Nat.mod_eq_of_lt hk, Bool.and_comm]
    rw [hcongr, polyPow_pascal_inv ha hc]
    by_cases hle : a ≤ c
    · rw [if_pos hle]
      by_cases heq : a = c
      · subst heq; simp [polyPow_zero_right]
      · rw [decide_eq_false heq, polyPow_gt (by omega)]
    · rw [if_neg hle, decide_eq_false (by omega)]
  | succ j ih =>
    by_cases hc0 : c = 0
    · subst hc0
      have hcongr : xorRange (2 ^ r) (fun k => polyPow ((j + 1 + k) % 2 ^ r) 0 && polyPow a k) =
          xorRange (2 ^ r) (fun k => polyPow a k) := by
        apply xorRange_congr; intro k _
        rw [polyPow_zero_right, Bool.true_and]
      have hpad : xorRange (2 ^ r) (fun k => polyPow a k) = xorRange (a + 1) (fun k => polyPow a k) := by
        have hgen : ∀ n : Nat, a + 1 ≤ n → xorRange n (fun k => polyPow a k) = xorRange (a + 1) (fun k => polyPow a k) := by
          intro n hn; induction n with
          | zero => omega
          | succ n ihn =>
            by_cases heq : n + 1 = a + 1
            · rw [heq]
            · rw [xorRange, ihn (by omega), polyPow_gt (by omega), Bool.xor_false]
        exact hgen (2 ^ r) (by omega)
      rw [hcongr, hpad, xorRange_polyPow_eq_zero]
      cases a with
      | zero => simp [polyPow_zero_right]
      | succ a => simp
    · have hstep : xorRange (2 ^ r) (fun k => polyPow ((j + 1 + k) % 2 ^ r) c && polyPow a k) =
          xor (xorRange (2 ^ r) (fun k => polyPow ((j + k) % 2 ^ r) c && polyPow a k))
              (xorRange (2 ^ r) (fun k => polyPow ((j + k) % 2 ^ r) (c - 1) && polyPow a k)) := by
        rw [← xorRange_xor]
        apply xorRange_congr; intro k _
        have hmod : (j + 1 + k) % 2 ^ r = (((j + k) % 2 ^ r) + 1) % 2 ^ r := by
          rw [Nat.add_mod ((j + k) % 2 ^ r) 1, Nat.mod_mod, ← Nat.add_mod]; congr 1; omega
        rw [hmod, polyPow_mod_shift (Nat.mod_lt _ (Nat.pow_pos (by omega))) hc]
        simp only [hc0, ↓reduceIte]
        cases polyPow ((j + k) % 2 ^ r) c <;> cases polyPow ((j + k) % 2 ^ r) (c - 1) <;> cases polyPow a k <;> rfl
      rw [hstep, ih hc (by omega), ih (by omega) (by omega)]
      by_cases hle : a ≤ c
      · rw [if_pos hle, if_pos hle]
        by_cases heq : a = c
        · subst heq
          have hnot : ¬ (a ≤ a - 1) := by omega
          rw [if_neg hnot, Nat.sub_self, Bool.xor_false, polyPow_zero_right, polyPow_zero_right]
        · have hle1 : a ≤ c - 1 := by omega
          rw [if_pos hle1]
          have hne0 : c - a ≠ 0 := by omega
          have hsub1 : c - a - 1 = c - 1 - a := by omega
          simp only [polyPow, hne0, ↓reduceIte, hsub1, Bool.xor_comm]
      · have hnot1 : ¬ (a ≤ c - 1) := by omega
        rw [if_neg hle, if_neg hle, if_neg hnot1]; rfl

/-- Core S_3 shear kernel on u-basis for m = 2^r:
    s23Kernel r b p d = xor_{j=0}^{m-1} C(j, p) * C(j, d) * C(b, (m - j) % m). -/
def s23Kernel (r b p d : Nat) : Bool :=
  xorRange (2 ^ r) (fun j => polyPow j p && polyPow j d && polyPow b ((2 ^ r - j) % 2 ^ r))

/-- Exact polynomial relation (1 + u_1)(1 + u_2) * s23Kernel(b + 1) = (u_1 + u_2 + u_1 u_2) * s23Kernel(b)
    for all b + 1 < 2^r and p, d < 2^r! -/
theorem s23Kernel_relation {r b p d : Nat} (hb : b + 1 < 2 ^ r) (hp : p < 2 ^ r) (hd : d < 2 ^ r) :
    let prev (k : Nat) (x y : Nat) : Bool :=
      match x, y with
      | 0, 0 => false
      | x' + 1, 0 => s23Kernel r k x' 0
      | 0, y' + 1 => s23Kernel r k 0 y'
      | x' + 1, y' + 1 => xor (xor (s23Kernel r k x' (y' + 1)) (s23Kernel r k (x' + 1) y')) (s23Kernel r k x' y')
    xor (s23Kernel r (b + 1) p d) (prev (b + 1) p d) = prev b p d := by
  intro prev
  let m := 2 ^ r
  have hm_pos : 0 < m := Nat.pow_pos (by omega)
  -- Express (s23Kernel k p d ^^ prev k p d) as shifted-j sum!
  have hshift_eval : ∀ k : Nat,
      xor (s23Kernel r k p d) (prev k p d) =
      xorRange m (fun j => polyPow ((j + 1) % m) p && polyPow ((j + 1) % m) d && polyPow k ((m - j) % m)) := by
    intro k
    cases p with
    | zero =>
      cases d with
      | zero =>
        dsimp only [prev, s23Kernel]
        rw [Bool.xor_false]
        apply xorRange_congr; intro j _
        simp [polyPow_zero_right]; rfl
      | succ d' =>
        dsimp only [prev, s23Kernel]
        rw [← xorRange_xor]
        apply xorRange_congr; intro j hj
        rw [polyPow_mod_shift hj hd]
        simp only [Nat.add_one_ne_zero, ↓reduceIte, Nat.add_sub_cancel, polyPow_zero_right, Bool.true_and]
        cases polyPow j (d' + 1) <;> cases polyPow j d' <;> cases polyPow k ((m - j) % m) <;> rfl
    | succ p' =>
      cases d with
      | zero =>
        dsimp only [prev, s23Kernel]
        rw [← xorRange_xor]
        apply xorRange_congr; intro j hj
        rw [polyPow_mod_shift hj hp]
        simp only [Nat.add_one_ne_zero, ↓reduceIte, Nat.add_sub_cancel, polyPow_zero_right, Bool.and_true]
        cases polyPow j (p' + 1) <;> cases polyPow j p' <;> cases polyPow k ((m - j) % m) <;> rfl
      | succ d' =>
        dsimp only [prev, s23Kernel]
        rw [← xorRange_xor, ← xorRange_xor, ← xorRange_xor]
        apply xorRange_congr; intro j hj
        rw [polyPow_mod_shift hj hp, polyPow_mod_shift hj hd]
        simp only [Nat.add_one_ne_zero, ↓reduceIte, Nat.add_sub_cancel]
        cases polyPow j (p' + 1) <;> cases polyPow j p' <;>
          cases polyPow j (d' + 1) <;> cases polyPow j d' <;>
          cases polyPow k ((m - j) % m) <;> rfl
  -- Now use C(b + 1, (m - j) % m) = C(b, (m - j) % m) ^^ C(b, (m - ((j + 1) % m)) % m)!
  have hbinom_shift : ∀ j : Nat, j < m →
      polyPow (b + 1) ((m - j) % m) =
        xor (polyPow b ((m - j) % m)) (polyPow b ((m - ((j + 1) % m)) % m)) := by
    intro j hj
    by_cases hj0 : j = 0
    · subst hj0
      have h0 : (m - 0) % m = 0 := by simp [Nat.mod_self]
      have h1 : (m - (1 % m)) % m = m - 1 := by
        by_cases hm1 : m = 1
        · omega
        · have h1m : 1 % m = 1 := Nat.mod_eq_of_lt (by omega)
          rw [h1m, Nat.mod_eq_of_lt (by omega)]
      rw [h0, h1, polyPow_zero_right, polyPow_zero_right, @polyPow_gt b (m - 1) (by omega), Bool.xor_false]
    · rw [Nat.mod_eq_of_lt (by omega)]
      have hne0 : m - j ≠ 0 := by omega
      have hprev : (m - ((j + 1) % m)) % m = m - j - 1 := by
        by_cases hlast : j + 1 = m
        · rw [hlast, Nat.mod_self, Nat.sub_zero, Nat.mod_self]; omega
        · have hj1 : (j + 1) % m = j + 1 := Nat.mod_eq_of_lt (by omega)
          rw [hj1, Nat.mod_eq_of_lt (by omega)]; omega
      rw [hprev]; simp only [polyPow, hne0, ↓reduceIte, Bool.xor_comm]
  rw [hshift_eval (b + 1)]
  have hexp : xorRange m (fun j => polyPow ((j + 1) % m) p && polyPow ((j + 1) % m) d && polyPow (b + 1) ((m - j) % m)) =
      xor (xorRange m (fun j => polyPow ((j + 1) % m) p && polyPow ((j + 1) % m) d && polyPow b ((m - j) % m)))
          (xorRange m (fun j => polyPow ((j + 1) % m) p && polyPow ((j + 1) % m) d && polyPow b ((m - ((j + 1) % m)) % m))) := by
    rw [← xorRange_xor]
    apply xorRange_congr; intro j hj
    rw [hbinom_shift j hj]
    cases polyPow ((j + 1) % m) p && polyPow ((j + 1) % m) d <;>
      cases polyPow b ((m - j) % m) <;> cases polyPow b ((m - ((j + 1) % m)) % m) <;> rfl
  rw [hexp, xorRange_shift_one hm_pos (fun j => polyPow j p && polyPow j d && polyPow b ((m - j) % m))]
  rw [← hshift_eval b]
  change xor (xor (s23Kernel r b p d) (prev b p d)) (s23Kernel r b p d) = prev b p d
  cases s23Kernel r b p d <;> cases prev b p d <;> rfl

/-- Exact filtration & graded evaluation of s23Kernel:
    For all b, p, d < 2^r:
      (1) if p + d < b, then s23Kernel r b p d = false;
      (2) if p + d = b, then s23Kernel r b p d = polyPow b p! -/
theorem s23Kernel_filt_and_gr {r : Nat} :
    ∀ b : Nat, b < 2 ^ r → ∀ p d : Nat, p < 2 ^ r → d < 2 ^ r →
      (p + d < b → s23Kernel r b p d = false) ∧
      (p + d = b → s23Kernel r b p d = polyPow b p) := by
  intro b
  induction b with
  | zero =>
    intro _ p d hp hd
    refine ⟨fun h => by omega, fun h => ?_⟩
    have hp0 : p = 0 := by omega
    have hd0 : d = 0 := by omega
    subst hp0; subst hd0
    unfold s23Kernel
    have hm_pos : 0 < 2 ^ r := Nat.pow_pos (by omega)
    have hcongr : xorRange (2 ^ r) (fun j => polyPow j 0 && polyPow j 0 && polyPow 0 ((2 ^ r - j) % 2 ^ r)) =
        xorRange (2 ^ r) (fun j => if j = 0 then true else false) := by
      apply xorRange_congr; intro j hj
      rw [polyPow_zero_right, Bool.and_true, Bool.true_and]
      by_cases hj0 : j = 0
      · subst hj0; simp [Nat.mod_self, polyPow_zero_right]
      · rw [if_neg hj0, Nat.mod_eq_of_lt (by omega), polyPow_gt (by omega)]
    rw [hcongr, xorRange_single (2 ^ r) 0 hm_pos]; rfl
  | succ b ih =>
    intro hb
    -- First prove vanishing for all p + d < b + 1 by strong induction on s = p + d!
    have hvan : ∀ s : Nat, s < b + 1 → ∀ p d : Nat, p + d = s → p < 2 ^ r → d < 2 ^ r →
        s23Kernel r (b + 1) p d = false := by
      intro s
      induction s using Nat.strongRecOn with
      | ind s ihs =>
        intro hs p d hpd hp hd
        have hrel := s23Kernel_relation hb hp hd
        cases p with
        | zero =>
          cases d with
          | zero =>
            dsimp only at hrel; rw [Bool.xor_false] at hrel; exact hrel
          | succ d' =>
            dsimp only at hrel
            have h1 : s23Kernel r (b + 1) 0 d' = false := ihs d' (by omega) (by omega) 0 d' (by omega) (by omega) (by omega)
            have h2 : s23Kernel r b 0 d' = false := (ih (by omega) 0 d' (by omega) (by omega)).1 (by omega)
            rw [h1, h2, Bool.xor_false] at hrel; exact hrel
        | succ p' =>
          cases d with
          | zero =>
            dsimp only at hrel
            have h1 : s23Kernel r (b + 1) p' 0 = false := ihs p' (by omega) (by omega) p' 0 (by omega) (by omega) (by omega)
            have h2 : s23Kernel r b p' 0 = false := (ih (by omega) p' 0 (by omega) (by omega)).1 (by omega)
            rw [h1, h2, Bool.xor_false] at hrel; exact hrel
          | succ d' =>
            dsimp only at hrel
            have h1 := ihs (p' + (d' + 1)) (by omega) (by omega) p' (d' + 1) rfl (by omega) hd
            have h2 := ihs ((p' + 1) + d') (by omega) (by omega) (p' + 1) d' rfl hp (by omega)
            have h3 := ihs (p' + d') (by omega) (by omega) p' d' rfl (by omega) (by omega)
            have hb1 := (ih (by omega) p' (d' + 1) (by omega) hd).1 (by omega)
            have hb2 := (ih (by omega) (p' + 1) d' hp (by omega)).1 (by omega)
            have hb3 := (ih (by omega) p' d' (by omega) (by omega)).1 (by omega)
            rw [h1, h2, h3, hb1, hb2, hb3] at hrel
            simpa using hrel
    intro p d hp hd
    refine ⟨fun hlt => hvan (p + d) hlt p d rfl hp hd, fun heq => ?_⟩
    have hrel := s23Kernel_relation hb hp hd
    cases p with
    | zero =>
      cases d with
      | zero => omega
      | succ d' =>
        dsimp only at hrel
        have h1 := hvan d' (by omega) 0 d' (by omega) (by omega) (by omega)
        have h2 := (ih (by omega) 0 d' (by omega) (by omega)).2 (by omega)
        rw [h1, h2, Bool.xor_false] at hrel
        rw [hrel, polyPow_zero_right, polyPow_zero_right]
    | succ p' =>
      cases d with
      | zero =>
        dsimp only at hrel
        have h1 := hvan p' (by omega) p' 0 (by omega) (by omega) (by omega)
        have h2 := (ih (by omega) p' 0 (by omega) (by omega)).2 (by omega)
        rw [h1, h2, Bool.xor_false] at hrel
        have hp'eq : p' = b := by omega
        subst hp'eq
        rw [hrel, polyPow_self, polyPow_self]
      | succ d' =>
        dsimp only at hrel
        have h1 := hvan (p' + (d' + 1)) (by omega) p' (d' + 1) rfl (by omega) hd
        have h2 := hvan ((p' + 1) + d') (by omega) (p' + 1) d' rfl hp (by omega)
        have h3 := hvan (p' + d') (by omega) p' d' rfl (by omega) (by omega)
        have hb1 := (ih (by omega) p' (d' + 1) (by omega) hd).2 (by omega)
        have hb2 := (ih (by omega) (p' + 1) d' hp (by omega)).2 (by omega)
        have hb3 := (ih (by omega) p' d' (by omega) (by omega)).1 (by omega)
        rw [h1, h2, h3, hb1, hb2, hb3] at hrel
        simp only [Bool.xor_false] at hrel
        rw [hrel]
        simp only [polyPow, Nat.add_one_ne_zero, ↓reduceIte, Nat.add_sub_cancel]

/-! ### Part 2: Group Algebra B_m = F_2[Z_m^2], 2D Pascal Involution P2, and Frobenius Pairing -/

/-- Elements of B_m represented as Vec (m * m). -/
abbrev BVec (m : Nat) := Vec (m * m)

def bIdx {m : Nat} (a b : Nat) (ha : a < m) (hb : b < m) : Fin (m * m) :=
  ⟨a * m + b, by
    have h1 : (a + 1) * m ≤ m * m := Nat.mul_le_mul_right m (by omega)
    rw [Nat.add_mul, Nat.one_mul] at h1; omega⟩

def bGet {m : Nat} (f : BVec m) (a b : Nat) : Bool :=
  if h : a < m ∧ b < m then f (bIdx a b h.1 h.2) else false

def bMk {m : Nat} (F : Nat → Nat → Bool) : BVec m :=
  fun k => F (k.val / m) (k.val % m)

theorem bGet_bMk {m : Nat} (hm : 0 < m) (F : Nat → Nat → Bool) (a b : Nat) (ha : a < m) (hb : b < m) :
    bGet (bMk (m := m) F) a b = F a b := by
  simp only [bGet, dif_pos (And.intro ha hb), bMk, bIdx]
  have hdiv : (a * m + b) / m = a := by
    rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left b a hm, Nat.div_eq_of_lt hb, Nat.zero_add]
  have hmod : (a * m + b) % m = b := by
    rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hb]
  rw [hdiv, hmod]

theorem bVec_ext {m : Nat} (hm : 0 < m) {f g : BVec m}
    (h : ∀ a b, a < m → b < m → bGet f a b = bGet g a b) : f = g := by
  funext k
  have hk_div : k.val / m < m := Nat.div_lt_of_lt_mul k.isLt
  have hk_mod : k.val % m < m := Nat.mod_lt k.val hm
  have hget := h (k.val / m) (k.val % m) hk_div hk_mod
  simp only [bGet, dif_pos (And.intro hk_div hk_mod)] at hget
  have hidx : bIdx (k.val / m) (k.val % m) hk_div hk_mod = k := by
    apply Fin.ext; dsimp [bIdx]
    have := Nat.div_add_mod k.val m
    rw [Nat.mul_comm] at this; exact this
  rw [hidx] at hget; exact hget

theorem bGet_vxor {m : Nat} (f g : BVec m) (a b : Nat) :
    bGet (f ⊕ᵥ g) a b = xor (bGet f a b) (bGet g a b) := by
  unfold bGet
  by_cases h : a < m ∧ b < m
  · rw [dif_pos h, dif_pos h, dif_pos h]; rfl
  · rw [dif_neg h, dif_neg h, dif_neg h]; rfl

theorem bGet_vzero {m : Nat} (a b : Nat) : bGet (vzero : BVec m) a b = false := by
  unfold bGet; split <;> rfl

/-- 2D Pascal transform P2 : BVec m -> BVec m converting u-basis <-> X-basis. -/
def P2 (m : Nat) (f : BVec m) : BVec m :=
  bMk (fun i j => xorRange m (fun a => xorRange m (fun b => polyPow a i && polyPow b j && bGet f a b)))

theorem P2_vxor (m : Nat) (hm : 0 < m) (f g : BVec m) : P2 m (f ⊕ᵥ g) = P2 m f ⊕ᵥ P2 m g := by
  apply bVec_ext hm; intro i j hi hj
  rw [bGet_vxor, P2, P2, P2, bGet_bMk hm _ i j hi hj, bGet_bMk hm _ i j hi hj, bGet_bMk hm _ i j hi hj]
  rw [← xorRange_xor]; apply xorRange_congr; intro a _
  rw [← xorRange_xor]; apply xorRange_congr; intro b _
  rw [bGet_vxor]
  cases polyPow a i && polyPow b j <;> cases bGet f a b <;> cases bGet g a b <;> rfl

theorem P2_invol (m : Nat) (hm : 0 < m) (f : BVec m) : P2 m (P2 m f) = f := by
  apply bVec_ext hm; intro c d hc hd
  rw [P2, bGet_bMk hm _ c d hc hd]
  have h1 : xorRange m (fun i => xorRange m (fun j => polyPow i c && polyPow j d && bGet (P2 m f) i j)) =
      xorRange m (fun a => xorRange m (fun b =>
        (xorRange m (fun i => polyPow a i && polyPow i c) &&
         xorRange m (fun j => polyPow b j && polyPow j d)) && bGet f a b)) := by
    have hinner : ∀ i : Nat, i < m →
        xorRange m (fun j => polyPow i c && polyPow j d && bGet (P2 m f) i j) =
        xorRange m (fun a => xorRange m (fun b =>
          (polyPow a i && polyPow i c) &&
          xorRange m (fun j => polyPow b j && polyPow j d) && bGet f a b)) := by
      intro i hi
      have hsub : xorRange m (fun j => polyPow i c && polyPow j d && bGet (P2 m f) i j) =
          xorRange m (fun j => xorRange m (fun a => xorRange m (fun b =>
            (polyPow a i && polyPow i c) && (polyPow b j && polyPow j d) && bGet f a b))) := by
        apply xorRange_congr; intro j hj
        rw [P2, bGet_bMk hm _ i j hi hj, xorRange_and_left]
        apply xorRange_congr; intro a _
        rw [xorRange_and_left]
        apply xorRange_congr; intro b _
        cases polyPow i c <;> cases polyPow j d <;> cases polyPow a i <;>
          cases polyPow b j <;> cases bGet f a b <;> rfl
      rw [hsub, xorRange_swap]
      apply xorRange_congr; intro a _
      rw [xorRange_swap]
      apply xorRange_congr; intro b _
      rw [xorRange_and_left, xorRange_and_right]
    rw [xorRange_congr m _ _ hinner, xorRange_swap]
    apply xorRange_congr; intro a _
    rw [xorRange_swap]
    apply xorRange_congr; intro b _
    rw [xorRange_and_right, xorRange_and_right]
  rw [h1]
  have hcol : xorRange m (fun a => xorRange m (fun b =>
      (xorRange m (fun i => polyPow a i && polyPow i c) &&
       xorRange m (fun j => polyPow b j && polyPow j d)) && bGet f a b)) =
      xorRange m (fun a => if a = c then bGet f c d else false) := by
    apply xorRange_congr; intro a ha
    rw [polyPow_pascal_inv ha hc]
    by_cases hac : a = c
    · subst hac; simp only [decide_true, Bool.true_and, ↓reduceIte]
      have hbcol : xorRange m (fun b => xorRange m (fun j => polyPow b j && polyPow j d) && bGet f a b) =
          xorRange m (fun b => if b = d then bGet f a d else false) := by
        apply xorRange_congr; intro b hb
        rw [polyPow_pascal_inv hb hd]
        by_cases hbd : b = d
        · subst hbd; simp
        · simp [hbd]
      rw [hbcol, xorRange_single m d hd]
    · simp only [hac, decide_false, Bool.false_and, ↓reduceIte, xorRange_false]
  rw [hcol, xorRange_single m c hc]

/-- Group-basis Frobenius pairing tau_0(g1 * g2). -/
def gpair (m : Nat) (g1 g2 : BVec m) : Bool :=
  xorRange m (fun i => xorRange m (fun j => bGet g1 i j && bGet g2 ((m - i) % m) ((m - j) % m)))

theorem gpair_vxor_left (m : Nat) (g1 g2 h : BVec m) :
    gpair m (g1 ⊕ᵥ g2) h = xor (gpair m g1 h) (gpair m g2 h) := by
  unfold gpair; rw [← xorRange_xor]; apply xorRange_congr; intro i _
  rw [← xorRange_xor]; apply xorRange_congr; intro j _
  rw [bGet_vxor]
  cases bGet g1 i j <;> cases bGet g2 i j <;> cases bGet h ((m - i) % m) ((m - j) % m) <;> rfl

theorem gpair_vxor_right (m : Nat) (g h1 h2 : BVec m) :
    gpair m g (h1 ⊕ᵥ h2) = xor (gpair m g h1) (gpair m g h2) := by
  unfold gpair; rw [← xorRange_xor]; apply xorRange_congr; intro i _
  rw [← xorRange_xor]; apply xorRange_congr; intro j _
  rw [bGet_vxor]
  cases bGet g i j <;> cases bGet h1 ((m - i) % m) ((m - j) % m) <;>
    cases bGet h2 ((m - i) % m) ((m - j) % m) <;> rfl

/-- Radical-basis Frobenius pairing upair f1 f2 = gpair (P2 f1) (P2 f2). -/
def upair (m : Nat) (f1 f2 : BVec m) : Bool :=
  gpair m (P2 m f1) (P2 m f2)

theorem upair_vxor_left (m : Nat) (hm : 0 < m) (f1 f2 h : BVec m) :
    upair m (f1 ⊕ᵥ f2) h = xor (upair m f1 h) (upair m f2 h) := by
  unfold upair; rw [P2_vxor m hm, gpair_vxor_left]

theorem upair_vxor_right (m : Nat) (hm : 0 < m) (f h1 h2 : BVec m) :
    upair m f (h1 ⊕ᵥ h2) = xor (upair m f h1) (upair m f h2) := by
  unfold upair; rw [P2_vxor m hm, gpair_vxor_right]

/-- EXACT CLOSED FORMULA FOR upair IN THE u-BASIS (m = 2^r, r >= 1):
    upair f1 f2 = xor_{a,b,c,d} (a + c < m && b + d < m) * f1(a,b) * f2(c,d)! -/
theorem upair_eq_ubasis {r : Nat} (hr : 1 ≤ r) (f1 f2 : BVec (2 ^ r)) :
    upair (2 ^ r) f1 f2 =
      xorRange (2 ^ r) (fun a => xorRange (2 ^ r) (fun b =>
        xorRange (2 ^ r) (fun c => xorRange (2 ^ r) (fun d =>
          decide (a + c < 2 ^ r) && decide (b + d < 2 ^ r) && bGet f1 a b && bGet f2 c d)))) := by
  let m := 2 ^ r
  have hm_pos : 0 < m := Nat.pow_pos (by omega)
  unfold upair gpair
  have h1 : xorRange m (fun i => xorRange m (fun j => bGet (P2 m f1) i j && bGet (P2 m f2) ((m - i) % m) ((m - j) % m))) =
      xorRange m (fun i => xorRange m (fun j =>
        xorRange m (fun a => xorRange m (fun b =>
          xorRange m (fun c => xorRange m (fun d =>
            (polyPow a i && polyPow c ((m - i) % m)) &&
            (polyPow b j && polyPow d ((m - j) % m)) &&
            bGet f1 a b && bGet f2 c d)))))) := by
    apply xorRange_congr; intro i hi
    apply xorRange_congr; intro j hj
    have hi' : (m - i) % m < m := Nat.mod_lt _ hm_pos
    have hj' : (m - j) % m < m := Nat.mod_lt _ hm_pos
    rw [P2, P2, bGet_bMk hm_pos _ i j hi hj, bGet_bMk hm_pos _ _ _ hi' hj']
    rw [xorRange_and_right]; apply xorRange_congr; intro a _
    rw [xorRange_and_right]; apply xorRange_congr; intro b _
    rw [xorRange_and_left]; apply xorRange_congr; intro c _
    rw [xorRange_and_left]; apply xorRange_congr; intro d _
    cases polyPow a i <;> cases polyPow b j <;> cases polyPow c ((m - i) % m) <;>
      cases polyPow d ((m - j) % m) <;> cases bGet f1 a b <;> cases bGet f2 c d <;> rfl
  rw [h1]
  -- Pull j inside a,b,c,d and collapse via polyPow_circ_vander!
  have hpull_j : ∀ i : Nat,
      xorRange m (fun j => xorRange m (fun a => xorRange m (fun b =>
        xorRange m (fun c => xorRange m (fun d =>
          (polyPow a i && polyPow c ((m - i) % m)) &&
          (polyPow b j && polyPow d ((m - j) % m)) &&
          bGet f1 a b && bGet f2 c d))))) =
      xorRange m (fun a => xorRange m (fun b =>
        xorRange m (fun c => xorRange m (fun d =>
          (polyPow a i && polyPow c ((m - i) % m)) &&
          decide (b + d < m) && bGet f1 a b && bGet f2 c d)))) := by
    intro i
    rw [xorRange_swap]; apply xorRange_congr; intro a _
    rw [xorRange_swap]; apply xorRange_congr; intro b hb
    rw [xorRange_swap]; apply xorRange_congr; intro c _
    rw [xorRange_swap]; apply xorRange_congr; intro d hd
    rw [← polyPow_circ_vander hr hb hd]
    rw [xorRange_and_left, xorRange_and_right, xorRange_and_right]
  rw [xorRange_congr m _ _ (fun i _ => hpull_j i)]
  rw [xorRange_swap]; apply xorRange_congr; intro a ha
  rw [xorRange_swap]; apply xorRange_congr; intro b _
  rw [xorRange_swap]; apply xorRange_congr; intro c hc
  rw [xorRange_swap]; apply xorRange_congr; intro d _
  rw [← polyPow_circ_vander hr ha hc]
  rw [xorRange_and_right, xorRange_and_right, xorRange_and_right]

/-! ### Part 3: S_3-Action, Self-Adjointness, Filtration Stability, and Palindromic Adjointness -/

/-- S_3 generator 1 on group basis: (i, j) |-> (j, i). -/
def gActSwap (m : Nat) (g : BVec m) : BVec m :=
  bMk (fun i j => bGet g j i)

/-- S_3 generator 2 on group basis: (i, j) |-> ((i + m - j) % m, (m - j) % m). -/
def gActS23 (m : Nat) (g : BVec m) : BVec m :=
  bMk (fun i j => bGet g ((i + m - j) % m) ((m - j) % m))

theorem gActSwap_vxor (m : Nat) (hm : 0 < m) (g1 g2 : BVec m) :
    gActSwap m (g1 ⊕ᵥ g2) = gActSwap m g1 ⊕ᵥ gActSwap m g2 := by
  apply bVec_ext hm; intro i j hi hj
  rw [bGet_vxor, gActSwap, gActSwap, gActSwap,
      bGet_bMk hm _ i j hi hj, bGet_bMk hm _ i j hi hj, bGet_bMk hm _ i j hi hj, bGet_vxor]

theorem gActS23_vxor (m : Nat) (hm : 0 < m) (g1 g2 : BVec m) :
    gActS23 m (g1 ⊕ᵥ g2) = gActS23 m g1 ⊕ᵥ gActS23 m g2 := by
  apply bVec_ext hm; intro i j hi hj
  rw [bGet_vxor, gActS23, gActS23, gActS23,
      bGet_bMk hm _ i j hi hj, bGet_bMk hm _ i j hi hj, bGet_bMk hm _ i j hi hj, bGet_vxor]

theorem gActSwap_invol (m : Nat) (hm : 0 < m) (g : BVec m) :
    gActSwap m (gActSwap m g) = g := by
  apply bVec_ext hm; intro i j hi hj
  rw [gActSwap, bGet_bMk hm _ i j hi hj, gActSwap, bGet_bMk hm _ j i hj hi]

theorem gActS23_invol (m : Nat) (hm : 0 < m) (g : BVec m) :
    gActS23 m (gActS23 m g) = g := by
  apply bVec_ext hm; intro i j hi hj
  have h1 : (i + m - j) % m < m := Nat.mod_lt _ hm
  have h2 : (m - j) % m < m := Nat.mod_lt _ hm
  rw [gActS23, bGet_bMk hm _ i j hi hj, gActS23, bGet_bMk hm _ _ _ h1 h2]
  have heq2 : (m - (m - j) % m) % m = j := by
    by_cases hj0 : j = 0
    · subst hj0; simp [Nat.mod_self]
    · have hmj : (m - j) % m = m - j := Nat.mod_eq_of_lt (by omega)
      rw [hmj]; have : m - (m - j) = j := by omega
      rw [this, Nat.mod_eq_of_lt hj]
  have heq1 : ((i + m - j) % m + m - (m - j) % m) % m = i := by
    by_cases hj0 : j = 0
    · subst hj0; simp [Nat.mod_self, Nat.mod_eq_of_lt hi]
    · have hmj : (m - j) % m = m - j := Nat.mod_eq_of_lt (by omega)
      rw [hmj]
      by_cases hij : j ≤ i
      · have hmod : (i + m - j) % m = i - j := by
          have : i + m - j = (i - j) + m := by omega
          rw [this, Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
        rw [hmod]
        have : i - j + m - (m - j) = i := by omega
        rw [this, Nat.mod_eq_of_lt hi]
      · have hmod : (i + m - j) % m = i + m - j := Nat.mod_eq_of_lt (by omega)
        rw [hmod]
        have : i + m - j + m - (m - j) = i + m := by omega
        rw [this, Nat.add_mod_right, Nat.mod_eq_of_lt hi]
  rw [heq1, heq2]

theorem gAct_braid (m : Nat) (hm : 0 < m) (g : BVec m) :
    gActS23 m (gActSwap m (gActS23 m g)) = gActSwap m (gActS23 m (gActSwap m g)) := by
  apply bVec_ext hm; intro i j hi hj
  have hlt1 : (i + m - j) % m < m := Nat.mod_lt _ hm
  have hlt2 : (m - j) % m < m := Nat.mod_lt _ hm
  have hlt3 : (j + m - i) % m < m := Nat.mod_lt _ hm
  have hlt4 : (m - i) % m < m := Nat.mod_lt _ hm
  rw [gActS23, bGet_bMk hm _ i j hi hj, gActSwap, bGet_bMk hm _ _ _ hlt1 hlt2,
      gActS23, bGet_bMk hm _ _ _ hlt2 hlt1]
  rw [gActSwap, bGet_bMk hm _ i j hi hj, gActS23, bGet_bMk hm _ j i hj hi,
      gActSwap, bGet_bMk hm _ _ _ hlt3 hlt4]
  have hA : ((m - j) % m + m - (i + m - j) % m) % m = (m - i) % m := by
    by_cases hj0 : j = 0
    · subst hj0; simp [Nat.mod_self, Nat.mod_eq_of_lt hi]
    · have hmj : (m - j) % m = m - j := Nat.mod_eq_of_lt (by omega)
      rw [hmj]
      by_cases hij : j ≤ i
      · have hmod : (i + m - j) % m = i - j := by
          have : i + m - j = (i - j) + m := by omega
          rw [this, Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
        rw [hmod]
        have : m - j + m - (i - j) = (m - i) + m := by omega
        rw [this, Nat.add_mod_right]
      · have hmod : (i + m - j) % m = i + m - j := Nat.mod_eq_of_lt (by omega)
        rw [hmod]
        have : m - j + m - (i + m - j) = m - i := by omega
        rw [this]
  have hB : (m - (i + m - j) % m) % m = (j + m - i) % m := by
    by_cases heq : i = j
    · subst heq
      have h1 : (i + m - i) % m = 0 := by
        have : i + m - i = m := by omega
        rw [this, Nat.mod_self]
      rw [h1, Nat.sub_zero, Nat.mod_self]
    · by_cases hij : j ≤ i
      · have hmod : (i + m - j) % m = i - j := by
          have : i + m - j = (i - j) + m := by omega
          rw [this, Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
        rw [hmod]
        have : m - (i - j) = j + m - i := by omega
        rw [this]
      · have hmod : (i + m - j) % m = i + m - j := Nat.mod_eq_of_lt (by omega)
        rw [hmod]
        have h1 : m - (i + m - j) = j - i := by omega
        have h2 : j + m - i = (j - i) + m := by omega
        rw [h1, h2, Nat.add_mod_right]
  rw [hA, hB]

/-- S_3 transfer operator on group basis: sum over all 6 elements of S_3. -/
def gAlt (m : Nat) (g : BVec m) : BVec m :=
  g ⊕ᵥ gActSwap m g ⊕ᵥ gActS23 m g ⊕ᵥ gActSwap m (gActS23 m g) ⊕ᵥ
  gActS23 m (gActSwap m g) ⊕ᵥ gActSwap m (gActS23 m (gActSwap m g))

theorem gAlt_vxor (m : Nat) (hm : 0 < m) (g1 g2 : BVec m) :
    gAlt m (g1 ⊕ᵥ g2) = gAlt m g1 ⊕ᵥ gAlt m g2 := by
  unfold gAlt
  simp only [gActSwap_vxor m hm, gActS23_vxor m hm]
  funext k; simp only [vxor]
  cases g1 k <;> cases g2 k <;>
    cases gActSwap m g1 k <;> cases gActSwap m g2 k <;>
    cases gActS23 m g1 k <;> cases gActS23 m g2 k <;>
    cases gActSwap m (gActS23 m g1) k <;> cases gActSwap m (gActS23 m g2) k <;>
    cases gActS23 m (gActSwap m g1) k <;> cases gActS23 m (gActSwap m g2) k <;>
    cases gActSwap m (gActS23 m (gActSwap m g1)) k <;> cases gActSwap m (gActS23 m (gActSwap m g2)) k <;> rfl

/-- Self-adjointness of gActSwap and gActS23 under gpair! -/
theorem gpair_swap_adj (m : Nat) (hm : 0 < m) (g1 g2 : BVec m) :
    gpair m (gActSwap m g1) g2 = gpair m g1 (gActSwap m g2) := by
  unfold gpair
  rw [xorRange_swap]
  apply xorRange_congr; intro i hi
  apply xorRange_congr; intro j hj
  rw [gActSwap, gActSwap, bGet_bMk hm _ j i hj hi, bGet_bMk hm _ _ _ (Nat.mod_lt _ hm) (Nat.mod_lt _ hm)]

theorem gpair_s23_adj (m : Nat) (hm : 0 < m) (g1 g2 : BVec m) :
    gpair m (gActS23 m g1) g2 = gpair m g1 (gActS23 m g2) := by
  unfold gpair
  have h1 : xorRange m (fun i => xorRange m (fun j => bGet (gActS23 m g1) i j && bGet g2 ((m - i) % m) ((m - j) % m))) =
      xorRange m (fun j => xorRange m (fun i =>
        bGet g1 i ((m - j) % m) && bGet g2 ((m - ((i + j) % m)) % m) ((m - j) % m))) := by
    rw [xorRange_swap]
    apply xorRange_congr; intro j hj
    rw [← xorRange_shift_add hm j (fun i => bGet (gActS23 m g1) i j && bGet g2 ((m - i) % m) ((m - j) % m))]
    apply xorRange_congr; intro i hi
    have hlt : (i + j) % m < m := Nat.mod_lt _ hm
    rw [gActS23, bGet_bMk hm _ _ j hlt hj]
    have hsub : ((i + j) % m + m - j) % m = i := by
      by_cases hij : i + j < m
      · rw [Nat.mod_eq_of_lt hij]
        have : i + j + m - j = i + m := by omega
        rw [this, Nat.add_mod_right, Nat.mod_eq_of_lt hi]
      · have hmod : (i + j) % m = i + j - m := by
          conv => lhs; rw [show i + j = (i + j - m) + m by omega]
          rw [Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
        rw [hmod]
        have : i + j - m + m - j = i := by omega
        rw [this, Nat.mod_eq_of_lt hi]
    rw [hsub]
  rw [h1, ← xorRange_neg_mod hm]
  rw [xorRange_swap]
  apply xorRange_congr; intro i hi
  apply xorRange_congr; intro j hj
  have hlt1 : (m - i) % m < m := Nat.mod_lt _ hm
  have hlt2 : (m - j) % m < m := Nat.mod_lt _ hm
  rw [gActS23, bGet_bMk hm _ _ _ hlt1 hlt2]
  have hneg2 : (m - (m - j) % m) % m = j := by
    by_cases hj0 : j = 0
    · subst hj0; simp [Nat.mod_self]
    · have hmj : (m - j) % m = m - j := Nat.mod_eq_of_lt (by omega)
      rw [hmj]; have : m - (m - j) = j := by omega
      rw [this, Nat.mod_eq_of_lt hj]
  have hneg1 : (m - (i + (m - j) % m) % m) % m = ((m - i) % m + m - (m - j) % m) % m := by
    by_cases hi0 : i = 0
    · subst hi0; simp [Nat.mod_self, hneg2]
    · by_cases hj0 : j = 0
      · subst hj0; simp [Nat.mod_self, Nat.mod_eq_of_lt hi]
      · have hmi : (m - i) % m = m - i := Nat.mod_eq_of_lt (by omega)
        have hmj : (m - j) % m = m - j := Nat.mod_eq_of_lt (by omega)
        rw [hmi, hmj]
        by_cases hij : i < j
        · have hmod1 : (i + (m - j)) % m = i + m - j := by
            have hlt : i + (m - j) < m := by omega
            have heq : i + (m - j) = i + m - j := by omega
            rw [Nat.mod_eq_of_lt hlt, heq]
          rw [hmod1]
          have h1 : m - (i + m - j) = j - i := by omega
          have h2 : m - i + m - (m - j) = (j - i) + m := by omega
          rw [h1, h2, Nat.add_mod_right]
        · have hmod1 : (i + (m - j)) % m = i - j := by
            have hadd : i + (m - j) = (i - j) + m := by omega
            have hlt : i - j < m := by omega
            rw [hadd, Nat.add_mod_right, Nat.mod_eq_of_lt hlt]
          rw [hmod1]
          have h1 : m - (i - j) = m - i + m - (m - j) := by omega
          rw [h1]
  rw [hneg2, hneg1]

theorem gpair_gAlt_adj (m : Nat) (hm : 0 < m) (g1 g2 : BVec m) :
    gpair m (gAlt m g1) g2 = gpair m g1 (gAlt m g2) := by
  unfold gAlt
  simp only [gpair_vxor_left, gpair_vxor_right]
  rw [gpair_swap_adj m hm, gpair_s23_adj m hm]
  rw [gpair_swap_adj m hm (gActS23 m g1), gpair_s23_adj m hm g1 (gActSwap m g2)]
  rw [gpair_s23_adj m hm (gActSwap m g1), gpair_swap_adj m hm g1 (gActS23 m g2)]
  rw [gpair_swap_adj m hm (gActS23 m (gActSwap m g1)),
      gpair_s23_adj m hm (gActSwap m g1) (gActSwap m g2),
      gpair_swap_adj m hm g1 (gActS23 m (gActSwap m g2))]
  cases gpair m g1 g2 <;> cases gpair m g1 (gActSwap m g2) <;>
    cases gpair m g1 (gActS23 m g2) <;> cases gpair m g1 (gActS23 m (gActSwap m g2)) <;>
    cases gpair m g1 (gActSwap m (gActS23 m g2)) <;>
    cases gpair m g1 (gActSwap m (gActS23 m (gActSwap m g2))) <;> rfl

/-- S_3 operators on radical u-basis via conjugation by P2. -/
def uActSwap (m : Nat) (f : BVec m) : BVec m := P2 m (gActSwap m (P2 m f))
def uActS23  (m : Nat) (f : BVec m) : BVec m := P2 m (gActS23  m (P2 m f))
def uAlt     (m : Nat) (f : BVec m) : BVec m := P2 m (gAlt     m (P2 m f))

theorem uAlt_vxor (m : Nat) (hm : 0 < m) (f1 f2 : BVec m) :
    uAlt m (f1 ⊕ᵥ f2) = uAlt m f1 ⊕ᵥ uAlt m f2 := by
  unfold uAlt; rw [P2_vxor m hm, gAlt_vxor m hm, P2_vxor m hm]

theorem uAlt_expand (m : Nat) (hm : 0 < m) (f : BVec m) :
    uAlt m f = f ⊕ᵥ uActSwap m f ⊕ᵥ uActS23 m f ⊕ᵥ uActSwap m (uActS23 m f) ⊕ᵥ
      uActS23 m (uActSwap m f) ⊕ᵥ uActSwap m (uActS23 m (uActSwap m f)) := by
  unfold uAlt uActSwap uActS23 gAlt
  simp only [P2_vxor m hm, P2_invol m hm]

theorem upair_uAlt_adj (m : Nat) (hm : 0 < m) (f1 f2 : BVec m) :
    upair m (uAlt m f1) f2 = upair m f1 (uAlt m f2) := by
  unfold upair uAlt
  rw [P2_invol m hm, P2_invol m hm, gpair_gAlt_adj m hm]

/-- Explicit u-basis formula for uActSwap: just swaps coordinates (a, b) |-> (b, a)! -/
theorem bGet_uActSwap (m : Nat) (hm : 0 < m) (f : BVec m) {c d : Nat} (hc : c < m) (hd : d < m) :
    bGet (uActSwap m f) c d = bGet f d c := by
  have heq : gActSwap m (P2 m f) = P2 m (gActSwap m f) := by
    apply bVec_ext hm; intro i j hi hj
    rw [gActSwap, bGet_bMk hm _ i j hi hj, P2, P2, bGet_bMk hm _ j i hj hi, bGet_bMk hm _ i j hi hj]
    rw [xorRange_swap]; apply xorRange_congr; intro a ha
    apply xorRange_congr; intro b hb
    rw [gActSwap, bGet_bMk hm _ a b ha hb]
    cases polyPow a i <;> cases polyPow b j <;> cases bGet f b a <;> rfl
  unfold uActSwap; rw [heq, P2_invol m hm, gActSwap, bGet_bMk hm _ c d hc hd]

/-- Explicit u-basis formula for uActS23 (m = 2^r):
    bGet (uActS23 m f) c d = xor_{a<=c, b} s23Kernel r b (c - a) d * bGet f a b! -/
theorem bGet_uActS23 {r : Nat} (f : BVec (2 ^ r)) {c d : Nat} (hc : c < 2 ^ r) (hd : d < 2 ^ r) :
    bGet (uActS23 (2 ^ r) f) c d =
      xorRange (2 ^ r) (fun a => xorRange (2 ^ r) (fun b =>
        (if a ≤ c then s23Kernel r b (c - a) d else false) && bGet f a b)) := by
  let m := 2 ^ r
  have hm_pos : 0 < m := Nat.pow_pos (by omega)
  unfold uActS23
  rw [P2, bGet_bMk hm_pos _ c d hc hd]
  have h1 : xorRange m (fun i => xorRange m (fun j => polyPow i c && polyPow j d && bGet (gActS23 m (P2 m f)) i j)) =
      xorRange m (fun j => xorRange m (fun a => xorRange m (fun b =>
        (xorRange m (fun k => polyPow ((j + k) % m) c && polyPow a k)) &&
        polyPow j d && polyPow b ((m - j) % m) && bGet f a b))) := by
    rw [xorRange_swap]
    apply xorRange_congr; intro j hj
    rw [← xorRange_shift_add hm_pos j (fun i => polyPow i c && polyPow j d && bGet (gActS23 m (P2 m f)) i j)]
    have hstep : xorRange m (fun k => polyPow ((k + j) % m) c && polyPow j d && bGet (gActS23 m (P2 m f)) ((k + j) % m) j) =
        xorRange m (fun k => xorRange m (fun a => xorRange m (fun b =>
          polyPow ((j + k) % m) c && polyPow a k && polyPow j d && polyPow b ((m - j) % m) && bGet f a b))) := by
      apply xorRange_congr; intro k hk
      have hkj : (k + j) % m < m := Nat.mod_lt _ hm_pos
      have hsub : ((k + j) % m + m - j) % m = k := by
        by_cases hlt : k + j < m
        · rw [Nat.mod_eq_of_lt hlt]
          have : k + j + m - j = k + m := by omega
          rw [this, Nat.add_mod_right, Nat.mod_eq_of_lt hk]
        · have hmod : (k + j) % m = k + j - m := by
            conv => lhs; rw [show k + j = (k + j - m) + m by omega]
            rw [Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
          rw [hmod]
          have : k + j - m + m - j = k := by omega
          rw [this, Nat.mod_eq_of_lt hk]
      rw [gActS23, bGet_bMk hm_pos _ _ j hkj hj, hsub,
          P2, bGet_bMk hm_pos _ k ((m - j) % m) hk (Nat.mod_lt _ hm_pos)]
      rw [xorRange_and_left]; apply xorRange_congr; intro a _
      rw [xorRange_and_left]; apply xorRange_congr; intro b _
      rw [Nat.add_comm k j]
      cases polyPow ((j + k) % m) c <;> cases polyPow j d <;> cases polyPow a k <;>
        cases polyPow b ((m - j) % m) <;> cases bGet f a b <;> rfl
    rw [hstep, xorRange_swap]; apply xorRange_congr; intro a _
    rw [xorRange_swap]; apply xorRange_congr; intro b _
    rw [xorRange_and_right, xorRange_and_right, xorRange_and_right]
  rw [h1, xorRange_swap]; apply xorRange_congr; intro a ha
  rw [xorRange_swap]; apply xorRange_congr; intro b _
  by_cases hac : a ≤ c
  · rw [if_pos hac]
    unfold s23Kernel
    rw [xorRange_and_right]
    apply xorRange_congr; intro j hj
    rw [polyPow_shift_inner ha hc hj, if_pos hac]
  · rw [if_neg hac, Bool.false_and]
    rw [xorRange_congr m _ (fun _ => false) (fun j hj => by
      rw [polyPow_shift_inner ha hc hj, if_neg hac]; simp), xorRange_false]

/-- Ideal filtration I_s = {f in B_m : f(a, b) = false whenever a + b < s}. -/
def inIdeal (m s : Nat) (f : BVec m) : Prop :=
  ∀ a b, a < m → b < m → a + b < s → bGet f a b = false

theorem inIdeal_subspace (m s : Nat) : IsSubspace (inIdeal m s) :=
  ⟨fun a b _ _ _ => bGet_vzero a b,
   fun hf hg a b ha hb hlt => by rw [bGet_vxor, hf a b ha hb hlt, hg a b ha hb hlt]; rfl⟩

theorem inIdeal_mono {m s1 s2 : Nat} (hle : s1 ≤ s2) {f : BVec m} (hf : inIdeal m s2 f) :
    inIdeal m s1 f :=
  fun a b ha hb hlt => hf a b ha hb (by omega)

theorem uActSwap_preserves_ideal (m s : Nat) (hm : 0 < m) {f : BVec m} (hf : inIdeal m s f) :
    inIdeal m s (uActSwap m f) := by
  intro c d hc hd hlt
  rw [bGet_uActSwap m hm f hc hd]
  exact hf d c hd hc (by omega)

theorem uActS23_preserves_ideal {r : Nat} (s : Nat) {f : BVec (2 ^ r)} (hf : inIdeal (2 ^ r) s f) :
    inIdeal (2 ^ r) s (uActS23 (2 ^ r) f) := by
  intro c d hc hd hlt
  rw [bGet_uActS23 f hc hd]
  rw [xorRange_congr (2 ^ r) _ (fun _ => false) (fun a ha => by
    rw [xorRange_congr (2 ^ r) _ (fun _ => false) (fun b hb => by
      by_cases hab : a + b < s
      · rw [hf a b ha hb hab, Bool.and_false]
      · by_cases hac : a ≤ c
        · rw [if_pos hac]
          have hker := (s23Kernel_filt_and_gr b hb (c - a) d (by omega) hd).1 (by omega)
          rw [hker, Bool.false_and]
        · rw [if_neg hac, Bool.false_and]), xorRange_false]), xorRange_false]

theorem uAlt_preserves_ideal {r : Nat} (s : Nat) {f : BVec (2 ^ r)} (hf : inIdeal (2 ^ r) s f) :
    inIdeal (2 ^ r) s (uAlt (2 ^ r) f) := by
  have hm_pos : 0 < 2 ^ r := Nat.pow_pos (by omega)
  rw [uAlt_expand (2 ^ r) hm_pos f]
  have h1 := uActSwap_preserves_ideal (2 ^ r) s hm_pos hf
  have h2 := uActS23_preserves_ideal s hf
  have h3 := uActSwap_preserves_ideal (2 ^ r) s hm_pos h2
  have h4 := uActS23_preserves_ideal s h1
  have h5 := uActSwap_preserves_ideal (2 ^ r) s hm_pos h4
  have hs := inIdeal_subspace (2 ^ r) s
  exact hs.xor_mem (hs.xor_mem (hs.xor_mem (hs.xor_mem (hs.xor_mem hf h1) h2) h3) h4) h5

/-- Low-degree projection and embedding for 0 <= s < m: Q_{m, s} = HomPoly s. -/
def projLo (m s : Nat) (f : BVec m) : HomPoly s :=
  fun k => bGet f k.val (s - k.val)

def embLo (m s : Nat) (p : HomPoly s) : BVec m :=
  bMk (fun a b => if h : a + b = s ∧ a ≤ s then p ⟨a, by omega⟩ else false)

theorem projLo_vxor (m s : Nat) (f g : BVec m) : projLo m s (f ⊕ᵥ g) = projLo m s f ⊕ᵥ projLo m s g := by
  funext k; exact bGet_vxor f g k.val (s - k.val)

theorem embLo_inIdeal (m s : Nat) (hm : 0 < m) (p : HomPoly s) : inIdeal m s (embLo m s p) := by
  intro a b ha hb hlt
  rw [embLo, bGet_bMk hm _ a b ha hb]
  have hnot : ¬ (a + b = s ∧ a ≤ s) := by omega
  rw [dif_neg hnot]

theorem projLo_embLo {m s : Nat} (hm : 0 < m) (hs : s < m) (p : HomPoly s) :
    projLo m s (embLo m s p) = p := by
  funext k
  simp only [projLo, embLo]
  rw [bGet_bMk hm _ k.val (s - k.val) (by omega) (by omega)]
  have hok : k.val + (s - k.val) = s ∧ k.val ≤ s := by omega
  rw [dif_pos hok]

theorem projLo_eq_zero_of_inIdeal_succ {m s : Nat} (hs : s < m) {f : BVec m} (hf : inIdeal m (s + 1) f) :
    projLo m s f = vzero := by
  funext k; exact hf k.val (s - k.val) (by omega) (by omega) (by omega)

/-- Exact low-degree graded action: on I_s (s < m), projLo ∘ uActSwap = hswap ∘ projLo
    and projLo ∘ uActS23 = hshear ∘ projLo! -/
theorem projLo_uActSwap {m s : Nat} (hm : 0 < m) (hs : s < m) (f : BVec m) :
    projLo m s (uActSwap m f) = hswap (projLo m s f) := by
  funext k
  simp only [projLo, hswap]
  rw [bGet_uActSwap m hm f (by omega) (by omega)]
  have hsub : s - (s - k.val) = k.val := by omega
  rw [hsub]

theorem projLo_uActS23 {r s : Nat} (hs : s < 2 ^ r) {f : BVec (2 ^ r)} (hf : inIdeal (2 ^ r) s f) :
    projLo (2 ^ r) s (uActS23 (2 ^ r) f) = hshear (projLo (2 ^ r) s f) := by
  funext k
  simp only [projLo, hshear]
  rw [bGet_uActS23 f (by omega) (by omega)]
  have h1 : xorRange (2 ^ r) (fun a => xorRange (2 ^ r) (fun b =>
      (if a ≤ k.val then s23Kernel r b (k.val - a) (s - k.val) else false) && bGet f a b)) =
      xorRange (2 ^ r) (fun a => if h : a ≤ k.val ∧ a ≤ s then polyPow (s - a) (k.val - a) && bGet f a (s - a) else false) := by
    apply xorRange_congr; intro a ha
    by_cases hak : a ≤ k.val ∧ a ≤ s
    · rw [dif_pos hak]
      have hcol : xorRange (2 ^ r) (fun b => (if a ≤ k.val then s23Kernel r b (k.val - a) (s - k.val) else false) && bGet f a b) =
          xorRange (2 ^ r) (fun b => if b = s - a then polyPow (s - a) (k.val - a) && bGet f a (s - a) else false) := by
        apply xorRange_congr; intro b hb
        by_cases hbe : b = s - a
        · subst hbe
          rw [if_pos rfl, if_pos hak.1]
          have hgr := (s23Kernel_filt_and_gr (s - a) hb (k.val - a) (s - k.val) (by omega) (by omega)).2 (by omega)
          rw [hgr]
        · rw [if_neg hbe]
          by_cases hlt : a + b < s
          · rw [hf a b ha hb hlt, Bool.and_false]
          · rw [if_pos hak.1]
            have hvan := (s23Kernel_filt_and_gr b hb (k.val - a) (s - k.val) (by omega) (by omega)).1 (by omega)
            rw [hvan, Bool.false_and]
      rw [hcol, xorRange_single (2 ^ r) (s - a) (by omega)]
    · rw [dif_neg hak]
      have hna : ¬ (a ≤ k.val) := by omega
      rw [xorRange_congr (2 ^ r) _ (fun _ => false) (fun b _ => by rw [if_neg hna]; rfl), xorRange_false]
  rw [h1]
  -- Truncate xorRange (2^r) to xorRange (s + 1) (all a > s vanish!)
  have htrunc : ∀ n : Nat, s + 1 ≤ n →
      xorRange n (fun a => if h : a ≤ k.val ∧ a ≤ s then polyPow (s - a) (k.val - a) && bGet f a (s - a) else false) =
      xorRange (s + 1) (fun a => if h : a ≤ k.val ∧ a ≤ s then polyPow (s - a) (k.val - a) && bGet f a (s - a) else false) := by
    intro n hn; induction n with
    | zero => omega
    | succ n ihn =>
      by_cases heq : n + 1 = s + 1
      · rw [heq]
      · rw [xorRange, ihn (by omega)]
        have hnot : ¬ (n ≤ k.val ∧ n ≤ s) := by omega
        rw [dif_neg hnot, Bool.xor_false]
  exact htrunc (2 ^ r) (by omega)

theorem projLo_uAlt_embLo {r s : Nat} (hs : s < 2 ^ r) (p : HomPoly s) :
    projLo (2 ^ r) s (uAlt (2 ^ r) (embLo (2 ^ r) s p)) = hTr p := by
  have hm_pos : 0 < 2 ^ r := Nat.pow_pos (by omega)
  have hf := embLo_inIdeal (2 ^ r) s hm_pos p
  have h1 := uActSwap_preserves_ideal (2 ^ r) s hm_pos hf
  have h2 := uActS23_preserves_ideal s hf
  have h4 := uActS23_preserves_ideal s h1
  rw [uAlt_expand (2 ^ r) hm_pos]
  simp only [projLo_vxor, projLo_uActSwap hm_pos hs,
             projLo_uActS23 hs hf, projLo_uActS23 hs h1, projLo_embLo hm_pos hs]
  rfl

/-- High-degree projection and embedding for 0 <= s <= m - 2 (degree t = 2m - 2 - s):
    index k in Fin (s + 1) corresponds to u_1^{m - 1 - k} u_2^{m - 1 - (s - k)}. -/
def projHi (m s : Nat) (f : BVec m) : Vec (s + 1) :=
  fun k => bGet f (m - 1 - k.val) (m - 1 - (s - k.val))

def embHi (m s : Nat) (q : Vec (s + 1)) : BVec m :=
  bMk (fun a b =>
    if h : a < m ∧ b < m ∧ a + b = 2 * m - 2 - s ∧ m - 1 - a ≤ s then
      q ⟨m - 1 - a, by omega⟩
    else false)

theorem projHi_vxor (m s : Nat) (f g : BVec m) : projHi m s (f ⊕ᵥ g) = projHi m s f ⊕ᵥ projHi m s g := by
  funext k; exact bGet_vxor f g (m - 1 - k.val) (m - 1 - (s - k.val))

theorem embHi_inIdeal (m s : Nat) (hm : 0 < m) (q : Vec (s + 1)) :
    inIdeal m (2 * m - 2 - s) (embHi m s q) := by
  intro a b ha hb hlt
  rw [embHi, bGet_bMk hm _ a b ha hb]
  have hnot : ¬ (a < m ∧ b < m ∧ a + b = 2 * m - 2 - s ∧ m - 1 - a ≤ s) := by omega
  rw [dif_neg hnot]

/-- Key Frobenius orthogonality: upair f g = 0 if f in I_{s1}, g in I_{s2}, and s1 + s2 >= 2m - 1! -/
theorem upair_orth_ideal {r s1 s2 : Nat} (hr : 1 ≤ r) (hsum : 2 * 2 ^ r - 1 ≤ s1 + s2)
    {f g : BVec (2 ^ r)} (hf : inIdeal (2 ^ r) s1 f) (hg : inIdeal (2 ^ r) s2 g) :
    upair (2 ^ r) f g = false := by
  rw [upair_eq_ubasis hr]
  rw [xorRange_congr (2 ^ r) _ (fun _ => false) (fun a ha => by
    rw [xorRange_congr (2 ^ r) _ (fun _ => false) (fun b hb => by
      rw [xorRange_congr (2 ^ r) _ (fun _ => false) (fun c hc => by
        rw [xorRange_congr (2 ^ r) _ (fun _ => false) (fun d hd => by
          by_cases hab : a + b < s1
          · rw [hf a b ha hb hab]; simp
          · by_cases hcd : c + d < s2
            · rw [hg c d hc hd hcd]; simp
            · by_cases hac : a + c < 2 ^ r
              · have hbd : ¬ (b + d < 2 ^ r) := by omega
                simp [hbd]
              · simp [hac]), xorRange_false]), xorRange_false]), xorRange_false]), xorRange_false]

/-- Exact Frobenius pairing on complementary degrees (s, 2m - 2 - s) equals vdot! -/
theorem upair_embLo_embHi {r s : Nat} (hr : 1 ≤ r) (hs : s + 1 < 2 ^ r)
    (p q : Vec (s + 1)) :
    upair (2 ^ r) (embLo (2 ^ r) s p) (embHi (2 ^ r) s q) = vdot p q := by
  let m := 2 ^ r
  have hm_pos : 0 < m := Nat.pow_pos (by omega)
  rw [upair_eq_ubasis hr]
  have hcollapse : xorRange m (fun a => xorRange m (fun b =>
      xorRange m (fun c => xorRange m (fun d =>
        decide (a + c < m) && decide (b + d < m) && bGet (embLo m s p) a b && bGet (embHi m s q) c d)))) =
      xorRange m (fun a => if h : a ≤ s then p ⟨a, by omega⟩ && q ⟨a, by omega⟩ else false) := by
    apply xorRange_congr; intro a ha
    by_cases has : a ≤ s
    · rw [dif_pos has]
      have hb_col : xorRange m (fun b => xorRange m (fun c => xorRange m (fun d =>
          decide (a + c < m) && decide (b + d < m) && bGet (embLo m s p) a b && bGet (embHi m s q) c d))) =
          xorRange m (fun b => if b = s - a then p ⟨a, by omega⟩ && q ⟨a, by omega⟩ else false) := by
        apply xorRange_congr; intro b hb
        by_cases hbe : b = s - a
        · subst hbe
          rw [if_pos rfl]
          have hlo : bGet (embLo m s p) a (s - a) = p ⟨a, by omega⟩ := by
            rw [embLo, bGet_bMk hm_pos _ a (s - a) ha (by omega)]
            have hok : a + (s - a) = s ∧ a ≤ s := by omega
            rw [dif_pos hok]
          have hc_col : xorRange m (fun c => xorRange m (fun d =>
              decide (a + c < m) && decide (s - a + d < m) && bGet (embLo m s p) a (s - a) && bGet (embHi m s q) c d)) =
              xorRange m (fun c => if c = m - 1 - a then p ⟨a, by omega⟩ && q ⟨a, by omega⟩ else false) := by
            apply xorRange_congr; intro c hc
            by_cases hce : c = m - 1 - a
            · subst hce
              rw [if_pos rfl]
              have hd_col : xorRange m (fun d =>
                  decide (a + (m - 1 - a) < m) && decide (s - a + d < m) &&
                  bGet (embLo m s p) a (s - a) && bGet (embHi m s q) (m - 1 - a) d) =
                  xorRange m (fun d => if d = m - 1 - (s - a) then p ⟨a, by omega⟩ && q ⟨a, by omega⟩ else false) := by
                apply xorRange_congr; intro d hd
                by_cases hde : d = m - 1 - (s - a)
                · subst hde
                  rw [if_pos rfl, hlo, embHi, bGet_bMk hm_pos _ _ _ (by omega) (by omega)]
                  have h1 : a + (m - 1 - a) < m := by omega
                  have h2 : s - a + (m - 1 - (s - a)) < m := by omega
                  have hok : m - 1 - a < m ∧ m - 1 - (s - a) < m ∧
                      (m - 1 - a) + (m - 1 - (s - a)) = 2 * m - 2 - s ∧ m - 1 - (m - 1 - a) ≤ s := by omega
                  rw [dif_pos hok, decide_eq_true h1, decide_eq_true h2]
                  have hfin : (⟨m - 1 - (m - 1 - a), by omega⟩ : Fin (s + 1)) = ⟨a, by omega⟩ := by
                    apply Fin.ext; dsimp only; omega
                  rw [hfin]; simp
                · rw [if_neg hde, embHi, bGet_bMk hm_pos _ _ _ (by omega) hd]
                  have hnot : ¬ (m - 1 - a < m ∧ d < m ∧ (m - 1 - a) + d = 2 * m - 2 - s ∧ m - 1 - (m - 1 - a) ≤ s) := by omega
                  rw [dif_neg hnot, Bool.and_false]
              rw [hd_col, xorRange_single m (m - 1 - (s - a)) (by omega)]
            · rw [if_neg hce]
              rw [xorRange_congr m _ (fun _ => false) (fun d hd => by
                rw [embHi, bGet_bMk hm_pos _ c d hc hd]
                by_cases hok : c < m ∧ d < m ∧ c + d = 2 * m - 2 - s ∧ m - 1 - c ≤ s
                · by_cases hac : a + c < m
                  · have hbd : ¬ (s - a + d < m) := by omega
                    simp [hbd]
                  · simp [hac]
                · rw [dif_neg hok, Bool.and_false]), xorRange_false]
          rw [hc_col, xorRange_single m (m - 1 - a) (by omega)]
        · rw [if_neg hbe]
          have hlo0 : bGet (embLo m s p) a b = false := by
            rw [embLo, bGet_bMk hm_pos _ a b ha hb]
            have hnot : ¬ (a + b = s ∧ a ≤ s) := by omega
            rw [dif_neg hnot]
          rw [xorRange_congr m _ (fun _ => false) (fun c _ => by
            rw [xorRange_congr m _ (fun _ => false) (fun d _ => by rw [hlo0]; simp), xorRange_false]), xorRange_false]
      rw [hb_col, xorRange_single m (s - a) (by omega)]
    · rw [dif_neg has]
      rw [xorRange_congr m _ (fun _ => false) (fun b hb => by
        have hlo0 : bGet (embLo m s p) a b = false := by
          rw [embLo, bGet_bMk hm_pos _ a b ha hb]
          have hnot : ¬ (a + b = s ∧ a ≤ s) := by omega
          rw [dif_neg hnot]
        rw [xorRange_congr m _ (fun _ => false) (fun c _ => by
          rw [xorRange_congr m _ (fun _ => false) (fun d _ => by rw [hlo0]; simp), xorRange_false]), xorRange_false]), xorRange_false]
  rw [hcollapse]
  -- Truncate xorRange m to xorRange (s + 1) and match vdot p q!
  have htrunc : ∀ n : Nat, s + 1 ≤ n →
      xorRange n (fun a => if h : a ≤ s then p ⟨a, by omega⟩ && q ⟨a, by omega⟩ else false) =
      xorRange (s + 1) (fun a => if h : a ≤ s then p ⟨a, by omega⟩ && q ⟨a, by omega⟩ else false) := by
    intro n hn; induction n with
    | zero => omega
    | succ n ihn =>
      by_cases heq : n + 1 = s + 1
      · rw [heq]
      · rw [xorRange, ihn (by omega)]
        have hnot : ¬ (n ≤ s) := by omega
        rw [dif_neg hnot, Bool.xor_false]
  rw [htrunc m (by omega)]
  -- Match vdot p q = vparity (vmul p q) = xorPrefix (vmul p q) (s + 1)
  have hvdot_eq : ∀ {n : Nat} (x y : Vec n), vdot x y = vparity (vmul x y) := by
    intro n; induction n with
    | zero => intro _ _; rfl
    | succ n ih =>
      intro x y; unfold vdot vparity; simp only [vdot, vmul, vone, Bool.true_and]
      congr 1; exact ih (fun i => x i.succ) (fun i => y i.succ)
  rw [hvdot_eq, vparity_eq_xorPrefix]
  have hmatch : ∀ n : Nat, n ≤ s + 1 →
      xorRange n (fun a => if h : a ≤ s then p ⟨a, by omega⟩ && q ⟨a, by omega⟩ else false) =
      xorPrefix (vmul p q) n := by
    intro n hn; induction n with
    | zero => rfl
    | succ n ihn =>
      rw [xorRange, xorPrefix, ihn (by omega)]
      have h1 : n ≤ s := by omega
      have h2 : n < s + 1 := by omega
      rw [dif_pos h1, dif_pos h2]; rfl
  exact hmatch (s + 1) (Nat.le_refl _)

/-- Graded high-degree transfer operator grTrHi m s : Vec (s + 1) -> Vec (s + 1)
    for 0 <= s <= m - 2 (degree 2m - 2 - s). -/
def grTrHi (m s : Nat) (q : Vec (s + 1)) : Vec (s + 1) :=
  projHi m s (uAlt m (embHi m s q))

theorem grTrHi_linear {r s : Nat} (q1 q2 : Vec (s + 1)) :
    grTrHi (2 ^ r) s (q1 ⊕ᵥ q2) = grTrHi (2 ^ r) s q1 ⊕ᵥ grTrHi (2 ^ r) s q2 := by
  have hm_pos : 0 < 2 ^ r := Nat.pow_pos (by omega)
  have hemb : embHi (2 ^ r) s (q1 ⊕ᵥ q2) = embHi (2 ^ r) s q1 ⊕ᵥ embHi (2 ^ r) s q2 := by
    apply bVec_ext hm_pos; intro a b ha hb
    rw [bGet_vxor, embHi, embHi, embHi, bGet_bMk hm_pos _ a b ha hb,
        bGet_bMk hm_pos _ a b ha hb, bGet_bMk hm_pos _ a b ha hb]
    by_cases h : a < 2 ^ r ∧ b < 2 ^ r ∧ a + b = 2 * 2 ^ r - 2 - s ∧ 2 ^ r - 1 - a ≤ s
    · rw [dif_pos h, dif_pos h, dif_pos h]; rfl
    · rw [dif_neg h, dif_neg h, dif_neg h]; rfl
  unfold grTrHi
  rw [hemb, uAlt_vxor (2 ^ r) hm_pos, projHi_vxor]

/-- EXACT PALINDROMIC ADJOINTNESS UNDER vdot (Proposition 3.7 Step 2, high degrees):
    vdot (hTr p) q = vdot p (grTrHi (2^r) s q) for all 0 <= s <= 2^r - 2! -/
theorem vdot_hTr_grTrHi_adj {r s : Nat} (hr : 1 ≤ r) (hs : s + 1 < 2 ^ r)
    (p q : Vec (s + 1)) :
    vdot (hTr p) q = vdot p (grTrHi (2 ^ r) s q) := by
  let m := 2 ^ r
  have hm_pos : 0 < m := Nat.pow_pos (by omega)
  have hlo_diff : inIdeal m (s + 1) (uAlt m (embLo m s p) ⊕ᵥ embLo m s (hTr p)) := by
    intro a b ha hb hlt
    rw [bGet_vxor]
    by_cases hlt_s : a + b < s
    · rw [uAlt_preserves_ideal s (embLo_inIdeal m s hm_pos p) a b ha hb hlt_s,
          embLo_inIdeal m s hm_pos (hTr p) a b ha hb hlt_s]; rfl
    · have heq : a + b = s := by omega
      have hb_eq : b = s - a := by omega
      subst hb_eq
      have hproj := congrFun (projLo_uAlt_embLo (r := r) (by omega) p) ⟨a, by omega⟩
      simp only [projLo] at hproj
      rw [hproj, embLo, bGet_bMk hm_pos _ a (s - a) ha hb]
      have hok : a + (s - a) = s ∧ a ≤ s := by omega
      rw [dif_pos hok, Bool.xor_self]
  have hhi_diff : inIdeal m (2 * m - 1 - s) (uAlt m (embHi m s q) ⊕ᵥ embHi m s (grTrHi m s q)) := by
    intro a b ha hb hlt
    rw [bGet_vxor]
    by_cases hlt_t : a + b < 2 * m - 2 - s
    · rw [uAlt_preserves_ideal (2 * m - 2 - s) (embHi_inIdeal m s hm_pos q) a b ha hb hlt_t,
          embHi_inIdeal m s hm_pos (grTrHi m s q) a b ha hb hlt_t]; rfl
    · have heq : a + b = 2 * m - 2 - s := by omega
      have hok : a < m ∧ b < m ∧ a + b = 2 * m - 2 - s ∧ m - 1 - a ≤ s := by omega
      have hemb_val : bGet (embHi m s (grTrHi m s q)) a b = grTrHi m s q ⟨m - 1 - a, by omega⟩ := by
        rw [embHi, bGet_bMk hm_pos _ a b ha hb, dif_pos hok]
      rw [hemb_val]
      dsimp only [grTrHi, projHi]
      have ha_eq : m - 1 - (m - 1 - a) = a := by omega
      have hb_eq : m - 1 - (s - (m - 1 - a)) = b := by omega
      rw [ha_eq, hb_eq, Bool.xor_self]
  have h1 : upair m (uAlt m (embLo m s p)) (embHi m s q) = vdot (hTr p) q := by
    have horth := upair_orth_ideal hr (s1 := s + 1) (s2 := 2 * m - 2 - s) (by omega)
      hlo_diff (embHi_inIdeal m s hm_pos q)
    rw [upair_vxor_left m hm_pos, upair_embLo_embHi hr hs] at horth
    cases hA : upair m (uAlt m (embLo m s p)) (embHi m s q) <;> cases hB : vdot (hTr p) q <;> simp_all
  have h2 : upair m (embLo m s p) (uAlt m (embHi m s q)) = vdot p (grTrHi m s q) := by
    have horth := upair_orth_ideal hr (s1 := s) (s2 := 2 * m - 1 - s) (by omega)
      (embLo_inIdeal m s hm_pos p) hhi_diff
    rw [upair_vxor_right m hm_pos, upair_embLo_embHi hr hs] at horth
    cases hA : upair m (embLo m s p) (uAlt m (embHi m s q)) <;> cases hB : vdot p (grTrHi m s q) <;> simp_all
  rw [← h1, ← h2, upair_uAlt_adj m hm_pos]

/-- EXACT HIGH-DEGREE TRANSFER IMAGE CARDINALITY = 2 ^ delta s via adjoint_im_card_eq! -/
theorem grTrHi_im_card {r s : Nat} (hr : 1 ≤ r) (hs : s + 1 < 2 ^ r) :
    cardVec (fun v : Vec (s + 1) => ∃ q : Vec (s + 1), grTrHi (2 ^ r) s q = v) = 2 ^ delta s := by
  have hvdot_l : ∀ x1 x2 y : Vec (s + 1), vdot (x1 ⊕ᵥ x2) y = xor (vdot x1 y) (vdot x2 y) :=
    fun x1 x2 y => vdot_vxor_left x1 x2 y
  have hvdot_r : ∀ x y1 y2 : Vec (s + 1), vdot x (y1 ⊕ᵥ y2) = xor (vdot x y1) (vdot x y2) :=
    fun x y1 y2 => vdot_vxor_right x y1 y2
  have hnd_l : ∀ x : Vec (s + 1), (∀ y, vdot x y = false) → x = vzero := by
    intro x hall; funext i
    have hi := hall (fun j => decide (j = i))
    have hvdot_eq : ∀ {n : Nat} (u v : Vec n), vdot u v = vparity (vmul u v) := by
      intro n; induction n with
      | zero => intro _ _; rfl
      | succ n ih =>
        intro u v; unfold vdot vparity; simp only [vdot, vmul, vone, Bool.true_and]
        congr 1; exact ih (fun j => u j.succ) (fun j => v j.succ)
    rw [hvdot_eq, vparity_eq_xorPrefix] at hi
    have hsingle : xorPrefix (vmul x (fun j => decide (j = i))) (s + 1) = x i := by
      have hgen : ∀ n : Nat, n ≤ s + 1 →
          xorPrefix (vmul x (fun j => decide (j = i))) n = if i.val < n then x i else false := by
        intro n hn; induction n with
        | zero => simp [xorPrefix]
        | succ n ihn =>
          rw [xorPrefix, ihn (by omega), dif_pos (by omega)]
          dsimp only [vmul]
          by_cases heq : n = i.val
          · have hlt_n : ¬ (i.val < n) := by omega
            have hlt_s : i.val < n + 1 := by omega
            have hfin : (⟨n, by omega⟩ : Fin (s + 1)) = i := Fin.ext heq
            rw [if_neg hlt_n, if_pos hlt_s, hfin, decide_eq_true rfl, Bool.and_true, Bool.false_xor]
          · have hne : (⟨n, by omega⟩ : Fin (s + 1)) ≠ i := fun h => heq (congrArg Fin.val h)
            rw [decide_eq_false hne, Bool.and_false, Bool.xor_false]
            by_cases hlt : i.val < n
            · rw [if_pos hlt, if_pos (by omega)]
            · rw [if_neg hlt, if_neg (by omega)]
      rw [hgen (s + 1) (Nat.le_refl _), if_pos i.isLt]
    rw [hsingle] at hi; exact hi
  have hvdot_comm : ∀ {n : Nat} (x y : Vec n), vdot x y = vdot y x := by
    intro n; induction n with
    | zero => intro _ _; rfl
    | succ n ih =>
      intro x y; unfold vdot
      rw [Bool.and_comm, ih]
  have hnd_r : ∀ y : Vec (s + 1), (∀ x, vdot x y = false) → y = vzero :=
    fun y hall => hnd_l y (fun x => by rw [hvdot_comm]; exact hall x)
  have hTr_lin : IsF2Linear (hTr (s := s)) := by
    intro x y; unfold hTr
    simp only [hswap_vxor, hshear_vxor]
    funext k; simp only [vxor]
    cases x k <;> cases y k <;>
      cases hswap x k <;> cases hswap y k <;>
      cases hshear x k <;> cases hshear y k <;>
      cases hswap (hshear x) k <;> cases hswap (hshear y) k <;>
      cases hshear (hswap x) k <;> cases hshear (hswap y) k <;>
      cases hswap (hshear (hswap x)) k <;> cases hswap (hshear (hswap y)) k <;> rfl
  have hadj := adjoint_im_card_eq vdot hvdot_l hvdot_r hnd_l hnd_r
    (hTr (s := s)) (grTrHi (2 ^ r) s) hTr_lin (fun q1 q2 => grTrHi_linear q1 q2)
    (fun p q => vdot_hTr_grTrHi_adj hr hs p q)
  rw [← hadj, gl2_transfer_image_card s]

/-! ### Part 4: Filtered Lower Bounds on cardVec (uAlt (I_s)) -/

def altIdeal (m s : Nat) (y : BVec m) : Prop :=
  ∃ f : BVec m, inIdeal m s f ∧ uAlt m f = y

theorem altIdeal_subspace (m s : Nat) (hm : 0 < m) : IsSubspace (altIdeal m s) :=
  ⟨⟨vzero, (inIdeal_subspace m s).zero_mem, by
      have h0 := uAlt_vxor m hm vzero vzero
      rw [vxor_self, vxor_self] at h0; exact h0⟩,
   fun ⟨f1, hf1, hy1⟩ ⟨f2, hf2, hy2⟩ =>
     ⟨f1 ⊕ᵥ f2, (inIdeal_subspace m s).xor_mem hf1 hf2, by rw [uAlt_vxor m hm, hy1, hy2]⟩⟩

theorem altIdeal_step_lo {r s : Nat} (hs : s < 2 ^ r) :
    cardVec (altIdeal (2 ^ r) (s + 1)) * 2 ^ delta s ≤ cardVec (altIdeal (2 ^ r) s) := by
  let m := 2 ^ r
  have hm_pos : 0 < m := Nat.pow_pos (by omega)
  have hrn := rank_nullity_card (altIdeal_subspace m s hm_pos) (projLo_vxor m s)
  have hker : cardVec (altIdeal m (s + 1)) ≤ cardVec (fun y => altIdeal m s y ∧ projLo m s y = vzero) := by
    apply cardVec_mono; rintro y ⟨f, hf, rfl⟩
    exact ⟨⟨f, inIdeal_mono (by omega) hf, rfl⟩,
           projLo_eq_zero_of_inIdeal_succ hs (uAlt_preserves_ideal (s + 1) hf)⟩
  have him : 2 ^ delta s ≤ cardVec (fun p => ∃ y, altIdeal m s y ∧ projLo m s y = p) := by
    rw [← gl2_transfer_image_card s]
    apply cardVec_mono; rintro p ⟨f, rfl⟩
    exact ⟨uAlt m (embLo m s f), ⟨embLo m s f, embLo_inIdeal m s hm_pos f, rfl⟩, projLo_uAlt_embLo hs f⟩
  rw [hrn]
  exact Nat.mul_le_mul hker him

theorem altIdeal_step_hi {r s : Nat} (hr : 1 ≤ r) (hs : s + 1 < 2 ^ r) :
    cardVec (altIdeal (2 ^ r) (2 * 2 ^ r - 1 - s)) * 2 ^ delta s ≤
    cardVec (altIdeal (2 ^ r) (2 * 2 ^ r - 2 - s)) := by
  let m := 2 ^ r
  have hm_pos : 0 < m := Nat.pow_pos (by omega)
  have hrn := rank_nullity_card (altIdeal_subspace m (2 * m - 2 - s) hm_pos) (projHi_vxor m s)
  have hker : cardVec (altIdeal m (2 * m - 1 - s)) ≤
      cardVec (fun y => altIdeal m (2 * m - 2 - s) y ∧ projHi m s y = vzero) := by
    apply cardVec_mono; rintro y ⟨f, hf, rfl⟩
    refine ⟨⟨f, inIdeal_mono (by omega) hf, rfl⟩, ?_⟩
    funext k
    exact uAlt_preserves_ideal (2 * m - 1 - s) hf (m - 1 - k.val) (m - 1 - (s - k.val)) (by omega) (by omega) (by omega)
  have him : 2 ^ delta s ≤ cardVec (fun v => ∃ y, altIdeal m (2 * m - 2 - s) y ∧ projHi m s y = v) := by
    rw [← grTrHi_im_card hr hs]
    apply cardVec_mono; rintro v ⟨q, rfl⟩
    exact ⟨uAlt m (embHi m s q), ⟨embHi m s q, embHi_inIdeal m s hm_pos q, rfl⟩, rfl⟩
  rw [hrn]
  exact Nat.mul_le_mul hker him

/-- Chained lower bounds from s = 2m - 1 down to m, m - 1, and 0! -/
theorem altIdeal_lower_bounds {r : Nat} (hr : 1 ≤ r) :
    let m := 2 ^ r
    2 ^ sumDelta (m - 1) ≤ cardVec (altIdeal m m) ∧
    cardVec (altIdeal m m) * 2 ^ delta (m - 1) ≤ cardVec (altIdeal m (m - 1)) ∧
    cardVec (altIdeal m (m - 1)) * 2 ^ sumDelta (m - 1) ≤ cardVec (altIdeal m 0) := by
  let m := 2 ^ r
  have hm_ge : 2 ≤ m := by
    calc 2 = 2 ^ 1 := rfl
      _ ≤ 2 ^ r := Nat.pow_le_pow_right (by omega) hr
  have htop : 1 ≤ cardVec (altIdeal m (2 * m - 1)) := by
    have h0 : altIdeal m (2 * m - 1) vzero := (altIdeal_subspace m (2 * m - 1) (by omega)).zero_mem
    have heq : cardVec (altIdeal m (2 * m - 1)) = 1 :=
      cardVec_eq_one_of_unique h0 (fun y ⟨f, hf, hy⟩ => by
        have hf0 : f = vzero := by
          apply bVec_ext (by omega); intro a b ha hb
          rw [hf a b ha hb (by omega), bGet_vzero]
        rw [← hy, hf0]
        have h := uAlt_vxor m (by omega) vzero vzero
        rw [vxor_self] at h
        have h2 := h.symm; rw [vxor_self] at h2; exact h2.symm)
    omega
  have hhi_chain : ∀ t : Nat, t ≤ m - 1 →
      2 ^ sumDelta t ≤ cardVec (altIdeal m (2 * m - 1 - t)) := by
    intro t ht; induction t with
    | zero => simpa [sumDelta] using htop
    | succ t iht =>
      rw [sumDelta, Nat.pow_add]
      have hstep := altIdeal_step_hi (r := r) (s := t) hr (by omega)
      have h1 : 2 * m - 2 - t = 2 * m - 1 - (t + 1) := by omega
      rw [h1] at hstep
      exact Nat.le_trans (Nat.mul_le_mul_right (2 ^ delta t) (iht (by omega))) hstep
  have hIm : 2 ^ sumDelta (m - 1) ≤ cardVec (altIdeal m m) := by
    have h1 := hhi_chain (m - 1) (Nat.le_refl _)
    have h2 : 2 * m - 1 - (m - 1) = m := by omega
    rw [h2] at h1; exact h1
  have hmid : cardVec (altIdeal m m) * 2 ^ delta (m - 1) ≤ cardVec (altIdeal m (m - 1)) := by
    have hstep := altIdeal_step_lo (r := r) (s := m - 1) (by omega)
    have h2 : m - 1 + 1 = m := by omega
    rw [h2] at hstep; exact hstep
  have hlo_chain : ∀ t : Nat, t ≤ m - 1 →
      cardVec (altIdeal m t) * 2 ^ sumDelta t ≤ cardVec (altIdeal m 0) := by
    intro t ht; induction t with
    | zero => simp [sumDelta]
    | succ t iht =>
      rw [sumDelta, Nat.pow_add, Nat.mul_comm (2 ^ sumDelta t), ← Nat.mul_assoc]
      have hstep := altIdeal_step_lo (r := r) (s := t) (by omega)
      exact Nat.le_trans (Nat.mul_le_mul_right (2 ^ sumDelta t) hstep) (iht (by omega))
  exact ⟨hIm, hmid, hlo_chain (m - 1) (Nat.le_refl _)⟩

/-! ### Part 5: Free S_3-Orbits Upper Bound cardVec (im gAlt) <= 2 ^ ((m - 1)(m - 2) / 6) -/

/-- 3 does not divide 2^r, so 3*x % 2^r = 0 implies x % 2^r = 0! -/
theorem mod_pow_two_of_mul_three {r x : Nat} (h : (3 * x) % 2 ^ r = 0) : x % 2 ^ r = 0 := by
  induction r generalizing x with
  | zero => exact Nat.mod_one x
  | succ r ih =>
    have hpow : 2 ^ (r + 1) = 2 * 2 ^ r := by rw [Nat.pow_succ]; omega
    have hx_even : x % 2 = 0 := by
      have hq := Nat.div_add_mod (3 * x) (2 ^ (r + 1))
      rw [h, Nat.add_zero, hpow, Nat.mul_assoc] at hq
      omega
    have hdiv : (3 * (x / 2)) % 2 ^ r = 0 := by
      have hmul : 3 * x = 2 * (3 * (x / 2)) := by omega
      rw [hmul, hpow] at h
      have := Nat.mul_mod_mul_left 2 (3 * (x / 2)) (2 ^ r)
      omega
    have hrec := ih hdiv
    rw [hpow]
    have hx2 : x = 2 * (x / 2) := by omega
    rw [hx2, Nat.mul_mod_mul_left, hrec]

/-- The 6 S_3-actions on pairs (i, j) in Z_m^2 (indexed by t in 0..5). -/
def s3Pair (m t i j : Nat) : Nat × Nat :=
  match t with
  | 0 => (i, j)
  | 1 => (j, i)
  | 2 => ((i + m - j) % m, (m - j) % m)
  | 3 => ((m - j) % m, (i + m - j) % m)
  | 4 => ((m - i) % m, (j + m - i) % m)
  | _ => ((j + m - i) % m, (m - i) % m)

def s3Key (m i j : Nat) : Nat := i * m + j

def isGoodPair (m i j : Nat) : Bool :=
  decide (0 < i) && decide (0 < j) && decide (i < m) && decide (j < m) && decide (i ≠ j)

def isMinOrbitRep (m i j : Nat) : Bool :=
  isGoodPair m i j &&
  decide (s3Key m i j < s3Key m (s3Pair m 1 i j).1 (s3Pair m 1 i j).2) &&
  decide (s3Key m i j < s3Key m (s3Pair m 2 i j).1 (s3Pair m 2 i j).2) &&
  decide (s3Key m i j < s3Key m (s3Pair m 3 i j).1 (s3Pair m 3 i j).2) &&
  decide (s3Key m i j < s3Key m (s3Pair m 4 i j).1 (s3Pair m 4 i j).2) &&
  decide (s3Key m i j < s3Key m (s3Pair m 5 i j).1 (s3Pair m 5 i j).2)

theorem s3Pair_good {m t i j : Nat} (hm : 0 < m) (hgood : isGoodPair m i j = true) :
    isGoodPair m (s3Pair m t i j).1 (s3Pair m t i j).2 = true := by
  simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hgood ⊢
  obtain ⟨⟨⟨⟨hi0, hj0⟩, him⟩, hjm⟩, hij⟩ := hgood
  match t with
  | 0 => exact ⟨⟨⟨⟨hi0, hj0⟩, him⟩, hjm⟩, hij⟩
  | 1 => exact ⟨⟨⟨⟨hj0, hi0⟩, hjm⟩, him⟩, Ne.symm hij⟩
  | 2 =>
    dsimp [s3Pair]
    have h2 : (m - j) % m = m - j := Nat.mod_eq_of_lt (by omega)
    rw [h2]
    by_cases hlt : j < i
    · have h1 : (i + m - j) % m = i - j := by
        have : i + m - j = (i - j) + m := by omega
        rw [this, Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
      rw [h1]; omega
    · have h1 : (i + m - j) % m = i + m - j := Nat.mod_eq_of_lt (by omega)
      rw [h1]; omega
  | 3 =>
    dsimp [s3Pair]
    have h2 : (m - j) % m = m - j := Nat.mod_eq_of_lt (by omega)
    rw [h2]
    by_cases hlt : j < i
    · have h1 : (i + m - j) % m = i - j := by
        have : i + m - j = (i - j) + m := by omega
        rw [this, Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
      rw [h1]; omega
    · have h1 : (i + m - j) % m = i + m - j := Nat.mod_eq_of_lt (by omega)
      rw [h1]; omega
  | 4 =>
    dsimp [s3Pair]
    have h1 : (m - i) % m = m - i := Nat.mod_eq_of_lt (by omega)
    rw [h1]
    by_cases hlt : i < j
    · have h2 : (j + m - i) % m = j - i := by
        have : j + m - i = (j - i) + m := by omega
        rw [this, Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
      rw [h2]; exact ⟨⟨⟨⟨by omega, by omega⟩, by omega⟩, by omega⟩, by omega⟩
    · have h2 : (j + m - i) % m = j + m - i := Nat.mod_eq_of_lt (by omega)
      rw [h2]; exact ⟨⟨⟨⟨by omega, by omega⟩, by omega⟩, by omega⟩, by omega⟩
  | k + 5 =>
    have h5 : s3Pair m (k + 5) i j = ((j + m - i) % m, (m - i) % m) := rfl
    rw [h5]
    have h1 : (m - i) % m = m - i := Nat.mod_eq_of_lt (by omega)
    rw [h1]
    by_cases hlt : i < j
    · have h2 : (j + m - i) % m = j - i := by
        have : j + m - i = (j - i) + m := by omega
        rw [this, Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
      rw [h2]; exact ⟨⟨⟨⟨by omega, by omega⟩, by omega⟩, by omega⟩, by omega⟩
    · have h2 : (j + m - i) % m = j + m - i := Nat.mod_eq_of_lt (by omega)
      rw [h2]; exact ⟨⟨⟨⟨by omega, by omega⟩, by omega⟩, by omega⟩, by omega⟩

/-- Explicit composition table for s3Pair: S_3 is a group action on good pairs! -/
def s3Comp (t1 t2 : Nat) : Nat :=
  match t1, t2 with
  | 0, b => b
  | a, 0 => a
  | 1, 1 => 0 | 1, 2 => 3 | 1, 3 => 2 | 1, 4 => 5 | 1, 5 => 4
  | 2, 1 => 5 | 2, 2 => 0 | 2, 3 => 4 | 2, 4 => 3 | 2, 5 => 1
  | 3, 1 => 4 | 3, 2 => 1 | 3, 3 => 5 | 3, 4 => 2 | 3, 5 => 0
  | 4, 1 => 3 | 4, 2 => 5 | 4, 3 => 1 | 4, 4 => 0 | 4, 5 => 2
  | _, 1 => 2 | _, 2 => 4 | _, 3 => 0 | _, 4 => 1 | _, _ => 3

def s3Inv (t : Nat) : Nat :=
  match t with | 0 => 0 | 1 => 1 | 2 => 2 | 3 => 5 | 4 => 4 | _ => 3

theorem s3Pair_comp {m i j : Nat} (hi : i < m) (hj : j < m) (t1 t2 : Nat) (ht1 : t1 < 6) (ht2 : t2 < 6) :
    s3Pair m t1 (s3Pair m t2 i j).1 (s3Pair m t2 i j).2 = s3Pair m (s3Comp t1 t2) i j := by
  -- Helper: check equality on each generator t1 in {1, 2}, then all 6 follow!
  have hmod_sub : ∀ x y : Nat, x < m → y < m → (x + m - y) % m = if y ≤ x then x - y else x + m - y := by
    intro x y hx hy
    by_cases h : y ≤ x
    · rw [if_pos h]
      have : x + m - y = (x - y) + m := by omega
      rw [this, Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
    · rw [if_neg h, Nat.mod_eq_of_lt (by omega)]
  have hmod_neg : ∀ x : Nat, x < m → (m - x) % m = if x = 0 then 0 else m - x := by
    intro x hx
    by_cases h : x = 0
    · subst h; simp [Nat.mod_self]
    · rw [if_neg h, Nat.mod_eq_of_lt (by omega)]
  -- Prove the 6x6 table directly by reducing mod formulas!
  have hstep1 : ∀ a b : Nat, a < m → b < m →
      s3Pair m 1 a b = (b, a) := fun _ _ _ _ => rfl
  have h2_2 : ∀ a b : Nat, a < m → b < m →
      s3Pair m 2 (s3Pair m 2 a b).1 (s3Pair m 2 a b).2 = (a, b) := by
    intro a b ha hb
    dsimp [s3Pair]; rw [hmod_sub a b ha hb, hmod_neg b hb]
    by_cases hb0 : b = 0
    · subst hb0; simp [Nat.mod_self, Nat.mod_eq_of_lt ha]
    · rw [if_neg hb0]
      by_cases hba : b ≤ a
      · rw [if_pos hba, hmod_sub (a - b) (m - b) (by omega) (by omega), hmod_neg (m - b) (by omega)]
        have h1 : ¬ (m - b ≤ a - b) := by omega
        have h2 : m - b ≠ 0 := by omega
        rw [if_neg h1, if_neg h2]; apply Prod.ext <;> dsimp <;> omega
      · rw [if_neg hba, hmod_sub (a + m - b) (m - b) (by omega) (by omega), hmod_neg (m - b) (by omega)]
        have h1 : m - b ≤ a + m - b := by omega
        have h2 : m - b ≠ 0 := by omega
        rw [if_pos h1, if_neg h2]; apply Prod.ext <;> dsimp <;> omega
  have hbraid : ∀ a b : Nat, a < m → b < m →
      s3Pair m 2 (s3Pair m 1 (s3Pair m 2 a b).1 (s3Pair m 2 a b).2).1
                 (s3Pair m 1 (s3Pair m 2 a b).1 (s3Pair m 2 a b).2).2 = s3Pair m 4 a b := by
    intro a b ha hb
    dsimp [s3Pair]; rw [hmod_sub a b ha hb, hmod_neg b hb, hmod_neg a ha, hmod_sub b a hb ha]
    by_cases ha0 : a = 0 <;> by_cases hb0 : b = 0
    · subst ha0; subst hb0; simp [Nat.mod_self]
    · subst ha0; simp [hb0, hmod_sub (m - b) (m - b) (by omega) (by omega), hmod_neg (m - b) (by omega)]
      have h1 : m - b ≠ 0 := by omega
      rw [if_neg h1]; omega
    · subst hb0; simp [ha0, hmod_sub 0 a (by omega) ha, hmod_neg a ha]
    · rw [if_neg hb0, if_neg ha0]
      by_cases hba : b ≤ a
      · rw [if_pos hba, hmod_sub (m - b) (a - b) (by omega) (by omega), hmod_neg (a - b) (by omega)]
        by_cases heq : a = b
        · subst heq; simp [Nat.mod_self, Nat.mod_eq_of_lt (show m - a < m by omega)]
        · have h1 : a - b ≤ m - b := by omega
          have h2 : a - b ≠ 0 := by omega
          have h3 : ¬ (a ≤ b) := by omega
          rw [if_pos h1, if_neg h2, if_neg h3]; apply Prod.ext <;> dsimp <;> omega
      · rw [if_neg hba, hmod_sub (m - b) (a + m - b) (by omega) (by omega), hmod_neg (a + m - b) (by omega)]
        have h1 : ¬ (a + m - b ≤ m - b) := by omega
        have h2 : a + m - b ≠ 0 := by omega
        have h3 : a ≤ b := by omega
        rw [if_neg h1, if_neg h2, if_pos h3]; apply Prod.ext <;> dsimp <;> omega
  have hlt : ∀ t a b : Nat, a < m → b < m → (s3Pair m t a b).1 < m ∧ (s3Pair m t a b).2 < m := by
    intro t a b ha hb
    have hm : 0 < m := by omega
    match t with
    | 0 => exact ⟨ha, hb⟩
    | 1 => exact ⟨hb, ha⟩
    | 2 => exact ⟨Nat.mod_lt _ hm, Nat.mod_lt _ hm⟩
    | 3 => exact ⟨Nat.mod_lt _ hm, Nat.mod_lt _ hm⟩
    | 4 => exact ⟨Nat.mod_lt _ hm, Nat.mod_lt _ hm⟩
    | _ + 5 => exact ⟨Nat.mod_lt _ hm, Nat.mod_lt _ hm⟩
  -- Helper lemmas for s1 = s3Pair m 1 and s2 = s3Pair m 2 acting on any pair p!
  let s1 (p : Nat × Nat) : Nat × Nat := s3Pair m 1 p.1 p.2
  let s2 (p : Nat × Nat) : Nat × Nat := s3Pair m 2 p.1 p.2
  have hs11 : ∀ p, s1 (s1 p) = p := fun ⟨_, _⟩ => rfl
  have hs22 : ∀ p, p.1 < m → p.2 < m → s2 (s2 p) = p := fun ⟨a, b⟩ ha hb => h2_2 a b ha hb
  have hbr : ∀ p, p.1 < m → p.2 < m → s2 (s1 (s2 p)) = s1 (s2 (s1 p)) := fun ⟨a, b⟩ ha hb => hbraid a b ha hb
  have hbr' : ∀ p, p.1 < m → p.2 < m → s1 (s2 (s1 p)) = s2 (s1 (s2 p)) := fun p ha hb => (hbr p ha hb).symm
  have hp_lt : (i, j).1 < m ∧ (i, j).2 < m := ⟨hi, hj⟩
  have hs1_lt : ∀ p : Nat × Nat, p.1 < m → p.2 < m → (s1 p).1 < m ∧ (s1 p).2 < m := fun _ ha hb => ⟨hb, ha⟩
  have hs2_lt : ∀ p : Nat × Nat, p.1 < m → p.2 < m → (s2 p).1 < m ∧ (s2 p).2 < m := fun p ha hb => hlt 2 p.1 p.2 ha hb
  have h0l : ∀ p : Nat × Nat, s3Pair m 0 p.1 p.2 = p := fun ⟨_, _⟩ => rfl
  -- All 6 elements as words in s1, s2: 0=id, 1=s1, 2=s2, 3=s1∘s2, 4=s1∘s2∘s1, 5=s2∘s1!
  match t1, t2 with
  | 0, 0 | 0, 1 | 0, 2 | 0, 3 | 0, 4 | 0, 5 => exact h0l _
  | 1, 0 | 2, 0 | 3, 0 | 4, 0 | 5, 0 => rfl
  | 1, 1 => rfl
  | 1, 2 => rfl
  | 1, 3 => rfl
  | 1, 4 => rfl
  | 1, 5 => rfl
  | 2, 1 => rfl
  | 2, 2 => exact hs22 (i, j) hi hj
  | 2, 3 => exact hbr (i, j) hi hj
  | 2, 4 =>
    change s2 (s1 (s2 (s1 (i, j)))) = s1 (s2 (i, j))
    rw [hbr' (i, j) hi hj, hs22 _ (hs1_lt _ (hs2_lt _ hi hj).1 (hs2_lt _ hi hj).2).1 (hs1_lt _ (hs2_lt _ hi hj).1 (hs2_lt _ hi hj).2).2]
  | 2, 5 => exact hs22 (j, i) hj hi
  | 3, 1 => rfl
  | 3, 2 => change s1 (s2 (s2 (i, j))) = s1 (i, j); rw [hs22 (i, j) hi hj]
  | 3, 3 => change s1 (s2 (s1 (s2 (i, j)))) = s2 (s1 (i, j)); rw [hbr (i, j) hi hj, hs11]
  | 3, 4 =>
    change s1 (s2 (s1 (s2 (s1 (i, j))))) = s2 (i, j)
    rw [hbr' (i, j) hi hj, hs22 _ (hs1_lt _ (hs2_lt _ hi hj).1 (hs2_lt _ hi hj).2).1 (hs1_lt _ (hs2_lt _ hi hj).1 (hs2_lt _ hi hj).2).2, hs11]
  | 3, 5 => change s1 (s2 (s2 (s1 (i, j)))) = (i, j); rw [hs22 _ hj hi, hs11]
  | 4, 1 => rfl
  | 4, 2 => change s1 (s2 (s1 (s2 (i, j)))) = s2 (s1 (i, j)); rw [hbr (i, j) hi hj, hs11]
  | 4, 3 => change s1 (s2 (s1 (s1 (s2 (i, j))))) = s1 (i, j); rw [hs11, hs22 (i, j) hi hj]
  | 4, 4 => change s1 (s2 (s1 (s1 (s2 (s1 (i, j)))))) = (i, j); rw [hs11, hs22 _ hj hi, hs11]
  | 4, 5 =>
    change s1 (s2 (s1 (s2 (s1 (i, j))))) = s2 (i, j)
    rw [hbr' (i, j) hi hj, hs22 _ (hs1_lt _ (hs2_lt _ hi hj).1 (hs2_lt _ hi hj).2).1 (hs1_lt _ (hs2_lt _ hi hj).1 (hs2_lt _ hi hj).2).2, hs11]
  | 5, 1 => rfl
  | 5, 2 => exact hbr (i, j) hi hj
  | 5, 3 => change s2 (s1 (s1 (s2 (i, j)))) = (i, j); rw [hs11, hs22 (i, j) hi hj]
  | 5, 4 => change s2 (s1 (s1 (s2 (s1 (i, j))))) = s1 (i, j); rw [hs11, hs22 _ hj hi]
  | 5, 5 =>
    change s2 (s1 (s2 (s1 (i, j)))) = s1 (s2 (i, j))
    rw [hbr' (i, j) hi hj, hs22 _ (hs1_lt _ (hs2_lt _ hi hj).1 (hs2_lt _ hi hj).2).1 (hs1_lt _ (hs2_lt _ hi hj).1 (hs2_lt _ hi hj).2).2]
  | _ + 6, _ => omega
  | _, _ + 6 => omega

/-- Free S_3-action on good pairs for m = 2^r: s3Pair m t i j = (i, j) implies t = 0! -/
theorem s3Pair_free {r t i j : Nat} (ht : t < 6) (hgood : isGoodPair (2 ^ r) i j = true)
    (hfix : s3Pair (2 ^ r) t i j = (i, j)) : t = 0 := by
  let m := 2 ^ r
  simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hgood
  obtain ⟨⟨⟨⟨hi0, hj0⟩, him⟩, hjm⟩, hij⟩ := hgood
  have h1 := congrArg Prod.fst hfix
  have h2 := congrArg Prod.snd hfix
  match t with
  | 0 => rfl
  | 1 => dsimp [s3Pair] at h1; exact False.elim (hij h1.symm)
  | 2 =>
    dsimp [s3Pair] at h1 h2
    have hm2 : (m - j) % m = m - j := Nat.mod_eq_of_lt (by omega)
    rw [hm2] at h2
    -- 2*j = m; also (i + m - j) % m = i implies j = 0!
    by_cases hba : j ≤ i
    · have : (i + m - j) % m = i - j := by
        have : i + m - j = (i - j) + m := by omega
        rw [this, Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
      rw [this] at h1; omega
    · have : (i + m - j) % m = i + m - j := Nat.mod_eq_of_lt (by omega)
      rw [this] at h1; omega
  | 3 =>
    dsimp [s3Pair] at h1 h2
    have hm1 : (m - j) % m = m - j := Nat.mod_eq_of_lt (by omega)
    rw [hm1] at h1
    -- i = m - j, so i + j = m, and (i + m - j) % m = j => (2*m - 2*j) % m = j => 3*j % m = 0!
    have h3j : (3 * j) % 2 ^ r = 0 := by
      have hi_eq : i = m - j := h1.symm
      rw [hi_eq] at h2
      dsimp only [m] at h2 ⊢
      by_cases h2j : 2 * j ≤ 2 ^ r
      · have hmod : (2 ^ r - j + 2 ^ r - j) % 2 ^ r = 2 ^ r - 2 * j := by
          have hlt : 2 ^ r - 2 * j < 2 ^ r := by omega
          conv => lhs; rw [show 2 ^ r - j + 2 ^ r - j = (2 ^ r - 2 * j) + 2 ^ r by omega]
          rw [Nat.add_mod_right, Nat.mod_eq_of_lt hlt]
        rw [hmod] at h2
        have : 3 * j = 2 ^ r := by omega
        rw [this, Nat.mod_self]
      · have hmod : (2 ^ r - j + 2 ^ r - j) % 2 ^ r = 2 * 2 ^ r - 2 * j := by
          have heq : 2 ^ r - j + 2 ^ r - j = 2 * 2 ^ r - 2 * j := by omega
          rw [heq, Nat.mod_eq_of_lt (by omega)]
        rw [hmod] at h2
        have : 3 * j = 2 * 2 ^ r := by omega
        rw [this]; exact Nat.mul_mod_left 2 (2 ^ r)
    have hj_mod := mod_pow_two_of_mul_three h3j
    rw [Nat.mod_eq_of_lt hjm] at hj_mod; omega
  | 4 =>
    dsimp [s3Pair] at h1 h2
    have hm1 : (m - i) % m = m - i := Nat.mod_eq_of_lt (by omega)
    rw [hm1] at h1
    by_cases hba : i ≤ j
    · have : (j + m - i) % m = j - i := by
        have : j + m - i = (j - i) + m := by omega
        rw [this, Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
      rw [this] at h2; omega
    · have : (j + m - i) % m = j + m - i := Nat.mod_eq_of_lt (by omega)
      rw [this] at h2; omega
  | 5 =>
    dsimp [s3Pair] at h1 h2
    have hm2 : (m - i) % m = m - i := Nat.mod_eq_of_lt (by omega)
    rw [hm2] at h2
    have h3i : (3 * i) % 2 ^ r = 0 := by
      have hj_eq : j = m - i := h2.symm
      rw [hj_eq] at h1
      dsimp only [m] at h1 ⊢
      by_cases h2i : 2 * i ≤ 2 ^ r
      · have hmod : (2 ^ r - i + 2 ^ r - i) % 2 ^ r = 2 ^ r - 2 * i := by
          have hlt : 2 ^ r - 2 * i < 2 ^ r := by omega
          conv => lhs; rw [show 2 ^ r - i + 2 ^ r - i = (2 ^ r - 2 * i) + 2 ^ r by omega]
          rw [Nat.add_mod_right, Nat.mod_eq_of_lt hlt]
        rw [hmod] at h1
        have : 3 * i = 2 ^ r := by omega
        rw [this, Nat.mod_self]
      · have hmod : (2 ^ r - i + 2 ^ r - i) % 2 ^ r = 2 * 2 ^ r - 2 * i := by
          have heq : 2 ^ r - i + 2 ^ r - i = 2 * 2 ^ r - 2 * i := by omega
          rw [heq, Nat.mod_eq_of_lt (by omega)]
        rw [hmod] at h1
        have : 3 * i = 2 * 2 ^ r := by omega
        rw [this]; exact Nat.mul_mod_left 2 (2 ^ r)
    have hi_mod := mod_pow_two_of_mul_three h3i
    rw [Nat.mod_eq_of_lt him] at hi_mod; omega
  | _ + 6 => omega

/-- For every good pair (i, j), there is a unique t < 6 such that s3Pair m t i j is a minimal orbit rep! -/
theorem exists_unique_minRep {r i j : Nat} (hgood : isGoodPair (2 ^ r) i j = true) :
    ∃ t : Nat, t < 6 ∧
      isMinOrbitRep (2 ^ r) (s3Pair (2 ^ r) t i j).1 (s3Pair (2 ^ r) t i j).2 = true ∧
      ∀ t' : Nat, t' < 6 →
        isMinOrbitRep (2 ^ r) (s3Pair (2 ^ r) t' i j).1 (s3Pair (2 ^ r) t' i j).2 = true → t' = t := by
  let m := 2 ^ r
  have hm_pos : 0 < m := Nat.pow_pos (by omega)
  have hgp := hgood
  simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hgp
  obtain ⟨⟨⟨⟨hi0, hj0⟩, him⟩, hjm⟩, hij⟩ := hgp
  let kOf (t : Nat) : Nat := s3Key m (s3Pair m t i j).1 (s3Pair m t i j).2
  -- Pick the index t in {0..5} minimizing kOf t!
  have hex_min : ∃ t : Nat, t < 6 ∧ ∀ u : Nat, u < 6 → kOf t ≤ kOf u := by
    have haux : ∀ n : Nat, 1 ≤ n → ∃ t : Nat, t < n ∧ ∀ u : Nat, u < n → kOf t ≤ kOf u := by
      intro n hn; induction n with
      | zero => omega
      | succ n ih =>
        by_cases hn0 : n = 0
        · subst hn0
          refine ⟨0, by omega, fun u hu => ?_⟩
          have hu0 : u = 0 := by omega
          subst hu0; exact Nat.le_refl _
        · obtain ⟨t0, ht0, hmin⟩ := ih (by omega)
          by_cases hle : kOf t0 ≤ kOf n
          · refine ⟨t0, by omega, fun u hu => ?_⟩
            by_cases hun : u = n
            · subst hun; exact hle
            · exact hmin u (by omega)
          · refine ⟨n, by omega, fun u hu => ?_⟩
            by_cases hun : u = n
            · subst hun; omega
            · have := hmin u (by omega); omega
    exact haux 6 (by omega)
  obtain ⟨t, ht, hmin⟩ := hex_min
  -- All 6 orbit points have strictly distinct s3Keys!
  have hdist : ∀ a b : Nat, a < 6 → b < 6 → a ≠ b → kOf a ≠ kOf b := by
    intro a b ha hb hab hkeq
    have hpa := s3Pair_good hm_pos hgood (t := a)
    have hpb := s3Pair_good hm_pos hgood (t := b)
    have ha_lt : (s3Pair m a i j).1 < m ∧ (s3Pair m a i j).2 < m := by
      simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hpa; omega
    have hb_lt : (s3Pair m b i j).1 < m ∧ (s3Pair m b i j).2 < m := by
      simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hpb; omega
    have hpeq : s3Pair m a i j = s3Pair m b i j := by
      dsimp only [kOf, s3Key] at hkeq
      have hfst : (s3Pair m a i j).1 = (s3Pair m b i j).1 := by
        have h1 : ((s3Pair m a i j).1 * m + (s3Pair m a i j).2) / m = (s3Pair m a i j).1 := by
          rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left _ _ hm_pos, Nat.div_eq_of_lt ha_lt.2, Nat.zero_add]
        have h2 : ((s3Pair m b i j).1 * m + (s3Pair m b i j).2) / m = (s3Pair m b i j).1 := by
          rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left _ _ hm_pos, Nat.div_eq_of_lt hb_lt.2, Nat.zero_add]
        rw [← h1, ← h2, hkeq]
      have hsnd : (s3Pair m a i j).2 = (s3Pair m b i j).2 := by
        rw [hfst] at hkeq; omega
      exact Prod.ext hfst hsnd
    have hcomp := s3Pair_comp him hjm (s3Inv b) a (by match b with | 0 | 1 | 2 | 3 | 4 | 5 => simp [s3Inv] | _ + 6 => omega) ha
    have hcomp_b := s3Pair_comp him hjm (s3Inv b) b (by match b with | 0 | 1 | 2 | 3 | 4 | 5 => simp [s3Inv] | _ + 6 => omega) hb
    have hinv_b : s3Comp (s3Inv b) b = 0 := by match b with | 0 | 1 | 2 | 3 | 4 | 5 => rfl | _ + 6 => omega
    rw [hpeq, hcomp_b, hinv_b] at hcomp
    have hlt_c : s3Comp (s3Inv b) a < 6 := by
      match b, a with
      | 0, 0 | 0, 1 | 0, 2 | 0, 3 | 0, 4 | 0, 5
      | 1, 0 | 1, 1 | 1, 2 | 1, 3 | 1, 4 | 1, 5
      | 2, 0 | 2, 1 | 2, 2 | 2, 3 | 2, 4 | 2, 5
      | 3, 0 | 3, 1 | 3, 2 | 3, 3 | 3, 4 | 3, 5
      | 4, 0 | 4, 1 | 4, 2 | 4, 3 | 4, 4 | 4, 5
      | 5, 0 | 5, 1 | 5, 2 | 5, 3 | 5, 4 | 5, 5 => decide
      | _ + 6, _ => omega | _, _ + 6 => omega
    have hz := s3Pair_free hlt_c hgood hcomp.symm
    have heq_ab : a = b := by
      match b, a with
      | 0, 0 | 1, 1 | 2, 2 | 3, 3 | 4, 4 | 5, 5 => rfl
      | 0, 1 | 0, 2 | 0, 3 | 0, 4 | 0, 5
      | 1, 0 | 1, 2 | 1, 3 | 1, 4 | 1, 5
      | 2, 0 | 2, 1 | 2, 3 | 2, 4 | 2, 5
      | 3, 0 | 3, 1 | 3, 2 | 3, 4 | 3, 5
      | 4, 0 | 4, 1 | 4, 2 | 4, 3 | 4, 5
      | 5, 0 | 5, 1 | 5, 2 | 5, 3 | 5, 4 => simp [s3Inv, s3Comp] at hz
      | _ + 6, _ => omega | _, _ + 6 => omega
    exact hab heq_ab
  have hcomp_ne : ∀ c : Nat, 1 ≤ c → c < 6 → s3Comp c t ≠ t ∧ s3Comp c t < 6 := by
    intro c hc1 hc6
    match c, t with
    | 1, 0 | 1, 1 | 1, 2 | 1, 3 | 1, 4 | 1, 5
    | 2, 0 | 2, 1 | 2, 2 | 2, 3 | 2, 4 | 2, 5
    | 3, 0 | 3, 1 | 3, 2 | 3, 3 | 3, 4 | 3, 5
    | 4, 0 | 4, 1 | 4, 2 | 4, 3 | 4, 4 | 4, 5
    | 5, 0 | 5, 1 | 5, 2 | 5, 3 | 5, 4 | 5, 5 => decide
    | 0, _ => omega | _ + 6, _ => omega | _, _ + 6 => omega
  have hstrict : ∀ c : Nat, 1 ≤ c → c < 6 →
      kOf t < s3Key m (s3Pair m c (s3Pair m t i j).1 (s3Pair m t i j).2).1
                      (s3Pair m c (s3Pair m t i j).1 (s3Pair m t i j).2).2 := by
    intro c hc1 hc6
    have hcomp := s3Pair_comp him hjm c t hc6 ht
    have ⟨hne, hltc⟩ := hcomp_ne c hc1 hc6
    have hle := hmin (s3Comp c t) hltc
    have hneq := hdist t (s3Comp c t) ht hltc (Ne.symm hne)
    dsimp only [kOf, m] at hle hneq ⊢
    rw [hcomp]
    omega
  refine ⟨t, ht, ?_, ?_⟩
  · simp only [isMinOrbitRep, Bool.and_eq_true, decide_eq_true_eq]
    exact ⟨⟨⟨⟨⟨s3Pair_good hm_pos hgood, hstrict 1 (by omega) (by omega)⟩,
      hstrict 2 (by omega) (by omega)⟩, hstrict 3 (by omega) (by omega)⟩,
      hstrict 4 (by omega) (by omega)⟩, hstrict 5 (by omega) (by omega)⟩
  · intro t' ht' hmin'
    by_cases heq : t' = t
    · exact heq
    · exfalso
      -- Express t as s3Comp c t' with 1 <= c < 6!
      let c := s3Comp t (s3Inv t')
      have hc_props : 1 ≤ c ∧ c < 6 ∧ s3Comp c t' = t := by
        dsimp [c]
        match t, t' with
        | 0, 0 | 1, 1 | 2, 2 | 3, 3 | 4, 4 | 5, 5 => exact False.elim (heq rfl)
        | 0, 1 | 0, 2 | 0, 3 | 0, 4 | 0, 5
        | 1, 0 | 1, 2 | 1, 3 | 1, 4 | 1, 5
        | 2, 0 | 2, 1 | 2, 3 | 2, 4 | 2, 5
        | 3, 0 | 3, 1 | 3, 2 | 3, 4 | 3, 5
        | 4, 0 | 4, 1 | 4, 2 | 4, 3 | 4, 5
        | 5, 0 | 5, 1 | 5, 2 | 5, 3 | 5, 4 => decide
        | _ + 6, _ => omega | _, _ + 6 => omega
      simp only [isMinOrbitRep, Bool.and_eq_true, decide_eq_true_eq] at hmin'
      have hlt_c : kOf t' < kOf t := by
        have hcomp := s3Pair_comp him hjm c t' hc_props.2.1 ht'
        rw [hc_props.2.2] at hcomp
        dsimp only [kOf]; rw [← hcomp]
        match c with
        | 1 => exact hmin'.1.1.1.1.2
        | 2 => exact hmin'.1.1.1.2
        | 3 => exact hmin'.1.1.2
        | 4 => exact hmin'.1.2
        | 5 => exact hmin'.2
        | 0 => omega | _ + 6 => omega
      have hle_t := hmin t' ht'
      omega

/-- Exact count of minimal orbit representatives on Z_m^2 (m = 2^r):
    #{k < m * m : isMinOrbitRep m (k / m) (k % m)} = (m - 1) * (m - 2) / 6! -/
def allMinReps (m : Nat) : List Nat :=
  (List.range (m * m)).filter (fun k => isMinOrbitRep m (k / m) (k % m))

theorem noDup_range : ∀ n : Nat, NoDup (List.range n) := by
  intro n; induction n with
  | zero => exact trivial
  | succ n ih =>
    have hnodup_append : ∀ (l : List Nat) (x : Nat), NoDup l → x ∉ l → NoDup (l ++ [x]) := by
      intro l x hl hnx; induction l with
      | nil => exact ⟨by simp, trivial⟩
      | cons y ys ihy =>
        refine ⟨?_, ihy hl.2 (fun h => hnx (List.mem_cons_of_mem y h))⟩
        intro hmem
        have hmem' : y ∈ ys ++ [x] := hmem
        rw [List.mem_append] at hmem'
        rcases hmem' with hy | hx
        · exact hl.1 hy
        · simp at hx; subst hx; exact hnx (List.mem_cons_self ..)
    rw [List.range_succ]
    exact hnodup_append (List.range n) n ih (fun h => by have := List.mem_range.mp h; omega)

theorem allMinReps_length {r : Nat} (hr : 1 ≤ r) :
    (allMinReps (2 ^ r)).length = (2 ^ r - 1) * (2 ^ r - 2) / 6 := by
  let m := 2 ^ r
  have hm_pos : 0 < m := Nat.pow_pos (by omega)
  let goodList := (List.range (m * m)).filter (fun k => isGoodPair m (k / m) (k % m))
  have hgood_len : goodList.length = (m - 1) * (m - 2) := by
    dsimp [goodList]
    have hrow : ∀ a : Nat, a ≤ m →
        ((List.range (a * m)).filter (fun k => isGoodPair m (k / m) (k % m))).length =
        if a = 0 then 0 else (a - 1) * (m - 2) := by
      intro a ha; induction a with
      | zero => simp
      | succ a iha =>
        have hstep : (a + 1) * m = a * m + m := by rw [Nat.add_mul, Nat.one_mul]
        rw [hstep, List.range_add, List.filter_append, List.length_append, iha (by omega)]
        have hblk : ((List.range m).map (a * m + ·) |>.filter (fun k => isGoodPair m (k / m) (k % m))).length =
            if a = 0 then 0 else m - 2 := by
          rw [List.filter_map, List.length_map]
          have hsimp : (List.range m).filter (fun b => isGoodPair m ((a * m + b) / m) ((a * m + b) % m)) =
              (List.range m).filter (fun b => decide (0 < a) && decide (0 < b) && decide (b ≠ a)) := by
            have hgen : ∀ l : List Nat, (∀ b ∈ l, b < m) →
                l.filter (fun b => isGoodPair m ((a * m + b) / m) ((a * m + b) % m)) =
                l.filter (fun b => decide (0 < a) && decide (0 < b) && decide (b ≠ a)) := by
              intro l hl; induction l with
              | nil => rfl
              | cons b bs ihb =>
                have hbm := hl b (List.mem_cons_self ..)
                have hdiv : (a * m + b) / m = a := by
                  rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left b a hm_pos, Nat.div_eq_of_lt hbm, Nat.zero_add]
                have hmod : (a * m + b) % m = b := by
                  rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hbm]
                have heq_p : isGoodPair m ((a * m + b) / m) ((a * m + b) % m) =
                    (decide (0 < a) && decide (0 < b) && decide (b ≠ a)) := by
                  rw [hdiv, hmod]; unfold isGoodPair
                  have ha_lt : a < m := by omega
                  simp only [ha_lt, hbm, decide_true, Bool.and_true]
                  by_cases h1 : 0 < a <;> by_cases h2 : 0 < b <;> by_cases h3 : a = b
                  · subst h3; simp [h1, h2]
                  · have h3' : b ≠ a := Ne.symm h3; simp [h1, h2, h3, h3']
                  · subst h3; simp [h1, h2]
                  · have h3' : b ≠ a := Ne.symm h3; simp [h1, h2, h3, h3']
                  · subst h3; simp [h1, h2]
                  · have h3' : b ≠ a := Ne.symm h3; simp [h1, h2, h3, h3']
                  · subst h3; simp [h1, h2]
                  · have h3' : b ≠ a := Ne.symm h3; simp [h1, h2, h3, h3']
                simp only [List.filter, heq_p]
                cases (decide (0 < a) && decide (0 < b) && decide (b ≠ a))
                · exact ihb (fun x hx => hl x (List.mem_cons_of_mem b hx))
                · exact congrArg (b :: ·) (ihb (fun x hx => hl x (List.mem_cons_of_mem b hx)))
            exact hgen (List.range m) (fun b hb => List.mem_range.mp hb)
          change ((List.range m).filter (fun b => isGoodPair m ((a * m + b) / m) ((a * m + b) % m))).length = _
          rw [hsimp]
          by_cases ha0 : a = 0
          · subst ha0
            have hnil : (List.range m).filter (fun b => decide (0 < 0) && decide (0 < b) && decide (b ≠ 0)) = [] := by
              have hgen : ∀ l : List Nat, l.filter (fun _ => false) = [] := by
                intro l; induction l with | nil => rfl | cons x xs ih => simp [List.filter, ih]
              exact hgen (List.range m)
            rw [hnil]; rfl
          · rw [if_neg ha0]
            have hcnt : ∀ n : Nat, n ≤ m →
                ((List.range n).filter (fun b => decide (0 < a) && decide (0 < b) && decide (b ≠ a))).length =
                (if n = 0 then 0 else n - 1) - (if a < n then 1 else 0) := by
              intro n hn; induction n with
              | zero => rfl
              | succ n ihn =>
                rw [List.range_succ, List.filter_append, List.length_append, ihn (by omega)]
                simp only [List.filter]
                have ha_pos : 0 < a := by omega
                by_cases hn0 : n = 0
                · subst hn0; simp
                · by_cases hna : n = a
                  · subst hna; simp [ha_pos]; omega
                  · simp [ha_pos, show 0 < n by omega, hna]
                    have hlt_a : (a < n + 1) ↔ (a < n) := by omega
                    by_cases han : a < n
                    · have h1 : a < n + 1 := by omega
                      rw [if_pos han, if_pos h1, if_neg hn0]; omega
                    · have h1 : ¬ (a < n + 1) := by omega
                      rw [if_neg han, if_neg h1, if_neg hn0]; omega
            rw [hcnt m (Nat.le_refl m)]
            have hm_ge2 : 2 ≤ m := by
              calc 2 = 2 ^ 1 := rfl
                _ ≤ 2 ^ r := Nat.pow_le_pow_right (by omega) hr
            have ha_lt : a < m := by omega
            simp [show m ≠ 0 by omega, ha_lt]; omega
        rw [hblk]
        by_cases ha0 : a = 0
        · subst ha0; simp
        · rw [if_neg ha0, if_neg ha0]
          have hadd : (a - 1) * (m - 2) + (m - 2) = a * (m - 2) := by
            have : a = (a - 1) + 1 := by omega
            conv => rhs; rw [this, Nat.add_mul, Nat.one_mul]
          simp [hadd]
    rw [hrow m (Nat.le_refl m)]
    have hm0 : m ≠ 0 := by omega
    rw [if_neg hm0]
  have h6 : 6 * (allMinReps m).length = goodList.length := by
    let fib (t : Nat) := goodList.filter (fun k =>
      isMinOrbitRep m (s3Pair m t (k / m) (k % m)).1 (s3Pair m t (k / m) (k % m)).2)
    have hfib_len : ∀ t : Nat, t < 6 → (fib t).length = (allMinReps m).length := by
      intro t ht
      let fwd (k : Nat) : Nat :=
        let p := s3Pair m t (k / m) (k % m)
        p.1 % m * m + p.2 % m
      let bwd (k : Nat) : Nat :=
        let p := s3Pair m (s3Inv t) (k / m) (k % m)
        p.1 % m * m + p.2 % m
      have ht_inv : s3Inv t < 6 := by match t with | 0 | 1 | 2 | 3 | 4 | 5 => decide | _ + 6 => omega
      have hcomp_lr : s3Comp (s3Inv t) t = 0 := by match t with | 0 | 1 | 2 | 3 | 4 | 5 => rfl | _ + 6 => omega
      have hcomp_rl : s3Comp t (s3Inv t) = 0 := by match t with | 0 | 1 | 2 | 3 | 4 | 5 => rfl | _ + 6 => omega
      have hpair_div_mod : ∀ a b : Nat, a < m → b < m →
          ((a * m + b) / m = a ∧ (a * m + b) % m = b) := fun a b _ hb =>
        ⟨by rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left b a hm_pos, Nat.div_eq_of_lt hb, Nat.zero_add],
         by rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hb]⟩
      have hstep_pair : ∀ u : Nat, ∀ k : Nat, isGoodPair m (k / m) (k % m) = true →
          let p := s3Pair m u (k / m) (k % m)
          let k' := p.1 % m * m + p.2 % m
          k' < m * m ∧ k' / m = p.1 ∧ k' % m = p.2 := by
        intro u k hk
        have hpg := s3Pair_good hm_pos hk (t := u)
        simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hpg
        have h1 : (s3Pair m u (k / m) (k % m)).1 % m = (s3Pair m u (k / m) (k % m)).1 :=
          Nat.mod_eq_of_lt hpg.1.1.2
        have h2 : (s3Pair m u (k / m) (k % m)).2 % m = (s3Pair m u (k / m) (k % m)).2 :=
          Nat.mod_eq_of_lt hpg.1.2
        dsimp only; rw [h1, h2]
        have hlt_mm : (s3Pair m u (k / m) (k % m)).1 * m + (s3Pair m u (k / m) (k % m)).2 < m * m := by
          have h3 : ((s3Pair m u (k / m) (k % m)).1 + 1) * m ≤ m * m := Nat.mul_le_mul_right m (by omega)
          rw [Nat.add_mul, Nat.one_mul] at h3; omega
        exact ⟨hlt_mm, hpair_div_mod _ _ hpg.1.1.2 hpg.1.2⟩
      have hcount_eq : ∀ P Q : Nat → Bool,
          (∀ k, k < m * m → P k = true → fwd k < m * m ∧ Q (fwd k) = true ∧ bwd (fwd k) = k) →
          (∀ k, k < m * m → Q k = true → bwd k < m * m ∧ P (bwd k) = true ∧ fwd (bwd k) = k) →
          ((List.range (m * m)).filter P).length = ((List.range (m * m)).filter Q).length := by
        intro P Q hPQ hQP
        have hlen_cp : ∀ R : Nat → Bool,
            ((List.range (m * m)).filter R).length =
            countPred (List.range (m * m)) (fun k => k < m * m ∧ R k = true) := by
          intro R
          have hgen : ∀ l : List Nat, (∀ x ∈ l, x < m * m) →
              (l.filter R).length = countPred l (fun k => k < m * m ∧ R k = true) := by
            intro l hl; induction l with
            | nil => rfl
            | cons x xs ih =>
              have hxm := hl x (List.mem_cons_self ..)
              rw [countPred_cons]; simp only [List.filter]
              cases hR : R x
              · rw [decP_false (by simp [hR])]; simpa using ih (fun y hy => hl y (List.mem_cons_of_mem x hy))
              · rw [decP_true ⟨hxm, rfl⟩, List.length_cons, ih (fun y hy => hl y (List.mem_cons_of_mem x hy))]
                simp only [↓reduceIte]; omega
          exact hgen (List.range (m * m)) (fun x hx => List.mem_range.mp hx)
        rw [hlen_cp P, hlen_cp Q]
        exact countPred_eq_of_bij (noDup_range (m * m)) (fun x hx => List.mem_range.mpr hx.1)
          (noDup_range (m * m)) (fun x hx => List.mem_range.mpr hx.1)
          fwd bwd
          (fun k hk => ⟨(hPQ k hk.1 hk.2).1, (hPQ k hk.1 hk.2).2.1⟩)
          (fun k hk => ⟨(hQP k hk.1 hk.2).1, (hQP k hk.1 hk.2).2.1⟩)
          (fun k hk => (hPQ k hk.1 hk.2).2.2)
          (fun k hk => (hQP k hk.1 hk.2).2.2)
      have hfib_eq : fib t = (List.range (m * m)).filter (fun k =>
          isGoodPair m (k / m) (k % m) &&
          isMinOrbitRep m (s3Pair m t (k / m) (k % m)).1 (s3Pair m t (k / m) (k % m)).2) := by
        dsimp [fib, goodList]; rw [List.filter_filter]
        congr 1; funext k; rw [Bool.and_comm]
      rw [hfib_eq, allMinReps]
      apply hcount_eq
      · intro k hkm hk
        simp only [Bool.and_eq_true] at hk
        have ⟨hfwd_lt, hdm1, hdm2⟩ := hstep_pair t k hk.1
        have hfwd_min : isMinOrbitRep m (fwd k / m) (fwd k % m) = true := by
          dsimp [fwd]; rw [hdm1, hdm2]; exact hk.2
        have hfwd_good : isGoodPair m (fwd k / m) (fwd k % m) = true := by
          simp only [isMinOrbitRep, Bool.and_eq_true] at hfwd_min; exact hfwd_min.1.1.1.1.1
        have ⟨_, hdm3, hdm4⟩ := hstep_pair (s3Inv t) (fwd k) hfwd_good
        have hcomp := s3Pair_comp (Nat.div_lt_of_lt_mul hkm) (Nat.mod_lt k hm_pos) (s3Inv t) t ht_inv ht
        rw [hcomp_lr] at hcomp
        refine ⟨hfwd_lt, hfwd_min, ?_⟩
        have hbwd_eq : bwd (fwd k) = bwd (fwd k) / m * m + bwd (fwd k) % m := by
          have := Nat.div_add_mod (bwd (fwd k)) m; rw [Nat.mul_comm] at this; exact this.symm
        have hk_eq : k = k / m * m + k % m := by
          have := Nat.div_add_mod k m; rw [Nat.mul_comm] at this; exact this.symm
        rw [hbwd_eq, hdm3, hdm4, hdm1, hdm2, hcomp]; dsimp [s3Pair]; exact hk_eq.symm
      · intro k hkm hk
        have hgood_k : isGoodPair m (k / m) (k % m) = true := by
          simp only [isMinOrbitRep, Bool.and_eq_true] at hk; exact hk.1.1.1.1.1
        have ⟨hbwd_lt, hdm1, hdm2⟩ := hstep_pair (s3Inv t) k hgood_k
        have hbwd_good : isGoodPair m (bwd k / m) (bwd k % m) = true := by
          dsimp [bwd]; rw [hdm1, hdm2]; exact s3Pair_good hm_pos hgood_k
        have hcomp := s3Pair_comp (Nat.div_lt_of_lt_mul hkm) (Nat.mod_lt k hm_pos) t (s3Inv t) ht ht_inv
        rw [hcomp_rl] at hcomp
        have hmin_back : isMinOrbitRep m (s3Pair m t (bwd k / m) (bwd k % m)).1
            (s3Pair m t (bwd k / m) (bwd k % m)).2 = true := by
          dsimp [bwd]; rw [hdm1, hdm2, hcomp]; exact hk
        have ⟨_, hdm3, hdm4⟩ := hstep_pair t (bwd k) hbwd_good
        refine ⟨hbwd_lt, by simp [hbwd_good, hmin_back], ?_⟩
        have hfwd_eq : fwd (bwd k) = fwd (bwd k) / m * m + fwd (bwd k) % m := by
          have := Nat.div_add_mod (fwd (bwd k)) m; rw [Nat.mul_comm] at this; exact this.symm
        have hk_eq : k = k / m * m + k % m := by
          have := Nat.div_add_mod k m; rw [Nat.mul_comm] at this; exact this.symm
        rw [hfwd_eq, hdm3, hdm4, hdm1, hdm2, hcomp]; dsimp [s3Pair]; exact hk_eq.symm
    have hpart : ∀ l : List Nat, (∀ k ∈ l, isGoodPair m (k / m) (k % m) = true) →
        (l.filter (fun k => isMinOrbitRep m (s3Pair m 0 (k / m) (k % m)).1 (s3Pair m 0 (k / m) (k % m)).2)).length +
        (l.filter (fun k => isMinOrbitRep m (s3Pair m 1 (k / m) (k % m)).1 (s3Pair m 1 (k / m) (k % m)).2)).length +
        (l.filter (fun k => isMinOrbitRep m (s3Pair m 2 (k / m) (k % m)).1 (s3Pair m 2 (k / m) (k % m)).2)).length +
        (l.filter (fun k => isMinOrbitRep m (s3Pair m 3 (k / m) (k % m)).1 (s3Pair m 3 (k / m) (k % m)).2)).length +
        (l.filter (fun k => isMinOrbitRep m (s3Pair m 4 (k / m) (k % m)).1 (s3Pair m 4 (k / m) (k % m)).2)).length +
        (l.filter (fun k => isMinOrbitRep m (s3Pair m 5 (k / m) (k % m)).1 (s3Pair m 5 (k / m) (k % m)).2)).length =
        l.length := by
      intro l hl; induction l with
      | nil => rfl
      | cons k ks ih =>
        have hk := hl k (List.mem_cons_self ..)
        obtain ⟨t, ht, hmt, huniq⟩ := exists_unique_minRep hk
        have hfalse : ∀ u : Nat, u < 6 → u ≠ t →
            isMinOrbitRep m (s3Pair m u (k / m) (k % m)).1 (s3Pair m u (k / m) (k % m)).2 = false := by
          intro u hu hne
          cases hm' : isMinOrbitRep m (s3Pair m u (k / m) (k % m)).1 (s3Pair m u (k / m) (k % m)).2
          · rfl
          · exact False.elim (hne (huniq u hu hm'))
        have hrec := ih (fun x hx => hl x (List.mem_cons_of_mem k hx))
        have hfl : ∀ (P : Nat → Bool),
            ((k :: ks).filter P).length = (if P k then 1 else 0) + (ks.filter P).length := by
          intro P; simp only [List.filter]; cases P k <;> simp [List.length_cons]; omega
        rw [hfl, hfl, hfl, hfl, hfl, hfl, List.length_cons]
        have h0 : isMinOrbitRep m (s3Pair m 0 (k / m) (k % m)).1 (s3Pair m 0 (k / m) (k % m)).2 = decide (t = 0) := by
          by_cases h : t = 0
          · subst h; rw [hmt]; rfl
          · rw [hfalse 0 (by omega) (Ne.symm h), decide_eq_false h]
        have h1 : isMinOrbitRep m (s3Pair m 1 (k / m) (k % m)).1 (s3Pair m 1 (k / m) (k % m)).2 = decide (t = 1) := by
          by_cases h : t = 1
          · subst h; rw [hmt]; rfl
          · rw [hfalse 1 (by omega) (Ne.symm h), decide_eq_false h]
        have h2 : isMinOrbitRep m (s3Pair m 2 (k / m) (k % m)).1 (s3Pair m 2 (k / m) (k % m)).2 = decide (t = 2) := by
          by_cases h : t = 2
          · subst h; rw [hmt]; rfl
          · rw [hfalse 2 (by omega) (Ne.symm h), decide_eq_false h]
        have h3 : isMinOrbitRep m (s3Pair m 3 (k / m) (k % m)).1 (s3Pair m 3 (k / m) (k % m)).2 = decide (t = 3) := by
          by_cases h : t = 3
          · subst h; rw [hmt]; rfl
          · rw [hfalse 3 (by omega) (Ne.symm h), decide_eq_false h]
        have h4 : isMinOrbitRep m (s3Pair m 4 (k / m) (k % m)).1 (s3Pair m 4 (k / m) (k % m)).2 = decide (t = 4) := by
          by_cases h : t = 4
          · subst h; rw [hmt]; rfl
          · rw [hfalse 4 (by omega) (Ne.symm h), decide_eq_false h]
        have h5 : isMinOrbitRep m (s3Pair m 5 (k / m) (k % m)).1 (s3Pair m 5 (k / m) (k % m)).2 = decide (t = 5) := by
          by_cases h : t = 5
          · subst h; rw [hmt]; rfl
          · rw [hfalse 5 (by omega) (Ne.symm h), decide_eq_false h]
        rw [h0, h1, h2, h3, h4, h5]
        match t with
        | 0 => simp; omega
        | 1 => simp; omega
        | 2 => simp; omega
        | 3 => simp; omega
        | 4 => simp; omega
        | 5 => simp; omega
        | _ + 6 => omega
    have hsum := hpart goodList (fun k hk => (List.mem_filter.mp hk).2)
    have hf0 := hfib_len 0 (by omega)
    have hf1 := hfib_len 1 (by omega)
    have hf2 := hfib_len 2 (by omega)
    have hf3 := hfib_len 3 (by omega)
    have hf4 := hfib_len 4 (by omega)
    have hf5 := hfib_len 5 (by omega)
    dsimp [fib] at hf0 hf1 hf2 hf3 hf4 hf5
    omega
  dsimp only [m] at hgood_len h6
  omega

/-- Every element in im (gAlt m) is S_3-invariant and vanishes on all non-good pairs (i=0, j=0, or i=j)! -/
theorem gAlt_s3_inv_and_vanish (m : Nat) (hm : 0 < m) (x : BVec m) :
    (∀ i j, i < m → j < m → isGoodPair m i j = false → bGet (gAlt m x) i j = false) ∧
    (∀ t i j, t < 6 → i < m → j < m →
      bGet (gAlt m x) (s3Pair m t i j).1 (s3Pair m t i j).2 = bGet (gAlt m x) i j) := by
  have hsw_inv : gActSwap m (gAlt m x) = gAlt m x := by
    unfold gAlt
    simp only [gActSwap_vxor m hm, gActSwap_invol m hm]
    funext k; simp only [vxor]
    cases x k <;> cases gActSwap m x k <;> cases gActS23 m x k <;>
      cases gActSwap m (gActS23 m x) k <;> cases gActS23 m (gActSwap m x) k <;>
      cases gActSwap m (gActS23 m (gActSwap m x)) k <;> rfl
  have hs23_inv : gActS23 m (gAlt m x) = gAlt m x := by
    unfold gAlt
    simp only [gActS23_vxor m hm, gActS23_invol m hm, gAct_braid m hm, gActSwap_invol m hm]
    funext k; simp only [vxor]
    cases x k <;> cases gActSwap m x k <;> cases gActS23 m x k <;>
      cases gActSwap m (gActS23 m x) k <;> cases gActS23 m (gActSwap m x) k <;>
      cases gActSwap m (gActS23 m (gActSwap m x)) k <;> rfl
  have hpair_sw : ∀ i j, i < m → j < m → bGet (gAlt m x) j i = bGet (gAlt m x) i j := by
    intro i j hi hj
    have h := congrArg (fun g => bGet g i j) hsw_inv
    dsimp only at h
    rw [gActSwap, bGet_bMk hm _ i j hi hj] at h; exact h
  have hpair_s23 : ∀ i j, i < m → j < m →
      bGet (gAlt m x) ((i + m - j) % m) ((m - j) % m) = bGet (gAlt m x) i j := by
    intro i j hi hj
    have h := congrArg (fun g => bGet g i j) hs23_inv
    dsimp only at h
    rw [gActS23, bGet_bMk hm _ i j hi hj] at h; exact h
  have hinv_all : ∀ t i j, t < 6 → i < m → j < m →
      bGet (gAlt m x) (s3Pair m t i j).1 (s3Pair m t i j).2 = bGet (gAlt m x) i j := by
    intro t i j ht hi hj
    match t with
    | 0 => rfl
    | 1 => exact hpair_sw i j hi hj
    | 2 => exact hpair_s23 i j hi hj
    | 3 =>
      dsimp [s3Pair]
      rw [hpair_sw _ _ (Nat.mod_lt _ hm) (Nat.mod_lt _ hm), hpair_s23 i j hi hj]
    | 4 =>
      dsimp [s3Pair]
      rw [hpair_sw _ _ (Nat.mod_lt _ hm) (Nat.mod_lt _ hm),
          hpair_s23 j i hj hi, hpair_sw i j hi hj]
    | 5 =>
      dsimp [s3Pair]
      rw [hpair_s23 j i hj hi, hpair_sw i j hi hj]
    | _ + 6 => omega
  refine ⟨?_, hinv_all⟩
  intro i j hi hj hbad
  have heval : bGet (gAlt m x) i j =
      xor (xor (xor (xor (xor (bGet x i j) (bGet x j i))
           (bGet x ((i + m - j) % m) ((m - j) % m)))
           (bGet x ((j + m - i) % m) ((m - i) % m)))
           (bGet x ((m - j) % m) ((i + m - j) % m)))
           (bGet x ((m - i) % m) ((j + m - i) % m)) := by
    unfold gAlt; simp only [bGet_vxor]
    have hlt1 : (i + m - j) % m < m := Nat.mod_lt _ hm
    have hlt2 : (m - j) % m < m := Nat.mod_lt _ hm
    have hlt3 : (j + m - i) % m < m := Nat.mod_lt _ hm
    have hlt4 : (m - i) % m < m := Nat.mod_lt _ hm
    have e1 : bGet (gActSwap m x) i j = bGet x j i := by rw [gActSwap, bGet_bMk hm _ i j hi hj]
    have e2 : bGet (gActS23 m x) i j = bGet x ((i + m - j) % m) ((m - j) % m) := by rw [gActS23, bGet_bMk hm _ i j hi hj]
    have e3 : bGet (gActSwap m (gActS23 m x)) i j = bGet x ((j + m - i) % m) ((m - i) % m) := by
      rw [gActSwap, bGet_bMk hm _ i j hi hj, gActS23, bGet_bMk hm _ j i hj hi]
    have e4 : bGet (gActS23 m (gActSwap m x)) i j = bGet x ((m - j) % m) ((i + m - j) % m) := by
      rw [gActS23, bGet_bMk hm _ i j hi hj, gActSwap, bGet_bMk hm _ _ _ hlt1 hlt2]
    have e5 : bGet (gActSwap m (gActS23 m (gActSwap m x))) i j = bGet x ((m - i) % m) ((j + m - i) % m) := by
      rw [gActSwap, bGet_bMk hm _ i j hi hj, gActS23, bGet_bMk hm _ j i hj hi,
          gActSwap, bGet_bMk hm _ _ _ hlt3 hlt4]
    rw [e1, e2, e3, e4, e5]
  rw [heval]
  have hcases : i = 0 ∨ j = 0 ∨ i = j := by
    simp only [isGoodPair, Bool.and_eq_false_iff, decide_eq_false_iff_not] at hbad
    omega
  rcases hcases with rfl | rfl | rfl
  · simp [Nat.mod_self, Nat.mod_eq_of_lt hj]
    cases bGet x 0 j <;> cases bGet x j 0 <;> cases bGet x ((m - j) % m) ((m - j) % m) <;> rfl
  · simp [Nat.mod_self, Nat.mod_eq_of_lt hi]
    cases bGet x i 0 <;> cases bGet x 0 i <;> cases bGet x ((m - i) % m) ((m - i) % m) <;> rfl
  · simp [Nat.mod_self]

/-- UPPER BOUND ON cardVec (altIdeal m 0): <= 2 ^ ((m - 1) * (m - 2) / 6)! -/
theorem altIdeal_zero_upper_bound {r : Nat} (hr : 1 ≤ r) :
    cardVec (altIdeal (2 ^ r) 0) ≤ 2 ^ ((2 ^ r - 1) * (2 ^ r - 2) / 6) := by
  let m := 2 ^ r
  have hm_pos : 0 < m := Nat.pow_pos (by omega)
  have him_eq : cardVec (altIdeal m 0) = cardVec (fun g : BVec m => ∃ x : BVec m, gAlt m x = g) := by
    unfold cardVec
    exact countPred_eq_of_bij (allVecs_noDup (m * m)) (fun x _ => mem_allVecs x)
      (allVecs_noDup (m * m)) (fun x _ => mem_allVecs x)
      (P2 m) (P2 m)
      (fun y ⟨f, _, hy⟩ => ⟨P2 m f, by rw [← hy, uAlt, P2_invol m hm_pos]⟩)
      (fun g ⟨x, hg⟩ => ⟨P2 m x, fun _ _ _ _ h => by omega, by unfold uAlt; rw [P2_invol m hm_pos, hg]⟩)
      (fun y _ => P2_invol m hm_pos y)
      (fun g _ => P2_invol m hm_pos g)
  rw [him_eq, ← allMinReps_length hr]
  let reps := allMinReps m
  let restrict : BVec m → Vec reps.length := fun g idx =>
    let k := reps.get idx
    bGet g (k / m) (k % m)
  have hsub : IsSubspace (fun g : BVec m => ∃ x : BVec m, gAlt m x = g) :=
    ⟨⟨vzero, by
        have h := gAlt_vxor m hm_pos vzero vzero
        rw [vxor_self, vxor_self] at h; exact h⟩,
     fun ⟨x1, hx1⟩ ⟨x2, hx2⟩ => ⟨x1 ⊕ᵥ x2, by rw [gAlt_vxor m hm_pos, hx1, hx2]⟩⟩
  have hlin : IsF2Linear restrict := by
    intro g1 g2; funext idx; exact bGet_vxor g1 g2 _ _
  have hrn := rank_nullity_card hsub hlin
  have hker1 : cardVec (fun g : BVec m => (∃ x : BVec m, gAlt m x = g) ∧ restrict g = vzero) = 1 := by
    apply cardVec_eq_one_of_unique ⟨hsub.zero_mem, by funext idx; exact bGet_vzero _ _⟩
    rintro g ⟨⟨x, rfl⟩, hres⟩
    have ⟨hvan, hinv⟩ := gAlt_s3_inv_and_vanish m hm_pos x
    apply bVec_ext hm_pos; intro i j hi hj
    rw [bGet_vzero]
    by_cases hgood : isGoodPair m i j = true
    · obtain ⟨t, ht, hmin, _⟩ := exists_unique_minRep hgood
      rw [← hinv t i j ht hi hj]
      have hpg := s3Pair_good hm_pos hgood (t := t)
      simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hpg
      let p := s3Pair m t i j
      let k0 : Nat := p.1 * m + p.2
      have hk0_lt : k0 < m * m := by
        have hp1 : p.1 < m := hpg.1.1.2
        have hp2 : p.2 < m := hpg.1.2
        have h3 : (p.1 + 1) * m ≤ m * m := Nat.mul_le_mul_right m (by omega)
        rw [Nat.add_mul, Nat.one_mul] at h3; dsimp [k0]; omega
      have hk0_dm : k0 / m = p.1 ∧ k0 % m = p.2 :=
        ⟨by dsimp [k0]; rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left _ _ hm_pos, Nat.div_eq_of_lt hpg.1.2, Nat.zero_add],
         by dsimp [k0]; rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hpg.1.2]⟩
      have hmem : k0 ∈ reps := by
        dsimp [reps, allMinReps]
        rw [List.mem_filter]
        exact ⟨List.mem_range.mpr hk0_lt, by rw [hk0_dm.1, hk0_dm.2]; exact hmin⟩
      obtain ⟨idx, hidx⟩ := List.mem_iff_get.mp hmem
      have h0 := congrFun hres idx
      dsimp only [restrict, vzero] at h0
      rw [hidx, hk0_dm.1, hk0_dm.2] at h0
      exact h0
    · cases hg : isGoodPair m i j
      · exact hvan i j hi hj hg
      · exact False.elim (hgood hg)
  rw [hrn, hker1, Nat.one_mul]
  have hle := cardVec_mono (P := fun v : Vec reps.length => ∃ g, (∃ x, gAlt m x = g) ∧ restrict g = v)
    (Q := fun _ : Vec reps.length => True) (fun _ _ => trivial)
  rw [cardVec_true] at hle
  exact hle

/-! ### Part 6: EXACT FROBENIUS SQUEEZE THEOREM (PROPOSITION 3.7 END-TO-END, ALL k >= 2) -/

/-- PROPOSITION 3.7 (COMPLETE ZERO-GAP END-TO-END FORMALIZATION):
    For EVERY k >= 2 and m = 2^{k-1}:
      (1) cardVec (uAlt (I_m))     = 2 ^ sumDelta (m - 1),
      (2) cardVec (uAlt (I_{m-1})) = 2 ^ (sumDelta (m - 1) + delta (m - 1)),
      (3) cardVec (uAlt (B_m))     = 2 ^ ((m - 1) * (m - 2) / 6). -/
theorem frobenius_squeeze_alt_Im_card (k : Nat) (hk : 2 ≤ k) :
    let m := 2 ^ (k - 1)
    cardVec (altIdeal m m) = 2 ^ sumDelta (m - 1) ∧
    cardVec (altIdeal m (m - 1)) = 2 ^ (sumDelta (m - 1) + delta (m - 1)) ∧
    cardVec (altIdeal m 0) = 2 ^ ((m - 1) * (m - 2) / 6) := by
  intro m
  have hr : 1 ≤ k - 1 := by omega
  have ⟨hIm_lo, hmid_lo, h0_lo⟩ := altIdeal_lower_bounds (r := k - 1) hr
  have h0_hi := altIdeal_zero_upper_bound (r := k - 1) hr
  have ⟨_, hhilb, _⟩ := hilbert_identity_all_k k hk
  change 2 ^ sumDelta (m - 1) ≤ cardVec (altIdeal m m) at hIm_lo
  change cardVec (altIdeal m m) * 2 ^ delta (m - 1) ≤ cardVec (altIdeal m (m - 1)) at hmid_lo
  change cardVec (altIdeal m (m - 1)) * 2 ^ sumDelta (m - 1) ≤ cardVec (altIdeal m 0) at h0_lo
  change cardVec (altIdeal m 0) ≤ 2 ^ ((m - 1) * (m - 2) / 6) at h0_hi
  change 2 * sumDelta (m - 1) + delta (m - 1) = (m - 1) * (m - 2) / 6 at hhilb
  have hC_hi : cardVec (altIdeal m 0) ≤ 2 ^ sumDelta (m - 1) * 2 ^ delta (m - 1) * 2 ^ sumDelta (m - 1) := by
    have hexp : sumDelta (m - 1) + delta (m - 1) + sumDelta (m - 1) = (m - 1) * (m - 2) / 6 := by omega
    conv => rhs; rw [← Nat.pow_add, ← Nat.pow_add, hexp]
    exact h0_hi
  have hB_lo : 2 ^ sumDelta (m - 1) * 2 ^ delta (m - 1) ≤ cardVec (altIdeal m (m - 1)) :=
    Nat.le_trans (Nat.mul_le_mul_right (2 ^ delta (m - 1)) hIm_lo) hmid_lo
  have hC_lo : 2 ^ sumDelta (m - 1) * 2 ^ delta (m - 1) * 2 ^ sumDelta (m - 1) ≤ cardVec (altIdeal m 0) :=
    Nat.le_trans (Nat.mul_le_mul_right (2 ^ sumDelta (m - 1)) hB_lo) h0_lo
  have hC_eq : cardVec (altIdeal m 0) = 2 ^ ((m - 1) * (m - 2) / 6) := by
    have hexp : sumDelta (m - 1) + delta (m - 1) + sumDelta (m - 1) = (m - 1) * (m - 2) / 6 := by omega
    have h1 : 2 ^ sumDelta (m - 1) * 2 ^ delta (m - 1) * 2 ^ sumDelta (m - 1) = 2 ^ ((m - 1) * (m - 2) / 6) := by
      rw [← Nat.pow_add, ← Nat.pow_add, hexp]
    omega
  have hposS : 0 < 2 ^ sumDelta (m - 1) := Nat.pow_pos (by omega)
  have hposD : 0 < 2 ^ delta (m - 1) := Nat.pow_pos (by omega)
  have hB_hi : cardVec (altIdeal m (m - 1)) ≤ 2 ^ sumDelta (m - 1) * 2 ^ delta (m - 1) := by
    have hmul : cardVec (altIdeal m (m - 1)) * 2 ^ sumDelta (m - 1) ≤
        (2 ^ sumDelta (m - 1) * 2 ^ delta (m - 1)) * 2 ^ sumDelta (m - 1) := Nat.le_trans h0_lo hC_hi
    exact Nat.le_of_mul_le_mul_right hmul hposS
  have hB_eq : cardVec (altIdeal m (m - 1)) = 2 ^ (sumDelta (m - 1) + delta (m - 1)) := by
    rw [Nat.pow_add]; omega
  have hA_hi : cardVec (altIdeal m m) ≤ 2 ^ sumDelta (m - 1) := by
    have hmul : cardVec (altIdeal m m) * 2 ^ delta (m - 1) ≤ 2 ^ sumDelta (m - 1) * 2 ^ delta (m - 1) := by
      have : cardVec (altIdeal m (m - 1)) = 2 ^ sumDelta (m - 1) * 2 ^ delta (m - 1) := by
        conv => rhs; rw [← Nat.pow_add]
        exact hB_eq
      omega
    exact Nat.le_of_mul_le_mul_right hmul hposD
  have hA_eq : cardVec (altIdeal m m) = 2 ^ sumDelta (m - 1) := by omega
  exact ⟨hA_eq, hB_eq, hC_eq⟩

end JordanFlag
