"""Exact factorizable p(x)*q(y) + line-indicator + shifted monomial CP-SAT search on:
  - A^2(F_8) (n=64) at d=3 (beat 64->12?) and d=4 (beat 64->8?!)
  - S_6 x F_8 (n=48) at d=3 and d=4
  - S_4 x F_8 (n=32) at d=3 and d=4
  - Also P^2(F_8) (n=73) at d=3 with line indicators (predict >= 73->13!) and d=5,6!
"""
import numpy as np
from gf import F8, twisted_triples
from mis import mis_with_rank
from verify import full_verify
from baselines import eval_affine_monomials, projective_points, eval_projective_monomials


def test_p2_d3_with_line_indicators():
    """Verify our exact algebraic prediction: P^2(F_8) d=3 has 10 torus monomials + 3 coordinate line logicals = 73 -> 13!
    Wait: what if we also add ALL 73 line-indicator logicals (one on every line of P^2(F_8)) to the CP-SAT pool?!
    Every line L in P^2(F_8) has 9 points (= P^1(F_8)), on which G_0={X,Y,Z} restricts to rank 2 ({U,V}),
    so EVERY line L has 3 valid 9->1 logicals supported on L! That's 73*3 = 219 structured non-monomial candidates!"""
    print("\n================ 1. P^2(F_8) (n=73, d=3): MONOMIALS + ALL 73-LINE INDICATORS ================")
    p2 = projective_points(F8, 2)
    n = len(p2)
    exps, V_mon = eval_projective_monomials(F8, p2, deg_mod=1)
    idx = {e: i for i, e in enumerate(exps)}
    S = V_mon[[idx[(1, 0, 0)], idx[(0, 1, 0)], idx[(0, 0, 1)]]]

    # Generate ALL 73 lines in P^2(F_8): a*X + b*Y + c*Z = 0 for (a,b,c) in P^2(F_8)
    line_cands = []
    for (a, b, c) in p2:
        val = F8.vmul(a, p2[:, 0]) ^ F8.vmul(b, p2[:, 1]) ^ F8.vmul(c, p2[:, 2])
        on_line = np.nonzero(val == 0)[0]
        assert len(on_line) == 9
        # Restrict S to on_line -> rank 2 -> take 2 independent coords U, V on the line
        S_L = S[:, on_line]
        # Pick 2 independent rows of S_L
        R, piv = F8.rref(S_L.T)  # not needed, just check pairs of rows
        for r1, r2 in ((0, 1), (0, 2), (1, 2)):
            if F8.rank(S_L[[r1, r2]]) == 2:
                U, W = S_L[r1], S_L[r2]
                break
        # On P^1(F_8), valid logicals orthogonal to {U, W} are U^2 W^6, U^4 W^4, U^6 W^2 (all deg 8 = 1 mod 7, wt 7!)
        for e1, e2 in ((2, 6), (4, 4), (6, 2)):
            v = np.zeros(n, dtype=np.uint8)
            v[on_line] = F8.vmul(F8.pw(U, e1), F8.pw(W, e2))
            line_cands.append(v)

    # Merge monomials + all 219 line logicals!
    seen = set()
    pool = []
    for arr in (V_mon, np.array(line_cands, dtype=np.uint8)):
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
    print(f"  P^2(F_8) d=3 pool: {len(V_mon)} monomials + {len(line_cands)} line logicals -> {len(pool)} unique")
    sel, info = mis_with_rank(F8, S, pool, time_limit=60)
    print("  MIS info:", info)
    if sel:
        G1 = pool[sel]
        res = full_verify(F8, G1, S, wmax=5)
        print("  RESULT:", res)
        return G1, S, res
    return None


def test_a2_d3_with_all_lines():
    """On A^2(F_8) (n=64, d=3, G_0={1,x,y}): add ALL 72 affine lines (8 pts each, 3 logicals per line)!
    Wait: can we pack > 12 logicals using NON-PARALLEL lines or shifted monomials (x+a)^u (y+b)^v?!"""
    print("\n================ 2. A^2(F_8) (n=64, d=3): SHIFTED MONOMIALS + ALL 72 AFFINE LINES ================")
    pts, exps, V_mon = eval_affine_monomials(F8, 2)
    n = len(pts)
    idx = {e: i for i, e in enumerate(exps)}
    S = V_mon[[idx[(0, 0)], idx[(1, 0)], idx[(0, 1)]]]

    cands = list(V_mon)
    # 1. All 72 affine lines: a*x + b*y = c (8 points each)
    # For each line, parameterize by t = x (if b!=0) or t = y (if b=0), logicals = [on_line] * (t+s)^e for e in {2,4,6}!
    # Wait: on a line of 8 pts, G_0={1,x,y} restricts to {1, t}. Orthogonal logicals on F_8 to {1, t} are:
    # (t + s)^e for e in {2, 4, 6} and ANY shift s in F_8?! Check: sum_{t in F_8} t^a ((t+s)^e)^b!
    # Shifting t -> t + s preserves {1, t}, so EVERY shift s in F_8 gives valid (t+s)^2, (t+s)^4, (t+s)^6!
    lines = []
    for b in (0, 1):
        for a in range(8) if b == 1 else [1]:
            for c in range(8):
                on_l = np.nonzero((F8.vmul(a, pts[:, 0]) ^ F8.vmul(b, pts[:, 1])) == c)[0]
                t = pts[on_l, 0] if b == 1 else pts[on_l, 1]
                for s in (0, 1):  # include shifts 0, 1 first (can expand)
                    ts = t ^ s
                    for e in (2, 4, 6):
                        v = np.zeros(n, dtype=np.uint8)
                        v[on_l] = F8.pw(ts, e)
                        cands.append(v)

    # Deduplicate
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
    print(f"  A^2(F_8) d=3 pool: {len(pool)} unique")
    sel, info = mis_with_rank(F8, S, pool, time_limit=60)
    print("  MIS info:", info)
    if sel:
        G1 = pool[sel]
        res = full_verify(F8, G1, S, wmax=5)
        print("  RESULT:", res)
        return G1, S, res
    return None


def test_a2_d4_shifted_and_factorizable():
    """On A^2(F_8) (n=64, d=4, G_0={1,x,y,x^2,y^2}):
    Test ALL shifted monomials (x+a)^u (y+b)^v (u,v in 1..6, a,b in F_8) — how many are single_ok?!
    Wait: 64 * 36 = 2304 candidates! Filter single_ok first (takes 0.05s!), then run CP-SAT MIS!"""
    print("\n================ 3. A^2(F_8) (n=64, d=4): ALL SHIFTED MONOMIALS (x+a)^u (y+b)^v ================")
    pts, exps, V_mon = eval_affine_monomials(F8, 2)
    idx = {e: i for i, e in enumerate(exps)}
    S = V_mon[[idx[e] for e in [(0, 0), (1, 0), (0, 1), (2, 0), (0, 2)]]]

    x = pts[:, 0]
    y = pts[:, 1]
    cands = []
    for a in range(8):
        xa = x ^ a
        for b in range(8):
            yb = y ^ b
            for u in range(1, 7):
                xau = F8.pw(xa, u)
                for v in range(1, 7):
                    cands.append(F8.vmul(xau, F8.pw(yb, v)))
    # Also add linear-transformed monomials (x + c*y)^u * y^v for c != 0!
    for c in range(1, 8):
        z = x ^ F8.vmul(c, y)
        for u in range(1, 7):
            zu = F8.pw(z, u)
            for v in range(1, 7):
                cands.append(F8.vmul(zu, F8.pw(y, v)))

    # Dedup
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
    print(f"  A^2(F_8) d=4 shifted+sheared pool: {len(pool)} unique")
    # Pre-filter single_ok using mis.forbidden_structure? No, check how many pass single_ok first!
    from mis import forbidden_structure
    stab_ok, single_ok, pairs, triples = forbidden_structure(F8, S, pool)
    n_ok = int(single_ok.sum())
    print(f"  single_ok={n_ok}, pairs={len(pairs)}, triples={len(triples)}")
    if n_ok > 0:
        ok_idx = np.nonzero(single_ok)[0]
        # Solve MIS directly (cap if huge, else solve all!)
        sub_pool = pool[ok_idx]
        sel, info = mis_with_rank(F8, S, sub_pool[:300] if len(sub_pool) > 300 else sub_pool, time_limit=60)
        print("  MIS info:", info)
        if sel:
            G1 = (sub_pool[:300] if len(sub_pool) > 300 else sub_pool)[sel]
            res = full_verify(F8, G1, S, wmax=5)
            print("  RESULT:", res)


def test_strips_with_line_indicators():
    """On S_4 x F_8 (n=32) and S_6 x F_8 (n=48) at d=3 and d=4:
    Add ALL line indicators [x == s] * (y + c)^e AND ALL factorizable p(x) * q(y)!"""
    print("\n================ 4. STRIPS S x F_8 (n=32, 48) WITH LINE INDICATORS & FACTORIZABLES ================")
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
            for c in range(8):
                yc = y ^ c
                for e in range(1, 7):
                    v = np.zeros(n, dtype=np.uint8)
                    v[on_s] = F8.pw(yc[on_s], e)
                    cands.append(v)
        # Shifted monomials (x + a)^u (y + b)^v
        for a in range(8):
            xa = x ^ a
            for b in (0, 1, 2):
                yb = y ^ b
                for u in range(1, 7):
                    for v_e in range(1, 7):
                        cands.append(F8.vmul(F8.pw(xa, u), F8.pw(yb, v_e)))
        # Dedup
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
            sel, info = mis_with_rank(F8, S, pool, time_limit=45, verbose=True)
            if sel:
                G1 = pool[sel]
                res = full_verify(F8, G1, S, wmax=6)
                print(f"  {sname} (n={n}) {dlabel}: k={len(sel)}, dZ={res['dZ']}, rate={res['rate']:.4f}, fp={res['fp']}, gamma={res['gamma']:.4f}, ok={res['ok']}")


if __name__ == "__main__":
    test_p2_d3_with_line_indicators()
    test_a2_d3_with_all_lines()
    test_a2_d4_shifted_and_factorizable()
    test_strips_with_line_indicators()
