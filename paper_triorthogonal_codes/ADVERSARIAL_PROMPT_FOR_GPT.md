# Hostile Referee Prompt for External Adversarial Review (GPT / Claude / Human Referee)

> **Instructions for the User:** Upload `PAPER4_ADVERSARIAL_GPT_REVIEW.zip` to ChatGPT (GPT-5 / o3 / o1-pro with Python/Code Interpreter enabled) and paste the prompt below verbatim.

---

```text
Act as a brutally rigorous, skeptical referee for *Physical Review Letters* and *Quantum* reviewing the attached manuscript `manuscript_triorthogonal_codes.tex` and its accompanying independent C/Python verification suite in this ZIP archive.

Your job is NOT to praise the paper. Your job is to try to BREAK it — find any mathematical gap, subtle bug in the C/OpenMP exhaustive distance verifier, hidden assumption, arithmetic discrepancy, overclaim, or missing literature comparison that would justify rejection or major revision.

Please execute a structured 6-part hostile audit (using Python to verify formulas, counts, and cross-checks directly on the included JSON/C/TeX files):

1. **Mathematical Proofs Audit (`manuscript_triorthogonal_codes.tex`):**
   - Check EVERY theorem and proof, especially Theorem 3.2 (rank / symplectic synthillation), Theorem 4.1 (Mattson-Solomon Minkowski criterion & gamma -> 2 barrier), Family 3 (GL(3,2) x GL(3,2) twist preserving Z_8 leaks), and Theorem 5.3 / Section 5.5 (`[[7165, 1027, 7]]`, gamma = 0.99828 < 1.000).
   - Specifically attack:
     (a) Does `G_L G_L^T = I_k` + triorthogonality really prove `d_X >= d_Z = 7`? Check for any edge case!
     (b) Is the proof that EVERY 3-subset of physical qubits in `Gamma_79^c` has exact Frobenius-13 orbit size 13 airtight (what about `{0, 1}` fixed points)?
     (c) Does `RM(4,13)` really have 8-divisibility on all codewords, and does puncturing at 79 Frobenius-13 orbits preserve zero-Clifford `(T^\dagger)^n = T^k`?
     (d) Is the Maschke split `W = W^{C_13} (+) (1+F)(W)` (`dim 6 + 60 = 66`) guaranteed to be lossless and Frobenius-invariant on `tag_6`?

2. **Exhaustive C/OpenMP Verifier Bug Hunt (`verify_d7_exhaustive.c` & `enumerate_5flats_a7.c`):**
   - Audit `verify_d7_exhaustive.c` line by line for ANY bug that could invalidate the `d_Z >= 7` proof:
     - Could ANY weight-1, 2, 3, 4, 5, or 6 vector in `ker(G_S)` escape detection?
     - Check the `64`-bucket partition, canonical representative selection (`orient[sig]`), constant-signature orbit handling (`1,151,753` orbits), `SENTINEL_BIT = 1ULL << 63` zero-key handling, open-addressing hash table probing, OpenMP thread safety, and 64-bit integer shifts/masks.
     - Check whether `25,665,030` pairs + `1,183,897,078` probes in Part 2 and `4,713,810,510` orbits = `C(7165,3)/13` in Part 3 cover 100% of weights 1..6 with zero off-by-one gaps.
   - Audit `enumerate_5flats_a7.c` for any truncation, missed Kasami-Tokura wt-48 words, or flawed Parseval bisection bound (`|A cap Gamma| >= 21` -> full 3-flat).

3. **Distillation Math & Cultivation Claims (`compute_distillation_benchmarks.py`, `distillation_benchmarks.json`, Table 7):**
   - Independently recompute single-round `P_acc`, `T/out`, `P_blk` (both `5-flat` lower bound and conservative `A_7^(est) = 2612.14` Poisson envelope) AND 2-level hybrid `15-to-1 + [[7165, 1027, 7]]` vs `15-to-1 + [[937, 87, 7]]` and 2-level `15-to-1`.
   - Attack the `A_7^(est)` assumption: could higher-weight dual words (`>= 56` or `>= 64`) have MUCH more than `2599.14` weight-7 restrictions (making `P_blk` worse than claimed)? Be brutally honest about what is proven vs. heuristically estimated!
   - Attack the Magic State Cultivation (`p_in = 10^{-4}`) framing: is `14.28 T/out` fair when accounting for spatial footprint (`7165` logical qubits in a factory) and Clifford preparation overhead (`s = 66` high-weight X-checks)?

4. **Literature Priority & Overclaim Check:**
   - Check whether any published paper (Hastings-Haah 2018, Haah-Hastings 2018, Krishna-Tillich 2019, Vuillot-Breuckmann 2022, Wills-Hsieh-Yamasaki 2024, Golowich-Guruswami 2024, Nguyen 2024, or any 2025-2026 work) already constructed an explicit finite binary pure zero-Clifford triorthogonal code with `gamma < 1` at `n ~ 10^3 - 10^4`.
   - Check if the `4.0 x 10^{13}x` comparison to Hastings-Haah's `n ~ 2^{58}` is fair and accurately stated (noting that Hastings-Haah reach `gamma ~ 0.678`, whereas `[[7165,1027,7]]` is `0.9983`, and that Krishna-Tillich achieved `gamma < 1` for qudits/different models).

5. **Numerical & Internal Consistency Check:**
   - Cross-check all tables, abstract numbers, theorem statements, and JSON certificates for any typo, rounding error, or mismatch.

6. **Final Referee Verdict:**
   - Give an explicit verdict: **ACCEPT / MINOR REVISION / MAJOR REVISION / REJECT**, split into:
     - **Fatal blockers** (must fix before arXiv upload),
     - **Important referee objections** (likely raised by *Quantum*/*PRL* reviewers and how to preempt them in the text),
     - **Minor polish items**.
```
