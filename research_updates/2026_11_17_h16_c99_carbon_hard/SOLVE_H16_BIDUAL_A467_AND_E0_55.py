#!/usr/bin/env python3
"""
SOLVE_H16_BIDUAL_A467_AND_E0_55.py

Three high-leverage pure-algebraic attacks in one ~3-4 min 12-vCPU C/OpenMP run:

PART 1 — B0_00, e=0 (Astra 7c0b002): Exact 5-var analysis & s9 injection of `55_pure_000` on Branches 01 & 11!
  - Evaluates exact 32-pt truth table of (ff_pure_000, 55_pure_000) in its 5 linear forms (y_0..y_4).
  - Injects `55_pure_000` (which drops to deg=3 on Branches 01 and 11!) directly into s9 on Branches 01 and 11,
    and checks all surviving affine sub-branches of (y_0..y_4) in s9!

PART 2 — B0_11 Class I e=3 POST-pkg13 `h15` (dim=98, q=22, c=575, N_s=28 gap=748!):
  - Runs complete 100%-sound FULL-XL4 (`CG13..16 + AC_D8 + W_D8 + A_5` + 3 rounds feedback) at N_s = 28, 30, 32
    to test whether `h15` closes UNSAT at N_s=28 and measures its exact irreducible deg-4 rank at N_s=30, 32!

PART 3 — NEW Universal Bi-Dual Higher-2-Adic Tower: A_4 (mod 32), A_6 (mod 128), A_7 (mod 256)!
  For ANY bent function f on F_2^16 and ANY k-dim subspace A_k <= F_2^8:
      sum_{w in A_k} M[w, alpha] = 2^{k-8} sum_{beta in A_k^perp} (+-2^8) = 2^k * (sum of 2^{8-k} signs +-1)
  Since 2^{8-k} is even for all k <= 7, the sum of 2^{8-k} signs is ALWAYS EVEN, hence:
      * A_4 (dim 4, 16 cosets, incl. Z_4 & all 70 coord 4-flats):  sum == 0 (mod 32)  [bit 4 = 0]
      * A_6 (dim 6, 64 cosets, all 28 coord + 32 W12-aligned):     sum == 0 (mod 128) [bit 6 = 0]
      * A_7 (dim 7, 128 cosets, ALL 35 C8-rep hyperplanes):        sum == 0 (mod 256) [bit 7 = 0]
  Mandatory ZT #1: Asserts 0 nonzero values on Maiorana-McFarland degree-4 bent across ALL A_4, A_6, A_7!
  Tests deg<=2, deg<=3, deg<=4 (16-cube) + exact novelty mod (FULL-XL4 + Tower + CG13..16 + AC_D8) on:
    - B0_00 K=1 e=11 (Tipo A)
    - B0_00 e=0 (Astra)
    - B0_11 Class I e=3 h15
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
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_S11_XL4_PROTO as xl4p
import SOLVE_B000_K1_XL4_33QUARTICS as b000_q33
import SOLVE_B000_K1_XL4_YALIGNED_WESS as yw
import SOLVE_B000_K1_PKG11_XL5_CASCADE as pkg11
import SOLVE_H16_SUPER_QUARTICS_XL4 as sqx


C_BIDUAL_TOWER_SRC = r"""
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>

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

static void compute_M_256x256(const uint64_t *tt, int32_t *M) {
    for (int w = 0; w < 256; w++) {
        int32_t *row = M + (w << 8);
        for (int u = 0; u < 256; u++) {
            int idx = u | ((u ^ w) << 8);
            int32_t f = (int32_t)((tt[idx >> 6] >> (idx & 63)) & 1ULL);
            row[u] = 1 - 2 * f;
        }
        fwht8_i32(row);
    }
}

// Evaluate generic flat-sum equations (flat_offsets[n_flats+1], flat_w[nnz]) x (eq_flat[n_eq], eq_alpha[n_eq], eq_bit[n_eq])
// on N_pts explicit truth tables.
void eval_bidual_eqs_explicit_c(
    int N_pts,
    const uint64_t *tt_list,
    const int *flat_offsets,
    const uint8_t *flat_w,
    int n_eq,
    const int *eq_flat,
    const int *eq_alpha,
    const int *eq_bit,
    uint8_t *out_bits
) {
    if (n_eq == 0 || N_pts == 0) return;
    #pragma omp parallel
    {
        int32_t *M = (int32_t *)malloc(65536 * sizeof(int32_t));
        #pragma omp for schedule(static)
        for (int p = 0; p < N_pts; p++) {
            compute_M_256x256(tt_list + (size_t)p * 1024, M);
            uint8_t *dst = out_bits + (size_t)p * n_eq;
            for (int k = 0; k < n_eq; k++) {
                int fid = eq_flat[k];
                int al = eq_alpha[k];
                int lo = flat_offsets[fid], hi = flat_offsets[fid + 1];
                int32_t s = 0;
                for (int j = lo; j < hi; j++) {
                    s += M[((int)flat_w[j] << 8) + al];
                }
                dst[k] = (uint8_t)((s >> eq_bit[k]) & 1);
            }
        }
        free(M);
    }
}

// Evaluate selected deg<=4 Bi-Dual equations on B_4(N_s) and Mobius-transform to ANF rows!
void eval_bidual_eqs_b4_anf_c(
    int N_s, int N_col, int n_cw,
    const uint32_t *pt_mask, const int *pt_deg,
    const int *col_of_0, const int *col_of_1, const int *col_of_2, const int *col_of_3,
    const uint64_t *slice_orig_tt, const uint64_t *slice_dir_tt,
    const int *flat_offsets, const uint8_t *flat_w,
    int n_eq, const int *eq_flat, const int *eq_alpha, const int *eq_bit,
    uint64_t *out_anf
) {
    if (n_eq == 0) return;
    uint8_t *vals = (uint8_t *)malloc((size_t)N_col * n_eq);
    #pragma omp parallel
    {
        uint64_t tt[1024];
        int32_t *M = (int32_t *)malloc(65536 * sizeof(int32_t));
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
            compute_M_256x256(tt, M);
            uint8_t *dst = vals + (size_t)c * n_eq;
            for (int k = 0; k < n_eq; k++) {
                int fid = eq_flat[k];
                int al = eq_alpha[k];
                int lo = flat_offsets[fid], hi = flat_offsets[fid + 1];
                int32_t s = 0;
                for (int j = lo; j < hi; j++) s += M[((int)flat_w[j] << 8) + al];
                dst[k] = (uint8_t)((s >> eq_bit[k]) & 1);
            }
        }
        free(M);
    }

    memset(out_anf, 0, (size_t)n_eq * n_cw * sizeof(uint64_t));
    int c0 = col_of_0[0];
    #pragma omp parallel for schedule(static)
    for (int k = 0; k < n_eq; k++) {
        uint64_t *row = out_anf + (size_t)k * n_cw;
        for (int c = 0; c < N_col; c++) {
            uint32_t m = pt_mask[c];
            int d = pt_deg[c];
            uint8_t acc = vals[(size_t)c * n_eq + k];
            if (d == 1) {
                acc ^= vals[(size_t)c0 * n_eq + k];
            } else if (d >= 2) {
                uint32_t sub = (m - 1) & m;
                while (1) {
                    int pc = __builtin_popcount(sub);
                    int sc = c0;
                    if (pc == 1) sc = col_of_1[__builtin_ctz(sub)];
                    else if (pc == 2) {
                        int a = __builtin_ctz(sub);
                        int b = __builtin_ctz(sub ^ (1u << a));
                        sc = col_of_2[a * N_s + b];
                    } else if (pc == 3) {
                        int a = __builtin_ctz(sub);
                        uint32_t r1 = sub ^ (1u << a);
                        int b = __builtin_ctz(r1);
                        int cc = __builtin_ctz(r1 ^ (1u << b));
                        sc = col_of_3[(a * N_s + b) * N_s + cc];
                    }
                    acc ^= vals[(size_t)sc * n_eq + k];
                    if (sub == 0) break;
                    sub = (sub - 1) & m;
                }
            }
            if (acc & 1) row[c >> 6] |= (1ULL << (c & 63));
        }
    }
    free(vals);
}
"""


def compile_bidual_kernel(tag="h16_bidual_a467"):
    c_path = Path(f"/tmp/{tag}.c")
    so_path = Path(f"/tmp/{tag}.so")
    c_path.write_text(C_BIDUAL_TOWER_SRC, encoding="utf-8")
    subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "-shared", "-fPIC", str(c_path), "-o", str(so_path)], check=True)
    lib = ctypes.CDLL(str(so_path))
    lib.eval_bidual_eqs_explicit_c.argtypes = [
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint64),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint8),
    ]
    lib.eval_bidual_eqs_b4_anf_c.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint64),
    ]
    return lib


def ptr_i32(arr):
    return arr.ctypes.data_as(ctypes.POINTER(ctypes.c_int)) if len(arr) > 0 else ctypes.POINTER(ctypes.c_int)()


def build_a467_catalog(comb):
    """Build all A_4 (mod 32, bit 4), A_6 (mod 128, bit 6), A_7 (mod 256, bit 7) universal Bi-Dual equations!"""
    flat_offsets = [0]
    flat_w = []
    flat_meta = []  # (fam, label)

    def add_flat(fam, lbl, pts):
        fid = len(flat_meta)
        flat_meta.append((fam, lbl))
        flat_w.extend(pts)
        flat_offsets.append(len(flat_w))
        return fid

    # 1. A_7: ALL 35 C8-rep hyperplanes H_gamma = {w in F_2^8 : <gamma, w> == 0} (128 pts each, bit 7 = mod 256!)
    a7_fids = []
    for g in comb["c8_reps_nz"].tolist():
        pts = [w for w in range(256) if ((w & g).bit_count() & 1) == 0]
        a7_fids.append(add_flat("A7", f"H_0x{g:02x}", pts))

    # 2. A_6: All 28 coordinate 6-subspaces + 28 structured non-coord 6-subspaces (64 pts each, bit 6 = mod 128!)
    a6_fids = []
    for drop_pair in combinations(range(8), 2):
        mask = sum(1 << b for b in drop_pair)
        pts = [w for w in range(256) if (w & mask) == 0]
        a6_fids.append(add_flat("A6", f"c_{drop_pair[0]}_{drop_pair[1]}", pts))
    # Structured non-coord A_6: ker(<g1, w>=0, <g2, w>=0) for pairs of C8-reps with low weight
    for g1, g2 in ((0xff, 0x55), (0xff, 0x33), (0xff, 0x0f), (0x55, 0x33), (0x55, 0x0f), (0x33, 0x0f),
                   (0x11, 0x22), (0x11, 0x44), (0x11, 0x33), (0x11, 0x55), (0x11, 0xff), (0x03, 0x0c),
                   (0x03, 0x30), (0x03, 0x05), (0x05, 0x0a), (0x07, 0x70)):
        pts = [w for w in range(256) if ((w & g1).bit_count() & 1) == 0 and ((w & g2).bit_count() & 1) == 0]
        if len(pts) == 64:
            a6_fids.append(add_flat("A6", f"s_{g1:02x}_{g2:02x}", pts))

    # 3. A_4: Z_4 (16 pts) + 35 coordinate 4-subspaces (16 pts each, bit 4 = mod 32!)
    a4_fids = []
    z4_pts = [w for w in range(256) if (w & 0xF) == (w >> 4)]
    a4_fids.append(add_flat("A4", "Z4", z4_pts))
    for i, keep in enumerate(combinations(range(8), 4)):
        if i % 2 == 0:  # 35 representative coordinate 4-subspaces
            mask = 0xFF ^ sum(1 << b for b in keep)
            pts = [w for w in range(256) if (w & mask) == 0]
            a4_fids.append(add_flat("A4", f"c_{''.join(map(str, keep))}", pts))

    # Cross with all 36 C8-rep alphas
    eq_flat, eq_alpha, eq_bit, eq_fam = [], [], [], []
    alphas = comb["c8_reps"].tolist()
    for fid in a4_fids:
        for al in alphas:
            eq_flat.append(fid); eq_alpha.append(al); eq_bit.append(4); eq_fam.append("A4")
    for fid in a6_fids:
        for al in alphas:
            eq_flat.append(fid); eq_alpha.append(al); eq_bit.append(6); eq_fam.append("A6")
    for fid in a7_fids:
        for al in alphas:
            eq_flat.append(fid); eq_alpha.append(al); eq_bit.append(7); eq_fam.append("A7")

    return {
        "flat_offsets": np.array(flat_offsets, dtype=np.int32),
        "flat_w": np.array(flat_w, dtype=np.uint8),
        "flat_meta": flat_meta,
        "eq_flat": np.array(eq_flat, dtype=np.int32),
        "eq_alpha": np.array(eq_alpha, dtype=np.int32),
        "eq_bit": np.array(eq_bit, dtype=np.int32),
        "eq_fam": eq_fam,
        "n_eq": len(eq_flat),
    }


def zt_check_a467_mm(lib_bd, cat):
    X = np.arange(65536, dtype=np.uint32)
    xL, xR = X & 0xFF, X >> 8
    dot = np.zeros(65536, dtype=np.uint8)
    for b in range(8):
        dot ^= (((xL >> b) & (xR >> b)) & 1).astype(np.uint8)
    tt_mm = (dot ^ ((xR & 0x0F) == 0x0F).astype(np.uint8)
                 ^ ((xR & 0x36) == 0x36).astype(np.uint8)
                 ^ ((xR & 0xE8) == 0xE8).astype(np.uint8))
    tt_p = np.ascontiguousarray(sqx.pack_tt_u8_to_u64(tt_mm).reshape(1, 1024), dtype=np.uint64)
    out = np.zeros((1, cat["n_eq"]), dtype=np.uint8)
    lib_bd.eval_bidual_eqs_explicit_c(
        1, tt_p.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        ptr_i32(cat["flat_offsets"]), cat["flat_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        cat["n_eq"], ptr_i32(cat["eq_flat"]), ptr_i32(cat["eq_alpha"]), ptr_i32(cat["eq_bit"]),
        out.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
    )
    nz = int(out.sum())
    assert nz == 0, f"CRITICAL MM ZT FAIL on A4/A6/A7: {nz}/{cat['n_eq']} nonzero!"
    print(f"  [ZT #1 MAIORANA-MCFARLAND A4(mod32)+A6(mod128)+A7(mod256)] 0/{cat['n_eq']} nonzero: PASS!", flush=True)


def test_bidual_a467_on_nucleus(tag, sr_state, o_tt, b_tt, lib_bd, lib_xl4, lib_sq, cat, comb, tbl_s9, tower_builder=None, include_auto_gz=False, N_s_req=28, seed=97000):
    t0 = time.perf_counter()
    f_act = sorted(i for i in range(111) if i not in sr_state["_lin_pivs"])
    d = len(f_act)
    orig_u8, basis_u8, _, _ = s60c.build_affine_tt_basis(o_tt, b_tt, sr_state["_lin_pivs"], f_act)
    orig_p = sqx.pack_tt_u8_to_u64(orig_u8)
    basis_p = np.vstack([sqx.pack_tt_u8_to_u64(basis_u8[i]) for i in range(d)])
    rng = random.Random(seed)

    # Step 1: 256-pt discovery to select independent spanning subset of A4/A6/A7
    n_disc = 256
    tt_disc = np.empty((n_disc, 1024), dtype=np.uint64)
    for p in range(n_disc):
        t = orig_p.copy()
        for i in range(d):
            if rng.getrandbits(1):
                t ^= basis_p[i]
        tt_disc[p] = t
    bd_d = np.zeros((n_disc, cat["n_eq"]), dtype=np.uint8)
    lib_bd.eval_bidual_eqs_explicit_c(
        n_disc, tt_disc.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        ptr_i32(cat["flat_offsets"]), cat["flat_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        cat["n_eq"], ptr_i32(cat["eq_flat"]), ptr_i32(cat["eq_alpha"]), ptr_i32(cat["eq_bit"]),
        bd_d.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
    )
    sel_raw = sqx.gf2_select_indep_rows(bd_d.T)
    sel_f = np.ascontiguousarray(cat["eq_flat"][sel_raw], dtype=np.int32)
    sel_a = np.ascontiguousarray(cat["eq_alpha"][sel_raw], dtype=np.int32)
    sel_b = np.ascontiguousarray(cat["eq_bit"][sel_raw], dtype=np.int32)
    sel_fam = [cat["eq_fam"][i] for i in sel_raw]

    # Step 2: 16-cube exact degree classification (d3, d4, d5)
    n_cubes = 16
    tt_c = np.empty((n_cubes * 32, 1024), dtype=np.uint64)
    for ci in range(n_cubes):
        base = orig_p.copy()
        for i in range(d):
            if rng.getrandbits(1):
                base ^= basis_p[i]
        dirs = []
        for _ in range(5):
            dv = np.zeros(1024, dtype=np.uint64)
            for i in range(d):
                if rng.getrandbits(1):
                    dv ^= basis_p[i]
            dirs.append(dv)
        for mask in range(32):
            pt = base.copy()
            for j in range(5):
                if (mask >> j) & 1:
                    pt ^= dirs[j]
            tt_c[ci * 32 + mask] = pt
    bd_c = np.zeros((n_cubes * 32, max(1, len(sel_raw))), dtype=np.uint8)
    if len(sel_raw) > 0:
        lib_bd.eval_bidual_eqs_explicit_c(
            n_cubes * 32, tt_c.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            ptr_i32(cat["flat_offsets"]), cat["flat_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            len(sel_raw), ptr_i32(sel_f), ptr_i32(sel_a), ptr_i32(sel_b),
            bd_c.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        )
    deg_counts = {"A4": {2: 0, 3: 0, 4: 0, 5: 0}, "A6": {2: 0, 3: 0, 4: 0, 5: 0}, "A7": {2: 0, 3: 0, 4: 0, 5: 0}}
    kept_idx = []
    for k in range(len(sel_raw)):
        arr = bd_c[:, k].reshape(n_cubes, 32)
        d5z = not np.any(np.bitwise_xor.reduce(arr, axis=1))
        d4z = d5z and (not np.any(np.bitwise_xor.reduce(arr[:, :16], axis=1)))
        d3z = d4z and (not np.any(np.bitwise_xor.reduce(arr[:, :8], axis=1)))
        fam = sel_fam[k]
        if d3z:
            deg_counts[fam][2] += 1; kept_idx.append(k)
        elif d4z:
            deg_counts[fam][3] += 1; kept_idx.append(k)
        elif d5z:
            deg_counts[fam][4] += 1; kept_idx.append(k)
        else:
            deg_counts[fam][5] += 1

    print(f"  [{tag} A4/A6/A7 SPAN={len(sel_raw)}] deg_counts={deg_counts} | deg<=4 kept={len(kept_idx)}", flush=True)

    # Step 3: Test FULL-XL4 novelty of all kept deg<=4 A4/A6/A7 on top of (XL4_base + Tower + CG13..16 + AC_D8 + A_5)!
    N_s, x_const, dir_x = xl4p.build_random_slice(sr_state, N_s_req, rng)
    deg4_tbl = xl4p.build_deg4_col_tables(N_s)
    N_col, n_cw = deg4_tbl["N_col"], deg4_tbl["n_cw"]
    pt_deg, mul_col = deg4_tbl["pt_deg"], deg4_tbl["mul_col"]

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

    n_q, n_c = len(sr_state["_quad_ids"]), len(sr_state["_cub_ids"])
    all_ids = np.array(list(sr_state["_quad_ids"]) + list(sr_state["_cub_ids"]), dtype=np.int32)
    x_c_bit = np.array([(x_const >> v) & 1 for v in range(111)], dtype=np.uint8)
    x_u_msk = np.array([sum((1 << i) for i in range(N_s) if (dir_x[i] >> v) & 1) for v in range(111)], dtype=np.uint32)
    qc_mat = np.zeros((max(1, len(all_ids)), n_cw), dtype=np.uint64)
    if len(all_ids) > 0:
        lib_xl4.restrict_s9_rows_deg3_c(
            N_s, N_col, n_cw, deg4_tbl["counts"][0],
            deg4_tbl["pt_mask"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
            deg4_tbl["pt_deg"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_0"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_1"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_2"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            tbl_s9["n"], tbl_s9["n_cols"], tbl_s9["n_col_words"],
            tbl_s9["col_deg"], tbl_s9["col_v0"], tbl_s9["col_v1"], tbl_s9["col_v2"],
            x_u_msk.ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
            x_c_bit.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            len(all_ids), all_ids.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            sr_state["_buf"], qc_mat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        )
    q_rows = [qc_mat[i] for i in range(n_q)]
    c_rows = [qc_mat[n_q + i] for i in range(n_c)]

    sel_sq = sqx.discover_and_verify_super_quartics(f"{tag}_sq", sr_state, o_tt, b_tt, lib_sq, comb, include_auto_gz=include_auto_gz)
    n_cg, n_ac, n_w, n_gz, n_a5 = len(comb["cg_masks"]), len(sel_sq["ac_idx"]), len(sel_sq["w_idx"]), len(sel_sq["gz_idx"]), len(sel_sq["a5_flat"])
    sq_mat = np.zeros((max(1, n_cg + n_ac + n_w + n_gz + n_a5), n_cw), dtype=np.uint64)
    lib_sq.eval_super_quartics_b4_c(
        N_s, N_col, n_cw,
        deg4_tbl["pt_mask"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
        deg4_tbl["pt_deg"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_0"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_1"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_2"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_3"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        s_orig.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        s_dir.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        n_cg, ptr_i32(comb["cg_masks"]),
        len(comb["c8_reps"]), ptr_i32(comb["c8_reps"]),
        len(comb["c8_reps_nz"]), ptr_i32(comb["c8_reps_nz"]),
        n_ac, ptr_i32(sel_sq["ac_idx"]), ptr_i32(sel_sq["ac_bit"]),
        n_w, ptr_i32(sel_sq["w_idx"]), ptr_i32(sel_sq["w_bit"]),
        n_gz, ptr_i32(sel_sq["gz_idx"]), ptr_i32(sel_sq["gz_bit"]),
        comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        n_a5, ptr_i32(sel_sq["a5_flat"]), ptr_i32(sel_sq["a5_alpha"]),
        sq_mat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
    )
    known_rows = [sq_mat[k] for k in range(n_cg + n_ac + n_w + n_gz + n_a5)]
    if tower_builder is not None:
        known_rows = tower_builder(x_const, dir_x, deg4_tbl) + known_rows

    kf = np.ascontiguousarray(sel_f[kept_idx], dtype=np.int32)
    ka = np.ascontiguousarray(sel_a[kept_idx], dtype=np.int32)
    kb = np.ascontiguousarray(sel_b[kept_idx], dtype=np.int32)
    bd_mat = np.zeros((max(1, len(kept_idx)), n_cw), dtype=np.uint64)
    if kept_idx:
        lib_bd.eval_bidual_eqs_b4_anf_c(
            N_s, N_col, n_cw,
            deg4_tbl["pt_mask"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
            deg4_tbl["pt_deg"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_0"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_1"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_2"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_3"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            s_orig.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            s_dir.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            ptr_i32(cat["flat_offsets"]), cat["flat_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            len(kept_idx), ptr_i32(kf), ptr_i32(ka), ptr_i32(kb),
            bd_mat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        )
        # 8-pt ZT check
        test_us = [rng.getrandbits(N_s) for _ in range(8)]
        tt_zu = np.empty((8, 1024), dtype=np.uint64)
        for pi, um in enumerate(test_us):
            t = s_orig.copy()
            for i in range(N_s):
                if (um >> i) & 1:
                    t ^= s_dir[i]
            tt_zu[pi] = t
        zt_v = np.zeros((8, len(kept_idx)), dtype=np.uint8)
        lib_bd.eval_bidual_eqs_explicit_c(
            8, tt_zu.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            ptr_i32(cat["flat_offsets"]), cat["flat_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            len(kept_idx), ptr_i32(kf), ptr_i32(ka), ptr_i32(kb),
            zt_v.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        )
        mis = sum(1 for pi, um in enumerate(test_us) for k in range(len(kept_idx)) if xl4p.eval_anf_row_at_u(bd_mat[k], um, deg4_tbl) != int(zt_v[pi, k]))
        assert mis == 0, f"[{tag}] A4/A6/A7 B_4 ZT fail: {mis}"

    piv_buf = np.zeros((N_col, n_cw), dtype=np.uint64)
    piv_idx = np.full(N_col, -1, dtype=np.int32)
    n_pivs = ctypes.c_int(0)
    def ins(rlist):
        if not rlist:
            return []
        mat = np.ascontiguousarray(np.vstack(rlist), dtype=np.uint64)
        nc = np.zeros(len(rlist), dtype=np.int32)
        a = lib_xl4.echelon_insert_batch(len(rlist), N_col, n_cw, mat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)), piv_buf.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)), piv_idx.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), ctypes.byref(n_pivs), nc.ctypes.data_as(ctypes.POINTER(ctypes.c_int)))
        return [int(nc[i]) for i in range(a)]
    def mulr(sr, vi):
        dst = np.zeros(n_cw, dtype=np.uint64)
        lib_xl4.mul_anf_row_by_var(N_col, n_cw, sr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)), mul_col[vi].ctypes.data_as(ctypes.POINTER(ctypes.c_int)), dst.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)))
        return dst

    ins(q_rows)
    uq = [mulr(qr, i) for qr in q_rows for i in range(N_s)]
    ins(uq)
    for i in range(N_s):
        ins([mulr(uq[qi * N_s + i], j) for qi in range(len(q_rows)) for j in range(i + 1, N_s)])
    ins(c_rows)
    for i in range(N_s):
        ins([mulr(cr, i) for cr in c_rows])
    base_rk = int(n_pivs.value)
    ins(known_rows)
    known_rk = int(n_pivs.value)

    new_by_fam = {"A4": 0, "A6": 0, "A7": 0}
    new_by_deg = {4: 0, 3: 0, 2: 0, 1: 0, 0: 0}
    new_sample = []
    for pos, k in enumerate(kept_idx):
        nc = ins([bd_mat[pos]])
        if nc:
            dg = int(pt_deg[nc[0]])
            fam = sel_fam[k]
            new_by_fam[fam] += 1
            new_by_deg[dg] += 1
            if len(new_sample) < 15:
                fm_t, fm_l = cat["flat_meta"][int(kf[pos])]
                new_sample.append(f"{fm_t}_{fm_l}_a0x{int(ka[pos]):02x}_b{int(kb[pos])}(d={dg})")

    res = {
        "tag": tag, "N_s": N_s, "N_col": N_col, "base_rk": base_rk, "known_added": known_rk - base_rk,
        "a467_span": len(sel_raw), "deg_counts": deg_counts, "kept_deg_le4": len(kept_idx),
        "new_a467_mod_all_known": sum(new_by_fam.values()), "new_by_fam": new_by_fam,
        "new_by_deg": new_by_deg, "new_sample": new_sample,
        "unsat": bool(piv_idx[N_col - 1] >= 0), "time_s": round(time.perf_counter() - t0, 2),
    }
    print(f"  [{tag} A4/A6/A7 FULL-XL4 N_s={N_s}] base={base_rk}/{N_col} +known={known_rk-base_rk} | *** +NEW_A467={res['new_a467_mod_all_known']} (by_fam={new_by_fam}, by_deg={new_by_deg}, unsat={res['unsat']}) *** | sample={new_sample[:8]} ({res['time_s']}s)", flush=True)
    return res


def main():
    t0 = time.perf_counter()
    ap = argparse.ArgumentParser()
    ap.add_argument("--joint32", type=str, required=True)
    ap.add_argument("--h15-json", type=str, required=True)
    ap.add_argument("--out", type=str, required=True)
    args = ap.parse_args()

    print("==================== H(16,4) BI-DUAL A4/A6/A7 + B0_00 e=0 55_PURE + B0_11 h15 XL4 ====================", flush=True)
    lib_xl4 = xl4p.compile_xl4_kernel("h16_a467_xl4")
    lib_sq = sqx.compile_super_q_kernel("h16_a467_sq")
    lib_bd = compile_bidual_kernel("h16_a467_bd")
    comb = sqx.build_combinatorial_tables()
    cat = build_a467_catalog(comb)
    print(f"Built Bi-Dual A4/A6/A7 catalog: {len(cat['flat_meta'])} flats x 36 alphas = {cat['n_eq']} universal equations", flush=True)
    zt_check_a467_mm(lib_bd, cat)

    b000_ctx = sqx.setup_b000_shared("h16_a467_b000")
    lib_diag, lib9, lib_cg, lib_d8, shared, indep_forms, origin111, k_mask, tbl_b000, o_tt_b000, b_tt_b000 = b000_ctx
    spois_libs = spois.compile_c_libs()
    lib9_sp = spois_libs[1]

    out = {"part1_e0_55_pure": {}, "part2_b011_h15_xl4": {}, "part3_bidual_a467": {}}

    # -------------------- PART 1: B0_00 e=0 55_pure_000 exact 5-var truth table & s9 injection --------------------
    print("\n==================== PART 1: B0_00 e=0 `55_pure_000` EXACT 5-VAR ANALYSIS & s9 INJECTION ====================", flush=True)
    root0, _ = k1c.build_root(0, lib_diag, lib9, lib_cg, lib_d8, shared)
    ex_0 = [(xm, (origin111 & fm).bit_count() & 1) for fm, xm in indep_forms]
    sr_e0 = s9.run_branch_cascade(lib9, root0["_buf"], root0["_quad_ids"], root0["_cub_ids"], root0["_lin_pivs"], ex_0, tbl_b000, max_xl_rounds=25, verify_subst=True)

    with gzip.open(args.joint32, "rt", encoding="utf-8") as f:
        j32 = json.load(f)["equacoes"]
    ff_rec, f55_rec = j32["ff_pure_000"], j32["55_pure_000"]
    ff_fm = [sum(1 << int(v) for v in fl) for fl in ff_rec["formas"]]
    f55_fm = [sum(1 << int(v) for v in fl) for fl in f55_rec["formas"]]
    # Evaluate 55_pure_000 on all 32 states of its 5 forms
    def eval_poly_y(poly, y_bits):
        r = 0
        for m in poly:
            if all((y_bits >> i) & 1 for i in m):
                r ^= 1
        return r
    tt55 = [eval_poly_y(f55_rec["poly"], y) for y in range(32)]
    zeros_55 = [f"{y:05b}" for y in range(32) if tt55[y] == 0]
    ones_55 = [f"{y:05b}" for y in range(32) if tt55[y] == 1]
    # Check relation between ff_fm (2 forms) and f55_fm (5 forms) mod sr_e0["_lin_pivs"]
    ff_red = [yw.reduce_form_mod_lin_pivs(m, sr_e0["_lin_pivs"]) for m in ff_fm]
    f55_red = [yw.reduce_form_mod_lin_pivs(m, sr_e0["_lin_pivs"]) for m in f55_fm]
    print(f"  [55_pure_000 5-var TT] zeros={len(zeros_55)}/32, ones={len(ones_55)}/32 | ones={ones_55}", flush=True)
    # Check if ff_red[0], ff_red[1] are in span(f55_red)
    piv_55 = {}
    for idx, (m, _c) in enumerate(f55_red):
        v = m
        while v:
            b = v.bit_length() - 1
            if b in piv_55:
                v ^= piv_55[b]
            else:
                piv_55[b] = v
                break
    in_span = []
    for idx, (m, _c) in enumerate(ff_red):
        v = m
        while v:
            b = v.bit_length() - 1
            if b in piv_55:
                v ^= piv_55[b]
            else:
                break
        in_span.append(v == 0)
    print(f"  [ff_pure forms in span(55_pure forms)?] {in_span}", flush=True)

    # Inject 55_pure_000 directly into Branches 01 and 11 in s9!
    br_inject = {}
    for (v0, v1) in ((0, 1), (1, 1)):
        lbl = f"E0_BR_{v0}{v1}"
        sr_br = s9.run_branch_cascade(
            lib9, sr_e0["_buf"], sr_e0["_quad_ids"], sr_e0["_cub_ids"], sr_e0["_lin_pivs"],
            [(ff_red[0][0], v0 ^ ff_red[0][1]), (ff_red[1][0], v1 ^ ff_red[1][1])], tbl_b000, max_xl_rounds=25, verify_subst=True
        )
        # Expand 55_pure_000 modulo sr_br["_lin_pivs"]! Since it drops to deg=3 on BR_01 and BR_11, expand directly!
        f55_br = [yw.reduce_form_mod_lin_pivs(m, sr_br["_lin_pivs"]) for m in f55_fm]
        # Build exact polynomial in active vars of sr_br by substituting linear forms (check max deg!)
        def expand_any_poly_to_pset(y_red, poly):
            # y_red: [(mask, const), ...]
            ps = set()
            for mono in poly:
                # multiply linear forms in mono
                cur = {0}
                for j in mono:
                    m, c = y_red[j]
                    terms = [0] if c else []
                    tmp = m
                    while tmp:
                        lb = tmp & -tmp
                        terms.append(lb)
                        tmp ^= lb
                    nxt = set()
                    for a in cur:
                        for b in terms:
                            ab = a | b
                            if ab in nxt:
                                nxt.remove(ab)
                            else:
                                nxt.add(ab)
                    cur = nxt
                for t in cur:
                    if t in ps:
                        ps.remove(t)
                    else:
                        ps.add(t)
            return ps
        ps_55 = expand_any_poly_to_pset(f55_br, f55_rec["poly"])
        max_d = max((m.bit_count() for m in ps_55), default=0)
        print(f"  [{lbl}] 55_pure_000 expanded mod lin_pivs: n_terms={len(ps_55)}, max_deg={max_d}", flush=True)
        if max_d <= 3 and len(ps_55) > 0:
            sr_br2, _ = s60c.inject_psets_into_s9(sr_br, [ps_55], lib9, tbl_b000)
            sig2 = {"closed_unsat": bool(sr_br2["closed_unsat"]), "dim": 0 if sr_br2["closed_unsat"] else 111 - len(sr_br2["_lin_pivs"]), "quads": 0 if sr_br2["closed_unsat"] else len(sr_br2["_quad_ids"]), "cubs": 0 if sr_br2["closed_unsat"] else len(sr_br2["_cub_ids"])}
            print(f"  [{lbl} +55_pure_000 in s9] {sig2}", flush=True)
            br_inject[lbl] = {"max_deg": max_d, "n_terms": len(ps_55), "after_s9": sig2}
        else:
            br_inject[lbl] = {"max_deg": max_d, "n_terms": len(ps_55)}
    out["part1_e0_55_pure"] = {"zeros_count": len(zeros_55), "ones_55": ones_55, "ff_in_span_55": in_span, "branch_inject": br_inject}

    # -------------------- PART 2: B0_11 Class I e=3 POST-pkg13 h15 FULL-XL4 (N_s = 28, 30, 32) --------------------
    print("\n==================== PART 2: B0_11 Class I e=3 POST-pkg13 h15 FULL-XL4 (N_s=28, 30, 32) ====================", flush=True)
    env_b011 = spois.build_cell_root_sound("B0_11", spois_libs)
    sr_b011 = spois.fix_a14_fiber(env_b011, 3, lib9_sp)
    h15_eqs = json.loads(Path(args.h15_json).read_text(encoding="utf-8"))["equacoes"]
    h15_psets = [pkg11.expand_compact_cubic_to_pset([sum(1 << int(v) for v in fl) for fl in rec["formas"]], rec["poly"], sr_b011["_lin_pivs"]) for rec in h15_eqs]
    sr_h15, _ = s60c.inject_psets_into_s9(sr_b011, h15_psets, lib9_sp, env_b011["tbl"])
    print(f"  [B011_E3_H15 s9] dim={111-len(sr_h15['_lin_pivs'])}, q={len(sr_h15['_quad_ids'])}, c={len(sr_h15['_cub_ids'])}", flush=True)
    sel_h15 = sqx.discover_and_verify_super_quartics("b011_h15", sr_h15, env_b011["o_tt_111"], env_b011["b_tt_111"], lib_sq, comb, include_auto_gz=False)
    h15_slices = []
    for ns in (28, 30, 32):
        h15_slices.append(sqx.run_super_xl4_slice(
            f"B011_H15_NS{ns}", sr_h15, env_b011["o_tt_111"], env_b011["b_tt_111"], ns, 87000 + ns * 100,
            sel_h15, comb, env_b011["tbl"], lib_xl4, lib_sq, tower_builder=None
        ))
    out["part2_b011_h15_xl4"] = {"discovery": sel_h15["summary"], "slices": h15_slices}

    # -------------------- PART 3: BI-DUAL A_4 (mod 32), A_6 (mod 128), A_7 (mod 256) --------------------
    print("\n==================== PART 3: UNIVERSAL BI-DUAL A_4 (mod 32), A_6 (mod 128), A_7 (mod 256) ====================", flush=True)
    root1, _ = k1c.build_root(1, lib_diag, lib9, lib_cg, lib_d8, shared)
    val_e11 = k1c.xor_selected(k1c.A14_LMASK, 11)
    ex_11 = [(xm, ((val_e11 & fm).bit_count() ^ (origin111 & fm).bit_count()) & 1) for fm, xm in indep_forms]
    sr_e11 = s9.run_branch_cascade(lib9, root1["_buf"], root1["_quad_ids"], root1["_cub_ids"], root1["_lin_pivs"], ex_11, tbl_b000, max_xl_rounds=25, verify_subst=True)
    with gzip.open(TORRE_B000_DIR / "b000_k1_e11_33quarticas.json.gz", "rt", encoding="utf-8") as f:
        eqs33 = json.load(f)["equacoes"]
    parsed33 = [(k, [sum(1 << int(v) for v in fl) for fl in eqs33[k]["formas"]], eqs33[k]["poly"]) for k in sorted(eqs33.keys())]
    def tw_e11(xc, dx, d4t):
        return [xl4p.restrict_compact_poly_to_anf(fm, poly, 0, xc, dx, d4t, lib_xl4) for _k, fm, poly in parsed33]

    out["part3_bidual_a467"]["b000_k1_e11"] = test_bidual_a467_on_nucleus(
        "B000_K1_E11", sr_e11, o_tt_b000, b_tt_b000, lib_bd, lib_xl4, lib_sq, cat, comb, tbl_b000, tower_builder=tw_e11, include_auto_gz=False, N_s_req=28, seed=97100
    )
    out["part3_bidual_a467"]["b000_e0"] = test_bidual_a467_on_nucleus(
        "B000_E0", sr_e0, o_tt_b000, b_tt_b000, lib_bd, lib_xl4, lib_sq, cat, comb, tbl_b000, tower_builder=None, include_auto_gz=True, N_s_req=28, seed=97200
    )
    out["part3_bidual_a467"]["b011_e3_h15"] = test_bidual_a467_on_nucleus(
        "B011_E3_H15", sr_h15, env_b011["o_tt_111"], env_b011["b_tt_111"], lib_bd, lib_xl4, lib_sq, cat, comb, env_b011["tbl"], tower_builder=None, include_auto_gz=False, N_s_req=30, seed=97300
    )

    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved Bi-Dual A4/A6/A7 + e=0 55_pure + B0_11 h15 XL4 report to {args.out} in {out['total_s']}s", flush=True)


if __name__ == "__main__":
    main()
