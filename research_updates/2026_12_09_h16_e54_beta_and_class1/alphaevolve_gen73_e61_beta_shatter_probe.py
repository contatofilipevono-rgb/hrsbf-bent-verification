#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 73 — B0_11 e=61 beta 1-BIT RANK-1 SHATTER (8 LEAVES!) + GAMMA RANK-0/1 CENSUS!
Gen 71 discovered:
  - B0_11 e=61 beta has a rank-1 row in L_aff(Z); cutting 1 bit (alpha_Z in {0,1}) replaces the 8,256-root Z_14
    with just 2 x Z_3(4) = 8 tiny leaves (1,032x reduction!)!
  - B0_11 e=29 gamma has FOUR rank-0 rows (B_l == 0 identically!).
Gen 73:
  1. Expands ALL 8 leaves of B0_11 e=61 beta (alpha_Z in {0,1} -> Z_3 (4 roots)) in s9,
     checks immediate UNSAT / next subtowers, and inspects L_aff(Z) rank-0/1 on a surviving leaf!
  2. Runs the L_aff(Z) rank-0/1 census on B0_11 e=3 gamma, e=35 gamma, and e=61 gamma!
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
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen44_rk2_l3_close as g44
import alphaevolve_gen70_rank1_shatter as g70
import alphaevolve_gen71_e29_rank1_close as g71


def extract_first_rk1_alpha_s9(sr, tbl, cb_bin):
    active = sorted(i for i in range(111) if i not in sr["_lin_pivs"])
    n = len(active)
    mons, cols, split, nq, nc = g70.g66.transform_state_to_zyu(sr, tbl, cb_bin)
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
    if rk1_alpha is None:
        return None
    v2p = {v: i for i, v in enumerate(active)}
    polar = []
    for pid in sr["_quad_ids"]:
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
    Z_bas = g70.g66.span_extend(R, [1 << i for i in range(n)])
    evals = []
    for pid in sr["_quad_ids"]:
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
    return sum((1 << active[pos]) for pos in h.bits(f_act_m))


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 73: e=61 beta 8-LEAF SHATTER + GAMMA {3,35,61} CENSUS ===", flush=True)
    cb_bin = Path("/tmp/change_basis_g73")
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

    out = {"gamma_census": [], "e61_beta_8leaves": []}

    # 1. Gamma census on e=3, 35, 61
    for e_val in (3, 35, 61):
        sr = g71.build_b011_leaf(e_val, "gamma", env_b011, libs, ps_ell0, beta_rows, gamma_rows)
        info = g70.analyze_and_shatter(f"B0_11_e{e_val}_gamma", sr, tbl0, cb_bin, lib9, lib_fast, do_shatter=True)
        out["gamma_census"].append(info)

    # 2. Expand ALL 8 leaves of B0_11 e=61 beta (alpha_Z in {0,1} -> Z_3 (4 roots))!
    print("\n=== DEEP DIVE: B0_11 e=61 beta (alpha_Z in {0,1} -> Z_3 4 roots = 8 leaves) ===", flush=True)
    sr_61 = g71.build_b011_leaf(61, "beta", env_b011, libs, ps_ell0, beta_rows, gamma_rows)
    alpha_s9 = extract_first_rk1_alpha_s9(sr_61, tbl0, cb_bin)
    assert alpha_s9 is not None

    first_surv = None
    for eps in (0, 1):
        sr_a = s9.run_branch_cascade(lib9, sr_61["_buf"], sr_61["_quad_ids"], sr_61["_cub_ids"], sr_61["_lin_pivs"],
                                     [(alpha_s9, eps)], tbl0, max_xl_rounds=80, verify_subst=False)
        _, bt = g44.pick_best_branching_subtower(sr_a, tbl0, lib_fast)
        for r in bt["roots"]:
            eqs = engine.point_to_extra_lin_eqs(r, bt["z_dim"], bt["P_proj"], bt["f_act"])
            sr_c = s9.run_branch_cascade(lib9, sr_a["_buf"], sr_a["_quad_ids"], sr_a["_cub_ids"], sr_a["_lin_pivs"],
                                         eqs, tbl0, max_xl_rounds=80, verify_subst=False)
            sig = ssig.state_sig(sr_c)
            bt2_info = None
            if not sr_c["closed_unsat"]:
                _, bt2 = g44.pick_best_branching_subtower(sr_c, tbl0, lib_fast)
                bt2_info = (bt2["z_dim"], bt2["n_roots"]) if bt2 else None
                if first_surv is None:
                    first_surv = (eps, r, sr_c)
            print(f"  [e=61 beta eps={eps} r={r}] sig={sig} | next_tower={bt2_info}", flush=True)
            out["e61_beta_8leaves"].append({"eps": eps, "r": int(r), "sig": sig, "next_tower": bt2_info})

    # Inspect L_aff(Z) on the first surviving leaf of e=61 beta!
    if first_surv is not None:
        eps0, r0, sr_surv = first_surv
        print(f"\n=== CHECKING L_aff(Z) ON SURVIVING LEAF (e=61 beta eps={eps0} r={r0}) ===", flush=True)
        out["e61_surv_pencil"] = g70.analyze_and_shatter(f"e61_beta_eps{eps0}_r{r0}", sr_surv, tbl0, cb_bin, lib9, lib_fast, do_shatter=True)

    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen73_e61_shatter.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 73 DONE in {out['total_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
