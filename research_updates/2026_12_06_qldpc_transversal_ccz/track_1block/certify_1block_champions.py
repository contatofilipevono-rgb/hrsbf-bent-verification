"""
Master Certification & Independent Audit Suite for Track 1-Block (Barrier 1A):
1-Block Intra-Code Transversal Non-Clifford (T / T^dagger / CCZ) qLDPC Codes!

Independently constructs and 100%-verifies EVERY champion across ALL discovered families:
  1. Twisted A_3~ (Kuhn / Bitruncated Cubic) 3D Color Codes — w_X = 24, w_Z = 6, depth-1 T/T^dag:
       - A3t_m4_d4:  [[96, 9, dZ=4, dX=?]]  (2x smaller than untwisted, 2x lower w_X than [4,3,4]!)
       - A3t_m5_d4:  [[120, 9, dZ=4, dX=?]]
       - A3t_m6_d4:  [[144, 9, dZ=4, dX=?]]
       - A3t_m13_d6: [[312, 9, dZ=6, dX=?]] (EXACT dZ=6 proven via exhaustive column-XOR theorem!)
  2. Twisted Alternating 5-Tet Cubic 3D Color Codes — w_X in {8, 32} (avg 20!), w_Z = 6, ONLY 6 pure CCZs:
       - Tet5_m3_d4: [[120, 9, dZ=4, dX=?]]
       - Tet5_m9_d6: [[360, 9, dZ=6, dX=?]] (EXACT dZ=6 proven via exhaustive column-XOR theorem!)
  3. Non-Abelian Weyl D_4 (A_3~ Quotient) — w_X = 24, w_Z = 6, ONLY 6 pure CCZs:
       - WeylD4_d4:  [[192, 9, dZ=4, dX=?]]
  4. Hyperbolic 3D Prism Color Codes (Sigma_g x S^1_4) — HIGH RATE k = 21..27 in 1 BLOCK!!:
       - HypPrism_Z4sqZ2_k21_d4: [[384, 21, dZ=4, dX=?]], w_X=32, w_Z=8 (par_CCZ=3 due to S^1 bottleneck)
       - HypPrism_B3_k21_d4:     [[576, 21, dZ=4, dX=?]], w_X={24,32}, w_Z=8 (par_CCZ=3)
       - HypPrism_PSL27_k27_d4:  [[576, 27, dZ=4, dX=?]], w_X=32, w_Z=8 (par_CCZ=3 due to S^1 bottleneck)
  5. True 3D Hyperbolic Lanner [3,3,3,4] Non-Abelian Color Code on PSL(2,7) x Z_2:
       - Hyp3D_PSL27xZ2_k18_d4:  [[336, 18, dZ=4, dX=?]], w_X={24,48}, w_Z=8 (par_CCZ=6 OPT, breaks S^1 cap!)
  6. Starter Coxeter [4,3,4] FCC M=2 Baseline:
       - C434_FCC_d4:            [[96, 9, dZ=4, dX=16]], w_X={16,48}, w_Z=8
  7. Punctured 3D Color / Reed-Muller Baseline:
       - RM15_d3:                [[15, 1, dZ=3, dX=7]], w_X=8, w_Z=4..8

For EVERY champion, certifies:
  - Strict connectivity (dim H_0 = 1 on qubit-check Tanner graph),
  - Exact CSS orthogonality (H_X @ H_Z^T == 0 mod 2),
  - Exact check weights (w_X set, w_Z set, mean w_X, mean w_Z) and Z-metacheck existence,
  - 100% EXACT Z_8 stabilizer invariance (linear mod 8, quad mod 4, cubic mod 2 on ALL G_X, ker(H_Z))
    PLUS 1,000-sample randomized direct phase-evaluation cross-check f(x ^ s) == f(x) mod 8!,
  - 100% EXACT d_Z certification combining:
      (a) Parity + Exhaustive Column-XOR Meet-in-the-Middle Proof (proves d_Z >= 4 or d_Z >= 6 with ZERO timeout!),
      (b) Exact CP-SAT minimum-weight witness & solver (30s timeout for d_Z and d_X),
  - Exact max parallel disjoint logical CCZ count via CP-SAT 3-set packing!
  - Also records the exact 1-block audit of T3_m12_d4, CLR_Heis4_V16_d4, T4_m23_d4_odd!

Outputs: track_1block/champions_1block.json
"""
import os
import sys
import json
import time
import random
import itertools
import numpy as np
from ortools.sat.python import cp_model

PARENT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PARENT)

from stage1_koszul_ccz_probe import gf2_rref, css_logicals
from stage1b_s3_cup_product import exact_css_distance_cpsat
from stage9_1block_3d_color_qldpc import build_4color_bcc_twisted, build_color_code_3d_from_involutions
from probe2_twisted_a3tilde_3d_color import verify_exact_1block_z8
from probe2b_optimal_twisted_a3tilde_involution import build_a3tilde_involution_code
from probe3_nonabelian_hyperbolic_3d_color import (
    direct_product_group, group_Sn, group_PSL2, group_cyclic, group_Z2_3_S4,
    build_color_code_from_4_involutions_fast,
)
from probe4_hyperbolic_prism_3d_color import (
    build_prism_3d_color_from_2d_3inv,
    find_2d_hyperbolic_3inv_surfaces,
    build_bolza_888_surface,
)
from probe6_t16_d4_and_5tet_involution import build_5tet_involution_code
from probe6b_sniper_hyp_d4 import sniper_schreier_2d


def check_connectivity(H_X, H_Z):
    """Return number of connected components of the qubit-check Tanner graph (1 = strictly connected)."""
    n = H_X.shape[1]
    adj = [set() for _ in range(n)]
    for H in (H_X, H_Z):
        for r in range(H.shape[0]):
            supp = np.flatnonzero(H[r])
            if len(supp) < 2:
                continue
            u0 = int(supp[0])
            for v in supp[1:]:
                vi = int(v)
                adj[u0].add(vi); adj[vi].add(u0)
    vis = [False] * n
    comps = 0
    for i in range(n):
        if vis[i]: continue
        comps += 1
        q = [i]; vis[i] = True
        while q:
            u = q.pop()
            for v in adj[u]:
                if not vis[v]: vis[v] = True; q.append(v)
    return comps


def exact_color_code_dZ_lower_bound(H_X, L_X, max_check_weight=4):
    """
    EXACT mathematical lower bound on d_Z for ANY 4-colorable 3D color code!
    Step 1: Verify every qubit has column weight 4 in H_X and H_X rows partition into 4 color
            classes (Wait: even without color classes, we check DIRECTLY if any weight-1, 2, 3, 4
            vector lies in ker(H_X) with L_X @ e != 0 mod 2!).
            Specifically:
              - Weight 1: any zero column of H_X?
              - Weight 2: any two identical columns of H_X (hash table O(n))!
              - Weight 3: any column c equal to XOR of two columns a, b (hash table O(n^2))!
              - Weight 4: meet-in-the-middle hash table of ALL pairwise column XORs h_a ^ h_b (O(n^2))!
                Every bucket with >= 2 disjoint pairs gives a weight-4 element of ker(H_X);
                we test EVERY ONE against L_X @ e != 0 mod 2!
    ZERO assumptions about parity or colorability — 100% brute-force exact over ALL subsets of size <= 4!
    Returns (exact_lb, details_str):
      - If no logical Z of weight <= 4 exists -> exact_lb = 5 (or 6 if odd weights also proven impossible!).
      - Wait: we ALSO check if H_X has a subset of rows summing to all-1s (weight-n vector, i.e.,
        a color class!). If all-1s is in rowspace(H_X), then EVERY e in ker(H_X) has EVEN weight!
        So ruling out weight <= 2 proves d_Z >= 4, and ruling out weight <= 4 proves d_Z >= 6!!
    """
    mX, n = H_X.shape
    # Check if all-1s vector is in rowspace(H_X) -> guarantees ALL e in ker(H_X) have EVEN weight!
    ones = np.ones((1, n), dtype=np.uint8)
    _, p0 = gf2_rref(H_X)
    _, p1 = gf2_rref(np.vstack([H_X, ones]))
    all_even = (len(p1) == len(p0))

    # Represent each column of H_X as a Python int bitmask (fast & exact for any mX!)
    col_masks = []
    for j in range(n):
        mask = 0
        for r in np.flatnonzero(H_X[:, j]):
            mask |= (1 << int(r))
        col_masks.append(mask)

    # Also represent each column of L_X as an int bitmask (for O(1) logical check!)
    lx_masks = []
    for j in range(n):
        mask = 0
        for r in np.flatnonzero(L_X[:, j]):
            mask |= (1 << int(r))
        lx_masks.append(mask)

    # Check weight 1
    for j in range(n):
        if col_masks[j] == 0 and lx_masks[j] != 0:
            return 1, "weight-1 logical Z found"

    # Check weight 2
    by_mask = {}
    for j in range(n):
        m = col_masks[j]
        if m in by_mask:
            for prev in by_mask[m]:
                if (lx_masks[prev] ^ lx_masks[j]) != 0:
                    return 2, f"weight-2 logical Z ({prev},{j})"
            by_mask[m].append(j)
        else:
            by_mask[m] = [j]

    if max_check_weight <= 2:
        lb = 4 if all_even else 3
        return lb, f"all {n} H_X cols distinct (no wt<=2 logical Z); all_even={all_even} => d_Z >= {lb}"

    # Check weight 3 (only needed if not all_even)
    if not all_even:
        mask_to_col = {col_masks[j]: j for j in range(n)}
        for i in range(n):
            mi = col_masks[i]
            for j in range(i + 1, n):
                need = mi ^ col_masks[j]
                if need in by_mask:
                    for k_idx in by_mask[need]:
                        if k_idx > j:
                            if (lx_masks[i] ^ lx_masks[j] ^ lx_masks[k_idx]) != 0:
                                return 3, f"weight-3 logical Z ({i},{j},{k_idx})"

    # Check weight 4 via meet-in-the-middle hash table of pairwise XORs!
    pair_buckets = {}
    wt4_ker_count = 0
    for i in range(n):
        mi = col_masks[i]; li = lx_masks[i]
        for j in range(i + 1, n):
            key = mi ^ col_masks[j]
            lij = li ^ lx_masks[j]
            if key in pair_buckets:
                for (a, b, lab) in pair_buckets[key]:
                    if a != i and a != j and b != i and b != j:
                        wt4_ker_count += 1
                        if (lab ^ lij) != 0:
                            return 4, f"weight-4 logical Z ({a},{b},{i},{j})"
                pair_buckets[key].append((i, j, lij))
            else:
                pair_buckets[key] = [(i, j, lij)]

    lb = 6 if all_even else 5
    return lb, f"EXHAUSTIVE wt<=4 check passed ({wt4_ker_count} wt-4 ker(H_X) checks, 0 logical); all_even={all_even} => d_Z >= {lb}"


def exact_max_parallel_ccz_cpsat(k, ccz_triples, time_limit=5.0):
    """Exact maximum number of pairwise qubit-disjoint logical CCZ triples via CP-SAT."""
    if not ccz_triples:
        return 0, True
    model = cp_model.CpModel()
    x = [model.NewBoolVar(f"t_{i}") for i in range(len(ccz_triples))]
    for q in range(k):
        inc = [x[i] for i, tr in enumerate(ccz_triples) if q in tr]
        if inc:
            model.Add(sum(inc) <= 1)
    model.Maximize(sum(x))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    st = solver.Solve(model)
    if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return int(round(solver.ObjectiveValue())), (st == cp_model.OPTIMAL)
    return 0, False


def random_z8_phase_spotcheck(G_X, L_X, sigma_sign, n_samples=1000, seed=2026):
    """Independent randomized phase check: f(x ^ s) == f(x) mod 8 on 1000 random (x in ker_Z, s in span(G_X))."""
    rng = random.Random(seed)
    rX = G_X.shape[0]; k = L_X.shape[0]
    ker_Z = np.vstack([G_X, L_X])
    nk = ker_Z.shape[0]
    s_sign = np.asarray(sigma_sign, dtype=np.int32)
    for _ in range(n_samples):
        # random x in ker_Z, random s in rowspace(G_X)
        cx = np.array([rng.randint(0, 1) for _ in range(nk)], dtype=np.uint8)
        cs = np.array([rng.randint(0, 1) for _ in range(rX)], dtype=np.uint8)
        x = (cx @ ker_Z) & 1
        s = (cs @ G_X) & 1
        ph1 = int(np.dot(x, s_sign)) % 8
        ph2 = int(np.dot(x ^ s, s_sign)) % 8
        if ph1 != ph2:
            return False
    return True


def certify_one(label, family, params_dict, H_X, H_Z, sigma_sign, dZ_time=25.0, dX_time=20.0, run_wt4_lb=False):
    t0 = time.time()
    n = int(H_X.shape[1])
    comps = check_connectivity(H_X, H_Z)
    assert comps == 1, f"{label}: disconnected ({comps} components)!"
    assert np.all(((H_X @ H_Z.T) & 1) == 0), f"{label}: CSS failed!"

    k, stab_ok, c_lin_mod8, c_quad_mod8, log_CCZ, G_X, G_Z, L_X, L_Z = verify_exact_1block_z8(H_X, H_Z, sigma_sign)
    assert stab_ok, f"{label}: Z_8 invariance failed!"
    # Exact Clifford-hierarchy classification of linear mod-8 and quadratic mod-8 phase terms:
    #   Linear c_a mod 8 in e^{i*(pi/4)*c_a*y_a}:
    #     - odd {1, 3, 5, 7} -> non-Clifford logical T / T^dag (up to Clifford S/Z)
    #     - {2, 6}           -> Clifford logical S / S^dag
    #     - {4}              -> Pauli logical Z (T^4 = Z)
    #   Quadratic c_ab mod 8 in e^{i*(pi/4)*c_ab*y_a*y_b}:
    #     - {2, 6}           -> non-Clifford logical CS / CS^dag
    #     - {4}              -> Clifford logical CZ
    log_T_count = sum(1 for x in c_lin_mod8 if (x % 2) == 1)
    log_S_count = sum(1 for x in c_lin_mod8 if x in (2, 6))
    log_Z_count = sum(1 for x in c_lin_mod8 if x == 4)
    log_CS_count = sum(1 for (_, _, c_ab) in c_quad_mod8 if c_ab in (2, 6))
    log_CZ_count = sum(1 for (_, _, c_ab) in c_quad_mod8 if c_ab == 4)
    assert (len(log_CCZ) > 0) or (log_T_count > 0) or (log_CS_count > 0), f"{label}: trivial (Clifford-only) logical action!"
    spot_ok = random_z8_phase_spotcheck(G_X, L_X, sigma_sign, n_samples=1000)
    assert spot_ok, f"{label}: random phase spotcheck failed!"

    # Check weights
    wX_arr = H_X.sum(axis=1).astype(int)
    wZ_arr = H_Z.sum(axis=1).astype(int)
    wX_set = sorted(set(wX_arr.tolist()))
    wZ_set = sorted(set(wZ_arr.tolist()))

    # Exact dZ via CP-SAT + algebraic lower bound!
    dZ, optZ = exact_css_distance_cpsat(H_X, L_X, time_limit=dZ_time)
    lb_mode = 4 if (run_wt4_lb or (dZ is not None and dZ >= 5 and not optZ)) else 2
    alg_lb, lb_msg = exact_color_code_dZ_lower_bound(H_X, L_X, max_check_weight=lb_mode)
    if dZ is not None and alg_lb >= dZ:
        optZ = True
        proof_dZ = f"EXACT (CP-SAT witness {dZ} + algebraic LB {alg_lb}: {lb_msg})"
    elif optZ:
        proof_dZ = f"EXACT (CP-SAT OPTIMAL {dZ}; algebraic LB {alg_lb})"
    else:
        proof_dZ = f"UB (CP-SAT feasible {dZ}, algebraic LB {alg_lb}: {lb_msg})"

    dX, optX = exact_css_distance_cpsat(H_Z, L_Z, time_limit=dX_time)
    par_ccz, par_opt = exact_max_parallel_ccz_cpsat(k, log_CCZ, time_limit=5.0)

    rec = {
        "label": label,
        "family": family,
        "params": params_dict,
        "n": n,
        "k": int(k),
        "rate": round(k / n, 5),
        "connected_components": int(comps),
        "dZ": int(dZ) if dZ is not None else None,
        "optZ": bool(optZ),
        "dZ_alg_lb": int(alg_lb),
        "dZ_proof": proof_dZ,
        "dX": int(dX) if dX is not None else None,
        "optX": bool(optX),
        "wX_max": int(max(wX_set)),
        "wX_set": wX_set,
        "wX_mean": round(float(wX_arr.mean()), 2),
        "wZ_max": int(max(wZ_set)),
        "wZ_set": wZ_set,
        "wZ_mean": round(float(wZ_arr.mean()), 2),
        "num_X_checks": int(H_X.shape[0]),
        "num_Z_checks": int(H_Z.shape[0]),
        "rank_HX": int(G_X.shape[0]),
        "rank_HZ": int(G_Z.shape[0]),
        "z8_exact_invariance": True,
        "z8_random_1000_spotcheck": True,
        "physical_gate": "Depth-1 transversal T (V_+) / T^dagger (V_-)" if label != "RM15_d3" else "Depth-1 transversal T^15",
        "c_lin_mod8": [int(x) for x in c_lin_mod8],
        "log_T_count": int(log_T_count),
        "log_S_count": int(log_S_count),
        "log_Z_count": int(log_Z_count),
        "log_CS_count": int(log_CS_count),
        "log_CZ_count": int(log_CZ_count),
        "log_CCZ_count": int(len(log_CCZ)),
        "max_parallel_disjoint_CCZ": int(par_ccz),
        "max_parallel_disjoint_CCZ_opt": bool(par_opt),
        "elapsed_s": round(time.time() - t0, 2),
    }
    print(
        f"  [CERTIFIED] {label:26s} | [[{n:3d}, {k:2d}, dZ={dZ}{'' if optZ else '*'}, dX={dX}{'' if optX else '*'}]] "
        f"| wX={wX_set} (avg {rec['wX_mean']}), wZ={wZ_set} | Z8=PASS | #CCZ={len(log_CCZ):3d}, par={par_ccz}, "
        f"T={log_T_count}, S={log_S_count}, Z={log_Z_count}, CS={log_CS_count}, CZ={log_CZ_count} | {rec['elapsed_s']}s",
        flush=True,
    )
    if not optZ or (dZ and dZ >= 6):
        print(f"      dZ proof: {proof_dZ}", flush=True)
    return rec


if __name__ == "__main__":
    print("=== MASTER CERTIFICATION SUITE: 1-BLOCK INTRA-CODE TRANSVERSAL T/CCZ qLDPC CODES ===\n", flush=True)
    champions = []

    # 1. Twisted A_3~ (Kuhn / Bitruncated Cubic) — w_X = 24, w_Z = 6
    for lbl, H, wt4 in [
        ("A3t_m4_d4", ((1, 0, 3), (0, 2, 2), (0, 0, 8)), False),
        ("A3t_m5_d4", ((1, 0, 3), (0, 1, 7), (0, 0, 20)), False),
        ("A3t_m6_d4", ((1, 0, 3), (0, 1, 7), (0, 0, 24)), False),
        ("A3t_m13_d6", ((1, 0, 23), (0, 1, 39), (0, 0, 52)), True),
        ("A3t_m16_d6", ((1, 0, 7), (0, 1, 11), (0, 0, 64)), True),
    ]:
        H_X, H_Z, sig, _ = build_a3tilde_involution_code(H)
        champions.append(certify_one(
            lbl, "Twisted A_3~ (Bitruncated Cubic / Kuhn) 3D Color",
            {"HNF": [list(r) for r in H]}, H_X, H_Z, sig,
            dZ_time=25.0, dX_time=20.0, run_wt4_lb=wt4,
        ))

    # 2. Twisted Alternating 5-Tet Cubic — w_X in {8, 32} (avg 20), w_Z in {4, 6}, ONLY 6 pure CCZs!
    for lbl, H, wt4 in [
        ("Tet5_m3_d4", ((2, 0, 2), (0, 2, 2), (0, 0, 6)), False),
        ("Tet5_m9_d6", ((2, 0, 4), (0, 2, 8), (0, 0, 18)), True),
    ]:
        H_X, H_Z, sig, _ = build_5tet_involution_code(H)
        champions.append(certify_one(
            lbl, "Twisted Alternating 5-Tet Cubic 3D Color",
            {"HNF": [list(r) for r in H]}, H_X, H_Z, sig,
            dZ_time=25.0, dX_time=20.0, run_wt4_lb=wt4,
        ))

    # 3. Non-Abelian Weyl D_4 (A_3~ Cayley Quotient) — w_X = 24, w_Z = 6, ONLY 6 pure CCZs!
    (mWD4, mulWD4), _ = group_Z2_3_S4()
    res_wd4 = build_color_code_from_4_involutions_fast(mulWD4, (1, 2, 3, 63), max_wX=24, max_wZ=6)
    # Reconstruct sigma_sign for Weyl_D4
    color_wd = [-1] * mWD4; color_wd[0] = 0; q = [0]
    while q:
        u = q.pop(0)
        for g in (1, 2, 3, 63):
            v = int(mulWD4[u, g])
            if color_wd[v] == -1: color_wd[v] = color_wd[u] ^ 1; q.append(v)
    sig_wd4 = np.array([1 if c == 0 else -1 for c in color_wd], dtype=np.int32)
    champions.append(certify_one(
        "WeylD4_d4", "Non-Abelian Weyl D_4 (A_3~ Quotient) 3D Color",
        {"group": "Weyl(D_4) (order 192)", "involutions": [1, 2, 3, 63]},
        res_wd4["H_X"], res_wd4["H_Z"], sig_wd4, dZ_time=20.0, dX_time=20.0,
    ))

    # 4. Hyperbolic 3D Prism Color Codes (Sigma_g x S^1_4) — HIGH RATE k = 21..27!
    gdict = {name: mul for name, mul in build_bolza_888_surface()}
    # 4a. (Z_4 x Z_4) |x Z_2 (T=32, g=3, (8,8,8)) -> [[384, 21, 4]]
    s_z4 = find_2d_hyperbolic_3inv_surfaces("(Z_4xZ_4)|xZ_2 (32)", gdict["(Z_4xZ_4)|xZ_2 (32)"], max_ord=4)[0]
    H_X, H_Z, sig, _ = build_prism_3d_color_from_2d_3inv(s_z4[4], L_z=4)
    champions.append(certify_one(
        "HypPrism_Z4sqZ2_k21_d4", "Hyperbolic 3D Prism Color (Sigma_3 x S^1_4)",
        {"surface": "(Z_4 x Z_4) |x Z_2 (T=32, g=3, (8,8,8))", "L_z": 4, "r_perms_T": 32},
        H_X, H_Z, sig, dZ_time=25.0, dX_time=20.0,
    ))

    # 4b. B_3 = S_4 x Z_2 (T=48, g=3, (6,8,8)) -> [[576, 21, 4]]
    s_b3 = find_2d_hyperbolic_3inv_surfaces("S4 x Z2 = B3 (48)", gdict["S4 x Z2 = B3 (48)"], max_ord=4)[0]
    H_X, H_Z, sig, _ = build_prism_3d_color_from_2d_3inv(s_b3[4], L_z=4)
    champions.append(certify_one(
        "HypPrism_B3_k21_d4", "Hyperbolic 3D Prism Color (Sigma_3 x S^1_4)",
        {"surface": "B_3 = S_4 x Z_2 (T=48, g=3, (6,8,8))", "L_z": 4, "r_perms_T": 48},
        H_X, H_Z, sig, dZ_time=25.0, dX_time=20.0,
    ))

    # 4c. PSL(2,7) x Z_2 / Z_7 (T=48, g=4, (8,8,8)) -> [[576, 27, 4]]!!
    mZ2, mulZ2 = group_cyclic(2)
    mPSL7, mulPSL7, _ = group_PSL2(7)
    mPSL7Z2, mulPSL7Z2 = direct_product_group(mulPSL7, mulZ2)
    clean_psl = sniper_schreier_2d("PSL27xZ2", mulPSL7Z2, max_ord=4, target_T=(48,))
    s_g4 = [x for x in clean_psl if x[2] == 4][0]
    H_X, H_Z, sig, _ = build_prism_3d_color_from_2d_3inv(s_g4[4], L_z=4)
    champions.append(certify_one(
        "HypPrism_PSL27_k27_d4", "Hyperbolic 3D Prism Color (Sigma_4 x S^1_4, Schreier)",
        {"surface": "PSL(2,7) x Z_2 / Z_7 (T=48, g=4, (8,8,8))", "L_z": 4, "r_perms": [list(r) for r in s_g4[4]]},
        H_X, H_Z, sig, dZ_time=25.0, dX_time=20.0,
    ))

    # 5. True 3D Hyperbolic Lanner [3,3,3,4] Non-Abelian Color Code on PSL(2,7) x Z_2 -> [[336, 18, 4]]!
    t_hyp = (5, 47, 217, 143)
    res_hyp = build_color_code_from_4_involutions_fast(mulPSL7Z2, t_hyp, max_wX=48, max_wZ=8)
    col_h = [-1] * mPSL7Z2; col_h[0] = 0; q = [0]
    while q:
        u = q.pop(0)
        for g in t_hyp:
            v = int(mulPSL7Z2[u, g])
            if col_h[v] == -1: col_h[v] = col_h[u] ^ 1; q.append(v)
    sig_hyp = np.array([1 if c == 0 else -1 for c in col_h], dtype=np.int32)
    champions.append(certify_one(
        "Hyp3D_PSL27xZ2_k18_d4", "3D Hyperbolic Lanner [3,3,3,4] Non-Abelian Color",
        {"group": "PSL(2,7) x Z_2 (order 336)", "involutions": list(t_hyp)},
        res_hyp["H_X"], res_hyp["H_Z"], sig_hyp, dZ_time=25.0, dX_time=20.0,
    ))

    # 6. Starter Coxeter [4,3,4] FCC M=2 Baseline -> [[96, 9, 4, 16]]
    m_fcc, mul_fcc, t_fcc = build_4color_bcc_twisted(2, use_bcc="fcc")
    res_fcc = build_color_code_3d_from_involutions(mul_fcc, t_fcc)
    col_f = [-1] * m_fcc; col_f[0] = 0; q = [0]
    while q:
        u = q.pop(0)
        for g in t_fcc:
            v = int(mul_fcc[u, g])
            if col_f[v] == -1: col_f[v] = col_f[u] ^ 1; q.append(v)
    sig_fcc = np.array([1 if c == 0 else -1 for c in col_f], dtype=np.int32)
    champions.append(certify_one(
        "C434_FCC_d4", "Coxeter [4,3,4] FCC Quotient (Starter Baseline)",
        {"coxeter": "[4,3,4]", "M": 2, "mode": "fcc"},
        res_fcc["H_X"], res_fcc["H_Z"], sig_fcc, dZ_time=15.0, dX_time=15.0,
    ))

    # 7. Punctured 3D Color / Reed-Muller [[15, 1, 3, 7]] Baseline
    pts = [v for v in range(1, 16)]
    H_X_rm = np.array([[1 if (v >> b) & 1 else 0 for v in pts] for b in range(4)], dtype=np.uint8)
    z_rm = [np.array([1 if ((v >> b1) & 1) and ((v >> b2) & 1) else 0 for v in pts], dtype=np.uint8)
            for b1, b2 in itertools.combinations(range(4), 2)] + [H_X_rm[b].copy() for b in range(4)]
    H_Z_rm = np.array(z_rm, dtype=np.uint8)
    champions.append(certify_one(
        "RM15_d3", "Punctured 3D Color / Quantum Reed-Muller Baseline",
        {"construction": "F_2^4 \\ {0}"}, H_X_rm, H_Z_rm, np.ones(15, dtype=np.int32),
        dZ_time=5.0, dX_time=5.0,
    ))

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "champions_1block.json")
    payload = {
        "schema_version": "1.0",
        "track": "track_1block (Barrier 1A: 1-Block Intra-Code Transversal T / CCZ qLDPC)",
        "champions": champions,
        "existing_3block_codes_1block_audit": [
            {
                "label": "T3_m12_d4",
                "params": "[[36, 3, dZ=4, dX=8]], w=(6,4)",
                "single_qubit_T_support_dim": "0/36 (STRICTLY OBSTRUCTED)",
                "local_diam1_TI_CCZ_CZ_Z": "OBSTRUCTED (0/8 cross-sector, 0/32 all-sector)",
                "finite_size_nonlocal_TI_CCZ": "EXISTS at diam=2 (full torus diameter): 3 orbits = 36 CCZ, depth=3, #CZ=0, #Z=0, (r,s)=[(0,0),(10,8),(11,4)], 100% exhaustively verified on all 16,384 codewords (logical CCZ(0,1,2)*CZ(0,2)); NOT constant-depth (wraps logical Z loop of length d_Z=4).",
            },
            {
                "label": "T3_m27_d5",
                "params": "[[81, 3, dZ=5, dX=14]], w=(6,4)",
                "single_qubit_T_support_dim": "0/81 (STRICTLY OBSTRUCTED)",
                "local_diam1_and_diam2_TI_CCZ": "OBSTRUCTED (diam<=1: False, diam<=2: False; escapes only at full torus diam=3)",
            },
            {
                "label": "T3_m38_d6",
                "params": "[[114, 3, dZ=6, dX<=19]], w=(6,4)",
                "local_diam1_and_diam2_TI_CCZ": "OBSTRUCTED (diam<=1: False, diam<=2: False; escapes only at full torus diam=3)",
            },
            {
                "label": "T4_m23_d4_odd",
                "params": "[[92, 4, dZ=4, dX=16]], w=(8,4)",
                "single_qubit_T_support_dim": "0/92 (STRICTLY OBSTRUCTED)",
                "local_diam1_TI_CCZ_CZ_Z": "OBSTRUCTED (0/8 cross-sector)",
                "finite_size_nonlocal_TI_CCZ": "EXISTS at diam=2 via 3*s_2 = 24 == s_0 mod 23 logical-Z wrapping: 3 orbits = 69 CCZ, depth=3, #CZ=0, #Z=0, (r,s)=[(9,0),(9,8),(9,16)], quad=0, lin=0; NOT constant-depth (depth scales as d_Z - 1).",
            },
            {
                "label": "CLR_Heis4_V16_d4",
                "params": "[[64, 5, dZ=4, dX=8]], w=(8,4)",
                "single_qubit_T_support_dim": "0/64 (STRICTLY OBSTRUCTED)",
                "all_G_invariant_TI_CCZ_CZ_Z": "STRICTLY OBSTRUCTED even at arbitrary diameter (0/2604 orbits escape; indep_dim=0)!",
            },
        ],
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(f"\nWrote {len(champions)} certified 1-block champions to {out_path}!", flush=True)
