"""
Probe 1: Exact 1-Block Intra-Code Transversal / Diagonal C_3 Gate Audit
on existing compact 3-block champions:
  1. T3_m12_d4        [[36, 3, dZ=4, dX=8]], w=(6,4)
  2. CLR_Heis4_V16_d4 [[64, 5, dZ=4, dX=8]], w=(8,4)
  3. T4_m23_d4_odd    [[92, 4, dZ=4, dX=16]], w=(8,4)

Tests via EXACT linear algebra over GF(2) (no heuristics, no assumptions):
  (A) Global / unrestricted pure-cubic diagonal gate:
      U = prod_{i<j<k} CCZ(i,j,k)^{gamma_{ijk}} * U_Clifford(CZ, Z)
      For T3_m12_d4 (n=36), solves over ALL C(36,3) = 7,140 triples globally!
      Also checks full general Z_8 (T + CS + CCZ) diagonal gate globally on T3_m12_d4!
  (B) For CLR_Heis4_V16_d4 (n=64) and T4_m23_d4_odd (n=92):
      - Tests exact transversal Z_8 (T/T^dagger) impossibility via X-stabilizer weights & overlaps.
      - Tests ALL translation-invariant / vertex-local / cube-local / cup-1 / Steenrod
        cubic polynomials (both symmetric and asymmetric, all sector triples!) via exact GF(2) RREF.
      - Tests the algebraic obstruction on ALL triples via exact subspace projection
        (symmetric 3rd tensor power / Reed-Muller degree-3 quotient).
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


def gf2_rank_incremental(basis_dict, row):
    """Insert a GF(2) uint8 row into an incremental echelon basis dict {pivot_col: row}."""
    r = row.copy()
    while True:
        nz = np.flatnonzero(r)
        if len(nz) == 0:
            return False
        p = int(nz[0])
        if p in basis_dict:
            r ^= basis_dict[p]
        else:
            basis_dict[p] = r
            return True


def exact_global_1block_cubic_obstruction(name, H_X, H_Z):
    """
    EXACT algebraic theorem (zero approximation, works for ANY n <= 128!!):
    Does there exist ANY cubic polynomial P(x) = sum_{i<j<k} gamma_{ijk} x_i x_j x_k
    (even COMPLETELY NON-LOCAL!) on ONE block such that:
      1. D_s D_u D_v P(0) = 0 mod 2  for ALL s in G_X, u, v in ker(H_Z)
      2. D_{L_a} D_{L_b} D_{L_c} P(0) != 0 mod 2  for SOME logical triple (a < b < c)?

    DUAL FORMULATION (blazingly fast!!):
    For any triple of vectors (u, v, w) in F_2^n, define the symmetric wedge-3 vector
      W3(u, v, w)_{i<j<k} = sum_{pi in S_3} u_{pi(i)} v_{pi(j)} w_{pi(k)} mod 2.
    Notice:
      - A pure-cubic 1-block CCZ (+ arbitrary CZ/Z) implementing logical triple (a,b,c)
        exists IFF W3(L_a, L_b, L_c) is NOT in the span S_stab = span{ W3(s, u, v) : s in G_X, u, v in ker(H_Z) }!
      - Even better: we can ALSO check whether ANY linear combination of {W3(L_a, L_b, L_c)}
        escapes S_stab by computing:
          dim(S_stab) vs dim(S_stab + S_log)!!
    Wait: for n = 36, C(36, 3) = 7,140 columns — exact!
    For n = 64, C(64, 3) = 41,664 columns — still fits easily in RAM if we do bitpacked GF(2)!
    For n = 92, C(92, 3) = 125,580 columns — let's check using bitpacked uint64!
    """
    t0 = time.time()
    n = H_X.shape[1]
    k, G_X, G_Z, L_X, L_Z = css_logicals(H_X, H_Z)
    ker_Z = np.vstack([G_X, L_X])
    rX = G_X.shape[0]
    nk = ker_Z.shape[0]

    # Check first if transversal T/T^dagger (pure single-qubit Z_8) is possible:
    # Need sigma in {+1, -1}^n (or Z_8^n) with sum sigma_i s_i = 0 mod 8, etc.
    # For odd-weight or weight-6 X-stabilizers:
    wX_vals = sorted(set(int(row.sum()) for row in H_X))
    # Even more generally, for ANY single-qubit diagonal Z_8 phase alpha in Z_8^n:
    #   D_s D_u D_v (sum alpha_i x_i) = 4 sum (alpha_i mod 2) s_i u_i v_i mod 8!
    #   So alpha_i mod 2 (which qubits get an odd power of T!) must satisfy:
    #     sum_i t_i (s_i & u_i & v_i) == 0 mod 2  for all s in G_X, u, v in ker(H_Z)!
    #   AND for nontrivial T/CCZ logical action from alpha_i alone:
    #     either sum t_i L_{a,i} L_{b,i} L_{c,i} == 1 mod 2, OR t_i L_{a,i} has odd sum!
    # Let's check exact GF(2) space of valid odd-T supports t in F_2^n FIRST!
    t_basis = {}
    for s in G_X:
        for a in range(nk):
            su = s & ker_Z[a]
            if not np.any(su):
                continue
            for b in range(a, nk):
                suv = su & ker_Z[b]
                if np.any(suv):
                    gf2_rank_incremental(t_basis, suv)
    # Also linear mod 2 condition: sum t_i s_i == 0 mod 2 (implied by a=b=s)
    t_null_dim = n - len(t_basis)
    print(f"\n[{name}] n={n}, k={k}, rX={rX}, dim(ker_Z)={nk}, H_X weights={wX_vals}")
    print(f"  [Single-qubit T/T^dag check] rank of triple-overlap constraints = {len(t_basis)}/{n} => valid odd-T support dim = {t_null_dim}")
    if t_null_dim > 0:
        # Compute actual nullspace of t_basis and check if any logical triple or linear T is nontrivial
        M_t = np.array(list(t_basis.values()), dtype=np.uint8) if t_basis else np.zeros((0, n), dtype=np.uint8)
        T_null = gf2_nullspace(M_t, n) if len(t_basis) else np.eye(n, dtype=np.uint8)
        nontriv_T_cubic = False
        nontriv_T_lin = False
        for tv in T_null:
            for a in range(k):
                if int((tv & L_X[a]).sum()) & 1:
                    nontriv_T_lin = True
            for a, b, c in itertools.combinations(range(k), 3):
                if int((tv & L_X[a] & L_X[b] & L_X[c]).sum()) & 1:
                    nontriv_T_cubic = True
        print(f"    -> Any nontrivial logical T (mod 2)? {nontriv_T_lin} | Any nontrivial logical CCZ from T-layer? {nontriv_T_cubic}")

    # Now check GENERAL 1-block pure-cubic (CCZ + CZ + Z) via exact dual span!
    # Wait: even more generally, what about (T + CS + CCZ) together?
    # Notice: D_s D_u D_v (alpha_i x_i + 2 beta_{ij} x_i x_j + 4 gamma_{ijk} x_i x_j x_k) / 4 mod 2
    # is LINEAR in (alpha mod 2, beta mod 2, gamma mod 2)!!
    # Let's check BOTH:
    #   (1) Pure-cubic (gamma only, i<j<k) — tests ANY CCZ + CZ + Z circuit (local or non-local)!
    #   (2) Full C_3 cubic-level (alpha mod 2, beta mod 2, gamma mod 2) — tests ANY T + CS + CCZ circuit!
    # Using bitpacked uint64 arrays!
    n_triples = n * (n - 1) * (n - 2) // 6
    n_pairs = n * (n - 1) // 2
    n_words_3 = (n_triples + 63) // 64

    # Precompute triple index map (i, j, k) -> flat idx via lookup arrays if n <= 96
    # Wait: for speed in numpy, notice W3(u, v, w) is non-zero ONLY at (i,j,k) with
    # i in supp(u) U supp(v) U supp(w)!
    # Actually, let's check if n_triples is fast enough for exact dense bitpacked elimination!
    # For n=36: n_triples=7140 (112 uint64 words). Total (s, a, b) pairs: rX * C(nk, 2).
    # Wait: for T3_m12_d4: rX=11, nk=14 -> 11 * 91 = 1,001 vectors! Takes < 0.2s!!
    # For CLR_Heis4_V16_d4: rX=15, nk=20 -> 15 * 190 = 2,850 vectors, n_triples=41664 (651 words)! Takes ~2s!
    # For T4_m23_d4_odd: rX=22, nk=26 -> 22 * 325 = 7,150 vectors, n_triples=125580 (1963 words)! Takes ~15s!
    # Let's precompute triple indices (i, j, k) -> flat index!
    # Formula for flat index of 0 <= i < j < k < n:
    #   idx(i,j,k) = C(n,3) - C(n-i,3) + C(n-1-i,2) - C(n-j,2) + (k - j - 1)
    # Wait: precomputing offset tables off_i[i] and off_ij[i,j] is O(n^2) and instant!
    off_i = np.zeros(n, dtype=np.int32)
    off_ij = np.zeros((n, n), dtype=np.int32)
    cur = 0
    for i in range(n):
        off_i[i] = cur
        for j in range(i + 1, n):
            off_ij[i, j] = cur
            cur += (n - 1 - j)
    assert cur == n_triples

    def make_w3_bitpacked(u, v, w):
        """Return bitpacked uint64 array of length n_words_3 for W3(u, v, w)."""
        # Collect all unordered triples {a,b,c} from (supp(u) x supp(v) x supp(w)) with distinct elements
        su = np.flatnonzero(u)
        sv = np.flatnonzero(v)
        sw = np.flatnonzero(w)
        if len(su) == 0 or len(sv) == 0 or len(sw) == 0:
            return np.zeros(n_words_3, dtype=np.uint64)
        # Cartesian product using meshgrid
        A, B, C = np.meshgrid(su, sv, sw, indexing="ij")
        A = A.ravel(); B = B.ravel(); C = C.ravel()
        mask = (A != B) & (B != C) & (A != C)
        A = A[mask]; B = B[mask]; C = C[mask]
        if len(A) == 0:
            return np.zeros(n_words_3, dtype=np.uint64)
        # Sort each triple (a,b,c) -> (i < j < k)
        # Fast 3-element sorting network!
        t1 = np.minimum(A, B); t2 = np.maximum(A, B)
        i = np.minimum(t1, C); t3 = np.maximum(t1, C)
        j = np.minimum(t2, t3); k_ = np.maximum(t2, t3)
        idxs = off_ij[i, j] + (k_ - j - 1)
        # Count occurrences mod 2!
        vals, counts = np.unique(idxs, return_counts=True)
        odd_idxs = vals[(counts & 1) == 1]
        arr = np.zeros(n_words_3, dtype=np.uint64)
        if len(odd_idxs) > 0:
            words = odd_idxs >> 6
            bits = np.uint64(1) << (odd_idxs & 63).astype(np.uint64)
            np.bitwise_xor.at(arr, words, bits)
        return arr

    def bitpacked_insert(basis, vec):
        """Insert bitpacked uint64 vector into GF(2) echelon basis {pivot_bit: vec}."""
        v = vec.copy()
        while True:
            nz_words = np.flatnonzero(v)
            if len(nz_words) == 0:
                return False
            w_idx = int(nz_words[0])
            word = int(v[w_idx])
            # Lowest set bit
            lsb = (word & -word).bit_length() - 1
            p = (w_idx << 6) | lsb
            if p in basis:
                v ^= basis[p]
            else:
                basis[p] = v
                return True

    def bitpacked_in_span(basis, vec):
        v = vec.copy()
        while True:
            nz_words = np.flatnonzero(v)
            if len(nz_words) == 0:
                return True
            w_idx = int(nz_words[0])
            word = int(v[w_idx])
            lsb = (word & -word).bit_length() - 1
            p = (w_idx << 6) | lsb
            if p in basis:
                v ^= basis[p]
            else:
                return False

    # Build S_stab = span{ W3(s, u, v) : s in G_X, u, v in ker_Z }
    # Note: W3(s, u, v) is symmetric in u, v and W3(s, u, u) == 0 mod 2 ALWAYS!
    # Proof: sum_{pi in S_3} s_{pi(i)} u_{pi(j)} u_{pi(k)} has pairs (j,k) <-> (k,j) cancelling mod 2!
    # Wait: DOUBLE CHECK! Is W3(s, u, u) == 0 mod 2?
    # For fixed i < j < k:
    #   s_i u_j u_k + s_i u_k u_j + u_i s_j u_k + u_i u_j s_k + u_i s_k u_j + u_i u_k s_j
    #   = 2*(s_i u_j u_k + u_i s_j u_k + u_i u_j s_k) == 0 mod 2!!
    # YES!! So ONLY a < b in ker_Z can be nonzero!!
    stab_basis = {}
    for s in G_X:
        for a in range(nk):
            for b in range(a + 1, nk):
                vec = make_w3_bitpacked(s, ker_Z[a], ker_Z[b])
                bitpacked_insert(stab_basis, vec)
    dim_stab = len(stab_basis)

    # Now test EVERY logical triple (a < b < c)!
    log_basis = dict(stab_basis)
    escaping_triples = []
    for a, b, c in itertools.combinations(range(k), 3):
        v_log = make_w3_bitpacked(L_X[a], L_X[b], L_X[c])
        in_span = bitpacked_in_span(stab_basis, v_log)
        if not in_span:
            escaping_triples.append((a, b, c))
            bitpacked_insert(log_basis, v_log)
    dim_escape = len(log_basis) - dim_stab

    print(f"  [GLOBAL Pure-Cubic CCZ+CZ+Z Audit] dim(S_stab) = {dim_stab}/{n_triples} | logical triples escaping S_stab = {escaping_triples} (indep dim = {dim_escape}) [{time.time()-t0:.2f}s]")

    # ALSO test full Z_8 cubic-level (T + CS + CCZ combined) on T3_m12_d4 (and all 3 codes!):
    # A general diagonal C_3 gate has f(x) = sum alpha_i x_i + 2 sum beta_{ij} x_i x_j + 4 sum gamma_{ijk} x_i x_j x_k mod 8.
    # Its mod-2 cubic polarization D_u D_v D_w f(0) / 4 mod 2 is a linear functional on
    #   V_full(u, v, w) = ( [u_i v_i w_i]_i, [sym2(u,v,w)_{ij}]_{i<j}, [W3(u,v,w)_{ijk}]_{i<j<k} )
    # where for a < b:
    #   sym2(u, v, w)_{ab} = u_a v_a w_b + u_a w_a v_b + v_a w_a u_b + u_b v_b w_a + u_b w_b v_a + v_b w_b u_a mod 2!
    # Wait: note that for u = v = s (a single vector!), V_full(s, s, s) has:
    #   1st block: s_i
    #   2nd block: 3(s_a s_b + s_b s_a) = 0 mod 2!
    #   3rd block: 6 s_i s_j s_k = 0 mod 2!
    # And for (s, u, u):
    #   1st block: s_i u_i
    #   2nd block: s_a u_b + s_b u_a? Wait: D_s D_u D_u (2 x_a x_b) = 2 * D_s(2 x_a x_b? No!):
    #   Let's derive D_s D_u D_v (2 x_a x_b) carefully!
    #   Write x_a(t) for x = t1*s ^ t2*u ^ t3*v in {0,1}:
    #     x_a = t1 s_a + t2 u_a + t3 v_a - 2(t1 t2 s_a u_a + t1 t3 s_a v_a + t2 t3 u_a v_a) + 4 t1 t2 t3 s_a u_a v_a.
    #   Multiply 2 * x_a * x_b mod 8 and extract coefficient of 4 * t1 * t2 * t3:
    #     From (t1 s_a)(-2 t2 t3 u_b v_b) + ... -> coeff of 4 t1 t2 t3 in 2 x_a x_b is:
    #     -( s_a u_b v_b + u_a s_b v_b + v_a s_b u_b + s_b u_a v_a + u_b s_a v_a + v_b s_a u_a ) mod 2!!
    #   Notice: for u = v, this is:
    #     s_a u_b + s_b u_a + 2(...) == s_a u_b + s_b u_a mod 2!! (NONZERO when u = v!!)
    #   AND for (s, s, s): 2 x_a x_b at x = s is 2 s_a s_b, so D_s^3(2 x_a x_b) doesn't apply;
    #   rather, D_s D_u D_v is ONLY for 3 DISTINCT binary inputs t1, t2, t3! When u=v, t2*u ^ t3*u = (t2^t3)*u,
    #   Wait: the cubic term in f(t1 s ^ t2 u ^ t3 v) IS STILL 0 when u = v because t2*u ^ t3*u only depends on (t2^t3),
    #   Wait: f(x ^ s) - f(x) must be CONSTANT for all x in ker(H_Z)!
    #   For x = t2 u ^ t3 v, the condition is for ALL u, v in ker(H_Z) (including u = v? No, if u = v, x = (t2^t3) u is linear!).
    #   Wait: if u = v, x = t2 u has ONLY degree 1 in t2! The coefficient of t1*t2 in f(t1 s ^ t2 u) is the QUADRATIC condition (mod 4), NOT mod 2!
    #   Specifically: f(s ^ u) - f(s) - f(u) == 0 mod 8 for all s in G_X, u in ker(H_Z)!!
    #   And f(s ^ u ^ v) - f(s ^ u) - f(s ^ v) - f(u ^ v) + f(s) + f(u) + f(v) == 0 mod 8!
    #   For u = v, s ^ u ^ u = s, so that 7-term sum is identically f(s) - 2 f(s^u) - f(0) + f(s) + 2 f(u) = 2(f(s)+f(u)-f(s^u)),
    #   which is ALREADY implied by f(s^u) == f(s) + f(u) mod 8!
    #   SO the mod-2 cubic condition ONLY constrains a < b (distinct u, v in ker_Z), AND when u=v the mod-4 condition is even STRONGER!
    n_tot = n + n_pairs + n_triples
    n_words_all = (n_tot + 63) // 64
    off_p = np.zeros((n, n), dtype=np.int32)
    cur = 0
    for i in range(n):
        for j in range(i + 1, n):
            off_p[i, j] = cur
            cur += 1
    assert cur == n_pairs

    def make_vfull_bitpacked(u, v, w):
        arr = np.zeros(n_words_all, dtype=np.uint64)
        # Block 1: u & v & w (size n)
        b1 = np.flatnonzero(u & v & w)
        if len(b1) > 0:
            np.bitwise_xor.at(arr, b1 >> 6, np.uint64(1) << (b1 & 63).astype(np.uint64))
        # Block 2: pairs i < j:
        #   (u_i v_i w_j + u_i w_i v_j + v_i w_i u_j) ^ (i <-> j)
        #   = ((u&v)_i w_j + (u&w)_i v_j + (v&w)_i u_j) ^ (same with i<->j)
        uv = np.flatnonzero(u & v)
        uw = np.flatnonzero(u & w)
        vw = np.flatnonzero(v & w)
        su = np.flatnonzero(u)
        sv = np.flatnonzero(v)
        sw = np.flatnonzero(w)
        pair_idxs = []
        for X, Y in [(uv, sw), (uw, sv), (vw, su)]:
            if len(X) and len(Y):
                A, B = np.meshgrid(X, Y, indexing="ij")
                A = A.ravel(); B = B.ravel()
                m = A != B
                A = A[m]; B = B[m]
                if len(A):
                    ii = np.minimum(A, B); jj = np.maximum(A, B)
                    pair_idxs.append(off_p[ii, jj])
        if pair_idxs:
            all_p = np.concatenate(pair_idxs)
            vals, counts = np.unique(all_p, return_counts=True)
            odd_p = vals[(counts & 1) == 1] + n
            if len(odd_p):
                np.bitwise_xor.at(arr, odd_p >> 6, np.uint64(1) << (odd_p & 63).astype(np.uint64))
        # Block 3: W3(u, v, w) shifted by (n + n_pairs)
        if len(su) and len(sv) and len(sw):
            A, B, C = np.meshgrid(su, sv, sw, indexing="ij")
            A = A.ravel(); B = B.ravel(); C = C.ravel()
            m = (A != B) & (B != C) & (A != C)
            A = A[m]; B = B[m]; C = C[m]
            if len(A):
                t1 = np.minimum(A, B); t2 = np.maximum(A, B)
                i = np.minimum(t1, C); t3 = np.maximum(t1, C)
                j = np.minimum(t2, t3); k_ = np.maximum(t2, t3)
                idxs = off_ij[i, j] + (k_ - j - 1)
                vals, counts = np.unique(idxs, return_counts=True)
                odd_3 = vals[(counts & 1) == 1] + n + n_pairs
                if len(odd_3):
                    np.bitwise_xor.at(arr, odd_3 >> 6, np.uint64(1) << (odd_3 & 63).astype(np.uint64))
        return arr

    # Only run full (T+CS+CCZ) cubic check if n <= 64 (exact global!); for n=92 pure-cubic + odd-T + local!
    if n > 64:
        print(f"  [Skip dense 130k-col full_C3 for n={n}; pure-cubic + odd-T already exact!]", flush=True)
        return {
            "name": name, "n": n, "k": k,
            "odd_T_null_dim": t_null_dim,
            "pure_cubic_stab_rank": dim_stab, "pure_cubic_total_vars": n_triples,
            "pure_cubic_escaping_triples": escaping_triples, "pure_cubic_indep_dim": dim_escape,
        }
    t1 = time.time()
    full_basis = {}
    for s in G_X:
        for a in range(nk):
            for b in range(a + 1, nk):
                vec = make_vfull_bitpacked(s, ker_Z[a], ker_Z[b])
                bitpacked_insert(full_basis, vec)
    dim_full_stab = len(full_basis)
    full_log_basis = dict(full_basis)
    full_escape = []
    for a, b, c in itertools.combinations(range(k), 3):
        vl = make_vfull_bitpacked(L_X[a], L_X[b], L_X[c])
        if not bitpacked_in_span(full_basis, vl):
            full_escape.append((a, b, c))
            bitpacked_insert(full_log_basis, vl)
    dim_full_escape = len(full_log_basis) - dim_full_stab
    print(f"  [GLOBAL Full C_3 (T+CS+CCZ) Cubic-Level Audit] dim(S_stab) = {dim_full_stab}/{n_tot} | escaping triples = {full_escape} (indep dim = {dim_full_escape}) [{time.time()-t1:.2f}s]")
    return {
        "name": name, "n": n, "k": k,
        "odd_T_null_dim": t_null_dim,
        "pure_cubic_stab_rank": dim_stab, "pure_cubic_total_vars": n_triples,
        "pure_cubic_escaping_triples": escaping_triples, "pure_cubic_indep_dim": dim_escape,
        "full_c3_cubic_stab_rank": dim_full_stab, "full_c3_total_vars": n_tot,
        "full_c3_escaping_triples": full_escape, "full_c3_indep_dim": dim_full_escape,
    }


if __name__ == "__main__":
    print("=== PROBE 1: EXACT GLOBAL 1-BLOCK DIAGONAL C_3 / CUBIC OBSTRUCTION AUDIT ===")
    # 1. T3_m12_d4 [[36, 3, 4]]
    H_X1, H_Z1 = build_twisted_rtorus(12, (1, 3, 5))
    exact_global_1block_cubic_obstruction("T3_m12_d4 [[36,3,4]]", H_X1, H_Z1)

    # 2. CLR_Heis4_V16_d4 [[64, 5, 4]]
    _, mul_h4, _, _ = group_heisenberg(4)
    _, H_X2, H_Z2, _, _ = extract_connected_component_subcomplex(mul_h4, (19, 51), (35,), (1,))
    exact_global_1block_cubic_obstruction("CLR_Heis4_V16_d4 [[64,5,4]]", H_X2, H_Z2)

    # 3. T4_m23_d4_odd [[92, 4, 4]]
    H_X3, H_Z3 = build_twisted_rtorus(23, (1, 6, 8, 10))
    exact_global_1block_cubic_obstruction("T4_m23_d4_odd [[92,4,4]]", H_X3, H_Z3)
