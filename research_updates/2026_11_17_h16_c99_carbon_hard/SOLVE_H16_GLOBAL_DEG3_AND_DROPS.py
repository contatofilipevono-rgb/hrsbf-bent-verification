#!/usr/bin/env python3
"""
SOLVE_H16_GLOBAL_DEG3_AND_DROPS.py

Two-part pure-algebraic engine on H(16,4) (12-vCPU C/OpenMP):

Part A — Exact Global deg <= 3 Extraction & s9 Injection (over ALL ~100 active variables!):
  For each target nucleus:
    - B0_00 K=1 e=11 (Tipo A, C5-free)
    - B0_00 K=1 e=3  (Tipo B, C5-free)
    - B0_11 Class I e=3 (C5-free)
    - B1_11 e=1 S11_E0_0 + DIG16
  1. Uses 16-cube 3rd-diff (d3==0 -> deg<=2) and 4th-diff (d4==0 -> deg<=3) across ALL:
       * G_z (35 C8-reps x bits 4, 5, 6 = 105 candidates)
       * AC_D8 = AC_f(z, z) (35 C8-reps x leading nonzero bit)
       * W_D8  = W_f(z, z)  (36 C8-reps x leading nonzero bit < 8)
       * A_5 Bi-Dual (spanning mod 32 [bit 4] and mod 64 [bit 5])
  2. Extracts EXACT global deg <= 2 ANFs over B_2(d) (<=5,253 pts, <1s in C/OpenMP),
     Zero-Trust verifies 0 mismatches on 64 random fiber points vs direct truth-table eval,
     and injects them into s9.run_branch_cascade!
  3. On the reduced state (dim d'), extracts EXACT global deg == 3 ANFs over B_3(d')
     (<=171,802 pts, ~2-5s in C/OpenMP without fwht16!), Zero-Trust verifies 0 mismatches
     on 64 random fiber points, and injects them into s9.run_branch_cascade!
  4. Measures W_ess MinRank basis BEFORE vs AFTER injection.

Part B — Exact FULL-XL4 Super-Quartic Diagnostic with FULL `drop_names` logging:
  Runs FULL-XL4 on:
    - b000_k1_e11 (N_s=28, BEFORE & AFTER Part A if state changed)
    - b000_k1_e3  (N_s=28)
    - b011_cl1_e3 (N_s=28, 30, 32 POST-Part-A, unless already closed UNSAT in s9!)
    - b111_s11    (N_s=32, POST-Part-A)
  Logs exact `drop_names` (every pivot with deg <= 3) across ALL 4 stages
  (Tower/G_z, CG13..16, AC_D8/W_D8, A_5 Bi-Dual) to BOTH stdout and JSON!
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
import SOLVE_H16_SUPER_QUARTICS_XL4 as sqx


C_FAST_DEG3_SRC = r"""
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>

// Fast direct evaluation of selected G_z, AC_D8, W_D8, and A_5 bits on a batch of
// truth tables defined by orig_tt ^ basis[v0] ^ basis[v1] ^ basis[v2] (-1 = absent).
// Zero fwht16 needed: uses direct popcount/bit lookups -> ~1-3s for 171,802 points on 12 cores!
void eval_selected_b3_pts_c(
    int d,
    const uint64_t *orig_tt,    // [1024]
    const uint64_t *basis_tt,   // [d * 1024]
    int n_pts,
    const int *pt_v0,           // [n_pts] (-1 if absent)
    const int *pt_v1,           // [n_pts] (-1 if absent)
    const int *pt_v2,           // [n_pts] (-1 if absent)
    int n_gz, const int *gz_z, const int *gz_bit,
    int n_ac, const int *ac_z, const int *ac_bit,
    int n_w,  const uint64_t *w_linmasks, const int *w_bit, // w_linmasks: [n_w * 1024]
    const uint8_t *flats_w,     // [n_flats * 32]
    int n_a5, const int *a5_flat, const int *a5_alpha, const int *a5_bit,
    uint8_t *out_bits           // [n_pts * n_tot]
) {
    int n_tot = n_gz + n_ac + n_w + n_a5;
    if (n_tot == 0 || n_pts == 0) return;

    #pragma omp parallel
    {
        uint64_t tt[1024];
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

            uint8_t *out = out_bits + (size_t)p * n_tot;
            int off = 0;

            // 1. G_z = sum_{u=0..255} (1 - 2*f(u | ((u^z)<<8))) = 256 - 2*cnt
            for (int k = 0; k < n_gz; k++) {
                int z = gz_z[k];
                int cnt = 0;
                for (int u = 0; u < 256; u++) {
                    int idx = u | ((u ^ z) << 8);
                    cnt += (int)((tt[idx >> 6] >> (idx & 63)) & 1ULL);
                }
                int32_t val = 256 - 2 * cnt;
                out[off++] = (uint8_t)((val >> gz_bit[k]) & 1);
            }

            // 2. AC_f(z, z) = sum_{x=0..65535} (1 - 2*(f(x) ^ f(x ^ shift))) = 65536 - 2*cnt
            for (int k = 0; k < n_ac; k++) {
                int z = ac_z[k];
                int sh = z | (z << 8);
                int cnt = 0;
                for (int x = 0; x < 65536; x++) {
                    int y = x ^ sh;
                    int fx = (int)((tt[x >> 6] >> (x & 63)) & 1ULL);
                    int fy = (int)((tt[y >> 6] >> (y & 63)) & 1ULL);
                    cnt += (fx ^ fy);
                }
                int32_t val = 65536 - 2 * cnt;
                out[off++] = (uint8_t)((val >> ac_bit[k]) & 1);
            }

            // 3. W_f(z, z) = 65536 - 2 * popcount(tt ^ linmask_{z,z})
            for (int k = 0; k < n_w; k++) {
                const uint64_t *lm = w_linmasks + (size_t)k * 1024;
                int cnt = 0;
                for (int w = 0; w < 1024; w++) {
                    cnt += __builtin_popcountll(tt[w] ^ lm[w]);
                }
                int32_t val = 65536 - 2 * cnt;
                out[off++] = (uint8_t)((val >> w_bit[k]) & 1);
            }

            // 4. A_5: sum_{w in flat} sum_{u=0..255} (1 - 2*(f(u|((u^w)<<8)) ^ parity(u&alpha)))
            for (int k = 0; k < n_a5; k++) {
                const uint8_t *fw = flats_w + (size_t)a5_flat[k] * 32;
                int alpha = a5_alpha[k];
                int cnt = 0;
                for (int j = 0; j < 32; j++) {
                    int wv = (int)fw[j];
                    for (int u = 0; u < 256; u++) {
                        int idx = u | ((u ^ wv) << 8);
                        int fx = (int)((tt[idx >> 6] >> (idx & 63)) & 1ULL);
                        int lin = __builtin_parity(u & alpha);
                        cnt += (fx ^ lin);
                    }
                }
                int32_t val = 8192 - 2 * cnt;
                out[off++] = (uint8_t)((val >> a5_bit[k]) & 1);
            }
        }
    }
}

// Fast direct evaluation on explicit truth table list [n_pts * 1024] for ZT verification & cubes!
void eval_selected_explicit_c(
    int n_pts,
    const uint64_t *tt_list,
    int n_gz, const int *gz_z, const int *gz_bit,
    int n_ac, const int *ac_z, const int *ac_bit,
    int n_w,  const uint64_t *w_linmasks, const int *w_bit,
    const uint8_t *flats_w,
    int n_a5, const int *a5_flat, const int *a5_alpha, const int *a5_bit,
    uint8_t *out_bits
) {
    int n_tot = n_gz + n_ac + n_w + n_a5;
    if (n_tot == 0 || n_pts == 0) return;

    #pragma omp parallel for schedule(static)
    for (int p = 0; p < n_pts; p++) {
        const uint64_t *tt = tt_list + (size_t)p * 1024;
        uint8_t *out = out_bits + (size_t)p * n_tot;
        int off = 0;

        for (int k = 0; k < n_gz; k++) {
            int z = gz_z[k];
            int cnt = 0;
            for (int u = 0; u < 256; u++) {
                int idx = u | ((u ^ z) << 8);
                cnt += (int)((tt[idx >> 6] >> (idx & 63)) & 1ULL);
            }
            int32_t val = 256 - 2 * cnt;
            out[off++] = (uint8_t)((val >> gz_bit[k]) & 1);
        }

        for (int k = 0; k < n_ac; k++) {
            int z = ac_z[k];
            int sh = z | (z << 8);
            int cnt = 0;
            for (int x = 0; x < 65536; x++) {
                int y = x ^ sh;
                int fx = (int)((tt[x >> 6] >> (x & 63)) & 1ULL);
                int fy = (int)((tt[y >> 6] >> (y & 63)) & 1ULL);
                cnt += (fx ^ fy);
            }
            int32_t val = 65536 - 2 * cnt;
            out[off++] = (uint8_t)((val >> ac_bit[k]) & 1);
        }

        for (int k = 0; k < n_w; k++) {
            const uint64_t *lm = w_linmasks + (size_t)k * 1024;
            int cnt = 0;
            for (int w = 0; w < 1024; w++) {
                cnt += __builtin_popcountll(tt[w] ^ lm[w]);
            }
            int32_t val = 65536 - 2 * cnt;
            out[off++] = (uint8_t)((val >> w_bit[k]) & 1);
        }

        for (int k = 0; k < n_a5; k++) {
            const uint8_t *fw = flats_w + (size_t)a5_flat[k] * 32;
            int alpha = a5_alpha[k];
            int cnt = 0;
            for (int j = 0; j < 32; j++) {
                int wv = (int)fw[j];
                for (int u = 0; u < 256; u++) {
                    int idx = u | ((u ^ wv) << 8);
                    int fx = (int)((tt[idx >> 6] >> (idx & 63)) & 1ULL);
                    int lin = __builtin_parity(u & alpha);
                    cnt += (fx ^ lin);
                }
            }
            int32_t val = 8192 - 2 * cnt;
            out[off++] = (uint8_t)((val >> a5_bit[k]) & 1);
        }
    }
}
"""


def compile_fast_deg3_kernel(tag="h16_fast_deg3"):
    c_path = Path(f"/tmp/{tag}.c")
    so_path = Path(f"/tmp/{tag}.so")
    c_path.write_text(C_FAST_DEG3_SRC, encoding="utf-8")
    subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "-shared", "-fPIC", str(c_path), "-o", str(so_path)], check=True)
    lib = ctypes.CDLL(str(so_path))
    lib.eval_selected_b3_pts_c.argtypes = [
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint8),
    ]
    lib.eval_selected_explicit_c.argtypes = [
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint8),
    ]
    return lib


def build_w_linmasks(w_z_list):
    if not w_z_list:
        return np.zeros((0, 1024), dtype=np.uint64)
    X = np.arange(65536, dtype=np.uint16)
    out = np.zeros((len(w_z_list), 1024), dtype=np.uint64)
    for k, z in enumerate(w_z_list):
        a = int(z) | (int(z) << 8)
        m = (X & a)
        par = np.zeros(65536, dtype=np.uint8)
        for bit in range(16):
            par ^= ((m >> bit) & 1).astype(np.uint8)
        out[k] = sqx.pack_tt_u8_to_u64(par)
    return np.ascontiguousarray(out, dtype=np.uint64)


def ptr_i32(arr):
    return arr.ctypes.data_as(ctypes.POINTER(ctypes.c_int)) if len(arr) > 0 else ctypes.POINTER(ctypes.c_int)()


def ptr_u64(arr):
    return arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)) if arr.size > 0 else ctypes.POINTER(ctypes.c_uint64)()


def eval_pset_in_active(ps_111, x111):
    res = 0
    for m in ps_111:
        if (x111 & m) == m:
            res ^= 1
    return res


def zt_audit_fast_kernel(lib_fast, lib_sq, comb):
    """Cross-verify fast direct kernel vs fwht16 Maiorana-McFarland-verified sqx kernel on 8 random TTs + MM bent!"""
    # 1. Maiorana-McFarland bent check (including A_5 bit 4 mod 32 AND bit 5 mod 64!)
    X = np.arange(65536, dtype=np.uint32)
    xL, xR = X & 0xFF, X >> 8
    dot = np.zeros(65536, dtype=np.uint8)
    for b in range(8):
        dot ^= (((xL >> b) & (xR >> b)) & 1).astype(np.uint8)
    tt_mm = (dot ^ ((xR & 0x0F) == 0x0F).astype(np.uint8)
                 ^ ((xR & 0x36) == 0x36).astype(np.uint8)
                 ^ ((xR & 0xE8) == 0xE8).astype(np.uint8))
    tt_mm_p = np.ascontiguousarray(sqx.pack_tt_u8_to_u64(tt_mm).reshape(1, 1024), dtype=np.uint64)

    # Check A_5 bit 4 (mod 32) on MM bent
    n_a5_all = len(comb["all_a5_flat"])
    a5_b4 = np.full(n_a5_all, 4, dtype=np.int32)
    a5_b5 = np.full(n_a5_all, 5, dtype=np.int32)
    out_b4 = np.zeros(n_a5_all, dtype=np.uint8)
    out_b5 = np.zeros(n_a5_all, dtype=np.uint8)
    empty_i = np.zeros(0, dtype=np.int32)
    empty_u = np.zeros((0, 1024), dtype=np.uint64)
    lib_fast.eval_selected_explicit_c(
        1, tt_mm_p.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        0, ptr_i32(empty_i), ptr_i32(empty_i),
        0, ptr_i32(empty_i), ptr_i32(empty_i),
        0, ptr_u64(empty_u), ptr_i32(empty_i),
        comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        n_a5_all, ptr_i32(comb["all_a5_flat"]), ptr_i32(comb["all_a5_alpha"]), ptr_i32(a5_b4),
        out_b4.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
    )
    lib_fast.eval_selected_explicit_c(
        1, tt_mm_p.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        0, ptr_i32(empty_i), ptr_i32(empty_i),
        0, ptr_i32(empty_i), ptr_i32(empty_i),
        0, ptr_u64(empty_u), ptr_i32(empty_i),
        comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        n_a5_all, ptr_i32(comb["all_a5_flat"]), ptr_i32(comb["all_a5_alpha"]), ptr_i32(a5_b5),
        out_b5.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
    )
    assert int(out_b4.sum()) == 0 and int(out_b5.sum()) == 0, f"MM A_5 ZT fail: b4={out_b4.sum()}, b5={out_b5.sum()}"

    # 2. Cross-check 8 random TTs against lib_sq for G_z, AC_D8, W_D8, A_5
    rng = np.random.default_rng(77777)
    tt_rand = np.ascontiguousarray(rng.integers(0, 1 << 63, size=(8, 1024), dtype=np.uint64))
    cg_o = np.zeros((8, len(comb["cg_masks"])), dtype=np.uint8)
    w_o = np.zeros((8, len(comb["c8_reps"])), dtype=np.int32)
    ac_o = np.zeros((8, len(comb["c8_reps_nz"])), dtype=np.int32)
    gz_o = np.zeros((8, len(comb["c8_reps_nz"])), dtype=np.int32)
    a5_sub_f = comb["all_a5_flat"][:20].copy()
    a5_sub_a = comb["all_a5_alpha"][:20].copy()
    a5_o = np.zeros((8, 20), dtype=np.uint8)
    lib_sq.eval_super_quartics_raw_batch_c(
        8, tt_rand.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        len(comb["cg_masks"]), ptr_i32(comb["cg_masks"]),
        len(comb["c8_reps"]), ptr_i32(comb["c8_reps"]),
        len(comb["c8_reps_nz"]), ptr_i32(comb["c8_reps_nz"]),
        comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        20, ptr_i32(a5_sub_f), ptr_i32(a5_sub_a),
        cg_o.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        w_o.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        ac_o.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        gz_o.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        a5_o.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
    )

    gz_z = comb["c8_reps_nz"][:5].copy(); gz_b = np.full(5, 4, dtype=np.int32)
    ac_z = comb["c8_reps_nz"][:5].copy(); ac_b = np.full(5, 7, dtype=np.int32)
    w_z = comb["c8_reps"][:5].copy();     w_b = np.full(5, 6, dtype=np.int32)
    w_lm = build_w_linmasks(w_z.tolist())
    a5_b = np.full(20, 5, dtype=np.int32)
    fast_out = np.zeros((8, 35), dtype=np.uint8)
    lib_fast.eval_selected_explicit_c(
        8, tt_rand.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        5, ptr_i32(gz_z), ptr_i32(gz_b),
        5, ptr_i32(ac_z), ptr_i32(ac_b),
        5, ptr_u64(w_lm), ptr_i32(w_b),
        comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        20, ptr_i32(a5_sub_f), ptr_i32(a5_sub_a), ptr_i32(a5_b),
        fast_out.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
    )
    for p in range(8):
        for k in range(5):
            assert int(fast_out[p, k]) == int((gz_o[p, k] >> 4) & 1)
            assert int(fast_out[p, 5 + k]) == int((ac_o[p, k] >> 7) & 1)
            assert int(fast_out[p, 10 + k]) == int((w_o[p, k] >> 6) & 1)
        for k in range(20):
            assert int(fast_out[p, 15 + k]) == int(a5_o[p, k])
    print("  [ZT FAST KERNEL] Maiorana-McFarland (A_5 mod 32 & mod 64 = 0/4320) + 8-TT cross-audit vs fwht16: PASS (0 mismatches)!", flush=True)


def extract_and_inject_global_deg_le3(tag, sr_in, o_tt_111, b_tt_111, lib9, lib_sh, lib_sq, lib_fast, comb, tbl, include_gz=True, seed=91000):
    """
    Two-stage exact global extractor + s9 injector:
      Stage 1: Discover all deg <= 2 (16-cube d3==0), extract exact global B_2(d) ANFs, ZT verify on 64 pts, inject into s9.
      Stage 2: On post-deg2 state (dim d'), discover all deg <= 3 (16-cube d4==0), extract exact global B_3(d') ANFs, ZT verify on 64 pts, inject into s9.
    """
    t0 = time.perf_counter()
    sig0 = {
        "closed_unsat": bool(sr_in["closed_unsat"]),
        "dim": int(111 - len(sr_in["_lin_pivs"])),
        "quads": int(len(sr_in["_quad_ids"])),
        "cubs": int(len(sr_in["_cub_ids"])),
    }
    print(f"\n==================== PART A: GLOBAL DEG<=3 EXTRACT & INJECT [{tag}] ====================", flush=True)
    print(f"  [{tag} BEFORE] {sig0}", flush=True)
    info_b = s45a.extract_minrank_basis_for_state(f"{tag}_BEFORE", sr_in, lib9, lib_sh, tbl, rng_seed=seed)
    wess_b = {"status": str(info_b.get("status", "OK")), "nW": int(info_b.get("nW", 0)), "low_bas_dim": int(info_b.get("low_bas_dim", 0))}
    print(f"  [{tag} W_ess BEFORE] {wess_b}", flush=True)

    def run_stage(sr_cur, max_deg, stage_lbl, stage_seed):
        ts = time.perf_counter()
        f_act = sorted(i for i in range(111) if i not in sr_cur["_lin_pivs"])
        d = len(f_act)
        orig_f, basis_f, _, _ = s60c.build_affine_tt_basis(o_tt_111, b_tt_111, sr_cur["_lin_pivs"], f_act)
        orig_p = sqx.pack_tt_u8_to_u64(orig_f)
        basis_p = np.ascontiguousarray(np.vstack([sqx.pack_tt_u8_to_u64(basis_f[i]) for i in range(d)]), dtype=np.uint64)

        rng = random.Random(stage_seed)
        # Step 1: 128-pt discovery to find nonzero bits
        n_disc = 128
        tt_disc = np.empty((n_disc, 1024), dtype=np.uint64)
        for p in range(n_disc):
            t = orig_p.copy()
            for i in range(d):
                if rng.getrandbits(1):
                    t ^= basis_p[i]
            tt_disc[p] = t

        n_cg = len(comb["cg_masks"])
        n_c8 = len(comb["c8_reps"])
        n_c8_nz = len(comb["c8_reps_nz"])
        n_a5_all = len(comb["all_a5_flat"])

        cg_d = np.zeros((n_disc, n_cg), dtype=np.uint8)
        w_d = np.zeros((n_disc, n_c8), dtype=np.int32)
        ac_d = np.zeros((n_disc, n_c8_nz), dtype=np.int32)
        gz_d = np.zeros((n_disc, n_c8_nz), dtype=np.int32)
        a5_d5 = np.zeros((n_disc, n_a5_all), dtype=np.uint8)
        lib_sq.eval_super_quartics_raw_batch_c(
            n_disc, tt_disc.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            n_cg, ptr_i32(comb["cg_masks"]),
            n_c8, ptr_i32(comb["c8_reps"]),
            n_c8_nz, ptr_i32(comb["c8_reps_nz"]),
            comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            n_a5_all, ptr_i32(comb["all_a5_flat"]), ptr_i32(comb["all_a5_alpha"]),
            cg_d.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            w_d.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
            ac_d.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
            gz_d.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
            a5_d5.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        )
        # Also discover A_5 bit 4 (mod 32)
        empty_i = np.zeros(0, dtype=np.int32)
        empty_u = np.zeros((0, 1024), dtype=np.uint64)
        a5_b4_arr = np.full(n_a5_all, 4, dtype=np.int32)
        a5_d4 = np.zeros((n_disc, n_a5_all), dtype=np.uint8)
        lib_fast.eval_selected_explicit_c(
            n_disc, tt_disc.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            0, ptr_i32(empty_i), ptr_i32(empty_i),
            0, ptr_i32(empty_i), ptr_i32(empty_i),
            0, ptr_u64(empty_u), ptr_i32(empty_i),
            comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            n_a5_all, ptr_i32(comb["all_a5_flat"]), ptr_i32(comb["all_a5_alpha"]), ptr_i32(a5_b4_arr),
            a5_d4.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        )

        # Build candidate lists
        gz_cands = []
        if include_gz:
            for k in range(n_c8_nz):
                vals = gz_d[:, k]
                for b in (4, 5, 6):
                    if np.any((vals >> b) & 1):
                        gz_cands.append((int(comb["c8_reps_nz"][k]), b))

        ac_cands = []
        for k in range(n_c8_nz):
            vals = ac_d[:, k]
            nz = vals[vals != 0]
            if len(nz) > 0:
                v2 = min(int(v & -v).bit_length() - 1 for v in nz.tolist())
                ac_cands.append((int(comb["c8_reps_nz"][k]), v2))

        w_cands = []
        for k in range(n_c8):
            vals = w_d[:, k]
            nz = vals[vals != 0]
            if len(nz) > 0:
                v2 = min(int(v & -v).bit_length() - 1 for v in nz.tolist())
                if v2 < 8:
                    w_cands.append((int(comb["c8_reps"][k]), v2))

        sel_a5_b4 = sqx.gf2_select_indep_rows(a5_d4.T)
        sel_a5_b5 = sqx.gf2_select_indep_rows(a5_d5.T)
        a5_cands = [(int(comb["all_a5_flat"][i]), int(comb["all_a5_alpha"][i]), 4) for i in sel_a5_b4]
        a5_cands += [(int(comb["all_a5_flat"][i]), int(comb["all_a5_alpha"][i]), 5) for i in sel_a5_b5]

        # Step 2: 16-cube (max_deg+1)-th diff == 0 filter
        k_cube = max_deg + 1
        sz_cube = 1 << k_cube
        n_cubes = 16
        tt_cubes = np.empty((n_cubes * sz_cube, 1024), dtype=np.uint64)
        for ci in range(n_cubes):
            base = orig_p.copy()
            for i in range(d):
                if rng.getrandbits(1):
                    base ^= basis_p[i]
            dirs = []
            for _ in range(k_cube):
                dv = np.zeros(1024, dtype=np.uint64)
                for i in range(d):
                    if rng.getrandbits(1):
                        dv ^= basis_p[i]
                dirs.append(dv)
            for mask in range(sz_cube):
                pt = base.copy()
                for j in range(k_cube):
                    if (mask >> j) & 1:
                        pt ^= dirs[j]
                tt_cubes[ci * sz_cube + mask] = pt

        gz_z_arr = np.array([z for z, _ in gz_cands], dtype=np.int32)
        gz_b_arr = np.array([b for _, b in gz_cands], dtype=np.int32)
        ac_z_arr = np.array([z for z, _ in ac_cands], dtype=np.int32)
        ac_b_arr = np.array([b for _, b in ac_cands], dtype=np.int32)
        w_z_arr = np.array([z for z, _ in w_cands], dtype=np.int32)
        w_b_arr = np.array([b for _, b in w_cands], dtype=np.int32)
        w_lm_arr = build_w_linmasks(w_z_arr.tolist())
        a5_f_arr = np.array([f for f, _, _ in a5_cands], dtype=np.int32)
        a5_a_arr = np.array([a for _, a, _ in a5_cands], dtype=np.int32)
        a5_b_arr = np.array([b for _, _, b in a5_cands], dtype=np.int32)

        n_tot = len(gz_cands) + len(ac_cands) + len(w_cands) + len(a5_cands)
        cube_out = np.zeros((n_cubes * sz_cube, max(1, n_tot)), dtype=np.uint8)
        if n_tot > 0:
            lib_fast.eval_selected_explicit_c(
                n_cubes * sz_cube, tt_cubes.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                len(gz_cands), ptr_i32(gz_z_arr), ptr_i32(gz_b_arr),
                len(ac_cands), ptr_i32(ac_z_arr), ptr_i32(ac_b_arr),
                len(w_cands), ptr_u64(w_lm_arr), ptr_i32(w_b_arr),
                comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
                len(a5_cands), ptr_i32(a5_f_arr), ptr_i32(a5_a_arr), ptr_i32(a5_b_arr),
                cube_out.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            )

        def is_deg_le(col_vec):
            arr = col_vec.reshape(n_cubes, sz_cube)
            return not np.any(np.bitwise_xor.reduce(arr, axis=1))

        kept_gz, kept_ac, kept_w, kept_a5 = [], [], [], []
        kept_names = []
        off = 0
        for z, b in gz_cands:
            if is_deg_le(cube_out[:, off]):
                kept_gz.append((z, b))
                kept_names.append(f"Gz_0x{z:02x}_b{b}")
            off += 1
        for z, b in ac_cands:
            if is_deg_le(cube_out[:, off]):
                kept_ac.append((z, b))
                kept_names.append(f"AC_0x{z:02x}_b{b}")
            off += 1
        for z, b in w_cands:
            if is_deg_le(cube_out[:, off]):
                kept_w.append((z, b))
                kept_names.append(f"W_0x{z:02x}_b{b}")
            off += 1
        for fl, al, b in a5_cands:
            if is_deg_le(cube_out[:, off]):
                kept_a5.append((fl, al, b))
                kept_names.append(f"A5_f{fl}_a0x{al:02x}_b{b}")
            off += 1

        n_kept = len(kept_names)
        print(f"  [{tag} {stage_lbl} d={d}] 16-cube deg<={max_deg} hits={n_kept}: gz={len(kept_gz)}, ac={len(kept_ac)}, w={len(kept_w)}, a5={len(kept_a5)} | sample={kept_names[:12]}", flush=True)
        if n_kept == 0:
            return sr_cur, {
                "max_deg": max_deg, "input_dim": d, "n_hits": 0, "hit_names": [],
                "zt_mismatches": 0, "after": {
                    "closed_unsat": bool(sr_cur["closed_unsat"]), "dim": d,
                    "quads": int(len(sr_cur["_quad_ids"])), "cubs": int(len(sr_cur["_cub_ids"])),
                }, "time_s": round(time.perf_counter() - ts, 2),
            }

        # Step 3: Build B_{max_deg}(d) point list and evaluate in C/OpenMP!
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

        kgz_z = np.array([z for z, _ in kept_gz], dtype=np.int32)
        kgz_b = np.array([b for _, b in kept_gz], dtype=np.int32)
        kac_z = np.array([z for z, _ in kept_ac], dtype=np.int32)
        kac_b = np.array([b for _, b in kept_ac], dtype=np.int32)
        kw_z = np.array([z for z, _ in kept_w], dtype=np.int32)
        kw_b = np.array([b for _, b in kept_w], dtype=np.int32)
        kw_lm = build_w_linmasks(kw_z.tolist())
        ka5_f = np.array([f for f, _, _ in kept_a5], dtype=np.int32)
        ka5_a = np.array([a for _, a, _ in kept_a5], dtype=np.int32)
        ka5_b = np.array([b for _, _, b in kept_a5], dtype=np.int32)

        t_ev = time.perf_counter()
        vals_b = np.zeros((n_pts, n_kept), dtype=np.uint8)
        lib_fast.eval_selected_b3_pts_c(
            d, orig_p.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            basis_p.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            n_pts, ptr_i32(pt_v0), ptr_i32(pt_v1), ptr_i32(pt_v2),
            len(kept_gz), ptr_i32(kgz_z), ptr_i32(kgz_b),
            len(kept_ac), ptr_i32(kac_z), ptr_i32(kac_b),
            len(kept_w), ptr_u64(kw_lm), ptr_i32(kw_b),
            comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            len(kept_a5), ptr_i32(ka5_f), ptr_i32(ka5_a), ptr_i32(ka5_b),
            vals_b.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        )
        dt_ev = time.perf_counter() - t_ev

        # Exact Mobius transform in vectorized NumPy over all n_kept equations simultaneously!
        # Layout: [0], [1..d], [1+d .. 1+d+C(d,2)-1], [1+d+C(d,2) .. n_pts-1]
        c0 = vals_b[0].copy()                               # (n_kept,)
        c1 = vals_b[1:1 + d] ^ c0                           # (d, n_kept)
        idx2 = {}
        off2 = 1 + d
        c2 = np.zeros((d * (d - 1) // 2, n_kept), dtype=np.uint8)
        if max_deg >= 2:
            p2 = 0
            for i in range(d):
                for j in range(i + 1, d):
                    idx2[(i, j)] = p2
                    c2[p2] = vals_b[off2 + p2] ^ vals_b[1 + i] ^ vals_b[1 + j] ^ c0
                    p2 += 1
        c3 = None
        if max_deg >= 3:
            off3 = off2 + (d * (d - 1) // 2)
            n3 = n_pts - off3
            c3 = np.zeros((n3, n_kept), dtype=np.uint8)
            p3 = 0
            for i in range(d):
                vi = vals_b[1 + i]
                for j in range(i + 1, d):
                    vj = vals_b[1 + j]
                    vij = vals_b[off2 + idx2[(i, j)]]
                    base_ij = c0 ^ vi ^ vj ^ vij
                    for k in range(j + 1, d):
                        c3[p3] = vals_b[off3 + p3] ^ vals_b[off2 + idx2[(i, k)]] ^ vals_b[off2 + idx2[(j, k)]] ^ vals_b[1 + k] ^ base_ij
                        p3 += 1

        # Convert each equation to 111-var pset (in active variable coordinates f_act)
        act_bits = [1 << v for v in f_act]
        psets = []
        eq_degs = []
        for eq_i in range(n_kept):
            ps = set()
            max_d_seen = 0
            if c0[eq_i]:
                ps.add(0)
            nz1 = np.flatnonzero(c1[:, eq_i])
            if len(nz1):
                max_d_seen = 1
                for i in nz1.tolist():
                    ps.add(act_bits[i])
            if max_deg >= 2:
                nz2 = np.flatnonzero(c2[:, eq_i])
                if len(nz2):
                    max_d_seen = 2
                    for p2 in nz2.tolist():
                        i, j = int(pt_v0[off2 + p2]), int(pt_v1[off2 + p2])
                        ps.add(act_bits[i] | act_bits[j])
            if max_deg >= 3 and c3 is not None:
                nz3 = np.flatnonzero(c3[:, eq_i])
                if len(nz3):
                    max_d_seen = 3
                    for p3 in nz3.tolist():
                        i, j, k = int(pt_v0[off3 + p3]), int(pt_v1[off3 + p3]), int(pt_v2[off3 + p3])
                        ps.add(act_bits[i] | act_bits[j] | act_bits[k])
            psets.append(ps)
            eq_degs.append(max_d_seen)

        # Step 4: MANDATORY 64-pt Zero-Trust verification against direct C truth-table evaluation!
        n_zt = 64
        tt_zt = np.empty((n_zt, 1024), dtype=np.uint64)
        zt_x111 = []
        for p in range(n_zt):
            t = orig_p.copy()
            x_act = 0
            for i in range(d):
                if rng.getrandbits(1):
                    t ^= basis_p[i]
                    x_act |= act_bits[i]
            tt_zt[p] = t
            zt_x111.append(x_act)
        zt_true = np.zeros((n_zt, n_kept), dtype=np.uint8)
        lib_fast.eval_selected_explicit_c(
            n_zt, tt_zt.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            len(kept_gz), ptr_i32(kgz_z), ptr_i32(kgz_b),
            len(kept_ac), ptr_i32(kac_z), ptr_i32(kac_b),
            len(kept_w), ptr_u64(kw_lm), ptr_i32(kw_b),
            comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            len(kept_a5), ptr_i32(ka5_f), ptr_i32(ka5_a), ptr_i32(ka5_b),
            zt_true.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        )
        zt_mis = 0
        valid_psets = []
        valid_names = []
        deg_hist = {0: 0, 1: 0, 2: 0, 3: 0}
        for eq_i in range(n_kept):
            bad = 0
            ps = psets[eq_i]
            for p in range(n_zt):
                if eval_pset_in_active(ps, zt_x111[p]) != int(zt_true[p, eq_i]):
                    bad += 1
            if bad == 0:
                if len(ps) > 0:
                    valid_psets.append(ps)
                    valid_names.append(f"{kept_names[eq_i]}(d={eq_degs[eq_i]})")
                    deg_hist[eq_degs[eq_i]] += 1
            else:
                zt_mis += bad
                print(f"    [WARN {tag} {stage_lbl}] {kept_names[eq_i]} had {bad}/64 ZT mismatches (deg>{max_deg} false positive -> DROPPED!)", flush=True)

        print(f"  [{tag} {stage_lbl}] B_{max_deg}({d})={n_pts} pts in {dt_ev:.2f}s | verified={len(valid_psets)}/{n_kept} (deg_hist={deg_hist}, zt_mis={zt_mis})", flush=True)
        if valid_names:
            print(f"    Verified eqs: {valid_names}", flush=True)

        sr_next = sr_cur
        if valid_psets:
            sr_next, _ = s60c.inject_psets_into_s9(sr_cur, valid_psets, lib9, tbl)
        sig_next = {
            "closed_unsat": bool(sr_next["closed_unsat"]),
            "dim": 0 if sr_next["closed_unsat"] else int(111 - len(sr_next["_lin_pivs"])),
            "quads": 0 if sr_next["closed_unsat"] else int(len(sr_next["_quad_ids"])),
            "cubs": 0 if sr_next["closed_unsat"] else int(len(sr_next["_cub_ids"])),
        }
        print(f"  [{tag} AFTER {stage_lbl}] {sig_next} (dt={time.perf_counter()-ts:.2f}s)", flush=True)
        return sr_next, {
            "max_deg": max_deg,
            "input_dim": d,
            "n_pts_mobius": n_pts,
            "eval_s": round(dt_ev, 2),
            "n_hits": n_kept,
            "n_verified": len(valid_psets),
            "deg_hist": deg_hist,
            "verified_names": valid_names,
            "zt_mismatches_dropped": zt_mis,
            "after": sig_next,
            "time_s": round(time.perf_counter() - ts, 2),
        }

    # Stage 1: deg <= 2
    sr1, st1 = run_stage(sr_in, 2, "DEG<=2", seed + 101)
    # Stage 2: deg <= 3 (unless already UNSAT!)
    if sr1["closed_unsat"]:
        sr2, st2 = sr1, {"skipped": "CLOSED_AT_DEG2"}
    else:
        sr2, st2 = run_stage(sr1, 3, "DEG<=3", seed + 202)

    if sr2["closed_unsat"]:
        wess_a = {"status": "CLOSED_UNSAT", "nW": 0, "low_bas_dim": 0}
    else:
        info_a = s45a.extract_minrank_basis_for_state(f"{tag}_AFTER", sr2, lib9, lib_sh, tbl, rng_seed=seed)
        wess_a = {"status": str(info_a.get("status", "OK")), "nW": int(info_a.get("nW", 0)), "low_bas_dim": int(info_a.get("low_bas_dim", 0))}
    print(f"  [{tag} W_ess AFTER] {wess_a} (total={time.perf_counter()-t0:.2f}s)", flush=True)

    return sr2, {
        "tag": tag,
        "before": sig0,
        "wess_before": wess_b,
        "stage_deg2": st1,
        "stage_deg3": st2,
        "wess_after": wess_a,
        "total_s": round(time.perf_counter() - t0, 2),
    }


def run_xl4_with_full_drop_names(tag, sr_state, o_tt_111, b_tt_111, N_s_req, seed, sel, comb, tbl, lib_xl4, lib_sq, tower_builder=None, tower_names=None):
    """Wrapper around sqx.run_super_xl4_slice that ALSO prints exact drop_names for ALL stages to stdout!"""
    res = sqx.run_super_xl4_slice(tag, sr_state, o_tt_111, b_tt_111, N_s_req, seed, sel, comb, tbl, lib_xl4, lib_sq, tower_builder=tower_builder)
    st_acw = res["stage4_ac_w_d8"]
    print(f"    [{tag} DROP_NAMES] stage4_ac_w_d8={st_acw.get('drop_names', [])} | by_deg: tw={res['stage2_claude_tower']['new_by_deg']}, cg={res['stage3_cg13_16']['new_by_deg']}, acw={st_acw['new_by_deg']}, a5={res['stage5_a5_bidual']['new_by_deg']}", flush=True)
    return res


def main():
    t0 = time.perf_counter()
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=str, required=True)
    args = ap.parse_args()

    print("==================== H(16,4) GLOBAL DEG<=3 EXTRACTOR + FULL-XL4 DROP_NAMES ENGINE ====================", flush=True)
    lib_xl4 = xl4p.compile_xl4_kernel("h16_g3_xl4")
    lib_sq = sqx.compile_super_q_kernel("h16_g3_sq")
    lib_fast = compile_fast_deg3_kernel("h16_g3_fast")
    comb = sqx.build_combinatorial_tables()

    zt_mm = sqx.zt_check_maiorana_mcfarland(lib_sq, comb)
    zt_audit_fast_kernel(lib_fast, lib_sq, comb)

    out = {"zt_maiorana_mcfarland": zt_mm, "part_a_global_deg3": {}, "part_b_xl4_drops": {}}

    # Shared setups
    b000_ctx = sqx.setup_b000_shared("h16_g3_b000")
    lib_diag, lib9, lib_cg, lib_d8, shared, indep_forms, origin111, k_mask, tbl_b000, o_tt_b000, b_tt_b000 = b000_ctx
    b000_root1, _ = k1c.build_root(1, lib_diag, lib9, lib_cg, lib_d8, shared)
    spois_libs = spois.compile_c_libs()
    lib_sh = spois_libs[3]
    lib9_sp = spois_libs[1]

    # -------------------- 1. B0_00 K=1 e=11 (Tipo A) --------------------
    val_e11 = k1c.xor_selected(k1c.A14_LMASK, 11)
    ex_11 = [(xm, ((val_e11 & fm).bit_count() ^ (origin111 & fm).bit_count()) & 1) for fm, xm in indep_forms]
    sr_e11 = s9.run_branch_cascade(lib9, b000_root1["_buf"], b000_root1["_quad_ids"], b000_root1["_cub_ids"], b000_root1["_lin_pivs"], ex_11, tbl_b000, max_xl_rounds=25, verify_subst=True)
    sr_e11_post, rep_e11 = extract_and_inject_global_deg_le3("B000_K1_E11", sr_e11, o_tt_b000, b_tt_b000, lib9, lib_sh, lib_sq, lib_fast, comb, tbl_b000, include_gz=True, seed=91100)
    out["part_a_global_deg3"]["b000_k1_e11"] = rep_e11

    # -------------------- 2. B0_00 K=1 e=3 (Tipo B) --------------------
    val_e3 = k1c.xor_selected(k1c.A14_LMASK, 3)
    ex_3 = [(xm, ((val_e3 & fm).bit_count() ^ (origin111 & fm).bit_count()) & 1) for fm, xm in indep_forms]
    sr_e3 = s9.run_branch_cascade(lib9, b000_root1["_buf"], b000_root1["_quad_ids"], b000_root1["_cub_ids"], b000_root1["_lin_pivs"], ex_3, tbl_b000, max_xl_rounds=25, verify_subst=True)
    sr_e3_post, rep_e3 = extract_and_inject_global_deg_le3("B000_K1_E3", sr_e3, o_tt_b000, b_tt_b000, lib9, lib_sh, lib_sq, lib_fast, comb, tbl_b000, include_gz=True, seed=91300)
    out["part_a_global_deg3"]["b000_k1_e3"] = rep_e3

    # -------------------- 3. B0_11 Class I e=3 (C5-FREE; include_gz=False for 100% soundness!) --------------------
    env_b011 = spois.build_cell_root_sound("B0_11", spois_libs)
    sr_b011 = spois.fix_a14_fiber(env_b011, 3, lib9_sp)
    sr_b011_post, rep_b011 = extract_and_inject_global_deg_le3("B011_CL1_E3", sr_b011, env_b011["o_tt_111"], env_b011["b_tt_111"], lib9_sp, lib_sh, lib_sq, lib_fast, comb, env_b011["tbl"], include_gz=False, seed=91500)
    out["part_a_global_deg3"]["b011_cl1_e3"] = rep_b011

    # -------------------- 4. B1_11 e=1 S11_E0_0 + DIG16 (include_gz=False for 100% soundness!) --------------------
    lib_exp = ssig.compile_compact_expander()
    env_b111 = spois.build_cell_root_sound("B1_11", spois_libs)
    sr_base_b111, sr_pkg5 = storre.build_pkg5_sig_post_ac180("S11_E0_0", env_b111, spois_libs, lib_exp)
    f_act_b111 = set(i for i in range(111) if i not in sr_base_b111["_lin_pivs"])
    ps_univ, _, _ = storre.load_digito_psets(TORRE_B111_DIR / "inj_b111_e1_digito_universal.json", f_act_b111)
    ps_dig, _, _ = storre.load_digito_psets(TORRE_B111_DIR / "inj_b111_e1_s11_e0+0_digito.json", f_act_b111)
    sr_s11, _ = s60c.inject_psets_into_s9(sr_pkg5, ps_dig + ps_univ, lib9_sp, env_b111["tbl"])
    sr_s11_post, rep_s11 = extract_and_inject_global_deg_le3("B111_S11", sr_s11, env_b111["o_tt_111"], env_b111["b_tt_111"], lib9_sp, lib_sh, lib_sq, lib_fast, comb, env_b111["tbl"], include_gz=False, seed=91700)
    out["part_a_global_deg3"]["b111_s11"] = rep_s11

    # ==================== PART B: FULL-XL4 WITH EXACT DROP_NAMES ====================
    print("\n==================== PART B: FULL-XL4 EXACT DROP_NAMES ACROSS ALL 4 NUCLEI ====================", flush=True)

    # B1. B0_00 K=1 e=11 (BEFORE and AFTER Part A)
    with gzip.open(TORRE_B000_DIR / "b000_k1_e11_33quarticas.json.gz", "rt", encoding="utf-8") as f:
        eqs33_e11 = json.load(f)["equacoes"]
    parsed33_e11 = [(k, [sum(1 << int(v) for v in fl) for fl in eqs33_e11[k]["formas"]], eqs33_e11[k]["poly"]) for k in sorted(eqs33_e11.keys())]
    def tower_e11(x_const, dir_x, deg4_tbl, test_us):
        return [xl4p.restrict_compact_poly_to_anf(fm, poly, 0, x_const, dir_x, deg4_tbl, lib_xl4) for _k, fm, poly in parsed33_e11]

    sel_e11 = sqx.discover_and_verify_super_quartics("b000_k1_e11_pre", sr_e11, o_tt_b000, b_tt_b000, lib_sq, comb, include_auto_gz=False)
    out["part_b_xl4_drops"]["b000_k1_e11_pre"] = run_xl4_with_full_drop_names(
        "B000_E11_PRE_NS28", sr_e11, o_tt_b000, b_tt_b000, 28, 812800, sel_e11, comb, tbl_b000, lib_xl4, lib_sq, tower_builder=tower_e11
    )
    if not sr_e11_post["closed_unsat"] and (len(sr_e11_post["_cub_ids"]) != len(sr_e11["_cub_ids"]) or len(sr_e11_post["_quad_ids"]) != len(sr_e11["_quad_ids"]) or len(sr_e11_post["_lin_pivs"]) != len(sr_e11["_lin_pivs"])):
        sel_e11_p = sqx.discover_and_verify_super_quartics("b000_k1_e11_post", sr_e11_post, o_tt_b000, b_tt_b000, lib_sq, comb, include_auto_gz=False)
        out["part_b_xl4_drops"]["b000_k1_e11_post"] = run_xl4_with_full_drop_names(
            "B000_E11_POST_NS28", sr_e11_post, o_tt_b000, b_tt_b000, 28, 812800, sel_e11_p, comb, tbl_b000, lib_xl4, lib_sq, tower_builder=tower_e11
        )

    # B2. B0_00 K=1 e=3 (Tipo B)
    with gzip.open(TORRE_B000_DIR / "b000_k1_e3_33quarticas.json.gz", "rt", encoding="utf-8") as f:
        eqs33_e3 = json.load(f)["equacoes"]
    parsed33_e3 = [(k, [sum(1 << int(v) for v in fl) for fl in eqs33_e3[k]["formas"]], eqs33_e3[k]["poly"]) for k in sorted(eqs33_e3.keys())]
    def tower_e3(x_const, dir_x, deg4_tbl, test_us):
        return [xl4p.restrict_compact_poly_to_anf(fm, poly, 0, x_const, dir_x, deg4_tbl, lib_xl4) for _k, fm, poly in parsed33_e3]

    sel_e3 = sqx.discover_and_verify_super_quartics("b000_k1_e3", sr_e3_post, o_tt_b000, b_tt_b000, lib_sq, comb, include_auto_gz=False)
    out["part_b_xl4_drops"]["b000_k1_e3"] = run_xl4_with_full_drop_names(
        "B000_E3_NS28", sr_e3_post, o_tt_b000, b_tt_b000, 28, 842800, sel_e3, comb, tbl_b000, lib_xl4, lib_sq, tower_builder=tower_e3
    )

    # B3. B0_11 Class I e=3 POST-Part-A (N_s = 28, 30, 32; include_auto_gz=False for 100% soundness!)
    if sr_b011_post["closed_unsat"]:
        out["part_b_xl4_drops"]["b011_cl1_e3_post"] = {"status": "CLOSED_UNSAT_IN_S9_BY_PART_A"}
    else:
        sel_b011 = sqx.discover_and_verify_super_quartics("b011_cl1_e3_post", sr_b011_post, env_b011["o_tt_111"], env_b011["b_tt_111"], lib_sq, comb, include_auto_gz=False)
        b011_slices = []
        for ns in (28, 30, 32):
            b011_slices.append(run_xl4_with_full_drop_names(
                f"B011_CL1_E3_POST_NS{ns}", sr_b011_post, env_b011["o_tt_111"], env_b011["b_tt_111"], ns, 85000 + ns * 100,
                sel_b011, comb, env_b011["tbl"], lib_xl4, lib_sq, tower_builder=None
            ))
        out["part_b_xl4_drops"]["b011_cl1_e3_post"] = {"discovery": sel_b011["summary"], "slices": b011_slices}

    # B4. B1_11 e=1 S11_E0_0 + DIG16 POST-Part-A (N_s = 32)
    if sr_s11_post["closed_unsat"]:
        out["part_b_xl4_drops"]["b111_s11_post"] = {"status": "CLOSED_UNSAT_IN_S9_BY_PART_A"}
    else:
        with gzip.open(TORRE_B111_DIR / "s11_torre_quarticas_compacta.json.gz", "rt", encoding="utf-8") as f:
            torre_data = json.load(f)
        def tower_b111(x_const, dir_x, deg4_tbl, test_us):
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

        sel_s11 = sqx.discover_and_verify_super_quartics("b111_s11_post", sr_s11_post, env_b111["o_tt_111"], env_b111["b_tt_111"], lib_sq, comb, include_auto_gz=False)
        out["part_b_xl4_drops"]["b111_s11_post"] = run_xl4_with_full_drop_names(
            "B111_S11_POST_NS32", sr_s11_post, env_b111["o_tt_111"], env_b111["b_tt_111"], 32, 833200,
            sel_s11, comb, env_b111["tbl"], lib_xl4, lib_sq, tower_builder=tower_b111
        )

    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved H(16,4) Global deg<=3 + Drop Names report to {args.out} in {out['total_s']}s", flush=True)


if __name__ == "__main__":
    main()
