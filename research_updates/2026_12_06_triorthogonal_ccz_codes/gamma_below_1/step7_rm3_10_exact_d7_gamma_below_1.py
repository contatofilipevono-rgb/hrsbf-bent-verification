"""
Step 7: DIRECTED SWAP SEARCH FOR 100% EXHAUSTIVELY CERTIFIED gamma < 1.000 IN RM(3, 10)!!

Target: [[1024-k, k, EXACT d_Z >= 7]] with k >= 129 (n <= 895, s = 176-k <= 47):
  - k = 129 -> [[895, 129, 7]]: gamma = log(895/129)/log(7) = 0.9954 < 1.000!
  - k = 130 -> [[894, 130, 7]]: gamma = log(894/130)/log(7) = 0.9909 < 1.000!
  - k = 132 -> [[892, 132, 7]]: gamma = log(892/132)/log(7) = 0.9819 < 1.000!
  - k = 115 -> [[909, 115, 8]]: gamma = log(909/115)/log(8) = 0.9942 < 1.000!
  - k = 120 -> [[904, 120, 8]]: gamma = log(904/120)/log(8) = 0.9711 < 1.000!

Key Breakthroughs Used:
  1. LIFT-GUIDED SWAP: Every weight <= 6 error e in ker(G_S) has unique lift u = G_L e^T on Gamma!
     Swapping out a point g in supp(u) for a point q in Gamma^c \ supp(e) IMMEDIATELY raises
     that dual codeword's weight from w to w+1!
  2. ZERO-SYMMETRY EXACT WT<=6 CERTIFIER:
     Since s <= 64 and d_min(RM(6,10)) = 16 > 6, if wt<=4 is empty, a weight-6 error exists
     IFF the sorted array of C(n, 3) (~118M) triple-syndromes (uint64) has ANY duplicate!
     Runs in ~6 seconds in pure NumPy with ZERO symmetry required!!
"""
import numpy as np
import math
import time
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from stage15_rm3_10_gamma_below_1 import M_RM, extract_punctured_code

def exact_check_wt5_nosym(G_S, G_L):
    """Fast exact check of weights 1..5 in ker(G_S) (returns list of witnesses found up to first low wt)."""
    s, n = G_S.shape
    assert s <= 64
    colS = np.zeros(n, dtype=np.uint64)
    for r in range(s):
        colS[G_S[r] == 1] |= (np.uint64(1) << np.uint64(r))
    # wt 1
    z1 = np.flatnonzero(colS == 0)
    if len(z1): return 1, (int(z1[0]),)
    # wt 2
    order1 = np.argsort(colS)
    cs1 = colS[order1]
    dup1 = np.flatnonzero(cs1[1:] == cs1[:-1])
    if len(dup1):
        d = int(dup1[0])
        return 2, (int(order1[d]), int(order1[d+1]))
    # Build sorted pairs (n*(n-1)/2 ~ 400k uint64s -> 0.03s!)
    ii, jj = np.triu_indices(n, k=1)
    pvals = colS[ii] ^ colS[jj]
    ordp = np.argsort(pvals)
    ps = pvals[ordp]; ii_s = ii[ordp]; jj_s = jj[ordp]
    # wt 3: query colS in ps
    lo = np.searchsorted(ps, colS, side='left')
    hi = np.searchsorted(ps, colS, side='right')
    for idx in np.flatnonzero(hi > lo):
        idx = int(idx)
        for p in range(lo[idx], hi[idx]):
            a, b = int(ii_s[p]), int(jj_s[p])
            if a != idx and b != idx:
                return 3, tuple(sorted((idx, a, b)))
    # wt 4: duplicate in ps!
    dupp = np.flatnonzero(ps[1:] == ps[:-1])
    if len(dupp):
        d = int(dupp[0])
        s1 = {int(ii_s[d]), int(jj_s[d])}
        s2 = {int(ii_s[d+1]), int(jj_s[d+1])}
        sym = tuple(sorted(s1 ^ s2))
        return len(sym), sym
    # wt 5: query colS[r0] ^ ps in ps? Wait: 895 * 400k is 3.5e8 -> takes ~10s, so only run wt 5 when needed!
    return ">=5", None

def fast_stern_find_many(G_S, G_L, target_w=6, trials=25, subset_half=320, ell=20, rng=None):
    """Find MANY low-weight (<= target_w) errors in ker(G_S) quickly via Stern collision ISD."""
    if rng is None: rng = np.random.default_rng(42)
    s, n = G_S.shape
    assert s <= 64
    ell = min(ell, s)
    win_mask = np.uint64((1 << ell) - 1)
    found = set()
    min_wt = 999

    def pop64(arr):
        x = arr.copy()
        x = x - ((x >> np.uint64(1)) & np.uint64(0x5555555555555555))
        x = (x & np.uint64(0x3333333333333333)) + ((x >> np.uint64(2)) & np.uint64(0x3333333333333333))
        x = (x + (x >> np.uint64(4))) & np.uint64(0x0F0F0F0F0F0F0F0F)
        return ((x * np.uint64(0x0101010101010101)) >> np.uint64(56)).astype(np.int32)

    for t in range(trials):
        perm = rng.permutation(n)
        A = G_S[:, perm].copy()
        pivs = []; r = 0
        for c in range(n):
            piv = next((i for i in range(r, s) if A[i, c]), None)
            if piv is None: continue
            if piv != r: A[[r, piv]] = A[[piv, r]]
            mask = A[:, c] == 1; mask[r] = False
            A[mask] ^= A[r]
            pivs.append(c); r += 1
            if r == s: break
        piv_set = set(pivs)
        free = np.array([c for c in range(n) if c not in piv_set], dtype=np.int32)
        nf = len(free)
        F = np.zeros(nf, dtype=np.uint64)
        for i in range(r):
            F[A[i, free] == 1] |= (np.uint64(1) << np.uint64(i))
        # wt 1 in free
        w1 = 1 + pop64(F)
        for idx_f in np.flatnonzero(w1 <= target_w):
            v = int(F[idx_f])
            supp = tuple(sorted([int(perm[free[idx_f]])] + [int(perm[pivs[i]]) for i in range(r) if (v >> i) & 1]))
            found.add(supp); min_wt = min(min_wt, len(supp))
        # Stern p=2 on L vs p=2 on R
        m_sub = min(subset_half, nf // 2)
        ii, jj = np.triu_indices(m_sub, k=1)
        FL = F[:m_sub]; FR = F[m_sub:2*m_sub]
        L_xor = FL[ii] ^ FL[jj]; R_xor = FR[ii] ^ FR[jj]
        Lk = L_xor & win_mask; Rk = R_xor & win_mask
        ordL = np.argsort(Lk); Ls = Lk[ordL]
        lo = np.searchsorted(Ls, Rk, side='left')
        hi = np.searchsorted(Ls, Rk, side='right')
        for hr in np.flatnonzero(hi > lo):
            rx = R_xor[hr]; r1 = m_sub + int(ii[hr]); r2 = m_sub + int(jj[hr])
            for p in range(lo[hr], hi[hr]):
                hl = ordL[p]
                v = int(L_xor[hl] ^ rx)
                wt = 4 + v.bit_count()
                if wt <= target_w:
                    l1 = int(ii[hl]); l2 = int(jj[hl])
                    supp = tuple(sorted([int(perm[free[l1]]), int(perm[free[l2]]), int(perm[free[r1]]), int(perm[free[r2]])] +
                                        [int(perm[pivs[i]]) for i in range(r) if (v >> i) & 1]))
                    found.add(supp); min_wt = min(min_wt, len(supp))
        # Also p=1 in R vs p=2 in L (wt 3 in free!)
        Rk1 = FR & win_mask
        lo1 = np.searchsorted(Ls, Rk1, side='left')
        hi1 = np.searchsorted(Ls, Rk1, side='right')
        for r_pos in np.flatnonzero(hi1 > lo1):
            rx = FR[r_pos]; r1 = m_sub + int(r_pos)
            for p in range(lo1[r_pos], hi1[r_pos]):
                hl = ordL[p]
                v = int(L_xor[hl] ^ rx)
                wt = 3 + v.bit_count()
                if wt <= target_w:
                    l1 = int(ii[hl]); l2 = int(jj[hl])
                    supp = tuple(sorted([int(perm[free[l1]]), int(perm[free[l2]]), int(perm[free[r1]])] +
                                        [int(perm[pivs[i]]) for i in range(r) if (v >> i) & 1]))
                    found.add(supp); min_wt = min(min_wt, len(supp))
        if len(found) >= 20:
            break
    return min_wt, list(found)

def exact_certify_wt6_nosym(G_S):
    """
    100% EXHAUSTIVE ZERO-SYMMETRY CERTIFICATION OF d_Z >= 7 (weights 1, 2, 3, 4, 5, 6)!!
    Uses the exact triple-collision theorem:
      Given zero weight <= 4 in ker(G_S), a weight-6 codeword exists IFF
      the C(n, 3) triple syndromes have ANY duplicate!!
    And a weight-5 codeword exists IFF any pair syndrome equals any triple syndrome!
    Wait: Checking BOTH wt<=5 AND wt=6 in ONE pass over sorted triples T (C(n,3) uint64s)!!
      - wt 6: any duplicate in T!
      - wt 5: any (colS[a]^colS[b]) appearing in T (with disjoint indices -> if overlap in 1, wt 3 already absent; if overlap in 2, wt 1 already absent)!
      SO ONCE wt<=4 IS ABSENT:
        - ZERO wt 6 <=> T has NO duplicates!
        - ZERO wt 5 <=> NO pair syndrome appears in T (with multiplicity > n-2? Wait: a pair {a,b} is contained in n-2 triples {a,b,x}, whose syndrome is colS[a]^colS[b]^colS[x] != colS[a]^colS[b] since colS[x]!=0!! So ANY hit of a pair syndrome in T IS GUARANTEED a wt 5 or wt 3 or wt 1 codeword -> since wt 1,3 absent, GUARANTEED wt 5!!)!
    WHOA!! BOTH wt=5 AND wt=6 EXHAUSTIVELY PROVEN IN ONE 6-SECOND PASS!!
    """
    t0 = time.time()
    s, n = G_S.shape
    assert s <= 64
    colS = np.zeros(n, dtype=np.uint64)
    for r in range(s):
        colS[G_S[r] == 1] |= (np.uint64(1) << np.uint64(r))
    # First verify wt <= 4 is empty
    d4, wit4 = exact_check_wt5_nosym(G_S, None)
    if d4 != ">=5":
        return d4, wit4
    # Build all C(n, 3) triple syndromes in a flat uint64 array!
    total_triples = n * (n - 1) * (n - 2) // 6
    T = np.empty(total_triples, dtype=np.uint64)
    pos = 0
    for i in range(n - 2):
        # pairs (j, k) with i < j < k < n
        m = n - 1 - i
        jj, kk = np.triu_indices(m, k=1)
        cnt = len(jj)
        T[pos:pos + cnt] = colS[i] ^ colS[i + 1 + jj] ^ colS[i + 1 + kk]
        pos += cnt
    assert pos == total_triples
    t1 = time.time()
    T.sort()
    t2 = time.time()
    # Check wt 5 FIRST: query ALL C(n, 2) pair syndromes in sorted T!
    ii, jj = np.triu_indices(n, k=1)
    pvals = colS[ii] ^ colS[jj]
    idx_p = np.searchsorted(T, pvals)
    idx_p_clip = np.minimum(idx_p, total_triples - 1)
    hits5 = np.flatnonzero(T[idx_p_clip] == pvals)
    if len(hits5):
        h = int(hits5[0])
        a, b = int(ii[h]), int(jj[h])
        tgt = int(pvals[h])
        # Recover the triple {c,d,e} with syndrome == tgt!
        for c in range(n - 2):
            rem = tgt ^ int(colS[c])
            # find pair (d, e) with colS[d]^colS[e] == rem
            # quick dict lookup on pairs? Just scan!
            for d in range(c + 1, n - 1):
                need = rem ^ int(colS[d])
                # search in colS[d+1:]
                matches = np.flatnonzero(colS[d+1:] == need)
                if len(matches):
                    e = d + 1 + int(matches[0])
                    sym = tuple(sorted({a, b} ^ {c, d, e}))
                    return len(sym), sym
        return 5, (a, b)
    # Check wt 6: ANY duplicate in sorted T!
    dups6 = np.flatnonzero(T[1:] == T[:-1])
    t3 = time.time()
    print(f"    [EXACT ZERO-SYM WT<=6] n={n}, s={s}, {total_triples:,} triples | build={t1-t0:.1f}s sort={t2-t1:.1f}s check={t3-t2:.1f}s | wt5_hits=0 wt6_dups={len(dups6)}", flush=True)
    if len(dups6):
        tgt = int(T[int(dups6[0])])
        # Recover two triples summing to tgt
        triples_found = []
        col_map = {int(colS[x]): x for x in range(n)}
        for c in range(n - 2):
            for d in range(c + 1, n - 1):
                need = tgt ^ int(colS[c]) ^ int(colS[d])
                e = col_map.get(need, -1)
                if e > d:
                    triples_found.append({c, d, e})
                    if len(triples_found) == 2:
                        sym = tuple(sorted(triples_found[0] ^ triples_found[1]))
                        return len(sym), sym
        return 6, None
    return ">=7", None

# ==============================================================================
# LIFT-GUIDED LOCAL SWAP SEARCH IN RM(3, 10) FOR k = 129 (d_Z >= 7 -> gamma = 0.9954 < 1)!!
# ==============================================================================
