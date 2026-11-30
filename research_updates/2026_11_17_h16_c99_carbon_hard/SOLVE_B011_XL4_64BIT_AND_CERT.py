#!/usr/bin/env python3
"""
SOLVE_B011_XL4_64BIT_AND_CERT.py

Track A Deliverables (100% Sound, C5-free, no G_z, force_k=-1 on B0_11):
  1. Clean 64-bit XL4 C/OpenMP kernel fixing __builtin_ctz -> __builtin_ctzll
     (lines 122 & 226 of XL4P64.py) with explicit N_s=36 Mobius ZT self-audit
     on 16 36-bit points exercising bits 32..35 (0 mismatches), then exact
     XL4_base runs at N_s=34 and N_s=36 on:
       - B0_11_root (by_deg[1], L_b011 in span == True, L_b011+1 == False)
       - B0_11 e=5 (2 random seeds each at N_s=34 and N_s=36: d0=1, U=True, identical rank)
       - B0_11 e=8 (2 random seeds each at N_s=34 and N_s=36: d0=1, U=True, identical rank)
       - B0_11 e=2 (control survivor: d0=0, U=False at N_s=34 and N_s=36)
  2. Explicit Global Degree-4 Provenance / Nullstellensatz Certificate for
     L_b011(x) = 0 on B0_11_root (dim=110, q=2, c=388):
       - Ablation probes (c_only, q0+c, q1+c, q_deg1+c, full)
       - Exact row provenance & full syzygy basis extraction on N_s=28
       - Anchor-provenance global lifting to ALL 111 variables:
           sum_{i=0..1} P_i(x)*q_i(x) + sum_{j=0..387} L_j(x)*c_j(x) == L_b011(x)
       - Double Zero-Trust verification:
           (a) 256 completely UNCONSTRAINED random x in F_2^{110} (0 mismatches)
           (b) 100% deterministic symbolic monomial-by-monomial verification in
               F_2[x_0..x_{110}] / (x_v^2 - x_v) over all 6,217,037 deg<=4 monomials!
"""

import argparse
import ctypes
import gc
import hashlib
import json
import multiprocessing
import os
import random
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from itertools import combinations
from pathlib import Path
import numpy as np

# Ensure repo scripts are importable
REPO_DIR = Path("/tmp/repo/research_updates/2026_11_17_h16_c99_carbon_hard")
if REPO_DIR.exists():
    sys.path.insert(0, str(REPO_DIR))
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B000_K1_XL4_33QUARTICS as b000_q33


def ptr_i32(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_int))
def ptr_u8(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8))
def ptr_u64(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64))


C_XL4_64_SRC = r"""
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#ifdef _OPENMP
#include <omp.h>
#endif

// Exact 64-bit bit-sliced evaluation of a compact y_j polynomial (degree <= 4)
// followed by exact degree-<=4 Mobius inversion over N_col = C(N_s, <=4) points.
// FIXED: __builtin_ctzll(m) (64-bit!) for N_s > 32.
void eval_compact_poly_anf_deg4(
    int N_s, int N_col, int n_cw,
    const uint64_t *pt_mask,
    const int *pt_deg,
    const int *col_of_0,
    const int *col_of_1,
    const int *col_of_2,
    const int *col_of_3,
    int k_y,
    const uint64_t *y_u_mask,
    const uint8_t  *y_const,
    int n_terms,
    const int *t_deg,
    const int *t_v0, const int *t_v1, const int *t_v2, const int *t_v3,
    uint8_t extra_const,
    uint64_t *row_out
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
            uint64_t ym = y_u_mask[j];
            uint8_t yc = y_const[j];
            for (int lane = 0; lane < cnt; lane++) {
                uint8_t bit = yc ^ (uint8_t)(__builtin_parityll(pt_mask[base + lane] & ym));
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

    memset(row_out, 0, (size_t)n_cw * sizeof(uint64_t));
    uint8_t v0 = vals[col_of_0[0]];
    if (v0) row_out[col_of_0[0] >> 6] |= (1ULL << (col_of_0[0] & 63));

    for (int c = 0; c < N_col; c++) {
        int d = pt_deg[c];
        if (d == 0) continue;
        uint64_t m = pt_mask[c];
        int b[4], nb = 0;
        while (m) { int bi = __builtin_ctzll(m); b[nb++] = bi; m &= m - 1; }
        uint8_t coeff = vals[c] ^ v0;
        if (d == 1) {
            // coeff = f({b0}) ^ f(0)
        } else if (d == 2) {
            coeff ^= vals[col_of_1[b[0]]] ^ vals[col_of_1[b[1]]];
        } else if (d == 3) {
            coeff ^= vals[col_of_1[b[0]]] ^ vals[col_of_1[b[1]]] ^ vals[col_of_1[b[2]]];
            coeff ^= vals[col_of_2[b[0]*N_s + b[1]]]
                   ^ vals[col_of_2[b[0]*N_s + b[2]]]
                   ^ vals[col_of_2[b[1]*N_s + b[2]]];
        } else {
            coeff ^= vals[col_of_1[b[0]]] ^ vals[col_of_1[b[1]]]
                   ^ vals[col_of_1[b[2]]] ^ vals[col_of_1[b[3]]];
            coeff ^= vals[col_of_2[b[0]*N_s + b[1]]] ^ vals[col_of_2[b[0]*N_s + b[2]]]
                   ^ vals[col_of_2[b[0]*N_s + b[3]]] ^ vals[col_of_2[b[1]*N_s + b[2]]]
                   ^ vals[col_of_2[b[1]*N_s + b[3]]] ^ vals[col_of_2[b[2]*N_s + b[3]]];
            coeff ^= vals[col_of_3[(b[0]*N_s + b[1])*N_s + b[2]]]
                   ^ vals[col_of_3[(b[0]*N_s + b[1])*N_s + b[3]]]
                   ^ vals[col_of_3[(b[0]*N_s + b[2])*N_s + b[3]]]
                   ^ vals[col_of_3[(b[1]*N_s + b[2])*N_s + b[3]]];
        }
        if (coeff) row_out[c >> 6] |= (1ULL << (c & 63));
    }
    free(vals);
}

// Fast 64-bit bit-sliced C/OpenMP restriction of n_rows degree-<=3 s9 rows
// onto N_s-var affine slice x(u) = x_const ^ XOR u_i * dir_x[i], followed by
// exact deg<=3 Mobius inversion.
// FIXED: __builtin_ctzll(m) (64-bit!) for N_s > 32.
void restrict_s9_rows_deg3_c(
    int N_s, int N_col, int n_cw, int n4,
    const uint64_t *pt_mask,
    const int *pt_deg,
    const int *col_of_0, const int *col_of_1, const int *col_of_2,
    int n_s9_vars, int n_s9_cols, int n_s9_cw,
    const uint8_t *s9_col_deg, const uint8_t *s9_v0, const uint8_t *s9_v1, const uint8_t *s9_v2,
    const uint64_t *x_u_mask, const uint8_t *x_const_bit,
    int n_rows, const int *row_ids, const uint64_t *s9_buf,
    uint64_t *out_rows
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
                uint64_t xm = x_u_mask[v];
                uint8_t xc = x_const_bit[v];
                for (int lane = 0; lane < cnt; lane++) {
                    uint8_t bit = xc ^ (uint8_t)(__builtin_parityll(pt_mask[n4 + base + lane] & xm));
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
            uint64_t m = pt_mask[c];
            int b[3], nb = 0;
            while (m) { int bi = __builtin_ctzll(m); b[nb++] = bi; m &= m - 1; }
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

void mul_anf_row_by_var(
    int N_col, int n_cw,
    const uint64_t *src_row,
    const int *mul_col_v,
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
    uint64_t *restrict tmp = (uint64_t *)malloc((size_t)n_cw * sizeof(uint64_t));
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
                    const uint64_t *restrict prow = piv_buf + (size_t)pi * n_cw;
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

// Exact provenance-tracking echelon insertion: tracks which original input rows
// combine to produce every pivot row AND records every zero-reduced row as a syzygy!
int echelon_insert_batch_with_prov(
    int n_rows, int N_col, int n_cw, int n_pw, int row_id_offset,
    const uint64_t *rows_in,
    uint64_t *piv_buf,
    uint64_t *piv_prov,
    int *piv_row_idx,
    int *n_pivs_inout,
    uint64_t *syz_buf,
    int *n_syz_inout,
    int max_syz,
    int *new_piv_cols_out
) {
    int n_pivs = *n_pivs_inout;
    int n_syz = *n_syz_inout;
    int added = 0;
    uint64_t *restrict tmp = (uint64_t *)malloc((size_t)n_cw * sizeof(uint64_t));
    uint64_t *restrict tprov = (uint64_t *)malloc((size_t)n_pw * sizeof(uint64_t));
    for (int r = 0; r < n_rows; r++) {
        memcpy(tmp, rows_in + (size_t)r * n_cw, (size_t)n_cw * sizeof(uint64_t));
        memset(tprov, 0, (size_t)n_pw * sizeof(uint64_t));
        int gid = row_id_offset + r;
        tprov[gid >> 6] |= (1ULL << (gid & 63));
        int lead = -1;
        for (int w = 0; w < n_cw; w++) {
            uint64_t v = tmp[w];
            while (v) {
                int b = __builtin_ctzll(v);
                int col = (w << 6) | b;
                int pi = piv_row_idx[col];
                if (pi >= 0) {
                    const uint64_t *restrict prow = piv_buf + (size_t)pi * n_cw;
                    const uint64_t *restrict pprov = piv_prov + (size_t)pi * n_pw;
                    for (int k = w; k < n_cw; k++) tmp[k] ^= prow[k];
                    for (int p = 0; p < n_pw; p++) tprov[p] ^= pprov[p];
                    v = tmp[w];
                } else {
                    lead = col;
                    goto found_lead_p;
                }
            }
        }
    found_lead_p:
        if (lead >= 0) {
            memcpy(piv_buf + (size_t)n_pivs * n_cw, tmp, (size_t)n_cw * sizeof(uint64_t));
            memcpy(piv_prov + (size_t)n_pivs * n_pw, tprov, (size_t)n_pw * sizeof(uint64_t));
            piv_row_idx[lead] = n_pivs;
            if (new_piv_cols_out) new_piv_cols_out[added] = lead;
            n_pivs++;
            added++;
        } else {
            if (syz_buf && n_syz < max_syz) {
                memcpy(syz_buf + (size_t)n_syz * n_pw, tprov, (size_t)n_pw * sizeof(uint64_t));
            }
            n_syz++;
        }
    }
    free(tmp);
    free(tprov);
    *n_pivs_inout = n_pivs;
    *n_syz_inout = n_syz;
    return added;
}

// Reduce a target row against piv_buf/piv_prov without mutating the echelon basis.
// Returns -1 if target is in span (remainder == 0), else returns first uneliminated col.
int reduce_row_with_prov(
    int N_col, int n_cw, int n_pw,
    const uint64_t *target_row,
    const uint64_t *piv_buf,
    const uint64_t *piv_prov,
    const int *piv_row_idx,
    uint64_t *prov_out
) {
    uint64_t *restrict tmp = (uint64_t *)malloc((size_t)n_cw * sizeof(uint64_t));
    memcpy(tmp, target_row, (size_t)n_cw * sizeof(uint64_t));
    if (prov_out) memset(prov_out, 0, (size_t)n_pw * sizeof(uint64_t));
    int rem_col = -1;
    for (int w = 0; w < n_cw; w++) {
        uint64_t v = tmp[w];
        while (v) {
            int b = __builtin_ctzll(v);
            int col = (w << 6) | b;
            int pi = piv_row_idx[col];
            if (pi >= 0) {
                const uint64_t *restrict prow = piv_buf + (size_t)pi * n_cw;
                for (int k = w; k < n_cw; k++) tmp[k] ^= prow[k];
                if (prov_out && piv_prov) {
                    const uint64_t *restrict pprov = piv_prov + (size_t)pi * n_pw;
                    for (int p = 0; p < n_pw; p++) prov_out[p] ^= pprov[p];
                }
                v = tmp[w];
            } else {
                rem_col = col;
                goto done_red;
            }
        }
    }
done_red:
    free(tmp);
    return rem_col;
}

// 100% DETERMINISTIC SYMBOLIC POLYNOMIAL ACCUMULATOR in F_2[x_0..x_{110}] / (x_v^2 - x_v)
// over ALL C(111, <=4) = 6,217,037 monomials (777 KB bitset in L2 cache!).
// Accumulates product of poly A (deg<=2, na terms) * poly B (deg<=3, nb terms) into acc_bits.
// Each term i of A is (a_deg[i], a_v0[i], a_v1[i]) with a_v0 < a_v1;
// Each term j of B is (b_deg[j], b_v0[j], b_v1[j], b_v2[j]) with b_v0 < b_v1 < b_v2.
static uint32_t C2_TBL[115], C3_TBL[115], C4_TBL[115];
static int BINOM_INIT = 0;

static void init_binom_tbl(void) {
    if (BINOM_INIT) return;
    for (int n = 0; n < 115; n++) {
        C2_TBL[n] = (n >= 2) ? (uint32_t)((n * (n - 1)) / 2) : 0;
        C3_TBL[n] = (n >= 3) ? (uint32_t)(((uint64_t)n * (n - 1) * (n - 2)) / 6) : 0;
        C4_TBL[n] = (n >= 4) ? (uint32_t)(((uint64_t)n * (n - 1) * (n - 2) * (n - 3)) / 24) : 0;
    }
    BINOM_INIT = 1;
}

static inline uint32_t colex_idx_111(const uint8_t *v, int deg) {
    if (deg == 0) return 0U;
    if (deg == 1) return 1U + (uint32_t)v[0];
    if (deg == 2) return 112U + (uint32_t)v[0] + C2_TBL[v[1]];
    if (deg == 3) return 6217U + (uint32_t)v[0] + C2_TBL[v[1]] + C3_TBL[v[2]];
    return 228032U + (uint32_t)v[0] + C2_TBL[v[1]] + C3_TBL[v[2]] + C4_TBL[v[3]];
}

void sym_accum_prod_111(
    int na, const uint8_t *a_deg, const uint8_t *a_v0, const uint8_t *a_v1,
    int nb, const uint8_t *b_deg, const uint8_t *b_v0, const uint8_t *b_v1, const uint8_t *b_v2,
    uint64_t *acc_bits
) {
    init_binom_tbl();
    for (int i = 0; i < na; i++) {
        int da = a_deg[i];
        uint8_t av[2];
        av[0] = a_v0[i]; av[1] = a_v1[i];
        for (int j = 0; j < nb; j++) {
            int db = b_deg[j];
            uint8_t bv[3];
            bv[0] = b_v0[j]; bv[1] = b_v1[j]; bv[2] = b_v2[j];
            uint8_t mv[5];
            int ia = 0, ib = 0, dm = 0;
            while (ia < da && ib < db) {
                if (av[ia] < bv[ib]) {
                    mv[dm++] = av[ia++];
                } else if (bv[ib] < av[ia]) {
                    mv[dm++] = bv[ib++];
                } else {
                    mv[dm++] = av[ia++];
                    ib++;
                }
            }
            while (ia < da) mv[dm++] = av[ia++];
            while (ib < db) mv[dm++] = bv[ib++];
            uint32_t idx = colex_idx_111(mv, dm);
            acc_bits[idx >> 6] ^= (1ULL << (idx & 63));
        }
    }
}

// Fast C/OpenMP batch evaluation of n_rows s9 rows on n_pts 111-bit points (x_lo, x_hi).
void eval_s9_rows_at_pts_c(
    int n_pts, const uint64_t *x_lo, const uint64_t *x_hi,
    int n_s9_cols, int n_s9_cw,
    const uint8_t *s9_col_deg, const uint8_t *s9_v0, const uint8_t *s9_v1, const uint8_t *s9_v2,
    int n_rows, const int *row_ids, const uint64_t *s9_buf,
    uint8_t *out_vals // (n_pts * n_rows,)
) {
    #pragma omp parallel for schedule(static)
    for (int p = 0; p < n_pts; p++) {
        uint8_t xv[128];
        uint64_t lo = x_lo[p], hi = x_hi[p];
        for (int v = 0; v < 64; v++) xv[v] = (uint8_t)((lo >> v) & 1ULL);
        for (int v = 64; v < 111; v++) xv[v] = (uint8_t)((hi >> (v - 64)) & 1ULL);
        for (int ri = 0; ri < n_rows; ri++) {
            const uint64_t *srow = s9_buf + (size_t)row_ids[ri] * n_s9_cw;
            uint8_t acc = 0;
            for (int w = 0; w < n_s9_cw; w++) {
                uint64_t bits = srow[w];
                while (bits) {
                    int c = (w << 6) | __builtin_ctzll(bits);
                    bits &= bits - 1;
                    uint8_t dg = s9_col_deg[c];
                    if (dg == 0) acc ^= 1;
                    else if (dg == 1) acc ^= xv[s9_v0[c]];
                    else if (dg == 2) acc ^= (uint8_t)(xv[s9_v0[c]] & xv[s9_v1[c]]);
                    else acc ^= (uint8_t)(xv[s9_v0[c]] & xv[s9_v1[c]] & xv[s9_v2[c]]);
                }
            }
            out_vals[(size_t)p * n_rows + ri] = acc;
        }
    }
}

// Fast C direct symbolic accumulation of poly A (deg<=2) * s9 row rid directly from s9_buf!
int sym_accum_s9_row_prod_111(
    int na, const uint8_t *a_deg, const uint8_t *a_v0, const uint8_t *a_v1,
    int n_s9_cw, const uint8_t *s9_col_deg, const uint8_t *s9_v0, const uint8_t *s9_v1, const uint8_t *s9_v2,
    int rid, const uint64_t *s9_buf,
    uint64_t *acc_bits
) {
    init_binom_tbl();
    const uint64_t *srow = s9_buf + (size_t)rid * n_s9_cw;
    int nb_terms = 0;
    for (int w = 0; w < n_s9_cw; w++) {
        uint64_t bits = srow[w];
        while (bits) {
            int c = (w << 6) | __builtin_ctzll(bits);
            bits &= bits - 1;
            nb_terms++;
            int db = s9_col_deg[c];
            uint8_t bv[3];
            bv[0] = s9_v0[c]; bv[1] = s9_v1[c]; bv[2] = s9_v2[c];
            // Ensure bv[0..db-1] is sorted ascending
            if (db == 2 && bv[0] > bv[1]) { uint8_t t = bv[0]; bv[0] = bv[1]; bv[1] = t; }
            else if (db == 3) {
                if (bv[0] > bv[1]) { uint8_t t = bv[0]; bv[0] = bv[1]; bv[1] = t; }
                if (bv[1] > bv[2]) { uint8_t t = bv[1]; bv[1] = bv[2]; bv[2] = t; }
                if (bv[0] > bv[1]) { uint8_t t = bv[0]; bv[0] = bv[1]; bv[1] = t; }
            }
            for (int i = 0; i < na; i++) {
                int da = a_deg[i];
                uint8_t av[2];
                av[0] = a_v0[i]; av[1] = a_v1[i];
                uint8_t mv[5];
                int ia = 0, ib = 0, dm = 0;
                while (ia < da && ib < db) {
                    if (av[ia] < bv[ib]) mv[dm++] = av[ia++];
                    else if (bv[ib] < av[ia]) mv[dm++] = bv[ib++];
                    else { mv[dm++] = av[ia++]; ib++; }
                }
                while (ia < da) mv[dm++] = av[ia++];
                while (ib < db) mv[dm++] = bv[ib++];
                uint32_t idx = colex_idx_111(mv, dm);
                acc_bits[idx >> 6] ^= (1ULL << (idx & 63));
            }
        }
    }
    return nb_terms;
}
"""


def compile_xl4_64_kernel(build_dir: Path, tag: str = "xl4_64_cert", use_omp: bool = False):
    c_path = build_dir / f"{tag}.c"
    so_path = build_dir / f"lib{tag}.so"
    c_path.write_text(C_XL4_64_SRC, encoding="utf-8")
    cmd = ["gcc", "-O3", "-march=native"]
    if use_omp:
        cmd.append("-fopenmp")
    cmd.extend(["-shared", "-fPIC", str(c_path), "-o", str(so_path)])
    subprocess.run(cmd, check=True)
    return load_xl4_64_kernel(so_path), so_path


def load_xl4_64_kernel(so_path: Path):
    lib = ctypes.CDLL(str(so_path))
    lib.eval_compact_poly_anf_deg4.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.c_uint8, ctypes.POINTER(ctypes.c_uint64),
    ]
    lib.restrict_s9_rows_deg3_c.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8),
        ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8),
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint8),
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
    lib.echelon_insert_batch_with_prov.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint64),
        ctypes.POINTER(ctypes.c_int), ctypes.c_int, ctypes.POINTER(ctypes.c_int),
    ]
    lib.echelon_insert_batch_with_prov.restype = ctypes.c_int
    lib.reduce_row_with_prov.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint64),
    ]
    lib.reduce_row_with_prov.restype = ctypes.c_int
    lib.sym_accum_prod_111.argtypes = [
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8),
        ctypes.POINTER(ctypes.c_uint64),
    ]
    lib.eval_s9_rows_at_pts_c.argtypes = [
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint64),
        ctypes.POINTER(ctypes.c_uint8),
    ]
    lib.sym_accum_s9_row_prod_111.argtypes = [
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint64),
        ctypes.POINTER(ctypes.c_uint64),
    ]
    lib.sym_accum_s9_row_prod_111.restype = ctypes.c_int
    return lib


def build_deg4_col_tables(N_s: int):
    pt_mask = []
    pt_deg = []
    col_map = {}

    n4 = 0
    for a in range(N_s):
        for b in range(a + 1, N_s):
            for c in range(b + 1, N_s):
                for d in range(c + 1, N_s):
                    m = (1 << a) | (1 << b) | (1 << c) | (1 << d)
                    col_map[m] = len(pt_mask)
                    pt_mask.append(m); pt_deg.append(4); n4 += 1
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
    n2 = 0
    col_of_2 = np.full(N_s * N_s, -1, dtype=np.int32)
    for a in range(N_s):
        for b in range(a + 1, N_s):
            m = (1 << a) | (1 << b)
            cid = len(pt_mask)
            col_map[m] = cid
            col_of_2[a * N_s + b] = cid
            pt_mask.append(m); pt_deg.append(2); n2 += 1
    n1 = 0
    col_of_1 = np.full(N_s, -1, dtype=np.int32)
    for a in range(N_s):
        m = 1 << a
        cid = len(pt_mask)
        col_map[m] = cid
        col_of_1[a] = cid
        pt_mask.append(m); pt_deg.append(1); n1 += 1

    col_of_0 = np.array([len(pt_mask)], dtype=np.int32)
    col_map[0] = len(pt_mask)
    pt_mask.append(0); pt_deg.append(0)

    N_col = len(pt_mask)
    n_cw = (N_col + 63) // 64
    pt_mask_np = np.array(pt_mask, dtype=np.uint64)
    pt_deg_np = np.array(pt_deg, dtype=np.int32)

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


def gf2_inv(M):
    n = M.shape[0]
    A = np.hstack([M.copy() & 1, np.eye(n, dtype=np.uint8)])
    for col in range(n):
        p = next((r for r in range(col, n) if A[r, col]), None)
        assert p is not None, "Singular GF(2) matrix"
        A[[col, p]] = A[[p, col]]
        for r in range(n):
            if r != col and A[r, col]:
                A[r] ^= A[col]
    return A[:, n:]


def build_exact_e_forms(env):
    cb111 = env["cb111"]
    a14_forms = env["a14_forms"]
    lmask = spois.A14_LMASK
    sel_forms, sel_vecs, pivs = [], [], {}
    for fm in a14_forms:
        vec = sum((((fm & lmask[j]).bit_count() & 1) << j) for j in range(7))
        v = vec
        while v:
            b = v.bit_length() - 1
            if b in pivs:
                v ^= pivs[b]
            else:
                pivs[b] = v
                sel_forms.append(fm)
                sel_vecs.append(vec)
                break
        if len(sel_forms) == 7:
            break
    assert len(sel_forms) == 7
    M = np.array([[(sel_vecs[r] >> j) & 1 for j in range(7)] for r in range(7)], dtype=np.uint8)
    Minv = gf2_inv(M)
    L_masks = [sum((((v & fm).bit_count() & 1) << i) for i, v in enumerate(cb111)) for fm in sel_forms]
    e_masks = []
    for j in range(7):
        mj = 0
        for r in range(7):
            if Minv[j, r]:
                mj ^= L_masks[r]
        e_masks.append(mj)
    return e_masks


def build_random_indep_slice(sr_state, N_s, rng):
    lin_pivs = sr_state["_lin_pivs"]
    f_act = sorted(i for i in range(111) if i not in lin_pivs)
    free_const = sum((1 << v) for v in f_act if rng.getrandbits(1))
    x_const = b000_q33.lift_free_vec(free_const, lin_pivs, True)
    pivs = {}
    dir_x = []
    while len(dir_x) < N_s:
        fv = sum((1 << v) for v in f_act if rng.getrandbits(1))
        t = fv
        while t:
            b = t.bit_length() - 1
            if b in pivs:
                t ^= pivs[b]
            else:
                pivs[b] = t
                dir_x.append(b000_q33.lift_free_vec(fv, lin_pivs, False))
                break
    return x_const, dir_x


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


def eval_s9_row_at_x(buf, rid, x111, tbl):
    n_cw = tbl["n_col_words"]
    col_deg = tbl["col_deg"]
    col_v0 = tbl["col_v0"]
    col_v1 = tbl["col_v1"]
    col_v2 = tbl["col_v2"]
    base = rid * n_cw
    res = 0
    for w in range(n_cw):
        bits = int(buf[base + w])
        while bits:
            lb = bits & -bits
            c = (w << 6) + (lb.bit_length() - 1)
            bits ^= lb
            d = int(col_deg[c])
            if d == 0:
                res ^= 1
            elif d == 1:
                if (x111 >> int(col_v0[c])) & 1:
                    res ^= 1
            elif d == 2:
                if ((x111 >> int(col_v0[c])) & 1) and ((x111 >> int(col_v1[c])) & 1):
                    res ^= 1
            else:
                if ((x111 >> int(col_v0[c])) & 1) and ((x111 >> int(col_v1[c])) & 1) and ((x111 >> int(col_v2[c])) & 1):
                    res ^= 1
    return res


def s9_row_to_monomial_tuples(buf, rid, tbl):
    """Extract sorted list of variable-index tuples for an s9 row."""
    n_cw = tbl["n_col_words"]
    col_deg = tbl["col_deg"]
    col_v0 = tbl["col_v0"]
    col_v1 = tbl["col_v1"]
    col_v2 = tbl["col_v2"]
    base = rid * n_cw
    out = []
    for w in range(n_cw):
        bits = int(buf[base + w])
        while bits:
            lb = bits & -bits
            c = (w << 6) + (lb.bit_length() - 1)
            bits ^= lb
            d = int(col_deg[c])
            if d == 0:
                out.append(())
            elif d == 1:
                out.append((int(col_v0[c]),))
            elif d == 2:
                out.append(tuple(sorted((int(col_v0[c]), int(col_v1[c])))))
            else:
                out.append(tuple(sorted((int(col_v0[c]), int(col_v1[c]), int(col_v2[c])))))
    return sorted(out)


def restrict_compact_poly_to_anf(formas_masks, poly_terms, extra_const, x_const, dir_x, deg4_tbl, lib_xl4):
    N_s = deg4_tbl["N_s"]
    N_col = deg4_tbl["N_col"]
    n_cw = deg4_tbl["n_cw"]
    k_y = len(formas_masks)
    y_const = np.array([((x_const & fm).bit_count() & 1) for fm in formas_masks], dtype=np.uint8)
    y_u_mask = np.array(
        [sum((1 << i) for i in range(N_s) if ((dir_x[i] & fm).bit_count() & 1)) for fm in formas_masks],
        dtype=np.uint64,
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
        ptr_u64(deg4_tbl["pt_mask"]), ptr_i32(deg4_tbl["pt_deg"]),
        ptr_i32(deg4_tbl["col_of_0"]), ptr_i32(deg4_tbl["col_of_1"]),
        ptr_i32(deg4_tbl["col_of_2"]), ptr_i32(deg4_tbl["col_of_3"]),
        k_y, ptr_u64(y_u_mask), ptr_u8(y_const),
        n_terms, ptr_i32(t_deg), ptr_i32(t_v0), ptr_i32(t_v1), ptr_i32(t_v2), ptr_i32(t_v3),
        ctypes.c_uint8(extra_const & 1), ptr_u64(row),
    )
    return row


def eval_compact_y_poly_scalar(formas_masks, poly_terms, extra_const, x111):
    y = [((x111 & fm).bit_count() & 1) for fm in formas_masks]
    res = extra_const & 1
    for mono in poly_terms:
        v = 1
        for j in mono:
            if not y[j]:
                v = 0
                break
        res ^= v
    return res


def restrict_linear_to_anf(lin_vars, lin_const, x_const, dir_x, deg4_tbl):
    """Exact restriction of linear form lin_const ^ XOR_{v in lin_vars} x_v to u in F_2^{N_s}."""
    N_s = deg4_tbl["N_s"]
    n_cw = deg4_tbl["n_cw"]
    lmask = sum(1 << v for v in lin_vars)
    row = np.zeros(n_cw, dtype=np.uint64)
    c0 = (lin_const & 1) ^ ((x_const & lmask).bit_count() & 1)
    if c0:
        col = int(deg4_tbl["col_of_0"][0])
        row[col >> 6] |= np.uint64(1 << (col & 63))
    for i in range(N_s):
        if ((dir_x[i] & lmask).bit_count() & 1):
            col = int(deg4_tbl["col_of_1"][i])
            row[col >> 6] |= np.uint64(1 << (col & 63))
    return row


def restrict_s9_to_slice(sr_st, tbl_sp, x_const, dir_x, deg4_tbl, lib_xl4):
    N_s = deg4_tbl["N_s"]
    N_col, n_cw = deg4_tbl["N_col"], deg4_tbl["n_cw"]
    n_q = len(sr_st["_quad_ids"])
    n_c = len(sr_st["_cub_ids"])
    all_ids = np.array(list(sr_st["_quad_ids"]) + list(sr_st["_cub_ids"]), dtype=np.int32)
    x_c_bit = np.array([(x_const >> v) & 1 for v in range(111)], dtype=np.uint8)
    x_u_msk = np.array([sum((1 << i) for i in range(N_s) if (dir_x[i] >> v) & 1) for v in range(111)], dtype=np.uint64)
    qc_mat = np.zeros((max(1, len(all_ids)), n_cw), dtype=np.uint64)
    if len(all_ids) > 0:
        lib_xl4.restrict_s9_rows_deg3_c(
            N_s, N_col, n_cw, deg4_tbl["counts"][0],
            ptr_u64(deg4_tbl["pt_mask"]), ptr_i32(deg4_tbl["pt_deg"]),
            ptr_i32(deg4_tbl["col_of_0"]), ptr_i32(deg4_tbl["col_of_1"]), ptr_i32(deg4_tbl["col_of_2"]),
            tbl_sp["n"], tbl_sp["n_cols"], tbl_sp["n_col_words"],
            tbl_sp["col_deg"], tbl_sp["col_v0"], tbl_sp["col_v1"], tbl_sp["col_v2"],
            ptr_u64(x_u_msk), ptr_u8(x_c_bit),
            len(all_ids), ptr_i32(all_ids), sr_st["_buf"], ptr_u64(qc_mat),
        )
    return [qc_mat[i] for i in range(n_q)], [qc_mat[n_q + i] for i in range(n_c)], qc_mat, all_ids


def run_mobius_zt_audit_ns36(sr_root, tbl_sp, e_masks, L_vars, L_const, deg4_36, lib_xl4, seed=36999):
    """
    Direct Mobius ZT self-audit at N_s = 36:
    Verifies restrict_s9_rows_deg3_c, eval_compact_poly_anf_deg4 (including a genuine
    deg-4 polynomial!), and mul_anf_row_by_var on 16 random 36-bit points explicitly
    exercising bits 32, 33, 34, 35.
    """
    t0 = time.perf_counter()
    N_s = 36
    rng = random.Random(seed)
    x_const, dir_x = build_random_indep_slice(sr_root, N_s, rng)
    q_rows, c_rows, qc_mat, all_ids = restrict_s9_to_slice(sr_root, tbl_sp, x_const, dir_x, deg4_36, lib_xl4)

    # Construct 16 36-bit test points explicitly covering bits 32..35!
    high_patterns = [
        (1 << 32), (1 << 33), (1 << 34), (1 << 35),
        (1 << 32) | (1 << 33), (1 << 34) | (1 << 35),
        (1 << 32) | (1 << 34) | (1 << 35), (1 << 32) | (1 << 33) | (1 << 34) | (1 << 35),
    ]
    test_us = []
    for hp in high_patterns:
        test_us.append(hp | rng.getrandbits(32))
    while len(test_us) < 16:
        u = rng.getrandbits(36)
        if (u >> 32) == 0:
            u |= (1 << rng.choice([32, 33, 34, 35]))
        test_us.append(u)

    high_bit_counts = {b: sum(1 for u in test_us if (u >> b) & 1) for b in (32, 33, 34, 35)}
    assert all(c >= 4 for c in high_bit_counts.values()), f"High bits under-covered: {high_bit_counts}"

    test_xs = []
    for u in test_us:
        x = x_const
        for i in range(N_s):
            if (u >> i) & 1:
                x ^= dir_x[i]
        test_xs.append(x)

    # 1. Check ALL n_q + n_c restricted rows against direct s9_buf evaluation (C + Python cross-check)!
    mask64 = (1 << 64) - 1
    x_lo = np.array([x & mask64 for x in test_xs], dtype=np.uint64)
    x_hi = np.array([x >> 64 for x in test_xs], dtype=np.uint64)
    s9_vals = np.zeros((len(test_xs), len(all_ids)), dtype=np.uint8)
    lib_xl4.eval_s9_rows_at_pts_c(
        len(test_xs), ptr_u64(x_lo), ptr_u64(x_hi),
        tbl_sp["n_cols"], tbl_sp["n_col_words"],
        tbl_sp["col_deg"], tbl_sp["col_v0"], tbl_sp["col_v1"], tbl_sp["col_v2"],
        len(all_ids), ptr_i32(all_ids), sr_root["_buf"], ptr_u8(s9_vals),
    )
    # Independent pure-Python cross-check of eval_s9_rows_at_pts_c on 4 rows x 16 pts
    for ri in (0, 1, 2, len(all_ids) - 1):
        rid = int(all_ids[ri])
        for pi_pt, x in enumerate(test_xs):
            assert int(s9_vals[pi_pt, ri]) == eval_s9_row_at_x(sr_root["_buf"], rid, x, tbl_sp)

    s9_mismatches = 0
    s9_checks = 0
    for ri in range(len(all_ids)):
        row = qc_mat[ri]
        for pi_pt, u in enumerate(test_us):
            v_anf = eval_anf_row_at_u(row, u, deg4_36)
            v_s9 = int(s9_vals[pi_pt, ri])
            if v_anf != v_s9:
                s9_mismatches += 1
            s9_checks += 1
    assert s9_mismatches == 0, f"ZT FAIL: restrict_s9_rows_deg3_c at N_s=36 had {s9_mismatches}/{s9_checks} mismatches!"

    # 2. Check eval_compact_poly_anf_deg4 at N_s=36 on chi(e) (deg 2) AND a genuine deg-4 polynomial!
    deg4_test_poly = [[0, 1, 2, 3], [1, 2, 4, 6], [0, 3, 5], [2, 6], [4]]
    chi_poly = [[0, 2], [1, 3], [4, 6], [3]]
    compact_mismatches = 0
    compact_checks = 0
    for poly_terms, ec in ((chi_poly, 0), (deg4_test_poly, 1)):
        anf_r = restrict_compact_poly_to_anf(e_masks, poly_terms, ec, x_const, dir_x, deg4_36, lib_xl4)
        for u, x in zip(test_us, test_xs):
            v_anf = eval_anf_row_at_u(anf_r, u, deg4_36)
            v_dir = eval_compact_y_poly_scalar(e_masks, poly_terms, ec, x)
            if v_anf != v_dir:
                compact_mismatches += 1
            compact_checks += 1
    assert compact_mismatches == 0, f"ZT FAIL: eval_compact_poly_anf_deg4 at N_s=36 had {compact_mismatches}/{compact_checks} mismatches!"

    # 3. Check mul_anf_row_by_var for v in [0, 17, 31, 32, 33, 34, 35] on q0, q1, c0, c1!
    mul_mismatches = 0
    mul_checks = 0
    mul_col = deg4_36["mul_col"]
    N_col, n_cw = deg4_36["N_col"], deg4_36["n_cw"]
    sample_rows = [q_rows[0], q_rows[1], c_rows[0], c_rows[1]]
    for sr in sample_rows:
        for v in (0, 17, 31, 32, 33, 34, 35):
            dst = np.zeros(n_cw, dtype=np.uint64)
            lib_xl4.mul_anf_row_by_var(N_col, n_cw, ptr_u64(sr), ptr_i32(mul_col[v]), ptr_u64(dst))
            for u in test_us:
                lhs = eval_anf_row_at_u(dst, u, deg4_36)
                rhs = ((u >> v) & 1) & eval_anf_row_at_u(sr, u, deg4_36)
                if lhs != rhs:
                    mul_mismatches += 1
                mul_checks += 1
    assert mul_mismatches == 0, f"ZT FAIL: mul_anf_row_by_var at N_s=36 had {mul_mismatches}/{mul_checks} mismatches!"

    # 4. Check L_b011 linear restriction on all 16 36-bit points!
    L_row = restrict_linear_to_anf(L_vars, L_const, x_const, dir_x, deg4_36)
    L_mask = sum(1 << v for v in L_vars)
    lin_mismatches = 0
    for u, x in zip(test_us, test_xs):
        v_anf = eval_anf_row_at_u(L_row, u, deg4_36)
        v_dir = (L_const & 1) ^ ((x & L_mask).bit_count() & 1)
        if v_anf != v_dir:
            lin_mismatches += 1
    assert lin_mismatches == 0

    dt = round(time.perf_counter() - t0, 2)
    audit = {
        "N_s": 36,
        "n_points": len(test_us),
        "high_bit_counts_32_35": high_bit_counts,
        "s9_rows_audited": int(len(all_ids)),
        "s9_eval_checks": s9_checks,
        "s9_mismatches": s9_mismatches,
        "compact_deg4_checks": compact_checks,
        "compact_deg4_mismatches": compact_mismatches,
        "mul_var_checks": mul_checks,
        "mul_var_mismatches": mul_mismatches,
        "lin_checks": len(test_us),
        "lin_mismatches": lin_mismatches,
        "PASS": True,
        "time_s": dt,
    }
    print(
        f"  [ZT MOBIUS N_s=36 SELF-AUDIT] PASS! s9={s9_mismatches}/{s9_checks}, "
        f"compact_deg4={compact_mismatches}/{compact_checks}, mul={mul_mismatches}/{mul_checks}, "
        f"high_bits={high_bit_counts} [{dt}s]",
        flush=True,
    )
    return audit


# Global read-only worker context (populated before ProcessPoolExecutor fork on Linux!)
_W_CTX = {}


def _worker_run_xl4_job(job):
    """Run one exact 64-bit XL4_base job inside a forked worker process."""
    target_name, N_s, seed, check_polys = job
    t0 = time.perf_counter()
    os.environ["OMP_NUM_THREADS"] = str(_W_CTX["omp_per_worker"])
    lib_xl4 = load_xl4_64_kernel(_W_CTX["so_path"])
    sr_st = _W_CTX["states"][target_name]
    tbl_sp = _W_CTX["tbl_sp"]
    deg4_tbl = _W_CTX["deg4_tables"][N_s]
    N_col, n_cw = deg4_tbl["N_col"], deg4_tbl["n_cw"]
    pt_deg, mul_col = deg4_tbl["pt_deg"], deg4_tbl["mul_col"]

    rng = random.Random(seed)
    x_const, dir_x = build_random_indep_slice(sr_st, N_s, rng)
    q_rows, c_rows, _, _ = restrict_s9_to_slice(sr_st, tbl_sp, x_const, dir_x, deg4_tbl, lib_xl4)

    pb = np.zeros((N_col, n_cw), dtype=np.uint64)
    pi = np.full(N_col, -1, dtype=np.int32)
    npv = ctypes.c_int(0)

    def ins(rlist):
        if not rlist:
            return 0
        mat = np.ascontiguousarray(np.vstack(rlist), dtype=np.uint64)
        nc = np.zeros(len(rlist), dtype=np.int32)
        return lib_xl4.echelon_insert_batch(
            len(rlist), N_col, n_cw,
            ptr_u64(mat), ptr_u64(pb), ptr_i32(pi), ctypes.byref(npv), ptr_i32(nc)
        )

    def mulr(sr, vi):
        dst = np.zeros(n_cw, dtype=np.uint64)
        lib_xl4.mul_anf_row_by_var(N_col, n_cw, ptr_u64(sr), ptr_i32(mul_col[vi]), ptr_u64(dst))
        return dst

    # Stage A: XL3 (q, u*q, c)
    ins(q_rows)
    uq = [mulr(qr, i) for qr in q_rows for i in range(N_s)]
    ins(uq)
    ins(c_rows)
    rk_xl3 = int(npv.value)
    unsat_xl3 = bool(pi[N_col - 1] >= 0)

    # Stage B: Q-XL4 (+ u_i * u_j * q)
    for i in range(N_s):
        ins([mulr(uq[qi * N_s + i], j) for qi in range(len(q_rows)) for j in range(i + 1, N_s)])
    rk_q4 = int(npv.value)
    unsat_q4 = bool(pi[N_col - 1] >= 0)

    # Stage C: FULL XL4_base (+ u_i * c)
    for i in range(N_s):
        ins([mulr(cr, i) for cr in c_rows])
    rk_xl4 = int(npv.value)
    unsat_xl4 = bool(pi[N_col - 1] >= 0)

    bdeg = {4: 0, 3: 0, 2: 0, 1: 0, 0: 0}
    for col in range(N_col):
        if pi[col] >= 0:
            bdeg[int(pt_deg[col])] += 1

    poly_checks = {}
    if check_polys:
        L_vars = _W_CTX["L_vars"]
        L_const = _W_CTX["L_const"]
        e_masks = _W_CTX["e_masks"]
        chi_poly = [[0, 2], [1, 3], [4, 6], [3]]

        check_rows = {
            "L_b011": restrict_linear_to_anf(L_vars, L_const, x_const, dir_x, deg4_tbl),
            "L_b011_plus_1": restrict_linear_to_anf(L_vars, L_const ^ 1, x_const, dir_x, deg4_tbl),
            "chi_e": restrict_compact_poly_to_anf(e_masks, chi_poly, 0, x_const, dir_x, deg4_tbl, lib_xl4),
            "chi_e_plus_1": restrict_compact_poly_to_anf(e_masks, chi_poly, 1, x_const, dir_x, deg4_tbl, lib_xl4),
        }
        for pname, r_u64 in check_rows.items():
            rem_col = lib_xl4.reduce_row_with_prov(
                N_col, n_cw, 0,
                ptr_u64(r_u64), ptr_u64(pb), ctypes.POINTER(ctypes.c_uint64)(), ptr_i32(pi),
                ctypes.POINTER(ctypes.c_uint64)(),
            )
            poly_checks[pname] = {
                "in_xl4_base": bool(rem_col < 0),
                "rem_deg": None if rem_col < 0 else int(pt_deg[rem_col]),
            }

    n_rows_in = (
        len(q_rows) * (1 + N_s + (N_s * (N_s - 1)) // 2)
        + len(c_rows) * (1 + N_s)
    )
    dt = round(time.perf_counter() - t0, 2)
    return {
        "target": target_name,
        "N_s": N_s,
        "seed": seed,
        "N_col": N_col,
        "in_q": len(q_rows),
        "in_c": len(c_rows),
        "n_rows_in": n_rows_in,
        "nullspace_dim": n_rows_in - rk_xl4,
        "rk_xl3": rk_xl3,
        "unsat_xl3": unsat_xl3,
        "rk_q4": rk_q4,
        "unsat_q4": unsat_q4,
        "rk_xl4": rk_xl4,
        "unsat_xl4": unsat_xl4,
        "by_deg": bdeg,
        "poly_checks": poly_checks,
        "time_s": dt,
    }


# =============================================================================
# DELIVERABLE 2: PROVENANCE TRACKING & GLOBAL 111-VAR LIFTING
# =============================================================================

def build_mode_rows_and_meta(q_rows, c_rows, deg4_tbl, lib_xl4, mode: str):
    """
    Build all XL4 rows for a given subsystem mode, returning:
      rows_list: list of np.uint64(n_cw)
      meta: list of tuples describing each row:
        ('q', qi, (),)               -> q_{qi}
        ('q', qi, (a,))              -> u_a * q_{qi}
        ('q', qi, (a, b))            -> u_a * u_b * q_{qi}  (a < b)
        ('c', cj, (),)               -> c_{cj}
        ('c', cj, (a,))              -> u_a * c_{cj}
    Modes:
      'c_only'    : c, u*c
      'q0_deg1_c' : q0, u*q0, c, u*c
      'q_deg1_c'  : q0, q1, u*q0, u*q1, c, u*c
      'q0_deg2_c' : q0, u*q0, u*u*q0, c, u*c
      'q1_deg2_c' : q1, u*q1, u*u*q1, c, u*c
      'full'      : q0, q1, u*q, u*u*q, c, u*c
    """
    N_s = deg4_tbl["N_s"]
    N_col, n_cw = deg4_tbl["N_col"], deg4_tbl["n_cw"]
    mul_col = deg4_tbl["mul_col"]

    def mulr(sr, vi):
        dst = np.zeros(n_cw, dtype=np.uint64)
        lib_xl4.mul_anf_row_by_var(N_col, n_cw, ptr_u64(sr), ptr_i32(mul_col[vi]), ptr_u64(dst))
        return dst

    if mode == "c_only":
        q_idxs, q_max_deg = [], -1
    elif mode == "q0_deg1_c":
        q_idxs, q_max_deg = [0], 1
    elif mode == "q_deg1_c":
        q_idxs, q_max_deg = list(range(len(q_rows))), 1
    elif mode == "q0_deg2_c":
        q_idxs, q_max_deg = [0], 2
    elif mode == "q1_deg2_c":
        q_idxs, q_max_deg = [1], 2
    elif mode == "full":
        q_idxs, q_max_deg = list(range(len(q_rows))), 2
    else:
        raise ValueError(f"Unknown mode: {mode}")

    rows_list = []
    meta = []

    # Order: c, q, u*q, u*u*q, u*c (constants first -> cleanest provenance!)
    for cj, cr in enumerate(c_rows):
        rows_list.append(cr)
        meta.append(("c", cj, ()))

    uq_cache = {}
    for qi in q_idxs:
        rows_list.append(q_rows[qi])
        meta.append(("q", qi, ()))
    if q_max_deg >= 1:
        for qi in q_idxs:
            for a in range(N_s):
                r = mulr(q_rows[qi], a)
                uq_cache[(qi, a)] = r
                rows_list.append(r)
                meta.append(("q", qi, (a,)))
    if q_max_deg >= 2:
        for qi in q_idxs:
            for a in range(N_s):
                uqr = uq_cache[(qi, a)]
                for b in range(a + 1, N_s):
                    rows_list.append(mulr(uqr, b))
                    meta.append(("q", qi, (a, b)))

    for a in range(N_s):
        for cj, cr in enumerate(c_rows):
            rows_list.append(mulr(cr, a))
            meta.append(("c", cj, (a,)))

    return rows_list, meta


def run_prov_on_slice(sr_root, tbl_sp, x_const, dir_x, L_vars, L_const, deg4_tbl, lib_xl4, mode: str, max_syz: int = 256):
    """Run exact provenance-tracking echelonization on one slice."""
    t0 = time.perf_counter()
    N_col, n_cw = deg4_tbl["N_col"], deg4_tbl["n_cw"]
    pt_deg = deg4_tbl["pt_deg"]

    q_rows, c_rows, _, _ = restrict_s9_to_slice(sr_root, tbl_sp, x_const, dir_x, deg4_tbl, lib_xl4)
    rows_list, meta = build_mode_rows_and_meta(q_rows, c_rows, deg4_tbl, lib_xl4, mode)
    M = len(rows_list)
    n_pw = (M + 63) // 64

    mat = np.ascontiguousarray(np.vstack(rows_list), dtype=np.uint64)
    piv_buf = np.zeros((min(M, N_col), n_cw), dtype=np.uint64)
    piv_prov = np.zeros((min(M, N_col), n_pw), dtype=np.uint64)
    piv_row_idx = np.full(N_col, -1, dtype=np.int32)
    n_pivs = ctypes.c_int(0)
    syz_buf = np.zeros((max_syz, n_pw), dtype=np.uint64)
    n_syz = ctypes.c_int(0)
    new_cols = np.zeros(M, dtype=np.int32)

    lib_xl4.echelon_insert_batch_with_prov(
        M, N_col, n_cw, n_pw, 0,
        ptr_u64(mat), ptr_u64(piv_buf), ptr_u64(piv_prov),
        ptr_i32(piv_row_idx), ctypes.byref(n_pivs),
        ptr_u64(syz_buf), ctypes.byref(n_syz), max_syz, ptr_i32(new_cols),
    )

    L_row = restrict_linear_to_anf(L_vars, L_const, x_const, dir_x, deg4_tbl)
    L_prov = np.zeros(n_pw, dtype=np.uint64)
    rem_col = lib_xl4.reduce_row_with_prov(
        N_col, n_cw, n_pw,
        ptr_u64(L_row), ptr_u64(piv_buf), ptr_u64(piv_prov), ptr_i32(piv_row_idx),
        ptr_u64(L_prov),
    )
    in_span = bool(rem_col < 0)

    # Bit-for-bit ZT verification on the slice!
    if in_span:
        chk = np.zeros(n_cw, dtype=np.uint64)
        for r in range(M):
            if (int(L_prov[r >> 6]) >> (r & 63)) & 1:
                chk ^= mat[r]
        assert np.array_equal(chk, L_row), "CRITICAL: L_prov XOR mismatch on slice!"

    n_syz_val = int(n_syz.value)
    assert n_syz_val <= max_syz, f"Too many syzygies: {n_syz_val} > {max_syz}"
    syz_mat = syz_buf[:n_syz_val].copy()
    for si in range(n_syz_val):
        chk = np.zeros(n_cw, dtype=np.uint64)
        for r in range(M):
            if (int(syz_mat[si, r >> 6]) >> (r & 63)) & 1:
                chk ^= mat[r]
        assert not np.any(chk), f"CRITICAL: Syzygy {si} did not sum to 0!"

    bdeg = {4: 0, 3: 0, 2: 0, 1: 0, 0: 0}
    for col in range(N_col):
        if piv_row_idx[col] >= 0:
            bdeg[int(pt_deg[col])] += 1

    return {
        "mode": mode,
        "M": M,
        "n_pw": n_pw,
        "rk": int(n_pivs.value),
        "n_syz": n_syz_val,
        "in_span": in_span,
        "rem_deg": None if in_span else int(pt_deg[rem_col]),
        "by_deg": bdeg,
        "L_prov": L_prov,
        "syz_mat": syz_mat,
        "meta": meta,
        "time_s": round(time.perf_counter() - t0, 2),
    }


def summarize_prov_vec(prov_u64, meta):
    active = [r for r in range(len(meta)) if (int(prov_u64[r >> 6]) >> (r & 63)) & 1]
    q_terms = {}
    c_terms = {}
    for r in active:
        kind, idx, vars_t = meta[r]
        if kind == "q":
            q_terms.setdefault(idx, []).append(vars_t)
        else:
            c_terms.setdefault(idx, []).append(vars_t)
    q_summary = {
        str(k): {
            "n_terms": len(v),
            "max_deg": max((len(t) for t in v), default=-1),
            "by_deg": {d: sum(1 for t in v if len(t) == d) for d in (0, 1, 2)},
        }
        for k, v in sorted(q_terms.items())
    }
    c_deg0_only = sum(1 for v in c_terms.values() if max(len(t) for t in v) == 0)
    c_has_deg1 = sum(1 for v in c_terms.values() if max(len(t) for t in v) >= 1)
    return {
        "total_active_rows": len(active),
        "n_quads_used": len(q_terms),
        "quad_details": q_summary,
        "n_cubics_used": len(c_terms),
        "cubics_deg0_only": c_deg0_only,
        "cubics_with_deg1": c_has_deg1,
        "total_cubic_row_terms": sum(len(v) for v in c_terms.values()),
    }


def select_anchor_provenance(syz_mat, meta, max_kW=10):
    """
    Given syz_mat (n_syz x n_pw) on a generic slice, find the MINIMUM number of
    anchor directions k_W (using u_0..u_{k_W-1}) such that the syzygy matrix
    already has FULL RANK n_syz on provenance columns supported strictly inside
    {0, ..., k_W-1}. Returns (k_W, anc_meta_tags).
    """
    n_syz = syz_mat.shape[0]
    if n_syz == 0:
        return 0, []

    M = len(meta)
    for k_W in range(0, max_kW + 1):
        # Collect candidate columns supported strictly in range(k_W), sorted by degree (0 -> 1 -> 2)
        cands = [r for r in range(M) if all(v < k_W for v in meta[r][2])]
        cands.sort(key=lambda r: (len(meta[r][2]), meta[r][0], meta[r][1], meta[r][2]))

        # Select linearly independent columns of syz_mat among cands!
        # Each column r gives an n_syz-bit vector.
        pivs = {}
        chosen = []
        for r in cands:
            w, b = r >> 6, r & 63
            col_vec = 0
            for si in range(n_syz):
                if (int(syz_mat[si, w]) >> b) & 1:
                    col_vec |= (1 << si)
            v = col_vec
            while v:
                bit = v.bit_length() - 1
                if bit in pivs:
                    v ^= pivs[bit]
                else:
                    pivs[bit] = v
                    chosen.append(r)
                    break
            if len(chosen) == n_syz:
                return k_W, [meta[r] for r in chosen]
    raise RuntimeError(f"Could not achieve full syzygy rank {n_syz} with k_W <= {max_kW}!")


def canonicalize_prov_mod_syz(L_prov, syz_mat, meta, anc_tags):
    """
    Add the unique linear combination of rows of syz_mat to L_prov so that
    L_prov[r] == 0 for every r whose meta[r] is in anc_tags!
    """
    n_syz = syz_mat.shape[0]
    if n_syz == 0:
        return L_prov.copy()
    meta_to_idx = {m: idx for idx, m in enumerate(meta)}
    anc_idxs = [meta_to_idx[t] for t in anc_tags]
    assert len(anc_idxs) == n_syz

    # Build n_syz x n_syz matrix A where A[si, j] = syz_mat[si, anc_idxs[j]]
    A = np.zeros((n_syz, n_syz), dtype=np.uint8)
    for si in range(n_syz):
        for j, r in enumerate(anc_idxs):
            A[si, j] = (int(syz_mat[si, r >> 6]) >> (r & 63)) & 1
    Ainv = gf2_inv(A)

    rhs = np.array([(int(L_prov[r >> 6]) >> (r & 63)) & 1 for r in anc_idxs], dtype=np.uint8)
    # Want coeffs c (row vector) such that c @ A = rhs => c = rhs @ Ainv
    coeffs = (rhs @ Ainv) & 1

    out = L_prov.copy()
    for si in range(n_syz):
        if coeffs[si]:
            out ^= syz_mat[si]

    # Verify all anchor entries are now 0!
    for r in anc_idxs:
        assert ((int(out[r >> 6]) >> (r & 63)) & 1) == 0
    return out


def _worker_run_block_prov(args):
    """Worker for parallel Anchor-Provenance W + C block extraction."""
    block_id, coord_vars, pad_seed = args
    os.environ["OMP_NUM_THREADS"] = str(_W_CTX["omp_per_worker"])
    lib_xl4 = load_xl4_64_kernel(_W_CTX["so_path"])
    sr_root = _W_CTX["states"]["B0_11_root"]
    tbl_sp = _W_CTX["tbl_sp"]
    x_0 = _W_CTX["lift_x0"]
    W_dirs = _W_CTX["lift_W_dirs"]
    k_W = len(W_dirs)
    mode = _W_CTX["lift_mode"]
    n_syz_ref = _W_CTX["lift_n_syz_ref"]
    anc_tags = _W_CTX["lift_anc_tags"]
    L_vars = _W_CTX["L_vars"]
    L_const = _W_CTX["L_const"]
    lin_pivs = sr_root["_lin_pivs"]
    f_act = _W_CTX["f_act"]

    c_dirs = [b000_q33.lift_free_vec(1 << v, lin_pivs, False) for v in coord_vars]

    # Try base N_s first; if accidental coordinate degeneracy increases n_syz, add random padding dirs!
    rng = random.Random(pad_seed)
    for extra_pad in (0, 2, 4):
        pad_dirs = []
        if extra_pad > 0:
            # Build linearly independent random padding directions
            basis_vecs = list(W_dirs) + list(c_dirs)
            pivs = {}
            for bv in basis_vecs:
                t = bv
                while t:
                    b = t.bit_length() - 1
                    if b in pivs:
                        t ^= pivs[b]
                    else:
                        pivs[b] = t
                        break
            while len(pad_dirs) < extra_pad:
                fv = sum((1 << v) for v in f_act if rng.getrandbits(1))
                cand = b000_q33.lift_free_vec(fv, lin_pivs, False)
                t = cand
                while t:
                    b = t.bit_length() - 1
                    if b in pivs:
                        t ^= pivs[b]
                    else:
                        pivs[b] = t
                        pad_dirs.append(cand)
                        break

        dir_x = list(W_dirs) + list(c_dirs) + pad_dirs
        N_s = len(dir_x)
        if N_s in _W_CTX["deg4_tables"]:
            deg4_tbl = _W_CTX["deg4_tables"][N_s]
        else:
            deg4_tbl = build_deg4_col_tables(N_s)

        res = run_prov_on_slice(sr_root, tbl_sp, x_0, dir_x, L_vars, L_const, deg4_tbl, lib_xl4, mode)
        if not res["in_span"] or res["n_syz"] != n_syz_ref:
            continue

        # Canonicalize modulo syz_mat using anc_tags!
        try:
            canon = canonicalize_prov_mod_syz(res["L_prov"], res["syz_mat"], res["meta"], anc_tags)
        except AssertionError:
            continue

        # Extract pure-C (and constant) coefficients!
        # u_a for a in [k_W .. k_W + len(coord_vars) - 1] corresponds to y_{coord_vars[a - k_W]}!
        n_c_vars = len(coord_vars)
        c_end = k_W + n_c_vars
        extracted = []
        for r, (kind, idx, vars_t) in enumerate(res["meta"]):
            if all(k_W <= u < c_end for u in vars_t):
                bit = (int(canon[r >> 6]) >> (r & 63)) & 1
                g_vars = tuple(sorted(coord_vars[u - k_W] for u in vars_t))
                extracted.append((kind, idx, g_vars, bit))
        return {
            "block_id": block_id,
            "ok": True,
            "N_s": N_s,
            "extra_pad": extra_pad,
            "n_syz": res["n_syz"],
            "time_s": res["time_s"],
            "extracted": extracted,
        }

    return {"block_id": block_id, "ok": False}


def shift_poly_from_y_to_x(mon_set, x_0):
    """
    Convert polynomial P_y(y) (where y = x ^ x_0) back to P_x(x) = P_y(x ^ x_0)
    for degree <= 2 polynomials over F_2!
    mon_set: set of sorted variable tuples (), (v,), (u, v).
    """
    out = set()
    def toggle(m):
        if m in out:
            out.remove(m)
        else:
            out.add(m)

    for mon in mon_set:
        if len(mon) == 0:
            toggle(())
        elif len(mon) == 1:
            v = mon[0]
            toggle((v,))
            if (x_0 >> v) & 1:
                toggle(())
        elif len(mon) == 2:
            u, v = mon
            xu = (x_0 >> u) & 1
            xv = (x_0 >> v) & 1
            # (x_u ^ xu) * (x_v ^ xv) = x_u x_v ^ xv*x_u ^ xu*x_v ^ xu*xv
            toggle((u, v))
            if xv:
                toggle((u,))
            if xu:
                toggle((v,))
            if xu and xv:
                toggle(())
        else:
            raise ValueError(f"Expected deg <= 2 multiplier, got {mon}")
    return out


def eval_mon_tuples_at_x(mon_tuples, x111):
    res = 0
    for mon in mon_tuples:
        ok = 1
        for v in mon:
            if not ((x111 >> v) & 1):
                ok = 0
                break
        res ^= ok
    return res


def decode_colex_111(idx):
    """Inverse of colex_idx_111: map 0..6,217,036 back to sorted variable tuple."""
    if idx == 0:
        return ()
    if idx < 112:
        return (idx - 1,)
    if idx < 6217:
        r = idx - 112
        # Find largest b such that C(b,2) <= r
        b = 1
        while (b + 1) * b // 2 <= r:
            b += 1
        a = r - b * (b - 1) // 2
        return (a, b)
    if idx < 228032:
        r = idx - 6217
        c = 2
        while (c + 1) * c * (c - 1) // 6 <= r:
            c += 1
        r -= c * (c - 1) * (c - 2) // 6
        b = 1
        while (b + 1) * b // 2 <= r:
            b += 1
        a = r - b * (b - 1) // 2
        return (a, b, c)
    r = idx - 228032
    d = 3
    while (d + 1) * d * (d - 1) * (d - 2) // 24 <= r:
        d += 1
    r -= d * (d - 1) * (d - 2) * (d - 3) // 24
    c = 2
    while (c + 1) * c * (c - 1) // 6 <= r:
        c += 1
    r -= c * (c - 1) * (c - 2) // 6
    b = 1
    while (b + 1) * b // 2 <= r:
        b += 1
    a = r - b * (b - 1) // 2
    return (a, b, c, d)


def verify_global_certificate_symbolic_and_numeric(
    P_polys, L_polys, sr_root, tbl_sp, L_vars, L_const, lib_xl4, n_rand_pts=256
):
    """
    Double Zero-Trust verification of the global 111-variable identity:
      sum_{i} P_i(x) * q_i(x) ^ sum_{j} L_j(x) * c_j(x) == L_b011(x)
    1. Numerical check on n_rand_pts COMPLETELY UNCONSTRAINED random x in F_2^{110}
       (satisfying ONLY sr_root['_lin_pivs'], NOT q_i=0 or c_j=0!).
    2. 100% deterministic SYMBOLIC monomial-by-monomial check over ALL 6,217,037
       degree-<=4 monomials in F_2[x_0..x_{110}] / (x_v^2 - x_v)!
    """
    t0 = time.perf_counter()
    lin_pivs = sr_root["_lin_pivs"]
    f_act = sorted(i for i in range(111) if i not in lin_pivs)
    quad_ids = list(sr_root["_quad_ids"])
    cub_ids = list(sr_root["_cub_ids"])
    buf = sr_root["_buf"]

    # 1. Numerical check on 256 completely unconstrained random x in F_2^{110} (in fast C/OpenMP!)
    rng = random.Random(20261130)
    L_mask = sum(1 << v for v in L_vars)
    active_q = [(qi, mons) for qi, mons in sorted(P_polys.items()) if mons]
    active_c = [(cj, mons) for cj, mons in sorted(L_polys.items()) if mons]
    eval_rids = np.array(
        [int(quad_ids[qi]) for qi, _ in active_q] + [int(cub_ids[cj]) for cj, _ in active_c],
        dtype=np.int32,
    )
    xs = []
    x_lo = np.zeros(n_rand_pts, dtype=np.uint64)
    x_hi = np.zeros(n_rand_pts, dtype=np.uint64)
    mask64 = (1 << 64) - 1
    for p in range(n_rand_pts):
        fv = sum((1 << v) for v in f_act if rng.getrandbits(1))
        x = b000_q33.lift_free_vec(fv, lin_pivs, True)
        xs.append(x)
        x_lo[p] = x & mask64
        x_hi[p] = x >> 64

    n_er = len(eval_rids)
    eq_vals = np.zeros((n_rand_pts, n_er), dtype=np.uint8)
    lib_xl4.eval_s9_rows_at_pts_c(
        n_rand_pts, ptr_u64(x_lo), ptr_u64(x_hi),
        tbl_sp["n_cols"], tbl_sp["n_col_words"],
        tbl_sp["col_deg"], tbl_sp["col_v0"], tbl_sp["col_v1"], tbl_sp["col_v2"],
        n_er, ptr_i32(eval_rids), buf, ptr_u8(eq_vals),
    )

    num_mismatches = 0
    nonzero_q_hits = 0
    nonzero_c_hits = 0
    nq_act = len(active_q)
    for p, x in enumerate(xs):
        acc = 0
        for idx_q, (qi, p_mons) in enumerate(active_q):
            if eq_vals[p, idx_q]:
                nonzero_q_hits += 1
                acc ^= eval_mon_tuples_at_x(p_mons, x)
        for idx_c, (cj, l_mons) in enumerate(active_c):
            if eq_vals[p, nq_act + idx_c]:
                nonzero_c_hits += 1
                acc ^= eval_mon_tuples_at_x(l_mons, x)
        rhs = (L_const & 1) ^ ((x & L_mask).bit_count() & 1)
        if acc != rhs:
            num_mismatches += 1

    # 2. Exact deterministic symbolic monomial-by-monomial check in C (direct from s9_buf)!
    total_mons_111 = 6217037
    n_words_111 = (total_mons_111 + 63) // 64
    acc_bits = np.zeros(n_words_111, dtype=np.uint64)

    def pack_deg2(mons):
        na = len(mons)
        ad = np.zeros(na, dtype=np.uint8)
        av0 = np.zeros(na, dtype=np.uint8)
        av1 = np.zeros(na, dtype=np.uint8)
        for idx, m in enumerate(mons):
            ad[idx] = len(m)
            if len(m) >= 1: av0[idx] = m[0]
            if len(m) >= 2: av1[idx] = m[1]
        return na, ad, av0, av1

    lin_piv_set = set(lin_pivs.keys())
    eq_term_counts = {}
    for qi, p_mons in active_q:
        assert all(v not in lin_piv_set for m in p_mons for v in m)
        na, ad, av0, av1 = pack_deg2(p_mons)
        rid = int(quad_ids[qi])
        nb = lib_xl4.sym_accum_s9_row_prod_111(
            na, ptr_u8(ad), ptr_u8(av0), ptr_u8(av1),
            tbl_sp["n_col_words"], tbl_sp["col_deg"], tbl_sp["col_v0"], tbl_sp["col_v1"], tbl_sp["col_v2"],
            rid, buf, ptr_u64(acc_bits),
        )
        eq_term_counts[rid] = int(nb)
    for cj, l_mons in active_c:
        assert all(v not in lin_piv_set for m in l_mons for v in m)
        na, ad, av0, av1 = pack_deg2(l_mons)
        rid = int(cub_ids[cj])
        nb = lib_xl4.sym_accum_s9_row_prod_111(
            na, ptr_u8(ad), ptr_u8(av0), ptr_u8(av1),
            tbl_sp["n_col_words"], tbl_sp["col_deg"], tbl_sp["col_v0"], tbl_sp["col_v1"], tbl_sp["col_v2"],
            rid, buf, ptr_u64(acc_bits),
        )
        eq_term_counts[rid] = int(nb)

    # Read out ALL nonzero monomials in acc_bits!
    found_mons = []
    for w in range(n_words_111):
        bits = int(acc_bits[w])
        while bits:
            lb = bits & -bits
            idx = (w << 6) + (lb.bit_length() - 1)
            bits ^= lb
            found_mons.append(decode_colex_111(idx))
    found_set = set(found_mons)
    expected_set = ({()} if (L_const & 1) else set()) | {(v,) for v in L_vars}
    sym_exact_match = (found_set == expected_set)

    by_deg_found = {d: sum(1 for m in found_mons if len(m) == d) for d in (0, 1, 2, 3, 4)}
    dt = round(time.perf_counter() - t0, 2)
    return {
        "n_unconstrained_random_pts": n_rand_pts,
        "numeric_mismatches": num_mismatches,
        "nonzero_q_evals_hit": nonzero_q_hits,
        "nonzero_c_evals_hit": nonzero_c_hits,
        "symbolic_exact_match_111vars": sym_exact_match,
        "symbolic_n_terms_found": len(found_mons),
        "symbolic_by_deg_found": by_deg_found,
        "symbolic_expected_n_terms": len(expected_set),
        "symbolic_diff_count": len(found_set ^ expected_set),
        "time_s": dt,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    t_all = time.perf_counter()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    n_cpus = os.cpu_count() or 12
    n_workers = min(args.workers, n_cpus)
    omp_per_worker = max(1, n_cpus // n_workers)

    print(f"=== Track A: 64-bit XL4 (N_s=34,36) + Global Degree-4 Certificate for L_b011 ===", flush=True)
    print(f"  CPUs={n_cpus}, workers={n_workers}, omp_per_worker={omp_per_worker}", flush=True)

    # Compile s9/spois C libs + our fixed 64-bit XL4 kernels (OMP for parent, non-OMP for fork workers)
    spois_libs = spois.compile_c_libs()
    lib9_sp = spois_libs[1]
    lib_xl4, _ = compile_xl4_64_kernel(out_dir, "b011_xl4_64_omp", use_omp=True)
    _, so_path = compile_xl4_64_kernel(out_dir, "b011_xl4_64_seq", use_omp=False)

    # Build B0_11 root (100% sound: c99=0, c57=1, c113=1, force_k=-1)
    env_b011 = spois.build_cell_root_sound("B0_11", spois_libs)
    tbl_sp = env_b011["tbl"]
    sr_root = env_b011["root"]
    e_masks = build_exact_e_forms(env_b011)

    L_vars = [11, 13, 19, 21, 22, 28, 30, 32, 38, 40, 45, 47, 69, 79, 83, 94, 96, 103, 107, 109]
    L_const = 1

    # Verify q0 == chi(e) ^ L_b011 directly!
    lin_pivs_info = {str(k): [int(v[0]), int(v[1])] for k, v in sorted(sr_root["_lin_pivs"].items())}
    f_act = sorted(i for i in range(111) if i not in sr_root["_lin_pivs"])
    print(f"  [B0_11_root] dim={len(f_act)}, lin_pivs={lin_pivs_info}, q={len(sr_root['_quad_ids'])}, c={len(sr_root['_cub_ids'])}", flush=True)

    # Build fibers e=5, e=8, e=2
    states = {"B0_11_root": sr_root}
    for e_val in (5, 8, 2):
        sr_e = spois.fix_a14_fiber(env_b011, e_val, lib9_sp)
        assert not sr_e["closed_unsat"], f"Unexpected s9 closure on e={e_val}"
        states[f"B0_11_e{e_val}"] = sr_e
        print(f"  [B0_11 e={e_val}] dim={111-len(sr_e['_lin_pivs'])}, q={len(sr_e['_quad_ids'])}, c={len(sr_e['_cub_ids'])}", flush=True)

    # Build column tables for N_s = 28, 34, 36
    t_tbl = time.perf_counter()
    deg4_tables = {
        28: build_deg4_col_tables(28),
        34: build_deg4_col_tables(34),
        36: build_deg4_col_tables(36),
    }
    print(f"  [Built deg4_tables for N_s=28,34,36 in {time.perf_counter()-t_tbl:.2f}s] "
          f"N_col(34)={deg4_tables[34]['N_col']}, N_col(36)={deg4_tables[36]['N_col']}", flush=True)

    report = {
        "b011_root_meta": {
            "dim": len(f_act),
            "lin_pivs": lin_pivs_info,
            "n_quads": len(sr_root["_quad_ids"]),
            "n_cubics": len(sr_root["_cub_ids"]),
            "L_b011_const": L_const,
            "L_b011_vars": L_vars,
        },
        "deliverable1_zt_audit_ns36": None,
        "deliverable1_xl4_ns34_ns36": [],
        "deliverable1_summary": {},
        "deliverable2_ablations_ns28": {},
        "deliverable2_slice_provenance": {},
        "deliverable2_global_lifting": {},
        "deliverable2_global_zt_verification": {},
    }

    # =========================================================================
    # DELIVERABLE 1A: DIRECT MOBIUS ZT SELF-AUDIT AT N_s = 36
    # =========================================================================
    print("\n==================== DELIVERABLE 1A: MOBIUS ZT SELF-AUDIT (N_s=36) ====================", flush=True)
    audit_36 = run_mobius_zt_audit_ns36(sr_root, tbl_sp, e_masks, L_vars, L_const, deg4_tables[36], lib_xl4)
    report["deliverable1_zt_audit_ns36"] = audit_36

    # =========================================================================
    # DELIVERABLE 1B: EXACT 64-BIT XL4_BASE AT N_s = 34 AND N_s = 36
    # =========================================================================
    print("\n==================== DELIVERABLE 1B: EXACT 64-BIT XL4_BASE (N_s=34, 36) ====================", flush=True)
    _W_CTX.clear()
    _W_CTX.update({
        "so_path": so_path,
        "omp_per_worker": omp_per_worker,
        "states": states,
        "tbl_sp": tbl_sp,
        "deg4_tables": deg4_tables,
        "L_vars": L_vars,
        "L_const": L_const,
        "e_masks": e_masks,
        "f_act": f_act,
    })

    jobs_d1 = [
        # N_s = 34 batch
        ("B0_11_root", 34, 34000, True),
        ("B0_11_e5",   34, 34050, False),
        ("B0_11_e5",   34, 34051, False),
        ("B0_11_e8",   34, 34080, False),
        ("B0_11_e8",   34, 34081, False),
        ("B0_11_e2",   34, 34020, False),
        # N_s = 36 batch
        ("B0_11_root", 36, 36000, True),
        ("B0_11_e5",   36, 36050, False),
        ("B0_11_e5",   36, 36051, False),
        ("B0_11_e8",   36, 36080, False),
        ("B0_11_e8",   36, 36081, False),
        ("B0_11_e2",   36, 36020, False),
    ]

    d1_results = []
    t_d1 = time.perf_counter()
    fork_ctx = multiprocessing.get_context("fork")
    with ProcessPoolExecutor(max_workers=n_workers, mp_context=fork_ctx) as ex:
        futs = {ex.submit(_worker_run_xl4_job, jb): jb for jb in jobs_d1}
        for fut in as_completed(futs):
            r = fut.result()
            d1_results.append(r)
            print(
                f"  [{r['target']:10s} N_s={r['N_s']} s={r['seed']}] "
                f"XL3=({r['rk_xl3']},U={r['unsat_xl3']}) Q4=({r['rk_q4']},U={r['unsat_q4']}) "
                f"XL4=({r['rk_xl4']}/{r['N_col']},U={r['unsat_xl4']},d0={r['by_deg'][0]},d1={r['by_deg'][1]},syz={r['nullspace_dim']})"
                + (f" checks={r['poly_checks']}" if r["poly_checks"] else "")
                + f" [{r['time_s']}s]",
                flush=True,
            )

    d1_results.sort(key=lambda r: (r["N_s"], r["target"], r["seed"]))
    report["deliverable1_xl4_ns34_ns36"] = d1_results

    # Verify Deliverable 1 assertions!
    by_key = {}
    for r in d1_results:
        by_key.setdefault((r["target"], r["N_s"]), []).append(r)

    d1_checks = {}
    for N_s in (34, 36):
        rr = by_key[("B0_11_root", N_s)][0]
        assert rr["by_deg"][1] == 1 and rr["by_deg"][0] == 0, f"Unexpected root by_deg at N_s={N_s}: {rr['by_deg']}"
        assert rr["poly_checks"]["L_b011"]["in_xl4_base"] is True
        assert rr["poly_checks"]["L_b011_plus_1"]["in_xl4_base"] is False
        assert rr["poly_checks"]["chi_e"]["in_xl4_base"] is True
        assert rr["poly_checks"]["chi_e_plus_1"]["in_xl4_base"] is False

        for ef in ("B0_11_e5", "B0_11_e8"):
            rs = by_key[(ef, N_s)]
            assert len(rs) == 2
            assert all(x["unsat_xl4"] and x["by_deg"][0] == 1 for x in rs), f"Expected UNSAT on {ef} N_s={N_s}: {rs}"
            assert rs[0]["rk_xl4"] == rs[1]["rk_xl4"], f"Rank mismatch across seeds on {ef} N_s={N_s}!"
            d1_checks[f"{ef}_Ns{N_s}"] = {
                "unsat_both_seeds": True,
                "d0_both_seeds": [rs[0]["by_deg"][0], rs[1]["by_deg"][0]],
                "identical_rank": rs[0]["rk_xl4"],
            }
        r2 = by_key[("B0_11_e2", N_s)][0]
        assert (not r2["unsat_xl4"]) and r2["by_deg"][0] == 0, f"Control e=2 failed at N_s={N_s}: {r2}"
        d1_checks[f"B0_11_e2_Ns{N_s}"] = {"unsat": False, "d0": 0, "rk_xl4": r2["rk_xl4"]}
        d1_checks[f"B0_11_root_Ns{N_s}"] = {
            "rk_xl4": rr["rk_xl4"],
            "nullspace_dim": rr["nullspace_dim"],
            "by_deg": rr["by_deg"],
            "L_b011_in_xl4": True,
            "L_b011_plus_1_in_xl4": False,
        }

    report["deliverable1_summary"] = {
        "all_assertions_passed": True,
        "wall_time_s": round(time.perf_counter() - t_d1, 2),
        "checks": d1_checks,
    }
    print(f"  [DELIVERABLE 1 ALL ASSERTIONS PASSED in {report['deliverable1_summary']['wall_time_s']}s!]", flush=True)

    # Save interim report right away
    (out_dir / "h16_b011_xl4_64bit_and_cert_report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )

    # =========================================================================
    # DELIVERABLE 2: PROVENANCE TRACKING & GLOBAL 111-VAR NULLSTELLENSATZ CERT
    # =========================================================================
    print("\n==================== DELIVERABLE 2: PROVENANCE & GLOBAL 111-VAR CERTIFICATE ====================", flush=True)
    os.environ["OMP_NUM_THREADS"] = str(n_cpus)
    deg4_28 = deg4_tables[28]
    rng_p = random.Random(202628)
    x_probe, dir_probe = build_random_indep_slice(sr_root, 28, rng_p)

    # 2A. Ablation probes at N_s=28 to identify minimal active subsystem!
    ablation_modes = ["c_only", "q0_deg1_c", "q_deg1_c", "q0_deg2_c", "q1_deg2_c", "full"]
    prov_probe_res = {}
    minimal_mode = None
    for mode in ablation_modes:
        pr = run_prov_on_slice(sr_root, tbl_sp, x_probe, dir_probe, L_vars, L_const, deg4_28, lib_xl4, mode)
        prov_probe_res[mode] = pr
        rec = {
            "M": pr["M"],
            "rk": pr["rk"],
            "n_syz": pr["n_syz"],
            "in_span": pr["in_span"],
            "rem_deg": pr["rem_deg"],
            "by_deg": pr["by_deg"],
            "time_s": pr["time_s"],
        }
        if pr["in_span"]:
            rec["L_prov_summary"] = summarize_prov_vec(pr["L_prov"], pr["meta"])
            if minimal_mode is None:
                minimal_mode = mode
        report["deliverable2_ablations_ns28"][mode] = rec
        print(
            f"  [ABLATION {mode:10s}] M={pr['M']} rk={pr['rk']} syz={pr['n_syz']} "
            f"L_in_span={pr['in_span']} by_deg={pr['by_deg']} [{pr['time_s']}s]"
            + (f" prov={rec['L_prov_summary']}" if pr["in_span"] else ""),
            flush=True,
        )

    assert minimal_mode is not None, "CRITICAL: L_b011 not in span in full mode?!"
    print(f"  [MINIMAL ACTIVE SUBSYSTEM] mode='{minimal_mode}'", flush=True)

    # Inspect syzygies of minimal_mode AND full mode!
    for m_tag in sorted({minimal_mode, "full"}):
        pr = prov_probe_res[m_tag]
        syz_summaries = [summarize_prov_vec(pr["syz_mat"][si], pr["meta"]) for si in range(pr["n_syz"])]
        report["deliverable2_slice_provenance"][m_tag] = {
            "n_syz": pr["n_syz"],
            "L_prov_summary": summarize_prov_vec(pr["L_prov"], pr["meta"]),
            "syzygy_summaries": syz_summaries,
        }

    # 2B. Anchor-Provenance Global 111-Variable Lifting!
    t_lift = time.perf_counter()
    pr_min = prov_probe_res[minimal_mode]
    n_syz_ref = pr_min["n_syz"]
    k_W, anc_tags = select_anchor_provenance(pr_min["syz_mat"], pr_min["meta"], max_kW=14)
    print(f"  [ANCHOR SELECTION] mode='{minimal_mode}', n_syz={n_syz_ref} -> minimal k_W={k_W} anchor dirs! anc_tags[:5]={anc_tags[:5]}", flush=True)

    # Check canonicalized provenance on the probe slice to see max_deg of P_i!
    canon_probe = canonicalize_prov_mod_syz(pr_min["L_prov"], pr_min["syz_mat"], pr_min["meta"], anc_tags)
    canon_probe_sum = summarize_prov_vec(canon_probe, pr_min["meta"])
    print(f"  [CANONICALIZED PROBE PROVENANCE] {canon_probe_sum}", flush=True)

    need_quad_pairs = any(
        qd["max_deg"] >= 2 for qd in canon_probe_sum["quad_details"].values()
    )
    print(f"  [LIFTING STRATEGY] need_quad_pairs={need_quad_pairs} (k_W={k_W})", flush=True)

    # Fixed random origin x_0 and fixed k_W random anchor directions W_dirs
    x_0 = x_probe
    W_dirs = dir_probe[:k_W]

    # Decide coordinate blocks to cover all 110 variables (or all pairs if deg(P_i)==2)
    if not need_quad_pairs:
        block_cap = max(16, 28 - k_W)
        blocks = [f_act[i:i + block_cap] for i in range(0, len(f_act), block_cap)]
        # Make sure each block has at least 2 variables and N_s = k_W + len(blk) >= 24
        # Better: pad small last block with earlier vars so every block is size block_cap!
        blocks_padded = []
        for blk in blocks:
            if len(blk) < block_cap:
                extra = [v for v in f_act if v not in blk][:block_cap - len(blk)]
                blk = sorted(blk + extra)
            blocks_padded.append(blk)
        coord_blocks = blocks_padded
        needed_ns = {k_W + len(b) for b in coord_blocks}
    else:
        target_ns = 28 if k_W <= 6 else 30
        chunk_sz = (target_ns - k_W) // 2
        chunks = [f_act[i:i + chunk_sz] for i in range(0, len(f_act), chunk_sz)]
        coord_blocks = []
        for ci, cj in combinations(range(len(chunks)), 2):
            blk = sorted(chunks[ci] + chunks[cj])
            if len(blk) < 2 * chunk_sz:
                extra = [v for v in f_act if v not in blk][:2 * chunk_sz - len(blk)]
                blk = sorted(blk + extra)
            coord_blocks.append(blk)
        needed_ns = {k_W + len(b) for b in coord_blocks}

    for ns_val in sorted(needed_ns):
        if ns_val not in deg4_tables:
            deg4_tables[ns_val] = build_deg4_col_tables(ns_val)
        if ns_val + 2 not in deg4_tables:
            deg4_tables[ns_val + 2] = build_deg4_col_tables(ns_val + 2)

    print(f"  [LAUNCHING {len(coord_blocks)} ANCHOR-PROVENANCE BLOCKS] N_s in {sorted(needed_ns)}", flush=True)

    _W_CTX.update({
        "deg4_tables": deg4_tables,
        "lift_x0": x_0,
        "lift_W_dirs": W_dirs,
        "lift_mode": minimal_mode,
        "lift_n_syz_ref": n_syz_ref,
        "lift_anc_tags": anc_tags,
    })

    block_jobs = [(bi, blk, 88000 + bi) for bi, blk in enumerate(coord_blocks)]
    votes = {}  # (kind, idx, g_vars) -> set of {0, 1}
    n_ok = 0
    n_fail = 0
    extra_pads_used = 0
    with ProcessPoolExecutor(max_workers=n_workers, mp_context=fork_ctx) as ex:
        futs = {ex.submit(_worker_run_block_prov, bj): bj for bj in block_jobs}
        for fut in as_completed(futs):
            br = fut.result()
            if not br["ok"]:
                n_fail += 1
                print(f"    [WARN] Block {br['block_id']} failed!", flush=True)
                continue
            n_ok += 1
            if br["extra_pad"] > 0:
                extra_pads_used += 1
            for kind, idx, g_vars, bit in br["extracted"]:
                key = (kind, idx, g_vars)
                if key not in votes:
                    votes[key] = {bit}
                else:
                    votes[key].add(bit)

    conflicts = [k for k, vs in votes.items() if len(vs) > 1]
    print(
        f"  [GLOBAL LIFTING BLOCKS DONE ({time.perf_counter()-t_lift:.1f}s)] "
        f"ok={n_ok}/{len(coord_blocks)}, fail={n_fail}, padded={extra_pads_used}, "
        f"total_coeff_entries={len(votes)}, conflicts={len(conflicts)}",
        flush=True,
    )
    assert n_fail == 0 and len(conflicts) == 0, f"Lifting failed: n_fail={n_fail}, conflicts={len(conflicts)}"

    # Assemble shifted polynomials P_i(x_0 + y), L_j(x_0 + y) and shift back to x!
    P_y = {}
    L_y = {}
    for (kind, idx, g_vars), vs in votes.items():
        if vs == {1}:
            if kind == "q":
                P_y.setdefault(idx, set()).add(g_vars)
            else:
                L_y.setdefault(idx, set()).add(g_vars)

    P_x = {qi: sorted(shift_poly_from_y_to_x(mons, x_0)) for qi, mons in sorted(P_y.items())}
    P_x = {qi: mons for qi, mons in P_x.items() if mons}
    L_x = {cj: sorted(shift_poly_from_y_to_x(mons, x_0)) for cj, mons in sorted(L_y.items())}
    L_x = {cj: mons for cj, mons in L_x.items() if mons}

    # Summarize compactness of the global 111-variable certificate!
    global_P_stats = {
        str(qi): {
            "n_terms": len(mons),
            "max_deg": max((len(m) for m in mons), default=-1),
            "by_deg": {d: sum(1 for m in mons if len(m) == d) for d in (0, 1, 2)},
        }
        for qi, mons in sorted(P_x.items())
    }
    n_c_const_only = sum(1 for mons in L_x.values() if max(len(m) for m in mons) == 0)
    n_c_linear = sum(1 for mons in L_x.values() if max(len(m) for m in mons) == 1)
    L_lens = [len(mons) for mons in L_x.values()]
    total_mult_terms = sum(len(m) for m in P_x.values()) + sum(len(m) for m in L_x.values())

    report["deliverable2_global_lifting"] = {
        "minimal_mode": minimal_mode,
        "n_syz_ref": n_syz_ref,
        "k_W_anchors": k_W,
        "need_quad_pairs": need_quad_pairs,
        "n_blocks": len(coord_blocks),
        "n_blocks_ok": n_ok,
        "extra_pads_used": extra_pads_used,
        "conflicts": len(conflicts),
        "n_active_quads": len(P_x),
        "active_quads_stats": global_P_stats,
        "n_active_cubics": len(L_x),
        "active_cubics_const_only": n_c_const_only,
        "active_cubics_linear": n_c_linear,
        "cubic_mult_len_min": min(L_lens) if L_lens else 0,
        "cubic_mult_len_max": max(L_lens) if L_lens else 0,
        "cubic_mult_len_mean": round(sum(L_lens) / len(L_lens), 2) if L_lens else 0.0,
        "total_multiplier_monomials": total_mult_terms,
        "lifting_time_s": round(time.perf_counter() - t_lift, 2),
    }
    print(f"  [GLOBAL 111-VAR CERTIFICATE STATS] {json.dumps(report['deliverable2_global_lifting'], indent=2)}", flush=True)

    # 2C. DOUBLE ZERO-TRUST GLOBAL VERIFICATION (256 unconstrained random x + 100% deterministic symbolic!)
    print("\n==================== DELIVERABLE 2C: DOUBLE ZERO-TRUST GLOBAL VERIFICATION ====================", flush=True)
    zt_glob = verify_global_certificate_symbolic_and_numeric(
        P_x, L_x, sr_root, tbl_sp, L_vars, L_const, lib_xl4, n_rand_pts=256
    )
    report["deliverable2_global_zt_verification"] = zt_glob
    print(f"  [GLOBAL DOUBLE-ZT RESULT] {json.dumps(zt_glob, indent=2)}", flush=True)
    assert zt_glob["numeric_mismatches"] == 0, f"CRITICAL: Global numeric ZT failed: {zt_glob}"
    assert zt_glob["symbolic_exact_match_111vars"] is True, f"CRITICAL: Global symbolic ZT failed: {zt_glob}"
    print("  *** 100% DETERMINISTIC SYMBOLIC IDENTITY VERIFIED IN ALL 111 VARIABLES (0/256 RANDOM + 0/6,217,037 MONOMIALS) ***", flush=True)

    # Build SHA-256 fingerprints of q_i and c_j for independent auditability!
    quad_ids = list(sr_root["_quad_ids"])
    cub_ids = list(sr_root["_cub_ids"])
    buf = sr_root["_buf"]

    def row_sha256(rid):
        n_cw = tbl_sp["n_col_words"]
        base = int(rid) * n_cw
        raw = bytes(ctypes.string_at(ctypes.byref(buf, base * 8), n_cw * 8))
        nt = sum(int(buf[base + w]).bit_count() for w in range(n_cw))
        return hashlib.sha256(raw).hexdigest()[:16], nt

    cert_doc = {
        "theorem": "sum_{i} P_i(x)*q_i(x) + sum_{j} L_j(x)*c_j(x) == L_b011(x) identically in F_2[x_0..x_{110}]/(lin_pivs, x_v^2-x_v)",
        "root_system": "B0_11_root (100% sound: c99=0, c57=1, c113=1, force_k=-1, no C5, no G_z)",
        "repo_commit": "cc5fbed",
        "dim": len(f_act),
        "lin_pivs": lin_pivs_info,
        "L_b011": {"const": L_const, "vars": L_vars},
        "minimal_mode": minimal_mode,
        "verification": zt_glob,
        "quad_multipliers": [
            {
                "quad_index": int(qi),
                "s9_row_id": int(quad_ids[qi]),
                "eq_sha256_16": row_sha256(quad_ids[qi])[0],
                "eq_n_terms": row_sha256(quad_ids[qi])[1],
                "P_terms": [list(m) for m in mons],
            }
            for qi, mons in sorted(P_x.items())
        ],
        "cubic_multipliers": [
            {
                "cubic_index": int(cj),
                "s9_row_id": int(cub_ids[cj]),
                "eq_sha256_16": row_sha256(cub_ids[cj])[0],
                "eq_n_terms": row_sha256(cub_ids[cj])[1],
                "L_terms": [list(m) for m in mons],
            }
            for cj, mons in sorted(L_x.items())
        ],
    }

    report["total_elapsed_s"] = round(time.perf_counter() - t_all, 2)
    (out_dir / "h16_b011_xl4_64bit_and_cert_report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "h16_b011_global_deg4_certificate.json").write_text(
        json.dumps(cert_doc, indent=2) + "\n", encoding="utf-8"
    )
    print(f"\n[ALL DONE] Saved report + global certificate in {report['total_elapsed_s']}s!", flush=True)


if __name__ == "__main__":
    main()
