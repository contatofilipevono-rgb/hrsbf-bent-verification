"""EXACT F_4 (CS -> CS) binary mod-4 verifier + Gong et al. Table 1 reproduction (21->4 d=3, 16->1 d=4)
+ attack to beat BOTH records over F_4!

Exact binary verification of physical CS^{otimes n} on H = binarize(F_4, G) in F_2^{2m x 2n}:
  CS |y_0, y_1> = i^{y_0 y_1} |y_0, y_1>  (Wait: or S_0^3 S_1^3 CS = (-i)^{[y != 0]}!).
  Let's check BOTH directly by expanding P(x) = sum_{j=0}^{n-1} y_{2j}(x) y_{2j+1}(x) (mod 4)
  into its exact multilinear polynomial over Z_4:
    P(x) = sum_u c1[u] x_u + sum_{u<v} c2[u,v] x_u x_v
         + 2 * sum_{u<v<w} c3[u,v,w] x_u x_v x_w
         + 2 * sum_{u<v<w<t} c4[u,v,w,t] x_u x_v x_w x_t  (mod 4)!
  Using exact algebraic expansion of y_{2j} = (sum_u A_{u,j} x_u) mod 2 = sum_u A_{u,j} x_u - 2 sum_{u<u'} A_{u,j} A_{u',j} x_u x_{u'} (mod 4):
    y_{2j} * y_{2j+1} (mod 4) =
      sum_{u, v} A_{u,j} B_{v,j} x_u x_v
      - 2 sum_{u<u', v} A_{u,j} A_{u',j} B_{v,j} x_u x_{u'} x_v
      - 2 sum_{u, v<v'} A_{u,j} B_{v,j} B_{v',j} x_u x_v x_{v'}   (mod 4)!!
  WAIT A SECOND!! Notice there is NO degree-4 term because 4 * (A A B B) = 0 mod 4!!
  Let's double check that!
  (a - 2 p)(b - 2 q) = a b - 2 a q - 2 b p + 4 p q = a b - 2 a q - 2 b p (mod 4)!!
  SO P(x) (mod 4) HAS DEGREE AT MOST 3!!
  Let's compute exact c1[u] (mod 4), c2[u,v] (mod 4), c3[u,v,w] (mod 2):
    - From u=v in first term: A_{u,j} B_{u,j} x_u  -> adds to c1[u] (mod 4)
    - From u != v in first term: (A_{u,j} B_{v,j} + A_{v,j} B_{u,j}) x_u x_v -> adds to c2[u,v] (mod 4)
    - From -2 A_{u,j} A_{u',j} B_{v,j} x_u x_{u'} x_v:
      * if v == u or v == u': collapses to x_u x_{u'} -> adds 2 * A_{u,j} A_{u',j} (B_{u,j} + B_{u',j}) to c2[u, u'] (mod 4)!
      * if v != u, u': adds 1 (mod 2) to c3[sort(u, u', v)]!
    - From -2 A_{u,j} B_{v,j} B_{v',j} x_u x_v x_{v'}:
      * if u == v or u == v': collapses to x_v x_{v'} -> adds 2 * B_{v,j} B_{v',j} (A_{v,j} + A_{v',j}) to c2[v, v'] (mod 4)!
      * if u != v, v': adds 1 (mod 2) to c3[sort(u, v, v')]!
  And notice: for ANY F_4 code G, let's check BOTH this exact binary mod-4 polynomial AND
  what algebraic tensor over F_4 characterizes exact CS^{otimes k}!
"""
import numpy as np
from gf import F4
from verify import binarize_matrix, exact_dz
from baselines import projective_points, eval_projective_monomials, eval_affine_monomials
from mis import solve_mis


def verify_f4_cs_mod4(G1, G0):
    """Exact binary mod-4 verification of transversal CS^{otimes n} on H = binarize(F_4, [G1; G0]).
    Returns (ok, msg, details).
    Condition for exact logical CS^{otimes k} up to logical Clifford (CZ, S, Z) and stabilizer Pauli Z:
      1. c3[u,v,w] == 0 (mod 2) for ALL u < v < w  (zero CCZ!)
      2. For u < v:
         - if u >= 2k or v >= 2k (touches a stabilizer): c2[u,v] == 0 (mod 4)!  (zero CS or CZ on stabilizers!)
         - if u < 2k and v < 2k:
             c2[u,v] % 2 == 1  iff (u, v) == (2a, 2a+1) for some a < k!
      3. For u >= 2k (stabilizer): c1[u] % 2 == 0! (at most Pauli Z, zero S on stabilizers!)
    """
    G1 = np.asarray(G1, dtype=np.uint8)
    G0 = np.asarray(G0, dtype=np.uint8).reshape(-1, G1.shape[1])
    k, n = G1.shape
    r = G0.shape[0]
    m = k + r
    G = np.vstack([G1, G0])
    if F4.rank(G) != m:
        return False, "not full rank over F_4", {}
    H = binarize_matrix(F4, G)
    A = H[:, 0::2].astype(np.int32)  # (2m, n)
    B = H[:, 1::2].astype(np.int32)  # (2m, n)
    M2 = 2 * m

    # c1[u] = sum_j A[u,j] B[u,j] mod 4
    c1 = np.sum(A * B, axis=1) & 3
    bad_c1 = [u for u in range(2 * k, M2) if (c1[u] & 1) != 0]

    # c2[u, v] for u < v
    c2 = np.zeros((M2, M2), dtype=np.int32)
    for u in range(M2):
        for v in range(u + 1, M2):
            val = int(np.sum(A[u] * B[v] + A[v] * B[u]))
            # collapse terms (mod 4 -> +2 mod 4 = -2 mod 4)
            col = int(np.sum(A[u] * A[v] * (B[u] + B[v]) + B[u] * B[v] * (A[u] + A[v])))
            c2[u, v] = (val + 2 * col) & 3

    expected_cs = {(2 * a, 2 * a + 1) for a in range(k)}
    bad_c2 = []
    for u in range(M2):
        for v in range(u + 1, M2):
            val = c2[u, v]
            if u >= 2 * k or v >= 2 * k:
                if val != 0:
                    bad_c2.append((u, v, int(val)))
            else:
                want_odd = (u, v) in expected_cs
                if (val & 1) != int(want_odd):
                    bad_c2.append((u, v, int(val)))

    # c3[u, v, w] (mod 2) for u < v < w:
    # sum_j ( A[u]A[v]B[w] + A[u]A[w]B[v] + A[v]A[w]B[u] + B[u]B[v]A[w] + B[u]B[w]A[v] + B[v]B[w]A[u] ) mod 2
    bad_c3 = []
    for u in range(M2):
        for v in range(u + 1, M2):
            p_aa = A[u] & A[v]
            p_bb = B[u] & B[v]
            p_ab = (A[u] & B[v]) ^ (A[v] & B[u])
            # for w > v: (p_aa . B[w] + p_bb . A[w] + p_ab . (A[w] ^ B[w])) mod 2
            ab_w = A[v + 1:] ^ B[v + 1:]
            c = ((B[v + 1:] @ p_aa) + (A[v + 1:] @ p_bb) + (ab_w @ p_ab)) & 1
            nz = np.nonzero(c)[0]
            for idx in nz:
                bad_c3.append((u, v, v + 1 + int(idx)))
                if len(bad_c3) >= 5:
                    break
        if len(bad_c3) >= 5:
            break

    ok = (not bad_c1) and (not bad_c2) and (not bad_c3)
    msg = f"ok={ok}, bad_c1={bad_c1[:3]}, bad_c2={bad_c2[:4]}, bad_c3={bad_c3[:4]}"
    return ok, msg, dict(c1=c1, bad_c1=bad_c1, bad_c2=bad_c2, bad_c3=bad_c3)


def f4_cs_mis(S, V, time_limit=30):
    """Exact CP-SAT MIS for F_4 CS -> CS over candidate vectors V with fixed stabilizers S!
    Uses the EXACT binary mod-4 conditions directly on pairs and triples of candidates!
    Notice:
      - Stabilizer block S (r rows -> 2r binary rows): must satisfy c1_s even, c2_ss = 0 mod 4, c3_sss = 0 mod 2!
      - Single candidate A (1 F_4 row -> 2 binary rows): must satisfy c2(A, A) odd, c2(A, S) = 0 mod 4, c3(A, S, S) = 0, c3(A, A, S) = 0!
      - Pair (A, B): forbidden if c2(A, B) is odd OR c3(A, B, S) != 0 OR c3(A, A, B) != 0 OR c3(A, B, B) != 0!
      - Triple (A, B, C): forbidden if c3(A, B, C) != 0!
    """
    S = np.asarray(S, dtype=np.uint8)
    V = np.asarray(V, dtype=np.uint8)
    r, n = S.shape
    N = V.shape[0]
    HS = binarize_matrix(F4, S)
    HV = binarize_matrix(F4, V)
    AS, BS = HS[:, 0::2].astype(np.int32), HS[:, 1::2].astype(np.int32)
    AV, BV = HV[:, 0::2].astype(np.int32), HV[:, 1::2].astype(np.int32)

    def check_c2_pair(a1, b1, a2, b2):
        val = int(np.sum(a1 * b2 + a2 * b1))
        col = int(np.sum(a1 * a2 * (b1 + b2) + b1 * b2 * (a1 + a2)))
        return (val + 2 * col) & 3

    def check_c3_triple(a1, b1, a2, b2, a3, b3):
        return int(np.sum(
            (a1 & a2) * b3 + (a1 & a3) * b2 + (a2 & a3) * b1
            + (b1 & b2) * a3 + (b1 & b3) * a2 + (b2 & b3) * a1
        )) & 1

    # Check S alone
    ok_s, msg_s, _ = verify_f4_cs_mod4(np.zeros((0, n), dtype=np.uint8), S)
    # Wait: verify_f4_cs_mod4 handles k=0! Let's check directly:
    for u in range(2 * r):
        if (int(np.sum(AS[u] * BS[u])) & 1) != 0:
            return None, f"S fails c1 at {u}"
        for v in range(u + 1, 2 * r):
            if check_c2_pair(AS[u], BS[u], AS[v], BS[v]) != 0:
                return None, f"S fails c2 at {(u, v)}"
            for w in range(v + 1, 2 * r):
                if check_c3_triple(AS[u], BS[u], AS[v], BS[v], AS[w], BS[w]) != 0:
                    return None, f"S fails c3 at {(u, v, w)}"

    # Filter single_ok
    single_ok = np.zeros(N, dtype=bool)
    for i in range(N):
        a0, b0 = AV[2 * i], BV[2 * i]
        a1, b1 = AV[2 * i + 1], BV[2 * i + 1]
        if (check_c2_pair(a0, b0, a1, b1) & 1) == 0:
            continue
        bad = False
        for u in range(2 * r):
            if check_c2_pair(a0, b0, AS[u], BS[u]) != 0 or check_c2_pair(a1, b1, AS[u], BS[u]) != 0:
                bad = True
                break
            if check_c3_triple(a0, b0, a1, b1, AS[u], BS[u]) != 0:
                bad = True
                break
        if bad:
            continue
        for u in range(2 * r):
            for v in range(u + 1, 2 * r):
                if check_c3_triple(a0, b0, AS[u], BS[u], AS[v], BS[v]) or check_c3_triple(a1, b1, AS[u], BS[u], AS[v], BS[v]):
                    bad = True
                    break
            if bad:
                break
        single_ok[i] = not bad

    idx = [i for i in range(N) if single_ok[i]]
    pairs = set()
    triples = []
    for ii, i in enumerate(idx):
        ai = (AV[2 * i], BV[2 * i], AV[2 * i + 1], BV[2 * i + 1])
        for jj in range(ii + 1, len(idx)):
            j = idx[jj]
            aj = (AV[2 * j], BV[2 * j], AV[2 * j + 1], BV[2 * j + 1])
            bad = False
            # c2 between any of 2 rows of i and 2 rows of j must be EVEN (0 mod 2)!
            for p in (0, 2):
                for q in (0, 2):
                    if (check_c2_pair(ai[p], ai[p + 1], aj[q], aj[q + 1]) & 1) != 0:
                        bad = True
                        break
                if bad:
                    break
            if not bad:
                # c3(i0, i1, j0/j1) and c3(j0, j1, i0/i1)
                for q in (0, 2):
                    if check_c3_triple(ai[0], ai[1], ai[2], ai[3], aj[q], aj[q + 1]):
                        bad = True
                        break
                    if check_c3_triple(aj[0], aj[1], aj[2], aj[3], ai[q], ai[q + 1]):
                        bad = True
                        break
            if not bad:
                # c3(i_p, j_q, s_u)
                for p in (0, 2):
                    for q in (0, 2):
                        for u in range(2 * r):
                            if check_c3_triple(ai[p], ai[p + 1], aj[q], aj[q + 1], AS[u], BS[u]):
                                bad = True
                                break
                        if bad:
                            break
                    if bad:
                        break
            if bad:
                pairs.add((i, j))

    # Triples among idx
    for ii, i in enumerate(idx):
        ai = (AV[2 * i], BV[2 * i], AV[2 * i + 1], BV[2 * i + 1])
        for jj in range(ii + 1, len(idx)):
            j = idx[jj]
            if (i, j) in pairs:
                continue
            aj = (AV[2 * j], BV[2 * j], AV[2 * j + 1], BV[2 * j + 1])
            for kk in range(jj + 1, len(idx)):
                l = idx[kk]
                if (i, l) in pairs or (j, l) in pairs:
                    continue
                al = (AV[2 * l], BV[2 * l], AV[2 * l + 1], BV[2 * l + 1])
                bad = False
                for p in (0, 2):
                    for q in (0, 2):
                        for t in (0, 2):
                            if check_c3_triple(ai[p], ai[p + 1], aj[q], aj[q + 1], al[t], al[t + 1]):
                                bad = True
                                break
                        if bad:
                            break
                    if bad:
                        break
                if bad:
                    triples.append((i, j, l))

    print(f"  F4 CS MIS: N={N}, single_ok={len(idx)}, pairs={len(pairs)}, triples={len(triples)}")
    cuts = []
    for _ in range(30):
        sel, opt, bnd = solve_mis(N, single_ok, pairs, triples, time_limit=time_limit, workers=8, extra_cuts=cuts)
        if not sel:
            return None, "infeasible"
        G = np.vstack([V[sel], S])
        if F4.rank(G) == G.shape[0]:
            return sel, dict(optimal=opt, bound=bnd, k=len(sel))
        R = S.copy()
        chosen = []
        for s in sel:
            if F4.rank(np.vstack([R, V[[s]]])) > len(R):
                R = np.vstack([R, V[[s]]])
                chosen.append(s)
            else:
                cuts.append(chosen + [s])
                break
    return None, "too many cuts"


def main():
    print("=== 1. CALIBRATE F_4 CS -> CS ON P^2(F_4) (21 -> 4, d=3) ===")
    p2 = projective_points(F4, 2)
    exps, V = eval_projective_monomials(F4, p2, deg_mod=1)
    idx = {e: i for i, e in enumerate(exps)}
    S = V[[idx[(1, 0, 0)], idx[(0, 1, 0)], idx[(0, 0, 1)]]]
    cand = [i for e, i in idx.items() if e not in {(1, 0, 0), (0, 1, 0), (0, 0, 1)}]
    sel, info = f4_cs_mis(S, V[cand], time_limit=20)
    print("  P^2(F_4) monomial MIS:", info)
    if sel:
        G1 = V[[cand[i] for i in sel]]
        ok, msg, _ = verify_f4_cs_mod4(G1, S)
        dZ, supp, _ = exact_dz(F4, G1, S, wmax=5)
        print(f"  21->k={len(sel)} verify={ok} ({msg}), dZ={dZ}, fp={2*(len(sel)+len(S))}")

    print("\n=== 2. ATTACK P^2(F_4) (n=21, d=3) WITH ALL 21 LINE INDICATORS! ===")
    cands = list(V)
    for (a, b, c) in p2:
        val = F4.vmul(a, p2[:, 0]) ^ F4.vmul(b, p2[:, 1]) ^ F4.vmul(c, p2[:, 2])
        on_l = np.nonzero(val == 0)[0]
        S_L = S[:, on_l]
        for r1, r2 in ((0, 1), (0, 2), (1, 2)):
            if F4.rank(S_L[[r1, r2]]) == 2:
                U, W = S_L[r1], S_L[r2]
                break
        # On P^1(F_4) (5 pts), U^2 W^2 has deg 4 = 1 mod 3 and wt 3! Wait: U^2 W^2 vanishes at U=0, W=0 -> wt=3!
        # Wait: check ALL 3-pt indicators on on_l (C(5,2)=10 choices of 2 zeros!)
        for z1 in range(5):
            for z2 in range(z1 + 1, 5):
                # Linear forms vanishing at on_l[z1] and on_l[z2]
                # L1 = W(z1)*U + U(z1)*W
                L1 = F4.vmul(W[z1], U) ^ F4.vmul(U[z1], W)
                L2 = F4.vmul(W[z2], U) ^ F4.vmul(U[z2], W)
                v = np.zeros(len(p2), dtype=np.uint8)
                v[on_l] = F4.vmul(F4.pw(L1, 2), F4.pw(L2, 2))
                cands.append(v)
    seen = set()
    pool = []
    for v in cands:
        nz = np.nonzero(v)[0]
        if len(nz) == 0:
            continue
        vn = F4.mul[F4.inv[int(v[nz[0]])], v]
        key = vn.tobytes()
        if key not in seen:
            seen.add(key)
            pool.append(vn)
    pool = np.array(pool, dtype=np.uint8)
    sel2, info2 = f4_cs_mis(S, pool, time_limit=30)
    print("  P^2(F_4) monomials + lines MIS:", info2)
    if sel2:
        G1 = pool[sel2]
        ok, msg, _ = verify_f4_cs_mod4(G1, S)
        dZ, supp, _ = exact_dz(F4, G1, S, wmax=5)
        print(f"  >>> P^2(F_4) RESULT: n=21, k={len(sel2)}, dZ={dZ}, rate={len(sel2)/21:.4f}, fp={2*(len(sel2)+len(S))}, ok={ok}")

    print("\n=== 3. ATTACK A^2(F_4) (n=16), A^3(F_4) (n=64), P^3(F_4) (n=85), Q^-(3,4) (n=17), Q^+(3,4) (n=25) ===")
    # A^2(F_4) d=4: G_0 = {1, x, y, x^2, y^2} (16 -> 1 baseline!)
    pts16, exps16, V16 = eval_affine_monomials(F4, 2)
    idx16 = {e: i for i, e in enumerate(exps16)}
    S16 = V16[[idx16[e] for e in [(0, 0), (1, 0), (0, 1), (2, 0), (0, 2)]]]
    sel16, info16 = f4_cs_mis(S16, V16, time_limit=20)
    print("  A^2(F_4) d=4:", info16)
    if sel16:
        G1 = V16[sel16]
        ok, msg, _ = verify_f4_cs_mod4(G1, S16)
        dZ, _, _ = exact_dz(F4, G1, S16, wmax=5)
        print(f"    16->{len(sel16)}, dZ={dZ}, fp={2*(len(sel16)+len(S16))}, ok={ok}")

    # A^3(F_4) (n=64) at d=4: G_0 = {1, x, y, z, x^2, y^2, z^2} (r=7!)
    pts64, exps64, V64 = eval_affine_monomials(F4, 3)
    idx64 = {e: i for i, e in enumerate(exps64)}
    S64_d4 = V64[[idx64[e] for e in [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (2, 0, 0), (0, 2, 0), (0, 0, 2)]]]
    sel64, info64 = f4_cs_mis(S64_d4, V64, time_limit=30)
    print("  A^3(F_4) d=4 (n=64, r=7):", info64)
    if sel64:
        G1 = V64[sel64]
        ok, msg, _ = verify_f4_cs_mod4(G1, S64_d4)
        dZ, _, _ = exact_dz(F4, G1, S64_d4, wmax=6)
        print(f"    >>> A^3(F_4) d=4: 64->{len(sel64)}, dZ={dZ}, rate={len(sel64)/64:.4f}, fp={2*(len(sel64)+len(S64_d4))}, ok={ok}")

    # P^2(F_4) (n=21) at d=4: deg=2 mod 3 (all 6 quadratics? check!)
    exps21_2, V21_2 = eval_projective_monomials(F4, p2, deg_mod=2)
    idx21_2 = {e: i for i, e in enumerate(exps21_2)}
    S21_d4 = V21_2[[idx21_2[e] for e in [(2, 0, 0), (0, 2, 0), (0, 0, 2), (1, 1, 0), (1, 0, 1), (0, 1, 1)]]]
    sel21_d4, info21_d4 = f4_cs_mis(S21_d4, V21_2, time_limit=20)
    print("  P^2(F_4) d=4 (n=21, r=6):", info21_d4)
    if sel21_d4:
        G1 = V21_2[sel21_d4]
        ok, msg, _ = verify_f4_cs_mod4(G1, S21_d4)
        dZ, _, _ = exact_dz(F4, G1, S21_d4, wmax=6)
        print(f"    >>> P^2(F_4) d=4: 21->{len(sel21_d4)}, dZ={dZ}, rate={len(sel21_d4)/21:.4f}, fp={2*(len(sel21_d4)+len(S21_d4))}, ok={ok}")

    # Q^-(3,4) (n=17) and Q^+(3,4) (n=25) and P^3(F_4) (n=85)!
    p3 = projective_points(F4, 3)
    X, Y, Z, W = p3[:, 0], p3[:, 1], p3[:, 2], p3[:, 3]
    # Irreducible quad over F_4: t^2 + t + omega = 0 (since tr(omega) = 1!)
    qm4 = p3[(F4.vmul(X, Y) ^ F4.pw(Z, 2) ^ F4.vmul(Z, W) ^ F4.vmul(2, F4.pw(W, 2))) == 0]
    qp4 = p3[(F4.vmul(X, Y) ^ F4.vmul(Z, W)) == 0]
    # Hermitian surface X^3 + Y^3 + Z^3 + W^3 = 0 in P^3(F_4) -> 45 points!
    herm4 = p3[(F4.pw(X, 3) ^ F4.pw(Y, 3) ^ F4.pw(Z, 3) ^ F4.pw(W, 3)) == 0]
    for nm, pts in [("Q-(3,4)_17", qm4), ("Q+(3,4)_25", qp4), ("Hermitian_45", herm4), ("P3(F4)_85", p3)]:
        exps_p, V_p = eval_projective_monomials(F4, pts, deg_mod=1)
        idx_p = {e: i for i, e in enumerate(exps_p)}
        stabs = [(1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)]
        if not all(e in idx_p for e in stabs):
            continue
        S_p = V_p[[idx_p[e] for e in stabs]]
        sel_p, info_p = f4_cs_mis(S_p, V_p, time_limit=30)
        print(f"  {nm} (n={len(pts)}): {info_p}")
        if sel_p:
            G1 = V_p[sel_p]
            ok, msg, _ = verify_f4_cs_mod4(G1, S_p)
            dZ, _, _ = exact_dz(F4, G1, S_p, wmax=5)
            print(f"    >>> {nm}: {len(pts)}->{len(sel_p)}, dZ={dZ}, rate={len(sel_p)/len(pts):.4f}, fp={2*(len(sel_p)+len(S_p))}, ok={ok}")


if __name__ == "__main__":
    main()
