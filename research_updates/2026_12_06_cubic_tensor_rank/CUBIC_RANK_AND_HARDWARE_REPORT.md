# Cubic Symmetric Tensor Rank, Minimal $T$-Count Compilation & Live `ibm_kingston` Hardware Validation

**Date:** 2026-12-06  
**Repository:** `hrsbf-bent-verification` (`research_updates/2026_12_06_cubic_tensor_rank/`)  
**Hardware Tested:** IBM Quantum `ibm_kingston` (Heron r2, 156 qubits, heavy-hex, `open-instance`, 4,096 shots/job)

---

## Executive Summary

We establish three general algebraic theorems that collapse the non-Clifford (`T`-gate and `CCZ`-gate) complexity of cubic phase oracles and higher-degree Walsh-dual oracles for rotation-symmetric (RS) bent functions with **zero ancilla qubits**, verify every construction in exact $\mathbb{Z}_8$ phase arithmetic and full complex statevector simulation (up to $2^{16} = 65{,}536$ amplitudes, error $\le 1.3 \times 10^{-17}$), and validate the resulting compressed circuits live on **`ibm_kingston`**:

1. **Theorem 1 — Closed-Form $(4k+3)$ $T$-Count for Controlled Symplectic Forms & $U_{F_m}$ (0 ancillas):**  
   Every controlled symplectic phase operator $U(p, z) = (-1)^{p \sum_{j=0}^{k-1} z_{2j} z_{2j+1}}$ admits an exact zero-ancilla Clifford+$T$ synthesis using **$4k+3$ $T$-gates** (cutting naive `7k` by 42.9% asymptotically), yielding $T(U_{F_m}) \le 4m+2$ ($3 \nmid m$) and $T(U_{F_m}) \le 4m-6$ ($3 \mid m$).
2. **Theorem 2 — $O(n^2)$ Non-Clifford Complexity for $\mathcal{A}_{\mathrm{Jordan}}(2^k)$ (Improving Paper 1's $O(n^3)$ $\to$ $O(n^2)$, 0 ancillas):**  
   Combining row-wise Dickson symplectic normal form + 4-$T$ Margolus relative-phase Toffolis (`rccx`) with exact adjoint phase cancellation on $\lambda_J^{-1}$ and TODD optimization on $c_J(x)$ reduces the $n=16$ quintic-dual witness `0x68719e73eff` ($\deg(\tilde{f})=5$, 1,024 `C4Z` naive) from **`427 T` (Paper 1) $\to$ `103 T`** (**4.15× cut**, verified across all 65,536 states to max error **`1.313e-17`**).
3. **Theorem 3 — Half-`CCZ` Factorization & TODD Compression of Cyclic Cubics $c_m(t)$:**  
   The algebraic factorization $c_{2r}(t) = \sum_{j=0}^{r-1} t_{2j+1} t_{2j+2} (t_{2j} \oplus t_{2j+3})$ halves `CCZ` count ($m \to m/2$, depth-2 `CCZ`/oracle), while exact TODD reduces $c_8(t)$ from **`56 T` $\to$ `21 T`** (`42 T` total vs. `112 T` naive, **2.67× cut**).
4. **Live `ibm_kingston` Hardware Breakthroughs (2/2 Rank #1, 4,096 shots each):**
   - **16-qubit `c_8` RESURRECTED from `0.00%` to Unique Rank #1 (`dcapk5g6hquc73a7t6lg`):** Compressing `16q c_8` (`0xb5ca`) from `16 CCZ` (`144` 2Q-equiv, **`0/4096 = 0.00%`** on both `ibm_kingston` and `ibm_fez`) to Half-`CCZ` (`8 CCZ`, `104` 2Q-equiv) recovers `1011010111001010` at **Unique Rank #1 (`9/4096 = 0.22%`, `144.0×` uniform, $p = 3.79 \times 10^{-17}$)**!
   - **First-Ever 14-qubit Non-$\mathcal{M}^\#$ Quartic-Dual Hidden Shift at Rank #1 (`dcapm0q47qes73blfth0`):** Our permutation-free Dickson + linear-absorption + Margolus `rccx` compiler compresses `14q F_7` ($\deg(\tilde{f})=4$, 0 ancillas, 0 `C^3Z`) to `172` 2Q-equiv and recovers `10101101011010` (`0x2b5a`) at **Rank #1 (`8/4096 = 0.20%`, `32.0×` uniform, $p = 3.03 \times 10^{-10}$)**, with **12/12 top outcomes matching all 7 bits of Block A (`1011010`)**.

---

## 1. Theorem 1 — Closed-Form $(4k+3)$ $T$-Count for Controlled Symplectic Forms

Let $z = (z_0, \dots, z_{2k-1}) \in \mathbb{F}_2^{2k}$ and $p \in \mathbb{F}_2$. Define recursively:
$$
A_1 = \{e_0, e_1, e_0 \oplus e_1\}, \qquad
A_k = \{e_{2k-2}, e_{2k-1}\} \cup \bigl((e_{2k-2} \oplus e_{2k-1}) \oplus A_{k-1}\bigr), \qquad
S_k = \{p\} \cup A_k \cup (p \oplus A_k).
$$
Then $|A_k| = 2k+1$ and $|S_k| = 4k+3$. By induction on $k$:
$$
\sum_{a \in A_k} (a \cdot z) \equiv 2\sum_{j=0}^{k-1} z_{2j} z_{2j+1} + 2 L_k(z) \pmod{4},
$$
so the $T$-phase sum $\sum_{s \in S_k} (s \cdot (p, z)) \pmod 8$ reproduces $4\,p\sum_{j=0}^{k-1} z_{2j} z_{2j+1}$ up to an exact Clifford ($\mathbb{Z}_4$-quadratic) remainder, with **zero ancillas**.

Applying Dickson's symplectic normal form to the odd-part non-$\mathcal{M}^\#$ RS bent family $F_m(a,b) = h_m(a) \oplus h_m(b) \oplus \mathrm{par}(a)\mathrm{par}(b)$ ($N = 2m$, odd $m \ge 5$, where $\mathrm{rank}(R|_{E_{m-1}}) = m-1$ for $3 \nmid m$ and $m-3$ for $3 \mid m$):

| $m$ | $N=2m$ | $3 \mid m$ | $\mathrm{rank}(R\|_E)$ | Dickson `CCZ`/blk | Naive $T$/blk | Closed-Form $(4k+3)$ $T$/blk | Total $T(U_{F_m})$ | Savings |
|---:|---:|:---:|---:|---:|---:|---:|---:|---:|
| 5 | 10 | No | 4 | 2 | 14 | **11** | **22** | 21.4% |
| 7 | 14 | No | 6 | 3 | 21 | **15** | **30** | 28.6% |
| 9 | 18 | Yes | 6 | 3 | 21 | **15** | **30** | 28.6% |
| 11 | 22 | No | 10 | 5 | 35 | **23** | **46** | 34.3% |
| 13 | 26 | No | 12 | 6 | 42 | **27** | **54** | 35.7% |
| 15 | 30 | Yes | 12 | 6 | 42 | **27** | **54** | 35.7% |

*Verified in `verify_theorem_4k_plus_3_and_quintic.py` (exhaustive $2^{2k+1}$ $\mathbb{Z}_8$ truth tables for $k=1..5$ and exact algebraic identity up to $k=8$).*

---

## 2. Theorem 2 — $O(n^2)$ Non-Clifford Complexity for $\mathcal{A}_{\mathrm{Jordan}}(2^k)$

In Paper 1, inverting the triangular Jordan map $\lambda_J(x)_r = x_r \oplus P_r(x_0, \dots, x_{r-1})$ ($r = 0, \dots, m-1$, $m=n/2$) using monomial-by-monomial `CCX` gates required up to $\sum_{r=2}^{m-1}\binom{r}{2} = \binom{m}{3} = O(n^3)$ `CCX` gates, and $U_{c_J}(x)$ required up to $\binom{m}{3} = O(n^3)$ `CCZ` gates.

**Key Insight (Exact Adjoint Phase Cancellation + Row-wise Dickson Normal Form):**
1. The middle block $U_{\mathrm{mid}} = \mathrm{CZ}_{a, b} \cdot U_{c_J}(a)$ is **100% diagonal in the computational basis of register $a$**. Because each triangular step $r = 1, \dots, m-1$ of $\lambda_J^{-1}$ is a classical bijection on basis states, replacing every `CCX` with a **4-$T$ / 3-`CX` Margolus relative-phase Toffoli (`rccx`)** and uncomputing with the exact adjoint $(\lambda_J^{-1})^\dagger$ cancels **every single relative phase identically across all $2^n$ basis states** with **zero ancillas**.
2. Reducing each quadratic form $P_r(x_0, \dots, x_{r-1})$ via Dickson symplectic Gram–Schmidt on $\{x_0, \dots, x_{r-1}\}$ bounds row $r$ to at most $\lfloor r/2 \rfloor$ `rccx` gates, giving at most $\sum_{r=2}^{m-1} \lfloor r/2 \rfloor \le m^2/4 = O(n^2)$ `rccx` per pass ($\le 2m^2$ $T$-gates for $\lambda_J^{-1} + \lambda_J$).
3. Factoring $c_J(x) = \bigoplus_{i=0}^{m-3} x_i Q_i(x_{i+1}, \dots, x_{m-1})$ and applying Dickson normal form + Theorem 1 to each $x_i Q_i$ bounds $U_{c_J}$ to $O(m^2) = O(n^2)$ $T$-gates (and even fewer via exact TODD).

### Explicit 65,536-State Verification on Quintic-Dual Witness `0x68719e73eff` ($n=16$, $\deg(\tilde{f})=5$)

| Compilation Strategy for $U_{\tilde{f}}$ | Ancillas | `C4Z`/`C3Z` | Non-Clifford Gates | Total $T$-Count | Speedup vs. Paper 1 |
|---|---:|---:|---|---:|---:|
| Naive Dual ANF in $(a,b)$ | 0 | 1,024 `C4Z` + 576 `C3Z` | + 320 `CCZ` | $> 40{,}000\,T$ | — |
| Paper 1 (Jordan Raw `CCX`/`CCZ`) | 0 | 0 | 38 `CCX` + 23 `CCZ` | $427\,T$ | $1.00\times$ |
| **NEW (Dickson + Margolus + TODD)** | **0** | **0** | **20 `rccx` (`80 T`) + `23 T` ($c_J$)** | **$103\,T$** | **$4.15\times$ (75.9% cut)** |

*Verified in `verify_16q_quintic_jordan_circuit.py`:*
- All 65,536 amplitudes of $U_{\tilde{f}} |+\rangle^{\otimes 16}$ match $(-1)^{\tilde{f}(w)} / 256$ to **max error `1.313e-17`** (global phase `+1.0000+0.0000j`).
- Full 16-qubit Hidden Shift circuit recovers `s = 0xcafe` with **`prob = 1.000000000000`**.

---

## 3. Theorem 3 — Half-`CCZ` & TODD Compression of Cyclic Cubics $c_m(t)$

For even $m = 2r$, grouping consecutive triples of $c_m(t) = \sum_{i=0}^{m-1} t_i t_{i+1} t_{i+2}$ yields:
$$
c_{2r}(t) = \sum_{j=0}^{r-1} t_{2j+1} t_{2j+2} (t_{2j} \oplus t_{2j+3}).
$$
Each term is synthesized by `CX(2j+3, 2j); CCZ(2j, 2j+1, 2j+2); CX(2j+3, 2j)`, halving `CCZ` count from $m \to m/2$ in **depth-2 `CCZ` per oracle** (even $j$ in parallel, then odd $j$ in parallel). Exact Heyfron–Campbell TODD (verified on all $2^m$ inputs mod 8) further reduces the Fault-Tolerant $T$-count:

| $m$ | Naive `CCZ` ($7m$ $T$) | Half-`CCZ` | Exact TODD $T$-Count | $T$-Count Cut |
|---:|---:|---:|---:|---:|
| 4 | 4 (`28 T`) | 2 (`14 T`) | **8 $T$** | 71.4% |
| 5 | 5 (`35 T`) | — | **15 $T$** | 57.1% |
| 6 | 6 (`42 T`) | 3 (`21 T`) | **17 $T$** | 59.5% |
| 7 | 7 (`49 T`) | — | **21 $T$** | 57.1% |
| 8 | 8 (`56 T`) | **4 (`28 T`)** | **21 $T$** | **62.5%** |
| 10 | 10 (`70 T`) | 5 (`35 T`) | **27 $T$** | 61.4% |
| 12 | 12 (`84 T`) | 6 (`42 T`) | **31 $T$** | 63.1% |

**NISQ vs. FTQC Tradeoff:** For FTQC (`T`-count metric), TODD cuts $c_8$ to `21 T` (`42 T` total vs. `112 T`), at the cost of non-local parities (`190` CNOTs). For NISQ heavy-hex (`2Q`-count metric), Half-`CCZ` cuts `16q c_8` from `16 CCZ` (`144` 2Q-equiv) to **`8 CCZ` (`104` 2Q-equiv)** while preserving ring locality!

---

## 4. Live Hardware Validation on IBM `ibm_kingston` (4,096 Shots / Job)

Both circuits use strict black-box oracle separation (`barrier q;` between $U_{f(\cdot \oplus s)}$ and $U_{\tilde{f}}$) and were verified to `prob = 1.000000000000` in exact complex statevector simulation (`build_16q_halfccz_and_14q_F7.py`) prior to hardware execution.

| Experiment | Qubits | Dual Degree | Circuit Metrics (`2Q`, `CCZ`, `2Q-equiv`) | IBM Job ID | Backend | Target Bitstring | Target Count / 4096 | Rank | SNR vs. Uniform | Exact Poisson $p$-value |
|---|---:|---:|---|---|---|---|---:|:---:|---:|---:|
| `16q c_8` Baseline (prior) | 16 | 3 | `48` 2Q, `16 CCZ` (**`144`**) | `dca2tdsaia7s73eqngo0` | `ibm_kingston` | `1011010111001010` | `0` (`0.00%`) | Absent | `0.0×` | `1.00` |
| `16q c_8` Baseline (prior) | 16 | 3 | `48` 2Q, `16 CCZ` (**`144`**) | `dcaof8caia7s73ermb00` | `ibm_fez` | `1011010111001010` | `0` (`0.00%`) | Absent | `0.0×` | `1.00` |
| **`16q c_8` Half-`CCZ` (NEW)** | **16** | **3** | **`56` 2Q, `8 CCZ` (`104`)** | **`dcapk5g6hquc73a7t6lg`** | **`ibm_kingston`** | **`1011010111001010`** | **`9` (`0.22%`)** | **#1 (Unique)** | **`144.0×`** | **`3.79e-17`** |
| **`14q F_7` Non-$\mathcal{M}^\#$ (NEW)** | **14** | **4 (Quartic)** | **`136` 2Q, `6 CCZ` (`172`, `12 rccx`, 0 `C^3Z`)** | **`dcapm0q47qes73blfth0`** | **`ibm_kingston`** | **`10101101011010`** | **`8` (`0.20%`)** | **#1 (Tied)** | **`32.0×`** | **`3.03e-10`** |

### Key Hardware Diagnostics
- **`16q c_8` Half-`CCZ` (`dcapk5g6hquc73a7t6lg`, `0.047 RUs`):** Not only does the exact target `1011010111001010` emerge at **Unique Rank #1** (`9` counts vs. `5` for Rank #2, Bonferroni-corrected $p = 2.48 \times 10^{-12}$ across all 65,536 states!), 5 of the next 6 top outcomes are within Hamming distance $1\text{–}3$ of `1011010111001010` (including distance-1 neighbors `1010010111001010` with 5 counts and `1011110111001010` with 4 counts).
- **`14q F_7` Non-$\mathcal{M}^\#$ Quartic Dual (`dcapm0q47qes73blfth0`, `0.048 RUs`):** First-ever 14-qubit non-$\mathcal{M}^\#$ quartic-dual ($\deg(\tilde{f})=4$) recovery at Rank #1 on real quantum hardware with **0 ancillas and 0 `C^3Z`**. Remarkably, **12 out of the top 12 measured bitstrings** share the exact 7-bit lower block `1011010` (`q[6..0]`), reflecting the block-decoupled structure $F_7(a,b) = h_7(a) \oplus h_7(b) \oplus \mathrm{par}(a)\mathrm{par}(b)$ interacting through a single `cz q[6], q[13]` gate across two heavy-hex patches.

---

## 5. Reproducibility & File Index

All scripts, QASM 3.0 circuits, and screenshot evidence are archived in `research_updates/2026_12_06_cubic_tensor_rank/`:
- `analyze_cubic_rank_and_tcount.py`: Exact $\mathbb{Z}_8$ TODD optimizer and $c_m$ / $F_m$ $T$-count tables.
- `verify_theorem_4k_plus_3_and_quintic.py`: Proof verification of Theorem 1 ($k=1..8$) and Theorem 2 resource counts.
- `verify_16q_quintic_jordan_circuit.py`: Full 65,536-amplitude statevector verification of the `103 T` quintic-dual oracle (`max_err = 1.313e-17`).
- `build_compressed_16q_c8.py`: Comparison of TODD (`42 T` / `190 CX`) vs. Half-`CCZ` (`8 CCZ` / `104` 2Q-equiv) for `16q c_8`.
- `build_16q_halfccz_and_14q_F7.py`: Permutation-free Dickson + linear-absorption compiler & exact statevector verifier for `16q c_8` and `14q F_7`.
- `qasm/c8_16q_halfccz_b5ca.qasm`: Verified QASM 3.0 submitted as IBM Job `dcapk5g6hquc73a7t6lg`.
- `qasm/f7_14q_bb_2b5a.qasm`: Verified QASM 3.0 submitted as IBM Job `dcapm0q47qes73blfth0`.
- `ibm_kingston_f7_14q_dcapm0q47qes73blfth0.png`: Direct IBM Quantum Platform screenshot of Job `dcapm0q47qes73blfth0`.
