#!/usr/bin/env python3
r"""
Standalone Zero-Trust Verifier for n = 32 (T = 0 branch) and
Jordan-Flag Unitriangular Dimension Formula for n = 4, 8, 16, 32, 64, 128, 256.

Zero external dependencies (pure Python 3 standard library only).

Verifies:
  1. Exact Jordan-flag unitriangular dimension formula for n = 2^k (k = 2..8, n = 4..256):
       K(m)        = 2 + m + (2m - 1)(m - 1) / 3
       dim_T(m)    = (m - 1)(m - 2) / 6
       free_ct(m)  = (m^2 + 2) / 6
       J(k - 1)    = (m + (-1)^k) / 3          (Jacobsthal number)
       unit_eqs(m) = (m^2 + m - 1 + (-1)^k) / 6
       tri_eqs(m)  = unit_eqs(m) - J(k - 1)
       TOT_DIM(n)  = (2m^2 + 2m + 7 - (-1)^k) / 6 = (n^2 + 2n + 14 - 2(-1)^k) / 12
  2. Exact descending Jordan-flag induction in n = 32 (T = 0, anti = 1):
       Closes all 45/45 equations and proves ALL T = 0 cubic RS bent functions
       in n = 32 form a SINGLE AFFINE SUBSPACE of dimension 92 (2^92 functions).
  3. Zero-Trust full 2^16 bijection check on 5 random functions from the 92-dim
       affine subspace in n = 32 (65536/65536 images) and 5 1-bit perturbations
       outside the subspace (all non-bijective).
"""

import random
import time


def par(z: int) -> int:
    return z.bit_count() & 1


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


def affine_space(piv, nvars: int):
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


def build_anf_model(n: int):
    m = n // 2
    orbs = []
    for d in range(1, m + 1):
        orbs.append(sorted({tuple(sorted(((0 + r) % n, (d + r) % n))) for r in range(n)}))
    idx_anti = m - 1
    seen3 = set()
    for a in range(1, n):
        for b in range(a + 1, n):
            S = (0, a, b)
            if S in seen3:
                continue
            o = sorted({tuple(sorted(((0 + r) % n, (a + r) % n, (b + r) % n))) for r in range(n)})
            for Tt in o:
                if Tt[0] == 0:
                    seen3.add(Tt)
            orbs.append(o)
    K23 = len(orbs)

    T_dict = {}
    lam0_const = 0
    lam0_lin = [0] * m
    lam0_quad = [[0] * m for _ in range(m)]
    for oi, o in enumerate(orbs):
        bit = 1 << oi
        for mon in o:
            if not any((idx % m) == 0 for idx in mon):
                continue
            terms = [(0, 0)]
            for idx in mon:
                c = idx % m
                cb = 1 << c
                if idx < m:
                    terms = [(sm | cb, tm) for sm, tm in terms]
                else:
                    nt = []
                    for sm, tm in terms:
                        nt.append((sm | cb, tm))
                        nt.append((sm, tm | cb))
                    terms = nt
            for sm, tm in terms:
                if not (sm & 1):
                    continue
                s_wt = sm.bit_count()
                if s_wt == 1:
                    t_wt = tm.bit_count()
                    if t_wt == 0:
                        lam0_const ^= bit
                    elif t_wt == 1:
                        lam0_lin[tm.bit_length() - 1] ^= bit
                    elif t_wt == 2:
                        lsb = tm & -tm
                        a = lsb.bit_length() - 1
                        b = (tm ^ lsb).bit_length() - 1
                        lam0_quad[a][b] ^= bit
                elif s_wt == 2 and tm.bit_count() == 1:
                    j = (sm ^ 1).bit_length() - 1
                    k = tm.bit_length() - 1
                    T_dict[(j, k)] = T_dict.get((j, k), 0) ^ bit

    Tfun = list(gf2_basis([v for v in T_dict.values() if v != 0]).values())
    return K23, idx_anti, Tfun, lam0_const, lam0_lin, lam0_quad


def verify_dimension_for_n(n: int):
    t0 = time.perf_counter()
    m = n // 2
    k_exp = n.bit_length() - 1
    full_mask = (1 << m) - 1
    K23, idx_anti, Tfun, lam0_const, lam0_lin, lam0_quad = build_anf_model(n)
    dim_T = len(Tfun)
    K = K23 + 2

    def rotm(x, shift=1):
        shift %= m
        return ((x << shift) & full_mask) | (x >> (m - shift))

    def apply_Nk(x, r):
        for _ in range(r):
            x = rotm(x, 1) ^ x
        return x

    row0_Nr = []
    for r in range(m):
        mask = 0
        for i in range(m):
            if apply_Nk(1 << i, r) & 1:
                mask |= 1 << i
        row0_Nr.append(mask)

    def D_v_at_0(v):
        mk = 0
        bits = [a for a in range(m) if (v >> a) & 1]
        for a in bits:
            mk ^= lam0_lin[a]
        for i1 in range(len(bits)):
            a = bits[i1]
            row = lam0_quad[a]
            for i2 in range(i1 + 1, len(bits)):
                mk ^= row[bits[i2]]
        return mk

    def D_v_D_k(v, k_bit):
        mk = 0
        for a in range(m):
            if a != k_bit and ((v >> a) & 1):
                mk ^= lam0_quad[a][k_bit] if a < k_bit else lam0_quad[k_bit][a]
        return mk

    base_eqs = [(1 << idx_anti, 1)] + [(t, 0) for t in Tfun]
    piv_base = gf2_solve(base_eqs)
    n_base = len(piv_base)

    def add_eq(piv, mk, rhs):
        while mk:
            h = mk.bit_length() - 1
            if h in piv:
                pm, pr = piv[h]
                mk ^= pm
                rhs ^= pr
            else:
                piv[h] = (mk, rhs)
                return
        assert rhs == 0, f"Inconsistent system at n={n}!"

    piv_tri = dict(piv_base)
    for r in range(1, m):
        v_r = apply_Nk(1, m - r)
        w_bits = [i for i in range(m) if (row0_Nr[r] >> i) & 1]
        vr_rots = [rotm(v_r, -i) for i in w_bits]
        mk0 = 0
        for rv in vr_rots:
            mk0 ^= D_v_at_0(rv)
        add_eq(piv_tri, mk0, 0)
        for k_bit in range(m):
            mk = 0
            for i, rv in zip(w_bits, vr_rots):
                mk ^= D_v_D_k(rv, (k_bit - i) % m)
            add_eq(piv_tri, mk, 0)

    tri_eqs = len(piv_tri) - n_base
    piv_all = dict(piv_tri)
    for r in range(1, m + 1):
        v_r = apply_Nk(1, m - r)
        w_bits = [i for i in range(m) if (row0_Nr[r - 1] >> i) & 1]
        vr_rots = [rotm(v_r, -i) for i in w_bits]
        mk0 = 0
        for rv in vr_rots:
            mk0 ^= D_v_at_0(rv)
        add_eq(piv_all, mk0, 1)
        for k_bit in range(m):
            mk = 0
            for i, rv in zip(w_bits, vr_rots):
                mk ^= D_v_D_k(rv, (k_bit - i) % m)
            add_eq(piv_all, mk, 0)

    unit_eqs = len(piv_all) - n_base
    tot_dim = (K23 - len(piv_all)) + 2

    # Check against exact closed-form formulas!
    sign = 1 if (k_exp % 2 == 0) else -1
    exp_K = 2 + m + (2 * m - 1) * (m - 1) // 3
    exp_T = (m - 1) * (m - 2) // 6
    exp_J = (m + sign) // 3
    exp_unit = (m * m + m - 1 + sign) // 6
    exp_tri = exp_unit - exp_J
    exp_tot = (2 * m * m + 2 * m + 7 - sign) // 6

    assert K == exp_K and dim_T == exp_T
    assert tri_eqs == exp_tri and unit_eqs == exp_unit and tot_dim == exp_tot

    dt = time.perf_counter() - t0
    print(
        f"  n={n:3d} (m={m:3d}): K={K:5d} | dim_T={dim_T:4d} | tri_eqs={tri_eqs:4d} | "
        f"unit_eqs={unit_eqs:4d} | J={exp_J:2d} | TOT_DIM={tot_dim:4d} [EXACT FORMULA MATCH, {dt:.2f}s]"
    )
    return piv_all, K23, lam0_lin, lam0_quad


def verify_n32_induction_and_zt():
    """Exact descending Jordan-flag induction for n=32 (T=0, anti=1) + Zero-Trust 65536 bijection check."""
    t0 = time.perf_counter()
    n = 32
    m = 16
    full_mask = (1 << m) - 1
    K23, idx_anti, Tfun, lam0_const, lam0_lin, lam0_quad = build_anf_model(n)
    eqs1 = [(1 << idx_anti, 1)] + [(t, 0) for t in Tfun]
    x0, ker = affine_space(gf2_solve(eqs1), K23)
    dim_ker = len(ker)

    def proj(mask):
        return (
            sum((par(mask & ker[j]) << j) for j in range(dim_ker)),
            par(mask & x0),
        )

    assert proj(lam0_const) == (0, 1)
    L_proj = [proj(lam0_lin[a]) for a in range(m)]
    Q_proj = [[proj(lam0_quad[a][b]) if a < b else (0, 0) for b in range(m)] for a in range(m)]

    def rotm(x, shift=1):
        shift %= m
        return ((x << shift) & full_mask) | (x >> (m - shift))

    def apply_Nk(x, r):
        for _ in range(r):
            x = rotm(x, 1) ^ x
        return x

    U = [apply_Nk(1, j) for j in range(m)]

    def lam_at(t):
        out = []
        for i in range(m):
            tr = rotm(t, -i)
            bits = [a for a in range(m) if (tr >> a) & 1]
            vec = 0
            c = 1  # lam0_const == 1
            for a in bits:
                vv, cc = L_proj[a]
                vec ^= vv
                c ^= cc
            for i1 in range(len(bits)):
                a = bits[i1]
                for i2 in range(i1 + 1, len(bits)):
                    vv, cc = Q_proj[a][bits[i2]]
                    vec ^= vv
                    c ^= cc
            out.append((vec, c))
        return out

    fcache = {}

    def get_f(t):
        res = fcache.get(t)
        if res is None:
            res = lam_at(t)
            fcache[t] = res
        return res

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
        L = {}
        for i in range(d):
            for j in range(i + 1, d):
                a, b = U_basis[i], U_basis[j]
                f0, fa, fb, fab = get_f(0), get_f(a), get_f(b), get_f(a ^ b)
                vec = 0
                c = 0
                for bit in range(m):
                    if (w >> bit) & 1:
                        vec ^= f0[bit][0] ^ fa[bit][0] ^ fb[bit][0] ^ fab[bit][0]
                        c ^= f0[bit][1] ^ fa[bit][1] ^ fb[bit][1] ^ fab[bit][1]
                vec, c = reduce_form(vec, c, piv)
                if vec or c:
                    B[(i, j)] = (vec, c)
        for i in range(d):
            a = U_basis[i]
            f0, fa = get_f(shift), get_f(a ^ shift)
            vec = 0
            c = 0
            for bit in range(m):
                if (w >> bit) & 1:
                    vec ^= f0[bit][0] ^ fa[bit][0]
                    c ^= f0[bit][1] ^ fa[bit][1]
            vec, c = reduce_form(vec, c, piv)
            if vec or c:
                L[i] = (vec, c)
        return B, L

    def check_preserves_Vr(r, piv):
        Vr_basis = U[m - r :]
        orth_basis = U[r:]
        for vv in Vr_basis:
            for t in [0] + [1 << a for a in range(m)]:
                f1, f2 = get_f(t), get_f(t ^ vv)
                for u_orth in orth_basis:
                    vec = 0
                    c = 0
                    for bit in range(m):
                        if (u_orth >> bit) & 1:
                            vec ^= f1[bit][0] ^ f2[bit][0]
                            c ^= f1[bit][1] ^ f2[bit][1]
                    vec, c = reduce_form(vec, c, piv)
                    if vec or c:
                        return False
        return True

    def solve_balanced_BL(B, L, k):
        all_v = [vec for vec, _ in B.values() if vec] + [vec for vec, _ in L.values() if vec]
        bvecs = []
        bmap = {}
        for vec in all_v:
            w = vec
            while w:
                h = w.bit_length() - 1
                if h in bmap:
                    w ^= bmap[h][0]
                else:
                    idx = len(bvecs)
                    bvecs.append(vec)
                    vv = vec
                    comb = 1 << idx
                    while vv:
                        hh = vv.bit_length() - 1
                        if hh in bmap:
                            bv, bc = bmap[hh]
                            vv ^= bv
                            comb ^= bc
                        else:
                            bmap[hh] = (vv, comb)
                            break
                    break

        def to_m(vec):
            vv = vec
            mask = 0
            while vv:
                hh = vv.bit_length() - 1
                bv, bc = bmap[hh]
                vv ^= bv
                mask ^= bc
            return mask

        Bt = [(i, j, to_m(vec), c) for (i, j), (vec, c) in B.items()]
        Lt = [(i, to_m(vec), c) for i, (vec, c) in L.items()]
        bal_zs = []
        for z in range(1 << len(bvecs)):
            Bmat = [0] * k
            for i, j, mask, c in Bt:
                if c ^ par(mask & z):
                    Bmat[i] |= 1 << j
                    Bmat[j] |= 1 << i
            Lvec = 0
            for i, mask, c in Lt:
                if c ^ par(mask & z):
                    Lvec |= 1 << i
            rp = gf2_solve([(row, 0) for row in Bmat if row != 0])
            _, rker = affine_space(rp, k)
            is_bal = False
            for u in rker:
                val = par(Lvec & u)
                for i in range(k):
                    if (u >> i) & 1:
                        val ^= par((Bmat[i] >> (i + 1)) & (u >> (i + 1)))
                if val == 1:
                    is_bal = True
                    break
            if is_bal:
                bal_zs.append(z)
        new_eqs = []
        for mask in range(1, 1 << len(bvecs)):
            vals = {par(mask & z) for z in bal_zs}
            if len(vals) == 1:
                kv = 0
                for idx in range(len(bvecs)):
                    if (mask >> idx) & 1:
                        kv ^= bvecs[idx]
                new_eqs.append((kv, next(iter(vals))))
        return len(bvecs), len(bal_zs), new_eqs

    all_eqs = []
    piv = {}
    for k in range(m, 0, -1):
        Uk = U[m - k :]
        w = U[k - 1]
        cgens = U[: m - k]
        nc = len(cgens)
        B0, L0 = get_BL(w, Uk, 0, piv)
        dim0 = len(gf2_basis([v for v, _ in B0.values() if v] + [v for v, _ in L0.values() if v]))
        if dim0 > 0:
            d, nbal, neqs = solve_balanced_BL(B0, L0, k)
            all_eqs.extend(neqs)
            piv = gf2_solve(all_eqs)
        while True:
            B0, L0 = get_BL(w, Uk, 0, piv)
            assert len(B0) == 0
            dL = []
            for b in range(nc):
                _, Lg = get_BL(w, Uk, cgens[b], piv)
                dL.append({i: (Lg.get(i, (0, 0))[0] ^ L0.get(i, (0, 0))[0], Lg.get(i, (0, 0))[1] ^ L0.get(i, (0, 0))[1]) for i in range(k)})
            sh_eqs = []
            for i in range(1, k):
                v0, c0 = L0.get(i, (0, 0))
                cmask = sum((dL[b][i][1] << b) for b in range(nc))
                if cmask or c0:
                    sh_eqs.append((cmask, c0))
                all_bits = v0
                for b in range(nc):
                    all_bits |= dL[b][i][0]
                while all_bits:
                    lsb = all_bits & -all_bits
                    j = lsb.bit_length() - 1
                    all_bits ^= lsb
                    jmask = sum((((dL[b][i][0] >> j) & 1) << b) for b in range(nc))
                    sh_eqs.append((jmask, (v0 >> j) & 1))
            s0, sker = affine_space(gf2_solve(sh_eqs), nc)
            old = len(piv)
            for s_mask in [s0] + [s0 ^ sk for sk in sker]:
                vec, c = L0.get(0, (0, 0))
                for b in range(nc):
                    if (s_mask >> b) & 1:
                        vec ^= dL[b][0][0]
                        c ^= dL[b][0][1]
                vec, c = reduce_form(vec, c, piv)
                if vec != 0:
                    all_eqs.append((vec, c ^ 1))
                    piv = gf2_solve(all_eqs)
                else:
                    assert c == 1
            if len(piv) == old:
                break
        if k > 1:
            assert check_preserves_Vr(k - 1, piv)

    assert len(piv) == 45
    # Verify unit diagonal on all 16 layers
    for r in range(1, m + 1):
        v_r = U[m - r]
        w_r = U[r - 1]
        for t in [0] + [1 << a for a in range(m)]:
            f1, f2 = get_f(t), get_f(t ^ v_r)
            vec = 0
            c = 0
            for bit in range(m):
                if (w_r >> bit) & 1:
                    vec ^= f1[bit][0] ^ f2[bit][0]
                    c ^= f1[bit][1] ^ f2[bit][1]
            vec, c = reduce_form(vec, c, piv)
            assert vec == 0 and c == 1

    # Zero-Trust 65536 bijection check on 5 random samples inside and 5 1-bit outside
    u0, u_ker = affine_space(piv, dim_ker)
    assert len(u_ker) == 90

    def is_bijective_u(u):
        c_vec = x0
        for j in range(dim_ker):
            if (u >> j) & 1:
                c_vec ^= ker[j]
        # Compute L[a] and Q[a][b] for lambda(t) (all 16 bits via rotation of lam0!)
        L0_bits = [par(lam0_lin[a] & c_vec) for a in range(m)]
        Q0_bits = [[par(lam0_quad[a][b] & c_vec) if a < b else 0 for b in range(m)] for a in range(m)]
        L = [0] * m
        Q = [[0] * m for _ in range(m)]
        for i in range(m):
            for a in range(m):
                if L0_bits[(a - i) % m]:
                    L[a] |= 1 << i
            for a in range(m):
                for b in range(a + 1, m):
                    ra, rb = (a - i) % m, (b - i) % m
                    if ra > rb:
                        ra, rb = rb, ra
                    if Q0_bits[ra][rb]:
                        Q[a][b] |= 1 << i
        vals = [0] * (1 << m)
        vals[0] = full_mask
        for t in range(1, 1 << m):
            lsb = t & -t
            a = lsb.bit_length() - 1
            prev = t ^ lsb
            y = vals[prev] ^ L[a]
            rem = prev
            while rem:
                bb = rem & -rem
                b = bb.bit_length() - 1
                rem ^= bb
                y ^= Q[a][b]
            vals[t] = y
        assert vals[full_mask] == 0
        return len(set(vals)) == (1 << m)

    rng = random.Random(20261202)
    for _ in range(5):
        u = u0
        for uk in u_ker:
            if rng.getrandbits(1):
                u ^= uk
        assert is_bijective_u(u)
        h_flip = rng.choice(list(piv.keys()))
        assert not is_bijective_u(u ^ (1 << h_flip))

    print(
        f"  n=32 descending Jordan-flag induction: 45/45 eqs CLOSED + 16/16 unitriangular layers + "
        f"5/5 Zero-Trust 65536-pt bijection checks PASS ({time.perf_counter()-t0:.2f}s)"
    )


def main():
    print("=== Jordan-Flag Unitriangular Dimension Formula Verification (n = 4..256) ===")
    for n in (4, 8, 16, 32, 64, 128, 256):
        verify_dimension_for_n(n)
    print("\n=== Exact Descending Jordan-Flag Induction & Zero-Trust Check for n = 32 (T = 0) ===")
    verify_n32_induction_and_zt()
    print("\nALL CHECKS PASSED.")


if __name__ == "__main__":
    main()
