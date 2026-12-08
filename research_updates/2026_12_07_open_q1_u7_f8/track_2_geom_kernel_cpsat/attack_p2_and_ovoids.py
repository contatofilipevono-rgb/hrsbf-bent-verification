"""Attack P^2(F_8) high-distance (d=5,6,7), P^3(F_8) ovoids Q^-(3,8) & Tits ovoid (n=65, d=4,5,6),
and punctured P^2(F_8) subsets (hyperovals, complements, curves)."""
import numpy as np
from itertools import product
from gf import F8, twisted_triples
from mis import mis_with_rank
from verify import full_verify
from baselines import projective_points, eval_projective_monomials


def eval_proj_monomials_fast(F, pts, deg_mod, max_vars_deg=None):
    """Evaluate all monomials X_0^{e_0}...X_d^{e_d} with 0 <= e_i <= q-1, sum e_i = deg_mod mod (q-1), sum > 0.
    Wait: for P^3(F_8), 8^4 = 4096 total tuples, ~585 with sum = deg_mod mod 7 -> super fast!"""
    q = F.q
    dim1 = pts.shape[1]
    exps = []
    for e in product(range(q), repeat=dim1):
        s = sum(e)
        if s > 0 and s % (q - 1) == deg_mod % (q - 1):
            if max_vars_deg is None or s <= max_vars_deg:
                exps.append(e)
    n = pts.shape[0]
    V = np.ones((len(exps), n), dtype=np.uint8)
    for d in range(dim1):
        col_e = np.array([e[d] for e in exps], dtype=np.int64)[:, None]
        V = F.vmul(V, F.powt[pts[:, d][None, :], col_e])
    uniq = {}
    keep_e, keep_v = [], []
    for e, v in zip(exps, V):
        key = v.tobytes()
        if key not in uniq and np.any(v):
            uniq[key] = e
            keep_e.append(e)
            keep_v.append(v)
    return keep_e, np.array(keep_v, dtype=np.uint8)


def test_p2_high_d():
    print("\n================ P^2(F_8) HIGH-DISTANCE (d=5, 6, 7) ================")
    p2 = projective_points(F8, 2)
    # 1. deg=4: drop (0,1,3) and (0,3,1) from the 12 even-weight deg-4 monomials -> r=10
    exps4, V4 = eval_proj_monomials_fast(F8, p2, deg_mod=4)
    idx4 = {e: i for i, e in enumerate(exps4)}
    low4 = [e for e in exps4 if sum(e) == 4 and 0 in e]
    # Check dropping 2 elements: one from {(0,1,3),(1,3,0),(3,0,1)} and one from {(0,3,1),(3,1,0),(1,0,3)}
    drop_sets = [
        {(0, 1, 3), (0, 3, 1)},
        {(0, 1, 3), (1, 0, 3)},
    ]
    for ds in drop_sets:
        stabs = [e for e in low4 if e not in ds]
        S = V4[[idx4[e] for e in stabs]]
        T = twisted_triples(F8, S)
        print(f"  P^2 deg=4 drop={ds}: r={len(stabs)}, T_nz={int(np.count_nonzero(T))}")
        if not T.any():
            cand = [i for e, i in idx4.items() if e not in set(stabs)]
            sel, info = mis_with_rank(F8, S, V4[cand], time_limit=30)
            print("    MIS:", info)
            if sel:
                G1 = V4[[cand[i] for i in sel]]
                res = full_verify(F8, G1, S, wmax=7)
                print("    Result:", res)
                print("    logical exps:", [exps4[cand[i]] for i in sel])

    # 2. deg=5: drop 2 elements from the 15 even-weight deg-5 monomials -> r=13
    exps5, V5 = eval_proj_monomials_fast(F8, p2, deg_mod=5)
    idx5 = {e: i for i, e in enumerate(exps5)}
    low5 = [e for e in exps5 if sum(e) == 5 and 0 in e]
    stabs5 = [e for e in low5 if e not in {(0, 2, 3), (0, 3, 2)}]
    S5 = V5[[idx5[e] for e in stabs5]]
    T5 = twisted_triples(F8, S5)
    print(f"  P^2 deg=5 drop 2: r={len(stabs5)}, T_nz={int(np.count_nonzero(T5))}")
    if not T5.any():
        cand = [i for e, i in idx5.items() if e not in set(stabs5)]
        sel, info = mis_with_rank(F8, S5, V5[cand], time_limit=30)
        print("    MIS:", info)
        if sel:
            G1 = V5[[cand[i] for i in sel]]
            res = full_verify(F8, G1, S5, wmax=8)
            print("    Result:", res)

    # 3. deg=3: try dropping 1 or 2 from the 9 even-weight deg-3 monomials — does d_Z stay 5 with larger k?
    exps3, V3 = eval_proj_monomials_fast(F8, p2, deg_mod=3)
    idx3 = {e: i for i, e in enumerate(exps3)}
    low3 = [e for e in exps3 if sum(e) == 3 and 0 in e]
    for drop in [(2, 1, 0), (3, 0, 0)]:
        stabs = [e for e in low3 if e != drop]
        S = V3[[idx3[e] for e in stabs]]
        cand = [i for e, i in idx3.items() if e not in set(stabs)]
        sel, info = mis_with_rank(F8, S, V3[cand], time_limit=20, verbose=False)
        if sel:
            G1 = V3[[cand[i] for i in sel]]
            res = full_verify(F8, G1, S, wmax=6)
            print(f"  P^2 deg=3 drop {drop}: r={len(stabs)}, k={len(sel)}, dZ={res.get('dZ')}, fp={res.get('fp')}, ok={res.get('ok')}")


def test_ovoids_p3():
    print("\n================ P^3(F_8) OVOIDS: Q^-(3,8) & TITS OVOID (n=65) ================")
    p3 = projective_points(F8, 3)
    print(f"  |P^3(F_8)| = {len(p3)}")

    # Find an irreducible quadratic t^2 + t + a over F_8 (i.e. tr(a) = 1, e.g. a = 1 since tr(1)=1!)
    assert F8.tr(1) == 1
    # Elliptic quadric Q^-(3, 8): X*Y + Z^2 + Z*W + W^2 = 0
    X, Y, Z, W = p3[:, 0], p3[:, 1], p3[:, 2], p3[:, 3]
    val = F8.vmul(X, Y) ^ F8.pw(Z, 2) ^ F8.vmul(Z, W) ^ F8.pw(W, 2)
    qminus = p3[val == 0]
    print(f"  |Q^-(3, 8)| = {len(qminus)}")

    # Tits ovoid: {(1, x, y, x*y + x^6 + y^4) : x,y in F_8} U {(0,0,0,1)}
    tits = []
    for x in range(8):
        for y in range(8):
            w = int(F8.mul[x, y]) ^ int(F8.powt[x, 6]) ^ int(F8.powt[y, 4])
            tits.append([1, x, y, w])
    tits.append([0, 0, 0, 1])
    tits = np.array(tits, dtype=np.uint8)
    print(f"  |Tits ovoid| = {len(tits)}")

    for name, pts in [("Q^-(3,8)", qminus), ("Tits_ovoid", tits)]:
        print(f"\n--- {name} (n={len(pts)}), deg=1 (G_0={{X,Y,Z,W}}, r=4, guaranteed d_Z>=4!) ---")
        exps, V = eval_proj_monomials_fast(F8, pts, deg_mod=1)
        idx = {e: i for i, e in enumerate(exps)}
        stabs = [(1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)]
        S = V[[idx[e] for e in stabs]]
        T_s = twisted_triples(F8, S)
        print(f"  deg=1: total monomials={len(V)}, stab T_nz={int(np.count_nonzero(T_s))}")
        if not T_s.any():
            cand = [i for e, i in idx.items() if e not in set(stabs)]
            sel, info = mis_with_rank(F8, S, V[cand], time_limit=60)
            print("  MIS:", info)
            if sel:
                G1 = V[[cand[i] for i in sel]]
                res = full_verify(F8, G1, S, wmax=6)
                print("  Result:", res)
                print("  logical exps:", [exps[cand[i]] for i in sel])
        else:
            print("  Stabs not twisted-orthogonal! Checking weights of X,Y,Z,W:", [int(np.count_nonzero(row)) for row in S])

        print(f"\n--- {name} (n={len(pts)}), deg=2 ---")
        exps2, V2 = eval_proj_monomials_fast(F8, pts, deg_mod=2)
        idx2 = {e: i for i, e in enumerate(exps2)}
        low2 = [e for e in exps2 if sum(e) == 2]
        # Check rank and twisted orthogonality of all deg-2 monomials
        S2 = V2[[idx2[e] for e in low2]]
        print(f"  deg=2: total mon={len(V2)}, low2={len(low2)}, rank(low2)={F8.rank(S2)}, wts={[int(np.count_nonzero(row)) for row in S2]}")
        # Keep linearly independent even-weight subset
        even_low2 = [e for e in low2 if int(np.count_nonzero(V2[idx2[e]])) % 2 == 0]
        # Check pairwise / triple twisted orthogonality on even_low2
        if even_low2:
            S2e = V2[[idx2[e] for e in even_low2]]
            T2 = twisted_triples(F8, S2e)
            print(f"  even_low2={len(even_low2)}, rank={F8.rank(S2e)}, T_nz={int(np.count_nonzero(T2))}")
            if not T2.any():
                # Reduce to linearly independent basis of S2e
                keep = []
                R = np.zeros((0, len(pts)), dtype=np.uint8)
                for e in even_low2:
                    row = V2[[idx2[e]]]
                    if F8.rank(np.vstack([R, row])) > len(R):
                        R = np.vstack([R, row])
                        keep.append(e)
                cand = [i for e, i in idx2.items() if e not in set(keep)]
                sel, info = mis_with_rank(F8, R, V2[cand], time_limit=60)
                print("  deg=2 MIS:", info)
                if sel:
                    G1 = V2[[cand[i] for i in sel]]
                    res = full_verify(F8, G1, R, wmax=7)
                    print("  deg=2 Result:", res)


def test_hyperoval_and_punctured_p2():
    print("\n================ PUNCTURED P^2(F_8) SUBSETS ================")
    p2 = projective_points(F8, 2)
    X, Y, Z = p2[:, 0], p2[:, 1], p2[:, 2]

    # 1. Hyperoval (10 pts): conic X*Y + Z^2 = 0 (9 pts) + nucleus (0,0,1) (1 pt) -> wait: tangent lines to XY+Z^2=0 all pass through (0,0,1)?
    # Check: d/dX = Y, d/dY = X, d/dZ = 0 -> tangents at (x,y,z) are y X + x Y = 0, ALL pass through (0,0,1)! YES!
    conic_mask = (F8.vmul(X, Y) ^ F8.pw(Z, 2)) == 0
    nuc_mask = (X == 0) & (Y == 0) & (Z == 1)
    hyperoval_mask = conic_mask | nuc_mask
    # 2. Klein quartic mask (24 pts) and its complement (49 pts)
    kq_mask = (F8.vmul(F8.pw(X, 3), Y) ^ F8.vmul(F8.pw(Y, 3), Z) ^ F8.vmul(F8.pw(Z, 3), X)) == 0
    # 3. Complement of hyperoval (63 pts), complement of conic (64 pts), complement of 2 lines (56 pts)
    # 4. Hermitian-like / Fermat cubic X^3 + Y^3 + Z^3 = 0, or smooth cubic, or union of 3 lines (24 pts), 4 lines (30 pts)
    fermat3_mask = (F8.pw(X, 3) ^ F8.pw(Y, 3) ^ F8.pw(Z, 3)) == 0
    # 5. Artin-Schreier / plane curves over F_8:
    #    - Y^2 Z + Y Z^2 = X^3 (elliptic curve! check |C|!)
    ell1_mask = (F8.vmul(F8.pw(Y, 2), Z) ^ F8.vmul(Y, F8.pw(Z, 2)) ^ F8.pw(X, 3)) == 0
    #    - Y^2 Z + Y Z^2 = X^3 + Z^3 (twist!)
    ell2_mask = (F8.vmul(F8.pw(Y, 2), Z) ^ F8.vmul(Y, F8.pw(Z, 2)) ^ F8.pw(X, 3) ^ F8.pw(Z, 3)) == 0
    #    - Y^2 Z + Y Z^2 = X^3 + X Z^2 + Z^3
    ell3_mask = (F8.vmul(F8.pw(Y, 2), Z) ^ F8.vmul(Y, F8.pw(Z, 2)) ^ F8.pw(X, 3) ^ F8.vmul(X, F8.pw(Z, 2)) ^ F8.pw(Z, 3)) == 0

    subsets = [
        ("Hyperoval_10", p2[hyperoval_mask]),
        ("Complement_Hyperoval_63", p2[~hyperoval_mask]),
        ("Complement_Conic_64", p2[~conic_mask]),
        ("Complement_KQ_49", p2[~kq_mask]),
        ("Fermat_cubic", p2[fermat3_mask]),
        ("Elliptic_1", p2[ell1_mask]),
        ("Elliptic_2", p2[ell2_mask]),
        ("Elliptic_3", p2[ell3_mask]),
    ]
    for name, pts in subsets:
        exps, V = eval_proj_monomials_fast(F8, pts, deg_mod=1)
        idx = {e: i for i, e in enumerate(exps)}
        stabs = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
        if not all(e in idx for e in stabs):
            print(f"  {name} (n={len(pts)}): missing coord")
            continue
        S = V[[idx[e] for e in stabs]]
        T_s = twisted_triples(F8, S)
        if T_s.any():
            print(f"  {name} (n={len(pts)}): stabs T_nz={int(np.count_nonzero(T_s))}, wts={[int(np.count_nonzero(r)) for r in S]}")
            continue
        cand = [i for e, i in idx.items() if e not in set(stabs)]
        sel, info = mis_with_rank(F8, S, V[cand], time_limit=20, verbose=False)
        if sel:
            G1 = V[[cand[i] for i in sel]]
            res = full_verify(F8, G1, S, wmax=5)
            print(f"  {name} (n={len(pts)}): k={len(sel)}, dZ={res.get('dZ')}, rate={res.get('rate'):.4f}, fp={res.get('fp')}, gamma={res.get('gamma'):.4f}, ok={res.get('ok')}")
        else:
            print(f"  {name} (n={len(pts)}): no logicals (info={info})")


if __name__ == "__main__":
    test_p2_high_d()
    test_ovoids_p3()
    test_hyperoval_and_punctured_p2()
