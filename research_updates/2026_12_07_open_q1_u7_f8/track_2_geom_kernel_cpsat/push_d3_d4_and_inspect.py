"""Inspect 64->14 (d=3) & 73->15 (d=3), push A^2(F_8) d=3 to 15/16+, push P^2(F_8) d=3 to 16/17/18+,
test A^2(F_8) d=4 with shifted/sheared monomials (memory-safe), and test strips n=32, 48!"""
import numpy as np
from gf import F8, twisted_triples
from mis import mis_with_rank
from verify import full_verify
from baselines import eval_affine_monomials, projective_points, eval_projective_monomials


def inspect_and_save_p2_d3():
    print("================ 1. INSPECT & PUSH P^2(F_8) (n=73, d=3) ================")
    p2 = projective_points(F8, 2)
    n = len(p2)
    exps, V_mon = eval_projective_monomials(F8, p2, deg_mod=1)
    idx = {e: i for i, e in enumerate(exps)}
    S = V_mon[[idx[(1, 0, 0)], idx[(0, 1, 0)], idx[(0, 0, 1)]]]

    # Tag every candidate with its label!
    cands, labels = [], []
    for e, v in zip(exps, V_mon):
        if e not in {(1, 0, 0), (0, 1, 0), (0, 0, 1)}:
            cands.append(v)
            labels.append(f"mon{e}")

    for li, (a, b, c) in enumerate(p2):
        val = F8.vmul(a, p2[:, 0]) ^ F8.vmul(b, p2[:, 1]) ^ F8.vmul(c, p2[:, 2])
        on_line = np.nonzero(val == 0)[0]
        S_L = S[:, on_line]
        for r1, r2 in ((0, 1), (0, 2), (1, 2)):
            if F8.rank(S_L[[r1, r2]]) == 2:
                U, W = S_L[r1], S_L[r2]
                break
        for e1, e2 in ((2, 6), (4, 4), (6, 2)):
            v = np.zeros(n, dtype=np.uint8)
            v[on_line] = F8.vmul(F8.pw(U, e1), F8.pw(W, e2))
            cands.append(v)
            labels.append(f"L({a},{b},{c})_{e1}_{e2}")

    # Dedup
    seen = {}
    pool, plabels = [], []
    for v, lab in zip(cands, labels):
        nz = np.nonzero(v)[0]
        if len(nz) == 0:
            continue
        vn = F8.mul[F8.inv[int(v[nz[0]])], v]
        key = vn.tobytes()
        if key not in seen:
            seen[key] = lab
            pool.append(vn)
            plabels.append(lab)
    pool = np.array(pool, dtype=np.uint8)
    sel, info = mis_with_rank(F8, S, pool, time_limit=60)
    G1 = pool[sel]
    res = full_verify(F8, G1, S, wmax=5)
    print("  73->15 RESULT:", res)
    print("  Selected labels & weights:")
    for i in sel:
        print(f"    {plabels[i]:24s} wt={int(np.count_nonzero(pool[i]))}")
    # Also check how many points of P^2 are in union of supports of G1
    used = np.any(G1 != 0, axis=0)
    print(f"  Total points in union of supports of G1: {int(used.sum())} / {n}")
    return G1, S, res


def inspect_and_push_a2_d3():
    print("\n================ 2. INSPECT & PUSH A^2(F_8) (n=64, d=3) ================")
    pts, exps, V_mon = eval_affine_monomials(F8, 2)
    n = len(pts)
    idx = {e: i for i, e in enumerate(exps)}
    S = V_mon[[idx[(0, 0)], idx[(1, 0)], idx[(0, 1)]]]

    cands, labels = [], []
    for e, v in zip(exps, V_mon):
        if e not in {(0, 0), (1, 0), (0, 1)}:
            cands.append(v)
            labels.append(f"mon{e}")

    # All 72 affine lines with shifts s=0,1 (and let's also try s=0,1,2,3!)
    for b in (0, 1):
        for a in range(8) if b == 1 else [1]:
            for c in range(8):
                on_l = np.nonzero((F8.vmul(a, pts[:, 0]) ^ F8.vmul(b, pts[:, 1])) == c)[0]
                t = pts[on_l, 0] if b == 1 else pts[on_l, 1]
                for s in (0, 1):
                    ts = t ^ s
                    for e in (2, 4, 6):
                        v = np.zeros(n, dtype=np.uint8)
                        v[on_l] = F8.pw(ts, e)
                        cands.append(v)
                        labels.append(f"L({a},{b},{c})_s{s}_e{e}")

    seen = {}
    pool, plabels = [], []
    for v, lab in zip(cands, labels):
        nz = np.nonzero(v)[0]
        if len(nz) == 0:
            continue
        vn = F8.mul[F8.inv[int(v[nz[0]])], v]
        key = vn.tobytes()
        if key not in seen:
            seen[key] = lab
            pool.append(vn)
            plabels.append(lab)
    pool = np.array(pool, dtype=np.uint8)
    sel, info = mis_with_rank(F8, S, pool, time_limit=60)
    G1 = pool[sel]
    res = full_verify(F8, G1, S, wmax=5)
    print("  64->14 RESULT:", res)
    print("  Selected labels & weights:")
    for i in sel:
        print(f"    {plabels[i]:24s} wt={int(np.count_nonzero(pool[i]))}")
    used = np.any(G1 != 0, axis=0)
    print(f"  Total points in union of supports of G1: {int(used.sum())} / {n}")

    # NOW: Can we add EVEN MORE logicals via kernel extension on 64->14?!
    from kernel_search import linear_kernel, filter_valid_extensions
    M = np.vstack([G1, S])
    K = linear_kernel(M)
    ext, exh = filter_valid_extensions(M, K, max_enum=600000, n_samples=200000)
    print(f"  64->14 kernel extension: dimK={len(K)}, exh={exh}, ext={len(ext)}")
    return G1, S, res


def test_a2_d4_shifted_safe():
    """Test A^2(F_8) d=4 with shifted monomials (a,b in {0,1} -> 4 origins, ~144 cands)
    and sheared monomials (x + c*y)^u * y^v (c in 0..7 -> ~288 cands) — NO OOM!"""
    print("\n================ 3. A^2(F_8) (n=64, d=4) SHIFTED & SHEARED MONOMIALS (SAFE) ================")
    pts, exps, V_mon = eval_affine_monomials(F8, 2)
    idx = {e: i for i, e in enumerate(exps)}
    S = V_mon[[idx[e] for e in [(0, 0), (1, 0), (0, 1), (2, 0), (0, 2)]]]
    x, y = pts[:, 0], pts[:, 1]

    for label, make_cands in [
        ("shifted_4origins", lambda: [F8.vmul(F8.pw(x ^ a, u), F8.pw(y ^ b, v))
                                      for a in (0, 1) for b in (0, 1) for u in range(1, 7) for v in range(1, 7)]),
        ("sheared_8slopes", lambda: [F8.vmul(F8.pw(x ^ F8.vmul(c, y), u), F8.pw(y, v))
                                     for c in range(8) for u in range(1, 7) for v in range(1, 7)]),
    ]:
        raw = make_cands()
        seen = set()
        pool = []
        for v in raw:
            nz = np.nonzero(v)[0]
            if len(nz) == 0:
                continue
            vn = F8.mul[F8.inv[int(v[nz[0]])], v]
            key = vn.tobytes()
            if key not in seen:
                seen.add(key)
                pool.append(vn)
        pool = np.array(pool, dtype=np.uint8)
        sel, info = mis_with_rank(F8, S, pool, time_limit=45, verbose=True)
        if sel:
            G1 = pool[sel]
            res = full_verify(F8, G1, S, wmax=5)
            print(f"  {label}: k={len(sel)}, dZ={res['dZ']}, rate={res['rate']:.4f}, fp={res['fp']}, gamma={res['gamma']:.4f}, ok={res['ok']}")


def test_strips_safe():
    print("\n================ 4. STRIPS S_4 x F_8 (n=32) AND S_6 x F_8 (n=48) ================")
    pts_full, exps_full, V_full = eval_affine_monomials(F8, 2)
    idx_full = {e: i for i, e in enumerate(exps_full)}
    for sname, Sset in [("S4_subspace", [0, 1, 2, 3]), ("S6_drop67", [0, 1, 2, 3, 4, 5])]:
        mask = np.isin(pts_full[:, 0], Sset)
        pts = pts_full[mask]
        n = len(pts)
        x, y = pts[:, 0], pts[:, 1]
        cands = []
        # Line indicators [x == s] * (y + c)^e
        for s in Sset:
            on_s = (x == s)
            for c in (0, 1):
                yc = y ^ c
                for e in (2, 4, 6):
                    v = np.zeros(n, dtype=np.uint8)
                    v[on_s] = F8.pw(yc[on_s], e)
                    cands.append(v)
        # Monomials x^u y^v and (x+1)^u y^v
        for a in (0, 1):
            xa = x ^ a
            for u in range(0, 7):
                for ve in range(0, 7):
                    cands.append(F8.vmul(F8.pw(xa, u), F8.pw(y, ve)))
        seen = set()
        pool = []
        for v in cands:
            nz = np.nonzero(v)[0]
            if len(nz) == 0:
                continue
            vn = F8.mul[F8.inv[int(v[nz[0]])], v]
            key = vn.tobytes()
            if key not in seen:
                seen.add(key)
                pool.append(vn)
        pool = np.array(pool, dtype=np.uint8)
        for dlabel, stab_e in [("d3", [(0, 0), (1, 0), (0, 1)]), ("d4", [(0, 0), (1, 0), (0, 1), (2, 0), (0, 2)])]:
            S = V_full[[idx_full[e] for e in stab_e]][:, mask]
            sel, info = mis_with_rank(F8, S, pool, time_limit=30, verbose=False)
            if sel:
                G1 = pool[sel]
                res = full_verify(F8, G1, S, wmax=6)
                print(f"  {sname:14s} (n={n}) {dlabel}: k={len(sel):2d}, dZ={res['dZ']}, rate={res['rate']:.4f}, fp={res['fp']:2d}, gamma={res['gamma']:.4f}, ok={res['ok']}")


if __name__ == "__main__":
    g1_73, s_73, _ = inspect_and_save_p2_d3()
    g1_64, s_64, _ = inspect_and_push_a2_d3()
    np.savez("d3_champions.npz", p2_G1=g1_73, p2_G0=s_73, a2_G1=g1_64, a2_G0=s_64)
    test_a2_d4_shifted_safe()
    test_strips_safe()
