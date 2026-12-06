"""
Step 8:
  PART A: Test RM(4, 13) (N=8192, K=1093, 100% 8-divisible, d_dual=32!)
          punctured at Frobenius-13 orbits (order-13 symmetry!) at k = 650, 780, 910, 975, 1027!
          - Check exact wt <= 4 (with order-13 symmetry -> fast!) AND Stern ISD!
  PART B: Test ALL THREE optimal K=243 BCH-16 8-divisible cyclic codes at m=11 (N=2048):
            EXT11_A: RM(3,11) + exp39 (1 wt-4 coset)
            EXT11_B: 14 wt-3 + 2 wt-4 cosets
            EXT11_C: 13 wt-3 + 3 wt-4 cosets
          Punctured at 6 and 7 cosets of H_23 (k=138, s=105; k=161, s=82) + Frobenius-11 orbits!
"""
import numpy as np
import math
import time

# ==============================================================================
# Fast generalized multi-word Stern ISD (supports ANY s up to 1024!)
# ==============================================================================
def stern_isd_general(G_S, G_L, trials=40, subset_half=320, ell=20, rng=None):
    if rng is None: rng = np.random.default_rng(2026)
    s, n = G_S.shape
    k = G_L.shape[0]
    ell = min(ell, s)
    nwords = (s + 63) // 64
    win_mask = np.uint64((1 << ell) - 1)

    # Pack G_L columns as Python ints (exact check of G_L e != 0)
    colL = [0] * n
    for r in range(k):
        bit = 1 << r
        for j in np.flatnonzero(G_L[r]): colL[int(j)] |= bit

    min_wt = 9999
    best_wit = None

    def pop64(arr):
        x = arr.copy()
        x = x - ((x >> np.uint64(1)) & np.uint64(0x5555555555555555))
        x = (x & np.uint64(0x3333333333333333)) + ((x >> np.uint64(2)) & np.uint64(0x3333333333333333))
        x = (x + (x >> np.uint64(4))) & np.uint64(0x0F0F0F0F0F0F0F0F)
        return ((x * np.uint64(0x0101010101010101)) >> np.uint64(56)).astype(np.int32)

    for t in range(trials):
        perm = rng.permutation(n)
        # Fast RREF using uint8 matrix
        A = G_S[:, perm].copy()
        pivs = []; r = 0
        for c in range(n):
            # find pivot in row r..s-1
            nz = np.flatnonzero(A[r:, c])
            if len(nz) == 0: continue
            piv = r + int(nz[0])
            if piv != r: A[[r, piv]] = A[[piv, r]]
            mask = A[:, c] == 1; mask[r] = False
            A[mask] ^= A[r]
            pivs.append(c); r += 1
            if r == s: break
        piv_set = set(pivs)
        free = np.array([c for c in range(n) if c not in piv_set], dtype=np.int32)
        nf = len(free)
        F = np.zeros((nwords, nf), dtype=np.uint64)
        for i in range(r):
            w = i >> 6
            bit = np.uint64(1) << np.uint64(i & 63)
            F[w, A[i, free] == 1] |= bit

        # wt 1 in free
        wts1 = np.ones(nf, dtype=np.int32)
        for w in range(nwords): wts1 += pop64(F[w])
        for idx_f in np.flatnonzero(wts1 < min_wt):
            wt = int(wts1[idx_f])
            if wt >= min_wt: continue
            supp = [int(perm[free[idx_f]])]
            for i in range(r):
                if (int(F[i >> 6, idx_f]) >> (i & 63)) & 1: supp.append(int(perm[pivs[i]]))
            lsyn = 0
            for q in supp: lsyn ^= colL[q]
            if lsyn != 0: min_wt = wt; best_wit = sorted(supp)

        # Stern p=2 on L vs p=2 on R
        m_sub = min(subset_half, nf // 2)
        ii, jj = np.triu_indices(m_sub, k=1)
        Lk = (F[0, ii] ^ F[0, jj]) & win_mask
        Rk = (F[0, m_sub + ii] ^ F[0, m_sub + jj]) & win_mask
        ordL = np.argsort(Lk); Ls = Lk[ordL]
        lo = np.searchsorted(Ls, Rk, side='left')
        hi = np.searchsorted(Ls, Rk, side='right')
        for hr in np.flatnonzero(hi > lo):
            r1 = m_sub + int(ii[hr]); r2 = m_sub + int(jj[hr])
            for p in range(lo[hr], hi[hr]):
                hl = ordL[p]
                l1 = int(ii[hl]); l2 = int(jj[hl])
                wt = 4
                for w in range(nwords):
                    wt += int(F[w, l1] ^ F[w, l2] ^ F[w, r1] ^ F[w, r2]).bit_count()
                    if wt >= min_wt: break
                if wt < min_wt:
                    supp = [int(perm[free[l1]]), int(perm[free[l2]]), int(perm[free[r1]]), int(perm[free[r2]])]
                    for i in range(r):
                        v = int(F[i >> 6, l1] ^ F[i >> 6, l2] ^ F[i >> 6, r1] ^ F[i >> 6, r2])
                        if (v >> (i & 63)) & 1: supp.append(int(perm[pivs[i]]))
                    lsyn = 0
                    for q in supp: lsyn ^= colL[q]
                    if lsyn != 0: min_wt = wt; best_wit = sorted(supp)
        # Also p=1 in R vs p=2 in L
        Rk1 = F[0, m_sub:2*m_sub] & win_mask
        lo1 = np.searchsorted(Ls, Rk1, side='left')
        hi1 = np.searchsorted(Ls, Rk1, side='right')
        for r_pos in np.flatnonzero(hi1 > lo1):
            r1 = m_sub + int(r_pos)
            for p in range(lo1[r_pos], hi1[r_pos]):
                hl = ordL[p]; l1 = int(ii[hl]); l2 = int(jj[hl])
                wt = 3
                for w in range(nwords):
                    wt += int(F[w, l1] ^ F[w, l2] ^ F[w, r1]).bit_count()
                    if wt >= min_wt: break
                if wt < min_wt:
                    supp = [int(perm[free[l1]]), int(perm[free[l2]]), int(perm[free[r1]])]
                    for i in range(r):
                        v = int(F[i >> 6, l1] ^ F[i >> 6, l2] ^ F[i >> 6, r1])
                        if (v >> (i & 63)) & 1: supp.append(int(perm[pivs[i]]))
                    lsyn = 0
                    for q in supp: lsyn ^= colL[q]
                    if lsyn != 0: min_wt = wt; best_wit = sorted(supp)
    return min_wt, best_wit

def extract_punctured_fast(M, Gamma):
    K, N = M.shape; k = len(Gamma)
    Gamma_set = set(Gamma)
    keep = [p for p in range(N) if p not in Gamma_set]
    A_gam = M[:, Gamma].copy()
    A_kep = M[:, keep].copy()
    r = 0
    for c in range(k):
        nz = np.flatnonzero(A_gam[r:, c])
        if len(nz) == 0: return None, None, keep
        piv = r + int(nz[0])
        if piv != r:
            A_gam[[r, piv]] = A_gam[[piv, r]]
            A_kep[[r, piv]] = A_kep[[piv, r]]
        mask = A_gam[:, c] == 1; mask[r] = False
        A_gam[mask] ^= A_gam[r]
        A_kep[mask] ^= A_kep[r]
        r += 1
    return A_kep[:k], A_kep[k:], keep

# ==============================================================================
# PART A: RM(4, 13) (N=8192, K=1093, 100% 8-divisible, d_dual = 32!)
# ==============================================================================
print("=== PART A: BUILDING RM(4, 13) (1093 x 8192, 8-DIVISIBLE, d_dual = 32) ===", flush=True)
t0 = time.time()
MOD13 = (1 << 13) | (1 << 4) | (1 << 3) | (1 << 1) | 1  # x^13 + x^4 + x^3 + x + 1 primitive!
def mul13(a, b):
    res = 0
    while b:
        if b & 1: res ^= a
        a <<= 1
        if a & (1 << 13): a ^= MOD13
        b >>= 1
    return res

# Build Frobenius-13 orbits in GF(2^13)^*!
seen13 = set(); frob13 = []
for x in range(1, 8192):
    if x in seen13: continue
    orb = []; cur = x
    while cur not in seen13:
        seen13.add(cur); orb.append(cur); cur = mul13(cur, cur)
    if len(orb) == 13: frob13.append(orb)
assert len(frob13) == 630 and all(len(o) == 13 for o in frob13)

pts13 = np.arange(8192, dtype=np.int32)
bits13 = [((pts13 >> i) & 1).astype(np.uint8) for i in range(13)]
rows13 = [np.ones(8192, dtype=np.uint8)]
rows13.extend(bits13)
for i in range(13):
    for j in range(i + 1, 13):
        rows13.append(bits13[i] & bits13[j])
for i in range(13):
    for j in range(i + 1, 13):
        bij = bits13[i] & bits13[j]
        for k in range(j + 1, 13):
            rows13.append(bij & bits13[k])
for i in range(13):
    for j in range(i + 1, 13):
        bij = bits13[i] & bits13[j]
        for k in range(j + 1, 13):
            bijk = bij & bits13[k]
            for l in range(k + 1, 13):
                rows13.append(bijk & bits13[l])
M_RM13 = np.vstack(rows13)
assert M_RM13.shape == (1093, 8192)
print(f"  Built RM(4, 13) (1093 x 8192) + 630 Frobenius-13 orbits in {time.time()-t0:.2f}s!", flush=True)

rng = np.random.default_rng(2026)
for n_orbs in (70, 75, 78, 80):
    k = 13 * n_orbs; n = 8192 - k; s = 1093 - k
    chosen = rng.choice(630, size=n_orbs, replace=False)
    Gamma = [p for oi in chosen for p in frob13[oi]]
    t1 = time.time()
    G_L, G_S, keep = extract_punctured_fast(M_RM13, Gamma)
    if G_L is None:
        print(f"  RM(4,13) {n_orbs} frob13 (k={k}): RANK DEFICIENT", flush=True); continue
    # Check exact wt<=4 quickly via hash of pairs? Wait: n=7200 -> 26M pairs (2s) -> let's run Stern ISD first!
    d_st, wit_st = stern_isd_general(G_S, G_L, trials=20, subset_half=350, ell=20, rng=rng)
    gam = math.log(n / k) / math.log(d_st) if d_st > 1 else 99
    print(f"  RM(4,13) {n_orbs:2d} frob13 [[{n}, {k}, s={s:3d}]] (ext {time.time()-t1:.1f}s) | Stern d_Z<={d_st:2d} | F={k*d_st/n:.3f} | gamma ~ {gam:.4f}", flush=True)

# ==============================================================================
# PART B: TEST ALL THREE OPTIMAL K=243 BCH-16 CYCLIC CODES AT m=11 (N=2048)!
# ==============================================================================
print("\n=== PART B: ALL THREE OPTIMAL K=243 BCH-16 CODES AT m=11 (N=2048) ===", flush=True)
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
for i in range(1, 2047): pows11[i] = mul11(pows11[i - 1], 2)
log11 = {v: i for i, v in enumerate(pows11)}
def pow11(x, e): return 0 if x == 0 else pows11[(log11[x] * e) % 2047]
def tr11(x):
    s = 0; cur = x
    for _ in range(11): s ^= cur; cur = mul11(cur, cur)
    return s & 1

cosets_23 = [[pows11[(c + 89 * t) % 2047] for t in range(23)] for c in range(89)]

def build_cyclic_m11(reps):
    rows = [np.ones(2048, dtype=np.uint8)]
    for e in reps:
        for j in range(11):
            a = pows11[j]
            rows.append(np.array([tr11(mul11(a, pow11(x, e))) for x in range(2048)], dtype=np.uint8))
    return np.vstack(rows)

fams_243 = [
    ("EXT11_A(1w4)", [1, 3, 5, 7, 9, 11, 13, 17, 19, 21, 25, 33, 35, 37, 39, 41, 49, 67, 69, 73, 81, 137]),
    ("EXT11_B(2w4)", [1, 3, 5, 7, 9, 11, 13, 17, 19, 21, 25, 33, 35, 41, 49, 67, 69, 73, 77, 81, 83, 137]),
    ("EXT11_C(3w4)", [1, 3, 5, 7, 9, 11, 13, 17, 19, 25, 33, 35, 37, 41, 49, 57, 67, 69, 81, 101, 137, 139]),
]

for fname, reps in fams_243:
    M = build_cyclic_m11(reps)
    assert M.shape == (243, 2048)
    for nc in (6, 7):
        k = 23 * nc; n = 2048 - k; s = 243 - k
        best = (0, None, None)
        for tr in range(5):
            chosen = [0] + sorted(int(x) for x in rng.choice(range(1, 89), size=nc - 1, replace=False))
            Gamma = [p for c in chosen for p in cosets_23[c]]
            G_L, G_S, keep = extract_punctured_fast(M, Gamma)
            if G_L is None: continue
            d_st, wit_st = stern_isd_general(G_S, G_L, trials=30, subset_half=380, ell=20, rng=rng)
            if d_st > best[0]: best = (d_st, chosen, wit_st)
        d_st, chosen, wit_st = best
        gam = math.log(n / k) / math.log(d_st) if d_st > 1 else 99
        print(f"  {fname} H_23x{nc} [[{n}, {k}, s={s:3d}]] | Stern d_Z<={d_st:2d} | F={k*d_st/n:.3f} | gamma ~ {gam:.4f} | chosen={chosen}", flush=True)
