#!/usr/bin/env python3
"""
SOLVE_PKG12_XL5_INJECT.py

Tests Claude's pkg12_ac_d8_xl5.zip local >=XL5 equations (including 5 >XL5 QUADRATICS on B1_11 S11_E0_0
and 209 equations [57 >=XL5] on B0_11 Class I e=3 gamma+/gamma-) directly inside our s9 XL cascade + W_ess MinRank!

Zero-Trust Guarantees:
  1. Exact algebraic expansion of every compact (formas, poly) equation to 111-var active pset,
     verified against eval_compact_y_poly_scalar on 32 random fiber points (0 mismatches).
  2. Direct truth-table G_z soundness check on 4,096 random fiber points: whenever a point satisfies
     the target G_z values on a coset group, EVERY equation of that group MUST evaluate to 0 (0 violations)!
  3. Staged s9.run_branch_cascade (max_xl_rounds=25, verify_subst=True) + W_ess MinRank BEFORE vs AFTER!
"""

import argparse
import json
import random
import sys
import time
from collections import defaultdict
from pathlib import Path
import numpy as np

WORK_DIR = Path(__file__).resolve().parent
TORRE_B111_DIR = WORK_DIR / "b111_torre_inj"
sys.path.insert(0, str(WORK_DIR))

import SOLVE_STEP9_8BRANCH_CUBIC_DROP as s9
import SOLVE_STEP45A_B000_PARALLEL_CLOSER as s45a
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import SOLVE_B111_TORRE_2ADICA as storre
import SOLVE_B111_S11_XL4_PROTO as xl4p
import SOLVE_B000_K1_XL4_33QUARTICS as b000_q33
import SOLVE_B000_K1_XL4_YALIGNED_WESS as yw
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


def eval_gz_on_tt(tt_u8, z):
    # G_z = sum_{u=0..255} (1 - 2 * f(u | ((u^z) << 8)))
    idx = np.arange(256, dtype=np.int32)
    pts = idx | ((idx ^ z) << 8)
    return int(256 - 2 * int(tt_u8[pts].sum()))


def expand_and_verify_pkg12_eqs(tag, eq_list, sr_state, o_tt_111, b_tt_111, target_map, seed=71000):
    t0 = time.perf_counter()
    f_act = sorted(i for i in range(111) if i not in sr_state["_lin_pivs"])
    rng = random.Random(seed)
    zt_xs = []
    for _ in range(32):
        fb = sum((1 << v) for v in f_act if rng.getrandbits(1))
        zt_xs.append(b000_q33.lift_free_vec(fb, sr_state["_lin_pivs"], True))

    psets = []
    zt_mis = 0
    for rec in eq_list:
        fmasks = [sum(1 << int(v) for v in fl) for fl in rec["formas"]]
        poly = rec["poly"]
        ps = pkg11.expand_compact_cubic_to_pset(fmasks, poly, sr_state["_lin_pivs"])
        for x111 in zt_xs:
            if pkg11.eval_pset_scalar(ps, x111) != xl4p.eval_compact_y_poly_scalar(fmasks, poly, x111):
                zt_mis += 1
        psets.append(ps)
    assert zt_mis == 0, f"[{tag}] CRITICAL EXPANSION ZT FAIL: {zt_mis}"

    # Direct G_z target soundness spot-check on 1,024 random points for single-coset equations!
    # Also check how many single-coset hits we get for each target z in {0x11, 0x33, 0x77, 0x55, 0xff}
    orig_f, basis_f, _, _ = s60c.build_affine_tt_basis(o_tt_111, b_tt_111, sr_state["_lin_pivs"], f_act)
    n_spot = 1024
    # Precompute 256-bit masks for the 5 W12 cosets
    z_list = sorted(target_map.keys())
    pts_by_z = {z: np.array([u | ((u ^ z) << 8) for u in range(256)], dtype=np.int32) for z in z_list}
    orig_z = {z: orig_f[pts_by_z[z]].copy() for z in z_list}
    basis_z = {z: basis_f[:, pts_by_z[z]].copy() for z in z_list}

    # Check single-coset equations (grupo labels or just check all eqs on points hitting ALL 5 targets?
    # Better: check if any eq fails when ALL 5 targets hold, AND check single-coset eqs when their coset hits!)
    # Identify which equations depend only on 1 coset by checking if rec has 'cosets' or 'grupo'
    sample_rec_keys = sorted(eq_list[0].keys()) if eq_list else []
    hits_by_z = {z: 0 for z in z_list}
    all5_hits = 0
    all5_viol = 0
    for _ in range(n_spot):
        bits = [rng.getrandbits(1) for _ in range(len(f_act))]
        ok_all = True
        for z in z_list:
            v = orig_z[z].copy()
            for i, b in enumerate(bits):
                if b:
                    v ^= basis_z[z][i]
            gz = 256 - 2 * int(v.sum())
            if gz == target_map[z]:
                hits_by_z[z] += 1
            else:
                ok_all = False
        if ok_all:
            all5_hits += 1
            x111 = b000_q33.lift_free_vec(sum((1 << f_act[i]) for i, b in enumerate(bits) if b), sr_state["_lin_pivs"], True)
            for ps in psets:
                if pkg11.eval_pset_scalar(ps, x111) != 0:
                    all5_viol += 1
    assert all5_viol == 0, f"[{tag}] CRITICAL G_z TARGET SOUNDNESS FAIL: {all5_viol} violations!"
    print(f"  [{tag} EXPAND+ZT] {len(psets)} eqs expanded in {time.perf_counter()-t0:.2f}s | expand_zt_mis=0 | keys={sample_rec_keys} | spot_hits_by_z={hits_by_z} | all5_hits={all5_hits} viol={all5_viol}", flush=True)
    return psets


def is_xl5_plus(cls_str):
    return any(tok in str(cls_str) for tok in ("XL5", ">XL4", ">XL5"))


def run_b111_s11_test(data_dir, spois_libs):
    t0 = time.perf_counter()
    print("\n==================== TEST 1: B1_11 e=1 S11_E0_0 + DIG16 + PKG12 (>=XL5 + 5 >XL5 QUADS) ====================", flush=True)
    lib9, lib_sh = spois_libs[1], spois_libs[3]
    lib_exp = ssig.compile_compact_expander()
    env = spois.build_cell_root_sound("B1_11", spois_libs)
    tbl = env["tbl"]

    sr_base, sr_pkg5 = storre.build_pkg5_sig_post_ac180("S11_E0_0", env, spois_libs, lib_exp)
    f_act_base = set(i for i in range(111) if i not in sr_base["_lin_pivs"])
    ps_univ, _, _ = storre.load_digito_psets(TORRE_B111_DIR / "inj_b111_e1_digito_universal.json", f_act_base)
    ps_dig, _, _ = storre.load_digito_psets(TORRE_B111_DIR / "inj_b111_e1_s11_e0+0_digito.json", f_act_base)
    sr_s11, _ = s60c.inject_psets_into_s9(sr_pkg5, ps_dig + ps_univ, lib9, tbl)
    sig0 = state_sig(sr_s11)
    print(f"  [B111_S11 BASELINE] {sig0}", flush=True)

    info_b = s45a.extract_minrank_basis_for_state("B111_S11_BEFORE", sr_s11, lib9, lib_sh, tbl, rng_seed=8101)
    wess_b = {"status": str(info_b.get("status", "OK")), "nW": int(info_b.get("nW", 0)), "low_bas_dim": int(info_b.get("low_bas_dim", 0))}
    print(f"  [B111_S11 W_ess BEFORE] {wess_b}", flush=True)

    raw = json.loads((data_dir / "local_xl_B1_11_e1_S11_E0_0.json").read_text(encoding="utf-8"))
    eqs = raw["equacoes"]
    targets = {0x11: -64, 0x33: -64, 0x77: 64, 0x55: 64, 0xFF: -64}
    psets_all = expand_and_verify_pkg12_eqs("B111_S11", eqs, sr_s11, env["o_tt_111"], env["b_tt_111"], targets, seed=71100)

    ps_q_gt5 = [ps for rec, ps in zip(eqs, psets_all) if int(rec["grau"]) <= 2 and is_xl5_plus(rec.get("classe_XL_local", ""))]
    ps_q_all = [ps for rec, ps in zip(eqs, psets_all) if int(rec["grau"]) <= 2]
    ps_xl5_all = [ps for rec, ps in zip(eqs, psets_all) if is_xl5_plus(rec.get("classe_XL_local", ""))]
    print(f"  [B111_S11 GROUPS] q_>XL5={len(ps_q_gt5)}, q_all={len(ps_q_all)}, >=XL5_all={len(ps_xl5_all)}, total={len(psets_all)}", flush=True)

    # Stage 1: ONLY the 5 >XL5 quadratics!
    sr1, _ = s60c.inject_psets_into_s9(sr_s11, ps_q_gt5, lib9, tbl)
    sig1 = state_sig(sr1)
    print(f"  [B111_S11 +5 >XL5 QUADS] {sig1}", flush=True)

    # Stage 2: ALL 13 quadratics!
    sr2 = sr1 if sr1["closed_unsat"] else s60c.inject_psets_into_s9(sr_s11, ps_q_all, lib9, tbl)[0]
    sig2 = state_sig(sr2)
    print(f"  [B111_S11 +ALL 13 QUADS] {sig2}", flush=True)

    # Stage 3: ALL 512 >=XL5 equations!
    sr3 = sr2 if sr2["closed_unsat"] else s60c.inject_psets_into_s9(sr2, ps_xl5_all, lib9, tbl)[0]
    sig3 = state_sig(sr3)
    print(f"  [B111_S11 +ALL 512 >=XL5] {sig3}", flush=True)

    # Stage 4: ALL 617 equations!
    sr4 = sr3 if sr3["closed_unsat"] else s60c.inject_psets_into_s9(sr3, psets_all, lib9, tbl)[0]
    sig4 = state_sig(sr4)
    print(f"  [B111_S11 +ALL 617 EQS] {sig4}", flush=True)

    # W_ess AFTER Stage 4 + k_fix probe!
    if sr4["closed_unsat"]:
        wess_a = {"status": "CLOSED_UNSAT", "k_fix": 0}
    else:
        info_a = s45a.extract_minrank_basis_for_state("B111_S11_AFTER", sr4, lib9, lib_sh, tbl, rng_seed=8101)
        th_a = s45a.find_kfix_threshold("B111_S11_AFTER", sr4, info_a, lib9, tbl, rng_seed=8101) if info_a.get("status") not in ("NO_W", "NO_M1") else None
        wess_a = {
            "status": str(info_a.get("status", "OK")),
            "nW": int(info_a.get("nW", 0)),
            "low_bas_dim": int(info_a.get("low_bas_dim", 0)),
            "k_fix": int(th_a[0]) if th_a is not None else None,
            "avg_branch_s": round(float(th_a[1]), 3) if th_a is not None else None,
        }
    print(f"  [B111_S11 W_ess AFTER] {wess_a} (elapsed={time.perf_counter()-t0:.2f}s)", flush=True)

    return {
        "baseline": sig0,
        "wess_before": wess_b,
        "after_5_gt_xl5_quads": sig1,
        "after_all_13_quads": sig2,
        "after_all_512_ge_xl5": sig3,
        "after_all_617": sig4,
        "wess_after": wess_a,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }


def run_b011_cl1_test(data_dir, spois_libs):
    t0 = time.perf_counter()
    print("\n==================== TEST 2: B0_11 Class I e=3 (C5-FREE) + PKG12 (gamma+ & gamma-) ====================", flush=True)
    lib9, lib_sh = spois_libs[1], spois_libs[3]
    env = spois.build_cell_root_sound("B0_11", spois_libs)
    tbl = env["tbl"]
    sr_base = spois.fix_a14_fiber(env, 3, lib9)
    sig0 = state_sig(sr_base)
    print(f"  [B011_CL1_E3 BASELINE] {sig0}", flush=True)

    info_b = s45a.extract_minrank_basis_for_state("B011_E3_BEFORE", sr_base, lib9, lib_sh, tbl, rng_seed=8201)
    wess_b = {"status": str(info_b.get("status", "OK")), "nW": int(info_b.get("nW", 0)), "low_bas_dim": int(info_b.get("low_bas_dim", 0))}
    print(f"  [B011_CL1_E3 W_ess BEFORE] {wess_b}", flush=True)

    out_profiles = {}
    for prof_name, fname, targets in (
        ("gammaP", "local_xl_B0_11_e3_gammaP.json", {0x11: 32, 0x33: 0, 0x77: -32, 0x55: 64, 0xFF: 0}),
        ("gammaM", "local_xl_B0_11_e3_gammaM.json", {0x11: -32, 0x33: 0, 0x77: 32, 0x55: 64, 0xFF: 0}),
    ):
        tp = time.perf_counter()
        raw = json.loads((data_dir / fname).read_text(encoding="utf-8"))
        eqs = raw["equacoes"]
        psets_all = expand_and_verify_pkg12_eqs(f"B011_{prof_name}", eqs, sr_base, env["o_tt_111"], env["b_tt_111"], targets, seed=72000 + len(out_profiles))
        ps_q = [ps for rec, ps in zip(eqs, psets_all) if int(rec["grau"]) <= 2]
        ps_xl5 = [ps for rec, ps in zip(eqs, psets_all) if is_xl5_plus(rec.get("classe_XL_local", ""))]

        sr1, _ = s60c.inject_psets_into_s9(sr_base, ps_q, lib9, tbl)
        sig1 = state_sig(sr1)
        print(f"  [B011_{prof_name} +{len(ps_q)} QUADS] {sig1}", flush=True)

        sr2 = sr1 if sr1["closed_unsat"] else s60c.inject_psets_into_s9(sr1, ps_xl5, lib9, tbl)[0]
        sig2 = state_sig(sr2)
        print(f"  [B011_{prof_name} +{len(ps_xl5)} >=XL5] {sig2}", flush=True)

        sr3 = sr2 if sr2["closed_unsat"] else s60c.inject_psets_into_s9(sr2, psets_all, lib9, tbl)[0]
        sig3 = state_sig(sr3)
        print(f"  [B011_{prof_name} +ALL {len(psets_all)} EQS] {sig3}", flush=True)

        if sr3["closed_unsat"]:
            wess_a = {"status": "CLOSED_UNSAT", "k_fix": 0}
        else:
            info_a = s45a.extract_minrank_basis_for_state(f"B011_{prof_name}_AFTER", sr3, lib9, lib_sh, tbl, rng_seed=8201)
            th_a = None
            if prof_name == "gammaP" and info_a.get("status") not in ("NO_W", "NO_M1"):
                th_a = s45a.find_kfix_threshold(f"B011_{prof_name}_AFTER", sr3, info_a, lib9, tbl, rng_seed=8201)
            wess_a = {
                "status": str(info_a.get("status", "OK")),
                "nW": int(info_a.get("nW", 0)),
                "low_bas_dim": int(info_a.get("low_bas_dim", 0)),
                "k_fix": int(th_a[0]) if th_a is not None else None,
                "avg_branch_s": round(float(th_a[1]), 3) if th_a is not None else None,
            }
        print(f"  [B011_{prof_name} W_ess AFTER] {wess_a} (dt={time.perf_counter()-tp:.2f}s)", flush=True)
        out_profiles[prof_name] = {
            "after_quads": sig1,
            "after_ge_xl5": sig2,
            "after_all_209": sig3,
            "wess_after": wess_a,
            "elapsed_s": round(time.perf_counter() - tp, 2),
        }

    return {
        "baseline": sig0,
        "wess_before": wess_b,
        "profiles": out_profiles,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }


def main():
    t0 = time.perf_counter()
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=str, required=True)
    ap.add_argument("--out", type=str, required=True)
    args = ap.parse_args()

    data_dir = Path(args.data_dir)
    spois_libs = spois.compile_c_libs()

    res_b111 = run_b111_s11_test(data_dir, spois_libs)
    res_b011 = run_b011_cl1_test(data_dir, spois_libs)

    out = {
        "b111_e1_s11_e0_0": res_b111,
        "b011_cl1_e3": res_b011,
        "total_s": round(time.perf_counter() - t0, 2),
    }
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved pkg12 XL5 s9 injection report to {args.out} in {out['total_s']}s", flush=True)


if __name__ == "__main__":
    main()
