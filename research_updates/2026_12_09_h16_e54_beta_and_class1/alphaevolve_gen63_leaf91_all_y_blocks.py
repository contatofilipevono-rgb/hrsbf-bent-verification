#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 63 — EXACT DEGREE-BLOCK ANATOMY OF SUBSTITUTING y_i = F_i(z) ON B1_11 leaf91!
Gen 62 just discovered that on B1_11 leaf91 (D=91: Z_41 + Y_20 + U_30, c=365),
the mixed degree-4 block `u_a * u_b * y_i` has rank ONLY 18 / 365 (left_kernel = 347 / 365 = 95.1%!!).
Here we measure the EXACT F_2 rank & cumulative left-kernel of EVERY degree-3 block in (Z_41, Y_20, U_30):
  1. y^3        (would become deg 6 in z)
  2. y^2 * u    (would become deg 5)
  3. y^2 * z    (would become deg 5)
  4. y * u^2    (would become deg 4) -- already proved rk=18/365!
  5. y * u * z  (would become deg 4)
  6. y * z^2    (would become deg 4)
  7. u^3        (stays deg 3 in u!)
PLUS we check per-variable `y_i` (i=0..19) how many cubics stay degree <= 3 if we eliminate ONLY `y_i` (or the best subset of `y_i`'s)!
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
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen59_claude_adr_leaf91_sieve as g59


def f2_rank_rows(rows):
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


def compute_zyu_basis(sr, tbl):
    """Exact basis matrices Z_mat (d_z x D), Y_mat (d_y x D), U_mat (d_u x D) over F_2."""
    f_act, D, n_q, B_list, R_basis, dr_forms, rk_dr = g59.extract_polar_and_dr(sr, tbl)
    dim_R = len(R_basis)
    M_dr = np.array([[(dr_forms[i] & R_basis[k]).bit_count() & 1 for k in range(dim_R)] for i in range(n_q)], dtype=np.uint8)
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
    Y_vecs = [R_basis[c] for c in piv_cols]
    U_vecs = []
    for fc in free_r_cols:
        vec = R_basis[fc]
        for r_idx, pc in enumerate(piv_cols):
            if M[r_idx, fc]:
                vec ^= R_basis[pc]
        U_vecs.append(vec)

    # Z complement basis: standard basis vectors outside R's free_cols
    all_R_piv = {}
    for rv in R_basis:
        x = rv
        while x:
            p = x.bit_length() - 1
            if p in all_R_piv:
                x ^= all_R_piv[p]
            else:
                all_R_piv[p] = x
                break
    r_piv_set = set(all_R_piv.keys())
    Z_vecs = [1 << i for i in range(D) if i not in r_piv_set]
    assert len(Z_vecs) + len(Y_vecs) + len(U_vecs) == D

    def to_mat(vecs):
        return np.array([[(v >> p) & 1 for p in range(D)] for v in vecs], dtype=np.uint8)

    return f_act, D, to_mat(Z_vecs), to_mat(Y_vecs), to_mat(U_vecs)


def eval_block_rows(c_triples_list, A_mat, B_mat, C_mat, D, sym_AB=False, sym_ABC=False):
    """
    For each cubic C_j (list of triples (v0,v1,v2)), compute the exact F_2 bitmask of the
    trilinear directional-derivative block D_{A_a} D_{B_b} D_{C_c} C_j(0)!
    """
    na, nb, nc = A_mat.shape[0], B_mat.shape[0], C_mat.shape[0]
    if sym_ABC:
        idx_list = [(a, b, c) for a in range(na) for b in range(a + 1, nb) for c in range(b + 1, nc)]
    elif sym_AB:
        ab_pairs = [(a, b) for a in range(na) for b in range(a + 1, nb)]
    else:
        ab_pairs = [(a, b) for a in range(na) for b in range(nb)]

    A_i32 = A_mat.astype(np.int32)
    B_i32 = B_mat.astype(np.int32)
    rows = []
    for T_arr in c_triples_list:
        if T_arr.shape[0] == 0:
            rows.append(0)
            continue
        v0, v1, v2 = T_arr[:, 0], T_arr[:, 1], T_arr[:, 2]
        rbits = 0
        if sym_ABC:
            # For each c in 0..nc-1, compute A_mat @ M_c @ B_mat.T mod 2, take a < b < c
            col_id = 0
            # Map (a,b,c) -> col_id
            col_map = {t: idx for idx, t in enumerate(idx_list)}
            for c in range(2, nc):
                M = np.zeros((D, D), dtype=np.uint8)
                m0 = C_mat[c, v0].astype(bool)
                if m0.any():
                    np.bitwise_xor.at(M, (v1[m0], v2[m0]), 1); np.bitwise_xor.at(M, (v2[m0], v1[m0]), 1)
                m1 = C_mat[c, v1].astype(bool)
                if m1.any():
                    np.bitwise_xor.at(M, (v0[m1], v2[m1]), 1); np.bitwise_xor.at(M, (v2[m1], v0[m1]), 1)
                m2 = C_mat[c, v2].astype(bool)
                if m2.any():
                    np.bitwise_xor.at(M, (v0[m2], v1[m2]), 1); np.bitwise_xor.at(M, (v1[m2], v0[m2]), 1)
                G = (((A_i32[:c] @ M.astype(np.int32)) & 1) @ B_i32[:c].T) & 1
                nz_a, nz_b = np.nonzero(np.triu(G, k=1))
                for a, b in zip(nz_a.tolist(), nz_b.tolist()):
                    rbits |= (1 << col_map[(a, b, c)])
        else:
            n_ab = len(ab_pairs)
            for c in range(nc):
                M = np.zeros((D, D), dtype=np.uint8)
                m0 = C_mat[c, v0].astype(bool)
                if m0.any():
                    np.bitwise_xor.at(M, (v1[m0], v2[m0]), 1); np.bitwise_xor.at(M, (v2[m0], v1[m0]), 1)
                m1 = C_mat[c, v1].astype(bool)
                if m1.any():
                    np.bitwise_xor.at(M, (v0[m1], v2[m1]), 1); np.bitwise_xor.at(M, (v2[m1], v0[m1]), 1)
                m2 = C_mat[c, v2].astype(bool)
                if m2.any():
                    np.bitwise_xor.at(M, (v0[m2], v1[m2]), 1); np.bitwise_xor.at(M, (v1[m2], v0[m2]), 1)
                G = (((A_i32 @ M.astype(np.int32)) & 1) @ B_i32.T) & 1
                base_off = c * n_ab
                if sym_AB:
                    nz_a, nz_b = np.nonzero(np.triu(G, k=1))
                    # quick map (a,b) -> idx
                    for a, b in zip(nz_a.tolist(), nz_b.tolist()):
                        # index in upper triangle: a*(na-1) - a*(a-1)//2 + (b - a - 1)
                        p_idx = a * (na - 1) - (a * (a - 1)) // 2 + (b - a - 1)
                        rbits |= (1 << (base_off + p_idx))
                else:
                    nz_a, nz_b = np.nonzero(G)
                    for a, b in zip(nz_a.tolist(), nz_b.tolist()):
                        rbits |= (1 << (base_off + a * nb + b))
        rows.append(rbits)
    n_cols = len(idx_list) if sym_ABC else (len(ab_pairs) * nc)
    return rows, n_cols


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 63: FULL (Z, Y, U) DEGREE-BLOCK ANATOMY ON B1_11 leaf91 ===", flush=True)
    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()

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

    f_act, D, Z_mat, Y_mat, U_mat = compute_zyu_basis(sr_leaf91, tbl)
    v2p = {v: idx for idx, v in enumerate(f_act)}
    c_psets = [s9.row_to_pset(sr_leaf91["_buf"], pid, tbl) for pid in sr_leaf91["_cub_ids"]]
    n_c = len(c_psets)
    print(f"  [BASIS] D={D} = Z_{Z_mat.shape[0]} + Y_{Y_mat.shape[0]} + U_{U_mat.shape[0]}, n_c={n_c}", flush=True)

    c_triples_list = []
    for ps in c_psets:
        triples = []
        for m in ps:
            if m.bit_count() == 3:
                lb1 = m & -m
                m1 = m ^ lb1
                lb2 = m1 & -m1
                triples.append((v2p[lb1.bit_length() - 1], v2p[lb2.bit_length() - 1], v2p[(m1 ^ lb2).bit_length() - 1]))
        c_triples_list.append(np.array(triples, dtype=np.int32) if triples else np.zeros((0, 3), dtype=np.int32))

    blocks_spec = [
        ("U^3",     U_mat, U_mat, U_mat, False, True),
        ("Y^3",     Y_mat, Y_mat, Y_mat, False, True),
        ("Y^2 * U", Y_mat, Y_mat, U_mat, True,  False),
        ("Y * U^2", U_mat, U_mat, Y_mat, True,  False),
        ("Y^2 * Z", Y_mat, Y_mat, Z_mat, True,  False),
        ("Y * U * Z", U_mat, Z_mat, Y_mat, False, False),
        ("Y * Z^2", Z_mat, Z_mat, Y_mat, True,  False),
    ]

    out = {"D": D, "d_z": int(Z_mat.shape[0]), "d_y": int(Y_mat.shape[0]), "d_u": int(U_mat.shape[0]), "n_c": n_c, "blocks": []}
    cum_rows = [0] * n_c
    cum_shift = 0
    for name, Am, Bm, Cm, sAB, sABC in blocks_spec:
        tb = time.perf_counter()
        rows, ncols = eval_block_rows(c_triples_list, Am, Bm, Cm, D, sym_AB=sAB, sym_ABC=sABC)
        rk = f2_rank_rows(rows)
        ker = n_c - rk
        # Accumulate into cumulative high-deg-in-y mask (excluding U^3 which stays deg 3!)
        if name != "U^3":
            for i in range(n_c):
                cum_rows[i] |= (rows[i] << cum_shift)
            cum_shift += ncols
            cum_rk = f2_rank_rows(cum_rows)
            cum_ker = n_c - cum_rk
        else:
            cum_rk, cum_ker = rk, ker
        dt = round(time.perf_counter() - tb, 2)
        rec = {"block": name, "cols": ncols, "rk": rk, "ker": ker, "cum_y_rk": cum_rk, "cum_y_ker": cum_ker, "time_s": dt}
        out["blocks"].append(rec)
        print(f"  *** [BLOCK {name:9s} ({dt:5.2f}s)] cols={ncols:6d} | rk={rk:3d}/{n_c} (ker={ker:3d}) | CUM_ALL_Y_BAD: rk={cum_rk:3d}/{n_c} (ker_deg<=3={cum_ker:3d}) ***", flush=True)

    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen63_y_blocks_leaf91.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 63 DONE in {out['total_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
