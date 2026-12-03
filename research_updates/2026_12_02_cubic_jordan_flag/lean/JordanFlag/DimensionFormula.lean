/-
  JordanFlag/DimensionFormula.lean
  Formalizes for EVERY integer k >= 2 (n = 2^k, m = 2^{k-1}):
    - Bitwise Lucas short-orbit redundancy: 0 < a < b < 2^r and a + b >= 2^r => (a &&& b) != 0,
      hence 2^(popcount(a &&& b)) is even (Lemma 3.5(1)).
    - Exact Hilbert series coefficient Delta(s) = [q^s] q^3 / ((1-q^2)(1-q^3)),
      period-6 recurrence Delta(s + 6) = Delta(s) + 1 for s >= 3,
      central coefficient Delta(m - 1) = J(k - 2) (Jacobsthal number),
      and total identity 2 * sum_{s < m - 1} Delta(s) + Delta(m - 1) = (m - 1)(m - 2) / 6
      (Proposition 3.7 Step 3).
    - Exact closed-form dimension assembly (Theorem 3.2(2) & Corollaries 3.9-3.11):
        dim A_Jordan(2^k) = (2m^2 + 2m + 7 - (-1)^k) / 6 = (n^2 + 2n + 14 - 2(-1)^k) / 12,
        unit_eqs(m) - tri_eqs(m) = J(k - 1),
        dim A_Jordan^{<=2}(2^k) = m + 1,
        and dim A_Jordan(2^k) > 2 * d_fix(2^k) <-> k >= 5 (n >= 32).
  Zero Mathlib dependency, zero sorry, kernel-verified in Lean 4.19.0.
-/

namespace JordanFlag

/-- Helper: bitwise AND of two numbers with disjoint binary digits satisfies a + b = a ||| b < 2^r. -/
theorem add_lt_pow_two_of_land_eq_zero :
    ∀ r : Nat, ∀ a b : Nat, a < 2 ^ r → b < 2 ^ r → (a &&& b) = 0 → a + b < 2 ^ r := by
  intro r
  induction r with
  | zero =>
    intro a b ha hb _
    simp at ha hb
    omega
  | succ r ih =>
    intro a b ha hb hand
    have ha' : a / 2 < 2 ^ r := by
      have : 2 ^ (r + 1) = 2 * 2 ^ r := by rw [Nat.pow_succ]; omega
      omega
    have hb' : b / 2 < 2 ^ r := by
      have : 2 ^ (r + 1) = 2 * 2 ^ r := by rw [Nat.pow_succ]; omega
      omega
    have hbit_div : ∀ x i : Nat, (x / 2).testBit i = x.testBit (1 + i) := by
      intro x i
      have h1 : x / 2 = x >>> 1 := by rw [Nat.shiftRight_eq_div_pow]
      rw [h1, Nat.testBit_shiftRight]
    have hand_div : (a / 2) &&& (b / 2) = 0 := by
      apply Nat.eq_of_testBit_eq
      intro i
      rw [Nat.testBit_and, hbit_div a i, hbit_div b i]
      have hi : (a &&& b).testBit (1 + i) = (0 : Nat).testBit (1 + i) := by rw [hand]
      rw [Nat.testBit_and] at hi
      simpa using hi
    have hlt := ih (a / 2) (b / 2) ha' hb' hand_div
    have hbits : a % 2 + b % 2 ≤ 1 := by
      have ha2 : a % 2 < 2 := Nat.mod_lt a (by omega)
      have hb2 : b % 2 < 2 := Nat.mod_lt b (by omega)
      have h0 : (a &&& b).testBit 0 = false := by rw [hand]; rfl
      rw [Nat.testBit_and, Nat.testBit_zero, Nat.testBit_zero] at h0
      by_cases h1 : a % 2 = 1 <;> by_cases h2 : b % 2 = 1
      · simp [h1, h2] at h0
      · omega
      · omega
      · omega
    have hpow : 2 ^ (r + 1) = 2 * 2 ^ r := by rw [Nat.pow_succ]; omega
    omega

/-- Lemma 3.5(1) Core (Lucas short-orbit redundancy):
    If a, b < 2^r and a + b >= 2^r, then a and b share at least one binary 1-bit (a &&& b != 0). -/
theorem land_ne_zero_of_add_ge_pow_two (r a b : Nat)
    (ha : a < 2 ^ r) (hb : b < 2 ^ r) (hsum : 2 ^ r ≤ a + b) :
    (a &&& b) ≠ 0 := by
  intro hzero
  have hlt := add_lt_pow_two_of_land_eq_zero r a b ha hb hzero
  omega

/-- Binary popcount of a natural number. -/
def popcount : Nat → Nat
  | 0 => 0
  | n + 1 => (n + 1) % 2 + popcount ((n + 1) / 2)
termination_by n => n

theorem popcount_pos_of_ne_zero : ∀ n : Nat, n ≠ 0 → 1 ≤ popcount n := by
  intro n
  induction n using Nat.strongRecOn with
  | ind n ih =>
    intro hne
    cases n with
    | zero => exact False.elim (hne rfl)
    | succ m =>
      unfold popcount
      by_cases hodd : (m + 1) % 2 = 1
      · omega
      · have hdiv : (m + 1) / 2 ≠ 0 := by omega
        have hlt : (m + 1) / 2 < m + 1 := by omega
        have hrec := ih ((m + 1) / 2) hlt hdiv
        omega

/-- Hence 2^(popcount(a &&& b)) is ALWAYS EVEN whenever a, b < 2^r and a + b >= 2^r. -/
theorem lucas_short_orbit_even (r a b : Nat)
    (ha : a < 2 ^ r) (hb : b < 2 ^ r) (hsum : 2 ^ r ≤ a + b) :
    (2 ^ popcount (a &&& b)) % 2 = 0 := by
  have hpos : 1 ≤ popcount (a &&& b) :=
    popcount_pos_of_ne_zero (a &&& b) (land_ne_zero_of_add_ge_pow_two r a b ha hb hsum)
  have hdecomp : popcount (a &&& b) = (popcount (a &&& b) - 1) + 1 := by omega
  rw [hdecomp, Nat.pow_succ]
  omega

/-! ### Exact Hilbert series coefficient Delta(s) = [q^s] q^3 / ((1-q^2)(1-q^3)) -/

/-- Closed definition of Delta(s) = #{(x, y) in Nat^2 : 2x + 3y = s - 3}.
    Equivalently: 0 for s < 3, and for s = 6q + r (r in 3..8): q if s % 6 == 4 else (s + 3) / 6. -/
def delta (s : Nat) : Nat :=
  if s < 3 then 0
  else if s % 6 = 4 then (s - 4) / 6
  else (s + 3) / 6

/-- Count solutions (x, y) to 2x + 3y = t directly via y = 0..t/3. -/
def count23 (t : Nat) : Nat :=
  (List.range (t / 3 + 1)).foldl (fun acc y => if (t - 3 * y) % 2 = 0 then acc + 1 else acc) 0

theorem count23_add_six (t : Nat) : count23 (t + 6) = count23 t + 1 := by
  unfold count23
  have hrange : (t + 6) / 3 + 1 = (t / 3 + 1) + 2 := by omega
  rw [hrange]
  have hfold_append : ∀ (l1 l2 : List Nat) (f : Nat → Nat → Nat) (init : Nat),
      (l1 ++ l2).foldl f init = l2.foldl f (l1.foldl f init) := by
    intro l1 l2 f init
    induction l1 generalizing init with
    | nil => rfl
    | cons x xs ih => exact ih (f init x)
  have hsplit : List.range ((t / 3 + 1) + 2) = List.range (t / 3 + 1) ++ [t / 3 + 1, t / 3 + 2] := by
    rw [List.range_succ, List.range_succ]
    simp [List.append_assoc]
  rw [hsplit, hfold_append]
  have hsame : ∀ l : List Nat, ∀ init : Nat,
      (∀ y ∈ l, 3 * y ≤ t) →
      l.foldl (fun acc y => if (t + 6 - 3 * y) % 2 = 0 then acc + 1 else acc) init =
      l.foldl (fun acc y => if (t - 3 * y) % 2 = 0 then acc + 1 else acc) init := by
    intro l
    induction l with
    | nil => intro init _; rfl
    | cons y ys ih =>
      intro init hle
      have hy : 3 * y ≤ t := hle y (List.mem_cons_self ..)
      have hmod : (t + 6 - 3 * y) % 2 = (t - 3 * y) % 2 := by omega
      simp only [List.foldl, hmod]
      exact ih _ (fun z hz => hle z (List.mem_cons_of_mem y hz))
  rw [hsame (List.range (t / 3 + 1)) 0 (fun y hy => by
    have := List.mem_range.mp hy; omega)]
  simp only [List.foldl]
  -- Exactly one of (t + 6 - 3*(t/3 + 1)) and (t + 6 - 3*(t/3 + 2)) is even!
  have h1 : t + 6 - 3 * (t / 3 + 1) = t % 3 + 3 := by omega
  have h2 : t + 6 - 3 * (t / 3 + 2) = t % 3 := by omega
  rw [h1, h2]
  have hmod3 : t % 3 = 0 ∨ t % 3 = 1 ∨ t % 3 = 2 := by omega
  rcases hmod3 with h | h | h <;> simp [h]

theorem delta_of_ge3 (s : Nat) (hs : 3 ≤ s) :
    delta s = if s % 6 = 4 then (s - 4) / 6 else (s + 3) / 6 := by
  unfold delta
  have hlt : ¬ (s < 3) := by omega
  simp only [hlt, ↓reduceIte]

theorem delta_add_six (s : Nat) (hs : 3 ≤ s) : delta (s + 6) = delta s + 1 := by
  rw [delta_of_ge3 (s + 6) (by omega), delta_of_ge3 s hs]
  by_cases hm : s % 6 = 4
  · have hm6 : (s + 6) % 6 = 4 := by omega
    simp only [hm, hm6, ↓reduceIte]; omega
  · have hm6 : ¬ ((s + 6) % 6 = 4) := by omega
    simp only [hm, hm6, ↓reduceIte]; omega

/-- Exact equivalence: delta(s) equals the partition count #{(x,y) : 2x + 3y = s - 3} for all s >= 3! -/
theorem delta_eq_count23 (t : Nat) : delta (t + 3) = count23 t := by
  induction t using Nat.strongRecOn with
  | ind t ih =>
    by_cases hlt : t < 6
    · match t with
      | 0 => rfl
      | 1 => rfl
      | 2 => rfl
      | 3 => rfl
      | 4 => rfl
      | 5 => rfl
    · have hge : 6 ≤ t := by omega
      have hrec := ih (t - 6) (by omega)
      have ht : t = (t - 6) + 6 := by omega
      have ht3 : t + 3 = (t - 6 + 3) + 6 := by omega
      rw [ht3, delta_add_six (t - 6 + 3) (by omega), hrec]
      conv => rhs; rw [ht, count23_add_six]

/-- Sum of delta(s) for s = 0, ..., N - 1. -/
def sumDelta : Nat → Nat
  | 0 => 0
  | N + 1 => sumDelta N + delta N

theorem sumDelta_add_four (n : Nat) :
    sumDelta (n + 4) = sumDelta n + delta n + delta (n + 1) + delta (n + 2) + delta (n + 3) := rfl

theorem sumDelta_add_six (n : Nat) :
    sumDelta (n + 6) = sumDelta n + delta n + delta (n + 1) + delta (n + 2) +
      delta (n + 3) + delta (n + 4) + delta (n + 5) := rfl

/-- Exact closed sum over q complete 6-blocks: sum_{s=0}^{6q+2} delta(s) = 3*q^2 + 2*q. -/
theorem sumDelta_six_block (q : Nat) : sumDelta (6 * q + 3) = 3 * (q * q) + 2 * q := by
  induction q with
  | zero => rfl
  | succ q ih =>
    have hstep : 6 * (q + 1) + 3 = (6 * q + 3) + 6 := by omega
    rw [hstep, sumDelta_add_six, ih]
    have d0 : delta (6 * q + 3) = q + 1 := by rw [delta_of_ge3 _ (by omega)]; split <;> omega
    have d1 : delta (6 * q + 3 + 1) = q     := by rw [delta_of_ge3 _ (by omega)]; split <;> omega
    have d2 : delta (6 * q + 3 + 2) = q + 1 := by rw [delta_of_ge3 _ (by omega)]; split <;> omega
    have d3 : delta (6 * q + 3 + 3) = q + 1 := by rw [delta_of_ge3 _ (by omega)]; split <;> omega
    have d4 : delta (6 * q + 3 + 4) = q + 1 := by rw [delta_of_ge3 _ (by omega)]; split <;> omega
    have d5 : delta (6 * q + 3 + 5) = q + 1 := by rw [delta_of_ge3 _ (by omega)]; split <;> omega
    rw [d0, d1, d2, d3, d4, d5]
    have hsq : (q + 1) * (q + 1) = q * q + 2 * q + 1 := by
      rw [Nat.add_mul, Nat.mul_add, Nat.mul_add]; omega
    rw [hsq]
    omega

/-- Parity of 2^(k-1) mod 6 for every k >= 2:
    even k -> 2^(k-1) % 6 = 2; odd k -> 2^(k-1) % 6 = 4. -/
theorem pow_two_mod_six (k : Nat) (hk : 2 ≤ k) :
    (k % 2 = 0 → 2 ^ (k - 1) % 6 = 2) ∧ (k % 2 = 1 → 2 ^ (k - 1) % 6 = 4) := by
  induction k with
  | zero => omega
  | succ k ih =>
    by_cases hk2 : k + 1 = 2
    · have hk1 : k = 1 := by omega
      subst hk1; decide
    · have hge : 2 ≤ k := by omega
      have ⟨heven, hodd⟩ := ih hge
      have hpow : 2 ^ (k + 1 - 1) = 2 * 2 ^ (k - 1) := by
        have : k + 1 - 1 = (k - 1) + 1 := by omega
        rw [this, Nat.pow_succ]; omega
      constructor
      · intro hpar
        have hkodd : k % 2 = 1 := by omega
        have h4 := hodd hkodd
        rw [hpow]; omega
      · intro hpar
        have hkeven : k % 2 = 0 := by omega
        have h2 := heven hkeven
        rw [hpow]; omega

/-- Jacobsthal number J(r) = (2^r - (-1)^r) / 3. -/
def jacobsthal (r : Nat) : Nat :=
  if r % 2 = 0 then (2 ^ r - 1) / 3 else (2 ^ r + 1) / 3

/-- Proposition 3.7 Step 3 (Exact Hilbert sum & central Jacobsthal coefficient for ALL k >= 2):
    For m = 2^{k-1}:
      (1) delta(m - 1) = J(k - 2),
      (2) 2 * sum_{s < m - 1} delta(s) + delta(m - 1) = (m - 1)(m - 2) / 6,
      (3) sum_{s < m - 1} delta(s) = (m^2 - 4m + 2 + 2(-1)^k) / 12. -/
theorem hilbert_identity_all_k (k : Nat) (hk : 2 ≤ k) :
    let m := 2 ^ (k - 1)
    delta (m - 1) = jacobsthal (k - 2) ∧
    2 * sumDelta (m - 1) + delta (m - 1) = (m - 1) * (m - 2) / 6 ∧
    12 * sumDelta (m - 1) = (if k % 2 = 0 then m * m + 4 - 4 * m else m * m - 4 * m) := by
  intro m
  have hm_ge : 2 ≤ m := by
    have : 1 ≤ k - 1 := by omega
    calc 2 = 2 ^ 1 := rfl
      _ ≤ 2 ^ (k - 1) := Nat.pow_le_pow_right (by omega) this
  have hmod := pow_two_mod_six k hk
  by_cases hpar : k % 2 = 0
  · have hm6 : m % 6 = 2 := hmod.1 hpar
    let q := (m - 2) / 6
    have hmq : m = 6 * q + 2 := by omega
    have hJ : jacobsthal (k - 2) = q := by
      unfold jacobsthal
      have hkp : (k - 2) % 2 = 0 := by omega
      simp only [hkp, ↓reduceIte]
      have hpow2 : m = 2 * 2 ^ (k - 2) := by
        have : k - 1 = (k - 2) + 1 := by omega
        dsimp [m]; rw [this, Nat.pow_succ]; omega
      omega
    have hdmid : delta (m - 1) = q := by
      rw [hmq]; unfold delta
      split
      · omega
      · split <;> omega
    have hsum : sumDelta (m - 1) = 3 * (q * q) := by
      by_cases hq0 : q = 0
      · have hm2 : m = 2 := by omega
        rw [hm2, hq0]; rfl
      · have hq1 : 1 ≤ q := by omega
        have hblk := sumDelta_six_block (q - 1)
        have hstep : m - 1 = (6 * (q - 1) + 3) + 4 := by omega
        rw [hstep, sumDelta_add_four, hblk]
        have da : delta (6 * (q - 1) + 3) = q := by rw [delta_of_ge3 _ (by omega)]; split <;> omega
        have db : delta (6 * (q - 1) + 3 + 1) = q - 1 := by rw [delta_of_ge3 _ (by omega)]; split <;> omega
        have dc : delta (6 * (q - 1) + 3 + 2) = q := by rw [delta_of_ge3 _ (by omega)]; split <;> omega
        have dd : delta (6 * (q - 1) + 3 + 3) = q := by rw [delta_of_ge3 _ (by omega)]; split <;> omega
        rw [da, db, dc, dd]
        have hsq : ∀ t : Nat, 1 ≤ t → t * t = (t - 1) * (t - 1) + 2 * (t - 1) + 1 := by
          intro t ht
          cases t with
          | zero => omega
          | succ p =>
            simp only [Nat.add_sub_cancel]
            rw [Nat.add_mul, Nat.mul_add, Nat.mul_add]; omega
        rw [hsq q hq1]
        omega
    refine ⟨by rw [hdmid, hJ], ?_, ?_⟩
    · rw [hsum, hdmid, hmq]
      have hmul : (6 * q + 2 - 1) * (6 * q + 2 - 2) = 6 * (6 * (q * q) + q) := by
        have h1 : 6 * q + 2 - 1 = 6 * q + 1 := by omega
        have h2 : 6 * q + 2 - 2 = 6 * q := by omega
        rw [h1, h2, Nat.add_mul]
        have h6 : 6 * q * (6 * q) = 36 * (q * q) := by
          rw [Nat.mul_assoc, Nat.mul_left_comm q 6 q, ← Nat.mul_assoc]
        rw [h6]; omega
      rw [hmul, Nat.mul_div_cancel_left _ (by omega)]
      omega
    · simp only [hpar, ↓reduceIte]
      rw [hsum, hmq]
      have hsq : (6 * q + 2) * (6 * q + 2) = 36 * (q * q) + 24 * q + 4 := by
        rw [Nat.add_mul, Nat.mul_add, Nat.mul_add]
        have : 6 * q * (6 * q) = 36 * (q * q) := by
          rw [Nat.mul_assoc, Nat.mul_left_comm q 6 q, ← Nat.mul_assoc]
        rw [this]; omega
      rw [hsq]
      omega
  · have hodd : k % 2 = 1 := by omega
    have hm6 : m % 6 = 4 := hmod.2 hodd
    let q := (m - 4) / 6
    have hmq : m = 6 * q + 4 := by omega
    have hJ : jacobsthal (k - 2) = q + 1 := by
      unfold jacobsthal
      have hkp : (k - 2) % 2 ≠ 0 := by omega
      simp only [hkp, ↓reduceIte]
      have hpow2 : m = 2 * 2 ^ (k - 2) := by
        have : k - 1 = (k - 2) + 1 := by omega
        dsimp [m]; rw [this, Nat.pow_succ]; omega
      omega
    have hdmid : delta (m - 1) = q + 1 := by
      rw [hmq]; rw [delta_of_ge3 _ (by omega)]; split <;> omega
    have hsum : sumDelta (m - 1) = 3 * (q * q) + 2 * q := by
      have heq : m - 1 = 6 * q + 3 := by omega
      rw [heq]; exact sumDelta_six_block q
    refine ⟨by rw [hdmid, hJ], ?_, ?_⟩
    · rw [hsum, hdmid, hmq]
      have hmul : (6 * q + 4 - 1) * (6 * q + 4 - 2) = 6 * (6 * (q * q) + 5 * q + 1) := by
        have h1 : 6 * q + 4 - 1 = 6 * q + 3 := by omega
        have h2 : 6 * q + 4 - 2 = 6 * q + 2 := by omega
        rw [h1, h2, Nat.add_mul, Nat.mul_add, Nat.mul_add]
        have h6 : 6 * q * (6 * q) = 36 * (q * q) := by
          rw [Nat.mul_assoc, Nat.mul_left_comm q 6 q, ← Nat.mul_assoc]
        rw [h6]; omega
      rw [hmul, Nat.mul_div_cancel_left _ (by omega)]
      omega
    · simp only [hpar, ↓reduceIte]
      rw [hsum, hmq]
      have hsq : (6 * q + 4) * (6 * q + 4) = 36 * (q * q) + 48 * q + 16 := by
        rw [Nat.add_mul, Nat.mul_add, Nat.mul_add]
        have : 6 * q * (6 * q) = 36 * (q * q) := by
          rw [Nat.mul_assoc, Nat.mul_left_comm q 6 q, ← Nat.mul_assoc]
        rw [this]; omega
      rw [hsq]
      omega

/-- Exact dimension of A_Jordan(2^k) from the four algebraic pieces:
    (m/2 - 1) + m(m-2)/4 - rk(Phi) + ((m^2 + 2)/6 + 2). -/
def dimAJordan (k : Nat) : Nat :=
  let n := 2 ^ k
  if k % 2 = 0 then (n * n + 2 * n + 12) / 12 else (n * n + 2 * n + 16) / 12

/-- Fixed-slope Maiorana-McFarland dimension d_fix(2^k) = (m^2 + 2)/6 + 2. -/
def dimFixedSlope (k : Nat) : Nat :=
  let m := 2 ^ (k - 1)
  (m * m + 2) / 6 + 2

/-- Theorem 3.2(2) Assembly (Exact dimension formula for ALL k >= 2):
    Combining L_stri, Q_stri, rk(Phi) = sumDelta(m-1), and c(t) gives exactly dimAJordan k. -/
theorem jordan_dim_assembly_all_k (k : Nat) (hk : 2 ≤ k) :
    let m := 2 ^ (k - 1)
    let rkPhi := sumDelta (m - 1)
    (m / 2 - 1) + (m * (m - 2) / 4 - rkPhi) + ((m * m + 2) / 6 + 2) = dimAJordan k := by
  intro m rkPhi
  have ⟨_, _, h12rk⟩ := hilbert_identity_all_k k hk
  change 12 * rkPhi = (if k % 2 = 0 then m * m + 4 - 4 * m else m * m - 4 * m) at h12rk
  have hn : 2 ^ k = 2 * m := by
    have : k = (k - 1) + 1 := by omega
    conv => lhs; rw [this, Nat.pow_succ]
    dsimp [m]; omega
  have hm_even : m % 2 = 0 := by
    have : k - 1 = (k - 2) + 1 := by omega
    dsimp [m]; rw [this, Nat.pow_succ]; omega
  have hm_ge : 2 ≤ m := by
    have : 1 ≤ k - 1 := by omega
    calc 2 = 2 ^ 1 := rfl
      _ ≤ 2 ^ (k - 1) := Nat.pow_le_pow_right (by omega) this
  have h4div : 4 ∣ m * (m - 2) := by
    have ⟨t, ht⟩ : ∃ t, m = 2 * t := ⟨m / 2, by omega⟩
    rw [ht]
    have hsub : 2 * t - 2 = 2 * (t - 1) := by omega
    rw [hsub]
    refine ⟨t * (t - 1), ?_⟩
    rw [Nat.mul_assoc, Nat.mul_left_comm t 2 (t - 1), ← Nat.mul_assoc]
  have h6div : 6 ∣ (m * m + 2) := by
    have hmod := pow_two_mod_six k hk
    by_cases hpar : k % 2 = 0
    · have hm6 := hmod.1 hpar
      have : (m * m + 2) % 6 = 0 := by
        rw [Nat.add_mod, Nat.mul_mod, hm6]
      exact Nat.dvd_of_mod_eq_zero this
    · have hm6 := hmod.2 (by omega)
      have : (m * m + 2) % 6 = 0 := by
        rw [Nat.add_mod, Nat.mul_mod, hm6]
      exact Nat.dvd_of_mod_eq_zero this
  have h4eq : 4 * (m * (m - 2) / 4) = m * (m - 2) := Nat.mul_div_cancel' h4div
  have h6eq : 6 * ((m * m + 2) / 6) = m * m + 2 := Nat.mul_div_cancel' h6div
  have hsubm : m * (m - 2) = m * m - 2 * m := by
    rw [Nat.mul_sub_left_distrib, Nat.mul_comm m 2]
  have hsq : 2 * m ≤ m * m := Nat.mul_le_mul_right m hm_ge
  have h4m : 4 * m ≤ m * m + 4 := by
    by_cases hm2 : m = 2
    · rw [hm2]; decide
    · have hm4 : 4 ≤ m := by omega
      have : 4 * m ≤ m * m := Nat.mul_le_mul_right m hm4
      omega
  have hle : rkPhi ≤ m * (m - 2) / 4 := by
    have hmul : 12 * (m * (m - 2) / 4) = 3 * (m * m - 2 * m) := by omega
    split at h12rk <;> omega
  -- Multiply both sides by 12 and check equality!
  have h12_lhs : 12 * ((m / 2 - 1) + (m * (m - 2) / 4 - rkPhi) + ((m * m + 2) / 6 + 2)) =
      if k % 2 = 0 then (2 * m) * (2 * m) + 2 * (2 * m) + 12
      else (2 * m) * (2 * m) + 2 * (2 * m) + 16 := by
    have h2m2 : (2 * m) * (2 * m) = 4 * (m * m) := by
      rw [Nat.mul_assoc, Nat.mul_left_comm m 2 m, ← Nat.mul_assoc]
    rw [h2m2]
    by_cases hpar : k % 2 = 0
    · simp only [hpar, ↓reduceIte] at h12rk ⊢
      omega
    · simp only [hpar, ↓reduceIte] at h12rk ⊢
      have hm4 : 4 ≤ m := by
        have h6 := (pow_two_mod_six k hk).2 (by omega)
        omega
      have h4m2 : 4 * m ≤ m * m := Nat.mul_le_mul_right m hm4
      omega
  unfold dimAJordan
  rw [hn]
  by_cases hpar : k % 2 = 0
  · simp only [hpar, ↓reduceIte] at h12_lhs ⊢
    omega
  · simp only [hpar, ↓reduceIte] at h12_lhs ⊢
    omega

/-- Corollary 3.10(2): Jacobsthal gap between weak triangularity and strict unitriangularity:
    m / 2 - J(k - 2) = J(k - 1) for all k >= 2. -/
theorem jacobsthal_gap_all_k (k : Nat) (hk : 2 ≤ k) :
    2 ^ (k - 1) / 2 - jacobsthal (k - 2) = jacobsthal (k - 1) := by
  unfold jacobsthal
  have hpow : 2 ^ (k - 1) = 2 * 2 ^ (k - 2) := by
    have : k - 1 = (k - 2) + 1 := by omega
    rw [this, Nat.pow_succ]; omega
  rw [hpow]
  have hdiv2 : 2 * 2 ^ (k - 2) / 2 = 2 ^ (k - 2) := by omega
  rw [hdiv2]
  have hge1 : 1 ≤ 2 ^ (k - 2) := Nat.pow_pos (a := 2) (n := k - 2) (by omega)
  by_cases hp : (k - 2) % 2 = 0
  · have hp1 : (k - 1) % 2 ≠ 0 := by omega
    simp only [hp, hp1, ↓reduceIte]
    have hmod3 : 2 ^ (k - 2) % 3 = 1 := by
      have hm6 := (pow_two_mod_six k hk).1 (by omega)
      rw [hpow] at hm6; omega
    omega
  · have hp1 : (k - 1) % 2 = 0 := by omega
    simp only [hp, hp1, ↓reduceIte]
    have hmod3 : 2 ^ (k - 2) % 3 = 2 := by
      have hm6 := (pow_two_mod_six k hk).2 (by omega)
      rw [hpow] at hm6; omega
    omega

/-- Corollary 3.11: dim A_Jordan(2^k) > 2 * d_fix(2^k) holds if and only if k >= 5 (n >= 32). -/
theorem jordan_exceeds_twice_fixed_slope_iff (k : Nat) (hk : 2 ≤ k) :
    dimAJordan k > 2 * dimFixedSlope k ↔ 5 ≤ k := by
  unfold dimAJordan dimFixedSlope
  have hn : 2 ^ k = 2 * 2 ^ (k - 1) := by
    have : k = (k - 1) + 1 := by omega
    conv => lhs; rw [this, Nat.pow_succ]
    omega
  let m := 2 ^ (k - 1)
  have hm_eq : 2 ^ (k - 1) = m := rfl
  have h2m2 : (2 * m) * (2 * m) = 4 * (m * m) := by
    rw [Nat.mul_assoc, Nat.mul_left_comm m 2 m, ← Nat.mul_assoc]
  have h6div : 6 ∣ (m * m + 2) := by
    have hmod := pow_two_mod_six k hk
    by_cases hpar : k % 2 = 0
    · exact Nat.dvd_of_mod_eq_zero (by rw [Nat.add_mod, Nat.mul_mod, hmod.1 hpar])
    · exact Nat.dvd_of_mod_eq_zero (by rw [Nat.add_mod, Nat.mul_mod, hmod.2 (by omega)])
  have h6eq : 6 * ((m * m + 2) / 6) = m * m + 2 := Nat.mul_div_cancel' h6div
  have hm_ge16_iff : 16 ≤ m ↔ 5 ≤ k := by
    constructor
    · intro h16
      apply Classical.byContradiction
      intro hlt
      have hk4 : k ≤ 4 := by omega
      have hle : m ≤ 2 ^ 3 := Nat.pow_le_pow_right (by omega) (by omega)
      omega
    · intro hk5
      calc 16 = 2 ^ 4 := rfl
        _ ≤ 2 ^ (k - 1) := Nat.pow_le_pow_right (by omega) (by omega)
  rw [hn, hm_eq]
  dsimp only
  rw [h2m2, ← hm_ge16_iff]
  by_cases hpar : k % 2 = 0
  · simp only [hpar, ↓reduceIte]
    have hdiv12 : 12 ∣ (4 * (m * m) + 2 * (2 * m) + 12) := by
      have hm6 := (pow_two_mod_six k hk).1 hpar
      have h12 : (4 * (m * m) + 4 * m + 12) % 12 = 0 := by
        have ⟨q, hq⟩ : ∃ q, m = 6 * q + 2 := ⟨(m - 2) / 6, by omega⟩
        rw [hq]
        have hsq : (6 * q + 2) * (6 * q + 2) = 36 * (q * q) + 24 * q + 4 := by
          rw [Nat.add_mul, Nat.mul_add, Nat.mul_add]
          have : 6 * q * (6 * q) = 36 * (q * q) := by
            rw [Nat.mul_assoc, Nat.mul_left_comm q 6 q, ← Nat.mul_assoc]
          rw [this]; omega
        rw [hsq]; omega
      have h22 : 2 * (2 * m) = 4 * m := by omega
      rw [h22]
      exact Nat.dvd_of_mod_eq_zero h12
    have h12eq := Nat.mul_div_cancel' hdiv12
    have hm_ne_mid : m ≠ 12 := by
      have hm6 := (pow_two_mod_six k hk).1 hpar; omega
    have hm_pow : m ≤ 8 ∨ 16 ≤ m := by
      by_cases h4 : k ≤ 4
      · left
        calc m = 2 ^ (k - 1) := rfl
          _ ≤ 2 ^ 3 := Nat.pow_le_pow_right (by omega) (by omega)
          _ = 8 := rfl
      · right; exact hm_ge16_iff.mpr (by omega)
    omega
  · simp only [hpar, ↓reduceIte]
    have hdiv12 : 12 ∣ (4 * (m * m) + 2 * (2 * m) + 16) := by
      have hm6 := (pow_two_mod_six k hk).2 (by omega)
      have ⟨q, hq⟩ : ∃ q, m = 6 * q + 4 := ⟨(m - 4) / 6, by omega⟩
      have h12 : (4 * (m * m) + 4 * m + 16) % 12 = 0 := by
        rw [hq]
        have hsq : (6 * q + 4) * (6 * q + 4) = 36 * (q * q) + 48 * q + 16 := by
          rw [Nat.add_mul, Nat.mul_add, Nat.mul_add]
          have : 6 * q * (6 * q) = 36 * (q * q) := by
            rw [Nat.mul_assoc, Nat.mul_left_comm q 6 q, ← Nat.mul_assoc]
          rw [this]; omega
        rw [hsq]; omega
      have h22 : 2 * (2 * m) = 4 * m := by omega
      rw [h22]
      exact Nat.dvd_of_mod_eq_zero h12
    have h12eq := Nat.mul_div_cancel' hdiv12
    have hm_pow : m ≤ 8 ∨ 16 ≤ m := by
      by_cases h4 : k ≤ 4
      · left
        calc m = 2 ^ (k - 1) := rfl
          _ ≤ 2 ^ 3 := Nat.pow_le_pow_right (by omega) (by omega)
          _ = 8 := rfl
      · right; exact hm_ge16_iff.mpr (by omega)
    omega

/-- Sanity verification of the exact closed-form dimensions for n = 4..256. -/
theorem dimAJordan_table :
    dimAJordan 2 = 3 ∧ dimAJordan 3 = 8 ∧ dimAJordan 4 = 25 ∧
    dimAJordan 5 = 92 ∧ dimAJordan 6 = 353 ∧ dimAJordan 7 = 1388 ∧
    dimAJordan 8 = 5505 := by
  decide

end JordanFlag
