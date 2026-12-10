#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 66 — BILINEAR PENCIL & SYZYGY EXTRACTION FROM ASTRA'S 138/149 U-LINEAR EQUATIONS!
Uses Astra's 61-line C++ `change_basis.cpp` (-O3) on B1_11 leaf91, B0_11 e=29 beta, and B0_00 e=1:
  1. Transforms (quads, cubics) into exact radical-adapted basis V = Z (+) Y (+) U.
  2. Extracts the 138 / 149 U-linear equations L(Z, Y) * U = b(Z, Y) (ker of R^3 + U^2 Z + U^2).
  3. Measures EXACTLY how many of those 138 / 149 rows have:
     - L(Z, Y) purely AFFINE (deg <= 1 in Z, Y, i.e. killing UZZ + UYZ too!)
     - L(Z, Y) purely LINEAR-in-Z (killing UZZ + UYZ + UY)
  4. On any affine sub-pencil L_aff(Z, Y) * U = b(Z, Y) (if >= 5 rows):
     searches for degree-0 and degree-1 left syzygies lambda(Z, Y)^T * L_aff(Z, Y) == 0
     to eliminate U and produce BRAND-NEW PURE-IN-(Z, Y) equations!
"""

import json
import subprocess
import sys
import time
from collections import defaultdict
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
import b111_census as bc
import audit_profile_and_overlap as apo
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen44_rk2_l3_close as g44


def monomial(vs):
    return sum(1 << i for i in vs)


def span_extend(basis, seq):
    out = h.pivots(basis)
    added = []
    for v in seq:
        w = h.reduce(v, out)
        if w:
            out[w.bit_length() - 1] = w
            added.append(v)
    return added


def shears(forms):
    a = list(forms)
    ops = []
    def apply(i, j):
        a[i] ^= a[j]
        ops.append((i, j))
    for i in range(len(a)):
        j = next(j for j in range(i, len(a)) if (a[j] >> i) & 1)
        if j != i:
            apply(i, j); apply(j, i); apply(i, j)
        for j in range(len(a)):
            if j != i and ((a[j] >> i) & 1):
                apply(j, i)
    assert a == [1 << i for i in range(len(a))]
    return ops


def transform_state_to_zyu(sr, tbl, cb_bin, *, with_basis=False):
    """Export s9 state (quads + cubics) into exact Z (+) Y (+) U basis via Astra's C++ change_basis!"""
    active = sorted(i for i in range(111) if i not in sr["_lin_pivs"])
    n = len(active)
    v2p = {v: idx for idx, v in enumerate(active)}
    mons = [monomial(t) for d in range(4) for t in combinations(range(n), d)]
    inv = {v: i for i, v in enumerate(mons)}

    q_ids = sr["_quad_ids"]
    c_ids = sr["_cub_ids"]
    nq, nc = len(q_ids), len(c_ids)
    pols = np.zeros((nq + nc, len(mons)), dtype=np.uint8)
    for row_i, pid in enumerate(list(q_ids) + list(c_ids)):
        ps = spois.s9.row_to_pset(sr["_buf"], pid, tbl)
        for m in ps:
            lm = 0
            tmp = m
            while tmp:
                lb = tmp & -tmp
                lm |= (1 << v2p[lb.bit_length() - 1])
                tmp ^= lb
            pols[row_i, inv[lm]] = 1

    # Compute radical-adapted basis Z + Y + U (exact copy of Astra's get_basis)
    polar = []
    for q in pols[:nq]:
        B = [0] * n
        for i in np.flatnonzero(q):
            mask = mons[i]
            if mask.bit_count() == 2:
                a, b = h.bits(mask)
                B[a] ^= (1 << b)
                B[b] ^= (1 << a)
        polar.extend(B)
    R = h.annihilator(polar, n)
    Z = span_extend(R, [1 << i for i in range(n)])
    evals = []
    for q in pols[:nq]:
        terms = [mons[i] for i in np.flatnonzero(q) if mons[i]]
        evals.append(sum(((sum((v & t) == t for t in terms) & 1) << i) for i, v in enumerate(R)))
    U_coords = h.annihilator(evals, len(R))
    Y_coords = span_extend(U_coords, [1 << i for i in range(len(R))])
    Y = [h.xor_selected(R, x) for x in Y_coords]
    U = [h.xor_selected(R, x) for x in U_coords]
    new_basis = Z + Y + U
    assert h.rank(new_basis) == n
    split = (len(Z), len(Y), len(U))

    forms = [monomial(j for j, b in enumerate(new_basis) if (b >> i) & 1) for i in range(n)]
    ops = shears(forms)
    col_data = np.packbits(pols.T, axis=1, bitorder="little")
    padded = np.zeros((len(mons), (col_data.shape[1] + 7) // 8 * 8), dtype=np.uint8)
    padded[:, :col_data.shape[1]] = col_data
    header = (f"{n} {len(mons)} {padded.shape[1] // 8} {len(ops)}\n" +
              "".join(f"{i} {j}\n" for i, j in ops)).encode()
    data = subprocess.run([str(cb_bin)], input=header + padded.tobytes(), capture_output=True, check=True).stdout
    after = np.frombuffer(data, dtype=np.uint8).reshape(padded.shape)
    cols = [int.from_bytes(v, "little") for v in after]
    result = (mons, cols, split, nq, nc)
    return (*result, new_basis) if with_basis else result


def analyze_pencil(tag, sr, tbl, cb_bin):
    t0 = time.perf_counter()
    mons, cols, split, nq, nc = transform_state_to_zyu(sr, tbl, cb_bin)
    z, y, u = split
    labels = "Z" * z + "Y" * y + "U" * u
    blocks = defaultdict(list)
    for mask, vec in zip(mons, cols):
        key = "".join(sorted(labels[i] for i in h.bits(mask)))
        blocks[key].append((mask, vec >> nq))

    def fetch(keys):
        return [v for k in keys for _, v in blocks[k]]

    def add_span(base, keys):
        base = dict(base)
        for v in fetch(keys):
            w = h.reduce(v, base)
            if w:
                base[w.bit_length() - 1] = w
        return base

    sp_r3 = add_span({}, ["UUU", "UUY", "UYY", "YYY"])
    sp_u2 = add_span(sp_r3, ["UUZ", "UU"])
    sp_aff_zy = add_span(sp_u2, ["UZZ", "UYZ"])
    sp_aff_z_only = add_span(sp_aff_zy, ["UY"])
    sp_const_u = add_span(sp_aff_z_only, ["UZ"])

    n_ulin = nc - len(sp_u2)
    n_aff_zy = nc - len(sp_aff_zy)
    n_aff_z = nc - len(sp_aff_z_only)
    n_const = nc - len(sp_const_u)

    # Also check: how many U-linear rows have deg-1 in (Z, Y) for L AND deg<=2 in (Z, Y) for b?!
    # That's killing ZZZ, YZZ, YYZ, YYY, YY on top of sp_aff_zy!
    sp_aff_b2 = add_span(sp_aff_zy, ["ZZZ", "YZZ", "YYZ", "YYY"])
    n_aff_b2 = nc - len(sp_aff_b2)

    dt = round(time.perf_counter() - t0, 2)
    info = {
        "tag": tag, "split_Z_Y_U": list(split), "nq": nq, "nc": nc,
        "rk_R3": len(sp_r3), "n_Ulinear": n_ulin,
        "n_L_affine_ZY": n_aff_zy, "n_L_affine_Z_only": n_aff_z,
        "n_L_const": n_const, "n_L_affine_and_b_deg2": n_aff_b2, "time_s": dt,
    }
    print(f"  *** [PENCIL {tag} ({dt}s)] Z={z},Y={y},U={u} | nc={nc} | rk(R3)={len(sp_r3)} | "
          f"U-linear={n_ulin} | L_affine(Z,Y)={n_aff_zy} | L_affine(Z)={n_aff_z} | L_const={n_const} | "
          f"L_aff & b_deg2={n_aff_b2} ***", flush=True)

    # If n_aff_zy >= 5, search for degree-1 left syzygies lambda(Z, Y)^T * L_aff(Z, Y) == 0!
    if n_aff_zy >= 5:
        row_masks = h.annihilator(list(sp_aff_zy.values()), nc)
        assert len(row_masks) == n_aff_zy
        # Extract L_aff[r, u_idx] (polynomial of deg <= 1 in Z, Y -> z+y+1 bits!)
        # For each row r in 0..n_aff_zy-1, and each multiplier m in [1, z_0..z_{z-1}, y_0..y_{y-1}]:
        # multiply row r's L_aff(Z,Y) by m -> vector of deg<=2 in (Z,Y) across all u_idx in 0..u-1!
        # Map (u_idx, zy_mon) -> col_id
        d_zy = z + y
        # Precompute L_aff rows as dict: r -> list of (u_idx, zy_mask) where zy_mask in 0..d_zy-1 (or 0 for const)
        L_terms = [[] for _ in range(n_aff_zy)]
        for kname in ("U", "UZ", "UY"):
            for mask, col_vec in blocks[kname]:
                # Decode u_idx and zy_mask (MUST materialize list(h.bits(mask)) because h.bits is a generator!)
                bs = list(h.bits(mask))
                u_idx = next(b - d_zy for b in bs if b >= d_zy)
                zy_m = sum(1 << b for b in bs if b < d_zy)
                for r_i, rm in enumerate(row_masks):
                    if ((col_vec & rm).bit_count() & 1):
                        L_terms[r_i].append((u_idx, zy_m))

        # Test degree-0 syzygies (constant lambda) and degree-1 syzygies (lambda linear in Z)
        col_id = {}
        def get_c(key):
            cid = col_id.get(key)
            if cid is None:
                cid = len(col_id)
                col_id[key] = cid
            return cid

        piv_s = {}
        syz0 = 0
        for r_i in range(n_aff_zy):
            v = 0
            for u_idx, zym in L_terms[r_i]:
                v ^= (1 << get_c((u_idx, zym)))
            while v:
                p = v.bit_length() - 1
                if p in piv_s:
                    v ^= piv_s[p]
                else:
                    piv_s[p] = v
                    break
            else:
                syz0 += 1

        # Degree-1 multipliers over Z (z multipliers -> n_aff_zy * (1 + z) rows)
        syz1 = 0
        for r_i in range(n_aff_zy):
            for mult in range(z):
                mbit = 1 << mult
                v = 0
                for u_idx, zym in L_terms[r_i]:
                    v ^= (1 << get_c((u_idx, zym | mbit)))
                while v:
                    p = v.bit_length() - 1
                    if p in piv_s:
                        v ^= piv_s[p]
                    else:
                        piv_s[p] = v
                        break
                else:
                    syz1 += 1
        # Evaluate rank(L_aff(Z)) at 30 random Z points
        rng = np.random.default_rng(6600)
        rks_L = []
        for _ in range(30):
            zv = int(rng.integers(0, 1 << 30)) ^ (int(rng.integers(0, 1 << (z - 30))) << 30) if z > 30 else int(rng.integers(0, 1 << z))
            piv_z = {}
            for r_i in range(n_aff_zy):
                row_u = 0
                for u_idx, zym in L_terms[r_i]:
                    if (zym & zv) == zym:
                        row_u ^= (1 << u_idx)
                while row_u:
                    p = row_u.bit_length() - 1
                    if p in piv_z:
                        row_u ^= piv_z[p]
                    else:
                        piv_z[p] = row_u
                        break
            rks_L.append(len(piv_z))
        info["syz_deg0"] = syz0
        info["syz_deg1"] = syz1
        info["L_aff_eval_rk_min_max"] = [min(rks_L), max(rks_L)]
        print(f"    -> [SYZYGY {tag}] L_aff({n_aff_zy} x {u}) over Z_{z}: *** syz_deg0={syz0}, syz_deg1={syz1} *** | eval rk(L_aff(Z)) in [{min(rks_L)}, {max(rks_L)}]/{u}", flush=True)
    return info


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 66: BILINEAR PENCIL & SYZYGY ATTACK ON B1_11, B0_11 e=29, B0_00 e=1 ===", flush=True)
    cb_bin = Path("/tmp/change_basis_g66")
    subprocess.run(["g++", "-O3", "-march=native", str(_HERE / "change_basis.cpp"), "-o", str(cb_bin)], check=True)

    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()
    out = {"targets": []}

    # 1. B1_11 leaf91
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
    sr_leaf91 = s9.run_branch_cascade(lib9, sr_z3["_buf"], sr_z3["_quad_ids"], sr_z3["_cub_ids"], sr_z3["_lin_pivs"],
                                      engine.point_to_extra_lin_eqs(4, lf2["z_dim"], lf2["P_proj"], tw2["f_act"]), tbl1, max_xl_rounds=25, verify_subst=False)
    out["targets"].append(analyze_pencil("B1_11_leaf91", sr_leaf91, tbl1, cb_bin))

    # 2. B0_11 e=29 beta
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
    out["targets"].append(analyze_pencil("B0_11_e29_beta", sr_29, tbl0, cb_bin))

    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen66_bilinear_pencil.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 66 DONE in {out['total_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
