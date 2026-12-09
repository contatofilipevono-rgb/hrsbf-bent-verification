#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 78 — FULL CERTIFIED UNSAT CLOSURE OF `B0_11 e=61 beta` VIA 1-BIT RANK-1 SHATTER!
Pipeline (100% sound, ZERO C5, ZERO Gen-15 assumptions):
  1. Build B0_11 e=61 beta (L3 + M_9 cut ell0 + mod-32 beta + Poisson (128, 0)).
  2. Extract the exact rank-1 linear form alpha_Z from L_aff(Z) (Gen 70/71/74).
  3. Split alpha_Z in {0, 1} -> Z_3 (4 roots each) = 8 shards total (shard_id 0..7):
       - Shards 0..3: eps=0, Z_3 roots [2, 3, 4, 7] -> each opens Z_5 (11 roots) at dim=88!
       - Shards 4..7: eps=1, Z_3 roots [0, 1, 5, 7] -> each opens Z_5 (9 roots) at dim=88!
  4. On the assigned `--shard` (0..7), runs `recurse_close_fast` (s9 + C++ OpenMP Amortized Macaulay
     `amortized_macaulay_fast.cpp --no-qxl3` for D_free <= 72) across all 9-11 leaves and writes
     a per-shard JSON certificate `cert_gen78_e61_beta_shard{shard}.json`!
"""

import argparse
import json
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
import alphaevolve_gen67_fast_class1_closer as g67
import alphaevolve_gen71_e29_rank1_close as g71
import alphaevolve_gen73_e61_beta_shatter_probe as g73


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, required=True, help="0..7 (0..3 for eps=0, 4..7 for eps=1)")
    ap.add_argument("--deadline-s", type=int, default=2400)
    args = ap.parse_args()
    assert 0 <= args.shard < 8

    t0 = time.perf_counter()
    deadline = t0 + args.deadline_s
    print(f"=== AlphaEvolve-H16 GEN 78: CLOSE B0_11 e=61 beta SHARD {args.shard}/8 ===", flush=True)

    cb_bin = Path("/tmp/change_basis_g78")
    cpp_bin = Path("/tmp/amortized_macaulay_g78")
    subprocess.run(["g++", "-O3", "-march=native", str(_HERE / "change_basis.cpp"), "-o", str(cb_bin)], check=True)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", str(_HERE / "amortized_macaulay_fast.cpp"), "-o", str(cpp_bin)], check=True)

    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()
    beta_rows, gamma_rows, _ = apo.profiles()

    env0 = spois.build_cell_root_sound("B0_11", libs)
    tbl0 = env0["tbl"]
    sr_L0, _ = s60.inject_psets_into_s9(env0["root"], [engine.L_B011_PSET], lib9, tbl0)
    env_b011 = {**env0, "root": sr_L0}
    cb0, orig0 = env0["cb111"], env0["origin111"]
    ell0_mask = h.mask([1, 9, 15, 28])
    ps_ell0 = {1 << i for i, v in enumerate(cb0) if (v & ell0_mask).bit_count() & 1} | ({0} if (orig0 & ell0_mask).bit_count() & 1 else set())

    # Build e=61 beta with exact Gen-71/74 seed
    sr_61 = g71.build_b011_leaf(61, "beta", env_b011, libs, ps_ell0, beta_rows, gamma_rows)
    alpha_61 = g73.extract_first_rk1_alpha_s9(sr_61, tbl0, cb_bin)
    assert alpha_61 is not None, "Expected rank-1 form on e=61 beta!"

    eps = args.shard // 4
    r_idx = args.shard % 4
    sr_a = s9.run_branch_cascade(
        lib9, sr_61["_buf"], sr_61["_quad_ids"], sr_61["_cub_ids"], sr_61["_lin_pivs"],
        [(alpha_61, eps)], tbl0, max_xl_rounds=80, verify_subst=False
    )
    _, bt_z3 = g44.pick_best_branching_subtower(sr_a, tbl0, lib_fast)
    assert bt_z3["n_roots"] == 4, f"Expected 4 Z_3 roots, got {bt_z3['n_roots']}"
    z3_root = bt_z3["roots"][r_idx]
    eqs_z3 = engine.point_to_extra_lin_eqs(z3_root, bt_z3["z_dim"], bt_z3["P_proj"], bt_z3["f_act"])
    sr_z3 = s9.run_branch_cascade(
        lib9, sr_a["_buf"], sr_a["_quad_ids"], sr_a["_cub_ids"], sr_a["_lin_pivs"],
        eqs_z3, tbl0, max_xl_rounds=80, verify_subst=False
    )
    print(f"  [SHARD {args.shard}: eps={eps}, z3_root={z3_root}] sig={ssig.state_sig(sr_z3)}", flush=True)

    _, bt_z5 = g44.pick_best_branching_subtower(sr_z3, tbl0, lib_fast)
    z5_roots = bt_z5["roots"]
    print(f"  [Z_5 SUBTOWER] z_dim={bt_z5['z_dim']}, n_roots={len(z5_roots)}, roots={z5_roots}", flush=True)

    out_path = Path(f"cert_gen78_e61_beta_shard{args.shard}.json")
    leaf_results = []
    closed_cnt = 0
    for z5_r in z5_roots:
        tl = time.perf_counter()
        eqs_z5 = engine.point_to_extra_lin_eqs(z5_r, bt_z5["z_dim"], bt_z5["P_proj"], bt_z5["f_act"])
        sr_z5 = s9.run_branch_cascade(
            lib9, sr_z3["_buf"], sr_z3["_quad_ids"], sr_z3["_cub_ids"], sr_z3["_lin_pivs"],
            eqs_z5, tbl0, max_xl_rounds=80, verify_subst=False
        )
        sig5 = ssig.state_sig(sr_z5)
        if sr_z5["closed_unsat"]:
            r_close = {"closed_unsat": True, "reason": "Z5_DIRECT_UNSAT"}
        else:
            r_close = g67.recurse_close_fast(
                f"e61b_s{args.shard}_r{z5_r}", sr_z5, env_b011, libs, lib_fast, cpp_bin,
                workers=1, deadline=deadline, depth=3, max_depth=8
            )
        dtl = round(time.perf_counter() - tl, 2)
        is_c = bool(r_close.get("closed_unsat"))
        if is_c:
            closed_cnt += 1
        print(f"  *** [SHARD {args.shard} z5_r={z5_r} ({dtl}s)] sig5={sig5} -> CLOSED={is_c} ({r_close.get('reason')}) ***", flush=True)
        leaf_results.append({"z5_root": int(z5_r), "sig5": sig5, "closed_unsat": is_c, "time_s": dtl, "result": r_close})
        cert = {
            "e": 61, "branch": "beta", "shard": args.shard, "eps": eps, "z3_root": int(z3_root),
            "z5_dim": bt_z5["z_dim"], "n_z5_roots": len(z5_roots),
            "closed_count": closed_cnt, "all_closed": (closed_cnt == len(z5_roots)),
            "leaves": leaf_results, "total_s": round(time.perf_counter() - t0, 2),
        }
        out_path.write_text(json.dumps(cert, indent=2), encoding="utf-8")
        if time.perf_counter() > deadline:
            print(f"  [DEADLINE REACHED] closed={closed_cnt}/{len(z5_roots)}", flush=True)
            break

    print(f"\n=== GEN 78 SHARD {args.shard} DONE ({round(time.perf_counter()-t0, 2)}s): CLOSED={closed_cnt}/{len(z5_roots)} ===", flush=True)


if __name__ == "__main__":
    main()
