"""EXACT F_4 (U_3 = S_0 S_1 CS^{-1} = diag(1, i, i, i)) verifier & search!
Phase of U_3 on y = y_0*omega + y_1*omega^2 is:
  i^{[y != 0]} = i^{y_0 + y_1 - y_0 y_1}  (mod 4)!
Wait: notice how CLEAN that is!
For y_j = (x A_j mod 2, x B_j mod 2):
  y_0 = sum_u A_u x_u - 2 sum_{u<u'} A_u A_{u'} x_u x_{u'}  (mod 4)
  y_1 = sum_u B_u x_u - 2 sum_{u<u'} B_u B_{u'} x_u x_{u'}  (mod 4)
  - y_0 y_1 = - sum_{u,v} A_u B_v x_u x_v
              + 2 sum_{u<u', v} A_u A_{u'} B_v x_u x_{u'} x_v
              + 2 sum_{u, v<v'} A_u B_v B_{v'} x_u x_v x_{v'}  (mod 4)
Sum all three mod 4!
  c1[u] = sum_j (A[u,j] + B[u,j] - A[u,j]*B[u,j]) mod 4  (= wt_{F_4}(row_u) mod 4!!).
  c2[u, v] (u < v) = sum_j ( -2 A_u A_v - 2 B_u B_v - A_u B_v - A_v B_u
                             + 2 A_u A_v (B_u + B_v) + 2 B_u B_v (A_u + A_v) ) mod 4!
  c3[u, v, w] (u < v < w) = sum_j ( A_u A_v B_w + A_u A_w B_v + A_v A_w B_u
                                  + B_u B_v A_w + B_u B_w A_v + B_v B_w A_u ) mod 2!
Check on Gong et al. Table 1 baselines: 21->4 (P^2(F_4), d=3) and 16->1 (A^2(F_4), d=4)!
Then attack P^2(F_4) + lines, A^3(F_4), P^3(F_4), Q^-(3,4), Q^+(3,4), Hermitian(45)!
"""
import numpy as np
from gf import F4
from verify import binarize_matrix, exact_dz
from baselines import projective_points, eval_projective_monomials, eval_affine_monomials
from mis import solve_mis


def u3_c1(a, b):
    return int(np.sum(a + b - a * b)) & 3


def u3_c2(a1, b1, a2, b2):
    val = int(np.sum(-(a1 * b2 + a2 * b1) + 2 * (a1 * a2 + b1 * b2 + a1 * a2 * (b1 + b2) + b1 * b2 * (a1 + a2))))
    return val & 3


def u3_c3(a1, b1, a2, b2, a3, b3):
    return int(np.sum(
        (a1 & a2) * b3 + (a1 & a3) * b2 + (a2 & a3) * b1
        + (b1 & b2) * a3 + (b1 & b3) * a2 + (b2 & b3) * a1
    )) & 1


def verify_f4_u3_exact(G1, G0):
    G1 = np.asarray(G1, dtype=np.uint8)
    G0 = np.asarray(G0, dtype=np.uint8).reshape(-1, G1.shape[1])
    k, n = G1.shape
    r = G0.shape[0]
    m = k + r
    G = np.vstack([G1, G0])
    if F4.rank(G) != m:
        return False, "not full rank over F_4"
    H = binarize_matrix(F4, G)
    A = H[:, 0::2].astype(np.int32)
    B = H[:, 1::2].astype(np.int32)
    M2 = 2 * m

    # c1[u]: for stabilizer u >= 2k, must be even (0 mod 2)! (Wait: for logical u < 2k, odd is fine = S gate!)
    for u in range(2 * k, M2):
        if (u3_c1(A[u], B[u]) & 1) != 0:
            return False, f"stab c1 odd at {u}"
    expected_cs = {(2 * a, 2 * a + 1) for a in range(k)}
    for u in range(M2):
        for v in range(u + 1, M2):
            c2 = u3_c2(A[u], B[u], A[v], B[v])
            if u >= 2 * k or v >= 2 * k:
                if c2 != 0:
                    return False, f"stab c2={c2} at {(u,v)}"
            else:
                if (c2 & 1) != int((u, v) in expected_cs):
                    return False, f"log c2={c2} at {(u,v)}"
    for u in range(M2):
        for v in range(u + 1, M2):
            p_aa = A[u] & A[v]
            p_bb = B[u] & B[v]
            p_ab = (A[u] & B[v]) ^ (A[v] & B[u])
            ab_w = A[v + 1:] ^ B[v + 1:]
            c = ((B[v + 1:] @ p_aa) + (A[v + 1:] @ p_bb) + (ab_w @ p_ab)) & 1
            if c.any():
                w = v + 1 + int(np.nonzero(c)[0][0])
                return False, f"c3 != 0 at {(u, v, w)}"
    return True, f"EXACT qubit CS^{k} (via U_3) verified on {2*n} physical qubits (2m={M2})"


def f4_u3_mis(S, V, time_limit=30):
    S = np.asarray(S, dtype=np.uint8)
    V = np.asarray(V, dtype=np.uint8)
    r, n = S.shape
    N = V.shape[0]
    HS = binarize_matrix(F4, S)
    HV = binarize_matrix(F4, V)
    AS, BS = HS[:, 0::2].astype(np.int32), HS[:, 1::2].astype(np.int32)
    AV, BV = HV[:, 0::2].astype(np.int32), HV[:, 1::2].astype(np.int32)

    for u in range(2 * r):
        if (u3_c1(AS[u], BS[u]) & 1) != 0:
            return None, f"S fails c1 at {u}"
        for v in range(u + 1, 2 * r):
            if u3_c2(AS[u], BS[u], AS[v], BS[v]) != 0:
                return None, f"S fails c2 at {(u, v)}"
            for w in range(v + 1, 2 * r):
                if u3_c3(AS[u], BS[u], AS[v], BS[v], AS[w], BS[w]) != 0:
                    return None, f"S fails c3 at {(u, v, w)}"

    single_ok = np.zeros(N, dtype=bool)
    for i in range(N):
        a0, b0 = AV[2 * i], BV[2 * i]
        a1, b1 = AV[2 * i + 1], BV[2 * i + 1]
        if (u3_c2(a0, b0, a1, b1) & 1) == 0:
            continue
        bad = False
        for u in range(2 * r):
            if u3_c2(a0, b0, AS[u], BS[u]) != 0 or u3_c2(a1, b1, AS[u], BS[u]) != 0:
                bad = True
                break
            if u3_c3(a0, b0, a1, b1, AS[u], BS[u]) != 0:
                bad = True
                break
        if bad:
            continue
        for u in range(2 * r):
            for v in range(u + 1, 2 * r):
                if u3_c3(a0, b0, AS[u], BS[u], AS[v], BS[v]) or u3_c3(a1, b1, AS[u], BS[u], AS[v], BS[v]):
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
            for p in (0, 2):
                for q in (0, 2):
                    if (u3_c2(ai[p], ai[p + 1], aj[q], aj[q + 1]) & 1) != 0:
                        bad = True
                        break
                if bad:
                    break
            if not bad:
                for q in (0, 2):
                    if u3_c3(ai[0], ai[1], ai[2], ai[3], aj[q], aj[q + 1]) or u3_c3(aj[0], aj[1], aj[2], aj[3], ai[q], ai[q + 1]):
                        bad = True
                        break
            if not bad:
                for p in (0, 2):
                    for q in (0, 2):
                        for u in range(2 * r):
                            if u3_c3(ai[p], ai[p + 1], aj[q], aj[q + 1], AS[u], BS[u]):
                                bad = True
                                break
                        if bad:
                            break
                    if bad:
                        break
            if bad:
                pairs.add((i, j))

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
                            if u3_c3(ai[p], ai[p + 1], aj[q], aj[q + 1], al[t], al[t + 1]):
                                bad = True
                                break
                        if bad:
                            break
                    if bad:
                        break
                if bad:
                    triples.append((i, j, l))

    print(f"  F4 U3 MIS: N={N}, single_ok={len(idx)}, pairs={len(pairs)}, triples={len(triples)}")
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
    saved = {}
    print("=== 1. CALIBRATE F_4 U_3 (CS -> CS) ON P^2(F_4) (21 -> 4, d=3) ===")
    p2 = projective_points(F4, 2)
    exps, V = eval_projective_monomials(F4, p2, deg_mod=1)
    idx = {e: i for i, e in enumerate(exps)}
    S = V[[idx[(1, 0, 0)], idx[(0, 1, 0)], idx[(0, 0, 1)]]]
    cand = [i for e, i in idx.items() if e not in {(1, 0, 0), (0, 1, 0), (0, 0, 1)}]
    sel, info = f4_u3_mis(S, V[cand], time_limit=20)
    print("  P^2(F_4) monomial MIS:", info)
    if sel:
        G1 = V[[cand[i] for i in sel]]
        ok, msg = verify_f4_u3_exact(G1, S)
        dZ, _, _ = exact_dz(F4, G1, S, wmax=5)
        print(f"  21->{len(sel)} dZ={dZ} fp={2*(len(sel)+len(S))} ok={ok} ({msg})")

    print("\n=== 2. ATTACK P^2(F_4) (n=21, d=3) WITH ALL 21 LINES (C(5,2)=10 ZERO PAIRS EACH) ===")
    cands = list(V)
    for (a, b, c) in p2:
        val = F4.vmul(a, p2[:, 0]) ^ F4.vmul(b, p2[:, 1]) ^ F4.vmul(c, p2[:, 2])
        on_l = np.nonzero(val == 0)[0]
        S_L = S[:, on_l]
        for r1, r2 in ((0, 1), (0, 2), (1, 2)):
            if F4.rank(S_L[[r1, r2]]) == 2:
                U, W = S_L[r1], S_L[r2]
                break
        for z1 in range(5):
            for z2 in range(z1 + 1, 5):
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
    sel2, info2 = f4_u3_mis(S, pool, time_limit=30)
    print("  P^2(F_4) + lines MIS:", info2)
    if sel2:
        G1 = pool[sel2]
        ok, msg = verify_f4_u3_exact(G1, S)
        dZ, _, _ = exact_dz(F4, G1, S, wmax=5)
        print(f"  >>> P^2(F_4)+lines: 21->{len(sel2)}, dZ={dZ}, rate={len(sel2)/21:.4f}, fp={2*(len(sel2)+len(S))}, ok={ok}")
        saved["f4_p2_d3_G1"] = G1
        saved["f4_p2_d3_G0"] = S

    print("\n=== 3. ATTACK A^2(F_4) (16), A^3(F_4) (64), P^3(F_4) (85), Q^-(3,4) (17), Q^+(3,4) (25), Hermitian(45) ===")
    pts16, exps16, V16 = eval_affine_monomials(F4, 2)
    idx16 = {e: i for i, e in enumerate(exps16)}
    for nm, stab_e in [("A2(F4)_d3", [(0, 0), (1, 0), (0, 1)]), ("A2(F4)_d4", [(0, 0), (1, 0), (0, 1), (2, 0), (0, 2)])]:
        S16 = V16[[idx16[e] for e in stab_e]]
        sel16, info16 = f4_u3_mis(S16, V16, time_limit=15)
        if sel16:
            G1 = V16[sel16]
            ok, msg = verify_f4_u3_exact(G1, S16)
            dZ, _, _ = exact_dz(F4, G1, S16, wmax=5)
            print(f"  {nm}: 16->{len(sel16)}, dZ={dZ}, rate={len(sel16)/16:.4f}, fp={2*(len(sel16)+len(S16))}, ok={ok}")

    # A^3(F_4) (n=64) d=3 and d=4!
    pts64, exps64, V64 = eval_affine_monomials(F4, 3)
    idx64 = {e: i for i, e in enumerate(exps64)}
    for nm, stab_e in [
        ("A3(F4)_d3", [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)]),
        ("A3(F4)_d4", [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (2, 0, 0), (0, 2, 0), (0, 0, 2)]),
    ]:
        S64 = V64[[idx64[e] for e in stab_e]]
        sel64, info64 = f4_u3_mis(S64, V64, time_limit=30)
        if sel64:
            G1 = V64[sel64]
            ok, msg = verify_f4_u3_exact(G1, S64)
            dZ, _, _ = exact_dz(F4, G1, S64, wmax=6)
            print(f"  >>> {nm}: 64->{len(sel64)}, dZ={dZ}, rate={len(sel64)/64:.4f}, fp={2*(len(sel64)+len(S64))}, ok={ok}")
            saved[f"f4_{nm}_G1"] = G1
            saved[f"f4_{nm}_G0"] = S64

    # P^3(F_4) (85), Q^-(3,4) (17), Q^+(3,4) (25), Hermitian(45)
    p3 = projective_points(F4, 3)
    X, Y, Z, W = p3[:, 0], p3[:, 1], p3[:, 2], p3[:, 3]
    qm4 = p3[(F4.vmul(X, Y) ^ F4.pw(Z, 2) ^ F4.vmul(Z, W) ^ F4.vmul(2, F4.pw(W, 2))) == 0]
    qp4 = p3[(F4.vmul(X, Y) ^ F4.vmul(Z, W)) == 0]
    herm4 = p3[(F4.pw(X, 3) ^ F4.pw(Y, 3) ^ F4.pw(Z, 3) ^ F4.pw(W, 3)) == 0]
    for nm, pts in [("Q-(3,4)_17", qm4), ("Q+(3,4)_25", qp4), ("Hermitian_45", herm4), ("P3(F4)_85", p3)]:
        exps_p, V_p = eval_projective_monomials(F4, pts, deg_mod=1)
        idx_p = {e: i for i, e in enumerate(exps_p)}
        stabs = [(1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)]
        if not all(e in idx_p for e in stabs):
            continue
        S_p = V_p[[idx_p[e] for e in stabs]]
        sel_p, info_p = f4_u3_mis(S_p, V_p, time_limit=30)
        print(f"  {nm} (n={len(pts)}): {info_p}")
        if sel_p:
            G1 = V_p[sel_p]
            ok, msg = verify_f4_u3_exact(G1, S_p)
            dZ, _, _ = exact_dz(F4, G1, S_p, wmax=6)
            print(f"    >>> {nm}: {len(pts)}->{len(sel_p)}, dZ={dZ}, rate={len(sel_p)/len(pts):.4f}, fp={2*(len(sel_p)+len(S_p))}, ok={ok}")
            saved[f"f4_{nm}_G1"] = G1
            saved[f"f4_{nm}_G0"] = S_p

    if saved:
        np.savez("f4_champions.npz", **saved)
        print("\nSaved f4_champions.npz!")


if __name__ == "__main__":
    main()
