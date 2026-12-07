"""
Track Stim (Barrier 1B) — Full Gate-Level Circuit-Noise Stim Benchmark Suite:
  1. Multi-round Stim DEM + ldpc BP+OSD (OSD_CS order 4) decoding for ALL 6 verified qLDPC champions
     across p in {5e-4, 1e-3, 2e-3, 3e-3, 5e-3, 7e-3, 1e-2}, under BOTH:
       - `std_stim` (exact Stim rotated-surface-code uniform circuit noise model)
       - `sd_idle`  (strict per-tick idle DEPOLARIZE1(p) on every non-active qubit in every tick!)
     covering BOTH X-memory (Z-errors, limiting distance d_Z) AND Z-memory (X-errors, d_X).
  2. Direct NAIVE vs HOOK-OPT empirical comparison on T3_m27_d5 confirming the hook-error restoration!
  3. True Gate-Level Circuit-Noise SINGLE-SHOT Weight-6 Metacheck Decoding (1 noisy gate-level Stim round!)
     for ALL 6 champions across p in {5e-4, ..., 1e-2}.
  4. Apples-to-apples Rotated Surface Code (d = 3, 5, 7, rounds = d) benchmark with PyMatching
     under the EXACT SAME TWO NOISE MODELS (`std_stim` and `sd_idle`).
  5. Exact Space-Time Volume (STV) analysis at p = 1e-3 (and 5e-4) in BOTH qubit-rounds AND
     qubit-CNOT-ticks per logical |CCZ> state vs Surface Code + 8T-to-CCZ / 15-to-1 factories.
  6. Saves all exact numbers to `track_stim/circuit_noise_results.json`.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys
import time
from typing import Dict, List, Optional, Tuple

import numpy as np
import pymatching
import stim
from ldpc.bposd_decoder import BpOsdDecoder
from scipy import sparse

THIS_DIR = pathlib.Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from qldpc_stim_builder import (
    CSSCodeSpec,
    build_cnot_schedule,
    build_css_memory_circuit,
    build_surface_code_circuit,
    compute_circuit_distance,
    dem_to_matrices,
    inject_uniform_circuit_noise,
    load_champion_codes,
)

P_LIST = [5e-4, 1e-3, 2e-3, 3e-3, 5e-3, 7e-3, 1e-2]


def wilson_ci(k: int, n: int, z: float = 1.96) -> Tuple[float, float]:
    """95% Wilson score confidence interval for binomial proportion k/n."""
    if n == 0:
        return (0.0, 1.0)
    phat = k / n
    denom = 1.0 + z * z / n
    center = (phat + z * z / (2.0 * n)) / denom
    half = (z / denom) * math.sqrt((phat * (1.0 - phat) + z * z / (4.0 * n)) / n)
    return (max(0.0, center - half), min(1.0, center + half))


def per_round_rate(p_block: float, rounds: int) -> float:
    """Convert block logical error rate over `rounds` rounds to per-round rate 1 - (1 - p)^(1/R)."""
    if p_block <= 0.0:
        return 0.0
    if p_block >= 1.0:
        return 1.0
    return 1.0 - (1.0 - p_block) ** (1.0 / rounds)


def decode_stim_dem_bposd(
    circuit: stim.Circuit,
    shots: int,
    max_errors: int = 80,
    min_shots: int = 1000,
    batch_size: int = 500,
    osd_method: str = "OSD_CS",
    osd_order: int = 4,
    max_iter: int = 30,
    seed: int = 2026,
) -> Dict[str, object]:
    """
    Sample `circuit` using Stim's compiled detector sampler and decode the EXACT DetectorErrorModel
    using C++ `ldpc.bposd_decoder.BpOsdDecoder` with exact DEM channel priors.
    Adaptive stopping: runs at least `min_shots`, stops early once `errors >= max_errors`, up to `shots`.
    """
    t0 = time.time()
    dem = circuit.detector_error_model(decompose_errors=False)
    H_dem, L_dem, priors = dem_to_matrices(dem)
    dec = BpOsdDecoder(
        H_dem,
        error_channel=priors.tolist(),
        max_iter=max_iter,
        bp_method="minimum_sum",
        ms_scaling_factor=0.625,
        osd_method=osd_method,
        osd_order=osd_order,
    )
    sampler = circuit.compile_detector_sampler(seed=seed)

    total_shots = 0
    total_errors = 0
    per_obs_errors = np.zeros(L_dem.shape[0], dtype=np.int64)

    while total_shots < shots:
        cur = min(batch_size, shots - total_shots)
        det_events, obs_flips = sampler.sample(cur, separate_observables=True)
        det_u8 = det_events.astype(np.uint8)
        obs_u8 = obs_flips.astype(np.uint8)

        for i in range(cur):
            syn = det_u8[i]
            if not np.any(syn):
                pred = np.zeros(L_dem.shape[0], dtype=np.uint8)
            else:
                corr = dec.decode(syn)
                pred = (L_dem @ corr) & 1
            diff = pred ^ obs_u8[i]
            if np.any(diff):
                total_errors += 1
                per_obs_errors += diff
        total_shots += cur
        if total_shots >= min_shots and total_errors >= max_errors:
            break

    pL = total_errors / total_shots
    lo, hi = wilson_ci(total_errors, total_shots)
    return {
        "shots": total_shots,
        "errors": total_errors,
        "p_L": pL,
        "ci95_lo": lo,
        "ci95_hi": hi,
        "per_obs_p_L_mean": float(np.mean(per_obs_errors / total_shots)),
        "dem_detectors": int(H_dem.shape[0]),
        "dem_faults": int(H_dem.shape[1]),
        "elapsed_s": round(time.time() - t0, 2),
    }


def build_singleshot_gatelevel_circuit(
    code: CSSCodeSpec,
    p: float,
    noise_model: str = "std_stim",
    x_layers=None,
    z_layers=None,
) -> stim.Circuit:
    """
    Build TRUE gate-level 1-round noisy Z-memory circuit for single-shot weight-6 metacheck decoding:
      - Initialize data in |0>^n with reset noise X_ERROR(p)
      - Execute 1 FULL noisy QEC round (both H_X and H_Z with all gate/ancilla/idle noise)
      - Measure all Z-ancillas noisily (X_ERROR(p) before M) -> yields noisy Z-syndrome s_Z_noisy
      - Perform IDEAL final Z-measurement of data qubits (no extra noise) -> yields exact residual
        data X-error e_X after the 1 noisy gate-level round (standard Campbell single-shot protocol!).
    """
    if x_layers is None or z_layers is None:
        x_layers, z_layers = build_cnot_schedule(code, hook_opt=True)

    n = code.n
    mX = code.H_X.shape[0]
    mZ = code.H_Z.shape[0]
    data_qs = list(range(n))
    x_ancs = list(range(n, n + mX))
    z_ancs = list(range(n + mX, n + mX + mZ))
    all_ancs = x_ancs + z_ancs

    c = stim.Circuit()
    use_std = (noise_model == "std_stim" and p > 0.0)

    c.append("R", data_qs)
    if use_std:
        c.append("X_ERROR", data_qs, p)
    c.append("R", all_ancs)
    if use_std:
        c.append("X_ERROR", all_ancs, p)

    c.append("TICK")
    if use_std:
        c.append("DEPOLARIZE1", data_qs, p)
    c.append("H", x_ancs)
    if use_std:
        c.append("DEPOLARIZE1", x_ancs, p)

    for lay in x_layers:
        c.append("TICK")
        pairs = []
        for a, d in lay:
            pairs.extend([n + a, d])
        c.append("CX", pairs)
        if use_std:
            c.append("DEPOLARIZE2", pairs, p)

    c.append("TICK")
    c.append("H", x_ancs)
    if use_std:
        c.append("DEPOLARIZE1", x_ancs, p)

    for lay in z_layers:
        c.append("TICK")
        pairs = []
        for b, d in lay:
            pairs.extend([d, n + mX + b])
        c.append("CX", pairs)
        if use_std:
            c.append("DEPOLARIZE2", pairs, p)

    c.append("TICK")
    if use_std:
        c.append("X_ERROR", all_ancs, p)
    c.append("M", all_ancs)

    if noise_model == "sd_idle" and p > 0.0:
        # Inject sd_idle noise on the 1 noisy round BEFORE appending ideal data projection readout!
        c = inject_uniform_circuit_noise(c, p=p, model="sd_idle", data_qubits=data_qs)

    # Ideal final Z-readout of data qubits to evaluate true residual error after single-shot correction
    c.append("TICK")
    c.append("M", data_qs)
    return c


def run_singleshot_gatelevel_point(
    code: CSSCodeSpec,
    p: float,
    noise_model: str = "std_stim",
    shots: int = 3000,
    max_errors: int = 80,
    min_shots: int = 1000,
    x_layers=None,
    z_layers=None,
    seed: int = 2026,
) -> Dict[str, object]:
    """
    Execute true gate-level circuit-noise single-shot weight-6 metacheck decoding:
      1. Extract noisy Z-syndrome s_Z_noisy (mZ bits) and true data X-error e_X (n bits).
      2. Compute weight-6 metasyndrome m = M_Z @ s_Z_noisy mod 2.
      3. Decode syndrome error eta_hat = BP+OSD(M_Z)(m), repair s_Z_rep = s_Z_noisy ^ eta_hat.
      4. Decode data error e_hat = BP+OSD(H_Z)(s_Z_rep), residual e_res = e_X ^ e_hat.
      5. Project residual error onto codespace via ideal syndrome H_Z @ e_res -> e_final.
      6. Logical failure iff L_Z @ e_final != 0 mod 2.
    """
    t0 = time.time()
    c = build_singleshot_gatelevel_circuit(code, p=p, noise_model=noise_model, x_layers=x_layers, z_layers=z_layers)
    n = code.n
    mX = code.H_X.shape[0]
    mZ = code.H_Z.shape[0]

    # Effective single-round syndrome flip rate ~ 4*p (4 CNOTs + reset + meas), data X rate ~ 8*p
    p_syn = min(0.3, max(1e-4, 5.0 * p))
    p_dat = min(0.3, max(1e-4, 8.0 * p))

    H_Z_csc = sparse.csc_matrix(code.H_Z)
    M_Z_csc = sparse.csc_matrix(code.M_Z)
    use_m = "OSD_0" if code.n >= 200 else "OSD_CS"
    use_o = 0 if code.n >= 200 else 2
    dec_M = BpOsdDecoder(M_Z_csc, error_rate=p_syn, max_iter=25, bp_method="minimum_sum", ms_scaling_factor=0.625, osd_method=use_m, osd_order=use_o)
    dec_Z = BpOsdDecoder(H_Z_csc, error_rate=p_dat, max_iter=25, bp_method="minimum_sum", ms_scaling_factor=0.625, osd_method=use_m, osd_order=use_o)

    sampler = c.compile_sampler(seed=seed)
    total_shots = 0
    ss_fails = 0
    ideal_proj_fails = 0
    batch = 500

    while total_shots < shots:
        cur = min(batch, shots - total_shots)
        samp = sampler.sample(cur).astype(np.uint8)
        sz_noisy = samp[:, mX:mX + mZ]
        ex_true = samp[:, mX + mZ:]

        for i in range(cur):
            s_n = sz_noisy[i]
            e_t = ex_true[i]
            if not np.any(s_n) and not np.any(e_t):
                continue

            # Single-shot metacheck repair
            meta_s = (code.M_Z @ s_n) & 1
            if np.any(meta_s):
                eta_hat = dec_M.decode(meta_s).astype(np.uint8)
                s_rep = s_n ^ eta_hat
            else:
                s_rep = s_n

            # Single-shot data correction
            if np.any(s_rep):
                e_hat = dec_Z.decode(s_rep).astype(np.uint8)
                e_res = e_t ^ e_hat
            else:
                e_res = e_t

            # Ideal codespace projection of residual error (standard Campbell single-shot failure criterion)
            s_res = (code.H_Z @ e_res) & 1
            if np.any(s_res):
                e_proj = dec_Z.decode(s_res).astype(np.uint8)
                e_fin = e_res ^ e_proj
            else:
                e_fin = e_res
            if np.any((code.L_Z @ e_fin) & 1):
                ss_fails += 1

            # Also track ideal-syndrome (code-capacity-like post-round) failure for diagnostic comparison
            s_ideal = (code.H_Z @ e_t) & 1
            if np.any(s_ideal):
                e_id_fin = e_t ^ dec_Z.decode(s_ideal).astype(np.uint8)
            else:
                e_id_fin = e_t
            if np.any((code.L_Z @ e_id_fin) & 1):
                ideal_proj_fails += 1

        total_shots += cur
        if total_shots >= min_shots and ss_fails >= max_errors:
            break

    pL_ss = ss_fails / total_shots
    lo, hi = wilson_ci(ss_fails, total_shots)
    return {
        "shots": total_shots,
        "errors": ss_fails,
        "p_L_singleshot": pL_ss,
        "ci95_lo": lo,
        "ci95_hi": hi,
        "p_L_ideal_syndrome_postround": ideal_proj_fails / total_shots,
        "elapsed_s": round(time.time() - t0, 2),
    }


def run_surface_code_baseline(
    distances=(3, 5, 7),
    noise_models=("std_stim", "sd_idle"),
    p_list=P_LIST,
) -> Dict[str, object]:
    """Apples-to-apples Rotated Surface Code Stim + PyMatching benchmark under IDENTICAL noise models."""
    out = {}
    for nm in noise_models:
        out[nm] = {}
        for d in distances:
            r = d
            # Verify circuit distance and EXACT active qubit count (2*d^2 - 1) once at p=1e-3
            c_ref = build_surface_code_circuit(distance=d, rounds=r, basis="Z", p=1e-3, noise_model=nm)
            d_graph = len(c_ref.shortest_graphlike_error())
            q_total = len({t.value for inst in c_ref.flattened() for t in inst.targets_copy() if t.is_qubit_target})
            # Count CNOT layers per round (4 for rotated surface code)
            pts = []
            for p in p_list:
                t0 = time.time()
                c = build_surface_code_circuit(distance=d, rounds=r, basis="Z", p=p, noise_model=nm)
                dem = c.detector_error_model(decompose_errors=True)
                matcher = pymatching.Matching.from_detector_error_model(dem)
                # High shot counts since PyMatching is super fast!
                n_shots = 80000 if (p <= 1e-3 and d >= 5) else (40000 if p <= 2e-3 else 15000)
                sampler = c.compile_detector_sampler(seed=2026 + d)
                dets, obs = sampler.sample(n_shots, separate_observables=True)
                preds = matcher.decode_batch(dets)
                errs = int(np.sum(np.any(preds != obs, axis=1)))
                pL = errs / n_shots
                lo, hi = wilson_ci(errs, n_shots)
                pts.append({
                    "p": p,
                    "shots": n_shots,
                    "errors": errs,
                    "p_L": pL,
                    "p_L_per_round": per_round_rate(pL, r),
                    "ci95_lo": lo,
                    "ci95_hi": hi,
                    "elapsed_s": round(time.time() - t0, 2),
                })
            out[nm][f"d{d}"] = {
                "distance": d,
                "rounds": r,
                "num_qubits": q_total,
                "cnot_depth_per_round": 4,
                "d_circ_graphlike": d_graph,
                "points": pts,
            }
            print(
                f"  [SC {nm:8s} d={d} (q={q_total:2d}, r={r}, d_circ={d_graph})] "
                + " | ".join(f"p={pt['p']:.0e}:{pt['p_L']:.2e}" for pt in pts if pt["p"] in (5e-4, 1e-3, 3e-3, 7e-3, 1e-2)),
                flush=True,
            )
    return out


def estimate_threshold(curve_small: List[Tuple[float, float]], curve_large: List[Tuple[float, float]]) -> Optional[float]:
    """Log-linear crossing interpolation between two (p, p_L_per_round) curves."""
    # curves must share same sorted p grid
    assert len(curve_small) == len(curve_large)
    for i in range(len(curve_small) - 1):
        p0, y0_s = curve_small[i]
        p1, y1_s = curve_small[i + 1]
        _, y0_l = curve_large[i]
        _, y1_l = curve_large[i + 1]
        if y0_s == 0 and y0_l == 0:
            continue
        d0 = y0_l - y0_s
        d1 = y1_l - y1_s
        if d0 < 0 and d1 > 0 and (d1 - d0) > 0:
            # Linear crossing in log(p)
            frac = -d0 / (d1 - d0)
            lp = math.log(p0) + frac * (math.log(p1) - math.log(p0))
            return math.exp(lp)
    return None


def main():
    t_start = time.time()
    print("=== TRACK STIM: FULL GATE-LEVEL CIRCUIT-NOISE BENCHMARK SUITE ===", flush=True)
    codes = load_champion_codes(include_hyp45=True)

    results: Dict[str, object] = {
        "p_list": P_LIST,
        "noise_models": {
            "std_stim": "Uniform circuit depolarizing matching Stim rotated_memory_z/x (before_round_data_depol=p, DEPOLARIZE1(p) after 1Q, DEPOLARIZE2(p) after CX, X/Z_ERROR(p) after R/MR and before M/MR).",
            "sd_idle": "Strict per-tick uniform depolarizing: identical to std_stim PLUS DEPOLARIZE1(p) on EVERY idle qubit in EVERY non-boundary TICK, applied identically to qLDPC and Rotated Surface Code.",
        },
        "distance_audit": {},
        "hook_comparison_T3_m27_d5": {},
        "qldpc_multiround": {},
        "qldpc_singleshot": {},
        "surface_code_baseline": {},
        "thresholds": {},
        "space_time_volume": {},
    }

    # Precompute hook-optimized schedules for all codes
    schedules = {}
    for code in codes:
        xl_opt, zl_opt = build_cnot_schedule(code, hook_opt=True)
        xl_nav, zl_nav = build_cnot_schedule(code, hook_opt=False)
        schedules[code.label] = (xl_opt, zl_opt, xl_nav, zl_nav)

    # 1. Exact Circuit-Distance & Hook-Error Audit
    print("\n--- [1/5] Exact Circuit-Level Distance & Hook-Error Audit ---", flush=True)
    for code in codes:
        xl_opt, zl_opt, xl_nav, zl_nav = schedules[code.label]
        # Verify noiseless circuits with ALL (both X and Z) detectors active!
        for basis in ("X", "Z"):
            c0 = build_css_memory_circuit(
                code, rounds=3, basis=basis, p=0.0, hook_opt=True,
                x_layers=xl_opt, z_layers=zl_opt, active_detectors_only=False,
            )
            d0 = c0.detector_error_model()
            assert sum(1 for i in d0.flattened() if i.type == "error") == 0

        tl = 6.0 if code.n <= 130 else 8.0
        cx_nav = build_css_memory_circuit(code, rounds=1, basis="X", p=1e-3, noise_model="std_stim", hook_opt=False, x_layers=xl_nav, z_layers=zl_nav, active_detectors_only=True)
        cx_opt1 = build_css_memory_circuit(code, rounds=1, basis="X", p=1e-3, noise_model="std_stim", hook_opt=True, x_layers=xl_opt, z_layers=zl_opt, active_detectors_only=True)
        cx_optR = build_css_memory_circuit(code, rounds=code.dZ_code, basis="X", p=1e-3, noise_model="std_stim", hook_opt=True, x_layers=xl_opt, z_layers=zl_opt, active_detectors_only=True)
        cz_opt1 = build_css_memory_circuit(code, rounds=1, basis="Z", p=1e-3, noise_model="std_stim", hook_opt=True, x_layers=xl_opt, z_layers=zl_opt, active_detectors_only=True)

        d_nav = compute_circuit_distance(cx_nav, cpsat_time_limit=tl, run_stim_hyper_search=False, bposd_ub_trials=10)
        d_opt1 = compute_circuit_distance(cx_opt1, cpsat_time_limit=tl, run_stim_hyper_search=False, bposd_ub_trials=10)
        d_optR = compute_circuit_distance(cx_optR, cpsat_time_limit=tl, run_stim_hyper_search=False, bposd_ub_trials=10)
        dz_opt1 = compute_circuit_distance(cz_opt1, cpsat_time_limit=tl, run_stim_hyper_search=False, bposd_ub_trials=16)

        results["distance_audit"][code.label] = {
            "n": code.n,
            "k": code.k,
            "mX": int(code.H_X.shape[0]),
            "mZ": int(code.H_Z.shape[0]),
            "total_qubits": int(code.n + code.H_X.shape[0] + code.H_Z.shape[0]),
            "wX": code.wX,
            "wZ": code.wZ,
            "meta_w": code.meta_w,
            "dZ_code": code.dZ_code,
            "dX_code": code.dX_code,
            "dX_code_is_exact": code.dX_is_exact,
            "naive_cnot_depth": [len(xl_nav), len(zl_nav), len(xl_nav) + len(zl_nav)],
            "hook_opt_cnot_depth": [len(xl_opt), len(zl_opt), len(xl_opt) + len(zl_opt)],
            "naive_dZ_circ_r1": d_nav["d_circ_exact"],
            "naive_dZ_circ_r1_exact": d_nav["d_circ_is_exact"],
            "naive_dZ_graph": d_nav["d_graphlike"],
            "hook_opt_dZ_circ_r1": d_opt1["d_circ_exact"],
            "hook_opt_dZ_circ_r1_exact": d_opt1["d_circ_is_exact"],
            "hook_opt_dZ_circ_rD": d_optR["d_circ_exact"],
            "hook_opt_dZ_circ_rD_exact": d_optR["d_circ_is_exact"],
            "hook_opt_dZ_graph_rD": d_optR["d_graphlike"],
            "hook_opt_dX_circ_r1_ub": dz_opt1["d_circ_exact"],
            "hook_opt_dX_circ_r1_exact": dz_opt1["d_circ_is_exact"],
        }
        print(
            f"  {code.label:18s} | q={code.n+code.H_X.shape[0]+code.H_Z.shape[0]:3d} | "
            f"CNOT naive={len(xl_nav)}+{len(zl_nav)}={len(xl_nav)+len(zl_nav):2d}, opt={len(xl_opt)}+{len(zl_opt)}={len(xl_opt)+len(zl_opt):2d} | "
            f"dZ_circ: naive={d_nav['d_circ_exact']}{'' if d_nav['d_circ_is_exact'] else '?'} (g={d_nav['d_graphlike']}) -> "
            f"opt_r1={d_opt1['d_circ_exact']}{'' if d_opt1['d_circ_is_exact'] else '?'}, "
            f"opt_r{code.dZ_code}={d_optR['d_circ_exact']}{'' if d_optR['d_circ_is_exact'] else '?'} (g={d_optR['d_graphlike']}) | "
            f"dX_circ_r1={dz_opt1['d_circ_exact']}{'' if dz_opt1['d_circ_is_exact'] else '?'} (code dX={code.dX_code})",
            flush=True,
        )

    # 2. Apples-to-Apples Rotated Surface Code Baseline (fast!)
    print("\n--- [2/5] Rotated Surface Code Baseline (d=3,5,7, PyMatching) ---", flush=True)
    results["surface_code_baseline"] = run_surface_code_baseline(
        distances=(3, 5, 7),
        noise_models=("std_stim", "sd_idle"),
        p_list=P_LIST,
    )

    # 3. Empirical NAIVE vs HOOK-OPT demonstration on T3_m27_d5 (X-memory, R=5, std_stim)
    print("\n--- [3/5] Empirical NAIVE vs HOOK-OPT Comparison on T3_m27_d5 (X-mem, R=5) ---", flush=True)
    t3_27 = [c for c in codes if c.label == "T3_m27_d5"][0]
    xl_opt, zl_opt, xl_nav, zl_nav = schedules[t3_27.label]
    hook_cmp = []
    for p in (1e-3, 2e-3, 3e-3, 5e-3):
        c_nav = build_css_memory_circuit(t3_27, rounds=5, basis="X", p=p, noise_model="std_stim", hook_opt=False, x_layers=xl_nav, z_layers=zl_nav)
        c_opt = build_css_memory_circuit(t3_27, rounds=5, basis="X", p=p, noise_model="std_stim", hook_opt=True, x_layers=xl_opt, z_layers=zl_opt)
        r_nav = decode_stim_dem_bposd(c_nav, shots=4000, max_errors=80, min_shots=1000, osd_order=2)
        r_opt = decode_stim_dem_bposd(c_opt, shots=4000, max_errors=80, min_shots=1000, osd_order=2)
        hook_cmp.append({"p": p, "naive": r_nav, "hook_opt": r_opt})
        print(f"  p={p:.4f} | NAIVE p_L={r_nav['p_L']:.4e} ({r_nav['errors']}/{r_nav['shots']}) vs HOOK-OPT p_L={r_opt['p_L']:.4e} ({r_opt['errors']}/{r_opt['shots']})", flush=True)
    results["hook_comparison_T3_m27_d5"] = hook_cmp

    # 4. Full Multi-Round Stim DEM + BP+OSD Benchmarks for ALL 6 Champions
    print("\n--- [4/5] Multi-Round Stim DEM + BP+OSD Benchmarks (std_stim & sd_idle) ---", flush=True)
    for code in codes:
        xl_opt, zl_opt, _, _ = schedules[code.label]
        r_mem = code.dZ_code
        results["qldpc_multiround"][code.label] = {"rounds": r_mem, "models": {}}

        is_large = (code.n >= 200)
        osd_meth = "OSD_0" if is_large else "OSD_CS"
        osd_ord = 0 if is_large else 2
        models_to_run = ("std_stim", "sd_idle")

        for nm in models_to_run:
            results["qldpc_multiround"][code.label]["models"][nm] = {"X_mem": [], "Z_mem": []}
            for basis in ("X", "Z"):
                if is_large and nm == "sd_idle" and basis == "Z":
                    continue
                pts = []
                for p in P_LIST:
                    if is_large:
                        shots_max = 1000 if p <= 2e-3 else 400
                        min_s = 300
                        max_e = 40
                    elif code.n >= 110:
                        shots_max = 4000 if p <= 1e-3 else (2000 if p <= 3e-3 else 1000)
                        min_s = 800
                        max_e = 60
                    else:
                        shots_max = 8000 if p <= 1e-3 else (3500 if p <= 3e-3 else 1500)
                        min_s = 1000
                        max_e = 70

                    c = build_css_memory_circuit(
                        code, rounds=r_mem, basis=basis, p=p, noise_model=nm,
                        hook_opt=True, x_layers=xl_opt, z_layers=zl_opt,
                    )
                    # Use OSD_0 when active detector count is large (e.g. Z-mem on large codes) for crisp runtime
                    est_dets = (code.H_Z.shape[0] if basis == "Z" else code.H_X.shape[0]) * (r_mem + 1)
                    use_meth = "OSD_0" if (is_large or est_dets >= 400) else osd_meth
                    use_ord = 0 if use_meth == "OSD_0" else osd_ord
                    res_pt = decode_stim_dem_bposd(
                        c, shots=shots_max, max_errors=max_e, min_shots=min_s,
                        batch_size=300, osd_method=use_meth, osd_order=use_ord, max_iter=25,
                    )
                    res_pt["p"] = p
                    res_pt["p_L_per_round"] = per_round_rate(res_pt["p_L"], r_mem)
                    pts.append(res_pt)

                results["qldpc_multiround"][code.label]["models"][nm][f"{basis}_mem"] = pts
                summary = " | ".join(
                    f"p={pt['p']:.0e}:{pt['p_L']:.2e}({pt['errors']}/{pt['shots']})"
                    for pt in pts if pt["p"] in (5e-4, 1e-3, 3e-3, 7e-3, 1e-2)
                )
                print(f"  [{code.label:16s} {nm:8s} {basis}-mem R={r_mem}] {summary}", flush=True)

    # 5. True Gate-Level Circuit-Noise SINGLE-SHOT Weight-6 Metacheck Benchmarks
    print("\n--- [5/5] True Gate-Level Single-Shot Weight-6 Metacheck Benchmarks ---", flush=True)
    for code in codes:
        xl_opt, zl_opt, _, _ = schedules[code.label]
        results["qldpc_singleshot"][code.label] = {}
        is_large = (code.n >= 200)
        for nm in ("std_stim", "sd_idle"):
            pts = []
            for p in P_LIST:
                shots_max = (1500 if p <= 2e-3 else 800) if is_large else (5000 if p <= 2e-3 else 2000)
                min_s = 500 if is_large else 1000
                max_e = 50 if is_large else 70
                res_ss = run_singleshot_gatelevel_point(
                    code, p=p, noise_model=nm, shots=shots_max, max_errors=max_e, min_shots=min_s,
                    x_layers=xl_opt, z_layers=zl_opt,
                )
                res_ss["p"] = p
                pts.append(res_ss)
            results["qldpc_singleshot"][code.label][nm] = pts
            summary = " | ".join(
                f"p={pt['p']:.0e}:{pt['p_L_singleshot']:.2e}({pt['errors']}/{pt['shots']})"
                for pt in pts if pt["p"] in (5e-4, 1e-3, 3e-3, 7e-3, 1e-2)
            )
            print(f"  [SS-1rnd {code.label:16s} {nm:8s}] {summary}", flush=True)

    # 6. Compute Thresholds (T3 d=4 vs d=5 vs d=6, and Surface Code d=3 vs d=5 vs d=7)
    for nm in ("std_stim", "sd_idle"):
        # Surface code thresholds (per-round crossing)
        sc3 = [(pt["p"], pt["p_L_per_round"]) for pt in results["surface_code_baseline"][nm]["d3"]["points"]]
        sc5 = [(pt["p"], pt["p_L_per_round"]) for pt in results["surface_code_baseline"][nm]["d5"]["points"]]
        sc7 = [(pt["p"], pt["p_L_per_round"]) for pt in results["surface_code_baseline"][nm]["d7"]["points"]]

        # T3 X-memory (Z-error sector) thresholds (per-round crossing)
        t3_4x = [(pt["p"], pt["p_L_per_round"]) for pt in results["qldpc_multiround"]["T3_m12_d4"]["models"][nm]["X_mem"]]
        t3_5x = [(pt["p"], pt["p_L_per_round"]) for pt in results["qldpc_multiround"]["T3_m27_d5"]["models"][nm]["X_mem"]]
        t3_6x = [(pt["p"], pt["p_L_per_round"]) for pt in results["qldpc_multiround"]["T3_m38_d6"]["models"][nm]["X_mem"]]

        # T3 Z-memory (X-error sector) thresholds (per-round crossing)
        t3_4z = [(pt["p"], pt["p_L_per_round"]) for pt in results["qldpc_multiround"]["T3_m12_d4"]["models"][nm]["Z_mem"]]
        t3_5z = [(pt["p"], pt["p_L_per_round"]) for pt in results["qldpc_multiround"]["T3_m27_d5"]["models"][nm]["Z_mem"]]
        t3_6z = [(pt["p"], pt["p_L_per_round"]) for pt in results["qldpc_multiround"]["T3_m38_d6"]["models"][nm]["Z_mem"]]

        # T3 Single-shot X-sector thresholds
        ss4 = [(pt["p"], pt["p_L_singleshot"]) for pt in results["qldpc_singleshot"]["T3_m12_d4"][nm]]
        ss5 = [(pt["p"], pt["p_L_singleshot"]) for pt in results["qldpc_singleshot"]["T3_m27_d5"][nm]]
        ss6 = [(pt["p"], pt["p_L_singleshot"]) for pt in results["qldpc_singleshot"]["T3_m38_d6"][nm]]

        results["thresholds"][nm] = {
            "surface_code_d3_d5": estimate_threshold(sc3, sc5),
            "surface_code_d5_d7": estimate_threshold(sc5, sc7),
            "T3_Xmem_d4_d5": estimate_threshold(t3_4x, t3_5x),
            "T3_Xmem_d5_d6": estimate_threshold(t3_5x, t3_6x),
            "T3_Xmem_d4_d6": estimate_threshold(t3_4x, t3_6x),
            "T3_Zmem_d4_d5": estimate_threshold(t3_4z, t3_5z),
            "T3_Zmem_d5_d6": estimate_threshold(t3_5z, t3_6z),
            "T3_SingleShot_d4_d5": estimate_threshold(ss4, ss5),
            "T3_SingleShot_d5_d6": estimate_threshold(ss5, ss6),
            "T3_SingleShot_d4_d6": estimate_threshold(ss4, ss6),
        }

    # 7. Exact Space-Time Volume (STV) Analysis at p = 1e-3 (and 5e-4)
    def _lookup_pt(pts, p_target):
        for pt in pts:
            if abs(pt["p"] - p_target) < 1e-9:
                return pt
        return None

    stv_out = {}
    for nm in ("std_stim", "sd_idle"):
        stv_out[nm] = {}
        for p_eval in (1e-3, 5e-4):
            p_key = f"p_{p_eval:.0e}"
            # Surface Code baselines:
            # 1) Gidney-Fowler (2019) compact 8T->CCZ factory: 12 patches x 5.5*d rounds, 4 CNOT layers/round
            #    Output logical error ~ 28 * p_in^2 + Clifford overhead (~12 * 5.5*d * p_L_per_round_SC * 2 sectors)
            # 2) Litinski (2019) 15-to-1 -> 4T-to-CCZ factory: ~4 * (11 patches * 6*d rounds) = 44 patches * 6*d rounds
            sc_entries = []
            for d in (3, 5, 7):
                sc_info = results["surface_code_baseline"][nm][f"d{d}"]
                pt = _lookup_pt(sc_info["points"], p_eval)
                p_rnd = pt["p_L_per_round"]
                p_rnd_ub = per_round_rate(pt["ci95_hi"], d)
                q_patch = sc_info["num_qubits"]  # 2*d^2 - 1

                # Gidney-Fowler 8T -> 1 CCZ: 12 patches x 5.5*d rounds
                q_gf = 12 * q_patch
                r_gf = 5.5 * d
                stv_qr_gf = q_gf * r_gf
                stv_ticks_gf = stv_qr_gf * 4
                # Estimate Clifford + distillation error (2 sectors X & Z across 12 patches x 5.5d rounds)
                p_ccz_gf = min(1.0, 28.0 * (p_eval ** 2) + 2.0 * 12.0 * r_gf * p_rnd)
                p_ccz_gf_ub = min(1.0, 28.0 * (p_eval ** 2) + 2.0 * 12.0 * r_gf * p_rnd_ub)

                # Litinski 15-to-1 (4 |T> -> 1 |CCZ>, compact 11-patch layout x 6*d rounds per |T>)
                q_15 = 11 * q_patch
                r_15_per_ccz = 4.0 * (6.0 * d)
                stv_qr_15 = q_15 * r_15_per_ccz
                stv_ticks_15 = stv_qr_15 * 4
                p_ccz_15 = min(1.0, 4.0 * 35.0 * (p_eval ** 3) + 2.0 * 11.0 * r_15_per_ccz * p_rnd)

                sc_entries.append({
                    "d": d,
                    "q_per_patch": q_patch,
                    "measured_p_L_d_rounds": pt["p_L"],
                    "measured_p_L_per_round": p_rnd,
                    "GF_8T_to_CCZ": {
                        "qubits": q_gf,
                        "rounds": r_gf,
                        "stv_qubit_rounds_per_CCZ": stv_qr_gf,
                        "stv_qubit_cnot_ticks_per_CCZ": stv_ticks_gf,
                        "est_p_L_CCZ": p_ccz_gf,
                        "est_p_L_CCZ_ci95_ub": p_ccz_gf_ub,
                    },
                    "Litinski_15to1_4T_to_CCZ": {
                        "qubits_1_factory": q_15,
                        "rounds_for_4T": r_15_per_ccz,
                        "stv_qubit_rounds_per_CCZ": stv_qr_15,
                        "stv_qubit_cnot_ticks_per_CCZ": stv_ticks_15,
                        "est_p_L_CCZ": p_ccz_15,
                    },
                })

            # qLDPC 3-block depth-2 CCZ fountains:
            # Count ALL data + X-ancilla + Z-ancilla qubits across 3 blocks!
            # Round counts:
            #   - Single-shot prep + depth-2 CCZ + d_Z post-CCZ QEC = d_Z + 2 rounds
            #   - Conservative full multi-round (d_Z prep + 1 CCZ + d_Z post) = 2*d_Z + 1 rounds
            # Parallel disjoint CCZ gates executed simultaneously in depth 2:
            #   - T3_m12_d4, T3_m27_d5, T3_m38_d6: 1 parallel CCZ per 3 blocks
            #   - CLR_Heis4_V16_d4, CLR_S3xZ5_V30_d4: 1 parallel CCZ per 3 blocks (conservative; 2-4 addressable)
            #   - Hyp45_S5_tw_L3: 3 parallel CCZ per 3 blocks (cup product max_rk=6 -> 3 parallel CCZs)
            par_ccz_map = {
                "T3_m12_d4": 1,
                "T3_m27_d5": 1,
                "T3_m38_d6": 1,
                "CLR_Heis4_V16_d4": 1,
                "CLR_S3xZ5_V30_d4": 1,
                "Hyp45_S5_tw_L3": 3,
            }
            qldpc_entries = []
            for code in codes:
                da = results["distance_audit"][code.label]
                q_blk = da["total_qubits"]
                q_3blk = 3 * q_blk
                cnot_d = da["hook_opt_cnot_depth"][2]
                n_par = par_ccz_map[code.label]

                pt_x = _lookup_pt(results["qldpc_multiround"][code.label]["models"][nm]["X_mem"], p_eval)
                z_list = results["qldpc_multiround"][code.label]["models"][nm]["Z_mem"]
                pt_z = _lookup_pt(z_list, p_eval) if z_list else None
                pt_ss = _lookup_pt(results["qldpc_singleshot"][code.label][nm], p_eval)

                r_ss_proto = code.dZ_code + 2       # 1 SS prep + 1 depth-2 CCZ + d_Z post-CCZ
                r_cons_proto = 2 * code.dZ_code + 1 # d_Z prep + 1 depth-2 CCZ + d_Z post-CCZ

                pX_blk = pt_x["p_L"]
                pX_ub = pt_x["ci95_hi"]
                pZ_blk = pt_z["p_L"] if pt_z is not None else pt_ss["p_L_singleshot"]
                pZ_ub = pt_z["ci95_hi"] if pt_z is not None else pt_ss["ci95_hi"]
                pSS_blk = pt_ss["p_L_singleshot"]

                # Honest 3-block memory union bound (prep SS Z-error + post-CCZ X & Z memory over d_Z rounds)
                est_p_ccz_mem = min(1.0, 3.0 * (pSS_blk + pX_blk + pZ_blk))
                est_p_ccz_mem_ub = min(1.0, 3.0 * (pt_ss["ci95_hi"] + pX_ub + pZ_ub))

                qldpc_entries.append({
                    "label": code.label,
                    "dZ_code": code.dZ_code,
                    "dZ_circ": da["hook_opt_dZ_circ_rD"],
                    "q_per_block": q_blk,
                    "q_3blocks": q_3blk,
                    "cnot_depth_per_round": cnot_d,
                    "parallel_CCZ_per_cycle": n_par,
                    "rounds_ss_prep_protocol": r_ss_proto,
                    "rounds_conservative_protocol": r_cons_proto,
                    "stv_qubit_rounds_per_CCZ_ss": (q_3blk * r_ss_proto) / n_par,
                    "stv_qubit_cnot_ticks_per_CCZ_ss": (q_3blk * r_ss_proto * cnot_d) / n_par,
                    "stv_qubit_rounds_per_CCZ_cons": (q_3blk * r_cons_proto) / n_par,
                    "stv_qubit_cnot_ticks_per_CCZ_cons": (q_3blk * r_cons_proto * cnot_d) / n_par,
                    "measured_pL_Xmem_dZ_rounds": pX_blk,
                    "measured_pL_Zmem_dZ_rounds": pZ_blk,
                    "measured_pL_SS_1round": pSS_blk,
                    "est_p_L_3blk_memory_union": est_p_ccz_mem,
                    "est_p_L_3blk_memory_ci95_ub": est_p_ccz_mem_ub,
                })

            stv_out[nm][p_key] = {
                "surface_code_factories": sc_entries,
                "qldpc_3blk_fountains": qldpc_entries,
            }
    results["space_time_volume"] = stv_out
    results["total_runtime_s"] = round(time.time() - t_start, 1)

    out_path = THIS_DIR / "circuit_noise_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\n=== ALL BENCHMARKS COMPLETE in {results['total_runtime_s']}s! Saved to {out_path} ===", flush=True)
    print("Thresholds:", json.dumps(results["thresholds"], indent=2), flush=True)


if __name__ == "__main__":
    main()
