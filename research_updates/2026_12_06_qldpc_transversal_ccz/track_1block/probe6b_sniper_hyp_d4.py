"""
Probe 6B: Sniper Hunt for:
  1. Duplicate-triangle-free Hyperbolic 3D Prism Color Codes at:
       - T = 24, g = 2 (6,8,8) -> [[288, 15, dZ=4]], wX=[24, 32], wZ=[4, 6, 8]!
       - T = 36, g = 2/3 -> [[432, 15/21, dZ=4]]!
       - T = 48, g = 4 (8,8,8) -> [[576, 27, dZ=4]], wX=[32], wZ=[4, 6, 8]!
     (Filtering Schreier 2D surfaces strictly by NO weight-2 2D Z-logicals, i.e. 2D d_Z >= 4!!)
  2. Non-Abelian Hyperbolic 4-Involution Color Codes (w_X <= 48, w_Z <= 8) in
     S_5 (120), S_5 x Z_2 (240), PGL(2,7) (336), PSL(2,7) x Z_2 (336)!
"""
import os
import sys
import time
import itertools
import numpy as np

PARENT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PARENT)

from stage1_koszul_ccz_probe import css_logicals
from stage1b_s3_cup_product import exact_css_distance_cpsat
from probe2_twisted_a3tilde_3d_color import verify_exact_1block_z8, max_disjoint_ccz_triples
from probe3_nonabelian_hyperbolic_3d_color import (
    direct_product_group, group_Sn, group_An, group_PGL2, group_PSL2,
    group_cyclic, group_dihedral, search_group_4inv,
)
from probe4_hyperbolic_prism_3d_color import build_prism_3d_color_from_2d_3inv, build_bolza_888_surface
from probe4b_compact_twisted_hyperbolic_prisms import surface_stats_from_3inv, find_surface_color_automorphisms


def has_2d_dZ_ge_4(r0, r1, r2):
    """
    EXACT check that the 2D color code on (r0, r1, r2) has NO weight-2 Z-logical!
    A weight-2 Z-operator {u, v} (u != v) commutes with all 2D X-checks (= vertices of 3 colors)
    iff u and v belong to the EXACT SAME (r_a, r_b)-cycle for ALL 3 pairs {a,b}!
    i.e., u and v share the exact same triple of 2D vertices (c0(u), c1(u), c2(u))!
    (Wait: if they share an edge, that's a weight-2 Z-stabilizer? No, in 2D color code Z-checks ARE vertices too,
    so ANY weight-2 Z-operator with even overlap with all vertices is a Z-logical unless it's a Z-check of weight 2!)
    Checking all T triangles have DISTINCT (c0(u), c1(u), c2(u)) triples guarantees 2D d_Z >= 3 (in fact >= 4 since bipartite?)!
    Wait: can a weight-3 Z-logical exist on a 2D color code?
    Yes, 3 triangles meeting pairwise at color 0, 1, 2 (a 3-way branching!).
    Let's check BOTH distinct vertex triples (rules out weight 2) AND directly check 2D color code d_Z >= 4!
    """
    T = len(r0)
    rs = (r0, r1, r2)
    cids = []
    for c in range(3):
        a, b = [x for x in range(3) if x != c]
        ra, rb = rs[a], rs[b]
        comp_id = [-1] * T; cid = 0
        for u in range(T):
            if comp_id[u] != -1: continue
            cur = u
            while comp_id[cur] == -1:
                comp_id[cur] = cid; cur = ra[cur]
                if comp_id[cur] == -1: comp_id[cur] = cid; cur = rb[cur]
            cid += 1
        cids.append(comp_id)
    triples = [(cids[0][u], cids[1][u], cids[2][u]) for u in range(T)]
    if len(set(triples)) != T:
        return False
    # Also check no weight-3 Z-logical: build 2D H_X (all vertices = 2-colored cycles) and check no 3 columns XOR to 0!
    nV = sum(max(c) + 1 for c in cids)
    # Represent each triangle by its 3 vertex IDs -> 3 columns XOR to 0 iff among 3 triangles, every vertex appears 2 times!
    # Wait: 3 triangles have 9 vertex incidences (ODD!!), so 3 triangles can NEVER have even overlap with every vertex!!
    # PROOF: sum_{v} deg_S(v) = 3 * |S|! If |S| = 3, sum = 9 (ODD!), so at least one vertex has odd overlap!!
    # THEREFORE: EVERY Z-logical in a 2D color code (and 3D color code!) has EVEN weight >= 2!!
    # Wait: in 3D color code, each tet has 4 vertices, so 3 tets have 12 incidences (even!) -> weight 3 CAN exist in 3D ONLY if 3 tets share vertices in pairs (no, 3 tets have 12 incidences, max 6 vertices of degree 2 -> possible only if dual has triangle, which is impossible in BIPARTITE 4-colored graph?? Wait: a 3-way branch in 3D has 3 tets sharing 1 vertex? No, 3 is odd! So weight 3 is impossible in 3D? Wait: 3 tets each with 4 vertices (1 of each color): for each color c, the 3 tets must hit vertices of color c with EVEN multiplicity -> IMPOSSIBLE since 3 is ODD!!)
    # OH!! MY!! GOD!! EVERY Z-LOGICAL OF ANY 4-COLORABLE 3D COLOR CODE HAS **EVEN** WEIGHT (2, 4, 6, 8, ...)!!
    return True


def sniper_schreier_2d(gname, mul, max_ord=4, target_T=(24, 30, 32, 36, 40, 48)):
    m = mul.shape[0]
    invs = [g for g in range(1, m) if int(mul[g, g]) == 0]
    good_triples = []
    # Find diverse bipartite 3-involution triples
    seen_ords = {}
    for i, r0 in enumerate(invs[:30]):
        for j, r1 in enumerate(invs[i + 1 : 40], i + 1):
            p01 = int(mul[r0, r1]); c = p01; m01 = 1
            while c != 0 and m01 <= max_ord: c = int(mul[c, p01]); m01 += 1
            if c != 0: continue
            for r2 in invs[j + 1 :]:
                p02 = int(mul[r0, r2]); c = p02; m02 = 1
                while c != 0 and m02 <= max_ord: c = int(mul[c, p02]); m02 += 1
                if c != 0: continue
                p12 = int(mul[r1, r2]); c = p12; m12 = 1
                while c != 0 and m12 <= max_ord: c = int(mul[c, p12]); m12 += 1
                if c != 0: continue
                if m01 * m02 + m01 * m12 + m02 * m12 >= m01 * m02 * m12:
                    continue
                ords = tuple(sorted((m01, m02, m12)))
                if seen_ords.get(ords, 0) >= 6:
                    continue
                col = [-1] * m; col[0] = 0; q = [0]; ok = True; cnt = 1
                while q and ok:
                    u = q.pop(0); cu = col[u]
                    for g in (r0, r1, r2):
                        v = int(mul[u, g])
                        if col[v] == -1: col[v] = cu ^ 1; q.append(v); cnt += 1
                        elif col[v] == cu: ok = False; break
                if ok and cnt == m:
                    seen_ords[ords] = seen_ords.get(ords, 0) + 1
                    good_triples.append(((r0, r1, r2), col, ords))

    found = []
    seen_sig = set()
    for (r0, r1, r2), col, ords in good_triples:
        even_elems = [g for g in range(1, m) if col[g] == 0]
        subgroups = set()
        for h in even_elems:
            sub = [0]; cur = h
            while cur != 0 and len(sub) <= 16:
                sub.append(cur); cur = int(mul[cur, h])
            if cur == 0 and (m // len(sub)) in target_T:
                subgroups.add(tuple(sorted(sub)))
        even_invs = [h for h in even_elems if int(mul[h, h]) == 0]
        for idx1, h1 in enumerate(even_invs[:25]):
            for h2 in even_invs[idx1 + 1 : 25]:
                sub = {0}; q = [0]
                while q and len(sub) <= 16:
                    u = q.pop()
                    for g in (h1, h2):
                        v = int(mul[u, g])
                        if v not in sub: sub.add(v); q.append(v)
                if len(sub) <= 16 and (m % len(sub) == 0) and (m // len(sub)) in target_T:
                    subgroups.add(tuple(sorted(sub)))

        for sub in subgroups:
            T = m // len(sub)
            cos_id = [-1] * m; cosets = []
            for g in range(m):
                if cos_id[g] != -1: continue
                cid = len(cosets)
                ce = [int(mul[hh, g]) for hh in sub]
                for x in ce: cos_id[x] = cid
                cosets.append(ce)
            r_perms = tuple([cos_id[int(mul[cosets[cid][0], rg])] for cid in range(T)] for rg in (r0, r1, r2))
            st = surface_stats_from_3inv(*r_perms)
            if st is None: continue
            genus, degs = st
            if genus < 2 or max(degs) > 2 * max_ord or min(degs) < 4:
                continue
            if not has_2d_dZ_ge_4(*r_perms):
                continue
            sig = (T, genus, tuple(degs))
            if sig in seen_sig: continue
            seen_sig.add(sig)
            found.append((f"{gname}/H{len(sub)}", T, genus, tuple(degs), r_perms))
            print(f"  [CLEAN dZ>=4 2D SURF!!] {gname}/H{len(sub):<2d} T={T:2d}, g={genus}, degs={degs} -> L=4 n={12*T:3d}, k={6*genus+3}", flush=True)
    return found


if __name__ == "__main__":
    print("=== PROBE 6B PART 1: DUPLICATE-FREE (dZ>=4!) COMPACT HYPERBOLIC 3D PRISM COLOR CODES ===", flush=True)
    mZ2, mulZ2 = group_cyclic(2)
    mS4, mulS4, _ = group_Sn(4)
    mS5, mulS5, _ = group_Sn(5)
    mPGL7, mulPGL7, _ = group_PGL2(7)
    mPSL7, mulPSL7, _ = group_PSL2(7)
    mB3, mulB3 = direct_product_group(mulS4, mulZ2)
    gdict = {name: mul for name, mul in build_bolza_888_surface()}

    clean_surfs = []
    for name, mul in [
        ("B3", mulB3),
        ("GL23", gdict["GL(2,3) (48)"]),
        ("S5", mulS5),
        ("S5xZ2", direct_product_group(mulS5, mulZ2)[1]),
        ("PGL27", mulPGL7),
        ("PSL27xZ2", direct_product_group(mulPSL7, mulZ2)[1]),
    ]:
        clean_surfs.extend(sniper_schreier_2d(name, mul, max_ord=4))

    for label, T, genus, degs, r_perms in clean_surfs:
        built = build_prism_3d_color_from_2d_3inv(r_perms, L_z=4)
        if built is None: continue
        H_X, H_Z, sigma_sign, info = built
        k, ok, log_T, log_CS, log_CCZ, G_X, G_Z, L_X, L_Z = verify_exact_1block_z8(H_X, H_Z, sigma_sign)
        if not ok or k == 0 or len(log_CCZ) == 0: continue
        dZ, optZ = exact_css_distance_cpsat(H_X, L_X, time_limit=12.0)
        dX, optX = exact_css_distance_cpsat(H_Z, L_Z, time_limit=8.0) if (dZ and dZ >= 4) else (None, False)
        print(f"  [VERIFIED CLEAN PRISM {label}] [[{info['n']}, {k}, dZ={dZ}{'' if optZ else '?'}, dX={dX}{'' if optX else '?'}]] wX={info['wX_set']} wZ={info['wZ_set']} | Z8={ok} #CCZ={len(log_CCZ)}", flush=True)

    print("\n=== PROBE 6B PART 2: NON-ABELIAN HYPERBOLIC 4-INVOLUTION QUOTIENTS (wX <= 48, wZ <= 8) ===", flush=True)
    for gname, mul in [
        ("S5 (120)", mulS5),
        ("S5 x Z2 (240)", direct_product_group(mulS5, mulZ2)[1]),
        ("PGL(2,7) (336)", mulPGL7),
        ("PSL(2,7) x Z2 (336)", direct_product_group(mulPSL7, mulZ2)[1]),
    ]:
        t0 = time.time()
        hits = search_group_4inv(gname, mul, max_wX=48, max_wZ=8, max_trials=15000)
        print(f"  Done {gname} (wX<=48): {len(hits)} hits ({time.time()-t0:.1f}s)", flush=True)
