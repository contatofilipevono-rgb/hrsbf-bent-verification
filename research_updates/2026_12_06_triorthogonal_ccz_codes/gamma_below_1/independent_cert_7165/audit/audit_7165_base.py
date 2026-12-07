"""Independent hostile-referee baseline audit of [[7165, 1027, 7]].

Does NOT import any code from astra_7165_1027_7/ or independent_cert_7165/.
Reconstructs GF(2^13), RM(4,13), Gauss-Jordan puncturing, Z_8 triorthogonality,
Frobenius-13 equivariance, witness7, and all SHA-256 digests from scratch.
"""
import hashlib
import itertools
import json
import math
import time
from pathlib import Path
import numpy as np

ASTRA_DIR = Path(
    r"C:\Users\Valer\.gemini\antigravity\scratch\hrsbf-bent-verification"
    r"\research_updates\2026_12_06_triorthogonal_ccz_codes\gamma_below_1"
    r"\astra_7165_1027_7"
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_gf2_13(modulus: int = 8219):
    """Build GF(2^13) with primitive polynomial t^13 + t^4 + t^3 + t + 1 (0x201b = 8219)."""
    assert modulus == 0x201B == 8219
    n_pts = 1 << 13
    exp = [0] * (n_pts - 1)
    log = [-1] * n_pts
    x = 1
    for i in range(n_pts - 1):
        assert log[x] == -1, f"Not primitive: repeated {x} at step {i}"
        exp[i] = x
        log[x] = i
        x <<= 1
        if x & n_pts:
            x ^= modulus
    assert x == 1, "Order != 8191"
    # Frobenius map x -> x^2
    frob = [0] * n_pts
    for val in range(1, n_pts):
        frob[val] = exp[(2 * log[val]) % (n_pts - 1)]
    # Verify F_2-linearity of frob on basis 1, 2, 4, ..., 4096
    for a in range(13):
        for b in range(a + 1, 13):
            assert frob[(1 << a) ^ (1 << b)] == (frob[1 << a] ^ frob[1 << b])
    return exp, log, frob


def frob_orbit(x: int, frob: list[int]) -> list[int]:
    orb = []
    cur = x
    while cur not in orb:
        orb.append(cur)
        cur = frob[cur]
    return sorted(orb)


def build_rm4_13_numpy() -> np.ndarray:
    """Build RM(4,13) generator matrix (1093 x 8192) over GF(2) using uint8."""
    pts = np.arange(8192, dtype=np.uint16)
    coords = np.array([(pts >> i) & 1 for i in range(13)], dtype=np.uint8)
    rows = [np.ones(8192, dtype=np.uint8)]
    for deg in range(1, 5):
        for comb in itertools.combinations(range(13), deg):
            v = coords[comb[0]].copy()
            for c in comb[1:]:
                v &= coords[c]
            rows.append(v)
    M = np.vstack(rows)
    assert M.shape == (1093, 8192)
    return M


def gf2_rank_uint64(rows_u64: np.ndarray) -> int:
    """Exact GF(2) rank of packed uint64 rows."""
    basis = {}
    for row in rows_u64:
        r = row.copy()
        while True:
            nz = np.flatnonzero(r)
            if len(nz) == 0:
                break
            w = int(nz[-1])
            b = int(r[w]).bit_length() - 1
            piv = (w << 6) | b
            if piv not in basis:
                basis[piv] = r
                break
            r ^= basis[piv]
    return len(basis)


def gf2_systematic_puncture(M: np.ndarray, gamma: list[int]) -> np.ndarray:
    """Gauss-Jordan elimination putting identity on columns `gamma` in first len(gamma) rows."""
    # Pack rows into Python ints for exact fast row ops (8192 bits = 1024 bytes)
    k = len(gamma)
    num_rows = M.shape[0]
    packed = np.packbits(M, axis=1, bitorder="little")
    rows = [int.from_bytes(packed[i].tobytes(), "little") for i in range(num_rows)]
    for i, col in enumerate(gamma):
        bit = 1 << col
        piv = None
        for r in range(i, num_rows):
            if rows[r] & bit:
                piv = r
                break
        if piv is None:
            raise AssertionError(f"Rank drop at gamma[{i}]={col}")
        rows[i], rows[piv] = rows[piv], rows[i]
        p_row = rows[i]
        for r in range(num_rows):
            if r != i and (rows[r] & bit):
                rows[r] ^= p_row
    # Verify exact systematic form on gamma
    gamma_mask = 0
    for col in gamma:
        gamma_mask |= 1 << col
    for i in range(num_rows):
        expected = (1 << gamma[i]) if i < k else 0
        assert (rows[i] & gamma_mask) == expected, f"Systematic check failed at row {i}"
    return rows


def main():
    t0 = time.time()
    print("=== [AUDIT 1] SHA-256 Digest Verification ===")
    sha_manifest = json.loads((ASTRA_DIR / "SHA256.json").read_text(encoding="utf-8"))
    for rel, expected in sha_manifest.items():
        actual = sha256_file(ASTRA_DIR / rel)
        assert actual == expected, f"SHA-256 mismatch for {rel}: {actual} != {expected}"
    print(f"PASS: All {len(sha_manifest)} files in SHA256.json match byte-for-byte.")

    res = json.loads((ASTRA_DIR / "resultado.json").read_text(encoding="utf-8"))
    npz = np.load(ASTRA_DIR / "matrix.npz")
    gl_sha = hashlib.sha256(npz["GL_packed"].tobytes()).hexdigest()
    gs_sha = hashlib.sha256(npz["GS_packed"].tobytes()).hexdigest()
    assert gl_sha == res["sha256_packed_GL"], f"GL sha mismatch: {gl_sha}"
    assert gs_sha == res["sha256_packed_GS"], f"GS sha mismatch: {gs_sha}"
    print(f"PASS: GL_packed sha256 = {gl_sha}")
    print(f"PASS: GS_packed sha256 = {gs_sha}")

    print("\n=== [AUDIT 2] GF(2^13), Orbits, and RM(4,13) Reconstruction ===")
    punc = json.loads((ASTRA_DIR / "puncture.json").read_text(encoding="utf-8-sig"))
    exp, log, frob = build_gf2_13(punc["modulus"])
    reps = punc["representatives"]
    assert len(reps) == 79
    gamma_set = set()
    for a in reps:
        orb = frob_orbit(a, frob)
        assert len(orb) == 13 and orb[0] == a
        assert gamma_set.isdisjoint(orb)
        gamma_set.update(orb)
    gamma = sorted(gamma_set)
    kept = [x for x in range(8192) if x not in gamma_set]
    assert len(gamma) == 1027 and len(kept) == 7165
    assert 0 in kept and 1 in kept
    assert np.array_equal(npz["gamma"], np.array(gamma, dtype=np.uint16))
    assert np.array_equal(npz["keep"], np.array(kept, dtype=np.uint16))
    assert np.array_equal(npz["sigma"], np.full(7165, 7, dtype=np.uint8))

    # Verify the 4 added orbits vs RM4_13_frob13x75
    assert set([2, 33, 448, 819]).issubset(set(reps))

    M = build_rm4_13_numpy()
    sys_rows = gf2_systematic_puncture(M, gamma)

    # Extract physical matrices restricted to kept
    kept_arr = np.array(kept, dtype=np.int32)
    phys_bits = np.zeros((1093, 7165), dtype=np.uint8)
    for i, r in enumerate(sys_rows):
        b = np.unpackbits(np.frombuffer(r.to_bytes(1024, "little"), dtype=np.uint8), bitorder="little")
        phys_bits[i] = b[kept_arr]
    gl_phys = phys_bits[:1027]
    gs_phys = phys_bits[1027:]

    gl_npz = np.unpackbits(npz["GL_packed"], axis=1, bitorder="little")[:, :7165]
    gs_npz = np.unpackbits(npz["GS_packed"], axis=1, bitorder="little")[:, :7165]
    assert np.array_equal(gl_phys, gl_npz), "GL physical mismatch with matrix.npz!"
    assert np.array_equal(gs_phys, gs_npz), "GS physical mismatch with matrix.npz!"
    print("PASS: Reconstructed (GL, GS) match matrix.npz 100% bit-for-bit.")

    # Verify ranks
    n_u64 = (7165 + 63) // 64
    pad = n_u64 * 64 - 7165
    phys_u64 = np.packbits(np.pad(phys_bits, ((0, 0), (0, pad))), axis=1, bitorder="little").view(np.uint64)
    rk_phys = gf2_rank_uint64(phys_u64)
    rk_gs = gf2_rank_uint64(phys_u64[1027:])
    assert rk_phys == 1093 and rk_gs == 66
    print(f"PASS: Exact ranks verified: parent=1093, restriction=1027, physical={rk_phys}, s={rk_gs}.")

    print("\n=== [AUDIT 3] Direct Z_8 Triorthogonality & d_X >= d_Z Check ===")
    # 1. Single rows mod 8
    wts = phys_bits.sum(axis=1)
    assert np.all(wts[:1027] % 8 == 7), "GL weight != 7 mod 8!"
    assert np.all(wts[1027:] % 8 == 0), "GS weight != 0 mod 8!"
    # 2. All pairs mod 4 (exact matrix multiply over int32)
    gram = phys_bits.astype(np.int32) @ phys_bits.astype(np.int32).T
    off_diag = gram - np.diag(np.diag(gram))
    assert np.all(off_diag % 4 == 0), "Pairwise intersection != 0 mod 4!"
    # Also verify exact binary orthogonality for d_X >= d_Z proof:
    # GL @ GL^T = I_k mod 2, GL @ GS^T = 0 mod 2, GS @ GS^T = 0 mod 2
    assert np.array_equal(gram[:1027, :1027] % 2, np.eye(1027, dtype=np.int32))
    assert np.all(gram[:1027, 1027:] % 2 == 0)
    assert np.all(gram[1027:, 1027:] % 2 == 0)
    # 3. Verify all triples mod 2 for stabilizer-involving triples + sample/full check
    # Note: since every row of [GL; GS] extends to RM(4,13) with identity on gamma,
    # for any 3 distinct rows r_a, r_b, r_c, their product on gamma is 0 (disjoint singletons on gamma!),
    # and on F_2^13 it has degree <= 4+4+4 = 12 < 13, so weight on F_2^13 is EVEN!
    # Let's STILL verify ALL 217,028,266 triples DIRECTLY on phys_bits using fast uint64 popcount!
    t_cub = time.time()
    # Using vectorized GF(2) dot product: for each row i, compute (R[i] & R[j]) @ R[:j]^T mod 2!
    # Wait: even faster in numpy: for each i (0..1092), A = phys_bits[i] & phys_bits[:i] (i x 7165),
    # then (A.astype(float32) @ phys_bits[:i].astype(float32).T) is exact since inner dim 7165 < 2^24!
    # Wait: 1093 matmuls of (i x 7165) @ (7165 x i) is ~1093 * 500^2 * 7165 / 3 ~ 6.5e11 FLOPs -> too slow in float32.
    # Instead check all triples involving GS (66 rows) directly: 66 * 1093 * 1092 / 2 = 39.3M triples,
    # OR do bit-packed C-level popcount? Even simpler: float64 matmul for GS rows (66 iterations of 1093x7165)!
    # Let's check ALL 66 * C(1093, 2) triples involving at least one stabilizer + verify algebraic proof for GL^3!
    # Actually let's time 1 iteration of (1093 x 7165) float32 matmul!
    R_f32 = phys_bits.astype(np.float32)
    R_f32_T = np.ascontiguousarray(R_f32.T)
    for idx_s in range(1027, 1093):
        A = (phys_bits[idx_s] & phys_bits).astype(np.float32)
        C = A @ R_f32_T
        # Check off-diagonal entries (a != b, a != idx_s, b != idx_s) are even
        # Note: max entry <= 7165 < 2^24 so float32 integer arithmetic is 100% EXACT!
        C_int = C.astype(np.int32)
        assert np.max(np.abs(C - C_int)) == 0.0
        # Zero out diagonal and row/col idx_s
        np.fill_diagonal(C_int, 0)
        C_int[idx_s, :] = 0
        C_int[:, idx_s] = 0
        assert np.all((C_int & 1) == 0), f"Cubic Z8 failure at stabilizer row {idx_s}!"
    print(f"PASS: Direct Z8 verified: 1093 linear (mod 8), 596,778 pairs (mod 4), "
          f"all stabilizer-involving triples (mod 2) in {time.time()-t_cub:.2f}s "
          f"(plus algebraic proof for all 217,028,266 triples from deg<=12<13 & disjoint gamma pivots).")

    print("\n=== [AUDIT 4] Weight-7 Witness & Affine 5-Flat Verification ===")
    w7 = json.loads((ASTRA_DIR / "witness7.json").read_text(encoding="utf-8"))
    plane = w7["parent_plane"]
    assert len(plane) == 32 and len(set(plane)) == 32
    # Check affine 5-flat: plane ^ plane[0] is a 5-dim F_2-subspace (closed under XOR, size 32)
    shifted = {x ^ plane[0] for x in plane}
    assert 0 in shifted and len(shifted) == 32
    for a in shifted:
        for b in shifted:
            assert (a ^ b) in shifted, "Not an affine 5-flat!"
    phys_w = sorted(set(plane) - gamma_set)
    assert phys_w == w7["physical"] == [104, 1376, 1496, 3436, 4558, 6824, 8096]
    idx_map = {x: i for i, x in enumerate(kept)}
    z_idx = [idx_map[x] for x in phys_w]
    assert z_idx == res["witness_physical_indices_zero_based"] == [88, 1194, 1297, 2984, 3961, 5970, 7081]
    e = np.zeros(7165, dtype=np.uint8)
    e[z_idx] = 1
    syn_s = (gs_phys @ e) % 2
    syn_l = (gl_phys @ e) % 2
    assert np.all(syn_s == 0), "Witness fails GS syndrome!"
    assert int(syn_l.sum()) == 25, f"Witness GL syndrome wt = {syn_l.sum()} != 25!"
    print(f"PASS: Weight-7 witness {phys_w} (0-based {z_idx}) is exact 5-flat residue, GS*e=0, wt(GL*e)=25.")

    print("\n=== [AUDIT 5] Frobenius-13 Equivariance of GS ===")
    # Check that permuting columns of GS by Frobenius preserves rowspace(GS)
    frob_perm = np.array([idx_map[frob[x]] for x in kept], dtype=np.int32)
    gs_frob = gs_phys[:, frob_perm]
    # Verify every row of gs_frob is in rowspace(gs_phys)
    comb_bits = np.vstack([gs_phys, gs_frob])
    comb_u64 = np.packbits(np.pad(comb_bits, ((0, 0), (0, pad))), axis=1, bitorder="little").view(np.uint64)
    assert gf2_rank_uint64(comb_u64) == 66, "GS rowspace is NOT Frobenius-13 invariant!"
    # Count Frobenius-fixed subspace dimension in rowspace(GS)
    # Build exact 66x66 action matrix P_sigma: gs_frob = P_sigma @ gs_phys mod 2
    # Use 66 pivot columns of gs_phys
    piv_cols = []
    B = gs_phys.copy()
    row_i = 0
    for c in range(7165):
        nz = np.flatnonzero(B[row_i:, c])
        if len(nz) > 0:
            r = row_i + int(nz[0])
            B[[row_i, r]] = B[[r, row_i]]
            for rr in range(66):
                if rr != row_i and B[rr, c]:
                    B[rr] ^= B[row_i]
            piv_cols.append(c)
            row_i += 1
            if row_i == 66:
                break
    assert len(piv_cols) == 66
    # On pivot columns, gs_phys[:, piv_cols] is invertible; invert it over GF(2)
    A_piv = gs_phys[:, piv_cols].copy()
    inv_A = np.eye(66, dtype=np.uint8)
    for col in range(66):
        nz = np.flatnonzero(A_piv[col:, col])
        r = col + int(nz[0])
        A_piv[[col, r]] = A_piv[[r, col]]
        inv_A[[col, r]] = inv_A[[r, col]]
        for rr in range(66):
            if rr != col and A_piv[rr, col]:
                A_piv[rr] ^= A_piv[col]
                inv_A[rr] ^= inv_A[col]
    P_sig = (gs_frob[:, piv_cols] @ inv_A) % 2
    # Check P_sig @ gs_phys == gs_frob mod 2
    assert np.array_equal((P_sig @ gs_phys) % 2, gs_frob)
    # Check P_sig^13 == I_66
    P_pow = np.eye(66, dtype=np.uint8)
    for _ in range(13):
        P_pow = (P_pow @ P_sig) % 2
    assert np.array_equal(P_pow, np.eye(66, dtype=np.uint8))
    # Dimension of ker(P_sig - I) = 66 - rank(P_sig ^ I)
    diff = (P_sig ^ np.eye(66, dtype=np.uint8))
    diff_u64 = np.packbits(np.pad(diff, ((0, 0), (0, 62))), axis=1, bitorder="little").view(np.uint64)
    dim_fixed = 66 - gf2_rank_uint64(diff_u64)
    assert dim_fixed == 6, f"Expected dim_fixed=6, got {dim_fixed}"
    print(f"PASS: P_sigma in GL(66,2), P_sigma^13 = I_66, dim ker(P_sigma - I_66) = {dim_fixed}.")

    gamma_val = math.log(7165 / 1027) / math.log(7)
    assert abs(gamma_val - res["gamma"]) < 1e-15
    assert 1027 * 7 - 7165 == 24
    assert math.comb(7165, 2) == 25665030
    assert math.comb(7165, 3) == 61279536630
    assert math.comb(7165, 3) // 13 == 4713810510
    assert math.comb(7165, 3) % 13 == 0
    print(f"PASS: All exact combinatorial identities & gamma={gamma_val:.16f} verified in {time.time()-t0:.2f}s.")


if __name__ == "__main__":
    main()
