/-
  JordanFlag/RSCoboundary.lean
  Complete, zero-Mathlib, zero-sorry formalization of Lemma 2.1 (RS characterization in T = 0):
    1. Exact orbit-factored canonical ANF representation `ANF3Vec m` of ALL degree-<=3 Boolean
       functions on F_2^m (m = 2^r, r >= 1) and proof of injectivity `evalANF3_inj`.
    2. Canonical ANF representation `LamANF m` of ALL rot-equivariant degree-<=2 maps
       lam : F_2^m -> F_2^m with lam(0) = 1, and proof of `lamOfANF_equivariant`, `lamOfANF_zero`,
       and `lamOfANF_inj`.
    3. Maiorana-McFarland Boolean functions `mmFunc lam c : Vec (2*m) -> Bool`:
       - `mmFunc_inj`: distinct canonical (lam, c) yield distinct Boolean functions on F_2^{2m};
       - `mmFunc_rot_inv_iff`: rotation symmetry f(rot x) = f(x) iff coboundary equation
           c(rot t) ^^ c(t) = (t 0 && lam t 0).
    4. Exact cyclic-fiber cardinality via `cyclic_coboundary_iff` + `rank_nullity_card`:
       - `cardVec_Nback_fiber` (card = 2 whenever vparity g = false);
       - `cardVec_block_Nback_fiber` (card = 2^B on B independent cyclic orbits).
    5. LEMMA 2.1 COMPLETE (`rs_coboundary_iff_and_card`):
       Coboundary solvability iff (rsEq1, rsEq2Long, rsEq2Short, rsEq3), and whenever solvable,
       the exact number of degree-<=3 lifts c(t) is 2 ^ ((m * m + 2) / 6 + 2)!
  Zero Mathlib dependency, zero sorry, kernel-verified in Lean 4.19.0.
-/

import JordanFlag.Basic
import JordanFlag.Bentness
import JordanFlag.DimensionFormula
import JordanFlag.F2LinAlg
import JordanFlag.LeibnizBasis
import JordanFlag.DicksonHom
import JordanFlag.FrobeniusSqueeze

namespace JordanFlag

/-! ### Part 1: Cyclic Coboundary Fiber Cardinality (Single Orbit and Block Orbits) -/

/-- Backward cyclic difference Nback c k = c((k + L - 1) % L) ^^ c k. -/
def Nback {L : Nat} (c : Vec L) : Vec L :=
  fun k => xor (c ⟨(k.val + L - 1) % L, Nat.mod_lt _ (Nat.lt_of_le_of_lt (Nat.zero_le k.val) k.isLt)⟩) (c k)

theorem Nback_vxor {L : Nat} (c1 c2 : Vec L) : Nback (c1 ⊕ᵥ c2) = Nback c1 ⊕ᵥ Nback c2 := by
  funext k; simp only [Nback, vxor]
  cases c1 ⟨(k.val + L - 1) % L, _⟩ <;> cases c2 ⟨(k.val + L - 1) % L, _⟩ <;>
    cases c1 k <;> cases c2 k <;> rfl

theorem rot_Nback_eq_N {L : Nat} (hL : 0 < L) (c : Vec L) : rot (Nback c) = N c := by
  funext k; simp only [rot, Nback, N, vxor]
  have hprev : ((k.val + 1) % L + L - 1) % L = k.val := by
    by_cases hlast : k.val + 1 < L
    · rw [Nat.mod_eq_of_lt hlast]
      have : k.val + 1 + L - 1 = k.val + L := by omega
      rw [this, Nat.add_mod_right, Nat.mod_eq_of_lt k.isLt]
    · have hk : k.val = L - 1 := by omega
      have h1 : (k.val + 1) % L = 0 := by
        have : k.val + 1 = L := by omega
        rw [this, Nat.mod_self]
      rw [h1, Nat.zero_add, Nat.mod_eq_of_lt (by omega), hk]
  have hfin : (⟨((k.val + 1) % L + L - 1) % L, Nat.mod_lt _ hL⟩ : Fin L) = k := Fin.ext hprev
  rw [hfin, Bool.xor_comm]

theorem two_le_pow {r : Nat} (hr : 1 ≤ r) : 2 ≤ 2 ^ r := by
  calc 2 = 2 ^ 1 := rfl
    _ ≤ 2 ^ r := Nat.pow_le_pow_right (by omega) hr

theorem xor_interchange (a b c d : Bool) :
    xor (xor a b) (xor c d) = xor (xor a c) (xor b d) := by
  cases a <;> cases b <;> cases c <;> cases d <;> rfl

theorem xor5_distrib (a1 a2 b1 b2 c1 c2 d1 d2 e1 e2 : Bool) :
    xor (xor (xor (xor (xor a1 a2) (xor b1 b2)) (xor c1 c2)) (xor d1 d2)) (xor e1 e2) =
    xor (xor (xor (xor (xor a1 b1) c1) d1) e1) (xor (xor (xor (xor a2 b2) c2) d2) e2) := by
  rw [xor_interchange a1 a2 b1 b2, xor_interchange _ _ c1 c2,
      xor_interchange _ _ d1 d2, xor_interchange _ _ e1 e2]

theorem rot_inj {L : Nat} {u v : Vec L} (h : rot u = rot v) : u = v := by
  funext k
  have hL : 0 < L := Nat.lt_of_le_of_lt (Nat.zero_le k.val) k.isLt
  have hk := congrFun h ⟨(k.val + L - 1) % L, Nat.mod_lt _ hL⟩
  simp only [rot] at hk
  have hnext : ((k.val + L - 1) % L + 1) % L = k.val := by
    by_cases hk0 : k.val = 0
    · have h1 : (0 + L - 1) % L = L - 1 := by rw [Nat.zero_add, Nat.mod_eq_of_lt (by omega)]
      have h2 : L - 1 + 1 = L := by omega
      rw [hk0, h1, h2, Nat.mod_self]
    · have h1 : (k.val + L - 1) % L = k.val - 1 := by
        have : k.val + L - 1 = (k.val - 1) + L := by omega
        rw [this, Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
      rw [h1]
      have : k.val - 1 + 1 = k.val := by omega
      rw [this, Nat.mod_eq_of_lt k.isLt]
  have hfin : (⟨((k.val + L - 1) % L + 1) % L, Nat.mod_lt _ hL⟩ : Fin L) = k := Fin.ext hnext
  rw [hfin] at hk; exact hk

theorem vparity_rot {L : Nat} (hL : 0 < L) (v : Vec L) : vparity (rot v) = vparity v := by
  have h1 := (cyclic_coboundary_iff hL (N v)).mp ⟨v, rfl⟩
  unfold N at h1
  unfold vparity at h1 ⊢
  rw [vdot_vxor_right] at h1
  cases hA : vdot vone (rot v) <;> cases hB : vdot vone v <;> simp_all

theorem Nback_eq_iff {L : Nat} (hL : 0 < L) (c g : Vec L) : Nback c = g ↔ N c = rot g :=
  ⟨fun h => by rw [← rot_Nback_eq_N hL c, h], fun h => rot_inj (by rw [rot_Nback_eq_N hL c, h])⟩

theorem Nback_coboundary_iff {L : Nat} (hL : 0 < L) (g : Vec L) :
    (∃ c : Vec L, Nback c = g) ↔ vparity g = false := by
  constructor
  · rintro ⟨c, hc⟩
    rw [Nback_eq_iff hL] at hc
    rw [← vparity_rot hL g]
    exact (cyclic_coboundary_iff hL (rot g)).mp ⟨c, hc⟩
  · intro hp
    have hp' : vparity (rot g) = false := by rw [vparity_rot hL]; exact hp
    obtain ⟨c, hc⟩ := (cyclic_coboundary_iff hL (rot g)).mpr hp'
    exact ⟨c, (Nback_eq_iff hL c g).mpr hc⟩

theorem ker_N_eq_const {L : Nat} (hL : 0 < L) (c : Vec L) (h : N c = vzero) :
    c = vzero ∨ c = vone := by
  have hstep : ∀ k : Nat, (hk : k < L) → c ⟨k, hk⟩ = c ⟨0, hL⟩ := by
    intro k; induction k with
    | zero => intro _; rfl
    | succ k ih =>
      intro hk
      have hNk := congrFun h ⟨k, by omega⟩
      simp only [N, rot, vxor, vzero] at hNk
      have hmod : (k + 1) % L = k + 1 := Nat.mod_eq_of_lt hk
      simp only [hmod] at hNk
      have heq : c ⟨k + 1, hk⟩ = c ⟨k, by omega⟩ := by
        cases hA : c ⟨k + 1, hk⟩ <;> cases hB : c ⟨k, by omega⟩ <;> simp_all
      rw [heq, ih (by omega)]
  cases h0 : c ⟨0, hL⟩
  · left; funext i; rw [hstep i.val i.isLt, h0]; rfl
  · right; funext i; rw [hstep i.val i.isLt, h0]; rfl

/-- Exact cardinality of every non-empty Nback fiber on Vec L (L >= 1): always 2! -/
theorem cardVec_Nback_fiber {L : Nat} (hL : 0 < L) (g : Vec L) (hpar : vparity g = false) :
    cardVec (fun c : Vec L => Nback c = g) = 2 := by
  obtain ⟨c0, hc0⟩ := (Nback_coboundary_iff hL g).mpr hpar
  have hshift : cardVec (fun c : Vec L => Nback c = g) = cardVec (fun c : Vec L => Nback c = vzero) := by
    rw [← cardVec_shift (fun c : Vec L => Nback c = vzero) c0]
    unfold cardVec; apply countPred_congr; intro c _
    constructor
    · intro h; rw [Nback_vxor, h, hc0, vxor_self]
    · intro h; rw [Nback_vxor, hc0] at h; exact (vxor_eq_zero_iff _ _).mp h
  rw [hshift]
  have hne : (vzero : Vec L) ≠ vone := by
    intro h; have := congrFun h ⟨0, hL⟩; exact Bool.noConfusion this
  have h0_mem : Nback (vzero : Vec L) = vzero := by funext k; rfl
  have h1_mem : Nback (vone : Vec L) = vzero := by funext k; rfl
  have h2 : countPred [(vzero : Vec L), vone] (fun c : Vec L => Nback c = vzero) = 2 := by
    rw [countPred_cons, countPred_cons, countPred_nil, decP_true h0_mem, decP_true h1_mem]; rfl
  refine Eq.trans ?_ h2
  unfold cardVec
  exact countPred_eq_of_bij (allVecs_noDup L) (fun x _ => mem_allVecs x)
    ⟨by simp [hne], ⟨by simp, trivial⟩⟩
    (fun c hc => by
      have hNc : N c = vzero := by rw [← rot_Nback_eq_N hL c, hc]; funext k; rfl
      rcases ker_N_eq_const hL c hNc with rfl | rfl <;> simp)
    id id (fun _ h => h) (fun _ h => h) (fun _ _ => rfl) (fun _ _ => rfl)

/-- Block extraction from Vec (B * L) into B independent blocks of length L. -/
def vBlock {B L : Nat} (v : Vec (B * L)) (b : Fin B) : Vec L :=
  fun k => v ⟨b.val * L + k.val, by
    have h1 : (b.val + 1) * L ≤ B * L := Nat.mul_le_mul_right L b.isLt
    rw [Nat.add_mul, Nat.one_mul] at h1; omega⟩

/-- Exact solvability and cardinality 2^B for B independent cyclic Nback orbits of length L! -/
theorem cardVec_block_Nback_fiber {B L : Nat} (hL : 0 < L) (G : Fin B → Vec L)
    (hpar : ∀ b : Fin B, vparity (G b) = false) :
    cardVec (fun v : Vec (B * L) => ∀ b : Fin B, Nback (vBlock v b) = G b) = 2 ^ B := by
  induction B with
  | zero =>
    have h1 : cardVec (fun v : Vec (0 * L) => ∀ b : Fin 0, Nback (vBlock v b) = G b) =
        cardVec (fun _ : Vec 0 => True) := by
      unfold cardVec
      exact countPred_eq_of_bij (allVecs_noDup _) (fun x _ => mem_allVecs x)
        (allVecs_noDup _) (fun y _ => mem_allVecs y)
        (fun _ i => Fin.elim0 i)
        (fun _ i => Fin.elim0 ⟨i.val, Nat.lt_of_lt_of_eq i.isLt (Nat.zero_mul L)⟩)
        (fun _ _ => trivial)
        (fun _ _ b => Fin.elim0 b)
        (fun v _ => by funext i; exact Fin.elim0 ⟨i.val, Nat.lt_of_lt_of_eq i.isLt (Nat.zero_mul L)⟩)
        (fun w _ => by funext i; exact Fin.elim0 i)
    rw [h1, cardVec_true]
  | succ B ih =>
    -- Split Vec ((B + 1) * L) ~ Vec (B * L + L) via vsplitL / vsplitR!
    have hdim : (B + 1) * L = B * L + L := by rw [Nat.add_mul, Nat.one_mul]
    let castFwd (v : Vec ((B + 1) * L)) : Vec (B * L + L) := fun i => v ⟨i.val, by omega⟩
    let castBwd (w : Vec (B * L + L)) : Vec ((B + 1) * L) := fun i => w ⟨i.val, by omega⟩
    have hbij : cardVec (fun v : Vec ((B + 1) * L) => ∀ b : Fin (B + 1), Nback (vBlock v b) = G b) =
        cardVec (fun w : Vec (B * L + L) =>
          (∀ b : Fin B, Nback (vBlock (vsplitL w) b) = G ⟨b.val, by omega⟩) ∧
          Nback (vsplitR w) = G ⟨B, by omega⟩) := by
      unfold cardVec
      exact countPred_eq_of_bij (allVecs_noDup _) (fun x _ => mem_allVecs x)
        (allVecs_noDup _) (fun y _ => mem_allVecs y)
        castFwd castBwd
        (fun v hv => ⟨fun b => by
            have hb := hv ⟨b.val, by omega⟩
            have hvb : vBlock (vsplitL (castFwd v)) b = vBlock v ⟨b.val, by omega⟩ := by funext k; rfl
            rw [hvb]; exact hb,
          by
            have hB := hv ⟨B, by omega⟩
            have hvB : vsplitR (castFwd v) = vBlock v ⟨B, by omega⟩ := by funext k; rfl
            rw [hvB]; exact hB⟩)
        (fun w ⟨hL', hR'⟩ b => by
          by_cases hb : b.val < B
          · have hvb : vBlock (castBwd w) b = vBlock (vsplitL w) ⟨b.val, hb⟩ := by funext k; rfl
            rw [hvb, hL' ⟨b.val, hb⟩]
          · have hbeq : b.val = B := by omega
            have hvB : vBlock (castBwd w) b = vsplitR w := by
              funext k; simp only [vBlock, castBwd, vsplitR]; congr 1; apply Fin.ext; dsimp; rw [hbeq]
            rw [hvB, hR']
            apply congrArg G; apply Fin.ext; exact hbeq.symm)
        (fun v _ => by funext i; rfl)
        (fun w _ => by funext i; rfl)
    rw [hbij,
        cardVec_prod (P := fun u => ∀ b : Fin B, Nback (vBlock u b) = G ⟨b.val, by omega⟩)
                     (Q := fun u => Nback u = G ⟨B, by omega⟩),
        ih (fun b => G ⟨b.val, by omega⟩) (fun b => hpar ⟨b.val, by omega⟩),
        cardVec_Nback_fiber hL (G ⟨B, by omega⟩) (hpar ⟨B, by omega⟩), Nat.pow_succ]

theorem block_Nback_solvable_iff {B L : Nat} (hL : 0 < L) (G : Fin B → Vec L) :
    (∃ v : Vec (B * L), ∀ b : Fin B, Nback (vBlock v b) = G b) ↔
    (∀ b : Fin B, vparity (G b) = false) := by
  constructor
  · rintro ⟨v, hv⟩ b
    exact (Nback_coboundary_iff hL (G b)).mp ⟨vBlock v b, hv b⟩
  · intro hpar
    have hcard := cardVec_block_Nback_fiber hL G hpar
    have hpos : 0 < cardVec (fun v : Vec (B * L) => ∀ b : Fin B, Nback (vBlock v b) = G b) := by
      rw [hcard]; exact Nat.pow_pos (by omega)
    apply Classical.byContradiction
    intro hno
    have h0 : cardVec (fun v : Vec (B * L) => ∀ b : Fin B, Nback (vBlock v b) = G b) = 0 := by
      unfold cardVec
      rw [← countPred_false (allVecs (B * L))]
      apply countPred_congr; intro v _
      exact ⟨fun hv => hno ⟨v, hv⟩, False.elim⟩
    omega

/-! ### Part 2: Canonical Orbit-Factored Degree-<=3 ANF & Degree-<=2 Equivariant LamANF -/

/-- Strictly upper-triangular support predicate on BVec m. -/
def isUpperTri (m : Nat) (M : BVec m) : Prop :=
  ∀ a b, a < m → b < m → ¬ (a < b) → bGet M a b = false

theorem isUpperTri_subspace (m : Nat) : IsSubspace (isUpperTri m) :=
  ⟨fun a b _ _ _ => bGet_vzero a b,
   fun hf hg a b ha hb hlt => by rw [bGet_vxor, hf a b ha hb hlt, hg a b ha hb hlt]; rfl⟩

/-- Symmetrized lookup of a strictly upper-triangular matrix M on distinct indices (a, b). -/
def bGetSym {m : Nat} (M : BVec m) (a b : Nat) : Bool :=
  if a < b then bGet M a b else if b < a then bGet M b a else false

theorem bGetSym_comm {m : Nat} (M : BVec m) (a b : Nat) : bGetSym M a b = bGetSym M b a := by
  unfold bGetSym
  by_cases h1 : a < b
  · have h2 : ¬ (b < a) := by omega
    rw [if_pos h1, if_neg h2, if_pos h1]
  · by_cases h2 : b < a
    · rw [if_neg h1, if_pos h2, if_pos h2]
    · rw [if_neg h1, if_neg h2, if_neg h2, if_neg h1]

theorem bGetSym_self {m : Nat} (M : BVec m) (a : Nat) : bGetSym M a a = false := by
  unfold bGetSym; simp

/-- Flat canonical ANF3 vector for ALL degree-<=3 Boolean functions on F_2^m (m even >= 2):
    components: c0 : Vec 1, c1 : Vec m, c2S : Vec (m / 2),
                c2L : Vec ((m / 2 - 1) * m), c3 : Vec ((allMinReps m).length * m). -/
abbrev ANF3Dim (m : Nat) : Nat :=
  1 + m + m / 2 + (m / 2 - 1) * m + (allMinReps m).length * m

abbrev ANF3Vec (m : Nat) := Vec (ANF3Dim m)

def c0Of  {m : Nat} (v : ANF3Vec m) : Vec 1 := vsplitL (vsplitL (vsplitL (vsplitL v)))
def c1Of  {m : Nat} (v : ANF3Vec m) : Vec m := vsplitR (vsplitL (vsplitL (vsplitL v)))
def c2SOf {m : Nat} (v : ANF3Vec m) : Vec (m / 2) := vsplitR (vsplitL (vsplitL v))
def c2LOf {m : Nat} (v : ANF3Vec m) : Vec ((m / 2 - 1) * m) := vsplitR (vsplitL v)
def c3Of  {m : Nat} (v : ANF3Vec m) : Vec ((allMinReps m).length * m) := vsplitR v

def mkANF3 {m : Nat} (c0 : Vec 1) (c1 : Vec m) (c2S : Vec (m / 2))
    (c2L : Vec ((m / 2 - 1) * m)) (c3 : Vec ((allMinReps m).length * m)) : ANF3Vec m :=
  vappend (vappend (vappend (vappend c0 c1) c2S) c2L) c3

/-- Helper: evaluate degree-<=3 ANF on t in Vec m (requires 2 <= m). -/
def evalANF3 {m : Nat} (hm : 2 ≤ m) (v : ANF3Vec m) (t : Vec m) : Bool :=
  let e0 := c0Of v ⟨0, by omega⟩
  let e1 := xorRange m (fun k => if h : k < m then c1Of v ⟨k, h⟩ && t ⟨k, h⟩ else false)
  let e2S := xorRange (m / 2) (fun k =>
    if h : k < m / 2 then c2SOf v ⟨k, h⟩ && t ⟨k, by omega⟩ && t ⟨k + m / 2, by omega⟩ else false)
  let e2L := xorRange (m / 2 - 1) (fun di =>
    if hd : di < m / 2 - 1 then
      xorRange m (fun k =>
        if hk : k < m then
          vBlock (c2LOf v) ⟨di, hd⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + (di + 1)) % m, Nat.mod_lt _ (by omega)⟩
        else false)
    else false)
  let reps := allMinReps m
  let e3 := xorRange reps.length (fun idx =>
    if hi : idx < reps.length then
      let rep := reps.get ⟨idx, hi⟩
      let a := rep / m
      let b := rep % m
      xorRange m (fun k =>
        if hk : k < m then
          vBlock (c3Of v) ⟨idx, hi⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ &&
          t ⟨(k + a) % m, Nat.mod_lt _ (by omega)⟩ && t ⟨(k + b) % m, Nat.mod_lt _ (by omega)⟩
        else false)
    else false)
  xor (xor (xor (xor e0 e1) e2S) e2L) e3

theorem evalANF3_vxor {m : Nat} (hm : 2 ≤ m) (v1 v2 : ANF3Vec m) (t : Vec m) :
    evalANF3 hm (v1 ⊕ᵥ v2) t = xor (evalANF3 hm v1 t) (evalANF3 hm v2 t) := by
  have hc0 : c0Of (v1 ⊕ᵥ v2) = c0Of v1 ⊕ᵥ c0Of v2 := rfl
  have hc1 : c1Of (v1 ⊕ᵥ v2) = c1Of v1 ⊕ᵥ c1Of v2 := rfl
  have hc2S : c2SOf (v1 ⊕ᵥ v2) = c2SOf v1 ⊕ᵥ c2SOf v2 := rfl
  have hc2L : c2LOf (v1 ⊕ᵥ v2) = c2LOf v1 ⊕ᵥ c2LOf v2 := rfl
  have hc3 : c3Of (v1 ⊕ᵥ v2) = c3Of v1 ⊕ᵥ c3Of v2 := rfl
  unfold evalANF3
  rw [hc0, hc1, hc2S, hc2L, hc3]
  have h1 : xorRange m (fun k => if h : k < m then (c1Of v1 ⊕ᵥ c1Of v2) ⟨k, h⟩ && t ⟨k, h⟩ else false) =
      xor (xorRange m (fun k => if h : k < m then c1Of v1 ⟨k, h⟩ && t ⟨k, h⟩ else false))
          (xorRange m (fun k => if h : k < m then c1Of v2 ⟨k, h⟩ && t ⟨k, h⟩ else false)) := by
    rw [← xorRange_xor]; apply xorRange_congr; intro k hk
    rw [dif_pos hk, dif_pos hk, dif_pos hk]; simp only [vxor]
    cases c1Of v1 ⟨k, hk⟩ <;> cases c1Of v2 ⟨k, hk⟩ <;> cases t ⟨k, hk⟩ <;> rfl
  have h2S : xorRange (m / 2) (fun k => if h : k < m / 2 then (c2SOf v1 ⊕ᵥ c2SOf v2) ⟨k, h⟩ && t ⟨k, by omega⟩ && t ⟨k + m / 2, by omega⟩ else false) =
      xor (xorRange (m / 2) (fun k => if h : k < m / 2 then c2SOf v1 ⟨k, h⟩ && t ⟨k, by omega⟩ && t ⟨k + m / 2, by omega⟩ else false))
          (xorRange (m / 2) (fun k => if h : k < m / 2 then c2SOf v2 ⟨k, h⟩ && t ⟨k, by omega⟩ && t ⟨k + m / 2, by omega⟩ else false)) := by
    rw [← xorRange_xor]; apply xorRange_congr; intro k hk
    rw [dif_pos hk, dif_pos hk, dif_pos hk]; simp only [vxor]
    cases c2SOf v1 ⟨k, hk⟩ <;> cases c2SOf v2 ⟨k, hk⟩ <;> cases t ⟨k, by omega⟩ <;> cases t ⟨k + m / 2, by omega⟩ <;> rfl
  have h2L : xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
        xorRange m (fun k => if hk : k < m then vBlock (c2LOf v1 ⊕ᵥ c2LOf v2) ⟨di, hd⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + (di + 1)) % m, Nat.mod_lt _ (by omega)⟩ else false) else false) =
      xor (xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
            xorRange m (fun k => if hk : k < m then vBlock (c2LOf v1) ⟨di, hd⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + (di + 1)) % m, Nat.mod_lt _ (by omega)⟩ else false) else false))
          (xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
            xorRange m (fun k => if hk : k < m then vBlock (c2LOf v2) ⟨di, hd⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + (di + 1)) % m, Nat.mod_lt _ (by omega)⟩ else false) else false)) := by
    rw [← xorRange_xor]; apply xorRange_congr; intro di hd
    rw [dif_pos hd, dif_pos hd, dif_pos hd, ← xorRange_xor]
    apply xorRange_congr; intro k hk
    rw [dif_pos hk, dif_pos hk, dif_pos hk]; simp only [vBlock, vxor]
    cases c2LOf v1 _ <;> cases c2LOf v2 _ <;> cases t ⟨k, hk⟩ <;> cases t ⟨(k + (di + 1)) % m, Nat.mod_lt _ (by omega)⟩ <;> rfl
  have h3 : xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
        let rep := (allMinReps m).get ⟨idx, hi⟩
        xorRange m (fun k => if hk : k < m then vBlock (c3Of v1 ⊕ᵥ c3Of v2) ⟨idx, hi⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + rep / m) % m, Nat.mod_lt _ (by omega)⟩ && t ⟨(k + rep % m) % m, Nat.mod_lt _ (by omega)⟩ else false) else false) =
      xor (xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
            let rep := (allMinReps m).get ⟨idx, hi⟩
            xorRange m (fun k => if hk : k < m then vBlock (c3Of v1) ⟨idx, hi⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + rep / m) % m, Nat.mod_lt _ (by omega)⟩ && t ⟨(k + rep % m) % m, Nat.mod_lt _ (by omega)⟩ else false) else false))
          (xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
            let rep := (allMinReps m).get ⟨idx, hi⟩
            xorRange m (fun k => if hk : k < m then vBlock (c3Of v2) ⟨idx, hi⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + rep / m) % m, Nat.mod_lt _ (by omega)⟩ && t ⟨(k + rep % m) % m, Nat.mod_lt _ (by omega)⟩ else false) else false)) := by
    rw [← xorRange_xor]; apply xorRange_congr; intro idx hi
    rw [dif_pos hi, dif_pos hi, dif_pos hi, ← xorRange_xor]
    apply xorRange_congr; intro k hk
    rw [dif_pos hk, dif_pos hk, dif_pos hk]; simp only [vBlock, vxor]
    cases c3Of v1 _ <;> cases c3Of v2 _ <;> cases t ⟨k, hk⟩ <;>
      cases t ⟨(k + (allMinReps m).get ⟨idx, hi⟩ / m) % m, Nat.mod_lt _ (by omega)⟩ <;>
      cases t ⟨(k + (allMinReps m).get ⟨idx, hi⟩ % m) % m, Nat.mod_lt _ (by omega)⟩ <;> rfl
  dsimp only
  rw [h1, h2S, h2L, h3]; simp only [vxor]
  exact xor5_distrib _ _ _ _ _ _ _ _ _ _

/-- Exact action of rot on ANF3Vec: simply applies Nback independently to each cyclic orbit! -/
def dANF3 {m : Nat} (v : ANF3Vec m) : ANF3Vec m :=
  let d0 : Vec 1 := vzero
  let d1 : Vec m := Nback (c1Of v)
  let d2S : Vec (m / 2) := Nback (c2SOf v)
  let d2L : Vec ((m / 2 - 1) * m) := fun idx =>
    let di := idx.val / m
    let k := idx.val % m
    if h : di < m / 2 - 1 ∧ k < m then Nback (vBlock (c2LOf v) ⟨di, h.1⟩) ⟨k, h.2⟩ else false
  let d3 : Vec ((allMinReps m).length * m) := fun idx =>
    let oi := idx.val / m
    let k := idx.val % m
    if h : oi < (allMinReps m).length ∧ k < m then Nback (vBlock (c3Of v) ⟨oi, h.1⟩) ⟨k, h.2⟩ else false
  mkANF3 d0 d1 d2S d2L d3

theorem evalANF3_rot_xor {r : Nat} (hr : 1 ≤ r) (v : ANF3Vec (2 ^ r)) (t : Vec (2 ^ r)) :
    let hm : 2 ≤ 2 ^ r := two_le_pow hr
    xor (evalANF3 hm v (rot t)) (evalANF3 hm v t) = evalANF3 hm (dANF3 v) t := by
  intro hm
  let m := 2 ^ r
  have hm_even : m % 2 = 0 := by
    have : r = (r - 1) + 1 := by omega
    dsimp [m]; rw [this, Nat.pow_succ]; omega
  have hm_half : m / 2 + m / 2 = m := by omega
  have hm_pos : 0 < m := by omega
  have hhalf_pos : 0 < m / 2 := by omega
  -- Helper: shifting k in xorRange L by +1 mod L!
  have hshift_xor : ∀ {L : Nat} (hL : 0 < L) (c : Vec L) (P : Fin L → Bool),
      xor (xorRange L (fun k => if hk : k < L then c ⟨k, hk⟩ && P ⟨(k + 1) % L, Nat.mod_lt _ hL⟩ else false))
          (xorRange L (fun k => if hk : k < L then c ⟨k, hk⟩ && P ⟨k, hk⟩ else false)) =
      xorRange L (fun k => if hk : k < L then Nback c ⟨k, hk⟩ && P ⟨k, hk⟩ else false) := by
    intro L hL c P
    have h1 : xorRange L (fun k => if hk : k < L then c ⟨k, hk⟩ && P ⟨(k + 1) % L, Nat.mod_lt _ hL⟩ else false) =
        xorRange L (fun k => if hk : k < L then c ⟨(k + L - 1) % L, Nat.mod_lt _ hL⟩ && P ⟨k, hk⟩ else false) := by
      rw [← xorRange_shift_one hL (fun k => if hk : k < L then c ⟨(k + L - 1) % L, Nat.mod_lt _ hL⟩ && P ⟨k, hk⟩ else false)]
      apply xorRange_congr; intro k hk
      have hlt : (k + 1) % L < L := Nat.mod_lt _ hL
      rw [dif_pos hk, dif_pos hlt]
      have hback : ((k + 1) % L + L - 1) % L = k := by
        by_cases hlast : k + 1 < L
        · rw [Nat.mod_eq_of_lt hlast]
          have : k + 1 + L - 1 = k + L := by omega
          rw [this, Nat.add_mod_right, Nat.mod_eq_of_lt hk]
        · have hkeq : k = L - 1 := by omega
          have : (k + 1) % L = 0 := by rw [show k + 1 = L by omega, Nat.mod_self]
          rw [this, Nat.zero_add, Nat.mod_eq_of_lt (by omega), hkeq]
      have hfin : (⟨((k + 1) % L + L - 1) % L, Nat.mod_lt _ hL⟩ : Fin L) = ⟨k, hk⟩ := Fin.ext hback
      rw [hfin]
    rw [h1, ← xorRange_xor]; apply xorRange_congr; intro k hk
    rw [dif_pos hk, dif_pos hk, dif_pos hk]; simp only [Nback]
    cases c ⟨(k + L - 1) % L, Nat.mod_lt _ hL⟩ <;> cases c ⟨k, hk⟩ <;> cases P ⟨k, hk⟩ <;> rfl
  -- Check each component of dANF3!
  have hd0 : c0Of (dANF3 v) = vzero := by simp [dANF3, mkANF3, c0Of, vsplitL_vappend]
  have hd1 : c1Of (dANF3 v) = Nback (c1Of v) := by simp [dANF3, mkANF3, c1Of, vsplitL_vappend, vsplitR_vappend]
  have hd2S : c2SOf (dANF3 v) = Nback (c2SOf v) := by simp [dANF3, mkANF3, c2SOf, vsplitL_vappend, vsplitR_vappend]
  have hd2L : ∀ di : Fin (m / 2 - 1), vBlock (c2LOf (dANF3 v)) di = Nback (vBlock (c2LOf v) di) := by
    intro di; funext k
    simp only [dANF3, mkANF3, c2LOf, vsplitL_vappend, vsplitR_vappend, vBlock]
    dsimp only
    have hdiv : (di.val * (2 ^ r) + k.val) / (2 ^ r) = di.val := by
      rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left _ _ hm_pos, Nat.div_eq_of_lt k.isLt, Nat.zero_add]
    have hmod : (di.val * (2 ^ r) + k.val) % (2 ^ r) = k.val := by
      rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt k.isLt]
    simp only [hdiv, hmod]
    rw [dif_pos ⟨di.isLt, k.isLt⟩]
  have hd3 : ∀ oi : Fin (allMinReps m).length, vBlock (c3Of (dANF3 v)) oi = Nback (vBlock (c3Of v) oi) := by
    intro oi; funext k
    simp only [dANF3, mkANF3, c3Of, vsplitR_vappend, vBlock]
    dsimp only
    have hdiv : (oi.val * (2 ^ r) + k.val) / (2 ^ r) = oi.val := by
      rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left _ _ hm_pos, Nat.div_eq_of_lt k.isLt, Nat.zero_add]
    have hmod : (oi.val * (2 ^ r) + k.val) % (2 ^ r) = k.val := by
      rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt k.isLt]
    simp only [hdiv, hmod]
    rw [dif_pos ⟨oi.isLt, k.isLt⟩]
  -- Match each of the 5 degrees!
  have hdeg1 : xor (xorRange m (fun k => if hk : k < m then c1Of v ⟨k, hk⟩ && rot t ⟨k, hk⟩ else false))
                   (xorRange m (fun k => if hk : k < m then c1Of v ⟨k, hk⟩ && t ⟨k, hk⟩ else false)) =
      xorRange m (fun k => if hk : k < m then Nback (c1Of v) ⟨k, hk⟩ && t ⟨k, hk⟩ else false) :=
    hshift_xor hm_pos (c1Of v) t
  have hdeg2S : xor (xorRange (m / 2) (fun k => if hk : k < m / 2 then c2SOf v ⟨k, hk⟩ && rot t ⟨k, by omega⟩ && rot t ⟨k + m / 2, by omega⟩ else false))
                    (xorRange (m / 2) (fun k => if hk : k < m / 2 then c2SOf v ⟨k, hk⟩ && t ⟨k, by omega⟩ && t ⟨k + m / 2, by omega⟩ else false)) =
      xorRange (m / 2) (fun k => if hk : k < m / 2 then Nback (c2SOf v) ⟨k, hk⟩ && t ⟨k, by omega⟩ && t ⟨k + m / 2, by omega⟩ else false) := by
    let P : Fin (m / 2) → Bool := fun k => t ⟨k.val, by omega⟩ && t ⟨k.val + m / 2, by omega⟩
    have hrotP : ∀ k : Nat, (hk : k < m / 2) →
        (rot t ⟨k, by omega⟩ && rot t ⟨k + m / 2, by omega⟩) = P ⟨(k + 1) % (m / 2), Nat.mod_lt _ hhalf_pos⟩ := by
      intro k hk; simp only [rot, P]
      by_cases hlast : k + 1 < m / 2
      · have h0 : (k + 1) % (m / 2) = k + 1 := Nat.mod_eq_of_lt hlast
        have h1 : (k + 1) % (2 ^ r) = k + 1 := Nat.mod_eq_of_lt (by omega)
        have h2 : (k + m / 2 + 1) % (2 ^ r) = k + 1 + m / 2 := by
          rw [show k + m / 2 + 1 = k + 1 + m / 2 by omega, Nat.mod_eq_of_lt (by omega)]
        congr 1
        · congr 1; apply Fin.ext; dsimp; rw [h1, h0]
        · congr 1; apply Fin.ext; dsimp; rw [h2, h0]
      · have h0 : (k + 1) % (m / 2) = 0 := by rw [show k + 1 = m / 2 by omega, Nat.mod_self]
        have h1 : (k + 1) % (2 ^ r) = m / 2 := by rw [show k + 1 = m / 2 by omega, Nat.mod_eq_of_lt (by omega)]
        have h2 : (k + m / 2 + 1) % (2 ^ r) = 0 := by rw [show k + m / 2 + 1 = 2 ^ r by omega, Nat.mod_self]
        rw [Bool.and_comm]
        congr 1
        · congr 1; apply Fin.ext; dsimp; rw [h2, h0]
        · congr 1; apply Fin.ext; dsimp; rw [h1, h0, Nat.zero_add]
    have hlhs : xorRange (m / 2) (fun k => if hk : k < m / 2 then c2SOf v ⟨k, hk⟩ && rot t ⟨k, by omega⟩ && rot t ⟨k + m / 2, by omega⟩ else false) =
        xorRange (m / 2) (fun k => if hk : k < m / 2 then c2SOf v ⟨k, hk⟩ && P ⟨(k + 1) % (m / 2), Nat.mod_lt _ hhalf_pos⟩ else false) := by
      apply xorRange_congr; intro k hk; rw [dif_pos hk, dif_pos hk, Bool.and_assoc, hrotP k hk]
    have hmid : xorRange (m / 2) (fun k => if hk : k < m / 2 then c2SOf v ⟨k, hk⟩ && t ⟨k, by omega⟩ && t ⟨k + m / 2, by omega⟩ else false) =
        xorRange (m / 2) (fun k => if hk : k < m / 2 then c2SOf v ⟨k, hk⟩ && P ⟨k, hk⟩ else false) := by
      apply xorRange_congr; intro k hk; rw [dif_pos hk, dif_pos hk, Bool.and_assoc]
    have hrhs : xorRange (m / 2) (fun k => if hk : k < m / 2 then Nback (c2SOf v) ⟨k, hk⟩ && t ⟨k, by omega⟩ && t ⟨k + m / 2, by omega⟩ else false) =
        xorRange (m / 2) (fun k => if hk : k < m / 2 then Nback (c2SOf v) ⟨k, hk⟩ && P ⟨k, hk⟩ else false) := by
      apply xorRange_congr; intro k hk; rw [dif_pos hk, dif_pos hk, Bool.and_assoc]
    rw [hlhs, hmid, hrhs]; exact hshift_xor hhalf_pos (c2SOf v) P
  have hdeg2L : xor (xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
          xorRange m (fun k => if hk : k < m then vBlock (c2LOf v) ⟨di, hd⟩ ⟨k, hk⟩ && rot t ⟨k, hk⟩ && rot t ⟨(k + (di + 1)) % m, Nat.mod_lt _ hm_pos⟩ else false) else false))
        (xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
          xorRange m (fun k => if hk : k < m then vBlock (c2LOf v) ⟨di, hd⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + (di + 1)) % m, Nat.mod_lt _ hm_pos⟩ else false) else false)) =
      xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
          xorRange m (fun k => if hk : k < m then Nback (vBlock (c2LOf v) ⟨di, hd⟩) ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + (di + 1)) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) := by
    rw [← xorRange_xor]; apply xorRange_congr; intro di hd
    rw [dif_pos hd, dif_pos hd, dif_pos hd]
    let P : Fin m → Bool := fun k => t k && t ⟨(k.val + (di + 1)) % m, Nat.mod_lt _ hm_pos⟩
    have hrotP : ∀ k : Nat, (hk : k < m) →
        (rot t ⟨k, hk⟩ && rot t ⟨(k + (di + 1)) % m, Nat.mod_lt _ hm_pos⟩) = P ⟨(k + 1) % m, Nat.mod_lt _ hm_pos⟩ := by
      intro k hk; simp only [rot, P]
      have hmod : ((k + (di + 1)) % (2 ^ r) + 1) % (2 ^ r) = ((k + 1) % (2 ^ r) + (di + 1)) % (2 ^ r) := by
        rw [Nat.add_mod ((k + (di + 1)) % (2 ^ r)), Nat.mod_mod, ← Nat.add_mod]
        rw [Nat.add_mod ((k + 1) % (2 ^ r)), Nat.mod_mod, ← Nat.add_mod]
        congr 1; omega
      congr 1; congr 1; apply Fin.ext; exact hmod
    have hA : xorRange m (fun k => if hk : k < m then vBlock (c2LOf v) ⟨di, hd⟩ ⟨k, hk⟩ && rot t ⟨k, hk⟩ && rot t ⟨(k + (di + 1)) % m, Nat.mod_lt _ hm_pos⟩ else false) =
        xorRange m (fun k => if hk : k < m then vBlock (c2LOf v) ⟨di, hd⟩ ⟨k, hk⟩ && P ⟨(k + 1) % m, Nat.mod_lt _ hm_pos⟩ else false) := by
      apply xorRange_congr; intro k hk; rw [dif_pos hk, dif_pos hk, Bool.and_assoc, hrotP k hk]
    have hB : xorRange m (fun k => if hk : k < m then vBlock (c2LOf v) ⟨di, hd⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + (di + 1)) % m, Nat.mod_lt _ hm_pos⟩ else false) =
        xorRange m (fun k => if hk : k < m then vBlock (c2LOf v) ⟨di, hd⟩ ⟨k, hk⟩ && P ⟨k, hk⟩ else false) := by
      apply xorRange_congr; intro k hk; rw [dif_pos hk, dif_pos hk, Bool.and_assoc]
    have hC : xorRange m (fun k => if hk : k < m then Nback (vBlock (c2LOf v) ⟨di, hd⟩) ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + (di + 1)) % m, Nat.mod_lt _ hm_pos⟩ else false) =
        xorRange m (fun k => if hk : k < m then Nback (vBlock (c2LOf v) ⟨di, hd⟩) ⟨k, hk⟩ && P ⟨k, hk⟩ else false) := by
      apply xorRange_congr; intro k hk; rw [dif_pos hk, dif_pos hk, Bool.and_assoc]
    rw [hA, hB, hC]; exact hshift_xor hm_pos (vBlock (c2LOf v) ⟨di, hd⟩) P
  have hdeg3 : xor (xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
          let rep := (allMinReps m).get ⟨idx, hi⟩
          xorRange m (fun k => if hk : k < m then vBlock (c3Of v) ⟨idx, hi⟩ ⟨k, hk⟩ && rot t ⟨k, hk⟩ && rot t ⟨(k + rep / m) % m, Nat.mod_lt _ hm_pos⟩ && rot t ⟨(k + rep % m) % m, Nat.mod_lt _ hm_pos⟩ else false) else false))
        (xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
          let rep := (allMinReps m).get ⟨idx, hi⟩
          xorRange m (fun k => if hk : k < m then vBlock (c3Of v) ⟨idx, hi⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + rep / m) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(k + rep % m) % m, Nat.mod_lt _ hm_pos⟩ else false) else false)) =
      xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
          let rep := (allMinReps m).get ⟨idx, hi⟩
          xorRange m (fun k => if hk : k < m then Nback (vBlock (c3Of v) ⟨idx, hi⟩) ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + rep / m) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(k + rep % m) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) := by
    rw [← xorRange_xor]; apply xorRange_congr; intro idx hi
    rw [dif_pos hi, dif_pos hi, dif_pos hi]
    let rep := (allMinReps m).get ⟨idx, hi⟩
    let P : Fin m → Bool := fun k =>
      t k && t ⟨(k.val + rep / m) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(k.val + rep % m) % m, Nat.mod_lt _ hm_pos⟩
    have hrotP : ∀ k : Nat, (hk : k < m) →
        (rot t ⟨k, hk⟩ && rot t ⟨(k + rep / m) % m, Nat.mod_lt _ hm_pos⟩ && rot t ⟨(k + rep % m) % m, Nat.mod_lt _ hm_pos⟩) =
        P ⟨(k + 1) % m, Nat.mod_lt _ hm_pos⟩ := by
      intro k hk; simp only [rot, P]
      have hmod1 : ((k + rep / m) % (2 ^ r) + 1) % (2 ^ r) = ((k + 1) % (2 ^ r) + rep / m) % (2 ^ r) := by
        rw [Nat.add_mod ((k + rep / m) % (2 ^ r)), Nat.mod_mod, ← Nat.add_mod]
        rw [Nat.add_mod ((k + 1) % (2 ^ r)), Nat.mod_mod, ← Nat.add_mod]; congr 1; omega
      have hmod2 : ((k + rep % m) % (2 ^ r) + 1) % (2 ^ r) = ((k + 1) % (2 ^ r) + rep % m) % (2 ^ r) := by
        rw [Nat.add_mod ((k + rep % m) % (2 ^ r)), Nat.mod_mod, ← Nat.add_mod]
        rw [Nat.add_mod ((k + 1) % (2 ^ r)), Nat.mod_mod, ← Nat.add_mod]; congr 1; omega
      congr 1
      · congr 1; congr 1; apply Fin.ext; exact hmod1
      · congr 1; apply Fin.ext; exact hmod2
    have hA : xorRange m (fun k => if hk : k < m then vBlock (c3Of v) ⟨idx, hi⟩ ⟨k, hk⟩ && rot t ⟨k, hk⟩ && rot t ⟨(k + rep / m) % m, Nat.mod_lt _ hm_pos⟩ && rot t ⟨(k + rep % m) % m, Nat.mod_lt _ hm_pos⟩ else false) =
        xorRange m (fun k => if hk : k < m then vBlock (c3Of v) ⟨idx, hi⟩ ⟨k, hk⟩ && P ⟨(k + 1) % m, Nat.mod_lt _ hm_pos⟩ else false) := by
      apply xorRange_congr; intro k hk; rw [dif_pos hk, dif_pos hk, Bool.and_assoc, Bool.and_assoc, ← Bool.and_assoc (rot t ⟨k, hk⟩), hrotP k hk]
    have hB : xorRange m (fun k => if hk : k < m then vBlock (c3Of v) ⟨idx, hi⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + rep / m) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(k + rep % m) % m, Nat.mod_lt _ hm_pos⟩ else false) =
        xorRange m (fun k => if hk : k < m then vBlock (c3Of v) ⟨idx, hi⟩ ⟨k, hk⟩ && P ⟨k, hk⟩ else false) := by
      apply xorRange_congr; intro k hk; rw [dif_pos hk, dif_pos hk, Bool.and_assoc, Bool.and_assoc, ← Bool.and_assoc (t ⟨k, hk⟩)]
    have hC : xorRange m (fun k => if hk : k < m then Nback (vBlock (c3Of v) ⟨idx, hi⟩) ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + rep / m) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(k + rep % m) % m, Nat.mod_lt _ hm_pos⟩ else false) =
        xorRange m (fun k => if hk : k < m then Nback (vBlock (c3Of v) ⟨idx, hi⟩) ⟨k, hk⟩ && P ⟨k, hk⟩ else false) := by
      apply xorRange_congr; intro k hk; rw [dif_pos hk, dif_pos hk, Bool.and_assoc, Bool.and_assoc, ← Bool.and_assoc (t ⟨k, hk⟩)]
    rw [hA, hB, hC]; exact hshift_xor hm_pos (vBlock (c3Of v) ⟨idx, hi⟩) P
  -- Assemble all 5 degrees!
  unfold evalANF3; dsimp only
  rw [hd0, hd1, hd2S]
  have hd2L_eq : xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
      xorRange m (fun k => if hk : k < m then vBlock (c2LOf (dANF3 v)) ⟨di, hd⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + (di + 1)) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) =
      xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
      xorRange m (fun k => if hk : k < m then Nback (vBlock (c2LOf v) ⟨di, hd⟩) ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + (di + 1)) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) := by
    apply xorRange_congr; intro di hd; rw [dif_pos hd, dif_pos hd, hd2L ⟨di, hd⟩]
  have hd3_eq : xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
      let rep := (allMinReps m).get ⟨idx, hi⟩
      xorRange m (fun k => if hk : k < m then vBlock (c3Of (dANF3 v)) ⟨idx, hi⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + rep / m) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(k + rep % m) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) =
      xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
      let rep := (allMinReps m).get ⟨idx, hi⟩
      xorRange m (fun k => if hk : k < m then Nback (vBlock (c3Of v) ⟨idx, hi⟩) ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + rep / m) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(k + rep % m) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) := by
    apply xorRange_congr; intro idx hi; rw [dif_pos hi, dif_pos hi, hd3 ⟨idx, hi⟩]
  rw [hd2L_eq, hd3_eq, ← hdeg1, ← hdeg2S, ← hdeg2L, ← hdeg3]
  simp only [vzero]
  rw [← Bool.xor_self (c0Of v ⟨0, by omega⟩)]
  exact (xor5_distrib _ _ _ _ _ _ _ _ _ _).symm

/-- Unit-weight, pair-weight, and triple-weight indicator vectors on Vec m. -/
def vecE1 {m : Nat} (a : Nat) : Vec m := fun i => decide (i.val = a)
def vecE2 {m : Nat} (a b : Nat) : Vec m := fun i => decide (i.val = a) || decide (i.val = b)
def vecE3 {m : Nat} (a b c : Nat) : Vec m := fun i => decide (i.val = a) || decide (i.val = b) || decide (i.val = c)

/-- Uniqueness of ANF3Vec: evalANF3 hm v = 0 everywhere implies v = 0! -/
theorem evalANF3_eq_zero_imp {r : Nat} (hr : 1 ≤ r) (v : ANF3Vec (2 ^ r))
    (hzero : ∀ t : Vec (2 ^ r), evalANF3 (two_le_pow hr) v t = false) :
    v = vzero := by
  let m := 2 ^ r
  have hm : 2 ≤ m := two_le_pow hr
  have hm_even : m % 2 = 0 := by
    have : r = (r - 1) + 1 := by omega
    dsimp [m]; rw [this, Nat.pow_succ]; omega
  have hm_pos : 0 < m := by omega
  have hm_half : m / 2 + m / 2 = m := by omega
  have hhalf_pos : 0 < m / 2 := by omega
  -- Helper: get element of allMinReps is a good pair with isMinOrbitRep = true!
  have hrep_props : ∀ idx : Fin (allMinReps m).length,
      let rep := (allMinReps m).get idx
      rep < m * m ∧ isMinOrbitRep m (rep / m) (rep % m) = true ∧ isGoodPair m (rep / m) (rep % m) = true := by
    intro idx
    have hmem : (allMinReps m).get idx ∈ allMinReps m := List.get_mem _ _
    dsimp [allMinReps] at hmem; rw [List.mem_filter] at hmem
    have hgood : isGoodPair m ((allMinReps m).get idx / m) ((allMinReps m).get idx % m) = true := by
      have hmin := hmem.2; simp only [isMinOrbitRep, Bool.and_eq_true] at hmin; exact hmin.1.1.1.1.1
    exact ⟨List.mem_range.mp hmem.1, hmem.2, hgood⟩
  -- 1. Degree 0: test t = vzero!
  have hc0 : c0Of v = vzero := by
    have h0 := hzero vzero
    unfold evalANF3 at h0; dsimp only at h0
    have hz1 : xorRange m (fun k => if h : k < m then c1Of v ⟨k, h⟩ && (vzero : Vec m) ⟨k, h⟩ else false) = false := by
      rw [xorRange_congr m _ (fun _ => false) (fun k hk => by rw [dif_pos hk]; simp [vzero]), xorRange_false]
    have hz2S : xorRange (m / 2) (fun k => if h : k < m / 2 then c2SOf v ⟨k, h⟩ && (vzero : Vec m) ⟨k, by omega⟩ && (vzero : Vec m) ⟨k + m / 2, by omega⟩ else false) = false := by
      rw [xorRange_congr (m / 2) _ (fun _ => false) (fun k hk => by rw [dif_pos hk]; simp [vzero]), xorRange_false]
    have hz2L : xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
        xorRange m (fun k => if hk : k < m then vBlock (c2LOf v) ⟨di, hd⟩ ⟨k, hk⟩ && (vzero : Vec m) ⟨k, hk⟩ && (vzero : Vec m) ⟨(k + (di + 1)) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) = false := by
      rw [xorRange_congr (m / 2 - 1) _ (fun _ => false) (fun di hd => by
        rw [dif_pos hd, xorRange_congr m _ (fun _ => false) (fun k hk => by rw [dif_pos hk]; simp [vzero]), xorRange_false]), xorRange_false]
    have hz3 : xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
        let rep := (allMinReps m).get ⟨idx, hi⟩
        xorRange m (fun k => if hk : k < m then vBlock (c3Of v) ⟨idx, hi⟩ ⟨k, hk⟩ && (vzero : Vec m) ⟨k, hk⟩ && (vzero : Vec m) ⟨(k + rep / m) % m, Nat.mod_lt _ hm_pos⟩ && (vzero : Vec m) ⟨(k + rep % m) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) = false := by
      rw [xorRange_congr _ _ (fun _ => false) (fun idx hi => by
        rw [dif_pos hi, xorRange_congr m _ (fun _ => false) (fun k hk => by rw [dif_pos hk]; simp [vzero]), xorRange_false]), xorRange_false]
    rw [hz1, hz2S, hz2L, hz3] at h0
    simp only [Bool.xor_false] at h0
    funext i; rcases i with ⟨i, hi⟩; match i with | 0 => exact h0 | _ + 1 => omega
  -- 2. Degree 1: test t = vecE1 a!
  have hc1 : c1Of v = vzero := by
    funext a
    have ha := hzero (vecE1 a.val)
    unfold evalANF3 at ha; dsimp only at ha
    rw [hc0] at ha
    have hz1 : xorRange m (fun k => if h : k < m then c1Of v ⟨k, h⟩ && vecE1 a.val ⟨k, h⟩ else false) = c1Of v a := by
      have hc : xorRange m (fun k => if h : k < m then c1Of v ⟨k, h⟩ && vecE1 a.val ⟨k, h⟩ else false) =
          xorRange m (fun k => if k = a.val then c1Of v a else false) := by
        apply xorRange_congr; intro k hk
        rw [dif_pos hk]; dsimp only [vecE1]
        by_cases hka : k = a.val
        · subst hka; simp
        · simp [hka]
      rw [hc, xorRange_single m a.val a.isLt]
    have hz2S : xorRange (m / 2) (fun k => if h : k < m / 2 then c2SOf v ⟨k, h⟩ && vecE1 a.val ⟨k, by change k < m; omega⟩ && vecE1 a.val ⟨k + m / 2, by change k + m / 2 < m; omega⟩ else false) = false := by
      rw [xorRange_congr (m / 2) _ (fun _ => false) (fun k hk => by
        rw [dif_pos hk]; dsimp only [vecE1]
        by_cases h1 : k = a.val
        · have h2 : k + m / 2 ≠ a.val := by omega
          rw [decide_eq_false h2, Bool.and_false]
        · rw [decide_eq_false h1, Bool.and_false, Bool.false_and]), xorRange_false]
    have hz2L : xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
        xorRange m (fun k => if hk : k < m then vBlock (c2LOf v) ⟨di, hd⟩ ⟨k, hk⟩ && vecE1 a.val ⟨k, hk⟩ && vecE1 a.val ⟨(k + (di + 1)) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) = false := by
      rw [xorRange_congr (m / 2 - 1) _ (fun _ => false) (fun di hd => by
        rw [dif_pos hd, xorRange_congr m _ (fun _ => false) (fun k hk => by
          rw [dif_pos hk]; dsimp only [vecE1]
          have hne : (k + (di + 1)) % m ≠ k := by
            by_cases hlt : k + (di + 1) < m
            · rw [Nat.mod_eq_of_lt hlt]; omega
            · have : (k + (di + 1)) % m = k + (di + 1) - m := by
                conv => lhs; rw [show k + (di + 1) = (k + (di + 1) - m) + m by omega]
                rw [Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
              rw [this]; omega
          by_cases h1 : k = a.val
          · subst h1; simp [hne]
          · simp [h1]), xorRange_false]), xorRange_false]
    have hz3 : xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
        let rep := (allMinReps m).get ⟨idx, hi⟩
        xorRange m (fun k => if hk : k < m then vBlock (c3Of v) ⟨idx, hi⟩ ⟨k, hk⟩ && vecE1 a.val ⟨k, hk⟩ && vecE1 a.val ⟨(k + rep / m) % m, Nat.mod_lt _ hm_pos⟩ && vecE1 a.val ⟨(k + rep % m) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) = false := by
      rw [xorRange_congr _ _ (fun _ => false) (fun idx hi => by
        rw [dif_pos hi, xorRange_congr m _ (fun _ => false) (fun k hk => by
          rw [dif_pos hk]; dsimp only [vecE1]
          have hgp := (hrep_props ⟨idx, hi⟩).2.2
          simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hgp
          have hne : (k + (allMinReps m).get ⟨idx, hi⟩ / m) % m ≠ k := by
            by_cases hlt : k + (allMinReps m).get ⟨idx, hi⟩ / m < m
            · rw [Nat.mod_eq_of_lt hlt]; omega
            · have : (k + (allMinReps m).get ⟨idx, hi⟩ / m) % m = k + (allMinReps m).get ⟨idx, hi⟩ / m - m := by
                conv => lhs; rw [show k + (allMinReps m).get ⟨idx, hi⟩ / m = (k + (allMinReps m).get ⟨idx, hi⟩ / m - m) + m by omega]
                rw [Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
              rw [this]; omega
          by_cases h1 : k = a.val
          · subst h1; dsimp only [m] at hne ⊢; rw [decide_eq_false hne, Bool.and_false, Bool.false_and]
          · rw [decide_eq_false h1, Bool.and_false, Bool.false_and, Bool.false_and]), xorRange_false]), xorRange_false]
    rw [hz1, hz2S, hz2L, hz3] at ha
    simpa [vzero] using ha
  -- Helper: on any 2-element vector vecE2 x y, EVERY degree-3 term vanishes!
  have hdeg3_van_E2 : ∀ x y : Nat,
      xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
        let rep := (allMinReps m).get ⟨idx, hi⟩
        xorRange m (fun k => if hk : k < m then vBlock (c3Of v) ⟨idx, hi⟩ ⟨k, hk⟩ && vecE2 x y ⟨k, hk⟩ && vecE2 x y ⟨(k + rep / m) % m, Nat.mod_lt _ hm_pos⟩ && vecE2 x y ⟨(k + rep % m) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) = false := by
    intro x y
    rw [xorRange_congr _ _ (fun _ => false) (fun idx hi => by
      rw [dif_pos hi, xorRange_congr m _ (fun _ => false) (fun k hk => by
        rw [dif_pos hk]; dsimp only [vecE2]
        let a := (allMinReps m).get ⟨idx, hi⟩ / m
        let b := (allMinReps m).get ⟨idx, hi⟩ % m
        have hgp := (hrep_props ⟨idx, hi⟩).2.2
        simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hgp
        have ha_pos : 0 < a := hgp.1.1.1.1
        have hb_pos : 0 < b := hgp.1.1.1.2
        have ha_lt : a < m := hgp.1.1.2
        have hb_lt : b < m := hgp.1.2
        have hab_ne : a ≠ b := hgp.2
        -- The 3 indices k, (k+a)%m, (k+b)%m are pairwise distinct, so they can't all lie in {x, y}!
        have hne1 : (k + a) % m ≠ k := by
          by_cases hlt : k + a < m
          · rw [Nat.mod_eq_of_lt hlt]; omega
          · have : (k + a) % m = k + a - m := by
              conv => lhs; rw [show k + a = (k + a - m) + m by omega]
              rw [Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
            rw [this]; omega
        have hne2 : (k + b) % m ≠ k := by
          by_cases hlt : k + b < m
          · rw [Nat.mod_eq_of_lt hlt]; omega
          · have : (k + b) % m = k + b - m := by
              conv => lhs; rw [show k + b = (k + b - m) + m by omega]
              rw [Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
            rw [this]; omega
        have hne3 : (k + a) % m ≠ (k + b) % m := by
          intro heq
          have hsub : ∀ u : Nat, u < m → (k + u) % m = if k + u < m then k + u else k + u - m := by
            intro u hu; by_cases h : k + u < m
            · rw [if_pos h, Nat.mod_eq_of_lt h]
            · rw [if_neg h]; conv => lhs; rw [show k + u = (k + u - m) + m by omega]
              rw [Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
          rw [hsub a ha_lt, hsub b hb_lt] at heq
          by_cases h1 : k + a < m <;> by_cases h2 : k + b < m <;> simp_all <;> omega
        change (vBlock (c3Of v) ⟨idx, hi⟩ ⟨k, hk⟩ && (decide (k = x) || decide (k = y)) &&
                (decide ((k + a) % m = x) || decide ((k + a) % m = y)) &&
                (decide ((k + b) % m = x) || decide ((k + b) % m = y))) = false
        by_cases hk1 : k = x <;> by_cases hk2 : k = y <;>
          by_cases ha1 : (k + a) % m = x <;> by_cases ha2 : (k + a) % m = y <;>
          by_cases hb1 : (k + b) % m = x <;> by_cases hb2 : (k + b) % m = y <;>
          simp_all), xorRange_false]), xorRange_false]
  -- 3. Degree 2 short: test t = vecE2 k0 (k0 + m / 2)!
  have hc2S : c2SOf v = vzero := by
    funext k0
    have hk0 := hzero (vecE2 k0.val (k0.val + m / 2))
    unfold evalANF3 at hk0; dsimp only at hk0
    rw [hc0, hc1, hdeg3_van_E2] at hk0
    have hz1 : xorRange m (fun k => if h : k < m then (vzero : Vec m) ⟨k, h⟩ && vecE2 k0.val (k0.val + m / 2) ⟨k, h⟩ else false) = false := by
      rw [xorRange_congr m _ (fun _ => false) (fun k hk => by rw [dif_pos hk]; rfl), xorRange_false]
    have hz2S : xorRange (m / 2) (fun k => if h : k < m / 2 then c2SOf v ⟨k, h⟩ && vecE2 k0.val (k0.val + m / 2) ⟨k, by change k < m; omega⟩ && vecE2 k0.val (k0.val + m / 2) ⟨k + m / 2, by change k + m / 2 < m; omega⟩ else false) = c2SOf v k0 := by
      have hc : xorRange (m / 2) (fun k => if h : k < m / 2 then c2SOf v ⟨k, h⟩ && vecE2 k0.val (k0.val + m / 2) ⟨k, by change k < m; omega⟩ && vecE2 k0.val (k0.val + m / 2) ⟨k + m / 2, by change k + m / 2 < m; omega⟩ else false) =
          xorRange (m / 2) (fun k => if k = k0.val then c2SOf v k0 else false) := by
        apply xorRange_congr; intro k hk; rw [dif_pos hk]; dsimp only [vecE2]
        by_cases heq : k = k0.val
        · subst heq; simp
        · have h1 : k ≠ k0.val + m / 2 := by omega
          simp [heq, h1]
      rw [hc, xorRange_single (m / 2) k0.val k0.isLt]
    have hz2L : xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
        xorRange m (fun k => if hk : k < m then vBlock (c2LOf v) ⟨di, hd⟩ ⟨k, hk⟩ && vecE2 k0.val (k0.val + m / 2) ⟨k, hk⟩ && vecE2 k0.val (k0.val + m / 2) ⟨(k + (di + 1)) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) = false := by
      rw [xorRange_congr (m / 2 - 1) _ (fun _ => false) (fun di hd => by
        rw [dif_pos hd, xorRange_congr m _ (fun _ => false) (fun k hk => by
          rw [dif_pos hk]; dsimp only [vecE2]
          by_cases h1 : k = k0.val
          · subst h1
            have hmod : (k0.val + (di + 1)) % m = k0.val + (di + 1) := Nat.mod_eq_of_lt (by omega)
            rw [hmod]; simp [show k0.val + (di + 1) ≠ k0.val by omega, show k0.val + (di + 1) ≠ k0.val + m / 2 by omega]
          · by_cases h2 : k = k0.val + m / 2
            · subst h2
              have hne1 : (k0.val + m / 2 + (di + 1)) % m ≠ k0.val := by
                by_cases hlt : k0.val + m / 2 + (di + 1) < m
                · rw [Nat.mod_eq_of_lt hlt]; omega
                · have : (k0.val + m / 2 + (di + 1)) % m = k0.val + m / 2 + (di + 1) - m := by
                    conv => lhs; rw [show k0.val + m / 2 + (di + 1) = (k0.val + m / 2 + (di + 1) - m) + m by omega]
                    rw [Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
                  rw [this]; omega
              have hne2 : (k0.val + m / 2 + (di + 1)) % m ≠ k0.val + m / 2 := by
                by_cases hlt : k0.val + m / 2 + (di + 1) < m
                · rw [Nat.mod_eq_of_lt hlt]; omega
                · have : (k0.val + m / 2 + (di + 1)) % m = k0.val + m / 2 + (di + 1) - m := by
                    conv => lhs; rw [show k0.val + m / 2 + (di + 1) = (k0.val + m / 2 + (di + 1) - m) + m by omega]
                    rw [Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
                  rw [this]; omega
              simp [hne1, hne2]
            · simp [h1, h2]), xorRange_false]), xorRange_false]
    rw [hz1, hz2S, hz2L] at hk0
    simpa [vzero] using hk0
  -- 4. Degree 2 long: test t = vecE2 k0 ((k0 + (di0 + 1)) % m)!
  have hc2L : c2LOf v = vzero := by
    have hblk : ∀ di0 : Fin (m / 2 - 1), ∀ k0 : Fin m, vBlock (c2LOf v) di0 k0 = false := by
      intro di0 k0
      let y0 := (k0.val + (di0.val + 1)) % m
      have hy0_lt : y0 < m := Nat.mod_lt _ hm_pos
      have hk0 := hzero (vecE2 k0.val y0)
      unfold evalANF3 at hk0; dsimp only at hk0
      rw [hc0, hc1, hc2S, hdeg3_van_E2] at hk0
      have hz1 : xorRange m (fun k => if h : k < m then (vzero : Vec m) ⟨k, h⟩ && vecE2 k0.val y0 ⟨k, h⟩ else false) = false := by
        rw [xorRange_congr m _ (fun _ => false) (fun k hk => by rw [dif_pos hk]; rfl), xorRange_false]
      have hz2S : xorRange (m / 2) (fun k => if h : k < m / 2 then (vzero : Vec (m / 2)) ⟨k, h⟩ && vecE2 k0.val y0 ⟨k, by change k < m; omega⟩ && vecE2 k0.val y0 ⟨k + m / 2, by change k + m / 2 < m; omega⟩ else false) = false := by
        rw [xorRange_congr (m / 2) _ (fun _ => false) (fun k hk => by rw [dif_pos hk]; rfl), xorRange_false]
      have huniq_pair : ∀ di k : Nat, di < m / 2 - 1 → k < m →
          (k = k0.val ∨ k = y0) → ((k + (di + 1)) % m = k0.val ∨ (k + (di + 1)) % m = y0) →
          di = di0.val ∧ k = k0.val := by
        intro di k hdi hk h1 h2
        have hsub : ∀ a b : Nat, a < m → b < m → (a + b) % m = if a + b < m then a + b else a + b - m := by
          intro a b ha hb; by_cases h : a + b < m
          · rw [if_pos h, Nat.mod_eq_of_lt h]
          · rw [if_neg h]; conv => lhs; rw [show a + b = (a + b - m) + m by omega]
            rw [Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
        have hy0_eq : y0 = if k0.val + (di0.val + 1) < m then k0.val + (di0.val + 1) else k0.val + (di0.val + 1) - m :=
          hsub k0.val (di0.val + 1) k0.isLt (by omega)
        have hkd_eq : (k + (di + 1)) % m = if k + (di + 1) < m then k + (di + 1) else k + (di + 1) - m :=
          hsub k (di + 1) hk (by omega)
        rcases h1 with rfl | rfl <;> rcases h2 with h2' | h2'
        · rw [hkd_eq] at h2'; split at h2' <;> omega
        · rw [hkd_eq, hy0_eq] at h2'; split at h2' <;> split at h2' <;> omega
        · rw [hkd_eq, hy0_eq] at h2'; split at h2' <;> split at h2' <;> omega
        · rw [hkd_eq] at h2'; split at h2' <;> omega
      have hz2L : xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
          xorRange m (fun k => if hk : k < m then vBlock (c2LOf v) ⟨di, hd⟩ ⟨k, hk⟩ && vecE2 k0.val y0 ⟨k, hk⟩ && vecE2 k0.val y0 ⟨(k + (di + 1)) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) =
          vBlock (c2LOf v) di0 k0 := by
        have hout : xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
            xorRange m (fun k => if hk : k < m then vBlock (c2LOf v) ⟨di, hd⟩ ⟨k, hk⟩ && vecE2 k0.val y0 ⟨k, hk⟩ && vecE2 k0.val y0 ⟨(k + (di + 1)) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) =
            xorRange (m / 2 - 1) (fun di => if di = di0.val then vBlock (c2LOf v) di0 k0 else false) := by
          apply xorRange_congr; intro di hd; rw [dif_pos hd]
          by_cases hdeq : di = di0.val
          · subst hdeq; rw [if_pos rfl]
            have hin : xorRange m (fun k => if hk : k < m then vBlock (c2LOf v) ⟨di0.val, hd⟩ ⟨k, hk⟩ && vecE2 k0.val y0 ⟨k, hk⟩ && vecE2 k0.val y0 ⟨(k + (di0.val + 1)) % m, Nat.mod_lt _ hm_pos⟩ else false) =
                xorRange m (fun k => if k = k0.val then vBlock (c2LOf v) di0 k0 else false) := by
              apply xorRange_congr; intro k hk; rw [dif_pos hk]
              by_cases hkeq : k = k0.val
              · subst hkeq; simp [vecE2, y0]
              · rw [if_neg hkeq]; dsimp only [vecE2]
                by_cases h1 : k = k0.val ∨ k = y0
                · by_cases h2 : (k + (di0.val + 1)) % m = k0.val ∨ (k + (di0.val + 1)) % m = y0
                  · exact False.elim (hkeq (huniq_pair di0.val k hd hk h1 h2).2)
                  · rcases not_or.mp h2 with ⟨ha, hb⟩; simp [ha, hb]
                · rcases not_or.mp h1 with ⟨ha, hb⟩; simp [ha, hb]
            rw [hin, xorRange_single m k0.val k0.isLt]
          · rw [if_neg hdeq]
            rw [xorRange_congr m _ (fun _ => false) (fun k hk => by
              rw [dif_pos hk]; dsimp only [vecE2]
              by_cases h1 : k = k0.val ∨ k = y0
              · by_cases h2 : (k + (di + 1)) % m = k0.val ∨ (k + (di + 1)) % m = y0
                · exact False.elim (hdeq (huniq_pair di k hd hk h1 h2).1)
                · rcases not_or.mp h2 with ⟨ha, hb⟩; simp [ha, hb]
              · rcases not_or.mp h1 with ⟨ha, hb⟩; simp [ha, hb]), xorRange_false]
        rw [hout, xorRange_single (m / 2 - 1) di0.val di0.isLt]
      rw [hz1, hz2S, hz2L] at hk0
      simpa [vzero] using hk0
    funext idx
    have hdi : idx.val / m < m / 2 - 1 := Nat.div_lt_of_lt_mul (Nat.lt_of_lt_of_eq idx.isLt (Nat.mul_comm _ _))
    have hk : idx.val % m < m := Nat.mod_lt idx.val hm_pos
    have h0 := hblk ⟨idx.val / m, hdi⟩ ⟨idx.val % m, hk⟩
    simp only [vBlock] at h0
    have hdm : idx.val / m * m + idx.val % m = idx.val := by rw [Nat.mul_comm]; exact Nat.div_add_mod idx.val m
    have hfin : (⟨idx.val / m * m + idx.val % m, by rw [hdm]; exact idx.isLt⟩ : Fin ((m / 2 - 1) * m)) = idx :=
      Fin.ext hdm
    rw [hfin] at h0; exact h0
  -- 5. Degree 3: test t = vecE3 k0 ((k0 + a0) % m) ((k0 + b0) % m) and use exists_unique_minRep!
  have hc3 : c3Of v = vzero := by
    have hblk : ∀ idx0 : Fin (allMinReps m).length, ∀ k0 : Fin m, vBlock (c3Of v) idx0 k0 = false := by
      intro idx0 k0
      let rep0 := (allMinReps m).get idx0
      let a0 := rep0 / m
      let b0 := rep0 % m
      have ⟨hrep0_lt, hmin0, hgood0⟩ := hrep_props idx0
      have hgood0' := hgood0
      simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hgood0'
      let x0 := k0.val
      let y0 := (k0.val + a0) % m
      let z0 := (k0.val + b0) % m
      have hk0 := hzero (vecE3 x0 y0 z0)
      unfold evalANF3 at hk0; dsimp only at hk0
      rw [hc0, hc1, hc2S, hc2L] at hk0
      have hz1 : xorRange m (fun k => if h : k < m then (vzero : Vec m) ⟨k, h⟩ && vecE3 x0 y0 z0 ⟨k, h⟩ else false) = false := by
        rw [xorRange_congr m _ (fun _ => false) (fun k hk => by rw [dif_pos hk]; rfl), xorRange_false]
      have hz2S : xorRange (m / 2) (fun k => if h : k < m / 2 then (vzero : Vec (m / 2)) ⟨k, h⟩ && vecE3 x0 y0 z0 ⟨k, by change k < m; omega⟩ && vecE3 x0 y0 z0 ⟨k + m / 2, by change k + m / 2 < m; omega⟩ else false) = false := by
        rw [xorRange_congr (m / 2) _ (fun _ => false) (fun k hk => by rw [dif_pos hk]; rfl), xorRange_false]
      have hz2L : xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
          xorRange m (fun k => if hk : k < m then vBlock (vzero : Vec ((m / 2 - 1) * m)) ⟨di, hd⟩ ⟨k, hk⟩ && vecE3 x0 y0 z0 ⟨k, hk⟩ && vecE3 x0 y0 z0 ⟨(k + (di + 1)) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) = false := by
        rw [xorRange_congr (m / 2 - 1) _ (fun _ => false) (fun di hd => by
          rw [dif_pos hd, xorRange_congr m _ (fun _ => false) (fun k hk => by rw [dif_pos hk]; rfl), xorRange_false]), xorRange_false]
      -- Uniqueness of the triple {x0, y0, z0} among all (idx, k) via exists_unique_minRep!
      have huniq_triple : ∀ idx : Fin (allMinReps m).length, ∀ k : Nat, k < m →
          let rep := (allMinReps m).get idx
          let a := rep / m
          let b := rep % m
          (k = x0 ∨ k = y0 ∨ k = z0) →
          ((k + a) % m = x0 ∨ (k + a) % m = y0 ∨ (k + a) % m = z0) →
          ((k + b) % m = x0 ∨ (k + b) % m = y0 ∨ (k + b) % m = z0) →
          idx = idx0 ∧ k = k0.val := by
        intro idx k hk rep a b h1 h2 h3
        have ⟨hrep_lt, hmin, hgood⟩ := hrep_props idx
        have hgood' := hgood
        simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hgood'
        -- The 3 points k, (k+a)%m, (k+b)%m are distinct and lie in {x0, y0, z0}, so subtracting k mod m
        -- maps (a, b) to one of the 6 S_3-conjugates of (a0, b0)!
        have hsub_mod : ∀ u w : Nat, u < m → w < m → (((u + w) % m) + m - u) % m = w := by
          intro u w hu hw
          by_cases h : u + w < m
          · rw [Nat.mod_eq_of_lt h, show u + w + m - u = w + m by omega, Nat.add_mod_right, Nat.mod_eq_of_lt hw]
          · have hmod : (u + w) % m = u + w - m := by
              conv => lhs; rw [show u + w = (u + w - m) + m by omega]
              rw [Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
            rw [hmod, show u + w - m + m - u = w by omega, Nat.mod_eq_of_lt hw]
        have hdist3 : (k + a) % m ≠ k ∧ (k + b) % m ≠ k ∧ (k + a) % m ≠ (k + b) % m := by
          have ha_pos : 0 < a := hgood'.1.1.1.1
          have hb_pos : 0 < b := hgood'.1.1.1.2
          have ha_lt : a < m := hgood'.1.1.2
          have hb_lt : b < m := hgood'.1.2
          have hab_ne : a ≠ b := hgood'.2
          have hadd : ∀ u : Nat, u < m → (k + u) % m = if k + u < m then k + u else k + u - m := by
            intro u hu; by_cases h : k + u < m
            · rw [if_pos h, Nat.mod_eq_of_lt h]
            · rw [if_neg h]; conv => lhs; rw [show k + u = (k + u - m) + m by omega]
              rw [Nat.add_mod_right, Nat.mod_eq_of_lt (by omega)]
          rw [hadd a ha_lt, hadd b hb_lt]
          refine ⟨by split <;> omega, by split <;> omega, by split <;> split <;> omega⟩
        -- Helper: difference ((u + m - v) % m) for any u, v in {x0, y0, z0}!
        have hdiff_s3 : ∀ p q : Nat,
            (k = x0 ∧ (k + a) % m = y0 ∧ (k + b) % m = z0 → (a, b) = s3Pair m 0 a0 b0 ∧ k = x0) ∧
            (k = x0 ∧ (k + a) % m = z0 ∧ (k + b) % m = y0 → (a, b) = s3Pair m 1 a0 b0 ∧ k = x0) ∧
            (k = y0 ∧ (k + a) % m = z0 ∧ (k + b) % m = x0 → (a, b) = s3Pair m 5 a0 b0) ∧
            (k = y0 ∧ (k + a) % m = x0 ∧ (k + b) % m = z0 → (a, b) = s3Pair m 4 a0 b0) ∧
            (k = z0 ∧ (k + a) % m = x0 ∧ (k + b) % m = y0 → (a, b) = s3Pair m 3 a0 b0) ∧
            (k = z0 ∧ (k + a) % m = y0 ∧ (k + b) % m = x0 → (a, b) = s3Pair m 2 a0 b0) := by
          intro _ _
          have hdiff_eq : ∀ s u : Nat, s < m → u < m → (k + u) % m = (k0.val + s) % m →
              k = k0.val → u = s := by
            intro s u hs hu hq hk_eq
            rw [hk_eq] at hq
            have hstep := congrArg (fun z => (z + m - k0.val) % m) hq
            dsimp only at hstep
            rw [hsub_mod k0.val u k0.isLt hu, hsub_mod k0.val s k0.isLt hs] at hstep; exact hstep
          have hdiff_shift : ∀ s1 s2 u : Nat, s1 < m → s2 < m → u < m →
              k = (k0.val + s1) % m → (k + u) % m = (k0.val + s2) % m → u = (s2 + m - s1) % m := by
            intro s1 s2 u hs1 hs2 hu hk_eq hq
            have h1 : (k0.val + (s1 + u)) % m = (k0.val + s2) % m := by
              rw [← Nat.add_assoc, ← Nat.mod_add_mod (k0.val + s1) m u, ← hk_eq]; exact hq
            have h2 : (s1 + u) % m = s2 := by
              have h3 := congrArg (fun z => (z + m - k0.val) % m) h1
              dsimp only at h3
              have hmod : (k0.val + (s1 + u) % m) % m = (k0.val + (s1 + u)) % m := by
                rw [Nat.add_mod, Nat.mod_mod, ← Nat.add_mod]
              rw [← hmod, hsub_mod k0.val ((s1 + u) % m) k0.isLt (Nat.mod_lt _ hm_pos),
                  hsub_mod k0.val s2 k0.isLt hs2] at h3; exact h3
            rw [← h2, hsub_mod s1 u hs1 hu]
          refine ⟨?_, ?_, ?_, ?_, ?_, ?_⟩
          · intro ⟨hkx, hay, hbz⟩
            have ha' := hdiff_eq a0 a hgood0'.1.1.2 hgood'.1.1.2 hay hkx
            have hb' := hdiff_eq b0 b hgood0'.1.2 hgood'.1.2 hbz hkx
            exact ⟨Prod.ext ha' hb', hkx⟩
          · intro ⟨hkx, haz, hby⟩
            have ha' := hdiff_eq b0 a hgood0'.1.2 hgood'.1.1.2 haz hkx
            have hb' := hdiff_eq a0 b hgood0'.1.1.2 hgood'.1.2 hby hkx
            exact ⟨Prod.ext ha' hb', hkx⟩
          · intro ⟨hky, haz, hbx⟩
            have ha' := hdiff_shift a0 b0 a hgood0'.1.1.2 hgood0'.1.2 hgood'.1.1.2 hky haz
            have hb' := hdiff_shift a0 0 b hgood0'.1.1.2 hm_pos hgood'.1.2 hky (by simpa [x0, Nat.mod_eq_of_lt k0.isLt] using hbx)
            exact Prod.ext ha' (by simpa using hb')
          · intro ⟨hky, hax, hbz⟩
            have ha' := hdiff_shift a0 0 a hgood0'.1.1.2 hm_pos hgood'.1.1.2 hky (by simpa [x0, Nat.mod_eq_of_lt k0.isLt] using hax)
            have hb' := hdiff_shift a0 b0 b hgood0'.1.1.2 hgood0'.1.2 hgood'.1.2 hky hbz
            exact Prod.ext (by simpa using ha') hb'
          · intro ⟨hkz, hax, hby⟩
            have ha' := hdiff_shift b0 0 a hgood0'.1.2 hm_pos hgood'.1.1.2 hkz (by simpa [x0, Nat.mod_eq_of_lt k0.isLt] using hax)
            have hb' := hdiff_shift b0 a0 b hgood0'.1.2 hgood0'.1.1.2 hgood'.1.2 hkz hby
            exact Prod.ext (by simpa using ha') hb'
          · intro ⟨hkz, hay, hbx⟩
            have ha' := hdiff_shift b0 a0 a hgood0'.1.2 hgood0'.1.1.2 hgood'.1.1.2 hkz hay
            have hb' := hdiff_shift b0 0 b hgood0'.1.2 hm_pos hgood'.1.2 hkz (by simpa [x0, Nat.mod_eq_of_lt k0.isLt] using hbx)
            exact Prod.ext ha' (by simpa using hb')
        -- By exists_unique_minRep on (a0, b0), t = 0 is the UNIQUE t < 6 with isMinOrbitRep!
        obtain ⟨tU, htU, _, huniqU⟩ := exists_unique_minRep hgood0
        have ht0_eq : 0 = tU := huniqU 0 (by omega) hmin0
        have honly0 : ∀ t : Nat, t < 6 → (a, b) = s3Pair m t a0 b0 → t = 0 := by
          intro t ht hab
          have hm' : isMinOrbitRep m (s3Pair m t a0 b0).1 (s3Pair m t a0 b0).2 = true := by
            rw [← hab]; exact hmin
          have := huniqU t ht hm'; omega
        have ⟨h0c, h1c, h5c, h4c, h3c, h2c⟩ := hdiff_s3 0 0
        have hab0_and_k : (a, b) = (a0, b0) ∧ k = x0 := by
          rcases h1 with h1 | h1 | h1 <;> rcases h2 with h2 | h2 | h2 <;> rcases h3 with h3 | h3 | h3
          · exact False.elim (hdist3.1 (h2.trans h1.symm))
          · exact False.elim (hdist3.1 (h2.trans h1.symm))
          · exact False.elim (hdist3.1 (h2.trans h1.symm))
          · exact False.elim (hdist3.2.1 (h3.trans h1.symm))
          · exact False.elim (hdist3.2.2 (h2.trans h3.symm))
          · exact h0c ⟨h1, h2, h3⟩
          · exact False.elim (hdist3.2.1 (h3.trans h1.symm))
          · exact False.elim (by have := honly0 1 (by omega) (h1c ⟨h1, h2, h3⟩).1; omega)
          · exact False.elim (hdist3.2.2 (h2.trans h3.symm))
          · exact False.elim (hdist3.2.2 (h2.trans h3.symm))
          · exact False.elim (hdist3.2.1 (h3.trans h1.symm))
          · exact False.elim (by have := honly0 4 (by omega) (h4c ⟨h1, h2, h3⟩); omega)
          · exact False.elim (hdist3.1 (h2.trans h1.symm))
          · exact False.elim (hdist3.1 (h2.trans h1.symm))
          · exact False.elim (hdist3.1 (h2.trans h1.symm))
          · exact False.elim (by have := honly0 5 (by omega) (h5c ⟨h1, h2, h3⟩); omega)
          · exact False.elim (hdist3.2.1 (h3.trans h1.symm))
          · exact False.elim (hdist3.2.2 (h2.trans h3.symm))
          · exact False.elim (hdist3.2.2 (h2.trans h3.symm))
          · exact False.elim (by have := honly0 3 (by omega) (h3c ⟨h1, h2, h3⟩); omega)
          · exact False.elim (hdist3.2.1 (h3.trans h1.symm))
          · exact False.elim (by have := honly0 2 (by omega) (h2c ⟨h1, h2, h3⟩); omega)
          · exact False.elim (hdist3.2.2 (h2.trans h3.symm))
          · exact False.elim (hdist3.2.1 (h3.trans h1.symm))
          · exact False.elim (hdist3.1 (h2.trans h1.symm))
          · exact False.elim (hdist3.1 (h2.trans h1.symm))
          · exact False.elim (hdist3.1 (h2.trans h1.symm))
        -- From (a, b) = (a0, b0), get rep = rep0, hence idx = idx0 (since allMinReps has NoDup)!
        have hrep_eq : rep = rep0 := by
          have h1' : rep = a * m + b := by
            have := Nat.div_add_mod rep m; rw [Nat.mul_comm] at this; exact this.symm
          have h2' : rep0 = a0 * m + b0 := by
            have := Nat.div_add_mod rep0 m; rw [Nat.mul_comm] at this; exact this.symm
          have ha' : a = a0 := congrArg Prod.fst hab0_and_k.1
          have hb' : b = b0 := congrArg Prod.snd hab0_and_k.1
          rw [h1', h2', ha', hb']
        have hnodup_reps : NoDup (allMinReps m) := by
          have hfilt : ∀ (l : List Nat) (P : Nat → Bool), NoDup l → NoDup (l.filter P) := by
            intro l P; induction l with
            | nil => intro _; exact trivial
            | cons x xs ih =>
              intro ⟨hnx, hxs⟩; simp only [List.filter]
              cases P x
              · exact ih hxs
              · exact ⟨fun h => hnx (List.mem_filter.mp h).1, ih hxs⟩
          exact hfilt (List.range (m * m)) _ (noDup_range (m * m))
        have hget_inj : ∀ {l : List Nat}, NoDup l → ∀ i j : Fin l.length, l.get i = l.get j → i = j := by
          intro l; induction l with
          | nil => intro _ i; exact Fin.elim0 i
          | cons x xs ih =>
            intro ⟨hnx, hxs⟩ i j hij
            rcases i with ⟨i, hi⟩; rcases j with ⟨j, hj⟩
            have hi' : i < xs.length + 1 := hi
            have hj' : j < xs.length + 1 := hj
            cases i with
            | zero =>
              cases j with
              | zero => rfl
              | succ j =>
                simp only [List.get] at hij
                exact False.elim (hnx (hij ▸ List.get_mem xs ⟨j, by omega⟩))
            | succ i =>
              cases j with
              | zero =>
                simp only [List.get] at hij
                exact False.elim (hnx (hij.symm ▸ List.get_mem xs ⟨i, by omega⟩))
              | succ j =>
                simp only [List.get] at hij
                have heq := ih hxs ⟨i, by omega⟩ ⟨j, by omega⟩ hij
                apply Fin.ext; dsimp; exact congrArg (· + 1) (congrArg Fin.val heq)
        exact ⟨hget_inj hnodup_reps idx idx0 hrep_eq, hab0_and_k.2⟩
      have hz3 : xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
          let rep := (allMinReps m).get ⟨idx, hi⟩
          xorRange m (fun k => if hk : k < m then vBlock (c3Of v) ⟨idx, hi⟩ ⟨k, hk⟩ && vecE3 x0 y0 z0 ⟨k, hk⟩ && vecE3 x0 y0 z0 ⟨(k + rep / m) % m, Nat.mod_lt _ hm_pos⟩ && vecE3 x0 y0 z0 ⟨(k + rep % m) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) =
          vBlock (c3Of v) idx0 k0 := by
        have hout : xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
            let rep := (allMinReps m).get ⟨idx, hi⟩
            xorRange m (fun k => if hk : k < m then vBlock (c3Of v) ⟨idx, hi⟩ ⟨k, hk⟩ && vecE3 x0 y0 z0 ⟨k, hk⟩ && vecE3 x0 y0 z0 ⟨(k + rep / m) % m, Nat.mod_lt _ hm_pos⟩ && vecE3 x0 y0 z0 ⟨(k + rep % m) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) =
            xorRange (allMinReps m).length (fun idx => if idx = idx0.val then vBlock (c3Of v) idx0 k0 else false) := by
          apply xorRange_congr; intro idx hi; rw [dif_pos hi]
          by_cases hidx : idx = idx0.val
          · subst hidx; rw [if_pos rfl]
            have hin : xorRange m (fun k => if hk : k < m then vBlock (c3Of v) ⟨idx0.val, hi⟩ ⟨k, hk⟩ && vecE3 x0 y0 z0 ⟨k, hk⟩ && vecE3 x0 y0 z0 ⟨(k + (allMinReps m).get ⟨idx0.val, hi⟩ / m) % m, Nat.mod_lt _ hm_pos⟩ && vecE3 x0 y0 z0 ⟨(k + (allMinReps m).get ⟨idx0.val, hi⟩ % m) % m, Nat.mod_lt _ hm_pos⟩ else false) =
                xorRange m (fun k => if k = k0.val then vBlock (c3Of v) idx0 k0 else false) := by
              apply xorRange_congr; intro k hk; rw [dif_pos hk]
              by_cases hkeq : k = k0.val
              · subst hkeq; simp [vecE3, x0, y0, z0, a0, b0, rep0]
              · rw [if_neg hkeq]; dsimp only [vecE3]
                by_cases h1 : k = x0 ∨ k = y0 ∨ k = z0
                · by_cases h2 : (k + (allMinReps m).get ⟨idx0.val, hi⟩ / m) % m = x0 ∨ (k + (allMinReps m).get ⟨idx0.val, hi⟩ / m) % m = y0 ∨ (k + (allMinReps m).get ⟨idx0.val, hi⟩ / m) % m = z0
                  · by_cases h3 : (k + (allMinReps m).get ⟨idx0.val, hi⟩ % m) % m = x0 ∨ (k + (allMinReps m).get ⟨idx0.val, hi⟩ % m) % m = y0 ∨ (k + (allMinReps m).get ⟨idx0.val, hi⟩ % m) % m = z0
                    · exact False.elim (hkeq (huniq_triple ⟨idx0.val, hi⟩ k hk h1 h2 h3).2)
                    · rcases not_or.mp h3 with ⟨ha, hbc⟩; rcases not_or.mp hbc with ⟨hb, hc⟩
                      dsimp only [m] at ha hb hc
                      rw [decide_eq_false ha, decide_eq_false hb, decide_eq_false hc]; simp
                  · rcases not_or.mp h2 with ⟨ha, hbc⟩; rcases not_or.mp hbc with ⟨hb, hc⟩
                    dsimp only [m] at ha hb hc
                    rw [decide_eq_false ha, decide_eq_false hb, decide_eq_false hc]; simp
                · rcases not_or.mp h1 with ⟨ha, hbc⟩; rcases not_or.mp hbc with ⟨hb, hc⟩; simp [ha, hb, hc]
            rw [hin, xorRange_single m k0.val k0.isLt]
          · rw [if_neg hidx]
            rw [xorRange_congr m _ (fun _ => false) (fun k hk => by
              rw [dif_pos hk]; dsimp only [vecE3]
              by_cases h1 : k = x0 ∨ k = y0 ∨ k = z0
              · by_cases h2 : (k + (allMinReps m).get ⟨idx, hi⟩ / m) % m = x0 ∨ (k + (allMinReps m).get ⟨idx, hi⟩ / m) % m = y0 ∨ (k + (allMinReps m).get ⟨idx, hi⟩ / m) % m = z0
                · by_cases h3 : (k + (allMinReps m).get ⟨idx, hi⟩ % m) % m = x0 ∨ (k + (allMinReps m).get ⟨idx, hi⟩ % m) % m = y0 ∨ (k + (allMinReps m).get ⟨idx, hi⟩ % m) % m = z0
                  · exact False.elim (hidx (congrArg Fin.val (huniq_triple ⟨idx, hi⟩ k hk h1 h2 h3).1))
                  · rcases not_or.mp h3 with ⟨ha, hbc⟩; rcases not_or.mp hbc with ⟨hb, hc⟩
                    dsimp only [m] at ha hb hc
                    rw [decide_eq_false ha, decide_eq_false hb, decide_eq_false hc]; simp
                · rcases not_or.mp h2 with ⟨ha, hbc⟩; rcases not_or.mp hbc with ⟨hb, hc⟩
                  dsimp only [m] at ha hb hc
                  rw [decide_eq_false ha, decide_eq_false hb, decide_eq_false hc]; simp
              · rcases not_or.mp h1 with ⟨ha, hbc⟩; rcases not_or.mp hbc with ⟨hb, hc⟩; simp [ha, hb, hc]), xorRange_false]
        rw [hout, xorRange_single (allMinReps m).length idx0.val idx0.isLt]
      rw [hz1, hz2S, hz2L, hz3] at hk0
      simpa [vzero] using hk0
    funext idx
    have hoi : idx.val / m < (allMinReps m).length := Nat.div_lt_of_lt_mul (Nat.lt_of_lt_of_eq idx.isLt (Nat.mul_comm _ _))
    have hk : idx.val % m < m := Nat.mod_lt idx.val hm_pos
    have h0 := hblk ⟨idx.val / m, hoi⟩ ⟨idx.val % m, hk⟩
    simp only [vBlock] at h0
    have hdm : idx.val / m * m + idx.val % m = idx.val := by rw [Nat.mul_comm]; exact Nat.div_add_mod idx.val m
    have hfin : (⟨idx.val / m * m + idx.val % m, by rw [hdm]; exact idx.isLt⟩ : Fin ((allMinReps m).length * m)) = idx :=
      Fin.ext hdm
    rw [hfin] at h0; exact h0
  -- Reconstruct v = mkANF3 c0 c1 c2S c2L c3 = vzero!
  have hmk : v = mkANF3 (c0Of v) (c1Of v) (c2SOf v) (c2LOf v) (c3Of v) := by
    simp only [mkANF3, c0Of, c1Of, c2SOf, c2LOf, c3Of, vappend_vsplit]
  rw [hmk, hc0, hc1, hc2S, hc2L, hc3]
  funext i; simp only [mkANF3, vappend, vzero]; repeat (split <;> try rfl)

theorem evalANF3_inj {r : Nat} (hr : 1 ≤ r) (v1 v2 : ANF3Vec (2 ^ r))
    (heq : ∀ t : Vec (2 ^ r),
      evalANF3 (two_le_pow hr) v1 t =
      evalANF3 (two_le_pow hr) v2 t) :
    v1 = v2 := by
  have hz : v1 ⊕ᵥ v2 = vzero := evalANF3_eq_zero_imp hr (v1 ⊕ᵥ v2) (fun t => by
    rw [evalANF3_vxor, heq t, Bool.xor_self])
  exact (vxor_eq_zero_iff v1 v2).mp hz

/-! ### Part 3: Canonical Degree-<=2 Equivariant Maps LamANF & Maiorana-McFarland mmFunc -/

/-- Canonical ANF for rot-equivariant degree-<=2 maps lam with lam(0) = 1:
    ab = vappend alpha beta in Vec (m + m * m), with isUpperTri m beta. -/
abbrev LamANF (m : Nat) := Vec (m + m * m)

def isCanonLam (m : Nat) (ab : LamANF m) : Prop := isUpperTri m (vsplitR ab)

def evalLam0 {m : Nat} (ab : LamANF m) (t : Vec m) : Bool :=
  let alpha := vsplitL ab
  let beta := vsplitR ab
  xor (xor true (xorRange m (fun a => if ha : a < m then alpha ⟨a, ha⟩ && t ⟨a, ha⟩ else false)))
      (xorRange m (fun a => xorRange m (fun b =>
        if h : a < b ∧ b < m then bGet beta a b && t ⟨a, Nat.lt_trans h.1 h.2⟩ && t ⟨b, h.2⟩ else false)))

def lamOfANF {m : Nat} (ab : LamANF m) (t : Vec m) : Vec m :=
  fun i => evalLam0 ab (rotPow i.val t)

theorem lamOfANF_equivariant {m : Nat} (ab : LamANF m) (t : Vec m) :
    lamOfANF ab (rot t) = rot (lamOfANF ab t) := by
  funext i; simp only [lamOfANF, rot]
  congr 1; funext j; simp only [rotPow_apply, rot]
  congr 1; apply Fin.ext; dsimp
  rw [Nat.add_mod ((j.val + i.val) % m) 1 m, Nat.mod_mod, ← Nat.add_mod]
  rw [Nat.add_mod j.val ((i.val + 1) % m) m, Nat.mod_mod, ← Nat.add_mod]
  rw [Nat.add_assoc]

theorem lamOfANF_zero {m : Nat} (ab : LamANF m) : lamOfANF ab vzero = vone := by
  funext i; simp only [lamOfANF, evalLam0, vone]
  have hrot0 : rotPow i.val (vzero : Vec m) = vzero := by funext j; simp [rotPow_apply, vzero]
  rw [hrot0]
  have h1 : xorRange m (fun a => if ha : a < m then vsplitL ab ⟨a, ha⟩ && (vzero : Vec m) ⟨a, ha⟩ else false) = false := by
    rw [xorRange_congr m _ (fun _ => false) (fun a ha => by rw [dif_pos ha]; simp [vzero]), xorRange_false]
  have h2 : xorRange m (fun a => xorRange m (fun b => if h : a < b ∧ b < m then bGet (vsplitR ab) a b && (vzero : Vec m) ⟨a, Nat.lt_trans h.1 h.2⟩ && (vzero : Vec m) ⟨b, h.2⟩ else false)) = false := by
    rw [xorRange_congr m _ (fun _ => false) (fun a _ => by
      rw [xorRange_congr m _ (fun _ => false) (fun b _ => by split <;> simp [vzero]), xorRange_false]), xorRange_false]
  rw [h1, h2]; rfl

theorem lamOfANF_inj {m : Nat} (hm : 0 < m) (ab1 ab2 : LamANF m)
    (hc1 : isCanonLam m ab1) (hc2 : isCanonLam m ab2)
    (heq : lamOfANF ab1 = lamOfANF ab2) : ab1 = ab2 := by
  have h0 : ∀ t : Vec m, evalLam0 ab1 t = evalLam0 ab2 t := by
    intro t
    have ht := congrFun (congrFun heq t) ⟨0, hm⟩
    simp only [lamOfANF, rotPow] at ht; exact ht
  have halpha : vsplitL ab1 = vsplitL ab2 := by
    funext a
    have ha := h0 (vecE1 a.val)
    simp only [evalLam0] at ha
    have hlin : ∀ α : Vec m, xorRange m (fun k => if hk : k < m then α ⟨k, hk⟩ && vecE1 a.val ⟨k, hk⟩ else false) = α a := by
      intro α
      have h1 : xorRange m (fun k => if hk : k < m then α ⟨k, hk⟩ && vecE1 a.val ⟨k, hk⟩ else false) =
          xorRange m (fun k => if k = a.val then α a else false) := by
        apply xorRange_congr; intro k hk; rw [dif_pos hk]; dsimp only [vecE1]
        by_cases h : k = a.val
        · subst h; simp
        · simp [h]
      rw [h1, xorRange_single m a.val a.isLt]
    have hq0 : ∀ β : BVec m, xorRange m (fun i => xorRange m (fun j => if h : i < j ∧ j < m then bGet β i j && vecE1 a.val ⟨i, Nat.lt_trans h.1 h.2⟩ && vecE1 a.val ⟨j, h.2⟩ else false)) = false := by
      intro β
      rw [xorRange_congr m _ (fun _ => false) (fun i _ => by
        rw [xorRange_congr m _ (fun _ => false) (fun j _ => by
          by_cases h : i < j ∧ j < m
          · rw [dif_pos h]; dsimp only [vecE1]
            by_cases hi : i = a.val
            · have hj : j ≠ a.val := by omega
              simp [hi, hj]
            · simp [hi]
          · rw [dif_neg h]), xorRange_false]), xorRange_false]
    rw [hlin, hlin, hq0, hq0] at ha
    cases h1 : vsplitL ab1 a <;> cases h2 : vsplitL ab2 a <;> rw [h1, h2] at ha <;>
      first | rfl | exact Bool.noConfusion ha
  have hbeta : vsplitR ab1 = vsplitR ab2 := by
    apply bVec_ext hm; intro i j hi hj
    by_cases hij : i < j
    · have ht := h0 (vecE2 i j)
      simp only [evalLam0, halpha] at ht
      have hq : ∀ β : BVec m, xorRange m (fun a => xorRange m (fun b => if h : a < b ∧ b < m then bGet β a b && vecE2 i j ⟨a, Nat.lt_trans h.1 h.2⟩ && vecE2 i j ⟨b, h.2⟩ else false)) = bGet β i j := by
        intro β
        have hout : xorRange m (fun a => xorRange m (fun b => if h : a < b ∧ b < m then bGet β a b && vecE2 i j ⟨a, Nat.lt_trans h.1 h.2⟩ && vecE2 i j ⟨b, h.2⟩ else false)) =
            xorRange m (fun a => if a = i then bGet β i j else false) := by
          apply xorRange_congr; intro a ha
          by_cases hai : a = i
          · subst hai; rw [if_pos rfl]
            have hin : xorRange m (fun b => if h : a < b ∧ b < m then bGet β a b && vecE2 a j ⟨a, Nat.lt_trans h.1 h.2⟩ && vecE2 a j ⟨b, h.2⟩ else false) =
                xorRange m (fun b => if b = j then bGet β a j else false) := by
              apply xorRange_congr; intro b hb
              by_cases hbj : b = j
              · subst hbj; rw [dif_pos ⟨hij, hb⟩, if_pos rfl]; simp [vecE2]
              · rw [if_neg hbj]; by_cases h : a < b ∧ b < m
                · rw [dif_pos h]; dsimp only [vecE2]; simp [show b ≠ a by omega, hbj]
                · rw [dif_neg h]
            rw [hin, xorRange_single m j hj]
          · rw [if_neg hai]
            rw [xorRange_congr m _ (fun _ => false) (fun b _ => by
              by_cases h : a < b ∧ b < m
              · rw [dif_pos h]; dsimp only [vecE2]
                by_cases haj : a = j
                · simp [show b ≠ i by omega, show b ≠ j by omega]
                · simp [hai, haj]
              · rw [dif_neg h]), xorRange_false]
        rw [hout, xorRange_single m i hi]
      rw [hq, hq] at ht
      generalize hc : xor true (xorRange m (fun a => if ha : a < m then vsplitL ab2 ⟨a, ha⟩ && vecE2 i j ⟨a, ha⟩ else false)) = c' at ht
      cases h1 : bGet (vsplitR ab1) i j <;> cases h2 : bGet (vsplitR ab2) i j <;> cases c' <;>
        rw [h1, h2] at ht <;> first | rfl | exact Bool.noConfusion ht
    · rw [hc1 i j hi hj hij, hc2 i j hi hj hij]
  rw [← vappend_vsplit ab1, ← vappend_vsplit ab2, halpha, hbeta]

/-- Maiorana-McFarland Boolean function on Vec (2 * m):
    sOf x = first m bits, tOf x = s xor (last m bits), mmFunc lam c x = lam(t) . s ^^ c(t). -/
def sOf {m : Nat} (x : Vec (2 * m)) : Vec m := fun i => x ⟨i.val, by omega⟩
def tOf {m : Nat} (x : Vec (2 * m)) : Vec m := fun i => xor (x ⟨i.val, by omega⟩) (x ⟨i.val + m, by omega⟩)

def mmFunc {m : Nat} (lam : Vec m → Vec m) (c : Vec m → Bool) (x : Vec (2 * m)) : Bool :=
  xor (vdot (lam (tOf x)) (sOf x)) (c (tOf x))

/-- Pack (s, t) into x = (s, s xor t) in Vec (2 * m). -/
def packST {m : Nat} (s t : Vec m) : Vec (2 * m) :=
  fun i => if h : i.val < m then s ⟨i.val, h⟩ else xor (s ⟨i.val - m, by omega⟩) (t ⟨i.val - m, by omega⟩)

theorem sOf_packST {m : Nat} (s t : Vec m) : sOf (packST s t) = s := by
  funext i; simp [sOf, packST, i.isLt]

theorem tOf_packST {m : Nat} (s t : Vec m) : tOf (packST s t) = t := by
  funext i; simp only [tOf, packST, i.isLt, ↓reduceDIte]
  have hnot : ¬ (i.val + m < m) := by omega
  rw [dif_neg hnot]
  have hfin : (⟨i.val + m - m, by omega⟩ : Fin m) = i := by apply Fin.ext; dsimp; omega
  rw [hfin]; cases s i <;> cases t i <;> rfl

theorem vdot_vzero {n : Nat} (u : Vec n) : vdot u vzero = false := by
  induction n with
  | zero => rfl
  | succ n ih =>
    unfold vdot
    have hv : (vtail (vzero : Vec (n + 1))) = vzero := rfl
    rw [hv, ih]; simp [vzero]

theorem vdot_vecE1 {n : Nat} (u : Vec n) (j : Fin n) : vdot u (vecE1 j.val) = u j := by
  induction n with
  | zero => exact Fin.elim0 j
  | succ n ih =>
    rcases j with ⟨j, hj⟩
    cases j with
    | zero =>
      unfold vdot
      have h0 : (vecE1 0 : Vec (n + 1)) ⟨0, Nat.zero_lt_succ n⟩ = true := rfl
      have ht : vtail (vecE1 0 : Vec (n + 1)) = vzero := by funext k; simp [vtail, vecE1, vzero]
      rw [h0, ht, vdot_vzero, Bool.and_true, Bool.xor_false]
    | succ j =>
      unfold vdot
      have h0 : (vecE1 (j + 1) : Vec (n + 1)) ⟨0, Nat.zero_lt_succ n⟩ = false := rfl
      have ht : vtail (vecE1 (j + 1) : Vec (n + 1)) = vecE1 j := by funext k; simp [vtail, vecE1]
      rw [h0, ht, Bool.and_false, Bool.false_xor, ih (vtail u) ⟨j, by omega⟩]; rfl

/-- Injectivity of mmFunc on (lam, c): distinct pairs produce distinct Boolean functions on Vec (2*m)! -/
theorem mmFunc_pair_inj {m : Nat} (lam1 lam2 : Vec m → Vec m) (c1 c2 : Vec m → Bool)
    (heq : mmFunc lam1 c1 = mmFunc lam2 c2) : lam1 = lam2 ∧ c1 = c2 := by
  have hc : c1 = c2 := by
    funext t
    have h := congrFun heq (packST vzero t)
    simp only [mmFunc, sOf_packST, tOf_packST, vdot_vzero, Bool.false_xor] at h; exact h
  refine ⟨?_, hc⟩
  funext t i
  have h := congrFun heq (packST (vecE1 i.val) t)
  simp only [mmFunc, sOf_packST, tOf_packST, hc, vdot_vecE1] at h
  cases h1 : lam1 t i <;> cases h2 : lam2 t i <;> cases h3 : c2 t <;> rw [h1, h2, h3] at h <;> first | rfl | exact Bool.noConfusion h

/-- Lemma 2.1(a): For rot-equivariant lam, mmFunc lam c is rotation-symmetric on Vec (2 * m)
    if and only if c(rot t) ^^ c(t) = (t 0 && lam t 0) for all t in Vec m! -/
theorem mmFunc_rot_inv_iff {m : Nat} (hm : 0 < m) (lam : Vec m → Vec m) (c : Vec m → Bool)
    (heq : ∀ t, lam (rot t) = rot (lam t)) :
    (∀ x : Vec (2 * m), mmFunc lam c (rot x) = mmFunc lam c x) ↔
    (∀ t : Vec m, xor (c (rot t)) (c t) = (t ⟨0, hm⟩ && lam t ⟨0, hm⟩)) := by
  have ht_rot : ∀ x : Vec (2 * m), tOf (rot x) = rot (tOf x) := by
    intro x; funext i; simp only [tOf, rot]
    by_cases hlast : i.val + 1 < m
    · have h1 : (i.val + 1) % (2 * m) = i.val + 1 := Nat.mod_eq_of_lt (by omega)
      have h2 : (i.val + m + 1) % (2 * m) = i.val + 1 + m := by
        rw [show i.val + m + 1 = i.val + 1 + m by omega, Nat.mod_eq_of_lt (by omega)]
      have h3 : (i.val + 1) % m = i.val + 1 := Nat.mod_eq_of_lt hlast
      congr 1
      · congr 1; apply Fin.ext; dsimp; rw [h1, h3]
      · congr 1; apply Fin.ext; dsimp; rw [h2, h3]
    · have hi : i.val = m - 1 := by omega
      have h1 : (i.val + 1) % (2 * m) = m := by rw [show i.val + 1 = m by omega, Nat.mod_eq_of_lt (by omega)]
      have h2 : (i.val + m + 1) % (2 * m) = 0 := by rw [show i.val + m + 1 = 2 * m by omega, Nat.mod_self]
      have h3 : (i.val + 1) % m = 0 := by rw [show i.val + 1 = m by omega, Nat.mod_self]
      rw [Bool.xor_comm]
      congr 1
      · congr 1; apply Fin.ext; dsimp; rw [h2, h3]
      · congr 1; apply Fin.ext; dsimp; rw [h1, h3, Nat.zero_add]
  have hs_rot : ∀ x : Vec (2 * m), sOf (rot x) = rot (sOf x) ⊕ᵥ (if tOf x ⟨0, hm⟩ then vecE1 (m - 1) else vzero) := by
    intro x; funext i; simp only [sOf, rot, vxor]
    by_cases hlast : i.val + 1 < m
    · have h1 : (i.val + 1) % (2 * m) = i.val + 1 := Nat.mod_eq_of_lt (by omega)
      have h2 : (i.val + 1) % m = i.val + 1 := Nat.mod_eq_of_lt hlast
      have hne : i.val ≠ m - 1 := by omega
      simp only [h1, h2]; cases tOf x ⟨0, hm⟩ <;> simp [vecE1, hne, vzero]
    · have hi : i.val = m - 1 := by omega
      have h1 : (i.val + 1) % (2 * m) = m := by rw [show i.val + 1 = m by omega, Nat.mod_eq_of_lt (by omega)]
      have h2 : (i.val + 1) % m = 0 := by rw [show i.val + 1 = m by omega, Nat.mod_self]
      simp only [h1, h2, tOf, Nat.zero_add]
      have hvec : (if (x ⟨0, by omega⟩ ^^ x ⟨m, by omega⟩) = true then (vecE1 (m - 1) : Vec m) else vzero) i =
          (x ⟨0, by omega⟩ ^^ x ⟨m, by omega⟩) := by
        cases h : (x ⟨0, by omega⟩ ^^ x ⟨m, by omega⟩) <;> simp [vecE1, hi, vzero]
      rw [hvec]
      cases x ⟨0, by omega⟩ <;> cases x ⟨m, by omega⟩ <;> rfl
  have hvdot_rot : ∀ u v : Vec m, vdot (rot u) (rot v) = vdot u v := by
    intro u v
    have hvdot_eq : ∀ {n : Nat} (a b : Vec n), vdot a b = vparity (vmul a b) := by
      intro n; induction n with
      | zero => intro _ _; rfl
      | succ n ih =>
        intro a b; unfold vdot vparity; simp only [vdot, vmul, vone, Bool.true_and]
        congr 1; exact ih (fun i => a i.succ) (fun i => b i.succ)
    rw [hvdot_eq, hvdot_eq, ← rot_vmul, vparity_rot hm]
  have hvdot_last : ∀ u : Vec m, ∀ b : Bool,
      vdot (rot u) (if b then vecE1 (m - 1) else vzero) = (b && u ⟨0, hm⟩) := by
    intro u b
    cases b
    · simp [vdot_vzero]
    · simp only [↓reduceIte, Bool.true_and]
      rw [vdot_vecE1 (rot u) ⟨m - 1, by omega⟩]
      simp only [rot]; congr 1; apply Fin.ext; dsimp
      rw [show m - 1 + 1 = m by omega, Nat.mod_self]
  have hstep : ∀ x : Vec (2 * m),
      mmFunc lam c (rot x) = xor (mmFunc lam c x) (xor (xor (c (rot (tOf x))) (c (tOf x))) (tOf x ⟨0, hm⟩ && lam (tOf x) ⟨0, hm⟩)) := by
    intro x
    simp only [mmFunc, ht_rot, hs_rot, heq, vdot_vxor_right, hvdot_rot, hvdot_last]
    cases vdot (lam (tOf x)) (sOf x) <;> cases (tOf x ⟨0, hm⟩ && lam (tOf x) ⟨0, hm⟩) <;>
      cases c (rot (tOf x)) <;> cases c (tOf x) <;> rfl
  constructor
  · intro hinv t
    have hx := hinv (packST vzero t)
    rw [hstep (packST vzero t), tOf_packST] at hx
    generalize hA : mmFunc lam c (packST vzero t) = a at hx
    generalize hB : xor (c (rot t)) (c t) = b at hx
    generalize hC : (t ⟨0, hm⟩ && lam t ⟨0, hm⟩) = c' at hx
    cases a <;> cases b <;> cases c' <;> first | rfl | exact Bool.noConfusion hx
  · intro hcob x
    rw [hstep x, hcob (tOf x), Bool.xor_self, Bool.xor_false]

/-! ### Part 4: Exact RS Coboundary Equations & Lemma 2.1 Complete (`rs_coboundary_iff_and_card`) -/

/-- Exact RHS of the coboundary equation `t 0 && evalLam0 ab t` expressed directly as an ANF3Vec m! -/
def rhsANF3 {m : Nat} (hm : 2 ≤ m) (ab : LamANF m) : ANF3Vec m :=
  let alpha := vsplitL ab
  let beta := vsplitR ab
  let r0 : Vec 1 := vzero
  let r1 : Vec m := fun k => if k.val = 0 then xor true (alpha ⟨0, by omega⟩) else false
  let r2S : Vec (m / 2) := fun k => if k.val = 0 then xor (alpha ⟨m / 2, by omega⟩) (bGet beta 0 (m / 2)) else false
  let r2L : Vec ((m / 2 - 1) * m) := fun idx =>
    let di := idx.val / m
    let k := idx.val % m
    if h : di < m / 2 - 1 then
      if k = 0 then xor (alpha ⟨di + 1, by dsimp [di] at h ⊢; omega⟩) (bGet beta 0 (di + 1))
      else if k = m - (di + 1) then xor (alpha ⟨m - (di + 1), Nat.sub_lt (by omega) (Nat.succ_pos _)⟩) (bGet beta 0 (m - (di + 1)))
      else false
    else false
  let reps := allMinReps m
  let r3 : Vec (reps.length * m) := fun idx =>
    let oi := idx.val / m
    let k := idx.val % m
    if hi : oi < reps.length then
      let rep := reps.get ⟨oi, hi⟩
      let a := rep / m
      let b := rep % m
      if k = 0 then bGetSym beta a b
      else if k = (m - a) % m then bGetSym beta ((m - a) % m) ((b + m - a) % m)
      else if k = (m - b) % m then bGetSym beta ((m - b) % m) ((a + m - b) % m)
      else false
    else false
  mkANF3 r0 r1 r2S r2L r3

/-- XOR of a Boolean function over a List Nat. -/
def xorList (g : Nat → Bool) : List Nat → Bool
  | [] => false
  | x :: xs => xor (g x) (xorList g xs)

/-- Exact evaluation identity: evalANF3 hm (rhsANF3 hm ab) t = (t 0 && evalLam0 ab t)! -/
theorem evalANF3_rhsANF3 {r : Nat} (hr : 1 ≤ r) (ab : LamANF (2 ^ r)) (_hcan : isCanonLam (2 ^ r) ab)
    (t : Vec (2 ^ r)) :
    let hm : 2 ≤ 2 ^ r := two_le_pow hr
    evalANF3 hm (rhsANF3 hm ab) t = (t ⟨0, by omega⟩ && evalLam0 ab t) := by
  intro hm
  let m := 2 ^ r
  have hm_even : m % 2 = 0 := by
    have : r = (r - 1) + 1 := by omega
    dsimp [m]; rw [this, Nat.pow_succ]; omega
  have hm_pos : 0 < m := by omega
  let alpha := vsplitL ab
  let beta := vsplitR ab
  -- Evaluate each degree of rhsANF3!
  have hr0 : c0Of (rhsANF3 hm ab) ⟨0, by omega⟩ = false := by
    simp [rhsANF3, mkANF3, c0Of, vsplitL_vappend, vzero]
  have hr1 : xorRange m (fun k => if hk : k < m then c1Of (rhsANF3 hm ab) ⟨k, hk⟩ && t ⟨k, hk⟩ else false) =
      xor (t ⟨0, hm_pos⟩) (alpha ⟨0, hm_pos⟩ && t ⟨0, hm_pos⟩) := by
    have hcongr : xorRange m (fun k => if hk : k < m then c1Of (rhsANF3 hm ab) ⟨k, hk⟩ && t ⟨k, hk⟩ else false) =
        xorRange m (fun k => if k = 0 then (xor true (alpha ⟨0, hm_pos⟩)) && t ⟨0, hm_pos⟩ else false) := by
      apply xorRange_congr; intro k hk
      rw [dif_pos hk]; simp only [rhsANF3, mkANF3, c1Of, vsplitL_vappend, vsplitR_vappend]
      by_cases hk0 : k = 0
      · subst hk0; simp [alpha]
      · simp [hk0]
    rw [hcongr, xorRange_single m 0 hm_pos]
    cases alpha ⟨0, hm_pos⟩ <;> cases t ⟨0, hm_pos⟩ <;> rfl
  have hr2S : xorRange (m / 2) (fun k => if hk : k < m / 2 then c2SOf (rhsANF3 hm ab) ⟨k, hk⟩ && t ⟨k, by change k < m; omega⟩ && t ⟨k + m / 2, by change k + m / 2 < m; omega⟩ else false) =
      ((xor (alpha ⟨m / 2, by change m / 2 < m; omega⟩) (bGet beta 0 (m / 2))) && t ⟨0, hm_pos⟩ && t ⟨m / 2, by change m / 2 < m; omega⟩) := by
    have hcongr : xorRange (m / 2) (fun k => if hk : k < m / 2 then c2SOf (rhsANF3 hm ab) ⟨k, hk⟩ && t ⟨k, by change k < m; omega⟩ && t ⟨k + m / 2, by change k + m / 2 < m; omega⟩ else false) =
        xorRange (m / 2) (fun k => if k = 0 then (xor (alpha ⟨m / 2, by change m / 2 < m; omega⟩) (bGet beta 0 (m / 2))) && t ⟨0, hm_pos⟩ && t ⟨m / 2, by change m / 2 < m; omega⟩ else false) := by
      apply xorRange_congr; intro k hk
      rw [dif_pos hk]; simp only [rhsANF3, mkANF3, c2SOf, vsplitL_vappend, vsplitR_vappend]
      by_cases hk0 : k = 0
      · subst hk0; simp only [if_pos rfl, Nat.zero_add]; rfl
      · simp [hk0]
    rw [hcongr, xorRange_single (m / 2) 0 (by omega)]
  have hr2L : xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
        xorRange m (fun k => if hk : k < m then vBlock (c2LOf (rhsANF3 hm ab)) ⟨di, hd⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + (di + 1)) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) =
      xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
        xor ((xor (alpha ⟨di + 1, by change di + 1 < m; omega⟩) (bGet beta 0 (di + 1))) && t ⟨0, hm_pos⟩ && t ⟨di + 1, by change di + 1 < m; omega⟩)
            ((xor (alpha ⟨m - (di + 1), by change m - (di + 1) < m; omega⟩) (bGet beta 0 (m - (di + 1)))) && t ⟨0, hm_pos⟩ && t ⟨m - (di + 1), by change m - (di + 1) < m; omega⟩)
        else false) := by
    apply xorRange_congr; intro di hd; rw [dif_pos hd, dif_pos hd]
    let d := di + 1
    have hd_lt : d < m / 2 := by omega
    have hne : m - d ≠ 0 := by omega
    have hcongr : xorRange m (fun k => if hk : k < m then vBlock (c2LOf (rhsANF3 hm ab)) ⟨di, hd⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + d) % m, Nat.mod_lt _ hm_pos⟩ else false) =
        xor (xorRange m (fun k => if k = 0 then (xor (alpha ⟨d, by change d < m; omega⟩) (bGet beta 0 d)) && t ⟨0, hm_pos⟩ && t ⟨d, by change d < m; omega⟩ else false))
            (xorRange m (fun k => if k = m - d then (xor (alpha ⟨m - d, by change m - d < m; omega⟩) (bGet beta 0 (m - d))) && t ⟨0, hm_pos⟩ && t ⟨m - d, by change m - d < m; omega⟩ else false)) := by
      rw [← xorRange_xor]; apply xorRange_congr; intro k hk
      rw [dif_pos hk]; simp only [rhsANF3, mkANF3, c2LOf, vsplitL_vappend, vsplitR_vappend, vBlock]
      dsimp only
      have hdiv : (di * (2 ^ r) + k) / (2 ^ r) = di := by
        rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left _ _ hm_pos, Nat.div_eq_of_lt hk, Nat.zero_add]
      have hmod : (di * (2 ^ r) + k) % (2 ^ r) = k := by
        rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hk]
      simp only [hdiv, hmod]
      rw [dif_pos (show di < 2 ^ r / 2 - 1 from hd)]
      by_cases hk0 : k = 0
      · subst hk0
        have hmd : (0 + d) % (2 ^ r) = d := by rw [Nat.zero_add, Nat.mod_eq_of_lt (by change d < m; omega)]
        dsimp only [alpha, beta, d, m] at hne hmd ⊢
        rw [if_pos rfl, if_neg hne.symm, Bool.xor_false]
        congr 1; congr 1; apply Fin.ext; exact hmd
      · by_cases hkmd : k = m - d
        · subst hkmd
          have hmd0 : (m - d + d) % (2 ^ r) = 0 := by rw [show m - d + d = 2 ^ r by change m - d + d = m; omega, Nat.mod_self]
          dsimp only [alpha, beta, d, m] at hk0 hmd0 ⊢
          simp only [if_neg hk0, if_pos rfl, Bool.false_xor]
          have ht0 : t ⟨(2 ^ r - (di + 1) + (di + 1)) % 2 ^ r, Nat.mod_lt _ hm_pos⟩ = t ⟨0, hm_pos⟩ := by
            congr 1; apply Fin.ext; exact hmd0
          rw [ht0]
          generalize (vsplitL ab ⟨2 ^ r - (di + 1), _⟩ ^^ bGet (vsplitR ab) 0 (2 ^ r - (di + 1))) = x1
          generalize t ⟨2 ^ r - (di + 1), _⟩ = x2
          generalize t ⟨0, hm_pos⟩ = x3
          cases x1 <;> cases x2 <;> cases x3 <;> rfl
        · dsimp only [d, m] at hk0 hkmd ⊢
          simp only [if_neg hk0, if_neg hkmd]; rfl
    rw [hcongr, xorRange_single m 0 hm_pos, xorRange_single m (m - d) (by omega)]
  -- Sum of r1, r2S, r2L equals t 0 && (1 ^^ xor_a alpha_a t_a ^^ xor_{0<d<m} beta_{0,d} t_d)!
  have hdeg12 : xor (xor (xor (t ⟨0, hm_pos⟩) (alpha ⟨0, hm_pos⟩ && t ⟨0, hm_pos⟩))
        ((xor (alpha ⟨m / 2, by change m / 2 < m; omega⟩) (bGet beta 0 (m / 2))) && t ⟨0, hm_pos⟩ && t ⟨m / 2, by change m / 2 < m; omega⟩))
        (xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
          xor ((xor (alpha ⟨di + 1, by change di + 1 < m; omega⟩) (bGet beta 0 (di + 1))) && t ⟨0, hm_pos⟩ && t ⟨di + 1, by change di + 1 < m; omega⟩)
              ((xor (alpha ⟨m - (di + 1), by change m - (di + 1) < m; omega⟩) (bGet beta 0 (m - (di + 1)))) && t ⟨0, hm_pos⟩ && t ⟨m - (di + 1), by change m - (di + 1) < m; omega⟩)
          else false)) =
      (t ⟨0, hm_pos⟩ && xor (xor true (xorRange m (fun a => if ha : a < m then alpha ⟨a, ha⟩ && t ⟨a, ha⟩ else false)))
        (xorRange m (fun d => if hd : 0 < d ∧ d < m then bGet beta 0 d && t ⟨d, hd.2⟩ else false))) := by
    -- Partition 0..m-1 into {0}, {m/2}, and pairs {d, m - d} (1 <= d < m/2)!
    let f (d : Nat) : Bool :=
      if hd : d < m then (if d = 0 then alpha ⟨0, hm_pos⟩ else xor (alpha ⟨d, hd⟩) (bGet beta 0 d)) && t ⟨d, hd⟩ else false
    have hpart_m : xorRange m f =
        xor (xor (f 0) (f (m / 2)))
            (xorRange (m / 2 - 1) (fun di => xor (f (di + 1)) (f (m - (di + 1))))) := by
      have hsplit1 : ∀ n : Nat, xorRange (n + 1) f = xor (f 0) (xorRange n (fun j => f (j + 1))) := by
        intro n; induction n with
        | zero => simp [xorRange]
        | succ n ih => rw [xorRange, ih, xorRange, Bool.xor_assoc]
      have hsplit_add : ∀ a b : Nat, xorRange (a + b) f = xor (xorRange a f) (xorRange b (fun j => f (a + j))) := by
        intro a b; induction b with
        | zero => simp [xorRange]
        | succ b ih => rw [← Nat.add_assoc, xorRange, ih, xorRange, Bool.xor_assoc]
      have hm_eq : m = m / 2 + m / 2 := by omega
      have hm_eq1 : m / 2 = (m / 2 - 1) + 1 := by omega
      conv => lhs; rw [hm_eq, hsplit_add (m / 2) (m / 2)]
      have hL : xorRange (m / 2) f = xor (f 0) (xorRange (m / 2 - 1) (fun di => f (di + 1))) := by
        conv => lhs; rw [hm_eq1]
        exact hsplit1 (m / 2 - 1)
      have hR : xorRange (m / 2) (fun j => f (m / 2 + j)) =
          xor (f (m / 2)) (xorRange (m / 2 - 1) (fun di => f (m - (di + 1)))) := by
        have hstep : ∀ n : Nat, xorRange (n + 1) (fun j => f (m / 2 + j)) =
            xor (f (m / 2)) (xorRange n (fun j => f (m / 2 + 1 + j))) := by
          intro n; induction n with
          | zero => simp [xorRange]
          | succ n ih => rw [xorRange, ih, xorRange, Bool.xor_assoc]; congr 1; congr 1; congr 1; omega
        conv => lhs; arg 1; rw [hm_eq1]
        rw [hstep (m / 2 - 1)]
        congr 1; rw [← xorRange_rev (m / 2 - 1)]
        apply xorRange_congr; intro di hdi
        congr 1; omega
      rw [hL, hR, xorRange_xor]
      cases f 0 <;> cases f (m / 2) <;>
        cases xorRange (m / 2 - 1) (fun di => f (di + 1)) <;>
        cases xorRange (m / 2 - 1) (fun di => f (m - (di + 1))) <;> rfl
    have hf_rhs : xor (xorRange m (fun a => if ha : a < m then alpha ⟨a, ha⟩ && t ⟨a, ha⟩ else false))
                      (xorRange m (fun d => if hd : 0 < d ∧ d < m then bGet beta 0 d && t ⟨d, hd.2⟩ else false)) =
        xorRange m f := by
      rw [← xorRange_xor]; apply xorRange_congr; intro d hd
      dsimp only [f]; rw [dif_pos hd, dif_pos hd]
      by_cases hd0 : d = 0
      · subst hd0; simp
      · have hpos : 0 < d ∧ d < m := by omega
        rw [dif_pos hpos, if_neg hd0]
        cases alpha ⟨d, hd⟩ <;> cases bGet beta 0 d <;> cases t ⟨d, hd⟩ <;> rfl
    have hmul_t0 : (t ⟨0, hm_pos⟩ && xor true (xorRange m f)) =
        xor (t ⟨0, hm_pos⟩) (t ⟨0, hm_pos⟩ && xorRange m f) := by
      generalize xorRange m f = y
      cases t ⟨0, hm_pos⟩ <;> cases y <;> rfl
    have hassoc : xor (xor true (xorRange m (fun a => if ha : a < m then alpha ⟨a, ha⟩ && t ⟨a, ha⟩ else false)))
                      (xorRange m (fun d => if hd : 0 < d ∧ d < m then bGet beta 0 d && t ⟨d, hd.2⟩ else false)) =
        xor true (xorRange m f) := by
      rw [← hf_rhs, Bool.xor_assoc]
    rw [hassoc, hmul_t0, hpart_m]
    have hdist_xor : ∀ a b : Bool, (t ⟨0, hm_pos⟩ && xor a b) = xor (t ⟨0, hm_pos⟩ && a) (t ⟨0, hm_pos⟩ && b) := by
      intro a b; cases t ⟨0, hm_pos⟩ <;> cases a <;> cases b <;> rfl
    rw [hdist_xor, hdist_xor, xorRange_and_left]
    have hf0 : (t ⟨0, hm_pos⟩ && f 0) = (alpha ⟨0, hm_pos⟩ && t ⟨0, hm_pos⟩) := by
      dsimp only [f]; rw [dif_pos hm_pos, if_pos rfl]
      cases alpha ⟨0, hm_pos⟩ <;> cases t ⟨0, hm_pos⟩ <;> rfl
    have hfh : (t ⟨0, hm_pos⟩ && f (m / 2)) = ((xor (alpha ⟨m / 2, by omega⟩) (bGet beta 0 (m / 2))) && t ⟨0, hm_pos⟩ && t ⟨m / 2, by omega⟩) := by
      dsimp only [f]; rw [dif_pos (by omega), if_neg (by omega)]
      cases alpha ⟨m / 2, by omega⟩ <;> cases bGet beta 0 (m / 2) <;> cases t ⟨0, hm_pos⟩ <;> cases t ⟨m / 2, by omega⟩ <;> rfl
    have hfl : xorRange (m / 2 - 1) (fun di => t ⟨0, hm_pos⟩ && xor (f (di + 1)) (f (m - (di + 1)))) =
        xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
          xor ((xor (alpha ⟨di + 1, by omega⟩) (bGet beta 0 (di + 1))) && t ⟨0, hm_pos⟩ && t ⟨di + 1, by omega⟩)
              ((xor (alpha ⟨m - (di + 1), by omega⟩) (bGet beta 0 (m - (di + 1)))) && t ⟨0, hm_pos⟩ && t ⟨m - (di + 1), by omega⟩)
          else false) := by
      apply xorRange_congr; intro di hd; rw [dif_pos hd]
      dsimp only [f]; rw [dif_pos (by omega), dif_pos (by omega), if_neg (by omega), if_neg (by omega)]
      cases t ⟨0, hm_pos⟩ <;> cases (alpha ⟨di + 1, by omega⟩ ^^ bGet beta 0 (di + 1)) <;>
        cases t ⟨di + 1, by omega⟩ <;> cases (alpha ⟨m - (di + 1), by omega⟩ ^^ bGet beta 0 (m - (di + 1))) <;>
        cases t ⟨m - (di + 1), by omega⟩ <;> rfl
    rw [hf0, hfh, hfl]
    generalize t ⟨0, hm_pos⟩ = x0
    generalize (alpha ⟨0, hm_pos⟩ && x0) = x1
    generalize ((alpha ⟨m / 2, by omega⟩ ^^ bGet beta 0 (m / 2)) && x0 && t ⟨m / 2, by omega⟩) = x2
    generalize xorRange (m / 2 - 1) (fun di => if hd : di < m / 2 - 1 then
        xor ((xor (alpha ⟨di + 1, by omega⟩) (bGet beta 0 (di + 1))) && x0 && t ⟨di + 1, by omega⟩)
            ((xor (alpha ⟨m - (di + 1), by omega⟩) (bGet beta 0 (m - (di + 1)))) && x0 && t ⟨m - (di + 1), by omega⟩)
        else false) = x3
    cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> rfl
  -- Degree 3 part: sum over allMinReps equals t 0 && xor_{0 < a < b < m} beta_{a, b} t_a t_b!
  have hr3 : xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
        let rep := (allMinReps m).get ⟨idx, hi⟩
        xorRange m (fun k => if hk : k < m then vBlock (c3Of (rhsANF3 hm ab)) ⟨idx, hi⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + rep / m) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(k + rep % m) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) =
      (t ⟨0, hm_pos⟩ && xorRange m (fun a => xorRange m (fun b => if h : 0 < a ∧ a < b ∧ b < m then bGet beta a b && t ⟨a, by omega⟩ && t ⟨b, h.2.2⟩ else false))) := by
    -- Each rep = (a, b) in allMinReps contributes the 3 unordered pairs {a, b}, {-a, b-a}, {-b, a-b} in its S_3-orbit!
    -- Wait: the 6 ordered pairs s3Pair m t a b (t = 0..5) pair up into 3 unordered pairs, each with one a' < b'!
    have hrep_eval : ∀ idx : Nat, (hi : idx < (allMinReps m).length) →
        let rep := (allMinReps m).get ⟨idx, hi⟩
        let a := rep / m
        let b := rep % m
        xorRange m (fun k => if hk : k < m then vBlock (c3Of (rhsANF3 hm ab)) ⟨idx, hi⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + a) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(k + b) % m, Nat.mod_lt _ hm_pos⟩ else false) =
        (t ⟨0, hm_pos⟩ &&
          xor (xor (bGetSym beta a b && t ⟨a % m, Nat.mod_lt _ hm_pos⟩ && t ⟨b % m, Nat.mod_lt _ hm_pos⟩)
                   (bGetSym beta ((m - a) % m) ((b + m - a) % m) && t ⟨(m - a) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(b + m - a) % m, Nat.mod_lt _ hm_pos⟩))
              (bGetSym beta ((m - b) % m) ((a + m - b) % m) && t ⟨(m - b) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(a + m - b) % m, Nat.mod_lt _ hm_pos⟩)) := by
      intro idx hi rep a b
      have hmem : rep ∈ allMinReps m := List.get_mem _ _
      dsimp [allMinReps] at hmem; rw [List.mem_filter] at hmem
      have hmin := hmem.2
      have hgood : isGoodPair m a b = true := by simp only [isMinOrbitRep, Bool.and_eq_true] at hmin; exact hmin.1.1.1.1.1
      simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hgood
      have ha_pos : 0 < a := hgood.1.1.1.1
      have hb_pos : 0 < b := hgood.1.1.1.2
      have ha_lt : a < m := hgood.1.1.2
      have hb_lt : b < m := hgood.1.2
      have hne1 : (m - a) % m ≠ 0 := by rw [Nat.mod_eq_of_lt (by omega)]; omega
      have hne2 : (m - b) % m ≠ 0 := by rw [Nat.mod_eq_of_lt (by omega)]; omega
      have hne3 : (m - b) % m ≠ (m - a) % m := by
        rw [Nat.mod_eq_of_lt (by omega), Nat.mod_eq_of_lt (by omega)]; omega
      have hcongr : xorRange m (fun k => if hk : k < m then vBlock (c3Of (rhsANF3 hm ab)) ⟨idx, hi⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + a) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(k + b) % m, Nat.mod_lt _ hm_pos⟩ else false) =
          xor (xor (xorRange m (fun k => if k = 0 then t ⟨0, hm_pos⟩ && (bGetSym beta a b && t ⟨a % m, Nat.mod_lt _ hm_pos⟩ && t ⟨b % m, Nat.mod_lt _ hm_pos⟩) else false))
                   (xorRange m (fun k => if k = (m - a) % m then t ⟨0, hm_pos⟩ && (bGetSym beta ((m - a) % m) ((b + m - a) % m) && t ⟨(m - a) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(b + m - a) % m, Nat.mod_lt _ hm_pos⟩) else false)))
              (xorRange m (fun k => if k = (m - b) % m then t ⟨0, hm_pos⟩ && (bGetSym beta ((m - b) % m) ((a + m - b) % m) && t ⟨(m - b) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(a + m - b) % m, Nat.mod_lt _ hm_pos⟩) else false)) := by
        rw [← xorRange_xor, ← xorRange_xor]; apply xorRange_congr; intro k hk
        rw [dif_pos hk]; simp only [rhsANF3, mkANF3, c3Of, vsplitR_vappend, vBlock]
        dsimp only
        have hdiv : (idx * (2 ^ r) + k) / (2 ^ r) = idx := by
          rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left _ _ hm_pos, Nat.div_eq_of_lt hk, Nat.zero_add]
        have hmod : (idx * (2 ^ r) + k) % (2 ^ r) = k := by
          rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hk]
        simp only [hdiv, hmod]
        rw [dif_pos (show idx < (allMinReps (2 ^ r)).length from hi)]
        change ((if k = 0 then bGetSym beta a b
                 else if k = (m - a) % m then bGetSym beta ((m - a) % m) ((b + m - a) % m)
                 else if k = (m - b) % m then bGetSym beta ((m - b) % m) ((a + m - b) % m)
                 else false) && t ⟨k, hk⟩ && t ⟨(k + a) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(k + b) % m, Nat.mod_lt _ hm_pos⟩) = _
        by_cases hk0 : k = 0
        · subst hk0
          simp only [if_pos rfl, if_neg hne1.symm, if_neg hne2.symm, Bool.xor_false]
          have h1 : t ⟨(0 + a) % m, Nat.mod_lt _ hm_pos⟩ = t ⟨a % m, Nat.mod_lt _ hm_pos⟩ := by congr 1; apply Fin.ext; exact congrArg (· % m) (Nat.zero_add a)
          have h2 : t ⟨(0 + b) % m, Nat.mod_lt _ hm_pos⟩ = t ⟨b % m, Nat.mod_lt _ hm_pos⟩ := by congr 1; apply Fin.ext; exact congrArg (· % m) (Nat.zero_add b)
          rw [h1, h2]
          generalize bGetSym beta a b = x1; generalize t ⟨0, hm_pos⟩ = x2
          generalize t ⟨a % m, Nat.mod_lt _ hm_pos⟩ = x3; generalize t ⟨b % m, Nat.mod_lt _ hm_pos⟩ = x4
          cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> rfl
        · by_cases hka : k = (m - a) % m
          · subst hka
            have hma : (m - a) % m = m - a := Nat.mod_eq_of_lt (by omega)
            have h1 : ((m - a) % m + a) % m = 0 := by
              rw [hma, show m - a + a = m by omega, Nat.mod_self]
            have h2 : ((m - a) % m + b) % m = (b + m - a) % m := by
              rw [hma]; congr 1; omega
            simp only [if_neg hk0, if_pos rfl, if_neg hne3.symm, Bool.false_xor, Bool.xor_false]
            have ht1 : t ⟨((m - a) % m + a) % m, Nat.mod_lt _ hm_pos⟩ = t ⟨0, hm_pos⟩ := by congr 1; apply Fin.ext; exact h1
            have ht2 : t ⟨((m - a) % m + b) % m, Nat.mod_lt _ hm_pos⟩ = t ⟨(b + m - a) % m, Nat.mod_lt _ hm_pos⟩ := by congr 1; apply Fin.ext; exact h2
            rw [ht1, ht2]
            generalize bGetSym beta ((m - a) % m) ((b + m - a) % m) = x1; generalize t ⟨0, hm_pos⟩ = x2
            generalize t ⟨(m - a) % m, Nat.mod_lt _ hm_pos⟩ = x3; generalize t ⟨(b + m - a) % m, Nat.mod_lt _ hm_pos⟩ = x4
            cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> rfl
          · by_cases hkb : k = (m - b) % m
            · subst hkb
              have hmb : (m - b) % m = m - b := Nat.mod_eq_of_lt (by omega)
              have h1 : ((m - b) % m + b) % m = 0 := by
                rw [hmb, show m - b + b = m by omega, Nat.mod_self]
              have h2 : ((m - b) % m + a) % m = (a + m - b) % m := by
                rw [hmb]; congr 1; omega
              simp only [if_neg hk0, if_neg hka, if_pos rfl, Bool.false_xor]
              have ht1 : t ⟨((m - b) % m + b) % m, Nat.mod_lt _ hm_pos⟩ = t ⟨0, hm_pos⟩ := by congr 1; apply Fin.ext; exact h1
              have ht2 : t ⟨((m - b) % m + a) % m, Nat.mod_lt _ hm_pos⟩ = t ⟨(a + m - b) % m, Nat.mod_lt _ hm_pos⟩ := by congr 1; apply Fin.ext; exact h2
              rw [ht1, ht2]
              generalize bGetSym beta ((m - b) % m) ((a + m - b) % m) = x1; generalize t ⟨0, hm_pos⟩ = x2
              generalize t ⟨(m - b) % m, Nat.mod_lt _ hm_pos⟩ = x3; generalize t ⟨(a + m - b) % m, Nat.mod_lt _ hm_pos⟩ = x4
              cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> rfl
            · simp only [if_neg hk0, if_neg hka, if_neg hkb]; rfl
      rw [hcongr, xorRange_single m 0 hm_pos, xorRange_single m ((m - a) % m) (Nat.mod_lt _ hm_pos),
          xorRange_single m ((m - b) % m) (Nat.mod_lt _ hm_pos)]
      generalize t ⟨0, hm_pos⟩ = x0
      generalize (bGetSym beta a b && t ⟨a % m, Nat.mod_lt _ hm_pos⟩ && t ⟨b % m, Nat.mod_lt _ hm_pos⟩) = x1
      generalize (bGetSym beta ((m - a) % m) ((b + m - a) % m) && t ⟨(m - a) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(b + m - a) % m, Nat.mod_lt _ hm_pos⟩) = x2
      generalize (bGetSym beta ((m - b) % m) ((a + m - b) % m) && t ⟨(m - b) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(a + m - b) % m, Nat.mod_lt _ hm_pos⟩) = x3
      cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> rfl
    have hr3_rw : xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
          let rep := (allMinReps m).get ⟨idx, hi⟩
          xorRange m (fun k => if hk : k < m then vBlock (c3Of (rhsANF3 hm ab)) ⟨idx, hi⟩ ⟨k, hk⟩ && t ⟨k, hk⟩ && t ⟨(k + rep / m) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(k + rep % m) % m, Nat.mod_lt _ hm_pos⟩ else false) else false) =
        xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
          let rep := (allMinReps m).get ⟨idx, hi⟩
          let a := rep / m
          let b := rep % m
          t ⟨0, hm_pos⟩ &&
            xor (xor (bGetSym beta a b && t ⟨a % m, Nat.mod_lt _ hm_pos⟩ && t ⟨b % m, Nat.mod_lt _ hm_pos⟩)
                     (bGetSym beta ((m - a) % m) ((b + m - a) % m) && t ⟨(m - a) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(b + m - a) % m, Nat.mod_lt _ hm_pos⟩))
                (bGetSym beta ((m - b) % m) ((a + m - b) % m) && t ⟨(m - b) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(a + m - b) % m, Nat.mod_lt _ hm_pos⟩)
          else false) :=
      xorRange_congr _ _ _ (fun idx hi => by rw [dif_pos hi, dif_pos hi]; exact hrep_eval idx hi)
    rw [hr3_rw]
    have hpull : xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
          let rep := (allMinReps m).get ⟨idx, hi⟩
          let a := rep / m
          let b := rep % m
          t ⟨0, hm_pos⟩ &&
            xor (xor (bGetSym beta a b && t ⟨a % m, Nat.mod_lt _ hm_pos⟩ && t ⟨b % m, Nat.mod_lt _ hm_pos⟩)
                     (bGetSym beta ((m - a) % m) ((b + m - a) % m) && t ⟨(m - a) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(b + m - a) % m, Nat.mod_lt _ hm_pos⟩))
                (bGetSym beta ((m - b) % m) ((a + m - b) % m) && t ⟨(m - b) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(a + m - b) % m, Nat.mod_lt _ hm_pos⟩)
          else false) =
        (t ⟨0, hm_pos⟩ && xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
          let rep := (allMinReps m).get ⟨idx, hi⟩
          let a := rep / m
          let b := rep % m
          xor (xor (bGetSym beta a b && t ⟨a % m, Nat.mod_lt _ hm_pos⟩ && t ⟨b % m, Nat.mod_lt _ hm_pos⟩)
                   (bGetSym beta ((m - a) % m) ((b + m - a) % m) && t ⟨(m - a) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(b + m - a) % m, Nat.mod_lt _ hm_pos⟩))
              (bGetSym beta ((m - b) % m) ((a + m - b) % m) && t ⟨(m - b) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(a + m - b) % m, Nat.mod_lt _ hm_pos⟩)
          else false)) := by
      conv => rhs; rw [xorRange_and_left]
      apply xorRange_congr; intro idx hi
      rw [dif_pos hi, dif_pos hi]
    rw [hpull]
    congr 1
    -- Now prove the sum over reps of the 3 unordered pairs equals the sum over 0 < a < b < m!
    -- Every unordered pair {x, y} with 0 < x < y < m has a UNIQUE rep in allMinReps (from exists_unique_minRep)!
    -- Specifically, define w(x, y) := if x < y then bGet beta x y && t x && t y else false;
    -- on any orbit {s3Pair t rep : t = 0..5}, the 6 terms pair into 3 identical pairs of (x < y) and (y < x),
    -- and selecting the 3 representatives t in {0, 4, 3} picks EXACTLY ONE from each of the 3 unordered pairs!
    let w (x y : Nat) : Bool := if h : 0 < x ∧ x < m ∧ 0 < y ∧ y < m then bGetSym beta x y && t ⟨x, h.2.1⟩ && t ⟨y, h.2.2.2⟩ else false
    have hw_sym : ∀ x y, w x y = w y x := by
      intro x y; dsimp only [w]
      by_cases h : 0 < x ∧ x < m ∧ 0 < y ∧ y < m
      · have h' : 0 < y ∧ y < m ∧ 0 < x ∧ x < m := ⟨h.2.2.1, h.2.2.2, h.1, h.2.1⟩
        rw [dif_pos h, dif_pos h', bGetSym_comm]
        cases bGetSym beta y x <;> cases t ⟨x, h.2.1⟩ <;> cases t ⟨y, h.2.2.2⟩ <;> rfl
      · have h' : ¬ (0 < y ∧ y < m ∧ 0 < x ∧ x < m) := fun hh => h ⟨hh.2.2.1, hh.2.2.2, hh.1, hh.2.1⟩
        rw [dif_neg h, dif_neg h']
    -- For each k in 0..m*m-1 with isGoodPair (k/m) (k%m) and k/m < k%m, there is a unique (idx, s in {0, 4, 3}) hitting {k/m, k%m}!
    -- Even simpler: sum over all good pairs k < m*m with k/m < k%m!
    let isOrdGood (k : Nat) : Bool := isGoodPair m (k / m) (k % m) && decide (k / m < k % m)
    -- Double-check: each rep = (a, b) in allMinReps hits 3 ordered pairs: sort(a, b), sort(-a, b-a), sort(-b, a-b)!
    -- Define the 3-to-1 projection: for any k with isOrdGood k, its unique rep in allMinReps is s3Pair t (k/m) (k%m)!
    -- Wait: since each of the 3 pairs {p_0, p_1}, {p_4, p_5}, {p_3, p_2} has ONE element with x < y (as x != y),
    -- summing `if x < y then w x y else false` over ALL 6 elements of the orbit equals `w p_0 ^^ w p_4 ^^ w p_3`!
    -- OH!! THAT'S SO CLEAN!!
    have h6_to_3 : ∀ a b : Nat, isGoodPair m a b = true →
        xor (xor (w a b) (w ((m - a) % m) ((b + m - a) % m))) (w ((m - b) % m) ((a + m - b) % m)) =
        xor (xor (xor (xor (xor
          (if (s3Pair m 0 a b).1 < (s3Pair m 0 a b).2 then w (s3Pair m 0 a b).1 (s3Pair m 0 a b).2 else false)
          (if (s3Pair m 1 a b).1 < (s3Pair m 1 a b).2 then w (s3Pair m 1 a b).1 (s3Pair m 1 a b).2 else false))
          (if (s3Pair m 2 a b).1 < (s3Pair m 2 a b).2 then w (s3Pair m 2 a b).1 (s3Pair m 2 a b).2 else false))
          (if (s3Pair m 3 a b).1 < (s3Pair m 3 a b).2 then w (s3Pair m 3 a b).1 (s3Pair m 3 a b).2 else false))
          (if (s3Pair m 4 a b).1 < (s3Pair m 4 a b).2 then w (s3Pair m 4 a b).1 (s3Pair m 4 a b).2 else false))
          (if (s3Pair m 5 a b).1 < (s3Pair m 5 a b).2 then w (s3Pair m 5 a b).1 (s3Pair m 5 a b).2 else false) := by
      intro a b hgood
      have hpair : ∀ x y : Nat, x ≠ y →
          xor (if x < y then w x y else false) (if y < x then w y x else false) = w x y := by
        intro x y hne
        by_cases h : x < y
        · rw [if_pos h, if_neg (by omega), Bool.xor_false]
        · rw [if_neg h, if_pos (by omega), Bool.false_xor, hw_sym]
      have hne0 : a ≠ b := by simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hgood; exact hgood.2
      have hg4 := s3Pair_good hm_pos hgood (t := 4)
      have hne4 : (m - a) % m ≠ (b + m - a) % m := by simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq, s3Pair] at hg4; exact hg4.2
      have hg3 := s3Pair_good hm_pos hgood (t := 3)
      have hne3 : (m - b) % m ≠ (a + m - b) % m := by simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq, s3Pair] at hg3; exact hg3.2
      have hp0 := hpair a b hne0
      have hp4 := hpair ((m - a) % m) ((b + m - a) % m) hne4
      have hp3 := hpair ((m - b) % m) ((a + m - b) % m) hne3
      dsimp only [s3Pair]
      conv => lhs; rw [← hp0, ← hp4, ← hp3]
      generalize (if a < b then w a b else false) = x0
      generalize (if b < a then w b a else false) = x1
      generalize (if (a + m - b) % m < (m - b) % m then w ((a + m - b) % m) ((m - b) % m) else false) = x2
      generalize (if (m - b) % m < (a + m - b) % m then w ((m - b) % m) ((a + m - b) % m) else false) = x3
      generalize (if (m - a) % m < (b + m - a) % m then w ((m - a) % m) ((b + m - a) % m) else false) = x4
      generalize (if (b + m - a) % m < (m - a) % m then w ((b + m - a) % m) ((m - a) % m) else false) = x5
      cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> rfl
    -- Now sum `if x < y then w x y else false` over ALL 6 conjugates of ALL reps = sum over ALL good pairs!
    let fOrd (k : Nat) : Bool := if k / m < k % m then w (k / m) (k % m) else false
    have hxorList_append : ∀ g (l1 l2 : List Nat), xorList g (l1 ++ l2) = xor (xorList g l1) (xorList g l2) := by
      intro g l1 l2; induction l1 with
      | nil => simp [xorList]
      | cons x xs ih => simp only [List.cons_append, xorList, ih, Bool.xor_assoc]
    have hxorList_xor : ∀ g1 g2 (l : List Nat), xorList (fun x => xor (g1 x) (g2 x)) l = xor (xorList g1 l) (xorList g2 l) := by
      intro g1 g2 l; induction l with
      | nil => rfl
      | cons x xs ih =>
        simp only [xorList, ih]
        cases g1 x <;> cases g2 x <;> cases xorList g1 xs <;> cases xorList g2 xs <;> rfl
    have hxorList_range : ∀ g n, xorList g (List.range n) = xorRange n g := by
      intro g n; induction n with
      | zero => rfl
      | succ n ih => rw [List.range_succ, hxorList_append, ih, xorRange]; simp [xorList]
    have hxorList_get : ∀ g (l : List Nat), xorRange l.length (fun i => if h : i < l.length then g (l.get ⟨i, h⟩) else false) = xorList g l := by
      intro g l; induction l with
      | nil => rfl
      | cons x xs ih =>
        have hstep : ∀ n (f : Nat → Bool), xorRange (n + 1) f = xor (f 0) (xorRange n (fun i => f (i + 1))) := by
          intro n f; induction n with | zero => simp [xorRange] | succ n ihn => rw [xorRange, ihn, xorRange, Bool.xor_assoc]
        simp only [List.length_cons, xorList]
        rw [hstep xs.length, dif_pos (Nat.zero_lt_succ _)]
        congr 1; rw [← ih]; apply xorRange_congr; intro i hi
        rw [dif_pos (Nat.succ_lt_succ hi), dif_pos hi]; rfl
    have hxorList_filter_eq : ∀ (g : Nat → Bool) (P : Nat → Bool) (l : List Nat),
        xorList g (l.filter P) = xorList (fun x => if P x then g x else false) l := by
      intro g P l; induction l with
      | nil => rfl
      | cons x xs ih =>
        simp only [List.filter, xorList]
        cases P x <;> simp [xorList, ih]
    -- Bijection invariance of xorList over (List.range (m*m)) under s3Pair t!
    have hxorList_s3 : ∀ t : Nat, t < 6 →
        xorList (fun k => fOrd ((s3Pair m t (k / m) (k % m)).1 * m + (s3Pair m t (k / m) (k % m)).2)) (allMinReps m) =
        xorList (fun k => if isGoodPair m (k / m) (k % m) &&
            isMinOrbitRep m (s3Pair m (s3Inv t) (k / m) (k % m)).1 (s3Pair m (s3Inv t) (k / m) (k % m)).2
            then fOrd k else false) (List.range (m * m)) := by
      intro t ht
      -- Every element of allMinReps maps bijectively via s3Pair t to the filter on List.range (m*m)!
      -- Prove via xorList_bij: for any two NoDup lists l1, l2 with bijection fwd/bwd on P1/P2 preserving g!
      have hxor_bij : ∀ (l1 l2 : List Nat) (P1 P2 : Nat → Bool) (g1 g2 : Nat → Bool) (fwd bwd : Nat → Nat),
          NoDup l1 → NoDup l2 →
          (∀ x, P1 x = true → x ∈ l1) → (∀ y, P2 y = true → y ∈ l2) →
          (∀ x, P1 x = true → P2 (fwd x) = true ∧ bwd (fwd x) = x ∧ g2 (fwd x) = g1 x) →
          (∀ y, P2 y = true → P1 (bwd y) = true ∧ fwd (bwd y) = y) →
          xorList (fun x => if P1 x then g1 x else false) l1 = xorList (fun y => if P2 y then g2 y else false) l2 := by
        intro l1 l2 P1 P2 g1 g2 fwd bwd hnd1 hnd2 hm1 hm2 hPQ hQP
        -- Count how many times `true` occurs via countPred (mod 2)!
        have hxor_eq_cp : ∀ (l : List Nat) (P g : Nat → Bool),
            xorList (fun x => if P x then g x else false) l = decide (countPred l (fun x => P x = true ∧ g x = true) % 2 = 1) := by
          intro l P g; induction l with
          | nil => rfl
          | cons x xs ih =>
            simp only [xorList, ih, countPred_cons]
            cases P x <;> cases g x
            · rw [decP_false (by simp)]; simp
            · rw [decP_false (by simp)]; simp
            · rw [decP_false (by simp)]; simp
            · rw [decP_true ⟨rfl, rfl⟩]; simp only [↓reduceIte, Bool.true_xor]
              cases h : countPred xs (fun x => P x = true ∧ g x = true) % 2 with
              | zero => simp [Nat.add_mod, h]
              | succ k =>
                have hk1 : k = 0 := by have := Nat.mod_lt (countPred xs (fun x => P x = true ∧ g x = true)) (by omega : 0 < 2); omega
                subst hk1; simp [Nat.add_mod, h]
        rw [hxor_eq_cp, hxor_eq_cp]
        congr 1; congr 1; congr 1
        exact countPred_eq_of_bij (P := fun x => P1 x = true ∧ g1 x = true) (Q := fun y => P2 y = true ∧ g2 y = true)
          hnd1 (fun x hx => hm1 x hx.1) hnd2 (fun y hy => hm2 y hy.1)
          fwd bwd
          (fun x hx => ⟨(hPQ x hx.1).1, by rw [(hPQ x hx.1).2.2, hx.2]⟩)
          (fun y hy => ⟨(hQP y hy.1).1, by
            have h1 := (hPQ (bwd y) (hQP y hy.1).1).2.2
            rw [(hQP y hy.1).2] at h1; rw [← h1, hy.2]⟩)
          (fun x hx => (hPQ x hx.1).2.1)
          (fun y hy => (hQP y hy.1).2)
      rw [allMinReps, hxorList_filter_eq]
      let fwd (k : Nat) : Nat := (s3Pair m t (k / m) (k % m)).1 * m + (s3Pair m t (k / m) (k % m)).2
      let bwd (k : Nat) : Nat := (s3Pair m (s3Inv t) (k / m) (k % m)).1 * m + (s3Pair m (s3Inv t) (k / m) (k % m)).2
      have ht_inv : s3Inv t < 6 := by match t with | 0 | 1 | 2 | 3 | 4 | 5 => decide | _ + 6 => omega
      have hcomp_lr : s3Comp (s3Inv t) t = 0 := by match t with | 0 | 1 | 2 | 3 | 4 | 5 => rfl | _ + 6 => omega
      have hcomp_rl : s3Comp t (s3Inv t) = 0 := by match t with | 0 | 1 | 2 | 3 | 4 | 5 => rfl | _ + 6 => omega
      have hdm : ∀ u k : Nat, isGoodPair m (k / m) (k % m) = true →
          let p := s3Pair m u (k / m) (k % m)
          p.1 * m + p.2 < m * m ∧ (p.1 * m + p.2) / m = p.1 ∧ (p.1 * m + p.2) % m = p.2 := by
        intro u k hk
        have hpg := s3Pair_good hm_pos hk (t := u)
        simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hpg
        have hlt : (s3Pair m u (k / m) (k % m)).1 * m + (s3Pair m u (k / m) (k % m)).2 < m * m := by
          have h3 : ((s3Pair m u (k / m) (k % m)).1 + 1) * m ≤ m * m := Nat.mul_le_mul_right m (by omega)
          rw [Nat.add_mul, Nat.one_mul] at h3; omega
        exact ⟨hlt,
          by rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left _ _ hm_pos, Nat.div_eq_of_lt hpg.1.2, Nat.zero_add],
          by rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hpg.1.2]⟩
      -- Note: filter P1 on range (m*m) only needs k < m*m!
      have hl1 : xorList (fun x => if isMinOrbitRep m (x / m) (x % m) = true then fOrd (fwd x) else false) (List.range (m * m)) =
          xorList (fun x => if (decide (x < m * m) && isMinOrbitRep m (x / m) (x % m)) = true then fOrd (fwd x) else false) (List.range (m * m)) := by
        have hgen : ∀ l : List Nat, (∀ x ∈ l, x < m * m) →
            xorList (fun x => if isMinOrbitRep m (x / m) (x % m) = true then fOrd (fwd x) else false) l =
            xorList (fun x => if (decide (x < m * m) && isMinOrbitRep m (x / m) (x % m)) = true then fOrd (fwd x) else false) l := by
          intro l hl; induction l with
          | nil => rfl
          | cons x xs ih =>
            simp only [xorList, hl x (List.mem_cons_self ..), decide_true, Bool.true_and,
                       ih (fun y hy => hl y (List.mem_cons_of_mem x hy))]
        exact hgen _ (fun x hx => List.mem_range.mp hx)
      have hl2 : xorList (fun k => if (isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv t) (k / m) (k % m)).1 (s3Pair m (s3Inv t) (k / m) (k % m)).2) = true then fOrd k else false) (List.range (m * m)) =
          xorList (fun k => if (decide (k < m * m) && isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv t) (k / m) (k % m)).1 (s3Pair m (s3Inv t) (k / m) (k % m)).2) = true then fOrd k else false) (List.range (m * m)) := by
        have hgen : ∀ l : List Nat, (∀ x ∈ l, x < m * m) →
            xorList (fun k => if (isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv t) (k / m) (k % m)).1 (s3Pair m (s3Inv t) (k / m) (k % m)).2) = true then fOrd k else false) l =
            xorList (fun k => if (decide (k < m * m) && isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv t) (k / m) (k % m)).1 (s3Pair m (s3Inv t) (k / m) (k % m)).2) = true then fOrd k else false) l := by
          intro l hl; induction l with
          | nil => rfl
          | cons x xs ih =>
            simp only [xorList, hl x (List.mem_cons_self ..), decide_true, Bool.true_and,
                       ih (fun y hy => hl y (List.mem_cons_of_mem x hy))]
        exact hgen _ (fun x hx => List.mem_range.mp hx)
      rw [hl1, hl2]
      exact hxor_bij (List.range (m * m)) (List.range (m * m))
        (fun x => decide (x < m * m) && isMinOrbitRep m (x / m) (x % m))
        (fun k => decide (k < m * m) && isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv t) (k / m) (k % m)).1 (s3Pair m (s3Inv t) (k / m) (k % m)).2)
        (fun x => fOrd (fwd x)) fOrd fwd bwd
        (noDup_range (m * m)) (noDup_range (m * m))
        (fun x hx => by simp only [Bool.and_eq_true, decide_eq_true_eq] at hx; exact List.mem_range.mpr hx.1)
        (fun y hy => by simp only [Bool.and_eq_true, decide_eq_true_eq] at hy; exact List.mem_range.mpr hy.1.1)
        (fun x hx => by
          simp only [Bool.and_eq_true, decide_eq_true_eq] at hx
          have hgx : isGoodPair m (x / m) (x % m) = true := by simp only [isMinOrbitRep, Bool.and_eq_true] at hx; exact hx.2.1.1.1.1.1
          have ⟨hflt, hd1, hd2⟩ := hdm t x hgx
          have hcomp := s3Pair_comp (Nat.div_lt_of_lt_mul hx.1) (Nat.mod_lt x hm_pos) (s3Inv t) t ht_inv ht
          rw [hcomp_lr] at hcomp
          have hfg : isGoodPair m (fwd x / m) (fwd x % m) = true := by dsimp [fwd]; rw [hd1, hd2]; exact s3Pair_good hm_pos hgx
          have hmin' : isMinOrbitRep m (s3Pair m (s3Inv t) (fwd x / m) (fwd x % m)).1 (s3Pair m (s3Inv t) (fwd x / m) (fwd x % m)).2 = true := by
            dsimp [fwd]; rw [hd1, hd2, hcomp]; exact hx.2
          have ⟨_, hd3, hd4⟩ := hdm (s3Inv t) (fwd x) hfg
          have hbk : bwd (fwd x) = x := by
            have h1 := Nat.div_add_mod (bwd (fwd x)) m; rw [Nat.mul_comm] at h1
            have h2 := Nat.div_add_mod x m; rw [Nat.mul_comm] at h2
            rw [← h1, hd3, hd4, hd1, hd2, hcomp]; dsimp [s3Pair]; exact h2
          exact ⟨by simp only [Bool.and_eq_true, decide_eq_true_eq]; exact ⟨⟨hflt, hfg⟩, hmin'⟩, hbk, rfl⟩)
        (fun y hy => by
          simp only [Bool.and_eq_true, decide_eq_true_eq] at hy
          have ⟨hblt, hd1, hd2⟩ := hdm (s3Inv t) y hy.1.2
          have hmin' : isMinOrbitRep m (bwd y / m) (bwd y % m) = true := by dsimp [bwd]; rw [hd1, hd2]; exact hy.2
          have hbg : isGoodPair m (bwd y / m) (bwd y % m) = true := by simp only [isMinOrbitRep, Bool.and_eq_true] at hmin'; exact hmin'.1.1.1.1.1
          have hcomp := s3Pair_comp (Nat.div_lt_of_lt_mul hy.1.1) (Nat.mod_lt y hm_pos) t (s3Inv t) ht ht_inv
          rw [hcomp_rl] at hcomp
          have ⟨_, hd3, hd4⟩ := hdm t (bwd y) hbg
          have hfw : fwd (bwd y) = y := by
            have h1 := Nat.div_add_mod (fwd (bwd y)) m; rw [Nat.mul_comm] at h1
            have h2 := Nat.div_add_mod y m; rw [Nat.mul_comm] at h2
            rw [← h1, hd3, hd4, hd1, hd2, hcomp]; dsimp [s3Pair]; exact h2
          exact ⟨by simp only [Bool.and_eq_true, decide_eq_true_eq]; exact ⟨hblt, hmin'⟩, hfw⟩)
    -- Now rewrite LHS via hxorList_get + h6_to_3 + hxorList_s3 and collapse!
    have hlhs_w : xorRange (allMinReps m).length (fun idx => if hi : idx < (allMinReps m).length then
        let rep := (allMinReps m).get ⟨idx, hi⟩
        xor (xor (bGetSym beta (rep / m) (rep % m) && t ⟨rep / m % m, Nat.mod_lt _ hm_pos⟩ && t ⟨rep % m % m, Nat.mod_lt _ hm_pos⟩)
                 (bGetSym beta ((m - rep / m) % m) ((rep % m + m - rep / m) % m) && t ⟨(m - rep / m) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(rep % m + m - rep / m) % m, Nat.mod_lt _ hm_pos⟩))
            (bGetSym beta ((m - rep % m) % m) ((rep / m + m - rep % m) % m) && t ⟨(m - rep % m) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(rep / m + m - rep % m) % m, Nat.mod_lt _ hm_pos⟩)
        else false) =
        xorList (fun rep =>
          xor (xor (xor (xor (xor
            (fOrd ((s3Pair m 0 (rep / m) (rep % m)).1 * m + (s3Pair m 0 (rep / m) (rep % m)).2))
            (fOrd ((s3Pair m 1 (rep / m) (rep % m)).1 * m + (s3Pair m 1 (rep / m) (rep % m)).2)))
            (fOrd ((s3Pair m 2 (rep / m) (rep % m)).1 * m + (s3Pair m 2 (rep / m) (rep % m)).2)))
            (fOrd ((s3Pair m 3 (rep / m) (rep % m)).1 * m + (s3Pair m 3 (rep / m) (rep % m)).2)))
            (fOrd ((s3Pair m 4 (rep / m) (rep % m)).1 * m + (s3Pair m 4 (rep / m) (rep % m)).2)))
            (fOrd ((s3Pair m 5 (rep / m) (rep % m)).1 * m + (s3Pair m 5 (rep / m) (rep % m)).2))) (allMinReps m) := by
      rw [← hxorList_get]
      apply xorRange_congr; intro idx hi
      rw [dif_pos hi, dif_pos hi]
      let rep := (allMinReps m).get ⟨idx, hi⟩
      have hmem : rep ∈ allMinReps m := List.get_mem _ _
      dsimp [allMinReps] at hmem; rw [List.mem_filter] at hmem
      have hgood : isGoodPair m (rep / m) (rep % m) = true := by
        have hmin := hmem.2; simp only [isMinOrbitRep, Bool.and_eq_true] at hmin; exact hmin.1.1.1.1.1
      have hgp := hgood; simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hgp
      have hw0 : (bGetSym beta (rep / m) (rep % m) && t ⟨rep / m % m, Nat.mod_lt _ hm_pos⟩ && t ⟨rep % m % m, Nat.mod_lt _ hm_pos⟩) = w (rep / m) (rep % m) := by
        dsimp only [w]; rw [dif_pos ⟨hgp.1.1.1.1, hgp.1.1.2, hgp.1.1.1.2, hgp.1.2⟩]
        simp only [Nat.mod_eq_of_lt hgp.1.1.2, Nat.mod_eq_of_lt hgp.1.2]
      have hw4 : (bGetSym beta ((m - rep / m) % m) ((rep % m + m - rep / m) % m) && t ⟨(m - rep / m) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(rep % m + m - rep / m) % m, Nat.mod_lt _ hm_pos⟩) =
          w ((m - rep / m) % m) ((rep % m + m - rep / m) % m) := by
        have hg4 := s3Pair_good hm_pos hgood (t := 4)
        simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq, s3Pair] at hg4
        dsimp only [w]; rw [dif_pos ⟨hg4.1.1.1.1, hg4.1.1.2, hg4.1.1.1.2, hg4.1.2⟩]
      have hw3 : (bGetSym beta ((m - rep % m) % m) ((rep / m + m - rep % m) % m) && t ⟨(m - rep % m) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(rep / m + m - rep % m) % m, Nat.mod_lt _ hm_pos⟩) =
          w ((m - rep % m) % m) ((rep / m + m - rep % m) % m) := by
        have hg3 := s3Pair_good hm_pos hgood (t := 3)
        simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq, s3Pair] at hg3
        dsimp only [w]; rw [dif_pos ⟨hg3.1.1.1.1, hg3.1.1.2, hg3.1.1.1.2, hg3.1.2⟩]
      have hdm_f : ∀ u : Nat, fOrd ((s3Pair m u (rep / m) (rep % m)).1 * m + (s3Pair m u (rep / m) (rep % m)).2) =
          if (s3Pair m u (rep / m) (rep % m)).1 < (s3Pair m u (rep / m) (rep % m)).2 then
            w (s3Pair m u (rep / m) (rep % m)).1 (s3Pair m u (rep / m) (rep % m)).2 else false := by
        intro u
        have hgu := s3Pair_good hm_pos hgood (t := u)
        simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hgu
        dsimp only [fOrd]
        have h1 : ((s3Pair m u (rep / m) (rep % m)).1 * m + (s3Pair m u (rep / m) (rep % m)).2) / m = (s3Pair m u (rep / m) (rep % m)).1 := by
          rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left _ _ hm_pos, Nat.div_eq_of_lt hgu.1.2, Nat.zero_add]
        have h2 : ((s3Pair m u (rep / m) (rep % m)).1 * m + (s3Pair m u (rep / m) (rep % m)).2) % m = (s3Pair m u (rep / m) (rep % m)).2 := by
          rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hgu.1.2]
        rw [h1, h2]
      dsimp only
      change (bGetSym beta (rep / m) (rep % m) && t ⟨rep / m % m, Nat.mod_lt _ hm_pos⟩ && t ⟨rep % m % m, Nat.mod_lt _ hm_pos⟩ ^^
              bGetSym beta ((m - rep / m) % m) ((rep % m + m - rep / m) % m) && t ⟨(m - rep / m) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(rep % m + m - rep / m) % m, Nat.mod_lt _ hm_pos⟩ ^^
              bGetSym beta ((m - rep % m) % m) ((rep / m + m - rep % m) % m) && t ⟨(m - rep % m) % m, Nat.mod_lt _ hm_pos⟩ && t ⟨(rep / m + m - rep % m) % m, Nat.mod_lt _ hm_pos⟩) =
        (fOrd ((s3Pair m 0 (rep / m) (rep % m)).1 * m + (s3Pair m 0 (rep / m) (rep % m)).2) ^^
         fOrd ((s3Pair m 1 (rep / m) (rep % m)).1 * m + (s3Pair m 1 (rep / m) (rep % m)).2) ^^
         fOrd ((s3Pair m 2 (rep / m) (rep % m)).1 * m + (s3Pair m 2 (rep / m) (rep % m)).2) ^^
         fOrd ((s3Pair m 3 (rep / m) (rep % m)).1 * m + (s3Pair m 3 (rep / m) (rep % m)).2) ^^
         fOrd ((s3Pair m 4 (rep / m) (rep % m)).1 * m + (s3Pair m 4 (rep / m) (rep % m)).2) ^^
         fOrd ((s3Pair m 5 (rep / m) (rep % m)).1 * m + (s3Pair m 5 (rep / m) (rep % m)).2))
      rw [hw0, hw4, hw3, h6_to_3 _ _ hgood, hdm_f 0, hdm_f 1, hdm_f 2, hdm_f 3, hdm_f 4, hdm_f 5]
    rw [hlhs_w, hxorList_xor, hxorList_xor, hxorList_xor, hxorList_xor, hxorList_xor]
    rw [hxorList_s3 0 (by omega), hxorList_s3 1 (by omega), hxorList_s3 2 (by omega),
        hxorList_s3 3 (by omega), hxorList_s3 4 (by omega), hxorList_s3 5 (by omega)]
    rw [← hxorList_xor, ← hxorList_xor, ← hxorList_xor, ← hxorList_xor, ← hxorList_xor]
    -- Every good k in List.range (m*m) hits EXACTLY ONE of s3Inv t (t = 0..5), namely the unique minRep!
    have hcollapse : xorList (fun k =>
        xor (xor (xor (xor (xor
          (if isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv 0) (k / m) (k % m)).1 (s3Pair m (s3Inv 0) (k / m) (k % m)).2 then fOrd k else false)
          (if isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv 1) (k / m) (k % m)).1 (s3Pair m (s3Inv 1) (k / m) (k % m)).2 then fOrd k else false))
          (if isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv 2) (k / m) (k % m)).1 (s3Pair m (s3Inv 2) (k / m) (k % m)).2 then fOrd k else false))
          (if isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv 3) (k / m) (k % m)).1 (s3Pair m (s3Inv 3) (k / m) (k % m)).2 then fOrd k else false))
          (if isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv 4) (k / m) (k % m)).1 (s3Pair m (s3Inv 4) (k / m) (k % m)).2 then fOrd k else false))
          (if isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv 5) (k / m) (k % m)).1 (s3Pair m (s3Inv 5) (k / m) (k % m)).2 then fOrd k else false))
        (List.range (m * m)) =
        xorList (fun k => if isGoodPair m (k / m) (k % m) then fOrd k else false) (List.range (m * m)) := by
      have hpt : ∀ k : Nat,
          xor (xor (xor (xor (xor
            (if isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv 0) (k / m) (k % m)).1 (s3Pair m (s3Inv 0) (k / m) (k % m)).2 then fOrd k else false)
            (if isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv 1) (k / m) (k % m)).1 (s3Pair m (s3Inv 1) (k / m) (k % m)).2 then fOrd k else false))
            (if isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv 2) (k / m) (k % m)).1 (s3Pair m (s3Inv 2) (k / m) (k % m)).2 then fOrd k else false))
            (if isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv 3) (k / m) (k % m)).1 (s3Pair m (s3Inv 3) (k / m) (k % m)).2 then fOrd k else false))
            (if isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv 4) (k / m) (k % m)).1 (s3Pair m (s3Inv 4) (k / m) (k % m)).2 then fOrd k else false))
            (if isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv 5) (k / m) (k % m)).1 (s3Pair m (s3Inv 5) (k / m) (k % m)).2 then fOrd k else false) =
          if isGoodPair m (k / m) (k % m) then fOrd k else false := by
        intro k
        cases hg : isGoodPair m (k / m) (k % m)
        · simp
        · obtain ⟨tu, htu, hmt, huniq⟩ := exists_unique_minRep hg
          have hf : ∀ u : Nat, u < 6 →
              isMinOrbitRep m (s3Pair m u (k / m) (k % m)).1 (s3Pair m u (k / m) (k % m)).2 = decide (u = tu) := by
            intro u hu
            by_cases h : u = tu
            · subst h; rw [hmt]; simp
            · cases hm' : isMinOrbitRep m (s3Pair m u (k / m) (k % m)).1 (s3Pair m u (k / m) (k % m)).2
              · rw [decide_eq_false h]
              · exact False.elim (h (huniq u hu hm'))
          simp only [s3Inv, hf 0 (by omega), hf 1 (by omega), hf 2 (by omega),
                     hf 3 (by omega), hf 4 (by omega), hf 5 (by omega), Bool.true_and, ↓reduceIte]
          match tu with
          | 0 | 1 | 2 | 3 | 4 | 5 => simp
          | _ + 6 => omega
      have hgen : ∀ l : List Nat,
          xorList (fun k =>
            xor (xor (xor (xor (xor
              (if isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv 0) (k / m) (k % m)).1 (s3Pair m (s3Inv 0) (k / m) (k % m)).2 then fOrd k else false)
              (if isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv 1) (k / m) (k % m)).1 (s3Pair m (s3Inv 1) (k / m) (k % m)).2 then fOrd k else false))
              (if isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv 2) (k / m) (k % m)).1 (s3Pair m (s3Inv 2) (k / m) (k % m)).2 then fOrd k else false))
              (if isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv 3) (k / m) (k % m)).1 (s3Pair m (s3Inv 3) (k / m) (k % m)).2 then fOrd k else false))
              (if isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv 4) (k / m) (k % m)).1 (s3Pair m (s3Inv 4) (k / m) (k % m)).2 then fOrd k else false))
              (if isGoodPair m (k / m) (k % m) && isMinOrbitRep m (s3Pair m (s3Inv 5) (k / m) (k % m)).1 (s3Pair m (s3Inv 5) (k / m) (k % m)).2 then fOrd k else false)) l =
          xorList (fun k => if isGoodPair m (k / m) (k % m) then fOrd k else false) l := by
        intro l; induction l with
        | nil => rfl
        | cons x xs ih => simp only [xorList, hpt x, ih]
      exact hgen (List.range (m * m))
    rw [hcollapse, hxorList_range]
    -- Split xorRange (m * m) into nested xorRange m (fun a => xorRange m (fun b => ...))!
    have h2d : ∀ F : Nat → Bool, ∀ n : Nat,
        xorRange (n * m) F = xorRange n (fun a => xorRange m (fun b => F (a * m + b))) := by
      intro F n; induction n with
      | zero => simp [xorRange]
      | succ n ih =>
        have hstep : (n + 1) * m = n * m + m := by rw [Nat.add_mul, Nat.one_mul]
        have hadd : ∀ p q : Nat, xorRange (p + q) F = xor (xorRange p F) (xorRange q (fun j => F (p + j))) := by
          intro p q; induction q with
          | zero => simp [xorRange]
          | succ q ihq => rw [← Nat.add_assoc, xorRange, ihq, xorRange, Bool.xor_assoc]
        rw [hstep, hadd, ih, xorRange]
    rw [h2d]
    apply xorRange_congr; intro a ha
    apply xorRange_congr; intro b hb
    have hdiv : (a * m + b) / m = a := by
      rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left _ _ hm_pos, Nat.div_eq_of_lt hb, Nat.zero_add]
    have hmod : (a * m + b) % m = b := by
      rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hb]
    dsimp only [fOrd, w]
    rw [hdiv, hmod]
    by_cases h : 0 < a ∧ a < b ∧ b < m
    · have hg : isGoodPair m a b = true := by unfold isGoodPair; simp [h.1, show 0 < b by omega, ha, hb, show a ≠ b by omega]
      rw [dif_pos h, if_pos hg, if_pos h.2.1, dif_pos ⟨h.1, ha, show 0 < b by omega, hb⟩]
      unfold bGetSym; rw [if_pos h.2.1]
    · rw [dif_neg h]
      by_cases hg : isGoodPair m a b = true
      · rw [if_pos hg]
        have hnot : ¬ (a < b) := by
          simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hg; omega
        rw [if_neg hnot]
      · rw [if_neg hg]
  -- Combine hr0, hr1, hr2S, hr2L, hdeg12, hr3 into evalANF3 = t 0 && evalLam0!
  unfold evalANF3; dsimp only
  dsimp only [m] at hr1 hr2S hr2L hdeg12 hr3
  rw [hr0, hr1, hr2S, hr2L, Bool.false_xor, hdeg12, hr3]
  unfold evalLam0; dsimp only
  -- Split beta sum in evalLam0 into a = 0 vs 0 < a!
  have hbeta_split : xorRange m (fun a => xorRange m (fun b => if h : a < b ∧ b < m then bGet beta a b && t ⟨a, by omega⟩ && t ⟨b, h.2⟩ else false)) =
      xor (t ⟨0, hm_pos⟩ && xorRange m (fun d => if hd : 0 < d ∧ d < m then bGet beta 0 d && t ⟨d, hd.2⟩ else false))
          (xorRange m (fun a => xorRange m (fun b => if h : 0 < a ∧ a < b ∧ b < m then bGet beta a b && t ⟨a, by omega⟩ && t ⟨b, h.2.2⟩ else false))) := by
    have hstep0 : ∀ g : Nat → Bool, xorRange m g = xor (g 0) (xorRange m (fun a => if a = 0 then false else g a)) := by
      intro g
      have h0 : xorRange m (fun a => if a = 0 then g 0 else false) = g 0 := xorRange_single m 0 hm_pos (g 0)
      rw [← h0, ← xorRange_xor]; apply xorRange_congr; intro a _
      by_cases ha0 : a = 0
      · subst ha0; simp
      · simp [ha0]
    rw [hstep0]
    congr 1
    · rw [xorRange_and_left]; apply xorRange_congr; intro b hb
      by_cases hb0 : 0 < b ∧ b < m
      · rw [dif_pos hb0, dif_pos hb0]
        cases bGet beta 0 b <;> cases t ⟨0, hm_pos⟩ <;> cases t ⟨b, hb⟩ <;> rfl
      · rw [dif_neg hb0, dif_neg hb0]; simp
    · apply xorRange_congr; intro a ha
      by_cases ha0 : a = 0
      · subst ha0; rw [if_pos rfl]
        rw [xorRange_congr m _ (fun _ => false) (fun b _ => by rw [dif_neg (by omega)]), xorRange_false]
      · rw [if_neg ha0]; apply xorRange_congr; intro b hb
        have hiff : (a < b ∧ b < m) ↔ (0 < a ∧ a < b ∧ b < m) := by omega
        by_cases h : a < b ∧ b < m
        · rw [dif_pos h, dif_pos (hiff.mp h)]
        · rw [dif_neg h, dif_neg (fun hh => h (hiff.mpr hh))]
  rw [hbeta_split]
  cases t ⟨0, hm_pos⟩ <;>
    cases xorRange m (fun a => if ha : a < m then alpha ⟨a, ha⟩ && t ⟨a, ha⟩ else false) <;>
    cases xorRange m (fun d => if hd : 0 < d ∧ d < m then bGet beta 0 d && t ⟨d, hd.2⟩ else false) <;>
    cases xorRange m (fun a => xorRange m (fun b => if h : 0 < a ∧ a < b ∧ b < m then bGet beta a b && t ⟨a, by omega⟩ && t ⟨b, h.2.2⟩ else false)) <;> rfl

/-- The 4 RS coboundary equations from Lemma 2.1 on (alpha, beta) = ab! -/
def rsEq1 {m : Nat} (hm : 0 < m) (ab : LamANF m) : Prop :=
  vsplitL ab ⟨0, hm⟩ = true

def rsEq2Long {m : Nat} (ab : LamANF m) : Prop :=
  ∀ d : Nat, (hd1 : 1 ≤ d) → (hd2 : d < m / 2) →
    xor (xor (vsplitL ab ⟨d, by omega⟩) (vsplitL ab ⟨m - d, by omega⟩))
        (xor (bGet (vsplitR ab) 0 d) (bGet (vsplitR ab) 0 (m - d))) = false

def rsEq2Short {m : Nat} (hm : 2 ≤ m) (ab : LamANF m) : Prop :=
  xor (vsplitL ab ⟨m / 2, by omega⟩) (bGet (vsplitR ab) 0 (m / 2)) = false

def rsEq3 {m : Nat} (ab : LamANF m) : Prop :=
  ∀ a b : Nat, 0 < a → a < b → b < m →
    xor (xor (bGet (vsplitR ab) a b) (bGetSym (vsplitR ab) ((m - a) % m) ((b + m - a) % m)))
        (bGetSym (vsplitR ab) ((m - b) % m) ((a + m - b) % m)) = false

def rsCoboundaryOK {m : Nat} (hm : 2 ≤ m) (ab : LamANF m) : Prop :=
  rsEq1 (by omega) ab ∧ rsEq2Long ab ∧ rsEq2Short hm ab ∧ rsEq3 ab

/-- LEMMA 2.1 COMPLETE (ALL k >= 2, m = 2^{k-1}):
    For ANY canonical degree-<=2 equivariant map lam = lamOfANF ab:
      (1) There exists a degree-<=3 lift c in ANF3Vec m making mmFunc lam c rotation-symmetric
          IF AND ONLY IF rsCoboundaryOK holds;
      (2) Whenever rsCoboundaryOK holds, the EXACT number of degree-<=3 lifts c in ANF3Vec m is
          2 ^ ((m * m + 2) / 6 + 2)! -/
theorem rs_coboundary_iff_and_card {r : Nat} (hr : 1 ≤ r) (ab : LamANF (2 ^ r)) (hcan : isCanonLam (2 ^ r) ab) :
    let m := 2 ^ r
    let hm : 2 ≤ m := two_le_pow hr
    ((∃ c : ANF3Vec m, ∀ x : Vec (2 * m), mmFunc (lamOfANF ab) (evalANF3 hm c) (rot x) = mmFunc (lamOfANF ab) (evalANF3 hm c) x) ↔
      rsCoboundaryOK hm ab) ∧
    (rsCoboundaryOK hm ab →
      cardVec (fun c : ANF3Vec m => ∀ x : Vec (2 * m), mmFunc (lamOfANF ab) (evalANF3 hm c) (rot x) = mmFunc (lamOfANF ab) (evalANF3 hm c) x) =
      2 ^ ((m * m + 2) / 6 + 2)) := by
  intro m hm
  have hm_pos : 0 < m := by omega
  have hm_even : m % 2 = 0 := by
    have : r = (r - 1) + 1 := by omega
    dsimp [m]; rw [this, Nat.pow_succ]; omega
  -- Rewrite rotation invariance as exact equation `dANF3 c = rhsANF3 hm ab`!
  have hrot_eq : ∀ c : ANF3Vec m,
      (∀ x : Vec (2 * m), mmFunc (lamOfANF ab) (evalANF3 hm c) (rot x) = mmFunc (lamOfANF ab) (evalANF3 hm c) x) ↔
      (Nback (c1Of c) = c1Of (rhsANF3 hm ab) ∧
       Nback (c2SOf c) = c2SOf (rhsANF3 hm ab) ∧
       (∀ di : Fin (m / 2 - 1), Nback (vBlock (c2LOf c) di) = vBlock (c2LOf (rhsANF3 hm ab)) di) ∧
       (∀ oi : Fin (allMinReps m).length, Nback (vBlock (c3Of c) oi) = vBlock (c3Of (rhsANF3 hm ab)) oi)) := by
    intro c
    rw [mmFunc_rot_inv_iff hm_pos (lamOfANF ab) (evalANF3 hm c) (lamOfANF_equivariant ab)]
    have hiff_anf : (∀ t : Vec m, xor (evalANF3 hm c (rot t)) (evalANF3 hm c t) = (t ⟨0, hm_pos⟩ && lamOfANF ab t ⟨0, hm_pos⟩)) ↔
        dANF3 c = rhsANF3 hm ab := by
      constructor
      · intro h
        apply evalANF3_inj hr
        intro t
        rw [← evalANF3_rot_xor hr c t, evalANF3_rhsANF3 hr ab hcan t]
        exact h t
      · intro h t
        rw [evalANF3_rot_xor hr c t, h, evalANF3_rhsANF3 hr ab hcan t]; rfl
    rw [hiff_anf]
    -- Split dANF3 c = rhsANF3 hm ab componentwise!
    have hd0 : c0Of (dANF3 c) = c0Of (rhsANF3 hm ab) := by simp [dANF3, rhsANF3, mkANF3, c0Of, vsplitL_vappend]
    have hd1 : c1Of (dANF3 c) = Nback (c1Of c) := by simp [dANF3, mkANF3, c1Of, vsplitL_vappend, vsplitR_vappend]
    have hd2S : c2SOf (dANF3 c) = Nback (c2SOf c) := by simp [dANF3, mkANF3, c2SOf, vsplitL_vappend, vsplitR_vappend]
    have hd2L : ∀ di : Fin (m / 2 - 1), vBlock (c2LOf (dANF3 c)) di = Nback (vBlock (c2LOf c) di) := by
      intro di; funext k; simp only [dANF3, mkANF3, c2LOf, vsplitL_vappend, vsplitR_vappend, vBlock]
      have hdiv : (di.val * m + k.val) / m = di.val := by
        rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left _ _ hm_pos, Nat.div_eq_of_lt k.isLt, Nat.zero_add]
      have hmod : (di.val * m + k.val) % m = k.val := by
        rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt k.isLt]
      simp only [hdiv, hmod, dif_pos (And.intro di.isLt k.isLt)]
    have hd3 : ∀ oi : Fin (allMinReps m).length, vBlock (c3Of (dANF3 c)) oi = Nback (vBlock (c3Of c) oi) := by
      intro oi; funext k; simp only [dANF3, mkANF3, c3Of, vsplitR_vappend, vBlock]
      have hdiv : (oi.val * m + k.val) / m = oi.val := by
        rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left _ _ hm_pos, Nat.div_eq_of_lt k.isLt, Nat.zero_add]
      have hmod : (oi.val * m + k.val) % m = k.val := by
        rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt k.isLt]
      simp only [hdiv, hmod, dif_pos (And.intro oi.isLt k.isLt)]
    constructor
    · intro h
      refine ⟨by rw [← hd1, h], by rw [← hd2S, h], fun di => by rw [← hd2L di, h], fun oi => by rw [← hd3 oi, h]⟩
    · rintro ⟨h1, h2S, h2L, h3⟩
      have heq_mk : ∀ u : ANF3Vec m, u = mkANF3 (c0Of u) (c1Of u) (c2SOf u) (c2LOf u) (c3Of u) := by
        intro u; simp only [mkANF3, c0Of, c1Of, c2SOf, c2LOf, c3Of, vappend_vsplit]
      rw [heq_mk (dANF3 c), heq_mk (rhsANF3 hm ab), hd0, hd1, hd2S, h1, h2S]
      have h2L_eq : c2LOf (dANF3 c) = c2LOf (rhsANF3 hm ab) := by
        funext idx
        have hdi : idx.val / m < m / 2 - 1 := Nat.div_lt_of_lt_mul (Nat.lt_of_lt_of_eq idx.isLt (Nat.mul_comm _ _))
        have hk : idx.val % m < m := Nat.mod_lt idx.val hm_pos
        have hb := congrFun (Eq.trans (hd2L ⟨idx.val / m, hdi⟩) (h2L ⟨idx.val / m, hdi⟩)) ⟨idx.val % m, hk⟩
        simp only [vBlock] at hb
        have hdm : idx.val / m * m + idx.val % m = idx.val := by rw [Nat.mul_comm]; exact Nat.div_add_mod idx.val m
        have hfin : (⟨idx.val / m * m + idx.val % m, by rw [hdm]; exact idx.isLt⟩ : Fin ((m / 2 - 1) * m)) = idx :=
          Fin.ext hdm
        rw [hfin] at hb; exact hb
      have h3_eq : c3Of (dANF3 c) = c3Of (rhsANF3 hm ab) := by
        funext idx
        have hoi : idx.val / m < (allMinReps m).length := Nat.div_lt_of_lt_mul (Nat.lt_of_lt_of_eq idx.isLt (Nat.mul_comm _ _))
        have hk : idx.val % m < m := Nat.mod_lt idx.val hm_pos
        have hb := congrFun (Eq.trans (hd3 ⟨idx.val / m, hoi⟩) (h3 ⟨idx.val / m, hoi⟩)) ⟨idx.val % m, hk⟩
        simp only [vBlock] at hb
        have hdm : idx.val / m * m + idx.val % m = idx.val := by rw [Nat.mul_comm]; exact Nat.div_add_mod idx.val m
        have hfin : (⟨idx.val / m * m + idx.val % m, by rw [hdm]; exact idx.isLt⟩ : Fin ((allMinReps m).length * m)) = idx :=
          Fin.ext hdm
        rw [hfin] at hb; exact hb
      rw [h2L_eq, h3_eq]
  -- Compute vparity of each RHS block explicitly!
  have hvp_eq : ∀ {L : Nat} (v : Vec L), vparity v = xorRange L (fun k => if h : k < L then v ⟨k, h⟩ else false) := by
    intro L v; rw [vparity_eq_xorPrefix]
    have hgen : ∀ n : Nat, xorPrefix v n = xorRange n (fun k => if h : k < L then v ⟨k, h⟩ else false) := by
      intro n; induction n with | zero => rfl | succ n ih => rw [xorPrefix, xorRange, ih]
    exact hgen L
  have hp1 : vparity (c1Of (rhsANF3 hm ab)) = false ↔ rsEq1 hm_pos ab := by
    rw [hvp_eq]
    have h1 : xorRange m (fun k => if hk : k < m then c1Of (rhsANF3 hm ab) ⟨k, hk⟩ else false) =
        xor true (vsplitL ab ⟨0, hm_pos⟩) := by
      have hc : xorRange m (fun k => if hk : k < m then c1Of (rhsANF3 hm ab) ⟨k, hk⟩ else false) =
          xorRange m (fun k => if k = 0 then xor true (vsplitL ab ⟨0, hm_pos⟩) else false) := by
        apply xorRange_congr; intro k hk
        rw [dif_pos hk]; simp only [rhsANF3, mkANF3, c1Of, vsplitL_vappend, vsplitR_vappend]
      rw [hc, xorRange_single m 0 hm_pos]
    rw [h1]; unfold rsEq1; cases vsplitL ab ⟨0, hm_pos⟩ <;> simp
  have hp2S : vparity (c2SOf (rhsANF3 hm ab)) = false ↔ rsEq2Short hm ab := by
    rw [hvp_eq]
    have h1 : xorRange (m / 2) (fun k => if hk : k < m / 2 then c2SOf (rhsANF3 hm ab) ⟨k, hk⟩ else false) =
        xor (vsplitL ab ⟨m / 2, by omega⟩) (bGet (vsplitR ab) 0 (m / 2)) := by
      have hc : xorRange (m / 2) (fun k => if hk : k < m / 2 then c2SOf (rhsANF3 hm ab) ⟨k, hk⟩ else false) =
          xorRange (m / 2) (fun k => if k = 0 then xor (vsplitL ab ⟨m / 2, by omega⟩) (bGet (vsplitR ab) 0 (m / 2)) else false) := by
        apply xorRange_congr; intro k hk
        rw [dif_pos hk]; simp only [rhsANF3, mkANF3, c2SOf, vsplitL_vappend, vsplitR_vappend]
      rw [hc, xorRange_single (m / 2) 0 (by omega)]
    rw [h1]; rfl
  have hp2L : (∀ di : Fin (m / 2 - 1), vparity (vBlock (c2LOf (rhsANF3 hm ab)) di) = false) ↔ rsEq2Long ab := by
    have hdi_val : ∀ di : Fin (m / 2 - 1),
        vparity (vBlock (c2LOf (rhsANF3 hm ab)) di) =
        xor (xor (vsplitL ab ⟨di.val + 1, by omega⟩) (vsplitL ab ⟨m - (di.val + 1), by omega⟩))
            (xor (bGet (vsplitR ab) 0 (di.val + 1)) (bGet (vsplitR ab) 0 (m - (di.val + 1)))) := by
      intro di; rw [hvp_eq]
      let d := di.val + 1
      have hne : m - d ≠ 0 := by omega
      have hc : xorRange m (fun k => if hk : k < m then vBlock (c2LOf (rhsANF3 hm ab)) di ⟨k, hk⟩ else false) =
          xor (xorRange m (fun k => if k = 0 then xor (vsplitL ab ⟨d, by omega⟩) (bGet (vsplitR ab) 0 d) else false))
              (xorRange m (fun k => if k = m - d then xor (vsplitL ab ⟨m - d, by omega⟩) (bGet (vsplitR ab) 0 (m - d)) else false)) := by
        rw [← xorRange_xor]; apply xorRange_congr; intro k hk
        rw [dif_pos hk]; simp only [rhsANF3, mkANF3, c2LOf, vsplitL_vappend, vsplitR_vappend, vBlock]
        have hdiv : (di.val * m + k) / m = di.val := by
          rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left _ _ hm_pos, Nat.div_eq_of_lt hk, Nat.zero_add]
        have hmod : (di.val * m + k) % m = k := by
          rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hk]
        simp only [hdiv, hmod, dif_pos di.isLt]
        by_cases hk0 : k = 0
        · subst hk0; simp [hne.symm, d]
        · by_cases hkmd : k = m - d
          · subst hkmd; simp [hk0, d]
          · simp [hk0, hkmd, d]
      rw [hc, xorRange_single m 0 hm_pos, xorRange_single m (m - d) (by omega)]
      cases vsplitL ab ⟨d, by omega⟩ <;> cases vsplitL ab ⟨m - d, by omega⟩ <;>
        cases bGet (vsplitR ab) 0 d <;> cases bGet (vsplitR ab) 0 (m - d) <;> rfl
    constructor
    · intro h d hd1 hd2
      have := h ⟨d - 1, by omega⟩
      rw [hdi_val] at this
      have hsub : d - 1 + 1 = d := by omega
      simp only [hsub] at this; exact this
    · intro h di; rw [hdi_val di]; exact h (di.val + 1) (by omega) (by omega)
  have hp3 : (∀ oi : Fin (allMinReps m).length, vparity (vBlock (c3Of (rhsANF3 hm ab)) oi) = false) ↔ rsEq3 ab := by
    have hoi_val : ∀ oi : Fin (allMinReps m).length,
        let rep := (allMinReps m).get oi
        let a := rep / m
        let b := rep % m
        vparity (vBlock (c3Of (rhsANF3 hm ab)) oi) =
        xor (xor (bGetSym (vsplitR ab) a b) (bGetSym (vsplitR ab) ((m - a) % m) ((b + m - a) % m)))
            (bGetSym (vsplitR ab) ((m - b) % m) ((a + m - b) % m)) := by
      intro oi rep a b; rw [hvp_eq]
      have hmem : rep ∈ allMinReps m := List.get_mem _ _
      dsimp [allMinReps] at hmem; rw [List.mem_filter] at hmem
      have hgood : isGoodPair m a b = true := by
        have hmin := hmem.2; simp only [isMinOrbitRep, Bool.and_eq_true] at hmin; exact hmin.1.1.1.1.1
      simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hgood
      have hne1 : (m - a) % m ≠ 0 := by rw [Nat.mod_eq_of_lt (by omega)]; omega
      have hne2 : (m - b) % m ≠ 0 := by rw [Nat.mod_eq_of_lt (by omega)]; omega
      have hne3 : (m - b) % m ≠ (m - a) % m := by
        rw [Nat.mod_eq_of_lt (by omega), Nat.mod_eq_of_lt (by omega)]; omega
      have hc : xorRange m (fun k => if hk : k < m then vBlock (c3Of (rhsANF3 hm ab)) oi ⟨k, hk⟩ else false) =
          xor (xor (xorRange m (fun k => if k = 0 then bGetSym (vsplitR ab) a b else false))
                   (xorRange m (fun k => if k = (m - a) % m then bGetSym (vsplitR ab) ((m - a) % m) ((b + m - a) % m) else false)))
              (xorRange m (fun k => if k = (m - b) % m then bGetSym (vsplitR ab) ((m - b) % m) ((a + m - b) % m) else false)) := by
        rw [← xorRange_xor, ← xorRange_xor]; apply xorRange_congr; intro k hk
        rw [dif_pos hk]; simp only [rhsANF3, mkANF3, c3Of, vsplitR_vappend, vBlock]
        dsimp only
        have hdiv : (oi.val * m + k) / m = oi.val := by
          rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left _ _ hm_pos, Nat.div_eq_of_lt hk, Nat.zero_add]
        have hmod : (oi.val * m + k) % m = k := by
          rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hk]
        simp only [hdiv, hmod, dif_pos oi.isLt]
        change (if k = 0 then bGetSym (vsplitR ab) a b
                else if k = (m - a) % m then bGetSym (vsplitR ab) ((m - a) % m) ((b + m - a) % m)
                else if k = (m - b) % m then bGetSym (vsplitR ab) ((m - b) % m) ((a + m - b) % m)
                else false) = _
        by_cases hk0 : k = 0
        · subst hk0; simp only [if_pos rfl, if_neg hne1.symm, if_neg hne2.symm, Bool.xor_false]
        · by_cases hka : k = (m - a) % m
          · subst hka; simp only [if_neg hk0, if_pos rfl, if_neg hne3.symm, Bool.false_xor, Bool.xor_false]
          · by_cases hkb : k = (m - b) % m
            · subst hkb; simp only [if_neg hk0, if_neg hka, if_pos rfl, Bool.false_xor]
            · simp only [if_neg hk0, if_neg hka, if_neg hkb]; rfl
      rw [hc, xorRange_single m 0 hm_pos, xorRange_single m ((m - a) % m) (Nat.mod_lt _ hm_pos),
          xorRange_single m ((m - b) % m) (Nat.mod_lt _ hm_pos)]
    -- Note: the 3-term sum is S_3-invariant on good pairs!
    let sum3 (x y : Nat) : Bool :=
      xor (xor (bGetSym (vsplitR ab) x y) (bGetSym (vsplitR ab) ((m - x) % m) ((y + m - x) % m)))
          (bGetSym (vsplitR ab) ((m - y) % m) ((x + m - y) % m))
    have hsum3_s3 : ∀ t x y : Nat, t < 6 → isGoodPair m x y = true →
        sum3 (s3Pair m t x y).1 (s3Pair m t x y).2 = sum3 x y := by
      intro t x y ht hgx
      have hgx' := hgx; simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hgx'
      have hsw : ∀ u v : Nat, u < m → v < m → sum3 v u = sum3 u v := by
        intro u v _ _; dsimp only [sum3]; rw [bGetSym_comm (vsplitR ab) v u]
        cases bGetSym (vsplitR ab) u v <;> cases bGetSym (vsplitR ab) ((m - u) % m) ((v + m - u) % m) <;>
          cases bGetSym (vsplitR ab) ((m - v) % m) ((u + m - v) % m) <;> rfl
      have hs23 : ∀ u v : Nat, u < m → v < m →
          sum3 ((u + m - v) % m) ((m - v) % m) = sum3 u v := by
        intro u v hu hv
        dsimp only [sum3]
        -- Use s3Pair_comp to simplify the 3 pairs!
        have hp4 := s3Pair_comp hu hv 4 2 (by omega) (by omega)
        have hp3 := s3Pair_comp hu hv 3 2 (by omega) (by omega)
        -- s3Pair 4 (s3Pair 2 u v) = s3Pair 5 u v = ((v + m - u) % m, (m - u) % m)
        -- s3Pair 3 (s3Pair 2 u v) = s3Pair 1 u v = (v, u)
        have h4_1 : (m - (u + m - v) % m) % m = (v + m - u) % m := congrArg Prod.fst hp4
        have h4_2 : ((m - v) % m + m - (u + m - v) % m) % m = (m - u) % m := congrArg Prod.snd hp4
        have h3_1 : (m - (m - v) % m) % m = v := congrArg Prod.fst hp3
        have h3_2 : ((u + m - v) % m + m - (m - v) % m) % m = u := congrArg Prod.snd hp3
        rw [h4_1, h4_2, h3_1, h3_2]
        rw [bGetSym_comm (vsplitR ab) ((u + m - v) % m) ((m - v) % m),
            bGetSym_comm (vsplitR ab) ((v + m - u) % m) ((m - u) % m),
            bGetSym_comm (vsplitR ab) v u]
        cases bGetSym (vsplitR ab) u v <;> cases bGetSym (vsplitR ab) ((m - u) % m) ((v + m - u) % m) <;>
          cases bGetSym (vsplitR ab) ((m - v) % m) ((u + m - v) % m) <;> rfl
      match t with
      | 0 => rfl
      | 1 => exact hsw x y hgx'.1.1.2 hgx'.1.2
      | 2 => exact hs23 x y hgx'.1.1.2 hgx'.1.2
      | 3 =>
        dsimp [s3Pair]; rw [hsw _ _ (Nat.mod_lt _ hm_pos) (Nat.mod_lt _ hm_pos), hs23 x y hgx'.1.1.2 hgx'.1.2]
      | 4 =>
        dsimp [s3Pair]; rw [hsw _ _ (Nat.mod_lt _ hm_pos) (Nat.mod_lt _ hm_pos),
                            hs23 y x hgx'.1.2 hgx'.1.1.2, hsw x y hgx'.1.1.2 hgx'.1.2]
      | 5 =>
        dsimp [s3Pair]; rw [hs23 y x hgx'.1.2 hgx'.1.1.2, hsw x y hgx'.1.1.2 hgx'.1.2]
      | _ + 6 => omega
    constructor
    · intro hall a b ha hab hb
      have hb' : b < m := hb
      have hg : isGoodPair m a b = true := by unfold isGoodPair; simp [ha, show 0 < b by omega, show a < m by omega, hb', show a ≠ b by omega]
      obtain ⟨tu, htu, hmin, _⟩ := exists_unique_minRep hg
      let p := s3Pair m tu a b
      have hpg := s3Pair_good hm_pos hg (t := tu)
      simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hpg
      have hp1 : p.1 < m := hpg.1.1.2
      have hp2 : p.2 < m := hpg.1.2
      let k0 := p.1 * m + p.2
      have hk0_lt : k0 < m * m := by
        have h3 : (p.1 + 1) * m ≤ m * m := Nat.mul_le_mul_right m (by omega)
        rw [Nat.add_mul, Nat.one_mul] at h3; dsimp [k0]; omega
      have hdm1 : k0 / m = p.1 := by
        dsimp [k0]; rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_div_left _ _ hm_pos, Nat.div_eq_of_lt hp2, Nat.zero_add]
      have hdm2 : k0 % m = p.2 := by
        dsimp [k0]; rw [Nat.add_comm, Nat.mul_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hp2]
      have hmem : k0 ∈ allMinReps m := by
        dsimp [allMinReps]; rw [List.mem_filter]
        exact ⟨List.mem_range.mpr hk0_lt, by rw [hdm1, hdm2]; exact hmin⟩
      obtain ⟨oi, hoi⟩ := List.mem_iff_get.mp hmem
      have h0 := hall oi
      rw [hoi_val oi, hoi, hdm1, hdm2] at h0
      change sum3 p.1 p.2 = false at h0
      rw [hsum3_s3 tu a b htu hg] at h0
      dsimp only [sum3] at h0
      unfold bGetSym at h0; rw [if_pos hab] at h0; exact h0
    · intro h3 oi
      rw [hoi_val oi]
      let rep := (allMinReps m).get oi
      have hmem : rep ∈ allMinReps m := List.get_mem _ _
      dsimp [allMinReps] at hmem; rw [List.mem_filter] at hmem
      have hgood : isGoodPair m (rep / m) (rep % m) = true := by
        have hmin := hmem.2; simp only [isMinOrbitRep, Bool.and_eq_true] at hmin; exact hmin.1.1.1.1.1
      have hgp := hgood; simp only [isGoodPair, Bool.and_eq_true, decide_eq_true_eq] at hgp
      by_cases hlt : rep / m < rep % m
      · have heq := h3 (rep / m) (rep % m) hgp.1.1.1.1 hlt hgp.1.2
        unfold bGetSym; rw [if_pos hlt]; exact heq
      · have hgt : rep % m < rep / m := by omega
        have hswap := hsum3_s3 1 (rep / m) (rep % m) (by omega) hgood
        dsimp only [sum3, s3Pair] at hswap
        rw [← hswap]
        have heq := h3 (rep % m) (rep / m) hgp.1.1.1.2 hgt hgp.1.1.2
        unfold bGetSym; rw [if_pos hgt]; exact heq
  -- Combine solvability and product cardinality!
  constructor
  · constructor
    · rintro ⟨c, hc⟩
      obtain ⟨h1, h2S, h2L, h3⟩ := (hrot_eq c).mp hc
      refine ⟨hp1.mp ((Nback_coboundary_iff hm_pos _).mp ⟨c1Of c, h1⟩),
              hp2L.mp ((block_Nback_solvable_iff hm_pos _).mp ⟨c2LOf c, h2L⟩),
              hp2S.mp ((Nback_coboundary_iff (by omega) _).mp ⟨c2SOf c, h2S⟩),
              hp3.mp ((block_Nback_solvable_iff hm_pos _).mp ⟨c3Of c, h3⟩)⟩
    · rintro ⟨h1, h2L, h2S, h3⟩
      obtain ⟨c1, hc1⟩ := (Nback_coboundary_iff hm_pos _).mpr (hp1.mpr h1)
      obtain ⟨c2S, hc2S⟩ := (Nback_coboundary_iff (by omega) _).mpr (hp2S.mpr h2S)
      obtain ⟨c2L, hc2L⟩ := (block_Nback_solvable_iff hm_pos _).mpr (hp2L.mpr h2L)
      obtain ⟨c3, hc3⟩ := (block_Nback_solvable_iff hm_pos _).mpr (hp3.mpr h3)
      refine ⟨mkANF3 vzero c1 c2S c2L c3, (hrot_eq _).mpr ?_⟩
      simp only [mkANF3, c1Of, c2SOf, c2LOf, c3Of, vsplitL_vappend, vsplitR_vappend]
      exact ⟨hc1, hc2S, hc2L, hc3⟩
  · rintro ⟨h1, h2L, h2S, h3⟩
    have hcongr : cardVec (fun c : ANF3Vec m => ∀ x : Vec (2 * m), mmFunc (lamOfANF ab) (evalANF3 hm c) (rot x) = mmFunc (lamOfANF ab) (evalANF3 hm c) x) =
        cardVec (fun c : ANF3Vec m =>
          (((True ∧ Nback (vsplitR (vsplitL (vsplitL (vsplitL c)))) = c1Of (rhsANF3 hm ab)) ∧
            Nback (vsplitR (vsplitL (vsplitL c))) = c2SOf (rhsANF3 hm ab)) ∧
            (∀ di : Fin (m / 2 - 1), Nback (vBlock (vsplitR (vsplitL c)) di) = vBlock (c2LOf (rhsANF3 hm ab)) di)) ∧
            (∀ oi : Fin (allMinReps m).length, Nback (vBlock (vsplitR c) oi) = vBlock (c3Of (rhsANF3 hm ab)) oi)) := by
      unfold cardVec; apply countPred_congr; intro c _
      rw [hrot_eq c]; simp only [c1Of, c2SOf, c2LOf, c3Of, true_and]
      exact ⟨fun ⟨h1, h2S, h2L, h3⟩ => ⟨⟨⟨h1, h2S⟩, h2L⟩, h3⟩,
             fun ⟨⟨⟨h1, h2S⟩, h2L⟩, h3⟩ => ⟨h1, h2S, h2L, h3⟩⟩
    rw [hcongr]
    rw [cardVec_prod
          (P := fun v => ((True ∧ Nback (vsplitR (vsplitL (vsplitL v))) = c1Of (rhsANF3 hm ab)) ∧
            Nback (vsplitR (vsplitL v)) = c2SOf (rhsANF3 hm ab)) ∧
            (∀ di : Fin (m / 2 - 1), Nback (vBlock (vsplitR v) di) = vBlock (c2LOf (rhsANF3 hm ab)) di))
          (Q := fun w => ∀ oi : Fin (allMinReps m).length, Nback (vBlock w oi) = vBlock (c3Of (rhsANF3 hm ab)) oi)]
    rw [cardVec_prod
          (P := fun v => (True ∧ Nback (vsplitR (vsplitL v)) = c1Of (rhsANF3 hm ab)) ∧
            Nback (vsplitR v) = c2SOf (rhsANF3 hm ab))
          (Q := fun w => ∀ di : Fin (m / 2 - 1), Nback (vBlock w di) = vBlock (c2LOf (rhsANF3 hm ab)) di)]
    rw [cardVec_prod
          (P := fun v => True ∧ Nback (vsplitR v) = c1Of (rhsANF3 hm ab))
          (Q := fun w => Nback w = c2SOf (rhsANF3 hm ab))]
    rw [cardVec_prod
          (P := fun _ : Vec 1 => True)
          (Q := fun w => Nback w = c1Of (rhsANF3 hm ab))]
    rw [cardVec_true,
        cardVec_Nback_fiber hm_pos _ (hp1.mpr h1),
        cardVec_Nback_fiber (by omega) _ (hp2S.mpr h2S),
        cardVec_block_Nback_fiber hm_pos _ (hp2L.mpr h2L),
        cardVec_block_Nback_fiber hm_pos _ (hp3.mpr h3),
        allMinReps_length hr]
    -- Arithmetic: 2^1 * 2 * 2 * 2^(m/2 - 1) * 2^((m-1)*(m-2)/6) = 2^((m*m + 2)/6 + 2)!
    have hpow_comb : 2 ^ 1 * 2 * 2 * 2 ^ (m / 2 - 1) * 2 ^ ((m - 1) * (m - 2) / 6) =
        2 ^ (2 + m / 2 + (m - 1) * (m - 2) / 6) := by
      have h1 : 2 ^ 1 * 2 * 2 = 2 ^ 3 := rfl
      rw [h1, ← Nat.pow_add, ← Nat.pow_add]
      congr 1; omega
    rw [hpow_comb]
    congr 1
    -- Show 2 + m/2 + (m-1)*(m-2)/6 = (m*m + 2)/6 + 2 for m = 2^r (r >= 1)!
    have hmod6 := pow_two_mod_six (r + 1) (by omega)
    have hpow_r : 2 ^ (r + 1 - 1) = m := rfl
    have hdiv6 : 6 ∣ (m - 1) * (m - 2) := by
      by_cases hpar : (r + 1) % 2 = 0
      · have hm6 : m % 6 = 2 := by rw [← hpow_r]; exact hmod6.1 hpar
        have h6 : ((m - 1) * (m - 2)) % 6 = 0 := by
          have ⟨q, hq⟩ : ∃ q, m = 6 * q + 2 := ⟨(m - 2) / 6, by omega⟩
          rw [hq, show 6 * q + 2 - 1 = 6 * q + 1 by omega, show 6 * q + 2 - 2 = 6 * q by omega]
          rw [Nat.mul_mod]; simp
        exact Nat.dvd_of_mod_eq_zero h6
      · have hm6 : m % 6 = 4 := by rw [← hpow_r]; exact hmod6.2 (by omega)
        have h6 : ((m - 1) * (m - 2)) % 6 = 0 := by
          have ⟨q, hq⟩ : ∃ q, m = 6 * q + 4 := ⟨(m - 4) / 6, by omega⟩
          rw [hq, show 6 * q + 4 - 1 = 6 * q + 3 by omega, show 6 * q + 4 - 2 = 6 * q + 2 by omega]
          rw [Nat.mul_mod, Nat.add_mod, Nat.add_mod]; simp
        exact Nat.dvd_of_mod_eq_zero h6
    have heq6 := Nat.mul_div_cancel' hdiv6
    have hexp_mul : (m - 1) * (m - 2) + 3 * m = m * m + 2 := by
      obtain ⟨k, hk⟩ : ∃ k, m = k + 2 := ⟨m - 2, by omega⟩
      rw [hk, show k + 2 - 1 = k + 1 by omega, show k + 2 - 2 = k by omega]
      rw [Nat.add_mul, Nat.one_mul, Nat.add_mul, Nat.mul_add, Nat.mul_add]
      omega
    have h6mul : 6 * (m / 2 + (m - 1) * (m - 2) / 6) = m * m + 2 := by
      rw [Nat.mul_add, heq6]
      have h3m : 6 * (m / 2) = 3 * m := by omega
      rw [h3m, Nat.add_comm, hexp_mul]
    have hdiv_eq : (m * m + 2) / 6 = m / 2 + (m - 1) * (m - 2) / 6 := by
      rw [← h6mul, Nat.mul_div_right _ (by omega)]
    omega

end JordanFlag
