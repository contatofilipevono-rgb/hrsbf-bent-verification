"""
Probe 1D: INSPECT THE EXACT 3-ORBIT, DEPTH-3, ZERO-CZ, ZERO-Z 1-BLOCK CCZ CIRCUIT
ON T3_m12_d4 [[36,3,4]] AND TEST IT ACROSS T3_m27_d5 [[81,3,5]], T3_m38_d6 [[114,3,6]],
T3_m70_d7 [[210,3,7]], T3_m92_d8 [[276,3,8]], AND T4_m23_d4_odd [[92,4,4]]!!

CRITICAL SCIENTIFIC CHECK:
  1. Print the EXACT 3 orbits on T3_m12_d4 (sectors + shifts relative to s_vec = (1,3,5))!
  2. Check whether the 3 orbits are a LOCAL constant-depth algebraic formula (e.g. cube paths /
     cup-1 / Steenrod formula valid for ALL m!) OR specific to finite m (like wrapping around Z_m)!
  3. Test directly on T3_m27_d5 [[81,3,5]], T3_m38_d6 [[114,3,6]], AND T4_m23_d4_odd [[92,4,4]]!
"""
import os
import sys
import time
import itertools
import numpy as np
from ortools.sat.python import cp_model

PARENT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PARENT)

from stage1_koszul_ccz_probe import gf2_rref, css_logicals
from stage3a_twisted_rtorus_ccz import build_twisted_rtorus


def inspect_t3_solution(m, s_vec, time_limit=20.0):
    R = len(s_vec)
    n = R * m
    H_X, H_Z = build_twisted_rtorus(m, s_vec)
    k, G_X, G_Z, L_X, L_Z = css_logicals(H_X, H_Z)
    ker_Z = np.vstack([G_X, L_X])
    nk = ker_Z.shape[0]

    # Build ONLY cross-sector orbits (one qubit in sector 0, one in sector 1, one in sector 2) FIRST!
    # Wait: also build ALL orbits for T3_m12_d4, and for larger m test cross-sector (0,1,2) orbits (only m^2 orbits!!)!
    # For m=12: m^2 = 144 cross-sector orbits! For m=27: m^2 = 729! For m=38: m^2 = 1444!
    # Let's check cross-sector (0, 1, 2) orbits FIRST: {(0, g), (1, g+r), (2, g+s)} for r, s in 0..m-1!
    orbits = []
    meta = []
    for r in range(m):
        for s in range(m):
            arr = np.array([(0 * m + g, 1 * m + (g + r) % m, 2 * m + (g + s) % m) for g in range(m)], dtype=np.int32)
            orbits.append(arr)
            meta.append((r, s))
    n_orb = len(orbits)

    # Precompute check-graph distances from qubit 0 to all qubits!
    adj = ((H_X.T @ H_X) + (H_Z.T @ H_Z)) > 0
    dist_q = np.full((n, n), 99, dtype=np.int32)
    for start in range(n):
        dist_q[start, start] = 0
        q = [start]; qi = 0
        while qi < len(q):
            u = q[qi]; qi += 1
            for v in np.flatnonzero(adj[u]):
                if dist_q[start, v] == 99:
                    dist_q[start, v] = dist_q[start, u] + 1
                    q.append(int(v))
    orb_diam = np.array([max(dist_q[arr[0,0], arr[0,1]], dist_q[arr[0,0], arr[0,2]], dist_q[arr[0,1], arr[0,2]]) for arr in orbits], dtype=np.int32)

    # Fast evaluation of W3_orbit(s0, u, v) for cross-sector (0,1,2) orbits!
    # Triple is (0: g, 1: g+r, 2: g+s).
    # For s0 = H_X[0], split u, v, s0 into 3 sectors of length m!
    s0 = H_X[0].reshape(R, m)
    K = ker_Z.reshape(nk, R, m)
    L = L_X.reshape(k, R, m)

    # Vectorized eval for a triple (u, v, w) of shape (R, m):
    # W3(r, s) = sum_g [
    #   u0[g]*(v1[g+r]*w2[g+s] ^ w1[g+r]*v2[g+s])
    #   ^ v0[g]*(u1[g+r]*w2[g+s] ^ w1[g+r]*u2[g+s])
    #   ^ w0[g]*(u1[g+r]*v2[g+s] ^ v1[g+r]*u2[g+s]) ] mod 2!
    # Precompute circular shift table sh[g, r] = (g + r) % m
    idx_g = np.arange(m, dtype=np.int32)[:, None]
    idx_r = np.arange(m, dtype=np.int32)[None, :]
    add_tbl = (idx_g + idx_r) % m

    def eval_cross(U, V, W):
        # Returns uint8 vector of length m*m
        # For each term A0[g] * B1[g+r] * C2[g+s]:
        # Let ug = flatnonzero(A0). Then M[r, s] ^= (B1[add[ug]].T @ C2[add[ug]]) & 1!
        M = np.zeros((m, m), dtype=np.uint8)
        for A0, B1, C2 in [
            (U[0], V[1], W[2]), (U[0], W[1], V[2]),
            (V[0], U[1], W[2]), (V[0], W[1], U[2]),
            (W[0], U[1], V[2]), (W[0], V[1], U[2]),
        ]:
            ug = np.flatnonzero(A0)
            if len(ug):
                M ^= ((B1[add_tbl[ug]].T @ C2[add_tbl[ug]]) & 1).astype(np.uint8)
        return M.ravel()

    rows = []
    for a in range(nk):
        for b in range(a + 1, nk):
            r = eval_cross(s0, K[a], K[b])
            if np.any(r):
                rows.append(r)
    M_stab = np.array(rows, dtype=np.uint8)
    M_rref, pivs = gf2_rref(M_stab)
    M_red = M_rref[:len(pivs)]
    v_log = eval_cross(L[0], L[1], L[2])

    print(f"\n=== T{R}_m{m} (s={s_vec}, n={n}, k={k}) — Cross-Sector (0,1,2) TI Orbits ({n_orb}) ===", flush=True)
    for max_d in range(1, int(orb_diam.max()) + 1):
        idx_sub = np.flatnonzero(orb_diam <= max_d)
        if len(idx_sub) == 0: continue
        M_sub = M_red[:, idx_sub]
        v_sub = v_log[idx_sub]
        _, p1 = gf2_rref(M_sub)
        _, p2 = gf2_rref(np.vstack([M_sub, v_sub[None, :]]))
        esc = len(p2) > len(p1)
        print(f"  diam <= {max_d}: #orbits={len(idx_sub):4d}, stab_rank={len(p1):3d} | escapes={esc}", flush=True)
        if esc:
            # Solve minimum number of orbits (= exact CCZ depth per qubit since each cross-sector orbit gives deg 1 in each sector!!)
            R_sub, p_sub = gf2_rref(M_sub)
            model = cp_model.CpModel()
            x = [model.NewBoolVar(f"x_{i}") for i in range(len(idx_sub))]
            for r_idx in range(len(p_sub)):
                supp = np.flatnonzero(R_sub[r_idx])
                if len(supp) == 0: continue
                kv = model.NewIntVar(0, len(supp) // 2, f"ks_{r_idx}")
                model.Add(sum(x[int(c)] for c in supp) == 2 * kv)
            lsupp = np.flatnonzero(v_sub)
            kl = model.NewIntVar(0, len(lsupp) // 2, "kl")
            model.Add(sum(x[int(c)] for c in lsupp) == 2 * kl + 1)
            model.Minimize(sum(x))
            solver = cp_model.CpSolver()
            solver.parameters.max_time_in_seconds = time_limit
            solver.parameters.num_search_workers = 8
            st = solver.Solve(model)
            if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                chosen = [int(idx_sub[i]) for i in range(len(idx_sub)) if solver.Value(x[i]) == 1]
                rs_list = [meta[oid] for oid in chosen]
                print(f"    -> CP-SAT ({'OPT' if st==cp_model.OPTIMAL else 'FEAS'}): min_depth = {len(chosen)} (each qubit in {len(chosen)} CCZs!) | (r, s) = {rs_list}", flush=True)
                # Verify quadratic & linear conditions directly!
                triples = np.vstack([orbits[oid] for oid in chosen])
                I, J, LL = triples[:, 0], triples[:, 1], triples[:, 2]
                def eval_P(vec):
                    return int(((vec[I] & vec[J] & vec[LL]).sum()) & 1)
                quad_viol = 0
                for s_row in G_X:
                    ps = eval_P(s_row)
                    for u_row in ker_Z:
                        if (eval_P(s_row ^ u_row) ^ ps ^ eval_P(u_row)) != 0:
                            quad_viol += 1
                lin_viol = sum(eval_P(s_row) for s_row in G_X)
                print(f"    -> ZERO-CLIFFORD CHECK (no CZ, no Z): quad_violations={quad_viol}, lin_violations={lin_viol}!!", flush=True)
                # Express (r, s) as integer combinations of s_vec = (s0, s1, s2) mod m!
                s0v, s1v, s2v = s_vec[0], s_vec[1], s_vec[2]
                for (rv, sv) in rs_list:
                    # Find shortest (a,b,c) with a*s0 + b*s1 + c*s2 == rv mod m
                    def rep(val):
                        best = None
                        for a in range(-3, 4):
                            for b in range(-3, 4):
                                for c in range(-3, 4):
                                    if (a*s0v + b*s1v + c*s2v - val) % m == 0:
                                        w = abs(a)+abs(b)+abs(c)
                                        if best is None or w < best[0]:
                                            best = (w, (a, b, c))
                        return best[1] if best else None
                    print(f"       orbit (r={rv:2d}, s={sv:2d}) [diam={orb_diam[chosen[rs_list.index((rv,sv))]]}]: r={rep(rv)}, s={rep(sv)}", flush=True)
            break


if __name__ == "__main__":
    inspect_t3_solution(12, (1, 3, 5), time_limit=15.0)
    inspect_t3_solution(27, (1, 4, 10), time_limit=15.0)
    inspect_t3_solution(38, (1, 7, 11), time_limit=10.0)
    inspect_t3_solution(23, (1, 6, 8, 10), time_limit=10.0)
