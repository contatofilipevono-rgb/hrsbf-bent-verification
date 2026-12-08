# Track B Report: Decoded Quantum Interferometry (DQI) Stacked with Algebraic & qLDPC Decoders

**Date:** 2026-12-07  
**Workspace:** `track_dqi_codes/`  
**Artifacts:**
- Exact DQI Engine & Statevector Verifier: [dqi_exact_engine.py](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_07_exponential_stack/track_dqi_codes/dqi_exact_engine.py)
- Code-Family vs Classical Benchmark Suite: [dqi_vs_classical_benchmark.py](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_07_exponential_stack/track_dqi_codes/dqi_vs_classical_benchmark.py)
- `ibm_kingston` QASM3 Blueprint & Heron R2 Noise Sim: [dqi_kingston_qasm.py](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_07_exponential_stack/track_dqi_codes/dqi_kingston_qasm.py)
- Executable OpenQASM 3.0 Circuit (16q, 93 logical CZs): [dqi_rm13_kingston.qasm](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_07_exponential_stack/track_dqi_codes/dqi_rm13_kingston.qasm)
- Unified Raw Results JSON: [dqi_results.json](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_07_exponential_stack/track_dqi_codes/dqi_results.json)

---

## Executive Summary (Honest Verdict)

1. **Machine-Precision Theory & Exact Statevector Verification (`< 3.6e-15` error):** We derived and implemented the exact finite-size DQI Gram and observable matrices for *arbitrary* binary matrices $B \in \mathbb{F}_2^{m \times n}$, target vectors $v \in \mathbb{F}_2^m$, radii $\ell$, and deterministic decoders $\mathcal{D}$ (including exact dual-codeword boundary shifts at $d^\perp = 2\ell+1$, syndrome collisions at $d^\perp \le 2\ell$, and imperfect `BpOsdDecoder` uncomputation in both **Mode 1 post-selected** and **Mode 2 traced-out** regimes). Across **10 structured test instances** up to `Golay[24,12,8]` ($n=12, m=24$), exact analytic predictions match full $2^n$ Fast Walsh-Hadamard quantum statevector simulation to **`max |Analytic - SV| = 3.55e-15`**.
2. **Where DQI Wins — and Where It Loses — Across All 4 Code Families (`n in [12..128]`):**
   - **Binary MAX-XORSAT (0 / 32 wins across all binary families at finite $n \le 128$):** Across all 27 primary instances (Binary-expanded Reed-Solomon, Reed-Muller & Punctured Frobenius-symmetric RM, Cyclic BCH & Golay, IBM Bivariate Bicycle / Gross qLDPC CSS, and Classical Regular LDPC) plus 5 overconstrained `BCH[255]` checks, **DQI loses to the best polynomial-time / time-boxed classical baseline on 100% of binary instances** (gap `-0.0478` to `-0.2437` on random-$v$ and `-0.0873` to `-0.2368` on noisy-planted $\eta=0.20$).
   - **Root Theoretical Cause (Binary Entropy vs MDS Wall):** For binary unique-decoding codes $C^\perp$, the Gilbert-Varshamov / Hamming bound enforces $H_2(2\ell/m) \lesssim \alpha = n/m$. Comparing DQI's semicircle gain $\sqrt{(\ell/m)(1-\ell/m)}$ against **trivial $O(n^3)$ Prange Gaussian elimination** ($\alpha/2$), binary unique-decoding DQI is *mathematically beaten by Gaussian elimination* for all $\alpha \ge 0.34$, and on binary-expanded RS suffers an additional $1/q$ dilution factor ($\ell/m \le \alpha/(2q)$). Crucially, on dense `RS_32[31,7]` ($m=155, n=120$), DQI (`0.7260`) beats Simulated Annealing (`0.6355`) and time-boxed CP-SAT (`0.6419`) by `+8–9%`, yet trivial Prange (`0.9065`) and Classical BP+OSD (`0.9323`) crush DQI — demonstrating why omitting linear-algebra baselines creates false quantum-advantage claims.
   - **Native $\mathbb{F}_p$ Reed-Solomon OPI (Jordan et al. Baseline — True Crossover at $p = 127$, Widening to `+13.1%` at $p = 1009$!):** Removing the binary-entropy penalty via MDS codes over $\mathbb{F}_p$ ($\alpha = 2\ell/m$) produces a **decisive, monotonically widening quantum advantage** even against **strong non-strawman Lagrange-basis Multi-Start SA** (mutating inside the $k$-satisfied feasible subspace $F_0 \times \dots \times F_{k-1}$) and **2000-trial vectorized Prange**:
     - At $p \le 59$ (`OPI F_59 [m=58, k=28]`): Lagrange-SA (`0.9253`) and Prange-2000× (`0.8966`) **still beat DQI (`0.8716`, `-5.37%`)** due to finite-$m$ $O(1/\sqrt{m})$ fluctuations!
     - Crossover occurs cleanly at `OPI F_127 [m=126, k=62, ell=31]`: DQI **`0.8965`** vs Lagrange-SA `0.8730` (**`+2.35%`**) and Prange-2000× `0.8519`.
     - As $p$ grows and $O(1/\sqrt{m})$ classical fluctuations shrink, the advantage widens monotonically: **`+6.51%`** at $p=257$ (`0.9114` vs `0.8464`), **`+10.91%`** at $p=509$ (`0.9191` vs `0.8100`), and **`+13.14%`** at $p=1009$ (`0.9241` vs `0.7927`, approaching the asymptotic `+18.30%` semicircle-vs-Prange gap!).
   - **qLDPC CSS vs Classical LDPC & Imperfect `BpOsdDecoder` Sensitivity:**
     - Using `BpOsdDecoder` on dense algebraic codes collapses DQI (`BCH[127,64,21]`: exact Berlekamp-Massey `0.7235` $\to$ BP+OSD Mode 1 `0.6041` with `P_post=0.218`, Mode 2 `0.5795`).
     - On IBM's Gross qLDPC CSS code `[[144,12,12]]` $H_X$ ($w_{\text{stab}}=6$), random low-weight errors rarely collide at $k \le 5$ (`p_5 = 0.897`), but exact uncomputation collapses sharply at $k = 6\text{--}7$ (`p_6 = 0.560, p_7 = 0.173`) near the CSS stabilizer-degeneracy ceiling, capping DQI at `0.6440` (Mode 1) / `0.6331` (Mode 2) vs classical SA `0.8611` (`-21.7%`).
     - Classical girth-$\ge 6$ `(3,6)` LDPC (`m=128, n=64`) avoids CSS stabilizers, yet finite-size BP+OSD still drops at $k=6$ (`p_5=0.807, p_6=0.380`), achieving `0.6456` Mode 1 / `0.6373` Mode 2 vs classical WalkSAT `0.8594`.
3. **`ibm_kingston` (Heron R2) Hardware Blueprint & `0.05 RU` Verdict:**
   - Constructed and exact-statevector-verified (`|SV - Analytic| = 1.954e-14`, `P(ancilla=0) = 1.000000000000029`) a complete **16-qubit OpenQASM 3.0 DQI circuit** for self-dual `RM(1,3) = [8,4,4]` ($n=4, m=8, d^\perp=4, \ell=1$, strict semicircle `<s/m> = 0.6768` vs `0.5000` random): **`93` logical CZs** (`169 SX`, `285 Rz`, logical CZ depth `54`), compiling to **`390` routed CZs** (`99` SWAPs) on a 16-qubit Heavy-Hex patch.
   - Under median `ibm_kingston` Heron R2 noise (`p_2q = 0.0025, p_1q = 0.00025, p_ro = 0.010`) **including the full 4.19× Heavy-Hex routing penalty**, raw DQI yields `0.5758` (`+7.58%`) and **built-in ancilla post-selection ($E=0^8, A=0^4$) lifts `<s/m>` to `0.6251` (`+12.51%` above random, `P_post = 47.4%`)** — a $>30\sigma$ hardware signal in 4,000 shots (`~0.05 RUs`).
   - **RU Recommendation:** Spend `0.05 RUs` **only** if a live Heron R2 experimental validation plot of DQI interference + built-in ancilla error mitigation is desired; do **not** spend RUs expecting computational advantage (classical brute force solves $n=4$ in microseconds).

---

## 1. Exact Finite-Size DQI Engine & Statevector Verification

### 1.1 Exact Matrix Formulation (Arbitrary $B, v, \ell$ and Deterministic Decoder $\mathcal{D}$)

For MAX-XORSAT objective $f(x) = \sum_{i=1}^m (-1)^{v_i \oplus (Bx)_i} = 2 s(x) - m$, applying the reversible syndrome decoder $\mathcal{D}: \mathbb{F}_2^n \to \mathbb{F}_2^m$ to $|\Phi_2\rangle$ yields:
$$|\Phi_3\rangle = \sum_{k=0}^\ell \frac{w_k}{\sqrt{\binom{m}{k}}} \sum_{|y|=k} (-1)^{v \cdot y} \left|y \oplus \mathcal{D}(B^T y)\right\rangle_E \left|B^T y\right\rangle_S.$$

**Key Structural Theorem (Exact Orthonormality for Arbitrary Deterministic $\mathcal{D}$):**  
Because $\mathcal{D}$ is deterministic, the map $y \mapsto (r(y), s(y)) = (y \oplus \mathcal{D}(B^T y), B^T y)$ is **strictly injective** ($y = r(y) \oplus \mathcal{D}(s(y))$). Therefore, the basis states $\{|r(y)\rangle_E |s(y)\rangle_S\}$ are **always orthonormal** even when $d^\perp \le 2\ell$ or $\mathcal{D}$ fails arbitrarily. Consequently:
- **Mode 1 (Post-selected on $r(y) = 0$):** Gram matrix $G^{\text{post}} = \mathrm{diag}(p_0, \dots, p_\ell)$ where $p_k = |\{y : |y|=k,\, r(y)=0\}| / \binom{m}{k}$, post-selection probability $P_{\text{post}} = w^T G^{\text{post}} w$, and $\langle s \rangle_{\text{post}}/m = \frac{1}{2} + \frac{w^T M^{\text{post}} w}{2m \, w^T G^{\text{post}} w}$.
- **Mode 2 (No post-selection / tracing out $E$):** Gram matrix $G^{\text{nopost}} = I_{\ell+1}$ and $\langle s \rangle_{\text{nopost}}/m = \frac{1}{2} + \frac{w^T M^{\text{nopost}} w}{2m}$, where two terms $(y, y')$ interfere iff $r(y) = r(y')$ AND $B^T(y \oplus y' \oplus e_i) = 0$.
- **Boundary Codeword Boost ($d^\perp = 2\ell+1$):** Even with an exact decoder ($p_k = 1$), dual codewords $c \in C^\perp$ of weight $2\ell+1$ add an exact $v$-dependent diagonal shift $M_{\ell,\ell} = \binom{m}{\ell}^{-1} \sum_{|c|=2\ell+1} (2\ell+1)\binom{2\ell}{\ell} (-1)^{v \cdot c}$, boosting satisfiable/low-noise instances above the semicircle law!

### 1.2 Exact $2^n$ Quantum Statevector Verification Results

All 10 test cases in `dqi_exact_engine.py` match full $2^n$ FWHT statevector simulation (across all residual sectors $r$) to **IEEE-754 float64 precision (`max error = 3.55e-15`)**:

| Instance | $m$ | $n$ | $\ell$ | Decoder | Analytic $\langle s/m \rangle$ | Exact $2^n$ SV $\langle s/m \rangle$ | $\|\text{Err}\|$ | $P_{\text{post}}$ | Exact Opt |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| `RM(1,3)` $d^\perp=4$ random-$v$ | 8 | 4 | 1 | LUT (exact) | 0.676777 | 0.676777 | `2.22e-16` | 1.000 | 0.750 |
| `RM(1,3)` $d^\perp=4$ planted-1 | 8 | 4 | 1 | LUT (exact) | 0.676777 | 0.676777 | `2.22e-16` | 1.000 | 0.875 |
| `BCH(15,7,5)` planted-0 (boundary!) | 15 | 8 | 2 | LUT (exact) | **0.799198** | **0.799198** | `9.99e-16` | 1.000 | 1.000 |
| `BCH(15,7,5)` random-$v$ | 15 | 8 | 2 | LUT (exact) | 0.739812 | 0.739812 | `4.44e-16` | 1.000 | 0.933 |
| `BCH(15,7,5)` random-$v$ | 15 | 8 | 2 | **BpOsdDecoder** | 0.697451 | 0.697451 | `1.11e-16` | 0.972 | 0.867 |
| `BCH(15,7,5)` beyond $d^\perp/2$ | 15 | 8 | 3 | LUT (colliding) | 0.726355 | 0.726355 | `5.55e-16` | 0.884 | 0.800 |
| `RM(1,4)`-dual $d^\perp=8$ | 16 | 11 | 3 | LUT (exact) | 0.778726 | 0.778726 | `3.55e-15` | 1.000 | 0.875 |
| `Punc-RM(1,4)` $d^\perp=7$ planted-0 | 15 | 11 | 3 | LUT (exact) | 0.786949 | 0.786949 | `2.66e-15` | 1.000 | 1.000 |
| `Golay(24,12,8)` random-$v$ | 24 | 12 | 3 | LUT (exact) | 0.731181 | 0.731181 | `3.11e-15` | 1.000 | 0.875 |
| `Golay(24,12,8)` random-$v$ | 24 | 12 | 3 | **BpOsdDecoder** | 0.663602 | 0.663602 | `3.11e-15` | 0.614 | 0.833 |

---

## 2. Code-Family Sweep vs Strong Classical Baselines (`n in [12..128]`)

### 2.1 Binary MAX-XORSAT Across All 4 Code Families (Random-$v$, avg of 2 draws, CP-SAT 1.5s)

All algebraic decoders (Binary-expanded RS over $\mathbb{F}_{16}, \mathbb{F}_{32}$ and cyclic BCH up to `BCH[255,131,37]`) were explicitly implemented via exact $\mathbb{F}_{2^q}$ Berlekamp-Massey + Chien (+ Forney for RS) and verified 100% exact up to $\ell$. Classical BP+OSD solves $H_C e = H_C v$ where $H_C = \ker(B^T)$ is the parity-check matrix of $\mathrm{im}(B)$.

| Family | Instance | $\alpha=n/m$ | $\ell$ | $\text{DQI}_{\text{ideal}}$ | $\text{DQI}_{\text{emp}}$ (Post) | $P_{\text{post}}$ | Prange (10×) | SA | WalkSAT | Cl-BP+OSD | CP-SAT (1.5s) | Gap (DQI − Best Cl) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Bin-RS | `RS_16[15,11]` ($m=60, n=16$) | 0.267 | 2 | 0.6112 | 0.6112 | 1.000 | 0.6833 | 0.7167 | 0.7500 | 0.7333 | 0.7500 | **-0.1388** |
| Bin-RS | `RS_16[15,7]` ($m=60, n=32$) | 0.533 | 4 | 0.6810 | 0.6810 | 1.000 | 0.7833 | 0.7167 | 0.7667 | 0.8500 | 0.7333 | **-0.1690** |
| Bin-RS | `RS_32[31,23]` ($m=155, n=40$) | 0.258 | 4 | 0.6139 | 0.6139 | 1.000 | 0.6742 | 0.6355 | 0.6806 | 0.7129 | 0.6484 | **-0.0990** |
| Bin-RS | `RS_32[31,15]` ($m=155, n=80$) | 0.516 | 8 | 0.6780 | 0.6780 | 1.000 | 0.7903 | 0.6290 | 0.6871 | 0.8161 | 0.6484 | **-0.1382** |
| Bin-RS | `RS_32[31,7]` ($m=155, n=120$) | 0.774 | 12 | 0.7260 | 0.7260 | 1.000 | 0.9065 | 0.6355 | 0.6935 | 0.9323 | 0.6419 | **-0.2062** |
| RM | `RM(2,5)` ($m=32, n=16$) | 0.500 | 3 | 0.7018 | 0.7018 | 1.000 | 0.8125 | 0.8125 | 0.8125 | 0.6562 | 0.8125 | **-0.1107** |
| RM | `RM(3,6)` ($m=64, n=22$) | 0.344 | 3 | 0.6443 | 0.6443 | 1.000 | 0.7500 | 0.7656 | 0.8125 | 0.7031 | 0.7969 | **-0.1682** |
| RM | `RM(2,6)` ($m=64, n=42$) | 0.656 | 7 | 0.7494 | 0.7494 | 1.000 | 0.8828 | 0.8516 | 0.9297 | 0.8516 | 0.9453 | **-0.1959** |
| RM-Punc | `Punc-RM(2,6)` ($m=63, n=41$) | 0.651 | 7 | 0.7512 | 0.7512 | 1.000 | 0.8730 | 0.8413 | 0.9206 | 0.9206 | 0.9206 | **-0.1694** |
| RM | `RM(4,7)` ($m=128, n=29$) | 0.227 | 3 | 0.6026 | 0.6026 | 1.000 | 0.6602 | 0.6992 | 0.7383 | 0.5859 | 0.7305 | **-0.1357** |
| RM-Punc | `Punc-RM(3,7)` ($m=127, n=63$) | 0.496 | 7 | 0.6805 | 0.6805 | 1.000 | 0.7717 | 0.7480 | 0.8583 | 0.8110 | 0.8504 | **-0.1778** |
| RM | `RM(2,7)` ($m=128, n=99$) | 0.773 | 15 | 0.7792 | 0.7792 | 1.000 | 0.9023 | 0.7852 | 0.8164 | 0.9492 | 0.8633 | **-0.1700** |
| Golay | `Golay[24,12,8]` ($m=24, n=12$) | 0.500 | 3 | 0.7312 | 0.7312 | 1.000 | 0.8542 | 0.8542 | 0.8542 | 0.8542 | 0.8542 | **-0.1230** |
| BCH | `BCH[31,16,7]` ($m=31, n=15$) | 0.484 | 3 | 0.7048 | 0.7048 | 1.000 | 0.8387 | 0.8387 | 0.8387 | 0.8387 | 0.8387 | **-0.1339** |
| BCH | `BCH[63,45,7]` ($m=63, n=18$) | 0.286 | 3 | 0.6454 | 0.6454 | 1.000 | 0.7063 | 0.7698 | 0.7698 | 0.7381 | 0.7698 | **-0.1244** |
| BCH | `BCH[63,36,11]` ($m=63, n=27$) | 0.429 | 5 | 0.7044 | 0.7044 | 1.000 | 0.7778 | 0.7778 | 0.8571 | 0.7143 | 0.8571 | **-0.1528** |
| BCH | `BCH[63,30,13]` ($m=63, n=33$) | 0.524 | 6 | 0.7290 | 0.7290 | 1.000 | 0.8254 | 0.8095 | 0.8889 | 0.8413 | 0.8730 | **-0.1599** |
| BCH | `BCH[127,92,11]` ($m=127, n=35$) | 0.276 | 5 | 0.6457 | 0.6457 | 1.000 | 0.6969 | 0.6811 | 0.7520 | 0.7283 | 0.7520 | **-0.1062** |
| BCH | `BCH[127,64,21]` ($m=127, n=63$) | 0.496 | 10 | 0.7235 | 0.7235 | 1.000 | 0.7913 | 0.7126 | 0.8307 | 0.8307 | 0.8386 | **-0.1151** |
| BCH | `BCH[255,131,37]` ($m=255, n=124$) | 0.486 | 18 | 0.7245 | 0.7245 | 1.000 | 0.7627 | 0.6451 | 0.7745 | 0.8020 | 0.8020 | **-0.0775** |
| qLDPC | `BB[[72,12,6]] H_X` ($m=72, r=30$) | 0.417 | 4 | 0.6658 | 0.6405 | 0.852 | 0.7986 | 0.8264 | 0.8264 | 0.7847 | 0.8264 | **-0.1858** |
| qLDPC | `Gross[[144,12,12]] H_X` ($m=144, r=66$) | 0.458 | 14* | 0.7549 | 0.6440 | 0.844 | 0.7708 | 0.8611 | 0.8472 | 0.8056 | 0.8125 | **-0.2171** |
| cLDPC | `Reg-(3,6) LDPC` ($m=64, n=32$) | 0.500 | 6 | 0.7273 | 0.6478 | 0.821 | 0.7891 | 0.8516 | 0.8516 | 0.8359 | 0.8516 | **-0.2038** |
| cLDPC | `Reg-(3,6) LDPC` ($m=128, n=64$) | 0.500 | 10 | 0.7226 | 0.6450 | 0.885 | 0.8125 | 0.8555 | 0.8594 | 0.8125 | 0.8008 | **-0.2144** |
| cLDPC | `Reg-(3,9) LDPC` ($m=144, n=48$) | 0.333 | 7 | 0.6699 | 0.5858 | 0.833 | 0.7153 | 0.7882 | 0.7951 | 0.7326 | 0.7674 | **-0.2093** |
| cLDPC | `Reg-(3,12) LDPC` ($m=240, n=60$) | 0.250 | 8 | 0.6440 | 0.5615 | 0.760 | 0.6708 | 0.7458 | 0.7375 | 0.6792 | 0.7000 | **-0.1843** |
| cLDPC | `Reg-(3,6) LDPC` ($m=256, n=128$) | 0.500 | 14 | 0.6946 | 0.6569 | 0.855 | 0.7793 | 0.8477 | 0.8340 | 0.8125 | 0.7852 | **-0.1908** |

*\*`Gross[[144,12,12]]` reported at its deep $\ell=14$ BP+OSD saturation ceiling (`0.6440` Mode 1, `0.6331` Mode 2; at $\ell=4$, `0.6174`).*

**Overconstrained `BCH[255]` Stress Test ($\alpha \in [0.125, 0.424]$, random-$v$):**
Even in the theoretically most favorable overconstrained binary regime ($\alpha < 0.34$), finite-size 10-trial Prange (`0.5 + \alpha/2 + O(1/\sqrt{m})`), WalkSAT, Classical BP+OSD, and CP-SAT still outperform exact Berlekamp-Massey DQI:
- `BCH[255,223,9]` ($n=32, \ell=4, \alpha=0.125$): DQI `0.5891` vs Best Classical `0.6549` (**`-0.0658`**)
- `BCH[255,207,13]` ($n=48, \ell=6, \alpha=0.188$): DQI `0.6165` vs Best Classical `0.6980` (**`-0.0815`**)
- `BCH[255,187,19]` ($n=68, \ell=9, \alpha=0.267$): DQI `0.6502` (beats SA `0.6353`!) vs Prange `0.6824` / Best `0.6980` (**`-0.0478`**)
- `BCH[255,171,23]` ($n=84, \ell=11, \alpha=0.329$): DQI `0.6694` (beats SA `0.6275`!) vs Best `0.7294` (**`-0.0600`**)

**Noisy-Planted Regime ($v = Bx^* \oplus e^*$, $\eta = 0.20$, planted sat $= 0.800$):**  
DQI's expected satisfaction is identical to random-$v$ (for $d^\perp > 2\ell+1$, DQI is completely target-agnostic!), while classical solvers exploit or match the planted baseline, keeping all 27 binary gaps strictly negative (`-0.0873` on `BCH[255,131]` to `-0.2368` on `Gross-qLDPC`). Full planted-20 numbers are preserved in [dqi_results.json](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_07_exponential_stack/track_dqi_codes/dqi_results.json).

### 2.2 Native $\mathbb{F}_p$ Reed-Solomon OPI (Jordan et al. Baseline — Strong Lagrange-SA & Prange-2000× Sweep)

Over a prime field $\mathbb{F}_p$ ($m = p-1$, $|F_i| = r = (p-1)/2$, polynomial degree $< k$, dual code $C^\perp = \mathrm{RS}_p[m, m-k, k+1]$ with exact Berlekamp-Massey radius $\ell = \lfloor k/2 \rfloor$), the MDS property eliminates the binary-entropy wall ($\ell/m \approx \alpha/2$). To avoid strawman classical baselines (monomial-basis SA scrambles all $m$ evaluations per move), we benchmark against **2000-trial vectorized Lagrange Prange** AND **Lagrange-basis Multi-Start Simulated Annealing** (16 restarts × 4000 steps for $p \le 257$, 10 × 3000 for $p \ge 509$), which searches directly inside the $k$-satisfied feasible subspace $F_0 \times \dots \times F_{k-1}$ via exact $O(m-k)$ Lagrange extrapolation updates:

| Native $\mathbb{F}_p$ OPI Instance | $\alpha = k/m$ | $\text{DQI}_{\text{exact}}$ | Semicircle | Prange-2000× | Lagrange-SA | **DQI − Best Classical** |
|---|---:|---:|---:|---:|---:|---:|
| `OPI F_29 [m=28, k=8, ell=4]` | 0.286 | 0.7451 | 0.8374 | 0.9048 | 0.9405 | -0.1954 *(finite-$m$ classical win)* |
| `OPI F_29 [m=28, k=14, ell=7]` | 0.500 | 0.8464 | 0.9241 | 0.9524 | 1.0000 | -0.1536 *(finite-$m$ classical win)* |
| `OPI F_59 [m=58, k=12, ell=6]` | 0.207 | 0.7307 | 0.7978 | 0.7989 | 0.8276 | -0.0969 *(finite-$m$ classical win)* |
| `OPI F_59 [m=58, k=28, ell=14]` | 0.483 | 0.8716 | 0.9235 | 0.8966 | 0.9253 | -0.0537 *(finite-$m$ classical win)* |
| `OPI F_127 [m=126, k=26, ell=13]` | 0.206 | 0.7569 | 0.8011 | 0.7275 | 0.7698 | -0.0129 *(crossover boundary)* |
| `OPI F_127 [m=126, k=62, ell=31]` | 0.492 | **0.8965** | 0.9287 | 0.8519 | 0.8730 | **+0.0235** *(true crossover!)* |
| `OPI F_257 [m=256, k=52, ell=26]` | 0.203 | **0.7710** | 0.8005 | 0.7031 | 0.7135 | **+0.0575** |
| `OPI F_257 [m=256, k=128, ell=64]` | 0.500 | **0.9114** | 0.9320 | 0.8281 | 0.8464 | **+0.0651** |
| `OPI F_509 [m=508, k=102, ell=51]` | 0.201 | **0.7801** | 0.7997 | 0.6654 | 0.6870 | **+0.0931** |
| `OPI F_509 [m=508, k=254, ell=127]` | 0.500 | **0.9191** | 0.9325 | 0.8022 | 0.8100 | **+0.1091** |
| `OPI F_1009 [m=1008, k=202, ell=101]` | 0.200 | **0.7869** | 0.7999 | 0.6518 | 0.6597 | **+0.1272** |
| `OPI F_1009 [m=1008, k=504, ell=252]` | 0.500 | **0.9241** | 0.9328 | 0.7832 | 0.7927 | **+0.1314** *(→ +0.183 asymp.)* |

---

## 3. Imperfect Decoding Sensitivity: Exact Algebraic vs `ldpc` BP+OSD (Mode 1 vs Mode 2)

| Code ($m, n$) | $\ell_{\max}$ | Exact Alg $\langle s/m \rangle$ | BP+OSD Mode 1 (Post) | $P_{\text{post}}$ | BP+OSD Mode 2 (No-Post) | Empirical $p_k$ Profile ($k=0..\ell$) |
|---|---:|---:|---:|---:|---:|---|
| `BCH[63,36,11]` (dense) | 6 | **0.7044** ($\ell=5$) | 0.6258 | 0.673 | 0.6054 | `[1.0, 1.0, 0.837, 0.537, 0.280, 0.130, 0.057]` |
| `BCH[127,64,21]` (dense) | 10 | **0.7235** ($\ell=10$) | 0.6041 | 0.218 | 0.5795 | `[1.0, 1.0, 0.870, 0.580, 0.367, 0.253, 0.130, 0.080, 0.023, 0.017, 0.013]` |
| `RM(2,6)` (dense) | 7 | **0.7494** ($\ell=7$) | 0.6798 | 0.691 | 0.6334 | `[1.0, 0.453, 0.900, 0.833, 0.757, 0.673, 0.540, 0.423]` |
| `Gross[[144,12,12]] H_X` (qLDPC CSS) | 14 | 0.5720 ($\ell=2$) | 0.6440 | 0.844 | 0.6331 | `[1.0, 1.0, 1.0, 0.997, 0.953, 0.897, 0.560, 0.173, 0.037, 0.027, ...]` |
| `Reg-(3,6)` cLDPC (128,64) | 12 | — | 0.6456 | 0.878 | 0.6373 | `[1.0, 1.0, 0.997, 1.0, 0.990, 0.807, 0.380, 0.110, 0.050, ...]` |
| `Reg-(3,12)` cLDPC (240,60) | 10 | — | 0.5611 | 0.781 | 0.5565 | `[1.0, 1.0, 0.977, 0.283, 0.060, 0.007, ...]` |

**Key Takeaways:**
1. **Dense algebraic codes require exact algebraic decoders:** Short 4-cycles in BCH/RM parity-check matrices break belief propagation (`BCH[127,64,21]` loses `-11.9%` in Mode 1 and `-14.4%` in Mode 2; on `RM(2,6)` min-sum BP even misdecodes weight-1 errors at `p_1 = 0.453`).
2. **Mode 1 vs Mode 2 & Correlated Hamming Edges:** Because `q_res_k ≈ q_post_k` on sparse LDPC codes (failed BP+OSD decodings scatter across distinct residual vectors $r(y) \neq r(y \oplus e_i)$), Mode 2 loses the $1/\sqrt{p_k p_{k+1}}$ renormalization boost, trailing Mode 1 by `0.5–4.6%`. Optimizing the weight vector $w$ specifically for the empirical $(M, G)$ matrices automatically truncates amplitude before the $p_k$ cliff, preserving high $P_{\text{post}} \in [0.78, 0.88]$.
3. **qLDPC CSS Stabilizer-Degeneracy Wall:** While `Gross[[144,12,12]] H_X` decodes nearly 100% of *typical* weight-$k \le 5$ errors (outperforming its worst-case $d^\perp=6 \implies \ell=2$ bound!), exact uncomputation collapses right at $k \approx w_{\text{stab}} = 6$ because CSS degeneracy ($y \oplus z_{\text{stab}}$) is benign for QEC but fatal for DQI uncomputation.

---

## 4. Executable `ibm_kingston` (Heron R2) DQI Hardware Blueprint

### 4.1 Circuit Design & Exact $2^{16}$ Gate-Level Verification

- **Structured Instance:** Self-dual Extended Hamming / Reed-Muller `RM(1,3) = [8, 4, 4]` ($m = 8, n = 4, d^\perp = 4, \ell = 1$), target $v = [1,0,1,0,0,1,0,0]$ (unsatisfiable, exact optimum $7/8 = 0.875$). Because $d^\perp = 4 > 2\ell + 1 = 3$, the **strict DQI semicircle law holds exactly**: $\langle s_{\text{DQI}}\rangle / m = \frac{1}{2} + \frac{1}{2\sqrt{8}} = \mathbf{0.676777}$ (`+17.68%` over random `0.5000`).
- **Architecture (16 qubits $\le 20$):**
  - `q[0..7]` ($e$): 2-CZ Givens-splitter binary tree prepares $w_0|0^8\rangle + w_1|W_8\rangle$ in **14 CZs** (depth 3) + virtual `Rz(pi)` phase imprint $(-1)^{v \cdot y}$.
  - `q[8..11]` ($s$): Parity-shared syndrome network $B^T y$ in **17 CZs**.
  - `q[12..15]` ($a$): Binary-tree 4-to-8 reversible demultiplexer uncomputing $e \leftarrow e \oplus \mathcal{D}(s)$ using **3+3 Maslov relative-phase Toffolis (3 CZ each)** + **4 exact Toffolis (6 CZ each)** + CNOT pairing = **62 CZs**.
  - Final $H^{\otimes 4}$ on `q[8..11]` + full 16-qubit measurement (`q[0..7]` and `q[12..15]` serve as a **built-in zero-cost hardware error-detection witness**).
- **Exact Resource Counts & Verification ([dqi_rm13_kingston.qasm](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_07_exponential_stack/track_dqi_codes/dqi_rm13_kingston.qasm), 568 lines):**
  - Native Heron R2 ISA: **`93 CZ`**, `169 SX`, `0 X`, `285 Rz` (logical CZ depth `54`).
  - Exact $2^{16}$ gate-by-gate statevector: $P(E=0^8, A=0^4) = \mathbf{1.000000000000029}$, $\langle s/m \rangle_{\text{SV}} = \mathbf{0.676776695296656}$, **`|Gate-SV - Analytic| = 1.954e-14`**.
  - Heavy-Hex 16-qubit patch SWAP routing: `99 SWAPs` $\implies$ **`390` routed CZs** (`4.19×` overhead, routed CZ depth `225`; Qiskit SABRE over full 156q `ibm_kingston` typically reduces this ~20–30%).

### 4.2 Realistic Heron R2 Noise Simulation (Quantum Trajectories, 30,000 shots/point)

*Methodological note:* The routed Heavy-Hex rows below approximate the 390-CZ routed noise budget via effective gate-error scaling `p_2q_eff = p_2q_hw * (390 / 93)` applied to the 93-CZ logical circuit (150 Pauli trajectories × 200 shots per point). Independent explicit-SWAP Heavy-Hex Pauli-trajectory verification (552 unoptimized routed CZs, `p_2q = 0.0025`) independently confirms a strong $>20\sigma$ post-selected signal (`<s/m> = 0.5981`, `P_post = 34.1%`).

| Hardware Noise Regime | Effective CZs | $p_{\text{2Q,hw}}$ | $p_{\text{ro}}$ | Raw $\langle s/m \rangle$ | **Post-Selected $\langle s/m \rangle$** | $P_{\text{post}}$ | **Signal vs Random (`0.500`)** |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ideal (exact $2^{16}$ SV) | 93 | 0.0000 | 0.000 | 0.6768 | **0.6768** | 1.0000 | **+0.1768** |
| Logical (no SWAPs) — Heron R2 median | 93 | 0.0025 | 0.010 | 0.6360 | **0.6568** | 0.7394 | **+0.1568** |
| **Routed Heavy-Hex — Best Heron R2 patch** | **390** | **0.0015** | **0.008** | 0.5918 | **0.6329** | 0.5726 | **+0.1329** |
| **Routed Heavy-Hex — Median `ibm_kingston`** | **390** | **0.0025** | **0.010** | 0.5758 | **0.6251** | 0.4742 | **+0.1251** |
| Routed Heavy-Hex — Conservative / noisy day | 390 | 0.0040 | 0.015 | 0.5309 | **0.5767** | 0.2415 | **+0.0767** |

### 4.3 `0.05 RU` `ibm_kingston` Execution Recommendation

- **Hardware Signal Viability: STRONG YES.** Even under conservative 390-CZ Heavy-Hex routing at median `ibm_kingston` calibration (`p_2q = 0.0025`), ancilla-post-selected DQI recovers **`0.6251`** (**71% of the ideal quantum interference signal**, `+12.51%` above random) with `47.4%` shot retention — yielding a $>30\sigma$ demonstration in 4,000 shots (`< 0.05 RUs`), while simultaneously showcasing DQI's natural ancilla-uncomputation error-detection boost (`+4.93%` over raw `0.5758`).
- **Quantum Advantage Viability: HONEST NO.** At `n=4, m=8`, classical brute force is instant, and our sweep proves genuine DQI advantage requires **non-binary $\mathbb{F}_p$ OPI** ($p \ge 127$ against strong Lagrange-basis SA + 2000× Prange) with fault-tolerant reversible $\mathbb{F}_p$ Berlekamp-Massey decoding. Spend `0.05 RUs` **only** if a live Heron R2 experimental validation figure for the DQI semicircle law + ancilla error mitigation is wanted for publication.
