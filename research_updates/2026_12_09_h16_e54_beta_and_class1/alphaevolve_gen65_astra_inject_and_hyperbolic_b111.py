#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 65 — ASTRA GEN-44 A13 COUPLINGS + GEN-60 128-SLICE HYPERBOLIC Z_14 ON B1_11!
1. Tests Astra's `signed_only` (S_55 = 64) on B0_11 e=43 gamma (after our full Gen 44 Poisson+AC180)
   and e=3 gamma to see if q jumps 24->25 (and shrinks e=43's tree!).
2. Injects Astra's `reference_plus_new` (8 polynomials: l_ff*eps_05 + signed (S_11,S_ff) + 6 new A13 cubics)
   into B1_11 leaf91 (e=1, Z_3=1, Z_6=4), specializes Z_2 root=3 (dim=89, q=22 -> Z_14 with 8,256 roots),
   and applies our Zero-Trust 128-slice hyperbolic partition (64.5x reduction!) across all 128 slices!
"""

import gzip
import json
import multiprocessing as mp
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
import b111_census as bc
import audit_profile_and_overlap as apo
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen44_rk2_l3_close as g44
import alphaevolve_gen60_hyperbolic_z14_e3_beta as g60


def load_psets(entries):
    return [{int(hx, 16) for hx in item["terms_111"]} for item in entries if item.get("terms_111")]


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 65: ASTRA A13 COUPLINGS + 128-SLICE HYPERBOLIC B1_11 ===", flush=True)
    with gzip.open(_HERE / "astra_gen44_inject.json.gz", "rt", encoding="utf-8") as fp:
        inj_data = json.load(fp)
    print(f"  Loaded astra_gen44_inject.json.gz ({len(inj_data)} keys)", flush=True)

    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()
    out = {}

    # =========================================================================
    # TEST 1: B0_11 e=43 gamma + Astra's signed_only (S_55 = 64)
    # =========================================================================
    env0 = spois.build_cell_root_sound("B0_11", libs)
    tbl = env0["tbl"]
    cb0, orig0 = env0["cb111"], env0["origin111"]
    ell0_mask = h.mask([1, 9, 15, 28])
    ps_ell0 = {1 << i for i, v in enumerate(cb0) if (v & ell0_mask).bit_count() & 1} | ({0} if (orig0 & ell0_mask).bit_count() & 1 else set())
    sr_L0, _ = s60.inject_psets_into_s9(env0["root"], [engine.L_B011_PSET], lib9, tbl)
    env_b011 = {**env0, "root": sr_L0}
    _, gamma_rows, _ = apo.profiles()
    gamma_targets = {z: (int(gamma_rows[0, ci]) // 16) & 1 for ci, z in enumerate(h.reps[1:], start=1)}

    for e_val, key_name in [(43, "B0_e43_gamma"), (3, "B0_e3_gamma")]:
        sr = spois.fix_a14_fiber(env_b011, e_val, lib9)
        sr, _ = s60.inject_psets_into_s9(sr, [ps_ell0], lib9, tbl)
        sr, _ = g44.inject_mod32_quads(sr, env_b011, gamma_targets, lib9)
        f_e = sorted(i for i in range(111) if i not in sr["_lin_pivs"])
        o_e, b_e, _, _ = s60.build_affine_tt_basis(env_b011["o_tt_111"], env_b011["b_tt_111"], sr["_lin_pivs"], f_e)
        pois = spois.extract_poisson_joint_ideal(o_e, b_e, f_e, {(0, 64)}, max_deg=3, seed=65000 + e_val)
        sr, _ = s60.inject_psets_into_s9(sr, pois["psets_le2"] + pois["psets_deg3"], lib9, tbl)
        sig_pre = ssig.state_sig(sr)
        ps_ast = load_psets(inj_data[key_name]["signed_only"])
        sr_post, chg = s60.inject_psets_into_s9(sr, ps_ast, lib9, tbl)
        sig_post = ssig.state_sig(sr_post)
        _, bt_post = g44.pick_best_branching_subtower(sr_post, tbl, lib_fast)
        bt_s = f"{bt_post['mode']}:Z_{bt_post['z_dim']}(q={bt_post['q']},r={bt_post['n_roots']})" if bt_post else "NONE"
        print(f"  *** [{key_name} + Astra S_55=64] before={sig_pre} -> chg={chg} -> after={sig_post} | bt={bt_s} ***", flush=True)
        out[key_name] = {"before": sig_pre, "chg": bool(chg), "after": sig_post, "bt": bt_s}

    # =========================================================================
    # TEST 2: B1_11 leaf91 + Astra reference_plus_new -> Z_2 root=3 -> 128-SLICE HYPERBOLIC Z_14!
    # =========================================================================
    Path("gen35").mkdir(exist_ok=True)
    patterns = bc.audited_profiles()
    env1 = spois.build_cell_root_sound("B1_11", libs)
    root1, tbl1 = env1["root"], env1["tbl"]
    start1, direct1 = env1["origin111"], env1["cb111"]
    value, form = bc.symmetry(1, "label")
    extra = [(h.mapv(direct1, f), h.dot(f, value ^ start1)) for f in env1["a14_forms"]]
    extra.append((h.mapv(direct1, form), h.dot(form, start1)))
    st = s9.run_branch_cascade(lib9, root1["_buf"], root1["_quad_ids"], root1["_cub_ids"], root1["_lin_pivs"], extra, tbl1, max_xl_rounds=25, verify_subst=True)
    act = sorted(set(range(111)) - st["_lin_pivs"].keys())
    _, _, y, dx = s60.build_affine_tt_basis(env1["o_tt_111"], env1["b_tt_111"], st["_lin_pivs"], act)
    _, _, common, _ = bc.conditions(start1 ^ h.xor_selected(direct1, y), [h.xor_selected(direct1, v) for v in dx], act, patterns)
    known = [s9.row_to_pset(st["_buf"], idx, tbl1) for idx in st["_quad_ids"]]
    sr_r1, _ = s60.inject_psets_into_s9(st, [common[i] for i in bc.rank_basis(common, known)], lib9, tbl1)
    tw1 = engine.extract_full_tower(sr_r1, tbl1, lib_fast, verify_zt=True)
    lf1 = next(l for l in reversed(tw1["levels"]) if l["q_mons"] and l["z_dim"])
    sr_z3 = s9.run_branch_cascade(lib9, sr_r1["_buf"], sr_r1["_quad_ids"], sr_r1["_cub_ids"], sr_r1["_lin_pivs"],
                                  engine.point_to_extra_lin_eqs(1, lf1["z_dim"], lf1["P_proj"], tw1["f_act"]), tbl1, max_xl_rounds=25, verify_subst=False)
    tw2 = engine.extract_full_tower(sr_z3, tbl1, lib_fast, verify_zt=True)
    lf2 = next(l for l in reversed(tw2["levels"]) if l["q_mons"] and l["z_dim"])
    sr_leaf91 = s9.run_branch_cascade(lib9, sr_z3["_buf"], sr_z3["_quad_ids"], sr_z3["_cub_ids"], sr_z3["_lin_pivs"],
                                      engine.point_to_extra_lin_eqs(4, lf2["z_dim"], lf2["P_proj"], tw2["f_act"]), tbl1, max_xl_rounds=25, verify_subst=False)

    ps_b1 = load_psets(inj_data["B1_e1_Z3_1_Z6_4"]["reference_plus_new"])
    sr_b1, chg_b1 = s60.inject_psets_into_s9(sr_leaf91, ps_b1, lib9, tbl1)
    print(f"\n  *** [B1_11 leaf91 + Astra 8 polys] chg={chg_b1} -> sig={ssig.state_sig(sr_b1)} ***", flush=True)

    tw_z2 = engine.extract_full_tower(sr_b1, tbl1, lib_fast, verify_zt=True)
    lf_z2 = next(l for l in reversed(tw_z2["levels"]) if l["q_mons"] and l["z_dim"])
    z2_roots = engine.enumerate_z_roots_c(lib_fast, lf_z2["z_dim"], lf_z2["q_mons"])
    print(f"  [B1_11 Z_2] z_dim={lf_z2['z_dim']}, roots={z2_roots}", flush=True)

    # Check all 3 roots of Z_2 and run 128-slice hyperbolic Z_14 on the one with q=22!
    best_r = None
    best_sr = None
    best_lf14 = None
    best_tw14 = None
    for r2 in z2_roots:
        eqs2 = engine.point_to_extra_lin_eqs(r2, lf_z2["z_dim"], lf_z2["P_proj"], tw_z2["f_act"])
        sr_r2 = s9.run_branch_cascade(lib9, sr_b1["_buf"], sr_b1["_quad_ids"], sr_b1["_cub_ids"], sr_b1["_lin_pivs"], eqs2, tbl1, max_xl_rounds=80, verify_subst=False)
        tw14 = engine.extract_full_tower(sr_r2, tbl1, lib_fast, verify_zt=True)
        lf14 = next((l for l in reversed(tw14["levels"]) if l["q_mons"] and l["z_dim"]), None)
        z14_info = f"Z_{lf14['z_dim']}(q={len(lf14['q_mons'])})" if lf14 else "NONE"
        print(f"    [Z_2 root={r2}] sig={ssig.state_sig(sr_r2)} | tower_leaf={z14_info}", flush=True)
        if lf14 and lf14["z_dim"] == 14 and len(lf14["q_mons"]) == 1:
            if best_r is None or ssig.state_sig(sr_r2)["quads"] > ssig.state_sig(best_sr)["quads"]:
                best_r, best_sr, best_lf14, best_tw14 = r2, sr_r2, lf14, tw14

    if best_sr is not None:
        print(f"\n  [Running 128-slice Hyperbolic Z_14 on B1_11 Z_2 root={best_r} ({ssig.state_sig(best_sr)})]", flush=True)
        q_mons_int = [sum(1 << v for v in mon) if isinstance(mon, (tuple, list, set, frozenset)) else int(mon) for mon in best_lf14["q_mons"][0]]
        slices = g60.symplectic_hyperbolic_slices_z14(q_mons_int, z_dim=14)
        g60._G_SR, g60._G_TBL, g60._G_LIB9, g60._G_LIBFAST = best_sr, tbl1, lib9, lib_fast
        g60._G_PPROJ, g60._G_FACT = best_lf14["P_proj"], best_tw14["f_act"]
        ts = time.perf_counter()
        ctx = mp.get_context("fork")
        with ctx.Pool(processes=4) as pool:
            results = pool.map(g60._worker_slice, slices)
        dt_s = round(time.perf_counter() - ts, 2)
        n_closed = sum(1 for r in results if r["closed"])
        surv = [r for r in results if not r["closed"]]
        out["B1_11_hyperbolic_128"] = {
            "z2_root": int(best_r), "closed": n_closed, "surv": len(surv), "sweep_s": dt_s,
            "dim_hist": dict(Counter(r["dim"] for r in surv)),
            "q_hist": dict(Counter(r["quads"] for r in surv)),
            "bt_hist": dict(Counter(r["bt"] for r in results)),
        }
        print(f"  *** [B1_11 Z_2 root={best_r} 128-SLICE ({dt_s}s)] closed={n_closed}/128, surv={len(surv)} | "
              f"dim={out['B1_11_hyperbolic_128']['dim_hist']} | q={out['B1_11_hyperbolic_128']['q_hist']} | "
              f"bt={out['B1_11_hyperbolic_128']['bt_hist']} ***", flush=True)

    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen65_astra_inject.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 65 DONE in {out['total_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
