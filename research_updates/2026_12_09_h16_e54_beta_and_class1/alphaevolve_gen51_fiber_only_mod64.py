#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 51 — ZERO-TRUST TEST OF CLAUDE'S FIBER-ONLY (DEG-4-GLOBAL -> DEG-3-FIBER) MOD-64 CUBICS!
Gen 50 tested 20 combos from global_cubic_new (already degree 3 globally -> already inside CG12+CG11, chg=False).
Gen 51 tests the GENUINELY FIBER-ONLY mod-64 combos (in fiber_cubic_new \ global_cubic_new),
which have DEGREE 4 GLOBALLY (so CG12+CG11 could NEVER contain them!) and ONLY drop to degree <= 3
on a fixed A14 fiber!
"""

import json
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
import alphaevolve_gen40_b111_leaf_pilot as g40
import alphaevolve_gen44_rk2_l3_close as g44
import alphaevolve_gen50_claude_mod64_cubics as g50

# Add exact sparse base_conditions needed for the 9 FIBER-ONLY (deg-4-global -> deg-3-fiber) combos!
EXTRA_BASE = {
    1: (0, {0: 63, 1: 5, 3: 61, 5: 61, 7: 2, 9: 61, 11: 2, 13: 1, 15: 63, 17: 63, 19: 1, 21: 1, 23: 63, 25: 1, 37: 2, 39: 63, 43: 63, 45: 63, 47: 1}),
    2: (0, {0: 1, 1: 59, 3: 3, 5: 2, 7: 63, 9: 3, 11: 63, 13: 63, 17: 2, 19: 61, 21: 63, 23: 1, 25: 62, 27: 1, 37: 63, 39: 1, 51: 1, 53: 1, 55: 63}),
    3: (0, {0: 1, 1: 59, 3: 3, 5: 2, 7: 63, 9: 3, 11: 63, 13: 63, 17: 2, 19: 62, 21: 63, 25: 61, 27: 1, 29: 1, 37: 63, 39: 1, 43: 1, 51: 1, 59: 63}),
    4: (0, {0: 63, 1: 5, 3: 61, 5: 61, 7: 2, 9: 61, 11: 1, 13: 2, 15: 63, 17: 63, 19: 1, 21: 1, 25: 1, 29: 63, 37: 2, 39: 63, 45: 63, 53: 63, 61: 1}),
    5: (0, {0: 63, 1: 5, 3: 62, 5: 60, 7: 1, 9: 62, 11: 1, 13: 1, 17: 62, 19: 1, 21: 4, 23: 63, 25: 1, 29: 63, 37: 1, 43: 63, 53: 63, 85: 63, 87: 1}),
    16: (85, {2: 62, 7: 1, 10: 2, 13: 1, 19: 63, 22: 1, 27: 1, 30: 62, 34: 1, 37: 63, 42: 63, 57: 63, 59: 63, 87: 1}),
    27: (17, {0: 1, 4: 62, 8: 63, 12: 1, 25: 1, 29: 63, 68: 1, 72: 1, 76: 63, 89: 63, 93: 1}),
    32: (17, {0: 1, 2: 63, 8: 62, 10: 1, 19: 1, 27: 63, 40: 1, 57: 1, 136: 1, 138: 63, 155: 1}),
    38: (51, {0: 1, 3: 62, 8: 61, 11: 3, 18: 62, 25: 1, 26: 1, 41: 63, 42: 63, 51: 1, 56: 1, 59: 63, 136: 2, 139: 62}),
    43: (51, {3: 63, 7: 1, 11: 1, 15: 63, 25: 63, 29: 1, 52: 1, 71: 63, 75: 63, 79: 1, 89: 1, 93: 63}),
    45: (51, {18: 1, 22: 63, 25: 63, 29: 1, 37: 1, 41: 1, 45: 63, 86: 1, 89: 1, 93: 63, 105: 63, 109: 1}),
    48: (51, {0: 1, 3: 63, 8: 62, 11: 1, 18: 63, 26: 1, 41: 63, 56: 1, 136: 1, 139: 63, 154: 63}),
    57: (119, {0: 62, 3: 61, 5: 3, 6: 2, 8: 2, 11: 2, 13: 62, 18: 1, 20: 63, 36: 62, 39: 1, 44: 2, 51: 63, 53: 2, 54: 1, 56: 2, 71: 63, 76: 62, 85: 63, 86: 63, 88: 62, 104: 62, 139: 62, 141: 2}),
    103: (3, {0: 1, 3: 63, 4: 63, 7: 1, 8: 63, 11: 1, 12: 1, 15: 63, 32: 63, 35: 1, 36: 1, 39: 63, 40: 1, 43: 63, 44: 63, 47: 1}),
    109: (3, {0: 1, 3: 63, 8: 63, 11: 1, 16: 63, 19: 1, 24: 1, 27: 63, 64: 63, 67: 1, 72: 1, 75: 63, 80: 1, 83: 63, 88: 63, 91: 1}),
    114: (3, {0: 1, 3: 63, 16: 63, 19: 1, 32: 63, 35: 1, 48: 1, 51: 63, 64: 63, 67: 1, 80: 1, 83: 63, 96: 1, 99: 63, 112: 63, 115: 1}),
    127: (3, {0: 1, 3: 63, 4: 63, 7: 1, 64: 63, 67: 1, 68: 1, 71: 63, 128: 63, 131: 1, 132: 1, 135: 63, 192: 1, 195: 63, 196: 63, 199: 1}),
    149: (15, {0: 1, 3: 63, 16: 63, 19: 1, 32: 63, 35: 1, 48: 1, 51: 63, 64: 63, 67: 1, 80: 1, 83: 63, 96: 1, 99: 63, 112: 63, 115: 1}),
    160: (15, {3: 63, 5: 1, 19: 1, 21: 63, 35: 1, 37: 63, 51: 63, 53: 1, 131: 1, 133: 63, 147: 63, 149: 1, 163: 63, 165: 1, 179: 1, 181: 63}),
    161: (15, {5: 63, 9: 1, 21: 1, 25: 63, 37: 1, 41: 63, 53: 63, 57: 1, 133: 1, 137: 63, 149: 63, 153: 1, 165: 63, 169: 1, 181: 1, 185: 63}),
}
g50.BASE_MOD64.update(EXTRA_BASE)

FIBER_ONLY_COMBOS = [
    [3, 16, 27],
    [2, 3, 5, 16, 32],
    [3, 5, 16, 48],
    [3, 38, 57],
    [2, 4, 5, 43, 114],
    [0, 5, 6, 45, 127],
    [2, 4, 5, 43, 149],
    [3, 109, 160],
    [1, 2, 6, 103, 161],
]


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 51: CLAUDE'S 9 FIBER-ONLY (DEG-4-GLOBAL -> DEG-3-FIBER) MOD-64 CUBICS ===", flush=True)
    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()
    out = {"generation": "51_CLAUDE_FIBER_ONLY_MOD64", "tests": {}}

    # TEST 1: B1_11 leaf91
    Path("gen35").mkdir(exist_ok=True)
    patterns = bc.audited_profiles()
    env1 = spois.build_cell_root_sound("B1_11", libs)
    root1, tbl = env1["root"], env1["tbl"]
    start1, direct1 = env1["origin111"], env1["cb111"]
    value, form = bc.symmetry(1, "label")
    extra = [(h.mapv(direct1, f), h.dot(f, value ^ start1)) for f in env1["a14_forms"]]
    extra.append((h.mapv(direct1, form), h.dot(form, start1)))
    st = s9.run_branch_cascade(lib9, root1["_buf"], root1["_quad_ids"], root1["_cub_ids"], root1["_lin_pivs"], extra, tbl, max_xl_rounds=25, verify_subst=True)
    act = sorted(set(range(111)) - st["_lin_pivs"].keys())
    _, _, y, dx = s60.build_affine_tt_basis(env1["o_tt_111"], env1["b_tt_111"], st["_lin_pivs"], act)
    _, _, common, _ = bc.conditions(start1 ^ h.xor_selected(direct1, y), [h.xor_selected(direct1, v) for v in dx], act, patterns)
    known = [s9.row_to_pset(st["_buf"], idx, tbl) for idx in st["_quad_ids"]]
    sr_r1, _ = s60.inject_psets_into_s9(st, [common[i] for i in bc.rank_basis(common, known)], lib9, tbl)
    tw1 = engine.extract_full_tower(sr_r1, tbl, lib_fast, verify_zt=True)
    lf1 = next(l for l in reversed(tw1["levels"]) if l["q_mons"] and l["z_dim"])
    sr_z3 = s9.run_branch_cascade(lib9, sr_r1["_buf"], sr_r1["_quad_ids"], sr_r1["_cub_ids"], sr_r1["_lin_pivs"],
                                  engine.point_to_extra_lin_eqs(1, lf1["z_dim"], lf1["P_proj"], tw1["f_act"]), tbl, max_xl_rounds=25, verify_subst=False)
    tw2 = engine.extract_full_tower(sr_z3, tbl, lib_fast, verify_zt=True)
    lf2 = next(l for l in reversed(tw2["levels"]) if l["q_mons"] and l["z_dim"])
    sr_leaf = s9.run_branch_cascade(lib9, sr_z3["_buf"], sr_z3["_quad_ids"], sr_z3["_cub_ids"], sr_z3["_lin_pivs"],
                                    engine.point_to_extra_lin_eqs(4, lf2["z_dim"], lf2["P_proj"], tw2["f_act"]), tbl, max_xl_rounds=25, verify_subst=False)
    sig_b = ssig.state_sig(sr_leaf)
    act_l = sorted(set(range(111)) - sr_leaf["_lin_pivs"].keys())
    o_l, b_l, _, _ = s60.build_affine_tt_basis(env1["o_tt_111"], env1["b_tt_111"], sr_leaf["_lin_pivs"], act_l)
    ps_fo = g50.extract_mod64_combos(o_l, b_l, act_l, FIBER_ONLY_COMBOS, seed=51001)
    sr_a, chg = s60.inject_psets_into_s9(sr_leaf, ps_fo, lib9, tbl)
    out["tests"]["B1_11_leaf91"] = {"before": sig_b, "n_inj": len(ps_fo), "changed": chg, "after": g40.summarize_tower(sr_a, tbl, lib_fast)}
    print(f"  *** [B1_11 leaf91 FIBER-ONLY MOD64] before={sig_b} -> chg={chg} -> {out['tests']['B1_11_leaf91']['after']} ***", flush=True)

    # TEST 2: B0_11 e=29 beta
    beta_rows, _, _ = apo.profiles()
    env0 = spois.build_cell_root_sound("B0_11", libs)
    sr_L0, _ = s60.inject_psets_into_s9(env0["root"], [engine.L_B011_PSET], lib9, tbl)
    env_b011 = {**env0, "root": sr_L0}
    cb0, orig0 = env0["cb111"], env0["origin111"]
    ell0_mask = h.mask([1, 9, 15, 28])
    ps_ell0 = {1 << i for i, v in enumerate(cb0) if (v & ell0_mask).bit_count() & 1} | ({0} if (orig0 & ell0_mask).bit_count() & 1 else set())
    sr_29 = spois.fix_a14_fiber(env_b011, 29, lib9)
    sr_29, _ = s60.inject_psets_into_s9(sr_29, [ps_ell0], lib9, tbl)
    m32_t = {z: next(iter({(int(r[ci]) // 16) & 1 for r in beta_rows})) for ci, z in enumerate(h.reps[1:], start=1) if len({(int(r[ci]) // 16) & 1 for r in beta_rows}) == 1}
    sr_29, _ = g44.inject_mod32_quads(sr_29, env_b011, m32_t, lib9)
    f_e = sorted(i for i in range(111) if i not in sr_29["_lin_pivs"])
    o_e, b_e, _, _ = s60.build_affine_tt_basis(env_b011["o_tt_111"], env_b011["b_tt_111"], sr_29["_lin_pivs"], f_e)
    pois = spois.extract_poisson_joint_ideal(o_e, b_e, f_e, {(128, 0)}, max_deg=3, seed=51200)
    sr_29, _ = s60.inject_psets_into_s9(sr_29, pois["psets_le2"] + pois["psets_deg3"], lib9, tbl)
    sig_b2 = ssig.state_sig(sr_29)
    act_2 = sorted(set(range(111)) - sr_29["_lin_pivs"].keys())
    o_2, b_2, _, _ = s60.build_affine_tt_basis(env_b011["o_tt_111"], env_b011["b_tt_111"], sr_29["_lin_pivs"], act_2)
    ps_fo2 = g50.extract_mod64_combos(o_2, b_2, act_2, FIBER_ONLY_COMBOS, seed=51201)
    sr_2a, chg2 = s60.inject_psets_into_s9(sr_29, ps_fo2, lib9, tbl)
    out["tests"]["B0_11_e29_beta"] = {"before": sig_b2, "n_inj": len(ps_fo2), "changed": chg2, "after": g40.summarize_tower(sr_2a, tbl, lib_fast)}
    print(f"  *** [B0_11 e=29 beta FIBER-ONLY MOD64] before={sig_b2} -> chg={chg2} -> {out['tests']['B0_11_e29_beta']['after']} ***", flush=True)

    out["elapsed_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen51_fiber_only_mod64.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 51 DONE in {out['elapsed_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
