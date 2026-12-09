#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 70 — RANK-1 PENCIL ANATOMY & s9 SHATTER TEST ON B0_11 e=29 beta & B1_11 leaf91!
Gen 69 v3 discovered:
  - B0_11 e=29 beta (m=101, k=43, n=35): min_single=1, best_GC_rank=1 (61,766/1M hits at t=5!), 1-vec eq-rank=25/35!
  - B1_11 leaf91    (m=55,  k=41, n=30): min_single=15, best_GC_rank=10, 1-vec eq-rank=[16,17]/30!
Gen 70:
  1. Computes the exact rank histogram of all m basis rows B_l, and checks if there is a FIXED subspace
     U_0 <= U (or Z_0 <= Z) in the common kernel of ALL B_l (explaining the 25/35 and 17/30 defect!).
  2. Collects ALL distinct rank-1 (and rank<=2) matrices B(c) = alpha(Z) * beta(U)^T in B0_11 e=29 beta,
     measures dim(span(alpha)) and dim(span(beta)), and checks what their full equations look like.
  3. Maps the top alpha(Z) linear forms back to native s9 coordinates (0..110) and tests splitting on
     1, 2, 3, 4 of them in s9 to see if B0_11 e=29 beta shatters / opens a small Z-tower / closes UNSAT!
"""

import json
import subprocess
import sys
import time
from collections import Counter, defaultdict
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
import b111_census as bc
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen44_rk2_l3_close as g44
import alphaevolve_gen66_bilinear_pencil_syzygy as g66


def mat_rank_rows(rows):
    return h.rank([int(r) for r in rows if int(r)])


def analyze_and_shatter(tag, sr, tbl, cb_bin, lib9, lib_fast, do_shatter=False):
    t0 = time.perf_counter()
    active = sorted(i for i in range(111) if i not in sr["_lin_pivs"])
    n = len(active)
    # Recompute new_basis = Z + Y + U exactly as in g66 so we can map alpha(Z) back to native s9 coords!
    mons, cols, split, nq, nc = g66.transform_state_to_zyu(sr, tbl, cb_bin)
    z, y, u = split
    d_zy = z + y
    labels = "Z" * z + "Y" * y + "U" * u
    blocks = defaultdict(list)
    for mask, vec in zip(mons, cols):
        key = "".join(sorted(labels[i] for i in h.bits(mask)))
        blocks[key].append((mask, vec >> nq))

    def add_span(base, keys):
        base = dict(base)
        for k in keys:
            for _, v in blocks[k]:
                w = h.reduce(v, base)
                if w:
                    base[w.bit_length() - 1] = w
        return base

    sp_r3 = add_span({}, ["UUU", "UUY", "UYY", "YYY"])
    sp_u2 = add_span(sp_r3, ["UUZ", "UU"])
    sp_aff_zy = add_span(sp_u2, ["UZZ", "UYZ"])
    row_masks = h.annihilator(list(sp_aff_zy.values()), nc)
    m = len(row_masks)

    # Build B_l[i] (int mask over 0..u-1) and L0_l (int mask over 0..u-1)
    B = [[0] * z for _ in range(m)]
    L0 = [0] * m
    for mask, col_vec in blocks["UZ"]:
        bs = list(h.bits(mask))
        z_idx = next(b for b in bs if b < z)
        u_idx = next(b - d_zy for b in bs if b >= d_zy)
        ubit = 1 << u_idx
        for r_i, rm in enumerate(row_masks):
            if ((col_vec & rm).bit_count() & 1):
                B[r_i][z_idx] ^= ubit
    for mask, col_vec in blocks["U"]:
        bs = list(h.bits(mask))
        u_idx = bs[0] - d_zy
        ubit = 1 << u_idx
        for r_i, rm in enumerate(row_masks):
            if ((col_vec & rm).bit_count() & 1):
                L0[r_i] ^= ubit

    # 1. Common right-kernel U_0 (u_vec in F_2^u with B_l * u_vec = 0 for ALL l) and left-kernel Z_0!
    all_u_rows = [r for l in range(m) for r in B[l] if r]
    rk_u_span = h.rank(all_u_rows)
    dim_U0 = u - rk_u_span

    all_z_rows = []
    for l in range(m):
        for j in range(u):
            zr = 0
            for i in range(z):
                if (B[l][i] >> j) & 1:
                    zr |= (1 << i)
            if zr:
                all_z_rows.append(zr)
    rk_z_span = h.rank(all_z_rows)
    dim_Z0 = z - rk_z_span

    # 2. Rank histogram of individual basis rows B_l
    single_rks = [mat_rank_rows(B[l]) for l in range(m)]
    rk_hist = dict(sorted(Counter(single_rks).items()))
    print(f"\n=== [GEN 70 {tag}] m={m}, Z={z}, Y={y}, U={u} | dim(U_0_common_ker)={dim_U0}/{u} | dim(Z_0_common_ker)={dim_Z0}/{z} ===", flush=True)
    print(f"  [SINGLE-ROW RANK HIST] {rk_hist}", flush=True)

    # Extract all rank-1 basis rows directly!
    rk1_list = []
    for l in range(m):
        if single_rks[l] == 1:
            # Find unique nonzero u_vec beta and alpha_mask over Z
            beta = next(r for r in B[l] if r)
            alpha = 0
            for i in range(z):
                if B[l][i]:
                    assert B[l][i] == beta
                    alpha |= (1 << i)
            rk1_list.append((l, alpha, beta, L0[l]))

    # Also check how many rank-1 rows come from ALL pairs (l1, l2) of basis rows!
    rk1_alphas = [a for _, a, _, _ in rk1_list]
    rk1_betas = [b for _, _, b, _ in rk1_list]
    print(f"  [BASIS RANK-1 ROWS] count={len(rk1_list)} | dim(span(alpha_Z))={h.rank(rk1_alphas)} | dim(span(beta_U))={h.rank(rk1_betas)}", flush=True)
    for idx, (l, a, b, l0) in enumerate(rk1_list[:12]):
        print(f"    rk1[{idx}] row={l}: wt(alpha_Z)={a.bit_count()}, wt(beta_U)={b.bit_count()}, L0_eq_0={l0==0}, L0_eq_beta={l0==b}", flush=True)

    # Also check: what is the subspace of B_l that have rank <= 2?
    rk2_cnt = sum(1 for r in single_rks if r <= 2)
    print(f"  [BASIS RANK<=2 ROWS] count={rk2_cnt}/{m}", flush=True)

    res = {
        "tag": tag, "m": m, "z": z, "y": y, "u": u,
        "dim_U0_common_ker": dim_U0, "dim_Z0_common_ker": dim_Z0,
        "single_rank_hist": rk_hist,
        "n_basis_rk1": len(rk1_list),
        "dim_span_alpha_Z": h.rank(rk1_alphas),
        "dim_span_beta_U": h.rank(rk1_betas),
    }

    if do_shatter and len(rk1_list) > 0:
        # Map alpha_Z forms back to native s9 coordinates (0..110)!
        # Reconstruct Z basis vectors in active-coord space (0..n-1)
        # Note: in g66, new_basis = Z + Y + U (each vector is an n-bit mask in active coords).
        # The coordinate functional z_i on active vector v is (M^{-1} v)_i, where M has columns = new_basis!
        # Let's compute Z, Y, U directly from sr's quadratics:
        q_ids = sr["_quad_ids"]
        v2p = {v: i for i, v in enumerate(active)}
        polar = []
        for pid in q_ids:
            ps = spois.s9.row_to_pset(sr["_buf"], pid, tbl)
            Bm = [0] * n
            for mon in ps:
                if mon.bit_count() == 2:
                    a0 = (mon & -mon).bit_length() - 1
                    b0 = (mon ^ (1 << a0)).bit_length() - 1
                    ai, bi = v2p[a0], v2p[b0]
                    Bm[ai] ^= (1 << bi)
                    Bm[bi] ^= (1 << ai)
            polar.extend(Bm)
        R = h.annihilator(polar, n)
        Z_bas = g66.span_extend(R, [1 << i for i in range(n)])
        # Build dual basis functionals for Z_bas (mod R): a linear form f_i in F_2^n vanishing on R
        # with f_i . Z_bas[j] = delta_{ij}!
        # Solve M^T * f = e_i where rows of M^T are new_basis = Z_bas + R (len n)
        evals = []
        for pid in q_ids:
            ps = spois.s9.row_to_pset(sr["_buf"], pid, tbl)
            terms = []
            for mon in ps:
                if mon:
                    lm = 0
                    tmp = mon
                    while tmp:
                        lb = tmp & -tmp
                        lm |= (1 << v2p[lb.bit_length() - 1])
                        tmp ^= lb
                    terms.append(lm)
            evals.append(sum(((sum((v & t) == t for t in terms) & 1) << i) for i, v in enumerate(R)))
        U_coords = h.annihilator(evals, len(R))
        Y_coords = g66.span_extend(U_coords, [1 << i for i in range(len(R))])
        Y_bas = [h.xor_selected(R, x) for x in Y_coords]
        U_bas = [h.xor_selected(R, x) for x in U_coords]
        new_basis = Z_bas + Y_bas + U_bas
        assert len(Z_bas) == z and len(Y_bas) == y and len(U_bas) == u

        # Invert n x n GF(2) matrix whose rows are new_basis -> columns of inv are dual functionals!
        aug = [(new_basis[i] | (1 << (n + i))) for i in range(n)]
        for col in range(n):
            piv_r = next(r for r in range(col, n) if (aug[r] >> col) & 1)
            aug[col], aug[piv_r] = aug[piv_r], aug[col]
            for r in range(n):
                if r != col and ((aug[r] >> col) & 1):
                    aug[r] ^= aug[col]
        # Dual functional for new_basis[j] (j=0..n-1): bit i is ((aug[i] >> (n + j)) & 1)
        dual_forms = [sum((((aug[i] >> (n + j)) & 1) << i) for i in range(n)) for j in range(n)]
        # Verify duality!
        for j in range(z):
            assert ((dual_forms[j] & new_basis[j]).bit_count() & 1) == 1
            for r in R:
                assert ((dual_forms[j] & r).bit_count() & 1) == 0

        # Deduplicate independent alpha_Z forms
        indep_alphas = []
        piv_a = {}
        for a in rk1_alphas:
            v = a
            while v:
                p = v.bit_length() - 1
                if p in piv_a:
                    v ^= piv_a[p]
                else:
                    piv_a[p] = v
                    indep_alphas.append(a)
                    break

        def alpha_to_s9_mask(a_mask):
            # Combine dual_forms[j] for j in bits(a_mask), then map active pos -> global 111-var mask
            f_act_m = 0
            for j in h.bits(a_mask):
                f_act_m ^= dual_forms[j]
            g_mask = 0
            for pos in h.bits(f_act_m):
                g_mask |= (1 << active[pos])
            return g_mask

        # Test splitting on k = 1, 2, 3, 4 independent alpha_Z forms in s9!
        shatter_results = []
        for k_cut in range(1, min(5, len(indep_alphas) + 1)):
            cut_masks = [alpha_to_s9_mask(indep_alphas[i]) for i in range(k_cut)]
            closed_cnt = 0
            sigs = []
            z_towers = []
            for eps in range(1 << k_cut):
                eqs = [(cut_masks[i], (eps >> i) & 1) for i in range(k_cut)]
                sr_c = spois.s9.run_branch_cascade(
                    lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"],
                    eqs, tbl, max_xl_rounds=80, verify_subst=False
                )
                if sr_c["closed_unsat"]:
                    closed_cnt += 1
                else:
                    sigs.append(ssig.state_sig(sr_c))
                    _, bt = g44.pick_best_branching_subtower(sr_c, tbl, lib_fast)
                    z_towers.append((bt["z_dim"], bt["n_roots"]) if bt else None)
            print(f"  *** [SHATTER {tag} k={k_cut} alpha_Z cuts] CLOSED={closed_cnt}/{1<<k_cut} | "
                  f"surv_sigs={sigs[:3]} | surv_ztowers={z_towers[:4]} ***", flush=True)
            shatter_results.append({
                "k": k_cut, "closed": closed_cnt, "total": 1 << k_cut,
                "sample_surv_sigs": sigs[:4], "sample_ztowers": z_towers[:4],
            })
        res["shatter"] = shatter_results
    return res


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 70: RANK-1 PENCIL ANATOMY & s9 SHATTER TEST ===", flush=True)
    cb_bin = Path("/tmp/change_basis_g70")
    subprocess.run(["g++", "-O3", "-march=native", str(_HERE / "change_basis.cpp"), "-o", str(cb_bin)], check=True)

    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()
    out = {"targets": []}

    # 1. B0_11 e=29 beta (has min_single = 1!)
    beta_rows, _, _ = apo.profiles()
    env0 = spois.build_cell_root_sound("B0_11", libs)
    tbl0 = env0["tbl"]
    sr_L0, _ = s60.inject_psets_into_s9(env0["root"], [engine.L_B011_PSET], lib9, tbl0)
    env_b011 = {**env0, "root": sr_L0}
    cb0, orig0 = env0["cb111"], env0["origin111"]
    ell0_mask = h.mask([1, 9, 15, 28])
    ps_ell0 = {1 << i for i, v in enumerate(cb0) if (v & ell0_mask).bit_count() & 1} | ({0} if (orig0 & ell0_mask).bit_count() & 1 else set())
    sr_29 = spois.fix_a14_fiber(env_b011, 29, lib9)
    sr_29, _ = s60.inject_psets_into_s9(sr_29, [ps_ell0], lib9, tbl0)
    m32_t = {z: next(iter({(int(r[ci]) // 16) & 1 for r in beta_rows})) for ci, z in enumerate(h.reps[1:], start=1) if len({(int(r[ci]) // 16) & 1 for r in beta_rows}) == 1}
    sr_29, _ = g44.inject_mod32_quads(sr_29, env_b011, m32_t, lib9)
    f_e = sorted(i for i in range(111) if i not in sr_29["_lin_pivs"])
    o_e, b_e, _, _ = s60.build_affine_tt_basis(env_b011["o_tt_111"], env_b011["b_tt_111"], sr_29["_lin_pivs"], f_e)
    pois = spois.extract_poisson_joint_ideal(o_e, b_e, f_e, {(128, 0)}, max_deg=3, seed=66200)
    sr_29, _ = s60.inject_psets_into_s9(sr_29, pois["psets_le2"] + pois["psets_deg3"], lib9, tbl0)
    out["targets"].append(analyze_and_shatter("B0_11_e29_beta", sr_29, tbl0, cb_bin, lib9, lib_fast, do_shatter=True))

    # 2. B1_11 leaf91 (check dim(U_0) and single-row rank histogram!)
    Path("gen35").mkdir(exist_ok=True)
    patterns = bc.audited_profiles()
    env1 = spois.build_cell_root_sound("B1_11", libs)
    root1, tbl1 = env1["root"], env1["tbl"]
    start1, direct1 = env1["origin111"], env1["cb111"]
    value, form = bc.symmetry(1, "label")
    extra = [(h.mapv(direct1, f), h.dot(f, value ^ start1)) for f in env1["a14_forms"]]
    extra.append((h.mapv(direct1, form), h.dot(form, start1)))
    st = s9.run_branch_cascade(lib9, root1["_buf"], root1["_quad_ids"], root1["_cub_ids"], root1["_lin_pivs"], extra, tbl1, max_xl_rounds=25, verify_subst=True)
    act = sorted(set(range(111)) - st["_lin_pivs"].keys())
    _, _, y, dx = s60.build_affine_tt_basis(env1["o_tt_111"], env1["b_tt_111"], st["_lin_pivs"], act)
    _, _, common, _ = bc.conditions(start1 ^ h.xor_selected(direct1, y), [h.xor_selected(direct1, v) for v in dx], act, patterns)
    known = [s9.row_to_pset(st["_buf"], idx, tbl1) for idx in st["_quad_ids"]]
    sr_r1, _ = s60.inject_psets_into_s9(st, [common[i] for i in bc.rank_basis(common, known)], lib9, tbl1)
    tw1 = engine.extract_full_tower(sr_r1, tbl1, lib_fast, verify_zt=True)
    lf1 = next(l for l in reversed(tw1["levels"]) if l["q_mons"] and l["z_dim"])
    sr_z3 = s9.run_branch_cascade(lib9, sr_r1["_buf"], sr_r1["_quad_ids"], sr_r1["_cub_ids"], sr_r1["_lin_pivs"],
                                  engine.point_to_extra_lin_eqs(1, lf1["z_dim"], lf1["P_proj"], tw1["f_act"]), tbl1, max_xl_rounds=25, verify_subst=False)
    tw2 = engine.extract_full_tower(sr_z3, tbl1, lib_fast, verify_zt=True)
    lf2 = next(l for l in reversed(tw2["levels"]) if l["q_mons"] and l["z_dim"])
    sr_b1 = s9.run_branch_cascade(lib9, sr_z3["_buf"], sr_z3["_quad_ids"], sr_z3["_cub_ids"], sr_z3["_lin_pivs"],
                                  engine.point_to_extra_lin_eqs(4, lf2["z_dim"], lf2["P_proj"], tw2["f_act"]), tbl1, max_xl_rounds=25, verify_subst=False)
    out["targets"].append(analyze_and_shatter("B1_11_leaf91", sr_b1, tbl1, cb_bin, lib9, lib_fast, do_shatter=False))

    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen70_rank1_shatter.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 70 DONE in {out['total_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
