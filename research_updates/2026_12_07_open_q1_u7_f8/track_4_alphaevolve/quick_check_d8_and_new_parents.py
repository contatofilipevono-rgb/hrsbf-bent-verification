"""quick_check_d8_and_new_parents.py — Instant (<10s) check of:
1. Sub-punctures P subset {0,1,2,3} of P2_F8_73to4_d7 (N=77, m=16) for d=8/9!
2. Actual d_Z (at k=1,2,3,4) of our NEW cyclic ST3O parents (N_ext=46, 64, 86, 106, 118, 128)!
3. CP-SAT discovery of ALL maximal tr4 (length 4N/7) ST3O parents for N in {21,35,49,63,77,91,105,119,133}!
"""
import os, sys, json, time, math
import numpy as np
from ortools.sat.python import cp_model

T4_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(T4_DIR)
T1_DIR = os.path.join(ROOT_DIR, "track_1_cyclic_subfield")
T2_DIR = os.path.join(ROOT_DIR, "track_2_geom_kernel_cpsat")
sys.path.insert(0, T4_DIR)
sys.path.insert(0, T1_DIR)
sys.path.insert(0, T2_DIR)

from gf import F8, twisted_triples
from f8_core import mitm_dZ
from cyclic_gen import build_cyclic_f8_matrix
from evolve_st3o_v2 import load_parent, repuncture, exact_certify
from discover_st3o_parents import cyclotomic_cosets_f8

# 1. Check sub-punctures of P2_F8_73to4_d7 and P2_F8_73to5_d6!
print("=== 1. INSTANT SUB-PUNCTURE CHECK FOR d=8/9 ON P2_73to4_d7 & P2_73to5_d6 ===", flush=True)
for pname, orig_k in [("P2_F8_73to4_d7", 4), ("P2_F8_73to5_d6", 5)]:
    Gt = load_parent("T2", pname)
    for kp in range(1, orig_k + 1):
        g1, g0 = repuncture(Gt, list(range(kp)))
        # Check mitm up to wmax=8 (for k=1,2) or 7
        wm = 8 if kp <= 2 else 7
        m = mitm_dZ(g1, g0, wmax=wm)
        dZ = m["weight"] if m["found"] else f">{wm}"
        print(f"  {pname} P=0..{kp-1}: [[{g0.shape[1]},{kp}, dZ={dZ}]] fp={3*Gt.shape[0]}", flush=True)

# 2. Check our NEW cyclic ST3O parents from cyclic_st3o_parents.json!
print("\n=== 2. CHECK NEW CYCLIC ST3O PARENTS (N_ext=46, 86, 106, 118, 128) ===", flush=True)
cparents = json.load(open(os.path.join(T4_DIR, "cyclic_st3o_parents.json")))
# Pick best (highest delta) per N
by_N = {}
for r in cparents:
    if r["N"] not in by_N or r["delta"] > by_N[r["N"]]["delta"]:
        by_N[r["N"]] = r

for N in sorted(by_N.keys()):
    r = by_N[N]
    if N < 31:
        continue
    C = build_cyclic_f8_matrix(N, r["J"], mode="ext")
    assert not twisted_triples(F8, C).any(), f"ST3O fail on N={N}!"
    m_dim, L = C.shape
    # Check k=1 puncture at col L-1 (the extension coord!) AND col 0!
    for pcol in [L - 1, 0]:
        g1, g0 = repuncture(C, [pcol])
        if g1 is None:
            continue
        wm = 8 if L <= 128 else 7
        t0 = time.time()
        mit = mitm_dZ(g1, g0, wmax=wm)
        dZ = mit["weight"] if mit["found"] else f">{wm}"
        print(f"  N_ext={L:3d} (N={N:3d}, m={m_dim:2d}, fp={3*m_dim:2d}, BCH_d={r['delta']}) p={pcol:3d} -> [[{L-1:3d},1, dZ={str(dZ):3s}]] ({time.time()-t0:.2f}s)", flush=True)

# 3. Discover maximal tr4 ST3O parents (length 4N/7 = 20, 28, 36, 44, 52, 60, 68, 76, 84)!!
print("\n=== 3. DISCOVER MAXIMAL tr4 ST3O PARENTS (L = 20..84) ===", flush=True)
tr4_parents = []
for N in [21, 35, 49, 63, 77, 91, 105, 119, 133, 147]:
    L = 4 * N // 7
    forb = {(6 * N) // 7, (5 * N) // 7, (3 * N) // 7}
    cosets = cyclotomic_cosets_f8(N)
    C_cnt = len(cosets)
    c_sets = [set(c) for c in cosets]
    bad1 = set()
    for i in range(C_cnt):
        ok = True
        for a in cosets[i]:
            for b in cosets[i]:
                for f in forb:
                    if (f - 4 * a - 2 * b) % N in c_sets[i]:
                        ok = False; break
                if not ok: break
            if not ok: break
        if not ok: bad1.add(i)
    good = [i for i in range(C_cnt) if i not in bad1]
    bad2 = set()
    for ii, i in enumerate(good):
        for jj in range(ii + 1, len(good)):
            j = good[jj]
            bad = False
            for (u, v, w) in [(i, i, j), (i, j, i), (j, i, i), (i, j, j), (j, i, j), (j, j, i)]:
                for a in cosets[u]:
                    for b in cosets[v]:
                        for f in forb:
                            if (f - 4 * a - 2 * b) % N in c_sets[w]:
                                bad = True; break
                        if bad: break
                    if bad: break
                if bad: break
            if bad: bad2.add((i, j))
    bad3 = []
    for ii, i in enumerate(good):
        for jj in range(ii + 1, len(good)):
            j = good[jj]
            if (i, j) in bad2: continue
            for kk in range(jj + 1, len(good)):
                k = good[kk]
                if (i, k) in bad2 or (j, k) in bad2: continue
                bad = False
                for (u, v, w) in [(i, j, k), (i, k, j), (j, i, k), (j, k, i), (k, i, j), (k, j, i)]:
                    for a in cosets[u]:
                        for b in cosets[v]:
                            for f in forb:
                                if (f - 4 * a - 2 * b) % N in c_sets[w]:
                                    bad = True; break
                            if bad: break
                        if bad: break
                    if bad: break
                if bad: bad3.append((i, j, k))
    model = cp_model.CpModel()
    x = {i: model.NewBoolVar(f"c{i}") for i in good}
    for (i, j) in bad2: model.Add(x[i] + x[j] <= 1)
    for (i, j, k) in bad3: model.Add(x[i] + x[j] + x[k] <= 2)
    model.Maximize(sum(len(cosets[i]) * x[i] for i in good))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 5
    solver.parameters.num_search_workers = 8
    st = solver.Solve(model)
    if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        sel = [i for i in good if solver.Value(x[i]) == 1]
        J = sorted(e for i in sel for e in cosets[i])
        M = build_cyclic_f8_matrix(N, J, mode="tr4")
        assert not twisted_triples(F8, M).any()
        m_eff = M.shape[0]
        print(f"  tr4 N={N:3d} -> L={L:2d}, |J|={len(J):2d}, m_eff={m_eff:2d}, fp={3*m_eff:2d} (ratio m/L={m_eff/L:.3f})", flush=True)
        tr4_parents.append(dict(N=N, L=L, m=m_eff, fp=3 * m_eff, J=J))

with open(os.path.join(T4_DIR, "tr4_st3o_parents.json"), "w") as f:
    json.dump(tr4_parents, f, indent=2)
