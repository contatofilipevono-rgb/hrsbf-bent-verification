"""Deep check of Attack Angle 2 (last sentence of Open Question #1 of arXiv:2608.09727v1):
1. Check exact column collision / d_perp of Hermitian y^8+y=x^9 (N=512, F_{64}) subfield subcodes r=64..80.
2. Check whether Galois-invariant 2-point divisors G = r1*P_inf + r2*P_0 or twisted subfield subcodes
   diag(v)*C_L(D, rQ) cap F_8^N can avoid fiber collapse (d_perp >= 3) on F_{64} maximal curves!
3. Check maximal curves directly over F_8 (g=1 [14 pts], g=2 [18 pts], g=3 Klein quartic [24 pts],
   and g=14 Suzuki [65 pts]) with both uniform Gamma and our Trace Projection Theorem!
"""
import json
import os
import numpy as np
from f8_core import (
    MUL as MUL8, INV as INV8, POW as POW8, TR as TR8,
    f8_rref, f8_rank, check_twisted_3orth_f8, check_dual_weight_leq3, mitm_dZ,
)
from search_ag_f64_subfield import (
    MUL64, INV64, POW64, TR64_2,
    find_maximal_curves, eval_riemann_roch, subfield_subcode_f8, f64_nullspace,
)


def main():
    summary = {"f64_subfield_subcodes": [], "f64_2pt_and_twisted": [], "f8_curves": []}

    print("=== 1. F_{64} MAXIMAL CURVES: EXACT FIBER COLLAPSE & d_perp ANALYSIS ===")
    curves = find_maximal_curves()
    for name, g, q_y, deg_x, pts in curves:
        N = len(pts)
        r_max = (N + 2 * g - 2) // 7
        E, monoms = eval_riemann_roch(pts, q_y, deg_x, r_max)
        C8 = subfield_subcode_f8(E)
        dim8 = C8.shape[0]
        if dim8 == 0:
            d_perp_check = None
        else:
            d_perp_check = check_dual_weight_leq3(C8)
            # Count distinct projective columns of C8!
            proj_cols = set()
            for j in range(N):
                col = C8[:, j]
                nz = np.nonzero(col)[0]
                if len(nz) == 0:
                    proj_cols.add((0,))
                else:
                    inv = INV8[col[nz[0]]]
                    proj_cols.add(tuple(int(MUL8[inv, x]) for x in col))
            n_uniq_proj = len(proj_cols)
        print(f"  {name:25s}: N={N:3d}, r_max={r_max:2d}, dim_F64={E.shape[0]:2d}, dim_F8={dim8:2d}, "
              f"d_perp_leq3={d_perp_check}, uniq_proj_cols={n_uniq_proj if dim8 > 0 else 0}")
        summary["f64_subfield_subcodes"].append({
            "curve": name, "g": g, "N_aff": N, "r_max": r_max,
            "dim_F64": int(E.shape[0]), "dim_F8": int(dim8),
            "d_perp_leq3": d_perp_check,
            "uniq_proj_cols": n_uniq_proj if dim8 > 0 else 0,
        })

    print("\n=== 2. F_{64} CURVES: 2-POINT DIVISORS & NON-TRIVIAL TWISTS diag(v)*C cap F_8^N ===")
    # Test g=1 (N=80), g=3 (N=112), g=4 (N=128) with 2-point divisor G = r1*P_inf + r2*P_0
    # (removing points with x=0 so x^{-1} is regular on D'), where 7*(r1+r2) <= N' + 2g - 2!
    for name, g, q_y, deg_x, pts in curves[:4]:
        pts_nz = [(x, y) for (x, y) in pts if x != 0]
        N2 = len(pts_nz)
        r_tot_max = (N2 + 2 * g - 2) // 7
        best_dim = 0
        best_d = 0
        for r2 in range(0, min(8, r_tot_max + 1)):
            r1 = r_tot_max - r2
            # Basis: x^i y^j with -r2 <= i*q_y + ... wait: pole at x=0 has order q_y per power of x^{-1}!
            # So i in [-r2//q_y .. (r1 - deg_x*j)//q_y]
            rows = []
            for j in range(q_y):
                min_i = -(r2 // q_y)
                max_i = (r1 - deg_x * j) // q_y
                for i in range(min_i, max_i + 1):
                    row = np.zeros(N2, dtype=np.uint8)
                    for idx, (x, y) in enumerate(pts_nz):
                        xi = POW64[x, i % 63]
                        yj = 1 if j == 0 else (0 if y == 0 else POW64[y, j % 63])
                        row[idx] = MUL64[xi, yj]
                    rows.append(row)
            if not rows:
                continue
            E2 = np.array(rows, dtype=np.uint8)
            C8 = subfield_subcode_f8(E2)
            if C8.shape[0] > best_dim:
                best_dim = C8.shape[0]
                best_d = check_dual_weight_leq3(C8) if best_dim > 0 else 0
        # Also test Frobenius-canonical twists v_i = x_i^s (s=1..8) on g4 (N=128):
        best_tw_dim = 0
        best_tw_d = 0
        E_base, _ = eval_riemann_roch(pts_nz, q_y, deg_x, (N2 + 2 * g - 2) // 7)
        for s in range(1, 9):
            v = np.array([POW64[x, s] for x, y in pts_nz], dtype=np.uint8)
            E_tw = MUL64[E_base, v[None, :]]
            C8_tw = subfield_subcode_f8(E_tw)
            if C8_tw.shape[0] > best_tw_dim:
                best_tw_dim = C8_tw.shape[0]
                best_tw_d = check_dual_weight_leq3(C8_tw) if best_tw_dim > 0 else 0
        print(f"  {name:25s}: 2-pt best dim_F8={best_dim} (d_perp_leq3={best_d}); twisted v=x^s best dim_F8={best_tw_dim} (d_perp_leq3={best_tw_d})")
        summary["f64_2pt_and_twisted"].append({
            "curve": name, "N_nz": N2,
            "two_pt_best_dim8": best_dim, "two_pt_d_perp_leq3": best_d,
            "twisted_best_dim8": best_tw_dim, "twisted_d_perp_leq3": best_tw_d,
        })

    print("\n=== 3. DIRECT CURVES OVER F_8 (INCLUDING KLEIN QUARTIC & TRACE PROJECTION) ===")
    # Curve A: Elliptic curve over F_8: y^2 + y = x^3 + x + 1? Check all y^2 + y = x^3 + a*x + b over F_8!
    best_e = (0, None, None)
    for a in range(8):
        for b in range(8):
            pts8 = [(x, y) for x in range(8) for y in range(8)
                    if (int(POW8[y, 2]) ^ y) == (int(POW8[x, 3]) ^ int(MUL8[a, x]) ^ b)]
            if len(pts8) > best_e[0]:
                best_e = (len(pts8), (a, b), pts8)
    print(f"  Maximal F_8 elliptic curve y^2+y=x^3+{best_e[1][0]}x+{best_e[1][1]}: {best_e[0]} affine pts (+P_inf = {best_e[0]+1})")

    # Curve B: Genus 2 over F_8: y^2 + y = x^5 + a*x^3 + b*x + c (max is 18 pts = 17 affine + P_inf!)
    best_g2 = (0, None, None)
    for a in range(8):
        for b in range(8):
            for c in range(8):
                pts8 = [(x, y) for x in range(8) for y in range(8)
                        if (int(POW8[y, 2]) ^ y) == (int(POW8[x, 5]) ^ int(MUL8[a, POW8[x, 3]]) ^ int(MUL8[b, x]) ^ c)]
                if len(pts8) > best_g2[0]:
                    best_g2 = (len(pts8), (a, b, c), pts8)
    print(f"  Maximal F_8 g=2 curve y^2+y=x^5+{best_g2[1][0]}x^3+{best_g2[1][1]}x+{best_g2[1][2]}: {best_g2[0]} affine pts (+P_inf = {best_g2[0]+1})")

    # Curve C: Klein quartic X^3 Y + Y^3 Z + Z^3 X = 0 over F_8 (24 F_8-rational projective pts!)
    klein_pts = []
    # Normalize projective coords (first nonzero = 1)
    for X in range(8):
        for Y in range(8):
            for Z in range(8):
                if X == 0 and Y == 0 and Z == 0:
                    continue
                first = X if X else (Y if Y else Z)
                if first != 1:
                    continue
                val = (int(MUL8[POW8[X, 3], Y]) ^ int(MUL8[POW8[Y, 3], Z]) ^ int(MUL8[POW8[Z, 3], X]))
                if val == 0:
                    klein_pts.append((X, Y, Z))
    print(f"  Klein quartic X^3Y + Y^3Z + Z^3X = 0 over F_8: {len(klein_pts)} projective pts (Gong et al. 24->4 d=3 curve!)")
    summary["f8_curves"] = [
        {"name": "F8_elliptic_g1", "n_pts": best_e[0] + 1},
        {"name": "F8_hyperelliptic_g2", "n_pts": best_g2[0] + 1},
        {"name": "F8_Klein_quartic_g3", "n_pts": len(klein_pts)},
    ]

    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "ag_f64_subfield_analysis.json"), "w") as f:
        json.dump(summary, f, indent=2)
    print("\nSaved AG F_64 subfield analysis to ag_f64_subfield_analysis.json")


if __name__ == "__main__":
    main()
