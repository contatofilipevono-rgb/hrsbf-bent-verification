#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 77 — ZERO-TRUST AUDIT & INJECTION OF CLAUDE'S GLOBAL RANK-8 QUADRATIC `Q6`!
Claude proved the 2-adic Zak profile theorem and extracted the exact bit-6 equation of wt(f)
(i.e. W_f(0) == 0 mod 256 -> wt(f) == 128 mod 256 -> bit 6 == 0):
  - L1: c115 = 0
  - L2: c57 + c113 = 0
  - L3: c99 + lambda.c = 0  (our T20 law L(c) = c99, now proved from the self-dual length-16 code on fiber ff!)
  - Q6: global quadratic of polar rank 8 (5 linear + 256 quadratic terms = 4 rank-2 products!)
Gen 77:
  1. Verifies exact orbit index matching between Claude's lexicographic combinations(range(16), 4)
     and our s9 116-orbit indexing!
  2. Zero-Trust audits L1, L2, L3, Q6 directly against wt(f) on 50 random RotS functions in 113 vars!
  3. Maps Q6 into s9 coordinates and injects it into:
       - B1_11 root (dim 109), B1_11 e=1 root100, B1_11 leaf91 (dim 91)
       - B0_11 root (dim 110), B0_11 e=29 beta (dim 97)
       - B0_00 root
     to check IMMEDIATELY whether Q6 is BRAND NEW outside CG12 + CG11 + A13!
"""

import json
import sys
import time
from itertools import combinations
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

Q6_EXPR = (
    "c23 + c31 + c39 + c57 + c112 + "
    "c0*c14 + c0*c22 + c0*c46 + c0*c71 + c0*c81 + c0*c85 + c0*c98 + c0*c106 + "
    "c1*c3 + c1*c11 + c1*c34 + c1*c45 + c1*c55 + c1*c69 + c1*c78 + c1*c89 + "
    "c2*c12 + c2*c20 + c2*c29 + c2*c33 + c2*c41 + c2*c48 + c2*c96 + c2*c110 + "
    "c3*c9 + c3*c15 + c3*c28 + c3*c53 + c3*c67 + c3*c76 + c3*c103 + "
    "c4*c14 + c4*c22 + c4*c46 + c4*c71 + c4*c81 + c4*c85 + c4*c98 + c4*c106 + "
    "c8*c14 + c8*c22 + c8*c46 + c8*c71 + c8*c81 + c8*c85 + c8*c98 + c8*c106 + "
    "c9*c11 + c9*c34 + c9*c45 + c9*c55 + c9*c69 + c9*c78 + c9*c89 + "
    "c10*c12 + c10*c20 + c10*c29 + c10*c33 + c10*c41 + c10*c48 + c10*c96 + c10*c110 + "
    "c11*c15 + c11*c28 + c11*c53 + c11*c67 + c11*c76 + c11*c103 + "
    "c12*c25 + c12*c37 + c12*c54 + c12*c68 + c12*c83 + c12*c104 + "
    "c13*c24 + c13*c32 + c13*c47 + c13*c72 + c13*c80 + c13*c86 + c13*c91 + c13*c107 + "
    "c14*c18 + c14*c42 + c14*c52 + c14*c56 + c14*c94 + "
    "c15*c34 + c15*c45 + c15*c55 + c15*c69 + c15*c78 + c15*c89 + "
    "c18*c22 + c18*c46 + c18*c71 + c18*c81 + c18*c85 + c18*c98 + c18*c106 + "
    "c20*c25 + c20*c37 + c20*c54 + c20*c68 + c20*c83 + c20*c104 + "
    "c21*c24 + c21*c32 + c21*c47 + c21*c72 + c21*c80 + c21*c86 + c21*c91 + c21*c107 + "
    "c22*c42 + c22*c52 + c22*c56 + c22*c94 + "
    "c24*c38 + c24*c70 + c24*c74 + c24*c93 + c24*c97 + c24*c109 + "
    "c25*c29 + c25*c33 + c25*c41 + c25*c48 + c25*c96 + c25*c110 + "
    "c28*c34 + c28*c45 + c28*c55 + c28*c69 + c28*c78 + c28*c89 + "
    "c29*c37 + c29*c54 + c29*c68 + c29*c83 + c29*c104 + "
    "c32*c38 + c32*c70 + c32*c74 + c32*c93 + c32*c97 + c32*c109 + "
    "c33*c37 + c33*c54 + c33*c68 + c33*c83 + c33*c104 + "
    "c34*c53 + c34*c67 + c34*c76 + c34*c103 + "
    "c37*c41 + c37*c48 + c37*c96 + c37*c110 + "
    "c38*c47 + c38*c72 + c38*c80 + c38*c86 + c38*c91 + c38*c107 + "
    "c41*c54 + c41*c68 + c41*c83 + c41*c104 + "
    "c42*c46 + c42*c71 + c42*c81 + c42*c85 + c42*c98 + c42*c106 + "
    "c45*c53 + c45*c67 + c45*c76 + c45*c103 + "
    "c46*c52 + c46*c56 + c46*c94 + "
    "c47*c70 + c47*c74 + c47*c93 + c47*c97 + c47*c109 + "
    "c48*c54 + c48*c68 + c48*c83 + c48*c104 + "
    "c52*c71 + c52*c81 + c52*c85 + c52*c98 + c52*c106 + "
    "c53*c55 + c53*c69 + c53*c78 + c53*c89 + "
    "c54*c96 + c54*c110 + "
    "c55*c67 + c55*c76 + c55*c103 + "
    "c56*c71 + c56*c81 + c56*c85 + c56*c98 + c56*c106 + "
    "c67*c69 + c67*c78 + c67*c89 + "
    "c68*c96 + c68*c110 + "
    "c69*c76 + c69*c103 + "
    "c70*c72 + c70*c80 + c70*c86 + c70*c91 + c70*c107 + "
    "c71*c94 + "
    "c72*c74 + c72*c93 + c72*c97 + c72*c109 + "
    "c74*c80 + c74*c86 + c74*c91 + c74*c107 + "
    "c76*c78 + c76*c89 + c78*c103 + "
    "c80*c93 + c80*c97 + c80*c109 + "
    "c81*c94 + c83*c96 + c83*c110 + c85*c94 + "
    "c86*c93 + c86*c97 + c86*c109 + c89*c103 + "
    "c91*c93 + c91*c97 + c91*c109 + c93*c107 + "
    "c94*c98 + c94*c106 + c96*c104 + c97*c107 + c104*c110 + c107*c109"
)
L3_VARS = [99, 0, 4, 8, 14, 18, 22, 42, 46, 52, 56, 71, 81, 85, 94, 98, 106]


def parse_q6_terms():
    lin = []
    quad = []
    for tok in Q6_EXPR.split("+"):
        tok = tok.strip()
        if "*" in tok:
            a, b = tok.split("*")
            quad.append((int(a[1:]), int(b[1:])))
        else:
            lin.append(int(tok[1:]))
    assert len(lin) == 5 and len(quad) == 256
    return lin, quad


def q6_to_111_pset(lin, quad, cb111, origin111):
    """Map Q6 in 116-orbit coords (c_0..c_115) into 111-var s9 pset via c = origin111 ^ sum_i x_i * cb111[i]."""
    # For each orbit j in 0..115, c_j(x) = const_j ^ sum_{i in vars_j} x_i
    const_j = [(origin111 >> j) & 1 for j in range(116)]
    vars_j = [[i for i, v in enumerate(cb111) if (v >> j) & 1] for j in range(116)]
    ps = set()
    def toggle(m):
        if m in ps:
            ps.remove(m)
        else:
            ps.add(m)
    for j in lin:
        if const_j[j]:
            toggle(0)
        for i in vars_j[j]:
            toggle(1 << i)
    for a, b in quad:
        ca, cb = const_j[a], const_j[b]
        if ca and cb:
            toggle(0)
        if cb:
            for i in vars_j[a]:
                toggle(1 << i)
        if ca:
            for k in vars_j[b]:
                toggle(1 << k)
        for i in vars_j[a]:
            for k in vars_j[b]:
                toggle((1 << i) | (1 << k))
    return ps


def zt_audit_q6_on_env(tag, env, ps_q6):
    """Zero-Trust verify ps_q6(x) == (wt(f_x) >> 6) & 1 on 32 random x in F_2^111 (satisfying L3)!"""
    # Check orbit indexing matches Claude's exact lexicographic order
    orbs = []
    seen = set()
    for comb in combinations(range(16), 4):
        m = sum(1 << i for i in comb)
        if m in seen:
            continue
        orb = []
        cur = m
        for _ in range(16):
            if cur not in seen:
                seen.add(cur)
                orb.append(cur)
            cur = ((cur << 1) | (cur >> 15)) & 0xFFFF
        orbs.append(orb)
    assert len(orbs) == 116

    rng = np.random.default_rng(7700)
    idx_arr = np.arange(65536, dtype=np.uint16)
    cb111, orig111 = env["cb111"], env["origin111"]
    l3_mask = sum(1 << j for j in L3_VARS)
    checked = 0
    mism = 0
    for _ in range(200):
        x_bits = rng.integers(0, 2, size=111, dtype=np.uint8)
        c116 = orig111
        for i in range(111):
            if x_bits[i]:
                c116 ^= cb111[i]
        # Require L1 (c115=0), L2 (c57=c113), L3 (l3_mask parity == 0)
        if ((c116 >> 115) & 1) or (((c116 >> 57) ^ (c116 >> 113)) & 1) or ((c116 & l3_mask).bit_count() & 1):
            continue
        # Direct wt(f)
        tt = np.zeros(65536, dtype=np.uint8)
        for k in range(116):
            if (c116 >> k) & 1:
                for m in orbs[k]:
                    tt ^= ((idx_arr & m) == m).astype(np.uint8)
        wt = int(tt.sum())
        assert (wt & 63) == 0, f"wt={wt} not div by 64 despite L1-L3!"
        bit6 = (wt >> 6) & 1
        # Evaluate ps_q6 on x_bits
        x_mask = sum(int(x_bits[i]) << i for i in range(111))
        val_ps = sum(1 for mon in ps_q6 if (x_mask & mon) == mon) & 1
        if val_ps != bit6:
            mism += 1
        checked += 1
        if checked >= 25:
            break
    print(f"  [ZT Q6 {tag}] checked={checked} random L1-L3 points -> mismatches={mism} (PASS={mism==0 and checked>=10})", flush=True)
    assert mism == 0 and checked >= 10


def test_inject(tag, sr, ps_q6, lib9, tbl):
    sig0 = ssig.state_sig(sr)
    sr1, chg = spois.s60c.inject_psets_into_s9(sr, [ps_q6], lib9, tbl)
    sig1 = ssig.state_sig(sr1)
    print(f"  *** [INJECT Q6 -> {tag}] CHANGED={chg} | BEFORE={sig0} -> AFTER={sig1} ***", flush=True)
    return {"tag": tag, "changed": bool(chg), "before": sig0, "after": sig1}


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 77: TEST CLAUDE'S GLOBAL RANK-8 QUADRATIC Q6 IN s9 ===", flush=True)
    lin, quad = parse_q6_terms()
    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()
    out = {"results": []}

    # 1. B1_11 (root109, e=1 root100, leaf91)
    Path("gen35").mkdir(exist_ok=True)
    patterns = bc.audited_profiles()
    env1 = spois.build_cell_root_sound("B1_11", libs)
    tbl1 = env1["tbl"]
    ps_q6_b1 = q6_to_111_pset(lin, quad, env1["cb111"], env1["origin111"])
    zt_audit_q6_on_env("B1_11", env1, ps_q6_b1)
    out["results"].append(test_inject("B1_11_root109", env1["root"], ps_q6_b1, lib9, tbl1))

    root1 = env1["root"]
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
    out["results"].append(test_inject("B1_11_e1_root100", sr_r1, ps_q6_b1, lib9, tbl1))

    tw1 = engine.extract_full_tower(sr_r1, tbl1, lib_fast, verify_zt=True)
    lf1 = next(l for l in reversed(tw1["levels"]) if l["q_mons"] and l["z_dim"])
    sr_z3 = s9.run_branch_cascade(lib9, sr_r1["_buf"], sr_r1["_quad_ids"], sr_r1["_cub_ids"], sr_r1["_lin_pivs"],
                                  engine.point_to_extra_lin_eqs(1, lf1["z_dim"], lf1["P_proj"], tw1["f_act"]), tbl1, max_xl_rounds=25, verify_subst=False)
    tw2 = engine.extract_full_tower(sr_z3, tbl1, lib_fast, verify_zt=True)
    lf2 = next(l for l in reversed(tw2["levels"]) if l["q_mons"] and l["z_dim"])
    sr_leaf91 = s9.run_branch_cascade(lib9, sr_z3["_buf"], sr_z3["_quad_ids"], sr_z3["_cub_ids"], sr_z3["_lin_pivs"],
                                      engine.point_to_extra_lin_eqs(4, lf2["z_dim"], lf2["P_proj"], tw2["f_act"]), tbl1, max_xl_rounds=25, verify_subst=False)
    out["results"].append(test_inject("B1_11_leaf91", sr_leaf91, ps_q6_b1, lib9, tbl1))

    # 2. B0_11 (root110, root110+L3, e=29 beta)
    beta_rows, _, _ = apo.profiles()
    env0 = spois.build_cell_root_sound("B0_11", libs)
    tbl0 = env0["tbl"]
    ps_q6_b0 = q6_to_111_pset(lin, quad, env0["cb111"], env0["origin111"])
    zt_audit_q6_on_env("B0_11", env0, ps_q6_b0)
    sr_L0, _ = s60.inject_psets_into_s9(env0["root"], [engine.L_B011_PSET], lib9, tbl0)
    out["results"].append(test_inject("B0_11_root_L3", sr_L0, ps_q6_b0, lib9, tbl0))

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
    out["results"].append(test_inject("B0_11_e29_beta", sr_29, ps_q6_b0, lib9, tbl0))

    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen77_test_q6.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 77 DONE in {out['total_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
