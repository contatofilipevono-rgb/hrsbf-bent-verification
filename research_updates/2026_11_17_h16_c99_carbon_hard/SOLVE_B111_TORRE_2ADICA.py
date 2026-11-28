#!/usr/bin/env python3
"""
SOLVE_B111_TORRE_2ADICA.py

Pure-Algebraic Digit-16 Quadratic Injection (pkg6_b111_torre_2adica.zip) on top of our
full pkg5 + CG(389) + Q4 + Cyc + AC180 + XL + W_ess cascade for B1_11 (c99=1, force_k=1, e=1).

Three parallel GitHub Actions jobs (--job):
  1. S11_DIG16 : B1_11 e=1 S11_E0_0 (pkg5 baseline: dim=100, quads=28, cubs=673, k_fix=22)
                 + inj_b111_e1_s11_e0+0_digito.json (z=0x03, const=0)
                 + control check with inj_b111_e1_digito_universal.json.
  2. S01_DIG16 : B1_11 e=1 S01_E0_0 (pkg5 baseline: dim=100, quads=25, cubs=481, k_fix=24)
                 + inj_b111_e1_s01_e0+0_digito.json (z=0x03, const=0).
  3. S00_DIG16 : B1_11 e=1 S00_E0_0 (pkg5 baseline: dim=100, quads=23, cubs=399, k_fix=26)
                 + BOTH exhaustive subclasses:
                   - h0 (16 orbits, z=0x03, const=1): inj_b111_e1_s00_e0+0_digito_h0.json
                   - h1 ( 4 orbits, z=0x03, const=0): inj_b111_e1_s00_e0+0_digito_h1.json.

Every injection undergoes:
  - 0-pivot-leak assertion against sr_base['_lin_pivs'],
  - 64-point direct truth-table Zero-Trust check: eval(p, x) ^ ((W_h(0x03)(x) >> 4) & 1) == expected_const (0 mismatches),
  - s9 XL cascade + Step 63A (AC180 + AC4115 + D8-PQ72) + W_ess MinRank (2 independent seeds) + sheared (nW, nT, nRF, pure_w_quads).
"""

import argparse
import json
import random
import sys
import time
from pathlib import Path
import numpy as np

WORK_DIR = Path(__file__).resolve().parent
TORRE_INJ_DIR = WORK_DIR / "b111_torre_inj"
sys.path.insert(0, str(WORK_DIR))

import SOLVE_STEP60B_BLOCKB_BLOCKD_ALGEBRAIC_FEEDBACK as s60b
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_STEP63A_EXACT_AUTOCORR_PARSEVAL_MOD32_64 as s63a
import SOLVE_STEP64A_AC180_MAC3_FUSION as s64a
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig


JOB_CONFIGS = {
    "S11_DIG16": {
        "sig_job": "S11_E0_0",
        "branches": [
            {"tag": "s11_e0+0", "dig_json": "inj_b111_e1_s11_e0+0_digito.json", "z": 0x03, "expected_const": 0},
        ],
        "run_univ_control": True,
    },
    "S01_DIG16": {
        "sig_job": "S01_E0_0",
        "branches": [
            {"tag": "s01_e0+0", "dig_json": "inj_b111_e1_s01_e0+0_digito.json", "z": 0x03, "expected_const": 0},
        ],
        "run_univ_control": False,
    },
    "S00_DIG16": {
        "sig_job": "S00_E0_0",
        "branches": [
            {"tag": "s00_e0+0_h0", "dig_json": "inj_b111_e1_s00_e0+0_digito_h0.json", "z": 0x03, "expected_const": 1},
            {"tag": "s00_e0+0_h1", "dig_json": "inj_b111_e1_s00_e0+0_digito_h1.json", "z": 0x03, "expected_const": 0},
        ],
        "run_univ_control": False,
    },
}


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


def load_digito_psets(json_path, f_act_set):
    raw = json.loads(Path(json_path).read_text(encoding="utf-8"))["1"]
    lin_list = raw.get("lin", [])
    poly_list = raw.get("polys", [])
    vars_used = {int(v) for vars_, _ in lin_list for v in vars_} | {int(v) for p in poly_list for m in p for v in m}
    leaked = sorted(vars_used - f_act_set)
    assert not leaked, f"PIVOT LEAK in {json_path}: {leaked}"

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
    return psets, len(vars_used), len(leaked)


def build_pkg5_sig_post_ac180(sig_job_name, env, libs, lib_exp):
    """
    Reconstruct the exact pkg5 + C/OpenMP Q5/e0 cubics + AC180 state for S11_E0_0, S01_E0_0, or S00_E0_0.
    """
    lib_diag, lib9, lib_cg, lib_sh, lib_ac, lib_d4, lib63 = libs
    tbl = env["tbl"]
    sr_base = spois.fix_a14_fiber(env, 1, lib9)

    spec = ssig.JOB_SPECS[sig_job_name]
    base_data = json.loads((ssig.SIG_INJ_DIR / spec["base_json"]).read_text(encoding="utf-8"))["1"]
    comp_data = json.loads((ssig.SIG_INJ_DIR / spec["comp_json"]).read_text(encoding="utf-8"))

    psets_lin = []
    for vars_, c in base_data.get("lin", []):
        ps = {1 << int(v) for v in vars_}
        if int(c) & 1:
            ps.add(0)
        if ps:
            psets_lin.append(ps)
    psets_deg2 = [poly_json_to_pset(p) for p in base_data.get("polys", [])]
    psets_deg2 = [ps for ps in psets_deg2 if ps]

    sr_p2, _ = s60c.inject_psets_into_s9(sr_base, psets_lin + psets_deg2, lib9, tbl)
    rows_q5, n_q5, _ = ssig.expand_compact_block_to_c_rows(
        comp_data["Q5"]["formas"], comp_data["Q5"]["cubicas"], sr_p2["_lin_pivs"], lib_exp, lib9, tbl, zt_seed=16001
    )
    sr_p3 = ssig.inject_raw_c_rows_into_s9(sr_p2, rows_q5, n_q5, lib9, tbl)

    if comp_data["e0"]["cubicas"] and not sr_p3["closed_unsat"]:
        rows_e0, n_e0, _ = ssig.expand_compact_block_to_c_rows(
            comp_data["e0"]["formas"], comp_data["e0"]["cubicas"], sr_p3["_lin_pivs"], lib_exp, lib9, tbl, zt_seed=16002
        )
        sr_p3 = ssig.inject_raw_c_rows_into_s9(sr_p3, rows_e0, n_e0, lib9, tbl)

    if sr_p3["closed_unsat"]:
        return sr_base, sr_p3

    f_act3 = sorted(i for i in range(111) if i not in sr_p3["_lin_pivs"])
    orig_f3, basis_f3, _, _ = s60c.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_p3["_lin_pivs"], f_act3)
    out_st = {}
    s63a.run_autocorr_and_parseval_suite(
        orig_f3, basis_f3, f_act3, sr_p3,
        env["all_shifts_u16"], env["all_shifts_py"], env["d8_shifts"], env["struct_set"], env["struct_indices"],
        env["c8_idx_256"], env["z_reps_36"], env["z_reps_py"],
        lib_ac, lib_d4, lib9, tbl, env["coord_subs"],
        tag=f"{sig_job_name}_PKG5_BASE", seed=16050,
        vq_ctx=None, do_deg4_compare=False, out_states=out_st,
    )
    return sr_base, out_st.get("sub_ac", sr_p3)


def run_job(job_name, libs, lib_exp):
    t0 = time.perf_counter()
    cfg = JOB_CONFIGS[job_name]
    sig_job = cfg["sig_job"]
    lib_diag, lib9, lib_cg, lib_sh, lib_ac, lib_d4, lib63 = libs
    env = spois.build_cell_root_sound("B1_11", libs)
    tbl = env["tbl"]

    sr_base, sr_pkg5 = build_pkg5_sig_post_ac180(sig_job, env, libs, lib_exp)
    f_act_base = sorted(i for i in range(111) if i not in sr_base["_lin_pivs"])
    f_act_base_set = set(f_act_base)
    orig_b, basis_b, _, _ = s60c.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_base["_lin_pivs"], f_act_base)

    # Load universal digit-16 quad (0 pivot leaks)
    ps_univ, _, leaks_univ = load_digito_psets(TORRE_INJ_DIR / "inj_b111_e1_digito_universal.json", f_act_base_set)

    # Baseline pkg5 W_ess before digit-16
    pkg5_sig = ssig.state_sig(sr_pkg5)
    wess_before = spois.measure_wess(f"{sig_job}_before_dig16", sr_pkg5, lib9, lib_sh, tbl, rng_seed=16200)
    print(f"\n[{job_name} BEFORE DIG16 ({sig_job})]: state={pkg5_sig}, W_ess={wess_before}", flush=True)

    out = {
        "job": job_name,
        "cell": "B1_11",
        "rep": 1,
        "sig_job": sig_job,
        "pkg5_before_dig16": pkg5_sig,
        "pkg5_before_wess": wess_before,
        "branches": [],
    }

    if cfg["run_univ_control"]:
        sr_ctrl_base, _ = s60c.inject_psets_into_s9(sr_base, ps_univ, lib9, tbl)
        sr_ctrl_pkg5, _ = s60c.inject_psets_into_s9(sr_pkg5, ps_univ, lib9, tbl)
        out["control_universal_dig16"] = {
            "univ_mons": len(ps_univ[0]),
            "pivot_leaks": leaks_univ,
            "pure_e1_base": ssig.state_sig(sr_base),
            "pure_e1_plus_univ": ssig.state_sig(sr_ctrl_base),
            "pkg5_plus_univ_only": ssig.state_sig(sr_ctrl_pkg5),
        }
        print(f"  [CONTROL UNIV DIG16]: {out['control_universal_dig16']}", flush=True)

    for br_idx, br in enumerate(cfg["branches"]):
        t_br = time.perf_counter()
        tag = br["tag"]
        z_coset = br["z"]
        exp_c = br["expected_const"]
        ps_dig, n_vars, leaks = load_digito_psets(TORRE_INJ_DIR / br["dig_json"], f_act_base_set)

        # Direct Truth-Table Zero-Trust Check on 64 random e=1 fiber points:
        # Verify eval(ps_dig[0], x) ^ ((W_h(z_coset)(x) >> 4) & 1) == exp_c!
        idx_z = np.array([u | ((u ^ z_coset) << 8) for u in range(256)], dtype=np.int32)
        o_z = orig_b[idx_z]
        b_z = basis_b[:, idx_z]
        rng = random.Random(16100 + br_idx * 17)
        n_zt = 64
        zt_mis = 0
        for _ in range(n_zt):
            x111 = 0
            cz = o_z.copy()
            for i, v in enumerate(f_act_base):
                if rng.getrandbits(1):
                    x111 |= 1 << v
                    cz ^= b_z[i]
            w_z = 256 - 2 * int(cz.sum())
            dig16_tt = (w_z >> 4) & 1
            dig16_poly = eval_pset_111(ps_dig[0], x111)
            if (dig16_poly ^ dig16_tt) != exp_c:
                zt_mis += 1
        assert zt_mis == 0, f"ZT FAIL on {br['dig_json']}: {zt_mis}/{n_zt} mismatches!"
        print(
            f"  [ZT PASSED {tag}] {br['dig_json']} (z={hex(z_coset)}, const={exp_c}, {len(ps_dig[0])} mons, "
            f"0 pivot leaks): {n_zt}/{n_zt} exact TT matches!",
            flush=True,
        )

        # Inject digit-16 quad (+ universal quad) on top of sr_pkg5
        sr_d16, _ = s60c.inject_psets_into_s9(sr_pkg5, ps_dig + ps_univ, lib9, tbl)
        after_d16_sig = ssig.state_sig(sr_d16)
        print(f"  [{tag} AFTER DIG16 INJECT]: {after_d16_sig}", flush=True)

        br_res = {
            "tag": tag,
            "dig_json": br["dig_json"],
            "z": hex(z_coset),
            "expected_const": exp_c,
            "mons": len(ps_dig[0]),
            "pivot_leaks": leaks,
            "zt_tt_points": n_zt,
            "zt_tt_mismatches": zt_mis,
            "after_dig16": after_d16_sig,
        }

        if sr_d16["closed_unsat"]:
            br_res["verdict"] = "CLOSED_UNSAT_AT_DIG16"
            br_res["elapsed_s"] = round(time.perf_counter() - t_br, 2)
            out["branches"].append(br_res)
            continue

        # Re-run Step 63A (AC180 + AC4115 + D8-PQ72)
        f_act4 = sorted(i for i in range(111) if i not in sr_d16["_lin_pivs"])
        orig_f4, basis_f4, _, _ = s60c.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_d16["_lin_pivs"], f_act4)
        out_st2 = {}
        s63a.run_autocorr_and_parseval_suite(
            orig_f4, basis_f4, f_act4, sr_d16,
            env["all_shifts_u16"], env["all_shifts_py"], env["d8_shifts"], env["struct_set"], env["struct_indices"],
            env["c8_idx_256"], env["z_reps_36"], env["z_reps_py"],
            lib_ac, lib_d4, lib9, tbl, env["coord_subs"],
            tag=f"{tag}_AC2", seed=16250 + br_idx,
            vq_ctx=None, do_deg4_compare=False, out_states=out_st2,
        )
        sr_ac = out_st2.get("sub_ac", sr_d16)
        br_res["ac180_2_injected"] = len(out_st2.get("injected_psets", []))
        br_res["after_dig16_ac180"] = ssig.state_sig(sr_ac)
        print(f"  [{tag} AFTER DIG16 + AC180]: {br_res['after_dig16_ac180']}", flush=True)

        if sr_ac["closed_unsat"]:
            br_res["verdict"] = "CLOSED_UNSAT_AFTER_DIG16_AC180"
            br_res["elapsed_s"] = round(time.perf_counter() - t_br, 2)
            out["branches"].append(br_res)
            continue

        # Optional MAC_D3 if N <= 78
        if (111 - len(sr_ac["_lin_pivs"])) <= 78:
            mac_status, mac_trace = s64a.run_mac_on_substate(
                sr_ac, tbl, lib9, lib63, max_outer=4, max_ir=6, do_d4=False, tag=tag
            )
            br_res["mac_d3"] = {"status": mac_status, "trace": mac_trace}

        # Measure W_ess MinRank across 2 independent seeds
        wess_s1 = spois.measure_wess(f"{tag}_wess_s1", sr_ac, lib9, lib_sh, tbl, rng_seed=16300 + br_idx * 10)
        wess_s2 = spois.measure_wess(f"{tag}_wess_s2", sr_ac, lib9, lib_sh, tbl, rng_seed=16301 + br_idx * 10)
        br_res["after_dig16_wess_s1"] = wess_s1
        br_res["after_dig16_wess_s2"] = wess_s2
        print(f"  [{tag} AFTER W_ess s1]: {wess_s1}", flush=True)
        print(f"  [{tag} AFTER W_ess s2]: {wess_s2}", flush=True)

        # Sheared summary (nW, nT, nRF, n_pure_w_quads, core_shape)
        blk = s60b.extract_full_blocks(0, sr_ac, [], lib9, lib_sh, tbl, rng_seed=16350 + br_idx)
        if not blk.get("closed_unsat"):
            br_res["sheared_summary"] = {
                "nW": blk["nW"],
                "nT": blk["nT"],
                "nRF": blk["nRF"],
                "n_q": blk["n_q"],
                "n_pure_w_quads": len(blk["pure_w_quads"]),
                "n_P0_drf0": len(blk["P0_psets"]),
                "n_M1_strict": len(blk["M1_strict_psets"]),
                "K_R_dim": int(blk["K_R"].shape[0]),
                "core_shape": list(blk["M0_c"].shape),
            }
            print(f"  [{tag} SHEARED]: {br_res['sheared_summary']}", flush=True)

        br_res["verdict"] = "OPEN"
        br_res["elapsed_s"] = round(time.perf_counter() - t_br, 2)
        out["branches"].append(br_res)

    out["elapsed_s"] = round(time.perf_counter() - t0, 2)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--job",
        choices=list(JOB_CONFIGS.keys()),
        required=True,
    )
    ap.add_argument("--out-json", type=str, default="b111_torre_2adica_out.json")
    args = ap.parse_args()

    libs = spois.compile_c_libs()
    lib_exp = ssig.compile_compact_expander()
    res = run_job(args.job, libs, lib_exp)
    Path(args.out_json).write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(f"\n=== WRITTEN TO {args.out_json} ===", flush=True)


if __name__ == "__main__":
    main()
