/-
  JordanFlag/Audit.lean
  Prints the axiom footprint of every main theorem in JordanFlagRSBent.
  Expected: ONLY standard Lean axioms (propext, Classical.choice, Quot.sound) — ZERO sorryAx,
  ZERO Lean.ofReduceBool (native_decide).
-/

import JordanFlag

-- Module 1: Basic.lean
#print axioms JordanFlag.Npow_power_of_two_eq_zero
#print axioms JordanFlag.discrete_leibniz_rule
#print axioms JordanFlag.E_ab_strictly_triangular
#print axioms JordanFlag.jordan_unitriangular_injective
#print axioms JordanFlag.equivariant_antidiagonal_zero

-- Module 2: Bentness.lean
#print axioms JordanFlag.mm_bijective_is_bent
#print axioms JordanFlag.jordan_unitriangular_power_of_two_main

-- Module 3: DimensionFormula.lean
#print axioms JordanFlag.lucas_short_orbit_even
#print axioms JordanFlag.delta_eq_count23
#print axioms JordanFlag.hilbert_identity_all_k
#print axioms JordanFlag.jordan_dim_assembly_all_k
#print axioms JordanFlag.jacobsthal_gap_all_k
#print axioms JordanFlag.jordan_exceeds_twice_fixed_slope_iff
#print axioms JordanFlag.dimAJordan_table

-- Module 4: DicksonTransfer.lean
#print axioms JordanFlag.dicksonC21_swap
#print axioms JordanFlag.dicksonC21_shear
#print axioms JordanFlag.dicksonC20_swap
#print axioms JordanFlag.dicksonC20_shear
#print axioms JordanFlag.gl2Transfer_vanishes_u0
#print axioms JordanFlag.gl2Transfer_vanishes_v0
#print axioms JordanFlag.gl2Transfer_vanishes_uv
#print axioms JordanFlag.gl2Transfer_uv2_eq_c20
#print axioms JordanFlag.char2_automorphism_e1_and_diffs

-- Module 5: F2LinAlg.lean
#print axioms JordanFlag.rank_nullity_card
#print axioms JordanFlag.cardVec_prod
#print axioms JordanFlag.adjoint_im_card_eq
#print axioms JordanFlag.cyclic_coboundary_iff

-- Module 6: LeibnizBasis.lean
#print axioms JordanFlag.lucas_mod2
#print axioms JordanFlag.lucas_binomial_sum_zero
#print axioms JordanFlag.Npow_e0_linear_independent
#print axioms JordanFlag.leibniz_jordan_unitriangular_iff

-- Module 7: DicksonHom.lean
#print axioms JordanFlag.dickson_gl2_f2_card
#print axioms JordanFlag.gl2_transfer_image_card

-- Module 8: FrobeniusSqueeze.lean
#print axioms JordanFlag.allMinReps_length
#print axioms JordanFlag.frobenius_squeeze_alt_Im_card

-- Module 9: RSCoboundary.lean
#print axioms JordanFlag.evalANF3_inj
#print axioms JordanFlag.lamOfANF_inj
#print axioms JordanFlag.mmFunc_pair_inj
#print axioms JordanFlag.mmFunc_rot_inv_iff
#print axioms JordanFlag.rs_coboundary_iff_and_card

-- Module 10: Theorem32.lean (COMPLETE END-TO-END THEOREM 3.2(1) & 3.2(2))
#print axioms JordanFlag.isJordanUnitriangular_lamOfANF_iff
#print axioms JordanFlag.short_orbit_redundant_and_linear_surj
#print axioms JordanFlag.quad_admissible_card
#print axioms JordanFlag.theorem_3_2_complete
