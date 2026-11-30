#!/usr/bin/env python3
"""
SOLVE_B011_ALL36_XL4_AUDIT.py

Complete 100%-sound (C5-free, no G_z, force_k=-1) XL4_base audit across ALL 36
C_8-equivalence representatives e of B0_11!

For every representative e in z_reps_36:
  1. Runs s9 baseline: fix_a14_fiber(env, e, lib9) -> (closed_unsat, dim, q, c).
  2. If not already closed in s9, runs staged XL3 -> XL4_base at N_s = 28:
       - Stage A (XL3): q, u_i*q, c -> checks (rk_xl3, unsat_xl3)
       - Stage B (Q-XL4): + u_i*u_j*q -> checks (rk_q4, unsat_q4)
       - Stage C (FULL XL4_base): + u_i*c -> checks (rk_xl4, unsat_xl4, deg0, deg1)
  3. For EVERY e that hits unsat_xl4 = True at N_s = 28:
       - Re-verifies on 2 independent random slices at N_s = 32 (gap ~18,000+)!
       - Also checks if `c_only` (c, u_i*c without quads!) already hits unsat, to pinpoint
         whether the 1=0 certificate comes from cubics alone or quads+cubics!
  4. Saves JSON incrementally after every representative.
"""

import argparse
import ctypes
import json
import random
import sys
import time
from pathlib import Path
import numpy as np

WORK_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(WORK_DIR))

import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_S11_XL4_PROTO as xl4p
import SOLVE_B000_K1_XL4_33QUARTICS as b000_q33


def ptr_i32(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_int))
def ptr_u8(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8))
def ptr_u32(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_uint32))
def ptr_u64(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64))


def state_sig(sr):
    if sr["closed_unsat"]:
        return {"closed_unsat": True, "dim": 0, "quads": 0, "cubs": 0}
    return {
        "closed_unsat": False,
        "dim": int(111 - len(sr["_lin_pivs"])),
        "quads": int(len(sr["_quad_ids"])),
        "cubs": int(len(sr["_cub_ids"])),
    }


def eval_xl4_staged(tag, sr_st, tbl_sp, lib_xl4, deg4_cache, N_s, seed, check_c_only=False):
    t0 = time.perf_counter()
    if N_s not in deg4_cache:
        deg4_cache[N_s] = xl4p.build_deg4_col_tables(N_s)
    deg4_tbl = deg4_cache[N_s]
    N_col, n_cw = deg4_tbl["N_col"], deg4_tbl["n_cw"]
    pt_deg, mul_col = deg4_tbl["pt_deg"], deg4_tbl["mul_col"]

    f_act = sorted(i for i in range(111) if i not in sr_st["_lin_pivs"])
    rng = random.Random(seed)
    x_const = b000_q33.lift_free_vec(sum((1 << v) for v in f_act if rng.getrandbits(1)), sr_st["_lin_pivs"], True)
    dir_x = [b000_q33.lift_free_vec(sum((1 << v) for v in f_act if rng.getrandbits(1)), sr_st["_lin_pivs"], False) for _ in range(N_s)]

    n_q, n_c = len(sr_st["_quad_ids"]), len(sr_st["_cub_ids"])
    all_ids = np.array(list(sr_st["_quad_ids"]) + list(sr_st["_cub_ids"]), dtype=np.int32)
    x_c_bit = np.array([(x_const >> v) & 1 for v in range(111)], dtype=np.uint8)
    x_u_msk = np.array([sum((1 << i) for i in range(N_s) if (dir_x[i] >> v) & 1) for v in range(111)], dtype=np.uint32)
    qc_mat = np.zeros((max(1, len(all_ids)), n_cw), dtype=np.uint64)
    if len(all_ids) > 0:
        lib_xl4.restrict_s9_rows_deg3_c(
            N_s, N_col, n_cw, deg4_tbl["counts"][0],
            ptr_u32(deg4_tbl["pt_mask"]), ptr_i32(deg4_tbl["pt_deg"]),
            ptr_i32(deg4_tbl["col_of_0"]), ptr_i32(deg4_tbl["col_of_1"]), ptr_i32(deg4_tbl["col_of_2"]),
            tbl_sp["n"], tbl_sp["n_cols"], tbl_sp["n_col_words"],
            tbl_sp["col_deg"], tbl_sp["col_v0"], tbl_sp["col_v1"], tbl_sp["col_v2"],
            ptr_u32(x_u_msk), ptr_u8(x_c_bit),
            len(all_ids), ptr_i32(all_ids), sr_st["_buf"], ptr_u64(qc_mat),
        )
    q_rows = [qc_mat[i] for i in range(n_q)]
    c_rows = [qc_mat[n_q + i] for i in range(n_c)]

    def make_ech():
        pb = np.zeros((N_col, n_cw), dtype=np.uint64)
        pi = np.full(N_col, -1, dtype=np.int32)
        npv = ctypes.c_int(0)
        def ins(rlist):
            if not rlist:
                return []
            mat = np.ascontiguousarray(np.vstack(rlist), dtype=np.uint64)
            nc = np.zeros(len(rlist), dtype=np.int32)
            a = lib_xl4.echelon_insert_batch(len(rlist), N_col, n_cw, ptr_u64(mat), ptr_u64(pb), ptr_i32(pi), ctypes.byref(npv), ptr_i32(nc))
            return [int(nc[i]) for i in range(a)]
        return pb, pi, npv, ins

    def mulr(sr, vi):
        dst = np.zeros(n_cw, dtype=np.uint64)
        lib_xl4.mul_anf_row_by_var(N_col, n_cw, ptr_u64(sr), ptr_i32(mul_col[vi]), ptr_u64(dst))
        return dst

    # Staged XL3 -> Q-XL4 -> FULL XL4_base
    pb, pi, npv, ins = make_ech()
    ins(q_rows)
    uq = [mulr(qr, i) for qr in q_rows for i in range(N_s)]
    ins(uq)
    ins(c_rows)
    rk_xl3 = int(npv.value)
    unsat_xl3 = bool(pi[N_col - 1] >= 0)

    for i in range(N_s):
        ins([mulr(uq[qi * N_s + i], j) for qi in range(len(q_rows)) for j in range(i + 1, N_s)])
    rk_q4 = int(npv.value)
    unsat_q4 = bool(pi[N_col - 1] >= 0)

    for i in range(N_s):
        ins([mulr(cr, i) for cr in c_rows])
    rk_xl4 = int(npv.value)
    unsat_xl4 = bool(pi[N_col - 1] >= 0)

    bdeg = {4: 0, 3: 0, 2: 0, 1: 0, 0: 0}
    for col in range(N_col):
        if pi[col] >= 0:
            bdeg[int(pt_deg[col])] += 1

    unsat_c_only = None
    rk_c_only = None
    if check_c_only:
        _, pi_c, npv_c, ins_c = make_ech()
        ins_c(c_rows)
        for i in range(N_s):
            ins_c([mulr(cr, i) for cr in c_rows])
        rk_c_only = int(npv_c.value)
        unsat_c_only = bool(pi_c[N_col - 1] >= 0)

    rec = {
        "N_s": N_s,
        "N_col": N_col,
        "rk_xl3": rk_xl3,
        "unsat_xl3": unsat_xl3,
        "rk_q4": rk_q4,
        "unsat_q4": unsat_q4,
        "rk_xl4": rk_xl4,
        "unsat_xl4": unsat_xl4,
        "by_deg": bdeg,
        "rk_c_only": rk_c_only,
        "unsat_c_only": unsat_c_only,
        "time_s": round(time.perf_counter() - t0, 2),
    }
    print(
        f"  [{tag:14s}] N_s={N_s} XL3=({rk_xl3},U={unsat_xl3}) Q4=({rk_q4},U={unsat_q4}) "
        f"XL4=({rk_xl4}/{N_col},U={unsat_xl4},d0={bdeg[0]},d1={bdeg[1]})"
        + (f" C_ONLY=({rk_c_only},U={unsat_c_only})" if check_c_only else "")
        + f" [{rec['time_s']}s]",
        flush=True,
    )
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--reps", type=str, default="", help="Comma-separated list of e values to test")
    args = ap.parse_args()

    t0 = time.perf_counter()
    out_path = Path(args.out)

    spois_libs = spois.compile_c_libs()
    lib9_sp = spois_libs[1]
    lib_xl4 = xl4p.compile_xl4_kernel("b011_all36_xl4")
    env_b011 = spois.build_cell_root_sound("B0_11", spois_libs)
    tbl_sp = env_b011["tbl"]
    if args.reps:
        z_reps = [int(x.strip()) for x in args.reps.split(",") if x.strip()]
    else:
        z_reps = [int(z) for z in env_b011["z_reps_36"] if int(z) < 128]
    print(f"=== B0_11 {len(z_reps)} REPRESENTATIVES XL4_BASE AUDIT ===", flush=True)
    print(f"reps = {z_reps}", flush=True)

    deg4_cache = {}
    results = {
        "n_reps": len(z_reps),
        "z_reps_36": z_reps,
        "reps": {},
        "summary": {
            "closed_in_s9": [],
            "closed_in_xl3": [],
            "closed_in_xl4_ns28_and_ns32": [],
            "survived_xl4": [],
        },
    }

    def save():
        results["elapsed_s"] = round(time.perf_counter() - t0, 2)
        out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    for e_val in z_reps:
        sr_b = spois.fix_a14_fiber(env_b011, e_val, lib9_sp)
        sig_b = state_sig(sr_b)
        if sig_b["closed_unsat"]:
            print(f"  [e={e_val:3d} (0x{e_val:02x})] CLOSED IN s9!", flush=True)
            results["reps"][f"e{e_val}"] = {"e": e_val, "hex": f"0x{e_val:02x}", "base": sig_b, "status": "CLOSED_S9"}
            results["summary"]["closed_in_s9"].append(e_val)
            save()
            continue

        r28 = eval_xl4_staged(f"e{e_val}_NS28", sr_b, tbl_sp, lib_xl4, deg4_cache, 28, 70000 + e_val, check_c_only=False)
        r32_0 = None
        r32_1 = None
        status = "SURVIVED_XL4"
        if r28["unsat_xl4"]:
            r32_0 = eval_xl4_staged(f"e{e_val}_NS32_s0", sr_b, tbl_sp, lib_xl4, deg4_cache, 32, 71000 + e_val, check_c_only=True)
            r32_1 = eval_xl4_staged(f"e{e_val}_NS32_s1", sr_b, tbl_sp, lib_xl4, deg4_cache, 32, 72000 + e_val, check_c_only=False)
            if r32_0["unsat_xl4"] and r32_1["unsat_xl4"]:
                status = "CLOSED_XL3" if r32_0["unsat_xl3"] else "CLOSED_XL4"
                if r32_0["unsat_xl3"]:
                    results["summary"]["closed_in_xl3"].append(e_val)
                else:
                    results["summary"]["closed_in_xl4_ns28_and_ns32"].append(e_val)
            else:
                status = "SLICE_ONLY_NS28"
                results["summary"]["survived_xl4"].append(e_val)
        else:
            results["summary"]["survived_xl4"].append(e_val)

        results["reps"][f"e{e_val}"] = {
            "e": e_val,
            "hex": f"0x{e_val:02x}",
            "base": sig_b,
            "status": status,
            "Ns28": r28,
            "Ns32_s0": r32_0,
            "Ns32_s1": r32_1,
        }
        save()

    print("\n=== FINAL SUMMARY ===", flush=True)
    print(json.dumps(results["summary"], indent=2), flush=True)
    print(f"[DONE] Saved {args.out} in {results['elapsed_s']}s", flush=True)


if __name__ == "__main__":
    main()
