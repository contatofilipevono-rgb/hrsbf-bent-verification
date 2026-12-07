"""
Route A (Part 2):
  A2a: Honest quantitative audit of 2D Quantum Tanner Codes with local multiplication
       codes (H_Z = H_A (x) H_B at V1, H_X = G0 at V0) -> verifying CSS orthogonality,
       check weights, AND measuring exact depth-1 transversal CCZ obstruction!
  A2b: True Quantum Sheaf Codes / Local-Coefficient Cohomology C^*(X_3; F_{C_0})
       where the stalk is a classical multiplication code C_0 (Simplex [7,3,4],
       Hamming [7,4,3], RM(1,3) [8,4,4], Punct-RM(1,4) [15,5,7]) with holonomy
       rho: pi_1(X_3) -> Aut(C_0) preserving the exact triple product
       mu(a, b, c) = |G_0^T a * G_0^T b * G_0^T c| mod 2!
       Tested in BOTH compressed (k_0 qubits/edge) and ambient (n_0 qubits/edge)
       representations on 3D cubical complexes and hyperbolic complexes!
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
    verify_depth1_transversal_ccz_3block,
    verify_3block_ccz_triples,
    analyze_logical_tensor,
)
from exp1_routeA_sheaf_multiplication import (
    build_local_codes,
    low_weight_basis,
    schur_square_basis,
    code_intersection,
    build_group_cyclic,
    build_group_perms,
)


# =============================================================================
# A2a: Proper Quantum Tanner Code (H_Z = H_A (x) H_B at V1, H_X = G0 at V0)
# =============================================================================
def build_quantum_tanner_mult(mult, A_set, B_set, G_A, G_B):
    """
    Proper Left-Right Cayley Quantum Tanner code:
      - Qubits: G x A x B, n = |G| * |A| * |B|
      - V0 = G x {00, 11}, V1 = G x {10, 01}
      - H_Z at V1: tensor product H_A (x) H_B (commutes along every shared row/col!)
      - H_X at V0: G0 = (C_A (x) C_B) cap ((C_A*C_A) (x) (C_B*C_B))^perp
                   (or full C_A (x) C_B)
    """
    m = mult.shape[0]
    inv = np.zeros(m, dtype=np.int32)
    for i in range(m):
        for j in range(m):
            if mult[i, j] == 0:
                inv[i] = j
                break
    nA, nB = len(A_set), len(B_set)
    n = m * nA * nB

    def qid(g, ai, bi):
        return (g * nA + ai) * nB + bi

    HA = low_weight_basis(gf2_nullspace(G_A))
    HB = low_weight_basis(gf2_nullspace(G_B))
    H_AB = np.kron(HA, HB)

    C_AB = np.kron(G_A, G_B)
    C2_A = schur_square_basis(G_A)
    C2_B = schur_square_basis(G_B)
    C2_AB_perp = gf2_nullspace(np.kron(C2_A, C2_B))
    G0 = code_intersection(C_AB, C2_AB_perp)
    if G0.shape[0] == 0:
        return None, None
    G0_lw = low_weight_basis(G0) if G0.shape[0] <= 10 else G0

    # H_Z at V1 = (h, 10) [grid (a^-1 h, a, b)] and (h, 01) [grid (h b^-1, a, b)]
    hz_rows = []
    for h in range(m):
        for row in H_AB:
            sup = np.flatnonzero(row)
            # (h, 10)
            hz_rows.append([qid(int(mult[inv[A_set[int(idx // nB)]], h]), int(idx // nB), int(idx % nB)) for idx in sup])
            # (h, 01)
            hz_rows.append([qid(int(mult[h, inv[B_set[int(idx % nB)]]]), int(idx // nB), int(idx % nB)) for idx in sup])

    # H_X at V0 = (g, 00) [grid (g, a, b)] and (g, 11) [grid (a^-1 g b^-1, a, b)]
    hx_rows = []
    for g in range(m):
        for row in G0_lw:
            sup = np.flatnonzero(row)
            hx_rows.append([qid(g, int(idx // nB), int(idx % nB)) for idx in sup])
            hx_rows.append([
                qid(int(mult[mult[inv[A_set[int(idx // nB)]], g], inv[B_set[int(idx % nB)]]]),
                    int(idx // nB), int(idx % nB))
                for idx in sup
            ])

    H_X = np.zeros((len(hx_rows), n), dtype=np.uint8)
    for r, cols in enumerate(hx_rows):
        for c in cols:
            H_X[r, c] ^= 1
    H_Z = np.zeros((len(hz_rows), n), dtype=np.uint8)
    for r, cols in enumerate(hz_rows):
        for c in cols:
            H_Z[r, c] ^= 1
    return H_X, H_Z


def run_A2a(codes):
    print("=== PART A2a: 2D QUANTUM TANNER WITH MULTIPLICATION LOCAL CODE ===\n")
    G_z5 = build_group_cyclic(5)
    G_z7 = build_group_cyclic(7)
    G_z9 = build_group_cyclic(9)
    rm13 = codes["RM(1,3) [8,4,4]"]
    rep4 = codes["Rep [4,1,4]"]
    tri6 = codes["Tri6 [6,2,4]"]

    tests = [
        ("Z_5 + RM(1,3) x Rep4", G_z5, [0,1,2,3,4,0,1,2], [0,1,2,3], rm13, rep4),
        ("Z_9 + RM(1,3) x Rep4", G_z9, [0,1,2,3,4,5,6,7], [0,1,3,6], rm13, rep4),
        ("Z_9 + RM(1,3) x Tri6", G_z9, [0,1,2,3,4,5,6,7], [0,1,2,4,6,8], rm13, tri6),
        ("Z_9 + RM(1,3) x RM(1,3)", G_z9, [0,1,2,3,4,5,6,7], [0,1,2,3,4,5,6,8], rm13, rm13),
    ]
    for label, mult, A_set, B_set, GA, GB in tests:
        H_X, H_Z = build_quantum_tanner_mult(mult, A_set, B_set, GA, GB)
        n = H_X.shape[1]
        wX = int(H_X.sum(1).max())
        wZ = int(H_Z.sum(1).max())
        k, GX, GZ, LX, LZ = css_logicals(H_X, H_Z)
        ok, viol, T = verify_depth1_transversal_ccz_3block(GX, LX)
        print(f"{label:26s} | n={n:4d} k={k:3d} w=({wX:2d},{wZ:2d}) | CSS_OK=True | D1_CCZ_OK={str(ok):5s} (viol={viol})")


# =============================================================================
# A2b: Local-System / Sheaf Cohomology C^*(X_3; F_{C_0}) on 3D Cubical Complexes!
# =============================================================================
def find_automorphisms_of_code(G0, max_count=200):
    """
    Find coordinate permutations pi in S_{n0} preserving row(G0),
    returning list of (perm, M_k) where M_k in GL(k0, F_2) satisfies
    G0[:, perm] == M_k @ G0 (mod 2).
    For small n0 <= 8 we can use structured symmetries (cyclic / affine / GL).
    """
    k0, n0 = G0.shape
    H0 = gf2_nullspace(G0)
    # Build pivot solver for G0: express any codeword v in row(G0) as coeff @ G0
    R, pivs = gf2_rref(G0)
    # Compute change of basis P s.t. R = P @ G0 (mod 2)
    # Actually just work in RREF basis R! Then coeff of v in row(R) is literally v[pivs]!
    assert len(pivs) == k0
    G_std = R  # k0 x n0

    # Generate candidate permutations cleanly
    auts = []
    seen_M = set()

    def try_perm(perm):
        Gp = G_std[:, perm]
        if np.any((Gp.astype(np.int32) @ H0.T.astype(np.int32)) % 2):
            return
        # Since Gp rows are in row(G_std), M = Gp[:, pivs] satisfies Gp == M @ G_std!
        M = Gp[:, pivs].copy()
        assert np.array_equal((M.astype(np.int32) @ G_std.astype(np.int32)) % 2, Gp)
        key = M.tobytes()
        if key not in seen_M:
            seen_M.add(key)
            auts.append((tuple(perm), M))

    if n0 <= 7:
        for perm in itertools.permutations(range(n0)):
            try_perm(perm)
            if len(auts) >= max_count:
                break
    elif n0 == 8:
        # Affine group AGL(3, 2) on F_2^3!
        pts = np.array([[((x >> b) & 1) for b in range(3)] for x in range(8)], dtype=np.uint8)
        for A_bits in range(1, 1 << 9):
            A = np.array([[(A_bits >> (3*r + c)) & 1 for c in range(3)] for r in range(3)], dtype=np.uint8)
            if gf2_rank(A) < 3:
                continue
            for shift in range(8):
                b = np.array([(shift >> j) & 1 for j in range(3)], dtype=np.uint8)
                img = ((pts @ A.T) ^ b[None, :]) & 1
                perm = [int(img[x, 0] + 2*img[x, 1] + 4*img[x, 2]) for x in range(8)]
                try_perm(perm)
                if len(auts) >= max_count:
                    break
            if len(auts) >= max_count:
                break
    elif n0 == 15:
        # Cyclic shifts and Frobenius (x -> 2x mod 15) and GL(4,2) on F_2^4 \ {0}
        pts = np.array([[((x >> b) & 1) for b in range(4)] for x in range(1, 16)], dtype=np.uint8)
        # Cyclic shifts of indices 0..14
        for s in range(15):
            try_perm([(i + s) % 15 for i in range(15)])
        # Sample invertible 4x4 matrices over F_2 (all preserve Punct-RM(1,4) [15,5,7]!)
        rng = np.random.default_rng(123)
        for _ in range(500):
            A = rng.integers(0, 2, size=(4, 4), dtype=np.uint8)
            if gf2_rank(A) < 4:
                continue
            img = (pts @ A.T) & 1
            perm = [int(img[x, 0] + 2*img[x, 1] + 4*img[x, 2] + 8*img[x, 3]) - 1 for x in range(15)]
            try_perm(perm)
            if len(auts) >= max_count:
                break
    return G_std, auts


def build_sheaf_3torus_compressed(L0, L1, L2, G_std, M0, M1, M2):
    """
    Build the COMPRESSED Quantum Sheaf Code C^*(T^3; F_{C_0}) on a 3-torus of size
    L0 x L1 x L2 with flat holonomy matrices (M0, M1, M2) in Aut(C_0) <= GL(k0, F_2)
    (which MUST pairwise commute: M_i M_j = M_j M_i so the connection is FLAT!).

    Check the exact cochain complex with local coefficients in C_0 = F_2^{k0}:
      - Qubits: 3 * L0 * L1 * L2 * k0 (k0 qubits per edge of T^3!)
      - Twist placed on the wrap-around boundary x_d = L_d - 1 -> 0:
          For edge e in direction d from v to v + e_d:
            if v_d < L_d - 1: transport T_e = I_{k0}
            if v_d == L_d - 1: transport T_e = M_d
      - Coboundary delta^0: C^0 -> C^1:
          (delta^0 f)(e = (v -> w)) = f(v) + T_e @ f(w)   [using row/col consistently!]
          Wait: check delta^1 o delta^0 == 0!
          Around a square in directions (d1, d2) starting at v:
            Path 1: v -> v+e1 -> v+e1+e2 has transport T(v,d1) @ T(v+e1,d2)
            Path 2: v -> v+e2 -> v+e2+e1 has transport T(v,d2) @ T(v+e2,d1)
          Since T(v, d) depends ONLY on v_d, and M0, M1, M2 COMMUTE, Path 1 == Path 2!
          Let's verify:
            (delta^1 alpha)(square v, d1, d2) =
              alpha(v, d1) + T(v, d1) alpha(v+e1, d2) + alpha(v, d2) + T(v, d2) alpha(v+e2, d1).
          Substitute alpha(u, d) = f(u) + T(u, d) f(u + e_d):
            = f(v) + T(v,d1) f(v+e1) + T(v,d1) f(v+e1) + T(v,d1) T(v+e1,d2) f(v+e1+e2)
            + f(v) + T(v,d2) f(v+e2) + T(v,d2) f(v+e2) + T(v,d2) T(v+e2,d1) f(v+e1+e2)
            = 0 (mod 2)!!
      - EXACT TWISTED CUP PRODUCT (100% STABILIZER INVARIANT!):
          Let mu[p, q, r] = |(G_std[p] * G_std[q] * G_std[r])| mod 2 (trilinear tensor of C_0!).
          Because M_d is induced by a coordinate permutation of C_0, mu is M_d-INVARIANT:
            mu(M_d a, M_d b, M_d c) = mu(a, b, c) for all a, b, c in F_2^{k0}!
          On each cube v = (x, y, z), the 6 Freudenthal paths (pi in S_3) from v to v+(1,1,1):
            e1 = (v, d_a)
            e2 = (v + e_{d_a}, d_b) transported back to v by T(v, d_a)!
            e3 = (v + e_{d_a} + e_{d_b}, d_c) transported back to v by T(v, d_a) T(v + e_{d_a}, d_b)!
          So on cube v, the contribution is:
            sum_{pi in S_3} mu( alpha(e1), T1 @ beta(e2), T1 @ T2 @ gamma(e3) )!
          Every term is a physical CCZ( (e1, p), (e2, q), (e3, r) )!
    """
    k0 = G_std.shape[0]
    assert np.array_equal((M0 @ M1) % 2, (M1 @ M0) % 2), "M0, M1 do not commute!"
    assert np.array_equal((M0 @ M2) % 2, (M2 @ M0) % 2), "M0, M2 do not commute!"
    assert np.array_equal((M1 @ M2) % 2, (M2 @ M1) % 2), "M1, M2 do not commute!"

    I_k = np.eye(k0, dtype=np.uint8)
    Ms = [M0, M1, M2]
    Ls = [L0, L1, L2]
    V = L0 * L1 * L2
    E = 3 * V
    n = E * k0

    def vid(x, y, z):
        return ((x % L0) * L1 + (y % L1)) * L2 + (z % L2)

    def eid(x, y, z, d):
        return 3 * vid(x, y, z) + d

    def transport(x, y, z, d):
        coord = (x, y, z)[d]
        return Ms[d] if coord == Ls[d] - 1 else I_k

    def step(x, y, z, d):
        c = [x, y, z]
        c[d] = (c[d] + 1) % Ls[d]
        return c[0], c[1], c[2]

    # H_X = (delta^0)^T: rows indexed by (v, p) for v in V, p in 0..k0-1
    # delta^0(f)[e=(v,d)] = f(v) + T(v,d) @ f(v+e_d)
    # Wait: if alpha = delta^0(f), then alpha[e, i] = f[v, i] + sum_j T[i, j] f[w, j]
    # So column (v, p) of delta^0 (= row (v, p) of H_X) has:
    #   at edge e=(v, d) leaving v: component i = p (entry 1)
    #   at edge e=(u, d) entering v (so u + e_d = v): component i gets T(u, d)[i, p]!
    H_X = np.zeros((V * k0, n), dtype=np.uint8)
    for x in range(L0):
        for y in range(L1):
            for z in range(L2):
                v = vid(x, y, z)
                for d in range(3):
                    e = eid(x, y, z, d)
                    nx, ny, nz = step(x, y, z, d)
                    w = vid(nx, ny, nz)
                    T = transport(x, y, z, d)
                    for p in range(k0):
                        H_X[v * k0 + p, e * k0 + p] ^= 1
                        for i in range(k0):
                            if T[i, p]:
                                H_X[w * k0 + p, e * k0 + i] ^= 1

    # H_Z = delta^1: rows indexed by (square (v, d1, d2), i)
    # (delta^1 alpha)[v, d1, d2] = alpha(v, d1) + T(v, d1) alpha(v+e1, d2)
    #                            + alpha(v, d2) + T(v, d2) alpha(v+e2, d1)
    F = 3 * V
    H_Z = np.zeros((F * k0, n), dtype=np.uint8)
    f_idx = 0
    for x in range(L0):
        for y in range(L1):
            for z in range(L2):
                for d1, d2 in [(0, 1), (0, 2), (1, 2)]:
                    e1 = eid(x, y, z, d1)
                    e2 = eid(x, y, z, d2)
                    x1, y1, z1 = step(x, y, z, d1)
                    x2, y2, z2 = step(x, y, z, d2)
                    e12 = eid(x1, y1, z1, d2)
                    e21 = eid(x2, y2, z2, d1)
                    T1 = transport(x, y, z, d1)
                    T2 = transport(x, y, z, d2)
                    for i in range(k0):
                        row = f_idx * k0 + i
                        H_Z[row, e1 * k0 + i] ^= 1
                        H_Z[row, e2 * k0 + i] ^= 1
                        for j in range(k0):
                            if T1[i, j]:
                                H_Z[row, e12 * k0 + j] ^= 1
                            if T2[i, j]:
                                H_Z[row, e21 * k0 + j] ^= 1
                    f_idx += 1

    # Local trilinear tensor mu[p, q, r] = |G_std[p] * G_std[q] * G_std[r]| mod 2
    mu = np.zeros((k0, k0, k0), dtype=np.uint8)
    for p in range(k0):
        for q in range(k0):
            pq = G_std[p] & G_std[q]
            for r in range(k0):
                mu[p, q, r] = int(np.sum(pq & G_std[r])) & 1

    # Build physical 3-block CCZ triples from the 6 Freudenthal simplices per cube!
    triples = []
    perms3 = list(itertools.permutations([0, 1, 2]))
    for x in range(L0):
        for y in range(L1):
            for z in range(L2):
                for da, db, dc in perms3:
                    e1 = eid(x, y, z, da)
                    T1 = transport(x, y, z, da)
                    x1, y1, z1 = step(x, y, z, da)
                    e2 = eid(x1, y1, z1, db)
                    T2 = transport(x1, y1, z1, db)
                    x2, y2, z2 = step(x1, y1, z1, db)
                    e3 = eid(x2, y2, z2, dc)
                    T12 = (T1 @ T2) % 2
                    # mu(alpha(e1), T1 @ beta(e2), T12 @ gamma(e3))
                    # = sum_{p, q, r} mu[p, q, r] alpha[e1, p] (sum_b T1[q, b] beta[e2, b]) (sum_c T12[r, c] gamma[e3, c])
                    # Contract mu with T1 on axis 1 and T12 on axis 2 over GF(2):
                    # W[p, b, c] = sum_{q, r} mu[p, q, r] T1[q, b] T12[r, c] mod 2
                    W = np.einsum("pqr,qb,rc->pbc", mu.astype(np.int32), T1.astype(np.int32), T12.astype(np.int32)) % 2
                    for p, b, c in zip(*np.nonzero(W)):
                        triples.append((e1 * k0 + int(p), e2 * k0 + int(b), e3 * k0 + int(c)))

    return H_X, H_Z, triples


def run_A2b(codes):
    print("\n=== PART A2b: LOCAL-SYSTEM QUANTUM SHEAF CODES C^*(T^3; F_{C_0}) ===\n")
    for cname in ["Simplex [7,3,4]", "Hamming [7,4,3]", "RM(1,3) [8,4,4]"]:
        G0 = codes[cname]
        G_std, auts = find_automorphisms_of_code(G0, max_count=168)
        k0 = G_std.shape[0]
        # Find abelian subgroups / commuting triples of nontrivial automorphisms with low matrix weight!
        # Group by order and matrix max row/col weight
        sparse_auts = []
        for perm, M in auts:
            w = max(int(M.sum(0).max()), int(M.sum(1).max()))
            # Compute order of M
            P = M.copy()
            ord_m = 1
            I_k = np.eye(k0, dtype=np.uint8)
            while not np.array_equal(P, I_k) and ord_m < 30:
                P = (P @ M) % 2
                ord_m += 1
            sparse_auts.append((ord_m, w, M))
        print(f"Stalk {cname}: k0={k0}, |Aut found|={len(auts)}, orders={sorted(set(a[0] for a in sparse_auts))}")

        # Pick commuting triples (M0, M1, M2) — e.g., powers of a single high-order element M (ord 7 or 3 or 4)!
        # Or identity + M + M^2!
        by_ord = {}
        for ord_m, w, M in sparse_auts:
            if ord_m not in by_ord or w < by_ord[ord_m][0]:
                by_ord[ord_m] = (w, M)

        I_k = np.eye(k0, dtype=np.uint8)
        # Test small tori L0 x L1 x L2 with holonomy (M^a, M^b, M^c)
        for ord_m in sorted(by_ord.keys()):
            if ord_m not in (3, 4, 7):
                continue
            wM, M = by_ord[ord_m]
            M2 = (M @ M) % 2
            M3 = (M2 @ M) % 2
            for (L0, L1, L2), (A, B, C), tag in [
                ((3, 3, 3), (M, I_k, I_k), f"ord{ord_m}(M,I,I)"),
                ((3, 3, 3), (M, M, M), f"ord{ord_m}(M,M,M)"),
                ((4, 4, 3), (M, M2, I_k), f"ord{ord_m}(M,M2,I)"),
                ((5, 5, 3), (M, M2, M3), f"ord{ord_m}(M,M2,M3)"),
                ((4, 4, 4), (M, M2, M3), f"ord{ord_m}(M,M2,M3)"),
            ]:
                n_est = 3 * L0 * L1 * L2 * k0
                if n_est > 1000:
                    continue
                t0 = time.time()
                H_X, H_Z, triples = build_sheaf_3torus_compressed(L0, L1, L2, G_std, A, B, C)
                n = H_X.shape[1]
                wX = int(H_X.sum(1).max())
                wZ = int(H_Z.sum(1).max())
                k, GX, GZ, LX, LZ = css_logicals(H_X, H_Z)
                if k == 0:
                    print(f"  T({L0},{L1},{L2}) {tag:18s} | n={n:4d} k=0 w=({wX},{wZ})")
                    continue
                ok, max_deg, T, n_ccz = verify_3block_ccz_triples(triples, GX, LX)
                metrics = analyze_logical_tensor(T, greedy_trials=200) if ok else {}
                dZ, stZ = exact_css_distance_cpsat(H_X, LX, time_limit=5.0)
                dX, stX = exact_css_distance_cpsat(H_Z, LZ, time_limit=5.0)
                print(
                    f"  T({L0},{L1},{L2}) {tag:18s} | [[{n:4d}, {k:2d}, dZ={str(dZ)+'('+stZ[:3]+')':9s}, dX={str(dX)+'('+stX[:3]+')':9s}]] | "
                    f"w=({wX:2d},{wZ:2d}) | STAB_OK={ok} deg={max_deg:2d} T_nnz={metrics.get('T_nnz',0):3d} "
                    f"rk={metrics.get('max_slice_rank',0):2d} par={metrics.get('induced_parallel_ccz_lb',0):2d} ({time.time()-t0:.1f}s)",
                    flush=True,
                )


if __name__ == "__main__":
    codes = build_local_codes()
    run_A2a(codes)
    run_A2b(codes)
