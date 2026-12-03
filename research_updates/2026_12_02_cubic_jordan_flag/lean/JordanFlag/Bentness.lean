/-
  JordanFlag/Bentness.lean
  Formalizes for arbitrary m : Nat:
    - Exhaustive list of all 2^m vectors in Vec m (with Nodup and completeness)
    - Finite pigeonhole: injective lam : Vec m -> Vec m is bijective
    - Inner product vdot, Walsh-Hadamard transform on Maiorana-McFarland functions
    - Character orthogonality sum_{s} (-1)^{a . s} = 2^m if a = 0 else 0
    - Maiorana-McFarland bentness theorem: bijective lam => (W_f(u,v))^2 = (2^m)^2
    - Theorem 3.2(1) for all n = 2^k (k >= 2): every Jordan-flag unitriangular RS map
      gives a bent function, constant on the antidiagonal A, parity + f(0) on D.
  Zero Mathlib dependency, zero sorry, kernel-verified in Lean 4.19.0.
-/

import JordanFlag.Basic

namespace JordanFlag

/-- Signed character (-1)^b as an integer. -/
def sign (b : Bool) : Int := if b then -1 else 1

theorem sign_xor (a b : Bool) : sign (xor a b) = sign a * sign b := by
  cases a <;> cases b <;> rfl

theorem sign_sq (b : Bool) : sign b * sign b = 1 := by
  cases b <;> rfl

/-- Extend a Vec m by prepending a head bit b at index 0. -/
def vcons {m : Nat} (b : Bool) (v : Vec m) : Vec (m + 1) :=
  fun i => if h : i.val = 0 then b else v ⟨i.val - 1, by omega⟩

/-- Tail of a Vec (m + 1). -/
def vtail {m : Nat} (v : Vec (m + 1)) : Vec m :=
  fun i => v ⟨i.val + 1, by omega⟩

theorem vcons_eta {m : Nat} (v : Vec (m + 1)) : vcons (v ⟨0, Nat.zero_lt_succ m⟩) (vtail v) = v := by
  funext i
  simp only [vcons, vtail]
  split
  · rename_i h
    congr 1; exact Fin.ext (Eq.symm h)
  · rename_i h
    congr 1; apply Fin.ext; dsimp only; omega

theorem vcons_inj {m : Nat} {b1 b2 : Bool} {v1 v2 : Vec m}
    (h : vcons b1 v1 = vcons b2 v2) : b1 = b2 ∧ v1 = v2 := by
  constructor
  · have h0 := congrFun h ⟨0, Nat.zero_lt_succ m⟩
    simpa [vcons] using h0
  · funext i
    have hi := congrFun h ⟨i.val + 1, by omega⟩
    simpa [vcons] using hi

/-- Exhaustive duplicate-free list of all 2^m vectors in Vec m. -/
def allVecs : (m : Nat) → List (Vec m)
  | 0 => [vzero]
  | m + 1 => (allVecs m).map (vcons false) ++ (allVecs m).map (vcons true)

theorem allVecs_length (m : Nat) : (allVecs m).length = 2 ^ m := by
  induction m with
  | zero => rfl
  | succ m ih =>
    simp only [allVecs, List.length_append, List.length_map, ih]
    omega

theorem mem_allVecs {m : Nat} (v : Vec m) : v ∈ allVecs m := by
  induction m with
  | zero =>
    have hv : v = vzero := by funext i; exact Fin.elim0 i
    subst hv; simp [allVecs]
  | succ m ih =>
    rw [← vcons_eta v]
    simp only [allVecs, List.mem_append, List.mem_map]
    cases h0 : v ⟨0, Nat.zero_lt_succ m⟩
    · left; exact ⟨vtail v, ih (vtail v), rfl⟩
    · right; exact ⟨vtail v, ih (vtail v), rfl⟩

/-- Duplicate-free predicate on a list. -/
def NoDup {α : Type} : List α → Prop
  | [] => True
  | x :: xs => x ∉ xs ∧ NoDup xs

theorem noDup_map {α β : Type} {f : α → β} (hf : Injective f) :
    ∀ {l : List α}, NoDup l → NoDup (l.map f)
  | [], _ => trivial
  | x :: xs, ⟨hnot, hnd⟩ => by
    refine ⟨?_, noDup_map hf hnd⟩
    intro hmem
    rcases List.mem_map.mp hmem with ⟨y, hy, hyx⟩
    exact hnot (hf hyx ▸ hy)

theorem noDup_append {α : Type} :
    ∀ {l1 l2 : List α}, NoDup l1 → NoDup l2 → (∀ x, x ∈ l1 → x ∉ l2) → NoDup (l1 ++ l2)
  | [], _, _, h2, _ => h2
  | x :: xs, l2, ⟨hx, h1⟩, h2, hdisj => by
    refine ⟨?_, noDup_append h1 h2 (fun y hy => hdisj y (List.mem_cons_of_mem x hy))⟩
    intro hmem
    rcases List.mem_append.mp hmem with h | h
    · exact hx h
    · exact hdisj x (List.mem_cons_self ..) h

theorem allVecs_noDup (m : Nat) : NoDup (allVecs m) := by
  induction m with
  | zero => exact ⟨by simp, trivial⟩
  | succ m ih =>
    simp only [allVecs]
    apply noDup_append
    · exact noDup_map (fun _ _ h => (vcons_inj h).2) ih
    · exact noDup_map (fun _ _ h => (vcons_inj h).2) ih
    · intro x hx1 hx2
      rcases List.mem_map.mp hx1 with ⟨v1, _, rfl⟩
      rcases List.mem_map.mp hx2 with ⟨v2, _, hEq⟩
      exact Bool.noConfusion (vcons_inj hEq).1

/-- Remove one occurrence of an element (classically) to prove finite pigeonhole. -/
noncomputable def eraseFirst {α : Type} (a : α) : List α → List α
  | [] => []
  | x :: xs => open Classical in if x = a then xs else x :: eraseFirst a xs

theorem mem_eraseFirst_of_ne {α : Type} {a b : α} (hab : b ≠ a) :
    ∀ {l : List α}, b ∈ l → b ∈ eraseFirst a l
  | [], h => nomatch h
  | x :: xs, h => by
    unfold eraseFirst
    open Classical in
    by_cases hxa : x = a
    · simp only [hxa, ↓reduceIte]
      rcases List.mem_cons.mp h with rfl | hxs
      · exact False.elim (hab hxa)
      · exact hxs
    · simp only [hxa, ↓reduceIte]
      rcases List.mem_cons.mp h with rfl | hxs
      · exact List.mem_cons_self ..
      · exact List.mem_cons_of_mem x (mem_eraseFirst_of_ne hab hxs)

theorem length_eraseFirst {α : Type} {a : α} :
    ∀ {l : List α}, a ∈ l → (eraseFirst a l).length + 1 = l.length
  | [], h => nomatch h
  | x :: xs, h => by
    unfold eraseFirst
    open Classical in
    by_cases hxa : x = a
    · simp [hxa]
    · simp only [hxa, ↓reduceIte, List.length_cons]
      rcases List.mem_cons.mp h with rfl | hxs
      · exact False.elim (hxa rfl)
      · have ih := length_eraseFirst hxs
        omega

/-- Pigeonhole length bound: a NoDup list l1 whose elements all lie in l2 satisfies l1.length <= l2.length. -/
theorem noDup_length_le {α : Type} :
    ∀ {l1 l2 : List α}, NoDup l1 → (∀ x, x ∈ l1 → x ∈ l2) → l1.length ≤ l2.length
  | [], _, _, _ => Nat.zero_le _
  | x :: xs, l2, ⟨hnot, hnd⟩, hsub => by
    have hx2 : x ∈ l2 := hsub x (List.mem_cons_self ..)
    have hsub' : ∀ y, y ∈ xs → y ∈ eraseFirst x l2 := fun y hy =>
      mem_eraseFirst_of_ne (fun hEq => by rw [hEq] at hy; exact hnot hy) (hsub y (List.mem_cons_of_mem x hy))
    have hle := noDup_length_le hnd hsub'
    have hlen := length_eraseFirst hx2
    simp only [List.length_cons]
    omega

/-- Injective map on Vec m is automatically surjective (hence bijective). -/
theorem injective_surjective_vec {m : Nat} (f : Vec m → Vec m) (hf : Injective f) :
    Surjective f := by
  intro y
  apply Classical.byContradiction
  intro hnot
  have hnotmem : y ∉ (allVecs m).map f := by
    intro hmem
    rcases List.mem_map.mp hmem with ⟨x, _, hfx⟩
    exact hnot ⟨x, hfx⟩
  have hnd : NoDup (y :: (allVecs m).map f) := ⟨hnotmem, noDup_map hf (allVecs_noDup m)⟩
  have hsub : ∀ z, z ∈ y :: (allVecs m).map f → z ∈ allVecs m := fun z _ => mem_allVecs z
  have hle := noDup_length_le hnd hsub
  simp only [List.length_cons, List.length_map] at hle
  omega

/-- Inner product over F_2 on Vec m. -/
def vdot : {m : Nat} → Vec m → Vec m → Bool
  | 0, _, _ => false
  | _ + 1, x, y => xor (x ⟨0, Nat.zero_lt_succ _⟩ && y ⟨0, Nat.zero_lt_succ _⟩) (vdot (vtail x) (vtail y))

/-- Parity (weight mod 2) of a vector in Vec m. -/
def vparity {m : Nat} (x : Vec m) : Bool := vdot vone x

theorem vdot_vcons {m : Nat} (a b : Bool) (x y : Vec m) :
    vdot (vcons a x) (vcons b y) = xor (a && b) (vdot x y) := by
  have ht1 : vtail (vcons a x) = x := by
    funext i; simp [vtail, vcons]
  have ht2 : vtail (vcons b y) = y := by
    funext i; simp [vtail, vcons]
  simp only [vdot, ht1, ht2]
  simp [vcons]

theorem vdot_vxor_left {m : Nat} (x y z : Vec m) : vdot (x ⊕ᵥ y) z = xor (vdot x z) (vdot y z) := by
  induction m with
  | zero => rfl
  | succ m ih =>
    simp only [vdot]
    have htail : vtail (x ⊕ᵥ y) = vtail x ⊕ᵥ vtail y := rfl
    rw [htail, ih]
    simp only [vxor]
    cases x ⟨0, Nat.zero_lt_succ m⟩ <;> cases y ⟨0, Nat.zero_lt_succ m⟩ <;>
    cases z ⟨0, Nat.zero_lt_succ m⟩ <;> cases vdot (vtail x) (vtail z) <;>
    cases vdot (vtail y) (vtail z) <;> rfl

theorem vdot_vxor_right {m : Nat} (x y z : Vec m) : vdot x (y ⊕ᵥ z) = xor (vdot x y) (vdot x z) := by
  induction m with
  | zero => rfl
  | succ m ih =>
    simp only [vdot]
    have htail : vtail (y ⊕ᵥ z) = vtail y ⊕ᵥ vtail z := rfl
    rw [htail, ih]
    simp only [vxor]
    cases x ⟨0, Nat.zero_lt_succ m⟩ <;> cases y ⟨0, Nat.zero_lt_succ m⟩ <;>
    cases z ⟨0, Nat.zero_lt_succ m⟩ <;> cases vdot (vtail x) (vtail y) <;>
    cases vdot (vtail x) (vtail z) <;> rfl

theorem vdot_zero_left {m : Nat} (y : Vec m) : vdot vzero y = false := by
  induction m with
  | zero => rfl
  | succ m ih =>
    simp only [vdot, vzero]
    have htail : vtail (vzero : Vec (m + 1)) = vzero := rfl
    rw [htail, ih]; rfl

/-- Sum of an integer-valued function over a list. -/
def sumList {α : Type} (f : α → Int) : List α → Int
  | [] => 0
  | x :: xs => f x + sumList f xs

theorem sumList_append {α : Type} (f : α → Int) :
    ∀ l1 l2 : List α, sumList f (l1 ++ l2) = sumList f l1 + sumList f l2
  | [], _ => by simp [sumList]
  | x :: xs, l2 => by
    simp only [List.cons_append, sumList, sumList_append f xs l2]
    omega

theorem sumList_map {α β : Type} (g : β → Int) (f : α → β) :
    ∀ l : List α, sumList g (l.map f) = sumList (fun x => g (f x)) l
  | [] => rfl
  | x :: xs => by simp [sumList, sumList_map g f xs]

theorem sumList_add {α : Type} (f g : α → Int) :
    ∀ l : List α, sumList (fun x => f x + g x) l = sumList f l + sumList g l
  | [] => by simp [sumList]
  | x :: xs => by simp only [sumList, sumList_add f g xs]; omega

theorem sumList_const_mul {α : Type} (c : Int) (f : α → Int) :
    ∀ l : List α, sumList (fun x => c * f x) l = c * sumList f l
  | [] => by simp [sumList]
  | x :: xs => by
    simp only [sumList, sumList_const_mul c f xs]
    exact Eq.symm (Int.mul_add c (f x) (sumList f xs))

theorem sumList_zero {α : Type} : ∀ l : List α, sumList (fun _ => (0 : Int)) l = 0
  | [] => rfl
  | _ :: xs => by simp [sumList, sumList_zero xs]

/-- Sum of an integer-valued function over all of Vec m. -/
def sumVec {m : Nat} (F : Vec m → Int) : Int := sumList F (allVecs m)

/-- Character orthogonality on F_2^m: sum_{s} (-1)^{a . s} = 2^m if a = 0 else 0. -/
theorem sumVec_char {m : Nat} (a : Vec m) :
    sumVec (fun s => sign (vdot a s)) = open Classical in if a = vzero then (2 ^ m : Int) else 0 := by
  induction m with
  | zero =>
    have ha : a = vzero := by funext i; exact Fin.elim0 i
    subst ha
    simp [sumVec, allVecs, sumList, vdot, sign]
  | succ m ih =>
    unfold sumVec
    simp only [allVecs, sumList_append, sumList_map]
    have hsplit : ∀ b : Bool,
        sumList (fun s => sign (vdot a (vcons b s))) (allVecs m) =
        sign (a ⟨0, Nat.zero_lt_succ m⟩ && b) * sumVec (fun s => sign (vdot (vtail a) s)) := by
      intro b
      have hpoint : ∀ s : Vec m,
          sign (vdot a (vcons b s)) = sign (a ⟨0, Nat.zero_lt_succ m⟩ && b) * sign (vdot (vtail a) s) := by
        intro s
        conv => lhs; rw [← vcons_eta a]
        rw [vdot_vcons, sign_xor]
      have hlist : ∀ l : List (Vec m),
          sumList (fun s => sign (vdot a (vcons b s))) l =
          sumList (fun s => sign (a ⟨0, Nat.zero_lt_succ m⟩ && b) * sign (vdot (vtail a) s)) l := by
        intro l; induction l with
        | nil => rfl
        | cons x xs ihx => simp only [sumList]; rw [hpoint x, ihx]
      rw [hlist, sumList_const_mul]; rfl
    rw [hsplit false, hsplit true, ih (vtail a)]
    cases ha0 : a ⟨0, Nat.zero_lt_succ m⟩
    · by_cases htail : vtail a = vzero
      · have ha : a = vzero := by
          rw [← vcons_eta a, ha0, htail]
          funext i; simp only [vcons, vzero]; split <;> rfl
        have hpow : (2 : Int) ^ (m + 1) = (2 : Int) ^ m + (2 : Int) ^ m := by
          change (2 : Int) ^ m * 2 = (2 : Int) ^ m + (2 : Int) ^ m
          omega
        rw [if_pos ha, if_pos htail]
        simp [sign, hpow]
      · have hne : a ≠ vzero := fun h => htail (by subst h; rfl)
        simp [hne, htail]
    · have hne : a ≠ vzero := by
        intro h
        have h0 := congrFun h ⟨0, Nat.zero_lt_succ m⟩
        rw [ha0] at h0
        exact Bool.noConfusion h0
      simp [hne, sign]
      split <;> omega

/-- Summing a point indicator over a NoDup list containing y yields g(y). -/
theorem sumList_delta {α : Type} (g : α → Int) (y : α) :
    ∀ l : List α, NoDup l → y ∈ l →
      sumList (fun x => open Classical in if x = y then g x else 0) l = g y
  | [], _, h => nomatch h
  | x :: xs, ⟨hnot, hnd⟩, hmem => by
    simp only [sumList]
    open Classical in
    by_cases hxy : x = y
    · subst hxy
      simp only [↓reduceIte]
      have hrest : ∀ l' : List α, x ∉ l' →
          sumList (fun z => if z = x then g z else 0) l' = 0 := by
        intro l' hni
        induction l' with
        | nil => rfl
        | cons z zs ihz =>
          simp only [sumList]
          have hzx : z ≠ x := fun h => hni (h ▸ List.mem_cons_self ..)
          simp only [hzx, ↓reduceIte, ihz (fun h => hni (List.mem_cons_of_mem z h))]
          omega
      rw [hrest xs hnot]; omega
    · simp only [hxy, ↓reduceIte]
      rcases List.mem_cons.mp hmem with rfl | hxs
      · exact False.elim (hxy rfl)
      · rw [sumList_delta g y xs hnd hxs]; omega

/-- Walsh-Hadamard transform of a Maiorana-McFarland function f(s, s xor t) = lam(t).s xor c(t),
    expressed directly in the bijective coordinates (s, t) with dual frequency (u, v):
      f(s, s xor t) xor u.s xor v.(s xor t) = (lam(t) xor u xor v).s xor c(t) xor v.t. -/
def walshMM {m : Nat} (lam : Vec m → Vec m) (c : Vec m → Bool) (u v : Vec m) : Int :=
  sumVec (fun t =>
    sumVec (fun s =>
      sign (xor (xor (vdot (lam t) s) (c t)) (xor (vdot u s) (vdot v (s ⊕ᵥ t))))))

/-- Maiorana-McFarland Bentness Theorem (general for all m : Nat):
    If lam : Vec m -> Vec m is bijective, then |W_f(u,v)| = 2^m (i.e. W_f(u,v)^2 = (2^m)^2)
    for all u, v in Vec m. -/
theorem mm_bijective_is_bent {m : Nat} (lam : Vec m → Vec m) (c : Vec m → Bool)
    (hinj : Injective lam) (u v : Vec m) :
    walshMM lam c u v * walshMM lam c u v = (2 ^ m : Int) * (2 ^ m : Int) := by
  have hsurj := injective_surjective_vec lam hinj
  obtain ⟨t0, ht0⟩ := hsurj (u ⊕ᵥ v)
  have hinner : ∀ t : Vec m,
      sumVec (fun s => sign (xor (xor (vdot (lam t) s) (c t)) (xor (vdot u s) (vdot v (s ⊕ᵥ t))))) =
      open Classical in if t = t0 then sign (xor (c t) (vdot v t)) * (2 ^ m : Int) else 0 := by
    intro t
    have hfactor : ∀ s : Vec m,
        sign (xor (xor (vdot (lam t) s) (c t)) (xor (vdot u s) (vdot v (s ⊕ᵥ t)))) =
        sign (xor (c t) (vdot v t)) * sign (vdot (lam t ⊕ᵥ (u ⊕ᵥ v)) s) := by
      intro s
      rw [vdot_vxor_right v s t, vdot_vxor_left (lam t) (u ⊕ᵥ v) s, vdot_vxor_left u v s]
      rw [← sign_xor]
      congr 1
      cases vdot (lam t) s <;> cases c t <;> cases vdot u s <;> cases vdot v s <;> cases vdot v t <;> rfl
    have hsum : sumVec (fun s => sign (xor (xor (vdot (lam t) s) (c t)) (xor (vdot u s) (vdot v (s ⊕ᵥ t))))) =
        sign (xor (c t) (vdot v t)) * sumVec (fun s => sign (vdot (lam t ⊕ᵥ (u ⊕ᵥ v)) s)) := by
      unfold sumVec
      have hlist : ∀ l : List (Vec m),
          sumList (fun s => sign (xor (xor (vdot (lam t) s) (c t)) (xor (vdot u s) (vdot v (s ⊕ᵥ t))))) l =
          sumList (fun s => sign (xor (c t) (vdot v t)) * sign (vdot (lam t ⊕ᵥ (u ⊕ᵥ v)) s)) l := by
        intro l; induction l with
        | nil => rfl
        | cons x xs ihx => simp only [sumList]; rw [hfactor x, ihx]
      rw [hlist, sumList_const_mul]
    rw [hsum, sumVec_char]
    open Classical in
    by_cases ht : t = t0
    · subst ht
      have hz : lam t ⊕ᵥ (u ⊕ᵥ v) = vzero := by rw [ht0, vxor_self]
      simp [hz]
    · have hne : lam t ⊕ᵥ (u ⊕ᵥ v) ≠ vzero := by
        intro hz
        have hEq : lam t = u ⊕ᵥ v := (vxor_eq_zero_iff _ _).mp hz
        exact ht (hinj (by rw [hEq, ht0]))
      simp [ht, hne]
  have hwalsh : walshMM lam c u v = sign (xor (c t0) (vdot v t0)) * (2 ^ m : Int) := by
    have hlist : ∀ l : List (Vec m),
        sumList (fun t => sumVec (fun s => sign (xor (xor (vdot (lam t) s) (c t)) (xor (vdot u s) (vdot v (s ⊕ᵥ t)))))) l =
        sumList (fun t => open Classical in if t = t0 then sign (xor (c t) (vdot v t)) * (2 ^ m : Int) else 0) l := by
      intro l; induction l with
      | nil => rfl
      | cons x xs ihx => simp only [sumList]; rw [hinner x, ihx]
    change sumList (fun t => sumVec (fun s => sign (xor (xor (vdot (lam t) s) (c t)) (xor (vdot u s) (vdot v (s ⊕ᵥ t)))))) (allVecs m) = _
    rw [hlist]
    exact sumList_delta (fun t => sign (xor (c t) (vdot v t)) * (2 ^ m : Int)) t0 (allVecs m) (allVecs_noDup m) (mem_allVecs t0)
  rw [hwalsh]
  have hsq : sign (xor (c t0) (vdot v t0)) * sign (xor (c t0) (vdot v t0)) = 1 := sign_sq _
  calc
    (sign (xor (c t0) (vdot v t0)) * (2 ^ m : Int)) * (sign (xor (c t0) (vdot v t0)) * (2 ^ m : Int))
        = (sign (xor (c t0) (vdot v t0)) * sign (xor (c t0) (vdot v t0))) * ((2 ^ m : Int) * (2 ^ m : Int)) := by
          rw [Int.mul_assoc, ← Int.mul_assoc (2 ^ m : Int), Int.mul_comm (2 ^ m : Int), Int.mul_assoc, Int.mul_assoc]
    _ = 1 * ((2 ^ m : Int) * (2 ^ m : Int)) := by rw [hsq]
    _ = (2 ^ m : Int) * (2 ^ m : Int) := Int.one_mul _

/-- Theorem 3.2(1) Complete (for every power of two m = 2^r, n = 2^{r+1}):
    Any rot-equivariant strictly Jordan-flag unitriangular map lam with lam(0) = 1
    produces a BENT function f(s, s xor t) = lam(t).s xor c(t) that is:
      (a) bent: (W_f(u,v))^2 = (2^m)^2 for all u, v;
      (b) constant on the antidiagonal A (t = 1): f(s, s xor 1) = c(1);
      (c) parity + f(0) on the diagonal D (t = 0): f(s, s) = vparity(s) xor c(0). -/
theorem jordan_unitriangular_power_of_two_main (r : Nat)
    (lam : Vec (2 ^ r) → Vec (2 ^ r)) (c : Vec (2 ^ r) → Bool)
    (heq : ∀ t, lam (rot t) = rot (lam t))
    (h0 : lam vzero = vone)
    (hu : IsJordanUnitriangular lam) :
    (∀ u v, walshMM lam c u v * walshMM lam c u v = (2 ^ (2 ^ r) : Int) * (2 ^ (2 ^ r) : Int)) ∧
    (∀ s, xor (vdot (lam vone) s) (c vone) = c vone) ∧
    (∀ s, xor (vdot (lam vzero) s) (c vzero) = xor (vparity s) (c vzero)) := by
  have hm_pos : 0 < 2 ^ r := Nat.pow_pos (by omega)
  have hinj : Injective lam :=
    jordan_unitriangular_injective (Npow_power_of_two_eq_zero r) lam hu
  refine ⟨?_, ?_, ?_⟩
  · intro u v
    exact mm_bijective_is_bent lam c hinj u v
  · intro s
    have h1 : lam vone = vzero := equivariant_antidiagonal_zero hm_pos lam heq hinj h0
    rw [h1, vdot_zero_left, Bool.false_xor]
  · intro s
    rw [h0]; rfl

end JordanFlag
