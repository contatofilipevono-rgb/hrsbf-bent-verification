"""
Rigorous d_X >= d_Z certification for Track 3 champions.

The CP-SAT d_X values in champions_sheaf.json are UPPER BOUNDS only.  To make the
code distance d = min(d_X, d_Z) = d_Z rigorous, we pose the FEASIBILITY problem

    exists x in ker(H_Z), L_Z x != 0 (mod 2), |x| <= d_Z - 1 ?

If CP-SAT returns INFEASIBLE, then d_X >= d_Z is PROVEN, hence d = d_Z exactly.
Otherwise the result is reported honestly as UNPROVEN (timeout).

Reads champions_sheaf.json (written by certify_sheaf_champions.py) and appends a
`d_X_lower_bound` / `d_X_lb_status` / `d_status` field to every champion.
"""
import json
import time
from pathlib import Path
import numpy as np

from verify_utils import exact_css_distance_cpsat
from exp1_routeA_sheaf_multiplication import build_local_codes
from exp1c_routeA_fixed_sheaf_and_hyperbolic import build_sheaf_3torus_exact
from exp2_routeB_3d_balanced_products import (
    build_graph_theta, build_graph_k4, build_graph_k33,
    build_cubical_product_3, lift_cubical_complex_zm,
)
from exp2b_routeB_cegar_parallel_ccz import spanning_tree_and_cycle_basis
from exp2d_routeB_girth6_balanced_and_even_lifts import css_logicals_fast

OUT_DIR = Path(__file__).resolve().parent
GRAPHS = {"Theta3": build_graph_theta(3), "K4": build_graph_k4(), "K33": build_graph_k33()}
FACTORS = {
    "Theta3_3_m19_d6": ("Theta3", "Theta3", "Theta3"),
    "K4_3_m5_d6": ("K4", "K4", "K4"),
    "K4_2_K33_m5_d6": ("K4", "K4", "K33"),
    "K33_3_m3_d6": ("K33", "K33", "K33"),
}


def rebuild_routeB(rec):
    g1, g2, g3 = (GRAPHS[x] for x in FACTORS[rec["label"]])
    m = rec["construction"]["m"]
    c_vec = rec["construction"]["c_vec"]
    V1, E1l = g1; V2, E2l = g2; V3, E3l = g3
    E1, E2, E3 = len(E1l), len(E2l), len(E3l)
    _, nt1, _, _ = spanning_tree_and_cycle_basis(V1, E1l)
    _, nt2, _, _ = spanning_tree_and_cycle_basis(V2, E2l)
    _, nt3, _, _ = spanning_tree_and_cycle_basis(V3, E3l)
    B1, B2 = len(nt1), len(nt2)
    V0, E0, F0, C0, ev0, fe0, cf0, cup0 = build_cubical_product_3(g1, g2, g3)
    off1 = E1 * V2 * V3
    off2 = off1 + V1 * E2 * V3
    alpha = np.zeros(E0, dtype=np.int32)
    for i, e1 in enumerate(nt1):
        for v2 in range(V2):
            for v3 in range(V3):
                alpha[(e1 * V2 + v2) * V3 + v3] = c_vec[i]
    for i, e2 in enumerate(nt2):
        for v1 in range(V1):
            for v3 in range(V3):
                alpha[off1 + (v1 * E2 + e2) * V3 + v3] = c_vec[B1 + i]
    for i, e3 in enumerate(nt3):
        for v1 in range(V1):
            for v2 in range(V2):
                alpha[off2 + (v1 * V2 + v2) * E3 + e3] = c_vec[B1 + B2 + i]
    out = lift_cubical_complex_zm(V0, E0, F0, C0, ev0, fe0, cf0, cup0, alpha, m)
    return out[8], out[9]


def rebuild_routeA(rec):
    codes = build_local_codes()
    from exp1b_routeA_sheaf_cohomology import find_automorphisms_of_code
    G_std, _ = find_automorphisms_of_code(codes[rec["construction"]["stalk_code"]], max_count=1)
    M = np.array(rec["construction"]["M_matrix"], dtype=np.uint8)
    k0 = G_std.shape[0]
    I = np.eye(k0, dtype=np.uint8)
    mats = []
    for p in rec["construction"]["holonomy_powers"]:
        R = I.copy()
        for _ in range(p):
            R = (R @ M) % 2
        mats.append(R)
    H_X, H_Z, _ = build_sheaf_3torus_exact(3, 3, 3, G_std, *mats)
    return H_X, H_Z


if __name__ == "__main__":
    path = OUT_DIR / "champions_sheaf.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for rec in data["champions"]:
        t0 = time.time()
        H_X, H_Z = rebuild_routeB(rec) if rec["label"] in FACTORS else rebuild_routeA(rec)
        assert H_X.shape[1] == rec["n"]
        k, GX, GZ, LX, LZ = css_logicals_fast(H_X, H_Z)
        assert k == rec["k"]
        dZ = rec["d_Z"]
        _, st = exact_css_distance_cpsat(H_Z, LZ, time_limit=240.0, hint_ub=dZ - 1)
        if st == "INFEASIBLE":
            rec["d_X_lower_bound"] = dZ
            rec["d_X_lb_status"] = f"PROVEN (CP-SAT INFEASIBLE for |x| <= {dZ - 1})"
            rec["d_status"] = f"d = d_Z = {dZ} EXACT"
        else:
            rec["d_X_lower_bound"] = None
            rec["d_X_lb_status"] = f"UNPROVEN (CP-SAT {st} within 240 s for |x| <= {dZ - 1})"
            rec["d_status"] = f"d <= {dZ} (d_X >= d_Z NOT proven)"
        print(f"{rec['label']:26s} n={rec['n']:4d} k={rec['k']:2d} dZ={dZ} | dX>={dZ}? {st} ({time.time()-t0:.1f}s)", flush=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"Updated {path}")
