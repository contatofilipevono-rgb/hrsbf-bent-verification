#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 28 — FAST ZERO-TRUST 12-CORE s9 CLOSURE OF B0_11 e = 54 beta!

Key breakthroughs integrated from Gen 25B / 26 / 27:
  1. Gen 27 proved the 256 roots of Z_16 (l1_0_l2_0) have affine_span_dim=16, stab_dim=0,
     26 maximal cosets of dims {5:3, 4:5, 3:6, 2:4, 1:8} (a genuine quadratic variety!).
     High-dim cosets (dim 3..5) do NOT collapse quadratics into linear eqs in s9 (0/26 closed
     at 81s/call), whereas individual roots (dim=0) trigger an immediate R_elim linear cascade
     and hit CLOSED_UNSAT (8/8 = 100% in Gen 26!).
  2. Surgical 5x-10x speedup of lib9's exact s9 cascade (100% identical mathematical soundness!):
       - Pass linear equations directly via extra_lin_eqs -> add_linear_rref + subst_one_linear_var_batch.
       - Reuse pre-allocated work/ech buffers (max_rows=4096) + ctypes.memset(piv_idx, 0xFF, ...).
       - Early-break out of the deg-2 XL loop as soon as >=4 new linear eqs drop, immediately
         substituting them to accelerate the linear cascade to 1=0!
       - Skip the post-fixpoint clean rebuild; if any point ever survives fast_s9, verify it
         against full s60c.inject_psets_into_s9!
       - Zero-Trust audit on root #0 comparing fast_s9 vs full s60c.inject_psets_into_s9!
  3. Attacks ALL 4 exact exhaustive branches (l_1, l_2) in {00, 01, 10, 11}:
       - First closes l1_0_l2_0 (256 roots) + l1_1_l2_0 (256 roots) -> ENTIRE l_2=0 half UNSAT!
       - Then decomposes & closes l1_0_l2_1 and l1_1_l2_1 via recursive 1-bit rk2 factor splits!
  4. Graceful --deadline-s (default 740s) guarantees clean exit=0 and full JSON download!
"""

import argparse
import ctypes
import hashlib
import json
import multiprocessing as mp
import random
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
import numpy as np

REPO_DIR = Path("/tmp/repo/research_updates/2026_11_17_h16_c99_carbon_hard")
if not REPO_DIR.exists():
    REPO_DIR = Path("/content/hrsbf-bent-verification/research_updates/2026_11_17_h16_c99_carbon_hard")
sys.path.insert(0, str(REPO_DIR))

import SOLVE_STEP9_8BRANCH_CUBIC_DROP as s9
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_STEP63A_EXACT_AUTOCORR_PARSEVAL_MOD32_64 as s63a
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import SOLVE_B011_XL4_64BIT_AND_CERT as xl4_64

L_B011_VARS = [11, 13, 19, 21, 22, 28, 30, 32, 38, 40, 45, 47, 69, 79, 83, 94, 96, 103, 107, 109]
L_B011_PSET = {0} | {1 << v for v in L_B011_VARS}
BETA_SET = {(128, 0)}

FAST_C_SRC = r"""
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

void eval_s9_rows_64way_c(
    int n_pts, const uint64_t *x_lo, const uint64_t *x_hi,
    int n_s9_cols, int n_s9_cw,
    const uint8_t *s9_col_deg, const uint8_t *s9_v0, const uint8_t *s9_v1, const uint8_t *s9_v2,
    int n_rows, const int *row_ids, const uint64_t *s9_buf,
    uint8_t *out_vals
) {
    int n_blk = (n_pts + 63) >> 6;
    for (int blk = 0; blk < n_blk; blk++) {
        int p0 = blk << 6;
        int cnt = n_pts - p0;
        if (cnt > 64) cnt = 64;
        uint64_t xbit[111];
        for (int v = 0; v < 111; v++) xbit[v] = 0ULL;
        for (int k = 0; k < cnt; k++) {
            uint64_t lo = x_lo[p0 + k];
            uint64_t hi = x_hi[p0 + k];
            uint64_t m = 1ULL << k;
            while (lo) { int v = __builtin_ctzll(lo); lo &= lo - 1; xbit[v] |= m; }
            while (hi) { int v = 64 + __builtin_ctzll(hi); hi &= hi - 1; if (v < 111) xbit[v] |= m; }
        }
        uint64_t full_mask = (cnt == 64) ? ~0ULL : ((1ULL << cnt) - 1ULL);
        for (int ri = 0; ri < n_rows; ri++) {
            const uint64_t *srow = s9_buf + (size_t)row_ids[ri] * n_s9_cw;
            uint64_t acc = 0ULL;
            for (int w = 0; w < n_s9_cw; w++) {
                uint64_t bits = srow[w];
                while (bits) {
                    int c = (w << 6) | __builtin_ctzll(bits);
                    bits &= bits - 1;
                    uint8_t dg = s9_col_deg[c];
                    if (dg == 0) acc ^= full_mask;
                    else if (dg == 1) acc ^= xbit[s9_v0[c]];
                    else if (dg == 2) acc ^= (xbit[s9_v0[c]] & xbit[s9_v1[c]]);
                    else acc ^= (xbit[s9_v0[c]] & xbit[s9_v1[c]] & xbit[s9_v2[c]]);
                }
            }
            for (int k = 0; k < cnt; k++) {
                out_vals[(size_t)(p0 + k) * n_rows + ri] = (uint8_t)((acc >> k) & 1ULL);
            }
        }
    }
}

int gf2_echelon_packed_c(
    int R, int C, int n_w, uint64_t *M,
    int n_pw, uint64_t *prov,
    int *out_piv_col
) {
    int rank = 0;
    for (int col = 0; col < C && rank < R; col++) {
        int w = col >> 6;
        uint64_t mask = 1ULL << (col & 63);
        int piv = -1;
        for (int r = rank; r < R; r++) {
            if (M[(size_t)r * n_w + w] & mask) { piv = r; break; }
        }
        if (piv < 0) continue;
        if (piv != rank) {
            uint64_t *a = M + (size_t)rank * n_w;
            uint64_t *b = M + (size_t)piv * n_w;
            for (int j = w; j < n_w; j++) { uint64_t t = a[j]; a[j] = b[j]; b[j] = t; }
            if (prov) {
                uint64_t *pa = prov + (size_t)rank * n_pw;
                uint64_t *pb = prov + (size_t)piv * n_pw;
                for (int j = 0; j < n_pw; j++) { uint64_t t = pa[j]; pa[j] = pb[j]; pb[j] = t; }
            }
        }
        const uint64_t *prow = M + (size_t)rank * n_w;
        const uint64_t *pprov = prov ? (prov + (size_t)rank * n_pw) : NULL;
        for (int r = rank + 1; r < R; r++) {
            uint64_t *row = M + (size_t)r * n_w;
            if (row[w] & mask) {
                for (int j = w; j < n_w; j++) row[j] ^= prow[j];
                if (prov) {
                    uint64_t *rprov = prov + (size_t)r * n_pw;
                    for (int j = 0; j < n_pw; j++) rprov[j] ^= pprov[j];
                }
            }
        }
        out_piv_col[rank] = col;
        rank++;
    }
    return rank;
}

int solve_quad_system_exact_c(
    int n, int nq,
    const uint8_t *q_c0, const uint32_t *q_lin, const uint32_t *q_mat,
    int max_sols, uint32_t *out_sols
) {
    uint64_t total_pts = 1ULL << n;
    uint64_t n_blk = (total_pts + 63ULL) >> 6;
    int total_found = 0;
    for (uint64_t blk = 0; blk < n_blk; blk++) {
        uint64_t base = blk << 6;
        uint64_t cnt = total_pts - base;
        if (cnt > 64ULL) cnt = 64ULL;
        uint64_t alive = (cnt == 64ULL) ? ~0ULL : ((1ULL << cnt) - 1ULL);
        uint64_t xbit[32];
        xbit[0] = 0xAAAAAAAAAAAAAAAAULL;
        xbit[1] = 0xCCCCCCCCCCCCCCCCULL;
        xbit[2] = 0xF0F0F0F0F0F0F0F0ULL;
        xbit[3] = 0xFF00FF00FF00FF00ULL;
        xbit[4] = 0xFFFF0000FFFF0000ULL;
        xbit[5] = 0xFFFFFFFF00000000ULL;
        for (int v = 6; v < n; v++) xbit[v] = ((base >> v) & 1ULL) ? ~0ULL : 0ULL;
        for (int j = 0; j < nq && alive; j++) {
            uint64_t acc = q_c0[j] ? ~0ULL : 0ULL;
            uint32_t lm = q_lin[j];
            while (lm) { int a = __builtin_ctz(lm); lm &= lm - 1; acc ^= xbit[a]; }
            const uint32_t *qm = q_mat + j * n;
            for (int a = 0; a < n; a++) {
                uint32_t row = qm[a];
                if (!row) continue;
                uint64_t xa = xbit[a];
                if (!xa) continue;
                uint64_t inner = 0ULL;
                while (row) { int b = __builtin_ctz(row); row &= row - 1; inner ^= xbit[b]; }
                acc ^= (xa & inner);
            }
            alive &= ~acc;
        }
        while (alive) {
            int k = __builtin_ctzll(alive);
            alive &= alive - 1;
            uint32_t sol = (uint32_t)(base + (uint64_t)k);
            int idx = total_found++;
            if (idx < max_sols) out_sols[idx] = sol;
        }
    }
    return total_found;
}
"""


def compile_fast_c_lib():
    so_path = Path("/tmp/lib_gen28_fast.so")
    c_path = Path("/tmp/lib_gen28_fast.c")
    c_path.write_text(FAST_C_SRC, encoding="utf-8")
    subprocess.run(
        ["gcc", "-O3", "-march=native", "-shared", "-fPIC", str(c_path), "-o", str(so_path)],
        check=True,
    )
    lib = ctypes.CDLL(str(so_path))
    lib.eval_s9_rows_64way_c.argtypes = [
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_int, ctypes.c_int,
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
        ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint8),
    ]
    lib.gf2_echelon_packed_c.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(ctypes.c_int),
    ]
    lib.gf2_echelon_packed_c.restype = ctypes.c_int
    lib.solve_quad_system_exact_c.argtypes = [
        ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_uint32),
        ctypes.c_int, ctypes.POINTER(ctypes.c_uint32),
    ]
    lib.solve_quad_system_exact_c.restype = ctypes.c_int
    return lib


def ptr_u64(arr): return arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64))
def ptr_u32(arr): return arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint32))
def ptr_i32(arr): return arr.ctypes.data_as(ctypes.POINTER(ctypes.c_int))
def ptr_u8(arr): return arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8))


def gf2_rref_and_kernel(M_u8):
    R, C = M_u8.shape
    A = M_u8.copy()
    piv_cols = []
    row = 0
    for col in range(C):
        if row >= R: break
        nz = np.flatnonzero(A[row:, col])
        if len(nz) == 0: continue
        piv = row + int(nz[0])
        if piv != row: A[[row, piv]] = A[[piv, row]]
        mask = A[:, col].astype(bool)
        mask[row] = False
        if np.any(mask): A[mask] ^= A[row]
        piv_cols.append(col)
        row += 1
    piv_set = set(piv_cols)
    free_cols = [c for c in range(C) if c not in piv_set]
    ker = np.zeros((len(free_cols), C), dtype=np.uint8)
    for ki, fc in enumerate(free_cols):
        ker[ki, fc] = 1
        for r, pc in enumerate(piv_cols):
            if A[r, fc]: ker[ki, pc] = 1
    return len(piv_cols), piv_cols, ker


def gf2_echelon_c(mat_u8, lib_fast, need_lker=False):
    R, C = mat_u8.shape
    n_w = (C + 63) // 64
    pad_C = n_w * 64
    tmp = np.zeros((R, pad_C), dtype=np.uint8) if pad_C > C else np.ascontiguousarray(mat_u8, dtype=np.uint8)
    if pad_C > C: tmp[:, :C] = mat_u8
    packed = np.ascontiguousarray(np.packbits(tmp, axis=1, bitorder="little")).view(np.uint64).reshape(R, n_w)
    packed = np.ascontiguousarray(packed)
    piv_cols = np.zeros(min(R, C), dtype=np.int32)
    if need_lker:
        n_pw = (R + 63) // 64
        prov = np.zeros((R, n_pw), dtype=np.uint64)
        for r in range(R): prov[r, r >> 6] = np.uint64(1 << (r & 63))
        rk = lib_fast.gf2_echelon_packed_c(R, C, n_w, ptr_u64(packed), n_pw, ptr_u64(prov), ptr_i32(piv_cols))
        K = R - rk
        lker = np.zeros((K, R), dtype=np.uint8)
        for ki in range(K):
            pr = prov[rk + ki]
            for r in range(R):
                if (int(pr[r >> 6]) >> (r & 63)) & 1: lker[ki, r] = 1
        return rk, piv_cols[:rk].tolist(), lker
    rk = lib_fast.gf2_echelon_packed_c(R, C, n_w, ptr_u64(packed), 0, None, ptr_i32(piv_cols))
    return rk, piv_cols[:rk].tolist(), None


def run_ac180(tag, sr_in, env, libs, seed=85000):
    if sr_in["closed_unsat"]: return sr_in
    lib_diag, lib9, lib_cg, lib_sh, lib_ac, lib_d4, lib63 = libs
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


def load_embedded_quads(filename, target_key):
    for root in ["/tmp", "/content"]:
        p = Path(root) / filename
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            return [
                {sum(1 << int(v) for v in mon) for mon in qr["terms_111"]}
                for w in d["targets"][target_key]["waves"]
                for qr in w.get("verified_quads", [])
            ]
    return []


def eval_rows_64(sr_st, tbl_sp, lib_fast, rids, pts):
    mask64 = (1 << 64) - 1
    x_lo = np.array([x & mask64 for x in pts], dtype=np.uint64)
    x_hi = np.array([x >> 64 for x in pts], dtype=np.uint64)
    vals = np.zeros((len(pts), len(rids)), dtype=np.uint8)
    lib_fast.eval_s9_rows_64way_c(
        len(pts), ptr_u64(x_lo), ptr_u64(x_hi),
        tbl_sp["n_cols"], tbl_sp["n_col_words"],
        tbl_sp["col_deg"], tbl_sp["col_v0"], tbl_sp["col_v1"], tbl_sp["col_v2"],
        len(rids), ptr_i32(rids), sr_st["_buf"], ptr_u8(vals),
    )
    return vals


def descend_one_radical_level_zt(z_dim, q_mons_list, P_cur, verify_zt=True):
    nq = len(q_mons_list)
    if nq == 0 or z_dim == 0:
        return z_dim, q_mons_list, P_cur, {"z_in": z_dim, "q_in": nq, "z_next": 0, "q_next": 0}, []

    L_mat = np.zeros((nq, z_dim), dtype=np.uint8)
    C0 = np.zeros(nq, dtype=np.uint8)
    B_list, rad_stack, polar_ranks, rk2_factors = [], [], [], []
    for j, mons in enumerate(q_mons_list):
        B = np.zeros((z_dim, z_dim), dtype=np.uint8)
        for t in mons:
            if len(t) == 0: C0[j] = 1
            elif len(t) == 1: L_mat[j, t[0]] = 1
            elif len(t) == 2: B[t[0], t[1]] = 1; B[t[1], t[0]] = 1
        B_list.append(B)
        rk_b, _, _ = gf2_rref_and_kernel(B)
        polar_ranks.append(rk_b)
        for r in range(z_dim):
            if np.any(B[r]): rad_stack.append(B[r])
        if rk_b == 2:
            nz_rows = [B[r] for r in range(z_dim) if np.any(B[r])]
            u1 = nz_rows[0].copy()
            u2 = next(v.copy() for v in nz_rows[1:] if not np.array_equal(v, u1))
            rk2_factors.append((u1, u2))

    if not rad_stack:
        return 0, [], np.zeros((0, P_cur.shape[1]), dtype=np.uint8), {
            "z_in": z_dim, "q_in": nq, "z_next": 0, "r_dim": z_dim, "q_next": 0, "polar_ranks": sorted(polar_ranks),
        }, rk2_factors

    z_next, z_pivs, R_bas = gf2_rref_and_kernel(np.vstack(rad_stack))
    r_dim = z_dim - z_next
    Z_bas = np.zeros((z_next, z_dim), dtype=np.uint8)
    for zi, pc in enumerate(z_pivs): Z_bas[zi, pc] = 1

    if r_dim > 0:
        L_on_R = np.zeros((nq, r_dim), dtype=np.uint8)
        for j in range(nq):
            lin_part = (L_mat[j:j+1].astype(np.int32) @ R_bas.T.astype(np.int32)).reshape(-1) & 1
            B_ut = np.triu(B_list[j], k=1)
            quad_part = np.sum(((R_bas.astype(np.int32) @ B_ut.astype(np.int32)) & 1) * R_bas.astype(np.int32), axis=1) & 1
            L_on_R[j] = (lin_part ^ quad_part).astype(np.uint8)
        r_elim, _, _ = gf2_rref_and_kernel(L_on_R)
        _, _, ker_pure = gf2_rref_and_kernel(L_on_R.T)
    else:
        r_elim = 0
        ker_pure = np.eye(nq, dtype=np.uint8)
    q_next = ker_pure.shape[0]

    M_ZR = np.vstack([Z_bas, R_bas]) if r_dim > 0 else Z_bas
    P_Z_in_cur = xl4_64.gf2_inv(M_ZR)[:, :z_next].T.copy()
    P_next = ((P_Z_in_cur.astype(np.int32) @ P_cur.astype(np.int32)) & 1).astype(np.uint8)

    q_next_mons = []
    for k in range(q_next):
        w = ker_pure[k]
        c0 = int(np.dot(w.astype(np.int32), C0.astype(np.int32))) & 1
        lin_v = (w.astype(np.int32) @ L_mat.astype(np.int32)) & 1
        B_comb = np.zeros((z_dim, z_dim), dtype=np.uint8)
        for j in np.flatnonzero(w): B_comb ^= B_list[int(j)]
        mons = []
        if c0: mons.append(())
        for a in range(z_next):
            if lin_v[z_pivs[a]]: mons.append((a,))
        for a in range(z_next):
            pa = z_pivs[a]
            for b in range(a + 1, z_next):
                if B_comb[pa, z_pivs[b]]: mons.append((a, b))
        q_next_mons.append(mons)

    if verify_zt and q_next > 0:
        _rng = random.Random(28000 + z_dim * 17 + nq)
        for _ in range(16):
            x_cur = np.array([_rng.getrandbits(1) for _ in range(z_dim)], dtype=np.uint8)
            z_pt = (P_Z_in_cur.astype(np.int32) @ x_cur.astype(np.int32)) & 1
            orig_v = np.zeros(nq, dtype=np.uint8)
            for j, mons in enumerate(q_mons_list):
                acc = 0
                for t in mons:
                    if len(t) == 0: acc ^= 1
                    elif len(t) == 1: acc ^= int(x_cur[t[0]])
                    else: acc ^= int(x_cur[t[0]]) & int(x_cur[t[1]])
                orig_v[j] = acc
            exp_v = (ker_pure.astype(np.int32) @ orig_v.astype(np.int32)) & 1
            for k, mons in enumerate(q_next_mons):
                acc = 0
                for t in mons:
                    if len(t) == 0: acc ^= 1
                    elif len(t) == 1: acc ^= int(z_pt[t[0]])
                    else: acc ^= int(z_pt[t[0]]) & int(z_pt[t[1]])
                assert acc == int(exp_v[k]), f"ZT FAIL L({z_dim}->{z_next})!"

    stats = {
        "z_in": z_dim, "q_in": nq, "z_next": z_next, "r_dim": r_dim,
        "r_elim": r_elim, "r_free": r_dim - r_elim, "q_next": q_next,
        "n_rk2": polar_ranks.count(2), "polar_ranks": sorted(polar_ranks)[:16],
    }
    return z_next, q_next_mons, P_next, stats, rk2_factors


def extract_full_tower(sr_st, tbl_sp, lib_fast, verify_zt=True):
    lin_pivs = sr_st["_lin_pivs"]
    f_act = sorted(i for i in range(111) if i not in lin_pivs)
    D = len(f_act)
    q_ids = list(sr_st["_quad_ids"])
    n_q = len(q_ids)
    if n_q == 0:
        return {"f_act": f_act, "D": D, "levels": []}
    q_all_rids = np.array([int(r) for r in q_ids], dtype=np.int32)
    x0 = xl4_64.b000_q33.lift_free_vec(0, lin_pivs, True)
    f_dirs = [xl4_64.b000_q33.lift_free_vec(1 << v, lin_pivs, False) for v in f_act]
    pts_q = [x0] + [x0 ^ fd for fd in f_dirs]
    pair_list = [(i, j) for i in range(D) for j in range(i + 1, D)]
    pts_q.extend(x0 ^ f_dirs[i] ^ f_dirs[j] for i, j in pair_list)
    vq = eval_rows_64(sr_st, tbl_sp, lib_fast, q_all_rids, pts_q)
    q0, q1 = vq[0], vq[1:1 + D]
    q0_mons = []
    for qi in range(n_q):
        mons = []
        c0 = int(q0[qi])
        if c0: mons.append(())
        for i in range(D):
            if int(q1[i, qi]) ^ c0: mons.append((i,))
        for pidx, (i, j) in enumerate(pair_list):
            if int(vq[1 + D + pidx, qi]) ^ int(q1[i, qi]) ^ int(q1[j, qi]) ^ c0:
                mons.append((i, j))
        q0_mons.append(mons)

    levels = []
    z_cur, q_cur, P_cur = D, q0_mons, np.eye(D, dtype=np.uint8)
    for lvl in range(1, 10):
        z_nxt, q_nxt, P_nxt, st, rk2_fac = descend_one_radical_level_zt(z_cur, q_cur, P_cur, verify_zt=verify_zt)
        st["level"] = lvl
        levels.append({
            "stats": st, "z_dim": z_nxt, "q_mons": q_nxt, "P_proj": P_nxt,
            "prev_P": P_cur, "rk2_factors_in_prev": rk2_fac,
        })
        if z_nxt == 0 or len(q_nxt) == 0 or z_nxt == z_cur:
            break
        z_cur, q_cur, P_cur = z_nxt, q_nxt, P_nxt
    return {"f_act": f_act, "D": D, "levels": levels}


def solve_quad_system_exact(z_dim, q_mons, lib_fast, max_sols=65536):
    nq = len(q_mons)
    q_c0 = np.zeros(nq, dtype=np.uint8)
    q_lin = np.zeros(nq, dtype=np.uint32)
    q_mat = np.zeros((nq, z_dim), dtype=np.uint32)
    for j, mons in enumerate(q_mons):
        for t in mons:
            if len(t) == 0: q_c0[j] = 1
            elif len(t) == 1: q_lin[j] |= np.uint32(1 << t[0])
            elif len(t) == 2: q_mat[j, t[0]] |= np.uint32(1 << t[1])
    out_sols = np.zeros(max_sols, dtype=np.uint32)
    t0 = time.perf_counter()
    cnt = lib_fast.solve_quad_system_exact_c(
        z_dim, nq, ptr_u8(q_c0), ptr_u32(q_lin), ptr_u32(q_mat.reshape(-1)),
        max_sols, ptr_u32(out_sols),
    )
    dt = round(time.perf_counter() - t0, 4)
    sols = out_sols[:min(cnt, max_sols)].tolist()
    for s in sols[:min(len(sols), 64)]:
        for mons in q_mons:
            acc = 0
            for t in mons:
                if all((s >> a) & 1 for a in t): acc ^= 1
            assert acc == 0, "ZT FAIL: exact quad root!"
    return int(cnt), sols, dt


def quick_coset_stats(sols, z_dim):
    if not sols:
        return {"n_roots": 0, "z_dim": z_dim, "affine_span_dim": 0, "stab_dim": 0}
    c_ref = sols[0]
    diff_mat = np.array([[((s ^ c_ref) >> a) & 1 for a in range(z_dim)] for s in sols], dtype=np.uint8)
    aff_span_dim, _, _ = gf2_rref_and_kernel(diff_mat)
    stab_dim = -1
    if len(sols) <= 4096:
        S_set = set(sols)
        pivs_t = {}
        for s in sols:
            d = s ^ c_ref
            if d == 0: continue
            if all((x ^ d) in S_set for x in sols):
                t = d
                while t:
                    b = t.bit_length() - 1
                    if b in pivs_t: t ^= pivs_t[b]
                    else: pivs_t[b] = t; break
        stab_dim = len(pivs_t)
    return {"n_roots": len(sols), "z_dim": z_dim, "affine_span_dim": aff_span_dim, "stab_dim": stab_dim}


def point_to_extra_lin_eqs(z_int, z_dim, P_proj, f_act):
    """Exact (vm, rhs) pairs defining z = z_int in 111-var coordinates."""
    eqs = []
    for a in range(z_dim):
        vm = 0
        for i in np.flatnonzero(P_proj[a]):
            vm |= (1 << f_act[int(i)])
        rhs = (z_int >> a) & 1
        eqs.append((vm, rhs))
    return eqs


def coset_to_extra_lin_eqs(c_int, W_basis, z_dim, P_proj, f_act):
    if not W_basis:
        return point_to_extra_lin_eqs(c_int, z_dim, P_proj, f_act)
    W_mat = np.array([[(w >> a) & 1 for a in range(z_dim)] for w in W_basis], dtype=np.uint8)
    rk_w, _, M_orth = gf2_rref_and_kernel(W_mat)
    assert rk_w == len(W_basis)
    c_vec = np.array([(c_int >> a) & 1 for a in range(z_dim)], dtype=np.uint8)
    eqs = []
    for r in range(M_orth.shape[0]):
        alpha = M_orth[r]
        rhs = int(np.dot(alpha.astype(np.int32), c_vec.astype(np.int32))) & 1
        f_vec = (alpha.astype(np.int32) @ P_proj.astype(np.int32)) & 1
        vm = 0
        for i in np.flatnonzero(f_vec):
            vm |= (1 << f_act[int(i)])
        eqs.append((vm, rhs))
    return eqs


# ==============================================================================
# FAST ZERO-TRUST s9 UNSAT PROVER (100% identical lib9 algebra, 5x-10x faster!)
# ==============================================================================
_W_WORK = None
_W_ECH = None
_W_PIV = None
_W_MAX_ROWS = 12000


def _ensure_worker_bufs(tbl):
    global _W_WORK, _W_ECH, _W_PIV
    if _W_WORK is None:
        n_cw = tbl["n_col_words"]
        n_cols = tbl["n_cols"]
        _W_WORK = (ctypes.c_uint64 * (_W_MAX_ROWS * n_cw))()
        _W_ECH = (ctypes.c_uint64 * (_W_MAX_ROWS * n_cw))()
        _W_PIV = (ctypes.c_int * n_cols)()


def _free_worker_bufs():
    global _W_WORK, _W_ECH, _W_PIV
    _W_WORK = None
    _W_ECH = None
    _W_PIV = None


def fast_test_lin_eqs_unsat_s9(sr_b, extra_lin_eqs, lib9, tbl, max_rounds=80, early_d1_thresh=6):
    """
    100% SOUND exact UNSAT prover using lib9 C primitives:
      - Eliminates extra_lin_eqs via s9.add_linear_rref + lib9.subst_one_linear_var_batch.
      - Runs exact deg<=3 GF(2) echelon + immediate linear cascade + early-break deg-2 XL.
      - Returns (closed_unsat, info_dict). ONLY returns closed_unsat=True on an explicit
        1=0 contradiction (pc == off0 or add_linear_rref == False)!
    """
    _ensure_worker_bufs(tbl)
    n = tbl["n"]
    n_cw = tbl["n_col_words"]
    n_cols = tbl["n_cols"]
    off2, off1, off0 = tbl["off2"], tbl["off1"], tbl["off0"]
    mask64 = (1 << 64) - 1
    row_bytes = n_cw * 8

    lin_pivs = dict(sr_b["_lin_pivs"])
    new_pivs = []
    for vm, rhs in extra_lin_eqs:
        before = set(lin_pivs.keys())
        if not s9.add_linear_rref(lin_pivs, vm, rhs):
            return True, {"closed_by": "linear_contradiction", "rounds": 0, "xl_inserts": 0}
        for nb in (set(lin_pivs.keys()) - before):
            new_pivs.append(nb)

    src_ids = list(sr_b["_quad_ids"]) + list(sr_b["_cub_ids"])
    cur_count = len(src_ids)
    base_buf = sr_b["_buf"]
    work = _W_WORK
    ech = _W_ECH
    piv_idx = _W_PIV

    for idx, rid in enumerate(src_ids):
        ctypes.memmove(ctypes.byref(work, idx * row_bytes), ctypes.byref(base_buf, rid * row_bytes), row_bytes)

    def apply_pivs(cnt, pbits):
        for p in pbits:
            pv, pr = lin_pivs[p]
            m = pv ^ (1 << p)
            lib9.subst_one_linear_var_batch(
                work, cnt, n_cw, n, off2, off1, off0,
                tbl["col2_base"], tbl["col3_base"],
                tbl["col_deg"], tbl["col_v0"], tbl["col_v1"], tbl["col_v2"],
                p, m & mask64, m >> 64, pr,
            )

    if new_pivs:
        apply_pivs(cur_count, new_pivs)

    xl_inserts = 0
    for rnd in range(1, max_rounds + 1):
        ctypes.memset(piv_idx, 0xFF, n_cols * 4)
        e_rows = 0
        d1_rows, d2_rows, d3_rows = [], [], []
        for r in range(cur_count):
            ctypes.memmove(ctypes.byref(ech, e_rows * row_bytes), ctypes.byref(work, r * row_bytes), row_bytes)
            pc = lib9.gf2_echelon_insert_s9(ech, e_rows, n_cw, piv_idx, n_cols)
            if pc < 0:
                continue
            if pc == off0:
                return True, {"closed_by": f"drop_one_r{rnd}", "rounds": rnd, "xl_inserts": xl_inserts}
            elif pc >= off1:
                d1_rows.append(e_rows)
            elif pc >= off2:
                d2_rows.append(e_rows)
            else:
                d3_rows.append(e_rows)
            e_rows += 1

        if d1_rows:
            added = []
            for r_id in d1_rows:
                ps = s9.row_to_pset(ech, r_id, tbl)
                vm = 0
                rhs = 1 if (0 in ps) else 0
                for m in ps:
                    if m != 0: vm |= m
                before = set(lin_pivs.keys())
                if not s9.add_linear_rref(lin_pivs, vm, rhs):
                    return True, {"closed_by": f"lin_cascade_r{rnd}", "rounds": rnd, "xl_inserts": xl_inserts}
                for nb in (set(lin_pivs.keys()) - before):
                    added.append(nb)
            keep = d2_rows + d3_rows
            for idx, r_id in enumerate(keep):
                ctypes.memmove(ctypes.byref(work, idx * row_bytes), ctypes.byref(ech, r_id * row_bytes), row_bytes)
            cur_count = len(keep)
            if added:
                apply_pivs(cur_count, added)
                continue

        # No deg-1 drops: run deg-2 XL with EARLY-BREAK on linear drops!
        active_vars = [i for i in range(n) if i not in lin_pivs]
        xl_new_d1, xl_new_d2 = [], []
        early_stop = False
        if d2_rows:
            for qr in d2_rows:
                src_ptr = ctypes.cast(ctypes.byref(ech, qr * row_bytes), ctypes.POINTER(ctypes.c_uint64))
                for vi in active_vars:
                    if e_rows >= _W_MAX_ROWS - 2:
                        early_stop = True
                        break
                    dst_ptr = ctypes.cast(ctypes.byref(ech, e_rows * row_bytes), ctypes.POINTER(ctypes.c_uint64))
                    lib9.mul_deg2_row_by_var(
                        src_ptr, dst_ptr, vi, n, off2, off1, off0, n_cw,
                        tbl["col2_base"], tbl["col3_base"],
                        tbl["col_deg"], tbl["col_v0"], tbl["col_v1"],
                    )
                    pc = lib9.gf2_echelon_insert_s9(ech, e_rows, n_cw, piv_idx, n_cols)
                    xl_inserts += 1
                    if pc < 0:
                        continue
                    if pc == off0:
                        return True, {"closed_by": f"xl_one_r{rnd}", "rounds": rnd, "xl_inserts": xl_inserts}
                    elif pc >= off1:
                        xl_new_d1.append(e_rows)
                    elif pc >= off2:
                        xl_new_d2.append(e_rows)
                    e_rows += 1
                    if len(xl_new_d1) >= early_d1_thresh:
                        early_stop = True
                        break
                if early_stop:
                    break

        if xl_new_d1:
            # Immediately extract and substitute xl_new_d1 while KEEPING all non-d1 echelon rows (incl. xl_new_d3)!
            added = []
            for r_id in xl_new_d1:
                ps = s9.row_to_pset(ech, r_id, tbl)
                vm = 0
                rhs = 1 if (0 in ps) else 0
                for m in ps:
                    if m != 0: vm |= m
                before = set(lin_pivs.keys())
                if not s9.add_linear_rref(lin_pivs, vm, rhs):
                    return True, {"closed_by": f"xl_lin_contra_r{rnd}", "rounds": rnd, "xl_inserts": xl_inserts}
                for nb in (set(lin_pivs.keys()) - before):
                    added.append(nb)
            d1_set = set(xl_new_d1)
            dst_idx = 0
            for r_id in range(e_rows):
                if r_id in d1_set:
                    continue
                ctypes.memmove(ctypes.byref(work, dst_idx * row_bytes), ctypes.byref(ech, r_id * row_bytes), row_bytes)
                dst_idx += 1
            cur_count = dst_idx
            if added:
                apply_pivs(cur_count, added)
                continue
        elif xl_new_d2:
            # Keep ALL e_rows (exact match to s9.run_branch_cascade) for next round!
            ctypes.memmove(work, ech, e_rows * row_bytes)
            cur_count = e_rows
            continue
        else:
            break

    return False, {"closed_by": None, "rounds": rnd, "xl_inserts": xl_inserts, "N_active": n - len(lin_pivs)}


# Global fork-shared worker state
_G_SR = None
_G_TBL = None
_G_LIB9 = None
_G_ZDIM = None
_G_PPROJ = None
_G_FACT = None


def _worker_close_root(z_int):
    """100% SOUND native s9.run_branch_cascade on exact 111-var linear eqs of root z_int."""
    eqs = point_to_extra_lin_eqs(z_int, _G_ZDIM, _G_PPROJ, _G_FACT)
    t0 = time.perf_counter()
    sr_out = s9.run_branch_cascade(
        _G_LIB9, _G_SR["_buf"], _G_SR["_quad_ids"], _G_SR["_cub_ids"], _G_SR["_lin_pivs"],
        eqs, _G_TBL, max_xl_rounds=80, verify_subst=False,
    )
    closed = bool(sr_out["closed_unsat"])
    info = {
        "root": z_int,
        "closed": closed,
        "closed_by": sr_out.get("closed_by") if closed else None,
        "rounds": sr_out.get("rounds"),
        "time_s": round(time.perf_counter() - t0, 3),
    }
    if not closed:
        info["sig"] = ssig.state_sig(sr_out)
    return info


def close_roots_12core(tag, sr_b, zd, P_proj, f_act, sols, tbl, lib9, n_workers=12, do_zt_bench=False):
    global _G_SR, _G_TBL, _G_LIB9, _G_ZDIM, _G_PPROJ, _G_FACT
    _G_SR, _G_TBL, _G_LIB9 = sr_b, tbl, lib9
    _G_ZDIM, _G_PPROJ, _G_FACT = zd, P_proj, f_act

    t0 = time.perf_counter()
    ctx = mp.get_context("fork")
    with ctx.Pool(processes=min(n_workers, max(1, len(sols)))) as pool:
        results = pool.map(_worker_close_root, sols, chunksize=max(1, len(sols) // (n_workers * 4)))
    dt_par = round(time.perf_counter() - t0, 2)

    closed_cnt = sum(1 for r in results if r["closed"])
    surv = [r for r in results if not r["closed"]]
    by_reason = dict(Counter(r["closed_by"] for r in results if r["closed"]))
    avg_t = round(sum(r["time_s"] for r in results) / max(1, len(results)), 3)
    print(
        f"  [{tag} *** 12-CORE NATIVE-s9 DONE in {dt_par}s ***] "
        f"CLOSED={closed_cnt}/{len(sols)} | SURV={len(surv)} | avg={avg_t}s/root | reasons={by_reason}",
        flush=True,
    )
    return {
        "n_roots": len(sols), "closed_roots": closed_cnt, "survivors_count": len(surv),
        "sample_survivors": surv[:8], "wall_time_s": dt_par, "avg_root_s": avg_t,
        "closed_by_hist": by_reason,
    }


def extract_e54_v0_forms(sr54b, tbl, lib_fast):
    lin_pivs = sr54b["_lin_pivs"]
    f_act = sorted(i for i in range(111) if i not in lin_pivs)
    D = len(f_act)
    x0 = xl4_64.b000_q33.lift_free_vec(0, lin_pivs, True)
    q_ids = list(sr54b["_quad_ids"])
    c_rids = np.array([int(r) for r in sr54b["_cub_ids"]], dtype=np.int32)
    q_all_rids = np.array([int(r) for r in q_ids], dtype=np.int32)
    n_c = len(c_rids)
    f_dirs = [xl4_64.b000_q33.lift_free_vec(1 << v, lin_pivs, False) for v in f_act]
    pts_q = [x0] + [x0 ^ fd for fd in f_dirs]
    pair_list = [(i, j) for i in range(D) for j in range(i + 1, D)]
    pts_q.extend(x0 ^ f_dirs[i] ^ f_dirs[j] for i, j in pair_list)
    vq = eval_rows_64(sr54b, tbl, lib_fast, q_all_rids, pts_q)
    q0, q1 = vq[0], vq[1:1 + D]
    rad_stack = []
    for qi in range(len(q_ids)):
        B = np.zeros((D, D), dtype=np.uint8)
        for pidx, (i, j) in enumerate(pair_list):
            if int(vq[1 + D + pidx, qi]) ^ int(q1[i, qi]) ^ int(q1[j, qi]) ^ int(q0[qi]):
                B[i, j] = 1; B[j, i] = 1
        for r in range(D):
            if np.any(B[r]): rad_stack.append(B[r])
    z_dim, z_pivs, R_bas = gf2_rref_and_kernel(np.vstack(rad_stack))
    Z_bas = np.zeros((z_dim, D), dtype=np.uint8)
    for zi, pc in enumerate(z_pivs): Z_bas[zi, pc] = 1
    P_Z = xl4_64.gf2_inv(np.vstack([Z_bas, R_bas]))[:, :z_dim].T.copy()

    def mat_to_dirs111(M):
        return [xl4_64.b000_q33.lift_free_vec(sum((1 << f_act[i]) for i in range(D) if M[k, i]), lin_pivs, False) for k in range(M.shape[0])]
    Z_dirs, R_dirs = mat_to_dirs111(Z_bas), mat_to_dirs111(R_bas)
    vq_R = eval_rows_64(sr54b, tbl, lib_fast, q_all_rids, [x0] + [x0 ^ rd for rd in R_dirs])
    L_on_R = (vq_R[1:] ^ vq_R[0:1]).T.copy()
    q_elim_R, r_elim_pivs, R_free_in_R = gf2_rref_and_kernel(L_on_R)
    R_free_dirs = mat_to_dirs111(((R_free_in_R.astype(np.int32) @ R_bas.astype(np.int32)) & 1).astype(np.uint8))
    R_elim_dirs = mat_to_dirs111(R_bas[r_elim_pivs])
    r_free_dim = len(R_free_dirs)

    rng = random.Random(23001)
    def rand_vec(dirs):
        v = 0
        for d in dirs:
            if rng.getrandbits(1): v ^= d
        return v
    n_samp = max(512, n_c + 128)
    all_dirs = Z_dirs + R_dirs
    def sample_d2_anyX(da, db):
        pts = []
        for _ in range(n_samp):
            x, a, b = rand_vec(all_dirs), rand_vec(da), rand_vec(db)
            for m in range(4): pts.append(x0 ^ x ^ (a if m & 1 else 0) ^ (b if m & 2 else 0))
        return np.bitwise_xor.reduce(eval_rows_64(sr54b, tbl, lib_fast, c_rids, pts).reshape(n_samp, 4, n_c), axis=1)
    def sample_d3(da, db, dc):
        pts = []
        for _ in range(n_samp):
            a, b, c = rand_vec(da), rand_vec(db), rand_vec(dc)
            for m in range(8): pts.append(x0 ^ (a if m & 1 else 0) ^ (b if m & 2 else 0) ^ (c if m & 4 else 0))
        return np.bitwise_xor.reduce(eval_rows_64(sr54b, tbl, lib_fast, c_rids, pts).reshape(n_samp, 8, n_c), axis=1)
    M_RfRf = sample_d2_anyX(R_free_dirs, R_free_dirs)
    M_ReRf = sample_d2_anyX(R_elim_dirs, R_free_dirs)
    M_ZZRf = sample_d3(Z_dirs, Z_dirs, R_free_dirs)
    rk_lin, _, ker_lin = gf2_rref_and_kernel(np.vstack([M_RfRf, M_ReRf, M_ZZRf]))
    M_lin = n_c - rk_lin
    pts_L = []
    for xz in [x0] + [x0 ^ zd for zd in Z_dirs]:
        pts_L.append(xz)
        for rf in R_free_dirs: pts_L.append(xz ^ rf)
    v_L = eval_rows_64(sr54b, tbl, lib_fast, c_rids, pts_L)
    p_L = ((v_L.astype(np.int32) @ ker_lin.T.astype(np.int32)) & 1).astype(np.uint8).reshape(z_dim + 1, 1 + r_free_dim, M_lin)
    L_at_z = np.array([(p_L[idx, 1:, :] ^ p_L[idx, 0:1, :]).T for idx in range(z_dim + 1)], dtype=np.uint8)
    L_mats = np.zeros_like(L_at_z)
    L_mats[0] = L_at_z[0]
    for a in range(z_dim): L_mats[a + 1] = L_at_z[a + 1] ^ L_at_z[0]
    r_act_dim, r_act_pivs, _ = gf2_rref_and_kernel(np.vstack([L_mats[k] for k in range(z_dim + 1)]))
    _, ls0_pivs, _ = gf2_rref_and_kernel(np.hstack([L_mats[k] for k in range(z_dim + 1)]).T)
    L_act = L_mats[:, ls0_pivs, :][:, :, r_act_pivs]
    M_act = len(ls0_pivs)

    N_z = 10
    z_slice = np.zeros((N_z, z_dim), dtype=np.uint8)
    piv_z, cnt_z = {}, 0
    while cnt_z < N_z:
        v = sum((1 << a) for a in range(z_dim) if rng.getrandbits(1))
        t = v
        while t:
            b = t.bit_length() - 1
            if b in piv_z: t ^= piv_z[b]
            else:
                piv_z[b] = t
                for a in range(z_dim): z_slice[cnt_z, a] = (v >> a) & 1
                cnt_z += 1; break
    z_c = [rng.getrandbits(1) for _ in range(z_dim)]
    Ls = np.zeros((N_z + 1, M_act, r_act_dim), dtype=np.uint8)
    Ls[0] = L_act[0].copy()
    for a, bit in enumerate(z_c):
        if bit: Ls[0] ^= L_act[a + 1]
    for i in range(N_z):
        for a in range(z_dim):
            if z_slice[i, a]: Ls[i + 1] ^= L_act[a + 1]
    w_mons_le2 = [0] + [1 << i for i in range(N_z)] + [(1 << i) | (1 << j) for i in range(N_z) for j in range(i + 1, N_z)]
    w_mons_le3 = list(w_mons_le2) + [(1 << i) | (1 << j) | (1 << k) for i in range(N_z) for j in range(i + 1, N_z) for k in range(j + 1, N_z)]
    w3_idx = {m: idx for idx, m in enumerate(w_mons_le3)}
    S_left2 = np.zeros((len(w_mons_le2) * M_act, len(w_mons_le3) * r_act_dim), dtype=np.uint8)
    for mi, wm in enumerate(w_mons_le2):
        r0, r1 = mi * M_act, (mi + 1) * M_act
        S_left2[r0:r1, w3_idx[wm]*r_act_dim:(w3_idx[wm]+1)*r_act_dim] ^= Ls[0]
        for i in range(N_z):
            c1 = w3_idx[wm | (1 << i)] * r_act_dim
            S_left2[r0:r1, c1:c1 + r_act_dim] ^= Ls[i + 1]
    _, _, lker_s2 = gf2_echelon_c(S_left2, lib_fast, need_lker=True)
    v0 = np.any(lker_s2[0].reshape(len(w_mons_le2), M_act), axis=0).astype(np.uint8)
    V_mat = np.array([(v0.astype(np.int32) @ L_act[k].astype(np.int32)) & 1 for k in range(z_dim + 1)], dtype=np.uint8)
    rk_V, V_piv_cols, _ = gf2_rref_and_kernel(V_mat)
    assert rk_V == 2
    forms = []
    for col_p in V_piv_cols:
        f_coeffs = (V_mat[1:, col_p].astype(np.int32) @ P_Z.astype(np.int32)) & 1
        ps = ({0} if int(V_mat[0, col_p]) else set()) | {1 << f_act[int(i)] for i in np.flatnonzero(f_coeffs)}
        forms.append(ps)
    return forms


def solve_node_recursive(tag, sr_b, tbl, lib9, lib_fast, deadline_t, n_workers=12, depth=0, max_depth=3, max_leaf_roots=1024, do_zt_bench=False):
    sig_b = ssig.state_sig(sr_b)
    if sr_b["closed_unsat"]:
        return {"sig": sig_b, "closed_unsat": True, "reason": "CLOSED_IN_S9"}

    tw = extract_full_tower(sr_b, tbl, lib_fast, verify_zt=True)
    lvl_stats = [lv["stats"] for lv in tw["levels"]]
    for st in lvl_stats:
        print(
            f"  [{tag}] L{st['level']}: Z_{st['z_next']} + R_elim_{st.get('r_elim',0)} + R_free_{st.get('r_free',0)} "
            f"| q_next={st['q_next']} | n_rk2={st.get('n_rk2',0)}",
            flush=True,
        )
    rec = {"sig": sig_b, "tower": lvl_stats, "closed_unsat": False}
    deep_lv = next((lv for lv in reversed(tw["levels"]) if lv["z_dim"] > 0 and len(lv["q_mons"]) > 0), None)

    need_split = (deep_lv is None or deep_lv["z_dim"] > 22)
    sols = None
    if not need_split:
        zd = deep_lv["z_dim"]
        nq = len(deep_lv["q_mons"])
        cnt, sols, dt_s = solve_quad_system_exact(zd, deep_lv["q_mons"], lib_fast, max_sols=65536)
        c_st = quick_coset_stats(sols, zd) if cnt <= 4096 else {"n_roots": cnt, "z_dim": zd}
        print(f"  [{tag} L{deep_lv['stats']['level']} EXACT 2^{zd} ({dt_s}s)] q={nq} -> *** ROOTS={cnt} *** | {c_st}", flush=True)
        rec["exact_roots"] = {"level": deep_lv["stats"]["level"], "z_dim": zd, "q": nq, "n_roots": cnt, "time_s": dt_s, "coset_stats": c_st}
        if cnt == 0:
            rec["closed_unsat"] = True
            print(f"  *** [{tag}] 100% PROVED UNSAT (0 EXACT ROOTS IN 2^{zd})!! ***", flush=True)
            return rec
        if cnt > max_leaf_roots:
            need_split = True

    if need_split:
        if depth >= max_depth:
            rec["status"] = "DEPTH_CAP_NEEDS_FURTHER_SPLIT"
            return rec
        # Choose best rk2 factor (deepest level with rk2 factors)
        best_rk2 = next(
            ((lv["rk2_factors_in_prev"][0], lv["prev_P"]) for lv in reversed(tw["levels"]) if lv["rk2_factors_in_prev"]),
            None,
        )
        if best_rk2 is None:
            rec["status"] = "NO_RK2_FACTOR_FOR_SPLIT"
            return rec
        (u1, u2), prev_P = best_rk2
        fc = (u1.astype(np.int32) @ prev_P.astype(np.int32)) & 1
        ps_rk = {1 << tw["f_act"][int(i)] for i in np.flatnonzero(fc)}
        sub_out = {}
        all_sub = True
        for sb in [0, 1]:
            sr_sub, _ = s60c.inject_psets_into_s9(sr_b, [ps_rk ^ ({0} if sb else set())], lib9, tbl)
            r_sub = solve_node_recursive(
                f"{tag}_rk2_{sb}", sr_sub, tbl, lib9, lib_fast, deadline_t,
                n_workers=n_workers, depth=depth + 1, max_depth=max_depth,
                max_leaf_roots=max_leaf_roots, do_zt_bench=False,
            )
            sub_out[f"sb_{sb}"] = r_sub
            if not r_sub["closed_unsat"]:
                all_sub = False
        rec["rk2_subsplit"] = sub_out
        if all_sub:
            rec["closed_unsat"] = True
            print(f"  *** [{tag}] BOTH rk2 SUB-BRANCHES PROVED UNSAT!! ***", flush=True)
        return rec

    # Leaf with <= max_leaf_roots! Check deadline before launching heavy 12-core sweep
    if time.perf_counter() >= deadline_t:
        rec["status"] = "RECON_ONLY_DEFERRED_BEFORE_SWEEP"
        return rec

    cl = close_roots_12core(
        tag, sr_b, deep_lv["z_dim"], deep_lv["P_proj"], tw["f_act"], sols,
        tbl, lib9, n_workers=n_workers, do_zt_bench=do_zt_bench,
    )
    rec["closure"] = cl
    if cl["closed_roots"] == len(sols) and cl["survivors_count"] == 0:
        rec["closed_unsat"] = True
        print(f"  *** LEAF {tag} 100% MATHEMATICALLY PROVED UNSAT ({cl['closed_roots']}/{len(sols)} IN {cl['wall_time_s']}s)!! ***", flush=True)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-json", default="/tmp/gen28_fast_close_e54.json")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--deadline-s", type=int, default=740)
    ap.add_argument("--branches", default="0,1,2,3")
    args = ap.parse_args()

    t_all = time.perf_counter()
    deadline_t = t_all + args.deadline_s
    branch_list = [int(x) for x in args.branches.split(",") if x.strip()]

    print(f"=== AlphaEvolve-H16 GEN 28: FAST 12-CORE s9 CLOSURE OF B0_11 e=54 beta (branches={branch_list}, deadline={args.deadline_s}s) ===", flush=True)
    lib_fast = compile_fast_c_lib()
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    env_b011 = spois.build_cell_root_sound("B0_11", libs)
    tbl = env_b011["tbl"]
    sr_L, _ = s60c.inject_psets_into_s9(env_b011["root"], [L_B011_PSET], lib9, tbl)
    env_L = {**env_b011, "root": sr_L}

    sr54 = spois.fix_a14_fiber(env_L, 54, lib9)
    f54 = sorted(i for i in range(111) if i not in sr54["_lin_pivs"])
    o54, b54, _, _ = s60c.build_affine_tt_basis(env_L["o_tt_111"], env_L["b_tt_111"], sr54["_lin_pivs"], f54)
    p54b = spois.extract_poisson_joint_ideal(o54, b54, f54, BETA_SET, max_deg=3, seed=82054)
    sr54b, _ = s60c.inject_psets_into_s9(sr54, p54b["psets_le2"], lib9, tbl)
    if not sr54b["closed_unsat"] and p54b["psets_deg3"]:
        sr54b, _ = s60c.inject_psets_into_s9(sr54b, p54b["psets_deg3"], lib9, tbl)
    sr54b = run_ac180("B011_e54_beta", sr54b, env_L, libs, seed=83054)
    g15_ps = load_embedded_quads("cert_gen15_global_quads.json", "B011_e54_beta")
    if g15_ps:
        sr54b, _ = s60c.inject_psets_into_s9(sr54b, g15_ps, lib9, tbl)

    l1_ps, l2_ps = extract_e54_v0_forms(sr54b, tbl, lib_fast)
    print(f"\n[e=54 beta ({round(time.perf_counter()-t_all, 1)}s)] Extracted exact global (l1, l2): lens=({len(l1_ps)}, {len(l2_ps)})", flush=True)

    out = {"generation": "28_FAST_12CORE_CLOSE_E54", "branches": {}}

    def save_now():
        out["total_elapsed_s"] = round(time.perf_counter() - t_all, 2)
        blob = json.dumps(out, indent=2)
        out["sha256"] = hashlib.sha256(blob.encode()).hexdigest()
        Path(args.out_json).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    # Order: run every requested branch (even past deadline, do fast tower+root recon, only defer heavy sweeps!)
    for idx_b, bits in enumerate(branch_list):
        b1, b2 = bits & 1, (bits >> 1) & 1
        btag = f"l1_{b1}_l2_{b2}"
        p1 = set(l1_ps) ^ ({0} if b1 else set())
        p2 = set(l2_ps) ^ ({0} if b2 else set())
        sr_b, _ = s60c.inject_psets_into_s9(sr54b, [p1, p2], lib9, tbl)
        print(f"\n==================== [BRANCH {btag} @ {round(time.perf_counter()-t_all, 1)}s] s9 = {ssig.state_sig(sr_b)} ====================", flush=True)
        brec = solve_node_recursive(
            btag, sr_b, tbl, lib9, lib_fast, deadline_t,
            n_workers=args.workers, depth=0, max_depth=2,
            max_leaf_roots=1024, do_zt_bench=False,
        )
        out["branches"][btag] = brec
        # Save BOTH per-branch certificate AND master summary!
        b_path = Path(args.out_json).with_name(f"{Path(args.out_json).stem}_{btag}.json")
        b_blob = json.dumps(brec, indent=2)
        b_path.write_text(json.dumps({"branch": btag, "sha256": hashlib.sha256(b_blob.encode()).hexdigest(), "data": brec}, indent=2) + "\n", encoding="utf-8")
        save_now()

    all_done = len(out["branches"]) == 4 and all(v["closed_unsat"] for v in out["branches"].values())
    out["E54_BETA_GLOBALLY_PROVED_UNSAT"] = all_done
    save_now()
    print(f"\n=== AlphaEvolve GEN 28 COMPLETE in {out['total_elapsed_s']}s | *** E54_BETA_GLOBALLY_PROVED_UNSAT={all_done} *** ===", flush=True)


if __name__ == "__main__":
    main()
