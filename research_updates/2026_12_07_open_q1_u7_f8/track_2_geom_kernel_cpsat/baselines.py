"""Reproduce and verify Gong et al. (arXiv:2608.09727) Table 1 baselines over F_8 and F_4."""
import numpy as np
from gf import F8, F4
from mis import mis_with_rank
from verify import full_verify


def eval_affine_monomials(F, dim):
    """All points in F^dim and all monomials prod x_i^{e_i} with 0 <= e_i <= q-1."""
    q = F.q
    pts = np.array(np.meshgrid(*[np.arange(q, dtype=np.uint8)] * dim, indexing="ij")).reshape(dim, -1).T
    n = pts.shape[0]
    exps = np.array(np.meshgrid(*[np.arange(q)] * dim, indexing="ij")).reshape(dim, -1).T
    V = np.ones((len(exps), n), dtype=np.uint8)
    for d in range(dim):
        V = F.vmul(V, F.powt[pts[:, d][None, :], exps[:, d][:, None]])
    return pts, [tuple(int(x) for x in e) for e in exps], V


def projective_points(F, dim):
    """Canonical representatives of P^dim(F) (first nonzero coordinate = 1)."""
    q = F.q
    pts = []
    for first_nz in range(dim + 1):
        rest = np.array(np.meshgrid(*[np.arange(q, dtype=np.uint8)] * (dim - first_nz), indexing="ij")).reshape(dim - first_nz, -1).T if dim > first_nz else np.zeros((1, 0), dtype=np.uint8)
        for row in rest:
            p = [0] * first_nz + [1] + [int(x) for x in row]
            pts.append(p)
    return np.array(pts, dtype=np.uint8)


def eval_projective_monomials(F, pts, deg_mod=1):
    """Evaluate all monomials X_0^{e_0}...X_d^{e_d} with 0 <= e_i <= q-1 and sum e_i = deg_mod (mod q-1) (sum > 0).
    Wait: for projective homogeneity of degree d = 1 mod (q-1), scaling a point by c scales the monomial by c^d = c!
    Then in the twisted product g_a^4 g_b^2 g_c (for F_8), scaling point by c scales g_a^4 g_b^2 g_c by c^{4+2+1} = c^7 = 1!!
    So ANY homogeneous monomial of degree 1 mod (q-1) is WELL-DEFINED up to consistent scaling on P^d(F_q)!
    (For F_4, g_a^2 g_b scales by c^{2+1} = c^3 = 1 for degree 1 mod 3!)"""
    q = F.q
    dim1 = pts.shape[1]
    exps = []
    from itertools import product
    for e in product(range(q), repeat=dim1):
        s = sum(e)
        if s > 0 and s % (q - 1) == deg_mod % (q - 1):
            exps.append(e)
    n = pts.shape[0]
    V = np.ones((len(exps), n), dtype=np.uint8)
    for d in range(dim1):
        col_e = np.array([e[d] for e in exps], dtype=np.int64)[:, None]
        V = F.vmul(V, F.powt[pts[:, d][None, :], col_e])
    # Deduplicate identical vectors (since e.g. X^7 and 1 agree on X!=0, etc.)
    uniq = {}
    keep_e = []
    keep_v = []
    for e, v in zip(exps, V):
        key = v.tobytes()
        if key not in uniq and np.any(v):
            uniq[key] = e
            keep_e.append(e)
            keep_v.append(v)
    return keep_e, np.array(keep_v, dtype=np.uint8)


def run_baselines():
    print("=== 1. F_8: 8 -> 2 (d=2) on A^1(F_8) ===")
    pts, exps, V = eval_affine_monomials(F8, 1)
    idx_map = {e: i for i, e in enumerate(exps)}
    S = V[[idx_map[(0,)]]]
    cand = [i for e, i in idx_map.items() if e != (0,)]
    sel, info = mis_with_rank(F8, S, V[cand], time_limit=10)
    G1 = V[[cand[i] for i in sel]]
    res = full_verify(F8, G1, S, wmax=4, count_all=True)
    print("  Result:", res)

    print("\n=== 2. F_8: 9 -> 1 (d=3) on P^1(F_8) ===")
    pts = projective_points(F8, 1)
    exps, V = eval_projective_monomials(F8, pts, deg_mod=1)
    idx_map = {e: i for i, e in enumerate(exps)}
    S = V[[idx_map[(1, 0)], idx_map[(0, 1)]]]
    cand = [i for e, i in idx_map.items() if e not in {(1, 0), (0, 1)}]
    sel, info = mis_with_rank(F8, S, V[cand], time_limit=10)
    G1 = V[[cand[i] for i in sel]]
    res = full_verify(F8, G1, S, wmax=5, count_all=True)
    print("  Result:", res, "exps:", [exps[cand[i]] for i in sel])

    print("\n=== 3. F_8: 24 -> 4 (d=3) Klein quartic X^3 Y + Y^3 Z + Z^3 X = 0 in P^2(F_8) ===")
    p2 = projective_points(F8, 2)
    X, Y, Z = p2[:, 0], p2[:, 1], p2[:, 2]
    val = F8.vmul(F8.pw(X, 3), Y) ^ F8.vmul(F8.pw(Y, 3), Z) ^ F8.vmul(F8.pw(Z, 3), X)
    kq = p2[val == 0]
    print(f"  Klein quartic points: {len(kq)}")
    exps, V = eval_projective_monomials(F8, kq, deg_mod=1)
    idx_map = {e: i for i, e in enumerate(exps)}
    S = V[[idx_map[(1, 0, 0)], idx_map[(0, 1, 0)], idx_map[(0, 0, 1)]]]
    cand = [i for e, i in idx_map.items() if e not in {(1, 0, 0), (0, 1, 0), (0, 0, 1)}]
    sel, info = mis_with_rank(F8, S, V[cand], time_limit=15)
    print("  MIS info:", info)
    if sel is not None:
        G1 = V[[cand[i] for i in sel]]
        res = full_verify(F8, G1, S, wmax=5, count_all=True)
        print("  Result:", res, "exps:", [exps[cand[i]] for i in sel])

    print("\n=== 4. F_8: 64 -> 8 (d=4) on A^2(F_8) with G_0={1,x,y,x^2,y^2} ===")
    pts, exps, V = eval_affine_monomials(F8, 2)
    idx_map = {e: i for i, e in enumerate(exps)}
    stab_e = [(0, 0), (1, 0), (0, 1), (2, 0), (0, 2)]
    S = V[[idx_map[e] for e in stab_e]]
    cand = [i for e, i in idx_map.items() if e not in set(stab_e)]
    sel, info = mis_with_rank(F8, S, V[cand], time_limit=30)
    print("  MIS info:", info)
    if sel is not None:
        G1 = V[[cand[i] for i in sel]]
        res = full_verify(F8, G1, S, wmax=5)
        print("  Result:", res, "exps:", [exps[cand[i]] for i in sel])

    print("\n=== 5. F_4: 21 -> 4 (d=3) on P^2(F_4) ===")
    p2_4 = projective_points(F4, 2)
    print(f"  P^2(F_4) points: {len(p2_4)}")
    exps, V = eval_projective_monomials(F4, p2_4, deg_mod=1)
    idx_map = {e: i for i, e in enumerate(exps)}
    S = V[[idx_map[(1, 0, 0)], idx_map[(0, 1, 0)], idx_map[(0, 0, 1)]]]
    cand = [i for e, i in idx_map.items() if e not in {(1, 0, 0), (0, 1, 0), (0, 0, 1)}]
    sel, info = mis_with_rank(F4, S, V[cand], time_limit=15)
    print("  MIS info:", info)
    if sel is not None:
        G1 = V[[cand[i] for i in sel]]
        res = full_verify(F4, G1, S, wmax=5, count_all=True)
        print("  Result:", res, "exps:", [exps[cand[i]] for i in sel])


if __name__ == "__main__":
    run_baselines()
