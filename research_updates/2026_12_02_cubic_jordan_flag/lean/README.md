# Lean 4 Formalization: Jordan-Flag Affine Family of Cubic RS Bent Functions

Self-contained, **zero-Mathlib**, **zero-`sorry`**, **zero-`native_decide`** Lean `v4.19.0` formalization of **Theorem 3.2** on actual Boolean functions on $\mathbb{F}_2^{2^k}$ for every $k \ge 2$: `theorem_3_2_complete` certifies rotation symmetry, the squared Walsh bentness identity, both antipodal restrictions (constancy on $A$ and parity on $D$), injectivity of the parametrization `InAJordan`, and the exact cardinality $|\mathcal{A}_{\mathrm{Jordan}}(2^k)| = 2^{(n^2 + 2n + 14 - 2(-1)^k)/12}$. (Affine-subspace linearity of the image in $\mathcal{RS}_{\le 3}(n)$ follows directly from Definition 3.1 / Lemma 3.4 of the paper and is not stated as a separate subspace predicate in `theorem_3_2_complete`.)

## Modules

| File | Formalized Results |
|---|---|
| `JordanFlag/Basic.lean` | Cyclic shift `rot`, nilpotent shift $N = S + I$, $N^{2^r} = 0$ (`Npow_power_of_two_eq_zero`), Discrete Leibniz rule (`discrete_leibniz_rule`), strict triangularity of $E_{a,b}$ for $a+b \ge m$ (`E_ab_strictly_triangular`), injectivity of strictly Jordan-flag unitriangular maps (`jordan_unitriangular_injective`), and antidiagonal constancy $\lambda(\mathbf{1}) = 0$ (`equivariant_antidiagonal_zero`). |
| `JordanFlag/Bentness.lean` | Finite pigeonhole (`injective_surjective_vec`), character orthogonality (`sumVec_char`), general Maiorana–McFarland bentness theorem (`mm_bijective_is_bent`), and the complete infinite power-of-two bentness theorem (`jordan_unitriangular_power_of_two_main`). |
| `JordanFlag/DimensionFormula.lean` | Lucas bitwise short-orbit redundancy (`lucas_short_orbit_even`), exact Hilbert partition count $\Delta(s)$ (`delta_eq_count23`), Jacobsthal central coefficient $\Delta(m-1) = J(k-2)$ and palindromic sum identity (`hilbert_identity_all_k`), closed-form dimension formula $\dim \mathcal{A}_{\mathrm{Jordan}}(2^k) = (n^2 + 2n + 14 - 2(-1)^k)/12$ for all $k \ge 2$ (`jordan_dim_assembly_all_k`), Jacobsthal gap $m/2 - J(k-2) = J(k-1)$ (`jacobsthal_gap_all_k`), threshold $\dim \mathcal{A}_{\mathrm{Jordan}}(2^k) > 2\,d_{\mathrm{fix}}(2^k) \iff k \ge 5$ (`jordan_exceeds_twice_fixed_slope_iff`), and exact check for $n = 4, \dots, 256$ (`dimAJordan_table`). |
| `JordanFlag/DicksonTransfer.lean` | Characteristic-2 $\mathrm{GL}_2(\mathbb{F}_2) \cong S_3$ invariance of Dickson invariants $c_{2,1}, c_{2,0}$, vanishing of $\operatorname{Tr}(f)$ on the three lines $u=0, v=0, u=v$ for every $f$, explicit surjectivity witness $\operatorname{Tr}(uv^2) = c_{2,0}$, and the characteristic-2 automorphism $u_i \mapsto u_i + e_2 + e_3$ sending $e_1 \mapsto e_1 + e_2 + e_3$ while preserving pairwise differences (`char2_automorphism_e1_and_diffs`). |
| `JordanFlag/F2LinAlg.lean` | Finite $\mathbb{F}_2$-linear algebra from scratch: rank-nullity cardinality (`rank_nullity_card`), Cartesian product cardinality (`cardVec_prod`), adjoint image equality (`adjoint_im_card_eq`), and cyclic coboundary solvability (`cyclic_coboundary_iff`). |
| `JordanFlag/LeibnizBasis.lean` | Lucas's theorem mod 2 (`lucas_mod2`), short-orbit binomial identity (`lucas_binomial_sum_zero`), linear independence of $\{N^j e_0\}$ (`Npow_e0_linear_independent`), and complete Lemma 3.4 characterization of Jordan-flag unitriangularity in the Leibniz–Jordan basis (`leibniz_jordan_unitriangular_iff`). |
| `JordanFlag/DicksonHom.lean` | Full graded Dickson invariant theorem for $\mathrm{GL}_2(\mathbb{F}_2)$ over $\mathbb{F}_2[u,v]$ (`dickson_gl2_f2_card`) and exact dimension of the transfer image (`gl2_transfer_image_card`). |
| `JordanFlag/FrobeniusSqueeze.lean` | $S_3$-invariant Frobenius form $\tau_0$ on $\mathbb{F}_2[\mathbb{Z}_m^2]$, minimal-representative enumeration (`allMinReps_length`), and complete Proposition 3.7 Frobenius squeeze proving $|\operatorname{Alt}(I_m)| = 2^{\sum_{s=0}^{m-1} \Delta(s)}$ (`frobenius_squeeze_alt_Im_card`). |
| `JordanFlag/RSCoboundary.lean` | Injectivity of degree-$\le 3$ ANF evaluation (`evalANF3_inj`), equivariant map evaluation (`lamOfANF_inj`), Maiorana–McFarland pair recovery (`mmFunc_pair_inj`), rotation-invariance equivalence (`mmFunc_rot_inv_iff`), and complete Lemma 2.1 RS coboundary solvability and exact lift cardinality $2^{(m^2+2)/6 + 2}$ (`rs_coboundary_iff_and_card`). |
| `JordanFlag/Theorem32.lean` | End-to-end assembly of **Theorem 3.2(1) and Theorem 3.2(2)**: canonical ANF $\leftrightarrow$ Leibniz–Jordan correspondence (`isJordanUnitriangular_lamOfANF_iff`), complete Lemma 3.5 (`short_orbit_redundant_and_linear_surj`), exact cubic rank on $Q_{\mathrm{stri}}$ (`quad_admissible_card`), and **`theorem_3_2_complete`** proving rotation symmetry, bentness, antidiagonal constancy, diagonal parity, function-level distinctness, and exact cardinality $|\mathcal{A}_{\mathrm{Jordan}}(2^k)| = 2^{(n^2 + 2n + 14 - 2(-1)^k)/12}$ for all $k \ge 2$. |
| `JordanFlag/Audit.lean` | Prints `#print axioms` for all 44 main theorems across all 10 modules. |

## Reproducing

```bash
lake build
lake env lean JordanFlag/Audit.lean
```

Full verbatim build and axiom audit output from Lean `v4.19.0` is recorded in [`LEAN_AUDIT_LOG.txt`](LEAN_AUDIT_LOG.txt): all 44 main theorems compile with zero errors, zero warnings, zero `sorryAx`, and zero `Lean.ofReduceBool` (10 theorems use no axioms at all; 34 use only standard Lean axioms `propext`, `Quot.sound`, `Classical.choice`).
