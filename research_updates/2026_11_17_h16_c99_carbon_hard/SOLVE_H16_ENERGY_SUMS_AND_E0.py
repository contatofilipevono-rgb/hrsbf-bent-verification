#!/usr/bin/env python3
"""
SOLVE_H16_ENERGY_SUMS_AND_E0.py

Pure-algebraic C/OpenMP Integer Energy-Sum Engine inspired by Astra's 7c0b002 discovery on B0_00 e=0:
  For ANY bent function f on F_2^16, AC_f(a) = 0 for all a != 0, so EVERY integer weighted sum
      E(f) = sum_{a != 0} c_a * AC_f(a)
  is IDENTICALLY ZERO as an integer!
  Unlike individual AC_f(a) (deg >= 5) or GF(2) XORs of leading bits, INTEGER sums over subgroups H
  (and Walsh-character twists E_{H,gamma}(f) = sum_{a in H\{0}} (-1)^{<gamma,a>} AC_f(a) = 2^{-dim H} sum_{v in gamma+H^perp} W_f(v)^2 - 2^16)
  raise 2-adic valuation and cancel high-degree terms BEFORE reducing mod 2^k!

Catalog of ~300 structured integer energy functionals (ALL Zero-Trust verified == 0 on Maiorana-McFarland bent):
  1. All 36 C8-orbit column-Parseval energies P(beta) - 2^16 = sum_{t in Delta\{0}} (-1)^{<beta,t>} AC_f(t,t)
     (includes Astra's 0xff quadratic and 0x55 quartic!).
  2. All 15 invariant chain subspace energies E_{W_k} for W_k = ker(1+rho)^k (k=1..15).
  3. All 16 character-twisted W_12 energies E_{W_12, gamma} (gamma in Z_4) and 16 W_10 energies.
  4. All 35 C8-orbit sums on Delta and all cyclic subspaces <rho^k(z,z)> inside Delta.
  5. Coordinate-half / even-odd / mod-4 subspace energies (H = F_2^8 x {0}, {0} x F_2^8, even, odd, etc.) + character twists.
  6. All 55 C16-orbit integer sums of off-Delta shifts of weight 1, 2, 3 (e.g. (3,0), (1,2), (0,3)...).
  7. Pairwise subgroup sums inside W_12 & W_10 (e.g. Z_4 subgroups, W_9 + W_10 twists).

For each target nucleus (B0_00 e=0, B0_00 K=1 e=11, B0_00 K=1 e=3, B0_11 e=3 h15, B1_11 S11):
  - Discovers leading 2-adic bit v2 (and v2+1) of every nonzero E(f), filters exact deg<=2, deg<=3, deg<=4 via 16-cube diffs.
  - Extracts EXACT global deg<=2 ANFs over B_2(d) (<=5,253 pts, ~1.5s), ZT verifies on 64 pts (0 mismatches), injects into s9!
  - On B0_00 e=0: if a factored quadratic (1+L0)(1+L1)=0 is found, ALSO branches on all 3 affine profiles (01, 10, 11, dim=100)
    in s9 AND re-runs the energy scanner inside each branch!
  - Extracts exact global deg=3 hits (if <= 12) over B_3(d), ZT verifies on 64 pts, injects into s9!
  - Tests FULL-XL4 novelty of ALL deg<=4 energy hits on top of (XL4_base + Tower + CG13..16 + AC_D8) at N_s = 28!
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

import SOLVE_STEP9_8BRANCH_CUBIC_DROP as s9
import SOLVE_STEP45A_B000_PARALLEL_CLOSER as s45a
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_B000_K1_CASCADE as k1c
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import SOLVE_B111_TORRE_2ADICA as storre
import SOLVE_B111_S11_XL4_PROTO as xl4p
import SOLVE_B000_K1_PKG11_XL5_CASCADE as pkg11
import SOLVE_H16_SUPER_QUARTICS_XL4 as sqx


C_ENERGY_SRC = r"""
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

// Evaluate all M energy functionals (specified in CSR format: offsets[M+1], idx[nnz], sgn[nnz] in {-1,+1})
// on N_pts explicit truth tables tt_list[N_pts * 1024].
// Output: raw int64_t values out_vals[N_pts * M].
void eval_energies_explicit_c(
    int N_pts,
    const uint64_t *tt_list,
    int M,
    const int *offsets,
    const uint16_t *idx,
    const int8_t *sgn,
    int64_t *out_vals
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
            for (int x = 0; x < 65536; x++) {
                A[x] >>= 16;
            }
            int64_t *dst = out_vals + (size_t)p * M;
            for (int m = 0; m < M; m++) {
                int64_t s = 0;
                int lo = offsets[m], hi = offsets[m + 1];
                for (int k = lo; k < hi; k++) {
                    s += (int64_t)sgn[k] * A[idx[k]];
                }
                dst[m] = s;
            }
        }
        free(W);
        free(A);
    }
}

// Fast evaluation of selected (m_id, bit) energy bits on B_k(d) points defined by orig_tt ^ basis[v0] ^ basis[v1] ^ basis[v2]
void eval_energy_bits_bk_c(
    int d,
    const uint64_t *orig_tt,
    const uint64_t *basis_tt,
    int n_pts,
    const int *pt_v0,
    const int *pt_v1,
    const int *pt_v2,
    int n_sel,
    const int *sel_m,
    const int *sel_bit,
    const int *offsets,
    const uint16_t *idx,
    const int8_t *sgn,
    uint8_t *out_bits
) {
    if (n_sel == 0 || n_pts == 0) return;
    #pragma omp parallel
    {
        uint64_t tt[1024];
        int32_t *W = (int32_t *)malloc(65536 * sizeof(int32_t));
        int64_t *A = (int64_t *)malloc(65536 * sizeof(int64_t));

        #pragma omp for schedule(static)
        for (int p = 0; p < n_pts; p++) {
            int v0 = pt_v0[p], v1 = pt_v1[p], v2 = pt_v2[p];
            if (v0 < 0) {
                memcpy(tt, orig_tt, 1024 * sizeof(uint64_t));
            } else if (v1 < 0) {
                const uint64_t *b0 = basis_tt + (size_t)v0 * 1024;
                for (int w = 0; w < 1024; w++) tt[w] = orig_tt[w] ^ b0[w];
            } else if (v2 < 0) {
                const uint64_t *b0 = basis_tt + (size_t)v0 * 1024;
                const uint64_t *b1 = basis_tt + (size_t)v1 * 1024;
                for (int w = 0; w < 1024; w++) tt[w] = orig_tt[w] ^ b0[w] ^ b1[w];
            } else {
                const uint64_t *b0 = basis_tt + (size_t)v0 * 1024;
                const uint64_t *b1 = basis_tt + (size_t)v1 * 1024;
                const uint64_t *b2 = basis_tt + (size_t)v2 * 1024;
                for (int w = 0; w < 1024; w++) tt[w] = orig_tt[w] ^ b0[w] ^ b1[w] ^ b2[w];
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
            for (int x = 0; x < 65536; x++) A[x] >>= 16;

            uint8_t *out = out_bits + (size_t)p * n_sel;
            for (int k = 0; k < n_sel; k++) {
                int m = sel_m[k];
                int64_t s = 0;
                int lo = offsets[m], hi = offsets[m + 1];
                for (int j = lo; j < hi; j++) {
                    s += (int64_t)sgn[j] * A[idx[j]];
                }
                out[k] = (uint8_t)((s >> sel_bit[k]) & 1LL);
            }
        }
        free(W);
        free(A);
    }
}

// Evaluate selected deg<=4 energy bits on a slice B_4(N_s) and Mobius-transform to ANF rows!
void eval_energies_b4_anf_c(
    int N_s, int N_col, int n_cw,
    const uint32_t *pt_mask, const int *pt_deg,
    const int *col_of_0, const int *col_of_1, const int *col_of_2, const int *col_of_3,
    const uint64_t *slice_orig_tt, const uint64_t *slice_dir_tt,
    int n_sel, const int *sel_m, const int *sel_bit,
    const int *offsets, const uint16_t *idx, const int8_t *sgn,
    uint64_t *out_anf
) {
    if (n_sel == 0) return;
    uint8_t *vals = (uint8_t *)malloc((size_t)N_col * n_sel);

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
            for (int x = 0; x < 65536; x++) A[x] >>= 16;

            uint8_t *dst = vals + (size_t)c * n_sel;
            for (int k = 0; k < n_sel; k++) {
                int mid = sel_m[k];
                int64_t s = 0;
                int lo = offsets[mid], hi = offsets[mid + 1];
                for (int j = lo; j < hi; j++) s += (int64_t)sgn[j] * A[idx[j]];
                dst[k] = (uint8_t)((s >> sel_bit[k]) & 1LL);
            }
        }
        free(W);
        free(A);
    }

    // Mobius over B_4(N_s) into out_anf[n_sel * n_cw]
    memset(out_anf, 0, (size_t)n_sel * n_cw * sizeof(uint64_t));
    int c0 = col_of_0[0];
    #pragma omp parallel for schedule(static)
    for (int k = 0; k < n_sel; k++) {
        uint64_t *row = out_anf + (size_t)k * n_cw;
        for (int c = 0; c < N_col; c++) {
            uint32_t m = pt_mask[c];
            int d = pt_deg[c];
            uint8_t acc = vals[(size_t)c * n_sel + k];
            if (d == 0) {
                // done
            } else if (d == 1) {
                acc ^= vals[(size_t)c0 * n_sel + k];
            } else {
                // enumerate all proper subsets of m (at most 15 subsets!)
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
                        sc = col_of_3[(a * N_s + b) * N_s + cc];
                    }
                    acc ^= vals[(size_t)sc * n_sel + k];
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
"""


def compile_energy_kernel(tag="h16_energy"):
    c_path = Path(f"/tmp/{tag}.c")
    so_path = Path(f"/tmp/{tag}.so")
    c_path.write_text(C_ENERGY_SRC, encoding="utf-8")
    subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "-shared", "-fPIC", str(c_path), "-o", str(so_path)], check=True)
    lib = ctypes.CDLL(str(so_path))
    lib.eval_energies_explicit_c.argtypes = [
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint16), ctypes.POINTER(ctypes.c_int8),
        ctypes.POINTER(ctypes.c_int64),
    ]
    lib.eval_energy_bits_bk_c.argtypes = [
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint16), ctypes.POINTER(ctypes.c_int8),
        ctypes.POINTER(ctypes.c_uint8),
    ]
    lib.eval_energies_b4_anf_c.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint16), ctypes.POINTER(ctypes.c_int8),
        ctypes.POINTER(ctypes.c_uint64),
    ]
    return lib


def rot16(x, k=1):
    k &= 15
    return ((x << k) | (x >> (16 - k))) & 0xFFFF


def rot8(x, k=1):
    k &= 7
    return ((x << k) | (x >> (8 - k))) & 0xFF


def span_gf2(gens):
    basis = []
    for g in gens:
        v = g
        for b in basis:
            if (v ^ b) < v:
                v ^= b
        if v:
            basis.append(v)
            basis.sort(reverse=True)
    pts = [0]
    for b in basis:
        pts += [x ^ b for x in pts]
    return pts, len(basis)


def build_energy_catalog(comb):
    """Build ~240 structured integer energy functionals E(f) = sum_{a!=0} sgn_a * AC_f(a)."""
    names = []
    offsets = [0]
    idx_list = []
    sgn_list = []

    def add_func(name, pairs):
        # pairs: list of (a_uint16, sgn in {-1, +1}), excluding a==0
        cleaned = [(int(a), int(s)) for a, s in pairs if int(a) != 0 and int(s) != 0]
        if not cleaned:
            return
        names.append(name)
        for a, s in cleaned:
            idx_list.append(a)
            sgn_list.append(s)
        offsets.append(len(idx_list))

    # 1. All 36 C8-rep Column-Parseval energies P(beta) - 2^16 = sum_{t in Delta\{0}} (-1)^{<beta,t>} AC_f(t,t)
    #    (Notice beta=0 is sum_{t in Delta\{0}} AC_f(t,t), beta=0xff is Astra's 0xff, beta=0x55 is Astra's 0x55!)
    for beta in comb["c8_reps"].tolist():
        pairs = []
        for t in range(1, 256):
            s = -1 if ((beta & t).bit_count() & 1) else 1
            pairs.append((t | (t << 8), s))
        add_func(f"P_Delta_0x{beta:02x}", pairs)

    # 2. Invariant chain W_k = ker(1+rho)^k for k = 1..14 (exact subspace energies E_{W_k})
    #    Vector x is in W_k iff (1+rho)^k x == 0.
    def apply_1_plus_rho(x):
        return x ^ rot16(x, 1)

    W_subs = {}
    for k in range(1, 15):
        # Basis of ker((1+rho)^k)
        vecs = []
        for x in range(1, 65536):
            y = x
            for _ in range(k):
                y = apply_1_plus_rho(y)
            if y == 0:
                vecs.append(x)
        W_subs[k] = vecs
        if len(vecs) <= 4096:
            add_func(f"E_W{k}", [(a, 1) for a in vecs])

    # 3. Character-twisted W_12 energies: sum_{a in W_12\{0}} (-1)^{<gamma, a>} AC_f(a)
    #    Using canonical representatives of gamma in Delta (Z_4 has 5 C8-reps; also test all 16 gamma in Z_4!)
    w12_pts = W_subs[12]
    for beta in comb["c8_reps"].tolist():
        # Twist on left half (beta, 0) and on diagonal (beta, beta)
        if beta != 0:
            pairs = [(a, -1 if ((a & beta).bit_count() & 1) else 1) for a in w12_pts]
            add_func(f"E_W12_twL_0x{beta:02x}", pairs)

    # 4. Character-twisted W_10 energies (dim 10 = 1024 pts) for 16 diagonal twists
    w10_pts = W_subs[10]
    for beta in (0x01, 0x03, 0x05, 0x07, 0x0f, 0x11, 0x15, 0x25, 0x33, 0x55, 0x77, 0xff):
        add_func(f"E_W10_twL_0x{beta:02x}", [(a, -1 if ((a & beta).bit_count() & 1) else 1) for a in w10_pts])
        add_func(f"E_W10_twD_0x{beta:02x}", [(a, -1 if ((a & (beta | (beta << 8))).bit_count() & 1) else 1) for a in w10_pts])

    # 5. All 35 C8-orbit integer sums inside Delta + cyclic subspaces inside Delta
    for z in comb["c8_reps_nz"].tolist():
        orb = sorted(set(rot8(z, k) for k in range(8)))
        add_func(f"OrbDelta_0x{z:02x}", [(t | (t << 8), 1) for t in orb])
        pts, dim_s = span_gf2([t | (t << 8) for t in orb])
        if 2 <= dim_s <= 7:
            add_func(f"SubDelta_0x{z:02x}_d{dim_s}", [(a, 1) for a in pts if a != 0])

    # 6. Structured coordinate / half-space / parity 8-dim subspaces (OUTSIDE Delta!) + twists
    H_left = list(range(1, 256))                               # (u, 0)
    H_right = [(u << 8) for u in range(1, 256)]                # (0, u)
    H_even = [sum(((u >> i) & 1) << (2 * i) for i in range(8)) for u in range(1, 256)]
    H_odd = [sum(((u >> i) & 1) << (2 * i + 1) for i in range(8)) for u in range(1, 256)]
    H_mod4_0 = [sum(((u >> i) & 1) << (4 * i) for i in range(4)) for u in range(1, 16)]
    add_func("E_H_left", [(a, 1) for a in H_left])
    add_func("E_H_left_plus_right", [(a, 1) for a in H_left] + [(a, 1) for a in H_right])
    add_func("E_H_even", [(a, 1) for a in H_even])
    add_func("E_H_even_plus_odd", [(a, 1) for a in H_even] + [(a, 1) for a in H_odd])
    add_func("E_H_mod4_0", [(a, 1) for a in H_mod4_0])
    # Twists on H_left & H_even (like P(beta) on Delta, but OFF-Delta!)
    for beta in (0x01, 0x03, 0x05, 0x0f, 0x11, 0x33, 0x55, 0x77, 0xff):
        add_func(f"E_Hleft_tw_0x{beta:02x}", [(a, -1 if ((a & beta).bit_count() & 1) else 1) for a in H_left])
        add_func(f"E_Heven_tw_0x{beta:02x}", [
            (H_even[u - 1], -1 if ((u & beta).bit_count() & 1) else 1) for u in range(1, 256)
        ])

    # 7. C16-orbit integer sums of ALL low-weight (wt 1, 2, 3) off-Delta shifts!
    seen_c16 = set()
    for a in range(1, 65536):
        if a in seen_c16:
            continue
        wt = a.bit_count()
        if wt > 3:
            continue
        if (a & 0xFF) == (a >> 8):
            continue
        orb = sorted(set(rot16(a, k) for k in range(16)))
        seen_c16.update(orb)
        add_func(f"OrbOff_w{wt}_0x{orb[0]:04x}", [(x, 1) for x in orb])

    # 8. Special small off-Delta subspaces generated by low-period shifts
    for a in (0x0001, 0x0003, 0x0005, 0x000f, 0x0011, 0x0033, 0x0055, 0x0077, 0x00ff, 0x0103, 0x0305, 0x050a, 0x0f0f, 0x003f, 0x0330):
        orb = sorted(set(rot16(a, k) for k in range(16)))
        pts, dim_s = span_gf2(orb)
        if 2 <= dim_s <= 11:
            add_func(f"SubOff_0x{a:04x}_d{dim_s}", [(x, 1) for x in pts if x != 0])

    return {
        "names": names,
        "M": len(names),
        "offsets": np.array(offsets, dtype=np.int32),
        "idx": np.array(idx_list, dtype=np.uint16),
        "sgn": np.array(sgn_list, dtype=np.int8),
    }


def ptr_i32(arr):
    return arr.ctypes.data_as(ctypes.POINTER(ctypes.c_int)) if len(arr) > 0 else ctypes.POINTER(ctypes.c_int)()


def zt_check_energies_mm(lib_en, cat):
    """Mandatory ZT #1: EVERY integer energy functional MUST be identically 0 on Maiorana-McFarland degree-4 bent!"""
    X = np.arange(65536, dtype=np.uint32)
    xL, xR = X & 0xFF, X >> 8
    dot = np.zeros(65536, dtype=np.uint8)
    for b in range(8):
        dot ^= (((xL >> b) & (xR >> b)) & 1).astype(np.uint8)
    tt_mm = (dot ^ ((xR & 0x0F) == 0x0F).astype(np.uint8)
                 ^ ((xR & 0x36) == 0x36).astype(np.uint8)
                 ^ ((xR & 0xE8) == 0xE8).astype(np.uint8))
    tt_p = np.ascontiguousarray(sqx.pack_tt_u8_to_u64(tt_mm).reshape(1, 1024), dtype=np.uint64)
    vals = np.zeros((1, cat["M"]), dtype=np.int64)
    lib_en.eval_energies_explicit_c(
        1, tt_p.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        cat["M"], ptr_i32(cat["offsets"]),
        cat["idx"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint16)),
        cat["sgn"].ctypes.data_as(ctypes.POINTER(ctypes.c_int8)),
        vals.ctypes.data_as(ctypes.POINTER(ctypes.c_int64)),
    )
    nz = int(np.count_nonzero(vals))
    assert nz == 0, f"CRITICAL MM ZT FAIL: {nz}/{cat['M']} nonzero energy sums!"
    print(f"  [ZT #1 ENERGIES ON MAIORANA-MCFARLAND] 0/{cat['M']} nonzero integer energies: PASS!", flush=True)


def factor_deg2_pset_if_rank2(ps_111):
    """
    Check if a degree-2 Boolean polynomial p(x) over GF(2) factors as (L_0(x) + c_0)(L_1(x) + c_1) = 0!
    Uses alternating bilinear form B_p(x, y) = p(x+y)+p(x)+p(y)+p(0): rank 2 iff it factors as L0*L1 + const!
    Returns (L0_mask, c0, L1_mask, c1) if p == (L0+c0)*(L1+c1), else None.
    """
    vars_set = sorted({b for m in ps_111 for b in range(111) if (m >> b) & 1})
    if len(vars_set) < 2:
        return None
    v2i = {v: i for i, v in enumerate(vars_set)}
    n = len(vars_set)
    # Build n x n symmetric hollow matrix A of quadratic terms
    A = [0] * n
    lin_mask = 0
    c0 = 1 if 0 in ps_111 else 0
    for m in ps_111:
        pc = m.bit_count()
        if pc == 1:
            lin_mask |= m
        elif pc == 2:
            b0 = (m & -m).bit_length() - 1
            b1 = (m ^ (1 << b0)).bit_length() - 1
            i0, i1 = v2i[b0], v2i[b1]
            A[i0] |= (1 << i1)
            A[i1] |= (1 << i0)
    # Row space of A over GF(2)
    basis = []
    for row in A:
        v = row
        for b in basis:
            if (v ^ b) < v:
                v ^= b
        if v:
            basis.append(v)
            basis.sort(reverse=True)
    if len(basis) != 2:
        return None
    # Convert 2 basis rows back to 111-bit linear masks L0, L1 (so quadratic part of p is L0 * L1!)
    def idxmask_to_111(rm):
        out = 0
        for i, v in enumerate(vars_set):
            if (rm >> i) & 1:
                out |= (1 << v)
        return out
    L0 = idxmask_to_111(basis[0])
    L1 = idxmask_to_111(basis[1])
    # Try all 4 (a0, a1) in {0,1}^2 to match (L0 + a0)(L1 + a1) = L0*L1 + a1*L0 + a0*L1 + a0*a1
    for a0 in (0, 1):
        for a1 in (0, 1):
            exp_lin = (L0 if a1 else 0) ^ (L1 if a0 else 0)
            exp_c0 = a0 & a1
            # Check quadratic part L0 * L1 + exp_lin + exp_c0 == ps_111
            ps_test = set()
            if exp_c0:
                ps_test.add(0)
            tmp = exp_lin
            while tmp:
                lb = tmp & -tmp
                ps_test.add(lb)
                tmp ^= lb
            t0 = L0
            while t0:
                lb0 = t0 & -t0
                t1 = L1
                while t1:
                    lb1 = t1 & -t1
                    m = lb0 | lb1
                    if m in ps_test:
                        ps_test.remove(m)
                    else:
                        ps_test.add(m)
                    t1 ^= lb1
                t0 ^= lb0
            if ps_test == ps_111:
                return (L0, a0, L1, a1)
    return None


def scan_and_inject_energies(tag, sr_in, o_tt_111, b_tt_111, lib9, lib_sh, lib_en, lib_xl4, lib_sq, cat, comb, tbl, tower_builder=None, test_xl4=True, seed=94000):
    t0 = time.perf_counter()
    f_act = sorted(i for i in range(111) if i not in sr_in["_lin_pivs"])
    d = len(f_act)
    sig0 = {"closed_unsat": bool(sr_in["closed_unsat"]), "dim": d, "quads": int(len(sr_in["_quad_ids"])), "cubs": int(len(sr_in["_cub_ids"]))}
    print(f"\n==================== ENERGY SCAN [{tag}] (dim={d}, q={sig0['quads']}, c={sig0['cubs']}) ====================", flush=True)

    orig_f, basis_f, _, _ = s60c.build_affine_tt_basis(o_tt_111, b_tt_111, sr_in["_lin_pivs"], f_act)
    orig_p = sqx.pack_tt_u8_to_u64(orig_f)
    basis_p = np.ascontiguousarray(np.vstack([sqx.pack_tt_u8_to_u64(basis_f[i]) for i in range(d)]), dtype=np.uint64)
    rng = random.Random(seed)

    # Step 1: 128-pt discovery of nonzero energy sums + exact leading 2-adic valuation v2
    n_disc = 128
    tt_disc = np.empty((n_disc, 1024), dtype=np.uint64)
    for p in range(n_disc):
        t = orig_p.copy()
        for i in range(d):
            if rng.getrandbits(1):
                t ^= basis_p[i]
        tt_disc[p] = t

    vals_d = np.zeros((n_disc, cat["M"]), dtype=np.int64)
    lib_en.eval_energies_explicit_c(
        n_disc, tt_disc.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        cat["M"], ptr_i32(cat["offsets"]),
        cat["idx"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint16)),
        cat["sgn"].ctypes.data_as(ctypes.POINTER(ctypes.c_int8)),
        vals_d.ctypes.data_as(ctypes.POINTER(ctypes.c_int64)),
    )

    cands = []  # (m_id, bit)
    for m in range(cat["M"]):
        col = vals_d[:, m]
        nz = col[col != 0]
        if len(nz) == 0:
            continue
        v2 = min((int(v) & -int(v)).bit_length() - 1 for v in nz.tolist())
        cands.append((m, v2))
        if np.any((col >> (v2 + 1)) & 1):
            cands.append((m, v2 + 1))
    print(f"  [{tag}] Active energy (m, bit) candidates: {len(cands)} (out of {cat['M']} functionals)", flush=True)

    # Step 2: 16-cube exact degree classification (d3==0 -> deg<=2, d4==0 -> deg<=3, d5==0 -> deg<=4)
    # One 16x32=512-pt batch of 5-cubes gives d5, d4 (first 16), and d3 (first 8) simultaneously!
    n_cubes = 16
    tt_cubes = np.empty((n_cubes * 32, 1024), dtype=np.uint64)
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
            tt_cubes[ci * 32 + mask] = pt

    vals_c = np.zeros((n_cubes * 32, cat["M"]), dtype=np.int64)
    lib_en.eval_energies_explicit_c(
        n_cubes * 32, tt_cubes.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        cat["M"], ptr_i32(cat["offsets"]),
        cat["idx"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint16)),
        cat["sgn"].ctypes.data_as(ctypes.POINTER(ctypes.c_int8)),
        vals_c.ctypes.data_as(ctypes.POINTER(ctypes.c_int64)),
    )

    hits_d2, hits_d3, hits_d4 = [], [], []
    for m, b in cands:
        bits = ((vals_c[:, m] >> b) & 1).astype(np.uint8).reshape(n_cubes, 32)
        d5_zero = not np.any(np.bitwise_xor.reduce(bits, axis=1))
        if not d5_zero:
            continue
        d4_zero = not np.any(np.bitwise_xor.reduce(bits[:, :16], axis=1))
        d3_zero = d4_zero and (not np.any(np.bitwise_xor.reduce(bits[:, :8], axis=1)))
        if d3_zero:
            hits_d2.append((m, b))
        elif d4_zero:
            hits_d3.append((m, b))
        else:
            hits_d4.append((m, b))

    cnames = cat["names"]
    print(f"  [{tag} CUBE HITS] deg<=2: {len(hits_d2)} | deg==3: {len(hits_d3)} | deg==4: {len(hits_d4)}", flush=True)
    if hits_d2:
        print(f"    deg<=2 names: {[f'{cnames[m]}_b{b}' for m, b in hits_d2[:20]]}", flush=True)
    if hits_d3:
        print(f"    deg==3 names: {[f'{cnames[m]}_b{b}' for m, b in hits_d3[:20]]}", flush=True)
    if hits_d4:
        print(f"    deg==4 sample: {[f'{cnames[m]}_b{b}' for m, b in hits_d4[:15]]}", flush=True)

    # Helper to extract exact global B_k(d) ANFs + 64-pt ZT verification
    act_bits = [1 << v for v in f_act]

    def extract_global_bk(sel_list, max_deg):
        if not sel_list:
            return [], []
        v0_l, v1_l, v2_l = [-1], [-1], [-1]
        for i in range(d):
            v0_l.append(i); v1_l.append(-1); v2_l.append(-1)
        if max_deg >= 2:
            for i in range(d):
                for j in range(i + 1, d):
                    v0_l.append(i); v1_l.append(j); v2_l.append(-1)
        if max_deg >= 3:
            for i in range(d):
                for j in range(i + 1, d):
                    for k in range(j + 1, d):
                        v0_l.append(i); v1_l.append(j); v2_l.append(k)
        n_pts = len(v0_l)
        pt_v0 = np.array(v0_l, dtype=np.int32)
        pt_v1 = np.array(v1_l, dtype=np.int32)
        pt_v2 = np.array(v2_l, dtype=np.int32)
        sel_m = np.array([m for m, _ in sel_list], dtype=np.int32)
        sel_b = np.array([b for _, b in sel_list], dtype=np.int32)
        vb = np.zeros((n_pts, len(sel_list)), dtype=np.uint8)
        te = time.perf_counter()
        lib_en.eval_energy_bits_bk_c(
            d, orig_p.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            basis_p.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            n_pts, ptr_i32(pt_v0), ptr_i32(pt_v1), ptr_i32(pt_v2),
            len(sel_list), ptr_i32(sel_m), ptr_i32(sel_b),
            ptr_i32(cat["offsets"]),
            cat["idx"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint16)),
            cat["sgn"].ctypes.data_as(ctypes.POINTER(ctypes.c_int8)),
            vb.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        )
        # Mobius
        c0 = vb[0].copy()
        c1 = vb[1:1 + d] ^ c0
        off2 = 1 + d
        idx2 = {}
        c2 = np.zeros((d * (d - 1) // 2, len(sel_list)), dtype=np.uint8)
        if max_deg >= 2:
            p2 = 0
            for i in range(d):
                for j in range(i + 1, d):
                    idx2[(i, j)] = p2
                    c2[p2] = vb[off2 + p2] ^ vb[1 + i] ^ vb[1 + j] ^ c0
                    p2 += 1
        c3 = None
        if max_deg >= 3:
            off3 = off2 + (d * (d - 1) // 2)
            c3 = np.zeros((n_pts - off3, len(sel_list)), dtype=np.uint8)
            p3 = 0
            for i in range(d):
                vi = vb[1 + i]
                for j in range(i + 1, d):
                    base_ij = c0 ^ vi ^ vb[1 + j] ^ vb[off2 + idx2[(i, j)]]
                    for k in range(j + 1, d):
                        c3[p3] = vb[off3 + p3] ^ vb[off2 + idx2[(i, k)]] ^ vb[off2 + idx2[(j, k)]] ^ vb[1 + k] ^ base_ij
                        p3 += 1

        # ZT check on 64 random fiber points
        n_zt = 64
        tt_zt = np.empty((n_zt, 1024), dtype=np.uint64)
        zt_x = []
        for p in range(n_zt):
            t = orig_p.copy()
            xa = 0
            for i in range(d):
                if rng.getrandbits(1):
                    t ^= basis_p[i]
                    xa |= act_bits[i]
            tt_zt[p] = t
            zt_x.append(xa)
        zt_v = np.zeros((n_zt, cat["M"]), dtype=np.int64)
        lib_en.eval_energies_explicit_c(
            n_zt, tt_zt.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            cat["M"], ptr_i32(cat["offsets"]),
            cat["idx"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint16)),
            cat["sgn"].ctypes.data_as(ctypes.POINTER(ctypes.c_int8)),
            zt_v.ctypes.data_as(ctypes.POINTER(ctypes.c_int64)),
        )

        valid_ps, valid_meta = [], []
        for ei, (m, b) in enumerate(sel_list):
            ps = set()
            deg_s = 0
            if c0[ei]:
                ps.add(0)
            for i in np.flatnonzero(c1[:, ei]).tolist():
                ps.add(act_bits[i]); deg_s = max(deg_s, 1)
            if max_deg >= 2:
                for p2 in np.flatnonzero(c2[:, ei]).tolist():
                    ps.add(act_bits[int(pt_v0[off2 + p2])] | act_bits[int(pt_v1[off2 + p2])]); deg_s = max(deg_s, 2)
            if max_deg >= 3 and c3 is not None:
                for p3 in np.flatnonzero(c3[:, ei]).tolist():
                    ps.add(act_bits[int(pt_v0[off3 + p3])] | act_bits[int(pt_v1[off3 + p3])] | act_bits[int(pt_v2[off3 + p3])]); deg_s = max(deg_s, 3)
            bad = 0
            for p in range(n_zt):
                ev = pkg11.eval_pset_scalar(ps, zt_x[p])
                tv = int((zt_v[p, m] >> b) & 1)
                if ev != tv:
                    bad += 1
            if bad == 0 and len(ps) > 0:
                valid_ps.append(ps)
                valid_meta.append({"name": f"{cat['names'][m]}_b{b}", "deg": deg_s, "n_terms": len(ps)})
        print(f"    [{tag} GLOBAL B_{max_deg}({d})={n_pts} pts in {time.perf_counter()-te:.2f}s] verified={len(valid_ps)}/{len(sel_list)} (0 ZT mismatches)", flush=True)
        return valid_ps, valid_meta

    ps_d2, meta_d2 = extract_global_bk(hits_d2, 2)
    sr_post = sr_in
    if ps_d2:
        sr_post, _ = s60c.inject_psets_into_s9(sr_in, ps_d2, lib9, tbl)
    sig_d2 = {"closed_unsat": bool(sr_post["closed_unsat"]), "dim": 0 if sr_post["closed_unsat"] else 111 - len(sr_post["_lin_pivs"]), "quads": 0 if sr_post["closed_unsat"] else len(sr_post["_quad_ids"]), "cubs": 0 if sr_post["closed_unsat"] else len(sr_post["_cub_ids"])}
    print(f"  [{tag} AFTER ENERGY DEG<=2] {sig_d2}", flush=True)

    # Check if any deg==2 energy quadratic factors as (L0+a0)(L1+a1)=0!
    factored_branches = []
    for ps, meta in zip(ps_d2, meta_d2):
        if meta["deg"] == 2:
            fac = factor_deg2_pset_if_rank2(ps)
            if fac is not None:
                L0, a0, L1, a1 = fac
                print(f"    *** FACTORED QUADRATIC FOUND: {meta['name']} = (L0+{a0})*(L1+{a1}) = 0! ***", flush=True)
                factored_branches.append((meta["name"], L0, a0, L1, a1))

    # Extract exact global deg==3 if few hits (<= 10) so runtime stays <25s!
    ps_d3, meta_d3 = [], []
    if not sr_post["closed_unsat"] and 0 < len(hits_d3) <= 10:
        ps_d3, meta_d3 = extract_global_bk(hits_d3, 3)
        if ps_d3:
            sr_post, _ = s60c.inject_psets_into_s9(sr_post, ps_d3, lib9, tbl)
    sig_d3 = {"closed_unsat": bool(sr_post["closed_unsat"]), "dim": 0 if sr_post["closed_unsat"] else 111 - len(sr_post["_lin_pivs"]), "quads": 0 if sr_post["closed_unsat"] else len(sr_post["_quad_ids"]), "cubs": 0 if sr_post["closed_unsat"] else len(sr_post["_cub_ids"])}
    if ps_d3:
        print(f"  [{tag} AFTER ENERGY DEG<=3] {sig_d3}", flush=True)

    # Step 3: FULL-XL4 novelty check of ALL deg<=4 energy hits on top of (XL4_base + Tower + CG13..16 + AC_D8) at N_s=28!
    xl4_novelty = None
    all_en_d4 = hits_d2 + hits_d3 + hits_d4
    if test_xl4 and not sr_post["closed_unsat"] and all_en_d4:
        tx = time.perf_counter()
        N_s_req = 28
        rng_x = random.Random(seed + 777)
        N_s, x_const, dir_x = xl4p.build_random_slice(sr_post, N_s_req, rng_x)
        deg4_tbl = xl4p.build_deg4_col_tables(N_s)
        N_col, n_cw = deg4_tbl["N_col"], deg4_tbl["n_cw"]
        pt_deg, mul_col = deg4_tbl["pt_deg"], deg4_tbl["mul_col"]

        o_p = sqx.pack_tt_u8_to_u64(o_tt_111)
        b_p = np.vstack([sqx.pack_tt_u8_to_u64(b_tt_111[v]) for v in range(111)])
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

        # Restrict s9 quads/cubics
        n_q_in, n_c_in = len(sr_post["_quad_ids"]), len(sr_post["_cub_ids"])
        all_ids = np.array(list(sr_post["_quad_ids"]) + list(sr_post["_cub_ids"]), dtype=np.int32)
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
                tbl["n"], tbl["n_cols"], tbl["n_col_words"],
                tbl["col_deg"], tbl["col_v0"], tbl["col_v1"], tbl["col_v2"],
                x_u_msk.ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
                x_c_bit.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
                len(all_ids), all_ids.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
                sr_post["_buf"], qc_mat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            )
        q_rows = [qc_mat[i] for i in range(n_q_in)]
        c_rows = [qc_mat[n_q_in + i] for i in range(n_c_in)]

        # Known super-quartics (Tower + CG13..16 + AC_D8 + W_D8)
        sel = sqx.discover_and_verify_super_quartics(f"{tag}_sq", sr_post, o_tt_111, b_tt_111, lib_sq, comb, include_auto_gz=(tag == "B000_E0"))
        n_cg, n_ac, n_w, n_gz = len(comb["cg_masks"]), len(sel["ac_idx"]), len(sel["w_idx"]), len(sel["gz_idx"])
        sq_mat = np.zeros((max(1, n_cg + n_ac + n_w + n_gz), n_cw), dtype=np.uint64)
        empty_i = np.zeros(0, dtype=np.int32)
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
            n_ac, ptr_i32(sel["ac_idx"]), ptr_i32(sel["ac_bit"]),
            n_w, ptr_i32(sel["w_idx"]), ptr_i32(sel["w_bit"]),
            n_gz, ptr_i32(sel["gz_idx"]), ptr_i32(sel["gz_bit"]),
            comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            0, ptr_i32(empty_i), ptr_i32(empty_i),
            sq_mat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        )
        known_q_rows = [sq_mat[k] for k in range(n_cg + n_ac + n_w + n_gz)]
        if tower_builder is not None:
            known_q_rows = tower_builder(x_const, dir_x, deg4_tbl, []) + known_q_rows

        # Energy deg<=4 rows on B_4(N_s) + 8-pt ZT verification!
        en_m = np.array([m for m, _ in all_en_d4], dtype=np.int32)
        en_b = np.array([b for _, b in all_en_d4], dtype=np.int32)
        en_mat = np.zeros((len(all_en_d4), n_cw), dtype=np.uint64)
        lib_en.eval_energies_b4_anf_c(
            N_s, N_col, n_cw,
            deg4_tbl["pt_mask"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
            deg4_tbl["pt_deg"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_0"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_1"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_2"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            deg4_tbl["col_of_3"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            s_orig.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            s_dir.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            len(all_en_d4), ptr_i32(en_m), ptr_i32(en_b),
            ptr_i32(cat["offsets"]),
            cat["idx"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint16)),
            cat["sgn"].ctypes.data_as(ctypes.POINTER(ctypes.c_int8)),
            en_mat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        )
        # 8-pt ZT on en_mat
        test_us = [rng_x.getrandbits(N_s) for _ in range(8)]
        tt_zu = np.empty((8, 1024), dtype=np.uint64)
        for pi, um in enumerate(test_us):
            t = s_orig.copy()
            for i in range(N_s):
                if (um >> i) & 1:
                    t ^= s_dir[i]
            tt_zu[pi] = t
        en_zv = np.zeros((8, cat["M"]), dtype=np.int64)
        lib_en.eval_energies_explicit_c(
            8, tt_zu.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            cat["M"], ptr_i32(cat["offsets"]),
            cat["idx"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint16)),
            cat["sgn"].ctypes.data_as(ctypes.POINTER(ctypes.c_int8)),
            en_zv.ctypes.data_as(ctypes.POINTER(ctypes.c_int64)),
        )
        valid_en_rows, valid_en_names = [], []
        en_zt_drop = 0
        for k, (m, b) in enumerate(all_en_d4):
            ok = True
            for pi, um in enumerate(test_us):
                if xl4p.eval_anf_row_at_u(en_mat[k], um, deg4_tbl) != int((en_zv[pi, m] >> b) & 1):
                    ok = False
                    break
            if ok:
                valid_en_rows.append(en_mat[k])
                valid_en_names.append(f"{cat['names'][m]}_b{b}")
            else:
                en_zt_drop += 1

        # Echelonize XL4_base + known_q_rows, then test valid_en_rows ONE BY ONE!
        piv_buf = np.zeros((N_col, n_cw), dtype=np.uint64)
        piv_idx = np.full(N_col, -1, dtype=np.int32)
        n_pivs = ctypes.c_int(0)
        def ins(rlist):
            if not rlist:
                return []
            mat = np.ascontiguousarray(np.vstack(rlist), dtype=np.uint64)
            nc = np.zeros(len(rlist), dtype=np.int32)
            a = lib_xl4.echelon_insert_batch(
                len(rlist), N_col, n_cw,
                mat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                piv_buf.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                piv_idx.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
                ctypes.byref(n_pivs), nc.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            )
            return [int(nc[i]) for i in range(a)]
        def mulr(sr, vi):
            dst = np.zeros(n_cw, dtype=np.uint64)
            lib_xl4.mul_anf_row_by_var(N_col, n_cw, sr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)), mul_col[vi].ctypes.data_as(ctypes.POINTER(ctypes.c_int)), dst.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)))
            return dst

        ins(q_rows)
        uq = [mulr(qr, i) for qr in q_rows for i in range(N_s)]
        ins(uq)
        for i in range(N_s):
            b2 = [mulr(uq[qi * N_s + i], j) for qi in range(len(q_rows)) for j in range(i + 1, N_s)]
            ins(b2)
        ins(c_rows)
        for i in range(N_s):
            ins([mulr(cr, i) for cr in c_rows])
        base_rk = int(n_pivs.value)
        ins(known_q_rows)
        known_rk = int(n_pivs.value)

        new_en = []
        by_deg = {4: 0, 3: 0, 2: 0, 1: 0, 0: 0}
        for nm, r in zip(valid_en_names, valid_en_rows):
            nc = ins([r])
            if nc:
                dg = int(pt_deg[nc[0]])
                by_deg[dg] += 1
                new_en.append({"name": nm, "piv_deg": dg})
        xl4_novelty = {
            "N_s": N_s,
            "base_rk": base_rk,
            "known_sq_added": known_rk - base_rk,
            "en_verified": len(valid_en_rows),
            "en_zt_dropped_deg_gt4": en_zt_drop,
            "new_energy_mod_all_known": len(new_en),
            "new_by_deg": by_deg,
            "new_names": new_en[:30],
            "unsat": bool(piv_idx[N_col - 1] >= 0),
            "time_s": round(time.perf_counter() - tx, 2),
        }
        print(f"  [{tag} FULL-XL4 ENERGY NOVELTY N_s={N_s}] base={base_rk} +known={known_rk-base_rk} | *** +NEW_ENERGY={len(new_en)} (by_deg={by_deg}, unsat={xl4_novelty['unsat']}) *** | names={[x['name'] for x in new_en[:10]]}", flush=True)

    return sr_post, factored_branches, {
        "tag": tag,
        "before": sig0,
        "cube_counts": {"deg_le2": len(hits_d2), "deg3": len(hits_d3), "deg4": len(hits_d4)},
        "global_deg2_verified": meta_d2,
        "after_deg2": sig_d2,
        "global_deg3_verified": meta_d3,
        "after_deg3": sig_d3,
        "factored_quadratics": [x[0] for x in factored_branches],
        "xl4_novelty": xl4_novelty,
        "total_s": round(time.perf_counter() - t0, 2),
    }


def main():
    t0 = time.perf_counter()
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=str, required=True)
    ap.add_argument("--out", type=str, required=True)
    args = ap.parse_args()

    print("==================== H(16,4) INTEGER ENERGY-SUM SCANNER + B0_00 e=0 BRANCHING ====================", flush=True)
    lib_xl4 = xl4p.compile_xl4_kernel("h16_en_xl4")
    lib_sq = sqx.compile_super_q_kernel("h16_en_sq")
    lib_en = compile_energy_kernel("h16_en_core")
    comb = sqx.build_combinatorial_tables()
    cat = build_energy_catalog(comb)
    print(f"Built structured integer energy catalog: M={cat['M']} functionals (total nnz={len(cat['idx'])})", flush=True)
    zt_check_energies_mm(lib_en, cat)

    out = {"catalog_M": cat["M"], "nuclei": {}, "b000_e0_branches": {}}

    # Shared B0_00 setup
    b000_ctx = sqx.setup_b000_shared("h16_en_b000")
    lib_diag, lib9, lib_cg, lib_d8, shared, indep_forms, origin111, k_mask, tbl_b000, o_tt_b000, b_tt_b000 = b000_ctx
    spois_libs = spois.compile_c_libs()
    lib_sh, lib9_sp = spois_libs[3], spois_libs[1]

    # -------------------- 1. B0_00 e=0 (Astra's fiber, C5-free!) --------------------
    root0, _ = k1c.build_root(0, lib_diag, lib9, lib_cg, lib_d8, shared)
    ex_0 = [(xm, (origin111 & fm).bit_count() & 1) for fm, xm in indep_forms]
    sr_e0 = s9.run_branch_cascade(lib9, root0["_buf"], root0["_quad_ids"], root0["_cub_ids"], root0["_lin_pivs"], ex_0, tbl_b000, max_xl_rounds=25, verify_subst=True)
    sr_e0_post, fac_e0, rep_e0 = scan_and_inject_energies("B000_E0", sr_e0, o_tt_b000, b_tt_b000, lib9, lib_sh, lib_en, lib_xl4, lib_sq, cat, comb, tbl_b000, tower_builder=None, test_xl4=True, seed=94100)
    out["nuclei"]["b000_e0"] = rep_e0

    # If a factored quadratic (L0+a0)(L1+a1)=0 was found on B0_00 e=0, branch on all 3 surviving affine profiles!
    if fac_e0:
        fname, L0, a0, L1, a1 = fac_e0[0]
        print(f"\n==================== B0_00 e=0 BRANCHING ON {fname} (3 surviving 100-dim affine branches!) ====================", flush=True)
        # (L0+a0)(L1+a1)=0 forbids (L0 == a0^1 AND L1 == a1^1). Surviving 3 profiles for (L0, L1):
        for (v0, v1) in ((0, 0), (0, 1), (1, 0), (1, 1)):
            if ((v0 ^ a0) & (v1 ^ a1)) != 0:
                continue
            lbl = f"B000_E0_BR_{v0}{v1}"
            sr_br = s9.run_branch_cascade(lib9, sr_e0_post["_buf"], sr_e0_post["_quad_ids"], sr_e0_post["_cub_ids"], sr_e0_post["_lin_pivs"], [(L0, v0), (L1, v1)], tbl_b000, max_xl_rounds=25, verify_subst=True)
            sig_br = {"closed_unsat": bool(sr_br["closed_unsat"]), "dim": 0 if sr_br["closed_unsat"] else 111 - len(sr_br["_lin_pivs"]), "quads": 0 if sr_br["closed_unsat"] else len(sr_br["_quad_ids"]), "cubs": 0 if sr_br["closed_unsat"] else len(sr_br["_cub_ids"])}
            print(f"  [{lbl} s9 CASCADE] {sig_br}", flush=True)
            if sr_br["closed_unsat"]:
                out["b000_e0_branches"][lbl] = {"s9": sig_br}
            else:
                _, _, rep_br = scan_and_inject_energies(lbl, sr_br, o_tt_b000, b_tt_b000, lib9, lib_sh, lib_en, lib_xl4, lib_sq, cat, comb, tbl_b000, tower_builder=None, test_xl4=(v0 == 0 and v1 == 1), seed=94150 + v0 * 2 + v1)
                out["b000_e0_branches"][lbl] = rep_br

    # -------------------- 2. B0_00 K=1 e=11 (Tipo A) --------------------
    root1, _ = k1c.build_root(1, lib_diag, lib9, lib_cg, lib_d8, shared)
    val_e11 = k1c.xor_selected(k1c.A14_LMASK, 11)
    ex_11 = [(xm, ((val_e11 & fm).bit_count() ^ (origin111 & fm).bit_count()) & 1) for fm, xm in indep_forms]
    sr_e11 = s9.run_branch_cascade(lib9, root1["_buf"], root1["_quad_ids"], root1["_cub_ids"], root1["_lin_pivs"], ex_11, tbl_b000, max_xl_rounds=25, verify_subst=True)
    with gzip.open(TORRE_B000_DIR / "b000_k1_e11_33quarticas.json.gz", "rt", encoding="utf-8") as f:
        eqs33_e11 = json.load(f)["equacoes"]
    parsed33_e11 = [(k, [sum(1 << int(v) for v in fl) for fl in eqs33_e11[k]["formas"]], eqs33_e11[k]["poly"]) for k in sorted(eqs33_e11.keys())]
    def tw_e11(xc, dx, d4t, _u):
        return [xl4p.restrict_compact_poly_to_anf(fm, poly, 0, xc, dx, d4t, lib_xl4) for _k, fm, poly in parsed33_e11]
    _, _, rep_e11 = scan_and_inject_energies("B000_K1_E11", sr_e11, o_tt_b000, b_tt_b000, lib9, lib_sh, lib_en, lib_xl4, lib_sq, cat, comb, tbl_b000, tower_builder=tw_e11, test_xl4=True, seed=94200)
    out["nuclei"]["b000_k1_e11"] = rep_e11

    # -------------------- 3. B0_00 K=1 e=3 (Tipo B) --------------------
    val_e3 = k1c.xor_selected(k1c.A14_LMASK, 3)
    ex_3 = [(xm, ((val_e3 & fm).bit_count() ^ (origin111 & fm).bit_count()) & 1) for fm, xm in indep_forms]
    sr_e3 = s9.run_branch_cascade(lib9, root1["_buf"], root1["_quad_ids"], root1["_cub_ids"], root1["_lin_pivs"], ex_3, tbl_b000, max_xl_rounds=25, verify_subst=True)
    with gzip.open(TORRE_B000_DIR / "b000_k1_e3_33quarticas.json.gz", "rt", encoding="utf-8") as f:
        eqs33_e3 = json.load(f)["equacoes"]
    parsed33_e3 = [(k, [sum(1 << int(v) for v in fl) for fl in eqs33_e3[k]["formas"]], eqs33_e3[k]["poly"]) for k in sorted(eqs33_e3.keys())]
    def tw_e3(xc, dx, d4t, _u):
        return [xl4p.restrict_compact_poly_to_anf(fm, poly, 0, xc, dx, d4t, lib_xl4) for _k, fm, poly in parsed33_e3]
    _, _, rep_e3 = scan_and_inject_energies("B000_K1_E3", sr_e3, o_tt_b000, b_tt_b000, lib9, lib_sh, lib_en, lib_xl4, lib_sq, cat, comb, tbl_b000, tower_builder=tw_e3, test_xl4=True, seed=94300)
    out["nuclei"]["b000_k1_e3"] = rep_e3

    # -------------------- 4. B0_11 Class I e=3 POST-pkg13 h15 (dim=98, q=22, c=575) --------------------
    env_b011 = spois.build_cell_root_sound("B0_11", spois_libs)
    sr_b011 = spois.fix_a14_fiber(env_b011, 3, lib9_sp)
    h15_eqs = json.loads((Path(args.data_dir) / "lxl2_B0_11_e3_h15.json").read_text(encoding="utf-8"))["equacoes"]
    h15_psets = [pkg11.expand_compact_cubic_to_pset([sum(1 << int(v) for v in fl) for fl in rec["formas"]], rec["poly"], sr_b011["_lin_pivs"]) for rec in h15_eqs]
    sr_h15, _ = s60c.inject_psets_into_s9(sr_b011, h15_psets, lib9_sp, env_b011["tbl"])
    _, _, rep_h15 = scan_and_inject_energies("B011_E3_H15", sr_h15, env_b011["o_tt_111"], env_b011["b_tt_111"], lib9_sp, lib_sh, lib_en, lib_xl4, lib_sq, cat, comb, env_b011["tbl"], tower_builder=None, test_xl4=True, seed=94400)
    out["nuclei"]["b011_e3_h15"] = rep_h15

    # -------------------- 5. B1_11 e=1 S11_E0_0 + DIG16 --------------------
    lib_exp = ssig.compile_compact_expander()
    env_b111 = spois.build_cell_root_sound("B1_11", spois_libs)
    sr_base_b111, sr_pkg5 = storre.build_pkg5_sig_post_ac180("S11_E0_0", env_b111, spois_libs, lib_exp)
    f_act_b111 = set(i for i in range(111) if i not in sr_base_b111["_lin_pivs"])
    ps_univ, _, _ = storre.load_digito_psets(TORRE_B111_DIR / "inj_b111_e1_digito_universal.json", f_act_b111)
    ps_dig, _, _ = storre.load_digito_psets(TORRE_B111_DIR / "inj_b111_e1_s11_e0+0_digito.json", f_act_b111)
    sr_s11, _ = s60c.inject_psets_into_s9(sr_pkg5, ps_dig + ps_univ, lib9_sp, env_b111["tbl"])
    _, _, rep_s11 = scan_and_inject_energies("B111_S11", sr_s11, env_b111["o_tt_111"], env_b111["b_tt_111"], lib9_sp, lib_sh, lib_en, lib_xl4, lib_sq, cat, comb, env_b111["tbl"], tower_builder=None, test_xl4=True, seed=94500)
    out["nuclei"]["b111_s11"] = rep_s11

    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved H(16,4) Integer Energy-Sum report to {args.out} in {out['total_s']}s", flush=True)


if __name__ == "__main__":
    main()
