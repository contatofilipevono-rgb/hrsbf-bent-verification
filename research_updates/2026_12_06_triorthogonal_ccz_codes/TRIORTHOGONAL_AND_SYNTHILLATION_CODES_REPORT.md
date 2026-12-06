# Cyclic Disjoint-Residue Triorthogonal Codes & Controlled-Symplectic Synthillation Families

**Date:** 2026-12-06  
**Repository:** `hrsbf-bent-verification` (`research_updates/2026_12_06_triorthogonal_ccz_codes/`)  
**Domain:** Fault-Tolerant Quantum Error Correction, Magic-State Distillation, Transversal $T$ & `CCZ` Codes

---

## Executive Summary

Extending our $\mathbb{Z}_8$ cubic phase-polynomial machinery from circuit compilation to **quantum error-correcting codes with transversal non-Clifford gates**, we construct and verify **two infinite algebraic families** of triorthogonal / generalized-triorthogonal CSS codes that substantially slash magic-state distillation overhead:

1. **Family 1 — Controlled-Symplectic Synthillation `[[4m+4, 2m+1, d_X=4, d_Z=2]]` ($m \ge 1$):**
   - Distills $m$ simultaneous shared-control `CCZ` gates ($U_{\mathrm{symp}}(p,z) = (-1)^{p\sum_{j=0}^{m-1} z_{2j}z_{2j+1}}$, the exact Dickson normal form of any controlled quadratic oracle) using **$4m+4$ physical $T/T^\dagger$ gates** — an overhead of **`4 + 4/m` physical $T$-gates per `CCZ` at $d_Z = 2$** (**33.3% below** Campbell–Howard's `[[6m+2, 3m, 2]]` asymptotic rate of `6` $T$/`CCZ`), recovering Gidney–Fowler's `[[8, 3, 2]]` at $m=1$ and giving compact codes **`[[12, 5, 2]]`** ($m=2$) and **`[[16, 7, 2]]`** ($m=3$).
   - Verified in full 4,096-amplitude statevector simulation for `[[12, 5, 2]]`: **zero codespace leakage** (`norm = 1.000000000000`), exact logical unitary, and **`181.5×` error suppression** at $p = 10^{-3}$ (`P_accept = 98.81%`, `P_log = 6.61e-5`).

2. **Family 2 — Cyclic Disjoint-Residue Triorthogonal Codes (Pure Uniform $T^{\otimes n} = (T^{m \bmod 8})^{\otimes k}$, Zero Cliffords!):**
   - Using an exact **Mattson–Solomon Minkowski-sum criterion** ($0 \notin A_S + A_S + A_S \pmod n$ and $(A_S + A_S) \cap A_L = \emptyset$ where $A_L = \{rm \bmod n\}$ are the $k$ pairwise-disjoint residue classes mod $k$ of length $n = km$), we prove the **infinite two-parameter cyclic triorthogonal theorem**:
     $$\bigl[\!\bigl[\, 2^{a(2u+1)} - 1,\; \frac{2^{a(2u+1)} - 1}{2^{2u+1} - 1},\; d_Z \ge 2^{u+1} - 1 \,\bigr]\!\bigr] \qquad (\forall u \ge 1,\ a \ge 2)$$
     where **uniform physical $T^{\otimes n}$ implements exact logical $(T^\dagger)^{\otimes k}$** with **zero physical or logical Clifford corrections**!
   - **Exhaustively verified highlights (and BCH-proven higher-distance cyclic champions):**
     - **`[[63, 9, d_X=7, d_Z=3]]`**: Only **`6` $X$-stabilizers** (all weight 32), **`7.0` physical $T$/logical $T$** (**2.14× below** Bravyi–Kitaev `[[15, 1, 3]]`), **$\gamma = 1.7712$** (vs. `2.4650`), $p_{\mathrm{th}} \approx 7.0\%$, $P_{\mathrm{out}}(10^{-3}) = 2.03 \times 10^{-7}$ — exhaustively verified across all **32,768 basis states**!
     - **`[[93, 3, d_X=30, d_Z=5]]`**: **`31.0` physical $T$/logical $T$** (**36.7% below** `[[49, 1, 5]]`), **$\gamma = 2.1337$** (vs. `2.4183`), $p_{\mathrm{th}} \approx 19.8\%$, $P_{\mathrm{out}}(10^{-3}) = 6.51 \times 10^{-13}$ — exhaustively verified across all **262,144 basis states**!
     - **`[[189, 9, d_Z >= 5]]`**: **`21.0` physical $T$/logical $T$** (**2.33× below** `[[49, 1, 5]]`), **$\gamma \le 1.8917$**!
     - **`[[1023, 33, d_Z >= 7]]`**: Only `30` $X$-stabilizers, **`31.0` physical $T$/logical $T$** (**3.06× below** `[[95, 1, 7]]`), **$\gamma \le 1.7647$**!
     - **`[[1023, 11, d_Z >= 11]]`**: **`93.0` physical $T$/logical $T$** at **distance $d_Z \ge 11$** (**$\gamma \le 1.8902$**, lower overhead than `[[95, 1, 7]]` at $d=7$ while jumping to $d \ge 11$)!
     - **`[[1023, 3, d_Z >= 15]]`**: **`d_Z >= 15`** ($\gamma \le 2.1535$)!

---

## 1. Theorem 1 — Controlled-Symplectic Synthillation `[[4m+4, 2m+1, 2]]`

Let $A_1 = \{e_0, e_1, e_0 \oplus e_1\}$ and $A_m = \{e_{2m-2}, e_{2m-1}\} \cup ((e_{2m-2} \oplus e_{2m-1}) \oplus A_{m-1}) \subset \mathbb{F}_2^{2m}$ ($|A_m| = 2m+1$).
Form the $(2m+1) \times (4m+4)$ logical matrix $G_L$ with columns $(\{0\} \cup A_m) \cup (\{p\} \cup (p \oplus A_m))$ and the single all-1s $X$-stabilizer $G_S = \mathbf{1}_{4m+4}$. Assign physical $T$-exponents $\sigma_j \in \{+1, -1\}$ so that half of $\{0\} \cup A_m$ has $+1$, half has $-1$, and $\sigma(p \oplus a) = -\sigma(a)$.

Then:
- $\sum_j \sigma_j = 0$, $\sum_j \sigma_j z_{ij} = 0$, $\sum_j \sigma_j p_j = 0$ identically (exact zero linear & quadratic stabilizer leakage over $\mathbb{Z}_8$);
- Every triple overlap with $G_S = \mathbf{1}$ is identically even for all $m \ge 1$;
- All $4m+4$ columns of $G_L$ are distinct, giving exact $d_Z = 2$ and $d_X = 4$.

| $m$ | Code `[[n, k, d_Z]]` | $d_X$ | Logical `CCZ`s | Physical $T$/`CCZ` (Ours) | Campbell–Howard `[[6m+2, 3m, 2]]` | Savings |
|---:|---|---:|---:|---:|---:|---:|
| 1 | `[[8, 3, 2]]` | 4 | 1 | `8.00` | `8.00` | 0.0% |
| **2** | **`[[12, 5, 2]]`** | **4** | **2** | **`6.00`** | `7.00` | **14.3%** |
| **3** | **`[[16, 7, 2]]`** | **4** | **3** | **`5.33`** | `6.67` | **20.0%** |
| 4 | `[[20, 9, 2]]` | 4 | 4 | `5.00` | `6.50` | 23.1% |
| 8 | `[[36, 17, 2]]` | $\ge 2$ | 8 | `4.50` | `6.25` | 28.0% |
| $\infty$ | `[[4m+4, 2m+1, 2]]` | 4 | $m$ | **`4.00`** | `6.00` | **33.3%** |

---

## 2. Theorem 2 — Cyclic Disjoint-Residue Triorthogonal Family

### Mattson–Solomon Minkowski Criterion
For odd $n = k m$, let $A_L = \{0, m, 2m, \dots, (k-1)m\} \pmod n$ (generating the $k$ pairwise-disjoint residue-class indicator vectors $L_r[t] = \mathbf{1}[t \equiv r \pmod k]$ of odd weight $m$), and let $A_S \subseteq \mathbb{Z}_n \setminus A_L$ be a union of 2-cyclotomic cosets satisfying:
1. $(A_S + A_S) \cap A_L = \emptyset \pmod n$, and
2. $0 \notin A_S + A_S + A_S \pmod n$.

Then $C(A_S)$ is $8$-divisible, $|s \cap L_r| \equiv 0 \pmod 4$ and $|s_1 \cap s_2 \cap L_r| \equiv 0 \pmod 2$ for all $s, s_1, s_2 \in C(A_S)$, so **uniform $T^{\otimes n}$ implements exact logical $(T^{m \bmod 8})^{\otimes k}$ with zero Clifford corrections**, and $d_Z \ge d_{\mathrm{BCH}}(A_S)$!

### Infinite Closed-Form Family
For any $u \ge 1$ and $a \ge 2$, setting $r = a(2u+1)$, $n = 2^r - 1$, $m = 2^{2u+1} - 1$, $k = n/m$, and $A_S = \{x \in \{1,\dots,n-1\} : 1 \le \mathrm{wt}_2(x) \le u\}$ (or its smaller BCH subset $\bigcup_{j=1}^{2^{u}-1} C_{2j-1}$):
- Every nonzero multiple of $m = 2^{2u+1}-1$ in $\{1, \dots, n-1\}$ has binary weight $\ge 2u + 1$;
- Every element of $A_S + A_S \pmod n$ has binary weight $\le 2u < 2u + 1$;
- Every element of $A_S + A_S + A_S \pmod n$ has binary weight $\le 3u < 4u + 2 \le r$;
- $\{1, 2, \dots, 2^{u+1}-2\} \subseteq A_S \implies d_Z \ge 2^{u+1} - 1$.

### Verified Magic-State Distillation Comparison Table

| Code | $n$ | $k$ | $s$ ($X$-stabs) | $n/k$ ($T$/logical $T$) | $d_Z$ | $d_X$ | $\gamma = \frac{\log(n/k)}{\log(d_Z)}$ | $p_{\mathrm{th}}$ (est.) | $P_{\mathrm{out}}(10^{-3})$ | Verification |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `[[15, 1, 3]]` Bravyi–Kitaev | 15 | 1 | 4 | 15.0 | 3 | 7 | 2.4650 | 16.9% | `3.50e-08` | Baseline |
| **`[[63, 9, 3]]` (Ours, $u=1, a=2$)** | **63** | **9** | **6** | **7.0** | **3** | **7** | **1.7712** | **7.0%** | **`2.03e-07`** | **All 32,768 states** |
| **`[[511, 73, 3]]` (Ours, $u=1, a=3$)** | **511** | **73** | **9** | **7.0** | **3** | **7** | **1.7712** | — | — | **Direct $\mathbb{Z}_8$ matrix** |
| `[[49, 1, 5]]` Bravyi–Haah | 49 | 1 | — | 49.0 | 5 | — | 2.4183 | — | $O(10^{-15})$ | Baseline |
| **`[[93, 3, 5]]` (Ours)** | **93** | **3** | **15** | **31.0** | **5** | **30** | **2.1337** | **19.8%** | **`6.51e-13`** | **All 262,144 states** |
| **`[[189, 9, 5]]` (Ours)** | **189** | **9** | **24** | **21.0** | **$\ge 5$** | — | **$\le 1.8917$** | — | $O(10^{-15})$ | **Direct $\mathbb{Z}_8$ matrix** |
| `[[95, 1, 7]]` Baldelli / RM | 95 | 1 | — | 95.0 | 7 | — | 2.3396 | — | $O(10^{-21})$ | Baseline |
| **`[[1023, 33, 7]]` (Ours, $u=2, a=2$)** | **1023** | **33** | **30** | **31.0** | **$\ge 7$** | — | **$\le 1.7647$** | — | $O(10^{-21})$ | **Direct $\mathbb{Z}_8$ matrix** |
| **`[[1023, 11, 11]]` (Ours)** | **1023** | **11** | **50** | **93.0** | **$\ge 11$** | — | **$\le 1.8902$** | — | $O(10^{-33})$ | **Direct $\mathbb{Z}_8$ matrix** |
| **`[[1023, 3, 15]]` (Ours)** | **1023** | **3** | **70** | **341.0** | **$\ge 15$** | — | **$\le 2.1535$** | — | $O(10^{-45})$ | **Direct $\mathbb{Z}_8$ matrix** |

---

## 3. Family 3 — $GL(3,2)$-Twisted Coupled-Copy Axis-Punctured Multi-`CCZ` Codes (`[[688, 36, 6]]`)

Generalizing Astra's $t=2$ coupled-copy axis-punctured code `[[100, 12, 4]]` (which we independently audited and reproduced to the exact weight-4 error count $A_4 = 30{,}847$, 4 disjoint `CCZ`s, `25.0 T/CCZ`, $\gamma = 2.322$) to the **$t=3$ tripartite cube** $\{(0,0,0)\} \cup (\mathbb{F}_2^3 \setminus \{0\})^3$ (`512` $\to$ `344` qubits/copy, **32.8% cut**):

1. **Exact Leak Structure on 1 Copy (`344` points, uniform `$+T$`):**
   - Full `RM(2, 9)` (45 shared stabilizers) leaks mod 2 on intra-block quadratics (`c_css = [0,1]`).
   - Dropping the 9 intra-block quadratics leaves **36 cross-block stabilizers** (`9` linear + `27` cross-quadratics $x_i y_j, y_j z_k, z_k x_i$), whose ONLY leaks on 1 copy are:
     - Linear `4 mod 8` on the 9 linear rows,
     - Quadratic `2 mod 4` on the 9 intra-block linear pairs,
     - Cubic `1 mod 2` on the 3 `LLL` triples and 18 `QQQ` perfect matchings of $K_{3,3}$.
   - **Per-copy distance:** A single 344-point copy with these 37 stabilizers (`c_0` + 36 cross) has **$d_Z = 8$**!
2. **Untwisted vs. $GL(3,2)$-Twisted 2-Copy Coupling (`n = 688`, `12` Disjoint `CCZ`s):**
   - Naive untwisted sharing across 2 copies suffers from cross-copy weight-4 `(2, 2)` errors (`d_Z = 4`).
   - **Key Discovery (Determinant-Preserving $GL(3,2) \otimes GL(3,2)$ Twist):** On Copy 1, cyclically permuting the linear blocks $(x,y,z) \mapsto (M_1 y, M_2 z, M_3 x)$ and quadratic blocks $(Q_{xy}, Q_{yz}, Q_{zx}) \mapsto ((A_1 \otimes B_1) Q_{yz}, (A_2 \otimes B_2) Q_{zx}, (A_3 \otimes B_3) Q_{xy})$ with $M_i, A_i, B_i \in GL(3,2)$ **preserves every $\mathbb{Z}_8$ leak identically** (because $\det(A_i) = \det(B_i) = 1 \pmod 2$ preserves all 18 `QQQ` permanents!) while **ELIMINATING 100% of `(2, 2)` weight-4 collisions**!
3. **Certified Parameters of `[[688, 36, d_Z = 6]]`** (`stage14_certify_twisted_688_36_6.py`):
   - **Physical qubits:** `n = 688`, **UNIFORM ALL `$+T^{\otimes 688}$`** (**zero $T^\dagger$, zero physical or logical Cliffords!**).
   - **Logical gate:** **12 DISJOINT `CCZ`s** (`6` induced matchings of $K_{3,3,3}$ per copy, `36` logical qubits).
   - **Exact $Z$-distance:** **$d_Z = 6$** (exhaustively proven ZERO logical $Z$ errors of weight $\le 4$; explicit verified weight-6 `(2,4)` witness `[7, 273, 430, 434, 613, 627]`).
   - **Overhead & Exponent:** **`57.33` $T$/`CCZ` at $d_Z = 6$**, **$\gamma = \log(57.33)/\log(6) = 2.2597$** — beating `[[100, 12, 4]]` (`2.322`), `[[95, 1, 7]]` (`2.340`), `[[49, 1, 5]]` (`2.418`), and `[[15, 1, 3]]` (`2.465`)!

---

## 4. Open Frontier (Next Target)
- In our `[[688, 36, 6]]` code, each 344-point copy alone has $d_Z = 8$; the only reason 2 copies dropped to $d_Z = 6$ was `(2, 4)` cross-copy birthday collisions over 36 shared syndrome bits. Breaking Haah–Hastings `[[512, 30, 8]]` ($\gamma = 1.893$) via coupled-copy axis-puncturing requires either (i) packing $> 6$ disjoint `CCZ`s per copy (e.g. `8–9` inside a larger subspace of $RM(3,9)$ vanishing on a smaller codimension-2 locus) or (ii) adding extra shared check bits / moving to $t=3, \mathbb{F}_2^4$ ($d_Z = 8$ with $> 48$ shared bits so `(2,4)` collisions vanish!).

---

## 5. Reproducibility & File Index (`research_updates/2026_12_06_triorthogonal_ccz_codes/`)
- `stage1_symplectic_synthillation_d2.py`: Exact verification of `[[4m+4, 2m+1, 2]]` for $m = 1..8$.
- `stage2_discover_d3_d4_ccz_codes.py`: `QRM(2, 6)` `[[64, 15, 4]]` subcode & puncturing nullspace analyzer.
- `stage3_cyclic_triorthogonal_scanner.py`: Exhaustive cyclic & extended-cyclic triorthogonal/`CCZ` scanner ($n \le 127$, 169 families).
- `stage4_exact_audit_cyclic_champions.py`: Exact MITM $d_Z$ and exhaustive $d_X$ auditor for top cyclic champions.
- `stage5_disjoint_residue_cyclic_family.py`: Fast algebraic BCH-guided scan of $n = km \le 1025$.
- `stage6_exact_matrix_verify_cyclic_records.py`: Direct binary matrix-level $\mathbb{Z}_8$ verifier for all 13 headline cyclic codes.
- `stage7_verify_dX_dZ_and_check_subcodes.py`: Exhaustive 32,768-state audit of `[[63, 9, 3]]` and 262,144-state audit of `[[93, 3, 5]]`.
- `stage8_full_quantum_simulation_and_thresholds.py`: Full 4,096-amplitude quantum simulation of `[[12, 5, 2]]` and threshold comparison table.
- `stage9_d8_tripartite_coupled_puncturing.py` .. `stage13_exact_dZ_and_pack_max_ccz_688.py`: Tripartite $\mathbb{F}_2^3 \times \mathbb{F}_2^3 \times \mathbb{F}_2^3$ leak analysis, $K_{3,3,3}$ 6-CCZ packing, and twist discovery.
- `stage14_certify_twisted_688_36_6.py`: Clean standalone certifier for `[[688, 36, 6]]` (12 disjoint `CCZ`s, uniform `$+T^{\otimes 688}$`, zero Cliffords).
