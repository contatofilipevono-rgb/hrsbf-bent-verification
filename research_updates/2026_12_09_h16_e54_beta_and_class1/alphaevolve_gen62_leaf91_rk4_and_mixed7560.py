#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 62 — TWO DECISIVE B1_11 leaf91 BREAKTHROUGH TESTS:
1. SYMPLECTIC 2-BIT LINEARIZATION OF THE TWO POLAR-RANK-4 QUADRATICS IN B1_11 leaf91!
   Gen 59 v2 proved that fixing k=2 forms A*D_R*r = eps (4 cosets) yields 2 pure-in-Z quadratics
   of polar rank 4! Fixing the 2 symplectic bits (a_1, a_2) of a polar-rank-4 quadratic turns it
   into a LINEAR equation (dropping 3 variables per quadratic!). Here we test splitting both rk=4
   quadratics (4 x 4 = 16 branches per coset) to see if B1_11 leaf91 cracks open!
2. MIXED-BLOCK RANK TEST (364 x 7,560) ON THE 70/69-VAR EXACT PARAMETRIZATION OF B1_11 leaf91!
   Tests whether substituting y_i = F_i(z) (20 radical pivots) into the 364 cubics has a large
   left kernel in the u_a*u_b*F_{i,2}(z) degree-4 block (C(28,2)*20 = 7,560 cols) — deciding in
   1 second whether the exact 70/69-var parametrization preserves cubic degree!
"""

import json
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
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen44_rk2_l3_close as g44
import alphaevolve_gen59_claude_adr_leaf91_sieve as g59


def symplectic_a_forms_for_rk4(B_rows, D):
    """Given a polar matrix B (D ints, rank 4), return 2 symplectic linear forms a_1, a_2 (as D-bit ints)
    such that fixing a_1, a_2 makes the quadratic purely affine (zero polar rank)!"""
    # Find 4 vectors spanning a symplectic 4-space where B has full rank 4
    vecs = []
    for i in range(D):
        if B_rows[i]:
            vecs.append(1 << i)
    # Symplectic Gram-Schmidt to get 2 pairs (e1, f1), (e2, f2)
    def b_dot(u, v):
        # u^T B v
        val = 0
        tmp = u
        while tmp:
            lb = tmp & -tmp
            idx = lb.bit_length() - 1
            tmp ^= lb
            val ^= (B_rows[idx] & v).bit_count() & 1
        return val

    def B_mul(v):
        res = 0
        for i in range(D):
            if (B_rows[i] & v).bit_count() & 1:
                res |= (1 << i)
        return res

    pool = list(vecs)
    E_list, F_list = [], []
    for _ in range(2):
        found = None
        for i in range(len(pool)):
            for j in range(i + 1, len(pool)):
                if b_dot(pool[i], pool[j]):
                    found = (i, j)
                    break
            if found:
                break
        assert found is not None, "Expected polar rank >= 4!"
        e_v, f_v = pool[found[0]], pool[found[1]]
        E_list.append(e_v)
        F_list.append(f_v)
        nxt = []
        for idx, w in enumerate(pool):
            if idx == found[0] or idx == found[1]:
                continue
            cf = b_dot(w, f_v)
            ce = b_dot(w, e_v)
            if cf:
                w ^= e_v
            if ce:
                w ^= f_v
            if w:
                nxt.append(w)
        pool = nxt
    # Linear forms a_1(x) = x^T B f_1, a_2(x) = x^T B f_2
    return [B_mul(F_list[0]), B_mul(F_list[1])]


def mixed_block_rank_test(label, sr, tbl):
    """
    Build the exact mixed degree-4 block matrix (n_c rows x <= C(dim_R_free, 2) * rk(F_2) cols)
    for substituting y_i = F_i(z) into cubics C_j(z, y, u)!
    In coordinates V = Z (+) R_elim (+) R_free (where R_elim has 20 coords y_i solved by the 20 quads
    and R_free has 28-30 free radical coords u_a):
      The u_a * u_b * z_p * z_q block of C_j(z, F(z), u) is sum_{a<b} u_a u_b (sum_i gamma_{j,abi} F_{i,2}(z)).
    Here we compute the EXACT F_2 rank of the tensor [gamma_{j, a, b, i}] (n_c x C(d_u, 2)*20)
    (since the 20 F_{i,2}(z) are linearly independent, as proven by rho=20!).
    """
    t0 = time.perf_counter()
    f_act, D, n_q, B_list, R_basis, dr_forms, rk_dr = g59.extract_polar_and_dr(sr, tbl)
    v2p = {v: idx for idx, v in enumerate(f_act)}
    # Check F_{i,2}(z) rank (always == n_q for our systems, verify!)
    # Decompose R = R_elim (rk_dr) (+) R_free (dim_R - rk_dr):
    # dr_forms[i] is a linear form on V supported on free_cols (the R-coordinates).
    # Choose a basis of R_free = ker(dr_forms) inside R_basis, and R_elim = complement!
    dim_R = len(R_basis)
    # Build matrix M_dr (n_q x dim_R): M_dr[i, k] = (dr_forms[i] & R_basis[k]).bit_count() & 1
    M_dr = np.zeros((n_q, dim_R), dtype=np.uint8)
    for i in range(n_q):
        for k in range(dim_R):
            M_dr[i, k] = (dr_forms[i] & R_basis[k]).bit_count() & 1

    # RREF M_dr over F_2 to find pivot cols (R_elim) and free cols (R_free)
    M = M_dr.copy()
    piv_cols = []
    pr = 0
    for c in range(dim_R):
        found = next((r for r in range(pr, n_q) if M[r, c]), None)
        if found is None:
            continue
        if found != pr:
            M[[pr, found]] = M[[found, pr]]
        for r in range(n_q):
            if r != pr and M[r, c]:
                M[r] ^= M[pr]
        piv_cols.append(c)
        pr += 1
    piv_set = set(piv_cols)
    free_r_cols = [c for c in range(dim_R) if c not in piv_set]
    d_y = len(piv_cols)
    d_u = len(free_r_cols)

    # Basis vectors of R_elim (d_y) and R_free (d_u) as D-bit ints
    Y_vecs = [R_basis[c] for c in piv_cols]
    U_vecs = []
    for fc in free_r_cols:
        vec = R_basis[fc]
        for r_idx, pc in enumerate(piv_cols):
            if M[r_idx, fc]:
                vec ^= R_basis[pc]
        U_vecs.append(vec)
    # Verify U_vecs are in ker(dr_forms)!
    for uv in U_vecs:
        for fm in dr_forms:
            assert ((fm & uv).bit_count() & 1) == 0, "ZT FAIL: U_vec not in R_free!"

    # For each cubic C_j, the coefficient gamma_{j, a, b, i} of u_a * u_b * y_i in C_j(z + sum y_i Y_i + sum u_a U_a)
    # is EXACTLY the 3rd-order directional derivative D_{U_a} D_{U_b} D_{Y_i} C_j(0)!!
    # PROOF: In char 2, the coefficient of t_1 t_2 t_3 in C_j(t_1 U_a + t_2 U_b + t_3 Y_i) is
    #   sum_{m = (v1, v2, v3) in C_j} perm_sum( (U_a)_{v1} (U_b)_{v2} (Y_i)_{v3} ) mod 2!
    c_psets = [spois.s9.row_to_pset(sr["_buf"], pid, tbl) for pid in sr["_cub_ids"]]
    n_c = len(c_psets)

    # Precompute for each cubic: list of deg-3 triples (v1, v2, v3) in 0..D-1
    # Vectorize with numpy! For each cubic j, compute tensor T_j[a, b, i] for a<b, i in 0..d_y-1!
    U_mat = np.array([[(uv >> p) & 1 for p in range(D)] for uv in U_vecs], dtype=np.uint8)  # (d_u, D)
    Y_mat = np.array([[(yv >> p) & 1 for p in range(D)] for yv in Y_vecs], dtype=np.uint8)  # (d_y, D)

    # Pairs (a, b) with a < b
    pairs = [(a, b) for a in range(d_u) for b in range(a + 1, d_u)]
    n_pairs = len(pairs)
    n_cols = n_pairs * d_y

    # Build sparse/bitmask rows for F_2 rank!
    # For a fixed cubic C_j with triples (v1, v2, v3):
    #   coeff(a, b, i) = sum_{(v1,v2,v3)} [
    #     (U[a,v1]&U[b,v2] ^ U[a,v2]&U[b,v1]) & Y[i,v3]
    #   ^ (U[a,v1]&U[b,v3] ^ U[a,v3]&U[b,v1]) & Y[i,v2]
    #   ^ (U[a,v2]&U[b,v3] ^ U[a,v3]&U[b,v2]) & Y[i,v1] ] mod 2
    # Wait: that's just evaluating (P_v1 * Y[i, v1] ^ ...) — super fast with numpy matrix multiply!
    # Even faster: for each cubic, compute M_y (d_y x D x D) where M_y[i, v1, v2] = sum_{v3: (v1,v2,v3) in C_j} Y[i, v3]
    # Then for each i, U_mat @ M_y[i] @ U_mat.T gives ALL (a, b) pairs in 1 millisecond!!
    piv = {}
    for ci, ps in enumerate(c_psets):
        triples = []
        for m in ps:
            if m.bit_count() == 3:
                lb1 = m & -m
                m1 = m ^ lb1
                lb2 = m1 & -m1
                v1 = v2p[lb1.bit_length() - 1]
                v2 = v2p[lb2.bit_length() - 1]
                v3 = v2p[(m1 ^ lb2).bit_length() - 1]
                triples.append((v1, v2, v3))
        if not triples:
            continue
        T_arr = np.array(triples, dtype=np.int32)  # (K, 3)
        # Build symmetric D x D x d_y? Better: for each i in 0..d_y-1, accumulate A_i (D x D)
        # A_i[u, v] = parity of triples containing {u, v, w} with Y[i, w] == 1
        # Vectorized: Y_t0 = Y_mat[:, T_arr[:,0]], Y_t1 = Y_mat[:, T_arr[:,1]], Y_t2 = Y_mat[:, T_arr[:,2]]
        # Even simpler: compute (U_mat[:, v1] * U_mat[:, v2])? Still (d_u, K)!
        # Let's do for each i: weight w0 = Y_mat[i, T[:,0]], w1 = Y_mat[i, T[:,1]], w2 = Y_mat[i, T[:,2]]
        row_bits = 0
        v0, v1, v2 = T_arr[:, 0], T_arr[:, 1], T_arr[:, 2]
        for i in range(d_y):
            A = np.zeros((D, D), dtype=np.uint8)
            m0 = Y_mat[i, v0].astype(bool)
            if m0.any():
                np.bitwise_xor.at(A, (v1[m0], v2[m0]), 1)
                np.bitwise_xor.at(A, (v2[m0], v1[m0]), 1)
            m1 = Y_mat[i, v1].astype(bool)
            if m1.any():
                np.bitwise_xor.at(A, (v0[m1], v2[m1]), 1)
                np.bitwise_xor.at(A, (v2[m1], v0[m1]), 1)
            m2 = Y_mat[i, v2].astype(bool)
            if m2.any():
                np.bitwise_xor.at(A, (v0[m2], v1[m2]), 1)
                np.bitwise_xor.at(A, (v1[m2], v0[m2]), 1)
            # B_i = U_mat @ A @ U_mat.T mod 2  (d_u x d_u)
            B_i = ((U_mat.astype(np.int32) @ A.astype(np.int32)) & 1) @ U_mat.T.astype(np.int32)
            B_i &= 1
            # Extract upper triangle a < b into bitmask
            base_off = i * n_pairs
            for p_idx, (a, b) in enumerate(pairs):
                if B_i[a, b]:
                    row_bits |= (1 << (base_off + p_idx))
        # Insert row_bits into Gaussian basis
        x = row_bits
        while x:
            p = x.bit_length() - 1
            pv = piv.get(p)
            if pv is not None:
                x ^= pv
            else:
                piv[p] = x
                break

    rk = len(piv)
    ker_dim = n_c - rk
    dt = round(time.perf_counter() - t0, 2)
    info = {
        "label": label, "D": D, "d_y": d_y, "d_u": d_u, "n_c": n_c,
        "n_cols": n_cols, "rank_mixed_uuy": rk, "left_kernel_dim": ker_dim, "time_s": dt
    }
    print(f"  *** [MIXED BLOCK {label} ({dt}s)] D={D} (d_y={d_y}, d_u={d_u}), n_c={n_c} x cols={n_cols} -> "
          f"rk={rk}/{n_c}, left_kernel_dim={ker_dim} ***", flush=True)
    return info


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 62: B1_11 leaf91 SYMPLECTIC RK4 SPLIT + MIXED-BLOCK 7560 RANK ===", flush=True)
    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()

    # Build B1_11 leaf91 (D=91, q=20, c=364)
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

    out = {}

    # PART 1: Mixed-block rank test directly on B1_11 leaf91 (91, 20, 364)!
    out["mixed_leaf91"] = mixed_block_rank_test("B1_11_leaf91", sr_leaf91, tbl)

    # PART 2: Symplectic 2-bit linearization on the TWO polar-rank-4 quadratics of B1_11 leaf91!
    f_act, D, n_q, B_list, R_basis, dr_forms, rk_dr = g59.extract_polar_and_dr(sr_leaf91, tbl)
    _, _, best_by_rank = g59.sift_polar_ranks("leaf91", D, n_q, B_list, n_rand=1000)
    chosen2, chosen2_rks = g59.pick_k_independent_combos(best_by_rank, k=2)
    print(f"\n  [PART 2] Testing symplectic 2-bit split on the 2 rk=4 quadratics (rks={chosen2_rks})!", flush=True)

    # Build the 2 A*D_R*r linear forms + the 4 symplectic a-forms (2 per rk=4 quadratic!)
    adr_111 = []
    symp_a_111 = []
    for cm in chosen2:
        fm_local = 0
        B_comb = [0] * D
        tmp = cm
        while tmp:
            lb = tmp & -tmp
            qi = lb.bit_length() - 1
            tmp ^= lb
            fm_local ^= dr_forms[qi]
            for r in range(D):
                B_comb[r] ^= B_list[qi][r]
        # Convert fm_local to 111-var mask
        m111 = 0
        tmp = fm_local
        while tmp:
            lb = tmp & -tmp
            m111 |= (1 << f_act[lb.bit_length() - 1])
            tmp ^= lb
        adr_111.append(m111)
        # Get 2 symplectic a-forms for B_comb (polar rank 4 -> 2 bits linearize it completely!)
        a_local_list = symplectic_a_forms_for_rk4(B_comb, D)
        for al in a_local_list:
            am111 = 0
            tmp = al
            while tmp:
                lb = tmp & -tmp
                am111 |= (1 << f_act[lb.bit_length() - 1])
                tmp ^= lb
            symp_a_111.append(am111)

    # Test ALL 2^6 = 64 branches (2 bits of A*D_R*r + 4 bits of symplectic a_1,a_2,a'_1,a'_2)!
    # Each branch MUST drop at least 6 + 2 = 8 variables (91 -> <= 83) because BOTH rk=4 quads linearize!
    all_6_masks = adr_111 + symp_a_111
    t_b0 = time.perf_counter()
    closed_64 = 0
    dims, qs, bt_list = [], [], []
    for eps in range(64):
        eqs = [(all_6_masks[i], (eps >> i) & 1) for i in range(6)]
        sr_c = s9.run_branch_cascade(
            lib9, sr_leaf91["_buf"], sr_leaf91["_quad_ids"], sr_leaf91["_cub_ids"],
            sr_leaf91["_lin_pivs"], eqs, tbl, max_xl_rounds=80, verify_subst=False
        )
        if sr_c["closed_unsat"]:
            closed_64 += 1
            dims.append(0)
            qs.append(0)
            bt_list.append("UNSAT")
        else:
            sig = ssig.state_sig(sr_c)
            dims.append(sig["dim"])
            qs.append(sig["quads"])
            if eps < 16:
                tw, bt = g44.pick_best_branching_subtower(sr_c, tbl, lib_fast)
                bt_list.append(f"{bt['mode']}:Z_{bt['z_dim']}(q={bt['q']},r={bt['n_roots']})" if bt else f"NONE(q_next={tw['levels'][0]['stats']['q_next'] if tw['levels'] else 0})")
    dt_b = round(time.perf_counter() - t_b0, 2)
    out["symplectic_rk4_64"] = {
        "closed": closed_64, "total": 64, "dim_hist": dict(Counter(dims)),
        "q_hist": dict(Counter(qs)), "sample16_bt": dict(Counter(bt_list)), "time_s": dt_b,
    }
    print(f"  *** [SYMPLECTIC RK4 64-BRANCH ({dt_b}s)] closed={closed_64}/64 | dim_hist={out['symplectic_rk4_64']['dim_hist']} | "
          f"q_hist={out['symplectic_rk4_64']['q_hist']} | sample16_bt={out['symplectic_rk4_64']['sample16_bt']} ***", flush=True)

    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen62_leaf91_rk4_mixed.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 62 DONE in {out['total_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
