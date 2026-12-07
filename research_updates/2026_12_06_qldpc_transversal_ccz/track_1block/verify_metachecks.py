"""
Verify exact single-shot Z-metacheck weights (M_Z @ H_Z == 0 mod 2) for our 1-block 3D color code families!
For any 4-edge-colored bipartite 3D color code, inside every 3-colored cell C (omitting color d),
for any two pairs p1, p2 subset {0,1,2,3} \ {d}, the Z-checks of type p1 in C and the Z-checks
of type p2 in C each partition the vertices of C -> their mod-2 sum is identically 0!
This produces strictly constant-weight single-shot Z-metachecks!
"""
import os
import sys
import itertools
import numpy as np

PARENT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PARENT)

from probe2b_optimal_twisted_a3tilde_involution import build_a3tilde_involution_code
from probe6_t16_d4_and_5tet_involution import build_5tet_involution_code


def compute_cell_metachecks(H_X, H_Z):
    """
    Given H_X (cells) and H_Z (2-colored faces), for each cell s in H_X:
    find all Z-checks fully contained in s, partition them into disjoint covers of s,
    and verify M_Z @ H_Z == 0 mod 2 and report metacheck weights & rank!
    """
    mZ, n = H_Z.shape
    meta_rows = []
    weights = []
    # Precompute Z-check supports
    z_supps = [set(np.flatnonzero(H_Z[i]).tolist()) for i in range(mZ)]
    for c_idx in range(H_X.shape[0]):
        csupp = set(np.flatnonzero(H_X[c_idx]).tolist())
        # Z-checks contained in csupp
        in_cell = [zi for zi, zs in enumerate(z_supps) if zs.issubset(csupp)]
        # Group into disjoint partitions of csupp (3 partitions per 3-colored cell!)
        # Build conflict graph: two Z-checks in the same partition are disjoint;
        # even simpler: greedily find exact partitions using vertex-membership!
        # Wait: every vertex in csupp belongs to EXACTLY 3 Z-checks in in_cell (one for each pair of the 3 colors)!
        # So starting from any Z-check z0 in in_cell, its partition is determined? No, two disjoint Z-checks
        # could have different color pairs, so let's group by finding minimal subsets summing to csupp:
        # Actually, two Z-checks z1, z2 in in_cell belong to the SAME color-pair iff they are disjoint AND
        # share no vertex — wait: just build the complement of intersection graph? No, 3 color-pairs partition in_cell!
        # Since each vertex v in csupp has degree 3 in in_cell, any two Z-checks sharing a vertex are in DIFFERENT color-pairs!
        # So 3-coloring the intersection graph of in_cell recovers the exact 3 color-pair covers!
        k_in = len(in_cell)
        adj = [[] for _ in range(k_in)]
        for a in range(k_in):
            for b in range(a + 1, k_in):
                if z_supps[in_cell[a]] & z_supps[in_cell[b]]:
                    adj[a].append(b); adj[b].append(a)
        # Backtracking 3-coloring of tiny graph (k_in <= 20)
        col = [-1] * k_in
        def dfs(u):
            if u == k_in:
                # Verify each color class covers csupp exactly!
                for c in range(3):
                    union_c = set()
                    for idx in range(k_in):
                        if col[idx] == c:
                            union_c |= z_supps[in_cell[idx]]
                    if union_c != csupp:
                        return False
                return True
            used = {col[v] for v in adj[u] if col[v] != -1}
            for c in range(3):
                if c not in used:
                    col[u] = c
                    if dfs(u + 1):
                        return True
                    col[u] = -1
            return False
        if dfs(0):
            classes = [[in_cell[idx] for idx in range(k_in) if col[idx] == c] for c in range(3)]
            # Two independent metachecks per cell: class 0 + class 1, and class 0 + class 2 (pick 2 smallest!)
            pairs = sorted([(len(classes[a]) + len(classes[b]), classes[a] + classes[b]) for a, b in [(0,1),(0,2),(1,2)]])
            for w, idxs in pairs[:2]:
                row = np.zeros(mZ, dtype=np.uint8)
                row[idxs] = 1
                assert np.all(((row @ H_Z) & 1) == 0), "Metacheck failed!"
                meta_rows.append(row)
                weights.append(w)
    return sorted(set(weights)), len(meta_rows)


if __name__ == "__main__":
    H_X1, H_Z1, _, _ = build_a3tilde_involution_code(((1, 0, 3), (0, 2, 2), (0, 0, 8)))
    w1, n1 = compute_cell_metachecks(H_X1, H_Z1)
    print(f"A3t_m4_d4 [[96,9,4]]: exact single-shot Z-metacheck weights = {w1} (#metachecks={n1})", flush=True)

    H_X2, H_Z2, _, _ = build_5tet_involution_code(((2, 0, 2), (0, 2, 2), (0, 0, 6)))
    w2, n2 = compute_cell_metachecks(H_X2, H_Z2)
    print(f"Tet5_m3_d4 [[120,9,4]]: exact single-shot Z-metacheck weights = {w2} (#metachecks={n2})", flush=True)
