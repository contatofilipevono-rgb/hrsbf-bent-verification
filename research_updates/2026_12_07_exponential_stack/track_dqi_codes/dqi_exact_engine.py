"""
dqi_exact_engine.py
===================
Exact Finite-Size Decoded Quantum Interferometry (DQI) Engine & 2^n Statevector Verifier.

Implements:
1. Exact DQI tridiagonal weight-vector eigenvalue optimization for binary MAX-XORSAT
   and p-ary Optimal Polynomial Intersection (OPI) / MAX-LINSAT.
2. Exact finite-size DQI Gram & observable matrices for ANY binary matrix B (m x n),
   target vector v, decoding radius ell, and deterministic decoder D(s) -> y_hat:
   - Mode 1 (Post-selected on clean uncomputation r(y) = y ^ D(B^T y) == 0),
   - Mode 2 (No post-selection / tracing out the ancilla register E).
3. Exact 2^n quantum statevector simulator via Fast Walsh-Hadamard Transform (FWHT)
   over all residual sectors r(y), verifying analytic <s_DQI> to machine precision (< 1e-12).
4. Monte Carlo empirical DQI matrix estimator for large codes (m up to 500+) with
   imperfect practical decoders (e.g., ldpc BpOsdDecoder), measuring both p_k and
   edge-correlated transition rates q_{k,k+1} and residual-match rates q^res_{k,k+1}.
"""

from __future__ import annotations

import itertools
import json
import math
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np
from scipy.linalg import eigh


# =============================================================================
# 1. Exact Tridiagonal DQI Formulas (Binary MAX-XORSAT & p-ary OPI)
# =============================================================================

def dqi_tridiagonal_matrix(m: int, ell: int, p: int = 2, r: int = 1) -> np.ndarray:
    """
    Build the exact (ell+1) x (ell+1) symmetric tridiagonal DQI matrix A^(m, ell, d)
    for MAX-LINSAT / OPI over F_p with r allowed values per constraint (binary XORSAT: p=2, r=1).

    Under strict semicircle condition (dual distance d_perp > 2*ell + 1):
        E[s(x)] / m = r/p + (sqrt(r*(p-r)) / p) * (w^T A w) / m
    """
    if ell < 0 or ell > m:
        raise ValueError(f"ell={ell} must satisfy 0 <= ell <= m={m}")
    d = (p - 2 * r) / math.sqrt(r * (p - r))
    A = np.zeros((ell + 1, ell + 1), dtype=np.float64)
    for k in range(ell + 1):
        A[k, k] = k * d
        if k < ell:
            off = math.sqrt((k + 1) * (m - k))
            A[k, k + 1] = off
            A[k + 1, k] = off
    return A


def dqi_optimal_weights(m: int, ell: int, p: int = 2, r: int = 1) -> Tuple[np.ndarray, float, float]:
    """
    Return (w_opt, lambda_max, expected_sat_frac) for the exact finite-m tridiagonal DQI matrix.
    """
    A = dqi_tridiagonal_matrix(m, ell, p=p, r=r)
    evals, evecs = eigh(A)
    lam_max = float(evals[-1])
    w_opt = evecs[:, -1].copy()
    if w_opt[0] < 0:
        w_opt = -w_opt
    sat_frac = (r / p) + (math.sqrt(r * (p - r)) / p) * (lam_max / m)
    return w_opt, lam_max, float(sat_frac)


def dqi_semicircle_limit(m: int, ell: int, p: int = 2, r: int = 1) -> float:
    """
    Asymptotic DQI semicircle law for E[s]/m as m -> inf with rho = ell/m fixed.
    For p=2, r=1: 1/2 + sqrt(ell*(m-ell)) / m (capped at 1.0 for ell >= m/2).
    For general (p, r): (sqrt((r/p)*(1-rho)) + sqrt((1 - r/p)*rho))^2 for rho <= 1 - r/p.
    """
    rho = ell / m
    q = r / p
    if rho >= 1.0 - q:
        return 1.0
    val = (math.sqrt(q * (1.0 - rho)) + math.sqrt((1.0 - q) * rho)) ** 2
    return float(min(1.0, val))


# =============================================================================
# 2. Fast Bit-Packing & Exact Syndrome Lookup Decoders
# =============================================================================

def pack_rows_to_ints(M: np.ndarray) -> List[int]:
    """Pack each row of binary matrix M (r x c) into a Python int (bit j = M[i, j])."""
    rows = []
    for row in M:
        val = 0
        for j, bit in enumerate(row):
            if int(bit) & 1:
                val |= (1 << j)
        rows.append(val)
    return rows


def build_exact_lut_decoder(B: np.ndarray, ell_lut: int) -> Callable[[int], int]:
    """
    Build a deterministic minimum-weight syndrome lookup-table decoder D: s_int -> y_int
    for parity-check matrix H_dec = B^T (n x m), covering all weights 0..ell_lut.
    For colliding syndromes (when d_perp <= 2*ell_lut), deterministically picks the
    lexicographically smallest minimum-weight error vector.
    Returns a callable mapping integer syndrome s_int -> integer error y_int.
    """
    m, n = B.shape
    row_ints = pack_rows_to_ints(B)  # row_ints[i] = B^T e_i (n-bit int)
    lut: Dict[int, int] = {0: 0}
    for k in range(1, ell_lut + 1):
        for comb in itertools.combinations(range(m), k):
            s = 0
            y = 0
            for idx in comb:
                s ^= row_ints[idx]
                y |= (1 << idx)
            if s not in lut:
                lut[s] = y

    def decode(s_int: int) -> int:
        return lut.get(s_int, 0)

    return decode


def wrap_array_decoder(
    array_decoder: Callable[[np.ndarray], np.ndarray],
    n: int,
    m: int,
) -> Callable[[int], int]:
    """Wrap a numpy-array decoder (s_vec[n] -> y_hat[m]) into an integer-keyed cached decoder."""
    cache: Dict[int, int] = {}

    def decode(s_int: int) -> int:
        if s_int in cache:
            return cache[s_int]
        s_vec = np.array([(s_int >> j) & 1 for j in range(n)], dtype=np.uint8)
        y_vec = array_decoder(s_vec)
        y_int = 0
        for i in range(m):
            if int(y_vec[i]) & 1:
                y_int |= (1 << i)
        cache[s_int] = y_int
        return y_int

    return decode


# =============================================================================
# 3. Exact Finite-Size DQI Matrices (Arbitrary B, v, ell, and Decoder D)
# =============================================================================

@dataclass
class ExactDQIMatrixResult:
    m: int
    n: int
    ell: int
    p_k: np.ndarray                    # exact decoding success rate at each weight k=0..ell
    M_post: np.ndarray                 # (ell+1)x(ell+1) observable matrix in post-selected sector (r=0)
    G_post: np.ndarray                 # diag(p_k)
    M_nopost: np.ndarray               # (ell+1)x(ell+1) observable matrix with ancilla traced out
    w_tridiag: np.ndarray              # optimal weights from ideal tridiagonal matrix
    w_post_opt: np.ndarray             # optimal weights for Mode 1 (post-selected)
    w_nopost_opt: np.ndarray           # optimal weights for Mode 2 (no post-selection)
    sat_tridiag_ideal: float           # ideal tridiagonal prediction
    sat_semicircle: float              # asymptotic semicircle prediction
    sat_post_with_w_tridiag: float     # Mode 1 exact <s/m> using ideal w_tridiag
    sat_post_opt: float                # Mode 1 exact <s/m> using optimized w_post_opt
    P_post_with_w_tridiag: float       # post-selection success probability using w_tridiag
    P_post_opt: float                  # post-selection success probability using w_post_opt
    sat_nopost_with_w_tridiag: float   # Mode 2 exact <s/m> using ideal w_tridiag
    sat_nopost_opt: float              # Mode 2 exact <s/m> using optimized w_nopost_opt


def _eval_rayleigh(M: np.ndarray, G: np.ndarray, w: np.ndarray) -> float:
    denom = float(w @ G @ w)
    if denom <= 1e-15:
        return 0.0
    return float((w @ M @ w) / denom)


def _solve_max_gen_eig(M: np.ndarray, G: np.ndarray) -> Tuple[np.ndarray, float]:
    """Maximize (w^T M w) / (w^T G w) safely even when some diagonal entries of G are 0."""
    diag_g = np.diag(G)
    active = np.where(diag_g > 1e-14)[0]
    if len(active) == 0:
        w = np.zeros(M.shape[0], dtype=np.float64)
        w[0] = 1.0
        return w, 0.0
    M_sub = M[np.ix_(active, active)]
    G_sub = G[np.ix_(active, active)]
    evals, evecs = eigh(M_sub, G_sub)
    lam = float(evals[-1])
    w_sub = evecs[:, -1]
    w = np.zeros(M.shape[0], dtype=np.float64)
    w[active] = w_sub
    norm = np.linalg.norm(w)
    if norm > 0:
        w /= norm
    if w[active[0]] < 0:
        w = -w
    return w, lam


def compute_exact_dqi_matrices(
    B: np.ndarray,
    v: np.ndarray,
    ell: int,
    decoder: Callable[[int], int],
) -> ExactDQIMatrixResult:
    """
    Compute the EXACT finite-size DQI matrices for ANY binary matrix B (m x n),
    target v (length m), radius ell, and deterministic integer decoder D(s_int) -> y_int.

    Handles ALL finite-size effects exactly:
      - dual codewords of weight <= 2*ell + 1 (including exact v-dependent phase (-1)^{v.c}),
      - syndrome collisions when d_perp <= 2*ell,
      - imperfect decoders (e.g. BpOsdDecoder) with arbitrary failure patterns.
    """
    m, n = B.shape
    row_ints = pack_rows_to_ints(B)
    v_int = sum((int(v[i]) & 1) << i for i in range(m))

    # Enumerate all y of weight 0..ell
    # Map (residual_int, syndrome_int) -> (k, y_int, phase_sign)
    # By injectivity of y -> (y ^ D(s), s), every key is UNIQUE!
    state_map: Dict[Tuple[int, int], Tuple[int, int, int]] = {}
    p_counts = np.zeros(ell + 1, dtype=np.int64)
    binom_k = np.array([math.comb(m, k) for k in range(ell + 1)], dtype=np.float64)
    inv_sqrt_binom = 1.0 / np.sqrt(binom_k)

    for k in range(ell + 1):
        for comb in itertools.combinations(range(m), k):
            s = 0
            y = 0
            for idx in comb:
                s ^= row_ints[idx]
                y |= (1 << idx)
            y_hat = decoder(s)
            r = y ^ y_hat
            if r == 0:
                p_counts[k] += 1
            phase = -1 if ((v_int & y).bit_count() & 1) else 1
            state_map[(r, s)] = (k, y, phase)

    p_k = p_counts / binom_k
    G_post = np.diag(p_k)
    M_post = np.zeros((ell + 1, ell + 1), dtype=np.float64)
    M_nopost = np.zeros((ell + 1, ell + 1), dtype=np.float64)

    # Precompute (-1)^{v_i}
    v_signs = [(-1 if (int(v[i]) & 1) else 1) for i in range(m)]

    # Exact observable matrix accumulation:
    # <r', s' | (-1)^{v_i} X_S^{b_i} | r, s> = delta_{r', r} * delta_{s', s ^ b_i} * (-1)^{v_i}
    for (r, s), (k, y, phase) in state_map.items():
        c_k = inv_sqrt_binom[k]
        for i in range(m):
            s_next = s ^ row_ints[i]
            match = state_map.get((r, s_next))
            if match is not None:
                k2, _y2, phase2 = match
                contrib = (phase * phase2 * v_signs[i]) * c_k * inv_sqrt_binom[k2]
                M_nopost[k, k2] += contrib
                if r == 0:
                    M_post[k, k2] += contrib

    # Symmetrize numerically (already exact up to FP rounding)
    M_post = 0.5 * (M_post + M_post.T)
    M_nopost = 0.5 * (M_nopost + M_nopost.T)

    w_tridiag, _, sat_tridiag_ideal = dqi_optimal_weights(m, ell)
    sat_semicircle = dqi_semicircle_limit(m, ell)

    w_post_opt, lam_post_opt = _solve_max_gen_eig(M_post, G_post)
    evals_np, evecs_np = eigh(M_nopost)
    lam_nopost_opt = float(evals_np[-1])
    w_nopost_opt = evecs_np[:, -1].copy()
    if w_nopost_opt[0] < 0:
        w_nopost_opt = -w_nopost_opt

    f_post_tridiag = _eval_rayleigh(M_post, G_post, w_tridiag)
    f_nopost_tridiag = float(w_tridiag @ M_nopost @ w_tridiag)

    return ExactDQIMatrixResult(
        m=m,
        n=n,
        ell=ell,
        p_k=p_k,
        M_post=M_post,
        G_post=G_post,
        M_nopost=M_nopost,
        w_tridiag=w_tridiag,
        w_post_opt=w_post_opt,
        w_nopost_opt=w_nopost_opt,
        sat_tridiag_ideal=sat_tridiag_ideal,
        sat_semicircle=sat_semicircle,
        sat_post_with_w_tridiag=0.5 + f_post_tridiag / (2.0 * m),
        sat_post_opt=0.5 + lam_post_opt / (2.0 * m),
        P_post_with_w_tridiag=float(w_tridiag @ G_post @ w_tridiag),
        P_post_opt=float(w_post_opt @ G_post @ w_post_opt),
        sat_nopost_with_w_tridiag=0.5 + f_nopost_tridiag / (2.0 * m),
        sat_nopost_opt=0.5 + lam_nopost_opt / (2.0 * m),
    )


# =============================================================================
# 4. 100% Exact 2^n Quantum Statevector Simulator (FWHT over Residual Sectors)
# =============================================================================

def fwht_normalized(vec: np.ndarray) -> np.ndarray:
    """
    Exact in-place-style Fast Walsh-Hadamard Transform applying H^{otimes n} to a length-2^n vector.
    Bit j of index x corresponds to qubit j.
    """
    a = vec.astype(np.float64, copy=True)
    N = a.shape[0]
    n = int(round(math.log2(N)))
    assert (1 << n) == N
    h = 1
    while h < N:
        a = a.reshape(-1, 2 * h)
        u = a[:, :h].copy()
        v = a[:, h:]
        a[:, :h] = u + v
        a[:, h:] = u - v
        h <<= 1
    a = a.reshape(N)
    a /= math.sqrt(N)
    return a


def exact_sat_counts_all_x(B: np.ndarray, v: np.ndarray) -> np.ndarray:
    """
    Compute exact number of satisfied constraints s(x) for ALL x in {0, ..., 2^n - 1}.
    Vectorized in O(m * 2^n) bit operations; instant for n <= 16.
    """
    m, n = B.shape
    N = 1 << n
    xs = np.arange(N, dtype=np.uint32)
    sat = np.zeros(N, dtype=np.int32)
    row_ints = pack_rows_to_ints(B)
    for i in range(m):
        # parity of (row_ints[i] & x)
        masked = xs & np.uint32(row_ints[i])
        # vectorized popcount for up to 16-bit ints
        parity = np.zeros(N, dtype=np.uint8)
        tmp = masked.copy()
        for _ in range(n):
            parity ^= (tmp & np.uint32(1)).astype(np.uint8)
            tmp >>= np.uint32(1)
        sat += (parity == (int(v[i]) & 1)).astype(np.int32)
    return sat


@dataclass
class StatevectorVerifyResult:
    n: int
    m: int
    ell: int
    P_post_sv: float
    sat_post_sv: float
    sat_nopost_sv: float
    std_post_sv: float
    std_nopost_sv: float
    opt_sat_frac: float
    prob_opt_post: float
    prob_opt_nopost: float
    prob_opt_random: float
    num_residual_sectors: int


def simulate_dqi_statevector_exact(
    B: np.ndarray,
    v: np.ndarray,
    ell: int,
    w: np.ndarray,
    decoder: Callable[[int], int],
) -> StatevectorVerifyResult:
    """
    100% EXACT quantum statevector simulation of the full DQI circuit:
      |0^m>|0^n> -> sum_{|y|<=ell} (w_|y| / sqrt(C(m,|y|))) (-1)^{v.y} |y>|B^T y>
                 -> uncompute E via D(s): |y ^ D(B^T y)>|B^T y>
                 -> apply H^{otimes n} on register S
                 -> measure S (both Mode 1 post-selected on E=0^m and Mode 2 tracing out E).
    """
    m, n = B.shape
    N = 1 << n
    row_ints = pack_rows_to_ints(B)
    v_int = sum((int(v[i]) & 1) << i for i in range(m))
    inv_sqrt_binom = [1.0 / math.sqrt(math.comb(m, k)) for k in range(ell + 1)]

    # Group amplitudes by exact residual r = y ^ D(B^T y)
    sectors: Dict[int, List[Tuple[int, float]]] = {}
    for k in range(ell + 1):
        wk = float(w[k])
        if wk == 0.0:
            continue
        amp_mag = wk * inv_sqrt_binom[k]
        for comb in itertools.combinations(range(m), k):
            s = 0
            y = 0
            for idx in comb:
                s ^= row_ints[idx]
                y |= (1 << idx)
            r = y ^ decoder(s)
            sign = -1.0 if ((v_int & y).bit_count() & 1) else 1.0
            sectors.setdefault(r, []).append((s, sign * amp_mag))

    # Apply exact H^{otimes n} to every residual sector
    prob_nopost = np.zeros(N, dtype=np.float64)
    prob_post = np.zeros(N, dtype=np.float64)
    P_post = 0.0

    for r, entries in sectors.items():
        psi_r = np.zeros(N, dtype=np.float64)
        for s, amp in entries:
            psi_r[s] += amp
        psi_x = fwht_normalized(psi_r)
        probs_r = psi_x * psi_x
        prob_nopost += probs_r
        if r == 0:
            P_post = float(np.sum(probs_r))
            if P_post > 1e-15:
                prob_post = probs_r / P_post

    # Sanity check unitarity (sum of prob_nopost == sum w_k^2 == 1)
    total_prob = float(np.sum(prob_nopost))
    assert abs(total_prob - float(np.dot(w, w))) < 1e-12, f"Unitarity violation: {total_prob}"

    sat_counts = exact_sat_counts_all_x(B, v)
    sat_fracs = sat_counts / float(m)
    max_sat = int(np.max(sat_counts))
    opt_mask = (sat_counts == max_sat)

    mean_post = float(np.dot(prob_post, sat_fracs)) if P_post > 1e-15 else 0.0
    var_post = float(np.dot(prob_post, (sat_fracs - mean_post) ** 2)) if P_post > 1e-15 else 0.0

    mean_nopost = float(np.dot(prob_nopost, sat_fracs))
    var_nopost = float(np.dot(prob_nopost, (sat_fracs - mean_nopost) ** 2))

    return StatevectorVerifyResult(
        n=n,
        m=m,
        ell=ell,
        P_post_sv=P_post,
        sat_post_sv=mean_post,
        sat_nopost_sv=mean_nopost,
        std_post_sv=math.sqrt(max(0.0, var_post)),
        std_nopost_sv=math.sqrt(max(0.0, var_nopost)),
        opt_sat_frac=max_sat / float(m),
        prob_opt_post=float(np.sum(prob_post[opt_mask])) if P_post > 1e-15 else 0.0,
        prob_opt_nopost=float(np.sum(prob_nopost[opt_mask])),
        prob_opt_random=float(np.mean(opt_mask)),
        num_residual_sectors=len(sectors),
    )


# =============================================================================
# 5. Monte Carlo Empirical DQI Matrix Estimator (Large m, Any Decoder)
# =============================================================================

@dataclass
class EmpiricalDQIResult:
    m: int
    n: int
    ell: int
    samples_per_k: int
    p_k: np.ndarray               # P(D(B^T y) == y | |y|=k)
    q_post_k: np.ndarray          # P(D(y)==y AND D(y^e_i)==y^e_i | |y|=k, i not in y), length ell
    q_res_k: np.ndarray           # P(r(y) == r(y^e_i) | |y|=k, i not in y), length ell
    sat_tridiag_ideal: float      # assuming perfect decoder up to ell
    sat_semicircle: float
    sat_post_with_w_tridiag: float
    sat_post_opt: float
    P_post_with_w_tridiag: float
    P_post_opt: float
    sat_nopost_with_w_tridiag: float
    sat_nopost_opt: float


def estimate_empirical_dqi_performance(
    B: np.ndarray,
    ell: int,
    array_decoder: Callable[[np.ndarray], np.ndarray],
    samples_per_k: int = 300,
    seed: int = 42,
) -> EmpiricalDQIResult:
    """
    Estimate exact finite-size DQI performance for a large code B (m x n) using an actual
    practical decoder (e.g., ldpc BpOsdDecoder) via paired Hamming-edge Monte Carlo sampling.

    For each k = 0..ell-1, samples random weight-k errors y and random flip coordinate i not in y,
    evaluates D(B^T y) and D(B^T(y ^ e_i)), and measures:
      - p_k        : P(r(y) == 0 | |y| = k)
      - q_post_k   : P(r(y) == 0 AND r(y^e_i) == 0 | |y| = k, i not in y)
      - q_res_k    : P(r(y) == r(y^e_i) | |y| = k, i not in y)   [exact Mode 2 interference factor!]

    Under the balanced / random-v regime (no weight <= 2*ell+1 dual codeword bias):
      M_post[k, k+1]   = q_post_k[k] * sqrt((k+1)*(m-k))
      M_nopost[k, k+1] = q_res_k[k]  * sqrt((k+1)*(m-k))
    """
    rng = np.random.default_rng(seed)
    m, n = B.shape
    H = B.T.astype(np.uint8)  # n x m

    p_k = np.zeros(ell + 1, dtype=np.float64)
    q_post_k = np.zeros(ell, dtype=np.float64)
    q_res_k = np.zeros(ell, dtype=np.float64)

    # Weight 0 always decodes to 0 for any sane decoder, verify directly
    y0 = np.zeros(m, dtype=np.uint8)
    r0 = array_decoder(np.zeros(n, dtype=np.uint8)) ^ y0
    p_k[0] = 1.0 if np.all(r0 == 0) else 0.0

    # For k = 0..ell-1, sample pairs (y of weight k, y' = y ^ e_i of weight k+1)
    # Note: this simultaneously yields unbiased estimates of p_{k+1}, q_post_k[k], q_res_k[k]!
    for k in range(ell):
        n_s = min(samples_per_k, math.comb(m, k + 1) * (k + 1)) if k == 0 else samples_per_k
        succ_k1 = 0
        both_clean = 0
        same_res = 0
        for _ in range(n_s):
            if k == 0:
                y = y0
                ry = r0
                i = int(rng.integers(0, m))
            else:
                idx = rng.choice(m, size=k + 1, replace=False)
                y = np.zeros(m, dtype=np.uint8)
                y[idx[:k]] = 1
                i = int(idx[k])
                sy = (H @ y) & 1
                ry = (array_decoder(sy) ^ y) & 1

            y2 = y.copy()
            y2[i] = 1
            sy2 = (H @ y2) & 1
            ry2 = (array_decoder(sy2) ^ y2) & 1

            c1 = bool(np.all(ry == 0))
            c2 = bool(np.all(ry2 == 0))
            if c2:
                succ_k1 += 1
            if c1 and c2:
                both_clean += 1
            if np.array_equal(ry, ry2):
                same_res += 1

        p_k[k + 1] = succ_k1 / float(n_s)
        q_post_k[k] = both_clean / float(n_s)
        q_res_k[k] = same_res / float(n_s)

    M_post = np.zeros((ell + 1, ell + 1), dtype=np.float64)
    M_nopost = np.zeros((ell + 1, ell + 1), dtype=np.float64)
    for k in range(ell):
        off = math.sqrt((k + 1) * (m - k))
        M_post[k, k + 1] = M_post[k + 1, k] = q_post_k[k] * off
        M_nopost[k, k + 1] = M_nopost[k + 1, k] = q_res_k[k] * off

    G_post = np.diag(p_k)
    w_tridiag, _, sat_tridiag_ideal = dqi_optimal_weights(m, ell)
    sat_semicircle = dqi_semicircle_limit(m, ell)

    w_post_opt, lam_post_opt = _solve_max_gen_eig(M_post, G_post)
    evals_np, evecs_np = eigh(M_nopost)
    lam_nopost_opt = float(evals_np[-1])

    f_post_tridiag = _eval_rayleigh(M_post, G_post, w_tridiag)
    f_nopost_tridiag = float(w_tridiag @ M_nopost @ w_tridiag)

    return EmpiricalDQIResult(
        m=m,
        n=n,
        ell=ell,
        samples_per_k=samples_per_k,
        p_k=p_k,
        q_post_k=q_post_k,
        q_res_k=q_res_k,
        sat_tridiag_ideal=sat_tridiag_ideal,
        sat_semicircle=sat_semicircle,
        sat_post_with_w_tridiag=0.5 + f_post_tridiag / (2.0 * m),
        sat_post_opt=0.5 + lam_post_opt / (2.0 * m),
        P_post_with_w_tridiag=float(w_tridiag @ G_post @ w_tridiag),
        P_post_opt=float(w_post_opt @ G_post @ w_post_opt),
        sat_nopost_with_w_tridiag=0.5 + f_nopost_tridiag / (2.0 * m),
        sat_nopost_opt=0.5 + lam_nopost_opt / (2.0 * m),
    )


# =============================================================================
# 6. Structured Code Constructors (Small Verification Instances)
# =============================================================================

def reed_muller_generator(r: int, m_var: int) -> np.ndarray:
    """
    Generator matrix G (k x 2^m_var) of binary Reed-Muller code RM(r, m_var).
    """
    n_len = 1 << m_var
    # Evaluation points x in F_2^{m_var}
    pts = np.array([[(idx >> b) & 1 for b in range(m_var)] for idx in range(n_len)], dtype=np.uint8)
    rows = [np.ones(n_len, dtype=np.uint8)]
    for deg in range(1, r + 1):
        for comb in itertools.combinations(range(m_var), deg):
            mon = np.ones(n_len, dtype=np.uint8)
            for b in comb:
                mon &= pts[:, b]
            rows.append(mon)
    return np.vstack(rows).astype(np.uint8)


def extended_golay_24_12_parity_check() -> np.ndarray:
    """
    Standard [24, 12, 8] extended binary Golay code parity-check matrix H (12 x 24).
    Self-dual, d_min = 8, uniquely decodes all errors up to ell = 3!
    Since d_perp = 8 = 2*3 + 2 > 2*3 + 1, the STRICT semicircle law holds at ell = 3!
    """
    # Standard 12x12 adjacency matrix P of icosahedron / Paley construction
    P = np.array([
        [0,1,1,1,1,1,1,1,1,1,1,1],
        [1,1,1,0,1,1,1,0,0,0,1,0],
        [1,1,0,1,1,1,0,0,0,1,0,1],
        [1,0,1,1,1,0,0,0,1,0,1,1],
        [1,1,1,1,0,0,0,1,0,1,1,0],
        [1,1,1,0,0,0,1,0,1,1,0,1],
        [1,1,0,0,0,1,0,1,1,0,1,1],
        [1,0,0,0,1,0,1,1,0,1,1,1],
        [1,0,0,1,0,1,1,0,1,1,1,0],
        [1,0,1,0,1,1,0,1,1,1,0,0],
        [1,1,0,1,1,0,1,1,1,0,0,0],
        [1,0,1,1,0,1,1,1,0,0,0,1],
    ], dtype=np.uint8)
    return np.hstack([np.eye(12, dtype=np.uint8), P])


def bch_15_7_parity_check() -> np.ndarray:
    """
    Cyclic [15, 7, 5] binary BCH code parity-check matrix H (8 x 15).
    Generator polynomial g(x) = x^8 + x^7 + x^6 + x^4 + 1 (over F_2).
    Uniquely decodes ell = 2 errors; d_perp = 5 = 2*2 + 1 (exact boundary!).
    """
    # g(x) = 1 + x^4 + x^6 + x^7 + x^8 -> check polynomial h(x) = (x^15 + 1)/g(x)
    # h(x) = 1 + x^4 + x^6 + x^7 (wait: verify g*h = x^15 + 1 mod 2)
    g = np.array([1, 0, 0, 0, 1, 0, 1, 1, 1], dtype=np.uint8)  # degree 8
    # Build systematic generator G (7 x 15) from shifts of g(x)
    G = np.zeros((7, 15), dtype=np.uint8)
    for i in range(7):
        G[i, i:i + 9] = g
    # Compute nullspace H (8 x 15) over F_2 via RREF
    return binary_nullspace(G)


def binary_nullspace(G: np.ndarray) -> np.ndarray:
    """Compute a basis for the binary nullspace {h : G h = 0 (mod 2)} as rows of H."""
    k, n = G.shape
    M = G.astype(np.uint8).copy()
    pivots = []
    r = 0
    for c in range(n):
        if r >= k:
            break
        piv = None
        for i in range(r, k):
            if M[i, c]:
                piv = i
                break
        if piv is None:
            continue
        if piv != r:
            M[[r, piv]] = M[[piv, r]]
        for i in range(k):
            if i != r and M[i, c]:
                M[i] ^= M[r]
        pivots.append(c)
        r += 1
    free = [c for c in range(n) if c not in pivots]
    H = np.zeros((len(free), n), dtype=np.uint8)
    for idx, f in enumerate(free):
        H[idx, f] = 1
        for row_i, p in enumerate(pivots):
            if M[row_i, f]:
                H[idx, p] = 1
    assert np.all(((G @ H.T) & 1) == 0)
    return H


# =============================================================================
# 7. Self-Verification Suite (< 1e-12 Machine Precision Statevector Check!)
# =============================================================================

def run_verification_suite() -> Dict[str, object]:
    """
    Verify analytic finite-size DQI formulas against 100% exact 2^n quantum statevector
    simulation across multiple structured codes, radii, target vectors, and decoders
    (both exact LUT and imperfect ldpc BpOsdDecoder).
    """
    from ldpc import BpOsdDecoder

    rng = np.random.default_rng(20261207)
    results = []
    max_err_all = 0.0

    # Test cases: (name, B (m x n), ell, target_type, decoder_type)
    # 1) RM(1, 3) = [8, 4, 4] self-dual: m=8, n=4, d_perp=4 > 2*1+1 -> EXACT strict semicircle!
    H_rm13 = reed_muller_generator(1, 3)  # 4 x 8
    B_rm13 = H_rm13.T                     # 8 x 4

    # 2) [15, 7, 5] cyclic BCH: H is 8 x 15 -> B is 15 x 8, d_perp=5 = 2*2+1 -> exact boundary!
    H_bch15 = bch_15_7_parity_check()     # 8 x 15
    B_bch15 = H_bch15.T                   # 15 x 8

    # 3) RM(2, 4) dual = RM(1, 4) [16, 5, 8]: wait, H = G(RM(1,4)) (5 x 16) -> C_perp = RM(2,4) [16,11,4]
    #    Better: H = G(RM(2,4)) (11 x 16) -> C_perp = RM(1,4) [16, 5, 8]!
    #    Here n=11, m=16, d_perp=8 > 2*3+1 -> STRICT semicircle up to ell=3!!
    H_rm24 = reed_muller_generator(2, 4)  # 11 x 16
    B_rm24 = H_rm24.T                     # 16 x 11

    # 4) Extended Golay [24, 12, 8]: H is 12 x 24 -> B is 24 x 12, d_perp=8 > 2*3+1!
    #    n=12 (2^12 = 4096), m=24, ell=3 -> STRICT semicircle AND exact 2^12 SV check!
    H_golay = extended_golay_24_12_parity_check()  # 12 x 24
    B_golay = H_golay.T                            # 24 x 12

    # 5) Punctured RM(2,4) -> m=15, n=11 (puncture 1 column): d_perp=7 = 2*3+1 (boundary!)
    B_prm = B_rm24[:15, :]

    # 6) Imperfect decoder test: [15, 7, 5] BCH at ell=2 AND ell=3 (beyond d_perp/2!) with BpOsdDecoder!
    test_specs = [
        ("RM(1,3) [m=8,n=4,d_perp=4] ell=1 random-v (exact)", B_rm13, 1, "random", "lut"),
        ("RM(1,3) [m=8,n=4,d_perp=4] ell=1 planted-v (exact)", B_rm13, 1, "planted_1", "lut"),
        ("BCH(15,7,5) [m=15,n=8,d_perp=5] ell=2 planted-0 (boundary boost!)", B_bch15, 2, "planted_0", "lut"),
        ("BCH(15,7,5) [m=15,n=8,d_perp=5] ell=2 random-v (boundary)", B_bch15, 2, "random", "lut"),
        ("BCH(15,7,5) [m=15,n=8,d_perp=5] ell=2 BpOsdDecoder (imperfect!)", B_bch15, 2, "random", "bposd"),
        ("BCH(15,7,5) [m=15,n=8,d_perp=5] ell=3 LUT (beyond d_perp/2!)", B_bch15, 3, "random", "lut"),
        ("RM(1,4)-dual [m=16,n=11,d_perp=8] ell=3 random-v (exact)", B_rm24, 3, "random", "lut"),
        ("Punctured-RM [m=15,n=11,d_perp=7] ell=3 planted-0 (boundary)", B_prm, 3, "planted_0", "lut"),
        ("Golay(24,12,8) [m=24,n=12,d_perp=8] ell=3 random-v (exact)", B_golay, 3, "random", "lut"),
        ("Golay(24,12,8) [m=24,n=12,d_perp=8] ell=3 BpOsdDecoder (imperfect!)", B_golay, 3, "random", "bposd"),
    ]

    print("=" * 115)
    print(f"{'Instance':<58} | {'<s/m> Ana':>9} | {'<s/m> SV':>9} | {'|Err|':>9} | {'P_post':>6} | {'Opt':>5}")
    print("-" * 115)

    for name, B, ell, target_type, dec_type in test_specs:
        m, n = B.shape
        if target_type == "random":
            v = rng.integers(0, 2, size=m, dtype=np.uint8)
        elif target_type == "planted_0":
            x_star = rng.integers(0, 2, size=n, dtype=np.uint8)
            v = (B @ x_star) & 1
        elif target_type == "planted_1":
            x_star = rng.integers(0, 2, size=n, dtype=np.uint8)
            v = (B @ x_star) & 1
            v[0] ^= 1
        else:
            raise ValueError(target_type)

        if dec_type == "lut":
            decoder = build_exact_lut_decoder(B, ell)
        elif dec_type == "bposd":
            bposd = BpOsdDecoder(
                B.T.astype(np.uint8),
                error_rate=max(0.05, ell / float(m)),
                max_iter=30,
                bp_method="ms",
                osd_method="osd_cs",
                osd_order=4,
            )
            decoder = wrap_array_decoder(lambda s, d=bposd: d.decode(s), n=n, m=m)
        else:
            raise ValueError(dec_type)

        mat_res = compute_exact_dqi_matrices(B, v, ell, decoder)
        sv_res = simulate_dqi_statevector_exact(B, v, ell, mat_res.w_post_opt, decoder)
        sv_res_np = simulate_dqi_statevector_exact(B, v, ell, mat_res.w_nopost_opt, decoder)

        err_post = abs(mat_res.sat_post_opt - sv_res.sat_post_sv)
        err_nopost = abs(mat_res.sat_nopost_opt - sv_res_np.sat_nopost_sv)
        err_p = abs(mat_res.P_post_opt - sv_res.P_post_sv)
        max_err = max(err_post, err_nopost, err_p)
        max_err_all = max(max_err_all, max_err)

        assert max_err < 1e-12, f"Precision failure on {name}: {max_err}"

        print(
            f"{name:<58} | {mat_res.sat_post_opt:9.6f} | {sv_res.sat_post_sv:9.6f} | "
            f"{max_err:9.2e} | {sv_res.P_post_sv:6.3f} | {sv_res.opt_sat_frac:5.3f}"
        )

        results.append({
            "name": name,
            "m": int(m),
            "n": int(n),
            "ell": int(ell),
            "decoder": dec_type,
            "p_k": [float(x) for x in mat_res.p_k],
            "sat_tridiag_ideal": mat_res.sat_tridiag_ideal,
            "sat_semicircle": mat_res.sat_semicircle,
            "sat_post_analytic": mat_res.sat_post_opt,
            "sat_post_sv": sv_res.sat_post_sv,
            "sat_nopost_analytic": mat_res.sat_nopost_opt,
            "sat_nopost_sv": sv_res_np.sat_nopost_sv,
            "P_post_analytic": mat_res.P_post_opt,
            "P_post_sv": sv_res.P_post_sv,
            "max_abs_error": float(max_err),
            "opt_sat_frac": sv_res.opt_sat_frac,
            "prob_opt_post": sv_res.prob_opt_post,
            "prob_opt_random": sv_res.prob_opt_random,
            "num_residual_sectors": sv_res.num_residual_sectors,
        })

    print("=" * 115)
    print(f"ALL {len(results)} EXACT STATEVECTOR VERIFICATIONS PASSED! Max |Analytic - SV| error = {max_err_all:.3e} (< 1e-12)")
    return {"max_abs_error": float(max_err_all), "cases": results}


if __name__ == "__main__":
    summary = run_verification_suite()
    out_path = r"C:\Users\Valer\.gemini\antigravity\scratch\hrsbf-bent-verification\research_updates\2026_12_07_exponential_stack\track_dqi_codes\dqi_exact_verify.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"Saved verification summary to {out_path}")
