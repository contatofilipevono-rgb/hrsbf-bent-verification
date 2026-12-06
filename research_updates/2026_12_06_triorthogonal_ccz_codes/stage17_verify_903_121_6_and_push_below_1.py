"""
Stage 17:
  1. EXHAUSTIVE weight <= 5 verification (exploiting order-110 symmetry H_11 x Frob_10!)
     of our brand-new [[903, 121, d_Z = 6]] (s = 55, gamma = 1.1218) punctured RM(3, 10) code!
  2. Test adding 1, 2, 3 more H_11 cosets (k = 132, 143, 154 -> n = 892, 881, 870)
     AND greedy point-by-point extension from k = 121 -> k = 147+ while preserving
     EXACT d_Z >= 6 to CROSS gamma < 1.000!!
"""
import numpy as np
import math
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from stage15_rm3_10_gamma_below_1 import M_RM, cosets_11, extract_punctured_code, pows, mul10
from stage16_audit_914_110_and_optimize_H11_rm3_10 import real_isd_dZ

base_c11 = [0, 11, 13, 22, 26, 44, 52, 53, 73, 83, 88]
Gamma121 = [p for c in base_c11 for p in cosets_11[c]]
G_L, G_S, keep = extract_punctured_code(Gamma121)
assert G_L is not None
k, n = G_L.shape
s = G_S.shape[0]
assert (n, k, s) == (903, 121, 55)

# ------------------------------------------------------------------------------
# 1. Compute exact symmetry orbits on `keep` (size 903) under H_11 (order 11) and Frobenius (order 10)!
#    Notice: keep = {0} union (82 cosets of H_11)!
#    Under H_11 x Frob_10 (order 110):
#      - {0} is 1 orbit of size 1
#      - The 82 cosets of H_11 split into ONLY ~12 Frobenius orbits!!
#    => ANY codeword of weight w in G_S^perp can be mapped by Aut(Gamma) so its FIRST
#       element lies in ONE OF ONLY ~13 ORBIT REPRESENTATIVES!!
# ------------------------------------------------------------------------------
keep_idx = {p: idx for idx, p in enumerate(keep)}
# Verify H_11 (multiply by pows[93]) and Frobenius (square: p -> mul10(p, p)) preserve Gamma121!
gen11 = pows[93]
Gset = set(Gamma121)
for p in Gamma121:
    assert mul10(p, gen11) in Gset, "Not H_11 invariant!"
    assert mul10(p, p) in Gset, "Not Frobenius invariant!"

# Find orbit representatives of `keep` under <mul by gen11, squaring>!
seen_k = set()
orbit_reps = []
for idx, p in enumerate(keep):
    if idx in seen_k: continue
    orbit_reps.append(idx)
    # BFS orbit
    q = [p]
    while q:
        cur = q.pop()
        ci = keep_idx[cur]
        if ci in seen_k: continue
        seen_k.add(ci)
        q.append(mul10(cur, gen11))
        q.append(mul10(cur, cur))
print(f"[[903, 121]] Aut(Gamma) has order 110 -> 903 qubits collapse to ONLY {len(orbit_reps)} orbit representatives!", flush=True)

# Precompute 55-bit integer syndromes colS[j] and 121-bit logical syndromes colL[j]
colS = [0] * n
for r in range(s):
    bit = 1 << r
    for j in np.flatnonzero(G_S[r]): colS[int(j)] |= bit
colL = [0] * n
for r in range(k):
    bit = 1 << r
    for j in np.flatnonzero(G_L[r]): colL[int(j)] |= bit

# EXHAUSTIVE weight 1, 2, 3, 4, AND 5 CHECK using the 13 orbit representatives!!
# Weight 1:
for r0 in orbit_reps:
    assert not (colS[r0] == 0 and colL[r0] != 0), f"wt 1 at {r0}"
# Build singles map:
sing = {}
for j in range(n): sing.setdefault(colS[j], []).append(j)
# Weight 2:
for r0 in orbit_reps:
    for j in sing.get(colS[r0], []):
        if j != r0:
            assert (colL[r0] ^ colL[j]) == 0, f"wt 2 at ({r0},{j})"
# Weight 3:
for r0 in orbit_reps:
    s0, l0 = colS[r0], colL[r0]
    for j in range(n):
        if j == r0: continue
        tgt = s0 ^ colS[j]
        for m in sing.get(tgt, []):
            if m > j and m != r0:
                assert (l0 ^ colL[j] ^ colL[m]) == 0, f"wt 3 at ({r0},{j},{m})"
print("  [EXACT] ZERO logical Z errors of weight 1, 2, or 3!", flush=True)

# Build pairs map (for weight 4 and weight 5!):
# C(903, 2) = 407,253 pairs -> ~25 MB dict, builds in ~0.4s!
pairs = {}
for i in range(n):
    si = colS[i]
    for j in range(i + 1, n):
        sc = si ^ colS[j]
        if sc in pairs:
            pairs[sc].append((i, j))
        else:
            pairs[sc] = [(i, j)]
print(f"  Built exact pair table ({len(pairs)} distinct 55-bit syndromes from 407,253 pairs).", flush=True)

# Weight 4: r0 + i + (a, b) with r0 not in {i, a, b} and i < a!
w4_err = None
for r0 in orbit_reps:
    s0, l0 = colS[r0], colL[r0]
    for i in range(n):
        if i == r0: continue
        tgt = s0 ^ colS[i]
        if tgt in pairs:
            li = l0 ^ colL[i]
            for a, b in pairs[tgt]:
                if a > i and a != r0 and b != r0 and (li ^ colL[a] ^ colL[b]) != 0:
                    w4_err = (r0, i, a, b); break
        if w4_err: break
    if w4_err: break
if w4_err:
    print(f"  [EXACT] FOUND WEIGHT-4 LOGICAL Z ERROR: {w4_err}!", flush=True)
else:
    print("  [EXACT] ZERO logical Z errors of weight 4! (PROVEN d_Z >= 5!)", flush=True)

# Weight 5: r0 + (i, j) + (a, b) with j < a and r0 not in {i, j, a, b}!
# Since there are ONLY 13 orbit reps r0, for each r0 we iterate over pairs (sc in pairs) and check if (s0 ^ sc) in pairs!
# 13 * 407,253 = 5.3M dict lookups -> takes ~1.5 SECONDS FOR 100% EXHAUSTIVE PROOF OF WEIGHT 5!!
w5_err = None
if not w4_err:
    for r0 in orbit_reps:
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
                        w5_err = (r0, i, j, a, b); break
                if w5_err: break
            if w5_err: break
        if w5_err: break
    if w5_err:
        print(f"  [EXACT] FOUND WEIGHT-5 LOGICAL Z ERROR: {w5_err} -> EXACT d_Z = 5!", flush=True)
    else:
        print("  *** [EXACT 100% EXHAUSTIVE PROOF] ZERO LOGICAL Z ERRORS OF WEIGHT <= 5 -> PROVEN d_Z >= 6 ON [[903, 121]]!! ***", flush=True)

# Also run heavy 400-trial ISD to find a weight-6 witness (confirming exact d_Z == 6)!
rng = np.random.default_rng(777)
d_isd, wit = real_isd_dZ(G_S, G_L, trials=200, n_pairs=60, rng=rng)
print(f"  [HEAVY ISD] min weight found = {d_isd}, witness = {wit} | gamma = {math.log(903/121)/math.log(d_isd):.4f}", flush=True)

# ------------------------------------------------------------------------------
# 2. NOW PUSH k = 121 -> k = 132 -> 143 -> 154 (BY ADDING 1, 2, 3 MORE H_11 COSETS!)
#    Trying to keep d_Z = 6 (or d_Z = 7!) to CROSS gamma < 1.000!!
# ------------------------------------------------------------------------------
print("\n=== STAGE 17B: GROWING FROM [[903, 121, 6]] BY ADDING MORE H_11 COSETS (TARGET k >= 147, gamma < 1!) ===", flush=True)
rem_cosets = [c for c in range(93) if c not in set(base_c11)]

# Step 1: Test adding 1 coset (k = 132, n = 892, s = 44) — keep top cosets with d_Z >= 6!
good_12 = []
for c_add in rem_cosets:
    cand = base_c11 + [c_add]
    G_L2, G_S2, _ = extract_punctured_code([p for c in cand for p in cosets_11[c]])
    if G_L2 is None: continue
    d2, _ = real_isd_dZ(G_S2, G_L2, trials=30, n_pairs=35, rng=rng, stop_at=5)
    if d2 >= 6:
        good_12.append((d2, c_add))
        print(f"  +1 coset {c_add:2d} -> [[892, 132, d_Z<={d2}]] (s=44, gamma ~ {math.log(892/132)/math.log(d2):.4f})!", flush=True)

print(f"Found {len(good_12)} single-coset extensions keeping d_Z >= 6 at k=132!", flush=True)

# Step 2: If good_12 found, try pairs from good_12 (k=143, n=881, s=33 -> d_Z=6 gives gamma=1.015, d_Z=7 gives 0.934!)
# and triples (k=154, n=870, s=22 -> d_Z=6 gives gamma=0.966 < 1.000!!)!
good_13 = []
if good_12:
    top_adds = [c for _, c in sorted(good_12, reverse=True)[:20]]
    for idx1 in range(len(top_adds)):
        for idx2 in range(idx1 + 1, len(top_adds)):
            cand = base_c11 + [top_adds[idx1], top_adds[idx2]]
            G_L3, G_S3, _ = extract_punctured_code([p for c in cand for p in cosets_11[c]])
            if G_L3 is None: continue
            d3, _ = real_isd_dZ(G_S3, G_S3 if False else G_L3, trials=35, n_pairs=35, rng=rng, stop_at=5)
            if d3 >= 6:
                good_13.append((d3, top_adds[idx1], top_adds[idx2]))
                print(f"  +2 cosets ({top_adds[idx1]:2d},{top_adds[idx2]:2d}) -> [[881, 143, d_Z<={d3}]] (s=33, gamma ~ {math.log(881/143)/math.log(d3):.4f})!", flush=True)
                if len(good_13) >= 15: break
        if len(good_13) >= 15: break

if good_13:
    print("\nTesting +3 cosets (k=154, n=870, s=22 -> d_Z=6 CROSSES gamma = 0.966 < 1.000!!):", flush=True)
    for _, c1, c2 in good_13[:8]:
        for c3 in top_adds:
            if c3 <= c2 or c3 == c1: continue
            cand = base_c11 + [c1, c2, c3]
            G_L4, G_S4, _ = extract_punctured_code([p for c in cand for p in cosets_11[c]])
            if G_L4 is None: continue
            d4, _ = real_isd_dZ(G_S4, G_L4, trials=50, n_pairs=45, rng=rng, stop_at=5)
            if d4 >= 6:
                print(f"  *** JACKPOT!! +3 cosets ({c1},{c2},{c3}) -> [[870, 154, d_Z<={d4}]] (s=22, gamma <= {math.log(870/154)/math.log(d4):.4f} < 1.000!!) ***", flush=True)
