"""
Step 6: Find MAXIMUM-DIMENSION 8-divisible cyclic codes at m=11 (N=2048) with:
  (a) {1..14} subset S (GUARANTEED extended BCH dual distance >= 16!)
  (b) {1..12} subset S (GUARANTEED extended BCH dual distance >= 14!)
  (c) {1..10} subset S (GUARANTEED extended BCH dual distance >= 12!)
  (d) Unconstrained (starting from K=254 found in step3a, pushing higher!)
And immediately test puncturing the winning code(s) at H_23 cosets with EXACT wt<=5 + Stern ISD!
"""
import numpy as np
import math
import time
from ortools.sat.python import cp_model

def cyc_cosets(m):
    mod = (1 << m) - 1
    seen = set(); cosets = []
    for a in range(1, mod):
        if a in seen: continue
        orb = []; cur = a
        while cur not in seen:
            seen.add(cur); orb.append(cur); cur = (cur * 2) % mod
        cosets.append(tuple(sorted(orb)))
    return cosets

m = 11
mod = (1 << m) - 1  # 2047
cosets = cyc_cosets(m)
nc = len(cosets)
elem_to_c = {a: i for i, c in enumerate(cosets) for a in c}

forb1, forb2, forb3 = set(), set(), set()
for i, ci in enumerate(cosets):
    a0 = ci[0]
    j = elem_to_c[(mod - a0) % mod]
    if i == j: forb1.add(i)
    else: forb2.add((min(i, j), max(i, j)))
    for b in range(1, mod):
        c = (mod - a0 - b) % mod
        if c == 0: continue
        t = tuple(sorted((i, elem_to_c[b], elem_to_c[c])))
        if t[0] == t[2]: forb1.add(t[0])
        elif t[0] == t[1]: forb2.add((t[0], t[2]))
        elif t[1] == t[2]: forb2.add((t[0], t[1]))
        else: forb3.add(t)

print(f"m=11: nc={nc}, forb1={len(forb1)}, forb2={len(forb2)}, forb3={len(forb3)}", flush=True)

def solve_m11(req_upto, tl=20.0):
    req = set(elem_to_c[a] for a in range(1, req_upto + 1)) if req_upto > 0 else set()
    model = cp_model.CpModel()
    x = [model.NewBoolVar(f"c{i}") for i in range(nc)]
    for i in req: model.Add(x[i] == 1)
    for i in forb1: model.Add(x[i] == 0)
    for i, j in forb2:
        if i not in forb1 and j not in forb1: model.Add(x[i] + x[j] <= 1)
    for i, j, k in forb3:
        if i not in forb1 and j not in forb1 and k not in forb1: model.Add(x[i] + x[j] + x[k] <= 2)
    # Warm-start hint: RM(3, 11) + exp39 (K=243)!
    rm3_plus = set(i for i, c in enumerate(cosets) if bin(c[0]).count("1") <= 3) | {elem_to_c[39]}
    for i in range(nc):
        model.AddHint(x[i], 1 if i in rm3_plus else 0)
    model.Maximize(sum(len(cosets[i]) * x[i] for i in range(nc)))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = tl
    solver.parameters.num_search_workers = 10
    status = solver.Solve(model)
    K = 1 + int(solver.ObjectiveValue())
    B = 1 + int(solver.BestObjectiveBound())
    chosen = [i for i in range(nc) if solver.Value(x[i])]
    S = set(a for i in chosen for a in cosets[i])
    run = 1
    while run in S: run += 1
    wt_hist = {}
    for i in chosen:
        w = bin(cosets[i][0]).count("1")
        wt_hist[w] = wt_hist.get(w, 0) + 1
    print(f"  req {{1..{req_upto:2d}}} (ext BCH>={req_upto+2:2d}): {solver.StatusName(status):8s} | K={K:3d} (bound={B:3d}) | actual ext-BCH>={run+1:2d} | wt_hist={wt_hist}", flush=True)
    return K, [cosets[i][0] for i in chosen]

results = {}
for req_upto, tl in [(14, 25.0), (12, 20.0), (10, 20.0), (0, 20.0)]:
    K, reps = solve_m11(req_upto, tl=tl)
    results[req_upto] = (K, reps)
    print(f"    reps = {reps}", flush=True)
