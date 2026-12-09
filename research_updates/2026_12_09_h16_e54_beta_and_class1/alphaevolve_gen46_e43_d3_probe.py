#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 46 — D3/D4 NUCLEAR AVALANCHE PROBE ON B0_11 CLASS I e=43 (dim=79, quads=80)!
Gen 44 just proved e=43 gamma opens:
  D0: Z_3 (4 roots) -> dim=97, q=33
  D1: Z_8 (32 roots) -> dim=88, q=39
  D2: Z_6 (16 roots) -> dim=79, q=80, c=312  (q > D !!)
Here we take D0=0, D1=8, D2=5 (the exact dim=79, q=80 leaf!) and run D3/D4 Tower + s9 + xl3_proof.cpp
to see how fast dim=79, q=80 implodes to 1=0!
"""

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
import xl3_certificate as xl3c
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen44_rk2_l3_close as g44


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 46: D3/D4 AVALANCHE PROBE ON B0_11 e=43 (dim=79, q=80) ===", flush=True)
    xl3_bin = Path("/tmp/xl3_engine_g46")
    subprocess.run(["g++", "-O3", "-march=native", str(_HERE / "xl3_proof.cpp"), "-o", str(xl3_bin)], check=True)
    g44._G_XL3_BIN = xl3_bin

    s60 = spois.s60c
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
    sr = engine.run_ac180("G46_e43", sr, env, libs, seed=44543)

    # Walk D0=0 -> D1=8 -> D2=5 (the exact dim=79, q=80 leaf!)
    for lvl_name, target_root in [("D0", 0), ("D1", 8), ("D2", 5)]:
        _, bt = g44.pick_best_branching_subtower(sr, tbl, lib_fast)
        print(f"  [{lvl_name}] mode={bt['mode']} Z_{bt['z_dim']} (q={bt['q']}, n_roots={bt['n_roots']}) -> fixing root={target_root}", flush=True)
        eqs = engine.point_to_extra_lin_eqs(target_root, bt["z_dim"], bt["P_proj"], bt["f_act"])
        sr = spois.s9.run_branch_cascade(lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"], eqs, tbl, max_xl_rounds=80, verify_subst=False)
        print(f"  [after {lvl_name}={target_root}] sig={ssig.state_sig(sr)} closed={sr['closed_unsat']}", flush=True)

    # NOW unleash D3 -> D4 -> D5 on this dim=79, q=80 leaf!
    res = g44.recurse_close("e43_d0_0_d1_8_d2_5", sr, env, libs, lib_fast, workers=4, deadline=t0 + 900, depth=3, max_depth=6)
    print(f"\n=== GEN 46 D3/D4/D5 RESULT ({round(time.perf_counter()-t0, 2)}s): closed_unsat={res.get('closed_unsat')} reason={res.get('reason')} ===", flush=True)
    Path("cert_gen46_e43_d3_probe.json").write_text(json.dumps(res, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
