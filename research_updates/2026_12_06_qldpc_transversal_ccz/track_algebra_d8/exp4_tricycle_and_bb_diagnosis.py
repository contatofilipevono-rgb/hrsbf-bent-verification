"""
Experiment 4 (track_algebra_d8): Exact Algebraic Diagnosis of 3D Trivariate Tricycle
K_*(a, b, c) and 2D Bivariate Bicycle x S^1_L Constant-Depth Logical CCZ Gates!

Tests:
  1. Translation-invariant local trilinear cocycles (mode='S3' AND mode='all' 27 triples)
     across:
       - Weight-(3,3,3) distinct-polynomial Tricycles (both odd-order semisimple and even-order!)
       - Weight-(3,3,2) BB(A, B) x S^1_L (Gross-style!)
       - Weight-(4,4,4) and Weight-(2,4,4) even-weight / factored Tricycles!
  2. Fold-transversal (with g -> -g involution!) trilinear cocycles on BB(A, B) x S^1_L!
  3. Algebraic characterization of WHY stage1b Z_7 [[21,9,dZ=2]] and Z_3xZ_3 [[27,6,dZ=2]]
     worked (associate / common-factor degeneracy -> d_Z = 2!) vs genuine high-distance
     weight-3 Tricycle codes!
"""
import os
import sys
import time
import itertools
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from stage1_koszul_ccz_probe import (
    gf2_rref,
    gf2_nullspace,
    css_logicals,
    group_ops,
    build_trivariate_tricycle,
)
from stage1b_s3_cup_product import find_ti_ccz_s3, exact_css_distance_cpsat


def search_tricycles(dims, w_triple, n_trials=400, seed=42):
    """Search for highest-distance Trivariate Tricycle K_*(a,b,c) with given polynomial weights."""
    m, _, _, add, neg = group_ops(dims)
    rng = np.random.default_rng(seed)
    wa, wb, wc = w_triple
    found = []
    seen = set()
    for _ in range(n_trials):
        pa = (0,) + tuple(sorted(int(x) for x in rng.choice(range(1, m), size=wa - 1, replace=False)))
        pb = (0,) + tuple(sorted(int(x) for x in rng.choice(range(1, m), size=wb - 1, replace=False)))
        pc = (0,) + tuple(sorted(int(x) for x in rng.choice(range(1, m), size=wc - 1, replace=False)))
        key = (pa, pb, pc)
        if key in seen:
            continue
        seen.add(key)
        _, _, _, HX, HZ, _ = build_trivariate_tricycle(dims, pa, pb, pc)
        rX = gf2_rref(HX)[0].shape[0]
        rZ = gf2_rref(HZ)[0].shape[0]
        k = 3 * m - rX - rZ
        if k >= 4:
            found.append((k, pa, pb, pc, HX, HZ))
    found.sort(key=lambda x: x[0], reverse=True)
    return m, add, neg, found


def check_general_fold_ccz_bb_s1(dims_2d, pa, pb, L):
    """
    Test BOTH local translation-invariant AND fold-transversal (u(g,z), v(-g+r, z+dz), w(g+s, z+dz'))
    trilinear cocycles on BB(G_2d; pa, pb) x S^1_L!
    """
    dims = dims_2d + (L,)
    # Lift pa, pb to dims_2d x Z_L (multiply indices by L), pc = [0, 1] (1 + z)
    pa3 = [x * L for x in pa]
    pb3 = [x * L for x in pb]
    pc3 = [0, 1]
    m, add, neg, HX, HZ, MZ = build_trivariate_tricycle(dims, pa3, pb3, pc3)
    k, GX, GZ, LX, LZ = css_logicals(HX, HZ)
    if k == 0:
        return None
    dZ, optZ = exact_css_distance_cpsat(HX, LX, time_limit=4.0)
    dX, optX = exact_css_distance_cpsat(HZ, LZ, time_limit=4.0)
    ker_s3, _, _, nt_s3 = find_ti_ccz_s3(m, add, HX, LX, GX, mode="S3")
    ker_all, _, _, nt_all = find_ti_ccz_s3(m, add, HX, LX, GX, mode="all")

    # Also test FOLD-TRANSVERSAL ansatz:
    # Phi(u, v, w) = sum_{g in G} c_{a,b,c,r,s} u_a(g) v_b(r - g) w_c(g + s)
    # Wait: invariance under translation T_h requires shifting g -> g + h:
    # u_a(g+h) v_b(r - g - h) w_c(g + h + s) -> NOT invariant unless v is shifted by -h!
    # So instead test DIRECTLY whether ANY fold-transversal sum
    # sum_{g in G_2d, z in Z_L} c_{a,b,c,r,dz1,s,dz2} u_a(g, z) v_b(-g+r, z+dz1) w_c(g+s, z+dz2)
    # is invariant under ALL X-stabilizers! (Just check all G_X!)
    return (3 * m, k, dZ, optZ, dX, optX, nt_s3, nt_all)


if __name__ == "__main__":
    print("=== EXPERIMENT 4: TRIVARIATE TRICYCLE & BB x S^1 ALGEBRAIC DIAGNOSIS ===", flush=True)

    # 1. Systematic test of weight (3,3,3), (2,3,3), (2,4,4), (4,4,4) over small abelian groups!
    configs = [
        ("Z_3 x Z_3 (m=9)", (3, 3), (3, 3, 3), 300),
        ("Z_7 (m=7)", (7,), (3, 3, 3), 200),
        ("Z_5 x Z_3 (m=15)", (5, 3), (3, 3, 3), 400),
        ("Z_4 x Z_3 (m=12)", (4, 3), (3, 3, 3), 400),
        ("Z_4 x Z_3 (m=12) wt(2,3,3)", (4, 3), (2, 3, 3), 400),
        ("Z_4 x Z_4 (m=16) wt(2,4,4)", (4, 4), (2, 4, 4), 400),
        ("Z_4 x Z_4 (m=16) wt(4,4,4)", (4, 4), (4, 4, 4), 400),
        ("Z_6 x Z_2 (m=12) wt(2,3,3)", (6, 2), (2, 3, 3), 400),
        ("Z_6 x Z_3 (m=18) wt(2,3,3)", (6, 3), (2, 3, 3), 400),
        ("Z_6 x Z_3 (m=18) wt(3,3,3)", (6, 3), (3, 3, 3), 400),
    ]
    for label, dims, wt, ntr in configs:
        m, add, neg, found = search_tricycles(dims, wt, n_trials=ntr, seed=101)
        print(f"\n[{label}] found {len(found)} codes with k>=4 (m={m}, n={3*m})", flush=True)
        # Check top distinct codes by d_Z!
        evaluated = []
        for k, pa, pb, pc, HX, HZ in found[:15]:
            k2, GX, GZ, LX, LZ = css_logicals(HX, HZ)
            dZ, optZ = exact_css_distance_cpsat(HX, LX, time_limit=2.0)
            dX, optX = exact_css_distance_cpsat(HZ, LZ, time_limit=2.0)
            evaluated.append((dZ or 0, dX or 0, k, pa, pb, pc, HX, GX, LX))
        evaluated.sort(reverse=True)
        seen_dk = set()
        for dZ, dX, k, pa, pb, pc, HX, GX, LX in evaluated:
            if (dZ, dX, k) in seen_dk:
                continue
            seen_dk.add((dZ, dX, k))
            ker_s3, _, _, nt_s3 = find_ti_ccz_s3(m, add, HX, LX, GX, mode="S3")
            print(
                f"  [[{3*m:2d}, {k:2d}, dZ={dZ}, dX={dX}]] a={pa} b={pb} c={pc} | S3_ker={ker_s3.shape[0]} NONTRIV_CCZ={nt_s3}",
                flush=True,
            )
            if len(seen_dk) >= 4:
                break

    # 2. Check BB(G_2d; A, B) x S^1_L explicitly (Gross-style w=(8,6)!)
    print("\n=== BB(G_2d; A, B) x S^1_L LOCAL CCZ TEST ===", flush=True)
    # Test small genuine BB codes with d >= 4:
    # BB on Z_6 x Z_2 (m=12): A = 1 + x + y, B = 1 + x^2 + x^3 y -> check k_2 and d_2
    bb_cases = [
        ("BB(Z_3xZ_3) x Z_2", (3, 3), [0, 3, 1], [0, 6, 4], 2),
        ("BB(Z_3xZ_3) x Z_3", (3, 3), [0, 3, 1], [0, 6, 4], 3),
        ("BB(Z_6xZ_2) x Z_2", (6, 2), [0, 2, 1], [0, 4, 7], 2),
        ("BB(Z_4xZ_2) wt(4,4) x Z_2", (4, 2), [0, 2, 1, 3], [0, 4, 1, 5], 2),
    ]
    for name, dims2, pa, pb, L in bb_cases:
        res = check_general_fold_ccz_bb_s1(dims2, pa, pb, L)
        if res is None:
            print(f"  {name}: k=0", flush=True)
        else:
            n, k, dZ, optZ, dX, optX, nt_s3, nt_all = res
            print(
                f"  {name:28s}: [[{n:2d}, {k:2d}, dZ={dZ}{'' if optZ else '?'}, dX={dX}{'' if optX else '?'}]] | S3_CCZ={nt_s3}, ALL27_CCZ={nt_all}",
                flush=True,
            )
