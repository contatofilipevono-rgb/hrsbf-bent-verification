"""attack_waveB_compact_d3.py — Wave B: Ultra-compact d=3 (n=16..36 beating 24->4, rate 1/6)
via PG(2,8) XOR-of-Lines & 46-dim valid-G0 binary code C_46 + C kernel-SA + CP-SAT MIS
+ ST3O even-weight growth & re-puncturing!
"""
import os, sys, json, time, math
import numpy as np

T4_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(T4_DIR)
T1_DIR = os.path.join(ROOT_DIR, "track_1_cyclic_subfield")
T2_DIR = os.path.join(ROOT_DIR, "track_2_geom_kernel_cpsat")
sys.path.insert(0, T4_DIR)
sys.path.insert(0, T1_DIR)
sys.path.insert(0, T2_DIR)

from gf import F8, twisted_triples
from baselines import projective_points
from ae_core import harvest_c, extend_with_cpsat, full_verify, normalize_rows
from evolve_st3o_v2 import load_parent, repuncture, run_c_puncture, exact_certify


def solve_compact_geom(label, pts_sub, lines_all, idx_set, wmax=4):
    """Given valid ST3O subset idx_set of PG(2,8) (n=|idx_set|, r=3, d_Z >= 3),
    harvest line-supported logicals + C kernel-SA sparse logicals and run exact CP-SAT MIS!"""
    idx_list = sorted(idx_set)
    n = len(idx_list)
    pos_map = {p: i for i, p in enumerate(idx_list)}
    G0 = pts_sub.T  # 3 x n
    assert not twisted_triples(F8, G0).any(), f"{label} G0 not ST3O!"

    cands = []
    # 1. Line-supported logicals for every line meeting idx_set in >= 7 points
    for L in lines_all:
        on_l = [pos_map[p] for p in L if p in pos_map]
        if len(on_l) >= 7:
            S_L = G0[:, on_l]
            # Pick 2 independent rows of S_L
            for r1, r2 in ((0, 1), (0, 2), (1, 2)):
                if F8.rank(S_L[[r1, r2]]) == 2:
                    U, W = S_L[r1], S_L[r2]
                    break
            for e1, e2 in ((2, 6), (4, 4), (6, 2), (1, 7), (3, 5), (5, 3), (7, 1)):
                v = np.zeros(n, dtype=np.uint8)
                v[on_l] = F8.vmul(F8.pw(U, e1), F8.pw(W, e2))
                cands.append(v)

    # 2. C bit-sliced nonlinear kernel harvest (both sparse-capped and unconstrained!)
    for cap in (9, 13, 19, 0):
        ext, dimk, exh = harvest_c(G0, threads=12, max_sol=350, sa_restarts=8000, sa_steps=3000,
                                   want_even=0, max_wt=cap, seed=300 + n * 17 + cap)
        if len(ext) > 0:
            cands.append(ext)

    if not cands:
        print(f"  {label:32s} n={n:2d}: no valid logicals found", flush=True)
        return None
    # Stack all 1D and 2D arrays
    rows = []
    for c in cands:
        if c.ndim == 1:
            rows.append(c[None, :])
        else:
            rows.append(c)
    pool = normalize_rows(np.vstack(rows))
    G1 = extend_with_cpsat(np.zeros((0, n), dtype=np.uint8), G0, pool, time_limit=20, max_pool=280)
    if len(G1) == 0:
        return None
    # Also try pure extension on G1!
    ext2, dk2, exh2 = harvest_c(np.vstack([G1, G0]), threads=12, max_sol=200, sa_restarts=6000, sa_steps=2500, seed=777)
    if len(ext2) > 0:
        G1 = extend_with_cpsat(G1, G0, ext2, time_limit=15)
    cert = exact_certify(G1, G0, wmax=wmax)
    mark = "  <=== BEATS 24->4!!!" if (cert["ok"] and cert["dZ"] >= 3 and cert["rate"] > 1 / 6 + 1e-9) else ""
    print(f"  {label:32s} n={n:2d} pool={len(pool):4d} -> [[{n:2d},{len(G1):2d}, dZ={cert['dZ']}]] "
          f"rate={cert['rate']:.4f} fp={cert['fp']:2d} gamma={cert['gamma']:.4f}{mark}", flush=True)
    return (G1, G0, cert) if cert["ok"] else None


def main():
    p2 = projective_points(F8, 2)
    lines = []
    for a, b, c in p2:
        val = F8.vmul(a, p2[:, 0]) ^ F8.vmul(b, p2[:, 1]) ^ F8.vmul(c, p2[:, 2])
        lines.append(set(int(x) for x in np.nonzero(val == 0)[0]))

    # Build diverse XOR-of-lines configurations in PG(2,8) (ALL GUARANTEED T_nz == 0!)
    l_at_0 = [L for L in lines if 0 in L]
    L0, L1 = l_at_0[0], l_at_0[1]
    L2_tri = next(L for L in lines if 0 not in L)
    # 4th line not through any of the 3 triangle vertices
    verts3 = (L0 & L1) | (L0 & L2_tri) | (L1 & L2_tri)
    L3_quad = next(L for L in lines if len(L & verts3) == 0)
    # 4th line through ONE triangle vertex (e.g. pt 0 -> 3 concurrent + 1 transversal)
    L3_trans = l_at_0[2]
    # 5th line in general position
    verts4 = verts3 | (L3_quad & L0) | (L3_quad & L1) | (L3_quad & L2_tri)
    L4_pent = next(L for L in lines if len(L & verts4) == 0)
    # 5th line through pt 0
    L4_conc = l_at_0[3]

    def symdiff(*sets):
        s = set()
        for t in sets:
            s ^= t
        return s

    configs = [
        ("XOR_2lines_n16",             symdiff(L0, L1)),
        ("XOR_3lines_triangle_n21",    symdiff(L0, L1, L2_tri)),
        ("XOR_4lines_quad_n24",        symdiff(L0, L1, L2_tri, L3_quad)),
        ("XOR_3conc_1trans_n26",       symdiff(L0, L1, L3_trans, L2_tri)),
        ("XOR_5lines_pent_n25",        symdiff(L0, L1, L2_tri, L3_quad, L4_pent)),
        ("XOR_3conc_2trans",           symdiff(L0, L1, L3_trans, L2_tri, L3_quad)),
        ("XOR_4conc_1trans",           symdiff(L0, L1, L3_trans, L4_conc, L2_tri)),
        ("XOR_4conc_2trans",           symdiff(L0, L1, L3_trans, L4_conc, L2_tri, L3_quad)),
    ]

    # Also find conic / 2-conic / random low-wt codewords in C_46 (sizes 18, 20, 22, 28, 30, 32, 34, 36)
    rng = np.random.default_rng(77)
    seen_ns = set()
    for trial in range(400):
        k_l = int(rng.integers(3, 8))
        idxs = rng.choice(len(lines), size=k_l, replace=False)
        s = symdiff(*[lines[i] for i in idxs])
        if 17 <= len(s) <= 38 and len(s) not in seen_ns and len(s) not in {len(c[1]) for c in configs}:
            seen_ns.add(len(s))
            configs.append((f"XOR_{k_l}lines_n{len(s)}", s))

    print(f"=== WAVE B: ULTRA-COMPACT d=3 ATTACK ({len(configs)} EXACT ST3O PG(2,8) GEOMETRIES) ===", flush=True)
    champions = []
    npz = {}
    for label, s in sorted(configs, key=lambda x: len(x[1])):
        pts_sub = p2[sorted(s)]
        res = solve_compact_geom(label, pts_sub, lines, s, wmax=4)
        if res is not None:
            G1, G0, cert = res
            if cert["dZ"] >= 3 and cert["rate"] > 1 / 6 + 1e-9:
                cid = f"W3_{label}_n{cert['n']}_k{cert['k']}_d{cert['dZ']}"
                npz[cid + "_G1"] = G1
                npz[cid + "_G0"] = G0
                champions.append(dict(id=cid, source=label, **cert))

    # Also test ST3O even-weight growth on compact Track 2 seeds (25->4, 32->5, 48->8) + re-puncturing!
    print("\n=== WAVE B2: ST3O EVEN-WEIGHT GROWTH + RE-PUNCTURING ON COMPACT SEEDS ===", flush=True)
    for pname in ["P2_3lines_25to4_d3", "S4xF8_32to5_d3", "S6xF8_48to8_d3"]:
        Gt = load_parent("T2", pname)
        m, N = Gt.shape
        ext_e, dimk, exh = harvest_c(Gt, threads=12, max_sol=60, sa_restarts=8000, sa_steps=3000, want_even=1, seed=55)
        print(f"  {pname} (N={N}, m={m}): dimK={dimk} exh={int(exh)} even_ext={len(ext_e)}", flush=True)
        for ei in range(min(5, len(ext_e))):
            Gt2 = np.vstack([Gt, ext_e[ei:ei + 1]])
            assert not twisted_triples(F8, Gt2).any()
            for kp in [m - 2, m - 1]:
                best_E, best_P, sols = run_c_puncture(Gt2, kp, 3, threads=12, restarts=600, steps=1200, seed=100 + ei * 11 + kp)
                if best_E == 0 and sols:
                    g1, g0 = repuncture(Gt2, sols[0])
                    cert = exact_certify(g1, g0, wmax=4)
                    if cert["ok"] and cert["dZ"] >= 3:
                        print(f"    GROWN {pname} +e{ei}: [[{cert['n']},{cert['k']}, dZ={cert['dZ']}]] rate={cert['rate']:.4f} fp={cert['fp']} gamma={cert['gamma']:.4f}", flush=True)
                        cid = f"W3_GROWN_{pname}_e{ei}_n{cert['n']}_k{cert['k']}_d{cert['dZ']}"
                        npz[cid + "_G1"] = g1
                        npz[cid + "_G0"] = g0
                        champions.append(dict(id=cid, source=f"grown_{pname}", **cert))
                        break

    if champions:
        np.savez(os.path.join(T4_DIR, "waveB_compact_d3.npz"), **npz)
        with open(os.path.join(T4_DIR, "waveB_compact_d3.json"), "w") as f:
            json.dump(champions, f, indent=2)
    print(f"\nWAVE B DONE! Found {len(champions)} compact d=3 record-breakers!", flush=True)


if __name__ == "__main__":
    main()
