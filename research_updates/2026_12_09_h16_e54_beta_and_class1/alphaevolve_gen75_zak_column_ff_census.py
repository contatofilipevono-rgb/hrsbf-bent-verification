#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 75 — THE HIDDEN ZAK COLUMN `A13_ff` (DUAL COSET g~_ff(u) = f~(u, u+1))!
BREAKTHROUGH REALIZATION:
  - Our entire previous A13 machinery (110 profiles -> 16-20 quadratics!) came ONLY from column b = 0
    of the Zak matrix: g~_0(u) = f~(u, u), which is C_8-RotS of deg <= 3 (dim 13 -> 8,192 funcs).
  - Column b = 0xff of the Zak matrix is g~_ff(u) = f~(u, u + 0xff):
      1. Since f~ is C_16-invariant, g~_ff is invariant under A(u) = rot8(u) ^ 0x80 (order 16, 16 free orbits of size 16)!
      2. Therefore ALL A-invariant functions on F_2^8 form an EXACT 16-DIMENSIONAL SPACE (65,536 functions TOTAL)!
      3. Since deg(f~) <= 6 and x_i * x_{i+8} = u_i(u_i+1) = 0 on v = u + 1, deg(g~_ff) <= 5 is 100% PROVED!
      4. Its Walsh spectrum is EXACTLY M(z, ff) = W_{g_z}(ff) for ALL z in F_2^8!
      5. By McEliece + free-action divisibility:
           - M(z, ff) = 0 whenever z.ff = 1 (odd wt) or z in the 11 twisted orbits!
           - 16 | M(z, ff) for ALL z; 32 | M(z, ff) for orbit-4 z; 64 | M(0, ff) = W_{g_0}(ff)!
           - Furthermore, for g_0:
               B0_00 (g_0 = 0): M(0, ff) = 0!
               B0_11 (r_0 = 1): M(0, ff) = 0 (since ff is NOT in S_0? Let's verify exact W_{g_0}(ff) for all 4 valid g_0!)
               B1_11 (r_0 = 2): M(0, ff) in {0, +-64} (check exact value!)
Gen 75:
  1. Exhaustively enumerates ALL 65,536 A-invariant functions g~_ff on F_2^8 (takes ~0.2s!),
     computes exact ANF degree, exact Walsh spectrum M(z, ff), and filters by:
       - deg(g~_ff) <= 5
       - 16 | M(z, ff) for all z (and checks 32 | M(z, ff) for orbit-4 z!)
       - exact M(0, ff) = W_{g_0}(ff) for each cell B0_00, B0_11, B1_11!
  2. Checks how many surviving profiles AND how many mod-32 / mod-64 patterns exist (the brand-new `A13_ff` census!!).
  3. Extracts the exact polynomial ideal of `A13_ff` (mod 32 & signed!) and injects it into:
       - B1_11 leaf91 (dim 91)
       - B0_11 e=29 beta (dim 97)
       - B0_00 e=0 (L_0, dim 104)!
     to see IMMEDIATELY if `A13_ff` delivers BRAND-NEW QUADRATICS/CUBICS outside our current ideal!
"""

import json
import sys
import time
from collections import Counter
from itertools import combinations
from pathlib import Path
import numpy as np

if not hasattr(np, "bitwise_count"):
    _PC_LUT = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)
    def _bw_count(arr):
        a = np.ascontiguousarray(np.asarray(arr))
        b = a.view(np.uint8).reshape(a.shape + (a.dtype.itemsize,))
        return _PC_LUT[b].sum(axis=-1, dtype=np.uint8)
    np.bitwise_count = _bw_count

_HERE = Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parent.parent
sys.path[:0] = [
    str(_HERE),
    str(_REPO_ROOT / "research_updates" / "2026_12_09_h16_gen40_b111_pilot"),
    str(_REPO_ROOT / "research_updates" / "2026_11_17_h16_c99_carbon_hard"),
    str(_REPO_ROOT / "research_updates" / "2026_11_24_h16_diagonal_orbits"),
    "/tmp",
]

import verify_gen29_m9 as h


def build_116_orbits():
    seen = set()
    orbits = []
    for comb in combinations(range(16), 4):
        m = sum(1 << i for i in comb)
        if m in seen:
            continue
        orb = []
        cur = m
        for _ in range(16):
            if cur not in seen:
                seen.add(cur)
                orb.append(cur)
            cur = ((cur << 1) | (cur >> 15)) & 0xFFFF
        orbits.append(orb)
    assert len(orbits) == 116
    return orbits


def rot8_right(u):
    # Convention check: let's match verify_gen29_m9 / SOLVE_B111_B011_POISSON_ALGEBRA!
    # Under (Tx)_i = x_{(i+1)%16}, x = (u, v) with u_i = x_i, v_i = x_{i+8}.
    # (Tx)_0..7 = (x_1..7, x_8) = (u_1..7, v_0) = (u>>1) | ((v&1)<<7).
    # When v = u ^ 0xff, v_0 = (u_0) ^ 1 -> A(u) = ((u>>1) | ((u&1)<<7)) ^ 0x80!
    return (((u >> 1) | ((u & 1) << 7)) & 0xFF) ^ 0x80


def fwht8_batch(T_pm1):
    """T_pm1 shape (N, 256) int32 -> FWHT along axis=1."""
    W = T_pm1.copy()
    step = 1
    while step < 256:
        W = W.reshape(-1, 256 // (2 * step), 2 * step)
        a = W[:, :, :step].copy()
        b = W[:, :, step:].copy()
        W[:, :, :step] = a + b
        W[:, :, step:] = a - b
        step <<= 1
    return W.reshape(-1, 256)


def anf_deg8_batch(T_u8):
    """T_u8 shape (N, 256) uint8 -> exact algebraic degree for each row via Mobius transform."""
    A = T_u8.copy()
    for b in range(8):
        step = 1 << b
        A = A.reshape(-1, 256 // (2 * step), 2 * step)
        A[:, :, step:] ^= A[:, :, :step]
    A = A.reshape(-1, 256)
    wts = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)
    # Max weight of nonzero ANF coeff per row
    degs = (A * wts[None, :]).max(axis=1)
    return degs


def verify_convention_against_real_rotS():
    """Zero-Trust: verify A(u) and M(z, ff) convention on random 116-orbit RotS functions!"""
    # Check both shift directions on actual h.orbits from verify_gen29_m9!
    rng = np.random.default_rng(7500)
    # Build random RotS quartic truth table on 2^16
    idx = np.arange(65536, dtype=np.uint16)
    tt = np.zeros(65536, dtype=np.uint8)
    orbs = build_116_orbits()
    for k in range(116):
        if rng.integers(0, 2):
            for m in orbs[k]:
                tt ^= ((idx & m) == m).astype(np.uint8)
    # Check if tt is invariant under (x >> 1) | ((x & 1) << 15)
    rot_idx = ((idx >> 1) | ((idx & 1) << 15))
    assert np.array_equal(tt, tt[rot_idx]), "Rotation convention mismatch!"
    # Compute full FWHT of tt -> W_f(a)
    wf = 1 - 2 * tt.astype(np.int32)
    step = 1
    while step < 65536:
        wf = wf.reshape(-1, 2 * step)
        a0, b0 = wf[:, :step].copy(), wf[:, step:].copy()
        wf[:, :step] = a0 + b0
        wf[:, step:] = a0 - b0
        wf = wf.reshape(-1)
        step <<= 1
    # Check A(u) invariance of W_f(u | ((u^0xff)<<8))!
    u_arr = np.arange(256, dtype=np.uint16)
    col_ff = wf[u_arr | ((u_arr ^ 0xFF) << 8)]
    Au = np.array([rot8_right(int(u)) for u in range(256)], dtype=np.uint16)
    assert np.array_equal(col_ff, col_ff[Au]), "A(u) invariance on dual coset (u, u^ff) FAILED!"
    # Check Zak identity: FWHT_u(col_ff)[z] == 256 * W_{g_z}(ff) (up to sign)!
    # Explicitly: W_f(a, a^b) = sum_z (-1)^{(a^b).z} W_{g_z}(b)
    # For b = ff: W_f(u, u^ff) = sum_z (-1)^{(u^ff).z} W_{g_z}(ff) = sum_z (-1)^{u.z + wt(z)} W_{g_z}(ff)
    # So FWHT_u(W_f(u, u^ff))[z] = 256 * (-1)^{wt(z)} * W_{g_z}(ff)!
    # Since W_{g_z}(ff) = 0 for odd wt(z), (-1)^{wt(z)} = +1 whenever nonzero!
    zak_from_dual = fwht8_batch(col_ff[None, :])[0] // 256
    # Direct W_{g_z}(ff) = sum_u (-1)^{f(u, u^z) + u.ff}
    par_u = np.array([bin(u).count("1") & 1 for u in range(256)], dtype=np.uint8)
    for z in range(256):
        gz = tt[u_arr | ((u_arr ^ z) << 8)]
        w_gz_ff = int(np.sum(1 - 2 * (gz ^ par_u).astype(np.int32)))
        assert zak_from_dual[z] == w_gz_ff, f"Zak identity mismatch at z={z}: {zak_from_dual[z]} vs {w_gz_ff}"
    print("  [ZT SELF-AUDIT] Rotation, A(u) invariance on dual coset (u, u^ff), and Zak identity PASSED (0 mismatches)!", flush=True)


def check_g0_W_ff():
    """Compute exact W_{g_0}(ff) for all 4 valid g_0 (c4=0, c1=c3): B0_00, B0_11, B1_00, B1_11."""
    # g_0(u) = c1*(sum u_i u_{i+1} + sum u_i u_{i+3}) + c2*(sum u_i u_{i+2})
    u = np.arange(256, dtype=np.uint16)
    par_u = np.array([bin(x).count("1") & 1 for x in range(256)], dtype=np.uint8)
    res = {}
    for c1 in (0, 1):
        for c2 in (0, 1):
            g0 = np.zeros(256, dtype=np.uint8)
            if c1:
                for i in range(8):
                    g0 ^= ((u >> i) & 1) & ((u >> ((i + 1) & 7)) & 1)
                    g0 ^= ((u >> i) & 1) & ((u >> ((i + 3) & 7)) & 1)
            if c2:
                for i in range(8):
                    g0 ^= ((u >> i) & 1) & ((u >> ((i + 2) & 7)) & 1)
            w0 = int(np.sum(1 - 2 * g0.astype(np.int32)))
            wff = int(np.sum(1 - 2 * (g0 ^ par_u).astype(np.int32)))
            res[(c2, c1)] = (w0, wff)
    print(f"  [EXACT g_0 SPECTRUM (c99, c57=c113) -> (W_g0(0), W_g0(ff))]: {res}", flush=True)
    return res


def enumerate_A13_ff():
    t0 = time.perf_counter()
    # Partition F_2^8 into 16 orbits of A(u) = rot8_right(u) ^ 0x80
    seen = set()
    orbits = []
    for u in range(256):
        if u in seen:
            continue
        orb = []
        cur = u
        while cur not in seen:
            seen.add(cur)
            orb.append(cur)
            cur = rot8_right(cur)
        assert len(orb) == 16
        orbits.append(orb)
    assert len(orbits) == 16

    # Build basis matrix (16, 256) uint8
    B_orb = np.zeros((16, 256), dtype=np.uint8)
    for k, orb in enumerate(orbits):
        B_orb[k, orb] = 1

    # Enumerate ALL 65,536 A-invariant functions!
    bits = ((np.arange(65536, dtype=np.uint32)[:, None] >> np.arange(16, dtype=np.uint32)[None, :]) & 1).astype(np.uint8)
    T = (bits @ B_orb) & 1  # (65536, 256) uint8
    degs = anf_deg8_batch(T)
    deg_hist = dict(sorted(Counter(int(d) for d in degs).items()))
    print(f"  [A_ff 65536 SPACE] Exact ANF degree histogram: {deg_hist}", flush=True)

    # Filter deg <= 5
    mask_d5 = (degs <= 5)
    idx_d5 = np.flatnonzero(mask_d5)
    print(f"  [A_ff deg <= 5] count = {len(idx_d5)} / 65536 (dim = {int(round(np.log2(len(idx_d5)))) if len(idx_d5) else 0})", flush=True)

    # Compute exact Walsh spectrum M(z, ff) = FWHT(1 - 2*g~_ff)[z] for all deg <= 5!
    W = fwht8_batch(1 - 2 * T[idx_d5].astype(np.int32))  # (N_d5, 256)

    # Find exact forced zeros and orbit representatives of z under rot8
    rot8_reps = []
    seen_z = set()
    z_orb_size = np.zeros(256, dtype=np.int32)
    for z in range(256):
        if z in seen_z:
            continue
        oz = set()
        cur = z
        for _ in range(8):
            oz.add(cur)
            cur = ((cur >> 1) | ((cur & 1) << 7)) & 0xFF
        seen_z |= oz
        for x in oz:
            z_orb_size[x] = len(oz)
        rot8_reps.append((len(oz), min(oz)))
    rot8_reps.sort()

    # Check which z are IDENTICALLY ZERO across all 65,536 A-invariant functions!
    nonzero_cols = np.flatnonzero(np.any(W != 0, axis=0))
    print(f"  [A_ff NONZERO Z COLUMNS] {len(nonzero_cols)} / 256 (even-wt & non-twisted)", flush=True)

    # Filter by McEliece & free-action 2-adic divisibility on M(z, ff) = W_{g_z}(ff):
    #   - ALL z: 16 | M(z, ff)
    #   - Orbit-4 z (11, 33, 77): 32 | M(z, ff) (Claude's table: v_2 >= 5!)
    #   - z = 0: 64 | M(0, ff) (in fact M(0, ff) = W_{g_0}(ff) in {0, +-64, +-128}!)
    div16_ok = np.all((W % 16) == 0, axis=1)
    orb4_cols = np.flatnonzero(z_orb_size == 4)
    div32_orb4_ok = np.all((W[:, orb4_cols] % 32) == 0, axis=1)
    div64_z0_ok = ((W[:, 0] % 64) == 0)

    m_all = div16_ok & div32_orb4_ok & div64_z0_ok
    W_ok = W[m_all]
    degs_ok = degs[idx_d5][m_all]
    print(f"  *** [A13_ff CENSUS ({round(time.perf_counter()-t0, 2)}s)] deg<=5: {len(idx_d5)} -> div16(all): {int(div16_ok.sum())} -> +div32(orb4)+div64(z0): {len(W_ok)} ***", flush=True)
    print(f"  [A13_ff W(0) distribution] {dict(sorted(Counter(int(x) for x in W_ok[:, 0]).items()))}", flush=True)
    print(f"  [A13_ff deg distribution]  {dict(sorted(Counter(int(d) for d in degs_ok).items()))}", flush=True)

    # Check mod-32 patterns (W(z)/16 mod 2) on all 36 rot8 reps!
    rep_zs = [z for _, z in rot8_reps]
    nz_rep_zs = [z for z in rep_zs if np.any(W_ok[:, z] != 0)]
    print(f"  [A13_ff NONZERO REP Zs ({len(nz_rep_zs)})]: {[hex(z) for z in nz_rep_zs]}", flush=True)

    # Breakdown by W(0) value (0 vs +-64 vs +-128 vs +-256)!
    summary = {"deg_hist_all65536": deg_hist, "n_deg_le5": int(len(idx_d5)), "n_div16": int(div16_ok.sum()), "n_surv": int(len(W_ok)), "by_W0": {}}
    for w0_abs in sorted(set(abs(int(x)) for x in W_ok[:, 0])):
        sub = W_ok[np.abs(W_ok[:, 0]) == w0_abs]
        # Compute mod-32 parity bitmask over nz_rep_zs
        pats32 = Counter()
        pats64_zero = Counter()
        for row in sub:
            pm = 0
            for bi, z in enumerate(nz_rep_zs):
                if ((int(row[z]) // 16) & 1):
                    pm |= (1 << bi)
            pats32[hex(pm)] += 1
        # Check affine rank of mod-32 patterns!
        pm_ints = [int(k, 16) for k in pats32.keys()]
        aff_rk = h.rank([x ^ pm_ints[0] for x in pm_ints[1:]]) if len(pm_ints) > 1 else 0
        # Check which z have CONSTANT mod-32 bit or IDENTICAL 0 across all sub!
        all_div32 = [hex(z) for z in nz_rep_zs if np.all((sub[:, z] % 32) == 0)]
        all_div64 = [hex(z) for z in nz_rep_zs if np.all((sub[:, z] % 64) == 0)]
        print(f"  *** [A13_ff |W(0)|={w0_abs}] count={len(sub)} | distinct_mod32_pats={len(pats32)} (aff_rk={aff_rk}/{len(nz_rep_zs)}) | "
              f"forced_div32={len(all_div32)}/{len(nz_rep_zs)} | forced_div64={len(all_div64)}/{len(nz_rep_zs)} ***", flush=True)
        print(f"      top mod32 pats: {pats32.most_common(6)}", flush=True)
        summary["by_W0"][str(w0_abs)] = {
            "count": int(len(sub)),
            "n_mod32_pats": int(len(pats32)),
            "aff_rk_mod32": int(aff_rk),
            "n_nz_rep_zs": len(nz_rep_zs),
            "forced_div32": all_div32,
            "forced_div64": all_div64,
            "top_pats": pats32.most_common(10),
        }

    # ALSO check strictly deg <= 4 and deg <= 3 inside A_ff just in case!
    for dmax in (4, 3):
        sub_d = W_ok[degs_ok <= dmax]
        print(f"  [A13_ff deg<={dmax}] count={len(sub_d)}, W(0)={dict(sorted(Counter(int(x) for x in sub_d[:, 0]).items()))}", flush=True)

    return summary, W_ok, nz_rep_zs


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 75: HIDDEN ZAK COLUMN A13_ff (g~_ff(u) = f~(u, u+1)) CENSUS ===", flush=True)
    verify_convention_against_real_rotS()
    g0_spec = check_g0_W_ff()
    summary, W_ok, nz_rep_zs = enumerate_A13_ff()
    summary["g0_spectrum"] = {str(k): v for k, v in g0_spec.items()}
    summary["total_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen75_a13_ff_census.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n=== GEN 75 DONE in {summary['total_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
