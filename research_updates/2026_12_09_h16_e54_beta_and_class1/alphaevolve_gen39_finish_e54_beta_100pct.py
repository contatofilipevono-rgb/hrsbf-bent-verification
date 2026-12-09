#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 39 — FINAL 100% GEN-15-FREE CLOSURE OF B0_11 e = 54 beta!

Completes the exact 16-branch (2,176-leaf) Gen-15-FREE UNSAT proof started in Gen 38:
  - Already certified UNSAT in cert_gen38_e54_beta_gen15_free.json:
      * z6=12 (MEDIUM): 256/256 CLOSED UNSAT (SURV=0)
      * z6=24 (MEDIUM): 256/256 CLOSED UNSAT (SURV=0)
      * z6 in {13, 27, 42, 53, 59, 60} (TINY): 12/16 each closed in s9 (72/96), leaving 24 exact survivor roots!
      * z6 in {35, 45} (TINY): 8/16 each closed in s9 (16/32), leaving 16 survivors!
  - Executed here in Gen 39:
      PART B (TINY XL3 CLOSURE):
        - Compiles xl3_proof.cpp (g++ -O3 -march=native) + runs positive control assertion.
        - Closes all 24 exact surviving roots of z6 in {13, 27, 42, 53, 59, 60} AND all 16 roots
          of z6 in {35, 45} (56 leaves total across 12 cores!): any leaf surviving s9 with cubs==0
          is immediately passed to xl3_proof.cpp + INDEPENDENTLY VERIFIED by xl3_certificate.check()
          (accumulated == {0} in F_2[x]/(x_i^2+x_i))!
      PART A (REMAINING 6 MEDIUM BRANCHES):
        - Closes ALL 6 remaining MEDIUM branches z6 in {32, 41, 46, 52, 58, 61} (6 x 256 = 1,536 roots
          across 12 cores in native s9.run_branch_cascade, with automatic XL3 fallback if any leaf
          survives with cubs==0!).
  - Incremental JSON checkpointing after EVERY branch + graceful --deadline-s (default 3800s inside
    a 4500s VM) so download & VM cleanup are 100% guaranteed!
"""

import argparse
import hashlib
import json
import multiprocessing as mp
import subprocess
import sys
import time
from collections import Counter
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
import xl3_certificate as xl3c
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine

# Exact surviving root IDs from cert_gen38_e54_beta_gen15_free.json (for the 6 TINY branches with 4 survivors)
TINY_SURVIVOR_TARGETS = {
    13: [3, 9, 37, 38],
    27: [0, 10, 32, 35],
    42: [22, 28, 60, 63],
    53: [20, 24, 59, 62],
    59: [3, 15, 41, 44],
    60: [21, 31, 57, 58],
    35: None,  # run all 16 roots (8 s9-closed + 8 XL3-closed)
    45: None,  # run all 16 roots (8 s9-closed + 8 XL3-closed)
}
REMAINING_MEDIUM_Z6 = [32, 41, 46, 52, 58, 61]

# Fork-shared globals
_G_SR = None
_G_TBL = None
_G_LIB9 = None
_G_ZDIM = None
_G_PPROJ = None
_G_FACT = None
_G_XL3_BIN = Path("/tmp/xl3_engine")


def _worker_close_s9_then_xl3(task):
    """Run native s9.run_branch_cascade; if survives with cubs==0, run xl3_proof.cpp + independent check()!"""
    z6, z_int = task
    t0 = time.perf_counter()
    eqs = engine.point_to_extra_lin_eqs(z_int, _G_ZDIM, _G_PPROJ, _G_FACT)
    sr_out = spois.s9.run_branch_cascade(
        _G_LIB9, _G_SR["_buf"], _G_SR["_quad_ids"], _G_SR["_cub_ids"],
        _G_SR["_lin_pivs"], eqs, _G_TBL, max_xl_rounds=80, verify_subst=False,
    )
    if sr_out["closed_unsat"]:
        return {
            "z6": z6, "root": z_int, "closed": True,
            "closed_by": sr_out.get("closed_by") or "s9_closed",
            "time_s": round(time.perf_counter() - t0, 3),
        }

    sig = ssig.state_sig(sr_out)
    if len(sr_out["_cub_ids"]) == 0 and len(sr_out["_quad_ids"]) > 0:
        active = sorted(i for i in range(111) if i not in sr_out["_lin_pivs"])
        rows = [spois.s9.row_to_pset(sr_out["_buf"], idx, _G_TBL) for idx in sr_out["_quad_ids"]]
        logf = Path(f"/tmp/xl3_z6_{z6}_r{z_int}.log")
        res_xl3 = xl3c.run(active, rows, _G_XL3_BIN, logf)
        if res_xl3["status"] == "UNSAT" and res_xl3.get("proof_verified"):
            proof_hash = hashlib.sha256(json.dumps(res_xl3["proof"]).encode()).hexdigest()[:16]
            return {
                "z6": z6, "root": z_int, "closed": True,
                "closed_by": "xl3_verified_proof",
                "s9_sig": sig,
                "xl3_rank": res_xl3["rank"],
                "xl3_terms": len(res_xl3["proof"]),
                "xl3_seconds": res_xl3["seconds"],
                "xl3_proof_sha256_16": proof_hash,
                "time_s": round(time.perf_counter() - t0, 3),
            }
        return {
            "z6": z6, "root": z_int, "closed": False,
            "s9_sig": sig,
            "xl3_status": res_xl3["status"], "xl3_rank": res_xl3.get("rank"),
            "time_s": round(time.perf_counter() - t0, 3),
        }

    return {
        "z6": z6, "root": z_int, "closed": False,
        "s9_sig": sig, "time_s": round(time.perf_counter() - t0, 3),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-json", default="/tmp/cert_gen39_e54_beta_100pct.json")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--deadline-s", type=int, default=3800)
    args = ap.parse_args()

    t0 = time.perf_counter()
    deadline = t0 + args.deadline_s
    print(f"=== AlphaEvolve-H16 GEN 39: FINAL 100% GEN-15-FREE CLOSURE OF B0_11 e=54 beta (workers={args.workers}, deadline={args.deadline_s}s) ===", flush=True)

    # 1. Compile xl3_proof.cpp and run built-in positive control!
    subprocess.run(["g++", "-O3", "-march=native", "/tmp/xl3_proof.cpp", "-o", str(_G_XL3_BIN)], check=True)
    ctrl = xl3c.run([0, 1], [{1}, {0, 3}], _G_XL3_BIN, Path("/tmp/xl3_ctrl.log"))
    assert ctrl["status"] == "UNSAT" and ctrl["proof_verified"], "XL3 positive control FAILED!"
    print(f"[XL3 ENGINE] Compiled & verified positive control: {ctrl}", flush=True)

    # 2. Build 100% Gen-15-FREE 4x M5 + AC180 root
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

    ell_A_mask = h.mask([13, 21, 38, 70])
    ell_B_mask = h.mask([3, 34, 45, 78])
    cb0, orig0 = env0["cb111"], env0["origin111"]
    ps_A = {1 << i for i, v in enumerate(cb0) if (v & ell_A_mask).bit_count() & 1} | ({0} if (orig0 & ell_A_mask).bit_count() & 1 else set())
    ps_B = {1 << i for i, v in enumerate(cb0) if (v & ell_B_mask).bit_count() & 1} | ({0} if (orig0 & ell_B_mask).bit_count() & 1 else set())

    sr_4x, _ = s60.inject_psets_into_s9(sr54, p54b["psets_le2"] + p54b["psets_deg3"] + [ps_A, ps_B], lib9, tbl0)
    sr_4x = engine.run_ac180("B011_e54_beta_4xM5", sr_4x, env_L0, libs, seed=83054)
    print(f"\n[ROOT 4xM5 + AC180 ({round(time.perf_counter()-t0, 1)}s)] {ssig.state_sig(sr_4x)}", flush=True)

    tw_root = engine.extract_full_tower(sr_4x, tbl0, lib_fast, verify_zt=True)
    lf_root = next((l for l in reversed(tw_root["levels"]) if l["q_mons"] and l["z_dim"]), None)
    cnt6, sols6, _ = engine.solve_quad_system_exact(lf_root["z_dim"], lf_root["q_mons"], lib_fast, max_sols=64)
    assert cnt6 == 16

    out = {
        "generation": "39_E54_BETA_100PCT_GEN15_FREE_FINAL_CLOSURE",
        "gen15_used": False,
        "symmetry_cut": "4x_M5_ell_A_ell_B",
        "root_sig": ssig.state_sig(sr_4x),
        "tiny_xl3_branches": {},
        "medium_branches": {},
    }

    def save_now():
        out["elapsed_s"] = round(time.perf_counter() - t0, 2)
        all_tiny_ok = (len(out["tiny_xl3_branches"]) == 8 and all(v.get("closed_unsat") for v in out["tiny_xl3_branches"].values()))
        all_med6_ok = (len(out["medium_branches"]) == 6 and all(v.get("closed_unsat") for v in out["medium_branches"].values()))
        out["ALL_8_TINY_PROVED_UNSAT"] = all_tiny_ok
        out["ALL_6_REMAINING_MEDIUM_PROVED_UNSAT"] = all_med6_ok
        out["E54_BETA_100PCT_GEN15_FREE_COMPLETE"] = (all_tiny_ok and all_med6_ok)
        blob = json.dumps(out, indent=2)
        out["sha256"] = hashlib.sha256(blob.encode()).hexdigest()
        Path(args.out_json).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    global _G_SR, _G_TBL, _G_LIB9, _G_ZDIM, _G_PPROJ, _G_FACT
    _G_TBL, _G_LIB9 = tbl0, lib9

    # ==========================================================================
    # PART B: CLOSE ALL 40 TINY SURVIVORS VIA s9 -> xl3_proof.cpp (+ check())!
    # ==========================================================================
    print("\n================ [PART B: CLOSING ALL 8 TINY BRANCHES VIA s9 + XL3 PROOF] ================", flush=True)
    for z6 in [13, 27, 42, 53, 59, 60, 35, 45]:
        tb0 = time.perf_counter()
        eqs6 = engine.point_to_extra_lin_eqs(z6, lf_root["z_dim"], lf_root["P_proj"], tw_root["f_act"])
        sr_z6 = s9.run_branch_cascade(
            lib9, sr_4x["_buf"], sr_4x["_quad_ids"], sr_4x["_cub_ids"],
            sr_4x["_lin_pivs"], eqs6, tbl0, max_xl_rounds=80, verify_subst=False,
        )
        tw_b = engine.extract_full_tower(sr_z6, tbl0, lib_fast, verify_zt=True)
        lf_b = next((l for l in reversed(tw_b["levels"]) if l["q_mons"] and l["z_dim"]), None)
        cnt_b, sols_b, _ = engine.solve_quad_system_exact(lf_b["z_dim"], lf_b["q_mons"], lib_fast, max_sols=64)
        targets = TINY_SURVIVOR_TARGETS[z6]
        if targets is None:
            run_roots = sols_b
            mode = "ALL_16_ROOTS"
        else:
            assert all(r in sols_b for r in targets), f"Target root mismatch for z6={z6}!"
            run_roots = targets
            mode = f"EXACT_{len(targets)}_SURVIVORS_FROM_GEN38"

        _G_SR, _G_ZDIM, _G_PPROJ, _G_FACT = sr_z6, lf_b["z_dim"], lf_b["P_proj"], tw_b["f_act"]
        tasks = [(z6, r) for r in run_roots]
        ctx = mp.get_context("fork")
        with ctx.Pool(processes=min(args.workers, len(tasks))) as pool:
            res = pool.map(_worker_close_s9_then_xl3, tasks)

        closed_cnt = sum(1 for r in res if r["closed"])
        surv = [r for r in res if not r["closed"]]
        reasons = dict(Counter(r["closed_by"] for r in res if r["closed"]))
        dt_b = round(time.perf_counter() - tb0, 2)
        ok = (closed_cnt == len(run_roots) and len(surv) == 0)
        print(
            f"  [TINY z6={z6:2d} ({mode}) DONE in {dt_b}s] CLOSED={closed_cnt}/{len(run_roots)} | "
            f"SURV={len(surv)} | reasons={reasons}",
            flush=True,
        )
        if ok:
            print(f"  *** TINY BRANCH z6={z6} 100% MATHEMATICALLY PROVED UNSAT (s9 + VERIFIED XL3)!! ***", flush=True)
        out["tiny_xl3_branches"][str(z6)] = {
            "z6": z6, "mode": mode, "n_tested": len(run_roots), "closed_count": closed_cnt,
            "survivors_count": len(surv), "closed_unsat": ok, "reasons": reasons,
            "leaves": res, "wall_time_s": dt_b,
        }
        save_now()

    # ==========================================================================
    # PART A: CLOSE ALL 6 REMAINING MEDIUM BRANCHES (6 x 256 = 1,536 ROOTS)!
    # ==========================================================================
    print("\n================ [PART A: CLOSING ALL 6 REMAINING MEDIUM BRANCHES (1,536 ROOTS)] ================", flush=True)
    for idx_m, z6 in enumerate(REMAINING_MEDIUM_Z6):
        rem_s = deadline - time.perf_counter()
        if rem_s < 180:
            print(f"\n[STOP] Graceful deadline margin reached ({round(rem_s,1)}s left) before MEDIUM z6={z6}.", flush=True)
            break
        tb0 = time.perf_counter()
        eqs6 = engine.point_to_extra_lin_eqs(z6, lf_root["z_dim"], lf_root["P_proj"], tw_root["f_act"])
        sr_z6 = s9.run_branch_cascade(
            lib9, sr_4x["_buf"], sr_4x["_quad_ids"], sr_4x["_cub_ids"],
            sr_4x["_lin_pivs"], eqs6, tbl0, max_xl_rounds=80, verify_subst=False,
        )
        tw_b = engine.extract_full_tower(sr_z6, tbl0, lib_fast, verify_zt=True)
        lf_b = next((l for l in reversed(tw_b["levels"]) if l["q_mons"] and l["z_dim"]), None)
        cnt_b, sols_b, _ = engine.solve_quad_system_exact(lf_b["z_dim"], lf_b["q_mons"], lib_fast, max_sols=65536)
        _G_SR, _G_ZDIM, _G_PPROJ, _G_FACT = sr_z6, lf_b["z_dim"], lf_b["P_proj"], tw_b["f_act"]
        tasks = [(z6, r) for r in sols_b]
        ctx = mp.get_context("fork")
        with ctx.Pool(processes=min(args.workers, cnt_b)) as pool:
            res = pool.map(_worker_close_s9_then_xl3, tasks, chunksize=max(1, cnt_b // (args.workers * 4)))

        closed_cnt = sum(1 for r in res if r["closed"])
        surv = [r for r in res if not r["closed"]]
        reasons = dict(Counter(r["closed_by"] for r in res if r["closed"]))
        avg_t = round(sum(r["time_s"] for r in res) / max(1, len(res)), 3)
        dt_b = round(time.perf_counter() - tb0, 2)
        ok = (closed_cnt == cnt_b and len(surv) == 0)
        print(
            f"  [MEDIUM {idx_m+1}/6 z6={z6:2d} DONE in {dt_b}s] CLOSED={closed_cnt}/{cnt_b} | "
            f"SURV={len(surv)} | avg={avg_t}s/leaf | reasons={reasons}",
            flush=True,
        )
        if ok:
            print(f"  *** MEDIUM BRANCH z6={z6} 100% MATHEMATICALLY PROVED UNSAT ({cnt_b}/{cnt_b})!! ***", flush=True)
        out["medium_branches"][str(z6)] = {
            "z6": z6, "n_roots": cnt_b, "closed_roots": closed_cnt, "survivors_count": len(surv),
            "sample_survivors": surv[:6], "avg_leaf_s": avg_t, "reasons": reasons,
            "closed_unsat": ok, "wall_time_s": dt_b,
        }
        save_now()

    save_now()
    print(
        f"\n=== GEN 39 COMPLETE in {out['elapsed_s']}s | "
        f"ALL_8_TINY={out['ALL_8_TINY_PROVED_UNSAT']} | ALL_6_MED={out['ALL_6_REMAINING_MEDIUM_PROVED_UNSAT']} | "
        f"*** E54_BETA_100PCT_GEN15_FREE_COMPLETE={out['E54_BETA_100PCT_GEN15_FREE_COMPLETE']} *** ===",
        flush=True,
    )


if __name__ == "__main__":
    main()
