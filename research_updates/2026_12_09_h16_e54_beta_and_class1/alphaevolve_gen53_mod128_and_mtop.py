#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 53 — TWO DECISIVE 1-MINUTE TESTS FROM CLAUDE:
1. Test Claude's 3 mod-128 cubic_on_fiber_combos ([20], [15, 23], [15, 35]) on:
   - B1_11 leaf91 (dim=91, q=20, c=364)
   - B0_11 e=29 beta (dim=97, q=20, c=370)
   with full Zero-Trust 64-pt direct TT verification + s9 injection!
2. Measure exact degree-3 top-part rank deficiency `dim ker(M_top^T) - z0` on B0_11 e=43:
   - D2 (dim=79, q=80, c=311)
   - D3 (dim=76, q=84, c=307)
   - D4 (dim=68, q=203, c=232)
   to decide immediately whether Amortized Macaulay at D2, D3, or D4 gives massive drops!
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


# Exact sparse (a, {z: y_z}) for j=15, 20, 23, 35 from Claude's mod128_walsh_conditions.json
BASE_MOD128 = {
    15: (17, {0: 1, 2: 126, 4: 126, 6: 2, 34: 1, 36: 2, 38: 126, 68: 1, 70: 126, 102: 1}),
    20: (17, {0: 1, 2: 126, 8: 126, 10: 2, 34: 1, 40: 2, 42: 126, 136: 1, 138: 126, 170: 1}),
    23: (17, {0: 1, 4: 126, 8: 126, 12: 2, 68: 1, 72: 2, 76: 126, 136: 1, 140: 126, 204: 1}),
    35: (51, {0: 1, 4: 126, 8: 126, 12: 2, 68: 1, 72: 2, 76: 126, 136: 1, 140: 126, 204: 1}),
}
MOD128_COMBOS = [[20], [15, 23], [15, 35]]


def extract_mod128_combos(o_f, b_f, active, combos, seed=53001):
    """Zero-Trust extract exact degree-<=3 Boolean polynomials for each mod-128 combo."""
    D = len(active)
    used_js = sorted({j for c in combos for j in c})
    j_to_idx = {j: idx for idx, j in enumerate(used_js)}
    needed_az = sorted({(BASE_MOD128[j][0], z) for j in used_js for z in BASE_MOD128[j][1]})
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
        a_val, y_dict = BASE_MOD128[j]
        for z, yv in y_dict.items():
            Y_mat[j_to_idx[j], az_to_i[(a_val, z)]] = yv

    n_c = len(combos)
    C_mat = np.zeros((n_c, len(used_js)), dtype=np.uint8)
    for ci, combo in enumerate(combos):
        for j in combo:
            C_mat[ci, j_to_idx[j]] ^= 1

    def eval_combos_batch(W_batch):
        wts = np.bitwise_count(W_batch).sum(axis=2, dtype=np.int32)
        g_vals = 256 - 2 * wts
        sums = g_vals @ Y_mat.T
        bits_j = ((sums % 128) >= 64).astype(np.uint8)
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
    print(f"  [CLAUDE MOD-128 ZT-64pt] verified={len(verified)}/{n_c} (failed={failed}), degs={degs}", flush=True)
    return [p for p in verified if p]


def measure_mtop_rank(label, sr, tbl):
    """Exact F_2 rank of M_top (pure degree-3 part of XL3 = cubics U {x_j * q_i})."""
    t0 = time.perf_counter()
    f_act = sorted(i for i in range(111) if i not in sr["_lin_pivs"])
    D = len(f_act)
    q_psets = [spois.s9.row_to_pset(sr["_buf"], pid, tbl) for pid in sr["_quad_ids"]]
    c_psets = [spois.s9.row_to_pset(sr["_buf"], pid, tbl) for pid in sr["_cub_ids"]]

    mon3_id = {}
    rows_top = []
    z0_count = 0

    def get_id(m):
        idx = mon3_id.get(m)
        if idx is None:
            idx = len(mon3_id)
            mon3_id[m] = idx
        return idx

    for pset in c_psets:
        rmask = 0
        for m in pset:
            if m.bit_count() == 3:
                rmask |= (1 << get_id(m))
        if rmask == 0:
            z0_count += 1
        rows_top.append(rmask)

    q_deg2_lists = [[m for m in pset if m.bit_count() == 2] for pset in q_psets]
    for q_d2 in q_deg2_lists:
        for v in f_act:
            vbit = 1 << v
            rmask = 0
            for m in q_d2:
                if (m & vbit) == 0:
                    rmask |= (1 << get_id(m | vbit))
            if rmask == 0:
                z0_count += 1
            rows_top.append(rmask)

    n_rows = len(rows_top)
    n_cols3 = len(mon3_id)

    pivots = {}
    for r in rows_top:
        x = r
        while x:
            p = x.bit_length() - 1
            pv = pivots.get(p)
            if pv is not None:
                x ^= pv
            else:
                pivots[p] = x
                break
    rk_top = len(pivots)
    ker_dim = n_rows - rk_top
    useful_drops = ker_dim - z0_count
    dt = round(time.perf_counter() - t0, 2)
    info = {
        "label": label,
        "D": D,
        "q": len(q_psets),
        "c": len(c_psets),
        "n_rows_xl3": n_rows,
        "n_cols_deg3": n_cols3,
        "rank_M_top": rk_top,
        "dim_ker_M_top_T": ker_dim,
        "z0_empty_top": z0_count,
        "useful_deg3_drops": useful_drops,
        "time_s": dt,
    }
    print(f"  [M_TOP {label}] D={D}, q={len(q_psets)}, c={len(c_psets)} | "
          f"rows={n_rows} x cols3={n_cols3} | rk={rk_top} | "
          f"dim_ker={ker_dim}, z0={z0_count} -> *** useful_drops={useful_drops} *** ({dt}s)", flush=True)
    return info


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 53: MOD-128 CUBICS + M_TOP RANK DEFICIENCY (D2, D3, D4) ===", flush=True)
    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()
    out = {"mod128": {}, "m_top": []}

    # PART 1A: B1_11 leaf91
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
    ps_128 = extract_mod128_combos(o_l, b_l, act_l, MOD128_COMBOS, seed=53001)
    sr_a, chg = s60.inject_psets_into_s9(sr_leaf, ps_128, lib9, tbl)
    out["mod128"]["B1_11_leaf91"] = {"before": sig_b, "n_inj": len(ps_128), "changed": chg, "after": g40.summarize_tower(sr_a, tbl, lib_fast)}
    print(f"  *** [B1_11 leaf91 MOD-128] before={sig_b} -> chg={chg} -> {out['mod128']['B1_11_leaf91']['after']} ***", flush=True)

    # PART 1B: B0_11 e=29 beta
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
    pois = spois.extract_poisson_joint_ideal(o_e, b_e, f_e, {(128, 0)}, max_deg=3, seed=53200)
    sr_29, _ = s60.inject_psets_into_s9(sr_29, pois["psets_le2"] + pois["psets_deg3"], lib9, tbl)
    sig_b2 = ssig.state_sig(sr_29)
    act_2 = sorted(set(range(111)) - sr_29["_lin_pivs"].keys())
    o_2, b_2, _, _ = s60.build_affine_tt_basis(env_b011["o_tt_111"], env_b011["b_tt_111"], sr_29["_lin_pivs"], act_2)
    ps_128_2 = extract_mod128_combos(o_2, b_2, act_2, MOD128_COMBOS, seed=53201)
    sr_2a, chg2 = s60.inject_psets_into_s9(sr_29, ps_128_2, lib9, tbl)
    out["mod128"]["B0_11_e29_beta"] = {"before": sig_b2, "n_inj": len(ps_128_2), "changed": chg2, "after": g40.summarize_tower(sr_2a, tbl, lib_fast)}
    print(f"  *** [B0_11 e=29 beta MOD-128] before={sig_b2} -> chg={chg2} -> {out['mod128']['B0_11_e29_beta']['after']} ***", flush=True)

    # PART 2: Measure M_top rank deficiency on B0_11 e=43 D2, D3, D4!
    print("\n  [PART 2] Measuring M_top rank deficiency on B0_11 e=43 D2, D3, D4...", flush=True)
    sr43 = spois.fix_a14_fiber(env_b011, 43, lib9)
    sr43, _ = s60.inject_psets_into_s9(sr43, [ps_ell0], lib9, tbl)
    _, gamma_rows, _ = apo.profiles()
    gamma_targets = {z: (int(gamma_rows[0, ci]) // 16) & 1 for ci, z in enumerate(h.reps[1:], start=1)}
    sr43, _ = g44.inject_mod32_quads(sr43, env_b011, gamma_targets, lib9)
    f43 = sorted(i for i in range(111) if i not in sr43["_lin_pivs"])
    o43, b43, _, _ = s60.build_affine_tt_basis(env_b011["o_tt_111"], env_b011["b_tt_111"], sr43["_lin_pivs"], f43)
    pois43 = spois.extract_poisson_joint_ideal(o43, b43, f43, {(0, 64)}, max_deg=3, seed=44043)
    sr43, _ = s60.inject_psets_into_s9(sr43, pois43["psets_le2"] + pois43["psets_deg3"], lib9, tbl)
    sr43 = engine.run_ac180("G53_e43", sr43, env_b011, libs, seed=44543)

    for lvl_name, target_root in [("D0", 0), ("D1", 8), ("D2", 5), ("D3", 1), ("D4", 9)]:
        _, bt = g44.pick_best_branching_subtower(sr43, tbl, lib_fast)
        use_r = target_root if target_root in bt["roots"] else bt["roots"][0]
        eqs = engine.point_to_extra_lin_eqs(use_r, bt["z_dim"], bt["P_proj"], bt["f_act"])
        sr43 = s9.run_branch_cascade(lib9, sr43["_buf"], sr43["_quad_ids"], sr43["_cub_ids"], sr43["_lin_pivs"], eqs, tbl, max_xl_rounds=80, verify_subst=False)
        if lvl_name in ("D2", "D3", "D4"):
            out["m_top"].append(measure_mtop_rank(f"e43_{lvl_name}_r{use_r}", sr43, tbl))

    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen53_mod128_and_mtop.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 53 DONE in {out['total_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
