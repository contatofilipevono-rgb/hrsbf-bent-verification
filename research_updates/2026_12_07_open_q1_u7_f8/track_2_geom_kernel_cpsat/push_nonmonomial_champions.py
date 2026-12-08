"""Aggressive Non-Monomial Kernel Search + CP-SAT MIS + Beam Search over F_8.

Targets:
1. A^2(F_8) (n=64, r=3, d=3): we already hit 64->12 (rate 0.1875, gamma 1.5237)!
   Push to 64->13, 14, 15, 16 via:
   - CP-SAT MIS over ALL 178+ valid non-monomial extensions of 64->10 (fixed G1_10)
   - Multi-start beam search + CP-SAT over large non-monomial pools in K_lin(G_0)
   - Punctured A^2(F_8) / small n (e.g. removing 1..16 points)
2. P^2(F_8) (n=73, r=3, d=3): push 73->10 (monomial opt) to 73->14, 15, 16+!
3. A^2(F_8) (n=64, r=5, d=4): push past 64->8 (monomial opt) to 64->9 or 64->10 by replacing
   some monomials with non-monomial vectors from K_lin(G_0) (dim 44)!
   Notice: we can drop 1, 2, or 3 logicals from 64->8 (giving k=5, 6, 7), compute K_lin(M)
   (dim ~ 9..16), harvest ALL valid non-monomial extensions, and run CP-SAT MIS to pack >= 9!
4. P^2(F_8) (n=73, deg=4, r=10, d=6): we ALREADY hit 73->5 (d=6, gamma=1.4963)!
   Check ALL non-monomial extensions of 73->5 AND test dropping 1..2 stabilizers from the 10
   to see if d_Z stays 6 with k=6 or k=7!!
"""
import numpy as np
from gf import F8, twisted_triples
from mis import mis_with_rank, solve_mis
from verify import full_verify
from kernel_search import linear_kernel, filter_valid_extensions
from baselines import eval_affine_monomials, projective_points, eval_projective_monomials


def extend_with_cpsat(G1_base, G0, ext_pool, time_limit=30):
    """Given valid (G1_base, G0) and candidate pool ext_pool (each individually orthogonal to [G1_base; G0]),
    find MAXIMUM subset of ext_pool that is mutually twisted 3-orthogonal AND orthogonal to [G1_base; G0]!"""
    M = np.vstack([G1_base, G0])
    m, n = M.shape
    N = len(ext_pool)
    if N == 0:
        return G1_base
    # Build forbidden pairs and triples among ext_pool with respect to M
    G_all = np.vstack([M, ext_pool])
    T = twisted_triples(F8, G_all)
    single_ok = np.ones(N, dtype=bool)
    pairs = set()
    triples = []
    for i in range(N):
        a = m + i
        if T[a, a, a] == 0:
            single_ok[i] = False
            continue
        for j in range(i + 1, N):
            b = m + j
            bad = (T[a, a, b] or T[a, b, b] or T[a, b, a] or T[b, a, b] or T[b, a, a] or T[b, b, a]
                   or T[a, b, :m].any() or T[b, a, :m].any() or T[a, :m, b].any() or T[b, :m, a].any()
                   or T[:m, a, b].any() or T[:m, b, a].any())
            if bad:
                pairs.add((i, j))
    idx = [i for i in range(N) if single_ok[i]]
    for ii, i in enumerate(idx):
        a = m + i
        for jj in range(ii + 1, len(idx)):
            j = idx[jj]
            if (i, j) in pairs:
                continue
            b = m + j
            for ll in range(jj + 1, len(idx)):
                l = idx[ll]
                if (i, l) in pairs or (j, l) in pairs:
                    continue
                c = m + l
                if T[a, b, c] or T[a, c, b] or T[b, a, c] or T[b, c, a] or T[c, a, b] or T[c, b, a]:
                    triples.append((i, j, l))
    cuts = []
    for _ in range(30):
        sel, opt, bnd = solve_mis(N, single_ok, pairs, triples, time_limit=time_limit, workers=8, extra_cuts=cuts)
        if not sel:
            return G1_base
        G_new = np.vstack([G1_base, ext_pool[sel], G0])
        if F8.rank(G_new) == G_new.shape[0]:
            return np.vstack([G1_base, ext_pool[sel]])
        # add rank cut
        R = M.copy()
        chosen = []
        for s in sel:
            row = ext_pool[[s]]
            if F8.rank(np.vstack([R, row])) > len(R):
                R = np.vstack([R, row])
                chosen.append(s)
            else:
                cuts.append(chosen + [s])
                break
    return G1_base


def lns_nonmonomial(name, G1_init, G0, n_iters=12, drop_k=2, n_samples=250000, wmax=6, seed=0):
    """Large Neighborhood Search (destroy & repair via non-monomial kernel + CP-SAT MIS):
    Randomly drop `drop_k` rows from G1, harvest ALL valid non-monomial extensions in K_lin(M_sub)
    (plus the dropped rows), and solve CP-SAT MIS to pack strictly MORE logicals!"""
    rng = np.random.default_rng(seed)
    best_G1 = G1_init.copy()
    print(f"\n=== LNS NON-MONOMIAL SEARCH: {name} (start k={len(best_G1)}, r={len(G0)}, n={G0.shape[1]}) ===")

    # First try pure extension without dropping!
    K = linear_kernel(np.vstack([best_G1, G0]))
    ext, exh = filter_valid_extensions(np.vstack([best_G1, G0]), K, max_enum=600000, n_samples=n_samples, rng=rng)
    print(f"  [init] dim K={len(K)}, exh={exh}, ext={len(ext)}")
    if len(ext) > 0:
        pool = ext[:250]
        cand_G1 = extend_with_cpsat(best_G1, G0, pool, time_limit=20)
        if len(cand_G1) > len(best_G1):
            res = full_verify(F8, cand_G1, G0, wmax=wmax)
            print(f"  [init] UPGRADED k={len(best_G1)} -> {len(cand_G1)}! dZ={res.get('dZ')}, rate={res.get('rate'):.4f}, fp={res.get('fp')}, gamma={res.get('gamma'):.4f}, ok={res.get('ok')}")
            if res["ok"]:
                best_G1 = cand_G1

    for it in range(n_iters):
        k = len(best_G1)
        dk = min(drop_k, k - 1)
        drop_idx = sorted(rng.choice(k, size=dk, replace=False).tolist())
        keep_idx = [i for i in range(k) if i not in drop_idx]
        G1_sub = best_G1[keep_idx]
        M_sub = np.vstack([G1_sub, G0])
        K = linear_kernel(M_sub)
        ext, exh = filter_valid_extensions(M_sub, K, max_enum=500000, n_samples=n_samples, rng=rng)
        # Always include dropped rows in pool so we can at least match k
        pool = np.vstack([best_G1[drop_idx], ext[:220]]) if len(ext) else best_G1[drop_idx]
        # Dedup
        seen = set()
        uniq = []
        for v in pool:
            nz = np.nonzero(v)[0][0]
            vn = F8.mul[F8.inv[int(v[nz])], v]
            key = vn.tobytes()
            if key not in seen:
                seen.add(key)
                uniq.append(vn)
        pool = np.array(uniq, dtype=np.uint8)
        cand_G1 = extend_with_cpsat(G1_sub, G0, pool, time_limit=15)
        if len(cand_G1) > len(best_G1):
            res = full_verify(F8, cand_G1, G0, wmax=wmax)
            print(f"  [iter {it}] BREAKTHROUGH! k={len(best_G1)} -> {len(cand_G1)} (dim K={len(K)}, pool={len(pool)})! dZ={res.get('dZ')}, rate={res.get('rate'):.4f}, fp={res.get('fp')}, gamma={res.get('gamma'):.4f}, ok={res.get('ok')}")
            if res["ok"]:
                best_G1 = cand_G1
                # Also immediately try pure extension on new best!
                K2 = linear_kernel(np.vstack([best_G1, G0]))
                ext2, exh2 = filter_valid_extensions(np.vstack([best_G1, G0]), K2, max_enum=500000, n_samples=n_samples, rng=rng)
                if len(ext2) > 0:
                    c2 = extend_with_cpsat(best_G1, G0, ext2[:220], time_limit=15)
                    if len(c2) > len(best_G1):
                        r2 = full_verify(F8, c2, G0, wmax=wmax)
                        if r2["ok"]:
                            print(f"    +pure ext -> k={len(c2)}! dZ={r2['dZ']}, rate={r2['rate']:.4f}, fp={r2['fp']}, gamma={r2['gamma']:.4f}")
                            best_G1 = c2
        elif len(cand_G1) == len(best_G1) and not np.array_equal(cand_G1, best_G1):
            # Sideways move to diversify!
            res = full_verify(F8, cand_G1, G0, wmax=wmax)
            if res["ok"]:
                best_G1 = cand_G1
                print(f"  [iter {it}] sideways k={len(best_G1)} (dim K={len(K)}, pool={len(pool)}, dZ={res['dZ']})")
        else:
            print(f"  [iter {it}] no gain (dim K={len(K)}, exh={exh}, pool={len(pool)}, got k={len(cand_G1)})")
    return best_G1


def main():
    # 1. A^2(F_8) d=3 (start from 64->10)
    pts, exps_a2, V_a2 = eval_affine_monomials(F8, 2)
    idx_a2 = {e: i for i, e in enumerate(exps_a2)}
    S_a2_d3 = V_a2[[idx_a2[e] for e in [(0, 0), (1, 0), (0, 1)]]]
    G1_a2_d3 = V_a2[[idx_a2[e] for e in [(1, 3), (1, 4), (2, 2), (2, 4), (4, 1), (4, 2), (4, 3), (6, 2), (6, 7), (7, 4)]]]
    best_a2_d3 = lns_nonmonomial("A^2(F_8) d=3", G1_a2_d3, S_a2_d3, n_iters=15, drop_k=2, n_samples=200000, wmax=5, seed=1)

    # 2. A^2(F_8) d=4 (start from 64->8) — TRY TO BREAK 64->8 TO 64->9 or 10!
    S_a2_d4 = V_a2[[idx_a2[e] for e in [(0, 0), (1, 0), (0, 1), (2, 0), (0, 2)]]]
    G1_a2_d4 = V_a2[[idx_a2[e] for e in [(1, 3), (2, 2), (2, 4), (3, 1), (3, 4), (4, 2), (4, 3), (4, 4)]]]
    best_a2_d4 = lns_nonmonomial("A^2(F_8) d=4", G1_a2_d4, S_a2_d4, n_iters=15, drop_k=3, n_samples=250000, wmax=5, seed=2)

    # 3. P^2(F_8) d=6 (start from 73->5!) — TRY TO BREAK 73->5 TO 73->6+!
    p2 = projective_points(F8, 2)
    exps4, V4 = eval_projective_monomials(F8, p2, deg_mod=4)
    idx4 = {e: i for i, e in enumerate(exps4)}
    low4 = [e for e in exps4 if sum(e) == 4 and 0 in e and e not in {(0, 1, 3), (0, 3, 1)}]
    S_p2_d6 = V4[[idx4[e] for e in low4]]
    G1_p2_d6 = V4[[idx4[e] for e in [(2, 1, 1), (5, 2, 4), (5, 4, 2), (6, 1, 4), (6, 4, 1)]]]
    best_p2_d6 = lns_nonmonomial("P^2(F_8) d=6", G1_p2_d6, S_p2_d6, n_iters=12, drop_k=2, n_samples=250000, wmax=7, seed=3)

    # 4. P^2(F_8) d=3 (start from 73->10)
    exps1, V1 = eval_projective_monomials(F8, p2, deg_mod=1)
    idx1 = {e: i for i, e in enumerate(exps1)}
    S_p2_d3 = V1[[idx1[e] for e in [(1, 0, 0), (0, 1, 0), (0, 0, 1)]]]
    G1_p2_d3 = V1[[idx1[e] for e in [(1, 2, 5), (1, 5, 2), (4, 2, 2), (4, 4, 7), (4, 7, 4), (5, 1, 2), (5, 2, 1), (6, 1, 1), (6, 4, 5), (6, 5, 4)]]]
    best_p2_d3 = lns_nonmonomial("P^2(F_8) d=3", G1_p2_d3, S_p2_d3, n_iters=15, drop_k=2, n_samples=200000, wmax=5, seed=4)

    # Save any improved matrices!
    np.savez(
        "lns_best_round1.npz",
        a2_d3_G1=best_a2_d3, a2_d3_G0=S_a2_d3,
        a2_d4_G1=best_a2_d4, a2_d4_G0=S_a2_d4,
        p2_d6_G1=best_p2_d6, p2_d6_G0=S_p2_d6,
        p2_d3_G1=best_p2_d3, p2_d3_G0=S_p2_d3,
    )
    print("\nSaved lns_best_round1.npz!")


if __name__ == "__main__":
    main()
