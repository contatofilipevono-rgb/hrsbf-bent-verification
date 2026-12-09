#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 49 — QUAD-ONLY XL3 SPEEDUP BENCHMARK ON B0_11 e=43 (D2: dim=79, q=80)!
Tests directly whether xl3_proof.cpp on ONLY the quadratic subsystem (ignoring the 312 cubics!)
closes:
  - D2 leaf (dim=79, q=80) directly!
  - D3 child (dim~73, q~130+) directly!
  - D4 child (dim=68, q=203) directly!
If D2 or D3 closes in seconds via quad-only xl3_proof.cpp, all 4 reps {1, 11, 33, 43} of
B0_11 Class I can be proved 100% UNSAT in minutes (taking B0_11 to 32/36)!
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


def try_quad_only_xl3(tag, sr, tbl, xl3_bin):
    t0 = time.perf_counter()
    active = sorted(i for i in range(111) if i not in sr["_lin_pivs"])
    rows = [spois.s9.row_to_pset(sr["_buf"], idx, tbl) for idx in sr["_quad_ids"]]
    print(f"  [{tag} QUAD-ONLY XL3] D={len(active)}, q={len(rows)} (ignoring {len(sr['_cub_ids'])} cubics)...", flush=True)
    res = xl3c.run(active, rows, xl3_bin, Path(f"/tmp/xl3_qonly_{tag}.log"))
    dt = round(time.perf_counter() - t0, 2)
    print(f"  [{tag} QUAD-ONLY XL3 DONE in {dt}s] status={res.get('status')} verified={res.get('proof_verified')} rows={res.get('rows')} cols={res.get('cols')}", flush=True)
    return {"tag": tag, "D": len(active), "q": len(rows), "c_ignored": len(sr["_cub_ids"]), "time_s": dt, "res": {k: v for k, v in res.items() if k != "proof"}}


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 49: QUAD-ONLY XL3 BENCHMARK ON B0_11 e=43 (D2 -> D3 -> D4) ===", flush=True)
    xl3_bin = Path("/tmp/xl3_engine_g49")
    subprocess.run(["g++", "-O3", "-march=native", str(_HERE / "xl3_proof.cpp"), "-o", str(xl3_bin)], check=True)
    ctrl = xl3c.run([0, 1], [{1}, {0, 3}], xl3_bin, Path("/tmp/xl3_ctrl_g49.log"))
    assert ctrl["status"] == "UNSAT" and ctrl["proof_verified"]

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
    sr = engine.run_ac180("G49_e43", sr, env, libs, seed=44543)

    # Walk D0=0 -> D1=8 -> D2=5 -> D3 (first root) -> D4 (first surviving root)
    out = {"generation": "49_QUAD_ONLY_XL3_BENCH", "levels": []}
    for lvl_name, target_root in [("D0", 0), ("D1", 8), ("D2", 5)]:
        _, bt = g44.pick_best_branching_subtower(sr, tbl, lib_fast)
        eqs = engine.point_to_extra_lin_eqs(target_root, bt["z_dim"], bt["P_proj"], bt["f_act"])
        sr = spois.s9.run_branch_cascade(lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"], eqs, tbl, max_xl_rounds=80, verify_subst=False)
        print(f"  [after {lvl_name}={target_root}] {ssig.state_sig(sr)}", flush=True)

    # Test quad-only XL3 at D2 (dim=79, q=80)!
    out["levels"].append(try_quad_only_xl3("D2_dim79_q80", sr, tbl, xl3_bin))

    # Step into D3
    _, bt3 = g44.pick_best_branching_subtower(sr, tbl, lib_fast)
    print(f"  [D3] mode={bt3['mode']} Z_{bt3['z_dim']} (q={bt3['q']}, n_roots={bt3['n_roots']})", flush=True)
    for r3 in bt3["roots"][:2]:
        eqs3 = engine.point_to_extra_lin_eqs(r3, bt3["z_dim"], bt3["P_proj"], bt3["f_act"])
        sr3 = spois.s9.run_branch_cascade(lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"], eqs3, tbl, max_xl_rounds=80, verify_subst=False)
        print(f"  [after D3={r3}] closed={sr3['closed_unsat']} {ssig.state_sig(sr3)}", flush=True)
        if not sr3["closed_unsat"]:
            out["levels"].append(try_quad_only_xl3(f"D3_r{r3}", sr3, tbl, xl3_bin))
            # Step into D4 (first surviving root!)
            _, bt4 = g44.pick_best_branching_subtower(sr3, tbl, lib_fast)
            if bt4 and bt4["roots"]:
                for r4 in bt4["roots"][:4]:
                    eqs4 = engine.point_to_extra_lin_eqs(r4, bt4["z_dim"], bt4["P_proj"], bt4["f_act"])
                    sr4 = spois.s9.run_branch_cascade(lib9, sr3["_buf"], sr3["_quad_ids"], sr3["_cub_ids"], sr3["_lin_pivs"], eqs4, tbl, max_xl_rounds=80, verify_subst=False)
                    if not sr4["closed_unsat"]:
                        out["levels"].append(try_quad_only_xl3(f"D4_r{r3}_r{r4}", sr4, tbl, xl3_bin))
                        break
            break

    out["elapsed_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen49_quad_only_xl3.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 49 DONE in {out['elapsed_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
