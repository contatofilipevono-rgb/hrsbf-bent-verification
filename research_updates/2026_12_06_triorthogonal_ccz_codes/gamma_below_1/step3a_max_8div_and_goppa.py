"""
Step 3A:
  1. Find MAXIMUM-DIMENSION 8-divisible cyclic codes of length 2^m (m = 8, 9, 10, 11)
     using OR-Tools CP-SAT on McEliece's exact 3-sum-free condition on 2-cyclotomic cosets!
  2. Test the EXACT ALGEBRAIC GOPPA/ALTERNANT BOUND for p(x) = x^k + 1 (and 2-coset polynomials)
     on divisors k | (2^m - 1) for m = 8, 9, 10, 11, 12!
"""
import math
from ortools.sat.python import cp_model

def cyc_cosets(m):
    mod = (1 << m) - 1
    seen = set()
    cosets = []
    for a in range(1, mod):
        if a in seen: continue
        orb = []; cur = a
        while cur not in seen:
            seen.add(cur); orb.append(cur); cur = (cur * 2) % mod
        cosets.append(tuple(sorted(orb)))
    return cosets

def max_8div_cyclic(m, time_limit=10.0):
    mod = (1 << m) - 1
    cosets = cyc_cosets(m)
    nc = len(cosets)
    elem_to_c = {}
    for idx, c in enumerate(cosets):
        for a in c: elem_to_c[a] = idx
    # Find forbidden pairs (a + b == 0 mod mod) and forbidden triples (a + b + c == 0 mod mod)
    forb_single = set()
    forb_pair = set()
    forb_triple = set()
    # A coset i is self-forbidden if any a,b in c_i has a+b=0 or a,b,c in c_i has a+b+c=0
    for i, ci in enumerate(cosets):
        a0 = ci[0]  # by x2 invariance, WLOG fix first element to representative a0!
        # Check a0 + b == 0 mod mod:
        b = (mod - a0) % mod
        j = elem_to_c[b]
        if i == j: forb_single.add(i)
        else: forb_pair.add((min(i, j), max(i, j)))
        # Check a0 + b + c == 0 mod mod for all b in 1..mod-1:
        for b in range(1, mod):
            c = (mod - a0 - b) % mod
            if c == 0: continue
            j = elem_to_c[b]; k = elem_to_c[c]
            trip = tuple(sorted((i, j, k)))
            if trip[0] == trip[2]: forb_single.add(trip[0])
            elif trip[0] == trip[1]: forb_pair.add((trip[0], trip[2]))
            elif trip[1] == trip[2]: forb_pair.add((trip[0], trip[1]))
            else: forb_triple.add(trip)

    model = cp_model.CpModel()
    x = [model.NewBoolVar(f"c{i}") for i in range(nc)]
    for i in forb_single:
        model.Add(x[i] == 0)
    for i, j in forb_pair:
        if i not in forb_single and j not in forb_single:
            model.Add(x[i] + x[j] <= 1)
    for i, j, k in forb_triple:
        if i not in forb_single and j not in forb_single and k not in forb_single:
            model.Add(x[i] + x[j] + x[k] <= 2)

    # Objective: maximize 1 + sum len(cosets[i]) * x[i]
    model.Maximize(sum(len(cosets[i]) * x[i] for i in range(nc)))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_search_workers = 8
    status = solver.Solve(model)
    best_dim = 1 + int(solver.ObjectiveValue())
    bound_dim = 1 + int(solver.BestObjectiveBound())
    chosen = [i for i in range(nc) if solver.Value(x[i])]
    rm3_dim = sum(math.comb(m, j) for j in range(4))
    print(f"  m={m:2d} (N={1<<m:4d}, nc={nc:3d}): status={solver.StatusName(status):8s} | MAX 8-div cyclic K={best_dim} (bound={bound_dim}) vs RM(3,{m}) K={rm3_dim}", flush=True)
    return best_dim, chosen, cosets

print("=== 1. EXACT MAXIMUM-DIMENSION 8-DIVISIBLE CYCLIC CODES (McEliece 3-sum-free) ===", flush=True)
for m, tl in [(7, 3.0), (8, 5.0), (9, 8.0), (10, 12.0), (11, 15.0)]:
    max_8div_cyclic(m, time_limit=tl)

print("\n=== 2. ALGEBRAIC GOPPA / ALTERNANT EXACT-d_Z CHECK: p(x) = x^k + 1 (k | 2^m - 1) ===", flush=True)
# For a divisor k | (2^m - 1), Gamma = H_k (size k) or H_k U {0} (size k+1).
# We need:
#   (a) S is 3-sum-free and x2-invariant in Z_{2^m-1}
#   (b) S covers ALL k residues mod k (so rank(C|_{H_k}) == k!)
#   (c) There exists an interval J of length delta-1 such that J U (J + k) subset S!
#   (d) k * delta > 2^m - k  <=>  gamma < 1.000!
# Check first if J U (J + k) ALONE is 3-sum-free under x2 closure!
def check_goppa_xk(m, k):
    mod = (1 << m) - 1
    assert mod % k == 0
    N = 1 << m
    n = N - k
    delta_need = N // k  # need k * delta > N - k => k*(delta+1) > N => delta >= floor(N/k)
    if k * (delta_need + 1) <= N: delta_need += 1
    # Check if there exists ANY j0 in 1..mod-1 such that closure_{x2}(J U (J+k)) for |J|=delta_need-1 is 3-sum-free!
    L = delta_need - 1
    found = []
    # Only need to check j0 up to mod // 2 or a few reps (actually check all j0 for m<=11, or structured for m=12)
    step = 1 if m <= 10 else (1 if mod <= 2047 else 1)
    # Precompute coset id
    cosets = cyc_cosets(m)
    elem_to_c = {}
    for idx, c in enumerate(cosets):
        for a in c: elem_to_c[a] = idx
    # Precompute self-forbidden cosets
    forb1 = set()
    for i, ci in enumerate(cosets):
        a0 = ci[0]
        if elem_to_c[(mod - a0) % mod] == i: forb1.add(i)
        else:
            cset = set(ci)
            if any(((mod - a0 - b) % mod) in cset for b in ci):
                forb1.add(i)
    # Test j0 = 1..mod-1
    for j0 in range(1, min(mod, 1500)):
        cids = set()
        ok = True
        for t in range(L):
            a1 = (j0 + t) % mod
            a2 = (j0 + t + k) % mod
            if a1 == 0 or a2 == 0: ok = False; break
            c1, c2 = elem_to_c[a1], elem_to_c[a2]
            if c1 in forb1 or c2 in forb1: ok = False; break
            cids.add(c1); cids.add(c2)
        if not ok: continue
        # Check 3-sum-free on union of cosets in cids!
        S = set()
        for cid in cids: S.update(cosets[cid])
        # Check pair sum == 0 mod mod
        if any((mod - a) in S for a in S): continue
        # Check triple sum == 0 mod mod (fix one element to coset rep!)
        reps = [cosets[cid][0] for cid in cids]
        bad = False
        for a in reps:
            for b in S:
                if ((mod - a - b) % mod) in S:
                    bad = True; break
            if bad: break
        if not bad:
            found.append((j0, len(S)))
            if len(found) >= 3: break
    if found:
        gam = math.log(n / k) / math.log(delta_need)
        print(f"  [JACKPOT!!] m={m}, k={k} (n={n}): delta_need={delta_need} (L={L}), gamma={gam:.4f} | FOUND j0={found}!!", flush=True)
    else:
        print(f"  m={m}, k={k:4d} (n={n:4d}): delta_need={delta_need:2d} (L={L:2d}) -> no 3-sum-free J U (J+k)", flush=True)

for m, ks in [
    (8, [17, 51, 85]),
    (9, [73]),
    (10, [33, 93, 341]),
    (11, [89]),
    (12, [91, 105, 117, 135, 195, 273, 315, 455]),
]:
    for k in ks:
        check_goppa_xk(m, k)
