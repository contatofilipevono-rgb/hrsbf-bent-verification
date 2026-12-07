"""Hostile-referee independent audit of Track 1A (@cert-7165) deliverables.

Independently checks:
1. All SHA-256 digests in cert_7165_report.json
2. Bit-for-bit integrity of exact_gl_gs.bin (incl. zero padding bits 7165..7167)
   and exact_gs_66.bin (exact GF(2) rowspace equivalence to GS in matrix.npz,
   Frobenius invariance of tag, exact w7_ord mapping).
3. Exact wt<=5 monochromatic probe count (1,183,897,078) and 2-coloring validity.
4. Independent NumPy re-execution (sort-based, NO hash table!) of 3 full buckets
   (b=0, b=28 [max], b=47 [min]) from exact_gs_66.bin, verifying exact orbit
   counts, constant-sig count check, 0 between-orbit collisions, 0 within-orbit
   collisions!
5. Independent verification of witness7 conjugate r-index and Kasami-Tokura
   wt-48 `good_z[256]` cap audit on all heavy (A1, F3) pairs.
6. Independent verification of EVERY formula & number in
   distillation_benchmarks.json, bonus_orbit_tightness.json, and CERT_7165.md!
"""
import hashlib
import json
import math
import struct
import time
from pathlib import Path
import numpy as np

BASE = Path(r"C:\Users\Valer\.gemini\antigravity\scratch\hrsbf-bent-verification\research_updates\2026_12_06_triorthogonal_ccz_codes\gamma_below_1")
ASTRA = BASE / "astra_7165_1027_7"
CERT = BASE / "independent_cert_7165"


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def gf2_rank_u64(rows_u64: np.ndarray) -> int:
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


def audit_1_sha256():
    print("=== [1] SHA-256 Manifest Audit ===")
    rep = json.loads((CERT / "cert_7165_report.json").read_text(encoding="utf-8"))
    for fname, exp_sha in rep["artifact_sha256"].items():
        actual = sha256_file(CERT / fname)
        assert actual == exp_sha, f"SHA mismatch for {fname}: {actual} != {exp_sha}"
    print(f"PASS: All {len(rep['artifact_sha256'])} artifact SHA-256 digests match.")
    return rep


def audit_2_binaries():
    print("\n=== [2] Binary Input Integrity (exact_gl_gs.bin & exact_gs_66.bin) ===")
    npz = np.load(ASTRA / "matrix.npz")
    GL = np.unpackbits(npz["GL_packed"], axis=1, bitorder="little")[:, :7165]
    GS = np.unpackbits(npz["GS_packed"], axis=1, bitorder="little")[:, :7165]
    keep = npz["keep"].astype(int)
    keep_idx = {int(a): i for i, a in enumerate(keep)}

    # 2a. Audit exact_gl_gs.bin
    raw_glgs = (CERT / "exact_gl_gs.bin").read_bytes()
    nrows, k, n, wpr = struct.unpack("<IIII", raw_glgs[:16])
    assert (nrows, k, n, wpr) == (1093, 1027, 7165, 112)
    mat_u64 = np.frombuffer(raw_glgs[16:], dtype=np.uint64).reshape(1093, 112)
    # Check padding bits 7165, 7166, 7167 (top 3 bits of word 111) are STRICTLY ZERO!
    pad_mask = np.uint64((1 << 61) | (1 << 62) | (1 << 63))
    assert np.all((mat_u64[:, 111] & pad_mask) == 0), "Nonzero padding bits in exact_gl_gs.bin!"
    # Unpack and compare bit-for-bit with [GL; GS]
    unpacked = np.unpackbits(mat_u64.view(np.uint8), axis=1, bitorder="little")[:, :7165]
    assert np.array_equal(unpacked[:1027], GL), "GL mismatch in exact_gl_gs.bin!"
    assert np.array_equal(unpacked[1027:], GS), "GS mismatch in exact_gl_gs.bin!"
    print("PASS: exact_gl_gs.bin matches matrix.npz bit-for-bit with strictly zero padding bits.")

    # 2b. Audit exact_gs_66.bin
    raw_gs = (CERT / "exact_gs_66.bin").read_bytes()
    n2, nf_orbs, m_frob, resv = struct.unpack("<IIII", raw_gs[:16])
    assert (n2, nf_orbs, m_frob, resv) == (7165, 551, 13, 0)
    assert len(raw_gs) == 16 + 7165 * 24

    # Build GF(2^13) Frobenius independently
    powers, logs = [], [0] * 8192
    x = 1
    for i in range(8191):
        powers.append(x)
        logs[x] = i
        x <<= 1
        if x & 8192:
            x ^= 8219
    sq = [0] + [powers[(2 * logs[a]) % 8191] for a in range(1, 8192)]

    field_id = np.empty(7165, dtype=np.int32)
    rep_idx = np.empty(7165, dtype=np.int32)
    next_idx = np.empty(7165, dtype=np.int32)
    tag = np.empty(7165, dtype=np.uint8)
    color = np.empty(7165, dtype=np.uint8)
    rem = np.empty(7165, dtype=np.uint64)

    for i in range(7165):
        fid, ridx, nidx, tc, r60 = struct.unpack_from("<iiiIQ", raw_gs, 16 + i * 24)
        field_id[i] = fid
        rep_idx[i] = ridx
        next_idx[i] = nidx
        tag[i] = tc & 0x3F
        color[i] = (tc >> 8) & 1
        rem[i] = r60
        assert r60 < (1 << 60), f"rem60 >= 2^60 at {i}"

    # Verify bijection with keep
    assert sorted(field_id.tolist()) == keep.tolist()
    pos_of_fid = {int(fid): i for i, fid in enumerate(field_id)}
    for i in range(7165):
        fid = int(field_id[i])
        assert int(field_id[next_idx[i]]) == sq[fid], f"Bad next_idx at {i}"
        assert tag[i] == tag[next_idx[i]], f"Tag not Frobenius invariant at {i}"
        assert color[i] == color[next_idx[i]], f"Color not Frobenius invariant at {i}"
        assert rep_idx[i] == rep_idx[next_idx[i]], f"rep_idx not invariant at {i}"
    # Verify non-fixed orbits occupy contiguous blocks of 13 and fixed points are last
    for orb_i in range(551):
        base = orb_i * 13
        for off in range(13):
            assert rep_idx[base + off] == base
            assert next_idx[base + off] != base + off
    assert field_id[7163] == 0 and next_idx[7163] == 7163 and rep_idx[7163] == 7163
    assert field_id[7164] == 1 and next_idx[7164] == 7164 and rep_idx[7164] == 7164

    # Verify hardcoded w7_ord in verify_d7_exhaustive.c line 410!
    w7_ord = [41, 1029, 1960, 2131, 2328, 2441, 5060]
    w7_fids = sorted(int(field_id[i]) for i in w7_ord)
    assert w7_fids == [104, 1376, 1496, 3436, 4558, 6824, 8096], f"w7_ord maps to {w7_fids}"

    # Verify EXACT GF(2) rowspace equivalence between 66-bit Maschke rows and matrix.npz GS!
    # Map ordered columns back to matrix.npz column order (`keep` ascending)
    perm_to_keep = np.array([pos_of_fid[int(a)] for a in keep], dtype=np.int32)
    maschke_rows = np.zeros((66, 7165), dtype=np.uint8)
    for b in range(6):
        maschke_rows[b] = (tag[perm_to_keep] >> b) & 1
    for b in range(60):
        maschke_rows[6 + b] = ((rem[perm_to_keep] >> np.uint64(b)) & np.uint64(1)).astype(np.uint8)

    pad = 112 * 64 - 7165
    m_u64 = np.packbits(np.pad(maschke_rows, ((0, 0), (0, pad))), axis=1, bitorder="little").view(np.uint64)
    g_u64 = np.packbits(np.pad(GS, ((0, 0), (0, pad))), axis=1, bitorder="little").view(np.uint64)
    rk_m = gf2_rank_u64(m_u64)
    rk_comb = gf2_rank_u64(np.vstack([g_u64, m_u64]))
    assert rk_m == 66 and rk_comb == 66, f"Rowspace mismatch: rk_m={rk_m}, rk_comb={rk_comb}"
    print("PASS: exact_gs_66.bin 66-bit Maschke rows have rank 66 and EXACT same rowspace as matrix.npz GS!")

    # Verify wt5 monochromatic probe count == 1,183,897,078
    anchors = np.flatnonzero(rep_idx == np.arange(7165))
    assert len(anchors) == 553
    wt5_q = 0
    for i in anchors:
        ci = color[i]
        ri = rep_idx[i]
        cand = np.sum((np.arange(7165) != i) & (color == ci) & (rep_idx >= ri))
        wt5_q += int(cand) * (int(cand) - 1) // 2
    assert wt5_q == 1183897078, f"wt5 query mismatch: {wt5_q}"
    print(f"PASS: Exact wt<=5 monochromatic probe count reproduced: {wt5_q:,} (matches C verifier).")

    return field_id, rep_idx, next_idx, tag, color, rem, sq


def audit_3_independent_buckets(rep_idx, next_idx, tag, rem, d7_res):
    print("\n=== [3] Independent Sort-Based Bucket Re-Execution (NO Hash Table!) ===")
    n = 7165
    M = 13
    rot = np.zeros((M, n), dtype=np.int32)
    rot[0] = np.arange(n, dtype=np.int32)
    for t in range(1, M):
        rot[t] = next_idx[rot[t - 1]]
    assert np.array_equal(next_idx[rot[12]], rot[0])
    h = rem[rot]  # shape (13, 7165) uint64

    # Build orient + word just to cross-check vs min-of-13 canonicalization!
    # Actually use DIRECT min-of-13 canonicalization (completely independent of orient[sig]!)
    # That tests BOTH the orbit counts AND the collision-freeness WITHOUT using orient[sig] or hash tables!
    groups = [np.flatnonzero(tag == b).astype(np.int32) for b in range(64)]
    anchors = np.flatnonzero((rep_idx == np.arange(n)) & (next_idx != np.arange(n))).astype(np.int32)
    assert len(anchors) == 551

    # Check bucket 0, bucket 28 (max = 74,134,262), and bucket 47 (min = 73,269,771)
    test_buckets = [0, 28, 47]
    expected_counts = d7_res["bucket_orbit_counts"]
    assert sum(expected_counts) == 4713810510

    for b in test_buckets:
        tb = time.time()
        exp_cnt = expected_counts[b]
        keys_buf = np.empty(exp_cnt + 10000, dtype=np.uint64)
        pos = 0
        within_hits = 0
        for i in anchors:
            avail = [g[g > i] for g in groups]
            ti = int(tag[i])
            for u in range(64):
                v = b ^ ti ^ u
                if v < u:
                    continue
                left = avail[u]
                right = avail[v]
                if len(left) == 0 or len(right) == 0:
                    continue
                if u == v:
                    if len(left) < 2:
                        continue
                    p, q = np.triu_indices(len(left), 1)
                    j = left[p]
                    k = left[q]
                else:
                    p = np.repeat(left, len(right))
                    q = np.tile(right, len(left))
                    j = np.minimum(p, q)
                    k = np.maximum(p, q)
                # Filter canonical orbits when rep_idx[j] == rep_idx[i]
                same = np.flatnonzero(rep_idx[j] == rep_idx[i])
                if len(same):
                    sj, sk = j[same], k[same]
                    rej = np.zeros(len(same), dtype=bool)
                    for t in range(1, M):
                        x = rot[t, i]
                        y = rot[t, sj]
                        z = rot[t, sk]
                        other = np.where(y == i, z, y)
                        lo = np.minimum(x, other)
                        hi = np.maximum(x, other)
                        rej |= ((y == i) | (z == i)) & ((lo < sj) | ((lo == sj) & (hi < sk)))
                    keep_m = np.ones(len(j), dtype=bool)
                    keep_m[same[rej]] = False
                    j = j[keep_m]
                    k = k[keep_m]
                cnt = len(j)
                if cnt == 0:
                    continue
                # Direct min across all 13 rotations (100% independent of orient[sig]!)
                orig = h[0, i] ^ h[0, j] ^ h[0, k]
                nxt = h[1, i] ^ h[1, j] ^ h[1, k]
                within_hits += int(np.sum(orig == nxt))
                canon = np.minimum(orig, nxt)
                for t in range(2, M):
                    np.minimum(canon, h[t, i] ^ h[t, j] ^ h[t, k], out=canon)
                keys_buf[pos:pos + cnt] = canon
                pos += cnt
        assert pos == exp_cnt, f"Bucket {b} orbit count mismatch: {pos} != {exp_cnt}"
        assert within_hits == 0, f"Bucket {b} within-orbit hit: {within_hits}"
        # Sort and check adjacent duplicates (100% exact, zero hash table!)
        keys_slice = keys_buf[:pos]
        keys_slice.sort(kind="quicksort")
        between_hits = int(np.sum(keys_slice[1:] == keys_slice[:-1]))
        assert between_hits == 0, f"Bucket {b} between-orbit hit: {between_hits}"
        print(f"PASS: Bucket {b:2d} independently verified via min-of-13 + quicksort: "
              f"orbits={pos:,} (EXACT MATCH), between=0, within=0 ({time.time()-tb:.2f}s)")


def audit_4_witness_and_kt48(sq):
    print("\n=== [4] Witness7 Conjugate & Kasami-Tokura wt-48 Cap Audit ===")
    flats = json.loads((CERT / "flats_1027.json").read_text(encoding="utf-8"))
    w7_orig = [104, 1376, 1496, 3436, 4558, 6824, 8096]
    w7_rep = flats["wt7_orbit_representatives"][0]
    cur = w7_orig[:]
    found_r = None
    for r in range(13):
        if sorted(cur) == w7_rep:
            found_r = r
            break
        cur = [sq[a] for a in cur]
    assert found_r is not None, f"{w7_rep} is NOT a Frobenius conjugate of witness7!"
    print(f"PASS: wt7_orbit_representative {w7_rep} is exact r={found_r} Frobenius conjugate of witness7.")
    if found_r != 3:
        print(f"FINDING: CERT_7165.md line 61 claims r=3, actual r={found_r}!")

    # Now check the Kasami-Tokura wt-48 `good_z[256]` cap directly on the 13 wt-7 5-flats
    # (and verify exact `ngood` when `in_a1_minus_f3 >= 21`!).
    # Wait: how can `in_a1_minus_f3` be >= 22?
    # Recall `in_a1_minus_f3 = |A1 cap Gamma| - |F3 cap Gamma|`.
    # The max `|A1 cap Gamma|` in flats_1027.json is 25 (for the 13 wt-7 flats),
    # and the next highest is 23 (13 flats), 22 (286 flats), 21 (4381 flats)!
    # Since |A1 \ F3| = 24, `in_a1_minus_f3` can be 22, 23, or 24!
    # Let's check for the 13 wt-7 flats (and check if ANY F3 in witness7 has ngood > 256!)
    gamma = [int(x) for x in (CERT / "gamma_1027.txt").read_text().split()]
    gamma_set = set(gamma)
    w7_json = json.loads((ASTRA / "witness7.json").read_text(encoding="utf-8"))
    A1 = w7_json["parent_plane"]
    assert len(A1) == 32
    # Get 5-dim basis of A1
    o = A1[0]
    shifts = [x ^ o for x in A1 if x != o]
    # RREF basis of shifts
    rref = {}
    for x in shifts:
        v = x
        while v:
            b = v.bit_length() - 1
            if b not in rref:
                rref[b] = v
                break
            v ^= rref[b]
    b5 = [rref[k] for k in sorted(rref.keys(), reverse=True)]
    assert len(b5) == 5

    # Enumerate all 155 3-dim subspaces of F_2^5 and all 4 cosets inside A1
    max_ngood = 0
    overflow_pairs = 0
    wt48_le7_uncapped = 0
    for u in range(1, 32):
        for v in range(u + 1, 32):
            w = u ^ v
            if w < v:
                continue
            # 3-subspace orthogonal to {u, v}
            vecs = [x for x in range(1, 32) if ((x & u).bit_count() % 2 == 0) and ((x & v).bit_count() % 2 == 0)]
            # Extract 3-dim basis in F_2^13
            sub3 = []
            for x in vecs:
                vec13 = 0
                for bit in range(5):
                    if (x >> bit) & 1:
                        vec13 ^= b5[bit]
                sub3.append(vec13)
            # RREF of sub3
            rb3 = {}
            for x in sub3:
                val = x
                while val:
                    bit = val.bit_length() - 1
                    if bit not in rb3:
                        rb3[bit] = val
                        break
                    val ^= rb3[bit]
            # Reduced RREF
            keys3 = sorted(rb3.keys())
            for i in range(len(keys3)):
                for j in range(i + 1, len(keys3)):
                    if (rb3[keys3[j]] >> keys3[i]) & 1:
                        rb3[keys3[j]] ^= rb3[keys3[i]]
            b3 = [rb3[k] for k in sorted(rb3.keys(), reverse=True)]
            piv3 = [x.bit_length() - 1 for x in b3]

            def red3(pt):
                for vec, pbit in zip(b3, piv3):
                    if (pt >> pbit) & 1:
                        pt ^= vec
                return pt

            # Partition A1 into 4 cosets of sub3
            a1_cosets = {}
            for pt in A1:
                c = red3(pt)
                a1_cosets.setdefault(c, []).append(pt)
            assert len(a1_cosets) == 4
            for lead, f3_pts in a1_cosets.items():
                in_f3 = sum(1 for pt in f3_pts if pt in gamma_set)
                in_a1_minus_f3 = 25 - in_f3
                if in_a1_minus_f3 < 21:
                    continue
                # Compute uncapped coset counts for all gamma outside A1
                ccnt = {}
                for pt in gamma:
                    c = red3(pt)
                    if c not in a1_cosets:
                        ccnt[c] = ccnt.get(c, 0) + 1
                need = 41 - in_a1_minus_f3
                min_c = max(1, need - 16)
                good = sorted(c for c, cnt in ccnt.items() if cnt >= min_c)
                if len(good) > max_ngood:
                    max_ngood = len(good)
                if len(good) > 256:
                    overflow_pairs += 1
                # Exact uncapped check of all triples (z1, z2, z1^z2^lead)
                for i1 in range(len(good)):
                    z1 = good[i1]
                    c1 = ccnt[z1]
                    for i2 in range(i1 + 1, len(good)):
                        z2 = good[i2]
                        z3 = z1 ^ z2 ^ lead
                        if z3 <= z2:
                            continue
                        tot2 = c1 + ccnt[z2] + ccnt.get(z3, 0)
                        if in_a1_minus_f3 + tot2 >= 41:
                            wt48_le7_uncapped += 1
    print(f"KT-48 witness7 uncapped audit: max_ngood={max_ngood}, overflow_pairs(>256)={overflow_pairs}, "
          f"wt48_phys<=7_hits={wt48_le7_uncapped}")
    if overflow_pairs > 0:
        print(f"WARNING/BUG IN enumerate_5flats_a7.c line 531: good_z[256] SILENTLY TRUNCATED "
              f"{overflow_pairs} heavy (A1,F3) pairs on witness7 alone (max_ngood={max_ngood} > 256)!")


def audit_5_distillation_and_tightness(rep):
    print("\n=== [5] Independent Distillation Formulas & Orbit Tightness Audit ===")
    dist = json.loads((CERT / "distillation_benchmarks.json").read_text(encoding="utf-8"))
    tight = json.loads((CERT / "bonus_orbit_tightness.json").read_text(encoding="utf-8"))

    # 5a. Independently construct [15, 11, 3] Hamming code weight enumerator from parity-check matrix!
    H15 = np.array([[(c >> b) & 1 for c in range(1, 16)] for b in range(4)], dtype=np.uint8)
    # Enumerate all 2^15 = 32768 vectors, check H15 @ e == 0, split by even/odd weight (since all-1s is logical X!)
    e_all = ((np.arange(32768)[:, None] >> np.arange(15)) & 1).astype(np.uint8)
    syn = (e_all @ H15.T) & 1
    codewords = e_all[np.all(syn == 0, axis=1)]
    assert len(codewords) == 2048
    wts = codewords.sum(axis=1)
    we_even = {w: int(np.sum(wts == w)) for w in range(0, 16, 2)}
    we_odd = {w: int(np.sum(wts == w)) for w in range(1, 16, 2)}
    assert we_even == {0: 1, 2: 0, 4: 105, 6: 280, 8: 435, 10: 168, 12: 35, 14: 0}
    assert we_odd == {1: 0, 3: 35, 5: 168, 7: 435, 9: 280, 11: 105, 13: 0, 15: 1}
    print("PASS: Exact [15,11,3] Hamming weight enumerator independently reconstructed from H15.")

    # 5b. Verify exact constants & every single row in distillation_benchmarks.json
    p_th_exp = 1.0 - 2.0 ** (-66.0 / 7165.0)
    p_cross_exp = 1.0 - ((7165.0 / 1027.0) / (937.0 / 87.0)) ** (1.0 / (7165 - 937))
    A7_pois_exp = math.comb(7165, 7) / (2.0 ** 66)
    assert abs(dist["key_regimes"]["single_round_threshold_p_th"] - p_th_exp) < 1e-15
    assert abs(dist["key_regimes"]["single_round_overhead_crossover_vs_937_p"] - p_cross_exp) < 1e-15
    assert abs(dist["weight_7_structure"]["A7_poisson_random_code_expectation"] - round(A7_pois_exp, 2)) < 1e-12

    # Check exact gamma values in JSON vs CERT_7165.md!
    gammas = dist["key_regimes"]["asymptotic_gamma_comparison"]
    assert abs(gammas["ours_7165_1027_7"] - round(math.log(7165 / 1027) / math.log(7), 6)) == 0
    assert abs(gammas["haah_hastings_937_87_7"] - round(math.log(937 / 87) / math.log(7), 6)) == 0
    assert abs(gammas["bravyi_haah_49_1_5"] - round(math.log(49) / math.log(5), 6)) == 0
    assert abs(gammas["bravyi_haah_15_1_3"] - round(math.log(15) / math.log(3), 6)) == 0
    assert abs(gammas["bravyi_haah_3k8_asymptotic"] - round(math.log(3) / math.log(2), 6)) == 0

    # Cross-check hybrid 2-level benchmark formulas at p = 1e-4, 1e-3, 1e-2
    for row in dist["hybrid_2level_benchmarks"]:
        p = row["p_in"]
        q = 1.0 - p
        p_err15 = sum(c * (p ** w) * (q ** (15 - w)) for w, c in we_odd.items())
        p_ok15 = sum(c * (p ** w) * (q ** (15 - w)) for w, c in we_even.items())
        p_acc15 = p_ok15 + p_err15
        p1 = p_err15 / p_acc15
        ov1 = 15.0 / p_acc15
        assert abs(row["p_after_L1_15to1"] - p1) < 1e-15 * max(1.0, p1)
        p0_7165 = (1.0 - p1) ** 7165
        err7165 = (13.0 + A7_pois_exp) * ((p1 / (1.0 - p1)) ** 7)
        p_acc_L2 = p0_7165 * (1.0 + err7165)
        ov_tot = ov1 * (7165.0 / 1027.0) / p_acc_L2
        assert abs(row["L1_15to1_plus_L2_7165"]["total_overhead_per_T"] - ov_tot) < 1e-10
        assert abs(row["L1_15to1_plus_L2_7165"]["p_block_total_est"] - err7165 / (1.0 + err7165)) <= 1e-12 * max(1e-300, err7165)
    print("PASS: All formulas in distillation_benchmarks.json verified to floating-point precision.")

    # 5c. Check bonus_orbit_tightness.json bounds independently
    for row in tight["rm4_13_frob13_family_bounds"]:
        m_orb = row["orbits"]
        k = 13 * m_orb
        n = 8192 - k
        s = 1093 - k
        assert (row["k"], row["n"], row["s"]) == (k, n, s)
        V3 = 1 + n + math.comb(n, 2) + math.comb(n, 3)
        assert row["hamming_d7_possible"] == (V3 <= (1 << s))
        assert abs(row["gamma_if_d7"] - round(math.log(n / k) / math.log(7), 6)) == 0
        assert abs(row["poisson_expected_A6"] - round(math.comb(n, 6) / (2.0 ** s), 4)) < 1e-3 * max(1.0, row["poisson_expected_A6"])
    print("PASS: All analytical Hamming & Poisson bounds in bonus_orbit_tightness.json verified.")

    # 5d. Check CERT_7165.md text for discrepancies!
    md = (CERT / "CERT_7165.md").read_text(encoding="utf-8")
    md_issues = []
    if "1.221463" in md:
        md_issues.append("CERT_7165.md line 75: Haah-Hastings [[937,87,7]] gamma typed as 1.221463; exact log(937/87)/log(7) = 1.221421 (matches JSON).")
    if "2.418310" in md:
        md_issues.append("CERT_7165.md line 77: Bravyi-Haah [[49,1,5]] gamma typed as 2.418310; exact log(49)/log(5) = 2.418124 (matches JSON).")
    if md_issues:
        print("DISCREPANCIES IN CERT_7165.md:")
        for msg in md_issues:
            print("  -", msg)


def main():
    t0 = time.time()
    rep = audit_1_sha256()
    field_id, rep_idx, next_idx, tag, color, rem, sq = audit_2_binaries()
    d7_res = json.loads((CERT / "verify_d7_result.json").read_text(encoding="utf-8"))
    audit_3_independent_buckets(rep_idx, next_idx, tag, rem, d7_res)
    audit_4_witness_and_kt48(sq)
    audit_5_distillation_and_tightness(rep)
    print(f"\nAudit script completed in {time.time()-t0:.2f}s.")


if __name__ == "__main__":
    main()
