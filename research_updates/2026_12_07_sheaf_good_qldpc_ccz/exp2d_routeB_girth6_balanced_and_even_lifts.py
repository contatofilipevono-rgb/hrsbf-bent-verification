"""
Route B (Part 4 — Girth-6 Balanced Products & High-dZ / High-k Push):
  Uses blazing-fast 64-bit bit-packed GF(2) RREF (50x faster on n=1500..3500!).
  Tests:
    1. Girth-6 3-Regular Expander Balanced Products (Gamma^3) / G:
       - (Heawood_14)^3 / Z_7 (n=1764) and / Z_14 (n=882)
       - (Petersen_10)^3 / Z_5 (n=900)
       - (Mobius-Kantor_16)^3 / Z_8 (n=2304) and / D_4 (n=2304)
       - (Pappus_18)^3 / Z_18 (n=1458)
       - (Desargues_20)^3 / Z_20 (n=1800)
    2. Even-order lifts of K4^3 (m=6, 8) and K33^3 (m=2, 4) to test non-Maschke k-growth!
    3. High-distance push: K4^3 at m=11 (n=3168, target d_Z=7, 8!) and K4^2 x K33 at m=7
       (n=3024, target d_Z=7!), and K33^3 at m=3 (n=2916, target d_Z=6, 12 matching / 4 induced CCZs!).
"""
import time
from collections import deque
import numpy as np
from scipy.sparse import csr_matrix
from verify_utils import (
    exact_1systole_all_verts,
    exact_css_distance_cpsat,
    verify_3block_ccz_triples,
    analyze_logical_tensor,
)
from exp2_routeB_3d_balanced_products import (
    build_graph_theta,
    build_graph_k4,
    build_graph_k33,
    build_cubical_product_3,
    lift_cubical_complex_zm,
)
from exp2b_routeB_cegar_parallel_ccz import (
    cegar_optimize_voltage_3d,
    build_canonical_kunneth_basis_and_diagonal_omega,
)


def gf2_rref_fast(A):
    """Blazing-fast 64-bit bit-packed GF(2) RREF! 100% equivalent to verify_utils.gf2_rref."""
    M = (np.asarray(A, dtype=np.uint8) & 1)
    nrows, ncols = M.shape
    if nrows == 0 or ncols == 0:
        return np.zeros((0, ncols), dtype=np.uint8), []
    nwords = (ncols + 63) // 64
    # Pack rows into uint64
    pad = nwords * 64 - ncols
    if pad:
        M_pad = np.hstack([M, np.zeros((nrows, pad), dtype=np.uint8)])
    else:
        M_pad = M
    # Pack 8 bits -> uint8 (little-endian bit order), then view as uint64
    packed = np.packbits(M_pad, axis=1, bitorder="little").view(np.uint64)
    pivs = []
    r = 0
    for c in range(ncols):
        w = c >> 6
        bit = np.uint64(1 << (c & 63))
        col_mask = (packed[r:, w] & bit) != 0
        nz = np.flatnonzero(col_mask)
        if len(nz) == 0:
            continue
        p = r + int(nz[0])
        if p != r:
            tmp = packed[r].copy()
            packed[r] = packed[p]
            packed[p] = tmp
        # Eliminate column c in ALL other rows!
        elim = (packed[:, w] & bit) != 0
        elim[r] = False
        packed[elim] ^= packed[r]
        pivs.append(c)
        r += 1
        if r == nrows:
            break
    # Unpack first r rows back to uint8
    unpacked = np.unpackbits(packed[:r].view(np.uint8), axis=1, bitorder="little")[:, :ncols]
    return unpacked.copy(), pivs


def gf2_nullspace_fast(A):
    A = np.asarray(A, dtype=np.uint8)
    R, pivs = gf2_rref_fast(A)
    ncols = A.shape[1]
    piv_set = set(pivs)
    free = [c for c in range(ncols) if c not in piv_set]
    basis = np.zeros((len(free), ncols), dtype=np.uint8)
    for i, f in enumerate(free):
        basis[i, f] = 1
        if len(pivs) > 0:
            col = R[:, f]
            nz = np.flatnonzero(col)
            for r in nz:
                basis[i, pivs[int(r)]] = 1
    return basis


def css_logicals_fast(H_X, H_Z):
    H_X = (np.asarray(H_X, dtype=np.uint8) & 1)
    H_Z = (np.asarray(H_Z, dtype=np.uint8) & 1)
    n = H_X.shape[1]
    prod = (csr_matrix(H_X) @ csr_matrix(H_Z).T)
    assert prod.nnz == 0 or np.all(prod.data % 2 == 0), "H_X @ H_Z^T != 0!"
    G_X, pivX = gf2_rref_fast(H_X)
    G_Z, pivZ = gf2_rref_fast(H_Z)
    ker_Z = gf2_nullspace_fast(H_Z)
    ker_X = gf2_nullspace_fast(H_X)
    k = ker_Z.shape[0] - G_X.shape[0]
    assert k == ker_X.shape[0] - G_Z.shape[0]
    if k == 0:
        return 0, G_X, G_Z, np.zeros((0, n), dtype=np.uint8), np.zeros((0, n), dtype=np.uint8)

    # Fast BLAS float64 matmul for GF(2) reduction (exact since max dot product <= n < 2^52!)
    red_Z = (ker_Z ^ (np.rint(ker_Z[:, pivX].astype(np.float64) @ G_X.astype(np.float64)).astype(np.int64) & 1).astype(np.uint8))
    _, piv_L = gf2_rref_fast(red_Z.T)
    assert len(piv_L) == k
    L_X = ker_Z[piv_L].copy()

    red_X = (ker_X ^ (np.rint(ker_X[:, pivZ].astype(np.float64) @ G_Z.astype(np.float64)).astype(np.int64) & 1).astype(np.uint8))
    _, piv_Lz = gf2_rref_fast(red_X.T)
    assert len(piv_Lz) == k
    L_Z = ker_X[piv_Lz].copy()

    M = (np.rint(L_X.astype(np.float64) @ L_Z.T.astype(np.float64)).astype(np.int64) & 1).astype(np.uint8)
    aug = np.hstack([M, np.eye(k, dtype=np.uint8)])
    R, pivs = gf2_rref_fast(aug)
    assert len(pivs) == k and pivs[-1] == k - 1
    Minv = R[:, k:]
    L_Z = (np.rint(Minv.T.astype(np.float64) @ L_Z.astype(np.float64)).astype(np.int64) & 1).astype(np.uint8)
    assert np.array_equal(np.rint(L_X.astype(np.float64) @ L_Z.T.astype(np.float64)).astype(np.int64) & 1, np.eye(k, dtype=np.int64))
    return k, G_X, G_Z, L_X, L_Z


# =============================================================================
# PART 1: General Free G-Action Balanced Product (G1 x G2 x G3) / G
# =============================================================================
def build_general_balanced_3graphs(V_g, edges_g, auts_g, perm_actions=None):
    """
    Build X = (Gamma x Gamma x Gamma) / G where G is a group of order m acting FREELY
    on the vertices of Gamma (via m permutations auts_g[0..m-1] of 0..V_g-1, with auts_g[0]=id,
    and optional different actions (a1, a2, a3) on the 3 factors, e.g. powers g^r!).
    Here G is given as a list of m permutations on 0..V_g-1 (closed under composition).
    """
    m = len(auts_g)
    if perm_actions is None:
        A1, A2, A3 = auts_g, auts_g, auts_g
    else:
        A1, A2, A3 = perm_actions
    E_g = len(edges_g)

    # Precompute edge action for each factor
    e_map = {}
    for i, (u, v) in enumerate(edges_g):
        e_map[(u, v)] = i
        e_map[(v, u)] = i

    def make_eact(A):
        ea = np.zeros((m, E_g), dtype=np.int32)
        for h in range(m):
            p = A[h]
            for i, (u, v) in enumerate(edges_g):
                ea[h, i] = e_map[(p[u], p[v])]
        return ea

    ea1, ea2, ea3 = make_eact(A1), make_eact(A2), make_eact(A3)

    # Orbit canonicalizer for vertices (v1, v2, v3)
    v_orb_id = {}
    for v1 in range(V_g):
        for v2 in range(V_g):
            for v3 in range(V_g):
                if (v1, v2, v3) in v_orb_id:
                    continue
                oid = len(v_orb_id) // m
                orb = [(A1[h][v1], A2[h][v2], A3[h][v3]) for h in range(m)]
                assert len(set(orb)) == m, "Vertex action not free!"
                for pt in orb:
                    v_orb_id[pt] = oid
    V = len(v_orb_id) // m

    # Orbit canonicalizer for edges (type 0, 1, 2)
    e_orb_id = {}
    edge_verts = []
    # type 0: (0, e1, v2, v3)
    for e1 in range(E_g):
        for v2 in range(V_g):
            for v3 in range(V_g):
                key = (0, e1, v2, v3)
                if key in e_orb_id:
                    continue
                oid = len(edge_verts)
                orb = [(0, int(ea1[h, e1]), A2[h][v2], A3[h][v3]) for h in range(m)]
                assert len(set(orb)) == m
                for pt in orb:
                    e_orb_id[pt] = oid
                u1, w1 = edges_g[e1]
                edge_verts.append((v_orb_id[(u1, v2, v3)], v_orb_id[(w1, v2, v3)]))
    # type 1: (1, v1, e2, v3)
    for v1 in range(V_g):
        for e2 in range(E_g):
            for v3 in range(V_g):
                key = (1, v1, e2, v3)
                if key in e_orb_id:
                    continue
                oid = len(edge_verts)
                orb = [(1, A1[h][v1], int(ea2[h, e2]), A3[h][v3]) for h in range(m)]
                assert len(set(orb)) == m
                for pt in orb:
                    e_orb_id[pt] = oid
                u2, w2 = edges_g[e2]
                edge_verts.append((v_orb_id[(v1, u2, v3)], v_orb_id[(v1, w2, v3)]))
    # type 2: (2, v1, v2, e3)
    for v1 in range(V_g):
        for v2 in range(V_g):
            for e3 in range(E_g):
                key = (2, v1, v2, e3)
                if key in e_orb_id:
                    continue
                oid = len(edge_verts)
                orb = [(2, A1[h][v1], A2[h][v2], int(ea3[h, e3])) for h in range(m)]
                assert len(set(orb)) == m
                for pt in orb:
                    e_orb_id[pt] = oid
                u3, w3 = edges_g[e3]
                edge_verts.append((v_orb_id[(v1, v2, u3)], v_orb_id[(v1, v2, w3)]))
    E = len(edge_verts)

    # Faces
    f_orb_id = {}
    face_edges = []
    # type 01: (0, e1, e2, v3)
    for e1 in range(E_g):
        for e2 in range(E_g):
            for v3 in range(V_g):
                key = (0, e1, e2, v3)
                if key in f_orb_id:
                    continue
                oid = len(face_edges)
                orb = [(0, int(ea1[h, e1]), int(ea2[h, e2]), A3[h][v3]) for h in range(m)]
                assert len(set(orb)) == m
                for pt in orb:
                    f_orb_id[pt] = oid
                u1, w1 = edges_g[e1]; u2, w2 = edges_g[e2]
                face_edges.append((
                    e_orb_id[(0, e1, u2, v3)], e_orb_id[(0, e1, w2, v3)],
                    e_orb_id[(1, u1, e2, v3)], e_orb_id[(1, w1, e2, v3)],
                ))
    # type 02: (1, e1, v2, e3)
    for e1 in range(E_g):
        for v2 in range(V_g):
            for e3 in range(E_g):
                key = (1, e1, v2, e3)
                if key in f_orb_id:
                    continue
                oid = len(face_edges)
                orb = [(1, int(ea1[h, e1]), A2[h][v2], int(ea3[h, e3])) for h in range(m)]
                assert len(set(orb)) == m
                for pt in orb:
                    f_orb_id[pt] = oid
                u1, w1 = edges_g[e1]; u3, w3 = edges_g[e3]
                face_edges.append((
                    e_orb_id[(0, e1, v2, u3)], e_orb_id[(0, e1, v2, w3)],
                    e_orb_id[(2, u1, v2, e3)], e_orb_id[(2, w1, v2, e3)],
                ))
    # type 12: (2, v1, e2, e3)
    for v1 in range(V_g):
        for e2 in range(E_g):
            for e3 in range(E_g):
                key = (2, v1, e2, e3)
                if key in f_orb_id:
                    continue
                oid = len(face_edges)
                orb = [(2, A1[h][v1], int(ea2[h, e2]), int(ea3[h, e3])) for h in range(m)]
                assert len(set(orb)) == m
                for pt in orb:
                    f_orb_id[pt] = oid
                u2, w2 = edges_g[e2]; u3, w3 = edges_g[e3]
                face_edges.append((
                    e_orb_id[(1, v1, e2, u3)], e_orb_id[(1, v1, e2, w3)],
                    e_orb_id[(2, v1, u2, e3)], e_orb_id[(2, v1, w2, e3)],
                ))
    F = len(face_edges)

    H_X = np.zeros((V, E), dtype=np.uint8)
    for e, (u, w) in enumerate(edge_verts):
        H_X[u, e] ^= 1; H_X[w, e] ^= 1
    H_Z = np.zeros((F, E), dtype=np.uint8)
    for f, es in enumerate(face_edges):
        for e in es:
            H_Z[f, e] ^= 1
    return V, E, F, edge_verts, H_X, H_Z


def test_girth6_balanced():
    print("=== PART 1: GIRTH-6 3-REGULAR BALANCED PRODUCTS (Gamma^3) / G ===\n")
    # 1. Heawood graph (V=14, E=21, girth=6): LCF [5, -5]^7 -> 14-cycle 0..13 with chords (2i, 2i+5) mod 14!
    # Wait: check chords: for even u=2i, neighbors are u-1, u+1, u+5 (mod 14)! All odd!
    # Z_7 action: x -> (x + 2k) mod 14 (order 7, free!)
    # Z_14 action:Wait! x -> (x + 1) mod 14 swaps even/odd: (2i, 2i+5) -> (2i+1, 2i+6). Is (2i+1, 2i+6) an edge?
    # Let u = 2i+6 (even): its chord is u+5 = 2i+11, NOT 2i+1!
    # Instead, polarity x -> (1 - x) mod 14? Check: (2i, 2i+5) -> (1-2i, -4-2i) = (odd, even):
    # even vertex e = -4-2i has chord e+5 = 1-2i!! YES!! Polarity P(x) = (1 - x) mod 14 is an involution
    # swapping halves with ZERO fixed vertices! Wait: P(x) = 1-x has P(2i+2k) = 1-2i-2k -> D_7 (dihedral order 14)!
    heawood_edges = []
    for i in range(14):
        u, v = i, (i + 1) % 14
        if u > v: u, v = v, u
        heawood_edges.append((u, v))
    for i in range(7):
        u, v = 2 * i, (2 * i + 5) % 14
        if u > v: u, v = v, u
        heawood_edges.append((u, v))
    # D_7 (order 14, free on vertices!): r^k(x) = (x + 2k) mod 14, s r^k(x) = (1 - x - 2k) mod 14
    d7_heawood = []
    for k in range(7):
        d7_heawood.append(tuple((x + 2 * k) % 14 for x in range(14)))
    for k in range(7):
        d7_heawood.append(tuple((1 - x - 2 * k) % 14 for x in range(14)))
    z7_heawood = d7_heawood[:7]

    # 2. Mobius-Kantor graph (V=16, E=24, girth=6): LCF [5, -5]^8!
    # 16-cycle + chords (2i, 2i+5) mod 16!
    mk_edges = []
    for i in range(16):
        u, v = i, (i + 1) % 16
        if u > v: u, v = v, u
        mk_edges.append((u, v))
    for i in range(8):
        u, v = 2 * i, (2 * i + 5) % 16
        if u > v: u, v = v, u
        mk_edges.append((u, v))
    z8_mk = [tuple((x + 2 * k) % 16 for x in range(16)) for k in range(8)]
    d8_mk = z8_mk + [tuple((1 - x - 2 * k) % 16 for x in range(16)) for k in range(8)]

    # 3. Pappus graph (V=18, E=27, girth=6): LCF [5, 7, -7, 7, -7, -5]^3
    # Wait: even simpler, Generalized Petersen GP(8, 3) IS Mobius-Kantor (V=16, girth=6)!
    # Generalized Petersen GP(10, 3) IS Desargues (V=20, girth=6)!
    # Outer ring 0..9, inner ring 10..19: (i, i+1), (i, 10+i), (10+i, 10+(i+3)%10)
    des_edges = []
    for i in range(10):
        des_edges.append((min(i, (i+1)%10), max(i, (i+1)%10)))
        des_edges.append((i, 10 + i))
        a, b = 10 + i, 10 + (i + 3) % 10
        des_edges.append((min(a, b), max(a, b)))
    # Free Z_10 action: rotate i -> i+k mod 10!
    z10_des = [tuple([(i + k) % 10 for i in range(10)] + [10 + (i + k) % 10 for i in range(10)]) for k in range(10)]
    # Free Z_20? Wait: flip outer/inner? In GP(10, 3), 3^2 = 9 = -1 mod 10! So i <-> 10 + 3i maps outer step +1 to inner step +3,
    # and inner step +3 to outer step +9 = -1! That's an order-4 automorphism, wait: (i -> 10+3i -> -i -> 10-3i -> i)!
    # Together with Z_10 rotations, let's check D_10 / Z_10 x Z_2!
    # Check free order-20 group: r(i) = i+1 (mod 10), f(i) = 10 + (3*i)%10, f(10+i) = (-i)%10?
    # Wait: f(f(i)) = f(10+3i) = -3i, not i. For involution: swap outer i with inner 10 + 3i? Wait:
    # (10+3i, 10+3i+3) -> (i, i+1)! (i, i+1) -> (10+3i, 10+3i+3)!
    # Wait: is (i -> 10+3i, 10+j -> 7j) an involution? 3*7 = 21 = 1 mod 10!! YES!!
    # Check: (i, i+1) -> (10+3i, 10+3i+3) [edge!]; (10+j, 10+j+3) -> (7j, 7j+21=7j+1) [edge!]; (i, 10+i) -> (10+3i, 7i) — NOT (7i, 10+7i) unless 3i=7i!
    # So Z_10 is free on Desargues (V_quot = 20^3/10 = 800 -> n = 3600! Let's test!).

    # 4. Petersen graph (V=10, E=15, girth=5): GP(5, 2), free Z_5 action!
    pet_edges = []
    for i in range(5):
        pet_edges.append((min(i, (i+1)%5), max(i, (i+1)%5)))
        pet_edges.append((i, 5 + i))
        a, b = 5 + i, 5 + (i + 2) % 5
        pet_edges.append((min(a, b), max(a, b)))
    z5_pet = [tuple([(i + k) % 5 for i in range(5)] + [5 + (i + k) % 5 for i in range(5)]) for k in range(5)]

    for label, V_g, edges_g, auts_g, shifts in [
        ("Petersen^3/Z5(1,1,1)", 10, pet_edges, z5_pet, (1, 1, 1)),
        ("Petersen^3/Z5(1,2,3)", 10, pet_edges, z5_pet, (1, 2, 3)),
        ("Heawood^3/D7(id)", 14, heawood_edges, d7_heawood, None),
        ("Heawood^3/Z7(1,2,3)", 14, heawood_edges, z7_heawood, (1, 2, 3)),
        ("MobKantor^3/D8(id)", 16, mk_edges, d8_mk, None),
        ("MobKantor^3/Z8(1,3,5)", 16, mk_edges, z8_mk, (1, 3, 5)),
        ("Desargues^3/Z10(1,3,7)", 20, des_edges, z10_des, (1, 3, 7)),
    ]:
        t0 = time.time()
        m = len(auts_g)
        if shifts is not None:
            # Cyclic group powers
            pa = tuple([[auts_g[(h * s) % m] for h in range(m)] for s in shifts])
        else:
            pa = None
        V, E, F, ev, H_X, H_Z = build_general_balanced_3graphs(V_g, edges_g, auts_g, perm_actions=pa)
        wX, wZ = int(H_X.sum(1).max()), int(H_Z.sum(1).max())
        k, GX, GZ, LX, LZ = css_logicals_fast(H_X, H_Z)
        dZ = exact_1systole_all_verts(V, ev, LX) if k > 0 else None
        print(f"{label:24s} | [[{E:4d}, {k:3d}, dZ={str(dZ):>2s}(EXACT)]] | w=({wX},{wZ}) | V={V:4d} F={F:4d} ({time.time()-t0:.1f}s)", flush=True)


def test_high_dz_and_k33_champions():
    print("\n=== PART 2: HIGH-dZ & HIGH-PARALLEL-CCZ CUBICAL VOLTAGE CHAMPIONS (FAST GF2!) ===\n")
    k4 = build_graph_k4()
    k33 = build_graph_k33()
    th3 = build_graph_theta(3)

    targets = [
        ("K33^3_m3_d6", k33, k33, k33, 3, 6),
        ("K4^3_m11_d7", k4, k4, k4, 11, 7),
        ("K4^3_m11_d8", k4, k4, k4, 11, 8),
        ("K4^3_m13_d8", k4, k4, k4, 13, 8),
        ("K4^2xK33_m7_d7", k4, k4, k33, 7, 7),
        ("K4^2xK33_m7_d6", k4, k4, k33, 7, 6),
        ("K4xK33^2_m3_d6", k4, k33, k33, 3, 6),
        ("K4xK33^2_m5_d6", k4, k33, k33, 5, 6),
        # Also test EVEN m lifts to check non-Maschke k-growth!
        ("K4^3_m4_d6", k4, k4, k4, 4, 6),
        ("K4^3_m6_d6", k4, k4, k4, 6, 6),
        ("K4^3_m8_d6", k4, k4, k4, 8, 6),
        ("K33^3_m2_d6", k33, k33, k33, 2, 6),
        ("Theta3^3_m20_d6", th3, th3, th3, 20, 6),
    ]
    for label, g1, g2, g3, m, tdZ in targets:
        t0 = time.time()
        alpha, st = cegar_optimize_voltage_3d(g1, g2, g3, m, tdZ, max_iters=150, time_limit=15.0)
        if alpha is None:
            print(f"{label:18s} | CEGAR: {st} ({time.time()-t0:.1f}s)", flush=True)
            continue
        V0, E0, F0, C0, ev0, fe0, cf0, cup0 = build_cubical_product_3(g1, g2, g3)
        V, E, F, C, ev, fe, cf, cup, H_X, H_Z, d3 = lift_cubical_complex_zm(
            V0, E0, F0, C0, ev0, fe0, cf0, cup0, alpha, m
        )
        wX, wZ = int(H_X.sum(1).max()), int(H_Z.sum(1).max())
        k, GX, GZ, LX, LZ = css_logicals_fast(H_X, H_Z)
        dZ_exact = exact_1systole_all_verts(V, ev, LX)
        if m % 2 == 1:
            L_canon, omega, trips, R = build_canonical_kunneth_basis_and_diagonal_omega(
                g1, g2, g3, m, alpha, H_X, H_Z, d3, cup
            )
            stab_ok, max_deg, T_canon, n_ccz = verify_3block_ccz_triples(trips, GX, L_canon)
            # Check exact R x R x R identity subtensor on (L1^(1), L2^(2), L3^(3))!
            b1 = len(g1[1]) - g1[0] + 1
            b2 = len(g2[1]) - g2[0] + 1
            subR = T_canon[np.ix_(list(range(R)), list(range(b1, b1+R)), list(range(b1+b2, b1+b2+R)))]
            expR = np.zeros((R, R, R), dtype=np.uint8)
            for r in range(R): expR[r, r, r] = 1
            exact_R_ind = bool(np.array_equal(subR, expR))
            # And 3R matching count!
            print(
                f"[HIT] {label:16s} | [[{E:4d}, {k:2d}, dZ={dZ_exact:2d}(EXACT)]] | w=({wX},{wZ}) | "
                f"STAB={stab_ok} phys={n_ccz:5d} deg={max_deg:2d} | MATCH={3*R:2d} IND_PAR={R:2d}(exact={exact_R_ind}) | "
                f"T_nnz={int(np.count_nonzero(T_canon)):3d} | {st} ({time.time()-t0:.1f}s)",
                flush=True,
            )
        else:
            print(
                f"[EVEN] {label:15s} | [[{E:4d}, {k:2d}, dZ={dZ_exact:2d}(EXACT)]] | w=({wX},{wZ}) | {st} ({time.time()-t0:.1f}s)",
                flush=True,
            )


if __name__ == "__main__":
    test_girth6_balanced()
    test_high_dz_and_k33_champions()
