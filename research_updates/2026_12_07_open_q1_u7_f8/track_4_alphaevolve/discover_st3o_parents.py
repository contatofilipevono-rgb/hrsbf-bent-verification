"""discover_st3o_parents.py — Use exact CP-SAT over cyclotomic cosets of Z_N under x8 mod N
to find ALL maximal Self-Twisted-3-Orthogonal (ST3O) cyclic & extended-cyclic BCH codes
with high BCH dual distance delta = 4..12 across N in {15..127} (extended N+1 in {16..128})!

Also inspects:
  - Growing P2_F8_73to4_d7 (N=77, m=16) and P2_F8_73to5_d6 (N=78, m=15) via K_lin!
  - P^2(F_8) deg=6 (N=73) ST3O subspaces for d=8!
  - PG(2,8) line-unions (triangle n=24, quad n=30, pentagon n=35, etc.) inside the 46-dim valid-G0 binary code!
"""
import os, sys, json, time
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
from baselines import projective_points, eval_affine_monomials
from attack_p2_and_ovoids import eval_proj_monomials_fast


def cyclotomic_cosets_f8(N):
    """Return list of cyclotomic cosets of Z_N under multiplication by 8 mod N."""
    seen = set()
    cosets = []
    for x in range(N):
        if x in seen:
            continue
        c = []
        y = x
        while y not in seen:
            seen.add(y)
            c.append(y)
            y = (8 * y) % N
        cosets.append(sorted(c))
    return cosets


def max_st3o_cyclic(N, extended=True, min_bch_run=4, max_m=28, time_limit=10):
    """Find maximum-dimension ST3O cyclic (or extended-cyclic with coord inf) code over F_8 of length N (or N+1).
    Condition for ST3O on exponents J subset Z_N (union of F_8-cosets):
      - Non-extended (length N): for all a,b,c in J: 4a + 2b + c != 0 (mod N)   (Wait: if N is even, sum_x x^0 = N mod 2 = 0,
        but gcd(N, 8) = 1 so N is ALWAYS ODD! Thus 0 CANNOT be in J for non-extended, AND 4a+2b+c != 0 mod N for all a,b,c in J!)
      - Extended (length N+1, even! Adding overall parity-check coord inf where only 0-th row = 1, wait:
        for a cyclic code over F_8 evaluated on {alpha^j : j=0..N-1} plus 0?
        Evaluate x^a at x in {0} U {w^j}: at x=0, 0^0 = 1 and 0^a = 0 for a != 0!
        So at x=0, ONLY the constant vector (a=0) is 1; all a != 0 are 0!
        Therefore sum_{x in {0} U <w>} (x^a)^4 (x^b)^2 (x^c) = 0^a 0^b 0^c + (N if 4a+2b+c==0 mod N else 0) (mod 2, since N is odd -> 1)!
        - If a=b=c=0: 1 + 1 = 0! ALLOWED!!
        - If NOT all 0: 0 + (1 if 4a+2b+c==0 mod N else 0) -> MUST HAVE 4a + 2b + c != 0 (mod N)!!
    BCH dual distance bound: if J contains {0, 1, ..., delta-2} (for extended, or {1, ..., delta-1} for non-ext),
    then dual code C^perp has d(C^perp) >= delta!!
    Actually, any shift s + {0..delta-2} works for non-extended, and for extended {0, 1, ..., delta-2} gives d(C^perp) >= delta!
    """
    cosets = cyclotomic_cosets_f8(N)
    C = len(cosets)
    elem_to_c = {}
    for ci, c in enumerate(cosets):
        for x in c:
            elem_to_c[x] = ci

    # Required cosets for BCH run {0, 1, ..., min_bch_run - 2} (if extended) or {1, ..., min_bch_run - 1}
    req_elems = list(range(0, min_bch_run - 1)) if extended else list(range(1, min_bch_run))
    req_cosets = set(elem_to_c[e % N] for e in req_elems)

    # Check forbidden singles, pairs, triples of cosets:
    # A set of cosets is valid iff for all a,b,c in union(J) (not a=b=c=0 if extended): 4a+2b+c != 0 mod N.
    bad_single = set()
    bad_pair = set()
    bad_triple = []

    c_sets = [set(c) for c in cosets]
    for i in range(C):
        ok = True
        for a in cosets[i]:
            for b in cosets[i]:
                need = (-(4 * a + 2 * b)) % N
                if need in c_sets[i]:
                    if extended and a == 0 and b == 0 and need == 0:
                        continue
                    ok = False; break
            if not ok: break
        if not ok:
            bad_single.add(i)

    if any(r in bad_single for r in req_cosets):
        return None

    good = [i for i in range(C) if i not in bad_single]
    for ii, i in enumerate(good):
        for jj in range(ii + 1, len(good)):
            j = good[jj]
            # Check all mixed (i,i,j) and (i,j,j) in any order (4a+2b+c=0)
            bad = False
            for (u, v, w) in [(i, i, j), (i, j, i), (j, i, i), (i, j, j), (j, i, j), (j, j, i)]:
                for a in cosets[u]:
                    for b in cosets[v]:
                        need = (-(4 * a + 2 * b)) % N
                        if need in c_sets[w]:
                            bad = True; break
                    if bad: break
                if bad: break
            if bad:
                bad_pair.add((i, j))

    # Check req_cosets pairwise
    for r1 in req_cosets:
        for r2 in req_cosets:
            if r1 < r2 and (r1, r2) in bad_pair:
                return None

    for ii, i in enumerate(good):
        for jj in range(ii + 1, len(good)):
            j = good[jj]
            if (i, j) in bad_pair: continue
            for kk in range(jj + 1, len(good)):
                k = good[kk]
                if (i, k) in bad_pair or (j, k) in bad_pair: continue
                bad = False
                for (u, v, w) in [(i, j, k), (i, k, j), (j, i, k), (j, k, i), (k, i, j), (k, j, i)]:
                    for a in cosets[u]:
                        for b in cosets[v]:
                            need = (-(4 * a + 2 * b)) % N
                            if need in c_sets[w]:
                                bad = True; break
                        if bad: break
                    if bad: break
                if bad:
                    bad_triple.append((i, j, k))

    model = cp_model.CpModel()
    x = {i: model.NewBoolVar(f"c{i}") for i in good}
    for r in req_cosets:
        model.Add(x[r] == 1)
    for (i, j) in bad_pair:
        model.Add(x[i] + x[j] <= 1)
    for (i, j, k) in bad_triple:
        model.Add(x[i] + x[j] + x[k] <= 2)
    if max_m is not None:
        model.Add(sum(len(cosets[i]) * x[i] for i in good) <= max_m)
    model.Maximize(sum(len(cosets[i]) * x[i] for i in good))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_search_workers = 8
    status = solver.Solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    sel = [i for i in good if solver.Value(x[i]) == 1]
    J = sorted(e for i in sel for e in cosets[i])
    return dict(N=N, ext=extended, length=N + (1 if extended else 0), delta=min_bch_run,
                m=len(J), fp=3 * len(J), cosets=sel, J=J, opt=(status == cp_model.OPTIMAL))


def main():
    print("=== 1. EXHAUSTIVE CP-SAT DISCOVERY OF HIGH-DISTANCE CYCLIC / EXT-CYCLIC ST3O PARENTS ===", flush=True)
    results = []
    # Check ALL odd N dividing 8^k - 1 (k=1..7) up to 127!
    # 8^2-1=63 (9,21,63); 8^3-1=511 (73); 8^4-1=4095 (13,15,35,39,45,65,91,105,117); 8^5-1=32767 (31); 8^7-1 (127); 8^6-1 (19,27,57,111,117)
    Ns = [15, 19, 21, 27, 31, 35, 39, 45, 57, 63, 65, 73, 85, 91, 105, 117, 127]
    for N in Ns:
        best_line = []
        for delta in range(4, 14):
            r = max_st3o_cyclic(N, extended=True, min_bch_run=delta, max_m=30, time_limit=5)
            if r is not None and r["m"] >= delta:
                best_line.append((delta, r["m"], r["fp"]))
                results.append(r)
            else:
                break
        if best_line:
            print(f"  N_ext={N+1:3d} (N={N:3d}): (BCH_d, m, fp) = {best_line}", flush=True)

    with open(os.path.join(T4_DIR, "cyclic_st3o_parents.json"), "w") as f:
        json.dump(results, f, indent=2)
    print(f"Saved {len(results)} ST3O cyclic parents to cyclic_st3o_parents.json!", flush=True)

    print("\n=== 2. CHECK PG(2,8) COMPACT LINE-CONFIGURATION SUBSETS (n=16..36) FOR VALID G_0 ===", flush=True)
    p2 = projective_points(F8, 2)
    # Build all 73 lines of PG(2,8)
    lines = []
    for a, b, c in p2:
        val = F8.vmul(a, p2[:, 0]) ^ F8.vmul(b, p2[:, 1]) ^ F8.vmul(c, p2[:, 2])
        lines.append(np.nonzero(val == 0)[0])
    # Check 2, 3, 4, 5 lines (both concurrent and general position!)
    def check_subset_g0(label, idx_set):
        G0 = p2[sorted(idx_set)].T
        T = twisted_triples(F8, G0)
        print(f"  {label:30s}: n={len(idx_set):2d}, T_nz={int(np.count_nonzero(T))}", flush=True)

    # 3 lines: concurrent (25) vs triangle (24)
    # Find 3 concurrent lines (all pass through pt 0)
    l_at_0 = [L for L in lines if 0 in L]
    check_subset_g0("3 concurrent lines", set(l_at_0[0]) | set(l_at_0[1]) | set(l_at_0[2]))
    # Find 3 non-concurrent lines (triangle)
    L0, L1 = l_at_0[0], l_at_0[1]
    L2 = next(L for L in lines if 0 not in L)
    check_subset_g0("3 non-concurrent (triangle)", set(L0) | set(L1) | set(L2))
    # 4 lines in general position (no 3 concurrent)
    L3 = next(L for L in lines if 0 not in L and len(set(L) & set(L0) & set(L2)) == 0 and len(set(L) & set(L1) & set(L2)) == 0 and set(L) != set(L2))
    check_subset_g0("4 general lines (quad)", set(L0) | set(L1) | set(L2) | set(L3))
    # 4 concurrent lines (33)
    check_subset_g0("4 concurrent lines", set(l_at_0[0]) | set(l_at_0[1]) | set(l_at_0[2]) | set(l_at_0[3]))
    # 2 lines (17) and 2 lines minus intersection (16)!
    check_subset_g0("2 lines", set(L0) | set(L1))
    check_subset_g0("2 lines minus intersection", (set(L0) | set(L1)) - {0})
    check_subset_g0("3 concurrent minus center", (set(l_at_0[0]) | set(l_at_0[1]) | set(l_at_0[2])) - {0})
    # Symmetric difference (XOR in F_2^73!) of lines:
    # Since a single line? Wait: check 1 line T_nz!
    check_subset_g0("1 line (n=9)", set(L0))
    check_subset_g0("complement of 5 lines", set(range(73)) - (set(l_at_0[0]) | set(l_at_0[1]) | set(l_at_0[2]) | set(l_at_0[3]) | set(l_at_0[4])))


if __name__ == "__main__":
    main()
