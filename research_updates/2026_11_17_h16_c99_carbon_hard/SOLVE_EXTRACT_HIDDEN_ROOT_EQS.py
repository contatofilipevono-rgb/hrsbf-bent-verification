#!/usr/bin/env python3
"""
SOLVE_EXTRACT_HIDDEN_ROOT_EQS.py

Extracts in FULL 111-variable coordinates (with Zero-Trust verification):
  PART 1: Exact hidden GLOBAL LINEAR equation L_b011 = 0 on B0_11_root (dim 110 -> 109),
          its relation chi(e) = L_b011 ^ combo(q0, q1), its exact XL4_base row provenance
          (which quads/cubics combine to give L_b011), and s9 re-test on ALL 36 canonical
          B0_11 reps after injecting L_b011 = 0 into B0_11_root!
  PART 2: Exact hidden GLOBAL QUADRATIC q_b111_new = 0 on B1_11_root (q: 4 -> 5) in ALL
          109 active variables via canonical anchor-block XL4_base reconstruction + overlap ZT
          + 3-random-slice ZT + injection into B1_11_root and B1_11 e=1 S11_E0_0 + DIG16!
  PART 3: Check B0_11 e=54 after injecting L_b011 = 0 into B0_11_root (do the +2 hidden
          quadratics persist or already appear in s9?).
"""

import argparse
import ctypes
import json
import random
import sys
import time
from itertools import combinations
from pathlib import Path
import numpy as np

WORK_DIR = Path(__file__).resolve().parent
TORRE_B111_DIR = WORK_DIR / "b111_torre_inj"
sys.path.insert(0, str(WORK_DIR))

import SOLVE_STEP9_8BRANCH_CUBIC_DROP as s9
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import SOLVE_B111_TORRE_2ADICA as storre
import SOLVE_B111_S11_XL4_PROTO as xl4p
import SOLVE_B000_K1_XL4_33QUARTICS as b000_q33
import SOLVE_B000_K1_PKG11_XL5_CASCADE as pkg11
import SOLVE_B011_ROOT_CHI_THEOREM as rchi


def ptr_i32(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_int))
def ptr_u8(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8))
def ptr_u32(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_uint32))
def ptr_u64(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64))


def s9_row_to_pset(buf, rid, tbl):
    """Extract exact monomial bitmask set from an s9 packed row buffer."""
    n_cw = tbl["n_col_words"]
    n_cols = tbl["n_cols"]
    col_deg = tbl["col_deg"]
    col_v0 = tbl["col_v0"]
    col_v1 = tbl["col_v1"]
    col_v2 = tbl["col_v2"]
    base = rid * n_cw
    ps = set()
    for c in range(n_cols):
        w = c >> 6
        b = c & 63
        if (buf[base + w] >> b) & 1:
            d = col_deg[c]
            if d == 0:
                m = 0
            elif d == 1:
                m = 1 << int(col_v0[c])
            elif d == 2:
                m = (1 << int(col_v0[c])) | (1 << int(col_v1[c]))
            else:
                m = (1 << int(col_v0[c])) | (1 << int(col_v1[c])) | (1 << int(col_v2[c]))
            ps.add(m)
    return ps


def pset_xor(a, b):
    return a ^ b


def pset_max_deg(ps):
    return max((m.bit_count() for m in ps), default=0)


def pset_to_var_list_if_linear(ps):
    c = 1 if 0 in ps else 0
    vs = sorted(m.bit_length() - 1 for m in ps if m != 0)
    return vs, c


def extract_xl4_on_coord_block(sr_st, block_vars, tbl_s9, lib_xl4, deg4_cache):
    """
    Restrict sr_st to the exact coordinate subspace spanned by block_vars (origin = lift(0)),
    run XL4_base, and return (deg4_tbl, pi, pb, n_pivs, by_deg).
    """
    N_s = len(block_vars)
    if N_s not in deg4_cache:
        deg4_cache[N_s] = xl4p.build_deg4_col_tables(N_s)
    deg4_tbl = deg4_cache[N_s]
    N_col, n_cw = deg4_tbl["N_col"], deg4_tbl["n_cw"]
    pt_deg, mul_col = deg4_tbl["pt_deg"], deg4_tbl["mul_col"]

    x_const = b000_q33.lift_free_vec(0, sr_st["_lin_pivs"], True)
    dir_x = [b000_q33.lift_free_vec(1 << v, sr_st["_lin_pivs"], False) for v in block_vars]

    n_q, n_c = len(sr_st["_quad_ids"]), len(sr_st["_cub_ids"])
    all_ids = np.array(list(sr_st["_quad_ids"]) + list(sr_st["_cub_ids"]), dtype=np.int32)
    x_c_bit = np.array([(x_const >> v) & 1 for v in range(111)], dtype=np.uint8)
    x_u_msk = np.array([sum((1 << i) for i in range(N_s) if (dir_x[i] >> v) & 1) for v in range(111)], dtype=np.uint32)
    qc_mat = np.zeros((max(1, len(all_ids)), n_cw), dtype=np.uint64)
    lib_xl4.restrict_s9_rows_deg3_c(
        N_s, N_col, n_cw, deg4_tbl["counts"][0],
        ptr_u32(deg4_tbl["pt_mask"]), ptr_i32(deg4_tbl["pt_deg"]),
        ptr_i32(deg4_tbl["col_of_0"]), ptr_i32(deg4_tbl["col_of_1"]), ptr_i32(deg4_tbl["col_of_2"]),
        tbl_s9["n"], tbl_s9["n_cols"], tbl_s9["n_col_words"],
        tbl_s9["col_deg"], tbl_s9["col_v0"], tbl_s9["col_v1"], tbl_s9["col_v2"],
        ptr_u32(x_u_msk), ptr_u8(x_c_bit),
        len(all_ids), ptr_i32(all_ids), sr_st["_buf"], ptr_u64(qc_mat),
    )
    q_rows = [qc_mat[i] for i in range(n_q)]
    c_rows = [qc_mat[n_q + i] for i in range(n_c)]

    pb = np.zeros((N_col, n_cw), dtype=np.uint64)
    pi = np.full(N_col, -1, dtype=np.int32)
    npv = ctypes.c_int(0)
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

    ins(q_rows)
    uq = [mulr(qr, i) for qr in q_rows for i in range(N_s)]
    ins(uq)
    for i in range(N_s):
        ins([mulr(uq[qi * N_s + i], j) for qi in range(len(q_rows)) for j in range(i + 1, N_s)])
    ins(c_rows)
    for i in range(N_s):
        ins([mulr(cr, i) for cr in c_rows])

    bdeg = {4: 0, 3: 0, 2: 0, 1: 0, 0: 0}
    for col in range(N_col):
        if pi[col] >= 0:
            bdeg[int(pt_deg[col])] += 1
    return deg4_tbl, pi, pb, int(npv.value), bdeg, q_rows


def row_to_global_pset(row_u64, block_vars, deg4_tbl):
    N_col = deg4_tbl["N_col"]
    pt_mask = deg4_tbl["pt_mask"]
    ps = set()
    for col in range(N_col):
        if (int(row_u64[col >> 6]) >> (col & 63)) & 1:
            lm = int(pt_mask[col])
            gm = 0
            tmp = lm
            while tmp:
                lb = tmp & -tmp
                gm |= 1 << block_vars[lb.bit_length() - 1]
                tmp ^= lb
            ps.add(gm)
    return ps


def check_pset_in_random_xl4_slice(tag, sr_st, pset, tbl_s9, lib_xl4, deg4_cache, N_s, seed):
    if N_s not in deg4_cache:
        deg4_cache[N_s] = xl4p.build_deg4_col_tables(N_s)
    deg4_tbl = deg4_cache[N_s]
    N_col, n_cw = deg4_tbl["N_col"], deg4_tbl["n_cw"]
    pt_deg, mul_col = deg4_tbl["pt_deg"], deg4_tbl["mul_col"]

    f_act = sorted(i for i in range(111) if i not in sr_st["_lin_pivs"])
    rng = random.Random(seed)
    x_const = b000_q33.lift_free_vec(sum((1 << v) for v in f_act if rng.getrandbits(1)), sr_st["_lin_pivs"], True)
    dir_x = [b000_q33.lift_free_vec(sum((1 << v) for v in f_act if rng.getrandbits(1)), sr_st["_lin_pivs"], False) for _ in range(N_s)]

    # Build XL4_base
    n_q, n_c = len(sr_st["_quad_ids"]), len(sr_st["_cub_ids"])
    all_ids = np.array(list(sr_st["_quad_ids"]) + list(sr_st["_cub_ids"]), dtype=np.int32)
    x_c_bit = np.array([(x_const >> v) & 1 for v in range(111)], dtype=np.uint8)
    x_u_msk = np.array([sum((1 << i) for i in range(N_s) if (dir_x[i] >> v) & 1) for v in range(111)], dtype=np.uint32)
    qc_mat = np.zeros((max(1, len(all_ids)), n_cw), dtype=np.uint64)
    lib_xl4.restrict_s9_rows_deg3_c(
        N_s, N_col, n_cw, deg4_tbl["counts"][0],
        ptr_u32(deg4_tbl["pt_mask"]), ptr_i32(deg4_tbl["pt_deg"]),
        ptr_i32(deg4_tbl["col_of_0"]), ptr_i32(deg4_tbl["col_of_1"]), ptr_i32(deg4_tbl["col_of_2"]),
        tbl_s9["n"], tbl_s9["n_cols"], tbl_s9["n_col_words"],
        tbl_s9["col_deg"], tbl_s9["col_v0"], tbl_s9["col_v1"], tbl_s9["col_v2"],
        ptr_u32(x_u_msk), ptr_u8(x_c_bit),
        len(all_ids), ptr_i32(all_ids), sr_st["_buf"], ptr_u64(qc_mat),
    )
    q_rows = [qc_mat[i] for i in range(n_q)]
    c_rows = [qc_mat[n_q + i] for i in range(n_c)]

    pb = np.zeros((N_col, n_cw), dtype=np.uint64)
    pi = np.full(N_col, -1, dtype=np.int32)
    npv = ctypes.c_int(0)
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

    ins(q_rows)
    uq = [mulr(qr, i) for qr in q_rows for i in range(N_s)]
    ins(uq)
    for i in range(N_s):
        ins([mulr(uq[qi * N_s + i], j) for qi in range(len(q_rows)) for j in range(i + 1, N_s)])
    ins(c_rows)
    for i in range(N_s):
        ins([mulr(cr, i) for cr in c_rows])

    # Evaluate pset (deg <= 2) on all deg<=2 points of B_4(N_s) and Mobius-transform to ANF row!
    row = np.zeros(n_cw, dtype=np.uint64)
    pt_mask = deg4_tbl["pt_mask"]
    col_of_0 = deg4_tbl["col_of_0"]
    col_of_1 = deg4_tbl["col_of_1"]
    vals = {}
    for col in range(N_col):
        if int(pt_deg[col]) <= 2:
            m = int(pt_mask[col])
            x = x_const
            tmp = m
            while tmp:
                lb = tmp & -tmp
                x ^= dir_x[lb.bit_length() - 1]
                tmp ^= lb
            vals[col] = pkg11.eval_pset_scalar(pset, x)
    v0 = vals[int(col_of_0[0])]
    if v0:
        c0 = int(col_of_0[0])
        row[c0 >> 6] |= np.uint64(1 << (c0 & 63))
    a1 = {}
    for i in range(N_s):
        c1 = int(col_of_1[i])
        a1[i] = vals[c1] ^ v0
        if a1[i]:
            row[c1 >> 6] |= np.uint64(1 << (c1 & 63))
    for col in range(N_col):
        if int(pt_deg[col]) == 2:
            m = int(pt_mask[col])
            i = (m & -m).bit_length() - 1
            j = (m ^ (1 << i)).bit_length() - 1
            a2 = vals[col] ^ v0 ^ a1[i] ^ a1[j]
            if a2:
                row[col >> 6] |= np.uint64(1 << (col & 63))

    # Reduce row against pb/pi
    rvec = row.copy()
    in_span = True
    rem_deg = None
    for col in range(N_col):
        if (int(rvec[col >> 6]) >> (col & 63)) & 1:
            pidx = int(pi[col])
            if pidx < 0:
                in_span = False
                rem_deg = int(pt_deg[col])
                break
            rvec ^= pb[pidx]
    return {"in_xl4_base": in_span, "rem_deg": rem_deg}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    t0 = time.perf_counter()
    spois_libs = spois.compile_c_libs()
    lib9_sp = spois_libs[1]
    lib_xl4 = xl4p.compile_xl4_kernel("extract_root_xl4")
    deg4_cache = {}
    results = {}

    # =========================================================================
    # PART 1: EXACT HIDDEN GLOBAL LINEAR L_b011 ON B0_11_ROOT + ALL 36 REPS IN s9
    # =========================================================================
    print("\n==================== PART 1: EXTRACT L_b011 ON B0_11_ROOT ====================", flush=True)
    env_b011 = spois.build_cell_root_sound("B0_11", spois_libs)
    tbl_sp = env_b011["tbl"]
    sr_root = env_b011["root"]
    e_masks = rchi.build_exact_e_forms(env_b011)
    chi_poly = [[0, 2], [1, 3], [4, 6], [3]]
    ps_chi = pkg11.expand_compact_cubic_to_pset(e_masks, chi_poly, sr_root["_lin_pivs"])

    q_psets = [s9_row_to_pset(sr_root["_buf"], rid, tbl_sp) for rid in sr_root["_quad_ids"]]
    print(f"  [B0_11_ROOT] n_q={len(q_psets)} | len(q0)={len(q_psets[0])}, len(q1)={len(q_psets[1])}, len(ps_chi)={len(ps_chi)}", flush=True)

    # Check ALL 4 combinations ps_chi ^ a0*q0 ^ a1*q1 for deg <= 1!
    L_b011 = None
    combo_hit = None
    for a0 in (0, 1):
        for a1 in (0, 1):
            ps = set(ps_chi)
            if a0:
                ps = pset_xor(ps, q_psets[0])
            if a1:
                ps = pset_xor(ps, q_psets[1])
            md = pset_max_deg(ps)
            print(f"    combo (a0={a0}, a1={a1}): max_deg={md}, n_terms={len(ps)}", flush=True)
            if md <= 1:
                L_b011 = ps
                combo_hit = (a0, a1)

    assert L_b011 is not None, "Expected chi(e) ^ combo(q0, q1) to be linear!"
    L_vars, L_const = pset_to_var_list_if_linear(L_b011)
    print(f"  [EXACT GLOBAL LINEAR L_b011] combo(q0,q1)={combo_hit} | const={L_const} | n_vars={len(L_vars)} | vars={L_vars}", flush=True)

    # Verify L_b011 is in XL4_base(B0_11_root) on 3 fresh random slices!
    zt_L = [check_pset_in_random_xl4_slice(f"L_ZT_{i}", sr_root, L_b011, tbl_sp, lib_xl4, deg4_cache, 28, 91000 + i) for i in range(3)]
    print(f"  [ZT L_b011 IN XL4_base(B0_11_root)] {zt_L}", flush=True)
    assert all(z["in_xl4_base"] for z in zt_L), "ZT FAIL for L_b011!"

    # Also check what L_b011 corresponds to in 116-orbit coordinates & K_MASK!
    L_111_mask = sum(1 << v for v in L_vars)
    # Inject L_b011 = 0 into B0_11_root and test ALL 36 canonical reps in s9!
    sr_root_L, _ = s60c.inject_psets_into_s9(sr_root, [L_b011], lib9_sp, tbl_sp)
    print(f"  [B0_11_ROOT + L_b011=0] closed={sr_root_L['closed_unsat']}, dim={111-len(sr_root_L['_lin_pivs'])}, q={len(sr_root_L['_quad_ids'])}, c={len(sr_root_L['_cub_ids'])}", flush=True)

    canon36 = [1, 2, 3, 5, 8, 9, 11, 13, 15, 19, 21, 22, 23, 27, 29, 31, 33, 34, 35, 37, 40, 41, 43, 45, 47, 51, 53, 54, 55, 59, 61, 63, 87, 93, 119, 125]
    env_b011_L = dict(env_b011)
    env_b011_L["root"] = sr_root_L
    s9_closed_after_L = []
    s9_open_after_L = {}
    for e_val in canon36:
        sr_e = spois.fix_a14_fiber(env_b011_L, e_val, lib9_sp)
        if sr_e["closed_unsat"]:
            s9_closed_after_L.append(e_val)
        else:
            s9_open_after_L[str(e_val)] = {"dim": 111 - len(sr_e["_lin_pivs"]), "q": len(sr_e["_quad_ids"]), "c": len(sr_e["_cub_ids"])}
    print(f"  [ALL 36 CANONICAL REPS IN s9 AFTER L_b011=0] CLOSED={len(s9_closed_after_L)}/36: {s9_closed_after_L}", flush=True)
    print(f"  [OPEN AFTER L_b011=0] {len(s9_open_after_L)}/36: { {k: (v['dim'], v['q'], v['c']) for k, v in s9_open_after_L.items()} }", flush=True)

    results["part1_L_b011"] = {
        "combo_q0_q1": combo_hit,
        "L_const": L_const,
        "L_vars_111": L_vars,
        "zt_xl4_root": zt_L,
        "root_after_L": {"dim": 111 - len(sr_root_L["_lin_pivs"]), "q": len(sr_root_L["_quad_ids"]), "c": len(sr_root_L["_cub_ids"])},
        "s9_closed_of_36": s9_closed_after_L,
        "s9_open_of_36": s9_open_after_L,
    }

    # Check PART 3 quickly right here: B0_11 e=54 after L_b011 = 0!
    sr_54_L = spois.fix_a14_fiber(env_b011_L, 54, lib9_sp)
    r54_L = rchi.eval_root_xl4_and_check_polys("B011_e54_AFTER_L", sr_54_L, tbl_sp, lib_xl4, deg4_cache, 28, 92054)
    results["part3_e54_after_L"] = r54_L

    # =========================================================================
    # PART 2: EXTRACT HIDDEN GLOBAL QUADRATIC q_b111_new ON B1_11_ROOT (q: 4 -> 5)
    # =========================================================================
    print("\n==================== PART 2: EXTRACT q_b111_new ON B1_11_ROOT ====================", flush=True)
    env_b111 = spois.build_cell_root_sound("B1_11", spois_libs)
    tbl_b111 = env_b111["tbl"]
    sr_b111_root = env_b111["root"]
    f_act_b111 = sorted(i for i in range(111) if i not in sr_b111_root["_lin_pivs"])
    q4_psets = [s9_row_to_pset(sr_b111_root["_buf"], rid, tbl_b111) for rid in sr_b111_root["_quad_ids"]]
    print(f"  [B1_11_ROOT] dim={len(f_act_b111)}, n_q={len(q4_psets)}, q_lens={[len(p) for p in q4_psets]}", flush=True)

    # Pick 4 degree-2 anchor monomials where the 4x4 matrix of q4_psets is invertible!
    all_deg2_mons = sorted({m for p in q4_psets for m in p if m.bit_count() == 2})
    anc_mons = []
    piv_cols = {}
    for m in all_deg2_mons:
        col_vec = sum(((1 if m in q4_psets[r] else 0) << r) for r in range(4))
        v = col_vec
        while v:
            b = v.bit_length() - 1
            if b in piv_cols:
                v ^= piv_cols[b]
            else:
                piv_cols[b] = v
                anc_mons.append(m)
                break
        if len(anc_mons) == 4:
            break
    assert len(anc_mons) == 4
    anc_vars = sorted({v for m in anc_mons for v in range(111) if (m >> v) & 1})
    rem_vars = [v for v in f_act_b111 if v not in anc_vars]
    print(f"  [ANCHORS] 4 mons using {len(anc_vars)} anchor vars: {anc_vars} | rem_vars={len(rem_vars)}", flush=True)

    # Partition rem_vars into chunks so |anc_vars| + |C_i| + |C_j| <= 28
    max_chunk = (28 - len(anc_vars)) // 2
    chunks = [rem_vars[i:i + max_chunk] for i in range(0, len(rem_vars), max_chunk)]
    print(f"  [CHUNKS] {len(chunks)} chunks of max size {max_chunk} -> {len(chunks)*(len(chunks)-1)//2} pairs", flush=True)

    # Pre-invert 4x4 matrix of q4_psets on anc_mons so we can canonically zero out anc_mons!
    M4 = np.array([[1 if anc_mons[c] in q4_psets[r] else 0 for c in range(4)] for r in range(4)], dtype=np.uint8)
    M4_inv = rchi.gf2_inv(M4)  # M4_inv @ M4 = I -> row i of M4_inv is combo of q4_psets with 1 ONLY on anc_mons[i]
    q4_canon = []
    for i in range(4):
        ps = set()
        for r in range(4):
            if M4_inv[i, r]:
                ps = pset_xor(ps, q4_psets[r])
        q4_canon.append(ps)
    for i in range(4):
        for j in range(4):
            assert (anc_mons[j] in q4_canon[i]) == (i == j)

    def canonicalize_deg2_pset(ps, block_vars_set):
        out = set(ps)
        for i in range(4):
            if anc_mons[i] in out:
                # Add q4_canon[i] restricted to block_vars_set!
                q_res = {m for m in q4_canon[i] if all(((m >> v) & 1) == 0 or (v in block_vars_set) for v in range(111))}
                out = pset_xor(out, q_res)
        return out

    # Reconstruct global q_b111_new across all chunk pairs!
    mon_votes = {}  # global_mon -> set of observed values {0, 1}
    n_blocks_5 = 0
    n_blocks_4 = 0
    n_blocks_other = 0
    t_rec = time.perf_counter()
    for ci, cj in combinations(range(len(chunks)), 2):
        bvars = sorted(anc_vars + chunks[ci] + chunks[cj])
        bset = set(bvars)
        d4t, pi, pb, rk, bdeg, q_rows_b = extract_xl4_on_coord_block(sr_b111_root, bvars, tbl_b111, lib_xl4, deg4_cache)
        # Extract all deg<=2 pivot rows from XL4_base
        deg2_rows = [pb[int(pi[col])] for col in range(d4t["N_col"]) if pi[col] >= 0 and int(d4t["pt_deg"][col]) <= 2]
        # Canonicalize every deg<=2 row by zeroing out anc_mons using q4_canon restricted to bset!
        # Wait: linear combinations of deg2_rows modulo span(q_rows_b):
        # Just eliminate the 4 anchor monomials from ALL deg2_rows! The non-zero rows that remain MUST span Q|_B!
        canon_nz = []
        for r_u64 in deg2_rows:
            ps_g = row_to_global_pset(r_u64, bvars, d4t)
            ps_c = canonicalize_deg2_pset(ps_g, bset)
            if ps_c:
                canon_nz.append(ps_c)
        # Deduplicate canon_nz (should be 0 or 1 unique polynomial!)
        uniq = []
        for ps_c in canon_nz:
            # Check if ps_c is already in span(uniq)
            cur = set(ps_c)
            for u in uniq:
                lead = max(u)
                if lead in cur:
                    cur = pset_xor(cur, u)
            if cur:
                uniq.append(cur)
        if len(uniq) == 0:
            n_blocks_4 += 1
            cand_ps = set()
        elif len(uniq) == 1:
            n_blocks_5 += 1
            cand_ps = uniq[0]
        else:
            n_blocks_other += 1
            print(f"    [WARN block ({ci},{cj})] len(uniq)={len(uniq)}, bdeg={bdeg}", flush=True)
            continue

        # Record votes for EVERY monomial of deg <= 2 supported in bvars (excluding anc_mons)
        for m in [0] + [1 << v for v in bvars] + [(1 << u) | (1 << v) for u, v in combinations(bvars, 2)]:
            if m in anc_mons:
                continue
            val = 1 if m in cand_ps else 0
            if m not in mon_votes:
                mon_votes[m] = {val}
            else:
                mon_votes[m].add(val)

    conflicts = [m for m, vs in mon_votes.items() if len(vs) > 1]
    q_b111_new = {m for m, vs in mon_votes.items() if vs == {1}}
    print(f"  [RECONSTRUCT q_b111_new ({time.perf_counter()-t_rec:.1f}s)] blocks: 1-new={n_blocks_5}, 0-new={n_blocks_4}, multi={n_blocks_other} | conflicts={len(conflicts)} | n_terms={len(q_b111_new)} | max_deg={pset_max_deg(q_b111_new)}", flush=True)

    zt_q111 = [check_pset_in_random_xl4_slice(f"Q111_ZT_{i}", sr_b111_root, q_b111_new, tbl_b111, lib_xl4, deg4_cache, 28, 93000 + i) for i in range(3)]
    zt_q111_neg = check_pset_in_random_xl4_slice("Q111_NEG", sr_b111_root, pset_xor(q_b111_new, {0}), tbl_b111, lib_xl4, deg4_cache, 28, 93000)
    print(f"  [ZT q_b111_new IN XL4_base(B1_11_root)] pos={zt_q111} | neg(+1)={zt_q111_neg}", flush=True)

    # Inject q_b111_new into B1_11_root AND into B1_11 e=1 S11_E0_0 + DIG16 in s9!
    sr_b111_root_q5, _ = s60c.inject_psets_into_s9(sr_b111_root, [q_b111_new], lib9_sp, tbl_b111)
    sig_r_after = {"closed": sr_b111_root_q5["closed_unsat"], "dim": 111 - len(sr_b111_root_q5["_lin_pivs"]), "q": len(sr_b111_root_q5["_quad_ids"]), "c": len(sr_b111_root_q5["_cub_ids"])}
    print(f"  [B1_11_ROOT + q_b111_new IN s9] {sig_r_after}", flush=True)

    lib_exp = ssig.compile_compact_expander()
    sr_base_b111, sr_pkg5 = storre.build_pkg5_sig_post_ac180("S11_E0_0", env_b111, spois_libs, lib_exp)
    f_act_s11 = set(i for i in range(111) if i not in sr_base_b111["_lin_pivs"])
    ps_univ, _, _ = storre.load_digito_psets(TORRE_B111_DIR / "inj_b111_e1_digito_universal.json", f_act_s11)
    ps_dig, _, _ = storre.load_digito_psets(TORRE_B111_DIR / "inj_b111_e1_s11_e0+0_digito.json", f_act_s11)
    sr_s11, _ = s60c.inject_psets_into_s9(sr_pkg5, ps_dig + ps_univ, lib9_sp, tbl_b111)
    sig_s11_before = {"dim": 111 - len(sr_s11["_lin_pivs"]), "q": len(sr_s11["_quad_ids"]), "c": len(sr_s11["_cub_ids"])}
    # Reduce q_b111_new mod sr_s11["_lin_pivs"] before injecting into sr_s11
    q_b111_s11 = set()
    for m in q_b111_new:
        vs = [v for v in range(111) if (m >> v) & 1]
        cur = {0}
        for v in vs:
            if v in sr_s11["_lin_pivs"]:
                pm, pc = sr_s11["_lin_pivs"][v]
                pm_other = pm ^ (1 << v)
                terms = ([0] if pc else []) + [1 << u for u in range(111) if (pm_other >> u) & 1]
            else:
                terms = [1 << v]
            nxt = set()
            for a in cur:
                for b in terms:
                    ab = a | b
                    if ab in nxt: nxt.remove(ab)
                    else: nxt.add(ab)
            cur = nxt
        q_b111_s11 = pset_xor(q_b111_s11, cur)
    sr_s11_after, _ = s60c.inject_psets_into_s9(sr_s11, [q_b111_s11], lib9_sp, tbl_b111)
    sig_s11_after = {"closed": sr_s11_after["closed_unsat"], "dim": 111 - len(sr_s11_after["_lin_pivs"]), "q": len(sr_s11_after["_quad_ids"]), "c": len(sr_s11_after["_cub_ids"])}
    print(f"  [B1_11 S11_E0_0+DIG16 + q_b111_new IN s9] before={sig_s11_before} -> after={sig_s11_after}", flush=True)

    # Save q_b111_new as list of variable tuples!
    q_b111_terms = [sorted(v for v in range(111) if (m >> v) & 1) for m in sorted(q_b111_new)]
    results["part2_q_b111_new"] = {
        "n_blocks_1new": n_blocks_5, "n_blocks_0new": n_blocks_4, "n_blocks_multi": n_blocks_other,
        "conflicts": len(conflicts),
        "n_terms": len(q_b111_new),
        "max_deg": pset_max_deg(q_b111_new),
        "terms_111": q_b111_terms,
        "zt_pos": zt_q111, "zt_neg": zt_q111_neg,
        "b111_root_after": sig_r_after,
        "b111_s11_before": sig_s11_before,
        "b111_s11_after": sig_s11_after,
    }

    results["elapsed_s"] = round(time.perf_counter() - t0, 2)
    Path(args.out).write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"\n[ALL DONE] Saved {args.out} in {results['elapsed_s']}s", flush=True)


if __name__ == "__main__":
    main()
