# Beyond Bent Functions: Zero-Ancilla Algebraic Cubic Compilation for Non-Bent MAX-3-SAT / 3-XOR-PUBO Phase Oracles

**Date:** 2026-12-06  
**Repository Folder:** `research_updates/2026_12_06_max3sat_qaoa_benchmark/`  
**Staged Hardware QASM 3.0 Files:** `browser_sandbox/references/max3sat_{14q,16q}_{naive,compiled}.qasm`  
**Target Hardware:** IBM Quantum `ibm_kingston` (Heron r2, 156 qubits, heavy-hex, `open-instance`, `us-east`, 4/4 live A/B jobs completed, 4,096 shots/job)

---

## Executive Summary

While our earlier work established exact zero-ancilla algebraic cubic compilation (Dickson symplectic normal form, Theorem 1 closed-form $(4k+3)$ $T$-count synthesis, Half-`CCZ` shared-pair factoring, and exact $\mathbb{Z}_8$ TODD) on rotation-symmetric bent functions, **none of these primitives rely on bentness**. Here we apply the exact same 0-ancilla compiler directly to **real-world non-bent combinatorial optimization phase oracles**—specifically structured **Cubic MAX-3-SAT / 3-XOR-PUBO** cost Hamiltonians at the exact $\pi$-phase point $U_C(\pi) = e^{-i\pi H_C}$ (used in QAOA phase separators, Grover/amplitude-amplification SAT oracles, and Bernstein–Vazirani-over-Cubic planted-key queries):

1. **Matched 14-Qubit & 16-Qubit Connected Non-Bent MAX-3-SAT Family ($\mathcal{S}_d$, $n = 2d + 4$):**
   Models industrial **Conditional At-Most-One (AMO) Resource-Exclusion Scheduling** coupled through a shared-pair coordination bus (two $K_d$ mutual-exclusion cliques controlled by mode variables + 4 inter-module shared-pair bridge clauses; single connected hypergraph, explicitly non-bent with 10 and 22 distinct Walsh magnitudes).
   - **`MAX3SAT-14` ($d=5$, $n=14$, $M=24$ cubic clauses):**
     - **FTQC (`T`-count, 0 ancillas):** `168 T` (naive) $\to$ `35 T` (`31 T` merged) via Dickson + shared-pair $\to$ **`29 T`** via closed-form Theorem 1 $(4k+3)$ $\to$ **`27 T`** via exact $\mathbb{Z}_8$ TODD (**`6.22×` cut, `-83.93%`**; exhaustively verified on all **16,384** states mod 8).
     - **NISQ (`ibm_kingston` A/B pair):** `24 CCZ` (`144` 2Q-equiv) $\to$ **`5 CCZ` + `30 CX` (`60` 2Q-equiv)** (**`-79.17% CCZ` (`4.80×`), `-58.33%` 2Q-equiv (`2.40×`)**, `0 CZ`, `0` ancillas).
   - **`MAX3SAT-16` ($d=6$, $n=16$, $M=34$ cubic clauses):**
     - **FTQC (`T`-count, 0 ancillas):** `238 T` (naive) $\to$ `49 T` (`45 T` merged) via Dickson + shared-pair $\to$ **`37 T`** via closed-form Theorem 1 $(4k+3)$ $\to$ **`35 T`** via exact $\mathbb{Z}_8$ TODD (**`6.80×` cut, `-85.29%`**; exhaustively verified on all **65,536** states mod 8).
     - **NISQ (`ibm_kingston` A/B pair):** `34 CCZ` (`204` 2Q-equiv) $\to$ **`7 CCZ` + `38 CX` (`80` 2Q-equiv)** (**`-79.41% CCZ` (`4.86×`), `-60.78%` 2Q-equiv (`2.55×`)**, `0 CZ`, `0` ancillas).
2. **Cyclic 3-XOR-SAT Ring Benchmarks (`3XOR-Ring-14` & `3XOR-Ring-16`):**
   - `3XOR-Ring-14` ($c_{14}$, $M=14$): `98 T` $\to$ `49 T` (Half-`CCZ`) $\to$ **`37 T`** exact TODD (**`2.65×` cut, `-62.24%`**). Notably, running TODD blindly from naive parity merge stalls at `41 T`, whereas our Half-`CCZ` algebraic warm-start breaks the local minimum down to **`37 T`**.
   - `3XOR-Ring-16` ($c_{16}$, $M=16$): `112 T` $\to$ `56 T` (Half-`CCZ`) $\to$ **`41 T`** exact TODD (**`2.73×` cut, `-63.39%`**, beating naive-start TODD's `47 T` by `6 T`).
3. **Exact Unitary Identity & Sharp Hardware-Verifiable Readout Peaks:**
   - Every compiled oracle $U_f^{\text{compiled}}$ is verified to match $U_f^{\text{naive}}$ **entry-for-entry across all $2^n$ computational basis states** (exact diagonal unitary matrix identity—hence a 100% exact drop-in replacement for QAOA of any depth $p$ or Grover, also explicitly checked in QAOA $p=1$ to `0.000e+00` error), and the exported OPENQASM 3.0 files match in complex128 statevector simulation to **`8.327e-16`** (`14q`) and **`1.055e-15`** (`16q`).
   - Single-query planted-key readout concentrates **`8.5831%`** (`1,406.25×` uniform, `2.78×` over Rank #2) on balanced target `10110101011010` (`0x2d5a`, wt=8) for `MAX3SAT-14`, and **`5.6778%`** (`3,721.00×` uniform, `1.68×` over Rank #2) on balanced target `1010011011010101` (`0xa6d5`, wt=9) for `MAX3SAT-16`.
4. **Depolarizing + Readout Noisy Simulation (`p_2q = 0.002 .. 0.015`, `p_ro = 1.0%`):**
   - At `p_2q = 0.008`–`0.015`, Compiled achieves **`2.00×`–`3.45×`** higher target recovery probability on `MAX3SAT-14` (`5.04%` vs `2.52%` at `p_2q=0.008`; `3.37%` vs `0.98%` at `p_2q=0.015`) and **`2.88×`–`4.87×`** on `MAX3SAT-16` (`2.24%` vs `0.46%` at `p_2q=0.012`, lifting 4,096-shot Unique Rank #1 rate from **`59.9%` $\to$ `99.2%`**).
5. **Live `ibm_kingston` Hardware A/B Breakthroughs (4/4 Jobs Completed, 4,096 Shots Each):**
   - **`MAX3SAT-14` (`0x2d5a`, `10110101011010`):** Naive (`dcat8gco36ts73d4noig`, `144` 2Q-equiv) **fails Rank #1** (Rank #3, `23/4096 = 0.5615%`, `92.0×` uniform), whereas Compiled (`dcat8usaia7s73erv4og`, `60` 2Q-equiv) achieves **Unique Rank #1** with **`75/4096 = 1.8311%` (`300.0×` uniform, Binomial $p = 1.12 \times 10^{-155}$)**—a **`3.26×` live hardware gain** (Fisher exact one-sided $p = 5.58 \times 10^{-8}$, $z = 5.28$) that **rescues the planted solution from Rank #3 to Unique Rank #1**!
   - **`MAX3SAT-16` (`0xa6d5`, `1010011011010101`):** Naive (`dcat9pg6hquc73a844a0`, `204` 2Q-equiv) obtains `14/4096 = 0.3418%` (`224.0×` uniform), whereas Compiled (`dcata706hquc73a844v0`, `80` 2Q-equiv) achieves **Unique Rank #1** with **`49/4096 = 1.1963%` (`784.0×` uniform, Binomial $p = 1.15 \times 10^{-122}$)**—a **`3.50×` live hardware gain** (Fisher exact one-sided $p = 5.16 \times 10^{-6}$, $z = 4.43$), while even reproducing the exact ideal Rank #2 Walsh state (`1010011011010100`, `30` counts; live `#1/#2 = 1.63×` vs. `1.68×` ideal)!

---

## 1. Real-World Non-Bent Problem Construction

### 1.1 Clustered Conditional-AMO MAX-3-SAT / Cubic PUBO Family ($\mathcal{S}_d$, $n = 2d+4$)

In industrial SAT-encoded scheduling, graph coloring, and resource allocation, a ubiquitous motif is a **Conditional At-Most-One (AMO) exclusion constraint**: when mode variable $x_p = 1$, a cluster of $d$ competing tasks $\{x_{u_1}, \dots, x_{u_d}\}$ incurs pairwise conflict clauses $(\bar{x}_p \lor \bar{x}_{u_i} \lor \bar{x}_{u_j})$ ($1 \le i < j \le d$), whose Boolean violation indicator is the cubic monomial $x_p x_{u_i} x_{u_j}$. Coupling two such $d$-task modules through a 2-bit global coordination bus $(x_{2d+2}, x_{2d+3})$ yields a connected $(2d+4)$-variable MAX-3-SAT / Cubic PUBO instance with $M = 2\binom{d}{2} + 4 = d(d-1) + 4$ cubic clauses:

$$
g_{\text{SAT}}^{(d)}(x) \;=\; x_0 \!\!\!\sum_{1 \le i < j \le d}\!\! x_i x_j \;\oplus\; x_{d+1} \!\!\!\!\sum_{d+2 \le i < j \le 2d+1}\!\!\!\! x_i x_j \;\oplus\; x_{2d+2} x_{2d+3}\bigl(x_0 \oplus x_{d+1} \oplus x_1 \oplus x_{d+2}\bigr) \pmod 2.
$$

- **Non-Bentness Verification:**
  - `MAX3SAT-14` ($d=5$, $n=14$, $M=24$): Walsh spectrum takes **10 distinct magnitudes** with $\max_w |\widehat{g}(w)| = 4{,}800$ (vs. flat $|W| \equiv 128$ for a 14-variable bent function); unique Walsh peak at $w^* = \texttt{0x0041}$ ($x_0 = x_6 = 1$) with probability $(4800/16384)^2 = \mathbf{8.5831\%}$ (`1,406.25×` uniform).
  - `MAX3SAT-16` ($d=6$, $n=16$, $M=34$): Walsh spectrum takes **22 distinct magnitudes** with $\max_w |\widehat{g}(w)| = 15{,}616$ (vs. flat $|W| \equiv 256$ for a 16-variable bent function); unique Walsh peak at $w^* = \texttt{0x0081}$ ($x_0 = x_7 = 1$) with probability $(15616/65536)^2 = \mathbf{5.6778\%}$ (`3,721.00×` uniform).
- **Planted-Key Phase Oracle $U_f$:** Adding unit 1-SAT linear terms $f(x) = s_{\text{lin}} \cdot x \oplus g_{\text{SAT}}^{(d)}(x)$ with $s_{\text{lin}} = s^* \oplus w^*$ shifts the unique Walsh-Hadamard peak directly onto a balanced non-trivial planted target $s^*$ (`0x2d5a`, wt=8 for 14q; `0xa6d5`, wt=9 for 16q), eliminating any risk of superconducting $T_1$ amplitude-damping bias toward $|0\cdots 0\rangle$.

### 1.2 Zero-Ancilla Algebraic Compilation Primitives

1. **Zero-`CZ` Dickson Symplectic Normal Form for $K_5$ and $K_6$ Cliques:**
   The skew-symmetric polar form of $Q_{K_d}(y) = \sum_{0 \le i < j < d} y_i y_j$ has $\mathbb{F}_2$-rank $2\lfloor d/2 \rfloor$ ($4$ for $K_5$, $6$ for $K_6$). Applying symplectic Gram–Schmidt yields minimal-CNOT basis changes:
   - **$K_5$ (6 CNOTs/pass):** Transforms $Q_{K_5}(y_0,\dots,y_4)$ into $z_0 z_1 \oplus z_2 z_3 \oplus z_2 \oplus z_3 = z_0 z_1 \oplus \bigl((z_2 \oplus 1)(z_3 \oplus 1) \oplus 1\bigr)$. Wrapping the second `CCZ` in single-qubit `X` gates on $(z_2, z_3)$ plus `Z` on the hub eliminates **all `CZ` gates**, cutting `10 CCZ` (`60` 2Q-equiv) $\to$ **`2 CCZ` + `12 CX` + `0 CZ` (`24` 2Q-equiv)** across full compute + uncompute!
   - **$K_6$ (8 CNOTs/pass):** Transforms $Q_{K_6}(y_0,\dots,y_5)$ into $z_0 z_1 \oplus \bigl((z_2 \oplus 1)(z_3 \oplus 1) \oplus 1\bigr) \oplus z_4 z_5$, cutting `15 CCZ` (`90` 2Q-equiv) $\to$ **`3 CCZ` + `16 CX` + `0 CZ` (`34` 2Q-equiv)**!
2. **Shared-Pair Hyperedge Factoring:**
   The 4-clause bridge $x_{a} x_{b} (x_{u_0} \oplus x_{u_1} \oplus x_{u_2} \oplus x_{u_3})$ computes the 4-bit parity into $u_0$ using 3 `CX` gates, executes **1 `CCZ`**, and uncomputes with 3 `CX` gates (`4 CCZ` = `24` 2Q-equiv $\to$ `1 CCZ` + `6 CX` = `12` 2Q-equiv).
3. **Closed-Form $(4k+3)$ $T$-Count (Theorem 1) & Exact $\mathbb{Z}_8$ TODD:**
   Each controlled symplectic form $x_p \sum_{j=0}^{k-1} z_{2j} z_{2j+1}$ synthesizes directly in $4k+3$ $T$-gates (`11 T` for $K_5$, `15 T` for $K_6$) with 0 ancillas, followed by exact Heyfron–Campbell TODD preserving linear, quadratic, and cubic $\mathbb{F}_2$ invariants simultaneously.

---

## 2. Fault-Tolerant (`T`-Count) Benchmark — Exhaustive $\mathbb{Z}_8$ Proof

All results below were computed and exhaustively verified in exact $\mathbb{Z}_8$ arithmetic across **all $2^n$ computational inputs** (`16,384` states for $n=14$; `65,536` states for $n=16$) by `ftqc_tcount_benchmark.py` (saved in `ftqc_tcount_results.json`):

| Benchmark Instance | $n$ | Clauses $M$ | Naive `CCZ` (`7M T`) | Naive Parity Merge | Dickson / Half-`CCZ` (`CCZ` $\to$ merged $T$) | Theorem 1 $(4k+3)$ | TODD (Naive Start) | **TODD (Alg. Start, Exact $\mathbb{Z}_8$)** | **Total $T$-Count Cut** | Exhaustive $\mathbb{Z}_8$ Check |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| **`MAX3SAT-14`** (Dual $K_5$ + Bridge4) | 14 | 24 | `168 T` (24 `CCZ`) | `56 T` | `5 CCZ` (`35 T` $\to$ `31 T`) | `29 T` | `27 T` | **`27 T`** | **`6.22×` (`-83.93%`)** | 16,384 / 16,384 OK |
| **`MAX3SAT-16`** (Dual $K_6$ + Bridge4) | 16 | 34 | `238 T` (34 `CCZ`) | `94 T` | `7 CCZ` (`49 T` $\to$ `45 T`) | `37 T` | `35 T` | **`35 T`** | **`6.80×` (`-85.29%`)** | 65,536 / 65,536 OK |
| **`3XOR-Ring-14`** (Cyclic $c_{14}$) | 14 | 14 | `98 T` (14 `CCZ`) | `42 T` | `7 CCZ` (`49 T`) | — | `41 T` | **`37 T`** | **`2.65×` (`-62.24%`)** | 16,384 / 16,384 OK |
| **`3XOR-Ring-16`** (Cyclic $c_{16}$) | 16 | 16 | `112 T` (16 `CCZ`) | `48 T` | `8 CCZ` (`56 T`) | — | `47 T` | **`41 T`** | **`2.73×` (`-63.39%`)** | 65,536 / 65,536 OK |

**Two Notable Compiler Findings:**
1. **Cross-Module $T$-Sharing Beyond Blockwise Theorem 1:** Blockwise Theorem 1 $(4k+3)$ gives closed-form `11 + 11 + 7 = 29 T` (`MAX3SAT-14`) and `15 + 15 + 7 = 37 T` (`MAX3SAT-16`) in $O(n)$ time with zero search. Running exact $\mathbb{Z}_8$ TODD across the full coupled hypergraph exploits the shared hub qubits (`q[0], q[6]` in 14q; `q[0], q[7]` in 16q) between the AMO cliques and the coordination bridge to shave an additional `2 T` (`29 -> 27 T` and `37 -> 35 T`).
2. **Algebraic Warm-Start Escapes TODD Local Minima:** On cyclic 3-XOR-SAT rings (`c_14`, `c_16`), running TODD directly from naive parity merge gets trapped (`42 -> 41 T` at 14q; `48 -> 47 T` at 16q), whereas warm-starting TODD from our Half-`CCZ` factorization breaks out of the local minimum to **`37 T`** (`-4 T`) and **`41 T`** (`-6 T`).

---

## 3. NISQ Hardware-Ready A/B Circuits (`ibm_kingston`) & Exact Verification

Both A/B pairs use identical standard OPENQASM 3.0 syntax (`stdgates.inc`, `h q[c]; ccx q[a], q[b], q[c]; h q[c];` for every `CCZ`, zero ancillas, and symmetric `barrier q;` black-box boundaries around the oracle). Verified directly from the exported `.qasm` files by `build_max3sat_qasm_circuits.py` (`circuit_verification_summary.json`):

| Benchmark Pair | Qubits | Clauses | Target Bitstring (Hex, wt) | Variant | `CCZ` | Raw `CX` | `2Q-equiv` (`CX + 6·CCZ`) | Cuts (`CCZ` / `2Q-eq`) | Ideal `P(s*)` (SNR vs. Unif.) | Rank #1 / #2 Ratio | Exact Verification |
|---|---:|---:|---|---|---:|---:|---:|---|---:|---:|---|
| **`max3sat_14q`** | 14 | 24 | `10110101011010` (`0x2d5a`, wt=8) | Naive | 24 | 0 | **144** | — | `8.5831%` (`1,406.25×`) | `2.78×` | Exact $U$ on 16,384 states; QASM3 `max_err = 8.327e-16`; QAOA $p=1$ err `0.000e+00` |
| **`max3sat_14q`** | 14 | 24 | `10110101011010` (`0x2d5a`, wt=8) | **Compiled** | **5** | **30** | **60** | **`-79.17%` (`4.80×`) / `-58.33%` (`2.40×`)** | `8.5831%` (`1,406.25×`) | `2.78×` | Identical unitary & statevector |
| **`max3sat_16q`** | 16 | 34 | `1010011011010101` (`0xa6d5`, wt=9) | Naive | 34 | 0 | **204** | — | `5.6778%` (`3,721.00×`) | `1.68×` | Exact $U$ on 65,536 states; QASM3 `max_err = 1.055e-15`; QAOA $p=1$ err `0.000e+00` |
| **`max3sat_16q`** | 16 | 34 | `1010011011010101` (`0xa6d5`, wt=9) | **Compiled** | **7** | **38** | **80** | **`-79.41%` (`4.86×`) / `-60.78%` (`2.55×`)** | `5.6778%` (`3,721.00×`) | `1.68×` | Identical unitary & statevector |

---

## 4. Depolarizing + Readout Noisy Simulation (`p_2q = 0.002 .. 0.015`)

Simulated via exact gate-level Monte Carlo quantum trajectories on the full 6-`CX` + 7-`T/Tdg` Clifford+$T$ Toffoli expansion (`noisy_benchmark_sim.py`, `noisy_sim_results.json`):
- **Noise Model:** 2-qubit depolarizing error $p_{2q} \in \{0.002, 0.004, 0.006, 0.008, 0.010, 0.012, 0.015\}$ after every `CX` (15 non-identity 2Q Paulis equally weighted); 1-qubit depolarizing error $p_{1q} = 0.1\, p_{2q}$ after every 1Q gate; exact separable symmetric readout bit-flip channel $p_{\text{ro}} = 1.0\%$ per qubit (IBM Heron r2 median).
- **Trajectories & Finite-Shot Trials:** `300` full quantum trajectories/point for `MAX3SAT-14` (`seed=20261206`) and `120` trajectories/point for `MAX3SAT-16` (`seed=20261207`); `1,000` multinomial 4,096-shot hardware trials/point to estimate the Unique Rank #1 recovery rate.

### 4.1 `MAX3SAT-14` (`14q`: Naive `144 CX / 300 1Q` vs. Compiled `60 CX / 101 1Q`, Ideal `P(s*) = 8.583%`)

| $p_{2q}$ | Naive `P(s*)` | Compiled `P(s*)` | **`P(s*)` Gain** | Naive Hellinger $F_H$ | Compiled Hellinger $F_H$ | `$F_H$` Gain | Naive Exp. Counts (/4096) | Compiled Exp. Counts (/4096) | Naive 4k Rank #1 Rate | Compiled 4k Rank #1 Rate |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0.002` | `5.803%` | **`6.726%`** | `1.16×` | `0.7966` | **`0.8822`** | `1.11×` | `237.7` | **`275.5`** | `100.0%` | **`100.0%`** |
| `0.004` | `4.237%` | **`5.886%`** | `1.39×` | `0.7036` | **`0.8541`** | `1.21×` | `173.5` | **`241.1`** | `100.0%` | **`100.0%`** |
| `0.006` | `3.176%` | **`5.261%`** | `1.66×` | `0.6182` | **`0.8356`** | `1.35×` | `130.1` | **`215.5`** | `100.0%` | **`100.0%`** |
| `0.008` | `2.523%` | **`5.041%`** | `2.00×` | `0.5776` | **`0.8071`** | `1.40×` | `103.3` | **`206.5`** | `100.0%` | **`100.0%`** |
| `0.010` | `2.363%` | **`4.139%`** | `1.75×` | `0.5667` | **`0.7874`** | `1.39×` | `96.8` | **`169.5`** | `100.0%` | **`100.0%`** |
| `0.012` | `1.491%` | **`3.833%`** | `2.57×` | `0.4889` | **`0.7584`** | `1.55×` | `61.1` | **`157.0`** | `99.9%` | **`100.0%`** |
| `0.015` | `0.977%` | **`3.371%`** | **`3.45×`** | `0.4419` | **`0.7309`** | **`1.65×`** | `40.0` | **`138.1`** | `96.3%` | **`100.0%`** |

### 4.2 `MAX3SAT-16` (`16q`: Naive `204 CX / 413 1Q` vs. Compiled `80 CX / 126 1Q`, Ideal `P(s*) = 5.678%`)

| $p_{2q}$ | Naive `P(s*)` | Compiled `P(s*)` | **`P(s*)` Gain** | Naive Hellinger $F_H$ | Compiled Hellinger $F_H$ | `$F_H$` Gain | Naive Exp. Counts (/4096) | Compiled Exp. Counts (/4096) | Naive 4k Rank #1 Rate | Compiled 4k Rank #1 Rate |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0.002` | `3.207%` | **`4.207%`** | `1.31×` | `0.9031` | **`0.9510`** | `1.05×` | `131.4` | **`172.3`** | `99.9%` | **`100.0%`** |
| `0.004` | `2.150%` | **`3.932%`** | `1.83×` | `0.8259` | **`0.9334`** | `1.13×` | `88.1` | **`161.0`** | `98.6%` | **`100.0%`** |
| `0.006` | `1.607%` | **`3.283%`** | `2.04×` | `0.7829` | **`0.9044`** | `1.16×` | `65.8` | **`134.5`** | `94.4%` | **`99.9%`** |
| `0.008` | `1.040%` | **`2.999%`** | `2.88×` | `0.7184` | **`0.8786`** | `1.22×` | `42.6` | **`122.9`** | `93.0%` | **`99.7%`** |
| `0.010` | `0.874%` | **`2.520%`** | `2.88×` | `0.6825` | **`0.8570`** | `1.26×` | `35.8` | **`103.2`** | `84.3%` | **`99.8%`** |
| `0.012` | `0.460%` | **`2.238%`** | **`4.87×`** | `0.6532` | **`0.8392`** | `1.28×` | `18.8` | **`91.7`** | `59.9%` | **`99.2%`** |
| `0.015` | `0.497%` | **`1.478%`** | `2.98×` | `0.6104` | **`0.7844`** | **`1.29×`** | `20.3` | **`60.5`** | `74.1%` | **`93.5%`** |

*(Note: Small non-monotonicity between `p_2q=0.012` and `0.015` on `16q` Naive (`0.460%` vs `0.497%`) reflects Monte Carlo sampling variance over 120 trajectories, $\sigma_{\text{MC}} \approx 0.05\%$. Importantly, this simulation models all-to-all connectivity without heavy-hex SWAP routing; on physical `ibm_kingston` heavy-hex topology, transpiling 24–34 dense $K_5$/$K_6$ `CCZ` triangles incurs a large additional SWAP penalty for Naive relative to Compiled's 5–7 `CCZ`s, amplifying the live hardware A/B separation even further!)*

---

## 5. Live Hardware A/B Validation on IBM `ibm_kingston` (4/4 Jobs, 4,096 Shots Each)

All four staged OPENQASM 3.0 circuits were executed head-to-head on IBM Quantum **`ibm_kingston`** (Heron r2, 156 qubits, `open-instance`, `us-east`, 4,096 shots/job, 3s QPU time/job, total `0.188135 RUs`; screenshot archived in `ibm_kingston_max3sat_ab_evidence.png`):

| Benchmark | Variant (`2Q-equiv`) | IBM Job ID | RUs | Target Bitstring | Count / 4096 | Prob. | Rank | Runner-Up (#1/#2) | SNR vs. Unif. | Exact Binomial $p$ (Poisson $p$) | Bonferroni-Binomial $p$ | Live A/B Gain (Fisher $p$) |
|---|---|---|---:|---|---:|---:|:---:|---|---:|---:|---:|---:|
| **`MAX3SAT-14`** | Naive (`24 CCZ`, `144`) | `dcat8gco36ts73d4noig` | `0.047021` | `10110101011010` (`0x2d5a`) | `23` | `0.5615%` | **#3 (Fail)** | #1 `11110101011010` (`29`), #2 `10110101011011` (`26`) | `92.0×` | `4.07e-37` (`4.33e-37`) | `6.67e-33` | — |
| **`MAX3SAT-14`** | **Compiled (`5 CCZ + 30 CX`, `60`)** | **`dcat8usaia7s73erv4og`** | `0.046758` | `10110101011010` (`0x2d5a`) | **`75`** | **`1.8311%`** | **#1 (Unique)** | #2 `01110101011010` (`54`, `1.39×`) | **`300.0×`** | **`1.12e-155`** (`2.21e-155`) | **`1.84e-151`** | **`3.26×`** ($p = 5.58 \times 10^{-8}$, $z=5.28$) |
| **`MAX3SAT-16`** | Naive (`34 CCZ`, `204`) | `dcat9pg6hquc73a844a0` | `0.047438` | `1010011011010101` (`0xa6d5`) | `14` | `0.3418%` | #1 (Unique) | #2 `1010011001010101` (`6`, `2.33×`) | `224.0×` | `1.47e-28` (`1.50e-28`) | `9.63e-24` | — |
| **`MAX3SAT-16`** | **Compiled (`7 CCZ + 38 CX`, `80`)** | **`dcata706hquc73a844v0`** | `0.046918` | `1010011011010101` (`0xa6d5`) | **`49`** | **`1.1963%`** | **#1 (Unique)** | #2 `1010011011010100` (`30`, `1.63×`) | **`784.0×`** | **`1.15e-122`** (`1.54e-122`) | **`7.57e-118`** | **`3.50×`** ($p = 5.16 \times 10^{-6}$, $z=4.43$) |

### Key Hardware Diagnostics & Sim-to-Hardware Agreement
1. **14-Qubit Rank Rescue (`Rank #3 -> Unique Rank #1`, `3.26×` Gain):** Under naive compilation (`dcat8gco36ts73d4noig`), heavy-hex noise pushes the true planted solution `10110101011010` down to Rank #3 (`23` counts), overtaken by Hamming-distance-1 error strings `11110101011010` (`29`) and `10110101011011` (`26`). Zero-ancilla Dickson + shared-pair compilation (`dcat8usaia7s73erv4og`) boosts the target to **`75 / 4096` (`1.8311%`, `300.0×` uniform)**, rescuing Unique Rank #1 by a `21`-count margin over Rank #2 (`54`) with two-proportion $z = 5.28$ (exact one-sided Fisher $p = 5.58 \times 10^{-8}$, two-proportion $p = 6.30 \times 10^{-8}$).
2. **16-Qubit Spectral Fidelity & `3.50×` Gain:** Compiled `MAX3SAT-16` (`dcata706hquc73a844v0`) triples-plus the target signal from `14` $\to$ **`49 / 4096` (`1.1963%`, `784.0×` uniform, exact Fisher $p = 5.16 \times 10^{-6}$, $z = 4.43$)**. Even more remarkably, its measured Rank #2 outcome `1010011011010100` (`30` counts) matches the **exact ideal Rank #2 Walsh state** of `MAX3SAT-16` (`circuit_verification_summary.json`), with live `#1/#2` contrast **`49/30 = 1.633×`** tracking the noiseless theoretical ratio **`1.684×`** within `3%`!
3. **Quantitative Agreement with Depolarizing + Readout Simulation:** The observed live hardware A/B gains (**`3.26×`** at 14q, **`3.50×`** at 16q) align tightly with our pre-execution noisy simulation sweep at effective heavy-hex 2Q error $p_{2q} \approx 0.012\text{--}0.015$ (predicted `3.45×` at 14q $p_{2q}=0.015$ and `2.98×–4.87×` at 16q $p_{2q}=0.012\text{--}0.015$).

---

## 6. Reproducibility & File Index
- `ftqc_tcount_benchmark.py` / `ftqc_tcount_results.json`: Exact $\mathbb{Z}_8$ exhaustive FTQC $T$-count benchmark & TODD parity certificates.
- `build_max3sat_qasm_circuits.py` / `circuit_verification_summary.json`: Exact unitary verifier, QAOA $p=1$ drop-in check, OPENQASM 3.0 exporter & parsed-QASM complex128 verifier.
- `noisy_benchmark_sim.py` / `noisy_sim_results.json`: Gate-level depolarizing + exact readout noise sweep (`p_2q = 0.002 .. 0.015`).
- `qasm/max3sat_{14q,16q}_{naive,compiled}.qasm` (mirrored to `browser_sandbox/references/max3sat_{14q,16q}_{naive,compiled}.qasm`): Verified hardware-ready OPENQASM 3.0 circuits.
- `ibm_kingston_max3sat_ab_evidence.png`: Direct IBM Quantum Platform evidence screenshot covering the 4 live `ibm_kingston` MAX-3-SAT A/B jobs (`dcat8gco36ts73d4noig`, `dcat8usaia7s73erv4og`, `dcat9pg6hquc73a844a0`, `dcata706hquc73a844v0`).
