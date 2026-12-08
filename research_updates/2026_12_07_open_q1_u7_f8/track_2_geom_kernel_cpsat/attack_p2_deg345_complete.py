"""Complete stabilizer-drop sweep on P^2(F_8) deg=3 (d=5), deg=4 (d=6), deg=5 (d=7)
to squeeze out the absolute maximum k at d=5, 6, 7!"""
import numpy as np
from itertools import combinations
from gf import F8, twisted_triples
from mis import mis_with_rank
from verify import full_verify
from baselines import projective_points
from attack_p2_and_ovoids import eval_proj_monomials_fast


def main():
    p2 = projective_points(F8, 2)
    saved = {}

    # 1. deg=3 (9 even-wt cubics): test ALL C(9,2)=36 drops of 2 stabs (r=7) for d_Z = 5!
    print("=== 1. P^2(F_8) deg=3 (r=7): ALL 36 drop-2 subsets ===")
    exps3, V3 = eval_proj_monomials_fast(F8, p2, deg_mod=3)
    idx3 = {e: i for i, e in enumerate(exps3)}
    low3 = [e for e in exps3 if sum(e) == 3 and 0 in e]
    best_d5 = (0, None)
    for drop in combinations(low3, 2):
        stabs = [e for e in low3 if e not in drop]
        S = V3[[idx3[e] for e in stabs]]
        cand = [i for e, i in idx3.items() if e not in set(stabs)]
        sel, _ = mis_with_rank(F8, S, V3[cand], time_limit=10, verbose=False)
        if sel and len(sel) >= 6:
            G1 = V3[[cand[i] for i in sel]]
            res = full_verify(F8, G1, S, wmax=6)
            if res["ok"] and res["dZ"] >= 5:
                print(f"  HIT d=5! drop={drop}: r=7, k={len(sel)}, dZ={res['dZ']}, fp={res['fp']}, gamma={res['gamma']:.4f}")
                if len(sel) > best_d5[0]:
                    best_d5 = (len(sel), (G1, S, res))
    if best_d5[1]:
        saved["p2_d5_r7_G1"], saved["p2_d5_r7_G0"] = best_d5[1][0], best_d5[1][1]
    else:
        print("  No r=7 subset achieved dZ>=5 with k>=6.")

    # Also test ALL 9 drop-1 subsets of deg=3 (r=8) for dZ=5!
    print("\n=== 2. P^2(F_8) deg=3 (r=8): ALL 9 drop-1 subsets ===")
    for drop in low3:
        stabs = [e for e in low3 if e != drop]
        S = V3[[idx3[e] for e in stabs]]
        cand = [i for e, i in idx3.items() if e not in set(stabs)]
        sel, _ = mis_with_rank(F8, S, V3[cand], time_limit=10, verbose=False)
        if sel:
            G1 = V3[[cand[i] for i in sel]]
            res = full_verify(F8, G1, S, wmax=6)
            print(f"  drop={drop}: r=8, k={len(sel)}, dZ={res['dZ']}, fp={res['fp']}, gamma={res['gamma']:.4f}")
            if res["ok"] and res["dZ"] == 5 and "p2_d5_r8_G1" not in saved:
                saved["p2_d5_r8_G1"], saved["p2_d5_r8_G0"] = G1, S

    # 3. deg=5 (15 even-wt quintics, drop 2 from bad orbits -> r=13, test dropping 1 more -> r=12 for dZ=7!)
    print("\n=== 3. P^2(F_8) deg=5 (r=13 and r=12): hunting dZ=7 with k>=3 ===")
    exps5, V5 = eval_proj_monomials_fast(F8, p2, deg_mod=5)
    idx5 = {e: i for i, e in enumerate(exps5)}
    low5 = [e for e in exps5 if sum(e) == 5 and 0 in e]
    # Check both non-isomorphic drop-2 pairs from the 2 bad orbits {(0,2,3),(2,3,0),(3,0,2)} and {(0,3,2),(3,2,0),(2,0,3)}
    for pair in [{(0, 2, 3), (0, 3, 2)}, {(0, 2, 3), (2, 0, 3)}]:
        base5 = [e for e in low5 if e not in pair]
        S = V5[[idx5[e] for e in base5]]
        cand = [i for e, i in idx5.items() if e not in set(base5)]
        sel, _ = mis_with_rank(F8, S, V5[cand], time_limit=10, verbose=False)
        if sel:
            G1 = V5[[cand[i] for i in sel]]
            res = full_verify(F8, G1, S, wmax=8)
            print(f"  deg=5 drop={pair}: r=13, k={len(sel)}, dZ={res['dZ']}, fp={res['fp']}, gamma={res['gamma']:.4f}")
            if res["ok"] and res["dZ"] >= 7:
                saved["p2_d7_r13_G1"], saved["p2_d7_r13_G0"] = G1, S
        # Try dropping 1 more (r=12)
        for extra in base5:
            stabs = [e for e in base5 if e != extra]
            S2 = V5[[idx5[e] for e in stabs]]
            cand2 = [i for e, i in idx5.items() if e not in set(stabs)]
            sel2, _ = mis_with_rank(F8, S2, V5[cand2], time_limit=10, verbose=False)
            if sel2 and len(sel2) >= 3:
                G1_2 = V5[[cand2[i] for i in sel2]]
                res2 = full_verify(F8, G1_2, S2, wmax=8)
                if res2["ok"] and res2["dZ"] >= 6:
                    print(f"    drop+{extra}: r=12, k={len(sel2)}, dZ={res2['dZ']}, fp={res2['fp']}, gamma={res2['gamma']:.4f}")
                    if res2["dZ"] >= 7:
                        saved["p2_d7_r12_G1"], saved["p2_d7_r12_G0"] = G1_2, S2

    # 4. Also check deg=4 drop={(0,1,3),(0,3,1)} + ALL 12 even-wt deg=4 non-monomials? Already saved 73->5 (d=6)!
    exps4, V4 = eval_proj_monomials_fast(F8, p2, deg_mod=4)
    idx4 = {e: i for i, e in enumerate(exps4)}
    base4 = [e for e in exps4 if sum(e) == 4 and 0 in e and e not in {(0, 1, 3), (0, 3, 1)}]
    S4 = V4[[idx4[e] for e in base4]]
    cand4 = [i for e, i in idx4.items() if e not in set(base4)]
    sel4, _ = mis_with_rank(F8, S4, V4[cand4], time_limit=15, verbose=False)
    saved["p2_d6_r10_G1"] = V4[[cand4[i] for i in sel4]]
    saved["p2_d6_r10_G0"] = S4

    np.savez("p2_highd_champions.npz", **saved)
    print("\nSaved p2_highd_champions.npz!", list(saved.keys()))


if __name__ == "__main__":
    main()
