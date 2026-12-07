"""
Experiment 12 (track_algebra_d8):
  1. Diagnose why S_5 {5,4} m=9 (n=810) returned PROVEN_INFEASIBLE for d_Z>=7.
  2. Test the Dyck {8, 3} regular map (V0=32, E0=48, F0=12, g0=3, k=7, w=(5,8), E0+V0=80, girth=6!)
     at m=7 (n=560) and m=9 (n=720) -> targeting EXACT d_Z = 8 or 9!!
  3. Test generalized regular maps of order 64..192 (especially {8, 3}, {7, 3}, {6, 4}, {8, 4}, {5, 4})
     and Q_4 {8, 4} at m=17 (n=816) and non-abelian/twisted L=2 voltage tori!
  4. Check EXACT d_Z = 8 breakthrough candidates!
"""
import os
import sys
import time
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from stage1_koszul_ccz_probe import css_logicals
from stage3b_nonabelian_lr_cayley_ccz import group_from_perms
from track_algebra_d8.exp1_hyperbolic_pq_sweep import (
    element_orders,
    find_2pq_triples,
    build_pq_surface,
    fast_2d_homological_systole,
)
from track_algebra_d8.exp7_hyperbolic_voltage_torus import (
    build_s5,
    orient_surface_consistently,
    integral_h1_basis_surface,
)
from track_algebra_d8.exp9_cegar_voltage_champions import (
    build_surface_from_rotation_system,
    build_q4_oct_surface,
    find_violating_cycles_3d,
    run_surface_cegar,
)
from track_algebra_d8.exp11_girth56_cage_voltage_tori import graph_girth


def build_dyck_83_surface():
    """
    Construct the EXACT Dyck {8, 3} regular map (V=32, E=48, F=12 octagons, g=3, k=7, w=(5,8), girth=6)!
    Using the exact quotient of Delta+(2, 8, 3) of order 96!
    Group of order 96 acting on 12 points (or 8 points? Wait: Dyck's group of order 96 =
    2-dimensional representation over F_3? No, over Z[i]/(2+2i) = Z_4[i]? Even easier:
    Dyck's 32-vertex graph has LCF = [5, -5, 13, -13]^8 (wait: let's verify!), and a
    100% EXACT {8, 3} embedding with 12 octagons!!).
    Actually, let's build the Dyck group of order 96 directly as a matrix/affine group:
    In GL(2, Z_4) or via the exact 3-regular Dyck graph LCF=[5,-5,13,-13]^8 with alternating
    cyclic orientations (Wait: LCF=[5,-5,13,-13]^8 has 2^32 orientations; with Z_8 symmetry
    only 2^4 = 16 orientations!!)!
    """
    # Dyck graph LCF = [5, -5, 13, -13]^8? Wait: check standard LCF of Dyck graph:
    # Standard Dyck LCF is [5, -5, 13, -13]^8 -> let's verify girth == 6 and 48 edges!
    for lcf_pat in ([5, -5, 13, -13], [5, -5, 9, -9], [5, -5, 11, -11], [7, -7, 13, -13]):
        lcf = lcf_pat * 8
        edges = set()
        for i in range(32):
            edges.add((min(i, (i + 1) % 32), max(i, (i + 1) % 32)))
            j = (i + lcf[i]) % 32
            edges.add((min(i, j), max(i, j)))
        edges = sorted(edges)
        if len(edges) == 48 and graph_girth(32, edges) == 6:
            # Find periodic (period 4) rotation system giving 12 octagons!
            adj = [[] for _ in range(32)]
            for u, v in edges:
                adj[u].append(v); adj[v].append(u)
            for bits in range(16):
                rot = []
                for v in range(32):
                    nbs = sorted(adj[v])
                    if (bits >> (v % 4)) & 1:
                        rot.append([nbs[0], nbs[2], nbs[1]])
                    else:
                        rot.append([nbs[0], nbs[1], nbs[2]])
                res = build_surface_from_rotation_system(32, edges, rot)
                if res is not None:
                    V, E, F, g, d1, d2, evs, fcyc = res
                    lens = {len(vs) for vs, _ in fcyc}
                    if lens == {8} and F == 12:
                        return res
            # Also try period 8 (256 configs)
            for bits in range(256):
                rot = []
                for v in range(32):
                    nbs = sorted(adj[v])
                    if (bits >> (v % 8)) & 1:
                        rot.append([nbs[0], nbs[2], nbs[1]])
                    else:
                        rot.append([nbs[0], nbs[1], nbs[2]])
                res = build_surface_from_rotation_system(32, edges, rot)
                if res is not None:
                    V, E, F, g, d1, d2, evs, fcyc = res
                    lens = {len(vs) for vs, _ in fcyc}
                    if lens == {8} and F == 12:
                        return res
    return None


def build_mobius_kantor_83():
    """Möbius-Kantor graph GP(8, 3): V=16, E=24, 3-reg, girth=6 -> exact {8, 3} with F=6 octagons, g=2, k=5, E0+V0=40!"""
    edges = []
    for i in range(8):
        edges.append((i, (i + 1) % 8))
        edges.append((i, 8 + i))
        edges.append((8 + i, 8 + (i + 3) % 8))
    edges = sorted({(min(u, v), max(u, v)) for u, v in edges})
    assert len(edges) == 24 and graph_girth(16, edges) == 6
    adj = [[] for _ in range(16)]
    for u, v in edges:
        adj[u].append(v); adj[v].append(u)
    for bits in range(16):
        rot = []
        for v in range(16):
            nbs = sorted(adj[v])
            bit = (bits >> ((v // 8) * 2 + (v % 2))) & 1
            rot.append([nbs[0], nbs[2], nbs[1]] if bit else [nbs[0], nbs[1], nbs[2]])
        res = build_surface_from_rotation_system(16, edges, rot)
        if res is not None:
            lens = {len(vs) for vs, _ in res[7]}
            if lens == {8} and res[2] == 6:
                return res
    return None


def build_nauru_surface():
    """Nauru graph GP(12, 5): V=24, E=36, 3-reg, girth=6, E0+V0=60! Search periodic rotations for max_face<=8 or 9."""
    edges = []
    for i in range(12):
        edges.append((i, (i + 1) % 12))
        edges.append((i, 12 + i))
        edges.append((12 + i, 12 + (i + 5) % 12))
    edges = sorted({(min(u, v), max(u, v)) for u, v in edges})
    assert len(edges) == 36 and graph_girth(24, edges) == 6
    adj = [[] for _ in range(24)]
    for u, v in edges:
        adj[u].append(v); adj[v].append(u)
    best = None
    # Try period 6 on outer and inner (2^12 = 4096 -> fast!)
    for bits in range(4096):
        rot = []
        for v in range(24):
            nbs = sorted(adj[v])
            idx = (v % 6) + (6 if v >= 12 else 0)
            rot.append([nbs[0], nbs[2], nbs[1]] if ((bits >> idx) & 1) else [nbs[0], nbs[1], nbs[2]])
        res = build_surface_from_rotation_system(24, edges, rot)
        if res is not None:
            mx = max(len(vs) for vs, _ in res[7])
            g = res[3]
            if mx <= 9 and g >= 3:
                if best is None or (g, -mx) > (best[3], -max(len(vs) for vs, _ in best[7])):
                    best = res
                    if mx <= 8 and g >= 4:
                        return best
    return best


def build_small_4reg_girth5_surfaces():
    """
    Search small non-abelian 4-regular Cayley / regular maps with {p, 4} (p=6,7,8), girth>=5,
    using finite groups of order 64..160!
    Specifically:
      - SmallGroup(96): Dyck {8, 3} AND {8, 4} / {6, 4}
      - Semidirect groups Z_p |x Z_4 (e.g. Z_13 |x Z_4 [52], Z_17 |x Z_4 [68], Z_29 |x Z_4 [116])
      - A_4 x Z_4? SL(2,3) x Z_2 [48], SL(2,3) x Z_3 [72], SL(2,3) x Z_4 [96], GL(2,3) x Z_2 [96],
        S_4 x Z_3 [72], S_4 x Z_4 [96], A_5 x Z_2 [120]!
    """
    from stage3c_clr_nonabelian_ccz import group_direct_product, group_cyclic
    from track_algebra_d8.exp7_hyperbolic_voltage_torus import build_s4, build_a5, build_gl2_3
    _, m_s4, _, _ = build_s4()
    _, m_a5, _, _ = build_a5()
    _, m_gl23, _, _ = build_gl2_3()
    _, m_z2, _ = group_cyclic(2)
    _, m_z3, _ = group_cyclic(3)
    _, m_z4, _ = group_cyclic(4)

    groups = [
        ("S_4xZ_3", group_direct_product(m_s4, m_z3)[1]),
        ("S_4xZ_4", group_direct_product(m_s4, m_z4)[1]),
        ("GL(2,3)xZ_2", group_direct_product(m_gl23, m_z2)[1]),
        ("A_5xZ_2", group_direct_product(m_a5, m_z2)[1]),
    ]
    found = []
    for gname, mul in groups:
        ords = element_orders(mul)
        for p, q in [(6, 4), (7, 4), (8, 4), (8, 3), (7, 3), (9, 3), (6, 5), (5, 4)]:
            triples = find_2pq_triples(mul, ords, p, q, max_hits=1)
            if not triples:
                continue
            r, s = triples[0]
            surf = build_pq_surface(mul, r, s, p, q)
            if surf is None:
                continue
            V, E, F, g, d1, d2, evs, fcyc, _ = surf
            d2s = fast_2d_homological_systole(V, E, d1, d2, evs)
            gr = graph_girth(V, evs)
            print(f"  MAP {gname:12s} {{{p},{q}}}: V={V:2d} E={E:2d} F={F:2d} g={g:2d} k={2*g+1:2d} E+V={E+V:3d} girth={gr} d2={d2s}", flush=True)
            if d2s >= 5 and E + V <= 110:
                found.append((f"{gname} {{{p},{q}}}", surf[:8], E + V, d2s, g))
    return found


if __name__ == "__main__":
    # 1. Debug S_5 {5,4} cuts
    print("=== 1. DEBUG S_5 {5,4} CUTS ===", flush=True)
    _, mul_s5, _, _ = build_s5()
    ords5 = element_orders(mul_s5)
    r, s = find_2pq_triples(mul_s5, ords5, 5, 4, max_hits=1)[0]
    V0, E0, F0, g0, d1, d2, evs, fcyc, _ = build_pq_surface(mul_s5, r, s, 5, 4)
    fcyc = orient_surface_consistently(V0, E0, F0, evs, fcyc)
    Zb = integral_h1_basis_surface(V0, E0, F0, evs, fcyc)
    _, _, _, LX2, _ = css_logicals(d1, d2.T)
    d0, viols = find_violating_cycles_3d(V0, E0, evs, np.zeros(E0, dtype=np.int64), 9, LX2, Zb, 7)
    print(f"  S_5 {{5,4}} c=0 exact dZ={d0}, #viols(<7)={len(viols)}, l_h dist={sorted({lh for lh,_ in viols})}", flush=True)
    # Check if any viol has l_h <= 2 or check sample h_vecs!
    for lh, hv in viols[:5]:
        print(f"    lh={lh}, h={hv.tolist()}", flush=True)

    # 2. Check Dyck {8,3}, Möbius-Kantor {8,3}, Nauru
    print("\n=== 2. HIGH-GIRTH CUBIC MAPS (Dyck, Mobius-Kantor, Nauru) ===", flush=True)
    all_hits = []
    surf_mk = build_mobius_kantor_83()
    if surf_mk:
        print(f"  Mobius-Kantor {{8,3}}: V={surf_mk[0]}, E={surf_mk[1]}, F={surf_mk[2]}, g={surf_mk[3]}, d2={fast_2d_homological_systole(surf_mk[0], surf_mk[1], surf_mk[4], surf_mk[5], surf_mk[6])}", flush=True)
        all_hits.extend(run_surface_cegar("MobiusKantor {8,3}", surf_mk, [
            (9, [9, 8, 7]),
            (11, [10, 9, 8]),
            (13, [10, 9, 8]),
            (15, [11, 10, 9, 8]),
        ]))

    surf_dyck = build_dyck_83_surface()
    if surf_dyck:
        print(f"  Dyck {{8,3}}: V={surf_dyck[0]}, E={surf_dyck[1]}, F={surf_dyck[2]}, g={surf_dyck[3]}, d2={fast_2d_homological_systole(surf_dyck[0], surf_dyck[1], surf_dyck[4], surf_dyck[5], surf_dyck[6])}", flush=True)
        all_hits.extend(run_surface_cegar("Dyck {8,3}", surf_dyck, [
            (7, [7, 6]),
            (9, [9, 8, 7]),
        ]))
    else:
        print("  Dyck {8,3} periodic embedding not found", flush=True)

    surf_nauru = build_nauru_surface()
    if surf_nauru:
        fls = sorted({len(vs) for vs, _ in surf_nauru[7]})
        print(f"  Nauru: V={surf_nauru[0]}, E={surf_nauru[1]}, F={surf_nauru[2]}, g={surf_nauru[3]}, faces={fls}, d2={fast_2d_homological_systole(surf_nauru[0], surf_nauru[1], surf_nauru[4], surf_nauru[5], surf_nauru[6])}", flush=True)
        all_hits.extend(run_surface_cegar("Nauru", surf_nauru, [
            (9, [9, 8, 7]),
            (11, [10, 9, 8]),
            (13, [10, 9, 8]),
        ]))

    # 3. Small group regular maps of order 72..120!
    print("\n=== 3. SMALL-GROUP REGULAR MAPS (order 72..120) ===", flush=True)
    maps = build_small_4reg_girth5_surfaces()
    for name, surf, ev_sum, d2s, g in maps:
        # Pick odd m <= 820 // ev_sum
        m_max = 820 // ev_sum
        m_list = [m for m in (7, 9, 11, 13, 15) if m <= m_max and m >= 7]
        if not m_list:
            continue
        m_targets = [(m, [min(m, 9), min(m, 8), 7, 6]) for m in m_list[-2:]]
        all_hits.extend(run_surface_cegar(name, surf, m_targets))

    # 4. Q_4 {8,4} at m=17 (n=816) -> test d_Z = 8!!
    surf_q4 = build_q4_oct_surface()
    if surf_q4:
        all_hits.extend(run_surface_cegar("Q_4 {8,4} m=17", surf_q4, [(17, [8, 7])]))

    print("\n=== GRAND SUMMARY EXP 12 ===")
    for h in sorted(all_hits, key=lambda x: (x[0], x[1], -x[2]), reverse=True):
        dZ, k, n, wX, wZ, lbl, m, c = h
        print(f"  {lbl:20s} m={m:2d}: [[{n:3d}, {k:2d}, EXACT dZ={dZ:2d}]] w=({wX},{wZ})")
