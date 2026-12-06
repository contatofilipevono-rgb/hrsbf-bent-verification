"""
Step 4: ATTACK gamma < 1.000 WITH 100% EXHAUSTIVE CERTIFICATION ON THE NEW
[N=256, K=69] 8-DIVISIBLE CYCLIC CODE (coset reps [7, 11, 13, 29, 37, 43, 59, 119, 127])!!

WAIT: First check the EXACT dual distance d_min(C^perp) of this [256, 69] code!
Then test puncturing at:
  1. H_15 cosets (3 cosets: k=45, n=211, s=24 -> d_Z=5 gives gamma=0.960 < 1!)
  2. H_17 cosets (2 cosets: k=34, n=222, s=35 -> d_Z=7 gives gamma=0.964 < 1!;
                  3 cosets: k=51, n=205, s=18 -> d_Z=5 gives gamma=0.864 < 1!)
  3. H_5 cosets (8, 9, 10 cosets: k=40, 45, 50)
  4. Random & greedy point-by-point growth with 100% EXHAUSTIVE exact d_Z check!
"""
import numpy as np
import math
import time

MOD8 = (1 << 8) | (1 << 4) | (1 << 3) | (1 << 2) | 1
def mul8(a, b):
    res = 0
    while b:
        if b & 1: res ^= a
        a <<= 1
        if a & 256: a ^= MOD8
        b >>= 1
    return res

pows8 = [1] * 255
for i in range(1, 255): pows8[i] = mul8(pows8[i - 1], 2)
log8 = {v: i for i, v in enumerate(pows8)}
def pow8(x, e): return 0 if x == 0 else pows8[(log8[x] * e) % 255]
def tr8(x, d):
    s = 0; cur = x
    for _ in range(d): s ^= cur; cur = mul8(cur, cur)
    return s & 1

# Build the [256, 69] 8-divisible cyclic code!
reps8 = [7, 11, 13, 29, 37, 43, 59, 119, 127]
rows = [np.ones(256, dtype=np.uint8)]
for e in reps8:
    # orbit size
    orb = set(); cur = e
    while cur not in orb: orb.add(cur); cur = (cur * 2) % 255
    d = len(orb)
    step = 255 // ((1 << d) - 1)
    for j in range(d):
        a = pows8[(j * step) % 255]
        rows.append(np.array([tr8(mul8(a, pow8(x, e)), d) for x in range(256)], dtype=np.uint8))
M256 = np.vstack(rows)
assert M256.shape == (69, 256)

# Also check its dual distance d_min(M256^perp) EXACTLY up to weight 6 (using cyclic symmetry on 1..255 + {0})!
def exact_min_wt_ker(H, max_w=6, sym_reps=None):
    """Exact exhaustive minimum weight of ker(H) up to max_w (for ANY H with s <= 64? Works for any s!)."""
    s, n = H.shape
    colH = [0] * n
    for r in range(s):
        bit = 1 << r
        for j in np.flatnonzero(H[r]): colH[int(j)] |= bit
    if sym_reps is None: sym_reps = list(range(n))
    # w=1
    for r0 in sym_reps:
        if colH[r0] == 0: return 1, (r0,)
    sing = {}
    for j in range(n): sing.setdefault(colH[j], []).append(j)
    # w=2
    for r0 in sym_reps:
        for j in sing.get(colH[r0], []):
            if j != r0: return 2, (r0, j)
    # w=3
    for r0 in sym_reps:
        s0 = colH[r0]
        for j in range(n):
            if j == r0: continue
            for m in sing.get(s0 ^ colH[j], []):
                if m > j and m != r0: return 3, (r0, j, m)
    if max_w <= 3: return ">=4", None
    pairs = {}
    for i in range(n):
        si = colH[i]
        for j in range(i + 1, n):
            pairs.setdefault(si ^ colH[j], []).append((i, j))
    # w=4
    for r0 in sym_reps:
        s0 = colH[r0]
        for i in range(n):
            if i == r0: continue
            for a, b in pairs.get(s0 ^ colH[i], ()):
                if a > i and a != r0 and b != r0: return 4, (r0, i, a, b)
    if max_w <= 4: return ">=5", None
    # w=5
    for r0 in sym_reps:
        s0 = colH[r0]
        for sc, plist in pairs.items():
            qlist = pairs.get(s0 ^ sc)
            if qlist is None: continue
            for i, j in plist:
                if i == r0 or j == r0: continue
                for a, b in qlist:
                    if a > j and a != r0 and b != r0: return 5, (r0, i, j, a, b)
    if max_w <= 5: return ">=6", None
    # w=6: split 6 = 1(r0) + 1(i) + 2 + 2
    for r0 in sym_reps:
        s0 = colH[r0]
        for i in range(n):
            if i == r0: continue
            s0i = s0 ^ colH[i]
            for sc, plist in pairs.items():
                qlist = pairs.get(s0i ^ sc)
                if qlist is None: continue
                for a, b in plist:
                    if a <= i or a == r0 or b == r0: continue
                    for c, d in qlist:
                        if c > b and c != r0 and d != r0:
                            return 6, (r0, i, a, b, c, d)
    return ">=7", None

print("=== 0. EXACT DUAL DISTANCE OF [256, 69] 8-DIVISIBLE CYCLIC CODE ===", flush=True)
# Cyclic symmetry on 1..255 means only 2 orbit reps: 0 and 1!
d_dual, wit_dual = exact_min_wt_ker(M256, max_w=6, sym_reps=[0, 1])
print(f"  d_min(M256^perp) = {d_dual} | wit = {wit_dual}", flush=True)

def extract_punctured(M, Gamma):
    K, N = M.shape; k = len(Gamma)
    Gamma_set = set(Gamma)
    keep = [p for p in range(N) if p not in Gamma_set]
    A_gam = M[:, Gamma].copy(); A_kep = M[:, keep].copy()
    r = 0
    for c in range(k):
        piv = next((i for i in range(r, K) if A_gam[i, c]), None)
        if piv is None: return None, None, keep
        if piv != r:
            A_gam[[r, piv]] = A_gam[[piv, r]]
            A_kep[[r, piv]] = A_kep[[piv, r]]
        mask = A_gam[:, c] == 1; mask[r] = False
        A_gam[mask] ^= A_gam[r]; A_kep[mask] ^= A_kep[r]; r += 1
    return A_kep[:k], A_kep[k:], keep

def exact_dZ(G_S, G_L, max_w=5, sym_reps=None):
    """100% EXHAUSTIVE exact d_Z check (checks BOTH G_S e = 0 AND G_L e != 0!)."""
    s, n = G_S.shape; k = G_L.shape[0]
    colS = [0] * n
    for r in range(s):
        bit = 1 << r
        for j in np.flatnonzero(G_S[r]): colS[int(j)] |= bit
    colL = [0] * n
    for r in range(k):
        bit = 1 << r
        for j in np.flatnonzero(G_L[r]): colL[int(j)] |= bit
    if sym_reps is None: sym_reps = list(range(n))
    for r0 in sym_reps:
        if colS[r0] == 0 and colL[r0] != 0: return 1, (r0,)
    sing = {}
    for j in range(n): sing.setdefault(colS[j], []).append(j)
    for r0 in sym_reps:
        for j in sing.get(colS[r0], []):
            if j != r0 and (colL[r0] ^ colL[j]) != 0: return 2, (r0, j)
    for r0 in sym_reps:
        s0, l0 = colS[r0], colL[r0]
        for j in range(n):
            if j == r0: continue
            for m in sing.get(s0 ^ colS[j], []):
                if m > j and m != r0 and (l0 ^ colL[j] ^ colL[m]) != 0: return 3, (r0, j, m)
    if max_w <= 3: return ">=4", None
    pairs = {}
    for i in range(n):
        si = colS[i]
        for j in range(i + 1, n):
            pairs.setdefault(si ^ colS[j], []).append((i, j))
    for r0 in sym_reps:
        s0, l0 = colS[r0], colL[r0]
        for i in range(n):
            if i == r0: continue
            for a, b in pairs.get(s0 ^ colS[i], ()):
                if a > i and a != r0 and b != r0 and (l0 ^ colL[i] ^ colL[a] ^ colL[b]) != 0:
                    return 4, (r0, i, a, b)
    if max_w <= 4: return ">=5", None
    for r0 in sym_reps:
        s0, l0 = colS[r0], colL[r0]
        for sc, plist in pairs.items():
            qlist = pairs.get(s0 ^ sc)
            if qlist is None: continue
            for i, j in plist:
                if i == r0 or j == r0: continue
                lij = l0 ^ colL[i] ^ colL[j]
                for a, b in qlist:
                    if a > j and a != r0 and b != r0 and (lij ^ colL[a] ^ colL[b]) != 0:
                        return 5, (r0, i, j, a, b)
    if max_w <= 5: return ">=6", None
    for r0 in sym_reps:
        s0, l0 = colS[r0], colL[r0]
        for i in range(n):
            if i == r0: continue
            s0i = s0 ^ colS[i]; l0i = l0 ^ colL[i]
            for sc, plist in pairs.items():
                qlist = pairs.get(s0i ^ sc)
                if qlist is None: continue
                for a, b in plist:
                    if a <= i or a == r0 or b == r0: continue
                    lab = l0i ^ colL[a] ^ colL[b]
                    for c, d in qlist:
                        if c > b and c != r0 and d != r0 and (lab ^ colL[c] ^ colL[d]) != 0:
                            return 6, (r0, i, a, b, c, d)
    return ">=7", None

# Also inspect ALL maximal/near-maximal 8-divisible cyclic codes of length 256? Wait: first test this [256, 69]!
cosets_15 = [[pows8[(c + 17 * t) % 255] for t in range(15)] for c in range(17)]
cosets_17 = [[pows8[(c + 15 * t) % 255] for t in range(17)] for c in range(15)]
cosets_5  = [[pows8[(c + 51 * t) % 255] for t in range(5)]  for c in range(51)]

print("\n=== 1. TEST H_15 (3 cosets: k=45, n=211, s=24) & H_17 (2 cosets: k=34, s=35) ===", flush=True)
from itertools import combinations
for c1, c2 in combinations(range(1, 17), 2):
    Gamma = cosets_15[0] + cosets_15[c1] + cosets_15[c2]
    G_L, G_S, keep = extract_punctured(M256, Gamma)
    if G_L is None: continue
    # H_15 reps
    keep_idx = {p: i for i, p in enumerate(keep)}
    seen = set(); reps = []
    for i, p in enumerate(keep):
        if i in seen: continue
        reps.append(i); cur = p
        while cur in keep_idx and keep_idx[cur] not in seen:
            seen.add(keep_idx[cur]); cur = mul8(cur, pows8[17])
    dZ, wit = exact_dZ(G_S, G_L, max_w=4, sym_reps=reps)
    if dZ == ">=5":
        dZ5, wit5 = exact_dZ(G_S, G_L, max_w=5, sym_reps=reps)
        print(f"  [H_15 {{0,{c1},{c2}}}] [[211, 45, EXACT d_Z={dZ5}]] | gamma <= {math.log(211/45)/math.log(5):.4f}!!", flush=True)

for c1 in range(1, 15):
    Gamma = cosets_17[0] + cosets_17[c1]
    G_L, G_S, keep = extract_punctured(M256, Gamma)
    if G_L is None:
        print(f"  H_17 {{0,{c1}}}: rank def", flush=True); continue
    keep_idx = {p: i for i, p in enumerate(keep)}
    seen = set(); reps = []
    for i, p in enumerate(keep):
        if i in seen: continue
        reps.append(i); cur = p
        while cur in keep_idx and keep_idx[cur] not in seen:
            seen.add(keep_idx[cur]); cur = mul8(cur, pows8[15])
    dZ, wit = exact_dZ(G_S, G_L, max_w=5, sym_reps=reps)
    print(f"  [H_17 {{0,{c1:2d}}}] [[222, 34, EXACT d_Z={dZ}]] | wit={wit}", flush=True)

print("\n=== 2. TEST RANDOM PUNCTURINGS OF [256, 69] AT k = 37, 40, 44, 46, 48 ===", flush=True)
rng = np.random.default_rng(2026)
for k, mw in [(37, 5), (40, 5), (44, 4), (46, 4), (48, 4)]:
    n = 256 - k; s = 69 - k
    best = (0, None, None)
    for trial in range(40):
        Gamma = sorted(int(x) for x in rng.choice(256, size=k, replace=False))
        G_L, G_S, keep = extract_punctured(M256, Gamma)
        if G_L is None: continue
        # Fast exact wt <= mw
        dZ, wit = exact_dZ(G_S, G_L, max_w=mw)
        val = (mw + 1) if isinstance(dZ, str) else dZ
        if val > best[0]:
            best = (val, dZ, Gamma)
            if isinstance(dZ, str):
                gam = math.log(n / k) / math.log(mw + 1)
                print(f"  *** HIT!! k={k}, n={n}, s={s}: EXACT PROVEN d_Z {dZ} -> gamma <= {gam:.4f}!! (trial {trial}) ***", flush=True)
                break
    if not isinstance(best[1], str):
        print(f"  k={k}, n={n}, s={s}: best exact d_Z = {best[1]} over 40 random trials", flush=True)
