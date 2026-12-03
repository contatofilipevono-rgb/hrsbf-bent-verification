#!/usr/bin/env python3
r"""
100% Pure-Algebraic Standalone Zero-Trust Verifier for Cubic RS Bent Functions in n = 16.

ZERO point enumerations and ZERO DFS search across BOTH Part 1 (non-existence for T != 0)
and Part 2 (exact classification and count 2^25 for T = 0)!
Zero external dependencies (pure Python 3 standard library only).

Main Theorem Verified (100% Algebraic):
  Let N = rot_8 + I on F_2^8, with complete Jordan flag V_r = ker(N^r) (r = 0..8).
  A rotation-symmetric Boolean function f of degree <= 3 in n = 16 variables (dim 45)
  is bent IF AND ONLY IF:
    (1) T = 0 (7 linear equations) and anti = 1 (1 linear equation), so f(s, s^t) = lambda(t).s + c(t)
        is Maiorana-McFarland rel. D = {t = 0}, constant on A = {t = 1}, with f|_D = parity; AND
    (2) lambda : F_2^8 -> F_2^8 is strictly unitriangular along the Jordan flag V_0 < ... < V_8
        (12 linear equations over GF(2)).

  Hence the set of ALL cubic RS bent functions in n = 16 is a SINGLE AFFINE SUBSPACE
  of dimension 45 - (1 + 7 + 12) = 25 (2^25 = 33,554,432 functions; 2^23 normalized).

Proof Structure:
  Part 1 (T != 0 impossible across all 254 classes = 8.7e12 functions, 0 points):
    - Tier 1  (224/254): |K_a| <= 4 => 1 = 0 over GF(2).
    - Tier 2  ( 24/254): Complementary cancellation (-1)^L + (-1)^{L+1} = 0 => constant sum 4 or 8.
    - Tier 3A (  4/254, T in {30, 77}): a=85 forces 2 linear eqs (const=16 & 2-var bent +/-32) => a=17 == 8.
    - Tier 3B (  2/254, T = 83): a=85 forces 2 linear eqs => a=17 forces +2 linear eqs (const=16) => a=5 == 8.

  Part 2 (T = 0 exact affine classification & 2^25 count, 0 DFS nodes):
    - anti = 0: lambda(0) = lambda(1) = 0 identically => 0 bijections.
    - anti = 1 (Necessity): Descending Jordan-flag induction k = 8, 7, 6, 5, 4, 3:
        * k=8 (V_8, w=0xff): RS quadratic with d=4 coeff = 0 => balanced iff B=0 & L(e_0)=1 (+4 lin eqs) => preserves V_7.
        * k=7 (V_7, w=0x55): Exact ANF (p0^1)y0 + p1*y1*(1+y0) + p2*(y2*(1+y0+y1) + y0*y3)
          => balanced iff p2 = p1 = p0 = 0 (+3 lin eqs, total 7) => preserves V_6.
        * k=6..3 (5 explicit cosets): B == 0 identically, single linear term L[0]*y0
          => balanced iff L[0] = 1 (+5 lin eqs, total 12) => preserves V_5..V_1.
    - anti = 1 (Sufficiency): These 12 equations imply strict unitriangularity on all 8 quotients
      V_r / V_{r-1} (N^r(D_v lambda) = 0 for v in V_r, N^{r-1}(D_{v_r} lambda) = 0xff for v_r in V_r\V_{r-1}),
      hence EVERY function in the 25-dim affine subspace is automatically bijective (hence bent)!

  Part 3 (Zero-Trust full 2^16 truth-table & FWHT checks):
    - Direct autocorrelation vs K_a / c_a(t) formula (20 checks, 0 mismatches).
    - Direct FWHT bentness + constant-on-A + parity-on-D on random samples of the 25-dim affine space.
"""

import itertools
import random
import time
from collections import Counter

N_VARS = 16
M = N_VARS // 2
MM = 1 << M  # 256


def par(z: int) -> int:
    return z.bit_count() & 1


def build_rs_orbits(n: int = 16):
    orbs = []
    seen = set()
    for d in range(0, 4):
        for S in itertools.combinations(range(n), d):
            if S in seen:
                continue
            o = {tuple(sorted((i + r) % n for i in S)) for r in range(n)}
            seen |= o
            orbs.append(sorted(o))
    orbindex = {S: i for i, o in enumerate(orbs) for S in o}
    masks = [[sum(1 << i for i in S) for S in o] for o in orbs]
    idx_const = 0
    idx_lin = 1
    idx_anti = [i for i, o in enumerate(orbs) if o[0] == (0, n // 2)][0]
    return orbs, orbindex, masks, idx_const, idx_lin, idx_anti


ORBS, ORBINDEX, MASKS, IDX_CONST, IDX_LIN, IDX_ANTI = build_rs_orbits(N_VARS)
K_ORBS = len(ORBS)

_V_CACHE = {}


def V(x: int) -> int:
    res = _V_CACHE.get(x)
    if res is not None:
        return res
    r = 0
    for i, ms in enumerate(MASKS):
        c = 0
        for mm in ms:
            if (x & mm) == mm:
                c ^= 1
        if c:
            r |= 1 << i
    _V_CACHE[x] = r
    return r


def X(s: int, t: int) -> int:
    return s | ((s ^ t) << M)


def Bfun(t: int, i: int, j: int) -> int:
    ei, ej = 1 << i, 1 << j
    return V(X(ei ^ ej, t)) ^ V(X(ei, t)) ^ V(X(ej, t)) ^ V(X(0, t))


def gf2_basis(vecs):
    piv = {}
    for w in vecs:
        while w:
            h = w.bit_length() - 1
            if h in piv:
                w ^= piv[h]
            else:
                piv[h] = w
                break
    return piv


def gf2_solve(eqs):
    piv = {}
    for mk, r in eqs:
        while mk:
            h = mk.bit_length() - 1
            if h in piv:
                pm, pr = piv[h]
                mk ^= pm
                r ^= pr
            else:
                piv[h] = (mk, r)
                break
        else:
            if r:
                return None
    return piv


def affine_space(piv, nvars: int = K_ORBS):
    P = dict(piv)
    hs = sorted(P)
    for h in hs:
        mk, r = P[h]
        for h2 in hs:
            if h2 != h and ((P[h2][0] >> h) & 1):
                P[h2] = (P[h2][0] ^ mk, P[h2][1] ^ r)
    free = [i for i in range(nvars) if i not in P]
    x0 = 0
    for h in P:
        if P[h][1]:
            x0 |= 1 << h
    ker = []
    for fv in free:
        vec = 1 << fv
        for h in P:
            if (P[h][0] >> fv) & 1:
                vec |= 1 << h
        ker.append(vec)
    return x0, ker


def Bmats(c: int):
    out = []
    for t in range(MM):
        R = [0] * M
        for i in range(M):
            for j in range(i + 1, M):
                if par(Bfun(t, i, j) & c):
                    R[i] |= 1 << j
                    R[j] |= 1 << i
        out.append(R)
    return out


def Bmul(R, a: int) -> int:
    y = 0
    for i in range(M):
        if par(R[i] & a):
            y |= 1 << i
    return y


def build_Tfun():
    rows = []
    for t in range(MM):
        for i in range(M):
            for j in range(i + 1, M):
                rows.append(Bfun(t, i, j))
    return list(gf2_basis(rows).values())


TFUN = build_Tfun()


def get_net_forms(x0: int, ker, Bs, a: int):
    Kt = [t for t in range(MM) if Bmul(Bs[t], a) == 0]
    net = Counter()
    for t in Kt:
        fmask = V(X(a, t)) ^ V(X(0, t))
        const = par(fmask & x0)
        vec = 0
        for j, kv in enumerate(ker):
            if par(fmask & kv):
                vec |= 1 << j
        net[vec] += 1 if const == 0 else -1
    net = {v: w for v, w in net.items() if w != 0}
    return len(Kt), net


def reduce_net_with_piv(net, piv_lin):
    out = Counter()
    for vec, wgt in net.items():
        vv = vec
        flip = 0
        for h in sorted(piv_lin, reverse=True):
            if (vv >> h) & 1:
                pm, pr = piv_lin[h]
                vv ^= pm
                flip ^= pr
        out[vv] += -wgt if flip else wgt
    return {k: w for k, w in out.items() if w != 0}


def is_nonzero_constant(net):
    return len(net) == 1 and 0 in net and net[0] != 0


def is_two_var_bent_identity(net):
    if len(net) != 4 or 0 not in net:
        return False, 0
    C = net[0]
    if C == 0:
        return False, 0
    nz = [(k, w) for k, w in net.items() if k != 0]
    if not all(abs(w) == abs(C) for _, w in nz):
        return False, 0
    u, wu = nz[0]
    v, wv = nz[1]
    uv, wuv = nz[2]
    if (u ^ v) != uv:
        return False, 0
    prod = (wu // C) * (wv // C) * (wuv // C)
    return (prod == -1), 2 * abs(C)


def find_algebraic_forced(net):
    keys = [k for k in net if k != 0]
    pool = sorted(set(keys) | {a ^ b for a in keys for b in keys if a != b})
    single_forced = []
    for vec in pool:
        for bad_val in (0, 1):
            r = reduce_net_with_piv(net, gf2_solve([(vec, bad_val)]))
            if is_nonzero_constant(r):
                single_forced.append((vec, bad_val ^ 1, f"const={r[0]}"))
            else:
                ok_b, mag = is_two_var_bent_identity(r)
                if ok_b:
                    single_forced.append((vec, bad_val ^ 1, f"2var-bent=+/-{mag}"))
    if not single_forced:
        return None, [], None
    piv = gf2_solve([(vec, val) for vec, val, _ in single_forced])
    indep = []
    seen_p = {}
    for vec, val, note in single_forced:
        w = vec
        while w:
            h = w.bit_length() - 1
            if h in seen_p:
                w ^= seen_p[h]
            else:
                seen_p[h] = w
                indep.append((vec, val, note))
                break
    kind = "SINGLE_CONST" if all(n.startswith("const=") for _, _, n in indep) else "SINGLE_2VAR_BENT"
    return kind, indep, piv


def check_tier1_linear(Tval: int, anti: int):
    eqs = (
        [(1 << IDX_CONST, 0), (1 << IDX_LIN, 0), (1 << IDX_ANTI, anti)]
        + [(TFUN[k], (Tval >> k) & 1) for k in range(len(TFUN))]
    )
    piv = gf2_solve(eqs)
    assert piv is not None
    x0, ker = affine_space(piv)
    Bs = Bmats(x0)
    extra = []
    for a in range(1, MM):
        Kt = [t for t in range(MM) if Bmul(Bs[t], a) == 0]
        if len(Kt) == 4:
            b = [t for t in Kt if t not in (0, a)][0]
            ca_b = V(X(a, b)) ^ V(X(0, b))
            ca_ab = V(X(a, a ^ b)) ^ V(X(0, a ^ b))
            if (anti * (a.bit_count() & 1)) == 0:
                extra.extend([(ca_b, 1), (ca_ab, 1)])
            else:
                extra.append((ca_b ^ ca_ab, 1))
        elif len(Kt) == 2:
            extra.append((0, 0 if (anti * (a.bit_count() & 1)) == 1 else 1))
    if gf2_solve(eqs + extra) is None:
        return True, x0, ker, Bs
    return False, x0, ker, Bs


def check_tier2_const_sum(x0, ker, Bs):
    for a in (17, 51, 85, 15, 3, 5):
        klen, net = get_net_forms(x0, ker, Bs, a)
        if is_nonzero_constant(net):
            return True, a, klen, net[0]
    return False, None, None, None


def check_tier3_pure_algebraic(x0, ker, Bs, dirs):
    all_eqs = []
    piv = {}
    trace = []
    for a in dirs:
        _, net0 = get_net_forms(x0, ker, Bs, a)
        while True:
            net = reduce_net_with_piv(net0, piv) if piv else net0
            if is_nonzero_constant(net):
                trace.append(f"a={a}: CONST={net[0]} != 0")
                return True, trace
            kind, forced, _ = find_algebraic_forced(net)
            if kind is None:
                break
            for vec, val, _ in forced:
                all_eqs.append((vec, val))
            piv = gf2_solve(all_eqs)
            assert piv is not None
            trace.append(f"a={a}: {kind} (+{len(forced)} lin eqs; {forced[0][2]})")
    return False, trace


def rot8(t: int) -> int:
    return ((t << 1) & 255) | (t >> 7)


def apply_N(x: int) -> int:
    return rot8(x) ^ x


def apply_Nk(x: int, k: int) -> int:
    for _ in range(k):
        x = apply_N(x)
    return x


def prove_t0_jordan_algebraic():
    """100% pure-algebraic proof of the exact classification and count (2^25) for T = 0!
    ZERO DFS nodes, ZERO point enumerations.
    """
    # 1. anti = 0: lambda(0) = lambda(255) = 0 identically => 0 bijections
    eqs0 = (
        [(1 << IDX_CONST, 0), (1 << IDX_LIN, 0), (1 << IDX_ANTI, 0)]
        + [(TFUN[k], 0) for k in range(len(TFUN))]
    )
    x0_0, ker_0 = affine_space(gf2_solve(eqs0))
    for t_chk in (0, 255):
        for i in range(M):
            fmask = V(X(1 << i, t_chk)) ^ V(X(0, t_chk))
            assert par(fmask & x0_0) == 0
            assert all(par(fmask & kv) == 0 for kv in ker_0)

    # 2. anti = 1: setup lambda forms over ker (dim 35)
    eqs1 = (
        [(1 << IDX_CONST, 0), (1 << IDX_LIN, 0), (1 << IDX_ANTI, 1)]
        + [(TFUN[k], 0) for k in range(len(TFUN))]
    )
    x0, ker = affine_space(gf2_solve(eqs1))

    def get_lam_forms(t):
        out = []
        for i in range(M):
            fmask = V(X(1 << i, t)) ^ V(X(0, t))
            const = par(fmask & x0)
            vec = sum(par(fmask & ker[j]) << j for j in range(len(ker)))
            out.append((vec, const))
        return out

    all_forms = [get_lam_forms(t) for t in range(MM)]
    # Verify exact rotation equivariance and boundary conditions lambda(0)=0xff, lambda(0xff)=0
    for t in range(MM):
        ft, fr = all_forms[t], all_forms[rot8(t)]
        for i in range(M):
            assert fr[(i + 1) % M] == ft[i]
    assert all(vec == 0 and c == 1 for vec, c in all_forms[0])
    assert all(vec == 0 and c == 0 for vec, c in all_forms[255])

    def reduce_form(vec, c, piv):
        for h in sorted(piv, reverse=True):
            if (vec >> h) & 1:
                pm, pr = piv[h]
                vec ^= pm
                c ^= pr
        return vec, c

    def get_BL(w, U_basis, shift, piv):
        d = len(U_basis)
        B = {}
        for i in range(d):
            for j in range(i + 1, d):
                a, b = U_basis[i], U_basis[j]
                vec = 0
                c = 0
                for bit in range(8):
                    if (w >> bit) & 1:
                        v0, c0 = all_forms[0][bit]
                        va, ca = all_forms[a][bit]
                        vb, cb = all_forms[b][bit]
                        vab, cab = all_forms[a ^ b][bit]
                        vec ^= v0 ^ va ^ vb ^ vab
                        c ^= c0 ^ ca ^ cb ^ cab
                vec, c = reduce_form(vec, c, piv)
                if vec != 0 or c != 0:
                    B[(i, j)] = (vec, c)
        L = {}
        for i in range(d):
            a = U_basis[i]
            vec = 0
            c = 0
            for bit in range(8):
                if (w >> bit) & 1:
                    v0, c0 = all_forms[shift][bit]
                    va, ca = all_forms[a ^ shift][bit]
                    vec ^= v0 ^ va
                    c ^= c0 ^ ca
            vec, c = reduce_form(vec, c, piv)
            if vec != 0 or c != 0:
                L[i] = (vec, c)
        return B, L

    def check_preserves_Vr(r, piv):
        """Symbolically check N^r(lambda(t ^ v) ^ lambda(t)) == 0 mod piv for all t, v in V_r."""
        Vr_basis = [apply_Nk(1, j) for j in range(8 - r, 8)]
        # y in V_r iff y . u == 0 for all u in basis of V_r^perp = V_{8-r}
        orth_basis = [apply_Nk(1, j) for j in range(r, 8)]
        for vv in Vr_basis:
            for t in [0] + [1 << a for a in range(8)]:
                f1, f2 = all_forms[t], all_forms[t ^ vv]
                for u_orth in orth_basis:
                    vec = 0
                    c = 0
                    for bit in range(8):
                        if (u_orth >> bit) & 1:
                            vec ^= f1[bit][0] ^ f2[bit][0]
                            c ^= f1[bit][1] ^ f2[bit][1]
                    vec, c = reduce_form(vec, c, piv)
                    if vec != 0 or c != 0:
                        return False
        return True

    steps_log = []
    eqs = []
    piv = {}

    # --- STEP k = 8: w = 0xff on V_8 ---
    # Verify q_{0xff} is RS quadratic with d=4 antipodal term identically 0!
    # Check d=4 term t_0 t_4:
    v_d4 = c_d4 = 0
    for bit in range(8):
        v0, c0 = all_forms[0][bit]
        va, ca = all_forms[1][bit]
        vb, cb = all_forms[16][bit]
        vab, cab = all_forms[17][bit]
        v_d4 ^= v0 ^ va ^ vb ^ vab
        c_d4 ^= c0 ^ ca ^ cb ^ cab
    assert v_d4 == 0 and c_d4 == 0, "d=4 term of q_{0xff} is not zero!"
    # By RS radical lemma on F_2^8 (d=4 coeff = 0 => any nonzero polar has Rad in {V_2, V_4} where q==0),
    # balance forces B == 0 and L(e_0) == 1:
    B8, L8 = get_BL(0xFF, [apply_Nk(1, j) for j in range(8)], 0, piv)
    eqs.extend(list(B8.values()))
    eqs.append((L8[0][0], L8[0][1] ^ 1))
    piv = gf2_solve(eqs)
    assert len(piv) == 4 and check_preserves_Vr(7, piv)
    steps_log.append("k=8 (V_8, w=0xff): RS radical lemma (d4=0) => B=0, L[0]=1 (+4 eqs, total 4) => preserves V_7")

    # --- STEP k = 7: w = 0x55 on V_7 ---
    # Verify exact 3-parameter ANF: (p0^1)y0 + p1*y1*(1+y0) + p2*(y2*(1+y0+y1) + y0*y3)
    B7, L7 = get_BL(0x55, [apply_Nk(1, j) for j in range(1, 8)], 0, piv)
    assert set(L7.keys()) == {0, 1, 2}
    assert set(B7.keys()) == {(0, 1), (0, 2), (0, 3), (1, 2)}
    p0_v, p0_c = L7[0]
    p1_v, p1_c = L7[1]
    p2_v, p2_c = L7[2]
    assert p0_c == 1 and p1_c == 0 and p2_c == 0
    assert B7[(0, 1)] == (p1_v, 0)
    assert B7[(0, 2)] == (p2_v, 0)
    assert B7[(0, 3)] == (p2_v, 0)
    assert B7[(1, 2)] == (p2_v, 0)
    # Algebraically: p2=1 => balanced on y0=1, bent on y0=0 (unbalanced!);
    # p2=0, p1=1 => bent in (y0, y1) (unbalanced!); p2=p1=0 => (p0^1)y0 balanced iff p0=0!
    eqs.extend([(p2_v, 0), (p1_v, 0), (p0_v, 0)])
    piv = gf2_solve(eqs)
    assert len(piv) == 7 and check_preserves_Vr(6, piv)
    steps_log.append("k=7 (V_7, w=0x55): exact ANF (p0^1)y0 + p1*y1(1+y0) + p2*(y2(1+y0+y1)+y0*y3) => p2=p1=p0=0 (+3 eqs, total 7) => preserves V_6")

    # --- STEPS k = 6, 5, 4, 3: 5 explicit cosets where B == 0 and L has single term L[0]*y0 ---
    coset_steps = [
        (6, 0x33, 0x00, 5),
        (5, 0x11, 0x00, None),
        (5, 0x11, 0x01, 4),
        (4, 0x0F, 0x03, 3),
        (3, 0x05, 0x01, 2),
    ]
    for k, w, sh, check_r in coset_steps:
        Uk = [apply_Nk(1, j) for j in range(8 - k, 8)]
        Bk, Lk = get_BL(w, Uk, sh, piv)
        assert len(Bk) == 0, f"Expected B==0 at k={k}, sh={sh}"
        assert list(Lk.keys()) == [0], f"Expected single linear term at k={k}, sh={sh}"
        eqs.append((Lk[0][0], Lk[0][1] ^ 1))
        piv = gf2_solve(eqs)
        pres_str = ""
        if check_r is not None:
            assert check_preserves_Vr(check_r, piv)
            pres_str = f" => preserves V_{check_r}"
        steps_log.append(f"k={k} (V_{k}+{sh:#04x}, w={w:#04x}): B=0, affine L[0]*y0 => L[0]=1 (+1 eq, total {len(piv)}){pres_str}")

    assert len(piv) == 12
    assert check_preserves_Vr(1, piv)

    # --- SUFFICIENCY: Symbolically verify STRICT UNITRIANGULARITY on all 8 layers V_r / V_{r-1} ---
    # Every layer r=1..8 must satisfy:
    #   (a) N^r(lambda(t^v) ^ lambda(t)) == 0 for v in V_r (already checked for r=1..7, trivial for r=8)
    #   (b) N^{r-1}(lambda(t^v_r) ^ lambda(t)) == 0xff (i.e. inner product with u_orth = N^{r-1}(1) is 1)
    #       identically for all t in F_2^8 (checked on t=0 and t=e_0..e_7 since deg <= 2)!
    for r in range(1, 9):
        v_r = apply_Nk(1, 8 - r)  # v_r in V_r \ V_{r-1}
        w_r = apply_Nk(1, r - 1)  # w_r in V_{r-1}^perp \ V_r^perp (so w_r . y == bit0(N^{r-1}(y))!)
        for t in [0] + [1 << a for a in range(8)]:
            f1, f2 = all_forms[t], all_forms[t ^ v_r]
            vec = 0
            c = 0
            for bit in range(8):
                if (w_r >> bit) & 1:
                    vec ^= f1[bit][0] ^ f2[bit][0]
                    c ^= f1[bit][1] ^ f2[bit][1]
            vec, c = reduce_form(vec, c, piv)
            assert vec == 0 and c == 1, f"Unit diagonal failed at layer r={r}, t={t}!"

    # Build the explicit 23-dim normalized affine subspace (inside 45-orbit space)
    u0, u_ker = affine_space(piv, nvars=len(ker))
    assert len(u_ker) == 23

    def lift_u(u):
        c_vec = x0
        for j in range(len(ker)):
            if (u >> j) & 1:
                c_vec ^= ker[j]
        return c_vec

    c0_aff = lift_u(u0)
    c_ker_aff = [lift_u(uk) ^ x0 for uk in u_ker]
    return steps_log, c0_aff, c_ker_aff


def eval_truth_table_mobius(c: int):
    tt = [0] * (1 << N_VARS)
    for i in range(K_ORBS):
        if (c >> i) & 1:
            for mm in MASKS[i]:
                tt[mm] ^= 1
    step = 1
    n_tot = 1 << N_VARS
    while step < n_tot:
        step2 = step << 1
        for i in range(0, n_tot, step2):
            for j in range(i, i + step):
                tt[j + step] ^= tt[j]
        step = step2
    return tt


def fwht_is_bent(tt):
    a = [1 if b == 0 else -1 for b in tt]
    step = 1
    n_tot = len(a)
    while step < n_tot:
        step2 = step << 1
        for i in range(0, n_tot, step2):
            for j in range(i, i + step):
                u = a[j]
                w = a[j + step]
                a[j] = u + w
                a[j + step] = u - w
        step = step2
    return all(abs(x) == MM for x in a)


def zero_trust_checks(c0_aff, c_ker_aff):
    rng = random.Random(20261202)
    ac_mismatches = 0
    for _ in range(4):
        c = rng.getrandbits(K_ORBS) & ~((1 << IDX_CONST) | (1 << IDX_LIN))
        Bs = Bmats(c)
        tt = eval_truth_table_mobius(c)
        for a in rng.sample(range(1, MM), 5):
            aa = a | (a << M)
            ac_direct = sum(1 if tt[x] == tt[x ^ aa] else -1 for x in range(1 << N_VARS))
            Kt = [t for t in range(MM) if Bmul(Bs[t], a) == 0]
            ac_formula = MM * sum(
                1 if par((V(X(a, t)) ^ V(X(0, t))) & c) == 0 else -1 for t in Kt
            )
            if ac_direct != ac_formula:
                ac_mismatches += 1

    # Test 5 random functions from the 25-dim affine subspace (including random const & lin!)
    bent_ok = 0
    for _ in range(5):
        c = c0_aff
        for ck in c_ker_aff:
            if rng.getrandbits(1):
                c ^= ck
        if rng.getrandbits(1):
            c ^= 1 << IDX_CONST
        if rng.getrandbits(1):
            c ^= 1 << IDX_LIN
        tt = eval_truth_table_mobius(c)
        assert fwht_is_bent(tt), "Sample from 25-dim affine subspace failed FWHT!"
        assert len({tt[X(s, 255)] for s in range(MM)}) == 1, "Not constant on A!"
        assert len({tt[X(s, 0)] ^ (s.bit_count() & 1) for s in range(MM)}) == 1, "Not parity on D!"
        bent_ok += 1
    return ac_mismatches, bent_ok


def compute_z16_orbits():
    units = [1, 3, 5, 7, 9, 11, 13, 15]
    orb_perm = {
        u: [ORBINDEX[tuple(sorted((u * i) % N_VARS for i in o[0]))] for o in ORBS]
        for u in units
    }
    T_act = {u: {} for u in units}
    for Tval in range(128):
        eqs = (
            [(1 << IDX_CONST, 0), (1 << IDX_LIN, 0), (1 << IDX_ANTI, 0)]
            + [(TFUN[k], (Tval >> k) & 1) for k in range(len(TFUN))]
        )
        x0, _ = affine_space(gf2_solve(eqs))
        for u in units:
            p = orb_perm[u]
            xu = 0
            for i in range(K_ORBS):
                if (x0 >> i) & 1:
                    xu |= 1 << p[i]
            Tu = 0
            for k in range(len(TFUN)):
                if par(TFUN[k] & xu):
                    Tu |= 1 << k
            T_act[u][Tval] = Tu
    seen = set()
    orbs = []
    for Tval in range(1, 128):
        if Tval in seen:
            continue
        o = sorted({T_act[u][Tval] for u in units})
        seen.update(o)
        orbs.append(o)
    return orbs


def main():
    t0 = time.perf_counter()
    print(f"=== PKG23 100% Pure-Algebraic Verifier (Parts 1 & 2: 0 Enumerations, 0 DFS) ===")
    print(f"Parameters: n={N_VARS}, K={K_ORBS} RS orbits (deg<=3), dim(T)={len(TFUN)}")

    t_orbs = compute_z16_orbits()
    print(f"Z_16^* symmetry: 127 nonzero T classes -> {len(t_orbs)} orbits.")

    tier1 = tier2 = tier3a = tier3b = 0
    t3_logs = []
    for Tval in range(1, 1 << len(TFUN)):
        for anti in (0, 1):
            ok1, x0, ker, Bs = check_tier1_linear(Tval, anti)
            if ok1:
                tier1 += 1
                continue
            ok2, a2, klen2, csum2 = check_tier2_const_sum(x0, ker, Bs)
            if ok2:
                tier2 += 1
                continue
            dirs = [85, 17, 5] if Tval == 83 else [85, 17]
            ok3, trace = check_tier3_pure_algebraic(x0, ker, Bs, dirs)
            assert ok3, f"Algebraic proof failed at T={Tval}, anti={anti}"
            if Tval == 83:
                tier3b += 1
            else:
                tier3a += 1
            t3_logs.append((Tval, anti, "  ||  ".join(trace)))

    dt1 = time.perf_counter() - t0
    print(f"\n[PART 1: 100% PURE-ALGEBRAIC NON-EXISTENCE FOR ALL 254 (T != 0, anti) CLASSES]")
    print(f"  Tier 1  (LINEAR_GF2, |K_a|<=4 -> 1=0)           : {tier1:3d} / 254  (0 points)")
    print(f"  Tier 2  (CONST_SUM, complement cancel)          : {tier2:3d} / 254  (0 points)")
    print(f"  Tier 3A (PURE_ALG_CASCADE_1: T in {{30, 77}})     : {tier3a:3d} / 254  (0 points)")
    print(f"  Tier 3B (PURE_ALG_CASCADE_2: T = 83)            : {tier3b:3d} / 254  (0 points)")
    print(f"  TOTAL SURVIVORS                                 : 0  ({dt1:.2f} s)")

    t1 = time.perf_counter()
    steps_log, c0_aff, c_ker_aff = prove_t0_jordan_algebraic()
    dt2 = time.perf_counter() - t1
    dim_norm = len(c_ker_aff)
    dim_tot = dim_norm + 2
    print(f"\n[PART 2: 100% PURE-ALGEBRAIC JORDAN-FLAG CLASSIFICATION FOR T = 0 (0 DFS NODES!)]")
    print("  anti=0: lambda(0) == lambda(1) == 0 identically => 0 bijections")
    print("  anti=1: Necessity (descending Jordan-flag induction):")
    for s in steps_log:
        print(f"    {s}")
    print("  anti=1: Sufficiency: Strict unitriangularity verified symbolically on ALL 8 layers V_r / V_{r-1}!")
    print(f"  THEOREM: All cubic RS bent functions in n=16 form a SINGLE AFFINE SUBSPACE of dim {dim_tot}")
    print(f"           (normalized dim={dim_norm} => 2^{dim_norm} = {1<<dim_norm}; total = 2^{dim_tot} = {1<<dim_tot}) [{dt2:.3f} s]")

    t2 = time.perf_counter()
    ac_mm, bent_ok = zero_trust_checks(c0_aff, c_ker_aff)
    dt3 = time.perf_counter() - t2
    print(f"\n[PART 3: ZERO-TRUST FULL 2^16 TRUTH-TABLE & FWHT CHECKS]")
    print(f"  Autocorrelation formula vs truth table (20 checks)     : {ac_mm} mismatches")
    print(f"  Random samples from 25-dim affine subspace (FWHT+A+D)  : {bent_ok}/5 PASS ({dt3:.2f} s)")
    assert ac_mm == 0 and bent_ok == 5
    print(f"\nALL CHECKS PASSED (0 ENUMERATIONS, 0 DFS) IN {time.perf_counter() - t0:.2f} s TOTAL.")


if __name__ == "__main__":
    main()
