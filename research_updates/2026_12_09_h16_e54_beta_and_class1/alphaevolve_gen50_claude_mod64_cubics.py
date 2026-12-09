#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 50 — ZERO-TRUST TEST OF CLAUDE'S MOD-64 CUBICS!
Tests exact mod-64 cubic combinations from Claude's mod64_walsh_conditions.json:
  B_j = 1 iff ((sum_z y[z] * g_z(a) - target) mod 64) >= 32  (bit 5)
  Equation: XOR_{j in combo} B_j = 0  (exact degree <= 3 on every fixed A14 fiber!)
Every extracted polynomial is Zero-Trust verified on 64 random subspace points directly
against the integer sum mod 64 BEFORE injection into s9 on:
  1. B1_11 (e=1, Z3=1, Z6=4) dim=91 leaf
  2. B0_11 Class I e=29 beta & gamma
  3. B0_00, K=1 e=1
"""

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

# Exact sparse base_conditions (j -> (a, {z: y_val})) verbatim from Claude's mod64_walsh_conditions.json
BASE_MOD64 = {
    0: (0, {0: 63, 1: 5, 3: 60, 5: 61, 7: 3, 9: 62, 11: 2, 13: 2, 15: 62, 17: 63, 19: 1, 21: 1, 23: 63, 25: 1, 27: 63, 29: 63, 31: 1}),
    6: (0, {0: 63, 1: 5, 3: 62, 5: 61, 9: 60, 11: 2, 13: 2, 17: 63, 19: 1, 21: 1, 25: 1, 27: 63, 37: 3, 43: 63, 45: 62, 53: 63, 91: 1}),
    11: (85, {0: 63, 2: 4, 5: 2, 10: 61, 13: 61, 15: 1, 19: 63, 22: 1, 25: 63, 27: 1, 30: 63, 34: 62, 37: 62, 42: 2, 45: 2}),
    13: (85, {0: 63, 2: 2, 5: 2, 7: 63, 13: 63, 22: 63, 34: 63, 37: 63, 39: 1, 54: 1}),
    19: (17, {0: 63, 2: 1, 4: 1, 6: 63, 8: 1, 10: 63, 12: 63, 14: 1, 19: 63, 21: 63, 23: 1, 25: 63, 27: 1, 29: 1, 31: 63}),
    20: (17, {0: 1, 2: 62, 4: 63, 6: 1, 8: 63, 10: 1, 12: 1, 14: 63, 34: 1, 36: 1, 38: 63, 40: 1, 42: 63, 44: 63, 46: 1}),
    24: (17, {0: 1, 2: 63, 4: 62, 6: 1, 8: 63, 10: 1, 12: 1, 14: 63, 36: 1, 68: 1, 70: 63, 72: 1, 74: 63, 76: 63, 78: 1}),
    26: (17, {0: 63, 2: 1, 4: 1, 8: 1, 10: 63, 19: 63, 21: 1, 25: 63, 27: 1, 36: 63, 53: 63, 72: 63, 74: 1, 89: 1, 91: 63}),
    28: (17, {0: 1, 2: 62, 4: 63, 6: 1, 8: 63, 10: 1, 34: 1, 36: 1, 38: 63, 40: 1, 42: 63, 72: 1, 74: 63, 104: 63, 106: 1}),
    29: (17, {0: 1, 2: 63, 4: 62, 6: 1, 8: 63, 12: 1, 36: 1, 40: 1, 44: 63, 68: 1, 70: 63, 72: 1, 76: 63, 104: 63, 108: 1}),
    31: (17, {0: 1, 2: 63, 4: 63, 6: 1, 8: 62, 10: 1, 12: 1, 14: 63, 40: 1, 72: 1, 104: 63, 136: 1, 138: 63, 140: 63, 142: 1}),
    34: (17, {0: 1, 2: 63, 4: 63, 8: 62, 10: 1, 12: 1, 36: 1, 40: 1, 44: 63, 72: 1, 74: 63, 136: 1, 138: 63, 140: 63, 172: 1}),
    35: (51, {0: 63, 3: 63, 4: 1, 7: 1, 8: 1, 11: 1, 12: 63, 15: 63, 18: 63, 21: 1, 22: 63, 25: 1, 26: 63, 29: 63, 30: 1, 37: 62, 41: 62, 45: 2}),
    39: (51, {0: 63, 3: 1, 4: 1, 8: 1, 12: 63, 18: 63, 22: 1, 26: 1, 30: 63, 38: 63, 42: 63, 46: 1, 52: 63, 56: 63, 60: 1}),
    42: (51, {0: 1, 3: 63, 4: 63, 8: 61, 11: 1, 12: 2, 18: 63, 21: 63, 22: 2, 25: 1, 26: 63, 37: 1, 41: 62, 52: 1, 72: 1, 75: 63, 89: 63, 90: 1, 105: 2, 136: 2, 140: 62}),
    65: (119, {0: 1, 5: 63, 8: 62, 13: 1, 20: 63, 28: 1, 73: 63, 88: 1, 136: 1, 141: 63, 156: 63}),
    67: (1, {0: 1, 2: 63, 4: 63, 6: 1, 8: 63, 10: 1, 12: 1, 14: 63, 16: 63, 18: 1, 20: 1, 22: 63, 24: 1, 26: 63, 28: 63, 30: 1}),
    68: (1, {0: 1, 2: 63, 4: 63, 6: 1, 8: 63, 10: 1, 12: 1, 14: 63, 32: 63, 34: 1, 36: 1, 38: 63, 40: 1, 42: 63, 44: 63, 46: 1}),
    69: (1, {0: 1, 2: 63, 4: 63, 6: 1, 16: 63, 18: 1, 20: 1, 22: 63, 32: 63, 34: 1, 36: 1, 38: 63, 48: 1, 50: 63, 52: 63, 54: 1}),
    70: (1, {0: 1, 2: 63, 8: 63, 10: 1, 16: 63, 18: 1, 24: 1, 26: 63, 32: 63, 34: 1, 40: 1, 42: 63, 48: 1, 50: 63, 56: 63, 58: 1}),
    71: (1, {0: 1, 4: 63, 8: 63, 12: 1, 16: 63, 20: 1, 24: 1, 28: 63, 32: 63, 36: 1, 40: 1, 44: 63, 48: 1, 52: 63, 56: 63, 60: 1}),
    72: (1, {0: 1, 2: 63, 4: 63, 6: 1, 8: 63, 10: 1, 12: 1, 14: 63, 64: 63, 66: 1, 68: 1, 70: 63, 72: 1, 74: 63, 76: 63, 78: 1}),
    73: (1, {0: 1, 2: 63, 4: 63, 6: 1, 16: 63, 18: 1, 20: 1, 22: 63, 64: 63, 66: 1, 68: 1, 70: 63, 80: 1, 82: 63, 84: 63, 86: 1}),
    75: (1, {0: 1, 4: 63, 8: 63, 12: 1, 16: 63, 20: 1, 24: 1, 28: 63, 64: 63, 68: 1, 72: 1, 76: 63, 80: 1, 84: 63, 88: 63, 92: 1}),
    76: (1, {0: 1, 2: 63, 4: 63, 6: 1, 32: 63, 34: 1, 36: 1, 38: 63, 64: 63, 66: 1, 68: 1, 70: 63, 96: 1, 98: 63, 100: 63, 102: 1}),
    77: (1, {0: 1, 2: 63, 8: 63, 10: 1, 32: 63, 34: 1, 40: 1, 42: 63, 64: 63, 66: 1, 72: 1, 74: 63, 96: 1, 98: 63, 104: 63, 106: 1}),
    78: (1, {0: 1, 4: 63, 8: 63, 12: 1, 32: 63, 36: 1, 40: 1, 44: 63, 64: 63, 68: 1, 72: 1, 76: 63, 96: 1, 100: 63, 104: 63, 108: 1}),
    87: (1, {0: 1, 2: 63, 8: 63, 10: 1, 32: 63, 34: 1, 40: 1, 42: 63, 128: 63, 130: 1, 136: 1, 138: 63, 160: 1, 162: 63, 168: 63, 170: 1}),
    94: (1, {0: 1, 4: 63, 8: 63, 12: 1, 64: 63, 68: 1, 72: 1, 76: 63, 128: 63, 132: 1, 136: 1, 140: 63, 192: 1, 196: 63, 200: 63, 204: 1}),
    129: (3, {0: 1, 4: 63, 8: 63, 12: 1, 64: 63, 68: 1, 72: 1, 76: 63, 128: 63, 132: 1, 136: 1, 140: 63, 192: 1, 196: 63, 200: 63, 204: 1}),
}

COMBOS_20 = [
    [76], [87], [94], [129],
    [0, 19], [6, 26], [11, 29], [31, 35], [20, 39], [34, 42], [13, 65],
    [20, 68], [11, 69], [31, 70], [67, 71], [24, 72], [34, 73], [20, 75], [28, 77], [11, 78],
]


def extract_mod64_combos(o_f, b_f, active, combos, seed=50001):
    """
    Zero-Trust extract exact degree-<=3 Boolean polynomials for each mod-64 combo:
      XOR_{j in combo} (((sum_z y_j[z] * g_z(a_j)) mod 64) >= 32) == 0
    """
    D = len(active)
    used_js = sorted({j for c in combos for j in c})
    j_to_idx = {j: idx for idx, j in enumerate(used_js)}
    needed_az = sorted({(BASE_MOD64[j][0], z) for j in used_js for z in BASE_MOD64[j][1]})
    az_to_i = {az: idx for idx, az in enumerate(needed_az)}
    K = len(needed_az)

    o_w = np.zeros((K, 4), dtype=np.uint64)
    b_w = np.zeros((D, K, 4), dtype=np.uint64)
    bit_pos = np.arange(64, dtype=np.uint64)
    for k_idx, (a_val, z_val) in enumerate(needed_az):
        lin_a = np.array([((u & a_val).bit_count() & 1) for u in range(256)], dtype=np.uint8)
        idx_u = np.array([u | ((u ^ z_val) << 8) for u in range(256)], dtype=np.int32)
        ok = (o_f[idx_u] ^ lin_a).reshape(4, 64)
        o_w[k_idx] = (ok.astype(np.uint64) << bit_pos[None, :]).sum(axis=1)
        bk = b_f[:, idx_u].reshape(D, 4, 64)
        b_w[:, k_idx] = (bk.astype(np.uint64) << bit_pos[None, None, :]).sum(axis=2)

    Y_mat = np.zeros((len(used_js), K), dtype=np.int32)
    for j in used_js:
        a_val, y_dict = BASE_MOD64[j]
        for z, yv in y_dict.items():
            Y_mat[j_to_idx[j], az_to_i[(a_val, z)]] = yv

    # Combo parity matrix C_mat (n_combos, len(used_js))
    n_c = len(combos)
    C_mat = np.zeros((n_c, len(used_js)), dtype=np.uint8)
    for ci, combo in enumerate(combos):
        for j in combo:
            C_mat[ci, j_to_idx[j]] ^= 1

    def eval_combos_batch(W_batch):
        wts = np.bitwise_count(W_batch).sum(axis=2, dtype=np.int32)
        g_vals = 256 - 2 * wts
        sums = g_vals @ Y_mat.T  # (B, len(used_js))
        bits_j = ((sums % 64) >= 32).astype(np.uint8)
        return ((bits_j.astype(np.uint16) @ C_mat.T.astype(np.uint16)) & 1).astype(np.uint8)

    f0 = eval_combos_batch(o_w[None, :, :])[0]
    W1 = o_w[None, :, :] ^ b_w
    f1 = eval_combos_batch(W1)
    c1 = f1 ^ f0[None, :]

    c2 = np.zeros((D, D, n_c), dtype=np.uint8)
    for i in range(D):
        if i + 1 >= D:
            continue
        W2 = W1[i][None, :, :] ^ b_w[i + 1:]
        f2 = eval_combos_batch(W2)
        c2[i, i + 1:] = f2 ^ f1[i][None, :] ^ f1[i + 1:] ^ f0[None, :]

    psets = [set() for _ in range(n_c)]
    for ci in range(n_c):
        if f0[ci]:
            psets[ci].add(0)
        for i in range(D):
            if c1[i, ci]:
                psets[ci].add(1 << active[i])
            for j in range(i + 1, D):
                if c2[i, j, ci]:
                    psets[ci].add((1 << active[i]) | (1 << active[j]))

    for i in range(D):
        for j in range(i + 1, D):
            if j + 1 >= D:
                continue
            base_ij = W1[i] ^ b_w[j]
            W3 = base_ij[None, :, :] ^ b_w[j + 1:]
            f3 = eval_combos_batch(W3)
            c3 = (
                f3
                ^ c2[i, j][None, :]
                ^ c2[i, j + 1:]
                ^ c2[j, j + 1:]
                ^ c1[i][None, :]
                ^ c1[j][None, :]
                ^ c1[j + 1:]
                ^ f0[None, :]
            )
            nz_k, nz_ci = np.nonzero(c3)
            m_ij = (1 << active[i]) | (1 << active[j])
            for kk, ci in zip(nz_k.tolist(), nz_ci.tolist()):
                psets[ci].add(m_ij | (1 << active[j + 1 + kk]))

    # Zero-Trust verify on 64 random subspace points!
    rng = random.Random(seed)
    W_rand = np.zeros((64, K, 4), dtype=np.uint64)
    x_masks = []
    for r in range(64):
        sel = [rng.getrandbits(1) for _ in range(D)]
        x_masks.append(sum((1 << active[i]) for i, bit in enumerate(sel) if bit))
        w = o_w.copy()
        for i, bit in enumerate(sel):
            if bit:
                w ^= b_w[i]
        W_rand[r] = w
    true_bits = eval_combos_batch(W_rand)
    verified = []
    failed = []
    for ci in range(n_c):
        ps = psets[ci]
        ok = all((sum((x_masks[r] & m) == m for m in ps) & 1) == int(true_bits[r, ci]) for r in range(64))
        if ok:
            verified.append(ps)
        else:
            failed.append(ci)
    degs = [max((m.bit_count() for m in ps), default=0) for ps in verified]
    print(f"  [CLAUDE MOD-64 ZT-64pt] verified={len(verified)}/{n_c} (failed={failed}), degs={degs}", flush=True)
    return [p for p in verified if p]


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 50: CLAUDE'S MOD-64 CUBICS ZERO-TRUST TEST ===", flush=True)
    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()
    out = {"generation": "50_CLAUDE_MOD64_CUBICS", "tests": {}}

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
    ps_64 = extract_mod64_combos(o_l, b_l, act_l, COMBOS_20, seed=50001)
    sr_a, chg = s60.inject_psets_into_s9(sr_leaf, ps_64, lib9, tbl)
    out["tests"]["B1_11_leaf91"] = {"before": sig_b, "n_inj": len(ps_64), "changed": chg, "after": g40.summarize_tower(sr_a, tbl, lib_fast)}
    print(f"  *** [B1_11 leaf91] before={sig_b} -> chg={chg} -> {out['tests']['B1_11_leaf91']['after']} ***", flush=True)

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
    pois = spois.extract_poisson_joint_ideal(o_e, b_e, f_e, {(128, 0)}, max_deg=3, seed=50200)
    sr_29, _ = s60.inject_psets_into_s9(sr_29, pois["psets_le2"] + pois["psets_deg3"], lib9, tbl)
    sig_b2 = ssig.state_sig(sr_29)
    act_2 = sorted(set(range(111)) - sr_29["_lin_pivs"].keys())
    o_2, b_2, _, _ = s60.build_affine_tt_basis(env_b011["o_tt_111"], env_b011["b_tt_111"], sr_29["_lin_pivs"], act_2)
    ps_64_2 = extract_mod64_combos(o_2, b_2, act_2, COMBOS_20, seed=50201)
    sr_2a, chg2 = s60.inject_psets_into_s9(sr_29, ps_64_2, lib9, tbl)
    out["tests"]["B0_11_e29_beta"] = {"before": sig_b2, "n_inj": len(ps_64_2), "changed": chg2, "after": g40.summarize_tower(sr_2a, tbl, lib_fast)}
    print(f"  *** [B0_11 e=29 beta] before={sig_b2} -> chg={chg2} -> {out['tests']['B0_11_e29_beta']['after']} ***", flush=True)

    out["elapsed_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen50_claude_mod64.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 50 DONE in {out['elapsed_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
