"""
Route A Exploration:
  1. Exhaustive audit of small classical codes C_0 with multiplication property
     (RM(1,3), Hamming [7,4,3], Simplex [7,3,4], BCH [15,5,7], RM(1,4), Simplex [15,4,8],
      RM(2,4), cyclic/triorthogonal codes of length <= 24, Reed-Solomon over F_8/F_16).
  2. Concrete finite instantiation of 2D Tensor-Code Quantum Sheaf / Left-Right Cayley
     Codes (Golowich-Lin / Lin Sheaf finite instantiation) on Cay(G; A, B) over
     Z_7, Z_15, D_6, A_4, S_4, A_5, PSL(2,7) with STRICTLY DEPTH-1 transversal CCZ!
  3. Quantitative measurement of (n, k, w_X, w_Z, d_Z, d_X) and exact obstruction /
     breakthrough diagnosis!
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
    verify_1block_t_gate,
    analyze_logical_tensor,
)


def schur_square_basis(G):
    """Return RREF basis of span(C * C) where C = row(G)."""
    k, n = G.shape
    prods = []
    for i in range(k):
        for j in range(i, k):
            prods.append(G[i] & G[j])
    if not prods:
        return np.zeros((0, n), dtype=np.uint8)
    R, _ = gf2_rref(np.array(prods, dtype=np.uint8))
    return R


def has_odd_triple(G):
    """Check if there exist u, v, w in row(G) with |u * v * w| odd."""
    k = G.shape[0]
    for i in range(k):
        for j in range(i, k):
            uv = G[i] & G[j]
            if not np.any(uv):
                continue
            for l in range(j, k):
                if int(np.sum(uv & G[l])) % 2 == 1:
                    return True
    return False


def min_weight_code(G):
    """Exact min Hamming weight of small linear code (k <= 14)."""
    k, n = G.shape
    if k == 0:
        return None
    if k > 14:
        return -1
    best = n + 1
    # Gray code or direct matrix multiply for small k
    combos = np.arange(1, 1 << k, dtype=np.uint32)
    bits = ((combos[:, None] >> np.arange(k, dtype=np.uint32)) & 1).astype(np.uint8)
    cw = (bits @ G) & 1
    return int(cw.sum(axis=1).min())


def low_weight_basis(G):
    """Find a basis of row(G) minimizing max row weight (for small k <= 12)."""
    k, n = G.shape
    if k == 0:
        return G.copy()
    if k > 12:
        R, _ = gf2_rref(G)
        return R
    combos = np.arange(1, 1 << k, dtype=np.uint32)
    bits = ((combos[:, None] >> np.arange(k, dtype=np.uint32)) & 1).astype(np.uint8)
    cw = (bits @ G) & 1
    wts = cw.sum(axis=1)
    order = np.argsort(wts)
    chosen = []
    cur = np.zeros((0, n), dtype=np.uint8)
    for idx in order:
        v = cw[idx]
        test = np.vstack([cur, v[None, :]]) if cur.shape[0] > 0 else v[None, :]
        if gf2_rank(test) > cur.shape[0]:
            chosen.append(v)
            cur = test
            if len(chosen) == k:
                break
    return np.array(chosen, dtype=np.uint8)


def code_intersection(G1, G2):
    """Return basis of row(G1) intersect row(G2)."""
    H1 = gf2_nullspace(G1)
    H2 = gf2_nullspace(G2)
    H = np.vstack([H1, H2]) if (H1.shape[0] > 0 and H2.shape[0] > 0) else (H1 if H1.shape[0] > 0 else H2)
    return gf2_nullspace(H)


def rm_generator(r, m):
    """Generator matrix of Reed-Muller code RM(r, m) of length 2^m."""
    n = 1 << m
    pts = np.array([[((x >> b) & 1) for b in range(m)] for x in range(n)], dtype=np.uint8)
    rows = []
    for deg in range(r + 1):
        for comb in itertools.combinations(range(m), deg):
            v = np.ones(n, dtype=np.uint8)
            for b in comb:
                v &= pts[:, b]
            rows.append(v)
    return np.array(rows, dtype=np.uint8)


def cyclic_generator(n, poly_bits):
    """Generator matrix for cyclic code of length n with generator polynomial g(x)."""
    deg = len(poly_bits) - 1
    k = n - deg
    G = np.zeros((k, n), dtype=np.uint8)
    for i in range(k):
        for j, b in enumerate(poly_bits):
            G[i, i + j] = b
    return G


def build_local_codes():
    codes = {}
    codes["RM(1,3) [8,4,4]"] = rm_generator(1, 3)
    # Hamming [7,4,3]: g(x) = 1 + x + x^3
    codes["Hamming [7,4,3]"] = cyclic_generator(7, [1, 1, 0, 1])
    # Simplex [7,3,4]: dual of Hamming [7,4,3]
    codes["Simplex [7,3,4]"] = gf2_nullspace(codes["Hamming [7,4,3]"])
    # RM(1,4) [16,5,8]
    codes["RM(1,4) [16,5,8]"] = rm_generator(1, 4)
    # RM(2,4) [16,11,4]
    codes["RM(2,4) [16,11,4]"] = rm_generator(2, 4)
    # Punctured RM(1,4) = Simplex [15,4,8] (puncture coord 0 and drop all-1? Wait: RM(1,4) punctured is [15,5,7]!)
    rm14 = rm_generator(1, 4)
    codes["Punct-RM(1,4) [15,5,7]"] = rm14[:, 1:]
    # Simplex [15,4,8]: non-constant rows of RM(1,4) punctured at 0
    codes["Simplex [15,4,8]"] = rm14[1:, 1:]
    # BCH [15,5,7]: g(x) = (1+x+x^4)(1+x+x^2+x^3+x^4)(1+x+x^2) -> deg 10
    # Wait: Punct-RM(1,4) IS equivalent to BCH[15,5,7]! Let's also build BCH[15,7,5]:
    # g(x) = (1+x+x^4)(1+x+x^2+x^3+x^4) = 1 + x^4 + x^6 + x^7 + x^8
    codes["BCH [15,7,5]"] = cyclic_generator(15, [1, 0, 0, 0, 1, 0, 1, 1, 1])
    # Extended BCH [16,7,6]
    bch7 = codes["BCH [15,7,5]"]
    par = (bch7.sum(axis=1) % 2)[:, None]
    codes["Ext-BCH [16,7,6]"] = np.hstack([bch7, par])
    # Small even / repetition / triorthogonal building blocks
    codes["Rep [4,1,4]"] = np.ones((1, 4), dtype=np.uint8)
    codes["Even [4,3,2]"] = np.array([[1,1,0,0],[1,0,1,0],[1,0,0,1]], dtype=np.uint8)
    codes["DoubleRep [4,2,2]"] = np.array([[1,1,0,0],[0,0,1,1]], dtype=np.uint8)
    codes["SelfDual [6,3,2]"] = np.array([[1,1,0,0,0,0],[0,0,1,1,0,0],[0,0,0,0,1,1]], dtype=np.uint8)
    codes["Tri6 [6,2,4]"] = np.array([[1,1,1,1,0,0],[0,0,1,1,1,1]], dtype=np.uint8)
    # Reed-Solomon over F_8 mapped to F_2^21 (3 bits per F_8 symbol, trace inner product!)
    # Wait: F_8 = F_2[a]/(a^3+a+1). RS[7, 2, 6] over F_8 has binary image [21, 6, ...].
    # Better: RS[8, 2, 7] over F_8 (extended) -> binary image [24, 6, ...].
    # Let's check binary Golay [23, 12, 7] and extended [24, 12, 8]
    # g(x) = 1 + x + x^5 + x^6 + x^7 + x^9 + x^11
    golay23 = cyclic_generator(23, [1,1,0,0,0,1,1,1,0,1,0,1])
    codes["Golay [23,12,7]"] = golay23
    codes["ExtGolay [24,12,8]"] = np.hstack([golay23, (golay23.sum(axis=1) % 2)[:, None]])
    # Dual of [15,5,7] is [15,10,4] (RM(2,4) punctured!)
    # Also [[15,1,3]] punctured RM(1,4) code has C_X = [15,5,7], G_X = Simplex [15,4,8]!
    return codes


def audit_local_codes():
    print("=== PART A1: AUDIT OF SMALL CLASSICAL MULTIPLICATION CODES C_0 ===\n")
    codes = build_local_codes()
    header = f"{'Code':24s} | {'[n,k,d]':11s} | {'w(H)':4s} | {'dim(C*C)':8s} | {'d(C*C^T)':8s} | {'dim(G0)':7s} | {'w(G0)':5s} | {'odd C^3':7s}"
    print(header)
    print("-" * len(header))
    for name, G in codes.items():
        G, _ = gf2_rref(G)
        k, n = G.shape
        d = min_weight_code(G)
        H = gf2_nullspace(G)
        H_lw = low_weight_basis(H) if H.shape[0] <= 12 else H
        wH = int(H_lw.sum(axis=1).max()) if H_lw.shape[0] > 0 else 0
        C2 = schur_square_basis(G)
        C2_perp = gf2_nullspace(C2)
        d_c2p = min_weight_code(C2_perp) if C2_perp.shape[0] > 0 else 0
        G0 = code_intersection(G, C2_perp) if C2_perp.shape[0] > 0 else np.zeros((0, n), dtype=np.uint8)
        G0_lw = low_weight_basis(G0) if G0.shape[0] > 0 else G0
        wG0 = int(G0_lw.sum(axis=1).max()) if G0_lw.shape[0] > 0 else 0
        odd3 = has_odd_triple(G)
        print(f"{name:24s} | [{n:2d},{k:2d},{d:2d}] | {wH:4d} | {C2.shape[0]:8d} | {d_c2p:8d} | {G0.shape[0]:7d} | {wG0:5d} | {str(odd3):7s}")
    return codes


# --- PART A2: 2D LEFT-RIGHT CAYLEY TENSOR-CODE QUANTUM SHEAF (STRICTLY DEPTH-1 CCZ!) ---
def build_group_cyclic(m):
    mult = np.zeros((m, m), dtype=np.int32)
    for i in range(m):
        for j in range(m):
            mult[i, j] = (i + j) % m
    return mult


def build_group_dihedral(m):
    # D_m of order 2m: (r, s) with r in 0..m-1, s in 0..1
    # (r1, s1)(r2, s2) = ((r1 + (-1)^s1 r2) mod m, s1 ^ s2)
    n = 2 * m
    mult = np.zeros((n, n), dtype=np.int32)
    for i in range(n):
        r1, s1 = i // 2, i % 2
        for j in range(n):
            r2, s2 = j // 2, j % 2
            r = (r1 + (r2 if s1 == 0 else -r2)) % m
            s = s1 ^ s2
            mult[i, j] = 2 * r + s
    return mult


def build_group_perms(gens, deg):
    """Generate finite permutation group from list of generator tuples on 0..deg-1."""
    ident = tuple(range(deg))
    elems = [ident]
    idx = {ident: 0}
    q = [ident]
    while q:
        g = q.pop(0)
        for gen in gens:
            # compose: (g o gen)(x) = g[gen[x]]
            ng = tuple(g[gen[x]] for x in range(deg))
            if ng not in idx:
                idx[ng] = len(elems)
                elems.append(ng)
                q.append(ng)
    m = len(elems)
    mult = np.zeros((m, m), dtype=np.int32)
    for i, gi in enumerate(elems):
        for j, gj in enumerate(elems):
            comp = tuple(gi[gj[x]] for x in range(deg))
            mult[i, j] = idx[comp]
    return mult


def build_2d_tensor_sheaf_code(mult, A_set, B_set, G_A, G_B):
    """
    Build the EXACT 2D Left-Right Cayley Tensor-Code Sheaf CSS code on Cay(G; A, B):
      - Qubits: squares Q = G x A x B, total n = |G| * |A| * |B|
        Wait: in the bipartite double cover of Cay(G; A, B):
          V0 = G x {00, 11}, V1 = G x {01, 10}
          Each square (g, a, b) is incident to:
            v00 = (g, 00)      at local coord (a, b)
            v11 = (a g b, 11)  at local coord (a^-1, b^-1)
            v10 = (a g, 10)    at local coord (a^-1, b)
            v01 = (g b, 01)    at local coord (a, b^-1)
          Wait: to keep local codes aligned cleanly without needing A-automorphisms,
          we simply let A and B be arbitrary subsets (or symmetric subsets) of G and index:
            - At v0 = (g, 00): local grid is {(g, a, b) : a in A, b in B}
            - At v1 = (g, 11): local grid is {(a^-1 g b^-1, a, b) : a in A, b in B}
            - At v2 = (h, 10): local grid is {(a^-1 h, a, b) : a in A, b in B}
            - At v3 = (h, 01): local grid is {(h b^-1, a, b) : a in A, b in B}
          CHECK INTERSECTIONS!
            - (g, 00) and (h, 10): share squares where g = a^-1 h => a = h g^-1 (a SINGLE row {a} x B, with identical b indexing!)
            - (g, 00) and (h, 01): share squares where g = h b^-1 => b = g^-1 h (a SINGLE col A x {b}, with identical a indexing!)
            - (g, 11) and (h, 10): share squares where a^-1 g b^-1 = a^-1 h => b = h^-1 g (a SINGLE col A x {b}, with identical a indexing!)
            - (g, 11) and (h, 01): share squares where a^-1 g b^-1 = h b^-1 => a = g h^-1 (a SINGLE row {a} x B, with identical b indexing!)
          OH!! THAT WORKS FOR **ANY** SUBSETS A, B OF **ANY** GROUP G (even non-symmetric, even abelian, even without requiring C_A to be invariant under a -> a^-1)!!
      - Checks:
          H_Z at EVERY v in V1 = G x {10, 01}: enforces local patch in C_A (x) C_B
            via low-weight rows H_A (x) e_b and e_a (x) H_B!
            (Note: enforcing at V1 ALREADY forces every patch at V0 to be in C_A (x) C_B!)
          H_X at EVERY v in V0 = G x {00, 11}: low-weight basis of
            G0 = (C_A (x) C_B) cap ((C_A * C_A) (x) (C_B * C_B))^perp!
      - GUARANTEED BY THEOREM:
          1. H_X @ H_Z^T == 0 (mod 2)
          2. STRICTLY DEPTH-1 TRANSVERSAL 3-BLOCK CCZ (max qubit degree = 1)!
    """
    m = mult.shape[0]
    inv = np.zeros(m, dtype=np.int32)
    for i in range(m):
        for j in range(m):
            if mult[i, j] == 0:
                inv[i] = j
                break
    nA, nB = len(A_set), len(B_set)
    assert G_A.shape[1] == nA and G_B.shape[1] == nB
    n = m * nA * nB

    def qid(g, ai, bi):
        return (g * nA + ai) * nB + bi

    # Local Z-checks: H_A (x) e_b and e_a (x) H_B
    HA = low_weight_basis(gf2_nullspace(G_A))
    HB = low_weight_basis(gf2_nullspace(G_B))

    # Local X-checks: G0 = (C_A (x) C_B) cap ((C_A*C_A) (x) (C_B*C_B))^perp
    C_AB = np.kron(G_A, G_B)
    C2_A = schur_square_basis(G_A)
    C2_B = schur_square_basis(G_B)
    C2_AB = np.kron(C2_A, C2_B)
    C2_AB_perp = gf2_nullspace(C2_AB)
    G0 = code_intersection(C_AB, C2_AB_perp)
    if G0.shape[0] == 0:
        return None, None, 0, 0
    G0_lw = low_weight_basis(G0) if G0.shape[0] <= 10 else G0

    # Assemble H_Z at V1 = (h, 10) and (h, 01)
    # Notice: at (h, 10), squares are (a^-1 h, a, b).
    #   Col check h_A (x) e_b acts on {(a^-1 h, a, b) : a in supp(h_A)}
    #   Row check e_a (x) h_B acts on {(a^-1 h, a, b) : b in supp(h_B)} -- SAME as at (g=a^-1 h, 00)!
    # At (h, 01), squares are (h b^-1, a, b).
    #   Col check h_A (x) e_b acts on {(h b^-1, a, b) : a in supp(h_A)} -- SAME as at (g=h b^-1, 00)!
    #   Row check e_a (x) h_B acts on {(h b^-1, a, b) : b in supp(h_B)}
    hz_rows = []
    seen_z = set()
    for h in range(m):
        # (h, 10): grid (a^-1 h, a, b)
        for row_a in HA:
            sup_a = np.flatnonzero(row_a)
            for bi in range(nB):
                cols = tuple(sorted(qid(int(mult[inv[A_set[ai]], h]), ai, bi) for ai in sup_a))
                if cols not in seen_z:
                    seen_z.add(cols)
                    hz_rows.append(cols)
        for row_b in HB:
            sup_b = np.flatnonzero(row_b)
            for ai in range(nA):
                g_cur = int(mult[inv[A_set[ai]], h])
                cols = tuple(sorted(qid(g_cur, ai, bi) for bi in sup_b))
                if cols not in seen_z:
                    seen_z.add(cols)
                    hz_rows.append(cols)
        # (h, 01): grid (h b^-1, a, b)
        for row_a in HA:
            sup_a = np.flatnonzero(row_a)
            for bi in range(nB):
                g_cur = int(mult[h, inv[B_set[bi]]])
                cols = tuple(sorted(qid(g_cur, ai, bi) for ai in sup_a))
                if cols not in seen_z:
                    seen_z.add(cols)
                    hz_rows.append(cols)
        for row_b in HB:
            sup_b = np.flatnonzero(row_b)
            for ai in range(nA):
                cols = tuple(sorted(qid(int(mult[h, inv[B_set[bi]]]), ai, bi) for bi in sup_b))
                if cols not in seen_z:
                    seen_z.add(cols)
                    hz_rows.append(cols)

    # Assemble H_X at V0 = (g, 00) and (g, 11)
    hx_rows = []
    seen_x = set()
    for g in range(m):
        # (g, 00): grid (g, a, b)
        for row_g in G0_lw:
            sup = np.flatnonzero(row_g)
            cols = tuple(sorted(qid(g, int(idx // nB), int(idx % nB)) for idx in sup))
            if cols not in seen_x:
                seen_x.add(cols)
                hx_rows.append(cols)
        # (g, 11): grid (a^-1 g b^-1, a, b)
        for row_g in G0_lw:
            sup = np.flatnonzero(row_g)
            cols = tuple(sorted(
                qid(int(mult[mult[inv[A_set[int(idx // nB)]], g], inv[B_set[int(idx % nB)]]]),
                    int(idx // nB), int(idx % nB))
                for idx in sup
            ))
            if cols not in seen_x:
                seen_x.add(cols)
                hx_rows.append(cols)

    H_X = np.zeros((len(hx_rows), n), dtype=np.uint8)
    for r, cols in enumerate(hx_rows):
        for c in cols:
            H_X[r, c] ^= 1
    H_Z = np.zeros((len(hz_rows), n), dtype=np.uint8)
    for r, cols in enumerate(hz_rows):
        for c in cols:
            H_Z[r, c] ^= 1
    return H_X, H_Z, int(G0_lw.sum(1).max()), max(int(HA.sum(1).max()), int(HB.sum(1).max()))


def run_routeA_sheaf_tests(codes):
    print("\n=== PART A2: 2D QUANTUM SHEAF / TENSOR-CODE CAYLEY COMPLEXES (DEPTH-1 CCZ) ===\n")
    # Groups: Z_5, Z_7, Z_9, Z_11, Z_15, D_6 (12), A_4 (12), S_4 (24)
    G_z5 = build_group_cyclic(5)
    G_z7 = build_group_cyclic(7)
    G_z9 = build_group_cyclic(9)
    G_z11 = build_group_cyclic(11)
    G_z15 = build_group_cyclic(15)
    G_d6 = build_group_dihedral(6)
    # A_4 generated by (1,2,0,3) and (0,2,3,1)
    G_a4 = build_group_perms([(1, 2, 0, 3), (0, 2, 3, 1)], 4)
    # S_4 generated by (1,2,3,0) and (1,0,2,3)
    G_s4 = build_group_perms([(1, 2, 3, 0), (1, 0, 2, 3)], 4)

    rm13 = codes["RM(1,3) [8,4,4]"]
    simp7 = codes["Simplex [7,3,4]"]
    ham7 = codes["Hamming [7,4,3]"]
    rep4 = codes["Rep [4,1,4]"]
    tri6 = codes["Tri6 [6,2,4]"]
    drep4 = codes["DoubleRep [4,2,2]"]
    rm14 = codes["RM(1,4) [16,5,8]"]

    # Also test a small non-trivial 2D sheaf with RM(1,3) x Rep4, RM(1,3) x Tri6, RM(1,3) x RM(1,3), etc.
    configs = [
        ("Z_9 + RM(1,3) x Rep4", G_z9, [0,1,2,3,4,5,6,7], [0,1,3,6], rm13, rep4),
        ("Z_11 + RM(1,3) x Rep4", G_z11, [0,1,2,3,4,5,6,7], [0,1,3,7], rm13, rep4),
        ("A_4 + RM(1,3) x Rep4", G_a4, list(range(8)), [0,1,4,7], rm13, rep4),
        ("S_4 + RM(1,3) x Rep4", G_s4, list(range(8)), [0,1,5,11], rm13, rep4),
        ("Z_11 + RM(1,3) x Tri6", G_z11, [0,1,2,3,4,5,6,7], [0,1,2,4,7,9], rm13, tri6),
        ("A_4 + RM(1,3) x Tri6", G_a4, list(range(8)), [0,1,2,5,7,10], rm13, tri6),
        ("Z_9 + RM(1,3) x RM(1,3)", G_z9, [0,1,2,3,4,5,6,7], [0,1,2,3,4,5,6,8], rm13, rm13),
        ("A_4 + RM(1,3) x RM(1,3)", G_a4, list(range(8)), [0,1,2,3,4,5,6,9], rm13, rm13),
        ("S_4 + RM(1,3) x RM(1,3)", G_s4, list(range(8)), [0,1,2,3,4,5,9,15], rm13, rm13),
        ("Z_11 + RM(1,3) x Simplex7", G_z11, list(range(8)), [0,1,2,4,5,7,9], rm13, simp7),
        ("Z_15 + RM(1,3) x DoubleRep4", G_z15, [0,1,2,3,5,7,11,13], [0,1,4,9], rm13, drep4),
        ("S_4 + Tri6 x Tri6", G_s4, [0,1,2,5,9,13], [0,2,4,7,11,17], tri6, tri6),
    ]

    for label, mult, A_set, B_set, GA, GB in configs:
        t0 = time.time()
        H_X, H_Z, wX_loc, wZ_loc = build_2d_tensor_sheaf_code(mult, A_set, B_set, GA, GB)
        if H_X is None:
            print(f"{label:28s} | G0=0 (no local X-stabilizers)")
            continue
        n = H_X.shape[1]
        wX = int(H_X.sum(1).max())
        wZ = int(H_Z.sum(1).max())
        k, GX, GZ, LX, LZ = css_logicals(H_X, H_Z)
        if k == 0:
            print(f"{label:28s} | n={n:4d} k=0 w=({wX},{wZ}) ({time.time()-t0:.1f}s)")
            continue
        ok, viol, T = verify_depth1_transversal_ccz_3block(GX, LX)
        metrics = analyze_logical_tensor(T, greedy_trials=100) if ok else {}
        dZ, stZ = exact_css_distance_cpsat(H_X, LX, time_limit=5.0)
        dX, stX = exact_css_distance_cpsat(H_Z, LZ, time_limit=5.0)
        print(
            f"{label:28s} | [[{n:4d}, {k:3d}, dZ={str(dZ)+'('+stZ[:3]+')':9s}, dX={str(dX)+'('+stX[:3]+')':9s}]] | "
            f"w=({wX:2d},{wZ:2d}) | D1_CCZ={ok} T_nnz={metrics.get('T_nnz',0):4d} "
            f"rk={metrics.get('max_slice_rank',0):2d} par={metrics.get('induced_parallel_ccz_lb',0):2d} ({time.time()-t0:.1f}s)",
            flush=True,
        )


if __name__ == "__main__":
    codes = audit_local_codes()
    run_routeA_sheaf_tests(codes)
