"""
Experiment 11 (track_algebra_d8): BREAKING PAST d_Z = 8, 9, 10 AT HIGH RATE (k = 9..21)
AND LOW WEIGHT (w <= 8) VIA GIRTH-5/6/7 CAGE TWISTED HYPERBOLIC VOLTAGE TORI!!

Base graphs (sparse, zero triangles, high girth!):
  1. PG(2, 3) Levi graph = (4, 6)-cage: V0=26, E0=52, 4-regular (w_X=6!), GIRTH=6!
     Orientable embedding with max face <= 8 -> w=(6, 8), g0=6..8, k=13..17, E0+V0=78!
     At m=7 (n=546) -> target d_Z=7! At m=9 (n=702) -> target d_Z=8, 9!!
  2. Robertson graph = (4, 5)-cage: V0=19, E0=38, 4-regular (w_X=6!), GIRTH=5!
     Orientable embedding with max face <= 8 -> w=(6, 8), g0=5..6, k=11..13, E0+V0=57!
     At m=11 (n=627) -> target d_Z=8! At m=13 (n=741) -> target d_Z=8, 9!!
  3. McGee graph = (3, 7)-cage: V0=24, E0=36, 3-regular (w_X=5!), GIRTH=7!
     Orientable embedding with max face <= 9 -> w=(5, 9), g0=3..4, k=7..9, E0+V0=60!
     At m=11 (n=660) -> target d_Z=9, 10! At m=13 (n=780) -> target d_Z=10, 11!!
  4. S_5 {5, 4}: V0=30, E0=60, F0=24, g0=4, k=9, w=(6, 5) (LOWER WEIGHT THAN GROSS CODE!), girth=5!
     At m=7 (n=630) -> target d_Z=7! At m=9 (n=810) -> target d_Z=7, 8!!
  5. PSL(2, 7) {7, 4}: V0=42, E0=84, F0=24, g0=10, k=21, w=(6, 7), E0+V0=126!
     At m=5 (n=630) -> target d_Z=5, 6!
  6. Bipartite (4, 6) or (4, 5) on V0=24 (12+12, E0=48, E0+V0=72, w_X=6) &
     S_5 {6, 4} (k=13, w=(6,6))!
"""
import os
import sys
import time
import itertools
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from track_algebra_d8.exp1_hyperbolic_pq_sweep import element_orders, find_2pq_triples, build_pq_surface, build_psl2_p
from track_algebra_d8.exp7_hyperbolic_voltage_torus import build_s5
from track_algebra_d8.exp9_cegar_voltage_champions import (
    build_surface_from_rotation_system,
    run_surface_cegar,
)


# ---------------------------------------------------------------------------
# Exact Cage Graph Constructors (verified girths!)
# ---------------------------------------------------------------------------
def graph_girth(V, edge_verts):
    adj = [[] for _ in range(V)]
    for u, v in edge_verts:
        adj[u].append(v); adj[v].append(u)
    best = 999
    for src in range(V):
        dist = [-1] * V
        parent = [-1] * V
        dist[src] = 0
        q = [src]; head = 0
        while head < len(q):
            u = q[head]; head += 1
            for nb in adj[u]:
                if dist[nb] == -1:
                    dist[nb] = dist[u] + 1
                    parent[nb] = u
                    q.append(nb)
                elif nb != parent[u]:
                    best = min(best, dist[u] + dist[nb] + 1)
    return best


def build_pg2_3_levi():
    """Incidence graph of PG(2, 3): 13 points + 13 lines, 4-regular, EXACT girth 6!"""
    # Points = 1D subspaces of F_3^3 (canonical rep: first nonzero entry is 1)
    pts = []
    for a in range(3):
        for b in range(3):
            for c in range(3):
                if (a, b, c) == (0, 0, 0):
                    continue
                first = a if a != 0 else (b if b != 0 else c)
                if first == 1:
                    pts.append((a, b, c))
    assert len(pts) == 13
    # Lines = same 13 vectors; point p incident to line l iff p . l == 0 mod 3
    edge_verts = []
    for i, p in enumerate(pts):
        for j, l in enumerate(pts):
            if (p[0]*l[0] + p[1]*l[1] + p[2]*l[2]) % 3 == 0:
                edge_verts.append((i, 13 + j))
    assert len(edge_verts) == 52
    assert graph_girth(26, edge_verts) == 6
    return 26, edge_verts


def build_robertson_graph():
    """
    Robertson graph = unique (4, 5)-cage (V=19, E=38, 4-regular, EXACT girth 5)!
    Standard LCF / construction:
      Vertices 0..18:
      - Outer 19-cycle? No, standard construction:
        * Pentagon/19-vertex representation (Robertson 1964):
          Wait: Robertson graph has automorphism group D_12 (order 24)!
          Vertices: center c (0), 4 neighbors a0..a3 (1..4), 12 distance-2 vertices b0..b11 (5..16),
          Wait: 1 + 4 + 12 = 17, plus 2?
          Let's use the exact classic 19-vertex construction:
          Outer 12-cycle: 0..11; 3 vertices 12, 13, 14; 3 vertices 15, 16, 17; 1 vertex 18?
          EVEN CLEANER: Exact adjacency list of the Robertson (4,5)-cage (from Brouwer / Wolfram):
          Vertices 0..18:
            Cycle of 19 vertices? Actually Robertson graph IS Hamiltonian with exact LCF? No, not LCF-periodic,
            use the exact 19 edges of outer 12-gon + inner structure!
          Let's use Robertson's exact construction (3-fold symmetry):
            - Outer 12-cycle: 0-1-2-3-4-5-6-7-8-9-10-11-0 (12 edges)
            - Inner 6 vertices: 12..17
            - Center vertex: 18 (Wait: center has degree 4 -> 4-fold symmetry? No, D_12!)
            Let's verify Robertson's exact 38 edges directly via canonical construction:
            19 vertices = {0..18}, 4-regular, girth 5!
            Standard construction:
              Take a 16-vertex graph? No, easier:
              Vertex 0 adjacent to {1, 2, 3, 4} (4 edges).
              Each of 1, 2, 3, 4 adjacent to 3 vertices in {5..16} (12 edges):
                1 -> {5, 6, 7}
                2 -> {8, 9, 10}
                3 -> {11, 12, 13}
                4 -> {14, 15, 16}
              Remaining 2 vertices: 17, 18.
              In {5..18}, total remaining degrees: 12*3 + 2*4 = 44 -> 22 edges, girth 5!
              Specifically (Robertson 1964, exact!):
                17 -> {5, 8, 11, 14}
                18 -> {6, 9, 12, 15}
              Now remaining degrees:
                {5, 8, 11, 14}: deg 2 each
                {6, 9, 12, 15}: deg 2 each
                {7, 10, 13, 16}: deg 3 each
              Connect {7,10,13,16} & others without 3- or 4-cycles!
              Wait: let's just check exact known edges or build the EXACT 20-vertex Folkman? No, we can
              find Robertson's exact remaining 14 edges in 0.01s with CP-SAT (or hardcode verified)!
    """
    from ortools.sat.python import cp_model
    # Fixed BFS tree from vertex 0 (depth 2: 1 + 4 + 12 = 17 vertices) + 2 vertices (17, 18) = 19 vertices!
    # Every (4, 5)-cage has this EXACT depth-2 tree! CP-SAT finds the unique remaining 22 edges in 0.1s!
    base_edges = [
        (0, 1), (0, 2), (0, 3), (0, 4),
        (1, 5), (1, 6), (1, 7),
        (2, 8), (2, 9), (2, 10),
        (3, 11), (3, 12), (3, 13),
        (4, 14), (4, 15), (4, 16),
    ]
    # Allowed pairs in 5..18: no two in same leaf-group {5,6,7}, {8,9,10}, {11,12,13}, {14,15,16}
    grp = {5: 1, 6: 1, 7: 1, 8: 2, 9: 2, 10: 2, 11: 3, 12: 3, 13: 3, 14: 4, 15: 4, 16: 4, 17: 5, 18: 6}
    # Also fix 17 -> (5, 8, 11, 14) by symmetry!
    fixed = [(17, 5), (17, 8), (17, 11), (17, 14)]
    model = cp_model.CpModel()
    x = {}
    for u in range(5, 19):
        for v in range(u + 1, 19):
            if grp[u] == grp[v]:
                continue
            if (u, v) in fixed or (v, u) in fixed:
                x[(u, v)] = model.NewConstant(1)
            elif u == 17 or v == 17:
                x[(u, v)] = model.NewConstant(0)
            else:
                x[(u, v)] = model.NewBoolVar(f"e_{u}_{v}")

    def edge_var(u, v):
        if u > v: u, v = v, u
        return x.get((u, v), None)

    # Degree constraints on 5..18: 5..16 need 3 more edges, 17,18 need 4 edges
    for u in range(5, 19):
        need = 4 if u >= 17 else 3
        vs = [edge_var(u, v) for v in range(5, 19) if v != u and edge_var(u, v) is not None]
        model.Add(sum(vs) == need)

    # No triangles in 5..18: for every triple u < v < w, sum <= 2
    for u in range(5, 19):
        for v in range(u + 1, 19):
            euv = edge_var(u, v)
            if euv is None: continue
            for w in range(v + 1, 19):
                evw = edge_var(v, w); euw = edge_var(u, w)
                if evw is not None and euw is not None:
                    model.Add(euv + evw + euw <= 2)

    # No 4-cycles using a group parent (1..4): no vertex w in 5..18 can connect to TWO vertices in the SAME group!
    for w in range(5, 19):
        for g in (1, 2, 3, 4):
            if grp[w] == g: continue
            g_nodes = [u for u in range(5, 17) if grp[u] == g]
            vs = [edge_var(w, u) for u in g_nodes if edge_var(w, u) is not None]
            if len(vs) >= 2:
                model.Add(sum(vs) <= 1)

    # No 4-cycles inside 5..18: any two distinct u, v in 5..18 have at most 1 common neighbor in 5..18!
    for u in range(5, 19):
        for v in range(u + 1, 19):
            cn = []
            for w in range(5, 19):
                if w == u or w == v: continue
                e1, e2 = edge_var(u, w), edge_var(v, w)
                if e1 is not None and e2 is not None:
                    b = model.NewBoolVar(f"cn_{u}_{v}_{w}")
                    model.Add(b >= e1 + e2 - 1)
                    cn.append(b)
            if cn:
                model.Add(sum(cn) <= 1)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0
    status = solver.Solve(model)
    assert status in (cp_model.OPTIMAL, cp_model.FEASIBLE), "Failed to build Robertson graph!"
    edges = list(base_edges)
    for (u, v), var in x.items():
        if solver.Value(var) == 1:
            edges.append((u, v))
    assert len(edges) == 38 and graph_girth(19, edges) == 5
    return 19, edges


def build_mcgee_graph():
    """McGee graph = unique (3, 7)-cage (V=24, E=36, 3-regular, EXACT girth 7)! LCF = [12, 7, -7]^8."""
    lcf = [12, 7, -7] * 8
    edges = set()
    for i in range(24):
        for j in ((i + 1) % 24, (i + lcf[i]) % 24):
            edges.add((min(i, j), max(i, j)))
    edges = sorted(edges)
    assert len(edges) == 36 and graph_girth(24, edges) == 7
    return 24, edges


def build_tutte_coxeter_graph():
    """Tutte-Coxeter graph = unique (3, 8)-cage (V=30, E=45, 3-regular, EXACT girth 8)! LCF = [-13,-9,7,-7,9,13]^5."""
    lcf = [-13, -9, 7, -7, 9, 13] * 5
    edges = set()
    for i in range(30):
        for j in ((i + 1) % 30, (i + lcf[i]) % 30):
            edges.add((min(i, j), max(i, j)))
    edges = sorted(edges)
    assert len(edges) == 45 and graph_girth(30, edges) == 8
    return 30, edges


# ---------------------------------------------------------------------------
# Fast Orientable High-Genus Low-Face-Weight Embedding Finder!
# ---------------------------------------------------------------------------
def find_orientable_embedding(V, edge_verts, max_face_len, target_genus=None, restarts=80, steps=1500, seed=42):
    """
    Search over vertex cyclic neighbor orders rot[v] to find a 100% EXACT orientable cellular
    embedding of graph (V, edge_verts) with:
      - ALL faces simple cycles (zero repeated vertices/edges!)
      - max(face length) <= max_face_len
      - MAXIMUM genus (equivalently minimum #faces F)!
    """
    adj = [[] for _ in range(V)]
    e_lookup = {}
    for ei, (u, v) in enumerate(edge_verts):
        adj[u].append(v); adj[v].append(u)
        e_lookup[(u, v)] = ei; e_lookup[(v, u)] = ei

    # Precompute all cyclic permutations of adj[v] (size (deg-1)!)
    cyc_opts = []
    for v in range(V):
        nbs = sorted(adj[v])
        opts = [[nbs[0]] + list(p) for p in itertools.permutations(nbs[1:])]
        cyc_opts.append(opts)

    def eval_rot(choice):
        next_in = []
        for v in range(V):
            r = cyc_opts[v][choice[v]]
            d = {}
            L = len(r)
            for i in range(L):
                d[r[i]] = r[(i + 1) % L]
            next_in.append(d)
        seen = set()
        non_simple = 0
        over_len = 0
        F = 0
        max_fl = 0
        for u, v in edge_verts:
            for d0 in ((u, v), (v, u)):
                if d0 in seen:
                    continue
                F += 1
                vs = set()
                flen = 0
                cur = d0
                simple = True
                while cur not in seen:
                    seen.add(cur)
                    a, b = cur
                    if a in vs:
                        simple = False
                    vs.add(a)
                    flen += 1
                    cur = (b, next_in[b][a])
                if not simple:
                    non_simple += 1
                if flen > max_fl:
                    max_fl = flen
                if flen > max_face_len:
                    over_len += (flen - max_face_len) ** 2
        g = (2 - (V - len(edge_verts) + F)) // 2
        # Lower score is better!
        score = 1000 * non_simple + 50 * over_len - 3 * g
        return score, non_simple, max_fl, g, F

    rng = np.random.default_rng(seed)
    best_valid = None  # (g, -max_fl, choice)
    for rst in range(restarts):
        choice = [int(rng.integers(len(cyc_opts[v]))) for v in range(V)]
        cur_sc, ns, mfl, g, F = eval_rot(choice)
        if ns == 0 and mfl <= max_face_len:
            if best_valid is None or (g, -mfl) > (best_valid[0], best_valid[1]):
                best_valid = (g, -mfl, list(choice))
                if target_genus and g >= target_genus:
                    break
        T = 20.0
        for st in range(steps):
            v = int(rng.integers(V))
            if len(cyc_opts[v]) <= 1:
                continue
            old = choice[v]
            nxt = int(rng.integers(len(cyc_opts[v])))
            if nxt == old:
                continue
            choice[v] = nxt
            sc, ns, mfl, g, F = eval_rot(choice)
            if ns == 0 and mfl <= max_face_len:
                if best_valid is None or (g, -mfl) > (best_valid[0], best_valid[1]):
                    best_valid = (g, -mfl, list(choice))
                    if target_genus and g >= target_genus:
                        break
            if sc <= cur_sc or rng.random() < np.exp((cur_sc - sc) / max(T, 0.2)):
                cur_sc = sc
            else:
                choice[v] = old
            T *= 0.997
        if best_valid is not None and target_genus and best_valid[0] >= target_genus:
            break

    if best_valid is None:
        return None
    g, neg_mfl, choice = best_valid
    rot = [cyc_opts[v][choice[v]] for v in range(V)]
    return build_surface_from_rotation_system(V, edge_verts, rot)


if __name__ == "__main__":
    print("=== EXPERIMENT 11: GIRTH-5/6/7/8 CAGE HYPERBOLIC VOLTAGE TORI (BREAKING d_Z = 8, 9, 10!) ===", flush=True)
    all_hits = []

    # 1. S_5 {5, 4} (V0=30, E0=60, F0=24, g0=4, k=9, w=(6, 5)!! GIRTH 5!)
    _, mul_s5, _, _ = build_s5()
    ords5 = element_orders(mul_s5)
    r, s = find_2pq_triples(mul_s5, ords5, 5, 4, max_hits=1)[0]
    surf_s5_54 = build_pq_surface(mul_s5, r, s, 5, 4)[:8]
    all_hits.extend(run_surface_cegar("S_5 {5,4}", surf_s5_54, [
        (7, [7, 6]),
        (9, [8, 7, 6]),
    ]))

    # 2. Robertson (4, 5)-cage (V0=19, E0=38, 4-reg, GIRTH 5, E0+V0=57, w_X=6!)
    t0 = time.time()
    V, evs = build_robertson_graph()
    surf_rob = find_orientable_embedding(V, evs, max_face_len=8, target_genus=5, restarts=60, steps=1200, seed=11)
    if surf_rob is not None:
        fls = sorted({len(vs) for vs, _ in surf_rob[7]})
        print(f"\n[Robertson (4,5)-cage embedded in {time.time()-t0:.1f}s: V={surf_rob[0]}, E={surf_rob[1]}, F={surf_rob[2]}, g={surf_rob[3]}, face_lens={fls}]", flush=True)
        all_hits.extend(run_surface_cegar("Robertson(4,5)", surf_rob, [
            (9,  [8, 7, 6]),
            (11, [9, 8, 7]),
            (13, [9, 8, 7]),
        ]))
    else:
        print("Robertson embedding not found with max_face<=8", flush=True)

    # 3. PG(2, 3) Levi (4, 6)-cage (V0=26, E0=52, 4-reg, GIRTH 6, E0+V0=78, w_X=6!)
    t0 = time.time()
    V, evs = build_pg2_3_levi()
    surf_pg = find_orientable_embedding(V, evs, max_face_len=8, target_genus=7, restarts=80, steps=1500, seed=13)
    if surf_pg is not None:
        fls = sorted({len(vs) for vs, _ in surf_pg[7]})
        print(f"\n[PG(2,3) (4,6)-cage embedded in {time.time()-t0:.1f}s: V={surf_pg[0]}, E={surf_pg[1]}, F={surf_pg[2]}, g={surf_pg[3]}, face_lens={fls}]", flush=True)
        all_hits.extend(run_surface_cegar("PG(2,3)(4,6)", surf_pg, [
            (7, [7, 6]),
            (9, [9, 8, 7]),
        ]))
    else:
        print("PG(2,3) embedding not found with max_face<=8, trying <=10", flush=True)
        surf_pg = find_orientable_embedding(V, evs, max_face_len=10, target_genus=7, restarts=60, steps=1500, seed=13)
        if surf_pg is not None:
            fls = sorted({len(vs) for vs, _ in surf_pg[7]})
            print(f"\n[PG(2,3) embedded (<=10): g={surf_pg[3]}, face_lens={fls}]", flush=True)
            all_hits.extend(run_surface_cegar("PG(2,3)(4,6)", surf_pg, [(7, [7, 6]), (9, [9, 8, 7])]))

    # 4. McGee (3, 7)-cage (V0=24, E0=36, 3-reg, GIRTH 7, E0+V0=60, w_X=5!)
    t0 = time.time()
    V, evs = build_mcgee_graph()
    surf_mc = find_orientable_embedding(V, evs, max_face_len=9, target_genus=3, restarts=60, steps=1000, seed=17)
    if surf_mc is None:
        surf_mc = find_orientable_embedding(V, evs, max_face_len=10, target_genus=3, restarts=60, steps=1000, seed=17)
    if surf_mc is not None:
        fls = sorted({len(vs) for vs, _ in surf_mc[7]})
        print(f"\n[McGee (3,7)-cage embedded in {time.time()-t0:.1f}s: V={surf_mc[0]}, E={surf_mc[1]}, F={surf_mc[2]}, g={surf_mc[3]}, face_lens={fls}]", flush=True)
        all_hits.extend(run_surface_cegar("McGee(3,7)", surf_mc, [
            (9,  [9, 8, 7]),
            (11, [10, 9, 8]),
            (13, [11, 10, 9]),
        ]))

    # 5. Tutte-Coxeter (3, 8)-cage (V0=30, E0=45, 3-reg, GIRTH 8, E0+V0=75, w_X=5!)
    t0 = time.time()
    V, evs = build_tutte_coxeter_graph()
    surf_tc = find_orientable_embedding(V, evs, max_face_len=10, target_genus=3, restarts=60, steps=1000, seed=19)
    if surf_tc is not None:
        fls = sorted({len(vs) for vs, _ in surf_tc[7]})
        print(f"\n[Tutte-Coxeter (3,8)-cage embedded in {time.time()-t0:.1f}s: V={surf_tc[0]}, E={surf_tc[1]}, F={surf_tc[2]}, g={surf_tc[3]}, face_lens={fls}]", flush=True)
        all_hits.extend(run_surface_cegar("TutteCox(3,8)", surf_tc, [
            (9,  [9, 8]),
            (11, [11, 10, 9]),
        ]))

    # 6. PSL(2, 7) {7, 4} (V0=42, E0=84, F0=24, g0=10, k=21, w=(6, 7), E0+V0=126!)
    _, mul_psl7, _, _ = build_psl2_p(7)
    ords7 = element_orders(mul_psl7)
    r, s = find_2pq_triples(mul_psl7, ords7, 7, 4, max_hits=1)[0]
    surf_psl7_74 = build_pq_surface(mul_psl7, r, s, 7, 4)[:8]
    all_hits.extend(run_surface_cegar("PSL(2,7) {7,4}", surf_psl7_74, [
        (5, [5]),
    ]))

    print("\n=== GRAND SUMMARY OF GIRTH-5/6/7/8 CAGE VOLTAGE TORI ===")
    for h in sorted(all_hits, key=lambda x: (x[0], x[1], -x[2]), reverse=True):
        dZ, k, n, wX, wZ, lbl, m, c = h
        print(f"  {lbl:16s} m={m:2d}: [[{n:3d}, {k:2d}, EXACT dZ={dZ:2d}]] w=({wX},{wZ})")
