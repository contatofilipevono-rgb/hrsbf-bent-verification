"""LNS non-monomial search on Q^-(3,8) & Tits Ovoid (n=65, d=4,5) + exhaustive P^2(F_8) deg=3,4,5,6 stabilizer drop search."""
import numpy as np
from gf import F8, twisted_triples
from mis import mis_with_rank
from verify import full_verify
from baselines import projective_points
from attack_p2_and_ovoids import eval_proj_monomials_fast
from push_nonmonomial_champions import lns_nonmonomial


def build_ovoids():
    p3 = projective_points(F8, 3)
    X, Y, Z, W = p3[:, 0], p3[:, 1], p3[:, 2], p3[:, 3]
    qminus = p3[(F8.vmul(X, Y) ^ F8.pw(Z, 2) ^ F8.vmul(Z, W) ^ F8.pw(W, 2)) == 0]
    tits = []
    for x in range(8):
        for y in range(8):
            w = int(F8.mul[x, y]) ^ int(F8.powt[x, 6]) ^ int(F8.powt[y, 4])
            tits.append([1, x, y, w])
    tits.append([0, 0, 0, 1])
    tits = np.array(tits, dtype=np.uint8)
    return qminus, tits


def main():
    qminus, tits = build_ovoids()

    # 1. Q^-(3,8) d=4 (start from 65->7)
    exps, V = eval_proj_monomials_fast(F8, qminus, deg_mod=1)
    idx = {e: i for i, e in enumerate(exps)}
    S_qm = V[[idx[e] for e in [(1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)]]]
    G1_qm = V[[idx[e] for e in [(1, 0, 2, 5), (1, 0, 4, 3), (3, 0, 1, 4), (3, 0, 2, 3), (3, 4, 5, 3), (4, 4, 0, 0), (4, 5, 2, 4)]]]
    best_qm_d4 = lns_nonmonomial("Q^-(3,8) d=4", G1_qm, S_qm, n_iters=18, drop_k=2, n_samples=250000, wmax=5, seed=11)

    # 2. Tits Ovoid d=4 (start from 65->7)
    exps_t, V_t = eval_proj_monomials_fast(F8, tits, deg_mod=1)
    idx_t = {e: i for i, e in enumerate(exps_t)}
    S_t = V_t[[idx_t[e] for e in [(1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)]]]
    G1_t = V_t[[idx_t[e] for e in [(0, 4, 4, 0), (1, 5, 2, 0), (2, 1, 4, 1), (4, 2, 1, 1), (4, 5, 6, 0), (4, 6, 5, 0), (6, 6, 3, 0)]]]
    best_tits_d4 = lns_nonmonomial("Tits Ovoid d=4", G1_t, S_t, n_iters=18, drop_k=2, n_samples=250000, wmax=5, seed=12)

    # 3. Q^-(3,8) d=5 (start from 65->3)
    exps2, V2 = eval_proj_monomials_fast(F8, qminus, deg_mod=2)
    idx2 = {e: i for i, e in enumerate(exps2)}
    low2 = [e for e in exps2 if sum(e) == 2 and int(np.count_nonzero(V2[idx2[e]])) % 2 == 0]
    S_qm2 = V2[[idx2[e] for e in low2]]
    cand2 = [i for e, i in idx2.items() if e not in set(low2)]
    sel2, _ = mis_with_rank(F8, S_qm2, V2[cand2], time_limit=20, verbose=False)
    G1_qm2 = V2[[cand2[i] for i in sel2]]
    best_qm_d5 = lns_nonmonomial("Q^-(3,8) d=5", G1_qm2, S_qm2, n_iters=12, drop_k=1, n_samples=250000, wmax=6, seed=13)

    # 4. P^2(F_8) deg=3 (d=5, start from 73->5 with r=8!) and deg=5 (d=7, start from 73->2 with r=13!)
    p2 = projective_points(F8, 2)
    exps3, V3 = eval_proj_monomials_fast(F8, p2, deg_mod=3)
    idx3 = {e: i for i, e in enumerate(exps3)}
    low3 = [e for e in exps3 if sum(e) == 3 and 0 in e and e != (2, 1, 0)]
    S_p2_d5 = V3[[idx3[e] for e in low3]]
    cand3 = [i for e, i in idx3.items() if e not in set(low3)]
    sel3, _ = mis_with_rank(F8, S_p2_d5, V3[cand3], time_limit=20, verbose=False)
    G1_p2_d5 = V3[[cand3[i] for i in sel3]]
    best_p2_d5 = lns_nonmonomial("P^2(F_8) d=5 (r=8)", G1_p2_d5, S_p2_d5, n_iters=12, drop_k=2, n_samples=250000, wmax=6, seed=14)

    # Also test P^2(F_8) deg=4 dropping 3 stabilizers (r=9) — can d_Z stay 6 with k >= 6?!
    print("\n=== P^2(F_8) deg=4 (r=9) drop-3 scan ===")
    exps4, V4 = eval_proj_monomials_fast(F8, p2, deg_mod=4)
    idx4 = {e: i for i, e in enumerate(exps4)}
    base4 = [e for e in exps4 if sum(e) == 4 and 0 in e and e not in {(0, 1, 3), (0, 3, 1)}]
    for extra in base4:
        stabs = [e for e in base4 if e != extra]
        S = V4[[idx4[e] for e in stabs]]
        cand = [i for e, i in idx4.items() if e not in set(stabs)]
        sel, _ = mis_with_rank(F8, S, V4[cand], time_limit=15, verbose=False)
        if sel and len(sel) >= 5:
            G1 = V4[[cand[i] for i in sel]]
            res = full_verify(F8, G1, S, wmax=7)
            print(f"  drop {extra}: r={len(stabs)}, k={len(sel)}, dZ={res['dZ']}, fp={res['fp']}, gamma={res['gamma']:.4f}")

    # Also test P^2(F_8) deg=6 (can we get d_Z = 8?!)
    print("\n=== P^2(F_8) deg=6 scan ===")
    exps6, V6 = eval_proj_monomials_fast(F8, p2, deg_mod=6)
    idx6 = {e: i for i, e in enumerate(exps6)}
    low6 = [e for e in exps6 if sum(e) == 6 and 0 in e]
    S6 = V6[[idx6[e] for e in low6]]
    T6 = twisted_triples(F8, S6)
    print(f"  deg=6 even low={len(low6)}, T_nz={int(np.count_nonzero(T6))}")

    np.savez(
        "lns_best_ovoids.npz",
        qm_d4_G1=best_qm_d4, qm_d4_G0=S_qm,
        tits_d4_G1=best_tits_d4, tits_d4_G0=S_t,
        qm_d5_G1=best_qm_d5, qm_d5_G0=S_qm2,
        p2_d5_G1=best_p2_d5, p2_d5_G0=S_p2_d5,
    )
    print("\nSaved lns_best_ovoids.npz!")


if __name__ == "__main__":
    main()
