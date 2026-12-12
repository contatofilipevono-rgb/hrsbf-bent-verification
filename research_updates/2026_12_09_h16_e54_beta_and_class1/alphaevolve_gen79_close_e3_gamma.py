#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 79 — CERTIFIED UNSAT CLOSURE OF `B0_11 e=3 gamma` VIA 1-BIT RANK-1 SHATTER!
Gen 73 & Gen 74 proved that on B0_11 e=3 gamma:
  - L_aff(Z) has 3 rank-1 rows all sharing ONE 1-bit form alpha_Z!
  - Cutting alpha_Z in {0, 1} COMPLETELY ELIMINATES the 8,256-root Z_14 tower:
    both branches jump to quads=33 and open Z_8 (32 roots), and ALL 64 leaves drop to (dim=88, quads=39)
    with ONLY 16-root Z_6/Z_5 subtowers!
Gen 79 closes `--z8-idx` (0..31) under `--eps` (0 or 1) using s9 + C++ OpenMP Amortized Macaulay
(`amortized_macaulay_fast.cpp --no-qxl3`, D_free <= 72) and writes per-leaf JSON certificates!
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
import alphaevolve_gen73_e61_beta_shatter_probe as g73


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eps", type=int, default=0, help="0 or 1 for alpha_Z cut")
    ap.add_argument("--z8-idx", type=int, required=True, help="Index 0..31 into Z_8 roots")
    ap.add_argument("--d2-idx", type=int, default=-1, help="-1 for all 16 D2 roots, or 0..15 for a single D2 leaf")
    ap.add_argument("--child-shard", type=int, default=0, help="Gen 93 child shard index")
    ap.add_argument("--num-child-shards", type=int, default=1, help="Gen 93 number of disjoint child shards")
    ap.add_argument("--skip-roots", type=str, default="", help="Comma-separated already-certified child roots to skip")
    ap.add_argument("--deadline-s", type=int, default=2400)
    ap.add_argument("--emit-proof", type=str, default="", help="write a zero-trust proof tree (h16-proof-tree/1) to this JSON path")
    args = ap.parse_args()

    t0 = time.perf_counter()
    deadline = t0 + args.deadline_s
    print(f"=== AlphaEvolve-H16 GEN 79: CLOSE B0_11 e=3 gamma (eps={args.eps}, z8_idx={args.z8_idx}/32) ===", flush=True)

    cb_bin = Path(f"/tmp/change_basis_g79_{os.getpid()}")
    cpp_bin = Path(f"/tmp/amortized_macaulay_g79_{os.getpid()}")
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

    sr_3g = g71.build_b011_leaf(3, "gamma", env_b011, libs, ps_ell0, beta_rows, gamma_rows)
    alpha_3g = g73.extract_first_rk1_alpha_s9(sr_3g, tbl0, cb_bin)
    assert alpha_3g is not None, "Expected rank-1 form on e=3 gamma!"
    PR = None
    if args.emit_proof:
        PR = g67.enable_proof(args.emit_proof, lib9, tbl0)
        PR.set_axioms(sr_3g, "B0_11 e=3 gamma leaf (L_B011, a14 fiber e=3, ell0, mod32 gamma, Poisson (0,64))")
        PR.meta.update({"driver": "gen79", "eps": args.eps, "z8_idx": args.z8_idx, "d2_idx": args.d2_idx,
                        "child_shard": args.child_shard, "num_child_shards": args.num_child_shards})
        PR.begin_split(sr_3g, "ALPHA-CUT", [alpha_3g])

    sr_a = g67._cascade(
        lib9, sr_3g["_buf"], sr_3g["_quad_ids"], sr_3g["_cub_ids"], sr_3g["_lin_pivs"],
        [(alpha_3g, args.eps)], tbl0, max_xl_rounds=80, verify_subst=False
    )
    if PR is not None:
        PR.attach(sr_3g, args.eps, sr_a)
        PR.complete_split(sr_3g, lib9, tbl0, out_of_scope={1 - args.eps: f"driver: eps={1 - args.eps} run separately"})
    _, bt_z8 = g44.pick_best_branching_subtower(sr_a, tbl0, lib_fast)
    assert bt_z8["n_roots"] == 32, f"Expected 32 Z_8 roots, got {bt_z8['n_roots']}"
    z8_r = bt_z8["roots"][args.z8_idx]
    eqs_z8 = engine.point_to_extra_lin_eqs(z8_r, bt_z8["z_dim"], bt_z8["P_proj"], bt_z8["f_act"])
    if PR is not None:
        killed_z8 = g67.proof_driver_split(sr_a, bt_z8, "Z8")
    sr_z8 = g67._cascade(
        lib9, sr_a["_buf"], sr_a["_quad_ids"], sr_a["_cub_ids"], sr_a["_lin_pivs"],
        eqs_z8, tbl0, max_xl_rounds=80, verify_subst=False
    )
    if PR is not None:
        PR.attach(sr_a, z8_r, sr_z8)
        g67.proof_driver_close(sr_a, bt_z8, killed_z8, [z8_r], "Z8", lib9, tbl0)
    sig_z8 = ssig.state_sig(sr_z8)
    print(f"  [eps={args.eps}, z8_idx={args.z8_idx}, z8_r={z8_r}] sig={sig_z8}", flush=True)

    _, bt_d2 = g44.pick_best_branching_subtower(sr_z8, tbl0, lib_fast)
    d2_roots_all = bt_d2["roots"]
    cs_sfx = f"_cs{args.child_shard}of{args.num_child_shards}" if args.num_child_shards > 1 else ""
    if args.d2_idx >= 0:
        d2_roots = [d2_roots_all[args.d2_idx]]
        out_path = Path(f"cert_gen79_e3g_eps{args.eps}_z8i{args.z8_idx}_d2i{args.d2_idx}{cs_sfx}.json")
    else:
        d2_roots = d2_roots_all
        out_path = Path(f"cert_gen79_e3g_eps{args.eps}_z8i{args.z8_idx}{cs_sfx}.json")
    print(f"  [D2 SUBTOWER] z_dim={bt_d2['z_dim']}, n_roots={len(d2_roots_all)}, target={d2_roots}", flush=True)
    if PR is not None:
        killed_d2 = g67.proof_driver_split(sr_z8, bt_d2, "D2")
    leaves = []
    closed_cnt = 0
    for d2_r in d2_roots:
        tl = time.perf_counter()
        eqs_d2 = engine.point_to_extra_lin_eqs(d2_r, bt_d2["z_dim"], bt_d2["P_proj"], bt_d2["f_act"])
        sr_d2 = g67._cascade(
            lib9, sr_z8["_buf"], sr_z8["_quad_ids"], sr_z8["_cub_ids"], sr_z8["_lin_pivs"],
            eqs_d2, tbl0, max_xl_rounds=80, verify_subst=False
        )
        if PR is not None:
            PR.attach(sr_z8, d2_r, sr_d2)
        sig_d2 = ssig.state_sig(sr_d2)
        if sr_d2["closed_unsat"]:
            r_close = {"closed_unsat": True, "reason": "D2_DIRECT_UNSAT"}
        else:
            skip_roots = [int(x) for x in args.skip_roots.split(",") if x.strip()] if args.skip_roots.strip() else None
            ckpt_name = f"ckpt_gen93_e3g_e{args.eps}_z{args.z8_idx}_d2r{d2_r}{cs_sfx}.json"
            r_close = g67.recurse_close_fast(
                f"e3g_e{args.eps}_z{args.z8_idx}_r{d2_r}", sr_d2, env_b011, libs, lib_fast, cpp_bin,
                workers=1, deadline=deadline, depth=3, max_depth=24,
                child_shard=args.child_shard, num_child_shards=args.num_child_shards,
                ckpt_path=ckpt_name, skip_roots=skip_roots
            )
        dtl = round(time.perf_counter() - tl, 2)
        is_c = bool(r_close.get("closed_unsat"))
        if is_c:
            closed_cnt += 1
        print(f"  *** [z8_idx={args.z8_idx} d2_r={d2_r} ({dtl}s)] sig={sig_d2} -> CLOSED={is_c} ({r_close.get('reason')}) ***", flush=True)
        leaves.append({"d2_root": int(d2_r), "sig": sig_d2, "closed_unsat": is_c, "time_s": dtl, "result": r_close})
        cert = {
            "e": 3, "branch": "gamma", "eps": args.eps, "z8_idx": args.z8_idx, "z8_root": int(z8_r),
            "d2_z_dim": bt_d2["z_dim"], "n_d2_roots": len(d2_roots),
            "closed_count": closed_cnt, "all_closed": (closed_cnt == len(d2_roots)),
            "leaves": leaves, "total_s": round(time.perf_counter() - t0, 2),
        }
        out_path.write_text(json.dumps(cert, indent=2), encoding="utf-8")
        if time.perf_counter() > deadline:
            print(f"  [DEADLINE REACHED] closed={closed_cnt}/{len(d2_roots)}", flush=True)
            break

    if PR is not None:
        g67.proof_driver_close(sr_z8, bt_d2, killed_d2, d2_roots, "D2", lib9, tbl0)
        PR.write({"total_s": round(time.perf_counter() - t0, 2)})
        print(f"  [EMIT-PROOF] wrote {args.emit_proof} (+ {PR.blob_dir.name}/, {PR.n_blob_bytes} blob bytes)", flush=True)
    print(f"\n=== GEN 79 (eps={args.eps}, z8_idx={args.z8_idx}) DONE ({round(time.perf_counter()-t0, 2)}s): CLOSED={closed_cnt}/{len(d2_roots)} ===", flush=True)


if __name__ == "__main__":
    main()
