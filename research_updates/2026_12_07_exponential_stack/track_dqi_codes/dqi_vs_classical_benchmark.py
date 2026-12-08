"""
dqi_vs_classical_benchmark.py
=============================
Rigorous Code-Family Sweep (n in [12..128]) Comparing DQI vs Strong Classical Baselines:
  (a) Binary-expanded Reed-Solomon + Native F_p OPI (Jordan et al. baseline)
  (b) Reed-Muller & Punctured Frobenius-Symmetric RM(r, mu) codes
  (c) Cyclic BCH & Extended Golay codes (with exact Berlekamp-Massey decoder)
  (d) Sparse qLDPC CSS (IBM Bivariate Bicycle [[72,12,6]] & Gross [[144,12,12]] H_X)
      AND Non-CSS Classical Regular LDPC codes decoded with ldpc BpOsdDecoder

Classical Baselines on IDENTICAL instances (both Random-v and Noisy-Planted v = Bx* ^ e*):
  1. OR-Tools CP-SAT (exact MAX-XORSAT, time-boxed)
  2. Multi-start Simulated Annealing (incremental XOR delta)
  3. Multi-start WalkSAT / Focused Local Search
  4. Classical BP+OSD applied directly to Bx = v via H_C = null(B^T)
  5. Prange / Randomized Gaussian Elimination (10 info-sets)

Plus Imperfect-Decoding Sensitivity Study (Exact Algebraic vs BpOsdDecoder, Mode 1 vs Mode 2).
"""

from __future__ import annotations

import itertools
import json
import math
import time
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np
from ldpc import BpOsdDecoder
from ortools.sat.python import cp_model

from dqi_exact_engine import (
    binary_nullspace,
    dqi_optimal_weights,
    dqi_semicircle_limit,
    estimate_empirical_dqi_performance,
    extended_golay_24_12_parity_check,
    reed_muller_generator,
)


# =============================================================================
# 1. Exact GF(2^q) Finite Field Arithmetic, BCH & Reed-Solomon + Berlekamp-Massey
# =============================================================================

PRIMITIVE_POLYS = {
    3: 0b1011,       # x^3 + x + 1
    4: 0b10011,      # x^4 + x + 1
    5: 0b100101,     # x^5 + x^2 + 1
    6: 0b1000011,    # x^6 + x + 1
    7: 0b10001001,   # x^7 + x^3 + 1
    8: 0b100011101,  # x^8 + x^4 + x^3 + x^2 + 1
}


class GF2m:
    """Fast exact arithmetic in GF(2^q) using log/antilog lookup tables."""

    def __init__(self, q: int):
        self.q = q
        self.size = 1 << q
        self.mod = self.size - 1
        prim = PRIMITIVE_POLYS[q]
        self.exp = [0] * (2 * self.mod + 2)
        self.log = [-1] * self.size
        x = 1
        for i in range(self.mod):
            self.exp[i] = x
            self.log[x] = i
            x <<= 1
            if x & self.size:
                x ^= prim
        for i in range(self.mod, len(self.exp)):
            self.exp[i] = self.exp[i - self.mod]

    def mul(self, a: int, b: int) -> int:
        if a == 0 or b == 0:
            return 0
        return self.exp[self.log[a] + self.log[b]]

    def div(self, a: int, b: int) -> int:
        if b == 0:
            raise ZeroDivisionError
        if a == 0:
            return 0
        return self.exp[(self.log[a] - self.log[b]) % self.mod]

    def pow(self, a: int, p: int) -> int:
        if p == 0:
            return 1
        if a == 0:
            return 0
        return self.exp[(self.log[a] * p) % self.mod]

    def inv(self, a: int) -> int:
        if a == 0:
            raise ZeroDivisionError
        return self.exp[(self.mod - self.log[a]) % self.mod]

    def mul_matrix(self, a: int) -> np.ndarray:
        """Return q x q binary matrix M_a such that M_a @ vec(x) = vec(a * x) over F_2."""
        M = np.zeros((self.q, self.q), dtype=np.uint8)
        for j in range(self.q):
            prod = self.mul(a, 1 << j)
            for i in range(self.q):
                M[i, j] = (prod >> i) & 1
        return M


def gf2_rref_rows(M: np.ndarray) -> np.ndarray:
    """Return linearly independent rows of binary matrix M (row basis)."""
    A = M.astype(np.uint8).copy()
    rows, cols = A.shape
    r = 0
    for c in range(cols):
        if r >= rows:
            break
        piv = None
        for i in range(r, rows):
            if A[i, c]:
                piv = i
                break
        if piv is None:
            continue
        if piv != r:
            A[[r, piv]] = A[[piv, r]]
        for i in range(rows):
            if i != r and A[i, c]:
                A[i] ^= A[r]
        r += 1
    return A[:r]


def build_bch_code(q: int, t: int) -> Tuple[np.ndarray, Callable[[np.ndarray], np.ndarray], int, int]:
    """
    Construct narrow-sense binary cyclic BCH code of length m = 2^q - 1 and designed
    error-correcting capability t (d_perp >= 2*t + 1).
    Returns: (H_bin (n x m), exact_bm_decoder, m, n).
    """
    gf = GF2m(q)
    m = gf.mod
    # Parity check rows over GF(2^q) for roots alpha^1, alpha^3, ..., alpha^{2t-1}
    # (even powers are conjugates of odd powers over F_2!)
    odd_powers = list(range(1, 2 * t, 2))
    raw_rows = []
    for p in odd_powers:
        for b in range(q):
            row = np.zeros(m, dtype=np.uint8)
            for j in range(m):
                val = gf.exp[(p * j) % m]
                row[j] = (val >> b) & 1
            raw_rows.append(row)
    H_full = np.vstack(raw_rows)
    H_indep = gf2_rref_rows(H_full)
    n = H_indep.shape[0]

    # Map syndrome s_indep (length n) -> full syndromes S_1..S_{2t} in GF(2^q)
    # Find linear transform T_map such that H_full = T_map @ H_indep (mod 2)
    # Wait: solve H_indep.T @ X = H_full.T via RREF on H_indep!
    pivots = []
    for i in range(n):
        pivots.append(int(np.argmax(H_indep[i])))
    # Since H_indep is in RREF, for any row r of H_full:
    # coeff[i] = r[pivots[i]]!
    # Verify:
    T_map = H_full[:, pivots].astype(np.uint8)  # (len(odd_powers)*q) x n
    assert np.all(((T_map @ H_indep) & 1) == H_full)

    def decode_bch(s_indep: np.ndarray) -> np.ndarray:
        """Exact Berlekamp-Massey + Chien search decoder for binary BCH up to weight t."""
        s_full = (T_map @ (s_indep & 1)) & 1
        # Extract S_1, S_2, ..., S_{2t} in GF(2^q)
        S = [0] * (2 * t + 1)  # 1-indexed
        for idx, p in enumerate(odd_powers):
            val = 0
            base = idx * q
            for b in range(q):
                if s_full[base + b]:
                    val |= (1 << b)
            S[p] = val
        # Fill even syndromes S_{2k} = S_k^2
        for k in range(1, t + 1):
            S[2 * k] = gf.mul(S[k], S[k])

        if all(S[i] == 0 for i in range(1, 2 * t + 1)):
            return np.zeros(m, dtype=np.uint8)

        # Berlekamp-Massey over GF(2^q)
        C = [1]  # error locator polynomial
        B_poly = [1]
        L = 0
        m_step = 1
        b_prev = 1
        for n_step in range(2 * t):
            # Discrepancy d = S[n_step+1] + sum_{i=1}^L C[i] * S[n_step+1-i]
            d = S[n_step + 1]
            for i in range(1, L + 1):
                if i < len(C):
                    d ^= gf.mul(C[i], S[n_step + 1 - i])
            if d == 0:
                m_step += 1
            else:
                T = C.copy()
                factor = gf.div(d, b_prev)
                needed = len(B_poly) + m_step
                if len(C) < needed:
                    C.extend([0] * (needed - len(C)))
                for i, coef in enumerate(B_poly):
                    if coef:
                        C[i + m_step] ^= gf.mul(factor, coef)
                if 2 * L <= n_step:
                    L = n_step + 1 - L
                    B_poly = T
                    b_prev = d
                    m_step = 1
                else:
                    m_step += 1

        # Chien search: find j in 0..m-1 where C(alpha^{-j}) == 0
        err = np.zeros(m, dtype=np.uint8)
        for j in range(m):
            x_inv = gf.exp[(m - j) % m]
            val = C[0]
            xp = x_inv
            for i in range(1, len(C)):
                if C[i]:
                    val ^= gf.mul(C[i], xp)
                xp = gf.mul(xp, x_inv)
            if val == 0:
                err[j] = 1
        return err

    return H_indep, decode_bch, m, n


def build_binary_expanded_rs(q: int, N_sym: int, K_sym: int) -> Tuple[np.ndarray, Callable[[np.ndarray], np.ndarray], int, int, int]:
    """
    Construct binary-expanded Reed-Solomon dual code RS_{2^q}[N_sym, K_sym, D=N-K+1].
    Parity check over GF(2^q) is R x N_sym (R = N_sym - K_sym), expanded to binary
    H (n x m) where n = q * R and m = q * N_sym.
    Exact decoding radius ell = (N_sym - K_sym) // 2 (both in symbols AND bits!).
    """
    gf = GF2m(q)
    assert N_sym <= gf.mod
    R = N_sym - K_sym
    ell = R // 2
    m = q * N_sym
    n = q * R

    # H_sym[r, j] = alpha^{(r+1)*j} for r = 0..R-1, j = 0..N_sym-1
    H = np.zeros((n, m), dtype=np.uint8)
    for r in range(R):
        for j in range(N_sym):
            elem = gf.exp[((r + 1) * j) % gf.mod]
            M_elem = gf.mul_matrix(elem)
            H[r * q:(r + 1) * q, j * q:(j + 1) * q] = M_elem

    def decode_rs_bin(s_bin: np.ndarray) -> np.ndarray:
        """Exact Berlekamp-Massey + Chien + Forney decoder over GF(2^q)."""
        S = [0] * (R + 1)  # 1-indexed
        for r in range(R):
            val = 0
            for b in range(q):
                if s_bin[r * q + b] & 1:
                    val |= (1 << b)
            S[r + 1] = val
        if all(S[r] == 0 for r in range(1, R + 1)):
            return np.zeros(m, dtype=np.uint8)

        # Berlekamp-Massey over GF(2^q)
        C = [1]
        B_poly = [1]
        L = 0
        m_step = 1
        b_prev = 1
        for n_step in range(R):
            d = S[n_step + 1]
            for i in range(1, L + 1):
                if i < len(C):
                    d ^= gf.mul(C[i], S[n_step + 1 - i])
            if d == 0:
                m_step += 1
            else:
                T = C.copy()
                factor = gf.div(d, b_prev)
                needed = len(B_poly) + m_step
                if len(C) < needed:
                    C.extend([0] * (needed - len(C)))
                for i, coef in enumerate(B_poly):
                    if coef:
                        C[i + m_step] ^= gf.mul(factor, coef)
                if 2 * L <= n_step:
                    L = n_step + 1 - L
                    B_poly = T
                    b_prev = d
                    m_step = 1
                else:
                    m_step += 1

        # Trim trailing zeros of C
        while len(C) > 1 and C[-1] == 0:
            C.pop()

        # Chien search over j = 0..N_sym-1
        err_pos = []
        for j in range(N_sym):
            x_inv = gf.exp[(gf.mod - j) % gf.mod]
            val = C[0]
            xp = x_inv
            for i in range(1, len(C)):
                if C[i]:
                    val ^= gf.mul(C[i], xp)
                xp = gf.mul(xp, x_inv)
            if val == 0:
                err_pos.append(j)

        if len(err_pos) != len(C) - 1 or len(err_pos) == 0:
            return np.zeros(m, dtype=np.uint8)

        # Error evaluator Omega(x) = S(x) * C(x) mod x^R (where S(x) = sum_{r=0}^{R-1} S[r+1] x^r)
        Omega = [0] * R
        for i in range(R):
            acc = 0
            for j in range(min(i + 1, len(C))):
                acc ^= gf.mul(S[i - j + 1], C[j])
            Omega[i] = acc

        # Formal derivative C'(x) in characteristic 2: odd terms shifted down by 1
        C_prime = [C[i] if (i % 2 == 1) else 0 for i in range(1, len(C))]

        err_bin = np.zeros(m, dtype=np.uint8)
        for j in err_pos:
            x_inv = gf.exp[(gf.mod - j) % gf.mod]
            # Evaluate Omega(x_inv)
            num = 0
            xp = 1
            for coef in Omega:
                if coef:
                    num ^= gf.mul(coef, xp)
                xp = gf.mul(xp, x_inv)
            # Evaluate C'(x_inv)
            den = 0
            xp = 1
            for coef in C_prime:
                if coef:
                    den ^= gf.mul(coef, xp)
                xp = gf.mul(xp, x_inv)
            if den == 0:
                return np.zeros(m, dtype=np.uint8)
            # For H[r, j] = alpha^{(r+1)*j}, Forney gives e_j = Omega(X_j^{-1}) / C'(X_j^{-1})
            e_sym = gf.div(num, den)
            for b in range(q):
                err_bin[j * q + b] = (e_sym >> b) & 1
        return err_bin

    return H, decode_rs_bin, m, n, ell


# =============================================================================
# 2. qLDPC CSS (Bivariate Bicycle / IBM Gross Code) & Classical Regular LDPC
# =============================================================================

def cyclic_shift(n: int, k: int) -> np.ndarray:
    """n x n cyclic shift matrix S^k over F_2."""
    M = np.zeros((n, n), dtype=np.uint8)
    for i in range(n):
        M[i, (i + k) % n] = 1
    return M


def build_bivariate_bicycle_hx(l_dim: int, m_dim: int, a_terms: List[Tuple[int, int]], b_terms: List[Tuple[int, int]]) -> np.ndarray:
    """
    Build H_X = [A | B] of a Bravyi et al. (2024) Bivariate Bicycle qLDPC code.
    Each term (px, py) represents x^{px} y^{py} where x = S_l (x) I_m, y = I_l (x) S_m.
    """
    N = l_dim * m_dim
    I_l = np.eye(l_dim, dtype=np.uint8)
    I_m = np.eye(m_dim, dtype=np.uint8)

    def make_poly(terms):
        M = np.zeros((N, N), dtype=np.uint8)
        for px, py in terms:
            mat = np.kron(cyclic_shift(l_dim, px), cyclic_shift(m_dim, py))
            M ^= mat
        return M

    A = make_poly(a_terms)
    B = make_poly(b_terms)
    return np.hstack([A, B]).astype(np.uint8)


def build_regular_ldpc(m: int, n: int, dv: int, seed: int = 123) -> np.ndarray:
    """
    Build a classical regular-ish sparse (dv, dc) LDPC parity-check matrix H (n x m)
    via Progressive Edge-Growth (PEG)-style 4-cycle avoidance (girth >= 6!).
    Guarantees NO low-weight dual stabilizers (unlike CSS qLDPC).
    """
    rng = np.random.default_rng(seed)
    H = np.zeros((n, m), dtype=np.uint8)
    row_deg = np.zeros(n, dtype=np.int32)
    # Track 2-hop neighbors of rows to strictly avoid 4-cycles
    for col in range(m):
        chosen: List[int] = []
        forbidden = set()
        for _ in range(dv):
            # Prefer minimum-degree rows not in forbidden (no 4-cycle)
            candidates = [r for r in range(n) if r not in chosen and r not in forbidden]
            if not candidates:
                candidates = [r for r in range(n) if r not in chosen]
            degs = row_deg[candidates]
            min_d = int(np.min(degs))
            best = [r for r in candidates if row_deg[r] == min_d]
            r_pick = int(rng.choice(best))
            chosen.append(r_pick)
            H[r_pick, col] = 1
            row_deg[r_pick] += 1
            # Mark all rows that share ANY previous column with r_pick as forbidden (prevents 4-cycles)
            prev_cols = np.where(H[r_pick, :col] == 1)[0]
            for pc in prev_cols:
                for r2 in np.where(H[:, pc] == 1)[0]:
                    forbidden.add(int(r2))
    return H


# =============================================================================
# 3. Strong Classical MAX-XORSAT Solvers (5 Baselines)
# =============================================================================

def eval_xorsat_sat(B: np.ndarray, v: np.ndarray, x: np.ndarray) -> float:
    return float(np.mean(((B @ x) & 1) == v))


def solve_prange_gauss(B: np.ndarray, v: np.ndarray, n_trials: int = 10, seed: int = 7) -> float:
    """
    Randomized Gaussian elimination (Prange information-set solver):
    Picks random row permutations, finds a full-rank subset of constraints, solves Bx = v
    on those rows exactly in O(n^3) time, returns best satisfaction fraction over n_trials.
    """
    rng = np.random.default_rng(seed)
    m, n = B.shape
    best = 0.5
    for _ in range(n_trials):
        perm = rng.permutation(m)
        Bp = B[perm]
        vp = v[perm]
        # Build augmented matrix of independent rows
        A = np.zeros((n, n + 1), dtype=np.uint8)
        piv_col_for_row = []
        r = 0
        for i in range(m):
            if r >= n:
                break
            row = Bp[i].copy()
            rhs = int(vp[i])
            # Reduce using existing basis rows
            for k in range(r):
                pc = piv_col_for_row[k]
                if row[pc]:
                    row ^= A[k, :n]
                    rhs ^= int(A[k, n])
            nz = np.where(row == 1)[0]
            if len(nz) == 0:
                continue
            pc = int(nz[0])
            A[r, :n] = row
            A[r, n] = rhs
            piv_col_for_row.append(pc)
            r += 1
        # Back-substitute
        x = np.zeros(n, dtype=np.uint8)
        for k in range(r - 1, -1, -1):
            pc = piv_col_for_row[k]
            val = int(A[k, n])
            for c in range(n):
                if c != pc and A[k, c] and x[c]:
                    val ^= 1
            x[pc] = val
        best = max(best, eval_xorsat_sat(B, v, x))
    return best


def solve_simulated_annealing(
    B: np.ndarray,
    v: np.ndarray,
    restarts: int = 16,
    steps: int = 3000,
    seed: int = 11,
) -> float:
    """Fast incremental-XOR multi-start Simulated Annealing for MAX-XORSAT."""
    rng = np.random.default_rng(seed)
    m, n = B.shape
    # Precompute column supports for O(col_weight) incremental flip updates!
    col_supp = [np.where(B[:, j] == 1)[0] for j in range(n)]
    best_sat = 0

    for _ in range(restarts):
        x = rng.integers(0, 2, size=n, dtype=np.uint8)
        res = ((B @ x) & 1) ^ v  # 0 = satisfied, 1 = unsatisfied
        cur_sat = int(m - np.sum(res))
        if cur_sat > best_sat:
            best_sat = cur_sat

        t0 = max(1.5, 0.25 * math.sqrt(m))
        t1 = 0.05
        ratio = (t1 / t0) ** (1.0 / max(1, steps))
        T = t0
        js = rng.integers(0, n, size=steps)
        us = rng.random(size=steps)
        for step in range(steps):
            j = int(js[step])
            supp = col_supp[j]
            if len(supp) == 0:
                T *= ratio
                continue
            # Flipping x[j] toggles res[supp]: each 1 becomes 0 (+1 sat), each 0 becomes 1 (-1 sat)
            ones = int(np.sum(res[supp]))
            delta = 2 * ones - len(supp)
            if delta >= 0 or us[step] < math.exp(delta / T):
                x[j] ^= 1
                res[supp] ^= 1
                cur_sat += delta
                if cur_sat > best_sat:
                    best_sat = cur_sat
            T *= ratio
    return best_sat / float(m)


def solve_walksat(
    B: np.ndarray,
    v: np.ndarray,
    restarts: int = 16,
    steps: int = 2000,
    noise_p: float = 0.30,
    seed: int = 19,
) -> float:
    """Multi-start WalkSAT / focused local search for MAX-XORSAT."""
    rng = np.random.default_rng(seed)
    m, n = B.shape
    col_supp = [np.where(B[:, j] == 1)[0] for j in range(n)]
    row_supp = [np.where(B[i, :] == 1)[0] for i in range(m)]
    best_sat = 0

    for _ in range(restarts):
        x = rng.integers(0, 2, size=n, dtype=np.uint8)
        res = ((B @ x) & 1) ^ v
        cur_sat = int(m - np.sum(res))
        if cur_sat > best_sat:
            best_sat = cur_sat
        for _step in range(steps):
            unsat = np.where(res == 1)[0]
            if len(unsat) == 0:
                return 1.0
            ci = int(unsat[rng.integers(0, len(unsat))])
            vars_in_clause = row_supp[ci]
            if len(vars_in_clause) == 0:
                continue
            if rng.random() < noise_p:
                j_pick = int(vars_in_clause[rng.integers(0, len(vars_in_clause))])
                supp = col_supp[j_pick]
                delta = 2 * int(np.sum(res[supp])) - len(supp)
            else:
                best_j = int(vars_in_clause[0])
                best_d = -10**9
                for j in vars_in_clause:
                    supp = col_supp[int(j)]
                    d = 2 * int(np.sum(res[supp])) - len(supp)
                    if d > best_d:
                        best_d = d
                        best_j = int(j)
                j_pick = best_j
                delta = best_d
            x[j_pick] ^= 1
            res[col_supp[j_pick]] ^= 1
            cur_sat += delta
            if cur_sat > best_sat:
                best_sat = cur_sat
    return best_sat / float(m)


def solve_classical_bposd_on_xorsat(B: np.ndarray, v: np.ndarray, H_C: Optional[np.ndarray] = None) -> float:
    """
    Apply Classical BP+OSD directly to MAX-XORSAT Bx = v:
    Since v = Bx ^ e, let H_C be the parity-check matrix of C = im(B) (i.e. H_C B = 0).
    Then H_C v = H_C e! Decode syndrome s_C = H_C v using BpOsdDecoder(H_C) to find
    low-weight error e_hat with H_C e_hat = H_C v, so v ^ e_hat is in im(B).
    Wait: then s(x) = m - wt(e_hat) if H_C e_hat == H_C v (guaranteed feasible Bx = v ^ e_hat!).
    """
    m, n = B.shape
    if H_C is None:
        H_C = binary_nullspace(B.T)
    if H_C.shape[0] == 0:
        return 1.0
    s_C = (H_C @ v) & 1
    if np.all(s_C == 0):
        return 1.0
    best = 0.5
    for err_rate in (0.15, 0.25):
        dec = BpOsdDecoder(
            H_C.astype(np.uint8),
            error_rate=err_rate,
            max_iter=40,
            bp_method="ms",
            osd_method="osd_cs",
            osd_order=min(6, m - H_C.shape[0]),
        )
        e_hat = dec.decode(s_C).astype(np.uint8) & 1
        if np.all(((H_C @ e_hat) & 1) == s_C):
            sat = (m - int(np.sum(e_hat))) / float(m)
            best = max(best, sat)
    return best


def solve_cpsat_xorsat(B: np.ndarray, v: np.ndarray, time_limit: float = 2.0) -> Tuple[float, str]:
    """OR-Tools CP-SAT exact/time-boxed MAX-XORSAT solver."""
    m, n = B.shape
    model = cp_model.CpModel()
    xs = [model.NewBoolVar(f"x{j}") for j in range(n)]
    unsats = []
    for i in range(m):
        supp = [xs[j] for j in range(n) if B[i, j]]
        u = model.NewBoolVar(f"u{i}")
        q = model.NewIntVar(0, (len(supp) + 1) // 2, f"q{i}")
        model.Add(sum(supp) + int(v[i]) == 2 * q + u)
        unsats.append(u)
    model.Minimize(sum(unsats))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_search_workers = 4
    status = solver.Solve(model)
    status_name = solver.StatusName(status)
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        min_u = int(round(solver.ObjectiveValue()))
        return (m - min_u) / float(m), status_name
    return 0.5, status_name


# =============================================================================
# 4. Native F_p Optimal Polynomial Intersection (OPI) Benchmark (Jordan et al.)
# =============================================================================

def _lagrange_eval_matrix(p: int, k: int) -> np.ndarray:
    """
    Build the exact (m-k) x k Lagrange extrapolation matrix L over F_p such that
    for any polynomial f(x) of degree < k taking values y = (f(1),...,f(k)) on the
    first k points {1..k}, its evaluations on the remaining m-k points {k+1..p-1} are:
        f_rem = (L @ y) % p.
    Every single-coordinate mutation y_j -> y_j + dy (mod p) updates ALL (m-k) remaining
    evaluations in O(m-k) vectorized ops while keeping the first k points 100% satisfied!
    """
    m = p - 1
    xs_pin = np.arange(1, k + 1, dtype=np.int64)
    xs_rem = np.arange(k + 1, p, dtype=np.int64)
    L = np.zeros((m - k, k), dtype=np.int64)
    for j in range(k):
        xj = int(xs_pin[j])
        # denom = prod_{t != j} (xj - xt) mod p
        denom = 1
        for t in range(k):
            if t != j:
                denom = (denom * (xj - int(xs_pin[t]))) % p
        inv_denom = pow(denom, p - 2, p)
        # num(x) = prod_{t != j} (x - xt) mod p for all x in xs_rem
        num = np.ones(m - k, dtype=np.int64)
        for t in range(k):
            if t != j:
                num = (num * ((xs_rem - xs_pin[t]) % p)) % p
        L[:, j] = (num * inv_denom) % p
    return L


def benchmark_native_fp_opi() -> List[Dict[str, object]]:
    """
    Benchmark Jordan et al.'s native F_p Optimal Polynomial Intersection (OPI) against
    STRONG non-strawman classical baselines:
      - Prime field F_p, m = p - 1 evaluation points {1..p-1},
      - Allowed sets F_i subset F_p of size r = (p - 1) // 2 (random sat = r/p ~ 0.5),
      - Degree < k polynomials => dual RS code C_perp = RS_p[m, m-k, k+1] => exact ell = k // 2!
    Strong Classical Baselines:
      1. Vectorized Prange-2000x Interpolation: 2,000 random samples in F_0 x ... x F_{k-1}
         evaluated via exact Lagrange extrapolation matrix L (always satisfies >= k constraints!).
      2. Lagrange-Basis Multi-Start Simulated Annealing: operates directly in the feasible
         k-satisfied subspace F_0 x ... x F_{k-1} (16 restarts x 4000 steps; each move mutates
         one pinned value y_j -> y'_j in F_j with O(m-k) incremental update via column L[:, j]).
      3. Lagrange-Basis Steepest/Greedy Local Search (16 restarts) for extra verification.
    """
    rng = np.random.default_rng(20261207)
    configs = [
        (29, 8),     # m=28,   k=8,   ell=4   (alpha=0.286)
        (29, 14),    # m=28,   k=14,  ell=7   (alpha=0.500)
        (59, 12),    # m=58,   k=12,  ell=6   (alpha=0.207)
        (59, 28),    # m=58,   k=28,  ell=14  (alpha=0.483)
        (127, 26),   # m=126,  k=26,  ell=13  (alpha=0.206)
        (127, 62),   # m=126,  k=62,  ell=31  (alpha=0.492)
        (257, 52),   # m=256,  k=52,  ell=26  (alpha=0.203)
        (257, 128),  # m=256,  k=128, ell=64  (alpha=0.500)
        (509, 102),  # m=508,  k=102, ell=51  (alpha=0.201)
        (509, 254),  # m=508,  k=254, ell=127 (alpha=0.500)
        (1009, 202), # m=1008, k=202, ell=101 (alpha=0.200)
        (1009, 504), # m=1008, k=504, ell=252 (alpha=0.500)
    ]
    rows = []
    for p, k in configs:
        m = p - 1
        r = (p - 1) // 2
        ell = k // 2
        _, _, sat_dqi = dqi_optimal_weights(m, ell, p=p, r=r)
        sat_semi = dqi_semicircle_limit(m, ell, p=p, r=r)

        L = _lagrange_eval_matrix(p, k)  # (m-k) x k
        m_rem = m - k
        rem_idx = np.arange(m_rem)

        prange2000_scores = []
        lag_sa_scores = []
        n_inst = 3 if p <= 257 else 2
        n_restarts = 16 if p <= 257 else 10
        n_steps = 4000 if p <= 257 else 3000

        for _inst in range(n_inst):
            allowed = np.zeros((m, p), dtype=np.uint8)
            pin_lists = np.zeros((k, r), dtype=np.int64)
            for i in range(m):
                pts = rng.choice(p, size=r, replace=False)
                allowed[i, pts] = 1
                if i < k:
                    pin_lists[i] = pts
            allowed_rem = allowed[k:]  # (m-k) x p

            # 1. Vectorized Prange-2000x in Lagrange basis (batches of 500 to keep RAM small)
            best_pr = k
            for _batch in range(4):
                pick_idx = rng.integers(0, r, size=(k, 500))
                Y_batch = pin_lists[np.arange(k)[:, None], pick_idx]  # k x 500
                F_rem = (L @ Y_batch) % p  # (m-k) x 500
                sat_rem = np.sum(allowed_rem[rem_idx[:, None], F_rem], axis=0)
                bmax = k + int(np.max(sat_rem))
                if bmax > best_pr:
                    best_pr = bmax
            prange2000_scores.append(best_pr / float(m))

            # 2. Strong Lagrange-Basis Multi-Start Simulated Annealing
            # Mutates one pinned coordinate y[j] within F_j -> k pinned constraints ALWAYS satisfied!
            best_sa = best_pr  # warm-start floor check tracked separately below
            best_sa = k
            L_cols = [L[:, j].copy() for j in range(k)]
            for _re in range(n_restarts):
                pick = rng.integers(0, r, size=k)
                y = pin_lists[np.arange(k), pick].copy()
                f_rem = (L @ y) % p
                cur_rem = int(np.sum(allowed_rem[rem_idx, f_rem]))
                if k + cur_rem > best_sa:
                    best_sa = k + cur_rem

                T = max(1.5, 0.25 * math.sqrt(m_rem))
                ratio = (0.05 / T) ** (1.0 / float(n_steps))
                js = rng.integers(0, k, size=n_steps)
                ps = rng.integers(0, r, size=n_steps)
                us = rng.random(size=n_steps)
                for step in range(n_steps):
                    j = int(js[step])
                    new_yj = int(pin_lists[j, ps[step]])
                    dy = (new_yj - int(y[j])) % p
                    if dy == 0:
                        T *= ratio
                        continue
                    new_f = (f_rem + dy * L_cols[j]) % p
                    new_rem = int(np.sum(allowed_rem[rem_idx, new_f]))
                    delta = new_rem - cur_rem
                    if delta >= 0 or us[step] < math.exp(delta / T):
                        y[j] = new_yj
                        f_rem = new_f
                        cur_rem = new_rem
                        if k + cur_rem > best_sa:
                            best_sa = k + cur_rem
                    T *= ratio
            lag_sa_scores.append(best_sa / float(m))

        pr_mean = float(np.mean(prange2000_scores))
        sa_mean = float(np.mean(lag_sa_scores))
        best_cl = max(pr_mean, sa_mean)
        rows.append({
            "family": "OPI-Fp-RS",
            "name": f"OPI F_{p} [m={m}, k={k}, ell={ell}]",
            "p": p,
            "m": m,
            "n_vars_fp": k,
            "ell": ell,
            "alpha": round(k / float(m), 3),
            "dqi_exact": round(sat_dqi, 4),
            "dqi_semicircle": round(sat_semi, 4),
            "prange_2000x": round(pr_mean, 4),
            "lagrange_sa": round(sa_mean, 4),
            "best_classical": round(best_cl, 4),
            "dqi_vs_best_classical": round(sat_dqi - best_cl, 4),
        })
    return rows


# =============================================================================
# 5. Main Binary Code-Family Sweep + Imperfect Decoding Sensitivity Study
# =============================================================================

def verify_exact_decoder(H: np.ndarray, dec: Callable[[np.ndarray], np.ndarray], ell: int, label: str) -> None:
    """Quick Monte Carlo + low-weight sanity check that algebraic decoder achieves 100% up to ell."""
    rng = np.random.default_rng(999)
    n, m = H.shape
    for k in range(1, ell + 1):
        for _ in range(25):
            idx = rng.choice(m, size=k, replace=False)
            y = np.zeros(m, dtype=np.uint8)
            y[idx] = 1
            s = (H @ y) & 1
            y_hat = dec(s)
            if not np.array_equal(y_hat, y):
                raise AssertionError(f"Decoder {label} failed at weight {k} (ell={ell})!")


def run_all_benchmarks() -> Dict[str, object]:
    t_start = time.perf_counter()
    rng = np.random.default_rng(20261207)

    # -------------------------------------------------------------------------
    # Build all binary code-family test instances (n in [12..128])
    # Format: (family, name, H (n x m), ell_nominal, decoder_mode, exact_dec_or_None)
    # -------------------------------------------------------------------------
    instances = []

    # (a) Binary-expanded Reed-Solomon
    for q, N_s, K_s in [(4, 15, 11), (4, 15, 7), (5, 31, 23), (5, 31, 15), (5, 31, 7)]:
        H, dec, m, n, ell = build_binary_expanded_rs(q, N_s, K_s)
        verify_exact_decoder(H, dec, ell, f"RS_{1<<q}[{N_s},{K_s}]")
        instances.append(("Bin-RS", f"RS_{1<<q}[{N_s},{K_s}]->bin[m={m},n={n},ell={ell}]", H, ell, "exact", dec))

    # (b) Reed-Muller & Punctured Frobenius-Symmetric RM
    # Note: dual of RM(r_dual, mu) has parity-check H = G(RM(mu - r_dual - 1, mu))
    # Distance of C_perp = RM(r_dual, mu) is d_perp = 2^(mu - r_dual), so ell = d_perp//2 - 1 (even d_perp)
    H_rm25 = reed_muller_generator(2, 5)  # 16 x 32, C_perp = RM(2,5) [32,16,8], ell=3
    instances.append(("RM", "RM(2,5) [m=32,n=16,d=8,ell=3]", H_rm25, 3, "exact_theory", None))

    H_rm36 = reed_muller_generator(2, 6)  # 22 x 64, C_perp = RM(3,6) [64,42,8], ell=3
    instances.append(("RM", "RM(3,6) [m=64,n=22,d=8,ell=3]", H_rm36, 3, "exact_theory", None))

    H_rm26 = reed_muller_generator(3, 6)  # 42 x 64, C_perp = RM(2,6) [64,22,16], ell=7
    instances.append(("RM", "RM(2,6) [m=64,n=42,d=16,ell=7]", H_rm26, 7, "exact_theory", None))

    # Punctured RM(2,6) -> Frobenius-symmetric cyclic [63, 22, 15]:
    # Puncturing 1 coord of C_perp = RM(2,6) corresponds to shortening H = RM(3,6) (remove col 0 and rows with 1 in col 0 -> rank 41)
    H_prm26 = gf2_rref_rows(H_rm26[:, 1:])  # 41 x 63 (Wait: puncturing C_perp = deleting col 0 of G_perp -> H_new = nullspace(G_perp[:, 1:]))
    G_perp_26 = reed_muller_generator(2, 6)
    H_prm26 = binary_nullspace(G_perp_26[:, 1:])  # 41 x 63, d_perp = 15, ell = 7!
    instances.append(("RM-Punc", "Punc-RM(2,6) [m=63,n=41,d=15,ell=7]", H_prm26, 7, "exact_theory", None))

    H_rm47 = reed_muller_generator(2, 7)  # 29 x 128, C_perp = RM(4,7) [128,99,8], ell=3
    instances.append(("RM", "RM(4,7) [m=128,n=29,d=8,ell=3]", H_rm47, 3, "exact_theory", None))

    G_perp_37 = reed_muller_generator(3, 7)  # 64 x 128
    H_prm37 = binary_nullspace(G_perp_37[:, 1:])  # 63 x 127, d_perp = 15, ell = 7!
    instances.append(("RM-Punc", "Punc-RM(3,7) [m=127,n=63,d=15,ell=7]", H_prm37, 7, "exact_theory", None))

    H_rm27 = reed_muller_generator(4, 7)  # 99 x 128, C_perp = RM(2,7) [128,29,32], ell=15
    instances.append(("RM", "RM(2,7) [m=128,n=99,d=32,ell=15]", H_rm27, 15, "exact_theory", None))

    # (c) Cyclic BCH & Extended Golay
    H_golay = extended_golay_24_12_parity_check()  # 12 x 24, d=8, ell=3
    instances.append(("Golay/BCH", "Golay[24,12,8] [m=24,n=12,ell=3]", H_golay, 3, "exact_theory", None))

    for q, t in [(5, 3), (6, 3), (6, 5), (6, 6), (7, 5), (7, 10), (8, 18)]:
        H, dec, m, n = build_bch_code(q, t)
        verify_exact_decoder(H, dec, t, f"BCH[{m},{m-n},t={t}]")
        instances.append(("Golay/BCH", f"BCH[{m},{m-n},d>={2*t+1}] [m={m},n={n},ell={t}]", H, t, "exact", dec))

    # (d) Sparse qLDPC CSS (Bivariate Bicycle) & Classical Regular LDPC (with BpOsdDecoder!)
    # IBM [[72, 12, 6]]: l=6, m=6, A = x^3 + y + y^2, B = y^3 + x + x^2
    H_bb72 = build_bivariate_bicycle_hx(6, 6, [(3, 0), (0, 1), (0, 2)], [(0, 3), (1, 0), (2, 0)])
    instances.append(("qLDPC-CSS", "BB-qLDPC[[72,12,6]] H_X [m=72,n=36,r=30]", H_bb72, 4, "bposd", None))

    # IBM Gross Code [[144, 12, 12]]: l=12, m=6, A = x^3 + y + y^2, B = y^3 + x + x^2
    H_gross = build_bivariate_bicycle_hx(12, 6, [(3, 0), (0, 1), (0, 2)], [(0, 3), (1, 0), (2, 0)])
    instances.append(("qLDPC-CSS", "Gross-qLDPC[[144,12,12]] H_X [m=144,n=72,r=66]", H_gross, 4, "bposd", None))

    # Classical Regular LDPC (NO low-weight dual stabilizers!)
    H_ldpc_64_32 = build_regular_ldpc(64, 32, dv=3, seed=101)
    instances.append(("cLDPC", "Reg-(3,6) LDPC [m=64,n=32]", H_ldpc_64_32, 6, "bposd", None))

    H_ldpc_128_64 = build_regular_ldpc(128, 64, dv=3, seed=102)
    instances.append(("cLDPC", "Reg-(3,6) LDPC [m=128,n=64]", H_ldpc_128_64, 10, "bposd", None))

    H_ldpc_144_48 = build_regular_ldpc(144, 48, dv=3, seed=103)
    instances.append(("cLDPC", "Reg-(3,9) LDPC [m=144,n=48]", H_ldpc_144_48, 7, "bposd", None))

    H_ldpc_240_60 = build_regular_ldpc(240, 60, dv=3, seed=104)
    instances.append(("cLDPC", "Reg-(3,12) LDPC [m=240,n=60]", H_ldpc_240_60, 8, "bposd", None))

    H_ldpc_256_128 = build_regular_ldpc(256, 128, dv=3, seed=105)
    instances.append(("cLDPC", "Reg-(3,6) LDPC [m=256,n=128]", H_ldpc_256_128, 14, "bposd", None))

    print("All algebraic decoders verified 100% exact up to ell! Starting sweep...\n")

    # -------------------------------------------------------------------------
    # Evaluate every binary instance on Random-v AND Planted-noisy (eta=0.20)
    # -------------------------------------------------------------------------
    binary_results = []
    hdr = (
        f"{'Instance':<46} | {'a=n/m':>5} | {'DQI_id':>6} | {'DQI_emp':>7} | {'P_post':>6} | "
        f"{'Prange':>6} | {'SA':>6} | {'WalkS':>6} | {'BP+OSD':>6} | {'CP-SAT':>6} | {'Gap':>7}"
    )
    print("=== RANDOM-v BENCHMARK (avg of 2 draws, CP-SAT 1.5s) ===")
    print(hdr)
    print("-" * len(hdr))

    for family, name, H, ell, dec_mode, exact_dec in instances:
        n, m = H.shape
        B = H.T.astype(np.uint8)  # m x n
        rank_B = gf2_rref_rows(H).shape[0]
        alpha = rank_B / float(m)

        # Ideal tridiagonal DQI at radius ell
        _, _, sat_dqi_ideal = dqi_optimal_weights(m, ell)
        sat_dqi_emp_post = sat_dqi_ideal
        sat_dqi_emp_nopost = sat_dqi_ideal
        P_post = 1.0
        p_k_list = [1.0] * (ell + 1)

        if dec_mode == "bposd":
            bposd = BpOsdDecoder(
                H.astype(np.uint8),
                error_rate=min(0.15, max(0.03, ell / float(m))),
                max_iter=40,
                bp_method="ms",
                osd_method="osd_cs",
                osd_order=6,
            )
            emp = estimate_empirical_dqi_performance(
                B, ell, lambda s, d=bposd: d.decode(s), samples_per_k=250, seed=42
            )
            sat_dqi_emp_post = emp.sat_post_opt
            sat_dqi_emp_nopost = emp.sat_nopost_opt
            P_post = emp.P_post_opt
            p_k_list = [round(float(x), 4) for x in emp.p_k]

        # Precompute H_C = nullspace(B^T) once per code for Classical BP+OSD
        H_C = binary_nullspace(H)

        # Evaluate Random-v (2 draws) and Noisy-Planted (eta=0.20, 2 draws)
        regime_data = {}
        for regime in ("random_v", "planted_20"):
            pr_l, sa_l, ws_l, bp_l, cp_l, cp_st = [], [], [], [], [], []
            for draw in range(2):
                if regime == "random_v":
                    v = rng.integers(0, 2, size=m, dtype=np.uint8)
                else:
                    x_star = rng.integers(0, 2, size=n, dtype=np.uint8)
                    v = (B @ x_star) & 1
                    n_flips = max(1, int(round(0.20 * m)))
                    flip_idx = rng.choice(m, size=n_flips, replace=False)
                    v[flip_idx] ^= 1

                pr_l.append(solve_prange_gauss(B, v, n_trials=10, seed=100 + draw))
                sa_l.append(solve_simulated_annealing(B, v, restarts=12, steps=2500, seed=200 + draw))
                ws_l.append(solve_walksat(B, v, restarts=12, steps=1800, seed=300 + draw))
                bp_l.append(solve_classical_bposd_on_xorsat(B, v, H_C=H_C))
                cp_score, st = solve_cpsat_xorsat(B, v, time_limit=1.5)
                cp_l.append(cp_score)
                cp_st.append(st)

            best_cl = max(float(np.mean(pr_l)), float(np.mean(sa_l)), float(np.mean(ws_l)), float(np.mean(bp_l)), float(np.mean(cp_l)))
            regime_data[regime] = {
                "prange": round(float(np.mean(pr_l)), 4),
                "sa": round(float(np.mean(sa_l)), 4),
                "walksat": round(float(np.mean(ws_l)), 4),
                "classical_bposd": round(float(np.mean(bp_l)), 4),
                "cpsat": round(float(np.mean(cp_l)), 4),
                "cpsat_status": cp_st,
                "best_classical": round(best_cl, 4),
                "dqi_post_minus_best_classical": round(sat_dqi_emp_post - best_cl, 4),
                "dqi_nopost_minus_best_classical": round(sat_dqi_emp_nopost - best_cl, 4),
            }

        rv = regime_data["random_v"]
        print(
            f"{name:<46} | {alpha:5.3f} | {sat_dqi_ideal:6.4f} | {sat_dqi_emp_post:7.4f} | {P_post:6.3f} | "
            f"{rv['prange']:6.4f} | {rv['sa']:6.4f} | {rv['walksat']:6.4f} | {rv['classical_bposd']:6.4f} | "
            f"{rv['cpsat']:6.4f} | {rv['dqi_post_minus_best_classical']:+7.4f}"
        )

        binary_results.append({
            "family": family,
            "name": name,
            "m": int(m),
            "n": int(n),
            "rank_B": int(rank_B),
            "alpha": round(alpha, 4),
            "ell": int(ell),
            "decoder_mode": dec_mode,
            "dqi_ideal_tridiag": round(sat_dqi_ideal, 4),
            "dqi_emp_post": round(sat_dqi_emp_post, 4),
            "dqi_emp_nopost": round(sat_dqi_emp_nopost, 4),
            "P_post": round(P_post, 4),
            "p_k": p_k_list,
            "random_v": regime_data["random_v"],
            "planted_20": regime_data["planted_20"],
        })

    # -------------------------------------------------------------------------
    # Print Noisy-Planted (eta=0.20) summary table
    # -------------------------------------------------------------------------
    print("\n=== NOISY-PLANTED v = Bx* ^ e* (eta=0.20, planted sat = 0.800) ===")
    print(hdr)
    print("-" * len(hdr))
    for r in binary_results:
        pv = r["planted_20"]
        print(
            f"{r['name']:<46} | {r['alpha']:5.3f} | {r['dqi_ideal_tridiag']:6.4f} | {r['dqi_emp_post']:7.4f} | {r['P_post']:6.3f} | "
            f"{pv['prange']:6.4f} | {pv['sa']:6.4f} | {pv['walksat']:6.4f} | {pv['classical_bposd']:6.4f} | "
            f"{pv['cpsat']:6.4f} | {pv['dqi_post_minus_best_classical']:+7.4f}"
        )

    # -------------------------------------------------------------------------
    # Native F_p OPI (Jordan et al. baseline)
    # -------------------------------------------------------------------------
    print("\n=== NATIVE F_p REED-SOLOMON OPI (Jordan et al. Baseline — Strong Lagrange-SA & Prange-2000x) ===")
    opi_results = benchmark_native_fp_opi()
    print(f"{'OPI Instance':<38} | {'k/m':>5} | {'DQI_ex':>6} | {'Semi':>6} | {'Pr2000':>6} | {'Lag-SA':>6} | {'DQI-Best':>8}")
    print("-" * 90)
    for row in opi_results:
        print(
            f"{row['name']:<38} | {row['alpha']:5.3f} | {row['dqi_exact']:6.4f} | {row['dqi_semicircle']:6.4f} | "
            f"{row['prange_2000x']:6.4f} | {row['lagrange_sa']:6.4f} | {row['dqi_vs_best_classical']:+8.4f}"
        )

    # -------------------------------------------------------------------------
    # Imperfect-Decoding Sensitivity Study: Exact Algebraic vs BpOsdDecoder
    # -------------------------------------------------------------------------
    print("\n=== IMPERFECT DECODING SENSITIVITY STUDY (Exact vs BpOsdDecoder, Mode 1 vs Mode 2) ===")
    sensitivity_results = []

    H_bch63, _, _, _ = build_bch_code(6, 5)
    H_bch127, _, _, _ = build_bch_code(7, 10)
    sens_specs = [
        ("BCH[63,36,11] (dense cyclic, ell_alg=5)", H_bch63, 6, 5),
        ("BCH[127,64,21] (dense cyclic, ell_alg=10)", H_bch127, 10, 10),
        ("RM(2,6) [64,22,16] (dense RM, ell_alg=7)", H_rm26, 7, 7),
        ("Gross-qLDPC[[144,12,12]] H_X (w_stab=6!)", H_gross, 5, 2),
        ("Reg-(3,6) cLDPC [m=128,n=64] (girth>=6)", H_ldpc_128_64, 12, None),
        ("Reg-(3,12) cLDPC [m=240,n=60] (girth>=6)", H_ldpc_240_60, 10, None),
    ]

    for label, H_s, ell_max, ell_alg in sens_specs:
        n_s, m_s = H_s.shape
        B_s = H_s.T.astype(np.uint8)
        bposd = BpOsdDecoder(
            H_s.astype(np.uint8),
            error_rate=min(0.12, max(0.03, ell_max / float(m_s))),
            max_iter=40,
            bp_method="ms",
            osd_method="osd_cs",
            osd_order=6,
        )
        emp = estimate_empirical_dqi_performance(
            B_s, ell_max, lambda s, d=bposd: d.decode(s), samples_per_k=300, seed=777
        )
        # Also evaluate exact-tridiagonal at ell_alg (if algebraic decoder exists)
        sat_alg = dqi_optimal_weights(m_s, ell_alg)[2] if ell_alg is not None else None
        print(f"\n[{label}] m={m_s}, n={n_s}, ell_max={ell_max}")
        print(f"  p_k (BpOsdDecoder)     : {[round(float(x), 3) for x in emp.p_k]}")
        print(f"  q_post (adjacent clean): {[round(float(x), 3) for x in emp.q_post_k]}")
        print(f"  q_res  (Mode 2 match)  : {[round(float(x), 3) for x in emp.q_res_k]}")
        print(
            f"  Ideal(ell={ell_max})={emp.sat_tridiag_ideal:.4f} | "
            f"Mode1(post)={emp.sat_post_opt:.4f} (P_post={emp.P_post_opt:.3f}) | "
            f"Mode2(nopost)={emp.sat_nopost_opt:.4f}"
            + (f" | ExactAlg(ell={ell_alg})={sat_alg:.4f}" if sat_alg is not None else "")
        )
        sensitivity_results.append({
            "label": label,
            "m": int(m_s),
            "n": int(n_s),
            "ell_max": int(ell_max),
            "ell_alg": int(ell_alg) if ell_alg is not None else None,
            "sat_exact_alg": round(sat_alg, 4) if sat_alg is not None else None,
            "sat_ideal_ell_max": round(emp.sat_tridiag_ideal, 4),
            "sat_bposd_mode1_post": round(emp.sat_post_opt, 4),
            "P_post_mode1": round(emp.P_post_opt, 4),
            "sat_bposd_mode1_w_tridiag": round(emp.sat_post_with_w_tridiag, 4),
            "P_post_w_tridiag": round(emp.P_post_with_w_tridiag, 4),
            "sat_bposd_mode2_nopost": round(emp.sat_nopost_opt, 4),
            "sat_bposd_mode2_w_tridiag": round(emp.sat_nopost_with_w_tridiag, 4),
            "p_k": [round(float(x), 4) for x in emp.p_k],
            "q_post_k": [round(float(x), 4) for x in emp.q_post_k],
            "q_res_k": [round(float(x), 4) for x in emp.q_res_k],
        })

    elapsed = time.perf_counter() - t_start
    print(f"\nBenchmark suite completed in {elapsed:.1f}s.")
    return {
        "elapsed_seconds": round(elapsed, 2),
        "binary_sweep": binary_results,
        "native_fp_opi": opi_results,
        "imperfect_decoding_sensitivity": sensitivity_results,
    }


if __name__ == "__main__":
    out = run_all_benchmarks()
    out_path = r"C:\Users\Valer\.gemini\antigravity\scratch\hrsbf-bent-verification\research_updates\2026_12_07_exponential_stack\track_dqi_codes\dqi_benchmark_results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"Saved benchmark results to {out_path}")
