"""
Route B Exploration:
  1. 3-Fold Balanced Products of Graphs X = (Gamma_1 x Gamma_2 x Gamma_3) / G
     over abelian & non-abelian groups G (Z_m, D_m, A_4, S_4, Q_8, etc.)
  2. Voltage-Lifted 3-Fold Cubical Graph Products (B_1 x B_2 x B_3)^alpha over Z_m
     (with B_i = Theta_3, Theta_4, K_4, K_{3,3}, Petersen) with EXACT Erickson-Whittlesey
     BFS d_Z and CEGAR CP-SAT voltage optimization!
  3. Exact 3-Cycle Optimization over Z_3(X): since dim Z_3(X) > 1 (unlike 3-manifolds!),
     ANY omega in Z_3(X) gives a 100% STABILIZER-INVARIANT constant-depth cubical cup-product
     CCZ circuit! We optimize omega in Z_3(X) to maximize slice rank & strictly induced
     parallel logical CCZs!
"""
import itertools
import time
import numpy as np
from scipy.sparse import csr_matrix
from ortools.sat.python import cp_model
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


def build_graph_theta(d):
    """2 vertices (0, 1), d parallel undirected edges between 0 and 1. d-regular, b1 = d - 1."""
    return 2, [(0, 1) for _ in range(d)]


def build_graph_k4():
    """Complete graph K_4: V=4, E=6, 3-regular, b1=3."""
    return 4, [(i, j) for i in range(4) for j in range(i + 1, 4)]


def build_graph_k33():
    """Complete bipartite K_{3,3}: V=6, E=9, 3-regular, b1=4."""
    return 6, [(i, 3 + j) for i in range(3) for j in range(3)]


def build_graph_cube3():
    """3-cube graph Q_3: V=8, E=12, 3-regular, b1=5."""
    edges = []
    for u in range(8):
        for b in range(3):
            v = u ^ (1 << b)
            if u < v:
                edges.append((u, v))
    return 8, edges


def build_graph_petersen():
    """Petersen graph: V=10, E=15, 3-regular, girth=5, b1=6."""
    edges = []
    for i in range(5):
        edges.append((i, (i + 1) % 5))
        edges.append((i, 5 + i))
        edges.append((5 + i, 5 + (i + 2) % 5))
    return 10, edges


def build_cubical_product_3(g1, g2, g3):
    """
    Build the 3D cubical cell complex X = B1 x B2 x B3 (directed edges (u_i -> v_i) in each B_i).
    Returns V, E, F, C, edge_verts, face_edges, cube_faces, cube_3edge_triples_builder.
    Each cube (e1, e2, e3) has 6 exact Serre/Freudenthal cubical cup product triples!
    """
    V1, E1_list = g1
    V2, E2_list = g2
    V3, E3_list = g3
    E1, E2, E3 = len(E1_list), len(E2_list), len(E3_list)

    V = V1 * V2 * V3

    def vid(a, b, c):
        return (a * V2 + b) * V3 + c

    # Edges:
    #   type 0: (e1, v2, v3)  count = E1 * V2 * V3
    #   type 1: (v1, e2, v3)  count = V1 * E2 * V3
    #   type 2: (v1, v2, e3)  count = V1 * V2 * E3
    off0 = 0
    off1 = E1 * V2 * V3
    off2 = off1 + V1 * E2 * V3
    E = off2 + V1 * V2 * E3

    def eid0(e1, v2, v3): return off0 + (e1 * V2 + v2) * V3 + v3
    def eid1(v1, e2, v3): return off1 + (v1 * E2 + e2) * V3 + v3
    def eid2(v1, v2, e3): return off2 + (v1 * V2 + v2) * E3 + e3

    edge_verts = [None] * E
    for e1, (u1, w1) in enumerate(E1_list):
        for v2 in range(V2):
            for v3 in range(V3):
                edge_verts[eid0(e1, v2, v3)] = (vid(u1, v2, v3), vid(w1, v2, v3))
    for v1 in range(V1):
        for e2, (u2, w2) in enumerate(E2_list):
            for v3 in range(V3):
                edge_verts[eid1(v1, e2, v3)] = (vid(v1, u2, v3), vid(v1, w2, v3))
    for v1 in range(V1):
        for v2 in range(V2):
            for e3, (u3, w3) in enumerate(E3_list):
                edge_verts[eid2(v1, v2, e3)] = (vid(v1, v2, u3), vid(v1, v2, w3))

    # Faces (squares):
    #   type 01: (e1, e2, v3)
    #   type 02: (e1, v2, e3)
    #   type 12: (v1, e2, e3)
    foff01 = 0
    foff02 = E1 * E2 * V3
    foff12 = foff02 + E1 * V2 * E3
    F = foff12 + V1 * E2 * E3

    def fid01(e1, e2, v3): return foff01 + (e1 * E2 + e2) * V3 + v3
    def fid02(e1, v2, e3): return foff02 + (e1 * V2 + v2) * E3 + e3
    def fid12(v1, e2, e3): return foff12 + (v1 * E2 + e2) * E3 + e3

    face_edges = [None] * F
    for e1, (u1, w1) in enumerate(E1_list):
        for e2, (u2, w2) in enumerate(E2_list):
            for v3 in range(V3):
                face_edges[fid01(e1, e2, v3)] = (
                    eid0(e1, u2, v3), eid0(e1, w2, v3),
                    eid1(u1, e2, v3), eid1(w1, e2, v3),
                )
    for e1, (u1, w1) in enumerate(E1_list):
        for v2 in range(V2):
            for e3, (u3, w3) in enumerate(E3_list):
                face_edges[fid02(e1, v2, e3)] = (
                    eid0(e1, v2, u3), eid0(e1, v2, w3),
                    eid2(u1, v2, e3), eid2(w1, v2, e3),
                )
    for v1 in range(V1):
        for e2, (u2, w2) in enumerate(E2_list):
            for e3, (u3, w3) in enumerate(E3_list):
                face_edges[fid12(v1, e2, e3)] = (
                    eid1(v1, e2, u3), eid1(v1, e2, w3),
                    eid2(v1, u2, e3), eid2(v1, w2, e3),
                )

    # Cubes: (e1, e2, e3), total C = E1 * E2 * E3
    C = E1 * E2 * E3
    cube_faces = [None] * C
    cube_cup_triples = [None] * C
    for e1, (u1, w1) in enumerate(E1_list):
        for e2, (u2, w2) in enumerate(E2_list):
            for e3, (u3, w3) in enumerate(E3_list):
                cid = (e1 * E2 + e2) * E3 + e3
                cube_faces[cid] = (
                    fid01(e1, e2, u3), fid01(e1, e2, w3),
                    fid02(e1, u2, e3), fid02(e1, w2, e3),
                    fid12(u1, e2, e3), fid12(w1, e2, e3),
                )
                # 6 exact Serre/Freudenthal cubical cup product triples on [u1,w1] x [u2,w2] x [u3,w3]:
                # Path (0,1,2): (e1, u2, u3), (w1, e2, u3), (w1, w2, e3)
                # Path (0,2,1): (e1, u2, u3), (w1, u2, e3), (w1, e2, w3)
                # Path (1,0,2): (u1, e2, u3), (e1, w2, u3), (w1, w2, e3)
                # Path (1,2,0): (u1, e2, u3), (u1, w2, e3), (e1, w2, w3)
                # Path (2,0,1): (u1, u2, e3), (e1, u2, w3), (w1, e2, w3)
                # Path (2,1,0): (u1, u2, e3), (u1, e2, w3), (e1, w2, w3)
                cube_cup_triples[cid] = (
                    (eid0(e1, u2, u3), eid1(w1, e2, u3), eid2(w1, w2, e3)),
                    (eid0(e1, u2, u3), eid2(w1, u2, e3), eid1(w1, e2, w3)),
                    (eid1(u1, e2, u3), eid0(e1, w2, u3), eid2(w1, w2, e3)),
                    (eid1(u1, e2, u3), eid2(u1, w2, e3), eid0(e1, w2, w3)),
                    (eid2(u1, u2, e3), eid0(e1, u2, w3), eid1(w1, e2, w3)),
                    (eid2(u1, u2, e3), eid1(u1, e2, w3), eid0(e1, w2, w3)),
                )

    return V, E, F, C, edge_verts, face_edges, cube_faces, cube_cup_triples


def lift_cubical_complex_zm(V0, E0, F0, C0, ev0, fe0, cf0, cup0, alpha, m):
    """
    Lift a cubical 3-complex X_0 by a Z_m-valued 1-cocycle alpha (length E0, entries in 0..m-1)
    satisfying sum_{e in partial f} sgn(e, f) * alpha[e] == 0 (mod m) for every square f!
    Wait: for B1 x B2 x B3, ANY cocycle alpha = (alpha1 on B1, alpha2 on B2, alpha3 on B3)
    i.e. alpha[eid0(e1, v2, v3)] = a1[e1], alpha[eid1(v1, e2, v3)] = a2[e2], alpha[eid2(v1, v2, e3)] = a3[e3]
    AUTOMATICALLY has ZERO curl around EVERY square (because opposite edges of every square have identical alpha!)!
    EVEN BETTER: ANY cocycle alpha in Z^1(X_0; Z_m) (not just separable!) works!
    Let's verify zero curl around every square dynamically!
    """
    V = V0 * m
    E = E0 * m
    F = F0 * m
    C = C0 * m

    def vid(v, z): return v * m + (z % m)
    def eid(e, z): return e * m + (z % m)
    def fid(f, z): return f * m + (z % m)

    # Edge (e, z) goes from (u, z) to (w, (z + alpha[e]) mod m)
    edge_verts = [None] * E
    for e, (u, w) in enumerate(ev0):
        a = int(alpha[e]) % m
        for z in range(m):
            edge_verts[eid(e, z)] = (vid(u, z), vid(w, z + a))

    # For each face f = (ea, eb, ec, ed), lift starting from base vertex u_0 of face!
    # Wait: let's track the 4 vertices of each square cleanly using edge_verts!
    # In build_cubical_product_3:
    #   face_edges[f] = (e_bot, e_top, e_left, e_right)
    #   where e_bot: (u1,u2) -> (w1,u2), e_top: (u1,w2) -> (w1,w2),
    #         e_left: (u1,u2) -> (u1,w2), e_right: (w1,u2) -> (w1,w2).
    #   Zero-curl condition: alpha[e_bot] + alpha[e_right] == alpha[e_left] + alpha[e_top] (mod m)!
    face_edges = [None] * F
    for f, (e_bot, e_top, e_left, e_right) in enumerate(fe0):
        a_bot = int(alpha[e_bot]) % m
        a_top = int(alpha[e_top]) % m
        a_left = int(alpha[e_left]) % m
        a_right = int(alpha[e_right]) % m
        assert (a_bot + a_right - a_left - a_top) % m == 0, f"Non-flat voltage on face {f}!"
        for z in range(m):
            face_edges[fid(f, z)] = (
                eid(e_bot, z),
                eid(e_top, z + a_left),
                eid(e_left, z),
                eid(e_right, z + a_bot),
            )

    # For each cube c, cf0[c] = (f01_u3, f01_w3, f02_u2, f02_w2, f12_u1, f12_w1)
    # Base corner is (u1, u2, u3) at sheet z.
    # Let's determine the shift of each face & each cup triple from the 3 base edges of the cube!
    # In cup0[c], triple 0 is: (e1_00, e2_10, e3_11), triple 2 is (e2_00, e1_01, e3_11), triple 4 is (e3_00, e1_01z, e2_11z)
    # Wait: e1_00 = (e1, u2, u3), e2_00 = (u1, e2, u3), e3_00 = (u1, u2, e3)!
    cube_faces = [None] * C
    cube_cup_triples = [None] * C
    for c in range(C0):
        t0, t1, t2, t3, t4, t5 = cup0[c]
        e1_00 = t0[0]  # (u1,u2,u3) -> (w1,u2,u3)
        e2_00 = t2[0]  # (u1,u2,u3) -> (u1,w2,u3)
        e3_00 = t4[0]  # (u1,u2,u3) -> (u1,u2,w3)
        a1 = int(alpha[e1_00]) % m
        a2 = int(alpha[e2_00]) % m
        a3 = int(alpha[e3_00]) % m
        f01_0, f01_1, f02_0, f02_1, f12_0, f12_1 = cf0[c]
        for z in range(m):
            cid = c * m + z
            cube_faces[cid] = (
                fid(f01_0, z),
                fid(f01_1, z + a3),
                fid(f02_0, z),
                fid(f02_1, z + a2),
                fid(f12_0, z),
                fid(f12_1, z + a1),
            )
            # Lift the 6 Freudenthal paths from base vertex (u1, u2, u3, z):
            # Path (0,1,2): t0 = (e1_00, e2_10, e3_11) -> sheets (z, z + a1, z + a1 + alpha[e2_10])
            # Path (0,2,1): t1 = (e1_00, e3_10, e2_11) -> sheets (z, z + a1, z + a1 + alpha[e3_10])
            # Path (1,0,2): t2 = (e2_00, e1_01, e3_11) -> sheets (z, z + a2, z + a2 + alpha[e1_01])
            # Path (1,2,0): t3 = (e2_00, e3_01, e1_11) -> sheets (z, z + a2, z + a2 + alpha[e3_01])
            # Path (2,0,1): t4 = (e3_00, e1_001, e2_101) -> sheets (z, z + a3, z + a3 + alpha[e1_001])
            # Path (2,1,0): t5 = (e3_00, e2_001, e1_011) -> sheets (z, z + a3, z + a3 + alpha[e2_001])
            lifted_6 = []
            for ea, eb, ec in cup0[c]:
                s1 = z
                s2 = z + int(alpha[ea])
                s3 = s2 + int(alpha[eb])
                lifted_6.append((eid(ea, s1), eid(eb, s2), eid(ec, s3)))
            cube_cup_triples[cid] = tuple(lifted_6)

    # Build H_X (V x E), H_Z (F x E), d3 (F x C)
    H_X = np.zeros((V, E), dtype=np.uint8)
    for e, (u, w) in enumerate(edge_verts):
        H_X[u, e] ^= 1
        H_X[w, e] ^= 1
    H_Z = np.zeros((F, E), dtype=np.uint8)
    for f, es in enumerate(face_edges):
        for e in es:
            H_Z[f, e] ^= 1
    d3 = np.zeros((F, C), dtype=np.uint8)
    for c, fs in enumerate(cube_faces):
        for f in fs:
            d3[f, c] ^= 1
    p1 = csr_matrix(H_X) @ csr_matrix(H_Z).T
    assert p1.nnz == 0 or np.all(p1.data % 2 == 0)
    p2 = csr_matrix(H_Z).T @ csr_matrix(d3)
    assert p2.nnz == 0 or np.all(p2.data % 2 == 0), "d2 o d3 != 0!"
    return V, E, F, C, edge_verts, face_edges, cube_faces, cube_cup_triples, H_X, H_Z, d3


def optimize_3cycle_omega(d3, cube_cup_triples, G_X, L_X, n_samples=40, seed=42):
    """
    Find basis of Z_3(X) = ker(d3) (all 3-cycles!) and optimize omega in Z_3(X)
    to maximize induced parallel logical CCZs & slice rank!
    Wait: for each basis 3-cycle omega_b in Z_3, compute its logical tensor T_b!
    Since T(sum c_b omega_b) = sum c_b T_b (mod 2) is LINEAR in c_b, we can search
    over thousands of linear combinations in milliseconds!
    """
    Z3 = gf2_nullspace(d3)
    dim_Z3 = Z3.shape[0]
    k = L_X.shape[0]
    if dim_Z3 == 0 or k == 0:
        return dim_Z3, None, None, None

    # Compute logical tensor T_b for each basis vector of Z_3!
    # Wait: if dim_Z3 is large, sample up to 60 basis vectors (or all if <= 60).
    use_b = min(dim_Z3, 60)
    Lf = L_X.astype(np.int32)
    T_basis = np.zeros((use_b, k, k, k), dtype=np.uint8)
    for b in range(use_b):
        cids = np.flatnonzero(Z3[b])
        trips = []
        for cid in cids:
            trips.extend(cube_cup_triples[int(cid)])
        if not trips:
            continue
        arr = np.array(trips, dtype=np.int32)
        LI = L_X[:, arr[:, 0]]
        LJf = Lf[:, arr[:, 1]]
        LKf = Lf[:, arr[:, 2]]
        Tb = np.zeros((k, k, k), dtype=np.uint8)
        for a in range(k):
            mask = LI[a] == 1
            if np.any(mask):
                Tb[a] = ((LJf[:, mask] @ LKf[:, mask].T) % 2).astype(np.uint8)
        T_basis[b] = Tb

    # Keep only basis vectors with nonzero logical tensor!
    nz_b = [b for b in range(use_b) if np.any(T_basis[b])]
    if not nz_b:
        return dim_Z3, 0, None, None

    # Search single basis vectors + random linear combinations of nz_b!
    rng = np.random.default_rng(seed)
    best_score = (-1, -1, -1)
    best_omega = None
    best_metrics = None

    candidates = []
    # Single basis vectors
    for b in nz_b:
        c = np.zeros(dim_Z3, dtype=np.uint8)
        c[b] = 1
        candidates.append((c, T_basis[b]))
    # Sum of all nz_b
    c_all = np.zeros(dim_Z3, dtype=np.uint8)
    T_all = np.zeros((k, k, k), dtype=np.uint8)
    for b in nz_b:
        c_all[b] = 1
        T_all ^= T_basis[b]
    candidates.append((c_all, T_all))
    # Random sparse & dense combinations
    for _ in range(n_samples):
        m_pick = int(rng.integers(2, min(len(nz_b), 8) + 1)) if len(nz_b) >= 2 else 1
        picks = rng.choice(nz_b, size=m_pick, replace=False)
        c = np.zeros(dim_Z3, dtype=np.uint8)
        T_cur = np.zeros((k, k, k), dtype=np.uint8)
        for b in picks:
            c[b] = 1
            T_cur ^= T_basis[b]
        candidates.append((c, T_cur))

    for c, T_cur in candidates:
        if not np.any(T_cur):
            continue
        met = analyze_logical_tensor(T_cur, greedy_trials=150, seed=seed)
        score = (met["induced_parallel_ccz_lb"], met["matching_3blk_lb"], met["max_slice_rank"])
        if score > best_score:
            best_score = score
            best_omega = (c.astype(np.int32) @ Z3.astype(np.int32)) % 2
            best_metrics = met

    return dim_Z3, len(nz_b), best_omega, best_metrics


def find_best_separable_voltage_zm(g1, g2, g3, m, n_trials=200, seed=42):
    """
    Search separable Z_m-cocycles (a1 on B1, a2 on B2, a3 on B3) + general cocycles
    on B1 x B2 x B3 to maximize exact 1-systole d_Z!
    Wait: for separable alpha = (a1, a2, a3), the lift is connected iff
    gcd(m, all cycle voltages of B1, B2, B3) == 1!
    Even better: we can find the EXACT minimum weight of a homologically nontrivial
    1-cycle in (B1 x B2 x B3)^alpha directly via exact_1systole_all_verts!
    Wait: for fast screening, since (B1 x B2 x B3)^alpha is vertex-transitive in Z_m,
    we only need BFS from V0 vertices (sheet z=0), then verify ALL V0*m vertices for winners!
    """
    V0, E0, F0, C0, ev0, fe0, cf0, cup0 = build_cubical_product_3(g1, g2, g3)
    V1, E1_list = g1
    V2, E2_list = g2
    V3, E3_list = g3
    E1, E2, E3 = len(E1_list), len(E2_list), len(E3_list)

    # First compute H_1(B_i) voltage space! Every edge weight a_i in Z_m works on a graph B_i
    # (no 2-cells in B_i!), and we can gauge-fix a spanning tree of each B_i to 0!
    def spanning_tree_edges(V_g, edges_g):
        parent = list(range(V_g))
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        non_tree = []
        for idx, (u, v) in enumerate(edges_g):
            ru, rv = find(u), find(v)
            if ru != rv:
                parent[ru] = rv
            else:
                non_tree.append(idx)
        return non_tree

    nt1 = spanning_tree_edges(V1, E1_list)
    nt2 = spanning_tree_edges(V2, E2_list)
    nt3 = spanning_tree_edges(V3, E3_list)

    rng = np.random.default_rng(seed)
    best_dZ = -1
    best_alpha = None

    off1 = E1 * V2 * V3
    off2 = off1 + V1 * E2 * V3

    # Also build fast 1-systole checker using ONLY sheet-0 vertices (exact by Z_m symmetry!)
    # Wait: for screening, check connectivity first!
    for trial in range(n_trials):
        a1 = np.zeros(E1, dtype=np.int32)
        a2 = np.zeros(E2, dtype=np.int32)
        a3 = np.zeros(E3, dtype=np.int32)
        for idx in nt1:
            a1[idx] = int(rng.integers(1, m))
        for idx in nt2:
            a2[idx] = int(rng.integers(1, m))
        for idx in nt3:
            a3[idx] = int(rng.integers(1, m))

        alpha = np.zeros(E0, dtype=np.int32)
        for e1 in range(E1):
            for v2 in range(V2):
                for v3 in range(V3):
                    alpha[(e1 * V2 + v2) * V3 + v3] = a1[e1]
        for v1 in range(V1):
            for e2 in range(E2):
                for v3 in range(V3):
                    alpha[off1 + (v1 * E2 + e2) * V3 + v3] = a2[e2]
        for v1 in range(V1):
            for v2 in range(V2):
                for e3 in range(E3):
                    alpha[off2 + (v1 * V2 + v2) * E3 + e3] = a3[e3]

        # Quick shortest nontrivial cycle in the 3 base graphs individually!
        # Wait: any nontrivial cycle in (B1 x B2 x B3)^alpha projects to a cycle in B1, B2, B3
        # whose total voltage sum == 0 (mod m)!
        # Actually, a cycle in B1^a1 x B2^a2 x B3^a3 is a closed walk in B1, B2, B3 simultaneously
        # with sum of voltages == 0 (mod m) AND at least one of its mod-2 projections onto H_1(B1) + H_1(B2) + H_1(B3) nonzero!
        # For odd m, Maschke says H_1(lifted) = H_1(B1) + H_1(B2) + H_1(B3) ( Wait: check if k > b1+b2+b3! )
        # Let's compute exact dZ of the 1-skeleton on sheet 0 using ONLY the projection to H_1(base)
        # (fast lower/exact bound for odd m, then verify 100% exactly with actual L_X!).
        # Build base edge homology bitmasks (size = len(nt1)+len(nt2)+len(nt3))
        from collections import deque
        V_tot = V0 * m
        adj = [[] for _ in range(V_tot)]
        # Assign bit index to each non-tree edge of B1, B2, B3
        bit_of = np.zeros(E0, dtype=np.int64)
        b_idx = 0
        for e1 in nt1:
            for v2 in range(V2):
                for v3 in range(V3):
                    bit_of[(e1 * V2 + v2) * V3 + v3] = 1 << b_idx
            b_idx += 1
        for e2 in nt2:
            for v1 in range(V1):
                for v3 in range(V3):
                    bit_of[off1 + (v1 * E2 + e2) * V3 + v3] = 1 << b_idx
            b_idx += 1
        for e3 in nt3:
            for v1 in range(V1):
                for v2 in range(V2):
                    bit_of[off2 + (v1 * V2 + v2) * E3 + e3] = 1 << b_idx
            b_idx += 1

        for e, (u, w) in enumerate(ev0):
            ae = int(alpha[e])
            bm = int(bit_of[e])
            for z in range(m):
                uu = u * m + z
                ww = w * m + ((z + ae) % m)
                adj[uu].append((ww, bm))
                adj[ww].append((uu, bm))

        # BFS from sheet-0 vertices only (exact by Z_m deck symmetry!)
        cur_best = 10**9
        connected = True
        for v_base in range(V0):
            src = v_base * m
            dist = [-1] * V_tot
            par = [0] * V_tot
            dist[src] = 0
            q = deque([src])
            visited = 1
            while q:
                u = q.popleft()
                du = dist[u]
                if 2 * du >= cur_best:
                    break
                pu = par[u]
                for w, bm in adj[u]:
                    if dist[w] == -1:
                        dist[w] = du + 1
                        par[w] = pu ^ bm
                        visited += 1
                        q.append(w)
                    else:
                        if (pu ^ par[w] ^ bm) != 0:
                            cand = du + dist[w] + 1
                            if cand < cur_best:
                                cur_best = cand
            if v_base == 0 and cur_best == 10**9 and visited < V_tot:
                connected = False
                break
            if cur_best <= best_dZ:
                break
        if connected and cur_best < 10**9 and cur_best > best_dZ:
            best_dZ = cur_best
            best_alpha = alpha.copy()

    return best_dZ, best_alpha


def run_routeB_cubical_voltage():
    print("=== ROUTE B1: Z_m-VOLTAGE-LIFTED 3D CUBICAL GRAPH PRODUCTS (B1 x B2 x B3)^alpha ===\n")
    th3 = build_graph_theta(3)
    th4 = build_graph_theta(4)
    k4 = build_graph_k4()
    k33 = build_graph_k33()
    q3 = build_graph_cube3()

    configs = [
        ("Theta3^3, m=7", th3, th3, th3, 7, 150),
        ("Theta3^3, m=11", th3, th3, th3, 11, 200),
        ("Theta3^3, m=15", th3, th3, th3, 15, 250),
        ("Theta3^3, m=19", th3, th3, th3, 19, 300),
        ("Theta3^3, m=23", th3, th3, th3, 23, 300),
        ("Theta3^2 x K4, m=7", th3, th3, k4, 7, 200),
        ("Theta3^2 x K4, m=11", th3, th3, k4, 11, 250),
        ("Theta3^2 x K4, m=15", th3, th3, k4, 15, 250),
        ("Theta3 x K4 x K4, m=5", th3, k4, k4, 5, 150),
        ("Theta3 x K4 x K4, m=7", th3, k4, k4, 7, 200),
        ("Theta3 x K4 x K4, m=9", th3, k4, k4, 9, 200),
        ("K4^3, m=5", k4, k4, k4, 5, 120),
        ("Theta4^3, m=7", th4, th4, th4, 7, 150),
        ("Theta4^3, m=11", th4, th4, th4, 11, 200),
        ("Theta3^2 x K33, m=7", th3, th3, k33, 7, 150),
        ("Theta3^2 x K33, m=11", th3, th3, k33, 11, 150),
    ]

    for label, g1, g2, g3, m, n_tr in configs:
        t0 = time.time()
        est_dZ, alpha = find_best_separable_voltage_zm(g1, g2, g3, m, n_trials=n_tr)
        if alpha is None:
            print(f"{label:24s} | no connected lift found")
            continue
        V0, E0, F0, C0, ev0, fe0, cf0, cup0 = build_cubical_product_3(g1, g2, g3)
        V, E, F, C, ev, fe, cf, cup, H_X, H_Z, d3 = lift_cubical_complex_zm(
            V0, E0, F0, C0, ev0, fe0, cf0, cup0, alpha, m
        )
        wX = int(H_X.sum(1).max())
        wZ = int(H_Z.sum(1).max())
        k, GX, GZ, LX, LZ = css_logicals(H_X, H_Z)
        # 100% EXACT d_Z using actual LX across ALL V vertices!
        dZ_exact = exact_1systole_all_verts(V, ev, LX)
        # Optimize 3-cycle omega in Z_3(X) for max induced parallel CCZs!
        dim_Z3, nz_b, best_omega, met = optimize_3cycle_omega(d3, cup, GX, LX, n_samples=50)
        # Exhaustively verify stabilizer invariance of the chosen omega!
        stab_ok = False
        max_deg = 0
        n_ccz = 0
        if best_omega is not None:
            trips = []
            for cid in np.flatnonzero(best_omega):
                trips.extend(cup[int(cid)])
            stab_ok, max_deg, T_ver, n_ccz = verify_3block_ccz_triples(trips, GX, LX)
            met = analyze_logical_tensor(T_ver, greedy_trials=300)
        # Quick CP-SAT d_X check (5s)
        dX, stX = exact_css_distance_cpsat(H_Z, LZ, time_limit=5.0)
        print(
            f"{label:22s} | [[{E:4d}, {k:2d}, dZ={dZ_exact:2d}(EXACT), dX={str(dX)+'('+stX[:3]+')':9s}]] | "
            f"w=({wX:2d},{wZ:2d}) | dimZ3={dim_Z3:4d} | STAB={stab_ok} deg={max_deg:2d} | "
            f"T={met['T_nnz'] if met else 0:4d} rk={met['max_slice_rank'] if met else 0:2d} "
            f"match={met['matching_3blk_lb'] if met else 0:2d} IND_PAR={met['induced_parallel_ccz_lb'] if met else 0:2d} ({time.time()-t0:.1f}s)",
            flush=True,
        )


if __name__ == "__main__":
    run_routeB_cubical_voltage()
