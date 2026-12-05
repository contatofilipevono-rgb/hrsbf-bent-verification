# Quantum Hardware Benchmark: Ancilla-Free Rötteler Hidden Shift for Non-$\mathcal{M}^\#$ Cubic RS Bent Functions (`ibm_kingston`, Heron r2)

- **Date:** December 5, 2026
- **Device:** `ibm_kingston` (IBM Quantum Heron r2, 156 qubits, heavy-hex topology, native 2Q gate `CZ`)
- **Instance / Region:** `open-instance` / `us-east` (IBM Quantum Composer, OpenQASM 3.0, 4,096 shots per job)
- **Verification:** Every OpenQASM 3.0 circuit in `qasm/` was verified prior to submission on an exact complex statevector simulator (`prob = 1.000000000000` on the exact target hidden shift).

---

## 1. Key Circuit-Compilation Contribution ($F_5$, $N = 10$, Outside $\mathcal{M}^\#$, Quartic Dual $\deg = 4$)

For the 10-qubit cubic rotation-symmetric bent function $F_5(a,b) = P(a)P(b) + H(a) + H(b)$ outside the completed Maiorana--McFarland class $\mathcal{M}^\#$ (whose Walsh dual $F_5^*$ has algebraic degree **4**), naive dual-ANF synthesis requires multi-controlled $C^3Z$ gates, and even a block-factored implementation without Dickson diagonalization requires **36** three-qubit gates (`302` 2Q-equivalent gates).

By combining:
1. Exact in-place parity-complement orthogonal decomposition $\mathbb{F}_2^5 = E \oplus \langle\mathbf{1}\rangle$ fused with Dickson normal-form diagonalization of $R|_E$ and $C = h_0^* + h_1^*$ (optimal **7-CNOT** linear transforms on 5 qubits), reducing the cubic forward phase to **4 `CCZ`** and the quartic dual phase to **2 quadratic terms per block + 1 central `CZ`** (**0 ancillas, 0 $C^3Z$ gates**); and
2. Exact relative-phase Margolus 3-CNOT Toffoli gates (`rccx`) for computing/uncomputing $C(u)$ and $C(v)$ across the diagonal central `CZ(4,9)` (relative phases cancel identically),

we reduce the **100% black-box** (strict `barrier q;` separating $O_{F_{5,s}}$ from $U_{F_5^*}$) circuit from **`302`** to **`134`** 2Q-equivalent gates (**2.25×** reduction), and to **`104`** 2Q-equivalent gates with global cross-Hadamard CNOT fusion.

---

## 2. Controlled Compilation Ablation on `ibm_kingston` ($N = 10$, $F_5$, Shift `0x2b5 = 1010110101`, 4,096 Shots)

| Compilation Level | File | 2Q-Equiv Gates | Oracle Boundary | Job ID | QPU Time | Target Count / 4096 | Success % | Rank | #1 / #2 | Gain vs. Naive |
|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|
| **Naive (no Dickson/Margolus)** | `f5_naive_2b5.qasm` | 302 (86 2Q + 36 3Q) | Strict `barrier q;` | `dca39f06hquc73a6smvg` | 3s | 104 | 2.54% | #1 | 2.97× | 1.00× |
| **Dickson + standard `ccx`** | `rotteler_10q_F5.qasm` | 188 (116 2Q + 12 3Q) | Unfused | `dca2s6kaia7s73eqneh0` | 3s | 464 | 11.33% | #1 | 7.14× | 4.46× |
| **Dickson + Margolus (Black-Box)** | `f5_bb_2b5.qasm` | **134** (110 2Q + 4 `CCZ`) | **Strict `barrier q;`** | `dca3b24o36ts73d3gri0` | 3s | **1,098** | **26.81%** | **#1** | **19.61×** | **10.56×** |
| **Dickson + Margolus (Global-Fused)** | `f5_fused_2b5.qasm` | 104 (80 2Q + 4 `CCZ`) | Cross-Hadamard fused | `dca3cno6hquc73a6sstg` | 3s | 554 | 13.53% | #1 | 3.48× | 5.33× |

---

## 3. Five-Shift Statistical Validation (`f5_bb_*.qasm`, 100% Black-Box Dickson + Margolus on `ibm_kingston`)

| Shift (Hex) | Target Bitstring | File | Job ID | QPU Time | RU Usage | Target Count / 4096 | Success % | Rank | #2 Peak | #1 / #2 | SNR vs. Uniform (0.098%) |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `0x2b5` | `1010110101` | `f5_bb_2b5.qasm` | `dca3b24o36ts73d3gri0` | 3s | 0.047294 | 1,098 | 26.81% | **#1** | 56 | 19.61× | 274.5× |
| `0x15a` | `0101011010` | `f5_bb_15a.qasm` | `dca3ebsaia7s73eqod70` | 3s | 0.047250 | 438 | 10.69% | **#1** | 105 | 4.17× | 109.5× |
| `0x3c9` | `1111001001` | `f5_bb_3c9.qasm` | `dca3fn4aia7s73eqoel0` | 3s | ~0.05 | 578 | 14.11% | **#1** | 88 | 6.57× | 144.5× |
| `0x0e7` | `0011100111` | `f5_bb_0e7.qasm` | `dca3gp86hquc73a6t210` | 3s | 0.047238 | 461 | 11.25% | **#1** | 126 | 3.66× | 115.2× |
| `0x21c` | `1000011100` | `f5_bb_21c.qasm` | `dca3hv4aia7s73eqoha0` | 3s | 0.047227 | 617 | 15.06% | **#1** | 85 | 7.26× | 154.2× |

- **Recovery rate:** **5 / 5 shifts recovered at Rank #1 (100%)**
- **Mean success probability:** **15.59% ± 6.54%** (`638.4 ± 267.8` counts / 4,096; median **14.11%**, range **10.69%–26.81%**)
- **Mean gain over naive baseline (2.54%):** **6.14×** (same-shift `0x2b5`: **10.56×**)
- **Mean Rank #1 / Rank #2 margin:** **8.25×** (min 3.66×, max 19.61×)
- **Mean SNR over uniform noise ($2^{-10}$):** **159.6×** (min 109.5×, max 274.5×)

---

## 4. Linear-Slope Reference Benchmarks on `ibm_kingston` (`c4` 8-qubit & `c8` 16-qubit)

| Instance | Qubits | 3Q Gates | Target Shift | Job ID | Target Count / 4096 | Success % | Notes |
|---|---:|---:|---|---|---:|---:|---|
| Linear `c4` ($\deg \tilde{f} = 3$) | 8 | 8 `CCZ` | `10110101` (`0xb5`) | `dca27gi47qes73bkdffg` | **2,112** | **51.56%** | Rank #1 (**20.1×** over #2 = 105; **132×** over uniform 0.39%) |
| Linear `c8` ($\deg \tilde{f} = 3$) | 16 | 16 `CCZ` | `1011010111001010` (`0xb5ca`) | `dca2tdsaia7s73eqngo0` | 0 | 0.00% | Rank #1 was Hamming-1 neighbor `1011010111001110` (13 counts); heavy-hex SWAP overhead on 8 antipodal pairs + 8-ring exceeded coherence without custom layout — prime target for all-to-all trapped-ion (IonQ) comparison |
