# Track 4 — AlphaEvolve Evolutionary Discovery of Record-Breaking Twisted 3-Orthogonal $U_7$ ($\mathbb{F}_8$) & $\mathbb{F}_4$ Codes

**Directory:** `track_4_alphaevolve/`  
**Target:** Beat Gong–Pattison–Rall–Wills (`arXiv:2608.09727v1`, Table 1) and push past Track 1 (`58->8 d=4`, `62->4 d=5`, `71->3 d=6`, `73->1 d=7`) and Track 2 (`64->14 d=3`, `73->15 d=3`, `65->7 d=4`, `73->5 d=5`, `73->5 d=6`, `73->4 d=7`).  
**Machine-Readable Export:** [`champions_alphaevolve.json`](./champions_alphaevolve.json) (19 exact-certified $\mathbb{F}_8$ `CCZ -> CCZ` champions + 4 verified bonus $\mathbb{F}_4$ `CS -> CS` codes, FULL explicit matrices `G_1, G_0, Gamma, beta, taus, d_Z_witness`) and [`evolution_log.json`](./evolution_log.json).

---

## 1. Headline Breakthroughs (100% Exact-Certified, ALL with `fp <= 48 << 75`)

Every single champion below has passed **double-independent exact verification**:
1. Exact $\mathbb{F}_8$ full rank (`rank([G_1; G_0]) == k + r`).
2. Exact twisted 3-orthogonality $\sum_{i=1}^n g_{a,i}^4 g_{b,i}^2 g_{c,i} = \delta_{a=b=c<k}$ ($\Gamma = (1,\dots,1)$, $\beta = 1$, $\tau = (1,\dots,1)$).
3. Exact qubit-level binarized `CCZ^k` phase-polynomial verification (degrees 1, 2, AND 3) in Gong et al.'s Eq. (46)–(47) self-dual normal basis `(7, 3, 5)`.
4. **100% Exact certified $d_Z$**: zero-miss multi-threaded C canonical-pivot MITM prover (`ae_exact_mitm_w7.exe`) proving `NONE_UP_TO (d_Z - 1)` **plus** an independently verified explicit weight-$d_Z$ witness $z \in G_0^\perp \setminus G^\perp$.

### Master Record Table ($\mathbb{F}_8$, `CCZ -> CCZ`)

| Code Name | `[[n, k, d_Z]]_8` | `r` | `fp = 3m` | Rate `k/n` | `gamma = log(n/k)/log(d_Z)` | `d_X` (UB / LB) | Headline Milestone |
|---|---|---:|---:|---:|---:|---|---|
| **`AE_P2deg5_66to11_d4`** | **`[[66, 11, 4]]_8`** | 5 | **48** | **`0.1667` (`1/6`)** | **`1.2925`** | `26 (>=18)` | **ALL-TIME `d=4` RATE & `gamma` RECORD** (+33.3% vs Gong `64->8`, +20.9% vs T1 `58->8`; lowest `gamma` of any code across ALL tracks!) |
| **`AE_P2deg5_67to10_d4`** | **`[[67, 10, 4]]_8`** | 6 | **48** | **`0.1493`** | **`1.3721`** | `27 (>=18)` | `d=4` rate `0.1493` at `fp=48` |
| **`AE_A2deg4_61to9_d4`** | **`[[61, 9, 4]]_8`** | 6 | **45** | **`0.1475`** | **`1.3804`** | `26 (>=17)` | **BEST `fp=45` `d=4` CODE** (+18.0% vs `64->8`) |
| **`AE_P2deg6_64to9_d4`** | **`[[64, 9, 4]]_8`** | 5 | **42** | **`0.1406`** | **`1.4150`** | `21 (>=19)` | **DIRECTLY BEATS `64->8` AT IDENTICAL `n=64`** (`fp=42`, `+1` logical!) |
| `AE_P2deg4_69to9_d4` | `[[69, 9, 4]]_8` | 6 | 45 | `0.1304` | `1.4693` | `31 (>=19)` | Beats `64->8` at `fp=45` |
| **`AE_A2deg4_64to6_d5`** | **`[[64, 6, 5]]_8`** | 9 | **45** | **`0.0938`** | **`1.4708`** | `29 (>=19)` | **ALL-TIME `d=5` RATE & `gamma` RECORD** (+36.9% vs T2 `73->5`, +45.3% vs T1 `62->4`; **FIRST `d=5` with `gamma < 1.50`!**) |
| **`AE_A2deg3_65to6_d5`** | **`[[65, 6, 5]]_8`** | 8 | **42** | **`0.0923`** | **`1.4804`** | `32 (>=20)` | **BEST `fp=42` `d=5` CODE** (`gamma < 1.50`!) |
| `AE_P2deg4_72to6_d5` | `[[72, 6, 5]]_8` | 9 | 45 | `0.0833` | `1.5440` | `35 (>=19)` | Beats T2 `73->5` at `fp=45` |
| **`AE_A2deg4_66to4_d6`** | **`[[66, 4, 6]]_8`** | 11 | **45** | **`0.0606`** | **`1.5646`** | `36 (>=19)` | Compact `n=66` `d=6` (`fp=45`) |
| **`AE_A2deg3_67to4_d6`** | **`[[67, 4, 6]]_8`** | 10 | **42** | **`0.0597`** | **`1.5730`** | `34 (>=20)` | **BEST `fp=42` `d=6` CODE** (strictly dominates T1 `71->3` in rate & `gamma`) |
| **`AE_A2deg4_67to3_d7`** | **`[[67, 3, 7]]_8`** | 12 | **45** | **`0.0448`** | **`1.5962`** | `37 (>=19)` | **BEST `fp=45` `d=7` CODE** (+63.5% rate vs T2 `73->2` at `fp=45`!) |
| `AE_P2deg4_76to2_d7` | `[[76, 2, 7]]_8` | 13 | 45 | `0.0263` | `1.8693` | `38 (>=21)` | Exact `d=7` at `fp=45` |
| **`AE_A2deg3_70to1_d7`** | **`[[70, 1, 7]]_8`** | 13 | **42** | **`0.0143`** | **`2.1833`** | `37 (>=23)` | Compact `fp=42` exact `d=7` |
| **`AE_P2deg5_74to3_d8`** | **`[[74, 3, 8]]_8`** | 13 | **48** | **`0.0405`** | **`1.5415`** | `41 (>=19)` | **FIRST EVER EXACT `d_Z=8` `CCZ->CCZ` CODE (`k=3`)!** (`NONE_UP_TO 7` + wt-8 witness) |
| **`AE_A2deg4_68to2_d8`** | **`[[68, 2, 8]]_8`** | 13 | **45** | **`0.0294`** | **`1.6958`** | `38 (>=19)` | **MOST COMPACT EXACT `d_Z=8` (`n=68, k=2, fp=45`)!** |
| `AE_P2deg5_75to2_d8` | `[[75, 2, 8]]_8` | 14 | 48 | `0.0267` | `1.7429` | `42 (>=19)` | Exact `d_Z=8` (`k=2`, `fp=48`) |
| **`AE_P2deg4_77to1_d8`** | **`[[77, 1, 8]]_8`** | 14 | **45** | **`0.0130`** | **`2.0889`** | `39 (>=22)` | Exact `d_Z=8` (`k=1`, `fp=45`) |
| **`AE_P2deg5_64to13_d3`** | **`[[64, 13, 3]]_8`** | 3 | **48** | **`0.2031`** | **`1.4509`** | `26 (>=16)` | **BEST `fp=48` `d=3` CODE** (`>20%` rate at `fp=48 < 51`) |
| `AE_A2deg4_59to11_d3` | `[[59, 11, 3]]_8` | 4 | 45 | `0.1864` | `1.5289` | `24 (>=16)` | Compact `n=59` `d=3` at `fp=45` |

*(Note: Two additional sub-punctures — `[[76, 1]]_8` (`fp=48`) from `P^2(F_8)` deg=5 and `[[69, 1]]_8` (`fp=45`) from `A^2(F_8)` deg<=4 — were proved to satisfy `NONE_UP_TO 7` (`d_Z >= 8`) with weight-9 Brouwer–Zimmermann witnesses, suggesting probable `d_Z = 9`. Because weight-8 exhaustion was not completed, they are excluded from `champions_alphaevolve.json` under our strict zero-unproved-claim rule.)*

---

## 2. AlphaEvolve Iterative Algorithm & Representation Evolution

Our evolutionary loop evolved **both the mathematical representation and the compiled C search operators** across 5 generations (logged in [`evolution_log.json`](./evolution_log.json)):

### Generation 0 — Compiled Bit-Sliced C Nonlinear Kernel-SA Solver (`ae_kernel_solver.c`)
- Replaced Track 2's Python random sampling with a bit-sliced 3-plane `uint64_t` C engine (`ae_kernel_solver.c`, compiled with `ziglang cc -O3`) evaluating $v^6 = v^4 \cdot v^2$ across 128 coordinates in 17 bitwise ops (~100 ns/eval, ~120M evals/s across 12 threads).
- **Exact Exhaustive Maximality Proofs ($D \le 9$ in 0.04–0.57s):** Proved exhaustively that all Track 1 & 2 seeds (`73->15`, `64->14`, `65->7`, `64->8`, `73->5`, `59->7`, `62->4`) admit **zero** direct extensions in $K_{\mathrm{lin}}(M)$.
- **Ultra-Sparse Discovery in $K_{\mathrm{lin}}(G_0)$:** Weight-biased SA discovered **weight-13** valid non-monomial logicals on $Q^-(3,8)$ and Tits ovoid ($n=65, r=4, d=4$) and **weight-19** valid logicals on $\mathbb{A}^2(\mathbb{F}_8)$ and $\mathbb{P}^2(\mathbb{F}_8)$ deg=2.

### Generation 1 — Exact Projective Symmetry-Orbit Expansion & Max-$\dim K_{\mathrm{lin}}$ Beam Search (`attack_d4_breakthrough.py`)
- Derived and verified exact projective scaling $v'[\pi(i)] = \lambda_i^{-\mathrm{deg\_mod} \bmod 7} v[i]$ under $\mathrm{PGO}^-(4,8)$, $\mathrm{Sz}(8)$, $\mathrm{AGL}(2,8)$, and $\mathrm{PGL}(3,8)$, expanding the sparse seeds to orbits of 2,061–5,075 valid low-weight logicals.
- **Key Diagnostic Discovery:** Generic sparse vectors in $K_{\mathrm{lin}}(G_0)$ do not readily pack with dense monomials (max $k \le 3$–$4$ from sparse alone) because fixing $G_0$ breaks basis symmetry. This motivated our major representation breakthrough in Generation 2.

### Generation 2 — ST3O Unpuncturing/Re-Puncturing Bijection + C Evolutionary Puncture Optimizer v1 $\to$ v2 (`ae_puncture_evolve.c`)
- **Representation Breakthrough (ST3O Bijection):** Every twisted 3-orthogonal code $(G_1, G_0)$ with $\Gamma=1, \tau=1$ lifts to a **Self-Twisted-3-Orthogonal (ST3O)** parent $\widetilde{G} = \begin{pmatrix} I_k & G_1 \\ 0 & G_0 \end{pmatrix} \in \mathbb{F}_8^{m \times (n+k)}$ satisfying $T_{a,b,c}(\widetilde{G}) = 0$ identically for **all** $(a,b,c) \in [m]^3$. Because the trilinear form vanishes identically, it is invariant under **all** $\mathrm{GL}(m, 8)$ row operations — unlocking **every** full-rank information-set puncture $P \subset [n+k]$ of **any** size $k' \in \{1, \dots, m-1\}$ at fixed footprint `fp = 3m`!
- **Operator Evolution (v1 $\to$ v2, 20x–50x speedup):** Upgraded `ae_puncture_evolve.c` from v1 (5 MB `memset` per step) to v2 using **epoch-stamped open-addressing hash tables**, **tight Metropolis early-exit energy caps** inside the weight-3/4/5 loops, and **adaptive 1-swap + 2-swap mutations** across 12 parallel temperature islands.
- **Immediate Breakthroughs:** On `P^2(F_8)` deg=5 (`N=77, m=16, fp=48`), evolved **`[[66, 11, 4]]_8`** (`rate=1/6`, **`gamma=1.2925`**), **`[[67, 10, 4]]_8`**, and **`[[64, 13, 3]]_8`**; on `P^2(F_8)` deg=4 (`N=78, m=15, fp=45`), evolved **`[[69, 9, 4]]_8`** and **`[[72, 6, 5]]_8`**.

### Generation 3 — Exact Multi-Threaded C Weight-7 MITM Prover (`ae_exact_mitm_w7.c`) & First $d_Z = 8$ Codes
- Built a 100% zero-miss canonical-pivot weight-7 MITM prover (splitting every 7-subset uniquely at its middle index $p = i_3$ with $z[p] = 1$, hashing the smaller side of size $\le 343 \binom{38}{3} = 2.89\text{M}$, probing the larger side across 8–12 threads in ~11–18s).
- **100% Certified the First Exact $d_Z = 8$ `CCZ -> CCZ` Codes over $\mathbb{F}_8$:** **`[[74, 3, 8]]_8`** (`fp=48`, `gamma=1.5415`), **`[[75, 2, 8]]_8`** (`fp=48`), **`[[77, 1, 8]]_8`** (`fp=45`), and (from Wave D) **`[[68, 2, 8]]_8`** (`fp=45`, `gamma=1.6958`)!

### Generation 4 — New High-Degree RM/PRM/Cyclic/$C_{46}$ ST3O Parents + Bonus $\mathbb{F}_4$ (`CS -> CS`) Evolution
- **Wave D (`attack_waveD_rm_parents.py`):** Used exact CP-SAT MIS to construct **brand-new** high-degree Reed–Muller and Projective Reed–Muller ST3O parents on $\mathbb{A}^2(\mathbb{F}_8)$ (`deg <= 3, 4, 5` $\to N=71, 70, 66$) and $\mathbb{P}^2(\mathbb{F}_8)$ (`deg = 5, 6` $\to N=73, 74, 75$), then evolved optimal punctures with `ae_puncture_evolve.exe`. This shattered `d=4` at $n=64$ (**`[[64, 9, 4]]_8`**, `fp=42`) and `fp=45` (**`[[61, 9, 4]]_8`**), shattered `d=5` (**`[[64, 6, 5]]_8`**, `gamma=1.4708 < 1.5`, and **`[[65, 6, 5]]_8`** `fp=42`), and discovered **`[[67, 4, 6]]_8`** (`fp=42`), **`[[67, 3, 7]]_8`** (`fp=45`), and **`[[68, 2, 8]]_8`** (`fp=45`).
- **Wave B (`attack_waveB_compact_d3.py`):** Characterized the exact 46-dimensional binary linear code $C_{46} \subset \mathbb{F}_2^{73}$ of all $PG(2,8)$ subsets with valid ST3O $G_0$, testing 10 XOR-of-lines compact geometries ($n=16..37$) and ST3O even-weight growth; best compact codes matched `[[16,2,3]]_8` to `[[33,5,3]]_8` (`rate=0.1515`), confirming `24->4` (`rate=1/6`) remains remarkably tight for $n \le 36$.
- **Wave C (`attack_waveC_f4_cs.py`, Bonus $\mathbb{F}_4$ `CS -> CS`):** Independently verified 4 exact binary mod-4 `CS -> CS` codes on $\mathbb{A}^3(\mathbb{F}_4)$ and strips (`[[64, 8, 3]]_4` `fp=24`, `[[64, 2, 4]]_4` `fp=18`, `[[32, 2, 3]]_4` `fp=12`, `[[48, 3, 3]]_4` `fp=14`), stored in `f4_bonus_champions` of `champions_alphaevolve.json`.

---

## 3. Source Files & Reproducibility

All C engines compile cleanly with `py -m ziglang cc -O3` (Windows) or `gcc -O3 -march=native -pthread` (Linux), with zero GCP spend (`$0.00`, 100% local execution):
- [`ae_kernel_solver.c`](./ae_kernel_solver.c) — Bit-sliced multi-threaded $\mathbb{F}_8$ nonlinear kernel-SA & exhaustive ($D \le 9$) solver.
- [`ae_puncture_evolve.c`](./ae_puncture_evolve.c) — v2 epoch-hashed multi-threaded C Metropolis SA ST3O puncture evolver.
- [`ae_exact_mitm_w7.c`](./ae_exact_mitm_w7.c) — 100% exact zero-miss multi-threaded canonical-pivot weight-7 MITM prover.
- [`ae_core.py`](./ae_core.py), [`attack_d4_breakthrough.py`](./attack_d4_breakthrough.py), [`evolve_st3o_v2.py`](./evolve_st3o_v2.py), [`attack_waveA_fast.py`](./attack_waveA_fast.py), [`attack_waveB_compact_d3.py`](./attack_waveB_compact_d3.py), [`attack_waveC_f4_cs.py`](./attack_waveC_f4_cs.py), [`attack_waveD_rm_parents.py`](./attack_waveD_rm_parents.py), [`certify_d8_exact.py`](./certify_d8_exact.py), [`finalize_alphaevolve_champions.py`](./finalize_alphaevolve_champions.py).
- [`champions_alphaevolve.json`](./champions_alphaevolve.json) & [`evolution_log.json`](./evolution_log.json).
