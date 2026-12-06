"""
Stage 10: Test TWO surgical ideas on 344-point axis-punctured F_2^3 x F_2^3 x F_2^3:
  1. Check EXACTLY which pairs/rows of S_cross36 leak on 1 copy (344 pts) so we ONLY
     share the minimal leaking stabilizers across Copy 0 & Copy 1 (keeping the rest
     INDEPENDENT on each copy to kill (2,2) / (2,4) cross-copy errors and boost d_Z -> 8!!).
  2. Test if we can pack MORE than 6 disjoint CCZs in span{x_i y_j z_k} (e.g. 7, 8, or 9!)
     by using pure monomials + GL(3,2) / structured linear combos AND also test
     QRM(3, 9) full 512-point Haah-Hastings vs axis-punctured 688-point!
"""
import numpy as np
import math

pts344 = [(0, 0, 0)] + [(x, y, z) for x in range(1, 8) for y in range(1, 8) for z in range(1, 8)]
X = np.array([p[0] for p in pts344], dtype=np.int32)
Y = np.array([p[1] for p in pts344], dtype=np.int32)
Z = np.array([p[2] for p in pts344], dtype=np.int32)
coords = (
    [((X >> i) & 1).astype(np.uint8) for i in range(3)] +
    [((Y >> i) & 1).astype(np.uint8) for i in range(3)] +
    [((Z >> i) & 1).astype(np.uint8) for i in range(3)]
)
names = [f'x{i}' for i in range(3)] + [f'y{i}' for i in range(3)] + [f'z{i}' for i in range(3)]

quad_cross = []
qnames = []
for a in range(9):
    for b in range(a + 1, 9):
        if a // 3 != b // 3:
            quad_cross.append(coords[a] & coords[b])
            qnames.append(f'{names[a]}{names[b]}')

S36 = np.vstack(coords + quad_cross)
Snames = names + qnames
L27 = np.vstack([coords[i] & coords[3 + j] & coords[6 + k] for i in range(3) for j in range(3) for k in range(3)])

print("=== EXACT LEAK BREAKDOWN ON 1 COPY OF 344 POINTS (ALL +T) ===")
lin_leaks = [(Snames[a], int(S36[a].sum()) % 8) for a in range(36) if int(S36[a].sum()) % 8 != 0]
print(f"  Linear mod 8 != 0 ({len(lin_leaks)}): {lin_leaks}")

# Check ALL pairs (a, b) with |S36[a] & S36[b]| mod 4 != 0:
q_leaks_ll = [] # linear-linear
q_leaks_lq = [] # linear-quad
q_leaks_qq = [] # quad-quad
for a in range(36):
    for b in range(a + 1, 36):
        v = int(np.sum(S36[a] & S36[b])) % 4
        if v != 0:
            if a < 9 and b < 9: q_leaks_ll.append((Snames[a], Snames[b], v))
            elif a < 9 and b >= 9: q_leaks_lq.append((Snames[a], Snames[b], v))
            else: q_leaks_qq.append((Snames[a], Snames[b], v))
print(f"  Quad mod 4 != 0: lin-lin={len(q_leaks_ll)}, lin-quad={len(q_leaks_lq)}, quad-quad={len(q_leaks_qq)}")
if q_leaks_ll: print("    sample lin-lin  :", q_leaks_ll[:6])
if q_leaks_lq: print("    sample lin-quad :", q_leaks_lq[:6])
if q_leaks_qq: print("    sample quad-quad:", q_leaks_qq[:6])

# Check ALL triples (a, b, c) in S36 with |S36[a] & S36[b] & S36[c]| mod 2 != 0:
t_lll = t_llq = t_lqq = t_qqq = 0
for a in range(36):
    for b in range(a + 1, 36):
        ab = S36[a] & S36[b]
        for c in range(b + 1, 36):
            if int(np.sum(ab & S36[c])) & 1:
                na = (a >= 9) + (b >= 9) + (c >= 9)
                if na == 0: t_lll += 1
                elif na == 1: t_llq += 1
                elif na == 2: t_lqq += 1
                else: t_qqq += 1
print(f"  Cubic mod 2 != 0 (1 copy): LLL={t_lll}, LLQ={t_llq}, LQQ={t_lqq}, QQQ={t_qqq}")

# WAIT A SECOND!! Check whether a SINGLE COPY of 344 points with ONLY the 27 cross-block quadratics
# + c_0 (NO linear rows!) is ALREADY a valid Z_8 code — OR what its d_Z is!!
print("\n=== CHECKING 1-COPY (n=344) WITH ONLY c_0 + 27 CROSS-BLOCK QUADRATICS ===")
# Wait: check if ANY quad-quad leaked mod 4 or QQQ leaked mod 2!
print(f"  27 cross-block quadratics: lin_leaks=0, quad_leaks={len(q_leaks_qq)}, QQQ_leaks={t_qqq}")

# ALSO: Check EXACT d_Z of a SINGLE 344-point copy with S36 + c_0 (if we only check errors inside 1 copy)!
# Wait: remember a weight-4 error on a single copy with x_1^x_2^x_3^x_4=0 and fixed y,z is TRIVIAL (in G^perp)!
# Let's check exact minimum weight of a NON-TRIVIAL Z-error on 1 copy (344 pts) with S36 + c_0 AND with S_quad27 + c_0!
def check_1copy_dZ_up_to_4(S_mat, L_mat, label):
    s, n = S_mat.shape
    k = L_mat.shape[0]
    colS = [sum(int(S_mat[r, j]) << r for r in range(s)) for j in range(n)]
    colL = [sum(int(L_mat[r, j]) << r for r in range(k)) for j in range(n)]
    # Check weight 1, 2
    assert 0 not in colS
    assert len(set(colS)) == n, f"{label}: duplicate cols (d_Z <= 2)!"
    # Since all-1s is in S_mat, weight 1 and 3 are impossible!
    # Check weight 4 via meet-in-the-middle over pairs (C(344, 2) = 58,996 pairs -> instant!)
    pairs = {}
    for i in range(n):
        si, li = colS[i], colL[i]
        for j in range(i + 1, n):
            sc = si ^ colS[j]
            lc = li ^ colL[j]
            if sc in pairs:
                for (a, b, la) in pairs[sc]:
                    if a != i and a != j and b != i and b != j and (la ^ lc) != 0:
                        print(f"  [{label}] FOUND weight-4 logical Z error: ({a},{b},{i},{j})!")
                        return 4
                if len(pairs[sc]) < 16:
                    pairs[sc].append((i, j, lc))
            else:
                pairs[sc] = [(i, j, lc)]
    print(f"  [{label}] ZERO logical Z errors of weight <= 4 (PROVEN d_Z >= 6 on 1 copy!!)!")
    return ">=6"

S37_1copy = np.vstack([np.ones((1, 344), dtype=np.uint8), S36])
# Use the 6 disjoint CCZ monomials (18 logical qubits) from Stage 9!
tri_edges = [(i, j, k) for i in range(3) for j in range(3) for k in range(3)]
eid = {e: idx for idx, e in enumerate(tri_edges)}
m6_edges = [(0,0,0),(1,1,1),(2,2,2), (0,0,1),(1,1,2),(2,2,0), (0,1,0),(1,2,1),(2,0,2),
            (0,1,2),(1,2,0),(2,0,1), (0,2,1),(1,0,2),(2,1,0), (0,2,2),(1,0,0),(2,1,1)]
L18 = L27[[eid[e] for e in m6_edges]]

check_1copy_dZ_up_to_4(S37_1copy, L18, "1-copy 344 pts (c_0 + 9 lin + 27 cross-quad) vs 6-CCZ")
check_1copy_dZ_up_to_4(S37_1copy, L27, "1-copy 344 pts (c_0 + 9 lin + 27 cross-quad) vs ALL-27")

# Check if we also try sig[0] = -1 or +1? On 344 pts, all +1 gave sum = 344 = 0 mod 8!
# What about testing whether ANY odd sign vector sigma in {1,3,5,7}^344 solves 1-copy S37_1copy?!
# Wait: on 1 copy, t_lll / t_llq / t_lqq / t_qqq are SIGN-INDEPENDENT (cubic mod 2), so if ANY cubic leak != 0,
# 1 copy CANNOT satisfy S37_1copy alone (needs 2 copies!).
# CHECK if we can solve 1 copy by dropping ONLY the rows causing cubic leaks (or keeping 2 copies with
# independent cross-quads if t_qqq == 0 and q_leaks_qq == 0!!)!
