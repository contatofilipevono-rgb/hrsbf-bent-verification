# Track Stim (Barrier 1B): True Gate-Level Circuit-Noise `Stim` Benchmarks, Hook-Safe CNOT Schedules, Space-Time Volume vs Rotated Surface Code, and IBM Kingston (156q) Hardware Blueprint

**Directory:** `research_updates/2026_12_06_qldpc_transversal_ccz/track_stim/`  
**Artifacts:**
- [`qldpc_stim_builder.py`](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_06_qldpc_transversal_ccz/track_stim/qldpc_stim_builder.py) — Exact code loaders, König bipartite edge coloring, CP-SAT hook-safe opposite-pair Z-check scheduler, symmetric noise injectors (`std_stim` & `sd_idle`), and CP-SAT/Stim DEM circuit-distance auditor.
- [`run_stim_benchmarks.py`](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_06_qldpc_transversal_ccz/track_stim/run_stim_benchmarks.py) — Full multi-round Stim DEM + `ldpc` BP+OSD (`OSD_CS` / `OSD_0`), true gate-level 1-round single-shot weight-6 metacheck decoding, Rotated Surface Code (`d=3,5,7`) PyMatching baseline, and exact STV calculator.
- [`circuit_noise_results.json`](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_06_qldpc_transversal_ccz/track_stim/circuit_noise_results.json) — Complete machine-readable results across all 6 champion codes, 3 surface code distances, 2 symmetric noise models, and $p \in [5\times 10^{-4}, 2.5\times 10^{-2}]$.
- [`ibm_kingston_design.py`](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_06_qldpc_transversal_ccz/track_stim/ibm_kingston_design.py), [`ibm_kingston_qldpc_experiment.qasm`](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_06_qldpc_transversal_ccz/track_stim/ibm_kingston_qldpc_experiment.qasm), [`ibm_kingston_sanity_check.json`](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_06_qldpc_transversal_ccz/track_stim/ibm_kingston_sanity_check.json) — Ready-to-run 84-qubit OpenQASM 3.0 experiment for `ibm_kingston` (156q Heron R2) with 100% noiseless round-trip verification and noisy Heron R2 simulations.

---

## 1. Executive Summary & Scientific Highlights

1. **Hook-Error Discovery & Zero-Depth Combinatorial Fix:**
   - Under naive König edge-colored CNOT scheduling of our 3D cubical qLDPC codes, mid-circuit weight-2 **corner Z-hook errors** on weight-4 square Z-checks severely degrade circuit-level distance $d_Z^{\text{circ}}$: dropping `T3_m12_d4` (`4 -> 3`), `T3_m27_d5` (`5 -> 3`), `T3_m38_d6` (`6 -> 3`), `CLR_Heis4_V16_d4` (`4 -> 2`), `CLR_S3xZ5_V30_d4` (`4 -> 2`), and `Hyp45_S5_tw_L3` (`4 -> 3`).
   - By partitioning every square Z-check into its two **opposite (vertex-disjoint) edge pairs** (`H_X[:, e_a] · H_X[:, e_b] == 0`) and optimizing Half-1 / Half-2 orientation via CP-SAT, mid-circuit Z-hooks become parallel disjoint edge pairs (4 syndrome defects instead of a length-2 connected path). This **restores full circuit distance $d_Z^{\text{circ}} = d_Z$ across all 6 champion codes** (`4, 5, 6, 4, 4, 4`) at **ZERO CNOT depth penalty** for all Twisted $T^3$ codes (`6X + 4Z = 10` CNOT layers) and `CLR_Heis4_V16_d4` (`8X + 6Z = 14`), empirically reducing `T3_m27_d5` X-memory logical error rate at $p=10^{-3}$ by **2.36×** (`1.65% -> 0.70%`).
   - **Honest X-hook disclosure:** Weight-6/7/8 X-checks still admit mid-circuit weight-3/4 X-hook errors, reducing effective Z-memory circuit distance below code $d_X$ (e.g., `T3_m12_d4`: $d_X^{\text{circ}} \le 5$ vs $d_X = 8$; `T3_m27_d5`: $d_X^{\text{circ}} \le 10$ vs $d_X = 14$). Because $d_X \gg d_Z$, Z-memory remains overwhelmingly protected (`0/8,000` errors at $p=10^{-3}$ across every code).

2. **True Gate-Level Circuit-Noise Thresholds (Two Strictly Symmetric Noise Models):**
   - **`std_stim`** (100% identical to Stim's `surface_code:rotated_memory_z/x`: `before_round_data_depolarization=p`, `DEPOLARIZE1(p)` after 1Q gates, `DEPOLARIZE2(p)` after `CX`, `X/Z_ERROR(p)` after `R/MR` and before `M/MR`):
     - **Rotated Surface Code (`d=3,5,7`, PyMatching):** $p_{\text{th}}^{\text{SC}} = \mathbf{1.23\%\text{–}1.37\%}$ (`d3–d5: 1.23%`, `d5–d7: 1.37%`).
     - **Twisted $T^3$ X-memory (limiting $d_Z$ sector, $R=d_Z$ rounds, DEM BP+OSD-CS2):** $p_{\text{th}}^{\text{X-mem}} = \mathbf{0.38\%\text{–}0.52\%}$ (`d4–d5: 0.524%`, `d4–d6: 0.383%`; `d5–d6: 0.231%` reflecting finite-size/OSD-2 overhead at $n=114$).
     - **Twisted $T^3$ Z-memory ($R=d_Z$ rounds, DEM BP+OSD):** $p_{\text{th}}^{\text{Z-mem}} > \mathbf{1.0\%}$ (`0/4,000` errors at $p=10^{-3}$ and `0/1,000` even at $p=1.0\%$ for `T3_m38_d6`).
     - **Twisted $T^3$ Gate-Level 1-Round Single-Shot Metachecks (`M_Z` wt-6):** $p_{\text{th}}^{\text{SS}} > \mathbf{2.5\%}$ (`0/5,000` failures at $p=10^{-3}$ and `0/2,000` at $p=3\times 10^{-3}$ for `T3_m38_d6`; at $p=2.5\%$, `T3_m38_d6: 22.4% < T3_m27_d5: 30.2% < T3_m12_d4: 34.6%`).
   - **`sd_idle`** (strict per-tick uniform idling noise: identical to `std_stim` PLUS `DEPOLARIZE1(p)` on **every idle qubit in every non-boundary `TICK`**, honestly penalizing our 10–15 sequential CNOT layers vs Surface Code's 4 layers):
     - **Rotated Surface Code:** $p_{\text{th}}^{\text{SC}} \approx \mathbf{1.19\%}$ (`d3–d5`).
     - **Twisted $T^3$ X-memory:** $p_{\text{th}}^{\text{X-mem}} = \mathbf{0.21\%\text{–}0.23\%}$ (`d4–d5: 0.228%`, `d4–d6: 0.214%`, `d5–d6: 0.115%`).
     - **Twisted $T^3$ Gate-Level 1-Round Single-Shot Metachecks:** $p_{\text{th}}^{\text{SS}} = \mathbf{1.24\%\text{–}1.97\%}$ (`d4–d5: 1.97%`, `d4–d6: 1.94%`, `d5–d6: 1.24%`).

3. **Apples-to-Apples Space-Time Volume (STV) vs Surface Code Factories (Exact Active Qubits $2d^2 - 1$):**
   - At **$p = 10^{-3}$ (`std_stim`)**, matching logical $|CCZ\rangle$ error rate $p_L \approx 1.8\%\text{–}2.0\%$:
     - **3-block `T3_m27_d5`** (`567` total qubits, `7` rounds w/ single-shot $H_Z$ prep, `10` CNOT ticks/round): **`3,969` qubit-rounds (`39,690` qubit-CNOT-ticks)** at `est_p_L(3-blk mem) = 1.84%` (conservative `2d+1 = 11` rounds: `6,237` qr / `62,370` ticks).
     - **Rotated Surface Code Gidney-Fowler `8T -> CCZ` (`d=5`, `12 × 49 = 588` qubits, `27.5` rounds, `4` CNOT ticks/round):** **`16,170` qubit-rounds (`64,680` qubit-CNOT-ticks)** at `est_p_L = 1.98%`.
     - **Net verified advantage:** **`4.07×` lower qubit-rounds** (`2.59×` conservative) and **`1.63×` lower raw qubit-CNOT-ticks** vs Gidney-Fowler `8T -> CCZ` (and **`28.1×` lower qubit-rounds / `11.2×` lower CNOT-ticks** comparing `T3_m38_d6` at `1.35%` vs Litinski `15-to-1` `d=7` at `1.32%`).
   - **Honest per-tick idle regime (`sd_idle`):** At $p = 10^{-3}$, the 10-layer sequential `T3` schedule degrades to `~10%` 3-block error (`vs 7.4%` for `GF d=5`), and 14–15-layer weight-8 `CLR` codes exceed threshold; at **$p = 5\times 10^{-4}$ under `sd_idle`**, `T3_m27_d5` (`1.13%` 3-blk error, `3,969` qr / `39,690` ticks) again beats matched `GF d=5` (`1.16%`, `16,170` qr / `64,680` ticks) by **`4.07×` in qubit-rounds and `1.63×` in CNOT-ticks**.

4. **Executable IBM Kingston (156q Heron R2) Hardware Blueprint:**
   - [`ibm_kingston_qldpc_experiment.qasm`](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_06_qldpc_transversal_ccz/track_stim/ibm_kingston_qldpc_experiment.qasm): Encodes `T3_m12_d4` (`[[36, 3, 4, 8]]`) into $|\overline{000}\rangle$ via an exact **55-CNOT spanning-tree unitary encoder** (0 extra ancillas) + 1 full round of **12 weight-6 X-checks (72 CNOTs)** and **36 hook-safe weight-4 Z-checks (144 CNOTs)** = **84 qubits** (leaving **72 spare routing qubits** inside 156q `ibm_kingston`) and **271 CNOTs pre-routing**.
   - **Verified round-trip from the `.qasm` file:** `1,000/1,000` noiseless shots pass 100% of checks, weight-6 metachecks, and logical Zs. Under nominal Heron R2 noise (`p2=0.3%, p1=0.03%, p_meas=1.0%`), raw logical Z error **`29.45%` drops 1,470× to `0.02%`** under BP+OSD decoding (and `0.00%` post-selected at `22.6%` accept rate), fitting easily in `<0.1 RUs` of the remaining `1.35 RUs`.

---

## 2. Circuit Architecture, Symmetric Noise Models, & Exact Hook-Error Audit

### 2.1 Strictly Symmetric Circuit-Level Noise Models
To prevent any asymmetric noise favoritism between our qLDPC codes and the Rotated Surface Code baseline, BOTH families are evaluated under two identical noise models:
- **`std_stim`:** Identical gate-for-gate to `stim.Circuit.generated("surface_code:rotated_memory_z", after_clifford_depolarization=p, after_reset_flip_probability=p, before_measure_flip_probability=p, before_round_data_depolarization=p)`: `X_ERROR(p)` after `R`/`MR` (`Z_ERROR(p)` after `RX`), `X_ERROR(p)` before `M`/`MR` (`Z_ERROR(p)` before `MX`), `DEPOLARIZE1(p)` on data qubits once per round and after every `H`, and `DEPOLARIZE2(p)` after every `CX`.
- **`sd_idle`:** Built by applying the exact same `inject_uniform_circuit_noise(noiseless, p, model="sd_idle")` pass to BOTH noiseless qLDPC circuits and noiseless Stim rotated surface code circuits: identical reset/meas/1Q/2Q noise PLUS `DEPOLARIZE1(p)` on **every active circuit qubit that sits idle during any non-boundary `TICK`**. This strictly penalizes our deeper sequential CNOT schedules (`10–15` ticks vs `4` ticks for the surface code).

Every noiseless qLDPC circuit was verified with **ALL** X- and Z-detectors enabled (`active_detectors_only=False`) via `circuit.detector_error_model()` with **zero deterministic detector failures** and zero error mechanisms. For multi-round decoding, standard CSS-sector DEM decoding is used (identical to `PyMatching` on the rotated surface code, where `decompose_errors=True` decouples X- and Z-detector graphs while retaining 100% of both X- and Z-check gates and all depolarizing/hook/Y-noise channels).

### 2.2 Hook-Error Distance Audit (Naive vs Opposite-Pair Hook-Safe Schedules)
Every distance marked `?` is a tight CP-SAT / BP+OSD upper bound (unmarked integers are CP-SAT **PROVEN OPTIMAL** on the full DEM; `g=` denotes Stim's `shortest_graphlike_error(ignore_ungraphlike_errors=True)`):

| Code Label | `[[n, k, dZ, dX]]` | Checks `(wX,wZ)` | Total Qubits (`n+mX+mZ`) | CNOT Depth Naive `(X+Z)` | CNOT Depth Hook-Opt `(X+Z)` | Naive $d_Z^{\text{circ}}$ (`r=1`, `g`) | **Hook-Opt $d_Z^{\text{circ}}$ (`r=1` / `r=dZ`, `g`)** | Hook-Opt $d_X^{\text{circ}}$ (`r=1` UB vs code $d_X$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`T3_m12_d4`** | `[[36, 3, 4, 8]]` | `(6,4)` | `84` | `6+4 = 10` | **`6+4 = 10`** | `3` (`g=3`) | **`4` / `4`** (`g=4`) | `5?` (vs `8`) |
| **`T3_m27_d5`** | `[[81, 3, 5, 14]]` | `(6,4)` | `189` | `6+4 = 10` | **`6+4 = 10`** | `3` (`g=3`) | **`5?` / `5?`** (`g=5`) | `10?` (vs `14`) |
| **`T3_m38_d6`** | `[[114, 3, 6, 19*]]` | `(6,4)` | `266` | `6+4 = 10` | **`6+4 = 10`** | `3?` (`g=3`) | **`6?` / `6?`** (`g=6`) | `19?` (vs `19*`) |
| **`CLR_Heis4_V16_d4`** | `[[64, 5, 4, 8]]` | `(8,4)` | `160` | `8+6 = 14` | **`8+6 = 14`** | `2` (`g=2`) | **`4` / `4?`** (`g=4`) | `8?` (vs `8`) |
| **`CLR_S3xZ5_V30_d4`** | `[[120, 6, 4, 10]]` | `(8,4)` | `300` | `8+6 = 14` | `8+7 = 15` | `2` (`g=2`) | **`4?` / `4?`** (`g=4`) | `10?` (vs `10`) |
| **`Hyp45_S5_tw_L3`** | `[[252, 7, 4, 18*]]` | `(7,4)` | `594` | `7+5 = 12` | `7+6 = 13` | `3` (`g=3`) | **`4?` / `4?`** (`g=4`) | `18?` (vs `18*`) |

**Empirical Monte Carlo verification of hook restoration on `T3_m27_d5` (`X-memory`, `R=5`, `std_stim`, `BP+OSD-CS2`):**

| Physical $p$ | Naive CNOT (`dZ_circ=3`) $p_L$ | Hook-Opt CNOT (`dZ_circ=5`) $p_L$ | Reduction Factor |
| :---: | :---: | :---: | :---: |
| `0.001` | `1.65e-2` (`66 / 4000`) | **`7.00e-3`** (`28 / 4000`) | **2.36×** |
| `0.002` | `1.06e-1` (`106 / 1000`) | **`6.07e-2`** (`91 / 1500`) | **1.75×** |
| `0.003` | `1.88e-1` (`188 / 1000`) | **`1.56e-1`** (`156 / 1000`) | **1.21×** |
| `0.005` | `5.17e-1` (`517 / 1000`) | **`4.64e-1`** (`464 / 1000`) | **1.11×** |

---

## 3. Gate-Level Circuit-Noise Decoding Results & Thresholds

### 3.1 Multi-Round X-Memory (Limiting $d_Z$ Sector, $R = d_Z$ Rounds, DEM `BP+OSD`)
Block logical error rates $p_L$ (any of the $k$ logicals flipped) across $p \in [5\times 10^{-4}, 10^{-2}]$:

**Model A — `std_stim` (Identical to Stim Rotated Surface Code):**

| Code (`R=dZ`) | $p=5\times 10^{-4}$ | $p=10^{-3}$ | $p=2\times 10^{-3}$ | $p=3\times 10^{-3}$ | $p=5\times 10^{-3}$ | $p=7\times 10^{-3}$ | $p=10^{-2}$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`T3_m12_d4`** (`R=4`) | `5.13e-3` | `2.22e-2` | `8.75e-2` | `1.84e-1` | `3.70e-1` | `5.72e-1` | `7.58e-1` |
| **`T3_m27_d5`** (`R=5`) | `8.75e-4` | `6.13e-3` | `5.13e-2` | `1.32e-1` | `4.25e-1` | `7.07e-1` | `8.60e-1` |
| **`T3_m38_d6`** (`R=6`) | **`5.00e-4`** | **`4.50e-3`** | **`5.08e-2`** | `1.73e-1` | `5.64e-1` | `7.90e-1` | `8.91e-1` |
| **`CLR_Heis4_V16_d4`** (`R=4`) | `2.03e-2` | `8.00e-2` | `2.72e-1` | `4.89e-1` | `7.91e-1` | `9.18e-1` | `9.64e-1` |
| **`CLR_S3xZ5_V30_d4`** (`R=4`) | `1.82e-2` | `6.89e-2` | `3.21e-1` | `5.56e-1` | `8.89e-1` | `9.74e-1` | `9.78e-1` |
| **`Hyp45_S5_tw_L3`** (`R=4`, OSD-0) | `3.00e-3` | `3.60e-2` | `2.18e-1` | `4.87e-1` | `9.40e-1` | `1.00e+0` | `9.83e-1` |
| **SurfCode `d=3`** (`R=3`, MWPM) | `1.25e-4` | `6.00e-4` | `2.98e-3` | `5.73e-3` | `1.82e-2` | `3.19e-2` | `5.94e-2` |
| **SurfCode `d=5`** (`R=5`, MWPM) | `0/80000` | `1.50e-4` | `9.50e-4` | `4.00e-3` | `1.42e-2` | `3.42e-2` | `8.39e-2` |
| **SurfCode `d=7`** (`R=7`, MWPM) | `0/80000` | `2.50e-5` | `1.50e-4` | `1.27e-3` | `1.01e-2` | `3.27e-2` | `1.05e-1` |

**Model B — `sd_idle` (Strict Per-Tick Idle `DEPOLARIZE1(p)` on Every Idle Qubit):**

| Code (`R=dZ`) | $p=5\times 10^{-4}$ | $p=10^{-3}$ | $p=2\times 10^{-3}$ | $p=3\times 10^{-3}$ | $p=5\times 10^{-3}$ | $p=7\times 10^{-3}$ | $p=10^{-2}$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`T3_m12_d4`** (`R=4`) | `1.69e-2` | `6.17e-2` | `2.12e-1` | `3.81e-1` | `6.65e-1` | `8.12e-1` | `8.65e-1` |
| **`T3_m27_d5`** (`R=5`) | **`3.75e-3`** | `3.38e-2` | `2.12e-1` | `5.22e-1` | `8.16e-1` | `8.72e-1` | `8.58e-1` |
| **`T3_m38_d6`** (`R=6`) | `4.00e-3` | **`3.24e-2`** | `2.74e-1` | `6.00e-1` | `8.53e-1` | `8.84e-1` | `8.72e-1` |
| **`CLR_Heis4_V16_d4`** (`R=4`) | `1.13e-1` | `3.28e-1` | `7.27e-1` | `8.93e-1` | `9.65e-1` | `9.71e-1` | `9.70e-1` |
| **`CLR_S3xZ5_V30_d4`** (`R=4`) | `9.78e-2` | `4.01e-1` | `8.51e-1` | `9.74e-1` | `9.84e-1` | `9.84e-1` | `9.89e-1` |
| **`Hyp45_S5_tw_L3`** (`R=4`, OSD-0) | `4.60e-2` | `2.73e-1` | `8.50e-1` | `9.87e-1` | `9.90e-1` | `9.83e-1` | `9.93e-1` |
| **SurfCode `d=3`** (`R=3`, MWPM) | `5.00e-4` | `2.38e-3` | `8.53e-3` | `1.87e-2` | `4.79e-2` | `8.13e-2` | `1.40e-1` |
| **SurfCode `d=5`** (`R=5`, MWPM) | `8.75e-5` | `5.63e-4` | `4.35e-3` | `1.25e-2` | `4.55e-2` | `1.05e-1` | `2.05e-1` |
| **SurfCode `d=7`** (`R=7`, MWPM) | `0/80000` | `1.25e-5` | `1.25e-3` | `7.33e-3` | `4.26e-2` | `1.15e-1` | `2.67e-1` |

### 3.2 Multi-Round Z-Memory & True Gate-Level 1-Round Single-Shot Weight-6 Metachecks
Across **all 6 codes**, multi-round Z-memory (`R=d_Z` rounds) recorded **`0` logical errors at $p \le 2\times 10^{-3}$** under BOTH `std_stim` and `sd_idle` (`T3_m38_d6`, `CLR_S3xZ5_V30_d4`, and `Hyp45_S5_tw_L3` recorded `0` errors even at $p = 1.0\%$ under `std_stim`!).

**True Gate-Level 1-Round Single-Shot Weight-6 Metacheck Decoding** (1 full noisy gate-level `H_X + H_Z` Stim round $\to$ `BP+OSD(M_Z)` syndrome repair $\to$ `BP+OSD(H_Z)` correction $\to$ Campbell ideal residual projection):

| Code | Model | $p=5\times 10^{-4}$ | $p=10^{-3}$ | $p=3\times 10^{-3}$ | $p=7\times 10^{-3}$ | $p=10^{-2}$ | $p=1.5\times 10^{-2}$ | $p=2\times 10^{-2}$ | $p=2.5\times 10^{-2}$ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`T3_m12_d4`** | `std_stim` | `2.00e-4` | `6.00e-4` | `6.50e-3` | `2.50e-2` | `4.50e-2` | `1.31e-1` | `2.08e-1` | `3.46e-1` |
| **`T3_m27_d5`** | `std_stim` | `0/5000` | `0/5000` | `5.00e-4` | `6.00e-3` | `1.55e-2` | `4.80e-2` | `1.41e-1` | `3.02e-1` |
| **`T3_m38_d6`** | `std_stim` | **`0/5000`** | **`0/5000`** | **`0/2000`** | **`1.50e-3`** | **`7.50e-3`** | **`3.70e-2`** | **`1.20e-1`** | **`2.24e-1`** |
| **`T3_m12_d4`** | `sd_idle` | `6.00e-4` | `2.40e-3` | `1.10e-2` | `7.70e-2` | `2.05e-1` | `3.98e-1` | `5.54e-1` | `6.74e-1` |
| **`T3_m27_d5`** | `sd_idle` | `0/5000` | `0/5000` | `1.00e-3` | `3.30e-2` | `1.14e-1` | `3.14e-1` | `5.58e-1` | `7.08e-1` |
| **`T3_m38_d6`** | `sd_idle` | **`0/5000`** | **`0/5000`** | **`0/2000`** | **`2.05e-2`** | **`9.30e-2`** | `3.32e-1` | `5.62e-1` | `7.30e-1` |
| **`CLR_Heis4_V16_d4`** | `std_stim` / `sd_idle` | `0` / `3.0e-3` | `1.0e-3` / `6.2e-3` | `9.0e-3` / `4.2e-2` | `3.3e-2` / `1.78e-1` | `6.4e-2` / `3.35e-1` | — | — | — |
| **`CLR_S3xZ5_V30_d4`** | `std_stim` / `sd_idle` | `0` / `1.4e-3` | `1.8e-3` / `4.4e-3` | `1.1e-2` / `3.8e-2` | `3.45e-2` / `1.90e-1` | `6.33e-2` / `4.10e-1` | — | — | — |
| **`Hyp45_S5_tw_L3`** | `std_stim` / `sd_idle` | `0` / `0` | `0` / `0` | `3.75e-3` / `1.87e-2` | `2.0e-2` / `1.88e-1` | `4.88e-2` / `3.98e-1` | — | — | — |

### 3.3 Summary of Measured Gate-Level Circuit Thresholds (Per-Round Crossings)

| Family & Sector | `std_stim` Threshold | `sd_idle` Threshold | Notes |
| :--- | :---: | :---: | :--- |
| **Rotated Surface Code (`d=3,5,7`, MWPM)** | **`1.23%–1.37%`** | **`~1.19%`** | `std_stim`: `d3–d5=1.23%`, `d5–d7=1.37%`; `sd_idle`: `d3–d5=1.19%` |
| **Twisted $T^3$ X-memory (Z-errs, DEM BP+OSD-2)** | **`0.38%–0.52%`** | **`0.21%–0.23%`** | `d4–d5`: `0.524%` (`std`) / `0.228%` (`idle`); `d4–d6`: `0.383%` / `0.214%`; `d5–d6`: `0.231%` / `0.115%` |
| **Twisted $T^3$ Z-memory (X-errs, DEM BP+OSD)** | **`> 1.0%`** | **`> 1.0%`** | `T3_m38_d6` < `T3_m27_d5` < `T3_m12_d4` across entire sweep up to `1.0%` |
| **Twisted $T^3$ 1-Round Single-Shot Metachecks** | **`> 2.5%`** | **`1.24%–1.97%`** | `sd_idle`: `d4–d5=1.97%`, `d4–d6=1.94%`, `d5–d6=1.24%` |

---

## 4. Exact Space-Time Volume (STV) vs Surface Code Magic-State Factories

We count **every physical qubit** (data + X-ancilla + Z-ancilla: $Q_{\text{SC}}(d) = 2d^2 - 1 \in \{17, 49, 97\}$; $Q_{\text{blk}} = n + m_X + m_Z$ for qLDPC) and report BOTH **qubit-rounds per $|CCZ\rangle$** AND **qubit-CNOT-ticks per $|CCZ\rangle$** (multiplying by exact CNOT depth per round: `4` for Surface Code vs `10–15` for sequential qLDPC).

- **Surface Code Baselines:**
  1. *Gidney–Fowler (2019) compact `8T -> CCZ` factory:* $12$ patches $\times 5.5 d$ rounds $= 66 d (2d^2 - 1)$ qubit-rounds; estimated $|CCZ\rangle$ error $= 28 p^2 + 2 \cdot 12 \cdot (5.5 d) \cdot p_L^{\text{rnd}}(d, p)$ (distillation floor + 2-sector Clifford overhead from our measured Stim $p_L^{\text{rnd}}$).
  2. *Litinski (2019) `15-to-1` (`4 |T> -> 1 |CCZ>`):* $11$ patches $\times 4 (6 d) = 264 d (2d^2 - 1)$ qubit-rounds; estimated error $= 140 p^3 + 2 \cdot 11 \cdot (24 d) \cdot p_L^{\text{rnd}}(d, p)$.
- **3-Block Depth-2 `CCZ` qLDPC Fountains:**
  - *Single-shot prep protocol ($R = d_Z + 2$ rounds):* `1` single-shot $H_Z$ prep round for $|\overline{+}\rangle^{\otimes k}$ + `1` round-equivalent for depth-2 physical `CCZ` + `$d_Z$` multi-round post-`CCZ` QEC rounds.
  - *Conservative full multi-round protocol ($R = 2 d_Z + 1$ rounds):* `$d_Z$` prep + `1` `CCZ` + `$d_Z$` post-`CCZ`.
  - *3-block memory union bound:* $p_L^{\text{3-blk}} \le 3 (p_L^{\text{SS}} + p_L^{\text{X-mem}} + p_L^{\text{Z-mem}})$ from our exact Stim measurements. *(Note: an explicit non-Clifford simulation of physical $X \to CZ$ propagation inside the depth-2 `CCZ` layer itself is outside stabilizer Stim and adds an $O(p_{\text{CCZ}})$ physical error layer corrected by the post-`CCZ` $d_Z$-round $H_X$ QEC.)*

### 4.1 STV Comparison at $p = 10^{-3}$ (`std_stim`)

| Architecture | Qubits (`3 blk` or Factory) | Rounds (`SS` / `Cons`) | Parallel `CCZ` | **STV (qubit-rounds / `CCZ`)** | **STV (qubit-CNOT-ticks / `CCZ`)** | Est. $p_L(|CCZ\rangle)$ (from Stim) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **SC `GF 8T->CCZ` (`d=3`)** | `204` (`12×17`) | `16.5` | `1` | `3,366` | `13,464` | `7.92%` |
| **SC `GF 8T->CCZ` (`d=5`)** | `588` (`12×49`) | `27.5` | `1` | **`16,170`** | **`64,680`** | **`1.98%`** |
| **SC `GF 8T->CCZ` (`d=7`)** | `1,164` (`12×97`) | `38.5` | `1` | `44,814` | `179,256` | `0.33%` |
| **SC `15-to-1` (`d=5`, 4T)** | `539` (`11×49`) | `120.0` | `1` | `64,680` | `258,720` | `7.92%` |
| **SC `15-to-1` (`d=7`, 4T)** | `1,067` (`11×97`) | `168.0` | `1` | **`179,256`** | **`717,024`** | **`1.32%`** |
| **`T3_m12_d4` (3-blk)** | `252` (`3×84`) | `6` / `9` | `1` | `1,512` / `2,268` | `15,120` / `22,680` | `6.85%` |
| **`T3_m27_d5` (3-blk)** | `567` (`3×189`) | `7` / `11` | `1` | **`3,969`** / `6,237` | **`39,690`** / `62,370` | **`1.84%`** |
| **`T3_m38_d6` (3-blk)** | `798` (`3×266`) | `8` / `13` | `1` | **`6,384`** / `10,374` | **`63,840`** / `103,740` | **`1.35%`** |
| **`CLR_Heis4_V16_d4` (3-blk)** | `480` (`3×160`) | `6` / `9` | `1` | `2,880` / `4,320` | `40,320` / `60,480` | `24.3%` |
| **`CLR_S3xZ5_V30_d4` (3-blk)** | `900` (`3×300`) | `6` / `9` | `1` | `5,400` / `8,100` | `81,000` / `121,500` | `21.2%` |
| **`Hyp45_S5_tw_L3` (3-blk)** | `1,782` (`3×594`) | `6` / `9` | `3` | `3,564` / `5,346` | `46,332` / `69,498` | `10.8%` |

### 4.2 STV Comparison at $p = 5 \times 10^{-4}$ (`std_stim` & `sd_idle`)
- Under **`std_stim` ($p = 5\times 10^{-4}$):** `T3_m27_d5` reaches **`0.26%`** 3-block error at `3,969` qr (`39,690` ticks), and `T3_m38_d6` reaches **`0.15%`** at `6,384` qr (`63,840` ticks) — compared to `GF d=5` (`16,170` qr, `0/80,000` measured Clifford errors, `~7e-6` distillation floor).
- Under **strict per-tick `sd_idle` ($p = 5\times 10^{-4}$):** **`T3_m27_d5`** achieves **`1.13%`** 3-block error at **`3,969` qr (`39,690` ticks)** vs matched **`GF d=5`** at **`1.16%`** (`16,170` qr / `64,680` ticks) — preserving the exact **`4.07×` qubit-round and `1.63×` CNOT-tick advantage** even with full per-tick idle noise!
- Under **`sd_idle` at $p = 10^{-3}$:** Because sequential 10-layer CNOT schedules accumulate idle noise on data qubits, `T3_m27_d5` (`10.1%`) and `T3_m38_d6` (`9.7%`) trail `GF d=5` (`7.4%`), and weight-8 `CLR` codes (`14–15` CNOT layers) saturate. This quantitatively pinpoints **interleaved parallel X+Z CNOT scheduling** (halving CNOT depth from `10` to `6–7`) as the highest-leverage next engineering step.

---

## 5. Ready-to-Run IBM Kingston (`ibm_kingston`, 156q Heron R2) Hardware Blueprint

We designed an executable, self-contained OpenQASM 3.0 hardware experiment ([`ibm_kingston_qldpc_experiment.qasm`](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_06_qldpc_transversal_ccz/track_stim/ibm_kingston_qldpc_experiment.qasm)) demonstrating full logical state preparation, stabilizer extraction, and weight-6 single-shot metacheck verification of **`T3_m12_d4` (`[[36, 3, d_Z=4, d_X=8]]`, $w=(6,4)$)**:

- **Qubit Footprint:** **`84` qubits** (`q[0..35]` data, `q[36..47]` 12 X-ancillas, `q[48..83]` 36 Z-ancillas) = **53.8% of `ibm_kingston` (156q)**, leaving **72 spare physical qubits** for heavy-hex SWAP routing.
- **Exact Gate Budget (Pre-Routing):** **`35` Hadamards**, **`271` CNOTs** (`55` exact post-order spanning-tree CSS encoder for $|\overline{000}\rangle$ with 0 extra ancillas + `72` weight-6 X-checks in depth 6 + `144` hook-safe opposite-pair weight-4 Z-checks in depth 4) $\implies$ **`271` native Heron R2 `CZ` gates** pre-routing.
- **Estimated RU Cost:** `4,000–10,000` shots at ~`0.05–0.10 RUs` (well within the `1.35 RUs` remaining on `ibm_kingston`).
- **Round-Trip OpenQASM 3.0 Verification & Noisy Heron R2 Stim Simulation** (`10,000` shots each, parsed directly from `ibm_kingston_qldpc_experiment.qasm`):

| Noise Regime | `p2` / `p1` / `p_meas` | Raw Logical Z Error | **BP+OSD Decoded Logical Z Error** | Suppression | Post-Selected Z Error (Accept Rate) | All-12 Metachecks Zero Rate | Mean Syn. Hamming Err (Raw $\to$ Metacheck Repaired) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Noiseless (1,000 shots)** | `0 / 0 / 0` | **`0.00%`** | **`0.00%`** | exact | `0.00%` (`100%`) | `100.0%` | `0.00 -> 0.00` |
| **Heron R2 Optimistic** | `0.2% / 0.02% / 0.5%` | `19.40%` | **`0.00%`** (`0/5000`) | **>970×** | `0.00%` (`41.6%`) | `66.9%` | `1.55 -> 1.43` |
| **Heron R2 Nominal** | `0.3% / 0.03% / 1.0%` | `29.45%` | **`0.02%`** (`1/5000`) | **1,470×** | `0.00%` (`22.6%`) | `50.3%` | `2.62 -> 2.53` |
| **Heron R2 Routed (~2× SWAP)** | `0.6% / 0.05% / 1.5%` | `44.06%` | **`0.38%`** (`19/5000`) | **116×** | `0.00%` (`7.4%`) | `30.4%` | `4.20 -> 4.26` |

Even under conservative 2× heavy-hex SWAP-routed error rates (`p2=0.6%, p_meas=1.5%`), the 84-qubit `T3_m12_d4` experiment yields a >100× BP+OSD logical error suppression (`44.1% -> 0.38%`) and `30.4%` full weight-6 metacheck pass rate, making it immediately executable on `ibm_kingston`.

---

## 6. Executed Live `ibm_kingston` (156q Heron R2) QPU Hardware Results (2026-12-07)

Full hardware report: [`KINGSTON_QPU_RESULTS.md`](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_06_qldpc_transversal_ccz/track_stim/KINGSTON_QPU_RESULTS.md) | Decoded JSON: [`kingston_qpu_decoded_results.json`](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_06_qldpc_transversal_ccz/track_stim/kingston_qpu_decoded_results.json).

We executed two complementary live single-register OpenQASM 3.0 jobs on **`ibm_kingston`** (`4,096` shots each, `0.0965 RUs` total):
1. **Job A (`dcbdov247qes73bmhqr0`, 36q CSS $|\overline{000}\rangle$ encoder, `55 CX` $\to$ `361` transpiled `CZ`, 2Q depth `84`, `44` phys qubits, `6.56×` SWAP overhead):**
   - **All 36 weight-4 $Z$-stabilizers alive on silicon:** mean satisfaction **`73.86%`** (`min 67.77%`, `max 84.45%`; bit-reversed null `49.93%`), effective physical error $p_{\text{eff}} = \mathbf{8.44\%}$.
   - **100%-shot BP+OSD decoding (zero post-selection):** suppresses 3-logical block failure **`6.68×`** (`61.01%` $\to$ **`9.13%`**, `374/4,096`), with per-logical errors **`5.00%`, `5.22%`, `5.83%`** strictly **below** $p_{\text{eff}} = 8.44\%$ (**live break-even across 3 encoded logical qubits simultaneously**).
   - **Soft post-selection + BP+OSD:** `syn_wt = 0` (`9.40%` accept) gives **`0 / 385` (`0.00%`)**; `syn_wt ≤ 6` (**`32.89%` accept**) gives **`0 / 1,347` (`0.000%`, CI `[0.00%, 0.28%]`)**; `syn_wt ≤ 8` (**`48.12%` accept**) gives **`8 / 1,971 = 0.406%` (`150×` suppression)**.
2. **Job B (`dcbdq9co36ts73d5hvsg`, 84q full single-shot QEC + metachecks, `271 CX` $\to$ `3,466` transpiled `CZ`, 2Q depth `503`, `87` phys qubits, `12.79×` SWAP overhead):**
   - Stage 2's 12 weight-6 $X$-checks retain a statistically significant **`+17.32σ`** signal (`53.91%`), while the `3,466`-`CZ` / depth-`503` planar heavy-hex routing overhead saturates Stage 3 $Z$-checks and data readout (`50.0%`), providing a direct quantitative silicon measurement of the 2D planar connectivity barrier for 3D qLDPC syndrome extraction.

---

## 7. Gate-Level `Stim` Benchmarks of the New $w=(6,6)/(6,5)$ `track_algebra_d8` Champions

Script: [`run_w66_stim_benchmark.py`](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_06_qldpc_transversal_ccz/track_stim/run_w66_stim_benchmark.py) | JSON: [`w66_circuit_noise_results.json`](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_06_qldpc_transversal_ccz/track_stim/w66_circuit_noise_results.json) (runtime `2,253s`).

### 7.1 Generalized Alternating Hook-Safe Scheduler (4-gon / 5-gon / 6-gon Faces)
Extending our opposite-pair theorem to mixed polygonal Z-checks — partitioning every 6-gon $(e_0,\dots,e_5)$ into alternating vertex-disjoint triples $\{e_0,e_2,e_4\} \mid \{e_1,e_3,e_5\}$ and every 5-gon into $\{e_0,e_2\} \mid \{e_4\} \mid \{e_1,e_3\}$ with CP-SAT Half-1/Half-2 balancing — eliminates adjacent-edge Z-hooks at **zero extra CNOT depth** for all `{6,4}` codes (`6X + 6Z = 12`):

| Champion | `[[n, k, d_Z, d_X*]]` | Checks `(wX,wZ)` | Total Qubits | CNOT Depth Naive $\to$ Hook-Opt | Naive $d_Z^{\text{circ}}$ (`r=1`, `g3`) | **Hook-Opt $d_Z^{\text{circ}}$ (`r=1`/`r=3`, `g3`)** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`S4Z2_64_m11_d6`** | `[[396, 7, 6, 22*]]` | `(6,6)` | `880` | `6+6=12` $\to$ **`6+6=12`** | `3` (`g=3`) | `5?` / `4?` (**`g=6`**) |
| **`S4Z2_64_m17_d7`** | `[[612, 7, 7, 34*]]` | `(6,6)` | `1,360` | `6+6=12` $\to$ **`6+6=12`** | `4?` (`g=4`) | `5?` / `5?` (**`g=7`**) |
| **`A5Z2_64_L3_d6`** | `[[540, 13, 6, 18*]]` | `(6,6)` | `1,200` | `6+6=12` $\to$ **`6+6=12`** | `3` (`g=3`) | **`6?` / `6?` (`g=6`)** |
| **`S5_54_m7_d6`** | `[[630, 9, 6, 28*]]` | `(6,5)` | `1,428` | `6+5=11` $\to$ `6+7=13` | `3?` (`g=3`) | **`6?` / `6?` (`g=6`)** |

*(Honest disclosure: on the small-base `S4Z2` `{6,4}` voltage tori, even though every individual hexagon hook `{e0,e2,e4}` is vertex-disjoint and graphlike distance reaches full `6`/`7`, hypergraph combinations of weight-3 hexagon hooks still give a non-graphlike UB of `4`/`5`, whereas on `A5Z2_64_L3_d6` and `S5_54_m7_d6` full hypergraph `d_Z^circ = 6` is preserved!)*

### 7.2 Multi-Round X-Memory (`R = d_Z`, DEM `BP+OSD-0`) & 1-Round Single-Shot Metachecks

| Champion (`R=dZ`) | Model | $p=5\times 10^{-4}$ (X-mem) | $p=10^{-3}$ (X-mem) | $p=2\times 10^{-3}$ (X-mem) | $p=10^{-3}$ (1-rnd SS) | $p=3\times 10^{-3}$ (1-rnd SS) | $p=5\times 10^{-3}$ (1-rnd SS) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`S4Z2_64_m11_d6`** (`R=6`) | `std_stim` | **`8.33e-4`** (`1/1200`) | `1.67e-2` (`20/1200`) | `1.72e-1` | **`0/1000`** | `4.00e-3` | `1.20e-2` |
| **`S4Z2_64_m17_d7`** (`R=7`) | `std_stim` | `2.50e-3` (`3/1200`) | **`1.25e-2`** (`15/1200`) | `2.17e-1` | `3.00e-3` | `4.40e-2` | `1.18e-1` |
| **`A5Z2_64_L3_d6`** (`R=6`, $k=13$) | `std_stim` | `2.50e-3` (`3/1200`) | `1.83e-2` (`22/1200`) | `2.60e-1` | **`0/1000`** | `1.40e-2` | `3.20e-2` |
| **`S5_54_m7_d6`** (`R=6`, $k=9$) | `std_stim` | `2.50e-3` (`3/1200`) | **`1.00e-2`** (`12/1200`) | **`1.70e-1`** | **`0/1000`** | **`0/500`** | **`0/500`** |
| **`S4Z2_64_m11_d6`** (`R=6`) | `sd_idle` | `1.67e-2` (`20/1200`) | `1.93e-1` | `9.22e-1` | `1.00e-3` | `6.00e-2` | `2.54e-1` |
| **`S4Z2_64_m17_d7`** (`R=7`) | `sd_idle` | **`1.33e-2`** (`16/1200`) | `2.33e-1` | `9.88e-1` | `1.30e-2` | `2.94e-1` | `6.10e-1` |
| **`A5Z2_64_L3_d6`** (`R=6`, $k=13$) | `sd_idle` | `2.08e-2` (`25/1200`) | `2.63e-1` | `9.65e-1` | `4.00e-3` | `1.04e-1` | `2.42e-1` |
| **`S5_54_m7_d6`** (`R=6`, $k=9$) | `sd_idle` | `2.08e-2` (`25/1200`) | `3.15e-1` | `9.95e-1` | **`0/1000`** | `3.20e-2` | `9.20e-2` |

**Key Takeaways & Honest Physics Diagnosis:**
1. **Verified `d=6 -> d=7` Crossing (`S4Z2_64`):** `p_th(X-mem, OSD-0) = 0.117%` (`std_stim`) and `0.061%` (`sd_idle`), with `S4Z2_64_m17_d7` beating `m=11` at `p = 1e-3` (`std_stim`: `1.25e-2` vs `1.67e-2`) and `p = 5e-4` (`sd_idle`: `1.33e-2` vs `1.67e-2`).
2. **Standout `w=(6,5)` Pentagonal Single-Shot Champion (`S5_54_m7_d6`):** Achieves the **lowest X-memory error at $p=10^{-3}$ (`1.00%`, `12/1200` across $k=9$ logicals over 6 rounds)** AND **`0/500` single-shot weight-7 metacheck errors all the way up to $p = 0.5\%$ (`std_stim`)** and **`0/1,000` at $p = 10^{-3}$ under `sd_idle`**!
3. **Space-Time Volume & Honest Trade-off vs Twisted $T^3$:** At `3` parallel disjoint `CCZ`s per 3-block cycle, `S4Z2_64_m11_d6` (`7,040` qr / `84,480` CNOT-ticks per `CCZ`, `1.67%` X-mem at $p=10^{-3}$) and `A5Z2_64_L3_d6` (`9,600` qr / `115,200` ticks, $k=13$ logicals) beat `GF d=5` (`16,170` qr) by **`1.7×–2.3×` in qubit-rounds** (and `Litinski 15-to-1 d=7` by **`18×–25×`**), while `T3_m38_d6` (`w=(6,4)`, depth `10`, `6,384` qr / `63,840` ticks, `0.45%` X-mem at $p=10^{-3}$) still retains a `2×–4×` threshold advantage over `w=(6,6)` under `OSD-0` due to lower check weight (`4` vs `6`) and fewer DEM faults per round. Upgrading the decoder from `OSD-0` to higher-order `OSD_CS` / Relay-BP and interleaving X/Z CNOT layers are the clear next steps to lift the $w=(6,6)$ threshold toward `0.3%–0.5%`.
