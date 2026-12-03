/-
  JordanFlag/DicksonTransfer.lean
  Formalizes the GL_2(F_2) = S_3 modular invariant algebra over any commutative F_2-algebra
  (ring of characteristic 2):
    - Dickson invariants c_{2,1}(u, v) = u^2 + uv + v^2 and c_{2,0}(u, v) = uv(u + v)
    - GL_2(F_2)-invariance of c_{2,1} and c_{2,0}
    - Transfer operator Tr(f) = sum_{g in GL_2(F_2)} g.f
    - Vanishing of Tr(f) on the three lines u = 0, v = 0, u = v (for EVERY function f)
    - Exact surjectivity witness: Tr(u * v^2) = c_{2,0}
    - Automorphism u_i |-> u_i + e_2 + e_3 in characteristic 2 sends e_1 |-> e_1 + e_2 + e_3
      and preserves all pairwise differences u_i + u_j (Remark 3.8).
  Zero Mathlib dependency, zero sorry, kernel-verified in Lean 4.19.0.
-/

namespace JordanFlag

/-- Minimal commutative ring of characteristic 2 (for universal algebraic identities). -/
class CommRingChar2 (R : Type) where
  zero : R
  one  : R
  add  : R → R → R
  mul  : R → R → R
  add_comm  : ∀ a b : R, add a b = add b a
  add_assoc : ∀ a b c : R, add (add a b) c = add a (add b c)
  add_zero  : ∀ a : R, add a zero = a
  add_self  : ∀ a : R, add a a = zero
  mul_comm  : ∀ a b : R, mul a b = mul b a
  mul_assoc : ∀ a b c : R, mul (mul a b) c = mul a (mul b c)
  mul_one   : ∀ a : R, mul a one = a
  mul_zero  : ∀ a : R, mul a zero = zero
  left_distrib : ∀ a b c : R, mul a (add b c) = add (mul a b) (mul a c)

section Char2Ring

variable {R : Type} [CommRingChar2 R]

local infixl:65 " +₂ " => CommRingChar2.add
local infixl:70 " *₂ " => CommRingChar2.mul
local notation "z₀" => CommRingChar2.zero

theorem zero_add2 (a : R) : (z₀ : R) +₂ a = a := by
  rw [CommRingChar2.add_comm, CommRingChar2.add_zero]

theorem zero_mul2 (a : R) : (z₀ : R) *₂ a = z₀ := by
  rw [CommRingChar2.mul_comm, CommRingChar2.mul_zero]

theorem right_distrib2 (a b c : R) : (a +₂ b) *₂ c = (a *₂ c) +₂ (b *₂ c) := by
  rw [CommRingChar2.mul_comm, CommRingChar2.left_distrib, CommRingChar2.mul_comm c a, CommRingChar2.mul_comm c b]

theorem add2_cancel_right (a b : R) : (a +₂ b) +₂ b = a := by
  rw [CommRingChar2.add_assoc, CommRingChar2.add_self, CommRingChar2.add_zero]

theorem add2_cancel_left (a b : R) : a +₂ (a +₂ b) = b := by
  rw [← CommRingChar2.add_assoc, CommRingChar2.add_self, zero_add2]

theorem sq_add2 (a b : R) : (a +₂ b) *₂ (a +₂ b) = (a *₂ a) +₂ (b *₂ b) := by
  rw [CommRingChar2.left_distrib, right_distrib2, right_distrib2]
  rw [CommRingChar2.mul_comm b a]
  rw [CommRingChar2.add_assoc, ← CommRingChar2.add_assoc (a *₂ b) (a *₂ b)]
  rw [CommRingChar2.add_self, zero_add2]

/-- The 6 elements of GL_2(F_2) acting on pairs (u, v) in R x R. -/
def gl2Transfer (f : R → R → R) (u v : R) : R :=
  f u v +₂ f v u +₂ f u (u +₂ v) +₂ f (u +₂ v) u +₂ f v (u +₂ v) +₂ f (u +₂ v) v

/-- Dickson invariant c_{2,1}(u, v) = u^2 + u*v + v^2. -/
def dicksonC21 (u v : R) : R := (u *₂ u) +₂ (u *₂ v) +₂ (v *₂ v)

/-- Dickson invariant c_{2,0}(u, v) = u*v*(u + v). -/
def dicksonC20 (u v : R) : R := (u *₂ v) *₂ (u +₂ v)

/-- GL_2(F_2)-invariance of c_{2,1} under the two generators (u,v) |-> (v,u) and (u,v) |-> (u, u+v). -/
theorem dicksonC21_swap (u v : R) : dicksonC21 v u = dicksonC21 u v := by
  unfold dicksonC21
  rw [CommRingChar2.mul_comm v u]
  rw [CommRingChar2.add_comm (v *₂ v) (u *₂ v)]
  rw [CommRingChar2.add_assoc (u *₂ v) (v *₂ v) (u *₂ u)]
  rw [CommRingChar2.add_comm (v *₂ v) (u *₂ u)]
  rw [← CommRingChar2.add_assoc (u *₂ v) (u *₂ u) (v *₂ v)]
  rw [CommRingChar2.add_comm (u *₂ v) (u *₂ u)]

theorem dicksonC21_shear (u v : R) : dicksonC21 u (u +₂ v) = dicksonC21 u v := by
  unfold dicksonC21
  rw [CommRingChar2.left_distrib u u v, sq_add2 u v]
  rw [add2_cancel_left (u *₂ u) (u *₂ v)]
  rw [← CommRingChar2.add_assoc (u *₂ v) (u *₂ u) (v *₂ v)]
  rw [CommRingChar2.add_comm (u *₂ v) (u *₂ u)]

/-- GL_2(F_2)-invariance of c_{2,0} under both generators. -/
theorem dicksonC20_swap (u v : R) : dicksonC20 v u = dicksonC20 u v := by
  unfold dicksonC20
  rw [CommRingChar2.mul_comm v u, CommRingChar2.add_comm v u]

theorem dicksonC20_shear (u v : R) : dicksonC20 u (u +₂ v) = dicksonC20 u v := by
  unfold dicksonC20
  rw [add2_cancel_left u v]
  rw [CommRingChar2.mul_assoc, CommRingChar2.mul_comm (u +₂ v) v, ← CommRingChar2.mul_assoc]

/-- Helper: rearranging sums of 6 elements in an Abelian group of exponent 2. -/
theorem pair_cancel6 (a b c : R) :
    (a +₂ b +₂ a +₂ b +₂ c +₂ c) = z₀ := by
  rw [CommRingChar2.add_assoc (a +₂ b +₂ a +₂ b) c c, CommRingChar2.add_self, CommRingChar2.add_zero]
  rw [CommRingChar2.add_assoc (a +₂ b) a b]
  rw [CommRingChar2.add_comm a b]
  exact CommRingChar2.add_self (b +₂ a)

/-- Proposition 3.7 Step 2: Tr(f) vanishes identically on the line u = 0 for EVERY f. -/
theorem gl2Transfer_vanishes_u0 (f : R → R → R) (v : R) :
    gl2Transfer f z₀ v = z₀ := by
  unfold gl2Transfer
  rw [zero_add2]
  exact pair_cancel6 (f z₀ v) (f v z₀) (f v v)

/-- Proposition 3.7 Step 2: Tr(f) vanishes identically on the line v = 0 for EVERY f. -/
theorem gl2Transfer_vanishes_v0 (f : R → R → R) (u : R) :
    gl2Transfer f u z₀ = z₀ := by
  unfold gl2Transfer
  rw [CommRingChar2.add_zero]
  -- terms: f u 0, f 0 u, f u u, f u u, f 0 u, f u 0
  have h1 : f u z₀ +₂ f z₀ u +₂ f u u +₂ f u u = f u z₀ +₂ f z₀ u := by
    rw [CommRingChar2.add_assoc (f u z₀ +₂ f z₀ u) (f u u) (f u u), CommRingChar2.add_self, CommRingChar2.add_zero]
  rw [h1]
  rw [CommRingChar2.add_assoc (f u z₀) (f z₀ u) (f z₀ u)]
  rw [CommRingChar2.add_self, CommRingChar2.add_zero, CommRingChar2.add_self]

/-- Proposition 3.7 Step 2: Tr(f) vanishes identically on the line u = v for EVERY f. -/
theorem gl2Transfer_vanishes_uv (f : R → R → R) (u : R) :
    gl2Transfer f u u = z₀ := by
  unfold gl2Transfer
  rw [CommRingChar2.add_self]
  -- terms: f u u, f u u, f u 0, f 0 u, f u 0, f 0 u
  rw [CommRingChar2.add_self, zero_add2]
  have h4 : f u z₀ +₂ f z₀ u +₂ f u z₀ +₂ f z₀ u = z₀ := by
    rw [CommRingChar2.add_assoc (f u z₀) (f z₀ u) (f u z₀)]
    rw [CommRingChar2.add_comm (f z₀ u) (f u z₀)]
    rw [← CommRingChar2.add_assoc (f u z₀) (f u z₀) (f z₀ u)]
    rw [CommRingChar2.add_self, zero_add2, CommRingChar2.add_self]
  exact h4

/-- Proposition 3.7 Step 2: Explicit surjectivity witness Tr(u * v^2) = c_{2,0}(u, v). -/
theorem gl2Transfer_uv2_eq_c20 (u v : R) :
    gl2Transfer (fun a b => a *₂ (b *₂ b)) u v = dicksonC20 u v := by
  unfold gl2Transfer dicksonC20
  dsimp only
  rw [sq_add2 u v]
  rw [CommRingChar2.left_distrib u (u *₂ u) (v *₂ v)]
  rw [right_distrib2 u v (u *₂ u)]
  rw [CommRingChar2.left_distrib v (u *₂ u) (v *₂ v)]
  rw [right_distrib2 u v (v *₂ v)]
  have h1234 :
      (u *₂ (v *₂ v)) +₂ (v *₂ (u *₂ u)) +₂ ((u *₂ (u *₂ u)) +₂ (u *₂ (v *₂ v))) +₂ ((u *₂ (u *₂ u)) +₂ (v *₂ (u *₂ u))) = z₀ := by
    let A := u *₂ (v *₂ v)
    let B := v *₂ (u *₂ u)
    let C := u *₂ (u *₂ u)
    change (A +₂ B) +₂ (C +₂ A) +₂ (C +₂ B) = z₀
    have hCA : (A +₂ B) +₂ (C +₂ A) = B +₂ C := by
      rw [CommRingChar2.add_comm C A, ← CommRingChar2.add_assoc (A +₂ B) A C]
      rw [CommRingChar2.add_comm A B, add2_cancel_right B A]
    rw [hCA, CommRingChar2.add_comm C B, CommRingChar2.add_self]
  rw [h1234, zero_add2]
  -- Now left with (v*u^2 + v^3) + (u*v^2 + v^3) = v*u^2 + u*v^2 = u*v*(u+v)!
  have h56 :
      ((v *₂ (u *₂ u)) +₂ (v *₂ (v *₂ v))) +₂ ((u *₂ (v *₂ v)) +₂ (v *₂ (v *₂ v))) =
      (v *₂ (u *₂ u)) +₂ (u *₂ (v *₂ v)) := by
    let X := v *₂ (u *₂ u)
    let Y := v *₂ (v *₂ v)
    let Z := u *₂ (v *₂ v)
    change (X +₂ Y) +₂ (Z +₂ Y) = X +₂ Z
    rw [CommRingChar2.add_comm Z Y, ← CommRingChar2.add_assoc (X +₂ Y) Y Z]
    rw [add2_cancel_right X Y]
  rw [h56]
  rw [CommRingChar2.left_distrib (u *₂ v) u v]
  have hA : (u *₂ v) *₂ u = v *₂ (u *₂ u) := by
    rw [CommRingChar2.mul_comm u v, CommRingChar2.mul_assoc]
  have hB : (u *₂ v) *₂ v = u *₂ (v *₂ v) := by
    rw [CommRingChar2.mul_assoc]
  rw [hA, hB]

/-- Remark 3.8: In any commutative ring of characteristic 2, the substitution
    u_i' = u_i + (e2 + e3) preserves all pairwise differences u_i + u_j and maps
    e1 = u1 + u2 + u3 to e1 + e2 + e3. -/
theorem char2_automorphism_e1_and_diffs (u1 u2 u3 : R) :
    let e1 := u1 +₂ u2 +₂ u3
    let e2 := (u1 *₂ u2) +₂ (u1 *₂ u3) +₂ (u2 *₂ u3)
    let e3 := (u1 *₂ u2) *₂ u3
    let s := e2 +₂ e3
    let u1' := u1 +₂ s
    let u2' := u2 +₂ s
    let u3' := u3 +₂ s
    (u1' +₂ u2' = u1 +₂ u2) ∧
    (u1' +₂ u3' = u1 +₂ u3) ∧
    (u2' +₂ u3' = u2 +₂ u3) ∧
    (u1' +₂ u2' +₂ u3' = e1 +₂ e2 +₂ e3) := by
  intro e1 e2 e3 s u1' u2' u3'
  have hdiff : ∀ a b : R, (a +₂ s) +₂ (b +₂ s) = a +₂ b := by
    intro a b
    rw [CommRingChar2.add_comm b s, ← CommRingChar2.add_assoc (a +₂ s) s b, add2_cancel_right]
  refine ⟨hdiff u1 u2, hdiff u1 u3, hdiff u2 u3, ?_⟩
  change ((u1 +₂ s) +₂ (u2 +₂ s)) +₂ (u3 +₂ s) = (u1 +₂ u2 +₂ u3) +₂ e2 +₂ e3
  rw [hdiff u1 u2, ← CommRingChar2.add_assoc (u1 +₂ u2) u3 s]
  dsimp [s]
  rw [← CommRingChar2.add_assoc]

end Char2Ring

end JordanFlag
