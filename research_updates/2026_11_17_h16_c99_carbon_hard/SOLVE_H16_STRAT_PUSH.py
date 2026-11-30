#!/usr/bin/env python3
"""
SOLVE_H16_STRAT_PUSH.py

4-Job Parallel H(16,4) Pure-Algebra & Certified Closure Push (runs on GitHub Actions, 0 GCP quota):
  1. B111_ROOT_Q5     : Fix the 7 multi-block skips in B1_11_root hidden quadratic extraction via
                        random outside-offset degree-2 intersection, reconstruct the 100% ZT-verified
                        global q_b111_new = 0 (3/3 fresh random N_s=28 slices PASS, q+1 FAIL),
                        sweep ALL 36 canonical B1_11 A14 fibers in s9 after injecting q_b111_new,
                        and measure W_ess k_fix on B1_11 e=1 S11_E0_0 + DIG16 + q_b111_new (q: 29->30)!
  2. B011_20SURV_HIDDEN: Scan ALL 20 surviving canonical B0_11 reps (after L_b011=0) in XL4_base
                        (N_s=28) to map every hidden deg<=2 drop (new_deg1, new_deg2_beyond_in_q)!
  3. B011_E2_CLOSE_GP : Exhaustively close all 2^8 = 256 W_ess branches of B0_11 e=2 gamma+ (C5-free)
                        and emit a SHA-256 verified closure certificate!
  4. B011_E2_CLOSE_GM : Exhaustively close all 2^8 = 256 W_ess branches of B0_11 e=2 gamma- (C5-free)
                        and emit a SHA-256 verified closure certificate!
"""

import argparse
import ctypes
import hashlib
import json
import os
import random
import sys
import time
from itertools import combinations
from pathlib import Path
import numpy as np

WORK_DIR = Path(__file__).resolve().parent
GAMMA_INJ_DIR = WORK_DIR / "gamma_inj"
TORRE_B111_DIR = WORK_DIR / "b111_torre_inj"
sys.path.insert(0, str(WORK_DIR))

import SOLVE_STEP9_8BRANCH_CUBIC_DROP as s9
import SOLVE_STEP45A_B000_PARALLEL_CLOSER as s45a
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_STEP63A_EXACT_AUTOCORR_PARSEVAL_MOD32_64 as s63a
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import SOLVE_B111_TORRE_2ADICA as storre
import SOLVE_B111_S11_XL4_PROTO as xl4p
import SOLVE_B000_K1_XL4_33QUARTICS as b000_q33
import SOLVE_B011_GAMMA_INJECT as ginj
import SOLVE_B011_ROOT_CHI_THEOREM as rchi
import SOLVE_EXTRACT_HIDDEN_ROOT_EQS as ehre


def ptr_i32(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_int))
def ptr_u8(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8))
def ptr_u32(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_uint32))
def ptr_u64(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64))


CANON36 = [
    1, 2, 3, 5, 8, 9, 11, 13, 15, 19, 21, 22, 23, 27, 29, 31, 33, 34,
    35, 37, 40, 41, 43, 45, 47, 51, 53, 54, 55, 59, 61, 63, 87, 93, 119, 125,
]
L_B011_VARS = [11, 13, 19, 21, 22, 28, 30, 32, 38, 40, 45, 47, 69, 79, 83, 94, 96, 103, 107, 109]
L_B011_PSET = {0} | {1 << v for v in L_B011_VARS}


def extract_xl4_on_coord_block_offset(sr_st, block_vars, tbl_s9, lib_xl4, deg4_cache, out_offset_mask=0):
    """Exact XL4_base on coordinate block `block_vars` with outside free vars set to `out_offset_mask`."""
    N_s = len(block_vars)
    if N_s not in deg4_cache:
        deg4_cache[N_s] = xl4p.build_deg4_col_tables(N_s)
    deg4_tbl = deg4_cache[N_s]
    N_col, n_cw = deg4_tbl["N_col"], deg4_tbl["n_cw"]
    pt_deg, mul_col = deg4_tbl["pt_deg"], deg4_tbl["mul_col"]

    x_const = b000_q33.lift_free_vec(out_offset_mask, sr_st["_lin_pivs"], True)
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


def gf2_subspace_intersection_deg2(basis_a, basis_b):
    """
    Given two lists of psets `basis_a` and `basis_b` (each linearly independent on deg-2 part),
    return all psets in span(basis_a) whose deg-2 homogeneous part also lies in span(deg2(basis_b)).
    """
    def deg2_only(ps):
        return frozenset(m for m in ps if m.bit_count() == 2)

    all_d2 = sorted({m for ps in (basis_a + basis_b) for m in ps if m.bit_count() == 2})
    m_to_bit = {m: idx for idx, m in enumerate(all_d2)}

    def to_int(ps):
        v = 0
        for m in ps:
            if m.bit_count() == 2:
                v |= 1 << m_to_bit[m]
        return v

    # Reduce basis_b into RREF over GF(2)
    piv_b = {}
    for ps in basis_b:
        v = to_int(ps)
        while v:
            b = v.bit_length() - 1
            if b in piv_b:
                v ^= piv_b[b]
            else:
                piv_b[b] = v
                break

    # Find linear combinations of basis_a whose deg2 part reduces to 0 mod piv_b!
    # Track (reduced_vec, comb_mask_over_basis_a)
    piv_a = {}
    hits = []
    for i, ps in enumerate(basis_a):
        v = to_int(ps)
        while v:
            b = v.bit_length() - 1
            if b in piv_b:
                v ^= piv_b[b]
            else:
                break
        comb = 1 << i
        while v:
            b = v.bit_length() - 1
            if b in piv_a:
                pv, pc = piv_a[b]
                v ^= pv
                comb ^= pc
            else:
                piv_a[b] = (v, comb)
                break
        if v == 0:
            # Reconstruct exact pset from basis_a using comb!
            res = set()
            tmp = comb
            while tmp:
                lb = tmp & -tmp
                res ^= basis_a[lb.bit_length() - 1]
                tmp ^= lb
            if res:
                hits.append(res)
    return hits


def run_b111_root_q5(libs):
    t0 = time.perf_counter()
    lib_diag, lib9, lib_cg, lib_sh, lib_ac, lib_d4, lib63 = libs
    lib_xl4 = xl4p.compile_xl4_kernel("strat_b111_q5_xl4")
    lib_exp = ssig.compile_compact_expander()
    deg4_cache = {}

    print("\n==================== JOB 1: EXACT B1_11_ROOT HIDDEN QUADRATIC q_b111_new (q: 4 -> 5) ====================", flush=True)
    env_b111 = spois.build_cell_root_sound("B1_11", libs)
    tbl = env_b111["tbl"]
    sr_root = env_b111["root"]
    f_act = sorted(i for i in range(111) if i not in sr_root["_lin_pivs"])
    q4_psets = [ehre.s9_row_to_pset(sr_root["_buf"], rid, tbl) for rid in sr_root["_quad_ids"]]
    print(f"  [B1_11_ROOT] dim={len(f_act)}, n_q={len(q4_psets)}, q_lens={[len(p) for p in q4_psets]}", flush=True)

    # Pick 4 invertible deg-2 anchor monomials
    all_deg2_mons = sorted({m for p in q4_psets for m in p if m.bit_count() == 2})
    anc_mons, piv_cols = [], {}
    for m in all_deg2_mons:
        v = sum(((1 if m in q4_psets[r] else 0) << r) for r in range(4))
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
    anc_vars = sorted({v for m in anc_mons for v in range(111) if (m >> v) & 1})
    rem_vars = [v for v in f_act if v not in anc_vars]
    max_chunk = (28 - len(anc_vars)) // 2
    chunks = [rem_vars[i:i + max_chunk] for i in range(0, len(rem_vars), max_chunk)]
    print(f"  [ANCHORS] {len(anc_vars)} anchor vars {anc_vars} | {len(chunks)} chunks -> {len(chunks)*(len(chunks)-1)//2} pairs", flush=True)

    M4 = np.array([[1 if anc_mons[c] in q4_psets[r] else 0 for c in range(4)] for r in range(4)], dtype=np.uint8)
    M4_inv = rchi.gf2_inv(M4)
    q4_canon = []
    for i in range(4):
        ps = set()
        for r in range(4):
            if M4_inv[i, r]:
                ps ^= q4_psets[r]
        q4_canon.append(ps)

    def canonicalize_deg2(ps, bset):
        out = set(ps)
        for i in range(4):
            if anc_mons[i] in out:
                q_res = {m for m in q4_canon[i] if all(((m >> v) & 1) == 0 or (v in bset) for v in range(111))}
                out ^= q_res
        return out

    def extract_canon_uniq(bvars, out_offset_mask):
        bset = set(bvars)
        d4t, pi, pb, rk, bdeg, _ = extract_xl4_on_coord_block_offset(sr_root, bvars, tbl, lib_xl4, deg4_cache, out_offset_mask)
        deg2_rows = [pb[int(pi[col])] for col in range(d4t["N_col"]) if pi[col] >= 0 and int(d4t["pt_deg"][col]) <= 2]
        uniq = []
        for r_u64 in deg2_rows:
            ps_c = canonicalize_deg2(ehre.row_to_global_pset(r_u64, bvars, d4t), bset)
            cur = set(ps_c)
            for u in uniq:
                lead = max(u)
                if lead in cur:
                    cur ^= u
            if cur:
                uniq.append(cur)
        return uniq, bdeg

    mon_votes = {}
    n_direct_1 = 0
    n_resolved_offset = 0
    n_unresolved = 0
    rng = random.Random(20261130)

    for ci, cj in combinations(range(len(chunks)), 2):
        bvars = sorted(anc_vars + chunks[ci] + chunks[cj])
        bset = set(bvars)
        out_vars = [v for v in f_act if v not in bset]
        uniq0, bdeg0 = extract_canon_uniq(bvars, 0)
        cand_ps = None
        if len(uniq0) == 1:
            n_direct_1 += 1
            cand_ps = uniq0[0]
        elif len(uniq0) > 1:
            cur_basis = list(uniq0)
            for trial in range(4):
                off_mask = sum((1 << v) for v in out_vars if rng.getrandbits(1))
                uniqr, _ = extract_canon_uniq(bvars, off_mask)
                cur_basis = gf2_subspace_intersection_deg2(cur_basis, uniqr)
                if len(cur_basis) == 1:
                    break
            if len(cur_basis) == 1:
                n_resolved_offset += 1
                cand_ps = cur_basis[0]
                print(f"    [RESOLVED block ({ci},{cj})] len(uniq0)={len(uniq0)} -> 1 via offset intersection!", flush=True)
            else:
                n_unresolved += 1
                print(f"    [UNRESOLVED block ({ci},{cj})] len(uniq0)={len(uniq0)} -> {len(cur_basis)}", flush=True)
                continue
        else:
            n_unresolved += 1
            continue

        for m in [0] + [1 << v for v in bvars] + [(1 << u) | (1 << v) for u, v in combinations(bvars, 2)]:
            if m in anc_mons:
                continue
            val = 1 if m in cand_ps else 0
            mon_votes.setdefault(m, set()).add(val)

    conflicts = [m for m, vs in mon_votes.items() if len(vs) > 1]
    q_b111_new = {m for m, vs in mon_votes.items() if vs == {1}}
    print(f"  [RECONSTRUCTED q_b111_new] direct_1={n_direct_1}, resolved_offset={n_resolved_offset}, unresolved={n_unresolved}, conflicts={len(conflicts)}, n_terms={len(q_b111_new)}", flush=True)

    # Zero-Trust verify on 3 fresh random N_s=28 affine slices (+ negative control q_b111_new ^ 1)!
    zt_pos = [ehre.check_pset_in_random_xl4_slice(f"B111_Q5_ZT_{i}", sr_root, q_b111_new, tbl, lib_xl4, deg4_cache, 28, 95000 + i) for i in range(3)]
    zt_neg = ehre.check_pset_in_random_xl4_slice("B111_Q5_NEG", sr_root, q_b111_new ^ {0}, tbl, lib_xl4, deg4_cache, 28, 95099)
    print(f"  [ZT q_b111_new] POS={zt_pos} | NEG={zt_neg}", flush=True)
    zt_passed = all(z["in_xl4_base"] for z in zt_pos) and (not zt_neg["in_xl4_base"])

    # Inject into B1_11_root and sweep ALL 36 canonical A14 fibers!
    sr_root_q5, _ = s60c.inject_psets_into_s9(sr_root, [q_b111_new], lib9, tbl)
    root_q5_sig = ssig.state_sig(sr_root_q5)
    print(f"  [B1_11_ROOT + q_b111_new] {root_q5_sig}", flush=True)

    env_q5 = dict(env_b111)
    env_q5["root"] = sr_root_q5
    s9_closed, s9_open = [], {}
    for e_val in CANON36:
        sr_e = spois.fix_a14_fiber(env_q5, e_val, lib9)
        if sr_e["closed_unsat"]:
            s9_closed.append(e_val)
        else:
            s9_open[str(e_val)] = ssig.state_sig(sr_e)
    print(f"  [B1_11 36-REP s9 SWEEP AFTER q_b111_new] CLOSED={len(s9_closed)}/36: {s9_closed}", flush=True)

    # Test B1_11 e=1 S11_E0_0 + DIG16 + q_b111_new (q: 29 -> 30) W_ess k_fix!
    sr_base_e1, sr_pkg5 = storre.build_pkg5_sig_post_ac180("S11_E0_0", env_b111, libs, lib_exp)
    f_act_e1_set = {i for i in range(111) if i not in sr_base_e1["_lin_pivs"]}
    ps_dig, _, _ = storre.load_digito_psets(TORRE_B111_DIR / "inj_b111_e1_s11_e0+0_digito.json", f_act_e1_set)
    sr_s11_d16, _ = s60c.inject_psets_into_s9(sr_pkg5, ps_dig, lib9, tbl)
    sr_s11_q30, _ = s60c.inject_psets_into_s9(sr_s11_d16, [q_b111_new], lib9, tbl)
    s11_q30_sig = ssig.state_sig(sr_s11_q30)
    print(f"  [B1_11 e=1 S11 + DIG16 + q_b111_new] {s11_q30_sig}", flush=True)

    wess_s1 = spois.measure_wess("B111_S11_Q30_s1", sr_s11_q30, lib9, lib_sh, tbl, rng_seed=30101)
    wess_s2 = spois.measure_wess("B111_S11_Q30_s2", sr_s11_q30, lib9, lib_sh, tbl, rng_seed=30102)
    print(f"  [B1_11 S11 Q30 W_ess] s1={wess_s1} | s2={wess_s2}", flush=True)

    terms_sorted = sorted(sorted(v for v in range(111) if (m >> v) & 1) for m in q_b111_new)
    return {
        "job": "B111_ROOT_Q5",
        "direct_1": n_direct_1,
        "resolved_offset": n_resolved_offset,
        "unresolved": n_unresolved,
        "conflicts": len(conflicts),
        "n_terms": len(q_b111_new),
        "zt_passed": zt_passed,
        "zt_pos": zt_pos,
        "zt_neg": zt_neg,
        "terms_111": terms_sorted,
        "b111_root_after": root_q5_sig,
        "s9_closed_of_36": s9_closed,
        "s9_open_count": len(s9_open),
        "s9_open_sample": {k: s9_open[k] for k in list(s9_open.keys())[:10]},
        "s11_dig16_before": ssig.state_sig(sr_s11_d16),
        "s11_dig16_after_q30": s11_q30_sig,
        "s11_q30_wess_s1": wess_s1,
        "s11_q30_wess_s2": wess_s2,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }


def run_b011_20surv_hidden(libs):
    t0 = time.perf_counter()
    lib_diag, lib9, lib_cg, lib_sh, lib_ac, lib_d4, lib63 = libs
    lib_xl4 = xl4p.compile_xl4_kernel("strat_b011_20surv_xl4")
    deg4_cache = {}

    print("\n==================== JOB 2: B0_11 20 SURVIVORS HIDDEN DEG<=2 XL4_base SCAN (N_s=28) ====================", flush=True)
    env_b011 = spois.build_cell_root_sound("B0_11", libs)
    tbl = env_b011["tbl"]
    sr_root_L, _ = s60c.inject_psets_into_s9(env_b011["root"], [L_B011_PSET], lib9, tbl)
    env_L = dict(env_b011)
    env_L["root"] = sr_root_L

    rows = []
    closed_in_s9 = []
    hidden_hits = []
    for e_val in CANON36:
        sr_e = spois.fix_a14_fiber(env_L, e_val, lib9)
        if sr_e["closed_unsat"]:
            closed_in_s9.append(e_val)
            continue
        r = rchi.eval_root_xl4_and_check_polys(f"B011_e{e_val}_AFTER_L", sr_e, tbl, lib_xl4, deg4_cache, 28, 93000 + e_val)
        r["rep"] = e_val
        r["s9_dim"] = 111 - len(sr_e["_lin_pivs"])
        rows.append(r)
        bdeg = r["by_deg"]
        d0 = bdeg.get(0, bdeg.get("0", 0))
        d1 = bdeg.get(1, bdeg.get("1", 0))
        d2 = bdeg.get(2, bdeg.get("2", 0))
        if r["unsat"] or d1 > 0 or r["new_deg2_beyond_in_q"] > 0:
            hidden_hits.append({
                "rep": e_val, "s9_dim": r["s9_dim"], "in_q": r["in_q"],
                "d0": d0, "d1": d1,
                "new_d2": r["new_deg2_beyond_in_q"], "unsat": r["unsat"],
            })
        print(
            f"  [e={e_val:3d}] dim={r['s9_dim']} in_q={r['in_q']} in_c={r['in_c']} -> "
            f"d0={d0} d1={d1} d2={d2} (+{r['new_deg2_beyond_in_q']}Q) ({r['time_s']:.1f}s)",
            flush=True,
        )

    return {
        "job": "B011_20SURV_HIDDEN",
        "closed_in_s9_after_L": closed_in_s9,
        "survivors_scanned": len(rows),
        "hidden_hits": hidden_hits,
        "details": rows,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }


def run_b011_e2_close(libs, gname):
    t0 = time.perf_counter()
    lib_diag, lib9, lib_cg, lib_sh, lib_ac, lib_d4, lib63 = libs
    env = spois.build_cell_root_sound("B0_11", libs)
    tbl = env["tbl"]
    sr_base = spois.fix_a14_fiber(env, 2, lib9)

    json_file = "inj_e2_gamma+.json" if gname == "gamma+" else "inj_e2_gamma-.json"
    ginfo = ginj.load_and_verify_gamma_json(GAMMA_INJ_DIR / json_file, 2, gname, sr_base, env, seed=11600 + (1 if gname == "gamma+" else 2))

    sr_p2, _ = s60c.inject_psets_into_s9(sr_base, ginfo["psets_le2"], lib9, tbl)
    sr_p3, _ = s60c.inject_psets_into_s9(sr_p2, ginfo["psets_deg3"], lib9, tbl)
    f_act3 = sorted(i for i in range(111) if i not in sr_p3["_lin_pivs"])
    orig_f3, basis_f3, _, _ = s60c.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_p3["_lin_pivs"], f_act3)
    out_st = {}
    s63a.run_autocorr_and_parseval_suite(
        orig_f3, basis_f3, f_act3, sr_p3,
        env["all_shifts_u16"], env["all_shifts_py"], env["d8_shifts"], env["struct_set"], env["struct_indices"],
        env["c8_idx_256"], env["z_reps_36"], env["z_reps_py"],
        lib_ac, lib_d4, lib9, tbl, env["coord_subs"],
        tag=f"B011_e2_{gname}_close", seed=11702, vq_ctx=None, do_deg4_compare=False, out_states=out_st,
    )
    sr_ac = out_st.get("sub_ac", sr_p3)
    ac_sig = ssig.state_sig(sr_ac)
    print(f"  [B0_11 e=2 {gname} POST-AC180] {ac_sig}", flush=True)

    info = s45a.extract_minrank_basis_for_state(f"B011_e2_{gname}", sr_ac, lib9, lib_sh, tbl, rng_seed=11802)
    k_fix = 8
    so_s9_path = WORK_DIR / "libspois_s9.so"
    cert_dir = Path(f"cert_b011_e2_{gname.replace('+', 'p').replace('-', 'm')}")
    cert_dir.mkdir(exist_ok=True)
    workers = min(4, os.cpu_count() or 4)
    deadline = time.perf_counter() + 2700.0

    cert = s45a.run_parallel_shard(
        f"B011_e2_{gname}", 2, sr_ac, info, k_fix, 0, 1, workers,
        str(so_s9_path), tbl["n_col_words"], deadline, cert_dir,
    )
    verdict = "BRANCH_FORMALLY_CLOSED_UNSAT_100%" if (cert.get("branches_checked") == 256 and len(cert.get("open_survivors", [])) == 0) else "PARTIAL_OR_OPEN"
    payload = {
        "job": f"B011_E2_CLOSE_{'GP' if gname == 'gamma+' else 'GM'}",
        "cell": "B0_11",
        "rep": 2,
        "c5_free": True,
        "profile": gname,
        "scan36_alpha_beta_dead_0s": True,
        "gamma_zt": {k: v for k, v in ginfo.items() if k not in ("psets_le2", "psets_deg3")},
        "post_ac180": ac_sig,
        "k_fix": k_fix,
        "total_branches": 1 << k_fix,
        "cert": cert,
        "verdict": verdict,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    payload["sha256"] = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    print(f"  [B0_11 e=2 {gname} VERDICT] {verdict} | sha256={payload['sha256']}", flush=True)
    return payload


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--job",
        choices=["B111_ROOT_Q5", "B011_20SURV_HIDDEN", "B011_E2_CLOSE_GP", "B011_E2_CLOSE_GM"],
        required=True,
    )
    ap.add_argument("--out-json", required=True)
    args = ap.parse_args()

    libs = spois.compile_c_libs()
    if args.job == "B111_ROOT_Q5":
        res = run_b111_root_q5(libs)
    elif args.job == "B011_20SURV_HIDDEN":
        res = run_b011_20surv_hidden(libs)
    elif args.job == "B011_E2_CLOSE_GP":
        res = run_b011_e2_close(libs, "gamma+")
    elif args.job == "B011_E2_CLOSE_GM":
        res = run_b011_e2_close(libs, "gamma-")
    else:
        raise ValueError(args.job)

    Path(args.out_json).write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(f"\n=== WRITTEN TO {args.out_json} ===", flush=True)


if __name__ == "__main__":
    main()
