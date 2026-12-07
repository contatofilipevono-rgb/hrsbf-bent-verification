"""
Independent, rigorous verification utilities for Track 3:
Quantum Sheaf / Balanced Product / Glued Triorthogonal qLDPC + Transversal CCZ/T.

All distance outputs STRICTLY distinguish EXACT (proven optimal) vs UB (upper bound).
All stabilizer-invariance checks are 100% EXHAUSTIVE over all stabilizer generators
and all pairs of ker(H_Z) basis vectors!
"""
import time
import numpy as np
from ortools.sat.python import cp_model


def gf2_rref(A):
    """Return (R, pivs) where R is RREF of binary matrix A (nonzero rows only)."""
    M = (np.asarray(A, dtype=np.uint8).copy() & 1)
    if M.size == 0:
        return np.zeros((0, M.shape[1] if M.ndim == 2 else 0), dtype=np.uint8), []
    nrows, ncols = M.shape
    pivs = []
    r = 0
    for c in range(ncols):
        nz = np.flatnonzero(M[r:, c])
        if len(nz) == 0:
            continue
        p = r + int(nz[0])
        if p != r:
            M[[r, p]] = M[[p, r]]
        mask = M[:, c] == 1
        mask[r] = False
        M[mask] ^= M[r]
        pivs.append(c)
        r += 1
        if r == nrows:
            break
    return M[:r], pivs


def gf2_rank(A):
    return gf2_rref(A)[0].shape[0]


def gf2_nullspace(A):
    """Return basis rows of ker(A) over GF(2)."""
    A = np.asarray(A, dtype=np.uint8)
    R, pivs = gf2_rref(A)
    ncols = A.shape[1]
    piv_set = set(pivs)
    free = [c for c in range(ncols) if c not in piv_set]
    basis = np.zeros((len(free), ncols), dtype=np.uint8)
    for i, f in enumerate(free):
        basis[i, f] = 1
        for r, p in enumerate(pivs):
            if R[r, f]:
                basis[i, p] = 1
    return basis


def css_logicals(H_X, H_Z):
    """
    Compute (k, G_X, G_Z, L_X, L_Z) for CSS code (H_X, H_Z).
      G_X = rref(H_X), G_Z = rref(H_Z)
      L_X = basis of ker(H_Z) / row(H_X)
      L_Z = symplectic dual basis of ker(H_X) / row(H_Z) with L_X @ L_Z.T == I_k (mod 2)
    """
    H_X = (np.asarray(H_X, dtype=np.uint8) & 1)
    H_Z = (np.asarray(H_Z, dtype=np.uint8) & 1)
    n = H_X.shape[1]
    assert H_Z.shape[1] == n
    assert np.all((H_X.astype(np.int32) @ H_Z.T.astype(np.int32)) % 2 == 0), "CSS orthogonality H_X @ H_Z^T != 0!"

    G_X, pivX = gf2_rref(H_X)
    G_Z, pivZ = gf2_rref(H_Z)
    ker_Z = gf2_nullspace(H_Z)
    ker_X = gf2_nullspace(H_X)
    k = ker_Z.shape[0] - G_X.shape[0]
    assert k == ker_X.shape[0] - G_Z.shape[0], f"k mismatch: {k} vs {ker_X.shape[0] - G_Z.shape[0]}"
    if k == 0:
        return 0, G_X, G_Z, np.zeros((0, n), dtype=np.uint8), np.zeros((0, n), dtype=np.uint8)

    # Extract L_X: rows of ker_Z independent of G_X
    piv_set = set(pivX)
    basis = G_X.copy()
    cur_pivs = list(pivX)
    L_X = []
    for v in ker_Z:
        w = v.copy()
        for r, p in enumerate(cur_pivs):
            if w[p]:
                w ^= basis[r]
        nz = np.flatnonzero(w)
        if len(nz) > 0:
            L_X.append(v.copy())
            pnew = int(nz[0])
            basis = np.vstack([basis, w[None, :]])
            cur_pivs.append(pnew)
            if len(L_X) == k:
                break
    L_X = np.array(L_X, dtype=np.uint8)

    # Extract L_Z: rows of ker_X independent of G_Z
    basis_z = G_Z.copy()
    cur_pivs_z = list(pivZ)
    L_Z = []
    for v in ker_X:
        w = v.copy()
        for r, p in enumerate(cur_pivs_z):
            if w[p]:
                w ^= basis_z[r]
        nz = np.flatnonzero(w)
        if len(nz) > 0:
            L_Z.append(v.copy())
            pnew = int(nz[0])
            basis_z = np.vstack([basis_z, w[None, :]])
            cur_pivs_z.append(pnew)
            if len(L_Z) == k:
                break
    L_Z = np.array(L_Z, dtype=np.uint8)

    # Symplectically pair L_Z so L_X @ L_Z^T = I_k (mod 2)
    M = (L_X.astype(np.int32) @ L_Z.T.astype(np.int32)) % 2
    # Invert M over GF(2)
    aug = np.hstack([M.astype(np.uint8), np.eye(k, dtype=np.uint8)])
    R, pivs = gf2_rref(aug)
    assert len(pivs) == k and pivs[-1] == k - 1, "L_X @ L_Z^T not invertible!"
    Minv = R[:, k:]
    L_Z = (Minv.T.astype(np.int32) @ L_Z.astype(np.int32)) % 2
    L_Z = L_Z.astype(np.uint8)
    assert np.array_equal((L_X.astype(np.int32) @ L_Z.T.astype(np.int32)) % 2, np.eye(k, dtype=np.int32))
    return k, G_X, G_Z, L_X, L_Z


def exact_css_distance_cpsat(H_check, L_dual, time_limit=15.0, num_workers=8, hint_ub=None):
    """
    Find min Hamming weight of v in ker(H_check) with L_dual @ v != 0 (mod 2).
      - For d_Z: pass H_check = H_X, L_dual = L_X.
      - For d_X: pass H_check = H_Z, L_dual = L_Z.
    Returns (dist, status_str) where status_str in {'EXACT', 'UB', 'TIMEOUT', 'INFEASIBLE'}.
    """
    H = (np.asarray(H_check, dtype=np.uint8) & 1)
    L = (np.asarray(L_dual, dtype=np.uint8) & 1)
    n = H.shape[1]
    k = L.shape[0]
    if k == 0:
        return None, "NO_LOGICALS"

    model = cp_model.CpModel()
    x = [model.NewBoolVar(f"x{i}") for i in range(n)]

    # H @ x == 0 (mod 2)
    for r in range(H.shape[0]):
        cols = np.flatnonzero(H[r])
        if len(cols) == 0:
            continue
        t = model.NewIntVar(0, len(cols) // 2, f"th{r}")
        model.Add(sum(x[int(c)] for c in cols) == 2 * t)

    # At least one row of L has odd overlap with x
    par = []
    for j in range(k):
        cols = np.flatnonzero(L[j])
        b = model.NewBoolVar(f"p{j}")
        t = model.NewIntVar(0, len(cols) // 2, f"tl{j}")
        model.Add(sum(x[int(c)] for c in cols) == 2 * t + b)
        par.append(b)
    model.AddBoolOr(par)

    if hint_ub is not None:
        model.Add(sum(x) <= int(hint_ub))

    model.Minimize(sum(x))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = float(time_limit)
    solver.parameters.num_search_workers = int(num_workers)
    status = solver.Solve(model)
    if status == cp_model.OPTIMAL:
        return int(round(solver.ObjectiveValue())), "EXACT"
    elif status == cp_model.FEASIBLE:
        return int(round(solver.ObjectiveValue())), "UB"
    elif status == cp_model.INFEASIBLE:
        return None, "INFEASIBLE"
    else:
        return None, "TIMEOUT"


def exact_1systole_all_verts(V, edge_verts, L_X):
    """
    100% EXACT d_Z for a graph / cell-complex CSS code where H_X is the vertex-edge
    incidence matrix (every column of H_X has weight 2).
    Runs Erickson-Whittlesey BFS from ALL V vertices using the actual L_X logical basis.
    """
    from collections import deque
    n_edges = len(edge_verts)
    k = L_X.shape[0]
    if k == 0:
        return None
    adj = [[] for _ in range(V)]
    # Precompute bitmask of L_X for each edge (Python arbitrary-precision int!)
    edge_mask = [0] * n_edges
    for e in range(n_edges):
        m = 0
        col = L_X[:, e]
        for j in np.flatnonzero(col):
            m |= (1 << int(j))
        edge_mask[e] = m
        u, v = edge_verts[e]
        adj[u].append((v, e))
        adj[v].append((u, e))

    best = 10**9
    for src in range(V):
        dist = [-1] * V
        parity = [0] * V
        dist[src] = 0
        q = deque([src])
        while q:
            u = q.popleft()
            du = dist[u]
            if 2 * du >= best:
                break
            pu = parity[u]
            for v, e in adj[u]:
                em = edge_mask[e]
                if dist[v] == -1:
                    dist[v] = du + 1
                    parity[v] = pu ^ em
                    q.append(v)
                else:
                    # Cycle formed: check if homologically nontrivial!
                    if (pu ^ parity[v] ^ em) != 0:
                        cand = du + dist[v] + 1
                        if cand < best:
                            best = cand
    return best if best < 10**9 else None


def verify_depth1_transversal_ccz_3block(G_X, L_X):
    """
    100% EXHAUSTIVE verification of STRICTLY DEPTH-1 transversal 3-block CCZ
    (physical circuit = prod_{i=0}^{n-1} CCZ(i^(1), i^(2), i^(3)), max qubit degree = 1).

    Condition: for ALL s in G_X and ALL u, v in basis(ker H_Z) = G_X U L_X:
        |s * u * v| mod 2 == 0.
    Returns (passed, n_violations, T_tensor) where T[a, b, c] = |L_X[a] * L_X[b] * L_X[c]| mod 2.
    """
    Z_basis = np.vstack([G_X, L_X]) if L_X.shape[0] > 0 else G_X.copy()
    r = G_X.shape[0]
    m = Z_basis.shape[0]
    k = L_X.shape[0]

    # Vectorized exhaustive check: for each s in G_X, check (Z_basis * s) @ Z_basis.T == 0 (mod 2)
    # Wait: (u * s) . v = |s * u * v| mod 2!
    Z_f = Z_basis.astype(np.int32)
    violations = 0
    for idx in range(r):
        s = G_X[idx]
        cols = np.flatnonzero(s)
        if len(cols) == 0:
            continue
        Zs = Z_f[:, cols]
        M = (Zs @ Zs.T) % 2
        if np.any(M):
            violations += int(np.count_nonzero(M))
            break

    T = np.zeros((k, k, k), dtype=np.uint8)
    if violations == 0 and k > 0:
        Lf = L_X.astype(np.int32)
        for a in range(k):
            cols = np.flatnonzero(L_X[a])
            if len(cols) == 0:
                continue
            La = Lf[:, cols]
            T[a] = ((La @ La.T) % 2).astype(np.uint8)
    return (violations == 0), violations, T


def verify_3block_ccz_triples(triples, G_X, L_X):
    """
    100% EXHAUSTIVE stabilizer-invariance verification for a general 3-block CCZ circuit:
        U = prod_{(i, j, k) in triples} CCZ(i^(1), j^(2), k^(3))
    Checks tau(s, u, v) == 0, tau(u, s, v) == 0, tau(u, v, s) == 0
    for ALL s in G_X and ALL u, v in basis(ker H_Z) = G_X U L_X!
    Returns (passed, max_q_deg, T_tensor).
    """
    n = G_X.shape[1]
    k = L_X.shape[0]
    # Reduce triples mod 2 (duplicate triples cancel!)
    counts = {}
    for t in triples:
        key = (int(t[0]), int(t[1]), int(t[2]))
        counts[key] = counts.get(key, 0) ^ 1
    active = [key for key, v in counts.items() if v == 1]
    if len(active) == 0:
        return True, 0, np.zeros((k, k, k), dtype=np.uint8), 0

    arr = np.array(active, dtype=np.int32)
    I, J, K = arr[:, 0], arr[:, 1], arr[:, 2]

    # Max qubit degree (counting participation across all 3 blocks or per block)
    deg1 = np.bincount(I, minlength=n)
    deg2 = np.bincount(J, minlength=n)
    deg3 = np.bincount(K, minlength=n)
    max_deg = int(max(deg1.max(), deg2.max(), deg3.max()))

    Z_basis = np.vstack([G_X, L_X]) if k > 0 else G_X.copy()
    r = G_X.shape[0]
    m = Z_basis.shape[0]

    # Pre-extract Z_basis restricted to I, J, K: shape (m, len(active))
    ZI = Z_basis[:, I].astype(np.uint8)
    ZJ = Z_basis[:, J].astype(np.uint8)
    ZK = Z_basis[:, K].astype(np.uint8)

    # Check position 1: for each s in G_X (indices 0..r-1), sum_t s[I_t] * u[J_t] * v[K_t] == 0
    # Use BLAS float64 matmul (100% exact since max dot product <= len(active) << 2^52!)
    ZJf = ZJ.astype(np.float64)
    ZKf = ZK.astype(np.float64)
    ZIf = ZI.astype(np.float64)
    for s in range(r):
        mask = ZI[s] == 1
        if np.any(mask):
            M = np.rint(ZJf[:, mask] @ ZKf[:, mask].T).astype(np.int64) & 1
            if np.any(M):
                return False, max_deg, None, len(active)

    # Check position 2: for each s in G_X, sum_t u[I_t] * s[J_t] * v[K_t] == 0
    for s in range(r):
        mask = ZJ[s] == 1
        if np.any(mask):
            M = np.rint(ZIf[:, mask] @ ZKf[:, mask].T).astype(np.int64) & 1
            if np.any(M):
                return False, max_deg, None, len(active)

    # Check position 3: for each s in G_X, sum_t u[I_t] * v[J_t] * s[K_t] == 0
    for s in range(r):
        mask = ZK[s] == 1
        if np.any(mask):
            M = np.rint(ZIf[:, mask] @ ZJf[:, mask].T).astype(np.int64) & 1
            if np.any(M):
                return False, max_deg, None, len(active)

    # Compute exact logical tensor T[a, b, c] for a, b, c in 0..k-1
    T = np.zeros((k, k, k), dtype=np.uint8)
    LI = ZI[r:]
    LJf = ZJf[r:]
    LKf = ZKf[r:]
    for a in range(k):
        mask = LI[a] == 1
        if np.any(mask):
            T[a] = (np.rint(LJf[:, mask] @ LKf[:, mask].T).astype(np.int64) & 1).astype(np.uint8)
    return True, max_deg, T, len(active)


def analyze_logical_tensor(T, greedy_trials=600, seed=42):
    """
    Compute exact tensor metrics:
      - T_nnz
      - max_slice_rank (max over all 3 modes!)
      - distinct unordered logical triples (if symmetric or general)
      - max pairwise-disjoint 3-block logical CCZs (lower bound via randomized greedy + exact small check)
      - max pairwise-disjoint SAME-index logical CCZs (a, b, c) with all 3 sets disjoint
    """
    k = T.shape[0]
    T_nnz = int(np.count_nonzero(T))
    if T_nnz == 0:
        return {"T_nnz": 0, "max_slice_rank": 0, "disjoint_3blk_lb": 0, "disjoint_sample": []}

    rk0 = max(gf2_rank(T[i, :, :]) for i in range(k))
    rk1 = max(gf2_rank(T[:, j, :]) for j in range(k))
    rk2 = max(gf2_rank(T[:, :, l]) for l in range(k))
    max_slice_rk = int(max(rk0, rk1, rk2))

    # Pairwise-disjoint 3-block logical CCZs:
    # A set of triples {(a_r, b_r, c_r)} with T[a_r, b_r, c_r] = 1 such that
    # all a_r distinct in block 1, all b_r distinct in block 2, all c_r distinct in block 3!
    # Wait: ALSO check the stronger "strictly induced / non-interfering" condition?
    # Note: In track_algebra_d8, disjoint_3blk_ccz_lb means disjoint across the 3 blocks
    # AND ZERO cross-terms among the selected logical qubits (an induced matching in the hypergraph
    # so that setting unselected logicals to |0> implements exact parallel CCZ(a_r^(1), b_r^(2), c_r^(3))!).
    # Let's compute BOTH:
    #   (a) induced_disjoint_3blk_lb: subset of triples where T restricted to {a_r} x {b_r} x {c_r}
    #       is EXACTLY the diagonal delta_{r=s=t}! (TRUE parallel independent logical CCZs!)
    #   (b) matching_disjoint_3blk_lb: ordinary 3D matching (matching track_algebra_d8's greedy metric)
    nz = list(zip(*np.nonzero(T)))
    rng = np.random.default_rng(seed)

    # First, ordinary 3D matching (disjoint a's, disjoint b's, disjoint c's)
    best_match = []
    for _ in range(greedy_trials):
        order = rng.permutation(len(nz))
        usedA, usedB, usedC = set(), set(), set()
        sel = []
        for idx in order:
            a, b, c = int(nz[idx][0]), int(nz[idx][1]), int(nz[idx][2])
            if a not in usedA and b not in usedB and c not in usedC:
                usedA.add(a); usedB.add(b); usedC.add(c)
                sel.append((a, b, c))
        if len(sel) > len(best_match):
            best_match = sel

    # Second, STRICTLY INDUCED parallel CCZ (no cross-terms among selected {a_r} x {b_r} x {c_r}!)
    # If we fix all other logical qubits to |0>, the remaining logical gate is EXACTLY
    # prod_r CCZ(a_r^(1), b_r^(2), c_r^(3))!
    best_induced = []
    for _ in range(greedy_trials):
        order = rng.permutation(len(nz))
        selA, selB, selC = [], [], []
        sel = []
        for idx in order:
            a, b, c = int(nz[idx][0]), int(nz[idx][1]), int(nz[idx][2])
            if a in selA or b in selB or c in selC:
                continue
            # Check no cross-terms with already selected triples!
            ok = True
            for x in selA:
                for y in selB:
                    if T[x, y, c]:
                        ok = False; break
                if not ok:
                    break
            if not ok:
                continue
            for x in selA:
                for z in selC:
                    if T[x, b, z]:
                        ok = False; break
                if not ok:
                    break
            if not ok:
                continue
            for y in selB:
                for z in selC:
                    if T[a, y, z]:
                        ok = False; break
                if not ok:
                    break
            if not ok:
                continue
            # Also check (a, b, z), (a, y, c), (x, b, c)
            for z in selC:
                if T[a, b, z]:
                    ok = False; break
            if not ok:
                continue
            for y in selB:
                if T[a, y, c]:
                    ok = False; break
            if not ok:
                continue
            for x in selA:
                if T[x, b, c]:
                    ok = False; break
            if ok:
                selA.append(a); selB.append(b); selC.append(c)
                sel.append((a, b, c))
        if len(sel) > len(best_induced):
            best_induced = sel

    return {
        "T_nnz": T_nnz,
        "max_slice_rank": max_slice_rk,
        "matching_3blk_lb": len(best_match),
        "induced_parallel_ccz_lb": len(best_induced),
        "induced_sample": best_induced,
    }


def verify_1block_t_gate(G_X, L_X, signs=None):
    """
    100% EXHAUSTIVE verification of 1-block transversal T-gate:
        U_T = prod_{i=0}^{n-1} T^{signs[i]}  (signs[i] in {1, -1} mod 8, default all +1).
    Uses exact Z_8 polynomial identity:
        sum_i a_i (x_i + s_i - 2 x_i s_i) - sum_i a_i x_i = sum_i a_i s_i - 2 sum_i a_i s_i x_i (mod 8)
    Wait: for U_T to preserve the codespace (up to a logical Clifford / diagonal Z_8 gate):
    Specifically, for ALL s in G_X:
      (1) sum_i a_i s_i == 0 (mod 8)  [actually mod 4 if we allow logical S/Z correction, mod 8 for exact phase 1]
      (2) for all s1, s2 in G_X: sum_i a_i s1_i s2_i == 0 (mod 4) [if exact T]
      (3) for all s in G_X, u in ker(H_Z): sum_i a_i s_i u_i == 0 (mod 4)
      (4) for all s in G_X, u, v in ker(H_Z): sum_i a_i s_i u_i v_i == 0 (mod 2)
    Let's check the EXACT condition for U_T to map every code basis state |x + G_X> to e^{i pi/4 f(x)} |x + G_X>!
    For ANY s in G_X and ANY x in ker(H_Z):
      wt_a(x ^ s) - wt_a(x) = sum_i a_i (s_i - 2 s_i x_i) (mod 8)
    Wait: for fixed s, if x = u + v (mod 2) = u + v - 2 u*v (in Z):
      -2 sum_i a_i s_i (u_i + v_i - 2 u_i v_i) = -2 sum a_i s_i u_i - 2 sum a_i s_i v_i + 4 sum a_i s_i u_i v_i (mod 8)!
    Thus wt_a(x ^ s) == wt_a(x) (mod 8) for ALL x in ker(H_Z) and ALL s in G_X
    IF AND ONLY IF for ALL basis generators s in G_X and ALL basis vectors u, v in ker(H_Z):
      (C1) sum_i a_i s_i == 0 (mod 8)
      (C2) sum_i a_i s_i u_i == 0 (mod 4)
      (C3) sum_i a_i s_i u_i v_i == 0 (mod 2)!
    (Note: if we allow logical Clifford correction by S/Z or physical Z_i, C1 only needs mod 2? No,
     a physical Z^b changes a_i by 4 b_i, a physical S^b changes a_i by 2 b_i, which only affects C1 mod 8
     and C2 mod 4! Here we check EXACT invariance of U_T = prod T^{a_i} on the codespace!)
    """
    n = G_X.shape[1]
    a = np.ones(n, dtype=np.int32) if signs is None else (np.asarray(signs, dtype=np.int32) % 8)
    Z_basis = np.vstack([G_X, L_X]) if L_X.shape[0] > 0 else G_X.copy()
    r = G_X.shape[0]
    k = L_X.shape[0]

    # C1: a . s == 0 (mod 8) for all s in G_X
    c1 = (G_X.astype(np.int32) @ a) % 8
    if np.any(c1 != 0):
        return False, "FAIL_C1_MOD8", None

    # C2: sum_i a_i s_i u_i == 0 (mod 4) for all s in G_X, u in Z_basis
    Ga = G_X.astype(np.int32) * a[None, :]
    c2 = (Ga @ Z_basis.astype(np.int32).T) % 4
    if np.any(c2 != 0):
        return False, "FAIL_C2_MOD4", None

    # C3: sum_i a_i s_i u_i v_i == 0 (mod 2) for all s in G_X, u, v in Z_basis
    a_odd = (a % 2).astype(np.int32)
    Zf = Z_basis.astype(np.int32)
    for idx in range(r):
        cols = np.flatnonzero((G_X[idx] == 1) & (a_odd == 1))
        if len(cols) == 0:
            continue
        Zs = Zf[:, cols]
        if np.any((Zs @ Zs.T) % 2):
            return False, "FAIL_C3_MOD2", None

    # Compute logical cubic tensor T[p, q, r] = sum_i a_i L_X[p,i] L_X[q,i] L_X[r,i] (mod 2)
    # and logical T weights (mod 8) on L_X!
    T = np.zeros((k, k, k), dtype=np.uint8)
    Lf = L_X.astype(np.int32)
    for p in range(k):
        cols = np.flatnonzero((L_X[p] == 1) & (a_odd == 1))
        if len(cols) == 0:
            continue
        Lp = Lf[:, cols]
        T[p] = ((Lp @ Lp.T) % 2).astype(np.uint8)
    lin_mod8 = ((Lf @ a) % 8).tolist()
    return True, "EXACT_T_INVARIANT", {"T": T, "lin_mod8": lin_mod8}
