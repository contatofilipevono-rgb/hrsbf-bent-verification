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

theorem bit_add_eq_zero (a b : ZMod 2) : a + b = 0 ↔ a = b := by
  have hh (x : ZMod 2) : x + x = 0 := by fin_cases x <;> decide
  constructor
  · intro h
    calc
      a = a + 0 := (add_zero _).symm
      _ = a + (b + b) := by rw [hh]
      _ = (a + b) + b := by rw [add_assoc]
      _ = b := by rw [h, zero_add]
  · rintro rfl
    exact hh a

theorem character_orthogonality {m : ℕ} (u v : Word m) :
    (∑ x : Word m, sign (dot x u) * sign (dot x v)) =
      if u = v then (Fintype.card (Word m) : ℤ) else 0 := by
  classical
  have h : u + v = 0 ↔ u = v := by
    constructor
    · intro h
      funext i
      exact (bit_add_eq_zero (u i) (v i)).mp (congrFun h i)
    · rintro rfl
      funext i
      exact (bit_add_eq_zero (u i) (u i)).mpr rfl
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

section Algebra

open scoped BigOperators

variable {G R : Type*} [Group G] [Fintype G] [CommRing R]

/-- Coefficient of the group identity in the product of two group-algebra
elements, represented as coefficient functions on a finite group. -/
def identityPairing (x y : G → R) : R := ∑ g, x g * y g⁻¹

theorem identityPairing_nondegenerate (x : G → R)
    (h : ∀ y : G → R, identityPairing x y = 0) : x = 0 := by
  classical
  funext g
  let y : G → R := fun a => if a = g⁻¹ then 1 else 0
  have hy := h y
  simpa [identityPairing, y, mul_ite] using hy

theorem identityPairing_equiv (e : G ≃ G)
    (he : ∀ g, e (g⁻¹) = (e g)⁻¹) (x y : G → R) :
    identityPairing (x ∘ e) (y ∘ e) = identityPairing x y := by
  simpa only [identityPairing, Function.comp_apply, he] using
    (e.sum_comp (fun g => x g * y g⁻¹))

variable {A S : Type*} [AddCommGroup A] [CommRing S]

/-- Polarization cancels the arbitrary linear part before testing the flag. -/
theorem polar_linear_mul (L p q : A →+ S) (t h : A) :
    (L (t + h) + p (t + h) * q (t + h)) -
        (L t + p t * q t) - (L h + p h * q h) =
      p t * q h + p h * q t := by
  simp only [map_add]
  ring

/-- The product identity for the difference of a ring endomorphism and the identity. -/
theorem endomorphism_difference_mul (σ : S →+* S) (x y : S) :
    σ (x * y) - x * y =
      (σ x - x) * y + x * (σ y - y) + (σ x - x) * (σ y - y) := by
  rw [map_mul]
  ring

end Algebra

#print axioms identityPairing_nondegenerate
#print axioms identityPairing_equiv
#print axioms polar_linear_mul

section Orbit

open scoped BigOperators

variable {A : Type*} [AddCommGroup A]

/-- A periodic sequence is a cyclic difference exactly when its sum over
one period vanishes. This applies separately to each monomial orbit. -/
theorem exists_periodic_primitive_iff (a : ℕ → A) (m : ℕ)
    (ha : ∀ n, a (m + n) = a n) :
    (∃ c : ℕ → A, (∀ n, c (m + n) = c n) ∧
        (∀ n, c (n + 1) - c n = a n)) ↔
      (∑ i ∈ Finset.range m, a i) = 0 := by
  constructor
  · rintro ⟨c, hc, hd⟩
    have ht (n : ℕ) : (∑ i ∈ Finset.range n, a i) = c n - c 0 := by
      induction n with
      | zero => simp
      | succ n ih =>
          rw [Finset.sum_range_succ, ih, ← hd n]
          abel
    have hcm : c m = c 0 := by simpa using hc 0
    simpa [hcm] using ht m
  · intro hs
    let c : ℕ → A := fun n => ∑ i ∈ Finset.range n, a i
    refine ⟨c, ?_, ?_⟩
    · intro n
      simp [c, Finset.sum_range_add, hs, ha]
    · intro n
      dsimp [c]
      rw [Finset.sum_range_succ]
      abel

end Orbit

#print axioms exists_periodic_primitive_iff

section Hilbert

/-- Weighted monomials contributing to the middle Hilbert coefficient. -/
def CentralMonomials (m : ℕ) :=
  {p : ℕ × ℕ // 2 * p.1 + 3 * p.2 + 4 = m}

/-- For even degree, the exponent on the degree-three generator is even.
Its half determines the other exponent. -/
def centralMonomialsEquiv (j : ℕ) :
    CentralMonomials (2 * j + 4) ≃ Fin (j / 3 + 1) where
  toFun p := ⟨p.val.2 / 2, by
    have hp := p.property
    change 2 * p.val.1 + 3 * p.val.2 + 4 = 2 * j + 4 at hp
    omega⟩
  invFun i := ⟨(j - 3 * i.val, 2 * i.val), by
    have hi := i.isLt
    change 2 * (j - 3 * i.val) + 3 * (2 * i.val) + 4 = 2 * j + 4
    omega⟩
  left_inv p := by
    apply Subtype.ext
    apply Prod.ext
    · have hp := p.property
      change 2 * p.val.1 + 3 * p.val.2 + 4 = 2 * j + 4 at hp
      change j - 3 * (p.val.2 / 2) = p.val.1
      omega
    · have hp := p.property
      change 2 * p.val.1 + 3 * p.val.2 + 4 = 2 * j + 4 at hp
      change 2 * (p.val.2 / 2) = p.val.2
      omega
  right_inv i := by
    apply Fin.ext
    change (2 * i.val) / 2 = i.val
    omega

theorem card_centralMonomials (j : ℕ) :
    Nat.card (CentralMonomials (2 * j + 4)) = j / 3 + 1 := by
  simpa using Nat.card_congr (centralMonomialsEquiv j)

end Hilbert

#print axioms card_centralMonomials

section NilpotentFlag

open scoped BigOperators

/-- The flag of kernels of the successive powers of a linear endomorphism. -/
def kernelFlag {R A : Type*} [Ring R] [AddCommGroup A] [Module R A]
    (N : Module.End R A) (r : ℕ) : AddSubgroup A :=
  (LinearMap.ker (N ^ r)).toAddSubgroup

theorem bijective_of_nilpotentFlag {R A : Type*}
    [Ring R] [AddCommGroup A] [Module R A] [Finite A]
    (N : Module.End R A) (d : ℕ) (hN : N ^ d = 0) (f : A → A)
    (hf : StrictPerturbation (kernelFlag N) f) : Function.Bijective f := by
  apply Function.Injective.bijective_of_finite
  apply injective_of_exhaustiveFlag (kernelFlag N) f _ _ hf
  · ext h
    change (N ^ 0) h = 0 ↔ h ∈ (⊥ : AddSubgroup A)
    simp
  · intro h
    refine ⟨d, ?_⟩
    change (N ^ d) h = 0
    simp [hN]

theorem binary_bent_of_nilpotentFlag {m : ℕ}
    (N : Module.End (ZMod 2) (Word m)) (d : ℕ) (hN : N ^ d = 0)
    (f : Word m → Word m) (c : Word m → ZMod 2)
    (hf : StrictPerturbation (kernelFlag N) f) (u v : Word m) :
    |∑ t : Word m, ∑ s : Word m, sign (dot s u + dot s (f t) + (c t + dot t v))| =
      (Fintype.card (Word m) : ℤ) :=
  binary_mm_abs f c (bijective_of_nilpotentFlag N d hN f hf) u v

/-- Nilpotence of the shifted rotation, using its power-of-two period. -/
theorem rotation_difference_nilpotent {R : Type*}
    [Semiring R] [ExpChar R 2] (S : R) (k : ℕ)
    (hS : S ^ (2 ^ k) = 1) (h2 : (1 : R) + 1 = 0) :
    (S + 1) ^ (2 ^ k) = 0 := by
  have hc : Commute S (1 : R) := by
    show S * 1 = 1 * S
    simp
  rw [add_pow_expChar_pow_of_commute 2 k hc, hS, one_pow, h2]

end NilpotentFlag

#print axioms binary_bent_of_nilpotentFlag

section Transfer

open scoped BigOperators

variable {G R H : Type*} [Group G] [Fintype G] [CommRing R] [Fintype H]

def transfer (e : H → G ≃ G) (x : G → R) (g : G) : R :=
  ∑ h, x (e h g)

theorem identityPairing_adjoint (e : G ≃ G)
    (he : ∀ g, e (g⁻¹) = (e g)⁻¹) (x y : G → R) :
    identityPairing (x ∘ e) y = identityPairing x (y ∘ e.symm) := by
  have hc : (y ∘ e.symm) ∘ e = y := by
    funext g
    simp only [Function.comp_apply, Equiv.symm_apply_apply]
  have hh := identityPairing_equiv e he x (y ∘ e.symm)
  rw [hc] at hh
  exact hh

theorem transfer_selfAdjoint (e : H → G ≃ G) (invIndex : H ≃ H)
    (he : ∀ i g, e i (g⁻¹) = (e i g)⁻¹)
    (hi : ∀ i, e (invIndex i) = (e i).symm) (x y : G → R) :
    identityPairing (transfer e x) y = identityPairing x (transfer e y) := by
  calc
    _ = ∑ i, identityPairing (x ∘ e i) y := by
      simp only [identityPairing, transfer, Finset.sum_mul, Function.comp_apply]
      exact Finset.sum_comm
    _ = ∑ i, identityPairing x (y ∘ (e i).symm) := by
      exact Finset.sum_congr rfl (fun i _ => identityPairing_adjoint (e i) (he i) x y)
    _ = ∑ i, identityPairing x (y ∘ e i) := by
      exact Fintype.sum_equiv invIndex _ _ (fun i => by rw [hi i])
    _ = _ := by
      simp only [identityPairing, transfer, Finset.mul_sum, Function.comp_apply]
      exact Finset.sum_comm

end Transfer

#print axioms transfer_selfAdjoint

section CyclicCoordinates

/-- Rotation of a binary word by a prescribed number of coordinates. -/
def shiftIndex {m : ℕ} (r : ℕ) (i : Fin m) : Fin m :=
  ⟨(i.val + r) % m, Nat.mod_lt _ (Nat.zero_lt_of_lt i.isLt)⟩

theorem shiftIndex_zero {m : ℕ} (i : Fin m) : shiftIndex 0 i = i := by
  apply Fin.ext
  simp [shiftIndex, Nat.mod_eq_of_lt i.isLt]

theorem shiftIndex_period {m : ℕ} (i : Fin m) : shiftIndex m i = i := by
  apply Fin.ext
  change (i.val + m) % m = i.val
  simpa [Nat.add_mod, Nat.mod_eq_of_lt i.isLt]
  
theorem shiftIndex_add {m : ℕ} (a b : ℕ) (i : Fin m) :
    shiftIndex b (shiftIndex a i) = shiftIndex (a + b) i := by
  apply Fin.ext
  change ((i.val + a) % m + b) % m = (i.val + (a + b)) % m
  rw [← Nat.add_assoc, Nat.mod_add_mod]

def rotateBy (m r : ℕ) : Module.End (ZMod 2) (Word m) where
  toFun s i := s (shiftIndex r i)
  map_add' _ _ := rfl
  map_smul' _ _ := rfl

theorem rotateBy_mul (m a b : ℕ) :
    rotateBy m a * rotateBy m b = rotateBy m (a + b) := by
  apply LinearMap.ext
  intro s
  funext i
  change s (shiftIndex b (shiftIndex a i)) = s (shiftIndex (a + b) i)
  rw [shiftIndex_add]

theorem rotateBy_zero (m : ℕ) : rotateBy m 0 = 1 := by
  apply LinearMap.ext
  intro s
  funext i
  change s (shiftIndex 0 i) = s i
  rw [shiftIndex_zero]

theorem rotateBy_period (m : ℕ) : rotateBy m m = 1 := by
  apply LinearMap.ext
  intro s
  funext i
  change s (shiftIndex m i) = s i
  rw [shiftIndex_period]

theorem rotation_pow (m r : ℕ) : rotateBy m 1 ^ r = rotateBy m r := by
  induction r with
  | zero => simp [rotateBy_zero]
  | succ r ih =>
      rw [pow_succ, ih, rotateBy_mul]

theorem end_add_self (m : ℕ) (L : Module.End (ZMod 2) (Word m)) :
    L + L = 0 := by
  apply LinearMap.ext
  intro s
  funext i
  exact (bit_add_eq_zero (L s i) (L s i)).mpr rfl

theorem end_shift_pow (m k : ℕ) (L : Module.End (ZMod 2) (Word m)) :
    (L + 1) ^ (2 ^ k) = L ^ (2 ^ k) + 1 := by
  have hs (X : Module.End (ZMod 2) (Word m)) :
      (X + 1) * (X + 1) = X * X + 1 := by
    simp only [add_mul, mul_add, one_mul, mul_one]
    calc
      X * X + X + (X + 1) = X * X + (X + X) + 1 := by abel
      _ = _ := by rw [end_add_self, add_zero]
  induction k with
  | zero => simp
  | succ k ih =>
    rw [pow_succ (2 : ℕ), pow_mul, pow_mul, ih, pow_two, pow_two, hs]

/-- A one-coordinate rotation of a word of length 2^k, plus the identity,
is nilpotent. -/
theorem cyclic_shift_nilpotent (k : ℕ) :
    (rotateBy (2 ^ k) 1 + 1) ^ (2 ^ k) = 0 := by
  rw [end_shift_pow, rotation_pow, rotateBy_period, end_add_self]

open scoped BigOperators

/-- Concrete Walsh sufficiency for the kernel flag of the cyclic shift. -/
theorem binary_bent_of_cyclicFlag (k : ℕ)
    (f : Word (2 ^ k) → Word (2 ^ k)) (c : Word (2 ^ k) → ZMod 2)
    (hf : StrictPerturbation (kernelFlag (rotateBy (2 ^ k) 1 + 1)) f)
    (u v : Word (2 ^ k)) :
    |∑ t : Word (2 ^ k), ∑ s : Word (2 ^ k),
      sign (dot s u + dot s (f t) + (c t + dot t v))| =
      (Fintype.card (Word (2 ^ k)) : ℤ) :=
  binary_bent_of_nilpotentFlag _ _ (cyclic_shift_nilpotent k) f c hf u v

end CyclicCoordinates

#print axioms binary_bent_of_cyclicFlag

section LeibnizFiltration

variable {K A : Type*} [CommRing K] [CommRing A] [Algebra K A]

private theorem power_apply_commutes (N : Module.End K A) (r : ℕ) (x : A) :
    (N ^ r) (N x) = N ((N ^ r) x) := by
  change (N ^ r * N) x = (N * N ^ r) x
  rw [← pow_succ, ← pow_succ']

/-- The discrete product rule implies the multiplicative Jordan-filtration
bound, with indices shifted by one. -/
theorem leibniz_kernel_product (N : Module.End K A)
    (law : ∀ x y, N (x * y) = N x * y + x * N y + N x * N y)
    (n : ℕ) :
    ∀ (p q : ℕ) (x y : A), p + q ≤ n →
      (N ^ (p + 1)) x = 0 → (N ^ (q + 1)) y = 0 →
      (N ^ (p + q + 1)) (x * y) = 0 := by
  induction n with
  | zero =>
    intro p q x y hn hx hy
    have hp : p = 0 := by omega
    have hq : q = 0 := by omega
    subst p
    subst q
    simp only [Nat.zero_add, pow_one] at hx hy ⊢
    rw [law, hx, hy]
    simp
  | succ n ih =>
    intro p q x y hn hx hy
    by_cases hsmall : p + q ≤ n
    · exact ih p q x y hsmall hx hy
    have left (z : A) (hz : (N ^ (q + 1)) z = 0) :
        (N ^ (p + q)) (N x * z) = 0 := by
      cases p with
      | zero =>
        simp only [Nat.zero_add, pow_one] at hx
        simp [hx]
      | succ p =>
        have hnx : (N ^ (p + 1)) (N x) = 0 := by
          change (N ^ (p + 1) * N) x = 0
          rw [← pow_succ]
          exact hx
        have he : p.succ + q = p + q + 1 := by omega
        rw [he]
        exact ih p q (N x) z (by omega) hnx hz
    have right : (N ^ (p + q)) (x * N y) = 0 := by
      cases q with
      | zero =>
        simp only [Nat.zero_add, pow_one] at hy
        simp [hy]
      | succ q =>
        have hny : (N ^ (q + 1)) (N y) = 0 := by
          change (N ^ (q + 1) * N) y = 0
          rw [← pow_succ]
          exact hy
        have he : p + q.succ = p + q + 1 := by omega
        rw [he]
        exact ih p q x (N y) (by omega) hx hny
    have hny : (N ^ (q + 1)) (N y) = 0 := by
      rw [power_apply_commutes, hy, map_zero]
    rw [pow_succ]
    change (N ^ (p + q)) (N (x * y)) = 0
    rw [law, map_add, map_add, left y hy, right, left (N y) hny]
    simp

end LeibnizFiltration

section ShortOrbit

open scoped BigOperators

/-- The full turn does not detect a short-orbit equation in characteristic two. -/
theorem doubled_orbit_sum {A : Type*} [AddCommGroup A]
    (a : ℕ → A) (m : ℕ) (ha : ∀ n, a (m + n) = a n)
    (h2 : ∀ x : A, x + x = 0) :
    (∑ i ∈ Finset.range (m + m), a i) = 0 := by
  rw [Finset.sum_range_add]
  simp only [ha]
  exact h2 _

end ShortOrbit

#print axioms leibniz_kernel_product
#print axioms doubled_orbit_sum

section RotationLift

open scoped BigOperators

def permuteWord {m : ℕ} (e : Fin m ≃ Fin m) (x : Word m) : Word m :=
  fun i => x (e i)

theorem dot_permute {m : ℕ} (e : Fin m ≃ Fin m) (x y : Word m) :
    dot (permuteWord e x) (permuteWord e y) = dot x y :=
  e.sum_comp (fun i => x i * y i)

theorem dot_separates {m : ℕ} (u v : Word m)
    (h : ∀ x, dot x u = dot x v) : u = v := by
  classical
  funext i
  let w : Word m := fun j => if j = i then 1 else 0
  simpa [dot, w, ite_mul] using h w

/-- Rotation invariance in fibre coordinates is equivalent to covariance of
the slope and the scalar coboundary condition. The rotation sends
(s,t) to (permuteWord e s + j t, permuteWord e t). -/
theorem fibre_rotation_iff {m : ℕ} (e : Fin m ≃ Fin m)
    (j f : Word m → Word m) (c : Word m → ZMod 2) :
    (∀ s t, dot (permuteWord e s + j t) (f (permuteWord e t)) +
          c (permuteWord e t) = dot s (f t) + c t) ↔
      (∀ t, f (permuteWord e t) = permuteWord e (f t)) ∧
      (∀ t, dot (j t) (f (permuteWord e t)) + c (permuteWord e t) = c t) := by
  have hz (t : Word m) : dot (0 : Word m) t = 0 := by simp [dot]
  constructor
  · intro h
    have hp (t : Word m) :
        dot (j t) (f (permuteWord e t)) + c (permuteWord e t) = c t := by
      have h0 : permuteWord e (0 : Word m) = 0 := rfl
      simpa only [h0, zero_add, hz] using h 0 t
    refine ⟨?_, hp⟩
    intro t
    apply dot_separates
    intro x
    let s := permuteWord e.symm x
    have hs : permuteWord e s = x := by
      funext i
      simp [s, permuteWord]
    have hg := h s t
    rw [dot_add_left, add_assoc, hp t, hs] at hg
    have hd := add_right_cancel hg
    have he := dot_permute e s (f t)
    rw [hs] at he
    exact hd.trans he.symm
  · rintro ⟨hf, hp⟩ s t
    rw [dot_add_left, add_assoc, hp t, hf t, dot_permute]

end RotationLift

#print axioms fibre_rotation_iff

section RankDuality

variable {K V : Type*} [Field K] [AddCommGroup V] [Module K V] [FiniteDimensional K V]

/-- The preimage of a subspace has dimension equal to the kernel plus the
intersection of that subspace with the range. -/
theorem finrank_comap_eq_kernel_add (T : V →ₗ[K] V) (J : Submodule K V) :
    Module.finrank K ↥(J.comap T) =
      Module.finrank K ↥(LinearMap.ker T) +
        Module.finrank K ↥(LinearMap.range T ⊓ J) := by
  let U := J.comap T
  let D := T.domRestrict U
  have hr : LinearMap.range D = LinearMap.range T ⊓ J := by
    ext x
    constructor
    · rintro ⟨y, rfl⟩
      exact ⟨⟨y.val, rfl⟩, y.property⟩
    · rintro ⟨⟨y, hy⟩, hj⟩
      exact ⟨⟨y, by change T y ∈ J; rwa [hy]⟩, hy⟩
  have hk : (LinearMap.ker D).map U.subtype = LinearMap.ker T := by
    ext x
    constructor
    · rintro ⟨y, hy, rfl⟩
      exact hy
    · intro hx
      have hx' := LinearMap.mem_ker.mp hx
      have hu : x ∈ U := by
        change T x ∈ J
        rw [hx']
        exact J.zero_mem
      exact ⟨⟨x, hu⟩, hx, rfl⟩
  have hkdim : Module.finrank K ↥(LinearMap.ker D) =
      Module.finrank K ↥(LinearMap.ker T) := by
    rw [← hk]
    simp only [Submodule.finrank_map_subtype_eq]
  have h := D.finrank_range_add_finrank_ker
  rw [hr, hkdim, add_comm] at h
  exact h.symm

/-- Rank duality for the image of a filtration step under a self-adjoint
linear map. -/
theorem rank_image_add_orthogonal_intersection
    (B : LinearMap.BilinForm K V) (hB : B.Nondegenerate)
    (T : V →ₗ[K] V) (hadj : ∀ x y, B (T x) y = B x (T y))
    (I : Submodule K V) :
    Module.finrank K ↥(I.map T) +
      Module.finrank K ↥(LinearMap.range T ⊓ B.orthogonal I) =
        Module.finrank K ↥(LinearMap.range T) := by
  have ho : B.orthogonal (I.map T) = (B.orthogonal I).comap T := by
    ext y
    change y ∈ B.orthogonal (I.map T) ↔ T y ∈ B.orthogonal I
    simp only [LinearMap.BilinForm.mem_orthogonal_iff]
    constructor
    · intro h x hx
      rw [← hadj]
      exact h (T x) ⟨x, hx, rfl⟩
    · rintro h _ ⟨x, hx, rfl⟩
      rw [hadj]
      exact h x hx
  have h := LinearMap.BilinForm.finrank_orthogonal hB (I.map T)
  rw [ho, finrank_comap_eq_kernel_add] at h
  have ht := T.finrank_range_add_finrank_ker
  have hle := Submodule.finrank_le (I.map T)
  omega

end RankDuality

#print axioms rank_image_add_orthogonal_intersection

section CyclicJordanLength

/-- The highest translate in the power of a shift difference has coefficient
one. This formulation uses vanishing on the lower translates. -/
theorem cyclic_power_top_entry (m r : ℕ) :
    ∀ (s : Word m) (i : Fin m),
      (∀ j < r, s (shiftIndex j i) = 0) →
      (((rotateBy m 1 + 1) ^ r) s) i = s (shiftIndex r i) := by
  induction r with
  | zero =>
    intro s i _
    rw [pow_zero, shiftIndex_zero]
    rfl
  | succ r ih =>
    intro s i hz
    rw [pow_succ']
    change (((rotateBy m 1 + 1) ^ r) s) (shiftIndex 1 i) +
      (((rotateBy m 1 + 1) ^ r) s) i = s (shiftIndex (r + 1) i)
    rw [ih s i (fun j hj => hz j (by omega))]
    rw [ih s (shiftIndex 1 i) (by
      intro j hj
      rw [shiftIndex_add]
      exact hz (1 + j) (by omega))]
    rw [hz r (by omega), add_zero, shiftIndex_add, Nat.add_comm 1 r]

theorem cyclic_top_power_ne_zero (m : ℕ) (hm : 0 < m) :
    (rotateBy m 1 + 1) ^ (m - 1) ≠ 0 := by
  intro h
  let i : Fin m := ⟨0, hm⟩
  let s : Word m := fun j => if j.val = m - 1 then 1 else 0
  have hx := cyclic_power_top_entry m (m - 1) s i
    (by
      intro j hj
      have hjm : j < m := by omega
      have hne : j ≠ m - 1 := by omega
      simp [s, shiftIndex, i, Nat.mod_eq_of_lt hjm, hne])
  have htop : s (shiftIndex (m - 1) i) = 1 := by
    have hlt : m - 1 < m := by omega
    simp [s, shiftIndex, i, Nat.mod_eq_of_lt hlt]
  rw [h, htop] at hx
  exact zero_ne_one hx

end CyclicJordanLength

#print axioms cyclic_top_power_ne_zero

section HilbertSum

open scoped BigOperators

/-- Closed coefficient sequence of q^3 / ((1-q^2)(1-q^3)). -/
def hilbertCoeff (d : ℕ) : ℕ :=
  if d % 2 = 0 then d / 6 else (d + 3) / 6

private theorem hilbertEven (r : ℕ) : hilbertCoeff (2 * r) = r / 3 := by
  unfold hilbertCoeff
  rw [if_pos (by omega)]
  omega

private theorem hilbertOdd (r : ℕ) : hilbertCoeff (2 * r + 1) = (r + 2) / 3 := by
  unfold hilbertCoeff
  rw [if_neg (by omega)]
  omega

private def hilbertPair (r : ℕ) : ℤ :=
  (r / 3 : ℕ) + ((r + 2) / 3 : ℕ)

private theorem hilbertSumPairs (r : ℕ) :
    (∑ d ∈ Finset.range (2 * r), (hilbertCoeff d : ℤ)) =
      ∑ j ∈ Finset.range r, hilbertPair j := by
  induction r with
  | zero => simp
  | succ r ih =>
    have he : 2 * r.succ = 2 * r + 1 + 1 := by omega
    rw [he, Finset.sum_range_succ, Finset.sum_range_succ, ih, hilbertOdd,
      hilbertEven, Finset.sum_range_succ]
    unfold hilbertPair
    push_cast
    ring

private theorem hilbertPair0 (q : ℕ) : hilbertPair (3 * q) = 2 * (q : ℤ) := by
  have h1 : 3 * q / 3 = q := by omega
  have h2 : (3 * q + 2) / 3 = q := by omega
  simp [hilbertPair, h1, h2]
  <;> ring

private theorem hilbertPair1 (q : ℕ) : hilbertPair (3 * q + 1) = 2 * (q : ℤ) + 1 := by
  have h1 : (3 * q + 1) / 3 = q := by omega
  have h2 : (3 * q + 1 + 2) / 3 = q + 1 := by omega
  simp [hilbertPair, h1, h2]
  <;> ring

private theorem hilbertPair2 (q : ℕ) : hilbertPair (3 * q + 1 + 1) = 2 * (q : ℤ) + 1 := by
  have h1 : (3 * q + 1 + 1) / 3 = q := by omega
  have h2 : (3 * q + 1 + 1 + 2) / 3 = q + 1 := by omega
  simp [hilbertPair, h1, h2]
  <;> ring

private theorem hilbertPairsBlocks (q : ℕ) :
    (∑ j ∈ Finset.range (3 * q), hilbertPair j) = 3 * (q : ℤ)^2 - q := by
  induction q with
  | zero => simp
  | succ q ih =>
    have he : 3 * q.succ = 3 * q + 1 + 1 + 1 := by omega
    rw [he, Finset.sum_range_succ, Finset.sum_range_succ, Finset.sum_range_succ,
      ih, hilbertPair0, hilbertPair1, hilbertPair2]
    push_cast
    ring

theorem hilbert_low_sum_mod_six_two (q : ℕ) :
    (∑ d ∈ Finset.range (6 * q + 1), (hilbertCoeff d : ℤ)) = 3 * (q : ℤ)^2 := by
  have he : 6 * q = 2 * (3 * q) := by omega
  have hv : 3 * q / 3 = q := by omega
  rw [Finset.sum_range_succ, he, hilbertSumPairs, hilbertPairsBlocks, hilbertEven, hv]
  ring

theorem hilbert_low_sum_mod_six_four (q : ℕ) :
    (∑ d ∈ Finset.range (6 * q + 3), (hilbertCoeff d : ℤ)) =
      3 * (q : ℤ)^2 + 2 * q := by
  have he : 6 * q + 3 = 2 * (3 * q + 1) + 1 := by omega
  have hv : (3 * q + 1) / 3 = q := by omega
  rw [he, Finset.sum_range_succ, hilbertSumPairs, hilbertEven, hv, Finset.sum_range_succ,
    hilbertPairsBlocks, hilbertPair0]
  ring

end HilbertSum

#print axioms hilbert_low_sum_mod_six_two
#print axioms hilbert_low_sum_mod_six_four

section HilbertCoefficientCounting

private def evenDegreeMonomialsEquiv (r : ℕ) :
    CentralMonomials (2 * r + 1) ≃ Fin (r / 3) where
  toFun p := ⟨p.val.2 / 2, by
    have hp := p.property
    change 2 * p.val.1 + 3 * p.val.2 + 4 = 2 * r + 1 at hp
    omega⟩
  invFun i := ⟨(r - (3 * i.val + 3), 2 * i.val + 1), by
    have hi := i.isLt
    change 2 * (r - (3 * i.val + 3)) + 3 * (2 * i.val + 1) + 4 = 2 * r + 1
    omega⟩
  left_inv p := by
    apply Subtype.ext
    apply Prod.ext
    · have hp := p.property
      change 2 * p.val.1 + 3 * p.val.2 + 4 = 2 * r + 1 at hp
      change r - (3 * (p.val.2 / 2) + 3) = p.val.1
      omega
    · have hp := p.property
      change 2 * p.val.1 + 3 * p.val.2 + 4 = 2 * r + 1 at hp
      change 2 * (p.val.2 / 2) + 1 = p.val.2
      omega
  right_inv i := by
    apply Fin.ext
    change (2 * i.val + 1) / 2 = i.val
    omega

theorem hilbertCoeff_counts_monomials (d : ℕ) :
    Nat.card (CentralMonomials (d + 1)) = hilbertCoeff d := by
  by_cases hd : d % 2 = 0
  · have he : d = 2 * (d / 2) := by omega
    conv_lhs => rw [he]
    conv_rhs => rw [he]
    rw [hilbertEven]
    simpa using Nat.card_congr (evenDegreeMonomialsEquiv (d / 2))
  · let r := d / 2
    have he : d = 2 * r + 1 := by dsimp [r]; omega
    rw [he, hilbertOdd]
    by_cases hr : r = 0
    · rw [hr]
      haveI : IsEmpty (CentralMonomials (2 * 0 + 1 + 1)) := ⟨fun p => by
        have hp := p.property
        change 2 * p.val.1 + 3 * p.val.2 + 4 = 2 * 0 + 1 + 1 at hp
        omega⟩
      simp
    · have he' : 2 * r + 1 + 1 = 2 * (r - 1) + 4 := by omega
      rw [he', card_centralMonomials]
      omega

end HilbertCoefficientCounting

#print axioms hilbertCoeff_counts_monomials

section NilpotentChain

open scoped BigOperators

variable {K V : Type*} [Field K] [AddCommGroup V] [Module K V]

/-- A nilpotent chain with nonzero last vector has independent members,
expressed as the vanishing of the coefficients in a finite relation. -/
theorem nilpotent_chain_coefficients (N : Module.End K V) (x : V) (m : ℕ)
    (hz : (N ^ m) x = 0) (ht : (N ^ (m - 1)) x ≠ 0)
    (c : ℕ → K)
    (hc : (∑ i ∈ Finset.range m, c i • (N ^ i) x) = 0) :
    ∀ j < m, c j = 0 := by
  have vanishes (r : ℕ) (hr : m ≤ r) : (N ^ r) x = 0 := by
    obtain ⟨a, ha⟩ := Nat.exists_eq_add_of_le hr
    rw [ha, Nat.add_comm m a, pow_add]
    change (N ^ a) ((N ^ m) x) = 0
    rw [hz, map_zero]
  intro j
  induction j using Nat.strongRecOn with
  | ind j ih =>
    intro hj
    let a := m - 1 - j
    have he : a + j = m - 1 := by dsimp [a]; omega
    have hh := congrArg (fun v : V => (N ^ a) v) hc
    change (N ^ a) (∑ i ∈ Finset.range m, c i • (N ^ i) x) = _ at hh
    simp only [map_sum, map_smul, map_zero] at hh
    have hsum : (∑ i ∈ Finset.range m, c i • (N ^ a) ((N ^ i) x)) =
        c j • (N ^ (m - 1)) x := by
      rw [Finset.sum_eq_single j]
      · change c j • (N ^ a * N ^ j) x = _
        rw [← pow_add, he]
      · intro i hi hne
        by_cases hij : i < j
        · rw [ih i hij (by omega), zero_smul]
        · change c i • (N ^ a * N ^ i) x = _
          rw [← pow_add, vanishes _ (by dsimp [a]; omega), smul_zero]
      · intro hj'
        exact (hj' (Finset.mem_range.mpr hj)).elim
    rw [hsum] at hh
    exact (smul_eq_zero.mp hh).resolve_right ht

/-- Independence of a full chain for the concrete power-of-two rotation. -/
theorem cyclic_jordan_chain (k : ℕ) :
    ∃ x : Word (2 ^ k), ∀ c : ℕ → ZMod 2,
      (∑ i ∈ Finset.range (2 ^ k), c i •
        ((rotateBy (2 ^ k) 1 + 1) ^ i) x) = 0 →
      ∀ j < 2 ^ k, c j = 0 := by
  classical
  let N := rotateBy (2 ^ k) 1 + 1
  have hN : N ^ (2 ^ k) = 0 := cyclic_shift_nilpotent k
  have ht : ∃ x, (N ^ (2 ^ k - 1)) x ≠ 0 := by
    by_contra! h
    apply cyclic_top_power_ne_zero (2 ^ k) (by positivity)
    apply LinearMap.ext
    intro x
    exact h x
  obtain ⟨x, hx⟩ := ht
  exact ⟨x, fun c hc => nilpotent_chain_coefficients N x (2 ^ k)
    (by rw [hN, LinearMap.zero_apply]) hx c hc⟩

end NilpotentChain

#print axioms cyclic_jordan_chain

section DicksonTransfer

variable {R : Type*} [CommRing R] [CharP R 2]

/-- Six evaluations for the linear action permuting u, v and u+v. -/
def dicksonTransfer (f : R → R → R) (u v : R) : R :=
  f u v + f v u + f u (u + v) + f (u + v) u + f v (u + v) + f (u + v) v

private theorem two_eq_zero : (2 : R) = 0 := by
  exact CharP.cast_eq_zero R 2

private theorem add_self_zero (a : R) : a + a = 0 := by
  rw [← two_mul, two_eq_zero, zero_mul]

theorem dicksonTransfer_swap (f : R → R → R) (u v : R) :
    dicksonTransfer f v u = dicksonTransfer f u v := by
  unfold dicksonTransfer
  rw [add_comm v u]
  abel

theorem dicksonTransfer_shear (f : R → R → R) (u v : R) :
    dicksonTransfer f u (u + v) = dicksonTransfer f u v := by
  have h : u + (u + v) = v := by rw [← add_assoc, add_self_zero, zero_add]
  unfold dicksonTransfer
  rw [h]
  abel

theorem dicksonTransfer_zero_left (f : R → R → R) (v : R) :
    dicksonTransfer f 0 v = 0 := by
  unfold dicksonTransfer
  simp only [zero_add]
  calc
    _ = (f 0 v + f 0 v) + (f v 0 + f v 0) + (f v v + f v v) := by abel
    _ = 0 := by simp only [add_self_zero, add_zero]

theorem dicksonTransfer_zero_right (f : R → R → R) (u : R) :
    dicksonTransfer f u 0 = 0 :=
  (dicksonTransfer_swap f 0 u).trans (dicksonTransfer_zero_left f u)

theorem dicksonTransfer_zero_diagonal (f : R → R → R) (u : R) :
    dicksonTransfer f u u = 0 := by
  have h := dicksonTransfer_shear f u u
  rw [add_self_zero, dicksonTransfer_zero_right] at h
  exact h.symm

theorem dicksonTransfer_uv_sq (u v : R) :
    dicksonTransfer (fun x y => x * y ^ 2) u v = u * v * (u + v) := by
  unfold dicksonTransfer
  calc
    _ = u * v * (u + v) + 2 * (u ^ 3 + v ^ 3 + 2 * u ^ 2 * v + 2 * u * v ^ 2) := by ring
    _ = _ := by rw [two_eq_zero, zero_mul, add_zero]

def dicksonDegreeTwo (u v : R) : R := u ^ 2 + u * v + v ^ 2
def dicksonDegreeThree (u v : R) : R := u * v * (u + v)

theorem dicksonDegreeTwo_swap (u v : R) :
    dicksonDegreeTwo v u = dicksonDegreeTwo u v := by
  unfold dicksonDegreeTwo
  ring

theorem dicksonDegreeTwo_shear (u v : R) :
    dicksonDegreeTwo u (u + v) = dicksonDegreeTwo u v := by
  unfold dicksonDegreeTwo
  calc
    _ = (u ^ 2 + u * v + v ^ 2) + 2 * (u^2 + u*v) := by ring
    _ = _ := by rw [two_eq_zero, zero_mul, add_zero]

theorem dicksonDegreeThree_swap (u v : R) :
    dicksonDegreeThree v u = dicksonDegreeThree u v := by
  unfold dicksonDegreeThree
  ring

theorem dicksonDegreeThree_shear (u v : R) :
    dicksonDegreeThree u (u + v) = dicksonDegreeThree u v := by
  have h : u + (u + v) = v := by rw [← add_assoc, add_self_zero, zero_add]
  unfold dicksonDegreeThree
  rw [h]
  ring

end DicksonTransfer

#print axioms dicksonTransfer_uv_sq

section TransferRank

open scoped BigOperators

variable {G K H : Type*} [Group G] [Fintype G] [Field K] [Fintype H]

def identityBilinear : LinearMap.BilinForm K (G → K) where
  toFun x :=
    { toFun := identityPairing x
      map_add' := by
        intro y z
        simp only [identityPairing, Pi.add_apply, mul_add, Finset.sum_add_distrib]
      map_smul' := by
        intro a y
        simp only [identityPairing, Pi.smul_apply, smul_eq_mul, RingHom.id_apply,
          Finset.mul_sum]
        apply Finset.sum_congr rfl
        intro g _
        ring }
  map_add' := by
    intro x y
    apply LinearMap.ext
    intro z
    change identityPairing (x + y) z = identityPairing x z + identityPairing y z
    simp only [identityPairing, Pi.add_apply, add_mul, Finset.sum_add_distrib]
  map_smul' := by
    intro a x
    apply LinearMap.ext
    intro y
    change identityPairing (a • x) y = a * identityPairing x y
    simp only [identityPairing, Pi.smul_apply, smul_eq_mul, Finset.mul_sum, mul_assoc]

theorem identityBilinear_nondegenerate :
    (identityBilinear : LinearMap.BilinForm K (G → K)).Nondegenerate := by
  apply LinearMap.BilinForm.Nondegenerate.ofSeparatingLeft
  intro x h
  exact identityPairing_nondegenerate x h

def transferLinear (e : H → G ≃ G) : Module.End K (G → K) where
  toFun := transfer e
  map_add' := by
    intro x y
    funext g
    exact Finset.sum_add_distrib
  map_smul' := by
    intro a x
    funext g
    exact (Finset.mul_sum _ _ _).symm

set_option maxHeartbeats 800000 in
/-- Rank duality for the actual transfer on finite group coefficient functions. -/
theorem coefficient_transfer_rank_duality (e : H → G ≃ G) (invIndex : H ≃ H)
    (he : ∀ i g, e i (g⁻¹) = (e i g)⁻¹)
    (hi : ∀ i, e (invIndex i) = (e i).symm)
    (I : Submodule K (G → K)) :
    Module.finrank K ↥(I.map (transferLinear (K := K) e)) +
      Module.finrank K ↥(LinearMap.range (transferLinear (K := K) e) ⊓
        (identityBilinear : LinearMap.BilinForm K (G → K)).orthogonal I) =
        Module.finrank K ↥(LinearMap.range (transferLinear (K := K) e)) := by
  have hadj (x y : G → K) :
      identityBilinear (transferLinear (K := K) e x) y =
        identityBilinear x (transferLinear (K := K) e y) :=
    transfer_selfAdjoint e invIndex he hi x y
  exact rank_image_add_orthogonal_intersection
    (identityBilinear : LinearMap.BilinForm K (G → K))
    (identityBilinear_nondegenerate (G := G) (K := K))
    (transferLinear (K := K) e) hadj I

end TransferRank

#print axioms coefficient_transfer_rank_duality

section CyclicLeibniz

def cyclicDifference (m : ℕ) : Module.End (ZMod 2) (Word m) := rotateBy m 1 + 1

theorem cyclicDifference_product (m : ℕ) (x y : Word m) :
    cyclicDifference m (x * y) =
      cyclicDifference m x * y + x * cyclicDifference m y +
        cyclicDifference m x * cyclicDifference m y := by
  funext i
  let a := x (shiftIndex 1 i)
  let b := x i
  let c := y (shiftIndex 1 i)
  let d := y i
  change a * c + b * d = (a + b) * d + b * (c + d) + (a + b) * (c + d)
  symm
  calc
    _ = a * c + b * d + 2 * (a * d + b * c + b * d) := by ring
    _ = _ := by rw [two_eq_zero, zero_mul, add_zero]

/-- The pointwise product sends ker N^(p+1) times ker N^(q+1)
into ker N^(p+q+1) for the concrete cyclic difference. -/
theorem cyclic_kernel_product {m p q : ℕ} (x y : Word m)
    (hx : (cyclicDifference m ^ (p + 1)) x = 0)
    (hy : (cyclicDifference m ^ (q + 1)) y = 0) :
    (cyclicDifference m ^ (p + q + 1)) (x * y) = 0 :=
  leibniz_kernel_product (cyclicDifference m) (cyclicDifference_product m)
    (p + q) p q x y le_rfl hx hy

end CyclicLeibniz

#print axioms cyclic_kernel_product

end JordanJacobsthal
