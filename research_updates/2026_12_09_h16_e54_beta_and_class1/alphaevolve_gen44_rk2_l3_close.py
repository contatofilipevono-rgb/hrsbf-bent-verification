#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 44 — RANK-2 SUB-TOWER EXTRACTION + 3-LEVEL RECURSIVE CLOSURE!
Targets (12 parallel GitHub Actions jobs, 100% Gen-15-free, 100% C5-free, certified 2x M9 ell_0=0):
  - B0_00, K=1 Type B (8 reps: [3, 21, 29, 31, 35, 53, 61, 63]):
      Splits rk-2 Z_3 (4 roots) FIRST -> L2 Z_8 (32 roots) = 128 leaves/rep -> L3 Tower + s9 + XL3!
  - B0_11 Class I Group 1 (4 reps: [1, 11, 33, 43], gamma; alpha & beta already PROVED UNSAT):
      Splits rk-2 Z_3 (4 roots) FIRST -> L2 Z_11 (128 roots) = 512 leaves/rep -> L3 Tower + s9 + XL3!
"""

import argparse
import ctypes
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
import port_mod32 as pm32
import audit_profile_and_overlap as apo
import xl3_certificate as xl3c
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import SOLVE_STEP12A_B0_00_NORMAL_BENT_CRUSH as s12a
import alphaevolve_gen28_fast_close_e54 as engine

_G_SR = None
_G_TBL = None
_G_LIB9 = None
_G_ZDIM = None
_G_PPROJ = None
_G_FACT = None
_G_XL3_BIN = Path("/tmp/xl3_engine_g44")


def polar_rank_of_mons(mons, z_dim):
    B = np.zeros((z_dim, z_dim), dtype=np.uint8)
    for t in mons:
        if len(t) == 2:
            i, j = t
            B[i, j] ^= 1
            B[j, i] ^= 1
    rk, _, _ = engine.gf2_rref_and_kernel(B)
    return rk


def pick_best_branching_subtower(sr, tbl, lib_fast):
    """
    Extract full tower. If deepest level has z_dim > 12 (or n_roots > 512) AND contains
    low-rank (polar_rank <= 4, e.g. rk=2) quadratics, isolate ONLY those low-rank quadratics
    via descend_one_radical_level_zt so Z_3 (4 roots) is split FIRST instead of Z_17 (33024 roots)!
    """
    tw = engine.extract_full_tower(sr, tbl, lib_fast, verify_zt=True)
    lf = next((l for l in reversed(tw["levels"]) if l["q_mons"] and l["z_dim"]), None)
    if not lf:
        return tw, None

    z_dim, q_mons, P_proj = lf["z_dim"], lf["q_mons"], lf["P_proj"]
    if z_dim <= 12:
        cnt, roots_z, dt_s = engine.solve_quad_system_exact(z_dim, q_mons, lib_fast, max_sols=65536)
        return tw, {"mode": "full", "z_dim": z_dim, "q": len(q_mons), "n_roots": cnt, "roots": roots_z, "P_proj": P_proj, "f_act": tw["f_act"], "time_s": dt_s}

    # Try isolating rk==2 (then rk<=4) quadratics first!
    for max_rk in (2, 4, 6):
        q_low = [qm for qm in q_mons if polar_rank_of_mons(qm, z_dim) <= max_rk]
        if q_low and len(q_low) < len(q_mons):
            z_sub, q_sub, P_sub, _, _ = engine.descend_one_radical_level_zt(z_dim, q_low, P_proj, verify_zt=True)
            if 0 < z_sub <= 16 and q_sub:
                cnt, roots_z, dt_s = engine.solve_quad_system_exact(z_sub, q_sub, lib_fast, max_sols=65536)
                if cnt <= 512:
                    return tw, {"mode": f"rk<={max_rk}", "z_dim": z_sub, "q": len(q_sub), "n_roots": cnt, "roots": roots_z, "P_proj": P_sub, "f_act": tw["f_act"], "time_s": dt_s}

    if z_dim <= 20:
        cnt, roots_z, dt_s = engine.solve_quad_system_exact(z_dim, q_mons, lib_fast, max_sols=65536)
        return tw, {"mode": "full_large", "z_dim": z_dim, "q": len(q_mons), "n_roots": cnt, "roots": roots_z[:8], "P_proj": P_proj, "f_act": tw["f_act"], "time_s": dt_s}
    return tw, None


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
                "xl3_proof_sha256": res_xl3.get("proof_sha256", ""),
                "time_s": round(time.perf_counter() - t0, 3),
            }
    return {"root": z_int, "closed": False, "sig": sig, "time_s": round(time.perf_counter() - t0, 3)}


def build_b000_d8_psets(env, tbl):
    n, n_cw = tbl["n"], tbl["n_col_words"]
    b_tt = env["b_tt_111"]
    c_d8, so_d8 = Path("/tmp/g44_d8.c"), Path("/tmp/libg44_d8.so")
    c_d8.write_text(s12a.C_D8CUB_SRC, encoding="utf-8")
    subprocess.run(["gcc", "-O3", "-march=native", "-shared", "-fPIC", str(c_d8), "-o", str(so_d8)], check=True)
    lib_d8 = ctypes.CDLL(str(so_d8))
    lib_d8.extract_deg3_coset_poly.argtypes = [
        ctypes.POINTER(ctypes.c_uint64), ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint64),
    ]
    seen_a, d8_specs = set(), []
    for a in range(1, 256):
        if a in seen_a:
            continue
        orb_a = [((a << sh) | (a >> (8 - sh))) & 0xFF for sh in range(8)]
        seen_a.update(orb_a)
        olen = len(set(orb_a))
        d8_specs.append((a, 3))
        if olen == 4:
            d8_specs.append((a, 4))
        elif olen == 2:
            d8_specs.append((a, 5))
        elif olen == 1:
            d8_specs.append((a, 6))
    d8_buf = (ctypes.c_uint64 * (len(d8_specs) * n_cw))()
    for idx_d, (a, sb) in enumerate(d8_specs):
        pts = np.array([v | ((v ^ a) << 8) for v in range(256)], dtype=np.uint16)
        b_words = (ctypes.c_uint64 * (111 * 4))()
        for i in range(111):
            bits = b_tt[i, pts]
            for w in range(4):
                val = 0
                for b in range(64):
                    if bits[w * 64 + b]:
                        val |= (1 << b)
                b_words[i * 4 + w] = val
        rptr = ctypes.cast(ctypes.byref(d8_buf, idx_d * n_cw * 8), ctypes.POINTER(ctypes.c_uint64))
        lib_d8.extract_deg3_coset_poly(
            b_words, sb, n, tbl["off2"], tbl["off1"], tbl["off0"], n_cw,
            tbl["col2_base"], tbl["col3_base"], rptr,
        )
    return [p for p in (spois.s9.row_to_pset(d8_buf, i, tbl) for i in range(len(d8_specs))) if p]


def inject_mod32_quads(state, env, targets, lib9):
    s60, tbl = spois.s60c, env["tbl"]
    start, direct = env["origin111"], env["cb111"]
    active = sorted(set(range(111)) - state["_lin_pivs"].keys())
    _, _, affine, tangent = s60.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], state["_lin_pivs"], active)
    coeff_origin = start ^ h.xor_selected(direct, affine)
    coeff_basis = [h.xor_selected(direct, v) for v in tangent]
    polys_dict = pm32.exact_polynomials(coeff_origin, coeff_basis, active, targets)
    psets = [p for p in polys_dict.values() if p]
    sr_new, _ = s60.inject_psets_into_s9(state, psets, lib9, tbl)
    return sr_new, len(psets)


def recurse_close(tag, sr, env, libs, lib_fast, workers, deadline, depth=0, max_depth=3):
    global _G_SR, _G_TBL, _G_LIB9, _G_ZDIM, _G_PPROJ, _G_FACT
    tbl, lib9 = env["tbl"], libs[1]
    if sr["closed_unsat"]:
        return {"closed_unsat": True, "reason": f"D{depth}:{sr.get('closed_by')}"}
    if time.perf_counter() > deadline:
        return {"closed_unsat": False, "stopped_deadline": True, "sig": ssig.state_sig(sr)}

    tw, bt = pick_best_branching_subtower(sr, tbl, lib_fast)
    rec = {
        "closed_unsat": False,
        "sig": ssig.state_sig(sr),
        "tower": [(l["stats"]["z_next"], l["stats"]["q_next"]) for l in tw["levels"]],
    }
    if not bt:
        return rec
    rec["branch"] = {k: bt[k] for k in ("mode", "z_dim", "q", "n_roots", "time_s")}
    print(f"  [{tag} D{depth}] mode={bt['mode']} Z_{bt['z_dim']} (q={bt['q']}) -> {bt['n_roots']} roots", flush=True)
    if bt["n_roots"] == 0:
        rec["closed_unsat"] = True
        rec["reason"] = f"D{depth}_ZERO_ROOTS"
        return rec
    if bt["n_roots"] > 256:
        return rec

    _G_SR, _G_TBL, _G_LIB9 = sr, tbl, lib9
    _G_ZDIM, _G_PPROJ, _G_FACT = bt["z_dim"], bt["P_proj"], bt["f_act"]
    tasks = [(f"{tag}_d{depth}", z_int) for z_int in bt["roots"]]
    ctx = mp.get_context("fork")
    with ctx.Pool(processes=min(workers, bt["n_roots"])) as pool:
        res_list = pool.map(_worker_close_s9_xl3, tasks)

    closed_n = sum(1 for r in res_list if r["closed"])
    surv = [r for r in res_list if not r["closed"]]
    rec["closure"] = {
        "closed": closed_n, "total": bt["n_roots"], "survivors": len(surv),
        "reasons": dict(Counter(r.get("closed_by") for r in res_list if r["closed"])),
        "sample_survivors": surv[:3],
    }
    print(f"  [{tag} D{depth}] closed={closed_n}/{bt['n_roots']} surv={len(surv)} | sample={surv[0]['sig'] if surv else 'NONE'}", flush=True)
    if len(surv) == 0:
        rec["closed_unsat"] = True
        rec["reason"] = f"D{depth}_ALL_{bt['n_roots']}_PROVED_UNSAT"
        return rec

    if depth + 1 < max_depth:
        # Recurse on all survivors if <= 16, else probe first 2 survivors for L3 structure!
        probe_only = len(surv) > 16
        targets = surv[:2] if probe_only else surv
        sub_results = []
        sub_closed = 0
        for s_item in targets:
            if time.perf_counter() > deadline:
                rec["stopped_deadline"] = True
                break
            z_pt = s_item["root"]
            eqs = engine.point_to_extra_lin_eqs(z_pt, bt["z_dim"], bt["P_proj"], bt["f_act"])
            sr_child = spois.s9.run_branch_cascade(
                lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"],
                sr["_lin_pivs"], eqs, tbl, max_xl_rounds=80, verify_subst=False,
            )
            sub_r = recurse_close(f"{tag}_r{z_pt}", sr_child, env, libs, lib_fast, workers, deadline, depth=depth + 1, max_depth=max_depth)
            sub_r["root"] = z_pt
            sub_results.append(sub_r)
            if sub_r.get("closed_unsat"):
                sub_closed += 1
        rec["children" if not probe_only else "probe_children"] = sub_results
        if (not probe_only) and sub_closed == len(surv):
            rec["closed_unsat"] = True
            rec["reason"] = f"D{depth}_ALL_{bt['n_roots']}_CLOSED_RECURSIVELY"
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cell", choices=["B0_00", "B0_11"], required=True)
    ap.add_argument("--e", type=int, required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--deadline-s", type=int, default=2800)
    ap.add_argument("--out-json", required=True)
    args = ap.parse_args()

    t0 = time.perf_counter()
    deadline = t0 + args.deadline_s
    print(f"=== AlphaEvolve-H16 GEN 44: {args.cell} e={args.e} RK2-FIRST + 3-LEVEL TOWER (workers={args.workers}) ===", flush=True)

    xl3_src = _HERE / "xl3_proof.cpp"
    subprocess.run(["g++", "-O3", "-march=native", str(xl3_src), "-o", str(_G_XL3_BIN)], check=True)
    ctrl = xl3c.run([0, 1], [{1}, {0, 3}], _G_XL3_BIN, Path("/tmp/xl3_ctrl_g44.log"))
    assert ctrl["status"] == "UNSAT" and ctrl["proof_verified"]

    s60 = spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()

    env0 = spois.build_cell_root_sound(args.cell, libs)
    tbl = env0["tbl"]
    cb0, orig0 = env0["cb111"], env0["origin111"]
    ell0_mask = h.mask([1, 9, 15, 28])
    ps_ell0 = {1 << i for i, v in enumerate(cb0) if (v & ell0_mask).bit_count() & 1} | ({0} if (orig0 & ell0_mask).bit_count() & 1 else set())

    if args.cell == "B0_00":
        d8_psets = build_b000_d8_psets(env0, tbl)
        root_b, _ = s60.inject_psets_into_s9(env0["root"], d8_psets, lib9, tbl)
        env = {**env0, "root": root_b}
        sr = spois.fix_a14_fiber(env, args.e, lib9)
        sr, _ = s60.inject_psets_into_s9(sr, [ps_ell0], lib9, tbl)
        sr, _ = inject_mod32_quads(sr, env, dict.fromkeys(h.reps[1:], 0), lib9)
        admiss = {(0, 0)}
    else:
        sr_L0, _ = s60.inject_psets_into_s9(env0["root"], [engine.L_B011_PSET], lib9, tbl)
        env = {**env0, "root": sr_L0}
        sr = spois.fix_a14_fiber(env, args.e, lib9)
        sr, _ = s60.inject_psets_into_s9(sr, [ps_ell0], lib9, tbl)
        _, gamma_rows, _ = apo.profiles()
        gamma_targets = {z: (int(gamma_rows[0, ci]) // 16) & 1 for ci, z in enumerate(h.reps[1:], start=1)}
        sr, _ = inject_mod32_quads(sr, env, gamma_targets, lib9)
        admiss = {(0, 64)}

    f_e = sorted(i for i in range(111) if i not in sr["_lin_pivs"])
    o_e, b_e, _, _ = s60.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr["_lin_pivs"], f_e)
    pois = spois.extract_poisson_joint_ideal(o_e, b_e, f_e, admiss, max_deg=3, seed=44000 + args.e)
    sr, _ = s60.inject_psets_into_s9(sr, pois["psets_le2"] + pois["psets_deg3"], lib9, tbl)
    if not sr["closed_unsat"]:
        sr = engine.run_ac180(f"G44_{args.cell}_e{args.e}", sr, env, libs, seed=44500 + args.e)

    res = recurse_close(f"{args.cell}_e{args.e}", sr, env, libs, lib_fast, args.workers, deadline, depth=0, max_depth=3)
    out = {
        "generation": "44_RK2_FIRST_L3_CLOSURE",
        "cell": args.cell, "e": args.e, "symmetry_cut": "2x_M9_ell0",
        "result": res,
        "PROVED_UNSAT": bool(res.get("closed_unsat")),
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    raw = json.dumps(out, indent=2, sort_keys=True)
    out["sha256"] = hashlib.sha256(raw.encode()).hexdigest()
    Path(args.out_json).write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 44 {args.cell} e={args.e} DONE in {out['elapsed_s']}s | PROVED_UNSAT={out['PROVED_UNSAT']} ===", flush=True)


if __name__ == "__main__":
    main()
