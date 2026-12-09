#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 43 — B0_11 CLASS I MOD-32 CENTRAL WALSH + LEVEL-2 TOWER CLOSURE!
(100% Gen-15-free, 100% C5-free, certified 2x M9 cut ell_0 = c1+c9+c15+c28 = 0)

In Gen 41, alpha = {(-128,-128), (-128,128)} was PROVED UNSAT on ALL 8/8 Class I reps,
and beta = {(128, 0)} was PROVED UNSAT on 4/8 reps {1, 11, 33, 43}!
Gen 43 unlocks the remaining sub-profiles (gamma on {1,11,33,43}; beta & gamma on {3,29,35,61})
by injecting ALL exact A13 mod-32 central Walsh quadratics across the 35 nonzero C_8-orbits
(pm32.exact_polynomials, Zero-Trust verified directly on truth-table weights!), followed by
exact Poisson (0xff, 0x55) + AC180 + D8-PQ72 + Recursive Radical Tower (Level 1 & Level 2) +
4-core parallel closure (native s9.run_branch_cascade + xl3_proof.cpp + xl3_certificate.check())!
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
import port_mod32 as pm32
import audit_profile_and_overlap as apo
import xl3_certificate as xl3c
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen37_e54_beta_global_proof as g37

_G_SR = None
_G_TBL = None
_G_LIB9 = None
_G_ZDIM = None
_G_PPROJ = None
_G_FACT = None
_G_XL3_BIN = Path("/tmp/xl3_engine_g43")


def _worker_close_s9_xl3(task):
    tag, z_int = task
    t0 = time.perf_counter()
    eqs = engine.point_to_extra_lin_eqs(z_int, _G_ZDIM, _G_PPROJ, _G_FACT)
    sr_out = spois.s9.run_branch_cascade(
        _G_LIB9, _G_SR["_buf"], _G_SR["_quad_ids"], _G_SR["_cub_ids"],
        _G_SR["_lin_pivs"], eqs, _G_TBL, max_xl_rounds=80, verify_subst=False,
    )
    if sr_out["closed_unsat"]:
        return {
            "root": z_int, "closed": True,
            "closed_by": sr_out.get("closed_by") or "s9",
            "time_s": round(time.perf_counter() - t0, 3),
        }
    sig = ssig.state_sig(sr_out)
    if len(sr_out["_cub_ids"]) == 0 and len(sr_out["_quad_ids"]) > 0:
        active = sorted(i for i in range(111) if i not in sr_out["_lin_pivs"])
        rows = [spois.s9.row_to_pset(sr_out["_buf"], idx, _G_TBL) for idx in sr_out["_quad_ids"]]
        res_xl3 = xl3c.run(active, rows, _G_XL3_BIN, Path(f"/tmp/xl3_{tag}_r{z_int}.log"))
        if res_xl3["status"] == "UNSAT" and res_xl3.get("proof_verified"):
            return {
                "root": z_int, "closed": True, "closed_by": "xl3_verified_proof",
                "xl3_rows": res_xl3["rows"], "xl3_cols": res_xl3["cols"],
                "xl3_proof_sha256": res_xl3["proof_sha256"],
                "sig_before_xl3": sig,
                "time_s": round(time.perf_counter() - t0, 3),
            }
    return {"root": z_int, "closed": False, "sig": sig, "time_s": round(time.perf_counter() - t0, 3)}


def common_mod32_targets(profile_rows):
    """Exact invariant {z: (S_z // 16) & 1} across all A13 dual profiles of a sub-profile."""
    targets = {}
    for col_idx, z in enumerate(h.reps[1:], start=1):
        vals = [int(row[col_idx]) for row in profile_rows]
        assert all(v % 16 == 0 for v in vals), f"Non-mult-16 S_{z}: {vals}"
        bits = {(v // 16) & 1 for v in vals}
        if len(bits) == 1:
            targets[z] = next(iter(bits))
    return targets


def inject_mod32_quads(state, env, targets, lib9):
    """Zero-Trust extract & inject exact mod-32 central Walsh quadratics for all z in targets."""
    if not targets:
        return state, 0
    s60 = spois.s60c
    tbl = env["tbl"]
    start, direct = env["origin111"], env["cb111"]
    active = sorted(set(range(111)) - state["_lin_pivs"].keys())
    _, _, affine, tangent = s60.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], state["_lin_pivs"], active)
    coeff_origin = start ^ h.xor_selected(direct, affine)
    coeff_basis = [h.xor_selected(direct, v) for v in tangent]
    polys_dict = pm32.exact_polynomials(coeff_origin, coeff_basis, active, targets)
    psets = [p for p in polys_dict.values() if p]
    sr_new = ssig.inject_psets_into_s9_state(state, psets, tbl, lib9, max_xl_rounds=50)
    return sr_new, len(psets)


def close_or_recurse(tag, sr, env, libs, lib_fast, workers, depth=0, max_depth=2):
    """Close via Recursive Radical Tower (up to max_depth levels, <=512 roots per level) + s9 + XL3."""
    global _G_SR, _G_TBL, _G_LIB9, _G_ZDIM, _G_PPROJ, _G_FACT
    tbl, lib9 = env["tbl"], libs[1]
    if sr["closed_unsat"]:
        return {"closed_unsat": True, "reason": f"D{depth}:{sr.get('closed_by')}"}

    tw = engine.extract_full_tower(sr, tbl, lib_fast, verify_zt=True)
    lf = next((l for l in reversed(tw["levels"]) if l["q_mons"] and l["z_dim"]), None)
    rec = {
        "closed_unsat": False,
        "sig": ssig.state_sig(sr),
        "tower": [(l["stats"]["z_next"], l["stats"]["q_next"]) for l in tw["levels"]],
    }
    if not lf or lf["z_dim"] > 20:
        return rec

    cnt, roots_z, dt_s = engine.solve_quad_system_exact(lf["z_dim"], lf["q_mons"], lib_fast, max_sols=65536)
    rec["deep"] = {"z_dim": lf["z_dim"], "q": len(lf["q_mons"]), "n_roots": cnt, "time_s": dt_s}
    print(f"    [{tag} D{depth}] Z_{lf['z_dim']} (q={len(lf['q_mons'])}) -> {cnt} roots ({dt_s:.3f}s)", flush=True)
    if cnt == 0:
        rec["closed_unsat"] = True
        rec["reason"] = f"D{depth}_Z{lf['z_dim']}_ZERO_ROOTS"
        return rec
    if cnt > 512:
        return rec

    _G_SR, _G_TBL, _G_LIB9 = sr, tbl, lib9
    _G_ZDIM, _G_PPROJ, _G_FACT = lf["z_dim"], lf["parent_proj"], lf["full_active"]
    tasks = [(f"{tag}_d{depth}", z_int) for z_int in roots_z]
    ctx = mp.get_context("fork")
    with ctx.Pool(processes=min(workers, cnt)) as pool:
        res_list = pool.map(_worker_close_s9_xl3, tasks)

    closed_n = sum(1 for r in res_list if r["closed"])
    surv = [r for r in res_list if not r["closed"]]
    rec["closure"] = {
        "closed": closed_n, "total": cnt, "survivors": len(surv),
        "reasons": dict(Counter(r.get("closed_by") for r in res_list if r["closed"])),
        "sample_survivors": surv[:4],
    }
    if len(surv) == 0:
        rec["closed_unsat"] = True
        rec["reason"] = f"D{depth}_Z{lf['z_dim']}_ALL_{cnt}_PROVED_UNSAT"
        return rec

    # If small number of survivors (<= 16) and we still have recursion depth, recurse!
    if depth + 1 < max_depth and len(surv) <= 16:
        sub_closed = 0
        sub_results = []
        for s_item in surv:
            z_pt = s_item["root"]
            eqs = engine.point_to_extra_lin_eqs(z_pt, lf["z_dim"], lf["parent_proj"], lf["full_active"])
            sr_child = spois.s9.run_branch_cascade(
                lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"],
                sr["_lin_pivs"], eqs, tbl, max_xl_rounds=80, verify_subst=False,
            )
            sub_r = close_or_recurse(f"{tag}_r{z_pt}", sr_child, env, libs, lib_fast, workers, depth=depth + 1, max_depth=max_depth)
            sub_r["root"] = z_pt
            sub_results.append(sub_r)
            if sub_r["closed_unsat"]:
                sub_closed += 1
        rec["children"] = sub_results
        if sub_closed == len(surv):
            rec["closed_unsat"] = True
            rec["reason"] = f"D{depth}_ALL_{cnt}_CLOSED_WITH_D{depth+1}_RECURSION"
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--e", type=int, required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out-json", required=True)
    args = ap.parse_args()

    t0 = time.perf_counter()
    e = args.e
    assert e in apo.CLASS_I, f"Expected Class I rep, got {e}"
    print(f"=== AlphaEvolve-H16 GEN 43: B0_11 CLASS I MOD-32 + L2 TOWER (e={e}, workers={args.workers}) ===", flush=True)

    # Compile XL3 engine + positive control
    xl3_src = _HERE / "xl3_proof.cpp"
    subprocess.run(["g++", "-O3", "-march=native", str(xl3_src), "-o", str(_G_XL3_BIN)], check=True)
    ctrl = xl3c.run([0, 1], [{3, 1}, {1, 0}, {2}], _G_XL3_BIN, Path("/tmp/xl3_ctrl_g43.log"))
    assert ctrl["status"] == "UNSAT" and ctrl["proof_verified"]

    beta_rows, gamma_rows, _ = apo.profiles()
    beta_targets = common_mod32_targets(beta_rows)
    gamma_targets = common_mod32_targets(gamma_rows)
    print(f"  [A13 MOD-32 TARGETS] beta: {len(beta_targets)}/35 orbits | gamma: {len(gamma_targets)}/35 orbits", flush=True)

    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()
    env = spois.build_cell_root_sound("B0_11", libs)
    root, tbl = env["root"], env["tbl"]
    start, direct = env["origin111"], env["cb111"]

    ell0_mask = h.bits_to_mask(h.HALF_FORMS[0])
    val_e = h.xor_selected(h.A14_LMASK, e)
    extra = [(h.mapv(direct, f), h.dot(f, val_e ^ start)) for f in env["a14_forms"]]
    extra.append((h.mapv(direct, ell0_mask), h.dot(ell0_mask, start)))
    sr_root = spois.s9.run_branch_cascade(
        lib9, root["_buf"], root["_quad_ids"], root["_cub_ids"],
        root["_lin_pivs"], extra, tbl, max_xl_rounds=40, verify_subst=False,
    )
    print(f"  [B0_11 e={e} ROOT + 2x M9 ell0] {ssig.state_sig(sr_root)}", flush=True)

    out = {
        "generation": "43_B011_CLASS1_MOD32_AND_L2_TOWER",
        "e": e,
        "symmetry_cut": "2x_M9_ell0",
        "n_beta_mod32_targets": len(beta_targets),
        "n_gamma_mod32_targets": len(gamma_targets),
        "subprofiles": {},
    }

    sub_specs = [
        ("alpha", {(-128, -128), (-128, 128)}, {}),
        ("beta", {(128, 0)}, beta_targets),
        ("gamma", {(0, 64)}, gamma_targets),
    ]

    all_closed = True
    for sname, admiss, m32_targets in sub_specs:
        ts = time.perf_counter()
        print(f"\n--- [B0_11 e={e}] Sub-profile {sname} (mod32_targets={len(m32_targets)}) ---", flush=True)
        # 1. Exact Poisson (0xff, 0x55) first (fast!)
        sr_p, _ = spois.run_poisson_and_ac180_on_state(
            f"G43_e{e}_{sname}_p", sr_root, env, libs, admiss, run_ac180=False
        )
        if sr_p["closed_unsat"]:
            out["subprofiles"][sname] = {"closed_unsat": True, "reason": f"POISSON:{sr_p.get('closed_by')}", "wall_time_s": round(time.perf_counter() - ts, 2)}
            print(f"  *** [{sname}] CLOSED UNSAT AT POISSON! ***", flush=True)
            continue

        # 2. Inject ALL exact A13 mod-32 central Walsh quadratics!
        sr_m, n_inj = inject_mod32_quads(sr_p, env, m32_targets, lib9)
        print(f"  [{sname}] After +{n_inj} exact A13 mod-32 quads: {ssig.state_sig(sr_m)}", flush=True)
        if sr_m["closed_unsat"]:
            out["subprofiles"][sname] = {"closed_unsat": True, "reason": f"MOD32:{sr_m.get('closed_by')}", "n_mod32_injected": n_inj, "wall_time_s": round(time.perf_counter() - ts, 2)}
            print(f"  *** [{sname}] CLOSED UNSAT IMMEDIATELY BY A13 MOD-32 QUADS!! ***", flush=True)
            continue

        # 3. Run AC180 + D8-PQ72 on the mod-32-strengthened state
        sr_ac, _ = spois.run_poisson_and_ac180_on_state(
            f"G43_e{e}_{sname}_ac", sr_m, env, libs, admiss, run_ac180=True
        )
        if sr_ac["closed_unsat"]:
            out["subprofiles"][sname] = {"closed_unsat": True, "reason": f"MOD32_AC180:{sr_ac.get('closed_by')}", "n_mod32_injected": n_inj, "wall_time_s": round(time.perf_counter() - ts, 2)}
            print(f"  *** [{sname}] CLOSED UNSAT AT MOD32+AC180!! ***", flush=True)
            continue

        # 4. Recursive Radical Tower (up to 2 levels) + s9 + XL3!
        rec = close_or_recurse(f"e{e}_{sname}", sr_ac, env, libs, lib_fast, args.workers, depth=0, max_depth=2)
        rec["n_mod32_injected"] = n_inj
        rec["wall_time_s"] = round(time.perf_counter() - ts, 2)
        out["subprofiles"][sname] = rec
        if not rec["closed_unsat"]:
            all_closed = False
        print(f"  [{sname} DONE] closed_unsat={rec['closed_unsat']} ({rec.get('reason', 'OPEN')}) in {rec['wall_time_s']}s", flush=True)

    out["E_CLASS1_PROVED_UNSAT"] = all_closed
    out["elapsed_s"] = round(time.perf_counter() - t0, 2)
    raw = json.dumps(out, indent=2, sort_keys=True)
    out["sha256"] = hashlib.sha256(raw.encode()).hexdigest()
    Path(args.out_json).write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 43 e={e} DONE in {out['elapsed_s']}s | E_CLASS1_PROVED_UNSAT={all_closed} ===", flush=True)


if __name__ == "__main__":
    main()
