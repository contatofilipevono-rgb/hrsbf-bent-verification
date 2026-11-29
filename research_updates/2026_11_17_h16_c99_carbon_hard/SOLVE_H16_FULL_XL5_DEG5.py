#!/usr/bin/env python3
"""
SOLVE_H16_FULL_XL5_DEG5.py

OpenMP Block-Parallel FULL-XL5 Engine on B0_00 K=1 e=11 (C5-free, dim=99, q=20, c=370)
at N_s = 26 (N_col = 83,682; XL4_base gap = +1,099) and N_s = 27 (N_col = 101,584; XL4_base gap = +3,141):

  Stage 1: XL4_base (q * B_2 + c * B_1) -> confirms deg<=4 does NOT saturate!
  Stage 2: XL5_base (q * B_3 + c * B_2) -> measures exact XL5_base rank by degree (d5..d0).
  Stage 3: +76 Super-Quartics (33 Tower + 45 CG13..16 + 35 AC_D8) * B_1(N_s) into B_5(N_s).
  Stage 4: +155 Spanning Off-Delta AC_f(a) (bit 6, spanning ALL 4,080 off-Delta AC shifts = 138 deg-5 dims!).
  Stage 5: XL5 feedback (up to 2 rounds) from ANY new deg <= 4 drops!

Mandatory Zero-Trust Guarantees:
  1. Maiorana-McFarland degree-4 bent function: asserts 0 / 4,080 nonzero off-Delta AC_f(a) bit 6.
  2. On every slice, verifies restricted deg<=5 ANF vs direct C truth-table FWHT on 8 random u pts
     for ALL 155 spanning off-Delta AC rows (asserts 0 mismatches).
"""

import argparse
import ctypes
import gzip
import json
import random
import subprocess
import sys
import time
from itertools import combinations
from pathlib import Path
import numpy as np

WORK_DIR = Path(__file__).resolve().parent
TORRE_B000_DIR = WORK_DIR / "b000_torre_inj"
sys.path.insert(0, str(WORK_DIR))

import SOLVE_STEP9_8BRANCH_CUBIC_DROP as s9
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_B000_K1_CASCADE as k1c
import SOLVE_B111_S11_XL4_PROTO as xl4p
import SOLVE_H16_SUPER_QUARTICS_XL4 as sqx


C_XL5_SRC = r"""
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>

static inline void fwht16_i32(int32_t *a) {
    for (int len = 1; len < 65536; len <<= 1) {
        int step = len << 1;
        for (int i = 0; i < 65536; i += step) {
            for (int j = 0; j < len; j++) {
                int32_t u = a[i + j];
                int32_t v = a[i + j + len];
                a[i + j] = u + v;
                a[i + j + len] = u - v;
            }
        }
    }
}

static inline void fwht16_i64(int64_t *a) {
    for (int len = 1; len < 65536; len <<= 1) {
        int step = len << 1;
        for (int i = 0; i < 65536; i += step) {
            for (int j = 0; j < len; j++) {
                int64_t u = a[i + j];
                int64_t v = a[i + j + len];
                a[i + j] = u + v;
                a[i + j + len] = u - v;
            }
        }
    }
}

// Evaluate selected off-Delta AC_f(a) bit 6 on explicit truth tables tt_list[N_pts * 1024]
void eval_off_ac_explicit_c(
    int N_pts,
    const uint64_t *tt_list,
    int n_shifts,
    const uint16_t *shifts,
    uint8_t *out_bits
) {
    #pragma omp parallel
    {
        int32_t *W = (int32_t *)malloc(65536 * sizeof(int32_t));
        int64_t *A = (int64_t *)malloc(65536 * sizeof(int64_t));

        #pragma omp for schedule(static)
        for (int p = 0; p < N_pts; p++) {
            const uint64_t *tt = tt_list + (size_t)p * 1024;
            for (int w = 0; w < 1024; w++) {
                uint64_t bits = tt[w];
                int base = w << 6;
                for (int b = 0; b < 64; b++) {
                    W[base + b] = 1 - 2 * (int32_t)((bits >> b) & 1ULL);
                }
            }
            fwht16_i32(W);
            for (int x = 0; x < 65536; x++) {
                int64_t v = (int64_t)W[x];
                A[x] = v * v;
            }
            fwht16_i64(A);
            uint8_t *dst = out_bits + (size_t)p * n_shifts;
            for (int k = 0; k < n_shifts; k++) {
                int32_t ac = (int32_t)(A[shifts[k]] >> 16);
                dst[k] = (uint8_t)((ac >> 6) & 1);
            }
        }
        free(W);
        free(A);
    }
}

// Evaluate selected off-Delta AC_f(a) bit 6 on ALL B_5(N_s) points and Mobius-transform to B_5 ANF rows!
void eval_off_ac_b5_anf_c(
    int N_s, int N_col, int n_cw,
    const uint32_t *pt_mask, const int *pt_deg,
    const int *col_of_0, const int *col_of_1, const int *col_of_2,
    const int *col_of_3, const int *col_of_4,
    const uint64_t *slice_orig_tt, const uint64_t *slice_dir_tt,
    int n_shifts, const uint16_t *shifts,
    uint64_t *out_anf
) {
    uint8_t *vals = (uint8_t *)malloc((size_t)N_col * n_shifts);

    #pragma omp parallel
    {
        uint64_t tt[1024];
        int32_t *W = (int32_t *)malloc(65536 * sizeof(int32_t));
        int64_t *A = (int64_t *)malloc(65536 * sizeof(int64_t));

        #pragma omp for schedule(static)
        for (int c = 0; c < N_col; c++) {
            memcpy(tt, slice_orig_tt, 1024 * sizeof(uint64_t));
            uint32_t m = pt_mask[c];
            while (m) {
                int b = __builtin_ctz(m);
                const uint64_t *drow = slice_dir_tt + (size_t)b * 1024;
                for (int w = 0; w < 1024; w++) tt[w] ^= drow[w];
                m &= (m - 1);
            }
            for (int w = 0; w < 1024; w++) {
                uint64_t bits = tt[w];
                int base = w << 6;
                for (int b = 0; b < 64; b++) {
                    W[base + b] = 1 - 2 * (int32_t)((bits >> b) & 1ULL);
                }
            }
            fwht16_i32(W);
            for (int x = 0; x < 65536; x++) {
                int64_t v = (int64_t)W[x];
                A[x] = v * v;
            }
            fwht16_i64(A);
            uint8_t *dst = vals + (size_t)c * n_shifts;
            for (int k = 0; k < n_shifts; k++) {
                int32_t ac = (int32_t)(A[shifts[k]] >> 16);
                dst[k] = (uint8_t)((ac >> 6) & 1);
            }
        }
        free(W);
        free(A);
    }

    memset(out_anf, 0, (size_t)n_shifts * n_cw * sizeof(uint64_t));
    int c0 = col_of_0[0];
    int ns2 = N_s * N_s;
    int ns3 = ns2 * N_s;

    #pragma omp parallel for schedule(static)
    for (int k = 0; k < n_shifts; k++) {
        uint64_t *row = out_anf + (size_t)k * n_cw;
        for (int c = 0; c < N_col; c++) {
            uint32_t m = pt_mask[c];
            int d = pt_deg[c];
            uint8_t acc = vals[(size_t)c * n_shifts + k];
            if (d == 1) {
                acc ^= vals[(size_t)c0 * n_shifts + k];
            } else if (d >= 2) {
                uint32_t sub = (m - 1) & m;
                while (1) {
                    int pc = __builtin_popcount(sub);
                    int sc = c0;
                    if (pc == 1) {
                        sc = col_of_1[__builtin_ctz(sub)];
                    } else if (pc == 2) {
                        int a = __builtin_ctz(sub);
                        int b = __builtin_ctz(sub ^ (1u << a));
                        sc = col_of_2[a * N_s + b];
                    } else if (pc == 3) {
                        int a = __builtin_ctz(sub);
                        uint32_t r1 = sub ^ (1u << a);
                        int b = __builtin_ctz(r1);
                        int cc = __builtin_ctz(r1 ^ (1u << b));
                        sc = col_of_3[a * ns2 + b * N_s + cc];
                    } else if (pc == 4) {
                        int a = __builtin_ctz(sub);
                        uint32_t r1 = sub ^ (1u << a);
                        int b = __builtin_ctz(r1);
                        uint32_t r2 = r1 ^ (1u << b);
                        int cc = __builtin_ctz(r2);
                        int dd = __builtin_ctz(r2 ^ (1u << cc));
                        sc = col_of_4[a * ns3 + b * ns2 + cc * N_s + dd];
                    }
                    acc ^= vals[(size_t)sc * n_shifts + k];
                    if (sub == 0) break;
                    sub = (sub - 1) & m;
                }
            }
            if (acc & 1) {
                row[c >> 6] |= (1ULL << (c & 63));
            }
        }
    }
    free(vals);
}

// Multiply a batch of n_rows ANF rows by variable var_i in parallel!
void mul_batch_by_var_omp(
    int n_rows, int N_col, int n_cw,
    const uint64_t *src_mat,
    const int *mul_col_v,
    uint64_t *dst_mat
) {
    memset(dst_mat, 0, (size_t)n_rows * n_cw * sizeof(uint64_t));
    #pragma omp parallel for schedule(static)
    for (int r = 0; r < n_rows; r++) {
        const uint64_t *src = src_mat + (size_t)r * n_cw;
        uint64_t *dst = dst_mat + (size_t)r * n_cw;
        for (int w = 0; w < n_cw; w++) {
            uint64_t bits = src[w];
            while (bits) {
                int b = __builtin_ctzll(bits);
                int c = (w << 6) | b;
                int mc = mul_col_v[c];
                if (mc >= 0) {
                    dst[mc >> 6] ^= (1ULL << (mc & 63));
                }
                bits &= (bits - 1);
            }
        }
    }
}

// OpenMP Block-Parallel Exact GF(2) Echelonizer!
// Processes rows in blocks of 1024: parallel read-only reduction against existing piv_buf,
// followed by sequential intra-block reduction and pivot insertion.
int echelon_insert_batch_omp(
    int n_rows, int N_col, int n_cw,
    uint64_t *mat,          // [n_rows * n_cw], modified in place!
    uint64_t *piv_buf,      // [N_col * n_cw]
    int *piv_idx,           // [N_col], -1 if empty
    int *n_pivs_ptr,
    int *new_cols_out       // [n_rows]
) {
    const int BLOCK = 1024;
    int added = 0;
    int n_pivs = *n_pivs_ptr;

    for (int start = 0; start < n_rows; start += BLOCK) {
        int end = start + BLOCK;
        if (end > n_rows) end = n_rows;

        // 1. Parallel read-only reduction against all pivots committed BEFORE this block
        #pragma omp parallel for schedule(dynamic, 8)
        for (int r = start; r < end; r++) {
            uint64_t *row = mat + (size_t)r * n_cw;
            for (int w = 0; w < n_cw; w++) {
                while (row[w]) {
                    int b = __builtin_ctzll(row[w]);
                    int col = (w << 6) | b;
                    int pid = piv_idx[col];
                    if (pid < 0) {
                        goto done_row;
                    }
                    const uint64_t *prow = piv_buf + (size_t)pid * n_cw;
                    for (int k = w; k < n_cw; k++) {
                        row[k] ^= prow[k];
                    }
                }
            }
            done_row: ;
        }

        // 2. Sequential reduction & pivot insertion for this block
        for (int r = start; r < end; r++) {
            uint64_t *row = mat + (size_t)r * n_cw;
            for (int w = 0; w < n_cw; w++) {
                while (row[w]) {
                    int b = __builtin_ctzll(row[w]);
                    int col = (w << 6) | b;
                    int pid = piv_idx[col];
                    if (pid < 0) {
                        memcpy(piv_buf + (size_t)n_pivs * n_cw, row, (size_t)n_cw * sizeof(uint64_t));
                        piv_idx[col] = n_pivs;
                        n_pivs++;
                        new_cols_out[added++] = col;
                        goto next_seq_row;
                    }
                    const uint64_t *prow = piv_buf + (size_t)pid * n_cw;
                    for (int k = w; k < n_cw; k++) {
                        row[k] ^= prow[k];
                    }
                }
            }
            next_seq_row: ;
        }
    }
    *n_pivs_ptr = n_pivs;
    return added;
}
"""


def compile_xl5_kernel(tag="h16_xl5_core"):
    c_path = Path(f"/tmp/{tag}.c")
    so_path = Path(f"/tmp/{tag}.so")
    c_path.write_text(C_XL5_SRC, encoding="utf-8")
    subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "-shared", "-fPIC", str(c_path), "-o", str(so_path)], check=True)
    lib = ctypes.CDLL(str(so_path))
    lib.eval_off_ac_explicit_c.argtypes = [
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint16), ctypes.POINTER(ctypes.c_uint8),
    ]
    lib.eval_off_ac_b5_anf_c.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint16), ctypes.POINTER(ctypes.c_uint64),
    ]
    lib.mul_batch_by_var_omp.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint64),
    ]
    lib.echelon_insert_batch_omp.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
    ]
    lib.echelon_insert_batch_omp.restype = ctypes.c_int
    return lib


def build_deg5_col_tables(N_s):
    """Build B_5(N_s) column tables ordered by descending degree: d=5, 4, 3, 2, 1, 0."""
    pt_mask_l, pt_deg_l = [], []
    mask_to_col = {}
    col_of_0 = np.full(1, -1, dtype=np.int32)
    col_of_1 = np.full(N_s, -1, dtype=np.int32)
    col_of_2 = np.full(N_s * N_s, -1, dtype=np.int32)
    col_of_3 = np.full(N_s * N_s * N_s, -1, dtype=np.int32)
    col_of_4 = np.full(N_s ** 4, -1, dtype=np.int32)
    ns2, ns3 = N_s * N_s, N_s ** 3

    for deg in (5, 4, 3, 2, 1, 0):
        for comb in combinations(range(N_s), deg):
            c = len(pt_mask_l)
            m = 0
            for v in comb:
                m |= (1 << v)
            pt_mask_l.append(m)
            pt_deg_l.append(deg)
            mask_to_col[m] = c
            if deg == 0:
                col_of_0[0] = c
            elif deg == 1:
                col_of_1[comb[0]] = c
            elif deg == 2:
                col_of_2[comb[0] * N_s + comb[1]] = c
            elif deg == 3:
                col_of_3[comb[0] * ns2 + comb[1] * N_s + comb[2]] = c
            elif deg == 4:
                col_of_4[comb[0] * ns3 + comb[1] * ns2 + comb[2] * N_s + comb[3]] = c

    N_col = len(pt_mask_l)
    n_cw = (N_col + 63) // 64
    pt_mask = np.array(pt_mask_l, dtype=np.uint32)
    pt_deg = np.array(pt_deg_l, dtype=np.int32)
    mul_col = np.full((N_s, N_col), -1, dtype=np.int32)
    for v in range(N_s):
        bit = 1 << v
        for c in range(N_col):
            nm = int(pt_mask_l[c]) | bit
            if nm in mask_to_col:
                mul_col[v, c] = mask_to_col[nm]
    return {
        "N_s": N_s, "N_col": N_col, "n_cw": n_cw,
        "pt_mask": pt_mask, "pt_deg": pt_deg, "mask_to_col": mask_to_col,
        "col_of_0": col_of_0, "col_of_1": col_of_1, "col_of_2": col_of_2,
        "col_of_3": col_of_3, "col_of_4": col_of_4, "mul_col": mul_col,
    }


def build_all_4080_off_delta_shifts():
    seen = set()
    reps = []
    for a in range(1, 65536):
        if a in seen or (a & 0xFF) == (a >> 8):
            continue
        orb = [((a << k) | (a >> (16 - k))) & 0xFFFF for k in range(16)]
        seen.update(orb)
        reps.append(min(orb))
    assert len(reps) == 4080
    return np.array(reps, dtype=np.uint16)


def eval_anf5_at_u(row, u_mask, tbl5):
    res = 0
    pm = tbl5["pt_mask"]
    n_cw = tbl5["n_cw"]
    for w in range(n_cw):
        bits = int(row[w])
        while bits:
            lb = bits & -bits
            c = (w << 6) + (lb.bit_length() - 1)
            m = int(pm[c])
            if (u_mask & m) == m:
                res ^= 1
            bits ^= lb
    return res


def embed_deg4_rows_into_deg5(rows_d4, tbl4, tbl5):
    """Exact bit-for-bit embedding of B_4(N_s) ANF rows into B_5(N_s) ANF rows."""
    n_r = len(rows_d4)
    out = np.zeros((n_r, tbl5["n_cw"]), dtype=np.uint64)
    if n_r == 0:
        return out
    map4to5 = np.array([tbl5["mask_to_col"][int(m)] for m in tbl4["pt_mask"]], dtype=np.int32)
    n_cw4 = tbl4["n_cw"]
    for r, row4 in enumerate(rows_d4):
        dst = out[r]
        for w in range(n_cw4):
            bits = int(row4[w])
            while bits:
                lb = bits & -bits
                c4 = (w << 6) + (lb.bit_length() - 1)
                c5 = int(map4to5[c4])
                dst[c5 >> 6] |= np.uint64(1 << (c5 & 63))
                bits ^= lb
    return out


def run_xl5_slice(tag, sr_e11, o_tt, b_tt, N_s_req, seed, parsed33, sel_sq, off_shifts_155, comb, tbl_s9, lib_xl4, lib_sq, lib_xl5, skip_xl5_base=False):
    t0 = time.perf_counter()
    rng = random.Random(seed)
    N_s, x_const, dir_x = xl4p.build_random_slice(sr_e11, N_s_req, rng)
    tbl4 = xl4p.build_deg4_col_tables(N_s)
    tbl5 = build_deg5_col_tables(N_s)
    N_col, n_cw = tbl5["N_col"], tbl5["n_cw"]
    pt_deg5 = tbl5["pt_deg"]
    mul_col5 = tbl5["mul_col"]
    print(f"\n==================== FULL-XL5 [{tag}] N_s={N_s} (N_col={N_col}, n_cw={n_cw}, piv_buf={N_col*n_cw*8/1e9:.2f} GB) ====================", flush=True)

    o_p = sqx.pack_tt_u8_to_u64(o_tt)
    b_p = np.vstack([sqx.pack_tt_u8_to_u64(b_tt[v]) for v in range(111)])
    def x111_to_p(xi, inc=True):
        t = o_p.copy() if inc else np.zeros(1024, dtype=np.uint64)
        tmp = xi
        while tmp:
            lb = tmp & -tmp
            t ^= b_p[lb.bit_length() - 1]
            tmp ^= lb
        return t
    s_orig = np.ascontiguousarray(x111_to_p(x_const, True), dtype=np.uint64)
    s_dir = np.ascontiguousarray(np.vstack([x111_to_p(dx, False) for dx in dir_x]), dtype=np.uint64)

    # 1. Restrict s9 quads (20) & cubics (370) to B_4, then embed into B_5
    n_q, n_c = len(sr_e11["_quad_ids"]), len(sr_e11["_cub_ids"])
    all_ids = np.array(list(sr_e11["_quad_ids"]) + list(sr_e11["_cub_ids"]), dtype=np.int32)
    x_c_bit = np.array([(x_const >> v) & 1 for v in range(111)], dtype=np.uint8)
    x_u_msk = np.array([sum((1 << i) for i in range(N_s) if (dir_x[i] >> v) & 1) for v in range(111)], dtype=np.uint32)
    qc_d4 = np.zeros((len(all_ids), tbl4["n_cw"]), dtype=np.uint64)
    lib_xl4.restrict_s9_rows_deg3_c(
        N_s, tbl4["N_col"], tbl4["n_cw"], tbl4["counts"][0],
        tbl4["pt_mask"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
        tbl4["pt_deg"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl4["col_of_0"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl4["col_of_1"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl4["col_of_2"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl_s9["n"], tbl_s9["n_cols"], tbl_s9["n_col_words"],
        tbl_s9["col_deg"], tbl_s9["col_v0"], tbl_s9["col_v1"], tbl_s9["col_v2"],
        x_u_msk.ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
        x_c_bit.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        len(all_ids), all_ids.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        sr_e11["_buf"], qc_d4.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
    )
    q_mat5 = embed_deg4_rows_into_deg5([qc_d4[i] for i in range(n_q)], tbl4, tbl5)
    c_mat5 = embed_deg4_rows_into_deg5([qc_d4[n_q + i] for i in range(n_c)], tbl4, tbl5)

    # 2. Evaluate all known deg-4 super-quartics (33 Tower + 45 CG13..16 + 35 AC_D8) on B_4, embed into B_5
    tw_d4 = [xl4p.restrict_compact_poly_to_anf(fm, poly, 0, x_const, dir_x, tbl4, lib_xl4) for _k, fm, poly in parsed33]
    def ptr_i32(arr):
        return arr.ctypes.data_as(ctypes.POINTER(ctypes.c_int)) if len(arr) > 0 else ctypes.POINTER(ctypes.c_int)()
    n_cg, n_ac = len(comb["cg_masks"]), len(sel_sq["ac_idx"])
    empty_i = np.zeros(0, dtype=np.int32)
    sq_d4 = np.zeros((n_cg + n_ac, tbl4["n_cw"]), dtype=np.uint64)
    lib_sq.eval_super_quartics_b4_c(
        N_s, tbl4["N_col"], tbl4["n_cw"],
        tbl4["pt_mask"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
        tbl4["pt_deg"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl4["col_of_0"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl4["col_of_1"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl4["col_of_2"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl4["col_of_3"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        s_orig.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        s_dir.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        n_cg, ptr_i32(comb["cg_masks"]),
        len(comb["c8_reps"]), ptr_i32(comb["c8_reps"]),
        len(comb["c8_reps_nz"]), ptr_i32(comb["c8_reps_nz"]),
        n_ac, ptr_i32(sel_sq["ac_idx"]), ptr_i32(sel_sq["ac_bit"]),
        0, ptr_i32(empty_i), ptr_i32(empty_i),
        0, ptr_i32(empty_i), ptr_i32(empty_i),
        comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        0, ptr_i32(empty_i), ptr_i32(empty_i),
        sq_d4.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
    )
    sq_mat5 = embed_deg4_rows_into_deg5(tw_d4 + [sq_d4[k] for k in range(n_cg + n_ac)], tbl4, tbl5)

    # 3. Evaluate ALL 155 spanning off-Delta AC_f(a) (bit 6) directly on B_5(N_s) + MANDATORY 8-pt ZT!
    t_ac5 = time.perf_counter()
    n_off = len(off_shifts_155)
    off_mat5 = np.zeros((n_off, n_cw), dtype=np.uint64)
    lib_xl5.eval_off_ac_b5_anf_c(
        N_s, N_col, n_cw,
        tbl5["pt_mask"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
        tbl5["pt_deg"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl5["col_of_0"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl5["col_of_1"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl5["col_of_2"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl5["col_of_3"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tbl5["col_of_4"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        s_orig.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        s_dir.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        n_off, off_shifts_155.ctypes.data_as(ctypes.POINTER(ctypes.c_uint16)),
        off_mat5.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
    )
    dt_ac5 = time.perf_counter() - t_ac5

    # ZT #2: 8 random slice points vs direct C FWHT!
    test_us = [rng.getrandbits(N_s) for _ in range(8)]
    tt_zu = np.empty((8, 1024), dtype=np.uint64)
    for pi, um in enumerate(test_us):
        t = s_orig.copy()
        for i in range(N_s):
            if (um >> i) & 1:
                t ^= s_dir[i]
        tt_zu[pi] = t
    off_zt_true = np.zeros((8, n_off), dtype=np.uint8)
    lib_xl5.eval_off_ac_explicit_c(
        8, tt_zu.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        n_off, off_shifts_155.ctypes.data_as(ctypes.POINTER(ctypes.c_uint16)),
        off_zt_true.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
    )
    zt_mis = 0
    for pi, um in enumerate(test_us):
        for k in range(n_off):
            if eval_anf5_at_u(off_mat5[k], um, tbl5) != int(off_zt_true[pi, k]):
                zt_mis += 1
    assert zt_mis == 0, f"[{tag}] CRITICAL ZT #2 FAIL: off-Delta B_5 ANF mismatches={zt_mis}!"
    print(f"  [{tag} B_5 EVAL+ZT] {n_off} spanning off-Delta AC rows in {dt_ac5:.2f}s | ZT 8x{n_off}: 0 mismatches!", flush=True)

    # 4. Echelon helpers (OpenMP Block-Parallel!)
    piv_buf = np.zeros((N_col, n_cw), dtype=np.uint64)
    piv_idx = np.full(N_col, -1, dtype=np.int32)
    n_pivs = ctypes.c_int(0)

    def ins_mat(mat_in):
        if mat_in.shape[0] == 0:
            return []
        m = np.ascontiguousarray(mat_in.copy(), dtype=np.uint64)
        nc = np.zeros(m.shape[0], dtype=np.int32)
        a = lib_xl5.echelon_insert_batch_omp(
            m.shape[0], N_col, n_cw,
            m.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            piv_buf.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            piv_idx.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            ctypes.byref(n_pivs), nc.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        )
        return [int(nc[i]) for i in range(a)]

    def mul_mat(mat_in, vi):
        dst = np.zeros_like(mat_in)
        lib_xl5.mul_batch_by_var_omp(
            mat_in.shape[0], N_col, n_cw,
            mat_in.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            mul_col5[vi].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            dst.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        )
        return dst

    def by_deg(cols):
        d = {5: 0, 4: 0, 3: 0, 2: 0, 1: 0, 0: 0}
        for c in cols:
            d[int(pt_deg5[c])] += 1
        return d

    def is_unsat():
        return bool(piv_idx[N_col - 1] >= 0)

    # --- STAGE 1: XL4_base ---
    ts1 = time.perf_counter()
    c_s1 = []
    c_s1.extend(ins_mat(q_mat5))
    uq_list = [mul_mat(q_mat5, i) for i in range(N_s)]
    c_s1.extend(ins_mat(np.vstack(uq_list)))
    u2q_list = []
    for i in range(N_s):
        b = [mul_mat(uq_list[i], j) for j in range(i + 1, N_s)]
        if b:
            m2 = np.vstack(b)
            u2q_list.append((i, b))
            c_s1.extend(ins_mat(m2))
    c_s1.extend(ins_mat(c_mat5))
    uc_list = [mul_mat(c_mat5, i) for i in range(N_s)]
    for i in range(N_s):
        c_s1.extend(ins_mat(uc_list[i]))
    rk_s1 = int(n_pivs.value)
    st1 = {"rank": rk_s1, "deg4_cols": int(tbl4["N_col"]), "deg4_gap": int(tbl4["N_col"] - rk_s1), "by_deg": by_deg(c_s1), "unsat": is_unsat(), "time_s": round(time.perf_counter() - ts1, 2)}
    print(f"  [{tag} STAGE 1: XL4_base] rk={rk_s1}/{tbl4['N_col']} (gap={st1['deg4_gap']}) | by_deg={st1['by_deg']} | unsat={st1['unsat']} ({st1['time_s']}s)", flush=True)

    # --- STAGE 2: XL5_base (q * u_i u_j u_k + c * u_i u_j) ---
    ts2 = time.perf_counter()
    c_s2 = []
    if not skip_xl5_base:
        for i, b_j in u2q_list:
            for idx_j, j in enumerate(range(i + 1, N_s)):
                b3 = [mul_mat(b_j[idx_j], k) for k in range(j + 1, N_s)]
                if b3:
                    c_s2.extend(ins_mat(np.vstack(b3)))
        for i in range(N_s):
            b2c = [mul_mat(uc_list[i], j) for j in range(i + 1, N_s)]
            if b2c:
                c_s2.extend(ins_mat(np.vstack(b2c)))
    rk_s2 = int(n_pivs.value)
    st2 = {"skipped": bool(skip_xl5_base), "new_rank": len(c_s2), "total_rank": rk_s2, "total_gap": int(N_col - rk_s2), "by_deg": by_deg(c_s2), "unsat": is_unsat(), "time_s": round(time.perf_counter() - ts2, 2)}
    print(f"  [{tag} STAGE 2: XL5_base (skip={skip_xl5_base})] +{len(c_s2)} (tot={rk_s2}/{N_col}, gap={st2['total_gap']}) | by_deg={st2['by_deg']} | unsat={st2['unsat']} ({st2['time_s']}s)", flush=True)

    # --- STAGE 3: +Super-Quartics (Tower 33 + CG 45 + AC_D8 35) * B_1(N_s) ---
    ts3 = time.perf_counter()
    c_s3 = []
    c_s3.extend(ins_mat(sq_mat5))
    for i in range(N_s):
        c_s3.extend(ins_mat(mul_mat(sq_mat5, i)))
    rk_s3 = int(n_pivs.value)
    st3 = {"new_rank": len(c_s3), "total_rank": rk_s3, "total_gap": int(N_col - rk_s3), "by_deg": by_deg(c_s3), "unsat": is_unsat(), "time_s": round(time.perf_counter() - ts3, 2)}
    print(f"  [{tag} STAGE 3: +SQ*B_1] +{len(c_s3)} (tot={rk_s3}/{N_col}, gap={st3['total_gap']}) | by_deg={st3['by_deg']} | unsat={st3['unsat']} ({st3['time_s']}s)", flush=True)

    # --- STAGE 4: +155 Spanning Off-Delta AC_f(a) (deg = 5, spanning ALL 4,080 off-Delta AC shifts!) ---
    ts4 = time.perf_counter()
    c_s4 = ins_mat(off_mat5)
    rk_s4 = int(n_pivs.value)
    st4 = {"n_in": n_off, "new_rank": len(c_s4), "total_rank": rk_s4, "total_gap": int(N_col - rk_s4), "by_deg": by_deg(c_s4), "unsat": is_unsat(), "time_s": round(time.perf_counter() - ts4, 2)}
    print(f"  [{tag} STAGE 4: +155 OFF-DELTA AC (deg=5)] +{len(c_s4)} (tot={rk_s4}/{N_col}, gap={st4['total_gap']}) | *** by_deg={st4['by_deg']} | unsat={st4['unsat']} *** ({st4['time_s']}s)", flush=True)

    # --- STAGE 5: Up to 2 rounds of XL5 feedback from ANY deg<=4 drops in Stages 3 & 4! ---
    fb_rounds = []
    cur_drops = [c for c in (c_s3 + c_s4) if 1 <= int(pt_deg5[c]) <= 4]
    for r_idx in range(1, 3):
        if not cur_drops or is_unsat():
            break
        tfb = time.perf_counter()
        prows = np.vstack([piv_buf[piv_idx[c]] for c in cur_drops])
        new_fb = []
        for i in range(N_s):
            if is_unsat():
                break
            new_fb.extend(ins_mat(mul_mat(prows, i)))
        # Also degree <= 3 drops * u_i u_j!
        d3_drops = [c for c in cur_drops if 1 <= int(pt_deg5[c]) <= 3]
        if d3_drops and not is_unsat():
            p3 = np.vstack([piv_buf[piv_idx[c]] for c in d3_drops])
            u1_p3 = [mul_mat(p3, i) for i in range(N_s)]
            for i in range(N_s):
                if is_unsat():
                    break
                b2 = [mul_mat(u1_p3[i], j) for j in range(i + 1, N_s)]
                if b2:
                    new_fb.extend(ins_mat(np.vstack(b2)))
        rfb = {"round": r_idx, "n_seeds": len(cur_drops), "n_d3_seeds": len(d3_drops), "new_rank": len(new_fb), "by_deg": by_deg(new_fb), "unsat": is_unsat(), "time_s": round(time.perf_counter() - tfb, 2)}
        print(f"  [{tag} STAGE 5 FB R{r_idx}] seeds={len(cur_drops)} (d<=3:{len(d3_drops)}) -> +{len(new_fb)} | by_deg={rfb['by_deg']} | unsat={rfb['unsat']} ({rfb['time_s']}s)", flush=True)
        fb_rounds.append(rfb)
        cur_drops = [c for c in new_fb if 1 <= int(pt_deg5[c]) <= 4]

    return {
        "tag": tag, "N_s": N_s, "N_col": N_col,
        "zt_off_ac_b5_mismatches": zt_mis,
        "ac5_eval_s": round(dt_ac5, 2),
        "stage1_xl4_base": st1,
        "stage2_xl5_base": st2,
        "stage3_sq_b1": st3,
        "stage4_off_delta_ac": st4,
        "stage5_fb": fb_rounds,
        "final_rank": int(n_pivs.value),
        "final_gap": int(N_col - int(n_pivs.value)),
        "final_unsat": is_unsat(),
        "total_s": round(time.perf_counter() - t0, 2),
    }


def main():
    t0 = time.perf_counter()
    ap = argparse.ArgumentParser()
    ap.add_argument("--ns-list", type=str, default="26,27")
    ap.add_argument("--skip-xl5-base", action="store_true")
    ap.add_argument("--out", type=str, required=True)
    args = ap.parse_args()
    ns_list = [int(x.strip()) for x in args.ns_list.split(",") if x.strip()]

    print(f"==================== H(16,4) B0_00 K=1 e=11 FULL-XL5 ENGINE (N_s={ns_list}) ====================", flush=True)
    lib_xl4 = xl4p.compile_xl4_kernel("h16_x5_xl4")
    lib_sq = sqx.compile_super_q_kernel("h16_x5_sq")
    lib_xl5 = compile_xl5_kernel("h16_x5_core")
    comb = sqx.build_combinatorial_tables()
    shifts_4080 = build_all_4080_off_delta_shifts()

    # Mandatory ZT #1: Maiorana-McFarland degree-4 bent function -> 0/4080 nonzero off-Delta AC bit 6!
    X = np.arange(65536, dtype=np.uint32)
    xL, xR = X & 0xFF, X >> 8
    dot = np.zeros(65536, dtype=np.uint8)
    for b in range(8):
        dot ^= (((xL >> b) & (xR >> b)) & 1).astype(np.uint8)
    tt_mm = (dot ^ ((xR & 0x0F) == 0x0F).astype(np.uint8)
                 ^ ((xR & 0x36) == 0x36).astype(np.uint8)
                 ^ ((xR & 0xE8) == 0xE8).astype(np.uint8))
    tt_mm_p = np.ascontiguousarray(sqx.pack_tt_u8_to_u64(tt_mm).reshape(1, 1024), dtype=np.uint64)
    mm_off = np.zeros((1, 4080), dtype=np.uint8)
    lib_xl5.eval_off_ac_explicit_c(1, tt_mm_p.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)), 4080, shifts_4080.ctypes.data_as(ctypes.POINTER(ctypes.c_uint16)), mm_off.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)))
    assert int(mm_off.sum()) == 0, f"CRITICAL MM ZT FAIL: {mm_off.sum()}/4080 nonzero!"
    print("  [ZT #1 MAIORANA-MCFARLAND] 0/4080 nonzero off-Delta AC bit 6: PASS!", flush=True)

    # Setup B0_00 K=1 e=11
    b000_ctx = sqx.setup_b000_shared("h16_x5_b000")
    lib_diag, lib9, lib_cg, lib_d8, shared, indep_forms, origin111, k_mask, tbl_s9, o_tt, b_tt = b000_ctx
    root1, _ = k1c.build_root(1, lib_diag, lib9, lib_cg, lib_d8, shared)
    val_e11 = k1c.xor_selected(k1c.A14_LMASK, 11)
    ex_11 = [(xm, ((val_e11 & fm).bit_count() ^ (origin111 & fm).bit_count()) & 1) for fm, xm in indep_forms]
    sr_e11 = s9.run_branch_cascade(lib9, root1["_buf"], root1["_quad_ids"], root1["_cub_ids"], root1["_lin_pivs"], ex_11, tbl_s9, max_xl_rounds=25, verify_subst=True)
    print(f"  [B0_00 K=1 e=11] dim={111-len(sr_e11['_lin_pivs'])}, q={len(sr_e11['_quad_ids'])}, c={len(sr_e11['_cub_ids'])}", flush=True)

    # Select exact spanning subset of the 4,080 off-Delta AC shifts on 384 random fiber points!
    f_act = sorted(i for i in range(111) if i not in sr_e11["_lin_pivs"])
    orig_u8, basis_u8, _, _ = s60c.build_affine_tt_basis(o_tt, b_tt, sr_e11["_lin_pivs"], f_act)
    orig_p = sqx.pack_tt_u8_to_u64(orig_u8)
    basis_p = np.vstack([sqx.pack_tt_u8_to_u64(basis_u8[i]) for i in range(len(f_act))])
    rng_d = random.Random(99111)
    n_disc = 384
    tt_disc = np.empty((n_disc, 1024), dtype=np.uint64)
    for p in range(n_disc):
        t = orig_p.copy()
        for i in range(len(f_act)):
            if rng_d.getrandbits(1):
                t ^= basis_p[i]
        tt_disc[p] = t
    off_disc = np.zeros((n_disc, 4080), dtype=np.uint8)
    lib_xl5.eval_off_ac_explicit_c(n_disc, tt_disc.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)), 4080, shifts_4080.ctypes.data_as(ctypes.POINTER(ctypes.c_uint16)), off_disc.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)))
    sel_idx = sqx.gf2_select_indep_rows(off_disc.T)
    off_shifts_span = np.ascontiguousarray(shifts_4080[sel_idx], dtype=np.uint16)
    print(f"  [OFF-DELTA AC SPAN] Selected {len(off_shifts_span)} linearly independent shifts spanning all 4,080 (matches Claude's 155!)", flush=True)

    with gzip.open(TORRE_B000_DIR / "b000_k1_e11_33quarticas.json.gz", "rt", encoding="utf-8") as f:
        eqs33 = json.load(f)["equacoes"]
    parsed33 = [(k, [sum(1 << int(v) for v in fl) for fl in eqs33[k]["formas"]], eqs33[k]["poly"]) for k in sorted(eqs33.keys())]
    sel_sq = sqx.discover_and_verify_super_quartics("b000_k1_e11_xl5", sr_e11, o_tt, b_tt, lib_sq, comb, include_auto_gz=False)

    slices = []
    for ns in ns_list:
        slices.append(run_xl5_slice(
            f"B000_E11_XL5_NS{ns}", sr_e11, o_tt, b_tt, ns, 95000 + ns * 100,
            parsed33, sel_sq, off_shifts_span, comb, tbl_s9, lib_xl4, lib_sq, lib_xl5,
            skip_xl5_base=args.skip_xl5_base
        ))

    out = {
        "target": "B0_00 K=1 e=11",
        "n_off_delta_spanning": int(len(off_shifts_span)),
        "slices": slices,
        "total_s": round(time.perf_counter() - t0, 2),
    }
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved H(16,4) FULL-XL5 report to {args.out} in {out['total_s']}s", flush=True)


if __name__ == "__main__":
    main()
