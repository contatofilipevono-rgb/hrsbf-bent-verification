# Track A: Finite Binary Extension-Field Hermitian & Algebraic-Geometry Magic-State Distillation Codes

**Status:** 100% Certified (13/13 codes pass binary CSS orthogonality, exact binary rank accounting, Riemann–Roch distance certification, CP-SAT/MITM exact low-weight verification on small instances, and 100% exhaustive 3-block transversal-CCZ stabilizer invariance).

**Deliverables in `track_hermitian_ag/`:**
- [`hermitian_ag_engine.py`](hermitian_ag_engine.py): Exact $\mathbb{F}_{2^m}$ arithmetic ($m \in \{2,3,4,5,6,8\}$), self-dual bases, minimal-rank bilinear multiplication tensors, maximal disjoint-CCZ subrank bases, explicit algebraic curves (Reed–Solomon, Hermitian $\mathcal{H}_2/\mathcal{H}_4/\mathcal{H}_8$, Artin–Schreier maximal/quotient curves with fiber-subset puncturing, Suzuki $\mathcal{S}_8/\mathcal{S}_{32}$), and 3-block binary CSS code builder.
- [`certify_ag_champions.py`](certify_ag_champions.py): Independent certification suite producing [`champions_ag.json`](champions_ag.json).
- [`ag_distillation_bench.py`](ag_distillation_bench.py): Cultivation and 2-level concatenated factory benchmark producing [`distillation_bench_ag.json`](distillation_bench_ag.json).

---

## 1. Headline Results: Shattering the $\gamma < 0.9983$ Barrier at Tractable Finite Blocklengths

Our Paper 4 flagship `[[7165, 1027, 7]]` achieved $\gamma_T = 0.99828 < 1$ ($d_Z = 7$, pure zero-Clifford $T$). Using explicit finite algebraic-geometry codes over $\mathbb{F}_{64}$ and $\mathbb{F}_{256}$ coupled with exact minimal-rank bilinear multiplication tensors and maximal disjoint-CCZ subrank packing, we construct **6 certified finite binary 3-block transversal-CCZ champions strictly below $\gamma = 0.90$**, reaching **$\gamma_{\text{CCZ}} = 0.7395$ at $n_{\text{CCZ}} = 15{,}000$ ($d_Z \ge 77$)** and **$\gamma_{\text{CCZ}} = 0.6824$ at $n_{\text{CCZ}} = 19{,}776$ ($d_Z \ge 110$)**:

| Code Name | Curve / Field | $g$ | $\mu$ | $p$ | $n_{\text{CCZ}}$ (blk qubits) | $3mN$ compact qubits | $k_{\text{CCZ}}$ (disjoint) | $d_Z$ (proven $\ge$) | $d_X$ ($\ge$) | Overhead $\frac{n_{\text{CCZ}}}{k_{\text{CCZ}}}$ | **$\gamma_{\text{CCZ}}$** | Bonus $\gamma_{\text{MULT}}$ | CCZ Cert Mode |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| *Paper 4 Flagship* | *Triorthogonal $T$* | — | — | — | *7,165* | *7,165* | *1,027* | *7* | *—* | *6.98* | *0.9983* | — | *Exact* |
| **`RS_F256_M256_K50_d36`** | Reed–Solomon / $\mathbb{F}_{256}$ | 0 | 24 | 4 | **4,944** | 4,944 | **200** | **36** | 976 | 24.72 | **0.8951** | 0.3951 | `EXHAUSTIVE_ALL_D3` (direct) |
| **`Herm_F64_H8_K79_d55`** | Hermitian $\mathcal{H}_8$ / $\mathbb{F}_{64}$ | 28 | 15 | 3 | **6,495** | 7,794 | **237** | **55** | 1,470 | 27.41 | **0.8262** | 0.4245 | `EXHAUSTIVE_ALL_D3` (direct) |
| **`Suzuki_F32_S32_K100_d77`** | Suzuki $\mathcal{S}_{32}$ / $\mathbb{F}_{32}$ | 124 | 13 | 3 | **12,012** | 13,860 | **300** | **77** | 2,505 | 40.04 | **0.8495** | 0.5119 | Deductive bit-exact + direct |
| **`AS_F256_z2_K99_d62`** | $z^2+z=x^{17}$ / $\mathbb{F}_{256}$ | 8 | 24 | 4 | **9,912** | 9,912 | **396** | **62** | 1,904 | 25.03 | **0.7802** | 0.3461 | Deductive bit-exact + direct |
| **`AS_F256_z4_L194_K151_d77`** | $z^4+z=x^{17}$ ($L{=}194$) / $\mathbb{F}_{256}$ | 24 | 24 | 4 | **15,000** | 15,000 | **604** | **77** | 2,808 | 24.83 | **0.7395** | 0.3270 | Deductive bit-exact + direct |
| **`AS_F256_z4_full_K200_d110`** | $z^4+z=x^{17}$ (full) / $\mathbb{F}_{256}$ | 24 | 24 | 4 | **19,776** | 19,776 | **800** | **110** | 3,744 | 24.72 | **0.6824** | 0.3012 | Deductive bit-exact + direct |

**Notes on metrics and conventions:**
- Every champion implements **depth-1 purely transversal $\mathrm{CCZ}^{\otimes n_{\text{CCZ}}}$** across 3 binary CSS blocks (each block has $n_{\text{CCZ}} = \mu N$ qubits; total qubits across 3 blocks $= 3 n_{\text{CCZ}}$), inducing **strictly disjoint parallel logical $\mathrm{CCZ}$ gates** with zero cross-terms: $|L_{0,a} \star L_{1,b} \star L_{2,c}|_2 \equiv \delta_{a=b=c} \pmod 2$.
- **$\gamma_{\text{CCZ}} = \log(n_{\text{CCZ}} / k_{\text{CCZ}}) / \log(d_Z)$** is the standard apples-to-apples magic-state distillation exponent (physical $|\mathrm{CCZ}\rangle$ states consumed per distilled logical $|\mathrm{CCZ}\rangle$ state; under catalytic $1\,\mathrm{CCZ} \leftrightarrow 4\,T$ conversion, the $T$-to-$T$ ratio $(4 n_{\text{CCZ}})/(4 k_{\text{CCZ}}) = n_{\text{CCZ}} / k_{\text{CCZ}}$ is identical).
- **Compact self-dual-basis layout ($3mN$ qubits):** In `RS_F256` and `AS_F256_*`, note that $3mN = 24N = n_{\text{CCZ}}$ (total data qubits across all 3 blocks in the compact self-dual basis equals $n_{\text{CCZ}}$ when the $\mu=24$ physical CCZs per coordinate are injected via local depth-constant CNOTs!).
- **Bonus $\gamma_{\text{MULT}} = \log(N/K)/\log(d_Z)$:** If the target algorithm consumes native packed $\mathrm{MULT}_{\mathbb{F}_{2^m}}$ magic states directly (Gong–Pattison–Rall–Wills 2026 style, without subrank projection from $m$ down to $p$), the effective exponent drops to **$0.30\text{--}0.42$**. We keep strict disjoint parallel $\mathrm{CCZ}$ ($\gamma_{\text{CCZ}}$) as our primary headline metric.

---

## 2. Mathematical Construction & Proof Against the Binary Distance Trap

### 2.1 Self-Dual Bases, Minimal Bilinear Multiplication Tensors, and Maximal Subrank Packing

For each $m \in \{2, 3, 4, 5, 6, 8\}$, we construct an explicit self-dual basis $\{e_0, \dots, e_{m-1}\}$ of $\mathbb{F}_{2^m}/\mathbb{F}_2$ satisfying $\mathrm{Tr}(e_i e_j) = \delta_{ij}$, giving a coordinate bijection $\phi: \mathbb{F}_{2^m} \to \mathbb{F}_2^m$ with $\mathrm{Tr}(xy) = \langle \phi(x), \phi(y) \rangle_{\mathbb{F}_2}$ and exact duality $\phi(C)^\perp = \phi(C^\perp)$ for every $\mathbb{F}_{2^m}$-linear code $C \subseteq \mathbb{F}_{2^m}^N$.

We construct explicit minimal-rank binary matrices $A, B, C \in \mathbb{F}_2^{\mu \times m}$ (each of full column rank $m$) satisfying:
$$\mathrm{Tr}(x y z) = \sum_{r=0}^{\mu - 1} (A \phi(x))_r (B \phi(y))_r (C \phi(z))_r \pmod 2 \qquad \forall x, y, z \in \mathbb{F}_{2^m},$$
together with explicit maximal disjoint-CCZ subrank bases $(U, V, W)$ of size $p(m) = \lfloor (m+1)/2 \rfloor$ (achieving the exact theoretical upper bound $2p - 1 \le m$, proved by $\dim \mathrm{span}\{u_r v_s : r \ne s\} \ge p - 1$ inside $\mathbb{F}_{2^m}$):

| Field | $m$ | Minimal $\mu$ | Tensor Construction | Maximal $p(m)$ | $\mu / p$ | Verified Subrank Basis $(U, V, W)$ |
|---|---:|---:|---|---:|---:|---|
| $\mathbb{F}_4$ | 2 | **3** | Symmetric Karatsuba ($A=B=C$) | **1** | 3.000 | `([1], [3], [1])` |
| $\mathbb{F}_8$ | 3 | **6** | Degree-2 Karatsuba mod $t^3+t+1$ | **2** | 3.000 | `U=V=W=[1, 6]` |
| $\mathbb{F}_{16}$ | 4 | **9** | Nested $\mathbb{F}_{16}/\mathbb{F}_4/\mathbb{F}_2$ ($3 \times 3$) | **2** | 4.500 | `U=V=W=[15, 9]` |
| $\mathbb{F}_{32}$ | 5 | **13** | Exact Montgomery 5-term mod $t^5+t^2+1$ | **3** | 4.333 | `U=V=W=[1, 4, 22]` |
| $\mathbb{F}_{64}$ | 6 | **15** | Exact Lagrange/CRT on $\mathbb{P}^1(\mathbb{F}_4)$ ($5 \times 3$) | **3** | 5.000 | `U=V=W=[10, 49, 6]` |
| $\mathbb{F}_{256}$ | 8 | **24** | Exact CRT on $\mathbb{P}^1(\mathbb{F}_4)$ + deg-2 place ($8 \times 3$) | **4** | 6.000 | `U=V=W=[200, 131, 229, 84]` |

**Method 2 Algebraic No-Go for Single-Block Symmetric $T$ at $m \ge 3$:**
For a single-block binary triorthogonal $T$-code formed by $\tilde{A}(C)$, one requires a totally symmetric decomposition $A = B = C$. Over $\mathbb{F}_2$, $\sum_r (A x)_r^3 = \sum_r (A x)_r \pmod 2$ is **strictly linear** in $x$, whereas $\mathrm{Tr}_{\mathbb{F}_{2^m}/\mathbb{F}_2}(x^3)$ has algebraic degree 2 (nonlinear) for all $m \ge 3$. Only $m = 2$ ($\mathbb{F}_4$, where $\mathrm{Tr}(x^3) \equiv 0$) admits $A = B = C$, verified in `build_f4_1block_triorthogonal_demo()` on Hermitian $\mathcal{H}_2$ (yielding a $4 \times 24$ binary matrix with all weights, pairwise overlaps, and triple overlaps even). For $m \ge 3$, 3-block transversal $\mathrm{CCZ}$ with asymmetric $(A, B, C)$ completely bypasses this obstruction.

### 2.2 Zero-Gap Canonical Differentials & Fiber-Subset Artin–Schreier Curves

For every smooth plane Artin–Schreier / Hermitian curve $y^{d_y} + y = x^{d_x}$ over $\mathbb{F}_{2^m}$ ($d_y = 2^a$, $\gcd(d_y, d_x) = 1$, genus $g = (d_y - 1)(d_x - 1)/2$), $\partial/\partial y = 1 \ne 0$ at all affine points, so $\mathrm{div}(dx) = (2g - 2) P_\infty$. For **any** subset $X \subseteq \mathbb{F}_{2^m}$ of $L$ splitting $x$-values ($M = d_y L$ affine points), the differential
$$\omega = \frac{dx}{\prod_{a \in X} (x - a)}$$
has simple poles at all $M$ points with explicit nonzero residues $\lambda(x, y) = \prod_{a \in X \setminus \{x\}} (x - a)^{-1} \in \mathbb{F}_{2^m}^*$ and $\mathrm{ord}_\infty(\omega) = M + 2g - 2$. By the Residue Theorem:
$$\sum_{P \in \text{fiber}(X)} \lambda_P f(P) = 0 \qquad \forall f \in \mathcal{L}((M + 2g - 2) P_\infty),$$
with **zero gap** between $R_{\max} = M + 2g - 2$ and $M + 2g - 2$. This allows exact tuning of $n_{\text{CCZ}} = 24(4L - K) \le 15{,}000$ on $z^4 + z = x^{17}$ over $\mathbb{F}_{256}$ ($g = 24$, $L = 194 \implies M = 776, K = 151, N = 625, n_{\text{CCZ}} = 15{,}000, d_Z \ge 77, \gamma_{\text{CCZ}} = 0.7395$) without sacrificing a single point of Goppa distance!

### 2.3 Ironclad Proof of Binary Distance $d_Z^{\text{bin}} \ge d_q(S^\perp) \ge r - K - 2g + 2$ (Zero Kernel-Cancellation Trap!)

Let $A_b \in \mathbb{F}_2^{\mu \times m}$ ($b \in \{0, 1, 2\}$) have full column rank $m$, with left-inverse $A_b^\dagger \in \mathbb{F}_2^{m \times \mu}$ ($A_b^\dagger A_b = I_m$) and local parity-check matrix $P_{A_b} \in \mathbb{F}_2^{(\mu - m) \times \mu}$ ($\ker P_{A_b} = \mathrm{Im}\, A_b$, hence $\mathrm{rowsp}(P_{A_b}) = \mathrm{Im}(A_b)^\perp = \ker(A_b^T)$).

In our binary CSS code on $n = \mu N$ qubits per block:
- $H_{X,b} = G_{S_b}^\phi (I_N \otimes A_b^T)$, where $S_b = \mathrm{diag}(\lambda^{(b)}) \cdot \mathrm{ev}_P(\mathcal{L}(r P_\infty - \sum_{i=1}^K Q_i)) \subseteq \mathbb{F}_q^N$.
- $H_{Z,b}$ stacks: (i) $I_N \otimes P_{A_b}$ ($N(\mu - m)$ local checks), (ii) $H_{C_b}^\phi (I_N \otimes A_b^\dagger)$ (global $C_b^\perp$ checks), and (iii) $(m - p)K$ gauge-fixing Z-checks restricting the message at each $Q_i$ to the $p$-dimensional subrank subspace $U_b$.

**Theorem (Binary Z-Distance):** *Every nontrivial binary Z-logical $e \in \ker(H_{X,b}) \setminus \mathrm{rowsp}(H_{Z,b})$ satisfies $|e|_2 \ge d_q(S_b^\perp) \ge r - K - 2g + 2$.*

**Proof:**
1. Since $e \in \ker(H_{X,b})$, $G_{S_b}^\phi (I_N \otimes A_b^T) e = 0$, so $x := \phi^{-1}((I_N \otimes A_b^T) e) \in S_b^\perp$.
2. Could $x = 0$ (the classic kernel-cancellation trap)? If $x = 0$, then $A_b^T e^{(j)} = 0$ for every coordinate $j \in \{1, \dots, N\}$, so $e^{(j)} \in \ker(A_b^T) = \mathrm{rowsp}(P_{A_b})$, which implies $e \in \mathrm{rowsp}(I_N \otimes P_{A_b}) \subseteq \mathrm{rowsp}(H_{Z,b})$ — contradicting $e \notin \mathrm{rowsp}(H_{Z,b})$!
3. Therefore $x \in S_b^\perp \setminus \{0\}$ is **strictly nonzero**. Since $3r \le R_{\max} = M + 2g - 2$ and $r - K > 2g - 2$, exact dimension counting and the zero-gap Residue Theorem give $S_b^\perp = \mathrm{diag}(\tilde\lambda^{(b)}) \cdot \mathrm{ev}_P(\mathcal{L}((R_{\max} - r) P_\infty))$ (verified computationally for every block of every code in `certify_ag_champions.py` via exact $\mathbb{F}_q$ orthogonality and $\mathrm{rank}_{\mathbb{F}_q}(S_b) + \mathrm{rank}_{\mathbb{F}_q}(S_b^{\perp,\text{RR}}) = N$).
4. Any nonzero function in $\mathcal{L}((R_{\max} - r) P_\infty)$ has at most $R_{\max} - r$ zeros, so $|x|_q \ge N - (R_{\max} - r) = r - K - 2g + 2$.
5. Every coordinate $j$ with $x_j \ne 0$ satisfies $A_b^T e^{(j)} = \phi(x_j) \ne 0 \implies e^{(j)} \ne 0 \implies |e^{(j)}|_2 \ge 1$. Hence $|e|_2 = \sum_{j=1}^N |e^{(j)}|_2 \ge |x|_q \ge r - K - 2g + 2$. $\square$

---

## 3. Computational Certification & CP-SAT / MITM Exact Cross-Checks

All 13 codes in [`champions_ag.json`](champions_ag.json) passed **every** check in [`certify_ag_champions.py`](certify_ag_champions.py) (total runtime 650.35s):
- **Prover sanity test:** OR-Tools CP-SAT certified `[[15, 1, 3]]` at `d_Z_exact = 3 (OPTIMAL)`.
- **Exact CP-SAT & MITM low-weight cross-checks (confirming zero kernel-cancellation trap):**
  - `RS_F8_M8_K1_d3` ($n_{\text{CCZ}} = 42, k_{\text{CCZ}} = 2, d_{\text{RR}} = 3$): CP-SAT **`d_Z = [3, 3, 3] OPTIMAL`** across all 3 blocks!
  - `RS_F16_M16_K2_d4` ($n_{\text{CCZ}} = 126, k_{\text{CCZ}} = 4, d_{\text{RR}} = 4$): CP-SAT **`d_Z = [4, 4, 4] OPTIMAL`** across all 3 blocks!
  - `Herm_F16_L9_K1_d4` ($n_{\text{CCZ}} = 315, k_{\text{CCZ}} = 2, g = 6, d_{\text{RR}} = 4$): 100% exhaustive meet-in-the-middle check over all $\sum_{w=1}^4 \binom{315}{w} \approx 4.09 \times 10^8$ weight-$\le 4$ supports proved **`d_Z >= [5, 5, 5]`** (strictly exceeding $d_{\text{RR}} = 4$!).
- **CSS orthogonality & exact binary ranks:** Verified $(H_X H_Z^T) \bmod 2 = 0$, $(H_X L_Z^T) \bmod 2 = 0$, $(L_X H_Z^T) \bmod 2 = 0$, $(L_X L_Z^T) \bmod 2 = I_k$, and $\mathrm{rank}(H_X) + \mathrm{rank}(H_Z) + k = n$ on all $13 \times 3 = 39$ binary blocks.
- **100% exhaustive binary transversal-CCZ stabilizer invariance:**
  - Direct brute-force $n$-column binary verification over **all $D^3$ triples** (`EXHAUSTIVE_ALL_D3`) passed on all 9 codes with $n \le 6{,}500$, including **`RS_F256_M256_K50_d36`** ($n = 4{,}944, D = 480$, $1.106 \times 10^8$ direct triples) and **`Herm_F64_H8_K79_d55`** ($n = 6{,}495, D = 729$, $3.874 \times 10^8$ direct triples).
  - Bit-exact deductive exhaustive verification over all $D^3$ triples (recovering $X_b$ from binary $B_b$, verifying bit-for-bit reconstruction, checking all $m^3$ tensor triples, all $d_{\text{fq}}^3$ $\mathbb{F}_q$-codeword triples, and all $p^3$ subrank triples) PLUS direct $n$-column checks on all $k_{\text{CCZ}}$ logical diagonals and 5,000 random triples passed on all 4 largest codes ($n = 9{,}912 \text{ to } 19{,}776$).

---

## 4. Distillation & Cultivation Benchmarks (Conservative Binomial Tail Bounds)

Because our AG codes are explicit $\mathbb{F}_{2^m}$-linear algebraic-geometry codes, they support polynomial-time bounded-distance syndrome decoding up to the Feng–Rao / error-correcting-pairs radius $t_{\text{FR}} = \lfloor (d_Z - 1 - g)/2 \rfloor$ (Berlekamp–Massey $(d_Z - 1)/2$ for Reed–Solomon $g=0$):
- Any physical Z-error pattern of weight $\le t \le t_{\text{FR}}$ is **corrected** ($P_{\text{acc}} \ge \Pr[\mathrm{Bin}(n_{\text{CCZ}}, p_{\text{in}}) \le t] \approx 0.996\text{--}1.000$), eliminating the exponential post-selection collapse of large $t=0$ codes!
- By the triangle inequality, an undetected logical error requires at least $d_{\text{eff}} = d_Z - t$ physical $|\mathrm{CCZ}\rangle$ failures, yielding the **100% conservative binomial tail upper bound** $P_{\text{blk}} \le \Pr[\mathrm{Bin}(n_{\text{CCZ}}, p_{\text{in}}) \ge d_Z - t] / P_{\text{acc}}$.

### 4.1 Regime 1: Single-Round Cultivation & High-Noise Active-Decoded Factories ($p_{\text{in}} \in [10^{-6}, 10^{-3}]$)

| Input $p_{\text{in}}$ | `[[7165,1027,7]]` ($T$, $t=0$) | `[[15,1,3]]^2` ($T$) | **`Herm_F64_H8`** ($d{\ge}55, t_{\text{FR}}{=}13$) | **`AS_F256_z2`** ($d{\ge}62, t_{\text{FR}}{=}26$) | **`AS_F256_z4_L194`** ($d{\ge}77, t_{\text{FR}}{=}26$) | **`AS_F256_z4_full`** ($d{\ge}110, t_{\text{FR}}{=}42$) |
|---|---|---|---|---|---|---|
| **$10^{-6}$** | $7.03$ T/T ($P_{\text{blk}} \le 10^{-18.7}$) | $225.0$ T/T ($10^{-47.8}$) | **$27.41$** CCZ/CCZ ($t{=}1, 10^{-189.6}$) | **$25.03$** ($t{=}1, 10^{-206.0}$) | **$24.84$** ($t{=}1, 10^{-250.0}$) | **$24.72$** ($t{=}1, 10^{-362.0}$) |
| **$10^{-5}$** | $7.49$ T/T ($10^{-11.7}$) | $225.0$ T/T ($10^{-38.8}$) | **$27.46$** ($t{=}1, 10^{-135.6}$) | **$25.15$** ($t{=}1, 10^{-145.1}$) | **$24.85$** ($t{=}2, 10^{-171.3}$) | **$24.75$** ($t{=}2, 10^{-250.3}$) |
| **$10^{-4}$** | $14.28$ T/T ($P_{\text{acc}}{=}48.8\%, 10^{-4.7}$) | $225.3$ T/T ($10^{-29.8}$) | **$27.53$** ($t{=}3, P_{\text{acc}}{=}99.6\%, 10^{-78.0}$) | **$25.12$** ($t{=}4, 99.6\%, 10^{-79.1}$) | **$24.95$** ($t{=}5, 99.6\%, 10^{-91.8}$) | **$24.83$** ($t{=}6, 99.6\%, 10^{-136.2}$) |
| **$3\times 10^{-4}$** | $59.88$ T/T ($P_{\text{acc}}{=}11.7\%, 10^{-1.3}$) | $226.0$ T/T ($10^{-25.5}$) | **$27.51$** ($t{=}6, 99.6\%, 10^{-49.5}$) | **$25.12$** ($t{=}8, 99.6\%, 10^{-47.1}$) | **$24.89$** ($t{=}11, 99.8\%, 10^{-51.6}$) | **$24.80$** ($t{=}13, 99.7\%, 10^{-79.6}$) |
| **$10^{-3}$** | *Collapsed* ($P_{\text{acc}}{=}0.08\%$) | $228.4$ T/T ($10^{-20.8}$) | **$27.60$** ($t{=}13, 99.3\%, 10^{-19.8}$) | **$25.04$** ($t{=}22, 99.97\%, 10^{-12.3}$) | **$24.92$** ($t{=}26, 99.7\%, 10^{-12.6}$) | **$24.82$** ($t{=}32, 99.6\%, 10^{-22.4}$) |

*Key insight on Suzuki $\mathcal{S}_{32}$:* Although `Suzuki_F32_S32_K100_d77` achieves $\gamma_{\text{CCZ}} = 0.8495$ with $d_Z \ge 77$, its high genus $g = 124 > d_Z$ drives the basic Feng–Rao radius to $t_{\text{FR}} = 0$, restricting it to pure post-selection (unless Guruswami–Sudan list decoding is used). By contrast, our low-genus maximal Artin–Schreier curves ($g = 8, 24$) and Hermitian $\mathcal{H}_8$ ($g = 28$) retain large $t_{\text{FR}} = 13\text{--}42$, sustaining **$>99.3\%$ acceptance all the way up to $p_{\text{in}} = 10^{-3}$ in ONE single round!**

### 4.2 Regime 2: 2-Level Concatenated Factories (`8T -> CCZ` + AG Champion) vs `[[15, 1, 3]]^2`

Feeding Gidney–Fowler `8T -> CCZ` ($p_{\text{CCZ},1} = 28 p_T^2$) into our AG champions yields total input $|T\rangle$ cost per output $|\mathrm{CCZ}\rangle$ (and per equivalent $|T\rangle$ via $1\,\mathrm{CCZ} \leftrightarrow 4\,T$):

| Input $p_T$ | `[[15,1,3]]^2` (T/T \| T/CCZ eq \| $P_{\text{out}}$) | `8T->CCZ` + **`Herm_F64_H8`** | `8T->CCZ` + **`AS_F256_z4_L194`** | `8T->CCZ` + **`AS_F256_z4_full`** | Overhead Gain vs `15^2` |
|---|---|---|---|---|---|
| **$10^{-4}$** | $225.3$ T/T \| $901.4$ \| $10^{-29.8}$ | $54.95$ T/eqT \| $219.8$ \| $\le 10^{-223.9}$ | **$49.92$** T/eqT \| **$199.7$** \| $\le 10^{-296.3}$ | **$49.48$** T/eqT \| **$197.9$** \| $\le 10^{-422.3}$ | **$4.55\times$ cheaper** |
| **$10^{-3}$** | $228.4$ T/T \| $913.6$ \| $10^{-20.8}$ | $55.30$ T/eqT \| $221.2$ \| $\le 10^{-109.0}$ | **$50.11$** T/eqT \| **$200.5$** \| $\le 10^{-135.7}$ | **$49.96$** T/eqT \| **$199.9$** \| $\le 10^{-199.9}$ | **$4.57\times$ cheaper** |
| **$3\times 10^{-3}$** | $235.4$ T/T \| $941.5$ \| $10^{-16.5}$ | $56.23$ T/eqT \| $224.9$ \| $\le 10^{-53.1}$ | **$50.97$** T/eqT \| **$203.9$** \| $\le 10^{-57.5}$ | **$50.74$** T/eqT \| **$203.0$** \| $\le 10^{-87.8}$ | **$4.64\times$ cheaper** |
| **$5\times 10^{-3}$** | $242.6$ T/T \| $970.3$ \| $10^{-14.5}$ | $57.20$ T/eqT \| $228.8$ \| $\le 10^{-27.5}$ | **$51.85$** T/eqT \| **$207.4$** \| $\le 10^{-22.9}$ | **$51.69$** T/eqT \| **$206.8$** \| $\le 10^{-38.2}$ | **$4.69\times$ cheaper** |
| **$10^{-2}$** | **$261.8$ T/T \| $1047.0$ \| $10^{-11.8}$** | *Above $t_{\text{FR}}$ threshold* ($p_1 = 2.8\times 10^{-3}$) | *Above $t_{\text{FR}}$ threshold* | *Above $t_{\text{FR}}$ threshold* | *Use `15-to-1` at L1* |

**Honest Operating Boundary:** Across $p_T \in [10^{-6}, 5 \times 10^{-3}]$, our 2-level `8T->CCZ + AG` factories are **$4.55\times\text{--}4.69\times$ cheaper** than `[[15, 1, 3]]^2` while suppressing block logical errors to $\le 10^{-23}\text{--}10^{-422}$! At $p_T = 10^{-2}$, Level-1 `8T->CCZ` outputs $p_{\text{CCZ},1} = 2.8 \times 10^{-3}$, which exceeds the Feng–Rao decoding threshold $t_{\text{FR}} / n_{\text{CCZ}} \approx 0.0020$ of these finite codes (at $p_T = 10^{-2}$, using `[[15, 1, 3]]` at Level 1 gives $p_1 = 3.5 \times 10^{-5}$, restoring $P_{\text{acc}} > 99.9\%$ and $P_{\text{blk}} < 10^{-130}$).

---

## 5. Limitations & Open Engineering Directions

1. **Non-LDPC Check Weights:** Algebraic-geometry codes have dense parity-check matrices ($O(n)$ stabilizer weight), just like Bravyi–Haah and Paper 4 triorthogonal codes; they are magic-state **distillation** codes (executed fault-tolerantly on top of an inner surface/qLDPC memory code via lattice surgery or Clifford encoding), not standalone qLDPC memories.
2. **Exact vs Lower-Bound Distance for Large $n$:** For $n \ge 531$, $d_Z \ge d_{\text{RR}}$ is an exact analytic lower bound (verified tight on `RS_F8`, `RS_F16` via CP-SAT and conservative by $\ge 1$ on `Herm_F16_L9` via MITM); actual binary distances may slightly exceed $d_{\text{RR}}$, making our $\gamma_{\text{CCZ}}$ and $P_{\text{blk}}$ numbers strictly conservative.
3. **Decoding Circuit Cost:** Active Feng–Rao / Berlekamp–Massey decoding requires classical syndrome processing (fast $O(N^2)$ polynomial-time arithmetic over $\mathbb{F}_{64}/\mathbb{F}_{256}$) and Pauli-Z frame updates (purely classical Pauli frame tracking — zero extra quantum gates!).
