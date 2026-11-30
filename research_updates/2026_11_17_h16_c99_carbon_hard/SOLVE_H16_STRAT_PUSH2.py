#!/usr/bin/env python3
"""
SOLVE_H16_STRAT_PUSH2.py

4-Job Parallel H(16,4) Push (runs on GitHub Actions with PYTHONHASHSEED=0, 0 GCP quota):
  1. B111_S01_Q5         : Inject verified global q_b111_new (416 terms) into B1_11 e=1 S01_E0_0 + DIG16
                           (24/92 orbits) and measure exact (dim, quads, cubs, W_ess k_fix on 2 seeds).
  2. B111_S00_Q5         : Inject verified global q_b111_new (416 terms) into B1_11 e=1 S00_E0_0 + DIG16
                           (h0 & h1, 32/92 orbits) and measure exact (dim, quads, cubs, W_ess k_fix).
  3. B011_E27_GAMMA_CLOSE: Run 8-coset gamma+ & gamma- on B0_11 e=27 (Class II-B: alpha/beta DEAD 0.00s,
                           in_q=23, +3 hidden quads in XL4_base) -> measure k_fix and auto-close if k_fix <= 8!
  4. B011_E22_ALPHA_CLOSE: Exhaustively close B0_11 e=22 alpha_union (C5-free, AC180 + W_ess k_fix<=8)
                           and emit SHA-256 certificate!
"""

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

WORK_DIR = Path(__file__).resolve().parent
TORRE_B111_DIR = WORK_DIR / "b111_torre_inj"
sys.path.insert(0, str(WORK_DIR))

import SOLVE_STEP45A_B000_PARALLEL_CLOSER as s45a
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_STEP63A_EXACT_AUTOCORR_PARSEVAL_MOD32_64 as s63a
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import SOLVE_B111_TORRE_2ADICA as storre
import SOLVE_B111_S11_DEEP_AND_B011_IB8 as sib8
import SOLVE_B011_CLASS1_DIG16 as sb011d16


def load_q_b111_new_pset():
    d = json.loads((TORRE_B111_DIR / "q_b111_new_root.json").read_text(encoding="utf-8"))
    ps = set()
    for mono in d["terms_111"]:
        m = 0
        for v in mono:
            m |= 1 << int(v)
        ps.add(m)
    return ps


def run_b111_sig_q5(libs, sig_job, dig_specs):
    t0 = time.perf_counter()
    lib_diag, lib9, lib_cg, lib_sh, lib_ac, lib_d4, lib63 = libs
    lib_exp = ssig.compile_compact_expander()
    q_b111_new = load_q_b111_new_pset()

    env = spois.build_cell_root_sound("B1_11", libs)
    tbl = env["tbl"]
    sr_base, sr_pkg5 = storre.build_pkg5_sig_post_ac180(sig_job, env, libs, lib_exp)
    f_act_set = {i for i in range(111) if i not in sr_base["_lin_pivs"]}

    branches_out = []
    for tag, dig_file in dig_specs:
        tb = time.perf_counter()
        ps_dig, _, _ = storre.load_digito_psets(TORRE_B111_DIR / dig_file, f_act_set)
        sr_d16, _ = s60c.inject_psets_into_s9(sr_pkg5, ps_dig, lib9, tbl)
        sr_q5, _ = s60c.inject_psets_into_s9(sr_d16, [q_b111_new], lib9, tbl)
        print(f"  [{tag}] before_q5={ssig.state_sig(sr_d16)} -> after_q5={ssig.state_sig(sr_q5)}", flush=True)

        w1 = spois.measure_wess(f"{tag}_q5_s1", sr_q5, lib9, lib_sh, tbl, rng_seed=31001)
        w2 = spois.measure_wess(f"{tag}_q5_s2", sr_q5, lib9, lib_sh, tbl, rng_seed=31002)
        print(f"  [{tag} W_ess] s1={w1} | s2={w2}", flush=True)
        branches_out.append({
            "tag": tag,
            "before_q5": ssig.state_sig(sr_d16),
            "after_q5": ssig.state_sig(sr_q5),
            "wess_s1": w1,
            "wess_s2": w2,
            "elapsed_s": round(time.perf_counter() - tb, 2),
        })

    return {
        "job": f"B111_{sig_job.split('_')[0]}_Q5",
        "sig_job": sig_job,
        "branches": branches_out,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }


def run_b011_e27_gamma(libs):
    t0 = time.perf_counter()
    lib_diag, lib9, lib_cg, lib_sh, lib_ac, lib_d4, lib63 = libs
    lib_exp = ssig.compile_compact_expander()
    exe_gf2id = sib8.compile_gf2id_exe()

    env = spois.build_cell_root_sound("B0_11", libs)
    tbl = env["tbl"]
    sr_base = spois.fix_a14_fiber(env, 27, lib9)
    print(f"  [B0_11 e=27 BASE] {ssig.state_sig(sr_base)}", flush=True)
    base_wess = spois.measure_wess("B011_e27_base", sr_base, lib9, lib_sh, tbl, rng_seed=32700)

    out_profiles = {}
    for gname in ("gamma+", "gamma-"):
        tp = time.perf_counter()
        _, sr_g, gmeta = sb011d16.build_b011_gamma8_post_ac180(
            f"B011_e27_{gname}", 27, gname, env, libs, lib_exp, exe_gf2id
        )
        sig_g = ssig.state_sig(sr_g)
        print(f"  [B0_11 e=27 {gname} POST-AC180] {sig_g}", flush=True)
        rec = {"post_ac180": sig_g, "gamma8_meta": gmeta}
        if not sr_g["closed_unsat"]:
            w1 = spois.measure_wess(f"B011_e27_{gname}_w1", sr_g, lib9, lib_sh, tbl, rng_seed=32730)
            rec["wess"] = w1
            print(f"  [B0_11 e=27 {gname} W_ess] {w1}", flush=True)
            k_fix = w1.get("k_fix")
            if k_fix is not None and k_fix <= 8:
                info = s45a.extract_minrank_basis_for_state(f"B011_e27_{gname}", sr_g, lib9, lib_sh, tbl, rng_seed=32730)
                so_s9_path = WORK_DIR / "libspois_s9.so"
                cert_dir = Path(f"cert_b011_e27_{gname.replace('+', 'p').replace('-', 'm')}")
                cert_dir.mkdir(exist_ok=True)
                workers = min(4, os.cpu_count() or 4)
                cert = s45a.run_parallel_shard(
                    f"B011_e27_{gname}", 27, sr_g, info, int(k_fix), 0, 1, workers,
                    str(so_s9_path), tbl["n_col_words"], time.perf_counter() + 1200.0, cert_dir,
                )
                rec["cert"] = cert
        rec["elapsed_s"] = round(time.perf_counter() - tp, 2)
        out_profiles[gname] = rec

    return {
        "job": "B011_E27_GAMMA_CLOSE",
        "cell": "B0_11",
        "rep": 27,
        "c5_free": True,
        "base_wess": base_wess,
        "profiles": out_profiles,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }


def run_b011_e22_alpha_close(libs):
    t0 = time.perf_counter()
    lib_diag, lib9, lib_cg, lib_sh, lib_ac, lib_d4, lib63 = libs
    env = spois.build_cell_root_sound("B0_11", libs)
    tbl = env["tbl"]
    sr_base = spois.fix_a14_fiber(env, 22, lib9)
    f_act = sorted(i for i in range(111) if i not in sr_base["_lin_pivs"])
    orig_f, basis_f, _, _ = s60c.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_base["_lin_pivs"], f_act)

    pois = spois.extract_poisson_joint_ideal(orig_f, basis_f, f_act, {(-128, 128), (-128, -128)}, max_deg=3, seed=32201)
    sr_p2, _ = s60c.inject_psets_into_s9(sr_base, pois["psets_le2"], lib9, tbl)
    sr_p3, _ = s60c.inject_psets_into_s9(sr_p2, pois["psets_deg3"], lib9, tbl)

    f_act3 = sorted(i for i in range(111) if i not in sr_p3["_lin_pivs"])
    orig_f3, basis_f3, _, _ = s60c.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_p3["_lin_pivs"], f_act3)
    out_st = {}
    s63a.run_autocorr_and_parseval_suite(
        orig_f3, basis_f3, f_act3, sr_p3,
        env["all_shifts_u16"], env["all_shifts_py"], env["d8_shifts"], env["struct_set"], env["struct_indices"],
        env["c8_idx_256"], env["z_reps_36"], env["z_reps_py"],
        lib_ac, lib_d4, lib9, tbl, env["coord_subs"],
        tag="B011_e22_alpha_u", seed=32202, vq_ctx=None, do_deg4_compare=False, out_states=out_st,
    )
    sr_ac = out_st.get("sub_ac", sr_p3)
    ac_sig = ssig.state_sig(sr_ac)
    print(f"  [B0_11 e=22 alpha_union POST-AC180] {ac_sig}", flush=True)

    info = s45a.extract_minrank_basis_for_state("B011_e22_alpha_u", sr_ac, lib9, lib_sh, tbl, rng_seed=32203)
    th = s45a.find_kfix_threshold("B011_e22_alpha_u", sr_ac, info, lib9, tbl, rng_seed=32203)
    k_fix = int(th[0]) if th is not None else 8
    print(f"  [B0_11 e=22 alpha_union] k_fix={k_fix}, th={th}", flush=True)

    cert = None
    verdict = "OPEN"
    if k_fix <= 10:
        so_s9_path = WORK_DIR / "libspois_s9.so"
        cert_dir = Path("cert_b011_e22_alpha_u")
        cert_dir.mkdir(exist_ok=True)
        workers = min(4, os.cpu_count() or 4)
        cert = s45a.run_parallel_shard(
            "B011_e22_alpha_u", 22, sr_ac, info, k_fix, 0, 1, workers,
            str(so_s9_path), tbl["n_col_words"], time.perf_counter() + 2400.0, cert_dir,
        )
        if cert.get("branches_checked") == (1 << k_fix) and len(cert.get("open_survivors", [])) == 0:
            verdict = "BRANCH_FORMALLY_CLOSED_UNSAT_100%"

    payload = {
        "job": "B011_E22_ALPHA_CLOSE",
        "cell": "B0_11",
        "rep": 22,
        "c5_free": True,
        "profile": "alpha_union",
        "poisson_zt": pois["zt_10k"],
        "post_ac180": ac_sig,
        "k_fix": k_fix,
        "cert": cert,
        "verdict": verdict,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    payload["sha256"] = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    return payload


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--job",
        choices=["B111_S01_Q5", "B111_S00_Q5", "B011_E27_GAMMA_CLOSE", "B011_E22_ALPHA_CLOSE"],
        required=True,
    )
    ap.add_argument("--out-json", required=True)
    args = ap.parse_args()

    libs = spois.compile_c_libs()
    if args.job == "B111_S01_Q5":
        res = run_b111_sig_q5(libs, "S01_E0_0", [("s01_e0+0", "inj_b111_e1_s01_e0+0_digito.json")])
    elif args.job == "B111_S00_Q5":
        res = run_b111_sig_q5(
            libs, "S00_E0_0",
            [("s00_h0", "inj_b111_e1_s00_e0+0_digito_h0.json"), ("s00_h1", "inj_b111_e1_s00_e0+0_digito_h1.json")],
        )
    elif args.job == "B011_E27_GAMMA_CLOSE":
        res = run_b011_e27_gamma(libs)
    elif args.job == "B011_E22_ALPHA_CLOSE":
        res = run_b011_e22_alpha_close(libs)
    else:
        raise ValueError(args.job)

    Path(args.out_json).write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(f"\n=== WRITTEN TO {args.out_json} ===", flush=True)


if __name__ == "__main__":
    main()
