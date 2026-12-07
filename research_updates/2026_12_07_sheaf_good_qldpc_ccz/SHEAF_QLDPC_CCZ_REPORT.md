# Track 3: Quantum Sheaf / Multiplication-Property / 3-Fold Product qLDPC Codes with Transversal `CCZ`, Finite-Size Study

**Directory:** `research_updates/2026_12_07_sheaf_good_qldpc_ccz/`
**Certification script:** `certify_sheaf_champions.py`, which writes `champions_sheaf.json`. `prove_dx_lower_bounds.py` then adds a proven `d_X >= d_Z` field to that file.
**Baseline:** `2026_12_06_qldpc_transversal_ccz/track_algebra_d8/` (the numbers quoted from it come from its report and were not re-measured here).

---

## 0. Summary

| Question | Answer |
| :--- | :--- |
| Did any route beat the baseline on **`k·d_Z²/n`**? | **No.** Our best certified value at `d_Z >= 6` is `0.80` (`w_X = 12`, which is outside `w <= 10`). Within `w <= 10` it is `0.33`. The baseline's best is `1.163` (`[[588,19,6]]`). |
| Did any route beat the baseline on **parallel logical `CCZ`s at `w <= 10`, `d_Z >= 6`, `n <= 4000`**? | **Yes, but at a cost in `n`.** Route B 3-fold cubical voltage products have explicitly verified sets of **12 pairwise-disjoint 3-block logical `CCZ`s**, and **4 of them have zero cross-terms**. This is `[[2916,12,6]]`, `w = (9,4)`, max qubit `CCZ` degree **12**. The baseline reports `>= 3` disjoint `CCZ`s (it says surface bundles are capped at 3) and a smallest max degree of 17. The price is about 5x larger `n` and roughly 6x lower rate than the baseline's `[[540,13,6]]`. |
| Is `d` exact? | **Yes, for all 6 champions.** `d_Z` comes from an all-vertex BFS (Route B) or a CP-SAT optimum (Route A). `d_X >= d_Z` is proven: CP-SAT returns INFEASIBLE for any X-logical of weight `<= d_Z - 1`. So `d = d_Z = 6` for every champion. |
| Did the "sheaf" mechanism (Lin / Golowich–Tamo–Zhu style) help at these finite sizes? | **No, and the obstruction is quantified (§2).** On small square complexes, the multiplication-code product gives `w_X = 16–32` and fails depth-1 `CCZ` invariance (770 to 36,910 violations). On flat `T³`, twisted local systems only keep the holonomy-invariant part: we measured `k = 3·dim C₀^ρ <= 9`, slice rank 2 and at most 2 induced `CCZ`s. |
| Did gluing triorthogonal blocks (Route C) produce a qLDPC code with `k >= 20`, `d_Z >= 6`? | **No (§4).** Gluing with Z-bridges keeps `d_Z` at the inner value (2 or 3). Concatenating with a triorthogonal outer code reaches `d_Z = 6` but `w_X = 32–56`. A non-triorthogonal outer code breaks `CCZ` invariance (72 violations). |

---

## 1. Verification standard (applied to every champion)

Everything lives in `verify_utils.py` and `certify_sheaf_champions.py`:

1. `dim H₀ = 1`. Also `(H_X H_Zᵀ) mod 2 = 0` and `(M_Z H_Z) mod 2 = 0`, checked with sparse integer products.
2. Exact `(n, k, w_X, w_Z, w_meta)`, plus a symplectic logical basis with `L_X L_Zᵀ = I`.
3. **`d_Z`:**
   - Route B: an exact all-vertex Erickson–Whittlesey BFS. `H_X` is a graph incidence matrix and the BFS uses the computed `L_X`.
   - Route A: the CP-SAT optimum (`OPTIMAL` status).
4. **`d_X`:** the CP-SAT minimum is only an upper bound (`UB`). A lower bound `d_X >= d_Z` is proven separately: CP-SAT returns `INFEASIBLE` for `|x| <= d_Z - 1`.
   - Sanity check of this prover: on `[[15,1,3]]` it returns `INFEASIBLE` for `|x| <= 6` and finds 7, so the constraint does not make every instance trivially infeasible. Recorded in `prove_dx_lower_bounds.py`.
5. **Exhaustive `CCZ` invariance:**
   - The circuit is `U = Π CCZ(i⁽¹⁾, j⁽²⁾, k⁽³⁾)`, with triples reduced mod 2.
   - We check `τ(s,u,v) = τ(u,s,v) = τ(u,v,s) = 0` for **every** generator `s ∈ rref(H_X)` and **every** pair `u, v` in the basis `rref(H_X) ∪ L_X` of `ker H_Z`.
   - `τ` is trilinear, so checking a basis is sufficient.
6. Logical tensor `T`: `T_nnz`, max slice rank, the size of an explicitly verified 3D matching of disjoint `CCZ`s, and an explicitly verified set of **induced** `CCZ`s.
   - "Induced" means the restriction of `T` to `{a_r}×{b_r}×{c_r}` is exactly the diagonal.
   - So with all other logical qubits in `|0⟩`, the gate is exactly `Π_r CCZ(a_r⁽¹⁾, b_r⁽²⁾, c_r⁽³⁾)`.
   - Both counts are **verified lower bounds**. They are not proven maxima.

---

## 2. Route A: classical multiplication codes and quantum sheaf codes

### A1. Audit of the local codes (`exp1_routeA_sheaf_multiplication.py`)

Columns:
- `C*C` is the Schur square.
- `G₀ = C ∩ (C*C)^⊥` is the space of X-checks that keep depth-1 `CCZ` local.
- "odd `C³`" means some triple `c1*c2*c3` has odd weight.

| `C₀` | `[n,k,d]` | `dim C*C` | `dim G₀` | odd `C³` |
| :--- | :---: | :---: | :---: | :---: |
| RM(1,3) | [8,4,4] | 7 | 1 (w=8) | yes |
| Hamming | [7,4,3] | 7 (= full) | 0 | yes |
| Simplex | [7,3,4] | 6 | 0 | yes |
| RM(1,4) | [16,5,8] | 11 | 5 (w=8) | **no** |
| Punct-RM(1,4) | [15,5,7] | 11 | 4 (w=8) | yes |
| Simplex | [15,4,8] | 10 | 4 (w=8) | **no** |
| BCH | [15,7,5] | 15 (= full) | 0 | yes |
| Golay | [23,12,7] | 23 (= full) | 0 | yes |
| Ext. Golay | [24,12,8] | 23 | 1 (w=24) | yes |

**Obstruction.** Every code here with rate `> 1/3` and `d >= 3` has `C*C` equal or nearly equal to the whole space, so `G₀` has dimension 0 or 1. The codes that leave room (RM(1,4), Simplex) have rate `<= 5/16`, and RM(1,4) has no odd triple at all.

### A2a. 2D quantum Tanner codes with a multiplication local code (`exp1b`)

Setup: `Cay(G; A, B)` with `H_Z = H_A ⊗ H_B` and `H_X = G₀(C_A ⊗ C_B)`.

- The CSS condition holds.
- **Depth-1 3-block `CCZ` invariance fails in every case.**

| Instance | n | k | w | Violations |
| :--- | :---: | :---: | :---: | :---: |
| `Z_5`, RM(1,3) ⊗ Rep4 | 160 | 16 | (16,8) | 770 |
| `Z_9`, RM(1,3) ⊗ Rep4 | 288 | 16 | (16,8) | 2,177 |
| `Z_9`, RM(1,3) ⊗ Tri6 | 432 | 24 | (16,12) | 7,345 |
| `Z_9`, RM(1,3) ⊗ RM(1,3) | 576 | 185 | (32,16) | 36,910 |

Why it fails: with only 1–5 local X-checks per vertex, the global `ker H_Z` contains products of local codewords from neighbouring vertices whose triple overlaps are odd. The Schur-square condition only controls this inside a single local view.

An earlier variant used single-row/column Z-checks `H_A ⊗ e_b` (`exp1`). It failed CSS orthogonality outright and was discarded.

### A3. Local-system quantum sheaf codes `C^•(T³; F_{C₀})` (`exp1b`, `exp1c`)

Construction:
- Stalk `C₀ = F₂^{k₀}`.
- The trilinear form is `μ(a,b,c) = |G₀ᵀa * G₀ᵀb * G₀ᵀc| mod 2`.
- Holonomies `M_d ∈ Aut(C₀)` are commuting, permutation-induced automorphisms.
- The cup product is twisted using Freudenthal paths.

> [!NOTE]
> **Bug found and fixed.** The first version (`exp1b`) applied `M` where `Mᵀ` was needed: column vectors transform by `T = Mᵀ`. As a result, the order-4 and order-7 holonomies showed `STAB_OK = False`. After the fix (`exp1c`), invariance of `μ` under `T_d` is asserted **before** the complex is built, and all 30 tested holonomies pass exhaustive invariance.

Measured results (CP-SAT, `EXA` = proven optimal, `UB` = upper bound):

| Stalk | Holonomy | n | k | `d_Z` | w | deg | `T_nnz` / rank / induced |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Hamming [7,4,3] | order 3, `T(3,3,3)` | 324 | 6 | 3 EXA | (6,4) | 22 | 6 / 2 / 2 |
| Hamming [7,4,3] | order 7, `T(3,3,3)` | 324 | 3 | **6 EXA** | (9,8) | 24 | 6 / 2 / 2 |
| RM(1,3) [8,4,4] | any order | 324–768 | 3–6 | 3–8 (UB) | (6,4)–(12,8) | 12–24 | **0 / 0 / 0** |
| Punct-RM(1,4) [15,5,7] | order 3, `T(3,3,3)` | 405 | 9 | **6 EXA** | (12,8) | 18 | 180 / 2 / 2 |
| Punct-RM(1,4) [15,5,7] | order 3, `T(4,4,4)` | 960 | 9 | 4 EXA | (10,8) | 18 | 162 / 2 / 2 |

**Obstruction (quantified).**
- `k = 3·dim C₀^ρ` in every case: Hamming order 3 gives `k = 6 = 3·2`, order 7 gives `k = 3 = 3·1`, and Punct-RM(1,4) order 3 gives `k = 9 = 3·3`.
- So on a flat base, a twisted local system only keeps the holonomy-invariant part of the stalk, tensored with `H¹(T³)`. It does not multiply `k`.
- The cup-product tensor inherits the `T³` structure: slice rank is at most 2 and at most 2 induced `CCZ`s were found.
- For RM(1,3), the triple product vanishes on the invariant subspace, so `T = 0` for every holonomy.

Real gains from the sheaf mechanism need high-dimensional-expander bases (Lin; Golowich–Tamo–Zhu). Those are far beyond `n <= 4000` with constant-size local codes of rate `> 1/3` (see A1).

---

## 3. Route B: 3-fold cubical products (the champions)

### Construction (`exp2`, `exp2b`, `exp2d`)

- Take three small graphs `B_i` (`Θ₃`, `K₄`, `K₃,₃`).
- Form the cubical complex `X₀ = B₁ × B₂ × B₃` and lift it by a product voltage `α = (α₁, α₂, α₃)` over `Z_m`.
- A product voltage is automatically flat on every square: opposite sides of each square carry equal voltages.
- Qubits are edges, `H_X` is vertex–edge incidence with `w_X = Σ deg = 9`, `H_Z` consists of squares with `w_Z = 4`, and the metachecks are cubes with `w_M = 6`.

**Exact CEGAR CP-SAT voltage search.**
- The variables are voltages on the non-tree edges.
- Every short nontrivial cycle found by BFS on the lift adds the exact cut `(h_γ · c) mod m != 0`.
- Termination means `d_Z >= target` is guaranteed. `UNSAT` proves that no product voltage reaches the target, for prime `m`. For composite `m` the normalisation `c₀ = 1` loses generality, so an UNSAT there is only indicative.

**Canonical Künneth `CCZ` circuit.**
- For odd `m`, Maschke gives `H¹(X) = H¹(B₁) ⊕ H¹(B₂) ⊕ H¹(B₃)`. Indicator cochains of the lifts of each non-tree edge form an explicit logical basis.
- The diagonal 3-cycle `ω = Σ_{r<R} lift(c₁ᵣ × c₂ᵣ × c₃ᵣ)`, with `R = min bᵢ`, satisfies `⟨L₁[a] ∪ L₂[b] ∪ L₃[c], ω⟩ = m·δ_{abc} = δ_{abc}` (because `m` is odd).
- This gives **`R` induced `CCZ`s** (exactly diagonal subtensor, asserted) and a **disjoint 3D matching of `3R` `CCZ`s** (the three cyclic slot assignments).
- Each cube contributes its 6 Freudenthal triples, so the max qubit `CCZ` degree is **12**.

### Certified champions (`champions_sheaf.json`)

| Label | n | k | `d_Z` | `d_X` | `d` | w (X,Z,meta) | Phys `CCZ` / max deg | `T_nnz` | Disjoint `CCZ` (verified) | Induced `CCZ` (verified) | `k·d²/n` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Theta3_3_m19_d6` | 684 | 6 | 6 EXACT | >= 6 proven, <= 76 | **6** | (9,4,6) | 1596 / 12 | 12 | 6 | 2 | 0.316 |
| `K4_3_m5_d6` | 1440 | 9 | 6 EXACT | >= 6 proven, <= 80 | **6** | (9,4,6) | 2250 / 12 | 18 | 9 | 3 | 0.225 |
| `K4_2_K33_m5_d6` | 2160 | 10 | 6 EXACT | >= 6 proven, <= 80 | **6** | (9,4,6) | 2940 / 12 | 18 | 9 | 3 | 0.167 |
| **`K33_3_m3_d6`** | 2916 | 12 | 6 EXACT | >= 6 proven, <= 108 | **6** | (9,4,6) | 3528 / 12 | 24 | **12** | **4** | 0.148 |

Every row passes exhaustive invariance with 0 violations. The exact voltage vectors `c_vec` are stored in the JSON for one-step reproduction.

### Quantified obstructions in Route B

1. **`d_Z` stops at 6.** CEGAR returns UNSAT for higher targets at prime `m`:
   - `K₄³`: `d >= 7` at m = 7, 11; `d >= 8` at m = 7, 11, 13.
   - `K₄²×K₃,₃`: `d >= 7` at m = 5, 7.
   - `Θ₃³`: `d >= 8` at m = 29, 31.
   - `K₃,₃³`: `d >= 8` at m = 3.

   Why: product voltages give every short base cycle (triangles in `K₄`, 4-cycles in `K₃,₃`, 2-cycles in `Θ₃`) a voltage in `Z_m`. Sums of such cycles taken from **different** factors close up with total length 6–8, and there are too few voltage classes in `Z_m^*/±` to keep all of these combinations nonzero.
2. **`k` is fixed at `b₁+b₂+b₃`.**
   - Odd `m`: Maschke.
   - Even lifts (`K₄³`, m = 4, 6, 8) were tested to see whether characteristic 2 could raise `k`. It did not: `k = 9`, unchanged.
   - So `k·d²/n` falls like `1/m` and stays `<= 0.32`.
3. **Girth-6 balanced products `(Γ³)/G` (`exp2d`).**
   - `Heawood³/Z₇`: `[[1764,6,6]]`. `MöbiusKantor³/Z₈`: `[[2304,6,6]]`. `Desargues³/Z₁₀`: `[[3600,6,3]]`. All at `w = (9,4)`.
   - Diagonal dihedral quotients collapse to `d_Z = 3`.
   - These beat neither the rate nor the parallel-`CCZ` count of the voltage products.
4. **Non-abelian 3-fold balanced products `Cay(G,S₁)×Cay(G,S₂)×Cay(G,S₃)/G` (`exp2c`).**
   - `G` ranged over `D₄, Q₈, Z₂³, Z₄×Z₂, D₅, Z₁₀, D₆, A₄, Z₁₂, D₇, Z₂×Z₇`.
   - Involution generators make the diagonal action **non-free on cubes**: between 1 and 49 non-free cube orbits per instance. Those instances were rejected.
   - The free instances reach only `d_Z <= 5` (best `[[400,3,5]]`) with `k <= 7`.
   - The min-vertex-cone cup product failed invariance on `Z₁₀`/`Z₁₂` (folded cubes).

---

## 4. Route C: gluing triorthogonal blocks (`exp3_routeC_triorthogonal_gluing.py`)

| Construction | n | k | `d_Z` | `d_X` | w | Gate |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `[[8,3,2]]` | 8 | 3 | 2 EXA | 4 EXA | (8,4) | depth-1 3-block `CCZ` ✓, `T_nnz = 6` |
| `[[15,1,3]]` | 15 | 1 | 3 EXA | 7 EXA | (8,4) | 1-block transversal `T` ✓ |
| Our 23-qubit gluing of two `[[15,1,3]]` blocks on a 7-qubit face | 23 | 1 | 3 | 7 | (12,6) | **Not triorthogonal** (`T` fails the mod-2 triple condition). This is **not** a verified `[[23,1,3]]` triorthogonal block. |
| 15 × `[[15,1,3]]`, Z-bridged on the Petersen graph | 225 | 6 | **3** | 35 UB | (8,9) | `T` ✓ |
| 15 × `[[8,3,2]]`, Z-bridged on the Petersen graph | 120 | 18 | **2** | 20 UB | (8,6) | `CCZ` ✓ |
| Outer `[[15,1,3]]` ∘ inner `[[8,3,2]]` | 120 | 3 | 6 EXA | 28 UB | **(32,8)** | `CCZ` ✓ |
| Outer `[[8,3,2]]` ∘ inner `[[15,1,3]]` | 120 | 3 | 6 EXA | 28 UB | **(56,12)** | `CCZ` ✓, `T` ✓ |
| Outer surface `[[13,1,3]]` ∘ inner `[[8,3,2]]` | 104 | 3 | 6 EXA | 12 EXA | (16,8) | **`CCZ` ✗ (72 violations)** |

**Obstruction.**
- Gluing with Z-bridges only removes logicals: every block-local Z-logical survives, so `d_Z` stays at the inner value.
- Raising `d_Z` needs outer X-checks. Their weight is `w_X^out × wt(L_X^in)`, giving 32–56.
- The outer code must itself be triorthogonal, otherwise invariance fails. That rules out low-weight qLDPC outer codes.
- Separate observation on 4-colourable Coxeter colour codes: if a 4-generator Coxeter group is infinite and all its 3-generator parabolic subgroups are finite, one of those subgroups has a pair of non-2 labels. The smallest such group is `(2,3,3) ≅ S₄`, so 1-block Coxeter colour codes need X-cells of weight at least 24. The small quotients we tried in `S₅×Z₂` and `S₆×Z₂` degenerated: the cells were the whole group and `d_Z = 2`.

---

## 5. Stim check (flagship parallel-`CCZ` champions)

> [!IMPORTANT]
> **Model:** phenomenological Z-memory in Stim. Each round applies `Z_ERROR(p)` to the data, then measures the X-checks with noisy `MPP(p)`. There are 3 rounds and a noiseless final `MX`. The detector error model is decoded with BP+OSD-CS (order 2), 2000 shots per point.
>
> This is **not** a full circuit-level simulation with a CNOT schedule. It probes the `d_Z = 6` sector only.

| Code | p = 0.001 | p = 0.002 | p = 0.004 |
| :--- | :---: | :---: | :---: |
| `Theta3_3_m19_d6` `[[684,6,6]]` | 6 fails, per-round LER ≈ 1.0e-3 | 10 fails, per-round LER ≈ 1.7e-3 | 77 fails, per-round LER ≈ 1.3e-2 |
| `K4_3_m5_d6` `[[1440,9,6]]` | 1 fail, per-round LER ≈ 1.7e-4 | 9 fails, per-round LER ≈ 1.5e-3 | 66 fails, per-round LER ≈ 1.1e-2 |

Reading: at `p = 1e-3` the `Θ₃³` code is only at break-even per round (`LER ≈ p`). `K₄³` is about 6x below `p`, but that rests on 1 failure, so the statistics are weak. Neither is a memory improvement over the baseline. Their value is the parallel low-degree `CCZ` structure.

---

## 6. Honest comparison and recommendations

- **Gain:** at `w <= 10`, `d = 6` (exact, both sides) and `n <= 4000`, Route B gives explicitly verified sets of up to **12 disjoint / 4 induced** 3-block logical `CCZ`s with physical `CCZ` degree **12**, `w_Z = 4` and weight-6 single-shot metachecks. The baseline reports `>= 3` disjoint `CCZ`s for surface bundles and a best degree of 17.
- **Loss:** the rate `k·d²/n` is 0.15–0.32, against the baseline's 1.163. `w_X = 9` is above the baseline's 5–7. `d_Z` is provably capped at 6 for product voltages at the prime `m` tested.
- **Sheaf / multiplication route at finite size:** this is a negative result, for the measured reasons in §2. The local codes with rate `> 1/3` have Schur squares that are full or nearly full, and flat-base local systems only keep the holonomy invariants.
- **Next steps:**
  1. Non-product (general) voltage cocycles on `K₄³` / `K₃,₃³`, to try to break the UNSAT barrier at `d_Z = 6`.
  2. Graph factors with higher girth and higher `b₁` but degree 3, so that `R` and the induced-`CCZ` count grow while `w_X` stays at 9.
  3. Combining the hyperbolic-surface factor of `track_algebra_d8` with a graph factor (`M₂ × B`), to get rate from the surface and disjoint `CCZ`s from the Künneth diagonal.

## 7. Files

- `verify_utils.py`: GF(2) linear algebra, CSS logicals, CP-SAT distances (`EXACT`/`UB`/`INFEASIBLE`), all-vertex BFS systole, exhaustive 3-block `CCZ` and 1-block `T` invariance, and tensor metrics.
- `exp1_routeA_sheaf_multiplication.py`, `exp1b_routeA_sheaf_cohomology.py`, `exp1c_routeA_fixed_sheaf_and_hyperbolic.py`: Route A.
- `exp2_routeB_3d_balanced_products.py`, `exp2b_routeB_cegar_parallel_ccz.py`, `exp2c_routeB_nonabelian_and_even_balanced.py`, `exp2d_routeB_girth6_balanced_and_even_lifts.py`: Route B.
- `exp3_routeC_triorthogonal_gluing.py`: Route C.
- `certify_sheaf_champions.py` and `prove_dx_lower_bounds.py`, which produce `champions_sheaf.json`.
