"""
Experiment 8 (track_algebra_d8): Exact Minimum-Weight / Minimum-Depth CCZ Audit
of the Trivariate Tricycle Codes Found in Experiment 4!

Answers the critical algebraic question:
  Are the 12-130 translation-invariant CCZ cocycles found on:
    - Z_6 x Z_3 wt(3,3,3) [[54, 6, dZ=4, dX=10]] w=(9,6)
    - Z_6 x Z_3 wt(2,3,3) [[54, 6, dZ=4, dX=8]]  w=(8,6)
    - Z_4 x Z_4 wt(4,4,4) [[48, 12, dZ=4, dX=8]] w=(12,8)
    - Z_4 x Z_4 wt(2,4,4) [[48, 12, dZ=4, dX=4]] w=(10,8)
  genuinely CONSTANT-DEPTH / LOW-WEIGHT (scalable to n=200..600 with d>=6..8!),
  OR are they global (weight scaling with |G| = m)?
"""
import os
import sys
import time
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from stage1_koszul_ccz_probe import gf2_rref, css_logicals, build_trivariate_tricycle
from stage1b_s3_cup_product import find_ti_ccz_s3, min_weight_nontrivial_ccz, exact_css_distance_cpsat


def audit_case(name, dims, pa, pb, pc, time_limit=15.0):
    t0 = time.time()
    m, add, neg, HX, HZ, MZ = build_trivariate_tricycle(dims, pa, pb, pc)
    k, GX, GZ, LX, LZ = css_logicals(HX, HZ)
    wX = int(HX[0].sum())
    wZ = int(HZ.sum(1).max())
    dZ, optZ = exact_css_distance_cpsat(HX, LX, time_limit=5.0)
    dX, optX = exact_css_distance_cpsat(HZ, LZ, time_limit=5.0)
    ker_phi, T_imgs, vars_list, nt_dim = find_ti_ccz_s3(m, add, HX, LX, GX, mode="S3")
    print(f"\n[{name}]")
    print(f"  [[{3*m}, {k}, dZ={dZ}{'' if optZ else '?'}, dX={dX}{'' if optX else '?'}]] w=({wX},{wZ}) | S3_ker={ker_phi.shape[0]}, NONTRIV_CCZ={nt_dim}")

    # Check if there is a LOCAL (small-radius / sparse!) solution by testing min_weight_nontrivial_ccz
    # First check direct CP-SAT min weight (if ker_phi dim is too large, check restricted support first!)
    # Wait: ker_phi has dim ~1000-1400, which is fine for checking whether a SMALL-SUPPORT solution exists
    # by checking the dual (nullspace = R_cur constraints directly? Better: restrict to small shifts or check min_weight)!
    # Even cleaner: test whether ANY solution exists with ONLY shifts (r, s) inside a subset S of size <= 6,
    # AND run min_weight_nontrivial_ccz!
    res = min_weight_nontrivial_ccz(ker_phi, T_imgs, vars_list, time_limit=time_limit)
    if res is not None:
        wt, is_opt, supp, T_vec = res
        deg1 = [0, 0, 0]; deg2 = [0, 0, 0]; deg3 = [0, 0, 0]
        for (a, b, c, r, s) in supp:
            deg1[a] += 1; deg2[b] += 1; deg3[c] += 1
        max_deg = max(deg1 + deg2 + deg3)
        T = T_vec.reshape(k, k, k)
        nz = list(zip(*np.nonzero(T)))
        print(
            f"  -> MIN-WEIGHT CCZ: #terms={wt} ({'OPT' if is_opt else 'UB'}), max_qubit_deg={max_deg} "
            f"(blk1={deg1}, blk2={deg2}, blk3={deg3}), #log_CCZ={len(nz)} ({time.time()-t0:.1f}s)"
        )
        print(f"     sample terms: {supp[:10]}")
    else:
        print(f"  -> min_weight solver returned None ({time.time()-t0:.1f}s)")


if __name__ == "__main__":
    cases = [
        ("Z_6xZ_3 wt(3,3,3) [[54,6,4,10]]", (6, 3), [0, 7, 8], [0, 8, 10], [0, 1, 5]),
        ("Z_6xZ_3 wt(2,3,3) [[54,6,4,8]]",  (6, 3), [0, 16], [0, 2, 17], [0, 2, 8]),
        ("Z_4xZ_4 wt(4,4,4) [[48,12,4,8]]", (4, 4), [0, 9, 11, 13], [0, 6, 8, 9], [0, 1, 12, 15]),
        ("Z_4xZ_4 wt(2,4,4) [[48,12,4,4]]", (4, 4), [0, 13], [0, 8, 10, 15], [0, 3, 6, 10]),
    ]
    for name, dims, pa, pb, pc in cases:
        audit_case(name, dims, pa, pb, pc, time_limit=15.0)
