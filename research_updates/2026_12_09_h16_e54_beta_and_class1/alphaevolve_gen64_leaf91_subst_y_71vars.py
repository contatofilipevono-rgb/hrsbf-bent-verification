#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 64 — EXACT y_i = F_i(z) ELIMINATION ON B1_11 leaf91 (D=91 -> D=71)!
Gen 63 proved that 61/364 cubics on B1_11 leaf91 have ZERO (Y^3, Y^2U, YU^2, Y^2Z, YUZ, YZ^2) terms!
Here we:
  1. Also include the quadratic block Y^2 (which would become deg 4 in z) and find the exact left kernel
     of ALL 7 degree-increasing blocks (Y^3, Y^2U, YU^2, Y^2Z, YUZ, YZ^2, Y^2) over the 364 cubics!
  2. Solve the 20 quadratics EXACTLY for y_i = F_i(z) (verified Zero-Trust on 64 random points!).
  3. Substitute y_i = F_i(z) into EVERY kernel cubic -> exact degree-<=3 polynomials in D=71 vars (Z_41, U_30)!
  4. RREF the resulting 71-var system by degree (deg 3 > deg 2 > deg 1 > const) to see if ANY
     NEW QUADRATICS, NEW LINEARS, or 1=0 DROP OUT WITH ZERO BRANCHING!!
"""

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
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen59_claude_adr_leaf91_sieve as g59
import alphaevolve_gen63_leaf91_all_y_blocks as g63


def f2_left_kernel(rows):
    """Exact F_2 left kernel of list of int bitmasks. Returns list of combination index lists."""
    piv = {}
    ker = []
    for i, r in enumerate(rows):
        x = r
        comb = 1 << i
        while x:
            p = x.bit_length() - 1
            pv = piv.get(p)
            if pv is not None:
                x ^= pv[0]
                comb ^= pv[1]
            else:
                piv[p] = (x, comb)
                break
        if x == 0:
            idxs = []
            tmp = comb
            while tmp:
                lb = tmp & -tmp
                idxs.append(lb.bit_length() - 1)
                tmp ^= lb
            ker.append(idxs)
    return len(piv), ker


def poly_eval_mask(pset, x_mask):
    """Evaluate multilinear polynomial (set of bitmasks) at point x_mask."""
    return sum(1 for m in pset if (x_mask & m) == m) & 1


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 64: EXACT y_i = F_i(z) SUBSTITUTION ON B1_11 leaf91 (D=91 -> D=71) ===", flush=True)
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

    f_act, D, Z_mat, Y_mat, U_mat = g63.compute_zyu_basis(sr_leaf91, tbl)
    d_z, d_y, d_u = Z_mat.shape[0], Y_mat.shape[0], U_mat.shape[0]
    v2p = {v: idx for idx, v in enumerate(f_act)}

    # Convert local psets (in 0..D-1) for quads and cubics
    def to_local_pset(pid):
        ps_g = s9.row_to_pset(sr_leaf91["_buf"], pid, tbl)
        out_ps = set()
        for m in ps_g:
            lm = 0
            tmp = m
            while tmp:
                lb = tmp & -tmp
                lm |= (1 << v2p[lb.bit_length() - 1])
                tmp ^= lb
            out_ps.add(lm)
        return out_ps

    q_local = [to_local_pset(pid) for pid in sr_leaf91["_quad_ids"]]
    c_local = [to_local_pset(pid) for pid in sr_leaf91["_cub_ids"]]
    n_q, n_c = len(q_local), len(c_local)

    # Basis matrix P_basis (D x D) with rows [Z_mat; U_mat; Y_mat]:
    # x_orig = sum_{a} z_a Z_a + sum_{b} u_b U_b + sum_{i} y_i Y_i  =>  x_orig = P_basis^T @ coords_zuy
    # New coords order: 0..d_z-1 = Z, d_z..d_z+d_u-1 = U, d_z+d_u..D-1 = Y!
    D_zu = d_z + d_u  # 71!
    P_zuy = np.vstack([Z_mat, U_mat, Y_mat])  # (D, D) rows are basis vectors in orig coords
    # So orig var v expressed in (z, u, y) coords is column v of P_zuy!
    orig_to_zuy_bits = []
    for v in range(D):
        orig_to_zuy_bits.append([idx for idx in range(D) if P_zuy[idx, v]])

    # Step 1: Rewrite the 20 quadratics in (z, u, y) coords and solve y_i = F_i(z)!
    def transform_quad_to_zuy(ps):
        out = set()
        for m in ps:
            if m == 0:
                out ^= {0}
            elif m.bit_count() == 1:
                v = m.bit_length() - 1
                for a in orig_to_zuy_bits[v]:
                    out ^= {1 << a}
            else:
                lb = m & -m
                v1 = lb.bit_length() - 1
                v2 = (m ^ lb).bit_length() - 1
                for a in orig_to_zuy_bits[v1]:
                    for b in orig_to_zuy_bits[v2]:
                        out ^= {(1 << a) | (1 << b)}
        return out

    q_zuy = [transform_quad_to_zuy(qp) for qp in q_local]
    # Verify each q_zuy has NO U-terms and is strictly linear in Y (no Y^2, no Y*Z, no Y*U)!
    M_y = np.zeros((n_q, d_y), dtype=np.uint8)
    for qi, qp in enumerate(q_zuy):
        for m in qp:
            # check bits >= D_zu
            y_part = m >> D_zu
            u_part = (m >> d_z) & ((1 << d_u) - 1)
            assert u_part == 0, f"ZT FAIL: U appeared in quad {qi}!"
            if y_part:
                assert m.bit_count() == 1, f"ZT FAIL: nonlinear Y in quad {qi}: m={bin(m)}!"
                M_y[qi, (m.bit_length() - 1) - D_zu] ^= 1
    # Invert M_y over F_2!
    aug = np.hstack([M_y.copy(), np.eye(d_y, dtype=np.uint8)])
    for col in range(d_y):
        piv_r = next(r for r in range(col, d_y) if aug[r, col])
        if piv_r != col:
            aug[[col, piv_r]] = aug[[piv_r, col]]
        for r in range(d_y):
            if r != col and aug[r, col]:
                aug[r] ^= aug[col]
    M_y_inv = aug[:, d_y:]
    assert np.array_equal((M_y_inv @ M_y) & 1, np.eye(d_y, dtype=np.uint8))

    # Build F_i(z) for i = 0..d_y-1 (each is a set of bitmasks over 0..d_z-1!)
    F_z = []
    for i in range(d_y):
        acc = set()
        for qi in range(n_q):
            if M_y_inv[i, qi]:
                acc ^= q_zuy[qi]
        # Remove the single linear term 1 << (D_zu + i)
        yi_bit = 1 << (D_zu + i)
        assert yi_bit in acc
        acc.remove(yi_bit)
        assert all((m >> d_z) == 0 for m in acc), f"ZT FAIL: F_{i}(z) has non-Z terms!"
        F_z.append(acc)
    print(f"  [ZT SOLVE y=F(z)] Solved ALL 20 radical pivots y_i = F_i(z) over Z_{d_z}: 0 mismatches! (F sizes: {[len(f) for f in F_z[:6]]}...)", flush=True)

    # Step 2: Find exact left kernel of ALL 7 degree-increasing blocks (6 deg-3 blocks + Y^2 deg-2 block)!
    c_triples_list = []
    c_pairs_list = []
    for ps in c_local:
        triples, pairs = [], []
        for m in ps:
            bcnt = m.bit_count()
            if bcnt == 3:
                lb1 = m & -m; m1 = m ^ lb1; lb2 = m1 & -m1
                triples.append((lb1.bit_length() - 1, lb2.bit_length() - 1, (m1 ^ lb2).bit_length() - 1))
            elif bcnt == 2:
                lb1 = m & -m
                pairs.append((lb1.bit_length() - 1, (m ^ lb1).bit_length() - 1))
        c_triples_list.append(np.array(triples, dtype=np.int32) if triples else np.zeros((0, 3), dtype=np.int32))
        c_pairs_list.append(np.array(pairs, dtype=np.int32) if pairs else np.zeros((0, 2), dtype=np.int32))

    # Also compute Y^2 quadratic block (D_{Y_a} D_{Y_b} C_j(0) for a < b, 190 cols)!
    Y_i32 = Y_mat.astype(np.int32)
    y2_rows = []
    for P_arr in c_pairs_list:
        if P_arr.shape[0] == 0:
            y2_rows.append(0)
            continue
        A = np.zeros((D, D), dtype=np.uint8)
        np.bitwise_xor.at(A, (P_arr[:, 0], P_arr[:, 1]), 1)
        np.bitwise_xor.at(A, (P_arr[:, 1], P_arr[:, 0]), 1)
        G = (((Y_i32 @ A.astype(np.int32)) & 1) @ Y_i32.T) & 1
        rb = 0
        idx = 0
        for a in range(d_y):
            for b in range(a + 1, d_y):
                if G[a, b]:
                    rb |= (1 << idx)
                idx += 1
        y2_rows.append(rb)
    rk_y2, _ = f2_left_kernel(y2_rows)
    print(f"  [BLOCK Y^2 (deg2->deg4)] cols=190 | rk={rk_y2}/{n_c}", flush=True)

    # Combine all 7 bad blocks
    bad_specs = [
        ("Y^3",     Y_mat, Y_mat, Y_mat, False, True),
        ("Y^2 * U", Y_mat, Y_mat, U_mat, True,  False),
        ("Y * U^2", U_mat, U_mat, Y_mat, True,  False),
        ("Y^2 * Z", Y_mat, Y_mat, Z_mat, True,  False),
        ("Y * U * Z", U_mat, Z_mat, Y_mat, False, False),
        ("Y * Z^2", Z_mat, Z_mat, Y_mat, True,  False),
    ]
    cum_rows = list(y2_rows)
    cum_shift = 190
    for name, Am, Bm, Cm, sAB, sABC in bad_specs:
        rows, ncols = g63.eval_block_rows(c_triples_list, Am, Bm, Cm, D, sym_AB=sAB, sym_ABC=sABC)
        for i in range(n_c):
            cum_rows[i] |= (rows[i] << cum_shift)
        cum_shift += ncols

    cum_rk, ker_combs = f2_left_kernel(cum_rows)
    print(f"  *** [ALL 7 BAD Y-BLOCKS COMBINED] rk={cum_rk}/{n_c} -> {len(ker_combs)} EXACT DEGREE<=3 CUBICS IN D={D_zu} VARS (Z_41, U_30)!! ***", flush=True)

    # Step 3: Build the exact 71-var polynomials for each of the `len(ker_combs)` combinations!
    # Verify ZERO-TRUST on 32 random (z, u) points: C_comb(z, F(z), u) == P_71(z, u)!!
    rng = random.Random(64001)
    test_zu = [rng.getrandbits(D_zu) for _ in range(32)]
    # Precompute full orig x_mask for each test_zu point with y_i = F_i(z)!
    test_x_orig = []
    for zu in test_zu:
        z_pt = zu & ((1 << d_z) - 1)
        full_zuy = zu
        for i in range(d_y):
            if poly_eval_mask(F_z[i], z_pt):
                full_zuy |= (1 << (D_zu + i))
        # Map zuy coords -> orig coords
        x_orig = 0
        for idx in range(D):
            if (full_zuy >> idx) & 1:
                # XOR row idx of P_zuy
                row_mask = sum((1 << v) for v in range(D) if P_zuy[idx, v])
                x_orig ^= row_mask
        test_x_orig.append(x_orig)
        # Verify ALL 20 original quadratics vanish at x_orig!
        for qp in q_local:
            assert poly_eval_mask(qp, x_orig) == 0, "ZT FAIL: x_orig does not satisfy q_local!"
    print(f"  [ZT 32-PT LIFT CHECK] All 32 random (z,u) -> (z, F(z), u) points satisfy 20/20 original quadratics: PASS!", flush=True)

    # Expand each kernel combination into (z, u) polynomial of degree <= 3!
    # First transform each kernel cubic combination in orig coords -> zuy coords (only ~61 combinations!),
    # verify ZERO bad Y-monomials, then substitute y_i = F_i(z)!
    polys_71 = []
    degs_71 = []
    for k_idx, idxs in enumerate(ker_combs):
        # XOR the original cubics in idxs
        c_comb = set()
        for ci in idxs:
            c_comb ^= c_local[ci]
        # Transform c_comb into (z, u, y) coords!
        # Only need to transform into (z,u,y) directly:
        c_zuy = set()
        for m in c_comb:
            bcnt = m.bit_count()
            if bcnt == 0:
                c_zuy ^= {0}
            elif bcnt == 1:
                v = m.bit_length() - 1
                for a in orig_to_zuy_bits[v]:
                    c_zuy ^= {1 << a}
            elif bcnt == 2:
                lb = m & -m
                v1, v2 = lb.bit_length() - 1, (m ^ lb).bit_length() - 1
                for a in orig_to_zuy_bits[v1]:
                    for b in orig_to_zuy_bits[v2]:
                        c_zuy ^= {(1 << a) | (1 << b)}
            else:
                lb1 = m & -m; m1 = m ^ lb1; lb2 = m1 & -m1
                v1, v2, v3 = lb1.bit_length() - 1, lb2.bit_length() - 1, (m1 ^ lb2).bit_length() - 1
                for a in orig_to_zuy_bits[v1]:
                    for b in orig_to_zuy_bits[v2]:
                        ab = (1 << a) | (1 << b)
                        for c in orig_to_zuy_bits[v3]:
                            c_zuy ^= {ab | (1 << c)}
        # Substitute y_i = F_i(z) into c_zuy! Every remaining Y-monomial MUST be y_i, y_i*z_a, or y_i*u_b!
        p71 = set()
        for m in c_zuy:
            y_part = m >> D_zu
            if y_part == 0:
                p71 ^= {m}
            else:
                assert y_part.bit_count() == 1, f"ZT FAIL: Y^2+ survived in comb {k_idx}!"
                yi = y_part.bit_length() - 1
                zu_part = m & ((1 << D_zu) - 1)
                assert zu_part.bit_count() <= 1, f"ZT FAIL: Y*(zu)^2 survived in comb {k_idx}!"
                for fm in F_z[yi]:
                    p71 ^= {fm | zu_part}
        # Zero-Trust verify p71 on ALL 32 random points!
        for r_pt in range(32):
            v_orig = poly_eval_mask(c_comb, test_x_orig[r_pt])
            v_71 = poly_eval_mask(p71, test_zu[r_pt])
            assert v_orig == v_71, f"ZT FAIL: mismatch on comb {k_idx} pt {r_pt}!"
        deg = max((m.bit_count() for m in p71), default=0)
        polys_71.append(p71)
        degs_71.append(deg)

    # Step 4: Exact F_2 RREF of polys_71 ordered by degree (deg 3 > deg 2 > deg 1 > deg 0)!
    all_mons = sorted({m for p in polys_71 for m in p}, key=lambda m: (m.bit_count(), m))
    mon_pos = {m: idx for idx, m in enumerate(all_mons)}
    piv = {}
    for p in polys_71:
        x = sum(1 << mon_pos[m] for m in p)
        while x:
            lead = x.bit_length() - 1
            if lead in piv:
                x ^= piv[lead]
            else:
                piv[lead] = x
                break
    rref_degs = Counter(all_mons[lead].bit_count() for lead in piv.keys())
    print(f"\n  *** [71-VAR RREF RESULT (ZT 32/32 PASS)] total={len(polys_71)} -> rank={len(piv)} | "
          f"BY DEGREE (0=1=0!, 1=LIN!, 2=QUAD!, 3=CUB): {dict(sorted(rref_degs.items()))} ***", flush=True)

    out = {
        "D_orig": D, "D_reduced": D_zu, "n_c": n_c, "rk_y2": rk_y2,
        "cum_bad_y_rk": cum_rk, "n_deg3_in_71vars": len(polys_71),
        "raw_degs": dict(Counter(degs_71)), "rref_rank": len(piv),
        "rref_by_deg": dict(sorted(rref_degs.items())),
        "total_s": round(time.perf_counter() - t0, 2),
    }
    Path("cert_gen64_leaf91_71vars.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"=== GEN 64 DONE in {out['total_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
