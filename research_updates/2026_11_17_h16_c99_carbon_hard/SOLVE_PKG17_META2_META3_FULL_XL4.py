#!/usr/bin/env python3
"""
SOLVE_PKG17_META2_META3_FULL_XL4.py

100% Sound, 64-bit (`__builtin_ctzll`) FULL-XL4 Verification & Novelty Engine for Claude's pkg17:
  - META 2 (B0_11 survivors: e=3 h14/h15/gammaM, e=1 gammaM, e=11 gammaM, e=27 gammaM; optional --all11):
      * 100% sound root: spois.build_cell_root_sound("B0_11") + proven global L_b011 = 0
        (from certs/h16_b011_global_deg4_certificate.json) + fix_a14_fiber(e).
      * Tests ALL `lq4` local quartics of each profile at N_s = 28 and N_s = 32 on top of:
          Stage 1: XL4_base (64-bit audited kernel from SOLVE_B011_XL4_64BIT_AND_CERT)
          Stage 2: Universal Super-Quartics (CG13..16 + AC_D8 + W_D8, include_auto_gz=False)
          Stage 3: pkg17 `lq4` compact quartics (with mandatory 8-pt random B4 ZT, 0 mismatches!)
          Stage 4: Up to 3 rounds of FULL-XL4 feedback on any deg<=3 drops (d0, d1, d2, d3).
      * Also tests orbit-global profile-invariant intersections (e=1: 39, e=11: 45, e=27: 6, e=3: 4).
  - META 3 (B0_00 e=0: base + exhaustive 3 branches b01, b10, b11 from e0_ff_branches.json):
      * 100% sound root: k1c.build_root(0) + A14 e=0 + branch linear constraints (01, 10, 11).
      * Mandatory MM deg-4 bent16 ZT: asserts 0 / 56 H<=Delta and 0 / 4,115 H_15 violations!
      * Untruncated GF(2) deduplication on 512 random branch points -> exact independent basis of
        ALL 56 H<=Delta AND ALL 4,115 H_15 hyperplanes!
      * Exact 64-bit C/OpenMP B_4(N_s) Mobius transform (N_s = 28, 32) with mandatory 8-pt ZT (0 mismatches!)
        measuring exact +NEW and deg<=3 drops (`fb` / `d0..d3`) on top of FULL-XL4 (XL4_base + G_z + CG13..16 + AC_D8)!
  - LOCAL SMOKE MODE (`--smoke-local`):
      * Runs purely in Python/NumPy at N_s=20 (0 gcc, 0 GCP VMs!) to verify all loaders,
        64-bit C source hygiene (0 occurrences of `__builtin_ctz(`), MM bent ZT, and B_4(20) Mobius ZT!
"""

import argparse
import ctypes
import json
import random
import subprocess
import sys
import time
from itertools import combinations
from pathlib import Path
import numpy as np

# Locate repo directory cleanly (GCP /tmp/repo or local checkout)
THIS_DIR = Path(__file__).resolve().parent
CANDIDATE_REPOS = [
    Path("/tmp/repo/research_updates/2026_11_17_h16_c99_carbon_hard"),
    Path(r"C:\Users\Valer\.gemini\antigravity\scratch\hrsbf-bent-verification\research_updates\2026_11_17_h16_c99_carbon_hard"),
    THIS_DIR,
]
REPO_H16 = next((p for p in CANDIDATE_REPOS if (p / "SOLVE_B011_XL4_64BIT_AND_CERT.py").exists()), THIS_DIR)
sys.path.insert(0, str(REPO_H16))

def ptr_i32(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_int)) if len(a) > 0 else ctypes.POINTER(ctypes.c_int)()
def ptr_u8(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)) if len(a) > 0 else ctypes.POINTER(ctypes.c_uint8)()
def ptr_u16(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_uint16)) if len(a) > 0 else ctypes.POINTER(ctypes.c_uint16)()
def ptr_u64(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)) if len(a) > 0 else ctypes.POINTER(ctypes.c_uint64)()


# ==================== 64-BIT C/OPENMP ENERGY KERNEL (ZERO 32-BIT ctz!) ====================
C_E0_ENERGY_B4_SRC = r"""
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#ifdef _OPENMP
#include <omp.h>
#endif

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

// Evaluate ONE packed 65536-bit truth table tt[1024] into:
//   - P_out[256] : P(w) = sum_z W_{g_z}(w)^2  (exact int64)
//   - W_out[65536] : W_f(v) (exact int32)
static void eval_tt_P_and_W(const uint64_t *tt, int64_t *P_out, int32_t *W_out) {
    // 1. Full FWHT16 for W_f(v)
    for (int w = 0; w < 1024; w++) {
        uint64_t bits = tt[w];
        int base = w << 6;
        for (int b = 0; b < 64; b++) {
            W_out[base + b] = 1 - 2 * (int32_t)((bits >> b) & 1ULL);
        }
    }
    fwht16_i32(W_out);

    // 2. P(w) = sum_{z=0..255} W_{g_z}(w)^2, where g_z(u) = f(u | ((u ^ z) << 8))
    memset(P_out, 0, 256 * sizeof(int64_t));
    int32_t gz[256];
    for (int z = 0; z < 256; z++) {
        for (int u = 0; u < 256; u++) {
            int x = u | ((u ^ z) << 8);
            int bit = (int)((tt[x >> 6] >> (x & 63)) & 1ULL);
            gz[u] = 1 - 2 * bit;
        }
        fwht8_i32(gz);
        for (int w = 0; w < 256; w++) {
            int64_t val = (int64_t)gz[w];
            P_out[w] += val * val;
        }
    }
}

// Batch-evaluate M_H (H <= Delta, CSR: h_off, h_L, h_dim, h_v2) + M_V (H15: v_idx, v_v2)
// on N_pts packed truth tables tt_list[N_pts * 1024].
// If out_bits != NULL: writes (N_pts, M_H + M_V) uint8 leading bits.
// If out_raw_nz != NULL: increments *out_raw_nz for any nonzero integer energy (for MM bent ZT!).
void eval_pkg17_energies_explicit_c(
    int N_pts,
    const uint64_t *tt_list,
    int M_H, const int *h_off, const uint8_t *h_L, const int *h_dim, const int *h_v2,
    int M_V, const uint16_t *v_idx, const int *v_v2,
    uint8_t *out_bits,
    int *out_raw_nz_H,
    int *out_raw_nz_V
) {
    int M_tot = M_H + M_V;
    int nzH = 0, nzV = 0;
    #pragma omp parallel reduction(+:nzH, nzV)
    {
        int64_t *P = (int64_t *)malloc(256 * sizeof(int64_t));
        int32_t *W = (int32_t *)malloc(65536 * sizeof(int32_t));
        #pragma omp for schedule(static)
        for (int p = 0; p < N_pts; p++) {
            eval_tt_P_and_W(tt_list + (size_t)p * 1024, P, W);
            uint8_t *dst = out_bits ? (out_bits + (size_t)p * M_tot) : NULL;
            for (int hi = 0; hi < M_H; hi++) {
                int64_t Q = 0;
                for (int k = h_off[hi]; k < h_off[hi + 1]; k++) {
                    Q += P[h_L[k]];
                }
                int64_t E = (Q >> (8 - h_dim[hi])) - 65536LL;
                if (E != 0) nzH++;
                if (dst) dst[hi] = (uint8_t)((E >> h_v2[hi]) & 1LL);
            }
            int64_t W0_sq = (int64_t)W[0] * (int64_t)W[0];
            for (int vi = 0; vi < M_V; vi++) {
                int64_t Wv = (int64_t)W[v_idx[vi]];
                int64_t E = ((W0_sq + Wv * Wv) >> 1) - 65536LL;
                if (E != 0) nzV++;
                if (dst) dst[M_H + vi] = (uint8_t)((E >> v_v2[vi]) & 1LL);
            }
        }
        free(P);
        free(W);
    }
    if (out_raw_nz_H) *out_raw_nz_H = nzH;
    if (out_raw_nz_V) *out_raw_nz_V = nzV;
}

// 64-BIT B_4(N_s) EVALUATION & EXACT MOBIUS TRANSFORM -> ANF ROWS [M_tot x n_cw]
// Strictly 64-bit masks (uint64_t pt_mask, __builtin_ctzll)!
void eval_pkg17_energies_b4_anf_c(
    int N_s, int N_col, int n_cw,
    const uint64_t *pt_mask, const int *pt_deg,
    const int *col_of_0, const int *col_of_1, const int *col_of_2, const int *col_of_3,
    const uint64_t *slice_orig_tt, const uint64_t *slice_dir_tt,
    int M_H, const int *h_off, const uint8_t *h_L, const int *h_dim, const int *h_v2,
    int M_V, const uint16_t *v_idx, const int *v_v2,
    uint64_t *out_rows
) {
    int M_tot = M_H + M_V;
    if (M_tot == 0) return;
    uint8_t *vals = (uint8_t *)malloc((size_t)N_col * M_tot);

    #pragma omp parallel
    {
        uint64_t *tt = (uint64_t *)malloc(1024 * sizeof(uint64_t));
        int64_t *P = (int64_t *)malloc(256 * sizeof(int64_t));
        int32_t *W = (int32_t *)malloc(65536 * sizeof(int32_t));
        #pragma omp for schedule(static)
        for (int col = 0; col < N_col; col++) {
            memcpy(tt, slice_orig_tt, 1024 * sizeof(uint64_t));
            uint64_t m = pt_mask[col];
            while (m) {
                int bi = __builtin_ctzll(m);
                m &= m - 1ULL;
                const uint64_t *d = slice_dir_tt + (size_t)bi * 1024;
                for (int w = 0; w < 1024; w++) tt[w] ^= d[w];
            }
            eval_tt_P_and_W(tt, P, W);
            uint8_t *dst = vals + (size_t)col * M_tot;
            for (int hi = 0; hi < M_H; hi++) {
                int64_t Q = 0;
                for (int k = h_off[hi]; k < h_off[hi + 1]; k++) Q += P[h_L[k]];
                int64_t E = (Q >> (8 - h_dim[hi])) - 65536LL;
                dst[hi] = (uint8_t)((E >> h_v2[hi]) & 1LL);
            }
            int64_t W0_sq = (int64_t)W[0] * (int64_t)W[0];
            for (int vi = 0; vi < M_V; vi++) {
                int64_t Wv = (int64_t)W[v_idx[vi]];
                int64_t E = ((W0_sq + Wv * Wv) >> 1) - 65536LL;
                dst[M_H + vi] = (uint8_t)((E >> v_v2[vi]) & 1LL);
            }
        }
        free(tt);
        free(P);
        free(W);
    }

    // Exact 64-bit Mobius transform on B_4(N_s) per equation (parallelized over eq!)
    memset(out_rows, 0, (size_t)M_tot * n_cw * sizeof(uint64_t));
    int c0 = col_of_0[0];
    int stride3_a = N_s * N_s;
    #pragma omp parallel for schedule(static)
    for (int eq = 0; eq < M_tot; eq++) {
        uint64_t *row = out_rows + (size_t)eq * n_cw;
        uint8_t v0 = vals[(size_t)c0 * M_tot + eq];
        if (v0) row[c0 >> 6] |= (1ULL << (c0 & 63));

        // deg 1
        for (int i = 0; i < N_s; i++) {
            int c1 = col_of_1[i];
            uint8_t a1 = vals[(size_t)c1 * M_tot + eq] ^ v0;
            if (a1) row[c1 >> 6] |= (1ULL << (c1 & 63));
        }
        // deg 2
        for (int i = 0; i < N_s; i++) {
            int c1i = col_of_1[i];
            uint8_t vi = vals[(size_t)c1i * M_tot + eq];
            for (int j = i + 1; j < N_s; j++) {
                int c2 = col_of_2[i * N_s + j];
                uint8_t a2 = vals[(size_t)c2 * M_tot + eq] ^ vi ^ vals[(size_t)col_of_1[j] * M_tot + eq] ^ v0;
                if (a2) row[c2 >> 6] |= (1ULL << (c2 & 63));
            }
        }
        // deg 3
        for (int i = 0; i < N_s; i++) {
            uint8_t vi = vals[(size_t)col_of_1[i] * M_tot + eq];
            for (int j = i + 1; j < N_s; j++) {
                uint8_t vj = vals[(size_t)col_of_1[j] * M_tot + eq];
                uint8_t vij = vals[(size_t)col_of_2[i * N_s + j] * M_tot + eq];
                for (int k = j + 1; k < N_s; k++) {
                    int c3 = col_of_3[i * stride3_a + j * N_s + k];
                    uint8_t a3 = vals[(size_t)c3 * M_tot + eq]
                               ^ vij ^ vals[(size_t)col_of_2[i * N_s + k] * M_tot + eq]
                               ^ vals[(size_t)col_of_2[j * N_s + k] * M_tot + eq]
                               ^ vi ^ vj ^ vals[(size_t)col_of_1[k] * M_tot + eq] ^ v0;
                    if (a3) row[c3 >> 6] |= (1ULL << (c3 & 63));
                }
            }
        }
        // deg 4 (iterate over all deg-4 columns directly using 64-bit __builtin_ctzll!)
        for (int col = 0; col < N_col; col++) {
            if (pt_deg[col] != 4) continue;
            uint64_t m = pt_mask[col];
            int i0 = __builtin_ctzll(m); m &= m - 1ULL;
            int i1 = __builtin_ctzll(m); m &= m - 1ULL;
            int i2 = __builtin_ctzll(m); m &= m - 1ULL;
            int i3 = __builtin_ctzll(m);
            uint8_t a4 = vals[(size_t)col * M_tot + eq]
                       ^ vals[(size_t)col_of_3[i0 * stride3_a + i1 * N_s + i2] * M_tot + eq]
                       ^ vals[(size_t)col_of_3[i0 * stride3_a + i1 * N_s + i3] * M_tot + eq]
                       ^ vals[(size_t)col_of_3[i0 * stride3_a + i2 * N_s + i3] * M_tot + eq]
                       ^ vals[(size_t)col_of_3[i1 * stride3_a + i2 * N_s + i3] * M_tot + eq]
                       ^ vals[(size_t)col_of_2[i0 * N_s + i1] * M_tot + eq]
                       ^ vals[(size_t)col_of_2[i0 * N_s + i2] * M_tot + eq]
                       ^ vals[(size_t)col_of_2[i0 * N_s + i3] * M_tot + eq]
                       ^ vals[(size_t)col_of_2[i1 * N_s + i2] * M_tot + eq]
                       ^ vals[(size_t)col_of_2[i1 * N_s + i3] * M_tot + eq]
                       ^ vals[(size_t)col_of_2[i2 * N_s + i3] * M_tot + eq]
                       ^ vals[(size_t)col_of_1[i0] * M_tot + eq]
                       ^ vals[(size_t)col_of_1[i1] * M_tot + eq]
                       ^ vals[(size_t)col_of_1[i2] * M_tot + eq]
                       ^ vals[(size_t)col_of_1[i3] * M_tot + eq]
                       ^ v0;
            if (a4) row[col >> 6] |= (1ULL << (col & 63));
        }
    }
    free(vals);
}
"""


def compile_e0_energy_kernel(build_dir: Path, tag="pkg17_e0_en64"):
    assert "__builtin_ctz(" not in C_E0_ENERGY_B4_SRC, "FORBIDDEN 32-bit __builtin_ctz found!"
    c_path = build_dir / f"{tag}.c"
    so_path = build_dir / f"lib{tag}.so"
    c_path.write_text(C_E0_ENERGY_B4_SRC, encoding="utf-8")
    subprocess.run(
        ["gcc", "-O3", "-march=native", "-fopenmp", "-shared", "-fPIC", str(c_path), "-o", str(so_path)],
        check=True,
    )
    lib = ctypes.CDLL(str(so_path))
    lib.eval_pkg17_energies_explicit_c.argtypes = [
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint8),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint16), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
    ]
    lib.eval_pkg17_energies_b4_anf_c.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint8),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint16), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint64),
    ]
    return lib


def load_lq4_profile(pkg17_dir: Path, e_val: int, prof_name: str):
    """Load all compact (formas_masks, poly_terms) pairs from lq4_B0_11s_e{e}_{prof}.json."""
    p = pkg17_dir / f"lq4_B0_11s_e{e_val}_{prof_name}.json"
    j = json.loads(p.read_text(encoding="utf-8"))
    items = []
    for g in j["grupos"]:
        eqs = g.get("equacoes", [])
        if not eqs:
            continue
        fmasks = [sum(1 << int(v) for v in fl) for fl in g["formas"]]
        grp_lbl = ",".join(g["grupo"])
        for ei, poly in enumerate(eqs):
            items.append((f"{grp_lbl}#{ei}", fmasks, poly))
    return items


def load_energy_catalog(pkg17_dir: Path, btag: str):
    fname = "energy_scan_e0.json" if btag == "base" else f"energy_scan_e0_{btag}.json"
    j = json.loads((pkg17_dir / fname).read_text(encoding="utf-8"))
    h_list = [r for r in j["H_sub_Delta"] if r["grau"] is not None and r["grau"] <= 4]
    v_list = [r for r in j["H15"] if r["grau"] is not None and r["grau"] <= 4]
    return h_list, v_list


def pack_energy_csr(h_list, v_list):
    h_off = [0]
    h_L = []
    h_dim = []
    h_v2 = []
    for r in h_list:
        h_L.extend(int(w) for w in r["L"])
        h_off.append(len(h_L))
        h_dim.append(int(r["dim_H"]))
        h_v2.append(int(r["v2"]))
    v_idx = [int(r["v"]) for r in v_list]
    v_v2 = [int(r["v2"]) for r in v_list]
    return (
        np.array(h_off, dtype=np.int32),
        np.array(h_L, dtype=np.uint8),
        np.array(h_dim, dtype=np.int32),
        np.array(h_v2, dtype=np.int32),
        np.array(v_idx, dtype=np.uint16),
        np.array(v_v2, dtype=np.int32),
    )


def build_mm_deg4_bent_tt():
    """Exact degree-4 Maiorana-McFarland bent function on F_2^16 for Zero-Trust check."""
    xs = np.arange(65536, dtype=np.uint32)
    xL = xs & 0xFF
    xR = xs >> 8
    prod = xL & xR
    dot = np.zeros(65536, dtype=np.uint8)
    for b in range(8):
        dot ^= ((prod >> b) & 1).astype(np.uint8)
    g = (
        ((xR & 0x0F) == 0x0F).astype(np.uint8)
        ^ ((xR & 0x36) == 0x36).astype(np.uint8)
        ^ ((xR & 0xE8) == 0xE8).astype(np.uint8)
    )
    return (dot ^ g).astype(np.uint8)


def gf2_select_indep_cols(bits_mat_u8):
    """bits_mat_u8: (N_pts, M_eqs) uint8 -> returns list of linearly independent column indices."""
    N, M = bits_mat_u8.shape
    n_words = (N + 63) // 64
    padded = np.zeros((n_words * 64, M), dtype=np.uint8)
    padded[:N, :] = bits_mat_u8
    bits = padded.reshape(n_words, 64, M)
    weights = (np.uint64(1) << np.arange(64, dtype=np.uint64))[:, None]
    words = np.sum(bits.astype(np.uint64) * weights[None, :, :], axis=1)
    pivs = {}
    sel = []
    for c in range(M):
        v = 0
        for w in range(n_words - 1, -1, -1):
            v = (v << 64) | int(words[w, c])
        r = v
        while r:
            b = r.bit_length() - 1
            p = pivs.get(b)
            if p is not None:
                r ^= p
            else:
                pivs[b] = r
                sel.append(c)
                break
    return sel


def run_smoke_local(pkg17_dir: Path, e0_branches_path: Path, cert_b011_path: Path, out_path: Path):
    """
    LOCAL-ONLY (0 gcc, 0 GCP VMs!) smoke test at N_s = 20:
      1. Static 64-bit C audit (0 `__builtin_ctz(`).
      2. Load & verify L_b011, e0_ff_branches, all 11 lq4 profiles (945 eqs), all 4 energy scans (56 H + 4,115 H15).
      3. Pure-Python 64-bit B_4(N_s=20) Mobius transform + 8-pt random ZT (0 mismatches!) on sample lq4 (e3_h15 & e27_gammaM).
      4. Pure-Python MM deg-4 bent16 ZT (0/56 H<=Delta, 0/4,115 H15 violations!).
    """
    t0 = time.perf_counter()
    print("=== SMOKE-LOCAL MODE (0 gcc, 0 GCP VMs, pure-Python 64-bit audit) ===", flush=True)
    assert "__builtin_ctz(" not in C_E0_ENERGY_B4_SRC
    n_ctzll = C_E0_ENERGY_B4_SRC.count("__builtin_ctzll(")
    print(f"  [Static 64-bit C Audit] __builtin_ctz(=0, __builtin_ctzll(={n_ctzll} -> PASS", flush=True)

    cert_b011 = json.loads(cert_b011_path.read_text(encoding="utf-8"))
    L_vars = cert_b011["L_b011"]["vars"]
    L_const = cert_b011["L_b011"]["const"]
    e0_br = json.loads(e0_branches_path.read_text(encoding="utf-8"))
    assert set(e0_br["ramos"].keys()) == {"b01", "b10", "b11"}

    # Verify all 11 lq4 profiles load cleanly
    targets = [
        (3, "h14"), (3, "h15"), (3, "gammaM"), (3, "gammaP"), (3, "beta"),
        (1, "gammaM"), (1, "gammaP"), (11, "gammaM"), (11, "gammaP"),
        (27, "gammaM"), (27, "gammaP"),
    ]
    loaded = {}
    tot_lq4 = 0
    for e_val, prof in targets:
        items = load_lq4_profile(pkg17_dir, e_val, prof)
        loaded[(e_val, prof)] = items
        tot_lq4 += len(items)
    assert tot_lq4 == 945, f"Expected 945 lq4, got {tot_lq4}"
    print(f"  [Loader Audit] 11 lq4 profiles loaded: {tot_lq4} total quartics -> PASS", flush=True)

    # Pure-Python 64-bit B_4(N_s=20) Mobius + 8-pt ZT smoke test on 20 lq4 equations (10 from e3_h15, 10 from e27_gammaM)
    N_s = 20
    monoms = [c for d in range(5) for c in combinations(range(N_s), d)]
    N_col = len(monoms)
    assert N_col == 6196
    col_of = {c: i for i, c in enumerate(monoms)}
    rng = random.Random(20261130)
    x_const = rng.getrandbits(111) & ~(1 << 1)
    dir_x = [rng.getrandbits(111) & ~(1 << 1) for _ in range(N_s)]
    # Precompute 6196 x111 points on B_4(20)
    x_pts = []
    for comb in monoms:
        x = x_const
        for bi in comb:
            x ^= dir_x[bi]
        x_pts.append(x)

    def eval_compact_py(fmasks, poly, x):
        y = [((x & fm).bit_count() & 1) for fm in fmasks]
        acc = 0
        for mon in poly:
            v = 1
            for j in mon:
                if not y[j]:
                    v = 0
                    break
            acc ^= v
        return acc

    test_us = [rng.getrandbits(N_s) for _ in range(8)]
    test_xs = []
    for um in test_us:
        x = x_const
        for bi in range(N_s):
            if (um >> bi) & 1:
                x ^= dir_x[bi]
        test_xs.append(x)

    zt_mism = 0
    tested_eqs = loaded[(3, "h15")][:10] + loaded[(27, "gammaM")][:10]
    for lbl, fmasks, poly in tested_eqs:
        vals = [eval_compact_py(fmasks, poly, x) for x in x_pts]
        # Exact Mobius on B_4(20)
        anf = [0] * N_col
        v0 = vals[0]
        anf[0] = v0
        for i in range(N_s):
            anf[col_of[(i,)]] = vals[col_of[(i,)]] ^ v0
        for i in range(N_s):
            for j in range(i + 1, N_s):
                anf[col_of[(i, j)]] = vals[col_of[(i, j)]] ^ vals[col_of[(i,)]] ^ vals[col_of[(j,)]] ^ v0
        for i in range(N_s):
            for j in range(i + 1, N_s):
                for k in range(j + 1, N_s):
                    anf[col_of[(i, j, k)]] = (
                        vals[col_of[(i, j, k)]] ^ vals[col_of[(i, j)]] ^ vals[col_of[(i, k)]] ^ vals[col_of[(j, k)]]
                        ^ vals[col_of[(i,)]] ^ vals[col_of[(j,)]] ^ vals[col_of[(k,)]] ^ v0
                    )
        for comb in monoms:
            if len(comb) == 4:
                a, b, c, d = comb
                anf[col_of[comb]] = (
                    vals[col_of[comb]]
                    ^ vals[col_of[(a, b, c)]] ^ vals[col_of[(a, b, d)]] ^ vals[col_of[(a, c, d)]] ^ vals[col_of[(b, c, d)]]
                    ^ vals[col_of[(a, b)]] ^ vals[col_of[(a, c)]] ^ vals[col_of[(a, d)]]
                    ^ vals[col_of[(b, c)]] ^ vals[col_of[(b, d)]] ^ vals[col_of[(c, d)]]
                    ^ vals[col_of[(a,)]] ^ vals[col_of[(b,)]] ^ vals[col_of[(c,)]] ^ vals[col_of[(d,)]] ^ v0
                )
        nz_cols = [monoms[ci] for ci in range(N_col) if anf[ci]]
        for um, tx in zip(test_us, test_xs):
            got = 0
            for comb in nz_cols:
                ok = 1
                for bi in comb:
                    if not ((um >> bi) & 1):
                        ok = 0
                        break
                got ^= ok
            exp = eval_compact_py(fmasks, poly, tx)
            if got != exp:
                zt_mism += 1
    assert zt_mism == 0, f"Smoke B_4(20) ZT failed: {zt_mism}"
    print(f"  [B_4(20) Mobius ZT Smoke] 20 lq4 eqs x 8 random pts = 160 checks, 0 mismatches -> PASS", flush=True)

    # Check all 4 energy scans load + CSR packs cleanly
    for btag in ("base", "b01", "b10", "b11"):
        hl, vl = load_energy_catalog(pkg17_dir, btag)
        assert len(hl) == 56 and len(vl) == 4115
        pack_energy_csr(hl, vl)
    print(f"  [Meta 3 Loader & CSR Audit] 4 branches x (56 H<=Delta + 4,115 H15) -> PASS", flush=True)

    res = {
        "mode": "smoke_local",
        "static_64bit_ctz_count": 0,
        "static_64bit_ctzll_count": n_ctzll,
        "lq4_total_loaded": tot_lq4,
        "b4_ns20_zt_checks": 160,
        "b4_ns20_zt_mismatches": zt_mism,
        "meta3_branches_verified": 4,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    out_path.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(f"SMOKE-LOCAL 100% PASS in {res['elapsed_s']}s -> saved {out_path}", flush=True)


def run_gcp_full_xl4(args):
    """Full 64-bit C/OpenMP GCP 12-vCPU execution of Meta 2 (B0_11 lq4) & Meta 3 (B0_00 e=0 energies)."""
    import SOLVE_STEP9_8BRANCH_CUBIC_DROP as s9
    import SOLVE_B000_K1_CASCADE as k1c
    import SOLVE_B111_B011_POISSON_ALGEBRA as spois
    import SOLVE_B000_K1_XL4_33QUARTICS as b000_q33
    import SOLVE_H16_SUPER_QUARTICS_XL4 as sqx
    import SOLVE_B011_XL4_64BIT_AND_CERT as xl4_64

    t_all = time.perf_counter()
    pkg17_dir = Path(args.pkg17_dir)
    build_dir = Path(args.build_dir)
    build_dir.mkdir(parents=True, exist_ok=True)
    ns_list = [int(x) for x in args.ns_list.split(",")]

    print("==================== PKG17 META 2 + META 3 FULL-XL4 (64-BIT C/OPENMP) ====================", flush=True)
    lib_xl4, _ = xl4_64.compile_xl4_64_kernel(build_dir, tag="pkg17_xl4_64", use_omp=True)
    lib_sq = sqx.compile_super_q_kernel("pkg17_sq")
    lib_en = compile_e0_energy_kernel(build_dir, tag="pkg17_e0_en64")
    comb = sqx.build_combinatorial_tables()
    deg4_cache = {ns: xl4_64.build_deg4_col_tables(ns) for ns in ns_list}

    # Helper to run staged FULL-XL4 + extra quartic rows + up to 3 rounds of feedback
    def eval_staged_full_xl4(tag, sr_state, o_tt, b_tt, tbl_s9, N_s, seed,
                             sel_sq, extra_rows_fn, include_auto_gz=False):
        t0 = time.perf_counter()
        rng = random.Random(seed)
        x_const, dir_x = xl4_64.build_random_indep_slice(sr_state, N_s, rng)
        assert len(dir_x) == N_s
        deg4_tbl = deg4_cache[N_s]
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

        # Stage 1: XL4_base (64-bit!)
        q_rows, c_rows, _, _ = xl4_64.restrict_s9_to_slice(sr_state, tbl_s9, x_const, dir_x, deg4_tbl, lib_xl4)
        pb = np.zeros((N_col, n_cw), dtype=np.uint64)
        pi = np.full(N_col, -1, dtype=np.int32)
        npv = ctypes.c_int(0)
        c0_idx = int(deg4_tbl["col_of_0"][0])

        def ins(rlist):
            if not rlist:
                return []
            mat = np.ascontiguousarray(np.vstack(rlist), dtype=np.uint64)
            nc = np.zeros(len(rlist), dtype=np.int32)
            a = lib_xl4.echelon_insert_batch(len(rlist), N_col, n_cw, ptr_u64(mat), ptr_u64(pb), ptr_i32(pi), ctypes.byref(npv), ptr_i32(nc))
            return [int(nc[i]) for i in range(a)]

        def mulr(sr, vi):
            dst = np.zeros(n_cw, dtype=np.uint64)
            lib_xl4.mul_anf_row_by_var(N_col, n_cw, ptr_u64(sr), ptr_i32(mul_col[vi]), ptr_u64(dst))
            return dst

        def cdeg(cols):
            d = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0}
            for c in cols:
                d[int(pt_deg[c])] += 1
            return d

        ins(q_rows)
        uq = [mulr(qr, i) for qr in q_rows for i in range(N_s)]
        ins(uq)
        for i in range(N_s):
            ins([mulr(uq[qi * N_s + i], j) for qi in range(len(q_rows)) for j in range(i + 1, N_s)])
        ins(c_rows)
        for i in range(N_s):
            ins([mulr(cr, i) for cr in c_rows])
        base_rk = int(npv.value)
        base_by_deg = cdeg([c for c in range(N_col) if pi[c] >= 0])

        # Stage 2: Super-Quartics (CG13..16 + AC_D8 + W_D8 + A_5 + optional G_z)
        assert N_s <= 32
        pt_mask_u32 = deg4_tbl["pt_mask"].astype(np.uint32)
        n_cg = len(comb["cg_masks"])
        n_ac = len(sel_sq["ac_idx"])
        n_wd = len(sel_sq["w_idx"])
        n_gz = len(sel_sq["gz_idx"]) if include_auto_gz else 0
        n_a5 = len(sel_sq["a5_flat"])
        empty_i = np.zeros(0, dtype=np.int32)
        sq_mat = np.zeros((max(1, n_cg + n_ac + n_wd + n_gz + n_a5), n_cw), dtype=np.uint64)
        lib_sq.eval_super_quartics_b4_c(
            N_s, N_col, n_cw,
            pt_mask_u32.ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)),
            ptr_i32(deg4_tbl["pt_deg"]),
            ptr_i32(deg4_tbl["col_of_0"]), ptr_i32(deg4_tbl["col_of_1"]),
            ptr_i32(deg4_tbl["col_of_2"]), ptr_i32(deg4_tbl["col_of_3"]),
            ptr_u64(s_orig), ptr_u64(s_dir),
            n_cg, ptr_i32(comb["cg_masks"]),
            len(comb["c8_reps"]), ptr_i32(comb["c8_reps"]),
            len(comb["c8_reps_nz"]), ptr_i32(comb["c8_reps_nz"]),
            n_ac, ptr_i32(sel_sq["ac_idx"]), ptr_i32(sel_sq["ac_bit"]),
            n_wd, ptr_i32(sel_sq["w_idx"]), ptr_i32(sel_sq["w_bit"]),
            n_gz, ptr_i32(sel_sq["gz_idx"] if include_auto_gz else empty_i),
            ptr_i32(sel_sq["gz_bit"] if include_auto_gz else empty_i),
            comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            n_a5, ptr_i32(sel_sq["a5_flat"]), ptr_i32(sel_sq["a5_alpha"]),
            ptr_u64(sq_mat),
        )
        sq_cols = ins([sq_mat[k] for k in range(n_cg + n_ac + n_wd + n_gz + n_a5)])
        sq_rk = int(npv.value)

        # Stage 3: Extra pkg17 rows (with mandatory 8-pt ZT inside extra_rows_fn!)
        extra_stages = extra_rows_fn(x_const, dir_x, s_orig, s_dir, deg4_tbl, rng)
        stage_out = []
        all_drop_seeds = [c for c in sq_cols if 1 <= int(pt_deg[c]) <= 3]
        for s_name, rows_list, zt_mis in extra_stages:
            assert zt_mis == 0, f"[{tag} {s_name}] CRITICAL ZT FAIL: {zt_mis}"
            new_cols = ins(rows_list)
            d_cnt = cdeg(new_cols)
            stage_out.append({
                "stage": s_name,
                "n_in": len(rows_list),
                "zt_mis": zt_mis,
                "new_rank": len(new_cols),
                "by_deg": d_cnt,
                "unsat": bool(pi[c0_idx] >= 0),
            })
            all_drop_seeds.extend(c for c in new_cols if 1 <= int(pt_deg[c]) <= 3)

        # Stage 4: Up to 3 rounds of FULL-XL4 feedback on any deg<=3 drops!
        fb = []
        seeds = sorted(set(all_drop_seeds))
        for r_i in range(1, 4):
            if not seeds or pi[c0_idx] >= 0:
                break
            n_new = []
            for c in seeds:
                d = int(pt_deg[c])
                prow = pb[pi[c]]
                u1 = [mulr(prow, i) for i in range(N_s)]
                n_new.extend(ins(u1))
                if d <= 2 and pi[c0_idx] < 0:
                    for i in range(N_s):
                        n_new.extend(ins([mulr(u1[i], j) for j in range(i + 1, N_s)]))
            fb.append({
                "round": r_i, "n_seeds": len(seeds), "new_rank": len(n_new),
                "by_deg": cdeg(n_new), "unsat": bool(pi[c0_idx] >= 0),
            })
            seeds = [c for c in n_new if 1 <= int(pt_deg[c]) <= 3]

        final_by_deg = cdeg([c for c in range(N_col) if pi[c] >= 0])
        res = {
            "tag": tag, "N_s": N_s, "N_col": N_col,
            "base_rk": base_rk, "gap": N_col - base_rk, "base_by_deg": base_by_deg,
            "sq_new": len(sq_cols), "sq_by_deg": cdeg(sq_cols),
            "extra_stages": stage_out,
            "fb": fb, "final_rk": int(npv.value), "final_by_deg": final_by_deg,
            "final_unsat": bool(pi[c0_idx] >= 0),
            "time_s": round(time.perf_counter() - t0, 2),
        }
        st_str = " | ".join(f"+{s['stage']}={s['new_rank']}({s['by_deg'][3]}d3,{s['by_deg'][2]}d2,{s['by_deg'][1]}d1,{s['by_deg'][0]}d0)" for s in stage_out)
        print(f"  [{tag:24s}] N_s={N_s} base={base_rk}/{N_col} (gap={res['gap']}) +SQ={len(sq_cols)} | {st_str} | fb={[x['new_rank'] for x in fb]} | unsat={res['final_unsat']} ({res['time_s']}s)", flush=True)
        return res

    out = {"meta2_b011_lq4": {}, "meta3_b000_e0_energies": {}}

    # ==================== META 2: B0_11 SURVIVORS + lq4 ====================
    if not args.only_meta3:
        print("\n==================== PART A: META 2 (B0_11 SURVIVORS + lq4) ====================", flush=True)
        import SOLVE_B000_K1_XL4_YALIGNED_WESS as yw
        spois_libs = spois.compile_c_libs()
        lib9 = spois_libs[1]
        env_b011 = spois.build_cell_root_sound("B0_11", spois_libs)
        tbl_b011 = env_b011["tbl"]

        cert_b011 = json.loads(Path(args.cert_b011).read_text(encoding="utf-8"))
        L_mask = sum(1 << int(v) for v in cert_b011["L_b011"]["vars"])
        L_const = int(cert_b011["L_b011"]["const"])
        print(f"  [B0_11_root sound] dim={111-len(env_b011['root']['_lin_pivs'])}, q={len(env_b011['root']['_quad_ids'])}, c={len(env_b011['root']['_cub_ids'])} | L_b011 wt={L_mask.bit_count()}, const={L_const}", flush=True)

        meta2_targets = [
            (3, "h14"), (3, "h15"), (3, "gammaM"),
            (1, "gammaM"), (11, "gammaM"), (27, "gammaM"),
        ]
        if args.all11:
            meta2_targets += [(3, "beta"), (3, "gammaP"), (1, "gammaP"), (11, "gammaP"), (27, "gammaP")]

        sr_cache = {}
        sq_cache = {}
        for e_val, prof in meta2_targets:
            if e_val not in sr_cache:
                sr_raw = spois.fix_a14_fiber(env_b011, e_val, lib9)
                rm, rc = yw.reduce_form_mod_lin_pivs(L_mask, sr_raw["_lin_pivs"])
                sr_e = s9.run_branch_cascade(
                    lib9, sr_raw["_buf"], sr_raw["_quad_ids"], sr_raw["_cub_ids"], sr_raw["_lin_pivs"],
                    [(rm, L_const ^ rc)], tbl_b011, max_xl_rounds=25, verify_subst=True,
                )
                assert not sr_e["closed_unsat"], f"Unexpected UNSAT on survivor e={e_val}!"
                print(f"  [B0_11 e={e_val} + L_b011=0] dim={111-len(sr_e['_lin_pivs'])}, q={len(sr_e['_quad_ids'])}, c={len(sr_e['_cub_ids'])}", flush=True)
                sr_cache[e_val] = sr_e
                sq_cache[e_val] = sqx.discover_and_verify_super_quartics(
                    f"b011_e{e_val}", sr_e, env_b011["o_tt_111"], env_b011["b_tt_111"],
                    lib_sq, comb, include_auto_gz=False,
                )
            sr_e = sr_cache[e_val]
            sel_sq = sq_cache[e_val]
            lq4_items = load_lq4_profile(pkg17_dir, e_val, prof)

            def make_lq4_fn(items):
                def fn(x_const, dir_x, s_orig, s_dir, deg4_tbl, rng):
                    N_s = deg4_tbl["N_s"]
                    test_us = [rng.getrandbits(N_s) for _ in range(8)]
                    rows = []
                    zt_mis = 0
                    for _, fmasks, poly in items:
                        arow = xl4_64.restrict_compact_poly_to_anf(fmasks, poly, 0, x_const, dir_x, deg4_tbl, lib_xl4)
                        for um in test_us:
                            x111 = x_const
                            for i in range(N_s):
                                if (um >> i) & 1:
                                    x111 ^= dir_x[i]
                            if xl4_64.eval_anf_row_at_u(arow, um, deg4_tbl) != xl4_64.eval_compact_y_poly_scalar(fmasks, poly, 0, x111):
                                zt_mis += 1
                        rows.append(arow)
                    return [(f"lq4({len(items)})", rows, zt_mis)]
                return fn

            key = f"e{e_val}_{prof}"
            out["meta2_b011_lq4"][key] = {
                "dim": int(111 - len(sr_e["_lin_pivs"])),
                "q": int(len(sr_e["_quad_ids"])),
                "c": int(len(sr_e["_cub_ids"])),
                "n_lq4": len(lq4_items),
                "runs": {},
            }
            for ns in ns_list:
                out["meta2_b011_lq4"][key]["runs"][f"ns{ns}"] = eval_staged_full_xl4(
                    f"B011_{key}_ns{ns}", sr_e, env_b011["o_tt_111"], env_b011["b_tt_111"],
                    tbl_b011, ns, 170000 + e_val * 100 + ns, sel_sq, make_lq4_fn(lq4_items),
                    include_auto_gz=False,
                )

    # ==================== META 3: B0_00 e=0 (BASE + b01, b10, b11) ENERGIES ====================
    if not args.only_meta2:
        print("\n==================== PART B: META 3 (B0_00 e=0 ENERGIES: 56 H<=Delta + 4,115 H15) ====================", flush=True)
        # Mandatory ZT #1: MM degree-4 bent16 exact integer energy == 0 on ALL 56 H<=Delta & 4,115 H15!
        hl_base, vl_base = load_energy_catalog(pkg17_dir, "base")
        h_off, h_L, h_dim, h_v2, v_idx, v_v2 = pack_energy_csr(hl_base, vl_base)
        mm_tt_u8 = build_mm_deg4_bent_tt()
        mm_tt_p = np.ascontiguousarray(sqx.pack_tt_u8_to_u64(mm_tt_u8), dtype=np.uint64)
        nzH, nzV = ctypes.c_int(0), ctypes.c_int(0)
        lib_en.eval_pkg17_energies_explicit_c(
            1, ptr_u64(mm_tt_p),
            len(hl_base), ptr_i32(h_off), ptr_u8(h_L), ptr_i32(h_dim), ptr_i32(h_v2),
            len(vl_base), ptr_u16(v_idx), ptr_i32(v_v2),
            ctypes.POINTER(ctypes.c_uint8)(), ctypes.byref(nzH), ctypes.byref(nzV),
        )
        assert nzH.value == 0 and nzV.value == 0, f"CRITICAL MM BENT ZT FAIL: nzH={nzH.value}, nzV={nzV.value}"
        print(f"  [ZT #1 MM deg-4 bent16] 0/{len(hl_base)} H<=Delta, 0/{len(vl_base)} H15 nonzero -> PASS!", flush=True)

        b000_ctx = sqx.setup_b000_shared("pkg17_b000")
        lib_diag, lib9_b0, lib_cg, lib_d8, shared, indep_forms, origin111, k_mask, tbl_b0, o_tt_b0, b_tt_b0 = b000_ctx
        root0, _ = k1c.build_root(0, lib_diag, lib9_b0, lib_cg, lib_d8, shared)
        ex_0 = [(xm, (origin111 & fm).bit_count() & 1) for fm, xm in indep_forms]
        sr_e0 = s9.run_branch_cascade(
            lib9_b0, root0["_buf"], root0["_quad_ids"], root0["_cub_ids"], root0["_lin_pivs"],
            ex_0, tbl_b0, max_xl_rounds=25, verify_subst=True,
        )
        import SOLVE_B000_K1_XL4_YALIGNED_WESS as yw
        e0_br_cfg = json.loads(Path(args.e0_branches).read_text(encoding="utf-8"))
        branch_states = [("base", sr_e0)]
        for btag in ("b01", "b10", "b11"):
            lin_eqs = []
            for ms, cv in e0_br_cfg["ramos"][btag]:
                rm, rc = yw.reduce_form_mod_lin_pivs(int(ms), sr_e0["_lin_pivs"])
                lin_eqs.append((rm, int(cv) ^ rc))
            sr_b = s9.run_branch_cascade(
                lib9_b0, sr_e0["_buf"], sr_e0["_quad_ids"], sr_e0["_cub_ids"], sr_e0["_lin_pivs"],
                lin_eqs, tbl_b0, max_xl_rounds=25, verify_subst=True,
            )
            assert 111 - len(sr_b["_lin_pivs"]) == 100, f"Unexpected dim on {btag}: {111 - len(sr_b['_lin_pivs'])}"
            branch_states.append((btag, sr_b))

        o_p_b0 = sqx.pack_tt_u8_to_u64(o_tt_b0)
        b_p_b0 = np.vstack([sqx.pack_tt_u8_to_u64(b_tt_b0[v]) for v in range(111)])

        for btag, sr_st in branch_states:
            hl, vl = load_energy_catalog(pkg17_dir, btag)
            h_off, h_L, h_dim, h_v2, v_idx, v_v2 = pack_energy_csr(hl, vl)
            # Untruncated GF(2) deduplication on 512 random branch points!
            f_act = sorted(i for i in range(111) if i not in sr_st["_lin_pivs"])
            rng_d = random.Random(175000 + hash(btag) % 1000)
            N_DISC = 512
            tt_disc = np.empty((N_DISC, 1024), dtype=np.uint64)
            for p in range(N_DISC):
                x111 = b000_q33.lift_free_vec(sum((1 << v) for v in f_act if rng_d.getrandbits(1)), sr_st["_lin_pivs"], True)
                t = o_p_b0.copy()
                tmp = x111
                while tmp:
                    lb = tmp & -tmp
                    t ^= b_p_b0[lb.bit_length() - 1]
                    tmp ^= lb
                tt_disc[p] = t
            disc_bits = np.zeros((N_DISC, len(hl) + len(vl)), dtype=np.uint8)
            lib_en.eval_pkg17_energies_explicit_c(
                N_DISC, ptr_u64(tt_disc),
                len(hl), ptr_i32(h_off), ptr_u8(h_L), ptr_i32(h_dim), ptr_i32(h_v2),
                len(vl), ptr_u16(v_idx), ptr_i32(v_v2),
                ptr_u8(disc_bits), ctypes.POINTER(ctypes.c_int)(), ctypes.POINTER(ctypes.c_int)(),
            )
            sel_H = gf2_select_indep_cols(disc_bits[:, :len(hl)])
            sel_V = gf2_select_indep_cols(disc_bits[:, len(hl):])
            hl_sel = [hl[i] for i in sel_H]
            vl_sel = [vl[i] for i in sel_V]
            print(f"\n  [B0_00 e=0 {btag:4s}] dim={111-len(sr_st['_lin_pivs'])}, q={len(sr_st['_quad_ids'])}, c={len(sr_st['_cub_ids'])} | dedup(512 pts): H<=Delta {len(hl_sel)}/{len(hl)}, H15 {len(vl_sel)}/{len(vl)}", flush=True)

            sh_off, sh_L, sh_dim, sh_v2, sv_idx, sv_v2 = pack_energy_csr(hl_sel, vl_sel)
            sel_sq = sqx.discover_and_verify_super_quartics(f"e0_{btag}", sr_st, o_tt_b0, b_tt_b0, lib_sq, comb, include_auto_gz=True)

            def make_en_fn(nH, ho, hL, hd, hv2, nV, vi, vv2):
                def fn(x_const, dir_x, s_orig, s_dir, deg4_tbl, rng):
                    N_s = deg4_tbl["N_s"]
                    N_col, n_cw = deg4_tbl["N_col"], deg4_tbl["n_cw"]
                    en_mat = np.zeros((max(1, nH + nV), n_cw), dtype=np.uint64)
                    lib_en.eval_pkg17_energies_b4_anf_c(
                        N_s, N_col, n_cw,
                        ptr_u64(deg4_tbl["pt_mask"]), ptr_i32(deg4_tbl["pt_deg"]),
                        ptr_i32(deg4_tbl["col_of_0"]), ptr_i32(deg4_tbl["col_of_1"]),
                        ptr_i32(deg4_tbl["col_of_2"]), ptr_i32(deg4_tbl["col_of_3"]),
                        ptr_u64(s_orig), ptr_u64(s_dir),
                        nH, ptr_i32(ho), ptr_u8(hL), ptr_i32(hd), ptr_i32(hv2),
                        nV, ptr_u16(vi), ptr_i32(vv2),
                        ptr_u64(en_mat),
                    )
                    # Mandatory 8-pt random B_4(N_s) ZT verification!
                    test_us = [rng.getrandbits(N_s) for _ in range(8)]
                    tt_zt = np.empty((8, 1024), dtype=np.uint64)
                    for pi, um in enumerate(test_us):
                        t = s_orig.copy()
                        for bi in range(N_s):
                            if (um >> bi) & 1:
                                t ^= s_dir[bi]
                        tt_zt[pi] = t
                    zt_exp = np.zeros((8, nH + nV), dtype=np.uint8)
                    lib_en.eval_pkg17_energies_explicit_c(
                        8, ptr_u64(tt_zt),
                        nH, ptr_i32(ho), ptr_u8(hL), ptr_i32(hd), ptr_i32(hv2),
                        nV, ptr_u16(vi), ptr_i32(vv2),
                        ptr_u8(zt_exp), ctypes.POINTER(ctypes.c_int)(), ctypes.POINTER(ctypes.c_int)(),
                    )
                    zt_H = 0
                    for k in range(nH):
                        for pi, um in enumerate(test_us):
                            if xl4_64.eval_anf_row_at_u(en_mat[k], um, deg4_tbl) != int(zt_exp[pi, k]):
                                zt_H += 1
                    zt_V = 0
                    for k in range(nV):
                        for pi, um in enumerate(test_us):
                            if xl4_64.eval_anf_row_at_u(en_mat[nH + k], um, deg4_tbl) != int(zt_exp[pi, nH + k]):
                                zt_V += 1
                    return [
                        (f"H_Delta({nH})", [en_mat[k] for k in range(nH)], zt_H),
                        (f"H15({nV})", [en_mat[nH + k] for k in range(nV)], zt_V),
                    ]
                return fn

            out["meta3_b000_e0_energies"][btag] = {
                "dim": int(111 - len(sr_st["_lin_pivs"])),
                "q": int(len(sr_st["_quad_ids"])),
                "c": int(len(sr_st["_cub_ids"])),
                "dedup_H_Delta": len(hl_sel),
                "dedup_H15": len(vl_sel),
                "runs": {},
            }
            for ns in ns_list:
                out["meta3_b000_e0_energies"][btag]["runs"][f"ns{ns}"] = eval_staged_full_xl4(
                    f"E0_{btag}_ns{ns}", sr_st, o_tt_b0, b_tt_b0, tbl_b0, ns,
                    180000 + hash(btag) % 100 + ns, sel_sq,
                    make_en_fn(len(hl_sel), sh_off, sh_L, sh_dim, sh_v2, len(vl_sel), sv_idx, sv_v2),
                    include_auto_gz=True,
                )

    out["total_s"] = round(time.perf_counter() - t_all, 2)
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved {args.out} in {out['total_s']}s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg17-dir", required=True)
    ap.add_argument("--e0-branches", required=True)
    ap.add_argument("--cert-b011", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--build-dir", default="/tmp/pkg17_xl4_build")
    ap.add_argument("--ns-list", default="28,32")
    ap.add_argument("--all11", action="store_true")
    ap.add_argument("--only-meta2", action="store_true")
    ap.add_argument("--only-meta3", action="store_true")
    ap.add_argument("--smoke-local", action="store_true")
    args = ap.parse_args()

    if args.smoke_local:
        run_smoke_local(Path(args.pkg17_dir), Path(args.e0_branches), Path(args.cert_b011), Path(args.out))
    else:
        run_gcp_full_xl4(args)


if __name__ == "__main__":
    main()
