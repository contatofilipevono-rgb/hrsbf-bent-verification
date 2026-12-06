# Cross-Architecture Hardware Benchmark: IBM Heron r2 (`ibm_kingston`) vs. IonQ Trapped-Ion (`IonQ Forte Enterprise`)

- **Date:** December 5–6, 2026
- **Platforms:**
  - **IBM Quantum `ibm_kingston`** (156-qubit superconducting Heron r2, heavy-hex topology, native `CZ`, `open-instance`, 4,096 shots/job)
  - **IonQ Forte Enterprise** via Open Quantum (`https://www.openquantum.com/`, 36-qubit trapped-ion, all-to-all connectivity, Public Plan half-price, 200 shots/job = 10 Spark credits/job)
- **Circuit Compilation:** Pure IonQ-supported OpenQASM 2.0 gate set (`{cx, h, ry, rz, x, z}` only; diagonal 6-CX + 7-virtual-RZ `CCZ`, 3-CX Margolus `rccx`, 7-CNOT optimal 5-qubit Dickson linear blocks). Exact noiseless complex statevector probability **`1.000000000000`** verified before submission (`compile_ionq_qasm.py`).

---

## 1. Cross-Architecture Comparison: 10-Qubit $F_5$ (Non-$\mathcal{M}^\#$ Cubic RS Bent, Quartic Dual $\deg = 4$, Target `1010110101` = `0x2b5`)

| Platform & Topology | Circuit | Gate Budget | Job ID | Shots | Target Count | Success % | Rank | #2 Peak | #1 / #2 | SNR vs. Uniform ($2^{-10}$) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **IBM `ibm_kingston`** (Heron r2, heavy-hex) | `f5_bb_2b5.qasm` (same shift `0x2b5`) | 134 2Q-equiv (+ SWAPs) | `dca3b24o36ts73d3gri0` | 4,096 | **1,098** | **26.81%** | **#1** | 56 | **19.61×** | **274.5×** |
| **IBM `ibm_kingston`** (Heron r2, heavy-hex) | `f5_bb_*.qasm` (**5-shift mean ± SD**) | 134 2Q-equiv (+ SWAPs) | 5 jobs (see IBM report) | 4,096×5 | **638.4 ± 267.8** | **15.59% ± 6.54%** | **5/5 #1** | 56–126 | **8.25×** | **159.6×** |
| **IonQ Forte Enterprise** (trapped-ion, all-to-all) | `f5_bb_2b5_ionq.qasm` (`public`) | 274 gates (`134 cx`, **0 SWAPs**) | `c6047b4b-727f-4bf6-b767-9959a04f5b1e` | 200 | **26** | **13.00%** | **#1** | 13 | **2.00×** | **133.1×** |

### IonQ Forte Enterprise Top-5 Outcomes (`c6047b4b-727f-4bf6-b767-9959a04f5b1e`, 200 shots, 124 unique bitstrings, entropy `6.27 bits`)
1. `1010110101` (palindrome — invariant under bit reversal, exact target `0x2b5`): **26** (**13.00%**)
2. `1011010101`: **13** (6.50%)
3. `0001010101`: **12** (6.00%)
4. `1011011000`: **4** (2.00%)
5. `1011110101`: **4** (2.00%)

**Key scientific takeaway:** Both superconducting (`ibm_kingston`, heavy-hex) and trapped-ion (`IonQ Forte Enterprise`, all-to-all) hardware independently recover the exact 10-bit hidden shift of the non-$\mathcal{M}^\#$ quartic-dual cubic RS bent function $F_5$ at **Rank #1** (`> 130×` above uniform noise) using our ancilla-free, $C^3Z$-free Dickson + Margolus compilation!

---

## 2. 16-Qubit `c8` Linear-Slope Showdown (`0xb5ca = 1011010111001010`, 16 `CCZ` = `144 cx`)

| Platform & Topology | Circuit | Job ID | Shots | Status | Target Result |
|---|---|---|---:|---|---|
| **IBM `ibm_kingston`** (heavy-hex) | `rotteler_16q_c8.qasm` | `dca2tdsaia7s73eqngo0` | 4,096 | Completed | `0` exact (`13` on Hamming-1 neighbor `1011010111001110`) |
| **IonQ Forte Enterprise** (all-to-all, 0 SWAPs) | `rotteler_16q_c8_ionq.qasm` | `3dd56fb0-54f7-4a5c-8fc4-e197a922083d` | 200 (`10` credits, `public`) | **Queued** (passed precompile) | Pending QPU execution (`https://www.openquantum.com/jobs/3dd56fb0-54f7-4a5c-8fc4-e197a922083d`) |

- **Open Quantum remaining balance:** **5 Spark credits** preserved (`20 / 25` credits spent total).
