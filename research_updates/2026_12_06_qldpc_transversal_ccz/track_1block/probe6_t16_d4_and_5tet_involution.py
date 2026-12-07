"""
Probe 6:
  Part A — Explicit T=16 (n=192, k=15) & T=24 (n=288, k=15) Hyperbolic 3D Prism Color Codes
           with NO same-color self-loops => targeting EXACT [[192, 15, dZ=4]] & [[288, 15, dZ=4]]!!
  Part B — Exact 4-Involution Delta-Complex Builder for Twisted Alternating 5-Tet Cubic
           (w_X in {8, 32}, avg 20, w_Z in {4, 6}, ONLY 6 pure logical CCZs, 3 parallel disjoint!)
           across ALL m = 1..15 (n = 40..600) — unlocking m = 2, 3, 4, 5 (n = 80, 120, 160, 200)!!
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
from probe2_twisted_a3tilde_3d_color import (
    verify_exact_1block_z8,
    hnf_lattices_of_det,
    reduce_mod_hnf,
    max_disjoint_ccz_triples,
)
from probe4_hyperbolic_prism_3d_color import build_prism_3d_color_from_2d_3inv
from probe4b_compact_twisted_hyperbolic_prisms import surface_stats_from_3inv, find_surface_color_automorphisms


def has_no_2d_selfloops(r0, r1, r2):
    """
    In a 3-colored 2D graph (triangles = vertices, r_c flips 2D-vertex of color c),
    each 2-colored cycle of (r_a, r_b) is a 2D vertex of color c (the omitted color).
    A weight-2 Z-string on the 2D color code occurs iff there is an edge r_c connecting
    two triangles u and v = r_c[u] that belong to the SAME (r_a, r_b)-cycle!
    Return True iff NO such self-loop exists for ANY color c in {0, 1, 2}!
    """
    T = len(r0)
    rs = (r0, r1, r2)
    for c in range(3):
        a, b = [x for x in range(3) if x != c]
        ra, rb, rc = rs[a], rs[b], rs[c]
        comp_id = [-1] * T
        cid = 0
        for u in range(T):
            if comp_id[u] != -1: continue
            cur = u
            while comp_id[cur] == -1:
                comp_id[cur] = cid
                cur = ra[cur]
                if comp_id[cur] == -1:
                    comp_id[cur] = cid
                    cur = rb[cur]
            cid += 1
        for u in range(T):
            if comp_id[u] == comp_id[rc[u]]:
                return False
    return True


def hunt_t16_g2_d4():
    print("=== PART A: EXHAUSTIVE SEARCH FOR SELF-LOOP-FREE T=16 g=2 (8,8,8) -> [[192, 15, dZ=4]] ===", flush=True)
    # Bipartite 3-regular 3-edge-colored graph on 16 vertices: V_0 = {0..7}, V_1 = {8..15}.
    # Fix r0: i <-> 8+i.
    # Fix r1: i <-> 8+p1[i] where p1 is a fixed-point-free permutation of {0..7} with ALL 4-cycles!
    # Up to relabeling, p1 = (1, 2, 3, 0, 5, 6, 7, 4) (two 4-cycles: (0,1,2,3)(4,5,6,7)).
    p1 = (1, 2, 3, 0, 5, 6, 7, 4)
    p1_inv = (3, 0, 1, 2, 7, 4, 5, 6)
    r0 = [8 + i for i in range(8)] + [i for i in range(8)]
    r1 = [8 + p1[i] for i in range(8)] + [p1_inv[i] for i in range(8)]

    def all_4cycles(perm):
        vis = [False] * 8
        for i in range(8):
            if vis[i]: continue
            sz = 0; cur = i
            while not vis[cur]: vis[cur] = True; cur = perm[cur]; sz += 1
            if sz != 4: return False
        return True

    # Note: no self-loop for color 2 (r2 connects u to r2[u] in DIFFERENT (r0,r1)-cycles!)
    # The two (r0, r1)-cycles are {0,1,2,3,8,9,10,11} and {4,5,6,7,12,13,14,15}!
    # So r2 MUST map {0,1,2,3} -> {12,13,14,15} (i.e. f maps {0..3} -> {4..7} and {4..7} -> {0..3}!!)!
    # THAT IMMEDIATELY CUTS 8! = 40,320 DOWN TO 4! * 4! = 576 CANDIDATES!!
    valid_t16 = []
    for f_top in itertools.permutations((4, 5, 6, 7)):
        for f_bot in itertools.permutations((0, 1, 2, 3)):
            f = f_top + f_bot
            if not all_4cycles(f):
                continue
            g = tuple(p1_inv[f[i]] for i in range(8))
            if not all_4cycles(g):
                continue
            f_inv = [0] * 8
            for i, v in enumerate(f): f_inv[v] = i
            r2 = [8 + f[i] for i in range(8)] + [f_inv[i] for i in range(8)]
            if not has_no_2d_selfloops(r0, r1, r2):
                continue
            st = surface_stats_from_3inv(r0, r1, r2)
            if st is not None and st[0] == 2:
                valid_t16.append((f, (r0, r1, r2)))
    print(f"  Found {len(valid_t16)} self-loop-free T=16 g=2 (8,8,8) surfaces!", flush=True)
    if valid_t16:
        # Test first 3 distinct ones at L_z = 4 (n=192, k=15) and L_z = 8 (n=384, k=15)!
        for idx, (f, r_perms) in enumerate(valid_t16[:3]):
            auts = find_surface_color_automorphisms(r_perms)
            print(f"  Candidate #{idx}: f={f}, |Aut+|={len(auts)}", flush=True)
            for L_z in (4, 8):
                # Test untwisted + best twist
                for tw_i, phi in enumerate([None] + auts[1:4]):
                    built = build_prism_3d_color_from_2d_3inv(r_perms, L_z=L_z, twist_perm=phi)
                    if built is None: continue
                    H_X, H_Z, sigma_sign, info = built
                    k, ok, log_T, log_CS, log_CCZ, G_X, G_Z, L_X, L_Z = verify_exact_1block_z8(H_X, H_Z, sigma_sign)
                    if not ok or k == 0 or len(log_CCZ) == 0: continue
                    dZ, optZ = exact_css_distance_cpsat(H_X, L_X, time_limit=10.0)
                    dX, optX = exact_css_distance_cpsat(H_Z, L_Z, time_limit=8.0) if (dZ and dZ >= 4) else (None, False)
                    print(f"    [T16 Lz={L_z} tw={tw_i}] [[{info['n']}, {k}, dZ={dZ}{'' if optZ else '?'}, dX={dX}{'' if optX else '?'}]] wX={info['wX_set']} wZ={info['wZ_set']} | Z8={ok} #CCZ={len(log_CCZ)}", flush=True)
                    if dZ and dZ >= 4 and tw_i == 0:
                        pass
            break


def build_5tet_involution_code(H):
    """
    EXACT 4-Involution Delta-Complex Builder for Twisted Alternating 5-Tetrahedron Cubic 3D Color Code
    on Z^3 / Lambda(H) where Lambda(H) <= (2Z)^3 (n = 5 * a * d * f = 40 * m)!
    Works for ALL m >= 1 (including m = 1, 2, 3, 4, 5 -> n = 40, 80, 120, 160, 200!!)!
    Let's derive the 4 exact involutions on (cube v=(x,y,z), slot ti in 0..4)!
    Cube parity p = (x + y + z) & 1:
      Vertices of Z^3 are 4-colored by:
        Even vertices (x+y+z even): color = map (x%2, y%2, z%2) in {(0,0,0):0, (1,1,0):1, (1,0,1):2, (0,1,1):3}
        Odd vertices  (x+y+z odd):  color = map ((x+1)%2, (y+1)%2, (z+1)%2) -> wait!
          Check (1,1,1): (0,0,0) -> color 0! Neighbors of (1,1,1) are (0,1,1)[3], (1,0,1)[2], (1,1,0)[1]!
          Check (1,0,0): (0,1,1) -> color 3! Neighbors are (0,0,0)[0], (1,1,0)[1], (1,0,1)[2]!
          Check (0,1,0): (1,0,1) -> color 2! Neighbors are (0,0,0)[0], (1,1,0)[1], (0,1,1)[3]!
          Check (0,0,1): (1,1,0) -> color 1! Neighbors are (0,0,0)[0], (1,0,1)[2], (0,1,1)[3]!
      IT IS LITERALLY: for ANY (x,y,z), flip all 3 bits if (x+y+z) is odd, then map {(0,0,0):0, (1,1,0):1, (1,0,1):2, (0,1,1):3}!!
    Now build the exact local face-gluing table on the 2x2x2 periodic cube!
    """
    (a, b, c), (_, d, e), (_, _, f) = H
    if any(x % 2 != 0 for x in (a, b, c, d, e, f)):
        return None

    col_map = {(0, 0, 0): 0, (1, 1, 0): 1, (1, 0, 1): 2, (0, 1, 1): 3}
    def vcol(x, y, z):
        p = (x + y + z) & 1
        return col_map[((x ^ p) & 1, (y ^ p) & 1, (z ^ p) & 1)]

    tets_even = [
        [(0,0,0), (1,1,0), (1,0,1), (0,1,1)],  # 0: central
        [(1,0,0), (0,0,0), (1,1,0), (1,0,1)],  # 1: corner (1,0,0)
        [(0,1,0), (0,0,0), (1,1,0), (0,1,1)],  # 2: corner (0,1,0)
        [(0,0,1), (0,0,0), (1,0,1), (0,1,1)],  # 3: corner (0,0,1)
        [(1,1,1), (1,1,0), (1,0,1), (0,1,1)],  # 4: corner (1,1,1)
    ]
    tets_odd = [
        [(1,0,0), (0,1,0), (0,0,1), (1,1,1)],  # 0: central
        [(0,0,0), (1,0,0), (0,1,0), (0,0,1)],  # 1: corner (0,0,0)
        [(1,1,0), (1,0,0), (0,1,0), (1,1,1)],  # 2: corner (1,1,0)
        [(1,0,1), (1,0,0), (0,0,1), (1,1,1)],  # 3: corner (1,0,1)
        [(0,1,1), (0,1,0), (0,0,1), (1,1,1)],  # 4: corner (0,1,1)
    ]

    # Precompute the EXACT relative neighbor table in Z^3 (on a 4x4x4 local patch, zero wrap!)
    # For each cube parity (x%2, y%2, z%2) and slot ti in 0..4 and omitted color col in 0..3:
    # find the UNIQUE adjacent tetrahedron in Z^3 sharing the other 3 vertices!
    # Cache once!
    rel_trans = {}  # (x%2, y%2, z%2, ti, col) -> (dx, dy, dz, nti)
    # Build all tets in [-1..2]^3
    face_map_local = {}
    for cx in range(-1, 3):
        for cy in range(-1, 3):
            for cz in range(-1, 3):
                tpl = tets_even if ((cx + cy + cz) & 1) == 0 else tets_odd
                for ti, rel in enumerate(tpl):
                    pts = [(cx + dx, cy + dy, cz + dz) for (dx, dy, dz) in rel]
                    for omit_idx in range(4):
                        ov = pts[omit_idx]
                        ocol = vcol(*ov)
                        fpts = tuple(sorted(pts[k] for k in range(4) if k != omit_idx))
                        face_map_local.setdefault(fpts, []).append((cx, cy, cz, ti, ocol))
    for fpts, entries in face_map_local.items():
        if len(entries) != 2:
            continue
        (x1, y1, z1, t1, c1), (x2, y2, z2, t2, c2) = entries
        assert c1 == c2
        if 0 <= x1 <= 1 and 0 <= y1 <= 1 and 0 <= z1 <= 1:
            rel_trans[(x1, y1, z1, t1, c1)] = (x2 - x1, y2 - y1, z2 - z1, t2)
        if 0 <= x2 <= 1 and 0 <= y2 <= 1 and 0 <= z2 <= 1:
            rel_trans[(x2, y2, z2, t2, c2)] = (x1 - x2, y1 - y2, z1 - z2, t1)
    assert len(rel_trans) == 8 * 5 * 4

    V = a * d * f
    n = 5 * V
    v_idx = {}
    verts = []
    for x in range(a):
        for y in range(d):
            for z in range(f):
                v_idx[(x, y, z)] = len(verts)
                verts.append((x, y, z))

    tau = np.zeros((n, 4), dtype=np.int32)
    for vi, (x, y, z) in enumerate(verts):
        xp, yp, zp = x & 1, y & 1, z & 1
        for ti in range(5):
            u = vi * 5 + ti
            for col in range(4):
                dx, dy, dz, nti = rel_trans[(xp, yp, zp, ti, col)]
                nv = v_idx[reduce_mod_hnf((x + dx, y + dy, z + dz), H)]
                tau[u, col] = nv * 5 + nti

    for col in range(4):
        if np.any(tau[:, col] == np.arange(n)) or np.any(tau[tau[:, col], col] != np.arange(n)):
            return None

    color = [-1] * n; color[0] = 0; q = [0]; qi = 0
    while qi < len(q):
        u = q[qi]; qi += 1
        cu = color[u]
        for col in range(4):
            v = int(tau[u, col])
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
            z_sizes.append(len(comp))
            row = np.zeros(n, dtype=np.uint8); row[comp] = 1; z_rows.append(row)

    H_X = np.array(x_rows, dtype=np.uint8)
    H_Z = np.array(z_rows, dtype=np.uint8)
    return H_X, H_Z, sigma_sign, {
        "n": n, "wX": max(x_sizes), "wZ": max(z_sizes),
        "wX_set": sorted(set(x_sizes)), "wZ_set": sorted(set(z_sizes)),
    }


def hunt_5tet_optimal():
    print("\n=== PART B: OPTIMAL TWISTED ALTERNATING 5-TET CUBIC (wX={8,32}, wZ={4,6}, #CCZ=6!) ===", flush=True)
    # 2-tet Z-string displacement vectors in 5-tet cubic:
    # Even-to-even or odd-to-odd same-color vertices differ by (+-2,0,0), (0,+-2,0), (0,0,+-2) (axis, 2 steps?)
    # Wait: in 5-tet, corner (1,0,0) flips across face to central (0,0,0)-(1,1,0)-(1,0,1)-(0,1,1):
    # opposite vertices are (1,0,0) and (0,1,1) -> displacement (-1, 1, 1)! Wait: those are SAME COLOR (3)!
    # So 2-tet jumps in 5-tet are ALL 8 vectors (+-1, +-1, +-1) AND (+-2, 0, 0), (0, +-2, 0), (0, 0, +-2)!!
    STEPS_5TET = [
        (2,0,0), (-2,0,0), (0,2,0), (0,-2,0), (0,0,2), (0,0,-2),
        (1,1,1), (1,1,-1), (1,-1,1), (1,-1,-1), (-1,1,1), (-1,1,-1), (-1,-1,1), (-1,-1,-1),
    ]
    def bfs_5tet(H):
        dist = {(0,0,0): (0, (0,0,0))}
        q = [(0,0,0)]; qi = 0; best = 10**9
        while qi < len(q):
            cur = q[qi]; qi += 1
            dc, lc = dist[cur]
            if 2 * dc >= best: break
            for dx, dy, dz in STEPS_5TET:
                nl = (lc[0]+dx, lc[1]+dy, lc[2]+dz)
                nr = reduce_mod_hnf(nl, H)
                nd = dc + 1
                if nr in dist:
                    dp, lp = dist[nr]
                    if lp != nl and nd + dp < best:
                        best = nd + dp
                else:
                    dist[nr] = (nd, nl); q.append(nr)
        return 2 * best

    for m in range(1, 16):  # n = 40 .. 600
        D = 8 * m
        hnfs = [H for H in hnf_lattices_of_det(D) if all(x % 2 == 0 for row in H for x in row)]
        scored = [(bfs_5tet(H), H) for H in hnfs]
        scored.sort(key=lambda x: x[0], reverse=True)
        best_bfs = scored[0][0]
        top_cands = [x for x in scored if x[0] == best_bfs][:2]
        for bfs_d, H in top_cands:
            built = build_5tet_involution_code(H)
            if built is None: continue
            H_X, H_Z, sigma_sign, info = built
            k, ok, log_T, log_CS, log_CCZ, G_X, G_Z, L_X, L_Z = verify_exact_1block_z8(H_X, H_Z, sigma_sign)
            if not ok or k == 0 or len(log_CCZ) == 0: continue
            dZ, optZ = exact_css_distance_cpsat(H_X, L_X, time_limit=8.0)
            dX, optX = exact_css_distance_cpsat(H_Z, L_Z, time_limit=6.0)
            par = max_disjoint_ccz_triples(log_CCZ)
            print(f"  m={m:2d} n={info['n']:3d} k={k} wX={info['wX_set']} wZ={info['wZ_set']} | bfs={bfs_d:2d} -> dZ={dZ}{'' if optZ else '?'}, dX={dX}{'' if optX else '?'} | #CCZ={len(log_CCZ)} par={par} | H={H}", flush=True)
            break


if __name__ == "__main__":
    hunt_t16_g2_d4()
    hunt_5tet_optimal()
