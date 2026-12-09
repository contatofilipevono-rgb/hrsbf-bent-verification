#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 60 — 128-SLICE HYPERBOLIC PARTITION OF Z_14 (8,256 -> 128 SLICES, 64.5x!) ON B0_11 e=3 beta!
1. Builds B0_11 e=3 beta (2x M_9 + mod32 + Poisson + AC180) where L1 has 1 quadratic Q on Z_14 with 8,256 zeros.
2. Computes exact symplectic basis (e_1..e_7, f_1..f_7) over F_2 so Q(a', b') = sum_{i=1}^7 a'_i b'_i = 0.
3. Zero-Trust verifies over ALL 16,384 points of F_2^14 that the 128 disjoint affine slices:
     - a' = 0 (7 lin eqs, 128 pts)
     - a' = v != 0 AND a' . b' = 0 (8 lin eqs, 64 pts each)
   cover EXACTLY the 8,256 zeros of Q (0 missing, 0 extra, 0 overlap)!
4. Runs ALL 128 slices through `s9.run_branch_cascade` (4 parallel workers) + `pick_best_branching_subtower`
   to measure immediate UNSAT closures, dim/quads drops, and whether the 128 slices crack e=3 beta!
"""

import json
import multiprocessing as mp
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


def symplectic_hyperbolic_slices_z14(q_mons, z_dim=14):
    """
    Given 1 quadratic Q(z) in z_dim=14 vars (list of int bitmasks over 0..z_dim-1),
    compute exact symplectic linear forms a'_0..a'_6, b'_0..b'_6 (as (mask_z, const_bit))
    such that Q(z) == sum_{i=0}^6 a'_i(z) * b'_i(z) for ALL 2^14 points z!
    Returns list of 128 slices, each slice = list of (mask_z, rhs_bit) linear eqs in Z_14!
    """
    assert z_dim % 2 == 0
    m_pairs = z_dim // 2

    # Build polar matrix B (z_dim x z_dim), linear part l_vec, const c0
    B = np.zeros((z_dim, z_dim), dtype=np.uint8)
    l_vec = np.zeros(z_dim, dtype=np.uint8)
    c0 = 0
    for mon in q_mons:
        bc = int(mon).bit_count()
        if bc == 0:
            c0 ^= 1
        elif bc == 1:
            l_vec[int(mon).bit_length() - 1] ^= 1
        elif bc == 2:
            lb = mon & -mon
            u = lb.bit_length() - 1
            v = (mon ^ lb).bit_length() - 1
            B[u, v] ^= 1
            B[v, u] ^= 1
        else:
            raise ValueError(f"Expected deg<=2, got mon={mon}")

    def eval_q(z_int):
        val = c0
        for mon in q_mons:
            if mon and ((z_int & mon) == mon):
                val ^= 1
        return val

    # Symplectic Gram-Schmidt over F_2 on basis vectors v_0..v_{z_dim-1}
    basis = [np.eye(z_dim, dtype=np.uint8)[i].copy() for i in range(z_dim)]
    E_vecs, F_vecs = [], []
    rem = list(range(z_dim))
    for _ in range(m_pairs):
        # Find pair (i, j) in rem with basis[i]^T B basis[j] == 1
        found = None
        for idx_a in range(len(rem)):
            va = basis[rem[idx_a]]
            Bva = (B @ va) & 1
            for idx_b in range(idx_a + 1, len(rem)):
                vb = basis[rem[idx_b]]
                if int(np.dot(Bva, vb)) & 1:
                    found = (idx_a, idx_b)
                    break
            if found is not None:
                break
        assert found is not None, "Polar matrix B is not full rank!"
        ia, ib = found
        e_v = basis[rem[ia]].copy()
        f_v = basis[rem[ib]].copy()
        E_vecs.append(e_v)
        F_vecs.append(f_v)
        # Remove ia, ib from rem
        new_rem = [rem[k] for k in range(len(rem)) if k != ia and k != ib]
        Be = (B @ e_v) & 1
        Bf = (B @ f_v) & 1
        for k in new_rem:
            w = basis[k]
            cf = int(np.dot(w, Bf)) & 1
            ce = int(np.dot(w, Be)) & 1
            if cf:
                w ^= e_v
            if ce:
                w ^= f_v
        rem = new_rem

    # Dual linear forms:
    # For x = sum_i (a_i e_i + b_i f_i):
    #   a_i(x) = x^T B f_i  (since e_i^T B f_i = 1, all other pairings 0!)
    #   b_i(x) = x^T B e_i  (since f_i^T B e_i = 1, all other pairings 0!)
    # Check Q(x) on e_i and f_i:
    #   Q(e_i) = Q(0) ^ alpha_i  => alpha_i = Q(e_i) ^ c0
    #   Q(f_i) = Q(0) ^ beta_i   => beta_i  = Q(f_i) ^ c0
    # Shifted forms: a'_i(x) = a_i(x) ^ beta_i, b'_i(x) = b_i(x) ^ alpha_i
    def vec_to_int(v):
        return sum((1 << i) for i in range(z_dim) if v[i])

    a_forms = []  # (mask_z, const_shift)
    b_forms = []
    c0_prime = c0
    for i in range(m_pairs):
        e_int = vec_to_int(E_vecs[i])
        f_int = vec_to_int(F_vecs[i])
        alpha_i = eval_q(e_int) ^ c0
        beta_i = eval_q(f_int) ^ c0
        c0_prime ^= (alpha_i & beta_i)
        a_mask = vec_to_int((B @ F_vecs[i]) & 1)
        b_mask = vec_to_int((B @ E_vecs[i]) & 1)
        a_forms.append((a_mask, beta_i))
        b_forms.append((b_mask, alpha_i))

    assert c0_prime == 0, f"Expected hyperbolic Arf=0 (c0_prime=0), got {c0_prime}!"

    # Zero-Trust verify over ALL 2^14 = 16,384 points!
    true_zeros = {z for z in range(1 << z_dim) if eval_q(z) == 0}
    assert len(true_zeros) == 8256, f"Expected 8256 zeros, got {len(true_zeros)}"

    slices = []
    covered = set()
    for a_val in range(1 << m_pairs):
        # Equations: a_i(z) ^ beta_i == (a_val >> i) & 1  <=>  a_i(z) == ((a_val >> i) & 1) ^ beta_i
        eqs_z = []
        for i in range(m_pairs):
            am, bi = a_forms[i]
            eqs_z.append((am, ((a_val >> i) & 1) ^ bi))
        if a_val != 0:
            # Extra linear eq: sum_{i: bit i of a_val} b'_i(z) == 0
            # <=> (XOR b_mask_i) . z == XOR alpha_i
            bm_tot = 0
            rhs_tot = 0
            for i in range(m_pairs):
                if (a_val >> i) & 1:
                    bm, ai = b_forms[i]
                    bm_tot ^= bm
                    rhs_tot ^= ai
            eqs_z.append((bm_tot, rhs_tot))
        slices.append((a_val, eqs_z))
        # Verify coverage
        pts = {z for z in range(1 << z_dim) if all(((z & m).bit_count() & 1) == r for m, r in eqs_z)}
        assert len(pts & covered) == 0, f"ZT FAIL: slice a_val={a_val} overlaps previous slice!"
        covered |= pts

    assert covered == true_zeros, f"ZT FAIL: covered {len(covered)} != true_zeros {len(true_zeros)}!"
    print(f"  [ZT HYPERBOLIC Z_14] VERIFIED 100% over all 16,384 pts: 128 disjoint slices == exact 8,256 zeros!", flush=True)
    return slices


_G_SR = None
_G_TBL = None
_G_LIB9 = None
_G_LIBFAST = None
_G_PPROJ = None
_G_FACT = None


def _worker_slice(item):
    a_val, eqs_z = item
    # Pull back each linear eq (mask_z, rhs) in Z_14 to 111-var linear eq via P_proj and f_act!
    eqs_111 = []
    for mz, rhs in eqs_z:
        m111 = 0
        tmp = mz
        while tmp:
            lb = tmp & -tmp
            row_i = lb.bit_length() - 1
            tmp ^= lb
            prow = _G_PPROJ[row_i]
            for j, v in enumerate(_G_FACT):
                if int(prow[j]) & 1:
                    m111 ^= (1 << v)
        eqs_111.append((m111, rhs))

    sr_c = spois.s9.run_branch_cascade(
        _G_LIB9, _G_SR["_buf"], _G_SR["_quad_ids"], _G_SR["_cub_ids"],
        _G_SR["_lin_pivs"], eqs_111, _G_TBL, max_xl_rounds=80, verify_subst=False
    )
    if sr_c["closed_unsat"]:
        return {"a_val": a_val, "closed": True, "dim": 0, "quads": 0, "bt": "UNSAT"}
    sig = ssig.state_sig(sr_c)
    tw, bt = g44.pick_best_branching_subtower(sr_c, _G_TBL, _G_LIBFAST)
    bt_str = f"{bt['mode']}:Z_{bt['z_dim']}(q={bt['q']},r={bt['n_roots']})" if bt else f"NONE(q_pure_Z={tw['levels'][0]['stats']['q_next'] if tw['levels'] else 0})"
    return {"a_val": a_val, "closed": False, "dim": sig["dim"], "quads": sig["quads"], "cubs": sig["cubs"], "bt": bt_str}


def main():
    global _G_SR, _G_TBL, _G_LIB9, _G_LIBFAST, _G_PPROJ, _G_FACT
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 60: 128-SLICE HYPERBOLIC Z_14 ON B0_11 e=3 beta ===", flush=True)
    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()

    beta_rows, _, _ = apo.profiles()
    env0 = spois.build_cell_root_sound("B0_11", libs)
    tbl = env0["tbl"]
    sr_L0, _ = s60.inject_psets_into_s9(env0["root"], [engine.L_B011_PSET], lib9, tbl)
    env = {**env0, "root": sr_L0}
    cb0, orig0 = env0["cb111"], env0["origin111"]
    ell0_mask = h.mask([1, 9, 15, 28])
    ps_ell0 = {1 << i for i, v in enumerate(cb0) if (v & ell0_mask).bit_count() & 1} | ({0} if (orig0 & ell0_mask).bit_count() & 1 else set())

    sr = spois.fix_a14_fiber(env, 3, lib9)
    sr, _ = s60.inject_psets_into_s9(sr, [ps_ell0], lib9, tbl)
    m32_t = {z: next(iter({(int(r[ci]) // 16) & 1 for r in beta_rows})) for ci, z in enumerate(h.reps[1:], start=1) if len({(int(r[ci]) // 16) & 1 for r in beta_rows}) == 1}
    sr, _ = g44.inject_mod32_quads(sr, env, m32_t, lib9)
    f_e = sorted(i for i in range(111) if i not in sr["_lin_pivs"])
    o_e, b_e, _, _ = s60.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr["_lin_pivs"], f_e)
    pois = spois.extract_poisson_joint_ideal(o_e, b_e, f_e, {(128, 0)}, max_deg=3, seed=60003)
    sr, _ = s60.inject_psets_into_s9(sr, pois["psets_le2"] + pois["psets_deg3"], lib9, tbl)
    sr = engine.run_ac180("G60_e3_beta", sr, env, libs, seed=60503)
    print(f"  [e=3 beta root] sig={ssig.state_sig(sr)}", flush=True)

    tw = engine.extract_full_tower(sr, tbl, lib_fast, verify_zt=True)
    lf = next(l for l in reversed(tw["levels"]) if l["q_mons"] and l["z_dim"])
    print(f"  [Z_14 leaf] z_dim={lf['z_dim']}, n_q={len(lf['q_mons'])}", flush=True)
    assert lf["z_dim"] == 14 and len(lf["q_mons"]) == 1, f"Unexpected Z_dim={lf['z_dim']}, n_q={len(lf['q_mons'])}"

    q_mons_int = [sum(1 << v for v in mon) if isinstance(mon, (tuple, list, set, frozenset)) else int(mon) for mon in lf["q_mons"][0]]
    slices = symplectic_hyperbolic_slices_z14(q_mons_int, z_dim=14)

    _G_SR, _G_TBL, _G_LIB9, _G_LIBFAST = sr, tbl, lib9, lib_fast
    _G_PPROJ, _G_FACT = lf["P_proj"], tw["f_act"]

    ts = time.perf_counter()
    ctx = mp.get_context("fork")
    with ctx.Pool(processes=4) as pool:
        results = pool.map(_worker_slice, slices)
    dt_s = round(time.perf_counter() - ts, 2)

    n_closed = sum(1 for r in results if r["closed"])
    surv = [r for r in results if not r["closed"]]
    dim_hist = dict(Counter(r["dim"] for r in surv))
    q_hist = dict(Counter(r["quads"] for r in surv))
    bt_hist = dict(Counter(r["bt"] for r in results))

    print(f"\n=== [GEN 60 e=3 beta 128-SLICE RESULT ({dt_s}s)] closed={n_closed}/128, surv={len(surv)} ===", flush=True)
    print(f"  surv dim_hist={dim_hist}", flush=True)
    print(f"  surv q_hist={q_hist}", flush=True)
    print(f"  bt_hist={bt_hist}", flush=True)

    out = {
        "target": "B0_11_e3_beta", "n_slices": 128, "closed": n_closed, "surv": len(surv),
        "sweep_s": dt_s, "dim_hist": dim_hist, "q_hist": q_hist, "bt_hist": bt_hist,
        "sample_surv": surv[:10], "total_s": round(time.perf_counter() - t0, 2),
    }
    Path("cert_gen60_hyperbolic_e3_beta.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"=== GEN 60 DONE in {out['total_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
