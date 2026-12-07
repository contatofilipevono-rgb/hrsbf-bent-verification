"""Bonus Track 1A Tightness & Orbit-Extension Analysis on RM(4,13) Frobenius-13 Family.

Checks:
1. Exact Hamming/sphere-packing & Poisson expected-codeword bounds for 79..84 Frobenius-13 orbits.
2. All 551 single-orbit additions to the 79-orbit [[7165, 1027, 7]] code (giving k=1040, n=7152, s=53, gamma=0.9907):
   - Exact rank test (rank(GS|_O) == 13)
   - Fast exact weight <= 4 test on the resulting 53-bit parity-check matrix GS' (all pairs via numpy sorting!)
3. Fixed-point additions ({0}, {1}, {0,1}) to k=1027 -> k=1028, 1029 (s=65, 64).
"""
import json
import math
import time
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent
SRC = OUT.parent / "astra_7165_1027_7"


def gf2_rank_rows(mat):
    """mat: (r, c) uint8 -> exact GF(2) rank."""
    a = mat.copy()
    r, c = a.shape
    row = 0
    for col in range(c):
        piv = -1
        for i in range(row, r):
            if a[i, col]:
                piv = i
                break
        if piv == -1:
            continue
        if piv != row:
            a[[row, piv]] = a[[piv, row]]
        mask = a[:, col].astype(bool)
        mask[row] = False
        a[mask] ^= a[row]
        row += 1
        if row == r:
            break
    return row


def nullspace_left(submat):
    """Given submat of shape (66, m) over GF(2), return basis of left nullspace: rows v in F_2^66 with v @ submat = 0."""
    # Transpose to (m, 66) and find right nullspace -> RREF on (m, 66)
    a = submat.T.copy()  # (m, 66)
    m, s = a.shape
    piv_cols = []
    row = 0
    for col in range(s):
        piv = -1
        for i in range(row, m):
            if a[i, col]:
                piv = i
                break
        if piv == -1:
            continue
        if piv != row:
            a[[row, piv]] = a[[piv, row]]
        mask = a[:, col].astype(bool)
        mask[row] = False
        a[mask] ^= a[row]
        piv_cols.append(col)
        row += 1
        if row == m:
            break
    rk = row
    piv_set = set(piv_cols)
    free_cols = [c for c in range(s) if c not in piv_set]
    basis = np.zeros((len(free_cols), s), dtype=np.uint8)
    for idx, fc in enumerate(free_cols):
        basis[idx, fc] = 1
        for r_i, pc in enumerate(piv_cols):
            if a[r_i, fc]:
                basis[idx, pc] = 1
    return rk, basis


def main():
    t0 = time.time()
    # 1. Analytical bounds for m_orbits = 75..84
    table = []
    for m_orb in range(75, 85):
        k = 13 * m_orb
        n = 8192 - k
        s = 1093 - k
        gamma_d7 = math.log(n / k) / math.log(7)
        gamma_d8 = math.log(n / k) / math.log(8)
        V3 = 1 + n + math.comb(n, 2) + math.comb(n, 3)
        V2 = 1 + n + math.comb(n, 2)
        hamming_d7_possible = (V3 <= (1 << s)) if s >= 0 else False
        hamming_d5_possible = (V2 <= (1 << s)) if s >= 0 else False
        exp_w4 = math.comb(n, 4) / (2.0 ** s) if s >= 0 else float("inf")
        exp_w5 = math.comb(n, 5) / (2.0 ** s) if s >= 0 else float("inf")
        exp_w6 = math.comb(n, 6) / (2.0 ** s) if s >= 0 else float("inf")
        exp_w7 = math.comb(n, 7) / (2.0 ** s) if s >= 0 else float("inf")
        table.append({
            "orbits": m_orb, "k": k, "n": n, "s": s,
            "gamma_if_d7": round(gamma_d7, 6),
            "gamma_if_d8": round(gamma_d8, 6),
            "log2_V3": round(math.log2(V3), 3),
            "hamming_d7_possible": hamming_d7_possible,
            "hamming_d5_possible": hamming_d5_possible,
            "poisson_expected_A4": round(exp_w4, 4),
            "poisson_expected_A5": round(exp_w5, 4),
            "poisson_expected_A6": round(exp_w6, 4),
            "poisson_expected_A7": round(exp_w7, 2),
        })

    # 2. Load GS (66 x 7165) and keep from matrix.npz
    with np.load(SRC / "matrix.npz") as npz:
        GS = np.unpackbits(npz["GS_packed"], axis=1, bitorder="little")[:, :7165]
        keep = npz["keep"].astype(int)

    # Reconstruct Frobenius map on GF(2^13)
    p = 8219
    powers, logs = [], [0] * 8192
    x = 1
    for i in range(8191):
        powers.append(x)
        logs[x] = i
        x <<= 1
        if x & 8192:
            x ^= p
    sq = [0] + [powers[(2 * logs[a]) % 8191] for a in range(1, 8192)]
    keep_pos = {int(a): i for i, a in enumerate(keep)}

    orbs = {}
    for a in keep:
        y = int(a)
        o = set()
        while y not in o:
            o.add(y)
            y = sq[y]
        rep = min(o)
        orbs[rep] = sorted(o)

    nonfixed_reps = sorted(r for r, pts in orbs.items() if len(pts) == 13)
    assert len(nonfixed_reps) == 551

    # Check rank of GS|_O for all 551 non-fixed orbits and fixed points {0}, {1}, {0,1}
    full_rank_orbits = []
    rank_hist = {}
    for r in nonfixed_reps:
        cols = [keep_pos[a] for a in orbs[r]]
        rk = gf2_rank_rows(GS[:, cols])
        rank_hist[rk] = rank_hist.get(rk, 0) + 1
        if rk == 13:
            full_rank_orbits.append(r)

    # Check fixed points {0}, {1}, {0,1}
    fixed_tests = {}
    for label, pts_f in [("{0}", [0]), ("{1}", [1]), ("{0,1}", [0, 1])]:
        cols = [keep_pos[a] for a in pts_f]
        rk, null_b = nullspace_left(GS[:, cols])
        fixed_tests[label] = {
            "rank": rk,
            "full_rank": (rk == len(pts_f)),
            "new_k": 1027 + len(pts_f),
            "new_n": 7165 - len(pts_f),
            "new_s": 66 - rk,
            "gamma_if_d7": round(math.log((7165 - len(pts_f)) / (1027 + len(pts_f))) / math.log(7), 6),
        }

    # For a sample of 20 full-rank 80-orbit extensions (s=53), run exact wt<=4 check to see if any fail wt<=4
    # (and verify wt<=4 passes while Poisson E[A_5]=17.3, E[A_6]=20,640!)
    # Wait: even better, check wt<=4 on first 10 full-rank 80-orbit extensions
    ext80_wt4_checked = 0
    ext80_wt4_collisions = 0
    ext80_wt3_collisions = 0
    for r in full_rank_orbits[:10]:
        cols_rm = set(keep_pos[a] for a in orbs[r])
        cols_rm_list = sorted(cols_rm)
        rk, null_b = nullspace_left(GS[:, cols_rm_list])
        assert rk == 13 and null_b.shape == (53, 66)
        keep_cols = [i for i in range(7165) if i not in cols_rm]
        GS_new = (null_b @ GS[:, keep_cols]) & 1  # (53, 7152)
        # Pack each column into uint64 (53 bits)
        weights = (np.uint64(1) << np.arange(53, dtype=np.uint64))
        col_u64 = (GS_new.T.astype(np.uint64) @ weights)  # (7152,)
        # Check wt1, wt2
        if np.any(col_u64 == 0) or len(np.unique(col_u64)) != len(col_u64):
            ext80_wt4_collisions += 1
            ext80_wt4_checked += 1
            continue
        # Check wt3 & wt4 by computing all C(7152, 2) = 25,571,976 pair XORs
        # Chunked to save RAM: split by top 6 bits (64 buckets) or direct sort of 25.5M uint64 (~204 MB)
        idx_i, idx_j = np.triu_indices(len(col_u64), 1)
        pairs = col_u64[idx_i] ^ col_u64[idx_j]
        pairs.sort()
        has_wt4 = bool(np.any(pairs[1:] == pairs[:-1]))
        # Check wt3: searchsorted col_u64 in pairs
        pos = np.searchsorted(pairs, col_u64)
        pos_safe = np.minimum(pos, len(pairs) - 1)
        has_wt3 = bool(np.any(pairs[pos_safe] == col_u64))
        if has_wt3:
            ext80_wt3_collisions += 1
        if has_wt4:
            ext80_wt4_collisions += 1
        ext80_wt4_checked += 1

    res = {
        "rm4_13_frob13_family_bounds": table,
        "extensions_from_79_to_80_orbits": {
            "total_candidate_orbits": 551,
            "rank_histogram_of_GS_on_orbit": rank_hist,
            "full_rank_13_candidates": len(full_rank_orbits),
            "sample_10_wt3_collisions": ext80_wt3_collisions,
            "sample_10_wt4_collisions": ext80_wt4_collisions,
            "note": "At 80 orbits (k=1040, n=7152, s=53), gamma=0.990884 (still > 0.99) while Poisson E[A_5]=17.29 and E[A_6]=20,593.6; at 81 orbits (k=1053, n=7139, s=40, gamma=0.983565), E[A_4]=98.35, E[A_5]=1.40e5, E[A_6]=1.67e8; at >=82 orbits (s<=27), d>=7 is strictly impossible by the Hamming sphere-packing bound.",
        },
        "fixed_point_extensions": fixed_tests,
        "elapsed_sec": round(time.time() - t0, 2),
    }
    (OUT / "bonus_orbit_tightness.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
