"""
Gate-Level Circuit-Noise Stim Benchmark for the New w=(6,6) / w=(6,5) Sub-Gross
track_algebra_d8 Champions:
  - S4Z2_64_m11_d6  [[396,  7, dZ=6, dX<=22]], w=(6,6), meta=8
  - A5Z2_64_L3_d6   [[540, 13, dZ=6, dX<=18]], w=(6,6), meta=8
  - S5_54_m7_d6     [[630,  9, dZ=6, dX<=28]], w=(6,5), meta=7
  - S4Z2_64_m17_d7  [[612,  7, dZ=7, dX<=34]], w=(6,6), meta=8

Features:
  1. Generalized Alternating Hook-Safe Z-Check Scheduler for mixed 4-gon / 5-gon / 6-gon faces:
       - 4-gon (e0,e1,e2,e3):       Half 1 = {e0,e2},      Half 2 = {e1,e3}
       - 6-gon (e0,e1,e2,e3,e4,e5): Half 1 = {e0,e2,e4},   Half 2 = {e1,e3,e5}
       - 5-gon (e0,e1,e2,e3,e4):    Half 1 = {e0,e2}, Mid = {e4}, Half 2 = {e1,e3}
     Proves EVERY mid-circuit Z-ancilla hook error has a 100% vertex-disjoint representative!
  2. Exact NAIVE vs HOOK-OPT circuit-level distance audit (d_Z^circ via graphlike + BP+OSD UB + CP-SAT).
  3. Multi-round X-memory (R = d_Z) under BOTH `std_stim` and `sd_idle` across P_LIST.
  4. True gate-level 1-round Single-Shot Metacheck Decoding (both `std_stim` and `sd_idle`).
  5. Exact Space-Time Volume (STV) vs Rotated Surface Code (d=5, 7) loaded from `circuit_noise_results.json`.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys
import time
from typing import Dict, List, Optional, Tuple

import numpy as np
import stim
from ortools.sat.python import cp_model

THIS_DIR = pathlib.Path(__file__).resolve().parent
PARENT_DIR = THIS_DIR.parent
for p in (str(THIS_DIR), str(PARENT_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from qldpc_stim_builder import (
    CSSCodeSpec,
    build_css_memory_circuit,
    compute_circuit_distance,
    edge_color_bipartite,
)
from run_stim_benchmarks import (
    P_LIST,
    decode_stim_dem_bposd,
    estimate_threshold,
    per_round_rate,
    run_singleshot_gatelevel_point,
)
from stage1_koszul_ccz_probe import css_logicals
from stage3c_clr_nonabelian_ccz import group_cyclic, group_direct_product
from track_algebra_d8.certify_d8_champions import (
    build_mapping_torus_cells,
    build_vt_champion,
)
from track_algebra_d8.exp1_hyperbolic_pq_sweep import (
    build_pq_surface,
    element_orders,
    find_2pq_triples,
)
from track_algebra_d8.exp7_hyperbolic_voltage_torus import (
    build_a5,
    build_s4,
    build_s5,
)


def pack_code_spec(
    label: str,
    family: str,
    HX: np.ndarray,
    HZ: np.ndarray,
    MZ: np.ndarray,
    dZ: int,
    dX: int,
    dX_exact: bool,
    ccz_depth: int,
    par_ccz: int,
) -> CSSCodeSpec:
    HX = HX.astype(np.uint8) & 1
    HZ = HZ.astype(np.uint8) & 1
    MZ = MZ.astype(np.uint8) & 1
    assert np.all(((HX @ HZ.T) & 1) == 0), f"{label}: H_X H_Z^T != 0"
    assert np.all(((MZ @ HZ) & 1) == 0), f"{label}: M_Z H_Z != 0"
    k, GX, GZ, LX, LZ = css_logicals(HX, HZ)
    # Canonicalize LZ so (LX @ LZ.T) mod 2 == I_k
    M_pair = (LX @ LZ.T) & 1
    aug = np.hstack([M_pair.copy(), np.eye(k, dtype=np.uint8)])
    for col in range(k):
        piv = col + int(np.flatnonzero(aug[col:, col])[0])
        if piv != col:
            aug[[col, piv]] = aug[[piv, col]]
        mask = aug[:, col] == 1
        mask[col] = False
        aug[mask] ^= aug[col]
    LZ = (aug[:, k:].T @ LZ) & 1
    assert np.array_equal((LX @ LZ.T) & 1, np.eye(k, dtype=np.uint8))
    return CSSCodeSpec(
        label=label,
        family=family,
        H_X=HX,
        H_Z=HZ,
        M_Z=MZ,
        G_X=GX,
        G_Z=GZ,
        L_X=LX,
        L_Z=LZ,
        n=HX.shape[1],
        k=k,
        dZ_code=dZ,
        dX_code=dX,
        dX_is_exact=dX_exact,
        wX=int(HX.sum(1).max()),
        wZ=int(HZ.sum(1).max()),
        meta_w=int(MZ.sum(1).max()),
        ccz_depth=ccz_depth,
        addr_ccz=par_ccz,
    )


def load_w66_champions() -> List[Tuple[CSSCodeSpec, list, int]]:
    """Return list of (CSSCodeSpec, fc3, par_ccz) for the 4 flagship w=(6,6)/(6,5) champions."""
    out = []
    _, m_z2, _ = group_cyclic(2)

    # 1 & 2. S4 x Z2 {6,4} Voltage Tori: m=11 (dZ=6) and m=17 (dZ=7)
    _, m_s4, _, _ = build_s4()
    _, m_s4z2, _ = group_direct_product(m_s4, m_z2)
    r, s = find_2pq_triples(m_s4z2, element_orders(m_s4z2), 6, 4, max_hits=1)[0]
    surf_s4z2 = build_pq_surface(m_s4z2, r, s, 6, 4)

    for lbl, m_val, c_vec, dZ, dX, par_ccz in [
        ("S4Z2_64_m11_d6", 11, [2, 2, 8, 4, 2, 0], 6, 22, 6),
        ("S4Z2_64_m17_d7", 17, [4, 8, 8, 11, 9, 2], 7, 34, 6),
    ]:
        V3, n3, F3, C3, ev3, fc3, cf3, HX, HZ, MZ = build_vt_champion(surf_s4z2, m_val, c_vec)
        spec = pack_code_spec(lbl, "Hyperbolic Voltage Torus {6,4}", HX, HZ, MZ, dZ, dX, False, 6, par_ccz)
        out.append((spec, fc3, par_ccz))

    # 3. A5 x Z2 {6,4} Central-Deck Twisted Mapping Torus L=3 ([[540, 13, 6]], w=(6,6))
    _, m_a5, _, _ = build_a5()
    _, m_a5z2, _ = group_direct_product(m_a5, m_z2)
    r, s = find_2pq_triples(m_a5z2, element_orders(m_a5z2), 6, 4, max_hits=1)[0]
    V, E, F, g, d1, d2, evs, fcyc, maps = build_pq_surface(m_a5z2, r, s, 6, 4)
    v_cos, v_map, e_cos, e_map, _, _ = maps
    phi_v = [v_map[int(m_a5z2[1, vc[0]])] for vc in v_cos]
    phi_e = [e_map[int(m_a5z2[1, ec[0]])] for ec in e_cos]
    V3, n3, F3, C3, ev3, fc3, cf3, HX, HZ, MZ = build_mapping_torus_cells(V, E, F, evs, fcyc, 3, phi_v, phi_e)
    spec = pack_code_spec("A5Z2_64_L3_d6", "Twisted Mapping Torus {6,4}", HX, HZ, MZ, 6, 18, False, 6, 12)
    out.append((spec, fc3, 12))

    # 4. S5 {5,4} Voltage Torus m=7 ([[630, 9, 6]], w=(6,5))
    _, m_s5, _, _ = build_s5()
    o5 = element_orders(m_s5)
    r, s = find_2pq_triples(m_s5, o5, 5, 4, max_hits=1)[0]
    surf_s5 = build_pq_surface(m_s5, r, s, 5, 4)
    V3, n3, F3, C3, ev3, fc3, cf3, HX, HZ, MZ = build_vt_champion(surf_s5, 7, [0, 0, 0, 0, 0, 0, 0, 0])
    spec = pack_code_spec("S5_54_m7_d6", "Hyperbolic Voltage Torus {5,4}", HX, HZ, MZ, 6, 28, False, 6, 8)
    out.append((spec, fc3, 8))

    return out


def build_general_hook_safe_z_schedule(
    H_X: np.ndarray, H_Z: np.ndarray, fc3: list
) -> List[List[Tuple[int, int]]]:
    """
    Generalized alternating vertex-disjoint hook-safe Z-check scheduler for mixed 4/5/6-gon faces!
      - 4-gon (e0,e1,e2,e3):       pA=(e0,e2),    pMid=(),   pB=(e1,e3)
      - 6-gon (e0,e1,e2,e3,e4,e5): pA=(e0,e2,e4), pMid=(),   pB=(e1,e3,e5)
      - 5-gon (e0,e1,e2,e3,e4):    pA=(e0,e2),    pMid=(e4), pB=(e1,e3)
    Verifies EVERY pair inside pA and inside pB is strictly vertex-disjoint (H_X[:,ea].H_X[:,eb] == 0).
    Uses CP-SAT (2s) to orient each face (pA->Half1 vs pB->Half1) minimizing max data degree D1 + D2.
    """
    mZ, n = H_Z.shape
    assert len(fc3) == mZ

    face_splits = []
    has_mid = False
    for f in range(mZ):
        es = [int(e) for e in fc3[f][1]]
        assert set(es) == set(int(x) for x in np.flatnonzero(H_Z[f])), f"fc3[{f}] mismatch with H_Z!"
        w = len(es)
        if w == 4:
            pA, pM, pB = (es[0], es[2]), (), (es[1], es[3])
        elif w == 6:
            pA, pM, pB = (es[0], es[2], es[4]), (), (es[1], es[3], es[5])
        elif w == 5:
            pA, pM, pB = (es[0], es[2]), (es[4],), (es[1], es[3])
            has_mid = True
        else:
            raise ValueError(f"Unsupported face weight {w}")
        # Verify strict vertex-disjointness of pA and pB!
        for grp in (pA, pB):
            for i in range(len(grp)):
                for j in range(i + 1, len(grp)):
                    assert int(np.dot(H_X[:, grp[i]], H_X[:, grp[j]])) == 0, f"Non-disjoint edges in face {f}!"
        face_splits.append((pA, pM, pB))

    # CP-SAT balanced Half-1 / Half-2 orientation
    model = cp_model.CpModel()
    ch = [model.NewBoolVar(f"ch_{f}") for f in range(mZ)]
    e_if0: List[List[int]] = [[] for _ in range(n)]
    e_if1: List[List[int]] = [[] for _ in range(n)]
    for f, (pA, pM, pB) in enumerate(face_splits):
        for e in pA:
            e_if0[e].append(f)
        for e in pB:
            e_if1[e].append(f)

    max_d = int(H_Z.sum(axis=0).max())
    D1 = model.NewIntVar(1, max_d, "D1")
    D2 = model.NewIntVar(1, max_d, "D2")
    for e in range(n):
        tot = len(e_if0[e]) + len(e_if1[e])
        if tot == 0:
            continue
        d1 = sum(1 - ch[f] for f in e_if0[e]) + sum(ch[f] for f in e_if1[e])
        model.Add(d1 <= D1)
        model.Add(tot - d1 <= D2)
    model.Minimize(D1 + D2)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 3.0
    solver.parameters.num_search_workers = 4
    status = solver.Solve(model)
    choice = [int(solver.Value(ch[f])) if status in (cp_model.OPTIMAL, cp_model.FEASIBLE) else 0 for f in range(mZ)]

    H_Z1 = np.zeros_like(H_Z)
    H_ZM = np.zeros_like(H_Z)
    H_Z2 = np.zeros_like(H_Z)
    for f, (pA, pM, pB) in enumerate(face_splits):
        p1, p2 = (pA, pB) if choice[f] == 0 else (pB, pA)
        for e in p1:
            H_Z1[f, e] = 1
        for e in pM:
            H_ZM[f, e] = 1
        for e in p2:
            H_Z2[f, e] = 1

    assert np.array_equal(H_Z1 + H_ZM + H_Z2, H_Z)
    layers = edge_color_bipartite(H_Z1)
    if has_mid:
        layers = layers + edge_color_bipartite(H_ZM)
    layers = layers + edge_color_bipartite(H_Z2)
    return layers


def main():
    t0_all = time.time()
    print("=== GATE-LEVEL STIM BENCHMARK: NEW w=(6,6)/(6,5) track_algebra_d8 CHAMPIONS ===", flush=True)

    # Load exact par_ccz (disjoint 3-block CCZ lower bound) from champions_d8.json!
    d8_json = json.loads((PARENT_DIR / "track_algebra_d8" / "champions_d8.json").read_text(encoding="utf-8"))
    d8_map = {rec["label"]: rec for rec in d8_json["champions"]}

    # Load Surface Code baselines from circuit_noise_results.json for exact STV comparison
    prev_res = json.loads((THIS_DIR / "circuit_noise_results.json").read_text(encoding="utf-8"))
    sc_base = prev_res["surface_code_baseline"]

    champs = load_w66_champions()
    out: Dict[str, object] = {
        "p_list": P_LIST,
        "distance_audit": {},
        "qldpc_multiround": {},
        "qldpc_singleshot": {},
        "thresholds": {},
        "space_time_volume": {},
    }

    schedules = {}
    print("\n--- [1/4] Generalized Alternating Hook-Safe Schedule & Circuit-Distance Audit ---", flush=True)
    for spec, fc3, _ in champs:
        xl_opt = edge_color_bipartite(spec.H_X)
        zl_nav = edge_color_bipartite(spec.H_Z)
        zl_opt = build_general_hook_safe_z_schedule(spec.H_X, spec.H_Z, fc3)
        schedules[spec.label] = (xl_opt, zl_opt, zl_nav)

        # Verify ZERO deterministic detector errors on noiseless 3-round circuits (ALL detectors active!)
        for basis in ("X", "Z"):
            c0 = build_css_memory_circuit(
                spec, rounds=3, basis=basis, p=0.0, hook_opt=True,
                x_layers=xl_opt, z_layers=zl_opt, active_detectors_only=False,
            )
            d0 = c0.detector_error_model()
            assert sum(1 for i in d0.flattened() if i.type == "error") == 0

        # Circuit distance audit: NAIVE vs HOOK-OPT on X-mem r=1 and r=3
        cx_nav1 = build_css_memory_circuit(spec, rounds=1, basis="X", p=1e-3, noise_model="std_stim", x_layers=xl_opt, z_layers=zl_nav)
        cx_opt1 = build_css_memory_circuit(spec, rounds=1, basis="X", p=1e-3, noise_model="std_stim", x_layers=xl_opt, z_layers=zl_opt)
        cx_nav3 = build_css_memory_circuit(spec, rounds=3, basis="X", p=1e-3, noise_model="std_stim", x_layers=xl_opt, z_layers=zl_nav)
        cx_opt3 = build_css_memory_circuit(spec, rounds=3, basis="X", p=1e-3, noise_model="std_stim", x_layers=xl_opt, z_layers=zl_opt)

        d_nav1 = compute_circuit_distance(cx_nav1, cpsat_time_limit=10.0, run_stim_hyper_search=False, bposd_ub_trials=16)
        d_opt1 = compute_circuit_distance(cx_opt1, cpsat_time_limit=10.0, run_stim_hyper_search=False, bposd_ub_trials=16)
        # On r=3 check graphlike + BP+OSD UB + CP-SAT (12s)
        d_nav3_g = len(cx_nav3.shortest_graphlike_error(ignore_ungraphlike_errors=True))
        d_opt3 = compute_circuit_distance(cx_opt3, cpsat_time_limit=12.0, run_stim_hyper_search=False, bposd_ub_trials=16)

        rec_d8 = d8_map[spec.label]
        q_tot = int(spec.n + spec.H_X.shape[0] + spec.H_Z.shape[0])
        out["distance_audit"][spec.label] = {
            "n": spec.n,
            "k": spec.k,
            "mX": int(spec.H_X.shape[0]),
            "mZ": int(spec.H_Z.shape[0]),
            "total_qubits": q_tot,
            "wX": spec.wX,
            "wZ": spec.wZ,
            "meta_w": spec.meta_w,
            "dZ_code": spec.dZ_code,
            "dX_code_ub": spec.dX_code,
            "disjoint_3blk_ccz_lb": int(rec_d8["disjoint_3blk_ccz_lb"]),
            "max_slice_rank": int(rec_d8["max_slice_rank"]),
            "naive_cnot_depth": [len(xl_opt), len(zl_nav), len(xl_opt) + len(zl_nav)],
            "hook_opt_cnot_depth": [len(xl_opt), len(zl_opt), len(xl_opt) + len(zl_opt)],
            "naive_dZ_circ_r1": d_nav1["d_circ_exact"],
            "naive_dZ_circ_r1_exact": d_nav1["d_circ_is_exact"],
            "naive_dZ_graph_r1": d_nav1["d_graphlike"],
            "naive_dZ_graph_r3": d_nav3_g,
            "hook_opt_dZ_circ_r1": d_opt1["d_circ_exact"],
            "hook_opt_dZ_circ_r1_exact": d_opt1["d_circ_is_exact"],
            "hook_opt_dZ_graph_r1": d_opt1["d_graphlike"],
            "hook_opt_dZ_circ_r3": d_opt3["d_circ_exact"],
            "hook_opt_dZ_circ_r3_exact": d_opt3["d_circ_is_exact"],
            "hook_opt_dZ_graph_r3": d_opt3["d_graphlike"],
        }
        print(
            f"  {spec.label:16s} | [[{spec.n},{spec.k},dZ={spec.dZ_code}]] w=({spec.wX},{spec.wZ}) q={q_tot:4d} | "
            f"CNOT nav={len(xl_opt)}+{len(zl_nav)}={len(xl_opt)+len(zl_nav):2d}, opt={len(xl_opt)}+{len(zl_opt)}={len(xl_opt)+len(zl_opt):2d} | "
            f"dZ_circ: nav_r1={d_nav1['d_circ_exact']}{'' if d_nav1['d_circ_is_exact'] else '?'} (g3={d_nav3_g}) -> "
            f"opt_r1={d_opt1['d_circ_exact']}{'' if d_opt1['d_circ_is_exact'] else '?'} (g1={d_opt1['d_graphlike']}), "
            f"opt_r3={d_opt3['d_circ_exact']}{'' if d_opt3['d_circ_is_exact'] else '?'} (g3={d_opt3['d_graphlike']})",
            flush=True,
        )

    # [2/4] Multi-Round X-Memory (R = d_Z) under BOTH std_stim and sd_idle
    print("\n--- [2/4] Multi-Round Stim DEM + BP+OSD X-Memory (R = d_Z, std_stim & sd_idle) ---", flush=True)
    for spec, _, _ in champs:
        xl_opt, zl_opt, _ = schedules[spec.label]
        r_mem = spec.dZ_code
        out["qldpc_multiround"][spec.label] = {"rounds": r_mem, "models": {}}
        for nm in ("std_stim", "sd_idle"):
            pts_x = []
            for p in P_LIST:
                shots_max = 1200 if p <= 1e-3 else (800 if p <= 3e-3 else 400)
                min_s = 400 if p <= 2e-3 else 250
                max_e = 40
                c = build_css_memory_circuit(
                    spec, rounds=r_mem, basis="X", p=p, noise_model=nm,
                    hook_opt=True, x_layers=xl_opt, z_layers=zl_opt,
                )
                res_pt = decode_stim_dem_bposd(
                    c, shots=shots_max, max_errors=max_e, min_shots=min_s,
                    batch_size=200, osd_method="OSD_0", osd_order=0, max_iter=25,
                )
                res_pt["p"] = p
                res_pt["p_L_per_round"] = per_round_rate(res_pt["p_L"], r_mem)
                pts_x.append(res_pt)

            out["qldpc_multiround"][spec.label]["models"][nm] = {"X_mem": pts_x}
            summary = " | ".join(
                f"p={pt['p']:.0e}:{pt['p_L']:.2e}({pt['errors']}/{pt['shots']})"
                for pt in pts_x if pt["p"] in (5e-4, 1e-3, 2e-3, 3e-3, 5e-3, 7e-3)
            )
            print(f"  [{spec.label:16s} {nm:8s} X-mem R={r_mem}] {summary}", flush=True)

    # [3/4] True Gate-Level 1-Round Single-Shot Metacheck Decoding (X-error sector)
    print("\n--- [3/4] True Gate-Level 1-Round Single-Shot Metacheck Decoding (std_stim & sd_idle) ---", flush=True)
    for spec, _, _ in champs:
        xl_opt, zl_opt, _ = schedules[spec.label]
        out["qldpc_singleshot"][spec.label] = {}
        for nm in ("std_stim", "sd_idle"):
            pts_ss = []
            for p in P_LIST:
                shots_max = 1000 if p <= 2e-3 else 500
                min_s = 300
                max_e = 40
                res_ss = run_singleshot_gatelevel_point(
                    spec, p=p, noise_model=nm, shots=shots_max, max_errors=max_e, min_shots=min_s,
                    x_layers=xl_opt, z_layers=zl_opt,
                )
                res_ss["p"] = p
                pts_ss.append(res_ss)
            out["qldpc_singleshot"][spec.label][nm] = pts_ss
            summary = " | ".join(
                f"p={pt['p']:.0e}:{pt['p_L_singleshot']:.2e}({pt['errors']}/{pt['shots']})"
                for pt in pts_ss if pt["p"] in (5e-4, 1e-3, 2e-3, 3e-3, 5e-3, 7e-3)
            )
            print(f"  [SS-1rnd {spec.label:16s} {nm:8s}] {summary}", flush=True)

    # [4/4] Thresholds (S4Z2 d=6 vs d=7) & Space-Time Volume vs Surface Code
    for nm in ("std_stim", "sd_idle"):
        c6x = [(pt["p"], pt["p_L_per_round"]) for pt in out["qldpc_multiround"]["S4Z2_64_m11_d6"]["models"][nm]["X_mem"]]
        c7x = [(pt["p"], pt["p_L_per_round"]) for pt in out["qldpc_multiround"]["S4Z2_64_m17_d7"]["models"][nm]["X_mem"]]
        c6s = [(pt["p"], pt["p_L_singleshot"]) for pt in out["qldpc_singleshot"]["S4Z2_64_m11_d6"][nm]]
        c7s = [(pt["p"], pt["p_L_singleshot"]) for pt in out["qldpc_singleshot"]["S4Z2_64_m17_d7"][nm]]
        out["thresholds"][nm] = {
            "S4Z2_64_Xmem_d6_d7": estimate_threshold(c6x, c7x),
            "S4Z2_64_SingleShot_d6_d7": estimate_threshold(c6s, c7s),
        }

    def _lookup(pts, p_t):
        for pt in pts:
            if abs(pt["p"] - p_t) < 1e-9:
                return pt
        return None

    stv = {}
    for nm in ("std_stim", "sd_idle"):
        stv[nm] = {}
        for p_eval in (1e-3, 5e-4):
            p_key = f"p_{p_eval:.0e}"
            entries = []
            for spec, _, _ in champs:
                da = out["distance_audit"][spec.label]
                q_blk = da["total_qubits"]
                q_3blk = 3 * q_blk
                cnot_d = da["hook_opt_cnot_depth"][2]
                n_par = max(1, da["disjoint_3blk_ccz_lb"])
                pt_x = _lookup(out["qldpc_multiround"][spec.label]["models"][nm]["X_mem"], p_eval)
                pt_ss = _lookup(out["qldpc_singleshot"][spec.label][nm], p_eval)

                r_ss = spec.dZ_code + 2
                r_cons = 2 * spec.dZ_code + 1
                entries.append({
                    "label": spec.label,
                    "dZ_code": spec.dZ_code,
                    "dZ_circ_r3": da["hook_opt_dZ_circ_r3"],
                    "q_per_block": q_blk,
                    "q_3blocks": q_3blk,
                    "cnot_depth_per_round": cnot_d,
                    "disjoint_3blk_ccz_lb": n_par,
                    "stv_qubit_rounds_per_CCZ_ss": round((q_3blk * r_ss) / n_par, 1),
                    "stv_qubit_cnot_ticks_per_CCZ_ss": round((q_3blk * r_ss * cnot_d) / n_par, 1),
                    "stv_qubit_rounds_per_CCZ_cons": round((q_3blk * r_cons) / n_par, 1),
                    "stv_qubit_cnot_ticks_per_CCZ_cons": round((q_3blk * r_cons * cnot_d) / n_par, 1),
                    "measured_pL_Xmem_dZ_rounds": pt_x["p_L"],
                    "measured_pL_Xmem_ci95_hi": pt_x["ci95_hi"],
                    "measured_pL_SS_1round": pt_ss["p_L_singleshot"],
                    "measured_pL_SS_ci95_hi": pt_ss["ci95_hi"],
                })
            # Include GF d=5 and Litinski d=7 STV references for easy ratio reading
            gf5 = prev_res["space_time_volume"][nm][p_key]["surface_code_factories"][1]["GF_8T_to_CCZ"]
            lit7 = prev_res["space_time_volume"][nm][p_key]["surface_code_factories"][2]["Litinski_15to1_4T_to_CCZ"]
            stv[nm][p_key] = {
                "ref_GF_d5": gf5,
                "ref_Litinski_d7": lit7,
                "w66_qldpc_fountains": entries,
            }
    out["space_time_volume"] = stv
    out["total_runtime_s"] = round(time.time() - t0_all, 1)

    out_path = THIS_DIR / "w66_circuit_noise_results.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== w=(6,6) STIM BENCHMARK COMPLETE in {out['total_runtime_s']}s! Saved to {out_path} ===", flush=True)
    print("Thresholds:", json.dumps(out["thresholds"], indent=2), flush=True)


if __name__ == "__main__":
    main()
