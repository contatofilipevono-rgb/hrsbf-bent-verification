/-
  JordanFlag/LeibnizBasis.lean
  Formalizes for every m = 2^r (r >= 1):
    - Lucas's theorem mod 2: polyPow n k = true <-> (k &&& n) = k
    - Submask count: #{i < 2^r : (i &&& c) = i} = 2^(popcount c)
    - Lucas short-orbit binomial sum parity: xor_{i < 2^r} (C(a,i) * C(b,i) mod 2) = 0 for a + b >= 2^r
    - Binomial expansion of N^a(v)_i and N^{2^r - 1}(e_0) = 1
    - Linear independence of {N^a(e_0) : a < m}
    - Lemma 3.4 (NECESSITY + SUFFICIENCY + UNIQUENESS):
      A rot-equivariant quadratic map lam = 1 xor L xor Q is strictly Jordan-flag unitriangular
      if and only if L(t) = t xor L_stri(t) (L_stri in uR) and c_{a,b} = 0 whenever a + b < m!
  Zero Mathlib dependency, zero sorry, kernel-verified in Lean 4.19.0.
-/

import JordanFlag.Basic
import JordanFlag.DimensionFormula

namespace JordanFlag

/-! ### Part 1: Binomial coefficients mod 2 and Lucas's Theorem -/

/-- Coefficient of x^k in (1 + x)^n over F_2 (equivalently Nat.choose n k % 2 == 1). -/
def polyPow : Nat → Nat → Bool
  | 0, k => decide (k = 0)
  | n + 1, k => if k = 0 then true else xor (polyPow n (k - 1)) (polyPow n k)

theorem polyPow_zero_right (n : Nat) : polyPow n 0 = true := by
  cases n <;> rfl

theorem polyPow_gt {n k : Nat} (h : n < k) : polyPow n k = false := by
  induction n generalizing k with
  | zero =>
    simp only [polyPow]
    have : k ≠ 0 := by omega
    simp [this]
  | succ n ih =>
    simp only [polyPow]
    have hk0 : k ≠ 0 := by omega
    simp only [hk0, ↓reduceIte]
    rw [ih (by omega), ih (by omega)]
    rfl

theorem polyPow_self (n : Nat) : polyPow n n = true := by
  induction n with
  | zero => rfl
  | succ n ih =>
    simp only [polyPow]
    have hne : n + 1 ≠ 0 := by omega
    simp only [hne, ↓reduceIte, Nat.add_sub_cancel, ih]
    rw [polyPow_gt (by omega)]
    rfl

/-- Step-2 Frobenius identity: polyPow (n + 2) k = polyPow n (k - 2) xor polyPow n k (k >= 2). -/
theorem polyPow_add_two (n k : Nat) :
    polyPow (n + 2) k =
      if k = 0 then true
      else if k = 1 then polyPow n 1
      else xor (polyPow n (k - 2)) (polyPow n k) := by
  cases k with
  | zero => rfl
  | succ k =>
    cases k with
    | zero =>
      simp only [polyPow, polyPow_zero_right]
      have h1 : (0 + 1 : Nat) ≠ 0 := by omega
      have hsub : (0 + 1 : Nat) - 1 = 0 := rfl
      simp only [h1, hsub, ↓reduceIte, polyPow_zero_right]
      cases polyPow n 1 <;> rfl
    | succ k =>
      simp only [polyPow, Nat.add_sub_cancel]
      have h1 : k + 1 + 1 ≠ 0 := by omega
      have h2 : k + 1 + 1 ≠ 1 := by omega
      have h3 : k + 1 ≠ 0 := by omega
      have h4 : k + 1 + 1 - 2 = k := by omega
      simp only [h1, h2, h3, h4, ↓reduceIte]
      cases polyPow n k <;> cases polyPow n (k + 1) <;> cases polyPow n (k + 1 + 1) <;> rfl

/-- Freshman's dream for binomial coefficients mod 2:
    (1 + x)^{2a} = (1 + x^2)^a over F_2. -/
theorem polyPow_two_mul (a : Nat) :
    (∀ j, polyPow (2 * a) (2 * j) = polyPow a j) ∧
    (∀ j, polyPow (2 * a) (2 * j + 1) = false) := by
  induction a with
  | zero =>
    constructor
    · intro j; cases j <;> rfl
    · intro j; simp [polyPow]
  | succ a ih =>
    have h2 : 2 * (a + 1) = 2 * a + 2 := by omega
    rw [h2]
    constructor
    · intro j
      rw [polyPow_add_two]
      cases j with
      | zero => simp [polyPow_zero_right]
      | succ j =>
        have hne0 : 2 * (j + 1) ≠ 0 := by omega
        have hne1 : 2 * (j + 1) ≠ 1 := by omega
        have hsub : 2 * (j + 1) - 2 = 2 * j := by omega
        simp only [hne0, hne1, ↓reduceIte, hsub, ih.1 j, ih.1 (j + 1)]
        simp only [polyPow]
        have hj0 : j + 1 ≠ 0 := by omega
        simp only [hj0, ↓reduceIte, Nat.add_sub_cancel]
    · intro j
      rw [polyPow_add_two]
      cases j with
      | zero =>
        simp only [Nat.mul_zero, Nat.zero_add]
        have h1 : (1 : Nat) ≠ 0 := by omega
        simp only [h1, ↓reduceIte]
        exact ih.2 0
      | succ j =>
        have hne0 : 2 * (j + 1) + 1 ≠ 0 := by omega
        have hne1 : 2 * (j + 1) + 1 ≠ 1 := by omega
        have hsub : 2 * (j + 1) + 1 - 2 = 2 * j + 1 := by omega
        simp only [hne0, hne1, ↓reduceIte, hsub, ih.2 j, ih.2 (j + 1)]
        rfl

theorem polyPow_two_mul_add_one (a j : Nat) :
    polyPow (2 * a + 1) (2 * j) = polyPow a j ∧
    polyPow (2 * a + 1) (2 * j + 1) = polyPow a j := by
  have ⟨he, ho⟩ := polyPow_two_mul a
  constructor
  · cases j with
    | zero => simp [polyPow_zero_right]
    | succ j =>
      simp only [polyPow]
      have hne0 : 2 * (j + 1) ≠ 0 := by omega
      have hsub : 2 * (j + 1) - 1 = 2 * j + 1 := by omega
      simp only [hne0, ↓reduceIte, hsub, ho j, he (j + 1), Bool.false_xor]
  · simp only [polyPow]
    have hne0 : 2 * j + 1 ≠ 0 := by omega
    have hsub : 2 * j + 1 - 1 = 2 * j := by omega
    simp only [hne0, ↓reduceIte, hsub, he j, ho j, Bool.xor_false]

/-- Helper: bitwise submask characterization via div 2 and mod 2. -/
theorem submask_iff_div_mod (k n : Nat) :
    (k &&& n) = k ↔ ((k / 2 &&& n / 2) = k / 2 ∧ (k % 2 = 1 → n % 2 = 1)) := by
  have hbit_div : ∀ x i : Nat, (x / 2).testBit i = x.testBit (1 + i) := by
    intro x i
    have h1 : x / 2 = x >>> 1 := by rw [Nat.shiftRight_eq_div_pow]
    rw [h1, Nat.testBit_shiftRight]
  constructor
  · intro h
    constructor
    · apply Nat.eq_of_testBit_eq
      intro i
      rw [Nat.testBit_and, hbit_div k i, hbit_div n i]
      have hi : (k &&& n).testBit (1 + i) = k.testBit (1 + i) := congrArg (fun x => x.testBit (1 + i)) h
      rw [Nat.testBit_and] at hi
      exact hi
    · intro hk1
      have h0 : (k &&& n).testBit 0 = k.testBit 0 := congrArg (fun x => x.testBit 0) h
      rw [Nat.testBit_and, Nat.testBit_zero, Nat.testBit_zero] at h0
      have hn2 : n % 2 < 2 := Nat.mod_lt n (by omega)
      by_cases hn1 : n % 2 = 1
      · exact hn1
      · have hn0 : n % 2 = 0 := by omega
        simp [hk1, hn0] at h0
  · intro ⟨hdiv, hmod⟩
    apply Nat.eq_of_testBit_eq
    intro i
    cases i with
    | zero =>
      rw [Nat.testBit_and, Nat.testBit_zero, Nat.testBit_zero]
      have hk2 : k % 2 < 2 := Nat.mod_lt k (by omega)
      by_cases hk1 : k % 2 = 1
      · have hn1 := hmod hk1
        simp [hk1, hn1]
      · have hk0 : k % 2 = 0 := by omega
        simp [hk0]
    | succ i =>
      rw [Nat.testBit_and]
      have h1 : i + 1 = 1 + i := by omega
      rw [h1, ← hbit_div k i, ← hbit_div n i]
      have hi : ((k / 2) &&& (n / 2)).testBit i = (k / 2).testBit i := congrArg (fun x => x.testBit i) hdiv
      rw [Nat.testBit_and] at hi
      exact hi

/-- Lucas's Theorem mod 2: C(n, k) is odd if and only if (k &&& n) = k. -/
theorem lucas_mod2 : ∀ n k : Nat, polyPow n k = decide ((k &&& n) = k) := by
  intro n
  induction n using Nat.strongRecOn with
  | ind n ih =>
    intro k
    cases n with
    | zero =>
      cases k with
      | zero => rfl
      | succ k =>
        have hne : ((k + 1) &&& 0) ≠ k + 1 := by simp
        simp [polyPow, hne]
    | succ m =>
      have hlt : (m + 1) / 2 < m + 1 := by omega
      have hrec := ih ((m + 1) / 2) hlt (k / 2)
      have hsub := submask_iff_div_mod k (m + 1)
      by_cases hn : (m + 1) % 2 = 0
      · have hne : m + 1 = 2 * ((m + 1) / 2) := by omega
        by_cases hk : k % 2 = 0
        · have hke : k = 2 * (k / 2) := by omega
          conv => lhs; rw [hne, hke]
          rw [(polyPow_two_mul ((m + 1) / 2)).1 (k / 2), hrec]
          have hiff : (k &&& (m + 1)) = k ↔ (k / 2 &&& (m + 1) / 2) = k / 2 := by
            rw [hsub]; constructor
            · exact fun h => h.1
            · intro h; exact ⟨h, fun h1 => by omega⟩
          cases h1 : decide ((k / 2 &&& (m + 1) / 2) = k / 2)
          · have hf : ¬ ((k / 2 &&& (m + 1) / 2) = k / 2) := of_decide_eq_false h1
            have hf' : ¬ ((k &&& (m + 1)) = k) := fun h => hf (hiff.mp h)
            simp [hf']
          · have ht : (k / 2 &&& (m + 1) / 2) = k / 2 := of_decide_eq_true h1
            have ht' : (k &&& (m + 1)) = k := hiff.mpr ht
            simp [ht']
        · have hko : k = 2 * (k / 2) + 1 := by omega
          conv => lhs; rw [hne, hko]
          rw [(polyPow_two_mul ((m + 1) / 2)).2 (k / 2)]
          have hf' : ¬ ((k &&& (m + 1)) = k) := by
            intro h; have := (hsub.mp h).2 (by omega); omega
          simp [hf']
      · have hno : m + 1 = 2 * ((m + 1) / 2) + 1 := by omega
        have hn1 : (m + 1) % 2 = 1 := by omega
        have hiff : (k &&& (m + 1)) = k ↔ (k / 2 &&& (m + 1) / 2) = k / 2 := by
          rw [hsub]; constructor
          · exact fun h => h.1
          · intro h; exact ⟨h, fun _ => hn1⟩
        have hstep : polyPow (m + 1) k = polyPow ((m + 1) / 2) (k / 2) := by
          by_cases hk : k % 2 = 0
          · have hke : k = 2 * (k / 2) := by omega
            conv => lhs; rw [hno, hke]
            exact (polyPow_two_mul_add_one ((m + 1) / 2) (k / 2)).1
          · have hko : k = 2 * (k / 2) + 1 := by omega
            conv => lhs; rw [hno, hko]
            exact (polyPow_two_mul_add_one ((m + 1) / 2) (k / 2)).2
        rw [hstep, hrec]
        cases h1 : decide ((k / 2 &&& (m + 1) / 2) = k / 2)
        · have hf : ¬ ((k / 2 &&& (m + 1) / 2) = k / 2) := of_decide_eq_false h1
          have hf' : ¬ ((k &&& (m + 1)) = k) := fun h => hf (hiff.mp h)
          simp [hf']
        · have ht : (k / 2 &&& (m + 1) / 2) = k / 2 := of_decide_eq_true h1
          have ht' : (k &&& (m + 1)) = k := hiff.mpr ht
          simp [ht']

/-- All entries of row (2^r - 1) of Pascal's triangle are odd! -/
theorem polyPow_pow_two_sub_one (r k : Nat) (hk : k < 2 ^ r) :
    polyPow (2 ^ r - 1) k = true := by
  rw [lucas_mod2]
  have hsub : (k &&& (2 ^ r - 1)) = k := by
    apply Nat.eq_of_testBit_eq
    intro i
    rw [Nat.testBit_and]
    by_cases hi : i < r
    · have h1 : (2 ^ r - 1).testBit i = true := by
        rw [Nat.testBit_two_pow_sub_one]; simp [hi]
      rw [h1, Bool.and_true]
    · have hk0 : k.testBit i = false := by
        apply Nat.testBit_lt_two_pow
        have hle : 2 ^ r ≤ 2 ^ i := Nat.pow_le_pow_right (by omega) (by omega)
        omega
      rw [hk0, Bool.false_and]
  simp [hsub]

/-! ### Part 2: Submask Count and Lucas Short-Orbit Binomial Sum -/

/-- XOR of a Bool-valued function over 0, ..., n - 1. -/
def xorRange : Nat → (Nat → Bool) → Bool
  | 0, _ => false
  | n + 1, f => xor (xorRange n f) (f n)

theorem xorRange_congr (n : Nat) (f g : Nat → Bool) (h : ∀ i, i < n → f i = g i) :
    xorRange n f = xorRange n g := by
  induction n with
  | zero => rfl
  | succ n ih =>
    simp only [xorRange]
    rw [ih (fun i hi => h i (by omega)), h n (by omega)]

theorem xorRange_xor (n : Nat) (f g : Nat → Bool) :
    xorRange n (fun i => xor (f i) (g i)) = xor (xorRange n f) (xorRange n g) := by
  induction n with
  | zero => rfl
  | succ n ih =>
    simp only [xorRange, ih]
    cases xorRange n f <;> cases xorRange n g <;> cases f n <;> cases g n <;> rfl

theorem xorRange_false (n : Nat) : xorRange n (fun _ => false) = false := by
  induction n with
  | zero => rfl
  | succ n ih => simp [xorRange, ih]

theorem xorRange_single (n j : Nat) (hj : j < n) (b : Bool) :
    xorRange n (fun i => if i = j then b else false) = b := by
  induction n with
  | zero => omega
  | succ n ih =>
    simp only [xorRange]
    by_cases hjn : j = n
    · subst hjn
      have hz : xorRange j (fun i => if i = j then b else false) = false := by
        rw [xorRange_congr j _ (fun _ => false) (fun i hi => if_neg (by omega))]
        exact xorRange_false j
      rw [hz, if_pos rfl, Bool.false_xor]
    · have hlt : j < n := by omega
      have hne : n ≠ j := fun h => hjn h.symm
      rw [if_neg hne, ih hlt, Bool.xor_false]

/-- Count of i < n with f i = true. -/
def countRange : Nat → (Nat → Bool) → Nat
  | 0, _ => 0
  | n + 1, f => countRange n f + (if f n then 1 else 0)

theorem xorRange_eq_countRange_mod2 (n : Nat) (f : Nat → Bool) :
    xorRange n f = decide (countRange n f % 2 = 1) := by
  induction n with
  | zero => rfl
  | succ n ih =>
    simp only [xorRange, countRange, ih]
    by_cases hfn : f n = true
    · simp only [hfn, ↓reduceIte]
      by_cases hmod : countRange n f % 2 = 1
      · have : (countRange n f + 1) % 2 ≠ 1 := by omega
        simp [hmod, this]
      · have : (countRange n f + 1) % 2 = 1 := by omega
        simp [hmod, this]
    · have hfn' : f n = false := by cases h : f n <;> simp_all
      simp only [hfn', ↓reduceIte, Bool.false_eq_true]
      by_cases hmod : countRange n f % 2 = 1
      · have : (countRange n f + 0) % 2 = 1 := by omega
        simp [hmod, this]
      · have : (countRange n f + 0) % 2 ≠ 1 := by omega
        simp [hmod, this]

theorem popcount_succ (m : Nat) : popcount (m + 1) = (m + 1) % 2 + popcount ((m + 1) / 2) := by
  rw [popcount]

theorem countRange_double (n : Nat) (f : Nat → Bool) :
    countRange (2 * n) f = countRange n (fun j => f (2 * j)) + countRange n (fun j => f (2 * j + 1)) := by
  induction n with
  | zero => rfl
  | succ n ih =>
    have h1 : 2 * (n + 1) = (2 * n + 1) + 1 := by omega
    rw [h1, countRange, countRange, ih]
    simp only [countRange]
    omega

/-- Exact count of submasks of c below 2^r is 2^(popcount c) whenever c < 2^r. -/
theorem countRange_submasks :
    ∀ r c : Nat, c < 2 ^ r →
      countRange (2 ^ r) (fun i => decide ((i &&& c) = i)) = 2 ^ popcount c := by
  intro r
  induction r with
  | zero =>
    intro c hc
    have hc0 : c = 0 := by simp at hc; omega
    subst hc0; simp [countRange, popcount]
  | succ r ih =>
    intro c hc
    have hpow : 2 ^ (r + 1) = 2 * 2 ^ r := by rw [Nat.pow_succ]; omega
    rw [hpow, countRange_double]
    have hc_div : c / 2 < 2 ^ r := by omega
    have h_even : countRange (2 ^ r) (fun j => decide ((2 * j &&& c) = 2 * j)) = 2 ^ popcount (c / 2) := by
      have hcongr : ∀ n : Nat,
          countRange n (fun j => decide ((2 * j &&& c) = 2 * j)) =
          countRange n (fun j => decide ((j &&& c / 2) = j)) := by
        intro n; induction n with
        | zero => rfl
        | succ n ihn =>
          simp only [countRange, ihn]
          congr 1
          have hiff : (2 * n &&& c) = 2 * n ↔ (n &&& c / 2) = n := by
            rw [submask_iff_div_mod (2 * n) c]
            have h1 : 2 * n / 2 = n := by omega
            have h2 : 2 * n % 2 = 0 := by omega
            rw [h1, h2]
            exact ⟨fun h => h.1, fun h => ⟨h, fun hc' => by omega⟩⟩
          by_cases h : (n &&& c / 2) = n
          · simp [h, hiff.mpr h]
          · have h' : ¬ ((2 * n &&& c) = 2 * n) := fun h1 => h (hiff.mp h1)
            simp [h, h']
      rw [hcongr, ih (c / 2) hc_div]
    by_cases hmod : c % 2 = 0
    · have h_odd : countRange (2 ^ r) (fun j => decide ((2 * j + 1 &&& c) = 2 * j + 1)) = 0 := by
        have hzero : ∀ n : Nat, countRange n (fun j => decide ((2 * j + 1 &&& c) = 2 * j + 1)) = 0 := by
          intro n; induction n with
          | zero => rfl
          | succ n ihn =>
            simp only [countRange, ihn]
            have hf : ¬ ((2 * n + 1 &&& c) = 2 * n + 1) := by
              intro h; have := (submask_iff_div_mod (2 * n + 1) c).mp h
              have := this.2 (by omega); omega
            simp [hf]
        exact hzero (2 ^ r)
      have hpop : popcount c = popcount (c / 2) := by
        cases c with
        | zero => rfl
        | succ c' => rw [popcount_succ]; omega
      rw [h_even, h_odd, hpop]; omega
    · have hc1 : c % 2 = 1 := by omega
      have h_odd : countRange (2 ^ r) (fun j => decide ((2 * j + 1 &&& c) = 2 * j + 1)) = 2 ^ popcount (c / 2) := by
        have hcongr : ∀ n : Nat,
            countRange n (fun j => decide ((2 * j + 1 &&& c) = 2 * j + 1)) =
            countRange n (fun j => decide ((j &&& c / 2) = j)) := by
          intro n; induction n with
          | zero => rfl
          | succ n ihn =>
            simp only [countRange, ihn]
            congr 1
            have hiff : (2 * n + 1 &&& c) = 2 * n + 1 ↔ (n &&& c / 2) = n := by
              rw [submask_iff_div_mod (2 * n + 1) c]
              have h1 : (2 * n + 1) / 2 = n := by omega
              rw [h1]
              exact ⟨fun h => h.1, fun h => ⟨h, fun _ => hc1⟩⟩
            by_cases h : (n &&& c / 2) = n
            · simp [h, hiff.mpr h]
            · have h' : ¬ ((2 * n + 1 &&& c) = 2 * n + 1) := fun h1 => h (hiff.mp h1)
              simp [h, h']
        rw [hcongr, ih (c / 2) hc_div]
      have hpop : popcount c = popcount (c / 2) + 1 := by
        cases c with
        | zero => omega
        | succ c' => rw [popcount_succ]; omega
      rw [h_even, h_odd, hpop, Nat.pow_succ]; omega

/-- Lemma 3.5(1) Binomial Bridge: For a, b < 2^r with a + b >= 2^r,
    the mod-2 binomial sum xor_{i < 2^r} C(a,i)*C(b,i) vanishes identically! -/
theorem lucas_binomial_sum_zero (r a b : Nat)
    (ha : a < 2 ^ r) (hb : b < 2 ^ r) (hsum : 2 ^ r ≤ a + b) :
    xorRange (2 ^ r) (fun i => polyPow a i && polyPow b i) = false := by
  have hcongr : xorRange (2 ^ r) (fun i => polyPow a i && polyPow b i) =
      xorRange (2 ^ r) (fun i => decide ((i &&& (a &&& b)) = i)) := by
    apply xorRange_congr
    intro i _
    rw [lucas_mod2 a i, lucas_mod2 b i]
    have hiff : ((i &&& a) = i ∧ (i &&& b) = i) ↔ (i &&& (a &&& b)) = i := by
      constructor
      · intro ⟨h1, h2⟩
        apply Nat.eq_of_testBit_eq; intro k
        have hk1 : (i &&& a).testBit k = i.testBit k := congrArg (fun x => x.testBit k) h1
        have hk2 : (i &&& b).testBit k = i.testBit k := congrArg (fun x => x.testBit k) h2
        rw [Nat.testBit_and] at hk1 hk2 ⊢
        rw [Nat.testBit_and]
        cases hi : i.testBit k <;> cases ha' : a.testBit k <;> cases hb' : b.testBit k <;> simp_all
      · intro h
        constructor
        · apply Nat.eq_of_testBit_eq; intro k
          have hk : (i &&& (a &&& b)).testBit k = i.testBit k := congrArg (fun x => x.testBit k) h
          rw [Nat.testBit_and, Nat.testBit_and] at hk
          rw [Nat.testBit_and]
          cases hi : i.testBit k <;> cases ha' : a.testBit k <;> cases hb' : b.testBit k <;> simp_all
        · apply Nat.eq_of_testBit_eq; intro k
          have hk : (i &&& (a &&& b)).testBit k = i.testBit k := congrArg (fun x => x.testBit k) h
          rw [Nat.testBit_and, Nat.testBit_and] at hk
          rw [Nat.testBit_and]
          cases hi : i.testBit k <;> cases ha' : a.testBit k <;> cases hb' : b.testBit k <;> simp_all
    by_cases h : (i &&& (a &&& b)) = i
    · have ⟨h1, h2⟩ := hiff.mpr h; simp [h, h1, h2]
    · by_cases h1 : (i &&& a) = i
      · have h2 : ¬ ((i &&& b) = i) := fun hb' => h (hiff.mp ⟨h1, hb'⟩)
        simp [h, h1, h2]
      · simp [h, h1]
  rw [hcongr, xorRange_eq_countRange_mod2]
  have hab_lt : (a &&& b) < 2 ^ r := Nat.and_lt_two_pow a hb
  rw [countRange_submasks r (a &&& b) hab_lt]
  have heven := lucas_short_orbit_even r a b ha hb hsum
  have hne : (2 ^ popcount (a &&& b)) % 2 ≠ 1 := by omega
  simp [hne]

/-! ### Part 3: Binomial Expansion of N^a(v) and Linear Independence of {N^a(e_0)} -/

/-- Explicit binomial expansion of N^a(v)_i = xor_{j=0}^a C(a, j) * v_{(i + j) mod m}. -/
theorem Npow_apply_binomial {m : Nat} (a : Nat) (v : Vec m) (i : Fin m) :
    Npow a v i = xorRange (a + 1) (fun j =>
      polyPow a j && v ⟨(i.val + j) % m, Nat.mod_lt _ (Nat.lt_of_le_of_lt (Nat.zero_le i.val) i.isLt)⟩) := by
  induction a generalizing i with
  | zero =>
    simp only [Npow, xorRange, polyPow, Nat.add_zero, Nat.mod_eq_of_lt i.isLt, Bool.false_xor, Bool.true_and]
    rfl
  | succ a ih =>
    simp only [Npow, N, rot, vxor]
    rw [ih, ih]
    have hm : 0 < m := Nat.lt_of_le_of_lt (Nat.zero_le i.val) i.isLt
    -- First sum: j = 0..a of polyPow a j && v_{(i + 1 + j) % m}
    -- Second sum: j = 0..a of polyPow a j && v_{(i + j) % m}
    -- Combine into k = 0..a+1!
    have hshift : xorRange (a + 1) (fun j => polyPow a j && v ⟨((i.val + 1) % m + j) % m, Nat.mod_lt _ hm⟩) =
        xorRange (a + 2) (fun k => if k = 0 then false else polyPow a (k - 1) && v ⟨(i.val + k) % m, Nat.mod_lt _ hm⟩) := by
      have hgen : ∀ t : Nat,
          xorRange t (fun j => polyPow a j && v ⟨((i.val + 1) % m + j) % m, Nat.mod_lt _ hm⟩) =
          xorRange (t + 1) (fun k => if k = 0 then false else polyPow a (k - 1) && v ⟨(i.val + k) % m, Nat.mod_lt _ hm⟩) := by
        intro t; induction t with
        | zero => rfl
        | succ t iht =>
          simp only [xorRange, iht]
          have hne : t + 1 ≠ 0 := by omega
          simp only [hne, ↓reduceIte, Nat.add_sub_cancel]
          congr 2; congr 1
          apply Fin.ext; dsimp only
          rw [Nat.add_mod ((i.val + 1) % m) t m, Nat.mod_mod, ← Nat.add_mod, Nat.add_assoc, Nat.add_comm 1 t]
      exact hgen (a + 1)
    have hext : xorRange (a + 1) (fun j => polyPow a j && v ⟨(i.val + j) % m, Nat.mod_lt _ hm⟩) =
        xorRange (a + 2) (fun k => polyPow a k && v ⟨(i.val + k) % m, Nat.mod_lt _ hm⟩) := by
      simp only [xorRange]
      rw [polyPow_gt (by omega : a < a + 1), Bool.false_and, Bool.xor_false]
    rw [hshift, hext, ← xorRange_xor]
    apply xorRange_congr
    intro k _
    by_cases hk : k = 0
    · subst hk; simp [polyPow_zero_right]
    · simp only [hk, ↓reduceIte, polyPow]
      cases polyPow a (k - 1) <;> cases polyPow a k <;> cases v ⟨(i.val + k) % m, Nat.mod_lt _ hm⟩ <;> rfl

/-- Standard basis vector e_0 in Vec m: 1 at coordinate 0, 0 elsewhere. -/
def e0 {m : Nat} : Vec m := fun i => decide (i.val = 0)

theorem Npow_e0_apply {m : Nat} (a : Nat) (ha : a < m) (i : Fin m) :
    Npow a (e0 : Vec m) i = polyPow a ((m - i.val) % m) := by
  rw [Npow_apply_binomial]
  have hm : 0 < m := Nat.lt_of_le_of_lt (Nat.zero_le i.val) i.isLt
  let j0 := (m - i.val) % m
  have hj0_lt : j0 < m := Nat.mod_lt _ hm
  have hmod_iff : ∀ j : Nat, j < m → ((i.val + j) % m = 0 ↔ j = j0) := by
    intro j hj
    dsimp [j0]
    by_cases hi0 : i.val = 0
    · rw [hi0]; simp [Nat.mod_eq_of_lt hj]
    · have hsub : (m - i.val) % m = m - i.val := Nat.mod_eq_of_lt (by omega)
      rw [hsub]
      constructor
      · intro h
        have hlt2 : i.val + j < 2 * m := by omega
        by_cases hsum : i.val + j < m
        · rw [Nat.mod_eq_of_lt hsum] at h; omega
        · have hsubm : (i.val + j) % m = i.val + j - m := by
            rw [Nat.mod_eq_sub_mod (by omega), Nat.mod_eq_of_lt (by omega)]
          omega
      · intro h; rw [h]; have : i.val + (m - i.val) = m := by omega
        rw [this, Nat.mod_self]
  by_cases hj0_le : j0 ≤ a
  · have hcongr : xorRange (a + 1) (fun j => polyPow a j && e0 ⟨(i.val + j) % m, Nat.mod_lt _ hm⟩) =
        xorRange (a + 1) (fun j => if j = j0 then polyPow a j0 else false) := by
      apply xorRange_congr
      intro j hj
      have hjm : j < m := by omega
      simp only [e0]
      by_cases heq : j = j0
      · subst heq
        have h0 := (hmod_iff j0 hjm).mpr rfl
        simp [h0]
      · have h0 : (i.val + j) % m ≠ 0 := fun h => heq ((hmod_iff j hjm).mp h)
        simp [h0, heq]
    rw [hcongr, xorRange_single (a + 1) j0 (by omega)]
  · have hcongr : xorRange (a + 1) (fun j => polyPow a j && e0 ⟨(i.val + j) % m, Nat.mod_lt _ hm⟩) =
        xorRange (a + 1) (fun _ => false) := by
      apply xorRange_congr
      intro j hj
      have hjm : j < m := by omega
      have hne : j ≠ j0 := by omega
      have h0 : (i.val + j) % m ≠ 0 := fun h => hne ((hmod_iff j hjm).mp h)
      simp [e0, h0]
    rw [hcongr, xorRange_false, polyPow_gt (by omega)]

/-- For m = 2^r, N^{m - 1}(e_0) = 1 identically! -/
theorem Npow_top_e0_eq_vone (r : Nat) :
    Npow (2 ^ r - 1) (e0 : Vec (2 ^ r)) = vone := by
  have hm : 0 < 2 ^ r := Nat.pow_pos (by omega)
  funext i
  rw [Npow_e0_apply (2 ^ r - 1) (by omega) i]
  exact polyPow_pow_two_sub_one r ((2 ^ r - i.val) % 2 ^ r) (Nat.mod_lt _ hm)

/-- Linear independence of {N^a(e_0) : 0 <= a < m} over F_2! -/
theorem Npow_e0_linear_independent {m : Nat} (c : Nat → Bool)
    (hzero : ∀ i : Fin m, xorRange m (fun a => c a && Npow a (e0 : Vec m) i) = false) :
    ∀ a : Nat, a < m → c a = false := by
  -- Strong downward induction on (m - 1 - a)!
  have hdown : ∀ d : Nat, ∀ a : Nat, a < m → m - 1 - a = d → c a = false := by
    intro d
    induction d using Nat.strongRecOn with
    | ind d ih =>
      intro a ham hd
      have hm : 0 < m := by omega
      let i : Fin m := ⟨(m - a) % m, Nat.mod_lt _ hm⟩
      have hi_inv : (m - i.val) % m = a := by
        dsimp [i]
        by_cases ha0 : a = 0
        · subst ha0; simp
        · have h1 : (m - a) % m = m - a := Nat.mod_eq_of_lt (by omega)
          rw [h1]
          have h2 : m - (m - a) = a := by omega
          rw [h2, Nat.mod_eq_of_lt ham]
      have hev := hzero i
      have hcongr : xorRange m (fun k => c k && Npow k (e0 : Vec m) i) =
          xorRange m (fun k => if k = a then c a else false) := by
        apply xorRange_congr
        intro k hk
        rw [Npow_e0_apply k hk i, hi_inv]
        by_cases hka : k = a
        · subst hka; simp [polyPow_self]
        · by_cases hlt : k < a
          · rw [polyPow_gt hlt]; simp [hka]
          · have hgt : a < k := by omega
            have hck : c k = false := ih (m - 1 - k) (by omega) k hk rfl
            simp [hck, hka]
      rw [hcongr, xorRange_single m a ham] at hev
      exact hev
  intro a ham
  exact hdown (m - 1 - a) a ham rfl

/-! ### Part 4: Lemma 3.4 Necessity + Sufficiency (Polarization Proof!) -/

/-- Sum of vectors over a = 0..n-1. -/
def vxorRange {m : Nat} : Nat → (Nat → Vec m) → Vec m
  | 0, _ => vzero
  | n + 1, f => vxorRange n f ⊕ᵥ f n

theorem vxorRange_apply {m : Nat} (n : Nat) (f : Nat → Vec m) (i : Fin m) :
    vxorRange n f i = xorRange n (fun k => f k i) := by
  induction n with
  | zero => rfl
  | succ n ih => simp [vxorRange, vxor, xorRange, ih]

theorem Npow_vxorRange {m : Nat} (r n : Nat) (f : Nat → Vec m) :
    Npow r (vxorRange n f) = vxorRange n (fun k => Npow r (f k)) := by
  induction n with
  | zero => exact Npow_vzero r
  | succ n ih => simp [vxorRange, Npow_vxor, ih]

theorem InV_vxorRange {m : Nat} (r n : Nat) (f : Nat → Vec m)
    (hf : ∀ k, k < n → InV r (f k)) : InV r (vxorRange n f) := by
  induction n with
  | zero => exact InV_vzero r
  | succ n ih =>
    simp only [vxorRange]
    exact InV_vxor (ih (fun k hk => hf k (by omega))) (hf n (by omega))

/-- Polarization (second derivative / bilinear part) of a map F : Vec m -> Vec m:
    polar F h t = D_h F(t) xor D_h F(0). -/
def polar {m : Nat} (F : Vec m → Vec m) (h t : Vec m) : Vec m :=
  deriv F h t ⊕ᵥ deriv F h vzero

theorem polar_E_ab {m : Nat} (a b : Nat) (h t : Vec m) :
    polar (E_ab a b) h t = (Npow a h ⊙ Npow b t) ⊕ᵥ (Npow a t ⊙ Npow b h) := by
  unfold polar deriv E_ab
  rw [Npow_vzero, Npow_vzero, vxor_zero_left, vmul_zero_left]
  rw [Npow_vxor, Npow_vxor, vmul_xor_left, vmul_xor_right, vmul_xor_right]
  funext i; simp only [vxor, vzero]
  cases (Npow a t ⊙ Npow b t) i <;> cases (Npow a t ⊙ Npow b h) i <;>
  cases (Npow a h ⊙ Npow b t) i <;> cases (Npow a h ⊙ Npow b h) i <;> rfl

/-- General Leibniz-Jordan map:
    lamLJ lin quad t = 1 xor (sum_{a<m} lin a * N^a t) xor (sum_{a<b<m} quad a b * E_{a,b}(t)). -/
def lamLJ {m : Nat} (lin : Nat → Bool) (quad : Nat → Nat → Bool) (t : Vec m) : Vec m :=
  vone ⊕ᵥ
  vxorRange m (fun a => if lin a then Npow a t else vzero) ⊕ᵥ
  vxorRange m (fun a => vxorRange m (fun b => if a < b && quad a b then E_ab a b t else vzero))

theorem deriv_lamLJ {m : Nat} (lin : Nat → Bool) (quad : Nat → Nat → Bool) (h t : Vec m) :
    deriv (lamLJ lin quad) h t =
      vxorRange m (fun a => if lin a then Npow a h else vzero) ⊕ᵥ
      vxorRange m (fun a => vxorRange m (fun b => if a < b && quad a b then deriv (E_ab a b) h t else vzero)) := by
  funext i
  simp only [deriv, lamLJ, vxor, vxorRange_apply]
  have hlin : ∀ n : Nat,
      xor (xorRange n (fun a => (if lin a then Npow a (t ⊕ᵥ h) else vzero) i))
          (xorRange n (fun a => (if lin a then Npow a t else vzero) i)) =
      xorRange n (fun a => (if lin a then Npow a h else vzero) i) := by
    intro n; rw [← xorRange_xor]; apply xorRange_congr; intro a _
    by_cases ha : lin a
    · simp only [ha, ↓reduceIte, Npow_vxor, vxor]
      cases Npow a t i <;> cases Npow a h i <;> rfl
    · simp [ha, vzero]
  have hquad : ∀ n1 n2 : Nat,
      xor (xorRange n1 (fun a => xorRange n2 (fun b => (if a < b && quad a b then E_ab a b (t ⊕ᵥ h) else vzero) i)))
          (xorRange n1 (fun a => xorRange n2 (fun b => (if a < b && quad a b then E_ab a b t else vzero) i))) =
      xorRange n1 (fun a => xorRange n2 (fun b => (if a < b && quad a b then deriv (E_ab a b) h t else vzero) i)) := by
    intro n1 n2; rw [← xorRange_xor]; apply xorRange_congr; intro a _
    rw [← xorRange_xor]; apply xorRange_congr; intro b _
    by_cases hab : a < b && quad a b
    · simp [hab, deriv, vxor]
    · simp [hab, vzero]
  have hre : ∀ a b c d e : Bool,
      xor (xor (xor a b) c) (xor (xor a d) e) = xor (xor b d) (xor c e) := by
    intro a b c d e; cases a <;> cases b <;> cases c <;> cases d <;> cases e <;> rfl
  rw [hre, hlin m, hquad m m]
  rfl

/-- Polarization of lamLJ completely cancels the constant 1 and the linear part L! -/
theorem polar_lamLJ {m : Nat} (lin : Nat → Bool) (quad : Nat → Nat → Bool) (h t : Vec m) :
    polar (lamLJ lin quad) h t =
      vxorRange m (fun a => vxorRange m (fun b =>
        if a < b && quad a b then polar (E_ab a b) h t else vzero)) := by
  unfold polar
  rw [deriv_lamLJ, deriv_lamLJ]
  funext i
  simp only [vxor, vxorRange_apply]
  have hcancel : ∀ x y z : Bool, xor (xor x y) (xor x z) = xor y z := by
    intro x y z; cases x <;> cases y <;> cases z <;> rfl
  rw [hcancel, ← xorRange_xor]
  apply xorRange_congr; intro a _
  rw [← xorRange_xor]
  apply xorRange_congr; intro b _
  by_cases hab : a < b && quad a b
  · simp [hab, polar, vxor]
  · simp [hab, vzero]

/-- Lemma 3.4 (COMPLETE NECESSITY + SUFFICIENCY FOR ALL m = 2^r, r >= 1):
    lamLJ lin quad is strictly Jordan-flag unitriangular IF AND ONLY IF:
      (1) lin 0 = true (i.e. L(t) = t xor L_stri(t) with L_stri in uR), AND
      (2) quad a b = false whenever a < b < m and a + b < m! -/
theorem leibniz_jordan_unitriangular_iff (r : Nat)
    (lin : Nat → Bool) (quad : Nat → Nat → Bool) :
    let m := 2 ^ r
    IsJordanUnitriangular (lamLJ (m := m) lin quad) ↔
    (lin 0 = true ∧ ∀ a b : Nat, a < b → b < m → a + b < m → quad a b = false) := by
  intro m
  have hm_pos : 0 < m := Nat.pow_pos (by omega)
  have hNm : ∀ v : Vec m, InV m v := Npow_power_of_two_eq_zero r
  constructor
  · -- NECESSITY via polarization P_h(eta) (audited Step 3 proof!)
    intro hunit
    -- First: for every s (1 <= s) and h in V_s, polar (lamLJ lin quad) h t lies in V_{s-1}!
    have hpol : ∀ s : Nat, 1 ≤ s → ∀ h t : Vec m, InV s h →
        InV (s - 1) (polar (lamLJ (m := m) lin quad) h t) := by
      intro s hs h t hh
      have h1 := hunit s hs t h hh
      have h2 := hunit s hs vzero h hh
      have hsum := InV_vxor h1 h2
      have heq : (lamLJ (m := m) lin quad (t ⊕ᵥ h) ⊕ᵥ lamLJ (m := m) lin quad t ⊕ᵥ h) ⊕ᵥ
          (lamLJ (m := m) lin quad (vzero ⊕ᵥ h) ⊕ᵥ lamLJ (m := m) lin quad vzero ⊕ᵥ h) =
          polar (lamLJ (m := m) lin quad) h t := by
        unfold polar deriv
        funext i; simp only [vxor]
        cases lamLJ (m := m) lin quad (t ⊕ᵥ h) i <;>
        cases lamLJ (m := m) lin quad t i <;>
        cases lamLJ (m := m) lin quad (vzero ⊕ᵥ h) i <;>
        cases lamLJ (m := m) lin quad vzero i <;>
        cases h i <;> rfl
      rw [heq] at hsum
      exact hsum
    -- Strong induction on a to show quad a b = false for all a < b < m with a + b < m!
    have hquad_zero : ∀ a : Nat, ∀ b : Nat, a < b → b < m → a + b < m → quad a b = false := by
      intro a
      induction a using Nat.strongRecOn with
      | ind a ih =>
        -- Pick h = N^{m - a - 1}(e_0) in V_{a + 1}!
        by_cases ha_ge : m ≤ a
        · intro b _ hb _; omega
        · let h : Vec m := Npow (m - a - 1) (e0 : Vec m)
          have hhV : InV (a + 1) h := by
            unfold InV; dsimp [h]; rw [← Npow_add]
            have : (a + 1) + (m - a - 1) = m := by omega
            rw [this]; exact hNm e0
          have hNah : Npow a h = vone := by
            dsimp [h]; rw [← Npow_add]
            have : a + (m - a - 1) = m - 1 := by omega
            rw [this]; exact Npow_top_e0_eq_vone r
          have hNgt : ∀ c : Nat, a < c → Npow c h = vzero := by
            intro c hc
            dsimp [h]; rw [← Npow_add]
            have : c + (m - a - 1) = (c - a - 1) + m := by omega
            rw [this, Npow_add, hNm e0, Npow_vzero]
          -- Evaluate polar at t = e0: lies in V_a = ker(N^a)!
          have hpa : InV a (polar (lamLJ (m := m) lin quad) h (e0 : Vec m)) := by
            have := hpol (a + 1) (by omega) h e0 hhV
            simpa using this
          rw [polar_lamLJ] at hpa
          -- Subtract all terms with a' + b' >= m (which already lie in V_a by E_ab_strictly_triangular!)
          have hhi : InV a (vxorRange m (fun a' => vxorRange m (fun b' =>
              if a' < b' && quad a' b' && decide (m ≤ a' + b') then polar (E_ab a' b') h (e0 : Vec m) else vzero))) := by
            apply InV_vxorRange; intro a' _
            apply InV_vxorRange; intro b' _
            by_cases hcond : a' < b' && quad a' b' && decide (m ≤ a' + b')
            · simp only [hcond, ↓reduceIte]
              have hge : m ≤ a' + b' := by
                have h3 : decide (m ≤ a' + b') = true := by
                  cases h1 : (a' < b' && quad a' b') <;> cases h2 : decide (m ≤ a' + b') <;> simp_all
                exact of_decide_eq_true h3
              have hd1 := E_ab_strictly_triangular hm_pos hNm a' b' hge (a + 1) (by omega) h e0 hhV
              have hd2 := E_ab_strictly_triangular hm_pos hNm a' b' hge (a + 1) (by omega) h vzero hhV
              simpa [polar] using InV_vxor hd1 hd2
            · simp [hcond, InV_vzero]
          have hlo := InV_vxor hpa hhi
          -- Simplify the XOR to ONLY the terms with a' = a, a < b' < m - a!
          have hsimp : (vxorRange m (fun a' => vxorRange m (fun b' =>
                if a' < b' && quad a' b' then polar (E_ab a' b') h (e0 : Vec m) else vzero)) ⊕ᵥ
              vxorRange m (fun a' => vxorRange m (fun b' =>
                if a' < b' && quad a' b' && decide (m ≤ a' + b') then polar (E_ab a' b') h (e0 : Vec m) else vzero))) =
              vxorRange m (fun b' => if a < b' && decide (a + b' < m) && quad a b' then Npow b' (e0 : Vec m) else vzero) := by
            funext i
            simp only [vxor, vxorRange_apply]
            rw [← xorRange_xor]
            have hrow : xorRange m (fun a' =>
                xor (xorRange m (fun b' => (if a' < b' && quad a' b' then polar (E_ab a' b') h (e0 : Vec m) else vzero) i))
                    (xorRange m (fun b' => (if a' < b' && quad a' b' && decide (m ≤ a' + b') then polar (E_ab a' b') h (e0 : Vec m) else vzero) i))) =
                xorRange m (fun a' => if a' = a then
                  xorRange m (fun b' => (if a < b' && decide (a + b' < m) && quad a b' then Npow b' (e0 : Vec m) else vzero) i)
                  else false) := by
              apply xorRange_congr
              intro a' ha'
              rw [← xorRange_xor]
              by_cases haeq : a' = a
              · subst haeq
                simp only [↓reduceIte]
                apply xorRange_congr
                intro b' hb'
                by_cases hlt : a' < b'
                · by_cases hsum : a' + b' < m
                  · have hnotge : ¬ (m ≤ a' + b') := by omega
                    have hNbh : Npow b' h = vzero := hNgt b' hlt
                    have hpol_eq : polar (E_ab a' b') h (e0 : Vec m) = Npow b' (e0 : Vec m) := by
                      rw [polar_E_ab, hNah, hNbh, vmul_one_left, vmul_zero_right, vxor_zero_right]
                    simp [hlt, hsum, hnotge, hpol_eq, vzero]
                  · have hge : m ≤ a' + b' := by omega
                    simp [hlt, hsum, hge, vzero]
                · simp [hlt, vzero]
              · simp only [haeq, ↓reduceIte]
                rw [xorRange_congr m _ (fun _ => false), xorRange_false]
                intro b' hb'
                by_cases hlt : a' < b'
                · by_cases hsum : a' + b' < m
                  · have hnotge : ¬ (m ≤ a' + b') := by omega
                    by_cases ha_lt : a' < a
                    · have hq0 : quad a' b' = false := ih a' ha_lt b' hlt hb' hsum
                      simp [hq0]
                    · have ha_gt : a < a' := by omega
                      have hb_gt : a < b' := by omega
                      have hpol0 : polar (E_ab a' b') h (e0 : Vec m) = vzero := by
                        rw [polar_E_ab, hNgt a' ha_gt, hNgt b' hb_gt, vmul_zero_left, vmul_zero_right, vxor_self]
                      simp [hpol0, vzero]
                  · have hge : m ≤ a' + b' := by omega
                    simp [hge]
                · simp [hlt]
            rw [hrow, xorRange_single m a (by omega)]
          rw [hsimp] at hlo
          -- Apply N^a: sum_{b' : a < b', a+b' < m} quad a b' * N^{a + b'}(e_0) = 0!
          unfold InV at hlo
          rw [Npow_vxorRange] at hlo
          -- Reindex c = a + b' < m and apply Npow_e0_linear_independent!
          let coeff : Nat → Bool := fun c =>
            if a < c - a && decide (c < m) && decide (a < c) then quad a (c - a) else false
          have hlin0 : ∀ i : Fin m, xorRange m (fun c => coeff c && Npow c (e0 : Vec m) i) = false := by
            intro i
            have hi := congrFun hlo i
            simp only [vxorRange_apply, vzero] at hi
            -- Both sums enumerate the exact same pairs (b' = c - a) with a < b' and a + b' < m!
            have hreindex : xorRange m (fun c => coeff c && Npow c (e0 : Vec m) i) =
                xorRange m (fun b' => Npow a (if a < b' && decide (a + b' < m) && quad a b' then Npow b' (e0 : Vec m) else vzero) i) := by
              -- Split first sum at a (0..a-1 are false, a..m-1 shift by a to 0..m-1-a; second sum has b' >= m-a false)!
              have hsplit : ∀ k : Nat, k ≤ m →
                  xorRange k (fun c => coeff c && Npow c (e0 : Vec m) i) =
                  xorRange (k - a) (fun b' => Npow a (if a < b' && decide (a + b' < m) && quad a b' then Npow b' (e0 : Vec m) else vzero) i) := by
                intro k hk
                induction k with
                | zero => simp [Nat.zero_sub, xorRange]
                | succ k ihk =>
                  by_cases hka : k < a
                  · have hsub1 : k + 1 - a = 0 := by omega
                    have hsub0 : k - a = 0 := by omega
                    rw [hsub1]
                    have hkl : xorRange k (fun c => coeff c && Npow c (e0 : Vec m) i) = false := by
                      rw [ihk (by omega), hsub0]; rfl
                    have hc0 : coeff k = false := by
                      dsimp [coeff]
                      have hfk : decide (a < k) = false := decide_eq_false (by omega)
                      simp [hfk]
                    simp [xorRange, hkl, hc0]
                  · have hsub : k + 1 - a = (k - a) + 1 := by omega
                    rw [hsub, xorRange, xorRange, ihk (by omega)]
                    congr 1
                    have hsum_eq : a + (k - a) = k := by omega
                    by_cases hgt : a < k - a
                    · have hltm : k < m := by omega
                      have hak : a < k := by omega
                      dsimp [coeff]
                      simp only [hgt, hltm, hak, hsum_eq, decide_true, Bool.and_true, ↓reduceIte]
                      cases hq : quad a (k - a)
                      · simp [Npow_vzero, vzero]
                      · simp only [↓reduceIte, Bool.true_and, ← Npow_add, hsum_eq]
                    · dsimp [coeff]
                      simp [hgt, Npow_vzero, vzero]
              rw [hsplit m (Nat.le_refl m)]
              -- Extend xorRange (m - a) to xorRange m (remaining terms b' >= m - a vanish!)
              have hext : ∀ t : Nat, m - a ≤ t → t ≤ m →
                  xorRange (m - a) (fun b' => Npow a (if a < b' && decide (a + b' < m) && quad a b' then Npow b' (e0 : Vec m) else vzero) i) =
                  xorRange t (fun b' => Npow a (if a < b' && decide (a + b' < m) && quad a b' then Npow b' (e0 : Vec m) else vzero) i) := by
                intro t hlo_t hhi_t
                induction t with
                | zero =>
                  have hma0 : m - a = 0 := by omega
                  rw [hma0]
                | succ t iht =>
                  by_cases heq : m - a = t + 1
                  · rw [heq]
                  · rw [xorRange, ← iht (by omega) (by omega)]
                    have hnot : ¬ (a + t < m) := by omega
                    simp [hnot, Npow_vzero, vzero]
              exact hext m (Nat.sub_le m a) (Nat.le_refl m)
            rw [hreindex, hi]
          have hall0 := Npow_e0_linear_independent coeff hlin0
          intro b hab hbm hsum
          have hc0 := hall0 (a + b) hsum
          dsimp [coeff] at hc0
          have h1 : a + b - a = b := by omega
          have h2 : a < a + b := by omega
          simp [h1, hab, hsum, h2] at hc0
          exact hc0
    -- Second: with quad a b = 0 for all a + b < m, test r = 1, h = vone in V_1, t = vzero!
    have hlin0 : lin 0 = true := by
      have hv1 : InV 1 (vone : Vec m) := by simp [InV, Npow, N_vone]
      have h1 := hunit 1 (Nat.le_refl 1) vzero vone hv1
      have hderiv : lamLJ (m := m) lin quad (vzero ⊕ᵥ vone) ⊕ᵥ lamLJ (m := m) lin quad vzero =
          deriv (lamLJ (m := m) lin quad) vone vzero := rfl
      rw [hderiv, deriv_lamLJ] at h1
      -- Every strictly triangular E_{a,b} (a + b >= m) has deriv in V_0 = {0}, and all a + b < m have quad = false!
      have hq0 : vxorRange (m := m) m (fun a => vxorRange (m := m) m (fun b =>
          if a < b && quad a b then deriv (E_ab a b) (vone : Vec m) (vzero : Vec m) else (vzero : Vec m))) = vzero := by
        have hv : InV 0 (vxorRange (m := m) m (fun a => vxorRange (m := m) m (fun b =>
            if a < b && quad a b then deriv (E_ab a b) (vone : Vec m) (vzero : Vec m) else (vzero : Vec m)))) := by
          apply InV_vxorRange; intro a ha
          apply InV_vxorRange; intro b hb
          by_cases hlt : a < b
          · by_cases hsum : m ≤ a + b
            · by_cases hq : quad a b
              · simp only [hlt, hq, decide_true, Bool.and_true, ↓reduceIte]
                exact E_ab_strictly_triangular hm_pos hNm a b hsum 1 (Nat.le_refl 1) vone vzero hv1
              · simp [hlt, hq, InV_vzero]
            · have hqf := hquad_zero a b hlt hb (by omega)
              simp [hlt, hqf, InV_vzero]
          · simp [hlt, InV_vzero]
        exact (InV_zero_iff _).mp hv
      -- For linear terms: N^0(vone) = vone, and N^a(vone) = vzero for all a >= 1!
      have hl0 : vxorRange m (fun a => if lin a then Npow a (vone : Vec m) else vzero) =
          if lin 0 then vone else vzero := by
        funext i; simp only [vxorRange_apply]
        have hcongr : xorRange m (fun a => (if lin a then Npow a (vone : Vec m) else vzero) i) =
            xorRange m (fun a => if a = 0 then (if lin 0 then vone else vzero) i else false) := by
          apply xorRange_congr; intro a _
          cases a with
          | zero => simp [Npow]
          | succ a =>
            have hna : Npow (a + 1) (vone : Vec m) = vzero := by
              have : a + 1 = a + 1 := rfl
              rw [Npow_add a 1]; simp [Npow, N_vone, Npow_vzero]
            simp [hna, vzero]
        rw [hcongr, xorRange_single m 0 hm_pos]
      rw [hq0, vxor_zero_right, hl0] at h1
      have hz : (if lin 0 then (vone : Vec m) else vzero) ⊕ᵥ vone = vzero := (InV_zero_iff _).mp h1
      cases h0 : lin 0
      · simp only [h0, ↓reduceIte, vxor_zero_left] at hz
        have hc := congrFun hz ⟨0, hm_pos⟩
        exact Bool.noConfusion hc
      · rfl
    exact ⟨hlin0, hquad_zero⟩
  · -- SUFFICIENCY (directly from E_ab_strictly_triangular + Npow shifting!)
    rintro ⟨hlin0, hquad0⟩
    intro s hs t h hh
    have hderiv : lamLJ (m := m) lin quad (t ⊕ᵥ h) ⊕ᵥ lamLJ (m := m) lin quad t =
        deriv (lamLJ (m := m) lin quad) h t := rfl
    rw [hderiv, deriv_lamLJ]
    -- Linear part xor h = sum_{1 <= a < m} lin a * N^a(h) in V_{s-1}!
    have hlin_part : vxorRange m (fun a => if lin a then Npow a h else vzero) ⊕ᵥ h =
        vxorRange m (fun a => if a ≠ 0 && lin a then Npow a h else vzero) := by
      funext i; simp only [vxor, vxorRange_apply]
      have h0 : xorRange m (fun a => if a = 0 then h i else false) = h i :=
        xorRange_single m 0 hm_pos (h i)
      rw [← h0, ← xorRange_xor]
      apply xorRange_congr; intro a _
      cases a with
      | zero => simp [hlin0, Npow, vzero]
      | succ a => simp
    have hreassoc : (vxorRange m (fun a => if lin a then Npow a h else vzero) ⊕ᵥ
        vxorRange m (fun a => vxorRange m (fun b => if a < b && quad a b then deriv (E_ab a b) h t else vzero))) ⊕ᵥ h =
        (vxorRange m (fun a => if lin a then Npow a h else vzero) ⊕ᵥ h) ⊕ᵥ
        vxorRange m (fun a => vxorRange m (fun b => if a < b && quad a b then deriv (E_ab a b) h t else vzero)) := by
      rw [vxor_assoc, vxor_comm _ h, ← vxor_assoc]
    rw [hreassoc, hlin_part]
    apply InV_vxor
    · apply InV_vxorRange; intro a _
      by_cases ha : a ≠ 0 && lin a
      · simp only [ha, ↓reduceIte]
        have ha1 : 1 ≤ a := by
          have : decide (a ≠ 0) = true := by cases h1 : decide (a ≠ 0) <;> cases h2 : lin a <;> simp_all
          have hne : a ≠ 0 := of_decide_eq_true this
          omega
        unfold InV at *
        rw [← Npow_add]
        have hsum : (s - 1) + a = (a - 1) + s := by omega
        rw [hsum, Npow_add, hh, Npow_vzero]
      · rw [if_neg ha]; exact InV_vzero _
    · apply InV_vxorRange; intro a ha
      apply InV_vxorRange; intro b hb
      by_cases hlt : a < b
      · by_cases hsum : m ≤ a + b
        · by_cases hq : quad a b
          · simp only [hlt, hq, decide_true, Bool.and_true, ↓reduceIte]
            exact E_ab_strictly_triangular hm_pos hNm a b hsum s hs h t hh
          · simp [hlt, hq, InV_vzero]
        · have hqf := hquad0 a b hlt hb (by omega)
          simp [hlt, hqf, InV_vzero]
      · simp [hlt, InV_vzero]

end JordanFlag
