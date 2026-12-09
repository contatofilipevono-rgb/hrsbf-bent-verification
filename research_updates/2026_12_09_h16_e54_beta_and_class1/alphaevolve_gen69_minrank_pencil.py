#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 69 — GOUBIN-COURTOIS MINRANK DETECTOR ON L_aff(Z) (B1_11 & B0_11 e=29)!
Implements Claude's exact recommendation:
  - Extracts the bilinear part B_l in F_2^{k x n} of the m purely affine rows L_aff(Z) * U = b(Z, Y)
    (B1_11 leaf91: m=54, k=41, n=30; B0_11 e=29 beta: m=102, k=43, n=35).
  - Runs OpenMP C++ Goubin-Courtois kernel sampling (`minrank_gc_fast.cpp`) with 1,000,000 trials
    (t=2 on B1_11 -> detects r <= 9; t=3 on B0_11 -> detects r <= 6; generic baseline is r ~ 27..29!).
  - Also exports compact B_l JSON for offline verification / sharing if any low-rank hit is found!
"""

import json
import struct
import subprocess
import sys
import time
from collections import defaultdict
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
import b111_census as bc
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen44_rk2_l3_close as g44
import alphaevolve_gen66_bilinear_pencil_syzygy as g66


def extract_B_and_run_minrank(tag, sr, tbl, cb_bin, mr_bin, t_list, n_trials):
    mons, cols, split, nq, nc = g66.transform_state_to_zyu(sr, tbl, cb_bin)
    z, y, u = split
    d_zy = z + y
    labels = "Z" * z + "Y" * y + "U" * u
    blocks = defaultdict(list)
    for mask, vec in zip(mons, cols):
        key = "".join(sorted(labels[i] for i in h.bits(mask)))
        blocks[key].append((mask, vec >> nq))

    def add_span(base, keys):
        base = dict(base)
        for k in keys:
            for _, v in blocks[k]:
                w = h.reduce(v, base)
                if w:
                    base[w.bit_length() - 1] = w
        return base

    sp_r3 = add_span({}, ["UUU", "UUY", "UYY", "YYY"])
    sp_u2 = add_span(sp_r3, ["UUZ", "UU"])
    sp_aff_zy = add_span(sp_u2, ["UZZ", "UYZ"])
    row_masks = h.annihilator(list(sp_aff_zy.values()), nc)
    m = len(row_masks)

    # Build B_l[i] (uint64 mask over u_idx in 0..u-1) for l in 0..m-1, i in 0..z-1
    B = np.zeros((m, z), dtype=np.uint64)
    for mask, col_vec in blocks["UZ"]:
        bs = list(h.bits(mask))
        z_idx = next(b for b in bs if b < z)
        u_idx = next(b - d_zy for b in bs if b >= d_zy)
        ubit = np.uint64(1 << u_idx)
        for r_i, rm in enumerate(row_masks):
            if ((col_vec & rm).bit_count() & 1):
                B[r_i, z_idx] ^= ubit

    # Also build transposed B_T[l, u_idx] (uint64 mask over z_idx in 0..z-1)
    B_T = np.zeros((m, u), dtype=np.uint64)
    for mask, col_vec in blocks["UZ"]:
        bs = list(h.bits(mask))
        z_idx = next(b for b in bs if b < z)
        u_idx = next(b - d_zy for b in bs if b >= d_zy)
        zbit = np.uint64(1 << z_idx)
        for r_i, rm in enumerate(row_masks):
            if ((col_vec & rm).bit_count() & 1):
                B_T[r_i, u_idx] ^= zbit

    # Check rank of 1-vector constraint map x^T B_l for 10 random x in F_2^z (and y in F_2^u)
    rng = np.random.default_rng(6900)
    rk1_z = []
    for _ in range(10):
        x = int(rng.integers(1, 1 << 30)) ^ (int(rng.integers(0, 1 << (z - 30))) << 30)
        eqs = []
        for j in range(u):
            row = 0
            for l in range(m):
                v = 0
                for i in range(z):
                    if ((x >> i) & 1) and ((int(B[l, i]) >> j) & 1):
                        v ^= 1
                if v:
                    row |= (1 << l)
            if row:
                eqs.append(row)
        rk1_z.append(h.rank(eqs))
    print(f"  [{tag} STRUCTURE] m={m}, k={z}, n={u} | 1-vector x^T*B eq-rank in [{min(rk1_z)}, {max(rk1_z)}]/{u}", flush=True)

    runs = []
    for direction, mat, kk, nn in [("Z-left", B, z, u), ("U-right", B_T, u, z)]:
        for t_val in t_list:
            bin_path = Path(f"/tmp/g69_{tag}_{direction}_t{t_val}.bin")
            with bin_path.open("wb") as fp:
                fp.write(struct.pack("<5i", m, kk, nn, t_val, n_trials))
                fp.write(mat.tobytes())
            proc = subprocess.run([str(mr_bin), str(bin_path)], capture_output=True, text=True, check=True)
            bin_path.unlink(missing_ok=True)
            res = json.loads(proc.stdout.strip().splitlines()[-1])
            res["tag"] = tag
            res["direction"] = direction
            print(f"  *** [MINRANK {tag} {direction} t={t_val}] m={m}, k={kk}, n={nn} -> "
                  f"min_single={res['min_single']}, min_pair={res['min_pair']}, "
                  f"best_GC_rank={res['best_gc_rank']} (nonempty={res['nonempty']}/{n_trials}, {res['time_s']}s) ***", flush=True)
            runs.append(res)
    return {"tag": tag, "m": m, "k": z, "n": u, "rk1_z_min_max": [min(rk1_z), max(rk1_z)], "runs": runs}


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 69: C++ OPENMP GOUBIN-COURTOIS MINRANK DETECTOR ON L_aff(Z) ===", flush=True)
    cb_bin = Path("/tmp/change_basis_g69")
    mr_bin = Path("/tmp/minrank_gc_g69")
    subprocess.run(["g++", "-O3", "-march=native", str(_HERE / "change_basis.cpp"), "-o", str(cb_bin)], check=True)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", str(_HERE / "minrank_gc_fast.cpp"), "-o", str(mr_bin)], check=True)

    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()
    out = {"targets": []}

    # 1. B1_11 leaf91 (m=54, k=41, n=30 -> t=2, 2M trials!)
    Path("gen35").mkdir(exist_ok=True)
    patterns = bc.audited_profiles()
    env1 = spois.build_cell_root_sound("B1_11", libs)
    root1, tbl = env1["root"], env1["tbl"]
    start1, direct1 = env1["origin111"], env1["cb111"]
    value, form = bc.symmetry(1, "label")
    extra = [(h.mapv(direct1, f), h.dot(f, value ^ start1)) for f in env1["a14_forms"]]
    extra.append((h.mapv(direct1, form), h.dot(form, start1)))
    st = s9.run_branch_cascade(lib9, root1["_buf"], root1["_quad_ids"], root1["_cub_ids"], root1["_lin_pivs"], extra, tbl, max_xl_rounds=25, verify_subst=True)
    act = sorted(set(range(111)) - st["_lin_pivs"].keys())
    _, _, y, dx = s60.build_affine_tt_basis(env1["o_tt_111"], env1["b_tt_111"], st["_lin_pivs"], act)
    _, _, common, _ = bc.conditions(start1 ^ h.xor_selected(direct1, y), [h.xor_selected(direct1, v) for v in dx], act, patterns)
    known = [s9.row_to_pset(st["_buf"], idx, tbl) for idx in st["_quad_ids"]]
    sr_r1, _ = s60.inject_psets_into_s9(st, [common[i] for i in bc.rank_basis(common, known)], lib9, tbl)
    tw1 = engine.extract_full_tower(sr_r1, tbl, lib_fast, verify_zt=True)
    lf1 = next(l for l in reversed(tw1["levels"]) if l["q_mons"] and l["z_dim"])
    sr_z3 = s9.run_branch_cascade(lib9, sr_r1["_buf"], sr_r1["_quad_ids"], sr_r1["_cub_ids"], sr_r1["_lin_pivs"],
                                  engine.point_to_extra_lin_eqs(1, lf1["z_dim"], lf1["P_proj"], tw1["f_act"]), tbl, max_xl_rounds=25, verify_subst=False)
    tw2 = engine.extract_full_tower(sr_z3, tbl, lib_fast, verify_zt=True)
    lf2 = next(l for l in reversed(tw2["levels"]) if l["q_mons"] and l["z_dim"])
    sr_b1 = s9.run_branch_cascade(lib9, sr_z3["_buf"], sr_z3["_quad_ids"], sr_z3["_cub_ids"], sr_z3["_lin_pivs"],
                                  engine.point_to_extra_lin_eqs(4, lf2["z_dim"], lf2["P_proj"], tw2["f_act"]), tbl, max_xl_rounds=25, verify_subst=False)
    out["targets"].append(extract_B_and_run_minrank("B1_11_leaf91", sr_b1, tbl, cb_bin, mr_bin, t_list=[2, 3, 4], n_trials=1000000))

    # 2. B0_11 e=29 beta (m=102, k=43, n=35)
    m9_mask = h.mask([1, 9, 15, 28])
    beta_rows, _, _ = apo.profiles()
    env_b0 = spois.build_cell_root_sound("B0_11", libs)
    tbl0 = env_b0["tbl"]
    cb0, orig0 = env_b0["cb111"], env_b0["origin111"]
    ps_ell0 = {1 << i for i, v in enumerate(cb0) if (v & m9_mask).bit_count() & 1} | ({0} if (orig0 & m9_mask).bit_count() & 1 else set())
    sr_L0, _ = s60.inject_psets_into_s9(env_b0["root"], [engine.L_B011_PSET], lib9, tbl0)
    env_b0_l0 = {**env_b0, "root": sr_L0}
    sr_29 = spois.fix_a14_fiber(env_b0_l0, 29, lib9)
    sr_29, _ = s60.inject_psets_into_s9(sr_29, [ps_ell0], lib9, tbl0)
    m32_t = {z: next(iter({(int(r[ci]) // 16) & 1 for r in beta_rows})) for ci, z in enumerate(h.reps[1:], start=1) if len({(int(r[ci]) // 16) & 1 for r in beta_rows}) == 1}
    sr_29, _ = g44.inject_mod32_quads(sr_29, env_b0_l0, m32_t, lib9)
    f_e = sorted(i for i in range(111) if i not in sr_29["_lin_pivs"])
    o_e, b_e, _, _ = s60.build_affine_tt_basis(env_b0_l0["o_tt_111"], env_b0_l0["b_tt_111"], sr_29["_lin_pivs"], f_e)
    pois = spois.extract_poisson_joint_ideal(o_e, b_e, f_e, {(128, 0)}, max_deg=3, seed=66200)
    sr_29, _ = s60.inject_psets_into_s9(sr_29, pois["psets_le2"] + pois["psets_deg3"], lib9, tbl0)
    out["targets"].append(extract_B_and_run_minrank("B0_11_e29_beta", sr_29, tbl0, cb_bin, mr_bin, t_list=[3, 4, 5], n_trials=1000000))

    out["total_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen69_minrank_pencil.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 69 DONE in {out['total_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
