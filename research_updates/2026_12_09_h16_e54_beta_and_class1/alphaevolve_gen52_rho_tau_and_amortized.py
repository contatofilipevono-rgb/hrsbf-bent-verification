#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 52 — CLAUDE Q2 DIAGNOSTIC (rho, tau, ElimLin) + 1 FULL D1 SLICE TIMING ON B0_11 e=43!
1. Builds B0_11 Class I e=43 gamma (2x M_9 + mod32 + Poisson + AC180) and walks D0=0 -> D1=8 -> D2=5 (dim=79, q=80, c=312).
2. Measures Claude's exact two numbers on D2 (79, 80) AND D3 (76, 84):
   - rho: F_2 rank of the pure quadratic parts (if rho < q, ElimLin gives q - rho free linear equations!).
   - tau: vertex cover size of the quadratic monomial graph (both on original basis and sparse RREF basis)
     to decide if Guess-and-Linearize (2^tau) beats recursive D3->D5!
3. Benchmarks closing 4 consecutive D2 leaves (D0=0, D1=8, D2 in [0,1,2,3]) using the FIXED alphaevolve_gen44_rk2_l3_close.py
   so we know the exact wall-clock budget to close ALL 2,048 leaves of {1, 11, 33, 43} across GitHub Actions + GCP 12-vCPU!
"""

import json
import subprocess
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
import audit_profile_and_overlap as apo
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen44_rk2_l3_close as g44


def extract_quad_polys_from_s9(sr, tbl):
    """Extract quadratic polynomials over active variables f_act (0..D-1) from s9 state."""
    f_act = sorted(i for i in range(111) if i not in sr["_lin_pivs"])
    var_to_pos = {v: idx for idx, v in enumerate(f_act)}
    D = len(f_act)
    n_pairs = D * (D - 1) // 2
    pair_idx = {}
    idx = 0
    for i in range(D):
        for j in range(i + 1, D):
            pair_idx[(i, j)] = idx
            idx += 1

    q_psets = [spois.s9.row_to_pset(sr["_buf"], pid, tbl) for pid in sr["_quad_ids"]]
    # Build quadratic-part matrix M_q (q x n_pairs) over F_2 as Python ints (bitmasks)
    rows_int = []
    edge_sets = []
    for pset in q_psets:
        row_mask = 0
        edges = set()
        for m_mask in pset:
            if m_mask.bit_count() == 2:
                lb1 = m_mask & -m_mask
                v1 = lb1.bit_length() - 1
                v2 = (m_mask ^ lb1).bit_length() - 1
                u = var_to_pos.get(v1)
                v = var_to_pos.get(v2)
                if u is not None and v is not None:
                    a, b = (u, v) if u < v else (v, u)
                    row_mask |= (1 << pair_idx[(a, b)])
                    edges.add((a, b))
        rows_int.append(row_mask)
        edge_sets.append(edges)
    return D, n_pairs, pair_idx, rows_int, edge_sets


def rref_bitmasks(rows):
    """Exact F_2 RREF on list of Python int bitmasks. Returns (rank, rref_basis)."""
    pivots = {}
    for r in rows:
        x = r
        while x:
            p = x.bit_length() - 1
            if p in pivots:
                x ^= pivots[p]
            else:
                # Eliminate p from all existing pivots
                for k in list(pivots.keys()):
                    if (pivots[k] >> p) & 1:
                        pivots[k] ^= x
                pivots[p] = x
                break
    basis = [pivots[k] for k in sorted(pivots.keys(), reverse=True)]
    return len(basis), basis


def greedy_vertex_cover(D, edges):
    """Fast greedy max-degree vertex cover + 2-approx lower bound."""
    adj = [set() for _ in range(D)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    rem_edges = set(edges)
    cover = []
    while rem_edges:
        best_v = max(range(D), key=lambda v: len(adj[v]))
        if not adj[best_v]:
            break
        cover.append(best_v)
        for nb in list(adj[best_v]):
            adj[nb].discard(best_v)
            e = (best_v, nb) if best_v < nb else (nb, best_v)
            rem_edges.discard(e)
        adj[best_v].clear()
    # Maximal matching lower bound
    matched = set()
    m_size = 0
    for u, v in edges:
        if u not in matched and v not in matched:
            matched.add(u)
            matched.add(v)
            m_size += 1
    return len(cover), m_size


def analyze_rho_tau(label, sr, tbl):
    D, n_pairs, pair_idx, rows_int, edge_sets = extract_quad_polys_from_s9(sr, tbl)
    inv_pair = {v: k for k, v in pair_idx.items()}
    q = len(rows_int)
    rho, rref_basis = rref_bitmasks(rows_int)
    orig_edges = set().union(*edge_sets) if edge_sets else set()
    rref_edges = set()
    rref_weights = []
    for b in rref_basis:
        w = b.bit_count()
        rref_weights.append(w)
        x = b
        while x:
            lsb = x & -x
            bit = lsb.bit_length() - 1
            rref_edges.add(inv_pair[bit])
            x ^= lsb

    tau_orig, lb_orig = greedy_vertex_cover(D, orig_edges)
    tau_rref, lb_rref = greedy_vertex_cover(D, rref_edges)
    # Also check vertex cover of the SPARSEST 20, 40, 60 quadratics
    rref_by_w = sorted(rref_basis, key=lambda b: b.bit_count())
    min_w = rref_weights[0] if rref_weights else 0
    med_w = sorted(rref_weights)[len(rref_weights) // 2] if rref_weights else 0
    max_w = max(rref_weights) if rref_weights else 0

    info = {
        "label": label,
        "D": D,
        "q": q,
        "rho": rho,
        "elimlin_free": q - rho,
        "n_pairs": n_pairs,
        "orig_edges": len(orig_edges),
        "rref_edges": len(rref_edges),
        "tau_greedy_orig": tau_orig,
        "tau_lb_orig": lb_orig,
        "tau_greedy_rref": tau_rref,
        "tau_lb_rref": lb_rref,
        "rref_quad_weights_min_med_max": [min(rref_weights) if rref_weights else 0, med_w, max_w],
        "rref_sparsest_10_weights": [b.bit_count() for b in rref_by_w[:10]],
    }
    print(f"  [RHO/TAU {label}] D={D}, q={q}, rho={rho} (ElimLin_free={q-rho}) | "
          f"edges(orig={len(orig_edges)}, rref={len(rref_edges)})/{n_pairs} | "
          f"tau_rref<={tau_rref} (LB>={lb_rref}) | rref_w(min/med/max)={info['rref_quad_weights_min_med_max']} | "
          f"sparsest10={info['rref_sparsest_10_weights']}", flush=True)
    return info


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 52: RHO/TAU DIAGNOSTIC + 4-LEAF D2 CLOSURE BENCH ON B0_11 e=43 ===", flush=True)
    xl3_bin = Path("/tmp/xl3_engine_g52")
    subprocess.run(["g++", "-O3", "-march=native", str(_HERE / "xl3_proof.cpp"), "-o", str(xl3_bin)], check=True)
    g44._G_XL3_BIN = xl3_bin

    s60 = spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()

    env0 = spois.build_cell_root_sound("B0_11", libs)
    tbl = env0["tbl"]
    cb0, orig0 = env0["cb111"], env0["origin111"]
    ell0_mask = h.mask([1, 9, 15, 28])
    ps_ell0 = {1 << i for i, v in enumerate(cb0) if (v & ell0_mask).bit_count() & 1} | ({0} if (orig0 & ell0_mask).bit_count() & 1 else set())

    sr_L0, _ = s60.inject_psets_into_s9(env0["root"], [engine.L_B011_PSET], lib9, tbl)
    env = {**env0, "root": sr_L0}
    sr = spois.fix_a14_fiber(env, 43, lib9)
    sr, _ = s60.inject_psets_into_s9(sr, [ps_ell0], lib9, tbl)
    _, gamma_rows, _ = apo.profiles()
    gamma_targets = {z: (int(gamma_rows[0, ci]) // 16) & 1 for ci, z in enumerate(h.reps[1:], start=1)}
    sr, _ = g44.inject_mod32_quads(sr, env, gamma_targets, lib9)

    f_e = sorted(i for i in range(111) if i not in sr["_lin_pivs"])
    o_e, b_e, _, _ = s60.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr["_lin_pivs"], f_e)
    pois = spois.extract_poisson_joint_ideal(o_e, b_e, f_e, {(0, 64)}, max_deg=3, seed=44043)
    sr, _ = s60.inject_psets_into_s9(sr, pois["psets_le2"] + pois["psets_deg3"], lib9, tbl)
    sr = engine.run_ac180("G52_e43", sr, env, libs, seed=44543)

    # Walk D0=0 -> D1=8
    _, bt0 = g44.pick_best_branching_subtower(sr, tbl, lib_fast)
    eqs0 = engine.point_to_extra_lin_eqs(0, bt0["z_dim"], bt0["P_proj"], bt0["f_act"])
    sr_d0 = spois.s9.run_branch_cascade(lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"], eqs0, tbl, max_xl_rounds=80, verify_subst=False)

    _, bt1 = g44.pick_best_branching_subtower(sr_d0, tbl, lib_fast)
    eqs1 = engine.point_to_extra_lin_eqs(8, bt1["z_dim"], bt1["P_proj"], bt1["f_act"])
    sr_d1 = spois.s9.run_branch_cascade(lib9, sr_d0["_buf"], sr_d0["_quad_ids"], sr_d0["_cub_ids"], sr_d0["_lin_pivs"], eqs1, tbl, max_xl_rounds=80, verify_subst=False)

    _, bt2 = g44.pick_best_branching_subtower(sr_d1, tbl, lib_fast)
    print(f"  [D2] mode={bt2['mode']} Z_{bt2['z_dim']} q={bt2['q']} n_roots={bt2['n_roots']}", flush=True)

    out = {"rho_tau": [], "d2_leaf_bench": []}
    # Inspect D2=5 (the dim=79, q=80 leaf) + D3 root=0
    eqs2_5 = engine.point_to_extra_lin_eqs(5, bt2["z_dim"], bt2["P_proj"], bt2["f_act"])
    sr_d2_5 = spois.s9.run_branch_cascade(lib9, sr_d1["_buf"], sr_d1["_quad_ids"], sr_d1["_cub_ids"], sr_d1["_lin_pivs"], eqs2_5, tbl, max_xl_rounds=80, verify_subst=False)
    out["rho_tau"].append(analyze_rho_tau("e43_D2_5", sr_d2_5, tbl))

    _, bt3 = g44.pick_best_branching_subtower(sr_d2_5, tbl, lib_fast)
    print(f"  [D3 on D2=5] mode={bt3['mode']} Z_{bt3['z_dim']} q={bt3['q']} n_roots={bt3['n_roots']}", flush=True)
    if bt3["n_roots"] > 0:
        r3_0 = bt3["roots"][0]
        eqs3_0 = engine.point_to_extra_lin_eqs(r3_0, bt3["z_dim"], bt3["P_proj"], bt3["f_act"])
        sr_d3_0 = spois.s9.run_branch_cascade(lib9, sr_d2_5["_buf"], sr_d2_5["_quad_ids"], sr_d2_5["_cub_ids"], sr_d2_5["_lin_pivs"], eqs3_0, tbl, max_xl_rounds=80, verify_subst=False)
        out["rho_tau"].append(analyze_rho_tau("e43_D2_5_D3_0", sr_d3_0, tbl))

    # Benchmark closing 4 consecutive D2 leaves (roots 0, 1, 2, 5) with FIXED g44.recurse_close!
    test_roots = [bt2["roots"][0], bt2["roots"][1], bt2["roots"][2], 5]
    seen = set()
    for r2 in test_roots:
        if r2 in seen:
            continue
        seen.add(r2)
        tl = time.perf_counter()
        eqs2 = engine.point_to_extra_lin_eqs(r2, bt2["z_dim"], bt2["P_proj"], bt2["f_act"])
        sr_d2 = spois.s9.run_branch_cascade(lib9, sr_d1["_buf"], sr_d1["_quad_ids"], sr_d1["_cub_ids"], sr_d1["_lin_pivs"], eqs2, tbl, max_xl_rounds=80, verify_subst=False)
        sig = ssig.state_sig(sr_d2)
        if sr_d2["closed_unsat"]:
            res = {"closed_unsat": True, "reason": "s9_direct"}
        else:
            res = g44.recurse_close(f"e43_d0_0_d1_8_d2_{r2}", sr_d2, env, libs, lib_fast, workers=4, deadline=t0 + 600, depth=3, max_depth=6)
        dt = round(time.perf_counter() - tl, 2)
        print(f"  *** [BENCH D2={r2}] sig={sig} -> closed_unsat={res.get('closed_unsat')} reason={res.get('reason')} in {dt}s ***", flush=True)
        out["d2_leaf_bench"].append({"d2_root": int(r2), "sig": sig, "closed_unsat": bool(res.get("closed_unsat")), "reason": res.get("reason"), "time_s": dt})

    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen52_rho_tau_and_bench.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 52 DONE in {out['total_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
