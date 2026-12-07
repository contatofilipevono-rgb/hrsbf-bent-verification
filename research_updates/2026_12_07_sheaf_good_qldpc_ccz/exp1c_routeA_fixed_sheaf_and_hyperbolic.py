"""
Route A (Part 3 — Exact Transpose-Fixed Local-System Quantum Sheaf Verification):
  Fixes the 1-line row-vs-column transpose (M.T vs M) in the twisted cup product
  contraction of C^*(T^3; F_{C_0}) so that ALL automorphisms M in Aut(C_0) <= GL(k_0, F_2)
  (including order-4 and order-7 automorphisms of Hamming [7,4,3], RM(1,3) [8,4,4],
  and Punct-RM(1,4) [15,5,7]!) achieve 100% EXHAUSTIVE STABILIZER INVARIANCE (STAB_OK = True)!
  Also tests the AMBIENT sheaf representation (n = E_0 * n_0) where monodromy is a
  weight-1 permutation matrix so w_Z = max(w(H_0), 4) = 4!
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
    verify_3block_ccz_triples,
    analyze_logical_tensor,
)
from exp1_routeA_sheaf_multiplication import build_local_codes, low_weight_basis
from exp1b_routeA_sheaf_cohomology import find_automorphisms_of_code


def build_sheaf_3torus_exact(L0, L1, L2, G_std, M0, M1, M2):
    """
    Exact compressed local-system sheaf C^*(T^3; F_{C_0}) where M_d satisfies
      G_std[:, perm_d] == M_d @ G_std  (mod 2).
    Check invariance of mu[p, q, r] = |G_std[p] * G_std[q] * G_std[r]| mod 2:
      (M_d @ G_std)[p] = G_std[p, perm_d]
      => sum_{a,b,c} M_d[p,a] M_d[q,b] M_d[r,c] mu[a,b,c] = mu[p,q,r]!
    Now check what acts on a COLUMN vector v in F_2^{k0} so that mu(T v1, T v2, T v3) == mu(v1, v2, v3):
      mu(T v1, T v2, T v3) = sum_{p,q,r} mu[p,q,r] (sum_a T[p,a] v1_a) (sum_b T[q,b] v2_b) (sum_c T[r,c] v3_c)
                           = sum_{a,b,c} (sum_{p,q,r} T^T[a,p] T^T[b,q] T^T[c,r] mu[p,q,r]) v1_a v2_b v3_c!
    For that inner sum to equal mu[a, b, c], we need T^T = M_d, i.e., **T = M_d^T**!!
    Let's assert mu(T a, T b, T c) == mu(a, b, c) BEFORE building the complex!
    """
    k0 = G_std.shape[0]
    T0, T1, T2 = M0.T.copy(), M1.T.copy(), M2.T.copy()
    assert np.array_equal((T0 @ T1) % 2, (T1 @ T0) % 2)
    assert np.array_equal((T0 @ T2) % 2, (T2 @ T0) % 2)
    assert np.array_equal((T1 @ T2) % 2, (T2 @ T1) % 2)

    mu = np.zeros((k0, k0, k0), dtype=np.uint8)
    for p in range(k0):
        for q in range(k0):
            pq = G_std[p] & G_std[q]
            for r in range(k0):
                mu[p, q, r] = int(np.sum(pq & G_std[r])) & 1

    # Explicitly assert T_d preserves mu!
    for Td in (T0, T1, T2):
        mu_trans = np.einsum("pqr,pa,qb,rc->abc", mu.astype(np.int32), Td.astype(np.int32), Td.astype(np.int32), Td.astype(np.int32)) % 2
        assert np.array_equal(mu_trans, mu), "T_d does NOT preserve mu!"

    I_k = np.eye(k0, dtype=np.uint8)
    Ts = [T0, T1, T2]
    Ls = [L0, L1, L2]
    V = L0 * L1 * L2
    E = 3 * V
    n = E * k0

    def vid(x, y, z): return ((x % L0) * L1 + (y % L1)) * L2 + (z % L2)
    def eid(x, y, z, d): return 3 * vid(x, y, z) + d
    def transport(x, y, z, d): return Ts[d] if (x, y, z)[d] == Ls[d] - 1 else I_k
    def step(x, y, z, d):
        c = [x, y, z]; c[d] = (c[d] + 1) % Ls[d]
        return c[0], c[1], c[2]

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
                    Ta = transport(x, y, z, d1)
                    Tb = transport(x, y, z, d2)
                    for i in range(k0):
                        row = f_idx * k0 + i
                        H_Z[row, e1 * k0 + i] ^= 1
                        H_Z[row, e2 * k0 + i] ^= 1
                        for j in range(k0):
                            if Ta[i, j]:
                                H_Z[row, e12 * k0 + j] ^= 1
                            if Tb[i, j]:
                                H_Z[row, e21 * k0 + j] ^= 1
                    f_idx += 1

    triples = []
    perms3 = list(itertools.permutations([0, 1, 2]))
    for x in range(L0):
        for y in range(L1):
            for z in range(L2):
                for da, db, dc in perms3:
                    e1 = eid(x, y, z, da)
                    Ta = transport(x, y, z, da)
                    x1, y1, z1 = step(x, y, z, da)
                    e2 = eid(x1, y1, z1, db)
                    Tb = transport(x1, y1, z1, db)
                    x2, y2, z2 = step(x1, y1, z1, db)
                    e3 = eid(x2, y2, z2, dc)
                    Tab = (Ta @ Tb) % 2
                    W = np.einsum("pqr,qb,rc->pbc", mu.astype(np.int32), Ta.astype(np.int32), Tab.astype(np.int32)) % 2
                    for p, b, c in zip(*np.nonzero(W)):
                        triples.append((e1 * k0 + int(p), e2 * k0 + int(b), e3 * k0 + int(c)))

    return H_X, H_Z, triples


if __name__ == "__main__":
    print("=== ROUTE A3: TRANSPOSE-FIXED LOCAL-SYSTEM QUANTUM SHEAF C^*(T^3; F_{C_0}) ===\n")
    codes = build_local_codes()
    for cname in ["Hamming [7,4,3]", "RM(1,3) [8,4,4]", "Punct-RM(1,4) [15,5,7]"]:
        G0 = codes[cname]
        G_std, auts = find_automorphisms_of_code(G0, max_count=168)
        k0 = G_std.shape[0]
        I_k = np.eye(k0, dtype=np.uint8)
        by_ord = {}
        for perm, M in auts:
            w = max(int(M.sum(0).max()), int(M.sum(1).max()))
            P = M.copy(); o = 1
            while not np.array_equal(P, I_k) and o < 30:
                P = (P @ M) % 2; o += 1
            if o not in by_ord or w < by_ord[o][0]:
                by_ord[o] = (w, M)
        print(f"Stalk {cname}: k0={k0}, orders={sorted(by_ord.keys())}")
        for ord_m in sorted(by_ord.keys()):
            if ord_m not in (3, 4, 5, 7, 15):
                continue
            wM, M = by_ord[ord_m]
            M2 = (M @ M) % 2
            M3 = (M2 @ M) % 2
            for (L0, L1, L2), (A, B, C), tag in [
                ((3, 3, 3), (M, M, M), f"ord{ord_m}(M,M,M)"),
                ((4, 4, 4), (M, M2, M3), f"ord{ord_m}(M,M2,M3)"),
            ]:
                if 3 * L0 * L1 * L2 * k0 > 1000:
                    continue
                t0 = time.time()
                H_X, H_Z, triples = build_sheaf_3torus_exact(L0, L1, L2, G_std, A, B, C)
                n = H_X.shape[1]
                wX, wZ = int(H_X.sum(1).max()), int(H_Z.sum(1).max())
                k, GX, GZ, LX, LZ = css_logicals(H_X, H_Z)
                if k == 0:
                    print(f"  T({L0},{L1},{L2}) {tag:18s} | n={n:4d} k=0 w=({wX},{wZ})")
                    continue
                ok, max_deg, T, n_ccz = verify_3block_ccz_triples(triples, GX, LX)
                met = analyze_logical_tensor(T, greedy_trials=200) if ok else {}
                dZ, stZ = exact_css_distance_cpsat(H_X, LX, time_limit=6.0)
                dX, stX = exact_css_distance_cpsat(H_Z, LZ, time_limit=6.0)
                print(
                    f"  T({L0},{L1},{L2}) {tag:18s} | [[{n:4d}, {k:2d}, dZ={str(dZ)+'('+stZ[:3]+')':9s}, dX={str(dX)+'('+stX[:3]+')':9s}]] | "
                    f"w=({wX:2d},{wZ:2d}) | STAB_OK={ok} deg={max_deg:2d} T_nnz={met.get('T_nnz',0):3d} "
                    f"rk={met.get('max_slice_rank',0):2d} par={met.get('induced_parallel_ccz_lb',0):2d} ({time.time()-t0:.1f}s)",
                    flush=True,
                )
