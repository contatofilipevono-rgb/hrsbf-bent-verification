#!/usr/bin/env python3
"""
SOLVE_B000_K1_XL4_YALIGNED_WESS.py

Pure-algebraic Frente 1A + 1B for C5-free B0_00, K=1, e=11 (dim=99, quads=20, cubs=370)
using Claude's 33 universal quartics (b000_torre_inj/b000_k1_e11_33quarticas.json.gz)
and the C/OpenMP MAC_D4 engine from SOLVE_B111_S11_XL4_PROTO.py.

Parts (all 0-mismatch ZT checked on 8 random slice points per slice):
  1A-i : Exact y_j & W_ess Linear Algebra Census (ranks, U_per4, U_small4, overlaps with bas[:k]).
  1A-ii: Y-Aligned Affine Slices (no W_ess fixing) keeping targeted quartic subspaces 100% intact
         (Y_PER4_28, Y_PER4_32, Y_01_11_26, Y_PAIR_0F_2D_26; 2 random origins each) + XL4_base + 33Q + 2-round XL4 feedback.
  1B   : W_ess-Aligned Open Branches at k_fix in --kfix-list (default 10,12,14,16),
         running XL4_base + 33Q + 2-round XL4 feedback on N_s = min(dim_b, --ns-max).
"""

import argparse
import ctypes
import gzip
import json
import random
import sys
import time
from pathlib import Path
import numpy as np

WORK_DIR = Path(__file__).resolve().parent
TORRE_B000_DIR = WORK_DIR / "b000_torre_inj"
sys.path.insert(0, str(WORK_DIR))

import SOLVE_STEP9_8BRANCH_CUBIC_DROP as s9
import SOLVE_STEP45A_B000_PARALLEL_CLOSER as s45a
import SOLVE_B000_K1_WESS_PILOT as pilot
import SOLVE_B111_S11_XL4_PROTO as xl4p
import SOLVE_B000_K1_XL4_33QUARTICS as b000_q33


def reduce_form_mod_lin_pivs(fm_111, lin_pivs):
    """Reduce a 111-bit linear form mask modulo lin_pivs into free variables -> (reduced_mask, const_shift)."""
    m = int(fm_111)
    c = 0
    while True:
        changed = False
        for lp, (pv, pr) in lin_pivs.items():
            if (m >> lp) & 1:
                m ^= pv
                c ^= pr
                changed = True
        if not changed:
            break
    return m, (c & 1)


def gf2_basis(masks):
    """Return (rank, list_of_original_indep_masks) over GF(2)."""
    pivs = {}
    indep = []
    for m in masks:
        v = int(m)
        while v:
            b = v.bit_length() - 1
            if b in pivs:
                v ^= pivs[b]
            else:
                pivs[b] = v
                indep.append(int(m))
                break
    return len(indep), indep


def gf2_rank(masks):
    return gf2_basis(masks)[0]


def gf2_intersect_dim(masks_a, masks_b):
    ra = gf2_rank(masks_a)
    rb = gf2_rank(masks_b)
    rab = gf2_rank(list(masks_a) + list(masks_b))
    return ra + rb - rab


def build_subspace_aligned_slice(sr_state, target_forms_111, N_s_req, rng):
    """
    Construct an affine slice S = x_const + V (dim V = N_s = min(N_s_req, dim_free)) inside sr_state
    whose direction basis V is a generic right-inverse / section of U = span(target_forms_111 mod _lin_pivs):
      - Takes up to N_s linearly independent reduced forms U_bas (rank r <= N_s).
      - Builds V_free = [v_0, ..., v_{r-1}, v_r, ..., v_{N_s-1}] where:
          * v_0..v_{r-1} is a generic right-inverse of RREF(U_bas) (adds random U^perp component),
          * v_r..v_{N_s-1} are random linearly independent directions in U^perp.
      - Guarantees every form in span(U_bas) restricts faithfully (exact rank r on S).
    Returns: (N_s, r_aligned, x_const, dir_x)
    """
    lin_pivs = sr_state["_lin_pivs"]
    f_act = sorted(i for i in range(111) if i not in lin_pivs)
    dim_free = len(f_act)
    N_s = min(N_s_req, dim_free)

    if dim_free <= N_s_req:
        x_const = b000_q33.lift_free_vec(0, lin_pivs, True)
        dir_x = [b000_q33.lift_free_vec(1 << v, lin_pivs, False) for v in f_act]
        red_all = [reduce_form_mod_lin_pivs(fm, lin_pivs)[0] for fm in target_forms_111]
        return dim_free, gf2_rank(red_all), x_const, dir_x

    # 1. Reduce target forms mod lin_pivs and take up to N_s independent forms
    red_forms = [reduce_form_mod_lin_pivs(fm, lin_pivs)[0] for fm in target_forms_111]
    _, u_indep_all = gf2_basis(red_forms)
    u_bas = u_indep_all[:N_s]
    r = len(u_bas)

    # 2. Express U_bas in local indices 0..dim_free-1 and compute RREF
    var_to_pos = {v: idx for idx, v in enumerate(f_act)}
    rows = []
    for um in u_bas:
        rm = 0
        tmp = um
        while tmp:
            lb = tmp & -tmp
            v = lb.bit_length() - 1
            rm |= (1 << var_to_pos[v])
            tmp ^= lb
        rows.append(rm)

    piv_cols = []
    cur_r = 0
    for col in range(dim_free):
        if cur_r >= r:
            break
        piv_i = -1
        for i in range(cur_r, r):
            if (rows[i] >> col) & 1:
                piv_i = i
                break
        if piv_i < 0:
            continue
        rows[cur_r], rows[piv_i] = rows[piv_i], rows[cur_r]
        for i in range(r):
            if i != cur_r and ((rows[i] >> col) & 1):
                rows[i] ^= rows[cur_r]
        piv_cols.append(col)
        cur_r += 1
    assert len(piv_cols) == r, f"RREF rank mismatch: {len(piv_cols)} vs {r}"

    piv_set = set(piv_cols)
    np_cols = [c for c in range(dim_free) if c not in piv_set]

    # 3. Exact basis of U^perp (dimension dim_free - r) in 111-bit free coordinates
    u_perp_basis = []
    for q in np_cols:
        w = 1 << f_act[q]
        for a, pc in enumerate(piv_cols):
            if (rows[a] >> q) & 1:
                w |= (1 << f_act[pc])
        u_perp_basis.append(w)

    def rand_in_u_perp():
        w = 0
        for bvec in u_perp_basis:
            if rng.getrandbits(1):
                w ^= bvec
        return w

    # 4. Build generic right-inverse v_0..v_{r-1} + (N_s - r) random indep vectors in U^perp
    v_free = []
    for a, pc in enumerate(piv_cols):
        v_free.append((1 << f_act[pc]) ^ rand_in_u_perp())

    n_extra = N_s - r
    if n_extra > 0:
        extra_pivs = {}
        extra_vecs = []
        while len(extra_vecs) < n_extra:
            cand = rand_in_u_perp()
            t = cand
            while t:
                b = t.bit_length() - 1
                if b in extra_pivs:
                    t ^= extra_pivs[b]
                else:
                    extra_pivs[b] = t
                    extra_vecs.append(cand)
                    break
        v_free.extend(extra_vecs)

    assert gf2_rank(v_free) == N_s, "V_free not full rank!"

    # 5. Random origin x_const + lifted dir_x
    free_const = 0
    for v in f_act:
        if rng.getrandbits(1):
            free_const |= (1 << v)
    x_const = b000_q33.lift_free_vec(free_const, lin_pivs, True)
    dir_x = [b000_q33.lift_free_vec(vf, lin_pivs, False) for vf in v_free]

    # 6. Zero-Trust assert: restricted rank of u_bas on S equals r!
    res_u_masks = [
        sum((1 << i) for i in range(N_s) if ((dir_x[i] & um).bit_count() & 1))
        for um in u_bas
    ]
    assert gf2_rank(res_u_masks) == r, f"Aligned slice lost rank: {gf2_rank(res_u_masks)} != {r}"
    return N_s, r, x_const, dir_x


def run_xl4_core_fb2(tag, sr_state, N_s, x_const, dir_x, parsed_eqs, tbl, lib_xl4, rng_zt):
    """
    Run FULL XL4_base -> +33 universal quartics -> up to 2 rounds of XL4 feedback from deg<=3 drops
    on the given affine slice (N_s, x_const, dir_x). Asserts 0 ZT mismatches on 8 random slice points.
    """
    t0 = time.perf_counter()
    deg4_tbl = xl4p.build_deg4_col_tables(N_s)
    N_col, n_cw = deg4_tbl["N_col"], deg4_tbl["n_cw"]
    pt_deg = deg4_tbl["pt_deg"]
    mul_col = deg4_tbl["mul_col"]

    # 1. Restrict quads & cubics from sr_state to S in C/OpenMP
    n_q_in = len(sr_state["_quad_ids"])
    n_c_in = len(sr_state["_cub_ids"])
    all_ids = np.array(list(sr_state["_quad_ids"]) + list(sr_state["_cub_ids"]), dtype=np.int32)
    x_const_bit = np.array([(x_const >> v) & 1 for v in range(111)], dtype=np.uint8)
    x_u_mask = np.array([sum((1 << i) for i in range(N_s) if (dir_x[i] >> v) & 1) for v in range(111)], dtype=np.uint32)
    qc_mat = np.zeros((len(all_ids), n_cw), dtype=np.uint64)
    if len(all_ids) > 0:
        lib_xl4.restrict_s9_rows_deg3_c(
            N_s, N_col, n_cw, deg4_tbl["counts"][0],
            deg4_tbl["pt_mask"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
            deg4_tbl["pt_deg"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_0"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_1"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_2"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            tbl["n"], tbl["n_cols"], tbl["n_col_words"],
            tbl["col_deg"], tbl["col_v0"], tbl["col_v1"], tbl["col_v2"],
            x_u_mask.ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
            x_const_bit.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            len(all_ids), all_ids.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            sr_state["_buf"],
            qc_mat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        )
    q_rows = [qc_mat[i] for i in range(n_q_in)]
    c_rows = [qc_mat[n_q_in + i] for i in range(n_c_in)]

    # 2. Restrict all 33 universal quartics to S + 8-pt ZT check
    test_us = [rng_zt.getrandbits(N_s) for _ in range(8)]
    test_xs = []
    for um in test_us:
        xv = x_const
        for i in range(N_s):
            if (um >> i) & 1:
                xv ^= dir_x[i]
        test_xs.append(xv)

    quart_rows = []
    zt_slice_mis = 0
    for key, _z_val, _t_bit, fmasks, poly in parsed_eqs:
        r4 = xl4p.restrict_compact_poly_to_anf(fmasks, poly, 0, x_const, dir_x, deg4_tbl, lib_xl4)
        quart_rows.append((key, r4))
        for um, xv in zip(test_us, test_xs):
            v_anf = xl4p.eval_anf_row_at_u(r4, um, deg4_tbl)
            v_dir = xl4p.eval_compact_y_poly_scalar(fmasks, poly, xv)
            if v_anf != v_dir:
                zt_slice_mis += 1
    assert zt_slice_mis == 0, f"CRITICAL: restricted ANF ZT mismatches={zt_slice_mis}!"

    # 3. Echelon helpers
    t_xl = time.perf_counter()
    piv_buf = np.zeros((N_col, n_cw), dtype=np.uint64)
    piv_row_idx = np.full(N_col, -1, dtype=np.int32)
    n_pivs = ctypes.c_int(0)

    def insert_rows(row_list):
        if not row_list:
            return []
        mat = np.ascontiguousarray(np.vstack(row_list), dtype=np.uint64)
        new_cols = np.zeros(len(row_list), dtype=np.int32)
        added = lib_xl4.echelon_insert_batch(
            len(row_list), N_col, n_cw,
            mat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            piv_buf.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            piv_row_idx.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            ctypes.byref(n_pivs),
            new_cols.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        )
        return [int(new_cols[i]) for i in range(added)]

    def mul_row(src_row, var_i):
        dst = np.zeros(n_cw, dtype=np.uint64)
        lib_xl4.mul_anf_row_by_var(
            N_col, n_cw,
            src_row.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            mul_col[var_i].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            dst.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        )
        return dst

    def count_by_deg(cols):
        d = {4: 0, 3: 0, 2: 0, 1: 0, 0: 0}
        for c in cols:
            d[int(pt_deg[c])] += 1
        return d

    def is_unsat():
        return bool(piv_row_idx[N_col - 1] >= 0)

    # 4. Build FULL XL4_base: {q, u_i*q, u_i*u_j*q, c, u_i*c}
    base_cols = []
    n_base_rows = 0
    base_cols.extend(insert_rows(q_rows))
    n_base_rows += len(q_rows)

    uq_rows = []
    for qr in q_rows:
        for i in range(N_s):
            uq_rows.append(mul_row(qr, i))
    base_cols.extend(insert_rows(uq_rows))
    n_base_rows += len(uq_rows)

    for i in range(N_s):
        batch = []
        for qi in range(len(q_rows)):
            uqr = uq_rows[qi * N_s + i]
            for j in range(i + 1, N_s):
                batch.append(mul_row(uqr, j))
        base_cols.extend(insert_rows(batch))
        n_base_rows += len(batch)

    base_cols.extend(insert_rows(c_rows))
    n_base_rows += len(c_rows)
    for i in range(N_s):
        batch = [mul_row(cr, i) for cr in c_rows]
        base_cols.extend(insert_rows(batch))
        n_base_rows += len(batch)

    base_by_deg = count_by_deg(base_cols)
    base_rank = int(n_pivs.value)
    base_unsat = is_unsat()
    dt_base = time.perf_counter() - t_xl

    # 5. Insert all 33 universal quartics modulo FULL XL4_base
    q33_new_cols = []
    q33_new_details = []
    for key, r4 in quart_rows:
        nc = insert_rows([r4])
        if nc:
            q33_new_cols.append(nc[0])
            q33_new_details.append({"key": key, "piv_deg": int(pt_deg[nc[0]]), "piv_col": int(nc[0])})
    q33_by_deg = count_by_deg(q33_new_cols)
    unsat_after_33q = is_unsat()

    # 6. Up to 2 rounds of FULL degree-4 XL4 feedback from deg<=3 drops:
    #    deg 3 -> {u_i}; deg 2 -> {u_i, u_i u_j}; deg 1 -> {u_i, u_i u_j, u_i u_j u_k}.
    def run_feedback_round(seed_cols):
        new_all = []
        drops = [c for c in seed_cols if 1 <= int(pt_deg[c]) <= 3]
        if not drops or is_unsat():
            return len(drops), new_all
        for c in drops:
            if is_unsat():
                break
            d = int(pt_deg[c])
            prow = piv_buf[piv_row_idx[c]]
            # Degree-1 multipliers: u_i
            u1_rows = [mul_row(prow, i) for i in range(N_s)]
            new_all.extend(insert_rows(u1_rows))
            if d == 3 or is_unsat():
                continue
            # Degree-2 multipliers: u_i * u_j (for d == 2 or d == 1)
            u2_by_i = []
            for i in range(N_s):
                if is_unsat():
                    break
                b2 = [mul_row(u1_rows[i], j) for j in range(i + 1, N_s)]
                new_all.extend(insert_rows(b2))
                if d == 1:
                    u2_by_i.append((i, b2))
            if d == 2 or is_unsat():
                continue
            # Degree-3 multipliers: u_i * u_j * u_k (for d == 1)
            for i, b2 in u2_by_i:
                if is_unsat():
                    break
                for idx_j, j in enumerate(range(i + 1, N_s)):
                    if is_unsat():
                        break
                    uij = b2[idx_j]
                    b3 = [mul_row(uij, k) for k in range(j + 1, N_s)]
                    if b3:
                        new_all.extend(insert_rows(b3))
        return len(drops), new_all

    fb1_seeds, fb1_cols = run_feedback_round(q33_new_cols)
    fb1_by_deg = count_by_deg(fb1_cols)
    unsat_after_fb1 = is_unsat()

    fb2_seeds, fb2_cols = run_feedback_round(fb1_cols)
    fb2_by_deg = count_by_deg(fb2_cols)
    final_unsat = is_unsat()

    res = {
        "tag": tag,
        "N_s": int(N_s),
        "N_col": int(N_col),
        "n_base_rows": int(n_base_rows),
        "underdet_gap": int(N_col - base_rank),
        "input_state": {"dim": int(111 - len(sr_state["_lin_pivs"])), "quads": int(n_q_in), "cubs": int(n_c_in)},
        "zt_slice_anf_mismatches": int(zt_slice_mis),
        "xl4_base": {"rank": base_rank, "by_deg": base_by_deg, "unsat": base_unsat, "time_s": round(dt_base, 2)},
        "plus_33Q": {
            "new_rank": int(len(q33_new_cols)),
            "new_by_deg": q33_by_deg,
            "n_deg_le3_drops": int(q33_by_deg[3] + q33_by_deg[2] + q33_by_deg[1] + q33_by_deg[0]),
            "unsat_after_33q": unsat_after_33q,
            "new_details": q33_new_details,
        },
        "fb_r1": {"n_drop_seeds": int(fb1_seeds), "new_rank": int(len(fb1_cols)), "new_by_deg": fb1_by_deg, "unsat": unsat_after_fb1},
        "fb_r2": {"n_drop_seeds": int(fb2_seeds), "new_rank": int(len(fb2_cols)), "new_by_deg": fb2_by_deg, "unsat": final_unsat},
        "final_rank": int(n_pivs.value),
        "final_unsat": final_unsat,
        "total_s": round(time.perf_counter() - t0, 2),
    }
    print(
        f"  [{tag}] N_s={N_s} base={base_rank}/{N_col} (unsat={base_unsat}) | "
        f"+33Q: new={len(q33_new_cols)} deg={q33_by_deg} | "
        f"fb1=+{len(fb1_cols)}({fb1_by_deg}) | fb2=+{len(fb2_cols)}({fb2_by_deg}) | "
        f"final_unsat={final_unsat} ({res['total_s']}s)",
        flush=True,
    )
    return res


def main():
    t0 = time.perf_counter()
    ap = argparse.ArgumentParser()
    ap.add_argument("--kfix-list", type=str, default="10,12,14,16", help="Comma-separated k_fix values for Part 1B")
    ap.add_argument("--n-branches", type=int, default=2, help="Number of surviving open branches per k_fix in Part 1B")
    ap.add_argument("--ns-max", type=int, default=32, help="Max affine slice dimension N_s for Part 1B")
    ap.add_argument("--out", type=str, required=True, help="Output JSON path")
    args = ap.parse_args()

    kfix_list = [int(x.strip()) for x in args.kfix_list.split(",") if x.strip()]
    print(f"==================== B0_00 K=1 e=11 (C5-FREE): FRENTE 1A (Y-ALIGNED) + 1B (W_ESS XL4) ====================", flush=True)

    # 1. Build C5-free B0_00, K=1, e=11 state
    root1, indep_forms, origin111, k_mask, lib9, lib_sh, _so_s9, tbl = pilot.setup_k1_root("b000_k1_ywess")
    _val_e11, sr_e11 = pilot.get_rep_state(11, root1, indep_forms, origin111, k_mask, lib9, tbl)
    assert not sr_e11["closed_unsat"], "Unexpected XL3 closure of B0_00 K=1 e=11"
    dim_e11 = 111 - len(sr_e11["_lin_pivs"])
    nq_e11 = len(sr_e11["_quad_ids"])
    nc_e11 = len(sr_e11["_cub_ids"])
    assert dim_e11 == 99 and nq_e11 == 20 and nc_e11 == 370
    print(f"  [B0_00 K=1 e=11] Ready in {time.perf_counter()-t0:.1f}s: dim={dim_e11}, quads={nq_e11}, cubs={nc_e11}", flush=True)

    lib_xl4 = xl4p.compile_xl4_kernel("b000_ywess_xl4")

    # 2. Load 33 universal quartics
    gz_path = TORRE_B000_DIR / "b000_k1_e11_33quarticas.json.gz"
    with gzip.open(gz_path, "rt", encoding="utf-8") as f:
        qdata = json.load(f)
    eqs = qdata["equacoes"]
    assert len(eqs) == 33

    parsed_eqs = []
    eq_by_key = {}
    for key in sorted(eqs.keys()):
        z_str, t_str = key.split("_")
        z_val = int(z_str, 16)
        t_bit = int(t_str)
        rec = eqs[key]
        fmasks = [sum(1 << int(v) for v in fl) for fl in rec["formas"]]
        item = (key, z_val, t_bit, fmasks, rec["poly"])
        parsed_eqs.append(item)
        eq_by_key[key] = item

    # ==================== PART 1A-i: EXACT y_j & W_ess LINEAR ALGEBRA CENSUS ====================
    print("\n--- PART 1A-i: EXACT y_j & W_ess LINEAR ALGEBRA CENSUS ---", flush=True)
    info = s45a.extract_minrank_basis_for_state("K1_e11", sr_e11, lib9, lib_sh, tbl, rng_seed=5111)
    bas_111 = list(info.get("bas", []))
    bas_red = [reduce_form_mod_lin_pivs(fm, sr_e11["_lin_pivs"])[0] for fm in bas_111]
    print(f"  [W_ess] status={info.get('status')} nW={info.get('nW')} low_bas_dim={info.get('low_bas_dim')} len(bas)={len(bas_111)} rk(bas_red)={gf2_rank(bas_red)}", flush=True)

    # Reduce all 33 quartics' fmasks mod lin_pivs
    eq_red_forms = {}
    eq_ranks = {}
    for key, _z, _t, fmasks, _poly in parsed_eqs:
        reds = [reduce_form_mod_lin_pivs(fm, sr_e11["_lin_pivs"])[0] for fm in fmasks]
        eq_red_forms[key] = reds
        eq_ranks[key] = gf2_rank(reds)

    u_per4_111 = eq_by_key["0x11_6"][3] + eq_by_key["0x33_6"][3] + eq_by_key["0x77_6"][3]
    u_per4_red = eq_red_forms["0x11_6"] + eq_red_forms["0x33_6"] + eq_red_forms["0x77_6"]
    u_small4_red = u_per4_red + eq_red_forms["0x01_5"]
    u_01_11_111 = eq_by_key["0x01_5"][3] + eq_by_key["0x11_6"][3]
    u_01_11_red = eq_red_forms["0x01_5"] + eq_red_forms["0x11_6"]
    u_0f_2d_111 = eq_by_key["0x0f_5"][3] + eq_by_key["0x2d_5"][3]
    u_0f_2d_red = eq_red_forms["0x0f_5"] + eq_red_forms["0x2d_5"]

    rk_per4 = gf2_rank(u_per4_red)
    rk_small4 = gf2_rank(u_small4_red)
    rk_01_11 = gf2_rank(u_01_11_red)
    rk_0f_2d = gf2_rank(u_0f_2d_red)
    print(f"  [U ranks] U_per4={rk_per4}, U_small4={rk_small4}, U_01_11={rk_01_11}, U_0f_2d={rk_0f_2d}", flush=True)

    k_probe_list = sorted(set([10, 12, 14, 16, 18, len(bas_red)]))
    k_probe_list = [k for k in k_probe_list if 0 < k <= len(bas_red)]
    wess_overlaps = {}
    for k in k_probe_list:
        bk = bas_red[:k]
        per_eq = {key: int(gf2_intersect_dim(bk, eq_red_forms[key])) for key in sorted(eq_red_forms.keys())}
        ov = {
            "k": int(k),
            "rk_bas_k": int(gf2_rank(bk)),
            "inter_U_per4": int(gf2_intersect_dim(bk, u_per4_red)),
            "inter_U_small4": int(gf2_intersect_dim(bk, u_small4_red)),
            "inter_0x01_5": int(gf2_intersect_dim(bk, eq_red_forms["0x01_5"])),
            "max_inter_any_eq": int(max(per_eq.values())),
            "per_eq_inter": per_eq,
        }
        wess_overlaps[str(k)] = ov
        print(f"  [bas[:{k}]] inter(U_per4)={ov['inter_U_per4']}, inter(0x01_5)={ov['inter_0x01_5']}, inter(U_small4)={ov['inter_U_small4']}, max_eq={ov['max_inter_any_eq']}", flush=True)

    part_1a_i = {
        "wess_info": {
            "status": str(info.get("status", "OK")),
            "nW": int(info.get("nW", 0)),
            "low_bas_dim": int(info.get("low_bas_dim", 0)),
            "bas_len": int(len(bas_111)),
            "bas_red_rank": int(gf2_rank(bas_red)),
        },
        "subspace_ranks": {
            "U_per4": int(rk_per4),
            "U_small4": int(rk_small4),
            "U_01_11": int(rk_01_11),
            "U_0f_2d": int(rk_0f_2d),
        },
        "eq_ranks": {k: int(v) for k, v in eq_ranks.items()},
        "wess_overlaps": wess_overlaps,
    }

    # ==================== PART 1A-ii: Y-ALIGNED AFFINE SLICES (NO W_ess FIXING) ====================
    print("\n--- PART 1A-ii: Y-ALIGNED AFFINE SLICES (NO W_ess FIXING) ---", flush=True)
    y_slice_specs = [
        ("Y_PER4_28", u_per4_111, 28),
        ("Y_PER4_32", u_per4_111, 32),
        ("Y_01_11_26", u_01_11_111, 26),
        ("Y_PAIR_0F_2D_26", u_0f_2d_111, 26),
    ]
    part_1a_ii = []
    for spec_idx, (sname, target_forms, ns_req) in enumerate(y_slice_specs):
        for orig_idx in range(2):
            seed = 52000 + spec_idx * 100 + orig_idx
            rng_s = random.Random(seed)
            N_s, r_al, x_const, dir_x = build_subspace_aligned_slice(sr_e11, target_forms, ns_req, rng_s)
            res = run_xl4_core_fb2(
                f"{sname}_O{orig_idx}", sr_e11, N_s, x_const, dir_x, parsed_eqs, tbl, lib_xl4, rng_s
            )
            res["spec"] = sname
            res["origin_idx"] = int(orig_idx)
            res["aligned_subspace_rank"] = int(r_al)
            part_1a_ii.append(res)

    # ==================== PART 1B: W_ess-ALIGNED OPEN BRANCHES ====================
    print(f"\n--- PART 1B: W_ess-ALIGNED OPEN BRANCHES (k_fix={kfix_list}, n_branches={args.n_branches}, ns_max={args.ns_max}) ---", flush=True)
    part_1b = []
    rng_br = random.Random(53000)
    for k_fix in kfix_list:
        fix_forms = bas_111[:k_fix] if k_fix <= len(bas_111) else s45a.build_fix_and_rescue_forms(info, k_fix)[0]
        assert len(fix_forms) == k_fix, f"Could not get {k_fix} fix forms"
        n_tried = 0
        n_closed_xl3 = 0
        n_open_found = 0
        seen_bits = set()
        branches_out = []
        max_attempts = min(16, 1 << k_fix)

        while n_tried < max_attempts and n_open_found < args.n_branches:
            br_bits = rng_br.getrandbits(k_fix)
            if br_bits in seen_bits:
                continue
            seen_bits.add(br_bits)
            n_tried += 1
            ex = [(fix_forms[j], (br_bits >> j) & 1) for j in range(k_fix)]
            sub = s9.run_branch_cascade(
                lib9, sr_e11["_buf"], sr_e11["_quad_ids"], sr_e11["_cub_ids"], sr_e11["_lin_pivs"],
                ex, tbl, max_xl_rounds=25, verify_subst=True
            )
            if sub["closed_unsat"]:
                n_closed_xl3 += 1
                continue

            n_open_found += 1
            dim_b = 111 - len(sub["_lin_pivs"])
            N_s_req = min(dim_b, args.ns_max)
            rng_s = random.Random(54000 + k_fix * 100 + n_open_found)
            N_s, x_const, dir_x = xl4p.build_random_slice(sub, N_s_req, rng_s)
            is_full_branch = bool(N_s == dim_b)
            res = run_xl4_core_fb2(
                f"WESS_K{k_fix}_OPEN{n_open_found}", sub, N_s, x_const, dir_x, parsed_eqs, tbl, lib_xl4, rng_s
            )
            res["k_fix"] = int(k_fix)
            res["branch_bits_hex"] = hex(br_bits)
            res["dim_b"] = int(dim_b)
            res["is_full_branch"] = is_full_branch
            branches_out.append(res)

        k_rec = {
            "k_fix": int(k_fix),
            "n_tried": int(n_tried),
            "n_closed_xl3": int(n_closed_xl3),
            "n_open_found": int(n_open_found),
            "branches": branches_out,
        }
        print(f"  [Part 1B k_fix={k_fix}] tried={n_tried}, closed_xl3={n_closed_xl3}, open_found={n_open_found}", flush=True)
        part_1b.append(k_rec)

    out = {
        "cell": "B0_00",
        "K": 1,
        "rep": 11,
        "c5_free": True,
        "input_state": {"dim": int(dim_e11), "quads": int(nq_e11), "cubs": int(nc_e11)},
        "part_1a_i_census": part_1a_i,
        "part_1a_ii_y_aligned_slices": part_1a_ii,
        "part_1b_wess_open_branches": part_1b,
        "total_s": round(time.perf_counter() - t0, 2),
    }
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved Frente 1A+1B report to {args.out} in {out['total_s']}s", flush=True)


if __name__ == "__main__":
    main()
