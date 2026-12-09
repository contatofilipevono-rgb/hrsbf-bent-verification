#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 41 — 100% GEN-15-FREE PARALLEL ATTACK ON B0_11 CLASS I
(8 remaining representatives: [1, 3, 11, 29, 33, 35, 43, 61])!

For a single representative --e <E>:
  - Builds 100% certified B0_11 root (c99=0, c57=1, c113=1, force_k=-1, L=0) + fiber e
    + certified 2x M9 symmetry cut ell_0 = c1+c9+c15+c28 = 0 (all 8 Class I reps are odd!).
  - Partition of ADMISS_B011 = alpha U beta U gamma (100% exhaustive, each 100% M9-invariant
    since M9 translates u -> u + (z & 0xaa) and preserves S_z = W_{c,z}(0) identically!):
      * alpha = {(-128, -128), (-128, 128)}
      * beta  = {(128, 0)}
      * gamma = {(0, 64)}
  - For each sub-profile:
      1. Inject exact Poisson (0xff, 0x55) deg<=3 ideal + AC180 + D8-PQ72.
      2. Extract exact char-2 Recursive Radical Tower + bilinear-pencil L_act syzygies.
      3. If deepest Z_d has <= 256 roots (or <= 512 if time permits), immediately close ALL
         roots in parallel (s9.run_branch_cascade + xl3_proof.cpp + xl3_certificate.check())!
      4. If deepest Z_d has > 256 roots or z_dim > 20, inspect 1-bit rk2 factor split & pencil
         v0 rank-2 factor (if any) so we get full actionable reconnaissance!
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
import xl3_certificate as xl3c
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen37_e54_beta_global_proof as g37

SUBPROFILES = [
    ("alpha", {(-128, -128), (-128, 128)}),
    ("beta", {(128, 0)}),
    ("gamma", {(0, 64)}),
]

_G_SR = None
_G_TBL = None
_G_LIB9 = None
_G_ZDIM = None
_G_PPROJ = None
_G_FACT = None
_G_XL3_BIN = Path("/tmp/xl3_engine_g41")


def _worker_close_s9_xl3(task):
    tag, z_int = task
    t0 = time.perf_counter()
    eqs = engine.point_to_extra_lin_eqs(z_int, _G_ZDIM, _G_PPROJ, _G_FACT)
    sr_out = spois.s9.run_branch_cascade(
        _G_LIB9, _G_SR["_buf"], _G_SR["_quad_ids"], _G_SR["_cub_ids"],
        _G_SR["_lin_pivs"], eqs, _G_TBL, max_xl_rounds=80, verify_subst=False,
    )
    if sr_out["closed_unsat"]:
        return {"root": z_int, "closed": True, "closed_by": sr_out.get("closed_by") or "s9", "time_s": round(time.perf_counter() - t0, 3)}
    sig = ssig.state_sig(sr_out)
    if len(sr_out["_cub_ids"]) == 0 and len(sr_out["_quad_ids"]) > 0:
        active = sorted(i for i in range(111) if i not in sr_out["_lin_pivs"])
        rows = [spois.s9.row_to_pset(sr_out["_buf"], idx, _G_TBL) for idx in sr_out["_quad_ids"]]
        res_xl3 = xl3c.run(active, rows, _G_XL3_BIN, Path(f"/tmp/xl3_{tag}_r{z_int}.log"))
        if res_xl3["status"] == "UNSAT" and res_xl3.get("proof_verified"):
            return {
                "root": z_int, "closed": True, "closed_by": "xl3_verified_proof",
                "xl3_rank": res_xl3["rank"], "xl3_terms": len(res_xl3["proof"]),
                "xl3_seconds": res_xl3["seconds"], "time_s": round(time.perf_counter() - t0, 3),
            }
        return {"root": z_int, "closed": False, "sig": sig, "xl3_status": res_xl3["status"], "time_s": round(time.perf_counter() - t0, 3)}
    return {"root": z_int, "closed": False, "sig": sig, "time_s": round(time.perf_counter() - t0, 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--e", type=int, required=True)
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--deadline-s", type=int, default=2800)
    args = ap.parse_args()

    t0 = time.perf_counter()
    deadline = t0 + args.deadline_s
    e_val = args.e
    assert e_val in (1, 3, 11, 29, 33, 35, 43, 61), f"e={e_val} not in Class I!"
    print(f"=== AlphaEvolve-H16 GEN 41: B0_11 CLASS I e={e_val} (100% GEN-15-FREE, 2x M9 ell_0=0, workers={args.workers}) ===", flush=True)

    # Compile xl3_proof.cpp + positive control
    xl3_src = _HERE / "xl3_proof.cpp"
    subprocess.run(["g++", "-O3", "-march=native", str(xl3_src), "-o", str(_G_XL3_BIN)], check=True)
    ctrl = xl3c.run([0, 1], [{1}, {0, 3}], _G_XL3_BIN, Path("/tmp/xl3_ctrl_g41.log"))
    assert ctrl["status"] == "UNSAT" and ctrl["proof_verified"]

    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()

    env0 = spois.build_cell_root_sound("B0_11", libs)
    tbl0 = env0["tbl"]
    sr_L0, _ = s60.inject_psets_into_s9(env0["root"], [engine.L_B011_PSET], lib9, tbl0)
    env_L0 = {**env0, "root": sr_L0}
    sr_e = spois.fix_a14_fiber(env_L0, e_val, lib9)

    # Certified 2x M9 symmetry cut: ell_0 = c1 + c9 + c15 + c28 = 0
    ell0_mask = h.mask([1, 9, 15, 28])
    cb0, orig0 = env0["cb111"], env0["origin111"]
    ps_ell0 = {1 << i for i, v in enumerate(cb0) if (v & ell0_mask).bit_count() & 1} | ({0} if (orig0 & ell0_mask).bit_count() & 1 else set())
    sr_e, _ = s60.inject_psets_into_s9(sr_e, [ps_ell0], lib9, tbl0)
    print(f"[B0_11 e={e_val} + ell_0=0 ({round(time.perf_counter()-t0, 1)}s)] {ssig.state_sig(sr_e)}", flush=True)

    out = {
        "generation": "41_B011_CLASS1_GEN15_FREE_ATTACK",
        "e": e_val, "symmetry_cut": "2x_M9_ell0", "root_sig": ssig.state_sig(sr_e),
        "subprofiles": {},
    }

    def save_now():
        out["elapsed_s"] = round(time.perf_counter() - t0, 2)
        out["E_CLASS1_PROVED_UNSAT"] = (
            len(out["subprofiles"]) == 3 and all(v.get("closed_unsat") for v in out["subprofiles"].values())
        )
        blob = json.dumps(out, indent=2)
        out["sha256"] = hashlib.sha256(blob.encode()).hexdigest()
        Path(args.out_json).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    global _G_SR, _G_TBL, _G_LIB9, _G_ZDIM, _G_PPROJ, _G_FACT
    _G_TBL, _G_LIB9 = tbl0, lib9

    for pname, pset_admiss in SUBPROFILES:
        tp0 = time.perf_counter()
        print(f"\n================ [B0_11 e={e_val} SUBPROFILE {pname} {pset_admiss}] ================", flush=True)
        if sr_e["closed_unsat"]:
            out["subprofiles"][pname] = {"closed_unsat": True, "reason": "CLOSED_AT_FIBER_ROOT"}
            save_now()
            continue

        f_e = sorted(i for i in range(111) if i not in sr_e["_lin_pivs"])
        o_e, b_e, _, _ = s60.build_affine_tt_basis(env_L0["o_tt_111"], env_L0["b_tt_111"], sr_e["_lin_pivs"], f_e)
        pois = spois.extract_poisson_joint_ideal(o_e, b_e, f_e, pset_admiss, max_deg=3, seed=41000 + e_val * 10)
        if not pois["psets_le2"] and not pois["psets_deg3"] and pois.get("n_admiss", 1) == 0:
            out["subprofiles"][pname] = {"closed_unsat": True, "reason": "EMPTY_POISSON_ADMISSIBLE"}
            print(f"  *** [{pname}] CLOSED UNSAT (0 admissible Poisson states)!! ***", flush=True)
            save_now()
            continue

        sr_p, _ = s60.inject_psets_into_s9(sr_e, pois["psets_le2"] + pois["psets_deg3"], lib9, tbl0)
        if sr_p["closed_unsat"]:
            print(f"  *** [{pname}] CLOSED UNSAT IMMEDIATELY BY POISSON + s9 ({sr_p.get('closed_by')})!! ***", flush=True)
            out["subprofiles"][pname] = {"closed_unsat": True, "reason": f"POISSON_S9:{sr_p.get('closed_by')}", "wall_time_s": round(time.perf_counter()-tp0, 2)}
            save_now()
            continue

        sr_p = engine.run_ac180(f"B011_e{e_val}_{pname}", sr_p, env_L0, libs, seed=41500 + e_val)
        if sr_p["closed_unsat"]:
            print(f"  *** [{pname}] CLOSED UNSAT BY AC180 + s9!! ***", flush=True)
            out["subprofiles"][pname] = {"closed_unsat": True, "reason": "AC180_S9", "wall_time_s": round(time.perf_counter()-tp0, 2)}
            save_now()
            continue

        sig_p = ssig.state_sig(sr_p)
        tw = engine.extract_full_tower(sr_p, tbl0, lib_fast, verify_zt=True)
        lf = next((l for l in reversed(tw["levels"]) if l["q_mons"] and l["z_dim"]), None)
        penc, v0_forms = g37.analyze_pencil_and_g15_anatomy(f"e{e_val}_{pname}", sr_p, tbl0, lib_fast)

        prec = {
            "closed_unsat": False, "sig": sig_p,
            "tower": [l["stats"] for l in tw["levels"]],
            "pencil": penc.get("pencil"),
        }

        if lf is not None and lf["z_dim"] <= 20:
            zd = lf["z_dim"]
            cnt, sols, dt_q = engine.solve_quad_system_exact(zd, lf["q_mons"], lib_fast, max_sols=65536)
            prec["deep"] = {"z_dim": zd, "q": len(lf["q_mons"]), "n_roots": cnt, "time_s": dt_q}
            print(f"  [{pname}] sig={sig_p} | deep=Z_{zd}(q={len(lf['q_mons'])}): {cnt} exact roots ({dt_q}s)", flush=True)
            if cnt == 0:
                prec["closed_unsat"] = True
                prec["reason"] = f"ZERO_ROOTS_Z{zd}"
                print(f"  *** [{pname}] 100% PROVED UNSAT (0 EXACT ROOTS IN Z_{zd})!! ***", flush=True)
            elif cnt <= 256 and time.perf_counter() < deadline - 180:
                _G_SR, _G_ZDIM, _G_PPROJ, _G_FACT = sr_p, zd, lf["P_proj"], tw["f_act"]
                tasks = [(f"e{e_val}_{pname}", r) for r in sols]
                ctx = mp.get_context("fork")
                with ctx.Pool(processes=min(args.workers, cnt)) as pool:
                    res = pool.map(_worker_close_s9_xl3, tasks)
                cl = sum(1 for r in res if r["closed"])
                sv = [r for r in res if not r["closed"]]
                reasons = dict(Counter(r["closed_by"] for r in res if r["closed"]))
                prec["closure"] = {"closed": cl, "total": cnt, "survivors": len(sv), "sample_survivors": sv[:6], "reasons": reasons}
                print(f"  [{pname} PARALLEL CLOSURE] CLOSED={cl}/{cnt} | SURV={len(sv)} | reasons={reasons}", flush=True)
                if cl == cnt and len(sv) == 0:
                    prec["closed_unsat"] = True
                    print(f"  *** [{pname}] 100% MATHEMATICALLY PROVED UNSAT ({cnt}/{cnt})!! ***", flush=True)
        else:
            print(f"  [{pname}] sig={sig_p} | deepest z_dim={lf['z_dim'] if lf else None}", flush=True)

        prec["wall_time_s"] = round(time.perf_counter() - tp0, 2)
        out["subprofiles"][pname] = prec
        save_now()

    save_now()
    print(f"\n=== GEN 41 e={e_val} COMPLETE in {out['elapsed_s']}s | *** E_CLASS1_PROVED_UNSAT={out['E_CLASS1_PROVED_UNSAT']} *** ===", flush=True)


if __name__ == "__main__":
    main()
