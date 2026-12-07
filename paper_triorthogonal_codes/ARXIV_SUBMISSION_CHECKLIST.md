# Paper 4 — arXiv (`quant-ph`) & Journal (*Quantum* / *PRL*) Submission Package

**Primary arXiv Upload File:** [`arxiv_submission_paper4.tar.gz`](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/paper_triorthogonal_codes/arxiv_submission_paper4.tar.gz)  
**Compiled PDF Preview:** [`manuscript_triorthogonal_codes.pdf`](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/paper_triorthogonal_codes/manuscript_triorthogonal_codes.pdf)  
**One-Command Reproducibility Guide:** [`README_REPRODUCE.md`](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/paper_triorthogonal_codes/README_REPRODUCE.md)  
**Public Code & Verification Repository:** `https://github.com/contatofilipevono-rgb/hrsbf-bent-verification`

---

## 1. Copy-Paste arXiv Metadata

- **Primary Category:** `quant-ph` (Quantum Physics)
- **Cross-List Categories:** `cs.IT` (Information Theory), `math.CO` (Combinatorics)
- **Title:**
  ```
  Zero-Clifford Triorthogonal and Controlled-Symplectic Synthillation Codes: Four Algebraic Families from d_Z = 2 to gamma = 0.9983 < 1
  ```
- **Authors:**
  ```
  Filipe Martins Vono, André Oliveira Naufel de Toledo, Valéria Gonzaga Santos
  ```
- **Comments:**
  ```
  2 figures, 7 tables. Complete independent C/OpenMP (66-bit lossless Maschke, 25.2 s) and Python/C# verification artifacts and SHA-256 certificates archived at https://github.com/contatofilipevono-rgb/hrsbf-bent-verification
  ```
- **MSC Classes:** `81P73, 94B05, 94B15`
- **Abstract (plain text for arXiv form):**
  ```
  Magic-state distillation and synthillation dominate the space-time footprint of fault-tolerant quantum computation, governed asymptotically by the distillation overhead exponent gamma = log(n/k)/log(d_Z) and practically by the absence of complex Clifford post-corrections. Extending the Z_8 phase-polynomial framework for cubic Boolean oracles to CSS codes with transversal single-qubit T/T^\dagger gates, we construct, prove, and computationally certify four algebraic code families spanning distance-2 synthillation, cyclic BCH distillation, twisted tripartite CCZ factories, and symmetry-punctured Reed-Muller codes:

  (1) Controlled-Symplectic Synthillation: an infinite family [[4m+4, 2m+1, d_X=4, d_Z=2]] (m >= 1) distilling m simultaneous shared-control CCZ gates at 4 + 4/m physical T/T^\dagger gates per CCZ (33.3% asymptotically cheaper than Campbell-Howard's 6 + 2/m), verified via exact 4096-amplitude statevector simulation of [[12, 5, 2]] (181.5x error suppression at p = 10^{-3}).
  (2) Cyclic Disjoint-Residue Triorthogonal Codes: an infinite two-parameter zero-Clifford family [[2^{a(2u+1)}-1, (2^{a(2u+1)}-1)/(2^{2u+1}-1), d_Z >= 2^{u+1}-1]], certifying [[63, 9, 3]], [[93, 3, 5]], [[189, 9, >=5]], [[1023, 33, >=7]], and [[1023, 11, >=11]], together with a tight gamma -> 2 structural barrier for disjoint-support cyclic BCH codes.
  (3) GL(3,2) x GL(3,2)-Twisted Tripartite Axis-Punctured CCZ Code: [[688, 36, 6]] implementing 12 disjoint logical CCZ gates under uniform +T^{\otimes 688} with zero Cliffords.
  (4) Symmetry-Punctured Reed-Muller Codes Breaking gamma < 1.000: H_{11}-punctured RM(3,10) codes [[880, 144, 5]] (gamma = 1.1247, s = 32) and [[914, 110, 6]] (gamma = 1.1817), culminating in the exhaustively certified pure zero-Clifford binary code [[7165, 1027, 7]] (s = 66, gamma = 0.99828 < 1.000) in RM(4,13)---a 4.0 x 10^{13}x (~14-order-of-magnitude) reduction in explicit finite blocklength relative to Hastings-Haah's n ~ 2^{58} punctured Reed-Muller threshold for gamma < 1. An independent lossless 66-bit Maschke C/OpenMP verifier certifies all 217,028,266 cubic Z_8 equations and rules out all nonzero kernel vectors of weight <= 6 across all 4,713,810,510 Frobenius-13 triple orbits (61,279,536,630 triples) in 25.2 s. In magic-state distillation, [[7165, 1027, 7]] requires only 14.28 input |T> states per output |T> in a single round from cultivated states at p_in = 10^{-4} (P_blk ~ 2.61 x 10^{-25} est.), and in a 2-level factory (15-to-1 + [[7165, 1027, 7]], d_eff = 21) cuts total T-overhead by 35.2% vs. 15-to-1 + [[937, 87, 7]] and 53.5% vs. 2-level 15-to-1 across p_in in [10^{-4}, 10^{-3}].
  ```

---

## 2. Journal Submission Strategy

1. **Step A (Today — arXiv priority stamp):**
   - Log in to `https://arxiv.org/submit`, select `quant-ph` (+ cross-list `cs.IT`, `math.CO`), upload **`arxiv_submission_paper4.tar.gz`** directly, verify arXiv's auto-compiled PDF, and submit.
2. **Step B (Zenodo DOI for the Verification Artifact):**
   - Create a GitHub Release tag (e.g., `v1.0-paper4-7165`) on `contatofilipevono-rgb/hrsbf-bent-verification` and link to Zenodo (`zenodo.org`) for a permanent citable DOI covering `independent_cert_7165/` and `astra_7165_1027_7/`.
3. **Step C (Target Journal — *Quantum* first choice, or *PRX Quantum*):**
   - ***Quantum*** (`quantum-journal.org`) accepts direct arXiv-ID submission in 2 minutes, publishes open-access with top-tier QEC/magic-state readership (where Haah–Hastings `[[937,87,7]]`, Gidney–Fowler `8T->CCZ`, and Campbell–Howard were all published!), and strongly values independently reproducible verification suites.
   - **Alternative:** *Physical Review Letters* (if distilled into a focused 4-page Letter + Supplemental Material centered exclusively on `[[7165, 1027, 7]]` and the $\gamma < 1$ finite-blocklength breakthrough) or *PRX Quantum* (accepts the full 4-family manuscript directly).

---

## 3. Pre-Submission Quality Gates (Verified)
- [x] 100% lossless 66-bit Maschke C/OpenMP exhaustive $d = 7$ proof (`verify_d7_exhaustive.c`, 25.218 s, 0 collisions, 64/64 buckets)
- [x] Independent hostile referee audit PASS (pure-NumPy sort re-check of 3 full buckets = 2.87B triples, 0 discrepancies)
- [x] Exact 5-flat + Kasami–Tokura wt-48 census (`A_7^(5-flat) = 13`) + single-round / Cultivation & 2-level distillation tables
- [x] 2 publication-grade vector PDF figures visually inspected (`fig-gamma-frontier.pdf`, `fig-distillation-7165.pdf`)
- [x] `lint_latex.py`: 0 syntax / reference / citation errors
- [x] `pdflatex` compilation from `arxiv_submission_paper4.tar.gz`: **PASS (`25 pages`, `710,518 bytes`, `0` errors, `0` undefined refs/cites)** — note: wide Tables 1–7 and inline 64-char SHA-256 hashes trigger horizontal overfull `\hbox`es to be wrapped in `\resizebox{\textwidth}{!}{...}` + `\seqsplit` in the final post-GPT-review pass before arXiv upload!
