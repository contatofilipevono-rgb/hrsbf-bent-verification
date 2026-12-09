#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 59 — CLAUDE'S A*D_R*r POLAR-RANK SIEVE & REOPENING TOWER ON B1_11 leaf91 & B0_11 e=29!
Implements Claude's exact theorem & pilot algorithm:
  1. On a plateau leaf with q(z,r) = F(z) + D_R*r, rk(D_R) = q (so q_pure_Z = 0):
     - Sift all 20 singletons + 190 pairs + 1,140 triples (+ 5,000 random combos) of the q polar matrices B_i
       over F_2 to find the MINIMUM polar rank inside span(B_1, ..., B_q)!
  2. Pick the 4 linearly independent lowest-polar-rank combinations A (4 x q), build the exact 4 linear forms
     L = A * D_R * r (which vanish on R_free = ker D_R and guarantee >= 4 pure-Z quadratics A*F(z) = eps!).
  3. Run all 2^4 = 16 cosets (A*D_R*r = eps) through `s9.run_branch_cascade` + `pick_best_branching_subtower`!
     Report: closed_unsat, (dim, q, c), q_pure_Z, min_polar_rank, worst residual dim, and whether the Tower REOPENS!
"""

import itertools
import json
import random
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
import b111_census as bc
import audit_profile_and_overlap as apo
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen44_rk2_l3_close as g44


def f2_rank_int_rows(rows):
    """Exact F_2 rank of a list of Python int bitmasks."""
    piv = {}
    for r in rows:
        x = r
        while x:
            p = x.bit_length() - 1
            pv = piv.get(p)
            if pv is not None:
                x ^= pv
            else:
                piv[p] = x
                break
    return len(piv)


def extract_polar_and_dr(sr, tbl):
    """
    Extract active vars f_act (D), polar matrices B_i (as list of D ints each),
    radical R = cap_i ker(B_i) (basis vectors as ints over 0..D-1),
    and the linear forms delta_i(r) = q_i(r) + q_i(0) on R!
    WAIT: in characteristic 2, for r in R = cap ker(B_i), q_i(z + r) = q_i(z) + l_i(r)
    where l_i(r) is the PURE LINEAR part of q_i restricted to R (since B_i(r, r') = 0 for r in R,
    and quadratic terms sum_{u<v} (B_i)_{uv} r_u r_v vanish ONLY if we evaluate q_i(r)+q_i(0) on R!).
    Even simpler: delta_i(r) = q_i(r) XOR q_i(0) is GUARANTEED LINEAR on R!
    So to get the exact linear form D_R * r as a linear form on V (vanishing on a complement Z of R
    and equal to delta_i on R), we just evaluate delta_i(e_r) on a basis of R and extend by 0 on Z!
    Wait: even better, to get a linear form ell(x) on V = Z (+) R that satisfies ell|_R = delta_i
    and ell|_Z = 0, solve M_VR * w = [0_Z, delta_i(R)] over F_2!
    """
    f_act = sorted(i for i in range(111) if i not in sr["_lin_pivs"])
    D = len(f_act)
    v2p = {v: idx for idx, v in enumerate(f_act)}
    q_psets = [spois.s9.row_to_pset(sr["_buf"], pid, tbl) for pid in sr["_quad_ids"]]
    n_q = len(q_psets)

    B_list = []       # n_q x D ints
    lin_masks = []    # n_q ints (bit u = coeff of x_u)
    const_bits = []
    for ps in q_psets:
        B = [0] * D
        lm = 0
        cb = 0
        for m in ps:
            bcnt = m.bit_count()
            if bcnt == 0:
                cb ^= 1
            elif bcnt == 1:
                lm |= (1 << v2p[m.bit_length() - 1])
            elif bcnt == 2:
                lb = m & -m
                u = v2p[lb.bit_length() - 1]
                v = v2p[(m ^ lb).bit_length() - 1]
                B[u] ^= (1 << v)
                B[v] ^= (1 << u)
        B_list.append(B)
        lin_masks.append(lm)
        const_bits.append(cb)

    # Common radical R = ker(vstack(B_0, ..., B_{q-1}))
    all_rows = [row for B in B_list for row in B if row]
    # True RREF of all_rows (eliminate BOTH above and below pivot!)
    piv = {}
    for r in all_rows:
        x = r
        while x:
            p = x.bit_length() - 1
            if p in piv:
                x ^= piv[p]
            else:
                piv[p] = x
                break
    # Back-eliminate all lower pivot bits so piv is TRUE RREF!
    for p in sorted(piv.keys()):
        for k in list(piv.keys()):
            if k != p and ((piv[k] >> p) & 1):
                piv[k] ^= piv[p]
    piv_cols = sorted(piv.keys())
    piv_set = set(piv_cols)
    free_cols = [c for c in range(D) if c not in piv_set]
    # Nullspace basis vectors (each is a D-bit int)
    R_basis = []
    for fc in free_cols:
        vec = 1 << fc
        for pc, prow in piv.items():
            if (prow >> fc) & 1:
                vec |= (1 << pc)
        R_basis.append(vec)
    # Zero-Trust verify every R_basis vector is strictly in cap_i ker(B_i)!
    for rv in R_basis:
        for row in all_rows:
            assert ((row & rv).bit_count() & 1) == 0, "ZT FAIL: R_basis not in ker(B)!"

    # Z complement basis: standard unit vectors e_{pc} for pc in piv_cols!
    # Check: V = span(Z_basis) (+) span(R_basis) because R_basis has identity on free_cols!
    # Even simpler!! For any vector x in F_2^D, its R-component in this decomposition has
    # coordinates x[fc] for fc in free_cols!!
    # PROOF: x - sum_{fc in free_cols} x[fc] * R_basis[fc] has 0 in ALL free_cols, so it lies in span(e_{pc}) = Z!!
    # THEREFORE: the linear form ell_i(x) = delta_i(proj_R(x)) = sum_{fc in free_cols} delta_i(R_basis[fc]) * x[fc]
    # has support ONLY on free_cols!! Let's verify this directly!
    def eval_q_minus_q0(qi, x_mask):
        val = (lin_masks[qi] & x_mask).bit_count() & 1
        # Add quadratic terms: sum_{u<v} B_ij x_u x_v
        B = B_list[qi]
        tmp = x_mask
        while tmp:
            lb = tmp & -tmp
            u = lb.bit_length() - 1
            tmp ^= lb
            # Count v > u with B[u] bit v set and x_mask bit v set
            val ^= (B[u] & tmp).bit_count() & 1
        return val

    dr_forms = []  # for each qi in 0..n_q-1: D-bit int mask of linear form ell_i(x) = (D_R * r)_i
    for qi in range(n_q):
        fmask = 0
        for idx_fc, fc in enumerate(free_cols):
            if eval_q_minus_q0(qi, R_basis[idx_fc]):
                fmask |= (1 << fc)
        dr_forms.append(fmask)

    rk_dr = f2_rank_int_rows(dr_forms)
    return f_act, D, n_q, B_list, R_basis, dr_forms, rk_dr


def sift_polar_ranks(label, D, n_q, B_list, n_rand=4000, seed=59001):
    """Sift all singletons, pairs, triples + random combos of B_0..B_{q-1} for lowest polar rank!"""
    t0 = time.perf_counter()
    # Compress B_i to only non-zero rows (on Z) for super-fast rank!
    hist = Counter()
    best_by_rank = {}  # rk -> list of combo bitmasks (up to 40 per rank)

    def test_combo(mask, rows_b):
        rk = f2_rank_int_rows(rows_b)
        hist[rk] += 1
        lst = best_by_rank.setdefault(rk, [])
        if len(lst) < 60:
            lst.append(mask)

    # 1. Singletons (n_q)
    for i in range(n_q):
        test_combo(1 << i, B_list[i])

    # 2. Pairs (C(n_q, 2))
    for i in range(n_q):
        Bi = B_list[i]
        for j in range(i + 1, n_q):
            Bj = B_list[j]
            test_combo((1 << i) | (1 << j), [Bi[r] ^ Bj[r] for r in range(D)])

    # 3. Triples (C(n_q, 3))
    for i in range(n_q):
        Bi = B_list[i]
        for j in range(i + 1, n_q):
            Bij = [Bi[r] ^ B_list[j][r] for r in range(D)]
            mij = (1 << i) | (1 << j)
            for k in range(j + 1, n_q):
                Bk = B_list[k]
                test_combo(mij | (1 << k), [Bij[r] ^ Bk[r] for r in range(D)])

    # 4. Random combos
    rng = random.Random(seed)
    for _ in range(n_rand):
        cm = rng.randrange(1, 1 << n_q)
        rows = [0] * D
        tmp = cm
        while tmp:
            lb = tmp & -tmp
            qi = lb.bit_length() - 1
            tmp ^= lb
            Bq = B_list[qi]
            for r in range(D):
                rows[r] ^= Bq[r]
        test_combo(cm, rows)

    dt = round(time.perf_counter() - t0, 2)
    min_rk = min(hist.keys())
    print(f"  [POLAR SIEVE {label} ({dt}s)] min_polar_rank={min_rk} | hist={sorted(hist.items())}", flush=True)
    return min_rk, dict(sorted(hist.items())), best_by_rank


def pick_k_independent_combos(best_by_rank, k=4):
    """Pick k linearly independent combo masks starting from the lowest polar rank."""
    chosen = []
    chosen_ranks = []
    piv = {}
    for rk in sorted(best_by_rank.keys()):
        for cm in best_by_rank[rk]:
            x = cm
            while x:
                p = x.bit_length() - 1
                if p in piv:
                    x ^= piv[p]
                else:
                    piv[p] = x
                    chosen.append(cm)
                    chosen_ranks.append(rk)
                    break
            if len(chosen) == k:
                return chosen, chosen_ranks
    return chosen, chosen_ranks


def test_adr_cosets(label, sr, tbl, lib9, lib_fast, f_act, dr_forms, combo_masks, combo_ranks):
    """Branch on the k=len(combo_masks) forms A*D_R*r = eps across all 2^k cosets!"""
    k = len(combo_masks)
    # Build the k linear forms in global 111-var mask format
    lin_masks_111 = []
    for cm in combo_masks:
        fm_local = 0
        tmp = cm
        while tmp:
            lb = tmp & -tmp
            qi = lb.bit_length() - 1
            tmp ^= lb
            fm_local ^= dr_forms[qi]
        m111 = 0
        tmp = fm_local
        while tmp:
            lb = tmp & -tmp
            m111 |= (1 << f_act[lb.bit_length() - 1])
            tmp ^= lb
        lin_masks_111.append(m111)

    t0 = time.perf_counter()
    closed_cnt = 0
    dims, qs, q_pure_zs, bt_infos = [], [], [], []
    for eps in range(1 << k):
        eqs = [(lin_masks_111[i], (eps >> i) & 1) for i in range(k)]
        sr_c = spois.s9.run_branch_cascade(
            lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"],
            eqs, tbl, max_xl_rounds=80, verify_subst=False
        )
        if sr_c["closed_unsat"]:
            closed_cnt += 1
            dims.append(0)
            qs.append(0)
            q_pure_zs.append(0)
            bt_infos.append("UNSAT")
            continue
        sig = ssig.state_sig(sr_c)
        dims.append(sig["dim"])
        qs.append(sig["quads"])
        tw, bt = g44.pick_best_branching_subtower(sr_c, tbl, lib_fast)
        qpz = tw["levels"][0]["stats"]["q_next"] if tw["levels"] else 0
        q_pure_zs.append(qpz)
        if bt:
            bt_infos.append(f"{bt['mode']}:Z_{bt['z_dim']}(q={bt['q']},r={bt['n_roots']})")
        else:
            bt_infos.append(f"NONE(q_pure_Z={qpz})")

    dt = round(time.perf_counter() - t0, 2)
    res = {
        "label": label, "k": k, "combo_ranks": combo_ranks, "closed": closed_cnt,
        "total": 1 << k, "dim_min_max": [min(dims), max(dims)],
        "q_min_max": [min(qs), max(qs)], "q_pure_Z_min_max": [min(q_pure_zs), max(q_pure_zs)],
        "bt_summary": dict(Counter(bt_infos)), "time_s": dt,
    }
    print(f"  *** [ADR COSETS {label} k={k} rks={combo_ranks} ({dt}s)] closed={closed_cnt}/{1<<k} | "
          f"dim={res['dim_min_max']} | q={res['q_min_max']} | q_pure_Z={res['q_pure_Z_min_max']} | "
          f"reopened={res['bt_summary']} ***", flush=True)
    return res


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 59: CLAUDE A*D_R*r POLAR-RANK SIEVE ON B1_11 leaf91 & B0_11 e=29 ===", flush=True)
    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()
    out = {"targets": {}}

    # TARGET 1: B1_11 leaf91 (dim=91, q=20, c=364)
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
    sr_leaf91 = s9.run_branch_cascade(lib9, sr_z3["_buf"], sr_z3["_quad_ids"], sr_z3["_cub_ids"], sr_z3["_lin_pivs"],
                                      engine.point_to_extra_lin_eqs(4, lf2["z_dim"], lf2["P_proj"], tw2["f_act"]), tbl, max_xl_rounds=25, verify_subst=False)

    # TARGET 2: B0_11 e=29 beta (dim=97, q=20, c=370)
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
    pois = spois.extract_poisson_joint_ideal(o_e, b_e, f_e, {(128, 0)}, max_deg=3, seed=59200)
    sr_29, _ = s60.inject_psets_into_s9(sr_29, pois["psets_le2"] + pois["psets_deg3"], lib9, tbl)

    for tag, sr_t in [("B1_11_leaf91", sr_leaf91), ("B0_11_e29_beta", sr_29)]:
        f_act, D, n_q, B_list, R_basis, dr_forms, rk_dr = extract_polar_and_dr(sr_t, tbl)
        print(f"\n--- [{tag}] D={D}, q={n_q}, dim_R={len(R_basis)}, rk(D_R)={rk_dr} ---", flush=True)
        min_rk, hist, best_by_rank = sift_polar_ranks(tag, D, n_q, B_list, n_rand=3000)
        chosen2, chosen2_rks = pick_k_independent_combos(best_by_rank, k=2)
        res_best2 = test_adr_cosets(f"{tag}_BEST2", sr_t, tbl, lib9, lib_fast, f_act, dr_forms, chosen2, chosen2_rks)
        chosen, chosen_rks = pick_k_independent_combos(best_by_rank, k=4)
        res_best = test_adr_cosets(f"{tag}_BEST4", sr_t, tbl, lib9, lib_fast, f_act, dr_forms, chosen, chosen_rks)
        # Also test first 4 basis quadratics as control!
        ctrl_masks = [1 << i for i in range(min(4, n_q))]
        ctrl_rks = [f2_rank_int_rows(B_list[i]) for i in range(min(4, n_q))]
        res_ctrl = test_adr_cosets(f"{tag}_CTRL4", sr_t, tbl, lib9, lib_fast, f_act, dr_forms, ctrl_masks, ctrl_rks)
        out["targets"][tag] = {
            "D": D, "q": n_q, "dim_R": len(R_basis), "rk_dr": rk_dr,
            "min_polar_rank": min_rk, "polar_hist": hist,
            "best2": res_best2, "best4": res_best, "ctrl4": res_ctrl,
        }

    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen59_adr_sieve.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 59 DONE in {out['total_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
