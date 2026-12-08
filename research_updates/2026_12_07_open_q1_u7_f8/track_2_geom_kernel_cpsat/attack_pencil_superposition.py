"""Attack the Pencil-Superposition Family over F_8 (d=3):
  - Affine parallel-line strips S x F_8 (|S| = 2, 4, 6, 8 -> n = 16, 32, 48, 64)
  - Projective concurrent-line pencils in P^2(F_8) (L = 3, 5, 7, 9 lines -> n = 25, 41, 57, 73)
Fix the L disjoint line logicals v_c = [y == c] * x^6 (all pairwise disjoint, wt=7 each),
compute the EXACT linear kernel K_lin(M) of M = [line_logicals; G_0], harvest BOTH structured
f(y) * x^a (a in 0..6, ALL f: S -> F_8!) AND general non-monomial vectors in K_lin(M),
and run CP-SAT MIS to pack the MAXIMUM possible stacked logicals on top of the L line logicals!
"""
import numpy as np
from itertools import product
from gf import F8, twisted_triples
from mis import mis_with_rank
from verify import full_verify
from kernel_search import linear_kernel, filter_valid_extensions
from baselines import eval_affine_monomials, projective_points
from push_nonmonomial_champions import extend_with_cpsat


def attack_affine_pencil(name, S_vals, line_exp=6, time_limit=45):
    """S_vals subset F_8 (|S| even: 2, 4, 6, 8). Points = {(x, y) : x in F_8, y in S_vals}, n = 8*|S|."""
    pts = np.array([[x, y] for y in S_vals for x in range(8)], dtype=np.uint8)
    n = len(pts)
    x, y = pts[:, 0], pts[:, 1]
    L = len(S_vals)
    # Stabilizers G_0 = {1, x, y}
    S_stab = np.vstack([np.ones(n, dtype=np.uint8), x, y])
    assert not twisted_triples(F8, S_stab).any(), "stabs not orth"

    # L disjoint line logicals: [y == c] * x^{line_exp} (wt 7 each!)
    line_G1 = []
    for c in S_vals:
        v = np.zeros(n, dtype=np.uint8)
        m = (y == c)
        v[m] = F8.pw(x[m], line_exp)
        line_G1.append(v)
    line_G1 = np.array(line_G1, dtype=np.uint8)
    # Also check: for |S|=8 (A^2(F_8)), what about adding the extra axis line x=0 -> (1+x^7)*y^2? No, that overlaps y=c at (0,c) which IS a zero of x^6!
    # WHOA!! CHECK THAT!! At x = 0, EVERY line logical [y == c] * x^6 IS ZERO!!
    # So the vertical line x = 0 (`{(0, y) : y in S_vals}`) is 100% DISJOINT from ALL L horizontal line logicals!!
    # For L=8 (S_vals = F_8), [x == 0] * y^2 has weight 7 and is 100% DISJOINT from all 8 horizontal line logicals!
    # Wait: let's include [x == 0] * f(y) in the candidate pool!

    M = np.vstack([line_G1, S_stab])
    K = linear_kernel(M)
    print(f"\n=== AFFINE PENCIL {name} (n={n}, L={L} lines, dim K_lin={len(K)}) ===")

    # Build rich structured candidate pool inside K_lin(M):
    # 1. ALL separable f(y) * x^a for a in {0, 1, 2, 3, 4, 5, 6} (and f(y) * [x==0])!
    #    Notice: for L <= 6, |F_8^L|/7 <= 37449 -> 100% EXHAUSTIVE over ALL f: S_vals -> F_8!
    #    For L = 8, use all polynomials f(y) = sum c_i y^i of degree <= 7 + shifted (y+s)^b + random + kernel!
    cands = []
    # (a) Exhaustive / sampled kernel vectors directly from K_lin(M)
    ext_k, exh = filter_valid_extensions(M, K, max_enum=400000, n_samples=250000)
    print(f"  kernel filter: exh={exh}, found={len(ext_k)}")
    for v in ext_k:
        cands.append(v)

    # (b) Structured separable vectors f(y) * x^a (a in {1..6}, plus a=0 -> [x==0] * f(y))
    # Generate candidate functions f on S_vals (length L)
    f_list = []
    if L <= 4:
        # ALL projective vectors in F_8^L!
        for lead in range(L):
            for rest in product(range(8), repeat=L - 1 - lead):
                f_list.append([0] * lead + [1] + list(rest))
    else:
        # All monomials y^b, shifted (y+s)^b, binomials, indicators
        sv = np.array(S_vals, dtype=np.uint8)
        for s in range(8):
            ys = sv ^ s
            for b in range(0, 7):
                f_list.append(F8.pw(ys, b).tolist())
        # indicators [y == c] and complements [y != c]
        for i in range(L):
            e = [0] * L
            e[i] = 1
            f_list.append(e)
            f_list.append([0 if j == i else 1 for j in range(L)])
        # random sparse f of wt 3, 5, 7
        rng = np.random.default_rng(123 + L)
        for _ in range(4000):
            f = rng.integers(0, 8, size=L, dtype=np.uint8)
            f_list.append(f.tolist())

    f_arr = np.unique(np.array(f_list, dtype=np.uint8), axis=0)
    # Expand each f to length n (repeat 8 times along x)
    F_rep = np.repeat(f_arr, 8, axis=1)  # (Nf, n)
    x_factors = [F8.pw(x, a) for a in range(1, 7)] + [(x == 0).astype(np.uint8)]
    M_arr = M
    for xf in x_factors:
        V = F8.mul[F_rep, xf[None, :]]
        # Fast filter: wt odd & orthogonal to M!
        wts = np.count_nonzero(V, axis=1)
        V = V[(wts > 0) & ((wts & 1) == 1)]
        if len(V) == 0:
            continue
        # Check linear K_lin(M) + degree-6 against M!
        ok = np.ones(len(V), dtype=bool)
        # Check sum_i g_a^4 g_b^2 v_i = 0 (fast: only need M_arr basis of G4*G2, already captured by V6 + M)
        # Check all 3 linear + deg-6 directly using forbidden_structure logic:
        V6 = F8.powt[V, 6]
        for a in range(len(M_arr)):
            s = np.bitwise_xor.reduce(F8.mul[V6, M_arr[a][None, :]], axis=1)
            ok &= (s == 0)
            if not ok.any():
                break
        if not ok.any():
            continue
        V = V[ok]
        # Now check full linear equations (g_a^4 g_b^2 . v = 0)
        G4 = F8.pw(M_arr, 4)
        G2 = F8.pw(M_arr, 2)
        ok2 = np.ones(len(V), dtype=bool)
        for a in range(len(M_arr)):
            for b in range(len(M_arr)):
                h = F8.vmul(G4[a], G2[b])
                s = np.bitwise_xor.reduce(F8.mul[V, h[None, :]], axis=1)
                ok2 &= (s == 0)
                if not ok2.any():
                    break
            if not ok2.any():
                break
        for v in V[ok2]:
            cands.append(v)

    # Dedup & remove any in rowspace(M)
    seen = set()
    pool = []
    rkM = F8.rank(M)
    for v in cands:
        nz = np.nonzero(v)[0]
        if len(nz) == 0:
            continue
        vn = F8.mul[F8.inv[int(v[nz[0]])], v]
        key = vn.tobytes()
        if key not in seen:
            seen.add(key)
            if F8.rank(np.vstack([M, vn[None, :]])) > rkM:
                pool.append(vn)
    print(f"  total valid stacked candidates on top of {L} lines: {len(pool)}")
    if not pool:
        res = full_verify(F8, line_G1, S_stab, wmax=5)
        print(f"  RESULT (lines only): n={n}, k={L}, dZ={res['dZ']}, rate={res['rate']:.4f}, fp={res['fp']}, gamma={res['gamma']:.4f}")
        return line_G1, S_stab, res

    pool = np.array(pool[:300], dtype=np.uint8)
    best_G1 = extend_with_cpsat(line_G1, S_stab, pool, time_limit=time_limit)
    res = full_verify(F8, best_G1, S_stab, wmax=5)
    print(f"  >>> RESULT {name}: n={n}, k={len(best_G1)} ({L} lines + {len(best_G1)-L} stacked), dZ={res['dZ']}, rate={res['rate']:.4f}, fp={res['fp']}, gamma={res['gamma']:.4f}, ok={res['ok']}")
    return best_G1, S_stab, res


def attack_projective_pencil(name, slopes, include_inf=True, line_exp=6, time_limit=45):
    """Concurrent lines through (1,0,0) in P^2(F_8):
      - Y = c * Z (for c in slopes), plus Z = 0 if include_inf.
    Total L = len(slopes) + int(include_inf) lines (L must be ODD so n = 8*L + 1 has even weights for X, Y, Z!).
    Wait: check weights of X, Y, Z on L concurrent lines through (1,0,0):
      - X = 0 hits each line in 1 point -> L points -> wt(X) = 8L + 1 - L = 7L + 1 (EVEN iff L is ODD!)
      - Y = 0 is 1 line (if 0 in slopes) -> wt(Y) = 8L + 1 - 9 = 8L - 8 (EVEN!)
      - Z = 0 is 1 line (if include_inf) -> wt(Z) = 8L + 1 - 9 = 8L - 8 (EVEN!)
    """
    p2 = projective_points(F8, 2)
    X, Y, Z = p2[:, 0], p2[:, 1], p2[:, 2]
    mask = np.zeros(len(p2), dtype=bool)
    for c in slopes:
        mask |= (Y == F8.vmul(c, Z))
    if include_inf:
        mask |= (Z == 0)
    pts = p2[mask]
    n = len(pts)
    L = len(slopes) + int(include_inf)
    Xp, Yp, Zp = pts[:, 0], pts[:, 1], pts[:, 2]
    S_stab = np.vstack([Xp, Yp, Zp])
    T_s = twisted_triples(F8, S_stab)
    if T_s.any():
        print(f"\n=== PROJ PENCIL {name} (n={n}, L={L}): stabs NOT orth (T_nz={int(np.count_nonzero(T_s))}) ===")
        return None

    # Build the L disjoint line logicals (vanishing at (1,0,0) and at X=0!)
    # On line Y = c*Z: X!=0, Z!=0 -> 7 points! Use X^6 Z^2 (deg 8 = 1 mod 7)!
    # On line Z = 0: X!=0, Y!=0 -> 7 points! Use X^6 Y^2!
    line_G1 = []
    for c in slopes:
        on_l = (Yp == F8.vmul(c, Zp))
        v = np.zeros(n, dtype=np.uint8)
        v[on_l] = F8.vmul(F8.pw(Xp[on_l], line_exp), F8.pw(Zp[on_l], 8 - line_exp))
        line_G1.append(v)
    if include_inf:
        on_l = (Zp == 0)
        v = np.zeros(n, dtype=np.uint8)
        v[on_l] = F8.vmul(F8.pw(Xp[on_l], line_exp), F8.pw(Yp[on_l], 8 - line_exp))
        line_G1.append(v)
    line_G1 = np.array(line_G1, dtype=np.uint8)
    M = np.vstack([line_G1, S_stab])
    K = linear_kernel(M)
    print(f"\n=== PROJ PENCIL {name} (n={n}, L={L} lines, dim K_lin={len(K)}) ===")
    ext_k, exh = filter_valid_extensions(M, K, max_enum=400000, n_samples=250000)
    print(f"  kernel filter: exh={exh}, found={len(ext_k)}")

    # Also add ALL homogeneous monomials X^a Y^b Z^c (deg 1 mod 7) + X=0 line logicals!
    from attack_p2_and_ovoids import eval_proj_monomials_fast
    exps, V_mon = eval_proj_monomials_fast(F8, pts, deg_mod=1)
    # Also add X=0 indicator * f(Y, Z) (on X=0, there are L points!)
    cands = list(ext_k)
    for v in V_mon:
        cands.append(v)
    # Check X=0 line logical (when L=9, X=0 is a full P^1 line!)
    if L == 9:
        on_x0 = (Xp == 0)
        for e1, e2 in ((2, 6), (4, 4), (6, 2)):
            v = np.zeros(n, dtype=np.uint8)
            v[on_x0] = F8.vmul(F8.pw(Yp[on_x0], e1), F8.pw(Zp[on_x0], e2))
            cands.append(v)

    # Filter cands for full orthogonality to M
    G4 = F8.pw(M, 4)
    G2 = F8.pw(M, 2)
    rkM = F8.rank(M)
    seen = set()
    pool = []
    for v in cands:
        wt = int(np.count_nonzero(v))
        if wt == 0 or (wt & 1) == 0:
            continue
        # Check deg-6
        v6 = F8.pw(v, 6)
        bad = False
        for a in range(len(M)):
            if int(np.bitwise_xor.reduce(F8.vmul(v6, M[a]))):
                bad = True
                break
        if bad:
            continue
        for a in range(len(M)):
            for b in range(len(M)):
                if int(np.bitwise_xor.reduce(F8.vmul(v, F8.vmul(G4[a], G2[b])))):
                    bad = True
                    break
            if bad:
                break
        if bad:
            continue
        nz = np.nonzero(v)[0][0]
        vn = F8.mul[F8.inv[int(v[nz])], v]
        key = vn.tobytes()
        if key not in seen:
            seen.add(key)
            if F8.rank(np.vstack([M, vn[None, :]])) > rkM:
                pool.append(vn)
    print(f"  total valid stacked candidates on top of {L} lines: {len(pool)}")
    if not pool:
        res = full_verify(F8, line_G1, S_stab, wmax=5)
        print(f"  RESULT (lines only): n={n}, k={L}, dZ={res['dZ']}, rate={res['rate']:.4f}, fp={res['fp']}, gamma={res['gamma']:.4f}")
        return line_G1, S_stab, res
    pool = np.array(pool[:300], dtype=np.uint8)
    best_G1 = extend_with_cpsat(line_G1, S_stab, pool, time_limit=time_limit)
    res = full_verify(F8, best_G1, S_stab, wmax=5)
    print(f"  >>> RESULT {name}: n={n}, k={len(best_G1)} ({L} lines + {len(best_G1)-L} stacked), dZ={res['dZ']}, rate={res['rate']:.4f}, fp={res['fp']}, gamma={res['gamma']:.4f}, ok={res['ok']}")
    return best_G1, S_stab, res


def main():
    saved = {}
    # 1. Affine pencils: L = 2, 4, 6, 8 (n = 16, 32, 48, 64)
    for name, S_vals in [
        ("aff_L2_n16", [0, 1]),
        ("aff_L4_sub_n32", [0, 1, 2, 3]),
        ("aff_L4_non_n32", [0, 1, 2, 4]),
        ("aff_L6_n48", [0, 1, 2, 3, 4, 5]),
        ("aff_L8_n64", [0, 1, 2, 3, 4, 5, 6, 7]),
    ]:
        out = attack_affine_pencil(name, S_vals, line_exp=6, time_limit=40)
        if out:
            saved[f"{name}_G1"] = out[0]
            saved[f"{name}_G0"] = out[1]

    # 2. Projective pencils: L = 3, 5, 7, 9 (n = 25, 41, 57, 73)
    for name, slopes in [
        ("proj_L3_n25", [0, 1]),
        ("proj_L5_sub_n41", [0, 1, 2, 3]),
        ("proj_L5_non_n41", [0, 1, 2, 4]),
        ("proj_L7_n57", [0, 1, 2, 3, 4, 5]),
        ("proj_L9_n73", [0, 1, 2, 3, 4, 5, 6, 7]),
    ]:
        out = attack_projective_pencil(name, slopes, include_inf=True, line_exp=6, time_limit=40)
        if out:
            saved[f"{name}_G1"] = out[0]
            saved[f"{name}_G0"] = out[1]

    np.savez("pencil_champions.npz", **saved)
    print("\nSaved pencil_champions.npz!")


if __name__ == "__main__":
    main()
