#!/usr/bin/env python3
"""
SOLVE_E0_JOINT32_AND_SQ_SYZYGIES.py

Two fast pure-algebraic experiments on H(16,4) (~3 min on 12 vCPUs):

PART 1 — Unified B0_00, e=0 (C5-free, dim=102, q=0, c=371):
  Combines Astra's commit 7c0b002 `joint32.json.gz` (30 Dickson quartics + 55_pure_000 energy quartic
  + ff_pure_000 factored polar quadratic (1+y_0)(1+y_1)=0) WITH our `s9` cascade + `33 G_z` + `+31 CG13..16`:
  1. Zero-Trust checks on `joint32.json.gz` inside our `sr_e0` fiber:
     - Verifies `ff_pure_000` has exact expansion 0 ZT mismatches on 64 random fiber points.
     - Cross-checks all 30 Dickson quartics (`01_5..7f_5`) vs direct truth-table `G_z` on 64 random `sr_e0` points!
  2. Injects `ff_pure_000` directly into `s9` (`q: 0 -> 1`), then branches EXHAUSTIVELY on all 3 surviving
     100-dim affine branches `(y_0, y_1) in {(0,1), (1,0), (1,1)}` in `s9` (`verify_subst=True`) + checks `W_ess`!
  3. On `sr_e0` root AND on ALL 3 branches (`01, 10, 11`), runs incremental `FULL-XL4` (`N_s = 28` and `30`):
       Stage 1: `XL4_base`
       Stage 2: Astra `joint32` (`ff_pure_000`, `55_pure_000`, `30 Dickson`) -> logs exact drops to deg<=3!
       Stage 3: Direct `G_z` (`33` quartics) -> checks exact overlap with Astra's `30` Dickson (`+3` from 0x11,0x33,0x77?)
       Stage 4: Universal `CG13..16` (`45`) -> measures exact independent gain on top of Astra's `joint32`!
       Stage 5: Up to 3 rounds of `FULL-XL4` feedback on any `deg <= 3` drops!

PART 2 — Exact Provenance of the `+4` Constant `deg 5 -> 4` Syzygies in `SQ * B_1` + Collapsed Off-Delta AC (`B0_00 K=1 e=11`):
  At `N_s = 28` (`XL4_base` open: `gap = 5,515`), inserts `SQ` (`33 Tower`, `45 CG`, `35 AC_D8`) FIRST,
  then `u_i * Tower`, `u_i * CG`, `u_i * AC_D8` BY FAMILY, logging exact `deg <= 4` syzygy drops,
  and inserts the `155` spanning off-Delta `AC_f(a)` ONE BY ONE to identify which exact shift collapses mod `XL4_base + SQ*B_1`!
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
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_B000_K1_CASCADE as k1c
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_S11_XL4_PROTO as xl4p
import SOLVE_B000_K1_XL4_33QUARTICS as b000_q33
import SOLVE_B000_K1_XL4_YALIGNED_WESS as yw
import SOLVE_B000_K1_PKG11_XL5_CASCADE as pkg11
import SOLVE_H16_SUPER_QUARTICS_XL4 as sqx
import SOLVE_H16_FULL_XL5_DEG5 as xl5


def state_sig(sr):
    if sr["closed_unsat"]:
        return {"closed_unsat": True, "dim": 0, "quads": 0, "cubs": 0}
    return {
        "closed_unsat": False,
        "dim": int(111 - len(sr["_lin_pivs"])),
        "quads": int(len(sr["_quad_ids"])),
        "cubs": int(len(sr["_cub_ids"])),
    }


def ptr_i32(arr):
    return arr.ctypes.data_as(ctypes.POINTER(ctypes.c_int)) if len(arr) > 0 else ctypes.POINTER(ctypes.c_int)()


def run_e0_unified_xl4(tag, sr_state, o_tt, b_tt, N_s_req, seed, parsed_j32, sel_e0, comb, tbl_s9, lib_xl4, lib_sq):
    t0 = time.perf_counter()
    rng = random.Random(seed)
    N_s, x_const, dir_x = xl4p.build_random_slice(sr_state, N_s_req, rng)
    deg4_tbl = xl4p.build_deg4_col_tables(N_s)
    N_col, n_cw = deg4_tbl["N_col"], deg4_tbl["n_cw"]
    pt_deg, mul_col = deg4_tbl["pt_deg"], deg4_tbl["mul_col"]

    o_p = sqx.pack_tt_u8_to_u64(o_tt)
    b_p = np.vstack([sqx.pack_tt_u8_to_u64(b_tt[v]) for v in range(111)])
    def x111_to_p(xi, inc=True):
        t = o_p.copy() if inc else np.zeros(1024, dtype=np.uint64)
        tmp = xi
        while tmp:
            lb = tmp & -tmp
            t ^= b_p[lb.bit_length() - 1]
            tmp ^= lb
        return t
    s_orig = np.ascontiguousarray(x111_to_p(x_const, True), dtype=np.uint64)
    s_dir = np.ascontiguousarray(np.vstack([x111_to_p(dx, False) for dx in dir_x]), dtype=np.uint64)

    # 1. Restrict s9 rows
    n_q, n_c = len(sr_state["_quad_ids"]), len(sr_state["_cub_ids"])
    all_ids = np.array(list(sr_state["_quad_ids"]) + list(sr_state["_cub_ids"]), dtype=np.int32)
    x_c_bit = np.array([(x_const >> v) & 1 for v in range(111)], dtype=np.uint8)
    x_u_msk = np.array([sum((1 << i) for i in range(N_s) if (dir_x[i] >> v) & 1) for v in range(111)], dtype=np.uint32)
    qc_mat = np.zeros((max(1, len(all_ids)), n_cw), dtype=np.uint64)
    if len(all_ids) > 0:
        lib_xl4.restrict_s9_rows_deg3_c(
            N_s, N_col, n_cw, deg4_tbl["counts"][0],
            deg4_tbl["pt_mask"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
            deg4_tbl["pt_deg"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_0"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_1"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_2"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            tbl_s9["n"], tbl_s9["n_cols"], tbl_s9["n_col_words"],
            tbl_s9["col_deg"], tbl_s9["col_v0"], tbl_s9["col_v1"], tbl_s9["col_v2"],
            x_u_msk.ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
            x_c_bit.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            len(all_ids), all_ids.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            sr_state["_buf"], qc_mat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        )
    q_rows = [qc_mat[i] for i in range(n_q)]
    c_rows = [qc_mat[n_q + i] for i in range(n_c)]

    # 2. Restrict Astra's joint32 (30 Dickson + 55_pure_000 + ff_pure_000) + 8-pt ZT!
    test_us = [rng.getrandbits(N_s) for _ in range(8)]
    j32_rows, j32_names = [], []
    j32_zt_mis = 0
    for kname, fmasks, poly in parsed_j32:
        arow = xl4p.restrict_compact_poly_to_anf(fmasks, poly, 0, x_const, dir_x, deg4_tbl, lib_xl4)
        for um in test_us:
            x111 = x_const
            for i in range(N_s):
                if (um >> i) & 1:
                    x111 ^= dir_x[i]
            if xl4p.eval_anf_row_at_u(arow, um, deg4_tbl) != xl4p.eval_compact_y_poly_scalar(fmasks, poly, x111):
                j32_zt_mis += 1
        j32_rows.append(arow)
        j32_names.append(kname)
    assert j32_zt_mis == 0, f"[{tag}] CRITICAL j32 ZT fail: {j32_zt_mis}"

    # 3. Direct G_z (33) + CG13..16 (45) on B_4(N_s)
    n_cg = len(comb["cg_masks"])
    n_gz = len(sel_e0["gz_idx"])
    empty_i = np.zeros(0, dtype=np.int32)
    sq_mat = np.zeros((max(1, n_cg + n_gz), n_cw), dtype=np.uint64)
    lib_sq.eval_super_quartics_b4_c(
        N_s, N_col, n_cw,
        deg4_tbl["pt_mask"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
        deg4_tbl["pt_deg"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_0"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_1"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_2"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_3"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        s_orig.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        s_dir.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        n_cg, ptr_i32(comb["cg_masks"]),
        len(comb["c8_reps"]), ptr_i32(comb["c8_reps"]),
        len(comb["c8_reps_nz"]), ptr_i32(comb["c8_reps_nz"]),
        0, ptr_i32(empty_i), ptr_i32(empty_i),
        0, ptr_i32(empty_i), ptr_i32(empty_i),
        n_gz, ptr_i32(sel_e0["gz_idx"]), ptr_i32(sel_e0["gz_bit"]),
        comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        0, ptr_i32(empty_i), ptr_i32(empty_i),
        sq_mat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
    )
    cg_rows = [sq_mat[k] for k in range(n_cg)]
    gz_rows = [sq_mat[n_cg + k] for k in range(n_gz)]
    gz_names = [f"Gz_0x{int(comb['c8_reps_nz'][sel_e0['gz_idx'][k]]):02x}_b{int(sel_e0['gz_bit'][k])}" for k in range(n_gz)]

    # 4. Echelonize stages
    piv_buf = np.zeros((N_col, n_cw), dtype=np.uint64)
    piv_idx = np.full(N_col, -1, dtype=np.int32)
    n_pivs = ctypes.c_int(0)
    def ins(rlist):
        if not rlist:
            return []
        mat = np.ascontiguousarray(np.vstack(rlist), dtype=np.uint64)
        nc = np.zeros(len(rlist), dtype=np.int32)
        a = lib_xl4.echelon_insert_batch(len(rlist), N_col, n_cw, mat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)), piv_buf.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)), piv_idx.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), ctypes.byref(n_pivs), nc.ctypes.data_as(ctypes.POINTER(ctypes.c_int)))
        return [int(nc[i]) for i in range(a)]
    def mulr(sr, vi):
        dst = np.zeros(n_cw, dtype=np.uint64)
        lib_xl4.mul_anf_row_by_var(N_col, n_cw, sr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)), mul_col[vi].ctypes.data_as(ctypes.POINTER(ctypes.c_int)), dst.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)))
        return dst
    def cdeg(cols):
        d = {4: 0, 3: 0, 2: 0, 1: 0, 0: 0}
        for c in cols:
            d[int(pt_deg[c])] += 1
        return d
    def is_unsat():
        return bool(piv_idx[N_col - 1] >= 0)

    # Stage 1: XL4_base
    ins(q_rows)
    uq = [mulr(qr, i) for qr in q_rows for i in range(N_s)]
    ins(uq)
    for i in range(N_s):
        ins([mulr(uq[qi * N_s + i], j) for qi in range(len(q_rows)) for j in range(i + 1, N_s)])
    ins(c_rows)
    for i in range(N_s):
        ins([mulr(cr, i) for cr in c_rows])
    base_rk = int(n_pivs.value)

    def run_named(rows, names):
        nc_all, drops = [], []
        for nm, r in zip(names, rows):
            nc = ins([r])
            if nc:
                nc_all.append(nc[0])
                if int(pt_deg[nc[0]]) <= 3:
                    drops.append({"name": nm, "deg": int(pt_deg[nc[0]])})
        return nc_all, {"new_rank": len(nc_all), "by_deg": cdeg(nc_all), "drops": drops, "unsat": is_unsat()}

    c_j32, st_j32 = run_named(j32_rows, j32_names)
    c_gz, st_gz = run_named(gz_rows, gz_names)
    c_cg, st_cg = run_named(cg_rows, [f"CG_{i}" for i in range(n_cg)])

    # Feedback up to 3 rounds on any deg<=3 drops
    fb = []
    seeds = [c for c in (c_j32 + c_gz + c_cg) if 1 <= int(pt_deg[c]) <= 3]
    for r_i in range(1, 4):
        if not seeds or is_unsat():
            break
        n_new = []
        for c in seeds:
            if is_unsat():
                break
            d = int(pt_deg[c])
            prow = piv_buf[piv_idx[c]]
            u1 = [mulr(prow, i) for i in range(N_s)]
            n_new.extend(ins(u1))
            if d <= 2 and not is_unsat():
                for i in range(N_s):
                    n_new.extend(ins([mulr(u1[i], j) for j in range(i + 1, N_s)]))
        fb.append({"round": r_i, "n_seeds": len(seeds), "new_rank": len(n_new), "by_deg": cdeg(n_new), "unsat": is_unsat()})
        seeds = [c for c in n_new if 1 <= int(pt_deg[c]) <= 3]

    res = {
        "tag": tag, "N_s": N_s, "N_col": N_col, "base_rk": base_rk, "gap": N_col - base_rk,
        "j32_zt_mis": j32_zt_mis,
        "stage2_astra_joint32": st_j32,
        "stage3_extra_gz": st_gz,
        "stage4_cg13_16": st_cg,
        "total_new_mod_xl4": len(c_j32) + len(c_gz) + len(c_cg),
        "fb": fb, "final_rk": int(n_pivs.value), "final_unsat": is_unsat(),
        "time_s": round(time.perf_counter() - t0, 2),
    }
    print(f"  [{tag}] N_s={N_s} base={base_rk}/{N_col} (gap={res['gap']}) | +j32={st_j32['new_rank']} (drops={st_j32['drops']}) | +extra_Gz={st_gz['new_rank']} (drops={st_gz['drops']}) | +CG={st_cg['new_rank']} (drops={st_cg['drops']}) | TOT=+{res['total_new_mod_xl4']} | fb={[x['new_rank'] for x in fb]} | unsat={res['final_unsat']} ({res['time_s']}s)", flush=True)
    return res


def run_part2_sq_syzygies(sr_e11, o_tt, b_tt, comb, tbl_s9, lib_xl4, lib_sq, lib_xl5):
    t0 = time.perf_counter()
    print("\n==================== PART 2: EXACT PROVENANCE OF +4 SYZYGIES IN SQ*B_1 + COLLAPSED OFF-DELTA AC (B0_00 K=1 e=11, N_s=28) ====================", flush=True)
    N_s_req = 28
    rng = random.Random(95000 + N_s_req * 100)
    N_s, x_const, dir_x = xl4p.build_random_slice(sr_e11, N_s_req, rng)
    tbl4 = xl4p.build_deg4_col_tables(N_s)
    tbl5 = xl5.build_deg5_col_tables(N_s)
    N_col, n_cw = tbl5["N_col"], tbl5["n_cw"]
    pt_deg5, mul_col5 = tbl5["pt_deg"], tbl5["mul_col"]

    o_p = sqx.pack_tt_u8_to_u64(o_tt)
    b_p = np.vstack([sqx.pack_tt_u8_to_u64(b_tt[v]) for v in range(111)])
    def x111_to_p(xi, inc=True):
        t = o_p.copy() if inc else np.zeros(1024, dtype=np.uint64)
        tmp = xi
        while tmp:
            lb = tmp & -tmp
            t ^= b_p[lb.bit_length() - 1]
            tmp ^= lb
        return t
    s_orig = np.ascontiguousarray(x111_to_p(x_const, True), dtype=np.uint64)
    s_dir = np.ascontiguousarray(np.vstack([x111_to_p(dx, False) for dx in dir_x]), dtype=np.uint64)

    # Restrict s9 rows
    n_q, n_c = len(sr_e11["_quad_ids"]), len(sr_e11["_cub_ids"])
    all_ids = np.array(list(sr_e11["_quad_ids"]) + list(sr_e11["_cub_ids"]), dtype=np.int32)
    x_c_bit = np.array([(x_const >> v) & 1 for v in range(111)], dtype=np.uint8)
    x_u_msk = np.array([sum((1 << i) for i in range(N_s) if (dir_x[i] >> v) & 1) for v in range(111)], dtype=np.uint32)
    qc_d4 = np.zeros((len(all_ids), tbl4["n_cw"]), dtype=np.uint64)
    lib_xl4.restrict_s9_rows_deg3_c(
        N_s, tbl4["N_col"], tbl4["n_cw"], tbl4["counts"][0],
        tbl4["pt_mask"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
        tbl4["pt_deg"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl4["col_of_0"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl4["col_of_1"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl4["col_of_2"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl_s9["n"], tbl_s9["n_cols"], tbl_s9["n_col_words"],
        tbl_s9["col_deg"], tbl_s9["col_v0"], tbl_s9["col_v1"], tbl_s9["col_v2"],
        x_u_msk.ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
        x_c_bit.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        len(all_ids), all_ids.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        sr_e11["_buf"], qc_d4.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
    )
    q_mat5 = xl5.embed_deg4_rows_into_deg5([qc_d4[i] for i in range(n_q)], tbl4, tbl5)
    c_mat5 = xl5.embed_deg4_rows_into_deg5([qc_d4[n_q + i] for i in range(n_c)], tbl4, tbl5)

    # Separate Tower (33), CG (45), AC_D8 (35)
    with gzip.open(TORRE_B000_DIR / "b000_k1_e11_33quarticas.json.gz", "rt", encoding="utf-8") as f:
        eqs33 = json.load(f)["equacoes"]
    tw_keys = sorted(eqs33.keys())
    tw_d4 = [xl4p.restrict_compact_poly_to_anf([sum(1 << int(v) for v in fl) for fl in eqs33[k]["formas"]], eqs33[k]["poly"], 0, x_const, dir_x, tbl4, lib_xl4) for k in tw_keys]
    sel_sq = sqx.discover_and_verify_super_quartics("b000_k1_e11_syz", sr_e11, o_tt, b_tt, lib_sq, comb, include_auto_gz=False)
    n_cg, n_ac = len(comb["cg_masks"]), len(sel_sq["ac_idx"])
    empty_i = np.zeros(0, dtype=np.int32)
    sq_d4 = np.zeros((n_cg + n_ac, tbl4["n_cw"]), dtype=np.uint64)
    lib_sq.eval_super_quartics_b4_c(
        N_s, tbl4["N_col"], tbl4["n_cw"],
        tbl4["pt_mask"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
        tbl4["pt_deg"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl4["col_of_0"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl4["col_of_1"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl4["col_of_2"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl4["col_of_3"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        s_orig.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        s_dir.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        n_cg, ptr_i32(comb["cg_masks"]),
        len(comb["c8_reps"]), ptr_i32(comb["c8_reps"]),
        len(comb["c8_reps_nz"]), ptr_i32(comb["c8_reps_nz"]),
        n_ac, ptr_i32(sel_sq["ac_idx"]), ptr_i32(sel_sq["ac_bit"]),
        0, ptr_i32(empty_i), ptr_i32(empty_i),
        0, ptr_i32(empty_i), ptr_i32(empty_i),
        comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        0, ptr_i32(empty_i), ptr_i32(empty_i),
        sq_d4.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
    )
    tw_m5 = xl5.embed_deg4_rows_into_deg5(tw_d4, tbl4, tbl5)
    cg_m5 = xl5.embed_deg4_rows_into_deg5([sq_d4[k] for k in range(n_cg)], tbl4, tbl5)
    ac_m5 = xl5.embed_deg4_rows_into_deg5([sq_d4[n_cg + k] for k in range(n_ac)], tbl4, tbl5)
    ac_names = [f"AC_0x{int(comb['c8_reps_nz'][sel_sq['ac_idx'][k]]):02x}_b{int(sel_sq['ac_bit'][k])}" for k in range(n_ac)]

    # 155 spanning off-Delta AC shifts
    shifts_4080 = xl5.build_all_4080_off_delta_shifts()
    f_act = sorted(i for i in range(111) if i not in sr_e11["_lin_pivs"])
    orig_u8, basis_u8, _, _ = s60c.build_affine_tt_basis(o_tt, b_tt, sr_e11["_lin_pivs"], f_act)
    orig_p = sqx.pack_tt_u8_to_u64(orig_u8)
    basis_p = np.vstack([sqx.pack_tt_u8_to_u64(basis_u8[i]) for i in range(len(f_act))])
    rng_d = random.Random(99111)
    tt_disc = np.empty((384, 1024), dtype=np.uint64)
    for p in range(384):
        t = orig_p.copy()
        for i in range(len(f_act)):
            if rng_d.getrandbits(1):
                t ^= basis_p[i]
        tt_disc[p] = t
    off_disc = np.zeros((384, 4080), dtype=np.uint8)
    lib_xl5.eval_off_ac_explicit_c(384, tt_disc.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)), 4080, shifts_4080.ctypes.data_as(ctypes.POINTER(ctypes.c_uint16)), off_disc.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)))
    sel_idx = sqx.gf2_select_indep_rows(off_disc.T)
    off_shifts = np.ascontiguousarray(shifts_4080[sel_idx], dtype=np.uint16)
    off_m5 = np.zeros((len(off_shifts), n_cw), dtype=np.uint64)
    lib_xl5.eval_off_ac_b5_anf_c(
        N_s, N_col, n_cw,
        tbl5["pt_mask"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
        tbl5["pt_deg"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl5["col_of_0"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl5["col_of_1"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl5["col_of_2"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl5["col_of_3"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl5["col_of_4"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        s_orig.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        s_dir.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        len(off_shifts), off_shifts.ctypes.data_as(ctypes.POINTER(ctypes.c_uint16)),
        off_m5.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
    )

    piv_buf = np.zeros((N_col, n_cw), dtype=np.uint64)
    piv_idx = np.full(N_col, -1, dtype=np.int32)
    n_pivs = ctypes.c_int(0)
    def ins_m(m_in):
        if m_in.shape[0] == 0:
            return []
        m = np.ascontiguousarray(m_in.copy(), dtype=np.uint64)
        nc = np.zeros(m.shape[0], dtype=np.int32)
        a = lib_xl5.echelon_insert_batch_omp(m.shape[0], N_col, n_cw, m.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)), piv_buf.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)), piv_idx.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), ctypes.byref(n_pivs), nc.ctypes.data_as(ctypes.POINTER(ctypes.c_int)))
        return [int(nc[i]) for i in range(a)]
    def mul_m(m_in, vi):
        dst = np.zeros_like(m_in)
        lib_xl5.mul_batch_by_var_omp(m_in.shape[0], N_col, n_cw, m_in.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)), mul_col5[vi].ctypes.data_as(ctypes.POINTER(ctypes.c_int)), dst.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)))
        return dst
    def bdeg(cols):
        d = {5: 0, 4: 0, 3: 0, 2: 0, 1: 0, 0: 0}
        for c in cols:
            d[int(pt_deg5[c])] += 1
        return d

    # 1. XL4_base
    ins_m(q_mat5)
    uq = [mul_m(q_mat5, i) for i in range(N_s)]
    ins_m(np.vstack(uq))
    for i in range(N_s):
        b2 = [mul_m(uq[i], j) for j in range(i + 1, N_s)]
        if b2:
            ins_m(np.vstack(b2))
    ins_m(c_mat5)
    for i in range(N_s):
        ins_m(mul_m(c_mat5, i))
    rk_base = int(n_pivs.value)

    # 2. Raw deg-4 SQ first (Tower + CG + AC_D8 -> +76: 74 d4 + 2 d3)
    c_tw0 = ins_m(tw_m5)
    c_cg0 = ins_m(cg_m5)
    c_ac0 = ins_m(ac_m5)
    print(f"  [SQ RAW] tw={bdeg(c_tw0)}, cg={bdeg(c_cg0)}, ac={bdeg(c_ac0)}", flush=True)

    # 3. Multiply each family by u_0..u_{N_s-1} SEPARATELY to pinpoint where the +N_s + 4 deg<=4 drops come from!
    fam_res = {}
    for fname, mat5, rnames in (
        ("u_i*Tower", tw_m5, tw_keys),
        ("u_i*CG13_16", cg_m5, [f"CG_{k}" for k in range(n_cg)]),
        ("u_i*AC_D8", ac_m5, ac_names),
    ):
        cols_all = []
        drop_hits = []
        for vi in range(N_s):
            um = mul_m(mat5, vi)
            for k, rnm in enumerate(rnames):
                nc = ins_m(um[k:k + 1])
                if nc:
                    cols_all.append(nc[0])
                    if int(pt_deg5[nc[0]]) <= 4:
                        drop_hits.append({"u": vi, "eq": rnm, "deg": int(pt_deg5[nc[0]])})
        fam_res[fname] = {"new_rank": len(cols_all), "by_deg": bdeg(cols_all), "n_drops_le4": len(drop_hits), "drops_sample": drop_hits[:20]}
        print(f"  [SYZ {fname}] +{len(cols_all)} | by_deg={bdeg(cols_all)} | drops_le4={len(drop_hits)} | sample={drop_hits[:10]}", flush=True)

    # 4. Insert 155 spanning off-Delta AC ONE BY ONE to identify which 18 (17 deg<=4 + 1 deg=5!) collapse!
    collapsed_off = []
    added_off = []
    for k in range(len(off_shifts)):
        nc = ins_m(off_m5[k:k + 1])
        if nc:
            added_off.append((hex(int(off_shifts[k])), int(pt_deg5[nc[0]])))
        else:
            collapsed_off.append(hex(int(off_shifts[k])))
    print(f"  [OFF-DELTA AC PROVENANCE] added={len(added_off)} (all d5? {all(d==5 for _,d in added_off)}) | collapsed={len(collapsed_off)} -> {collapsed_off}", flush=True)

    return {
        "N_s": N_s, "rk_base": rk_base,
        "sq_raw": {"tw": bdeg(c_tw0), "cg": bdeg(c_cg0), "ac": bdeg(c_ac0)},
        "sq_u_i_by_family": fam_res,
        "off_delta_added": len(added_off),
        "off_delta_collapsed_count": len(collapsed_off),
        "off_delta_collapsed_shifts": collapsed_off,
        "time_s": round(time.perf_counter() - t0, 2),
    }


def main():
    t0 = time.perf_counter()
    ap = argparse.ArgumentParser()
    ap.add_argument("--joint32", type=str, required=True)
    ap.add_argument("--out", type=str, required=True)
    args = ap.parse_args()

    print("==================== H(16,4) UNIFIED B0_00 e=0 (ASTRA joint32 + CG13..16) + SQ*B1 SYZYGIES ====================", flush=True)
    lib_xl4 = xl4p.compile_xl4_kernel("h16_j32_xl4")
    lib_sq = sqx.compile_super_q_kernel("h16_j32_sq")
    lib_xl5 = xl5.compile_xl5_kernel("h16_j32_xl5")
    comb = sqx.build_combinatorial_tables()

    b000_ctx = sqx.setup_b000_shared("h16_j32_b000")
    lib_diag, lib9, lib_cg, lib_d8, shared, indep_forms, origin111, k_mask, tbl_s9, o_tt, b_tt = b000_ctx
    spois_libs = spois.compile_c_libs()
    lib_sh = spois_libs[3]

    # -------------------- PART 1: B0_00 e=0 --------------------
    print("\n==================== PART 1: UNIFIED B0_00 e=0 (ASTRA 7c0b002 joint32 + s9 + CG13..16) ====================", flush=True)
    root0, _ = k1c.build_root(0, lib_diag, lib9, lib_cg, lib_d8, shared)
    ex_0 = [(xm, (origin111 & fm).bit_count() & 1) for fm, xm in indep_forms]
    sr_e0 = s9.run_branch_cascade(lib9, root0["_buf"], root0["_quad_ids"], root0["_cub_ids"], root0["_lin_pivs"], ex_0, tbl_s9, max_xl_rounds=25, verify_subst=True)
    print(f"  [B0_00 e=0 BASELINE] {state_sig(sr_e0)}", flush=True)

    with gzip.open(args.joint32, "rt", encoding="utf-8") as f:
        j32_eqs = json.load(f)["equacoes"]
    parsed_j32 = [(k, [sum(1 << int(v) for v in fl) for fl in j32_eqs[k]["formas"]], j32_eqs[k]["poly"]) for k in sorted(j32_eqs.keys())]

    # Zero-Trust check of ff_pure_000 & 30 Dickson on 64 random sr_e0 points!
    f_act_e0 = sorted(i for i in range(111) if i not in sr_e0["_lin_pivs"])
    rng_zt = random.Random(70001)
    zt_xs = [b000_q33.lift_free_vec(sum((1 << v) for v in f_act_e0 if rng_zt.getrandbits(1)), sr_e0["_lin_pivs"], True) for _ in range(64)]

    # Check ff_pure_000 expansion + exact L0, L1 forms
    ff_rec = j32_eqs["ff_pure_000"]
    L0_mask = sum(1 << int(v) for v in ff_rec["formas"][0])
    L1_mask = sum(1 << int(v) for v in ff_rec["formas"][1])
    ps_ff = pkg11.expand_compact_cubic_to_pset([L0_mask, L1_mask], ff_rec["poly"], sr_e0["_lin_pivs"])
    ff_zt_mis = sum(1 for x in zt_xs if pkg11.eval_pset_scalar(ps_ff, x) != xl4p.eval_compact_y_poly_scalar([L0_mask, L1_mask], ff_rec["poly"], x))
    assert ff_zt_mis == 0, f"ff_pure_000 expand ZT fail: {ff_zt_mis}"
    L0_red_m, L0_red_c = yw.reduce_form_mod_lin_pivs(L0_mask, sr_e0["_lin_pivs"])
    L1_red_m, L1_red_c = yw.reduce_form_mod_lin_pivs(L1_mask, sr_e0["_lin_pivs"])
    print(f"  [ff_pure_000 ZT] expand_mis=0 | n_terms={len(ps_ff)} | L0_red_wt={L0_red_m.bit_count()} c={L0_red_c} | L1_red_wt={L1_red_m.bit_count()} c={L1_red_c}", flush=True)

    # Check 01_5..7f_5 vs direct truth-table G_z bit 4 on 64 random sr_e0 points!
    o_p = sqx.pack_tt_u8_to_u64(o_tt)
    b_p = np.vstack([sqx.pack_tt_u8_to_u64(b_tt[v]) for v in range(111)])
    dickson_gz_matches = 0
    for kname, fmasks, poly in parsed_j32:
        if kname.endswith("_5"):
            z_val = int(kname.split("_")[0], 16)
            pts_z = np.array([u | ((u ^ z_val) << 8) for u in range(256)], dtype=np.int32)
            mis_z = 0
            for x in zt_xs[:16]:
                tt = o_tt.copy()
                tmp = x
                while tmp:
                    lb = tmp & -tmp
                    tt ^= b_tt[lb.bit_length() - 1]
                    tmp ^= lb
                gz = 256 - 2 * int(tt[pts_z].sum())
                if ((gz >> 4) & 1) != xl4p.eval_compact_y_poly_scalar(fmasks, poly, x):
                    mis_z += 1
            if mis_z == 0:
                dickson_gz_matches += 1
    print(f"  [ZT 30 DICKSON vs DIRECT G_z bit 4] exact matches: {dickson_gz_matches}/30", flush=True)

    # Inject ff_pure_000 directly into s9!
    sr_e0_q1, _ = s60c.inject_psets_into_s9(sr_e0, [ps_ff], lib9, tbl_s9)
    print(f"  [B0_00 e=0 +ff_pure_000 in s9] {state_sig(sr_e0_q1)}", flush=True)

    # Root FULL-XL4 (N_s = 28)
    sel_e0 = sqx.discover_and_verify_super_quartics("b000_e0_root", sr_e0, o_tt, b_tt, lib_sq, comb, include_auto_gz=True)
    xl4_root = run_e0_unified_xl4("E0_ROOT_NS28", sr_e0, o_tt, b_tt, 28, 86001, parsed_j32, sel_e0, comb, tbl_s9, lib_xl4, lib_sq)

    # Exhaustive 3-branch split on (y_0, y_1) in {(0,1), (1,0), (1,1)}!
    branches_out = {}
    for (v0, v1) in ((0, 1), (1, 0), (1, 1)):
        lbl = f"E0_BR_{v0}{v1}"
        # y_0 = v0  <=>  L0_red_m == (v0 ^ L0_red_c)
        sr_br = s9.run_branch_cascade(
            lib9, sr_e0["_buf"], sr_e0["_quad_ids"], sr_e0["_cub_ids"], sr_e0["_lin_pivs"],
            [(L0_red_m, v0 ^ L0_red_c), (L1_red_m, v1 ^ L1_red_c)], tbl_s9, max_xl_rounds=25, verify_subst=True
        )
        sig_br = state_sig(sr_br)
        print(f"\n  [{lbl} s9 CASCADE] {sig_br}", flush=True)
        if sr_br["closed_unsat"]:
            branches_out[lbl] = {"s9": sig_br}
        else:
            sel_br = sqx.discover_and_verify_super_quartics(lbl, sr_br, o_tt, b_tt, lib_sq, comb, include_auto_gz=True)
            xl4_28 = run_e0_unified_xl4(f"{lbl}_NS28", sr_br, o_tt, b_tt, 28, 86100 + v0 * 10 + v1, parsed_j32, sel_br, comb, tbl_s9, lib_xl4, lib_sq)
            xl4_30 = run_e0_unified_xl4(f"{lbl}_NS30", sr_br, o_tt, b_tt, 30, 86200 + v0 * 10 + v1, parsed_j32, sel_br, comb, tbl_s9, lib_xl4, lib_sq) if (v0, v1) == (0, 1) else None
            branches_out[lbl] = {"s9": sig_br, "xl4_ns28": xl4_28, "xl4_ns30": xl4_30}

    # -------------------- PART 2: SQ*B1 SYZYGIES ON B0_00 K=1 e=11 --------------------
    root1, _ = k1c.build_root(1, lib_diag, lib9, lib_cg, lib_d8, shared)
    val_e11 = k1c.xor_selected(k1c.A14_LMASK, 11)
    ex_11 = [(xm, ((val_e11 & fm).bit_count() ^ (origin111 & fm).bit_count()) & 1) for fm, xm in indep_forms]
    sr_e11 = s9.run_branch_cascade(lib9, root1["_buf"], root1["_quad_ids"], root1["_cub_ids"], root1["_lin_pivs"], ex_11, tbl_s9, max_xl_rounds=25, verify_subst=True)
    part2_res = run_part2_sq_syzygies(sr_e11, o_tt, b_tt, comb, tbl_s9, lib_xl4, lib_sq, lib_xl5)

    out = {
        "part1_b000_e0": {
            "baseline": state_sig(sr_e0),
            "dickson30_vs_gz_bit4_matches": dickson_gz_matches,
            "after_ff_pure_in_s9": state_sig(sr_e0_q1),
            "xl4_root_ns28": xl4_root,
            "branches_01_10_11": branches_out,
        },
        "part2_sq_b1_syzygies_e11": part2_res,
        "total_s": round(time.perf_counter() - t0, 2),
    }
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved unified e=0 + SQ*B1 syzygy report to {args.out} in {out['total_s']}s", flush=True)


if __name__ == "__main__":
    main()
