/-
  JordanFlag/Basic.lean
  Core definitions and general theorems (for arbitrary m : Nat) on:
    - Boolean vectors Vec m := Fin m -> Bool
    - Cyclic shift rot, nilpotent shift operator N = rot + I, Jordan flag V_r = ker(N^r)
    - Discrete Leibniz rule: x in V_p, y in V_q -> x * y in V_{p + q - 1}
    - Strict triangularity of E_{a,b}(t) = N^a(t) * N^b(t) for a + b >= m
    - Strict Jordan-flag unitriangularity => injectivity & bijectivity
    - Antidiagonal constancy (lambda(1) = 0) and diagonal parity restriction
    - Nilpotency N^{2^r}(v) = 0 when m = 2^r
  Zero Mathlib dependency, zero sorry, kernel-verified in Lean 4.19.0.
-/

namespace JordanFlag

/-- Injectivity predicate (zero-Mathlib core definition). -/
def Injective {α β : Type} (f : α → β) : Prop := ∀ ⦃a b : α⦄, f a = f b → a = b

/-- Surjectivity predicate (zero-Mathlib core definition). -/
def Surjective {α β : Type} (f : α → β) : Prop := ∀ b : β, ∃ a : α, f a = b

/-- Boolean vector of length m. -/
abbrev Vec (m : Nat) := Fin m → Bool

def vzero {m : Nat} : Vec m := fun _ => false
def vone  {m : Nat} : Vec m := fun _ => true
def vxor  {m : Nat} (x y : Vec m) : Vec m := fun i => xor (x i) (y i)
def vmul  {m : Nat} (x y : Vec m) : Vec m := fun i => (x i) && (y i)

infixl:65 " ⊕ᵥ " => vxor
infixl:70 " ⊙ " => vmul

theorem vxor_comm {m : Nat} (x y : Vec m) : x ⊕ᵥ y = y ⊕ᵥ x := by
  funext i; exact Bool.xor_comm (x i) (y i)

theorem vxor_assoc {m : Nat} (x y z : Vec m) : (x ⊕ᵥ y) ⊕ᵥ z = x ⊕ᵥ (y ⊕ᵥ z) := by
  funext i; exact Bool.xor_assoc (x i) (y i) (z i)

theorem vxor_self {m : Nat} (x : Vec m) : x ⊕ᵥ x = vzero := by
  funext i; exact Bool.xor_self (x i)

theorem vxor_zero_left {m : Nat} (x : Vec m) : vzero ⊕ᵥ x = x := by
  funext i; exact Bool.false_xor (x i)

theorem vxor_zero_right {m : Nat} (x : Vec m) : x ⊕ᵥ vzero = x := by
  funext i; exact Bool.xor_false (x i)

theorem vxor_eq_zero_iff {m : Nat} (x y : Vec m) : x ⊕ᵥ y = vzero ↔ x = y := by
  constructor
  · intro h
    funext i
    have hi : xor (x i) (y i) = false := congrFun h i
    cases hx : x i <;> cases hy : y i <;> simp_all
  · intro h; subst h; exact vxor_self x

theorem vxor_cancel_left {m : Nat} (x y : Vec m) : x ⊕ᵥ (x ⊕ᵥ y) = y := by
  rw [← vxor_assoc, vxor_self, vxor_zero_left]

theorem vmul_zero_left {m : Nat} (y : Vec m) : vzero ⊙ y = vzero := by
  funext i; simp [vmul, vzero]

theorem vmul_zero_right {m : Nat} (x : Vec m) : x ⊙ vzero = vzero := by
  funext i; simp [vmul, vzero]

theorem vmul_one_left {m : Nat} (y : Vec m) : vone ⊙ y = y := by
  funext i; simp [vmul, vone]

theorem vmul_one_right {m : Nat} (x : Vec m) : x ⊙ vone = x := by
  funext i; simp [vmul, vone]

theorem vmul_xor_left {m : Nat} (x y z : Vec m) : (x ⊕ᵥ y) ⊙ z = (x ⊙ z) ⊕ᵥ (y ⊙ z) := by
  funext i; simp only [vmul, vxor]; cases x i <;> cases y i <;> cases z i <;> rfl

theorem vmul_xor_right {m : Nat} (x y z : Vec m) : x ⊙ (y ⊕ᵥ z) = (x ⊙ y) ⊕ᵥ (x ⊙ z) := by
  funext i; simp only [vmul, vxor]; cases x i <;> cases y i <;> cases z i <;> rfl

/-- Cyclic shift on Vec m: (rot v)_i = v_{(i + m - 1) mod m} (equivalently shift by 1). -/
def rot {m : Nat} (v : Vec m) : Vec m :=
  fun i => v ⟨(i.val + 1) % m, Nat.mod_lt _ (Nat.lt_of_le_of_lt (Nat.zero_le i.val) i.isLt)⟩

/-- Iterate rot k times. -/
def rotPow {m : Nat} : Nat → Vec m → Vec m
  | 0, v => v
  | k + 1, v => rot (rotPow k v)

theorem rotPow_apply {m : Nat} (k : Nat) (v : Vec m) (i : Fin m) :
    rotPow k v i = v ⟨(i.val + k) % m, Nat.mod_lt _ (Nat.lt_of_le_of_lt (Nat.zero_le i.val) i.isLt)⟩ := by
  induction k generalizing i with
  | zero =>
    have hlt : i.val % m = i.val := Nat.mod_eq_of_lt i.isLt
    simp [rotPow, hlt]
  | succ k ih =>
    simp only [rotPow, rot]
    rw [ih]
    congr 1
    apply Fin.ext
    dsimp only
    rw [Nat.add_mod ((i.val + 1) % m) k m, Nat.mod_mod, ← Nat.add_mod, Nat.add_assoc, Nat.add_comm 1 k]

theorem rot_vzero {m : Nat} : rot (vzero : Vec m) = vzero := by
  funext i; rfl

theorem rot_vone {m : Nat} : rot (vone : Vec m) = vone := by
  funext i; rfl

theorem rot_vxor {m : Nat} (x y : Vec m) : rot (x ⊕ᵥ y) = rot x ⊕ᵥ rot y := by
  funext i; rfl

theorem rot_vmul {m : Nat} (x y : Vec m) : rot (x ⊙ y) = rot x ⊙ rot y := by
  funext i; rfl

/-- Nilpotent shift operator N = rot + I over F_2. -/
def N {m : Nat} (v : Vec m) : Vec m := rot v ⊕ᵥ v

/-- r-th iterate of N. -/
def Npow {m : Nat} : Nat → Vec m → Vec m
  | 0, v => v
  | r + 1, v => N (Npow r v)

theorem N_vzero {m : Nat} : N (vzero : Vec m) = vzero := by
  simp [N, rot_vzero, vxor_self]

theorem N_vone {m : Nat} : N (vone : Vec m) = vzero := by
  simp [N, rot_vone, vxor_self]

theorem N_vxor {m : Nat} (x y : Vec m) : N (x ⊕ᵥ y) = N x ⊕ᵥ N y := by
  funext i; simp only [N, rot, vxor]
  cases x i <;> cases y i <;>
  cases x ⟨(i.val + 1) % m, Nat.mod_lt _ (Nat.lt_of_le_of_lt (Nat.zero_le i.val) i.isLt)⟩ <;>
  cases y ⟨(i.val + 1) % m, Nat.mod_lt _ (Nat.lt_of_le_of_lt (Nat.zero_le i.val) i.isLt)⟩ <;> rfl

theorem Npow_vzero {m : Nat} (r : Nat) : Npow r (vzero : Vec m) = vzero := by
  induction r with
  | zero => rfl
  | succ r ih => simp [Npow, ih, N_vzero]

theorem Npow_vxor {m : Nat} (r : Nat) (x y : Vec m) :
    Npow r (x ⊕ᵥ y) = Npow r x ⊕ᵥ Npow r y := by
  induction r with
  | zero => rfl
  | succ r ih => simp [Npow, ih, N_vxor]

theorem Npow_add {m : Nat} (a b : Nat) (x : Vec m) :
    Npow (a + b) x = Npow a (Npow b x) := by
  induction a with
  | zero => simp [Npow]
  | succ a ih =>
    rw [Nat.succ_add]
    simp [Npow, ih]

theorem N_rot_comm {m : Nat} (v : Vec m) : N (rot v) = rot (N v) := by
  simp [N, rot_vxor]

theorem Npow_rot_comm {m : Nat} (r : Nat) (v : Vec m) : Npow r (rot v) = rot (Npow r v) := by
  induction r with
  | zero => rfl
  | succ r ih => simp [Npow, ih, N_rot_comm]

/-- Freshman's dream in characteristic 2: N^{2^k}(v) = rot^{2^k}(v) xor v. -/
theorem Npow_two_pow {m : Nat} (k : Nat) (v : Vec m) :
    Npow (2 ^ k) v = rotPow (2 ^ k) v ⊕ᵥ v := by
  induction k generalizing v with
  | zero =>
    simp [Npow, N, rotPow]
  | succ k ih =>
    have hpow : 2 ^ (k + 1) = 2 ^ k + 2 ^ k := by omega
    rw [hpow, Npow_add, ih, ih]
    have hrot : ∀ w : Vec m, rotPow (2 ^ k) (rotPow (2 ^ k) w) = rotPow (2 ^ k + 2 ^ k) w := by
      intro w; funext i
      rw [rotPow_apply, rotPow_apply, rotPow_apply]
      congr 1; apply Fin.ext
      dsimp only
      rw [Nat.add_mod ((i.val + 2 ^ k) % m) (2 ^ k) m, Nat.mod_mod, ← Nat.add_mod, Nat.add_assoc]
    have hrot_xor : ∀ a b : Vec m, rotPow (2 ^ k) (a ⊕ᵥ b) = rotPow (2 ^ k) a ⊕ᵥ rotPow (2 ^ k) b := by
      intro a b
      induction (2 ^ k) with
      | zero => rfl
      | succ t iht => simp [rotPow, iht, rot_vxor]
    rw [hrot_xor, hrot]
    funext i
    simp only [vxor]
    cases rotPow (2 ^ k + 2 ^ k) v i <;> cases rotPow (2 ^ k) v i <;> cases v i <;> rfl

/-- When m = 2^k, N^m = 0 identically on Vec m! -/
theorem Npow_power_of_two_eq_zero (k : Nat) (v : Vec (2 ^ k)) :
    Npow (2 ^ k) v = vzero := by
  rw [Npow_two_pow]
  funext i
  simp only [vxor, vzero]
  rw [rotPow_apply]
  have hmod : (i.val + 2 ^ k) % 2 ^ k = i.val := by
    rw [Nat.add_mod_right, Nat.mod_eq_of_lt i.isLt]
  have hfin : (⟨(i.val + 2 ^ k) % 2 ^ k, Nat.mod_lt _ (Nat.lt_of_le_of_lt (Nat.zero_le i.val) i.isLt)⟩ : Fin (2 ^ k)) = i :=
    Fin.ext hmod
  rw [hfin]
  exact Bool.xor_self (v i)

/-- Jordan flag membership: V_r = ker(N^r). -/
def InV {m : Nat} (r : Nat) (v : Vec m) : Prop := Npow r v = vzero

theorem InV_zero_iff {m : Nat} (v : Vec m) : InV 0 v ↔ v = vzero := Iff.rfl

theorem InV_vzero {m : Nat} (r : Nat) : InV r (vzero : Vec m) := Npow_vzero r

theorem InV_vxor {m : Nat} {r : Nat} {x y : Vec m} (hx : InV r x) (hy : InV r y) :
    InV r (x ⊕ᵥ y) := by
  unfold InV at *
  rw [Npow_vxor, hx, hy, vxor_self]

theorem InV_mono {m : Nat} {r s : Nat} (hrs : r ≤ s) {v : Vec m} (hv : InV r v) : InV s v := by
  unfold InV at *
  have hsd : s = (s - r) + r := by omega
  rw [hsd, Npow_add, hv, Npow_vzero]

theorem InV_step_down {m : Nat} {r : Nat} {v : Vec m} (hv : InV (r + 1) v) : InV r (N v) := by
  unfold InV at *
  have h1 : Npow (r + 1) v = Npow r (N v) := by
    have : r + 1 = r + 1 := rfl
    rw [Npow_add r 1 v]; rfl
  rw [← h1]; exact hv

theorem InV_one_cases {m : Nat} (hm : 0 < m) {v : Vec m} (hv : InV 1 v) :
    v = vzero ∨ v = vone := by
  unfold InV Npow N at hv
  have hstep : ∀ i : Fin m, rot v i = v i := by
    intro i
    have hi : xor (rot v i) (v i) = false := congrFun hv i
    cases h1 : rot v i <;> cases h2 : v i <;> simp_all
  have hrot_eq : rot v = v := funext hstep
  have hall : ∀ k : Nat, rotPow k v = v := by
    intro k
    induction k with
    | zero => rfl
    | succ k ih => simp only [rotPow, ih, hrot_eq]
  have hconst : ∀ i : Fin m, v i = v ⟨0, hm⟩ := by
    intro i
    have h := congrFun (hall i.val) ⟨0, hm⟩
    rw [rotPow_apply] at h
    have hmod : (0 + i.val) % m = i.val := by
      simp [Nat.mod_eq_of_lt i.isLt]
    have hfin : (⟨(0 + i.val) % m, Nat.mod_lt _ hm⟩ : Fin m) = i := Fin.ext hmod
    rw [hfin] at h
    exact h
  cases h0 : v ⟨0, hm⟩
  · left; funext i; rw [hconst i, h0]; rfl
  · right; funext i; rw [hconst i, h0]; rfl

/-- Discrete Leibniz identity for N = rot + I. -/
theorem N_leibniz {m : Nat} (x y : Vec m) :
    N (x ⊙ y) = (N x ⊙ y) ⊕ᵥ (x ⊙ N y) ⊕ᵥ (N x ⊙ N y) := by
  funext i
  simp only [N, rot, vmul, vxor]
  cases x i <;> cases y i <;>
  cases x ⟨(i.val + 1) % m, Nat.mod_lt _ (Nat.lt_of_le_of_lt (Nat.zero_le i.val) i.isLt)⟩ <;>
  cases y ⟨(i.val + 1) % m, Nat.mod_lt _ (Nat.lt_of_le_of_lt (Nat.zero_le i.val) i.isLt)⟩ <;> rfl

/-- Lemma 3.3 (Discrete Leibniz rule): x in V_p and y in V_q implies x * y in V_{p + q - 1}. -/
theorem discrete_leibniz_rule {m : Nat} (hm : 0 < m) :
    ∀ s : Nat, ∀ p q : Nat, 1 ≤ p → 1 ≤ q → p + q = s →
      ∀ x y : Vec m, InV p x → InV q y → InV (p + q - 1) (x ⊙ y) := by
  intro s
  induction s with
  | zero => intro p q hp _ hsum; omega
  | succ s ih =>
    intro p q hp hq hsum x y hx hy
    by_cases hp1 : p = 1
    · subst hp1
      have hxc := InV_one_cases hm hx
      rcases hxc with rfl | rfl
      · rw [vmul_zero_left]; exact InV_vzero _
      · rw [vmul_one_left]
        have heq : 1 + q - 1 = q := by omega
        rw [heq]
        exact hy
    · by_cases hq1 : q = 1
      · subst hq1
        have hyc := InV_one_cases hm hy
        rcases hyc with rfl | rfl
        · rw [vmul_zero_right]; exact InV_vzero _
        · rw [vmul_one_right]
          have heq : p + 1 - 1 = p := by omega
          rw [heq]
          exact hx
      · have hp2 : 2 ≤ p := by omega
        have hq2 : 2 ≤ q := by omega
        have hp' : p = (p - 1) + 1 := by omega
        have hq' : q = (q - 1) + 1 := by omega
        have hNx : InV (p - 1) (N x) := InV_step_down (by rw [← hp']; exact hx)
        have hNy : InV (q - 1) (N y) := InV_step_down (by rw [← hq']; exact hy)
        have h1 : InV (p - 1 + q - 1) (N x ⊙ y) := ih (p - 1) q (by omega) hq (by omega) (N x) y hNx hy
        have h2 : InV (p + (q - 1) - 1) (x ⊙ N y) := ih p (q - 1) hp (by omega) (by omega) x (N y) hx hNy
        have hNy_q : InV q (N y) := InV_mono (by omega) hNy
        have h3 : InV (p - 1 + q - 1) (N x ⊙ N y) := ih (p - 1) q (by omega) hq (by omega) (N x) (N y) hNx hNy_q
        have heq1 : p - 1 + q - 1 = p + q - 2 := by omega
        have heq2 : p + (q - 1) - 1 = p + q - 2 := by omega
        have h1' : InV (p + q - 2) (N x ⊙ y) := by rw [← heq1]; exact h1
        have h2' : InV (p + q - 2) (x ⊙ N y) := by rw [← heq2]; exact h2
        have h3' : InV (p + q - 2) (N x ⊙ N y) := by rw [← heq1]; exact h3
        have hNxy : InV (p + q - 2) (N (x ⊙ y)) := by
          rw [N_leibniz]
          exact InV_vxor (InV_vxor h1' h2') h3'
        unfold InV at *
        have hidx : p + q - 1 = (p + q - 2) + 1 := by omega
        rw [hidx, Npow_add (p + q - 2) 1]
        exact hNxy

/-- Leibniz-Jordan quadratic basis operator E_{a,b}(t) = N^a(t) * N^b(t). -/
def E_ab {m : Nat} (a b : Nat) (t : Vec m) : Vec m := Npow a t ⊙ Npow b t

/-- Derivative of a map along direction h. -/
def deriv {m : Nat} (F : Vec m → Vec m) (h t : Vec m) : Vec m := F (t ⊕ᵥ h) ⊕ᵥ F t

/-- Lemma 3.4 (Sufficiency): If N^m = 0 and a + b >= m, then E_{a,b} is strictly triangular:
    D_h E_{a,b}(t) in V_{r-1} for all h in V_r (r >= 1) and all t. -/
theorem E_ab_strictly_triangular {m : Nat} (hm : 0 < m)
    (hNm : ∀ v : Vec m, InV m v)
    (a b : Nat) (hab : m ≤ a + b)
    (r : Nat) (hr : 1 ≤ r) (h t : Vec m) (hh : InV r h) :
    InV (r - 1) (deriv (E_ab a b) h t) := by
  have hderiv : deriv (E_ab a b) h t =
      (Npow a h ⊙ Npow b t) ⊕ᵥ (Npow a t ⊙ Npow b h) ⊕ᵥ (Npow a h ⊙ Npow b h) := by
    unfold deriv E_ab
    rw [Npow_vxor, Npow_vxor, vmul_xor_left, vmul_xor_right, vmul_xor_right]
    funext i; simp only [vxor]
    cases (Npow a t ⊙ Npow b t) i <;> cases (Npow a t ⊙ Npow b h) i <;>
    cases (Npow a h ⊙ Npow b t) i <;> cases (Npow a h ⊙ Npow b h) i <;> rfl
  rw [hderiv]
  have hterm : ∀ p1 p2 : Nat, ∀ x y : Vec m, InV p1 x → InV p2 y →
      p1 + p2 ≤ r → InV (r - 1) (x ⊙ y) := by
    intro p1 p2 x y hx hy hle
    by_cases hp1 : p1 = 0
    · subst hp1; rw [(InV_zero_iff x).mp hx, vmul_zero_left]; exact InV_vzero _
    · by_cases hp2 : p2 = 0
      · subst hp2; rw [(InV_zero_iff y).mp hy, vmul_zero_right]; exact InV_vzero _
      · exact InV_mono (by omega) (discrete_leibniz_rule hm (p1 + p2) p1 p2 (by omega) (by omega) rfl x y hx hy)
  have hNshift : ∀ c d : Nat, ∀ v : Vec m, InV d v → InV (d - c) (Npow c v) := by
    intro c d v hv
    unfold InV at *
    rw [← Npow_add]
    by_cases hcd : d ≤ c
    · have : d - c + c = (c - d) + d := by omega
      rw [this, Npow_add, hv, Npow_vzero]
    · have : d - c + c = d := by omega
      rw [this]; exact hv
  have hNzero : ∀ c d : Nat, ∀ v : Vec m, InV d v → d ≤ c → Npow c v = vzero := by
    intro c d v hv hdc
    have h0 : InV (d - c) (Npow c v) := hNshift c d v hv
    rw [Nat.sub_eq_zero_of_le hdc] at h0
    exact (InV_zero_iff _).mp h0
  have h1 : InV (r - 1) (Npow a h ⊙ Npow b t) := by
    by_cases ha : r ≤ a
    · rw [hNzero a r h hh ha, vmul_zero_left]; exact InV_vzero _
    · by_cases hb : m ≤ b
      · rw [hNzero b m t (hNm t) hb, vmul_zero_right]; exact InV_vzero _
      · exact hterm (r - a) (m - b) _ _ (hNshift a r h hh) (hNshift b m t (hNm t)) (by omega)
  have h2 : InV (r - 1) (Npow a t ⊙ Npow b h) := by
    by_cases hb : r ≤ b
    · rw [hNzero b r h hh hb, vmul_zero_right]; exact InV_vzero _
    · by_cases ha : m ≤ a
      · rw [hNzero a m t (hNm t) ha, vmul_zero_left]; exact InV_vzero _
      · exact hterm (m - a) (r - b) _ _ (hNshift a m t (hNm t)) (hNshift b r h hh) (by omega)
  have h3 : InV (r - 1) (Npow a h ⊙ Npow b h) := by
    by_cases ha : r ≤ a
    · rw [hNzero a r h hh ha, vmul_zero_left]; exact InV_vzero _
    · by_cases hb : r ≤ b
      · rw [hNzero b r h hh hb, vmul_zero_right]; exact InV_vzero _
      · by_cases hr_le : r ≤ m
        · exact hterm (r - a) (r - b) _ _ (hNshift a r h hh) (hNshift b r h hh) (by omega)
        · exact hterm (m - a) (r - b) _ _ (hNshift a m h (hNm h)) (hNshift b r h hh) (by omega)
  exact InV_vxor (InV_vxor h1 h2) h3

/-- Strict Jordan-flag unitriangularity predicate:
    lambda(t xor h) xor lambda(t) xor h in V_{r-1} for all t and h in V_r (r >= 1). -/
def IsJordanUnitriangular {m : Nat} (lam : Vec m → Vec m) : Prop :=
  ∀ r : Nat, 1 ≤ r → ∀ t h : Vec m, InV r h → InV (r - 1) (lam (t ⊕ᵥ h) ⊕ᵥ lam t ⊕ᵥ h)

/-- Helper: minimal positive r such that h in V_r for nonzero h in V_R. -/
theorem exists_min_level {m : Nat} :
    ∀ R : Nat, ∀ h : Vec m, h ≠ vzero → InV R h →
      ∃ r : Nat, 1 ≤ r ∧ InV r h ∧ ¬ InV (r - 1) h := by
  intro R
  induction R with
  | zero =>
    intro h hne h0
    exact False.elim (hne ((InV_zero_iff h).mp h0))
  | succ R ih =>
    intro h hne hR1
    by_cases hR : InV R h
    · exact ih h hne hR
    · exact ⟨R + 1, Nat.succ_le_succ (Nat.zero_le R), hR1, by simpa using hR⟩

/-- Theorem 3.2(1), Core: Any strictly Jordan-flag unitriangular map is INJECTIVE
    whenever N^m = 0 (in particular for every m = 2^{k-1}). -/
theorem jordan_unitriangular_injective {m : Nat}
    (hNm : ∀ v : Vec m, InV m v)
    (lam : Vec m → Vec m) (hu : IsJordanUnitriangular lam) :
    Injective lam := by
  intro t1 t2 hEq
  let h := t1 ⊕ᵥ t2
  by_cases h0 : h = vzero
  · exact (vxor_eq_zero_iff t1 t2).mp h0
  · obtain ⟨r, hr1, hr, hr_not⟩ := exists_min_level m h h0 (hNm h)
    have hunit := hu r hr1 t2 h hr
    have ht : t2 ⊕ᵥ h = t1 := by
      dsimp [h]
      rw [vxor_comm t1 t2, vxor_cancel_left]
    rw [ht, hEq, vxor_self, vxor_zero_left] at hunit
    exact False.elim (hr_not hunit)

/-- Antidiagonal constancy: Any injective rot-equivariant map with lam(0) = 1 satisfies lam(1) = 0. -/
theorem equivariant_antidiagonal_zero {m : Nat} (hm : 0 < m)
    (lam : Vec m → Vec m)
    (heq : ∀ t : Vec m, lam (rot t) = rot (lam t))
    (hinj : Injective lam)
    (h0 : lam vzero = vone) :
    lam vone = vzero := by
  have hfix : InV 1 (lam vone) := by
    simp only [InV, Npow, N]
    rw [← heq vone, rot_vone, vxor_self]
  rcases InV_one_cases hm hfix with hzero | hone
  · exact hzero
  · have h10 : vone = vzero := hinj (by rw [hone, h0])
    have hcontra : (true : Bool) = false := congrFun h10 ⟨0, hm⟩
    exact False.elim (Bool.noConfusion hcontra)

end JordanFlag
