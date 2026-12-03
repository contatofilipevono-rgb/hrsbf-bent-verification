# Jordan–Jacobsthal formalization

The source follows the corrected mathematical proof on main. This branch is a partial formalization.

| Proof component | Lean declarations |
| --- | --- |
| Concrete cyclic rotation, exact nilpotent length and independent chain | `cyclic_shift_nilpotent`, `cyclic_top_power_ne_zero`, `cyclic_jordan_chain` |
| Bentness from the concrete cyclic kernel flag | `binary_bent_of_cyclicFlag` |
| Fibre rotation, covariance and orbit sums | `fibre_rotation_iff`, `exists_periodic_primitive_iff`, `doubled_orbit_sum` |
| Polarization and the product bound for the Jordan filtration | `polar_linear_mul`, `endomorphism_difference_mul`, `leibniz_kernel_product` |
| Frobenius pairing, transfer and orthogonal rank identity | `identityPairing_nondegenerate`, `transfer_selfAdjoint`, `rank_image_add_orthogonal_intersection` |
| Explicit linear transfer and Dickson identities | `dicksonTransfer_shear`, `dicksonTransfer_zero_left`, `dicksonTransfer_zero_right`, `dicksonTransfer_zero_diagonal`, `dicksonTransfer_uv_sq` |
| Hilbert coefficients and the two low-degree sums | `hilbertCoeff_counts_monomials`, `hilbert_low_sum_mod_six_two`, `hilbert_low_sum_mod_six_four` |
| Filtered dimension comparison and final arithmetic | `equal_layers_of_equal_sum`, `scaled_dimension` |

The remaining work is to construct the full Leibniz–Jordan basis and the lifting parameter space, identify the cubic coefficient map with the transfer on the filtered truncated group algebra, and prove the graded transfer image has exactly the Hilbert ranks above. The dimension theorem still uses the component ranks as hypotheses.

Use Lean 4.35.0 and Mathlib v4.35.0. From this directory run `lake update`, `lake exe cache get`, and `lake build`. The same build and a check for explicit placeholders run in GitHub Actions.
