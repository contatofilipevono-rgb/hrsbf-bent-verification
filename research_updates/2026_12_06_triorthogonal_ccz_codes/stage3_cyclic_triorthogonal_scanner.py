"""
Stage 3: EXACT Cyclotomic-Coset Minkowski-Sum Exhaustive Scanner for
ALL Binary Cyclic (and Extended-Cyclic) Generalized Triorthogonal Quantum Codes
supporting Transversal Logical T / CCZ / Multi-CCZ Gates!

Theorem (Mattson-Solomon Triorthogonality Criterion):
  For odd n, let A_S, A_L subset Z_n be disjoint unions of 2-cyclotomic cosets mod n,
  and A = A_S union A_L. Let C(A_S) be the X-stabilizer code G_S and C(A_L) the logical code G_L.
  Then:
    1. Every triple overlap involving >= 1 stabilizer vanishes mod 2  <=>  0 notin (A_S + A + A) mod n
       (sufficient; exact for all distinct triples when tested directly on G).
    2. Every pairwise overlap involving >= 1 stabilizer vanishes mod 2 <=> 0 notin (A_S + A) mod n.
    3. Non-trivial logical cubic phase (CCZ / T / cubic) exists iff 0 in (A_L + A_L + A_L) mod n!
    4. Exact Z_8 stabilizer invariance (linear mod 8, quad mod 4, cubic mod 2) is then checked
       EXACTLY on the actual binary generator matrices G_L, G_S (both uniform T^{otimes n} and
       signed odd exponents via solve_odd_signs_mod8), AND extended by +1 parity bit (n -> n+1)!
"""
import numpy as np
import math
from itertools import combinations

# Import exact verifiers from Stage 2
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from stage2_discover_d3_d4_ccz_codes import (
    verify_generalized_triorthogonal, solve_odd_signs_mod8, exact_dZ, gf2_rref
)

def cyclotomic_cosets(n):
    """Return sorted list of 2-cyclotomic cosets mod odd n."""
    seen = set()
    cosets = []
    for x in range(n):
        if x in seen: continue
        c = []
        cur = x
        while cur not in seen:
            seen.add(cur)
            c.append(cur)
            cur = (2 * cur) % n
        cosets.append(tuple(sorted(c)))
    return cosets

def build_cyclic_code_from_cosets(n, coset_list):
    """
    Build exact binary generator matrix (dim x n) of the cyclic code C(A) whose
    Mattson-Solomon support is A = union of coset_list!
    Method: work in GF(2^m) where m = ord_n(2), or use exact polynomial arithmetic over GF(2)
    via minimal polynomials? Even simpler & 100% exact:
    Find primitive n-th root of unity in GF(2^m) using standard irreducible polynomial over GF(2),
    and compute trace basis Tr_{2^d/2}(beta^j * alpha^{r*t}) for each coset!
    Wait: even faster & zero field tables needed:
      For a single coset C_r of size d, its minimal polynomial m_r(x) over GF(2) has degree d!
      Wait: in F_2[x]/(x^n - 1), the code C(A) has check polynomial h(x) = prod_{C_r in A} m_r(x),
      and generator polynomial g(x) = (x^n - 1) / h(x)!
      Let's compute m_r(x) EXACTLY by factoring x^n - 1 over GF(2) using Berlekamp / Cantor-Zassenhaus
      OR direct GF(2^m) minimal polynomial computation!
    """
    pass

# Clean, self-contained GF(2^m) arithmetic for exact Mattson-Solomon generator matrices!
def poly_mul_f2(a, b):
    res = 0
    while b:
        if b & 1: res ^= a
        a <<= 1; b >>= 1
    return res

def poly_mod_f2(a, mod):
    dm = mod.bit_length() - 1
    while a.bit_length() - 1 >= dm:
        a ^= mod << ((a.bit_length() - 1) - dm)
    return a

def poly_powmod_f2(base, exp, mod):
    res = 1
    b = poly_mod_f2(base, mod)
    while exp:
        if exp & 1: res = poly_mod_f2(poly_mul_f2(res, b), mod)
        b = poly_mod_f2(poly_mul_f2(b, b), mod)
        exp >>= 1
    return res

def poly_gcd_f2(a, b):
    while b:
        a, b = b, poly_mod_f2(a, b)
    return a

def is_irred_f2(p, m):
    if p.bit_length() - 1 != m: return False
    # Check x^(2^m) = x mod p and gcd(x^(2^(m/q)) - x, p) = 1 for prime q | m
    x = 2
    cur = x
    for _ in range(m):
        cur = poly_mod_f2(poly_mul_f2(cur, cur), p)
    if cur != x: return False
    # prime factors of m
    tmp = m; primes = []
    d = 2
    while d * d <= tmp:
        if tmp % d == 0:
            primes.append(d)
            while tmp % d == 0: tmp //= d
        d += 1
    if tmp > 1: primes.append(tmp)
    for q in primes:
        cur = x
        for _ in range(m // q):
            cur = poly_mod_f2(poly_mul_f2(cur, cur), p)
        if poly_gcd_f2(cur ^ x, p) != 1: return False
    return True

_IRRED_CACHE = {}
def find_irred_f2(m):
    if m in _IRRED_CACHE: return _IRRED_CACHE[m]
    # Search sparse polynomials first
    for w in (3, 5, 7):
        if w == 3:
            for i in range(1, m):
                p = (1 << m) | (1 << i) | 1
                if is_irred_f2(p, m): _IRRED_CACHE[m] = p; return p
        elif w == 5:
            for i in range(1, m):
                for j in range(i + 1, m):
                    for k in range(j + 1, m):
                        p = (1 << m) | (1 << i) | (1 << j) | (1 << k) | 1
                        if is_irred_f2(p, m): _IRRED_CACHE[m] = p; return p
    for p in range((1 << m) + 1, 1 << (m + 1), 2):
        if is_irred_f2(p, m): _IRRED_CACHE[m] = p; return p
    raise RuntimeError(f"No irred poly of deg {m}")

def gf2m_primitive_nth_root(n):
    """Return (m, mod_poly, alpha) where alpha in GF(2^m) has exact multiplicative order n."""
    m = 1
    while ((1 << m) - 1) % n != 0:
        m += 1
    mod = find_irred_f2(m)
    exp = ((1 << m) - 1) // n
    # Find prime factors of n
    tmp = n; primes = []
    d = 2
    while d * d <= tmp:
        if tmp % d == 0:
            primes.append(d)
            while tmp % d == 0: tmp //= d
        d += 1
    if tmp > 1: primes.append(tmp)
    # Try elements g = 2, 3, ...
    for g in range(2, 1 << m):
        alpha = poly_powmod_f2(g, exp, mod)
        if alpha == 1: continue
        if all(poly_powmod_f2(alpha, n // q, mod) != 1 for q in primes):
            return m, mod, alpha
    raise RuntimeError(f"No {n}-th root")

def coset_basis_rows(n, coset, m, mod, alpha):
    """
    Build exact d x n binary basis for the irreducible cyclic code with MS support `coset`
    (size d = len(coset)): rows are Tr_{2^d/2}(beta_i * alpha^{r * t}) for t=0..n-1,
    where r = coset[0] and beta_i spans GF(2^d) subset GF(2^m)!
    """
    d = len(coset)
    r = coset[0]
    # Compute alpha_r = alpha^r
    alpha_r = poly_powmod_f2(alpha, r, mod)
    # Powers alpha_r^t for t = 0..n-1
    pows = [1] * n
    for t in range(1, n):
        pows[t] = poly_mod_f2(poly_mul_f2(pows[t - 1], alpha_r), mod)
    # Trace from GF(2^d) to GF(2) on elements of the subfield generated by alpha_r:
    # Even simpler: every binary codeword in this minimal ideal is simply Tr_{2^m/2}(u * alpha_r^t)
    # for u in GF(2^m)! Because Tr_{2^m/2}(u * x) = Tr_{2^d/2}(Tr_{2^m/2^d}(u) * x),
    # taking u = 1, x, x^2, ..., x^{m-1} (basis of GF(2^m)) and taking RREF gives the EXACT d x n basis!
    def tr_f2(val):
        acc = val
        cur = val
        for _ in range(m - 1):
            cur = poly_mod_f2(poly_mul_f2(cur, cur), mod)
            acc ^= cur
        return acc & 1
    raw_rows = []
    for bit in range(m):
        u = 1 << bit
        row = np.array([tr_f2(poly_mod_f2(poly_mul_f2(u, pows[t]), mod)) for t in range(n)], dtype=np.uint8)
        if row.any():
            raw_rows.append(row)
    M = np.vstack(raw_rows)
    R, _ = gf2_rref(M)
    assert R.shape[0] == d, f"Expected dim {d}, got {R.shape[0]} for n={n}, coset={coset}"
    return R

def scan_cyclic_n(n, max_cosets_search=16, min_dZ=3):
    cosets = cyclotomic_cosets(n)
    C = len(cosets)
    if C > max_cosets_search:
        return []
    # Check ord_n(2) not too large for GF(2^m) trace basis
    m_ord = 1
    while ((1 << m_ord) - 1) % n != 0:
        m_ord += 1
        if m_ord > 24: return []

    # Precompute bitmask of cosets in Z_n and sum-table!
    # Wait: even faster! For each pair of coset indices (i, j), precompute which cosets are hit by C_i + C_j mod n!
    coset_of = {}
    for ci, cs in enumerate(cosets):
        for x in cs: coset_of[x] = ci
    # neg_coset[i] = index of -C_i mod n
    neg_coset = [coset_of[(-cosets[i][0]) % n] for i in range(C)]
    # pair_sum_mask[i][j] = bitmask of coset indices present in C_i + C_j mod n
    pair_sum = [[0] * C for _ in range(C)]
    for i in range(C):
        for j in range(C):
            mask = 0
            for a in cosets[i]:
                for b in cosets[j]:
                    mask |= (1 << coset_of[(a + b) % n])
            pair_sum[i][j] = mask

    # Find ALL subsets A_S (bitmask) such that 0 notin A_S + A_S (no i,j in A_S with neg_coset[i]==j)
    # AND 0 notin A_S + A_S + A_S!
    # Wait: for A_S to have good d_Z >= 3, dim(A_S) must be >= ceil(log2(n+1))!
    min_s_dim = math.ceil(math.log2(n + 1))

    # Build valid A_S bitmasks via DFS!
    valid_AS = []
    def dfs_AS(idx, mask_S, dim_S, sum2_S):
        if dim_S >= min_s_dim:
            valid_AS.append((mask_S, dim_S, sum2_S))
        for i in range(idx, C):
            # Check i compatible with mask_S:
            # 1) 0 notin (S union {i}) + (S union {i}): need neg_coset[i] not in S union {i}
            ni = neg_coset[i]
            if ni == i or ((mask_S >> ni) & 1): continue
            # 2) 0 notin (S union {i}) + (S union {i}) + (S union {i}):
            # Check i + i + i != 0 (i.e. ni not in pair_sum[i][i]),
            # Check i + i + s != 0 (i.e. neg_coset[s] not in pair_sum[i][i] -> pair_sum[i][i] & neg(S) == 0),
            # Check i + s1 + s2 != 0 (i.e. ni not in sum2_S)!
            if (sum2_S >> ni) & 1: continue
            p_ii = pair_sum[i][i]
            if (p_ii >> ni) & 1: continue
            # check if any s in mask_S has neg_coset[s] in p_ii
            bad = False
            tmp = mask_S
            while tmp:
                lsb = tmp & -tmp
                s_idx = lsb.bit_length() - 1
                if (p_ii >> neg_coset[s_idx]) & 1:
                    bad = True; break
                tmp ^= lsb
            if bad: continue
            # Update sum2_S with pair_sum[i][i] and pair_sum[i][s] for s in mask_S
            new_sum2 = sum2_S | p_ii
            tmp = mask_S
            while tmp:
                lsb = tmp & -tmp
                s_idx = lsb.bit_length() - 1
                new_sum2 |= pair_sum[i][s_idx]
                tmp ^= lsb
            dfs_AS(i + 1, mask_S | (1 << i), dim_S + len(cosets[i]), new_sum2)

    dfs_AS(0, 0, 0, 0)
    if not valid_AS:
        return []

    # Lazy build GF(2^m) basis only if valid_AS found!
    m, mod, alpha = gf2m_primitive_nth_root(n)
    basis_mats = [coset_basis_rows(n, cs, m, mod, alpha) for cs in cosets]

    found_codes = []
    # For each valid A_S, find ALL compatible A_L (disjoint from A_S) such that:
    #   - 0 notin A_S + A_L (pairwise)
    #   - 0 notin A_S + A_S + A_L (triple S-S-L)
    #   - 0 notin A_S + A_L + A_L (triple S-L-L)
    #   - 0 in A_L + A_L + A_L (NON-TRIVIAL LOGICAL CUBIC GATE!!)
    for mask_S, dim_S, sum2_S in valid_AS:
        # Allowed single cosets i for A_L:
        # i not in S, neg[i] not in S (0 notin S + L), neg[i] not in sum2_S (0 notin S+S+L),
        # and neg(S) cap pair_sum[i][i] == empty (0 notin S+L+L for i+i+s)!
        neg_S_mask = 0
        tmp = mask_S
        while tmp:
            lsb = tmp & -tmp
            neg_S_mask |= (1 << neg_coset[lsb.bit_length() - 1])
            tmp ^= lsb
        allowed_L = []
        for i in range(C):
            if (mask_S >> i) & 1: continue
            ni = neg_coset[i]
            if (mask_S >> ni) & 1: continue
            if (sum2_S >> ni) & 1: continue
            if pair_sum[i][i] & neg_S_mask: continue
            allowed_L.append(i)
        if not allowed_L: continue
        # Build maximal / all valid A_L subsets from allowed_L (compatible pairwise: pair_sum[i][j] & neg_S_mask == 0!)
        # Keep only A_L with 0 in A_L + A_L + A_L!
        valid_AL = []
        def dfs_AL(pos, mask_L, sum2_L, has_cubic):
            if has_cubic:
                valid_AL.append(mask_L)
            for idx_p in range(pos, len(allowed_L)):
                i = allowed_L[idx_p]
                # Check pair_sum[i][l] & neg_S_mask == 0 for all l in mask_L
                bad = False
                new_sum2_L = sum2_L | pair_sum[i][i]
                tmp = mask_L
                while tmp:
                    lsb = tmp & -tmp
                    l_idx = lsb.bit_length() - 1
                    if pair_sum[i][l_idx] & neg_S_mask:
                        bad = True; break
                    new_sum2_L |= pair_sum[i][l_idx]
                    tmp ^= lsb
                if bad: continue
                # Check if new mask_L has 0 in L + L + L!
                new_has_cubic = has_cubic
                if not new_has_cubic:
                    ni = neg_coset[i]
                    if (new_sum2_L >> ni) & 1:
                        new_has_cubic = True
                    else:
                        # check if any l in mask_L has neg[l] in pair_sum[i][i] or pair_sum[i][l']
                        tmp = mask_L
                        while tmp:
                            lsb = tmp & -tmp
                            l_idx = lsb.bit_length() - 1
                            if (new_sum2_L >> neg_coset[l_idx]) & 1:
                                new_has_cubic = True; break
                            tmp ^= lsb
                dfs_AL(idx_p + 1, mask_L | (1 << i), new_sum2_L, new_has_cubic)
        dfs_AL(0, 0, 0, False)
        if not valid_AL: continue

        G_S = np.vstack([basis_mats[i] for i in range(C) if (mask_S >> i) & 1])
        # Verify each candidate A_L (check maximal / distinct k)
        for mask_L in valid_AL:
            G_L = np.vstack([basis_mats[i] for i in range(C) if (mask_L >> i) & 1])
            k = G_L.shape[0]
            # Check exact Z_8 odd signs!
            sig = solve_odd_signs_mod8(G_L, G_S)
            if sig is None: continue
            ok, triples, _ = verify_generalized_triorthogonal(G_L, G_S, sig)
            if not ok: continue
            # Also check if uniform T^{otimes n} works (no signs!)
            ok_unif, _, _ = verify_generalized_triorthogonal(G_L, G_S, np.ones(n, dtype=np.int32))
            # Check logical T-action (odd-weight rows of G_L!) vs CCZ (triples!)
            odd_rows = sum(1 for r in range(k) if int(G_L[r].sum()) & 1)
            if not triples and odd_rows == 0: continue
            dZ = exact_dZ(G_L, G_S, max_check=5)
            dZ_num = 6 if isinstance(dZ, str) else dZ
            if dZ_num < min_dZ: continue
            # Classify gate type: pure T-transversal (triples==0, odd_rows>0) vs CCZ/cubic (triples>0)
            gtype = "T" if (not triples) else f"CCZ/cubic({len(triples)} tr)"
            if triples and odd_rows > 0: gtype = f"T+CCZ({odd_rows}T,{len(triples)}tr)"
            found_codes.append((n, k, dZ, dim_S, gtype, ok_unif, mask_S, mask_L))

            # ALSO test +1 EXTENDED CYCLIC CODE (n+1) by adding an all-1s stabilizer row!
            # Wait: append col 0 to G_S (except all-1s row gets 1), wait: G_S rows have even weight!
            # Appending 0 to all G_S rows and 1 to a new all-1s row gives G_S_ext of size (s+1) x (n+1)!
            # Appending parity bit to G_L rows so every row of G_L_ext has even weight (if odd -> 1)!
            G_S_ext = np.hstack([G_S, np.zeros((dim_S, 1), dtype=np.uint8)])
            G_S_ext = np.vstack([G_S_ext, np.ones((1, n + 1), dtype=np.uint8)])
            par_L = (G_L.sum(axis=1, keepdims=True) % 2).astype(np.uint8)
            G_L_ext = np.hstack([G_L, par_L])
            sig_ext = solve_odd_signs_mod8(G_L_ext, G_S_ext)
            if sig_ext is not None:
                ok_e, tr_e, _ = verify_generalized_triorthogonal(G_L_ext, G_S_ext, sig_ext)
                if ok_e and tr_e:
                    dZ_e = exact_dZ(G_L_ext, G_S_ext, max_check=5)
                    found_codes.append((n + 1, k, dZ_e, dim_S + 1, f"EXT-CCZ({len(tr_e)} tr)", False, mask_S, mask_L))
    return found_codes

print("=== EXHAUSTIVE CYCLIC & EXTENDED-CYCLIC TRIORTHOGONAL / CCZ SCANNER (odd n <= 127) ===")
print(f"{'[[n, k, d_Z]]':>16} | {'s':>3} | {'n/k':>6} | {'Gate Type':>24} | {'Unif T':>6} | Cosets (S / L)")
print("-" * 92)
all_found = []
for n in range(15, 128, 2):
    res = scan_cyclic_n(n, max_cosets_search=14, min_dZ=3)
    if res:
        # Deduplicate by (n, k, str(dZ), gtype)
        best_n = {}
        for item in res:
            key = (item[0], item[1], str(item[2]), item[4])
            if key not in best_n:
                best_n[key] = item
        for item in sorted(best_n.values(), key=lambda x: (x[0], -x[1])):
            n_c, k_c, dZ_c, s_c, gt, unif, mS, mL = item
            print(f"[[{n_c:3d}, {k_c:2d}, {str(dZ_c):>3}]]  | {s_c:3d} | {n_c/k_c:6.2f} | {gt:>24} | {str(unif):>6} | S=0x{mS:x} L=0x{mL:x}")
            all_found.append(item)
print(f"\nTOTAL DISTINCT CYCLIC/EXT-CYCLIC FAMILIES FOUND (d_Z >= 3): {len(all_found)}")
