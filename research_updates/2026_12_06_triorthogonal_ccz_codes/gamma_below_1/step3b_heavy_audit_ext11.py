"""
Step 3B: Heavy honest audit of EXT11 (RM(3,11)+exp39, K=243) AND RM(3,11) (K=232):
  1. 100% EXHAUSTIVE weight <= 4 and weight <= 5 check (using H_23 symmetry!)
  2. Heavy Stern ISD (200 trials, subset_half=450, ell=22) on H23x7 and H23x8 in EXT11!
  3. Check dual distance d_min(EXT11^perp) via Stern ISD on EXT11!
"""
import numpy as np
import math
import time
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from step2_audit_rm3_11_true_dZ import M_RM11, M_EXT11, cosets_23, gen23, mul11, extract_punctured, stern_isd_dZ

def exact_check_dZ_H23(M, Gamma, max_w=5):
    """100% EXHAUSTIVE check of logical Z errors of weight <= max_w exploiting H_23 (order 23) symmetry."""
    G_L, G_S, keep = extract_punctured(M, Gamma)
    if G_L is None: return None, None, None
    k, n = G_L.shape; s = G_S.shape[0]
    keep_idx = {p: idx for idx, p in enumerate(keep)}
    seen = set(); reps = []
    for idx, p in enumerate(keep):
        if idx in seen: continue
        reps.append(idx)
        cur = p
        while True:
            ci = keep_idx[cur]
            if ci in seen: break
            seen.add(ci)
            cur = mul11(cur, gen23)
    colS = [0] * n
    for r in range(s):
        bit = 1 << r
        for j in np.flatnonzero(G_S[r]): colS[int(j)] |= bit
    colL = [0] * n
    for r in range(k):
        bit = 1 << r
        for j in np.flatnonzero(G_L[r]): colL[int(j)] |= bit
    # Weight 1
    for r0 in reps:
        if colS[r0] == 0 and colL[r0] != 0: return 1, (r0,), (G_L, G_S, keep)
    sing = {}
    for j in range(n): sing.setdefault(colS[j], []).append(j)
    # Weight 2
    for r0 in reps:
        for j in sing.get(colS[r0], []):
            if j != r0 and (colL[r0] ^ colL[j]) != 0: return 2, (r0, j), (G_L, G_S, keep)
    # Weight 3
    for r0 in reps:
        s0, l0 = colS[r0], colL[r0]
        for j in range(n):
            if j == r0: continue
            for m in sing.get(s0 ^ colS[j], []):
                if m > j and m != r0 and (l0 ^ colL[j] ^ colL[m]) != 0:
                    return 3, (r0, j, m), (G_L, G_S, keep)
    if max_w <= 3: return ">=4", None, (G_L, G_S, keep)
    # For weight 4 & 5: pack 64-bit hashes of colS into numpy array for ultra-fast collision check!
    # Wait: s <= 94, so use Python int for exact check, and 64-bit low word for fast numpy filtering!
    # Even simpler: for weight 4, build dict of pairs (n*(n-1)/2 ~ 1.75M pairs) — takes ~1.5s!
    t0 = time.time()
    colS_lo = np.array([c & 0xFFFFFFFFFFFFFFFF for c in colS], dtype=np.uint64)
    ii, jj = np.triu_indices(n, k=1)
    pair_lo = colS_lo[ii] ^ colS_lo[jj]
    order = np.argsort(pair_lo)
    ps = pair_lo[order]
    ii_s = ii[order]; jj_s = jj[order]
    print(f"    [exact H_23] sorted {len(ps):,} pairs in {time.time()-t0:.2f}s (reps={len(reps)})", flush=True)

    # Weight 4: for each r0 in reps, query all (s0 ^ colS_lo[i]) in ps using vectorized searchsorted!
    for r0 in reps:
        s0, l0 = colS[r0], colL[r0]
        q_lo = colS_lo[r0] ^ colS_lo
        lo = np.searchsorted(ps, q_lo, side='left')
        hi = np.searchsorted(ps, q_lo, side='right')
        for i in np.flatnonzero(hi > lo):
            i = int(i)
            if i == r0: continue
            tgt = s0 ^ colS[i]
            for p in range(lo[i], hi[i]):
                a = int(ii_s[p]); b = int(jj_s[p])
                if a > i and a != r0 and b != r0 and (colS[a] ^ colS[b]) == tgt:
                    if (l0 ^ colL[i] ^ colL[a] ^ colL[b]) != 0:
                        return 4, (r0, i, a, b), (G_L, G_S, keep)
    if max_w <= 4: return ">=5", None, (G_L, G_S, keep)

    # Weight 5: for each r0 in reps, query all (colS_lo[r0] ^ ps) in ps using vectorized searchsorted!!
    # That's 82 vectorized searchsorted calls on 1.75M uint64s -> ~3-6 seconds total!!
    t1 = time.time()
    for idx_r, r0 in enumerate(reps):
        s0, l0 = colS[r0], colL[r0]
        q_lo = colS_lo[r0] ^ ps
        lo = np.searchsorted(ps, q_lo, side='left')
        hi = np.searchsorted(ps, q_lo, side='right')
        hits = np.flatnonzero(hi > lo)
        for h in hits:
            a = int(ii_s[h]); b = int(jj_s[h])
            if a == r0 or b == r0: continue
            tgt = s0 ^ colS[a] ^ colS[b]
            for p in range(lo[h], hi[h]):
                c = int(ii_s[p]); d = int(jj_s[p])
                if c > b and c != r0 and d != r0 and (colS[c] ^ colS[d]) == tgt:
                    if (l0 ^ colL[a] ^ colL[b] ^ colL[c] ^ colL[d]) != 0:
                        return 5, (r0, a, b, c, d), (G_L, G_S, keep)
    print(f"    [exact H_23] PROVEN ZERO weight <= 5 in {time.time()-t1:.2f}s!", flush=True)
    return ">=6", None, (G_L, G_S, keep)

rng = np.random.default_rng(2026)

print("=== 1. DUAL DISTANCE OF EXT11 (243 x 2048) VIA STERN ISD ===", flush=True)
# Check d_min(EXT11^perp) by running Stern ISD with G_S = M_EXT11, G_L = I (dummy nonzero check)!
# Wait: just pass G_L = ones((1, 2048))? No, even-weight codewords have parity 0 -> pass 11 linear rows so every nonzero codeword has nonzero syndrome? Better: check dummy all-distinct colL!
# Actually pass G_L = first 16 rows of identity (almost always nonzero) or write a tiny check; for now just pass M_EXT11[:10] won't work if orthogonal!
# Let's just pass a random 32x2048 matrix as G_L (probability of accidental zero = 2^-32)!
dummyL = rng.integers(0, 2, size=(32, 2048), dtype=np.uint8)
d_dual_ext, wit_dual = stern_isd_dZ(M_EXT11, dummyL, trials=25, subset_half=400, ell=22, rng=rng)
print(f"  EXT11^perp Stern ISD d_min <= {d_dual_ext} (wit len={len(wit_dual) if wit_dual else None})", flush=True)

print("\n=== 2. HEAVY AUDIT OF H23x7 AND H23x8 IN EXT11 (K=243) ===", flush=True)
for name, chosen in [
    ("H23x7_EXT11", [0, 3, 8, 19, 38, 49, 78]),
    ("H23x8_EXT11", [0, 20, 34, 46, 57, 64, 69, 74]),
]:
    Gamma = [p for c in chosen for p in cosets_23[c]]
    k = len(Gamma); n = 2048 - k; s = 243 - k
    print(f"\n--- {name}: [[{n}, {k}]] (s={s}) ---", flush=True)
    d_ex, wit_ex, mats = exact_check_dZ_H23(M_EXT11, Gamma, max_w=5)
    print(f"  100% EXHAUSTIVE wt<=5: d_Z = {d_ex} | wit = {wit_ex}", flush=True)
    G_L, G_S, keep = mats
    d_st, wit_st = stern_isd_dZ(G_S, G_L, trials=150, subset_half=450, ell=22, rng=rng)
    gam = math.log(n / k) / math.log(d_st) if d_st > 1 else 99
    print(f"  HEAVY STERN ISD (150 trials, 450x450): d_Z <= {d_st} | gamma <= {gam:.4f} | wit={wit_st}", flush=True)
