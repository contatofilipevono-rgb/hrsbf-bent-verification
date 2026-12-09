#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 71 — RANK-1 SHATTER CENSUS ON {3, 29, 35, 61} + B0_11 e=29 beta TOWER PROBE!
Gen 70 discovered that on B0_11 e=29 beta:
  - L_aff(Z) has a rank-1 row (plus two rank-2 rows) and dim(U_0_common_ker) = 10/35!
  - Cutting JUST 1 BIT (alpha_Z in {0, 1}) shattered the dead plateau:
    quads jumped 19 -> 30 (+11 quads!) and opened a tiny Z_8 (32 roots) tower on BOTH sides!
Gen 71:
  1. Checks L_aff(Z) rank-1 / rank-2 shatter forms on ALL hard B0_11 Class I reps:
     e=29 (beta & gamma), e=3 (beta), e=35 (beta), e=61 (beta)!
  2. On B0_11 e=29 beta, expands the 2 x 32 = 64 leaves of (alpha_Z in {0,1}) -> Z_8 (32)
     and measures the exact next subtower / UNSAT closure rate!
"""

import json
import subprocess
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
import audit_profile_and_overlap as apo
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen44_rk2_l3_close as g44
import alphaevolve_gen70_rank1_shatter as g70


def build_b011_leaf(e_val, branch, env_b011, libs, ps_ell0, beta_rows, gamma_rows):
    s60 = spois.s60c
    lib9, tbl0 = libs[1], env_b011["tbl"]
    sr = spois.fix_a14_fiber(env_b011, e_val, lib9)
    sr, _ = s60.inject_psets_into_s9(sr, [ps_ell0], lib9, tbl0)
    rows = beta_rows if branch == "beta" else gamma_rows
    m32_t = {
        z: next(iter({(int(r[ci]) // 16) & 1 for r in rows}))
        for ci, z in enumerate(h.reps[1:], start=1)
        if len({(int(r[ci]) // 16) & 1 for r in rows}) == 1
    }
    sr, _ = g44.inject_mod32_quads(sr, env_b011, m32_t, lib9)
    f_e = sorted(i for i in range(111) if i not in sr["_lin_pivs"])
    o_e, b_e, _, _ = s60.build_affine_tt_basis(env_b011["o_tt_111"], env_b011["b_tt_111"], sr["_lin_pivs"], f_e)
    pois_set = {(128, 0)} if branch == "beta" else {(0, 64)}
    pois = spois.extract_poisson_joint_ideal(o_e, b_e, f_e, pois_set, max_deg=3, seed=71000 + e_val * 10 + (0 if branch == "beta" else 1))
    sr, _ = s60.inject_psets_into_s9(sr, pois["psets_le2"] + pois["psets_deg3"], lib9, tbl0)
    return sr


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 71: RANK-1 SHATTER CENSUS ON {29, 3, 35, 61} + e=29 beta DEPTH-2 PROBE ===", flush=True)
    cb_bin = Path("/tmp/change_basis_g71")
    subprocess.run(["g++", "-O3", "-march=native", str(_HERE / "change_basis.cpp"), "-o", str(cb_bin)], check=True)

    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()
    beta_rows, gamma_rows, _ = apo.profiles()

    env0 = spois.build_cell_root_sound("B0_11", libs)
    tbl0 = env0["tbl"]
    sr_L0, _ = s60.inject_psets_into_s9(env0["root"], [engine.L_B011_PSET], lib9, tbl0)
    env_b011 = {**env0, "root": sr_L0}
    cb0, orig0 = env0["cb111"], env0["origin111"]
    ell0_mask = h.mask([1, 9, 15, 28])
    ps_ell0 = {1 << i for i, v in enumerate(cb0) if (v & ell0_mask).bit_count() & 1} | ({0} if (orig0 & ell0_mask).bit_count() & 1 else set())

    out = {"census": [], "e29_beta_depth2": None}

    # 1. Census across e=29 (gamma), e=3 (beta), e=35 (beta), e=61 (beta)
    for e_val, br in [(29, "gamma"), (3, "beta"), (35, "beta"), (61, "beta")]:
        sr = build_b011_leaf(e_val, br, env_b011, libs, ps_ell0, beta_rows, gamma_rows)
        info = g70.analyze_and_shatter(f"B0_11_e{e_val}_{br}", sr, tbl0, cb_bin, lib9, lib_fast, do_shatter=True)
        out["census"].append(info)

    # 2. Deep dive on B0_11 e=29 beta: extract alpha_Z -> split {0, 1} -> expand all 32 Z_8 roots on alpha_Z=0!
    print("\n=== DEEP DIVE: B0_11 e=29 beta (alpha_Z=0 -> Z_8 32 roots -> next subtower) ===", flush=True)
    sr_29 = build_b011_leaf(29, "beta", env_b011, libs, ps_ell0, beta_rows, gamma_rows)
    # Re-extract alpha_Z using g70 helper logic
    info_29 = g70.analyze_and_shatter("B0_11_e29_beta_check", sr_29, tbl0, cb_bin, lib9, lib_fast, do_shatter=False)
    # Find alpha_Z mask cleanly
    active = sorted(i for i in range(111) if i not in sr_29["_lin_pivs"])
    n = len(active)
    mons, cols, split, nq, nc = g70.g66.transform_state_to_zyu(sr_29, tbl0, cb_bin)
    z, y, u = split
    d_zy = z + y
    labels = "Z" * z + "Y" * y + "U" * u
    from collections import defaultdict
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
    sp_aff = add_span(add_span(add_span({}, ["UUU", "UUY", "UYY", "YYY"]), ["UUZ", "UU"]), ["UZZ", "UYZ"])
    row_masks = h.annihilator(list(sp_aff.values()), nc)
    m = len(row_masks)
    B = [[0] * z for _ in range(m)]
    for mask, col_vec in blocks["UZ"]:
        bs = list(h.bits(mask))
        z_idx = next(b for b in bs if b < z)
        u_idx = next(b - d_zy for b in bs if b >= d_zy)
        ubit = 1 << u_idx
        for r_i, rm in enumerate(row_masks):
            if ((col_vec & rm).bit_count() & 1):
                B[r_i][z_idx] ^= ubit
    rk1_alpha = None
    for l in range(m):
        if g70.mat_rank_rows(B[l]) == 1:
            rk1_alpha = sum((1 << i) for i in range(z) if B[l][i])
            break
    assert rk1_alpha is not None

    # Map rk1_alpha to native s9 mask
    v2p = {v: i for i, v in enumerate(active)}
    polar = []
    for pid in sr_29["_quad_ids"]:
        ps = s9.row_to_pset(sr_29["_buf"], pid, tbl0)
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
    Z_bas = g70.g66.span_extend(R, [1 << i for i in range(n)])
    evals = []
    for pid in sr_29["_quad_ids"]:
        ps = s9.row_to_pset(sr_29["_buf"], pid, tbl0)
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
    Y_coords = g70.g66.span_extend(U_coords, [1 << i for i in range(len(R))])
    new_basis = Z_bas + [h.xor_selected(R, x) for x in Y_coords] + [h.xor_selected(R, x) for x in U_coords]
    aug = [(new_basis[i] | (1 << (n + i))) for i in range(n)]
    for col in range(n):
        piv_r = next(r for r in range(col, n) if (aug[r] >> col) & 1)
        aug[col], aug[piv_r] = aug[piv_r], aug[col]
        for r in range(n):
            if r != col and ((aug[r] >> col) & 1):
                aug[r] ^= aug[col]
    dual_forms = [sum((((aug[i] >> (n + j)) & 1) << i) for i in range(n)) for j in range(n)]
    f_act_m = 0
    for j in h.bits(rk1_alpha):
        f_act_m ^= dual_forms[j]
    alpha_s9 = sum((1 << active[pos]) for pos in h.bits(f_act_m))

    d2_summary = []
    for eps in (0, 1):
        sr_a = s9.run_branch_cascade(lib9, sr_29["_buf"], sr_29["_quad_ids"], sr_29["_cub_ids"], sr_29["_lin_pivs"],
                                     [(alpha_s9, eps)], tbl0, max_xl_rounds=80, verify_subst=False)
        _, bt = g44.pick_best_branching_subtower(sr_a, tbl0, lib_fast)
        closed_cnt = 0
        next_towers = Counter()
        dims = Counter()
        for r in bt["roots"]:
            eqs = engine.point_to_extra_lin_eqs(r, bt["z_dim"], bt["P_proj"], bt["f_act"])
            sr_c = s9.run_branch_cascade(lib9, sr_a["_buf"], sr_a["_quad_ids"], sr_a["_cub_ids"], sr_a["_lin_pivs"],
                                         eqs, tbl0, max_xl_rounds=80, verify_subst=False)
            if sr_c["closed_unsat"]:
                closed_cnt += 1
            else:
                sig = ssig.state_sig(sr_c)
                dims[(sig["dim"], sig["quads"])] += 1
                _, bt2 = g44.pick_best_branching_subtower(sr_c, tbl0, lib_fast)
                next_towers[(bt2["z_dim"], bt2["n_roots"]) if bt2 else None] += 1
        print(f"  *** [e=29 beta alpha_Z={eps}] Z_{bt['z_dim']} ({bt['n_roots']} roots) -> "
              f"CLOSED={closed_cnt}/{bt['n_roots']} | surv_dims={dict(dims)} | next_towers={dict(next_towers)} ***", flush=True)
        d2_summary.append({
            "eps": eps, "z_dim": bt["z_dim"], "n_roots": bt["n_roots"],
            "closed": closed_cnt, "surv_dims": {str(k): v for k, v in dims.items()},
            "next_towers": {str(k): v for k, v in next_towers.items()},
        })
    out["e29_beta_depth2"] = d2_summary
    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen71_e29_rank1_close.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 71 DONE in {out['total_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
