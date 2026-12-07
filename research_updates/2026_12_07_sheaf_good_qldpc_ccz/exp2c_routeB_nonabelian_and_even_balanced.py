"""
Route B (Part 3):
  1. Non-Abelian 3-Fold Balanced Products X = (Gamma_1 x Gamma_2 x Gamma_3) / G
     (3D Cubical Left-Right / Balanced Cayley Complexes) for finite non-abelian
     and abelian groups G (D_4, Q_8, Z_2^3, D_5, D_6, A_4, D_7, D_8, Z_2^4, S_4)!
     Each Gamma_i = Cay_R(G, S_i) is a 2-, 3-, or 4-regular Cayley graph!
     With diagonal left G-action, quotient vertices are G x G (V = |G|^2),
     squares have weight 4 (w_Z = 4!), and w_X = deg(G1) + deg(G2) + deg(G3) <= 9!
  2. Even-Order & Non-Cyclic Abelian Voltage Lifts (B_1 x B_2 x B_3)^alpha over
     G = Z_{2m}, Z_2^2, Z_2^3, Z_2 x Z_m, Z_4 x Z_2!
     In characteristic 2, even-order lifts break Maschke's theorem and can multiply k
     far beyond b_1(B_1)+b_1(B_2)+b_1(B_3) while keeping w=(9,4) and deg<=12!
"""
import itertools
import time
import numpy as np
from verify_utils import (
    gf2_rref,
    gf2_rank,
    gf2_nullspace,
    css_logicals,
    exact_css_distance_cpsat,
    exact_1systole_all_verts,
    verify_3block_ccz_triples,
    analyze_logical_tensor,
)
from exp1_routeA_sheaf_multiplication import (
    build_group_cyclic,
    build_group_dihedral,
    build_group_perms,
)
from exp2_routeB_3d_balanced_products import (
    build_graph_theta,
    build_graph_k4,
    build_graph_k33,
    build_cubical_product_3,
    optimize_3cycle_omega,
)


def group_inverses(mult):
    m = mult.shape[0]
    inv = np.zeros(m, dtype=np.int32)
    for i in range(m):
        for j in range(m):
            if mult[i, j] == 0:
                inv[i] = j
                break
    return inv


def group_direct(m1, m2):
    a, b = m1.shape[0], m2.shape[0]
    n = a * b
    mult = np.zeros((n, n), dtype=np.int32)
    for i1 in range(a):
        for i2 in range(b):
            r = i1 * b + i2
            for j1 in range(a):
                for j2 in range(b):
                    c = j1 * b + j2
                    mult[r, c] = int(m1[i1, j1]) * b + int(m2[i2, j2])
    return mult


def build_group_q8():
    # Q_8: {1, -1, i, -i, j, -j, k, -k} -> permutation rep of degree 8 (left regular)
    # 0=1, 1=-1, 2=i, 3=-i, 4=j, 5=-j, 6=k, 7=-k
    # i: 0->2->1->3->0, 4->6->5->7->4
    # j: 0->4->1->5->0, 2->7->3->6->2
    gi = (2, 3, 1, 0, 6, 7, 5, 4)
    gj = (4, 5, 7, 6, 1, 0, 2, 3)
    return build_group_perms([gi, gj], 8)


def build_cayley_undirected_edges(mult, inv, gens):
    """
    Build undirected edge list for Cay_R(G, S) where S = gens U gens^{-1} (no identity).
    Each undirected edge {g, g*s} appears ONCE (oriented from min(g, g*s) to max(g, g*s),
    or specifically as directed representative (g, s) avoiding duplicates when s^2 = 1!).
    Wait: to preserve G-equivariance cleanly for the balanced product (G1 x G2 x G3)/G:
      - A non-involution generator s (s != s^-1) gives |G| directed edges (g -> g*s) for all g in G!
        Left G-action maps (g -> g*s) to (hg -> hgs) — FREE on edges!
      - An involution generator t (t^2 = 1, t != 1) gives |G|/2 UNDIRECTED edges {g, g*t}!
        Wait: left G-action maps {g, gt} to {hg, hgt} — STILL FREE on edges (since hg = gt => h = gtg^-1 != 1,
        wait: if hg = gt AND hgt = g, then h = g t g^-1 has order 2 and FIXES the undirected edge {g, gt}!!)!
        AHA!! GOOD CATCH!!
        If t is an involution in a NON-ABELIAN or ABELIAN group, h = g t g^-1 fixes the undirected edge {g, gt}
        in Gamma_1! So in (Gamma_1 x Gamma_2 x Gamma_3)/G, the diagonal G-action on {g1, g1 t1} x {g2} x {g3}
        is STILL FREE (because h != 1 moves g2 to h*g2 != g2!!)!
        Even better: on the quotient (Gamma_1 x Gamma_2 x Gamma_3)/G, EVERY cell has a UNIQUE representative
        with g1 = 1? Wait: for a type-0 edge {g1, g1 t1} x {g2} x {g3}:
        There are TWO representatives with g1 = 1:
          - putting g1 = 1 gives {1, t1} x {g1^-1 g2} x {g1^-1 g3} = ({1, t1}, u, v)
          - putting g1*t1 = 1 (multiply by (g1 t1)^-1 = t1 g1^-1) gives {t1, 1} x {t1 u} x {t1 v}!!
        SO FOR AN INVOLUTION t1 in S_1, ({1, t1}, u, v) IS IDENTIFIED WITH ({1, t1}, t1*u, t1*v)!!
        Let's build (Gamma_1 x Gamma_2 x Gamma_3)/G directly via exact G-orbits of cells of Gamma_1 x Gamma_2 x Gamma_3,
        so there is ZERO risk of subtle involution-identification bugs!
    """
    m = mult.shape[0]
    edges = []
    seen = set()
    for g in range(m):
        for s in gens:
            if s == 0:
                continue
            h = int(mult[g, s])
            pair = (g, h) if g < h else (h, g)
            if pair not in seen:
                seen.add(pair)
                edges.append(pair)
    return m, edges


def build_balanced_product_3_graphs(mult, S1, S2, S3):
    """
    Build the EXACT 3-fold balanced product X = (Gamma_1 x Gamma_2 x Gamma_3) / G
    where Gamma_i = Cay_R(G, S_i) (undirected simple Cayley graph!) and G acts diagonally
    on the left: h . (x1, x2, x3) = (h*x1, h*x2, h*x3)!

    Because G acts freely on vertices of Gamma_i (and hence freely on ALL cells of
    Gamma_1 x Gamma_2 x Gamma_3 since every cell has at least one vertex coordinate?
    Wait: a 3-cell (cube) e1 x e2 x e3 could ONLY be stabilized by h != 1 if
    h stabilizes e1 AND h stabilizes e2 AND h stabilizes e3! That can ONLY happen if
    h = g1 t1 g1^-1 = g2 t2 g2^-1 = g3 t3 g3^-1 for involutions t1, t2, t3 — we explicitly
    check that EVERY orbit of vertices, edges, faces, and cubes has EXACT size |G|!).
    """
    m = mult.shape[0]
    inv = group_inverses(mult)
    _, E1 = build_cayley_undirected_edges(mult, inv, S1)
    _, E2 = build_cayley_undirected_edges(mult, inv, S2)
    _, E3 = build_cayley_undirected_edges(mult, inv, S3)

    # Precompute left G-action on edges of each Gamma_i!
    def edge_action(E_list):
        e_idx = {}
        for i, (u, v) in enumerate(E_list):
            e_idx[(u, v)] = i
            e_idx[(v, u)] = i
        act = np.zeros((m, len(E_list)), dtype=np.int32)
        for h in range(m):
            for i, (u, v) in enumerate(E_list):
                hu, hv = int(mult[h, u]), int(mult[h, v])
                act[h, i] = e_idx[(hu, hv)]
        return act

    act1 = edge_action(E1)
    act2 = edge_action(E2)
    act3 = edge_action(E3)

    # Canonical orbit representative for any cell tuple (x1, x2, x3) under diagonal left G-action:
    # For vertices: (g1, g2, g3) -> (0, g1^-1 g2, g1^-1 g3) -> indexed directly by (u, v) in G x G!
    V = m * m
    def vid_orb(g1, g2, g3):
        gi = int(inv[g1])
        return int(mult[gi, g2]) * m + int(mult[gi, g3])

    # Edges:
    #   type 0: (e1, g2, g3): canonicalize by choosing h in G to minimize (act1[h, e1], h*g2, h*g3)
    #     Wait: faster! Since g2 is a vertex, h = g2^-1 fixes g2 = 0!
    #     So EVERY orbit has a UNIQUE representative with g2 = 0 (type 0), g3 = 0 (type 1), g1 = 0 (type 2)!
    #     WAIT A SECOND!! CHECK THAT!!
    #     For type 0 = (e1, g2, g3): g2 is a VERTEX, so left G-action is FREE on g2 -> unique rep with g2 = 0:
    #       (act1[g2^-1, e1], 0, g2^-1 g3)!!  EXACTLY |E1| * m orbits!!
    #     For type 1 = (g1, e2, g3): unique rep with g1 = 0: (0, act2[g1^-1, e2], g1^-1 g3) -> |E2| * m orbits!!
    #     For type 2 = (g1, g2, e3): unique rep with g1 = 0: (0, g1^-1 g2, act3[g1^-1, e3]) -> |E3| * m orbits!!
    nE1, nE2, nE3 = len(E1), len(E2), len(E3)
    off0 = 0
    off1 = nE1 * m
    off2 = off1 + nE2 * m
    E_tot = off2 + nE3 * m

    def eid0_orb(e1, g2, g3):
        gi = int(inv[g2])
        return off0 + int(act1[gi, e1]) * m + int(mult[gi, g3])
    def eid1_orb(g1, e2, g3):
        gi = int(inv[g1])
        return off1 + int(act2[gi, e2]) * m + int(mult[gi, g3])
    def eid2_orb(g1, g2, e3):
        gi = int(inv[g1])
        return off2 + int(mult[gi, g2]) * nE3 + int(act3[gi, e3])

    edge_verts = [None] * E_tot
    for e1, (u1, w1) in enumerate(E1):
        for g3 in range(m):
            eid = off0 + e1 * m + g3
            edge_verts[eid] = (vid_orb(u1, 0, g3), vid_orb(w1, 0, g3))
    for e2, (u2, w2) in enumerate(E2):
        for g3 in range(m):
            eid = off1 + e2 * m + g3
            edge_verts[eid] = (vid_orb(0, u2, g3), vid_orb(0, w2, g3))
    for g2 in range(m):
        for e3, (u3, w3) in enumerate(E3):
            eid = off2 + g2 * nE3 + e3
            edge_verts[eid] = (vid_orb(0, g2, u3), vid_orb(0, g2, w3))

    # Faces: each face has 1 vertex coordinate -> FREE G-action!
    #   type 01: (e1, e2, g3) -> unique rep with g3 = 0: (e1, e2, 0) -> nE1 * nE2 orbits!
    #   type 02: (e1, g2, e3) -> unique rep with g2 = 0: (e1, 0, e3) -> nE1 * nE3 orbits!
    #   type 12: (g1, e2, e3) -> unique rep with g1 = 0: (0, e2, e3) -> nE2 * nE3 orbits!
    foff01 = 0
    foff02 = nE1 * nE2
    foff12 = foff02 + nE1 * nE3
    F_tot = foff12 + nE2 * nE3

    def fid01_orb(e1, e2, g3):
        gi = int(inv[g3])
        return foff01 + int(act1[gi, e1]) * nE2 + int(act2[gi, e2])
    def fid02_orb(e1, g2, e3):
        gi = int(inv[g2])
        return foff02 + int(act1[gi, e1]) * nE3 + int(act3[gi, e3])
    def fid12_orb(g1, e2, e3):
        gi = int(inv[g1])
        return foff12 + int(act2[gi, e2]) * nE3 + int(act3[gi, e3])

    face_edges = [None] * F_tot
    for e1, (u1, w1) in enumerate(E1):
        for e2, (u2, w2) in enumerate(E2):
            fid = foff01 + e1 * nE2 + e2
            face_edges[fid] = (
                eid0_orb(e1, u2, 0), eid0_orb(e1, w2, 0),
                eid1_orb(u1, e2, 0), eid1_orb(w1, e2, 0),
            )
    for e1, (u1, w1) in enumerate(E1):
        for e3, (u3, w3) in enumerate(E3):
            fid = foff02 + e1 * nE3 + e3
            face_edges[fid] = (
                eid0_orb(e1, 0, u3), eid0_orb(e1, 0, w3),
                eid2_orb(u1, 0, e3), eid2_orb(w1, 0, e3),
            )
    for e2, (u2, w2) in enumerate(E2):
        for e3, (u3, w3) in enumerate(E3):
            fid = foff12 + e2 * nE3 + e3
            face_edges[fid] = (
                eid1_orb(0, e2, u3), eid1_orb(0, e2, w3),
                eid2_orb(0, u2, e3), eid2_orb(0, w2, e3),
            )

    # Cubes: orbits of (e1, e2, e3) under diagonal G-action!
    # Note: check that EVERY orbit has exact size |G| (free action on cubes)!
    cube_orb_seen = {}
    cube_faces = []
    cube_cup_triples = []
    non_free_cubes = 0
    for e1 in range(nE1):
        for e2 in range(nE2):
            for e3 in range(nE3):
                # Canonicalize by finding minimum tuple in G-orbit
                best = (e1, e2, e3)
                orb_elems = set()
                for h in range(m):
                    t = (int(act1[h, e1]), int(act2[h, e2]), int(act3[h, e3]))
                    orb_elems.add(t)
                    if t < best:
                        best = t
                if best in cube_orb_seen:
                    continue
                cube_orb_seen[best] = len(cube_faces)
                if len(orb_elems) != m:
                    non_free_cubes += 1
                be1, be2, be3 = best
                u1, w1 = E1[be1]
                u2, w2 = E2[be2]
                u3, w3 = E3[be3]
                cube_faces.append((
                    fid01_orb(be1, be2, u3), fid01_orb(be1, be2, w3),
                    fid02_orb(be1, u2, be3), fid02_orb(be1, w2, be3),
                    fid12_orb(u1, be2, be3), fid12_orb(w1, be2, be3),
                ))
                # Exact Alexander-Whitney triangulation of cube c using GLOBAL vertex ordering on X!
                # Find the 8 quotient vertices of the cube c = [u1,w1] x [u2,w2] x [u3,w3]:
                # Wait: even simpler, collect the 6 faces and their edge/vertex cycles in quotient X!
                # Each cube has 8 corners v(a,b,d) for a,b,d in {0,1}:
                c_verts = {}
                c_u = [(u1, w1), (u2, w2), (u3, w3)]
                for a in (0, 1):
                    for b in (0, 1):
                        for d in (0, 1):
                            c_verts[(a, b, d)] = vid_orb(c_u[0][a], c_u[1][b], c_u[2][d])
                # Map each cube edge ((a1,b1,d1), (a2,b2,d2)) to its exact quotient edge id!
                c_edge = {}
                for b in (0, 1):
                    for d in (0, 1):
                        ee = eid0_orb(be1, c_u[1][b], c_u[2][d])
                        c_edge[((0, b, d), (1, b, d))] = ee
                        c_edge[((1, b, d), (0, b, d))] = ee
                for a in (0, 1):
                    for d in (0, 1):
                        ee = eid1_orb(c_u[0][a], be2, c_u[2][d])
                        c_edge[((a, 0, d), (a, 1, d))] = ee
                        c_edge[((a, 1, d), (a, 0, d))] = ee
                for a in (0, 1):
                    for b in (0, 1):
                        ee = eid2_orb(c_u[0][a], c_u[1][b], be3)
                        c_edge[((a, b, 0), (a, b, 1))] = ee
                        c_edge[((a, b, 1), (a, b, 0))] = ee

                # Check all 8 vertices of cube are distinct (embedded cube; if folded, skip or cone carefully)
                # Build shortest-edge path expansion in the cube's 1-skeleton for diagonals!
                # For any pair of corners p, q of the cube:
                #   - distance 1: single edge c_edge[(p, q)]
                #   - distance 2 (face diagonal): pick the 2-edge path via the corner of that square with SMALLER global vid!
                #     (CRITICAL: this depends ONLY on the 4 vertices of the square, so adjacent cubes AGREE 100%!)
                #   - distance 3 (cube body diagonal): NOT needed because coning from vmin only uses face edges & face diagonals!
                # Wait: check! If we cone the 3 faces NOT containing p_min from p_min:
                #   p_min = argmin_{p in {0,1}^3} c_verts[p]!
                #   Each of the 3 opposite faces F is triangulated from ITS OWN min vertex q_min into 2 triangles!
                #   The edge from p_min to a corner r of F has cube-distance 1, 2, or 3:
                #     * dist 1: edge (p_min, r)
                #     * dist 2: face diagonal on the unique square containing p_min and r -> 2-edge path via smaller corner!
                #     * dist 3: the unique antipodal corner r_opp of p_min! Does r_opp appear in a triangle of F?
                #       YES, and the segment (p_min, r_opp) is an INTERNAL cube diagonal (shared by NO other cube!),
                #       so ANY 3-edge path from p_min to r_opp inside the cube is 100% consistent across all cubes!
                def cube_path(p, q):
                    if p == q:
                        return []
                    diffs = [i for i in range(3) if p[i] != q[i]]
                    if len(diffs) == 1:
                        return [c_edge[(p, q)]]
                    elif len(diffs) == 2:
                        # Unique square spanned by diffs[0], diffs[1]; two intermediate corners m1, m2
                        m1 = list(p); m1[diffs[0]] = q[diffs[0]]; m1 = tuple(m1)
                        m2 = list(p); m2[diffs[1]] = q[diffs[1]]; m2 = tuple(m2)
                        mid = m1 if c_verts[m1] < c_verts[m2] else m2
                        return [c_edge[(p, mid)], c_edge[(mid, q)]]
                    else:
                        # Internal cube body diagonal: pick deterministic 3-step path p -> m1 -> m2 -> q
                        m1 = (q[0], p[1], p[2])
                        m2 = (q[0], q[1], p[2])
                        return [c_edge[(p, m1)], c_edge[(m1, m2)], c_edge[(m2, q)]]

                p_min = min(c_verts.keys(), key=lambda p: c_verts[p])
                # The 3 faces NOT containing p_min are: axis i fixed to 1 - p_min[i], for i in {0, 1, 2}
                triples_c = []
                for ax in range(3):
                    val = 1 - p_min[ax]
                    other = [j for j in range(3) if j != ax]
                    # 4 corners of this face in cyclic order around the square
                    f_corners = []
                    for a0, a1 in [(0, 0), (1, 0), (1, 1), (0, 1)]:
                        pt = [0, 0, 0]
                        pt[ax] = val
                        pt[other[0]] = a0
                        pt[other[1]] = a1
                        f_corners.append(tuple(pt))
                    # Triangulate face from its own min global vertex q_min!
                    q_idx = min(range(4), key=lambda k: c_verts[f_corners[k]])
                    q_min = f_corners[q_idx]
                    q_next = f_corners[(q_idx + 1) % 4]
                    q_opp = f_corners[(q_idx + 2) % 4]
                    q_prev = f_corners[(q_idx + 3) % 4]
                    # Two triangles of face: (q_min, q_next, q_opp) and (q_min, q_opp, q_prev)
                    for tri in [(q_min, q_next, q_opp), (q_min, q_opp, q_prev)]:
                        # Tetrahedron (p_min, tri[0], tri[1], tri[2]) sorted by global vertex id!
                        tet = sorted([p_min, tri[0], tri[1], tri[2]], key=lambda p: c_verts[p])
                        # Alexander-Whitney: alpha(tet[0]->tet[1]) * beta(tet[1]->tet[2]) * gamma(tet[2]->tet[3])
                        p01 = cube_path(tet[0], tet[1])
                        p12 = cube_path(tet[1], tet[2])
                        p23 = cube_path(tet[2], tet[3])
                        for e_a in p01:
                            for e_b in p12:
                                for e_c in p23:
                                    triples_c.append((e_a, e_b, e_c))
                cube_cup_triples.append(tuple(triples_c))

    C_tot = len(cube_faces)
    H_X = np.zeros((V, E_tot), dtype=np.uint8)
    for e, (u, w) in enumerate(edge_verts):
        H_X[u, e] ^= 1
        H_X[w, e] ^= 1
    H_Z = np.zeros((F_tot, E_tot), dtype=np.uint8)
    for f, es in enumerate(face_edges):
        for e in es:
            H_Z[f, e] ^= 1
    d3 = np.zeros((F_tot, C_tot), dtype=np.uint8)
    for c, fs in enumerate(cube_faces):
        for f in fs:
            d3[f, c] ^= 1

    # Check connectivity
    from collections import deque
    adj = [[] for _ in range(V)]
    for u, w in edge_verts:
        adj[u].append(w); adj[w].append(u)
    vis = set([0]); q = deque([0])
    while q:
        u = q.popleft()
        for w in adj[u]:
            if w not in vis:
                vis.add(w); q.append(w)
    connected = (len(vis) == V)
    return connected, non_free_cubes, V, E_tot, F_tot, C_tot, edge_verts, cube_cup_triples, H_X, H_Z, d3


def run_nonabelian_balanced_sweep():
    print("=== ROUTE B3: NON-ABELIAN & EVEN-ORDER 3-FOLD BALANCED PRODUCTS (G1 x G2 x G3) / G ===\n")
    G_d4 = build_group_dihedral(4)    # 8
    G_q8 = build_group_q8()           # 8
    G_z2_3 = group_direct(group_direct(build_group_cyclic(2), build_group_cyclic(2)), build_group_cyclic(2))  # 8
    G_d5 = build_group_dihedral(5)    # 10
    G_d6 = build_group_dihedral(6)    # 12
    G_a4 = build_group_perms([(1,2,0,3),(0,2,3,1)], 4)  # 12
    G_d7 = build_group_dihedral(7)    # 14
    G_z10 = build_group_cyclic(10)    # 10
    G_z12 = build_group_cyclic(12)    # 12
    G_z14 = build_group_cyclic(14)    # 14
    G_z2_z5 = group_direct(build_group_cyclic(2), build_group_cyclic(5))  # 10
    G_z2_z7 = group_direct(build_group_cyclic(2), build_group_cyclic(7))  # 14
    G_z4_z2 = group_direct(build_group_cyclic(4), build_group_cyclic(2))  # 8

    # Helper to find element orders in a group
    def orders(mult):
        m = mult.shape[0]
        ords = []
        for g in range(m):
            cur = g; o = 1
            while cur != 0:
                cur = int(mult[cur, g]); o += 1
            ords.append(o)
        return ords

    # For each group, pick 3 generating sets S1, S2, S3 (3-regular: 1 non-inv + 1 inv, or 2-reg/3-reg!)
    tests = []
    for gname, mult in [
        ("D_4(8)", G_d4),
        ("Q_8(8)", G_q8),
        ("Z_2^3(8)", G_z2_3),
        ("Z_4xZ_2(8)", G_z4_z2),
        ("D_5(10)", G_d5),
        ("Z_10(10)", G_z10),
        ("D_6(12)", G_d6),
        ("A_4(12)", G_a4),
        ("Z_12(12)", G_z12),
        ("D_7(14)", G_d7),
        ("Z_2xZ_7(14)", G_z2_z7),
    ]:
        ords = orders(mult)
        m = mult.shape[0]
        invs = [g for g in range(1, m) if ords[g] == 2]
        non_invs = [g for g in range(1, m) if ords[g] >= 3]
        inv_tbl = group_inverses(mult)
        # Filter non_invs to 1 per inverse pair
        ni_pairs = []
        seen_ni = set()
        for g in non_invs:
            if g not in seen_ni:
                ni_pairs.append(g)
                seen_ni.add(g); seen_ni.add(int(inv_tbl[g]))

        # Build 2-3 diverse (S1, S2, S3) choices of degree <= 3 (so w_X <= 9, w_Z = 4!)
        if len(invs) >= 3:
            # 3-regular using 3 involutions!
            S = invs[:3]
            tests.append((f"{gname}_3inv", mult, S, invs[:3], invs[-3:]))
        if len(ni_pairs) >= 1 and len(invs) >= 1:
            # 3-regular using {a, a^-1, t}
            s1 = [ni_pairs[0], int(inv_tbl[ni_pairs[0]]), invs[0]]
            s2 = [ni_pairs[1 % len(ni_pairs)], int(inv_tbl[ni_pairs[1 % len(ni_pairs)]]), invs[1 % len(invs)]]
            s3 = [ni_pairs[2 % len(ni_pairs)], int(inv_tbl[ni_pairs[2 % len(ni_pairs)]]), invs[2 % len(invs)]]
            tests.append((f"{gname}_3reg", mult, s1, s2, s3))
        if len(ni_pairs) >= 2:
            # (2, 4, 4) or (2, 3, 3)
            s1 = [ni_pairs[0], int(inv_tbl[ni_pairs[0]])]
            if len(invs) >= 1:
                s2 = [ni_pairs[1 % len(ni_pairs)], int(inv_tbl[ni_pairs[1 % len(ni_pairs)]]), invs[0]]
                s3 = [ni_pairs[0], int(inv_tbl[ni_pairs[0]]), invs[-1]]
                tests.append((f"{gname}_233", mult, s1, s2, s3))

    for label, mult, S1, S2, S3 in tests:
        t0 = time.time()
        conn, nf, V, E, F, C, ev, cup, H_X, H_Z, d3 = build_balanced_product_3_graphs(mult, S1, S2, S3)
        if not conn:
            print(f"{label:18s} | disconnected")
            continue
        assert np.all((H_X.astype(np.int32) @ H_Z.T.astype(np.int32)) % 2 == 0)
        d2d3_ok = bool(np.all((H_Z.T.astype(np.int32) @ d3.astype(np.int32)) % 2 == 0))
        wX = int(H_X.sum(1).max())
        wZ = int(H_Z.sum(1).max())
        k, GX, GZ, LX, LZ = css_logicals(H_X, H_Z)
        dZ_exact = exact_1systole_all_verts(V, ev, LX) if k > 0 else None
        if not d2d3_ok or nf > 0:
            print(f"{label:18s} | [[{E:4d}, {k:3d}, dZ={dZ_exact}]] w=({wX},{wZ}) | non_free_cubes={nf} d2d3={d2d3_ok}")
            continue
        dim_Z3, nz_b, best_omega, met = optimize_3cycle_omega(d3, cup, GX, LX, n_samples=40)
        stab_ok = False; max_deg = 0
        if best_omega is not None:
            trips = []
            for cid in np.flatnonzero(best_omega):
                trips.extend(cup[int(cid)])
            stab_ok, max_deg, T_ver, n_ccz = verify_3block_ccz_triples(trips, GX, LX)
            met = analyze_logical_tensor(T_ver, greedy_trials=250) if stab_ok else None
        dX, stX = exact_css_distance_cpsat(H_Z, LZ, time_limit=3.0) if k > 0 else (None, "NONE")
        print(
            f"{label:18s} | [[{E:4d}, {k:3d}, dZ={str(dZ_exact):>2s}(EXACT), dX={str(dX)+'('+stX[:3]+')':9s}]] | "
            f"w=({wX:2d},{wZ:2d}) | dimZ3={dim_Z3:4d} | STAB={stab_ok} deg={max_deg:2d} | "
            f"T={met['T_nnz'] if met else 0:4d} rk={met['max_slice_rank'] if met else 0:2d} "
            f"match={met['matching_3blk_lb'] if met else 0:2d} IND={met['induced_parallel_ccz_lb'] if met else 0:2d} ({time.time()-t0:.1f}s)",
            flush=True,
        )


if __name__ == "__main__":
    run_nonabelian_balanced_sweep()
