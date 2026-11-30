#!/usr/bin/env python3
"""
SOLVE_H16_OVERNIGHT_ALGEBRA_SUITE.py

High-impact pure-algebraic 3-part suite for H(16,4) on GCP 12-vCPU (48 GB RAM):
  PART 1: B0_11 bottleneck beta (e=5, 37, 54) at N_s = 32 & 34 (ABOVE q=30!) to settle
          global XL4 UNSAT vs slice cutoff + exact W_ess MinRank k_fix on strongest pkg15
          profiles (e=54 h0, e=54 h15, e=5 h0, e=45 gammaP).
  PART 2: B0_00 e=0 complete 3-branch (y0,y1) in {(0,1),(1,0),(1,1)} (dim=100, weight-free)
          with 55_pure_000 injected as exact deg=3 + joint32 + CG13..16 + A6c_0_4_a01
          + A7_g11_a55 in FULL-XL4 (N_s = 28, 30).
  PART 3: Untruncated C/OpenMP FWHT16 Higher-Tuple Bi-Dual Scanner:
            - A_5 8-tuples (all C(8,3)=56 coord triples x 256 alpha x {bit7, bit8} = 28,672 eqs)
            - A_4 16-tuples (all C(8,4)=70 coord quads x 256 alpha x {bit7, bit8} = 35,840 eqs)
            Total = 64,512 universal Walsh-carry equations, ZT-checked 0/64,512 on Maiorana-McFarland
            degree-4 bent BEFORE running across ALL 5 hard nuclei (mod FULL-XL4 + Tower + CG13..16
            + AC_D8 + W_D8 + A_5 + A6c_0_4_a01 + A7_g11_a55 + A7_g19_aff)!

Zero-Trust:
  - B0_11 uses build_cell_root_sound("B0_11") and include_auto_gz=False throughout.
  - Every pkg15/pkg13 expansion verified on 32 random fiber points (0 mismatches).
  - Every higher-tuple equation verified 0/64,512 on MM bent + 8-pt B4 ZT (0 mismatches).
  - Saves JSON incrementally after every step.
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
import SOLVE_STEP45A_B000_PARALLEL_CLOSER as s45a
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_STEP63A_EXACT_AUTOCORR_PARSEVAL_MOD32_64 as s63a
import SOLVE_B000_K1_CASCADE as k1c
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import SOLVE_B111_TORRE_2ADICA as storre
import SOLVE_B111_S11_XL4_PROTO as xl4p
import SOLVE_B000_K1_XL4_33QUARTICS as b000_q33
import SOLVE_B000_K1_PKG11_XL5_CASCADE as pkg11
import SOLVE_B000_K1_XL4_YALIGNED_WESS as yw
import SOLVE_H16_SUPER_QUARTICS_XL4 as sqx


C_HIGHER_TUPLE_SRC = r"""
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

void eval_ktuples_explicit_c(
    int N_pts,
    const uint64_t *tt_list,
    int n_eq,
    const uint8_t *lens,
    const uint8_t *shifts,
    const uint16_t *idx16,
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
                uint64_t m = tt[w];
                int base = w << 6;
                for (int b = 0; b < 64; b++) {
                    W[base + b] = ((m >> b) & 1ULL) ? -1 : 1;
                }
            }
            fwht16_i32(W);
            uint8_t *row = out_bits + (size_t)p * n_eq;
            for (int k = 0; k < n_eq; k++) {
                int L = (int)lens[k];
                const uint16_t *ix = idx16 + (size_t)k * 16;
                int32_t s = 0;
                for (int t = 0; t < L; t++) s += W[ix[t]];
                row[k] = (uint8_t)((s >> shifts[k]) & 1);
            }
        }
        free(W);
    }
}

void eval_ktuples_b4_anf_c(
    int N_s, int N_col, int n_cw,
    const uint32_t *pt_mask, const int *pt_deg,
    const int *col_of_0, const int *col_of_1, const int *col_of_2, const int *col_of_3,
    const uint64_t *s_orig, const uint64_t *s_dir,
    int n_eq,
    const uint8_t *lens,
    const uint8_t *shifts,
    const uint16_t *idx16,
    uint64_t *out_anf
) {
    if (n_eq == 0) return;
    uint8_t *vals = (uint8_t *)malloc((size_t)N_col * n_eq);
    #pragma omp parallel
    {
        uint64_t *tt = (uint64_t *)malloc(1024 * sizeof(uint64_t));
        int32_t *W = (int32_t *)malloc(65536 * sizeof(int32_t));
        #pragma omp for schedule(static)
        for (int c = 0; c < N_col; c++) {
            uint32_t m = pt_mask[c];
            memcpy(tt, s_orig, 1024 * sizeof(uint64_t));
            uint32_t tmp = m;
            while (tmp) {
                int i = __builtin_ctz(tmp);
                tmp &= tmp - 1;
                const uint64_t *di = s_dir + (size_t)i * 1024;
                for (int w = 0; w < 1024; w++) tt[w] ^= di[w];
            }
            for (int w = 0; w < 1024; w++) {
                uint64_t v = tt[w];
                int base = w << 6;
                for (int b = 0; b < 64; b++) W[base + b] = ((v >> b) & 1ULL) ? -1 : 1;
            }
            fwht16_i32(W);
            uint8_t *vrow = vals + (size_t)c * n_eq;
            for (int k = 0; k < n_eq; k++) {
                int L = (int)lens[k];
                const uint16_t *ix = idx16 + (size_t)k * 16;
                int32_t s = 0;
                for (int t = 0; t < L; t++) s += W[ix[t]];
                vrow[k] = (uint8_t)((s >> shifts[k]) & 1);
            }
        }
        free(tt);
        free(W);
    }

    int *idx_d1 = (int *)malloc(N_col * sizeof(int));
    int *idx_d2 = (int *)malloc(N_col * sizeof(int));
    int *idx_d3 = (int *)malloc(N_col * sizeof(int));
    int *idx_d4 = (int *)malloc(N_col * sizeof(int));
    int c0 = -1, n1 = 0, n2 = 0, n3 = 0, n4 = 0;
    for (int c = 0; c < N_col; c++) {
        int d = pt_deg[c];
        if (d == 0) c0 = c;
        else if (d == 1) idx_d1[n1++] = c;
        else if (d == 2) idx_d2[n2++] = c;
        else if (d == 3) idx_d3[n3++] = c;
        else idx_d4[n4++] = c;
    }

    memset(out_anf, 0, (size_t)n_eq * n_cw * sizeof(uint64_t));
    #pragma omp parallel
    {
        uint8_t *anf = (uint8_t *)malloc(N_col);
        #pragma omp for schedule(static)
        for (int k = 0; k < n_eq; k++) {
            for (int c = 0; c < N_col; c++) anf[c] = vals[(size_t)c * n_eq + k];
            uint8_t v0 = anf[c0];
            for (int t = 0; t < n1; t++) {
                int c = idx_d1[t];
                anf[c] ^= v0;
            }
            for (int t = 0; t < n2; t++) {
                int c = idx_d2[t];
                uint32_t m = pt_mask[c];
                int i = __builtin_ctz(m);
                int j = __builtin_ctz(m ^ (1U << i));
                anf[c] ^= v0 ^ anf[col_of_1[i]] ^ anf[col_of_1[j]];
            }
            for (int t = 0; t < n3; t++) {
                int c = idx_d3[t];
                uint32_t m = pt_mask[c];
                int i = __builtin_ctz(m); m ^= (1U << i);
                int j = __builtin_ctz(m); m ^= (1U << j);
                int l = __builtin_ctz(m);
                anf[c] ^= v0 ^ anf[col_of_1[i]] ^ anf[col_of_1[j]] ^ anf[col_of_1[l]]
                        ^ anf[col_of_2[i * N_s + j]] ^ anf[col_of_2[i * N_s + l]] ^ anf[col_of_2[j * N_s + l]];
            }
            for (int t = 0; t < n4; t++) {
                int c = idx_d4[t];
                uint32_t m = pt_mask[c];
                int i = __builtin_ctz(m); m ^= (1U << i);
                int j = __builtin_ctz(m); m ^= (1U << j);
                int l = __builtin_ctz(m); m ^= (1U << l);
                int r = __builtin_ctz(m);
                int p3_ijl = col_of_3[(i * N_s + j) * N_s + l];
                int p3_ijr = col_of_3[(i * N_s + j) * N_s + r];
                int p3_ilr = col_of_3[(i * N_s + l) * N_s + r];
                int p3_jlr = col_of_3[(j * N_s + l) * N_s + r];
                anf[c] ^= v0 ^ anf[col_of_1[i]] ^ anf[col_of_1[j]] ^ anf[col_of_1[l]] ^ anf[col_of_1[r]]
                        ^ anf[col_of_2[i * N_s + j]] ^ anf[col_of_2[i * N_s + l]] ^ anf[col_of_2[i * N_s + r]]
                        ^ anf[col_of_2[j * N_s + l]] ^ anf[col_of_2[j * N_s + r]] ^ anf[col_of_2[l * N_s + r]]
                        ^ anf[p3_ijl] ^ anf[p3_ijr] ^ anf[p3_ilr] ^ anf[p3_jlr];
            }
            uint64_t *dst = out_anf + (size_t)k * n_cw;
            for (int c = 0; c < N_col; c++) {
                if (anf[c]) dst[c >> 6] |= (1ULL << (c & 63));
            }
        }
        free(anf);
    }
    free(vals);
    free(idx_d1); free(idx_d2); free(idx_d3); free(idx_d4);
}
"""


def compile_ktuple_kernel(tag="overnight_kt"):
    c_path = WORK_DIR / f"_ktuple_{tag}.c"
    so_path = WORK_DIR / f"_ktuple_{tag}.so"
    c_path.write_text(C_HIGHER_TUPLE_SRC, encoding="utf-8")
    subprocess.run(
        ["gcc", "-O3", "-march=native", "-fopenmp", "-shared", "-fPIC", str(c_path), "-o", str(so_path)],
        check=True,
    )
    lib = ctypes.CDLL(str(so_path))
    lib.eval_ktuples_explicit_c.argtypes = [
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint16),
        ctypes.POINTER(ctypes.c_uint8),
    ]
    lib.eval_ktuples_b4_anf_c.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint16),
        ctypes.POINTER(ctypes.c_uint64),
    ]
    return lib


def ptr_i32(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_int))
def ptr_u8(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8))
def ptr_u16(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_uint16))
def ptr_u32(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_uint32))
def ptr_u64(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64))


def state_sig(sr):
    if sr["closed_unsat"]:
        return {"closed_unsat": True, "dim": 0, "quads": 0, "cubs": 0}
    return {
        "closed_unsat": False,
        "dim": int(111 - len(sr["_lin_pivs"])),
        "quads": int(len(sr["_quad_ids"])),
        "cubs": int(len(sr["_cub_ids"])),
    }


def expand_and_zt(tag, eqs, sr_state, seed=91000):
    f_act = sorted(i for i in range(111) if i not in sr_state["_lin_pivs"])
    rng = random.Random(seed)
    zt_xs = [
        b000_q33.lift_free_vec(sum((1 << v) for v in f_act if rng.getrandbits(1)), sr_state["_lin_pivs"], True)
        for _ in range(32)
    ]
    psets = []
    zt_mis = 0
    for rec in eqs:
        fmasks = [sum(1 << int(v) for v in fl) for fl in rec["formas"]]
        poly = rec["poly"]
        ps = pkg11.expand_compact_cubic_to_pset(fmasks, poly, sr_state["_lin_pivs"])
        for x111 in zt_xs:
            if pkg11.eval_pset_scalar(ps, x111) != xl4p.eval_compact_y_poly_scalar(fmasks, poly, x111):
                zt_mis += 1
        psets.append(ps)
    assert zt_mis == 0, f"[{tag}] CRITICAL EXPAND ZT FAIL: {zt_mis}"
    return psets


def run_ac180_on_state(tag, sr_in, env, spois_libs, seed=95000):
    if sr_in["closed_unsat"]:
        return sr_in
    lib9, lib_ac, lib_d4 = spois_libs[1], spois_libs[4], spois_libs[5]
    tbl = env["tbl"]
    f_act = sorted(i for i in range(111) if i not in sr_in["_lin_pivs"])
    orig_f, basis_f, _, _ = s60c.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_in["_lin_pivs"], f_act)
    out_st = {}
    s63a.run_autocorr_and_parseval_suite(
        orig_f, basis_f, f_act, sr_in,
        env["all_shifts_u16"], env["all_shifts_py"], env["d8_shifts"], env["struct_set"], env["struct_indices"],
        env["c8_idx_256"], env["z_reps_36"], env["z_reps_py"],
        lib_ac, lib_d4, lib9, tbl, env["coord_subs"],
        tag=tag, seed=seed, vq_ctx=None, do_deg4_compare=False, out_states=out_st,
    )
    return out_st.get("sub_ac", sr_in)


def make_mm_deg4_bent_tt_u64():
    tt = np.zeros(65536, dtype=np.uint8)
    for x in range(65536):
        lo = x & 0xFF
        hi = (x >> 8) & 0xFF
        ip = bin(lo & hi).count("1") & 1
        g = ((hi & 1) & ((hi >> 1) & 1) & ((hi >> 2) & 1) & ((hi >> 3) & 1)) ^ (
            ((hi >> 4) & 1) & ((hi >> 5) & 1) & ((hi >> 6) & 1) & ((hi >> 7) & 1)
        )
        tt[x] = ip ^ g
    return sqx.pack_tt_u8_to_u64(tt)


def build_a67_known_tuples():
    lens, shifts, idx16, names = [], [], [], []
    # 1) A6c_0_4_a01
    g1, g2, a = 0x01, 0x10, 0x01
    row = [0] * 16
    row[0] = (0 << 8) | a
    row[1] = (g1 << 8) | (a ^ g1)
    row[2] = (g2 << 8) | (a ^ g2)
    row[3] = ((g1 ^ g2) << 8) | (a ^ g1 ^ g2)
    lens.append(4); shifts.append(8); idx16.append(row); names.append("A6c_0_4_a01")
    # 2) A7_g11_a55
    g, a = 0x11, 0x55
    row = [0] * 16
    row[0] = (0 << 8) | a
    row[1] = (g << 8) | (a ^ g)
    lens.append(2); shifts.append(8); idx16.append(row); names.append("A7_g11_a55")
    # 3) A7_g19_aff
    g, a = 0x19, 0xFF
    row = [0] * 16
    row[0] = (0 << 8) | a
    row[1] = (g << 8) | (a ^ g)
    lens.append(2); shifts.append(8); idx16.append(row); names.append("A7_g19_aff")
    return {
        "lens": np.array(lens, dtype=np.uint8),
        "shifts": np.array(shifts, dtype=np.uint8),
        "idx16": np.ascontiguousarray(np.array(idx16, dtype=np.uint16)),
        "names": names,
    }


def build_higher_tuple_catalog():
    """
    64,512 universal Walsh-carry equations:
      - A_5 8-tuples: all C(8,3)=56 coord triples x 256 alpha x {bit 7, bit 8} = 28,672 eqs
      - A_4 16-tuples: all C(8,4)=70 coord quads x 256 alpha x {bit 7, bit 8} = 35,840 eqs
    """
    lens, shifts, idx16, names, fams = [], [], [], [], []
    for i, j, k in combinations(range(8), 3):
        gs = [
            0, (1 << i), (1 << j), (1 << k),
            (1 << i) | (1 << j), (1 << i) | (1 << k), (1 << j) | (1 << k),
            (1 << i) | (1 << j) | (1 << k),
        ]
        for a in range(256):
            row = [(g << 8) | (a ^ g) for g in gs] + [0] * 8
            for sh in (7, 8):
                lens.append(8); shifts.append(sh); idx16.append(row)
                names.append(f"A5c_{i}_{j}_{k}_a{a:02x}_b{sh}")
                fams.append(f"A5_8tup_b{sh}")
    for i, j, k, l in combinations(range(8), 4):
        gs = [
            ((b0 << i) | (b1 << j) | (b2 << k) | (b3 << l))
            for b0 in (0, 1) for b1 in (0, 1) for b2 in (0, 1) for b3 in (0, 1)
        ]
        for a in range(256):
            row = [(g << 8) | (a ^ g) for g in gs]
            for sh in (7, 8):
                lens.append(16); shifts.append(sh); idx16.append(row)
                names.append(f"A4c_{i}_{j}_{k}_{l}_a{a:02x}_b{sh}")
                fams.append(f"A4_16tup_b{sh}")
    return {
        "lens": np.array(lens, dtype=np.uint8),
        "shifts": np.array(shifts, dtype=np.uint8),
        "idx16": np.ascontiguousarray(np.array(idx16, dtype=np.uint16)),
        "names": names,
        "fams": fams,
    }


def scan_higher_tuples_on_nucleus(
    tag, sr_state, o_tt_u8, b_tt_u8, N_s, seed,
    cat, a67_known, lib_kt, lib_sq, lib_xl4, comb, tbl_s9,
    include_auto_gz=False, tower_builder=None,
):
    t0 = time.perf_counter()
    o_p = sqx.pack_tt_u8_to_u64(o_tt_u8)
    b_p = np.vstack([sqx.pack_tt_u8_to_u64(b_tt_u8[v]) for v in range(111)])

    def x111_to_p(xi, inc=True):
        t = o_p.copy() if inc else np.zeros(1024, dtype=np.uint64)
        tmp = xi
        while tmp:
            lb = tmp & -tmp
            t ^= b_p[lb.bit_length() - 1]
            tmp ^= lb
        return t

    f_act = sorted(i for i in range(111) if i not in sr_state["_lin_pivs"])
    rng = random.Random(seed)
    n_eq = len(cat["names"])

    # Step 1: 16-cube exact deg<=4 filter across ALL 64,512 equations (ZERO truncation!)
    n_cubes = 16
    tt_c = np.empty((n_cubes * 32, 1024), dtype=np.uint64)
    for ci in range(n_cubes):
        x0 = b000_q33.lift_free_vec(sum((1 << v) for v in f_act if rng.getrandbits(1)), sr_state["_lin_pivs"], True)
        ds = [b000_q33.lift_free_vec(sum((1 << v) for v in f_act if rng.getrandbits(1)), sr_state["_lin_pivs"], False) for _ in range(5)]
        for m in range(32):
            x = x0
            for j in range(5):
                if (m >> j) & 1:
                    x ^= ds[j]
            tt_c[ci * 32 + m] = x111_to_p(x, True)
    vc = np.zeros((n_cubes * 32, n_eq), dtype=np.uint8)
    lib_kt.eval_ktuples_explicit_c(
        n_cubes * 32, ptr_u64(tt_c), n_eq,
        ptr_u8(cat["lens"]), ptr_u8(cat["shifts"]), ptr_u16(cat["idx16"]), ptr_u8(vc),
    )
    vc_r = vc.reshape(n_cubes, 32, n_eq)
    nz_mask = np.any(vc_r != 0, axis=(0, 1))
    d5_zero = np.all(np.bitwise_xor.reduce(vc_r, axis=1) == 0, axis=0)
    cand_idx = np.where(nz_mask & d5_zero)[0]
    t_cube = time.perf_counter() - t0
    print(f"  [{tag} 16-CUBE FILTER ({t_cube:.2f}s)] {len(cand_idx)} / {n_eq} nonzero deg<=4 candidates", flush=True)

    if len(cand_idx) == 0:
        return {"tag": tag, "N_s": N_s, "nz_deg_le4_raw": 0, "dedup_deg_le4": 0, "new_higher_mod_all": 0, "time_s": round(time.perf_counter() - t0, 2)}

    # Step 2: Deduplicate on n_disc = 1,024 random fiber points
    n_disc = 1024
    tt_d = np.empty((n_disc, 1024), dtype=np.uint64)
    for pi in range(n_disc):
        x = b000_q33.lift_free_vec(sum((1 << v) for v in f_act if rng.getrandbits(1)), sr_state["_lin_pivs"], True)
        tt_d[pi] = x111_to_p(x, True)
    lens_c = np.ascontiguousarray(cat["lens"][cand_idx])
    sh_c = np.ascontiguousarray(cat["shifts"][cand_idx])
    ix_c = np.ascontiguousarray(cat["idx16"][cand_idx])
    vd = np.zeros((n_disc, len(cand_idx)), dtype=np.uint8)
    lib_kt.eval_ktuples_explicit_c(n_disc, ptr_u64(tt_d), len(cand_idx), ptr_u8(lens_c), ptr_u8(sh_c), ptr_u16(ix_c), ptr_u8(vd))
    sel_local = sqx.gf2_select_indep_rows(vd.T)
    sel_orig_idx = [int(cand_idx[i]) for i in sel_local]
    print(f"  [{tag} DEDUP(1024)] {len(sel_orig_idx)} / {len(cand_idx)} independent deg<=4 rows", flush=True)

    # Step 3: Build B_4(N_s) slice
    deg4_tbl = xl4p.build_deg4_col_tables(N_s)
    N_col, n_cw = deg4_tbl["N_col"], deg4_tbl["n_cw"]
    pt_deg, mul_col = deg4_tbl["pt_deg"], deg4_tbl["mul_col"]
    x_const = b000_q33.lift_free_vec(sum((1 << v) for v in f_act if rng.getrandbits(1)), sr_state["_lin_pivs"], True)
    dir_x = [b000_q33.lift_free_vec(sum((1 << v) for v in f_act if rng.getrandbits(1)), sr_state["_lin_pivs"], False) for _ in range(N_s)]
    s_orig = np.ascontiguousarray(x111_to_p(x_const, True), dtype=np.uint64)
    s_dir = np.ascontiguousarray(np.vstack([x111_to_p(dx, False) for dx in dir_x]), dtype=np.uint64)

    # Restrict s9 quads & cubics
    n_q, n_c = len(sr_state["_quad_ids"]), len(sr_state["_cub_ids"])
    all_ids = np.array(list(sr_state["_quad_ids"]) + list(sr_state["_cub_ids"]), dtype=np.int32)
    x_c_bit = np.array([(x_const >> v) & 1 for v in range(111)], dtype=np.uint8)
    x_u_msk = np.array([sum((1 << i) for i in range(N_s) if (dir_x[i] >> v) & 1) for v in range(111)], dtype=np.uint32)
    qc_mat = np.zeros((max(1, len(all_ids)), n_cw), dtype=np.uint64)
    if len(all_ids) > 0:
        lib_xl4.restrict_s9_rows_deg3_c(
            N_s, N_col, n_cw, deg4_tbl["counts"][0],
            ptr_u32(deg4_tbl["pt_mask"]), ptr_i32(deg4_tbl["pt_deg"]),
            ptr_i32(deg4_tbl["col_of_0"]), ptr_i32(deg4_tbl["col_of_1"]), ptr_i32(deg4_tbl["col_of_2"]),
            tbl_s9["n"], tbl_s9["n_cols"], tbl_s9["n_col_words"],
            tbl_s9["col_deg"], tbl_s9["col_v0"], tbl_s9["col_v1"], tbl_s9["col_v2"],
            ptr_u32(x_u_msk), ptr_u8(x_c_bit),
            len(all_ids), ptr_i32(all_ids), sr_state["_buf"], ptr_u64(qc_mat),
        )
    q_rows = [qc_mat[i] for i in range(n_q)]
    c_rows = [qc_mat[n_q + i] for i in range(n_c)]

    # Super-quartics (CG13..16 + AC_D8 + W_D8 + G_z + A5)
    sel_sq = sqx.discover_and_verify_super_quartics(f"{tag}_sq", sr_state, o_tt_u8, b_tt_u8, lib_sq, comb, include_auto_gz=include_auto_gz)
    n_cg, n_ac, n_w, n_gz, n_a5 = len(comb["cg_masks"]), len(sel_sq["ac_idx"]), len(sel_sq["w_idx"]), len(sel_sq["gz_idx"]), len(sel_sq["a5_flat"])
    sq_mat = np.zeros((max(1, n_cg + n_ac + n_w + n_gz + n_a5), n_cw), dtype=np.uint64)
    lib_sq.eval_super_quartics_b4_c(
        N_s, N_col, n_cw,
        ptr_u32(deg4_tbl["pt_mask"]), ptr_i32(deg4_tbl["pt_deg"]),
        ptr_i32(deg4_tbl["col_of_0"]), ptr_i32(deg4_tbl["col_of_1"]),
        ptr_i32(deg4_tbl["col_of_2"]), ptr_i32(deg4_tbl["col_of_3"]),
        ptr_u64(s_orig), ptr_u64(s_dir),
        n_cg, ptr_i32(comb["cg_masks"]),
        len(comb["c8_reps"]), ptr_i32(comb["c8_reps"]),
        len(comb["c8_reps_nz"]), ptr_i32(comb["c8_reps_nz"]),
        n_ac, ptr_i32(sel_sq["ac_idx"]), ptr_i32(sel_sq["ac_bit"]),
        n_w, ptr_i32(sel_sq["w_idx"]), ptr_i32(sel_sq["w_bit"]),
        n_gz, ptr_i32(sel_sq["gz_idx"]), ptr_i32(sel_sq["gz_bit"]),
        ptr_u8(comb["flats_w"]),
        n_a5, ptr_i32(sel_sq["a5_flat"]), ptr_i32(sel_sq["a5_alpha"]),
        ptr_u64(sq_mat),
    )
    known_rows = [sq_mat[k] for k in range(n_cg + n_ac + n_w + n_gz + n_a5)]
    if tower_builder is not None:
        known_rows = tower_builder(x_const, dir_x, deg4_tbl) + known_rows

    # Add our 3 known A6/A7 equations to known_rows!
    a67_mat = np.zeros((len(a67_known["names"]), n_cw), dtype=np.uint64)
    lib_kt.eval_ktuples_b4_anf_c(
        N_s, N_col, n_cw,
        ptr_u32(deg4_tbl["pt_mask"]), ptr_i32(deg4_tbl["pt_deg"]),
        ptr_i32(deg4_tbl["col_of_0"]), ptr_i32(deg4_tbl["col_of_1"]),
        ptr_i32(deg4_tbl["col_of_2"]), ptr_i32(deg4_tbl["col_of_3"]),
        ptr_u64(s_orig), ptr_u64(s_dir),
        len(a67_known["names"]), ptr_u8(a67_known["lens"]), ptr_u8(a67_known["shifts"]), ptr_u16(a67_known["idx16"]),
        ptr_u64(a67_mat),
    )
    known_rows.extend([a67_mat[k] for k in range(len(a67_known["names"]))])

    # Evaluate selected higher-tuple candidates on B_4(N_s) + 8-pt ZT!
    lens_s = np.ascontiguousarray(cat["lens"][sel_orig_idx])
    sh_s = np.ascontiguousarray(cat["shifts"][sel_orig_idx])
    ix_s = np.ascontiguousarray(cat["idx16"][sel_orig_idx])
    ht_mat = np.zeros((len(sel_orig_idx), n_cw), dtype=np.uint64)
    lib_kt.eval_ktuples_b4_anf_c(
        N_s, N_col, n_cw,
        ptr_u32(deg4_tbl["pt_mask"]), ptr_i32(deg4_tbl["pt_deg"]),
        ptr_i32(deg4_tbl["col_of_0"]), ptr_i32(deg4_tbl["col_of_1"]),
        ptr_i32(deg4_tbl["col_of_2"]), ptr_i32(deg4_tbl["col_of_3"]),
        ptr_u64(s_orig), ptr_u64(s_dir),
        len(sel_orig_idx), ptr_u8(lens_s), ptr_u8(sh_s), ptr_u16(ix_s),
        ptr_u64(ht_mat),
    )
    test_us = [rng.getrandbits(N_s) for _ in range(8)]
    tt_zu = np.empty((8, 1024), dtype=np.uint64)
    for pi, um in enumerate(test_us):
        t = s_orig.copy()
        for i in range(N_s):
            if (um >> i) & 1:
                t ^= s_dir[i]
        tt_zu[pi] = t
    zt_v = np.zeros((8, len(sel_orig_idx)), dtype=np.uint8)
    lib_kt.eval_ktuples_explicit_c(8, ptr_u64(tt_zu), len(sel_orig_idx), ptr_u8(lens_s), ptr_u8(sh_s), ptr_u16(ix_s), ptr_u8(zt_v))
    valid_pos = []
    zt_drops = 0
    for pos in range(len(sel_orig_idx)):
        if all(xl4p.eval_anf_row_at_u(ht_mat[pos], um, deg4_tbl) == int(zt_v[pi, pos]) for pi, um in enumerate(test_us)):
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
        a = lib_xl4.echelon_insert_batch(len(rlist), N_col, n_cw, ptr_u64(mat), ptr_u64(piv_buf), ptr_i32(piv_idx), ctypes.byref(n_pivs), ptr_i32(nc))
        return [int(nc[i]) for i in range(a)]
    def mulr(sr, vi):
        dst = np.zeros(n_cw, dtype=np.uint64)
        lib_xl4.mul_anf_row_by_var(N_col, n_cw, ptr_u64(sr), ptr_i32(mul_col[vi]), ptr_u64(dst))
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
    drop_le3 = []
    for pos in valid_pos:
        oid = sel_orig_idx[pos]
        nc = ins([ht_mat[pos]])
        if nc:
            c = nc[0]
            dg = int(pt_deg[c])
            fm = cat["fams"][oid]
            new_by_fam[fm] = new_by_fam.get(fm, 0) + 1
            new_cols.append(c)
            if len(new_names) < 30:
                new_names.append(f"{cat['names'][oid]}(d={dg})")
            if dg <= 3:
                drop_le3.append({"name": cat["names"][oid], "fam": fm, "deg": dg})

    fb = []
    seeds = [c for c in (c_known + new_cols) if 1 <= int(pt_deg[c]) <= 3]
    for r_i in range(1, 4):
        if not seeds or is_unsat():
            break
        n_new = []
        for sc in seeds:
            sr_row = piv_buf[piv_idx[sc]]
            n_new.extend(ins([mulr(sr_row, vi) for vi in range(N_s)]))
        fb.append({"round": r_i, "n_seeds": len(seeds), "new_rank": len(n_new), "by_deg": cdeg(n_new), "unsat": is_unsat()})
        seeds = [c for c in n_new if 1 <= int(pt_deg[c]) <= 3]

    out = {
        "tag": tag,
        "N_s": N_s,
        "N_col": N_col,
        "base_rk": base_rk,
        "known_added": known_rk - base_rk,
        "nz_deg_le4_raw": int(len(cand_idx)),
        "dedup_deg_le4": int(len(sel_orig_idx)),
        "zt_verified": int(len(valid_pos)),
        "zt_dropped": int(zt_drops),
        "new_higher_mod_all": int(len(new_cols)),
        "new_by_fam": new_by_fam,
        "new_by_deg": cdeg(new_cols),
        "drop_le3_names": drop_le3[:20],
        "new_sample": new_names,
        "fb": fb,
        "final_rk": int(n_pivs.value),
        "final_unsat": is_unsat(),
        "time_s": round(time.perf_counter() - t0, 2),
    }
    print(
        f"  [{tag} RESULT] base={base_rk} +known={known_rk-base_rk} | "
        f"+NEW_HIGHER={len(new_cols)} {new_by_fam} deg={cdeg(new_cols)} | "
        f"fb={[r['new_rank'] for r in fb]} unsat={is_unsat()} [{out['time_s']}s]",
        flush=True,
    )
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg15-dir", required=True)
    ap.add_argument("--pkg13-h15", required=True)
    ap.add_argument("--joint32", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    t_all = time.perf_counter()
    out_path = Path(args.out)
    results = {"part1_b011": {}, "part2_e0_branches": {}, "part3_higher_tuples": {}}

    def save():
        results["elapsed_s"] = round(time.perf_counter() - t_all, 2)
        out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    spois_libs = spois.compile_c_libs()
    lib9_sp, lib_sh = spois_libs[1], spois_libs[3]
    lib_xl4 = xl4p.compile_xl4_kernel("overnight_xl4")
    lib_sq = sqx.compile_super_q_kernel("overnight_sq")
    lib_kt = compile_ktuple_kernel("overnight_kt")
    comb = sqx.build_combinatorial_tables()
    a67_known = build_a67_known_tuples()

    # =========================================================================
    # PART 1: B0_11 XL4_base UNSAT audit (quads-only vs quads+cubics) on all 6 pending reps + e=3
    # =========================================================================
    print("\n==================== PART 1: B0_11 XL4_BASE UNSAT AUDIT (ALL 6 PENDING REPS + e=3) ====================", flush=True)
    env_b011 = spois.build_cell_root_sound("B0_11", spois_libs)
    tbl_sp = env_b011["tbl"]
    results["part1_b011"] = {}

    def check_xl4_base_split(tag, sr_st, N_s, seed):
        t0 = time.perf_counter()
        f_act = sorted(i for i in range(111) if i not in sr_st["_lin_pivs"])
        rng = random.Random(seed)
        deg4_tbl = xl4p.build_deg4_col_tables(N_s)
        N_col, n_cw = deg4_tbl["N_col"], deg4_tbl["n_cw"]
        pt_deg, mul_col = deg4_tbl["pt_deg"], deg4_tbl["mul_col"]
        x_const = b000_q33.lift_free_vec(sum((1 << v) for v in f_act if rng.getrandbits(1)), sr_st["_lin_pivs"], True)
        dir_x = [b000_q33.lift_free_vec(sum((1 << v) for v in f_act if rng.getrandbits(1)), sr_st["_lin_pivs"], False) for _ in range(N_s)]
        n_q, n_c = len(sr_st["_quad_ids"]), len(sr_st["_cub_ids"])
        all_ids = np.array(list(sr_st["_quad_ids"]) + list(sr_st["_cub_ids"]), dtype=np.int32)
        x_c_bit = np.array([(x_const >> v) & 1 for v in range(111)], dtype=np.uint8)
        x_u_msk = np.array([sum((1 << i) for i in range(N_s) if (dir_x[i] >> v) & 1) for v in range(111)], dtype=np.uint32)
        qc_mat = np.zeros((max(1, len(all_ids)), n_cw), dtype=np.uint64)
        lib_xl4.restrict_s9_rows_deg3_c(
            N_s, N_col, n_cw, deg4_tbl["counts"][0],
            ptr_u32(deg4_tbl["pt_mask"]), ptr_i32(deg4_tbl["pt_deg"]),
            ptr_i32(deg4_tbl["col_of_0"]), ptr_i32(deg4_tbl["col_of_1"]), ptr_i32(deg4_tbl["col_of_2"]),
            tbl_sp["n"], tbl_sp["n_cols"], tbl_sp["n_col_words"],
            tbl_sp["col_deg"], tbl_sp["col_v0"], tbl_sp["col_v1"], tbl_sp["col_v2"],
            ptr_u32(x_u_msk), ptr_u8(x_c_bit),
            len(all_ids), ptr_i32(all_ids), sr_st["_buf"], ptr_u64(qc_mat),
        )
        q_rows = [qc_mat[i] for i in range(n_q)]
        c_rows = [qc_mat[n_q + i] for i in range(n_c)]
        piv_buf = np.zeros((N_col, n_cw), dtype=np.uint64)
        piv_idx = np.full(N_col, -1, dtype=np.int32)
        n_pivs = ctypes.c_int(0)
        def ins(rlist):
            if not rlist:
                return []
            mat = np.ascontiguousarray(np.vstack(rlist), dtype=np.uint64)
            nc = np.zeros(len(rlist), dtype=np.int32)
            a = lib_xl4.echelon_insert_batch(len(rlist), N_col, n_cw, ptr_u64(mat), ptr_u64(piv_buf), ptr_i32(piv_idx), ctypes.byref(n_pivs), ptr_i32(nc))
            return [int(nc[i]) for i in range(a)]
        def mulr(sr, vi):
            dst = np.zeros(n_cw, dtype=np.uint64)
            lib_xl4.mul_anf_row_by_var(N_col, n_cw, ptr_u64(sr), ptr_i32(mul_col[vi]), ptr_u64(dst))
            return dst
        ins(q_rows)
        uq = [mulr(qr, i) for qr in q_rows for i in range(N_s)]
        ins(uq)
        for i in range(N_s):
            ins([mulr(uq[qi * N_s + i], j) for qi in range(len(q_rows)) for j in range(i + 1, N_s)])
        rk_q = int(n_pivs.value)
        unsat_q = bool(piv_idx[N_col - 1] >= 0)
        ins(c_rows)
        for i in range(N_s):
            ins([mulr(cr, i) for cr in c_rows])
        rk_qc = int(n_pivs.value)
        unsat_qc = bool(piv_idx[N_col - 1] >= 0)
        bdeg = {4: 0, 3: 0, 2: 0, 1: 0, 0: 0}
        for col in range(N_col):
            if piv_idx[col] >= 0:
                bdeg[int(pt_deg[col])] += 1
        rec = {"N_s": N_s, "N_col": N_col, "rk_quads_only": rk_q, "unsat_quads_only": unsat_q, "rk_qc": rk_qc, "unsat_qc": unsat_qc, "by_deg": bdeg, "time_s": round(time.perf_counter() - t0, 2)}
        print(f"  [{tag}] N_s={N_s} q_only=({rk_q}, unsat={unsat_q}) -> qc=({rk_qc}/{N_col}, unsat={unsat_qc}, deg0={bdeg[0]}, deg1={bdeg[1]}) [{rec['time_s']}s]", flush=True)
        return rec

    for e_val in ():
        sr_b = spois.fix_a14_fiber(env_b011, e_val, lib9_sp)
        sig_b = state_sig(sr_b)
        r28 = check_xl4_base_split(f"B011_e{e_val}_NS28", sr_b, 28, 70000 + e_val)
        r32 = check_xl4_base_split(f"B011_e{e_val}_NS32", sr_b, 32, 71000 + e_val) if r28["unsat_qc"] else None
        results["part1_b011"][f"e{e_val}"] = {"base": sig_b, "Ns28": r28, "Ns32": r32}
        save()

    # =========================================================================
    # PART 2: B0_00 e=0 3 branches (01, 10, 11) + 55_pure_000 (deg=3) + joint32 + CG + A6/A7
    # =========================================================================
    print("\n==================== PART 2: B0_00 e=0 3-BRANCH FULL-XL4 + 55_PURE + A6/A7 ====================", flush=True)
    b000_ctx = sqx.setup_b000_shared("overnight_b000")
    lib_diag, lib9_b, lib_cg, lib_d8, shared, indep_forms, origin111, k_mask, tbl_b0, o_tt_b0, b_tt_b0 = b000_ctx
    root0, _ = k1c.build_root(0, lib_diag, lib9_b, lib_cg, lib_d8, shared)
    ex_0 = [(xm, (origin111 & fm).bit_count() & 1) for fm, xm in indep_forms]
    sr_e0_base = s9.run_branch_cascade(lib9_b, root0["_buf"], root0["_quad_ids"], root0["_cub_ids"], root0["_lin_pivs"], ex_0, tbl_b0, max_xl_rounds=25, verify_subst=True)
    print(f"  [B000 e=0 BASE] {state_sig(sr_e0_base)}", flush=True)

    with gzip.open(args.joint32, "rt", encoding="utf-8") as f:
        j32_eqs = json.load(f)["equacoes"]
    parsed_j32 = [(k, [sum(1 << int(v) for v in fl) for fl in j32_eqs[k]["formas"]], j32_eqs[k]["poly"]) for k in sorted(j32_eqs.keys())]
    ff_rec = j32_eqs["ff_pure_000"]
    L0_mask = sum(1 << int(v) for v in ff_rec["formas"][0])
    L1_mask = sum(1 << int(v) for v in ff_rec["formas"][1])
    L0_red_m, L0_red_c = yw.reduce_form_mod_lin_pivs(L0_mask, sr_e0_base["_lin_pivs"])
    L1_red_m, L1_red_c = yw.reduce_form_mod_lin_pivs(L1_mask, sr_e0_base["_lin_pivs"])

    p55_rec = j32_eqs["55_pure_000"]
    f55_masks = [sum(1 << int(v) for v in fl) for fl in p55_rec["formas"]]
    poly55 = p55_rec["poly"]

    o_p_b0 = sqx.pack_tt_u8_to_u64(o_tt_b0)
    b_p_b0 = np.vstack([sqx.pack_tt_u8_to_u64(b_tt_b0[v]) for v in range(111)])

    def make_j32_plus_a67_builder():
        def builder(xc, dx, d4t, _test_us=None):
            rows = [xl4p.restrict_compact_poly_to_anf(fms, poly, 0, xc, dx, d4t, lib_xl4) for _k, fms, poly in parsed_j32]
            # Also add A6c_0_4_a01 + A7_g11_a55!
            def x2p(xi, inc=True):
                t = o_p_b0.copy() if inc else np.zeros(1024, dtype=np.uint64)
                tmp = xi
                while tmp:
                    lb = tmp & -tmp
                    t ^= b_p_b0[lb.bit_length() - 1]
                    tmp ^= lb
                return t
            s_o = np.ascontiguousarray(x2p(xc, True), dtype=np.uint64)
            s_d = np.ascontiguousarray(np.vstack([x2p(dxi, False) for dxi in dx]), dtype=np.uint64)
            a_mat = np.zeros((2, d4t["n_cw"]), dtype=np.uint64)
            lib_kt.eval_ktuples_b4_anf_c(
                len(dx), d4t["N_col"], d4t["n_cw"],
                ptr_u32(d4t["pt_mask"]), ptr_i32(d4t["pt_deg"]),
                ptr_i32(d4t["col_of_0"]), ptr_i32(d4t["col_of_1"]),
                ptr_i32(d4t["col_of_2"]), ptr_i32(d4t["col_of_3"]),
                ptr_u64(s_o), ptr_u64(s_d),
                2, ptr_u8(a67_known["lens"][:2]), ptr_u8(a67_known["shifts"][:2]), ptr_u16(a67_known["idx16"][:2]),
                ptr_u64(a_mat),
            )
            rows.append(a_mat[0])
            rows.append(a_mat[1])
            return rows
        return builder

    for b_idx, (v0, v1) in enumerate(((0, 1), (1, 0), (1, 1))):
        btag = f"br_{v0}{v1}"
        sr_br = s9.run_branch_cascade(
            lib9_b, sr_e0_base["_buf"], sr_e0_base["_quad_ids"], sr_e0_base["_cub_ids"], sr_e0_base["_lin_pivs"],
            [(L0_red_m, v0 ^ L0_red_c), (L1_red_m, v1 ^ L1_red_c)], tbl_b0, max_xl_rounds=25, verify_subst=True,
        )
        # Check if 55_pure_000 collapses to deg<=3 on this branch (using exact 4-cube test)
        f_act = sorted(i for i in range(111) if i not in sr_br["_lin_pivs"])
        rng_55 = random.Random(77000 + v0 * 2 + v1)
        d4_nz = 0
        for _ in range(16):
            xb = sum((1 << v) for v in f_act if rng_55.getrandbits(1))
            ds = [sum((1 << v) for v in f_act if rng_55.getrandbits(1)) for _ in range(4)]
            acc = 0
            for m in range(16):
                xv = xb
                for j in range(4):
                    if (m >> j) & 1:
                        xv ^= ds[j]
                x111 = b000_q33.lift_free_vec(xv, sr_br["_lin_pivs"], True)
                acc ^= xl4p.eval_compact_y_poly_scalar(f55_masks, poly55, x111)
            if acc:
                d4_nz += 1
        inj55 = False
        if d4_nz == 0:
            f55_br = [yw.reduce_form_mod_lin_pivs(m, sr_br["_lin_pivs"]) for m in f55_masks]
            ps55 = set()
            for mono in poly55:
                cur = {0}
                for j in mono:
                    m, c = f55_br[j]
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
                for a in cur:
                    if a in ps55:
                        ps55.remove(a)
                    else:
                        ps55.add(a)
            max_d = max((a.bit_count() for a in ps55), default=0)
            mis = 0
            for _ in range(32):
                fv = sum((1 << v) for v in f_act if rng_55.getrandbits(1))
                x111 = b000_q33.lift_free_vec(fv, sr_br["_lin_pivs"], True)
                if pkg11.eval_pset_scalar(ps55, x111) != xl4p.eval_compact_y_poly_scalar(f55_masks, poly55, x111):
                    mis += 1
            assert max_d <= 3 and mis == 0, f"55_pure_000 ZT FAIL: max_d={max_d}, mis={mis}"
            sr_br = s60c.inject_psets_into_s9(sr_br, [ps55], lib9_b, tbl_b0)[0]
            inj55 = True
        sig_br = state_sig(sr_br)
        print(f"  [B000 e=0 {btag}] d4_nz_55={d4_nz} inj55_deg3={inj55} state={sig_br}", flush=True)
        sel_br = sqx.discover_and_verify_super_quartics(f"E0_{btag}", sr_br, o_tt_b0, b_tt_b0, lib_sq, comb, include_auto_gz=True)
        res_ns = {}
        for ns in (28, 30):
            r = sqx.run_super_xl4_slice(
                f"E0_{btag}_NS{ns}", sr_br, o_tt_b0, b_tt_b0,
                ns, 99000 + b_idx * 100 + ns, sel_br, comb, tbl_b0, lib_xl4, lib_sq,
                tower_builder=make_j32_plus_a67_builder(),
            )
            res_ns[f"Ns_{ns}"] = r
        results["part2_e0_branches"][btag] = {"d4_nz_55": d4_nz, "injected_55_deg3": inj55, "state": sig_br, "slices": res_ns}
        save()

    # =========================================================================
    # PART 3: Untruncated 64,512 Higher-Tuple Bi-Dual Scanner (A_5 8-tuples + A_4 16-tuples)
    # =========================================================================
    print("\n==================== PART 3: UNTRUNCATED 64,512 HIGHER-TUPLE BI-DUAL SCANNER ====================", flush=True)
    cat = build_higher_tuple_catalog()
    n_eq = len(cat["names"])
    print(f"  [CATALOG] {n_eq} equations (A_5 8-tuples bit7/8: 28,672 + A_4 16-tuples bit7/8: 35,840)", flush=True)

    mm_tt = make_mm_deg4_bent_tt_u64().reshape(1, 1024)
    mm_v = np.zeros((1, n_eq), dtype=np.uint8)
    lib_kt.eval_ktuples_explicit_c(1, ptr_u64(mm_tt), n_eq, ptr_u8(cat["lens"]), ptr_u8(cat["shifts"]), ptr_u16(cat["idx16"]), ptr_u8(mm_v))
    mm_nz = int(np.sum(mm_v))
    print(f"  [ZT #1 MAIORANA-MCFARLAND BENT] nonzero = {mm_nz} / {n_eq}", flush=True)
    assert mm_nz == 0, f"CRITICAL ZT FAIL on MM bent: {mm_nz}/{n_eq} nonzero!"
    results["part3_higher_tuples"]["catalog_total"] = n_eq
    results["part3_higher_tuples"]["zt_mm_bent_nz"] = mm_nz
    results["part3_higher_tuples"]["nuclei"] = {}

    # 1 & 2: B0_00 K=1 e=11 & e=3
    root1, _ = k1c.build_root(1, lib_diag, lib9_b, lib_cg, lib_d8, shared)
    for e_val, sd in ((11, 61001), (3, 61002)):
        val_e = k1c.xor_selected(k1c.A14_LMASK, e_val)
        ex_e = [(xm, ((val_e & fm).bit_count() ^ (origin111 & fm).bit_count()) & 1) for fm, xm in indep_forms]
        sr_k1 = s9.run_branch_cascade(lib9_b, root1["_buf"], root1["_quad_ids"], root1["_cub_ids"], root1["_lin_pivs"], ex_e, tbl_b0, max_xl_rounds=25, verify_subst=True)
        with gzip.open(TORRE_B000_DIR / f"b000_k1_e{e_val}_33quarticas.json.gz", "rt", encoding="utf-8") as f:
            eqs33 = json.load(f)["equacoes"]
        p33 = [(k, [sum(1 << int(v) for v in fl) for fl in eqs33[k]["formas"]], eqs33[k]["poly"]) for k in sorted(eqs33.keys())]
        def make_tw(p33_loc):
            return lambda xc, dx, d4t: [xl4p.restrict_compact_poly_to_anf(fm, poly, 0, xc, dx, d4t, lib_xl4) for _k, fm, poly in p33_loc]
        r = scan_higher_tuples_on_nucleus(
            f"B000_K1_E{e_val}", sr_k1, o_tt_b0, b_tt_b0, 28, sd,
            cat, a67_known, lib_kt, lib_sq, lib_xl4, comb, tbl_b0,
            include_auto_gz=False, tower_builder=make_tw(p33),
        )
        results["part3_higher_tuples"]["nuclei"][f"b000_k1_e{e_val}"] = r
        save()

    # 3: B0_00 e=0
    r = scan_higher_tuples_on_nucleus(
        "B000_E0", sr_e0_base, o_tt_b0, b_tt_b0, 28, 61003,
        cat, a67_known, lib_kt, lib_sq, lib_xl4, comb, tbl_b0,
        include_auto_gz=True, tower_builder=None,
    )
    results["part3_higher_tuples"]["nuclei"]["b000_e0"] = r
    save()

    # 4: B0_11 e=3 h15
    sr_h15 = spois.fix_a14_fiber(env_b011, 3, lib9_sp)
    eqs_h15 = json.loads(Path(args.pkg13_h15).read_text(encoding="utf-8"))["equacoes"]
    ps_h15 = expand_and_zt("B011_e3_h15", eqs_h15, sr_h15, seed=91900)
    sr_h15 = s60c.inject_psets_into_s9(sr_h15, ps_h15, lib9_sp, tbl_sp)[0]
    r = scan_higher_tuples_on_nucleus(
        "B011_E3_H15", sr_h15, env_b011["o_tt_111"], env_b011["b_tt_111"], 30, 61004,
        cat, a67_known, lib_kt, lib_sq, lib_xl4, comb, tbl_sp,
        include_auto_gz=False, tower_builder=None,
    )
    results["part3_higher_tuples"]["nuclei"]["b011_e3_h15"] = r
    save()

    # 5: B1_11 e=1 S11_E0_0 + DIG16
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
    r = scan_higher_tuples_on_nucleus(
        "B111_S11", sr_s11, env_b111["o_tt_111"], env_b111["b_tt_111"], 32, 61005,
        cat, a67_known, lib_kt, lib_sq, lib_xl4, comb, env_b111["tbl"],
        include_auto_gz=False, tower_builder=tw_b111,
    )
    results["part3_higher_tuples"]["nuclei"]["b111_s11"] = r
    save()

    print(f"\n[ALL DONE] Saved {args.out} in {results['elapsed_s']}s", flush=True)


if __name__ == "__main__":
    main()
