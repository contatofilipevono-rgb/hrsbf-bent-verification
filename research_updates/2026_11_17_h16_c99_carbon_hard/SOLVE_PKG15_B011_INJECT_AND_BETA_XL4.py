#!/usr/bin/env python3
"""
SOLVE_PKG15_B011_INJECT_AND_BETA_XL4.py

Pure-algebraic 100%-sound (C5-free, no G_z) verification of Claude's pkg15 on B0_11:
  Part 1: Staged s9 injection (verify_subst=True) of ALL 21 pkg15 profiles:
            - Class III: e=5, 37, 54 x {beta, h14, h15, h0, h1}  (15 profiles)
            - Class IV:  e=19, 45, 51 x {gammaP, gammaM}         (6 profiles)
          Plus W_ess MinRank & selective AC180/D8-PQ72 cascades on key survivors,
          and baseline twin check (e=13 vs 45, e=22 vs 54).
  Part 2: FULL-XL4 + Super-Quartics (CG13..16 + AC_D8 + W_D8 + A_5, include_auto_gz=False)
          on the bottleneck beta profiles (e=5, 37, 54) where local deg<=3 cuts were weak!

Zero-Trust Guarantees:
  - Every compact (formas, poly) equation is expanded to 111-var active pset and verified
    against eval_compact_y_poly_scalar on 32 random fiber points (0 mismatches).
  - B0_11 uses build_cell_root_sound("B0_11") and include_auto_gz=False throughout.
"""

import argparse
import json
import random
import sys
import time
from pathlib import Path

WORK_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(WORK_DIR))

import SOLVE_STEP45A_B000_PARALLEL_CLOSER as s45a
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_STEP63A_EXACT_AUTOCORR_PARSEVAL_MOD32_64 as s63a
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_S11_XL4_PROTO as xl4p
import SOLVE_B000_K1_XL4_33QUARTICS as b000_q33
import SOLVE_B000_K1_PKG11_XL5_CASCADE as pkg11
import SOLVE_H16_SUPER_QUARTICS_XL4 as sqx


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


def expand_and_zt(tag, eqs, sr_state, seed=91000):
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
    print(f"  [{tag} EXPAND ZT] {len(psets)} eqs in {time.perf_counter()-t0:.2f}s | zt_mis=0", flush=True)
    return psets


def run_ac180_on_state(tag, sr_in, env, spois_libs, seed=95000):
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg15-dir", required=True, help="Path to pkg15/out directory")
    ap.add_argument("--out", required=True, help="Output JSON path")
    ap.add_argument("--ns-beta", type=int, default=28, help="N_s for FULL-XL4 on beta profiles")
    args = ap.parse_args()

    t_all = time.perf_counter()
    data_dir = Path(args.pkg15_dir)
    spois_libs = spois.compile_c_libs()
    lib9, lib_sh = spois_libs[1], spois_libs[3]
    env = spois.build_cell_root_sound("B0_11", spois_libs)
    tbl = env["tbl"]

    results = {
        "baselines": {},
        "profiles": {},
        "beta_xl4": {},
    }

    # Baselines for all 6 pending reps + twins 13 and 22
    print("\n==================== BASELINES (100% SOUND B0_11) ====================", flush=True)
    sr_bases = {}
    for e_val in (5, 37, 54, 19, 45, 51, 13, 22):
        sr_b = spois.fix_a14_fiber(env, e_val, lib9)
        sr_bases[e_val] = sr_b
        sig_b = state_sig(sr_b)
        results["baselines"][f"e{e_val}"] = sig_b
        print(f"  [B0_11 e={e_val:2d} BASE] {sig_b}", flush=True)

    # All 21 profiles in pkg15
    profile_list = [
        (5, "beta"), (5, "h14"), (5, "h15"), (5, "h0"), (5, "h1"),
        (37, "beta"), (37, "h14"), (37, "h15"), (37, "h0"), (37, "h1"),
        (54, "beta"), (54, "h14"), (54, "h15"), (54, "h0"), (54, "h1"),
        (19, "gammaP"), (19, "gammaM"),
        (45, "gammaP"), (45, "gammaM"),
        (51, "gammaP"), (51, "gammaM"),
    ]
    ac180_targets = {
        (5, "beta"), (5, "h0"),
        (54, "beta"), (54, "h15"), (54, "h0"),
        (45, "gammaP"),
    }
    wess_targets = {
        (5, "beta"), (5, "h0"), (5, "h15"),
        (37, "beta"), (37, "h0"),
        (54, "beta"), (54, "h14"), (54, "h15"), (54, "h0"),
        (19, "gammaP"), (45, "gammaP"), (45, "gammaM"),
    }

    beta_states = {}

    print("\n==================== PART 1: ALL 21 PKG15 PROFILES IN s9 ====================", flush=True)
    for idx, (e_val, pname) in enumerate(profile_list):
        tp = time.perf_counter()
        key = f"e{e_val}_{pname}"
        fname = f"lxl2_B0_11_e{e_val}_{pname}.json"
        raw = json.loads((data_dir / fname).read_text(encoding="utf-8"))
        eqs = raw["equacoes"]
        sr_base = sr_bases[e_val]
        sig0 = results["baselines"][f"e{e_val}"]

        psets = expand_and_zt(key, eqs, sr_base, seed=91100 + idx * 37)
        ps_lin = [ps for rec, ps in zip(eqs, psets) if int(rec["grau"]) <= 1]
        ps_le2 = [ps for rec, ps in zip(eqs, psets) if int(rec["grau"]) <= 2]
        ps_xl5 = [ps for rec, ps in zip(eqs, psets) if is_xl5_plus(rec.get("classe_XL_local", ""))]

        sr1 = s60c.inject_psets_into_s9(sr_base, ps_lin, lib9, tbl)[0] if ps_lin else sr_base
        sig1 = state_sig(sr1)

        sr2 = sr1 if sr1["closed_unsat"] else (s60c.inject_psets_into_s9(sr1, ps_le2, lib9, tbl)[0] if ps_le2 else sr1)
        sig2 = state_sig(sr2)

        sr3 = sr2 if sr2["closed_unsat"] else (s60c.inject_psets_into_s9(sr2, ps_xl5, lib9, tbl)[0] if ps_xl5 else sr2)
        sig3 = state_sig(sr3)

        sr4 = sr3 if sr3["closed_unsat"] else s60c.inject_psets_into_s9(sr3, psets, lib9, tbl)[0]
        sig4 = state_sig(sr4)

        print(
            f"  [{key:11s}] base=({sig0['dim']},{sig0['quads']},{sig0['cubs']}) "
            f"-> lin({len(ps_lin)})=({sig1['dim']},{sig1['quads']},{sig1['cubs']}) "
            f"-> le2({len(ps_le2)})=({sig2['dim']},{sig2['quads']},{sig2['cubs']}) "
            f"-> all({len(psets)})=({sig4['dim']},{sig4['quads']},{sig4['cubs']}) "
            f"UNSAT={sig4['closed_unsat']} [{time.perf_counter()-tp:.2f}s]",
            flush=True,
        )

        sr_final = sr4
        sig_ac = None
        if (e_val, pname) in ac180_targets and not sr4["closed_unsat"]:
            sr_final = run_ac180_on_state(f"{key}_post_pkg15", sr4, env, spois_libs, seed=95100 + idx)
            sig_ac = state_sig(sr_final)
            print(f"    [{key} +AC180/D8-PQ72] {sig_ac}", flush=True)

        wess_info = None
        if sr_final["closed_unsat"]:
            wess_info = {"status": "CLOSED_UNSAT", "k_fix": 0}
        elif (e_val, pname) in wess_targets:
            info_a = s45a.extract_minrank_basis_for_state(f"{key}_AFTER", sr_final, lib9, lib_sh, tbl, rng_seed=9201 + idx)
            th_a = None
            if (sig_ac or sig4)["dim"] <= 95 and info_a.get("status") not in ("NO_W", "NO_M1"):
                th_a = s45a.find_kfix_threshold(f"{key}_AFTER", sr_final, info_a, lib9, tbl, rng_seed=9201 + idx)
            wess_info = {
                "status": str(info_a.get("status", "OK")),
                "nW": int(info_a.get("nW", 0)),
                "low_bas_dim": int(info_a.get("low_bas_dim", 0)),
                "k_fix": int(th_a[0]) if th_a is not None else None,
                "avg_branch_s": round(float(th_a[1]), 3) if th_a is not None else None,
            }
            print(f"    [{key} W_ess] {wess_info}", flush=True)

        if pname == "beta":
            beta_states[e_val] = sr_final

        results["profiles"][key] = {
            "e": e_val,
            "perfil": pname,
            "n_eqs": len(psets),
            "n_lin": len(ps_lin),
            "n_le2": len(ps_le2),
            "n_xl5": len(ps_xl5),
            "base": sig0,
            "after_lin": sig1,
            "after_le2": sig2,
            "after_xl5": sig3,
            "after_all": sig4,
            "after_ac180": sig_ac,
            "wess": wess_info,
            "time_s": round(time.perf_counter() - tp, 2),
        }

    # Part 2: FULL-XL4 + Super-Quartics on beta profiles (e=5, 37, 54)
    print("\n==================== PART 2: FULL-XL4 + SUPER-QUARTICS ON BETA (e=5, 37, 54) ====================", flush=True)
    lib_xl4 = xl4p.compile_xl4_kernel("pkg15_xl4")
    lib_sq = sqx.compile_super_q_kernel("pkg15_sq")
    comb = sqx.build_combinatorial_tables()
    for idx, e_val in enumerate((5, 37, 54)):
        sr_b = beta_states[e_val]
        tag = f"B011_E{e_val}_BETA"
        if sr_b["closed_unsat"]:
            results["beta_xl4"][f"e{e_val}_beta"] = {"closed_unsat_in_s9": True}
            continue
        sel = sqx.discover_and_verify_super_quartics(
            tag, sr_b, env["o_tt_111"], env["b_tt_111"], lib_sq, comb, include_auto_gz=False
        )
        res_xl4 = sqx.run_super_xl4_slice(
            tag, sr_b, env["o_tt_111"], env["b_tt_111"],
            args.ns_beta, 97000 + idx * 100, sel, comb, tbl, lib_xl4, lib_sq,
            tower_builder=None,
        )
        results["beta_xl4"][f"e{e_val}_beta"] = res_xl4

    results["total_s"] = round(time.perf_counter() - t_all, 2)
    Path(args.out).write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\n[DONE] Saved {args.out} in {results['total_s']}s", flush=True)


if __name__ == "__main__":
    main()
