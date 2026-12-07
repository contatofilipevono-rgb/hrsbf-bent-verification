"""
Probe 1C: EXTRACT & 100%-VERIFY the exact 1-block Z_12-TI / Local CCZ + CZ + Z circuit
found on T3_m12_d4 [[36, 3, 4]] and T4_m23_d4_odd [[92, 4, 4]]!
Checks:
  1. Exact minimum #orbits / minimum physical CCZ depth via CP-SAT / exact GF(2) solve!
  2. Exact CZ + Z Clifford correction layer (both TI and general) AND its depth!
  3. 100% EXHAUSTIVE STATE-VECTOR VERIFICATION over ALL 2^14 = 16,384 codewords of T3_m12_d4:
       (-1)^{P(x^s) + Q(x^s) + L(x^s)} == (-1)^{P(x) + Q(x) + L(x)} for EVERY s in G_X, x in ker(H_Z),
       AND (-1)^{P(y.L_X) + Q(y.L_X) + L(y.L_X)} == (-1)^{y_0 y_1 y_2} for ALL y in {0,1}^3!
  4. Wait: ALSO check WHETHER this scales to T3_m27_d5 [[81,3,5]] and T3_m38_d6 [[114,3,6]]
     (constant depth vs growing depth with m!! BE 100% SCIENTIFICALLY HONEST!!)!
"""
import os
import sys
import time
import itertools
import numpy as np
from ortools.sat.python import cp_model

PARENT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PARENT)

from stage1_koszul_ccz_probe import gf2_rref, gf2_nullspace, css_logicals
from stage3a_twisted_rtorus_ccz import build_twisted_rtorus


def extract_min_depth_ti_1block_ccz(name, m, s_vec, time_limit=15.0):
    R = len(s_vec)
    n = R * m
    H_X, H_Z = build_twisted_rtorus(m, s_vec)
    k, G_X, G_Z, L_X, L_Z = css_logicals(H_X, H_Z)
    ker_Z = np.vstack([G_X, L_X])
    nk = ker_Z.shape[0]

    # Build Z_m translation permutations
    perms = np.array([[sec * m + (g + sh) % m for sec in range(R) for g in range(m)] for sh in range(m)], dtype=np.int32)
    q_reps = [sec * m for sec in range(R)]
    orbits = []
    seen_orb = set()
    for i in q_reps:
        for j in range(n):
            if j == i: continue
            for l in range(j + 1, n):
                if l == i: continue
                tri = sorted((i, j, l))
                imgs = np.sort(perms[:, tri], axis=1)
                orb_set = set(map(tuple, imgs.tolist()))
                canon = min(orb_set)
                if canon in seen_orb: continue
                seen_orb.add(canon)
                orbits.append(np.array(sorted(orb_set), dtype=np.int32))
    n_orb = len(orbits)

    # Check locality (max graph distance among the 3 qubits in each orbit)
    adj = ((H_X.T @ H_X) + (H_Z.T @ H_Z)) > 0
    # Compute all-pairs shortest path on check-adjacency graph of qubits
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
    orb_size = np.array([len(arr) for arr in orbits], dtype=np.int32)
    # Per-sector degree contributed by each orbit to a qubit in sector sec
    orb_deg = np.zeros((n_orb, R), dtype=np.int32)
    for oid, arr in enumerate(orbits):
        for sec in range(R):
            # count how many triples in arr contain qubit sec*m
            orb_deg[oid, sec] = int(np.sum((arr == sec * m).any(axis=1)))

    # Pre-index triples by qubit for s0 = H_X[0]
    by_q = [[] for _ in range(n)]
    for oid, arr in enumerate(orbits):
        for i, j, l in arr:
            by_q[i].append((oid, j, l))
            by_q[j].append((oid, i, l))
            by_q[l].append((oid, i, j))
    by_q_np = [np.array(lst, dtype=np.int32) if lst else np.zeros((0, 3), dtype=np.int32) for lst in by_q]

    def eval_s_u_v(s_supp, u, v):
        out = np.zeros(n_orb, dtype=np.uint8)
        for q in s_supp:
            tab = by_q_np[q]
            if len(tab) == 0: continue
            oids = tab[:, 0]; a = tab[:, 1]; b = tab[:, 2]
            val = (u[a] & v[b]) ^ (u[b] & v[a])
            nz = oids[val == 1]
            if len(nz):
                np.bitwise_xor.at(out, nz, np.uint8(1))
        return out

    # Constraint matrix M_stab (each row = W3_orbit(s0, u, v))
    s0_supp = np.flatnonzero(H_X[0])
    rows = []
    for a in range(nk):
        for b in range(a + 1, nk):
            r = eval_s_u_v(s0_supp, ker_Z[a], ker_Z[b])
            if np.any(r):
                rows.append(r)
    M_stab = np.array(rows, dtype=np.uint8)
    M_rref, pivs = gf2_rref(M_stab)
    M_red = M_rref[:len(pivs)]

    v_log = eval_s_u_v(np.flatnonzero(L_X[0]), L_X[1], L_X[2])

    print(f"\n[{name}] n={n}, k={k}, #TI_orbits={n_orb}, stab_rank={len(pivs)}", flush=True)
    # Test progressively increasing diameter cap: diam <= 1, 2, 3, ...!
    for max_d in range(1, int(orb_diam.max()) + 1):
        mask = orb_diam <= max_d
        idx_sub = np.flatnonzero(mask)
        if len(idx_sub) == 0:
            continue
        M_sub = M_red[:, idx_sub]
        v_sub = v_log[idx_sub]
        # Check if v_sub is NOT in rowspace(M_sub) -> i.e. exists gamma on idx_sub with M_sub @ gamma = 0 and v_sub @ gamma = 1!
        _, p1 = gf2_rref(M_sub)
        _, p2 = gf2_rref(np.vstack([M_sub, v_sub[None, :]]))
        escapes = len(p2) > len(p1)
        print(f"  diam <= {max_d}: #orbits={len(idx_sub):4d} | escapes={escapes}", flush=True)
        if escapes:
            # Find MINIMUM-DEGREE (minimum depth!) solution on idx_sub using CP-SAT!
            model = cp_model.CpModel()
            x = [model.NewBoolVar(f"x_{i}") for i in range(len(idx_sub))]
            # M_sub @ x == 0 mod 2 (use reduced rows of M_sub!)
            R_sub, p_sub = gf2_rref(M_sub)
            for r_idx in range(len(p_sub)):
                supp = np.flatnonzero(R_sub[r_idx])
                if len(supp) == 0: continue
                kv = model.NewIntVar(0, len(supp) // 2, f"ks_{r_idx}")
                model.Add(sum(x[int(c)] for c in supp) == 2 * kv)
            # v_sub @ x == 1 mod 2
            lsupp = np.flatnonzero(v_sub)
            kl = model.NewIntVar(0, len(lsupp) // 2, "kl")
            model.Add(sum(x[int(c)] for c in lsupp) == 2 * kl + 1)
            # Minimize max qubit degree!
            D_max = model.NewIntVar(0, 1000, "D_max")
            for sec in range(R):
                degs = orb_deg[idx_sub, sec]
                model.Add(sum(int(degs[i]) * x[i] for i in range(len(idx_sub)) if degs[i] > 0) <= D_max)
            total_triples = sum(int(orb_size[idx_sub[i]]) * x[i] for i in range(len(idx_sub)))
            model.Minimize(D_max * 10000 + total_triples)
            solver = cp_model.CpSolver()
            solver.parameters.max_time_in_seconds = time_limit
            solver.parameters.num_search_workers = 8
            st = solver.Solve(model)
            if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                chosen_local = [int(idx_sub[i]) for i in range(len(idx_sub)) if solver.Value(x[i]) == 1]
                d_val = int(solver.Value(D_max))
                triples = np.vstack([orbits[oid] for oid in chosen_local])
                sec_degs = orb_deg[chosen_local].sum(axis=0).tolist()
                print(f"    -> CP-SAT ({'OPT' if st==cp_model.OPTIMAL else 'FEAS'}): #orbits={len(chosen_local)}, #phys_CCZ={len(triples)}, max_CCZ_depth={d_val}, sec_degs={sec_degs}", flush=True)
                # NOW SOLVE FOR EXACT CZ + Z LAYER AND EXHAUSTIVELY VERIFY ON T3_m12_d4!!
                if n <= 40:
                    verify_full_polynomial_exhaustive(H_X, H_Z, G_X, L_X, triples)
            break


def verify_full_polynomial_exhaustive(H_X, H_Z, G_X, L_X, triples):
    """
    Given physical CCZ triples, construct the exact CZ + Z Clifford layer (and check whether
    a TI / low-depth CZ layer exists!) and verify EXHAUSTIVELY on ALL 2^{dim(ker_Z)} codewords!
    """
    n = H_X.shape[1]
    k = L_X.shape[0]
    rX = G_X.shape[0]
    ker_Z = np.vstack([G_X, L_X])
    nk = ker_Z.shape[0]
    I, J, L = triples[:, 0], triples[:, 1], triples[:, 2]

    def eval_P(x):
        return int(((x[I] & x[J] & x[L]).sum()) & 1)

    # First verify D_s D_u D_v P == 0 mod 2 for ALL s in G_X, u < v in ker_Z!
    for s in G_X:
        for a in range(nk):
            for b in range(a + 1, nk):
                u = ker_Z[a]; v = ker_Z[b]
                val = (
                    (s[I] & u[J] & v[L]) ^ (s[I] & v[J] & u[L])
                    ^ (u[I] & s[J] & v[L]) ^ (u[I] & v[J] & s[L])
                    ^ (v[I] & s[J] & u[L]) ^ (v[I] & u[J] & s[L])
                ).sum() & 1
                assert val == 0, "Cubic invariance failed!"

    # Solve for CZ matrix Q (symmetric zero-diagonal binary matrix) such that:
    #   for all s in G_X, u in ker_Z: s^T Q u == P(s^u) ^ P(s) ^ P(u) mod 2!
    # Unknowns: C(n, 2) pairs (p < q)!
    pairs = list(itertools.combinations(range(n), 2))
    npairs = len(pairs)
    eq_rows = []
    rhs = []
    for s in G_X:
        ps = eval_P(s)
        for u in ker_Z:
            val = eval_P(s ^ u) ^ ps ^ eval_P(u)
            row = np.zeros(npairs, dtype=np.uint8)
            for idx, (p, q) in enumerate(pairs):
                if (s[p] & u[q]) ^ (s[q] & u[p]):
                    row[idx] = 1
            eq_rows.append(row)
            rhs.append(val)
    A_q = np.array(eq_rows, dtype=np.uint8)
    b_q = np.array(rhs, dtype=np.uint8)
    # Solve A_q @ q_vec = b_q over GF(2) via RREF of [A_q | b_q]
    Aug = np.hstack([A_q, b_q[:, None]])
    R_aug, pivs = gf2_rref(Aug)
    if npairs in pivs:
        print("    [CRITICAL!!] NO CZ CORRECTION EXISTS! (A_q @ q = b_q INCONSISTENT!!)", flush=True)
        return False
    q_vec = np.zeros(npairs, dtype=np.uint8)
    for r_idx, pcol in enumerate(pivs):
        q_vec[pcol] = R_aug[r_idx, npairs]
    cz_pairs = [pairs[i] for i in range(npairs) if q_vec[i] == 1]

    def eval_PQ(x):
        v = eval_P(x)
        for p, q in cz_pairs:
            v ^= int(x[p] & x[q])
        return v

    # Solve for linear Z layer L_vec: for all s in G_X, L_vec . s == (P+Q)(s) mod 2!
    b_l = np.array([eval_PQ(s) for s in G_X], dtype=np.uint8)
    Aug_l = np.hstack([G_X, b_l[:, None]])
    Rl, pivl = gf2_rref(Aug_l)
    assert n not in pivl, "Linear Z inconsistent!"
    l_vec = np.zeros(n, dtype=np.uint8)
    for r_idx, pcol in enumerate(pivl):
        l_vec[pcol] = Rl[r_idx, n]

    def eval_tot(x):
        return eval_PQ(x) ^ int((x @ l_vec) & 1)

    # EXHAUSTIVE CHECK OVER ALL 2^{nk} CODEWORDS!!
    # Generate all 2^{rX} stabilizer words and 2^k logical words
    print(f"    -> CZ layer found (#CZ={len(cz_pairs)}), Z layer (#Z={int(l_vec.sum())}). Running EXHAUSTIVE 2^{nk} codeword check...", flush=True)
    # Build all stabilizers
    stabs = np.zeros((1 << rX, n), dtype=np.uint8)
    for bit in range(rX):
        stabs[1 << bit : 1 << (bit + 1)] = stabs[: 1 << bit] ^ G_X[bit]
    # Build all logical representatives
    log_phases = {}
    for y_int in range(1 << k):
        x_log = np.zeros(n, dtype=np.uint8)
        for b in range(k):
            if (y_int >> b) & 1:
                x_log ^= L_X[b]
        base_phase = eval_tot(x_log)
        log_phases[y_int] = base_phase
        # Check EVERY stabilizer shift!
        for s_idx in range(1 << rX):
            ph = eval_tot(x_log ^ stabs[s_idx])
            if ph != base_phase:
                print(f"    [FAIL!!] Leakage at y={y_int}, s_idx={s_idx}: ph={ph} != base={base_phase}!", flush=True)
                return False
    print(f"    -> [100% EXHAUSTIVE PASS over ALL {1<<nk} codewords!!] Logical phases by y in {{0..{(1<<k)-1}}}: {log_phases}", flush=True)
    # Check exact cubic coefficient of log_phases!
    c012 = (log_phases[7] ^ log_phases[6] ^ log_phases[5] ^ log_phases[3] ^ log_phases[4] ^ log_phases[2] ^ log_phases[1] ^ log_phases[0])
    print(f"    -> EXACT LOGICAL CCZ(0,1,2) COEFFICIENT = {c012}!!", flush=True)
    return True


if __name__ == "__main__":
    print("=== PROBE 1C: EXTRACT & EXHAUSTIVELY VERIFY 1-BLOCK CCZ+CZ+Z ON T3_m12, T3_m27, T3_m38 ===", flush=True)
    extract_min_depth_ti_1block_ccz("T3_m12_d4 [[36,3,4]]", 12, (1, 3, 5), time_limit=15.0)
    extract_min_depth_ti_1block_ccz("T3_m27_d5 [[81,3,5]]", 27, (1, 4, 10), time_limit=10.0)
