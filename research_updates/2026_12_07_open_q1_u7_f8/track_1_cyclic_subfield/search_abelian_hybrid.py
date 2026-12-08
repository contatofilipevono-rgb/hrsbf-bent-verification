"""Attack Angle 1D: Hybrid F_8 x Z_M, 2D Abelian (Z_m1 x Z_m2), and F_8^2 Monomial
twisted 3-orthogonal spaces + direct natural-logical & punctured constructions!

1. Hybrid F_8 x Z_M (length 8*M: M=3->24, M=5->40, M=9->72, M=11->88, M=13->104, M=15->120)
   Basis: x^e * zeta^{a*j} (e in 0..7, a in Z_M), 8-orbits on a.
   Triple product sum != 0 iff BOTH:
     (4*e1+2*e2+e3 > 0 and (4*e1+2*e2+e3) % 7 == 0) AND (4*a1+2*a2+a3) % M == 0.
2. Direct Natural-Logical on F_8 x Z_M:
   Take G1 = { 1_{x=alpha} * f_0(j) } or monomials with self-triple=1, cross-triple=0!
3. 2D Abelian Z_{m1} x Z_{m2} (e.g. Z_3 x Z_3, Z_5 x Z_5, Z_3 x Z_9, Z_3^3, Z_9 x Z_9, extended!).
4. alpha-Constacyclic codes of odd length n = 7*m (n=21, 35, 49, 63, 77, 91, 105):
   Affine 8-orbits u -> (8u + 1) mod n, forbidding -1 in 4U + 2U + U (mod n).
"""
import json
import os
import random
import time
import numpy as np
from ortools.sat.python import cp_model
from f8_core import (
    MUL, POW, f8_rref, f8_rank,
    check_twisted_3orth_f8, check_qubit_ccz_binarized,
    mitm_dZ, puncture_even_code, compressed_footprint_upper,
)
from cyclic_gen import get_field_for_N


def build_hybrid_f8_zm_matrix(M, chosen_ea):
    """Build explicit F_8 generator matrix of shape (dim, 8*M) for 8-closed set chosen_ea of (e, a)
    where e in 0..7, a in Z_M. Coordinates indexed as (x_idx * M + j) for x in 0..7, j in 0..M-1.
    """
    mod, deg, zeta_pows, emb_to_f8, _ = get_field_for_N(M)
    # Partition chosen_ea into 8-orbits (e, a) -> (e, 8a mod M)
    seen = set()
    rows = []
    for e, a in sorted(chosen_ea):
        if (e, a) in seen:
            continue
        orbit = []
        cur = a
        while (e, cur) not in seen:
            seen.add((e, cur))
            orbit.append(cur)
            cur = (8 * cur) % M
        ds = len(orbit)
        # c0[j] = Tr(zeta^{a*j})
        c0 = np.zeros(M, dtype=np.uint8)
        for j in range(M):
            acc = 0
            for exp in orbit:
                acc ^= zeta_pows[(exp * j) % M]
            c0[j] = emb_to_f8[acc]
        # x^e vector over F_8 (0^0 = 1, 0^e = 0 for e > 0)
        xe = np.array([1 if e == 0 else (0 if x == 0 else int(POW[x, e])) for x in range(8)], dtype=np.uint8)
        for u in range(ds):
            cu = np.roll(c0, -u)
            # Kronecker product over F_8: xe (8,) x cu (M,)
            row = MUL[xe[:, None], cu[None, :]].reshape(-1)
            rows.append(row)
    mat = np.array(rows, dtype=np.uint8)
    assert f8_rank(mat) == len(chosen_ea)
    return mat


def solve_hybrid_f8_zm(M, max_e=7, time_limit=5.0, min_low_deg=0):
    """CP-SAT to maximize dimension of twisted 3-orthogonal even space on F_8 x Z_M.
    min_low_deg: if > 0, force all (e, a) with e + dist(a,0) <= min_low_deg (or simple low-degree seeds)
    to encourage high dual distance d_perp!
    """
    # Build 8-orbits on {0..max_e} x Z_M
    seen = set()
    orbits = []
    elem_to_oid = {}
    for e in range(max_e + 1):
        for a in range(M):
            if (e, a) in seen:
                continue
            orb = []
            cur = a
            while (e, cur) not in seen:
                seen.add((e, cur))
                orb.append((e, cur))
                cur = (8 * cur) % M
            oid = len(orbits)
            for item in orb:
                elem_to_oid[item] = oid
            orbits.append(orb)
    O = len(orbits)

    # Forbidden triples of orbits:
    # (e1, a1), (e2, a2), (e3, a3) forbidden iff
    #   (4e1+2e2+e3 > 0 and (4e1+2e2+e3)%7 == 0) AND (4a1+2a2+a3)%M == 0
    # Fix (e1, a1) = orbits[o1][0] by 8-invariance!
    fs, fp, ft = set(), set(), set()
    for o1 in range(O):
        e1, a1 = orbits[o1][0]
        for o2 in range(O):
            for e2, a2 in orbits[o2]:
                e12 = 4 * e1 + 2 * e2
                a12 = (4 * a1 + 2 * a2) % M
                a3 = (-a12) % M
                for e3 in range(max_e + 1):
                    E = e12 + e3
                    if E > 0 and (E % 7 == 0):
                        o3 = elem_to_oid[(e3, a3)]
                        s = frozenset((o1, o2, o3))
                        if len(s) == 1:
                            fs.add(o1)
                        elif len(s) == 2:
                            fp.add(tuple(sorted(s)))
                        else:
                            ft.add(tuple(sorted(s)))
    fp = {p for p in fp if p[0] not in fs and p[1] not in fs}
    ft = {t for t in ft if t[0] not in fs and t[1] not in fs and t[2] not in fs
          and (t[0], t[1]) not in fp and (t[0], t[2]) not in fp and (t[1], t[2]) not in fp}

    results = []
    # Try several degree-weighted objectives & forced BCH/Reed-Muller low-degree seeds!
    configs = [
        ("unconstrained", [], None),
        ("RM_d4_seed", [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (0, 2)], None),
        ("RM_d5_seed", [(0, 0), (1, 0), (2, 0), (3, 0), (0, 1), (1, 1), (2, 1), (0, 2), (1, 2), (0, 3)], None),
        ("RM_d4_neg", [(0, 0), (1, 0), (2, 0), (0, 1), (0, M - 1), (1, 1), (1, M - 1)], None),
        ("RM_e01_bch3", [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (2, 0)], None),
    ]
    for cname, seed_pts, _ in configs:
        model = cp_model.CpModel()
        x = [model.NewBoolVar(f"o{i}") for i in range(O)]
        for i in fs:
            model.Add(x[i] == 0)
        for i, j in fp:
            model.Add(x[i] + x[j] <= 1)
        for i, j, k in ft:
            model.Add(x[i] + x[j] + x[k] <= 2)
        bad_seed = False
        for e, a in seed_pts:
            if e > max_e or a >= M:
                bad_seed = True
                break
            oid = elem_to_oid[(e, a % M)]
            if oid in fs:
                bad_seed = True
                break
            model.Add(x[oid] == 1)
        if bad_seed:
            continue
        model.Maximize(sum(len(orbits[i]) * x[i] for i in range(O)))
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = time_limit
        solver.parameters.num_search_workers = 4
        st = solver.Solve(model)
        if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            continue
        chosen = [item for i in range(O) if solver.Value(x[i]) for item in orbits[i]]
        results.append((cname, chosen))
    return results


def test_hybrid():
    print("=== HYBRID F_8 x Z_M SEARCH ===", flush=True)
    for M in [3, 5, 7, 9, 11, 13, 15]:
        L = 8 * M
        sols = solve_hybrid_f8_zm(M, max_e=7, time_limit=3.0)
        seen = set()
        for cname, chosen in sols:
            key = tuple(sorted(chosen))
            if key in seen:
                continue
            seen.add(key)
            C = build_hybrid_f8_zm_matrix(M, chosen)
            res = check_twisted_3orth_f8(np.zeros((0, L), dtype=np.uint8), C)
            assert res["violations"] == 0
            dp = mitm_dZ(None, C, wmax=5)
            dp_s = f"={dp['weight']}" if dp["found"] else f">={dp['lower_bound']}"
            if (dp["weight"] or dp["lower_bound"]) >= 4:
                print(f"  HYBRID F8xZ_{M:2d} ({cname:13s}): L={L:3d} m={C.shape[0]:2d} (rate={C.shape[0]/L:.3f}, fp={3*C.shape[0]:3d}) d_perp{dp_s}", flush=True)


def test_constacyclic():
    print("\n=== ALPHA-CONSTACYCLIC (7 | n) SEARCH ===", flush=True)
    for n in [21, 35, 49, 63, 77, 91, 105]:
        # Orbits of u -> (8u + 1) mod n
        seen = set()
        orbits = []
        u_to_oid = {}
        for u in range(n):
            if u in seen:
                continue
            orb = []
            cur = u
            while cur not in seen:
                seen.add(cur)
                orb.append(cur)
                cur = (8 * cur + 1) % n
            oid = len(orbits)
            for v in orb:
                u_to_oid[v] = oid
            orbits.append(sorted(orb))
        O = len(orbits)
        # Forbidden: 4u + 2v + w + 1 == 0 (mod n)
        # Note: 8*(4u+2v+w+1) = 4(8u+1) + 2(8v+1) + (8w+1) + 1! So 8-affine-invariant!
        fs, fp, ft = set(), set(), set()
        for o1 in range(O):
            u = orbits[o1][0]
            for o2 in range(O):
                for v in orbits[o2]:
                    w = (-1 - 4 * u - 2 * v) % n
                    o3 = u_to_oid[w]
                    s = frozenset((o1, o2, o3))
                    if len(s) == 1:
                        fs.add(o1)
                    elif len(s) == 2:
                        fp.add(tuple(sorted(s)))
                    else:
                        ft.add(tuple(sorted(s)))
        fp = {p for p in fp if p[0] not in fs and p[1] not in fs}
        ft = {t for t in ft if t[0] not in fs and t[1] not in fs and t[2] not in fs
              and (t[0], t[1]) not in fp and (t[0], t[2]) not in fp and (t[1], t[2]) not in fp}
        # Require BCH run of length L_run >= 3, 4, 5, 6 in U!
        for L_run in [0, 3, 4, 5, 6]:
            model = cp_model.CpModel()
            x = [model.NewBoolVar(f"o{i}") for i in range(O)]
            for i in fs:
                model.Add(x[i] == 0)
            for i, j in fp:
                model.Add(x[i] + x[j] <= 1)
            for i, j, k in ft:
                model.Add(x[i] + x[j] + x[k] <= 2)
            if L_run > 0:
                rvs = []
                seen_req = set()
                for s in range(n):
                    req = frozenset(u_to_oid[(s + off) % n] for off in range(L_run))
                    if req in seen_req or any(c in fs for c in req):
                        continue
                    seen_req.add(req)
                    rv = model.NewBoolVar(f"r{s}")
                    for c in req:
                        model.Add(x[c] >= rv)
                    rvs.append(rv)
                if not rvs:
                    continue
                model.Add(sum(rvs) >= 1)
            model.Maximize(sum(len(orbits[i]) * x[i] for i in range(O)))
            solver = cp_model.CpSolver()
            solver.parameters.max_time_in_seconds = 2.0
            st = solver.Solve(model)
            if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                U = sorted(v for i in range(O) if solver.Value(x[i]) for v in orbits[i])
                if len(U) >= 3:
                    print(f"  CONSTACYC n={n:3d} (run>={L_run}): dim={len(U):2d} rate={len(U)/n:.3f} U_head={U[:10]}", flush=True)


if __name__ == "__main__":
    test_hybrid()
    test_constacyclic()
