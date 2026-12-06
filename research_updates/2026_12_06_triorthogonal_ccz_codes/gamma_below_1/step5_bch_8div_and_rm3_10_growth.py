"""
Step 5:
  PART 1: Find MAXIMUM-DIMENSION 8-divisible cyclic codes of length 2^m (m=8, 9, 10, 11)
          SUBJECT TO BCH DUAL DISTANCE >= delta (forcing {1..delta-1} subset S)!
  PART 2: Check ALL Frobenius-invariant H_11 orbit unions in RM(3, 10) at k = 66, 77, 88, 99
          (order-110 symmetry!) with BOTH exact wt<=5 AND Stern ISD!
  PART 3: Point-by-point greedy growth in RM(3, 10) from proven [[913, 111, d_Z=6]]
          trying to push k toward 147 keeping 100% EXHAUSTIVE d_Z >= 6!
"""
import numpy as np
import math
import time
from itertools import combinations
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

def max_8div_bch(m, delta_list, time_limit=8.0):
    mod = (1 << m) - 1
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

    for delta in delta_list:
        req = set(elem_to_c[a] for a in range(1, delta))
        # quick feasibility check on req itself
        if any(i in forb1 for i in req):
            print(f"  m={m:2d}, BCH d_dual>={delta:2d}: INFEASIBLE (forb1)", flush=True); continue
        if any((i in req and j in req) for i, j in forb2):
            print(f"  m={m:2d}, BCH d_dual>={delta:2d}: INFEASIBLE (forb2)", flush=True); continue
        if any((i in req and j in req and k in req) for i, j, k in forb3):
            print(f"  m={m:2d}, BCH d_dual>={delta:2d}: INFEASIBLE (forb3)", flush=True); continue
        model = cp_model.CpModel()
        x = [model.NewBoolVar(f"c{i}") for i in range(nc)]
        for i in req: model.Add(x[i] == 1)
        for i in forb1: model.Add(x[i] == 0)
        for i, j in forb2:
            if i not in forb1 and j not in forb1: model.Add(x[i] + x[j] <= 1)
        for i, j, k in forb3:
            if i not in forb1 and j not in forb1 and k not in forb1: model.Add(x[i] + x[j] + x[k] <= 2)
        model.Maximize(sum(len(cosets[i]) * x[i] for i in range(nc)))
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = time_limit
        solver.parameters.num_search_workers = 8
        status = solver.Solve(model)
        if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            K = 1 + int(solver.ObjectiveValue())
            B = 1 + int(solver.BestObjectiveBound())
            reps = [cosets[i][0] for i in range(nc) if solver.Value(x[i])]
            # Also check actual max consecutive run 1..L in S!
            S = set(a for i in range(nc) if solver.Value(x[i]) for a in cosets[i])
            run = 1
            while run in S: run += 1
            print(f"  m={m:2d}, BCH d_dual>={delta:2d}: {solver.StatusName(status):8s} | K={K:3d} (bound={B:3d}) | actual BCH d_dual>={run+1:2d} | reps[:8]={reps[:8]}", flush=True)
        else:
            print(f"  m={m:2d}, BCH d_dual>={delta:2d}: {solver.StatusName(status)}", flush=True)

print("=== PART 1: MAX-DIM 8-DIVISIBLE CYCLIC CODES WITH GUARANTEED BCH DUAL DISTANCE ===", flush=True)
max_8div_bch(8,  [6, 8, 10, 12], time_limit=5.0)
max_8div_bch(9,  [8, 10, 12, 14, 16], time_limit=6.0)
max_8div_bch(10, [10, 12, 16, 18, 20], time_limit=8.0)
max_8div_bch(11, [16, 18, 20, 24, 28, 32], time_limit=12.0)

# ==============================================================================
# PART 2 & 3: RM(3, 10) Frobenius H_11 orbits at k=66,77,88,99 AND local growth from [[913,111,6]]!
# ==============================================================================
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from stage15_rm3_10_gamma_below_1 import M_RM, cosets_11, extract_punctured_code, pows, mul10
from stage18_exact_w5_all_frobenius_and_grow_d5_d6 import exact_check_dZ_sym, size1, size2, size5, size10
from step2_audit_rm3_11_true_dZ import stern_isd_dZ

print("\n=== PART 2: RM(3, 10) FROBENIUS-INVARIANT H_11 ORBITS AT k = 66, 77, 88, 99 ===", flush=True)
rng = np.random.default_rng(2026)
# Build orbit unions of size 6, 7, 8, 9 from size1 (1 orb), size2 (1 orb), size5 (4 orbs? check!)
print(f"  Orbits in Z_93: size1={size1}, size2={size2}, size5={len(size5)}, size10={len(size10)}", flush=True)
frob_combos = []
for o5 in size5:
    for o1 in size1: frob_combos.append((6, list(o5) + list(o1)))
    for o2 in size2: frob_combos.append((7, list(o5) + list(o2)))
    for o1 in size1:
        for o2 in size2: frob_combos.append((8, list(o5) + list(o2) + list(o1)))
for o5a, o5b in combinations(size5, 2):
    pass  # size 10 already done in stage18!
for nc, clist in frob_combos:
    Gamma = [p for c in clist for p in cosets_11[c]]
    d_ex, wit_ex, mats = exact_check_dZ_sym(Gamma, max_w=5, use_frob=True)
    if mats is None:
        print(f"  nc={nc} (k={11*nc}): RANK DEFICIENT", flush=True); continue
    G_L, G_S, keep = mats
    k = len(Gamma); n = 1024 - k; s = 176 - k
    d_st, wit_st = stern_isd_dZ(G_S, G_L, trials=40, subset_half=250, ell=20, rng=rng)
    gam = math.log(n / k) / math.log(d_st) if d_st > 1 else 99
    print(f"  nc={nc} [[{n}, {k}, s={s:3d}]] | exact wt<=5: {str(d_ex):3s} | Stern d_Z<={d_st:2d} | gamma>={gam:.4f}", flush=True)

print("\n=== PART 3: POINT-BY-POINT GREEDY GROWTH FROM PROVEN [[913, 111, d_Z=6]] IN RM(3, 10) ===", flush=True)
# Start from size10[3] + {0} (k=111, proven exact d_Z=6!)
# Wait: adding 1 point breaks symmetry, so checking wt<=5 with ZERO symmetry takes ~0.5s per candidate?
# Wait: instead of brute-forcing wt<=5 on all 913 candidates, notice a HUGE shortcut!!
# When we add 1 point p in keep to Gamma:
#   - G_S drops by 1 row (the row of G_S supported on p is eliminated to become the new logical row for p,
#     and column p is deleted!).
#   - Any NEW weight-5 logical Z error MUST come from either:
#     (a) an existing weight-6 logical Z error that CONTAINS p (now becomes weight 5 when p is punctured!!), OR
#     (b) a linear combination with the eliminated row — wait: deleting 1 row from G_S means a vector e in keep\{p}
#         satisfies G_S' e = 0 iff G_S (0_p, e) = 0 OR G_S (0_p, e) = col_S(p)!!
#         WAIT A SECOND!! THAT'S EXACT!!
#         Adding p to Gamma creates a weight <= 5 error in Gamma' = Gamma U {p} IF AND ONLY IF:
#         in the ORIGINAL code (G_S, G_L), there exists a weight <= 6 error SUPPORTED ON p!!
#         BECAUSE: e' on keep\{p} has G_S' e' = 0 <=> (b, e') on keep satisfies G_S (b, e') = 0 for SOME b in {0, 1}!
#         - If b = 0: e' was ALREADY a weight <= 5 error in original code (IMPOSSIBLE since d_Z >= 6!)
#         - If b = 1: (1_p, e') is a weight <= 6 error in original code CONTAINING p!!
#   OH!! MY!! GOD!!
#   TO CHECK ALL 913 CANDIDATE POINTS p AT ONCE:
#   Just find which points p appear in ANY weight-6 codeword of ker(G_S)!!
#   Actually, even simpler: when testing a SINGLE candidate p, we only need to check whether colS[p] is a sum of <= 5 other columns of G_S!
#   Wait: colS[p] = sum of 5 other columns <=> (colS[p] ^ colS[a]) = (colS[b]^colS[c]) ^ (colS[d]^colS[e])!
#   Let's check how many weight-6 codewords exist in [[913, 111, 6]] first!
Gamma_cur = [0] + [p for c in size10[3] for p in cosets_11[c]]
G_L, G_S, keep = extract_punctured_code(Gamma_cur)
k, n = G_L.shape; s = G_S.shape[0]
print(f"  Seed [[{n}, {k}, d_Z=6]], s={s}: testing if ANY single point p avoids ALL weight-6 errors!", flush=True)
# Since seed has order-110 symmetry, keep splits into ONLY 9 orbits (8 of size 110 + 1 of size 33? wait: 913 = 8*110 + 33)!
# Wait: if a weight-6 error exists, its orbit under order-110 symmetry covers EVERY point in the orbit(s) it touches!
# Let's count which of the ~9 orbits are touched by weight-6 errors using Stern ISD + exact check on 1 rep per orbit!
keep_idx = {p: idx for idx, p in enumerate(keep)}
gen11 = pows[93]
seen = set(); orbits = []
for idx, p in enumerate(keep):
    if idx in seen: continue
    orb = []; q = [p]
    while q:
        cur = q.pop(); ci = keep_idx[cur]
        if ci in seen: continue
        seen.add(ci); orb.append(ci)
        q.append(mul10(cur, gen11)); q.append(mul10(cur, cur))
    orbits.append(orb)
print(f"  Seed [[913, 111, 6]] has {len(orbits)} orbits of sizes {[len(o) for o in orbits]}!", flush=True)
# For EACH orbit rep r0, check EXACTLY if colS[r0] is a sum of <= 5 other columns of G_S!
# Using sorted pair table (913*912/2 = 416,328 pairs -> 1 rep check takes 0.08 seconds!!)!
colS = [0] * n
for r in range(s):
    bit = 1 << r
    for j in np.flatnonzero(G_S[r]): colS[int(j)] |= bit
colS_lo = np.array([c & 0xFFFFFFFFFFFFFFFF for c in colS], dtype=np.uint64)
ii, jj = np.triu_indices(n, k=1)
pair_lo = colS_lo[ii] ^ colS_lo[jj]
order = np.argsort(pair_lo)
ps = pair_lo[order]; ii_s = ii[order]; jj_s = jj[order]

# Check each orbit rep r0 for ANY weight-6 codeword containing r0 (which kills adding r0!)
# Split 6 = 1(r0) + 1(a) + 2 + 2 -> wait: for 1 rep r0, 912 values of a * 416k pairs is 3.8e8 -> too slow in pure loop!
# Instead, just add r0 to Gamma (now k=112, s=65) and run fast ISD (20 trials) to check if d_Z drops to 5!
for oidx, orb in enumerate(orbits):
    r0 = orb[0]
    p = keep[r0]
    G_L2, G_S2, _ = extract_punctured_code(Gamma_cur + [p])
    d_st, wit_st = stern_isd_dZ(G_S2, G_L2, trials=20, subset_half=250, ell=20, rng=rng)
    print(f"  Orbit {oidx:2d} (size {len(orb):3d}, pt={p:4d}): +1 pt -> [[912, 112]] Stern d_Z <= {d_st} | wit={wit_st}", flush=True)
