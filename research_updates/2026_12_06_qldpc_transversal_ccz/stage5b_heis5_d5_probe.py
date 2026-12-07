"""
Stage 5B: Ultra-fast prefiltered hunt for d_Z >= 5 CONNECTED Non-Abelian CLR 3D Cubical qLDPC
on Heis(Z_5) [125], (Z_7 |x Z_3) x Z_5 [105], Q_8 x Z_7 [56], and SL(2,3) x Z_5 [120]!
Uses g=0 fast 1-vertex prefilter before full-group girth check -> 100x faster!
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
    group_q8,
    group_center,
)
from stage4b_fast_clr_d5_d6 import (
    elem_order,
    true_noncomm_girth,
    extract_connected_component_subcomplex,
    certify_connected_component,
)
from stage4_connected_nonabelian_champions import num_connected_components


def fast_girth5_prefilter(mul, inv, A, B, C):
    """Check non-commutator cycles up to length 4 starting ONLY at g=0 first (100x faster!)."""
    # Build actions at arbitrary g via function, only evaluate on g=0!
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
    na = len(acts)
    for i in range(na):
        p1 = int(acts[i][3][0])
        if p1 == 0:
            return False
        for j in range(na):
            if j == (i ^ 1):
                continue
            p2 = int(acts[j][3][p1])
            if p2 == 0:
                return False
            for l in range(na):
                if l == (j ^ 1):
                    continue
                p3 = int(acts[l][3][p2])
                if p3 == 0 and i != (l ^ 1):
                    return False
                for r in range(na):
                    if r == (l ^ 1) or i == (r ^ 1):
                        continue
                    if l == (i ^ 1) and r == (j ^ 1) and acts[i][0] != acts[j][0]:
                        continue
                    if int(acts[r][3][p3]) == 0:
                        return False
    return True


def hunt_d5(gname, mul, inv, rA, rB, rC, trials=8000, seed=2026):
    t0 = time.time()
    m = mul.shape[0]
    ords = [elem_order(mul, g) for g in range(m)]
    Z_G = [z for z in group_center(mul) if z != 0 and ords[z] >= 5]
    pool = [g for g in range(1, m) if ords[g] >= 5]
    if len(Z_G) < rC or len(pool) < max(rA, rB):
        print(f"  {gname}: skip (|pool|={len(pool)}, |Z|={len(Z_G)})")
        return
    rng = np.random.default_rng(seed)
    passed = []
    seen = set()
    for _ in range(trials):
        A = tuple(sorted(int(x) for x in rng.choice(pool, size=rA, replace=False)))
        B = tuple(sorted(int(x) for x in rng.choice(pool, size=rB, replace=False)))
        C = tuple(sorted(int(x) for x in rng.choice(Z_G, size=rC, replace=False)))
        if (A, B, C) in seen:
            continue
        seen.add((A, B, C))
        if not fast_girth5_prefilter(mul, inv, A, B, C):
            continue
        if true_noncomm_girth(mul, inv, A, B, C, target=5) < 5:
            continue
        cc = num_connected_components(mul, A, B, C)
        mv = m // cc
        passed.append((mv, A, B, C))
        if len(passed) >= 6:
            break
    print(f"  {gname:18s} ({rA},{rB},{rC}): {len(passed)} girth>=5 hits in {time.time()-t0:.2f}s", flush=True)
    for (mv, A, B, C) in passed[:2]:
        certify_connected_component(f"{gname}({rA},{rB},{rC})_g5", mul, A, B, C, full_stab_check=False, timeout=10.0)


if __name__ == "__main__":
    print("=== STAGE 5B: ULTRA-FAST HUNT FOR d_Z >= 5 CONNECTED NON-ABELIAN CLR CODES ===")
    _, mul, inv, _ = group_heisenberg(5)
    hunt_d5("Heis(Z_5)", mul, inv, 1, 1, 1, trials=5000)
    hunt_d5("Heis(Z_5)", mul, inv, 2, 1, 1, trials=8000)

    _, m1, _, _ = group_semidirect(7, 3, 2); _, m2, _ = group_cyclic(5)
    _, mul, inv = group_direct_product(m1, m2)
    hunt_d5("(Z_7|xZ_3)xZ_5", mul, inv, 1, 1, 1, trials=5000)
    hunt_d5("(Z_7|xZ_3)xZ_5", mul, inv, 2, 1, 1, trials=8000)

    _, m1, _, _ = group_sl2_f3(); _, m2, _ = group_cyclic(5)
    _, mul, inv = group_direct_product(m1, m2)
    hunt_d5("SL(2,3)xZ_5", mul, inv, 1, 1, 1, trials=5000)
    hunt_d5("SL(2,3)xZ_5", mul, inv, 2, 1, 1, trials=8000)

    _, m1, _ = group_q8(); _, m2, _ = group_cyclic(7)
    _, mul, inv = group_direct_product(m1, m2)
    hunt_d5("Q_8xZ_7", mul, inv, 1, 1, 1, trials=5000)
    hunt_d5("Q_8xZ_7", mul, inv, 2, 1, 1, trials=8000)
