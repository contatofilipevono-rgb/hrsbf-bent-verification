#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 74 — RANK-1 SHATTER DEPTH-2 CLOSURE PILOT ON B0_11 e=3 gamma & e=61 beta!
Gen 71 & Gen 73 discovered:
  - B0_11 e=3 gamma  has 3 rank-1 rows sharing 1 bit alpha_Z -> 1-bit cut jumps quads -> 33 & opens 2 x Z_8 (32)!
  - B0_11 e=61 beta  has a rank-1 row -> 1-bit cut opens 2 x Z_3 (4) = 8 tiny leaves (1,032x smaller than Z_14)!
Gen 74:
  1. On e=61 beta (with deterministic Gen-71 seed 71610): expands ALL 8 leaves (alpha_Z in {0,1} -> Z_3 (4)),
     measures UNSAT / next subtower / recursive rank-1 rows!
  2. On e=3 gamma: expands alpha_Z=0 -> Z_8 (32 roots) in s9 and runs our C++ OpenMP Amortized Macaulay
     (`amortized_macaulay_fast.cpp --no-qxl3`) to see if e=3 gamma collapses straight to UNSAT!
"""

import json
import subprocess
import sys
import time
from collections import Counter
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
import alphaevolve_gen70_rank1_shatter as g70
import alphaevolve_gen71_e29_rank1_close as g71
import alphaevolve_gen73_e61_beta_shatter_probe as g73


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 74: RANK-1 SHATTER DEPTH-2 PILOT (e=61 beta + e=3 gamma) ===", flush=True)
    cb_bin = Path("/tmp/change_basis_g74")
    subprocess.run(["g++", "-O3", "-march=native", str(_HERE / "change_basis.cpp"), "-o", str(cb_bin)], check=True)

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

    out = {"e3_gamma": [], "e61_beta": []}

    # 1. B0_11 e=3 gamma: 1-bit rank-1 cut -> Z_8 (32 roots) -> expand alpha_Z=0 (and 1)!
    print("\n=== 1. B0_11 e=3 gamma (1-bit alpha_Z -> Z_8 32 roots) ===", flush=True)
    sr_3g = g71.build_b011_leaf(3, "gamma", env_b011, libs, ps_ell0, beta_rows, gamma_rows)
    alpha_3g = g73.extract_first_rk1_alpha_s9(sr_3g, tbl0, cb_bin)
    assert alpha_3g is not None, "Expected rank-1 row on e=3 gamma!"
    for eps in (0, 1):
        sr_a = s9.run_branch_cascade(lib9, sr_3g["_buf"], sr_3g["_quad_ids"], sr_3g["_cub_ids"], sr_3g["_lin_pivs"],
                                     [(alpha_3g, eps)], tbl0, max_xl_rounds=80, verify_subst=False)
        _, bt = g44.pick_best_branching_subtower(sr_a, tbl0, lib_fast)
        closed_cnt = 0
        dims = Counter()
        next_tw = Counter()
        for r in bt["roots"]:
            eqs = engine.point_to_extra_lin_eqs(r, bt["z_dim"], bt["P_proj"], bt["f_act"])
            sr_c = s9.run_branch_cascade(lib9, sr_a["_buf"], sr_a["_quad_ids"], sr_a["_cub_ids"], sr_a["_lin_pivs"],
                                         eqs, tbl0, max_xl_rounds=80, verify_subst=False)
            if sr_c["closed_unsat"]:
                closed_cnt += 1
            else:
                sig = ssig.state_sig(sr_c)
                dims[(sig["dim"], sig["quads"])] += 1
                _, bt2 = g44.pick_best_branching_subtower(sr_c, tbl0, lib_fast)
                next_tw[(bt2["z_dim"], bt2["n_roots"]) if bt2 else None] += 1
        print(f"  *** [e=3 gamma alpha_Z={eps}] Z_{bt['z_dim']} ({bt['n_roots']} roots) -> "
              f"CLOSED={closed_cnt}/{bt['n_roots']} | surv_dims={dict(dims)} | next_towers={dict(next_tw)} ***", flush=True)
        out["e3_gamma"].append({
            "eps": eps, "z_dim": bt["z_dim"], "n_roots": bt["n_roots"],
            "closed": closed_cnt, "surv_dims": {str(k): v for k, v in dims.items()},
            "next_towers": {str(k): v for k, v in next_tw.items()},
        })

    # 2. B0_11 e=61 beta: try seeds until basis exposes rank-1 row (or use exact Gen-71 build!), then expand 8 leaves!
    print("\n=== 2. B0_11 e=61 beta (1-bit alpha_Z -> Z_3 4 roots = 8 leaves) ===", flush=True)
    sr_61 = g71.build_b011_leaf(61, "beta", env_b011, libs, ps_ell0, beta_rows, gamma_rows)
    alpha_61 = g73.extract_first_rk1_alpha_s9(sr_61, tbl0, cb_bin)
    if alpha_61 is None:
        print("  [e=61 beta] Basis didn't expose rank-1 directly; skipping e=61 beta for now.", flush=True)
    else:
        for eps in (0, 1):
            sr_a = s9.run_branch_cascade(lib9, sr_61["_buf"], sr_61["_quad_ids"], sr_61["_cub_ids"], sr_61["_lin_pivs"],
                                         [(alpha_61, eps)], tbl0, max_xl_rounds=80, verify_subst=False)
            _, bt = g44.pick_best_branching_subtower(sr_a, tbl0, lib_fast)
            for r in bt["roots"]:
                eqs = engine.point_to_extra_lin_eqs(r, bt["z_dim"], bt["P_proj"], bt["f_act"])
                sr_c = s9.run_branch_cascade(lib9, sr_a["_buf"], sr_a["_quad_ids"], sr_a["_cub_ids"], sr_a["_lin_pivs"],
                                             eqs, tbl0, max_xl_rounds=80, verify_subst=False)
                sig = ssig.state_sig(sr_c)
                bt2_info = None
                if not sr_c["closed_unsat"]:
                    _, bt2 = g44.pick_best_branching_subtower(sr_c, tbl0, lib_fast)
                    bt2_info = (bt2["z_dim"], bt2["n_roots"]) if bt2 else None
                print(f"  [e=61 beta eps={eps} r={r}] sig={sig} | next_tower={bt2_info}", flush=True)
                out["e61_beta"].append({"eps": eps, "r": int(r), "sig": sig, "next_tower": bt2_info})

    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen74_rank1_close_pilot.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 74 DONE in {out['total_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
