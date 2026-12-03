#!/usr/bin/env python3
"""
Exact computational verification of the Jordan-Jacobsthal method for
exterior powers Lambda^r(F_p[u]/(u^m)) and modular Grassmannian cohomology
H^*(Gr(r, m); F_p) in characteristic p.

Zero external dependencies (pure Python 3).

Verifies:
  1. Exact isomorphism (H^*(Gr(r,m); F_p), x h) ~= (Lambda^r(F_p[u]/(u^m)), D_r)
     with degree shift C(r,2), via Pieri's rule.
  2. Exact rank of D_r^k (degree-by-degree over F_p) and full Jordan block partition
     across p in {2, 3, 5, 7}, m = p^a, both p not| r (including Lambda^5, Lambda^7 in
     char 2) and p | r.
  3. Exact graded Hilbert series of coker(D_r) and H^*(Gr(r,m); F_p)/(h) vs.
     the rational q-Catalan polynomial [m choose r]_q / [m]_q.
  4. Direct verification of the ring automorphism
     Phi(u_i) = u_i + r^{-1}(e_2 + ... + e_r) on R = F_p[u_1,...,u_r]/(u_1^m,...,u_r^m),
     confirming it preserves u_i^m = 0, preserves im(alpha) (even for p = 2!),
     is invertible, and intertwines e_1 with prod(1+u_i) - 1.
  5. Direct comparison of Jordan partitions of the derivation D_r vs. the cyclic
     group action (g - 1) on Lambda^r(F_p[C_m]) when p | r (showing they diverge!).
  6. Non-prime-power counterexamples (e.g. m = 6) showing necessity of m = p^a.
"""

from itertools import combinations, product
from math import comb, gcd
from collections import Counter, defaultdict
import time


# =============================================================================
# 1. Exact F_p linear algebra
# =============================================================================

def rank_mod_p(rows, ncols, p):
    """Exact rank of a matrix (list of dense row lists mod p) over F_p."""
    if not rows or ncols == 0:
        return 0
    if p == 2:
        # Ultra-fast bitmask Gaussian elimination for p = 2
        basis = {}
        for row in rows:
            mask = 0
            for j, val in enumerate(row):
                if val & 1:
                    mask |= (1 << j)
            while mask:
                lsb = mask & -mask
                if lsb in basis:
                    mask ^= basis[lsb]
                else:
                    basis[lsb] = mask
                    break
        return len(basis)
    else:
        # General prime p: sparse-pivot Gaussian elimination
        pivots = {}  # col -> (dict or list) normalized so pivots[col][col] == 1
        for row in rows:
            cur = {j: v % p for j, v in enumerate(row) if v % p != 0}
            while cur:
                col = min(cur)
                if col in pivots:
                    factor = cur[col]
                    prow = pivots[col]
                    for j, pv in prow.items():
                        nv = (cur.get(j, 0) - factor * pv) % p
                        if nv == 0:
                            cur.pop(j, None)
                        else:
                            cur[j] = nv
                else:
                    inv = pow(cur[col], p - 2, p)
                    pivots[col] = {j: (v * inv) % p for j, v in cur.items()}
                    break
        return len(pivots)


def rank_sparse_mod_p(sparse_rows, p):
    """Exact rank of a list of sparse rows (dicts col -> val mod p) over F_p."""
    if not sparse_rows:
        return 0
    if p == 2:
        basis = {}
        for row in sparse_rows:
            mask = 0
            for j, v in row.items():
                if v & 1:
                    mask |= (1 << j)
            while mask:
                lsb = mask & -mask
                if lsb in basis:
                    mask ^= basis[lsb]
                else:
                    basis[lsb] = mask
                    break
        return len(basis)
    else:
        pivots = {}
        for row in sparse_rows:
            cur = {j: v % p for j, v in row.items() if v % p != 0}
            while cur:
                col = min(cur)
                if col in pivots:
                    factor = cur[col]
                    prow = pivots[col]
                    for j, pv in prow.items():
                        nv = (cur.get(j, 0) - factor * pv) % p
                        if nv == 0:
                            cur.pop(j, None)
                        else:
                            cur[j] = nv
                else:
                    inv = pow(cur[col], p - 2, p)
                    pivots[col] = {j: (v * inv) % p for j, v in cur.items()}
                    break
        return len(pivots)


# =============================================================================
# 2. Polynomial arithmetic (q-binomials, rational q-Catalan)
# =============================================================================

def poly_mul(a, b):
    if not a or not b:
        return []
    res = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                res[i + j] += x * y
    while res and res[-1] == 0:
        res.pop()
    return res


def poly_divmod_exact(num, den):
    """Exact polynomial division in Z[q]. Returns (quotient, remainder)."""
    a = list(num)
    while a and a[-1] == 0:
        a.pop()
    d = list(den)
    while d and d[-1] == 0:
        d.pop()
    if not d:
        raise ZeroDivisionError
    deg_d = len(d) - 1
    lc = d[-1]
    q = [0] * max(0, len(a) - deg_d)
    while len(a) >= len(d):
        if a[-1] % lc != 0:
            return None, a
        c = a[-1] // lc
        shift = len(a) - len(d)
        q[shift] = c
        for i in range(len(d)):
            a[shift + i] -= c * d[i]
        while a and a[-1] == 0:
            a.pop()
    return q, a


def q_binomial(m, r):
    """Exact Gaussian binomial polynomial [m choose r]_q as list of int coeffs."""
    if r < 0 or r > m:
        return []
    # dp[i][j] = [i choose j]_q using Pascal recurrence:
    # [i choose j]_q = [i-1 choose j]_q + q^{i-j} [i-1 choose j-1]_q
    dp = [[1] if j == 0 else [] for j in range(r + 1)]
    for i in range(1, m + 1):
        new_dp = [[1]] + [[] for _ in range(r)]
        for j in range(1, min(i, r) + 1):
            a = dp[j]
            b = dp[j - 1]
            shift = i - j
            length = max(len(a), (len(b) + shift) if b else 0)
            poly = [0] * length
            for idx, v in enumerate(a):
                poly[idx] += v
            for idx, v in enumerate(b):
                poly[idx + shift] += v
            while poly and poly[-1] == 0:
                poly.pop()
            new_dp[j] = poly
        dp = new_dp
    return dp[r]


def rational_q_catalan(m, r):
    """Returns [m choose r]_q / [m]_q if exact in Z[q], else None."""
    num = q_binomial(m, r)
    den = [1] * m  # [m]_q = 1 + q + ... + q^{m-1}
    q, rem = poly_divmod_exact(num, den)
    if rem:
        return None
    return q


# =============================================================================
# 3. Graded structure of Lambda^r(F_p[u]/(u^m)) and D_r (degree-by-degree)
# =============================================================================

def build_graded_exterior(m, r):
    """
    Build the graded basis of Lambda^r(F_p[u]/(u^m)) and the sparse matrices
    of D_r : M_d -> M_{d+1}.
    Basis elements in degree d are strict tuples (i_1 < ... < i_r) summing to d.
    Also verifies exact Pieri correspondence with Schubert basis of Gr(r, m).
    """
    by_deg = defaultdict(list)
    for tup in combinations(range(m), r):
        by_deg[sum(tup)].append(tup)

    min_deg = r * (r - 1) // 2
    max_deg = r * (2 * m - r - 1) // 2

    idx_by_deg = {}
    for d in range(min_deg, max_deg + 1):
        by_deg[d].sort()
        idx_by_deg[d] = {t: i for i, t in enumerate(by_deg[d])}

    # Sparse transition maps D_d : M_d -> M_{d+1}
    # Stored as list of dicts (one per basis vector in M_d, mapping target_idx -> coeff 1)
    # Note: every surviving coefficient in D_r(u^{i_1} ^ ... ^ u^{i_r}) is +1.
    D_maps = {}
    for d in range(min_deg, max_deg):
        src = by_deg[d]
        dst_idx = idx_by_deg[d + 1]
        cols = []
        for tup in src:
            img = {}
            for k in range(r):
                nxt = tup[k] + 1
                if nxt < m and (k == r - 1 or nxt < tup[k + 1]):
                    ntup = tup[:k] + (nxt,) + tup[k + 1:]
                    img[dst_idx[ntup]] = 1
            cols.append(img)
        D_maps[d] = cols

    return by_deg, idx_by_deg, D_maps, min_deg, max_deg


def verify_pieri_isomorphism(m, r):
    """
    Independently construct H^*(Gr(r, m)) with Schubert basis lambda <= r x (m-r)
    and Pieri's rule h * sigma_lambda = sum_{mu = lambda + box} sigma_mu.
    Verify exact bijection Psi(sigma_lambda) = (lambda_r, lambda_{r-1}+1, ..., lambda_1+r-1)
    with degree shift C(r, 2) and identical action matrix.
    """
    shift = r * (r - 1) // 2

    # Generate all partitions lambda = (l_1 >= l_2 >= ... >= l_r >= 0) with l_1 <= m - r
    def gen_parts(k, max_val):
        if k == 0:
            yield ()
            return
        for v in range(max_val + 1):
            for rest in gen_parts(k - 1, v):
                yield (v,) + rest

    parts = list(gen_parts(r, m - r))
    assert len(parts) == comb(m, r), f"Expected {comb(m, r)} partitions, got {len(parts)}"

    # Check bijection to strict r-subsets of {0,...,m-1}
    mapped = {}
    for lam in parts:
        # i_k = lam_{r+1-k} + k - 1 for k = 1..r (0-indexed: j = 0..r-1 -> lam[r-1-j] + j)
        tup = tuple(lam[r - 1 - j] + j for j in range(r))
        assert all(0 <= tup[j] < m for j in range(r))
        assert all(tup[j] < tup[j + 1] for j in range(r - 1))
        assert sum(tup) == sum(lam) + shift
        mapped[lam] = tup

    assert len(set(mapped.values())) == comb(m, r)

    # Check Pieri's rule == D_r on every single Schubert class
    for lam in parts:
        # Pieri neighbors: add 1 to lam[a] if valid partition inside r x (m-r)
        pieri_imgs = set()
        for a in range(r):
            if lam[a] + 1 <= (m - r if a == 0 else lam[a - 1]):
                mu = lam[:a] + (lam[a] + 1,) + lam[a + 1:]
                pieri_imgs.add(mapped[mu])

        # D_r neighbors of mapped[lam]
        tup = mapped[lam]
        dr_imgs = set()
        for k in range(r):
            nxt = tup[k] + 1
            if nxt < m and (k == r - 1 or nxt < tup[k + 1]):
                ntup = tup[:k] + (nxt,) + tup[k + 1:]
                dr_imgs.add(ntup)

        assert pieri_imgs == dr_imgs, f"Mismatch at {lam}: {pieri_imgs} vs {dr_imgs}"

    return True


def analyze_Dr(m, r, p):
    """
    Compute exact ranks of D_r^k for all k >= 0 (until rank = 0),
    exact Jordan block partition of D_r over F_p,
    and exact graded Hilbert series of coker(D_r) and H^*(Gr(r,m); F_p)/(h).
    """
    by_deg, idx_by_deg, D_maps, min_deg, max_deg = build_graded_exterior(m, r)
    total_dim = comb(m, r)

    # Maintain current power D_r^k acting from M_d -> M_{d+k}
    # curr[d] is list of sparse vectors (dicts idx -> coeff mod p) representing images of M_d basis
    curr = {
        d: [{i: 1} for i in range(len(by_deg[d]))]
        for d in range(min_deg, max_deg + 1)
    }

    ranks = [total_dim]  # k = 0
    coker_hilbert = {}   # degree d (in Lambda^r) -> dim(coker(D_r)_d)
    rank_D1_by_deg = {}  # rank of D_r: M_d -> M_{d+1}

    k = 0
    while True:
        k += 1
        next_curr = {}
        total_rank_k = 0
        for d in range(min_deg, max_deg - k + 1):
            dst_deg = d + k - 1
            D_step = D_maps[dst_deg]
            vecs = curr[d]
            new_vecs = []
            for v in vecs:
                nv = {}
                for idx, c in v.items():
                    for tidx, sc in D_step[idx].items():
                        val = (nv.get(tidx, 0) + c * sc) % p
                        if val == 0:
                            nv.pop(tidx, None)
                        else:
                            nv[tidx] = val
                new_vecs.append(nv)
            next_curr[d] = new_vecs
            rk = rank_sparse_mod_p(new_vecs, p)
            total_rank_k += rk
            if k == 1:
                rank_D1_by_deg[d] = rk

        ranks.append(total_rank_k)
        curr = next_curr
        if total_rank_k == 0:
            break

    # Extract Jordan block partition from ranks[0..k]
    # delta[j] = number of blocks of size >= j = ranks[j-1] - ranks[j]
    max_k = len(ranks) - 1
    deltas = [0] * (max_k + 2)
    for j in range(1, max_k + 1):
        deltas[j] = ranks[j - 1] - ranks[j]
    block_counts = {}
    for j in range(1, max_k + 1):
        cnt = deltas[j] - deltas[j + 1]
        if cnt > 0:
            block_counts[j] = cnt

    # Sanity check: sum(j * cnt) == total_dim
    assert sum(j * c for j, c in block_counts.items()) == total_dim

    # Graded Hilbert series of coker(D_r) in Lambda^r grading
    coker_shifted = []
    for d in range(min_deg, max_deg + 1):
        dim_d = len(by_deg[d])
        im_d = rank_D1_by_deg.get(d - 1, 0)
        coker_hilbert[d] = dim_d - im_d
        coker_shifted.append(dim_d - im_d)

    # Trim trailing zeros of coker_shifted (which is H^*(Gr(r,m); F_p)/(h) Hilbert series)
    while coker_shifted and coker_shifted[-1] == 0:
        coker_shifted.pop()

    return {
        "dim": total_dim,
        "ranks": ranks,
        "nilpotency_index": max_k,
        "jordan_blocks": block_counts,  # dict size -> multiplicity
        "coker_gr_hilbert": coker_shifted,  # coeff of q^d for H^*(Gr)/(h)
    }


# =============================================================================
# 4. Cyclic group action (g - 1) on Lambda^r(F_p[C_m]) for comparison
# =============================================================================

def cyclic_group_orbit_jordan(m, r, p):
    """
    Compute the exact Jordan block partition of (g - 1) on Lambda^r(F_p[C_m])
    when m = p^a.
    On the cyclic basis beta_J = det(z_a^{j_b}) for r-subsets J of Z/mZ:
      g * beta_J = (-1)^{r-1} beta_{J+1} (if m-1 in J, else +beta_{J+1}).
    For an orbit O of size d | m:
      Let s = m / d (so s | r, since J is a union of s-element cosets of <d>).
      In d steps, how many elements wrap around from m-1 to 0?
      Exactly r / s elements!
      So g^d * beta_J = ((-1)^{r-1})^{r/s} beta_J = (-1)^{(r-1)(r/s)} beta_J.
      Wait: when p = 2, -1 == +1 in F_2, so g^d = +1 ALWAYS!
      When p is odd, m = p^a is odd, so d and s = m/d are ODD!
      Then r/s has the same parity as r, so (r-1)(r/s) is ALWAYS EVEN, hence +1!
      Therefore on EVERY orbit O of size d | p^a, g^d = +1 identically in F_p,
      so (g - 1)^d = g^d - 1 = 0 (since d is a power of p!) and each orbit of
      size d contributes ONE Jordan block of size d!
    Let's also double check by explicit matrix computation on small cases!
    """
    visited = set()
    orbit_sizes = Counter()
    for tup in combinations(range(m), r):
        if tup in visited:
            continue
        cur = tup
        sz = 0
        while cur not in visited:
            visited.add(cur)
            sz += 1
            cur = tuple(sorted((x + 1) % m for x in cur))
        orbit_sizes[sz] += 1
    return dict(orbit_sizes)


def cyclic_group_matrix_jordan(m, r, p):
    """
    Direct matrix computation of Jordan partition of (g - 1) on Lambda^r(F_p[C_m])
    without assuming the orbit formula, to independently verify it.
    """
    basis = list(combinations(range(m), r))
    idx = {t: i for i, t in enumerate(basis)}
    n = len(basis)
    # Build matrix M = g - I
    # g(z^{j_1} ^ ... ^ z^{j_r}) = z^{j_1+1} ^ ... ^ z^{j_r+1}
    # If j_r == m-1, moving 0 from end to front gives sign (-1)^{r-1}.
    sign_wrap = (-1) ** (r - 1) % p
    M = []
    for i, tup in enumerate(basis):
        row = {i: (-1) % p}
        if tup[-1] == m - 1:
            ntup = (0,) + tuple(x + 1 for x in tup[:-1])
            coeff = sign_wrap
        else:
            ntup = tuple(x + 1 for x in tup)
            coeff = 1
        j = idx[ntup]
        val = (row.get(j, 0) + coeff) % p
        if val == 0:
            row.pop(j, None)
        else:
            row[j] = val
        M.append(row)

    # Powers of M
    ranks = [n]
    cur = [{i: 1} for i in range(n)]
    while True:
        nxt = []
        for v in cur:
            nv = {}
            for a, ca in v.items():
                for b, cb in M[a].items():
                    val = (nv.get(b, 0) + ca * cb) % p
                    if val == 0:
                        nv.pop(b, None)
                    else:
                        nv[b] = val
            nxt.append(nv)
        rk = rank_sparse_mod_p(nxt, p)
        ranks.append(rk)
        cur = nxt
        if rk == 0:
            break

    max_k = len(ranks) - 1
    deltas = [0] * (max_k + 2)
    for j in range(1, max_k + 1):
        deltas[j] = ranks[j - 1] - ranks[j]
    blocks = {}
    for j in range(1, max_k + 1):
        cnt = deltas[j] - deltas[j + 1]
        if cnt > 0:
            blocks[j] = cnt
    return blocks


# =============================================================================
# 5. Direct verification of the ring automorphism Phi on R = F_p[u_1..u_r]/(u_i^m)
# =============================================================================

def verify_automorphism_phi(p, m, r):
    """
    Directly construct the ring R = F_p[u_1,...,u_r]/(u_1^m,...,u_r^m) of dim m^r,
    build the ring homomorphism Phi(u_i) = u_i + r^{-1}(e_2 + ... + e_r), and verify:
      (a) Phi(u_i)^m == 0 in R (well-definedness)
      (b) Phi is invertible on R (automorphism)
      (c) Phi(e_1) == prod_i (1 + u_i) - 1
      (d) Phi maps im(alpha) into im(alpha), where im(alpha) = span{det(u_a^{i_b})},
          including explicitly for characteristic p = 2!
      (e) Phi(e_1 * f) == (prod(1+u_i) - 1) * Phi(f) for every basis element f of im(alpha).
    """
    assert gcd(p, r) == 1
    r_inv = pow(r % p, p - 2, p)
    dim_R = m ** r

    # Monomial index: tuple (a_1,...,a_r) in {0..m-1}^r <-> integer base m
    def to_idx(exp):
        v = 0
        for a in exp:
            v = v * m + a
        return v

    def mul_R(f, g):
        """Multiply two sparse polynomials in R (dicts exp_tuple -> coeff mod p)."""
        res = {}
        for e1, c1 in f.items():
            for e2, c2 in g.items():
                ok = True
                ne = []
                for x, y in zip(e1, e2):
                    s = x + y
                    if s >= m:
                        ok = False
                        break
                    ne.append(s)
                if ok:
                    nt = tuple(ne)
                    v = (res.get(nt, 0) + c1 * c2) % p
                    if v == 0:
                        res.pop(nt, None)
                    else:
                        res[nt] = v
        return res

    def add_R(f, g, scale=1):
        res = dict(f)
        for e, c in g.items():
            v = (res.get(e, 0) + scale * c) % p
            if v == 0:
                res.pop(e, None)
            else:
                res[e] = v
        return res

    def pow_R(f, k):
        res = {(0,) * r: 1}
        base = f
        while k > 0:
            if k & 1:
                res = mul_R(res, base)
            base = mul_R(base, base)
            k >>= 1
        return res

    # Elementary symmetric polynomials e_1, ..., e_r in R
    elem_sym = {}
    for k in range(1, r + 1):
        ek = {}
        for sub in combinations(range(r), k):
            exp = tuple(1 if i in sub else 0 for i in range(r))
            ek[exp] = 1
        elem_sym[k] = ek

    # c = r^{-1}(e_2 + ... + e_r)
    c_poly = {}
    for k in range(2, r + 1):
        c_poly = add_R(c_poly, elem_sym[k], r_inv)

    # phi_u[i] = u_i + c_poly
    phi_u = []
    for i in range(r):
        ui = {tuple(1 if j == i else 0 for j in range(r)): 1}
        phi_u.append(add_R(ui, c_poly))

    # (a) Check phi_u[i]^m == 0 in R
    for i in range(r):
        pw = pow_R(phi_u[i], m)
        assert pw == {}, f"Phi(u_{i})^m != 0!"

    # Precompute powers phi_u[i]^k for 0 <= k < m
    phi_u_pows = [[{(0,) * r: 1}] for _ in range(r)]
    for i in range(r):
        for k in range(1, m):
            phi_u_pows[i].append(mul_R(phi_u_pows[i][-1], phi_u[i]))

    def apply_phi(f):
        res = {}
        for exp, coeff in f.items():
            term = {(0,) * r: coeff % p}
            for i, k in enumerate(exp):
                if k > 0:
                    term = mul_R(term, phi_u_pows[i][k])
            res = add_R(res, term)
        return res

    # (b) Check Phi is an automorphism on R (full rank m^r)
    phi_rows = []
    for exp in product(range(m), repeat=r):
        img = apply_phi({exp: 1})
        phi_rows.append({to_idx(e): c for e, c in img.items()})
    rk_phi = rank_sparse_mod_p(phi_rows, p)
    assert rk_phi == dim_R, f"Phi not invertible: rank {rk_phi} != {dim_R}"

    # (c) Check Phi(e_1) == prod_i (1 + u_i) - 1
    prod_minus_1 = {}
    for k in range(1, r + 1):
        prod_minus_1 = add_R(prod_minus_1, elem_sym[k])
    assert apply_phi(elem_sym[1]) == prod_minus_1, "Phi(e_1) != prod(1+u_i)-1"

    # (d) Build basis of im(alpha) = {det(u_a^{i_b}) : 0 <= i_1 < ... < i_r < m}
    # Generate all permutations of range(r) with signs
    def perms_with_sign(seq):
        if len(seq) <= 1:
            yield (tuple(seq), 1)
            return
        for idx_p, x in enumerate(seq):
            rest = seq[:idx_p] + seq[idx_p + 1:]
            sgn = -1 if (idx_p % 2 == 1) else 1
            for p_rest, s_rest in perms_with_sign(rest):
                yield ((x,) + p_rest, sgn * s_rest)

    all_perms = list(perms_with_sign(list(range(r))))

    alt_basis = {}
    for tup in combinations(range(m), r):
        poly = {}
        for perm, sgn in all_perms:
            exp = tuple(tup[perm[a]] for a in range(r))
            c = sgn % p
            if c != 0:
                poly[exp] = (poly.get(exp, 0) + c) % p
                if poly[exp] == 0:
                    del poly[exp]
        alt_basis[tup] = poly

    # Verify every Phi(alt_basis[tup]) lies in im(alpha)!
    # A polynomial f in R lies in im(alpha) iff:
    #   1. Every monomial in f has ALL DISTINCT exponents (no repeated exponent!)
    #   2. For every distinct tuple tup = (i_1 < ... < i_r) and perm, coeff(perm(tup)) == sgn(perm) * coeff(tup) mod p.
    for tup, f in alt_basis.items():
        pf = apply_phi(f)
        # Check membership in im(alpha)
        for exp, coeff in pf.items():
            assert len(set(exp)) == r, (
                f"Repeated exponent {exp} in Phi(det({tup})) for p={p}, m={m}, r={r}!"
            )
            sorted_exp = tuple(sorted(exp))
            # Find sign of permutation sorting exp -> sorted_exp
            inv_cnt = sum(
                1 for a in range(r) for b in range(a + 1, r) if exp[a] > exp[b]
            )
            sgn = (-1) ** inv_cnt % p
            base_coeff = pf.get(sorted_exp, 0)
            assert coeff == (sgn * base_coeff) % p, (
                f"Sign mismatch in Phi(det({tup})) at {exp}!"
            )
        # (e) Check intertwining: Phi(e_1 * f) == (prod(1+u_i) - 1) * Phi(f)
        lhs = apply_phi(mul_R(elem_sym[1], f))
        rhs = mul_R(prod_minus_1, pf)
        assert lhs == rhs, f"Intertwining failed at {tup}!"

    return True


# =============================================================================
# 6. Helper formatting and test suites
# =============================================================================

def fmt_partition(block_counts):
    """Format dict {size: mult} as standard partition notation e.g. '8^7' or '4^1, 2^1'."""
    parts = sorted(block_counts.items(), reverse=True)
    return ", ".join(f"{sz}^{cnt}" for sz, cnt in parts)


def fmt_poly(coeffs):
    if not coeffs:
        return "0"
    terms = []
    for d, c in enumerate(coeffs):
        if c == 0:
            continue
        if d == 0:
            terms.append(f"{c}")
        elif d == 1:
            terms.append("q" if c == 1 else f"{c}q")
        else:
            terms.append(f"q^{d}" if c == 1 else f"{c}q^{d}")
    return " + ".join(terms) if terms else "0"


def main():
    t0 = time.time()
    print("=" * 84)
    print("VERIFICATION OF JORDAN-JACOBSTHAL METHOD FOR Lambda^r(F_p[u]/(u^m)) & Gr(r, m)")
    print("=" * 84)

    # -------------------------------------------------------------------------
    # SUITE 1: Direct Pieri isomorphism check
    # -------------------------------------------------------------------------
    print("\n[SUITE 1] Direct Pieri Rule Isomorphism Check: H^*(Gr(r,m)) ~= Lambda^r(F_p[u]/(u^m))")
    pieri_cases = [
        (4, 1), (4, 2), (4, 3),
        (5, 2), (5, 3),
        (7, 2), (7, 3), (7, 4),
        (8, 2), (8, 3), (8, 4), (8, 5), (8, 7),
        (9, 2), (9, 3), (9, 4),
    ]
    for m, r in pieri_cases:
        ok = verify_pieri_isomorphism(m, r)
        assert ok
    print(f"  PASS: All {len(pieri_cases)} Pieri isomorphism checks succeeded (exact basis, degree shift C(r,2), and operator match).")

    # -------------------------------------------------------------------------
    # SUITE 2: Direct ring automorphism Phi check (including p = 2!)
    # -------------------------------------------------------------------------
    print("\n[SUITE 2] Direct Ring Automorphism Phi(u_i) = u_i + r^{-1}(e_2+...+e_r) Check")
    phi_cases = [
        (2, 4, 3),   # char 2, dim R = 64
        (2, 8, 3),   # char 2, dim R = 512
        (3, 3, 2),   # char 3, dim R = 9
        (3, 9, 2),   # char 3, dim R = 81
        (5, 5, 2),   # char 5, dim R = 25
        (5, 5, 3),   # char 5, dim R = 125
        (5, 5, 4),   # char 5, dim R = 625
        (7, 7, 2),   # char 7, dim R = 49
        (7, 7, 3),   # char 7, dim R = 343
    ]
    for p, m, r in phi_cases:
        ok = verify_automorphism_phi(p, m, r)
        assert ok
        print(f"  PASS: p={p}, m={m}, r={r} (dim R = {m**r}, dim Lambda^r = {comb(m, r)}): "
              f"Phi well-defined, invertible, preserves im(alpha), intertwines e_1 <-> prod(1+u_i)-1")

    # -------------------------------------------------------------------------
    # SUITE 3: Prime-power m = p^a, p not| r (Claim A & Claim B positive cases)
    # -------------------------------------------------------------------------
    print("\n[SUITE 3] Prime-Power Cases m = p^a with p not| r (Free F_p[D_r]/(D_r^m)-module)")
    print(f"  {'p':>2} {'m':>3} {'r':>2} {'dim':>6} {'m|dim':>6} {'D_r^m=0':>8} "
          f"{'Jordan(D_r)':>16} {'coker == q-Cat':>15} {'deg(q-Cat)':>10}")
    print("  " + "-" * 78)

    free_cases = [
        # p = 2
        (2, 2, 1),
        (2, 4, 1), (2, 4, 3),
        (2, 8, 1), (2, 8, 3), (2, 8, 5), (2, 8, 7),
        (2, 16, 1), (2, 16, 3), (2, 16, 5), (2, 16, 11), (2, 16, 13), (2, 16, 15),
        # p = 3
        (3, 3, 1), (3, 3, 2),
        (3, 9, 1), (3, 9, 2), (3, 9, 4), (3, 9, 5), (3, 9, 7), (3, 9, 8),
        # p = 5
        (5, 5, 1), (5, 5, 2), (5, 5, 3), (5, 5, 4),
        (5, 25, 2), (5, 25, 3),
        # p = 7
        (7, 7, 1), (7, 7, 2), (7, 7, 3), (7, 7, 4), (7, 7, 5), (7, 7, 6),
    ]

    for p, m, r in free_cases:
        res = analyze_Dr(m, r, p)
        dim = res["dim"]
        expected_blocks = {m: dim // m}
        assert dim % m == 0
        assert res["nilpotency_index"] == m, f"Expected nilpotency {m}, got {res['nilpotency_index']}"
        assert res["jordan_blocks"] == expected_blocks, (
            f"FAILED for p={p}, m={m}, r={r}: got {res['jordan_blocks']}, expected {expected_blocks}"
        )
        # Check exact rank formula: rank(D_r^k) = (m - k) * (dim // m) for 0 <= k <= m
        expected_ranks = [(m - k) * (dim // m) for k in range(m + 1)]
        assert res["ranks"] == expected_ranks, f"Rank mismatch: {res['ranks']} vs {expected_ranks}"

        # Check graded Hilbert series == rational q-Catalan [m choose r]_q / [m]_q
        qcat = rational_q_catalan(m, r)
        assert qcat is not None
        assert res["coker_gr_hilbert"] == qcat, (
            f"Hilbert series mismatch for p={p}, m={m}, r={r}: "
            f"{res['coker_gr_hilbert']} vs {qcat}"
        )
        # Check non-negativity of q-Catalan coefficients
        assert all(c >= 0 for c in qcat)
        # Verify cyclic group Jordan type agrees
        cyc = cyclic_group_orbit_jordan(m, r, p)
        assert cyc == expected_blocks

        print(f"  {p:>2} {m:>3} {r:>2} {dim:>6} {'YES':>6} {'YES':>8} "
              f"{fmt_partition(res['jordan_blocks']):>16} {'EXACT':>15} {len(qcat)-1:>10}")

    print(f"  PASS: All {len(free_cases)} free cases (m = p^a, p not| r) verified with 0 discrepancies!")

    # Sample rational q-Catalan polynomials to display
    print("\n  Selected rational q-Catalan Hilbert series H^*(Gr(r, m); F_p)/(h) = [m choose r]_q / [m]_q:")
    for (p, m, r) in [(2, 8, 3), (2, 8, 5), (3, 9, 2), (3, 9, 4), (5, 5, 2), (7, 7, 3)]:
        qcat = rational_q_catalan(m, r)
        print(f"    (p={p}, m={m}, r={r}): {fmt_poly(qcat)}  [sum = {sum(qcat)}]")

    # -------------------------------------------------------------------------
    # SUITE 4: Prime-power m = p^a, p | r (Non-free cases: D_r vs cyclic g-1!)
    # -------------------------------------------------------------------------
    print("\n[SUITE 4] Prime-Power Cases m = p^a with p | r (Non-Free: D_r vs Cyclic Group g-1)")
    print(f"  {'p':>2} {'m':>3} {'r':>2} {'dim':>6} {'D_r^m=0':>8} {'nilp':>5} "
          f"{'Jordan(D_r)':>28} {'Jordan(g-1 on C_m)':>24} {'Same?':>6}")
    print("  " + "-" * 94)

    div_cases = [
        (2, 4, 2),
        (2, 8, 2), (2, 8, 4), (2, 8, 6),
        (2, 16, 2), (2, 16, 4), (2, 16, 6), (2, 16, 8), (2, 16, 10), (2, 16, 12), (2, 16, 14),
        (2, 32, 2),
        (3, 9, 3), (3, 9, 6),
        (3, 27, 3),
    ]

    for p, m, r in div_cases:
        res = analyze_Dr(m, r, p)
        dim = res["dim"]
        # Verify D_r^m == 0 ALWAYS holds for m = p^a!
        assert res["nilpotency_index"] <= m, f"D_r^m != 0 for p={p}, m={m}, r={r}!"
        # Verify [m]_q does NOT divide [m choose r]_q
        assert rational_q_catalan(m, r) is None
        assert dim % m != 0
        # Verify our exact p | r Jordan partition formula!
        k_sub, b_sub = m // p, r // p
        nonfree_cnt = comb(k_sub, b_sub)
        if p == 2 and (b_sub % 2 == 1):
            nf_size = m - 1
        else:
            nf_size = 1
        free_cnt = (dim - nf_size * nonfree_cnt) // m
        assert dim == free_cnt * m + nonfree_cnt * nf_size
        expected_div_blocks = {nf_size: nonfree_cnt}
        if free_cnt > 0:
            expected_div_blocks[m] = free_cnt
        assert res["jordan_blocks"] == expected_div_blocks, (
            f"p|r formula mismatch for ({p},{m},{r}): got {res['jordan_blocks']}, expected {expected_div_blocks}"
        )
        # Cyclic group action Jordan partition
        cyc = cyclic_group_orbit_jordan(m, r, p)
        if dim <= 120:
            # Double-check orbit formula with direct matrix rank!
            cyc_mat = cyclic_group_matrix_jordan(m, r, p)
            assert cyc == cyc_mat, f"Orbit formula mismatch: {cyc} vs {cyc_mat}"

        same = (res["jordan_blocks"] == cyc)
        assert not same, f"Unexpectedly identical Jordan types for p|r case ({p},{m},{r})"
        print(f"  {p:>2} {m:>3} {r:>2} {dim:>6} {'YES':>8} {res['nilpotency_index']:>5} "
              f"{fmt_partition(res['jordan_blocks']):>28} {fmt_partition(cyc):>24} {('YES' if same else 'NO'):>6}")

    print(f"  PASS: All {len(div_cases)} p|r cases verified: D_r^m = 0 always, D_r != (g-1) in every case,")
    print(f"        and every case matches the two-block-size decomposition (m, 1) or (m, m-1)!")

    # -------------------------------------------------------------------------
    # SUITE 5: Check D_r on non-prime-power m (necessity of m = p^a)
    # -------------------------------------------------------------------------
    print("\n[SUITE 5] Non-Prime-Power m Counterexamples (Showing m = p^a is Essential)")
    print(f"  {'p':>2} {'m':>3} {'r':>2} {'gcd(m,r)':>8} {'dim':>5} {'nilp(D_r)':>9} "
          f"{'D_r^m=0?':>8} {'Jordan(D_r)':>28}")
    print("  " + "-" * 74)

    non_pp_cases = [
        (2, 6, 1), (2, 6, 3), (2, 6, 5),
        (3, 6, 1), (3, 6, 2), (3, 6, 4), (3, 6, 5),
        (5, 6, 2), (5, 6, 3),
        (2, 10, 3), (3, 10, 2), (3, 10, 3),
    ]
    for p, m, r in non_pp_cases:
        res = analyze_Dr(m, r, p)
        print(f"  {p:>2} {m:>3} {r:>2} {gcd(m, r):>8} {res['dim']:>5} {res['nilpotency_index']:>9} "
              f"{('YES' if res['nilpotency_index'] <= m else 'NO'):>8} {fmt_partition(res['jordan_blocks']):>28}")

    # -------------------------------------------------------------------------
    # SUITE 6: Exact graded Hilbert series of H^*(Gr(r, m); F_p)/(h) for p | r
    # -------------------------------------------------------------------------
    print("\n[SUITE 6] Exact Closed-Form Graded Hilbert Series of H^*(Gr(r, m); F_p)/(h) for p | r")
    def poly_sub(a, b):
        n = max(len(a), len(b))
        res = [(a[i] if i < len(a) else 0) - (b[i] if i < len(b) else 0) for i in range(n)]
        while res and res[-1] == 0:
            res.pop()
        return res

    def poly_add(a, b):
        n = max(len(a), len(b))
        res = [(a[i] if i < len(a) else 0) + (b[i] if i < len(b) else 0) for i in range(n)]
        while res and res[-1] == 0:
            res.pop()
        return res

    def q_subst(poly, p_pow):
        res = []
        for c in poly:
            res.append(c)
            res.extend([0] * (p_pow - 1))
        while res and res[-1] == 0:
            res.pop()
        return res

    for (p, m, r) in [
        (2, 4, 2), (2, 8, 2), (2, 8, 4), (2, 8, 6),
        (2, 16, 2), (2, 16, 4), (2, 16, 6), (2, 16, 8),
        (3, 9, 3), (3, 9, 6), (3, 27, 3),
    ]:
        res = analyze_Dr(m, r, p)
        k_sub, b_sub = m // p, r // p
        qb_m_r = q_binomial(m, r)
        sub_qp = q_subst(q_binomial(k_sub, b_sub), p)
        if p == 2 and b_sub % 2 == 1:
            nf_size = m - 1
            nf_shift = (b_sub - 1) * (k_sub - b_sub - 1)
        else:
            nf_size = 1
            nf_shift = (p * (p - 1) // 2) * b_sub * (k_sub - b_sub)
        nf_start = [0] * nf_shift + sub_qp
        nf_total = poly_mul([1] * nf_size, nf_start)
        free_start, rem = poly_divmod_exact(poly_sub(qb_m_r, nf_total), [1] * m)
        assert rem == [], f"[m]_q divisibility failed for ({p},{m},{r})"
        assert all(c >= 0 for c in free_start), f"Negative free-block coeff for ({p},{m},{r})"
        expected_coker = poly_add(free_start, nf_start)
        assert res["coker_gr_hilbert"] == expected_coker, (
            f"Coker Hilbert mismatch for ({p},{m},{r})"
        )
        print(f"  PASS: (p={p}, m={m:>2}, r={r:>2}): coker dim={sum(expected_coker):>4} "
              f"(free={sum(free_start):>3} of size {m:>2}, exc={sum(nf_start):>2} of size {nf_size:>2}), "
              f"free-start poly in Z>=0[q] EXACT")

    # -------------------------------------------------------------------------
    # SUITE 7: Graded Jordan block start-degree check for p | r cases (incl. (2,16,6) & (3,27,3))
    # -------------------------------------------------------------------------
    print("\n[SUITE 7] Graded Exceptional Block Start-Degree Series for p | r Cases")
    for (p, m, r) in [
        (2, 4, 2), (2, 8, 2), (2, 8, 4), (2, 16, 4), (2, 16, 6), (2, 16, 8),
        (3, 9, 3), (3, 9, 6), (3, 27, 3),
    ]:
        by_deg, idx_by_deg, D_maps, min_deg, max_deg = build_graded_exterior(m, r)
        r_dk = {}
        for d in range(min_deg - 2, max_deg + 3):
            r_dk[(d, 0)] = len(by_deg[d]) if min_deg <= d <= max_deg else 0
        curr = {d: [{i: 1} for i in range(len(by_deg[d]))] for d in range(min_deg, max_deg + 1)}
        for k_pow in range(1, m + 2):
            nxt = {}
            for d in range(min_deg, max_deg - k_pow + 1):
                D_step = D_maps[d + k_pow - 1]
                new_vecs = []
                for v in curr[d]:
                    nv = {}
                    for idx_v, c in v.items():
                        for tidx, sc in D_step[idx_v].items():
                            val = (nv.get(tidx, 0) + c * sc) % p
                            if val == 0:
                                nv.pop(tidx, None)
                            else:
                                nv[tidx] = val
                    new_vecs.append(nv)
                nxt[d] = new_vecs
                r_dk[(d, k_pow)] = rank_sparse_mod_p(new_vecs, p)
            curr = nxt

        shift_gr = r * (r - 1) // 2
        k_sub, b_sub = m // p, r // p
        nf_size = (m - 1) if (p == 2 and b_sub % 2 == 1) else 1
        expected_min_deg = (
            (b_sub - 1) * (k_sub - b_sub - 1)
            if (p == 2 and b_sub % 2 == 1)
            else (p * (p - 1) // 2) * b_sub * (k_sub - b_sub)
        )
        # Verify NO unexpected intermediate block sizes appear in ANY degree!
        for L in range(1, m + 1):
            degs_L = []
            for d in range(min_deg, max_deg + 1):
                cnt = (
                    r_dk.get((d, L - 1), 0)
                    - r_dk.get((d - 1, L), 0)
                    - r_dk.get((d, L), 0)
                    + r_dk.get((d - 1, L + 1), 0)
                )
                assert cnt >= 0, f"Negative block count at L={L}, d={d}"
                if cnt > 0:
                    degs_L.extend([d - shift_gr] * cnt)
            if L not in (m, nf_size):
                assert not degs_L, f"Unexpected block size {L} for ({p},{m},{r})"
            if L == nf_size:
                degs = degs_L

        assert degs and min(degs) == expected_min_deg
        poly = [0] * (max(degs) - expected_min_deg + 1)
        for x in degs:
            poly[x - expected_min_deg] += 1
        qb_sub = q_binomial(k_sub, b_sub)
        qb_qp = q_subst(qb_sub, p)
        assert poly == qb_qp, f"Graded start-degree mismatch for ({p},{m},{r})"
        print(f"  PASS: (p={p}, m={m:>2}, r={r:>2}) exc size L={nf_size:>2} (count {len(degs):>2}): "
              f"start-deg series = q^{expected_min_deg} * [{k_sub} choose {b_sub}]_{'{q^' + str(p) + '}'}")

    elapsed = time.time() - t0
    print("\n" + "=" * 84)
    print(f"ALL VERIFICATION SUITES PASSED in {elapsed:.2f}s.")
    print("=" * 84)


if __name__ == "__main__":
    main()
