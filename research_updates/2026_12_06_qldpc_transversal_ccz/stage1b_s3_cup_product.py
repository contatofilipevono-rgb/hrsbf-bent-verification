"""
Stage 1B: Fix triple support to S_3 permutations of (0,1,2) (the true 3D cup-product
subspace!), verify the 3D Toric Code recovers the exact 6-term Alexander-Whitney
cup product (depth 2 per qubit!), AND test Trivariate Tricycle codes over
Z_l, Z_a x Z_b, Z_a x Z_b x Z_c with exact distances (d_X, d_Z) and minimum-weight
(minimum-depth!) logical CCZ circuits via OR-Tools CP-SAT!
"""
import itertools
import time
import numpy as np
from ortools.sat.python import cp_model
from stage1_koszul_ccz_probe import (
    gf2_rref,
    gf2_nullspace,
    group_ops,
    build_trivariate_tricycle,
    css_logicals,
)


def exact_css_distance_cpsat(H_stab, L_log, time_limit=10.0):
    """Exact minimum weight of a nonzero logical operator (e in ker(H_stab) \\ row(H_other))."""
    # Wait: e is a logical X iff H_Z @ e = 0 mod 2 and L_Z @ e != 0 mod 2!
    # Here caller passes H_check (= H_Z for d_X, or H_X for d_Z) and L_dual (= L_Z for d_X, or L_X for d_Z).
    n = H_stab.shape[1]
    model = cp_model.CpModel()
    e = [model.NewBoolVar(f"e_{i}") for i in range(n)]
    # Parity checks: H_stab @ e = 0 mod 2
    for r in range(H_stab.shape[0]):
        supp = np.flatnonzero(H_stab[r])
        if len(supp) == 0:
            continue
        k_var = model.NewIntVar(0, len(supp) // 2, f"kz_{r}")
        model.Add(sum(e[int(i)] for i in supp) == 2 * k_var)
    # Non-trivial logical: at least one row of L_log has odd overlap with e!
    l_bits = []
    for r in range(L_log.shape[0]):
        supp = np.flatnonzero(L_log[r])
        b = model.NewBoolVar(f"lb_{r}")
        k_var = model.NewIntVar(0, len(supp) // 2, f"kl_{r}")
        model.Add(sum(e[int(i)] for i in supp) == 2 * k_var + b)
        l_bits.append(b)
    model.Add(sum(l_bits) >= 1)
    model.Minimize(sum(e))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_search_workers = 8
    status = solver.Solve(model)
    if status == cp_model.OPTIMAL:
        return int(round(solver.ObjectiveValue())), True
    elif status == cp_model.FEASIBLE:
        return int(round(solver.ObjectiveValue())), False
    return None, False


def find_ti_ccz_s3(m, add, H_X, L_X, G_X, mode="S3"):
    """
    Find ALL translation-invariant local trilinear cocycles with sector triples:
      mode='012': [(0,1,2)]
      mode='S3' : all 6 permutations of (0,1,2)
      mode='all': all 27 triples in {0,1,2}^3
    Returns (ker_phi, T_imgs, vars_list, nontrivial_dim, logical_tensors).
    """
    if mode == "012":
        triples = [(0, 1, 2)]
    elif mode == "S3":
        triples = list(itertools.permutations((0, 1, 2)))
    else:
        triples = list(itertools.product(range(3), repeat=3))
    vars_list = [(a, b, c, r, s) for (a, b, c) in triples for r in range(m) for s in range(m)]
    nvars = len(vars_list)
    ker_Z = np.vstack([G_X, L_X])
    s0 = H_X[0].reshape(3, m)
    K_vecs = ker_Z.reshape(-1, 3, m)
    L_vecs = L_X.reshape(-1, 3, m)
    nk = K_vecs.shape[0]
    k = L_vecs.shape[0]

    # Wait: even better! Instead of checking ALL nk x nk pairs (slow if nk is large),
    # note that G_X is spanned by G-shifts of s0! So ker(H_Z) is spanned by:
    #   {T_g s0 : g in G} U {L_X}!
    # Actually, let's check ALL (s0, K_i, K_j) where K_i, K_j run over ker_Z —
    # using vectorized numpy this is blazingly fast!
    def eval_constraints():
        # Maintain incremental RREF of constraint matrix so memory stays tiny!
        # For each (a,b,c), precompute F_blocks
        # s0 has at most 3 nonzeros per sector a!
        # Let's precompute for each sector a in 0..2:
        #   K_sh[i, b, g_idx, r] = K_vecs[i, b, add[g_idx, r]]
        # Actually for small m <= 36, batching rows is super fast.
        rows = []
        for i in range(nk):
            vi = K_vecs[i]
            for j in range(nk):
                vj = K_vecs[j]
                # 3 equations: (s0, vi, vj), (vi, s0, vj), (vi, vj, s0)
                r1 = np.zeros(nvars, dtype=np.uint8)
                r2 = np.zeros(nvars, dtype=np.uint8)
                r3 = np.zeros(nvars, dtype=np.uint8)
                pos = 0
                for (a, b, c) in triples:
                    # (s0, vi, vj)
                    ug = np.flatnonzero(s0[a])
                    if len(ug):
                        F = (vi[b, add[ug]].T @ vj[c, add[ug]]) & 1
                        r1[pos:pos + m * m] = F.ravel()
                    # (vi, s0, vj): sum_g vi[a,g] s0[b,g+r] vj[c,g+s]
                    # Let h = g + r => g = h - r! Use s0[b, h]=1!
                    # Wait: simpler to use direct add since m is small:
                    # Just do (vi[a, g] == 1) -> O(w(vi))? No, change var h = g+r!
                    # Let ug = {h : s0[b, h] = 1} (weight <= 3!!).
                    # Then for each h in ug and each r: g = h - r, so vi[a, h-r] * vj[c, h-r+s]!
                    # Even simpler: keep (vi, s0, vj) exact via:
                    # for h in flatnonzero(s0[b]): for r: g = (h - r); row[r, s] ^= vi[a, g] * vj[c, g+s]
                    hb = np.flatnonzero(s0[b])
                    if len(hb):
                        F2 = np.zeros((m, m), dtype=np.uint8)
                        for h in hb:
                            # g(r) = h - r -> we want add[g, r] == h
                            # precompute sub[h, r]
                            pass
                    pos += m * m
                rows.append(r1)
        return rows

    # Precompute sub[h, r] = g such that add[g, r] == h
    sub = np.zeros((m, m), dtype=np.int32)
    for g in range(m):
        for r in range(m):
            sub[add[g, r], r] = g

    def row_s0_pos1(u_s0, v, w):
        out = np.zeros(nvars, dtype=np.uint8)
        pos = 0
        for (a, b, c) in triples:
            ug = np.flatnonzero(u_s0[a])
            if len(ug):
                F = (v[b, add[ug]].T @ w[c, add[ug]]) & 1
                out[pos:pos + m * m] = F.ravel()
            pos += m * m
        return out

    def row_s0_pos2(u, v_s0, w):
        out = np.zeros(nvars, dtype=np.uint8)
        pos = 0
        for (a, b, c) in triples:
            hb = np.flatnonzero(v_s0[b])
            if len(hb):
                F = np.zeros((m, m), dtype=np.uint8)
                for h in hb:
                    gs = sub[h]  # gs[r] = h - r
                    ug = u[a, gs]  # (m,)
                    # F[r, s] ^= ug[r] * w[c, add[gs[r], s]]
                    nz_r = np.flatnonzero(ug)
                    if len(nz_r):
                        F[nz_r] ^= w[c, add[gs[nz_r]]]
                out[pos:pos + m * m] = F.ravel()
            pos += m * m
        return out

    def row_s0_pos3(u, v, w_s0):
        out = np.zeros(nvars, dtype=np.uint8)
        pos = 0
        for (a, b, c) in triples:
            hc = np.flatnonzero(w_s0[c])
            if len(hc):
                F = np.zeros((m, m), dtype=np.uint8)
                for h in hc:
                    gs = sub[h]  # gs[s] = h - s
                    ug = u[a, gs]  # (m,) indexed by s
                    nz_s = np.flatnonzero(ug)
                    if len(nz_s):
                        # F[r, s] ^= v[b, add[gs[s], r]]
                        F[:, nz_s] ^= v[b, add[gs[nz_s]]].T
                out[pos:pos + m * m] = F.ravel()
            pos += m * m
        return out

    def row_general(u, v, w):
        out = np.zeros(nvars, dtype=np.uint8)
        pos = 0
        for (a, b, c) in triples:
            ug = np.flatnonzero(u[a])
            if len(ug):
                F = (v[b, add[ug]].T @ w[c, add[ug]]) & 1
                out[pos:pos + m * m] = F.ravel()
            pos += m * m
        return out

    # Build constraint matrix incrementally (compact RREF every 500 rows)
    R_cur = np.zeros((0, nvars), dtype=np.uint8)
    buf = []
    for i in range(nk):
        vi = K_vecs[i]
        for j in range(nk):
            vj = K_vecs[j]
            buf.append(row_s0_pos1(s0, vi, vj))
            buf.append(row_s0_pos2(vi, s0, vj))
            buf.append(row_s0_pos3(vi, vj, s0))
            if len(buf) >= 600:
                M_tmp = np.vstack([R_cur, np.array(buf, dtype=np.uint8)]) if R_cur.shape[0] else np.array(buf, dtype=np.uint8)
                R_cur, _ = gf2_rref(M_tmp)
                buf = []
    if buf:
        M_tmp = np.vstack([R_cur, np.array(buf, dtype=np.uint8)]) if R_cur.shape[0] else np.array(buf, dtype=np.uint8)
        R_cur, _ = gf2_rref(M_tmp)

    ker_phi = gf2_nullspace(R_cur)
    if ker_phi.shape[0] == 0:
        return ker_phi, np.zeros((0, k ** 3), dtype=np.uint8), vars_list, 0

    L_rows = []
    for i in range(k):
        for j in range(k):
            for l in range(k):
                L_rows.append(row_general(L_vecs[i], L_vecs[j], L_vecs[l]))
    L_mat = np.array(L_rows, dtype=np.uint8)
    T_imgs = (ker_phi @ L_mat.T) & 1
    R_img, _ = gf2_rref(T_imgs.T)
    return ker_phi, T_imgs, vars_list, R_img.shape[0]


def min_weight_nontrivial_ccz(ker_phi, T_imgs, vars_list, time_limit=5.0):
    """Find the MINIMUM-WEIGHT (minimum physical CCZ depth!) nontrivial solution in span(ker_phi)."""
    # Equivalently: solve for c in span(ker_phi) minimizing sum(c) subject to T(c) != 0!
    # Wait: even cleaner — let H_eq be the nullspace of ker_phi (i.e. R_cur!), no, ker_phi has dim D_sol.
    # Let x_0..x_{D-1} be coefficients in ker_phi? Only if D is small!
    # Better: use CP-SAT directly on coefficients or check min-wt in coset!
    # Notice ker_phi @ L_mat.T = T_imgs. Split ker_phi into:
    #   ker_triv = {x : x @ T_imgs = 0} (trivial logical CCZ)
    #   nt_reps  = independent rows with T_imgs != 0
    # Minimize Hamming weight of c = sum_a y_a * ker_phi[a] subject to at least one nontrivial T bit = 1!
    n_sol, nvars = ker_phi.shape
    if n_sol == 0:
        return None
    # Compress T_imgs to independent columns only!
    R_t, piv_t = gf2_rref(T_imgs)
    if len(piv_t) == 0:
        return None
    T_red = T_imgs[:, piv_t]  # (n_sol, nt_dim)

    model = cp_model.CpModel()
    y = [model.NewBoolVar(f"y_{a}") for a in range(n_sol)]
    c = [model.NewBoolVar(f"c_{v}") for v in range(nvars)]
    for v in range(nvars):
        supp = np.flatnonzero(ker_phi[:, v])
        if len(supp) == 0:
            model.Add(c[v] == 0)
        else:
            kv = model.NewIntVar(0, len(supp) // 2, f"kc_{v}")
            model.Add(sum(y[int(a)] for a in supp) == 2 * kv + c[v])
    t_bits = []
    for j in range(T_red.shape[1]):
        supp = np.flatnonzero(T_red[:, j])
        tb = model.NewBoolVar(f"tb_{j}")
        kt = model.NewIntVar(0, len(supp) // 2, f"kt_{j}")
        model.Add(sum(y[int(a)] for a in supp) == 2 * kt + tb)
        t_bits.append(tb)
    model.Add(sum(t_bits) >= 1)
    model.Minimize(sum(c))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_search_workers = 8
    status = solver.Solve(model)
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        c_vec = np.array([solver.Value(cv) for cv in c], dtype=np.uint8)
        y_vec = np.array([solver.Value(yv) for yv in y], dtype=np.uint8)
        T_vec = (y_vec @ T_imgs) & 1
        supp = [vars_list[v] for v in np.flatnonzero(c_vec)]
        return int(c_vec.sum()), (status == cp_model.OPTIMAL), supp, T_vec
    return None


if __name__ == "__main__":
    tests = [
        ("3D Toric Z_2^3 (sanity!)", (2, 2, 2), [0, 4], [0, 2], [0, 1]),
        ("Twisted 3D Toric Z_14 (1+x, 1+x^2, 1+x^4)", (14,), [0, 1], [0, 2], [0, 4]),
        ("Twisted 3D Toric Z_16 (1+x, 1+x^3, 1+x^5)", (16,), [0, 1], [0, 3], [0, 5]),
        ("TT Z_3 x Z_3 (wt3: 1+x+x^2, 1+y+y^2, 1+xy+x^2y^2)", (3, 3), [0, 3, 6], [0, 1, 2], [0, 4, 8]),
        ("TT Z_2 x Z_2 x Z_2 (wt2,2,4: 1+x, 1+y, 1+z+xz+yz)", (2, 2, 2), [0, 4], [0, 2], [0, 1, 5, 3]),
        ("TT Z_3 x Z_3 (wt3: 1+x+y, 1+x+x^2y, 1+y+xy^2)", (3, 3), [0, 3, 1], [0, 3, 7], [0, 1, 5]),
        ("TT Z_7 (wt3: 1+x+x^3, 1+x^2+x^6, 1+x^4+x^5)", (7,), [0, 1, 3], [0, 2, 6], [0, 4, 5]),
        ("TT Z_4 x Z_2 (wt4,2,4)", (4, 2), [0, 2, 4, 6], [0, 1], [0, 2, 1, 3]),
        ("TT Z_3 x Z_4 (wt3: 1+x+x^2, 1+y+y^2, 1+y^2+y^3)", (3, 4), [0, 4, 8], [0, 1, 2], [0, 2, 3]),
    ]
    for name, dims, pa, pb, pc in tests:
        t0 = time.time()
        m, add, neg, HX, HZ, MZ = build_trivariate_tricycle(dims, pa, pb, pc)
        k, GX, GZ, LX, LZ = css_logicals(HX, HZ)
        wX = int(HX[0].sum()); wZ = int(HZ.sum(1).max())
        if k == 0:
            print(f"{name}: [[{3*m}, 0]]")
            continue
        dX, optX = exact_css_distance_cpsat(HZ, LZ, time_limit=5.0)
        dZ, optZ = exact_css_distance_cpsat(HX, LX, time_limit=5.0)
        ker_phi, T_imgs, vars_list, nt_dim = find_ti_ccz_s3(m, add, HX, LX, GX, mode="S3")
        print(f"\n[{name}]")
        print(f"  [[{3*m}, {k}, dX={dX}{'' if optX else '?'}, dZ={dZ}{'' if optZ else '?'}]] | w=({wX},{wZ}) | S3 cocycle dim={ker_phi.shape[0]}, NONTRIVIAL CCZ_dim={nt_dim} ({time.time()-t0:.2f}s)")
        if nt_dim > 0:
            res = min_weight_nontrivial_ccz(ker_phi, T_imgs, vars_list, time_limit=5.0)
            if res is not None:
                wt, is_opt, supp, T_vec = res
                # Per-sector degree (= max physical CCZ depth per qubit in each block!)
                deg1 = [0, 0, 0]; deg2 = [0, 0, 0]; deg3 = [0, 0, 0]
                for (a, b, c, r, s) in supp:
                    deg1[a] += 1; deg2[b] += 1; deg3[c] += 1
                max_deg = max(deg1 + deg2 + deg3)
                T = T_vec.reshape(k, k, k)
                nz = list(zip(*np.nonzero(T)))
                print(f"  -> MIN-WEIGHT CCZ circuit: #terms={wt} ({'OPT' if is_opt else 'UB'}), max_qubit_degree={max_deg} (blk1={deg1}, blk2={deg2}, blk3={deg3})")
                print(f"     terms={supp[:8]}{'...' if len(supp)>8 else ''}")
                print(f"     #logical CCZ monomials={len(nz)}, sample={nz[:6]}")
