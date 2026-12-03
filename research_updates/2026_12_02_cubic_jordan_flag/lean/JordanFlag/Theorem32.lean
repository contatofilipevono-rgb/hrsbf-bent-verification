import JordanFlag.RSCoboundary
import JordanFlag.DimensionFormula

/-!
# End-to-End Assembly of Theorem 3.2(1) & Theorem 3.2(2) (All n = 2^k, k >= 2)

This final module closes ALL formalization bridges and proves Theorem 3.2
completely end-to-end on actual Boolean functions on F_2^{2^k} (`mmFunc`):

1. **Leibniz-Jordan <-> Canonical ANF bijection** (`ljToANF` / `anfToLJ`):
   Establishes an explicit bijection between `(u, q) in Vec m x {isUpperTri m}`
   and canonical degree-<=2 equivariant maps `ab in LamANF m`, proving
   `lamOfANF (ljToANF m u q) = lamLJ ...` and characterizing
   `IsJordanUnitriangular (lamOfANF ab)` via `leibniz_jordan_unitriangular_iff`.

2. **Lemma 3.5 Complete (`short_orbit_redundant_and_linear_surj`)**:
   Uses `lucas_binomial_sum_zero` (`LeibnizBasis.lean`) to prove that on
   `Q_stri`, `rsEq2Short` is automatically redundant once `u_0 = 1`, `rsEq1`, and
   `rsEq2Long` hold, and constructs an explicit bijection with `Vec (m / 2 - 1)`
   yielding exact linear fiber cardinality `2 ^ (m / 2 - 1)`.

3. **Cubic Rank on `Q_stri` (`quad_admissible_card`)**:
   Identifies `rsEq3 (ljToBeta m q)` with `uAlt m q = vzero`, proves
   `uAlt (Q_stri) = altIdeal m m`, counts `cardVec (Q_stri m) = 2 ^ (m * (m - 2) / 4)`,
   and applies `frobenius_squeeze_alt_Im_card` + `rank_nullity_card` to obtain
   exact quadratic kernel cardinality `2 ^ (m * (m - 2) / 4 - sumDelta (m - 1))`.

4. **THEOREM 3.2 COMPLETE (`theorem_3_2_complete`)**:
   For EVERY `k >= 2` (`n = 2^k`, `m = 2^(k-1)`):
   - Every element `p` of `InAJordan k hk` produces a rotation-symmetric **bent**
     Boolean function on `Vec (2 * m)` constant on antidiagonal `A` and equal to
     `vparity(s) ^^ f(0)` on diagonal `D`;
   - Distinct elements of `InAJordan k hk` produce distinct Boolean functions;
   - **Exact cardinality**: `cardVec (InAJordan k hk) = 2 ^ dimAJordan k`,
     where `dimAJordan k = (n^2 + 2n + 14 - 2(-1)^k) / 12`.

Zero `sorry`, zero `native_decide`, zero external dependencies (pure Lean 4 core).
-/

namespace JordanFlag

/-! ### Part 1: Generic Fiber & Coordinate-Support Cardinality Lemmas -/

/-- Constant-fiber counting lemma: if every x satisfying P has exactly C partners y
    satisfying Q x y, then the total count of pairs (x, y) is cardVec P * C. -/
theorem cardVec_fiber_const {a b : Nat} (P : Vec a → Prop) (Q : Vec a → Vec b → Prop) (C : Nat)
    (hC : ∀ x : Vec a, P x → cardVec (fun y : Vec b => Q x y) = C) :
    cardVec (fun p : Vec (a + b) => P (vsplitL p) ∧ Q (vsplitL p) (vsplitR p)) = cardVec P * C := by
  have hfib := sumVec_fiber_card (fun p : Vec (a + b) => P (vsplitL p) ∧ Q (vsplitL p) (vsplitR p)) vsplitL
  have hterm : ∀ x : Vec a,
      (cardVec (fun p : Vec (a + b) => (P (vsplitL p) ∧ Q (vsplitL p) (vsplitR p)) ∧ vsplitL p = x) : Int) =
      (C : Int) * indP (P x) := by
    intro x
    by_cases hx : P x
    · rw [indP_true hx, Int.mul_one]
      have hbij : cardVec (fun p : Vec (a + b) => (P (vsplitL p) ∧ Q (vsplitL p) (vsplitR p)) ∧ vsplitL p = x) =
          cardVec (fun y : Vec b => Q x y) := by
        unfold cardVec
        exact countPred_eq_of_bij
          (P := fun p : Vec (a + b) => (P (vsplitL p) ∧ Q (vsplitL p) (vsplitR p)) ∧ vsplitL p = x)
          (Q := fun y : Vec b => Q x y)
          (allVecs_noDup _) (fun p _ => mem_allVecs p)
          (allVecs_noDup _) (fun y _ => mem_allVecs y)
          vsplitR (vappend x)
          (fun p ⟨⟨_, hQ⟩, hL⟩ => by rw [← hL]; exact hQ)
          (fun y hQ => ⟨⟨by rw [vsplitL_vappend]; exact hx, by rw [vsplitL_vappend, vsplitR_vappend]; exact hQ⟩, vsplitL_vappend x y⟩)
          (fun p ⟨_, hL⟩ => by rw [← hL, vappend_vsplit])
          (fun y _ => vsplitR_vappend x y)
      rw [hbij, hC x hx]
    · rw [indP_false hx, Int.mul_zero]
      have h0 : cardVec (fun p : Vec (a + b) => (P (vsplitL p) ∧ Q (vsplitL p) (vsplitR p)) ∧ vsplitL p = x) = 0 := by
        unfold cardVec
        have hgen : ∀ l : List (Vec (a + b)),
            countPred l (fun p => (P (vsplitL p) ∧ Q (vsplitL p) (vsplitR p)) ∧ vsplitL p = x) = 0 := by
          intro l; induction l with
          | nil => rfl
          | cons p ps ih =>
            rw [countPred_cons, decP_false (fun ⟨⟨hP, _⟩, hL⟩ => hx (hL ▸ hP)), ih]; rfl
        exact hgen _
      rw [h0]; rfl
  have hsum : sumVec (fun x : Vec a => (cardVec (fun p : Vec (a + b) => (P (vsplitL p) ∧ Q (vsplitL p) (vsplitR p)) ∧ vsplitL p = x) : Int)) =
      (C : Int) * (cardVec P : Int) := by
    unfold sumVec
    rw [sumList_congr (fun x _ => hterm x), sumList_const_mul, sumList_indP_eq_countPred]
    rfl
  rw [hsum] at hfib
  have hmul : (cardVec (fun p : Vec (a + b) => P (vsplitL p) ∧ Q (vsplitL p) (vsplitR p)) : Int) =
      ((cardVec P * C : Nat) : Int) := by
    rw [← hfib, Int.mul_comm]; rfl
  exact Int.ofNat.inj hmul

theorem countRange_congr (n : Nat) (f g : Nat → Bool) (h : ∀ i, i < n → f i = g i) :
    countRange n f = countRange n g := by
  induction n with
  | zero => rfl
  | succ n ih =>
    simp only [countRange, ih (fun i hi => h i (by omega)), h n (Nat.lt_succ_self n)]

/-- Cardinality of vectors in Vec N supported on a Boolean mask S : Fin N -> Bool
    is exactly 2 ^ (number of true entries of S)! -/
theorem cardVec_support_subset {N : Nat} (S : Fin N → Bool) :
    cardVec (fun v : Vec N => ∀ i : Fin N, S i = false → v i = false) =
    2 ^ countRange N (fun i => if h : i < N then S ⟨i, h⟩ else false) := by
  induction N with
  | zero =>
    have h1 : cardVec (fun v : Vec 0 => ∀ i : Fin 0, S i = false → v i = false) =
        cardVec (fun _ : Vec 0 => True) := by
      unfold cardVec; apply countPred_congr; intro _ _
      exact ⟨fun _ => trivial, fun _ i => Fin.elim0 i⟩
    rw [h1, cardVec_true]; rfl
  | succ N ih =>
    let S' : Fin N → Bool := fun i => S ⟨i.val, Nat.lt_succ_of_lt i.isLt⟩
    have hsplit : cardVec (fun v : Vec (N + 1) => ∀ i : Fin (N + 1), S i = false → v i = false) =
        cardVec (fun v : Vec (N + 1) =>
          (∀ i : Fin N, S' i = false → vsplitL (a := N) (b := 1) v i = false) ∧
          (S ⟨N, Nat.lt_succ_self N⟩ = false → vsplitR (a := N) (b := 1) v ⟨0, Nat.zero_lt_one⟩ = false)) := by
      unfold cardVec; apply countPred_congr; intro v _
      constructor
      · intro h
        exact ⟨fun i hi => h ⟨i.val, Nat.lt_succ_of_lt i.isLt⟩ hi,
               fun hN => h ⟨N, Nat.lt_succ_self N⟩ hN⟩
      · rintro ⟨hL, hR⟩ i hi
        by_cases hlt : i.val < N
        · exact hL ⟨i.val, hlt⟩ hi
        · have heq : i = ⟨N, Nat.lt_succ_self N⟩ := Fin.ext (by dsimp; omega)
          subst heq; exact hR hi
    rw [hsplit,
        cardVec_prod
          (P := fun u : Vec N => ∀ i : Fin N, S' i = false → u i = false)
          (Q := fun w : Vec 1 => S ⟨N, Nat.lt_succ_self N⟩ = false → w ⟨0, Nat.zero_lt_one⟩ = false),
        ih S']
    have hcnt : countRange (N + 1) (fun i => if h : i < N + 1 then S ⟨i, h⟩ else false) =
        countRange N (fun i => if h : i < N then S' ⟨i, h⟩ else false) +
        (if S ⟨N, Nat.lt_succ_self N⟩ then 1 else 0) := by
      simp only [countRange, dif_pos (Nat.lt_succ_self N)]
      congr 1
      exact countRange_congr N _ _ (fun k hk => by rw [dif_pos (Nat.lt_succ_of_lt hk), dif_pos hk])
    rw [hcnt, Nat.pow_add]
    congr 1
    cases hSN : S ⟨N, Nat.lt_succ_self N⟩
    · simp only [Bool.false_eq_true, ↓reduceIte, Nat.pow_zero]
      apply cardVec_eq_one_of_unique (show (True → (vzero : Vec 1) ⟨0, Nat.zero_lt_one⟩ = false) from fun _ => rfl)
      intro w hw; funext j; rcases j with ⟨j, hj⟩
      match j with | 0 => exact hw trivial | _ + 1 => omega
    · simp only [↓reduceIte, Nat.pow_one]
      have htrue : cardVec (fun w : Vec 1 => true = false → w ⟨0, Nat.zero_lt_one⟩ = false) =
          cardVec (fun _ : Vec 1 => True) := by
        unfold cardVec; apply countPred_congr; intro _ _
        exact ⟨fun _ => trivial, fun _ h => Bool.noConfusion h⟩
      rw [htrue, cardVec_true]

/-! ### Part 2: 1D Pascal Transform P1 and Leibniz-Jordan <-> ANF Bijection -/

/-- 1D Pascal involution on Vec m: (P1 m u)_i = xor_{a < m} C(a, i) * u_a. -/
def P1 (m : Nat) (u : Vec m) : Vec m :=
  fun i => xorRange m (fun a => if ha : a < m then polyPow a i.val && u ⟨a, ha⟩ else false)

theorem P1_vxor (m : Nat) (u v : Vec m) : P1 m (u ⊕ᵥ v) = P1 m u ⊕ᵥ P1 m v := by
  funext i; simp only [P1, vxor, ← xorRange_xor]
  apply xorRange_congr; intro a ha; rw [dif_pos ha, dif_pos ha, dif_pos ha]
  cases polyPow a i.val <;> cases u ⟨a, ha⟩ <;> cases v ⟨a, ha⟩ <;> rfl

theorem P1_invol (m : Nat) (u : Vec m) : P1 m (P1 m u) = u := by
  funext c; simp only [P1]
  have h1 : xorRange m (fun i => if hi : i < m then polyPow i c.val && xorRange m (fun a => if ha : a < m then polyPow a i && u ⟨a, ha⟩ else false) else false) =
      xorRange m (fun a => if ha : a < m then xorRange m (fun i => polyPow a i && polyPow i c.val) && u ⟨a, ha⟩ else false) := by
    have hinner : xorRange m (fun i => if hi : i < m then polyPow i c.val && xorRange m (fun a => if ha : a < m then polyPow a i && u ⟨a, ha⟩ else false) else false) =
        xorRange m (fun i => xorRange m (fun a => if ha : a < m then (polyPow a i && polyPow i c.val) && u ⟨a, ha⟩ else false)) := by
      apply xorRange_congr; intro i hi; rw [dif_pos hi, xorRange_and_left]
      apply xorRange_congr; intro a ha; rw [dif_pos ha, dif_pos ha]
      cases polyPow i c.val <;> cases polyPow a i <;> cases u ⟨a, ha⟩ <;> rfl
    rw [hinner, xorRange_swap]
    apply xorRange_congr; intro a ha; rw [dif_pos ha, xorRange_and_right]
    apply xorRange_congr; intro i _; rw [dif_pos ha]
  rw [h1]
  have hcol : xorRange m (fun a => if ha : a < m then xorRange m (fun i => polyPow a i && polyPow i c.val) && u ⟨a, ha⟩ else false) =
      xorRange m (fun a => if a = c.val then u c else false) := by
    apply xorRange_congr; intro a ha; rw [dif_pos ha, polyPow_pascal_inv ha c.isLt]
    by_cases h : a = c.val
    · subst h; simp
    · simp [h]
  rw [hcol, xorRange_single m c.val c.isLt]

theorem vparity_eq_xorRange {L : Nat} (v : Vec L) :
    vparity v = xorRange L (fun k => if h : k < L then v ⟨k, h⟩ else false) := by
  rw [vparity_eq_xorPrefix]
  have hgen : ∀ n : Nat, xorPrefix v n = xorRange n (fun k => if h : k < L then v ⟨k, h⟩ else false) := by
    intro n; induction n with | zero => rfl | succ n ih => rw [xorPrefix, xorRange, ih]
  exact hgen L

theorem xorRange_polyPow_eq_decide_zero {m a : Nat} (hm : 0 < m) (ha : a < m) :
    xorRange m (fun i => polyPow a i) = decide (a = 0) := by
  have h := polyPow_pascal_inv ha hm
  have hcongr : xorRange m (fun i => polyPow a i) = xorRange m (fun i => polyPow a i && polyPow i 0) := by
    apply xorRange_congr; intro i _; rw [polyPow_zero_right, Bool.and_true]
  rw [hcongr, h]

theorem vparity_P1 {m : Nat} (hm : 0 < m) (u : Vec m) : vparity (P1 m u) = u ⟨0, hm⟩ := by
  rw [vparity_eq_xorRange]
  have h1 : xorRange m (fun i => if hi : i < m then P1 m u ⟨i, hi⟩ else false) =
      xorRange m (fun a => if ha : a < m then xorRange m (fun i => polyPow a i) && u ⟨a, ha⟩ else false) := by
    have hinner : xorRange m (fun i => if hi : i < m then P1 m u ⟨i, hi⟩ else false) =
        xorRange m (fun i => xorRange m (fun a => if ha : a < m then polyPow a i && u ⟨a, ha⟩ else false)) := by
      apply xorRange_congr; intro i hi; rw [dif_pos hi]; rfl
    rw [hinner, xorRange_swap]
    apply xorRange_congr; intro a ha; rw [dif_pos ha, xorRange_and_right]
    apply xorRange_congr; intro i _; rw [dif_pos ha]
  rw [h1]
  have h2 : xorRange m (fun a => if ha : a < m then xorRange m (fun i => polyPow a i) && u ⟨a, ha⟩ else false) =
      xorRange m (fun a => if a = 0 then u ⟨0, hm⟩ else false) := by
    apply xorRange_congr; intro a ha; rw [dif_pos ha, xorRange_polyPow_eq_decide_zero hm ha]
    by_cases ha0 : a = 0
    · subst ha0; simp
    · simp [ha0]
  rw [h2, xorRange_single m 0 hm]

/-- Diagonal linear shift contributed by quadratic Leibniz terms E_{a,b}(t)_0:
    diagQuad m q i = xor_{a < b < m} q_{a,b} * C(a, i) * C(b, i). -/
def diagQuad (m : Nat) (q : BVec m) : Vec m :=
  fun i => xorRange m (fun a => xorRange m (fun b =>
    if a < b then bGet q a b && polyPow a i.val && polyPow b i.val else false))

/-- Convert Leibniz-Jordan coordinates (u, q) to canonical ANF coordinates (alpha, beta). -/
def ljToAlpha (m : Nat) (u : Vec m) (q : BVec m) : Vec m :=
  P1 m u ⊕ᵥ diagQuad m q

def ljToBeta (m : Nat) (q : BVec m) : BVec m :=
  bMk (fun i j => if i < j then xor (bGet (P2 m q) i j) (bGet (P2 m q) j i) else false)

def ljToANF (m : Nat) (u : Vec m) (q : BVec m) : LamANF m :=
  vappend (ljToAlpha m u q) (ljToBeta m q)

/-- Inverse maps from canonical ANF coordinates (alpha, beta) back to Leibniz-Jordan (u, q). -/
def anfToQuad (m : Nat) (beta : BVec m) : BVec m :=
  bMk (fun a b => if a < b then bGet (P2 m (beta ⊕ᵥ gActSwap m beta)) a b else false)

def anfToLin (m : Nat) (alpha : Vec m) (beta : BVec m) : Vec m :=
  P1 m (alpha ⊕ᵥ diagQuad m (anfToQuad m beta))

theorem isUpperTri_ljToBeta (m : Nat) (hm : 0 < m) (q : BVec m) : isUpperTri m (ljToBeta m q) := by
  intro i j hi hj hnot; rw [ljToBeta, bGet_bMk hm _ i j hi hj, if_neg hnot]

theorem isUpperTri_anfToQuad (m : Nat) (hm : 0 < m) (beta : BVec m) : isUpperTri m (anfToQuad m beta) := by
  intro a b ha hb hnot; rw [anfToQuad, bGet_bMk hm _ a b ha hb, if_neg hnot]

theorem P2_gActSwap_comm (m : Nat) (hm : 0 < m) (f : BVec m) :
    P2 m (gActSwap m f) = gActSwap m (P2 m f) := by
  apply bVec_ext hm; intro i j hi hj
  conv => rhs; rw [gActSwap, bGet_bMk hm _ i j hi hj, P2, bGet_bMk hm _ j i hj hi]
  rw [P2, bGet_bMk hm _ i j hi hj]
  rw [xorRange_swap]; apply xorRange_congr; intro a ha
  apply xorRange_congr; intro b hb
  rw [gActSwap, bGet_bMk hm _ b a hb ha]
  cases polyPow a j <;> cases polyPow b i <;> cases bGet f a b <;> rfl

theorem ljToBeta_plus_swap (m : Nat) (hm : 0 < m) (q : BVec m) :
    ljToBeta m q ⊕ᵥ gActSwap m (ljToBeta m q) = P2 m q ⊕ᵥ gActSwap m (P2 m q) := by
  apply bVec_ext hm; intro i j hi hj
  rw [bGet_vxor, bGet_vxor, gActSwap, bGet_bMk hm _ i j hi hj, gActSwap, bGet_bMk hm _ i j hi hj,
      ljToBeta, bGet_bMk hm _ i j hi hj, bGet_bMk hm _ j i hj hi]
  by_cases hij : i < j
  · rw [if_pos hij, if_neg (by omega), Bool.xor_false]
  · by_cases hji : j < i
    · rw [if_neg hij, if_pos hji, Bool.false_xor, Bool.xor_comm]
    · have heq : i = j := by omega
      subst heq; rw [if_neg hij, Bool.xor_self, Bool.xor_self]

theorem anfToQuad_ljToBeta (m : Nat) (hm : 0 < m) (q : BVec m) (hq : isUpperTri m q) :
    anfToQuad m (ljToBeta m q) = q := by
  apply bVec_ext hm; intro a b ha hb
  rw [anfToQuad, bGet_bMk hm _ a b ha hb, ljToBeta_plus_swap m hm q,
      P2_vxor m hm, P2_invol m hm, P2_gActSwap_comm m hm, P2_invol m hm]
  by_cases hab : a < b
  · rw [if_pos hab, bGet_vxor, gActSwap, bGet_bMk hm _ a b ha hb, hq b a hb ha (by omega), Bool.xor_false]
  · rw [if_neg hab, hq a b ha hb hab]

theorem ljToBeta_anfToQuad (m : Nat) (hm : 0 < m) (beta : BVec m) (hbeta : isUpperTri m beta) :
    ljToBeta m (anfToQuad m beta) = beta := by
  have hsym : anfToQuad m beta ⊕ᵥ gActSwap m (anfToQuad m beta) = P2 m (beta ⊕ᵥ gActSwap m beta) := by
    apply bVec_ext hm; intro a b ha hb
    rw [bGet_vxor, gActSwap, bGet_bMk hm _ a b ha hb, anfToQuad, bGet_bMk hm _ a b ha hb, bGet_bMk hm _ b a hb ha]
    have hself_sym : gActSwap m (P2 m (beta ⊕ᵥ gActSwap m beta)) = P2 m (beta ⊕ᵥ gActSwap m beta) := by
      rw [← P2_gActSwap_comm m hm, gActSwap_vxor m hm, gActSwap_invol m hm, vxor_comm]
    have hba : bGet (P2 m (beta ⊕ᵥ gActSwap m beta)) b a = bGet (P2 m (beta ⊕ᵥ gActSwap m beta)) a b := by
      have htmp := congrArg (fun f => bGet f a b) hself_sym
      dsimp only at htmp
      rw [gActSwap, bGet_bMk hm _ a b ha hb] at htmp; exact htmp
    by_cases hab : a < b
    · rw [if_pos hab, if_neg (by omega), Bool.xor_false]
    · by_cases hba_lt : b < a
      · rw [if_neg hab, if_pos hba_lt, Bool.false_xor, hba]
      · have heq : a = b := by omega
        subst heq; rw [if_neg hab, Bool.xor_self]
        -- Diagonal entry of P2(beta xor swap beta) vanishes because polyPow a i * polyPow a j is symmetric in (i,j)!
        rw [P2, bGet_bMk hm _ a a ha ha]
        have hdiag : xorRange m (fun i => xorRange m (fun j => polyPow i a && polyPow j a && bGet (beta ⊕ᵥ gActSwap m beta) i j)) = false := by
          have hpair : ∀ i j : Nat, i < m → j < m →
              bGet (beta ⊕ᵥ gActSwap m beta) i j =
              xor (if i < j then bGet beta i j else false) (if j < i then bGet beta j i else false) := by
            intro i j hi hj
            rw [bGet_vxor, gActSwap, bGet_bMk hm _ i j hi hj]
            by_cases hij : i < j
            · rw [if_pos hij, if_neg (by omega), hbeta j i hj hi (by omega), Bool.xor_false]
            · by_cases hji : j < i
              · rw [if_neg hij, if_pos hji, hbeta i j hi hj hij, Bool.false_xor]
              · have : i = j := by omega
                subst this; rw [if_neg hij, Bool.xor_self, Bool.xor_self]
          have hsplit : xorRange m (fun i => xorRange m (fun j => polyPow i a && polyPow j a && bGet (beta ⊕ᵥ gActSwap m beta) i j)) =
              xor (xorRange m (fun i => xorRange m (fun j => polyPow i a && polyPow j a && (if i < j then bGet beta i j else false))))
                  (xorRange m (fun i => xorRange m (fun j => polyPow i a && polyPow j a && (if j < i then bGet beta j i else false)))) := by
            rw [← xorRange_xor]; apply xorRange_congr; intro i hi
            rw [← xorRange_xor]; apply xorRange_congr; intro j hj
            rw [hpair i j hi hj]
            cases polyPow i a && polyPow j a <;> cases (if i < j then bGet beta i j else false) <;>
              cases (if j < i then bGet beta j i else false) <;> rfl
          rw [hsplit]
          have hswap : xorRange m (fun i => xorRange m (fun j => polyPow i a && polyPow j a && (if j < i then bGet beta j i else false))) =
              xorRange m (fun i => xorRange m (fun j => polyPow i a && polyPow j a && (if i < j then bGet beta i j else false))) := by
            rw [xorRange_swap]; apply xorRange_congr; intro i _; apply xorRange_congr; intro j _
            rw [Bool.and_comm (polyPow j a) (polyPow i a)]
          rw [hswap, Bool.xor_self]
        exact hdiag.symm
  have hp2_sym : P2 m (anfToQuad m beta) ⊕ᵥ gActSwap m (P2 m (anfToQuad m beta)) = beta ⊕ᵥ gActSwap m beta := by
    rw [← P2_gActSwap_comm m hm, ← P2_vxor m hm, hsym, P2_invol m hm]
  apply bVec_ext hm; intro i j hi hj
  rw [ljToBeta, bGet_bMk hm _ i j hi hj]
  by_cases hij : i < j
  · rw [if_pos hij]
    have hget := congrArg (fun f => bGet f i j) hp2_sym
    dsimp only at hget
    rw [bGet_vxor, bGet_vxor, gActSwap, bGet_bMk hm _ i j hi hj, gActSwap, bGet_bMk hm _ i j hi hj,
        hbeta j i hj hi (by omega), Bool.xor_false] at hget
    exact hget
  · rw [if_neg hij, hbeta i j hi hj hij]

theorem anfToLin_ljToAlpha (m : Nat) (hm : 0 < m) (u : Vec m) (q : BVec m) (hq : isUpperTri m q) :
    anfToLin m (ljToAlpha m u q) (ljToBeta m q) = u := by
  unfold anfToLin ljToAlpha
  rw [anfToQuad_ljToBeta m hm q hq, vxor_assoc, vxor_self, vxor_zero_right, P1_invol]

theorem ljToAlpha_anfToLin (m : Nat) (alpha : Vec m) (beta : BVec m) :
    ljToAlpha m (anfToLin m alpha beta) (anfToQuad m beta) = alpha := by
  unfold ljToAlpha anfToLin
  rw [P1_invol, vxor_assoc, vxor_self, vxor_zero_right]

/-- Exact evaluation bridge: `lamOfANF (ljToANF m u q) = lamLJ ...` for every upper-triangular q! -/
theorem lamOfANF_ljToANF {m : Nat} (hm : 0 < m) (u : Vec m) (q : BVec m) (hq : isUpperTri m q) :
    lamOfANF (ljToANF m u q) =
    lamLJ (fun a => if ha : a < m then u ⟨a, ha⟩ else false) (fun a b => bGet q a b) := by
  -- First prove coordinate 0 equality for all t in Vec m!
  have h0 : ∀ t : Vec m,
      evalLam0 (ljToANF m u q) t =
      lamLJ (fun a => if ha : a < m then u ⟨a, ha⟩ else false) (fun a b => bGet q a b) t ⟨0, hm⟩ := by
    intro t
    have hNa0 : ∀ a : Nat, a < m →
        Npow a t ⟨0, hm⟩ = xorRange m (fun i => if hi : i < m then polyPow a i && t ⟨i, hi⟩ else false) := by
      intro a ha
      rw [Npow_apply_binomial a t ⟨0, hm⟩]
      have hext : ∀ k : Nat, a + 1 ≤ k → k ≤ m →
          xorRange (a + 1) (fun j => polyPow a j && t ⟨(0 + j) % m, Nat.mod_lt _ hm⟩) =
          xorRange k (fun i => if hi : i < m then polyPow a i && t ⟨i, hi⟩ else false) := by
        intro k hlo hhi; induction k with
        | zero => omega
        | succ k ihk =>
          by_cases hbase : a + 1 = k + 1
          · rw [← hbase]; apply xorRange_congr; intro j hj
            have hjm : j < m := by omega
            rw [dif_pos hjm]
            congr 1; congr 1; apply Fin.ext; dsimp; rw [Nat.zero_add, Nat.mod_eq_of_lt hjm]
          · conv => rhs; rw [xorRange]
            rw [← ihk (by omega) (by omega), dif_pos (by omega),
                polyPow_gt (by omega : a < k), Bool.false_and, Bool.xor_false]
      exact hext m (by omega) (Nat.le_refl m)
    -- Linear part of lamLJ at coord 0 equals xor_i (P1 m u)_i * t_i!
    have hlin_eq : xorRange m (fun a => (if (if ha : a < m then u ⟨a, ha⟩ else false) then Npow a t else vzero) ⟨0, hm⟩) =
        xorRange m (fun i => if hi : i < m then P1 m u ⟨i, hi⟩ && t ⟨i, hi⟩ else false) := by
      have hL : xorRange m (fun a => (if (if ha : a < m then u ⟨a, ha⟩ else false) then Npow a t else vzero) ⟨0, hm⟩) =
          xorRange m (fun a => xorRange m (fun i => if ha : a < m then (if hi : i < m then polyPow a i && u ⟨a, ha⟩ && t ⟨i, hi⟩ else false) else false)) := by
        apply xorRange_congr; intro a ha; rw [dif_pos ha]
        by_cases hu : u ⟨a, ha⟩ = true
        · rw [if_pos hu, hNa0 a ha]; apply xorRange_congr; intro i hi
          rw [dif_pos hi, dif_pos ha, dif_pos hi, hu, Bool.and_true]
        · have huf : u ⟨a, ha⟩ = false := by cases h' : u ⟨a, ha⟩ <;> simp_all
          rw [if_neg hu]
          symm; rw [xorRange_congr m _ (fun _ => false) (fun i hi => by
            rw [dif_pos ha, dif_pos hi, huf, Bool.and_false, Bool.false_and]), xorRange_false]; rfl
      rw [hL, xorRange_swap]
      apply xorRange_congr; intro i hi; rw [dif_pos hi, P1, xorRange_and_right]
      apply xorRange_congr; intro a ha; rw [dif_pos ha, dif_pos ha, dif_pos hi]
    -- Quadratic part of lamLJ at coord 0 equals xor_i diagQuad_i * t_i ^^ xor_{i < j} ljToBeta_{i,j} * t_i * t_j!
    have hquad_eq : xorRange m (fun a => xorRange m (fun b =>
          (if a < b && bGet q a b then E_ab a b t else vzero) ⟨0, hm⟩)) =
        xor (xorRange m (fun i => if hi : i < m then diagQuad m q ⟨i, hi⟩ && t ⟨i, hi⟩ else false))
            (xorRange m (fun i => xorRange m (fun j => if h : i < j ∧ j < m then bGet (ljToBeta m q) i j && t ⟨i, Nat.lt_trans h.1 h.2⟩ && t ⟨j, h.2⟩ else false))) := by
      -- For each (a, b) with a < b, expand E_ab a b t 0 = (N^a t 0) && (N^b t 0)!
      have hEab : ∀ a b : Nat, a < m → b < m →
          (if a < b && bGet q a b then E_ab a b t else vzero) ⟨0, hm⟩ =
          xorRange m (fun i => xorRange m (fun j =>
            if hi : i < m then if hj : j < m then
              (if a < b then bGet q a b && polyPow a i && polyPow b j else false) && t ⟨i, hi⟩ && t ⟨j, hj⟩
            else false else false)) := by
        intro a b ha hb
        by_cases hcond : a < b && bGet q a b
        · simp only [hcond, ↓reduceIte, E_ab, vmul]
          rw [hNa0 a ha, hNa0 b hb]
          have h1 : (a < b) ∧ bGet q a b = true := by
            simp only [Bool.and_eq_true, decide_eq_true_eq] at hcond; exact hcond
          rw [xorRange_and_right]
          apply xorRange_congr; intro i hi
          rw [dif_pos hi, xorRange_and_left]
          apply xorRange_congr; intro j hj
          rw [dif_pos hi, dif_pos hj, dif_pos hj, if_pos h1.1, h1.2, Bool.true_and]
          cases polyPow a i <;> cases polyPow b j <;> cases t ⟨i, hi⟩ <;> cases t ⟨j, hj⟩ <;> rfl
        · rw [if_neg hcond]; symm
          rw [xorRange_congr m _ (fun _ => false) (fun i hi => by
            rw [xorRange_congr m _ (fun _ => false) (fun j hj => by
              rw [dif_pos hi, dif_pos hj]
              by_cases hab : a < b
              · have hqf : bGet q a b = false := by
                  cases hq' : bGet q a b
                  · rfl
                  · exfalso; apply hcond; simp [hab, hq']
                rw [if_pos hab, hqf]; rfl
              · rw [if_neg hab]; rfl), xorRange_false]), xorRange_false]; rfl
      -- Sum over (a, b) and swap sums with (i, j)!
      have htot : xorRange m (fun a => xorRange m (fun b => (if a < b && bGet q a b then E_ab a b t else vzero) ⟨0, hm⟩)) =
          xorRange m (fun i => xorRange m (fun j =>
            if hi : i < m then if hj : j < m then
              bGet (P2 m q) i j && t ⟨i, hi⟩ && t ⟨j, hj⟩
            else false else false)) := by
        have hstep1 : xorRange m (fun a => xorRange m (fun b => (if a < b && bGet q a b then E_ab a b t else vzero) ⟨0, hm⟩)) =
            xorRange m (fun a => xorRange m (fun b => xorRange m (fun i => xorRange m (fun j =>
              if hi : i < m then if hj : j < m then
                (if a < b then bGet q a b && polyPow a i && polyPow b j else false) && t ⟨i, hi⟩ && t ⟨j, hj⟩
              else false else false)))) := by
          apply xorRange_congr; intro a ha; apply xorRange_congr; intro b hb; exact hEab a b ha hb
        rw [hstep1]
        have hsw : xorRange m (fun a => xorRange m (fun b => xorRange m (fun i => xorRange m (fun j =>
              if hi : i < m then if hj : j < m then
                (if a < b then bGet q a b && polyPow a i && polyPow b j else false) && t ⟨i, hi⟩ && t ⟨j, hj⟩
              else false else false)))) =
            xorRange m (fun i => xorRange m (fun j => xorRange m (fun a => xorRange m (fun b =>
              if hi : i < m then if hj : j < m then
                (if a < b then bGet q a b && polyPow a i && polyPow b j else false) && t ⟨i, hi⟩ && t ⟨j, hj⟩
              else false else false)))) := by
          rw [xorRange_congr m _ _ (fun a _ => xorRange_swap m m _)]
          rw [xorRange_swap]
          apply xorRange_congr; intro i _
          rw [xorRange_congr m _ _ (fun a _ => xorRange_swap m m _)]
          rw [xorRange_swap]
        rw [hsw]
        apply xorRange_congr; intro i hi; apply xorRange_congr; intro j hj
        rw [dif_pos hi, dif_pos hj, P2, bGet_bMk hm _ i j hi hj, xorRange_and_right, xorRange_and_right]
        apply xorRange_congr; intro a ha
        rw [xorRange_and_right, xorRange_and_right]
        apply xorRange_congr; intro b hb
        rw [dif_pos hi, dif_pos hj]
        by_cases hab : a < b
        · rw [if_pos hab]
          cases polyPow a i <;> cases polyPow b j <;> cases bGet q a b <;> cases t ⟨i, hi⟩ <;> cases t ⟨j, hj⟩ <;> rfl
        · rw [if_neg hab, hq a b ha hb hab]; simp
      rw [htot]
      -- Split (i, j) into i = j (gives diagQuad!), i < j, and j < i (combine i < j and j < i into ljToBeta)!
      have hsplit3 : xorRange m (fun i => xorRange m (fun j => if hi : i < m then if hj : j < m then bGet (P2 m q) i j && t ⟨i, hi⟩ && t ⟨j, hj⟩ else false else false)) =
          xor (xorRange m (fun i => if hi : i < m then bGet (P2 m q) i i && t ⟨i, hi⟩ else false))
              (xor (xorRange m (fun i => xorRange m (fun j => if h : i < j ∧ j < m then bGet (P2 m q) i j && t ⟨i, Nat.lt_trans h.1 h.2⟩ && t ⟨j, h.2⟩ else false)))
                   (xorRange m (fun i => xorRange m (fun j => if h : j < i ∧ i < m then bGet (P2 m q) i j && t ⟨i, h.2⟩ && t ⟨j, Nat.lt_trans h.1 h.2⟩ else false)))) := by
        have hdiag_eq : xorRange m (fun i => if hi : i < m then bGet (P2 m q) i i && t ⟨i, hi⟩ else false) =
            xorRange m (fun i => xorRange m (fun j => if hi : i < m then if j = i then bGet (P2 m q) i i && t ⟨i, hi⟩ && t ⟨i, hi⟩ else false else false)) := by
          apply xorRange_congr; intro i hi; rw [dif_pos hi]
          have h1 : xorRange m (fun j => if hi : i < m then if j = i then bGet (P2 m q) i i && t ⟨i, hi⟩ && t ⟨i, hi⟩ else false else false) =
              xorRange m (fun j => if j = i then bGet (P2 m q) i i && t ⟨i, hi⟩ && t ⟨i, hi⟩ else false) :=
            xorRange_congr m _ _ (fun j _ => by rw [dif_pos hi])
          rw [h1, xorRange_single m i hi]
          cases bGet (P2 m q) i i <;> cases t ⟨i, hi⟩ <;> rfl
        rw [hdiag_eq, ← xorRange_xor, ← xorRange_xor]
        apply xorRange_congr; intro i hi
        rw [← xorRange_xor, ← xorRange_xor]
        apply xorRange_congr; intro j hj
        rw [dif_pos hi, dif_pos hj, dif_pos hi]
        by_cases heq : j = i
        · subst heq; rw [if_pos rfl, dif_neg (by omega), Bool.xor_false, Bool.xor_false]
        · by_cases hij : i < j
          · rw [if_neg heq, dif_pos ⟨hij, hj⟩, dif_neg (by omega), Bool.false_xor, Bool.xor_false]
          · have hji : j < i := by omega
            rw [if_neg heq, dif_neg (by omega), dif_pos ⟨hji, hi⟩, Bool.false_xor, Bool.false_xor]
      rw [hsplit3]
      congr 1
      · apply xorRange_congr; intro i hi; rw [dif_pos hi, dif_pos hi]
        congr 1; rw [P2, bGet_bMk hm _ i i hi hi, diagQuad]
        apply xorRange_congr; intro a ha; apply xorRange_congr; intro b hb
        by_cases hab : a < b
        · rw [if_pos hab]
          cases polyPow a i <;> cases polyPow b i <;> cases bGet q a b <;> rfl
        · rw [if_neg hab, hq a b ha hb hab]; simp
      · have hsw_ji : xorRange m (fun i => xorRange m (fun j => if h : j < i ∧ i < m then bGet (P2 m q) i j && t ⟨i, h.2⟩ && t ⟨j, Nat.lt_trans h.1 h.2⟩ else false)) =
            xorRange m (fun i => xorRange m (fun j => if h : i < j ∧ j < m then bGet (P2 m q) j i && t ⟨j, h.2⟩ && t ⟨i, Nat.lt_trans h.1 h.2⟩ else false)) :=
          xorRange_swap m m _
        rw [hsw_ji, ← xorRange_xor]; apply xorRange_congr; intro i hi
        rw [← xorRange_xor]; apply xorRange_congr; intro j hj
        by_cases hij : i < j
        · rw [dif_pos ⟨hij, hj⟩, dif_pos ⟨hij, hj⟩, dif_pos ⟨hij, hj⟩, ljToBeta, bGet_bMk hm _ i j hi hj, if_pos hij]
          cases bGet (P2 m q) i j <;> cases bGet (P2 m q) j i <;> cases t ⟨i, hi⟩ <;> cases t ⟨j, hj⟩ <;> rfl
        · rw [dif_neg (fun h => hij h.1), dif_neg (fun h => hij h.1), dif_neg (fun h => hij h.1)]; rfl
    -- Combine linear and quadratic parts!
    have hlin_split : xorRange m (fun a => if ha : a < m then (P1 m u ⊕ᵥ diagQuad m q) ⟨a, ha⟩ && t ⟨a, ha⟩ else false) =
        xor (xorRange m (fun a => if ha : a < m then P1 m u ⟨a, ha⟩ && t ⟨a, ha⟩ else false))
            (xorRange m (fun a => if ha : a < m then diagQuad m q ⟨a, ha⟩ && t ⟨a, ha⟩ else false)) := by
      rw [← xorRange_xor]; apply xorRange_congr; intro a ha; rw [dif_pos ha, dif_pos ha, dif_pos ha]; simp only [vxor]
      cases P1 m u ⟨a, ha⟩ <;> cases diagQuad m q ⟨a, ha⟩ <;> cases t ⟨a, ha⟩ <;> rfl
    simp only [evalLam0, ljToANF, vsplitL_vappend, vsplitR_vappend, ljToAlpha, lamLJ]
    rw [hlin_split]
    simp only [vxor, vone, vxorRange_apply]
    rw [hlin_eq, hquad_eq]
    generalize xorRange m (fun i => if hi : i < m then P1 m u ⟨i, hi⟩ && t ⟨i, hi⟩ else false) = x1
    generalize xorRange m (fun i => if hi : i < m then diagQuad m q ⟨i, hi⟩ && t ⟨i, hi⟩ else false) = x2
    generalize xorRange m (fun i => xorRange m (fun j => if h : i < j ∧ j < m then bGet (ljToBeta m q) i j && t ⟨i, Nat.lt_trans h.1 h.2⟩ && t ⟨j, h.2⟩ else false)) = x3
    cases x1 <;> cases x2 <;> cases x3 <;> rfl
  -- Lift coordinate 0 to ALL coordinates i via rotPow equivariance of lamLJ!
  have hlj_rot : ∀ (t : Vec m),
      lamLJ (fun a => if ha : a < m then u ⟨a, ha⟩ else false) (fun a b => bGet q a b) (rot t) =
      rot (lamLJ (fun a => if ha : a < m then u ⟨a, ha⟩ else false) (fun a b => bGet q a b) t) := by
    intro t
    have hrot_vxorR : ∀ (n : Nat) (f : Nat → Vec m), rot (vxorRange n f) = vxorRange n (fun k => rot (f k)) := by
      intro n f; induction n with
      | zero => funext i; rfl
      | succ n ih => simp only [vxorRange, rot_vxor, ih]
    unfold lamLJ
    rw [rot_vxor, rot_vxor, hrot_vxorR, hrot_vxorR]
    have hv1 : rot (vone : Vec m) = vone := by funext i; rfl
    have hrot_Npow : ∀ a (v : Vec m), Npow a (rot v) = rot (Npow a v) := by
      intro a; induction a with
      | zero => intro _; rfl
      | succ a iha => intro v; simp only [Npow, N, rot_vxor, iha]
    have hA : vxorRange m (fun a => if (if ha : a < m then u ⟨a, ha⟩ else false) then Npow a (rot t) else vzero) =
        vxorRange m (fun a => rot (if (if ha : a < m then u ⟨a, ha⟩ else false) then Npow a t else vzero)) := by
      funext i; simp only [vxorRange_apply]; apply xorRange_congr; intro a _
      by_cases hu : (if ha : a < m then u ⟨a, ha⟩ else false) = true
      · simp only [hu, ↓reduceIte, hrot_Npow]
      · simp only [hu, ↓reduceIte]; rfl
    have hB : vxorRange m (fun a => vxorRange m (fun b => if a < b && bGet q a b then E_ab a b (rot t) else vzero)) =
        vxorRange m (fun a => rot (vxorRange m (fun b => if a < b && bGet q a b then E_ab a b t else vzero))) := by
      funext i; simp only [vxorRange_apply]; apply xorRange_congr; intro a _
      rw [hrot_vxorR]; simp only [vxorRange_apply]; apply xorRange_congr; intro b _
      by_cases hab : (a < b && bGet q a b) = true
      · simp only [hab, ↓reduceIte, E_ab, rot_vmul, hrot_Npow]
      · simp only [hab, ↓reduceIte]; rfl
    rw [hv1, hA, hB]
  have hlj_rotPow : ∀ (k : Nat) (t : Vec m),
      lamLJ (fun a => if ha : a < m then u ⟨a, ha⟩ else false) (fun a b => bGet q a b) (rotPow k t) =
      rotPow k (lamLJ (fun a => if ha : a < m then u ⟨a, ha⟩ else false) (fun a b => bGet q a b) t) := by
    intro k; induction k with
    | zero => intro _; rfl
    | succ k ih => intro t; simp only [rotPow, hlj_rot, ih]
  funext t i
  simp only [lamOfANF]
  rw [h0 (rotPow i.val t), hlj_rotPow i.val t, rotPow_apply]
  congr 1; apply Fin.ext; dsimp; rw [Nat.zero_add, Nat.mod_eq_of_lt i.isLt]

/-- Exact characterization of Jordan unitriangularity on canonical ANF coordinates (Lemma 3.4)! -/
theorem isJordanUnitriangular_lamOfANF_iff {r : Nat} (ab : LamANF (2 ^ r)) (hcan : isCanonLam (2 ^ r) ab) :
    let m := 2 ^ r
    IsJordanUnitriangular (lamOfANF ab) ↔
    anfToLin m (vsplitL ab) (vsplitR ab) ⟨0, Nat.pow_pos (by omega)⟩ = true ∧
    inIdeal m m (anfToQuad m (vsplitR ab)) := by
  intro m
  have hm_pos : 0 < m := Nat.pow_pos (by omega)
  let u := anfToLin m (vsplitL ab) (vsplitR ab)
  let q := anfToQuad m (vsplitR ab)
  have hq_tri : isUpperTri m q := isUpperTri_anfToQuad m hm_pos (vsplitR ab)
  have hab_eq : ab = ljToANF m u q := by
    rw [← vappend_vsplit ab, ljToANF, ljToAlpha_anfToLin, ljToBeta_anfToQuad m hm_pos (vsplitR ab) hcan]
  rw [hab_eq, lamOfANF_ljToANF hm_pos u q hq_tri]
  have hlj := leibniz_jordan_unitriangular_iff r (lin := fun a => if ha : a < m then u ⟨a, ha⟩ else false) (quad := fun a b => bGet q a b)
  dsimp only at hlj
  rw [hlj, dif_pos hm_pos]
  rw [ljToANF, vsplitL_vappend, vsplitR_vappend, anfToLin_ljToAlpha m hm_pos u q hq_tri, anfToQuad_ljToBeta m hm_pos q hq_tri]
  constructor
  · rintro ⟨hu0, hq0⟩
    refine ⟨hu0, fun a b ha hb hsum => ?_⟩
    by_cases hab : a < b
    · exact hq0 a b hab hb hsum
    · exact hq_tri a b ha hb hab
  · rintro ⟨hu0, hI⟩
    exact ⟨hu0, fun a b hab hb hsum => hI a b (by omega) hb hsum⟩

/-! ### Part 3: Lemma 3.5 Complete (Short-Orbit Redundancy & Exact Linear Fiber 2^(m/2 - 1)) -/

/-- Strictly upper-triangular ideal Q_stri = {q in BVec m : isUpperTri m q /\ inIdeal m m q}. -/
def Q_stri (m : Nat) (q : BVec m) : Prop :=
  isUpperTri m q ∧ inIdeal m m q

theorem vparity_diagQuad_zero {r : Nat} (q : BVec (2 ^ r)) (hq : Q_stri (2 ^ r) q) :
    vparity (diagQuad (2 ^ r) q) = false := by
  let m := 2 ^ r
  rw [vparity_eq_xorRange]
  have h1 : xorRange m (fun i => if hi : i < m then diagQuad m q ⟨i, hi⟩ else false) =
      xorRange m (fun a => xorRange m (fun b =>
        if a < b then bGet q a b && xorRange m (fun i => polyPow a i && polyPow b i) else false)) := by
    have hinner : xorRange m (fun i => if hi : i < m then diagQuad m q ⟨i, hi⟩ else false) =
        xorRange m (fun i => xorRange m (fun a => xorRange m (fun b =>
          if a < b then bGet q a b && polyPow a i && polyPow b i else false))) := by
      apply xorRange_congr; intro i hi; rw [dif_pos hi]; rfl
    rw [hinner, xorRange_swap]
    apply xorRange_congr; intro a _
    rw [xorRange_swap]
    apply xorRange_congr; intro b _
    by_cases hab : a < b
    · simp only [hab, ↓reduceIte, xorRange_and_left]
      apply xorRange_congr; intro i _
      cases bGet q a b <;> cases polyPow a i <;> cases polyPow b i <;> rfl
    · simp only [hab, ↓reduceIte, xorRange_false]
  rw [h1]
  rw [xorRange_congr m _ (fun _ => false) (fun a ha => by
    rw [xorRange_congr m _ (fun _ => false) (fun b hb => by
      by_cases hab : a < b
      · rw [if_pos hab]
        by_cases hsum : m ≤ a + b
        · rw [lucas_binomial_sum_zero r a b ha hb hsum, Bool.and_false]
        · rw [hq.2 a b ha hb (by omega), Bool.false_and]
      · rw [if_neg hab]), xorRange_false]), xorRange_false]

theorem xor_ljToBeta_row0_zero {r : Nat} (q : BVec (2 ^ r)) (hq : Q_stri (2 ^ r) q) :
    xorRange (2 ^ r) (fun d => if 0 < d then bGet (ljToBeta (2 ^ r) q) 0 d else false) = false := by
  let m := 2 ^ r
  have hm_pos : 0 < m := Nat.pow_pos (by omega)
  have h1 : xorRange m (fun d => if 0 < d then bGet (ljToBeta m q) 0 d else false) =
      xorRange m (fun a => xorRange m (fun b =>
        bGet q a b && xor (xorRange m (fun d => if 0 < d then polyPow b d else false))
                          (xorRange m (fun d => if 0 < d then polyPow a d else false)))) := by
    have hinner : xorRange m (fun d => if 0 < d then bGet (ljToBeta m q) 0 d else false) =
        xorRange m (fun d => xorRange m (fun a => xorRange m (fun b =>
          if 0 < d then bGet q a b && xor (polyPow b d) (polyPow a d) else false))) := by
      apply xorRange_congr; intro d hd
      by_cases hd0 : 0 < d
      · rw [if_pos hd0, ljToBeta, bGet_bMk hm_pos _ 0 d hm_pos hd, if_pos hd0,
            P2, bGet_bMk hm_pos _ 0 d hm_pos hd, bGet_bMk hm_pos _ d 0 hd hm_pos, ← xorRange_xor]
        apply xorRange_congr; intro a _
        rw [← xorRange_xor]; apply xorRange_congr; intro b _
        rw [if_pos hd0, polyPow_zero_right, polyPow_zero_right]
        cases polyPow b d <;> cases polyPow a d <;> cases bGet q a b <;> rfl
      · rw [if_neg hd0]; symm
        rw [xorRange_congr m _ (fun _ => false) (fun a _ => by
          rw [xorRange_congr m _ (fun _ => false) (fun b _ => by rw [if_neg hd0]), xorRange_false]), xorRange_false]
    rw [hinner, xorRange_swap]
    apply xorRange_congr; intro a _
    rw [xorRange_swap]
    apply xorRange_congr; intro b _
    rw [← xorRange_xor, xorRange_and_left]
    apply xorRange_congr; intro d _
    by_cases hd0 : 0 < d
    · rw [if_pos hd0, if_pos hd0, if_pos hd0]
    · rw [if_neg hd0, if_neg hd0, if_neg hd0, Bool.xor_false, Bool.and_false]
  rw [h1]
  -- For any a with 0 < a < m: xorRange m (fun d => if 0 < d then polyPow a d else false) = true!
  have hsum_pos : ∀ c : Nat, 0 < c → c < m →
      xorRange m (fun d => if 0 < d then polyPow c d else false) = true := by
    intro c hc0 hcm
    have htot := xorRange_polyPow_eq_decide_zero hm_pos hcm
    have hsplit : xorRange m (fun d => polyPow c d) =
        xor (polyPow c 0) (xorRange m (fun d => if 0 < d then polyPow c d else false)) := by
      have h0 : xorRange m (fun d => if d = 0 then polyPow c 0 else false) = polyPow c 0 :=
        xorRange_single m 0 hm_pos (polyPow c 0)
      rw [← h0, ← xorRange_xor]; apply xorRange_congr; intro d _
      by_cases hd0 : d = 0
      · subst hd0; simp
      · have hpos : 0 < d := by omega
        simp [hd0, hpos]
    rw [hsplit, polyPow_zero_right, decide_eq_false (by omega : c ≠ 0)] at htot
    cases h : xorRange m (fun d => if 0 < d then polyPow c d else false) <;> simp_all
  rw [xorRange_congr m _ (fun _ => false) (fun a ha => by
    rw [xorRange_congr m _ (fun _ => false) (fun b hb => by
      by_cases hsum : m ≤ a + b
      · have ha0 : 0 < a := by omega
        have hb0 : 0 < b := by omega
        rw [hsum_pos b hb0 hb, hsum_pos a ha0 ha, Bool.xor_self, Bool.and_false]
      · rw [hq.2 a b ha hb (by omega), Bool.false_and]), xorRange_false]), xorRange_false]

/-- LEMMA 3.5 COMPLETE (ALL k >= 2, m = 2^{k-1}):
    Fix ANY q in Q_stri m and beta = ljToBeta m q. Then:
      (1) Short-orbit redundancy: whenever (anfToLin m alpha beta) 0 = true, rsEq1,
          and rsEq2Long hold, rsEq2Short holds AUTOMATICALLY!
      (2) Exact linear fiber cardinality: the number of alpha in Vec m satisfying
          (anfToLin m alpha beta) 0 = true /\ rsEq1 /\ rsEq2Long /\ rsEq2Short
          is EXACTLY 2 ^ (m / 2 - 1)! -/
theorem short_orbit_redundant_and_linear_surj {r : Nat} (hr : 1 ≤ r)
    (q : BVec (2 ^ r)) (hq : Q_stri (2 ^ r) q) :
    let m := 2 ^ r
    let hm : 2 ≤ m := two_le_pow hr
    let beta := ljToBeta m q
    (∀ alpha : Vec m,
      anfToLin m alpha beta ⟨0, by omega⟩ = true →
      rsEq1 (by omega) (vappend alpha beta) →
      rsEq2Long (vappend alpha beta) →
      rsEq2Short hm (vappend alpha beta)) ∧
    cardVec (fun alpha : Vec m =>
      anfToLin m alpha beta ⟨0, by omega⟩ = true ∧
      rsEq1 (by omega) (vappend alpha beta) ∧
      rsEq2Long (vappend alpha beta) ∧
      rsEq2Short hm (vappend alpha beta)) = 2 ^ (m / 2 - 1) := by
  intro m hm beta
  have hm_pos : 0 < m := by omega
  have hm_even : m % 2 = 0 := by
    have : r = (r - 1) + 1 := by omega
    dsimp [m]; rw [this, Nat.pow_succ]; omega
  -- Helper: partition xorRange m g into g 0 ^^ g (m/2) ^^ xor_{1<=d<m/2} (g d ^^ g (m - d))!
  have hpart_m : ∀ g : Nat → Bool,
      xorRange m g = xor (xor (g 0) (g (m / 2)))
        (xorRange (m / 2 - 1) (fun di => xor (g (di + 1)) (g (m - (di + 1))))) := by
    intro g
    have hsplit1 : ∀ n : Nat, xorRange (n + 1) g = xor (g 0) (xorRange n (fun j => g (j + 1))) := by
      intro n; induction n with | zero => simp [xorRange] | succ n ih => rw [xorRange, ih, xorRange, Bool.xor_assoc]
    have hsplit_add : ∀ a b : Nat, xorRange (a + b) g = xor (xorRange a g) (xorRange b (fun j => g (a + j))) := by
      intro a b; induction b with | zero => simp [xorRange] | succ b ih => rw [← Nat.add_assoc, xorRange, ih, xorRange, Bool.xor_assoc]
    have hm_eq : m = m / 2 + m / 2 := by omega
    have hm_eq1 : m / 2 = (m / 2 - 1) + 1 := by omega
    conv => lhs; rw [hm_eq, hsplit_add (m / 2) (m / 2)]
    have hL : xorRange (m / 2) g = xor (g 0) (xorRange (m / 2 - 1) (fun di => g (di + 1))) := by
      conv => lhs; rw [hm_eq1]
      exact hsplit1 (m / 2 - 1)
    have hR : xorRange (m / 2) (fun j => g (m / 2 + j)) =
        xor (g (m / 2)) (xorRange (m / 2 - 1) (fun di => g (m - (di + 1)))) := by
      have hstep : ∀ n : Nat, xorRange (n + 1) (fun j => g (m / 2 + j)) =
          xor (g (m / 2)) (xorRange n (fun j => g (m / 2 + 1 + j))) := by
        intro n; induction n with
        | zero => simp [xorRange]
        | succ n ih => rw [xorRange, ih, xorRange, Bool.xor_assoc]; congr 1; congr 1; congr 1; omega
      conv => lhs; arg 1; rw [hm_eq1]
      rw [hstep (m / 2 - 1)]
      congr 1; rw [← xorRange_rev (m / 2 - 1)]
      apply xorRange_congr; intro di hdi; congr 1; omega
    rw [hL, hR, xorRange_xor]
    generalize g 0 = x0; generalize g (m / 2) = x1
    generalize xorRange (m / 2 - 1) (fun di => g (di + 1)) = x2
    generalize xorRange (m / 2 - 1) (fun di => g (m - (di + 1))) = x3
    cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> rfl
  -- Key identity: anfToLin m alpha beta 0 = vparity alpha!
  have hlin0_eq : ∀ alpha : Vec m, anfToLin m alpha beta ⟨0, hm_pos⟩ = vparity alpha := by
    intro alpha
    unfold anfToLin
    rw [← vparity_P1 hm_pos (P1 m (alpha ⊕ᵥ diagQuad m (anfToQuad m beta))), P1_invol,
        anfToQuad_ljToBeta m hm_pos q hq.1]
    unfold vparity; rw [vdot_vxor_right]
    change xor (vparity alpha) (vparity (diagQuad m q)) = vparity alpha
    rw [vparity_diagQuad_zero q hq, Bool.xor_false]
  -- Key identity: vparity alpha ^^ (row0 beta sum = false) = alpha 0 ^^ (alpha(m/2) ^^ beta_{0,m/2}) ^^ xor_{1<=d<m/2} eq2Long(d)!
  have hsum_alpha : ∀ alpha : Vec m,
      vparity alpha =
      xor (xor (alpha ⟨0, hm_pos⟩) (xor (alpha ⟨m / 2, by omega⟩) (bGet beta 0 (m / 2))))
          (xorRange (m / 2 - 1) (fun di =>
            if hd : di < m / 2 - 1 then
              xor (xor (alpha ⟨di + 1, by omega⟩) (alpha ⟨m - (di + 1), by omega⟩))
                  (xor (bGet beta 0 (di + 1)) (bGet beta 0 (m - (di + 1))))
            else false)) := by
    intro alpha
    have hbeta0 : xorRange m (fun d => if 0 < d then bGet beta 0 d else false) = false :=
      xor_ljToBeta_row0_zero q hq
    let g (d : Nat) : Bool :=
      xor (if hd : d < m then alpha ⟨d, hd⟩ else false) (if 0 < d then bGet beta 0 d else false)
    have hvp_g : vparity alpha = xorRange m g := by
      rw [vparity_eq_xorRange, ← Bool.xor_false (xorRange m (fun k => if h : k < m then alpha ⟨k, h⟩ else false))]
      conv => lhs; arg 2; rw [← hbeta0]
      rw [← xorRange_xor]
    rw [hvp_g, hpart_m g]
    have hg0 : g 0 = alpha ⟨0, hm_pos⟩ := by dsimp [g]; rw [dif_pos hm_pos, Bool.xor_false]
    have hgh : g (m / 2) = xor (alpha ⟨m / 2, by omega⟩) (bGet beta 0 (m / 2)) := by
      dsimp [g]; rw [dif_pos (by omega), if_pos (by omega)]
    rw [hg0, hgh]; congr 1
    apply xorRange_congr; intro di hd; rw [dif_pos hd]
    dsimp only [g]
    rw [dif_pos (by omega), dif_pos (by omega), if_pos (by omega), if_pos (by omega)]
    cases alpha ⟨di + 1, by omega⟩ <;> cases alpha ⟨m - (di + 1), by omega⟩ <;>
      cases bGet beta 0 (di + 1) <;> cases bGet beta 0 (m - (di + 1)) <;> rfl
  constructor
  · -- Part (1): Short-orbit redundancy!
    intro alpha hlin0 h1 h2L
    rw [hlin0_eq alpha, hsum_alpha alpha] at hlin0
    simp only [rsEq1, vsplitL_vappend] at h1
    have hzL : xorRange (m / 2 - 1) (fun di =>
        if hd : di < m / 2 - 1 then
          xor (xor (alpha ⟨di + 1, by omega⟩) (alpha ⟨m - (di + 1), by omega⟩))
              (xor (bGet beta 0 (di + 1)) (bGet beta 0 (m - (di + 1))))
        else false) = false := by
      rw [xorRange_congr _ _ (fun _ => false) (fun di hd => by
        rw [dif_pos hd]
        have h := h2L (di + 1) (by omega) (by omega)
        simp only [vsplitL_vappend, vsplitR_vappend] at h; exact h), xorRange_false]
    rw [h1, hzL, Bool.xor_false] at hlin0
    unfold rsEq2Short; simp only [vsplitL_vappend, vsplitR_vappend]
    cases h : xor (alpha ⟨m / 2, by omega⟩) (bGet beta 0 (m / 2)) <;> rw [h] at hlin0 <;> first | rfl | exact Bool.noConfusion hlin0
  · -- Part (2): Exact bijection with Vec (m / 2 - 1)!
    let fwd (alpha : Vec m) : Vec (m / 2 - 1) := fun di => alpha ⟨di.val + 1, by have := di.isLt; omega⟩
    let bwd (v : Vec (m / 2 - 1)) : Vec m := fun k =>
      if hk0 : k.val = 0 then true
      else if h1 : k.val < m / 2 then v ⟨k.val - 1, by omega⟩
      else if hkh : k.val = m / 2 then bGet beta 0 (m / 2)
      else xor (v ⟨m - k.val - 1, by have := k.isLt; omega⟩) (xor (bGet beta 0 (m - k.val)) (bGet beta 0 k.val))
    have hbij : cardVec (fun alpha : Vec m =>
          anfToLin m alpha beta ⟨0, hm_pos⟩ = true ∧
          rsEq1 hm_pos (vappend alpha beta) ∧
          rsEq2Long (vappend alpha beta) ∧
          rsEq2Short hm (vappend alpha beta)) =
        cardVec (fun _ : Vec (m / 2 - 1) => True) := by
      unfold cardVec
      exact countPred_eq_of_bij
        (P := fun alpha : Vec m =>
          anfToLin m alpha beta ⟨0, hm_pos⟩ = true ∧
          rsEq1 hm_pos (vappend alpha beta) ∧
          rsEq2Long (vappend alpha beta) ∧
          rsEq2Short hm (vappend alpha beta))
        (Q := fun _ : Vec (m / 2 - 1) => True)
        (allVecs_noDup _) (fun x _ => mem_allVecs x)
        (allVecs_noDup _) (fun y _ => mem_allVecs y)
        fwd bwd
        (fun _ _ => trivial)
        (fun v _ => by
          have h1 : rsEq1 hm_pos (vappend (bwd v) beta) := by
            simp only [rsEq1, vsplitL_vappend, bwd]; rfl
          have h2S : rsEq2Short hm (vappend (bwd v) beta) := by
            simp only [rsEq2Short, vsplitL_vappend, vsplitR_vappend, bwd,
                       dif_neg (show ¬ m / 2 = 0 by omega), dif_neg (show ¬ m / 2 < m / 2 by omega),
                       ↓reduceDIte, Bool.xor_self]
          have h2L : rsEq2Long (vappend (bwd v) beta) := by
            intro d hd1 hd2
            simp only [vsplitL_vappend, vsplitR_vappend, bwd]
            rw [dif_neg (by omega), dif_pos hd2,
                dif_neg (by omega), dif_neg (by omega), dif_neg (by omega)]
            have hsub : m - (m - d) = d := by omega
            have hfin : (⟨m - (m - d) - 1, by omega⟩ : Fin (m / 2 - 1)) = ⟨d - 1, by omega⟩ := Fin.ext (by dsimp; omega)
            rw [hfin, hsub]
            cases v ⟨d - 1, by omega⟩ <;> cases bGet beta 0 d <;> cases bGet beta 0 (m - d) <;> rfl
          have hlin0 : anfToLin m (bwd v) beta ⟨0, hm_pos⟩ = true := by
            rw [hlin0_eq, hsum_alpha]
            have h1' : bwd v ⟨0, hm_pos⟩ = true := by simp only [rsEq1, vsplitL_vappend] at h1; exact h1
            have h2S' : xor (bwd v ⟨m / 2, by omega⟩) (bGet beta 0 (m / 2)) = false := by
              simp only [rsEq2Short, vsplitL_vappend, vsplitR_vappend] at h2S; exact h2S
            have hzL : xorRange (m / 2 - 1) (fun di =>
                if hd : di < m / 2 - 1 then
                  xor (xor (bwd v ⟨di + 1, by omega⟩) (bwd v ⟨m - (di + 1), by omega⟩))
                      (xor (bGet beta 0 (di + 1)) (bGet beta 0 (m - (di + 1))))
                else false) = false := by
              rw [xorRange_congr _ _ (fun _ => false) (fun di hd => by
                rw [dif_pos hd]
                have h := h2L (di + 1) (by omega) (by omega)
                simp only [vsplitL_vappend, vsplitR_vappend] at h; exact h), xorRange_false]
            rw [h1', h2S', hzL]; rfl
          exact ⟨hlin0, h1, h2L, h2S⟩)
        (fun alpha ⟨_, h1, h2L, h2S⟩ => by
          funext k; dsimp only [bwd, fwd]
          by_cases hk0 : k.val = 0
          · rw [dif_pos hk0]
            have hfin : k = ⟨0, hm_pos⟩ := Fin.ext hk0
            rw [hfin]; simp only [rsEq1, vsplitL_vappend] at h1; exact h1.symm
          · rw [dif_neg hk0]
            by_cases hlt : k.val < m / 2
            · rw [dif_pos hlt]; congr 1; apply Fin.ext; dsimp; omega
            · rw [dif_neg hlt]
              by_cases hkh : k.val = m / 2
              · rw [dif_pos hkh]
                have hfin : k = ⟨m / 2, by omega⟩ := Fin.ext hkh
                rw [hfin]; simp only [rsEq2Short, vsplitL_vappend, vsplitR_vappend] at h2S
                cases hA : alpha ⟨m / 2, by omega⟩ <;> cases hB : bGet beta 0 (m / 2) <;>
                  rw [hA, hB] at h2S <;> first | rfl | exact Bool.noConfusion h2S
              · rw [dif_neg hkh]
                have hd1 : 1 ≤ m - k.val := by omega
                have hd2 : m - k.val < m / 2 := by omega
                have hL := h2L (m - k.val) hd1 hd2
                simp only [vsplitL_vappend, vsplitR_vappend] at hL
                have hfin1 : (⟨m - k.val - 1 + 1, by omega⟩ : Fin m) = ⟨m - k.val, by omega⟩ := Fin.ext (by dsimp; omega)
                have hfin2 : (⟨m - (m - k.val), by omega⟩ : Fin m) = k := Fin.ext (by dsimp; omega)
                rw [hfin1]; rw [hfin2, show m - (m - k.val) = k.val by omega] at hL
                cases hA : alpha ⟨m - k.val, by omega⟩ <;> cases hB : alpha k <;>
                  cases hC : bGet beta 0 (m - k.val) <;> cases hD : bGet beta 0 k.val <;>
                  rw [hA, hB, hC, hD] at hL <;> first | rfl | exact Bool.noConfusion hL)
        (fun v _ => by
          funext di; dsimp only [fwd, bwd]
          rw [dif_neg (by omega), dif_pos (by have := di.isLt; omega)]
          simp only [Nat.add_sub_cancel])
    rw [hbij, cardVec_true]

/-! ### Part 4: Cubic Rank Identification on Q_stri (`quad_admissible_card`) -/

/-- Row-by-row count of strictly upper-triangular pairs in I_m. -/
def sumRowsQ (m : Nat) : Nat → Nat
  | 0 => 0
  | a + 1 => sumRowsQ m a + countRange m (fun b => decide (a < b ∧ m ≤ a + b))

/-- Exact cardinality of Q_stri(m) = {q : isUpperTri m q /\ inIdeal m m q} is 2 ^ (m * (m - 2) / 4)! -/
theorem cardVec_Q_stri {r : Nat} (hr : 1 ≤ r) :
    let m := 2 ^ r
    cardVec (Q_stri m) = 2 ^ (m * (m - 2) / 4) := by
  intro m
  have hm : 2 ≤ m := two_le_pow hr
  have hm_pos : 0 < m := by omega
  have hm_even : m % 2 = 0 := by
    have : r = (r - 1) + 1 := by omega
    dsimp [m]; rw [this, Nat.pow_succ]; omega
  let S : Fin (m * m) → Bool := fun k => decide (k.val / m < k.val % m ∧ m ≤ k.val / m + k.val % m)
  have hcongr : cardVec (Q_stri m) = cardVec (fun v : Vec (m * m) => ∀ i : Fin (m * m), S i = false → v i = false) := by
    unfold cardVec; apply countPred_congr; intro q _
    constructor
    · intro ⟨htri, hid⟩ k hk
      have ha : k.val / m < m := Nat.div_lt_of_lt_mul k.isLt
      have hb : k.val % m < m := Nat.mod_lt k.val hm_pos
      have hidx : bIdx (k.val / m) (k.val % m) ha hb = k := by
        apply Fin.ext; dsimp [bIdx]; have := Nat.div_add_mod k.val m; rw [Nat.mul_comm] at this; exact this
      have hget_eq : q k = bGet q (k.val / m) (k.val % m) := by
        rw [bGet, dif_pos ⟨ha, hb⟩, hidx]
      rw [hget_eq]
      dsimp only [S] at hk
      by_cases hab : k.val / m < k.val % m
      · have hsum : k.val / m + k.val % m < m := by
          apply Classical.byContradiction; intro hge
          have : decide (k.val / m < k.val % m ∧ m ≤ k.val / m + k.val % m) = true :=
            decide_eq_true ⟨hab, by omega⟩
          rw [this] at hk; exact Bool.noConfusion hk
        exact hid (k.val / m) (k.val % m) ha hb hsum
      · exact htri (k.val / m) (k.val % m) ha hb hab
    · intro hS
      refine ⟨fun a b ha hb hnot => ?_, fun a b ha hb hsum => ?_⟩
      · rw [bGet, dif_pos ⟨ha, hb⟩]
        apply hS (bIdx a b ha hb)
        dsimp only [S, bIdx]
        have h1 : (a * m + b) / m = a := by rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left _ _ hm_pos, Nat.div_eq_of_lt hb, Nat.zero_add]
        have h2 : (a * m + b) % m = b := by rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hb]
        rw [h1, h2]; exact decide_eq_false (fun h => hnot h.1)
      · rw [bGet, dif_pos ⟨ha, hb⟩]
        apply hS (bIdx a b ha hb)
        dsimp only [S, bIdx]
        have h1 : (a * m + b) / m = a := by rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left _ _ hm_pos, Nat.div_eq_of_lt hb, Nat.zero_add]
        have h2 : (a * m + b) % m = b := by rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hb]
        rw [h1, h2]; exact decide_eq_false (fun h => by omega)
  rw [hcongr, cardVec_support_subset]
  congr 1
  -- Count pairs (a, b) in [0..m-1]^2 with a < b and m <= a + b: equals m * (m - 2) / 4!
  have hrow_sum : ∀ A : Nat, A ≤ m →
      countRange (A * m) (fun k => if hk : k < m * m then S ⟨k, hk⟩ else false) =
      countRange A (fun _ => false) + sumRowsQ m A := by
    intro A hA; induction A with
    | zero => rw [Nat.zero_mul]; rfl
    | succ A ihA =>
      have hcount_add : ∀ x y (f : Nat → Bool), countRange (x + y) f = countRange x f + countRange y (fun j => f (x + j)) := by
        intro x y f; induction y with
        | zero => simp [countRange]
        | succ y ihy => rw [← Nat.add_assoc, countRange, countRange, ihy, Nat.add_assoc]
      rw [Nat.add_mul, Nat.one_mul, hcount_add (A * m) m, ihA (by omega)]
      simp only [countRange, sumRowsQ, Bool.false_eq_true, ↓reduceIte, Nat.add_zero]
      rw [Nat.add_assoc]
      apply congrArg (countRange A (fun _ => false) + ·)
      apply congrArg (sumRowsQ m A + ·)
      exact countRange_congr m _ _ (fun n hn => by
        have hlt : A * m + n < m * m := by
          have h1 : (A + 1) * m ≤ m * m := Nat.mul_le_mul_right m hA
          rw [Nat.add_mul, Nat.one_mul] at h1; omega
        rw [dif_pos hlt]; dsimp only [S]
        have h1 : (A * m + n) / m = A := by rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left _ _ hm_pos, Nat.div_eq_of_lt hn, Nat.zero_add]
        have h2 : (A * m + n) % m = n := by rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hn]
        rw [h1, h2])
  -- Evaluate each row count explicitly:
  -- For a < m/2: count = a; for m/2 <= a < m: count = m - 1 - a!
  have hrow_val : ∀ a : Nat, a < m →
      countRange m (fun b => decide (a < b ∧ m ≤ a + b)) =
      if a < m / 2 then a else m - 1 - a := by
    intro a ha
    have hcnt_ge : ∀ N lo : Nat, lo ≤ N → countRange N (fun b => decide (lo ≤ b)) = N - lo := by
      intro N; induction N with
      | zero =>
        intro lo hlo
        have hlo0 : lo = 0 := by omega
        subst hlo0; rfl
      | succ N ihN =>
        intro lo hlo
        simp only [countRange]
        by_cases hlt : lo ≤ N
        · rw [ihN lo hlt]; simp [hlt]; omega
        · have heq : lo = N + 1 := by omega
          have h0 : countRange N (fun b => decide (lo ≤ b)) = 0 := by
            have hgen : ∀ k : Nat, k < lo → countRange k (fun b => decide (lo ≤ b)) = 0 := by
              intro k hk; induction k with
              | zero => rfl
              | succ k ihk => simp only [countRange, ihk (by omega), decide_eq_false (show ¬ lo ≤ k by omega), Bool.false_eq_true, ↓reduceIte, Nat.add_zero]
            exact hgen N (by omega)
          rw [h0]; simp [hlt]; omega
    by_cases hlt : a < m / 2
    · rw [if_pos hlt]
      have hcongr' := countRange_congr m (fun b => decide (a < b ∧ m ≤ a + b)) (fun b => decide (m - a ≤ b)) (fun k _ => by
        dsimp only
        have hiff : (a < k ∧ m ≤ a + k) ↔ m - a ≤ k := by omega
        by_cases h : m - a ≤ k
        · rw [decide_eq_true h, decide_eq_true (hiff.mpr h)]
        · rw [decide_eq_false h, decide_eq_false (fun h' => h (hiff.mp h'))])
      rw [hcongr', hcnt_ge m (m - a) (by omega)]; omega
    · rw [if_neg hlt]
      have hcongr' := countRange_congr m (fun b => decide (a < b ∧ m ≤ a + b)) (fun b => decide (a + 1 ≤ b)) (fun k _ => by
        dsimp only
        have hiff : (a < k ∧ m ≤ a + k) ↔ a + 1 ≤ k := by omega
        by_cases h : a + 1 ≤ k
        · rw [decide_eq_true h, decide_eq_true (hiff.mpr h)]
        · rw [decide_eq_false h, decide_eq_false (fun h' => h (hiff.mp h'))])
      rw [hcongr', hcnt_ge m (a + 1) (by omega)]; omega
  -- Clean exact formula for sumRowsQ m A for all A <= m:
  -- 2 * sumRowsQ m A = A * (A - 1) for A <= m/2, and symmetric past m/2!
  have hsum_2 : ∀ A : Nat, A ≤ m →
      2 * sumRowsQ m A =
      if A ≤ m / 2 then A * (A - 1)
      else (m / 2) * (m / 2 - 1) + ((m / 2 - 1) + (m - A)) * (A - m / 2) := by
    intro A hA; induction A with
    | zero => simp [sumRowsQ]
    | succ A ihA =>
      simp only [sumRowsQ, Nat.mul_add]
      rw [ihA (by omega), hrow_val A (by omega)]
      by_cases h1 : A + 1 ≤ m / 2
      · rw [if_pos (show A ≤ m / 2 by omega), if_pos (show A < m / 2 by omega), if_pos h1, Nat.add_sub_cancel]
        cases A with | zero => rfl | succ A' =>
          simp only [Nat.add_sub_cancel, Nat.add_mul, Nat.mul_add]; omega
      · rw [if_neg h1]
        by_cases h2 : A = m / 2
        · subst h2
          rw [if_pos (Nat.le_refl _), if_neg (by omega)]
          have hsub1 : m / 2 + 1 - m / 2 = 1 := by omega
          have hsub2 : m - (m / 2 + 1) = m / 2 - 1 := by omega
          have hsub3 : m - 1 - m / 2 = m / 2 - 1 := by omega
          rw [hsub1, hsub2, hsub3]; omega
        · rw [if_neg (show ¬ A ≤ m / 2 by omega), if_neg (show ¬ A < m / 2 by omega), Nat.add_assoc]
          congr 1
          let d := A - m / 2
          have hd_def : A - m / 2 = d := rfl
          have hd_eq : A + 1 - m / 2 = d + 1 := by omega
          have hge1 : 1 ≤ m / 2 - 1 + (m - A) := by omega
          have hle_d : d ≤ (m / 2 - 1 + (m - A)) * d := by
            have := Nat.mul_le_mul_right d hge1; rwa [Nat.one_mul] at this
          have hcur : 2 * (m - 1 - A) + d = m / 2 - 1 + (m - A) - 1 := by dsimp [d]; omega
          rw [hd_def, hd_eq, Nat.mul_add, Nat.mul_one]
          have hsub_eq : m / 2 - 1 + (m - (A + 1)) = (m / 2 - 1 + (m - A)) - 1 := by omega
          rw [hsub_eq, Nat.sub_mul, Nat.one_mul]; omega
  have hzero_cnt : countRange m (fun _ => false) = 0 := by
    have hgen : ∀ n : Nat, countRange n (fun _ => false) = 0 := by
      intro n; induction n with | zero => rfl | succ n ih => simp [countRange, ih]
    exact hgen m
  rw [hrow_sum m (Nat.le_refl m), hzero_cnt, Nat.zero_add]
  have h2m := hsum_2 m (Nat.le_refl m)
  rw [if_neg (show ¬ m ≤ m / 2 by omega)] at h2m
  have hsubm : m - m = 0 := Nat.sub_self m
  have hsubh : m - m / 2 = m / 2 := by omega
  rw [hsubm, Nat.add_zero, hsubh] at h2m
  have h4eq : 4 * (sumRowsQ m m) = m * (m - 2) := by
    let h := m / 2
    have hm_eq : m = 2 * h := by omega
    have hh1 : 1 ≤ h := by omega
    have h2m' : 2 * sumRowsQ m m = 2 * (h * (h - 1)) := by
      have : (h - 1) * h = h * (h - 1) := Nat.mul_comm _ _
      dsimp [h] at this ⊢; omega
    have hmul4 : 4 * (h * (h - 1)) = (2 * h) * (2 * h - 2) := by
      obtain ⟨k, hk⟩ : ∃ k, h = k + 1 := ⟨h - 1, by omega⟩
      rw [hk, show 2 * (k + 1) - 2 = 2 * k by omega, show k + 1 - 1 = k by omega]
      have h4 : (2 * k) * (2 * k) = 4 * (k * k) := by rw [Nat.mul_assoc, Nat.mul_left_comm k 2 k, ← Nat.mul_assoc]
      rw [Nat.mul_add, Nat.add_mul, Nat.add_mul, Nat.mul_add, h4]; omega
    calc 4 * sumRowsQ m m = 2 * (2 * sumRowsQ m m) := by omega
      _ = 2 * (2 * (h * (h - 1))) := by rw [h2m']
      _ = 4 * (h * (h - 1)) := by omega
      _ = (2 * h) * (2 * h - 2) := hmul4
      _ = m * (m - 2) := by rw [← hm_eq]
  rw [← h4eq, Nat.mul_div_right _ (by omega)]

/-- Exact identification of `rsEq3 (vappend alpha (ljToBeta m q))` with `uAlt m q = vzero`! -/
theorem rsEq3_ljToBeta_iff {m : Nat} (hm : 0 < m) (alpha : Vec m) (q : BVec m) :
    rsEq3 (vappend alpha (ljToBeta m q)) ↔ uAlt m q = vzero := by
  have hbSym : ∀ x y : Nat, x < m → y < m →
      bGetSym (ljToBeta m q) x y = xor (bGet (P2 m q) x y) (bGet (P2 m q) y x) := by
    intro x y hx hy; unfold bGetSym ljToBeta
    by_cases hlt : x < y
    · rw [if_pos hlt, bGet_bMk hm _ x y hx hy, if_pos hlt]
    · by_cases hgt : y < x
      · rw [if_neg hlt, if_pos hgt, bGet_bMk hm _ y x hy hx, if_pos hgt, Bool.xor_comm]
      · have heq : x = y := by omega
        subst heq; rw [if_neg hlt, if_neg hgt, Bool.xor_self]
  have hgAlt_eval : ∀ a b : Nat, a < m → b < m →
      bGet (gAlt m (P2 m q)) a b =
      xor (xor (bGetSym (ljToBeta m q) a b)
               (bGetSym (ljToBeta m q) ((m - a) % m) ((b + m - a) % m)))
          (bGetSym (ljToBeta m q) ((m - b) % m) ((a + m - b) % m)) := by
    intro a b ha hb
    have hlt1 : (m - a) % m < m := Nat.mod_lt _ hm
    have hlt2 : (b + m - a) % m < m := Nat.mod_lt _ hm
    have hlt3 : (m - b) % m < m := Nat.mod_lt _ hm
    have hlt4 : (a + m - b) % m < m := Nat.mod_lt _ hm
    rw [hbSym a b ha hb, hbSym _ _ hlt1 hlt2, hbSym _ _ hlt3 hlt4]
    unfold gAlt
    simp only [bGet_vxor, gActSwap, gActS23, bGet_bMk hm _ a b ha hb,
               bGet_bMk hm _ b a hb ha, bGet_bMk hm _ _ _ hlt4 hlt3,
               bGet_bMk hm _ _ _ hlt2 hlt1]
    generalize bGet (P2 m q) a b = x0
    generalize bGet (P2 m q) b a = x1
    generalize bGet (P2 m q) ((a + m - b) % m) ((m - b) % m) = x2
    generalize bGet (P2 m q) ((m - b) % m) ((a + m - b) % m) = x3
    generalize bGet (P2 m q) ((b + m - a) % m) ((m - a) % m) = x4
    generalize bGet (P2 m q) ((m - a) % m) ((b + m - a) % m) = x5
    cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> rfl
  have huAlt_iff : uAlt m q = vzero ↔ gAlt m (P2 m q) = vzero := by
    have hP2_0 : P2 m vzero = vzero := by
      apply bVec_ext hm; intro i j hi hj
      rw [P2, bGet_bMk hm _ i j hi hj, bGet_vzero]
      rw [xorRange_congr m _ (fun _ => false) (fun a _ => by
        rw [xorRange_congr m _ (fun _ => false) (fun b _ => by rw [bGet_vzero, Bool.and_false]), xorRange_false]), xorRange_false]
    constructor
    · intro h; unfold uAlt at h
      have := congrArg (P2 m) h; rw [P2_invol m hm, hP2_0] at this; exact this
    · intro h; unfold uAlt; rw [h, hP2_0]
  rw [huAlt_iff]
  have ⟨hvan, hinv⟩ := gAlt_s3_inv_and_vanish m hm (P2 m q)
  constructor
  · intro h3
    apply bVec_ext hm; intro a b ha hb; rw [bGet_vzero]
    by_cases hgood : isGoodPair m a b = true
    · have hgp := hgood; simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hgp
      by_cases hab : a < b
      · rw [hgAlt_eval a b ha hb]
        have h := h3 a b hgp.1.1.1.1 hab hb
        simp only [vsplitR_vappend] at h
        unfold bGetSym; rw [if_pos hab]; exact h
      · have hba : b < a := by omega
        rw [← hinv 1 a b (by omega) ha hb]; dsimp [s3Pair]
        rw [hgAlt_eval b a hb ha]
        have h := h3 b a hgp.1.1.1.2 hba ha
        simp only [vsplitR_vappend] at h
        unfold bGetSym; rw [if_pos hba]; exact h
    · cases hg : isGoodPair m a b
      · exact hvan a b ha hb hg
      · exact False.elim (hgood hg)
  · intro hg0 a b ha hab hb
    simp only [vsplitR_vappend]
    have h0 := congrArg (fun f => bGet f a b) hg0
    dsimp only at h0
    rw [hgAlt_eval a b (by omega) hb, bGet_vzero] at h0
    unfold bGetSym at h0; rw [if_pos hab] at h0; exact h0

/-- The image of uAlt on Q_stri(m) equals altIdeal m m = uAlt(I_m)! -/
theorem im_uAlt_Q_stri_eq_altIdeal {m : Nat} (hm : 0 < m) (y : BVec m) :
    (∃ q : BVec m, Q_stri m q ∧ uAlt m q = y) ↔ altIdeal m m y := by
  have hgAlt_swap : ∀ g : BVec m, gAlt m (gActSwap m g) = gAlt m g := by
    intro g; unfold gAlt
    rw [gActSwap_invol m hm]
    funext k; simp only [vxor]
    generalize g k = x0; generalize gActSwap m g k = x1; generalize gActS23 m g k = x2
    generalize gActSwap m (gActS23 m g) k = x3; generalize gActS23 m (gActSwap m g) k = x4
    generalize gActSwap m (gActS23 m (gActSwap m g)) k = x5
    cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> rfl
  have huAlt_swap : ∀ f : BVec m, uAlt m (uActSwap m f) = uAlt m f := by
    intro f; unfold uAlt uActSwap; rw [P2_invol m hm, hgAlt_swap]
  constructor
  · rintro ⟨q, hq, rfl⟩; exact ⟨q, hq.2, rfl⟩
  · rintro ⟨f, hf, rfl⟩
    let fUp : BVec m := bMk (fun a b => if a < b then bGet f a b else false)
    let fDiag : BVec m := bMk (fun a b => if a = b then bGet f a b else false)
    let fLo : BVec m := bMk (fun a b => if b < a then bGet f a b else false)
    have hf_decomp : f = fUp ⊕ᵥ fDiag ⊕ᵥ fLo := by
      apply bVec_ext hm; intro a b ha hb
      rw [bGet_vxor, bGet_vxor, bGet_bMk hm _ a b ha hb, bGet_bMk hm _ a b ha hb, bGet_bMk hm _ a b ha hb]
      by_cases h1 : a < b
      · rw [if_pos h1, if_neg (by omega), if_neg (by omega), Bool.xor_false, Bool.xor_false]
      · by_cases h2 : a = b
        · rw [if_neg h1, if_pos h2, if_neg (by omega), Bool.false_xor, Bool.xor_false]
        · rw [if_neg h1, if_neg h2, if_pos (by omega), Bool.false_xor, Bool.false_xor]
    -- uAlt fDiag = vzero since uActSwap fDiag = fDiag (every diagonal matrix is swap-invariant -> gAlt = 0)!
    have hdiag_zero : uAlt m fDiag = vzero := by
      have hfix : gActSwap m (P2 m fDiag) = P2 m fDiag := by
        rw [← P2_gActSwap_comm m hm]
        apply congrArg (P2 m)
        apply bVec_ext hm; intro a b ha hb
        rw [gActSwap, bGet_bMk hm _ a b ha hb, bGet_bMk hm _ b a hb ha, bGet_bMk hm _ a b ha hb]
        by_cases heq : a = b
        · subst heq; rw [if_pos rfl]
        · rw [if_neg heq, if_neg (fun h => heq h.symm)]
      have hg0 : gAlt m (P2 m fDiag) = vzero := by
        unfold gAlt
        rw [hfix]
        funext k; simp only [vxor, vzero]
        generalize P2 m fDiag k = x0
        generalize gActS23 m (P2 m fDiag) k = x1
        generalize gActSwap m (gActS23 m (P2 m fDiag)) k = x2
        cases x0 <;> cases x1 <;> cases x2 <;> rfl
      unfold uAlt; rw [hg0]
      apply bVec_ext hm; intro i j hi hj; rw [P2, bGet_bMk hm _ i j hi hj, bGet_vzero]
      rw [xorRange_congr m _ (fun _ => false) (fun a _ => by
        rw [xorRange_congr m _ (fun _ => false) (fun b _ => by rw [bGet_vzero, Bool.and_false]), xorRange_false]), xorRange_false]
    let q := fUp ⊕ᵥ uActSwap m fLo
    refine ⟨q, ⟨?_, ?_⟩, ?_⟩
    · intro a b ha hb hnot
      rw [bGet_vxor, bGet_bMk hm _ a b ha hb, bGet_uActSwap m hm fLo ha hb, bGet_bMk hm _ b a hb ha,
          if_neg hnot, if_neg hnot]; rfl
    · intro a b ha hb hsum
      rw [bGet_vxor, bGet_bMk hm _ a b ha hb, bGet_uActSwap m hm fLo ha hb, bGet_bMk hm _ b a hb ha]
      rw [hf a b ha hb hsum, hf b a hb ha (by omega)]
      simp
    · rw [hf_decomp, uAlt_vxor m hm, uAlt_vxor m hm, uAlt_vxor m hm, hdiag_zero, vxor_zero_right, huAlt_swap]

/-- Exact quadratic kernel cardinality on Q_stri(m) for ALL k >= 2 (Proposition 3.7 + rank-nullity)! -/
theorem quad_admissible_card (k : Nat) (hk : 2 ≤ k) :
    let m := 2 ^ (k - 1)
    cardVec (fun q : BVec m => Q_stri m q ∧ rsEq3 (vappend vzero (ljToBeta m q))) =
    2 ^ (m * (m - 2) / 4 - sumDelta (m - 1)) := by
  intro m
  have hr : 1 ≤ k - 1 := by omega
  have hm_pos : 0 < m := Nat.pow_pos (by omega)
  have hsub : IsSubspace (Q_stri m) :=
    ⟨⟨fun a b _ _ _ => bGet_vzero a b, fun a b _ _ _ => bGet_vzero a b⟩,
     fun h1 h2 => ⟨fun a b ha hb hnot => by rw [bGet_vxor, h1.1 a b ha hb hnot, h2.1 a b ha hb hnot]; rfl,
                   fun a b ha hb hsum => by rw [bGet_vxor, h1.2 a b ha hb hsum, h2.2 a b ha hb hsum]; rfl⟩⟩
  have hlin : IsF2Linear (uAlt m) := fun f1 f2 => uAlt_vxor m hm_pos f1 f2
  have hrn := rank_nullity_card hsub hlin
  have hker_eq : cardVec (fun q : BVec m => Q_stri m q ∧ rsEq3 (vappend vzero (ljToBeta m q))) =
      cardVec (fun q : BVec m => Q_stri m q ∧ uAlt m q = vzero) := by
    unfold cardVec; apply countPred_congr; intro q _
    exact ⟨fun ⟨h1, h2⟩ => ⟨h1, (rsEq3_ljToBeta_iff hm_pos vzero q).mp h2⟩,
           fun ⟨h1, h2⟩ => ⟨h1, (rsEq3_ljToBeta_iff hm_pos vzero q).mpr h2⟩⟩
  have him_eq : cardVec (fun y : BVec m => ∃ q : BVec m, Q_stri m q ∧ uAlt m q = y) =
      cardVec (altIdeal m m) := by
    unfold cardVec; apply countPred_congr; intro y _
    exact im_uAlt_Q_stri_eq_altIdeal hm_pos y
  have hcard_Q := cardVec_Q_stri hr
  have hcard_alt := (frobenius_squeeze_alt_Im_card k hk).1
  rw [hker_eq]
  rw [him_eq, hcard_Q, hcard_alt] at hrn
  have hle : sumDelta (m - 1) ≤ m * (m - 2) / 4 := by
    have hpow_le : 2 ^ sumDelta (m - 1) ≤ 2 ^ (m * (m - 2) / 4) := by
      have hpos : 0 < cardVec (fun q : BVec m => Q_stri m q ∧ uAlt m q = vzero) := by
        have h1 : 1 ≤ cardVec (fun q : BVec m => Q_stri m q ∧ uAlt m q = vzero) := by
          have h0_mem : Q_stri m vzero ∧ uAlt m vzero = vzero :=
            ⟨hsub.zero_mem, isF2Linear_zero hlin⟩
          have := cardVec_mono (P := fun q : BVec m => q = vzero)
            (Q := fun q : BVec m => Q_stri m q ∧ uAlt m q = vzero)
            (fun q hq => hq ▸ h0_mem)
          have h1' : cardVec (fun q : BVec m => q = vzero) = 1 :=
            cardVec_eq_one_of_unique rfl (fun _ h => h)
          omega
        omega
      have hmul_le : 1 * 2 ^ sumDelta (m - 1) ≤
          cardVec (fun q : BVec m => Q_stri m q ∧ uAlt m q = vzero) * 2 ^ sumDelta (m - 1) :=
        Nat.mul_le_mul_right _ hpos
      rw [Nat.one_mul] at hmul_le
      dsimp only [m] at hmul_le ⊢
      rw [← hrn] at hmul_le; exact hmul_le
    apply Classical.byContradiction; intro hgt
    have hstep : 2 ^ (m * (m - 2) / 4 + 1) ≤ 2 ^ sumDelta (m - 1) :=
      Nat.pow_le_pow_right (by omega) (by omega)
    rw [Nat.pow_succ] at hstep
    have hpos2 : 0 < 2 ^ (m * (m - 2) / 4) := Nat.pow_pos (by omega)
    omega
  have hpow_split : 2 ^ (m * (m - 2) / 4 - sumDelta (m - 1)) * 2 ^ sumDelta (m - 1) =
      2 ^ (m * (m - 2) / 4) := by
    rw [← Nat.pow_add, Nat.sub_add_cancel hle]
  dsimp only [m] at hrn hpow_split ⊢
  rw [← hpow_split] at hrn
  exact Nat.eq_of_mul_eq_mul_right (Nat.pow_pos (by omega)) hrn.symm

/-! ### Part 5: FINAL END-TO-END THEOREM 3.2(1) & 3.2(2) ON ACTUAL BOOLEAN FUNCTIONS -/

/-- The canonical Jordan-flag rotation-symmetric bent family A_Jordan(2^k)
    represented as pairs p = (ab, c) in Vec ((m + m * m) + ANF3Dim m),
    inducing the Boolean function `f_p(x) = mmFunc (lamOfANF ab) (evalANF3 hm c) x`
    on F_2^{2^k} (`Vec (2 * m)`). -/
def InAJordan (k : Nat) (hk : 2 ≤ k)
    (p : Vec ((2 ^ (k - 1) + 2 ^ (k - 1) * 2 ^ (k - 1)) + ANF3Dim (2 ^ (k - 1)))) : Prop :=
  let m := 2 ^ (k - 1)
  let hm : 2 ≤ m := two_le_pow (r := k - 1) (by omega)
  let ab : LamANF m := vsplitL p
  let c : ANF3Vec m := vsplitR p
  isCanonLam m ab ∧
  IsJordanUnitriangular (lamOfANF ab) ∧
  (∀ x : Vec (2 * m), mmFunc (lamOfANF ab) (evalANF3 hm c) (rot x) = mmFunc (lamOfANF ab) (evalANF3 hm c) x)

/-- THEOREM 3.2 COMPLETE (END-TO-END, ZERO GAPS, ALL k >= 2, n = 2^k, m = 2^{k-1}):
    For EVERY power of two n = 2^k (k >= 2):
      (1) Every p in `InAJordan k hk` defines a Boolean function `f = mmFunc (lamOfANF ab) (evalANF3 hm c)`
          on `Vec (2 * m)` that is:
          - rotation-symmetric: `f (rot x) = f x` for all `x`,
          - bent: `(walshMM ...)^2 = (2^m)^2` for all `u, v`,
          - constant on the antidiagonal A (`t = 1`),
          - equal to `vparity(s) ^^ f(0)` on the diagonal D (`t = 0`);
      (2) Function-level distinctness: distinct elements of `InAJordan k hk` define
          distinct Boolean functions on `Vec (2 * m)`;
      (3) EXACT CARDINALITY (Theorem 3.2(2)):
          `cardVec (InAJordan k hk) = 2 ^ dimAJordan k`,
          where `dimAJordan k = (n^2 + 2n + 14 - 2(-1)^k) / 12`! -/
theorem theorem_3_2_complete (k : Nat) (hk : 2 ≤ k) :
    let m := 2 ^ (k - 1)
    let hm : 2 ≤ m := two_le_pow (r := k - 1) (by omega)
    (∀ p, InAJordan k hk p →
      let lam := lamOfANF (vsplitL p)
      let c := evalANF3 hm (vsplitR p)
      (∀ x : Vec (2 * m), mmFunc lam c (rot x) = mmFunc lam c x) ∧
      (∀ u v : Vec m, walshMM lam c u v * walshMM lam c u v = (2 ^ m : Int) * (2 ^ m : Int)) ∧
      (∀ s : Vec m, xor (vdot (lam vone) s) (c vone) = c vone) ∧
      (∀ s : Vec m, xor (vdot (lam vzero) s) (c vzero) = xor (vparity s) (c vzero))) ∧
    (∀ p1 p2, InAJordan k hk p1 → InAJordan k hk p2 →
      mmFunc (lamOfANF (vsplitL p1)) (evalANF3 hm (vsplitR p1)) =
      mmFunc (lamOfANF (vsplitL p2)) (evalANF3 hm (vsplitR p2)) →
      p1 = p2) ∧
    cardVec (InAJordan k hk) = 2 ^ dimAJordan k := by
  intro m hm
  have hr : 1 ≤ k - 1 := by omega
  have hm_pos : 0 < m := by omega
  refine ⟨?_, ?_, ?_⟩
  · -- (1) Theorem 3.2(1): rotation symmetry, bentness, antidiagonal constancy, diagonal parity!
    intro p ⟨_, hJ, hrot⟩
    have ⟨hbent, hanti, hdiag⟩ := jordan_unitriangular_power_of_two_main (k - 1)
      (lamOfANF (vsplitL p)) (evalANF3 hm (vsplitR p))
      (lamOfANF_equivariant (vsplitL p)) (lamOfANF_zero (vsplitL p)) hJ
    exact ⟨hrot, hbent, hanti, hdiag⟩
  · -- (2) Function-level distinctness!
    intro p1 p2 ⟨hc1, _, _⟩ ⟨hc2, _, _⟩ heq
    have ⟨hlam, hc⟩ := mmFunc_pair_inj _ _ _ _ heq
    have hab : vsplitL p1 = vsplitL p2 := lamOfANF_inj hm_pos _ _ hc1 hc2 hlam
    have hcv : vsplitR p1 = vsplitR p2 := evalANF3_inj hr _ _ (fun t => congrFun hc t)
    rw [← vappend_vsplit p1, ← vappend_vsplit p2, hab, hcv]
  · -- (3) Exact cardinality = 2 ^ dimAJordan k!
    -- Step A: Factor out the degree-<=3 lift c via Lemma 2.1 (`rs_coboundary_iff_and_card`)!
    let AdmisLam (ab : LamANF m) : Prop :=
      isCanonLam m ab ∧ IsJordanUnitriangular (lamOfANF ab) ∧ rsCoboundaryOK hm ab
    have hstepA : cardVec (InAJordan k hk) =
        cardVec (fun p : Vec ((m + m * m) + ANF3Dim m) =>
          AdmisLam (vsplitL p) ∧
          (∀ x : Vec (2 * m), mmFunc (lamOfANF (vsplitL p)) (evalANF3 hm (vsplitR p)) (rot x) =
                              mmFunc (lamOfANF (vsplitL p)) (evalANF3 hm (vsplitR p)) x)) := by
      unfold cardVec; apply countPred_congr; intro p _
      constructor
      · intro ⟨hcan, hJ, hrot⟩
        have hcob := (rs_coboundary_iff_and_card hr (vsplitL p) hcan).1.mp ⟨vsplitR p, hrot⟩
        exact ⟨⟨hcan, hJ, hcob⟩, hrot⟩
      · intro ⟨⟨hcan, hJ, _⟩, hrot⟩
        exact ⟨hcan, hJ, hrot⟩
    rw [hstepA]
    have hfibA := cardVec_fiber_const AdmisLam
      (fun ab c => ∀ x : Vec (2 * m), mmFunc (lamOfANF ab) (evalANF3 hm c) (rot x) = mmFunc (lamOfANF ab) (evalANF3 hm c) x)
      (2 ^ ((m * m + 2) / 6 + 2))
      (fun ab ⟨hcan, _, hcob⟩ => (rs_coboundary_iff_and_card hr ab hcan).2 hcob)
    rw [hfibA]
    -- Step B: Biject `AdmisLam ab` onto `(q, alpha)` with `Q_stri m q /\ rsEq3` and admissible `alpha`!
    let AdmisQuad (q : BVec m) : Prop := Q_stri m q ∧ rsEq3 (vappend vzero (ljToBeta m q))
    let AdmisAlpha (q : BVec m) (alpha : Vec m) : Prop :=
      anfToLin m alpha (ljToBeta m q) ⟨0, hm_pos⟩ = true ∧
      rsEq1 hm_pos (vappend alpha (ljToBeta m q)) ∧
      rsEq2Long (vappend alpha (ljToBeta m q)) ∧
      rsEq2Short hm (vappend alpha (ljToBeta m q))
    have hstepB : cardVec AdmisLam =
        cardVec (fun qa : Vec (m * m + m) => AdmisQuad (vsplitL qa) ∧ AdmisAlpha (vsplitL qa) (vsplitR qa)) := by
      unfold cardVec
      exact countPred_eq_of_bij
        (P := AdmisLam)
        (Q := fun qa : Vec (m * m + m) => AdmisQuad (vsplitL qa) ∧ AdmisAlpha (vsplitL qa) (vsplitR qa))
        (allVecs_noDup _) (fun x _ => mem_allVecs x)
        (allVecs_noDup _) (fun y _ => mem_allVecs y)
        (fun ab => vappend (anfToQuad m (vsplitR ab)) (vsplitL ab))
        (fun qa => vappend (vsplitR qa) (ljToBeta m (vsplitL qa)))
        (fun ab ⟨hcan, hJ, h1, h2L, h2S, h3⟩ => by
          dsimp only
          rw [vsplitL_vappend, vsplitR_vappend]
          have hJiff := isJordanUnitriangular_lamOfANF_iff ab hcan
          dsimp only at hJiff
          have ⟨hlin0, hid⟩ := hJiff.mp hJ
          have hq_tri := isUpperTri_anfToQuad m hm_pos (vsplitR ab)
          have hbeta_eq : ljToBeta m (anfToQuad m (vsplitR ab)) = vsplitR ab :=
            ljToBeta_anfToQuad m hm_pos (vsplitR ab) hcan
          have hab_re : vappend (vsplitL ab) (ljToBeta m (anfToQuad m (vsplitR ab))) = ab := by
            rw [hbeta_eq, vappend_vsplit]
          refine ⟨⟨⟨hq_tri, hid⟩, ?_⟩, ?_⟩
          · intro a b ha hab hb; simp only [vsplitR_vappend, hbeta_eq]; exact h3 a b ha hab hb
          · dsimp only [AdmisAlpha]; rw [hbeta_eq, vappend_vsplit]; exact ⟨hlin0, h1, h2L, h2S⟩)
        (fun qa ⟨⟨hq, h3⟩, hlin0, h1, h2L, h2S⟩ => by
          dsimp only
          let q := vsplitL qa
          let alpha := vsplitR qa
          have hcan : isCanonLam m (vappend alpha (ljToBeta m q)) := by
            unfold isCanonLam; rw [vsplitR_vappend]; exact isUpperTri_ljToBeta m hm_pos q
          have hJ : IsJordanUnitriangular (lamOfANF (vappend alpha (ljToBeta m q))) := by
            have hJiff := isJordanUnitriangular_lamOfANF_iff (vappend alpha (ljToBeta m q)) hcan
            dsimp only at hJiff
            rw [hJiff, vsplitL_vappend, vsplitR_vappend, anfToQuad_ljToBeta m hm_pos q hq.1]
            exact ⟨hlin0, hq.2⟩
          have h3' : rsEq3 (vappend alpha (ljToBeta m q)) := by
            intro a b ha hab hb; simp only [vsplitR_vappend]
            have := h3 a b ha hab hb; simp only [vsplitR_vappend] at this; exact this
          exact ⟨hcan, hJ, h1, h2L, h2S, h3'⟩)
        (fun ab ⟨hcan, _, _⟩ => by
          dsimp only
          rw [vsplitL_vappend, vsplitR_vappend, ljToBeta_anfToQuad m hm_pos (vsplitR ab) hcan, vappend_vsplit])
        (fun qa ⟨⟨hq, _⟩, _⟩ => by
          dsimp only
          rw [vsplitL_vappend, vsplitR_vappend, anfToQuad_ljToBeta m hm_pos (vsplitL qa) hq.1, vappend_vsplit])
    rw [hstepB]
    have hfibB := cardVec_fiber_const AdmisQuad AdmisAlpha (2 ^ (m / 2 - 1))
      (fun q ⟨hq, _⟩ => (short_orbit_redundant_and_linear_surj hr q hq).2)
    rw [hfibB, quad_admissible_card k hk]
    -- Step C: Combine powers of 2 via `jordan_dim_assembly_all_k` (`DimensionFormula.lean`)!
    have hsum_exp : (m * (m - 2) / 4 - sumDelta (m - 1)) + (m / 2 - 1) + ((m * m + 2) / 6 + 2) = dimAJordan k := by
      have hasm := jordan_dim_assembly_all_k k hk
      dsimp only [m] at hasm ⊢
      omega
    rw [← Nat.pow_add, ← Nat.pow_add, hsum_exp]

end JordanFlag
