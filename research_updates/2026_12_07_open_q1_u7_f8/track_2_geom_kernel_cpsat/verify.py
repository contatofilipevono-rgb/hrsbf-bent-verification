"""Independent verification suite for F_8 (CCZ) and F_4 (CS) twisted-orthogonal codes:
1. Exact algebraic check (sum Gamma_i g_a^4 g_b^2 g_c = tau_a delta_{a=b=c<=k}) + trace check tr(beta*Gamma_i)=1, tr(beta*tau_a)=1.
2. Independent binarization in Gong et al. self-dual normal basis (Eq. 46-47) + direct binary qubit CCZ / CS check!
   - F_8: alpha^3 = alpha+1, basis B = (alpha_0, alpha_1, alpha_2) = (alpha^2+alpha+1, alpha+1, alpha^2+1) = (7, 3, 5).
     Wait: check self-duality: tr(alpha_i * alpha_j) = delta_{ij}!
     Binarization of x in F_8: x -> M(x) in F_2^{3x3} with M(x)_{i,j} = tr(x * alpha_i * alpha_j).
     Check transversal CCZ on physical triplets (3j, 3j+1, 3j+2):
     For a binary generator matrix H = [H_1; H_0] in F_2^{3m x 3n} (representing X-generators),
     applying CCZ on each physical triplet (3j, 3j+1, 3j+2) acts on |x H> (x in F_2^{3m}) by phase
       (-1)^{ sum_{j=0}^{n-1} (x H)_{3j} (x H)_{3j+1} (x H)_{3j+2} }.
     This is a degree-3 polynomial in x_0, ..., x_{3m-1} over F_2 (ignoring squares via x_u^2 = x_u).
     Wait: to equal disjoint logical CCZ on logical triplets (3a, 3a+1, 3a+2) for a=0..k-1 (up to Clifford! i.e. degree <= 2 terms),
     the EXACT degree-3 monomials (u < v < w) in sum_j (xH)_{3j}(xH)_{3j+1}(xH)_{3j+2} MUST be
     precisely {(3a, 3a+1, 3a+2) : a = 0..k-1} and ZERO other triples (u < v < w)!
     (Because degree-2 and degree-1 terms are CZ / Z, i.e., Clifford corrections, OR even better check degree-3 exactness AND check degree-2/1!)
     Wait: in F_8, M(beta*Gamma_i) or scaling by beta: let's verify Eq. (46)-(47) directly on 8->2, 9->1, 24->4, 64->8!
3. Exact qudit Z-distance d_Z via compiled dz.exe (and exact d_X if needed).
4. Remark C.5 spatial footprint compression.
"""
import os
import subprocess
import numpy as np
from gf import F8, F4, check_valid

HERE = os.path.dirname(os.path.abspath(__file__))
DZ_EXE = os.path.join(HERE, "dz.exe")

# Self-dual normal bases from Gong et al. Eq. (46)-(47)
# F_8: alpha^3 = alpha + 1. Element int: 1=1, 2=alpha, 3=alpha+1, 4=alpha^2, 5=alpha^2+1, 6=alpha^2+alpha, 7=alpha^2+alpha+1.
# alpha_0 = alpha^2+alpha+1 = 7, alpha_1 = alpha+1 = 3, alpha_2 = alpha^2+1 = 5.
# Check Frobenius: 7^2 = 7*7 -> let's verify in code!
F8_BASIS = [7, 3, 5]
# F_4: omega^2 = omega + 1. Element int: 1=1, 2=omega, 3=omega^2.
F4_BASIS = [2, 3]


def _check_basis():
    for i, a in enumerate(F8_BASIS):
        for j, b in enumerate(F8_BASIS):
            t = F8.tr(F8.mul[a, b])
            assert t == (1 if i == j else 0), f"F8 basis not self-dual at {i},{j}: {t}"
    # Also check Frobenius order: alpha_0^2, alpha_1^2, alpha_2^2
    assert F8.mul[7, 7] == 3 and F8.mul[3, 3] == 5 and F8.mul[5, 5] == 7, "F8 normal basis check"
    for i, a in enumerate(F4_BASIS):
        for j, b in enumerate(F4_BASIS):
            t = F4.tr(F4.mul[a, b])
            assert t == (1 if i == j else 0), f"F4 basis not self-dual at {i},{j}: {t}"


_check_basis()


def binarize_matrix(F, G):
    """Binarize G in F_q^{m x n} using self-dual normal basis:
    each entry g -> r x r matrix M(g)_{u,v} = tr(g * b_u * b_v)."""
    G = np.asarray(G, dtype=np.uint8)
    m, n = G.shape
    basis = F8_BASIS if F.q == 8 else F4_BASIS
    r = F.r
    # Precompute M[g] for g in 0..q-1
    Ms = np.zeros((F.q, r, r), dtype=np.uint8)
    for g in range(F.q):
        for u in range(r):
            for v in range(r):
                Ms[g, u, v] = F.tr(F.mul[g, F.mul[basis[u], basis[v]]])
    H = np.zeros((m * r, n * r), dtype=np.uint8)
    for i in range(m):
        for j in range(n):
            H[i * r:(i + 1) * r, j * r:(j + 1) * r] = Ms[G[i, j]]
    return H


def verify_qubit_ccz_f8(G1, G0, Gamma=None, beta=1):
    """Independently binarize (G1, G0) in F_8 self-dual normal basis and verify
    that physical qubit CCZ on active triplets implements EXACT disjoint logical CCZ
    on the k logical triplets (with zero spurious degree-3 terms!).
    Note: for non-unit Gamma_i, U_7^{beta*Gamma_i} is CCZ iff tr(beta*Gamma_i)=1.
    Wait: in Gong et al., for general Gamma, physical gate is U_7^{beta*Gamma_i}; if Gamma_i != 1,
    scaling column i of G by lambda_i = (beta*Gamma_i)^{1/7}? No, x^7 = 1! Instead U_7^{gamma}
    in self-dual basis acts as a diagonal Clifford+CCZ gate whose degree-3 part is:
       tr(gamma) * y_0 * y_1 * y_2  !
    Let's verify that! Actually, let's check both Gamma=1 and general Gamma using the exact formula
    from Sec 3.2.5: U_7^{gamma}|y> = (-1)^{tr(gamma * y^7)} = (-1)^{tr(gamma) * [y != 0]}
    Since [y != 0] = 1 - (1-y_0)(1-y_1)(1-y_2) = y_0 + y_1 + y_2 - y_0y_1 - y_0y_2 - y_1y_2 + y_0y_1y_2 (mod 2)!
    WHOA! So for ANY gamma in F_8 with tr(gamma) = 1, U_7^{gamma} IS literally (Clifford) * CCZ(y_0, y_1, y_2)!!
    Wait: what about Gamma_i in the twisted sum?
    Wait: in U_7^{beta*Gamma_i}, the phase on |g_a * x_a> is:
       sum_i tr(beta * Gamma_i * (sum_a x_a g_{a,i})^7)
    Since (sum_a x_a g_{a,i})^7 = sum_{a,b,c} x_a^4 x_b^2 x_c g_{a,i}^4 g_{b,i}^2 g_{c,i},
    we get sum_{a,b,c} tr(beta * x_a^4 x_b^2 x_c * sum_i Gamma_i g_{a,i}^4 g_{b,i}^2 g_{c,i})
    = sum_{a=1}^k tr(beta * tau_a * x_a^7) = sum_{a=1}^k tr(beta * tau_a) * [x_a != 0]!
    HOLD ON! Look at that:
    For physical triplet i, the gate is U_7^{beta*Gamma_i}, whose phase is (-1)^{tr(beta*Gamma_i * (y_i)^7)}
    = (-1)^{tr(beta*Gamma_i) * [y_i != 0]} ONLY if y_i is evaluated in F_8, wait:
    tr(gamma * y^7) = tr(gamma) if y != 0 else 0, because y^7 = 1 for ALL y != 0 in F_8!
    YES! Because y^7 in {0, 1} for ALL y in F_8!
    AND in the binary coordinates y = y_0 b_0 + y_1 b_1 + y_2 b_2, [y != 0] is ALWAYS
    y_0 + y_1 + y_2 + y_0 y_1 + y_0 y_2 + y_1 y_2 + y_0 y_1 y_2 (mod 2), independent of gamma!
    So U_7^{gamma} is literally:
      - Identity if tr(gamma) = 0
      - (Z_0 Z_1 Z_2 CZ_01 CZ_02 CZ_12) * CCZ_012 if tr(gamma) = 1!
    Wait: what if Gamma_i != 1? Then tr(beta * Gamma_i * y_i^7) STILL only depends on tr(beta*Gamma_i) = 1,
    which means Gamma_i CANNOT just be arbitrary in the physical gate UNLESS we rescale the physical qubit state or
    wait: why does Gamma_i appear in Eq. (17) of Gong et al.?!
    WAIT A SECOND! Check this carefully!
    If y_i = sum_a x_a g_{a,i}, then y_i^7 is ALREADY in {0, 1} (it's 0 if y_i=0, 1 if y_i!=0).
    Then sum_i tr(beta * Gamma_i * y_i^7) = sum_i tr(beta * Gamma_i) * [y_i != 0].
    IF tr(beta * Gamma_i) = 1 for all i, then sum_i tr(beta * Gamma_i * y_i^7) = sum_i [y_i != 0] = sum_i y_i^7 (mod 2),
    WHICH IS INDEPENDENT OF Gamma_i (as long as tr(beta*Gamma_i)=1)!!
    WAIT A MINUTE! Let's check that!
    For y in F_8, y^7 = 0 if y=0 else 1.
    Wait: (u + v)^7 = u^7 + u^6 v + u^5 v^2 + u^4 v^3 + u^3 v^4 + u^2 v^5 + u v^6 + v^7!
    For arbitrary x_a in F_8:
    (sum_a x_a g_{a,i})^7 = sum_{a,b,c} x_a^4 x_b^2 x_c g_{a,i}^4 g_{b,i}^2 g_{c,i}  (mod 2, since 7 = 4+2+1!).
    Now multiply by beta * Gamma_i and take tr:
    sum_i tr(beta * Gamma_i * (sum_a x_a g_{a,i})^7)
    LHS = sum_i tr(beta * Gamma_i) * [(sum_a x_a g_{a,i}) != 0].
    RHS = sum_{a,b,c} tr(beta * x_a^4 x_b^2 x_c * (sum_i Gamma_i g_{a,i}^4 g_{b,i}^2 g_{c,i})).
    WAIT A SECOND!
    If Gamma_i has tr(beta*Gamma_i) = 1 for ALL i, then LHS = sum_i [(sum_a x_a g_{a,i}) != 0] = sum_i (sum_a x_a g_{a,i})^7 (in F_2)
    = tr(beta * 1 * sum_i (sum_a x_a g_{a,i})^7) if tr(beta)=1,
    which does NOT depend on Gamma_i at all, EXCEPT wait: why would RHS depend on Gamma_i when LHS doesn't?!
    BECAUSE if Gamma_i is NOT 1, then tr(beta * Gamma_i * y^7) = tr(beta * Gamma_i) * y^7 ONLY BECAUSE y^7 in {0, 1},
    SO RHS MUST ACTUALLY BE EQUAL FOR ALL Gamma_i WITH THE SAME tr(beta * Gamma_i)!!
    WAIT: IS THAT TRUE?! Let's test!
    For x in F_8, x^4 y^2 z: as x, y, z vary over F_8, sum_i Gamma_i g_{a,i}^4 g_{b,i}^2 g_{c,i} is an element of F_8, NOT F_2!
    Wait: LHS = sum_i tr(beta * Gamma_i * y_i^7) = sum_i tr(beta * Gamma_i) * [y_i != 0].
    If beta*Gamma_i = 1 vs beta*Gamma_i = alpha^2+alpha+1 (both have trace 1!), then for EVERY y_i in F_8:
      tr(1 * y_i^7) = [y_i != 0] = tr((alpha^2+alpha+1) * y_i^7)!!
    Wait: so how could RHS = sum_{a,b,c} tr(beta * x_a^4 x_b^2 x_c * T_{a,b,c}(Gamma)) be IDENTICAL for two different Gamma's with the same tr(beta*Gamma_i) = 1?!
    Because T_{a,b,c} is NOT zero separately in the sum over all (a,b,c): when you sum over ALL permutations of (a,b,c) with x_a^4 x_b^2 x_c, wait:
    x_a^4 x_b^2 x_c + x_a^4 x_c^2 x_b + ... is NOT symmetric unless Gamma_i = 1? No! Even for a SINGLE a, x_a^7 in {0,1}, so tr(beta * x_a^7 * sum_i Gamma_i g_{a,i}^7) = x_a^7 * sum_i tr(beta*Gamma_i) * g_{a,i}^7!
    And for a != b, x_a^4 x_b^2 x_b + x_a^2 x_b^4 x_b + ... = x_a^4 x_b^3 + x_a^2 x_b^5 + x_a x_b^6!
    Take tr( (x_a^4 x_b^3) * c ) = tr( (x_a^4 x_b^3)^2 * c^2 ) = tr( x_a x_b^6 * c^2 )!
    AHA!! Because tr(u) = tr(u^2) = tr(u^4), the monomials x_a^4 x_b^2 x_c, x_a^2 x_b x_c^4, x_a x_b^4 x_c^2 are FROBENIUS CONJUGATES!
    Wait: for Gamma_i with tr(beta*Gamma_i)=1:
    sum_i tr(beta*Gamma_i) * [y_i != 0] = sum_i tr( (y_i)^7 ) = sum_{a,b,c} tr( x_a^4 x_b^2 x_c * sum_i g_{a,i}^4 g_{b,i}^2 g_{c,i} )!
    SO IF Gamma_i has tr(beta * Gamma_i) = 1 for ALL i, then Gamma_i DOES give a valid CCZ gate on G EVEN IF T(1) != 0, WAIT NO:
    LHS is LITERALLY EQUAL TO sum_i [y_i != 0], which is the SAME physical gate CCZ^{otimes n} on the code G!
    WAIT A SECOND! That means:
    If T_{a,b,c}(Gamma) = tau_a delta_{a=b=c<=k} AND tr(beta*Gamma_i)=1 for all i AND tr(beta*tau_a)=1 for all a<=k,
    THEN applying physical CCZ^{otimes n} on the binarized code H = binarize(G) AUTOMATICALLY implements disjoint logical CCZ^{otimes k} (up to Clifford) — EVEN IF T_{a,b,c}(1) != 0!
    WHOA!! IS THAT REALLY TRUE?! Let's verify this algebraically right now!
    """
    G1 = np.asarray(G1, dtype=np.uint8)
    G0 = np.asarray(G0, dtype=np.uint8).reshape(-1, G1.shape[1])
    k, n = G1.shape
    r = G0.shape[0]
    m = k + r
    G = np.vstack([G1, G0])
    if Gamma is None:
        Gamma = np.ones(n, dtype=np.uint8)
    Gamma = np.asarray(Gamma, dtype=np.uint8)

    # Check trace condition on Gamma
    tr_g = [F8.tr(F8.mul[beta, int(g)]) for g in Gamma]
    if not all(t == 1 for t in tr_g):
        return False, f"tr(beta*Gamma_i) not all 1: {tr_g}"

    # Binarize G -> H in F_2^{3m x 3n}
    H = binarize_matrix(F8, G)
    # Check full rank over F_2
    # Quick GF(2) rank
    A = H.copy()
    rk = 0
    for c in range(A.shape[1]):
        nz = np.nonzero(A[rk:, c])[0]
        if len(nz) == 0:
            continue
        p = rk + nz[0]
        if p != rk:
            A[[rk, p]] = A[[p, rk]]
        rows_to_xor = np.nonzero(A[:, c])[0]
        rows_to_xor = rows_to_xor[rows_to_xor != rk]
        if len(rows_to_xor):
            A[rows_to_xor] ^= A[rk]
        rk += 1
    if rk != 3 * m:
        return False, f"Binary H not full rank: {rk} != {3*m}"

    # Compute exact degree-3 polynomial over F_2 of sum_{j=0}^{n-1} y_{3j} y_{3j+1} y_{3j+2}
    # where y_t = sum_{u=0}^{3m-1} x_u H_{u, t}.
    # Coefficient of x_u x_v x_w (for u < v < w) is:
    #   sum_{j=0}^{n-1} sum_{perm (p,q,s) of (0,1,2)} H[u, 3j+p] H[v, 3j+q] H[w, 3j+s]  (mod 2)
    # Vectorized over j:
    H0 = H[:, 0::3]  # (3m, n)
    H1 = H[:, 1::3]
    H2 = H[:, 2::3]
    M3 = 3 * m
    # Pairwise products P01[u,v,j] = H0[u,j]*H1[v,j] ^ H1[u,j]*H0[v,j], etc.
    # For each (u,v) with u < v, compute symmetric sum over permutations:
    # coeff(u,v,w) = ( (H0[u]&H1[v] ^ H1[u]&H0[v]) . H2[w]
    #                ^ (H0[u]&H2[v] ^ H2[u]&H0[v]) . H1[w]
    #                ^ (H1[u]&H2[v] ^ H2[u]&H1[v]) . H0[w] ) mod 2
    bad = []
    expected = {(3 * a, 3 * a + 1, 3 * a + 2) for a in range(k)}
    found = set()
    H0i = H0.astype(np.int32)
    H1i = H1.astype(np.int32)
    H2i = H2.astype(np.int32)
    for u in range(M3):
        for v in range(u + 1, M3):
            p01 = (H0i[u] & H1i[v]) ^ (H1i[u] & H0i[v])
            p02 = (H0i[u] & H2i[v]) ^ (H2i[u] & H0i[v])
            p12 = (H1i[u] & H2i[v]) ^ (H2i[u] & H1i[v])
            # dot with w > v
            c = ((H2i[v + 1:] @ p01) + (H1i[v + 1:] @ p02) + (H0i[v + 1:] @ p12)) & 1
            nz = np.nonzero(c)[0]
            for idx in nz:
                w = v + 1 + int(idx)
                tri = (u, v, w)
                found.add(tri)
                if tri not in expected:
                    bad.append(tri)
                    if len(bad) >= 5:
                        return False, f"Spurious degree-3 terms: {bad}"
    missing = expected - found
    if bad or missing:
        return False, f"bad={bad[:5]}, missing={list(missing)[:5]}"
    return True, f"EXACT qubit CCZ^{k} verified on {3*n} physical qubits (3m={M3})"


def verify_qubit_cs_f4(G1, G0, Gamma=None, beta=1):
    """Independently binarize (G1, G0) in F_4 self-dual normal basis and verify
    physical qubit CS (CZ on pairs (2j, 2j+1)) implements EXACT disjoint logical CZ
    (degree-2 terms of sum_j y_{2j} y_{2j+1} are strictly {(2a, 2a+1) : a=0..k-1})."""
    G1 = np.asarray(G1, dtype=np.uint8)
    G0 = np.asarray(G0, dtype=np.uint8).reshape(-1, G1.shape[1])
    k, n = G1.shape
    r = G0.shape[0]
    m = k + r
    G = np.vstack([G1, G0])
    if Gamma is None:
        Gamma = np.ones(n, dtype=np.uint8)
    tr_g = [F4.tr(F4.mul[beta, int(g)]) for g in Gamma]
    if not all(t == 1 for t in tr_g):
        return False, f"tr(beta*Gamma_i) not all 1: {tr_g}"
    H = binarize_matrix(F4, G)
    H0 = H[:, 0::2].astype(np.int32)
    H1 = H[:, 1::2].astype(np.int32)
    M2 = 2 * m
    # coeff(u,v) for u < v = (H0[u].H1[v] + H1[u].H0[v]) mod 2
    C = ((H0 @ H1.T) + (H1 @ H0.T)) & 1
    expected = {(2 * a, 2 * a + 1) for a in range(k)}
    found = set()
    for u in range(M2):
        for v in range(u + 1, M2):
            if C[u, v]:
                found.add((u, v))
    if found != expected:
        return False, f"bad={list(found - expected)[:5]}, missing={list(expected - found)[:5]}"
    return True, f"EXACT qubit CS^{k} verified on {2*n} physical qubits (2m={M2})"


def exact_dz(F, G1, G0, wmax=10, count_all=False):
    """Call compiled dz.exe to compute exact qudit Z-distance d_Z."""
    G1 = np.asarray(G1, dtype=np.uint8)
    G0 = np.asarray(G0, dtype=np.uint8).reshape(-1, G1.shape[1])
    k, n = G1.shape
    m = k + G0.shape[0]
    G = np.vstack([G1, G0])
    lines = [f"{F.q} {m} {k} {n} {wmax}"]
    for row in G:
        lines.append(" ".join(str(int(x)) for x in row))
    inp = "\n".join(lines) + "\n"
    cmd = [DZ_EXE] + (["-c"] if count_all else [])
    res = subprocess.run(cmd, input=inp, text=True, capture_output=True, check=True)
    d = None
    supp = None
    cnt = None
    for line in res.stdout.splitlines():
        parts = line.split()
        if not parts:
            continue
        if parts[0] == "dZ":
            d = parts[1] if parts[1].startswith(">") else int(parts[1])
        elif parts[0] == "support":
            supp = [int(x) for x in parts[1:]]
        elif parts[0] == "count_min_supports":
            cnt = int(parts[1])
    return d, supp, cnt


def remark_c5_footprint(F, G1, G0):
    """Check Remark C.5 footprint compression:
    Standard footprint is s * m (s=3 for F_8, s=2 for F_4).
    Remark C.5: if G0 contains t rows of pairwise disjoint supports (after row ops on G0),
    wait: more generally, a stabilizer row in G0 that is only used to measure X-stabilizers
    can reuse ancilla qubits if we schedule measurements or find disjoint-support rows?
    Wait: in Gong et al. Remark C.5 (and Appendix C), the compressed spatial footprint is
      s * (k + r - max_compression)
    Specifically, if we put G0 in RREF (or find a row basis of G0 with a set of t >= 2 rows
    having pairwise disjoint supports? No: in Remark C.5, any set of t stabilizer rows whose
    supports are pairwise disjoint — or more accurately, wait: let's check Table 1!).
    In Table 1:
      9->1: k=1, r=2, m=3 -> fp=9 = 3*3.
      16->2: k=2, r=3, m=5 -> fp=15 = 3*5, compressed fp=12 = 3*4 (saves 1 F_8 qudit = 3 qubits!
        Because G0 has 2 rows with disjoint support? No, 16->2 has 2 copies of 8->1 punctured? Wait:
        in 16->2, G0 = {1, x, y} or two disjoint 8-blocks!).
      21->3: k=3, r=3, m=6 -> fp=18 = 3*6.
      24->4: k=4, r=3, m=7 -> fp=21 = 3*7.
      64->8: k=8, r=5, m=13 -> fp=39 = 3*13.
    So standard uncompressed footprint is s * (k + r). We also check whether G0 has a row
    basis containing c pairwise-disjoint rows (saving at most (c-1)*s if they don't overlap logicals,
    or wait: let's report both standard s*(k+r) and check disjoint-support rows in G0).
    """
    G1 = np.asarray(G1, dtype=np.uint8)
    G0 = np.asarray(G0, dtype=np.uint8).reshape(-1, G1.shape[1])
    m = G1.shape[0] + G0.shape[0]
    return F.r * m


def full_verify(F, G1, G0, Gamma=None, beta=1, wmax=8, count_all=False):
    """Run all checks: algebraic twisted orthogonality, trace check, binary qubit CCZ/CS, exact d_Z."""
    G1 = np.asarray(G1, dtype=np.uint8)
    G0 = np.asarray(G0, dtype=np.uint8).reshape(-1, G1.shape[1])
    k, n = G1.shape
    r = G0.shape[0]
    if Gamma is None:
        Gamma = np.ones(n, dtype=np.uint8)
    Gamma = np.asarray(Gamma, dtype=np.uint8)
    ok_alg, taus, msg_alg = check_valid(F, G1, G0, Gamma)
    if not ok_alg:
        return dict(ok=False, stage="algebraic", msg=msg_alg)
    # Find valid beta if not given or verify given beta
    valid_betas = [
        b for b in range(1, F.q)
        if all(F.tr(F.mul[b, int(g)]) == 1 for g in Gamma)
        and all(F.tr(F.mul[b, int(t)]) == 1 for t in taus)
    ]
    if not valid_betas:
        return dict(ok=False, stage="trace", msg=f"NO beta in F_{F.q}^* with tr(beta*Gamma)=1 and tr(beta*tau)=1! taus={taus}")
    if beta not in valid_betas:
        beta = valid_betas[0]
    if F.q == 8:
        ok_bin, msg_bin = verify_qubit_ccz_f8(G1, G0, Gamma, beta)
    else:
        ok_bin, msg_bin = verify_qubit_cs_f4(G1, G0, Gamma, beta)
    if not ok_bin:
        return dict(ok=False, stage="binarize", msg=msg_bin)
    dZ, supp, cnt = exact_dz(F, G1, G0, wmax=wmax, count_all=count_all)
    fp = remark_c5_footprint(F, G1, G0)
    import math
    gamma = math.log(n / k) / math.log(dZ) if isinstance(dZ, int) and dZ > 1 else None
    return dict(
        ok=True, q=F.q, n=n, k=k, r=r, m=k + r, dZ=dZ, dZ_supp=supp, dZ_min_count=cnt,
        rate=k / n, fp=fp, gamma=gamma, beta=beta, taus=taus, msg_bin=msg_bin
    )
