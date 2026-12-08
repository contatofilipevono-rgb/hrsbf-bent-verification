"""Generic CP-SAT maximum-independent-set over a forbidden 3-uniform hypergraph of candidate logical rows.

Given fixed stabilizer rows S (r x n) and candidate logical vectors V (N x n) over F_8 (Gamma = 1),
we select a subset L of V maximizing |L| such that [L; S] is twisted 3-orthogonal (U_7) with every
logical having tau = 1 (odd weight) and stabilizers even-weight.
"""
import numpy as np
from ortools.sat.python import cp_model
from gf import F8, F4, twisted_triples


def forbidden_structure(F, S, V, Gamma=None):
    S = np.asarray(S, dtype=np.uint8).reshape(-1, np.asarray(V).shape[1])
    V = np.asarray(V, dtype=np.uint8)
    r, n = S.shape
    N = V.shape[0]
    if Gamma is None:
        Gamma = np.ones(n, dtype=np.uint8)
    Gamma = np.asarray(Gamma, dtype=np.uint8)
    if F.q == 4:
        G = np.vstack([S, V])
        T = twisted_triples(F, G, Gamma)
        Tss = T[:r, :r]
        stab_ok = not Tss.any()
        single_ok = np.zeros(N, dtype=bool)
        for A in range(N):
            a = r + A
            single_ok[A] = (T[a, a] != 0) and (not T[a, :r].any()) and (not T[:r, a].any())
        pairs = set()
        for A in range(N):
            for B in range(A + 1, N):
                a, b = r + A, r + B
                if T[a, b] or T[b, a]:
                    pairs.add((A, B))
        return stab_ok, single_ok, pairs, []

    # Fast F_8 path: check S first, then filter single_ok in O(N * r^2 * n) BEFORE building full 3-tensor!
    Tss = twisted_triples(F, S, Gamma)
    if Tss.any():
        return False, np.zeros(N, dtype=bool), set(), []

    # Check single_ok for all N candidates vectorized
    S4 = F.pw(S, 4)
    S2 = F.pw(S, 2)
    V4 = F.pw(V, 4)
    V2 = F.pw(V, 2)
    V6 = F.pw(V, 6)
    V5 = F.pw(V, 5)
    V3 = F.pw(V, 3)
    V7 = F.pw(V, 7)

    # tau_A = sum Gamma V^7 != 0
    tau = F.xsum(F.mul[V7, Gamma[None, :]], axis=1)
    single_ok = (tau != 0)

    # Check S-S-V, S-V-S, V-S-S (linear in V/V2/V4)
    for a in range(r):
        s4g = F.vmul(S4[a], Gamma)
        s2g = F.vmul(S2[a], Gamma)
        s1g = F.vmul(S[a], Gamma)
        for b in range(r):
            h_ssv = F.vmul(s4g, S2[b])
            h_svs = F.vmul(s4g, S[b])
            h_vss = F.vmul(s2g, S[b])
            single_ok &= (F.xsum(F.mul[V, h_ssv[None, :]], axis=1) == 0)
            single_ok &= (F.xsum(F.mul[V2, h_svs[None, :]], axis=1) == 0)
            single_ok &= (F.xsum(F.mul[V4, h_vss[None, :]], axis=1) == 0)
        # Check S-V-V, V-S-V, V-V-S
        single_ok &= (F.xsum(F.mul[V6, s1g[None, :]], axis=1) == 0)
        single_ok &= (F.xsum(F.mul[V5, s2g[None, :]], axis=1) == 0)
        single_ok &= (F.xsum(F.mul[V3, s4g[None, :]], axis=1) == 0)

    idx = [A for A in range(N) if single_ok[A]]
    M_ok = len(idx)
    if M_ok == 0:
        return True, single_ok, set(), []

    # Now compute twisted_triples ONLY on S + V[idx] (size r + M_ok, much smaller!)
    G_sub = np.vstack([S, V[idx]])
    T = twisted_triples(F, G_sub, Gamma)

    pairs = set()
    triples = []
    for i in range(M_ok):
        A = idx[i]
        a = r + i
        for j in range(i + 1, M_ok):
            B = idx[j]
            b = r + j
            bad = (T[a, a, b] or T[a, b, b] or T[a, b, a] or T[b, a, b] or T[b, a, a] or T[b, b, a]
                   or T[a, b, :r].any() or T[b, a, :r].any() or T[a, :r, b].any() or T[b, :r, a].any()
                   or T[:r, a, b].any() or T[:r, b, a].any())
            if bad:
                pairs.add((A, B))
    for i in range(M_ok):
        A = idx[i]
        a = r + i
        for j in range(i + 1, M_ok):
            B = idx[j]
            if (A, B) in pairs:
                continue
            b = r + j
            for l in range(j + 1, M_ok):
                C = idx[l]
                if (A, C) in pairs or (B, C) in pairs:
                    continue
                c = r + l
                if T[a, b, c] or T[a, c, b] or T[b, a, c] or T[b, c, a] or T[c, a, b] or T[c, b, a]:
                    triples.append((A, B, C))
    return True, single_ok, pairs, triples


def solve_mis(N, single_ok, pairs, triples, time_limit=60.0, workers=8, extra_cuts=(), hint=None,
              min_k=None, verbose=False):
    m = cp_model.CpModel()
    x = [m.NewBoolVar(f"x{i}") for i in range(N)]
    for i in range(N):
        if not single_ok[i]:
            m.Add(x[i] == 0)
    for (a, b) in pairs:
        m.AddBoolOr([x[a].Not(), x[b].Not()])
    for (a, b, c) in triples:
        m.AddBoolOr([x[a].Not(), x[b].Not(), x[c].Not()])
    for cut in extra_cuts:
        m.AddBoolOr([x[i].Not() for i in cut])
    if min_k is not None:
        m.Add(sum(x) >= min_k)
    if hint is not None:
        for i in range(N):
            m.AddHint(x[i], 1 if i in hint else 0)
    m.Maximize(sum(x))
    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds = time_limit
    s.parameters.num_workers = workers
    st = s.Solve(m)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None, st == cp_model.OPTIMAL, 0
    sel = [i for i in range(N) if s.Value(x[i])]
    return sel, st == cp_model.OPTIMAL, s.BestObjectiveBound()


def mis_with_rank(F, S, V, time_limit=60.0, workers=8, max_rounds=50, verbose=True, Gamma=None):
    """Solve MIS, then enforce linear independence of [L;S] via lazy no-good cuts."""
    stab_ok, single_ok, pairs, triples = forbidden_structure(F, S, V, Gamma)
    if not stab_ok:
        return None, "stabilizers not twisted-orthogonal"
    if verbose:
        print(f"  candidates={len(V)} single_ok={int(single_ok.sum())} pairs={len(pairs)} triples={len(triples)}")
    cuts = []
    S = np.asarray(S, dtype=np.uint8).reshape(-1, np.asarray(V).shape[1])
    for rnd in range(max_rounds):
        sel, opt, bound = solve_mis(len(V), single_ok, pairs, triples, time_limit, workers, cuts)
        if sel is None:
            return None, "infeasible"
        G = np.vstack([np.asarray(V)[sel], S])
        rk = F.rank(G)
        if rk == G.shape[0]:
            return sel, dict(optimal=opt, bound=bound, k=len(sel))
        # find a minimal dependent subset among selected logicals (greedy)
        R = S.copy()
        base = F.rank(R) if len(R) else 0
        chosen = []
        for i in sel:
            T = np.vstack([R, np.asarray(V)[[i]]]) if len(R) else np.asarray(V)[[i]]
            if F.rank(T) == T.shape[0]:
                R = T
                chosen.append(i)
            else:
                cuts.append(chosen + [i])
                break
        if verbose:
            print(f"  rank cut {rnd}: k={len(sel)} rank deficit")
    return None, "too many rank rounds"
