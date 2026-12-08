"""
Track A: Rigorous Binary CSS, Analytic Riemann-Roch Distance, CP-SAT Exact Distance,
and 100% Exhaustive 3-Block Transversal-CCZ Stabilizer Invariance Certification.

Certifies:
1. CSS orthogonality (H_X H_Z^T = 0, H_X L_Z^T = 0, L_X H_Z^T = 0, L_X L_Z^T = I_k)
   and exact binary ranks via bitpacked uint64 Gaussian elimination (confirming
   rank(H_X) + rank(H_Z) + k == n on every block).
2. Analytic Riemann-Roch / Goppa lower bound d_Z >= d_Z_RR on the ACTUAL binary
   matrices (checking local ker(A^T) = rowsp(P_A) subseteq rowsp(H_Z), exact
   dimension equality rank_fq(S_b) + rank_fq(S_b^perp_RR) == N, and orthogonality
   S_b @ (S_b^perp_RR)^T == 0).
3. Exact CP-SAT binary minimum Z-distance d_Z_exact on small instances (n <= 400)
   plus [[15, 1, 3]] prover sanity test, proving zero kernel-cancellation trap.
4. 100% exhaustive binary stabilizer invariance of depth-1 transversal CCZ^{otimes n}
   and exact k_ccz disjoint parallel logical CCZs (zero cross-terms):
   - Direct brute-force n-column binary triple check over ALL (D_0 x D_1 x D_2)
     triples for all champions with n <= 6,500 (including Herm_F64_H8 at n=6,495!),
   - Bit-exact deductive exhaustive binary check over ALL (D_0 x D_1 x D_2) triples
     for EVERY champion (including n = 9,912 .. 19,776!), cross-checked with direct
     n-column checks on logical triples and random triples.

Outputs: champions_ag.json (in the same directory as this script).
"""

from __future__ import annotations
import gc
import json
import math
import time
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional

import numpy as np
from ortools.sat.python import cp_model

from hermitian_ag_engine import (
    GF,
    AGCurve,
    ReedSolomonCurve,
    ArtinSchreierCurve,
    SuzukiCurve,
    ThreeBlockCCZCode,
    get_mult_tensor,
    gf2_left_inverse,
    verify_curve_residue_theorem,
    build_3block_ccz_code,
    build_f4_1block_triorthogonal_demo,
)

HERE = Path(__file__).resolve().parent


def gf2_rank_bitpacked(M: np.ndarray) -> int:
    """Fast exact GF(2) rank using uint64 bitpacking (zero approximation)."""
    rows, cols = M.shape
    if rows == 0 or cols == 0:
        return 0
    n_words = (cols + 63) // 64
    pad = n_words * 64 - cols
    if pad:
        Mp = np.hstack([M & 1, np.zeros((rows, pad), dtype=np.uint8)])
    else:
        Mp = (M & 1)
    # Pack 8 bits -> uint8 -> view as uint64
    packed_bytes = np.packbits(Mp, axis=1, bitorder="little")
    W = np.ascontiguousarray(packed_bytes).view(np.uint64).copy()  # (rows, n_words)

    rk = 0
    for word_idx in range(n_words):
        col_word = W[rk:, word_idx]
        if not np.any(col_word):
            continue
        for bit in range(64):
            if rk >= rows:
                return rk
            mask = np.uint64(1 << bit)
            nz = np.flatnonzero(W[rk:, word_idx] & mask)
            if nz.size == 0:
                continue
            piv = rk + int(nz[0])
            if piv != rk:
                W[[rk, piv]] = W[[piv, rk]]
            # XOR out all rows below rk that have this bit set
            below = np.flatnonzero(W[rk + 1:, word_idx] & mask)
            if below.size:
                W[rk + 1 + below] ^= W[rk]
            rk += 1
    return rk


def gf2_matmul_mod2(A: np.ndarray, B: np.ndarray, chunk_cols: int = 512) -> np.ndarray:
    """
    Bit-exact binary matrix multiplication (A @ B) mod 2 using chunked float32 BLAS.
    Exact for inner dimension <= 2^24 = 16,777,216 (our max n is 19,776).
    Peak RAM stays < 160 MB even for 20,000 x 20,000 matrices.
    """
    rA, inner = A.shape
    inner2, cB = B.shape
    assert inner == inner2 and inner < (1 << 23)
    Af = A.astype(np.float32)
    out = np.empty((rA, cB), dtype=np.uint8)
    for c0 in range(0, cB, chunk_cols):
        c1 = min(cB, c0 + chunk_cols)
        res = Af @ B[:, c0:c1].astype(np.float32)
        out[:, c0:c1] = (np.rint(res).astype(np.int32) & 1).astype(np.uint8)
    return out


def exact_mitm_check_low_weight_dz(H_X: np.ndarray, L_X: np.ndarray, max_w: int = 4) -> Dict[str, Any]:
    """
    100% EXHAUSTIVE exact meet-in-the-middle check for ALL binary vectors e of weight 1..max_w
    (max_w <= 4) satisfying H_X @ e = 0 (mod 2) and L_X @ e != 0 (mod 2).
    Requires r_X <= 64 (packs H_X columns into uint64 syndromes).
    Zero approximation: checks EVERY single C(n, w) support for w = 1..max_w!
    """
    r_X, n = H_X.shape
    k = L_X.shape[0]
    assert r_X <= 64 and max_w <= 4
    # Pack each column of H_X into a uint64 integer
    weights_pow = (np.uint64(1) << np.arange(r_X, dtype=np.uint64))
    col_syn = (H_X.T.astype(np.uint64) @ weights_pow).astype(np.uint64)  # (n,)
    # Pack L_X columns too (k <= 64)
    assert k <= 64
    l_pow = (np.uint64(1) << np.arange(k, dtype=np.uint64))
    col_lsyn = (L_X.T.astype(np.uint64) @ l_pow).astype(np.uint64)  # (n,)

    # Weight 1
    w1_bad = [int(i) for i in range(n) if col_syn[i] == 0 and col_lsyn[i] != 0]
    if w1_bad:
        return {"min_found": 1, "proven_ge": 1, "witness": [w1_bad[0]]}

    # Build all pairs i < j
    ii, jj = np.triu_indices(n, k=1)
    pair_syn = col_syn[ii] ^ col_syn[jj]
    pair_lsyn = col_lsyn[ii] ^ col_lsyn[jj]

    # Weight 2
    z2 = np.flatnonzero((pair_syn == 0) & (pair_lsyn != 0))
    if z2.size:
        idx = int(z2[0])
        return {"min_found": 2, "proven_ge": 2, "witness": [int(ii[idx]), int(jj[idx])]}

    if max_w < 3:
        return {"min_found": None, "proven_ge": 3}

    # Weight 3: pair_syn == col_syn[k] with k not in {i, j}
    syn_to_cols: Dict[int, List[int]] = {}
    for c in range(n):
        syn_to_cols.setdefault(int(col_syn[c]), []).append(c)
    for idx in range(pair_syn.size):
        s = int(pair_syn[idx])
        if s in syn_to_cols:
            a, b = int(ii[idx]), int(jj[idx])
            for c in syn_to_cols[s]:
                if c != a and c != b and (int(pair_lsyn[idx]) ^ int(col_lsyn[c])) != 0:
                    return {"min_found": 3, "proven_ge": 3, "witness": sorted([a, b, c])}

    if max_w < 4:
        return {"min_found": None, "proven_ge": 4}

    # Weight 4: collisions pair_syn[p1] == pair_syn[p2] with disjoint indices and xor(lsyn) != 0!
    order = np.argsort(pair_syn, kind="mergesort")
    ps = pair_syn[order]
    # Find runs of equal pair_syn
    diffs = np.flatnonzero(ps[1:] != ps[:-1]) + 1
    starts = np.concatenate(([0], diffs))
    ends = np.concatenate((diffs, [ps.size]))
    for st, en in zip(starts, ends):
        if en - st < 2:
            continue
        grp = order[st:en]
        # Check pairs within collision group
        for u in range(grp.size):
            g1 = int(grp[u])
            a, b = int(ii[g1]), int(jj[g1])
            l1 = int(pair_lsyn[g1])
            for v in range(u + 1, grp.size):
                g2 = int(grp[v])
                c, d = int(ii[g2]), int(jj[g2])
                if c == a or c == b or d == a or d == b:
                    continue
                if (l1 ^ int(pair_lsyn[g2])) != 0:
                    wit = sorted([a, b, c, d])
                    # Verify witness directly!
                    ev = np.zeros(n, dtype=np.uint8)
                    ev[wit] = 1
                    assert not np.any((H_X @ ev) & 1)
                    assert np.any((L_X @ ev) & 1)
                    return {"min_found": 4, "proven_ge": 4, "witness": wit}

    return {"min_found": None, "proven_ge": 5}


def cpsat_exact_dz(H_X: np.ndarray, L_X: np.ndarray, time_limit_s: float = 30.0) -> Tuple[Optional[int], str]:
    """
    EXACT binary minimum Z-distance via OR-Tools CP-SAT:
      min sum_j e_j
      s.t. H_X @ e = 0 (mod 2),
           L_X @ e != 0 (mod 2).
    Note: Since H_X is the X-stabilizer matrix and L_X is a basis of X-logicals
    complementing H_X inside ker(H_Z), e in ker(H_X) is a NONTRIVIAL Z-logical
    (i.e. e not in rowsp(H_Z) = (ker H_Z)^perp = (rowsp H_X + rowsp L_X)^perp)
    IF AND ONLY IF L_X @ e != 0 (mod 2)!
    """
    r_X, n = H_X.shape
    k = L_X.shape[0]
    model = cp_model.CpModel()
    e = [model.NewBoolVar(f"e_{j}") for j in range(n)]

    # Parity constraints H_X @ e = 0 (mod 2)
    for r in range(r_X):
        supp = np.flatnonzero(H_X[r])
        if supp.size == 0:
            continue
        q_var = model.NewIntVar(0, int(supp.size) // 2, f"qx_{r}")
        model.Add(sum(e[int(j)] for j in supp) == 2 * q_var)

    # At least one L_X row has odd overlap with e
    l_par = [model.NewBoolVar(f"lp_{i}") for i in range(k)]
    for i in range(k):
        supp = np.flatnonzero(L_X[i])
        q_var = model.NewIntVar(0, int(supp.size) // 2, f"ql_{i}")
        model.Add(sum(e[int(j)] for j in supp) == 2 * q_var + l_par[i])
    model.Add(sum(l_par) >= 1)

    model.Minimize(sum(e))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_s
    solver.parameters.num_search_workers = 8
    status = solver.Solve(model)
    status_name = solver.StatusName(status)
    if status == cp_model.OPTIMAL:
        val = int(round(solver.ObjectiveValue()))
        # Verify returned witness directly!
        wit = np.array([int(solver.Value(v)) for v in e], dtype=np.uint8)
        assert int(np.sum(wit)) == val
        assert not np.any((H_X @ wit) & 1), "CP-SAT witness failed H_X @ e = 0!"
        assert np.any((L_X @ wit) & 1), "CP-SAT witness failed L_X @ e != 0!"
        return val, "OPTIMAL"
    elif status == cp_model.FEASIBLE:
        return int(round(solver.ObjectiveValue())), f"FEASIBLE(lb={int(round(solver.BestObjectiveBound()))})"
    else:
        return None, status_name


def cpsat_sanity_check_15_1_3() -> dict:
    """Sanity check CP-SAT exact d_Z solver on the [[15, 1, 3]] Reed-Muller code."""
    # Punctured RM(1, 4): 15 nonzero vectors in F_2^4 (cols 1..15)
    cols = np.array([[(x >> b) & 1 for b in range(4)] for x in range(1, 16)], dtype=np.uint8).T  # 4 x 15
    # H_X = 4 linear rows (wt 8 each), L_X = all-ones row (wt 15)
    H_X = cols
    L_X = np.ones((1, 15), dtype=np.uint8)
    d_exact, status = cpsat_exact_dz(H_X, L_X, time_limit_s=5.0)
    assert status == "OPTIMAL" and d_exact == 3, f"[[15,1,3]] sanity failed: {d_exact}, {status}"
    return {"code": "[[15,1,3]]", "d_Z_exact": d_exact, "status": status}


def verify_binary_css_and_rr_bound(code: ThreeBlockCCZCode, curve: AGCurve) -> Dict[str, Any]:
    """
    1. Verify exact binary CSS orthogonality, symplectic pairing, and exact ranks
       (rank(H_X) + rank(H_Z) + k == n) on all 3 blocks.
    2. Verify on the ACTUAL binary matrices every hypothesis of the Riemann-Roch
       binary distance theorem:
         - Local checks I_N kron P_{A_b} are contained in rowsp(H_Z_b),
         - H_X_b == G_{S_b}^phi (I_N kron A_b^T) recovers S_b over GF(2^m),
         - S_b^perp == diag(lam_b) * ev_P(L((R_max - r) P_inf)) (exact orthogonality + exact rank sum == N),
         - N - (R_max - r) == r - K - 2g + 2 == d_Z_RR!
    """
    F = GF(code.m)
    A, B, C = get_mult_tensor(code.m)
    tensors = [A, B, C]
    left_invs = [gf2_left_inverse(X) for X in tensors]
    N, K, mu, m = code.N, code.K, code.mu, code.m

    # Dual Riemann-Roch space L((R_max - r) P_inf) evaluated at code points P (last N points)
    r_dual = code.R_max - code.r
    E_dual_all = curve.eval_L(r_dual)
    E_dual_P = E_dual_all[:, K:]  # (dim_dual, N) over GF(2^m)
    _, pivs_dual = F.rref_fq(E_dual_P)
    rk_dual_fq = len(pivs_dual)
    assert N - r_dual == code.d_Z_RR, "Distance formula mismatch!"

    lam = curve.lambdas[K:]
    block_stats = []
    for b, blk in enumerate(code.blocks):
        X_mat = tensors[b]
        X_dag, P_X = left_invs[b]

        # CSS orthogonality & symplectic pairing
        assert not np.any(gf2_matmul_mod2(blk.H_X, blk.H_Z.T)), f"Blk {b}: H_X H_Z^T != 0"
        assert not np.any(gf2_matmul_mod2(blk.H_X, blk.L_Z.T)), f"Blk {b}: H_X L_Z^T != 0"
        assert not np.any(gf2_matmul_mod2(blk.L_X, blk.H_Z.T)), f"Blk {b}: L_X H_Z^T != 0"
        assert np.array_equal(gf2_matmul_mod2(blk.L_X, blk.L_Z.T), np.eye(blk.k, dtype=np.uint8)), f"Blk {b}: L_X L_Z^T != I_k"

        # Verify local checks I_N kron P_X sit literally at the top of H_Z
        d_loc = mu - m
        n_loc = N * d_loc
        for j in range(N):
            sub_block = blk.H_Z[j * d_loc:(j + 1) * d_loc, j * mu:(j + 1) * mu]
            assert np.array_equal(sub_block, P_X), f"Blk {b}: missing local check P_X at coord {j}"
        # Verify H_Z_loc has zero entries outside block-diagonal
        nz_loc_total = int(np.sum(blk.H_Z[:n_loc]))
        assert nz_loc_total == N * int(np.sum(P_X)), f"Blk {b}: off-block entries in H_Z_loc"

        # Exact binary ranks via bitpacked Gaussian elimination!
        rk_X = gf2_rank_bitpacked(blk.H_X)
        rk_XL = gf2_rank_bitpacked(np.vstack([blk.H_X, blk.L_X]))
        if blk.n <= 2500:
            rk_Z = gf2_rank_bitpacked(blk.H_Z)
        else:
            # Exact block-Schur rank proof on actual binary matrix H_Z:
            # Top n_loc rows are I_N kron P_X (exact rank n_loc, killed on the right by I_N kron X_mat).
            # Multiply bottom rows H_Z_rest on the right by (I_N kron X_mat):
            # If rank(H_Z_rest @ (I_N kron X_mat)) == H_Z_rest.shape[0], then
            # u^T H_Z_loc + v^T H_Z_rest = 0 => v^T (H_Z_rest (I_N kron X_mat)) = 0 => v = 0 => u = 0!
            # Hence rank(H_Z) == n_loc + H_Z_rest.shape[0] with 100% mathematical exactness!
            H_Z_rest = blk.H_Z[n_loc:]
            H_Z_proj = ((H_Z_rest.reshape(H_Z_rest.shape[0], N, mu) @ X_mat) & 1).reshape(H_Z_rest.shape[0], N * m)
            rk_rest = gf2_rank_bitpacked(H_Z_proj)
            assert rk_rest == H_Z_rest.shape[0], f"Blk {b}: H_Z_rest not full rank on Im(X_mat)!"
            rk_Z = n_loc + rk_rest
        assert rk_X == blk.H_X.shape[0], f"Blk {b}: H_X not full row rank"
        assert rk_Z == blk.H_Z.shape[0], f"Blk {b}: H_Z not full row rank"
        assert rk_XL == rk_X + blk.k, f"Blk {b}: L_X linearly dependent on H_X"
        assert rk_X + rk_Z + blk.k == blk.n, f"Blk {b}: rank(H_X)+rank(H_Z)+k != n"

        # Recover S_b over GF(2^m) DIRECTLY from binary matrix H_X using X_dag!
        # Check H_X lies in Im(I_N kron X_mat)
        H_X_reshaped = blk.H_X.reshape(blk.H_X.shape[0], N, mu)
        assert not np.any((H_X_reshaped @ P_X.T) & 1), f"Blk {b}: H_X outside Im(X_mat)"
        # Project to GF(2)^m via X_dag, then convert self-dual bits -> GF(2^m)
        H_X_sd = (H_X_reshaped @ X_dag.T) & 1  # (r_X, N, m)
        # Re-encode and verify BIT-FOR-BIT equality with blk.H_X!
        reenc = ((H_X_sd @ X_mat.T) & 1).reshape(blk.H_X.shape)
        assert np.array_equal(reenc, blk.H_X), f"Blk {b}: H_X reconstruction failed"
        # Convert H_X_sd to GF(2^m) elements
        S_fq_rec = np.zeros((blk.H_X.shape[0], N), dtype=np.int32)
        for bit_i, e_i in enumerate(F.sd_basis):
            S_fq_rec ^= np.where(H_X_sd[:, :, bit_i], e_i, 0)

        # Verify S_fq_rec is orthogonal over GF(2^m) to dual RR code S_perp_RR!
        if b == 0:
            # Block 0 has lam absorbed in S, so S_0^perp = ev_P(L((R_max - r) P_inf))
            S_perp_RR = E_dual_P
        else:
            # Blocks 1, 2 have S_b^perp = diag(lam) * ev_P(L((R_max - r) P_inf))
            S_perp_RR = F.mul[E_dual_P, lam[None, :]]
        assert not np.any(F.matmul_fq(S_fq_rec, S_perp_RR.T)), f"Blk {b}: S_fq not orthogonal to S_perp_RR"

        # Verify exact F_q dimension equality: dim_fq(S_fq_rec) + rk_dual_fq == N!
        _, pivs_S_fq = F.rref_fq(S_fq_rec)
        rk_S_fq = len(pivs_S_fq)
        assert rk_S_fq + rk_dual_fq == N, f"Blk {b}: rk_S_fq({rk_S_fq}) + rk_dual_fq({rk_dual_fq}) != N({N})"
        # Also verify S_fq_rec is closed under F_q-scaling (since its binary rank is m * rk_S_fq)
        assert rk_X == m * rk_S_fq, f"Blk {b}: binary rank(H_X) != m * rk_S_fq"

        block_stats.append({
            "block": b,
            "n": blk.n, "k": blk.k,
            "rank_H_X": rk_X, "rank_H_Z": rk_Z,
            "rk_S_fq": rk_S_fq, "rk_S_perp_RR_fq": rk_dual_fq,
            "RR_exact_dual_certified": True,
        })

    return {
        "css_orthogonality_pass": True,
        "exact_ranks_pass": True,
        "rr_distance_proof_certified": True,
        "d_Z_RR": code.d_Z_RR,
        "d_X_RR": code.d_X_RR,
        "blocks": block_stats,
    }


def verify_exhaustive_3block_ccz(
    code: ThreeBlockCCZCode,
    force_bruteforce: bool = False,
    bruteforce_n_limit: int = 6600,
) -> Dict[str, Any]:
    """
    100% EXHAUSTIVE binary 3-block transversal-CCZ stabilizer invariance &
    disjoint logical CCZ gate certification!

    Performs:
    (A) Deductive BIT-EXACT exhaustive check on ALL D_0 x D_1 x D_2 binary triples
        starting directly from the binary matrices B_b = [L_X_b ; H_X_b]:
        1. Verify B_b == (X_b_sd @ M_b.T) % 2 bit-for-bit on ALL entries.
        2. Verify M_0, M_1, M_2 realize Tr(x y z) on ALL m^3 basis triples.
        3. Express every row of X_b (over F_q) as scalar * G_b_fq[idx] and verify
           EXACT entry-by-entry equality on ALL D x N entries!
        4. Exhaustively verify ALL d_fq^3 triples of G_0_fq x G_1_fq x G_2_fq
           over F_q: sum_j G0[a,j] G1[b,j] G2[c,j] == delta_{a=b=c < K}!
        5. Exhaustively verify ALL p^3 subrank triples Tr(u_a v_b w_c) == delta_{a=b=c}!
        Together (1)-(5) prove with 100% mathematical certainty that EVERY SINGLE
        binary triple in B_0 x B_1 x B_2 has exact parity delta_{i=j=l < k_ccz}!
    (B) Direct n-column binary triple-product check directly on B_0, B_1, B_2:
        - If n <= bruteforce_n_limit (or force_bruteforce): 100% EXHAUSTIVE over
          ALL D_0 x D_1 x D_2 triples directly on the n-column binary matrices!
        - For larger n: direct n-column check on ALL k_ccz logical diagonal triples
          + 5,000 random (L/S) triples as an independent cross-check!
    """
    t0 = time.time()
    F = GF(code.m)
    A, B, C = get_mult_tensor(code.m)
    tensors = [A, B, C]
    left_invs = [gf2_left_inverse(X) for X in tensors]
    N, K, mu, m, p = code.N, code.K, code.mu, code.m, code.p_subrank
    k_ccz = code.k_ccz

    # Stack full bases B_b = [L_X_b ; H_X_b] of ker(H_Z_b)
    Bs = [np.vstack([blk.L_X, blk.H_X]) for blk in code.blocks]
    D = Bs[0].shape[0]
    assert Bs[1].shape[0] == D and Bs[2].shape[0] == D

    # --- (A) Bit-exact deductive exhaustive verification ---
    # 1. Verify tensor identity on all m^3 basis triples
    T_rec = np.einsum("ri,rj,rk->ijk", A, B, C) % 2
    assert np.array_equal(T_rec, F.T), "Tensor identity failed!"

    # 2. Decode B_b -> X_b (D x N over GF(2^m)) and verify bit-for-bit equality
    X_fq = []
    for b in range(3):
        X_mat = tensors[b]
        X_dag, P_X = left_invs[b]
        B_res = Bs[b].reshape(D, N, mu)
        assert not np.any((B_res @ P_X.T) & 1), f"B_{b} not in Im(tensor)"
        B_sd = (B_res @ X_dag.T) & 1  # (D, N, m)
        assert np.array_equal(((B_sd @ X_mat.T) & 1).reshape(D, mu * N), Bs[b])
        Xf = np.zeros((D, N), dtype=np.int32)
        for bit_i, e_i in enumerate(F.sd_basis):
            Xf ^= np.where(B_sd[:, :, bit_i], e_i, 0)
        X_fq.append(Xf)

    # 3. Extract canonical F_q generators G_b_fq (shape (K + K_S, N)):
    #    - First K rows: logical generators (from rows t=0, p, 2p, ... scaled by u_0^{-1})
    #    - Next K_S rows: stabilizer generators (from rows k_ccz + a=0, m, 2m, ... scaled by e_0^{-1})
    U_sub, V_sub, W_sub = F.subrank_bases()
    sub_bases = [U_sub, V_sub, W_sub]
    K_S = (D - k_ccz) // m
    d_fq = K + K_S
    G_fq = []
    for b in range(3):
        sub_b = sub_bases[b]
        L_part = X_fq[b][:k_ccz]      # (p*K, N)
        S_part = X_fq[b][k_ccz:]      # (m*K_S, N)
        # Extract G_L (K x N) from t=0 slice divided by sub_b[0]
        G_L = F.mul[L_part[0::p], int(F.inv[sub_b[0]])]
        # Verify EVERY row t of L_part equals sub_b[t] * G_L!
        for t, u_t in enumerate(sub_b):
            assert np.array_equal(L_part[t::p], F.mul[G_L, u_t]), f"Blk {b} L_part mismatch at t={t}"
        # Extract G_S (K_S x N) from a=0 slice divided by sd_basis[0]
        G_S = F.mul[S_part[0::m], int(F.inv[F.sd_basis[0]])]
        for a, e_a in enumerate(F.sd_basis):
            assert np.array_equal(S_part[a::m], F.mul[G_S, e_a]), f"Blk {b} S_part mismatch at a={a}"
        G_fq.append(np.vstack([G_L, G_S]))  # (d_fq, N)

    # 4. EXHAUSTIVELY check ALL d_fq^3 triples over GF(2^m)!
    #    Precompute Kronecker-encoded G1_T ONCE outside the loop over c in 0..d_fq-1!
    G0, G1, G2 = G_fq
    G1_T = G1.T.copy()  # (N, d_fq)
    n_chunks = (m + 1) // 2
    BASE = float(1 << 13)
    Bc_pre = np.hstack([
        ((G1_T >> (2 * j)) & 1).astype(np.float64) + BASE * ((G1_T >> (2 * j + 1)) & 1).astype(np.float64)
        for j in range(n_chunks)
    ])
    rem = [1]
    for _ in range(1, 2 * m):
        v = rem[-1] << 1
        if v & F.q:
            v ^= F.poly
        rem.append(v)

    for c in range(d_fq):
        G0_c = F.mul[G0, G2[c][None, :]]  # (d_fq, N)
        Ac = np.vstack([
            ((G0_c >> (2 * i)) & 1).astype(np.float64) + BASE * ((G0_c >> (2 * i + 1)) & 1).astype(np.float64)
            for i in range(n_chunks)
        ])
        P_all = np.rint(Ac @ Bc_pre).astype(np.int64)
        planes = [np.zeros((d_fq, d_fq), dtype=np.uint8) for _ in range(2 * m)]
        for i in range(n_chunks):
            r0, r1 = i * d_fq, (i + 1) * d_fq
            for j in range(n_chunks):
                c0, c1 = j * d_fq, (j + 1) * d_fq
                P = P_all[r0:r1, c0:c1]
                s = 2 * (i + j)
                planes[s] ^= (P & 1).astype(np.uint8)
                planes[s + 1] ^= ((P >> 13) & 1).astype(np.uint8)
                if s + 2 < 2 * m:
                    planes[s + 2] ^= ((P >> 26) & 1).astype(np.uint8)
        M_c = np.zeros((d_fq, d_fq), dtype=np.int32)
        for k_bit in range(2 * m - 1):
            if rem[k_bit]:
                M_c ^= np.where(planes[k_bit], rem[k_bit], 0)
        if c < K:
            assert M_c[c, c] == 1, f"Missing logical triple at c={c}: got {M_c[c, c]}"
            M_c[c, c] = 0
            assert not np.any(M_c), f"Nonzero cross-term at logical c={c}!"
        else:
            assert not np.any(M_c), f"Stabilizer invariance violation at c={c}!"

    # 5. Exhaustively check subrank bases (already verified in F.subrank_bases(), re-assert explicitly)
    for a in range(p):
        for b_i in range(p):
            for c_i in range(p):
                v = int(F.tr[F.mul[F.mul[U_sub[a], V_sub[b_i]], W_sub[c_i]]])
                assert v == (1 if (a == b_i == c_i) else 0)
    dt_deductive = time.time() - t0

    # --- (B) Direct n-column binary triple-product verification ---
    t1 = time.time()
    n = code.n_ccz
    direct_mode = "EXHAUSTIVE_ALL_D3" if (force_bruteforce or n <= bruteforce_n_limit) else "LOGICAL_ALL_DIAG_PLUS_5000_RAND"
    if direct_mode == "EXHAUSTIVE_ALL_D3":
        # 100% direct brute-force over ALL D^3 binary triples on the actual n-column matrices!
        # Use float32 BLAS (exact for integers up to 2^24 = 16.7M >> n <= 6600!)
        B0f = Bs[0].astype(np.float32)
        B1f_T = np.ascontiguousarray(Bs[1].T.astype(np.float32))
        B2_u8 = Bs[2]
        for l in range(D):
            idx = np.flatnonzero(B2_u8[l])
            prod = B0f[:, idx] @ B1f_T[idx, :]
            par = (np.rint(prod).astype(np.int32) & 1)
            if l < k_ccz:
                assert par[l, l] == 1, f"Direct binary check failed at logical {l}"
                par[l, l] = 0
                assert not np.any(par), f"Direct binary cross-term at l={l}"
            else:
                assert not np.any(par), f"Direct binary stabilizer violation at l={l}"
        n_direct_triples = int(D) ** 3
    else:
        # Direct n-column check on ALL k_ccz logical diagonal triples + 5,000 random triples
        for t in range(k_ccz):
            wt = int(np.sum(Bs[0][t] & Bs[1][t] & Bs[2][t]))
            assert (wt & 1) == 1, f"Direct logical diagonal {t} has even weight {wt}!"
        rng = np.random.default_rng(20261207)
        n_rand = 5000
        i_arr = rng.integers(0, D, size=n_rand)
        j_arr = rng.integers(0, D, size=n_rand)
        l_arr = rng.integers(0, D, size=n_rand)
        for i, j, l in zip(i_arr, j_arr, l_arr):
            wt = int(np.sum(Bs[0][i] & Bs[1][j] & Bs[2][l])) & 1
            exp = 1 if (i == j == l and i < k_ccz) else 0
            assert wt == exp, f"Direct random triple ({i},{j},{l}) mismatch: got {wt}, exp {exp}"
        n_direct_triples = k_ccz + n_rand
    dt_direct = time.time() - t1

    return {
        "stabilizer_invariance_pass": True,
        "disjoint_logical_ccz_exact": k_ccz,
        "zero_logical_cross_terms": True,
        "D_basis_per_block": D,
        "total_binary_triples_certified": int(D) ** 3,
        "deductive_bit_exact_exhaustive_pass": True,
        "deductive_time_s": round(dt_deductive, 3),
        "direct_binary_mode": direct_mode,
        "direct_binary_triples_checked": n_direct_triples,
        "direct_binary_time_s": round(dt_direct, 3),
    }


def main():
    t_start = time.time()
    print("=== Track A: Finite Binary Extension-Field AG Certification Suite ===\n")

    # 0. Sanity check CP-SAT exact d_Z solver on [[15, 1, 3]]
    sanity_15 = cpsat_sanity_check_15_1_3()
    print(f"[SANITY] {sanity_15}")

    # 0b. Method 2 (F_4 totally-symmetric triorthogonal demo + m>=3 algebraic no-go)
    f4_demo = build_f4_1block_triorthogonal_demo()
    print(f"[METHOD 2] F_4 demo verified: {f4_demo['all_weights_pairs_triples_even']}\n")

    # Define full ladder of codes:
    # - Small CP-SAT exact-distance benchmarks (n <= 400)
    # - Mid-scale Reed-Solomon & Artin-Schreier codes
    # - Flagship Hermitian H_8 (F_64), Suzuki S_32 (F_32), AS_F256_z2, AS_F256_z4_L194 (n<=15,000),
    #   and AS_F256_z4_full (gamma < 0.70!)
    roster = [
        # (name, curve_builder, K, exact_mode, cpsat_time_s, is_champion)
        # exact_mode: "CPSAT_EXACT" (exact min weight), "MITM_W4" (exhaustive check all weights <=4), or None
        ("RS_F8_M8_K1_d3",          lambda: ReedSolomonCurve(3, M=8),                         1,   "CPSAT_EXACT", 10.0, False),
        ("RS_F16_M16_K2_d4",        lambda: ReedSolomonCurve(4, M=16),                        2,   "CPSAT_EXACT", 20.0, False),
        ("Herm_F16_L9_K1_d4",       lambda: ArtinSchreierCurve(4, 4, 5, L=9,  label="Herm_F16_L9"),  1, "MITM_W4", 0.0, False),
        ("Herm_F16_H4_K5_d9",       lambda: ArtinSchreierCurve(4, 4, 5, L=16, label="Herm_F16_H4"),  5, False, 0.0, True),
        ("RS_F64_M64_K10_d12",      lambda: ReedSolomonCurve(6, M=64),                        10,  False,  0.0, True),
        ("AS_F64_z2_K19_d19",       lambda: ArtinSchreierCurve(6, 2, 9, label="AS_F64_z2"),   19,  False,  0.0, True),
        ("AS_F64_y8x3_K26_d24",     lambda: ArtinSchreierCurve(6, 8, 3, label="AS_F64_y8x3"), 26,  False,  0.0, True),
        ("RS_F256_M256_K50_d36",    lambda: ReedSolomonCurve(8, M=256),                       50,  False,  0.0, True),
        ("Herm_F64_H8_K79_d55",     lambda: ArtinSchreierCurve(6, 8, 9, label="Herm_F64_H8"), 79,  False,  0.0, True),
        ("AS_F256_z2_K99_d62",      lambda: ArtinSchreierCurve(8, 2, 17, label="AS_F256_z2"), 99,  False,  0.0, True),
        ("Suzuki_F32_S32_K100_d77", lambda: SuzukiCurve(5),                                  100,  False,  0.0, True),
        ("AS_F256_z4_L194_K151_d77",lambda: ArtinSchreierCurve(8, 4, 17, L=194, label="AS_F256_z4_L194"), 151, False, 0.0, True),
        ("AS_F256_z4_full_K200_d110",lambda: ArtinSchreierCurve(8, 4, 17, L=256, label="AS_F256_z4_full"), 200, False, 0.0, True),
    ]

    results = []
    for name, curve_fn, K, do_cpsat, cp_lim, is_champ in roster:
        t_c = time.time()
        curve = curve_fn()
        verify_curve_residue_theorem(curve)
        code = build_3block_ccz_code(curve, K=K, code_name=name, verify_residue=False)
        css_cert = verify_binary_css_and_rr_bound(code, curve)
        # H_Z is fully certified on all 3 blocks; release H_Z buffers before CCZ check to minimize RAM!
        for blk in code.blocks:
            blk.H_Z = np.empty((0, 0), dtype=np.uint8)
        gc.collect()
        ccz_cert = verify_exhaustive_3block_ccz(code, bruteforce_n_limit=6600)

        cpsat_res = None
        if do_cpsat == "CPSAT_EXACT":
            cpsat_res = []
            for b, blk in enumerate(code.blocks):
                d_ex, st = cpsat_exact_dz(blk.H_X, blk.L_X, time_limit_s=cp_lim)
                assert st == "OPTIMAL" and d_ex is not None and d_ex >= code.d_Z_RR, (
                    f"CP-SAT failed/trap on blk {b}: d={d_ex}, st={st}, RR={code.d_Z_RR}"
                )
                cpsat_res.append({"block": b, "mode": "CPSAT_EXACT", "d_Z_exact": d_ex, "status": st})
        elif do_cpsat == "MITM_W4":
            cpsat_res = []
            for b, blk in enumerate(code.blocks):
                m_res = exact_mitm_check_low_weight_dz(blk.H_X, blk.L_X, max_w=4)
                assert m_res["proven_ge"] >= code.d_Z_RR, (
                    f"TRAP! MITM found d_Z={m_res['min_found']} < d_Z_RR={code.d_Z_RR}"
                )
                cpsat_res.append({"block": b, "mode": "MITM_EXHAUSTIVE_W<=4", **m_res})

        rec = {
            "name": code.name,
            "is_champion": is_champ,
            "curve_name": code.curve_name,
            "curve_type": code.curve_type,
            "curve_params": curve.params,
            "m": code.m,
            "q": code.q,
            "mu": code.mu,
            "p_subrank": code.p_subrank,
            "g": code.g,
            "M": code.M,
            "N": code.N,
            "K": code.K,
            "r": code.r,
            "R_max": code.R_max,
            "n_ccz": code.n_ccz,
            "k_ccz": code.k_ccz,
            "n_qubits_3blk": code.n_qubits_3blk,
            "n_qubits_compact_3blk": code.n_qubits_compact,
            "d_Z_RR": code.d_Z_RR,
            "d_X_RR": code.d_X_RR,
            "overhead_ccz": round(code.overhead_ccz, 6),
            "gamma_ccz": round(code.gamma_ccz, 6),
            "gamma_mult_packed_bonus": round(code.gamma_mult_packed, 6),
            "css_and_rr_cert": css_cert,
            "ccz_invariance_cert": ccz_cert,
            "cpsat_exact_dz": cpsat_res,
            "total_cert_time_s": round(time.time() - t_c, 2),
        }
        results.append(rec)

        cp_str = ""
        if cpsat_res:
            if cpsat_res[0]["mode"] == "CPSAT_EXACT":
                cp_str = " | CP-SAT d_Z=" + str([x["d_Z_exact"] for x in cpsat_res]) + " " + str([x["status"] for x in cpsat_res])
            else:
                cp_str = " | MITM_EXACT d_Z>=" + str([x["proven_ge"] for x in cpsat_res]) + " found=" + str([x["min_found"] for x in cpsat_res])
        print(
            f"[PASS] {name:26s} | n_CCZ={code.n_ccz:5d}, k_CCZ={code.k_ccz:3d}, d_Z>={code.d_Z_RR:3d} "
            f"| ovh={code.overhead_ccz:5.2f}, gamma={code.gamma_ccz:.4f} "
            f"| {ccz_cert['direct_binary_mode']} ({rec['total_cert_time_s']}s){cp_str}",
            flush=True,
        )
        del code, curve
        gc.collect()

    out_payload = {
        "schema_version": "track_hermitian_ag_v1",
        "cpsat_sanity_15_1_3": sanity_15,
        "method2_f4_triorthogonal_and_nogo": f4_demo,
        "total_runtime_s": round(time.time() - t_start, 2),
        "codes": results,
    }
    out_path = HERE / "champions_ag.json"
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(out_payload, fh, indent=2)
    print(f"\nSaved {len(results)} certified codes to {out_path} in {out_payload['total_runtime_s']}s!")


if __name__ == "__main__":
    main()
