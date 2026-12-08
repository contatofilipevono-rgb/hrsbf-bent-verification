"""Explicit F_8 generator matrices for cyclic, extended-cyclic, and trace-punctured
constacyclic codes C(J) of arbitrary odd length N, using exact GF(2^{3t}) arithmetic.
"""
import math
import random
import numpy as np
from f8_core import MUL, TR, f8_rref, f8_rank, check_twisted_3orth_f8


def poly_mul_f2(a, b):
    res = 0
    while b:
        if b & 1:
            res ^= a
        a <<= 1
        b >>= 1
    return res


def poly_mod_f2(a, mod, deg):
    while a.bit_length() - 1 >= deg:
        shift = (a.bit_length() - 1) - deg
        a ^= mod << shift
    return a


def gf2_mul(a, b, mod, deg):
    return poly_mod_f2(poly_mul_f2(a, b), mod, deg)


def gf2_pow(a, e, mod, deg):
    res = 1
    base = poly_mod_f2(a, mod, deg)
    while e > 0:
        if e & 1:
            res = gf2_mul(res, base, mod, deg)
        base = gf2_mul(base, base, mod, deg)
        e >>= 1
    return res


def poly_gcd_f2(a, b):
    while b:
        # remainder of a mod b
        db = b.bit_length() - 1
        while a.bit_length() - 1 >= db:
            a ^= b << ((a.bit_length() - 1) - db)
        a, b = b, a
    return a


def prime_factors(n):
    facs = set()
    d = 2
    while d * d <= n:
        while n % d == 0:
            facs.add(d)
            n //= d
        d += 1
    if n > 1:
        facs.add(n)
    return sorted(facs)


def is_irreducible_f2(f, deg):
    """Rabin irreducibility test over F_2."""
    # Check x^{2^deg} == x mod f
    x = 2
    xp = x
    for _ in range(deg):
        xp = gf2_mul(xp, xp, f, deg)
    if xp != x:
        return False
    # For each prime p | deg, gcd(x^{2^{deg/p}} + x, f) == 1
    for p in prime_factors(deg):
        d = deg // p
        xp = x
        for _ in range(d):
            xp = gf2_mul(xp, xp, f, deg)
        if poly_gcd_f2(xp ^ x, f) != 1:
            return False
    return True


_IRRED_CACHE = {}


def find_irreducible_f2(deg):
    if deg in _IRRED_CACHE:
        return _IRRED_CACHE[deg]
    # Try trinomials / pentanomials first, then random
    high = (1 << deg) | 1
    for a in range(1, deg):
        f = high | (1 << a)
        if is_irreducible_f2(f, deg):
            _IRRED_CACHE[deg] = f
            return f
    for a in range(1, deg):
        for b in range(a + 1, deg):
            for c in range(b + 1, deg):
                f = high | (1 << a) | (1 << b) | (1 << c)
                if is_irreducible_f2(f, deg):
                    _IRRED_CACHE[deg] = f
                    return f
    rng = random.Random(12345 + deg)
    while True:
        f = high | (rng.randrange(0, 1 << (deg - 1)) << 1)
        if is_irreducible_f2(f, deg):
            _IRRED_CACHE[deg] = f
            return f


def ord_mod(base, N):
    k = 1
    x = base % N
    while x != 1:
        x = (x * base) % N
        k += 1
    return k


_FIELD_CACHE = {}


def get_field_for_N(N):
    """Build GF(2^{3t}) containing a primitive N-th root of unity zeta and embedded F_8.
    Returns (mod, deg, zeta_pows, emb_to_f8, f8_to_emb).
    """
    if N in _FIELD_CACHE:
        return _FIELD_CACHE[N]
    assert N % 2 == 1 and N >= 3
    t = ord_mod(8, N)
    deg = 3 * t
    mod = find_irreducible_f2(deg)
    q_minus_1 = (1 << deg) - 1
    assert q_minus_1 % N == 0
    assert q_minus_1 % 7 == 0

    rng = random.Random(999 + N)
    # 1. Find omega in GF(2^deg) satisfying omega^3 + omega + 1 = 0
    omega = None
    exp7 = q_minus_1 // 7
    while omega is None:
        u = rng.randrange(2, 1 << deg)
        w = gf2_pow(u, exp7, mod, deg)
        if w == 1:
            continue
        w2 = gf2_mul(w, w, mod, deg)
        w3 = gf2_mul(w2, w, mod, deg)
        if (w3 ^ w ^ 1) == 0:
            omega = w
        else:
            # try w^6 = w^{-1}
            wi = gf2_pow(w, 6, mod, deg)
            wi2 = gf2_mul(wi, wi, mod, deg)
            wi3 = gf2_mul(wi2, wi, mod, deg)
            if (wi3 ^ wi ^ 1) == 0:
                omega = wi
    w2 = gf2_mul(omega, omega, mod, deg)
    f8_to_emb = [0] * 8
    emb_to_f8 = {}
    for e in range(8):
        val = (1 if (e & 1) else 0) ^ (omega if (e & 2) else 0) ^ (w2 if (e & 4) else 0)
        f8_to_emb[e] = val
        emb_to_f8[val] = e
    assert len(emb_to_f8) == 8

    # 2. Find primitive N-th root of unity zeta
    expN = q_minus_1 // N
    pfacs = prime_factors(N)
    zeta = None
    while zeta is None:
        u = rng.randrange(2, 1 << deg)
        z = gf2_pow(u, expN, mod, deg)
        if z == 1:
            continue
        if all(gf2_pow(z, N // p, mod, deg) != 1 for p in pfacs):
            zeta = z
    zeta_pows = [1] * N
    cur = 1
    for i in range(1, N):
        cur = gf2_mul(cur, zeta, mod, deg)
        zeta_pows[i] = cur
    assert gf2_mul(cur, zeta, mod, deg) == 1

    res = (mod, deg, zeta_pows, emb_to_f8, f8_to_emb)
    _FIELD_CACHE[N] = res
    return res


def build_cyclic_f8_matrix(N, J, mode="ext"):
    """Build explicit F_8 generator matrix C of shape (m, L) for 8-closed exponent set J subset Z_N.
    mode:
      'std' : length N
      'ext' : length N+1 (0 in J gets value 1 at col N; all other cosets get 0 at col N)
      'tr4' : 7|N, restrict to S1 = {i in Z_N : tr(zeta^{(N/7)*i}) == 1}, length 4*N/7
      'tr3' : 7|N, restrict to S0 = {i in Z_N : tr(zeta^{(N/7)*i}) == 0}, length 3*N/7
    Returns uint8 array of shape (m_eff, L) (after dropping any linearly dependent rows for tr4/tr3).
    """
    J_set = set(x % N for x in J)
    for x in list(J_set):
        assert (8 * x) % N in J_set, f"J not 8-closed at {x}"
    mod, deg, zeta_pows, emb_to_f8, _ = get_field_for_N(N)

    # Partition J_set into 8-cosets
    seen = set()
    cosets = []
    for s in sorted(J_set):
        if s in seen:
            continue
        c = []
        x = s
        while x not in seen:
            seen.add(x)
            c.append(x)
            x = (8 * x) % N
        cosets.append(c)

    rows = []
    ext_col = []
    for c in cosets:
        s = c[0]
        ds = len(c)
        # Compute c0[i] = sum_{j=0}^{ds-1} zeta^{(s * 8^j * i) % N}
        c0 = np.zeros(N, dtype=np.uint8)
        for i in range(N):
            acc = 0
            for e in c:
                acc ^= zeta_pows[(e * i) % N]
            c0[i] = emb_to_f8[acc]
        for u in range(ds):
            # shift by u: c^(u)[i] = c0[(i + u) % N]
            row = np.roll(c0, -u)
            rows.append(row)
            ext_col.append(1 if s == 0 else 0)

    M = np.array(rows, dtype=np.uint8) if rows else np.zeros((0, N), dtype=np.uint8)
    assert f8_rank(M) == len(J_set), f"Rank mismatch: {f8_rank(M)} != {len(J_set)}"

    if mode == "std":
        return M
    elif mode == "ext":
        assert 0 in J_set
        col = np.array(ext_col, dtype=np.uint8)[:, None]
        return np.hstack([M, col])
    elif mode in ("tr4", "tr3"):
        assert N % 7 == 0
        step = N // 7
        gamma = [emb_to_f8[zeta_pows[(i * step) % N]] for i in range(N)]
        target_tr = 1 if mode == "tr4" else 0
        cols = [i for i in range(N) if int(TR[gamma[i]]) == target_tr]
        M_sub = M[:, cols]
        R_sub, _ = f8_rref(M_sub)
        return R_sub
    else:
        raise ValueError(mode)


if __name__ == "__main__":
    # Test 1: N=9 ext, J={0,1,8} -> len 10, dim 3 -> puncture 1 -> 9->1 d=3!
    C9 = build_cyclic_f8_matrix(9, [0, 1, 8], mode="ext")
    res = check_twisted_3orth_f8(np.zeros((0, C9.shape[1]), dtype=np.uint8), C9)
    print("N=9 ext:", C9.shape, res)
    assert res["violations"] == 0

    # Test 2: N=15 ext, J={0,1,2,4,8} -> len 16, dim 5
    C15 = build_cyclic_f8_matrix(15, [0, 1, 2, 4, 8], mode="ext")
    res = check_twisted_3orth_f8(np.zeros((0, C15.shape[1]), dtype=np.uint8), C15)
    print("N=15 ext:", C15.shape, res)
    assert res["violations"] == 0

    # Test 3: N=127 ext, J={w2(x)<=2} -> len 128, dim 29
    J127 = [x for x in range(127) if bin(x).count("1") <= 2]
    C127 = build_cyclic_f8_matrix(127, J127, mode="ext")
    res = check_twisted_3orth_f8(np.zeros((0, C127.shape[1]), dtype=np.uint8), C127)
    print("N=127 ext (w2<=2):", C127.shape, res)
    assert res["violations"] == 0

    # Test 4: N=21 tr4 (length 12), check a valid J avoiding 18 mod 21
    # 18 = -3 mod 21. Try J = {0, 1, 8, 2, 16}:
    J21 = [0, 1, 8, 2, 16]
    # Check 18 not in 4J+2J+J mod 21
    sums = {(4*a + 2*b + c) % 21 for a in J21 for b in J21 for c in J21}
    print("N=21 18 in sums?", 18 in sums)
    if 18 not in sums:
        C21 = build_cyclic_f8_matrix(21, J21, mode="tr4")
        res = check_twisted_3orth_f8(np.zeros((0, C21.shape[1]), dtype=np.uint8), C21)
        print("N=21 tr4:", C21.shape, res)
        assert res["violations"] == 0
