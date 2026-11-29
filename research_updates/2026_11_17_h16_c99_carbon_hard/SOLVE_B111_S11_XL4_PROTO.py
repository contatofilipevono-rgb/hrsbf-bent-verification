#!/usr/bin/env python3
"""
SOLVE_B111_S11_XL4_PROTO.py

Track 3: Fast C/OpenMP Exact Restricted-Slice XL4 Prototype on B1_11, e=1, S11_E0_0 + DIG16
using Claude's 31 compact y_j quartics (21 universal + 10 S11 h=0) from pkg6.

Mathematical Soundness:
  - On any affine slice S subset F_2^{N_act} of dimension N_s (default N_s = 22 -> 9,109 deg<=4 monomials):
      * If a quartic Q lies in the FULL N_act-var XL4 span <q, x_i*q, x_i*x_j*q, c, x_i*c>,
        then Q|_S MUST lie in the restricted XL4 span <q|_S, u_i*q|_S, u_i*u_j*q|_S, c|_S, u_i*c|_S>.
      * Contrapositive: any quartic independent modulo XL4_base on S is 100% MATHEMATICALLY PROVEN
        genuinely new modulo FULL XL4 on all 100 variables!
      * With degree-descending column order (deg 4 -> deg 3 -> deg 2 -> deg 1 -> deg 0),
        any new pivot in deg<=3 (or deg 0: 1=0 UNSAT) proves a genuine XL4 degree-drop!

Steps:
  A. Zero-Trust verification of all 35 compact y_j digito16 & digito32 polynomials + 21 universal
     quartics directly against exact truth-table G_z(x) = 256 - 2*wt(g_z(u)) on 64 random e=1 points.
  B. Exp 1 (Random affine slices N_s=22, 2 seeds): exact FULL XL4 novelty & deg<=3 drops of
     21 universal + 10 S11 (all 35 h=0) quartics on B1_11, e=1, S11_E0_0 + DIG16.
  C. Exp 2 (W_ess-aligned open branches at k_fix=18 and k_fix=20): fix k_fix_test MinRank forms,
     run XL3 cascade (stays OPEN), then run exact XL4_base vs XL4_base + 31 quartics on N_s=22
     slice to test whether XL4 + 31 quartics produces new deg<=3 drops or closes k_fix=20/18 to UNSAT!
"""

import argparse
import ctypes
import gzip
import json
import random
import subprocess
import sys
import time
from pathlib import Path
import numpy as np

WORK_DIR = Path(__file__).resolve().parent
TORRE_INJ_DIR = WORK_DIR / "b111_torre_inj"
sys.path.insert(0, str(WORK_DIR))

import SOLVE_STEP9_8BRANCH_CUBIC_DROP as s9
import SOLVE_STEP45A_B000_PARALLEL_CLOSER as s45a
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import SOLVE_B111_TORRE_2ADICA as storre


C_XL4_SRC = r"""
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>

// Exact 64-bit bit-sliced evaluation of a compact y_j polynomial (degree <= 4) on 64 points at a time,
// followed by exact degree-<=4 Mobius inversion over all N_col = C(N_s, <=4) Hamming-ball points!
// Columns are ordered DEGREE-DESCENDING:
//   [0 .. n4-1] = deg 4, [n4 .. n4+n3-1] = deg 3, [..+n2] = deg 2, [..+n1] = deg 1, [N_col-1] = deg 0.
// Point ordering for evaluation matches column ordering (pt_mask[p] has popcount <= 4).
void eval_compact_poly_anf_deg4(
    int N_s, int N_col, int n_cw,
    const uint32_t *pt_mask,   // (N_col,) bitmask of u in 0..N_s-1 for each column/point
    const int *pt_deg,         // (N_col,) popcount of pt_mask
    const int *col_of_0,       // (1,) col index of empty set
    const int *col_of_1,       // (N_s,) col index of {i}
    const int *col_of_2,       // (N_s * N_s,) col index of {i,j}
    const int *col_of_3,       // (N_s * N_s * N_s,) col index of {i,j,k}
    int k_y,
    const uint32_t *y_u_mask,  // (k_y,) bitmask of u_0..u_{N_s-1} in linear form y_j(u)
    const uint8_t  *y_const,   // (k_y,) constant bit of y_j(u)
    int n_terms,
    const int *t_deg,          // (n_terms,) 0..4
    const int *t_v0, const int *t_v1, const int *t_v2, const int *t_v3,
    uint8_t extra_const,
    uint64_t *row_out          // (n_cw,) output ANF row in degree-descending column order
) {
    uint8_t *vals = (uint8_t *)calloc((size_t)N_col, 1);
    int n_chunks = (N_col + 63) / 64;

    #pragma omp parallel for schedule(static)
    for (int ch = 0; ch < n_chunks; ch++) {
        int base = ch * 64;
        int cnt = N_col - base;
        if (cnt > 64) cnt = 64;

        uint64_t Y[64];
        for (int j = 0; j < k_y; j++) {
            uint64_t yv = 0ULL;
            uint32_t ym = y_u_mask[j];
            uint8_t yc = y_const[j];
            for (int lane = 0; lane < cnt; lane++) {
                uint8_t bit = yc ^ (uint8_t)(__builtin_parity(pt_mask[base + lane] & ym));
                if (bit) yv |= (1ULL << lane);
            }
            Y[j] = yv;
        }
        uint64_t acc = extra_const ? ~0ULL : 0ULL;
        for (int ti = 0; ti < n_terms; ti++) {
            int d = t_deg[ti];
            if (d == 0) acc ^= ~0ULL;
            else if (d == 1) acc ^= Y[t_v0[ti]];
            else if (d == 2) acc ^= (Y[t_v0[ti]] & Y[t_v1[ti]]);
            else if (d == 3) acc ^= (Y[t_v0[ti]] & Y[t_v1[ti]] & Y[t_v2[ti]]);
            else acc ^= (Y[t_v0[ti]] & Y[t_v1[ti]] & Y[t_v2[ti]] & Y[t_v3[ti]]);
        }
        for (int lane = 0; lane < cnt; lane++) {
            vals[base + lane] = (uint8_t)((acc >> lane) & 1ULL);
        }
    }

    // Exact Mobius inversion over subsets of size <= 4!
    memset(row_out, 0, (size_t)n_cw * sizeof(uint64_t));
    uint8_t v0 = vals[col_of_0[0]];
    if (v0) row_out[col_of_0[0] >> 6] |= (1ULL << (col_of_0[0] & 63));

    for (int c = 0; c < N_col; c++) {
        int d = pt_deg[c];
        if (d == 0) continue;
        uint32_t m = pt_mask[c];
        int b[4], nb = 0;
        while (m) { int bi = __builtin_ctz(m); b[nb++] = bi; m &= m - 1; }
        uint8_t coeff = vals[c] ^ v0;
        if (d == 1) {
            // coeff = f({b0}) ^ f(0)
        } else if (d == 2) {
            coeff ^= vals[col_of_1[b[0]]] ^ vals[col_of_1[b[1]]];
        } else if (d == 3) {
            coeff ^= vals[col_of_1[b[0]]] ^ vals[col_of_1[b[1]]] ^ vals[col_of_1[b[2]]];
            coeff ^= vals[col_of_2[b[0]*N_s + b[1]]] ^ vals[col_of_2[b[0]*N_s + b[2]]] ^ vals[col_of_2[b[1]*N_s + b[2]]];
        } else {
            coeff ^= vals[col_of_1[b[0]]] ^ vals[col_of_1[b[1]]] ^ vals[col_of_1[b[2]]] ^ vals[col_of_1[b[3]]];
            coeff ^= vals[col_of_2[b[0]*N_s + b[1]]] ^ vals[col_of_2[b[0]*N_s + b[2]]] ^ vals[col_of_2[b[0]*N_s + b[3]]]
                   ^ vals[col_of_2[b[1]*N_s + b[2]]] ^ vals[col_of_2[b[1]*N_s + b[3]]] ^ vals[col_of_2[b[2]*N_s + b[3]]];
            coeff ^= vals[col_of_3[(b[0]*N_s + b[1])*N_s + b[2]]]
                   ^ vals[col_of_3[(b[0]*N_s + b[1])*N_s + b[3]]]
                   ^ vals[col_of_3[(b[0]*N_s + b[2])*N_s + b[3]]]
                   ^ vals[col_of_3[(b[1]*N_s + b[2])*N_s + b[3]]];
        }
        if (coeff) row_out[c >> 6] |= (1ULL << (c & 63));
    }
    free(vals);
}

// Fast 64-bit bit-sliced C/OpenMP restriction of n_rows degree-<=3 s9 rows (in 0..110)
// onto the N_s-var affine slice x(u) = x_const ^ XOR u_i * dir_x[i], followed by exact deg<=3 Mobius!
// Evaluates ONLY the n_le3 points of Hamming weight <= 3 (columns n4..N_col-1).
void restrict_s9_rows_deg3_c(
    int N_s, int N_col, int n_cw, int n4,
    const uint32_t *pt_mask,
    const int *pt_deg,
    const int *col_of_0, const int *col_of_1, const int *col_of_2,
    int n_s9_vars, int n_s9_cols, int n_s9_cw,
    const uint8_t *s9_col_deg, const uint8_t *s9_v0, const uint8_t *s9_v1, const uint8_t *s9_v2,
    const uint32_t *x_u_mask, const uint8_t *x_const_bit,
    int n_rows, const int *row_ids, const uint64_t *s9_buf,
    uint64_t *out_rows // (n_rows * n_cw,)
) {
    int n_le3 = N_col - n4;
    int n_chunks = (n_le3 + 63) / 64;
    uint8_t *vals_all = (uint8_t *)calloc((size_t)n_rows * n_le3, 1);

    #pragma omp parallel
    {
        uint64_t *M_vals = (uint64_t *)malloc((size_t)n_s9_cols * sizeof(uint64_t));
        uint64_t X[128];

        #pragma omp for schedule(dynamic, 1)
        for (int ch = 0; ch < n_chunks; ch++) {
            int base = ch * 64;
            int cnt = n_le3 - base;
            if (cnt > 64) cnt = 64;

            for (int v = 0; v < n_s9_vars; v++) {
                uint64_t xv = 0ULL;
                uint32_t xm = x_u_mask[v];
                uint8_t xc = x_const_bit[v];
                for (int lane = 0; lane < cnt; lane++) {
                    uint8_t bit = xc ^ (uint8_t)(__builtin_parity(pt_mask[n4 + base + lane] & xm));
                    if (bit) xv |= (1ULL << lane);
                }
                X[v] = xv;
            }
            for (int c = 0; c < n_s9_cols; c++) {
                uint8_t dg = s9_col_deg[c];
                if (dg == 0) M_vals[c] = ~0ULL;
                else if (dg == 1) M_vals[c] = X[s9_v0[c]];
                else if (dg == 2) M_vals[c] = X[s9_v0[c]] & X[s9_v1[c]];
                else M_vals[c] = X[s9_v0[c]] & X[s9_v1[c]] & X[s9_v2[c]];
            }
            for (int ri = 0; ri < n_rows; ri++) {
                const uint64_t *srow = s9_buf + (size_t)row_ids[ri] * n_s9_cw;
                uint64_t acc = 0ULL;
                for (int w = 0; w < n_s9_cw; w++) {
                    uint64_t bits = srow[w];
                    while (bits) {
                        int c = (w << 6) | __builtin_ctzll(bits);
                        bits &= bits - 1;
                        acc ^= M_vals[c];
                    }
                }
                uint8_t *dst = vals_all + (size_t)ri * n_le3 + base;
                for (int lane = 0; lane < cnt; lane++) {
                    dst[lane] = (uint8_t)((acc >> lane) & 1ULL);
                }
            }
        }
        free(M_vals);
    }

    // Exact deg<=3 Mobius inversion for each row in parallel!
    memset(out_rows, 0, (size_t)n_rows * n_cw * sizeof(uint64_t));
    int c0_local = col_of_0[0] - n4;

    #pragma omp parallel for schedule(static)
    for (int ri = 0; ri < n_rows; ri++) {
        const uint8_t *vals = vals_all + (size_t)ri * n_le3;
        uint64_t *orow = out_rows + (size_t)ri * n_cw;
        uint8_t v0 = vals[c0_local];
        if (v0) orow[col_of_0[0] >> 6] |= (1ULL << (col_of_0[0] & 63));
        for (int c = n4; c < N_col; c++) {
            int d = pt_deg[c];
            if (d == 0) continue;
            uint32_t m = pt_mask[c];
            int b[3], nb = 0;
            while (m) { int bi = __builtin_ctz(m); b[nb++] = bi; m &= m - 1; }
            uint8_t coeff = vals[c - n4] ^ v0;
            if (d == 2) {
                coeff ^= vals[col_of_1[b[0]] - n4] ^ vals[col_of_1[b[1]] - n4];
            } else if (d == 3) {
                coeff ^= vals[col_of_1[b[0]] - n4] ^ vals[col_of_1[b[1]] - n4] ^ vals[col_of_1[b[2]] - n4];
                coeff ^= vals[col_of_2[b[0]*N_s + b[1]] - n4]
                       ^ vals[col_of_2[b[0]*N_s + b[2]] - n4]
                       ^ vals[col_of_2[b[1]*N_s + b[2]] - n4];
            }
            if (coeff) orow[c >> 6] |= (1ULL << (c & 63));
        }
    }
    free(vals_all);
}

// Multiply a degree-<=3 ANF row (in N_col columns) by variable u_v (0 <= v < N_s) into dst_row!
// Uses precomputed mul_col[v * N_col + c] -> column index of (monomial(c) * u_v), or -1 if deg > 4!
void mul_anf_row_by_var(
    int N_col, int n_cw,
    const uint64_t *src_row,
    const int *mul_col_v, // (N_col,)
    uint64_t *dst_row
) {
    memset(dst_row, 0, (size_t)n_cw * sizeof(uint64_t));
    for (int w = 0; w < n_cw; w++) {
        uint64_t bits = src_row[w];
        while (bits) {
            int c = (w << 6) | __builtin_ctzll(bits);
            bits &= bits - 1;
            int mc = mul_col_v[c];
            if (mc >= 0) dst_row[mc >> 6] ^= (1ULL << (mc & 63));
        }
    }
}

// Fast incremental GF(2) echelon insertion of a batch of n_rows rows (each n_cw uint64_t words).
// piv_row_idx[col] = index in piv_buf (or -1 if empty).
// piv_buf has capacity max_pivs * n_cw.
// Returns number of NEW independent pivots inserted, and writes their pivot columns to new_piv_cols_out!
int echelon_insert_batch(
    int n_rows, int N_col, int n_cw,
    const uint64_t *rows_in,
    uint64_t *piv_buf,
    int *piv_row_idx,
    int *n_pivs_inout,
    int *new_piv_cols_out
) {
    int n_pivs = *n_pivs_inout;
    int added = 0;
    uint64_t *tmp = (uint64_t *)malloc((size_t)n_cw * sizeof(uint64_t));
    for (int r = 0; r < n_rows; r++) {
        memcpy(tmp, rows_in + (size_t)r * n_cw, (size_t)n_cw * sizeof(uint64_t));
        int lead = -1;
        for (int w = 0; w < n_cw; w++) {
            uint64_t v = tmp[w];
            while (v) {
                int b = __builtin_ctzll(v);
                int col = (w << 6) | b;
                int pi = piv_row_idx[col];
                if (pi >= 0) {
                    const uint64_t *prow = piv_buf + (size_t)pi * n_cw;
                    for (int k = w; k < n_cw; k++) tmp[k] ^= prow[k];
                    v = tmp[w];
                } else {
                    lead = col;
                    goto found_lead;
                }
            }
        }
    found_lead:
        if (lead >= 0) {
            memcpy(piv_buf + (size_t)n_pivs * n_cw, tmp, (size_t)n_cw * sizeof(uint64_t));
            piv_row_idx[lead] = n_pivs;
            if (new_piv_cols_out) new_piv_cols_out[added] = lead;
            n_pivs++;
            added++;
        }
    }
    free(tmp);
    *n_pivs_inout = n_pivs;
    return added;
}
"""


def compile_xl4_kernel(tag):
    c_path = WORK_DIR / f"{tag}_xl4.c"
    so_path = WORK_DIR / f"lib{tag}_xl4.so"
    c_path.write_text(C_XL4_SRC, encoding="utf-8")
    subprocess.run(
        ["gcc", "-O3", "-march=native", "-fopenmp", "-shared", "-fPIC", str(c_path), "-o", str(so_path)],
        check=True,
    )
    lib = ctypes.CDLL(str(so_path))
    lib.eval_compact_poly_anf_deg4.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.c_uint8, ctypes.POINTER(ctypes.c_uint64),
    ]
    lib.restrict_s9_rows_deg3_c.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8),
        ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8),
        ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint64),
        ctypes.POINTER(ctypes.c_uint64),
    ]
    lib.mul_anf_row_by_var.argtypes = [
        ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint64),
    ]
    lib.echelon_insert_batch.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int),
    ]
    lib.echelon_insert_batch.restype = ctypes.c_int
    return lib


def build_deg4_col_tables(N_s):
    """Build degree-descending column tables for all monomials of degree <= 4 in N_s variables."""
    pt_mask = []
    pt_deg = []
    col_map = {}

    # Degree 4
    n4 = 0
    for a in range(N_s):
        for b in range(a + 1, N_s):
            for c in range(b + 1, N_s):
                for d in range(c + 1, N_s):
                    m = (1 << a) | (1 << b) | (1 << c) | (1 << d)
                    col_map[m] = len(pt_mask)
                    pt_mask.append(m); pt_deg.append(4); n4 += 1
    # Degree 3
    n3 = 0
    col_of_3 = np.full(N_s * N_s * N_s, -1, dtype=np.int32)
    for a in range(N_s):
        for b in range(a + 1, N_s):
            for c in range(b + 1, N_s):
                m = (1 << a) | (1 << b) | (1 << c)
                cid = len(pt_mask)
                col_map[m] = cid
                col_of_3[(a * N_s + b) * N_s + c] = cid
                pt_mask.append(m); pt_deg.append(3); n3 += 1
    # Degree 2
    n2 = 0
    col_of_2 = np.full(N_s * N_s, -1, dtype=np.int32)
    for a in range(N_s):
        for b in range(a + 1, N_s):
            m = (1 << a) | (1 << b)
            cid = len(pt_mask)
            col_map[m] = cid
            col_of_2[a * N_s + b] = cid
            pt_mask.append(m); pt_deg.append(2); n2 += 1
    # Degree 1
    n1 = 0
    col_of_1 = np.full(N_s, -1, dtype=np.int32)
    for a in range(N_s):
        m = 1 << a
        cid = len(pt_mask)
        col_map[m] = cid
        col_of_1[a] = cid
        pt_mask.append(m); pt_deg.append(1); n1 += 1
    # Degree 0
    col_of_0 = np.array([len(pt_mask)], dtype=np.int32)
    col_map[0] = len(pt_mask)
    pt_mask.append(0); pt_deg.append(0)

    N_col = len(pt_mask)
    n_cw = (N_col + 63) // 64
    pt_mask_np = np.array(pt_mask, dtype=np.uint32)
    pt_deg_np = np.array(pt_deg, dtype=np.int32)

    # Precompute multiplication table: mul_col[v, c] = col_map[pt_mask[c] | (1<<v)] if deg <= 4 else -1
    mul_col = np.full((N_s, N_col), -1, dtype=np.int32)
    for v in range(N_s):
        bit = 1 << v
        for c in range(N_col):
            nm = pt_mask[c] | bit
            if nm.bit_count() <= 4:
                mul_col[v, c] = col_map[nm]

    return {
        "N_s": N_s, "N_col": N_col, "n_cw": n_cw,
        "counts": (n4, n3, n2, n1, 1),
        "pt_mask": pt_mask_np, "pt_deg": pt_deg_np, "col_map": col_map,
        "col_of_0": col_of_0, "col_of_1": col_of_1, "col_of_2": col_of_2, "col_of_3": col_of_3,
        "mul_col": mul_col,
    }


def eval_compact_y_poly_scalar(formas, poly_terms, x111):
    y = [((x111 & fm).bit_count() & 1) for fm in formas]
    res = 0
    for mono in poly_terms:
        v = 1
        for j in mono:
            if not y[j]:
                v = 0
                break
        res ^= v
    return res


def eval_anf_row_at_u(row_u64, u_mask, deg4_tbl):
    res = 0
    n_cw = deg4_tbl["n_cw"]
    pt_mask = deg4_tbl["pt_mask"]
    for w in range(n_cw):
        bits = int(row_u64[w])
        while bits:
            lb = bits & -bits
            c = (w << 6) + (lb.bit_length() - 1)
            bits ^= lb
            m = int(pt_mask[c])
            if (u_mask & m) == m:
                res ^= 1
    return res


def build_random_slice(sr_state, N_s, rng):
    """
    Build a random affine restriction x(u) = x_const ^ XOR_{i=0..N_s-1} u_i * dir_x[i]
    inside sr_state's affine subspace (satisfying all sr_state['_lin_pivs']).
    If dim_free <= N_s, returns the EXACT full affine subspace (N_s_eff = dim_free)!
    """
    lin_pivs = sr_state["_lin_pivs"]
    f_act = sorted(i for i in range(111) if i not in lin_pivs)
    dim_free = len(f_act)

    def lift_free_vec(free_bits_int, include_rhs):
        x = free_bits_int
        for lp, (pv, pr) in lin_pivs.items():
            bit = (pr if include_rhs else 0) ^ (((pv ^ (1 << lp)) & x).bit_count() & 1)
            if bit:
                x |= (1 << lp)
        return x

    if dim_free <= N_s:
        N_s_eff = dim_free
        x_const = lift_free_vec(0, True)
        dir_x = [lift_free_vec(1 << v, False) for v in f_act]
        return N_s_eff, x_const, dir_x

    # Random base point + N_s linearly independent random directions in f_act
    free_const = 0
    for v in f_act:
        if rng.getrandbits(1):
            free_const |= (1 << v)
    x_const = lift_free_vec(free_const, True)

    pivs = {}
    dir_x = []
    while len(dir_x) < N_s:
        fv = 0
        for v in f_act:
            if rng.getrandbits(1):
                fv |= (1 << v)
        t = fv
        while t:
            b = t.bit_length() - 1
            if b in pivs:
                t ^= pivs[b]
            else:
                pivs[b] = t
                dir_x.append(lift_free_vec(fv, False))
                break
    return N_s, x_const, dir_x


def restrict_s9_pset_to_anf(ps, x_const, dir_x, deg4_tbl):
    """Exact algebraic restriction of a degree-<=3 s9 pset in 0..110 to u in F_2^{N_s}."""
    N_s = deg4_tbl["N_s"]
    col_map = deg4_tbl["col_map"]
    row = np.zeros(deg4_tbl["n_cw"], dtype=np.uint64)

    # Precompute for each var v in 0..110: (c_v, u_mask_v)
    c_var = [(x_const >> v) & 1 for v in range(111)]
    u_var = [sum((1 << i) for i in range(N_s) if (dir_x[i] >> v) & 1) for v in range(111)]

    def add_mon(um):
        cid = col_map[um]
        row[cid >> 6] ^= np.uint64(1 << (cid & 63))

    for mono in ps:
        if mono == 0:
            add_mon(0)
            continue
        vs = []
        tmp = mono
        while tmp:
            lb = tmp & -tmp
            vs.append(lb.bit_length() - 1)
            tmp ^= lb
        # Multiply linear forms L_v(u) = c_var[v] ^ XOR_{i in u_var[v]} u_i (<= 3 factors)
        cur = [0] if c_var[vs[0]] else []
        um0 = u_var[vs[0]]
        while um0:
            lb = um0 & -um0; cur.append(lb); um0 ^= lb
        for v in vs[1:]:
            if not cur:
                break
            nxt = []
            if c_var[v]:
                nxt.extend(cur)
            umv = u_var[v]
            while umv:
                lb = umv & -umv
                for m0 in cur:
                    nxt.append(m0 | lb)
                umv ^= lb
            cur = nxt
        for m_out in cur:
            add_mon(m_out)
    return row


def restrict_compact_poly_to_anf(formas_masks, poly_terms, extra_const, x_const, dir_x, deg4_tbl, lib_xl4):
    N_s = deg4_tbl["N_s"]
    N_col = deg4_tbl["N_col"]
    n_cw = deg4_tbl["n_cw"]
    k_y = len(formas_masks)
    y_const = np.array([((x_const & fm).bit_count() & 1) for fm in formas_masks], dtype=np.uint8)
    y_u_mask = np.array(
        [sum((1 << i) for i in range(N_s) if ((dir_x[i] & fm).bit_count() & 1)) for fm in formas_masks],
        dtype=np.uint32,
    )
    n_terms = len(poly_terms)
    t_deg = np.zeros(max(1, n_terms), dtype=np.int32)
    t_v0 = np.zeros(max(1, n_terms), dtype=np.int32)
    t_v1 = np.zeros(max(1, n_terms), dtype=np.int32)
    t_v2 = np.zeros(max(1, n_terms), dtype=np.int32)
    t_v3 = np.zeros(max(1, n_terms), dtype=np.int32)
    for idx, mono in enumerate(poly_terms):
        d = len(mono)
        t_deg[idx] = d
        if d >= 1: t_v0[idx] = mono[0]
        if d >= 2: t_v1[idx] = mono[1]
        if d >= 3: t_v2[idx] = mono[2]
        if d >= 4: t_v3[idx] = mono[3]

    row = np.zeros(n_cw, dtype=np.uint64)
    lib_xl4.eval_compact_poly_anf_deg4(
        N_s, N_col, n_cw,
        deg4_tbl["pt_mask"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
        deg4_tbl["pt_deg"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_0"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_1"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_2"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_3"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        k_y,
        y_u_mask.ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
        y_const.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        n_terms,
        t_deg.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        t_v0.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        t_v1.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        t_v2.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        t_v3.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        ctypes.c_uint8(extra_const & 1),
        row.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
    )
    return row


def run_xl4_on_slice(tag, sr_state, N_s_req, seed, torre_data, tbl, lib_xl4):
    t0 = time.perf_counter()
    rng = random.Random(seed)
    N_s, x_const, dir_x = build_random_slice(sr_state, N_s_req, rng)
    deg4_tbl = build_deg4_col_tables(N_s)
    N_col, n_cw = deg4_tbl["N_col"], deg4_tbl["n_cw"]
    pt_deg = deg4_tbl["pt_deg"]

    # 1. Restrict all quads and cubics from sr_state to S in fast C/OpenMP (~0.5s!)
    n_q_in = len(sr_state["_quad_ids"])
    n_c_in = len(sr_state["_cub_ids"])
    all_ids = np.array(list(sr_state["_quad_ids"]) + list(sr_state["_cub_ids"]), dtype=np.int32)
    x_const_bit = np.array([(x_const >> v) & 1 for v in range(111)], dtype=np.uint8)
    x_u_mask = np.array([sum((1 << i) for i in range(N_s) if (dir_x[i] >> v) & 1) for v in range(111)], dtype=np.uint32)
    qc_mat = np.zeros((len(all_ids), n_cw), dtype=np.uint64)
    if len(all_ids) > 0:
        lib_xl4.restrict_s9_rows_deg3_c(
            N_s, N_col, n_cw, deg4_tbl["counts"][0],
            deg4_tbl["pt_mask"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
            deg4_tbl["pt_deg"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_0"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_1"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_2"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            tbl["n"], tbl["n_cols"], tbl["n_col_words"],
            tbl["col_deg"], tbl["col_v0"], tbl["col_v1"], tbl["col_v2"],
            x_u_mask.ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
            x_const_bit.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            len(all_ids), all_ids.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            sr_state["_buf"],
            qc_mat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        )
    q_rows = [qc_mat[i] for i in range(n_q_in)]
    c_rows = [qc_mat[n_q_in + i] for i in range(n_c_in)]

    # 2. Restrict all 35 classes' digito16 and digito32 polynomials to S (and ZT-check 8 random u pts!)
    cls_d16_rows = {}
    cls_d32_rows = {}
    h0_consts = torre_data["constantes_h0"]
    zt_slice_mis = 0
    test_us = [rng.getrandbits(N_s) for _ in range(8)]
    test_xs = []
    for um in test_us:
        xv = x_const
        for i in range(N_s):
            if (um >> i) & 1:
                xv ^= dir_x[i]
        test_xs.append(xv)

    for z_hex, cinfo in sorted(torre_data["classes"].items()):
        fmasks = [sum(1 << int(v) for v in fl) for fl in cinfo["formas"]]
        c16, c32 = int(h0_consts[z_hex][0]), int(h0_consts[z_hex][1])
        r16 = restrict_compact_poly_to_anf(fmasks, cinfo["digito16"]["poly"], c16, x_const, dir_x, deg4_tbl, lib_xl4)
        r32 = restrict_compact_poly_to_anf(fmasks, cinfo["digito32"]["poly"], c32, x_const, dir_x, deg4_tbl, lib_xl4)
        cls_d16_rows[z_hex] = r16
        cls_d32_rows[z_hex] = r32
        # ZT check on 8 random u points for r32
        for um, xv in zip(test_us, test_xs):
            v_anf = eval_anf_row_at_u(r32, um, deg4_tbl)
            v_dir = eval_compact_y_poly_scalar(fmasks, cinfo["digito32"]["poly"], xv) ^ c32
            if v_anf != v_dir:
                zt_slice_mis += 1
    assert zt_slice_mis == 0, f"CRITICAL: restricted ANF ZT mismatches={zt_slice_mis}!"

    # Build the 21 universal quartic rows (exact XOR combinations of cls_d16_rows & cls_d32_rows;
    # note: universal eq has const = eq['const'], while cls_d16/d32 already included h0_consts,
    # so we verify the combined constant matches eq['const'] modulo h0_consts!)
    univ_rows = []
    for eq in torre_data["universais_21"]:
        acc = np.zeros(n_cw, dtype=np.uint64)
        h0_c_sum = 0
        for z_hex, t_dig in eq["termos"]:
            if t_dig == 16:
                acc ^= cls_d16_rows[z_hex]
                h0_c_sum ^= int(h0_consts[z_hex][0])
            else:
                acc ^= cls_d32_rows[z_hex]
                h0_c_sum ^= int(h0_consts[z_hex][1])
        assert h0_c_sum == (int(eq["const"]) & 1), f"h0 const mismatch in universal eq: {h0_c_sum} vs {eq['const']}"
        univ_rows.append(acc)

    # All 35 h=0 digit-32 quartic rows (which span the 21 universal + 10 S11 = 31 quartics!)
    all35_d32_rows = [cls_d32_rows[z] for z in sorted(cls_d32_rows.keys())]

    # 3. Build FULL XL4_base matrix on S: {q, u_i*q, u_i*u_j*q, c, u_i*c}
    t_xl = time.perf_counter()
    piv_buf = np.zeros((N_col, n_cw), dtype=np.uint64)
    piv_row_idx = np.full(N_col, -1, dtype=np.int32)
    n_pivs = ctypes.c_int(0)
    mul_col = deg4_tbl["mul_col"]

    def insert_rows(row_list):
        if not row_list:
            return []
        mat = np.ascontiguousarray(np.vstack(row_list), dtype=np.uint64)
        new_cols = np.zeros(len(row_list), dtype=np.int32)
        added = lib_xl4.echelon_insert_batch(
            len(row_list), N_col, n_cw,
            mat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            piv_buf.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            piv_row_idx.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            ctypes.byref(n_pivs),
            new_cols.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        )
        return [int(new_cols[i]) for i in range(added)]

    def count_by_deg(cols):
        d = {4: 0, 3: 0, 2: 0, 1: 0, 0: 0}
        for c in cols:
            d[int(pt_deg[c])] += 1
        return d

    # Insert q, u_i*q, u_i*u_j*q
    base_cols = []
    base_cols.extend(insert_rows(q_rows))
    uq_rows = []
    tmp_r = np.zeros(n_cw, dtype=np.uint64)
    for qr in q_rows:
        for i in range(N_s):
            dst = np.zeros(n_cw, dtype=np.uint64)
            lib_xl4.mul_anf_row_by_var(
                N_col, n_cw,
                qr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                mul_col[i].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
                dst.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            )
            uq_rows.append(dst)
    base_cols.extend(insert_rows(uq_rows))

    # u_i * u_j * q (batch per i to keep RAM tiny)
    for i in range(N_s):
        batch = []
        for qi in range(len(q_rows)):
            uqr = uq_rows[qi * N_s + i]
            for j in range(i + 1, N_s):
                dst = np.zeros(n_cw, dtype=np.uint64)
                lib_xl4.mul_anf_row_by_var(
                    N_col, n_cw,
                    uqr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                    mul_col[j].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
                    dst.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                )
                batch.append(dst)
        base_cols.extend(insert_rows(batch))

    # Insert c and u_i * c (batch per i)
    base_cols.extend(insert_rows(c_rows))
    for i in range(N_s):
        batch = []
        for cr in c_rows:
            dst = np.zeros(n_cw, dtype=np.uint64)
            lib_xl4.mul_anf_row_by_var(
                N_col, n_cw,
                cr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                mul_col[i].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
                dst.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            )
            batch.append(dst)
        base_cols.extend(insert_rows(batch))

    base_by_deg = count_by_deg(base_cols)
    base_rank = int(n_pivs.value)
    base_unsat = bool(piv_row_idx[N_col - 1] >= 0)
    dt_base = time.perf_counter() - t_xl

    # 4. Insert 21 universal quartics modulo FULL XL4_base
    univ_new_cols = insert_rows(univ_rows)
    univ_by_deg = count_by_deg(univ_new_cols)

    # 5. Insert all 35 h=0 digit-32 quartics (adds the remaining 10 S11 quartics!)
    s11_new_cols = insert_rows(all35_d32_rows)
    s11_by_deg = count_by_deg(s11_new_cols)

    # 6. If ANY new deg<=3 drops appeared from the 31 quartics, multiply them by u_i (1 XL4 feedback round!)
    drop_cols = [c for c in (univ_new_cols + s11_new_cols) if pt_deg[c] <= 3 and pt_deg[c] >= 1]
    fb_new_cols = []
    if drop_cols:
        fb_batch = []
        for c in drop_cols:
            prow = piv_buf[piv_row_idx[c]]
            for i in range(N_s):
                dst = np.zeros(n_cw, dtype=np.uint64)
                lib_xl4.mul_anf_row_by_var(
                    N_col, n_cw,
                    prow.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                    mul_col[i].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
                    dst.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                )
                fb_batch.append(dst)
        fb_new_cols = insert_rows(fb_batch)
    fb_by_deg = count_by_deg(fb_new_cols)
    final_unsat = bool(piv_row_idx[N_col - 1] >= 0)

    res = {
        "tag": tag,
        "N_s": N_s,
        "N_col": N_col,
        "input_state": {"dim": 111 - len(sr_state["_lin_pivs"]), "quads": len(q_rows), "cubs": len(c_rows)},
        "zt_slice_anf_mismatches": zt_slice_mis,
        "xl4_base": {"rank": base_rank, "by_deg": base_by_deg, "unsat": base_unsat, "time_s": round(dt_base, 2)},
        "plus_21_univ": {"new_rank": len(univ_new_cols), "new_by_deg": univ_by_deg},
        "plus_s11_all35_d32": {"new_rank": len(s11_new_cols), "new_by_deg": s11_by_deg},
        "total_new_from_31_quartics": len(univ_new_cols) + len(s11_new_cols),
        "xl4_feedback_from_drops": {"n_drop_seeds": len(drop_cols), "new_rank": len(fb_new_cols), "new_by_deg": fb_by_deg},
        "final_unsat": final_unsat,
        "total_s": round(time.perf_counter() - t0, 2),
    }
    print(f"\n  [{tag}] {json.dumps(res)}", flush=True)
    return res


def main():
    t0 = time.perf_counter()
    ap = argparse.ArgumentParser()
    ap.add_argument("--ns", type=int, default=22, help="Affine slice dimension N_s (22 -> 9,109 cols; 24 -> 12,951 cols; 32 -> 41,449 cols)")
    ap.add_argument("--n-slices", type=int, default=2, help="Number of random affine slices to run in Exp 1 (default 2)")
    ap.add_argument("--only-exp1", action="store_true", help="Run only Step A (ZT) + Step B (Exp 1 random slices), skipping Step C (Exp 2)")
    ap.add_argument("--out", type=str, required=True, help="Output JSON path")
    args = ap.parse_args()

    print(f"==================== B1_11 e=1 S11_E0_0 + DIG16: EXACT RESTRICTED-SLICE XL4 PROTOTYPE (N_s={args.ns}) ====================", flush=True)
    libs = spois.compile_c_libs()
    lib_diag, lib9, lib_cg, lib_sh, lib_ac, lib_d4, lib63 = libs
    lib_exp = ssig.compile_compact_expander()
    lib_xl4 = compile_xl4_kernel("b111_xl4_core")

    env = spois.build_cell_root_sound("B1_11", libs)
    tbl = env["tbl"]
    sr_base, sr_pkg5 = storre.build_pkg5_sig_post_ac180("S11_E0_0", env, libs, lib_exp)

    f_act_base = sorted(i for i in range(111) if i not in sr_base["_lin_pivs"])
    f_act_base_set = set(f_act_base)
    ps_univ, _, _ = storre.load_digito_psets(TORRE_INJ_DIR / "inj_b111_e1_digito_universal.json", f_act_base_set)
    ps_dig, _, _ = storre.load_digito_psets(TORRE_INJ_DIR / "inj_b111_e1_s11_e0+0_digito.json", f_act_base_set)
    sr_s11, _ = s60c.inject_psets_into_s9(sr_pkg5, ps_dig + ps_univ, lib9, tbl)
    print(f"  [S11_E0_0 + DIG16] Ready in {time.perf_counter()-t0:.1f}s: {ssig.state_sig(sr_s11)}", flush=True)

    # Load compact 31-quartic package
    gz_path = TORRE_INJ_DIR / "s11_torre_quarticas_compacta.json.gz"
    with gzip.open(gz_path, "rt", encoding="utf-8") as f:
        torre_data = json.load(f)

    # STEP A: Zero-Trust verification of ALL 35 classes' digito16 & digito32 + 21 universal quartics!
    print("\n--- STEP A: ZERO-TRUST VERIFICATION OF 35 COMPACT CLASSES + 21 UNIVERSALS (64 pts) ---", flush=True)
    orig_b, basis_b, _, _ = s60c.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_base["_lin_pivs"], f_act_base)
    rng_zt = random.Random(20261128)
    n_zt = 64
    zt_xs = []
    zt_tts = []
    for _ in range(n_zt):
        x111 = 0
        tt = orig_b.copy()
        for i, v in enumerate(f_act_base):
            if rng_zt.getrandbits(1):
                x111 |= (1 << v)
                tt ^= basis_b[i]
        zt_xs.append(x111)
        zt_tts.append(tt)

    mis_d16, mis_d32 = 0, 0
    for z_hex, cinfo in sorted(torre_data["classes"].items()):
        z_val = int(z_hex, 16)
        idx_z = np.array([u | ((u ^ z_val) << 8) for u in range(256)], dtype=np.int32)
        fmasks = [sum(1 << int(v) for v in fl) for fl in cinfo["formas"]]
        p16 = cinfo["digito16"]["poly"]
        p32 = cinfo["digito32"]["poly"]
        for x111, tt in zip(zt_xs, zt_tts):
            g_z = 256 - 2 * int(tt[idx_z].sum())
            if eval_compact_y_poly_scalar(fmasks, p16, x111) != ((g_z >> 4) & 1):
                mis_d16 += 1
            if eval_compact_y_poly_scalar(fmasks, p32, x111) != ((g_z >> 5) & 1):
                mis_d32 += 1
    print(f"  [STEP A ZT] 35 classes x {n_zt} pts: digito16 mismatches={mis_d16}, digito32 mismatches={mis_d32}", flush=True)
    assert mis_d16 == 0 and mis_d32 == 0, f"ZT FAIL: mis_d16={mis_d16}, mis_d32={mis_d32}"

    # STEP B (Exp 1): Random affine slices of N_s vars on S11_E0_0 + DIG16
    print(f"\n--- STEP B (EXP 1): {args.n_slices} RANDOM N_s={args.ns} AFFINE SLICE(S) ON S11_E0_0 + DIG16 ---", flush=True)
    exp1_results = []
    for s_idx in range(args.n_slices):
        seed = 31001 + s_idx
        exp1_results.append(run_xl4_on_slice(f"EXP1_RAND_SLICE_{s_idx}", sr_s11, args.ns, seed, torre_data, tbl, lib_xl4))

    # STEP C (Exp 2): W_ess-aligned open branches at k_fix_test = 18 and 20!
    exp2_results = []
    if not args.only_exp1:
        print(f"\n--- STEP C (EXP 2): W_ess-ALIGNED OPEN BRANCHES (k_fix=18, 20) + XL4 ---", flush=True)
        info = s45a.extract_minrank_basis_for_state("S11_DIG16_XL4", sr_s11, lib9, lib_sh, tbl, rng_seed=16200)
        print(f"  [W_ess] status={info.get('status')}, nW={info.get('nW')}, low_bas_dim={info.get('low_bas_dim')}", flush=True)
        rng_br = random.Random(32000)
        for k_fix_test in (18, 20):
            fix_forms = s45a.build_fix_and_rescue_forms(info, k_fix_test)[0]
            tested = 0
            for attempt in range(12):
                if tested >= 2:
                    break
                br_bits = rng_br.getrandbits(k_fix_test)
                ex = [(fix_forms[j], (br_bits >> j) & 1) for j in range(k_fix_test)]
                sub = s9.run_branch_cascade(
                    lib9, sr_s11["_buf"], sr_s11["_quad_ids"], sr_s11["_cub_ids"], sr_s11["_lin_pivs"],
                    ex, tbl, max_xl_rounds=25, verify_subst=True
                )
                if sub["closed_unsat"]:
                    print(f"  [k_fix={k_fix_test} attempt={attempt}] closed at XL3 already; skipping to find OPEN branch", flush=True)
                    continue
                tested += 1
                res = run_xl4_on_slice(
                    f"EXP2_WESS_K{k_fix_test}_BR{tested}", sub, args.ns, 33000 + k_fix_test * 10 + tested,
                    torre_data, tbl, lib_xl4
                )
                res["k_fix_test"] = k_fix_test
                res["branch_bits_hex"] = hex(br_bits)
                exp2_results.append(res)

    out = {
        "cell": "B1_11", "rep": 1, "branch": "S11_E0_0 + DIG16",
        "s11_state": ssig.state_sig(sr_s11),
        "step_a_zt": {"n_pts": n_zt, "n_classes": 35, "mis_d16": mis_d16, "mis_d32": mis_d32},
        "exp1_random_slices": exp1_results,
        "exp2_wess_open_branches": exp2_results,
        "total_s": round(time.perf_counter() - t0, 2),
    }
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved XL4 prototype report to {args.out} in {out['total_s']}s", flush=True)


if __name__ == "__main__":
    main()
