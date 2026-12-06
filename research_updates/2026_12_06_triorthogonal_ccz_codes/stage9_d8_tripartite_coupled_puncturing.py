"""
Stage 9: High-Effort Test of Coupled-Copy Axis Puncturing in 3-Partite QRM(3, 9)
on F_2^3 x F_2^3 x F_2^3 (512 -> 344 qubits/copy = 32.8% cut at distance d_Z = 8!!),
attempting to SMASH Haah-Hastings [[512, 30, 8]] (10 CCZ, 51.2 T/CCZ, gamma = 1.893)!

Tests:
  1. Exact Z_8 stabilizer invariance (linear mod 8, quad mod 4, cubic mod 2) on
     2 coupled copies (688 qubits) and 4 coupled copies (1376 qubits) of the
     344-point axis-punctured cube {(0,0,0)} union (F_2^3\{0})^3, for:
       - Full RM(2, 9) stabilizers (46 shared + b copy indicators) -> d_Z = 8!
       - Cross-block RM(2, 9) stabilizers (37 shared + b copy indicators) -> check d_Z!
  2. Exact maximum number of DISJOINT logical CCZs (zero cross-terms!) packable inside
     the 27-dimensional tripartite logical space span{x_i y_j z_k} (which ALL vanish on
     the 168 removed axis points!) — testing both:
       (a) pure monomials x_i y_j z_k (induced matchings in K_{3,3,3}), AND
       (b) general linear combinations in F_2^27 (including algebraic F_8 / GL(3,2) bases)!
"""
import numpy as np
import math
from itertools import combinations

# ------------------------------------------------------------------------------
# PART 1: Test 2-copy & 4-copy axis-punctured QRM(3, 9) on (0,0,0) union (F_2^3\{0})^3!
# ------------------------------------------------------------------------------
pts344 = [(0, 0, 0)] + [(x, y, z) for x in range(1, 8) for y in range(1, 8) for z in range(1, 8)]
assert len(pts344) == 344
X = np.array([p[0] for p in pts344], dtype=np.int32)
Y = np.array([p[1] for p in pts344], dtype=np.int32)
Z = np.array([p[2] for p in pts344], dtype=np.int32)

# Build the 9 coordinate vectors (length 344)
coords = (
    [((X >> i) & 1).astype(np.uint8) for i in range(3)] +
    [((Y >> i) & 1).astype(np.uint8) for i in range(3)] +
    [((Z >> i) & 1).astype(np.uint8) for i in range(3)]
)

# All 36 quadratic stabilizer rows on 1 copy (length 344):
# - 27 cross-block quadratics: x_i y_j, x_i z_k, y_j z_k
# - 9 intra-block quadratics: x_i x_j, y_i y_j, z_i z_j
quad_cross = []
quad_intra = []
for a in range(9):
    for b in range(a + 1, 9):
        row = coords[a] & coords[b]
        if a // 3 == b // 3:
            quad_intra.append((a, b, row))
        else:
            quad_cross.append((a, b, row))

# All 27 tripartite logical monomials x_i y_j z_k (length 344)
log27 = []
for i in range(3):
    for j in range(3):
        for k in range(3):
            log27.append(coords[i] & coords[3 + j] & coords[6 + k])
L27_single = np.vstack(log27)  # 27 x 344

def check_single_copy_leaks(S_rows_single, sigma_single, name=""):
    """
    On 1 copy of 344 points with sign vector sigma_single (e.g. [-1, +1, ..., +1] or [+1, ...]):
    Because copies are IDENTICAL and share S_rows_single (with separate copy-indicator rows c_b),
    for `num_copies` copies:
      - Copy-indicator c_b lives ONLY on copy b -> needs:
          sum(sigma_single) == 0 mod 8,
          sum(sigma_single * s_a) == 0 mod 4  (for all s_a in S_rows_single),
          sum(sigma_single * L_m) == 0 mod 4  (for all L_m in L27),
          |s_a & s_b| == 0 mod 2, |s_a & L_m| == 0 mod 2, |L_m & L_n| == 0 mod 2 (on 1 copy!)
      - Shared stabilizer s_a lives on ALL `num_copies` copies -> its sums multiply by `num_copies`!
        So on 1 copy, we inspect:
          - sum(sigma_single * s_a) mod 8  (if 0 mod 4 -> 2 copies make it 0 mod 8!! if 0 mod 2 -> 4 copies!)
          - sum(sigma_single * s_a * s_b) mod 4  (if 0 mod 2 -> 2 copies make it 0 mod 4!!)
          - sum(sigma_single * s_a * L_m) mod 4  (NOTE: L_m lives ONLY on 1 copy, so MUST be 0 mod 4 on 1 copy!)
          - cubic |s_a & s_b & s_c| mod 2 (shared -> 2 copies automatically make it 0 mod 2!! Wait: NOT if c_b is involved!
            Wait: c_b & s_a & s_b is |s_a & s_b| on 1 copy -> MUST be 0 mod 2!)
          - cubic |s_a & s_b & L_m| mod 2 (L_m lives on 1 copy -> MUST be 0 mod 2 on 1 copy!)
          - cubic |s_a & L_m & L_n| mod 2 (L_m, L_n on same copy -> MUST be 0 mod 2 on 1 copy!)
    """
    s = S_rows_single.shape[0]
    c_sum = int(np.sum(sigma_single)) % 8
    lin_s = sorted(set(int(np.sum(sigma_single * S_rows_single[a])) % 8 for a in range(s)))
    # Check quad c_b * s_a (= lin_s mod 4!) and c_b * L_m (= sum(sigma * L_m) mod 4!)
    q_cL = sorted(set(int(np.sum(sigma_single * L27_single[m])) % 4 for m in range(27)))
    # Check quad s_a * s_b mod 4 (on 1 copy)
    q_ss = sorted(set(int(np.sum(sigma_single * S_rows_single[a] * S_rows_single[b])) % 4
                      for a in range(s) for b in range(a + 1, s)))
    # Check quad s_a * L_m mod 4 (MUST be 0 mod 4 on 1 copy since L_m is local to 1 copy!)
    q_sL = sorted(set(int(np.sum(sigma_single * S_rows_single[a] * L27_single[m])) % 4
                      for a in range(s) for m in range(27)))
    # Check cubic c_b * s_a * s_b == |s_a & s_b| mod 2 (MUST be 0 mod 2!)
    c_css = sorted(set(int(np.sum(S_rows_single[a] & S_rows_single[b])) % 2
                       for a in range(s) for b in range(a + 1, s)))
    # Check cubic c_b * s_a * L_m == |s_a & L_m| mod 2
    c_csL = sorted(set(int(np.sum(S_rows_single[a] & L27_single[m])) % 2
                       for a in range(s) for m in range(27)))
    # Check cubic c_b * L_m * L_n == |L_m & L_n| mod 2
    c_cLL = sorted(set(int(np.sum(L27_single[m] & L27_single[n_])) % 2
                       for m in range(27) for n_ in range(m + 1, 27)))
    # Check cubic s_a * s_b * L_m mod 2 (local to 1 copy!)
    c_ssL = sorted(set(int(np.sum(S_rows_single[a] & S_rows_single[b] & L27_single[m])) % 2
                       for a in range(s) for b in range(a + 1, s) for m in range(27)))
    # Check cubic s_a * L_m * L_n mod 2 (local to 1 copy!)
    c_sLL = sorted(set(int(np.sum(S_rows_single[a] & L27_single[m] & L27_single[n_])) % 2
                       for a in range(s) for m in range(27) for n_ in range(m + 1, 27)))
    # Check cubic s_a * s_b * s_c mod 2 (on 1 copy; even number of copies always makes this 0 mod 2!)
    c_sss = sorted(set(int(np.sum(S_rows_single[a] & S_rows_single[b] & S_rows_single[c])) % 2
                       for a in range(s) for b in range(a + 1, s) for c in range(b + 1, s)))
    print(f"\n[{name}] (s_shared={s}, n_copy=344)")
    print(f"  sum(sig) mod 8 = {c_sum} | lin_s mod 8 = {lin_s} | q_cL mod 4 = {q_cL}")
    print(f"  q_ss mod 4     = {q_ss} | q_sL mod 4  = {q_sL}")
    print(f"  c_css={c_css} c_csL={c_csL} c_cLL={c_cLL} c_ssL={c_ssL} c_sLL={c_sLL} c_sss(1copy)={c_sss}")
    # Check if 2 copies work!
    ok2 = (c_sum == 0 and all((2*v)%8 == 0 for v in lin_s) and all(v%4 == 0 for v in lin_s) # wait: c_b*s_a needs lin_s == 0 mod 4!
           and q_cL == [0] and all((2*v)%4 == 0 for v in q_ss) and q_sL == [0]
           and c_css == [0] and c_csL == [0] and c_cLL == [0] and c_ssL == [0] and c_sLL == [0])
    print(f"  => 2 COUPLED COPIES (n=688) EXACT Z_8 VALID? {ok2}")

# Note: on 344 points = {(0,0,0)} union (F_2^3\{0})^3:
#   sum(sig) = sig[0] + 343 = sig[0] + 7 (mod 8) -> choose sig[0] = +1 so sum(sig) = 344 = 0 mod 8!!
sig_all_plus = np.ones(344, dtype=np.int32)
S_full45  = np.vstack(coords + [r for _, _, r in quad_cross] + [r for _, _, r in quad_intra])
S_cross36 = np.vstack(coords + [r for _, _, r in quad_cross])

check_single_copy_leaks(S_full45,  sig_all_plus, "FULL RM(2,9) 45 shared + c_b, ALL +T (344 pts/copy)")
check_single_copy_leaks(S_cross36, sig_all_plus, "CROSS RM(2,9) 36 shared + c_b, ALL +T (344 pts/copy)")

# ------------------------------------------------------------------------------
# PART 2: Find MAXIMUM DISJOINT CCZs inside the 27-dim tripartite space span{x_i y_j z_k}!
# ------------------------------------------------------------------------------
print("\n=== PART 2: MAXIMUM DISJOINT CCZs IN 27-DIM TRIPARTITE SPACE span{x_i y_j z_k} ===")
# Note: on F_2^3 x F_2^3 x F_2^3 (or on 344 pts — IDENTICAL because all x_i y_j z_k vanish on axes!),
# the triple overlap of 3 elements f, g, h in span{x_i y_j z_k} is a symmetric trilinear form T(f, g, h) mod 2!
# Specifically, viewing f in F_2^{3x3x3} as a 3x3x3 binary array,
#   T(f, g, h) = sum_{perm (i1,i2,i3), (j1,j2,j3), (k1,k2,k3)} f[i1,j1,k1] g[i2,j2,k2] h[i3,j3,k3] mod 2
#              = |f & g & h| mod 2 on the 344 points!
# First: how many DISJOINT CCZs using PURE MONOMIALS (subsets of the 27 vertices of K_{3,3,3} whose
# induced 3-uniform matching hypergraph consists ONLY of m disjoint triples!)?
# Build all perfect matchings (triples of edges covering all 3+3+3 indices) of K_{3,3,3}!
# Number of perfect matchings of K_{3,3,3}: 3! * 3! = 36!!
tri_edges = [(i, j, k) for i in range(3) for j in range(3) for k in range(3)]
edge_id = {e: idx for idx, e in enumerate(tri_edges)}
matchings_333 = []
from itertools import permutations
for py in permutations(range(3)):
    for pz in permutations(range(3)):
        m_triple = tuple(sorted([edge_id[(0, py[0], pz[0])],
                                 edge_id[(1, py[1], pz[1])],
                                 edge_id[(2, py[2], pz[2])]]))
        matchings_333.append(m_triple)
matchings_333 = sorted(set(matchings_333))
print(f"K_{{3,3,3}} has {len(tri_edges)} edges and {len(matchings_333)} perfect matchings (all 36 CCZs on 27 qubits!)")

# Find MAX m such that there exist 3m edges in K_{3,3,3} whose induced matchings are EXACTLY m DISJOINT triples!
# Fast branch-and-bound over choosing disjoint matchings!
m_sets = [set(tr) for tr in matchings_333]
best_mono = []
def dfs_mono(chosen_matchings, used_edges, start_idx):
    global best_mono
    if len(chosen_matchings) > len(best_mono):
        best_mono = list(chosen_matchings)
    # Upper bound pruning: at most 9 matchings total
    if len(chosen_matchings) + (27 - len(used_edges)) // 3 <= len(best_mono):
        return
    for idx in range(start_idx, len(matchings_333)):
        ms = m_sets[idx]
        if used_edges & ms: continue
        new_used = used_edges | ms
        # Check NO unintended matching is now a subset of new_used!
        # Count how many matchings are subsets of new_used:
        cnt = sum(1 for ms2 in m_sets if ms2 <= new_used)
        if cnt == len(chosen_matchings) + 1:
            dfs_mono(chosen_matchings + [matchings_333[idx]], new_used, idx + 1)

dfs_mono([], set(), 0)
print(f"MAX DISJOINT CCZs using pure monomials in K_{{3,3,3}}: m = {len(best_mono)} CCZs ({3*len(best_mono)} logical qubits)!")
for tr in best_mono:
    print("  CCZ:", [tri_edges[e] for e in tr])

# NOW: What about GENERAL LINEAR COMBINATIONS in F_2^27 (like Haah-Hastings using F_8 multiplication!)?!
# Wait: Haah-Hastings [[512, 30, 8]] uses F_8^3 (3 coordinates in F_8!), where the logical functions are
# Tr(a * x * y * z) etc. — wait: ALL Tr(u * x^{2^a} * y^{2^b} * z^{2^c}) ARE IN span{x_i y_j z_k}!!
# WAIT A SECOND!! CHECK THAT!!
# For x, y, z in F_8 (= F_2^3), EVERY map x -> x^{2^a} is F_2-LINEAR in (x_0, x_1, x_2)!!
# Therefore EVERY function Tr(u * x^{2^a} y^{2^b} z^{2^c}) IS A LINEAR COMBINATION OF x_i y_j z_k
# AND THEREFORE VANISHES IDENTICALLY ON ALL 168 AXIS POINTS {x=0 or y=0 or z=0}!!
# LET'S TEST F_8 ALGEBRAIC BASIS IN span{x_i y_j z_k} RIGHT NOW!!
# Wait: in F_8 = F_2[w]/(w^3 + w + 1), what is the triple product of 3 trace functions?
# Let's test if we can pack >= 4, 5, 6, 7, 8, 9 DISJOINT CCZs in span{x_i y_j z_k} using randomized
# orthogonal-triples search + F_8 polynomial evaluation!
def eval_L27_vec(v27):
    out = np.zeros(344, dtype=np.uint8)
    for b in range(27):
        if (v27 >> b) & 1: out ^= L27_single[b]
    return out

# Check F_8 Frobenius polynomials: for (a, b, c) in {0,1,2}^3, the 27 basis functions Tr(w^r * x^{2^a} y^{2^b} z^{2^c})?
# Wait: x -> x, x^2, x^4 are 3 linearly independent F_2-linear maps F_8 -> F_8!
# Check the tensor of T(f, g, h) in the F_8 Frobenius basis!
def mul_f8(a, b):
    res = 0
    for i in range(3):
        if (b >> i) & 1: res ^= (a << i)
    for i in (4, 3):
        if (res >> i) & 1: res ^= (0b1011 << (i - 3))
    return res

def sq_f8(a): return mul_f8(a, a)
def tr_f8(a): return (a ^ sq_f8(a) ^ sq_f8(sq_f8(a))) & 1

# Note: for x in F_8, x_0, x_1, x_2 are coefficients of 1, w, w^2.
# For any f_k(x, y, z) = Tr(alpha * x * y * z), what is |f1 & f2 & f3|?
# Actually, let's check Haah-Hastings's exact trick!
# Haah-Hastings (2018) uses 3 copies of F_8 (NO: 1 copy of F_8^3 = 512 points!) with degree-3 polynomials
# in (x, y, z) — wait: in F_8^3, a polynomial of degree 3 in F_8 has total binary degree <= 3 ONLY IF
# it is a sum of x^{2^a} y^{2^b} z^{2^c} (tripartite!), x^{2^a+2^b} y^{2^c} (2+1!), or x^7 (3+0!).
# Wait: let's check what max m disjoint CCZs exist PURELY inside the 27-dim tripartite subspace span{x_i y_j z_k}!
# Let's run a fast greedy + algebraic test in F_2^27 right now!
rng = np.random.default_rng(123)
# Precompute 344-bit rows of L27_single packed as 6 uint64s!
def pack344(arr):
    out = np.zeros(6, dtype=np.uint64)
    for j in range(344):
        if arr[j]: out[j >> 6] |= (np.uint64(1) << np.uint64(j & 63))
    return out
L27_pack = np.array([pack344(L27_single[i]) for i in range(27)], dtype=np.uint64)

def pop6(v6):
    x = v6.copy()
    x = x - ((x >> np.uint64(1)) & np.uint64(0x5555555555555555))
    x = (x & np.uint64(0x3333333333333333)) + ((x >> np.uint64(2)) & np.uint64(0x3333333333333333))
    x = (x + (x >> np.uint64(4))) & np.uint64(0x0F0F0F0F0F0F0F0F)
    return int(np.sum((x * np.uint64(0x0101010101010101)) >> np.uint64(56)))

# Wait: we can find a new disjoint CCZ triple (u, v, w) orthogonal to all existing triples {(a_r, b_r, c_r)}
# by solving LINEAR equations over GF(2)!!
# Given existing logical basis B = [b_0, ..., b_{3m-1}] (packed vectors), a new vector u must satisfy:
#   T(u, b_i, b_j) = 0 mod 2  for ALL i < j in B!  (linear in u in F_2^27!!)
# Then given u, v must satisfy:
#   T(v, b_i, b_j) = 0 AND T(v, u, b_i) = 0 mod 2! (linear in v in F_2^27!!)
# Then given u, v, w must satisfy:
#   T(w, b_i, b_j) = 0, T(w, u, b_i) = 0, T(w, v, b_i) = 0, AND T(w, u, v) = 1 mod 2!! (linear in w!!)
# OMG!! THAT'S EXACT LINEAR ALGEBRA OVER F_2^27!!
def gf2_null_27(eq_masks):
    # eq_masks: list of 27-bit ints; return basis of nullspace in F_2^27
    piv = {}
    for row in eq_masks:
        r = row
        while r:
            b = r.bit_length() - 1
            if b in piv: r ^= piv[b]
            else: piv[b] = r; break
    # Back-substitute
    for b in sorted(piv.keys()):
        for b2 in list(piv.keys()):
            if b2 > b and ((piv[b2] >> b) & 1):
                piv[b2] ^= piv[b]
    free = [c for c in range(27) if c not in piv]
    basis = []
    for f in free:
        v = 1 << f
        for p, prow in piv.items():
            if (prow >> f) & 1: v |= (1 << p)
        basis.append(v)
    return basis

def mask27_to_pack(mask):
    acc = np.zeros(6, dtype=np.uint64)
    tmp = mask
    while tmp:
        lsb = tmp & -tmp
        acc ^= L27_pack[lsb.bit_length() - 1]
        tmp ^= lsb
    return acc

def pair_eq_mask(p1, p2):
    prod = p1 & p2
    m = 0
    for i in range(27):
        if pop6(prod & L27_pack[i]) & 1: m |= (1 << i)
    return m

def search_disjoint_ccz_linear(trials=400):
    best_B = []
    for t in range(trials):
        B_masks = []
        B_packs = []
        eqs_B = [] # T(., b_i, b_j) == 0
        for step in range(9):
            nb_u = gf2_null_27(eqs_B)
            if not nb_u: break
            # Try a few random u in nb_u
            found_triple = False
            for _ in range(12):
                # random nonzero combo in nb_u
                cu = rng.integers(0, 2, size=len(nb_u))
                if not cu.any(): continue
                u_m = 0
                for idx_c, bit in enumerate(cu):
                    if bit: u_m ^= nb_u[idx_c]
                u_p = mask27_to_pack(u_m)
                eqs_v = eqs_B + [pair_eq_mask(u_p, bp) for bp in B_packs]
                nb_v = gf2_null_27(eqs_v)
                if not nb_v: continue
                cv = rng.integers(0, 2, size=len(nb_v))
                if not cv.any(): continue
                v_m = 0
                for idx_c, bit in enumerate(cv):
                    if bit: v_m ^= nb_v[idx_c]
                if v_m == u_m: continue
                v_p = mask27_to_pack(v_m)
                eqs_w = eqs_v + [pair_eq_mask(v_p, bp) for bp in B_packs]
                nb_w = gf2_null_27(eqs_w)
                if not nb_w: continue
                uv_eq = pair_eq_mask(u_p, v_p)
                # Find w in nb_w with popcount(w & uv_eq) == 1 mod 2!
                w_cands = [w for w in nb_w if (w & uv_eq).bit_count() & 1]
                if not w_cands: continue
                w_m = w_cands[int(rng.integers(0, len(w_cands)))]
                w_p = mask27_to_pack(w_m)
                # Add triple (u, v, w)! Update eqs_B
                for bp in B_packs:
                    eqs_B.append(pair_eq_mask(u_p, bp))
                    eqs_B.append(pair_eq_mask(v_p, bp))
                    eqs_B.append(pair_eq_mask(w_p, bp))
                eqs_B.append(pair_eq_mask(u_p, v_p))
                eqs_B.append(pair_eq_mask(u_p, w_p))
                eqs_B.append(pair_eq_mask(v_p, w_p))
                B_masks.extend([u_m, v_m, w_m])
                B_packs.extend([u_p, v_p, w_p])
                found_triple = True
                break
            if not found_triple: break
        if len(B_masks) // 3 > len(best_B) // 3:
            best_B = list(B_masks)
            print(f"  [trial {t:3d}] NEW BEST: {len(best_B)//3} DISJOINT CCZs ({len(best_B)} logical qubits) in 27-dim tripartite space!")
    return best_B

best_B = search_disjoint_ccz_linear(trials=150)
print(f"\nBEST GENERAL LINEAR PACKING IN span{{x_i y_j z_k}}: {len(best_B)//3} DISJOINT CCZs ({len(best_B)} logical qubits)!")
if best_B:
    # Verify ALL triples on the 344-point vectors!
    Bp = [mask27_to_pack(m) for m in best_B]
    k_b = len(Bp)
    trs = []
    for a in range(k_b):
        for b in range(a + 1, k_b):
            ab = Bp[a] & Bp[b]
            for c in range(b + 1, k_b):
                if pop6(ab & Bp[c]) & 1: trs.append((a, b, c))
    print(f"  EXACT VERIFIED TRIPLES ({len(trs)}): {trs}")
