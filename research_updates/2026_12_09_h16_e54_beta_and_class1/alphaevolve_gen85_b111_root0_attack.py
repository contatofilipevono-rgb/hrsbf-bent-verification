#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 85 — CERTIFIED UNSAT ATTACK ON `B1_11 leaf91 Z_2 root=0`!
Uses Astra's proven exact 1-bit polar-rank-4 cut (`0x4420c0400980041102200000000`) on `Z_2 root=0`:
  - Both branches eps in {0, 1} jump to (dim=88, quads=25) and open Z_6 (16 roots each = 32 leaves total!).
  - Attacks all 32 leaves across 8 parallel runners (4 leaves/runner) using Gen 84
    (s9 + C++ OpenMP Amortized Macaulay + 4-bit M4RI+OpenMP XL3-QUAD 0.98x + Polar-Rank-4 Symplectic Fallback)!
"""

import argparse
import gzip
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
import b111_census as bc
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen44_rk2_l3_close as g44
import alphaevolve_gen67_fast_class1_closer as g67

CUT1_MASKS = {
    0: 0x4420c0400980041102200000000,  # Z_6 (16 roots/side = 32 leaves)
    1: 0x6976c1846a1e886190d900000000,  # Z_3 (4 roots/side = 8 leaves!)
    3: 0x6976c1846a1e886190d900000000,  # Z_3 (4 roots/side = 8 leaves!)
}

# Gen 104 (Astra H16_Transfer): 111-var cut M (valid on 32/32 C1p/C3p) + selective L on the 10 seletivo.csv tuples
GEN104_B1_M = 0x515492af3164a4aaa0000000000
GEN104_B1_L = 0x900382d65628647d60000000000
GEN104_SELECTIVE_10 = frozenset({
    (1, 1, 0), (1, 1, 1), (1, 2, 0), (1, 3, 1), (1, 5, 0),
    (1, 5, 1), (1, 6, 1), (3, 0, 0), (3, 1, 0), (3, 2, 0),
})


def gen104_b1_selective_cut(z2_root, strict_idx, bit_m):
    """Return Gen 104 L cut mask iff (z2_root, strict_idx, bit_m) is in Astra's 10-case seletivo table."""
    return GEN104_B1_L if (int(z2_root), int(strict_idx), int(bit_m)) in GEN104_SELECTIVE_10 else None


def load_psets(entries):
    return [{int(hx, 16) for hx in item["terms_111"]} for item in entries if item.get("terms_111")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--z2-root", type=int, default=0, choices=[0, 1, 3], help="Z_2 root (0, 1, or 3)")
    ap.add_argument("--shard", type=int, default=0, help="Shard 0..7")
    ap.add_argument("--num-shards", type=int, default=8)
    ap.add_argument("--child-shard", type=int, default=0, help="Gen 93b child shard index")
    ap.add_argument("--num-child-shards", type=int, default=1, help="Gen 93b number of disjoint child shards")
    ap.add_argument("--skip-roots", type=str, default="", help="Comma-separated already-certified child roots to skip")
    ap.add_argument("--deadline-s", type=int, default=2700)
    ap.add_argument("--emit-proof", type=str, default="", help="Emit zero-trust h16-proof-tree/1 JSON (+ .blobs/)")
    args = ap.parse_args()

    cut1_mask = CUT1_MASKS[args.z2_root]
    t0 = time.perf_counter()
    deadline = t0 + args.deadline_s
    print(f"=== AlphaEvolve-H16 GEN 91: B1_11 leaf91 Z_2 root={args.z2_root} ATTACK (cut={hex(cut1_mask)}, shard={args.shard}/{args.num_shards}) ===", flush=True)

    cpp_bin = Path(f"/tmp/amortized_macaulay_g85_{os.getpid()}")
    subprocess.run(
        ["g++", "-O3", "-march=native", "-fopenmp", str(_HERE / "amortized_macaulay_fast.cpp"), "-o", str(cpp_bin)],
        check=True,
    )

    with gzip.open(_HERE / "astra_gen44_inject.json.gz", "rt", encoding="utf-8") as fp:
        inj_data = json.load(fp)

    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()
    PR = g67.enable_proof(args.emit_proof, lib9, None) if args.emit_proof else None

    Path("gen35").mkdir(exist_ok=True)
    patterns = bc.audited_profiles()
    env1 = spois.build_cell_root_sound("B1_11", libs)
    root1, tbl1 = env1["root"], env1["tbl"]
    if PR is not None:
        PR.tbl = tbl1
    start1, direct1 = env1["origin111"], env1["cb111"]
    value, form = bc.symmetry(1, "label")
    extra = [(h.mapv(direct1, f), h.dot(f, value ^ start1)) for f in env1["a14_forms"]]
    extra.append((h.mapv(direct1, form), h.dot(form, start1)))
    st = s9.run_branch_cascade(lib9, root1["_buf"], root1["_quad_ids"], root1["_cub_ids"], root1["_lin_pivs"],
                               extra, tbl1, max_xl_rounds=25, verify_subst=True)
    act = sorted(set(range(111)) - st["_lin_pivs"].keys())
    _, _, y, dx = s60.build_affine_tt_basis(env1["o_tt_111"], env1["b_tt_111"], st["_lin_pivs"], act)
    _, _, common, _ = bc.conditions(start1 ^ h.xor_selected(direct1, y), [h.xor_selected(direct1, v) for v in dx], act, patterns)
    known = [s9.row_to_pset(st["_buf"], idx, tbl1) for idx in st["_quad_ids"]]
    sr_r1, _ = s60.inject_psets_into_s9(st, [common[i] for i in bc.rank_basis(common, known)], lib9, tbl1)

    tw1 = engine.extract_full_tower(sr_r1, tbl1, lib_fast, verify_zt=True)
    lf1 = next(l for l in reversed(tw1["levels"]) if l["q_mons"] and l["z_dim"])
    sr_z3 = s9.run_branch_cascade(lib9, sr_r1["_buf"], sr_r1["_quad_ids"], sr_r1["_cub_ids"], sr_r1["_lin_pivs"],
                                  engine.point_to_extra_lin_eqs(1, lf1["z_dim"], lf1["P_proj"], tw1["f_act"]),
                                  tbl1, max_xl_rounds=25, verify_subst=False)
    tw2 = engine.extract_full_tower(sr_z3, tbl1, lib_fast, verify_zt=True)
    lf2 = next(l for l in reversed(tw2["levels"]) if l["q_mons"] and l["z_dim"])
    sr_leaf91 = s9.run_branch_cascade(lib9, sr_z3["_buf"], sr_z3["_quad_ids"], sr_z3["_cub_ids"], sr_z3["_lin_pivs"],
                                      engine.point_to_extra_lin_eqs(4, lf2["z_dim"], lf2["P_proj"], tw2["f_act"]),
                                      tbl1, max_xl_rounds=25, verify_subst=False)

    ps_b1 = load_psets(inj_data["B1_e1_Z3_1_Z6_4"]["reference_plus_new"])
    sr_b1, chg_b1 = s60.inject_psets_into_s9(sr_leaf91, ps_b1, lib9, tbl1)
    _, bt_z2 = g44.pick_best_branching_subtower(sr_b1, tbl1, lib_fast)
    assert bt_z2 and args.z2_root in bt_z2["roots"], f"Expected Z_2 root={args.z2_root}, got {bt_z2}"
    eqs0 = engine.point_to_extra_lin_eqs(args.z2_root, bt_z2["z_dim"], bt_z2["P_proj"], bt_z2["f_act"])
    sr_r0 = s9.run_branch_cascade(lib9, sr_b1["_buf"], sr_b1["_quad_ids"], sr_b1["_cub_ids"], sr_b1["_lin_pivs"],
                                  eqs0, tbl1, max_xl_rounds=80, verify_subst=False)
    print(f"  [B1_11 Z_2 root={args.z2_root}] sig={ssig.state_sig(sr_r0)}", flush=True)

    # Enumerate all leaves: eps in {0, 1} x Z_k roots (32 for root=0, 8 for root=1/3!)
    tasks = []
    sr_eps_map = {}
    bt_eps_map = {}
    for eps in (0, 1):
        sr_e = s9.run_branch_cascade(
            lib9, sr_r0["_buf"], sr_r0["_quad_ids"], sr_r0["_cub_ids"], sr_r0["_lin_pivs"],
            [(cut1_mask, eps)], tbl1, max_xl_rounds=80, verify_subst=False
        )
        _, bt_z6 = g44.pick_best_branching_subtower(sr_e, tbl1, lib_fast)
        print(f"  [CUT1 eps={eps}] sig={ssig.state_sig(sr_e)} -> Z_{bt_z6['z_dim']}(r={bt_z6['n_roots']})", flush=True)
        sr_eps_map[eps] = sr_e
        bt_eps_map[eps] = bt_z6
        for r_idx, z_r in enumerate(bt_z6["roots"]):
            tasks.append((eps, r_idx, int(z_r)))

    my_tasks = [t for idx, t in enumerate(tasks) if idx % args.num_shards == args.shard]
    print(f"  [SHARD {args.shard}/{args.num_shards}] total_leaves={len(tasks)}, assigned={len(my_tasks)}", flush=True)

    cs_sfx = f"_cs{args.child_shard}of{args.num_child_shards}" if args.num_child_shards > 1 else ""
    skip_roots = [int(x) for x in args.skip_roots.split(",") if x.strip()] if args.skip_roots.strip() else None
    out_path = Path(f"cert_gen85_b111_root{args.z2_root}_s{args.shard}{cs_sfx}.json")
    leaves = []
    closed_cnt = 0
    for eps, r_idx, z_r in my_tasks:
        tl = time.perf_counter()
        sr_e = sr_eps_map[eps]
        bt_z6 = bt_eps_map[eps]
        eqs_z6 = engine.point_to_extra_lin_eqs(z_r, bt_z6["z_dim"], bt_z6["P_proj"], bt_z6["f_act"])
        sr_lf = s9.run_branch_cascade(
            lib9, sr_e["_buf"], sr_e["_quad_ids"], sr_e["_cub_ids"], sr_e["_lin_pivs"],
            eqs_z6, tbl1, max_xl_rounds=80, verify_subst=False
        )
        sig_lf = ssig.state_sig(sr_lf)
        if sr_lf["closed_unsat"]:
            res = {"closed_unsat": True, "reason": "ZK_DIRECT_UNSAT"}
        elif os.environ.get("H16_GEN104", "0") == "1" and args.z2_root in (1, 3):
            if PR is not None:
                PR.begin_split(sr_lf, "GEN104-M", [GEN104_B1_M])
            res = {"closed_unsat": True, "reason": "GEN104_M_BOTH_CLOSED", "sides": []}
            for bit_m in (0, 1):
                sr_m = g67._cascade(
                    lib9, sr_lf["_buf"], sr_lf["_quad_ids"], sr_lf["_cub_ids"], sr_lf["_lin_pivs"],
                    [(GEN104_B1_M, bit_m)], tbl1, max_xl_rounds=80, verify_subst=False
                )
                if PR is not None:
                    PR.attach(sr_lf, bit_m, sr_m)
                if sr_m["closed_unsat"]:
                    rm = {"closed_unsat": True, "reason": f"GEN104_M{bit_m}_DIRECT_UNSAT"}
                else:
                    ckpt_name = f"ckpt_gen104_b1r{args.z2_root}_s{args.shard}_z{z_r}_m{bit_m}{cs_sfx}.json"
                    rm = g67.recurse_close_fast(
                        f"b1r{args.z2_root}_e{eps}_z{z_r}_m{bit_m}", sr_m, env1, libs, lib_fast, cpp_bin,
                        workers=1, deadline=deadline, depth=4, max_depth=24,
                        child_shard=args.child_shard, num_child_shards=args.num_child_shards,
                        ckpt_path=ckpt_name, skip_roots=skip_roots
                    )
                del sr_m
                res["sides"].append({"bit_m": bit_m, "closed": bool(rm.get("closed_unsat")), "reason": rm.get("reason")})
                if not rm.get("closed_unsat"):
                    res["closed_unsat"] = False
                    res["reason"] = f"GEN104_M{bit_m}_OPEN:{rm.get('reason')}"
                    break
            if PR is not None and res["closed_unsat"]:
                PR.complete_split(sr_lf, lib9, tbl1)
        else:
            ckpt_name = f"ckpt_gen93_b1r{args.z2_root}_s{args.shard}_z{z_r}{cs_sfx}.json"
            res = g67.recurse_close_fast(
                f"b1r{args.z2_root}_e{eps}_z{z_r}", sr_lf, env1, libs, lib_fast, cpp_bin,
                workers=1, deadline=deadline, depth=3, max_depth=24,
                child_shard=args.child_shard, num_child_shards=args.num_child_shards,
                ckpt_path=ckpt_name, skip_roots=skip_roots
            )
        dtl = round(time.perf_counter() - tl, 2)
        is_c = bool(res.get("closed_unsat"))
        if is_c:
            closed_cnt += 1
        print(f"  *** [b1_r{args.z2_root} eps={eps} zk_r={z_r} ({dtl}s)] sig={sig_lf} -> CLOSED={is_c} ({res.get('reason')}) ***", flush=True)
        leaves.append({"eps": eps, "r_idx": r_idx, "zk_root": z_r, "sig": sig_lf, "closed_unsat": is_c, "time_s": dtl, "result": res})
        cert = {
            "cell": "B1_11", "leaf": f"e1_Z3_1_Z6_4_Z2_{args.z2_root}", "cut1_mask": hex(cut1_mask),
            "shard": args.shard, "num_shards": args.num_shards,
            "n_assigned": len(my_tasks), "closed_count": closed_cnt,
            "all_closed": (closed_cnt == len(my_tasks)),
            "leaves": leaves, "total_s": round(time.perf_counter() - t0, 2),
        }
        out_path.write_text(json.dumps(cert, indent=2), encoding="utf-8")
        if time.perf_counter() > deadline:
            print(f"  [DEADLINE REACHED] closed={closed_cnt}/{len(my_tasks)}", flush=True)
            break

    print(f"\n=== GEN 91 B1_11 root={args.z2_root} (shard={args.shard}/{args.num_shards}) DONE ({round(time.perf_counter()-t0, 2)}s): CLOSED={closed_cnt}/{len(my_tasks)} ===", flush=True)
    if PR is not None:
        PR.write(sr_r0)
        print(f"  [EMIT-PROOF] wrote {args.emit_proof} (+ {PR.blob_dir.name}/, {PR.n_blob_bytes} blob bytes)", flush=True)


if __name__ == "__main__":
    main()
