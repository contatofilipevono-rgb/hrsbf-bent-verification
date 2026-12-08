"""Test S x F_8 strips (|S|=2,4,6 -> n=16,32,48) at d=3 and d=4, Q^+(3,8) (n=81),
P^1 x F_8 (n=72), and plane curves/subsets in P^2(F_8) over F_8!"""
import numpy as np
from itertools import combinations
from gf import F8, twisted_triples
from mis import mis_with_rank
from verify import full_verify
from kernel_search import linear_kernel, filter_valid_extensions
from baselines import eval_affine_monomials, projective_points, eval_projective_monomials
from attack_p2_and_ovoids import eval_proj_monomials_fast


def test_strips_s_x_f8():
    print("================ 1. STRIPS S x F_8 (n = 16, 32, 48) AT d=3 AND d=4 ================")
    # Notice: for |S| in {2, 4, 6}, different choices of S up to affine map ax+b!
    # For |S|=4:
    #   (a) 2-dim F_2-subspace H = {0, 1, 2, 3} (sum_{x in H} x^a = 0 for a=0,1,2,4,6? Check!)
    #   (b) non-subspace S = {0, 1, 2, 4}
    #   (c) S = {1, 2, 4, 7} (all nonzero!)
    # For |S|=6:
    #   Only 1 affine orbit (complement of 2 points, e.g. F_8 \ {0, 1} or F_8 \ {6, 7})!
    # Wait: let's check ALL orbits of |S|=4 and |S|=6!
    pts_full, exps_full, V_full = eval_affine_monomials(F8, 2)
    idx_full = {e: i for i, e in enumerate(exps_full)}

    strip_configs = [
        ("S4_subspace_{0,1,2,3}", {0, 1, 2, 3}),
        ("S4_nonaffine_{0,1,2,4}", {0, 1, 2, 4}),
        ("S4_nonzero_{1,2,4,7}", {1, 2, 4, 7}),
        ("S4_subspace_nz_{1,3,5,7}", {1, 3, 5, 7}),  # coset of H (tr(x)=1!)
        ("S6_drop_{0,1}", {2, 3, 4, 5, 6, 7}),
        ("S6_drop_{6,7}", {0, 1, 2, 3, 4, 5}),
        ("S2_{0,1}", {0, 1}),
    ]

    for sname, Sset in strip_configs:
        mask = np.isin(pts_full[:, 0], list(Sset))
        n = int(mask.sum())
        V = V_full[:, mask]
        # Deduplicate rows of V
        uniq = {}
        keep_e, keep_v = [], []
        for e, v in zip(exps_full, V):
            k = v.tobytes()
            if k not in uniq and np.any(v):
                uniq[k] = e
                keep_e.append(e)
                keep_v.append(v)
        V_u = np.array(keep_v, dtype=np.uint8)
        idx_u = {e: i for i, e in enumerate(keep_e)}

        for dlabel, stab_e in [("d3", [(0, 0), (1, 0), (0, 1)]), ("d4", [(0, 0), (1, 0), (0, 1), (2, 0), (0, 2)])]:
            if dlabel == "d4" and len(Sset) < 4:
                continue
            S_mat = V_full[[idx_full[e] for e in stab_e]][:, mask]
            if F8.rank(S_mat) < len(stab_e):
                continue
            T_s = twisted_triples(F8, S_mat)
            if T_s.any():
                print(f"  {sname} (n={n}) {dlabel}: stabs NOT twisted-orth (T_nz={int(np.count_nonzero(T_s))})")
                continue
            # 1) Monomial MIS
            sel, info = mis_with_rank(F8, S_mat, V_u, time_limit=20, verbose=False)
            k_mon = len(sel) if sel else 0
            # 2) Also harvest non-monomial candidates from K_lin(S_mat) and run MIS!
            K = linear_kernel(S_mat)
            nonmon, exh = filter_valid_extensions(S_mat, K, max_enum=300000, n_samples=150000)
            # Merge monomials + non-monomials (up to 300)
            seen = set()
            pool = []
            for arr in (V_u, nonmon[:240]):
                for v in arr:
                    nz = np.nonzero(v)[0]
                    if len(nz) == 0:
                        continue
                    vn = F8.mul[F8.inv[int(v[nz[0]])], v]
                    key = vn.tobytes()
                    if key not in seen:
                        seen.add(key)
                        pool.append(vn)
            pool = np.array(pool, dtype=np.uint8)
            sel2, info2 = mis_with_rank(F8, S_mat, pool, time_limit=30, verbose=False)
            if sel2:
                G1 = pool[sel2]
                res = full_verify(F8, G1, S_mat, wmax=6)
                print(f"  {sname:26s} (n={n:2d}) {dlabel}: k_mon={k_mon:2d}, k_nonmon={len(sel2):2d}, dZ={res['dZ']}, rate={res['rate']:.4f}, fp={res['fp']:2d}, gamma={res['gamma']:.4f}, dimK={len(K)}, ok={res['ok']}")
            else:
                print(f"  {sname:26s} (n={n:2d}) {dlabel}: k_mon={k_mon:2d}, k_nonmon=0, dimK={len(K)}")


def test_qplus_and_p1xf8():
    print("\n================ 2. Q^+(3,8) = P^1 x P^1 (n=81) AND P^1 x F_8 (n=72) ================")
    p3 = projective_points(F8, 3)
    X, Y, Z, W = p3[:, 0], p3[:, 1], p3[:, 2], p3[:, 3]
    qplus = p3[(F8.vmul(X, Y) ^ F8.vmul(Z, W)) == 0]
    print(f"  |Q^+(3,8)| = {len(qplus)}")
    exps, V = eval_proj_monomials_fast(F8, qplus, deg_mod=1)
    idx = {e: i for i, e in enumerate(exps)}
    S = V[[idx[e] for e in [(1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)]]]
    T = twisted_triples(F8, S)
    print(f"  Q^+(3,8) deg=1: mon={len(V)}, stab T_nz={int(np.count_nonzero(T))}")
    if not T.any():
        cand = [i for e, i in idx.items() if e not in {(1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)}]
        sel, info = mis_with_rank(F8, S, V[cand], time_limit=30)
        if sel:
            G1 = V[[cand[i] for i in sel]]
            res = full_verify(F8, G1, S, wmax=5)
            print("  Q^+(3,8) deg=1 Result:", res)

    # P^1(F_8) x P^1(F_8) deg=2 (r=8 even-wt deg-2 monomials)
    exps2, V2 = eval_proj_monomials_fast(F8, qplus, deg_mod=2)
    idx2 = {e: i for i, e in enumerate(exps2)}
    low2 = [e for e in exps2 if sum(e) == 2]
    even_low2 = [e for e in low2 if int(np.count_nonzero(V2[idx2[e]])) % 2 == 0]
    keep = []
    R = np.zeros((0, len(qplus)), dtype=np.uint8)
    for e in even_low2:
        row = V2[[idx2[e]]]
        if F8.rank(np.vstack([R, row])) > len(R):
            R = np.vstack([R, row])
            keep.append(e)
    T2 = twisted_triples(F8, R)
    print(f"  Q^+(3,8) deg=2: even_low2={len(even_low2)}, rank={len(R)}, T_nz={int(np.count_nonzero(T2))}")
    if not T2.any():
        cand2 = [i for e, i in idx2.items() if e not in set(keep)]
        sel2, info2 = mis_with_rank(F8, R, V2[cand2], time_limit=30)
        if sel2:
            G1 = V2[[cand2[i] for i in sel2]]
            res = full_verify(F8, G1, R, wmax=6)
            print("  Q^+(3,8) deg=2 Result:", res)


def test_p2_curves_and_unions():
    print("\n================ 3. P^2(F_8) UNIONS OF LINES, CONICS & HIGHER-GENUS CURVES ================")
    p2 = projective_points(F8, 2)
    X, Y, Z = p2[:, 0], p2[:, 1], p2[:, 2]

    # Build a menu of interesting subsets of P^2(F_8)
    subsets = {}
    # Unions of k concurrent lines through (0,0,1): Y = c*X (c in S) plus X=0
    for k_lines in (2, 3, 4, 5, 6, 7):
        # k_lines through (0,0,1)
        m = (X == 0)
        for c in range(k_lines - 1):
            m |= (Y == F8.mul[c, X])
        subsets[f"Concurrent_{k_lines}_lines"] = p2[m]
    # 3 non-concurrent lines (triangle X*Y*Z=0 -> 24 pts)
    subsets["Triangle_3lines_24"] = p2[(X == 0) | (Y == 0) | (Z == 0)]
    # 4 lines in general position: X*Y*Z*(X+Y+Z)=0 -> 30 pts
    subsets["4lines_genpos_30"] = p2[(X == 0) | (Y == 0) | (Z == 0) | ((X ^ Y ^ Z) == 0)]
    # 5 lines: add X + 2Y + 3Z = 0 -> 35 pts
    subsets["5lines_genpos_35"] = p2[(X == 0) | (Y == 0) | (Z == 0) | ((X ^ Y ^ Z) == 0) | ((X ^ F8.mul[2, Y] ^ F8.mul[3, Z]) == 0)]
    # Complement of 2 lines (56 pts)
    subsets["P2_minus_2lines_56"] = p2[(X != 0) & (Y != 0)]
    # Complement of 3 concurrent lines (48 pts)
    subsets["P2_minus_3conclines_48"] = p2[(X != 0) & (Y != 0) & (X != Y)]
    # Complement of triangle (49 pts)
    subsets["Torus_49"] = p2[(X != 0) & (Y != 0) & (Z != 0)]
    # Trace-0 curves in A^2(F_8) embedded in P^2(F_8):
    # (a) y^2 + y = x^3 + c*x + d (elliptic/hyperelliptic)
    for d in (0, 1, 2, 3):
        # y^2*z + y*z^2 = x^3 + c*x*z^2 + d*z^3
        for c in (0, 1, 2):
            lhs = F8.vmul(F8.pw(Y, 2), Z) ^ F8.vmul(Y, F8.pw(Z, 2))
            rhs = F8.pw(X, 3) ^ F8.vmul(c, F8.vmul(X, F8.pw(Z, 2))) ^ F8.vmul(d, F8.pw(Z, 3))
            pts = p2[lhs == rhs]
            if len(pts) >= 14:
                subsets[f"Ell_c{c}_d{d}_n{len(pts)}"] = pts
    # (b) Artin-Schreier genus-2/3 curves: y^2*z^3 + y*z^4 = x^5 + c*x^3*z^2 + d*x*z^4
    for c in (0, 1, 2):
        for d in (0, 1, 2):
            lhs = F8.vmul(F8.pw(Y, 2), F8.pw(Z, 3)) ^ F8.vmul(Y, F8.pw(Z, 4))
            rhs = F8.pw(X, 5) ^ F8.vmul(c, F8.vmul(F8.pw(X, 3), F8.pw(Z, 2))) ^ F8.vmul(d, F8.vmul(X, F8.pw(Z, 4)))
            pts = p2[lhs == rhs]
            if len(pts) >= 16:
                subsets[f"AS5_c{c}_d{d}_n{len(pts)}"] = pts
    # (c) Symmetric / cyclic quartics & quintics in P^2(F_8):
    # X^4 + Y^4 + Z^4 + ... = 0, X^3 Y + Y^3 Z + Z^3 X + c X Y Z (...)
    for name, expr in [
        ("Quartic_sym_X4Y4Z4_X2Y2", F8.pw(X, 4) ^ F8.pw(Y, 4) ^ F8.pw(Z, 4) ^ F8.vmul(F8.pw(X, 2), F8.pw(Y, 2)) ^ F8.vmul(F8.pw(Y, 2), F8.pw(Z, 2)) ^ F8.vmul(F8.pw(Z, 2), F8.pw(X, 2))),
        ("Quintic_X4Y_Y4Z_Z4X", F8.vmul(F8.pw(X, 4), Y) ^ F8.vmul(F8.pw(Y, 4), Z) ^ F8.vmul(F8.pw(Z, 4), X)),
        ("Sextic_X5Y_Y5Z_Z5X", F8.vmul(F8.pw(X, 5), Y) ^ F8.vmul(F8.pw(Y, 5), Z) ^ F8.vmul(F8.pw(Z, 5), X)),
        ("Septic_X6Y_Y6Z_Z6X", F8.vmul(F8.pw(X, 6), Y) ^ F8.vmul(F8.pw(Y, 6), Z) ^ F8.vmul(F8.pw(Z, 6), X)),
        ("Tr_XY_Z2_0", np.array([F8.tr(int(v)) for v in F8.vmul(X, Y)], dtype=np.uint8)),
        ("Hermitian_like_X3Y3Z3_XYZ", F8.pw(X, 3) ^ F8.pw(Y, 3) ^ F8.pw(Z, 3) ^ F8.vmul(X, F8.vmul(Y, Z))),
    ]:
        pts = p2[expr == 0]
        if len(pts) >= 12:
            subsets[f"{name}_n{len(pts)}"] = pts

    for name, pts in subsets.items():
        n = len(pts)
        exps, V = eval_proj_monomials_fast(F8, pts, deg_mod=1)
        idx = {e: i for i, e in enumerate(exps)}
        stabs = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
        if not all(e in idx for e in stabs):
            continue
        S = V[[idx[e] for e in stabs]]
        if F8.rank(S) < 3:
            continue
        T_s = twisted_triples(F8, S)
        if T_s.any():
            continue
        cand = [i for e, i in idx.items() if e not in set(stabs)]
        sel, info = mis_with_rank(F8, S, V[cand], time_limit=15, verbose=False)
        k_mon = len(sel) if sel else 0
        # Also try quick non-monomial extension!
        if k_mon > 0:
            G1 = V[[cand[i] for i in sel]]
            res = full_verify(F8, G1, S, wmax=5)
            print(f"  {name:32s} n={n:2d}: k_mon={k_mon:2d}, dZ={res['dZ']}, rate={res['rate']:.4f}, fp={res['fp']:2d}, gamma={res['gamma']:.4f}")
        else:
            # Check if non-monomial kernel has logicals!
            K = linear_kernel(S)
            nonmon, _ = filter_valid_extensions(S, K, max_enum=100000, n_samples=50000)
            if len(nonmon) > 0:
                print(f"  {name:32s} n={n:2d}: k_mon=0, BUT nonmon={len(nonmon)} (dimK={len(K)})!")


if __name__ == "__main__":
    test_strips_s_x_f8()
    test_qplus_and_p1xf8()
    test_p2_curves_and_unions()
