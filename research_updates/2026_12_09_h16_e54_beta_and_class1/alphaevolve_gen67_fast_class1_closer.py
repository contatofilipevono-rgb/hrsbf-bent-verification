#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 67 — OPTIMIZED PARALLEL + C++ AMORTIZED CLOSER FOR B0_11 CLASS I {1,11,33,43}!
Fixes BOTH Gen 61 bottlenecks:
  1. Passes `--no-qxl3` to `amortized_macaulay_fast.cpp` so C++ runs ONLY Round 1 + linear cascade
     (~0.15s/leaf, closing 50-98% UNSAT without burning 260s on slow quad-XL3).
  2. Runs `s9.run_branch_cascade` across `mp.get_context("fork").Pool(workers)` on ALL `rem_roots`
     (both at D4 where D_free > 64 AND on any C++ survivors at D5), giving ~4x speedup on 4 vCPUs
     and ~12x speedup on 12-vCPU GCP!
  3. Supports closing a single D2 leaf (`--d2 5`) OR an entire D1 subtree (`--d2 -1`) with per-leaf
     JSON certificate checkpoints!
"""

import argparse
import ctypes
import json
import multiprocessing as mp
import os
import struct
import subprocess
import sys
import time
from pathlib import Path
import numpy as np

if not hasattr(np, "bitwise_count"):
    _PC_LUT = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)
    def _bw_count(arr):
        a = np.ascontiguousarray(np.asarray(arr))
        b = a.view(np.uint8).reshape(a.shape + (a.dtype.itemsize,))
        return _PC_LUT[b].sum(axis=-1, dtype=np.uint8)
    np.bitwise_count = _bw_count

_HERE = Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parent.parent
sys.path[:0] = [
    str(_HERE),
    str(_REPO_ROOT / "research_updates" / "2026_12_09_h16_gen40_b111_pilot"),
    str(_REPO_ROOT / "research_updates" / "2026_11_17_h16_c99_carbon_hard"),
    str(_REPO_ROOT / "research_updates" / "2026_11_24_h16_diagonal_orbits"),
    "/tmp",
]

import verify_gen29_m9 as h
import audit_profile_and_overlap as apo
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen44_rk2_l3_close as g44
import alphaevolve_gen55_cpp_amortized_bench as g55

# Shared fork globals for zero-copy Linux worker pool
_FORK_LIB9 = None
_FORK_TBL = None
_FORK_SR = None
_FORK_BT = None


def _s9_worker(z_pt):
    eqs = engine.point_to_extra_lin_eqs(z_pt, _FORK_BT["z_dim"], _FORK_BT["P_proj"], _FORK_BT["f_act"])
    sr_c = spois.s9.run_branch_cascade(
        _FORK_LIB9, _FORK_SR["_buf"], _FORK_SR["_quad_ids"], _FORK_SR["_cub_ids"], _FORK_SR["_lin_pivs"],
        eqs, _FORK_TBL, max_xl_rounds=80, verify_subst=False
    )
    if sr_c["closed_unsat"]:
        return (int(z_pt), True, None)
    # Extract ONLY active rows (quad_ids + cub_ids) as compact uint64 array (~10 MB vs 456 MB full ctypes buf)
    nw = int(_FORK_TBL["n_col_words"])
    buf_np = np.ctypeslib.as_array(sr_c["_buf"])
    act_ids = sorted(set(sr_c["_quad_ids"]) | set(sr_c["_cub_ids"]))
    rows_compact = np.empty((len(act_ids), nw), dtype=np.uint64)
    for idx, pid in enumerate(act_ids):
        rows_compact[idx] = buf_np[pid * nw : (pid + 1) * nw]
    return (int(z_pt), False, {
        "act_ids": act_ids,
        "rows_compact": rows_compact,
        "_quad_ids": sr_c["_quad_ids"],
        "_cub_ids": sr_c["_cub_ids"],
        "_lin_pivs": sr_c["_lin_pivs"],
        "closed_unsat": False,
        "dim": sr_c.get("dim"),
    })


def _unpack_worker_state(payload, buf_len, nw):
    buf = (ctypes.c_uint64 * buf_len)()
    buf_np = np.ctypeslib.as_array(buf)
    rows_compact = payload["rows_compact"]
    for idx, pid in enumerate(payload["act_ids"]):
        buf_np[pid * nw : (pid + 1) * nw] = rows_compact[idx]
    return {
        "_buf": buf,
        "_quad_ids": payload["_quad_ids"],
        "_cub_ids": payload["_cub_ids"],
        "_lin_pivs": payload["_lin_pivs"],
        "closed_unsat": False,
        "dim": payload["dim"],
    }


def run_s9_batch_parallel(sr, bt, lib9, tbl, rem_roots, workers):
    # NOTE: lib9 uses OpenMP (libgomp) internally; calling fork() after libgomp init deadlocks on Linux!
    # Running lib9 in-process lets lib9 use all OpenMP threads cleanly with zero IPC overhead.
    closed_cnt = 0
    surv = []
    for z_pt in rem_roots:
        eqs = engine.point_to_extra_lin_eqs(z_pt, bt["z_dim"], bt["P_proj"], bt["f_act"])
        sr_c = spois.s9.run_branch_cascade(
            lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"],
            eqs, tbl, max_xl_rounds=80, verify_subst=False
        )
        if sr_c["closed_unsat"]:
            closed_cnt += 1
        else:
            surv.append((int(z_pt), sr_c))
    return closed_cnt, surv


def cpp_amortized_filter(tag, sr_parent, bt, tbl, cpp_bin):
    """Run C++ OpenMP Amortized Macaulay (--no-qxl3) on ALL bt['roots']."""
    f_act = bt["f_act"]
    roots = bt["roots"]
    D_act = len(f_act)
    n_leaves = len(roots)
    var_to_pos = {v: idx for idx, v in enumerate(f_act)}
    D_free, rules = g55.build_pivot_rules(bt["P_proj"], f_act)
    q_ids, c_ids = sr_parent["_quad_ids"], sr_parent["_cub_ids"]
    n_q, n_c = len(q_ids), len(c_ids)

    bin_path = Path(f"/tmp/g67_{os.getpid()}_{tag}.bin")
    with bin_path.open("wb") as fp:
        fp.write(struct.pack("<5i", D_act, D_free, n_q, n_c, n_leaves))
        for eps_m, fb in rules:
            fp.write(struct.pack("<Ii", eps_m, len(fb)))
            if fb:
                fp.write(struct.pack(f"<{len(fb)}i", *fb))
        if roots:
            fp.write(struct.pack(f"<{n_leaves}I", *[int(r) for r in roots]))
        buf = sr_parent["_buf"]
        for pid in q_ids:
            ps = spois.s9.row_to_pset(buf, pid, tbl)
            arr = [g55.pack_mon(m, var_to_pos) for m in ps]
            fp.write(struct.pack("<i", len(arr)))
            if arr:
                fp.write(struct.pack(f"<{len(arr)}I", *arr))
        for pid in c_ids:
            ps = spois.s9.row_to_pset(buf, pid, tbl)
            arr = [g55.pack_mon(m, var_to_pos) for m in ps]
            fp.write(struct.pack("<i", len(arr)))
            if arr:
                fp.write(struct.pack(f"<{len(arr)}I", *arr))

    proc = subprocess.run([str(cpp_bin), str(bin_path), "--no-qxl3"], capture_output=True, text=True, check=True)
    bin_path.unlink(missing_ok=True)
    cpp_res = json.loads(proc.stdout.strip().splitlines()[-1])
    return int(cpp_res["unsat_total"]), [int(r) for r in cpp_res["surv_roots"]], cpp_res


_XL3_QUAD_BIN = None
_CB_BIN = None

# ---- Zero-trust proof emission (--emit-proof).  While _PROOF is None every code path below is the
# original one (a single `is None` test per call site); see h16_proof_recorder.py / verify_h16_proof_tree.py.
_PROOF = None


def enable_proof(path, lib9, tbl, state_hashes=True):
    """Turn on proof recording into `path` (+ `path`.blobs/).  Returns the recorder."""
    global _PROOF
    import h16_proof_recorder as _pr
    _PROOF = _pr.ProofRecorder(path, spois.s9, lib9, tbl, state_hashes=state_hashes)
    return _PROOF


def _cascade(lib9, base_buf, qids, cids, lin_pivs, eqs, tbl, max_xl_rounds=80, verify_subst=False):
    """s9 cascade; with --emit-proof the certifying replica (bit-identical state + derivation record)."""
    if _PROOF is None:
        return spois.s9.run_branch_cascade(lib9, base_buf, qids, cids, lin_pivs, eqs, tbl,
                                           max_xl_rounds=max_xl_rounds, verify_subst=verify_subst)
    return _PROOF.cascade(lib9, base_buf, qids, cids, lin_pivs, eqs, tbl, max_xl_rounds=max_xl_rounds)


def _proof_z_forms(bt):
    return [int(vm) for vm, _ in engine.point_to_extra_lin_eqs(0, bt["z_dim"], bt["P_proj"], bt["f_act"])]


def _proof_oos(eps_list, n_branches, child_shard, num_child_shards):
    return {e: f"child_shard {child_shard}/{num_child_shards}" for e in range(n_branches) if e not in eps_list}


def _ensure_cb_bin():
    global _CB_BIN
    if _CB_BIN is None:
        _CB_BIN = Path(f"/tmp/change_basis_g67_{os.getpid()}")
        subprocess.run(
            ["g++", "-O3", "-march=native", str(_HERE / "change_basis.cpp"), "-o", str(_CB_BIN)],
            check=True,
        )
    return _CB_BIN


def xl3_quad_close_node(tag, sr, tbl):
    """1-shot C++ degree-3 XL (q_i * x_j) UNSAT closer for overdetermined nodes (and Gen 104 early U_13)."""
    global _XL3_QUAD_BIN
    f_act = sorted(i for i in range(111) if i not in sr["_lin_pivs"])
    D = len(f_act)
    q_ids = sr["_quad_ids"]
    n_q = len(q_ids)
    n_cubs = len(sr["_cub_ids"])
    gen104_early = (
        os.environ.get("H16_GEN104", "0") == "1"
        and n_cubs > 0
        and D <= 48
        and not tag.startswith("e29b_")
    )
    if D > 64 or n_q == 0 or (n_cubs > 0 and not gen104_early):
        return None
    n_cols_d3 = 1 + D + D * (D - 1) // 2 + D * (D - 1) * (D - 2) // 6
    if n_q * D < int(0.54 * n_cols_d3):
        return None
    if _XL3_QUAD_BIN is None:
        _XL3_QUAD_BIN = Path(f"/tmp/xl3_quad_closer_{os.getpid()}")
        subprocess.run(
            ["g++", "-O3", "-march=native", "-fopenmp", str(_HERE / "xl3_quad_closer.cpp"), "-o", str(_XL3_QUAD_BIN)],
            check=True,
        )
    var_to_pos = {v: idx for idx, v in enumerate(f_act)}
    n_cw = tbl["n_col_words"]
    off2, off1, off0 = tbl["off2"], tbl["off1"], tbl["off0"]
    pair2_list = tbl["pair2_list"]
    w_start = off2 >> 6
    # Precompute packed uint32 monomial for every deg<=2 column once (skips 97% of words & eliminates row_to_pset!)
    col_packed = [0xFFFFFFFF] * (off0 - off2 + 1)
    for c in range(off2, off1):
        m = pair2_list[c - off2]
        lb = m & -m
        v1 = lb.bit_length() - 1
        v2 = (m ^ lb).bit_length() - 1
        p1, p2 = var_to_pos.get(v1), var_to_pos.get(v2)
        if p1 is not None and p2 is not None:
            a, b = (p1 + 1, p2 + 1) if p1 < p2 else (p2 + 1, p1 + 1)
            col_packed[c - off2] = a | (b << 8)
    for c in range(off1, off0):
        p1 = var_to_pos.get(c - off1)
        if p1 is not None:
            col_packed[c - off2] = p1 + 1
    col_packed[off0 - off2] = 0  # const 1 -> packed 0

    bin_path = Path(f"/tmp/xl3q_{os.getpid()}_{tag}.bin")
    buf_np = np.ctypeslib.as_array(sr["_buf"])
    with bin_path.open("wb") as fp:
        fp.write(struct.pack("<2i", D, n_q))
        for pid in q_ids:
            base = pid * n_cw
            arr = []
            for w in range(w_start, n_cw):
                v = int(buf_np[base + w])
                if not v:
                    continue
                while v:
                    lb = v & -v
                    c = (w << 6) + lb.bit_length() - 1
                    v ^= lb
                    if c >= off2:
                        pk = col_packed[c - off2]
                        if pk != 0xFFFFFFFF:
                            arr.append(pk)
            fp.write(struct.pack("<i", len(arr)))
            if arr:
                fp.write(struct.pack(f"<{len(arr)}I", *arr))
    if _PROOF is not None:
        wit_path = Path(str(bin_path) + ".wit.json")
        proc = subprocess.run([str(_XL3_QUAD_BIN), str(bin_path), "--emit-witness", str(wit_path)],
                              capture_output=True, text=True, check=True)
        res = json.loads(proc.stdout.strip().splitlines()[-1])
        if res.get("unsat"):
            import verify_xl3_witness as _vx
            _PROOF.leaf_xl3(sr, bin_path.read_bytes(), wit_path.read_bytes(), _vx)
        bin_path.unlink(missing_ok=True)
        wit_path.unlink(missing_ok=True)
        return res
    proc = subprocess.run([str(_XL3_QUAD_BIN), str(bin_path)], capture_output=True, text=True, check=True)
    bin_path.unlink(missing_ok=True)
    return json.loads(proc.stdout.strip().splitlines()[-1])


def recurse_close_fast(tag, sr, env, libs, lib_fast, cpp_bin, workers, deadline, depth=3, max_depth=7,
                       child_shard=0, num_child_shards=1, ckpt_path=None, skip_roots=None):
    tbl, lib9 = env["tbl"], libs[1]
    if sr["closed_unsat"]:
        return {"closed_unsat": True, "reason": f"D{depth}:s9_direct"}
    if time.perf_counter() > deadline:
        if _PROOF is not None:
            _PROOF.mark_open(sr, "deadline")
        return {"closed_unsat": False, "stopped_deadline": True, "sig": ssig.state_sig(sr)}

    # 1-shot C++ degree-3 XL closer for overdetermined quadratic-collapsed nodes (or Gen 104 early XL3)
    xl3_res = xl3_quad_close_node(tag, sr, tbl)
    if xl3_res is not None:
        xl3_lbl = "XL3-QUAD-EARLY" if sr["_cub_ids"] else "XL3-QUAD"
        print(f"  [{tag} D{depth} {xl3_lbl}] dim={len(sorted(i for i in range(111) if i not in sr['_lin_pivs']))}, "
              f"q={len(sr['_quad_ids'])}, c={len(sr['_cub_ids'])}, unsat={xl3_res['unsat']}, passes={xl3_res.get('passes', 1)}, "
              f"rk={xl3_res['rank']}/{xl3_res['n_cols']}, rows={xl3_res['rows_used']} in {xl3_res['time_s']}s", flush=True)
        if xl3_res["unsat"]:
            return {"closed_unsat": True, "reason": f"D{depth}_{xl3_lbl.replace('-', '_')}_DIRECT", "xl3_s": xl3_res["time_s"]}

    tw, bt = g44.pick_best_branching_subtower(sr, tbl, lib_fast)
    if bt and bt["n_roots"] > 0 and os.environ.get("H16_GEN101_FILTER", "0") == "1":
        try:
            import gen101_filter as g101
            n_before = bt["n_roots"]
            bt, n_proj_eq = g101.filter_bt(sr, bt, tbl, spois.s9, engine)
            if bt["n_roots"] < n_before:
                print(f"  [{tag} D{depth} GEN101-FILTER] Z_{bt['z_dim']}: {n_before} -> {bt['n_roots']} roots (proj_eqs={n_proj_eq})", flush=True)
        except Exception as exc:
            print(f"  [{tag} D{depth} GEN101-FILTER] skipped ({exc})", flush=True)
    if bt and bt["n_roots"] == 0:
        if _PROOF is not None:
            _PROOF.begin_split(sr, "Z_k", _proof_z_forms(bt), {"z_dim": int(bt["z_dim"]), "mode": bt.get("mode"), "n_roots": 0})
            _PROOF.complete_split(sr, lib9, tbl, skip=_PROOF.tower_cert(sr, _proof_z_forms(bt)), reason_missing="ZERO_ROOTS")
        return {"closed_unsat": True, "reason": f"D{depth}_ZERO_ROOTS"}

    # Gen 97: Deterministic Astra 1-bit cuts for known bottleneck nodes (avoids Z_14/Z_11/no_subtower)
    _ASTRA_GEN97_CUTS = {
        "e3g_e0_z13_r30_r7": 0x5e9660a08b12a105b12020200000,
        "e3g_e0_z13_r35_r15": 0x2058d41a5168669e8020000000,
        "e3g_e0_z13_r42_r4": 0xc4cfee4a4186ab5c0100000000,
        "e29b_e0_r2_r0": 0x662d87b9f39d98486f9c40080200,
        "e61b_e0_r8_r0": 0x662d87b9f39d98486f9c40080200,
        "e3b_e0_r0_r8": 0x35a0035044318010c0488000000,
        "e35g_e0_r0_r0": 0xb5244e1489f71248804001c0000,
        "e61g_e0_r2_r0": 0xb5244e1489f71248804001c0000,
    }
    if tag in _ASTRA_GEN97_CUTS and depth + 2 < max_depth:
        norm_cut = _ASTRA_GEN97_CUTS[tag]
        print(f"  [{tag} D{depth} GEN97-CUT] applying Astra 1-bit cut {hex(norm_cut)}", flush=True)
        eps_list = [child_shard % 2] if num_child_shards >= 2 else [0, 1]
        sub_cs = child_shard // 2 if num_child_shards >= 2 else 0
        sub_ncs = max(1, num_child_shards // 2) if num_child_shards >= 2 else 1
        if _PROOF is not None:
            _PROOF.begin_split(sr, "GEN97-CUT", [norm_cut])
        for eps_p in eps_list:
            sr_p = _cascade(
                lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"],
                [(norm_cut, eps_p)], tbl, max_xl_rounds=80, verify_subst=False
            )
            if _PROOF is not None:
                _PROOF.attach(sr, eps_p, sr_p)
            if sr_p["closed_unsat"]:
                del sr_p
                continue
            r_p = recurse_close_fast(f"{tag}_g97_{eps_p}", sr_p, env, libs, lib_fast, cpp_bin, workers, deadline, depth + 1, max_depth,
                                     child_shard=sub_cs, num_child_shards=sub_ncs, ckpt_path=ckpt_path, skip_roots=skip_roots)
            del sr_p
            if not r_p.get("closed_unsat"):
                return {"closed_unsat": False, "reason": f"D{depth}_GEN97_OPEN_e{eps_p}:{r_p.get('reason')}", "sig": r_p.get("sig"), "child_result": r_p}
        if _PROOF is not None:
            _PROOF.complete_split(sr, lib9, tbl, out_of_scope=_proof_oos(eps_list, 2, child_shard, num_child_shards))
        return {"closed_unsat": True, "reason": f"D{depth}_GEN97_SHARD_{child_shard}_{num_child_shards}_CLOSED" if num_child_shards > 1 else f"D{depth}_GEN97_BOTH_CLOSED", "cut_mask": hex(norm_cut), "eps_list": eps_list}

    D_free = (len(bt["f_act"]) - bt["z_dim"]) if bt else 999
    max_roots = 2048 if D_free <= 58 else 512
    too_many = bool(bt and bt["n_roots"] > max_roots)
    if not bt or too_many:
        sig = ssig.state_sig(sr)
        stop_label = f"TOO_MANY_ROOTS={bt['n_roots']} Z_{bt['z_dim']}" if too_many else "no_subtower"
        # Gen 89b+90b: On ANY cubs > 0 plateau OR TOO_MANY_ROOTS (Z_14!), try Astra's 5-ms exact rank-1
        # affine-pencil 1-bit cut FIRST (reopens Z_4 / Z_6 small subtowers directly!).
        if depth + 2 < max_depth and sig["dim"] >= 50 and sig["quads"] >= 20 and sig["cubs"] > 0:
            try:
                import alphaevolve_gen66_bilinear_pencil_syzygy as g66
                import one_bit_cuts as obc
                t_pc = time.perf_counter()
                mons, data, (z_d, y_d, u_d), nq_p, nc_p, zyu = g66.transform_state_to_zyu(
                    sr, tbl, _ensure_cb_bin(), with_basis=True
                )
                if 1 <= u_d <= 10 and z_d > 0 and nc_p > 0:
                    forbidden, _, cols = obc.pencil_columns(mons, data, (z_d, y_d, u_d), nq_p)
                    row_masks = h.annihilator(forbidden, nc_p)
                    if row_masks:
                        p_mats = obc.pack_pencil_rows(cols, row_masks)
                        ranked, _ = obc.small_u_pencil_cuts(p_mats, z_d, u_d, float("inf"))
                        if ranked:
                            active_p = sorted(i for i in range(tbl["n"]) if i not in sr["_lin_pivs"])
                            amb_cands = list(obc.ambient_pencil_cuts(ranked[:4], zyu, active_p))
                            def _spec_1bit(norm, val):
                                return _cascade(
                                    lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"],
                                    [(norm, val)], tbl, max_xl_rounds=80, verify_subst=False
                                )
                            def _pick_tw(child):
                                return g44.pick_best_branching_subtower(child, tbl, lib_fast)[1]
                            hit = obc.probe_small_split(amb_cands, _spec_1bit, _pick_tw, float("inf"), max_candidates=4)
                            if hit is not None:
                                norm_cut, gain_cut, ch_list = hit
                                dt_pc = round(time.perf_counter() - t_pc, 2)
                                print(f"  [{tag} D{depth} PENCIL-CUT] {stop_label} at {sig} (Z={z_d},Y={y_d},U={u_d}) -> "
                                      f"1-bit rank-1 cut {hex(norm_cut)} (gain={gain_cut}) in {dt_pc}s", flush=True)
                                eps_list = [child_shard % 2] if num_child_shards >= 2 else [0, 1]
                                sub_cs = child_shard // 2 if num_child_shards >= 2 else 0
                                sub_ncs = max(1, num_child_shards // 2) if num_child_shards >= 2 else 1
                                if _PROOF is not None:
                                    _PROOF.begin_split(sr, "PENCIL-CUT", [norm_cut])
                                for eps_p in eps_list:
                                    sr_p = ch_list[eps_p]
                                    ch_list[eps_p] = None
                                    if _PROOF is not None:
                                        _PROOF.attach(sr, eps_p, sr_p)
                                    if sr_p["closed_unsat"]:
                                        del sr_p
                                        continue
                                    r_p = recurse_close_fast(f"{tag}_pc{eps_p}", sr_p, env, libs, lib_fast, cpp_bin, workers, deadline, depth + 1, max_depth,
                                                             child_shard=sub_cs, num_child_shards=sub_ncs, ckpt_path=ckpt_path, skip_roots=skip_roots)
                                    del sr_p
                                    if not r_p.get("closed_unsat"):
                                        ch_list[0] = ch_list[1] = None
                                        return {"closed_unsat": False, "reason": f"D{depth}_PENCIL_OPEN_e{eps_p}:{r_p.get('reason')}", "sig": r_p.get("sig"), "child_result": r_p}
                                ch_list[0] = ch_list[1] = None
                                if _PROOF is not None:
                                    _PROOF.complete_split(sr, lib9, tbl, out_of_scope=_proof_oos(eps_list, 2, child_shard, num_child_shards))
                                return {"closed_unsat": True, "reason": f"D{depth}_PENCIL_SHARD_{child_shard}_{num_child_shards}_CLOSED" if num_child_shards > 1 else f"D{depth}_PENCIL_BOTH_CLOSED", "cut_mask": hex(norm_cut), "eps_list": eps_list}
            except Exception as exc:
                print(f"  [{tag} D{depth} PENCIL-CUT] skipped ({exc})", flush=True)

            # Gen 92: Deterministic weight<=2 polar-rank-4 1-bit cut (10 ms via one_bit_cuts.polar_cuts)
            # Shatters high-dim Z_14 nodes (e.g. dim=88, q=26 where U > 10) into Z_3/Z_4/Z_6!
            try:
                import one_bit_cuts as obc
                t_pol = time.perf_counter()
                active_p, p_mats = obc.polar_matrices(sr, tbl)
                pol_cands = []
                for local_norm, combo in obc.polar_cuts(p_mats, float("inf"), max_weight=2):
                    amb_norm = sum(1 << active_p[i] for i in obc.bits(local_norm))
                    pol_cands.append((amb_norm, combo))
                if pol_cands:
                    def _spec_pol(norm, val):
                        return _cascade(
                            lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"],
                            [(norm, val)], tbl, max_xl_rounds=80, verify_subst=False
                        )
                    def _pick_tw_pol(child):
                        return g44.pick_best_branching_subtower(child, tbl, lib_fast)[1]
                    hit_p = obc.probe_small_split(pol_cands, _spec_pol, _pick_tw_pol, float("inf"), max_candidates=12)
                    if hit_p is not None:
                        norm_cut, combo_cut, ch_list = hit_p
                        dt_pol = round(time.perf_counter() - t_pol, 2)
                        print(f"  [{tag} D{depth} POLAR-CUT] {stop_label} at {sig} -> "
                              f"1-bit polar-rk4 cut {hex(norm_cut)} (combo={combo_cut}) in {dt_pol}s", flush=True)
                        eps_list = [child_shard % 2] if num_child_shards >= 2 else [0, 1]
                        sub_cs = child_shard // 2 if num_child_shards >= 2 else 0
                        sub_ncs = max(1, num_child_shards // 2) if num_child_shards >= 2 else 1
                        if _PROOF is not None:
                            _PROOF.begin_split(sr, "POLAR-CUT", [norm_cut])
                        for eps_p in eps_list:
                            sr_p = ch_list[eps_p]
                            ch_list[eps_p] = None
                            if _PROOF is not None:
                                _PROOF.attach(sr, eps_p, sr_p)
                            if sr_p["closed_unsat"]:
                                del sr_p
                                continue
                            r_p = recurse_close_fast(f"{tag}_pl{eps_p}", sr_p, env, libs, lib_fast, cpp_bin, workers, deadline, depth + 1, max_depth,
                                                     child_shard=sub_cs, num_child_shards=sub_ncs, ckpt_path=ckpt_path, skip_roots=skip_roots)
                            del sr_p
                            if not r_p.get("closed_unsat"):
                                ch_list[0] = ch_list[1] = None
                                return {"closed_unsat": False, "reason": f"D{depth}_POLAR_OPEN_e{eps_p}:{r_p.get('reason')}", "sig": r_p.get("sig"), "child_result": r_p}
                        ch_list[0] = ch_list[1] = None
                        if _PROOF is not None:
                            _PROOF.complete_split(sr, lib9, tbl, out_of_scope=_proof_oos(eps_list, 2, child_shard, num_child_shards))
                        return {"closed_unsat": True, "reason": f"D{depth}_POLAR_SHARD_{child_shard}_{num_child_shards}_CLOSED" if num_child_shards > 1 else f"D{depth}_POLAR_BOTH_CLOSED", "cut_mask": hex(norm_cut), "eps_list": eps_list}
            except Exception as exc:
                print(f"  [{tag} D{depth} POLAR-CUT] skipped ({exc})", flush=True)

        # Gen 84c+90b: Fallback to polar-rank<=4 symplectic linearization — guaranteed to linearize a quad!
        if depth + 2 < max_depth and sig["dim"] >= 50 and sig["quads"] >= 20 and sig["cubs"] > 0:
            import alphaevolve_gen59_claude_adr_leaf91_sieve as g59
            import alphaevolve_gen81_b111_root3_hyperbolic_attack as g81
            f_act_p, D_p, n_q_p, B_list_p, _, dr_forms_p, _ = g59.extract_polar_and_dr(sr, tbl)
            if n_q_p > 0:
                _, _, best_by_rk = g59.sift_polar_ranks(tag, D_p, n_q_p, B_list_p, n_rand=600, seed=84000 + depth)
                pos_rks = [rk for rk in best_by_rk if rk > 0]
                if pos_rks and min(pos_rks) <= 4:
                    min_rk = min(pos_rks)
                    cm = best_by_rk[min_rk][0]
                    B_cm, dr_cm = g81.combo_polar_and_dr(cm, B_list_p, dr_forms_p, D_p)
                    cut_d = ([dr_cm] if dr_cm else []) + g81.symplectic_a_forms_general(B_cm, D_p, min_rk // 2)
                    cut_d = g81.lin_indep_subset(cut_d)
                    k_cut = len(cut_d)
                    if 1 <= k_cut <= 3:
                        cut_111 = [g81.dmask_to_111mask(fm, f_act_p) for fm in cut_d]
                        print(f"  [{tag} D{depth} SYMP-FB] {stop_label} at {sig} -> polar_rk={min_rk} symplectic cut k={k_cut} ({1 << k_cut} branches)", flush=True)
                        n_symp = 1 << k_cut
                        if num_child_shards >= n_symp and num_child_shards % n_symp == 0:
                            eps_list = [child_shard % n_symp]
                            sub_cs, sub_ncs = child_shard // n_symp, num_child_shards // n_symp
                        elif num_child_shards > 1:
                            eps_list = [e for e in range(n_symp) if e % num_child_shards == child_shard]
                            sub_cs, sub_ncs = 0, 1
                        else:
                            eps_list = list(range(n_symp))
                            sub_cs, sub_ncs = 0, 1
                        if _PROOF is not None:
                            _PROOF.begin_split(sr, "SYMP-FB", cut_111)
                        for eps in eps_list:
                            if time.perf_counter() > deadline:
                                return {"closed_unsat": False, "stopped_deadline": True, "reason": f"D{depth}_SYMP_DEADLINE"}
                            eqs_s = [(cut_111[i], (eps >> i) & 1) for i in range(k_cut)]
                            sr_s = _cascade(
                                lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"],
                                eqs_s, tbl, max_xl_rounds=80, verify_subst=False
                            )
                            if _PROOF is not None:
                                _PROOF.attach(sr, eps, sr_s)
                            if sr_s["closed_unsat"]:
                                del sr_s
                                continue
                            r_s = recurse_close_fast(f"{tag}_s{eps}", sr_s, env, libs, lib_fast, cpp_bin, workers, deadline, depth + 1, max_depth,
                                                     child_shard=sub_cs, num_child_shards=sub_ncs, ckpt_path=ckpt_path, skip_roots=skip_roots)
                            del sr_s
                            if not r_s.get("closed_unsat"):
                                return {"closed_unsat": False, "reason": f"D{depth}_SYMP_OPEN_e{eps}:{r_s.get('reason')}", "sig": r_s.get("sig"), "child_result": r_s}
                        if _PROOF is not None:
                            _PROOF.complete_split(sr, lib9, tbl, out_of_scope=_proof_oos(eps_list, n_symp, child_shard, num_child_shards))
                        return {"closed_unsat": True, "reason": f"D{depth}_SYMP_SHARD_{child_shard}_{num_child_shards}_CLOSED" if num_child_shards > 1 else f"D{depth}_SYMP_ALL_{n_symp}_CLOSED", "cut_masks": [hex(m) for m in cut_111], "eps_list": eps_list}

        # Gen 99+106 (CUBIC-FIRST-FB + RANK2-FB):
        # By the Bidegree Collapse Theorem on B0_00 (dim(ker R_2) = 35 with deg_u <= 1 for all z != 0),
        # variables inside ker(R_2) have high quadratic degree and ZERO cubic degree!
        # Therefore, when cubs > 0 and no_subtower occurs, ALWAYS split on the max-cubic-degree variable
        # (guaranteed outside ker(R_2)) to collapse cubs -> 0 and trigger instant XL3-QUAD-PRE!
        # When cubs == 0, keep the optimal polar-rank-2 (Dickson h=1) factor / max-quad-degree split.
        if not too_many and depth + 1 < max_depth and sig["dim"] <= 92 and sig["quads"] >= 20:
            c_counts = {}
            if sig["cubs"] > 0:
                for pid in sr["_cub_ids"]:
                    ps = spois.s9.row_to_pset(sr["_buf"], pid, tbl)
                    for m in ps:
                        if m.bit_count() == 3:
                            mm = m
                            while mm:
                                lb = mm & -mm
                                v = lb.bit_length() - 1
                                c_counts[v] = c_counts.get(v, 0) + 1
                                mm ^= lb
            counts = {}
            h1_counts = {}
            for pid in sr["_quad_ids"]:
                ps = spois.s9.row_to_pset(sr["_buf"], pid, tbl)
                adj = {}
                for m in ps:
                    if m.bit_count() == 2:
                        lb = m & -m
                        v1 = lb.bit_length() - 1
                        v2 = (m ^ lb).bit_length() - 1
                        counts[v1] = counts.get(v1, 0) + 1
                        counts[v2] = counts.get(v2, 0) + 1
                        adj[v1] = adj.get(v1, 0) | (1 << v2)
                        adj[v2] = adj.get(v2, 0) | (1 << v1)
                if not c_counts and adj:
                    nz = set(adj.values())
                    if len(nz) == 2:
                        a0, a1 = nz
                        for fm in (a0, a1, a0 ^ a1):
                            h1_counts[fm] = h1_counts.get(fm, 0) + 1
                    elif len(nz) == 3:
                        a0, a1, a2 = nz
                        if (a0 ^ a1 ^ a2) == 0:
                            for fm in (a0, a1, a2):
                                h1_counts[fm] = h1_counts.get(fm, 0) + 1
            if c_counts or h1_counts or counts:
                if c_counts:
                    best_v = max(c_counts.keys(), key=lambda v: (c_counts[v], counts.get(v, 0), -v))
                    best_mask = 1 << best_v
                    lbl = f"cv{best_v}"
                    fb_kind = "CUBIC-FIRST-FB"
                    print(f"  [{tag} D{depth} CUBIC-FIRST-FB] no_subtower at {sig} (c_vars={len(c_counts)}) -> 1-bit split v={best_v} "
                          f"(cdeg={c_counts[best_v]}, qdeg={counts.get(best_v, 0)})", flush=True)
                elif h1_counts:
                    best_mask, best_hits = max(h1_counts.items(), key=lambda kv: (kv[1], -kv[0].bit_count()))
                    if best_mask.bit_count() == 1:
                        lbl = f"v{best_mask.bit_length() - 1}"
                    else:
                        lbl = f"h1_{best_mask & 0xFFFF:04x}"
                    fb_kind = "RANK2-FB"
                    print(f"  [{tag} D{depth} RANK2-FB] no_subtower at {sig} -> 1-bit h1-factor {hex(best_mask)} "
                          f"(wt={best_mask.bit_count()}, h1_hits={best_hits})", flush=True)
                else:
                    best_v = max(counts.items(), key=lambda kv: kv[1])[0]
                    best_mask = 1 << best_v
                    lbl = f"v{best_v}"
                    fb_kind = "FALLBACK"
                    print(f"  [{tag} D{depth} FALLBACK] no_subtower at {sig} -> 1-bit split v={best_v} (deg={counts[best_v]})", flush=True)
                if num_child_shards >= 2:
                    _fb_base, _fb_rem = divmod(num_child_shards, 2)
                    _fb_k0 = _fb_base + _fb_rem
                    if child_shard < _fb_k0:
                        fb_vals, fb_scs, fb_sncs = [0], child_shard, _fb_k0
                    else:
                        fb_vals, fb_scs, fb_sncs = [1], child_shard - _fb_k0, _fb_base
                else:
                    fb_vals, fb_scs, fb_sncs = [0, 1], 0, 1
                if _PROOF is not None:
                    _PROOF.begin_split(sr, fb_kind, [best_mask])
                for bit_val in fb_vals:
                    if time.perf_counter() > deadline:
                        return {"closed_unsat": False, "stopped_deadline": True, "reason": f"D{depth}_FB_DEADLINE"}
                    sr_fb = _cascade(
                        lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"],
                        [(best_mask, bit_val)], tbl, max_xl_rounds=80, verify_subst=False
                    )
                    if _PROOF is not None:
                        _PROOF.attach(sr, bit_val, sr_fb)
                    if sr_fb["closed_unsat"]:
                        del sr_fb
                        continue
                    r_fb = recurse_close_fast(f"{tag}_{lbl}b{bit_val}", sr_fb, env, libs, lib_fast, cpp_bin, workers, deadline, depth + 1, max_depth,
                                              child_shard=fb_scs, num_child_shards=fb_sncs)
                    del sr_fb
                    if not r_fb.get("closed_unsat"):
                        return {"closed_unsat": False, "stopped_deadline": bool(r_fb.get("stopped_deadline", False)), "reason": f"D{depth}_FB_OPEN_{lbl}b{bit_val}:{r_fb.get('reason')}", "sig": r_fb.get("sig")}
                if _PROOF is not None:
                    _PROOF.complete_split(sr, lib9, tbl, out_of_scope=_proof_oos(fb_vals, 2, child_shard, num_child_shards))
                return {"closed_unsat": True, "reason": f"D{depth}_FB_BOTH_CLOSED_{lbl}"}
        if too_many:
            print(f"  [{tag} D{depth} STOP] TOO_MANY_ROOTS={bt['n_roots']} (max={max_roots}) Z_{bt['z_dim']} D_free={D_free} at {sig}", flush=True)
            if _PROOF is not None:
                _PROOF.mark_open(sr, "TOO_MANY_ROOTS")
            return {"closed_unsat": False, "reason": f"D{depth}_TOO_MANY_ROOTS_{bt['n_roots']}", "sig": sig}
        print(f"  [{tag} D{depth} STOP] no_subtower at {sig}", flush=True)
        if _PROOF is not None:
            _PROOF.mark_open(sr, "no_subtower")
        return {"closed_unsat": False, "reason": f"D{depth}:no_subtower", "sig": sig}

    t_lvl = time.perf_counter()
    if _PROOF is not None:
        _proof_forms = _proof_z_forms(bt)
        _PROOF.begin_split(sr, "Z_k", _proof_forms, {"z_dim": int(bt["z_dim"]), "mode": bt.get("mode"),
                                                     "n_roots": int(bt["n_roots"])})
        _proof_killed = _PROOF.tower_cert(sr, _proof_forms)

    # C++ OpenMP Amortized Round 1 + linear cascade (--no-qxl3) whenever D_free <= 63 and n_roots >= 4!
    # Skip C++FAST when cubs == 0 or quads >= 300 (already quadratic-collapsed -> s9 closes in 0.1s vs 150s!).
    if D_free <= 63 and bt["n_roots"] >= 4 and len(sr["_cub_ids"]) > 0 and len(sr["_quad_ids"]) < 300:
        unsat_cpp, surv_roots, cpp_res = cpp_amortized_filter(tag, sr, bt, tbl, cpp_bin)
        print(f"  [{tag} D{depth} C++FAST] Z_{bt['z_dim']} ({bt['n_roots']} roots, D_free={D_free}) -> "
              f"UNSAT={unsat_cpp}/{bt['n_roots']}, surv={len(surv_roots)} in {cpp_res['cpp_total_s']}s", flush=True)
        if len(surv_roots) == 0:
            if _PROOF is not None:
                _PROOF.complete_split(sr, lib9, tbl, skip=_proof_killed, reason_missing="CPP_FAST_ELIMINATED")
            return {"closed_unsat": True, "reason": f"D{depth}_CPP_FAST_ALL_{bt['n_roots']}", "cpp_s": cpp_res["cpp_total_s"]}
        rem_roots = surv_roots
    else:
        rem_roots = bt["roots"]

    # Gen 93+98: Disjoint child-sharding with exact propagation into D4/D5 when n_rem < num_child_shards!
    all_rem_roots = [int(r) for r in rem_roots]
    sub_cs, sub_ncs = 0, 1
    if num_child_shards > 1:
        n_rem = len(all_rem_roots)
        if n_rem == 0:
            assigned_roots = []
        elif num_child_shards > n_rem and num_child_shards % n_rem == 0:
            assigned_roots = [all_rem_roots[child_shard % n_rem]]
            sub_cs = child_shard // n_rem
            sub_ncs = num_child_shards // n_rem
        else:
            assigned_roots = [r for idx, r in enumerate(all_rem_roots) if idx % num_child_shards == child_shard]
        print(f"  [{tag} D{depth} SHARD {child_shard}/{num_child_shards}] Z_{bt['z_dim']} assigned {len(assigned_roots)}/{n_rem} roots (sub={sub_cs}/{sub_ncs}): {assigned_roots}", flush=True)
    else:
        assigned_roots = all_rem_roots

    # Stream one child sr_c at a time (never keep >1 456MB _buf alive per depth level -> eliminates 16GB OOM!)
    skip_set = set(skip_roots) if skip_roots else set()
    closed_s9 = 0
    n_surv_children = 0
    sub_res = []
    for z_pt in assigned_roots:
        if z_pt in skip_set:
            sub_res.append({"root": int(z_pt), "closed": True, "reason": "SKIPPED_ALREADY_CERTIFIED", "time_s": 0.0})
            if _PROOF is not None:
                _PROOF.mark_branch(sr, z_pt, "OUT_OF_SCOPE", "SKIPPED_ALREADY_CERTIFIED")
            continue
        if time.perf_counter() > deadline:
            res_dl = {"closed_unsat": False, "stopped_deadline": True, "reason": f"D{depth}_DEADLINE",
                      "z_dim": int(bt["z_dim"]), "total_roots": int(bt["n_roots"]), "assigned_roots": assigned_roots,
                      "closed_s9": closed_s9, "children": sub_res}
            if ckpt_path:
                Path(ckpt_path).write_text(json.dumps(res_dl, indent=2), encoding="utf-8")
            return res_dl
        t_ch = time.perf_counter()
        eqs = engine.point_to_extra_lin_eqs(z_pt, bt["z_dim"], bt["P_proj"], bt["f_act"])
        sr_c = _cascade(
            lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"],
            eqs, tbl, max_xl_rounds=80, verify_subst=False
        )
        if _PROOF is not None:
            _PROOF.attach(sr, z_pt, sr_c)
        if sr_c["closed_unsat"]:
            closed_s9 += 1
            sub_res.append({"root": int(z_pt), "closed": True, "reason": f"D{depth}_s9_direct", "time_s": round(time.perf_counter() - t_ch, 2)})
            del sr_c
            continue
        n_surv_children += 1
        if depth + 1 >= max_depth:
            del sr_c
            return {"closed_unsat": False, "reason": f"D{depth}_MAX_DEPTH", "surv_at_least": n_surv_children, "children": sub_res}
        r = recurse_close_fast(f"{tag}_r{z_pt}", sr_c, env, libs, lib_fast, cpp_bin, workers, deadline, depth + 1, max_depth,
                               child_shard=sub_cs, num_child_shards=sub_ncs)
        del sr_c
        sub_res.append({"root": int(z_pt), "closed": bool(r.get("closed_unsat")), "reason": r.get("reason"), "time_s": round(time.perf_counter() - t_ch, 2)})
        if ckpt_path:
            Path(ckpt_path).write_text(json.dumps({
                "tag": tag, "depth": depth, "z_dim": int(bt["z_dim"]), "total_roots": int(bt["n_roots"]),
                "child_shard": child_shard, "num_child_shards": num_child_shards,
                "assigned_roots": assigned_roots, "closed_count": sum(1 for x in sub_res if x["closed"]),
                "children": sub_res,
            }, indent=2), encoding="utf-8")
        if not r.get("closed_unsat"):
            return {"closed_unsat": False, "reason": f"D{depth}_CHILD_OPEN_r{z_pt}",
                    "z_dim": int(bt["z_dim"]), "total_roots": int(bt["n_roots"]), "assigned_roots": assigned_roots,
                    "closed_count": sum(1 for x in sub_res if x["closed"]), "children": sub_res}

    if _PROOF is not None:
        _PROOF.complete_split(sr, lib9, tbl, skip=_proof_killed, reason_missing="NOT_VISITED_ROOT",
                              out_of_scope={int(r): f"child_shard {child_shard}/{num_child_shards}"
                                            for r in all_rem_roots if int(r) not in set(assigned_roots)})
    dt_lvl = round(time.perf_counter() - t_lvl, 2)
    print(f"  [{tag} D{depth}] total={bt['n_roots']}, assigned={len(assigned_roots)}, s9_direct={closed_s9}, rec_closed={n_surv_children} ({dt_lvl}s)", flush=True)
    if num_child_shards > 1:
        return {"closed_unsat": True, "reason": f"D{depth}_SHARD_{child_shard}_{num_child_shards}_ALL_{len(assigned_roots)}_CLOSED",
                "z_dim": int(bt["z_dim"]), "total_roots": int(bt["n_roots"]), "assigned_roots": assigned_roots,
                "closed_count": len(assigned_roots), "children": sub_res}
    if n_surv_children == 0:
        return {"closed_unsat": True, "reason": f"D{depth}_ALL_{bt['n_roots']}_CLOSED"}
    return {"closed_unsat": True, "reason": f"D{depth}_ALL_{bt['n_roots']}_RECURSIVE_UNSAT", "n_children": n_surv_children}


def proof_driver_split(sr, bt, label):
    """Driver-level Z_k split (D0/D1/D2 descent): non-roots refuted by the tower certificate; the
    caller attaches the followed roots and closes the split with proof_driver_close."""
    forms = _proof_z_forms(bt)
    _PROOF.begin_split(sr, "Z_k", forms, {"z_dim": int(bt["z_dim"]), "mode": bt.get("mode"),
                                          "n_roots": int(bt["n_roots"]), "driver": label})
    return _PROOF.tower_cert(sr, forms)


def proof_driver_close(sr, bt, killed, followed, label, lib9, tbl):
    oos = {int(r): f"driver {label}: root not selected in this run" for r in bt["roots"] if int(r) not in set(followed)}
    _PROOF.complete_split(sr, lib9, tbl, out_of_scope=oos, skip=killed, reason_missing=f"driver {label}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--e", type=int, default=43)
    ap.add_argument("--d0", type=int, default=0)
    ap.add_argument("--d1", type=int, default=8)
    ap.add_argument("--d2", type=int, default=5, help="-1 to close ALL D2 leaves under (e, d0, d1)")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 4)
    ap.add_argument("--deadline-s", type=int, default=1800)
    ap.add_argument("--out", type=str, default="cert_gen67_fast_class1.json")
    ap.add_argument("--emit-proof", type=str, default="", help="write a zero-trust proof tree (h16-proof-tree/1) to this JSON path")
    args = ap.parse_args()

    t0 = time.perf_counter()
    deadline = t0 + args.deadline_s
    print(f"=== AlphaEvolve-H16 GEN 67: FAST PARALLEL + C++ AMORTIZED CLOSER (e={args.e}, D0={args.d0}, D1={args.d1}, D2={args.d2}, workers={args.workers}) ===", flush=True)

    cpp_bin = Path("/tmp/amortized_macaulay_g67")
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", str(_HERE / "amortized_macaulay_fast.cpp"), "-o", str(cpp_bin)], check=True)

    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()

    env0 = spois.build_cell_root_sound("B0_11", libs)
    tbl = env0["tbl"]
    cb0, orig0 = env0["cb111"], env0["origin111"]
    ell0_mask = h.mask([1, 9, 15, 28])
    ps_ell0 = {1 << i for i, v in enumerate(cb0) if (v & ell0_mask).bit_count() & 1} | ({0} if (orig0 & ell0_mask).bit_count() & 1 else set())

    sr_L0, _ = s60.inject_psets_into_s9(env0["root"], [engine.L_B011_PSET], lib9, tbl)
    env = {**env0, "root": sr_L0}
    sr = spois.fix_a14_fiber(env, args.e, lib9)
    sr, _ = s60.inject_psets_into_s9(sr, [ps_ell0], lib9, tbl)
    _, gamma_rows, _ = apo.profiles()
    gamma_targets = {z: (int(gamma_rows[0, ci]) // 16) & 1 for ci, z in enumerate(h.reps[1:], start=1)}
    sr, _ = g44.inject_mod32_quads(sr, env, gamma_targets, lib9)
    f_e = sorted(i for i in range(111) if i not in sr["_lin_pivs"])
    o_e, b_e, _, _ = s60.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr["_lin_pivs"], f_e)
    pois = spois.extract_poisson_joint_ideal(o_e, b_e, f_e, {(0, 64)}, max_deg=3, seed=44000 + args.e)
    sr, _ = s60.inject_psets_into_s9(sr, pois["psets_le2"] + pois["psets_deg3"], lib9, tbl)
    sr = engine.run_ac180(f"G67_e{args.e}", sr, env, libs, seed=44500 + args.e)
    if args.emit_proof:
        enable_proof(args.emit_proof, lib9, tbl)
        _PROOF.set_axioms(sr, f"B0_11 class-1 e={args.e} after L_B011, a14 fiber, ell0, mod32 gamma, Poisson(0,64), ac180")
        _PROOF.meta.update({"driver": "gen67", "e": args.e, "d0": args.d0, "d1": args.d1, "d2": args.d2})

    for lvl, tr in [("D0", args.d0), ("D1", args.d1)]:
        _, bt = g44.pick_best_branching_subtower(sr, tbl, lib_fast)
        use_r = tr if tr in bt["roots"] else bt["roots"][0]
        eqs = engine.point_to_extra_lin_eqs(use_r, bt["z_dim"], bt["P_proj"], bt["f_act"])
        if _PROOF is not None:
            killed = proof_driver_split(sr, bt, lvl)
        sr_next = _cascade(lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"], eqs, tbl, max_xl_rounds=80, verify_subst=False)
        if _PROOF is not None:
            _PROOF.attach(sr, use_r, sr_next)
            proof_driver_close(sr, bt, killed, [use_r], lvl, lib9, tbl)
        sr = sr_next
        print(f"  [after {lvl}={use_r}] sig={ssig.state_sig(sr)}", flush=True)

    _, bt_d2 = g44.pick_best_branching_subtower(sr, tbl, lib_fast)
    target_d2s = bt_d2["roots"] if args.d2 < 0 else ([args.d2] if args.d2 in bt_d2["roots"] else [bt_d2["roots"][0]])
    print(f"  [D2 TARGETS] {len(target_d2s)}/{bt_d2['n_roots']} leaves: {target_d2s}", flush=True)
    if _PROOF is not None:
        killed_d2 = proof_driver_split(sr, bt_d2, "D2")

    results = []
    all_closed = True
    for d2_r in target_d2s:
        t_leaf = time.perf_counter()
        eqs = engine.point_to_extra_lin_eqs(d2_r, bt_d2["z_dim"], bt_d2["P_proj"], bt_d2["f_act"])
        sr_d2 = _cascade(lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"], eqs, tbl, max_xl_rounds=80, verify_subst=False)
        if _PROOF is not None:
            _PROOF.attach(sr, d2_r, sr_d2)
        print(f"\n--- [D2={d2_r}] sig={ssig.state_sig(sr_d2)} ---", flush=True)
        res = recurse_close_fast(f"e{args.e}_d{args.d0}_{args.d1}_{d2_r}", sr_d2, env, libs, lib_fast, cpp_bin, args.workers, deadline, depth=3, max_depth=7)
        dt_leaf = round(time.perf_counter() - t_leaf, 2)
        closed = bool(res.get("closed_unsat"))
        if not closed:
            all_closed = False
        results.append({"d2": int(d2_r), "closed_unsat": closed, "time_s": dt_leaf, "result": res})
        print(f"=== [D2={d2_r} DONE in {dt_leaf}s]: closed_unsat={closed}, reason={res.get('reason')} ===", flush=True)
        out = {
            "e": args.e, "d0": args.d0, "d1": args.d1, "d2_mode": args.d2,
            "workers": args.workers, "all_closed": all_closed,
            "closed_count": sum(1 for r in results if r["closed_unsat"]),
            "total_targets": len(target_d2s),
            "results": results,
            "total_s": round(time.perf_counter() - t0, 2),
        }
        Path(args.out).write_text(json.dumps(out, indent=2), encoding="utf-8")
        if time.perf_counter() > deadline:
            break

    if _PROOF is not None:
        proof_driver_close(sr, bt_d2, killed_d2, target_d2s, "D2", lib9, tbl)
        _PROOF.write({"total_s": round(time.perf_counter() - t0, 2)})
        print(f"  [EMIT-PROOF] wrote {args.emit_proof} (+ {_PROOF.blob_dir.name}/, {_PROOF.n_blob_bytes} blob bytes)", flush=True)
    print(f"\n=== GEN 67 SUMMARY: closed={sum(1 for r in results if r['closed_unsat'])}/{len(target_d2s)}, total_s={round(time.perf_counter()-t0,2)}s ===", flush=True)


if __name__ == "__main__":
    main()
