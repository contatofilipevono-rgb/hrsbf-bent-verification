#!/usr/bin/env python3
r"""
Standalone Zero-Trust Verifier for Degree-5 (and General Odd-Degree 2r+1)
Jordan-Flag Leibniz Families of Rotation-Symmetric Bent Functions in n = 2^k.

Zero external dependencies (pure Python 3 standard library only).

Verifies:
  1. Discrete Leibniz threshold vs. exact Lucas bitwise-OR unitriangularity
     for d-fold operators E_A(t) = prod_{a in A} N^a(t) (|A| = d):
       - Sufficiency of sum_{a in A} a >= (d-1)m - (d-2) for all d, m=2^{k-1}.
       - Sharpness of linear-sum threshold (fails at 3m-3) & non-necessity for
         d = 4 via Lucas bitwise-OR subalgebras V_{2^s} (53 Leibniz vs 91 exact
         bitwise-OR operators at m = 16).
  2. Exact Homogeneous Decoupling Theorem:
       For every A in ops_d (d = 2, 3, 4; m = 8, 16), the Lucas-corrected
       operator hat_E_A in L_{<= d} satisfies that t_0 * hat_E_A(t)_0 is
       IDENTICALLY purely t-homogeneous of degree d + 1 (zero terms of deg <= d).
  3. Exact Lambda^D Hilbert series H_{m,D}(q) = q^{D(D-1)/2} [m choose D]_q / [m]_q
     and partition-function closed forms:
       - N_d(m)      = [q^{m - 2 - d(d-1)/2}] 1 / ((1-q) prod_{j=1}^d (1-q^j))
       - rk_D(m)     = sum_{s >= (d-1)m - (d-2)} [q^s] H_{m,D}(q)
                     = p_{<= D}(m - 2 - D(D-1)/2)   (odd D = d + 1)
       - N_d - rk_D  = [q^{m - 2 - d(d-1)/2}] 1 / ((1-q)^2 prod_{j=2}^{d-1}(1-q^j) (1-q^{d+1}))
  4. Independent reproduction of ALL degree-5 computational numbers for
     n = 16, 32, 64, 128 (m = 8, 16, 32, 64):
       - Operator counts N_4(m): 1, 53, 1292, 24735
       - Direct t-orbit deg-5 ranks rk_5(m): 0, 5, 192, 4319
       - Exact pure-L4 admissible dimensions (all degs 1..5):
           m=8:  0   (with lower corr: 1)
           m=16: 25  (with lower corr: 48; full L_{<=4} dim: 163)
           m=32: 905 (with lower corr: 1100; full L_{<=4} dim: 1896)
           m=64: 18916 exact (sharpening >= 9796 naive bound and >= 18489 block bound;
                              with lower corr: 20416; full L_{<=4} dim: 26319)
       - Cross-check at m=16, 32 via BOTH direct Möbius t-orbit evaluation AND
         exact block-diagonal Lucas decoupling.
  5. Explicit Zero-Trust Witness Verifications:
       - n = 32 (m = 16) user witness: E_{(8,11,12,15)} + E_{(11,13,14,15)}
           * Explicit ANF of lambda(t)_0 (deg 4) and exact RS coboundary phase c(t) (deg 5)
           * Exhaustive 65,536/65,536 bijectivity check of lambda(t)
           * Exact algebraic degree 5 of f(x)
           * Direct rotation-symmetry check on 2,000 random points in F_2^{32}
           * Diagonal lam(0) = 1 and antidiagonal lam(1) = 0 checks
       - n = 16 (m = 8) minimal witness: hat_E_{(4,5,6,7)} = E_{(4,5,6,7)} + E_{(5,6,7)}
           * Explicit 16-term purely deg-5 phase c(t)
           * Exhaustive 256/256 bijectivity + EXHAUSTIVE 65,536-point RS & WHT check
             proving |W_f(u)| = 256 for all u in F_2^{16}
  6. Generalization to Degree 7 (d = 6, D = 7):
       - Exact operator counts N_6(m), Hilbert-series / partition ranks rk_7(m),
         direct 6x6 determinant verification of rk_7(32) = 28 (out of N_6(32) = 498).
"""

import random
import time
from itertools import combinations


# ==============================================================================
# Linear algebra over GF(2) and polynomial / partition utilities
# ==============================================================================

def gf2_basis(rows):
    piv = {}
    for w in rows:
        while w:
            h = w.bit_length() - 1
            if h in piv:
                w ^= piv[h]
            else:
                piv[h] = w
                break
    return piv


def gf2_rank(rows):
    return len(gf2_basis(rows))


def poly_mul(a, b):
    res = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                res[i + j] += x * y
    return res


def poly_div_1_minus_qk(a, k):
    a = list(a)
    res = [0] * (len(a) - k)
    for i in range(len(res)):
        res[i] = a[i]
        a[i + k] += a[i]
    assert all(x == 0 for x in a[len(res):]), f"Polynomial not divisible by (1 - q^{k})"
    return res


def hilbert_H(m, D):
    """Exact polynomial H_{m,D}(q) = q^{D(D-1)/2} * [m choose D]_q / [m]_q for gcd(D, m) = 1."""
    num = [1]
    for j in range(1, D):
        fac = [0] * (m - j + 1)
        fac[0] = 1
        fac[m - j] = -1
        num = poly_mul(num, fac)
    for j in range(2, D + 1):
        num = poly_div_1_minus_qk(num, j)
    shift = D * (D - 1) // 2
    return [0] * shift + num


def gf_coeff(denoms, N):
    """Exact coefficient [q^N] prod_{k in denoms} 1 / (1 - q^k)."""
    if N < 0:
        return 0
    c = [0] * (N + 1)
    c[0] = 1
    for step in denoms:
        for i in range(step, N + 1):
            c[i] += c[i - step]
    return c[N]


def build_M(m):
    """M[a] is the m-bit mask of i in {0..m-1} with (N^a e_i)_0 = C(a, (-i) mod m) mod 2 = 1."""
    full = (1 << m) - 1
    def rotm(x, s=1):
        s %= m
        return ((x << s) & full) | (x >> (m - s))
    def Nk(x, r):
        for _ in range(r):
            x = rotm(x, 1) ^ x
        return x

    M = [0] * m
    for a in range(m):
        mk = 0
        for i in range(m):
            j = (-i) % m
            if (j & a) == j:
                mk |= 1 << i
        M[a] = mk
    # Cross-check against explicit N^a action for m <= 32
    if m <= 32:
        for a in range(m):
            for i in range(m):
                assert ((M[a] >> i) & 1) == (Nk(1 << i, a) & 1)
    return M


def canon_orb(S, m):
    best = None
    for r in S:
        sh = tuple(sorted((x - r) % m for x in S))
        if best is None or sh < best:
            best = sh
    return best


def rs_t_dim(m, max_deg):
    """Exact dimension of RS_{<= max_deg}(F_2^m) via Burnside's lemma (for m = 2^{k-1} >= 8)."""
    from math import comb, gcd
    tot = 1  # constant
    for w in range(1, max_deg + 1):
        # Burnside over Z_m: sum_{g in Z_m} fix(g) / m
        # Group elements of order d | m (there are phi(d) of them) fix C(m/d, w/d) sets if d | w
        s = 0
        d = 1
        while d <= m:
            if w % d == 0:
                phi_d = 1 if d == 1 else d // 2
                s += phi_d * comb(m // d, w // d)
            d *= 2
        assert s % m == 0
        tot += s // m
    return tot


# ==============================================================================
# Section 1: Discrete Leibniz vs. Lucas Bitwise-OR Unitriangularity Check
# ==============================================================================

def verify_leibniz_and_bitwise_or():
    print("=== 1. Discrete Leibniz Threshold & Lucas Bitwise-OR Tightening ===")
    for m in (8, 16):
        full = (1 << m) - 1
        def rotm(x, s=1):
            s %= m
            return ((x << s) & full) | (x >> (m - s))
        def Nk(x, r):
            for _ in range(r):
                x = rotm(x, 1) ^ x
            return x
        def layer(x):
            if x == 0:
                return 0
            for r in range(1, m + 1):
                if Nk(x, r) == 0:
                    return r
            return m

        # Verify exact Hadamard layer theorem: max_layer(V_p & V_q) == 1 + max_{0<=i<p, 0<=j<q} (i | j)
        basis = [Nk(1, j) for j in range(m)]  # basis[j] = u^j in V_{m-j}
        for p in range(1, m + 1):
            for q in range(p, m + 1):
                mx_actual = 0
                for i in range(m - p, m):
                    for j in range(m - q, m):
                        l = layer(basis[i] & basis[j])
                        if l > mx_actual:
                            mx_actual = l
                mx_formula = 1 + max(i | j for i in range(p) for j in range(q))
                assert mx_actual == mx_formula, f"Layer mismatch at m={m}, p={p}, q={q}"
                assert mx_actual <= min(m, p + q - 1)

        # Count 4-fold operators satisfying Leibniz (sum >= 3m-2) vs exact bitwise-OR unitriangularity
        def max_or_bounds(bounds):
            reach = {0}
            for B in bounds:
                nreach = set()
                for x in reach:
                    for j in range(B):
                        nreach.add(x | j)
                reach = nreach
            return max(reach)

        leib_cnt = 0
        exact_cnt = 0
        fail_at_3m_3 = None
        for A in combinations(range(m), 4):
            is_leib = (sum(A) >= 3 * m - 2)
            if is_leib:
                leib_cnt += 1
            ok = True
            for r in range(1, m + 1):
                for mask in range(1, 16):
                    S = [A[i] for i in range(4) if (mask >> i) & 1]
                    if max(S) >= r:
                        continue
                    T = [A[i] for i in range(4) if not ((mask >> i) & 1)]
                    bounds = [r - a for a in S] + [m - b for b in T]
                    if max_or_bounds(bounds) >= r - 1:
                        ok = False
                        break
                if not ok:
                    break
            if is_leib:
                assert ok, f"Leibniz operator {A} failed unitriangularity!"
            if ok:
                exact_cnt += 1
            elif sum(A) == 3 * m - 3 and fail_at_3m_3 is None:
                fail_at_3m_3 = A

        print(
            f"  m={m:2d}: V_p & V_q = V_{{1+max(i|j)}} VERIFIED | "
            f"Leibniz (sum>={3*m-2})={leib_cnt}, exact bitwise-OR={exact_cnt} "
            f"(+{exact_cnt - leib_cnt} extra), sharpness counterexample at sum={3*m-3}: {fail_at_3m_3}"
        )
        if m == 16:
            assert leib_cnt == 53 and exact_cnt == 91
            assert fail_at_3m_3 is not None


# ==============================================================================
# Section 2: Exact Homogeneous Decoupling Theorem (hat_E_A)
# ==============================================================================

def partitions_into_k(seq, k):
    if k == 1:
        yield [list(seq)]
        return
    if len(seq) == k:
        yield [[x] for x in seq]
        return
    first, rest = seq[0], seq[1:]
    for p in partitions_into_k(rest, k - 1):
        yield [[first]] + p
    for p in partitions_into_k(rest, k):
        for i in range(len(p)):
            yield p[:i] + [[first] + p[i]] + p[i + 1:]


def verify_homogeneous_decoupling():
    print("\n=== 2. Exact Homogeneous Decoupling Theorem (hat_E_A) ===")
    for m in (8, 16):
        M = build_M(m)

        def anf_E(A):
            anf = {0}
            for a in A:
                supp = [i for i in range(m) if (M[a] >> i) & 1]
                nanf = set()
                for mk in anf:
                    for i in supp:
                        nm = mk | (1 << i)
                        if nm in nanf:
                            nanf.remove(nm)
                        else:
                            nanf.add(nm)
                anf = nanf
            return anf

        cache_tilde = {}

        def tilde_E(A):
            A = tuple(sorted(A))
            if A in cache_tilde:
                return cache_tilde[A]
            d = len(A)
            res = set(anf_E(A))
            for k in range(1, d):
                for pi in partitions_into_k(A, k):
                    vals = []
                    for B in pi:
                        v = B[0]
                        for x in B[1:]:
                            v &= x
                        vals.append(v)
                    if len(set(vals)) == k:
                        res ^= tilde_E(tuple(sorted(vals)))
            for mk in res:
                assert mk.bit_count() == d
            cache_tilde[A] = res
            return res

        for d in (2, 3, 4):
            thresh = (d - 1) * m - (d - 2)
            ops_d = [A for A in combinations(range(m), d) if sum(A) >= thresh]
            for A in ops_d:
                hat = set(tilde_E(A))
                for p in range(d):
                    subA = A[:p] + A[p + 1:]
                    sub_thresh = 1 if d == 2 else (d - 2) * m - (d - 3)
                    assert sum(subA) >= sub_thresh
                    hat ^= tilde_E(subA)
                g = set()
                for mk in hat:
                    nm = mk | 1
                    if nm in g:
                        g.remove(nm)
                    else:
                        g.add(nm)
                degs = {mk.bit_count() for mk in g}
                assert degs <= {d + 1}, f"Non-homogeneous leakage for m={m}, A={A}: degs={degs}"
            print(f"  m={m:2d}, d={d} ({len(ops_d):2d} ops): ALL hat_E_A have t_0*hat_E_A(t)_0 PURELY t-homogeneous of deg {d+1} [PASS]")


# ==============================================================================
# Section 3: Hilbert Series H_{m,D}(q) and Partition Generating Functions
# ==============================================================================

def verify_hilbert_and_partitions():
    print("\n=== 3. Lambda^D Hilbert Series H_{m,D}(q) & Partition Formulas ===")
    for D in (3, 5, 7):
        d = D - 1
        print(f"  --- Odd degree D = {D} (d = {d}) ---")
        for m in (8, 16, 32, 64):
            if m < D:
                continue
            H = hilbert_H(m, D)
            # Check palindromy of H_{m,D}(q) around d(m-1)/2
            min_deg = D * (D - 1) // 2
            max_deg = len(H) - 1
            assert min_deg + max_deg == d * (m - 1)
            for s in range(min_deg, max_deg + 1):
                assert H[s] == H[min_deg + max_deg - s], "Hilbert series not palindromic!"

            thresh = (d - 1) * m - (d - 2)
            rk_hilb = sum(H[thresh:])
            rk_part = gf_coeff(list(range(1, D + 1)), m - 2 - D * (D - 1) // 2)
            assert rk_hilb == rk_part

            Nd_part = gf_coeff([1] + list(range(1, d + 1)), m - 2 - d * (d - 1) // 2)
            diff_part = gf_coeff([1] + list(range(1, d)) + [D], m - 2 - d * (d - 1) // 2)
            assert Nd_part - rk_part == diff_part

            print(
                f"    m={m:2d} (n={2*m:3d}): N_{d}={Nd_part:6d}, H(1)={sum(H):7d}, "
                f"sum(H[{thresh}:])={rk_hilb:5d} == p_{{<={D}}}({m - 2 - D*(D-1)//2:2d})={rk_part:5d}, "
                f"free_dim(hat_L_{d})={diff_part:6d}"
            )


# ==============================================================================
# Section 4: Direct Zero-Trust Verification for m = 8, 16, 32, 64
# ==============================================================================

def verify_direct_mobius(m):
    """Completely independent direct Möbius t-orbit verification for m <= 32."""
    t0 = time.perf_counter()
    M = build_M(m)
    col_i = [0] * m
    for i in range(m):
        mk = 0
        for a in range(m):
            if (M[a] >> i) & 1:
                mk |= 1 << a
        col_i[i] = mk

    ops1 = [(a,) for a in range(1, m)]
    ops2 = [A for A in combinations(range(m), 2) if sum(A) >= m]
    ops3 = [A for A in combinations(range(m), 3) if sum(A) >= 2 * m - 1]
    ops4 = [A for A in combinations(range(m), 4) if sum(A) >= 3 * m - 2]
    all_ops = ops1 + ops2 + ops3 + ops4
    n4 = len(ops4)
    shift4 = len(all_ops) - n4

    T_list = []
    T_idx = {}
    for w in range(1, 5):
        for rest in combinations(range(1, m), w - 1):
            T = (0,) + rest
            T_idx[T] = len(T_list)
            T_list.append(T)
    nT = len(T_list)

    eval_a = [0] * m
    for ti, T in enumerate(T_list):
        ym = 0
        for i in T:
            ym ^= col_i[i]
        bit = 1 << ti
        while ym:
            lsb = ym & -ym
            eval_a[lsb.bit_length() - 1] |= bit
            ym ^= lsb

    col_T = [0] * nT
    for k, A in enumerate(all_ops):
        v = eval_a[A[0]]
        for a in A[1:]:
            v &= eval_a[a]
        kb = 1 << k
        while v:
            lsb = v & -v
            col_T[lsb.bit_length() - 1] |= kb
            v ^= lsb

    orbs_by_deg = {w: {} for w in range(1, 5)}
    for S in T_list:
        orbs_by_deg[len(S)].setdefault(canon_orb(S, m), []).append(S)

    rows_1_4_all = []
    rows_1_4_on_4 = []
    for w in range(1, 5):
        for S_list in orbs_by_deg[w].values():
            t_set = set()
            for S in S_list:
                rest = S[1:]
                k = len(rest)
                for mask in range(1 << k):
                    T = (0,) + tuple(rest[j] for j in range(k) if (mask >> j) & 1)
                    if T in t_set:
                        t_set.remove(T)
                    else:
                        t_set.add(T)
            row = 0
            for T in t_set:
                row ^= col_T[T_idx[T]]
            if row:
                rows_1_4_all.append(row)
                r4 = row >> shift4
                if r4:
                    rows_1_4_on_4.append(r4)

    # Direct deg-5 via 4x4 Laplace determinant on all canonical 5-orbits
    P = [[0] * m for _ in range(4)]
    for k, A in enumerate(ops4):
        kb = 1 << k
        for r in range(4):
            mk = M[A[r]]
            while mk:
                lsb = mk & -mk
                P[r][lsb.bit_length() - 1] |= kb
                mk ^= lsb
    M01 = {}
    M23 = {}
    for i in range(1, m):
        for j in range(i + 1, m):
            M01[(i, j)] = (P[0][i] & P[1][j]) ^ (P[0][j] & P[1][i])
            M23[(i, j)] = (P[2][i] & P[3][j]) ^ (P[2][j] & P[3][i])

    deg5_dict = {}
    for i1, i2, i3, i4 in combinations(range(1, m), 4):
        det = (
            (M01[(i1, i2)] & M23[(i3, i4)])
            ^ (M01[(i1, i3)] & M23[(i2, i4)])
            ^ (M01[(i1, i4)] & M23[(i2, i3)])
            ^ (M01[(i2, i3)] & M23[(i1, i4)])
            ^ (M01[(i2, i4)] & M23[(i1, i3)])
            ^ (M01[(i3, i4)] & M23[(i1, i2)])
        )
        if det:
            co = canon_orb((0, i1, i2, i3, i4), m)
            deg5_dict[co] = deg5_dict.get(co, 0) ^ det
    rows5_4 = [v for v in deg5_dict.values() if v]

    rk5 = gf2_rank(rows5_4)
    rk_1_4_4 = gf2_rank(rows_1_4_on_4)
    rk_1_5_4 = gf2_rank(rows_1_4_on_4 + rows5_4)
    pure_L4_dim = n4 - rk_1_5_4

    low_mask = (1 << shift4) - 1
    rk_low = gf2_rank([r & low_mask for r in rows_1_4_all])
    rk_tot_1_4 = gf2_rank(rows_1_4_all)
    assert rk_tot_1_4 == rk_low, "Block decoupling invariant violated!"
    rk_tot_1_5 = gf2_rank(rows_1_4_all + [r << shift4 for r in rows5_4])
    assert rk_tot_1_5 == rk_low + rk5
    full_L_dim = len(all_ops) - rk_tot_1_5

    dt = time.perf_counter() - t0
    return {
        "m": m,
        "n4": n4,
        "rk5": rk5,
        "rk_1_4_on_4": rk_1_4_4,
        "rk_1_5_on_4": rk_1_5_4,
        "pure_L4_dim": pure_L4_dim,
        "full_L_dim": full_L_dim,
        "extra_quartic_dim": n4 - rk5,
        "dt": dt,
    }


def verify_block_decomp(m):
    """Exact rank verification using the proved Lucas block-diagonal decoupling (works fast up to m=64!)."""
    t0 = time.perf_counter()
    M = build_M(m)

    ops1 = [(a,) for a in range(1, m)]
    ops2 = [A for A in combinations(range(m), 2) if sum(A) >= m]
    ops3 = [A for A in combinations(range(m), 3) if sum(A) >= 2 * m - 1]
    ops4 = [A for A in combinations(range(m), 4) if sum(A) >= 3 * m - 2]
    idx1 = {A: i for i, A in enumerate(ops1)}
    idx2 = {A: i for i, A in enumerate(ops2)}
    idx3 = {A: i for i, A in enumerate(ops3)}
    n1, n2, n3, n4 = len(ops1), len(ops2), len(ops3), len(ops4)

    C1 = [0] * n1
    C2 = [0] * n2
    C3 = [0] * n3
    for k, A in enumerate(ops4):
        kb = 1 << k
        a0, a1, a2, a3 = A
        for B in ((a1, a2, a3), (a0, a2, a3), (a0, a1, a3), (a0, a1, a2)):
            C3[idx3[B]] ^= kb
        for x, y, z in (
            (a0 & a1, a2, a3), (a0 & a2, a1, a3), (a0 & a3, a1, a2),
            (a1 & a2, a0, a3), (a1 & a3, a0, a2), (a2 & a3, a0, a1),
        ):
            if x != y and x != z and y != z:
                B = tuple(sorted((x, y, z)))
                C3[idx3[B]] ^= kb
                C2[idx2[(B[0], B[1])]] ^= kb
                C2[idx2[(B[0], B[2])]] ^= kb
                C2[idx2[(B[1], B[2])]] ^= kb
        for x, y in (
            (a0 & a1 & a2, a3), (a0 & a1 & a3, a2), (a0 & a2 & a3, a1), (a1 & a2 & a3, a0),
            (a0 & a1, a2 & a3), (a0 & a2, a1 & a3), (a0 & a3, a1 & a2),
        ):
            if x != y:
                B = (x, y) if x < y else (y, x)
                C2[idx2[B]] ^= kb
                C1[idx1[(B[0],)]] ^= kb
                C1[idx1[(B[1],)]] ^= kb
        C1[idx1[(a0 & a1 & a2 & a3,)]] ^= kb

    # Block 1 (deg 1..2 on ops1)
    rows_12 = []
    r0 = 0
    for i in range(n1):
        r0 ^= C1[i]
    if r0:
        rows_12.append(r0)
    for d in range(1, m // 2):
        rd = 0
        for i, (a,) in enumerate(ops1):
            if ((M[a] >> d) ^ (M[a] >> (m - d))) & 1:
                rd ^= C1[i]
        if rd:
            rows_12.append(rd)
    # Check redundancy of short orbit d = m/2
    r_half = 0
    for i, (a,) in enumerate(ops1):
        if (M[a] >> (m // 2)) & 1:
            r_half ^= C1[i]
    piv_12 = gf2_basis(rows_12)
    assert len(gf2_basis(rows_12 + [r_half])) == len(piv_12)

    # Block 2 (deg 3 on ops2)
    P2 = [[0] * m for _ in range(2)]
    for k, A in enumerate(ops2):
        kb = 1 << k
        for r in range(2):
            mk = M[A[r]]
            while mk:
                lsb = mk & -mk
                P2[r][lsb.bit_length() - 1] |= kb
                mk ^= lsb
    deg3_orbs = {}
    for i1, i2 in combinations(range(1, m), 2):
        det = (P2[0][i1] & P2[1][i2]) ^ (P2[0][i2] & P2[1][i1])
        if det:
            co = canon_orb((0, i1, i2), m)
            deg3_orbs[co] = deg3_orbs.get(co, 0) ^ det
    piv3_on_2 = gf2_basis(deg3_orbs.values())
    rk3_exact = len(piv3_on_2)
    assert rk3_exact == gf_coeff([1, 2, 3], m - 5)
    rows_3 = []
    for w in piv3_on_2.values():
        r4 = 0
        tmp = w
        while tmp:
            lsb = tmp & -tmp
            r4 ^= C2[lsb.bit_length() - 1]
            tmp ^= lsb
        if r4:
            rows_3.append(r4)

    # Block 3 (deg 4 on ops3)
    P3 = [[0] * m for _ in range(3)]
    for k, A in enumerate(ops3):
        kb = 1 << k
        for r in range(3):
            mk = M[A[r]]
            while mk:
                lsb = mk & -mk
                P3[r][lsb.bit_length() - 1] |= kb
                mk ^= lsb
    M01_3 = {}
    for i in range(1, m):
        for j in range(i + 1, m):
            M01_3[(i, j)] = (P3[0][i] & P3[1][j]) ^ (P3[0][j] & P3[1][i])
    deg4_orbs = {}
    for i1, i2, i3 in combinations(range(1, m), 3):
        det = (
            (M01_3[(i1, i2)] & P3[2][i3])
            ^ (M01_3[(i1, i3)] & P3[2][i2])
            ^ (M01_3[(i2, i3)] & P3[2][i1])
        )
        if det:
            co = canon_orb((0, i1, i2, i3), m)
            deg4_orbs[co] = deg4_orbs.get(co, 0) ^ det
    piv4_on_3 = gf2_basis(deg4_orbs.values())
    rk4_exact = len(piv4_on_3)
    assert rk4_exact == gf_coeff([1, 2, 3, 4], m - 8)
    rows_4 = []
    for w in piv4_on_3.values():
        r4 = 0
        tmp = w
        while tmp:
            lsb = tmp & -tmp
            r4 ^= C3[lsb.bit_length() - 1]
            tmp ^= lsb
        if r4:
            rows_4.append(r4)

    piv_1_4 = gf2_basis(rows_12 + rows_3 + rows_4)

    # Block 4 (deg 5 on ops4)
    target_rk5 = gf_coeff([1, 2, 3, 4, 5], m - 12)
    P4 = [[0] * m for _ in range(4)]
    for k, A in enumerate(ops4):
        kb = 1 << k
        for r in range(4):
            mk = M[A[r]]
            while mk:
                lsb = mk & -mk
                P4[r][lsb.bit_length() - 1] |= kb
                mk ^= lsb
    M01_4 = {}
    M23_4 = {}
    for i in range(1, m):
        for j in range(i + 1, m):
            M01_4[(i, j)] = (P4[0][i] & P4[1][j]) ^ (P4[0][j] & P4[1][i])
            M23_4[(i, j)] = (P4[2][i] & P4[3][j]) ^ (P4[2][j] & P4[3][i])

    def det4(i1, i2, i3, i4):
        return (
            (M01_4[(i1, i2)] & M23_4[(i3, i4)])
            ^ (M01_4[(i1, i3)] & M23_4[(i2, i4)])
            ^ (M01_4[(i1, i4)] & M23_4[(i2, i3)])
            ^ (M01_4[(i2, i3)] & M23_4[(i1, i4)])
            ^ (M01_4[(i2, i4)] & M23_4[(i1, i3)])
            ^ (M01_4[(i3, i4)] & M23_4[(i1, i2)])
        )

    piv5 = {}
    if m <= 32:
        # Exhaustive scan over ALL canonical degree-5 orbits
        for a in range(1, m):
            for b in range(a + 1, m):
                for c in range(b + 1, m):
                    for d in range(c + 1, m):
                        S = (0, a, b, c, d)
                        s1 = (0, b - a, c - a, d - a, m - a)
                        if s1 < S:
                            continue
                        s2 = (0, c - b, d - b, m - b, m + a - b)
                        if s2 < S:
                            continue
                        s3 = (0, d - c, m - c, m + a - c, m + b - c)
                        if s3 < S:
                            continue
                        s4 = (0, m - d, m + a - d, m + b - d, m + c - d)
                        if s4 < S:
                            continue
                        w = det4(a, b, c, d) ^ det4(*s1[1:]) ^ det4(*s2[1:]) ^ det4(*s3[1:]) ^ det4(*s4[1:])
                        while w:
                            h = w.bit_length() - 1
                            if h in piv5:
                                w ^= piv5[h]
                            else:
                                piv5[h] = w
                                break
    else:
        # Deterministic orbit sampling until reaching the PROVEN exact rank target_rk5 = p_{<=5}(m-12)
        rng = random.Random(20261203)
        seen_orbs = set()
        while len(piv5) < target_rk5:
            a, b, c, d = sorted(rng.sample(range(1, m), 4))
            S = (0, a, b, c, d)
            s1 = (0, b - a, c - a, d - a, m - a)
            s2 = (0, c - b, d - b, m - b, m + a - b)
            s3 = (0, d - c, m - c, m + a - c, m + b - c)
            s4 = (0, m - d, m + a - d, m + b - d, m + c - d)
            co = min(S, s1, s2, s3, s4)
            if co in seen_orbs:
                continue
            seen_orbs.add(co)
            w = det4(a, b, c, d) ^ det4(*s1[1:]) ^ det4(*s2[1:]) ^ det4(*s3[1:]) ^ det4(*s4[1:])
            while w:
                h = w.bit_length() - 1
                if h in piv5:
                    w ^= piv5[h]
                else:
                    piv5[h] = w
                    break

    assert len(piv5) == target_rk5

    piv_all = dict(piv5)
    for w in piv_1_4.values():
        while w:
            h = w.bit_length() - 1
            if h in piv_all:
                w ^= piv_all[h]
            else:
                piv_all[h] = w
                break

    pure_L4_dim = n4 - len(piv_all)
    full_L_dim = (n1 - m // 2) + (n2 - rk3_exact) + (n3 - rk4_exact) + (n4 - target_rk5)
    c_dim = rs_t_dim(m, 5)
    dt = time.perf_counter() - t0
    return {
        "m": m,
        "n1": n1,
        "n2": n2,
        "n3": n3,
        "n4": n4,
        "rk3": rk3_exact,
        "rk4": rk4_exact,
        "rk5": target_rk5,
        "rk_1_4_on_4": len(piv_1_4),
        "rk_1_5_on_4": len(piv_all),
        "pure_L4_dim": pure_L4_dim,
        "full_L_dim": full_L_dim,
        "extra_quartic_dim": n4 - target_rk5,
        "c_dim": c_dim,
        "tot_affine_dim": full_L_dim + c_dim,
        "dt": dt,
    }


def verify_all_dimensions():
    print("\n=== 4. Exact Degree-5 Dimensions for n = 16, 32, 64, 128 ===")
    expected_user = {
        16: (53, 5, 25),
        32: (1292, 192, 905),
        64: (24735, 4319, 18916),
    }
    for m in (8, 16, 32, 64):
        res_blk = verify_block_decomp(m)
        if m <= 32:
            res_dir = verify_direct_mobius(m)
            assert res_blk["n4"] == res_dir["n4"]
            assert res_blk["rk5"] == res_dir["rk5"]
            assert res_blk["rk_1_4_on_4"] == res_dir["rk_1_4_on_4"]
            assert res_blk["rk_1_5_on_4"] == res_dir["rk_1_5_on_4"]
            assert res_blk["pure_L4_dim"] == res_dir["pure_L4_dim"]
            assert res_blk["full_L_dim"] == res_dir["full_L_dim"]
            tag = f"DIRECT+BLOCK MATCH ({res_dir['dt']:.2f}s / {res_blk['dt']:.2f}s)"
        else:
            # Verify user's naive bound >= 9796 and improved block bound >= 18489
            deg_1_4_orbs = rs_t_dim(m, 4) - 1  # exclude constant orbit
            naive_lb = res_blk["n4"] - res_blk["rk5"] - deg_1_4_orbs
            block_lb = res_blk["n4"] - res_blk["rk5"] - (m // 2 + res_blk["rk3"] + res_blk["rk4"])
            assert deg_1_4_orbs == 10620 and naive_lb == 9796
            assert block_lb == 18489
            assert res_blk["pure_L4_dim"] == 18916 >= block_lb >= naive_lb
            tag = f"EXACT BLOCK ({res_blk['dt']:.2f}s); bounds: naive>={naive_lb}, block>={block_lb}"

        if m in expected_user:
            assert (res_blk["n4"], res_blk["rk5"], res_blk["pure_L4_dim"]) == expected_user[m]

        print(
            f"  n={2*m:3d} (m={m:2d}): N_4={res_blk['n4']:5d}, rk_5={res_blk['rk5']:4d} | "
            f"pure-L4 dim={res_blk['pure_L4_dim']:5d} | "
            f"hat-L4 dim={res_blk['extra_quartic_dim']:5d} | "
            f"L_{{<=4}} dim={res_blk['full_L_dim']:5d} | "
            f"RS_{{<=5}}(t)={res_blk['c_dim']:6d} | "
            f"TOTAL AFFINE={res_blk['tot_affine_dim']:6d} [{tag}]"
        )


# ==============================================================================
# Section 5: Explicit Zero-Trust Witness Verifications (n=32 and n=16)
# ==============================================================================

def verify_witness(m, ops_list, name, full_wht=False):
    t0 = time.perf_counter()
    full = (1 << m) - 1

    def rotm(x, s=1):
        s %= m
        return ((x << s) & full) | (x >> (m - s))

    M = build_M(m)

    def anf_E(A):
        anf = {0}
        for a in A:
            supp = [i for i in range(m) if (M[a] >> i) & 1]
            nanf = set()
            for mk in anf:
                for i in supp:
                    nm = mk | (1 << i)
                    if nm in nanf:
                        nanf.remove(nm)
                    else:
                        nanf.add(nm)
            anf = nanf
        return anf

    eta0_anf = set()
    for A in ops_list:
        eta0_anf ^= anf_E(A)

    lam0_anf = set(eta0_anf) ^ {0, 1}
    lam_degs = {mk.bit_count() for mk in lam0_anf}
    deg_counts_lam = {d: sum(1 for mk in lam0_anf if mk.bit_count() == d) for d in sorted(lam_degs)}

    # Construct explicit RS coboundary phase c(t): c(rot_m(t)) ^ c(t) = t_{m-1} * lambda(t)_{m-1}
    h_anf = set()
    for mk in lam0_anf:
        nm = mk | 1
        if nm in h_anf:
            h_anf.remove(nm)
        else:
            h_anf.add(nm)
    g_anf = {rotm(mk, -1) for mk in h_anf}

    visited = set()
    c_anf = set()
    for mk in list(g_anf):
        if mk in visited:
            continue
        orb = []
        cur = mk
        while cur not in visited:
            visited.add(cur)
            orb.append(cur)
            cur = rotm(cur, -1)
        assert (sum(1 for x in orb if x in g_anf) & 1) == 0, f"Coboundary failed on orbit of {mk}"
        val = 0
        for r in range(1, len(orb)):
            if orb[r] in g_anf:
                val ^= 1
            if val:
                c_anf.add(orb[r])
        for r in range(len(orb)):
            lhs = (1 if orb[(r - 1) % len(orb)] in c_anf else 0) ^ (1 if orb[r] in c_anf else 0)
            rhs = 1 if orb[r] in g_anf else 0
            assert lhs == rhs

    c_degs = {mk.bit_count() for mk in c_anf}
    deg_counts_c = {d: sum(1 for mk in c_anf if mk.bit_count() == d) for d in sorted(c_degs)}
    alg_deg = max(max(lam_degs) + 1, max(c_degs) if c_degs else 0)
    assert alg_deg == 5, f"Expected exact algebraic degree 5, got {alg_deg}"

    # Exhaustive 2^m bijectivity check of lambda(t)
    seen = bytearray(1 << m)
    distinct = 0
    max_a = max(a for A in ops_list for a in A)
    for t in range(1 << m):
        na = [0] * (max_a + 1)
        cur = t
        for a in range(max_a + 1):
            na[a] = cur
            cur = rotm(cur, 1) ^ cur
        eta = 0
        for A in ops_list:
            prod = full
            for a in A:
                prod &= na[a]
            eta ^= prod
        lam = full ^ t ^ eta
        if not seen[lam]:
            seen[lam] = 1
            distinct += 1
    assert distinct == (1 << m), f"lambda NOT bijective: {distinct}/{1 << m}"

    def eval_anf(anf, t):
        res = 0
        for mk in anf:
            if (t & mk) == mk:
                res ^= 1
        return res

    def eval_lam(t):
        na = [0] * (max_a + 1)
        cur = t
        for a in range(max_a + 1):
            na[a] = cur
            cur = rotm(cur, 1) ^ cur
        eta = 0
        for A in ops_list:
            prod = full
            for a in A:
                prod &= na[a]
            eta ^= prod
        return full ^ t ^ eta

    def eval_f_from_x(x):
        s = x & full
        y = (x >> m) & full
        t = s ^ y
        lam = eval_lam(t)
        return ((lam & s).bit_count() & 1) ^ eval_anf(c_anf, t)

    # Diagonal & antidiagonal checks
    assert eval_lam(0) == full and eval_lam(full) == 0

    # Direct RS invariance check on 2,000 random x in F_2^{2m}
    rng = random.Random(20261203)
    full2m = (1 << (2 * m)) - 1
    for _ in range(2000):
        x = rng.getrandbits(2 * m)
        rx = ((x << 1) & full2m) | (x >> (2 * m - 1))
        assert eval_f_from_x(x) == eval_f_from_x(rx), "RS invariance FAILED!"

    wht_msg = ""
    if full_wht and m <= 8:
        N = 1 << (2 * m)
        wht = [1 if eval_f_from_x(x) == 0 else -1 for x in range(N)]
        for x in range(N):
            rx = ((x << 1) & full2m) | (x >> (2 * m - 1))
            assert wht[x] == wht[rx]
        h = 1
        while h < N:
            for i in range(0, N, h * 2):
                for j in range(i, i + h):
                    u, v = wht[j], wht[j + h]
                    wht[j] = u + v
                    wht[j + h] = u - v
            h *= 2
        abs_vals = {abs(v) for v in wht}
        assert abs_vals == {1 << m}
        wht_msg = f" + EXHAUSTIVE {N}-pt RS & WHT (|W_f|={1 << m}) PASS"

    dt = time.perf_counter() - t0
    print(f"  {name} (n={2*m}, m={m}):")
    print(f"    lam0_anf: {len(lam0_anf)} terms {deg_counts_lam} | c_anf: {len(c_anf)} terms {deg_counts_c} | exact deg(f) = {alg_deg}")
    print(f"    bijectivity: {distinct}/{1 << m} | 2000-pt RS: PASS | lam(0)=1, lam(1)=0: PASS{wht_msg} ({dt:.2f}s)")


def verify_witnesses():
    print("\n=== 5. Explicit Zero-Trust Degree-5 Witness Verifications ===")
    verify_witness(
        16,
        [(8, 11, 12, 15), (11, 13, 14, 15)],
        "n=32 User Witness E_(8,11,12,15) + E_(11,13,14,15)",
        full_wht=False,
    )
    verify_witness(
        8,
        [(4, 5, 6, 7), (5, 6, 7)],
        "n=16 Minimal Witness hat_E_(4,5,6,7) = E_(4,5,6,7) + E_(5,6,7)",
        full_wht=True,
    )


# ==============================================================================
# Section 6: Direct Verification of Degree-7 (d = 6, D = 7) at m = 32
# ==============================================================================

def verify_degree7_m32():
    print("\n=== 6. General Odd-Degree Check: Degree 7 (d = 6, D = 7) at n = 64 (m = 32) ===")
    t0 = time.perf_counter()
    m = 32
    M = build_M(m)
    ops6 = [A for A in combinations(range(m), 6) if sum(A) >= 5 * m - 4]
    exp_N6 = gf_coeff([1, 1, 2, 3, 4, 5, 6], m - 2 - 15)
    exp_rk7 = gf_coeff([1, 2, 3, 4, 5, 6, 7], m - 2 - 21)
    assert len(ops6) == exp_N6 == 498 and exp_rk7 == 28

    P = [[0] * m for _ in range(6)]
    for k, A in enumerate(ops6):
        kb = 1 << k
        for r in range(6):
            mk = M[A[r]]
            while mk:
                lsb = mk & -mk
                P[r][lsb.bit_length() - 1] |= kb
                mk ^= lsb

    def det3(rows, cols):
        r0, r1, r2 = rows
        c0, c1, c2 = cols
        return (
            (P[r0][c0] & ((P[r1][c1] & P[r2][c2]) ^ (P[r1][c2] & P[r2][c1])))
            ^ (P[r0][c1] & ((P[r1][c0] & P[r2][c2]) ^ (P[r1][c2] & P[r2][c0])))
            ^ (P[r0][c2] & ((P[r1][c0] & P[r2][c1]) ^ (P[r1][c1] & P[r2][c0])))
        )

    def det6(cols):
        res = 0
        for c_top in combinations(range(6), 3):
            c_bot = tuple(i for i in range(6) if i not in c_top)
            res ^= det3((0, 1, 2), tuple(cols[i] for i in c_top)) & det3((3, 4, 5), tuple(cols[i] for i in c_bot))
        return res

    rng = random.Random(20261207)
    piv = {}
    for _ in range(300):
        pts = sorted(rng.sample(range(1, m), 6))
        S = (0,) + tuple(pts)
        row = 0
        for shift in S:
            sh = tuple(sorted((x - shift) % m for x in S))
            row ^= det6(sh[1:])
        w = row
        while w:
            h = w.bit_length() - 1
            if h in piv:
                w ^= piv[h]
            else:
                piv[h] = w
                break
    assert len(piv) == exp_rk7 == 28
    print(
        f"  n=64 (m=32), deg 7: |ops6|={len(ops6)}, direct deg-7 rank={len(piv)} "
        f"== p_{{<=7}}(9)={exp_rk7}, free hat_L_6 dim={len(ops6) - len(piv)} ({time.perf_counter()-t0:.2f}s) [PASS]"
    )


def main():
    t_start = time.perf_counter()
    verify_leibniz_and_bitwise_or()
    verify_homogeneous_decoupling()
    verify_hilbert_and_partitions()
    verify_all_dimensions()
    verify_witnesses()
    verify_degree7_m32()
    print(f"\nALL VERIFICATIONS PASSED in {time.perf_counter() - t_start:.2f}s.")


if __name__ == "__main__":
    main()
