# Track 1 Report: Cyclic, Extended-Cyclic, Trace-Projected Constacyclic & F_64 AG Subfield Subcodes over F_8

**Target:** Open Question #1 of Gong, Pattison, Rall & Wills (`arXiv:2608.09727v1`, Aug 2026) — finite-length $\mathbb{F}_8$-linear twisted 3-orthogonal CSS codes for transversal single-qudit $U_7$ (`CCZ -> CCZ`) magic state distillation.

## 1. Headline Breakthroughs vs. Gong et al. (`arXiv:2608.09727v1` Table 1)

| Distance $d_Z$ | Gong et al. Table 1 Best | **Track 1 New Record(s)** | Gain / Milestone |
| :---: | :--- | :--- | :--- |
| **3** | `24 -> 4` (rate `0.1667` = `1/6`, fp `21`, $\gamma=1.631$) | `[[109, 19, 3]]_8` (rate `0.1743` = `1/5.74`, fp `87`, $\gamma=1.590$); `fp<=75`: `[[106, 17, 3]]_8` (rate `0.1604` = `1/6.24`, fp `75`, $\gamma=1.666$) | **Beats `1/6` rate** via cyclic & trace-projected constacyclic codes |
| **4** | `64 -> 8` (rate `0.1250` = `1/8`, fp `39`, $\gamma=1.500$) | `[[58, 8, 4]]_8` (rate `0.1379` = `1/7.25`, fp `39`, $\gamma=1.429$) | **STRICTLY DOMINATES `64->8`** (fewer input CCZs, same $k=8$, same fp `39`, `+10.3%` rate, $\gamma=1.429 < 1.500$!) |
| **5** | *None exist in arXiv:2608.09727v1* | `[[62, 4, 5]]_8` (rate `0.0645` = `1/15.50`, fp `39`, $\gamma=1.703$); ultra-low fp: `[[65, 1, 5]]_8` (rate `0.0154` = `1/65.00`, fp `27`, $\gamma=2.594$) | **Explicit compact $d=5$ `CCZ->CCZ` codes beyond Table 1** (`fp=39` and `fp=27` $\ll 75$) |
| **6** | *None exist in arXiv:2608.09727v1* | `[[71, 3, 6]]_8` (rate `0.0423` = `1/23.67`, fp `39`, $\gamma=1.766$); ultra-low fp: `[[72, 1, 6]]_8` (rate `0.0139` = `1/72.00`, fp `36`, $\gamma=2.387$) | **Explicit compact $d=6$ `CCZ->CCZ` codes beyond Table 1** (`fp=39` and `fp=36` $\ll 75$) |
| **7** | *None exist in arXiv:2608.09727v1* | `[[73, 1, 7]]_8` (rate `0.0137` = `1/73.00`, fp `39`, $\gamma=2.205$) | **Explicit compact exact $d=7$ `CCZ->CCZ` code beyond Table 1** |

## 2. Full Certified Track 1 Pareto Table

Every code below is 100% independently verified for: (i) full $\mathbb{F}_8$-rank, (ii) exact twisted 3-orthogonality with uniform all-ones metric $\Gamma=(1,\dots,1), \beta=1, \tau=(1,\dots,1)$, (iii) independent binarized qubit-level transversal gate verification in Gong et al.'s self-dual normal basis (Eq. 46–47): physical transversal $U_7^{\otimes n} = (X^{\otimes 3}\mathrm{CCZ}X^{\otimes 3})^{\otimes n}$ implements exact logical $U_7^{\otimes k}$ with **zero** Clifford correction, whereas bare physical $\mathrm{CCZ}^{\otimes n}$ implements exact logical $\mathrm{CCZ}^{\otimes k}$ up to an explicit diagonal Clifford (`Z`/`CZ`) correction certified for every matrix in `audit/clifford_and_gate_certificates.json` (preserving the $Z$-fault accounting identically), and (iv) certified $d_Z$ via exact C meet-in-the-middle (`libmitm_f8.dll`) + explicit logical-$Z$ witness verification.

| Protocol Name | $n$ | $k$ | $r$ | $d_Z$ (Status) | $d_X$ LB | Rate $k/n$ | Overhead $n/k$ | $\gamma$ | Uncomp. fp | Comp. fp UB | Family |
| :--- | ---: | ---: | ---: | :---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `ext_cyclic_N127_m29_bch7_d3` | 109 | 19 | 10 | **3** (EXACT) | $\ge$9 | 0.1743 | 5.74 | 1.590 | 87 | 87 | `ext_cyclic_N127_m29_bch7` |
| `trace_proj_constacyc_N217_d3` | 106 | 18 | 8 | **3** (EXACT) | $\ge$12 | 0.1698 | 5.89 | 1.614 | 78 | 78 | `trace_proj_constacyc_N217` |
| `trace_proj_constacyc_N217_d3_fp75` | 106 | 17 | 8 | **3** (EXACT) | $\ge$12 | 0.1604 | 6.24 | 1.666 | 75 | 75 | `trace_proj_constacyc_N217` |
| `ext_cyclic_N65_m13_d3` | 57 | 9 | 4 | **3** (EXACT) | $\ge$16 | 0.1579 | 6.33 | 1.680 | 39 | 39 | `ext_cyclic_N65_m13` |
| `trace_proj_constacyc_N63_d3` | 32 | 4 | 5 | **3** (EXACT) | $\ge$7 | 0.1250 | 8.00 | 1.893 | 27 | 21 | `trace_proj_constacyc_N63` |
| `ext_cyclic_N27_d3` | 25 | 3 | 4 | **3** (EXACT) | $\ge$7 | 0.1200 | 8.33 | 1.930 | 21 | 18 | `ext_cyclic_N27` |
| `ext_cyclic_N9_baseline_d3` | 9 | 1 | 2 | **3** (EXACT) | $\ge$7 | 0.1111 | 9.00 | 2.000 | 9 | 9 | `ext_cyclic_N9_baseline` |
| `ext_cyclic_N65_m13_d4` | 58 | 8 | 5 | **4** (EXACT) | $\ge$16 | 0.1379 | 7.25 | 1.429 | 39 | 39 | `ext_cyclic_N65_m13` |
| `ext_cyclic_N65_m9_d4` | 64 | 2 | 7 | **4** (EXACT) | $\ge$46 | 0.0312 | 32.00 | 2.500 | 27 | 27 | `ext_cyclic_N65_m9` |
| `ext_cyclic_N65_m13_d5` | 62 | 4 | 9 | **5** (EXACT) | $\ge$17 | 0.0645 | 15.50 | 1.703 | 39 | 39 | `ext_cyclic_N65_m13` |
| `std_cyclic_N73_m12_fp36_d5` | 70 | 3 | 9 | **5** (EXACT) | $\ge$22 | 0.0429 | 23.33 | 1.957 | 36 | 36 | `std_cyclic_N73_m12_fp36` |
| `ext_cyclic_N73_m10_fp30_d5` | 72 | 2 | 8 | **5** (EXACT) | $\ge$45 | 0.0278 | 36.00 | 2.227 | 30 | 30 | `ext_cyclic_N73_m10_fp30` |
| `ext_cyclic_N65_m9_d5` | 65 | 1 | 8 | **5** (EXACT) | $\ge$47 | 0.0154 | 65.00 | 2.594 | 27 | 27 | `ext_cyclic_N65_m9` |
| `ext_N73_k3_d6` | 71 | 3 | 10 | **6** (EXACT) | $\ge$20 | 0.0423 | 23.67 | 1.766 | 39 | 39 | `ext_N73` |
| `std_cyclic_N73_m12_fp36_d6` | 72 | 1 | 11 | **6** (EXACT) | $\ge$24 | 0.0139 | 72.00 | 2.387 | 36 | 36 | `std_cyclic_N73_m12_fp36` |
| `ext_cyclic_N73_m13_v1_d7` | 73 | 1 | 12 | **7** (EXACT) | $\ge$20 | 0.0137 | 73.00 | 2.205 | 39 | 39 | `ext_cyclic_N73_m13_v1` |

## 3. New Algebraic Techniques Introduced in Track 1

### 3.1 Extended Cyclic Twisted 3-Orthogonal Codes ($N+1$)

For any odd $N$, an $\mathbb{F}_8$-linear cyclic code $C(J)$ with $J \subset \mathbb{Z}_N$ closed under $\times 8 \pmod N$ satisfies $\sum_{i=0}^{N-1} g_a^4 g_b^2 g_c = 0$ iff $0 \notin (4J + 2J + J) \pmod N$, which forbids $0 \in J$. Appending a parity coordinate $\infty$ where $v_0(\infty)=1$ and $v_a(\infty)=0$ ($a\neq 0$) cancels the $a=b=c=0$ term ($N+1 \equiv 0 \pmod 2$), allowing $0 \in J$ for $+1$ free dimension and $+1$ BCH/dual distance. Using OR-Tools CP-SAT with **anti-periodicity constraints** and **multiplier-automorphism blocking cuts** uncovered non-BCH aperiodic extended cyclic codes—most notably at **$N = 65 = |\mathrm{PG}(1, \mathbb{F}_{64})|$** ($Q^-(3,8)$ ovoid length, `L=66, m=13, d_perp=6`, yielding **`[[58, 8, 4]]_8`**, **`[[62, 4, 5]]_8`** at `fp=39`, and `m=9` yielding **`[[65, 1, 5]]_8`** at `fp=27`) and **$N = 73 = |\mathrm{PG}(2, \mathbb{F}_8)|$** (`L=74, m=13, d_perp >= 7`, yielding **`[[71, 3, 6]]_8`** at `fp=39`, plus **`[[72, 1, 6]]_8`** at `fp=36`), as well as the binary-weight Mersenne family **$N = 127 = 2^7 - 1$** ($J = \{x : w_2(x) \le 2\}$, `L=128, m=29, d_perp >= 8`, yielding **`[[109, 19, 3]]_8`** and **`d=7`**).

### 3.2 Trace Projection Theorem (Non-Uniform Metric $\to$ All-Ones Metric!)

**Theorem:** If $C \subset \mathbb{F}_8^N$ satisfies $\sum_{i=1}^N \Gamma_i c_{1,i}^4 c_{2,i}^2 c_{3,i} = 0$ for an arbitrary non-uniform weight $\Gamma \in (\mathbb{F}_{2^s}^*)^N$, then because $x_i^7 \in \{0, 1\} = \mathbb{F}_2$ for all $x_i \in \mathbb{F}_8$, for EVERY $\beta \in \mathbb{F}_{2^s}^*$ restricting $C$ to $S_1(\beta) = \{i : \operatorname{Tr}_{\mathbb{F}_{2^s}/\mathbb{F}_2}(\beta \Gamma_i) = 1\}$ yields an **exact all-ones ($\Gamma = \mathbf{1}$) twisted 3-orthogonal space** (by uniqueness of reduced polynomials of degree $\le 7$ in each variable over $\mathbb{F}_8$).

Applying this to weighted cyclic codes of length $N = 7M$ with $\Gamma_i = \alpha^i$ (forbidding $-N/7 \notin 4J+2J+J$) projects length $7M \to 4M$. At $N = 217 = 7 \times 31$, this yields an all-ones even space of length $L = 124$, $m = 26$, $d^\perp \ge 6$, puncturing directly to **`[[106, 18, 3]]_8`** (rate `0.1698 > 1/6`) and **`d = 5, 6`** codes!

### 3.3 Logical Gauging for Strict `fp <= 75` Footprint Control

Deleting $t$ rows from $G_1$ while keeping $G_0$ fixed strictly preserves twisted 3-orthogonality, reduces spatial footprint by $3t$ qubits, and can only keep or increase $d_Z$ (since $G'^{\perp} \supset G^\perp$ turns $Z$-errors affecting only deleted logicals into trivial $Z$-stabilizers).


## 4. Computational Census for Open Question #1 (Last Sentence): 1-Point Subfield Subcodes $C|_{\mathbb{F}_8}$ of $\mathbb{F}_{64}$ Maximal Curves

We constructed 7 maximal curves over $\mathbb{F}_{64}$ from Table 4 of `arXiv:2608.09727v1` ($g \in \{1, 2, 3, 4, 7, 12, 28\}$, including the genus-12 Hermitian quotient $z^4+z^2+z=x^9$ with $N_{\text{aff}}=256$ and the genus-28 Hermitian curve $y^8+y=x^9$ with $N_{\text{aff}}=512$) and computed the exact 1-point subfield subcodes $C_L(D, rQ_\infty) \cap \mathbb{F}_8^{N_{\text{aff}}}$ up to the twisted-3-orthogonality pole cutoff $r_{\max} = \lfloor (N_{\text{aff}}+2g-2)/7 \rfloor$, along with selected 2-point divisors and monomial twists $\operatorname{diag}(x^s) C_L(D, rQ_\infty) \cap \mathbb{F}_8^{N_{\text{aff}}}$ for $g \in \{1,2,3,4\}$ (full data in `ag_f64_subfield_analysis.json`):

| $\mathbb{F}_{64}$ Maximal Curve | $g$ | $N_{\text{aff}}$ | $r_{\max}$ | $\dim_{\mathbb{F}_{64}}$ | $\dim_{\mathbb{F}_8}(C \cap \mathbb{F}_8^N)$ | Unique Proj. Cols | Exact $d^\perp$ | Explicit $\mathbb{F}_8$ Subfield Basis (pole $\le r_{\max}$) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :--- |
| `g1_y2+y=x3+c` | 1 | 80 | 11 | 11 | **1** | 1 | **2** | $\{1\}$ |
| `g2_y2+y=1x5+1x3+1x+8` | 2 | 96 | 14 | 13 | **1** | 1 | **2** | $\{1\}$ |
| `g3_y4+y=x3+0` | 3 | 112 | 16 | 14 | **1** | 1 | **2** | $\{1\}$ |
| `g4_y2+y=x9+0` | 4 | 128 | 19 | 16 | **4** | 64 | **2** | $\{1,\; x+x^8,\; x^9,\; (w+1)x+wx^8\}$ |
| `g7_y8+y=x3+0` | 7 | 176 | 26 | 20 | **3** | 64 | **2** | $\{1,\; x^3,\; y+wx^3\}$ ($w^2+w+1=0 \Rightarrow w^8+w=1$) |
| `g12_z4+z2+z=x9` | 12 | 256 | 39 | 28 | **4** | 64 | **2** | $\{1,\; x+x^8,\; x^9,\; (w+1)x+wx^8\}$ |
| `g28_Hermitian_y8+y=x9` | 28 | 512 | 80 | 53 | **7** | 512 | **3** | $\{1,\; x+x^8,\; x^9,\; (w+1)x+wx^8,\; y+wx^9,\; x^{10}+xy+x^8y,\; (w+1)x^{10}+(w+1)xy+wx^8y\}$ |

**Scope of the Obstruction (Specific Checked Evaluation Spaces):** Across all seven 1-point evaluation spaces $C_L(D, rQ_\infty) \cap \mathbb{F}_8^{N_{\text{aff}}}$ ($r \le r_{\max}$) above—and the checked 2-point and monomial-twist variants for $g \in \{1,2,3,4\}$—no code achieves $d^\perp \ge 4$ (and hence puncturing yields at best $d_Z \le 2$):
- On $g \in \{1, 2, 3\}$, only constants lie in $C_L(D, r_{\max} Q_\infty) \cap \mathbb{F}_8^N$ ($\dim_{\mathbb{F}_8} = 1$, $d^\perp = 2$).
- On $g = 4$ ($y^2+y=x^9$) and $g = 12$ ($z^4+z^2+z=x^9$, which has uniform residue $\Gamma = \mathbf{1}$ and 0 twisted 3-orthogonality violations), the $\mathbb{F}_8$-valued functions inside $\mathcal{L}(r_{\max} Q_\infty)$ depend only on $x$, giving `uniq_proj_cols = 64 < N` and $d^\perp = 2$.
- On $g = 7$ ($y^8+y=x^3$), $y + w x^3$ (pole order $24 \le r_{\max}=26$, where $w \in \mathbb{F}_{64}$ satisfies $w^8+w=1$) **does** lie inside the pole cutoff and separates every split $y$-fiber; however, the full 3-dimensional $\mathbb{F}_8$-basis $\{1, x^3, y+wx^3\}$ is invariant under $x \mapsto \zeta x$ ($\zeta^3=1$), leaving `uniq_proj_cols = 64 < 176` and $d^\perp = 2$.
- On the $g = 28$ Hermitian curve ($y^8+y=x^9$, $N_{\text{aff}}=512, r_{\max}=80$), the 7-dimensional $\mathbb{F}_8$-basis above (all having pole order $\le 80$; note $y^9$ has pole order $81 > r_{\max}$ and does not appear) separates all 512 points via $y + w x^9$ and its products with $x, x^8$, yet exact inspection gives $d^\perp = 3$ (puncturing yields only $d_Z = 2$ at rate $\le 6/506$).
- This negative result applies specifically to the checked 1-point (and tested 2-point/monomial-twist) evaluation spaces above; more general multi-point divisors, non-monomial twists, or non-standard curve models (e.g., $g=6, 9, 10$ from Table 4) remain outside this census. In contrast, our $\mathbb{F}_8$-native **extended cyclic and trace-projected constacyclic codes** ($N=65, 73, 127, 217$) directly yield compact $d_Z \in \{3, 4, 5, 6, 7\}$ protocols.
