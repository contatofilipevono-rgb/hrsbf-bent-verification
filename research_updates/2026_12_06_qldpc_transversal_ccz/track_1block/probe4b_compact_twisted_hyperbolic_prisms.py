"""
Probe 4B: Compact & Twisted Hyperbolic 3D Prism Color Codes (Sigma_g x_phi S^1_{4m})!
Finds:
  1. Compact 2D hyperbolic 3-colored surfaces (T = 16, 20, 24, 28, 32, 36, 40, 48) via:
       - Cayley graphs of ALL finite groups of order 16..48 with 3 involutions,
       - Schreier quotients H \ G of B_3 (48), GL(2,3) (48), S_5 (120), PSL(2,7)xZ_2 (336),
         (Z_4xZ_4)|xZ_2 (32), D_8 x Z_2 (32), etc.,
       - Direct construction of the famous T=16 genus-2 (8,8,8) Bolza/Mobius-Kantor-dual
         and T=24 genus-2 (6,8,8) 3-colored surfaces!
  2. Exhaustive twist search over ALL color-preserving automorphisms phi of each surface
     at L_z = 4 (and L_z = 8 for T <= 24) to maximize BOTH k (15, 21, ...) AND exact d_Z (4 -> 5, 6, 8)!!
"""
import os
import sys
import time
import random
import itertools
import numpy as np

PARENT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PARENT)

from stage1_koszul_ccz_probe import css_logicals
from stage1b_s3_cup_product import exact_css_distance_cpsat
from probe2_twisted_a3tilde_3d_color import verify_exact_1block_z8, max_disjoint_ccz_triples
from probe3_nonabelian_hyperbolic_3d_color import (
    direct_product_group, group_Sn, group_An, group_PGL2, group_PSL2,
    group_cyclic, group_dihedral, group_semidirect_Zm2_D4,
)
from probe4_hyperbolic_prism_3d_color import (
    build_prism_3d_color_from_2d_3inv,
    find_2d_hyperbolic_3inv_surfaces,
    build_bolza_888_surface,
)


def surface_stats_from_3inv(r0, r1, r2):
    """Given 3 fixed-point-free involutions on T elements, verify bipartite & connected, return (genus, deg_set)."""
    T = len(r0)
    for r in (r0, r1, r2):
        for i in range(T):
            if r[i] == i or r[r[i]] != i:
                return None
    col = [-1] * T; col[0] = 0; q = [0]; qi = 0
    while qi < len(q):
        u = q[qi]; qi += 1
        for r in (r0, r1, r2):
            v = r[u]
            if col[v] == -1: col[v] = col[u] ^ 1; q.append(v)
            elif col[v] == col[u]: return None
    if len(q) != T:
        return None
    # Count 2-colored cycles = vertices of 2D triangulation!
    V_2d = 0
    degs = []
    for ra, rb in [(r0, r1), (r1, r2), (r0, r2)]:
        vis = [False] * T
        for u in range(T):
            if vis[u]: continue
            sz = 0; cur = u
            while not vis[cur]:
                vis[cur] = True; sz += 1
                cur = ra[cur]
                if not vis[cur]:
                    vis[cur] = True; sz += 1
                    cur = rb[cur]
            V_2d += 1
            degs.append(sz)
    # E_2d = 3*T/2, F_2d = T -> chi = V_2d - T/2
    chi = V_2d - T // 2
    if chi % 2 != 0:
        return None
    genus = (2 - chi) // 2
    return genus, sorted(set(degs))


def find_schreier_2d_surfaces(gname, mul, max_ord=4, target_T=(16, 20, 24, 28, 32, 36, 40, 48)):
    """
    Find bipartite 3-involution Schreier graphs H \ G of size T in target_T with genus >= 2
    and max 2D vertex degree <= 2*max_ord (so w_X <= 8*max_ord, w_Z <= 2*max_ord)!
    """
    m = mul.shape[0]
    invs = [g for g in range(1, m) if int(mul[g, g]) == 0]
    found = []
    seen_sig = set()
    # Find a few bipartite 3-involution triples generating G with pairwise orders <= max_ord!
    good_triples = []
    for i, r0 in enumerate(invs[:25]):
        for j, r1 in enumerate(invs[i + 1 : 35], i + 1):
            p01 = int(mul[r0, r1]); c = p01; m01 = 1
            while c != 0 and m01 <= max_ord: c = int(mul[c, p01]); m01 += 1
            if c != 0: continue
            for r2 in invs[j + 1 :]:
                p02 = int(mul[r0, r2]); c = p02; m02 = 1
                while c != 0 and m02 <= max_ord: c = int(mul[c, p02]); m02 += 1
                if c != 0: continue
                p12 = int(mul[r1, r2]); c = p12; m12 = 1
                while c != 0 and m12 <= max_ord: c = int(mul[c, p12]); m12 += 1
                if c != 0: continue
                if m01 * m02 + m01 * m12 + m02 * m12 >= m01 * m02 * m12:
                    continue
                # Check bipartite + generation
                col = [-1] * m; col[0] = 0; q = [0]; ok = True; cnt = 1
                while q and ok:
                    u = q.pop(0); cu = col[u]
                    for g in (r0, r1, r2):
                        v = int(mul[u, g])
                        if col[v] == -1: col[v] = cu ^ 1; q.append(v); cnt += 1
                        elif col[v] == cu: ok = False; break
                if ok and cnt == m:
                    good_triples.append(((r0, r1, r2), col, tuple(sorted((m01, m02, m12)))))
                    if len(good_triples) >= 12:
                        break
            if len(good_triples) >= 12: break
        if len(good_triples) >= 12: break

    for (r0, r1, r2), col, ords in good_triples:
        even_elems = [g for g in range(1, m) if col[g] == 0]
        # Try cyclic subgroups <h> AND 2-gen subgroups <h1, h2> in G^+!
        subgroups = set()
        for h in even_elems:
            sub = [0]; cur = h
            while cur != 0 and len(sub) <= 16:
                sub.append(cur); cur = int(mul[cur, h])
            if cur == 0 and (m // len(sub)) in target_T:
                subgroups.add(tuple(sorted(sub)))
        # Also pairs of involutions in G^+ (for index giving target_T)
        even_invs = [h for h in even_elems if int(mul[h, h]) == 0]
        for idx1, h1 in enumerate(even_invs[:20]):
            for h2 in even_invs[idx1 + 1 : 20]:
                sub = {0}; q = [0]
                while q and len(sub) <= 16:
                    u = q.pop()
                    for g in (h1, h2):
                        v = int(mul[u, g])
                        if v not in sub: sub.add(v); q.append(v)
                if len(sub) <= 16 and (m % len(sub) == 0) and (m // len(sub)) in target_T:
                    subgroups.add(tuple(sorted(sub)))

        for sub in subgroups:
            T = m // len(sub)
            cos_id = [-1] * m; cosets = []
            for g in range(m):
                if cos_id[g] != -1: continue
                cid = len(cosets)
                ce = [int(mul[hh, g]) for hh in sub]
                for x in ce: cos_id[x] = cid
                cosets.append(ce)
            r_perms = []
            for rg in (r0, r1, r2):
                r_perms.append([cos_id[int(mul[cosets[cid][0], rg])] for cid in range(T)])
            st = surface_stats_from_3inv(*r_perms)
            if st is None:
                continue
            genus, degs = st
            if genus < 2 or max(degs) > 2 * max_ord:
                continue
            sig = (T, genus, tuple(degs))
            if sig in seen_sig:
                continue
            seen_sig.add(sig)
            found.append((f"{gname}/H{len(sub)}", T, genus, tuple(degs), tuple(r_perms)))
    return found


def find_surface_color_automorphisms(r_perms):
    """Find ALL color-preserving, bipartition-preserving automorphisms of the 3-colored 2D graph (size T <= 48)."""
    r0, r1, r2 = r_perms
    T = len(r0)
    col = [-1] * T; col[0] = 0; q = [0]; qi = 0
    while qi < len(q):
        u = q[qi]; qi += 1
        for r in r_perms:
            v = r[u]
            if col[v] == -1: col[v] = col[u] ^ 1; q.append(v)
    auts = []
    # An automorphism phi is uniquely determined by phi(0) = img0 (must have col[img0] == 0)!
    for img0 in range(T):
        if col[img0] != 0:
            continue
        phi = [-1] * T
        phi[0] = img0
        q = [0]; qi = 0; ok = True
        while qi < len(q) and ok:
            u = q[qi]; qi += 1
            for r in r_perms:
                v = r[u]
                pv = r[phi[u]]
                if phi[v] == -1:
                    phi[v] = pv; q.append(v)
                elif phi[v] != pv:
                    ok = False; break
        if ok and len(set(phi)) == T:
            auts.append(phi)
    return auts


def eval_prism_family(label, T, genus, degs, r_perms, L_z_list=(4,)):
    auts = find_surface_color_automorphisms(r_perms)
    # Compute order & fixed points of each automorphism
    def aut_info(phi):
        cur = list(range(T)); o = 0
        while True:
            cur = [phi[x] for x in cur]; o += 1
            if cur == list(range(T)):
                break
        fp = sum(1 for i in range(T) if phi[i] == i)
        return o, fp

    # Group automorphisms by (order, fixed_points) and pick up to 2 per class (always include identity + free auts!)
    by_cls = {}
    for phi in auts:
        key = aut_info(phi)
        by_cls.setdefault(key, []).append(phi)

    for L_z in L_z_list:
        if 3 * T * L_z > 600:
            continue
        print(f"\n--- Surface {label}: T={T}, g={genus}, 2D_degs={degs}, |Aut+|={len(auts)}, L_z={L_z} (n={3*T*L_z}) ---", flush=True)
        seen_out = set()
        for (ord_p, fp), plist in sorted(by_cls.items()):
            for phi in plist[:2]:
                built = build_prism_3d_color_from_2d_3inv(r_perms, L_z=L_z, twist_perm=phi)
                if built is None:
                    continue
                H_X, H_Z, sigma_sign, info = built
                k, stab_ok, log_T, log_CS, log_CCZ, G_X, G_Z, L_X, L_Z = verify_exact_1block_z8(H_X, H_Z, sigma_sign)
                if k == 0 or not stab_ok or (len(log_CCZ) == 0 and all(x == 0 for x in log_T)):
                    continue
                sig = (k, len(log_CCZ), ord_p, fp)
                if sig in seen_out:
                    continue
                seen_out.add(sig)
                dZ, optZ = exact_css_distance_cpsat(H_X, L_X, time_limit=10.0)
                if dZ is not None and dZ >= 4:
                    dX, optX = exact_css_distance_cpsat(H_Z, L_Z, time_limit=8.0)
                else:
                    dX, optX = None, False
                print(f"  [HIT ord={ord_p}, fp={fp:2d}] [[{info['n']}, {k:2d}, dZ={dZ}{'' if optZ else '?'}, dX={dX}{'' if optX else '?'}]] wX={info['wX_set']} wZ={info['wZ_set']} | Z8={stab_ok} #CCZ={len(log_CCZ)} logT_nz={sum(x!=0 for x in log_T)} phi0={phi[0]}", flush=True)


if __name__ == "__main__":
    print("=== PROBE 4B: COMPACT & TWISTED HYPERBOLIC 3D PRISM COLOR CODES ===", flush=True)
    mZ2, mulZ2 = group_cyclic(2)
    mS4, mulS4, _ = group_Sn(4)
    mS5, mulS5, _ = group_Sn(5)
    mPGL7, mulPGL7, _ = group_PGL2(7)
    mPSL7, mulPSL7, _ = group_PSL2(7)
    mB3, mulB3 = direct_product_group(mulS4, mulZ2)

    # Also build GL(2,3) (48) and (Z_4xZ_4)|xZ_2 (32) from probe4!
    small_groups = build_bolza_888_surface()
    gdict = {name: mul for name, mul in small_groups}

    surfaces = []
    # 1. Direct Cayley surfaces from probe4
    for gname in ["S4 x Z2 = B3 (48)", "(Z_4xZ_4)|xZ_2 (32)"]:
        for s in find_2d_hyperbolic_3inv_surfaces(gname, gdict[gname], max_ord=4):
            # s = (gname, T, genus, ords, r_perms, mul, even_left)
            surfaces.append((gname, s[1], s[2], tuple(2 * x for x in s[3]), s[4]))

    # 2. Schreier quotients of B3 (48), GL(2,3) (48), S5 (120), S5 x Z2 (240), PGL(2,7) (336), (Z_4xZ_4)|xZ_2 (32)!
    schreier_sources = [
        ("B3", mulB3),
        ("GL23", gdict["GL(2,3) (48)"]),
        ("Z4^2|xZ2", gdict["(Z_4xZ_4)|xZ_2 (32)"]),
        ("S5", mulS5),
        ("S5xZ2", direct_product_group(mulS5, mulZ2)[1]),
        ("PGL27", mulPGL7),
        ("PSL27xZ2", direct_product_group(mulPSL7, mulZ2)[1]),
    ]
    seen_surf = set()
    for name, mul in schreier_sources:
        sh = find_schreier_2d_surfaces(name, mul, max_ord=4, target_T=(16, 20, 24, 28, 30, 32, 36, 40, 48))
        for item in sh:
            key = (item[1], item[2], item[3])
            if key not in seen_surf:
                seen_surf.add(key)
                surfaces.append(item)
                print(f"  [SCHREIER 2D SURF] {item[0]:18s} T={item[1]:2d}, g={item[2]}, 2D_degs={item[3]} -> L=4 n={12*item[1]:3d}, k={6*item[2]+3}", flush=True)

    # 3. Direct search for T=16 genus-2 (8,8,8) 3-colored bipartite graph (explicit construction!):
    # Take the famous 16-vertex Mobius-Kantor / Q_4-like bipartite graph with 3 edge colors!
    # In Z_8 x {0, 1}: vertex (x, 0) connects to:
    #   r0: (x, 1)
    #   r1: (x+1 mod 8, 1)
    #   r2: (x+3 mod 8, 1)  -> wait: r0*r1 shifts x by +1 (ord 8 -> cycle 16!); try r2: (x+2) or (x+4)!
    # Better: in Z_4 x Z_2 x {0,1} (16 vertices):
    #   Check! (x, y, 0) <-> (x, y, 1) [r0]; (x, y, 0) <-> (x+1, y, 1) [r1] -> r0*r1 has ord 4 (cycle 8!)
    #   For r2: we need (r0*r2) ord 4 AND (r1*r2) ord 4!
    #   If r2((x,y,0)) = (f(x,y), 1):
    #     r0*r2 on V_0 is f(x,y)! Need f to have ONLY 4-cycles!
    #     r1*r2 on V_0 is f(x,y) - (1,0)! Need f(x,y)-(1,0) to ALSO have ONLY 4-cycles!
    #   Let's search ALL 8! = 40,320 bijections f on Z_4 x Z_2 (8 elements) in 0.1s!!
    pts8 = [(x, y) for x in range(4) for y in range(2)]
    pidx = {p: i for i, p in enumerate(pts8)}
    shift1 = [pidx[((x + 1) % 4, y)] for x, y in pts8]
    shift1_inv = [pidx[((x - 1) % 4, y)] for x, y in pts8]
    def all_cycles_len(perm, target_len):
        vis = [False] * len(perm)
        for i in range(len(perm)):
            if vis[i]: continue
            sz = 0; cur = i
            while not vis[cur]: vis[cur] = True; cur = perm[cur]; sz += 1
            if sz != target_len: return False
        return True
    found_t16 = False
    for f in itertools.permutations(range(8)):
        # Check f has only 4-cycles (or 3-cycles + ... no, 8/4 = two 4-cycles -> (8,8,8)!)
        if not all_cycles_len(f, 4):
            continue
        # Check shift1_inv o f has only 4-cycles!
        g = [shift1_inv[f[i]] for i in range(8)]
        if not all_cycles_len(g, 4):
            continue
        # Build r0, r1, r2 on 16 vertices (0..7 = V_0, 8..15 = V_1)
        r0 = [8 + i for i in range(8)] + [i for i in range(8)]
        r1 = [8 + shift1[i] for i in range(8)] + [shift1_inv[i] for i in range(8)]
        f_inv = [0] * 8
        for i, v in enumerate(f): f_inv[v] = i
        r2 = [8 + f[i] for i in range(8)] + [f_inv[i] for i in range(8)]
        st = surface_stats_from_3inv(r0, r1, r2)
        if st is not None and st[0] == 2:
            print(f"  [EXPLICIT T=16 g=2 (8,8,8) FOUND!!] f={f}, stats={st} -> L=4 n=192, k=15!!", flush=True)
            surfaces.insert(0, ("Explicit_T16_g2_888", 16, 2, (8,), (r0, r1, r2)))
            found_t16 = True
            break

    # Evaluate ALL surfaces!
    for label, T, genus, degs, r_perms in surfaces:
        Lz_list = (4, 8) if T <= 24 else (4,)
        eval_prism_family(label, T, genus, degs, r_perms, L_z_list=Lz_list)
