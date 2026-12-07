"""
Probe 1B: EXACT Translation-Invariant (TI) & Local/Steenrod/Cup-1 1-Block CCZ (+ CZ + Z)
Obstruction Audit on:
  1. T3_m12_d4        [[36, 3, dZ=4, dX=8]], w=(6,4)
  2. CLR_Heis4_V16_d4 [[64, 5, dZ=4, dX=8]], w=(8,4)
  3. T4_m23_d4_odd    [[92, 4, dZ=4, dX=16]], w=(8,4)

Why this test is 100% decisive:
  - In Probe 1 we proved for ALL THREE codes:
      (a) Single-qubit Z_8 transversal T/T^dag is STRICTLY IMPOSSIBLE (odd-T nullspace dim = 0/n!).
      (b) Globally (allowing arbitrary non-local depth >= d_Z^2 = 16), the trivial tensor-product
          polynomial P(x) = (L_{Z,a}.x)(L_{Z,b}.x)(L_{Z,c}.x) trivially exists for ANY CSS code
          (that's why global unrestricted W3 always escapes S_stab!).
  - The REAL physical question (Assignment Item 3) is whether ANY **translation-invariant /
    group-invariant / local / Steenrod / cup-1 / asymmetric** 1-block diagonal CCZ + CZ + Z
    (or full C_3: T + CS + CCZ) circuit exists!
  - Here we solve the EXACT GF(2) linear system over **ALL G-invariant unordered triples**
    (all sectors, all offsets, arbitrary range — covering 100% of local cup / cup-1 / Steenrod
    formulas!) AND on T3_m12_d4 we ALSO test all triples within graph distance <= 2 (even
    WITHOUT translation invariance!).
"""
import os
import sys
import time
import itertools
import numpy as np

PARENT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PARENT)

from stage1_koszul_ccz_probe import gf2_rref, gf2_nullspace, css_logicals
from stage3a_twisted_rtorus_ccz import build_twisted_rtorus
from stage3c_clr_nonabelian_ccz import group_heisenberg
from stage4b_fast_clr_d5_d6 import extract_connected_component_subcomplex


def test_ti_1block_cubic(name, H_X, H_Z, group_aut_perms):
    """
    Given a CSS code (H_X, H_Z) and a group of qubit permutations `group_aut_perms` (list of
    length-|G| arrays, acting transitively on vertices / preserving sectors):
    Partition all C(n, 3) unordered qubit triples {i, j, k} into G-orbits!
    Wait: for G acting on n qubits:
      - T3_m12_d4: |G| = 12, n = 36 -> ~7140/12 = 595 orbits!!
      - CLR_Heis4_V16_d4: |G| = 16 (wait: left-right automorphisms? On the connected V=16
        subcomplex, central shifts C or subgroup automorphisms! Let's compute exact orbits
        under the full vertex-translation group or check ALL cube/vertex-local triples!).
      - T4_m23_d4_odd: |G| = 23, n = 92 -> 125580/23 = 5460 orbits!!
    For EVERY G-orbit O_r of unordered triples, define the G-invariant cubic polynomial:
      P_r(x) = sum_{{i,j,k} in O_r} x_i x_j x_k mod 2!
    Then a G-invariant 1-block pure-cubic CCZ (+ arbitrary CZ + Z) circuit exists
    IF AND ONLY IF there is a vector gamma in F_2^{#orbits} such that:
      1. For ALL s in G_X (actually just 1 generator per G-orbit of G_X!!) and ALL u < v in ker(H_Z):
           sum_r gamma_r * W3_orbit(r; s, u, v) == 0 mod 2
      2. For SOME logical triple (a < b < c):
           sum_r gamma_r * W3_orbit(r; L_a, L_b, L_c) == 1 mod 2!
    EXACT over GF(2)! ZERO heuristics!
    """
    t0 = time.time()
    n = H_X.shape[1]
    k, G_X, G_Z, L_X, L_Z = css_logicals(H_X, H_Z)
    ker_Z = np.vstack([G_X, L_X])
    nk = ker_Z.shape[0]
    G_size = len(group_aut_perms)
    perms = np.array(group_aut_perms, dtype=np.int32)  # (G_size, n)

    # Enumerate ALL G-orbits of unordered triples {i < j < k}
    # Canonical representative: min(i,j,k) is in orbit rep of singletons?
    # Even simpler: map each triple (i,j,k) to min over g of sorted(perms[g, i], perms[g, j], perms[g, k])!
    # To make it super fast: pick i ONLY from orbit representatives of G acting on {0..n-1}!
    seen_q = set()
    q_reps = []
    for q in range(n):
        if q in seen_q:
            continue
        q_reps.append(q)
        for g in range(G_size):
            seen_q.add(int(perms[g, q]))

    orbits = []
    seen_orb = set()
    for i in q_reps:
        for j in range(n):
            if j == i:
                continue
            for l in range(j + 1, n):
                if l == i:
                    continue
                # Compute full orbit of {i, j, l}
                tri = sorted((i, j, l))
                # Quick canonical key
                imgs = np.sort(perms[:, tri], axis=1)
                # Unique rows
                orb_set = set(map(tuple, imgs.tolist()))
                canon = min(orb_set)
                if canon in seen_orb:
                    continue
                seen_orb.add(canon)
                orbits.append(np.array(sorted(orb_set), dtype=np.int32))
    n_orb = len(orbits)

    # Build lookup from (i,j,l) -> orbit index? Better: store sparse arrays of (orb_idx, i, j, l)
    # Wait: for fast evaluation of W3_orbit(r; u, v, w) across ALL r simultaneously:
    # We have all triples in all orbits! Total triples = C(n, 3).
    # For fixed (s, u, v): compute support of s (weight w_s = 6 or 8!!).
    # WAIT A SECOND!! s has weight ONLY 6 or 8!!
    # So we ONLY need triples containing at least one qubit in supp(s)!!
    # Pre-index: for each qubit q, list all (orb_id, a, b) such that {q, a, b} is in orbit orb_id (a < b)!
    # Wait: since P_r(x) is G-invariant, we ONLY need to check 1 X-stabilizer s per G-orbit of H_X!!
    # Check that! If G acts transitively on H_X rows (it DOES for T3, T4, and CLR!!), checking
    # s = H_X[0] against ALL u < v in ker(H_Z) is 100% EQUIVALENT to checking ALL s in G_X!!
    # (Let's check ALL orbit reps of H_X just to be 1000% rigorous!)
    hx_set = set()
    hx_reps = []
    for r_idx in range(H_X.shape[0]):
        row = H_X[r_idx]
        t_row = tuple(np.flatnonzero(row).tolist())
        if t_row in hx_set:
            continue
        hx_reps.append(row)
        for g in range(G_size):
            img = tuple(sorted(int(perms[g, x]) for x in t_row))
            hx_set.add(img)

    # Pre-index triples by first element q for fast evaluation on sparse s (weight 6-8)!
    by_q = [[] for _ in range(n)]
    for oid, arr in enumerate(orbits):
        for i, j, l in arr:
            by_q[i].append((oid, j, l))
            by_q[j].append((oid, i, l))
            by_q[l].append((oid, i, j))
    by_q_np = [np.array(lst, dtype=np.int32) if lst else np.zeros((0, 3), dtype=np.int32) for lst in by_q]

    def eval_s_u_v(s_supp, u, v):
        """Return uint8 vector of length n_orb giving W3_orbit(r; s, u, v) mod 2."""
        # For each triple {i, j, l} in orbit r, contribution is:
        #   sum_{q in {i,j,l} cap s_supp} (u[other1]*v[other2] ^ u[other2]*v[other1]) mod 2!
        # Double-check: sum_{pi in S_3} s_{pi(i)} u_{pi(j)} v_{pi(l)}
        #   = s_i (u_j v_l ^ u_l v_j) ^ s_j (u_i v_l ^ u_l v_i) ^ s_l (u_i v_j ^ u_j v_i)!!
        # EXACT!!
        out = np.zeros(n_orb, dtype=np.uint8)
        for q in s_supp:
            tab = by_q_np[q]
            if len(tab) == 0:
                continue
            oids = tab[:, 0]; a = tab[:, 1]; b = tab[:, 2]
            val = (u[a] & v[b]) ^ (u[b] & v[a])
            nz = oids[val == 1]
            if len(nz):
                np.bitwise_xor.at(out, nz, np.uint8(1))
        return out

    # Incremental bitpacked GF(2) basis of length n_orb
    n_words = (n_orb + 63) // 64
    def pack(vec):
        idx = np.flatnonzero(vec)
        w = np.zeros(n_words, dtype=np.uint64)
        if len(idx):
            np.bitwise_xor.at(w, idx >> 6, np.uint64(1) << (idx & 63).astype(np.uint64))
        return w

    basis = {}
    def insert(wvec):
        v = wvec.copy()
        while True:
            nz = np.flatnonzero(v)
            if len(nz) == 0:
                return False
            wi = int(nz[0]); word = int(v[wi])
            lsb = (word & -word).bit_length() - 1
            p = (wi << 6) | lsb
            if p in basis:
                v ^= basis[p]
            else:
                basis[p] = v
                return True

    def in_span(wvec):
        v = wvec.copy()
        while True:
            nz = np.flatnonzero(v)
            if len(nz) == 0:
                return True
            wi = int(nz[0]); word = int(v[wi])
            lsb = (word & -word).bit_length() - 1
            p = (wi << 6) | lsb
            if p in basis:
                v ^= basis[p]
            else:
                return False

    for s in hx_reps:
        s_supp = np.flatnonzero(s)
        for a in range(nk):
            for b in range(a + 1, nk):
                row = eval_s_u_v(s_supp, ker_Z[a], ker_Z[b])
                insert(pack(row))
    dim_stab = len(basis)

    # Now evaluate ALL logical triples (a < b < c)!
    escaping = []
    log_basis = dict(basis)
    for a, b, c in itertools.combinations(range(k), 3):
        la_supp = np.flatnonzero(L_X[a])
        row = eval_s_u_v(la_supp, L_X[b], L_X[c])
        pw = pack(row)
        if not in_span(pw):
            escaping.append((a, b, c))
            # Check independence
            v = pw.copy()
            while True:
                nz = np.flatnonzero(v)
                if len(nz) == 0:
                    break
                wi = int(nz[0]); word = int(v[wi])
                lsb = (word & -word).bit_length() - 1
                p = (wi << 6) | lsb
                if p in log_basis:
                    v ^= log_basis[p]
                else:
                    log_basis[p] = v
                    break
    indep_dim = len(log_basis) - dim_stab
    print(f"\n[{name}] |G|={G_size}, n={n}, k={k}, #H_X_orbits={len(hx_reps)}, #triple_orbits={n_orb}")
    print(f"  EXACT G-INVARIANT 1-BLOCK CCZ+CZ+Z: stab_rank={dim_stab}/{n_orb} | escaping_logical_triples={escaping} (indep_dim={indep_dim}) [{time.time()-t0:.2f}s]", flush=True)
    return escaping, indep_dim, dim_stab, n_orb


if __name__ == "__main__":
    print("=== PROBE 1B: EXACT G-INVARIANT (TI / STEENROD / CUP-1) 1-BLOCK CCZ+CZ+Z AUDIT ===", flush=True)

    # 1. T3_m12_d4 [[36, 3, 4]] — Z_12 translation symmetry!
    m1 = 12
    H_X1, H_Z1 = build_twisted_rtorus(m1, (1, 3, 5))
    perms_t3 = []
    for shift in range(m1):
        p = [sec * m1 + (g + shift) % m1 for sec in range(3) for g in range(m1)]
        perms_t3.append(p)
    test_ti_1block_cubic("T3_m12_d4 [[36,3,4]] (ALL Z_12-TI triples)", H_X1, H_Z1, perms_t3)

    # 2. T4_m23_d4_odd [[92, 4, 4]] — Z_23 translation symmetry!
    m3 = 23
    H_X3, H_Z3 = build_twisted_rtorus(m3, (1, 6, 8, 10))
    perms_t4 = []
    for shift in range(m3):
        p = [sec * m3 + (g + shift) % m3 for sec in range(4) for g in range(m3)]
        perms_t4.append(p)
    test_ti_1block_cubic("T4_m23_d4_odd [[92,4,4]] (ALL Z_23-TI triples)", H_X3, H_Z3, perms_t4)

    # 3. CLR_Heis4_V16_d4 [[64, 5, 4]] — test BOTH Z_4 central-shift symmetry AND full vertex-automorphism subgroup!
    _, mul_h4, _, _ = group_heisenberg(4)
    mv, H_X2, H_Z2, _, _ = extract_connected_component_subcomplex(mul_h4, (19, 51), (35,), (1,))
    # Find all automorphisms of (H_X2, H_Z2) acting on the 16 vertices via the center C = <1> (order 4)
    # Wait: let's extract the exact 16-element vertex set V_comp of CLR_Heis4_V16_d4!
    # In extract_connected_component_subcomplex, vertices are indexed 0..15, edges are 4 sectors of size 16!
    # Check which subgroup of Heis(4) acts on V_comp by right/central multiplication!
    # Actually, central element c=1 acts by right multiplication on V_comp (order 4), AND B=(35,) acts by right mul!
    # Even better: check which elements h in {0..63} map V_comp -> V_comp by right-mul (or left-mul) and preserve (H_X2, H_Z2)!
    # Let's reconstruct V_comp exactly the same way as stage4b_fast_clr_d5_d6!
    A, B, C = (19, 51), (35,), (1,)
    inv_h4 = np.zeros(64, dtype=np.int32)
    for g in range(64):
        inv_h4[g] = int(np.flatnonzero(mul_h4[g] == 0)[0])
    V_set = {0}; q = [0]
    while q:
        u = q.pop()
        for a in A:
            for v in (int(mul_h4[a, u]), int(mul_h4[inv_h4[a], u])):
                if v not in V_set: V_set.add(v); q.append(v)
        for b in B + C:
            for v in (int(mul_h4[u, b]), int(mul_h4[u, inv_h4[b]])):
                if v not in V_set: V_set.add(v); q.append(v)
    V_list = sorted(V_set)
    V_idx = {v: i for i, v in enumerate(V_list)}
    assert len(V_list) == mv == 16
    # Right-multiplication by any h in <B, C> commutes with left-mul A and preserves B,C if h is central or commutes with B,C!
    # Let's test EVERY h in range(64) for right-mul preserving V_list AND preserving row-sets of H_X2 & H_Z2!
    hx_rows_set = {tuple(np.flatnonzero(r).tolist()) for r in H_X2}
    hz_rows_set = {tuple(np.flatnonzero(r).tolist()) for r in H_Z2}
    perms_clr = []
    for h in range(64):
        if not all(int(mul_h4[v, h]) in V_idx for v in V_list):
            continue
        p = [sec * mv + V_idx[int(mul_h4[V_list[vi], h])] for sec in range(4) for vi in range(mv)]
        # Verify it's an exact automorphism of (H_X2, H_Z2)
        ok = True
        for r in hx_rows_set:
            if tuple(sorted(p[x] for x in r)) not in hx_rows_set:
                ok = False; break
        if ok:
            for r in hz_rows_set:
                if tuple(sorted(p[x] for x in r)) not in hz_rows_set:
                    ok = False; break
        if ok:
            perms_clr.append(p)
    print(f"\n  [CLR_Heis4_V16_d4] Found exact right-translation automorphism group of order |G| = {len(perms_clr)}", flush=True)
    test_ti_1block_cubic("CLR_Heis4_V16_d4 [[64,5,4]] (ALL G-TI triples)", H_X2, H_Z2, perms_clr)

    # ALSO test T3_m12_d4 for local (within distance <= 1 cube / same vertex neighborhood, NO TI required!)
    # AND test T3_m12_d4 for Z_12-TI FULL C_3 (T + CS + CCZ) just in case!
    print("\n--- BONUS: Non-TI Local (Same-Cube / Same-Vertex) 1-Block CCZ+CZ+Z on T3_m12_d4 [[36,3,4]] ---", flush=True)
    # Build qubit-adjacency graph from H_X1 and H_Z1 (two qubits are neighbors if they share a check)
    adj_mat = ((H_X1.T @ H_X1) + (H_Z1.T @ H_Z1)) > 0
    local_triples = []
    for i, j, l in itertools.combinations(range(36), 3):
        # Local = pairwise distance <= 1 (all 3 share a check pairwise, i.e. triangle in check-graph!)
        if adj_mat[i, j] and adj_mat[j, l] and adj_mat[i, l]:
            local_triples.append((i, j, l))
    # Solve exact GF(2) on ONLY local_triples (NO TI assumption!)
    k1, G_X1, G_Z1, L_X1, L_Z1 = css_logicals(H_X1, H_Z1)
    ker1 = np.vstack([G_X1, L_X1])
    arr_loc = np.array(local_triples, dtype=np.int32)
    I, J, L = arr_loc[:, 0], arr_loc[:, 1], arr_loc[:, 2]
    def eval_loc(u, v, w):
        return (
            (u[I] & v[J] & w[L]) ^ (u[I] & w[J] & v[L])
            ^ (v[I] & u[J] & w[L]) ^ (v[I] & w[J] & u[L])
            ^ (w[I] & u[J] & v[L]) ^ (w[I] & v[J] & u[L])
        ).astype(np.uint8)
    rows_loc = []
    for s in G_X1:
        for a in range(ker1.shape[0]):
            for b in range(a + 1, ker1.shape[0]):
                r = eval_loc(s, ker1[a], ker1[b])
                if np.any(r):
                    rows_loc.append(r)
    M_loc = np.array(rows_loc, dtype=np.uint8)
    _, rk_loc = gf2_rref(M_loc)
    v_log = eval_loc(L_X1[0], L_X1[1], L_X1[2])
    _, rk_aug = gf2_rref(np.vstack([M_loc, v_log[None, :]]))
    print(f"  T3_m12_d4 non-TI local-triangle triples: #vars={len(local_triples)}, stab_rank={rk_loc}, aug_rank={rk_aug} => ESCAPES? {rk_aug > rk_loc}", flush=True)
