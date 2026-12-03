# Lean 4 Formalization: Jordan-Flag Affine Family of Cubic RS Bent Functions

Self-contained, **zero-Mathlib**, **zero-`sorry`**, **zero-`native_decide`** Lean `v4.19.0` formalization of the main algebraic, Walsh-spectrum, Hilbert-series, Jacobsthal, and Dickson-transfer theorems for the Jordan-flag affine family $\mathcal{A}_{\mathrm{Jordan}}(2^k)$ ($k \ge 2$).

## Modules

| File | Formalized Results |
|---|---|
| `JordanFlag/Basic.lean` | Cyclic shift `rot`, nilpotent shift $N = S + I$, $N^{2^r} = 0$ (`Npow_power_of_two_eq_zero`), Discrete Leibniz rule (`discrete_leibniz_rule`), strict triangularity of $E_{a,b}$ for $a+b \ge m$ (`E_ab_strictly_triangular`), injectivity of strictly Jordan-flag unitriangular maps (`jordan_unitriangular_injective`), and antidiagonal constancy $\lambda(\mathbf{1}) = 0$ (`equivariant_antidiagonal_zero`). |
| `JordanFlag/Bentness.lean` | Finite pigeonhole (`injective_surjective_vec`), character orthogonality (`sumVec_char`), general Maiorana–McFarland bentness theorem (`mm_bijective_is_bent`), and the complete infinite power-of-two main theorem (`jordan_unitriangular_power_of_two_main`). |
| `JordanFlag/DimensionFormula.lean` | Lucas bitwise short-orbit redundancy (`lucas_short_orbit_even`), exact Hilbert partition count $\Delta(s)$ (`delta_eq_count23`), Jacobsthal central coefficient $\Delta(m-1) = J(k-2)$ and palindromic sum identity (`hilbert_identity_all_k`), closed-form dimension formula $\dim \mathcal{A}_{\mathrm{Jordan}}(2^k) = (n^2 + 2n + 14 - 2(-1)^k)/12$ for all $k \ge 2$ (`jordan_dim_assembly_all_k`), Jacobsthal gap $m/2 - J(k-2) = J(k-1)$ (`jacobsthal_gap_all_k`), threshold $\dim \mathcal{A}_{\mathrm{Jordan}}(2^k) > 2\,d_{\mathrm{fix}}(2^k) \iff k \ge 5$ (`jordan_exceeds_twice_fixed_slope_iff`), and exact check for $n = 4, \dots, 256$ (`dimAJordan_table`). |
| `JordanFlag/DicksonTransfer.lean` | Characteristic-2 $\mathrm{GL}_2(\mathbb{F}_2) \cong S_3$ invariance of Dickson invariants $c_{2,1}, c_{2,0}$, vanishing of $\operatorname{Tr}(f)$ on the three lines $u=0, v=0, u=v$ for every $f$, explicit surjectivity witness $\operatorname{Tr}(uv^2) = c_{2,0}$, and the characteristic-2 automorphism $u_i \mapsto u_i + e_2 + e_3$ sending $e_1 \mapsto e_1 + e_2 + e_3$ while preserving pairwise differences (`char2_automorphism_e1_and_diffs`). |
| `JordanFlag/Audit.lean` | Prints `#print axioms` for all 23 main theorems. |

## Reproducing

```bash
lake build
lake env lean JordanFlag/Audit.lean
```

Full verbatim build and axiom audit output from Lean `v4.19.0` is recorded in [`LEAN_AUDIT_LOG.txt`](LEAN_AUDIT_LOG.txt): all 23 main theorems compile with zero errors, zero warnings, zero `sorryAx`, and zero `Lean.ofReduceBool`.
