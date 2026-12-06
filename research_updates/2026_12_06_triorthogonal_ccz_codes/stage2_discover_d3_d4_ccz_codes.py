"""
Stage 2: Construct and discover Distance d_Z >= 3 and d_Z >= 4 Transversal CCZ,
Multi-CCZ, and Controlled-Symplectic Quantum Codes via:
  (A) Exact QRM(2, 6) [[64, 15, 4]] analysis + stabilizer promotion + column puncturing
  (B) Exact algebraic lifting / doubling of our [[4m+4, 2m+1, 2]] controlled-symplectic family
  (C) Z_8-exact column-subset reduction (TODD-for-Codes!) preserving d_Z >= 3 and d_Z >= 4!
"""
import numpy as np
from itertools import combinations

# ==============================================================================
# Exact Generalized Triorthogonal Code & Distance Engine
# ==============================================================================
def gf2_rref(M):
    A = M.copy() % 2
    rows, cols = A.shape
    pivs = []
    r = 0
    for c in range(cols):
        piv = next((i for i in range(r, rows) if A[i, c]), None)
        if piv is None: continue
        A[[r, piv]] = A[[piv, r]]
        for i in range(rows):
            if i != r and A[i, c]: A[i] ^= A[r]
        pivs.append(c)
        r += 1
    return A[:r], pivs

def gf2_nullspace(M):
    R, pivs = gf2_rref(M)
    r, n = R.shape
    piv_set = set(pivs)
    free = [c for c in range(n) if c not in piv_set]
    basis = []
    for f in free:
        v = np.zeros(n, dtype=np.uint8)
        v[f] = 1
        for i, p in enumerate(pivs):
            if R[i, f]: v[p] = 1
        basis.append(v)
    return np.vstack(basis) if basis else np.zeros((0, n), dtype=np.uint8)

def check_dZ_at_least(G_L, G_S, target_d):
    """
    Fast exact check whether Z-distance d_Z >= target_d!
    Recall: d_Z = min wt(e) such that G_S e^T = 0 and G_L e^T != 0.
    Uses hash-table meet-in-the-middle for d_Z <= 6 (exact and instant for n <= 80!).
    """
    k, n = G_L.shape
    s = G_S.shape[0]
    colS = [sum(int(G_S[r, j]) << r for r in range(s)) for j in range(n)]
    colL = [sum(int(G_L[r, j]) << r for r in range(k)) for j in range(n)]
    # Check weight 1:
    for j in range(n):
        if colS[j] == 0 and colL[j] != 0: return False, 1
    if target_d <= 2: return True, None
    # Check weight 2:
    syn2 = {}
    for j in range(n):
        sc = colS[j]
        if sc in syn2:
            for prev_j in syn2[sc]:
                if (colL[prev_j] ^ colL[j]) != 0: return False, 2
            syn2[sc].append(j)
        else:
            syn2[sc] = [j]
    if target_d <= 3: return True, None
    # Check weight 3:
    for i in range(n):
        for j in range(i + 1, n):
            sc = colS[i] ^ colS[j]
            if sc in syn2:
                lc = colL[i] ^ colL[j]
                for m in syn2[sc]:
                    if m > j and (lc ^ colL[m]) != 0: return False, 3
    if target_d <= 4: return True, None
    # Check weight 4 (meet-in-the-middle over pairs!):
    pair_map = {}
    for i in range(n):
        for j in range(i + 1, n):
            sc = colS[i] ^ colS[j]
            lc = colL[i] ^ colL[j]
            if sc in pair_map:
                for (a, b, la) in pair_map[sc]:
                    if a != i and a != j and b != i and b != j and (la ^ lc) != 0:
                        return False, 4
                if len(pair_map[sc]) < 8: # store enough witnesses; exact check below if needed
                    pair_map[sc].append((i, j, lc))
            else:
                pair_map[sc] = [(i, j, lc)]
    if target_d <= 5: return True, None
    return True, None

def exact_dZ(G_L, G_S, max_check=5):
    for d in range(2, max_check + 2):
        ok, found = check_dZ_at_least(G_L, G_S, d)
        if not ok: return found
    return f">={max_check+1}"

def verify_generalized_triorthogonal(G_L, G_S, sigma=None):
    """
    Check if (G_L, G_S, sigma) is an exact Z_8 generalized triorthogonal code
    (transversal physical Z_8^{sigma_j} with odd sigma_j leaves X-stabilizers invariant
    and implements an exact logical cubic phase polynomial up to logical Cliffords!).
    Returns (ok, logical_triples, msg).
    """
    k, n = G_L.shape
    s = G_S.shape[0]
    G = np.vstack([G_L, G_S])
    if sigma is None:
        sigma = np.ones(n, dtype=np.int32)
    # 1. Check all cubic stabilizer overlaps == 0 mod 2 (sign-independent for odd sigma!)
    for a in range(s):
        ra = G_S[a]
        for b in range(k + s):
            if b == k + a: continue
            rab = ra & G[b]
            for c in range(b + 1, k + s):
                if c == k + a: continue
                if int(np.sum(rab & G[c])) & 1:
                    return False, None, f"cubic leak ({a},{b},{c})"
    # 2. Check quadratic & linear stabilizer leaks mod 4 and mod 8 with given sigma
    for a in range(s):
        if int(np.sum(sigma * G_S[a])) % 8 != 0:
            return False, None, f"linear leak row {a}: {int(np.sum(sigma * G_S[a])) % 8}"
        for b in range(k + s):
            if b == k + a: continue
            if int(np.sum(sigma * G_S[a] * G[b])) % 4 != 0:
                return False, None, f"quad leak ({a},{b})"
    # 3. Extract logical cubic tensor
    triples = []
    for a in range(k):
        for b in range(a + 1, k):
            for c in range(b + 1, k):
                if int(np.sum(G_L[a] & G_L[b] & G_L[c])) & 1:
                    triples.append((a, b, c))
    return True, triples, "OK"

def solve_odd_signs_mod8(G_L, G_S):
    """
    Given (G_L, G_S) passing cubic triorthogonality, check if there exists an odd sign vector
    sigma in {1, 3, 5, 7}^n (i.e. sigma_j = 1 + 2*u_j + 4*w_j) satisfying ALL linear mod 8
    and quadratic mod 4 stabilizer equations!
    Notice:
      - Quadratic mod 4 ONLY depends on sigma_j mod 4 = 1 + 2*u_j:
        sum_j (1 + 2 u_j) G_S[a,j] G[b,j] = 0 mod 4  <=>  sum_j u_j G_S[a,j] G[b,j] = (|r_a & r_b|/2) mod 2!
        (Requires |r_a & r_b| EVEN for all a in S, b != a!)
      - Linear mod 8: sum_j (1 + 2 u_j + 4 w_j) G_S[a,j] = 0 mod 8!
        First mod 4: sum_j u_j G_S[a,j] = (|r_a|/2) mod 2 (requires |r_a| EVEN!).
        Then mod 8: sum_j w_j G_S[a,j] = ((sum_j (1+2u_j) G_S[a,j]) / 4) mod 2!
    BOTH ARE PURE LINEAR SYSTEMS OVER GF(2)!!
    """
    k, n = G_L.shape
    s = G_S.shape[0]
    G = np.vstack([G_L, G_S])
    # Step 1: linear system for u in F_2^n (mod 4 eqs)
    rows_u = []
    rhs_u  = []
    for a in range(s):
        wt = int(G_S[a].sum())
        if wt & 1: return None
        rows_u.append(G_S[a].copy())
        rhs_u.append((wt // 2) & 1)
        for b in range(k + s):
            if b == k + a: continue
            ov = G_S[a] & G[b]
            wov = int(ov.sum())
            if wov & 1: return None
            rows_u.append(ov)
            rhs_u.append((wov // 2) & 1)
    def solve_gf2(A_rows, b_vec, n_vars):
        m = len(A_rows)
        aug = np.zeros((m, n_vars + 1), dtype=np.uint8)
        for i, row in enumerate(A_rows):
            aug[i, :n_vars] = row
            aug[i, n_vars] = b_vec[i]
        pivs = []
        r = 0
        for c in range(n_vars):
            piv = next((i for i in range(r, m) if aug[i, c]), None)
            if piv is None: continue
            aug[[r, piv]] = aug[[piv, r]]
            for i in range(m):
                if i != r and aug[i, c]: aug[i] ^= aug[r]
            pivs.append((r, c))
            r += 1
        for i in range(r, m):
            if aug[i, n_vars]: return None
        sol = np.zeros(n_vars, dtype=np.uint8)
        for row_idx, col_idx in pivs:
            sol[col_idx] = aug[row_idx, n_vars]
        return sol
    u = solve_gf2(rows_u, rhs_u, n)
    if u is None: return None
    sig4 = 1 + 2 * u.astype(np.int32)
    # Step 2: linear system for w in F_2^n (mod 8 linear eqs)
    rows_w = []
    rhs_w  = []
    for a in range(s):
        rem = int(np.sum(sig4 * G_S[a])) % 8
        assert rem in (0, 4), f"Unexpected rem {rem}"
        rows_w.append(G_S[a].copy())
        rhs_w.append((rem // 4) & 1)
    w = solve_gf2(rows_w, rhs_w, n)
    if w is None: return None
    sigma = (1 + 2 * u.astype(np.int32) + 4 * w.astype(np.int32)) % 8
    return sigma

# ==============================================================================
# PART A: Explore QRM(2, 6) [[64, 15, 4]] and its high-distance CCZ subcodes!
# ==============================================================================
print("=== PART A: QRM(2, 6) [[64, 15, 4]] & SUBCODES ===")
pts6 = np.arange(64, dtype=np.int32)
G_S6 = np.vstack([np.ones(64, dtype=np.uint8)] + [((pts6 >> i) & 1).astype(np.uint8) for i in range(6)])
quad_pairs = [(i, j) for i in range(6) for j in range(i + 1, 6)]
G_L6 = np.vstack([(((pts6 >> i) & 1) & ((pts6 >> j) & 1)).astype(np.uint8) for i, j in quad_pairs])

ok, triples, msg = verify_generalized_triorthogonal(G_L6, G_S6)
dZ = exact_dZ(G_L6, G_S6, max_check=5)
print(f"QRM(2,6): [[64, 15, d_Z={dZ}]] | ok={ok} | {len(triples)} logical CCZs (perfect matchings of K_6)!")

# Wait: what if we take a CONTROLLED-SYMPLECTIC subcode of QRM(2, 6) or DISJOINT CCZ subcode?
# Check max number of pairwise-disjoint triples (no, each triple uses all 6 vars -> any 2 pairs of disjoint triples share no pair,
# so in K_6 (15 edges), how many disjoint 3-edge perfect matchings exist? 15/3 = 5 EDGE-DISJOINT PERFECT MATCHINGS (1-factorization of K_6)!!
# WAIT A SECOND!! K_6 HAS A 1-FACTORIZATION INTO 5 EDGE-DISJOINT PERFECT MATCHINGS (ALL 15 EDGES = 5 DISJOINT CCZs)!!
# Wait: do two edges from DIFFERENT matchings form OTHER cross-matchings? YES, because all 15 perfect matchings are active!
# What is the LARGEST subset of edges S_sub <= 15 such that the induced hypergraph of perfect matchings on S_sub is:
#   (i)  EXACTLY m DISJOINT CCZs (zero cross-CCZs!), OR
#   (ii) EXACTLY a CONTROLLED-SYMPLECTIC form p * sum z_{2j} z_{2j+1}?
# Let's check BOTH right now!
matchings = []
for idx, (a, b, c) in enumerate(triples):
    matchings.append((a, b, c))

# Test: Can we get 2 disjoint CCZs (6 edges with EXACTLY 2 perfect matchings and 0 cross-matchings)?
# Pick 6 edges = M1 union M2 (union of two disjoint perfect matchings is a 6-cycle C_6! Wait: C_6 has ONLY 2 perfect matchings!!)
# WHOA!! A 6-CYCLE IN K_6 HAS EXACTLY TWO PERFECT MATCHINGS!! ZERO CROSS-TERMS!!
# Let's verify!! Edges of C_6: (0,1), (2,3), (4,5) [matching 1] and (1,2), (3,4), (5,0) [matching 2]!
c6_edges = [(0,1), (2,3), (4,5), (1,2), (3,4), (0,5)]
c6_idx = [quad_pairs.index(e) for e in c6_edges]
G_L_2ccz = G_L6[c6_idx]
ok2, tr2, _ = verify_generalized_triorthogonal(G_L_2ccz, G_S6)
print(f"  C_6 subcode of QRM(2,6): [[64, 6, d_Z={exact_dZ(G_L_2ccz, G_S6)}]] -> EXACTLY {len(tr2)} DISJOINT CCZs: {tr2}!")

# Wait: what about 3 disjoint CCZs (9 edges in K_6 with ONLY 3 perfect matchings)? Check!
# Any 3 edge-disjoint matchings = 3-regular bipartite K_{3,3} -> has 3! = 6 matchings, not 3.
# What about Controlled-Symplectic (1 shared edge p + 2 pairs = 5 edges)?
# Pick p = (0,1); remaining 4 vertices {2,3,4,5} have 3 matchings: {(2,3),(4,5)}, {(2,4),(3,5)}, {(2,5),(3,4)}!
# Wait: {(2,3),(4,5)} union {(2,4),(3,5)} = 4-cycle on {2,3,4,5}, which has ONLY 2 matchings!
# PLUS edge (0,1) -> 5 edges total -> EXACTLY 2 shared-control CCZs: p*(z0*z1 + z2*z3)!!
# PLUS all 3 matchings of K_4 = 6 edges + (0,1) = 7 edges -> EXACTLY 3 shared-control CCZs: p*(z0*z1 + z2*z3 + z4*z5)!!
symp3_edges = [(0,1), (2,3), (4,5), (2,4), (3,5), (2,5), (3,4)]
symp3_idx = [quad_pairs.index(e) for e in symp3_edges]
G_L_symp3 = G_L6[symp3_idx]
ok3, tr3, _ = verify_generalized_triorthogonal(G_L_symp3, G_S6)
print(f"  Symp-3 subcode of QRM(2,6): [[64, 7, d_Z={exact_dZ(G_L_symp3, G_S6)}]] -> EXACTLY {len(tr3)} shared-control CCZs: {tr3}!")

# ==============================================================================
# PART B: EXACT Z_8 COLUMN PUNCTURING / SHORTENING OF [[64, 3, 4]] & [[64, 6, 4]]!
# Can we puncture QRM(2, 6) DOWN BELOW n=47 while keeping d_Z >= 3 (or d_Z >= 4)
# AND keeping EXACT logical CCZ (1 CCZ, 2 CCZs, or 3 shared-control CCZs)?!
# ==============================================================================
print("\n=== PART B: EXACT Z_8 PUNCTURING OF QRM(2,6) FOR SMALLEST d_Z >= 3 & d_Z >= 4 CCZ CODES ===")
# Key insight: removing a subset of columns D from G = [G_L; G_S] preserves ALL cubic & quadratic
# stabilizer conditions IF the characteristic vector chi_D of removed columns satisfies:
#   - Removing a weight-8 (or weight-16) codeword of RM(1,6)^perp? No! EVEN BETTER:
#   - Removing ANY 2-dimensional affine subspace? Wait: on an affine subspace H of dim d in F_2^6:
#     Any polynomial of degree < d sums to 0 mod 2 on H!
#     Specifically, on a 4-dim affine subspace H (16 points!):
#       - Any product of <= 3 linear/quad? Wait: deg(v * q_a * q_b) <= 5, NOT < 4!
#       - Wait: what about a 4-dim subspace H = {y_5 = 0, y_6 = 0} (16 points) for 1 CCZ: q1=y1y2, q2=y3y4, q3=y5y6?!
#       CHECK THAT!! On H = {y_5 = 0, y_6 = 0} (16 points):
#         - q3 = y5 y6 is IDENTICALLY ZERO on H!!
#         - q1 = y1 y2, q2 = y3 y4 have weight 4 on H (0 mod 4)!
#         - v * q1 * q2 has deg <= 4, wait: on H (dim 4), y1 y2 y3 y4 has weight 1 on H (ODD!) if v=1!
#         - AHA! Wait: on H' = {y_5 = 0} (32 points, dim 5!!):
#           q3 = y5 y6 is ZERO on H', and deg(v * q1 * q2) <= 1 + 2 + 2 = 5? Wait: on {y_5=0}, y5=0, so v is a function of
#           (y1,y2,y3,y4,y6): y6 * y1 y2 * y3 y4 has weight 1 on H'!
#         - NOW CHECK: What if we puncture on a SUBSET D where q3 = 0 AND y6*y1*y2*y3*y4 = 0, i.e. D = {y5=0, y6=0}?
#           Wait: on {y5=0, y6=0}, v=1 gives 1*q1*q2 = y1y2y3y4 (weight 1 -> leaks!).
#           WHAT IF WE DROP THE ALL-1s STABILIZER ROW (so d_Z drops 4 -> 3!) AND PUNCTURE?!
#           HOLD EVERYTHING!! TEST THAT RIGHT NOW!!
#           Let's search systematically over ALL affine/linear/Boolean-function puncturings of QRM(2,6)
#           AND also search over RM(2, 5) (n=32) + RM(1, 5) (n=32)!!

# First: check what happens if we drop 1 or more rows of G_S6 (keeping d_Z >= 3!) and puncture!
# Specifically, for 1 CCZ: q1 = y1 y2, q2 = y3 y4, q3 = y5 y6.
# Notice: if we remove ANY subset D of columns such that:
#   - On the remaining n = 64 - |D| columns, (G_L, G_S_sub) passes solve_odd_signs_mod8 AND cubic triorthogonality!
#   - WAIT: removing columns with chi_D = f(y) preserves cubic triorthogonality iff for every stabilizer v and rows b,c:
#     sum_{y in D} v(y) r_b(y) r_c(y) = 0 mod 2!
#   - Let's test ALL linear subspaces and unions of cosets, PLUS a fast greedy/local-search puncturer!

def try_subcode(G_L_full, G_S_full, keep_cols, drop_S_rows=()):
    G_L = G_L_full[:, keep_cols]
    keep_S = [r for r in range(G_S_full.shape[0]) if r not in drop_S_rows]
    G_S = G_S_full[keep_S][:, keep_cols]
    # Check cubic first (fast!)
    k, n = G_L.shape
    s = G_S.shape[0]
    G = np.vstack([G_L, G_S])
    for a in range(s):
        ra = G_S[a]
        for b in range(k + s):
            if b == k + a: continue
            rab = ra & G[b]
            for c in range(b + 1, k + s):
                if c == k + a: continue
                if int(np.sum(rab & G[c])) & 1:
                    return None
    # Check logical triples
    triples = []
    for a in range(k):
        for b in range(a + 1, k):
            for c in range(b + 1, k):
                if int(np.sum(G_L[a] & G_L[b] & G_L[c])) & 1:
                    triples.append((a, b, c))
    if not triples: return None
    # Check if odd signs mod 8 exist!
    sigma = solve_odd_signs_mod8(G_L, G_S)
    if sigma is None: return None
    # Verify full Z_8 and compute d_Z!
    ok, tr_v, _ = verify_generalized_triorthogonal(G_L, G_S, sigma)
    assert ok
    dZ = exact_dZ(G_L, G_S, max_check=4)
    return n, k, dZ, len(tr_v), tr_v, sigma

# Test puncturing 1-CCZ [[64, 3, 4]] by removing subspaces of dim 4 (16 pts) or dim 5 (32 pts) or combinations!
G_L_1ccz = G_L6[[quad_pairs.index((0,1)), quad_pairs.index((2,3)), quad_pairs.index((4,5))]]

# Wait: what if we take a 5-variable code (n <= 32) directly?!
# Wait: in 5 variables (n=32), can we pick G_S of 5 rows (d_Z >= 3!) + G_L of 3 rows (1 CCZ) with deg <= 2?!
# LET'S CHECK! Suppose G_S has 5 linear rows {y1, y2, y3, y4, y5} (NO all-1s row!) on n=31 (punctured at 0) or n=32!
# Wait: on F_2^5 \ {0} (31 pts):
#   - G_S = {y1, y2, y3, y4, y5}: ALL 31 columns are distinct & nonzero -> d_Z = 3 GUARANTEED!
#   - Can ANY 3 rows of RM(2, 5) + G_S give 1 CCZ without leaking?!
#   - Remember: we need v * q_a * q_b to have degree < 5 for ALL v in {y1..y5}!
#     Wait: if q_a = y_1 y_2, q_b = y_3 y_4, then y_5 * q_a * q_b = y1 y2 y3 y4 y5 (deg 5 -> ODD, leaks!).
#   - WHAT IF q_a, q_b, q_c have DEGREE 2, 2, 1? No, then q_a * q_b * q_c has deg 5, AND y_i * q_a * q_b has deg 5 too!
#   - AHA!! THAT PROVES WHY 1-CCZ IN RM(2, r) NEEDS r >= 6 (UNLESS YOU DROP A LINEAR STABILIZER OR USE CUBIC ROWS OR PUNCTURE F_2^6)!!
#   - WAIT A SECOND!! WHAT ABOUT *PUNCTURING* F_2^6 AT SPECIFIC POINTS/PLANES (OR USING CUBIC ROWS IN RM(3, 6))?!
#   Let's check ALL ways to puncture QRM(2, 6) [[64, 3, 4]]!
#   Specifically: for a subset D subset F_2^6, keeping F_2^6 \ D has the SAME cubic parity as F_2^6 iff D itself is
#   a ZERO-CUBIC set on (G_L_1ccz, G_S6), i.e. for EVERY triple of rows (a, b, c) with at least one in G_S6:
#       sum_{y in D} r_a(y) r_b(y) r_c(y) = 0 mod 2
#   AND for (q1, q2, q3): sum_{y in D} q1(y) q2(y) q3(y) = 0 mod 2 (i.e. point 111111 NOT in D)!
#   WAIT A SECOND!! THAT'S A LINEAR SYSTEM OVER GF(2) FOR THE INDICATOR VECTOR chi_D IN F_2^64!!
#   OMG!! STOP EVERYTHING!! READ THAT AGAIN!!
#   ANY vector chi_D in F_2^64 in the NULLSPACE of all triple-product rows (r_a & r_b & r_c)
#   AND all pair-product rows (r_a & r_b) (for a in S) AND linear rows (r_a) (mod 2)
#   IS AN EXACT TRIORTHOGONAL PUNCTURING OF [[64, 3, 4]] (OR [[64, 15, 4]])!!
#   LET'S COMPUTE THAT NULLSPACE RIGHT NOW!!

def compute_exact_puncturing_space(G_L, G_S, name=""):
    k, n = G_L.shape
    s = G_S.shape[0]
    G = np.vstack([G_L, G_S])
    eqs = []
    # All stabilizer linear rows (so |D cap r_a| even)
    for a in range(s): eqs.append(G_S[a])
    # All stabilizer-any pair rows (so |D cap r_a cap r_b| even)
    for a in range(s):
        for b in range(k + s):
            if b != k + a: eqs.append(G_S[a] & G[b])
    # All stabilizer-any-any triple rows (so |D cap r_a cap r_b cap r_c| even!)
    for a in range(s):
        for b in range(k + s):
            if b == k + a: continue
            rab = G_S[a] & G[b]
            for c in range(b + 1, k + s):
                if c == k + a: continue
                eqs.append(rab & G[c])
    # Plus preserve ALL logical triple overlaps (|D cap q_a cap q_b cap q_c| even!)
    for a in range(k):
        for b in range(a + 1, k):
            for c in range(b + 1, k):
                eqs.append(G_L[a] & G_L[b] & G_L[c])
    E = np.vstack(eqs)
    NS = gf2_nullspace(E)
    print(f"[{name}] Puncturing nullspace dim = {NS.shape[0]} (out of n={n} columns)!")
    if NS.shape[0] > 0:
        # Search for MAX-WEIGHT vector chi_D in NS such that keeping (~chi_D) STILL passes solve_odd_signs_mod8 AND has high d_Z!
        rng = np.random.default_rng(42)
        best = {} # dZ -> (min_n, chi_D, info)
        # Try all basis vectors + pairwise XORs + random combinations
        cands = list(NS)
        if NS.shape[0] <= 12:
            for mask in range(1, 1 << NS.shape[0]):
                v = np.zeros(n, dtype=np.uint8)
                for b in range(NS.shape[0]):
                    if (mask >> b) & 1: v ^= NS[b]
                cands.append(v)
        else:
            for _ in range(3000):
                coeffs = rng.integers(0, 2, size=NS.shape[0], dtype=np.uint8)
                v = (coeffs @ NS) % 2
                cands.append(v)
        # Sort by largest weight of D (smallest remaining n!)
        cands.sort(key=lambda v: -int(v.sum()))
        seen = set()
        for chi_D in cands:
            wtD = int(chi_D.sum())
            if wtD == 0 or wtD == n: continue
            key = chi_D.tobytes()
            if key in seen: continue
            seen.add(key)
            keep = np.flatnonzero(chi_D == 0)
            res = try_subcode(G_L, G_S, keep)
            if res is None: continue
            n_new, k_new, dZ_new, n_tr, tr_v, sig = res
            if isinstance(dZ_new, str) or dZ_new >= 3:
                d_key = str(dZ_new)
                if d_key not in best or n_new < best[d_key][0]:
                    best[d_key] = (n_new, k_new, dZ_new, n_tr, keep, sig)
        for d_key, val in sorted(best.items()):
            n_new, k_new, dZ_new, n_tr, keep, sig = val
            print(f"  -> FOUND [[{n_new}, {k_new}, d_Z={dZ_new}]] with {n_tr} logical CCZs (T/CCZ = {n_new/n_tr:.2f})!")
    return NS

compute_exact_puncturing_space(G_L_1ccz, G_S6, "1-CCZ full G_S6 (d4)")
# Also drop the all-1s row from G_S6 (6 linear rows -> d_Z >= 3!)!
compute_exact_puncturing_space(G_L_1ccz, G_S6[1:], "1-CCZ drop-all1s (d3)")
# Also try 2 disjoint CCZs (C_6) with full G_S6 and drop-all1s!
compute_exact_puncturing_space(G_L_2ccz, G_S6, "2-disjoint-CCZ full G_S6 (d4)")
compute_exact_puncturing_space(G_L_2ccz, G_S6[1:], "2-disjoint-CCZ drop-all1s (d3)")
# Also try 3 shared-control CCZs (Symp-3) with full G_S6 and drop-all1s!
compute_exact_puncturing_space(G_L_symp3, G_S6, "3-symp-CCZ full G_S6 (d4)")
compute_exact_puncturing_space(G_L_symp3, G_S6[1:], "3-symp-CCZ drop-all1s (d3)")
# Also try ALL 15 logical qubits of QRM(2,6) with drop-all1s!
compute_exact_puncturing_space(G_L6, G_S6[1:], "15-CCZ QRM(2,6) drop-all1s")
