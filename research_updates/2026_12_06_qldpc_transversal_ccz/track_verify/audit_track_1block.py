"""
Independent Hostile Audit Script for track_1block (Barrier 1A).
Owned exclusively by verifier-qldpc under track_verify/.
Independently reconstructs all 14 champions (from their published definitions/builders),
and verifies EVERY claim from scratch WITHOUT trusting verify_exact_1block_z8,
exact_color_code_dZ_lower_bound, or champions_1block.json!
"""
import os
import sys
import json
import time
import random
import itertools
import numpy as np
from ortools.sat.python import cp_model

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRACK1 = os.path.join(BASE, "track_1block")
sys.path.insert(0, BASE)
sys.path.insert(0, TRACK1)

# Import ONLY code constructors (NOT verification functions!)
from stage9_1block_3d_color_qldpc import build_4color_bcc_twisted, build_color_code_3d_from_involutions
from probe2b_optimal_twisted_a3tilde_involution import build_a3tilde_involution_code
from probe3_nonabelian_hyperbolic_3d_color import (
    direct_product_group, group_PSL2, group_cyclic, group_Z2_3_S4,
    build_color_code_from_4_involutions_fast,
)
from probe4_hyperbolic_prism_3d_color import (
    build_prism_3d_color_from_2d_3inv,
    find_2d_hyperbolic_3inv_surfaces,
    build_bolza_888_surface,
)
from probe6_t16_d4_and_5tet_involution import build_5tet_involution_code
from probe6b_sniper_hyp_d4 import sniper_schreier_2d
from stage3a_twisted_rtorus_ccz import build_twisted_rtorus


# ==============================================================================
# 100% INDEPENDENT GF(2) LINEAR ALGEBRA & CSS LOGICALS
# ==============================================================================
def indep_rref(A):
    M = np.array(A, dtype=np.uint8) & 1
    m, n = M.shape
    pivs = []
    r = 0
    for c in range(n):
        idx = np.where(M[r:, c] == 1)[0]
        if len(idx) == 0:
            continue
        p = r + int(idx[0])
        if p != r:
            M[[r, p]] = M[[p, r]]
        rows_to_xor = np.where(M[:, c] == 1)[0]
        rows_to_xor = rows_to_xor[rows_to_xor != r]
        M[rows_to_xor] ^= M[r]
        pivs.append(c)
        r += 1
        if r == m:
            break
    return M[:r], pivs


def indep_nullspace(A):
    R, pivs = indep_rref(A)
    n = A.shape[1]
    pset = set(pivs)
    free = [c for c in range(n) if c not in pset]
    B = np.zeros((len(free), n), dtype=np.uint8)
    for i, f in enumerate(free):
        B[i, f] = 1
        for r, p in enumerate(pivs):
            if R[r, f]:
                B[i, p] = 1
    # Self-check A @ B.T == 0 mod 2
    assert np.all(((A.astype(np.int32) @ B.T.astype(np.int32)) & 1) == 0)
    return B


def indep_css_basis(H_X, H_Z):
    n = H_X.shape[1]
    assert H_Z.shape[1] == n
    # Exact CSS orthogonality using int64 matmul (no uint8 overflow!)
    ortho = (H_X.astype(np.int64) @ H_Z.T.astype(np.int64)) & 1
    assert np.all(ortho == 0), "CSS ORTHOGONALITY FAILED!"

    G_X, _ = indep_rref(H_X)
    G_Z, _ = indep_rref(H_Z)
    ker_Z = indep_nullspace(H_Z)
    ker_X = indep_nullspace(H_X)

    rX = G_X.shape[0]
    rZ = G_Z.shape[0]
    k = n - rX - rZ
    assert ker_Z.shape[0] == n - rZ
    assert ker_X.shape[0] == n - rX
    assert ker_Z.shape[0] - rX == k
    assert ker_X.shape[0] - rZ == k

    # Extract L_X complementary to G_X inside ker_Z
    cur, pivs = indep_rref(G_X)
    L_X = []
    basis = cur.copy()
    for v in ker_Z:
        w = v.copy()
        for r, p in enumerate(pivs):
            if w[p]:
                w ^= basis[r]
        nz = np.flatnonzero(w)
        if len(nz) > 0:
            L_X.append(v.copy())
            pnew = int(nz[0])
            for r in range(len(pivs)):
                if basis[r, pnew]:
                    basis[r] ^= w
            basis = np.vstack([basis, w])
            pivs.append(pnew)
            if len(L_X) == k:
                break
    L_X = np.array(L_X, dtype=np.uint8) if k > 0 else np.zeros((0, n), dtype=np.uint8)

    # Extract L_Z complementary to G_Z inside ker_X
    cur, pivs = indep_rref(G_Z)
    L_Z = []
    basis = cur.copy()
    for v in ker_X:
        w = v.copy()
        for r, p in enumerate(pivs):
            if w[p]:
                w ^= basis[r]
        nz = np.flatnonzero(w)
        if len(nz) > 0:
            L_Z.append(v.copy())
            pnew = int(nz[0])
            for r in range(len(pivs)):
                if basis[r, pnew]:
                    basis[r] ^= w
            basis = np.vstack([basis, w])
            pivs.append(pnew)
            if len(L_Z) == k:
                break
    L_Z = np.array(L_Z, dtype=np.uint8) if k > 0 else np.zeros((0, n), dtype=np.uint8)

    # Verify symplectic pairing L_X @ L_Z.T is invertible mod 2!
    if k > 0:
        P = (L_X.astype(np.int64) @ L_Z.T.astype(np.int64)) & 1
        _, ppivs = indep_rref(P)
        assert len(ppivs) == k, f"Symplectic pairing rank {len(ppivs)} != k={k}!"
    return k, G_X, G_Z, L_X, L_Z


# ==============================================================================
# 100% INDEPENDENT TANNER GRAPH CONNECTIVITY (QUBITS + X-CHECKS + Z-CHECKS)
# ==============================================================================
def indep_tanner_components(H_X, H_Z):
    mX, n = H_X.shape
    mZ = H_Z.shape[0]
    total = n + mX + mZ
    adj = [[] for _ in range(total)]
    for r in range(mX):
        u = n + r
        for q in np.flatnonzero(H_X[r]):
            qi = int(q)
            adj[u].append(qi)
            adj[qi].append(u)
    for r in range(mZ):
        u = n + mX + r
        for q in np.flatnonzero(H_Z[r]):
            qi = int(q)
            adj[u].append(qi)
            adj[qi].append(u)
    vis = [False] * total
    comps = 0
    for i in range(total):
        if not vis[i]:
            comps += 1
            stack = [i]
            vis[i] = True
            while stack:
                u = stack.pop()
                for v in adj[u]:
                    if not vis[v]:
                        vis[v] = True
                        stack.append(v)
    return comps


# ==============================================================================
# 100% INDEPENDENT Z_8 TRANSVERSALITY & LOGICAL GATE CLASSIFICATION
# ==============================================================================
def indep_audit_z8(G_X, L_X, sigma_sign):
    s_sign = np.asarray(sigma_sign, dtype=np.int64)
    assert set(s_sign.tolist()).issubset({-1, 1}), f"Invalid sigma_sign values: {set(s_sign.tolist())}"
    ker_Z = np.vstack([G_X, L_X]).astype(np.int64)
    GX64 = G_X.astype(np.int64)
    LX64 = L_X.astype(np.int64)
    rX = GX64.shape[0]
    k = LX64.shape[0]
    nk = ker_Z.shape[0]

    # Exact condition 1: linear mod 8
    lin_ok = bool(np.all(((GX64 @ s_sign) % 8) == 0))
    # Exact condition 2: quad mod 4
    quad_ok = True
    for i in range(rX):
        if np.any(((ker_Z @ (GX64[i] * s_sign)) % 4) != 0):
            quad_ok = False
            break
    # Exact condition 3: cubic mod 2 (directly check ALL s in G_X, u < v in ker_Z)
    cubic_ok = True
    for i in range(rX):
        supp = np.flatnonzero(GX64[i])
        M = ker_Z[:, supp]
        G = (M @ M.T) & 1
        np.fill_diagonal(G, 0)
        if np.any(G != 0):
            cubic_ok = False
            break

    # Independent randomized direct phase evaluation (2,000 samples)
    rng = random.Random(99991)
    rand_ok = True
    for _ in range(2000):
        cx = np.array([rng.randint(0, 1) for _ in range(nk)], dtype=np.int64)
        cs = np.array([rng.randint(0, 1) for _ in range(rX)], dtype=np.int64)
        x = (cx @ ker_Z) & 1
        s = (cs @ GX64) & 1
        if int(np.dot(x, s_sign)) % 8 != int(np.dot(x ^ s, s_sign)) % 8:
            rand_ok = False
            break

    # Exact logical polynomial classification:
    # phase(y) = sum_a c_a y_a + sum_{a<b} c_{ab} y_a y_b + sum_{a<b<c} c_{abc} y_a y_b y_c (mod 8)
    # where:
    #   c_a = sum_j sigma_j L_{a,j} mod 8:
    #       odd (1,3,5,7) -> TRUE logical T / T^3 / T^5 / T^7 (non-Clifford level 3!)
    #       2, 6          -> logical S / S^dagger (Clifford level 2)
    #       4             -> logical Pauli Z (Clifford level 1!)
    #   c_{ab} = -2 * sum_j sigma_j (L_{a,j} & L_{b,j}) mod 8:
    #       2, 6          -> TRUE logical CS / CS^dagger (non-Clifford level 3!)
    #       4             -> logical CZ (Clifford level 2!)
    #   c_{abc} = 4 * sum_j (L_{a,j} & L_{b,j} & L_{c,j}) mod 8:
    #       4             -> TRUE logical CCZ (non-Clifford level 3!)
    c_lin = [int(np.dot(LX64[a], s_sign)) % 8 for a in range(k)]
    true_log_T = [a for a, v in enumerate(c_lin) if (v % 2) == 1]
    true_log_S = [a for a, v in enumerate(c_lin) if v in (2, 6)]
    true_log_Z = [a for a, v in enumerate(c_lin) if v == 4]

    true_log_CS = []
    true_log_CZ = []
    for a, b in itertools.combinations(range(k), 2):
        wab = int(np.dot(LX64[a] & LX64[b], s_sign))
        cab = (-2 * wab) % 8
        if cab in (2, 6):
            true_log_CS.append((a, b, cab))
        elif cab == 4:
            true_log_CZ.append((a, b, cab))

    true_log_CCZ = []
    for a, b, c in itertools.combinations(range(k), 3):
        wabc = int(np.sum(LX64[a] & LX64[b] & LX64[c])) & 1
        if wabc == 1:
            true_log_CCZ.append((a, b, c))

    # Cross-check the logical phase polynomial formula on 500 random logical states y in {0,1}^k!
    poly_ok = True
    for _ in range(500):
        y = [rng.randint(0, 1) for _ in range(k)]
        x = np.zeros(LX64.shape[1], dtype=np.int64)
        for a in range(k):
            if y[a]:
                x ^= LX64[a]
        ph_direct = int(np.dot(x, s_sign)) % 8
        ph_poly = 0
        for a in range(k):
            if y[a]:
                ph_poly += c_lin[a]
        for a, b, cab in true_log_CS + true_log_CZ:
            if y[a] and y[b]:
                ph_poly += cab
        for a, b, c in true_log_CCZ:
            if y[a] and y[b] and y[c]:
                ph_poly += 4
        if (ph_poly % 8) != ph_direct:
            poly_ok = False
            break

    # Independent max parallel disjoint CCZ via CP-SAT
    par_ccz, par_opt = 0, True
    if true_log_CCZ:
        model = cp_model.CpModel()
        xvars = [model.NewBoolVar(f"t{i}") for i in range(len(true_log_CCZ))]
        for q in range(k):
            inc = [xvars[i] for i, tr in enumerate(true_log_CCZ) if q in tr]
            if inc:
                model.Add(sum(inc) <= 1)
        model.Maximize(sum(xvars))
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 10.0
        st = solver.Solve(model)
        par_ccz = int(round(solver.ObjectiveValue()))
        par_opt = (st == cp_model.OPTIMAL)

    return {
        "lin_ok": lin_ok,
        "quad_ok": quad_ok,
        "cubic_ok": cubic_ok,
        "rand_ok": rand_ok,
        "poly_ok": poly_ok,
        "c_lin": c_lin,
        "true_log_T_cnt": len(true_log_T),
        "true_log_S_cnt": len(true_log_S),
        "true_log_Z_cnt": len(true_log_Z),
        "true_log_CS_cnt": len(true_log_CS),
        "true_log_CZ_cnt": len(true_log_CZ),
        "true_log_CCZ_cnt": len(true_log_CCZ),
        "par_ccz": par_ccz,
        "par_opt": par_opt,
    }


# ==============================================================================
# 100% INDEPENDENT DISTANCE VERIFICATION (EXACT MITM + CP-SAT WITH WITNESS CHECK)
# ==============================================================================
def indep_exact_dZ_lb(H_X, L_X, max_wt=4):
    mX, n = H_X.shape
    # Check if all-1s is in rowspace(H_X)
    _, p0 = indep_rref(H_X)
    _, p1 = indep_rref(np.vstack([H_X, np.ones((1, n), dtype=np.uint8)]))
    all_even = (len(p1) == len(p0))

    col_h = [0] * n
    col_l = [0] * n
    for j in range(n):
        m = 0
        for r in np.flatnonzero(H_X[:, j]):
            m |= (1 << int(r))
        col_h[j] = m
        ml = 0
        for r in np.flatnonzero(L_X[:, j]):
            ml |= (1 << int(r))
        col_l[j] = ml

    distinct_cols = (len(set(col_h)) == n)
    # wt 1
    for j in range(n):
        if col_h[j] == 0 and col_l[j] != 0:
            return 1, all_even, distinct_cols
    # wt 2
    seen = {}
    for j in range(n):
        m = col_h[j]
        for prev in seen.get(m, []):
            if (col_l[prev] ^ col_l[j]) != 0:
                return 2, all_even, distinct_cols
        seen.setdefault(m, []).append(j)
    if max_wt <= 2:
        return (4 if all_even else 3), all_even, distinct_cols

    # wt 3 if not all_even
    if not all_even:
        for i in range(n):
            for j in range(i + 1, n):
                need = col_h[i] ^ col_h[j]
                for idx in seen.get(need, []):
                    if idx > j and (col_l[i] ^ col_l[j] ^ col_l[idx]) != 0:
                        return 3, all_even, distinct_cols

    # wt 4 MITM
    buckets = {}
    for i in range(n):
        hi, li = col_h[i], col_l[i]
        for j in range(i + 1, n):
            key = hi ^ col_h[j]
            lij = li ^ col_l[j]
            for (a, b, lab) in buckets.get(key, []):
                if a != i and a != j and b != i and b != j:
                    if (lab ^ lij) != 0:
                        return 4, all_even, distinct_cols
            buckets.setdefault(key, []).append((i, j, lij))

    return (6 if all_even else 5), all_even, distinct_cols


def indep_cpsat_distance(H_check, L_dual, time_limit=20.0):
    n = H_check.shape[1]
    model = cp_model.CpModel()
    e = [model.NewBoolVar(f"e{i}") for i in range(n)]
    for r in range(H_check.shape[0]):
        supp = np.flatnonzero(H_check[r])
        if len(supp) == 0:
            continue
        kv = model.NewIntVar(0, len(supp) // 2, f"k{r}")
        model.Add(sum(e[int(i)] for i in supp) == 2 * kv)
    lbits = []
    for r in range(L_dual.shape[0]):
        supp = np.flatnonzero(L_dual[r])
        b = model.NewBoolVar(f"b{r}")
        kv = model.NewIntVar(0, len(supp) // 2, f"kl{r}")
        model.Add(sum(e[int(i)] for i in supp) == 2 * kv + b)
        lbits.append(b)
    model.Add(sum(lbits) >= 1)
    model.Minimize(sum(e))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_search_workers = 8
    st = solver.Solve(model)
    if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        vec = np.array([int(solver.Value(e[i])) for i in range(n)], dtype=np.int64)
        # Verify witness directly!
        assert np.all(((H_check.astype(np.int64) @ vec) & 1) == 0), "Witness failed H_check @ e == 0!"
        assert np.any(((L_dual.astype(np.int64) @ vec) & 1) == 1), "Witness failed L_dual @ e != 0!"
        return int(vec.sum()), (st == cp_model.OPTIMAL)
    return None, False


def build_all_14():
    items = []
    for lbl, H in [
        ("A3t_m4_d4", ((1, 0, 3), (0, 2, 2), (0, 0, 8))),
        ("A3t_m5_d4", ((1, 0, 3), (0, 1, 7), (0, 0, 20))),
        ("A3t_m6_d4", ((1, 0, 3), (0, 1, 7), (0, 0, 24))),
        ("A3t_m13_d6", ((1, 0, 23), (0, 1, 39), (0, 0, 52))),
        ("A3t_m16_d6", ((1, 0, 7), (0, 1, 11), (0, 0, 64))),
    ]:
        H_X, H_Z, sig, _ = build_a3tilde_involution_code(H)
        items.append((lbl, H_X, H_Z, sig))

    for lbl, H in [
        ("Tet5_m3_d4", ((2, 0, 2), (0, 2, 2), (0, 0, 6))),
        ("Tet5_m9_d6", ((2, 0, 4), (0, 2, 8), (0, 0, 18))),
    ]:
        H_X, H_Z, sig, _ = build_5tet_involution_code(H)
        items.append((lbl, H_X, H_Z, sig))

    (mWD4, mulWD4), _ = group_Z2_3_S4()
    res_wd4 = build_color_code_from_4_involutions_fast(mulWD4, (1, 2, 3, 63), max_wX=24, max_wZ=6)
    color_wd = [-1] * mWD4; color_wd[0] = 0; q = [0]
    while q:
        u = q.pop(0)
        for g in (1, 2, 3, 63):
            v = int(mulWD4[u, g])
            if color_wd[v] == -1: color_wd[v] = color_wd[u] ^ 1; q.append(v)
    sig_wd4 = np.array([1 if c == 0 else -1 for c in color_wd], dtype=np.int32)
    items.append(("WeylD4_d4", res_wd4["H_X"], res_wd4["H_Z"], sig_wd4))

    gdict = {name: mul for name, mul in build_bolza_888_surface()}
    s_z4 = find_2d_hyperbolic_3inv_surfaces("(Z_4xZ_4)|xZ_2 (32)", gdict["(Z_4xZ_4)|xZ_2 (32)"], max_ord=4)[0]
    H_X, H_Z, sig, _ = build_prism_3d_color_from_2d_3inv(s_z4[4], L_z=4)
    items.append(("HypPrism_Z4sqZ2_k21_d4", H_X, H_Z, sig))

    s_b3 = find_2d_hyperbolic_3inv_surfaces("S4 x Z2 = B3 (48)", gdict["S4 x Z2 = B3 (48)"], max_ord=4)[0]
    H_X, H_Z, sig, _ = build_prism_3d_color_from_2d_3inv(s_b3[4], L_z=4)
    items.append(("HypPrism_B3_k21_d4", H_X, H_Z, sig))

    mZ2, mulZ2 = group_cyclic(2)
    mPSL7, mulPSL7, _ = group_PSL2(7)
    mPSL7Z2, mulPSL7Z2 = direct_product_group(mulPSL7, mulZ2)
    clean_psl = sniper_schreier_2d("PSL27xZ2", mulPSL7Z2, max_ord=4, target_T=(48,))
    s_g4 = [x for x in clean_psl if x[2] == 4][0]
    H_X, H_Z, sig, _ = build_prism_3d_color_from_2d_3inv(s_g4[4], L_z=4)
    items.append(("HypPrism_PSL27_k27_d4", H_X, H_Z, sig))

    t_hyp = (5, 47, 217, 143)
    res_hyp = build_color_code_from_4_involutions_fast(mulPSL7Z2, t_hyp, max_wX=48, max_wZ=8)
    col_h = [-1] * mPSL7Z2; col_h[0] = 0; q = [0]
    while q:
        u = q.pop(0)
        for g in t_hyp:
            v = int(mulPSL7Z2[u, g])
            if col_h[v] == -1: col_h[v] = col_h[u] ^ 1; q.append(v)
    sig_hyp = np.array([1 if c == 0 else -1 for c in col_h], dtype=np.int32)
    items.append(("Hyp3D_PSL27xZ2_k18_d4", res_hyp["H_X"], res_hyp["H_Z"], sig_hyp))

    m_fcc, mul_fcc, t_fcc = build_4color_bcc_twisted(2, use_bcc="fcc")
    res_fcc = build_color_code_3d_from_involutions(mul_fcc, t_fcc)
    col_f = [-1] * m_fcc; col_f[0] = 0; q = [0]
    while q:
        u = q.pop(0)
        for g in t_fcc:
            v = int(mul_fcc[u, g])
            if col_f[v] == -1: col_f[v] = col_f[u] ^ 1; q.append(v)
    sig_fcc = np.array([1 if c == 0 else -1 for c in col_f], dtype=np.int32)
    items.append(("C434_FCC_d4", res_fcc["H_X"], res_fcc["H_Z"], sig_fcc))

    pts = [v for v in range(1, 16)]
    H_X_rm = np.array([[1 if (v >> b) & 1 else 0 for v in pts] for b in range(4)], dtype=np.uint8)
    z_rm = [np.array([1 if ((v >> b1) & 1) and ((v >> b2) & 1) else 0 for v in pts], dtype=np.uint8)
            for b1, b2 in itertools.combinations(range(4), 2)] + [H_X_rm[b].copy() for b in range(4)]
    H_Z_rm = np.array(z_rm, dtype=np.uint8)
    items.append(("RM15_d3", H_X_rm, H_Z_rm, np.ones(15, dtype=np.int32)))
    return items


def audit_existing_3block():
    print("\n=== PART 2: INDEPENDENT AUDIT OF EXISTING 3-BLOCK CODES (T3_m12_d4 & T4_m23_d4_odd) ===", flush=True)
    # 1. Verify T3_m12_d4 claimed 3-orbit depth-3 zero-Clifford 1-block CCZ: (r,s) = [(0,0),(10,8),(11,4)]
    m = 12
    H_X, H_Z = build_twisted_rtorus(m, (1, 3, 5))
    k, G_X, G_Z, L_X, L_Z = indep_css_basis(H_X, H_Z)
    triples = []
    for (r, s) in [(0, 0), (10, 8), (11, 4)]:
        for g in range(m):
            triples.append((g, m + (g + r) % m, 2 * m + (g + s) % m))
    triples = np.array(triples, dtype=np.int32)
    I, J, L = triples[:, 0], triples[:, 1], triples[:, 2]
    # Check depth per qubit
    deg = np.bincount(triples.ravel(), minlength=36)
    # Exhaustive check on all 2^14 = 16,384 codewords!
    rX = G_X.shape[0]
    stabs = np.zeros((1 << rX, 36), dtype=np.uint8)
    for b in range(rX):
        stabs[1 << b : 1 << (b + 1)] = stabs[: 1 << b] ^ G_X[b]
    leak = 0
    log_ph = {}
    for y in range(1 << k):
        xl = np.zeros(36, dtype=np.uint8)
        for b in range(k):
            if (y >> b) & 1:
                xl ^= L_X[b]
        ws = stabs ^ xl
        ph = ((ws[:, I] & ws[:, J] & ws[:, L]).sum(axis=1)) & 1
        if not np.all(ph == ph[0]):
            leak += 1
        log_ph[y] = int(ph[0])
    c012 = sum(log_ph[y] for y in range(8)) & 1
    print(f"  T3_m12_d4 (r,s)=[(0,0),(10,8),(11,4)]: #CCZ={len(triples)}, deg_set={set(deg.tolist())}, leak={leak}, log_ph={log_ph}, c012={c012}", flush=True)

    # 2. Verify T4_m23_d4_odd claimed 3-orbit depth-3 zero-Clifford 1-block CCZ: (r,s) = [(9,0),(9,8),(9,16)]
    m4 = 23
    H_X4, H_Z4 = build_twisted_rtorus(m4, (1, 6, 8, 10))
    k4, G_X4, G_Z4, L_X4, L_Z4 = indep_css_basis(H_X4, H_Z4)
    ker_Z4 = np.vstack([G_X4, L_X4])
    triples4 = []
    for (r, s) in [(9, 0), (9, 8), (9, 16)]:
        for g in range(m4):
            triples4.append((g, m4 + (g + r) % m4, 2 * m4 + (g + s) % m4))
    triples4 = np.array(triples4, dtype=np.int32)
    I4, J4, L4 = triples4[:, 0], triples4[:, 1], triples4[:, 2]
    def eval_P4(v): return int(((v[I4] & v[J4] & v[L4]).sum()) & 1)
    # Check cubic, quad, lin directly!
    lin4 = sum(eval_P4(s) for s in G_X4)
    quad4 = 0
    for s in G_X4:
        ps = eval_P4(s)
        for u in ker_Z4:
            if (eval_P4(s ^ u) ^ ps ^ eval_P4(u)) != 0:
                quad4 += 1
    cub4 = 0
    for s in G_X4:
        for a in range(ker_Z4.shape[0]):
            for b in range(a + 1, ker_Z4.shape[0]):
                u, v = ker_Z4[a], ker_Z4[b]
                val = ((s[I4] & u[J4] & v[L4]) ^ (s[I4] & v[J4] & u[L4])
                     ^ (u[I4] & s[J4] & v[L4]) ^ (u[I4] & v[J4] & s[L4])
                     ^ (v[I4] & s[J4] & u[L4]) ^ (v[I4] & u[J4] & s[L4])).sum() & 1
                if val: cub4 += 1
    deg4 = np.bincount(triples4.ravel(), minlength=92)
    print(f"  T4_m23_d4_odd (r,s)=[(9,0),(9,8),(9,16)]: #CCZ={len(triples4)}, deg_set={set(deg4.tolist())}, lin_viol={lin4}, quad_viol={quad4}, cub_viol={cub4}", flush=True)


if __name__ == "__main__":
    with open(os.path.join(TRACK1, "champions_1block.json"), "r", encoding="utf-8") as f:
        claimed = {c["label"]: c for c in json.load(f)["champions"]}

    print("=== PART 1: INDEPENDENT HOSTILE AUDIT OF ALL 14 TRACK_1BLOCK CHAMPIONS ===", flush=True)
    items = build_all_14()
    discrepancies = []

    for lbl, H_X, H_Z, sig in items:
        cl = claimed[lbl]
        n = H_X.shape[1]
        comps = indep_tanner_components(H_X, H_Z)
        k, G_X, G_Z, L_X, L_Z = indep_css_basis(H_X, H_Z)

        wX_arr = H_X.sum(axis=1).astype(int)
        wZ_arr = H_Z.sum(axis=1).astype(int)
        wX_set = sorted(set(wX_arr.tolist()))
        wZ_set = sorted(set(wZ_arr.tolist()))

        z8 = indep_audit_z8(G_X, L_X, sig)
        assert z8["lin_ok"] and z8["quad_ok"] and z8["cubic_ok"] and z8["rand_ok"] and z8["poly_ok"], f"{lbl}: Z8 FAILED {z8}"

        # Distance check
        max_wt = 4 if cl["dZ"] >= 5 else 2
        lb_dZ, all_even, distinct_cols = indep_exact_dZ_lb(H_X, L_X, max_wt=max_wt)
        dZ_wit, dZ_cp_opt = indep_cpsat_distance(H_X, L_X, time_limit=15.0)
        dZ_exact = (dZ_wit is not None and (dZ_cp_opt or lb_dZ >= dZ_wit))

        # Check dX for OPT-claimed codes (and fast check for others)
        dX_lim = 25.0 if cl["optX"] else 5.0
        dX_wit, dX_cp_opt = indep_cpsat_distance(H_Z, L_Z, time_limit=dX_lim)

        # Compare every field against claimed JSON!
        issues = []
        if n != cl["n"]: issues.append(f"n: {n} vs {cl['n']}")
        if k != cl["k"]: issues.append(f"k: {k} vs {cl['k']}")
        if comps != 1: issues.append(f"Tanner comps={comps} != 1")
        if wX_set != cl["wX_set"]: issues.append(f"wX_set: {wX_set} vs {cl['wX_set']}")
        if wZ_set != cl["wZ_set"]: issues.append(f"wZ_set: {wZ_set} vs {cl['wZ_set']}")
        if G_X.shape[0] != cl["rank_HX"]: issues.append(f"rank_HX: {G_X.shape[0]} vs {cl['rank_HX']}")
        if G_Z.shape[0] != cl["rank_HZ"]: issues.append(f"rank_HZ: {G_Z.shape[0]} vs {cl['rank_HZ']}")
        if not distinct_cols and "distinct" in cl["dZ_proof"]:
            issues.append(f"dZ_proof claims all cols distinct, but distinct_cols=False!")
        if dZ_wit != cl["dZ"]:
            issues.append(f"dZ: {dZ_wit} vs {cl['dZ']}")
        if cl["optZ"] and not dZ_exact:
            issues.append(f"optZ claimed True, but lb={lb_dZ}, cp_opt={dZ_cp_opt}")
        if cl["optX"] and (dX_wit != cl["dX"] or not dX_cp_opt):
            issues.append(f"optX claimed True ({cl['dX']}), audit got dX={dX_wit} opt={dX_cp_opt}")
        if (not cl["optX"]) and dX_wit is not None and dX_wit < cl["dX"]:
            issues.append(f"NOTE: found smaller dX witness {dX_wit} < claimed UB {cl['dX']} (UB still valid)")
        if z8["true_log_CCZ_cnt"] != cl["log_CCZ_count"]:
            issues.append(f"log_CCZ_count: {z8['true_log_CCZ_cnt']} vs {cl['log_CCZ_count']}")
        if z8["par_ccz"] != cl["max_parallel_disjoint_CCZ"]:
            issues.append(f"par_ccz: {z8['par_ccz']} vs {cl['max_parallel_disjoint_CCZ']}")

        # CRITICAL GATE-CLASSIFICATION CHECK!
        if cl["log_T_count"] != z8["true_log_T_cnt"]:
            issues.append(f"log_T_count: {cl['log_T_count']} vs {z8['true_log_T_cnt']}")
        if cl["log_S_count"] != z8["true_log_S_cnt"]:
            issues.append(f"log_S_count: {cl['log_S_count']} vs {z8['true_log_S_cnt']}")
        if cl["log_Z_count"] != z8["true_log_Z_cnt"]:
            issues.append(f"log_Z_count: {cl['log_Z_count']} vs {z8['true_log_Z_cnt']}")
        if cl["log_CS_count"] != z8["true_log_CS_cnt"]:
            issues.append(f"log_CS_count: {cl['log_CS_count']} vs {z8['true_log_CS_cnt']}")
        if cl["log_CZ_count"] != z8["true_log_CZ_cnt"]:
            issues.append(f"log_CZ_count: {cl['log_CZ_count']} vs {z8['true_log_CZ_cnt']}")

        status = "PASS" if not issues else "ISSUES"
        print(
            f"  [{status:6s}] {lbl:25s} | [[{n:3d},{k:2d},dZ={dZ_wit}(lb={lb_dZ},opt={dZ_exact}),dX={dX_wit}(opt={dX_cp_opt})]] "
            f"| Z8=OK | T={z8['true_log_T_cnt']} S={z8['true_log_S_cnt']} Z={z8['true_log_Z_cnt']} "
            f"| CS={z8['true_log_CS_cnt']} CZ={z8['true_log_CZ_cnt']} | CCZ={z8['true_log_CCZ_cnt']}(par={z8['par_ccz']})",
            flush=True,
        )
        for iss in issues:
            print(f"      >>> {iss}", flush=True)
            discrepancies.append((lbl, iss))

    audit_existing_3block()
    print(f"\nTOTAL DISCREPANCIES FOUND: {len(discrepancies)}", flush=True)
