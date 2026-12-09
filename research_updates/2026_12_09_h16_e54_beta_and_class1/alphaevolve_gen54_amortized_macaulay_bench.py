#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 54 — AMORTIZED MACAULAY BENCHMARK ON B0_11 e=43 (D1->D2 & D4->D5)!
Tests Claude's Amortized Macaulay algorithm directly on sibling leaves that differ ONLY by
constant bits `eps` in the fixed linear forms `P_proj * x = eps`:
  1. Compute exact left kernel {lambda_k : lambda_k * M_top == 0} ONCE on the shared degree-3 top part
     in the reduced free variables X_free (D_child = D_parent - z_dim).
  2. For each sibling leaf `eps_r`:
     - Substitute `x_piv = ell(x_free) + eps_r` into parent quadratics & cubics.
     - Evaluate each drop `XOR_{row in lambda_k} row(eps_r)` (guaranteed degree <= 2!) and verify 0 deg-3 leakage!
     - Run fast degree-<=2 RREF (<= C(D_child,2)+D_child+1 cols) to count immediate 1=0 closures,
       new linear equations, and new quadratic equations!
  3. Compare wall-clock time & closure rate directly against `s9.run_branch_cascade` on the exact same siblings!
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
import audit_profile_and_overlap as apo
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen44_rk2_l3_close as g44


def build_pivot_substitution(P_proj, f_act):
    """
    Given linear forms P_proj (z_dim x D_act) over F_2 on active vars f_act,
    RREF P_proj to express `z_dim` pivot vars in terms of `D_free = D_act - z_dim` free vars + eps:
      x_{piv[i]} = sum_{j in free} sub_mask[i, j] * x_{free[j]} + eps_lin[i]
    Returns: piv_vars, free_vars, sub_expr_masks (list of int masks over free_pos 0..D_free-1),
             eps_lin_masks (list of int masks over original z_dim bits 0..z_dim-1).
    """
    z_dim = len(P_proj)
    D_act = len(f_act)
    # Augmented matrix [P_proj | I_{z_dim}]
    rows = []
    for i in range(z_dim):
        r_var = 0
        for j in range(D_act):
            if int(P_proj[i, j]) & 1:
                r_var |= (1 << j)
        rows.append([r_var, 1 << i])

    piv_cols = []
    piv_row = 0
    for col in range(D_act):
        found = None
        for r in range(piv_row, z_dim):
            if (rows[r][0] >> col) & 1:
                found = r
                break
        if found is None:
            continue
        rows[piv_row], rows[found] = rows[found], rows[piv_row]
        for r in range(z_dim):
            if r != piv_row and ((rows[r][0] >> col) & 1):
                rows[r][0] ^= rows[piv_row][0]
                rows[r][1] ^= rows[piv_row][1]
        piv_cols.append(col)
        piv_row += 1

    assert len(piv_cols) == z_dim, f"Expected rank {z_dim}, got {len(piv_cols)}"
    piv_set = set(piv_cols)
    free_cols = [c for c in range(D_act) if c not in piv_set]
    free_pos = {c: idx for idx, c in enumerate(free_cols)}

    # For each active col c in 0..D_act-1:
    # var_expr[c] = (free_bitmask_list_of_1bit_masks, eps_mask_for_const)
    var_free_bits = {}
    var_eps_mask = {}
    for idx, c in enumerate(free_cols):
        var_free_bits[f_act[c]] = [1 << idx]
        var_eps_mask[f_act[c]] = 0
    for r_idx, pcol in enumerate(piv_cols):
        rv, re = rows[r_idx]
        rv_no_piv = rv ^ (1 << pcol)
        fb = []
        tmp = rv_no_piv
        while tmp:
            lb = tmp & -tmp
            c = lb.bit_length() - 1
            fb.append(1 << free_pos[c])
            tmp ^= lb
        var_free_bits[f_act[pcol]] = fb
        var_eps_mask[f_act[pcol]] = re

    return free_cols, var_free_bits, var_eps_mask


def subst_pset_fast(pset, var_free_bits, var_eps_mask, z_root):
    """
    Substitute x_v = XOR(free_bits[v]) XOR parity(eps_mask[v] & z_root) into multilinear polynomial pset.
    Returns set of bitmasks over 0..D_free-1 (0 = constant 1).
    """
    out = set()
    # Precompute per-var tuple of terms (0 for const 1 if present, plus 1<<idx for each free var)
    for m in pset:
        if m == 0:
            out ^= {0}
            continue
        # Decode active vars in m (at most 3!)
        terms_list = []
        tmp = m
        while tmp:
            lb = tmp & -tmp
            v = lb.bit_length() - 1
            tmp ^= lb
            fb = var_free_bits[v]
            c_bit = (var_eps_mask[v] & z_root).bit_count() & 1
            if c_bit:
                terms_list.append(fb + [0])
            else:
                terms_list.append(fb)
        if len(terms_list) == 1:
            for a in terms_list[0]:
                out ^= {a}
        elif len(terms_list) == 2:
            t0, t1 = terms_list
            for a in t0:
                for b in t1:
                    out ^= {a | b}
        else:
            t0, t1, t2 = terms_list
            for a in t0:
                for b in t1:
                    ab = a | b
                    for c in t2:
                        out ^= {ab | c}
    return out


def subst_top_deg3_only(pset, var_free_bits):
    """Pure degree-3 homogeneous part after linear substitution (INDEPENDENT of z_root!)."""
    out = set()
    for m in pset:
        if m.bit_count() != 3:
            continue
        vs = []
        tmp = m
        while tmp:
            lb = tmp & -tmp
            vs.append(lb.bit_length() - 1)
            tmp ^= lb
        t0, t1, t2 = var_free_bits[vs[0]], var_free_bits[vs[1]], var_free_bits[vs[2]]
        for a in t0:
            for b in t1:
                if a == b:
                    continue
                ab = a | b
                for c in t2:
                    if (ab & c) == 0:
                        out ^= {ab | c}
    return out


def subst_top_deg2_only(pset, var_free_bits):
    """Pure degree-2 homogeneous part after linear substitution (INDEPENDENT of z_root!)."""
    out = set()
    for m in pset:
        if m.bit_count() != 2:
            continue
        lb1 = m & -m
        v1 = lb1.bit_length() - 1
        v2 = (m ^ lb1).bit_length() - 1
        t0, t1 = var_free_bits[v1], var_free_bits[v2]
        for a in t0:
            for b in t1:
                if a != b:
                    out ^= {a | b}
    return out


def amortized_macaulay_bench(label, sr_parent, bt, tbl, lib9, max_leaves=16):
    """
    1. Build shared M_top ONCE for all sibling leaves of `bt`.
    2. Extract exact left kernel {lambda_k : lambda_k * M_top == 0}.
    3. Specialize on `max_leaves` sibling roots and run degree-<=2 RREF!
    4. Compare directly against `s9.run_branch_cascade` on the same leaves!
    """
    t0 = time.perf_counter()
    f_act = bt["f_act"]
    z_dim = bt["z_dim"]
    roots = bt["roots"][:max_leaves]
    free_cols, var_free_bits, var_eps_mask = build_pivot_substitution(bt["P_proj"], f_act)
    D_free = len(free_cols)

    q_psets = [spois.s9.row_to_pset(sr_parent["_buf"], pid, tbl) for pid in sr_parent["_quad_ids"]]
    c_psets = [spois.s9.row_to_pset(sr_parent["_buf"], pid, tbl) for pid in sr_parent["_cub_ids"]]
    n_q, n_c = len(q_psets), len(c_psets)

    # Step 1: Build shared M_top (pure deg-3 part of substituted cubics + x_j * substituted quads)
    t_top = time.perf_counter()
    mon3_id = {}
    def get_id3(m):
        idx = mon3_id.get(m)
        if idx is None:
            idx = len(mon3_id)
            mon3_id[m] = idx
        return idx

    rows_top = []
    row_meta = []  # ('c', ci) or ('xq', qi, j_free)
    for ci, cp in enumerate(c_psets):
        top3 = subst_top_deg3_only(cp, var_free_bits)
        rmask = 0
        for m in top3:
            rmask |= (1 << get_id3(m))
        rows_top.append(rmask)
        row_meta.append(("c", ci, -1))

    q_top2_list = [subst_top_deg2_only(qp, var_free_bits) for qp in q_psets]
    for qi, q2 in enumerate(q_top2_list):
        for j in range(D_free):
            jbit = 1 << j
            rmask = 0
            for m in q2:
                if (m & jbit) == 0:
                    rmask |= (1 << get_id3(m | jbit))
            rows_top.append(rmask)
            row_meta.append(("xq", qi, j))

    # Exact F_2 elimination recording combinations `comb` (bitmask over rows_top)
    pivots = {}  # col_bit -> (row_mask, comb_mask)
    kernel_combs = []
    z0_cnt = 0
    for r_idx, rmask in enumerate(rows_top):
        if rmask == 0:
            z0_cnt += 1
        x = rmask
        comb = 1 << r_idx
        while x:
            p = x.bit_length() - 1
            pv = pivots.get(p)
            if pv is not None:
                x ^= pv[0]
                comb ^= pv[1]
            else:
                pivots[p] = (x, comb)
                break
        if x == 0:
            # Extract list of row indices in comb
            idxs = []
            tmp = comb
            while tmp:
                lb = tmp & -tmp
                idxs.append(lb.bit_length() - 1)
                tmp ^= lb
            kernel_combs.append(idxs)

    t_top_s = round(time.perf_counter() - t_top, 2)
    print(f"  [AMORT {label}] D_free={D_free} (from {len(f_act)}-{z_dim}), q={n_q}, c={n_c} | "
          f"M_top={len(rows_top)}x{len(mon3_id)}, rk={len(pivots)}, ker={len(kernel_combs)} (z0={z0_cnt}) in {t_top_s}s", flush=True)

    # Step 2: Specialize on each sibling root and run degree-<=2 RREF!
    # Map deg<=2 monomials to column indices: deg2 > deg1 > deg0 (const 1 = col 0!)
    mon2_cols = {0: 0}
    c_idx = 1
    for i in range(D_free):
        mon2_cols[1 << i] = c_idx
        c_idx += 1
    deg1_max = c_idx - 1
    for i in range(D_free):
        for j in range(i + 1, D_free):
            mon2_cols[(1 << i) | (1 << j)] = c_idx
            c_idx += 1
    n_cols2 = c_idx

    t_spec = time.perf_counter()
    leaf_stats = []
    amort_unsat = 0
    for r_i, z_root in enumerate(roots):
        tl = time.perf_counter()
        # Substitute parent quads and cubics for this z_root
        q_sub = [subst_pset_fast(qp, var_free_bits, var_eps_mask, z_root) for qp in q_psets]
        c_sub = [subst_pset_fast(cp, var_free_bits, var_eps_mask, z_root) for cp in c_psets]

        # Build deg<=2 bitmasks for all base quads
        deg2_rows = []
        for qp in q_sub:
            bm = 0
            for m in qp:
                bm |= (1 << mon2_cols[m])
            deg2_rows.append(bm)
        # Measure rank BEFORE amortized drops
        piv_pre = {}
        for bm in deg2_rows:
            x = bm
            while x:
                p = x.bit_length() - 1
                if p in piv_pre:
                    x ^= piv_pre[p]
                else:
                    piv_pre[p] = x
                    break
        rk_pre = len(piv_pre)
        lin_pre = sum(1 for p in piv_pre if 1 <= p <= deg1_max)
        unsat_pre = (0 in piv_pre)

        # Evaluate amortized drops (ONLY deg<=2 part needed; verify 0 deg-3 leakage on leaf 0!)
        verify_d3 = (r_i == 0)
        d3_leaks = 0
        for idxs in kernel_combs:
            acc_le2 = 0
            acc_d3 = set() if verify_d3 else None
            for ri in idxs:
                kind, pi, j = row_meta[ri]
                if kind == "c":
                    for m in c_sub[pi]:
                        bc = m.bit_count()
                        if bc <= 2:
                            acc_le2 ^= (1 << mon2_cols[m])
                        elif verify_d3:
                            acc_d3 ^= {m}
                else:
                    jbit = 1 << j
                    for m in q_sub[pi]:
                        m2 = m | jbit
                        bc = m2.bit_count()
                        if bc <= 2:
                            acc_le2 ^= (1 << mon2_cols[m2])
                        elif verify_d3:
                            acc_d3 ^= {m2}
            if verify_d3 and acc_d3:
                d3_leaks += 1
            if acc_le2:
                # Insert into piv_pre (mutating to piv_post)
                x = acc_le2
                while x:
                    p = x.bit_length() - 1
                    if p in piv_pre:
                        x ^= piv_pre[p]
                    else:
                        piv_pre[p] = x
                        break
        assert d3_leaks == 0, f"ZT FAIL: {d3_leaks} deg-3 leaks in amortized drops!"
        rk_post = len(piv_pre)
        lin_post = sum(1 for p in piv_pre if 1 <= p <= deg1_max)
        unsat_post = (0 in piv_pre)
        if unsat_post:
            amort_unsat += 1
        dt_l = round(time.perf_counter() - tl, 3)
        leaf_stats.append({
            "root": int(z_root), "rk_pre": rk_pre, "rk_post": rk_post,
            "new_eqs": rk_post - rk_pre, "new_lin": lin_post - lin_pre,
            "unsat": unsat_post, "time_s": dt_l
        })

    t_spec_s = round(time.perf_counter() - t_spec, 2)
    avg_new = round(sum(s["new_eqs"] for s in leaf_stats) / len(leaf_stats), 1)
    avg_lin = round(sum(s["new_lin"] for s in leaf_stats) / len(leaf_stats), 1)
    print(f"  [AMORT {label} RESULT] {len(roots)} leaves in {t_spec_s}s ({round(t_spec_s/len(roots),3)}s/leaf) | "
          f"unsat={amort_unsat}/{len(roots)} | avg_new_deg<=2={avg_new} | avg_new_lin={avg_lin} | ZT deg3_leaks=0", flush=True)

    # Step 3: Compare directly against s9.run_branch_cascade on the SAME leaves!
    t_s9 = time.perf_counter()
    s9_unsat = 0
    for z_root in roots:
        eqs = engine.point_to_extra_lin_eqs(z_root, z_dim, bt["P_proj"], f_act)
        sr_c = spois.s9.run_branch_cascade(lib9, sr_parent["_buf"], sr_parent["_quad_ids"], sr_parent["_cub_ids"], sr_parent["_lin_pivs"], eqs, tbl, max_xl_rounds=80, verify_subst=False)
        if sr_c["closed_unsat"]:
            s9_unsat += 1
    t_s9_s = round(time.perf_counter() - t_s9, 2)
    print(f"  [S9 BASELINE {label}] {len(roots)} leaves in {t_s9_s}s ({round(t_s9_s/len(roots),3)}s/leaf) | unsat={s9_unsat}/{len(roots)}", flush=True)

    return {
        "label": label, "D_free": D_free, "n_leaves": len(roots),
        "m_top_s": t_top_s, "m_top_ker": len(kernel_combs), "m_top_z0": z0_cnt,
        "amort_spec_s": t_spec_s, "amort_unsat": amort_unsat,
        "avg_new_deg2": avg_new, "avg_new_lin": avg_lin,
        "s9_total_s": t_s9_s, "s9_unsat": s9_unsat,
        "sample_leaves": leaf_stats[:5],
    }


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 54: AMORTIZED MACAULAY BENCHMARK (D1->D2 & D4->D5) ===", flush=True)
    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()

    env0 = spois.build_cell_root_sound("B0_11", libs)
    tbl = env0["tbl"]
    cb0, orig0 = env0["cb111"], env0["origin111"]
    ell0_mask = h.mask([1, 9, 15, 28])
    ps_ell0 = {1 << i for i, v in enumerate(cb0) if (v & ell0_mask).bit_count() & 1} | ({0} if (orig0 & ell0_mask).bit_count() & 1 else set())

    sr_L0, _ = s60.inject_psets_into_s9(env0["root"], [engine.L_B011_PSET], lib9, tbl)
    env = {**env0, "root": sr_L0}
    sr = spois.fix_a14_fiber(env, 43, lib9)
    sr, _ = s60.inject_psets_into_s9(sr, [ps_ell0], lib9, tbl)
    _, gamma_rows, _ = apo.profiles()
    gamma_targets = {z: (int(gamma_rows[0, ci]) // 16) & 1 for ci, z in enumerate(h.reps[1:], start=1)}
    sr, _ = g44.inject_mod32_quads(sr, env, gamma_targets, lib9)
    f_e = sorted(i for i in range(111) if i not in sr["_lin_pivs"])
    o_e, b_e, _, _ = s60.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr["_lin_pivs"], f_e)
    pois = spois.extract_poisson_joint_ideal(o_e, b_e, f_e, {(0, 64)}, max_deg=3, seed=44043)
    sr, _ = s60.inject_psets_into_s9(sr, pois["psets_le2"] + pois["psets_deg3"], lib9, tbl)
    sr = engine.run_ac180("G54_e43", sr, env, libs, seed=44543)

    out = {"benchmarks": []}
    # Walk D0=0 -> D1=8
    for lvl, tr in [("D0", 0), ("D1", 8)]:
        _, bt = g44.pick_best_branching_subtower(sr, tbl, lib_fast)
        eqs = engine.point_to_extra_lin_eqs(tr, bt["z_dim"], bt["P_proj"], bt["f_act"])
        sr = s9.run_branch_cascade(lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"], eqs, tbl, max_xl_rounds=80, verify_subst=False)

    # BENCH 1: D1 -> D2 (16 sibling leaves!)
    _, bt_d2 = g44.pick_best_branching_subtower(sr, tbl, lib_fast)
    out["benchmarks"].append(amortized_macaulay_bench("e43_D1_to_D2_16leaves", sr, bt_d2, tbl, lib9, max_leaves=16))

    # Walk D2=5 -> D3=1 -> D4=9
    for lvl, tr in [("D2", 5), ("D3", 1), ("D4", 9)]:
        _, bt = g44.pick_best_branching_subtower(sr, tbl, lib_fast)
        use_r = tr if tr in bt["roots"] else bt["roots"][0]
        eqs = engine.point_to_extra_lin_eqs(use_r, bt["z_dim"], bt["P_proj"], bt["f_act"])
        sr = s9.run_branch_cascade(lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"], eqs, tbl, max_xl_rounds=80, verify_subst=False)

    # BENCH 2: D4 -> D5 (48 sibling leaves!)
    _, bt_d5 = g44.pick_best_branching_subtower(sr, tbl, lib_fast)
    out["benchmarks"].append(amortized_macaulay_bench("e43_D4_to_D5_48leaves", sr, bt_d5, tbl, lib9, max_leaves=48))

    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen54_amortized_bench.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 54 DONE in {out['total_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
