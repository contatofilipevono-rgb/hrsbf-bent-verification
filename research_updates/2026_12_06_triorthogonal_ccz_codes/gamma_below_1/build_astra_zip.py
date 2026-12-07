"""Build and verify the self-contained ZIP package for EXT12_frob12x35 and RM4_13_frob13x75."""
import json
import pathlib
import subprocess
import sys
import tempfile
import zipfile

base = pathlib.Path(
    r"C:\Users\Valer\.gemini\antigravity\scratch\hrsbf-bent-verification"
    r"\research_updates\2026_12_06_triorthogonal_ccz_codes\gamma_below_1"
)

# --- 1. GF(2^12) ---
MOD12 = (1 << 12) | (1 << 6) | (1 << 4) | (1 << 1) | 1  # t^12 + t^6 + t^4 + t + 1
def mul12(a, b):
    res = 0
    while b:
        if b & 1:
            res ^= a
        a <<= 1
        if a & (1 << 12):
            a ^= MOD12
        b >>= 1
    return res

pows12 = [1] * 4095
for i in range(1, 4095):
    pows12[i] = mul12(pows12[i - 1], 2)
assert mul12(pows12[4094], 2) == 1 and len(set(pows12)) == 4095
log12 = {v: i for i, v in enumerate(pows12)}

seen12 = set()
frob12 = []
for x in range(1, 4096):
    if x in seen12:
        continue
    orb = []
    cur = x
    while cur not in seen12:
        seen12.add(cur)
        orb.append(cur)
        cur = mul12(cur, cur)
    if len(orb) == 12:
        frob12.append(orb)
assert len(frob12) == 335

d12 = json.loads((base / "certified_ext12_nonsubfield_results.json").read_text())
e12 = [x for x in d12 if x["label"] == "EXT12_frob12x35"][0]
idx12 = e12["chosen_frob12_orbits"]
reps12_int = [frob12[oi][0] for oi in idx12]
reps12_exp = sorted(min(log12[v] for v in frob12[oi]) for oi in idx12)
gamma12 = [p for oi in idx12 for p in frob12[oi]]
gamma12_set = set(gamma12)
keep12 = [p for p in range(4096) if p not in gamma12_set]

spec12 = {
    "label": "EXT12_frob12x35",
    "parent_code": {
        "name": "EXT12",
        "N": 4096,
        "K": 539,
        "description": "RM(3,12) (dim 299) + 20 weight-4 cyclotomic trace blocks (240 dims) over GF(2^12), 8-divisible",
        "field": "GF(2^12) = F_2[t] / (t^12 + t^6 + t^4 + t + 1)",
        "mod_poly_int": MOD12,
        "mod_poly_hex": hex(MOD12),
        "primitive_element": "alpha = t (integer 2)",
        "int_to_field_convention": "integer x in [0, 4095] encodes sum_{i=0}^{11} ((x >> i) & 1) * alpha^i; column x of parent matrix evaluates at field element x",
        "rm3_basis": "all monomials of degree <= 3 in coordinate bits b_i(x) = (x >> i) & 1 for i = 0..11",
        "extra_wt4_cyclotomic_coset_exponents": [
            23, 29, 43, 53, 71, 77, 83, 89, 101, 113,
            139, 149, 163, 169, 197, 209, 275, 281, 293, 329,
        ],
        "extra_rows_formula": "For each e in extra_wt4_cyclotomic_coset_exponents and each j in 0..11: f_{e,j}(x) = Tr_{GF(2^12)/GF(2)}(alpha^j * x^e) with 0^e = 0",
    },
    "puncturing": {
        "symmetry": "Frobenius x -> x^2 of order 12 (35 disjoint size-12 orbits, zero subfield points, 0 not punctured)",
        "num_orbits": 35,
        "k": 420,
        "n": 3676,
        "s": 119,
        "orbit_reps_min_int": reps12_int,
        "orbit_reps_min_coset_exponent_mod_4095": reps12_exp,
        "orbit_indices_in_step12_frob12_list": idx12,
        "Gamma_field_ints_order_as_in_step12": gamma12,
        "Gamma_field_ints_sorted": sorted(gamma12),
        "keep_convention": "keep = [p for p in range(4096) if p not in set(Gamma)] in ascending integer order",
        "isd_ub_weight": e12["isd_ub"],
        "isd_witness_keep_indices": e12["isd_wit"],
        "isd_witness_field_ints": [keep12[q] for q in e12["isd_wit"]],
    },
}

# --- 2. GF(2^13) ---
MOD13 = (1 << 13) | (1 << 4) | (1 << 3) | (1 << 1) | 1  # t^13 + t^4 + t^3 + t + 1
def mul13(a, b):
    res = 0
    while b:
        if b & 1:
            res ^= a
        a <<= 1
        if a & (1 << 13):
            a ^= MOD13
        b >>= 1
    return res

pows13 = [1] * 8191
for i in range(1, 8191):
    pows13[i] = mul13(pows13[i - 1], 2)
assert mul13(pows13[8190], 2) == 1 and len(set(pows13)) == 8191
log13 = {v: i for i, v in enumerate(pows13)}

seen13 = set()
frob13 = []
for x in range(1, 8192):
    if x in seen13:
        continue
    orb = []
    cur = x
    while cur not in seen13:
        seen13.add(cur)
        orb.append(cur)
        cur = mul13(cur, cur)
    if len(orb) == 13:
        frob13.append(orb)
assert len(frob13) == 630

d13 = json.loads((base / "certified_rm4_13_results.json").read_text())
e13 = [x for x in d13 if x["label"] == "RM4_13_frob13x75"][0]
idx13 = e13["chosen_frob13_orbits"]
reps13_int = [frob13[oi][0] for oi in idx13]
reps13_exp = sorted(min(log13[v] for v in frob13[oi]) for oi in idx13)
gamma13 = [p for oi in idx13 for p in frob13[oi]]
gamma13_set = set(gamma13)
keep13 = [p for p in range(8192) if p not in gamma13_set]

spec13 = {
    "label": "RM4_13_frob13x75",
    "parent_code": {
        "name": "RM(4, 13)",
        "N": 8192,
        "K": 1093,
        "description": "Binary Reed-Muller code RM(4, 13) evaluated on GF(2^13), 8-divisible (4+4+4 = 12 < 13)",
        "field": "GF(2^13) = F_2[t] / (t^13 + t^4 + t^3 + t + 1)",
        "mod_poly_int": MOD13,
        "mod_poly_hex": hex(MOD13),
        "primitive_element": "alpha = t (integer 2)",
        "int_to_field_convention": "integer x in [0, 8191] encodes sum_{i=0}^{12} ((x >> i) & 1) * alpha^i; column x of parent matrix evaluates at field element x",
        "rm4_basis": "all monomials of degree <= 4 in coordinate bits b_i(x) = (x >> i) & 1 for i = 0..12",
    },
    "puncturing": {
        "symmetry": "Frobenius x -> x^2 of order 13 (75 disjoint size-13 orbits, 0 and 1 not punctured)",
        "num_orbits": 75,
        "k": 975,
        "n": 7217,
        "s": 118,
        "orbit_reps_min_int": reps13_int,
        "orbit_reps_min_coset_exponent_mod_8191": reps13_exp,
        "orbit_indices_in_step11b_frob13_list": idx13,
        "Gamma_field_ints_order_as_in_step11b": gamma13,
        "Gamma_field_ints_sorted": sorted(gamma13),
        "keep_convention": "keep = [p for p in range(8192) if p not in set(Gamma)] in ascending integer order",
        "isd_ub_weight": e13["isd_ub"],
        "isd_witness_keep_indices": e13["isd_wit"],
        "isd_witness_field_ints": [keep13[q] for q in e13["isd_wit"]],
        "max_5flat_inter_heuristic": e13["max_5flat_inter"],
        "d_5flat_ub": e13["d_5flat_ub"],
    },
}

repro_py = '''"""
Standalone reproduction and exact verification for:
  1. EXT12_frob12x35: [[3676, 420]] (s = 119) from EXT12 [4096, 539]
  2. RM4_13_frob13x75: [[7217, 975]] (s = 118) from RM(4, 13) [8192, 1093]
Only requires numpy.
"""
import json
import pathlib
import time
import numpy as np

HERE = pathlib.Path(__file__).parent


def mul_gf2(a, b, mod, m):
    res = 0
    top = 1 << m
    while b:
        if b & 1:
            res ^= a
        a <<= 1
        if a & top:
            a ^= mod
        b >>= 1
    return res


def build_field(m, mod):
    n_nz = (1 << m) - 1
    pows = [1] * n_nz
    for i in range(1, n_nz):
        pows[i] = mul_gf2(pows[i - 1], 2, mod, m)
    assert mul_gf2(pows[-1], 2, mod, m) == 1 and len(set(pows)) == n_nz
    log = {v: i for i, v in enumerate(pows)}

    def pow_f(x, e):
        return 0 if x == 0 else pows[(log[x] * e) % n_nz]

    def tr_f(x):
        s = 0
        cur = x
        for _ in range(m):
            s ^= cur
            cur = mul_gf2(cur, cur, mod, m)
        return s & 1

    return pows, log, pow_f, tr_f


def orbit_from_int(x, m, mod):
    orb = []
    cur = x
    while cur not in orb:
        orb.append(cur)
        cur = mul_gf2(cur, cur, mod, m)
    return orb


def extract_punctured(M, Gamma):
    K, N = M.shape
    k = len(Gamma)
    Gset = set(Gamma)
    keep = [p for p in range(N) if p not in Gset]
    A_gam = M[:, Gamma].copy()
    A_kep = M[:, keep].copy()
    r = 0
    for c in range(k):
        nz = np.flatnonzero(A_gam[r:, c])
        assert len(nz) > 0, f"Rank drop at column {c}!"
        piv = r + int(nz[0])
        if piv != r:
            A_gam[[r, piv]] = A_gam[[piv, r]]
            A_kep[[r, piv]] = A_kep[[piv, r]]
        mask = A_gam[:, c] == 1
        mask[r] = False
        A_gam[mask] ^= A_gam[r]
        A_kep[mask] ^= A_kep[r]
        r += 1
    return A_kep[:k], A_kep[k:], keep


def pop_mat(X):
    x = X.copy()
    x = x - ((x >> np.uint64(1)) & np.uint64(0x5555555555555555))
    x = (x & np.uint64(0x3333333333333333)) + ((x >> np.uint64(2)) & np.uint64(0x3333333333333333))
    x = (x + (x >> np.uint64(4))) & np.uint64(0x0F0F0F0F0F0F0F0F)
    return np.sum((x * np.uint64(0x0101010101010101)) >> np.uint64(56), axis=-1).astype(np.int32)


def verify_code(label, G_L, G_S, keep, wit_keep, wit_field):
    t0 = time.time()
    k, n = G_L.shape
    s = G_S.shape[0]
    K = k + s
    assert [keep[q] for q in wit_keep] == wit_field
    G = np.vstack([G_L, G_S])
    nwords = (n + 63) // 64
    PG = np.zeros((K, nwords), dtype=np.uint64)
    for j in range(n):
        PG[G[:, j] == 1, j >> 6] |= (np.uint64(1) << np.uint64(j & 63))
    assert np.all(pop_mat(PG[:k]) % 8 == 7)
    assert np.all(pop_mat(PG[k:]) % 8 == 0)
    for a in range(K):
        assert np.all(pop_mat(PG[a + 1:] & PG[a]) % 4 == 0)
    e = np.zeros(n, dtype=np.uint8)
    e[wit_keep] = 1
    assert np.all((G_S @ e) % 2 == 0) and np.any((G_L @ e) % 2 == 1)
    print(
        f"[OK] {label}: [[{n}, {k}]] (s={s}) | ALL {K} linear & {K*(K-1)//2:,} quad Z_8 checks PASSED "
        f"| wt-{len(wit_keep)} logical-Z witness verified ({time.time()-t0:.2f}s)"
    )


# 1. EXT12_frob12x35
s12 = json.loads((HERE / "EXT12_frob12x35_spec.json").read_text())
MOD12 = s12["parent_code"]["mod_poly_int"]
pows12, log12, pow12, tr12 = build_field(12, MOD12)
pts12 = np.arange(4096, dtype=np.int32)
bits12 = [((pts12 >> i) & 1).astype(np.uint8) for i in range(12)]
rows12 = [np.ones(4096, dtype=np.uint8)] + bits12
for i in range(12):
    for j in range(i + 1, 12):
        rows12.append(bits12[i] & bits12[j])
for i in range(12):
    for j in range(i + 1, 12):
        bij = bits12[i] & bits12[j]
        for k in range(j + 1, 12):
            rows12.append(bij & bits12[k])
for e in s12["parent_code"]["extra_wt4_cyclotomic_coset_exponents"]:
    xe = [pow12(x, e) for x in range(4096)]
    for j in range(12):
        a = pows12[j]
        rows12.append(np.array([tr12(mul_gf2(a, xe[x], MOD12, 12)) for x in range(4096)], dtype=np.uint8))
M12 = np.vstack(rows12)
assert M12.shape == (539, 4096)

gamma12_from_int = [p for r in s12["puncturing"]["orbit_reps_min_int"] for p in orbit_from_int(r, 12, MOD12)]
gamma12_from_exp = [
    p for e in s12["puncturing"]["orbit_reps_min_coset_exponent_mod_4095"] for p in orbit_from_int(pows12[e], 12, MOD12)
]
assert set(gamma12_from_int) == set(gamma12_from_exp) == set(s12["puncturing"]["Gamma_field_ints_sorted"])
assert len(gamma12_from_int) == 420
GL12, GS12, keep12 = extract_punctured(M12, gamma12_from_int)
verify_code(
    "EXT12_frob12x35",
    GL12,
    GS12,
    keep12,
    s12["puncturing"]["isd_witness_keep_indices"],
    s12["puncturing"]["isd_witness_field_ints"],
)

# 2. RM4_13_frob13x75
s13 = json.loads((HERE / "RM4_13_frob13x75_spec.json").read_text())
MOD13 = s13["parent_code"]["mod_poly_int"]
pows13, log13, pow13, tr13 = build_field(13, MOD13)
pts13 = np.arange(8192, dtype=np.int32)
bits13 = [((pts13 >> i) & 1).astype(np.uint8) for i in range(13)]
rows13 = [np.ones(8192, dtype=np.uint8)] + bits13
for i in range(13):
    for j in range(i + 1, 13):
        rows13.append(bits13[i] & bits13[j])
for i in range(13):
    for j in range(i + 1, 13):
        bij = bits13[i] & bits13[j]
        for k in range(j + 1, 13):
            rows13.append(bij & bits13[k])
for i in range(13):
    for j in range(i + 1, 13):
        bij = bits13[i] & bits13[j]
        for k in range(j + 1, 13):
            bijk = bij & bits13[k]
            for l in range(k + 1, 13):
                rows13.append(bijk & bits13[l])
M13 = np.vstack(rows13)
assert M13.shape == (1093, 8192)

gamma13_from_int = [p for r in s13["puncturing"]["orbit_reps_min_int"] for p in orbit_from_int(r, 13, MOD13)]
gamma13_from_exp = [
    p for e in s13["puncturing"]["orbit_reps_min_coset_exponent_mod_8191"] for p in orbit_from_int(pows13[e], 13, MOD13)
]
assert set(gamma13_from_int) == set(gamma13_from_exp) == set(s13["puncturing"]["Gamma_field_ints_sorted"])
assert len(gamma13_from_int) == 975
GL13, GS13, keep13 = extract_punctured(M13, gamma13_from_int)
verify_code(
    "RM4_13_frob13x75",
    GL13,
    GS13,
    keep13,
    s13["puncturing"]["isd_witness_keep_indices"],
    s13["puncturing"]["isd_witness_field_ints"],
)
'''

readme_md = f"""# Exact Specification & Reproducible Bundle: `EXT12_frob12x35` and `RM4_13_frob13x75`

## 1. `EXT12_frob12x35` (`[[3676, 420]]`, `s = 119`)
- **Field:** `GF(2^12) = F_2[t] / (t^12 + t^6 + t^4 + t + 1)` (`MOD12 = 0x1053 = 4179`), primitive element `alpha = t` (integer `2`).
- **Bit / Column Convention:** Integer `x in [0, 4095]` represents `sum_{{i=0}}^{{11}} ((x >> i) & 1) * alpha^i`. Column `x` evaluates at field element `x`.
- **Parent Code `EXT12` (`[4096, 539]`, 8-divisible):**
  - `RM(3, 12)` (299 rows: all monomials of degree <= 3 in coordinate bits `b_i(x) = (x >> i) & 1`), PLUS
  - 20 weight-4 cyclotomic trace blocks (240 rows): for each `e` in `[23, 29, 43, 53, 71, 77, 83, 89, 101, 113, 139, 149, 163, 169, 197, 209, 275, 281, 293, 329]` and `j in 0..11`, row `x -> Tr_{{GF(2^12)/GF(2)}}(alpha^j * x^e)` (with `0^e = 0`).
- **35 Frobenius-12 Orbit Representatives (`x -> x^2`, 420 punctured points, zero subfield points, `0` kept):**
  - Minimal integer reps (`orbit_reps_min_int`): `{reps12_int}`
  - Minimal cyclotomic coset exponents `e mod 4095` (`alpha^e` generates the exact same 35 orbits): `{reps12_exp}`
  - Indices in `step12_certify_ext12_nonsubfield_champions.py` (`frob12`): `{idx12}`
- **Kept Coordinates (`n = 3676`):** `keep = [p for p in range(4096) if p not in Gamma]` in ascending integer order.

## 2. `RM4_13_frob13x75` (`[[7217, 975]]`, `s = 118`)
- **Field:** `GF(2^13) = F_2[t] / (t^13 + t^4 + t^3 + t + 1)` (`MOD13 = 0x201b = 8219`), primitive element `alpha = t` (integer `2`).
- **Bit / Column Convention:** Integer `x in [0, 8191]` represents `sum_{{i=0}}^{{12}} ((x >> i) & 1) * alpha^i`. Column `x` evaluates at field element `x`.
- **Parent Code `RM(4, 13)` (`[8192, 1093]`, 8-divisible):** All monomials of degree <= 4 in coordinate bits `b_i(x) = (x >> i) & 1`.
- **75 Frobenius-13 Orbit Representatives (`x -> x^2`, 975 punctured points, `0` and `1` kept):**
  - Minimal integer reps (`orbit_reps_min_int`): `{reps13_int}`
  - Minimal cyclotomic coset exponents `e mod 8191` (`alpha^e` generates the exact same 75 orbits): `{reps13_exp}`
  - Indices in `step11b_certify_rm4_13.py` (`frob13`): `{idx13}`
- **Kept Coordinates (`n = 7217`):** `keep = [p for p in range(8192) if p not in Gamma]` in ascending integer order.

## Verification
Run `python reproduce_and_verify.py` (or `py reproduce_and_verify.py` on Windows).
"""

zip_path = base / "EXT12_frob12x35_and_RM4_13_frob13x75.zip"
with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    zf.writestr("README.md", readme_md)
    zf.writestr("EXT12_frob12x35_spec.json", json.dumps(spec12, indent=2))
    zf.writestr("RM4_13_frob13x75_spec.json", json.dumps(spec13, indent=2))
    zf.writestr("reproduce_and_verify.py", repro_py)
    for fn in [
        "step12_certify_ext12_nonsubfield_champions.py",
        "step11b_certify_rm4_13.py",
        "certified_ext12_nonsubfield_results.json",
        "certified_rm4_13_results.json",
    ]:
        zf.write(base / fn, arcname=f"original_scripts/{fn}")

print(f"Created ZIP: {zip_path} ({zip_path.stat().st_size:,} bytes)")

with tempfile.TemporaryDirectory() as td:
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(td)
    res = subprocess.run(
        [sys.executable, str(pathlib.Path(td) / "reproduce_and_verify.py")],
        capture_output=True,
        text=True,
        check=True,
    )
    print(res.stdout)
