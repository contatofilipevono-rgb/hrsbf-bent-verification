# Hostile External Referee Prompt — Round 2 Verification (All 6 Major-Revision Findings Addressed)

> **Copy-paste the prompt below together with `OPEN_Q1_U7_F8_ADVERSARIAL_GPT_REVIEW.zip` (Revision 2).**

---

You are acting as a **hostile, zero-trust referee** for *PRX Quantum* / *Nature Physics* conducting a **Round-2 re-audit** of a revised manuscript-precursor package addressing **Open Question #1** of **Gong, Pattison, Rall & Wills (`arXiv:2608.09727v1`, Aug 2026)** — *"Magic State Distillation via Codes over Binary Extension Fields"*.

In Round 1, an independent hostile referee issued **`MAJOR REVISION`**: confirming all 55 raw records, all **4 exact compact `d_Z = 8` codes** (`74->3`, `68->2`, `75->2`, `77->1`), and all **3 headline exact $C_8$ coefficients** (`61->9 = 10,008,320/9`, `66->11 = 124,574,464/11`, `58->8 = 8,018,752`), while flagging **6 blocking defects**:
1. Bare transversal $\mathrm{CCZ}^{\otimes n}$ fails on 40/51 $\mathbb{F}_8$ matrices (e.g., `74->3` binary row 9 gives phase `-1`), and the 4 bonus $\mathbb{F}_4$ codes have binary $Z$-distance `4` (two had been given exponent `3` under direct `|CS>` injection).
2. Unchecked thread/worker failure returns in `audit/indep_mitm_w7.c` and `track_4_alphaevolve/ae_exact_mitm_w7.c`.
3. Omitted maximal genus-12 Hermitian quotient (`z^4+z^2+z=x^9`) from Table 4 of `arXiv:2608.09727v1` and flawed "fiber-collapse" explanation ($y+\lambda x^3$ separates split $y$-fibers on $g=7$; $y^9$ exceeds pole cutoff on Hermitian $g=28$).
4. Unequal distance caps in the `d=16` comparison (omitting Gong et al.'s 4-level matched-budget comparator `(8T->CCZ)*(8CCZ->2CCZ)^3`, `fp=67`, exact $C_{16} = 368{,}293{,}445{,}632$) and noisy IS point (`1.66e-38` vs converged `~1.92e-38` for `68->2`).
5. Engine gaps: silent `try/except` drops, pre-pruning distinct matrices before comparing $C_d$, and omitting Gong et al. Eqs. (55) and (57) for `64->8`.
6. Overbroad priority/obstruction phrasing and insufficient visual/tabular separation between `EXACT` coefficients and `IS` estimates.

---

### Mandatory Round-2 Verification Protocol (Verify Every Fix Independently!)

1. **Verify Fix #1 — $U_7$ vs. Bare-`CCZ` Diagonal Clifford Certificates & $\mathbb{F}_4$ `d_F2 = 4`:**
   - Independently check `audit/clifford_and_gate_certificates.json` (and re-run `audit/generate_clifford_and_f4_certificates.py`) on the raw matrices:
     - Confirm all 51/51 $\mathbb{F}_8$ codes satisfy exact physical $U_7^{\otimes n} = (X^{\otimes 3}\mathrm{CCZ}X^{\otimes 3})^{\otimes n}$ with **zero** Clifford correction;
     - Confirm applying the published diagonal `Z`/`CZ` Clifford corrections restores exact bare physical $\mathrm{CCZ}^{\otimes n}$ on all 51/51 matrices (including `74->3` row 9);
     - Confirm all 4 $\mathbb{F}_4$ bonus codes have exact binary qubit $Z$-distance `d_F2 = 4` AND that `track_3_pareto_benchmark/new_pareto_results.json` assigns `d_qubit_top = 4` to all four!

2. **Verify Fix #2 — Hardened C MITM-w7 & $C_d$ Provers:**
   - Line-by-line review of `audit/indep_mitm_w7.c`, `track_4_alphaevolve/ae_exact_mitm_w7.c`, and `audit/indep_cd_exact_and_is.c`: confirm every thread creation/join/exit status, hash-table load bound, and exact work-coverage counter (`total_checked == comb4(n-3)*343`, `G_pivots_done == expected_pivots`) fails loudly (exit code `3`) on any error.

3. **Verify Fix #3 — Complete 7-Curve $\mathbb{F}_{64} \to \mathbb{F}_8$ Census (+ Genus-12) & Narrowed Obstruction:**
   - Check `track_1_cyclic_subfield/ag_f64_subfield_analysis.json`, `search_ag_f64_subfield.py`, and `REPORT_TRACK1_CYCLIC.md`: confirm the maximal genus-12 curve `z^4+z^2+z=x^9` (`N_aff=256, r_max=39, dim_F8=4, d_perp=2`), verify the explicit $\mathbb{F}_8$ monomial bases for $g=7$ (`{1, x^3, y+wx^3}`) and Hermitian $g=28$ (7 pole-$\le 80$ functions, no $y^9$), and verify that the obstruction claim is scoped strictly to the checked evaluation spaces.

4. **Verify Fixes #4 & #5 — Matched-Budget `d <= 16` Pareto Engine, Complete Candidate Ledger, Eqs. 55/56/57 & 64M IS:**
   - Inspect `track_3_pareto_benchmark/gong2026_pareto_engine.py`, `run_pareto_competition.py`, `new_pareto_results.json`, `PARETO_COMPARISON_REPORT.md`, and `fig_pareto_beat_gong2026.png`:
     - Confirm all three published `64->8` matrices (Eqs. 55, 56, 57) are included (`22,478,848` vs `22,742,272`);
     - Confirm **zero** pre-pruning of distinct matrices and **zero** silent exception drops (`candidate_ledger.failed_unexpected == 0` across all tasks and regimes);
     - Confirm Gong's 4-level matched-budget `d=16` comparator `(8T->CCZ)*(8CCZ->2CCZ)^3` (`fp=67`, exact $C_{16} = 368{,}293{,}445{,}632$) is present in `strict_fp75_d16` and plotted in `fig_pareto_beat_gong2026.png`;
     - Confirm our 64M-sample C IS estimates for `(8T->CCZ)*(74->3)`, `(68->2)`, `(75->2)`, `(77->1)` (`~4.30e-38`, `~1.91e-38`, `~5.64e-39`, `~1.14e-39` at `p=1e-3`) are clearly labeled `IS-EST` with 99% CIs and never conflated with `EXACT` coefficients!

5. **Verify Fix #6 — Scholarly Framing & Final Verdict:**
   - Check all four reports (`REPORT_TRACK1_CYCLIC.md`, `REPORT_TRACK2_GEOM.md`, `PARETO_COMPARISON_REPORT.md`, `REPORT_TRACK4_ALPHAEVOLVE.md`) for any remaining overclaims or inconsistencies.
   - Issue your Round-2 verdict: **`ACCEPT AS-IS` / `ACCEPT WITH MINOR REVISIONS` / `MAJOR REVISION` / `REJECT`**, with a concise itemized checklist of any residual issues.
