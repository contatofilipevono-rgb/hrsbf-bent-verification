"""
Experiment 5 (track_algebra_d8):
  Part A: Targeted Abelian Covers of PGL(2,11) {5, 3, 4} ([[165, 10, dZ=3]], w=(6,5))!
          Find ALL homology classes of short cycles (len 3, 4, 5) in H_1(M_3; F_2)
          and test if ANY Z_2, Z_2^2, or Z_3 cover kills all length <= 5 cycles!
  Part B: Deep Hunt on High-Systole Twisted {p, q} Mapping Tori (including A_6, S_5,
          PSL(2,7), PGL(2,7), PSL(2,8), PSL(2,11), PGL(2,9), S_6, PSL(2,7)xZ_2,
          PSL(2,7)xZ_3) with ALL twists h (especially odd-order 3, 5, 7, 9, 11!),
          lowering k filter to >= 3 and max_n up to 840, AND inspecting exact d_Z^(2)
          and why PGL(2,7) {8,3}#1 (d_Z^(2)=12) and PSL(2,8) {7,3}/{9,3} behaved as they did!
"""
import os
import sys
import time
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from stage1_koszul_ccz_probe import gf2_rref, gf2_nullspace, css_logicals
from stage1b_s3_cup_product import exact_css_distance_cpsat
from stage3b_nonabelian_lr_cayley_ccz import group_from_perms
from stage3c_clr_nonabelian_ccz import group_direct_product, group_cyclic
from track_algebra_d8.exp1_hyperbolic_pq_sweep import (
    build_psl2_p,
    build_pgl2_p,
    build_psl2_8,
    build_pgl2_9,
    build_s6,
    element_orders,
    find_2pq_triples,
    build_pq_surface,
    bfs_vertex_dists,
    fast_2d_homological_systole,
    build_mapping_torus_3d_pq,
    fast_3d_homological_systole,
    verify_general_prism_cup_3d,
)
from track_algebra_d8.exp2_honeycomb_534_and_tricycle import build_a6, find_534_quotients
from track_algebra_d8.exp3_534_covers_and_cup import (
    build_534_full,
    build_matrices_from_complex,
    exact_1systole_all_verts,
    verify_polyhedral_cup_3d,
    voltage_lift_z2r,
    count_connectivity,
    max_disjoint_ccz_greedy,
)


def analyze_short_cycles_534():
    print("=== PART A: SHORT-CYCLE HOMOLOGY AUDIT OF PGL(2,11) {5, 3, 4} ===", flush=True)
    m, mul, inv, _ = build_pgl2_p(11)
    ords = element_orders(mul)
    hits = find_534_quotients(mul, ords, max_hits=3)
    for hidx, (a, b, c) in enumerate(hits):
        V, E, F, C, evs, fcyc, cfac = build_534_full(mul, a, b, c)
        HX, HZ, MZ = build_matrices_from_complex(V, E, F, C, evs, fcyc, cfac)
        k, GX, GZ, LX, LZ = css_logicals(HX, HZ)
        # Enumerate ALL simple cycles of length 3, 4, 5 in the 1-skeleton and record their F_2 homology classes!
        adj = [[] for _ in range(V)]
        e_map = {}
        for ei, (u, v) in enumerate(evs):
            adj[u].append((v, ei))
            adj[v].append((u, ei))
            e_map[(u, v)] = ei
            e_map[(v, u)] = ei
        lx_mask = [sum((int(LX[r, q]) << r) for r in range(k)) for q in range(E)]

        cls_by_len = {3: set(), 4: set(), 5: set()}
        # Length 3: u < v < w all mutually adjacent
        for u in range(V):
            for v, e1 in adj[u]:
                if v <= u: continue
                for w, e2 in adj[v]:
                    if w <= v: continue
                    if (u, w) in e_map:
                        e3 = e_map[(u, w)]
                        hm = lx_mask[e1] ^ lx_mask[e2] ^ lx_mask[e3]
                        if hm != 0:
                            cls_by_len[3].add(hm)
        # Length 4: u < v, w, x
        for u in range(V):
            for v, e1 in adj[u]:
                if v <= u: continue
                for w, e2 in adj[v]:
                    if w <= u or w == u: continue
                    for x, e3 in adj[w]:
                        if x <= v or x == u or x == v: continue
                        if (u, x) in e_map:
                            e4 = e_map[(u, x)]
                            hm = lx_mask[e1] ^ lx_mask[e2] ^ lx_mask[e3] ^ lx_mask[e4]
                            if hm != 0:
                                cls_by_len[4].add(hm)
        # Length 5: non-trivial 5-cycles (excluding pentagon boundaries, which have hm==0!)
        for u in range(V):
            for v, e1 in adj[u]:
                if v <= u: continue
                for w, e2 in adj[v]:
                    if w <= u: continue
                    for x, e3 in adj[w]:
                        if x <= u or x == v: continue
                        for y, e4 in adj[x]:
                            if y <= v or y == w or y == u: continue
                            if (u, y) in e_map:
                                e5 = e_map[(u, y)]
                                hm = lx_mask[e1] ^ lx_mask[e2] ^ lx_mask[e3] ^ lx_mask[e4] ^ lx_mask[e5]
                                if hm != 0:
                                    cls_by_len[5].add(hm)

        print(
            f"  Quotient #{hidx}: k={k}, #distinct nontrivial homology classes: "
            f"len3={len(cls_by_len[3])}, len4={len(cls_by_len[4])}, len5={len(cls_by_len[5])}",
            flush=True,
        )
        # Check if ANY single Z_2 cocycle (1..2^k-1) hits ALL len3 classes (making d_Z >= 4 in 2-fold cover!)
        c3 = list(cls_by_len[3])
        c34 = list(cls_by_len[3] | cls_by_len[4])
        c345 = list(cls_by_len[3] | cls_by_len[4] | cls_by_len[5])

        def pop_parity(x):
            return bin(x).count("1") & 1

        kill3_z2 = [a for a in range(1, 1 << k) if all(pop_parity(a & v) == 1 for v in c3)]
        kill34_z2 = [a for a in kill3_z2 if all(pop_parity(a & v) == 1 for v in c34)]
        kill345_z2 = [a for a in kill34_z2 if all(pop_parity(a & v) == 1 for v in c345)]
        print(f"    Z_2 (2-fold, n=330) kills: all3={len(kill3_z2)}, all34={len(kill34_z2)}, all345={len(kill345_z2)}", flush=True)

        # Check Z_2^2 (4-fold, n=660): pair (a1, a2) kills all c if for every v in c, (a1.v, a2.v) != (0, 0)!
        # Fast search: for each a1 in 1..2^k-1, collect remaining classes rem = [v in c345 if pop_parity(a1&v)==0]
        # and check if any a2 hits all rem!
        if hidx == 0:
            best_z22 = []
            for a1 in range(1, 1 << k):
                rem3 = [v for v in c3 if pop_parity(a1 & v) == 0]
                if not rem3:
                    continue
                # Quick check for a2 killing all rem3 (and ideally rem34 / rem345)
                rem34 = [v for v in c34 if pop_parity(a1 & v) == 0]
                rem345 = [v for v in c345 if pop_parity(a1 & v) == 0]
                for a2 in range(a1 + 1, 1 << k):
                    if all(pop_parity(a2 & v) == 1 for v in rem3):
                        k34 = all(pop_parity(a2 & v) == 1 for v in rem34)
                        k345 = k34 and all(pop_parity(a2 & v) == 1 for v in rem345)
                        best_z22.append((int(k345), int(k34), a1, a2))
                        if k345:
                            break
                if best_z22 and best_z22[-1][0] == 1:
                    break
            best_z22.sort(reverse=True)
            print(f"    Z_2^2 (4-fold, n=660) killing all3 hits: {len(best_z22)}, best=(k345,k34)={best_z22[:3]}", flush=True)
            # Test the best Z_2 and Z_2^2 covers explicitly!
            if kill3_z2:
                am = kill3_z2[0]
                coeffs = [(am >> r) & 1 for r in range(k)]
                alpha = (np.array(coeffs, dtype=np.uint8) @ LX) & 1
                V2, E2, F2, C2, ev2, fc2, cf2 = voltage_lift_z2r(V, E, F, C, evs, fcyc, cfac, [alpha])
                HX2, HZ2, MZ2 = build_matrices_from_complex(V2, E2, F2, C2, ev2, fc2, cf2)
                k2, GX2, GZ2, LX2, LZ2 = css_logicals(HX2, HZ2)
                dZ2 = exact_1systole_all_verts(V2, ev2, LX2)
                cup2 = verify_polyhedral_cup_3d(V2, ev2, fc2, cf2, GX2, LX2, full_stab=False)
                print(f"    -> BEST TARGETED 2-FOLD: [[{E2}, {k2}, EXACT dZ={dZ2}]] w=(6,5) | cup={cup2[0]}", flush=True)
            if best_z22:
                _, _, a1, a2 = best_z22[0]
                al1 = (np.array([(a1 >> r) & 1 for r in range(k)], dtype=np.uint8) @ LX) & 1
                al2 = (np.array([(a2 >> r) & 1 for r in range(k)], dtype=np.uint8) @ LX) & 1
                V4, E4, F4, C4, ev4, fc4, cf4 = voltage_lift_z2r(V, E, F, C, evs, fcyc, cfac, [al1, al2])
                HX4, HZ4, MZ4 = build_matrices_from_complex(V4, E4, F4, C4, ev4, fc4, cf4)
                k4, GX4, GZ4, LX4, LZ4 = css_logicals(HX4, HZ4)
                dZ4 = exact_1systole_all_verts(V4, ev4, LX4)
                cup4 = verify_polyhedral_cup_3d(V4, ev4, fc4, cf4, GX4, LX4, full_stab=False)
                if cup4[0] == "OK":
                    T4 = cup4[3]
                    nd4, _ = max_disjoint_ccz_greedy(T4)
                    print(f"    -> BEST TARGETED 4-FOLD: [[{E4}, {k4}, EXACT dZ={dZ4}]] w=(6,5) | CUP=OK T_nnz={int(T4.sum())} disj>={nd4}", flush=True)
                else:
                    print(f"    -> BEST TARGETED 4-FOLD: [[{E4}, {k4}, EXACT dZ={dZ4}]] w=(6,5) | cup={cup4[:3]}", flush=True)


def deep_hyperbolic_mapping_torus_hunt():
    print("\n=== PART B: DEEP HUNT ON HIGH-SYSTOLE TWISTED {p,q} MAPPING TORI (d_Z >= 6..12, k >= 3..30) ===", flush=True)
    # Build extra groups!
    _, m_psl7, _, _ = build_psl2_p(7)
    _, m_z2, _ = group_cyclic(2)
    _, m_z3, _ = group_cyclic(3)
    _, m_psl7_z2, _ = group_direct_product(m_psl7, m_z2)
    _, m_psl7_z3, _ = group_direct_product(m_psl7, m_z3)
    m_s5, mul_s5, _, _ = group_from_perms([(1, 0, 2, 3, 4), (1, 2, 3, 4, 0)], 5)
    _, m_s5_z3, _ = group_direct_product(mul_s5, m_z3)

    targets = [
        ("PSL(2,7)", m_psl7, [(7, 3), (7, 4), (6, 4)], (2, 3, 4, 5)),
        ("PGL(2,7)", build_pgl2_p(7)[1], [(6, 4), (8, 4), (8, 3), (7, 4)], (1, 2, 3)),
        ("PSL(2,7)xZ2", m_psl7_z2, [(7, 3), (8, 3), (6, 4), (7, 4), (8, 4)], (1, 2, 3)),
        ("A_6", build_a6()[1], [(5, 4), (5, 5), (4, 5)], (1, 2, 3)),
        ("S_5xZ3", m_s5_z3, [(6, 4), (5, 4), (6, 5), (5, 5), (4, 5), (4, 6)], (1, 2, 3)),
        ("PSL(2,8)", build_psl2_8()[1], [(7, 3), (9, 3)], (1, 2)),
        ("PSL(2,7)xZ3", m_psl7_z3, [(7, 3), (6, 4), (7, 4), (9, 3)], (1, 2)),
        ("PSL(2,11)", build_psl2_p(11)[1], [(5, 5), (6, 5), (5, 6)], (1, 2)),
        ("PGL(2,9)", build_pgl2_9()[1], [(8, 4), (8, 3), (10, 3), (6, 4), (5, 4)], (1, 2)),
        ("S_6", build_s6()[1], [(6, 5), (5, 4), (6, 4), (4, 5), (4, 6)], (1, 2)),
    ]

    champs = []
    for gname, mul, pq_list, L_list in targets:
        m = mul.shape[0]
        ords = element_orders(mul)
        inv = np.zeros(m, dtype=np.int32)
        for x in range(m):
            inv[x] = int(np.where(mul[x] == 0)[0][0])
        # Conjugacy class reps of h (include h=0 for untwisted at L>=6 if applicable, else h>=1)
        seen_c = set()
        h_reps = [0]
        for h in range(1, m):
            if h in seen_c:
                continue
            h_reps.append(h)
            for x in range(m):
                seen_c.add(int(mul[mul[x, h], inv[x]]))

        for p, q in pq_list:
            wX, wZ = q + 2, max(4, p)
            triples = find_2pq_triples(mul, ords, p, q, max_hits=3)
            for tidx, (r, s) in enumerate(triples):
                surf = build_pq_surface(mul, r, s, p, q)
                if surf is None:
                    continue
                V, E, F, g, d1, d2, evs, fcyc, maps = surf
                d2_sys = fast_2d_homological_systole(V, E, d1, d2, evs)
                if d2_sys < 6:
                    continue
                dist = bfs_vertex_dists(V, evs)
                v_cos, v_map, e_cos, e_map, f_cos, f_map = maps
                print(
                    f"  {gname:12s} {{{p},{q}}}#{tidx}: V={V} E={E} F={F} g={g} k2={2*g} d2={d2_sys} w=({wX},{wZ})",
                    flush=True,
                )
                for L in L_list:
                    n = L * (E + V)
                    if n > 850:
                        continue
                    hits_L = []
                    for h in h_reps:
                        if h == 0 and L < 6:
                            continue
                        ord_h = int(ords[h])
                        if h == 0:
                            phi_v = list(range(V))
                            phi_e = list(range(E))
                        else:
                            phi_v = [v_map[int(mul[h, vc[0]])] for vc in v_cos]
                            phi_e = [e_map[int(mul[h, ec[0]])] for ec in e_cos]
                        if L == 1 and any(phi_v[v] == v for v in range(V)):
                            continue
                        # Wrap lower bound
                        min_wrap = 999
                        cur_v = list(range(V))
                        for t in range(1, min(d2_sys + 1, 15)):
                            cur_v = [phi_v[x] for x in cur_v]
                            d_shift = min(int(dist[v, cur_v[v]]) for v in range(V))
                            if t * L + d_shift < min_wrap:
                                min_wrap = t * L + d_shift
                            if d_shift == 0:
                                break
                        if min_wrap < 6:
                            continue
                        HX, HZ = build_mapping_torus_3d_pq(V, E, F, evs, fcyc, L, phi_v, phi_e)
                        k, dZ, LX, LZ, GX = fast_3d_homological_systole(V, E, L, HX, HZ, evs, phi_v)
                        if k >= 3 and dZ >= 6:
                            hits_L.append((dZ, k, ord_h % 2, ord_h, h, phi_v, phi_e, GX, LX))
                    hits_L.sort(key=lambda x: (x[2], x[0], x[1]), reverse=True)
                    shown = set()
                    for dZ, k, is_odd, ord_h, h, phi_v, phi_e, GX, LX in hits_L:
                        if (dZ, k, is_odd) in shown:
                            continue
                        shown.add((dZ, k, is_odd))
                        cup = verify_general_prism_cup_3d(V, E, F, evs, fcyc, L, phi_v, phi_e, GX, LX, full_stab=False)
                        if cup and cup[0] == "OK" and cup[1] > 0:
                            print(
                                f"    *** L={L} h={h:3d}(o={ord_h:2d}): [[{n:3d}, {k:2d}, EXACT dZ={dZ:2d}]] w=({wX},{wZ}) | CUP=OK T_nnz={cup[1]} rk={cup[2]}",
                                flush=True,
                            )
                            champs.append((dZ, k, -n, gname, p, q, tidx, L, h, ord_h, n, wX, wZ, cup[1], cup[2]))
                        if len(shown) >= 5:
                            break
    print(f"\n=== TOP HYPERBOLIC MAPPING TORUS CHAMPIONS ({len(champs)} total) ===")
    for c in sorted(champs, reverse=True)[:25]:
        dZ, k, _, gname, p, q, tidx, L, h, ord_h, n, wX, wZ, tnnz, mrk = c
        print(
            f"  {gname:12s} {{{p},{q}}}#{tidx} L={L} h={h:3d}(o={ord_h:2d}): [[{n:3d}, {k:2d}, EXACT dZ={dZ:2d}]] w=({wX},{wZ}) | T_nnz={tnnz} rk={mrk}"
        )


if __name__ == "__main__":
    analyze_short_cycles_534()
    deep_hyperbolic_mapping_torus_hunt()
