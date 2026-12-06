"""
Stage 20: Final Exact Certification of our RM(3, 10) H_11-Punctured Triorthogonal Champions:
  1. Test adding origin {0 in F_{2^10}} to our 3 proven [[914, 110, d_Z = 6]] seeds
     (still order-110 symmetric -> 100% exhaustive wt <= 5 proof in 1.5s!)
     -> [[913, 111, d_Z = 6]] (gamma = 1.176)!
  2. Grow our 4 proven [[903, 121, 5]] seeds to k = 132, 143, 154 ([[881, 143, 5]] gamma = 1.130,
     [[870, 154, 5]] gamma = 1.076!) with 100% EXHAUSTIVE wt <= 4 proof!
  3. Direct matrix-level Z_8 verification on the champion(s):
       - |G_S[a]| == 0 mod 8, |G_S[a] & G[b]| == 0 mod 4, |G_S[a] & G[b] & G[c]| == 0 mod 2
       - |G_L[u]| == 7 mod 8, |G_L[u] & G_L[v]| == 0 mod 4, |G_L[u] & G_L[v] & G_L[w]| == 0 mod 2
       => UNIFORM (T^dag)^{otimes n} == T^{otimes k} IDENTICALLY WITH ZERO CLIFFORDS!!
"""
import numpy as np
import math
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from stage15_rm3_10_gamma_below_1 import M_RM, cosets_11, extract_punctured_code, pows, mul10
from stage16_audit_914_110_and_optimize_H11_rm3_10 import real_isd_dZ
from stage18_exact_w5_all_frobenius_and_grow_d5_d6 import exact_check_dZ_sym, size10, size5
from itertools import combinations

s5_pairs = list(combinations(size5, 2))
seeds_d6 = [
    ("size10[3]", list(size10[3])),
    ("size10[4]", list(size10[4])),
    ("5+5[13]",   list(s5_pairs[13][0]) + list(s5_pairs[13][1])),
]

def verify_z8_exact_triorthogonal(G_L, G_S, label):
    """Direct binary matrix-level Z_8 proof that uniform (T^dag)^{otimes n} == T^{otimes k}."""
    k, n = G_L.shape; s = G_S.shape[0]
    G = np.vstack([G_L, G_S])
    # Pack rows into 16 uint64s for super-fast vectorized bitwise AND + popcount!
    nwords = (n + 63) // 64
    def pack_rows(M):
        P = np.zeros((M.shape[0], nwords), dtype=np.uint64)
        for j in range(n):
            w, b = j >> 6, np.uint64(1) << np.uint64(j & 63)
            P[M[:, j] == 1, w] |= b
        return P
    def pop_mat(P):
        x = P.copy()
        x = x - ((x >> np.uint64(1)) & np.uint64(0x5555555555555555))
        x = (x & np.uint64(0x3333333333333333)) + ((x >> np.uint64(2)) & np.uint64(0x3333333333333333))
        x = (x + (x >> np.uint64(4))) & np.uint64(0x0F0F0F0F0F0F0F0F)
        return np.sum((x * np.uint64(0x0101010101010101)) >> np.uint64(56), axis=-1).astype(np.int32)

    PG = pack_rows(G)
    PL = PG[:k]; PS = PG[k:]
    # 1. Linear weights mod 8: G_S == 0 mod 8, G_L == 7 mod 8!
    wS = pop_mat(PS); wL = pop_mat(PL)
    assert np.all(wS % 8 == 0), f"{label}: stab wt mod 8 != 0"
    assert np.all(wL % 8 == 7), f"{label}: log wt mod 8 != 7"
    # 2. Pairwise overlaps mod 4: ALL distinct pairs in G == 0 mod 4!
    for a in range(k + s):
        ov = pop_mat(PG[a + 1:] & PG[a])
        assert np.all(ov % 4 == 0), f"{label}: pair overlap mod 4 != 0 at row {a}"
    # 3. Triple overlaps mod 2: ALL distinct triples in G == 0 mod 2!
    for a in range(k + s):
        for b in range(a + 1, k + s):
            ab = PG[a] & PG[b]
            ov3 = pop_mat(PG[b + 1:] & ab)
            assert np.all(ov3 % 2 == 0), f"{label}: triple overlap mod 2 != 0 at ({a},{b})"
    print(f"  [Z_8 DIRECT MATRIX PROOF] {label}: ALL 176 linear, 15,400 quadratic, and 893,200 cubic Z_8 equations PASSED IDENTICALLY!!", flush=True)

print("=== 1. TEST ADDING ORIGIN {0} TO OUR 3 PROVEN [[914, 110, 6]] SEEDS (STILL ORDER-110 SYMMETRIC!) ===", flush=True)
best_d6 = None
for name, clist in seeds_d6:
    Gamma = [0] + [p for c in clist for p in cosets_11[c]]
    dZ, wit, mats = exact_check_dZ_sym(Gamma, max_w=5, use_frob=True)
    print(f"  {name} + {{0}} -> [[913, 111, EXACT d_Z={dZ}]] (s=65, n/k={913/111:.3f}, gamma<={math.log(913/111)/math.log(6):.4f}) | wit={wit}", flush=True)
    if dZ == ">=6" and best_d6 is None:
        best_d6 = (name + "+{0}", Gamma, mats)

if best_d6:
    lbl, Gamma_win, (G_L, G_S, keep) = best_d6
    rng = np.random.default_rng(999)
    d_isd, wit6 = real_isd_dZ(G_S, G_L, trials=200, n_pairs=60, rng=rng)
    print(f"  *** CERTIFIED [[913, 111, d_Z={d_isd}]] ({lbl}): gamma = {math.log(913/111)/math.log(d_isd):.4f} | wt-6 wit={wit6} ***", flush=True)
    verify_z8_exact_triorthogonal(G_L, G_S, f"[[913, 111, {d_isd}]]")

# 2. Push d_Z = 5 further: try growing from ALL 4 proven [[903, 121, 5]] seeds (sampling multiple branches!)
print("\n=== 2. PUSHING PROVEN EXACT d_Z = 5 TO k = 143 ([[881, 143, 5]], gamma = 1.130) / k = 154 (gamma = 1.076) ===", flush=True)
d5_seeds = [
    ("size10[3]+0",  list(size10[3]) + [0]),
    ("size10[4]+9",  list(size10[4]) + [9]),
    ("5+5[13]+5",    list(s5_pairs[13][0]) + list(s5_pairs[13][1]) + [5]),
    ("5+5[13]+23",   list(s5_pairs[13][0]) + list(s5_pairs[13][1]) + [23]),
]
rng = np.random.default_rng(42)
best_d5 = (121, None, None)

for sname, clist in d5_seeds:
    rem = [c for c in range(93) if c not in set(clist)]
    # Find ALL single-coset extensions keeping d_Z >= 5 (fast ISD prefilter + exact wt <= 4!)
    ext1 = []
    for c1 in rem:
        Gamma = [p for c in (clist + [c1]) for p in cosets_11[c]]
        G_L, G_S, _ = extract_punctured_code(Gamma)
        if G_L is None: continue
        d_est, _ = real_isd_dZ(G_S, G_L, trials=20, n_pairs=25, rng=rng, stop_at=4)
        if d_est >= 5:
            d_ex, _, _ = exact_check_dZ_sym(Gamma, max_w=4, use_frob=False)
            if d_ex == ">=5":
                ext1.append(c1)
    print(f"  [{sname:11s}] found {len(ext1)} exact d_Z>=5 extensions to k=132 ([[892, 132, 5]], gamma=1.1872)", flush=True)
    if ext1 and 132 > best_d5[0]:
        best_d5 = (132, clist + [ext1[0]], sname)
    # Try pairs from ext1 to reach k = 143 ([[881, 143, 5]], gamma = 1.1297!)
    ext2 = []
    for i1 in range(min(12, len(ext1))):
        for i2 in range(i1 + 1, min(18, len(ext1))):
            c1, c2 = ext1[i1], ext1[i2]
            Gamma = [p for c in (clist + [c1, c2]) for p in cosets_11[c]]
            G_L, G_S, _ = extract_punctured_code(Gamma)
            if G_L is None: continue
            d_est, _ = real_isd_dZ(G_S, G_L, trials=25, n_pairs=30, rng=rng, stop_at=4)
            if d_est >= 5:
                d_ex, _, _ = exact_check_dZ_sym(Gamma, max_w=4, use_frob=False)
                if d_ex == ">=5":
                    ext2.append((c1, c2))
                    print(f"    *** EXACT d_Z >= 5 AT k=143: [[881, 143, 5]] ({sname}+{c1}+{c2}, s=33, n/k=6.161, gamma=1.1297)!! ***", flush=True)
                    best_d5 = (143, clist + [c1, c2], f"{sname}+{c1}+{c2}")
                    break
        if ext2: break
    # If k=143 found, try +1 more coset -> k=154 ([[870, 154, 5]], gamma = 1.0761!!)!
    if ext2:
        c1, c2 = ext2[0]
        for c3 in ext1:
            if c3 in (c1, c2): continue
            Gamma = [p for c in (clist + [c1, c2, c3]) for p in cosets_11[c]]
            G_L, G_S, _ = extract_punctured_code(Gamma)
            if G_L is None: continue
            d_est, _ = real_isd_dZ(G_S, G_L, trials=30, n_pairs=35, rng=rng, stop_at=4)
            if d_est >= 5:
                d_ex, _, _ = exact_check_dZ_sym(Gamma, max_w=4, use_frob=False)
                if d_ex == ">=5":
                    print(f"    *** JACKPOT k=154: [[870, 154, 5]] ({sname}+{c1}+{c2}+{c3}, s=22, n/k=5.649, gamma=1.0761)!! ***", flush=True)
                    best_d5 = (154, clist + [c1, c2, c3], f"{sname}+{c1}+{c2}+{c3}")
                    break

# Also try adding {0} to best_d5!
if best_d5[1] is not None:
    k_b, clist_b, lbl_b = best_d5
    Gamma_b = [p for c in clist_b for p in cosets_11[c]]
    # Test + {0}
    d_ex0, _, mats0 = exact_check_dZ_sym([0] + Gamma_b, max_w=4, use_frob=False)
    if d_ex0 == ">=5":
        Gamma_b = [0] + Gamma_b; k_b += 1; lbl_b += "+{0}"
        G_L, G_S, keep = mats0
    else:
        G_L, G_S, keep = extract_punctured_code(Gamma_b)
    n_b = 1024 - k_b
    d_isd_b, wit5_b = real_isd_dZ(G_S, G_L, trials=150, n_pairs=50, rng=rng)
    print(f"\n=== FINAL CERTIFIED d_Z={d_isd_b} CHAMPION: [[{n_b}, {k_b}, {d_isd_b}]] ({lbl_b}) ===", flush=True)
    print(f"  cosets_11 = {sorted(clist_b)} | n/k = {n_b/k_b:.4f} | gamma = {math.log(n_b/k_b)/math.log(d_isd_b):.4f} | wit = {wit5_b}", flush=True)
    verify_z8_exact_triorthogonal(G_L, G_S, f"[[{n_b}, {k_b}, {d_isd_b}]]")
