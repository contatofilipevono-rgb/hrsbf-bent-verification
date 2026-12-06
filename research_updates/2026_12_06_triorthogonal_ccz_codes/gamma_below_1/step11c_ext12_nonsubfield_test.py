"""
Step 11C: Quick test of NON-SUBFIELD puncturings of EXT12 [4096, 539]
  - Random H_13 cosets (avoiding F_64 subfield multiples of 5 in Z_315!) at k = 390 (30 cosets, s=149) and k = 429 (33 cosets, s=110)
  - Random Frobenius-12 orbits at k = 420 (35 orbits, s=119) and k = 444 (37 orbits, s=95)
  - Also inspect the weight-7 witness of EXT12_H13x30 to see WHY it had weight 7!
"""
import numpy as np
import math
import time

MOD12 = (1 << 12) | (1 << 6) | (1 << 4) | (1 << 1) | 1
def mul12(a, b):
    res = 0
    while b:
        if b & 1: res ^= a
        a <<= 1
        if a & (1 << 12): a ^= MOD12
        b >>= 1
    return res
pows12 = [1] * 4095
for i in range(1, 4095): pows12[i] = mul12(pows12[i - 1], 2)
log12 = {v: i for i, v in enumerate(pows12)}
def pow12(x, e): return 0 if x == 0 else pows12[(log12[x] * e) % 4095]
def tr12(x):
    s = 0; cur = x
    for _ in range(12): s ^= cur; cur = mul12(cur, cur)
    return s & 1

pts12 = np.arange(4096, dtype=np.int32)
bits12 = [((pts12 >> i) & 1).astype(np.uint8) for i in range(12)]
rows12 = [np.ones(4096, dtype=np.uint8)] + bits12
for i in range(12):
    for j in range(i + 1, 12): rows12.append(bits12[i] & bits12[j])
for i in range(12):
    for j in range(i + 1, 12):
        bij = bits12[i] & bits12[j]
        for k in range(j + 1, 12): rows12.append(bij & bits12[k])
wt4_reps12 = [23, 29, 43, 53, 71, 77, 83, 89, 101, 113, 139, 149, 163, 169, 197, 209, 275, 281, 293, 329]
for e in wt4_reps12:
    xe = [pow12(x, e) for x in range(4096)]
    for j in range(12):
        a = pows12[j]
        rows12.append(np.array([tr12(mul12(a, xe[x])) for x in range(4096)], dtype=np.uint8))
M_EXT12 = np.vstack(rows12)

def extract_punctured(M, Gamma):
    K, N = M.shape; k = len(Gamma)
    Gamma_set = set(Gamma)
    keep = [p for p in range(N) if p not in Gamma_set]
    A_gam = M[:, Gamma].copy(); A_kep = M[:, keep].copy()
    r = 0
    for c in range(k):
        nz = np.flatnonzero(A_gam[r:, c])
        if len(nz) == 0: return None, None, keep
        piv = r + int(nz[0])
        if piv != r:
            A_gam[[r, piv]] = A_gam[[piv, r]]
            A_kep[[r, piv]] = A_kep[[piv, r]]
        mask = A_gam[:, c] == 1; mask[r] = False
        A_gam[mask] ^= A_gam[r]; A_kep[mask] ^= A_kep[r]; r += 1
    return A_kep[:k], A_kep[k:], keep

def quick_stern(G_S, G_L, trials=60, subset_half=700, ell=22, rng=None):
    s, n = G_S.shape; k = G_L.shape[0]
    ell = min(ell, s); nwords = (s + 63) // 64
    win_mask = np.uint64((1 << ell) - 1)
    colL = [0] * n
    for r in range(k):
        bit = 1 << r
        for j in np.flatnonzero(G_L[r]): colL[int(j)] |= bit
    min_wt = 9999; best_wit = None
    for t in range(trials):
        perm = rng.permutation(n)
        A = G_S[:, perm].copy()
        pivs = []; r = 0
        for c in range(n):
            nz = np.flatnonzero(A[r:, c])
            if len(nz) == 0: continue
            piv = r + int(nz[0])
            if piv != r: A[[r, piv]] = A[[piv, r]]
            mask = A[:, c] == 1; mask[r] = False
            A[mask] ^= A[r]; pivs.append(c); r += 1
            if r == s: break
        piv_set = set(pivs)
        free = np.array([c for c in range(n) if c not in piv_set], dtype=np.int32)
        nf = len(free)
        F = np.zeros((nwords, nf), dtype=np.uint64)
        for i in range(r): F[i >> 6, A[i, free] == 1] |= (np.uint64(1) << np.uint64(i & 63))
        m_sub = min(subset_half, nf // 2)
        ii, jj = np.triu_indices(m_sub, k=1)
        Lk = (F[0, ii] ^ F[0, jj]) & win_mask
        Rk = (F[0, m_sub + ii] ^ F[0, m_sub + jj]) & win_mask
        ordL = np.argsort(Lk); Ls = Lk[ordL]
        lo = np.searchsorted(Ls, Rk, side='left'); hi = np.searchsorted(Ls, Rk, side='right')
        for hr in np.flatnonzero(hi > lo):
            r1 = m_sub + int(ii[hr]); r2 = m_sub + int(jj[hr])
            for p in range(lo[hr], hi[hr]):
                hl = ordL[p]; l1 = int(ii[hl]); l2 = int(jj[hl])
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
    return min_wt, best_wit

rng = np.random.default_rng(777)
# Check dual distance of M_EXT12 itself!
dummyL = rng.integers(0, 2, size=(32, 4096), dtype=np.uint8)
d_dual, wit_dual = quick_stern(M_EXT12, dummyL, trials=25, subset_half=700, ell=22, rng=rng)
print(f"M_EXT12^perp Stern ISD d_min <= {d_dual}!", flush=True)

# Build Frobenius-12 orbits of points in GF(2^12)^* (excluding F_64 subfield!)
seen = set(); frob12 = []
for x in range(1, 4096):
    if x in seen: continue
    orb = []; cur = x
    while cur not in seen: seen.add(cur); orb.append(cur); cur = mul12(cur, cur)
    if len(orb) == 12: frob12.append(orb)
print(f"Built {len(frob12)} size-12 Frobenius orbits in GF(2^12)^*!", flush=True)

for n_orbs in (35, 37, 39):
    k = 12 * n_orbs; n = 4096 - k; s = 539 - k
    chosen = sorted(int(x) for x in rng.choice(len(frob12), size=n_orbs, replace=False))
    Gamma = [p for oi in chosen for p in frob12[oi]]
    GL, GS, keep = extract_punctured(M_EXT12, Gamma)
    if GL is None:
        print(f"  EXT12 frob12x{n_orbs} (k={k}): RANK DEF", flush=True); continue
    d_st, wit_st = quick_stern(GS, GL, trials=60, subset_half=700, ell=22, rng=rng)
    d_gv = 1
    while math.log2(math.comb(n, d_gv)) < s: d_gv += 1
    d_need = int(math.floor(n / k)) + 1
    gam = math.log(n / k) / math.log(d_st) if d_st > 1 else 99
    print(f"  EXT12 frob12x{n_orbs} [[{n}, {k}, s={s:3d}]] | Stern (60x700) d_Z<={d_st:2d} (gamma={gam:.4f}) | GV d={d_gv} | need d>={d_need}", flush=True)
