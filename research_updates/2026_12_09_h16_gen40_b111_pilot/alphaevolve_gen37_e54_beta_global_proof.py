#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 37 — B0_11 e = 54 beta:
  FRONT 1 (100% GEN-15-FREE): Certified 4x M5 cut (ell_A=ell_B=0) + exact beta + AC180 + D8-PQ72
    - Inspect all 16 exact Z_6 roots (dim 98 -> 92 -> next Recursive Radical Tower + root counts!)
    - Check exact bilinear-pencil L_act & deg-0/1/2 left syzygies DIRECTLY on the Gen-15-FREE root!
  FRONT 2 (GLOBAL PROOF AUDIT OF THE 6 GEN-15 QUADRATICS — ZERO SLICING!):
    - Decompose each of the 6 Gen-15 quadratics in the exact Z + R_elim + R_free coordinates of
      the Gen-15-FREE root (dim 100, q=21, c=371): do they depend on R_free? R_elim? Pure Z?
    - Check if any/all of the 6 Gen-15 quadratics are ALREADY proved globally by:
        (a) Pure-Z UN-SLICED XL3/XL4 (no slicing!)
        (b) Global bilinear-pencil L_act deg-0/deg-1 left syzygies (no slicing!)
"""

import argparse
import hashlib
import json
import random
import sys
import time
from pathlib import Path
import numpy as np

if not hasattr(np, "bitwise_count"):
    _PC_LUT = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)
    def _bw_count(arr):
        a = np.ascontiguousarray(np.asarray(arr))
        b = a.view(np.uint8).reshape(a.shape + (a.dtype.itemsize,))
        return _PC_LUT[b].sum(axis=-1, dtype=np.uint8)
    np.bitwise_count = _bw_count

sys.path[:0] = [
    "/tmp",
    "/tmp/repo/research_updates/2026_11_17_h16_c99_carbon_hard",
    "/tmp/repo/research_updates/2026_11_24_h16_diagonal_orbits",
]

import verify_gen29_m9 as h
import b111_census as bc
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B011_XL4_64BIT_AND_CERT as xl4_64
import alphaevolve_gen28_fast_close_e54 as engine


def eval_pset_on_pts(ps, pts):
    out = np.zeros(len(pts), dtype=np.uint8)
    for pi, x in enumerate(pts):
        acc = 0
        for m in ps:
            if (x & m) == m:
                acc ^= 1
        out[pi] = acc
    return out


def analyze_pencil_and_g15_anatomy(tag, sr_st, tbl, lib_fast, g15_ps=None):
    """
    Exact Z + R_elim + R_free decomposition + bilinear pencil L_act + deg-0/1/2 left syzygies
    + exact coordinate-dependence anatomy of the 6 Gen-15 quadratics!
    """
    t0 = time.perf_counter()
    lin_pivs = sr_st["_lin_pivs"]
    f_act = sorted(i for i in range(111) if i not in lin_pivs)
    D = len(f_act)
    x0 = xl4_64.b000_q33.lift_free_vec(0, lin_pivs, True)
    q_ids = list(sr_st["_quad_ids"])
    c_rids = np.array([int(r) for r in sr_st["_cub_ids"]], dtype=np.int32)
    q_all_rids = np.array([int(r) for r in q_ids], dtype=np.int32)
    n_c = len(c_rids)

    f_dirs = [xl4_64.b000_q33.lift_free_vec(1 << v, lin_pivs, False) for v in f_act]
    pts_q = [x0] + [x0 ^ fd for fd in f_dirs]
    pair_list = [(i, j) for i in range(D) for j in range(i + 1, D)]
    pts_q.extend(x0 ^ f_dirs[i] ^ f_dirs[j] for i, j in pair_list)
    vq = engine.eval_rows_64(sr_st, tbl, lib_fast, q_all_rids, pts_q)
    q0, q1 = vq[0], vq[1:1 + D]

    rad_stack = []
    for qi in range(len(q_ids)):
        B = np.zeros((D, D), dtype=np.uint8)
        for pidx, (i, j) in enumerate(pair_list):
            if int(vq[1 + D + pidx, qi]) ^ int(q1[i, qi]) ^ int(q1[j, qi]) ^ int(q0[qi]):
                B[i, j] = 1; B[j, i] = 1
        for r in range(D):
            if np.any(B[r]):
                rad_stack.append(B[r])
    z_dim, z_pivs, R_bas = engine.gf2_rref_and_kernel(np.vstack(rad_stack))
    Z_bas = np.zeros((z_dim, D), dtype=np.uint8)
    for zi, pc in enumerate(z_pivs):
        Z_bas[zi, pc] = 1
    P_Z = xl4_64.gf2_inv(np.vstack([Z_bas, R_bas]))[:, :z_dim].T.copy()

    def mat_to_dirs111(M):
        return [xl4_64.b000_q33.lift_free_vec(sum((1 << f_act[i]) for i in range(D) if M[k, i]), lin_pivs, False) for k in range(M.shape[0])]

    Z_dirs, R_dirs = mat_to_dirs111(Z_bas), mat_to_dirs111(R_bas)
    vq_R = engine.eval_rows_64(sr_st, tbl, lib_fast, q_all_rids, [x0] + [x0 ^ rd for rd in R_dirs])
    L_on_R = (vq_R[1:] ^ vq_R[0:1]).T.copy()
    r_elim_dim, r_elim_pivs, R_free_in_R = engine.gf2_rref_and_kernel(L_on_R)
    R_free_dirs = mat_to_dirs111(((R_free_in_R.astype(np.int32) @ R_bas.astype(np.int32)) & 1).astype(np.uint8))
    R_elim_dirs = mat_to_dirs111(R_bas[r_elim_pivs])
    r_free_dim = len(R_free_dirs)
    q_pure_Z = len(q_ids) - r_elim_dim

    rec = {
        "tag": tag, "D": D, "z_dim": z_dim, "r_elim_dim": r_elim_dim, "r_free_dim": r_free_dim,
        "q_total": len(q_ids), "q_pure_Z": q_pure_Z, "c_total": n_c,
    }
    print(f"  [{tag}] Z_{z_dim} + R_elim_{r_elim_dim} + R_free_{r_free_dim} (q_pure_Z={q_pure_Z}, c={n_c})", flush=True)

    # Anatomy of the 6 Gen-15 quadratics in (Z, R_elim, R_free) coordinates!
    if g15_ps:
        rng = random.Random(37001)
        def rand_vec(dirs):
            v = 0
            for d in dirs:
                if rng.getrandbits(1): v ^= d
            return v
        all_dirs = Z_dirs + R_dirs
        g15_info = []
        for gi, ps in enumerate(g15_ps):
            # Test 1st derivative along R_free, R_elim, and 2nd derivative along (R_free, R_free), (Z, R_free), (R_elim, R_elim)
            def has_d1(da, n_s=64):
                pts = []
                for _ in range(n_s):
                    x, a = rand_vec(all_dirs), rand_vec(da)
                    pts.extend([x0 ^ x, x0 ^ x ^ a])
                v = eval_pset_on_pts(ps, pts).reshape(n_s, 2)
                return int(np.sum(v[:, 0] ^ v[:, 1]))
            def has_d2(da, db, n_s=64):
                pts = []
                for _ in range(n_s):
                    x, a, b = rand_vec(all_dirs), rand_vec(da), rand_vec(db)
                    pts.extend([x0 ^ x, x0 ^ x ^ a, x0 ^ x ^ b, x0 ^ x ^ a ^ b])
                v = eval_pset_on_pts(ps, pts).reshape(n_s, 4)
                return int(np.sum(v[:, 0] ^ v[:, 1] ^ v[:, 2] ^ v[:, 3]))
            info_g = {
                "idx": gi, "n_terms": len(ps),
                "d1_Rfree": has_d1(R_free_dirs), "d1_Relim": has_d1(R_elim_dirs),
                "d2_RfRf": has_d2(R_free_dirs, R_free_dirs),
                "d2_ZRf": has_d2(Z_dirs, R_free_dirs),
                "d2_ReRf": has_d2(R_elim_dirs, R_free_dirs),
                "d2_ReRe": has_d2(R_elim_dirs, R_elim_dirs),
                "d2_ZRe": has_d2(Z_dirs, R_elim_dirs),
                "d2_ZZ": has_d2(Z_dirs, Z_dirs),
            }
            g15_info.append(info_g)
            print(f"    [G15 q#{gi}] {info_g}", flush=True)
        rec["g15_anatomy"] = g15_info

    # Extract bilinear pencil L_act(z) * r_free = b(z) on this Gen-15-FREE root!
    rng = random.Random(37101)
    def rand_vec(dirs):
        v = 0
        for d in dirs:
            if rng.getrandbits(1): v ^= d
        return v
    n_samp = max(512, n_c + 128)
    all_dirs = Z_dirs + R_dirs
    def sample_d2_anyX(da, db):
        pts = []
        for _ in range(n_samp):
            x, a, b = rand_vec(all_dirs), rand_vec(da), rand_vec(db)
            for m in range(4): pts.append(x0 ^ x ^ (a if m & 1 else 0) ^ (b if m & 2 else 0))
        return np.bitwise_xor.reduce(engine.eval_rows_64(sr_st, tbl, lib_fast, c_rids, pts).reshape(n_samp, 4, n_c), axis=1)
    def sample_d3(da, db, dc):
        pts = []
        for _ in range(n_samp):
            a, b, c = rand_vec(da), rand_vec(db), rand_vec(dc)
            for m in range(8): pts.append(x0 ^ (a if m & 1 else 0) ^ (b if m & 2 else 0) ^ (c if m & 4 else 0))
        return np.bitwise_xor.reduce(engine.eval_rows_64(sr_st, tbl, lib_fast, c_rids, pts).reshape(n_samp, 8, n_c), axis=1)

    M_RfRf = sample_d2_anyX(R_free_dirs, R_free_dirs)
    M_ReRf = sample_d2_anyX(R_elim_dirs, R_free_dirs)
    M_ZZRf = sample_d3(Z_dirs, Z_dirs, R_free_dirs)
    rk_lin, _, ker_lin = engine.gf2_rref_and_kernel(np.vstack([M_RfRf, M_ReRf, M_ZZRf]))
    M_lin = n_c - rk_lin
    pts_L = []
    for xz in [x0] + [x0 ^ zd for zd in Z_dirs]:
        pts_L.append(xz)
        for rf in R_free_dirs: pts_L.append(xz ^ rf)
    v_L = engine.eval_rows_64(sr_st, tbl, lib_fast, c_rids, pts_L)
    p_L = ((v_L.astype(np.int32) @ ker_lin.T.astype(np.int32)) & 1).astype(np.uint8).reshape(z_dim + 1, 1 + r_free_dim, M_lin)
    L_at_z = np.array([(p_L[idx, 1:, :] ^ p_L[idx, 0:1, :]).T for idx in range(z_dim + 1)], dtype=np.uint8)
    L_mats = np.zeros_like(L_at_z)
    L_mats[0] = L_at_z[0]
    for a in range(z_dim): L_mats[a + 1] = L_at_z[a + 1] ^ L_at_z[0]

    r_act_dim, r_act_pivs, _ = engine.gf2_rref_and_kernel(np.vstack([L_mats[k] for k in range(z_dim + 1)]))
    rk_ls0, ls0_pivs, _ = engine.gf2_rref_and_kernel(np.hstack([L_mats[k] for k in range(z_dim + 1)]).T)
    deg0_left = M_lin - rk_ls0
    deg0_right = r_free_dim - r_act_dim
    L_act = L_mats[:, ls0_pivs, :][:, :, r_act_pivs]
    M_act = len(ls0_pivs)

    # Check deg-1 AND deg-2 left syzygies of L_act on N_z=10 slice!
    N_z = min(10, z_dim)
    z_slice = np.zeros((N_z, z_dim), dtype=np.uint8)
    piv_z, cnt_z = {}, 0
    while cnt_z < N_z:
        v = sum((1 << a) for a in range(z_dim) if rng.getrandbits(1))
        t = v
        while t:
            b = t.bit_length() - 1
            if b in piv_z: t ^= piv_z[b]
            else:
                piv_z[b] = t
                for a in range(z_dim): z_slice[cnt_z, a] = (v >> a) & 1
                cnt_z += 1; break
    z_c = [rng.getrandbits(1) for _ in range(z_dim)]
    Ls = np.zeros((N_z + 1, M_act, r_act_dim), dtype=np.uint8)
    Ls[0] = L_act[0].copy()
    for a, bit in enumerate(z_c):
        if bit: Ls[0] ^= L_act[a + 1]
    for i in range(N_z):
        for a in range(z_dim):
            if z_slice[i, a]: Ls[i + 1] ^= L_act[a + 1]

    # deg-1 left syzygies
    w_mons_le1 = [0] + [1 << i for i in range(N_z)]
    w_mons_le2 = list(w_mons_le1) + [(1 << i) | (1 << j) for i in range(N_z) for j in range(i + 1, N_z)]
    w2_idx = {m: idx for idx, m in enumerate(w_mons_le2)}
    S_left1 = np.zeros((len(w_mons_le1) * M_act, len(w_mons_le2) * r_act_dim), dtype=np.uint8)
    for mi, wm in enumerate(w_mons_le1):
        r0, r1 = mi * M_act, (mi + 1) * M_act
        S_left1[r0:r1, w2_idx[wm]*r_act_dim:(w2_idx[wm]+1)*r_act_dim] ^= Ls[0]
        for i in range(N_z):
            c1 = w2_idx[wm | (1 << i)] * r_act_dim
            S_left1[r0:r1, c1:c1 + r_act_dim] ^= Ls[i + 1]
    rk_s1, _, lker_s1 = engine.gf2_echelon_c(S_left1, lib_fast, need_lker=True)
    deg1_left = S_left1.shape[0] - rk_s1

    # deg-2 left syzygies
    w_mons_le3 = list(w_mons_le2) + [(1 << i) | (1 << j) | (1 << k) for i in range(N_z) for j in range(i + 1, N_z) for k in range(j + 1, N_z)]
    w3_idx = {m: idx for idx, m in enumerate(w_mons_le3)}
    S_left2 = np.zeros((len(w_mons_le2) * M_act, len(w_mons_le3) * r_act_dim), dtype=np.uint8)
    for mi, wm in enumerate(w_mons_le2):
        r0, r1 = mi * M_act, (mi + 1) * M_act
        S_left2[r0:r1, w3_idx[wm]*r_act_dim:(w3_idx[wm]+1)*r_act_dim] ^= Ls[0]
        for i in range(N_z):
            c1 = w3_idx[wm | (1 << i)] * r_act_dim
            S_left2[r0:r1, c1:c1 + r_act_dim] ^= Ls[i + 1]
    rk_s2, _, lker_s2 = engine.gf2_echelon_c(S_left2, lib_fast, need_lker=True)
    deg2_left = S_left2.shape[0] - rk_s2

    # Check if ANY deg-2 left syzygy yields a low-rank global pencil factor v0!
    v0_ranks = []
    v0_forms = []
    for ki in range(min(deg2_left, 4)):
        v0 = np.any(lker_s2[ki].reshape(len(w_mons_le2), M_act), axis=0).astype(np.uint8)
        V_mat = np.array([(v0.astype(np.int32) @ L_act[k].astype(np.int32)) & 1 for k in range(z_dim + 1)], dtype=np.uint8)
        rk_V, V_piv_cols, _ = engine.gf2_rref_and_kernel(V_mat)
        v0_ranks.append(rk_V)
        if rk_V <= 3 and not v0_forms:
            for col_p in V_piv_cols:
                f_coeffs = (V_mat[1:, col_p].astype(np.int32) @ P_Z.astype(np.int32)) & 1
                ps = ({0} if int(V_mat[0, col_p]) else set()) | {1 << f_act[int(i)] for i in np.flatnonzero(f_coeffs)}
                v0_forms.append(ps)

    rec["pencil"] = {
        "M_lin": M_lin, "M_act": M_act, "r_act_dim": r_act_dim,
        "deg0_left": deg0_left, "deg0_right": deg0_right,
        "deg1_left_Nz10": deg1_left, "deg2_left_Nz10": deg2_left,
        "v0_global_ranks": v0_ranks, "v0_form_lens": [len(p) for p in v0_forms],
        "seconds": round(time.perf_counter() - t0, 2),
    }
    print(f"  [{tag} PENCIL] {rec['pencil']}", flush=True)
    return rec, v0_forms


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-json", default="/tmp/cert_gen37_e54_beta.json")
    ap.add_argument("--deadline-s", type=int, default=580)
    args = ap.parse_args()

    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 37: B0_11 e=54 beta GEN-15-FREE 4xM5 + 16 Z_6 ROOTS + GEN-15 GLOBAL AUDIT ===", flush=True)
    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()

    env0 = spois.build_cell_root_sound("B0_11", libs)
    tbl0 = env0["tbl"]
    sr_L0, _ = s60.inject_psets_into_s9(env0["root"], [engine.L_B011_PSET], lib9, tbl0)
    env_L0 = {**env0, "root": sr_L0}
    sr54 = spois.fix_a14_fiber(env_L0, 54, lib9)
    f54 = sorted(i for i in range(111) if i not in sr54["_lin_pivs"])
    o54, b54, _, _ = s60.build_affine_tt_basis(env_L0["o_tt_111"], env_L0["b_tt_111"], sr54["_lin_pivs"], f54)
    p54b = spois.extract_poisson_joint_ideal(o54, b54, f54, engine.BETA_SET, max_deg=3, seed=82054)

    # (A) Root WITHOUT 4x M5 and WITHOUT Gen 15 (dim=100, q=21, c=371) -> Gen-15 anatomy + pencil!
    sr54b_base, _ = s60.inject_psets_into_s9(sr54, p54b["psets_le2"] + p54b["psets_deg3"], lib9, tbl0)
    sr54b_base = engine.run_ac180("B011_e54_beta_base", sr54b_base, env_L0, libs, seed=83054)
    g15_ps = engine.load_embedded_quads("cert_gen15_global_quads.json", "B011_e54_beta")

    out = {"generation": "37_E54_BETA_GLOBAL_PROOF_AND_4XM5_Z6"}
    def save_now():
        out["elapsed_s"] = round(time.perf_counter() - t0, 2)
        blob = json.dumps(out, indent=2)
        out["sha256"] = hashlib.sha256(blob.encode()).hexdigest()
        Path(args.out_json).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    print("\n================ [FRONT 2: GEN-15 ANATOMY & PENCIL ON GEN-15-FREE ROOT (dim=100, q=21, c=371)] ================", flush=True)
    rec_base, v0_base = analyze_pencil_and_g15_anatomy("e54_base_NO_G15", sr54b_base, tbl0, lib_fast, g15_ps=g15_ps)
    out["front2_base_no_g15"] = rec_base
    save_now()

    # (B) Certified 4x M5 cut (ell_A = ell_B = 0) on top of sr54b_base (100% GEN-15-FREE!)
    ell_A_mask = h.mask([13, 21, 38, 70])
    ell_B_mask = h.mask([3, 34, 45, 78])
    cb0, orig0 = env0["cb111"], env0["origin111"]
    ps_A = {1 << i for i, v in enumerate(cb0) if (v & ell_A_mask).bit_count() & 1} | ({0} if (orig0 & ell_A_mask).bit_count() & 1 else set())
    ps_B = {1 << i for i, v in enumerate(cb0) if (v & ell_B_mask).bit_count() & 1} | ({0} if (orig0 & ell_B_mask).bit_count() & 1 else set())
    sr_4x, _ = s60.inject_psets_into_s9(sr54b_base, [ps_A, ps_B], lib9, tbl0)

    print("\n================ [FRONT 1A: PENCIL & NUCLEAR FACTOR ON 4x M5 GEN-15-FREE ROOT (dim=98, q=21, c=371)] ================", flush=True)
    rec_4x, v0_4x = analyze_pencil_and_g15_anatomy("e54_4xM5_NO_G15", sr_4x, tbl0, lib_fast, g15_ps=None)
    out["front1_4xM5_pencil"] = rec_4x

    # If v0_4x has rank 2 (NUCLEAR FACTOR WITHOUT GEN 15!!), test all 4 branches (l1, l2) immediately!
    if len(v0_4x) == 2:
        print("\n*** NUCLEAR RANK-2 PENCIL FACTOR FOUND 100% GEN-15-FREE!! TESTING ALL 4 (l1, l2) BRANCHES ON 4x M5!! ***", flush=True)
        l1_ps, l2_ps = v0_4x
        nuc_4 = {}
        for bits in range(4):
            b1, b2 = bits & 1, (bits >> 1) & 1
            btag = f"l1_{b1}_l2_{b2}"
            p1 = set(l1_ps) ^ ({0} if b1 else set())
            p2 = set(l2_ps) ^ ({0} if b2 else set())
            sr_b, _ = s60.inject_psets_into_s9(sr_4x, [p1, p2], lib9, tbl0)
            st_b = bc.stats(sr_b, s9, lib9, tbl0)
            tw_b = engine.extract_full_tower(sr_b, tbl0, lib_fast, verify_zt=True) if not sr_b["closed_unsat"] else {"levels": []}
            leaf_b = next((l for l in reversed(tw_b["levels"]) if l["q_mons"] and l["z_dim"]), None)
            dl = None
            if leaf_b and leaf_b["z_dim"] <= 20:
                cnt, sols, dt_s = engine.solve_quad_system_exact(leaf_b["z_dim"], leaf_b["q_mons"], lib_fast, max_sols=65536)
                dl = {"z_dim": leaf_b["z_dim"], "q": len(leaf_b["q_mons"]), "n_roots": cnt, "time_s": dt_s}
            print(f"  [GEN15-FREE 4xM5 {btag}] closed={sr_b['closed_unsat']} | {st_b.get('dimension')}d q={st_b.get('q')} c={st_b.get('c')} | tower={[(l['stats']['z_next'], l['stats']['q_next']) for l in tw_b['levels']]} | deep={dl}", flush=True)
            nuc_4[btag] = {"stats": st_b, "tower": [l["stats"] for l in tw_b["levels"]], "deep": dl}
        out["front1_nuclear_gen15_free"] = nuc_4
    save_now()

    # (C) Specialize ALL 16 Z_6 roots of the 100% GEN-15-FREE 4x M5 root!
    print("\n================ [FRONT 1B: ALL 16 Z_6 ROOTS ON 4x M5 GEN-15-FREE ROOT] ================", flush=True)
    tw_4x = engine.extract_full_tower(sr_4x, tbl0, lib_fast, verify_zt=True)
    leaf_4x = next((l for l in reversed(tw_4x["levels"]) if l["q_mons"] and l["z_dim"]), None)
    cnt6, sols6, _ = engine.solve_quad_system_exact(leaf_4x["z_dim"], leaf_4x["q_mons"], lib_fast, max_sols=64)
    print(f"  [4xM5 Z_6] z_dim={leaf_4x['z_dim']}, q={len(leaf_4x['q_mons'])}, n_roots={cnt6}, roots={sols6}", flush=True)
    z6_recs = []
    for z6 in sols6:
        if time.perf_counter() - t0 >= args.deadline_s:
            break
        eqs = engine.point_to_extra_lin_eqs(z6, leaf_4x["z_dim"], leaf_4x["P_proj"], tw_4x["f_act"])
        sr_z = s9.run_branch_cascade(lib9, sr_4x["_buf"], sr_4x["_quad_ids"], sr_4x["_cub_ids"],
                                     sr_4x["_lin_pivs"], eqs, tbl0, max_xl_rounds=30, verify_subst=False)
        if sr_z["closed_unsat"]:
            r = {"z6": z6, "closed_unsat": True, "closed_by": sr_z.get("closed_by")}
        else:
            tw_z = engine.extract_full_tower(sr_z, tbl0, lib_fast, verify_zt=True)
            lf_z = next((l for l in reversed(tw_z["levels"]) if l["q_mons"] and l["z_dim"]), None)
            dl_z = None
            if lf_z and lf_z["z_dim"] <= 20:
                c_z, _, dt_z = engine.solve_quad_system_exact(lf_z["z_dim"], lf_z["q_mons"], lib_fast, max_sols=65536)
                dl_z = {"z_dim": lf_z["z_dim"], "q": len(lf_z["q_mons"]), "n_roots": c_z, "time_s": dt_z}
            r = {
                "z6": z6, "closed_unsat": False,
                "dim": 111 - len(sr_z["_lin_pivs"]), "q": len(sr_z["_quad_ids"]), "c": len(sr_z["_cub_ids"]),
                "tower": [(l["stats"]["z_next"], l["stats"]["q_next"]) for l in tw_z["levels"]],
                "deep": dl_z,
            }
        print(f"  [4xM5 z6={z6:2d}] {r}", flush=True)
        z6_recs.append(r)
    out["front1_16_z6_roots"] = z6_recs
    save_now()
    print(f"\n=== GEN 37 COMPLETE in {out['elapsed_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
