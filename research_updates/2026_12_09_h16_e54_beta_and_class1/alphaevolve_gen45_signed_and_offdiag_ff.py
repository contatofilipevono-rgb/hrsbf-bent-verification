#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 45 — ASTRA'S SIGNED COUPLING QUADRATICS + PRIMORDIAL a=0xff 16-ORBIT ENGINE!

Three self-contained, 100% Zero-Trust algebraic breakthroughs:
  PART 1 (B1_11 dim=91 leaf):
    Extracts exact signed joint vanishing ideals (deg <= 2 & deg <= 3) for (S_z, S_ff) and (S_z, S_55)
    across z in {0x11, 0x33, 0x77, 0x05, 0x0f} from the 110 audited B1_11 A13 dual profiles,
    Zero-Trust verifies every polynomial on 2,000 random points, injects into s9, and measures
    the exact Tower drop on B1_11 (e=1, Z3=1, Z6=4)!
  PART 2 (B0_11 Class I beta & gamma on e=1, 3, 29):
    Extracts exact signed joint vanishing ideals (S_z, S_55) / (S_z, S_ff) from the 6 beta & 8 gamma
    A13 dual profiles (including Astra's full-signed S_55=+64 quadratic!), injects into s9, and checks
    whether e=3, 29 beta/gamma shatter deep=None / Z_14!
  PART 3 (Primordial a = 0xff off-diagonal layer, 16 orbits under b -> rot8(b,1) ^ 1):
    Enumerates ALL 2^16 = 65,536 candidate h_ff(b) = f*(b ^ 0xff, b) profiles, checks signed Walsh
    spectrum W_{c,z}(0xff) = sum_b (-1)^{h_ff(b) + b.z}, and tests exact signed constraints on
    B0_00, B0_11, and B1_11!
"""

import argparse
import hashlib
import json
import random
import sys
import time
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
import port_mod32 as pm32
import b111_census as bc
import audit_profile_and_overlap as apo
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen40_b111_leaf_pilot as g40


def extract_joint_fiber_signed_ideal(o_f, b_f, active, z_list, admiss_tuples, max_deg=2, max_proj_dim=14, seed=45001, a_mask=0):
    """
    Zero-Trust exact vanishing ideal (up to max_deg) of the signed Walsh vector
      (W_{z_0}(a_mask), W_{z_1}(a_mask), ...) in admiss_tuples
    on the active subspace (o_f, b_f).
    Works for ANY tuple of fibers z_list whose joint projection has dim <= max_proj_dim!
    """
    D = len(active)
    lin_a = np.array([((u & a_mask).bit_count() & 1) for u in range(256)], dtype=np.uint8)
    idx_list = [np.array([u | ((u ^ z) << 8) for u in range(256)], dtype=np.int32) for z in z_list]
    # Stack all fiber truth tables to find joint linear projection
    o_cat = np.concatenate([o_f[idx] ^ lin_a for idx in idx_list])
    b_cat = np.hstack([b_f[:, idx] for idx in idx_list])  # (D, 256 * len(z_list))

    # GF(2) RREF on b_cat to find basis of image (dim d_proj) and linear map M: F_2^D -> F_2^{d_proj}
    piv_cols = []
    piv_rows = []  # row vectors of length len(o_cat)
    basis_vecs = []  # which input basis rows form the image basis
    # Map each input i in 0..D-1 to its coordinates in piv_rows
    piv_map = {}  # col -> (row_vec, coord_mask_in_dproj)
    row_coords = np.zeros(D, dtype=np.int64)
    for i in range(D):
        v = b_cat[i].copy()
        coord = 0
        for pcol, (prow, pbit) in piv_map.items():
            if v[pcol]:
                v ^= prow
                coord ^= pbit
        nz = np.flatnonzero(v)
        if len(nz) > 0:
            pcol = int(nz[0])
            bit = 1 << len(piv_cols)
            piv_cols.append(pcol)
            piv_rows.append(b_cat[i].copy())
            piv_map[pcol] = (v, bit)
            row_coords[i] = bit
        else:
            row_coords[i] = coord

    d_proj = len(piv_cols)
    if d_proj > max_proj_dim:
        return {"skipped": True, "d_proj": d_proj, "psets_le2": [], "psets_deg3": []}

    # Re-express each input i directly in the basis piv_rows (using forward elimination above is exact!)
    # Verify: for random x in F_2^D, b_cat^T x == sum_{k} y_k piv_rows[k] where y = XOR_{i: x_i=1} row_coords[i]
    # Actually we need the exact change-of-basis because piv_map stores reduced rows!
    # Cleanest exact way: solve piv_rows^T * y = b_cat^T * e_i via piv_cols (triangular!)
    P_basis = np.array(piv_rows, dtype=np.uint8)  # (d_proj, M)
    # Extract submatrix on piv_cols (d_proj x d_proj) and invert over GF(2)
    A = P_basis[:, piv_cols].copy()  # (d_proj, d_proj)
    Ainv = np.eye(d_proj, dtype=np.uint8)
    for col in range(d_proj):
        piv = col + int(np.argmax(A[col:, col]))
        assert A[piv, col] == 1
        if piv != col:
            A[[col, piv]] = A[[piv, col]]
            Ainv[[col, piv]] = Ainv[[piv, col]]
        for r in range(d_proj):
            if r != col and A[r, col]:
                A[r] ^= A[col]
                Ainv[r] ^= Ainv[col]
    # Y_map[i] = b_cat[i, piv_cols] @ Ainv (mod 2): shape (D, d_proj)
    Y_map = (b_cat[:, piv_cols].astype(np.uint16) @ Ainv.astype(np.uint16)) & 1
    Y_map = Y_map.astype(np.uint8)

    # Zero-Trust verify Y_map on 16 random points!
    rng = random.Random(seed)
    for _ in range(16):
        x = np.array([rng.getrandbits(1) for _ in range(D)], dtype=np.uint8)
        y = (x.astype(np.uint16) @ Y_map.astype(np.uint16)) & 1
        lhs = (x.astype(np.uint16) @ b_cat.astype(np.uint16)) & 1
        rhs = (y.astype(np.uint16) @ P_basis.astype(np.uint16)) & 1
        assert np.array_equal(lhs, rhs), "ZT FAIL: projection Y_map mismatch!"

    # Enumerate ALL 2^{d_proj} projected states and compute exact (S_{z_0}, S_{z_1}, ...)
    N_states = 1 << d_proj
    admiss_pts = []
    # Gray-code or vectorized evaluation
    # Vectorized: bits_mat (N_states, d_proj)
    states = np.arange(N_states, dtype=np.uint32)
    bits_mat = ((states[:, None] >> np.arange(d_proj, dtype=np.uint32)[None, :]) & 1).astype(np.uint8)
    # Split P_basis and o_cat back into per-fiber blocks of 256
    S_cols = []
    for k in range(len(z_list)):
        o_k = o_cat[k * 256:(k + 1) * 256]
        P_k = P_basis[:, k * 256:(k + 1) * 256]  # (d_proj, 256)
        # Evaluate in chunks of 4096 states to keep RAM tiny
        s_k = np.empty(N_states, dtype=np.int32)
        for st0 in range(0, N_states, 4096):
            st1 = min(N_states, st0 + 4096)
            tt = ((bits_mat[st0:st1].astype(np.uint16) @ P_k.astype(np.uint16)) & 1) ^ o_k[None, :]
            s_k[st0:st1] = 256 - 2 * tt.sum(axis=1, dtype=np.int32)
        S_cols.append(s_k)

    for st in range(N_states):
        tup = tuple(int(S_cols[k][st]) for k in range(len(z_list)))
        if tup in admiss_tuples:
            admiss_pts.append(st)

    n_adm = len(admiss_pts)
    if n_adm == 0:
        return {"skipped": False, "d_proj": d_proj, "n_admiss": 0, "n_total": N_states, "psets_le2": [{0}], "psets_deg3": []}
    if n_adm == N_states:
        return {"skipped": False, "d_proj": d_proj, "n_admiss": n_adm, "n_total": N_states, "psets_le2": [], "psets_deg3": []}

    # Build monomial evaluation matrix on admiss_pts up to max_deg
    mons = [()] + [(i,) for i in range(d_proj)]
    if max_deg >= 2:
        mons += list(combinations(range(d_proj), 2))
    if max_deg >= 3:
        mons += list(combinations(range(d_proj), 3))
    n_mons = len(mons)
    adm_arr = np.array(admiss_pts, dtype=np.uint32)
    adm_bits = bits_mat[adm_arr]  # (n_adm, d_proj)

    # Evaluate each monomial on adm_arr -> M_eval (n_adm, n_mons) -> find right kernel (vanishing ideal!)
    # Pack columns as Python ints (bit i = eval on admiss_pts[i]) for blazing-fast exact GF(2) RREF!
    col_vecs = []
    all_ones = (1 << n_adm) - 1
    bit_cols = [0] * d_proj
    for j in range(d_proj):
        v = 0
        nz = np.flatnonzero(adm_bits[:, j])
        for idx in nz:
            v |= 1 << int(idx)
        bit_cols[j] = v

    for m in mons:
        if len(m) == 0:
            col_vecs.append(all_ones)
        elif len(m) == 1:
            col_vecs.append(bit_cols[m[0]])
        elif len(m) == 2:
            col_vecs.append(bit_cols[m[0]] & bit_cols[m[1]])
        else:
            col_vecs.append(bit_cols[m[0]] & bit_cols[m[1]] & bit_cols[m[2]])

    # Exact GF(2) nullspace over columns (ordered by degree: deg 0, 1, 2, 3!)
    pivs = {}  # bit_pos -> (col_vec, comb_mask)
    null_polys_y = []
    for c_idx, cv in enumerate(col_vecs):
        v = cv
        comb = 1 << c_idx
        while v:
            b = v.bit_length() - 1
            if b in pivs:
                pv, pc = pivs[b]
                v ^= pv
                comb ^= pc
            else:
                pivs[b] = (v, comb)
                break
        else:
            null_polys_y.append(comb)

    # Pull back each vanishing polynomial in y to active 111-var pset!
    # y_j = sum_{i: Y_map[i, j]==1} x_{active[i]}
    y_lin_psets = []
    for j in range(d_proj):
        ps = {1 << active[i] for i in range(D) if Y_map[i, j]}
        y_lin_psets.append(ps)

    def mul_ps(pa, pb):
        out = set()
        for ma in pa:
            for mb in pb:
                out ^= {ma | mb}
        return out

    psets_le2, psets_deg3 = [], []
    for comb in null_polys_y:
        poly_x = set()
        max_d = 0
        tmp = comb
        while tmp:
            lb = tmp & -tmp
            c_idx = lb.bit_length() - 1
            tmp ^= lb
            m = mons[c_idx]
            if len(m) > max_d:
                max_d = len(m)
            term = {0}
            for j in m:
                term = mul_ps(term, y_lin_psets[j])
            poly_x ^= term
        if not poly_x:
            continue
        if max_d <= 2:
            psets_le2.append(poly_x)
        else:
            psets_deg3.append(poly_x)

    # Zero-Trust verify ALL extracted polynomials on 2,000 random points in F_2^D!
    all_ps = psets_le2 + psets_deg3
    n_adm_chk, n_inadm_chk, n_caught = 0, 0, 0
    for _ in range(2000):
        x_sel = [rng.getrandbits(1) for _ in range(D)]
        x111 = sum((1 << active[i]) for i, b in enumerate(x_sel) if b)
        x_np = np.array(x_sel, dtype=np.uint8)
        tup = []
        for k in range(len(z_list)):
            o_k = o_cat[k * 256:(k + 1) * 256]
            b_k = b_cat[:, k * 256:(k + 1) * 256]
            tt = ((x_np.astype(np.uint16) @ b_k.astype(np.uint16)) & 1) ^ o_k
            tup.append(256 - 2 * int(tt.sum()))
        tup = tuple(tup)
        ev_any = any((sum((x111 & m) == m for m in ps) & 1) for ps in all_ps)
        if tup in admiss_tuples:
            assert not ev_any, f"ZT VIOLATION on admissible {tup}!"
            n_adm_chk += 1
        else:
            n_inadm_chk += 1
            if ev_any:
                n_caught += 1

    return {
        "skipped": False, "d_proj": d_proj, "n_admiss": n_adm, "n_total": N_states,
        "n_le2": len(psets_le2), "n_deg3": len(psets_deg3),
        "zt_adm": n_adm_chk, "zt_inadm": n_inadm_chk, "zt_caught": n_caught,
        "psets_le2": psets_le2, "psets_deg3": psets_deg3,
    }


def analyze_primordial_offdiag_ff():
    """
    PART 3: Exact 16-orbit enumeration of h_ff(b) = f*(b ^ 0xff, b) under b -> rot8(b, 1) ^ 1!
    """
    t0 = time.perf_counter()
    print("\n================ PART 3: PRIMORDIAL a = 0xff OFF-DIAGONAL LAYER (16 ORBITS) ================", flush=True)
    # Build orbits of b in 0..255 under phi(b) = rot8(b, 1) ^ 1
    def phi(b):
        return (((b << 1) | (b >> 7)) & 0xFF) ^ 1

    seen = [False] * 256
    orbits_ff = []
    for b in range(256):
        if seen[b]:
            continue
        cur, orb = b, []
        while not seen[cur]:
            seen[cur] = True
            orb.append(cur)
            cur = phi(cur)
        orbits_ff.append(orb)
    # Verify b -> b ^ 0xff preserves every orbit!
    for orb in orbits_ff:
        s = set(orb)
        assert all((b ^ 0xFF) in s for b in orb), "Orbit not closed under b -> b^0xff!"
    print(f"  [PRIMORDIAL a=0xff] Verified EXACT {len(orbits_ff)} orbits under b -> rot8(b,1)^1! Sizes: {sorted(len(o) for o in orbits_ff)}", flush=True)
    assert len(orbits_ff) == 16, f"Expected 16 orbits, got {len(orbits_ff)}"

    # Build Walsh matrix M_ff (36 x 16): entry (z_idx, o_idx) = sum_{b in orb} (-1)^{b . z}
    # For each of the 2^16 = 65,536 sign assignments s in {+1, -1}^16,
    # W_z(0xff) = sum_b (-1)^{h_ff(b) + b.z} = M_ff @ s!
    M_ff = np.zeros((len(h.reps), 16), dtype=np.int32)
    for zi, z in enumerate(h.reps):
        for oi, orb in enumerate(orbits_ff):
            M_ff[zi, oi] = sum(1 if ((b & z).bit_count() & 1) == 0 else -1 for b in orb)

    # Enumerate ALL 65,536 sign vectors s in {+1, -1}^16
    idx_all = np.arange(65536, dtype=np.uint32)
    bits16 = ((idx_all[:, None] >> np.arange(16, dtype=np.uint32)[None, :]) & 1)
    signs16 = (1 - 2 * bits16).astype(np.int32)  # (65536, 16)
    W_all = signs16 @ M_ff.T  # (65536, 36): exact W_z(0xff) for every z in h.reps!

    # Check exact divisibility by 16 (since every g_z(u) + 0xff.u has degree <= 3 on F_2^8 -> Ax/McEliece gives 16 | W_z(0xff)!)
    # Wait: for z != 0, g_z(u) + 0xff.u is even-symmetric under u -> u ^ z when wt(z) is EVEN,
    # and ODD-symmetric (self-complementary: f(u^z) = f(u) ^ 1 -> W_z(0xff) == 0 IDENTICALLY!!) when wt(z) is ODD!!
    odd_wt_z = [zi for zi, z in enumerate(h.reps) if z.bit_count() & 1]
    assert np.all(W_all[:, odd_wt_z] == 0), "Expected W_z(0xff) == 0 identically for all odd-wt z!"
    even_wt_z = [zi for zi, z in enumerate(h.reps) if (z.bit_count() & 1) == 0]
    print(f"  [EXACT IDENTITY] For ALL {len(odd_wt_z)} odd-wt C_8-orbits z, W_z(0xff) == 0 IDENTICALLY!", flush=True)

    # For even-wt z != 0: g_z(u) + 0xff.u is constant on {u, u^z} and has deg <= 3 on 7-var folded quotient -> wt divisible by 4 -> 16 | W_z(0xff)!
    # Check how many of the 65,536 profiles have 16 | W_z(0xff) for ALL even-wt z != 0!
    even_nz = [zi for zi in even_wt_z if h.reps[zi] != 0]
    div16_mask = np.all((W_all[:, even_nz] % 16) == 0, axis=1)
    n_div16 = int(div16_mask.sum())
    W_d16 = W_all[div16_mask]

    # Also check z=0: W_0(0xff) = sum_u (-1)^{f(u,u) + wt(u)}:
    # - In B0_00: f(u,u) = 0 -> W_0(0xff) = 0!
    # - In B0_11 / B1_11: f(u,u) = c57*orb57(u,u) + c113*orb113(u,u) + c99*orb99(u,u) -> fixed constant!
    W0_b000 = int(np.sum(W_d16[:, 0] == 0))
    # Check unique values of (W_ff(0xff), W_55(0xff), W_11(0xff), W_33(0xff), W_77(0xff)) among div16 survivors!
    z_short = [h.reps.index(z) for z in (0, 0xFF, 0x55, 0x11, 0x33, 0x77, 0x05, 0x0F)]
    uniq_vals = {hex(h.reps[zi]): sorted(set(int(v) for v in W_d16[:, zi])) for zi in z_short}
    print(f"  [PRIMORDIAL a=0xff SURVIVORS] div16(all even z!=0): {n_div16}/65536 | with W_0(0xff)==0 (B0_00): {W0_b000}", flush=True)
    for zk, vals in uniq_vals.items():
        print(f"    W_{zk}(0xff) values: {vals}", flush=True)

    return {
        "n_orbits": len(orbits_ff),
        "n_odd_wt_zero": len(odd_wt_z),
        "n_div16_survivors": n_div16,
        "n_b000_w0_zero": W0_b000,
        "short_orbit_values": uniq_vals,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-json", default="cert_gen45_signed_and_offdiag_ff.json")
    args = ap.parse_args()

    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 45: ASTRA SIGNED COUPLINGS + PRIMORDIAL a=0xff 16-ORBIT ENGINE ===", flush=True)
    out = {"generation": "45_SIGNED_COUPLINGS_AND_PRIMORDIAL_FF"}

    # PART 3 first (takes < 1s!)
    out["part3_primordial_ff"] = analyze_primordial_offdiag_ff()

    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()

    # ---------------- PART 1: B1_11 (e=1, Z3=1, Z6=4) SIGNED COUPLING (S_z, S_ff) & (S_z, S_55) ----------------
    print("\n================ PART 1: B1_11 (e=1, Z3=1, Z6=4) SIGNED COUPLINGS ================", flush=True)
    Path("gen35").mkdir(exist_ok=True)
    patterns = bc.audited_profiles()
    b111_walsh_rows = [rec["walsh"] for rec in json.loads(Path("gen35/b111_profiles.json").read_text())["profiles"]]
    assert len(b111_walsh_rows) == 110, f"Expected 110 B1_11 profiles, got {len(b111_walsh_rows)}"
    env1 = spois.build_cell_root_sound("B1_11", libs)
    root1, tbl = env1["root"], env1["tbl"]
    start1, direct1 = env1["origin111"], env1["cb111"]

    e = 1
    value, form = bc.symmetry(e, "label")
    extra = [(h.mapv(direct1, f), h.dot(f, value ^ start1)) for f in env1["a14_forms"]]
    extra.append((h.mapv(direct1, form), h.dot(form, start1)))
    st = s9.run_branch_cascade(lib9, root1["_buf"], root1["_quad_ids"], root1["_cub_ids"], root1["_lin_pivs"], extra, tbl, max_xl_rounds=25, verify_subst=True)
    act = sorted(set(range(111)) - st["_lin_pivs"].keys())
    _, _, y, dx = s60.build_affine_tt_basis(env1["o_tt_111"], env1["b_tt_111"], st["_lin_pivs"], act)
    orig_e = start1 ^ h.xor_selected(direct1, y)
    tan_e = [h.xor_selected(direct1, v) for v in dx]
    _, _, common, _ = bc.conditions(orig_e, tan_e, act, patterns)
    known = [s9.row_to_pset(st["_buf"], idx, tbl) for idx in st["_quad_ids"]]
    native = bc.rank_basis(common, known)
    sr_r1, _ = s60.inject_psets_into_s9(st, [common[i] for i in native], lib9, tbl)

    # Specialize Z3=1, Z6=4
    tw1 = engine.extract_full_tower(sr_r1, tbl, lib_fast, verify_zt=True)
    lf1 = next(l for l in reversed(tw1["levels"]) if l["q_mons"] and l["z_dim"])
    sr_z3 = s9.run_branch_cascade(lib9, sr_r1["_buf"], sr_r1["_quad_ids"], sr_r1["_cub_ids"], sr_r1["_lin_pivs"],
                                  engine.point_to_extra_lin_eqs(1, lf1["z_dim"], lf1["P_proj"], tw1["f_act"]), tbl, max_xl_rounds=25, verify_subst=False)
    tw2 = engine.extract_full_tower(sr_z3, tbl, lib_fast, verify_zt=True)
    lf2 = next(l for l in reversed(tw2["levels"]) if l["q_mons"] and l["z_dim"])
    sr_leaf = s9.run_branch_cascade(lib9, sr_z3["_buf"], sr_z3["_quad_ids"], sr_z3["_cub_ids"], sr_z3["_lin_pivs"],
                                    engine.point_to_extra_lin_eqs(4, lf2["z_dim"], lf2["P_proj"], tw2["f_act"]), tbl, max_xl_rounds=25, verify_subst=False)
    print(f"  [B1_11 baseline leaf] {ssig.state_sig(sr_leaf)}", flush=True)

    # Extract exact signed ideals on B1_11 leaf for pairs (0xff, 0x55), (0x11, 0xff), (0x33, 0xff), (0x77, 0xff), (0x11, 0x55), (0x33, 0x55), (0x77, 0x55), (0x01, 0xff)
    act_l = sorted(set(range(111)) - sr_leaf["_lin_pivs"].keys())
    o_l, b_l, _, _ = s60.build_affine_tt_basis(env1["o_tt_111"], env1["b_tt_111"], sr_leaf["_lin_pivs"], act_l)
    p1_pairs = [(0xFF, 0x55), (0x11, 0xFF), (0x33, 0xFF), (0x77, 0xFF), (0x11, 0x55), (0x33, 0x55), (0x77, 0x55), (0x01, 0xFF), (0x0F, 0xFF)]
    p1_report = {}
    sr_cur = sr_leaf
    for za, zb in p1_pairs:
        ia, ib = h.reps.index(za), h.reps.index(zb)
        admiss = {(int(r[ia]), int(r[ib])) for r in b111_walsh_rows}
        act_c = sorted(set(range(111)) - sr_cur["_lin_pivs"].keys())
        o_c, b_c, _, _ = s60.build_affine_tt_basis(env1["o_tt_111"], env1["b_tt_111"], sr_cur["_lin_pivs"], act_c)
        res_id = extract_joint_fiber_signed_ideal(o_c, b_c, act_c, [za, zb], admiss, max_deg=2, max_proj_dim=16, seed=45100 + za + zb)
        if not res_id["skipped"] and (res_id["psets_le2"] or res_id["psets_deg3"]):
            sr_cur, chg = s60.inject_psets_into_s9(sr_cur, res_id["psets_le2"] + res_id["psets_deg3"], lib9, tbl)
        else:
            chg = False
        sig_now = ssig.state_sig(sr_cur)
        key = f"({hex(za)},{hex(zb)})"
        p1_report[key] = {
            "d_proj": res_id["d_proj"], "skipped": res_id["skipped"],
            "n_admiss": res_id.get("n_admiss"), "n_total": res_id.get("n_total"),
            "n_le2": res_id.get("n_le2", 0), "changed": chg, "sig_after": sig_now,
        }
        print(f"  [B1_11 {key}] d_proj={res_id['d_proj']} n_le2={res_id.get('n_le2',0)} chg={chg} -> {sig_now}", flush=True)
        if sr_cur["closed_unsat"]:
            break

    # Also test Primordial a=0xff exact identities W_z(0xff)==0 for z in {0x11, 0x77, 0x55, 0xff} and 32|W_0x33(0xff) on B1_11 leaf!
    ff_report_b111 = {}
    if not sr_cur["closed_unsat"]:
        for z_ff, adm_ff in [(0x11, {(0,)}), (0x77, {(0,)}), (0x55, {(0,)}), (0xFF, {(0,)}), (0x33, {(v,) for v in range(-128, 129, 32)})]:
            act_c = sorted(set(range(111)) - sr_cur["_lin_pivs"].keys())
            o_c, b_c, _, _ = s60.build_affine_tt_basis(env1["o_tt_111"], env1["b_tt_111"], sr_cur["_lin_pivs"], act_c)
            res_ff = extract_joint_fiber_signed_ideal(o_c, b_c, act_c, [z_ff], adm_ff, max_deg=2, max_proj_dim=16, seed=45700 + z_ff, a_mask=0xFF)
            chg_ff = False
            if not res_ff["skipped"] and res_ff["psets_le2"]:
                sr_cur, chg_ff = s60.inject_psets_into_s9(sr_cur, res_ff["psets_le2"], lib9, tbl)
            ff_report_b111[hex(z_ff)] = {"d_proj": res_ff["d_proj"], "n_le2": res_ff.get("n_le2", 0), "chg": chg_ff, "sig": ssig.state_sig(sr_cur)}
            print(f"  [B1_11 PRIMORDIAL a=0xff z={hex(z_ff)}] d_proj={res_ff['d_proj']} n_le2={res_ff.get('n_le2',0)} chg={chg_ff} -> {ssig.state_sig(sr_cur)}", flush=True)
            if sr_cur["closed_unsat"]:
                break

    # Also inject l_ff * eps_05 + AC180 and check Tower!
    if not sr_cur["closed_unsat"]:
        _, _, cub_l = g40.extract_lff_and_eps05_cubic(sr_cur, env1)
        sr_cur, _ = s60.inject_psets_into_s9(sr_cur, [cub_l], lib9, tbl)
        sr_cur = engine.run_ac180("G45_B111_leaf_signed", sr_cur, env1, libs, seed=45200)
    p1_tower = g40.summarize_tower(sr_cur, tbl, lib_fast)
    print(f"  [B1_11 AFTER ALL SIGNED COUPLINGS + a=0xff + AC180] {p1_tower}", flush=True)
    out["part1_b111_leaf"] = {"pairs": p1_report, "primordial_ff": ff_report_b111, "final_tower": p1_tower}

    # ---------------- PART 2: B0_11 CLASS I (e=1, 3, 29) SIGNED COUPLINGS ----------------
    print("\n================ PART 2: B0_11 CLASS I (e=1, 3, 29) SIGNED COUPLINGS ================", flush=True)
    beta_rows, gamma_rows, _ = apo.profiles()
    env0 = spois.build_cell_root_sound("B0_11", libs)
    sr_L0, _ = s60.inject_psets_into_s9(env0["root"], [engine.L_B011_PSET], lib9, tbl)
    env_b011 = {**env0, "root": sr_L0}
    cb0, orig0 = env0["cb111"], env0["origin111"]
    ell0_mask = h.mask([1, 9, 15, 28])
    ps_ell0 = {1 << i for i, v in enumerate(cb0) if (v & ell0_mask).bit_count() & 1} | ({0} if (orig0 & ell0_mask).bit_count() & 1 else set())

    p2_report = {}
    test_cases = [
        (3, "beta", beta_rows),
        (3, "gamma", gamma_rows),
        (29, "beta", beta_rows),
        (29, "gamma", gamma_rows),
        (1, "gamma", gamma_rows),
    ]
    for e_val, sname, prof_rows in test_cases:
        sr_e = spois.fix_a14_fiber(env_b011, e_val, lib9)
        sr_e, _ = s60.inject_psets_into_s9(sr_e, [ps_ell0], lib9, tbl)
        # Inject all invariant mod-32 quadratics first
        m32_t = {}
        for ci, z in enumerate(h.reps[1:], start=1):
            bits_z = {(int(r[ci]) // 16) & 1 for r in prof_rows}
            if len(bits_z) == 1:
                m32_t[z] = next(iter(bits_z))
        act_e = sorted(set(range(111)) - sr_e["_lin_pivs"].keys())
        _, _, aff_e, tan_e = s60.build_affine_tt_basis(env_b011["o_tt_111"], env_b011["b_tt_111"], sr_e["_lin_pivs"], act_e)
        m32_p = pm32.exact_polynomials(orig0 ^ h.xor_selected(cb0, aff_e), [h.xor_selected(cb0, v) for v in tan_e], act_e, m32_t)
        sr_c, _ = s60.inject_psets_into_s9(sr_e, [p for p in m32_p.values() if p], lib9, tbl)

        # Now inject exact signed joint ideals for (0xff, 0x55), (0x11, 0x55), (0x33, 0x55), (0x77, 0x55), (0x01, 0x55)
        rec_case = {"after_mod32": ssig.state_sig(sr_c), "pairs": {}}
        for za, zb in [(0xFF, 0x55), (0x11, 0x55), (0x33, 0x55), (0x77, 0x55), (0x01, 0x55), (0x11, 0xFF), (0x33, 0xFF), (0x77, 0xFF)]:
            ia, ib = h.reps.index(za), h.reps.index(zb)
            admiss = {(int(r[ia]), int(r[ib])) for r in prof_rows}
            act_c = sorted(set(range(111)) - sr_c["_lin_pivs"].keys())
            o_c, b_c, _, _ = s60.build_affine_tt_basis(env_b011["o_tt_111"], env_b011["b_tt_111"], sr_c["_lin_pivs"], act_c)
            res_id = extract_joint_fiber_signed_ideal(o_c, b_c, act_c, [za, zb], admiss, max_deg=2, max_proj_dim=16, seed=45300 + e_val + za)
            if not res_id["skipped"] and res_id["psets_le2"]:
                sr_c, chg = s60.inject_psets_into_s9(sr_c, res_id["psets_le2"], lib9, tbl)
            else:
                chg = False
            rec_case["pairs"][f"({hex(za)},{hex(zb)})"] = {"d_proj": res_id["d_proj"], "n_le2": res_id.get("n_le2", 0), "chg": chg, "sig": ssig.state_sig(sr_c)}
            if sr_c["closed_unsat"]:
                break
        if not sr_c["closed_unsat"]:
            for z_ff, adm_ff in [(0x11, {(0,)}), (0x77, {(0,)}), (0x55, {(0,)}), (0xFF, {(0,)}), (0x33, {(v,) for v in range(-128, 129, 32)})]:
                act_c = sorted(set(range(111)) - sr_c["_lin_pivs"].keys())
                o_c, b_c, _, _ = s60.build_affine_tt_basis(env_b011["o_tt_111"], env_b011["b_tt_111"], sr_c["_lin_pivs"], act_c)
                res_ff = extract_joint_fiber_signed_ideal(o_c, b_c, act_c, [z_ff], adm_ff, max_deg=2, max_proj_dim=16, seed=45800 + e_val + z_ff, a_mask=0xFF)
                chg_ff = False
                if not res_ff["skipped"] and res_ff["psets_le2"]:
                    sr_c, chg_ff = s60.inject_psets_into_s9(sr_c, res_ff["psets_le2"], lib9, tbl)
                rec_case["pairs"][f"ff_{hex(z_ff)}"] = {"d_proj": res_ff["d_proj"], "n_le2": res_ff.get("n_le2", 0), "chg": chg_ff, "sig": ssig.state_sig(sr_c)}
                if sr_c["closed_unsat"]:
                    break
        if not sr_c["closed_unsat"]:
            sr_c = engine.run_ac180(f"G45_e{e_val}_{sname}", sr_c, env_b011, libs, seed=45400 + e_val)
        rec_case["final_tower"] = g40.summarize_tower(sr_c, tbl, lib_fast)
        p2_report[f"e{e_val}_{sname}"] = rec_case
        print(f"  [B0_11 e={e_val} {sname}] {rec_case['final_tower']}", flush=True)

    out["part2_b011_class1_signed"] = p2_report
    out["elapsed_s"] = round(time.perf_counter() - t0, 2)
    raw = json.dumps(out, indent=2, sort_keys=True)
    out["sha256"] = hashlib.sha256(raw.encode()).hexdigest()
    Path(args.out_json).write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 45 DONE in {out['elapsed_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
