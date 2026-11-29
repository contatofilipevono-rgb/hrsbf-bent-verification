#!/usr/bin/env python3
"""
SOLVE_PKG13_XL5_INJECT.py

Pure-algebraic s9 + Step 63A (AC180 + D8-PQ72) + W_ess MinRank verification of Claude's pkg13:
  1. B0_11 Class I e=3 (C5-free) — ALL remaining admissible W_12 profiles:
       - h15 (524 eqs: 1 lin, 4 >XL5 quads + 8 quads, 345 >=XL5 cubics)
       - h14 (413 eqs: 1 lin, 3 >XL5 quads + 8 quads, 233 >=XL5 cubics)
       - beta (192 eqs: 1 lin, 8 quads, 7 >=XL5 cubics)
       + post-pkg13 Step 63A (AC180 + AC4115 + D8-PQ72) on h15, h14, beta!
  2. B1_11 e=1 (C5 proven) — remaining surviving branches + DIG16:
       - S01_E0_0 + DIG16 + pkg13 (398 eqs, 210 >=XL5)
       - S00_E0_0 h0 + DIG16 + pkg13 (259 eqs, 48 >=XL5)
       - S00_E0_0 h1 + DIG16 + pkg13 (259 eqs, 48 >=XL5)

Zero-Trust Guarantees:
  - Exact algebraic expansion of every compact (formas, poly) equation to 111-var active pset,
    verified against eval_compact_y_poly_scalar on 32 random fiber points (0 mismatches).
  - Staged s9.run_branch_cascade (max_xl_rounds=25, verify_subst=True) + W_ess MinRank.
"""

import argparse
import json
import random
import sys
import time
from pathlib import Path
import numpy as np

WORK_DIR = Path(__file__).resolve().parent
TORRE_B111_DIR = WORK_DIR / "b111_torre_inj"
sys.path.insert(0, str(WORK_DIR))

import SOLVE_STEP45A_B000_PARALLEL_CLOSER as s45a
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_STEP63A_EXACT_AUTOCORR_PARSEVAL_MOD32_64 as s63a
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import SOLVE_B111_TORRE_2ADICA as storre
import SOLVE_B111_S11_XL4_PROTO as xl4p
import SOLVE_B000_K1_XL4_33QUARTICS as b000_q33
import SOLVE_B000_K1_PKG11_XL5_CASCADE as pkg11


def state_sig(sr):
    if sr["closed_unsat"]:
        return {"closed_unsat": True, "dim": 0, "quads": 0, "cubs": 0}
    return {
        "closed_unsat": False,
        "dim": int(111 - len(sr["_lin_pivs"])),
        "quads": int(len(sr["_quad_ids"])),
        "cubs": int(len(sr["_cub_ids"])),
    }


def is_xl5_plus(cls_str):
    return any(tok in str(cls_str) for tok in ("XL5", ">XL4", ">XL5"))


def expand_and_zt(tag, eqs, sr_state, seed=81000):
    t0 = time.perf_counter()
    f_act = sorted(i for i in range(111) if i not in sr_state["_lin_pivs"])
    rng = random.Random(seed)
    zt_xs = [
        b000_q33.lift_free_vec(sum((1 << v) for v in f_act if rng.getrandbits(1)), sr_state["_lin_pivs"], True)
        for _ in range(32)
    ]
    psets = []
    zt_mis = 0
    for rec in eqs:
        fmasks = [sum(1 << int(v) for v in fl) for fl in rec["formas"]]
        poly = rec["poly"]
        ps = pkg11.expand_compact_cubic_to_pset(fmasks, poly, sr_state["_lin_pivs"])
        for x111 in zt_xs:
            if pkg11.eval_pset_scalar(ps, x111) != xl4p.eval_compact_y_poly_scalar(fmasks, poly, x111):
                zt_mis += 1
        psets.append(ps)
    assert zt_mis == 0, f"[{tag}] CRITICAL EXPAND ZT FAIL: {zt_mis}"
    print(f"  [{tag} EXPAND ZT] {len(psets)} eqs expanded in {time.perf_counter()-t0:.2f}s | zt_mis=0", flush=True)
    return psets


def run_ac180_on_state(tag, sr_in, env, spois_libs, seed=85000):
    if sr_in["closed_unsat"]:
        return sr_in
    lib9, lib_ac, lib_d4 = spois_libs[1], spois_libs[4], spois_libs[5]
    tbl = env["tbl"]
    f_act = sorted(i for i in range(111) if i not in sr_in["_lin_pivs"])
    orig_f, basis_f, _, _ = s60c.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_in["_lin_pivs"], f_act)
    out_st = {}
    s63a.run_autocorr_and_parseval_suite(
        orig_f, basis_f, f_act, sr_in,
        env["all_shifts_u16"], env["all_shifts_py"], env["d8_shifts"], env["struct_set"], env["struct_indices"],
        env["c8_idx_256"], env["z_reps_36"], env["z_reps_py"],
        lib_ac, lib_d4, lib9, tbl, env["coord_subs"],
        tag=tag, seed=seed, vq_ctx=None, do_deg4_compare=False, out_states=out_st,
    )
    return out_st.get("sub_ac", sr_in)


def test_b011_profiles(data_dir, spois_libs):
    t0 = time.perf_counter()
    print("\n==================== PART 1: B0_11 Class I e=3 (h15, h14, beta) + PKG13 + AC180 ====================", flush=True)
    lib9, lib_sh = spois_libs[1], spois_libs[3]
    env = spois.build_cell_root_sound("B0_11", spois_libs)
    tbl = env["tbl"]
    sr_base = spois.fix_a14_fiber(env, 3, lib9)
    sig0 = state_sig(sr_base)
    print(f"  [B011_E3 BASELINE] {sig0}", flush=True)

    results = {"baseline": sig0, "profiles": {}}
    for idx, (pname, fname, do_kfix) in enumerate((
        ("h15", "lxl2_B0_11_e3_h15.json", True),
        ("h14", "lxl2_B0_11_e3_h14.json", False),
        ("beta", "lxl2_B0_11_e3_beta.json", False),
    )):
        tp = time.perf_counter()
        raw = json.loads((data_dir / fname).read_text(encoding="utf-8"))
        eqs = raw["equacoes"]
        psets = expand_and_zt(f"B011_{pname}", eqs, sr_base, seed=81100 + idx * 100)

        ps_lin = [ps for rec, ps in zip(eqs, psets) if int(rec["grau"]) <= 1]
        ps_q_gt5 = [ps for rec, ps in zip(eqs, psets) if int(rec["grau"]) <= 2 and is_xl5_plus(rec.get("classe_XL_local", ""))]
        ps_le2 = [ps for rec, ps in zip(eqs, psets) if int(rec["grau"]) <= 2]
        ps_xl5 = [ps for rec, ps in zip(eqs, psets) if is_xl5_plus(rec.get("classe_XL_local", ""))]

        sr1 = s60c.inject_psets_into_s9(sr_base, ps_lin, lib9, tbl)[0] if ps_lin else sr_base
        sig1 = state_sig(sr1)
        print(f"  [B011_{pname} +{len(ps_lin)} LIN] {sig1}", flush=True)

        sr2 = sr1 if sr1["closed_unsat"] else (s60c.inject_psets_into_s9(sr1, ps_le2, lib9, tbl)[0] if ps_le2 else sr1)
        sig2 = state_sig(sr2)
        print(f"  [B011_{pname} +{len(ps_le2)} DEG<=2 (incl {len(ps_q_gt5)} >XL5)] {sig2}", flush=True)

        sr3 = sr2 if sr2["closed_unsat"] else (s60c.inject_psets_into_s9(sr2, ps_xl5, lib9, tbl)[0] if ps_xl5 else sr2)
        sig3 = state_sig(sr3)
        print(f"  [B011_{pname} +{len(ps_xl5)} >=XL5] {sig3}", flush=True)

        sr4 = sr3 if sr3["closed_unsat"] else s60c.inject_psets_into_s9(sr3, psets, lib9, tbl)[0]
        sig4 = state_sig(sr4)
        print(f"  [B011_{pname} +ALL {len(psets)} EQS] {sig4}", flush=True)

        # Post-pkg13 Step 63A (AC180 + AC4115 + D8-PQ72)!
        sr5 = run_ac180_on_state(f"B011_{pname}_post_pkg13", sr4, env, spois_libs, seed=85100 + idx)
        sig5 = state_sig(sr5)
        print(f"  [B011_{pname} +AC180/D8-PQ72] {sig5}", flush=True)

        if sr5["closed_unsat"]:
            wess_a = {"status": "CLOSED_UNSAT", "k_fix": 0}
        else:
            info_a = s45a.extract_minrank_basis_for_state(f"B011_{pname}_AFTER", sr5, lib9, lib_sh, tbl, rng_seed=8201 + idx)
            th_a = None
            if (do_kfix or sig5["dim"] <= 95) and info_a.get("status") not in ("NO_W", "NO_M1"):
                th_a = s45a.find_kfix_threshold(f"B011_{pname}_AFTER", sr5, info_a, lib9, tbl, rng_seed=8201 + idx)
            wess_a = {
                "status": str(info_a.get("status", "OK")),
                "nW": int(info_a.get("nW", 0)),
                "low_bas_dim": int(info_a.get("low_bas_dim", 0)),
                "k_fix": int(th_a[0]) if th_a is not None else None,
                "avg_branch_s": round(float(th_a[1]), 3) if th_a is not None else None,
            }
        print(f"  [B011_{pname} W_ess AFTER] {wess_a} (dt={time.perf_counter()-tp:.2f}s)", flush=True)
        results["profiles"][pname] = {
            "n_eqs": len(psets),
            "n_lin": len(ps_lin),
            "n_q_gt_xl5": len(ps_q_gt5),
            "n_ge_xl5": len(ps_xl5),
            "after_lin": sig1,
            "after_deg_le2": sig2,
            "after_ge_xl5": sig3,
            "after_all": sig4,
            "after_ac180": sig5,
            "wess_after": wess_a,
            "elapsed_s": round(time.perf_counter() - tp, 2),
        }

    results["elapsed_s"] = round(time.perf_counter() - t0, 2)
    return results


def test_b111_remaining(data_dir, spois_libs):
    t0 = time.perf_counter()
    print("\n==================== PART 2: B1_11 e=1 (S01_E0_0, S00_E0_0 h0 & h1) + DIG16 + PKG13 ====================", flush=True)
    lib9, lib_sh = spois_libs[1], spois_libs[3]
    lib_exp = ssig.compile_compact_expander()
    env = spois.build_cell_root_sound("B1_11", spois_libs)
    tbl = env["tbl"]

    specs = [
        ("S01_E0_0", "S01_E0_0", "inj_b111_e1_s01_e0+0_digito.json", "lxl2_B1_11_e1_S01_E0_0.json"),
        ("S00_E0_0_h0", "S00_E0_0", "inj_b111_e1_s00_e0+0_digito_h0.json", "lxl2_B1_11_e1_S00_E0_0.json"),
        ("S00_E0_0_h1", "S00_E0_0", "inj_b111_e1_s00_e0+0_digito_h1.json", "lxl2_B1_11_e1_S00_E0_0.json"),
    ]
    out = {}
    cache_sig = {}
    for idx, (tag, sig_job, dig_file, pkg13_file) in enumerate(specs):
        tp = time.perf_counter()
        if sig_job not in cache_sig:
            cache_sig[sig_job] = storre.build_pkg5_sig_post_ac180(sig_job, env, spois_libs, lib_exp)
        sr_base, sr_pkg5 = cache_sig[sig_job]
        f_act_base = set(i for i in range(111) if i not in sr_base["_lin_pivs"])
        ps_dig, _, _ = storre.load_digito_psets(TORRE_B111_DIR / dig_file, f_act_base)
        sr_in, _ = s60c.inject_psets_into_s9(sr_pkg5, ps_dig, lib9, tbl)
        sig0 = state_sig(sr_in)
        print(f"\n  [{tag} BASELINE (pkg5+AC180+DIG16)] {sig0}", flush=True)

        raw = json.loads((data_dir / pkg13_file).read_text(encoding="utf-8"))
        eqs = raw["equacoes"]
        psets = expand_and_zt(tag, eqs, sr_in, seed=82100 + idx * 100)
        ps_xl5 = [ps for rec, ps in zip(eqs, psets) if is_xl5_plus(rec.get("classe_XL_local", ""))]

        sr1 = sr_in if sr_in["closed_unsat"] else s60c.inject_psets_into_s9(sr_in, ps_xl5, lib9, tbl)[0]
        sig1 = state_sig(sr1)
        print(f"  [{tag} +{len(ps_xl5)} >=XL5] {sig1}", flush=True)

        sr2 = sr1 if sr1["closed_unsat"] else s60c.inject_psets_into_s9(sr1, psets, lib9, tbl)[0]
        sig2 = state_sig(sr2)
        print(f"  [{tag} +ALL {len(psets)} EQS] {sig2}", flush=True)

        if sr2["closed_unsat"]:
            wess_a = {"status": "CLOSED_UNSAT", "k_fix": 0}
        else:
            info_a = s45a.extract_minrank_basis_for_state(f"{tag}_AFTER", sr2, lib9, lib_sh, tbl, rng_seed=8301 + idx)
            wess_a = {"status": str(info_a.get("status", "OK")), "nW": int(info_a.get("nW", 0)), "low_bas_dim": int(info_a.get("low_bas_dim", 0))}
        print(f"  [{tag} W_ess AFTER] {wess_a} (dt={time.perf_counter()-tp:.2f}s)", flush=True)
        out[tag] = {
            "baseline": sig0,
            "n_ge_xl5": len(ps_xl5),
            "n_all": len(psets),
            "after_ge_xl5": sig1,
            "after_all": sig2,
            "wess_after": wess_a,
            "elapsed_s": round(time.perf_counter() - tp, 2),
        }

    out["elapsed_s"] = round(time.perf_counter() - t0, 2)
    return out


def main():
    t0 = time.perf_counter()
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=str, required=True)
    ap.add_argument("--out", type=str, required=True)
    args = ap.parse_args()

    data_dir = Path(args.data_dir)
    spois_libs = spois.compile_c_libs()

    res_b011 = test_b011_profiles(data_dir, spois_libs)
    res_b111 = test_b111_remaining(data_dir, spois_libs)

    out = {
        "b011_cl1_e3_pkg13": res_b011,
        "b111_e1_remaining_pkg13": res_b111,
        "total_s": round(time.perf_counter() - t0, 2),
    }
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved pkg13 s9 injection report to {args.out} in {out['total_s']}s", flush=True)


if __name__ == "__main__":
    main()
