"""
Probe 2: Twisted 3D Color Codes on 3-Tori Z^3 / Lambda (1-BLOCK DEPTH-1 T/T^dagger!!):
  Family 1: Twisted A_3~ (Kuhn / Bitruncated Cubic Honeycomb) 3D Color Codes
    - Exact check weights: w_X = 24 (truncated octahedra!), w_Z = 6 (squares=4, hexagons=6)!
    - Vertices of dual triangulation = Z^3 / Lambda, where Lambda subset L_4 = {(x,y,z) in Z^3 : x+y+z == 0 mod 4}!
    - Qubits = 6 tetrahedra per vertex of Z^3 / Lambda -> n = 6 * [Z^3 : Lambda] = 24 * m (for ANY m >= 2!!)!
    - 100% connected, 4-colorable, bipartite -> EXACT 1-block transversal T/T^dagger!
    - Sweep ALL Hermite Normal Form (HNF) lattices Lambda <= L_4 up to n <= 600 (m = 2..25)
      maximizing exact shortest non-trivial cycle / exact d_Z and d_X!!

  Family 2: Twisted Alternating 5-Tetrahedron Cubic 3D Color Codes (Demicube / Tet-Oct)
    - Vertices = Z^3 / Lambda where Lambda subset (2Z)^3!
    - Qubits = 5 tetrahedra per unit cube -> n = 5 * |Z^3 / Lambda| = 40 * m (for ANY m >= 1!!)!
    - Check weights: half X-checks have weight **8** (!), half have weight **32** (avg w_X = 20!),
      Z-checks have weights **4** (axis edges) and **6** (face diagonals) -> w_Z = 6!!
    - 100% 4-colorable, bipartite -> test exact 1-block transversal T/T^dagger!

  Family 3: Twisted [4,3,4] Coxeter Quotients (w_X = 48, w_Z = 8) on general lattices for comparison.
"""
import os
import sys
import time
import itertools
import numpy as np

PARENT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PARENT)

from stage1_koszul_ccz_probe import gf2_rref, gf2_nullspace, css_logicals
from stage1b_s3_cup_product import exact_css_distance_cpsat


def verify_exact_1block_z8(H_X, H_Z, sigma_sign):
    """
    EXACT 1-block Z_8 stabilizer invariance and logical action verification for
      U = prod_i T_i^{sigma_sign[i]}   (sigma_sign[i] in {+1, -1}).
    Checks ALL THREE exact Z_8 phase polynomial conditions directly on (G_X, L_X):
      1. sum_i sigma_i s_i == 0 mod 8             for ALL s in G_X
      2. sum_i sigma_i (s_i & u_i) == 0 mod 4     for ALL s in G_X, u in ker(H_Z)
      3. sum_i (s_i & u_i & v_i) == 0 mod 2       for ALL s in G_X, u < v in ker(H_Z)
    Returns (k, stab_ok, log_T, log_CS, log_CCZ, G_X, G_Z, L_X, L_Z).
    """
    assert np.all(((H_X @ H_Z.T) & 1) == 0), "CSS orthogonality failed!"
    k, G_X, G_Z, L_X, L_Z = css_logicals(H_X, H_Z)
    if k == 0:
        return 0, True, [], [], [], G_X, G_Z, L_X, L_Z
    ker_Z = np.vstack([G_X, L_X])
    s_sign = np.asarray(sigma_sign, dtype=np.int32)
    nk = ker_Z.shape[0]
    rX = G_X.shape[0]

    # 1. Linear mod 8
    lin = (G_X @ s_sign) % 8
    if np.any(lin != 0):
        return k, False, [], [], [], G_X, G_Z, L_X, L_Z

    # 2. Quadratic mod 4: vectorized!
    # For each s in G_X, (ker_Z & s) @ s_sign % 4
    for i in range(rX):
        s_vec = G_X[i] * s_sign
        q = (ker_Z @ s_vec) % 4
        if np.any(q != 0):
            return k, False, [], [], [], G_X, G_Z, L_X, L_Z

    # 3. Cubic mod 2: for each s in G_X, M_s = ker_Z[:, supp(s)], check (M_s @ M_s.T) & 1 == diag?
    # Wait: (s & u & v).sum() mod 2 = (u_supp @ v_supp) mod 2!!
    # So we just compute G = (M_s @ M_s.T) & 1 and check ALL off-diagonal entries are 0!!
    # Wait: WHAT A MASSIVE SPEEDUP!! O(rX * nk^2 * w_s) with BLAS matmul!!
    for i in range(rX):
        supp = np.flatnonzero(G_X[i])
        if len(supp) == 0:
            continue
        M = ker_Z[:, supp].astype(np.int32)
        G = (M @ M.T) & 1
        np.fill_diagonal(G, 0)
        if np.any(G != 0):
            return k, False, [], [], [], G_X, G_Z, L_X, L_Z

    # Logical Z_8 phase polynomial on basis L_X[0..k-1]:
    #   phase(sum y_a L_a) = sum_a c_lin[a] y_a + sum_{a<b} c_ab y_a y_b + 4 sum_{a<b<c} c_abc y_a y_b y_c mod 8
    # Note exact Clifford-hierarchy classification:
    #   Linear c_lin[a] mod 8: odd {1,3,5,7} = logical T/T^dag; {2,6} = Clifford S/S^dag; {4} = Pauli Z!
    #   Quadratic c_ab mod 8: {2,6} = non-Clifford CS/CS^dag; {4} = Clifford CZ!
    c_lin_mod8 = [int(np.dot(L_X[a], s_sign)) % 8 for a in range(k)]
    c_quad_mod8 = []
    for a, b in itertools.combinations(range(k), 2):
        w_ab = int(np.dot(L_X[a] & L_X[b], s_sign))
        c_ab = (-2 * w_ab) % 8
        if c_ab != 0:
            c_quad_mod8.append((a, b, c_ab))
    log_CCZ = []
    for a, b, c in itertools.combinations(range(k), 3):
        if int((L_X[a] & L_X[b] & L_X[c]).sum()) & 1:
            log_CCZ.append((a, b, c))
    return k, True, c_lin_mod8, c_quad_mod8, log_CCZ, G_X, G_Z, L_X, L_Z


def hnf_lattices_of_det(D):
    """
    Generate all 3x3 integer Hermite Normal Form (upper-triangular) matrices
      [[a, b, c],
       [0, d, e],
       [0, 0, f]]
    with a*d*f = D, 0 <= b < d, 0 <= c < f, 0 <= e < f?
    Wait: standard row-HNF for Z^3 / Lambda (rows are lattice basis vectors):
      [[a, b, c],
       [0, d, e],
       [0, 0, f]]
    with a, d, f >= 1, a*d*f = D, 0 <= b < d? NO: in row-HNF, pivot is a in col 0, d in col 1, f in col 2,
    and entries ABOVE pivots satisfy 0 <= b < d, 0 <= c < f, 0 <= e < f!
    Let's check: any vector (x,y,z) reduces uniquely modulo rows:
      1. reduce x mod a using row 0 -> x' in [0, a-1]
      2. reduce y mod d using row 1 -> y' in [0, d-1]
      3. reduce z mod f using row 2 -> z' in [0, f-1]
    Yes! Distinct row-HNF matrices are in 1-to-1 bijection with ALL sublattices of Z^3 of index D!
    """
    res = []
    for a in range(1, D + 1):
        if D % a != 0:
            continue
        rem = D // a
        for d in range(1, rem + 1):
            if rem % d != 0:
                continue
            f = rem // d
            for b in range(d):
                for c in range(f):
                    for e in range(f):
                        res.append(((a, b, c), (0, d, e), (0, 0, f)))
    return res


def reduce_mod_hnf(v, H):
    """Reduce integer 3-vector v = (x,y,z) modulo row-HNF lattice H = ((a,b,c),(0,d,e),(0,0,f))."""
    (a, b, c), (_, d, e), (_, _, f) = H
    x, y, z = v
    q0 = x // a
    x -= q0 * a; y -= q0 * b; z -= q0 * c
    q1 = y // d
    y -= q1 * d; z -= q1 * e
    q2 = z // f
    z -= q2 * f
    return (x, y, z)


def build_twisted_a3tilde_kuhn(H):
    """
    Build the Twisted A_3~ (Kuhn / Bitruncated Cubic) 3D Color Code on Z^3 / Lambda(H),
    where every row of H satisfies (x + y + z) == 0 mod 4!
    Dual triangulation:
      - Vertices: Z^3 / Lambda(H)  (size V = a*d*f = 4*m). Color of (x,y,z) = (x+y+z) % 4!
      - Tetrahedra (QUBITS): 6 per vertex v, indexed by (v, pi) for pi in S_3:
          vertices of tet(v, pi) are: v, v+e_{pi(0)}, v+e_{pi(0)}+e_{pi(1)}, v+e_0+e_1+e_2!
        Total qubits n = 6 * V = 24 * m!
      - Orientation (bipartition sigma):
        Check! Two tetrahedra sharing a 2-face MUST have opposite sigma!
        Let's determine sigma by BFS on the dual 4-regular graph (guaranteed exact!!).
      - X-checks: 1 per vertex of Z^3 / Lambda(H) (weight 24 = truncated octahedron!).
      - Z-checks: 1 per edge of Kuhn triangulation (7 edges per vertex:
          3 axis edges e0, e1, e2 [weight 6];
          3 face diagonals e0+e1, e0+e2, e1+e2 [weight 4];
          1 body diagonal e0+e1+e2 [weight 6]).
    Returns (H_X, H_Z, sigma_sign, info) or None if degenerate (multiple edges/self-loops/non-bipartite).
    """
    (a, b, c), (_, d, e), (_, _, f) = H
    # Verify 4-colorability condition: all rows have sum == 0 mod 4!
    if (a + b + c) % 4 != 0 or (d + e) % 4 != 0 or f % 4 != 0:
        return None
    V = a * d * f
    # Map vertices (x,y,z) -> idx in 0..V-1
    v_idx = {}
    verts = []
    for x in range(a):
        for y in range(d):
            for z in range(f):
                v_idx[(x, y, z)] = len(verts)
                verts.append((x, y, z))

    E_vecs = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
    perms = list(itertools.permutations((0, 1, 2)))
    n = 6 * V

    # Build tetrahedra vertex sets (each tet has 4 distinct vertices!)
    tets = []
    # Also map each 2-face (sorted tuple of 3 vertex indices) -> list of incident tets (for BFS bipartiteness!)
    face_to_tets = {}
    # And edge -> list of incident tets (for H_Z), vertex -> list of incident tets (for H_X)
    vert_to_tets = [[] for _ in range(V)]
    edge_to_tets = {}

    for vi, (x, y, z) in enumerate(verts):
        for pi_idx, pi in enumerate(perms):
            tid = vi * 6 + pi_idx
            p0 = (x, y, z)
            e0 = E_vecs[pi[0]]
            e1 = E_vecs[pi[1]]
            e2 = E_vecs[pi[2]]
            p1 = (p0[0] + e0[0], p0[1] + e0[1], p0[2] + e0[2])
            p2 = (p1[0] + e1[0], p1[1] + e1[1], p1[2] + e1[2])
            p3 = (p2[0] + e2[0], p2[1] + e2[1], p2[2] + e2[2])
            vs = [v_idx[reduce_mod_hnf(p, H)] for p in (p0, p1, p2, p3)]
            if len(set(vs)) != 4:
                return None  # degenerate simplex!
            tets.append(vs)
            for u in vs:
                vert_to_tets[u].append(tid)
            for u1, u2 in itertools.combinations(vs, 2):
                ekey = (u1, u2) if u1 < u2 else (u2, u1)
                edge_to_tets.setdefault(ekey, []).append(tid)
            for f_vs in itertools.combinations(vs, 3):
                fkey = tuple(sorted(f_vs))
                face_to_tets.setdefault(fkey, []).append(tid)

    # Check manifold / 2-tets-per-face and bipartiteness via BFS!
    adj = [[] for _ in range(n)]
    for fkey, ts in face_to_tets.items():
        if len(ts) != 2:
            return None  # non-manifold (collapsed faces)!
        u, v = ts
        adj[u].append(v)
        adj[v].append(u)

    color = [-1] * n
    color[0] = 0
    q = [0]
    while q:
        u = q.pop(0)
        for v in adj[u]:
            if color[v] == -1:
                color[v] = color[u] ^ 1
                q.append(v)
            elif color[v] == color[u]:
                return None  # not bipartite!
    if any(c == -1 for c in color):
        return None  # disconnected!

    sigma_sign = np.array([1 if c == 0 else -1 for c in color], dtype=np.int32)

    H_X = np.zeros((V, n), dtype=np.uint8)
    for vi, ts in enumerate(vert_to_tets):
        H_X[vi, ts] = 1
    z_list = list(edge_to_tets.values())
    H_Z = np.zeros((len(z_list), n), dtype=np.uint8)
    for zi, ts in enumerate(z_list):
        H_Z[zi, ts] = 1

    wX_set = sorted(set(int(r.sum()) for r in H_X))
    wZ_set = sorted(set(int(r.sum()) for r in H_Z))
    return H_X, H_Z, sigma_sign, {"n": n, "V": V, "wX": max(wX_set), "wZ": max(wZ_set), "wX_set": wX_set, "wZ_set": wZ_set}


def build_twisted_5tet_cubic(H):
    """
    Build the Twisted Alternating 5-Tetrahedron Cubic 3D Color Code on Z^3 / Lambda(H),
    where every row of H is in (2Z)^3!
    - Vertices: Z^3 / Lambda(H), size V = a*d*f = 8 * m.
    - Unit cubes: 1 per vertex v=(x,y,z). Each cube split into 5 tetrahedra (alternating by (x+y+z)%2)!
      Total qubits n = 5 * V = 40 * m!
    - 4-coloring of vertices:
      Parity-0 (x+y+z even) -> (x%2, y%2, z%2) in {(0,0,0), (1,1,0), (1,0,1), (0,1,1)} -> colors 0,1,2,3!
      Parity-1 (x+y+z odd) -> complement of its parity-0 neighbors -> colors 0,1,2,3!
    - X-checks: weight 8 (parity-1 vertices) and weight 32 (parity-0 vertices)!
    - Z-checks: weight 4 (axis edges) and weight 6 (face diagonals)!
    """
    (a, b, c), (_, d, e), (_, _, f) = H
    if any(x % 2 != 0 for x in (a, b, c, d, e, f)):
        return None
    V = a * d * f
    v_idx = {}
    verts = []
    for x in range(a):
        for y in range(d):
            for z in range(f):
                v_idx[(x, y, z)] = len(verts)
                verts.append((x, y, z))

    # For cube with parity p = (x+y+z)%2 == 0:
    # Even corners (relative to (x,y,z)): (0,0,0), (1,1,0), (1,0,1), (0,1,1) -> central tet!
    # Odd corners: (1,0,0), (0,1,0), (0,0,1), (1,1,1) -> 4 corner tets!
    tets_even = [
        [(0,0,0), (1,1,0), (1,0,1), (0,1,1)],  # central
        [(1,0,0), (0,0,0), (1,1,0), (1,0,1)],  # corner (1,0,0)
        [(0,1,0), (0,0,0), (1,1,0), (0,1,1)],  # corner (0,1,0)
        [(0,0,1), (0,0,0), (1,0,1), (0,1,1)],  # corner (0,0,1)
        [(1,1,1), (1,1,0), (1,0,1), (0,1,1)],  # corner (1,1,1)
    ]
    # For cube with parity p = (x+y+z)%2 == 1:
    # Central tet uses the OTHER 4 corners: (1,0,0), (0,1,0), (0,0,1), (1,1,1) (which are parity-0 globally!)
    tets_odd = [
        [(1,0,0), (0,1,0), (0,0,1), (1,1,1)],  # central
        [(0,0,0), (1,0,0), (0,1,0), (0,0,1)],  # corner (0,0,0)
        [(1,1,0), (1,0,0), (0,1,0), (1,1,1)],  # corner (1,1,0)
        [(1,0,1), (1,0,0), (0,0,1), (1,1,1)],  # corner (1,0,1)
        [(0,1,1), (0,1,0), (0,0,1), (1,1,1)],  # corner (0,1,1)
    ]

    n = 5 * V
    vert_to_tets = [[] for _ in range(V)]
    edge_to_tets = {}
    face_to_tets = {}

    for vi, (x, y, z) in enumerate(verts):
        tpl = tets_even if ((x + y + z) & 1) == 0 else tets_odd
        for ti, rel_pts in enumerate(tpl):
            tid = vi * 5 + ti
            vs = [v_idx[reduce_mod_hnf((x + dx, y + dy, z + dz), H)] for (dx, dy, dz) in rel_pts]
            if len(set(vs)) != 4:
                return None
            for u in vs:
                vert_to_tets[u].append(tid)
            for u1, u2 in itertools.combinations(vs, 2):
                ekey = (u1, u2) if u1 < u2 else (u2, u1)
                edge_to_tets.setdefault(ekey, []).append(tid)
            for f_vs in itertools.combinations(vs, 3):
                fkey = tuple(sorted(f_vs))
                face_to_tets.setdefault(fkey, []).append(tid)

    adj = [[] for _ in range(n)]
    for fkey, ts in face_to_tets.items():
        if len(ts) != 2:
            return None
        u, v = ts
        adj[u].append(v)
        adj[v].append(u)

    color = [-1] * n
    color[0] = 0
    q = [0]
    while q:
        u = q.pop(0)
        for v in adj[u]:
            if color[v] == -1:
                color[v] = color[u] ^ 1
                q.append(v)
            elif color[v] == color[u]:
                return None
    if any(c == -1 for c in color):
        return None

    sigma_sign = np.array([1 if c == 0 else -1 for c in color], dtype=np.int32)
    H_X = np.zeros((V, n), dtype=np.uint8)
    for vi, ts in enumerate(vert_to_tets):
        H_X[vi, ts] = 1
    z_list = list(edge_to_tets.values())
    H_Z = np.zeros((len(z_list), n), dtype=np.uint8)
    for zi, ts in enumerate(z_list):
        H_Z[zi, ts] = 1
    wX_set = sorted(set(int(r.sum()) for r in H_X))
    wZ_set = sorted(set(int(r.sum()) for r in H_Z))
    return H_X, H_Z, sigma_sign, {"n": n, "V": V, "wX": max(wX_set), "wZ": max(wZ_set), "wX_set": wX_set, "wZ_set": wZ_set}


_COEFFS_GRID = np.array(
    [[c0, c1, c2] for c0 in range(-3, 4) for c1 in range(-3, 4) for c2 in range(-3, 4) if (c0 or c1 or c2)],
    dtype=np.int32,
)

def fast_lattice_dZ_proxy(H, mode="kuhn"):
    """Vectorized shortest nonzero lattice vector (L1, Linf) in Lambda(H)."""
    B = np.array(H, dtype=np.int32)
    V = _COEFFS_GRID @ B
    l1 = int(np.abs(V).sum(axis=1).min())
    linf = int(np.abs(V).max(axis=1).min())
    return l1, linf


def max_disjoint_ccz_triples(triples):
    """Exact max number of pairwise vertex-disjoint triples (backtracking)."""
    best = [0]
    def bt(idx, used, cnt):
        if cnt > best[0]:
            best[0] = cnt
        if cnt + (len(triples) - idx) <= best[0]:
            return
        for i in range(idx, len(triples)):
            a, b, c = triples[i]
            if a not in used and b not in used and c not in used:
                used.add(a); used.add(b); used.add(c)
                bt(i + 1, used, cnt + 1)
                used.remove(a); used.remove(b); used.remove(c)
    bt(0, set(), 0)
    return best[0]


if __name__ == "__main__":
    print("=== PROBE 2: TWISTED A_3~ (wX=24, wZ=6) & 5-TET CUBIC (wX=8/32, wZ=6) 1-BLOCK 3D COLOR CODES ===")

    print("\n--- FAMILY 1: TWISTED A_3~ (KUHN / BITRUNCATED CUBIC, wX=24, wZ=6) ---")
    # Sweep index D = 4*m for m = 2..16 (n = 48..384) and selected higher m = 18, 20, 24 (n = 432, 480, 576)
    best_by_dZ = {}
    for m in [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 16, 20, 24]:
        D = 4 * m
        n_target = 24 * m
        hnfs = hnf_lattices_of_det(D)
        # Filter to valid 4-colorable lattices (row sums == 0 mod 4)
        valid_hnfs = [H for H in hnfs if (H[0][0]+H[0][1]+H[0][2])%4==0 and (H[1][1]+H[1][2])%4==0 and H[2][2]%4==0]
        # Rank by shortest lattice vector (best_l1, best_linf) descending!
        scored = []
        for H in valid_hnfs:
            l1, linf = fast_lattice_dZ_proxy(H)
            scored.append((l1, linf, H))
        scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
        # Test top 5 distinct (l1, linf) candidates (up to 6 candidates per m)!
        tested = 0
        best_for_m = None
        for l1, linf, H in scored[:12]:
            built = build_twisted_a3tilde_kuhn(H)
            if built is None:
                continue
            H_X, H_Z, sigma_sign, info = built
            k, stab_ok, log_T, log_CS, log_CCZ, G_X, G_Z, L_X, L_Z = verify_exact_1block_z8(H_X, H_Z, sigma_sign)
            if k == 0 or not stab_ok or (len(log_CCZ) == 0 and all(t == 0 for t in log_T)):
                continue
            # Fast CP-SAT for dZ!
            dZ, optZ = exact_css_distance_cpsat(H_X, L_X, time_limit=5.0)
            tested += 1
            if best_for_m is None or (dZ or 0) > (best_for_m[0] or 0):
                best_for_m = (dZ, optZ, H, l1, linf, info, k, stab_ok, log_T, log_CS, log_CCZ, H_X, H_Z, L_X, L_Z)
            if tested >= 4:
                break
        if best_for_m is not None:
            dZ, optZ, H, l1, linf, info, k, stab_ok, log_T, log_CS, log_CCZ, H_X, H_Z, L_X, L_Z = best_for_m
            dX, optX = exact_css_distance_cpsat(H_Z, L_Z, time_limit=6.0)
            par_ccz = max_disjoint_ccz_triples(log_CCZ)
            print(f"  m={m:2d} (n={info['n']:3d}, k={k}, wX={info['wX']}, wZ={info['wZ']}) | H={H} (l1={l1},linf={linf}) | dZ={dZ}{'' if optZ else '?'}, dX={dX}{'' if optX else '?'} | Z8_ok={stab_ok}, #CCZ={len(log_CCZ)}, max_par_CCZ={par_ccz}")
            if dZ is not None and (dZ not in best_by_dZ or info["n"] < best_by_dZ[dZ][0]):
                best_by_dZ[dZ] = (info["n"], H, dZ, optZ, dX, optX, k, len(log_CCZ), par_ccz)
        else:
            print(f"  m={m:2d} (n={n_target:3d}): no valid non-degenerate lattice in top candidates (valid_hnfs={len(valid_hnfs)})")

    print("\n--- FAMILY 2: TWISTED ALTERNATING 5-TET CUBIC (wX={8,32}, wZ={4,6}) ---")
    for m in [1, 2, 3, 4, 5, 6, 8, 10, 12]:
        D = 8 * m
        hnfs = hnf_lattices_of_det(D)
        valid_hnfs = [H for H in hnfs if all(x % 2 == 0 for row in H for x in row)]
        scored = []
        for H in valid_hnfs:
            l1, linf = fast_lattice_dZ_proxy(H)
            scored.append((l1, linf, H))
        scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
        tested = 0
        best_for_m = None
        for l1, linf, H in scored[:12]:
            built = build_twisted_5tet_cubic(H)
            if built is None:
                continue
            H_X, H_Z, sigma_sign, info = built
            k, stab_ok, log_T, log_CS, log_CCZ, G_X, G_Z, L_X, L_Z = verify_exact_1block_z8(H_X, H_Z, sigma_sign)
            if k == 0 or not stab_ok or (len(log_CCZ) == 0 and all(t == 0 for t in log_T)):
                continue
            dZ, optZ = exact_css_distance_cpsat(H_X, L_X, time_limit=5.0)
            tested += 1
            if best_for_m is None or (dZ or 0) > (best_for_m[0] or 0):
                best_for_m = (dZ, optZ, H, l1, linf, info, k, stab_ok, log_T, log_CS, log_CCZ, H_X, H_Z, L_X, L_Z)
            if tested >= 4:
                break
        if best_for_m is not None:
            dZ, optZ, H, l1, linf, info, k, stab_ok, log_T, log_CS, log_CCZ, H_X, H_Z, L_X, L_Z = best_for_m
            dX, optX = exact_css_distance_cpsat(H_Z, L_Z, time_limit=6.0)
            par_ccz = max_disjoint_ccz_triples(log_CCZ)
            print(f"  m={m:2d} (n={info['n']:3d}, k={k}, wX={info['wX_set']}, wZ={info['wZ_set']}) | H={H} (l1={l1}) | dZ={dZ}{'' if optZ else '?'}, dX={dX}{'' if optX else '?'} | Z8_ok={stab_ok}, #CCZ={len(log_CCZ)}, max_par_CCZ={par_ccz}")
        else:
            print(f"  m={m:2d} (n={40*m:3d}): no valid non-degenerate lattice in top candidates (valid_hnfs={len(valid_hnfs)})")
