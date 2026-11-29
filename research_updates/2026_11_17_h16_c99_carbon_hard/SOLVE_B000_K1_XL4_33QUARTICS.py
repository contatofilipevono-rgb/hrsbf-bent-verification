#!/usr/bin/env python3
"""
SOLVE_B000_K1_XL4_33QUARTICS.py

Pure-algebraic FULL-XL4 novelty & degree-drop test on strictly underdetermined affine slices
for C5-free B0_00, K=1, e=11 (dim=99, quads=20, cubs=370) using Claude's 33 universal quartics
(pkg10_teoremaA_b000.zip -> b000_torre_inj/b000_k1_e11_33quarticas.json.gz).

Mathematical Soundness:
  - At N_s = 26: XL4_base has 20*(1+26+325) + 370*(1+26) = 17,030 rows vs C(26, <=4) = 17,902 cols
    (strictly underdetermined by >= 872 cols; > 1,782 cols after syzygies).
  - At N_s = 28: XL4_base has 20*(1+28+378) + 370*(1+28) = 18,870 rows vs C(28, <=4) = 24,158 cols
    (strictly underdetermined by >= 5,288 cols).
  - Any quartic independent modulo FULL XL4_base on a random affine slice S is 100% MATHEMATICALLY
    PROVEN genuinely new modulo FULL XL4 on all 99 active variables!
  - With degree-descending column order (deg 4 -> deg 3 -> deg 2 -> deg 1 -> deg 0),
    any new pivot in deg <= 3 (or deg 0: 1 = 0 UNSAT) proves a genuine XL4 degree-drop!

Steps:
  A. Zero-Trust verification of all 33 compact y_j quartics (30 digit-32 t=5 + 3 period-4 digit-64 t=6)
     against direct truth-table G_z(x) = 256 - 2*wt(g_z(u)) on 64 random e=11 fiber points (0 mismatches).
  B. FULL XL4 novelty & degree-drop test on strictly underdetermined random affine slices
     at N_s in --ns-list (default: 26, 28; 2 slices each), plus 1 XL4 feedback round if any deg<=3 drops appear.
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

import DIAGNOSE_V2_STRUCTURE as diag_v2
import SOLVE_B09_DUAL_S_ELIM as b09
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_B000_K1_WESS_PILOT as pilot
import SOLVE_B111_S11_XL4_PROTO as xl4p


def build_b000_tt_111():
    """Build exact 65536-bit truth tables for origin111 and cb111 of B0_00."""
    orbits = diag_v2.build_orbits_116()
    X = np.arange(65536, dtype=np.uint16)
    orb_tt_np = np.zeros((116, 65536), dtype=np.uint8)
    for j, orb in enumerate(orbits):
        acc = np.zeros(65536, dtype=np.uint8)
        for m in orb:
            acc ^= ((X & m) == m).astype(np.uint8)
        orb_tt_np[j] = acc

    _, origin111, cb111 = b09.build_pure_111_basis(0, 0, 0)
    o_tt_111 = np.zeros(65536, dtype=np.uint8)
    tmp = origin111
    while tmp:
        lb = tmp & -tmp
        o_tt_111 ^= orb_tt_np[lb.bit_length() - 1]
        tmp ^= lb

    b_tt_111 = np.zeros((111, 65536), dtype=np.uint8)
    for i, m in enumerate(cb111):
        tmp = m
        while tmp:
            lb = tmp & -tmp
            b_tt_111[i] ^= orb_tt_np[lb.bit_length() - 1]
            tmp ^= lb
    return o_tt_111, b_tt_111


def lift_free_vec(free_bits_int, lin_pivs, include_rhs=True):
    x = free_bits_int
    for lp, (pv, pr) in lin_pivs.items():
        bit = (pr if include_rhs else 0) ^ (((pv ^ (1 << lp)) & x).bit_count() & 1)
        if bit:
            x |= (1 << lp)
    return x


def run_xl4_on_slice_b000(tag, sr_state, N_s_req, seed, parsed_eqs, tbl, lib_xl4):
    t0 = time.perf_counter()
    rng = random.Random(seed)
    N_s, x_const, dir_x = xl4p.build_random_slice(sr_state, N_s_req, rng)
    deg4_tbl = xl4p.build_deg4_col_tables(N_s)
    N_col, n_cw = deg4_tbl["N_col"], deg4_tbl["n_cw"]
    pt_deg = deg4_tbl["pt_deg"]

    # 1. Restrict all quads and cubics from sr_state to S in fast C/OpenMP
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

    # 2. Restrict all 33 universal quartics to S (and ZT-check 8 random u pts per quartic!)
    test_us = [rng.getrandbits(N_s) for _ in range(8)]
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

    # 3. Build FULL XL4_base matrix on S: {q, u_i*q, u_i*u_j*q, c, u_i*c}
    t_xl = time.perf_counter()
    piv_buf = np.zeros((N_col, n_cw), dtype=np.uint64)
    piv_row_idx = np.full(N_col, -1, dtype=np.int32)
    n_pivs = ctypes.c_int(0)
    mul_col = deg4_tbl["mul_col"]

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

    def count_by_deg(cols):
        d = {4: 0, 3: 0, 2: 0, 1: 0, 0: 0}
        for c in cols:
            d[int(pt_deg[c])] += 1
        return d

    base_cols = []
    n_base_rows = 0

    # q
    base_cols.extend(insert_rows(q_rows))
    n_base_rows += len(q_rows)

    # u_i * q
    uq_rows = []
    for qr in q_rows:
        for i in range(N_s):
            dst = np.zeros(n_cw, dtype=np.uint64)
            lib_xl4.mul_anf_row_by_var(
                N_col, n_cw,
                qr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                mul_col[i].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
                dst.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            )
            uq_rows.append(dst)
    base_cols.extend(insert_rows(uq_rows))
    n_base_rows += len(uq_rows)

    # u_i * u_j * q (batch per i)
    for i in range(N_s):
        batch = []
        for qi in range(len(q_rows)):
            uqr = uq_rows[qi * N_s + i]
            for j in range(i + 1, N_s):
                dst = np.zeros(n_cw, dtype=np.uint64)
                lib_xl4.mul_anf_row_by_var(
                    N_col, n_cw,
                    uqr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                    mul_col[j].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
                    dst.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                )
                batch.append(dst)
        base_cols.extend(insert_rows(batch))
        n_base_rows += len(batch)

    # c and u_i * c
    base_cols.extend(insert_rows(c_rows))
    n_base_rows += len(c_rows)
    for i in range(N_s):
        batch = []
        for cr in c_rows:
            dst = np.zeros(n_cw, dtype=np.uint64)
            lib_xl4.mul_anf_row_by_var(
                N_col, n_cw,
                cr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                mul_col[i].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
                dst.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            )
            batch.append(dst)
        base_cols.extend(insert_rows(batch))
        n_base_rows += len(batch)

    base_by_deg = count_by_deg(base_cols)
    base_rank = int(n_pivs.value)
    base_unsat = bool(piv_row_idx[N_col - 1] >= 0)
    dt_base = time.perf_counter() - t_xl

    # 4. Insert all 33 universal quartics ONE BY ONE to log exact pivot degrees per equation
    q33_new_cols = []
    q33_new_details = []
    for key, r4 in quart_rows:
        nc = insert_rows([r4])
        if nc:
            q33_new_cols.append(nc[0])
            q33_new_details.append({"key": key, "piv_deg": int(pt_deg[nc[0]]), "piv_col": int(nc[0])})
    q33_by_deg = count_by_deg(q33_new_cols)

    # 5. If ANY new deg<=3 drops (1 <= deg <= 3) appeared, run 1 XL4 feedback round!
    drop_cols = [c for c in q33_new_cols if 1 <= int(pt_deg[c]) <= 3]
    fb_new_cols = []
    if drop_cols:
        fb_batch = []
        for c in drop_cols:
            prow = piv_buf[piv_row_idx[c]]
            for i in range(N_s):
                dst = np.zeros(n_cw, dtype=np.uint64)
                lib_xl4.mul_anf_row_by_var(
                    N_col, n_cw,
                    prow.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                    mul_col[i].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
                    dst.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                )
                fb_batch.append(dst)
        fb_new_cols = insert_rows(fb_batch)
    fb_by_deg = count_by_deg(fb_new_cols)
    final_unsat = bool(piv_row_idx[N_col - 1] >= 0)

    res = {
        "tag": tag,
        "N_s": int(N_s),
        "N_col": int(N_col),
        "n_base_rows": int(n_base_rows),
        "underdet_gap": int(N_col - base_rank),
        "input_state": {"dim": int(111 - len(sr_state["_lin_pivs"])), "quads": int(n_q_in), "cubs": int(n_c_in)},
        "zt_slice_anf_mismatches": int(zt_slice_mis),
        "xl4_base": {"rank": base_rank, "by_deg": base_by_deg, "unsat": base_unsat, "time_s": round(dt_base, 2)},
        "plus_33_univ": {
            "new_rank": int(len(q33_new_cols)),
            "new_by_deg": q33_by_deg,
            "n_deg_le3_drops": int(q33_by_deg[3] + q33_by_deg[2] + q33_by_deg[1] + q33_by_deg[0]),
            "new_details": q33_new_details,
        },
        "xl4_feedback_from_drops": {
            "n_drop_seeds": int(len(drop_cols)),
            "new_rank": int(len(fb_new_cols)),
            "new_by_deg": fb_by_deg,
        },
        "final_unsat": final_unsat,
        "total_s": round(time.perf_counter() - t0, 2),
    }
    print(f"\n  [{tag}] base={base_rank}/{N_col} (gap={N_col-base_rank}) | +33Q: new={len(q33_new_cols)} by_deg={q33_by_deg} | fb={len(fb_new_cols)} | unsat={final_unsat} ({res['total_s']}s)", flush=True)
    return res


def main():
    t0 = time.perf_counter()
    ap = argparse.ArgumentParser()
    ap.add_argument("--ns-list", type=str, default="26,28", help="Comma-separated affine slice dimensions N_s (default: 26,28)")
    ap.add_argument("--n-slices", type=int, default=2, help="Number of random slices per N_s (default: 2)")
    ap.add_argument("--out", type=str, required=True, help="Output JSON path")
    args = ap.parse_args()

    ns_list = [int(x.strip()) for x in args.ns_list.split(",") if x.strip()]
    print(f"==================== B0_00 K=1 e=11 (C5-FREE): FULL XL4 NOVELTY TEST FOR 33 UNIVERSAL QUARTICS (N_s={ns_list}) ====================", flush=True)

    # 1. Build C5-free B0_00, K=1, e=11 state
    root1, indep_forms, origin111, k_mask, lib9, _lib_sh, _so_s9, tbl = pilot.setup_k1_root("b000_k1_xl4")
    _val_e11, sr_e11 = pilot.get_rep_state(11, root1, indep_forms, origin111, k_mask, lib9, tbl)
    assert not sr_e11["closed_unsat"], "Unexpected closure of B0_00 K=1 e=11 at XL3"
    dim_e11 = 111 - len(sr_e11["_lin_pivs"])
    nq_e11 = len(sr_e11["_quad_ids"])
    nc_e11 = len(sr_e11["_cub_ids"])
    print(f"  [B0_00 K=1 e=11] Ready in {time.perf_counter()-t0:.1f}s: dim={dim_e11}, quads={nq_e11}, cubs={nc_e11}", flush=True)
    assert dim_e11 == 99 and nq_e11 == 20 and nc_e11 == 370, f"Unexpected e=11 state: dim={dim_e11}, q={nq_e11}, c={nc_e11}"

    lib_xl4 = xl4p.compile_xl4_kernel("b000_xl4_core")

    # 2. Load 33 universal quartics
    gz_path = TORRE_B000_DIR / "b000_k1_e11_33quarticas.json.gz"
    with gzip.open(gz_path, "rt", encoding="utf-8") as f:
        qdata = json.load(f)
    eqs = qdata["equacoes"]
    assert len(eqs) == 33, f"Expected 33 equations, got {len(eqs)}"

    parsed_eqs = []
    for key in sorted(eqs.keys()):
        z_str, t_str = key.split("_")
        z_val = int(z_str, 16)
        t_bit = int(t_str)
        rec = eqs[key]
        fmasks = [sum(1 << int(v) for v in fl) for fl in rec["formas"]]
        parsed_eqs.append((key, z_val, t_bit, fmasks, rec["poly"]))

    # 3. STEP A: Zero-Trust verification of ALL 33 compact y_j quartics against direct truth-table G_z on 64 random e=11 points
    print("\n--- STEP A: ZERO-TRUST VERIFICATION OF 33 UNIVERSAL QUARTICS (64 RANDOM e=11 POINTS) ---", flush=True)
    o_tt_111, b_tt_111 = build_b000_tt_111()
    f_act_e11 = sorted(i for i in range(111) if i not in sr_e11["_lin_pivs"])
    orig_e11, basis_e11, _, _ = s60c.build_affine_tt_basis(o_tt_111, b_tt_111, sr_e11["_lin_pivs"], f_act_e11)

    rng_zt = random.Random(20261129)
    n_zt = 64
    zt_xs = []
    zt_tts = []
    for pt_i in range(n_zt):
        free_bits = 0
        tt = orig_e11.copy()
        for i, v in enumerate(f_act_e11):
            if rng_zt.getrandbits(1):
                free_bits |= (1 << v)
                tt ^= basis_e11[i]
        x111 = lift_free_vec(free_bits, sr_e11["_lin_pivs"], include_rhs=True)
        if pt_i < 4:
            # Cross-check lifted x111 truth table against affine basis tt
            tt_chk = o_tt_111.copy()
            for v in range(111):
                if (x111 >> v) & 1:
                    tt_chk ^= b_tt_111[v]
            assert np.array_equal(tt, tt_chk), f"ZT internal lift mismatch at pt {pt_i}"
        zt_xs.append(x111)
        zt_tts.append(tt)

    mis_total = 0
    mis_by_t = {5: 0, 6: 0}
    for key, z_val, t_bit, fmasks, poly in parsed_eqs:
        idx_z = np.array([u | ((u ^ z_val) << 8) for u in range(256)], dtype=np.int32)
        for x111, tt in zip(zt_xs, zt_tts):
            g_z = 256 - 2 * int(tt[idx_z].sum())
            expected = (g_z >> t_bit) & 1
            got = xl4p.eval_compact_y_poly_scalar(fmasks, poly, x111)
            if got != expected:
                mis_total += 1
                mis_by_t[t_bit] = mis_by_t.get(t_bit, 0) + 1
    print(f"  [STEP A ZT] 33 quartics x {n_zt} pts ({33*n_zt} checks): mismatches={mis_total} (t=5: {mis_by_t[5]}, t=6: {mis_by_t[6]})", flush=True)
    assert mis_total == 0, f"ZT FAIL: mis_total={mis_total}, mis_by_t={mis_by_t}"

    # 4. STEP B: Strictly underdetermined FULL XL4 novelty & degree-drop slices
    slice_results = []
    for N_s in ns_list:
        print(f"\n--- STEP B: {args.n_slices} RANDOM N_s={N_s} AFFINE SLICES ON B0_00 K=1 e=11 ---", flush=True)
        for s_idx in range(args.n_slices):
            seed = 41000 + N_s * 100 + s_idx
            res = run_xl4_on_slice_b000(f"B000_E11_NS{N_s}_S{s_idx}", sr_e11, N_s, seed, parsed_eqs, tbl, lib_xl4)
            slice_results.append(res)

    out = {
        "cell": "B0_00",
        "K": 1,
        "rep": 11,
        "c5_free": True,
        "input_state": {"dim": int(dim_e11), "quads": int(nq_e11), "cubs": int(nc_e11)},
        "step_a_zt": {
            "n_pts": int(n_zt),
            "n_quartics": 33,
            "total_checks": int(33 * n_zt),
            "mismatches": int(mis_total),
            "mismatches_by_t": {str(k): int(v) for k, v in mis_by_t.items()},
        },
        "slices": slice_results,
        "total_s": round(time.perf_counter() - t0, 2),
    }
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved B0_00 K=1 e=11 FULL-XL4 report to {args.out} in {out['total_s']}s", flush=True)


if __name__ == "__main__":
    main()
