"""
Stage 15: Attack gamma < 1.000 in RM(3, 10) (n < 920 qubits, 8-divisible!) via
Multiplicative Subgroup Orbits H_33 and H_11 in F_{2^10}^* (order 1023 = 3 * 11 * 31)!

Key Math:
  - RM(3, 10) has dim = 1 + 10 + 45 + 120 = 176, length 1024, dual distance d(RM(6, 10)) = 16.
  - Because 3 + 3 + 3 = 9 < 10, EVERY codeword of RM(3, 10) has weight == 0 mod 8,
    every pair has overlap == 0 mod 4, and every triple has overlap == 0 mod 2!
  - Puncturing at ANY set Gamma of size k where rank(RM(3,10)|_Gamma) = k AUTOMATICALLY
    produces an EXACT Z_8 triorthogonal [[1024-k, k, d_Z]] code implementing T^{otimes k}
    via uniform (T^dag)^{otimes (1024-k)} (ZERO Cliffords needed!! Proof: for any codeword c
    in RM(3,10) with u = c|_Gamma, |c|_{Gamma^c}| = |c| - |u| == -|u| (mod 8) IDENTICALLY!!).
  - Target: k * d_Z > 1024 - k  <=>  gamma = log((1024-k)/k) / log(d_Z) < 1.000!
"""
import numpy as np
import math

# ------------------------------------------------------------------------------
# 1. Build GF(2^10) = F_2[x]/(x^10 + x^3 + 1) and exact 176 x 1024 matrix of RM(3, 10)!
# ------------------------------------------------------------------------------
MOD10 = (1 << 10) | (1 << 3) | 1  # x^10 + x^3 + 1 is primitive over GF(2)!

def mul10(a, b):
    res = 0
    while b:
        if b & 1: res ^= a
        a <<= 1
        if a & (1 << 10): a ^= MOD10
        b >>= 1
    return res

# Verify alpha = 2 has exact multiplicative order 1023!
pows = [1] * 1023
for i in range(1, 1023):
    pows[i] = mul10(pows[i - 1], 2)
assert mul10(pows[1022], 2) == 1 and len(set(pows)) == 1023

# Map points of F_2^10: index 0..1023 is the integer value of the 10-bit vector!
# Build RM(3, 10) generator matrix M (176 x 1024)
pts = np.arange(1024, dtype=np.int32)
rows_rm = [np.ones(1024, dtype=np.uint8)]
for i in range(10):
    rows_rm.append(((pts >> i) & 1).astype(np.uint8))
for i in range(10):
    for j in range(i + 1, 10):
        rows_rm.append((((pts >> i) & 1) & ((pts >> j) & 1)).astype(np.uint8))
for i in range(10):
    for j in range(i + 1, 10):
        for k in range(j + 1, 10):
            rows_rm.append((((pts >> i) & 1) & ((pts >> j) & 1) & ((pts >> k) & 1)).astype(np.uint8))
M_RM = np.vstack(rows_rm)  # 176 x 1024
assert M_RM.shape == (176, 1024)

# Build cosets of H_33 (31 cosets of size 33) and H_11 (93 cosets of size 11) in F_{2^10}^*!
cosets_33 = [[pows[(c + 31 * t) % 1023] for t in range(33)] for c in range(31)]
cosets_11 = [[pows[(c + 93 * t) % 1023] for t in range(11)] for c in range(93)]
assert sum(len(x) for x in cosets_33) == 1023 and len(set(v for x in cosets_33 for v in x)) == 1023
assert sum(len(x) for x in cosets_11) == 1023 and len(set(v for x in cosets_11 for v in x)) == 1023

def extract_punctured_code(Gamma):
    """
    Given Gamma (list of k distinct points in 0..1023), compute:
      - Check rank(M_RM[:, Gamma]) == k (independent logical T evaluations!)
      - Extract G_S ((176-k) x (1024-k)) = rowspace of RM(3,10) vanishing on Gamma, restricted to Gamma^c
      - Extract G_L (k x (1024-k)) = dual basis of Gamma, restricted to Gamma^c
    """
    k = len(Gamma)
    Gamma_set = set(Gamma)
    keep = [p for p in range(1024) if p not in Gamma_set]
    n = len(keep)
    # RREF on columns Gamma while applying identical row ops to columns keep!
    A_gam = M_RM[:, Gamma].copy()
    A_kep = M_RM[:, keep].copy()
    r = 0
    for c in range(k):
        piv = next((i for i in range(r, 176) if A_gam[i, c]), None)
        if piv is None:
            return None, None, keep  # rank < k!
        if piv != r:
            A_gam[[r, piv]] = A_gam[[piv, r]]
            A_kep[[r, piv]] = A_kep[[piv, r]]
        mask = A_gam[:, c] == 1
        mask[r] = False
        A_gam[mask] ^= A_gam[r]
        A_kep[mask] ^= A_kep[r]
        r += 1
    G_L = A_kep[:k]
    G_S = A_kep[k:]
    return G_L, G_S, keep

def fast_isd_dZ(G_S, G_L, trials=120, rng=None):
    """Fast ISD upper bound on d_Z (checks wt 1 and wt 2 in free columns; stops early if <= 5)."""
    if rng is None: rng = np.random.default_rng(123)
    s, n = G_S.shape
    k = G_L.shape[0]
    # Pack G_L columns as Python ints (exact for any k!)
    colL = [0] * n
    for r in range(k):
        bit = 1 << r
        for j in np.flatnonzero(G_L[r]):
            colL[int(j)] |= bit
    min_wt = 999
    best_wit = None
    # Check weight 1 & 2 directly first!
    colS = [0] * n
    for r in range(s):
        bit = 1 << r
        for j in np.flatnonzero(G_S[r]):
            colS[int(j)] |= bit
    if 0 in colS:
        for j in range(n):
            if colS[j] == 0 and colL[j] != 0: return 1, [j]
    s_map = {}
    for j in range(n):
        sc = colS[j]
        if sc in s_map:
            for pj in s_map[sc]:
                if colL[pj] != colL[j]: return 2, [pj, j]
            s_map[sc].append(j)
        else:
            s_map[sc] = [j]
    # Run ISD trials!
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
        # Pack pivot columns of free cols into uint64 (if s <= 64, else two uint64s!)
        if r <= 64:
            f_lo = np.zeros(len(free), dtype=np.uint64)
            for idx_f, f in enumerate(free):
                col = A[:r, f]
                m = np.uint64(0)
                for i in np.flatnonzero(col): m |= (np.uint64(1) << np.uint64(i))
                f_lo[idx_f] = m
            # Weight 1 in free cols:
            x = f_lo.copy()
            x = x - ((x >> np.uint64(1)) & np.uint64(0x5555555555555555))
            x = (x & np.uint64(0x3333333333333333)) + ((x >> np.uint64(2)) & np.uint64(0x3333333333333333))
            x = (x + (x >> np.uint64(4))) & np.uint64(0x0F0F0F0F0F0F0F0F)
            wts1 = 1 + ((x * np.uint64(0x0101010101010101)) >> np.uint64(56)).astype(np.int32)
            for idx_f in np.flatnonzero(wts1 < min_wt):
                wt = int(wts1[idx_f])
                if wt >= min_wt: continue
                m = int(f_lo[idx_f])
                supp = [int(perm[free[idx_f]])] + [int(perm[pivs[i]]) for i in range(r) if (m >> i) & 1]
                lsyn = 0
                for q in supp: lsyn ^= colL[q]
                if lsyn != 0: min_wt = wt; best_wit = sorted(supp)
            # Weight 2 in free cols (first 35 free cols vs all):
            for idx1 in range(min(35, len(free))):
                xor_m = f_lo[idx1 + 1:] ^ f_lo[idx1]
                x = xor_m
                x = x - ((x >> np.uint64(1)) & np.uint64(0x5555555555555555))
                x = (x & np.uint64(0x3333333333333333)) + ((x >> np.uint64(2)) & np.uint64(0x3333333333333333))
                x = (x + (x >> np.uint64(4))) & np.uint64(0x0F0F0F0F0F0F0F0F)
                wts2 = 2 + ((x * np.uint64(0x0101010101010101)) >> np.uint64(56)).astype(np.int32)
                for h in np.flatnonzero(wts2 < min_wt):
                    wt = int(wts2[h])
                    if wt >= min_wt: continue
                    idx2 = idx1 + 1 + int(h)
                    m = int(xor_m[h])
                    supp = [int(perm[free[idx1]]), int(perm[free[idx2]])] + [int(perm[pivs[i]]) for i in range(r) if (m >> i) & 1]
                    lsyn = 0
                    for q in supp: lsyn ^= colL[q]
                    if lsyn != 0: min_wt = wt; best_wit = sorted(supp)
        else:
            # s > 64: check weight 1 in free cols directly
            wts1 = 1 + A[:r, free].sum(axis=0)
            for idx_f in np.flatnonzero(wts1 < min_wt):
                wt = int(wts1[idx_f])
                if wt >= min_wt: continue
                col = A[:r, free[idx_f]]
                supp = [int(perm[free[idx_f]])] + [int(perm[pivs[i]]) for i in np.flatnonzero(col)]
                lsyn = 0
                for q in supp: lsyn ^= colL[q]
                if lsyn != 0: min_wt = wt; best_wit = sorted(supp)
        if min_wt <= 5:
            break
    return min_wt, best_wit

if __name__ == "__main__":
    rng = np.random.default_rng(2026)

    print("=== TEST A: 4 COSETS OF H_33 (k=132, n=892, s=44) — NEED d_Z >= 7 FOR gamma < 1! ===")
    best_33 = (0, None, None)
    for trial in range(25):
        chosen = [0] + list(rng.choice(range(1, 31), size=3, replace=False))
        Gamma = [p for c in chosen for p in cosets_33[c]]
        G_L, G_S, keep = extract_punctured_code(Gamma)
        if G_L is None: continue
        d_est, wit = fast_isd_dZ(G_S, G_L, trials=60, rng=rng)
        if d_est > best_33[0]:
            best_33 = (d_est, chosen, wit)
            gam = math.log(892 / 132) / math.log(d_est) if d_est > 1 else 99
            print(f"  [H_33 trial {trial:2d}] cosets={sorted(int(x) for x in chosen)} -> ISD d_Z <= {d_est} | F={132*d_est/892:.3f} | gamma ~ {gam:.4f}")

    print("\n=== TEST B: COSETS OF H_11 (PRIME ORDER 11 — NO SUBGROUPS!) FOR k = 110, 121, 132, 143 ===")
    for num_c in (10, 11, 12, 13):
        k = 11 * num_c
        n = 1024 - k
        s = 176 - k
        best_11 = (0, None, None)
        for trial in range(25):
            chosen = [0] + list(rng.choice(range(1, 93), size=num_c - 1, replace=False))
            Gamma = [p for c in chosen for p in cosets_11[c]]
            G_L, G_S, keep = extract_punctured_code(Gamma)
            if G_L is None: continue
            d_est, wit = fast_isd_dZ(G_S, G_L, trials=60, rng=rng)
            if d_est > best_11[0]:
                best_11 = (d_est, chosen, wit)
        d_est, chosen, wit = best_11
        gam = math.log(n / k) / math.log(d_est) if d_est > 1 else 99
        print(f"  [H_11 {num_c:2d} cosets: [[{n}, {k}, d_Z<={d_est}]] s={s:2d}] F={k*d_est/n:.4f} | gamma ~ {gam:.4f} | cosets={sorted(int(x) for x in chosen) if chosen else None}")

    print("\n=== TEST C: RANDOM NON-STRUCTURED PUNCTURINGS OF RM(3, 10) (k = 120, 130, 140, 150) ===")
    for k in (120, 130, 140, 150):
        n = 1024 - k; s = 176 - k
        best_r = (0, None)
        for trial in range(15):
            Gamma = list(rng.choice(1024, size=k, replace=False))
            G_L, G_S, keep = extract_punctured_code(Gamma)
            if G_L is None: continue
            d_est, wit = fast_isd_dZ(G_S, G_L, trials=60, rng=rng)
            if d_est > best_r[0]:
                best_r = (d_est, wit)
        d_est = best_r[0]
        gam = math.log(n / k) / math.log(d_est) if d_est > 1 else 99
        print(f"  [RAND [[{n}, {k}, d_Z<={d_est}]] s={s:2d}] F={k*d_est/n:.4f} | gamma ~ {gam:.4f}")
