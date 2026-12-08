"""Probe non-monomial kernel extensions on:
1. Klein quartic 24->4 (d=3): can we extend to 24->5? Or find 24->5 from G_0={X,Y,Z} via non-monomials?
2. A^2(F_8) 64->8 (d=4): can we extend to 64->9? Or get 64->9/10 from G_0={1,x,y,x^2,y^2} using non-monomials?
3. A^2(F_8) 64->10 (d=3): can we extend to 64->11 or 64->12 (BEATING 24->4 rate 1/6)?!
4. P^2(F_8) 73->4 (d=5): can we extend to 73->5 or 73->6 (d=5)?!
5. A^2(F_8) d=5 via non-monomial stabilizer addition to G_0={1,x,y,x^2,y^2} (kill 4-point rectangles!).
"""
import numpy as np
from gf import F8, twisted_triples
from mis import mis_with_rank
from verify import full_verify
from kernel_search import linear_kernel, filter_valid_extensions
from baselines import eval_affine_monomials, projective_points, eval_projective_monomials


def probe_extension(name, G1, G0):
    M = np.vstack([G1, G0])
    K = linear_kernel(M)
    print(f"\n--- {name}: n={M.shape[1]}, k={len(G1)}, r={len(G0)}, dim K_lin(M)={len(K)} ---")
    ext, exh = filter_valid_extensions(M, K, max_enum=600000, want_even=False, n_samples=300000)
    print(f"  exhaustive={exh}, valid non-monomial logical extensions found={len(ext)}")
    if len(ext) > 0:
        # Try CP-SAT MIS over ALL found extensions to add as many simultaneously as possible!
        sel, info = mis_with_rank(F8, M, ext, time_limit=30, verbose=False)
        # Wait: mis_with_rank expects S (stabilizers) to have T=0, while M has G1 with tau=1!
        # Let's just test adding one at a time or greedy + verify!
        new_G1 = np.vstack([G1, ext[:1]])
        res = full_verify(F8, new_G1, G0, wmax=6)
        print("  EXTENDED +1 VERIFY:", res)
        # Try recursive greedy extension!
        cur_G1 = new_G1
        while True:
            cur_M = np.vstack([cur_G1, G0])
            cur_K = linear_kernel(cur_M)
            cur_ext, _ = filter_valid_extensions(cur_M, cur_K, max_enum=600000, want_even=False, n_samples=200000)
            if len(cur_ext) == 0:
                break
            cur_G1 = np.vstack([cur_G1, cur_ext[:1]])
            res2 = full_verify(F8, cur_G1, G0, wmax=6)
            print(f"  FURTHER EXTENDED k={len(cur_G1)} VERIFY:", res2)
            if not res2["ok"]:
                break
    return ext


def probe_from_g0(name, G0, base_monomials, n_samples=300000, time_limit=60, wmax=5):
    """Harvest BOTH monomials AND non-monomial vectors from K_lin(G0) and run CP-SAT MIS!"""
    K = linear_kernel(G0)
    print(f"\n=== KERNEL + MONOMIAL MIS: {name} (n={G0.shape[1]}, r={len(G0)}, dim K_lin(G0)={len(K)}) ===")
    nonmon, exh = filter_valid_extensions(G0, K, max_enum=600000, want_even=False, n_samples=n_samples)
    print(f"  exhaustive={exh}, harvested candidates from K_lin(G0)={len(nonmon)}")
    # Merge with base_monomials (dedup up to scalar)
    seen = set()
    pool = []
    for arr in (base_monomials, nonmon):
        for v in arr:
            nz = np.nonzero(v)[0]
            if len(nz) == 0:
                continue
            vn = F8.mul[F8.inv[int(v[nz[0]])], v]
            key = vn.tobytes()
            if key not in seen:
                seen.add(key)
                pool.append(vn)
    pool = np.array(pool, dtype=np.uint8)
    print(f"  merged unique candidate pool={len(pool)} (cap at 350 for CP-SAT speed)")
    if len(pool) > 350:
        # Keep all base_monomials first + random subset of non-monomials
        pool = pool[:350]
    sel, info = mis_with_rank(F8, G0, pool, time_limit=time_limit)
    print("  MIS info:", info)
    if sel is not None:
        G1 = pool[sel]
        res = full_verify(F8, G1, G0, wmax=wmax)
        print("  RESULT:", res)
        return G1, G0, res
    return None


def main():
    # 1. Klein quartic 24->4 (d=3)
    p2 = projective_points(F8, 2)
    X, Y, Z = p2[:, 0], p2[:, 1], p2[:, 2]
    kq = p2[(F8.vmul(F8.pw(X, 3), Y) ^ F8.vmul(F8.pw(Y, 3), Z) ^ F8.vmul(F8.pw(Z, 3), X)) == 0]
    exps_kq, V_kq = eval_projective_monomials(F8, kq, deg_mod=1)
    idx_kq = {e: i for i, e in enumerate(exps_kq)}
    S_kq = V_kq[[idx_kq[(1, 0, 0)], idx_kq[(0, 1, 0)], idx_kq[(0, 0, 1)]]]
    G1_kq = V_kq[[idx_kq[e] for e in [(1, 2, 5), (2, 5, 1), (5, 1, 2), (5, 5, 5)]]]
    probe_extension("Klein quartic 24->4", G1_kq, S_kq)
    probe_from_g0("Klein quartic G0={X,Y,Z}", S_kq, V_kq, n_samples=400000, time_limit=60, wmax=5)

    # 2. A^2(F_8) d=4 (64->8)
    pts, exps_a2, V_a2 = eval_affine_monomials(F8, 2)
    idx_a2 = {e: i for i, e in enumerate(exps_a2)}
    S_a2_d4 = V_a2[[idx_a2[e] for e in [(0, 0), (1, 0), (0, 1), (2, 0), (0, 2)]]]
    G1_a2_d4 = V_a2[[idx_a2[e] for e in [(1, 3), (2, 2), (2, 4), (3, 1), (3, 4), (4, 2), (4, 3), (4, 4)]]]
    probe_extension("A^2(F_8) 64->8 (d=4)", G1_a2_d4, S_a2_d4)

    # 3. A^2(F_8) d=3 (64->10)
    S_a2_d3 = V_a2[[idx_a2[e] for e in [(0, 0), (1, 0), (0, 1)]]]
    G1_a2_d3 = V_a2[[idx_a2[e] for e in [(1, 3), (1, 4), (2, 2), (2, 4), (4, 1), (4, 2), (4, 3), (6, 2), (6, 7), (7, 4)]]]
    probe_extension("A^2(F_8) 64->10 (d=3)", G1_a2_d3, S_a2_d3)

    # 4. P^2(F_8) d=5 (73->4)
    exps_p2_3, V_p2_3 = eval_projective_monomials(F8, p2, deg_mod=3)
    idx_p2_3 = {e: i for i, e in enumerate(exps_p2_3)}
    low3 = [e for e in exps_p2_3 if sum(e) == 3 and 0 in e]
    S_p2_d5 = V_p2_3[[idx_p2_3[e] for e in low3]]
    cand3 = [i for e, i in idx_p2_3.items() if e not in set(low3)]
    sel3, _ = mis_with_rank(F8, S_p2_d5, V_p2_3[cand3], time_limit=20, verbose=False)
    G1_p2_d5 = V_p2_3[[cand3[i] for i in sel3]]
    probe_extension("P^2(F_8) 73->4 (d=5)", G1_p2_d5, S_p2_d5)

    # 5. A^2(F_8): can we add EVEN-weight non-monomial stabilizers to S_a2_d4={1,x,y,x^2,y^2} to push d_Z >= 5?!
    K_d4 = linear_kernel(S_a2_d4)
    print(f"\n=== A^2(F_8) non-monomial EVEN-weight stabilizer search from G0={{1,x,y,x^2,y^2}} (dim K={len(K_d4)}) ===")
    even_ext, exh = filter_valid_extensions(S_a2_d4, K_d4, max_enum=200000, want_even=True, n_samples=200000)
    print(f"  found {len(even_ext)} even-weight non-monomial stabilizers in K_lin(S_a2_d4)")
    # Test if adding 1 or 2 raises d_Z from 4 to 5!
    from verify import exact_dz
    for i in range(min(20, len(even_ext))):
        S_new = np.vstack([S_a2_d4, even_ext[i:i + 1]])
        # check d(S_new^perp) using a dummy logical (or test if any 4 cols of S_new are dependent!)
        # Quick check: test on the 4-point rectangle [0, 1, 8, 9] first!
        sub = S_new[:, [0, 1, 8, 9]]
        if F8.rank(sub) == 4:
            # Check exact dZ with a single valid logical!
            K2 = linear_kernel(S_new)
            log2, _ = filter_valid_extensions(S_new, K2, max_enum=200000, want_even=False, n_samples=100000)
            if len(log2) > 0:
                dZ, supp, _ = exact_dz(F8, log2[:1], S_new, wmax=6)
                print(f"    stab #{i} kills [0,1,8,9]! dim K2={len(K2)}, log_found={len(log2)}, dZ={dZ}, supp={supp}")


if __name__ == "__main__":
    main()
