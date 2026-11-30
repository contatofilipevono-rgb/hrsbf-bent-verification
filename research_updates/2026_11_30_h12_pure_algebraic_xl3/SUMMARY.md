# Track B (`@h12-xl4`): Pure-Algebraic Zero-Branching XL3 & XL4 Refutation of All Three 36-Dimensional Families of H(12,4)

## Executive Summary

**BREAKTHROUGH:** All three remaining 36-dimensional affine families of $H(12,4)$ (Charts 0, 1, 2 = periodic codes 2, 3, 8 from `main.tex` Proposition 3.5) admit a **100% pure-algebraic, zero-branching, zero-interpolation refutation (`1 = 0`) at degree 3 (iterated XL3)** — replacing the 350,075-node / 33,827-split / 164,288-Walsh-witness branching proof with **three compact replayable XL3 polynomial DAG certificates totaling 3.49 MB that independently replay from scratch in 2.99 seconds total**!

Additionally:
- On **Charts 0 and 1 (codes 2, 3)**, even **without** any mod-16 equation or Walsh equation, the **78 pure mod-8 weight-congruence equations** (`Q(43) + C9(19) + P4_bit2(16)`) close directly to **`1 = 0` UNSAT in 2 rounds of exact global XL4** (`36 -> 22 -> 20 -> UNSAT`, 7.8s/8.1s), whereas on **Chart 2 (code 8)** the 78 pure mod-8 equations have **44 genuine common zeros** in $\mathbb{F}_2^{36}$ (exhaustively verified in the 11-dim residual space) and require mod-16 `P4_bit3` (or Walsh `W_bit5`) to eliminate all 44 zeros.
- **Full unreduced 36-variable, 66,712-column `XL4_base` (zero slicing, zero GCP VM)** was executed locally in 22–33s per chart on both Baseline `Q_0..Q_42` alone and `Q_0..Q_42 + C9(19)`.
- **Zero GCP VMs were launched** (all runs executed locally in Python with exact big-int GF(2) arithmetic; `0` GCP quota touched).

---

## 1. Exact Algebraic Equations (100% Closed-Form $\mathbb{Z}/4\mathbb{Z}$ and $\mathbb{Z}/8\mathbb{Z}$, Zero Interpolation)

Every bent $f_c$ ($c \in \mathbb{F}_2^{43}$) lies in one of the three 36-dim affine charts $\phi_k(\mathbb{F}_2^{36})$ ($k=0,1,2$ for $(\alpha,\beta,\gamma,\delta) \in \{(0,1,0,0), (1,1,0,0), (0,0,0,1)\}$, verified 100% bit-for-bit between `main.tex` Eq. (3.9) and `quartic_audit_2026_10_17/cpu_replay/model.json`).

1. **`Q_0..Q_42` (43 quadratics, $\deg \le 2$):** Coordinate 8-dim subspace weights $\operatorname{wt}(f|_{V_S}) \equiv 0 \pmod 4$ (identical to `main.tex` Lemma 3.1 and `model.json`).
   - Note: Non-coordinate 8-dim affine subspaces ($500$ random tested) lie 100% in the span of `Q_0..Q_42`.
   - `Q_0..Q_42` alone has 46,912 / 46,400 / 70,976 real common zeros across Charts 0, 1, 2, so it can never be UNSAT alone.
2. **`Coord9_bit2` (`C9`, 19 cubics, $\deg \le 3$):** Coordinate 9-dim subspace weights $\operatorname{wt}(f|_{V_S}) \equiv 0 \pmod 8$ (19 cyclic orbits of $|S|=9$).
   - **Symbolic degree-3 proof:** All basis weights are even and all pairwise overlaps $|b_i \cap b_j|$ and $|v_0 \cap b_i|$ are **strictly even** (`odd_pairs = 0`), so $\operatorname{wt}(f|_{V_S}) \bmod 8$ has exact closed-form $\mathbb{Z}/8\mathbb{Z}$ degree $\le 3$ with zero degree-4 carries.
3. **`P4_bit2` (16 cubics, $\deg \le 3$):** Exact Period-4 Poisson Coset Weight Theorem!
   - Since $\rho^4$ has order 3, $W_f(b,b,b) \equiv W_g(b) \pmod 3$ for all $b \in \mathbb{F}_2^4$, where $g(y)=f(y,y,y)$ is constant on each chart. Since $W_f(b,b,b) \in \{+64, -64\} \equiv \{+1, -1\} \pmod 3$, the **exact sign** $s_b \in \{\pm 1\}$ of $W_f(b,b,b)$ is fixed on all 16 points of $P_4 = \{(b,b,b)\}$.
   - Poisson summation on the 16 cosets $P_4^\perp(z) = \{(x_0,x_1,x_2) : x_0 \oplus x_1 \oplus x_2 = z\}$ ($\dim 8$, size 256) yields the **exact integer weight**:
     $$\operatorname{wt}\bigl(f|_{P_4^\perp(z)}\bigr) = K_k(z) := 128 - 2 \sum_{b \in \mathbb{F}_2^4} (-1)^{b\cdot z} s_b.$$
     Specifically: $K_{0,1}(z) \in \{120, 136\}$ ($\equiv 0 \pmod 8$, $\equiv 8 \pmod{16}$); $K_2(z) = 132$ ($z \ne 15$) and $K_2(15) = 100$ ($\equiv 4 \pmod 8$, $\equiv 4 \pmod{16}$).
   - **Symbolic degree-3 proof:** On all 16 cosets of all 3 charts, every basis weight is $\equiv 0 \pmod 4$ and all pairwise overlaps are strictly even (`odd_pairs = 0`), so $\operatorname{bit}_2(\operatorname{wt}(f|_{P_4^\perp(z)})) \oplus \operatorname{bit}_2(K_k(z)) = 0$ is exact closed-form degree $\le 3$.
4. **`P4_bit3` (2 eqs on Charts 0, 1 for $z \in \{0,15\}$; 4 eqs on Chart 2 for $z \in \{0,5,10,15\}$, $\deg \le 3$):**
   - For $z \in \{0,5,10,15\}$ (period-2 in $\mathbb{F}_2^4$), $P_4^\perp(z)$ is invariant under the antipodal involution $\rho^6$, splitting into 16 fixed points $F_z = P_4^\perp(z) \cap \Delta_6$ and 120 pairs $H_z \cup \rho^6(H_z)$:
     $$\operatorname{wt}\bigl(f|_{P_4^\perp(z)}\bigr) = \operatorname{wt}(f|_{F_z}) + 2\operatorname{wt}(f|_{H_z}) = K_k(z) \pmod{16}.$$
   - **Symbolic degree-3 proof:** On Charts 0 & 1 ($z \in \{0,15\}$) and Chart 2 (all four $z \in \{0,5,10,15\}$), `rank_F = 0` ($f|_{F_z}$ is strictly constant, $w_{F_z} \in \{0, 12, 16\} \equiv 0 \pmod 4$), `H_odd_pairs = 0`, and `H_w_mod4 = [0, 2]`. Thus $\operatorname{bit}_3(w_{F_z} + 2\operatorname{wt}(f|_{H_z})) = \operatorname{bit}_2(w_{F_z}/2 + \operatorname{wt}(f|_{H_z}))$ is exact closed-form degree $\le 3$ over $\mathbb{Z}/8\mathbb{Z}$!
5. **Also probed (Walsh & Autocorrelation):** `W_bit4` ($W_f(a) \equiv 0 \pmod{32}$, all 352 orbits $\deg \le 3$, rank 2), `W_bit5` ($W_f(a) \equiv 0 \pmod{64}$, 180 orbits $\deg \le 3$, rank 7), `AC_bit6` ($u \in \{585, 4095\}$, linear), `AC_bit5` (338 $\deg=4$ quartics). Notably, **even without Period-4 cosets**, universal `Q(43) + W_bit4 + W_bit5 + C9(19)` closes Charts 0 & 1 directly to `UNSAT = True` in XL3!

---

## 2. Main Results Table

### A. Full Global 36-Variable `XL4_base` (66,712 Columns, Zero Slicing, Single Pass)
| Chart (Code) | System | `q` (`deg1, deg2`) | `xl3q` (`deg1, deg2, deg3`) | `xl4q` / `final` (`deg1, deg2, deg3, deg4`) | UNSAT | Time |
|---|---|---|---|---|---|---|
| 0 (2) | `Q(43)` alone | `1, 37` | `1, 74, 1319` | `1, 89, 1989, 21974` | False (46,912 real zeros) | 22.9s |
| 1 (3) | `Q(43)` alone | `1, 37` | `1, 74, 1319` | `1, 89, 1989, 21974` | False (46,400 real zeros) | 22.9s |
| 2 (8) | `Q(43)` alone | `1, 37` | `1, 74, 1319` | `1, 90, 2011, 21974` | False (70,976 real zeros) | 22.3s |
| 0,1 (2,3) | `Q(43) + C9(19)` | `1, 37` | `1, 74, 1319` | `1, 89, 2008, 22658` | False | 32.6s |
| 2 (8) | `Q(43) + C9(19)` | `1, 37` | `1, 74, 1319` | `1, 90, 2030, 22658` | False | 31.9s |

*(Iterated XL3 on `Q(43)` alone reaches `{1:1, 2:81, 3:2114}` on Charts 0,1 and `{1:5, 2:223, 3:4146}` on Chart 2.)*

### B. Zero-Branching Pure-Algebraic Refutations (`1 = 0` UNSAT)
| System | Chart 0 (code 2) | Chart 1 (code 3) | Chart 2 (code 8) | Notes |
|---|---|---|---|---|
| **78-eq Pure Mod-8** (`Q(43)+C9(19)+P4b2(16)`) in **Iterated XL4** | **UNSAT** (XL3 `36->22`, XL4 r1 `22->20`, r2 `1=0` in 0.25s) | **UNSAT** (XL3 `36->22`, XL4 r1 `22->20`, r2 `1=0` in 0.29s) | OPEN at dim 11 (**44 real common zeros** exist!) | Zero mod-16, zero Walsh! |
| **80/82-eq Closed-Form Weight-Only** (`+ P4b3_{0,15}` on Ch0,1; `+ P4b3_{0,5,10,15}` on Ch2) in **Iterated XL3** | **UNSAT** (12 rnds, 4.61s) — **10,610 DAG nodes** | **UNSAT** (12 rnds, 4.16s) — **10,451 DAG nodes** | **UNSAT** (7 rnds, 4.12s) — **10,290 DAG nodes** | **100% closed-form, zero Walsh, zero branching!** |
| **Universal (No P4)** `Q(43)+W4+W5+C9(19)` in **Iterated XL3** | **UNSAT** (16 rnds, 4.16s) | **UNSAT** (16 rnds, 4.40s) | OPEN (`deg1=8, deg2=326`) | Closes Charts 0 & 1 without P4 cosets! |

---

## 3. Zero-Trust Verification Summary

All checks executed with **0 failures / 0 mismatches**:
1. **Model Equivalence:** `main.tex` Eq. (3.9) matches `quartic_audit_2026_10_17/cpu_replay/model.json` 100% bit-for-bit on all 3 charts (offsets, 36 basis vectors, and all 43 quadratic filters).
2. **Bent Function Soundness:** `0` violations across **4 exact rotation-symmetric degree-4 bent functions** (`rs_bent_A, B, AB, ABC` on $\mathbb{F}_2^{12}$, all verified $|W_f|=64$ and $\rho$-invariant) and **10 random affine-transformed Maiorana–McFarland degree-4 bent functions** (for all universal bentness rules).
3. **Closed-Form Symbolic & Random-Point ANF Audit:**
   - Symbolic preconditions (`odd_pairs = 0`, `rank_F = 0`, `H_odd_pairs = 0`) asserted programmatically on every closed-form polynomial.
   - `0` mismatches across **2,048 random points** in $\mathbb{F}_2^{36}$ for all 80/82 closed-form inputs (and `0` mismatches across **4,096 random points** for all 573 probed deg $\le 3$ equations `W_bit4, W_bit5, Coord9_bit2, P4_bit2, P4_bit3, AC_bit6`).
4. **Standalone Independent DAG Replay (`verify_h12_xl3_certificates.py`):**
   - Imports **zero** solver code; rebuilds all 43 orbits, 3 charts, and 80/80/82 closed-form polynomials from scratch, then replays every `IN`, `MUL` (deg $\le 2$ asserted), and `XOR` step of the pruned certificates:
     - `h12_xl3_cert_chart0_code2.json.gz` (1,299.7 KB, 10,610 nodes, 62 inputs used) -> **`FINAL POLYNOMIAL == 1` (0.85s)**
     - `h12_xl3_cert_chart1_code3.json.gz` (1,216.7 KB, 10,451 nodes, 62 inputs used) -> **`FINAL POLYNOMIAL == 1` (0.86s)**
     - `h12_xl3_cert_chart2_code8.json.gz` (969.9 KB, 10,290 nodes, 63 inputs used) -> **`FINAL POLYNOMIAL == 1` (1.22s)**
   - **Total independent replay time: 2.99s.**

---

## 4. Artifact Inventory (`scratch\swarm_h12_xl4\`)

- **Standalone Independent Verifier:** `verify_h12_xl3_certificates.py`
- **Certificate Generator:** `generate_h12_xl3_certificates.py`
- **Pruned XL3 Refutation Certificates:**
  - `h12_xl3_cert_chart0_code2.json.gz`
  - `h12_xl3_cert_chart1_code3.json.gz`
  - `h12_xl3_cert_chart2_code8.json.gz`
  - `h12_xl3_certificates_summary.json`
- **Analysis Scripts & JSON Reports:**
  - `inspect_h12_algebra.py` (model cross-check + 500 random non-coord 8-dim subspaces)
  - `probe_h12_all_eqs.py` -> `probe_h12_all_eqs.json` (16-cube degree scan of Walsh/AC/P4/Coord9)
  - `solve_h12_xl3_probe.py` -> `h12_xl3_closure_report.json` (incremental XL3 stages S0..S5)
  - `audit_h12_xl3_4096.py` -> `h12_xl3_audit_4096.json` (4,096-point ZT + minimal combinations)
  - `prove_symbolic_and_xl4_test.py` -> `h12_symbolic_and_xl4_report.json` (symbolic `P4_bit3` proof)
  - `test_xl4_pure_mod8_and_min80.py` -> `h12_closedform_and_iter_xl4.json` (78-eq pure mod-8 iterated XL4)
  - `check_chart2_and_raw_xl4.py` -> `h12_chart2_and_raw66712_xl4.json` (Chart 2 11-dim 44-zero audit + full 36-var 66,712-col `XL4_base`)
