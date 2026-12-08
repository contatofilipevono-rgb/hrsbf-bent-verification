"""Fast CP-SAT sweep over odd N in [9, 255] to find maximum-dimension and maximum-BCH-distance
F_8-linear cyclic, extended-cyclic, and trace-punctured constacyclic twisted 3-orthogonal even codes.

For each N:
  - Standard cyclic (length N): 0 not in 4J + 2J + J (mod N)
  - Extended cyclic (length N+1): 0 in J, and 0 not in (4J + 2J + J) for (a,b,d) != (0,0,0)
  - Trace-punctured constacyclic (for 7 | N, length 4*N/7): -N/7 not in 4J + 2J + J (mod N)
  - Dual-trace-punctured (for 7 | N, length 3*N/7): 0 and -N/7 not in 4J + 2J + J (mod N)

We use OR-Tools CP-SAT to maximize |J| for each target BCH consecutive run length L in {2..12},
as well as unconstrained maximum |J|.
"""
import json
import math
import os
import time
from ortools.sat.python import cp_model


def cyclotomic_cosets_8(N):
    """Return list of 8-cyclotomic cosets of Z_N and elem->coset_id map."""
    seen = set()
    cosets = []
    elem_to_cid = {}
    for s in range(N):
        if s in seen:
            continue
        c = []
        x = s
        while x not in seen:
            seen.add(x)
            c.append(x)
            x = (8 * x) % N
        cid = len(cosets)
        for v in c:
            elem_to_cid[v] = cid
        cosets.append(sorted(c))
    return cosets, elem_to_cid


def ord_mod(base, N):
    if math.gcd(base, N) != 1:
        return None
    k = 1
    x = base % N
    while x != 1:
        x = (x * base) % N
        k += 1
    return k


def forbidden_triples_cosets(N, cosets, elem_to_cid, forbidden_residues, allow_zero_triple=False):
    """Compute minimal forbidden sets of coset IDs (size 1, 2, or 3) such that
    for some a in c1, b in c2, d in c3, (4a + 2b + d) % N in forbidden_residues
    (excluding a=b=d=0 if allow_zero_triple is True).
    Note: Since cosets are 8-closed, 4*(8a) + 2*(8b) + (8d) = 8*(4a+2b+d),
    and if forbidden_residues is 8-closed (true for {0} and {-N/7}!), we can fix a to
    be the representative cosets[c1][0]!
    """
    forb_set = set(r % N for r in forbidden_residues)
    # Verify forb_set is 8-closed
    for r in list(forb_set):
        assert (8 * r) % N in forb_set
    C = len(cosets)
    forb_single = set()
    forb_pair = set()
    forb_triple = set()
    for c1 in range(C):
        a = cosets[c1][0]
        a4 = (4 * a) % N
        for c2 in range(C):
            for b in cosets[c2]:
                ab = (a4 + 2 * b) % N
                for r in forb_set:
                    d = (r - ab) % N
                    if allow_zero_triple and a == 0 and b == 0 and d == 0:
                        continue
                    c3 = elem_to_cid[d]
                    s = frozenset((c1, c2, c3))
                    if len(s) == 1:
                        forb_single.add(c1)
                    elif len(s) == 2:
                        forb_pair.add(tuple(sorted(s)))
                    else:
                        forb_triple.add(tuple(sorted(s)))
    # Prune redundant pairs/triples
    forb_pair = {p for p in forb_pair if p[0] not in forb_single and p[1] not in forb_single}
    forb_triple = {
        t for t in forb_triple
        if (t[0] not in forb_single and t[1] not in forb_single and t[2] not in forb_single
            and (t[0], t[1]) not in forb_pair and (t[0], t[2]) not in forb_pair and (t[1], t[2]) not in forb_pair)
    }
    return forb_single, forb_pair, forb_triple


def max_bch_run(N, J_set):
    """Longest consecutive cyclic run in J_set mod N (lower bound on d_perp is run + 1)."""
    if not J_set:
        return 0
    if len(J_set) == N:
        return N
    best = 0
    for x in J_set:
        if (x - 1) % N not in J_set:
            run = 0
            cur = x
            while cur in J_set:
                run += 1
                cur = (cur + 1) % N
            if run > best:
                best = run
    return best


def solve_cyclic_cpsat(N, mode="ext", min_bch_run=0, force_start=None, time_limit=3.0):
    """Solve for max |J| subject to twisted 3-orthogonality and optional BCH run >= min_bch_run.
    mode:
      'std' : 0 not in 4J+2J+J (length N)
      'ext' : 0 in J, 0 not in 4J+2J+J except (0,0,0) (length N+1)
      'tr4' : 7|N, -N/7 not in 4J+2J+J (length 4*N/7)
      'tr3' : 7|N, 0 and -N/7 not in 4J+2J+J (length 3*N/7)
    """
    cosets, elem_to_cid = cyclotomic_cosets_8(N)
    C = len(cosets)
    if mode == "std":
        forb_res = [0]
        allow_zero = False
    elif mode == "ext":
        forb_res = [0]
        allow_zero = True
    elif mode == "tr4":
        assert N % 7 == 0
        forb_res = [(-N // 7) % N]
        allow_zero = False
    elif mode == "tr3":
        assert N % 7 == 0
        forb_res = [0, (-N // 7) % N]
        allow_zero = False
    else:
        raise ValueError(mode)

    fs, fp, ft = forbidden_triples_cosets(N, cosets, elem_to_cid, forb_res, allow_zero_triple=allow_zero)

    model = cp_model.CpModel()
    x = [model.NewBoolVar(f"c{i}") for i in range(C)]
    for i in fs:
        model.Add(x[i] == 0)
    if mode == "ext":
        model.Add(x[elem_to_cid[0]] == 1)
    for i, j in fp:
        model.Add(x[i] + x[j] <= 1)
    for i, j, k in ft:
        model.Add(x[i] + x[j] + x[k] <= 1 + 1)  # at most 2 of the 3!

    # If min_bch_run > 0: require at least one cyclic run of length min_bch_run
    # Note: for mode=='ext', a run containing 0 is natural; for any mode we can allow ANY start s!
    if min_bch_run > 0:
        if force_start is not None:
            starts = [force_start]
        else:
            # Deduplicate runs by their required coset sets
            starts = list(range(N))
        run_vars = []
        seen_req = set()
        for s in starts:
            req = frozenset(elem_to_cid[(s + off) % N] for off in range(min_bch_run))
            if req in seen_req:
                continue
            seen_req.add(req)
            if any(c in fs for c in req):
                continue
            # Quick feasibility check against pairs/triples
            bad = False
            for i, j in fp:
                if i in req and j in req:
                    bad = True
                    break
            if bad:
                continue
            for i, j, k in ft:
                if i in req and j in req and k in req:
                    bad = True
                    break
            if bad:
                continue
            rv = model.NewBoolVar(f"r{s}")
            for c in req:
                model.Add(x[c] >= rv)
            run_vars.append(rv)
        if not run_vars:
            return None
        model.Add(sum(run_vars) >= 1)

    model.Maximize(sum(len(cosets[i]) * x[i] for i in range(C)))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_search_workers = 4
    status = solver.Solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    chosen = [i for i in range(C) if solver.Value(x[i])]
    J = sorted(v for i in chosen for v in cosets[i])
    bch = max_bch_run(N, set(J))
    eff_len = N if mode == "std" else (N + 1 if mode == "ext" else (4 * N // 7 if mode == "tr4" else 3 * N // 7))
    return {
        "N": N,
        "mode": mode,
        "eff_len": eff_len,
        "dim": len(J),
        "bch_run": bch,
        "d_perp_bch_lb": bch + 1 if mode in ("std", "ext") else None,
        "ord8": ord_mod(8, N),
        "n_cosets": C,
        "chosen_cosets": chosen,
        "J": J,
        "status": "OPTIMAL" if status == cp_model.OPTIMAL else "FEASIBLE",
    }


def main():
    t0 = time.time()
    # Select odd N with good 8-coset structure (ord_N(8) <= 8, plus all odd N <= 105!)
    cand_Ns = []
    for N in range(9, 260, 2):
        o = ord_mod(8, N)
        if N <= 105 or o <= 8:
            cand_Ns.append(N)
    print(f"Scanning {len(cand_Ns)} odd lengths N in [9, 259]...")
    results = []
    for N in cand_Ns:
        o = ord_mod(8, N)
        # Skip huge coset count if N > 150 unless N is special
        cosets, _ = cyclotomic_cosets_8(N)
        if len(cosets) > 90:
            continue
        # 1. Extended cyclic (length N+1): sweep target BCH runs 3..10 (and unconstrained 0)
        best_by_run = {}
        for L in [0, 3, 4, 5, 6, 7, 8, 9]:
            if L > 0 and L >= N:
                continue
            res = solve_cyclic_cpsat(N, mode="ext", min_bch_run=L, time_limit=2.0)
            if res is None:
                if L >= 3:
                    break
                continue
            key = (res["eff_len"], res["bch_run"])
            if key not in best_by_run or res["dim"] > best_by_run[key]["dim"]:
                best_by_run[key] = res
        # 2. Standard cyclic (length N): sweep BCH runs 0, 3..8
        for L in [0, 3, 4, 5, 6, 7, 8]:
            if L > 0 and L >= N:
                continue
            res = solve_cyclic_cpsat(N, mode="std", min_bch_run=L, time_limit=1.5)
            if res is None:
                if L >= 3:
                    break
                continue
            key = (res["eff_len"], res["bch_run"])
            if key not in best_by_run or res["dim"] > best_by_run[key]["dim"]:
                best_by_run[key] = res
        # 3. Trace-punctured constacyclic for 7 | N (length 4*N/7 and 3*N/7)
        if N % 7 == 0 and N <= 220:
            for mode in ("tr4", "tr3"):
                for L in [0, 3, 4, 5, 6]:
                    res = solve_cyclic_cpsat(N, mode=mode, min_bch_run=L, time_limit=1.5)
                    if res is None:
                        if L >= 3:
                            break
                        continue
                    key = (res["eff_len"], mode, res["bch_run"])
                    if key not in best_by_run or res["dim"] > best_by_run[key]["dim"]:
                        best_by_run[key] = res

        for v in best_by_run.values():
            results.append(v)

    # Print highlights!
    print(f"Done in {time.time()-t0:.1f}s. Total records: {len(results)}")
    print("\n=== HIGHLIGHTS: EXTENDED & STANDARD CYCLIC (BCH d_perp >= 4) ===")
    interesting = [r for r in results if r["mode"] in ("ext", "std") and r["bch_run"] >= 3 and r["dim"] >= 3]
    interesting.sort(key=lambda r: (r["bch_run"], r["dim"] / r["eff_len"], -r["eff_len"]), reverse=True)
    # Group by bch_run
    for bch in sorted(set(r["bch_run"] for r in interesting), reverse=True):
        sub = [r for r in interesting if r["bch_run"] == bch]
        sub.sort(key=lambda r: (-r["dim"] / r["eff_len"], r["eff_len"]))
        print(f"\n--- BCH run >= {bch} (d_perp >= {bch+1}, max d_Z for k=1 >= {bch}) ---")
        for r in sub[:12]:
            print(f"  {r['mode']:3s} N={r['N']:3d} len={r['eff_len']:3d} dim={r['dim']:2d} rate={r['dim']/r['eff_len']:.3f} ord8={r['ord8']:2d} [{r['status']}] J_head={r['J'][:10]}")

    print("\n=== HIGHLIGHTS: TRACE-PUNCTURED CONSTACYCLIC (7 | N) ===")
    tr_res = [r for r in results if r["mode"] in ("tr4", "tr3") and r["dim"] >= 4]
    tr_res.sort(key=lambda r: (-r["dim"] / r["eff_len"], r["eff_len"]))
    for r in tr_res[:20]:
        print(f"  {r['mode']:3s} N={r['N']:3d} len={r['eff_len']:3d} dim={r['dim']:2d} rate={r['dim']/r['eff_len']:.3f} bch={r['bch_run']} ord8={r['ord8']:2d} [{r['status']}]")

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cyclic_coset_scan.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
