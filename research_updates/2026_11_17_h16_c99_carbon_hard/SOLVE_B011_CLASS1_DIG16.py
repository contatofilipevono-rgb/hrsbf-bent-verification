#!/usr/bin/env python3
"""
SOLVE_B011_CLASS1_DIG16.py

Pure-Algebraic 8-Coset Tipo-Gamma + Digit-16 (z=0x03, c=1) Quadratic Injection
on B0_11 (C5-free: c99=0, force_k=-1) Class I-B (e=3) and Class I-A (e=1).

Four parallel GitHub Actions jobs (--job):
  1. E3_GP_DIG16 : B0_11 e=3 (Class I-B) x gamma+ (8-coset + AC180) + inj_b011_e3_digito16_gamma+.json
  2. E3_GM_DIG16 : B0_11 e=3 (Class I-B) x gamma- (8-coset + AC180) + inj_b011_e3_digito16_gamma-.json
  3. E1_GP_DIG16 : B0_11 e=1 (Class I-A) x gamma+ (8-coset + AC180) + inj_b011_e1_digito16_gamma+.json
  4. E1_GM_DIG16 : B0_11 e=1 (Class I-A) x gamma- (8-coset + AC180) + inj_b011_e1_digito16_gamma-.json

Every job performs:
  - 0-pivot-leak assertion against sr_base['_lin_pivs'],
  - 64-point direct truth-table Zero-Trust check: eval(p_dig16, x) ^ ((W_h(0x03)(x) >> 4) & 1) == 1 (0 mismatches),
  - Full 8-coset gamma± ideal extraction (embedded gf2id.c + C/OpenMP factored cubic expander) + AC180,
  - Before-digit-16 W_ess MinRank measurement,
  - Digit-16 injection -> s9 XL + AC180 -> After-digit-16 W_ess MinRank (2 independent seeds) + sheared anatomy!
"""

import argparse
import json
import random
import sys
import time
from pathlib import Path
import numpy as np

WORK_DIR = Path(__file__).resolve().parent
B011_TORRE_DIR = WORK_DIR / "b011_torre_inj"
sys.path.insert(0, str(WORK_DIR))

import SOLVE_STEP60B_BLOCKB_BLOCKD_ALGEBRAIC_FEEDBACK as s60b
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_STEP63A_EXACT_AUTOCORR_PARSEVAL_MOD32_64 as s63a
import SOLVE_STEP64A_AC180_MAC3_FUSION as s64a
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import SOLVE_B111_S11_DEEP_AND_B011_IB8 as sib8


JOB_SPECS = {
    "E3_GP_DIG16": {
        "rep_e": 3,
        "cls": "I-B",
        "gname": "gamma+",
        "dig_json": "inj_b011_e3_digito16_gamma+.json",
        "univ_json": "inj_b011_e3_digito16_universal.json",
        "z": 0x03,
        "expected_const": 1,
    },
    "E3_GM_DIG16": {
        "rep_e": 3,
        "cls": "I-B",
        "gname": "gamma-",
        "dig_json": "inj_b011_e3_digito16_gamma-.json",
        "univ_json": "inj_b011_e3_digito16_universal.json",
        "z": 0x03,
        "expected_const": 1,
    },
    "E1_GP_DIG16": {
        "rep_e": 1,
        "cls": "I-A",
        "gname": "gamma+",
        "dig_json": "inj_b011_e1_digito16_gamma+.json",
        "univ_json": "inj_b011_e1_digito16_universal.json",
        "z": 0x03,
        "expected_const": 1,
    },
    "E1_GM_DIG16": {
        "rep_e": 1,
        "cls": "I-A",
        "gname": "gamma-",
        "dig_json": "inj_b011_e1_digito16_gamma-.json",
        "univ_json": "inj_b011_e1_digito16_universal.json",
        "z": 0x03,
        "expected_const": 1,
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


def load_b011_digito_psets(json_path, rep_e, f_act_set):
    raw = json.loads(Path(json_path).read_text(encoding="utf-8"))[str(rep_e)]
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


def build_b011_gamma8_post_ac180(job_name, rep_e, gname, env, libs, lib_exp, exe_gf2id):
    """
    Build B0_11 (C5-free) fiber e=rep_e + full 8-coset gamma± generator injection + AC180.
    Returns (sr_base, sr_gamma8_ac, meta_dict).
    """
    lib_diag, lib9, lib_cg, lib_sh, lib_ac, lib_d4, lib63 = libs
    tbl = env["tbl"]
    T = sib8.GAMMA_8COSET_TARGETS[gname]

    sr_base = spois.fix_a14_fiber(env, rep_e, lib9)
    f_act = sorted(i for i in range(111) if i not in sr_base["_lin_pivs"])
    orig_f, basis_f, _, _ = s60c.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_base["_lin_pivs"], f_act)

    # 1. 2-coset (0xff, 0x55) = (0, 64) exact degree<=3 ideal
    pois_ff55 = spois.extract_poisson_joint_ideal(
        orig_f, basis_f, f_act, {(0, 64)}, max_deg=3, seed=17100 + rep_e * 10 + (1 if gname == "gamma+" else 2)
    )

    # 2. WHT coset projections on sr_base
    zs_extract = [0x55, 0x33, 0x11, 0x77, 0x01, 0x15, 0x0F, 0x2D]
    P = {z: sib8.CosetProj(orig_f, basis_f, f_act, z, max_wht_k=26) for z in zs_extract}
    print(
        f"  [{job_name} COSET RANKS ON e={rep_e} (dim={len(f_act)})]: "
        + ", ".join(
            f"{hex(z)}:k={P[z].k}(|W={T[z]}|={int((P[z].W==T[z]).sum()) if P[z].W is not None else -1})"
            for z in zs_extract
        ),
        flush=True,
    )

    for z in zs_extract:
        if P[z].W is not None and int((P[z].W == T[z]).sum()) == 0:
            return sr_base, {"closed_unsat": True, "_lin_pivs": dict(sr_base["_lin_pivs"]), "_quad_ids": [], "_cub_ids": []}, {
                "closed_early": f"EMPTY_COSET_{hex(z)}"
            }

    # 3. 4-coset fibred join Q = (0x55, 0x33, 0x11, 0x77)
    J = sib8.from_proj(P[0x55], T[0x55])
    for z in (0x33, 0x11):
        J, _, tot_step = sib8.combine_js(J, sib8.from_proj(P[z], T[z]), f_act)
        if tot_step == 0:
            return sr_base, {"closed_unsat": True, "_lin_pivs": dict(sr_base["_lin_pivs"]), "_quad_ids": [], "_cub_ids": []}, {
                "closed_early": f"EMPTY_JOIN_{hex(z)}"
            }

    Pl = P[0x77]
    pc_q = sib8.pair_coords(J, Pl, f_act)
    c_q, ka_q, kb_q = pc_q["c"], pc_q["ka"], pc_q["kb"]
    k_q = c_q + ka_q + kb_q
    y1, a1 = pc_q["tr1"](J.pts)
    S2_77 = np.flatnonzero(Pl.W == T[0x77])
    y2, b2 = pc_q["tr2"](S2_77)
    Arecs = np.stack([y1, a1], axis=1)
    Brecs = np.stack([y2, b2], axis=1)

    R2_q, _ = sib8.ideal_fibred(exe_gf2id, Arecs, Brecs, c_q, ka_q, kb_q, 2, tag=f"q_{job_name}_d2")
    if R2_q["empty"]:
        return sr_base, {"closed_unsat": True, "_lin_pivs": dict(sr_base["_lin_pivs"]), "_quad_ids": [], "_cub_ids": []}, {
            "closed_early": "EMPTY_FIBRED_Q"
        }
    R3_q, _ = sib8.ideal_fibred(exe_gf2id, Arecs, Brecs, c_q, ka_q, kb_q, 3, tag=f"q_{job_name}_d3")
    _, q_min_masks = sib8.filter_minimal_cubics_masks(R2_q["polys"], R3_q["polys"], k_q)
    q_lin, q_quad = sib8.lift_le2_poly_masks_to_psets(R2_q["polys"], pc_q["forms_111"])
    q_min_cubs_y = sib8.poly_masks_to_compact_cubics(q_min_masks)

    zt_q = sib8.verify_psets_on_coset_target(
        q_lin + q_quad, pc_q["forms_111"], q_min_cubs_y, orig_f, basis_f, f_act,
        {0x55: T[0x55], 0x33: T[0x33], 0x11: T[0x11], 0x77: T[0x77]},
        n_trials=10000, seed=17200 + rep_e * 10 + (1 if gname == "gamma+" else 2),
    )

    all_psets_le2 = list(pois_ff55["psets_le2"]) + q_lin + q_quad
    all_psets_deg3 = list(pois_ff55["psets_deg3"])
    compact_cubic_blocks = [("Q_55_33_11_77", pc_q["forms_111"], q_min_cubs_y)]

    # 4. Size-8 cosets (0x01, 0x15, 0x0f, 0x2d)
    for z in (0x01, 0x15, 0x0F, 0x2D):
        if P[z].W is None:
            continue
        pts_z = np.flatnonzero(P[z].W == T[z]).astype(np.uint64)
        R2_z, _ = sib8.ideal_points(exe_gf2id, pts_z, P[z].k, 2, tag=f"{job_name}_{hex(z)}_d2")
        z_lin, z_quad = sib8.lift_le2_poly_masks_to_psets(R2_z["polys"], P[z].forms)
        z_min_cubs = []
        if P[z].k <= 23:
            R3_z, _ = sib8.ideal_points(exe_gf2id, pts_z, P[z].k, 3, tag=f"{job_name}_{hex(z)}_d3")
            _, z_min_masks = sib8.filter_minimal_cubics_masks(R2_z["polys"], R3_z["polys"], P[z].k)
            z_min_cubs = sib8.poly_masks_to_compact_cubics(z_min_masks)
        sib8.verify_psets_on_coset_target(
            z_lin + z_quad, P[z].forms, z_min_cubs, orig_f, basis_f, f_act, {z: T[z]}, n_trials=4000, seed=17300 + z
        )
        all_psets_le2.extend(z_lin + z_quad)
        if z_min_cubs:
            compact_cubic_blocks.append((f"coset_{hex(z)}", P[z].forms, z_min_cubs))

    # 5. Inject deg<=2 + cubics into sr_base
    sr_p2, _ = s60c.inject_psets_into_s9(sr_base, all_psets_le2, lib9, tbl)
    if sr_p2["closed_unsat"]:
        return sr_base, sr_p2, {"closed_early": "UNSAT_AT_GAMMA8_DEG2"}

    sr_p3, _ = s60c.inject_psets_into_s9(sr_p2, all_psets_deg3, lib9, tbl) if all_psets_deg3 else (sr_p2, [])
    for blk_tag, formas_blk, cubs_blk in compact_cubic_blocks:
        if sr_p3["closed_unsat"] or not cubs_blk:
            continue
        rows_b, n_b, _ = ssig.expand_compact_block_to_c_rows(
            formas_blk, cubs_blk, sr_p3["_lin_pivs"], lib_exp, lib9, tbl, zt_seed=17400 + rep_e
        )
        sr_p3 = ssig.inject_raw_c_rows_into_s9(sr_p3, rows_b, n_b, lib9, tbl)
    if sr_p3["closed_unsat"]:
        return sr_base, sr_p3, {"closed_early": "UNSAT_AT_GAMMA8_DEG3"}

    # 6. Step 63A (AC180 + AC4115 + D8-PQ72)
    f_act3 = sorted(i for i in range(111) if i not in sr_p3["_lin_pivs"])
    orig_f3, basis_f3, _, _ = s60c.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_p3["_lin_pivs"], f_act3)
    out_st = {}
    s63a.run_autocorr_and_parseval_suite(
        orig_f3, basis_f3, f_act3, sr_p3,
        env["all_shifts_u16"], env["all_shifts_py"], env["d8_shifts"], env["struct_set"], env["struct_indices"],
        env["c8_idx_256"], env["z_reps_36"], env["z_reps_py"],
        lib_ac, lib_d4, lib9, tbl, env["coord_subs"],
        tag=f"{job_name}_GAMMA8_BASE", seed=17500 + rep_e,
        vq_ctx=None, do_deg4_compare=False, out_states=out_st,
    )
    sr_ac = out_st.get("sub_ac", sr_p3)
    meta = {
        "q_k_conj": int(k_q),
        "q_n_lin": len(q_lin),
        "q_n_quad": len(q_quad),
        "q_n_min_cubs": len(q_min_cubs_y),
        "q_zt_matches": zt_q["matches"],
        "q_zt_violations": zt_q["violations"],
    }
    return sr_base, sr_ac, meta


def run_job(job_name, libs, lib_exp, exe_gf2id):
    t0 = time.perf_counter()
    spec = JOB_SPECS[job_name]
    rep_e = spec["rep_e"]
    gname = spec["gname"]
    z_coset = spec["z"]
    exp_c = spec["expected_const"]
    lib_diag, lib9, lib_cg, lib_sh, lib_ac, lib_d4, lib63 = libs

    env = spois.build_cell_root_sound("B0_11", libs)
    tbl = env["tbl"]

    sr_base, sr_g8, g8_meta = build_b011_gamma8_post_ac180(job_name, rep_e, gname, env, libs, lib_exp, exe_gf2id)
    f_act_base = sorted(i for i in range(111) if i not in sr_base["_lin_pivs"])
    f_act_base_set = set(f_act_base)

    # Load digit-16 quad + check 0 pivot leaks
    ps_dig, _, leaks_dig = load_b011_digito_psets(B011_TORRE_DIR / spec["dig_json"], rep_e, f_act_base_set)
    ps_univ, _, leaks_univ = load_b011_digito_psets(B011_TORRE_DIR / spec["univ_json"], rep_e, f_act_base_set)

    # Direct Truth-Table Zero-Trust Check on 64 random e=rep_e fiber points:
    # Verify eval(ps_dig[0], x) ^ ((W_h(0x03)(x) >> 4) & 1) == exp_c!
    orig_b, basis_b, _, _ = s60c.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_base["_lin_pivs"], f_act_base)
    idx_z = np.array([u | ((u ^ z_coset) << 8) for u in range(256)], dtype=np.int32)
    o_z = orig_b[idx_z]
    b_z = basis_b[:, idx_z]
    rng = random.Random(17600 + rep_e * 10 + (1 if gname == "gamma+" else 2))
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
    assert zt_mis == 0, f"ZT FAIL on {spec['dig_json']}: {zt_mis}/{n_zt} mismatches!"
    print(
        f"  [ZT PASSED {job_name}] {spec['dig_json']} (z={hex(z_coset)}, const={exp_c}, {len(ps_dig[0])} mons, "
        f"0 pivot leaks): {n_zt}/{n_zt} exact TT matches!",
        flush=True,
    )

    out = {
        "job": job_name,
        "cell": "B0_11",
        "rep": rep_e,
        "class": spec["cls"],
        "profile": gname,
        "gamma8_meta": g8_meta,
        "zt_dig16": {
            "dig_json": spec["dig_json"],
            "z": hex(z_coset),
            "expected_const": exp_c,
            "mons": len(ps_dig[0]),
            "pivot_leaks": leaks_dig + leaks_univ,
            "tt_points": n_zt,
            "tt_mismatches": zt_mis,
        },
        "base_fiber": ssig.state_sig(sr_base),
        "before_dig16_gamma8_ac180": ssig.state_sig(sr_g8),
    }

    if sr_g8["closed_unsat"]:
        out["verdict"] = "CLOSED_UNSAT_BEFORE_DIG16"
        out["elapsed_s"] = round(time.perf_counter() - t0, 2)
        return out

    # Before-dig16 W_ess MinRank
    wess_before = spois.measure_wess(f"{job_name}_before_dig16", sr_g8, lib9, lib_sh, tbl, rng_seed=17700 + rep_e)
    out["before_dig16_wess"] = wess_before
    print(f"  [{job_name} BEFORE DIG16]: state={out['before_dig16_gamma8_ac180']}, W_ess={wess_before}", flush=True)

    # Inject digit-16 quad (+ universal control quads) on top of sr_g8
    sr_d16, _ = s60c.inject_psets_into_s9(sr_g8, ps_dig + ps_univ, lib9, tbl)
    out["after_dig16"] = ssig.state_sig(sr_d16)
    print(f"  [{job_name} AFTER DIG16 INJECT]: {out['after_dig16']}", flush=True)
    if sr_d16["closed_unsat"]:
        out["verdict"] = "CLOSED_UNSAT_AT_DIG16"
        out["elapsed_s"] = round(time.perf_counter() - t0, 2)
        return out

    # Re-run Step 63A (AC180 + AC4115 + D8-PQ72)
    f_act4 = sorted(i for i in range(111) if i not in sr_d16["_lin_pivs"])
    orig_f4, basis_f4, _, _ = s60c.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_d16["_lin_pivs"], f_act4)
    out_st2 = {}
    s63a.run_autocorr_and_parseval_suite(
        orig_f4, basis_f4, f_act4, sr_d16,
        env["all_shifts_u16"], env["all_shifts_py"], env["d8_shifts"], env["struct_set"], env["struct_indices"],
        env["c8_idx_256"], env["z_reps_36"], env["z_reps_py"],
        lib_ac, lib_d4, lib9, tbl, env["coord_subs"],
        tag=f"{job_name}_AC2", seed=17800 + rep_e,
        vq_ctx=None, do_deg4_compare=False, out_states=out_st2,
    )
    sr_ac = out_st2.get("sub_ac", sr_d16)
    out["ac180_2_injected"] = len(out_st2.get("injected_psets", []))
    out["after_dig16_ac180"] = ssig.state_sig(sr_ac)
    print(f"  [{job_name} AFTER DIG16 + AC180]: {out['after_dig16_ac180']}", flush=True)
    if sr_ac["closed_unsat"]:
        out["verdict"] = "CLOSED_UNSAT_AFTER_DIG16_AC180"
        out["elapsed_s"] = round(time.perf_counter() - t0, 2)
        return out

    # Optional MAC_D3 if N <= 78
    if (111 - len(sr_ac["_lin_pivs"])) <= 78:
        mac_status, mac_trace = s64a.run_mac_on_substate(
            sr_ac, tbl, lib9, lib63, max_outer=4, max_ir=6, do_d4=False, tag=job_name
        )
        out["mac_d3"] = {"status": mac_status, "trace": mac_trace}

    # After-dig16 W_ess MinRank (2 independent seeds)
    wess_s1 = spois.measure_wess(f"{job_name}_wess_s1", sr_ac, lib9, lib_sh, tbl, rng_seed=17900 + rep_e)
    wess_s2 = spois.measure_wess(f"{job_name}_wess_s2", sr_ac, lib9, lib_sh, tbl, rng_seed=17901 + rep_e)
    out["after_dig16_wess_s1"] = wess_s1
    out["after_dig16_wess_s2"] = wess_s2
    print(f"  [{job_name} AFTER W_ess s1]: {wess_s1}", flush=True)
    print(f"  [{job_name} AFTER W_ess s2]: {wess_s2}", flush=True)

    # Sheared summary (nW, nT, nRF, pure_w_quads, core_shape)
    blk = s60b.extract_full_blocks(0, sr_ac, [], lib9, lib_sh, tbl, rng_seed=17950 + rep_e)
    if not blk.get("closed_unsat"):
        out["sheared_summary"] = {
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
        print(f"  [{job_name} SHEARED]: {out['sheared_summary']}", flush=True)

    out["verdict"] = "OPEN"
    out["elapsed_s"] = round(time.perf_counter() - t0, 2)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", choices=list(JOB_SPECS.keys()), required=True)
    ap.add_argument("--out-json", type=str, default="b011_class1_dig16_out.json")
    args = ap.parse_args()

    libs = spois.compile_c_libs()
    lib_exp = ssig.compile_compact_expander()
    exe_gf2id = sib8.compile_gf2id_exe()

    res = run_job(args.job, libs, lib_exp, exe_gf2id)
    Path(args.out_json).write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(f"\n=== WRITTEN TO {args.out_json} ===", flush=True)


if __name__ == "__main__":
    main()
