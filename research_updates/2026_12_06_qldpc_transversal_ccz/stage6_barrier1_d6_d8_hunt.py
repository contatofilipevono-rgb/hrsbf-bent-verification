"""
Stage 6 (BARRIER 1 ATTACK): Hunting d_Z >= 6 (and d_Z >= 7, 8!) CONNECTED
Non-Abelian CLR 3D Cubical qLDPC Codes (w_X <= 8, w_Z = 4, single-shot weight-6 metachecks!)
+ High-Rate (2, 1, 1) and (2, 2, 1) Codes on Larger Non-Abelian Groups:
  - SL(2, 3) x Z_7 (order 168, center Z_14) -> |V|=84..168, w=(8,4)
  - (Z_11 |x Z_5) x Z_7? -> (Z_13 |x Z_3) x Z_5 (order 195), (Z_7 |x Z_3) x Z_7 (order 147)
  - Heis(Z_5) [125], SL(2, 3) x Z_5 [120] targeting girth >= 6!
  - Q_16 x Z_5 [80], Q_16 x Z_7 [112] (generalized quaternion Q_16 has order-8 elements!)
  - SL(2, 5) [120] x Z_7? Wait: use Z_5-twisted or central Z_2? No, SL(2,5) has center Z_2;
    SL(2,3) x Z_7 has center Z_14 (elements of order 7 and 14!!)!
  - Also test 2D Hyperbolic {4, 5} & {4, 6} quadrangulations x S^1_L!
"""
import time
import numpy as np
from stage1_koszul_ccz_probe import gf2_rref, gf2_nullspace, css_logicals
from stage1b_s3_cup_product import exact_css_distance_cpsat
from stage3b_nonabelian_lr_cayley_ccz import group_semidirect, group_sl2_f3
from stage3c_clr_nonabelian_ccz import (
    group_direct_product,
    group_cyclic,
    group_heisenberg,
    group_center,
)
from stage4b_fast_clr_d5_d6 import (
    elem_order,
    extract_connected_component_subcomplex,
    certify_connected_component,
)
from stage4_connected_nonabelian_champions import num_connected_components


def group_gen_quaternion(n):
    """Generalized quaternion (dicyclic) group Q_{4n} of order 4n (a^{2n}=1, x^2=a^n, x a x^-1 = a^-1). Center = {1, a^n}."""
    m = 4 * n
    # Element (i, j): a^i * x^j, i in 0..2n-1, j in {0, 1}
    mul = np.zeros((m, m), dtype=np.int32)
    inv = np.zeros(m, dtype=np.int32)
    for i1 in range(2 * n):
        for j1 in range(2):
            u = i1 * 2 + j1
            for i2 in range(2 * n):
                for j2 in range(2):
                    v = i2 * 2 + j2
                    if j1 == 0:
                        i3 = (i1 + i2) % (2 * n)
                        j3 = j2
                    else:
                        if j2 == 0:
                            i3 = (i1 - i2) % (2 * n)
                            j3 = 1
                        else:
                            i3 = (i1 - i2 + n) % (2 * n)
                            j3 = 0
                    w = i3 * 2 + j3
                    mul[u, v] = w
                    if w == 0:
                        inv[u] = v
    return m, mul, inv


def build_actions(mul, inv, A, B, C):
    acts = []
    for p, a in enumerate(A):
        acts.append((0, p, +1, mul[a, :]))
        acts.append((0, p, -1, mul[inv[a], :]))
    for q, b in enumerate(B):
        acts.append((1, q, +1, mul[:, b]))
        acts.append((1, q, -1, mul[:, inv[b]]))
    for t, c in enumerate(C):
        acts.append((2, t, +1, mul[:, c]))
        acts.append((2, t, -1, mul[:, inv[c]]))
    return acts


def exact_noncomm_girth_6_prefilter_g0(mul, inv, A, B, C):
    """
    Ultra-fast g=0 prefilter rejecting any non-square cycle of length 1, 2, 3, 4, OR 5!
    Returns True only if NO non-square cycle of length <= 5 starts at vertex 0.
    """
    acts = build_actions(mul, inv, A, B, C)
    na = len(acts)
    # BFS / DFS of depth 5 from 0 tracking (vertex, last_action, path_types)
    # Length 1..4 first
    for i in range(na):
        p1 = int(acts[i][3][0])
        if p1 == 0: return False
        for j in range(na):
            if j == (i ^ 1): continue
            p2 = int(acts[j][3][p1])
            if p2 == 0: return False
            for l in range(na):
                if l == (j ^ 1): continue
                p3 = int(acts[l][3][p2])
                if p3 == 0 and i != (l ^ 1): return False
                for r in range(na):
                    if r == (l ^ 1): continue
                    p4 = int(acts[r][3][p3])
                    if p4 == 0:
                        if i == (r ^ 1): continue
                        if l == (i ^ 1) and r == (j ^ 1) and acts[i][0] != acts[j][0]:
                            continue  # commutator square
                        return False
                    # Length 5: non-backtracking 5-cycle!
                    # (Notice: a 5-cycle can NEVER be a single commutator square, nor a sum of squares since squares have even length!)
                    # Wait: in a cubical complex, EVERY Z-stabilizer has EVEN weight (sum of weight-4 squares = even weight!!),
                    # so EVERY odd-length cycle (length 3, 5, 7...) in ker(H_X) is AUTOMATICALLY NON-TRIVIAL!
                    # Wait: skip if path contains a backtracking stub or goes back through 0!
                    for s in range(na):
                        if s == (r ^ 1) or i == (s ^ 1): continue
                        if int(acts[s][3][p4]) == 0:
                            # Make sure no 4-step prefix was a square returning to 0 (already handled since p4 != 0!)
                            return False
    return True


def exact_noncomm_girth_6_all_verts(mul, inv, A, B, C):
    """
    EXACT verification across ALL m vertices that there are ZERO cycles of length 1, 2, 3,
    ZERO non-square 4-cycles, and ZERO 5-cycles!
    MATHEMATICAL THEOREM:
      In any cubical complex where every Z-stabilizer is a sum of weight-4 squares (hence even weight):
      - Zero 1-, 2-, 3-cycles + zero non-square 4-cycles => zero weight <= 4 logical Z errors.
      - Zero 5-cycles (and zero 2-, 3-cycles, so no disconnected 2+3 union!) => zero weight-5 logical Z errors!
      THEREFORE: passing this check is a 100% MATHEMATICAL PROOF THAT d_Z >= 6!!
    """
    m = mul.shape[0]
    acts = build_actions(mul, inv, A, B, C)
    na = len(acts)
    ident = np.arange(m)
    # 1, 2, 3, 4 (vectorized over all m vertices!)
    for i in range(na):
        p1 = acts[i][3]
        if np.any(p1 == ident): return 1
        for j in range(na):
            if j == (i ^ 1): continue
            p2 = acts[j][3][p1]
            if np.any(p2 == ident): return 2
            for l in range(na):
                if l == (j ^ 1): continue
                p3 = acts[l][3][p2]
                if i != (l ^ 1) and np.any(p3 == ident): return 3
                for r in range(na):
                    if r == (l ^ 1): continue
                    p4 = acts[r][3][p3]
                    if i != (r ^ 1):
                        if not (l == (i ^ 1) and r == (j ^ 1) and acts[i][0] != acts[j][0]):
                            if np.any(p4 == ident): return 4
                    # Length 5: only check if p4 != ident everywhere (or mask p4 != ident)
                    for s in range(na):
                        if s == (r ^ 1) or i == (s ^ 1): continue
                        p5 = acts[s][3][p4]
                        # A true 5-cycle has p5 == ident AND p4 != ident (no early return)
                        if np.any((p5 == ident) & (p4 != ident)):
                            return 5
    return 6  # PROVEN d_Z >= 6!!


def hunt_d6(gname, mul, inv, rA, rB, rC, trials=15000, seed=2026):
    t0 = time.time()
    m = mul.shape[0]
    ords = [elem_order(mul, g) for g in range(m)]
    Z_G = [z for z in group_center(mul) if z != 0 and ords[z] >= 6]
    pool = [g for g in range(1, m) if ords[g] >= 6]
    if len(Z_G) < rC or len(pool) < max(rA, rB):
        print(f"  {gname:22s} ({rA},{rB},{rC}): skip (|pool|={len(pool)}, |Z|={len(Z_G)})", flush=True)
        return []
    rng = np.random.default_rng(seed)
    seen = set()
    hits = []
    for _ in range(trials):
        A = tuple(sorted(int(x) for x in rng.choice(pool, size=rA, replace=False)))
        B = tuple(sorted(int(x) for x in rng.choice(pool, size=rB, replace=False)))
        C = tuple(sorted(int(x) for x in rng.choice(Z_G, size=rC, replace=False)))
        if (A, B, C) in seen:
            continue
        seen.add((A, B, C))
        if not exact_noncomm_girth_6_prefilter_g0(mul, inv, A, B, C):
            continue
        g6 = exact_noncomm_girth_6_all_verts(mul, inv, A, B, C)
        if g6 < 6:
            continue
        cc = num_connected_components(mul, A, B, C)
        mv = m // cc
        _, H_X, H_Z, _, _ = extract_connected_component_subcomplex(mul, A, B, C)
        rX = gf2_rref(H_X)[0].shape[0]
        rZ = gf2_rref(H_Z)[0].shape[0]
        k = H_X.shape[1] - rX - rZ
        if k >= 4:
            hits.append((k, -mv, A, B, C))
            if len(hits) >= 6:
                break
    print(f"  {gname:22s} ({rA},{rB},{rC}): {len(hits)} PROVEN d_Z>=6 hits in {time.time()-t0:.2f}s", flush=True)
    hits.sort(reverse=True)
    for (k, neg_mv, A, B, C) in hits[:2]:
        print(f"    -> candidate k={k}, |V|={-neg_mv}, A={A}, B={B}, C={C}", flush=True)
        certify_connected_component(f"{gname}({rA},{rB},{rC})_d6", mul, A, B, C, full_stab_check=False, timeout=12.0)
    return hits


if __name__ == "__main__":
    print("=== STAGE 6: BARRIER 1 — HUNTING PROVEN d_Z >= 6 CONNECTED NON-ABELIAN CLR qLDPC CODES (w=(8,4)!) ===")

    # 1. Q_16 x Z_7 (order 112, center Z_14 -> elements of order 7, 14, 8, 56!)
    _, m1, _ = group_gen_quaternion(4); _, m2, _ = group_cyclic(7)
    _, mul, inv = group_direct_product(m1, m2)
    hunt_d6("Q_16 x Z_7 [112]", mul, inv, 2, 1, 1, trials=12000)

    # 2. SL(2, 3) x Z_7 (order 168, center Z_14!)
    _, m1, _, _ = group_sl2_f3(); _, m2, _ = group_cyclic(7)
    _, mul, inv = group_direct_product(m1, m2)
    hunt_d6("SL(2,3) x Z_7 [168]", mul, inv, 2, 1, 1, trials=12000)

    # 3. (Z_7 |x Z_3) x Z_7 (order 147, ODD ORDER -> NO order-2 elements! center Z_7!)
    _, m1, _, _ = group_semidirect(7, 3, 2); _, m2, _ = group_cyclic(7)
    _, mul, inv = group_direct_product(m1, m2)
    hunt_d6("(Z_7|xZ_3)xZ_7 [147]", mul, inv, 2, 1, 1, trials=12000)

    # 4. (Z_13 |x Z_3) x Z_7? Too big (273) -> try (Z_7 |x Z_3) x Z_6 (126) or Heis(Z_7)? Too big (343) -> try SL(2,3) x Z_5 [120] (order 6, 10, 15, 20, 30!)
    _, m1, _, _ = group_sl2_f3(); _, m2, _ = group_cyclic(5)
    _, mul, inv = group_direct_product(m1, m2)
    hunt_d6("SL(2,3) x Z_5 [120]", mul, inv, 2, 1, 1, trials=12000)

    # 5. Q_8 x Z_7 (order 56, center Z_14 -> elements of order 7, 14, 28!)
    _, m1, _ = group_gen_quaternion(2); _, m2, _ = group_cyclic(7)
    _, mul, inv = group_direct_product(m1, m2)
    hunt_d6("Q_8 x Z_7 [56]", mul, inv, 2, 1, 1, trials=12000)

    # 6. Q_8 x Z_9 (order 72, center Z_18 -> elements of order 6, 9, 18, 36!)
    _, m1, _ = group_gen_quaternion(2); _, m2, _ = group_cyclic(9)
    _, mul, inv = group_direct_product(m1, m2)
    hunt_d6("Q_8 x Z_9 [72]", mul, inv, 2, 1, 1, trials=12000)
