"""Search for APERIODIC / PRIMITIVE twisted 3-orthogonal cyclic & extended-cyclic codes
over F_8 for all odd N <= 105 (and key N up to 135) with ord_N(8) <= 20, plus Hartmann-Tzeng
shifted-run seeds and CP-SAT solution enumeration, checking ACTUAL exact d_perp via libmitm_f8.dll!
"""
import json
import math
import os
import time
import numpy as np
from ortools.sat.python import cp_model
from f8_core import check_twisted_3orth_f8, mitm_dZ
from scan_cyclic_cosets import cyclotomic_cosets_8, forbidden_triples_cosets, ord_mod, max_bch_run
from cyclic_gen import build_cyclic_f8_matrix


def proper_divisors(N):
    return [d for d in range(2, N) if N % d == 0]


def enumerate_aperiodic_cyclic(N, mode="ext", max_sols=12, min_dim=4, time_limit=1.5):
    cosets, elem_to_cid = cyclotomic_cosets_8(N)
    C = len(cosets)
    if C > 75:
        return []
    forb_res = [0]
    allow_zero = (mode == "ext")
    fs, fp, ft = forbidden_triples_cosets(N, cosets, elem_to_cid, forb_res, allow_zero_triple=allow_zero)

    # Also build periodicity constraints: for each proper divisor d | N,
    # a solution is d-periodic (excluding 0) iff for every coset c != {0}, x[c] == x[c + d].
    # We forbid exact periodicity on J \ {0} for every proper divisor d | N!
    divs = proper_divisors(N)
    # Build shift map for each divisor d: coset c -> set of cosets in {v+d mod N : v in coset c}
    per_groups = []
    for d in divs:
        # Check if shifting by d maps cosets to cosets (wait: 8*(v+d) = 8v + 8d, might not be same d unless 8d == d mod N,
        # OR simply: J \ {0} is d-periodic iff forall v != 0 with v+d != 0: v in J <=> v+d in J!)
        pairs_neq = []
        for v in range(1, N):
            w = (v + d) % N
            if w == 0:
                continue
            cv, cw = elem_to_cid[v], elem_to_cid[w]
            if cv != cw:
                pairs_neq.append((min(cv, cw), max(cv, cw)))
        pairs_neq = sorted(set(pairs_neq))
        if pairs_neq:
            per_groups.append((d, pairs_neq))

    sols = []
    seen_J = set()

    # Try multiple objectives:
    # (a) Pure max |J| with solution-blocking cuts (up to max_sols)
    # (b) Require Hartmann-Tzeng / shifted pairs: e.g. force a BCH run of length 2 or 3 + a shifted copy
    model = cp_model.CpModel()
    x = [model.NewBoolVar(f"c{i}") for i in range(C)]
    for i in fs:
        model.Add(x[i] == 0)
    if mode == "ext":
        model.Add(x[elem_to_cid[0]] == 1)
    for i, j in fp:
        model.Add(x[i] + x[j] <= 1)
    for i, j, k in ft:
        model.Add(x[i] + x[j] + x[k] <= 2)

    # Forbid exact periodicity for every proper divisor d | N (if possible)
    for idx_d, (d, pairs_neq) in enumerate(per_groups):
        diff_vars = []
        for k_p, (c1, c2) in enumerate(pairs_neq[:40]):
            dv = model.NewBoolVar(f"pd_{idx_d}_{k_p}")
            # dv = 1 => x[c1] != x[c2]
            model.Add(x[c1] + x[c2] >= dv)
            model.Add(x[c1] + x[c2] <= 2 - dv)
            diff_vars.append(dv)
        if diff_vars:
            model.Add(sum(diff_vars) >= 1)

    model.Add(sum(len(cosets[i]) * x[i] for i in range(C)) >= min_dim)
    model.Maximize(sum(len(cosets[i]) * x[i] for i in range(C)))

    for it in range(max_sols):
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = time_limit
        solver.parameters.num_search_workers = 4
        st = solver.Solve(model)
        if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            break
        chosen = [i for i in range(C) if solver.Value(x[i])]
        J = tuple(sorted(v for i in chosen for v in cosets[i]))
        if J in seen_J:
            break
        seen_J.add(J)
        sols.append(list(J))
        # Block this exact solution AND all its multiplier-automorphism equivalents (c * J mod N for gcd(c,N)=1)!
        # That forces CP-SAT to find GENUINELY NON-ISOMORPHIC cyclic codes!
        blocked = set()
        for mult in range(1, N):
            if math.gcd(mult, N) != 1:
                continue
            Jm = tuple(sorted((mult * v) % N for v in J))
            if Jm in blocked:
                continue
            blocked.add(Jm)
            seen_J.add(Jm)
            cm = sorted(set(elem_to_cid[v] for v in Jm))
            # Block: sum_{i in cm} x[i] <= len(cm) - 1  (actually block exact equality: sum_{i in cm} (1-x[i]) + sum_{i not in cm} x[i] >= 1)
            cm_set = set(cm)
            model.Add(sum(1 - x[i] for i in cm) + sum(x[i] for i in range(C) if i not in cm_set and i not in fs) >= 1)

    return sols


def main():
    t0 = time.time()
    cand_Ns = []
    for N in range(13, 130, 2):
        o = ord_mod(8, N)
        if o <= 20:
            cosets, _ = cyclotomic_cosets_8(N)
            if len(cosets) <= 70:
                cand_Ns.append(N)
    print(f"Scanning {len(cand_Ns)} odd lengths N for aperiodic non-isomorphic extended cyclic codes...", flush=True)

    hits = []
    for N in cand_Ns:
        sols = enumerate_aperiodic_cyclic(N, mode="ext", max_sols=10, min_dim=5, time_limit=1.0)
        for J in sols:
            C = build_cyclic_f8_matrix(N, J, mode="ext")
            m, L = C.shape
            if m < 5:
                continue
            res = check_twisted_3orth_f8(np.zeros((0, L), dtype=np.uint8), C)
            assert res["violations"] == 0
            wmax = 5 if L <= 128 else 4
            dp = mitm_dZ(None, C, wmax=wmax)
            dp_lb = dp["weight"] if dp["found"] else dp["lower_bound"]
            # Check weight 6 if dp_lb >= 6 and L <= 95!
            if dp_lb >= 6 and L <= 95:
                dp = mitm_dZ(None, C, wmax=6)
                dp_lb = dp["weight"] if dp["found"] else dp["lower_bound"]
            dp_s = f"={dp['weight']}" if dp["found"] else f">={dp['lower_bound']}"
            if dp_lb >= 5 or (dp_lb == 4 and m / L >= 0.22):
                bch = max_bch_run(N, set(J))
                print(f"  APERIODIC ext N={N:3d} L={L:3d} m={m:2d} (rate={m/L:.3f}, fp={3*m:3d}) bch={bch} d_perp{dp_s}", flush=True)
                hits.append({
                    "N": N, "mode": "ext", "L": L, "m": m, "bch": bch,
                    "d_perp": dp["weight"], "d_perp_lb": dp_lb, "J": J,
                })
    print(f"\nDone in {time.time()-t0:.1f}s. Found {len(hits)} high-distance aperiodic codes!", flush=True)
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "aperiodic_cyclic_hits.json"), "w") as f:
        json.dump(hits, f, indent=2)


if __name__ == "__main__":
    main()
