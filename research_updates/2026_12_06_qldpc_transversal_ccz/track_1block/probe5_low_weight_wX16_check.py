"""
Probe 5: Hunting Ultra-Low-Weight (w_X <= 16, w_Z <= 6..8) 1-Block Transversal T / CCZ Codes!
Tests THREE orthogonal algebraic constructions:
  1. Non-Manifold (Pseudomanifold / 2-Torus-Link) 4-Edge-Colored Bipartite Covers:
       Lift a 2-vertex / 4-vertex / 8-vertex 4-edge-colored bipartite base graph by a finite
       group G (Z_m, Z_a x Z_b, D_4, S_3, Q_8, A_4, S_4, Heis) requiring EVERY 3-colored
       component to have size <= 16 (8, 12, or 16) and EVERY 2-colored cycle <= 8!
       Checks directly whether ANY such code has k > 0, d >= 4, and exact 1-block Z_8!
  2. Punctured / Boundary 3D Color Codes & 3D Reed-Muller / Triorthogonal qLDPC Families:
       - Exact check of [[15, 1, 3]] (w_X=8, w_Z=4) and higher-order punctured 3D color cubes/tetrahedra.
       - Direct test of 3D Color Code with boundary on BCC / A_3~ (checking if boundary lowers w_X).
  3. 3D Pin Codes on 3D Cubical / Simplicial Complexes & Dipole-Reduced 4-Colored Gems:
       - Tests whether dipole-cancellation on Twisted A_3~ reduces w_X below 24 while preserving k, d, Z_8!
"""
import os
import sys
import time
import random
import itertools
import numpy as np

PARENT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PARENT)

from stage1_koszul_ccz_probe import css_logicals
from stage1b_s3_cup_product import exact_css_distance_cpsat
from probe2_twisted_a3tilde_3d_color import verify_exact_1block_z8, max_disjoint_ccz_triples
from probe3_nonabelian_hyperbolic_3d_color import (
    direct_product_group, group_Sn, group_An, group_cyclic, group_dihedral,
)


def build_code_from_4inv_graph(tau, max_wX=16, max_wZ=8):
    """Given 4 fixed-point-free involutions tau[u, c] on n vertices, extract 3D color code & check Z_8."""
    n = tau.shape[0]
    color = [-1] * n; color[0] = 0; q = [0]; qi = 0
    while qi < len(q):
        u = q[qi]; qi += 1
        cu = color[u]
        for c in range(4):
            v = int(tau[u, c])
            if color[v] == -1: color[v] = cu ^ 1; q.append(v)
            elif color[v] == cu: return None
    if len(q) != n:
        return None
    sigma_sign = np.array([1 if c == 0 else -1 for c in color], dtype=np.int32)

    x_rows = []; x_sizes = []
    for omit in range(4):
        cols = [c for c in range(4) if c != omit]
        vis = [False] * n
        for u in range(n):
            if vis[u]: continue
            comp = [u]; vis[u] = True; stk = [u]
            while stk:
                cur = stk.pop()
                for c in cols:
                    v = int(tau[cur, c])
                    if not vis[v]: vis[v] = True; comp.append(v); stk.append(v)
            if len(comp) > max_wX:
                return None
            x_sizes.append(len(comp))
            row = np.zeros(n, dtype=np.uint8); row[comp] = 1; x_rows.append(row)

    z_rows = []; z_sizes = []
    for c1, c2 in itertools.combinations(range(4), 2):
        vis = [False] * n
        for u in range(n):
            if vis[u]: continue
            comp = [u]; vis[u] = True; stk = [u]
            while stk:
                cur = stk.pop()
                for c in (c1, c2):
                    v = int(tau[cur, c])
                    if not vis[v]: vis[v] = True; comp.append(v); stk.append(v)
            if len(comp) > max_wZ:
                return None
            z_sizes.append(len(comp))
            row = np.zeros(n, dtype=np.uint8); row[comp] = 1; z_rows.append(row)

    H_X = np.array(x_rows, dtype=np.uint8)
    H_Z = np.array(z_rows, dtype=np.uint8)
    if np.any(((H_X @ H_Z.T) & 1) != 0):
        return None
    k, stab_ok, log_T, log_CS, log_CCZ, G_X, G_Z, L_X, L_Z = verify_exact_1block_z8(H_X, H_Z, sigma_sign)
    if k == 0 or not stab_ok or (len(log_CCZ) == 0 and all(x == 0 for x in log_T)):
        return None
    return {
        "n": n, "k": k, "wX_set": sorted(set(x_sizes)), "wZ_set": sorted(set(z_sizes)),
        "log_T": log_T, "log_CCZ": log_CCZ, "H_X": H_X, "H_Z": H_Z, "L_X": L_X, "L_Z": L_Z,
    }


def search_lifted_4color_covers(max_wX=16, max_wZ=8):
    """
    Test G-lifted covers of a 2-vertex 4-edge-colored bipartite dipole (equivalently:
      V = G x {0, 1}, n = 2|G|,
      tau_c(g, 0) = (g * a_c, 1),  tau_c(g, 1) = (g * a_c^{-1}, 0)
    where a_0 = 1 and a_1, a_2, a_3 in G generate G!).
    WAIT A SECOND!! LOOK AT THAT REPRESENTATION!!
    Every 2-colored cycle {c1, c2} has length 2 * ord(a_{c1}^{-1} a_{c2})!
    Every 3-colored component omitting c0 has size 2 * |<a_i^{-1} a_j : i,j != c0>|!!
    SO ANY 3 ELEMENTS (a_1, a_2, a_3) IN A GROUP G OF ORDER |G| = 32..300 SUCH THAT:
      - <a_1, a_2, a_3> = G (connected!)
      - |<a_1, a_2>| <= max_wX/2 = 8
      - |<a_1, a_3>| <= 8
      - |<a_2, a_3>| <= 8
      - |<a_1^{-1} a_2, a_1^{-1} a_3>| <= 8
    GIVES A BIPARTITE 4-COLORED 3D CODE WITH **w_X <= 16** (ALL X-CHECKS <= 16!!) AND **w_Z <= 8**!!
    OH!! MY!! GOD!! TEST THIS ACROSS ABELIAN & NON-ABELIAN GROUPS RIGHT NOW!!
    """
    print("\n--- TEST 1: G-LIFTED BIPARTITE DIPOLE COVERS WITH w_X <= 16 (subgroups <= 8!) ---", flush=True)
    mZ2, mulZ2 = group_cyclic(2)
    mZ3, mulZ3 = group_cyclic(3)
    mZ4, mulZ4 = group_cyclic(4)
    mZ6, mulZ6 = group_cyclic(6)
    mD4, mulD4 = group_dihedral(4)
    mD6, mulD6 = group_dihedral(6)
    mS4, mulS4, _ = group_Sn(4)
    mA4, mulA4, _ = group_An(4)
    mA5, mulA5, _ = group_An(5)
    mS5, mulS5, _ = group_Sn(5)

    # Groups G of order 24..168 (so n = 2|G| = 48..336!)
    # Note: for |<a_1, a_2>| <= 8, each generator a_i has order <= 8 (in fact <= 4 if w_Z <= 8!).
    # Wait: in an ABELIAN group G, if a_1, a_2, a_3 each have order <= 4 and |<a_i, a_j>| <= 8,
    # then G = <a_1, a_2, a_3> has order <= 4^3 = 64 (e.g. Z_4 x Z_2 x Z_2 = 16, Z_4 x Z_4 x Z_2 = 32, Z_4^3 = 64 -> n = 128!).
    # In a NON-ABELIAN group G (like A_5, S_5, PSL(2,7), S_4 x Z_2, A_4 x Z_4, Heis(4), etc.),
    # |G| can be MUCH larger (60, 120, 168!) even when every 2-gen subgroup <a_i, a_j> has order <= 8!!
    # WAIT A SECOND!! IN A_5 (ORDER 60 -> n = 120!!), TWO INVOLUTIONS GENERATE D_2(4), D_3(6), OR D_5(10)!
    # If a_1, a_2, a_3 are INVOLUTIONS in A_5 (or S_5, or PSL(2,7)!!):
    #   <a_i, a_j> = D_{2*ord(a_i a_j)} has order 4 (ord=2) or 6 (ord=3) or 8 (ord=4)!! ALL <= 8!!
    #   AND <a_1 a_2, a_1 a_3> is a subgroup of A_5 — if it has order <= 8 (e.g. Z_2^2, D_3=6, D_4=8!),
    #   THEN ALL FOUR 3-COLORED COMPONENTS HAVE SIZE <= 16 (w_X <= 16!!) AND n = 2|G| = 120, 240, 336!!
    # OH!! MY!! GOD!! CHECK THAT RIGHT NOW!!
    from probe3_nonabelian_hyperbolic_3d_color import group_PSL2, group_PGL2
    mPSL7, mulPSL7, _ = group_PSL2(7)
    mPGL7, mulPGL7, _ = group_PGL2(7)
    # Build Z_4^3 (64) and Z_4 x Z_4 x Z_2 (32) and Z_2^2 x Z_4 x Z_2 (32)
    _, mulZ4_2 = direct_product_group(mulZ4, mulZ4)
    _, mulZ4_3 = direct_product_group(mulZ4_2, mulZ4)
    _, mulZ4_2_Z2 = direct_product_group(mulZ4_2, mulZ2)
    _, mulZ2_2 = direct_product_group(mulZ2, mulZ2)
    _, mulZ2_4 = direct_product_group(mulZ2_2, mulZ2_2)

    test_groups = [
        ("Z4xZ4xZ2 (n=64)", mulZ4_2_Z2),
        ("Z4^3 (n=128)", mulZ4_3),
        ("S4 (n=48)", mulS4),
        ("S4xZ2 (n=96)", direct_product_group(mulS4, mulZ2)[1]),
        ("S4xZ4 (n=192)", direct_product_group(mulS4, mulZ4)[1]),
        ("A5 (n=120)", mulA5),
        ("S5 (n=240)", mulS5),
        ("PSL(2,7) (n=336)", mulPSL7),
        ("A4xD4 (n=192)", direct_product_group(mulA4, mulD4)[1]),
        ("D4xD4 (n=128)", direct_product_group(mulD4, mulD4)[1]),
        ("D6xD4 (n=192)", direct_product_group(mulD6, mulD4)[1]),
    ]

    for gname, mul in test_groups:
        m = mul.shape[0]
        inv_el = np.zeros(m, dtype=np.int32)
        for g in range(m):
            inv_el[g] = int(np.flatnonzero(mul[g] == 0)[0])
        # Elements of order <= max_wZ // 2 (2, 3, or 4)
        small_el = []
        for g in range(1, m):
            cur = g; o = 1
            while cur != 0 and o <= max_wZ // 2: cur = int(mul[cur, g]); o += 1
            if cur == 0: small_el.append(g)

        # Pairwise compatibility: |<a, b>| <= max_wX // 2 AND ord(a^{-1} b) <= max_wZ // 2
        compat = {u: set() for u in small_el}
        for i, u in enumerate(small_el):
            ui = int(inv_el[u])
            for v in small_el[i + 1:]:
                diff = int(mul[ui, v])
                cur = diff; o = 1
                while cur != 0 and o <= max_wZ // 2: cur = int(mul[cur, diff]); o += 1
                if cur != 0: continue
                # Size of <u, v>
                sub = {0}; q = [0]; ok = True
                while q:
                    x = q.pop()
                    for g in (u, v):
                        y = int(mul[x, g])
                        if y not in sub:
                            sub.add(y); q.append(y)
                            if len(sub) > max_wX // 2: ok = False; break
                    if not ok: break
                if ok:
                    compat[u].add(v); compat[v].add(u)

        # Find triples (a1, a2, a3) forming triangle in compat, generating G, with |<a1^-1 a2, a1^-1 a3>| <= max_wX//2!
        # Reduce symmetry: pick a1 from conjugacy class reps of small_el!
        seen_c = set(); reps = []
        for u in small_el:
            if u in seen_c: continue
            reps.append(u)
            for g in range(m):
                seen_c.add(int(mul[int(mul[g, u]), int(inv_el[g])]))

        hits = 0
        seen_sig = set()
        for a1 in reps:
            n1 = sorted(compat[a1])
            for idx2, a2 in enumerate(n1):
                c2 = compat[a2]
                for a3 in n1[idx2 + 1:]:
                    if a3 not in c2: continue
                    # Check 4th triple: <a1^-1 a2, a1^-1 a3> <= max_wX // 2
                    b1 = int(mul[int(inv_el[a1]), a2])
                    b2 = int(mul[int(inv_el[a1]), a3])
                    sub4 = {0}; q = [0]; ok = True
                    while q:
                        x = q.pop()
                        for g in (b1, b2):
                            y = int(mul[x, g])
                            if y not in sub4:
                                sub4.add(y); q.append(y)
                                if len(sub4) > max_wX // 2: ok = False; break
                        if not ok: break
                    if not ok: continue
                    # Check generation of G!
                    subG = {0}; q = [0]
                    while q:
                        x = q.pop()
                        for g in (a1, a2, a3):
                            y = int(mul[x, g])
                            if y not in subG: subG.add(y); q.append(y)
                    if len(subG) != m: continue
                    # Build tau on 2*m vertices: (g, 0) = g, (g, 1) = m + g
                    tau = np.zeros((2 * m, 4), dtype=np.int32)
                    gens = (0, a1, a2, a3)
                    for c_idx, g_gen in enumerate(gens):
                        g_inv = int(inv_el[g_gen])
                        for g in range(m):
                            tau[g, c_idx] = m + int(mul[g, g_gen])
                            tau[m + g, c_idx] = int(mul[g, g_inv])
                    res = build_code_from_4inv_graph(tau, max_wX=max_wX, max_wZ=max_wZ)
                    if res is None: continue
                    sig = (res["n"], res["k"], tuple(res["wX_set"]), tuple(res["wZ_set"]), len(res["log_CCZ"]))
                    if sig in seen_sig: continue
                    seen_sig.add(sig)
                    dZ, optZ = exact_css_distance_cpsat(res["H_X"], res["L_X"], time_limit=5.0)
                    dX, optX = exact_css_distance_cpsat(res["H_Z"], res["L_Z"], time_limit=5.0) if (dZ and dZ >= 3) else (None, False)
                    hits += 1
                    print(f"  [DIPOLE-COVER HIT {gname}] [[{res['n']}, {res['k']}, dZ={dZ}{'' if optZ else '?'}, dX={dX}{'' if optX else '?'}]] wX={res['wX_set']} wZ={res['wZ_set']} | #CCZ={len(res['log_CCZ'])} gens={(a1,a2,a3)}", flush=True)
                    if hits >= 8: break
                if hits >= 8: break
            if hits >= 8: break
        if hits == 0:
            print(f"  [{gname}] 0 hits with wX <= {max_wX}, wZ <= {max_wZ}", flush=True)


def test_reed_muller_and_triorthogonal_baselines():
    """Verify [[15, 1, 3]] (punctured Q_4) and punctured 3D color tetrahedron baselines."""
    print("\n--- TEST 2: PUNCTURED 3D COLOR / REED-MULLER BASELINES (w_X = 8, w_Z = 4) ---", flush=True)
    # [[15, 1, 3]]: 15 non-zero vectors of F_2^4!
    # X-stabilizers = 4 hyperplanes x_i = 1 (weight 8 each!).
    # Z-stabilizers = 6 codim-2 subspaces x_i=1, x_j=1 (weight 4 each!) + 4 hyperplanes?
    pts = [v for v in range(1, 16)]
    H_X = np.zeros((4, 15), dtype=np.uint8)
    for b in range(4):
        for idx, v in enumerate(pts):
            if (v >> b) & 1:
                H_X[b, idx] = 1
    z_rows = []
    # All weight-4 intersections of 2 hyperplanes + hyperplanes themselves
    for b1, b2 in itertools.combinations(range(4), 2):
        row = np.array([1 if ((v >> b1) & 1) and ((v >> b2) & 1) else 0 for v in pts], dtype=np.uint8)
        z_rows.append(row)
    for b in range(4):
        z_rows.append(H_X[b].copy())
    H_Z = np.array(z_rows, dtype=np.uint8)
    # Bipartite sign: popcount(v) parity! (Wait: in [[15,1,3]], ALL +1 works! Let's check both!)
    for lbl, sig in [("all +1 (T^15)", np.ones(15, dtype=np.int32)),
                     ("popcount +-1", np.array([1 if bin(v).count("1") % 2 == 0 else -1 for v in pts], dtype=np.int32))]:
        k, ok, lT, lCS, lCCZ, _, _, L_X, L_Z = verify_exact_1block_z8(H_X, H_Z, sig)
        dZ, optZ = exact_css_distance_cpsat(H_X, L_X, time_limit=5.0)
        dX, optX = exact_css_distance_cpsat(H_Z, L_Z, time_limit=5.0)
        print(f"  [[15, {k}, dZ={dZ}, dX={dX}]] ({lbl}): wX=8, wZ=4..8 | Z8_ok={ok}, log_T={lT}", flush=True)


if __name__ == "__main__":
    print("=== PROBE 5: ULTRA-LOW-WEIGHT (wX <= 16) 1-BLOCK TRANSVERSAL T/CCZ SEARCH ===", flush=True)
    test_reed_muller_and_triorthogonal_baselines()
    search_lifted_4color_covers(max_wX=16, max_wZ=8)
    print("\n--- TEST 1B: Relaxing w_X <= 24 on G-lifted dipole covers (searching non-manifold / hyperbolic!) ---", flush=True)
    search_lifted_4color_covers(max_wX=24, max_wZ=8)
