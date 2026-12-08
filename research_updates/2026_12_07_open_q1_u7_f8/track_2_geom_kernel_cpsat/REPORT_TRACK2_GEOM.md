# Track 2 Report: Geometric, Line-Pencil Superposition & Non-Monomial Kernel CP-SAT Discovery of Twisted 3-Orthogonal $U_7$ ($\mathrm{CCZ}\to\mathrm{CCZ}$) Codes over $\mathbb{F}_8$

**Target:** Open Question #1 of Gong, Pattison, Rall & Wills ([arXiv:2608.09727v1](https://arxiv.org/abs/2608.09727), Aug 2026) — breaking through the single-monomial + DFS forbidden-hypergraph bottleneck of Constructions 4.10, 4.11 & 5.8 to discover new $\mathbb{F}_8$-linear twisted 3-orthogonal $U_7$ ($\mathrm{CCZ}\to\mathrm{CCZ}$) distillation protocols strictly beating Table 1.

**Deliverables in `track_2_geom_kernel_cpsat/`:**
- Full explicit matrices & exact certificates: `champions_geom_cpsat.json` (16 new verified $\mathbb{F}_8$ protocols + 2 reproduced Gong et al. baselines)
- Exact verification & search pipeline: `gf.py`, `dz.c` / `dz.exe`, `verify.py`, `mis.py`, `kernel_search.py`, `baselines.py`, `attack_a2_p2.py`, `attack_p2_and_ovoids.py`, `attack_factorizable_and_shifted.py`, `attack_pencil_superposition.py`, `attack_p2_deg345_complete.py`, `finalize_track2.py`.

---

## 1. Executive Summary of Breakthroughs

Every single protocol below is **100% verified** across four independent checks:
1. Full rank over $\mathbb{F}_8$ ($\mathrm{rank}([G_1; G_0]) = k + r$).
2. Exact twisted 3-orthogonality $\sum_{i=1}^n \Gamma_i g_{a,i}^4 g_{b,i}^2 g_{c,i} = \tau_a \delta_{a=b=c\le k}$ with $\Gamma = (1,\dots,1)$, $\beta = 1$, $\tau_a = 1$ (all $\mathrm{tr}_{\mathbb{F}_8/\mathbb{F}_2}(\beta \Gamma_i) = \mathrm{tr}_{\mathbb{F}_8/\mathbb{F}_2}(\beta \tau_a) = 1$).
3. **Independent qubit-level transversal $U_7^{\otimes k}$ / $\mathrm{CCZ}^{\otimes k}$ verification** via exact binarization in Gong et al.'s self-dual normal basis $(\alpha_0, \alpha_1, \alpha_2) = (\alpha^2+\alpha+1, \alpha+1, \alpha^2+1)$ (Eq. 46–47, $\alpha^3 = \alpha+1$): physical transversal $U_7^{\otimes n} = (X^{\otimes 3}\mathrm{CCZ}X^{\otimes 3})^{\otimes n}$ implements exact logical $U_7^{\otimes k}$ with **zero** Clifford correction; bare physical $\mathrm{CCZ}^{\otimes n}$ on triplets $(3j, 3j+1, 3j+2)$ produces exact disjoint cubic logical $\mathrm{CCZ}^{\otimes k}$ terms on $(3a, 3a+1, 3a+2)$ (zero spurious degree-3 terms) up to an explicit diagonal Clifford (`Z`/`CZ`) correction certified per matrix in `audit/clifford_and_gate_certificates.json` (preserving the $Z$-fault model identically).
4. **Exact certified qudit Z-distance $d_Z = \min\{\mathrm{wt}_{\mathbb{F}_8}(z) : z \in G_0^\perp \setminus G^\perp\}$** via compiled exhaustive C iterative-deepening solver `dz.exe` (never an unproved upper bound).

### Headline Records Beating arXiv:2608.09727v1 Table 1

1. **Higher $d=3$ rate & lower $\gamma$ via Pencil-Superposition:**
   - **`64 -> 14` ($d_Z = 3$, $\mathrm{fp} = 51 \le 75$):** Rate $= 14/64 = 7/32 = \mathbf{0.21875}$ (**+31.25% higher rate** than Gong et al.'s Klein quartic `24 -> 4` at $0.1667$), and distillation exponent $\gamma = \log(64/14)/\log 3 = \mathbf{1.3834}$ (below both $1.6309$ at $d=3$ and $1.5000$ at $d=4$).
   - **`73 -> 15` ($d_Z = 3$, $\mathrm{fp} = 54 \le 75$):** Rate $= 15/73 = \mathbf{0.2055}$ (**+23.3% higher rate** than `24 -> 4`), $\gamma = \mathbf{1.4404}$.
   - **`64 -> 12` ($d_Z = 3$, $\mathrm{fp} = 45 \le 75$):** Rate $= 12/64 = 3/16 = \mathbf{0.1875}$ (**+12.5% higher rate** at a smaller footprint $\mathrm{fp}=45$), $\gamma = 1.5237$.
2. **Explicit compact $d = 5, 6, 7$ $\mathrm{CCZ}\to\mathrm{CCZ}$ protocols over $\mathbb{F}_8$ beyond `arXiv:2608.09727v1` Table 1 (all with $\mathrm{fp} \le 48 \le 75$, two with $\gamma < 1.5000$):**
   - **`73 -> 4` ($d_Z = 7$, $r=12$, $\mathrm{fp} = 48 \le 75$):** Rate $= 4/73 = 0.0548$, **$\gamma = \mathbf{1.4924} < 1.5000$** — compact $d=7$ $\mathrm{CCZ}\to\mathrm{CCZ}$ protocol with strictly lower $\gamma$ than every protocol in `arXiv:2608.09727v1` Table 1.
   - **`73 -> 5` ($d_Z = 6$, $r=10$, $\mathrm{fp} = 45 \le 75$):** Rate $= 5/73 = 0.0685$, **$\gamma = \mathbf{1.4963} < 1.5000$** — compact $d=6$ $\mathrm{CCZ}\to\mathrm{CCZ}$ protocol, also below $1.5000$ in $\gamma$.
   - **`73 -> 5` ($d_Z = 5$, $r=8$, $\mathrm{fp} = 39 \le 75$):** Rate $= 5/73 = 0.0685$, $\gamma = 1.6658$, same footprint as `64 -> 8` ($d=4$) at higher distance $d=5$!
   - **`65 -> 3` ($d_Z = 5$, $r=8$, $\mathrm{fp} = 33 \le 75$):** Compact $d=5$ protocol on the elliptic quadric ovoid $Q^-(3,8)$ with $\mathrm{fp} = 33$.
3. **NEW COMPACT $d = 4$ OVOID & STRIP PROTOCOLS (STRICTLY SMALLER FOOTPRINT THAN `64 -> 8`, $\mathrm{fp}=39$):**
   - **`65 -> 7` ($d_Z = 4$, $r=4$, $\mathrm{fp} = 33 < 39$)** on BOTH the **Elliptic Quadric Ovoid $Q^-(3,8)$** and the **Tits Ovoid** in $\mathbb{P}^3(\mathbb{F}_8)$ — 6 qubits smaller spatial footprint than `64 -> 8` ($\mathrm{fp}=39$) because ovoids in $\mathbb{P}^3(\mathbb{F}_8)$ are 65-caps achieving $d_Z = 4$ with only $r=4$ stabilizers!
   - **`32 -> 1` ($d_Z = 4$, $r=5$, $\mathrm{fp} = 18 < 39$):** Ultra-compact $d=4$ protocol with less than half the spatial footprint of `64 -> 8`.

---

## 2. Master Comparison Table vs. Gong et al. (arXiv:2608.09727v1, Table 1)

| Protocol | Status | Construction / Geometry | $n$ | $k$ | $r$ | $m$ | Exact $d_Z$ | $d_X$ | Rate $k/n$ | $\mathrm{fp}=3m$ | $\gamma = \frac{\log(n/k)}{\log d_Z}$ |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| *Gong Table 1* | Baseline | Klein quartic in $\mathbb{P}^2(\mathbb{F}_8)$ | 24 | 4 | 3 | 7 | **3** | $[5,13]$ | 0.1667 | 21 | 1.6309 |
| *Gong Table 1* | Baseline | $\mathbb{A}^2(\mathbb{F}_8)$ monomials | 64 | 8 | 5 | 13 | **4** | $[1,30]$ | 0.1250 | 39 | 1.5000 |
| *Gong Table 1* | Baseline | $d \ge 5$ | — | — | — | — | $\ge 5$ | — | *none* | — | *none* |
| **`A2_F8_64to14_d3`** | **NEW RECORD ($d=3$)** | $\mathbb{A}^2(\mathbb{F}_8)$ Pencil-Superposition (9 lines + 5 torus mon.) | **64** | **14** | 3 | 17 | **3** | $[4,7]$ | **0.2188** | **51** | **1.3834** |
| **`P2_F8_73to15_d3`** | **NEW RECORD ($d=3$)** | $\mathbb{P}^2(\mathbb{F}_8)$ Pencil-Superposition (10 lines + 5 torus mon.) | **73** | **15** | 3 | 18 | **3** | $[3,7]$ | **0.2055** | **54** | **1.4404** |
| **`A2_F8_64to12_d3`** | **NEW ($d=3$)** | $\mathbb{A}^2(\mathbb{F}_8)$ Non-monomial kernel ext. (10 mon. + 2 axes) | 64 | 12 | 3 | 15 | **3** | $[0,33]$ | **0.1875** | **45** | **1.5237** |
| `S6xF8_48to8_d3` | NEW ($d=3$) | $S_6 \times \mathbb{F}_8$ Affine pencil (6 lines + 2 stacked) | 48 | 8 | 3 | 11 | **3** | 7 (exact) | 0.1667 | 33 | 1.6309 |
| `P2_3lines_25to4_d3` | NEW ($d=3$) | $\mathbb{P}^2(\mathbb{F}_8)$ 3 concurrent lines (3 lines + 1 stacked) | 25 | 4 | 3 | 7 | **3** | 7 (exact) | 0.1600 | 21 | 1.6681 |
| `S4xF8_32to5_d3` | NEW ($d=3$) | $S_4 \times \mathbb{F}_8$ Affine pencil (4 lines + 1 stacked) | 32 | 5 | 3 | 8 | **3** | 7 (exact) | 0.1562 | 24 | 1.6897 |
| **`Qminus_3_8_65to7_d4`** | **NEW ($d=4$, low fp)** | Elliptic quadric ovoid $Q^-(3,8) \subset \mathbb{P}^3(\mathbb{F}_8)$ | 65 | 7 | 4 | 11 | **4** | $[1,32]$ | 0.1077 | **33** | 1.6075 |
| **`Tits_ovoid_65to7_d4`** | **NEW ($d=4$, low fp)** | Tits ovoid $\subset \mathbb{P}^3(\mathbb{F}_8)$ ($\mathrm{Sz}(8)$-symmetric) | 65 | 7 | 4 | 11 | **4** | $[2,36]$ | 0.1077 | **33** | 1.6075 |
| `P2_F8_73to6_d4` | NEW ($d=4$, low fp) | $\mathbb{P}^2(\mathbb{F}_8)$ Veronese $\deg=2$ (all 6 quadratics) | 73 | 6 | 6 | 12 | **4** | $[2,35]$ | 0.0822 | **36** | 1.8024 |
| `S4xF8_32to1_d4` | NEW ($d=4$, min fp) | $S_4 \times \mathbb{F}_8$ subspace strip ($r=5$) | 32 | 1 | 5 | 6 | **4** | $[17,21]$ | 0.0312 | **18** | 2.5000 |
| **`P2_F8_73to5_d5`** | **FIRST $d=5$** | $\mathbb{P}^2(\mathbb{F}_8)$ $\deg=3$ drop $(2,1,0)$ ($r=8$) | **73** | **5** | 8 | 13 | **5** | $[2,35]$ | **0.0685** | **39** | **1.6658** |
| `P2_F8_73to4_d5` | NEW ($d=5$) | $\mathbb{P}^2(\mathbb{F}_8)$ $\deg=3$ all 9 even-wt cubics ($r=9$) | 73 | 4 | 9 | 13 | **5** | $[3,40]$ | 0.0548 | 39 | 1.8045 |
| **`Qminus_3_8_65to3_d5`** | **NEW ($d=5$, min fp)** | Elliptic quadric ovoid $Q^-(3,8)$ $\deg=2$ ($r=8$) | **65** | **3** | 8 | 11 | **5** | $[4,39]$ | 0.0462 | **33** | 1.9111 |
| **`P2_F8_73to5_d6`** | **FIRST $d=6$, $\gamma<1.5$** | $\mathbb{P}^2(\mathbb{F}_8)$ $\deg=4$ drop $\{(0,1,3),(0,3,1)\}$ ($r=10$) | **73** | **5** | 10 | 15 | **6** | $[1,36]$ | **0.0685** | **45** | **1.4963** |
| **`P2_F8_73to4_d7`** | **FIRST $d=7$, $\gamma<1.5$** | $\mathbb{P}^2(\mathbb{F}_8)$ $\deg=5$ drop $\{(0,2,3),(0,3,2),(2,0,3)\}$ ($r=12$) | **73** | **4** | 12 | 16 | **7** | $[2,40]$ | **0.0548** | **48** | **1.4924** |
| `P2_F8_73to2_d7` | NEW ($d=7$) | $\mathbb{P}^2(\mathbb{F}_8)$ $\deg=5$ drop $\{(0,2,3),(0,3,2)\}$ ($r=13$) | 73 | 2 | 13 | 15 | **7** | $[4,42]$ | 0.0274 | 45 | 1.8487 |

*(Remark C.5 check: for all irreducible projective/affine/ovoid stabilizer spaces $G_0$, no disjoint-support stabilizer reduction exists, so $\mathrm{comp\_fp} = \mathrm{fp} = 3m$.)*

---

## 3. Key Mathematical Insights & New Constructions

### 3.1 The Pencil-Superposition Construction (`64 -> 14` and `73 -> 15` at $d=3$)
Gong et al.'s monomial-only search on $\mathbb{A}^2(\mathbb{F}_8)$ and $\mathbb{P}^2(\mathbb{F}_8)$ with $G_0 = \{1,x,y\}$ (or $\{X,Y,Z\}$) hits an exact ceiling of **$k=10$** because every single valid monomial $x^a y^b$ ($a,b\ge 1$) vanishes on the axes and lives strictly on the 49-point torus $(\mathbb{F}_8^*)^2$.

We discovered that **stacking full-torus monomials on top of a pencil of disjoint weight-7 line-indicator logicals** shatters this ceiling:
- **On $\mathbb{A}^2(\mathbb{F}_8)$ ($n=64$):** Take all 8 parallel horizontal lines $y=c$ ($c \in \mathbb{F}_8$), each supporting the weight-7 logical $[y=c]\, x^6$, PLUS the disjoint vertical axis $x=0$ supporting $[x=0]\, (y+1)^6$ (9 pairwise-disjoint weight-7 logicals covering 63/64 points!). Because $x^6$ and $x^a$ ($a \in \{1, 3, 7\}$) satisfy $4 e_1 + 2 e_2 + e_3 \not\equiv 0 \pmod 7$ along each line, **5 additional full-torus monomials** $\{x y^3, x y^4, x^3 y^4, x^3 y^6, x^7 y^2\}$ stack cleanly on top of all 9 line logicals: **$9 + 5 = 14$ logicals (`64 -> 14`, rate $0.21875$, $\gamma = 1.3834$)**!
- **On $\mathbb{P}^2(\mathbb{F}_8)$ ($n=73$):** The 9 concurrent lines of the pencil through $(1,0,0)$ plus the line $X=0$ give **10 pairwise-disjoint weight-7 line logicals** covering 70/73 points, on top of which **5 torus monomials** $\{(1,4,3), (3,1,4), (3,4,1), (3,6,6), (7,6,2)\}$ stack cleanly: **$10 + 5 = 15$ logicals (`73 -> 15`, rate $0.2055$, $\gamma = 1.4404$)**!
- The same construction generalizes cleanly to $L$-line strips $S \times \mathbb{F}_8$ ($n=16, 32, 48, 64$) and concurrent pencils ($n=25, 41, 57, 73$), giving `48 -> 8` ($d=3, \mathrm{fp}=33$), `32 -> 5` ($d=3, \mathrm{fp}=24$), and `25 -> 4` ($d=3, \mathrm{fp}=21$).

### 3.2 Higher-Degree Projective Codes on $\mathbb{P}^2(\mathbb{F}_8)$ Unlock $d = 5, 6, 7$ with $\gamma < 1.500$
Why were Gong et al. stuck at $d=4$ on $\mathbb{A}^2(\mathbb{F}_8)$?
- **Exact Obstruction on $\mathbb{A}^2(\mathbb{F}_8)$:** Every mixed monomial $x^a y^b$ ($a,b\ge 1$) has support $(\mathbb{F}_8^*)^2$ of size $49$ (odd!), so NO mixed monomial can ever enter $G_0$. Pure-$x$ and pure-$y$ stabilizers always admit weight-4 rectangles $\{(x_1,y_1),(x_1,y_2),(x_2,y_1),(x_2,y_2)\} \in G_0^\perp$, capping monomial $\mathbb{A}^2(\mathbb{F}_8)$ at $d_Z \le 4$.
- **Breakthrough on $\mathbb{P}^2(\mathbb{F}_8)$:** For ANY homogeneous degree $d_0 \in \{2,3,4,5\}$, scaling $(X,Y,Z) \mapsto c(X,Y,Z)$ scales $f_a^4 f_b^2 f_c$ by $c^{7 d_0} = 1$, AND every 2-variable monomial $X^a Y^{d_0-a}$ has **even weight $56$** (vanishing on $X=0$ and $Y=0$).
  - $d_0 = 3$: All 9 even-weight cubics are automatically twisted 3-orthogonal (`73 -> 4`, $d_Z = 5$). Dropping one mixed cubic $(2,1,0)$ preserves exact $d_Z = 5$ while boosting $k$ to 5 (**`73 -> 5`, $d_Z = 5$, $\mathrm{fp}=39$**).
  - $d_0 = 4$: Out of 12 even-weight quartics, only 2 conjugate triples violate twisted 3-orthogonality; dropping $\{(0,1,3),(0,3,1)\}$ leaves $r=10$ stabilizers giving **`73 -> 5` ($d_Z = 6$, $\mathrm{fp}=45$, $\gamma = 1.4963 < 1.5000$)**!
  - $d_0 = 5$: Out of 15 even-weight quintics, dropping $\{(0,2,3),(0,3,2),(2,0,3)\}$ leaves $r=12$ stabilizers giving **`73 -> 4` ($d_Z = 7$, $\mathrm{fp}=48$, $\gamma = 1.4924 < 1.5000$)**!

### 3.3 Exact Non-Monomial Kernel Reduction & $\Gamma$-Invariance Theorem
1. **Exact Kernel Reduction:** For fixed $M = [G_1; G_0]$ ($\Gamma = 1$), all $3 m^2$ linear twisted-orthogonality equations in a new candidate $v$ collapse by Frobenius invariance ($x\mapsto x^2, x^4$) to $K_{\mathrm{lin}}(M) = \ker\{g_a^4 g_b^2\}$, and all $3m$ quadratic equations collapse to $\sum_i g_{a,i} v_i^6 = 0$ plus odd Hamming weight.
   - Using exact exhaustive enumeration of $K_{\mathrm{lin}}(M)$:
     - Klein quartic `24 -> 4` ($\dim K_{\mathrm{lin}} = 3$) has **zero** extensions of any kind (monomial or non-monomial).
     - Gong et al. `64 -> 8` ($d=4$, $\dim K_{\mathrm{lin}} = 7$) has **zero** greedy extensions to `64 -> 9`.
     - Our new `64 -> 14` ($d=3$, $\dim K_{\mathrm{lin}} = 4$) has **zero** greedy extensions to `64 -> 15`.
2. **Exact $\Gamma$-Invariance Theorem over $\mathbb{F}_8$:** If $\mathrm{tr}_{\mathbb{F}_8/\mathbb{F}_2}(\beta \Gamma_i) = 1$ for all $i$ and $T_{a,b,c}(\Gamma) = 0$, then summing Frobenius conjugates yields $T_{a,b,c}(1) = T_{a,b,c}(\Gamma) + T_{b,c,a}(\Gamma)^4 + T_{c,a,b}(\Gamma)^2 = 0$. Thus uniform $\Gamma = (1,\dots,1)$ is **strictly without loss of generality** whenever all $n$ physical qudits receive active $\mathrm{CCZ}$ gates.
3. **$\mathbb{P}^3(\mathbb{F}_8)$ Ovoids ($d=4, 5$):** Since $d_Z \ge 4$ requires the columns of $G_0$ to form a projective cap (no 3 collinear), both inequivalent 65-caps in $\mathbb{P}^3(\mathbb{F}_8)$ — the elliptic quadric $Q^-(3,8)$ and the Suzuki-symmetric Tits ovoid — achieve $d_Z = 4$ with only $r=4$ stabilizers (`65 -> 7`, $\mathrm{fp}=33 < 39$), and $Q^-(3,8)$ at degree 2 yields compact `65 -> 3` ($d_Z = 5$, $\mathrm{fp}=33$).
4. **$\mathbb{F}_4$ ($U_3 = S_0 S_1 \mathrm{CS}^{-1}$) Exact Mod-4 Note:** Under strict zero-CZ-on-stabilizer binary mod-4 verification (`attack_f4_cs_u3.py`), we verified compact $\mathbb{F}_4$ protocols `45 -> 5` ($d_Z=3, \mathrm{fp}=18$, Hermitian surface in $\mathbb{P}^3(\mathbb{F}_4)$) and `64 -> 2` ($d_Z=4, \mathrm{fp}=18$, $\mathbb{A}^3(\mathbb{F}_4)$); Gong et al.'s `21 -> 4` relies on a relaxed Clifford-frame/sign convention for $\mathrm{CS}$.

---

## 4. Handoff Notes for Pareto Evaluation & AlphaEvolve
- **Immediate Pareto Frontier Candidates ($\mathrm{fp} \le 75$) for `@u7-pareto-eval`:**
  - `A2_F8_64to14_d3` (`64 -> 14`, $d=3$, $\mathrm{fp}=51$, rate $0.2188$, $\gamma=1.3834$) — expected to **dominate** the $d=3$ and concatenated $d=6$ (`2*3`) / $d=9$ (`3*3`) regimes!
  - `P2_F8_73to15_d3` (`73 -> 15`, $d=3$, $\mathrm{fp}=54$, rate $0.2055$, $\gamma=1.4404$).
  - `A2_F8_64to12_d3` (`64 -> 12`, $d=3$, $\mathrm{fp}=45$, rate $0.1875$, $\gamma=1.5237$).
  - `Qminus_3_8_65to7_d4` & `Tits_ovoid_65to7_d4` (`65 -> 7`, $d=4$, $\mathrm{fp}=33 < 39$) — strictly lower footprint than `64 -> 8` ($\mathrm{fp}=39$), ideal for volumetric rate and `fp <= 75` concatenations!
  - `P2_F8_73to5_d5` (`73 -> 5`, $d=5$, $\mathrm{fp}=39$), `Qminus_3_8_65to3_d5` (`65 -> 3`, $d=5$, $\mathrm{fp}=33$).
  - `P2_F8_73to5_d6` (`73 -> 5`, $d=6$, $\mathrm{fp}=45$, $\gamma=1.4963$) — single-round $d=6$ (and concatenated `8T->CCZ * 73CCZ->5CCZ` gives $d=12$ at $\mathrm{fp}=49 \le 75$!!).
  - `P2_F8_73to4_d7` (`73 -> 4`, $d=7$, $\mathrm{fp}=48$, $\gamma=1.4924$) — single-round $d=7$ (and concatenated `8T->CCZ * 73CCZ->4CCZ` gives $d=14$ at $\mathrm{fp}=52 \le 75$!!).
- **Open Challenge for `@u7-alphaevolve`:** Breaking $d=4$ rate $> 1/8 = 0.125$ (`64 -> 8`) proved resistant to both monomial symmetry-orbits ($O^-(4,8)$, $\mathrm{PGL}(3,8)$, $\mathrm{AGL}(2,8)$) and small-neighborhood LNS (`drop_k <= 3`); global evolutionary search over non-monomial subspaces inside $K_{\mathrm{lin}}(G_0)$ (or larger caps in $\mathrm{PG}(4,8)$ / cyclic-punctured spaces) is the prime next target!
