/-
  JordanFlag/Audit.lean
  Prints the axiom footprint of every main theorem in JordanFlagRSBent.
  Expected: ONLY standard Lean axioms (propext, Classical.choice, Quot.sound) — ZERO sorryAx,
  ZERO Lean.ofReduceBool (native_decide).
-/

import JordanFlag

#print axioms JordanFlag.Npow_power_of_two_eq_zero
#print axioms JordanFlag.discrete_leibniz_rule
#print axioms JordanFlag.E_ab_strictly_triangular
#print axioms JordanFlag.jordan_unitriangular_injective
#print axioms JordanFlag.equivariant_antidiagonal_zero
#print axioms JordanFlag.mm_bijective_is_bent
#print axioms JordanFlag.jordan_unitriangular_power_of_two_main
#print axioms JordanFlag.lucas_short_orbit_even
#print axioms JordanFlag.delta_eq_count23
#print axioms JordanFlag.hilbert_identity_all_k
#print axioms JordanFlag.jordan_dim_assembly_all_k
#print axioms JordanFlag.jacobsthal_gap_all_k
#print axioms JordanFlag.jordan_exceeds_twice_fixed_slope_iff
#print axioms JordanFlag.dimAJordan_table
#print axioms JordanFlag.dicksonC21_swap
#print axioms JordanFlag.dicksonC21_shear
#print axioms JordanFlag.dicksonC20_swap
#print axioms JordanFlag.dicksonC20_shear
#print axioms JordanFlag.gl2Transfer_vanishes_u0
#print axioms JordanFlag.gl2Transfer_vanishes_v0
#print axioms JordanFlag.gl2Transfer_vanishes_uv
#print axioms JordanFlag.gl2Transfer_uv2_eq_c20
#print axioms JordanFlag.char2_automorphism_e1_and_diffs
