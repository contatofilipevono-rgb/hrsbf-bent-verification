# External Adversarial Review Bundle (Revision 2 — All 6 Major-Revision Findings Resolved) — Open Question #1 of arXiv:2608.09727v1

This bundle contains all explicit $\mathbb{F}_8$ (`CCZ -> CCZ`, $U_7$) and $\mathbb{F}_4$ (`CS -> CS`) generator matrices, exact diagonal Clifford correction certificates, matched-budget `d <= 8` and `d <= 16` Pareto frontier calibration & comparison scripts, hardened zero-trust C/Python provers, updated reports, and publication figures resolving **Open Question #1** of Gong, Pattison, Rall & Wills (`arXiv:2608.09727v1`, Aug 2026).

## What Changed in Revision 2 (Addressing Every External Referee Finding)
1. **Physical Gate Identity ($U_7$ vs. bare `CCZ`) & $\mathbb{F}_4$ Binary Distance (`audit/clifford_and_gate_certificates.json`):** Certified all 51 $\mathbb{F}_8$ codes under $U_7^{\otimes n} = (X^{\otimes 3}\mathrm{CCZ}X^{\otimes 3})^{\otimes n}$ (zero Clifford correction) AND computed exact diagonal `Z`/`CZ` Clifford corrections restoring bare physical $\mathrm{CCZ}^{\otimes n}$ (e.g., reproducing and fixing the row-9 `-1` phase on `74 -> 3`), plus certified exact binary qubit $Z$-distance `d_F2 = 4` on all 4 bonus $\mathbb{F}_4$ codes (applied in the Pareto engine).
2. **Hardened C MITM-w7 & $C_d$ Provers (`audit/indep_mitm_w7.c`, `track_4_alphaevolve/ae_exact_mitm_w7.c`, `audit/indep_cd_exact_and_is.c`):** Added strict checks on every thread creation/join/exit status, hash-table overflow guard (`>= 75%`), and exact work-coverage assertions (`total_checked == comb4(n-3)*343`, `pivots_done == expected_pivots`), exiting `3` on any worker failure.
3. **Complete $\mathbb{F}_{64} \to \mathbb{F}_8$ Subfield Census (+ Genus-12 Hermitian Quotient) & Narrowed Obstruction (`track_1_cyclic_subfield/ag_f64_subfield_analysis.json`, `REPORT_TRACK1_CYCLIC.md`):** Added the omitted Table 4 maximal genus-12 Hermitian quotient $z^4+z^2+z=x^9$ ($N_{\text{aff}}=256, r_{\max}=39, \dim_{\mathbb{F}_8}=4, d^\perp=2$), removed the flawed "fiber-collapse" explanation (recording explicit $\mathbb{F}_8$ monomial bases including $y+wx^3$ on $g=7$ and all 7 pole-$\le 80$ basis functions on Hermitian $g=28$), and restricted the obstruction claim strictly to the checked 1-point evaluation spaces.
4. **Matched-Budget `d <= 16` Pareto Engine, Complete Candidate Ledger & Exact vs. IS Tagging (`track_3_pareto_benchmark/`):**
   - Added ALL THREE published Gong et al. `64CCZ->8CCZ` matrices (Eqs. 55, 56, 57), disabled pre-pruning of distinct matrices before $C_d$ comparison, and included 4-level matched-budget Gong `d <= 16` baselines — explicitly `(8T->CCZ)*(8CCZ->2CCZ)^3` (`fp = 67`, exact $C_{16} = 368{,}293{,}445{,}632$, `3.74e-37` at `p = 1e-3`).
   - Replaced silent `except` drops with a complete candidate ledger (`0` unexpected failures).
   - Upgraded `d = 8` IS runs to `64,000,000` draws (`rel_se ~ 1.07%..1.30%`, matching the referee's `1.92e-38` revision on `68 -> 2`) and explicitly tagged every single chain as `EXACT` vs `IS-EST (99% CI)` in JSON, reports, and figures.

## Contents
- `ADVERSARIAL_PROMPT_FOR_GPT.md` — Round-2 verification prompt for external referee.
- `audit/clifford_and_gate_certificates.json` & `audit/generate_clifford_and_f4_certificates.py` — Exact $U_7$ vs. bare-`CCZ` diagonal Clifford (`Z`/`CZ`) certificates for all 51 $\mathbb{F}_8$ codes + `d_F2 = 4` certificates for all 4 $\mathbb{F}_4$ codes.
- `track_3_pareto_benchmark/PARETO_COMPARISON_REPORT.md` — Matched-budget head-to-head comparison vs. Gong et al. Tables 1, 6–9 & Figures 1–2 (both `d <= 8` and `d <= 16`).
- `track_3_pareto_benchmark/fig_pareto_beat_gong2026.{png,pdf}` — 2×2 Pareto frontier figure showing both Gong `d <= 8` and matched-budget Gong `d <= 16` baselines, with `EXACT` vs `IS-64M` markers.
- `track_3_pareto_benchmark/gong2026_pareto_engine.py`, `fast_f8_highd.py`, `run_pareto_competition.py`, `calibration_check.json`, `new_pareto_results.json` — Exact Appendix D reproduction (`43/43` gate verifications + `38/38` Tables 6–9 calibrated to `<= 0.35%`) + complete candidate ledger.
- `track_1_cyclic_subfield/REPORT_TRACK1_CYCLIC.md`, `champions_cyclic_subfield.json`, `ag_f64_subfield_analysis.json`, `search_ag_f64_subfield.py` — Cyclic/constacyclic trace-projection champions + complete 7-curve $\mathbb{F}_{64} \to \mathbb{F}_8$ subfield census (including `g = 12`).
- `track_2_geom_kernel_cpsat/REPORT_TRACK2_GEOM.md`, `champions_geom_cpsat.json` — Pencil-superposition, projective plane $\mathbb{P}^2(\mathbb{F}_8)$, ovoids ($Q^-(3,8)$ & Tits), and CP-SAT champions.
- `track_4_alphaevolve/REPORT_TRACK4_ALPHAEVOLVE.md`, `champions_alphaevolve.json`, `evolution_log.json`, `ae_exact_mitm_w7.c`, `ae_puncture_evolve.c` — Evolutionary ST3O repuncturing champions (including the 4 exact $d=8$ codes `74->3`, `68->2`, `75->2`, `77->1` + 4 $\mathbb{F}_4$ bonus codes).
- `audit/audit_open_q1_u7.py`, `audit/audit_track_4_alphaevolve.py`, `audit/audit_track_3_pareto.py`, `audit/indep_mitm_w7.c`, `audit/indep_cd_exact_and_is.c` — Standalone zero-trust hardened audit suite.

## Quick Conventions
- $\mathbb{F}_8 = \mathbb{F}_2[\alpha]/(\alpha^3+\alpha+1)$, integer encoding `0..7` where bit $j$ is coefficient of $\alpha^j$.
- Gong et al. Eq. (46)–(47) self-dual normal basis for $\mathbb{F}_8$: $(\alpha_0, \alpha_1, \alpha_2) = (\alpha^2+\alpha+1,\; \alpha+1,\; \alpha^2+1) = (7, 3, 5)$.
- $\mathbb{F}_4 = \mathbb{F}_2[\omega]/(\omega^2+\omega+1)$, integer encoding `0..3`, self-dual normal basis $(\omega, \omega^2) = (2, 3)$.
- All 51 $\mathbb{F}_8$ codes satisfy twisted 3-orthogonality with $\Gamma = (1,\dots,1)$, $\beta = 1$, $\tau = (1,\dots,1)$.
