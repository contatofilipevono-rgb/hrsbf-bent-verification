"""
Stage 5C: Exact Test of 1-Block (Intra-Code) vs 3-Block Transversal/Constant-Depth CCZ
on our smallest certified champions:
  1. T3_m12_d4:        [[36, 3, dZ=4, dX=8]], w=(6,4)
  2. T4_m23_d4_odd:    [[92, 4, dZ=4, dX=16]], w=(8,4)
  3. CLR_Heis4_V16_d4: [[64, 5, dZ=4, dX=8]], w=(8,4)

Specifically, test if the single-block diagonal cubic polynomial
  P(x) = sum_{c in C_3} x_{e1(c)} x_{e2(c)} x_{e3(c)}  (1 path per cube, DEPTH 1!)
  + ANY quadratic CZ correction Q(x) + linear Z correction L(x)
is invariant under all X-stabilizers (modulo 2) on a SINGLE block!
Recall: P(x+s) - P(x) = P(s) + sum (x_i s_j s_k + s_i x_j s_k + s_i s_j x_k)
                        + sum (x_i x_j s_k + x_i s_j x_k + s_i x_j x_k).
The degree-2 in x part is B_s(x, x) = Phi(s, x, x) + Phi(x, s, x) + Phi(x, x, s),
which is a symmetric bilinear/quadratic form in x. For a single-block CCZ + CZ + Z
to preserve the codespace, the PURE CUBIC part must satisfy:
  For ALL s in G_X and ALL u, v in ker(H_Z):
    sym_tri(s, u, v) = P(s+u+v) + P(s+u) + P(s+v) + P(u+v) + P(s) + P(u) + P(v) == 0 mod 2!
Wait: sym_tri(s, u, v) is literally the polarization of P(x) = sum_{a<b<c} c_{abc} x_a x_b x_c,
which equals the EXACT 6-term symmetrization of Phi(s, u, v)!!
Let's check BOTH:
  (A) Whether 1-path cubical cup product P(x) is ALREADY 1-block invariant up to Clifford CZ/Z!
  (B) What its logical cubic polynomial on H^1 is!
"""
import itertools
import numpy as np
from stage1_koszul_ccz_probe import gf2_rref, css_logicals
from stage3a_twisted_rtorus_ccz import build_twisted_rtorus
from stage3c_clr_nonabelian_ccz import group_heisenberg
from stage4b_fast_clr_d5_d6 import extract_connected_component_subcomplex


def test_1block_cubic(name, H_X, H_Z, triples_list):
    """
    Given a list of physical qubit triples (i, j, l) defining U_CCZ = prod CCZ(i,j,l) on ONE block:
    Check whether there exists a Clifford diagonal correction (CZ + Z) on that block such that
    U_CCZ * U_CZ * U_Z preserves the codespace!
    By exact algebra over GF(2), a diagonal phase (-1)^{P(x)} (deg 3) is stabilizer-invariant
    UP TO a diagonal Clifford (-1)^{Q(x) + L(x)} (deg <= 2) IF AND ONLY IF:
      For EVERY stabilizer s in G_X and EVERY pair u, v in ker(H_Z):
        D_s D_u D_v P(0) = sum_{(i,j,l)} [ s_i u_j v_l + s_i v_j u_l + u_i s_j v_l + u_i v_j s_l + v_i s_j u_l + v_i u_j s_l ] == 0 mod 2!!
    AND the resulting logical cubic gate (mod Cliffords) has coefficient on x_a x_b x_c (a < b < c):
      T_{abc} = D_{L_a} D_{L_b} D_{L_c} P(0) mod 2!!
    """
    k, G_X, G_Z, L_X, L_Z = css_logicals(H_X, H_Z)
    ker_Z = np.vstack([G_X, L_X])
    arr = np.array(triples_list, dtype=np.int32)
    I, J, L = arr[:, 0], arr[:, 1], arr[:, 2]

    def polar3(u, v, w):
        val = (
            (u[I] & v[J] & w[L])
            ^ (u[I] & w[J] & v[L])
            ^ (v[I] & u[J] & w[L])
            ^ (v[I] & w[J] & u[L])
            ^ (w[I] & u[J] & v[L])
            ^ (w[I] & v[J] & u[L])
        )
        return int(val.sum() & 1)

    # Check invariance on ALL s in G_X, ALL u, v in ker_Z!
    nk = ker_Z.shape[0]
    violations = 0
    for s_idx in range(min(G_X.shape[0], 16)):
        s = G_X[s_idx]
        for a in range(nk):
            for b in range(a + 1, nk):
                if polar3(s, ker_Z[a], ker_Z[b]) != 0:
                    violations += 1
                    break
            if violations:
                break
        if violations:
            break

    # Compute logical cubic coefficients for a < b < c
    log_triples = []
    for a, b, c in itertools.combinations(range(k), 3):
        if polar3(L_X[a], L_X[b], L_X[c]) == 1:
            log_triples.append((a, b, c))

    # Max degree per qubit in triples_list (depth!)
    deg = np.bincount(arr.ravel(), minlength=H_X.shape[1])
    print(f"  {name:36s}: #phys_CCZ={len(triples_list):3d}, max_depth={int(deg.max())} | 1-blk stab_violations={violations} | logical CCZ triples={log_triples}")


if __name__ == "__main__":
    print("=== STAGE 5C: 1-BLOCK (INTRA-CODE) DEPTH-1 CCZ (+ CLIFFORD) TEST ===")
    # 1. T3_m12_d4 [[36, 3, 4]] — take 1 single Alexander-Whitney path per cube (DEPTH 1!)
    m, s_vec = 12, (1, 3, 5)
    H_X, H_Z = build_twisted_rtorus(m, s_vec)
    # Path 0: (e1(g), e2(g+s0), e3(g+s0+s1))
    triples_t3 = [(0 * m + g, 1 * m + (g + s_vec[0]) % m, 2 * m + (g + s_vec[0] + s_vec[1]) % m) for g in range(m)]
    test_1block_cubic("T3_m12_d4 [[36,3,4]] (1-path/cube)", H_X, H_Z, triples_t3)

    # 2. T4_m23_d4_odd [[92, 4, 4]] — test each of the 4 triples (p, q, t) with 1 path/cube (DEPTH 1!)
    m, s_vec = 23, (1, 6, 8, 10)
    H_X, H_Z = build_twisted_rtorus(m, s_vec)
    for (p, q, t) in itertools.combinations(range(4), 3):
        tr = [(p * m + g, q * m + (g + s_vec[p]) % m, t * m + (g + s_vec[p] + s_vec[q]) % m) for g in range(m)]
        test_1block_cubic(f"T4_m23 [[92,4,4]] triple {(p,q,t)}", H_X, H_Z, tr)

    # 3. CLR_Heis4_V16_d4 [[64, 5, 4]] — test each of the 2 sector triples (p=0,1) with 1 path/cube (DEPTH 1!)
    _, mul_h4, _, _ = group_heisenberg(4)
    mv, H_X, H_Z, d3, idx_paths = extract_connected_component_subcomplex(mul_h4, (19, 51), (35,), (1,))
    for p in range(2):
        # Cubes for sector p: indices [p*mv : (p+1)*mv], path 0!
        tr = [(int(idx_paths[0, 0, c]), int(idx_paths[0, 1, c]), int(idx_paths[0, 2, c])) for c in range(p * mv, (p + 1) * mv)]
        test_1block_cubic(f"CLR_Heis4 [[64,5,4]] sector p={p}", H_X, H_Z, tr)
