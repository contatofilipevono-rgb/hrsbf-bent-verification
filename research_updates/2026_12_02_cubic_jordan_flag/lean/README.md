# Jordan–Jacobsthal formalization

The source follows the corrected mathematical proof on main. This branch is a partial formalization.

- `binary_bent_of_nilpotentFlag` gives the binary Walsh magnitude from the strict kernel-flag condition and nilpotence. Character orthogonality is proved by translation.
- `exists_periodic_primitive_iff` gives the cyclic coboundary criterion for one monomial orbit.
- `polar_linear_mul` cancels the arbitrary linear part before testing the Jordan flag. `endomorphism_difference_mul` gives the product identity for the shift difference.
- `identityPairing_nondegenerate` and `transfer_selfAdjoint` use the coefficient of the group identity as Frobenius functional.
- `card_centralMonomials` counts the monomials contributing to the central Hilbert coefficient for even `m ≥ 4`.
- `equal_layers_of_equal_sum` and `scaled_dimension` handle the dimension comparison and the final arithmetic.

The concrete cyclic module and RS coordinate model, the full Leibniz–Jordan basis and lifting dimensions, the identification with the transfer on the filtered group algebra, and its unconditional rank formula remain open in Lean.

Use Lean 4.35.0 and Mathlib v4.35.0. From this directory run `lake update`, `lake exe cache get`, and `lake build`. The same build and a check for explicit placeholders run in GitHub Actions.
