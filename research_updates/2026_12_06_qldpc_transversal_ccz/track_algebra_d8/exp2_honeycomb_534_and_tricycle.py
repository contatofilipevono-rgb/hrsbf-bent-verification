"""
Experiment 2 (track_algebra_d8):
  Part A: True 3D Hyperbolic Honeycombs {5, 3, 4} (w=(6,5), dodecahedral 3-cells!)
          from finite quotients of [5, 3, 4]+ = <a,b,c | a^5=b^3=c^4=(ab)^2=(bc)^2=(abc)^2=1>.
          Tested on A_6 [360], S_6 [720], PGL(2,11) [1320], A_7 [2520], S_7 [5040],
          and PSL(2,11)xZ_2 / PSL(2,19) if needed!
  Part B: Exact Algebraic Diagnosis of 3D Trivariate Tricycle K_*(a,b,c) and
          2D Bivariate Bicycle x S^1_L (local & fold-transversal CCZ!).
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
from stage3b_nonabelian_lr_cayley_ccz import group_from_perms
from track_algebra_d8.exp1_hyperbolic_pq_sweep import build_pgl2_p, build_s6, build_pgl2_9, element_orders


# ---------------------------------------------------------------------------
# Part A: True 3D Hyperbolic {5, 3, 4} Honeycombs
# ---------------------------------------------------------------------------
def build_a6():
    return group_from_perms([(1, 2, 0, 3, 4, 5), (0, 2, 3, 4, 5, 1)], 6)


def build_a7():
    return group_from_perms([(1, 2, 0, 3, 4, 5, 6), (0, 2, 3, 4, 5, 6, 1)], 7)


def find_534_quotients(mul, ords, max_hits=5):
    """
    Find (a, b, c) generating G with:
      ord(a)=5, ord(b)=3, ord(c)=4, ord(ab)=2, ord(bc)=2, ord(abc)=2,
      |<a, b>| == 60 (A_5), |<b, c>| == 24 (S_4).
    Fast search: fix b up to conjugacy!
    """
    m = mul.shape[0]
    inv = np.zeros(m, dtype=np.int32)
    for g in range(m):
        inv[g] = int(np.where(mul[g] == 0)[0][0])

    o5 = [g for g in range(1, m) if ords[g] == 5]
    o3 = [g for g in range(1, m) if ords[g] == 3]
    o4 = [g for g in range(1, m) if ords[g] == 4]
    if not o5 or not o3 or not o4:
        return []

    # Conjugacy class reps of b (order 3)
    vis = set()
    b_reps = []
    for b in o3:
        if b in vis:
            continue
        b_reps.append(b)
        for g in range(m):
            vis.add(int(mul[mul[g, b], inv[g]]))

    def subgrp_size(gens):
        seen = {0}
        q = [0]
        while q:
            u = q.pop()
            for gen in gens:
                v = int(mul[u, gen])
                if v not in seen:
                    seen.add(v)
                    q.append(v)
        return len(seen)

    hits = []
    for b in b_reps:
        # Compatible a (ord 5, ord(ab)=2) and c (ord 4, ord(bc)=2)
        cand_a = [a for a in o5 if ords[int(mul[a, b])] == 2 and subgrp_size((a, b)) == 60]
        cand_c = [c for c in o4 if ords[int(mul[b, c])] == 2 and subgrp_size((b, c)) == 24]
        for a in cand_a:
            ab = int(mul[a, b])
            for c in cand_c:
                abc = int(mul[ab, c])
                if ords[abc] == 2:
                    if subgrp_size((a, b, c)) == m:
                        hits.append((a, b, c))
                        if len(hits) >= max_hits:
                            return hits
    return hits


def build_534_manifold(mul, a, b, c):
    """Build the {5, 3, 4} 3-manifold CSS code (w_X=6, w_Z=5, meta=12)."""
    m = mul.shape[0]
    ab = int(mul[a, b])
    abc = int(mul[ab, c])

    def subgroup(gens):
        seen = {0}
        q = [0]
        while q:
            u = q.pop()
            for gen in gens:
                v = int(mul[u, gen])
                if v not in seen:
                    seen.add(v)
                    q.append(v)
        return sorted(seen)

    def cosets(sub):
        cmap = [-1] * m
        clist = []
        for g in range(m):
            if cmap[g] != -1:
                continue
            cid = len(clist)
            cs = [int(mul[g, h]) for h in sub]
            for x in cs:
                cmap[x] = cid
            clist.append(cs)
        return clist, cmap

    Hv = subgroup((b, c))      # S_4, order 24
    He = subgroup((ab, c))     # D_4, order 8
    Hf = subgroup((a, abc))    # D_5, order 10
    Hc = subgroup((a, b))      # A_5, order 60

    v_cos, v_map = cosets(Hv)
    e_cos, e_map = cosets(He)
    f_cos, f_map = cosets(Hf)
    c_cos, c_map = cosets(Hc)
    V, E, F, C = len(v_cos), len(e_cos), len(f_cos), len(c_cos)

    # H_X (V x E): edge g*He connects vertex g*Hv and vertex g*(ab)*Hv = g*a*Hv
    H_X = np.zeros((V, E), dtype=np.uint8)
    edge_verts = []
    for ei, ec in enumerate(e_cos):
        g = ec[0]
        v0 = v_map[g]
        v1 = v_map[int(mul[g, ab])]
        if v0 == v1:
            return None
        H_X[v0, ei] ^= 1
        H_X[v1, ei] ^= 1
        edge_verts.append((v0, v1))

    # H_Z (F x E): face g*Hf has 5 edges g*a^k * He
    H_Z = np.zeros((F, E), dtype=np.uint8)
    face_cycle = []
    for fi, fc in enumerate(f_cos):
        g = fc[0]
        vs, es = [], []
        for _ in range(5):
            vs.append(v_map[g])
            es.append(e_map[g])
            g = int(mul[g, a])
        for e in es:
            H_Z[fi, e] ^= 1
        face_cycle.append((tuple(vs), tuple(es)))

    assert np.all((H_X @ H_Z.T) % 2 == 0)
    rX = gf2_rref(H_X)[0].shape[0]
    rZ = gf2_rref(H_Z)[0].shape[0]
    k = E - rX - rZ
    return V, E, F, C, k, H_X, H_Z, edge_verts, face_cycle


# ---------------------------------------------------------------------------
# Part B: Algebraic Diagnosis of Trivariate Tricycle K_*(a, b, c) & BB x S^1
# ---------------------------------------------------------------------------
def probe_tricycle_and_bb_algebra():
    print("\n=== PART B: TRIVARIATE TRICYCLE & BB x S^1 CCZ ALGEBRA DIAGNOSIS ===", flush=True)
    # Test small-to-medium Tricycle codes where a, b, c are DISTINCT (NOT associates!)
    # and ALSO test Gross-like BB(A, B) x S^1_L!
    cases = [
        # 1. BB(Z_3 x Z_3) with w=3,3 crossed with Z_3 (c=1+z):
        ("BB_3x3_x_Z3 (1+x+y, 1+x^2+y^2?)", (3, 3, 3), [0, 9, 3], [0, 18, 6], [0, 1]),
        # 2. Genuine high-distance Tricycle over Z_6 x Z_3 (m=18, n=54):
        #    Wait: find (a,b,c) of weight (3,3,3) or (2,3,3) or (2,4,4) with k >= 6 and d_Z >= 4!
        ("TT Z_2xZ_2xZ_2 (wt2,2,2: 3D toric)", (2, 2, 2), [0, 4], [0, 2], [0, 1]),
        ("TT Z_3xZ_3 (wt3,3,3 distinct: 1+x+y, 1+x+y^2, 1+x^2+y?)", (3, 3), [0, 3, 1], [0, 3, 2], [0, 6, 1]),
        # Even-weight polynomials (wt 2, 4, 4 or 4, 4, 4)!
        ("TT Z_4xZ_2 (wt2,4,4 factored)", (4, 2), [0, 2], [0, 2, 1, 3], [0, 4, 1, 5]),
        ("TT Z_4xZ_4 (wt2,2,4)", (4, 4), [0, 4], [0, 1], [0, 4, 1, 5]),
        # Genuine BB code Z_6 x Z_2 (m=12) crossed with Z_2 (m=24, n=72):
        # A = 1 + x + y, B = 1 + x^2 + x^3 y?
        ("BB(Z_6xZ_2) x Z_2 (wt3,3,2)", (6, 2, 2), [0, 4, 2], [0, 8, 14], [0, 1]),
        # Z_3 x Z_3 x Z_2 (m=18, n=54): A = 1+x+y, B = 1+x+xy, C = 1+z
        ("BB(Z_3xZ_3) x Z_2 (wt3,3,2)", (3, 3, 2), [0, 6, 2], [0, 6, 8], [0, 1]),
        # Even-weight BB(Z_4 x Z_4) (wt 4, 4) x Z_2 (m=32, n=96):
        ("TT Z_3xZ_3 (wt2,3,3: 1+x, 1+y+y^2, 1+xy+x^2y^2)", (3, 3), [0, 3], [0, 1, 2], [0, 4, 8]),
        # Nilpotent Z_4 x Z_4 (wt 3, 3, 3) with common root? Wait: in Z_4xZ_4, 1+x+y is unit! Needs EVEN wt!
        # Try wt 4: (1+x)(1+y) = 1+x+y+xy, etc.!
        ("TT Z_4xZ_4 (wt4,4,4: 1+x+y+xy, 1+x^2+y+x^2y, 1+x+y^2+xy^2)", (4, 4), [0, 4, 1, 5], [0, 8, 1, 9], [0, 4, 2, 6]),
    ]
    for name, dims, pa, pb, pc in cases:
        t0 = time.time()
        m, add, neg, HX, HZ, MZ = build_trivariate_tricycle(dims, pa, pb, pc)
        k, GX, GZ, LX, LZ = css_logicals(HX, HZ)
        wX = int(HX[0].sum())
        wZ = int(HZ.sum(1).max())
        if k == 0:
            print(f"  {name}: [[{3*m}, 0]]", flush=True)
            continue
        dX, optX = exact_css_distance_cpsat(HZ, LZ, time_limit=4.0)
        dZ, optZ = exact_css_distance_cpsat(HX, LX, time_limit=4.0)
        if m <= 24:
            ker_phi, T_imgs, vars_list, nt_dim = find_ti_ccz_s3(m, add, HX, LX, GX, mode="S3")
            ccz_str = f"S3_ker={ker_phi.shape[0]}, NONTRIV_CCZ={nt_dim}"
        else:
            ccz_str = "(m>24 skip full TI)"
        print(
            f"  {name:52s}: [[{3*m:3d}, {k:2d}, dZ={dZ}{'' if optZ else '?'}, dX={dX}{'' if optX else '?'}]] "
            f"w=({wX},{wZ}) | {ccz_str} ({time.time()-t0:.1f}s)",
            flush=True,
        )


if __name__ == "__main__":
    print("=== PART A: TRUE 3D HYPERBOLIC {5, 3, 4} DODECAHEDRAL MANIFOLDS (w=(6,5)) ===", flush=True)
    for gname, builder in [
        ("A_6 [360]", build_a6),
        ("S_6 [720]", build_s6),
        ("PGL(2,9) [720]", build_pgl2_9),
        ("PGL(2,11) [1320]", lambda: build_pgl2_p(11)),
        ("A_7 [2520]", build_a7),
    ]:
        t0 = time.time()
        m, mul, inv, _ = builder()
        ords = element_orders(mul)
        hits = find_534_quotients(mul, ords, max_hits=3)
        print(f"  {gname:18s}: {len(hits)} [5,3,4]+ quotients ({time.time()-t0:.1f}s)", flush=True)
        for idx, (a, b, c) in enumerate(hits):
            res = build_534_manifold(mul, a, b, c)
            if res is None:
                print(f"    #{idx}: degenerate edge", flush=True)
                continue
            V, E, F, C, k, HX, HZ, evs, fcyc = res
            print(f"    #{idx}: V={V}, E={E}, F={F}, C={C} -> [[{E}, {k}]] w=(6,5)", flush=True)

    probe_tricycle_and_bb_algebra()
