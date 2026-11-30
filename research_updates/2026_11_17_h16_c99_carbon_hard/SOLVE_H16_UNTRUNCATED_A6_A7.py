#!/usr/bin/env python3
"""
SOLVE_H16_UNTRUNCATED_A6_A7.py

Untruncated C/OpenMP FWHT16 scanner for the Universal Bi-Dual A_6 (mod 128) & A_7 (mod 256) tower!

Exact Walsh Identity (ZERO 256xFWHT8 needed — ONE fwht16 gives ALL 25,000+ equations in O(1) each!):
  - A_7 (dim-7 hyperplane H_g <= F_2^8):
      S_2 = W_f(alpha, 0) + W_f(alpha ^ g, g) == 0 (mod 512)   [bit 8 = 0]
  - A_6 (dim-6 subspace ker(g1, g2) <= F_2^8):
      S_4 = W_f(alpha, 0) + W_f(alpha^g1, g1) + W_f(alpha^g2, g2) + W_f(alpha^g1^g2, g1^g2) == 0 (mod 512) [bit 8 = 0]
  - General 2-dim affine Walsh flats A_2 = {u0, u0^d1, u0^d2, u0^d1^d2} <= F_2^16:
      S_4 = W_f(u0) + W_f(u0^d1) + W_f(u0^d2) + W_f(u0^d1^d2) == 0 (mod 512) [bit 8 = 0]

Protocol (100% UNTRUNCATED — 16-cube d5==0 filter runs FIRST on ALL ~25,000 equations!):
  1. Mandatory ZT #1: Asserts 0 / N_eq nonzero on Maiorana-McFarland degree-4 bent function!
  2. For each of the 5 nuclei (B0_00 K=1 e=11, B0_00 K=1 e=3, B0_00 e=0, B0_11 e=3 h15, B1_11 e=1 S11):
     - Runs 16-cube exact degree test (d3==0, d4==0, d5==0) across ALL ~25,000 equations with ZERO truncation!
     - Deduplicates ALL deg<=4 survivors via GF(2) on 1,024 random points (never hits ceiling!).
     - Evaluates ALL deduplicated deg<=4 survivors on B_4(N_s) with mandatory 8-pt ZT (0 mismatches!).
     - Tests exact incremental novelty mod (FULL-XL4_base + Tower + CG13..16 + AC_D8 + W_D8 + A_5)
       AND runs up to 3 rounds of FULL-XL4 feedback if ANY deg<=3 drops appear!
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
TORRE_B111_DIR = WORK_DIR / "b111_torre_inj"
sys.path.insert(0, str(WORK_DIR))

import SOLVE_STEP9_8BRANCH_CUBIC_DROP as s9
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_B000_K1_CASCADE as k1c
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import SOLVE_B111_TORRE_2ADICA as storre
import SOLVE_B111_S11_XL4_PROTO as xl4p
import SOLVE_B000_K1_PKG11_XL5_CASCADE as pkg11
import SOLVE_H16_SUPER_QUARTICS_XL4 as sqx


C_A6A7_SRC = r"""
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

// Each equation k has 2 or 4 uint16 indices: (w0[k], w1[k], w2[k], w3[k]).
// If w2[k] == 0xFFFF && w3[k] == 0xFFFF -> 2-term sum (A_7): (W[w0] + W[w1]) >> 8 & 1.
// Else -> 4-term sum (A_6 / A_2): (W[w0] + W[w1] + W[w2] + W[w3]) >> 8 & 1.
void eval_walsh_tuples_explicit_c(
    int N_pts,
    const uint64_t *tt_list,
    int n_eq,
    const uint16_t *w0, const uint16_t *w1, const uint16_t *w2, const uint16_t *w3,
    uint8_t *out_bits
) {
    if (n_eq == 0 || N_pts == 0) return;
    #pragma omp parallel
    {
        int32_t *W = (int32_t *)malloc(65536 * sizeof(int32_t));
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
            uint8_t *dst = out_bits + (size_t)p * n_eq;
            for (int k = 0; k < n_eq; k++) {
                int32_t s = W[w0[k]] + W[w1[k]];
                if (w2[k] != 0xFFFF) {
                    s += W[w2[k]] + W[w3[k]];
                }
                dst[k] = (uint8_t)((s >> 8) & 1);
            }
        }
        free(W);
    }
}

// Fast 16-cube exact degree classifier (512 pts) returning bitmask per eq:
//   bit 0 = nonzero on cubes
//   bit 1 = d5 == 0 (deg <= 4)
//   bit 2 = d4 == 0 (deg <= 3)
//   bit 3 = d3 == 0 (deg <= 2)
void classify_walsh_tuples_cubes_c(
    int n_cubes,
    const uint64_t *tt_cubes,   // [n_cubes * 32 * 1024]
    int n_eq,
    const uint16_t *w0, const uint16_t *w1, const uint16_t *w2, const uint16_t *w3,
    uint8_t *out_flags          // [n_eq]
) {
    int N_pts = n_cubes * 32;
    uint8_t *bits = (uint8_t *)malloc((size_t)N_pts * n_eq);
    eval_walsh_tuples_explicit_c(N_pts, tt_cubes, n_eq, w0, w1, w2, w3, bits);

    #pragma omp parallel for schedule(static)
    for (int k = 0; k < n_eq; k++) {
        int nz = 0, d5_nz = 0, d4_nz = 0, d3_nz = 0;
        for (int ci = 0; ci < n_cubes; ci++) {
            uint8_t x5 = 0, x4 = 0, x3 = 0;
            int base = ci * 32;
            for (int m = 0; m < 32; m++) {
                uint8_t b = bits[(size_t)(base + m) * n_eq + k];
                nz |= b;
                x5 ^= b;
                if (m < 16) x4 ^= b;
                if (m < 8)  x3 ^= b;
            }
            d5_nz |= x5;
            d4_nz |= x4;
            d3_nz |= x3;
        }
        uint8_t fl = 0;
        if (nz) fl |= 1;
        if (!d5_nz) fl |= 2;
        if (!d5_nz && !d4_nz) fl |= 4;
        if (!d5_nz && !d4_nz && !d3_nz) fl |= 8;
        out_flags[k] = fl;
    }
    free(bits);
}

// Evaluate selected deg<=4 Walsh tuples on B_4(N_s) and Mobius-transform to ANF rows!
void eval_walsh_tuples_b4_anf_c(
    int N_s, int N_col, int n_cw,
    const uint32_t *pt_mask, const int *pt_deg,
    const int *col_of_0, const int *col_of_1, const int *col_of_2, const int *col_of_3,
    const uint64_t *slice_orig_tt, const uint64_t *slice_dir_tt,
    int n_eq,
    const uint16_t *w0, const uint16_t *w1, const uint16_t *w2, const uint16_t *w3,
    uint64_t *out_anf
) {
    if (n_eq == 0) return;
    uint8_t *vals = (uint8_t *)malloc((size_t)N_col * n_eq);
    #pragma omp parallel
    {
        uint64_t tt[1024];
        int32_t *W = (int32_t *)malloc(65536 * sizeof(int32_t));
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
            uint8_t *dst = vals + (size_t)c * n_eq;
            for (int k = 0; k < n_eq; k++) {
                int32_t s = W[w0[k]] + W[w1[k]];
                if (w2[k] != 0xFFFF) s += W[w2[k]] + W[w3[k]];
                dst[k] = (uint8_t)((s >> 8) & 1);
            }
        }
        free(W);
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


def compile_a6a7_kernel(tag="h16_a6a7_fwht"):
    c_path = Path(f"/tmp/{tag}.c")
    so_path = Path(f"/tmp/{tag}.so")
    c_path.write_text(C_A6A7_SRC, encoding="utf-8")
    subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "-shared", "-fPIC", str(c_path), "-o", str(so_path)], check=True)
    lib = ctypes.CDLL(str(so_path))
    lib.eval_walsh_tuples_explicit_c.argtypes = [
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint64), ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint16), ctypes.POINTER(ctypes.c_uint16),
        ctypes.POINTER(ctypes.c_uint16), ctypes.POINTER(ctypes.c_uint16),
        ctypes.POINTER(ctypes.c_uint8),
    ]
    lib.classify_walsh_tuples_cubes_c.argtypes = [
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint64), ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint16), ctypes.POINTER(ctypes.c_uint16),
        ctypes.POINTER(ctypes.c_uint16), ctypes.POINTER(ctypes.c_uint16),
        ctypes.POINTER(ctypes.c_uint8),
    ]
    lib.eval_walsh_tuples_b4_anf_c.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint16), ctypes.POINTER(ctypes.c_uint16),
        ctypes.POINTER(ctypes.c_uint16), ctypes.POINTER(ctypes.c_uint16),
        ctypes.POINTER(ctypes.c_uint64),
    ]
    return lib


def ptr_i32(arr):
    return arr.ctypes.data_as(ctypes.POINTER(ctypes.c_int)) if len(arr) > 0 else ctypes.POINTER(ctypes.c_int)()


def ptr_u16(arr):
    return arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint16)) if len(arr) > 0 else ctypes.POINTER(ctypes.c_uint16)()


def rot8(x, k):
    k &= 7
    return ((x << k) | (x >> (8 - k))) & 0xFF


def build_untruncated_a6_a7_catalog(comb):
    """Build ~25,000 universal A_7 (mod 256) + A_6 (mod 128) + general 2-dim Walsh-flat equations!"""
    w0_l, w1_l, w2_l, w3_l, names, fams = [], [], [], [], [], []
    seen = set()

    def add2(fam, name, a, b):
        key = tuple(sorted((int(a), int(b))))
        if key in seen or a == b:
            return
        seen.add(key)
        w0_l.append(key[0]); w1_l.append(key[1]); w2_l.append(0xFFFF); w3_l.append(0xFFFF)
        names.append(name); fams.append(fam)

    def add4(fam, name, a, b, c, d):
        key = tuple(sorted((int(a), int(b), int(c), int(d))))
        if len(set(key)) != 4 or key in seen:
            return
        seen.add(key)
        w0_l.append(key[0]); w1_l.append(key[1]); w2_l.append(key[2]); w3_l.append(key[3])
        names.append(name); fams.append(fam)

    c8_nz = comb["c8_reps_nz"].tolist()
    c8_all = comb["c8_reps"].tolist()

    # 1. ALL A_7 hyperplanes (100% EXHAUSTIVE up to C_8 rotation): 35 C8-reps g x ALL 256 alpha!
    for g in c8_nz:
        for al in range(256):
            add2("A7", f"A7_g{g:02x}_a{al:02x}", al, (al ^ g) | (g << 8))

    # 2. ALL 28 coordinate A_6 subspaces x ALL 256 alpha (covers A6_c_0_4 and ALL coordinate pairs!)
    for i, j in combinations(range(8), 2):
        g1, g2 = (1 << i), (1 << j)
        g3 = g1 ^ g2
        for al in range(256):
            add4("A6_coord", f"A6c_{i}_{j}_a{al:02x}", al, (al ^ g1) | (g1 << 8), (al ^ g2) | (g2 << 8), (al ^ g3) | (g3 << 8))

    # 3. Rich structured non-coordinate A_6 subspaces: (g1 in C8-reps) x (g2 in structured/rotated) x 36 C8-rep alphas
    struct_g2 = [0x01, 0x02, 0x03, 0x05, 0x0f, 0x10, 0x11, 0x22, 0x33, 0x55, 0x77, 0xff]
    seen_2d = set()
    for g1 in c8_nz:
        cands_g2 = struct_g2 + [rot8(g1, 1), rot8(g1, 2), rot8(g1, 4)]
        for g2 in cands_g2:
            if g2 == 0 or g2 == g1:
                continue
            g3 = g1 ^ g2
            sub_key = tuple(sorted((g1, g2, g3)))
            if sub_key in seen_2d:
                continue
            seen_2d.add(sub_key)
            for al in c8_all:
                add4("A6_struct", f"A6s_{sub_key[0]:02x}_{sub_key[1]:02x}_a{al:02x}", al, (al ^ g1) | (g1 << 8), (al ^ g2) | (g2 << 8), (al ^ g3) | (g3 << 8))

    # 4. General 2-dim affine Walsh flats INSIDE Delta (u0=(z,z), d1=(g1,g1), d2=(g2,g2)) & off-Delta!
    for g1, g2 in combinations([0x01, 0x03, 0x05, 0x0f, 0x11, 0x33, 0x55, 0x77, 0xff], 2):
        g3 = g1 ^ g2
        if g3 == 0:
            continue
        d1, d2, d3 = g1 | (g1 << 8), g2 | (g2 << 8), g3 | (g3 << 8)
        for z in c8_all:
            u0 = z | (z << 8)
            add4("W4_Delta", f"W4D_{g1:02x}_{g2:02x}_z{z:02x}", u0, u0 ^ d1, u0 ^ d2, u0 ^ d3)

    return {
        "w0": np.array(w0_l, dtype=np.uint16),
        "w1": np.array(w1_l, dtype=np.uint16),
        "w2": np.array(w2_l, dtype=np.uint16),
        "w3": np.array(w3_l, dtype=np.uint16),
        "names": names,
        "fams": fams,
        "n_eq": len(w0_l),
    }


def zt_check_mm(lib_a, cat):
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
    lib_a.eval_walsh_tuples_explicit_c(
        1, tt_p.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        cat["n_eq"], ptr_u16(cat["w0"]), ptr_u16(cat["w1"]), ptr_u16(cat["w2"]), ptr_u16(cat["w3"]),
        out.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
    )
    nz = int(out.sum())
    assert nz == 0, f"CRITICAL MM ZT FAIL: {nz}/{cat['n_eq']} nonzero!"
    print(f"  [ZT #1 MAIORANA-MCFARLAND] 0/{cat['n_eq']} nonzero across ALL A7+A6+W4_Delta: PASS!", flush=True)


def run_nucleus(tag, sr_state, o_tt, b_tt, lib_a, lib_xl4, lib_sq, cat, comb, tbl_s9, tower_builder=None, include_auto_gz=False, N_s_req=28, seed=98000):
    t0 = time.perf_counter()
    f_act = sorted(i for i in range(111) if i not in sr_state["_lin_pivs"])
    d = len(f_act)
    orig_u8, basis_u8, _, _ = s60c.build_affine_tt_basis(o_tt, b_tt, sr_state["_lin_pivs"], f_act)
    orig_p = sqx.pack_tt_u8_to_u64(orig_u8)
    basis_p = np.vstack([sqx.pack_tt_u8_to_u64(basis_u8[i]) for i in range(d)])
    rng = random.Random(seed)

    # Step 1: UNTRUNCATED 16-cube classification on ALL ~25,000 equations FIRST!
    tc = time.perf_counter()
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
    flags = np.zeros(cat["n_eq"], dtype=np.uint8)
    lib_a.classify_walsh_tuples_cubes_c(
        n_cubes, tt_c.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        cat["n_eq"], ptr_u16(cat["w0"]), ptr_u16(cat["w1"]), ptr_u16(cat["w2"]), ptr_u16(cat["w3"]),
        flags.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
    )
    # Nonzero & deg<=4 candidates!
    d4_raw = [k for k in range(cat["n_eq"]) if (flags[k] & 1) and (flags[k] & 2)]
    d3_raw = [k for k in d4_raw if (flags[k] & 4)]
    d2_raw = [k for k in d4_raw if (flags[k] & 8)]
    fam_hist = {}
    for k in d4_raw:
        fm = cat["fams"][k]
        fam_hist[fm] = fam_hist.get(fm, 0) + 1
    print(f"\n  [{tag} UNTRUNCATED CUBE FILTER ({time.perf_counter()-tc:.2f}s)] total={cat['n_eq']} -> nz&deg<=4={len(d4_raw)} (deg<=3:{len(d3_raw)}, deg<=2:{len(d2_raw)}) | by_fam={fam_hist}", flush=True)

    # Step 2: Deduplicate ALL deg<=4 candidates on 1,024 random points (ZERO truncation!)
    if not d4_raw:
        return {"tag": tag, "nz_deg_le4": 0, "new_mod_all": 0}
    w0_d = np.ascontiguousarray(cat["w0"][d4_raw], dtype=np.uint16)
    w1_d = np.ascontiguousarray(cat["w1"][d4_raw], dtype=np.uint16)
    w2_d = np.ascontiguousarray(cat["w2"][d4_raw], dtype=np.uint16)
    w3_d = np.ascontiguousarray(cat["w3"][d4_raw], dtype=np.uint16)
    n_disc = 1024
    tt_d = np.empty((n_disc, 1024), dtype=np.uint64)
    for p in range(n_disc):
        t = orig_p.copy()
        for i in range(d):
            if rng.getrandbits(1):
                t ^= basis_p[i]
        tt_d[p] = t
    mat_d = np.zeros((n_disc, len(d4_raw)), dtype=np.uint8)
    lib_a.eval_walsh_tuples_explicit_c(
        n_disc, tt_d.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        len(d4_raw), ptr_u16(w0_d), ptr_u16(w1_d), ptr_u16(w2_d), ptr_u16(w3_d),
        mat_d.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
    )
    sel_sub = sqx.gf2_select_indep_rows(mat_d.T)
    assert len(sel_sub) < n_disc, f"[{tag}] HIT 1024 CEILING! len={len(sel_sub)}"
    sel_orig_idx = [d4_raw[i] for i in sel_sub]
    w0_s = np.ascontiguousarray(cat["w0"][sel_orig_idx], dtype=np.uint16)
    w1_s = np.ascontiguousarray(cat["w1"][sel_orig_idx], dtype=np.uint16)
    w2_s = np.ascontiguousarray(cat["w2"][sel_orig_idx], dtype=np.uint16)
    w3_s = np.ascontiguousarray(cat["w3"][sel_orig_idx], dtype=np.uint16)
    print(f"  [{tag} DEDUP] {len(d4_raw)} deg<=4 candidates -> {len(sel_orig_idx)} linearly independent (ceiling=1024, ZERO truncation!)", flush=True)

    # Step 3: FULL-XL4 novelty test on N_s_req slice on top of (XL4_base + Tower + CG13..16 + AC_D8 + W_D8 + A_5)!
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

    # Evaluate all sel_orig_idx on B_4(N_s) + 8-pt ZT!
    a67_mat = np.zeros((len(sel_orig_idx), n_cw), dtype=np.uint64)
    lib_a.eval_walsh_tuples_b4_anf_c(
        N_s, N_col, n_cw,
        deg4_tbl["pt_mask"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
        deg4_tbl["pt_deg"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_0"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_1"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_2"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        deg4_tbl["col_of_3"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        s_orig.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        s_dir.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        len(sel_orig_idx), ptr_u16(w0_s), ptr_u16(w1_s), ptr_u16(w2_s), ptr_u16(w3_s),
        a67_mat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
    )
    # 8-pt ZT check (drop any rare deg>4 false positive from 16-cube)
    test_us = [rng.getrandbits(N_s) for _ in range(8)]
    tt_zu = np.empty((8, 1024), dtype=np.uint64)
    for pi, um in enumerate(test_us):
        t = s_orig.copy()
        for i in range(N_s):
            if (um >> i) & 1:
                t ^= s_dir[i]
        tt_zu[pi] = t
    zt_v = np.zeros((8, len(sel_orig_idx)), dtype=np.uint8)
    lib_a.eval_walsh_tuples_explicit_c(
        8, tt_zu.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        len(sel_orig_idx), ptr_u16(w0_s), ptr_u16(w1_s), ptr_u16(w2_s), ptr_u16(w3_s),
        zt_v.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
    )
    valid_pos = []
    zt_drops = 0
    for pos in range(len(sel_orig_idx)):
        if all(xl4p.eval_anf_row_at_u(a67_mat[pos], um, deg4_tbl) == int(zt_v[pi, pos]) for pi, um in enumerate(test_us)):
            valid_pos.append(pos)
        else:
            zt_drops += 1

    # Echelonize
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
    def cdeg(cols):
        dd = {4: 0, 3: 0, 2: 0, 1: 0, 0: 0}
        for c in cols:
            dd[int(pt_deg[c])] += 1
        return dd
    def is_unsat():
        return bool(piv_idx[N_col - 1] >= 0)

    ins(q_rows)
    uq = [mulr(qr, i) for qr in q_rows for i in range(N_s)]
    ins(uq)
    for i in range(N_s):
        ins([mulr(uq[qi * N_s + i], j) for qi in range(len(q_rows)) for j in range(i + 1, N_s)])
    ins(c_rows)
    for i in range(N_s):
        ins([mulr(cr, i) for cr in c_rows])
    base_rk = int(n_pivs.value)
    c_known = ins(known_rows)
    known_rk = int(n_pivs.value)

    new_by_fam = {}
    new_cols = []
    new_names = []
    drop_le3_names = []
    for pos in valid_pos:
        oid = sel_orig_idx[pos]
        nc = ins([a67_mat[pos]])
        if nc:
            c = nc[0]
            dg = int(pt_deg[c])
            fm = cat["fams"][oid]
            new_by_fam[fm] = new_by_fam.get(fm, 0) + 1
            new_cols.append(c)
            if len(new_names) < 25:
                new_names.append(f"{cat['names'][oid]}(d={dg})")
            if dg <= 3:
                drop_le3_names.append({"name": cat["names"][oid], "fam": fm, "deg": dg})

    # Feedback on ALL deg<=3 drops (from known + new_cols)
    fb = []
    seeds = [c for c in (c_known + new_cols) if 1 <= int(pt_deg[c]) <= 3]
    for r_i in range(1, 4):
        if not seeds or is_unsat():
            break
        n_new = []
        for c in seeds:
            if is_unsat():
                break
            dg = int(pt_deg[c])
            prow = piv_buf[piv_idx[c]]
            u1 = [mulr(prow, i) for i in range(N_s)]
            n_new.extend(ins(u1))
            if dg <= 2 and not is_unsat():
                for i in range(N_s):
                    n_new.extend(ins([mulr(u1[i], j) for j in range(i + 1, N_s)]))
        fb.append({"round": r_i, "n_seeds": len(seeds), "new_rank": len(n_new), "by_deg": cdeg(n_new), "unsat": is_unsat()})
        seeds = [c for c in n_new if 1 <= int(pt_deg[c]) <= 3]

    res = {
        "tag": tag, "N_s": N_s, "N_col": N_col, "base_rk": base_rk, "known_added": known_rk - base_rk,
        "nz_deg_le4_raw": len(d4_raw), "dedup_deg_le4": len(sel_orig_idx), "zt_verified": len(valid_pos), "zt_dropped": zt_drops,
        "new_a6_a7_mod_all_known": len(new_cols), "new_by_fam": new_by_fam, "new_by_deg": cdeg(new_cols),
        "drop_le3_names": drop_le3_names, "new_sample": new_names,
        "fb": fb, "final_rk": int(n_pivs.value), "final_unsat": is_unsat(),
        "time_s": round(time.perf_counter() - t0, 2),
    }
    print(f"  [{tag} UNTRUNCATED A6+A7 FULL-XL4 N_s={N_s}] base={base_rk}/{N_col} +known={known_rk-base_rk} | *** +NEW_A6A7={len(new_cols)} (by_fam={new_by_fam}, by_deg={res['new_by_deg']}, drops<=3={len(drop_le3_names)}) *** | fb={[x['new_rank'] for x in fb]} | unsat={res['final_unsat']} ({res['time_s']}s)", flush=True)
    if new_names:
        print(f"    sample new: {new_names[:12]}", flush=True)
    if drop_le3_names:
        print(f"    *** DEG<=3 DROPS: {drop_le3_names[:15]} ***", flush=True)
    return res


def main():
    t0 = time.perf_counter()
    ap = argparse.ArgumentParser()
    ap.add_argument("--h15-json", type=str, required=True)
    ap.add_argument("--out", type=str, required=True)
    args = ap.parse_args()

    print("==================== H(16,4) UNTRUNCATED A_6 (mod 128) + A_7 (mod 256) FULL-XL4 SCANNER ====================", flush=True)
    lib_xl4 = xl4p.compile_xl4_kernel("h16_u67_xl4")
    lib_sq = sqx.compile_super_q_kernel("h16_u67_sq")
    lib_a = compile_a6a7_kernel("h16_u67_core")
    comb = sqx.build_combinatorial_tables()
    cat = build_untruncated_a6_a7_catalog(comb)
    fam_tot = {}
    for f in cat["fams"]:
        fam_tot[f] = fam_tot.get(f, 0) + 1
    print(f"Built untruncated Walsh-tuple catalog: {cat['n_eq']} universal equations | {fam_tot}", flush=True)
    zt_check_mm(lib_a, cat)

    b000_ctx = sqx.setup_b000_shared("h16_u67_b000")
    lib_diag, lib9, lib_cg, lib_d8, shared, indep_forms, origin111, k_mask, tbl_b000, o_tt_b000, b_tt_b000 = b000_ctx
    spois_libs = spois.compile_c_libs()
    lib9_sp = spois_libs[1]

    out = {"catalog_total": cat["n_eq"], "catalog_by_fam": fam_tot, "nuclei": {}}

    # 1. B0_00 K=1 e=11
    root1, _ = k1c.build_root(1, lib_diag, lib9, lib_cg, lib_d8, shared)
    val_e11 = k1c.xor_selected(k1c.A14_LMASK, 11)
    ex_11 = [(xm, ((val_e11 & fm).bit_count() ^ (origin111 & fm).bit_count()) & 1) for fm, xm in indep_forms]
    sr_e11 = s9.run_branch_cascade(lib9, root1["_buf"], root1["_quad_ids"], root1["_cub_ids"], root1["_lin_pivs"], ex_11, tbl_b000, max_xl_rounds=25, verify_subst=True)
    with gzip.open(TORRE_B000_DIR / "b000_k1_e11_33quarticas.json.gz", "rt", encoding="utf-8") as f:
        eqs33_e11 = json.load(f)["equacoes"]
    p33_e11 = [(k, [sum(1 << int(v) for v in fl) for fl in eqs33_e11[k]["formas"]], eqs33_e11[k]["poly"]) for k in sorted(eqs33_e11.keys())]
    def tw_e11(xc, dx, d4t):
        return [xl4p.restrict_compact_poly_to_anf(fm, poly, 0, xc, dx, d4t, lib_xl4) for _k, fm, poly in p33_e11]
    out["nuclei"]["b000_k1_e11"] = run_nucleus("B000_K1_E11", sr_e11, o_tt_b000, b_tt_b000, lib_a, lib_xl4, lib_sq, cat, comb, tbl_b000, tower_builder=tw_e11, include_auto_gz=False, N_s_req=28, seed=98100)

    # 2. B0_00 K=1 e=3 (Tipo B)
    val_e3 = k1c.xor_selected(k1c.A14_LMASK, 3)
    ex_3 = [(xm, ((val_e3 & fm).bit_count() ^ (origin111 & fm).bit_count()) & 1) for fm, xm in indep_forms]
    sr_e3 = s9.run_branch_cascade(lib9, root1["_buf"], root1["_quad_ids"], root1["_cub_ids"], root1["_lin_pivs"], ex_3, tbl_b000, max_xl_rounds=25, verify_subst=True)
    with gzip.open(TORRE_B000_DIR / "b000_k1_e3_33quarticas.json.gz", "rt", encoding="utf-8") as f:
        eqs33_e3 = json.load(f)["equacoes"]
    p33_e3 = [(k, [sum(1 << int(v) for v in fl) for fl in eqs33_e3[k]["formas"]], eqs33_e3[k]["poly"]) for k in sorted(eqs33_e3.keys())]
    def tw_e3(xc, dx, d4t):
        return [xl4p.restrict_compact_poly_to_anf(fm, poly, 0, xc, dx, d4t, lib_xl4) for _k, fm, poly in p33_e3]
    out["nuclei"]["b000_k1_e3"] = run_nucleus("B000_K1_E3", sr_e3, o_tt_b000, b_tt_b000, lib_a, lib_xl4, lib_sq, cat, comb, tbl_b000, tower_builder=tw_e3, include_auto_gz=False, N_s_req=28, seed=98200)

    # 3. B0_00 e=0 (Astra)
    root0, _ = k1c.build_root(0, lib_diag, lib9, lib_cg, lib_d8, shared)
    ex_0 = [(xm, (origin111 & fm).bit_count() & 1) for fm, xm in indep_forms]
    sr_e0 = s9.run_branch_cascade(lib9, root0["_buf"], root0["_quad_ids"], root0["_cub_ids"], root0["_lin_pivs"], ex_0, tbl_b000, max_xl_rounds=25, verify_subst=True)
    out["nuclei"]["b000_e0"] = run_nucleus("B000_E0", sr_e0, o_tt_b000, b_tt_b000, lib_a, lib_xl4, lib_sq, cat, comb, tbl_b000, tower_builder=None, include_auto_gz=True, N_s_req=28, seed=98300)

    # 4. B0_11 Class I e=3 h15 (N_s = 30)
    env_b011 = spois.build_cell_root_sound("B0_11", spois_libs)
    sr_b011 = spois.fix_a14_fiber(env_b011, 3, lib9_sp)
    h15_eqs = json.loads(Path(args.h15_json).read_text(encoding="utf-8"))["equacoes"]
    h15_psets = [pkg11.expand_compact_cubic_to_pset([sum(1 << int(v) for v in fl) for fl in rec["formas"]], rec["poly"], sr_b011["_lin_pivs"]) for rec in h15_eqs]
    sr_h15, _ = s60c.inject_psets_into_s9(sr_b011, h15_psets, lib9_sp, env_b011["tbl"])
    out["nuclei"]["b011_e3_h15"] = run_nucleus("B011_E3_H15", sr_h15, env_b011["o_tt_111"], env_b011["b_tt_111"], lib_a, lib_xl4, lib_sq, cat, comb, env_b011["tbl"], tower_builder=None, include_auto_gz=False, N_s_req=30, seed=98400)

    # 5. B1_11 e=1 S11_E0_0 + DIG16 (N_s = 32)
    lib_exp = ssig.compile_compact_expander()
    env_b111 = spois.build_cell_root_sound("B1_11", spois_libs)
    sr_base_b111, sr_pkg5 = storre.build_pkg5_sig_post_ac180("S11_E0_0", env_b111, spois_libs, lib_exp)
    f_act_b111 = set(i for i in range(111) if i not in sr_base_b111["_lin_pivs"])
    ps_univ, _, _ = storre.load_digito_psets(TORRE_B111_DIR / "inj_b111_e1_digito_universal.json", f_act_b111)
    ps_dig, _, _ = storre.load_digito_psets(TORRE_B111_DIR / "inj_b111_e1_s11_e0+0_digito.json", f_act_b111)
    sr_s11, _ = s60c.inject_psets_into_s9(sr_pkg5, ps_dig + ps_univ, lib9_sp, env_b111["tbl"])
    with gzip.open(TORRE_B111_DIR / "s11_torre_quarticas_compacta.json.gz", "rt", encoding="utf-8") as f:
        torre_data = json.load(f)
    def tw_b111(xc, dx, d4t):
        h0_c = torre_data["constantes_h0"]
        d16, d32 = {}, {}
        for z_hex, cinfo in sorted(torre_data["classes"].items()):
            fms = [sum(1 << int(v) for v in fl) for fl in cinfo["formas"]]
            d16[z_hex] = xl4p.restrict_compact_poly_to_anf(fms, cinfo["digito16"]["poly"], int(h0_c[z_hex][0]), xc, dx, d4t, lib_xl4)
            d32[z_hex] = xl4p.restrict_compact_poly_to_anf(fms, cinfo["digito32"]["poly"], int(h0_c[z_hex][1]), xc, dx, d4t, lib_xl4)
        rows = []
        for eq in torre_data["universais_21"]:
            acc = np.zeros(d4t["n_cw"], dtype=np.uint64)
            for z_hex, td in eq["termos"]:
                acc ^= d16[z_hex] if td == 16 else d32[z_hex]
            rows.append(acc)
        for z_hex in sorted(d32.keys()):
            rows.append(d32[z_hex])
        return rows
    out["nuclei"]["b111_s11"] = run_nucleus("B111_S11", sr_s11, env_b111["o_tt_111"], env_b111["b_tt_111"], lib_a, lib_xl4, lib_sq, cat, comb, env_b111["tbl"], tower_builder=tw_b111, include_auto_gz=False, N_s_req=32, seed=98500)

    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved untruncated A6+A7 FULL-XL4 report to {args.out} in {out['total_s']}s", flush=True)


if __name__ == "__main__":
    main()
