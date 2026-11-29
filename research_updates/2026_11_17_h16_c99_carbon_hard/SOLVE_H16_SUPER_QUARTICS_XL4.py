#!/usr/bin/env python3
"""
SOLVE_H16_SUPER_QUARTICS_XL4.py

Ultra-fast C/OpenMP FULL-XL4 novelty & degree-drop engine testing the 3 new exact degree-4
families alongside Claude's 2-adic tower quartics across B0_00 K=1 e=11, B0_00 e=0, and B1_11 e=1 S11:
  1. Universal Carlet-Guillot CG13 + CG14 + CG15 + CG16 (35 + 8 + 1 + 1 = 45 exact quartics).
  2. AC_f(z, z) D8 leading bits (35 shifts) + in-Delta W_f(z, z) leading bits (b < 8).
  3. NEW k = 3 Bi-Dual A_5 Subspace Divisibility:
       ((sum_{w in A_5} M[w, alpha]) >> 5) & 1 == 0  (56 coord + 64 non-coord A_5 x 36 C8-reps).

Mandatory Zero-Trust Guarantees:
  1. Maiorana-McFarland degree-4 bent function f(xL, xR) = <xL, xR> ^ (xR&0x0F==0x0F) ^
     (xR&0x36==0x36) ^ (xR&0xE8==0xE8): asserts 0 nonzero values across ALL CG13..16, ALL AC_D8,
     ALL W_D8 (b<8), and ALL 4,320 A_5 equations!
  2. 16-cube 5th-diff == 0 verification on every included equation before XL4 insertion.
  3. On every slice, restricted degree-4 ANF (from C Mobius B4) vs direct C truth-table evaluation
     on 8 random slice points u: asserts 0 mismatches!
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
TORRE_B000_DIR = WORK_DIR / "b000_torre_inj"
TORRE_B111_DIR = WORK_DIR / "b111_torre_inj"
sys.path.insert(0, str(WORK_DIR))

import DIAGNOSE_V2_STRUCTURE as diag_v2
import SOLVE_B09_DUAL_S_ELIM as b09
import SOLVE_STEP9_8BRANCH_CUBIC_DROP as s9
import SOLVE_STEP10_CARLET_GUILLOT_NNF as s10
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_B000_K1_CASCADE as k1c
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import SOLVE_B111_TORRE_2ADICA as storre
import SOLVE_B111_S11_XL4_PROTO as xl4p
import SOLVE_B000_K1_XL4_33QUARTICS as b000_q33


C_SUPER_Q_SRC = r"""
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

static inline void fwht8_i32(int32_t *a) {
    for (int len = 1; len < 256; len <<= 1) {
        int step = len << 1;
        for (int i = 0; i < 256; i += step) {
            for (int j = 0; j < len; j++) {
                int32_t u = a[i + j];
                int32_t v = a[i + j + len];
                a[i + j] = u + v;
                a[i + j + len] = u - v;
            }
        }
    }
}

// Evaluate ONE packed 65536-bit truth table tt[1024] into raw outputs:
//   - cg_bits[n_cg]         : (nnf[cg_masks[k]] >> 3) & 1
//   - w_d8_raw[n_c8]        : W_f(z | (z<<8)) for z in c8_reps[0..n_c8-1]
//   - ac_d8_raw[n_c8_nz]    : AC_f(z | (z<<8)) for z in c8_reps_nz[0..n_c8_nz-1]
//   - gz_raw[n_c8_nz]       : M[z, 0] for z in c8_reps_nz[0..n_c8_nz-1]
//   - a5_bits[n_a5_sel]     : ((sum_{w in A_5[flat]} M[w, alpha]) >> 5) & 1
static void eval_one_tt_raw(
    const uint64_t *tt,
    int n_cg, const int *cg_masks,
    int n_c8, const int *c8_reps,
    int n_c8_nz, const int *c8_reps_nz,
    const uint8_t *flats_w,     // (n_flats * 32)
    int n_a5_sel, const int *a5_flat_id, const int *a5_alpha_val,
    uint8_t *cg_bits_out,
    int32_t *w_d8_out,
    int32_t *ac_d8_out,
    int32_t *gz_out,
    uint8_t *a5_bits_out,
    int32_t *nnf,               // scratch [65536]
    int32_t *W,                 // scratch [65536]
    int64_t *A,                 // scratch [65536]
    int32_t *M                  // scratch [65536] = 256 x 256
) {
    // 1. Unpack tt -> nnf (0/1) and W (1/-1)
    for (int w = 0; w < 1024; w++) {
        uint64_t bits = tt[w];
        int base = w << 6;
        for (int b = 0; b < 64; b++) {
            int32_t f = (int32_t)((bits >> b) & 1ULL);
            nnf[base + b] = f;
            W[base + b] = 1 - 2 * f;
        }
    }

    // 2. 16-bit integer NNF Mobius -> CG13..16
    for (int bit = 0; bit < 16; bit++) {
        int step = 1 << bit;
        int stride = step << 1;
        for (int i = 0; i < 65536; i += stride) {
            for (int j = 0; j < step; j++) {
                nnf[i + j + step] -= nnf[i + j];
            }
        }
    }
    for (int k = 0; k < n_cg; k++) {
        cg_bits_out[k] = (uint8_t)((nnf[cg_masks[k]] >> 3) & 1);
    }

    // 3. 16-bit FWHT -> W_f(z, z), then square + 16-bit FWHT -> AC_f(z, z)
    fwht16_i32(W);
    for (int k = 0; k < n_c8; k++) {
        int z = c8_reps[k];
        w_d8_out[k] = W[z | (z << 8)];
    }
    for (int x = 0; x < 65536; x++) {
        int64_t v = (int64_t)W[x];
        A[x] = v * v;
    }
    fwht16_i64(A);
    for (int k = 0; k < n_c8_nz; k++) {
        int z = c8_reps_nz[k];
        ac_d8_out[k] = (int32_t)(A[z | (z << 8)] >> 16);
    }

    // 4. 256 x 8-bit FWHTs: M[w, alpha] for g_w(u) = f(u | ((u^w)<<8))
    for (int w = 0; w < 256; w++) {
        int32_t *row = M + (w << 8);
        for (int u = 0; u < 256; u++) {
            int idx = u | ((u ^ w) << 8);
            int32_t f = (int32_t)((tt[idx >> 6] >> (idx & 63)) & 1ULL);
            row[u] = 1 - 2 * f;
        }
        fwht8_i32(row);
    }
    for (int k = 0; k < n_c8_nz; k++) {
        gz_out[k] = M[(c8_reps_nz[k] << 8) + 0];
    }
    for (int k = 0; k < n_a5_sel; k++) {
        const uint8_t *fw = flats_w + (size_t)a5_flat_id[k] * 32;
        int alpha = a5_alpha_val[k];
        int32_t s = 0;
        for (int j = 0; j < 32; j++) {
            s += M[((int)fw[j] << 8) + alpha];
        }
        a5_bits_out[k] = (uint8_t)((s >> 5) & 1);
    }
}

// Batch raw evaluator on N_pts explicit truth tables (tt_list: N_pts x 1024 uint64_t).
// Used for Maiorana-McFarland ZT, 384-pt discovery/selection, and 512-pt 5th-diff check!
void eval_super_quartics_raw_batch_c(
    int N_pts,
    const uint64_t *tt_list,
    int n_cg, const int *cg_masks,
    int n_c8, const int *c8_reps,
    int n_c8_nz, const int *c8_reps_nz,
    const uint8_t *flats_w,
    int n_a5_sel, const int *a5_flat_id, const int *a5_alpha_val,
    uint8_t *cg_out,        // (N_pts * n_cg)
    int32_t *w_d8_out,      // (N_pts * n_c8)
    int32_t *ac_d8_out,     // (N_pts * n_c8_nz)
    int32_t *gz_out,        // (N_pts * n_c8_nz)
    uint8_t *a5_out         // (N_pts * n_a5_sel)
) {
    #pragma omp parallel
    {
        int32_t *nnf = (int32_t *)malloc(65536 * sizeof(int32_t));
        int32_t *W   = (int32_t *)malloc(65536 * sizeof(int32_t));
        int64_t *A   = (int64_t *)malloc(65536 * sizeof(int64_t));
        int32_t *M   = (int32_t *)malloc(65536 * sizeof(int32_t));

        #pragma omp for schedule(static)
        for (int p = 0; p < N_pts; p++) {
            eval_one_tt_raw(
                tt_list + (size_t)p * 1024,
                n_cg, cg_masks, n_c8, c8_reps, n_c8_nz, c8_reps_nz,
                flats_w, n_a5_sel, a5_flat_id, a5_alpha_val,
                cg_out + (size_t)p * n_cg,
                w_d8_out + (size_t)p * n_c8,
                ac_d8_out + (size_t)p * n_c8_nz,
                gz_out + (size_t)p * n_c8_nz,
                a5_out + (size_t)p * n_a5_sel,
                nnf, W, A, M
            );
        }
        free(nnf); free(W); free(A); free(M);
    }
}

// Fast B4 slice evaluator: evaluates all selected equations on all N_col points of
//   tt(u) = orig_tt ^ XOR_{i: u_i=1} dir_tt[i]
// directly into eq_vals[eq_idx * N_col + p], then runs exact degree-<=4 Mobius inversion
// into out_rows[eq_idx * n_cw + word]!
// Equation layout (total n_eq = n_cg + n_ac_sel + n_w_sel + n_gz_sel + n_a5_sel):
//   [0 .. n_cg-1]                  : CG13..16
//   [+0 .. +n_ac_sel-1]            : AC_D8[ac_sel_idx[k]] >> ac_sel_bit[k]
//   [+0 .. +n_w_sel-1]             : W_D8[w_sel_idx[k]] >> w_sel_bit[k]
//   [+0 .. +n_gz_sel-1]            : G_z[gz_sel_idx[k]] >> gz_sel_bit[k]
//   [+0 .. +n_a5_sel-1]            : A_5 selected pairs
void eval_super_quartics_b4_c(
    int N_s, int N_col, int n_cw,
    const uint32_t *pt_mask,
    const int *pt_deg,
    const int *col_of_0, const int *col_of_1, const int *col_of_2, const int *col_of_3,
    const uint64_t *orig_tt,    // [1024]
    const uint64_t *dir_tt,     // [N_s * 1024]
    int n_cg, const int *cg_masks,
    int n_c8, const int *c8_reps,
    int n_c8_nz, const int *c8_reps_nz,
    int n_ac_sel, const int *ac_sel_idx, const int *ac_sel_bit,
    int n_w_sel,  const int *w_sel_idx,  const int *w_sel_bit,
    int n_gz_sel, const int *gz_sel_idx, const int *gz_sel_bit,
    const uint8_t *flats_w,
    int n_a5_sel, const int *a5_flat_id, const int *a5_alpha_val,
    uint64_t *out_rows          // [n_eq * n_cw]
) {
    int n_eq = n_cg + n_ac_sel + n_w_sel + n_gz_sel + n_a5_sel;
    if (n_eq <= 0) return;

    uint8_t *vals_all = (uint8_t *)malloc((size_t)n_eq * N_col);

    #pragma omp parallel
    {
        uint64_t *tt = (uint64_t *)malloc(1024 * sizeof(uint64_t));
        int32_t *nnf = (int32_t *)malloc(65536 * sizeof(int32_t));
        int32_t *W   = (int32_t *)malloc(65536 * sizeof(int32_t));
        int64_t *A   = (int64_t *)malloc(65536 * sizeof(int64_t));
        int32_t *M   = (int32_t *)malloc(65536 * sizeof(int32_t));

        uint8_t *cg_b = (uint8_t *)malloc((size_t)(n_cg > 0 ? n_cg : 1));
        int32_t *w_r  = (int32_t *)malloc((size_t)(n_c8 > 0 ? n_c8 : 1) * sizeof(int32_t));
        int32_t *ac_r = (int32_t *)malloc((size_t)(n_c8_nz > 0 ? n_c8_nz : 1) * sizeof(int32_t));
        int32_t *gz_r = (int32_t *)malloc((size_t)(n_c8_nz > 0 ? n_c8_nz : 1) * sizeof(int32_t));
        uint8_t *a5_b = (uint8_t *)malloc((size_t)(n_a5_sel > 0 ? n_a5_sel : 1));

        #pragma omp for schedule(static)
        for (int p = 0; p < N_col; p++) {
            memcpy(tt, orig_tt, 1024 * sizeof(uint64_t));
            uint32_t m = pt_mask[p];
            while (m) {
                int bi = __builtin_ctz(m);
                m &= m - 1;
                const uint64_t *dt = dir_tt + (size_t)bi * 1024;
                for (int w = 0; w < 1024; w++) tt[w] ^= dt[w];
            }
            eval_one_tt_raw(
                tt, n_cg, cg_masks, n_c8, c8_reps, n_c8_nz, c8_reps_nz,
                flats_w, n_a5_sel, a5_flat_id, a5_alpha_val,
                cg_b, w_r, ac_r, gz_r, a5_b, nnf, W, A, M
            );
            int off = 0;
            for (int k = 0; k < n_cg; k++, off++)
                vals_all[(size_t)off * N_col + p] = cg_b[k];
            for (int k = 0; k < n_ac_sel; k++, off++)
                vals_all[(size_t)off * N_col + p] = (uint8_t)((ac_r[ac_sel_idx[k]] >> ac_sel_bit[k]) & 1);
            for (int k = 0; k < n_w_sel; k++, off++)
                vals_all[(size_t)off * N_col + p] = (uint8_t)((w_r[w_sel_idx[k]] >> w_sel_bit[k]) & 1);
            for (int k = 0; k < n_gz_sel; k++, off++)
                vals_all[(size_t)off * N_col + p] = (uint8_t)((gz_r[gz_sel_idx[k]] >> gz_sel_bit[k]) & 1);
            for (int k = 0; k < n_a5_sel; k++, off++)
                vals_all[(size_t)off * N_col + p] = a5_b[k];
        }

        free(tt); free(nnf); free(W); free(A); free(M);
        free(cg_b); free(w_r); free(ac_r); free(gz_r); free(a5_b);
    }

    // Exact degree-<=4 Mobius inversion for every equation in parallel!
    memset(out_rows, 0, (size_t)n_eq * n_cw * sizeof(uint64_t));
    #pragma omp parallel for schedule(static)
    for (int ei = 0; ei < n_eq; ei++) {
        const uint8_t *vals = vals_all + (size_t)ei * N_col;
        uint64_t *orow = out_rows + (size_t)ei * n_cw;
        uint8_t v0 = vals[col_of_0[0]];
        if (v0) orow[col_of_0[0] >> 6] |= (1ULL << (col_of_0[0] & 63));
        for (int c = 0; c < N_col; c++) {
            int d = pt_deg[c];
            if (d == 0) continue;
            uint32_t m = pt_mask[c];
            int b[4], nb = 0;
            while (m) { int bi = __builtin_ctz(m); b[nb++] = bi; m &= m - 1; }
            uint8_t coeff = vals[c] ^ v0;
            if (d == 2) {
                coeff ^= vals[col_of_1[b[0]]] ^ vals[col_of_1[b[1]]];
            } else if (d == 3) {
                coeff ^= vals[col_of_1[b[0]]] ^ vals[col_of_1[b[1]]] ^ vals[col_of_1[b[2]]];
                coeff ^= vals[col_of_2[b[0]*N_s + b[1]]] ^ vals[col_of_2[b[0]*N_s + b[2]]] ^ vals[col_of_2[b[1]*N_s + b[2]]];
            } else if (d == 4) {
                coeff ^= vals[col_of_1[b[0]]] ^ vals[col_of_1[b[1]]] ^ vals[col_of_1[b[2]]] ^ vals[col_of_1[b[3]]];
                coeff ^= vals[col_of_2[b[0]*N_s + b[1]]] ^ vals[col_of_2[b[0]*N_s + b[2]]] ^ vals[col_of_2[b[0]*N_s + b[3]]]
                       ^ vals[col_of_2[b[1]*N_s + b[2]]] ^ vals[col_of_2[b[1]*N_s + b[3]]] ^ vals[col_of_2[b[2]*N_s + b[3]]];
                coeff ^= vals[col_of_3[(b[0]*N_s + b[1])*N_s + b[2]]]
                       ^ vals[col_of_3[(b[0]*N_s + b[1])*N_s + b[3]]]
                       ^ vals[col_of_3[(b[0]*N_s + b[2])*N_s + b[3]]]
                       ^ vals[col_of_3[(b[1]*N_s + b[2])*N_s + b[3]]];
            }
            if (coeff) orow[c >> 6] |= (1ULL << (c & 63));
        }
    }
    free(vals_all);
}
"""


def compile_super_q_kernel(tag):
    c_path = WORK_DIR / f"{tag}_sq.c"
    so_path = WORK_DIR / f"lib{tag}_sq.so"
    c_path.write_text(C_SUPER_Q_SRC, encoding="utf-8")
    subprocess.run(
        ["gcc", "-O3", "-march=native", "-fopenmp", "-shared", "-fPIC", str(c_path), "-o", str(so_path)],
        check=True,
    )
    lib = ctypes.CDLL(str(so_path))
    lib.eval_super_quartics_raw_batch_c.argtypes = [
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint8),
        ctypes.POINTER(ctypes.c_int32),
        ctypes.POINTER(ctypes.c_int32),
        ctypes.POINTER(ctypes.c_int32),
        ctypes.POINTER(ctypes.c_uint8),
    ]
    lib.eval_super_quartics_b4_c.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint64),
    ]
    return lib


def build_combinatorial_tables():
    """Build C16 CG13..16 masks (45), C8 reps (36 / 35 nz), and 120 A_5 flats (56 coord + 64 non-coord)."""
    cg_masks = []
    for w in (13, 14, 15, 16):
        cg_masks.extend(s10.subset_orbits(w))
    assert len(cg_masks) == 45, f"Expected 45 CG13..16 orbits, got {len(cg_masks)}"

    rot8 = lambda z, s: ((z << s) | (z >> (8 - s))) & 0xFF
    c8_reps = sorted({min(rot8(z, s) for s in range(8)) for z in range(256)})
    c8_reps_nz = [z for z in c8_reps if z != 0]
    assert len(c8_reps) == 36 and len(c8_reps_nz) == 35

    # 56 coordinate A_5 flats: fix 3 coordinates to 0
    flats = []
    for i in range(8):
        for j in range(i + 1, 8):
            for k in range(j + 1, 8):
                pts = [w for w in range(256) if ((w >> i) & 1) == 0 and ((w >> j) & 1) == 0 and ((w >> k) & 1) == 0]
                assert len(pts) == 32
                flats.append(pts)
    assert len(flats) == 56

    # 64 deterministic non-coordinate A_5 flats
    rng = random.Random(20261129)
    seen_flats = {tuple(f) for f in flats}
    while len(flats) < 120:
        ms = []
        pivs = {}
        while len(ms) < 3:
            m = rng.randrange(1, 256)
            v = m
            while v:
                b = v.bit_length() - 1
                if b in pivs:
                    v ^= pivs[b]
                else:
                    pivs[b] = v
                    ms.append(m)
                    break
        if all(m.bit_count() == 1 for m in ms):
            continue
        s0, s1, s2 = rng.getrandbits(1), rng.getrandbits(1), rng.getrandbits(1)
        pts = [
            w for w in range(256)
            if ((w & ms[0]).bit_count() & 1) == s0
            and ((w & ms[1]).bit_count() & 1) == s1
            and ((w & ms[2]).bit_count() & 1) == s2
        ]
        assert len(pts) == 32
        tpts = tuple(pts)
        if tpts not in seen_flats:
            seen_flats.add(tpts)
            flats.append(pts)
    assert len(flats) == 120

    flats_w = np.array(flats, dtype=np.uint8).reshape(-1)
    all_a5_flat = np.array([fi for fi in range(120) for _ in range(36)], dtype=np.int32)
    all_a5_alpha = np.array([c8_reps[ai] for _ in range(120) for ai in range(36)], dtype=np.int32)

    return {
        "cg_masks": np.array(cg_masks, dtype=np.int32),
        "c8_reps": np.array(c8_reps, dtype=np.int32),
        "c8_reps_nz": np.array(c8_reps_nz, dtype=np.int32),
        "flats_w": flats_w,
        "all_a5_flat": all_a5_flat,
        "all_a5_alpha": all_a5_alpha,
    }


def pack_tt_u8_to_u64(tt_u8):
    """Pack a length-65536 uint8 (0/1) array into 1024 uint64_t words (bit x -> word x>>6, bit x&63)."""
    bits = np.asarray(tt_u8, dtype=np.uint8).reshape(1024, 64)
    weights = (np.uint64(1) << np.arange(64, dtype=np.uint64))
    return np.bitwise_or.reduce(bits.astype(np.uint64) * weights, axis=1)


def zt_check_maiorana_mcfarland(lib_sq, comb):
    """Mandatory ZT #1: verify 0 nonzero values on real deg-4 Maiorana-McFarland bent function."""
    X = np.arange(65536, dtype=np.uint32)
    xL = X & 0xFF
    xR = X >> 8
    # <xL, xR> mod 2
    dot = np.zeros(65536, dtype=np.uint8)
    prod = xL & xR
    for b in range(8):
        dot ^= ((prod >> b) & 1).astype(np.uint8)
    f = dot ^ ((xR & 0x0F) == 0x0F).astype(np.uint8) ^ ((xR & 0x36) == 0x36).astype(np.uint8) ^ ((xR & 0xE8) == 0xE8).astype(np.uint8)
    tt_p = np.ascontiguousarray(pack_tt_u8_to_u64(f), dtype=np.uint64)

    n_cg = len(comb["cg_masks"])
    n_c8 = len(comb["c8_reps"])
    n_c8_nz = len(comb["c8_reps_nz"])
    n_a5 = len(comb["all_a5_flat"])

    cg_out = np.zeros(n_cg, dtype=np.uint8)
    w_out = np.zeros(n_c8, dtype=np.int32)
    ac_out = np.zeros(n_c8_nz, dtype=np.int32)
    gz_out = np.zeros(n_c8_nz, dtype=np.int32)
    a5_out = np.zeros(n_a5, dtype=np.uint8)

    lib_sq.eval_super_quartics_raw_batch_c(
        1, tt_p.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        n_cg, comb["cg_masks"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        n_c8, comb["c8_reps"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        n_c8_nz, comb["c8_reps_nz"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        n_a5, comb["all_a5_flat"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        comb["all_a5_alpha"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        cg_out.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        w_out.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        ac_out.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        gz_out.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        a5_out.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
    )
    nz_cg = int(np.count_nonzero(cg_out))
    nz_ac = int(np.count_nonzero(ac_out))
    nz_w_lt8 = int(np.count_nonzero(w_out & 0xFF))
    nz_a5 = int(np.count_nonzero(a5_out))
    print(f"  [ZT #1 MAIORANA-MCFARLAND] nz_cg={nz_cg}/45, nz_ac={nz_ac}/35, nz_w_lt8={nz_w_lt8}/36, nz_a5={nz_a5}/4320", flush=True)
    assert nz_cg == 0 and nz_ac == 0 and nz_w_lt8 == 0 and nz_a5 == 0, (
        f"CRITICAL ZT #1 FAIL: cg={nz_cg}, ac={nz_ac}, w={nz_w_lt8}, a5={nz_a5}"
    )
    return {"nz_cg": nz_cg, "nz_ac": nz_ac, "nz_w_lt8": nz_w_lt8, "nz_a5": nz_a5}


def gf2_select_indep_rows(bit_mat_u8):
    """Select minimal linearly independent spanning subset of rows from (n_rows, n_cols) uint8 matrix."""
    n_rows, n_cols = bit_mat_u8.shape
    pivs = {}
    selected = []
    for r in range(n_rows):
        # Pack row bits into Python int
        row_bits = 0
        nz = np.flatnonzero(bit_mat_u8[r])
        for c in nz:
            row_bits |= (1 << int(c))
        if row_bits == 0:
            continue
        v = row_bits
        while v:
            b = v.bit_length() - 1
            if b in pivs:
                v ^= pivs[b]
            else:
                pivs[b] = v
                selected.append(r)
                break
    return selected


def discover_and_verify_super_quartics(target_name, sr_state, o_tt_111, b_tt_111, lib_sq, comb, include_auto_gz=False):
    """
    1. Evaluate all candidates on 384 random points of sr_state's affine fiber.
    2. Auto-detect AC_D8 leading bits, W_D8 leading bits (<8), optional G_z bits, and minimal spanning A_5 subset.
    3. Verify 16-cube 5th-diff == 0 for EVERY SINGLE selected equation (512 points in 1 C/OpenMP call).
    """
    t0 = time.perf_counter()
    lin_pivs = sr_state["_lin_pivs"]
    f_act = sorted(i for i in range(111) if i not in lin_pivs)
    orig_u8, basis_u8, _, _ = s60c.build_affine_tt_basis(o_tt_111, b_tt_111, lin_pivs, f_act)
    orig_p = pack_tt_u8_to_u64(orig_u8)
    basis_p = np.vstack([pack_tt_u8_to_u64(basis_u8[i]) for i in range(len(f_act))])
    dim_f = len(f_act)

    rng = random.Random(70001 + sum(ord(c) for c in target_name))
    n_cg = len(comb["cg_masks"])
    n_c8 = len(comb["c8_reps"])
    n_c8_nz = len(comb["c8_reps_nz"])
    n_a5_all = len(comb["all_a5_flat"])

    # --- Step 1: 384 random fiber points ---
    N_disc = 384
    tt_disc = np.empty((N_disc, 1024), dtype=np.uint64)
    for p in range(N_disc):
        t = orig_p.copy()
        for i in range(dim_f):
            if rng.getrandbits(1):
                t ^= basis_p[i]
        tt_disc[p] = t

    cg_d = np.zeros((N_disc, n_cg), dtype=np.uint8)
    w_d = np.zeros((N_disc, n_c8), dtype=np.int32)
    ac_d = np.zeros((N_disc, n_c8_nz), dtype=np.int32)
    gz_d = np.zeros((N_disc, n_c8_nz), dtype=np.int32)
    a5_d = np.zeros((N_disc, n_a5_all), dtype=np.uint8)

    lib_sq.eval_super_quartics_raw_batch_c(
        N_disc, tt_disc.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        n_cg, comb["cg_masks"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        n_c8, comb["c8_reps"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        n_c8_nz, comb["c8_reps_nz"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        n_a5_all, comb["all_a5_flat"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        comb["all_a5_alpha"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        cg_d.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        w_d.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        ac_d.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        gz_d.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        a5_d.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
    )

    # Candidate leading bits for AC_D8, W_D8 (<8), and optional G_z
    ac_cands = []
    for k in range(n_c8_nz):
        vals = ac_d[:, k]
        for b in range(16):
            if np.any((vals >> b) & 1):
                ac_cands.append((k, b))
                break

    w_cands = []
    for k in range(n_c8):
        vals = w_d[:, k]
        for b in range(8):
            if np.any((vals >> b) & 1):
                w_cands.append((k, b))
                break

    gz_cands = []
    if include_auto_gz:
        for k in range(n_c8_nz):
            vals = gz_d[:, k]
            for b in (4, 5, 6):
                if np.any((vals >> b) & 1):
                    gz_cands.append((k, b))

    # Minimal spanning subset of the 4,320 A_5 candidates on the 384 points
    sel_a5_raw = gf2_select_indep_rows(a5_d.T)
    a5_flat_sel = comb["all_a5_flat"][sel_a5_raw].copy()
    a5_alpha_sel = comb["all_a5_alpha"][sel_a5_raw].copy()

    # --- Step 2: 16-cube 5th-diff == 0 check (16 * 32 = 512 points) ---
    n_cubes = 16
    tt_cubes = np.empty((n_cubes * 32, 1024), dtype=np.uint64)
    for ci in range(n_cubes):
        base = orig_p.copy()
        for i in range(dim_f):
            if rng.getrandbits(1):
                base ^= basis_p[i]
        dirs = []
        for _ in range(5):
            dv = np.zeros(1024, dtype=np.uint64)
            for i in range(dim_f):
                if rng.getrandbits(1):
                    dv ^= basis_p[i]
            dirs.append(dv)
        for mask in range(32):
            pt = base.copy()
            for j in range(5):
                if (mask >> j) & 1:
                    pt ^= dirs[j]
            tt_cubes[ci * 32 + mask] = pt

    cg_c = np.zeros((n_cubes * 32, n_cg), dtype=np.uint8)
    w_c = np.zeros((n_cubes * 32, n_c8), dtype=np.int32)
    ac_c = np.zeros((n_cubes * 32, n_c8_nz), dtype=np.int32)
    gz_c = np.zeros((n_cubes * 32, n_c8_nz), dtype=np.int32)
    a5_c = np.zeros((n_cubes * 32, len(sel_a5_raw)), dtype=np.uint8)

    lib_sq.eval_super_quartics_raw_batch_c(
        n_cubes * 32, tt_cubes.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        n_cg, comb["cg_masks"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        n_c8, comb["c8_reps"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        n_c8_nz, comb["c8_reps_nz"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        len(sel_a5_raw), a5_flat_sel.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        a5_alpha_sel.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        cg_c.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        w_c.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        ac_c.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        gz_c.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        a5_c.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
    )

    def d5_is_zero(vec_512):
        arr = vec_512.reshape(n_cubes, 32)
        par = np.bitwise_xor.reduce(arr, axis=1)
        return not np.any(par)

    cg_drops = sum(1 for k in range(n_cg) if not d5_is_zero(cg_c[:, k]))
    assert cg_drops == 0, f"[{target_name}] UNEXPECTED CG13..16 d5 != 0 drops: {cg_drops}!"

    ac_kept, ac_drops = [], 0
    for k, b in ac_cands:
        if d5_is_zero(((ac_c[:, k] >> b) & 1).astype(np.uint8)):
            ac_kept.append((k, b))
        else:
            ac_drops += 1

    w_kept, w_drops = [], 0
    for k, b in w_cands:
        if d5_is_zero(((w_c[:, k] >> b) & 1).astype(np.uint8)):
            w_kept.append((k, b))
        else:
            w_drops += 1

    gz_kept, gz_drops = [], 0
    for k, b in gz_cands:
        if d5_is_zero(((gz_c[:, k] >> b) & 1).astype(np.uint8)):
            gz_kept.append((k, b))
        else:
            gz_drops += 1

    a5_kept_idx = []
    a5_drops = 0
    for k in range(len(sel_a5_raw)):
        if d5_is_zero(a5_c[:, k]):
            a5_kept_idx.append(k)
        else:
            a5_drops += 1
    assert a5_drops == 0, f"[{target_name}] UNEXPECTED A_5 d5 != 0 drops: {a5_drops}!"

    ac_bit_hist = {}
    for _, b in ac_kept:
        ac_bit_hist[str(b)] = ac_bit_hist.get(str(b), 0) + 1

    sel = {
        "ac_idx": np.array([k for k, _ in ac_kept], dtype=np.int32),
        "ac_bit": np.array([b for _, b in ac_kept], dtype=np.int32),
        "w_idx": np.array([k for k, _ in w_kept], dtype=np.int32),
        "w_bit": np.array([b for _, b in w_kept], dtype=np.int32),
        "gz_idx": np.array([k for k, _ in gz_kept], dtype=np.int32),
        "gz_bit": np.array([b for _, b in gz_kept], dtype=np.int32),
        "a5_flat": a5_flat_sel[a5_kept_idx].copy() if a5_kept_idx else np.zeros(0, dtype=np.int32),
        "a5_alpha": a5_alpha_sel[a5_kept_idx].copy() if a5_kept_idx else np.zeros(0, dtype=np.int32),
        "summary": {
            "n_cg": int(n_cg),
            "cg_d5_drops": int(cg_drops),
            "n_ac_kept": int(len(ac_kept)),
            "ac_d5_drops": int(ac_drops),
            "ac_bit_hist": ac_bit_hist,
            "n_w_kept": int(len(w_kept)),
            "w_d5_drops": int(w_drops),
            "n_gz_kept": int(len(gz_kept)),
            "gz_d5_drops": int(gz_drops),
            "n_a5_spanning": int(len(a5_kept_idx)),
            "a5_d5_drops": int(a5_drops),
            "disc_time_s": round(time.perf_counter() - t0, 2),
        },
    }
    print(f"  [{target_name} DISCOVERY+D5] {json.dumps(sel['summary'])}", flush=True)
    return sel


def run_super_xl4_slice(tag, sr_state, o_tt_111, b_tt_111, N_s_req, seed, sel, comb, tbl, lib_xl4, lib_sq, tower_builder=None):
    """
    Run full incremental XL4 novelty & degree-drop test on a random affine slice of dimension N_s:
      1. XL4_base
      2. + Claude_tower (optional callback returning list of ANF rows + ZT check)
      3. + CG13..16 (45)
      4. + AC_D8 + W_D8 (+ auto G_z if present)
      5. + k=3 Bi-Dual A_5 (all spanning coord + non-coord)
      6. Up to 3 rounds of XL4 feedback from ANY deg<=3 drops!
    """
    t0 = time.perf_counter()
    rng = random.Random(seed)
    N_s, x_const, dir_x = xl4p.build_random_slice(sr_state, N_s_req, rng)
    deg4_tbl = xl4p.build_deg4_col_tables(N_s)
    N_col, n_cw = deg4_tbl["N_col"], deg4_tbl["n_cw"]
    pt_deg = deg4_tbl["pt_deg"]
    mul_col = deg4_tbl["mul_col"]

    # Build packed 65536-bit orig_tt and dir_tt[N_s] for this slice
    o_p = pack_tt_u8_to_u64(o_tt_111)
    b_p = np.vstack([pack_tt_u8_to_u64(b_tt_111[v]) for v in range(111)])

    def x111_to_tt_packed(x_int, include_orig=True):
        t = o_p.copy() if include_orig else np.zeros(1024, dtype=np.uint64)
        tmp = x_int
        while tmp:
            lb = tmp & -tmp
            t ^= b_p[lb.bit_length() - 1]
            tmp ^= lb
        return t

    slice_orig_tt = np.ascontiguousarray(x111_to_tt_packed(x_const, True), dtype=np.uint64)
    slice_dir_tt = np.ascontiguousarray(np.vstack([x111_to_tt_packed(dx, False) for dx in dir_x]), dtype=np.uint64)

    # 1. Restrict quads & cubics from sr_state to S in C/OpenMP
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

    # 2. Evaluate ALL super-quartics directly on B4 via C/OpenMP!
    t_sq = time.perf_counter()
    n_cg = len(comb["cg_masks"])
    n_ac = len(sel["ac_idx"])
    n_w = len(sel["w_idx"])
    n_gz = len(sel["gz_idx"])
    n_a5 = len(sel["a5_flat"])
    n_sq_tot = n_cg + n_ac + n_w + n_gz + n_a5
    sq_mat = np.zeros((max(1, n_sq_tot), n_cw), dtype=np.uint64)

    def ptr_i32(arr):
        return arr.ctypes.data_as(ctypes.POINTER(ctypes.c_int)) if len(arr) > 0 else ctypes.POINTER(ctypes.c_int)()

    lib_sq.eval_super_quartics_b4_c(
        N_s, N_col, n_cw,
        deg4_tbl["pt_mask"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
        deg4_tbl["pt_deg"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_0"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_1"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_2"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_3"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        slice_orig_tt.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        slice_dir_tt.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        n_cg, ptr_i32(comb["cg_masks"]),
        len(comb["c8_reps"]), ptr_i32(comb["c8_reps"]),
        len(comb["c8_reps_nz"]), ptr_i32(comb["c8_reps_nz"]),
        n_ac, ptr_i32(sel["ac_idx"]), ptr_i32(sel["ac_bit"]),
        n_w, ptr_i32(sel["w_idx"]), ptr_i32(sel["w_bit"]),
        n_gz, ptr_i32(sel["gz_idx"]), ptr_i32(sel["gz_bit"]),
        comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        n_a5, ptr_i32(sel["a5_flat"]), ptr_i32(sel["a5_alpha"]),
        sq_mat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
    )
    dt_sq = time.perf_counter() - t_sq

    # 3. MANDATORY ZT #2: Verify EVERY super-quartic ANF row vs direct C truth-table eval on 8 random u pts!
    n_zt = 8
    test_us = [rng.getrandbits(N_s) for _ in range(n_zt)]
    tt_zt = np.empty((n_zt, 1024), dtype=np.uint64)
    for pi, um in enumerate(test_us):
        t = slice_orig_tt.copy()
        for i in range(N_s):
            if (um >> i) & 1:
                t ^= slice_dir_tt[i]
        tt_zt[pi] = t

    cg_z = np.zeros((n_zt, n_cg), dtype=np.uint8)
    w_z = np.zeros((n_zt, len(comb["c8_reps"])), dtype=np.int32)
    ac_z = np.zeros((n_zt, len(comb["c8_reps_nz"])), dtype=np.int32)
    gz_z = np.zeros((n_zt, len(comb["c8_reps_nz"])), dtype=np.int32)
    a5_z = np.zeros((n_zt, max(1, n_a5)), dtype=np.uint8)

    lib_sq.eval_super_quartics_raw_batch_c(
        n_zt, tt_zt.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        n_cg, ptr_i32(comb["cg_masks"]),
        len(comb["c8_reps"]), ptr_i32(comb["c8_reps"]),
        len(comb["c8_reps_nz"]), ptr_i32(comb["c8_reps_nz"]),
        comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        n_a5, ptr_i32(sel["a5_flat"]), ptr_i32(sel["a5_alpha"]),
        cg_z.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        w_z.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        ac_z.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        gz_z.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        a5_z.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
    )

    zt_mis = 0
    for pi, um in enumerate(test_us):
        off = 0
        for k in range(n_cg):
            if xl4p.eval_anf_row_at_u(sq_mat[off], um, deg4_tbl) != int(cg_z[pi, k]):
                zt_mis += 1
            off += 1
        for k in range(n_ac):
            exp_v = int((ac_z[pi, sel["ac_idx"][k]] >> sel["ac_bit"][k]) & 1)
            if xl4p.eval_anf_row_at_u(sq_mat[off], um, deg4_tbl) != exp_v:
                zt_mis += 1
            off += 1
        for k in range(n_w):
            exp_v = int((w_z[pi, sel["w_idx"][k]] >> sel["w_bit"][k]) & 1)
            if xl4p.eval_anf_row_at_u(sq_mat[off], um, deg4_tbl) != exp_v:
                zt_mis += 1
            off += 1
        for k in range(n_gz):
            exp_v = int((gz_z[pi, sel["gz_idx"][k]] >> sel["gz_bit"][k]) & 1)
            if xl4p.eval_anf_row_at_u(sq_mat[off], um, deg4_tbl) != exp_v:
                zt_mis += 1
            off += 1
        for k in range(n_a5):
            if xl4p.eval_anf_row_at_u(sq_mat[off], um, deg4_tbl) != int(a5_z[pi, k]):
                zt_mis += 1
            off += 1
    assert zt_mis == 0, f"[{tag}] CRITICAL ZT #2 FAIL: super-quartic ANF mismatches={zt_mis}!"

    # Split sq_mat into families
    off = 0
    cg_rows = [sq_mat[off + k] for k in range(n_cg)]; off += n_cg
    ac_rows = [sq_mat[off + k] for k in range(n_ac)]; off += n_ac
    w_rows = [sq_mat[off + k] for k in range(n_w)]; off += n_w
    gz_rows = [sq_mat[off + k] for k in range(n_gz)]; off += n_gz
    a5_rows = [sq_mat[off + k] for k in range(n_a5)]; off += n_a5

    # Optional Claude tower rows (compact y_j polynomials)
    tower_rows = []
    if tower_builder is not None:
        tower_rows = tower_builder(x_const, dir_x, deg4_tbl, test_us)
    elif gz_rows:
        tower_rows = gz_rows

    # 4. Echelon helpers & FULL XL4_base
    t_xl = time.perf_counter()
    piv_buf = np.zeros((N_col, n_cw), dtype=np.uint64)
    piv_row_idx = np.full(N_col, -1, dtype=np.int32)
    n_pivs = ctypes.c_int(0)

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

    def mul_row(src_row, var_i):
        dst = np.zeros(n_cw, dtype=np.uint64)
        lib_xl4.mul_anf_row_by_var(
            N_col, n_cw,
            src_row.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            mul_col[var_i].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            dst.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        )
        return dst

    def count_by_deg(cols):
        d = {4: 0, 3: 0, 2: 0, 1: 0, 0: 0}
        for c in cols:
            d[int(pt_deg[c])] += 1
        return d

    def is_unsat():
        return bool(piv_row_idx[N_col - 1] >= 0)

    # Stage 1: XL4_base
    base_cols = []
    base_cols.extend(insert_rows(q_rows))
    uq_rows = [mul_row(qr, i) for qr in q_rows for i in range(N_s)]
    base_cols.extend(insert_rows(uq_rows))
    for i in range(N_s):
        batch = []
        for qi in range(len(q_rows)):
            uqr = uq_rows[qi * N_s + i]
            for j in range(i + 1, N_s):
                batch.append(mul_row(uqr, j))
        base_cols.extend(insert_rows(batch))
    base_cols.extend(insert_rows(c_rows))
    for i in range(N_s):
        base_cols.extend(insert_rows([mul_row(cr, i) for cr in c_rows]))

    base_rank = int(n_pivs.value)
    base_by_deg = count_by_deg(base_cols)
    base_unsat = is_unsat()
    dt_base = time.perf_counter() - t_xl

    # Incremental stages 2..5 (with exact drop_names logging for deg<=3 pivots!)
    ac_names = [f"AC_0x{int(comb['c8_reps_nz'][sel['ac_idx'][k]]):02x}_b{int(sel['ac_bit'][k])}" for k in range(n_ac)]
    w_names = [f"W_0x{int(comb['c8_reps'][sel['w_idx'][k]]):02x}_b{int(sel['w_bit'][k])}" for k in range(n_w)]
    acw_names = ac_names + w_names

    def run_stage(rows, names=None):
        if names is None:
            nc = insert_rows(rows)
            return nc, {"n_in": int(len(rows)), "new_rank": int(len(nc)), "new_by_deg": count_by_deg(nc), "unsat": is_unsat()}
        nc_all = []
        drop_names = []
        for nm, r in zip(names, rows):
            nc = insert_rows([r])
            if nc:
                c = nc[0]
                nc_all.append(c)
                if int(pt_deg[c]) <= 3:
                    drop_names.append({"name": nm, "piv_deg": int(pt_deg[c]), "piv_col": int(c)})
        return nc_all, {
            "n_in": int(len(rows)),
            "new_rank": int(len(nc_all)),
            "new_by_deg": count_by_deg(nc_all),
            "drop_names": drop_names,
            "unsat": is_unsat(),
        }

    c_tw, st_tower = run_stage(tower_rows)
    c_cg, st_cg = run_stage(cg_rows)
    c_acw, st_acw = run_stage(ac_rows + w_rows, names=acw_names)
    c_a5, st_a5 = run_stage(a5_rows)

    all_new_q_cols = c_tw + c_cg + c_acw + c_a5

    # Stage 6: Up to 3 rounds of FULL XL4 feedback from ANY deg<=3 drops!
    def run_fb_round(seed_cols):
        new_all = []
        drops = [c for c in seed_cols if 1 <= int(pt_deg[c]) <= 3]
        if not drops or is_unsat():
            return len(drops), new_all
        for c in drops:
            if is_unsat():
                break
            d = int(pt_deg[c])
            prow = piv_buf[piv_row_idx[c]]
            u1_rows = [mul_row(prow, i) for i in range(N_s)]
            new_all.extend(insert_rows(u1_rows))
            if d == 3 or is_unsat():
                continue
            u2_by_i = []
            for i in range(N_s):
                if is_unsat():
                    break
                b2 = [mul_row(u1_rows[i], j) for j in range(i + 1, N_s)]
                new_all.extend(insert_rows(b2))
                if d == 1:
                    u2_by_i.append((i, b2))
            if d == 2 or is_unsat():
                continue
            for i, b2 in u2_by_i:
                if is_unsat():
                    break
                for idx_j, j in enumerate(range(i + 1, N_s)):
                    if is_unsat():
                        break
                    b3 = [mul_row(b2[idx_j], k) for k in range(j + 1, N_s)]
                    if b3:
                        new_all.extend(insert_rows(b3))
        return len(drops), new_all

    fb_rounds = []
    cur_seeds = all_new_q_cols
    for r_idx in range(1, 4):
        n_sd, fb_cols = run_fb_round(cur_seeds)
        fb_rounds.append({
            "round": r_idx,
            "n_drop_seeds": int(n_sd),
            "new_rank": int(len(fb_cols)),
            "new_by_deg": count_by_deg(fb_cols),
            "unsat": is_unsat(),
        })
        cur_seeds = fb_cols
        if not fb_cols or is_unsat():
            break

    final_unsat = is_unsat()
    res = {
        "tag": tag,
        "N_s": int(N_s),
        "N_col": int(N_col),
        "underdet_gap": int(N_col - base_rank),
        "input_state": {"dim": int(111 - len(sr_state["_lin_pivs"])), "quads": int(n_q_in), "cubs": int(n_c_in)},
        "zt_slice_anf_mismatches": int(zt_mis),
        "sq_eval_b4_s": round(dt_sq, 2),
        "xl4_base": {"rank": base_rank, "by_deg": base_by_deg, "unsat": base_unsat, "time_s": round(dt_base, 2)},
        "stage2_claude_tower": st_tower,
        "stage3_cg13_16": st_cg,
        "stage4_ac_w_d8": st_acw,
        "stage5_a5_bidual": st_a5,
        "total_new_quartics_mod_xl4": int(len(all_new_q_cols)),
        "fb_rounds": fb_rounds,
        "final_rank": int(n_pivs.value),
        "final_unsat": final_unsat,
        "total_s": round(time.perf_counter() - t0, 2),
    }
    print(
        f"  [{tag}] N_s={N_s} base={base_rank}/{N_col} (gap={N_col-base_rank}) | "
        f"+tw={st_tower['new_rank']} +CG={st_cg['new_rank']} +AC/W={st_acw['new_rank']} +A5={st_a5['new_rank']} "
        f"(TOT=+{len(all_new_q_cols)}) | fb={[r['new_rank'] for r in fb_rounds]} | "
        f"unsat={final_unsat} (sq={res['sq_eval_b4_s']}s, tot={res['total_s']}s)",
        flush=True,
    )
    return res


def setup_b000_shared(tag):
    """Setup B0_00 shared algebraic structures once for both K=1 (e=11) and K=0 (e=0)."""
    lib_diag, lib9, lib_cg, lib_d8 = k1c.compile_kernels(tag)
    orbits = diag_v2.build_orbits_116()
    a14_forms = k1c.build_a14_layer_forms(orbits)
    k_mask = sum(1 << j for j in diag_v2.K_INDICES)

    mon_to_orb_arr = (ctypes.c_int16 * 65536)(*([-1] * 65536))
    for j, orb in enumerate(orbits):
        for m in orb:
            mon_to_orb_arr[m] = j
    reps12, reps11 = s10.subset_orbits(12), s10.subset_orbits(11)
    v6_list = diag_v2.all_v6_orbits()
    _, u8_size8, nonzero_z = diag_v2.build_c8_orbits()
    M_rows = []
    for rep_z, _ in nonzero_z:
        row_mask = 0
        for m_idx, (_, u_orb) in enumerate(u8_size8):
            s = sum(1 if ((u & rep_z).bit_count() & 1) == 0 else -1 for u in u_orb)
            if (s // 2) & 1:
                row_mask |= (1 << m_idx)
        M_rows.append(row_mask)
    fiber_meta = (nonzero_z, diag_v2.gf2_nullspace_left(M_rows))

    pair_idx, all_pairs = {}, []
    for v in range(256):
        for w in range(v + 1, 256):
            pair_idx[(v, w)] = len(all_pairs)
            all_pairs.append(v | (w << 8))
    seen_x = bytearray(65536)
    rot4_reps, rep_of_x = [], [-1] * 65536
    for x in range(65536):
        if (x & 0xFF) == (x >> 8) or seen_x[x]:
            continue
        r_idx = len(rot4_reps)
        rot4_reps.append(x)
        for y in (x, diag_v2.rot16(x, 4), diag_v2.rot16(x, 8), diag_v2.rot16(x, 12)):
            seen_x[y] = 1
            rep_of_x[y] = r_idx

    coset_0xf_reps = []
    vis16 = bytearray(65536)
    for x in range(65536):
        if vis16[x]:
            continue
        cur, mem = x, []
        while not vis16[cur]:
            vis16[cur] = 1
            mem.append(cur)
            cur = diag_v2.rot16(cur)
        if len(mem) == 16:
            vnib = (x & 0xF) ^ ((x >> 4) & 0xF) ^ ((x >> 8) & 0xF) ^ ((x >> 12) & 0xF)
            if vnib == 0xF:
                coset_0xf_reps.append(mem[0])

    X = np.arange(65536, dtype=np.uint16)
    orb_tts = [bytearray(65536) for _ in range(116)]
    orb_tt_np = np.zeros((116, 65536), dtype=np.uint8)
    orb_diag, orb_pair, orb_r4, orb_0xf_parity = [0] * 116, [0] * 116, [0] * 116, [0] * 116
    for j, orb in enumerate(orbits):
        acc = np.zeros(65536, dtype=np.uint8)
        for m in orb:
            acc ^= ((X & m) == m).astype(np.uint8)
        orb_tt_np[j] = acc
        tt = bytearray(acc.tolist())
        orb_tts[j] = tt
        orb_diag[j] = sum((1 << v) for v in range(256) if tt[v | (v << 8)])
        orb_pair[j] = sum((1 << k) for k, x in enumerate(all_pairs) if tt[x])
        orb_r4[j] = sum((1 << k) for k, x in enumerate(rot4_reps) if tt[x])
        orb_0xf_parity[j] = sum(tt[x] for x in coset_0xf_reps) & 1
    chi_r4 = sum((1 << k) for k, x in enumerate(rot4_reps) if x.bit_count() & 1)
    rot4_data = (pair_idx, orb_diag, orb_pair, orb_r4, chi_r4, rep_of_x, orb_0xf_parity, lambda j, x: orb_tts[j][x])

    layers, c0x0 = s9.build_cyclotomic_layers()
    tbl = s9.build_col_tables(111)
    free111, origin111, cb111 = b09.build_pure_111_basis(0, 0, 0)
    n, n_cw = tbl["n"], tbl["n_col_words"]

    indep_forms = []
    piv_tmp = {}
    for fm in a14_forms:
        xm = sum((1 << i) for i, cdir in enumerate(cb111) if (cdir & fm).bit_count() & 1)
        if not xm:
            continue
        v = xm
        while v:
            b = v.bit_length() - 1
            if b in piv_tmp:
                v ^= piv_tmp[b]
            else:
                piv_tmp[b] = v
                indep_forms.append((fm, xm))
                break
    assert len(indep_forms) == 7

    o_tt_111 = np.zeros(65536, dtype=np.uint8)
    tmp = origin111
    while tmp:
        lb = tmp & -tmp
        o_tt_111 ^= orb_tt_np[lb.bit_length() - 1]
        tmp ^= lb

    b_tt_111 = np.zeros((111, 65536), dtype=np.uint8)
    for i, m in enumerate(cb111):
        tmp = m
        while tmp:
            lb = tmp & -tmp
            b_tt_111[i] ^= orb_tt_np[lb.bit_length() - 1]
            tmp ^= lb

    seen_a, d8_specs = set(), []
    for a in range(1, 256):
        if a in seen_a:
            continue
        orb_a = [((a << sh) | (a >> (8 - sh))) & 0xFF for sh in range(8)]
        seen_a.update(orb_a)
        olen = len(set(orb_a))
        d8_specs.append((a, 3))
        if olen == 4:
            d8_specs.append((a, 4))
        elif olen == 2:
            d8_specs.append((a, 5))
        elif olen == 1:
            d8_specs.append((a, 6))

    d8_buf = (ctypes.c_uint64 * (len(d8_specs) * n_cw))()
    for idx_d, (a, sb) in enumerate(d8_specs):
        pts = np.array([v | ((v ^ a) << 8) for v in range(256)], dtype=np.uint16)
        b_words = (ctypes.c_uint64 * (111 * 4))()
        for i in range(111):
            bits = b_tt_111[i, pts]
            for w in range(4):
                val = 0
                for b in range(64):
                    if bits[w * 64 + b]:
                        val |= (1 << b)
                b_words[i * 4 + w] = val
        rptr = ctypes.cast(ctypes.byref(d8_buf, idx_d * n_cw * 8), ctypes.POINTER(ctypes.c_uint64))
        lib_d8.extract_deg3_coset_poly(
            b_words, sb, n, tbl["off2"], tbl["off1"], tbl["off0"], n_cw,
            tbl["col2_base"], tbl["col3_base"], rptr
        )

    orb_map = (ctypes.c_int * 116)(*([-1] * 116))
    for i, j in enumerate(free111):
        orb_map[j] = i
    orb_map[0] = -3
    for j_fix in (115, 99, 57, 113):
        orb_map[j_fix] = -1
    L_set = set(diag_v2.L_INDICES)
    L_vars_py = [i for i, j in enumerate(free111) if j in L_set]
    L_vars_arr = (ctypes.c_int * len(L_vars_py))(*L_vars_py)

    n_cg = len(reps12) + len(reps11)
    cg_buf = (ctypes.c_uint64 * (n_cg * n_cw))()
    for idx, I_m in enumerate(reps12):
        rptr = ctypes.cast(ctypes.byref(cg_buf, idx * n_cw * 8), ctypes.POINTER(ctypes.c_uint64))
        lib_cg.build_cg12_row_c(
            I_m, mon_to_orb_arr, orb_map, 0, L_vars_arr, len(L_vars_py),
            n, tbl["off2"], tbl["off1"], tbl["off0"], n_cw, tbl["col2_base"], tbl["col3_base"], rptr
        )
    for idx, I_m in enumerate(reps11):
        rptr = ctypes.cast(ctypes.byref(cg_buf, (len(reps12) + idx) * n_cw * 8), ctypes.POINTER(ctypes.c_uint64))
        lib_cg.build_cg11_row_c(
            I_m, mon_to_orb_arr, orb_map, 0, L_vars_arr, len(L_vars_py),
            n, tbl["off2"], tbl["off1"], tbl["off0"], n_cw, tbl["col2_base"], tbl["col3_base"], rptr
        )

    cyc_cubs = s9.extract_verified_cyclotomic_cubics("B0_00", orbits, origin111, cb111, layers, c0x0)
    shared = (orbits, v6_list, rot4_data, fiber_meta, tbl, cyc_cubs, cg_buf, n_cg, d8_buf, len(d8_specs))
    return lib_diag, lib9, lib_cg, lib_d8, shared, indep_forms, origin111, k_mask, tbl, o_tt_111, b_tt_111


def main():
    t0 = time.perf_counter()
    ap = argparse.ArgumentParser()
    ap.add_argument("--targets", type=str, default="b000_k1_e11,b000_e0,b111_s11",
                    help="Comma-separated targets: b000_k1_e11, b000_k1_e3, b000_e0, b011_cl1_e3, b111_s11")
    ap.add_argument("--ns-b000", type=str, default="27,28,30,32",
                    help="Comma-separated N_s values for b000 & b011 targets")
    ap.add_argument("--ns-b111", type=str, default="32",
                    help="Comma-separated N_s values for b111_s11")
    ap.add_argument("--n-slices", type=int, default=1, help="Number of random slices per (target, N_s)")
    ap.add_argument("--out", type=str, required=True, help="Output JSON path")
    args = ap.parse_args()

    targets = [x.strip() for x in args.targets.split(",") if x.strip()]
    ns_b000 = [int(x.strip()) for x in args.ns_b000.split(",") if x.strip()]
    ns_b111 = [int(x.strip()) for x in args.ns_b111.split(",") if x.strip()]

    print(f"==================== H(16,4) SUPER-QUARTICS FULL-XL4 ENGINE (targets={targets}) ====================", flush=True)
    lib_xl4 = xl4p.compile_xl4_kernel("h16_sq_xl4")
    lib_sq = compile_super_q_kernel("h16_sq_core")
    comb = build_combinatorial_tables()

    # Mandatory ZT #1: real Maiorana-McFarland degree-4 bent function
    zt_mm = zt_check_maiorana_mcfarland(lib_sq, comb)

    results = {"zt_maiorana_mcfarland": zt_mm, "targets": {}}

    # Shared B0_00 setup if any b000 target is requested
    b000_ctx = None
    b000_root1 = None
    if any(t in targets for t in ("b000_k1_e11", "b000_k1_e3", "b000_e0")):
        b000_ctx = setup_b000_shared("h16_sq_b000")
    if "b000_k1_e11" in targets or "b000_k1_e3" in targets:
        lib_diag, lib9, lib_cg, lib_d8, shared, *_ = b000_ctx
        b000_root1, _ = k1c.build_root(1, lib_diag, lib9, lib_cg, lib_d8, shared)

    # -------------------- TARGET 1: b000_k1_e11 --------------------
    if "b000_k1_e11" in targets:
        print("\n==================== TARGET: b000_k1_e11 (C5-FREE) ====================", flush=True)
        lib_diag, lib9, lib_cg, lib_d8, shared, indep_forms, origin111, k_mask, tbl, o_tt_111, b_tt_111 = b000_ctx
        val_e11 = k1c.xor_selected(k1c.A14_LMASK, 11)
        assert (val_e11 & k_mask).bit_count() % 2 == 1
        ex_11 = [(xm, ((val_e11 & fm).bit_count() ^ (origin111 & fm).bit_count()) & 1) for fm, xm in indep_forms]
        sr_e11 = s9.run_branch_cascade(lib9, b000_root1["_buf"], b000_root1["_quad_ids"], b000_root1["_cub_ids"], b000_root1["_lin_pivs"], ex_11, tbl, max_xl_rounds=25, verify_subst=True)
        assert not sr_e11["closed_unsat"]
        print(f"  [b000_k1_e11] dim={111-len(sr_e11['_lin_pivs'])}, q={len(sr_e11['_quad_ids'])}, c={len(sr_e11['_cub_ids'])}", flush=True)

        # Load Claude's 33 universal quartics
        with gzip.open(TORRE_B000_DIR / "b000_k1_e11_33quarticas.json.gz", "rt", encoding="utf-8") as f:
            eqs33 = json.load(f)["equacoes"]
        parsed33 = [(k, [sum(1 << int(v) for v in fl) for fl in eqs33[k]["formas"]], eqs33[k]["poly"]) for k in sorted(eqs33.keys())]

        def tower_b000_e11(x_const, dir_x, deg4_tbl, test_us):
            return [xl4p.restrict_compact_poly_to_anf(fmasks, poly, 0, x_const, dir_x, deg4_tbl, lib_xl4) for _k, fmasks, poly in parsed33]

        sel = discover_and_verify_super_quartics("b000_k1_e11", sr_e11, o_tt_111, b_tt_111, lib_sq, comb, include_auto_gz=False)
        slices = []
        for ns in ns_b000:
            for si in range(args.n_slices):
                slices.append(run_super_xl4_slice(
                    f"B000_E11_NS{ns}_S{si}", sr_e11, o_tt_111, b_tt_111, ns, 81000 + ns * 100 + si,
                    sel, comb, tbl, lib_xl4, lib_sq, tower_builder=tower_b000_e11
                ))
        results["targets"]["b000_k1_e11"] = {"discovery": sel["summary"], "slices": slices}

    # -------------------- TARGET 1B: b000_k1_e3 (Tipo-B) --------------------
    if "b000_k1_e3" in targets:
        print("\n==================== TARGET: b000_k1_e3 (C5-FREE, TIPO-B) ====================", flush=True)
        lib_diag, lib9, lib_cg, lib_d8, shared, indep_forms, origin111, k_mask, tbl, o_tt_111, b_tt_111 = b000_ctx
        val_e3 = k1c.xor_selected(k1c.A14_LMASK, 3)
        assert (val_e3 & k_mask).bit_count() % 2 == 1
        ex_3 = [(xm, ((val_e3 & fm).bit_count() ^ (origin111 & fm).bit_count()) & 1) for fm, xm in indep_forms]
        sr_e3 = s9.run_branch_cascade(lib9, b000_root1["_buf"], b000_root1["_quad_ids"], b000_root1["_cub_ids"], b000_root1["_lin_pivs"], ex_3, tbl, max_xl_rounds=25, verify_subst=True)
        assert not sr_e3["closed_unsat"]
        print(f"  [b000_k1_e3] dim={111-len(sr_e3['_lin_pivs'])}, q={len(sr_e3['_quad_ids'])}, c={len(sr_e3['_cub_ids'])}", flush=True)

        with gzip.open(TORRE_B000_DIR / "b000_k1_e3_33quarticas.json.gz", "rt", encoding="utf-8") as f:
            eqs33_e3 = json.load(f)["equacoes"]
        parsed33_e3 = [(k, [sum(1 << int(v) for v in fl) for fl in eqs33_e3[k]["formas"]], eqs33_e3[k]["poly"]) for k in sorted(eqs33_e3.keys())]

        def tower_b000_e3(x_const, dir_x, deg4_tbl, test_us):
            return [xl4p.restrict_compact_poly_to_anf(fmasks, poly, 0, x_const, dir_x, deg4_tbl, lib_xl4) for _k, fmasks, poly in parsed33_e3]

        sel = discover_and_verify_super_quartics("b000_k1_e3", sr_e3, o_tt_111, b_tt_111, lib_sq, comb, include_auto_gz=False)
        slices = []
        for ns in ns_b000:
            for si in range(args.n_slices):
                slices.append(run_super_xl4_slice(
                    f"B000_E3_NS{ns}_S{si}", sr_e3, o_tt_111, b_tt_111, ns, 84000 + ns * 100 + si,
                    sel, comb, tbl, lib_xl4, lib_sq, tower_builder=tower_b000_e3
                ))
        results["targets"]["b000_k1_e3"] = {"discovery": sel["summary"], "slices": slices}

    # -------------------- TARGET 2: b000_e0 (C5-FREE) --------------------
    if "b000_e0" in targets:
        print("\n==================== TARGET: b000_e0 (C5-FREE, K=0) ====================", flush=True)
        lib_diag, lib9, lib_cg, lib_d8, shared, indep_forms, origin111, k_mask, tbl, o_tt_111, b_tt_111 = b000_ctx
        root0, _ = k1c.build_root(0, lib_diag, lib9, lib_cg, lib_d8, shared)
        assert not root0["closed_unsat"]
        ex_0 = [(xm, (origin111 & fm).bit_count() & 1) for fm, xm in indep_forms]
        sr_e0 = s9.run_branch_cascade(lib9, root0["_buf"], root0["_quad_ids"], root0["_cub_ids"], root0["_lin_pivs"], ex_0, tbl, max_xl_rounds=25, verify_subst=True)
        assert not sr_e0["closed_unsat"]
        print(f"  [b000_e0] dim={111-len(sr_e0['_lin_pivs'])}, q={len(sr_e0['_quad_ids'])}, c={len(sr_e0['_cub_ids'])}", flush=True)

        sel = discover_and_verify_super_quartics("b000_e0", sr_e0, o_tt_111, b_tt_111, lib_sq, comb, include_auto_gz=True)
        slices = []
        for ns in ns_b000:
            for si in range(args.n_slices):
                slices.append(run_super_xl4_slice(
                    f"B000_E0_NS{ns}_S{si}", sr_e0, o_tt_111, b_tt_111, ns, 82000 + ns * 100 + si,
                    sel, comb, tbl, lib_xl4, lib_sq, tower_builder=None
                ))
        results["targets"]["b000_e0"] = {"discovery": sel["summary"], "slices": slices}

    # Shared spois libs if b011_cl1_e3 or b111_s11 is requested
    spois_libs = None
    if "b011_cl1_e3" in targets or "b111_s11" in targets:
        spois_libs = spois.compile_c_libs()

    # -------------------- TARGET 2B: b011_cl1_e3 (C5-FREE B0_11 Class I, e=3) --------------------
    if "b011_cl1_e3" in targets:
        print("\n==================== TARGET: b011_cl1_e3 (C5-FREE B0_11 Class I, e=3) ====================", flush=True)
        lib9_b011 = spois_libs[1]
        env_b011 = spois.build_cell_root_sound("B0_11", spois_libs)
        sr_b011_e3 = spois.fix_a14_fiber(env_b011, 3, lib9_b011)
        assert not sr_b011_e3["closed_unsat"]
        print(f"  [b011_cl1_e3] dim={111-len(sr_b011_e3['_lin_pivs'])}, q={len(sr_b011_e3['_quad_ids'])}, c={len(sr_b011_e3['_cub_ids'])}", flush=True)

        sel = discover_and_verify_super_quartics("b011_cl1_e3", sr_b011_e3, env_b011["o_tt_111"], env_b011["b_tt_111"], lib_sq, comb, include_auto_gz=False)
        slices = []
        for ns in ns_b000:
            for si in range(args.n_slices):
                slices.append(run_super_xl4_slice(
                    f"B011_CL1_E3_NS{ns}_S{si}", sr_b011_e3, env_b011["o_tt_111"], env_b011["b_tt_111"], ns, 85000 + ns * 100 + si,
                    sel, comb, env_b011["tbl"], lib_xl4, lib_sq, tower_builder=None
                ))
        results["targets"]["b011_cl1_e3"] = {"discovery": sel["summary"], "slices": slices}

    # -------------------- TARGET 3: b111_s11 --------------------
    if "b111_s11" in targets:
        print("\n==================== TARGET: b111_s11 (B1_11 e=1 S11_E0_0 + DIG16) ====================", flush=True)
        lib9_b = spois_libs[1]
        lib_exp = ssig.compile_compact_expander()
        env = spois.build_cell_root_sound("B1_11", spois_libs)
        tbl_b = env["tbl"]
        sr_base, sr_pkg5 = storre.build_pkg5_sig_post_ac180("S11_E0_0", env, spois_libs, lib_exp)
        f_act_base_set = set(i for i in range(111) if i not in sr_base["_lin_pivs"])
        ps_univ, _, _ = storre.load_digito_psets(TORRE_B111_DIR / "inj_b111_e1_digito_universal.json", f_act_base_set)
        ps_dig, _, _ = storre.load_digito_psets(TORRE_B111_DIR / "inj_b111_e1_s11_e0+0_digito.json", f_act_base_set)
        sr_s11, _ = s60c.inject_psets_into_s9(sr_pkg5, ps_dig + ps_univ, lib9_b, tbl_b)
        print(f"  [b111_s11] {ssig.state_sig(sr_s11)}", flush=True)

        with gzip.open(TORRE_B111_DIR / "s11_torre_quarticas_compacta.json.gz", "rt", encoding="utf-8") as f:
            torre_data = json.load(f)

        def tower_b111_s11(x_const, dir_x, deg4_tbl, test_us):
            h0_consts = torre_data["constantes_h0"]
            cls_d16, cls_d32 = {}, {}
            for z_hex, cinfo in sorted(torre_data["classes"].items()):
                fmasks = [sum(1 << int(v) for v in fl) for fl in cinfo["formas"]]
                c16, c32 = int(h0_consts[z_hex][0]), int(h0_consts[z_hex][1])
                cls_d16[z_hex] = xl4p.restrict_compact_poly_to_anf(fmasks, cinfo["digito16"]["poly"], c16, x_const, dir_x, deg4_tbl, lib_xl4)
                cls_d32[z_hex] = xl4p.restrict_compact_poly_to_anf(fmasks, cinfo["digito32"]["poly"], c32, x_const, dir_x, deg4_tbl, lib_xl4)
            rows = []
            for eq in torre_data["universais_21"]:
                acc = np.zeros(deg4_tbl["n_cw"], dtype=np.uint64)
                for z_hex, t_dig in eq["termos"]:
                    acc ^= cls_d16[z_hex] if t_dig == 16 else cls_d32[z_hex]
                rows.append(acc)
            for z_hex in sorted(cls_d32.keys()):
                rows.append(cls_d32[z_hex])
            return rows

        sel = discover_and_verify_super_quartics("b111_s11", sr_s11, env["o_tt_111"], env["b_tt_111"], lib_sq, comb, include_auto_gz=False)
        slices = []
        for ns in ns_b111:
            for si in range(args.n_slices):
                slices.append(run_super_xl4_slice(
                    f"B111_S11_NS{ns}_S{si}", sr_s11, env["o_tt_111"], env["b_tt_111"], ns, 83000 + ns * 100 + si,
                    sel, comb, tbl_b, lib_xl4, lib_sq, tower_builder=tower_b111_s11
                ))
        results["targets"]["b111_s11"] = {"discovery": sel["summary"], "slices": slices}

    results["total_s"] = round(time.perf_counter() - t0, 2)
    Path(args.out).write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved H(16,4) super-quartics FULL-XL4 report to {args.out} in {results['total_s']}s", flush=True)


if __name__ == "__main__":
    main()
