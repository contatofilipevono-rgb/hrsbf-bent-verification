"""Targeted attack to break d=4 rate > 1/8 over F_8 AND push P^2(F_8) d=4,5,6,7,8:
1. A^3(F_8) (n=512, r=7, G_0={1,x,y,z,x^2,y^2,z^2}, d=4): check monomial MIS rate vs 1/8 (64/512)!
2. Q^-(3,8) (n=65, r=4, d=4): symmetry-orbit monomial pool under O^-(4,8) (break 65->7 to 65->8,9+?!).
3. P^2(F_8) (n=73, r=6, d=4): PGL(3,8)-orbit monomial pool (break 73->6 to 73->10+?!).
4. Glued 2 x A^2(F_8) (n=128, r=6, d=4): check if K_lin of [16 logicals; 6 stabs] allows 17+ logicals!
5. P^2(F_8) deg=6 (d=8?!): find minimal drop of even-wt deg-6 stabilizers making T=0 and check d_Z!
"""
import numpy as np
from itertools import product
from gf import F8, twisted_triples
from mis import mis_with_rank
from verify import full_verify
from kernel_search import linear_kernel, filter_valid_extensions
from baselines import eval_affine_monomials, projective_points
from attack_p2_and_ovoids import eval_proj_monomials_fast


def attack_a3_d4():
    """A^3(F_8) (n=512), G_0 = {1, x, y, z, x^2, y^2, z^2} (r=7, guaranteed d_Z = 4!).
    Purely combinatorial exponent check!
    On A^3(F_8), sum x^a y^b z^c = 1 iff a, b, c are ALL nonzero multiples of 7!
    So we don't even need 512-len vectors to build the forbidden hypergraph — just (a,b,c) in {1..6}^3 (216 candidates!)!
    WAIT A SECOND! That's 1000x faster!"""
    print("\n================ 1. A^3(F_8) (n=512, r=7, d=4) COMBINATORIAL CP-SAT ================")
    stabs = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (2, 0, 0), (0, 2, 0), (0, 0, 2)]
    cands = [(a, b, c) for a in range(1, 7) for b in range(1, 7) for c in range(1, 7)]

    def nz_sum(e1, e2, e3):
        for d in range(3):
            s = 4 * e1[d] + 2 * e2[d] + e3[d]
            if s == 0 or (s % 7) != 0:
                return False
        return True

    def bad_triple(e1, e2, e3):
        return (nz_sum(e1, e2, e3) or nz_sum(e1, e3, e2) or nz_sum(e2, e1, e3)
                or nz_sum(e2, e3, e1) or nz_sum(e3, e1, e2) or nz_sum(e3, e2, e1))

    # Filter single_ok
    single_ok = []
    for e in cands:
        ok = True
        for s in stabs:
            if bad_triple(e, e, s):
                ok = False
                break
            for s2 in stabs:
                if bad_triple(e, s, s2):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            single_ok.append(e)
    print(f"  A^3(F_8) d=4: cands={len(cands)}, single_ok={len(single_ok)}")
    N = len(single_ok)
    pairs = set()
    for i in range(N):
        ei = single_ok[i]
        for j in range(i + 1, N):
            ej = single_ok[j]
            bad = bad_triple(ei, ei, ej) or bad_triple(ei, ej, ej)
            if not bad:
                for s in stabs:
                    if bad_triple(ei, ej, s):
                        bad = True
                        break
            if bad:
                pairs.add((i, j))
    triples = []
    for i in range(N):
        ei = single_ok[i]
        for j in range(i + 1, N):
            if (i, j) in pairs:
                continue
            ej = single_ok[j]
            for l in range(j + 1, N):
                if (i, l) in pairs or (j, l) in pairs:
                    continue
                if bad_triple(ei, ej, single_ok[l]):
                    triples.append((i, j, l))
    print(f"  pairs={len(pairs)}, triples={len(triples)}")
    from mis import solve_mis
    sel, opt, bnd = solve_mis(N, np.ones(N, dtype=bool), pairs, triples, time_limit=30, workers=8)
    print(f"  >>> A^3(F_8) d=4 MIS: k={len(sel)} (opt={opt}, bnd={bnd}), rate={len(sel)/512:.5f} (vs 1/8=0.125), gamma={np.log(512/len(sel))/np.log(4):.4f}")
    # Also check A^3(F_8) d=3 (stabs = {1, x, y, z})!
    stabs3 = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)]
    s3_ok = [e for e in cands if all(not bad_triple(e, e, s) and all(not bad_triple(e, s, s2) for s2 in stabs3) for s in stabs3)]
    print(f"  A^3(F_8) d=3: single_ok={len(s3_ok)}")


def attack_qminus_orbit():
    """Apply symmetries of Q^-(3,8) (fixing the quadric X*Y + Z^2 + Z*W + W^2 = 0) to generate
    diverse coordinate-frame monomials, then run CP-SAT MIS!"""
    print("\n================ 2. Q^-(3,8) (n=65, r=4, d=4) SYMMETRY-ORBIT MONOMIAL POOL ================")
    p3 = projective_points(F8, 3)
    X, Y, Z, W = p3[:, 0], p3[:, 1], p3[:, 2], p3[:, 3]
    qminus = p3[(F8.vmul(X, Y) ^ F8.pw(Z, 2) ^ F8.vmul(Z, W) ^ F8.pw(W, 2)) == 0]
    n = len(qminus)
    S = qminus.T.copy()  # (4, 65): X, Y, Z, W

    # Build linear maps A in GL(4, 8) that preserve Q(v) = X*Y + Z^2 + Z*W + W^2 = 0!
    # Easy explicit generators of O^-(4, 8):
    # (1) swap X <-> Y
    # (2) Z -> Z + W, W -> W (check: (Z+W)^2 + (Z+W)W + W^2 = Z^2 + W^2 + ZW + W^2 + W^2 = Z^2 + ZW + W^2!)
    # (3) Eichler transvection: for any (a, b) in F_8^2,
    #     X -> X, Y -> Y + Q(a,b)*X + a*W + b*Z? Check:
    #     X*(Y + (a^2+ab+b^2)X + b*Z + a*W) + (Z + a*X)^2 + (Z + a*X)(W + b*X) + (W + b*X)^2
    #     = XY + (a^2+ab+b^2)X^2 + bXZ + aXW + Z^2 + a^2X^2 + ZW + bXZ + aXW + abX^2 + W^2 + b^2X^2
    #     = XY + Z^2 + ZW + W^2!! EXACT!!
    def apply_map(pts, A):
        # pts: (n, 4), A: (4, 4) over F_8
        out = np.zeros_like(pts)
        for i in range(4):
            for j in range(4):
                if A[i, j]:
                    out[:, i] ^= F8.vmul(A[i, j], pts[:, j])
        return out

    def transvection(a, b):
        qab = int(F8.mul[a, a]) ^ int(F8.mul[a, b]) ^ int(F8.mul[b, b])
        return np.array([
            [1, 0, 0, 0],
            [qab, 1, b, a],
            [a, 0, 1, 0],
            [b, 0, 0, 1],
        ], dtype=np.uint8)

    swap_xy = np.array([[0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], dtype=np.uint8)

    # First get the 79 single_ok monomials in the base frame!
    exps, V_base = eval_proj_monomials_fast(F8, qminus, deg_mod=1)
    from mis import forbidden_structure
    _, single_ok, _, _ = forbidden_structure(F8, S, V_base)
    ok_exps = [exps[i] for i in np.nonzero(single_ok)[0]]
    print(f"  Base frame single_ok monomials: {len(ok_exps)}")

    # Apply 8 diverse symmetries in O^-(4, 8) and evaluate ok_exps on transformed coords!
    frames = [qminus]
    for (a, b) in [(1, 0), (0, 1), (1, 1), (2, 1), (3, 5)]:
        tpts = apply_map(qminus, transvection(a, b))
        frames.append(tpts)
        frames.append(apply_map(tpts, swap_xy))

    seen = set()
    pool = []
    for pts_f in frames[:6]:
        # Evaluate only ok_exps (79 monomials per frame!)
        Vf = np.ones((len(ok_exps), n), dtype=np.uint8)
        for d in range(4):
            col_e = np.array([e[d] for e in ok_exps], dtype=np.int64)[:, None]
            Vf = F8.vmul(Vf, F8.powt[pts_f[:, d][None, :], col_e])
        for v in Vf:
            nz = np.nonzero(v)[0]
            if len(nz) == 0:
                continue
            vn = F8.mul[F8.inv[int(v[nz[0]])], v]
            key = vn.tobytes()
            if key not in seen:
                seen.add(key)
                pool.append(vn)
    pool = np.array(pool, dtype=np.uint8)
    print(f"  O^-(4,8) orbit pool: {len(pool)} unique valid candidates")
    sel, info = mis_with_rank(F8, S, pool, time_limit=45, verbose=True)
    if sel:
        G1 = pool[sel]
        res = full_verify(F8, G1, S, wmax=5)
        print("  >>> Q^-(3,8) ORBIT RESULT:", res)
        return G1, S, res
    return None


def attack_p2_d4_orbit():
    """P^2(F_8) (n=73, r=6, d=4): G_0 = all 6 deg-2 monomials is PGL(3,8)-invariant!
    Take PGL(3,8) orbit of the 21 single_ok deg-2-mod-7 monomials across 15 random PGL(3,8) frames!"""
    print("\n================ 3. P^2(F_8) (n=73, r=6, d=4) PGL(3,8)-ORBIT MONOMIAL POOL ================")
    p2 = projective_points(F8, 2)
    n = len(p2)
    exps, V_base = eval_proj_monomials_fast(F8, p2, deg_mod=2)
    idx = {e: i for i, e in enumerate(exps)}
    stabs = [(2, 0, 0), (0, 2, 0), (0, 0, 2), (1, 1, 0), (1, 0, 1), (0, 1, 1)]
    S = V_base[[idx[e] for e in stabs]]
    from mis import forbidden_structure
    _, single_ok, _, _ = forbidden_structure(F8, S, V_base)
    ok_exps = [exps[i] for i in np.nonzero(single_ok)[0]]
    print(f"  Base frame single_ok: {len(ok_exps)}")

    rng = np.random.default_rng(77)
    seen = set()
    pool = []
    # Base frame + 18 random GL(3, 8) matrices
    mats = [np.eye(3, dtype=np.uint8)]
    while len(mats) < 18:
        A = rng.integers(0, 8, size=(3, 3), dtype=np.uint8)
        if F8.rank(A) == 3:
            mats.append(A)
    for A in mats:
        pts_f = np.zeros_like(p2)
        for i in range(3):
            for j in range(3):
                if A[i, j]:
                    pts_f[:, i] ^= F8.vmul(A[i, j], p2[:, j])
        Vf = np.ones((len(ok_exps), n), dtype=np.uint8)
        for d in range(3):
            col_e = np.array([e[d] for e in ok_exps], dtype=np.int64)[:, None]
            Vf = F8.vmul(Vf, F8.powt[pts_f[:, d][None, :], col_e])
        for v in Vf:
            nz = np.nonzero(v)[0]
            if len(nz) == 0:
                continue
            vn = F8.mul[F8.inv[int(v[nz[0]])], v]
            key = vn.tobytes()
            if key not in seen:
                seen.add(key)
                pool.append(vn)
    pool = np.array(pool[:350], dtype=np.uint8)
    print(f"  PGL(3,8) orbit pool: {len(pool)} unique valid candidates")
    sel, info = mis_with_rank(F8, S, pool, time_limit=45, verbose=True)
    if sel:
        G1 = pool[sel]
        res = full_verify(F8, G1, S, wmax=6)
        print("  >>> P^2(F_8) d=4 ORBIT RESULT:", res)
        return G1, S, res
    return None


def attack_glued_128_d4():
    """Glued 2 x A^2(F_8) (n=128, r=6, G_0={1, x, y, x^2, y^2, z}, z in {0,1}, d_Z = 4!):
    Check dim K_lin([16 logicals; 6 stabs])! Can we stack a 17th logical?!"""
    print("\n================ 4. GLUED 2 x A^2(F_8) (n=128, r=6, d=4) ================")
    pts, exps, V = eval_affine_monomials(F8, 2)
    idx = {e: i for i, e in enumerate(exps)}
    S64 = V[[idx[e] for e in [(0, 0), (1, 0), (0, 1), (2, 0), (0, 2)]]]
    G1_64 = V[[idx[e] for e in [(1, 3), (2, 2), (2, 4), (3, 1), (3, 4), (4, 2), (4, 3), (4, 4)]]]
    S128 = np.vstack([
        np.hstack([S64, S64]),
        np.hstack([np.zeros(64, dtype=np.uint8), np.ones(64, dtype=np.uint8)]),
    ])
    G1_128 = np.vstack([
        np.hstack([G1_64, np.zeros_like(G1_64)]),
        np.hstack([np.zeros_like(G1_64), G1_64]),
    ])
    M = np.vstack([G1_128, S128])
    K = linear_kernel(M)
    print(f"  128->16 (r=6): dim K_lin(M) = {len(K)}")
    ext, exh = filter_valid_extensions(M, K, max_enum=400000, n_samples=200000)
    print(f"  exh={exh}, valid extensions={len(ext)}")


def attack_p2_deg6_d8():
    """P^2(F_8) deg=6: find max twisted-orthogonal subset of the 18 even-wt deg-6 monomials,
    then run MIS to see if we get the FIRST EVER d_Z = 8 CCZ -> CCZ code over F_8!"""
    print("\n================ 5. P^2(F_8) deg=6 (HUNTING d_Z = 8!) ================")
    p2 = projective_points(F8, 2)
    exps6, V6 = eval_proj_monomials_fast(F8, p2, deg_mod=6)
    idx6 = {e: i for i, e in enumerate(exps6)}
    low6 = [e for e in exps6 if sum(e) == 6 and 0 in e]
    S_all = V6[[idx6[e] for e in low6]]
    T = twisted_triples(F8, S_all)
    # Solve CP-SAT MIS on low6 to find MAXIMAL twisted-orthogonal stabilizer subset!
    from ortools.sat.python import cp_model
    m = cp_model.CpModel()
    x = [m.NewBoolVar(f"s{i}") for i in range(len(low6))]
    for a in range(len(low6)):
        for b in range(len(low6)):
            for c in range(len(low6)):
                if T[a, b, c]:
                    m.AddBoolOr([x[a].Not(), x[b].Not(), x[c].Not()])
    m.Maximize(sum(x))
    s = cp_model.CpSolver()
    s.Solve(m)
    keep = [low6[i] for i in range(len(low6)) if s.Value(x[i])]
    print(f"  Max twisted-orth subset of 18 even-wt deg-6 stabs: r={len(keep)}, dropped={[e for e in low6 if e not in keep]}")
    S = V6[[idx6[e] for e in keep]]
    cand = [i for e, i in idx6.items() if e not in set(keep)]
    sel, info = mis_with_rank(F8, S, V6[cand], time_limit=30)
    print("  MIS:", info)
    if sel:
        G1 = V6[[cand[i] for i in sel]]
        res = full_verify(F8, G1, S, wmax=9)
        print("  >>> P^2(F_8) deg=6 RESULT:", res)


if __name__ == "__main__":
    attack_a3_d4()
    attack_qminus_orbit()
    attack_p2_d4_orbit()
    attack_glued_128_d4()
    attack_p2_deg6_d8()
