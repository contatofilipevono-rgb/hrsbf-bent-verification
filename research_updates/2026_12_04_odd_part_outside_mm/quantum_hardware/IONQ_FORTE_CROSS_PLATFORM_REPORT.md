# Cross-Architecture Hardware Benchmark: IBM Heron r2 (`ibm_kingston`) vs. IonQ Trapped-Ion (`IonQ Forte Enterprise`)

- **Date:** December 5–6, 2026
- **Platforms:**
  - **IBM Quantum `ibm_kingston`** (156-qubit superconducting Heron r2, heavy-hex topology, native `CZ`, `open-instance`, 4,096 shots/job)
  - **IonQ Forte Enterprise** via Open Quantum (`https://www.openquantum.com/`, 36-qubit trapped-ion, all-to-all connectivity, Public Plan half-price, 200 shots/job = 10 Spark credits/job)
- **Circuit Compilation:** Pure IonQ-supported OpenQASM 2.0 gate set (`{cx, h, ry, rz, x, z}` only; diagonal 6-CX + 7-virtual-RZ `CCZ`, 3-CX Margolus `rccx`, 7-CNOT optimal 5-qubit Dickson linear blocks). Exact noiseless complex statevector probability **`1.000000000000`** verified before submission (`compile_ionq_qasm.py`).

---

## 1. Cross-Architecture 2×2 Ablation: 10-Qubit $F_5$ (Non-$\mathcal{M}^\#$ Cubic RS Bent, Quartic Dual $\deg = 4$, Target `1010110101` = `0x2b5`)

| Platform & Topology | Circuit | Gate Budget | Job ID | Shots | Target Count | Success % | Rank | #2 Peak | #1 / #2 | SNR vs. Uniform ($2^{-10}$) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **IBM `ibm_kingston`** (Heron r2, heavy-hex) | `f5_naive_2b5.qasm` (Naive baseline) | 302 2Q-equiv (+ SWAPs) | `dca39f06hquc73a6smvg` | 4,096 | 104 | 2.54% | #1 | 35 | 2.97× | 26.0× |
| **IBM `ibm_kingston`** (Heron r2, heavy-hex) | `f5_bb_2b5.qasm` (Dickson + Margolus, same shift) | 134 2Q-equiv (+ SWAPs) | `dca3b24o36ts73d3gri0` | 4,096 | **1,098** | **26.81%** | **#1** | 56 | **19.61×** | **274.5×** |
| **IBM `ibm_kingston`** (Heron r2, heavy-hex) | `f5_bb_*.qasm` (**5-shift mean ± SD**) | 134 2Q-equiv (+ SWAPs) | 5 jobs (see IBM report) | 4,096×5 | **638.4 ± 267.8** | **15.59% ± 6.54%** | **5/5 #1** | 56–126 | **8.25×** | **159.6×** |
| **IonQ Forte Enterprise** (trapped-ion, all-to-all) | `f5_naive_2b5_ionq.qasm` (Naive, pure `{cx,h,rz,x,z}`) | 646 gates (`302 cx`, **0 SWAPs**) | `d046ccdb-1abb-4e5a-b87b-2071ba4868da` | 100 (`5` cr.) | **20** | **20.00%** | **#1** | 5 | **4.00×** | **204.8×** |
| **IonQ Forte Enterprise** (trapped-ion, all-to-all) | `f5_bb_2b5_ionq.qasm` (Dickson + Margolus `ry`) | 274 gates (`134 cx`, **0 SWAPs**) | `c6047b4b-727f-4bf6-b767-9959a04f5b1e` | 200 (`10` cr.) | **26** | **13.00%** | **#1** | 13 | **2.00×** | **133.1×** |

### Architecture-Dependent Compilation Discovery
The 2×2 ablation reveals a **genuine hardware-compilation inversion**:
- On **superconducting heavy-hex (`ibm_kingston`)**, Dickson + Margolus compilation reduces 2Q-equivalent gates by 2.25× and avoids massive SWAP routing overhead, boosting success by **10.56×** (`2.54%` → `26.81%`).
- On **trapped-ion all-to-all (`IonQ Forte Enterprise`)**, `f5_naive_2b5_ionq.qasm` (`20.0%`, `20/100`, entropy `5.38 bits`, 4× over #2) actually outperforms `f5_bb_2b5_ionq.qasm` (`13.0%`, `26/200`, entropy `6.27 bits`, 2× over #2): with 0 SWAPs and pure `{cx, h, rz, x, z}` phase-polynomial structure (`rz` is virtual/zero-error), IonQ's native `ZZ(theta)`/phase-polynomial optimizer compresses shared-pair `CCZ`/`CCX` blocks aggressively, whereas the 16 non-diagonal `ry(±pi/4)` gates in Margolus `rccx` break phase-polynomial fusion across the IonQ compiler!

---

## 2. 16-Qubit `c8` Linear-Slope Showdown Across Three QPUs (`0xb5ca = 1011010111001010`, 16 `CCZ` = `144 cx`)

| Platform & Topology | Circuit | Job ID | Shots | Status | Target `1011010111001010` | Success % | Rank | #2 Peak | SNR vs. Uniform ($2^{-16}$) |
|---|---|---|---:|---|---:|---:|---:|---:|---:|
| **IBM `ibm_kingston`** (Heron r2 #1, heavy-hex) | `rotteler_16q_c8.qasm` | `dca2tdsaia7s73eqngo0` | 4,096 | Completed | **0** *(Hamming-1 peak: 13)* | **0.00%** | unranked | 13 | 0× |
| **IBM `ibm_fez`** (Heron r2 #2, heavy-hex) | `rotteler_16q_c8.qasm` | `dcaof8caia7s73ermb00` | 4,096 | Completed | **0** *(max count 3, 3,953 unique)* | **0.00%** | unranked | 3 | 0× |
| **IonQ Forte Enterprise** (trapped-ion, all-to-all, 0 SWAPs) | `rotteler_16q_c8_ionq.qasm` (`public`) | `3dd56fb0-54f7-4a5c-8fc4-e197a922083d` | 200 (`10` cr.) | **Completed** | **45** | **22.50%** | **#1** | 8 | **14,746×** |

### 8-Qubit `c4` Multi-Shift Scaling Reference on `ibm_kingston` (4 Independent Shifts, 4,096 Shots Each)
- `0xb5` (`10110101`, `dca27gi47qes73bkdffg`): **2,112** (**51.56%**, Rank #1)
- `0x4a` (`01001010`, `dcaoiq4o36ts73d4f390`): **1,337** (**32.64%**, Rank #1)
- `0xd3` (`11010011`, `dcaokbcaia7s73ermkl0`): **1,542** (**37.65%**, Rank #1)
- `0x6e` (`01101110`, `dcaol7q47qes73ble4d0`): **1,215** (**29.66%**, Rank #1)
- **4-shift mean ± SD:** **37.88% ± 9.70%** (**4/4 Rank #1**, mean SNR **97.0×** uniform).

- **Final Budgets:** Open Quantum `25 / 25` Spark credits used (`0` remaining, 3 completed QPU jobs); IBM `open-instance` **`1.64 RUs`** remaining (14 completed QPU jobs).
