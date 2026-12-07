# Reproducibility Guide: `[[7165, 1027, 7]]` ($\gamma = 0.9983 < 1.000$) and Paper 4

This directory contains the publication-ready LaTeX manuscript for:

> **Zero-Clifford Triorthogonal and Controlled-Symplectic Synthillation Codes: Four Algebraic Families from $d_Z = 2$ to $\gamma = 0.9983 < 1$**  
> F. M. Vono, A. O. N. de Toledo, and V. G. Santos  
> Manuscript: `paper_triorthogonal_codes/manuscript_triorthogonal_codes.tex`

All mathematical claims, direct $\mathbb{Z}_8$ phase-polynomial checks, 100% exhaustive $d_Z = 7$ distance proofs, affine $5$-flat / Kasami–Tokura weight-$48$ enumerations, and magic-state distillation benchmarks are independently reproducible from scratch.

---

## 1. One-Command Independent Verification of `[[7165, 1027, 7]]` (Recommended: ~25 s on 8 Cores)

The fastest and strongest independent verification uses the deterministic, **lossless 66-bit Maschke C/OpenMP pipeline** under `research_updates/2026_12_06_triorthogonal_ccz_codes/gamma_below_1/independent_cert_7165/` (zero random projections, 64/64 buckets, 0 skipped).

### Requirements
- Python $\ge 3.10$ with `numpy`
- `gcc` (tested with GCC 12.2.0) with OpenMP support (`-fopenmp`)
- Memory: ~1 GiB per OpenMP thread with `--shards 1` (use `--shards 4` on low-RAM machines)

### Single-Command Reproduction (Linux / macOS / WSL / Git Bash)

Run from the repository root (`hrsbf-bent-verification/`):

```bash
cd research_updates/2026_12_06_triorthogonal_ccz_codes/gamma_below_1/independent_cert_7165 && \
python3 prepare_and_algebra_check.py && \
gcc -O3 -march=native -fopenmp -Wall -Wextra -Werror -o verify_d7_exhaustive verify_d7_exhaustive.c && \
gcc -O3 -march=native -fopenmp -Wall -Wextra -Werror -o enumerate_5flats_a7 enumerate_5flats_a7.c && \
./verify_d7_exhaustive exact_gs_66.bin exact_gl_gs.bin --shards 1 --json verify_d7_result.json && \
./enumerate_5flats_a7 gamma_1027.txt --min5 21 --json flats_1027.json && \
python3 compute_distillation_benchmarks.py && \
python3 bonus_orbit_tightness.py
```

### What This Single Command Independently Proves
1. **Bit-for-bit algebraic reconstruction from `puncture.json`** (`prepare_and_algebra_check.py`):
   - Reconstructs $\mathbb{F}_{2^{13}} \cong \mathbb{F}_2[t]/(t^{13}+t^4+t^3+t+1)$ (modulus `8219`), evaluates all $1{,}093$ monomials of $\mathrm{RM}(4,13)$, and reduces to systematic form on the $79$ Frobenius-$13$ puncture orbits ($k = 1{,}027$, $n = 7{,}165$, $s = 66$).
   - Verifies bit-for-bit SHA-256 identity with `astra_7165_1027_7/matrix.npz`.
   - Computes the exact Frobenius-invariant Maschke direct sum $G_S = G_S^{C_{13}} \oplus (1+F)(G_S)$ ($\dim = 6 + 60 = 66$, lossless).
2. **100% exhaustive $\mathbb{Z}_8$ and $d_Z = 7$ proof** (`verify_d7_exhaustive.c`, **25.218 s** on 8 AMD EPYC 7B13 threads):
   - **Part 1 (`0.559 s`):** Verifies all $1{,}093$ linear ($\bmod 8$), $596{,}778$ quadratic ($\bmod 4$), and $217{,}028{,}266$ cubic ($\bmod 2$) $\mathbb{Z}_8$ equations + weight-$7$ witness `{104, 1376, 1496, 3436, 4558, 6824, 8096}` ($G_S e^T = 0$, $\mathrm{wt}(G_L e^T) = 25$).
   - **Part 2 (`7.659 s`):** Exact 66-bit exclusion of weights $1$--$5$ across all $25{,}665{,}030$ physical column pairs and $1{,}183{,}897{,}078$ monochromatic two-color Frobenius-anchored triple probes (`0` hits).
   - **Part 3 (`16.995 s`):** Exact 66-bit exclusion of weight $6$ across **all 64/64 invariant buckets** (`4,713,810,510` orbits = `61,279,536,630` = $\binom{7165}{3}$ triples; `1,151,753` constant-signature orbits explicitly rotated; max hash load `55.23%`; `0` between-orbit and `0` within-orbit collisions).
3. **Exhaustive $5$-flat and Kasami–Tokura weight-$48$ census** (`enumerate_5flats_a7.c`, **0.353 s**):
   - Certifies $A_7^{(5\text{-flat})} = 13$ (1 unique Frobenius-$13$ orbit = the 13 conjugates of `witness7`), `0` Kasami–Tokura weight-$48$ hits of physical weight $\le 7$, and exact dense $5$-flat histogram (`21`: `4,381`; `22`: `286`; `23`: `13`; `24`: `0`; `25`: `13`; $\ge 26$: `0`).
4. **Distillation benchmarks & orbit tightness** (`compute_distillation_benchmarks.py`, `bonus_orbit_tightness.py`):
   - Reproduces `distillation_benchmarks.json` (single-round and 2-level `15-to-1 + [[7165, 1027, 7]]` tables) and `bonus_orbit_tightness.json`.

---

## 2. Alternative Verification Backends (C#/.NET & Pure Python/NumPy)

From `research_updates/2026_12_06_triorthogonal_ccz_codes/gamma_below_1/astra_7165_1027_7/`:

```bash
# Fast C#/.NET backend (requires Python >= 3.10, NumPy, and PowerShell 7 pwsh; do NOT pass python -O):
python3 verify.py --backend fast

# Pure Python + NumPy backend (zero external compilers; slower):
python3 verify.py --backend numpy
```

---

## 3. Cryptographic Integrity Checksums (SHA-256)

Referees and archival (Zenodo) users can verify exact bit-level integrity against the recorded hashes:

| Artifact Path (relative to `gamma_below_1/`) | SHA-256 |
| :--- | :--- |
| `astra_7165_1027_7/puncture.json` | `c79cd087ea4b032dfdceb15680fcc09eafcdb6a338a5eca09f10edf3af5faa0d` |
| `astra_7165_1027_7/witness7.json` | `997d73728ec738ba5c53a4f9054853a15c407e8f67fb83b6827817a0e3b70364` |
| `astra_7165_1027_7/matrix.npz` | `7fda4d77bb35420ba09bd3d998f7b15f6af402922f29c5dc6b0fab5744a285f5` |
| `GL_packed` (packed `uint8` array bytes inside `matrix.npz`) | `effd7583a04cac912f7fd04216956bc6e8a568eb36c9f43535d1a39e09354e5a` |
| `GS_packed` (packed `uint8` array bytes inside `matrix.npz`) | `5270d383a61a315dd8b48ede4613a07c88d1434775d21841329f0b57702e9da4` |
| `independent_cert_7165/prepare_and_algebra_check.py` | `a6b11913d645ed658b0a1e12c4d73c53433ae4110ef9eed7b04be390489f7e74` |
| `independent_cert_7165/verify_d7_exhaustive.c` | `d76b7221c8671f63d00a9c6547c64d604f8392e9fdc8da2b76d4b59a6bbcf984` |
| `independent_cert_7165/enumerate_5flats_a7.c` | `1dc99427432fe5ab7f04b6e39f7a06d1c7ca8f9f48f3b3d4c07faa713f47a5a3` |
| `independent_cert_7165/compute_distillation_benchmarks.py` | `4155d2d12bc50c62baf7a4645825f04027fc59bd0d95fe12aab25b298d4f2b47` |
| `independent_cert_7165/bonus_orbit_tightness.py` | `97ba733dbb14d1448d1c9e1af2e08febbc00cec8a5f34ac4e1858a4a993ae9a6` |
| `independent_cert_7165/verify_d7_result.json` | `568b17ba505d0e696f38468c7a646fc99e9bce18a8ed4eac61bca566521dc3f3` |
| `independent_cert_7165/distillation_benchmarks.json` | `4c5370c30b6f61e7a590e61c993b7df51cf4daf5d6c6efc1a6d4ba5155e3a6c6` |

---

## 4. Reproducing Families 1–4 (`stage1`–`stage20` and `gamma_below_1/step1`–`step12`)

From `research_updates/2026_12_06_triorthogonal_ccz_codes/`:

- **Family 1 (`[[4m+4, 2m+1, d_X=4, d_Z=2]]` & 4,096-amp `[[12,5,2]]` simulation):**
  ```bash
  python3 stage1_symplectic_synthillation_d2.py
  python3 stage8_full_quantum_simulation_and_thresholds.py
  ```
- **Family 2 (Cyclic disjoint-residue triorthogonal family, `[[63,9,3]]`, `[[93,3,5]]`, BCH records):**
  ```bash
  python3 stage5_disjoint_residue_cyclic_family.py
  python3 stage6_exact_matrix_verify_cyclic_records.py
  python3 stage7_verify_dX_dZ_and_check_subcodes.py
  ```
- **Family 3 ($\mathrm{GL}(3,2)\otimes\mathrm{GL}(3,2)$-twisted tripartite `[[688,36,6]]`, 12 disjoint CCZs):**
  ```bash
  python3 stage14_certify_twisted_688_36_6.py
  ```
- **Family 4 ($H_{11}$-symmetric punctured $\mathrm{RM}(3,10)$ champions `[[880,144,5]]` and `[[914,110,6]]`):**
  ```bash
  python3 stage20_certify_rm3_10_champions.py
  ```
- **Section 5.4 (`EXT11_C`, `EXT12`, and $\mathrm{RM}(4,13)$ sub-$1.000$ candidates):**
  ```bash
  cd gamma_below_1
  python3 step11a_certify_ext12_ext11.py
  python3 step11b_certify_rm4_13.py
  python3 step12_certify_ext12_nonsubfield_champions.py
  ```

---

## 5. Building and Linting the LaTeX Manuscript

To compile `manuscript_triorthogonal_codes.tex` on a system with TeX Live / MiKTeX / Tectonic:

```bash
cd paper_triorthogonal_codes
pdflatex -interaction=nonstopmode manuscript_triorthogonal_codes.tex
pdflatex -interaction=nonstopmode manuscript_triorthogonal_codes.tex
# or: latexmk -pdf manuscript_triorthogonal_codes.tex
# or: tectonic manuscript_triorthogonal_codes.tex
```

To run the bundled static LaTeX linter (braces, environments, math delimiters, tabular column counts, undefined/unused references & citations, unescaped text-mode underscores, and stray Markdown):

```bash
python3 paper_triorthogonal_codes/lint_latex.py
```
