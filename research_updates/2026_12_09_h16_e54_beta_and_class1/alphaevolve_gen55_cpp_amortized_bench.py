#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 55 — C++ AMORTIZED MACAULAY ENGINE BENCHMARK ON B0_11 e=43!
Uses `s9.run_branch_cascade(..., max_xl_rounds=0)` (pure C linear substitution, 0.01s/leaf!)
to export ALL sibling leaves into `amortized_macaulay_fast.cpp` (-O3), then compares:
  - C++ Amortized XL3 (1 shared M_top RREF + millisecond specialization across ALL siblings)
  - vs full `s9.run_branch_cascade(..., max_xl_rounds=80)` baseline!
Tested on:
  1. e=43 D1 -> D2 (16 sibling leaves, D_free=82)
  2. e=43 D4 -> D5 (48 sibling leaves, D_free=59)
"""

import json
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
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen44_rk2_l3_close as g44


def pack_mon(m_mask, var_to_pos):
    """Pack active-var bitmask (deg 0..3) into u32 matching amortized_macaulay_fast.cpp."""
    if m_mask == 0:
        return 0
    vs = []
    tmp = m_mask
    while tmp:
        lb = tmp & -tmp
        vs.append(var_to_pos[lb.bit_length() - 1])
        tmp ^= lb
    vs.sort()
    if len(vs) == 1:
        return vs[0] + 1
    if len(vs) == 2:
        return (vs[0] + 1) | ((vs[1] + 1) << 8)
    return (vs[0] + 1) | ((vs[1] + 1) << 8) | ((vs[2] + 1) << 16)


def bench_level_cpp(label, sr_parent, bt, tbl, lib9, cpp_bin):
    t0 = time.perf_counter()
    f_act = bt["f_act"]
    z_dim = bt["z_dim"]
    roots = bt["roots"]
    n_leaves = len(roots)

    # Export all sibling leaves using s9's C substitution ONLY (max_xl_rounds=0!)
    t_sub0 = time.perf_counter()
    sub_states = []
    for z_root in roots:
        eqs = engine.point_to_extra_lin_eqs(z_root, z_dim, bt["P_proj"], f_act)
        st_sub = spois.s9.run_branch_cascade(
            lib9, sr_parent["_buf"], sr_parent["_quad_ids"], sr_parent["_cub_ids"],
            sr_parent["_lin_pivs"], eqs, tbl, max_xl_rounds=0, verify_subst=False
        )
        sub_states.append(st_sub)
    t_sub_s = round(time.perf_counter() - t_sub0, 3)

    # Check common free variables across all siblings (identical because P_proj is identical!)
    free_vars = sorted(i for i in range(111) if i not in sub_states[0]["_lin_pivs"])
    D_free = len(free_vars)
    var_to_pos = {v: idx for idx, v in enumerate(free_vars)}
    n_q = len(sub_states[0]["_quad_ids"])
    n_c = len(sub_states[0]["_cub_ids"])

    # Verify all leaves have identical free_vars, n_q, n_c (only possible if no extra linear eqs triggered at round 0)
    valid_leaves = [st for st in sub_states if (not st["closed_unsat"]) and len(st["_lin_pivs"]) == len(sub_states[0]["_lin_pivs"]) and len(st["_quad_ids"]) == n_q and len(st["_cub_ids"]) == n_c]
    pre_closed = sum(1 for st in sub_states if st["closed_unsat"])
    print(f"  [{label}] C-subst {n_leaves} leaves in {t_sub_s}s | D_free={D_free}, q={n_q}, c={n_c} | valid_uniform={len(valid_leaves)}/{n_leaves}, pre_closed={pre_closed}", flush=True)

    # Write binary input for C++ engine
    bin_path = Path(f"/tmp/amort_{label}.bin")
    t_io0 = time.perf_counter()
    with bin_path.open("wb") as fp:
        fp.write(struct.pack("<4i", D_free, n_q, n_c, len(valid_leaves)))
        for st in valid_leaves:
            buf = st["_buf"]
            for pid in st["_quad_ids"]:
                ps = spois.s9.row_to_pset(buf, pid, tbl)
                arr = [pack_mon(m, var_to_pos) for m in ps]
                fp.write(struct.pack("<i", len(arr)))
                if arr:
                    fp.write(struct.pack(f"<{len(arr)}I", *arr))
            for pid in st["_cub_ids"]:
                ps = spois.s9.row_to_pset(buf, pid, tbl)
                arr = [pack_mon(m, var_to_pos) for m in ps]
                fp.write(struct.pack("<i", len(arr)))
                if arr:
                    fp.write(struct.pack(f"<{len(arr)}I", *arr))
    t_io_s = round(time.perf_counter() - t_io0, 3)

    # Run C++ Amortized Macaulay Engine!
    proc = subprocess.run([str(cpp_bin), str(bin_path)], capture_output=True, text=True, check=True)
    cpp_res = json.loads(proc.stdout.strip().splitlines()[-1])
    print(f"  *** [C++ AMORT {label}] io={t_io_s}s | {cpp_res} ***", flush=True)

    # Run full s9 baseline on the SAME roots!
    t_s90 = time.perf_counter()
    s9_unsat = 0
    for z_root in roots:
        eqs = engine.point_to_extra_lin_eqs(z_root, z_dim, bt["P_proj"], f_act)
        st_full = spois.s9.run_branch_cascade(
            lib9, sr_parent["_buf"], sr_parent["_quad_ids"], sr_parent["_cub_ids"],
            sr_parent["_lin_pivs"], eqs, tbl, max_xl_rounds=80, verify_subst=False
        )
        if st_full["closed_unsat"]:
            s9_unsat += 1
    t_s9_s = round(time.perf_counter() - t_s90, 3)
    speedup = round(t_s9_s / max(0.001, cpp_res["cpp_total_s"] + t_sub_s), 2)
    print(f"  *** [S9 BASELINE {label}] {n_leaves} leaves in {t_s9_s}s (unsat={s9_unsat}/{n_leaves}) | C++ Amort speedup={speedup}x ***", flush=True)
    return {"label": label, "c_subst_s": t_sub_s, "io_s": t_io_s, "cpp": cpp_res, "s9_s": t_s9_s, "s9_unsat": s9_unsat, "speedup_x": speedup}


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 55: C++ AMORTIZED MACAULAY ENGINE BENCHMARK ===", flush=True)
    cpp_bin = Path("/tmp/amortized_macaulay_fast")
    subprocess.run(["g++", "-O3", "-march=native", str(_HERE / "amortized_macaulay_fast.cpp"), "-o", str(cpp_bin)], check=True)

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
    sr = spois.fix_a14_fiber(env, 43, lib9)
    sr, _ = s60.inject_psets_into_s9(sr, [ps_ell0], lib9, tbl)
    _, gamma_rows, _ = apo.profiles()
    gamma_targets = {z: (int(gamma_rows[0, ci]) // 16) & 1 for ci, z in enumerate(h.reps[1:], start=1)}
    sr, _ = g44.inject_mod32_quads(sr, env, gamma_targets, lib9)
    f_e = sorted(i for i in range(111) if i not in sr["_lin_pivs"])
    o_e, b_e, _, _ = s60.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr["_lin_pivs"], f_e)
    pois = spois.extract_poisson_joint_ideal(o_e, b_e, f_e, {(0, 64)}, max_deg=3, seed=44043)
    sr, _ = s60.inject_psets_into_s9(sr, pois["psets_le2"] + pois["psets_deg3"], lib9, tbl)
    sr = engine.run_ac180("G55_e43", sr, env, libs, seed=44543)

    out = {"benchmarks": []}
    for lvl, tr in [("D0", 0), ("D1", 8)]:
        _, bt = g44.pick_best_branching_subtower(sr, tbl, lib_fast)
        eqs = engine.point_to_extra_lin_eqs(tr, bt["z_dim"], bt["P_proj"], bt["f_act"])
        sr = s9.run_branch_cascade(lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"], eqs, tbl, max_xl_rounds=80, verify_subst=False)

    _, bt_d2 = g44.pick_best_branching_subtower(sr, tbl, lib_fast)
    out["benchmarks"].append(bench_level_cpp("e43_D1_to_D2", sr, bt_d2, tbl, lib9, cpp_bin))

    for lvl, tr in [("D2", 5), ("D3", 1), ("D4", 9)]:
        _, bt = g44.pick_best_branching_subtower(sr, tbl, lib_fast)
        use_r = tr if tr in bt["roots"] else bt["roots"][0]
        eqs = engine.point_to_extra_lin_eqs(use_r, bt["z_dim"], bt["P_proj"], bt["f_act"])
        sr = s9.run_branch_cascade(lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"], eqs, tbl, max_xl_rounds=80, verify_subst=False)

    _, bt_d5 = g44.pick_best_branching_subtower(sr, tbl, lib_fast)
    out["benchmarks"].append(bench_level_cpp("e43_D4_to_D5", sr, bt_d5, tbl, lib9, cpp_bin))

    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen55_cpp_amortized.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 55 DONE in {out['total_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
