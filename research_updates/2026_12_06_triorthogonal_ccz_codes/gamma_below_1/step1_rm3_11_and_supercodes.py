"""
Step 1:
  (A) Check whether RM(3, 11) (length 2048, dim 232) admits strictly LARGER
      8-divisible cyclic supercodes (adding wt-4 cyclotomic cosets in Z_2047)!
  (B) Build GF(2^11) and RM(3, 11) (232 x 2048), inspect H_23 and H_89 cosets
      and Frobenius orbits, and test:
      - ALL (up to Frobenius) 2-coset H_89 puncturings (k=178, n=1870, s=54)
        + with {0} (k=179, n=1869, s=53)
      - Random & structured H_23 coset puncturings for 6, 7, 8 cosets
        (k=138, 161, 184; s=94, 71, 48).
"""
import numpy as np
import math
import time

# ==============================================================================
# PART A: 8-divisible cyclic supercodes of RM(3, 11) in Z_2047!
# ==============================================================================
print("=== PART A: CHECKING 8-DIVISIBLE CYCLIC SUPERCODES OF RM(3, 11) ===", flush=True)
N11 = 2047

def cyc_cosets(m):
    mod = (1 << m) - 1
    seen = set()
    cosets = []
    for a in range(1, mod):
        if a in seen: continue
        orb = []
        cur = a
        while cur not in seen:
            seen.add(cur); orb.append(cur); cur = (cur * 2) % mod
        cosets.append(tuple(sorted(orb)))
    return cosets

cos11 = cyc_cosets(11)
wt_cosets = {}
for c in cos11:
    w = bin(c[0]).count("1")
    wt_cosets.setdefault(w, []).append(c)

for w in sorted(wt_cosets):
    print(f"  wt={w:2d}: {len(wt_cosets[w]):2d} cyclotomic cosets (total {sum(len(c) for c in wt_cosets[w]):3d} elems)", flush=True)

# Check which wt-4 cosets can be added to S_{<=3} while keeping:
#   NO a,b,c in S (not all 0) with a + b + c == 0 mod 2047!
# Notice:
#   - S_{<=3} has max weight 3.
#   - Adding a subset T of wt-4 cosets:
#     (1) Can a in T, b in S_{<=3}, c in S_{<=3} sum to 0 mod 2047?
#         wt2(a) + wt2(b) + wt2(c) <= 4 + 3 + 3 = 10 < 11 -> NEVER!
#     (2) Can a, b in T, c in S_{<=3} sum to 0 mod 2047?
#         iff wt2((a + b) mod 2047) >= 11 - 3 = 8, i.e., a & b == 0 (disjoint bits)!
#         Because (a+b) mod 2047 has wt <= 8 with equality iff a & b == 0,
#         and if wt2(a+b) == 8 then c = 2047 - (a+b) has wt 3 -> in S_3!
#         Wait: what if a+b has a cyclic carry? Then wt2((a+b) mod 2047) <= 7, so 2047 - (a+b) has wt >= 4, NOT in S_{<=3}!
#         WAIT: double-check! For a,b in {1..2046}, if (a+b+c) % 2047 == 0 and c in S_{<=3},
#         then (-c) mod 2047 = 2047 - c has wt >= 11 - 3 = 8!
#         So (a + b) mod 2047 MUST have wt >= 8! Since wt(a)=wt(b)=4, wt((a+b) mod 2047) <= 8,
#         with equality ONLY when a & b == 0!
#     (3) Can a, b, c in T sum to 0 mod 2047?
#         We check directly!

w4 = wt_cosets[4]
n4 = len(w4)
# Self-compatible wt-4 cosets: no two elements of c are disjoint (a & b == 0), AND no 3 sum to 0 mod 2047!
self_ok = []
for idx, c in enumerate(w4):
    # Check pair disjointness
    disj = any((a & b) == 0 for a in c for b in c)
    # Check triple sum == 0 mod 2047
    cset = set(c)
    trip = any(((N11 - (a + b)) % N11) in cset for a in c for b in c)
    if not disj and not trip:
        self_ok.append(idx)
print(f"  Self-compatible wt-4 cosets (can add +11 dim to RM(3,11) staying 100% 8-divisible!): {len(self_ok)} / {n4}", flush=True)
for idx in self_ok:
    # Also check pairwise compatibility among self_ok
    pass

# Build pairwise compatibility matrix among self_ok (no disjoint pair between c1, c2)
# And check max clique, also checking triple sums!
adj = {i: set() for i in self_ok}
for i in self_ok:
    for j in self_ok:
        if i >= j: continue
        ci, cj = w4[i], w4[j]
        if any((a & b) == 0 for a in ci for b in cj):
            continue
        # Also check no triple from ci U cj sums to 0 mod 2047!
        U = set(ci) | set(cj)
        if any(((N11 - (a + b)) % N11) in U for a in ci for b in cj):
            continue
        if any(((N11 - (a + b)) % N11) in set(cj) for a in ci for b in ci):
            continue
        if any(((N11 - (a + b)) % N11) in set(ci) for a in cj for b in cj):
            continue
        adj[i].add(j); adj[j].add(i)

print(f"  Pairwise-compatible graph among {len(self_ok)} self-ok wt-4 cosets: edges = {sum(len(v) for v in adj.values())//2}", flush=True)
# Find max clique in this tiny graph (<= 30 vertices!)
best_clique = []
def find_cliques(cur, cand):
    global best_clique
    # verify triple-free for cur
    if len(cur) > len(best_clique):
        best_clique = list(cur)
    if len(cur) + len(cand) <= len(best_clique):
        return
    for idx_v, v in enumerate(cand):
        # check triple-free when adding v to cur
        new_cand = [u for u in cand[idx_v+1:] if u in adj[v]]
        find_cliques(cur + [v], new_cand)

find_cliques([], self_ok)
print(f"  Max pairwise-compatible clique size: {len(best_clique)} -> +{11*len(best_clique)} dims (K = {232 + 11*len(best_clique)})!", flush=True)
if best_clique:
    # Verify STRICTLY triple-free on the full clique (a+b+c != 0 mod 2047 for ALL a,b,c in clique U S_{<=3})!
    S_all = set()
    for w in (1, 2, 3):
        for c in wt_cosets[w]: S_all.update(c)
    for idx in best_clique:
        S_all.update(w4[idx])
    # Check no a,b in clique_elems with (-a-b)%2047 in S_all
    cl_elems = set()
    for idx in best_clique: cl_elems.update(w4[idx])
    bad_triples = 0
    for a in cl_elems:
        for b in cl_elems:
            c = (N11 - a - b) % N11
            if c in S_all:
                bad_triples += 1
    print(f"  STRICT triple-free check on best_clique (K={232+11*len(best_clique)}): bad_triples = {bad_triples}", flush=True)
    # If bad_triples > 0, find largest strictly triple-free subset!
    if bad_triples > 0:
        best_strict = []
        def find_strict(cur, cur_elems, cand):
            global best_strict
            if len(cur) > len(best_strict):
                best_strict = list(cur)
            if len(cur) + len(cand) <= len(best_strict):
                return
            for idx_v, v in enumerate(cand):
                cv = set(w4[v])
                # check triples involving cv and cur_elems
                ok = True
                for a in cv:
                    for b in cur_elems:
                        t = (N11 - a - b) % N11
                        if t in cur_elems or t in cv:
                            ok = False; break
                    if not ok: break
                if not ok: continue
                new_cand = [u for u in cand[idx_v+1:] if u in adj[v]]
                find_strict(cur + [v], cur_elems | cv, new_cand)
        find_strict([], set(), self_ok)
        print(f"  Max STRICTLY 8-divisible clique: {len(best_strict)} cosets -> +{11*len(best_strict)} dims (K = {232 + 11*len(best_strict)})!", flush=True)
        best_clique = best_strict
    print(f"  Best clique reps: {[w4[i][0] for i in best_clique]}", flush=True)

# Also check wt-5 cosets? Wait: 5+3+3 = 11, so a single wt-5 coset could pair with wt-3+wt-3 -> disjoint!
# Let's quickly check if ANY wt-5 coset can avoid 5+3+3=11? No, because 11-5=6, and ANY 6-set splits into two 3-sets!
# So ONLY wt-4 cosets can be added to RM(3, 11)!

# ==============================================================================
# PART B: Build GF(2^11) and RM(3, 11) (232 x 2048), inspect H_23 & H_89!
# ==============================================================================
print("\n=== PART B: BUILDING GF(2^11) AND RM(3, 11) (232 x 2048) ===", flush=True)
# Primitive polynomial over GF(2) of degree 11: x^11 + x^2 + 1
MOD11 = (1 << 11) | (1 << 2) | 1

def mul11(a, b):
    res = 0
    while b:
        if b & 1: res ^= a
        a <<= 1
        if a & (1 << 11): a ^= MOD11
        b >>= 1
    return res

pows11 = [1] * 2047
for i in range(1, 2047):
    pows11[i] = mul11(pows11[i - 1], 2)
assert mul11(pows11[2046], 2) == 1 and len(set(pows11)) == 2047
print("  GF(2^11) = F_2[x]/(x^11 + x^2 + 1) verified: alpha=2 has exact order 2047 = 23 * 89!", flush=True)

# Build RM(3, 11) generator matrix M_RM11 (232 x 2048)
pts = np.arange(2048, dtype=np.int32)
rows_rm = [np.ones(2048, dtype=np.uint8)]
for i in range(11):
    rows_rm.append(((pts >> i) & 1).astype(np.uint8))
for i in range(11):
    for j in range(i + 1, 11):
        rows_rm.append((((pts >> i) & 1) & ((pts >> j) & 1)).astype(np.uint8))
for i in range(11):
    for j in range(i + 1, 11):
        for k in range(j + 1, 11):
            rows_rm.append((((pts >> i) & 1) & ((pts >> j) & 1) & ((pts >> k) & 1)).astype(np.uint8))
M_RM11 = np.vstack(rows_rm)
assert M_RM11.shape == (232, 2048)

# Cosets of H_23 (89 cosets of size 23) and H_89 (23 cosets of size 89)
cosets_23 = [[pows11[(c + 89 * t) % 2047] for t in range(23)] for c in range(89)]
cosets_89 = [[pows11[(c + 23 * t) % 2047] for t in range(89)] for c in range(23)]
assert len(set(v for x in cosets_23 for v in x)) == 2047
assert len(set(v for x in cosets_89 for v in x)) == 2047

def extract_punctured(M, Gamma):
    K, N = M.shape
    k = len(Gamma)
    Gamma_set = set(Gamma)
    keep = [p for p in range(N) if p not in Gamma_set]
    A_gam = M[:, Gamma].copy()
    A_kep = M[:, keep].copy()
    r = 0
    for c in range(k):
        piv = next((i for i in range(r, K) if A_gam[i, c]), None)
        if piv is None:
            return None, None, keep
        if piv != r:
            A_gam[[r, piv]] = A_gam[[piv, r]]
            A_kep[[r, piv]] = A_kep[[piv, r]]
        mask = A_gam[:, c] == 1
        mask[r] = False
        A_gam[mask] ^= A_gam[r]
        A_kep[mask] ^= A_kep[r]
        r += 1
    return A_kep[:k], A_kep[k:], keep

def pop64(arr):
    x = arr.copy()
    x = x - ((x >> np.uint64(1)) & np.uint64(0x5555555555555555))
    x = (x & np.uint64(0x3333333333333333)) + ((x >> np.uint64(2)) & np.uint64(0x3333333333333333))
    x = (x + (x >> np.uint64(4))) & np.uint64(0x0F0F0F0F0F0F0F0F)
    return ((x * np.uint64(0x0101010101010101)) >> np.uint64(56)).astype(np.int32)

def multiword_isd_dZ(G_S, G_L, trials=100, n_pairs=45, rng=None, stop_at=0):
    """Exact multi-word uint64 ISD (works for ANY s <= 256!), checks wt 1 & wt 2 in free cols."""
    if rng is None: rng = np.random.default_rng(77)
    s, n = G_S.shape
    k = G_L.shape[0]
    nwords = (s + 63) // 64
    colL = [0] * n
    for r in range(k):
        bit = 1 << r
        for j in np.flatnonzero(G_L[r]): colL[int(j)] |= bit
    min_wt = 999
    best_wit = None
    for t in range(trials):
        perm = rng.permutation(n)
        A = G_S[:, perm].copy()
        pivs = []
        r = 0
        for c in range(n):
            piv = next((i for i in range(r, s) if A[i, c]), None)
            if piv is None: continue
            if piv != r: A[[r, piv]] = A[[piv, r]]
            mask = A[:, c] == 1; mask[r] = False
            A[mask] ^= A[r]
            pivs.append(c); r += 1
            if r == s: break
        piv_set = set(pivs)
        free = [c for c in range(n) if c not in piv_set]
        nf = len(free)
        F = np.zeros((nwords, nf), dtype=np.uint64)
        for i in range(r):
            w = i >> 6
            bit = np.uint64(1) << np.uint64(i & 63)
            F[w, A[i, free] == 1] |= bit
        # Weight 1 in free cols:
        wts1 = np.ones(nf, dtype=np.int32)
        for w in range(nwords): wts1 += pop64(F[w])
        for idx_f in np.flatnonzero(wts1 < min_wt):
            wt = int(wts1[idx_f])
            if wt >= min_wt: continue
            supp = [int(perm[free[idx_f]])]
            for i in range(r):
                if (int(F[i >> 6, idx_f]) >> (i & 63)) & 1:
                    supp.append(int(perm[pivs[i]]))
            lsyn = 0
            for q in supp: lsyn ^= colL[q]
            if lsyn != 0: min_wt = wt; best_wit = sorted(supp)
        # Weight 2 in free cols:
        for idx1 in range(min(n_pairs, nf)):
            wts2 = np.full(nf - idx1 - 1, 2, dtype=np.int32)
            for w in range(nwords):
                wts2 += pop64(F[w, idx1 + 1:] ^ F[w, idx1])
            for h in np.flatnonzero(wts2 < min_wt):
                wt = int(wts2[h])
                if wt >= min_wt: continue
                idx2 = idx1 + 1 + int(h)
                supp = [int(perm[free[idx1]]), int(perm[free[idx2]])]
                for i in range(r):
                    if ((int(F[i >> 6, idx1]) ^ int(F[i >> 6, idx2])) >> (i & 63)) & 1:
                        supp.append(int(perm[pivs[i]]))
                lsyn = 0
                for q in supp: lsyn ^= colL[q]
                if lsyn != 0: min_wt = wt; best_wit = sorted(supp)
        if stop_at and min_wt <= stop_at:
            break
    return min_wt, best_wit

# Check ALL 2-coset H_89 combinations (c0=0, c1 in {1, 5} are the ONLY 2 Frobenius reps of Z_23 \ {0}!)
# Wait: verify Frobenius orbits on Z_23 \ {0}!
frob23 = []
seen = set()
for c in range(1, 23):
    if c in seen: continue
    orb = []; cur = c
    while cur not in seen:
        seen.add(cur); orb.append(cur); cur = (2 * cur) % 23
    frob23.append(sorted(orb))
print(f"  Frobenius orbits on Z_23\\{{0}}: {[o[:4] for o in frob23]} (sizes {[len(o) for o in frob23]})", flush=True)

rng = np.random.default_rng(2026)
print("\n=== TEST 1: ALL 2-COSET H_89 PUNCTURINGS OF RM(3, 11) (k=178, n=1870, s=54) ===", flush=True)
for orb in frob23:
    c1 = orb[0]
    for add0 in (False, True):
        Gamma = ([0] if add0 else []) + cosets_89[0] + cosets_89[c1]
        G_L, G_S, keep = extract_punctured(M_RM11, Gamma)
        k = len(Gamma); n = 2048 - k; s = 232 - k
        if G_L is None:
            print(f"  H_89 {{0,{c1}}} add0={add0}: RANK DEFICIENT", flush=True)
            continue
        d_isd, wit = multiword_isd_dZ(G_S, G_L, trials=80, n_pairs=40, rng=rng)
        gam = math.log(n / k) / math.log(d_isd) if d_isd > 1 else 99
        print(f"  H_89 {{0,{c1:2d}}} add0={str(add0):5s}: [[{n}, {k}, d_Z<={d_isd:2d}]] (s={s}) | gamma <= {gam:.4f} | wit={wit[:6]}", flush=True)

print("\n=== TEST 2: H_23 COSET PUNCTURINGS OF RM(3, 11) (6, 7, 8 cosets: k=138, 161, 184) ===", flush=True)
for num_c in (6, 7, 8):
    k = 23 * num_c; n = 2048 - k; s = 232 - k
    best = (0, None, None)
    for trial in range(15):
        chosen = [0] + sorted(int(x) for x in rng.choice(range(1, 89), size=num_c - 1, replace=False))
        Gamma = [p for c in chosen for p in cosets_23[c]]
        G_L, G_S, keep = extract_punctured(M_RM11, Gamma)
        if G_L is None: continue
        d_isd, wit = multiword_isd_dZ(G_S, G_L, trials=40, n_pairs=30, rng=rng)
        if d_isd > best[0]:
            best = (d_isd, chosen, wit)
    d_isd, chosen, wit = best
    gam = math.log(n / k) / math.log(d_isd) if d_isd > 1 else 99
    print(f"  H_23 x {num_c}: [[{n}, {k}, d_Z<={d_isd:2d}]] (s={s}) | F={k*d_isd/n:.3f} | gamma ~ {gam:.4f} | chosen={chosen}", flush=True)
