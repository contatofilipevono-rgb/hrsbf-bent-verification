#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 87 — CERTIFIED UNSAT CLOSURE OF `B0_11 e=29 beta` & `e=61 beta` VIA ASTRA 1-BIT CUT B!
Astra (Gen 87) proved that cutting the SINGLE 1-bit form:
  CUT_B = 0x952000640462025410100094340
on BOTH `B0_11 e=29 beta` AND `B0_11 e=61 beta` opens `Z_3` with ONLY 4 roots per side = 8 leaves TOTAL!
(A 1,032x reduction on `e=61 beta` from 8,256 Z_14 roots to 8 Z_3 leaves!)

This script closes leaf `--leaf-idx` (0..7: eps = leaf_idx // 4, z3_idx = leaf_idx % 4) of `--e` (29 or 61)
using our Gen 84b engine (s9 + C++ OpenMP Amortized Macaulay + 4-bit M4RI+OpenMP XL3-QUAD 0.98x + Polar-Rank-4 Symplectic Fallback)!
"""

import argparse
import json
import os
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

CUT_MASKS = {
    (3, "beta"): 0x42880410102045100000110440,
    (3, "gamma"): 0x9119c0a50d648e07345443a4700,
    (35, "beta"): 0x42880410102045100000110440,
    (35, "gamma"): 0x9119c0a50d648e07345443a4700,
    (29, "beta"): 0x952000640462025410100094340,
    (29, "gamma"): 0x42880410102045100000110440,
    (61, "beta"): 0x952000640462025410100094340,
    (61, "gamma"): 0x9119c0a50d648e07345443a4700,
}

EXTRA_CUT_MASKS = {}

# Gen 104 (Astra H16_macro / H16_B0_Gen104_Replay): Aut(C16)-invariant weight-2 cut 0x40000800000000000000000
GEN104_B0_EXTRA_CUTS = {
    (35, "beta"): 0x40000800000000000000000,
    (35, "gamma"): 0x40000800000000000000000,
    (61, "gamma"): 0x40000800000000000000000,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--e", type=int, required=True, choices=[3, 29, 35, 61], help="Sector e=3, 29, 35, or 61")
    ap.add_argument("--branch", type=str, default="beta", choices=["beta", "gamma"], help="beta or gamma")
    ap.add_argument("--leaf-idx", type=int, required=True, help="Leaf index (0..7 for Z_3, 0..63 for Z_8)")
    ap.add_argument("--no-extra-cut", action="store_true", help="Disable automatic second cut")
    ap.add_argument("--child-shard", type=int, default=0, help="Gen 93 child shard index (0..num-child-shards-1)")
    ap.add_argument("--num-child-shards", type=int, default=1, help="Gen 93 number of disjoint child shards for this leaf")
    ap.add_argument("--skip-roots", type=str, default="", help="Comma-separated already-certified child roots to skip")
    ap.add_argument("--deadline-s", type=int, default=2700)
    ap.add_argument("--emit-proof", type=str, default="", help="Emit zero-trust h16-proof-tree/1 JSON (+ .blobs/)")
    args = ap.parse_args()

    cut_mask = CUT_MASKS[(args.e, args.branch)]
    extra_cut = None if args.no_extra_cut else EXTRA_CUT_MASKS.get((args.e, args.branch))
    if extra_cut is None and not args.no_extra_cut and os.environ.get("H16_GEN104", "0") == "1":
        extra_cut = GEN104_B0_EXTRA_CUTS.get((args.e, args.branch))
    n_per_side = 4  # ALL 8 B0_11 Class II branches now open Z_3 (4 roots/side = 8 leaves)!
    eps = args.leaf_idx // n_per_side
    z_idx = args.leaf_idx % n_per_side
    t0 = time.perf_counter()
    deadline = t0 + args.deadline_s
    print(f"=== AlphaEvolve-H16 GEN 90: CLOSE B0_11 e={args.e} {args.branch} (leaf={args.leaf_idx}/{2*n_per_side} -> eps={eps}, z_idx={z_idx}/{n_per_side}, extra_cut={hex(extra_cut) if extra_cut else None}) ===", flush=True)

    cpp_bin = Path(f"/tmp/amortized_macaulay_g87_{os.getpid()}")
    subprocess.run(
        ["g++", "-O3", "-march=native", "-fopenmp", str(_HERE / "amortized_macaulay_fast.cpp"), "-o", str(cpp_bin)],
        check=True,
    )

    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()
    beta_rows, gamma_rows, _ = apo.profiles()

    env0 = spois.build_cell_root_sound("B0_11", libs)
    tbl0 = env0["tbl"]
    PR = g67.enable_proof(args.emit_proof, lib9, tbl0) if args.emit_proof else None
    sr_L0, _ = s60.inject_psets_into_s9(env0["root"], [engine.L_B011_PSET], lib9, tbl0)
    env_b011 = {**env0, "root": sr_L0}
    cb0, orig0 = env0["cb111"], env0["origin111"]
    ell0_mask = h.mask([1, 9, 15, 28])
    ps_ell0 = {1 << i for i, v in enumerate(cb0) if (v & ell0_mask).bit_count() & 1} | ({0} if (orig0 & ell0_mask).bit_count() & 1 else set())

    sr_leaf = g71.build_b011_leaf(args.e, args.branch, env_b011, libs, ps_ell0, beta_rows, gamma_rows)
    print(f"  [e={args.e} {args.branch} root] sig={ssig.state_sig(sr_leaf)}", flush=True)

    sr_b = s9.run_branch_cascade(
        lib9, sr_leaf["_buf"], sr_leaf["_quad_ids"], sr_leaf["_cub_ids"], sr_leaf["_lin_pivs"],
        [(cut_mask, eps)], tbl0, max_xl_rounds=80, verify_subst=False
    )
    _, bt_z3 = g44.pick_best_branching_subtower(sr_b, tbl0, lib_fast)
    assert bt_z3 and bt_z3["n_roots"] == n_per_side, f"Expected {n_per_side} roots, got {bt_z3}"
    z3_r = int(bt_z3["roots"][z_idx])
    print(f"  [CUT eps={eps}] sig={ssig.state_sig(sr_b)} -> Z_{bt_z3['z_dim']}(r={n_per_side}), target z_r={z3_r}", flush=True)

    eqs_z3 = engine.point_to_extra_lin_eqs(z3_r, bt_z3["z_dim"], bt_z3["P_proj"], bt_z3["f_act"])
    sr_z3 = s9.run_branch_cascade(
        lib9, sr_b["_buf"], sr_b["_quad_ids"], sr_b["_cub_ids"], sr_b["_lin_pivs"],
        eqs_z3, tbl0, max_xl_rounds=80, verify_subst=False
    )
    sig_z3 = ssig.state_sig(sr_z3)
    print(f"  [e={args.e} {args.branch} eps={eps} z_r={z3_r}] sig={sig_z3}", flush=True)

    tl = time.perf_counter()
    skip_roots = [int(x) for x in args.skip_roots.split(",") if x.strip()] if args.skip_roots.strip() else None
    cs_sfx = f"_cs{args.child_shard}of{args.num_child_shards}" if args.num_child_shards > 1 else ""
    if sr_z3["closed_unsat"]:
        r_close = {"closed_unsat": True, "reason": "Z_DIRECT_UNSAT"}
    elif extra_cut is not None:
        # Apply second 1-bit cut across both eps_a in (0, 1)
        if PR is not None:
            PR.begin_split(sr_z3, "EXTRA-CUT", [extra_cut])
        r_close = {"closed_unsat": True, "reason": "EXTRA_CUT_BOTH_CLOSED", "sides": []}
        for eps_a in (0, 1):
            sr_a = g67._cascade(
                lib9, sr_z3["_buf"], sr_z3["_quad_ids"], sr_z3["_cub_ids"], sr_z3["_lin_pivs"],
                [(extra_cut, eps_a)], tbl0, max_xl_rounds=80, verify_subst=False
            )
            if PR is not None:
                PR.attach(sr_z3, eps_a, sr_a)
            print(f"  [EXTRA_CUT eps_a={eps_a}] sig={ssig.state_sig(sr_a)}", flush=True)
            if sr_a["closed_unsat"]:
                ra = {"closed_unsat": True, "reason": f"EXTRA_CUT_e{eps_a}_DIRECT_UNSAT"}
            else:
                ckpt_name = f"ckpt_gen104_e{args.e}{args.branch[0]}_leaf{args.leaf_idx}_a{eps_a}{cs_sfx}.json"
                ra = g67.recurse_close_fast(
                    f"e{args.e}{args.branch[0]}_e{eps}_r{z3_r}_a{eps_a}", sr_a, env_b011, libs, lib_fast, cpp_bin,
                    workers=1, deadline=deadline, depth=3, max_depth=24,
                    child_shard=args.child_shard, num_child_shards=args.num_child_shards,
                    ckpt_path=ckpt_name, skip_roots=skip_roots
                )
            del sr_a
            r_close["sides"].append({"eps_a": eps_a, "closed": bool(ra.get("closed_unsat")), "reason": ra.get("reason")})
            if not ra.get("closed_unsat"):
                r_close["closed_unsat"] = False
                r_close["reason"] = f"EXTRA_CUT_OPEN_a{eps_a}:{ra.get('reason')}"
                break
        if PR is not None and r_close["closed_unsat"]:
            PR.complete_split(sr_z3, lib9, tbl0)
    else:
        ckpt_name = f"ckpt_gen93_e{args.e}{args.branch[0]}_leaf{args.leaf_idx}_cs{args.child_shard}of{args.num_child_shards}.json"
        r_close = g67.recurse_close_fast(
            f"e{args.e}{args.branch[0]}_e{eps}_r{z3_r}", sr_z3, env_b011, libs, lib_fast, cpp_bin,
            workers=1, deadline=deadline, depth=2, max_depth=24,
            child_shard=args.child_shard, num_child_shards=args.num_child_shards,
            ckpt_path=ckpt_name, skip_roots=skip_roots
        )
    dtl = round(time.perf_counter() - tl, 2)
    is_c = bool(r_close.get("closed_unsat"))
    print(f"  *** [e={args.e} {args.branch} leaf={args.leaf_idx} cs={args.child_shard}/{args.num_child_shards} eps={eps} z_r={z3_r} ({dtl}s)] CLOSED={is_c} ({r_close.get('reason')}) ***", flush=True)

    cs_sfx = f"_cs{args.child_shard}of{args.num_child_shards}" if args.num_child_shards > 1 else ""
    out_path = Path(f"cert_gen87_e{args.e}{args.branch[0]}_leaf{args.leaf_idx}{cs_sfx}.json")
    cert = {
        "e": args.e, "branch": args.branch, "cut_mask": hex(cut_mask),
        "extra_cut": hex(extra_cut) if extra_cut else None,
        "leaf_idx": args.leaf_idx, "eps": eps, "z_idx": z_idx, "z_root": z3_r,
        "child_shard": args.child_shard, "num_child_shards": args.num_child_shards,
        "sig": sig_z3, "closed_unsat": is_c, "time_s": dtl, "result": r_close,
        "total_s": round(time.perf_counter() - t0, 2),
    }
    out_path.write_text(json.dumps(cert, indent=2), encoding="utf-8")
    print(f"\n=== GEN 87 (e={args.e} {args.branch}, leaf={args.leaf_idx}/8) DONE ({cert['total_s']}s): CLOSED={is_c} ===", flush=True)
    if PR is not None:
        PR.write(sr_z3)
        print(f"  [EMIT-PROOF] wrote {args.emit_proof} (+ {PR.blob_dir.name}/, {PR.n_blob_bytes} blob bytes)", flush=True)


if __name__ == "__main__":
    main()
