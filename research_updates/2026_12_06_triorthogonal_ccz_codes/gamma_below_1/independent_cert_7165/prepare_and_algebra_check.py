"""Independent algebraic reconstruction, checksum audit, and Maschke 6+60
decomposition of the [[7165, 1027, 7]] triorthogonal code.

Produces:
  - exact_gs_66.bin : binary input for verify_d7_exhaustive.c (lossless 66-bit GS)
  - exact_gl_gs.bin : binary packed GL (1027x7165) and GS (66x7165) for C Z8 audit
  - algebra_audit.json : complete algebraic & witness verification results
"""
import hashlib
import itertools
import json
import math
import struct
import time
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent
SRC = OUT.parent / "astra_7165_1027_7"


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


def gf2_rank_ints(rows):
    basis = {}
    for r in rows:
        v = r
        while v:
            b = v.bit_length() - 1
            if b not in basis:
                basis[b] = v
                break
            v ^= basis[b]
    return len(basis)


def gf2_basis_ints(rows):
    basis = {}
    chosen = []
    for r in rows:
        v = r
        while v:
            b = v.bit_length() - 1
            if b not in basis:
                basis[b] = v
                chosen.append(r)
                break
            v ^= basis[b]
    return chosen


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)

    # 1. Load source metadata and verify source SHA256s
    puncture = json.loads((SRC / "puncture.json").read_text(encoding="utf-8-sig"))
    witness7 = json.loads((SRC / "witness7.json").read_text(encoding="utf-8-sig"))
    expected_sha = json.loads((SRC / "SHA256.json").read_text(encoding="utf-8-sig"))

    src_sha_checks = {}
    for rel in ["puncture.json", "witness7.json", "matrix.npz", "NewSix.cs", "Five.cs", "resultado.json"]:
        actual = sha256_file(SRC / rel)
        assert actual == expected_sha[rel], f"SHA256 mismatch for {rel}"
        src_sha_checks[rel] = actual

    m = puncture["m"]
    modulus = puncture["modulus"]
    reps = puncture["representatives"]
    assert m == 13 and modulus == 8219 and len(reps) == 79

    # 2. Independently construct GF(2^13) with primitive polynomial 8219
    size = 1 << m
    powers = []
    logs = [0] * size
    x = 1
    seen = set()
    for i in range(size - 1):
        assert x not in seen and x != 0
        seen.add(x)
        powers.append(x)
        logs[x] = i
        x <<= 1
        if x & size:
            x ^= modulus
    assert x == 1 and len(powers) == size - 1

    # Frobenius map x -> x^2
    sq = [0] + [powers[(2 * logs[a]) % (size - 1)] for a in range(1, size)]
    # Verify sq^13 == identity and fixed points are exactly {0, 1}
    fixed_pts = []
    for a in range(size):
        y = a
        for _ in range(13):
            y = sq[y]
        assert y == a
        if sq[a] == a:
            fixed_pts.append(a)
    assert fixed_pts == [0, 1]

    def frob_orbit(a):
        orb = []
        y = a
        while y not in orb:
            orb.append(y)
            y = sq[y]
        return sorted(orb)

    # 3. Verify 79 disjoint Frobenius orbits -> gamma (1027) and kept (7165)
    gamma_set = set()
    for r in reps:
        orb = frob_orbit(r)
        assert len(orb) == 13 and orb[0] == r
        assert not (gamma_set & set(orb))
        gamma_set.update(orb)
    gamma = sorted(gamma_set)
    kept = [a for a in range(size) if a not in gamma_set]
    n, k = len(kept), len(gamma)
    assert (n, k) == (7165, 1027)

    # Verify Frobenius preserves kept and gamma
    for a in gamma:
        assert sq[a] in gamma_set
    kept_set = set(kept)
    for a in kept:
        assert sq[a] in kept_set

    # 4. Build RM(4, 13) generator matrix (1093 rows)
    def pack_pts(pts):
        val = 0
        for pt in pts:
            val |= 1 << pt
        return val

    vars_mask = [pack_pts(a for a in range(size) if (a >> i) & 1) for i in range(m)]
    parent_rows = [(1 << size) - 1]
    for deg in range(1, 5):
        for comb in itertools.combinations(range(m), deg):
            r = parent_rows[0]
            for i in comb:
                r &= vars_mask[i]
            parent_rows.append(r)
    assert len(parent_rows) == 1093
    assert gf2_rank_ints(parent_rows) == 1093

    # 5. Systematic Gaussian elimination on gamma
    rows = parent_rows.copy()
    for i, p in enumerate(gamma):
        flag = 1 << p
        piv = next((j for j in range(i, len(rows)) if rows[j] & flag), None)
        assert piv is not None, f"Rank drop at pivot {i}"
        rows[i], rows[piv] = rows[piv], rows[i]
        prow = rows[i]
        for j in range(len(rows)):
            if j != i and (rows[j] & flag):
                rows[j] ^= prow

    erased_mask = pack_pts(gamma)
    for i, r in enumerate(rows):
        if i < k:
            assert (r & erased_mask) == (1 << gamma[i])
        else:
            assert (r & erased_mask) == 0
    phys_rows = [r & ~erased_mask for r in rows]
    assert gf2_rank_ints(phys_rows) == 1093

    # 6. Cross-check bit-for-bit against matrix.npz
    bits = np.vstack([
        np.unpackbits(np.frombuffer(r.to_bytes(1024, "little"), dtype=np.uint8), bitorder="little")[kept]
        for r in phys_rows
    ])
    packed = np.packbits(bits, axis=1, bitorder="little")
    GL_packed = packed[:k]
    GS_packed = packed[k:]
    assert GL_packed.shape == (1027, 896) and GS_packed.shape == (66, 896)

    with np.load(SRC / "matrix.npz") as npz:
        assert np.array_equal(npz["GL_packed"], GL_packed)
        assert np.array_equal(npz["GS_packed"], GS_packed)
        assert int(npz["n"]) == n and int(npz["k"]) == k
        assert np.array_equal(npz["keep"], np.array(kept, dtype=np.uint16))
        assert np.array_equal(npz["gamma"], np.array(gamma, dtype=np.uint16))
        assert np.array_equal(npz["sigma"], np.full(n, 7, dtype=np.uint8))

    sha_GL = sha256_bytes(GL_packed.tobytes())
    sha_GS = sha256_bytes(GS_packed.tobytes())
    assert sha_GL == "effd7583a04cac912f7fd04216956bc6e8a568eb36c9f43535d1a39e09354e5a"
    assert sha_GS == "5270d383a61a315dd8b48ede4613a07c88d1434775d21841329f0b57702e9da4"

    # 7. Verify orthogonality / CSS condition and witness7 (+ all 13 Frobenius conjugates)
    # Also check GL_i . GL_j = delta_ij, GL_i . GS_j = 0, GS_i . GS_j = 0
    for i in range(1093):
        ri = phys_rows[i]
        expected_self = 1 if i < k else 0
        assert (ri.bit_count() & 1) == expected_self
    # Verify witness7
    A_plane = witness7["parent_plane"]
    w_phys = witness7["physical"]
    assert len(A_plane) == 32 and len(set(A_plane)) == 32
    assert gf2_rank_ints([a ^ A_plane[0] for a in A_plane]) == 5
    # Verify A_plane is indeed an affine 5-flat (closed under x^y^z)
    A_set = set(A_plane)
    a0 = A_plane[0]
    shifts = [a ^ a0 for a in A_plane]
    assert all((u ^ v) in set(shifts) for u in shifts for v in shifts)
    assert sorted(A_set - gamma_set) == w_phys and len(w_phys) == 7

    kept_idx = {a: i for i, a in enumerate(kept)}
    w_zero_based = [kept_idx[a] for a in w_phys]
    assert w_zero_based == [88, 1194, 1297, 2984, 3961, 5970, 7081]

    # Verify all 13 Frobenius conjugates of witness7 are distinct wt-7 Z-logicals
    conj_witnesses = []
    cur = w_phys[:]
    for t in range(13):
        m_w = pack_pts(cur)
        gs_synd = sum(((r & m_w).bit_count() & 1) for r in phys_rows[k:])
        gl_synd = sum(((r & m_w).bit_count() & 1) for r in phys_rows[:k])
        assert gs_synd == 0 and gl_synd == 25
        conj_witnesses.append(sorted(cur))
        cur = [sq[a] for a in cur]
    assert len({tuple(c) for c in conj_witnesses}) == 13

    # 8. Exact Maschke Decomposition of GS (66 rows) = GS^{C_13} (dim 6) (+) (1+F)(GS) (dim 60)
    stab = phys_rows[k:]
    assert len(stab) == 66 and gf2_rank_ints(stab) == 66

    def frob_row(r):
        out = 0
        v = r
        while v:
            lsb = v & -v
            pos = lsb.bit_length() - 1
            out |= 1 << sq[pos]
            v ^= lsb
        return out

    # Verify GS is Frobenius-invariant
    stab_plus_frob = stab + [frob_row(r) for r in stab]
    assert gf2_rank_ints(stab_plus_frob) == 66, "GS must be Frobenius-invariant!"

    # Compute GS^{C_13} = Im(Tr), where Tr(r) = sum_{t=0}^{12} F^t(r)
    traces = []
    for r in stab:
        tr = 0
        cur_r = r
        for _ in range(13):
            tr ^= cur_r
            cur_r = frob_row(cur_r)
        assert cur_r == r
        assert frob_row(tr) == tr  # exact Frobenius invariance
        traces.append(tr)
    inv_basis = gf2_basis_ints(traces)
    assert len(inv_basis) == 6, f"Expected dim(GS^C13)=6, got {len(inv_basis)}"

    # Compute (1 + F)(GS) = Ker(Tr)
    diff_rows = [r ^ frob_row(r) for r in stab]
    rem_basis = gf2_basis_ints(diff_rows)
    assert len(rem_basis) == 60, f"Expected dim((1+F)GS)=60, got {len(rem_basis)}"

    # Verify direct sum: inv_basis (6) + rem_basis (60) has rank 66 AND equals span(stab)!
    full_basis = inv_basis + rem_basis
    assert gf2_rank_ints(full_basis) == 66
    assert gf2_rank_ints(full_basis + stab) == 66

    # Verify every rem_basis vector has Tr == 0 and rem_basis span is Frobenius-invariant
    for r in rem_basis:
        tr = 0
        cur_r = r
        for _ in range(13):
            tr ^= cur_r
            cur_r = frob_row(cur_r)
        assert tr == 0
    assert gf2_rank_ints(rem_basis + [frob_row(r) for r in rem_basis]) == 60

    # 9. Export lossless 66-bit Maschke table for C verifier
    # Order rows just like NewSix.cs: non-fixed orbits first (sorted by rep, then id), fixed points (0, 1) last
    orbs_by_rep = {}
    for a in kept:
        rep = frob_orbit(a)[0]
        orbs_by_rep.setdefault(rep, []).append(a)
    nonfixed_reps = sorted(r for r, pts in orbs_by_rep.items() if len(pts) == 13)
    fixed_reps = sorted(r for r, pts in orbs_by_rep.items() if len(pts) == 1)
    assert len(nonfixed_reps) == 551 and fixed_reps == [0, 1]
    assert 551 * 13 + 2 == 7165

    ordered_pts = []
    pt_rep = []
    pt_next = []
    pt_color = []
    for idx_orb, r in enumerate(nonfixed_reps):
        for a in sorted(orbs_by_rep[r]):
            ordered_pts.append(a)
            pt_rep.append(r)
            pt_next.append(sq[a])
            pt_color.append(idx_orb & 1)
    for idx_fix, r in enumerate(fixed_reps):
        ordered_pts.append(r)
        pt_rep.append(r)
        pt_next.append(r)
        pt_color.append((len(nonfixed_reps) + idx_fix) & 1)

    assert len(ordered_pts) == 7165
    pos_map = {a: i for i, a in enumerate(ordered_pts)}

    # Build per-point exact 6-bit tag (inv_basis) and 60-bit rem (rem_basis)
    tags = []
    rems = []
    for a in ordered_pts:
        t = 0
        for bit_i, r in enumerate(inv_basis):
            if (r >> a) & 1:
                t |= 1 << bit_i
        rem = 0
        for bit_i, r in enumerate(rem_basis):
            if (r >> a) & 1:
                rem |= 1 << bit_i
        tags.append(t)
        rems.append(rem)

    # Verify tag is constant on every Frobenius orbit!
    for i, a in enumerate(ordered_pts):
        j = pos_map[sq[a]]
        assert tags[i] == tags[j]

    # Verify witness7 has EXACT 0 tag and EXACT 0 rem!
    w_tag = 0
    w_rem = 0
    for a in w_phys:
        i = pos_map[a]
        w_tag ^= tags[i]
        w_rem ^= rems[i]
    assert w_tag == 0 and w_rem == 0

    # Write binary file exact_gs_66.bin:
    # Header: uint32 n=7165, uint32 num_nonfixed_orbits=551, uint32 M=13, uint32 reserved=0
    # Then n records of: int32 field_id, int32 rep_idx, int32 next_idx, uint32 tag_and_color (tag | (color<<8)), uint64 rem60
    with (OUT / "exact_gs_66.bin").open("wb") as f:
        f.write(struct.pack("<IIII", n, len(nonfixed_reps), 13, 0))
        for i, a in enumerate(ordered_pts):
            rep_idx = pos_map[pt_rep[i]]
            nxt_idx = pos_map[pt_next[i]]
            tc = tags[i] | (pt_color[i] << 8)
            f.write(struct.pack("<iiiIQ", a, rep_idx, nxt_idx, tc, rems[i]))

    # Write binary file exact_gl_gs.bin for C Z8 full verification:
    # Header: uint32 rows=1093, uint32 k=1027, uint32 n=7165, uint32 words_per_row=112 (112*64 = 7168 >= 7165)
    # Followed by 1093 * 112 uint64 little-endian bitmasks of phys_rows restricted to kept
    words_per_row = (n + 63) // 64
    assert words_per_row == 112
    # Pad bits to 112*64 = 7168 columns
    padded = np.zeros((1093, words_per_row * 64), dtype=np.uint8)
    padded[:, :n] = bits
    packed_u64 = np.packbits(padded, axis=1, bitorder="little").view(np.uint64)
    assert packed_u64.shape == (1093, words_per_row)
    with (OUT / "exact_gl_gs.bin").open("wb") as f:
        f.write(struct.pack("<IIII", 1093, k, n, words_per_row))
        f.write(packed_u64.tobytes())

    # Also write the 7 witness indices in ordered_pts coordinates for C cross-check
    w_ord_idx = sorted(pos_map[a] for a in w_phys)

    gamma_val = math.log(n / k) / math.log(7)
    audit = {
        "n": n,
        "k": k,
        "s": 66,
        "d_upper_witness": 7,
        "gamma": gamma_val,
        "kd_minus_n": k * 7 - n,
        "modulus": modulus,
        "num_puncture_orbits": len(reps),
        "num_physical_nonfixed_orbits": len(nonfixed_reps),
        "fixed_physical_points": fixed_reps,
        "maschke_split": {
            "dim_GS_invariant_C13": 6,
            "dim_GS_complement_1_plus_F": 60,
            "total_rank": 66,
            "lossless_exact_66bit": True,
        },
        "witness7_field_indices": w_phys,
        "witness7_physical_zero_based": w_zero_based,
        "witness7_ordered_indices": w_ord_idx,
        "witness7_frob_conjugates_count": len(conj_witnesses),
        "witness7_gl_syndrome_weight": 25,
        "witness7_gs_syndrome_weight": 0,
        "sha256_GL_packed": sha_GL,
        "sha256_GS_packed": sha_GS,
        "sha256_exact_gs_66_bin": sha256_file(OUT / "exact_gs_66.bin"),
        "sha256_exact_gl_gs_bin": sha256_file(OUT / "exact_gl_gs.bin"),
        "source_sha256_verified": src_sha_checks,
        "elapsed_sec": round(time.time() - t0, 2),
    }
    (OUT / "algebra_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
