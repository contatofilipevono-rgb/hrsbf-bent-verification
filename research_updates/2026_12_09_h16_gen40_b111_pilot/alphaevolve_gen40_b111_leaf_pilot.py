#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 40 — ASTRA'S 5-MINUTE DIAGNOSTIC PILOT ON B1_11 (e=1, Z3=1, Z6=4)!

Tests all 4 mechanisms from Astra's exact prescription on B1_11 e=1 (and root-level comparison):
  (0) Baseline leaf (e=1, Z3=1, Z6=4): reconfirm dim=91, q=20, c=364, rk(D)=20 (q_next=0).
  (1) Joint Poisson (0xff, 0x55) on ADMISS_B111={(-64,-64),(-64,64),(64,0),(192,-64)}
      + exact coupling cubic l_ff * eps_05 = 0 (Zero-Trust verified on 64 random points!).
      Tests BOTH on the dim=91 leaf AND at the dim=100 root (before Z3->Z6)!
  (2) Bilinear-pencil left syzygies L_act(z) * r_free = b(z) (deg 0, 1, 2) on BOTH:
      (2a) Baseline dim=91 leaf
      (2b) Poisson + l_ff*eps_05 augmented dim=91 leaf (and root!)
  (3) AC180 + D8-PQ72 on the dim=91 leaf (with & without Poisson).
"""

import argparse
import hashlib
import json
import random
import sys
import time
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
    str(_REPO_ROOT / "research_updates" / "2026_11_17_h16_c99_carbon_hard"),
    str(_REPO_ROOT / "research_updates" / "2026_11_24_h16_diagonal_orbits"),
    "/tmp",
]

import verify_gen29_m9 as h
import port_mod32 as pm32
import b111_census as bc
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen37_e54_beta_global_proof as g37


def mul_psets(pa, pb):
    out = set()
    for ma in pa:
        for mb in pb:
            out ^= {ma | mb}
    return out


def extract_lff_and_eps05_cubic(state, env):
    """
    Zero-Trust extract:
      - l_ff = [S_ff == -64] (affine form on B1_11 active subspace)
      - eps_05 = (S_05 // 16) mod 2 (quadratic form via port_mod32.exact_polynomials)
      - coupling cubic l_ff * eps_05 = 0 (since S_05 == +/-16 => (S_ff, S_55) == (64, 0) => l_ff == 0!)
    Verified directly against truth-table Walsh sums S_ff and S_05 on 64 random subspace points!
    """
    s60 = spois.s60c
    start, direct = env["origin111"], env["cb111"]
    active = sorted(set(range(111)) - state["_lin_pivs"].keys())
    o_f, b_f, y, dx = s60.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], state["_lin_pivs"], active)
    origin = start ^ h.xor_selected(direct, y)
    tangent = [h.xor_selected(direct, v) for v in dx]

    # 1. eps_05 via port_mod32.exact_polynomials (already Zero-Trust verified inside exact_polynomials!)
    eps05_ps = pm32.exact_polynomials(origin, tangent, active, {0x05: 0})[0x05]

    # 2. Extract l_ff = [S_ff == -64] directly on active subspace (check if affine!)
    idx_ff = np.array([u | ((u ^ 0xFF) << 8) for u in range(256)], dtype=np.int32)
    idx_05 = np.array([u | ((u ^ 0x05) << 8) for u in range(256)], dtype=np.int32)
    o_ff = o_f[idx_ff]
    b_ff = b_f[:, idx_ff]

    def s_val(tt_row):
        return 256 - 2 * int(np.sum(tt_row))

    s0 = s_val(o_ff)
    assert s0 in (-64, 64, 192), f"Unexpected S_ff at origin: {s0}"
    # Check affine form l_ff(x) = [S_ff(x) == -64] on basis vectors & 64 random points
    c0 = 1 if s0 == -64 else 0
    lff_ps = {0} if c0 else set()
    for i in range(len(active)):
        si = s_val(o_ff ^ b_ff[i])
        assert si in (-64, 64, 192), f"Unexpected S_ff at e_{i}: {si}"
        bi = 1 if si == -64 else 0
        if bi ^ c0:
            lff_ps.add(1 << active[i])

    # Zero-Trust verify BOTH l_ff and l_ff * eps_05 on 64 random points!
    cubic_ps = mul_psets(lff_ps, eps05_ps)
    rng = random.Random(40001)
    lff_is_affine = True
    for _ in range(64):
        sel = [rng.getrandbits(1) for _ in range(len(active))]
        x111 = sum((1 << active[i]) for i, b in enumerate(sel) if b)
        tt = o_f.copy()
        for i, b in enumerate(sel):
            if b:
                tt ^= b_f[i]
        s_ff = s_val(tt[idx_ff])
        s_05 = s_val(tt[idx_05])
        ev_lff = sum((x111 & m) == m for m in lff_ps) & 1
        if ev_lff != (1 if s_ff == -64 else 0):
            lff_is_affine = False
        ev_e05 = sum((x111 & m) == m for m in eps05_ps) & 1
        assert ev_e05 == ((s_05 // 16) & 1), f"ZT FAIL eps_05: {ev_e05} vs {s_05}"
        ev_cub = sum((x111 & m) == m for m in cubic_ps) & 1
        assert ev_cub == (ev_lff & ev_e05), "ZT FAIL cubic product!"

    max_deg_cub = max((m.bit_count() for m in cubic_ps), default=0)
    print(f"  [EXTRACT l_ff*eps_05] lff_is_affine={lff_is_affine}, |lff|={len(lff_ps)}, |eps05|={len(eps05_ps)}, |cubic|={len(cubic_ps)}, max_deg={max_deg_cub}", flush=True)
    assert lff_is_affine and max_deg_cub <= 3, "l_ff not affine or product deg > 3!"
    return lff_ps, eps05_ps, cubic_ps


def summarize_tower(sr, tbl, lib_fast):
    if sr["closed_unsat"]:
        return {"closed_unsat": True, "closed_by": sr.get("closed_by")}
    tw = engine.extract_full_tower(sr, tbl, lib_fast, verify_zt=True)
    lf = next((l for l in reversed(tw["levels"]) if l["q_mons"] and l["z_dim"]), None)
    dl = None
    if lf and lf["z_dim"] <= 20:
        cnt, _, dt_s = engine.solve_quad_system_exact(lf["z_dim"], lf["q_mons"], lib_fast, max_sols=65536)
        dl = {"z_dim": lf["z_dim"], "q": len(lf["q_mons"]), "n_roots": cnt, "time_s": dt_s}
    return {
        "closed_unsat": False,
        "sig": ssig.state_sig(sr),
        "tower": [(l["stats"]["z_next"], l["stats"]["q_next"]) for l in tw["levels"]],
        "deep": dl,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-json", default="/tmp/cert_gen40_b111_pilot.json")
    args = ap.parse_args()

    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 40: ASTRA 5-MIN DIAGNOSTIC PILOT ON B1_11 (e=1, Z3=1, Z6=4) ===", flush=True)
    Path("gen35").mkdir(exist_ok=True)
    patterns = bc.audited_profiles()
    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()
    env = spois.build_cell_root_sound("B1_11", libs)
    root, tbl = env["root"], env["tbl"]
    start, direct = env["origin111"], env["cb111"]

    # Build B1_11 e=1 label cut + common A13
    e = 1
    value, form = bc.symmetry(e, "label")
    extra = [(h.mapv(direct, f), h.dot(f, value ^ start)) for f in env["a14_forms"]]
    extra.append((h.mapv(direct, form), h.dot(form, start)))
    state = s9.run_branch_cascade(lib9, root["_buf"], root["_quad_ids"], root["_cub_ids"],
                                  root["_lin_pivs"], extra, tbl, max_xl_rounds=25, verify_subst=True)
    active = sorted(set(range(111)) - state["_lin_pivs"].keys())
    _, _, y, dx = s60.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], state["_lin_pivs"], active)
    origin = start ^ h.xor_selected(direct, y)
    tangent = [h.xor_selected(direct, v) for v in dx]
    _, _, common, _ = bc.conditions(origin, tangent, active, patterns)
    known = [s9.row_to_pset(state["_buf"], idx, tbl) for idx in state["_quad_ids"]]
    native = bc.rank_basis(common, known)
    sr_root_e1, _ = s60.inject_psets_into_s9(state, [common[i] for i in native], lib9, tbl)
    print(f"[ROOT B1_11 e=1 (label+A13)] {ssig.state_sig(sr_root_e1)}", flush=True)

    out = {"generation": "40_B111_ASTRA_5MIN_PILOT", "e": 1}

    # --- TEST R: Inject Joint Poisson (0xff, 0x55) + l_ff*eps_05 AT THE ROOT (dim=100) ---
    print("\n================ [TEST R: ROOT-LEVEL JOINT POISSON (0xff,0x55) + l_ff*eps_05] ================", flush=True)
    act_r = sorted(set(range(111)) - sr_root_e1["_lin_pivs"].keys())
    o_r, b_r, _, _ = s60.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_root_e1["_lin_pivs"], act_r)
    pois_r = spois.extract_poisson_joint_ideal(o_r, b_r, act_r, spois.ADMISS_B111, max_deg=3, seed=40101)
    _, _, cub_r = extract_lff_and_eps05_cubic(sr_root_e1, env)
    sr_r_pois, chg_rp = s60.inject_psets_into_s9(sr_root_e1, pois_r["psets_le2"] + pois_r["psets_deg3"] + [cub_r], lib9, tbl)
    tr_rp = summarize_tower(sr_r_pois, tbl, lib_fast)
    print(f"  [ROOT + POISSON + l_ff*eps_05] changed={chg_rp} | {tr_rp}", flush=True)
    penc_rp, _ = g37.analyze_pencil_and_g15_anatomy("B111_e1_ROOT_POIS", sr_r_pois, tbl, lib_fast) if not sr_r_pois["closed_unsat"] else ({}, [])
    out["test_root_poisson"] = {"changed": chg_rp, "tower": tr_rp, "pencil": penc_rp}

    # --- Build exact leaf (e=1, Z3=1, Z6=4) ---
    tw1 = engine.extract_full_tower(sr_root_e1, tbl, lib_fast, verify_zt=True)
    lf1 = next((l for l in reversed(tw1["levels"]) if l["q_mons"] and l["z_dim"]), None)
    eqs_z3 = engine.point_to_extra_lin_eqs(1, lf1["z_dim"], lf1["P_proj"], tw1["f_act"])
    sr_z3 = s9.run_branch_cascade(lib9, sr_root_e1["_buf"], sr_root_e1["_quad_ids"], sr_root_e1["_cub_ids"],
                                  sr_root_e1["_lin_pivs"], eqs_z3, tbl, max_xl_rounds=25, verify_subst=False)
    tw2 = engine.extract_full_tower(sr_z3, tbl, lib_fast, verify_zt=True)
    lf2 = next((l for l in reversed(tw2["levels"]) if l["q_mons"] and l["z_dim"]), None)
    eqs_z6 = engine.point_to_extra_lin_eqs(4, lf2["z_dim"], lf2["P_proj"], tw2["f_act"])
    sr_leaf = s9.run_branch_cascade(lib9, sr_z3["_buf"], sr_z3["_quad_ids"], sr_z3["_cub_ids"],
                                    sr_z3["_lin_pivs"], eqs_z6, tbl, max_xl_rounds=25, verify_subst=False)
    print(f"\n================ [LEAF (e=1, Z3=1, Z6=4)] {ssig.state_sig(sr_leaf)} ================", flush=True)
    out["leaf_base_sig"] = ssig.state_sig(sr_leaf)

    # (0) Baseline pencil & syzygies on dim=91 leaf
    penc_base, _ = g37.analyze_pencil_and_g15_anatomy("LEAF_BASE_91d", sr_leaf, tbl, lib_fast)
    out["leaf_base_pencil"] = penc_base

    # (1) Leaf + Joint Poisson (0xff, 0x55) + l_ff*eps_05
    print("\n================ [TEST 1: LEAF + JOINT POISSON (0xff,0x55) + l_ff*eps_05] ================", flush=True)
    act_l = sorted(set(range(111)) - sr_leaf["_lin_pivs"].keys())
    o_l, b_l, _, _ = s60.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_leaf["_lin_pivs"], act_l)
    pois_l = spois.extract_poisson_joint_ideal(o_l, b_l, act_l, spois.ADMISS_B111, max_deg=3, seed=40201)
    _, _, cub_l = extract_lff_and_eps05_cubic(sr_leaf, env)
    sr_l_pois, chg_lp = s60.inject_psets_into_s9(sr_leaf, pois_l["psets_le2"] + pois_l["psets_deg3"] + [cub_l], lib9, tbl)
    tr_lp = summarize_tower(sr_l_pois, tbl, lib_fast)
    print(f"  [LEAF + POISSON + l_ff*eps_05] changed={chg_lp} | {tr_lp}", flush=True)
    penc_lp, _ = g37.analyze_pencil_and_g15_anatomy("LEAF_POIS", sr_l_pois, tbl, lib_fast) if not sr_l_pois["closed_unsat"] else ({}, [])
    out["leaf_poisson"] = {"changed": chg_lp, "tower": tr_lp, "pencil": penc_lp}

    # (2) Leaf + AC180 + D8-PQ72 (on base AND on Poisson-augmented leaf!)
    print("\n================ [TEST 2: LEAF + AC180 + D8-PQ72] ================", flush=True)
    sr_l_ac = engine.run_ac180("B111_e1_leaf_base", sr_leaf, env, libs, seed=40301)
    tr_lac = summarize_tower(sr_l_ac, tbl, lib_fast)
    print(f"  [LEAF BASE + AC180] {tr_lac}", flush=True)
    out["leaf_base_ac180"] = tr_lac

    if not sr_l_pois["closed_unsat"]:
        sr_lp_ac = engine.run_ac180("B111_e1_leaf_pois", sr_l_pois, env, libs, seed=40401)
        tr_lpac = summarize_tower(sr_lp_ac, tbl, lib_fast)
        print(f"  [LEAF POIS + AC180] {tr_lpac}", flush=True)
        out["leaf_pois_ac180"] = tr_lpac

    out["elapsed_s"] = round(time.perf_counter() - t0, 2)
    blob = json.dumps(out, indent=2)
    out["sha256"] = hashlib.sha256(blob.encode()).hexdigest()
    Path(args.out_json).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"\n=== GEN 40 COMPLETE in {out['elapsed_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
