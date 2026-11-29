#!/usr/bin/env python3
"""
SOLVE_B011_CLASS3_BETA_PILOT.py

Pure-Algebraic B0_11 (C5-free: c99=0, force_k=-1) Class III x Tipo-Beta Pilot
on e=5 (Class III-A) and e=22 (Class III-B) across all 5 beta groups (h8, h4, h5, h14, h15)
using Claude's pkg9_beta_classeIII_quad.zip expanded quadratic injections in b011_class3_beta_inj/.

Two parallel GitHub Actions jobs (--job):
  1. E5_BETA  : B0_11 e=5  (Class III-A) x {h8, h4, h5, h14, h15} (+6Q each)
  2. E22_BETA : B0_11 e=22 (Class III-B) x {h8, h4, h5 (+6Q), h14 (+29Q!), h15 (+35Q!)}

Each group runs:
  - 0-pivot-leak assertion against sr_base['_lin_pivs'],
  - Direct truth-table Zero-Trust check on points matching the group's spectral targets (0 violations),
  - Baseline (0xff, 0x55) = (128, 0) Poisson ideal + _quad.json injection into s9 -> XL -> AC180+D8-PQ72,
  - Exact post-injection W_ess MinRank (nW, low_bas_dim, k_fix, avg_dt) across 2 independent seeds + sheared anatomy!
"""

import argparse
import json
import random
import sys
import time
from pathlib import Path
import numpy as np

WORK_DIR = Path(__file__).resolve().parent
BETA_INJ_DIR = WORK_DIR / "b011_class3_beta_inj"
sys.path.insert(0, str(WORK_DIR))

import SOLVE_STEP60B_BLOCKB_BLOCKD_ALGEBRAIC_FEEDBACK as s60b
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_STEP63A_EXACT_AUTOCORR_PARSEVAL_MOD32_64 as s63a
import SOLVE_STEP64A_AC180_MAC3_FUSION as s64a
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig


BETA_GROUPS = [
    ("h8",  {0xFF: 128, 0x55: 0, 0x33: 0, 0x11:   0, 0x77:   0, 0x01:   0}),
    ("h4",  {0xFF: 128, 0x55: 0, 0x33: 0, 0x11:   0, 0x77:   0, 0x01:  16}),
    ("h5",  {0xFF: 128, 0x55: 0, 0x33: 0, 0x11:   0, 0x77:   0, 0x01: -16}),
    ("h14", {0xFF: 128, 0x55: 0, 0x33: 0, 0x11:  64, 0x77: -64, 0x01:   0}),
    ("h15", {0xFF: 128, 0x55: 0, 0x33: 0, 0x11: -64, 0x77:  64, 0x01:   0}),
]


def poly_json_to_pset(poly_list):
    ps = set()
    for mono in poly_list:
        m = 0
        for v in mono:
            m |= 1 << int(v)
        if m in ps:
            ps.remove(m)
        else:
            ps.add(m)
    return ps


def eval_pset_111(ps, x111):
    res = 0
    for m in ps:
        if (x111 & m) == m:
            res ^= 1
    return res


def load_beta_quad_psets(rep_e, grp_name, f_act_set):
    jp = BETA_INJ_DIR / f"inj_b011_e{rep_e}_beta_{grp_name}_quad.json"
    raw = json.loads(jp.read_text(encoding="utf-8"))[str(rep_e)]
    lin_list = raw.get("lin", [])
    poly_list = raw.get("polys", [])
    vars_used = {int(v) for vars_, _ in lin_list for v in vars_} | {int(v) for p in poly_list for m in p for v in m}
    leaked = sorted(vars_used - f_act_set)
    assert not leaked, f"PIVOT LEAK in {jp.name}: {leaked}"

    psets = []
    for vars_, c in lin_list:
        ps = {1 << int(v) for v in vars_}
        if int(c) & 1:
            ps.add(0)
        if ps:
            psets.append(ps)
    for p in poly_list:
        ps = poly_json_to_pset(p)
        if ps:
            psets.append(ps)
    return jp.name, psets, len(lin_list), len(poly_list), len(leaked)


def run_beta_pilot(rep_e, cls_label, libs):
    t0 = time.perf_counter()
    lib_diag, lib9, lib_cg, lib_sh, lib_ac, lib_d4, lib63 = libs

    env = spois.build_cell_root_sound("B0_11", libs)
    assert env["c99"] == 0 and env["force_k"] == -1, "Must be C5-free B0_11!"
    tbl = env["tbl"]

    sr_base = spois.fix_a14_fiber(env, rep_e, lib9)
    f_act_base = sorted(i for i in range(111) if i not in sr_base["_lin_pivs"])
    f_act_base_set = set(f_act_base)
    orig_b, basis_b, _, _ = s60c.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_base["_lin_pivs"], f_act_base)

    base_sig = ssig.state_sig(sr_base)
    base_wess = spois.measure_wess(f"B0_11_e{rep_e}_base", sr_base, lib9, lib_sh, tbl, rng_seed=18000 + rep_e)
    print(f"\n[B0_11 e={rep_e} ({cls_label}) BASELINE]: state={base_sig}, W_ess={base_wess}", flush=True)

    # Also compute (0xff, 0x55) = (128, 0) baseline (beta 2-coset Poisson ideal + AC180)
    pois_beta = spois.extract_poisson_joint_ideal(
        orig_b, basis_b, f_act_base, {(128, 0)}, max_deg=3, seed=18100 + rep_e
    )
    sr_beta2, _ = s60c.inject_psets_into_s9(sr_base, pois_beta["psets_le2"], lib9, tbl)
    if not sr_beta2["closed_unsat"] and pois_beta["psets_deg3"]:
        sr_beta2, _ = s60c.inject_psets_into_s9(sr_beta2, pois_beta["psets_deg3"], lib9, tbl)
    beta2_sig = ssig.state_sig(sr_beta2)
    beta2_wess = spois.measure_wess(f"B0_11_e{rep_e}_beta2coset", sr_beta2, lib9, lib_sh, tbl, rng_seed=18150 + rep_e) if not sr_beta2["closed_unsat"] else {"closed": True}
    print(f"  [B0_11 e={rep_e} BETA 2-COSET (ff,55)=(128,0)]: state={beta2_sig}, W_ess={beta2_wess}", flush=True)

    # Precompute truth-table slices for ZT verification across all 5 beta groups
    zs_zt = (0xFF, 0x55, 0x33, 0x11, 0x77, 0x01, 0x03)
    idx_map = {z: np.array([u | ((u ^ z) << 8) for u in range(256)], dtype=np.int32) for z in zs_zt}
    o_z = {z: orig_b[idx_map[z]] for z in zs_zt}
    b_z = {z: basis_b[:, idx_map[z]] for z in zs_zt}

    # Pre-sample 12,000 random points on sr_base and cache their (x111, W_z) for fast ZT across all 5 groups!
    rng_zt = random.Random(18200 + rep_e)
    N = len(f_act_base)
    zt_samples_by_grp = {g: [] for g, _ in BETA_GROUPS}
    # Also check digit-16 of z=0x03 on 64 unconditional random points
    uncond_03_pts = []
    for trial in range(12000):
        picks = [rng_zt.getrandbits(1) for _ in range(N)]
        x111 = 0
        for i, bit in enumerate(picks):
            if bit:
                x111 |= 1 << f_act_base[i]
        if trial < 64:
            c03 = o_z[0x03].copy()
            for i, bit in enumerate(picks):
                if bit:
                    c03 ^= b_z[0x03][i]
            w03 = 256 - 2 * int(c03.sum())
            uncond_03_pts.append((x111, (w03 >> 4) & 1))

        cff = o_z[0xFF].copy()
        for i, bit in enumerate(picks):
            if bit:
                cff ^= b_z[0xFF][i]
        if 256 - 2 * int(cff.sum()) != 128:
            continue
        c55 = o_z[0x55].copy()
        for i, bit in enumerate(picks):
            if bit:
                c55 ^= b_z[0x55][i]
        if 256 - 2 * int(c55.sum()) != 0:
            continue
        # Compute remaining cosets only on points hitting (W_ff, W_55) = (128, 0)!
        vals = {0xFF: 128, 0x55: 0}
        for z in (0x33, 0x11, 0x77, 0x01, 0x03):
            cz = o_z[z].copy()
            for i, bit in enumerate(picks):
                if bit:
                    cz ^= b_z[z][i]
            vals[z] = 256 - 2 * int(cz.sum())
        if ((vals[0x03] >> 4) & 1) != 0:
            continue
        for gname, tgts in BETA_GROUPS:
            if all(vals[z] == tgts[z] for z in (0x33, 0x11, 0x77, 0x01)):
                zt_samples_by_grp[gname].append(x111)

    out = {
        "cell": "B0_11",
        "c99": 0,
        "force_k": -1,
        "rep": rep_e,
        "class": cls_label,
        "baseline": base_sig,
        "baseline_wess": base_wess,
        "beta_2coset": beta2_sig,
        "beta_2coset_wess": beta2_wess,
        "groups": [],
    }

    for g_idx, (gname, tgts) in enumerate(BETA_GROUPS):
        tg = time.perf_counter()
        jname, psets_q, n_lin, n_poly, leaks = load_beta_quad_psets(rep_e, gname, f_act_base_set)

        # Direct Truth-Table Zero-Trust Check:
        # 1. Every point hitting the group's exact targets must satisfy ALL polynomials in psets_q!
        matched_pts = zt_samples_by_grp[gname]
        zt_viol = 0
        for x111 in matched_pts:
            if any(eval_pset_111(ps, x111) for ps in psets_q):
                zt_viol += 1
        assert zt_viol == 0, f"ZT FAIL on {jname}: {zt_viol}/{len(matched_pts)} violations!"
        # 2. Check if the last polynomial is z=0x03 digit-16 (exact match on 64 unconditional points!)
        dig03_match = sum(1 for x111, d16 in uncond_03_pts if eval_pset_111(psets_q[-1], x111) == d16)

        print(
            f"\n  [e={rep_e} {gname}] {jname}: +{n_lin}L +{n_poly}Q (0 pivot leaks) | "
            f"ZT target_matches={len(matched_pts)} (viol=0), last_poly_vs_dig16(0x03)={dig03_match}/64",
            flush=True,
        )

        # Inject psets_q + (ff,55) beta ideal into sr_base!
        sr_q, _ = s60c.inject_psets_into_s9(sr_base, psets_q + pois_beta["psets_le2"], lib9, tbl)
        if not sr_q["closed_unsat"] and pois_beta["psets_deg3"]:
            sr_q, _ = s60c.inject_psets_into_s9(sr_q, pois_beta["psets_deg3"], lib9, tbl)
        after_q_sig = ssig.state_sig(sr_q)
        print(f"    [e={rep_e} {gname} AFTER QUAD INJECT]: {after_q_sig}", flush=True)

        gres = {
            "group": gname,
            "file": jname,
            "targets": {hex(k): v for k, v in tgts.items()},
            "n_lin_in": n_lin,
            "n_quad_in": n_poly,
            "pivot_leaks": leaks,
            "zt_target_matches": len(matched_pts),
            "zt_violations": zt_viol,
            "last_poly_dig16_0x03_64pt": dig03_match,
            "after_quad_inject": after_q_sig,
        }

        if sr_q["closed_unsat"]:
            gres["verdict"] = "CLOSED_UNSAT_AT_QUAD_INJECT"
            gres["elapsed_s"] = round(time.perf_counter() - tg, 2)
            out["groups"].append(gres)
            continue

        # Run Step 63A (AC180 + AC4115 + D8-PQ72)
        f_act3 = sorted(i for i in range(111) if i not in sr_q["_lin_pivs"])
        orig_f3, basis_f3, _, _ = s60c.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_q["_lin_pivs"], f_act3)
        out_st = {}
        s63a.run_autocorr_and_parseval_suite(
            orig_f3, basis_f3, f_act3, sr_q,
            env["all_shifts_u16"], env["all_shifts_py"], env["d8_shifts"], env["struct_set"], env["struct_indices"],
            env["c8_idx_256"], env["z_reps_36"], env["z_reps_py"],
            lib_ac, lib_d4, lib9, tbl, env["coord_subs"],
            tag=f"e{rep_e}_{gname}", seed=18300 + rep_e * 10 + g_idx,
            vq_ctx=None, do_deg4_compare=False, out_states=out_st,
        )
        sr_ac = out_st.get("sub_ac", sr_q)
        gres["ac180_injected"] = len(out_st.get("injected_psets", []))
        gres["after_ac180"] = ssig.state_sig(sr_ac)
        print(f"    [e={rep_e} {gname} AFTER AC180]: {gres['after_ac180']}", flush=True)

        if sr_ac["closed_unsat"]:
            gres["verdict"] = "CLOSED_UNSAT_AFTER_AC180"
            gres["elapsed_s"] = round(time.perf_counter() - tg, 2)
            out["groups"].append(gres)
            continue

        # Optional MAC_D3 if N <= 78
        if (111 - len(sr_ac["_lin_pivs"])) <= 78:
            mac_status, mac_trace = s64a.run_mac_on_substate(
                sr_ac, tbl, lib9, lib63, max_outer=4, max_ir=6, do_d4=False, tag=f"e{rep_e}_{gname}"
            )
            gres["mac_d3"] = {"status": mac_status, "trace": mac_trace}

        # Measure W_ess MinRank across 2 independent seeds
        wess_s1 = spois.measure_wess(f"e{rep_e}_{gname}_s1", sr_ac, lib9, lib_sh, tbl, rng_seed=18400 + rep_e * 10 + g_idx)
        wess_s2 = spois.measure_wess(f"e{rep_e}_{gname}_s2", sr_ac, lib9, lib_sh, tbl, rng_seed=18500 + rep_e * 10 + g_idx)
        gres["after_wess_s1"] = wess_s1
        gres["after_wess_s2"] = wess_s2
        print(f"    [e={rep_e} {gname} W_ess s1]: {wess_s1}", flush=True)
        print(f"    [e={rep_e} {gname} W_ess s2]: {wess_s2}", flush=True)

        # Sheared anatomy
        blk = s60b.extract_full_blocks(0, sr_ac, [], lib9, lib_sh, tbl, rng_seed=18600 + g_idx)
        if not blk.get("closed_unsat"):
            gres["sheared_summary"] = {
                "nW": blk["nW"],
                "nT": blk["nT"],
                "nRF": blk["nRF"],
                "n_q": blk["n_q"],
                "n_pure_w_quads": len(blk["pure_w_quads"]),
                "core_shape": list(blk["M0_c"].shape),
            }

        gres["verdict"] = "OPEN"
        gres["elapsed_s"] = round(time.perf_counter() - tg, 2)
        out["groups"].append(gres)

    out["elapsed_s"] = round(time.perf_counter() - t0, 2)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", choices=["E5_BETA", "E22_BETA"], required=True)
    ap.add_argument("--out-json", type=str, default="b011_class3_beta_pilot_out.json")
    args = ap.parse_args()

    libs = spois.compile_c_libs()
    if args.job == "E5_BETA":
        res = run_beta_pilot(5, "III-A", libs)
    else:
        res = run_beta_pilot(22, "III-B", libs)

    Path(args.out_json).write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(f"\n=== WRITTEN TO {args.out_json} ===", flush=True)


if __name__ == "__main__":
    main()
