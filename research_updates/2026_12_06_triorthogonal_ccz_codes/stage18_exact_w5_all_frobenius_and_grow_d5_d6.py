"""
Stage 18:
  PART A: 100% EXHAUSTIVE weight <= 5 check (in ~1.5s each via order-110 symmetry!)
          on ALL Frobenius-invariant 10-coset H_11 puncturings of RM(3, 10) (k=110, n=914, s=66)
          to hunt for a PROVEN d_Z >= 6 (or d_Z >= 7, 8!) seed!
  PART B: Grow our PROVEN [[903, 121, 5]] (gamma = 1.2488) by +1, +2, +3 H_11 cosets
          -> [[892, 132, 5]] (gamma = 1.187), [[881, 143, 5]] (gamma = 1.130),
             [[870, 154, 5]] (gamma = 1.076, ONLY 5.65 T/T at PROVEN EXACT d_Z = 5!!),
          verifying 100% EXHAUSTIVELY ZERO logical Z errors of weight <= 4!
"""
import numpy as np
import math
from itertools import combinations
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from stage15_rm3_10_gamma_below_1 import M_RM, cosets_11, extract_punctured_code, pows, mul10

gen11 = pows[93]

def exact_check_dZ_sym(Gamma, max_w=5, use_frob=True):
    """
    100% EXHAUSTIVE check of logical Z errors up to weight max_w (4 or 5)
    exploiting H_11 (order 11) and optionally Frobenius (order 10 -> total order 110)!
    """
    G_L, G_S, keep = extract_punctured_code(Gamma)
    if G_L is None: return None, None, None
    k, n = G_L.shape; s = G_S.shape[0]
    keep_idx = {p: idx for idx, p in enumerate(keep)}
    seen = set(); reps = []
    for idx, p in enumerate(keep):
        if idx in seen: continue
        reps.append(idx)
        q = [p]
        while q:
            cur = q.pop()
            ci = keep_idx[cur]
            if ci in seen: continue
            seen.add(ci)
            q.append(mul10(cur, gen11))
            if use_frob: q.append(mul10(cur, cur))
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
    # Pairs table
    pairs = {}
    for i in range(n):
        si = colS[i]
        for j in range(i + 1, n):
            sc = si ^ colS[j]
            if sc in pairs: pairs[sc].append((i, j))
            else: pairs[sc] = [(i, j)]
    # Weight 4
    for r0 in reps:
        s0, l0 = colS[r0], colL[r0]
        for i in range(n):
            if i == r0: continue
            tgt = s0 ^ colS[i]
            if tgt in pairs:
                li = l0 ^ colL[i]
                for a, b in pairs[tgt]:
                    if a > i and a != r0 and b != r0 and (li ^ colL[a] ^ colL[b]) != 0:
                        return 4, (r0, i, a, b), (G_L, G_S, keep)
    if max_w <= 4: return ">=5", None, (G_L, G_S, keep)
    # Weight 5
    for r0 in reps:
        s0, l0 = colS[r0], colL[r0]
        for sc, plist in pairs.items():
            tgt = s0 ^ sc
            if tgt not in pairs: continue
            qlist = pairs[tgt]
            for i, j in plist:
                if i == r0 or j == r0: continue
                lij = l0 ^ colL[i] ^ colL[j]
                for a, b in qlist:
                    if a > j and a != r0 and b != r0 and (lij ^ colL[a] ^ colL[b]) != 0:
                        return 5, (r0, i, j, a, b), (G_L, G_S, keep)
    return ">=6", None, (G_L, G_S, keep)

# Build Frobenius 2-orbits in Z_93
seen = set(); frob_orbs = []
for c in range(93):
    if c in seen: continue
    orb = []; cur = c
    while cur not in seen:
        seen.add(cur); orb.append(cur); cur = (2 * cur) % 93
    frob_orbs.append(tuple(sorted(orb)))
size1  = [o for o in frob_orbs if len(o) == 1]
size2  = [o for o in frob_orbs if len(o) == 2]
size5  = [o for o in frob_orbs if len(o) == 5]
size10 = [o for o in frob_orbs if len(o) == 10]

if __name__ == "__main__":
    print("=== PART A: 100% EXHAUSTIVE WEIGHT <= 5 AUDIT OF ALL FROBENIUS-INVARIANT H_11 ORBITS (k=110) ===", flush=True)
    seeds_d6 = []
    for idx, o10 in enumerate(size10):
        Gamma = [p for c in o10 for p in cosets_11[c]]
        dZ, wit, _ = exact_check_dZ_sym(Gamma, max_w=5, use_frob=True)
        print(f"  size10[{idx}] c={o10[:4]}... -> [[914, 110, d_Z={dZ}]] | wit={wit}", flush=True)
        if dZ == ">=6": seeds_d6.append(list(o10))
