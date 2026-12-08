"""
Track C — Upgraded Decoder & Interleaved Schedule Stim DEM Benchmark Suite
===========================================================================
Compares our previous sequential baseline (`seq + minimum_sum parallel OSD_0`,
loaded directly from `track_stim/circuit_noise_results.json` and
`track_stim/w66_circuit_noise_results.json`) against our certified D=8
interleaved parallel X+Z CNOT schedules combined with upgraded `ldpc 2.4.1`
decoders across ALL 7 champion codes:
  - Twisted T3:   T3_m12_d4, T3_m27_d5, T3_m38_d6
  - w=(6,6)/(6,5): S4Z2_64_m11_d6, S4Z2_64_m17_d7, A5Z2_64_L3_d6, S5_54_m7_d6

Decoder tiers benchmarked under BOTH `std_stim` and `sd_idle` across
p in [5e-4, 1e-3, 2e-3, 3e-3, 5e-3, 7e-3]:
  (0) seq_baseline:         Previous track_stim sequential + MS(0.625) parallel OSD_0
  (a) int_MS_OSD0:          Interleaved D=8 + MS(0.625) parallel OSD_0 (pure schedule gain)
  (b) int_MS00_ser_LSD_CS4: Interleaved D=8 + adaptive MS(0.0) serial BpLsdDecoder (LSD_CS order 4)
  (c) int_ENSEMBLE_ML:      Interleaved D=8 + Multi-Start Randomized-Schedule & Perturbed-Prior
                            BP + OSD_CS (order 10 on T3, order 4 on w66) + LSD_CS ML Ensemble!

Plus a Controlled 6-Way Paired Decoder Ablation on identical shots for
T3_m27_d5, S4Z2_64_m11_d6, and S4Z2_64_m17_d7 (including product_sum serial
BP+OSD_CS and single-start MS serial BP+OSD_CS).

Parallelized cleanly across CPU cores via ProcessPoolExecutor.
Saves complete results to `evolve_qldpc_results.json`.
"""
from __future__ import annotations

import json
import math
import os

# Prevent OpenBLAS / OMP from over-allocating thread arenas across Windows worker processes!
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

import pathlib
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import Dict, List, Optional, Tuple

import numpy as np
import stim
from ldpc import BpDecoder, BpLsdDecoder, BpOsdDecoder
from scipy import sparse

THIS_DIR = pathlib.Path(__file__).resolve().parent
TRACK_STIM_DIR = pathlib.Path(
    r"C:\Users\Valer\.gemini\antigravity\scratch\hrsbf-bent-verification"
    r"\research_updates\2026_12_06_qldpc_transversal_ccz\track_stim"
)
PARENT_QLDPC_DIR = TRACK_STIM_DIR.parent
for _p in (str(THIS_DIR), str(TRACK_STIM_DIR), str(PARENT_QLDPC_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from interleaved_scheduler import (
    InterleavedSchedule,
    build_interleaved_memory_circuit,
    load_all_7_champions,
    load_schedules,
)
from qldpc_stim_builder import (
    CSSCodeSpec,
    build_cnot_schedule,
    build_css_memory_circuit,
    dem_to_matrices,
    edge_color_bipartite,
)
from run_stim_benchmarks import estimate_threshold, per_round_rate, wilson_ci
from run_w66_stim_benchmark import build_general_hook_safe_z_schedule

P_GRID = [5e-4, 1e-3, 2e-3, 3e-3, 5e-3, 7e-3]
MAX_WORKERS = min(8, max(1, (os.cpu_count() or 4) - 2))


# ---------------------------------------------------------------------------
# Worker Functions (Top-Level Picklable for Windows ProcessPoolExecutor)
# ---------------------------------------------------------------------------

def _build_dem_data_from_circuit_str(circuit_str: str):
    c = stim.Circuit(circuit_str)
    dem = c.detector_error_model(decompose_errors=False)
    H_dem, L_dem, priors = dem_to_matrices(dem)
    return c, H_dem, L_dem, priors


def _eval_chunk_worker(args: Tuple) -> Dict[str, object]:
    """
    Decode `n_shots` samples from `circuit_str` using `decoder_mode` with exact DEM priors.
    Returns exact error counts, per-observable counts, and BP convergence stats.
    """
    circuit_str, decoder_mode, n_shots, seed, is_small = args
    t0 = time.time()
    c, H_dem, L_dem, priors = _build_dem_data_from_circuit_str(circuit_str)
    n_det, n_err = H_dem.shape
    n_obs = L_dem.shape[0]
    priors_list = priors.tolist()
    llrs = np.log((1.0 - priors) / priors)

    sampler = c.compile_detector_sampler(seed=seed)
    dets, obs = sampler.sample(n_shots, separate_observables=True)
    dets = dets.astype(np.uint8)
    obs = obs.astype(np.uint8)

    errors = 0
    per_obs = np.zeros(n_obs, dtype=np.int64)
    bp_conv = 0
    hard_shots = 0

    if decoder_mode == "MS_OSD0":
        dec = BpOsdDecoder(
            H_dem, error_channel=priors_list, max_iter=25,
            bp_method="minimum_sum", ms_scaling_factor=0.625,
            schedule="parallel", osd_method="OSD_0", osd_order=0,
        )
        for i in range(n_shots):
            s = dets[i]
            if not np.any(s):
                bp_conv += 1
                continue
            corr = dec.decode(s)
            if dec.converge:
                bp_conv += 1
            pred = (L_dem @ corr) & 1
            diff = pred ^ obs[i]
            if np.any(diff):
                errors += 1
                per_obs += diff

    elif decoder_mode == "MS00_ser_LSD_CS4":
        dec = BpLsdDecoder(
            H_dem, error_channel=priors_list, max_iter=30,
            bp_method="minimum_sum", ms_scaling_factor=0.0,
            schedule="serial", lsd_method="LSD_CS", lsd_order=4,
        )
        for i in range(n_shots):
            s = dets[i]
            if not np.any(s):
                bp_conv += 1
                continue
            corr = dec.decode(s)
            if dec.converge:
                bp_conv += 1
            pred = (L_dem @ corr) & 1
            diff = pred ^ obs[i]
            if np.any(diff):
                errors += 1
                per_obs += diff

    elif decoder_mode == "ENSEMBLE_ML":
        rng = np.random.default_rng(seed + 99991)
        osd_ord = 10 if is_small else 4

        # Stage 1: Fast Diverse Serial BP Restarts (zero Gaussian elimination when converged!)
        # Put high-precision MS(0.8) first (zero false convergence!), then adaptive MS(0.0),
        # product_sum serial, and perturbed-prior MS(0.0) & MS(0.625); pick lowest true-LLR!
        p_pert1 = np.clip(priors * rng.uniform(0.75, 1.35, n_err), 1e-10, 0.45).tolist()
        p_pert2 = np.clip(priors * rng.uniform(0.75, 1.35, n_err), 1e-10, 0.45).tolist()
        bp_restarts = [
            BpDecoder(H_dem, error_channel=priors_list, max_iter=30, bp_method="minimum_sum", ms_scaling_factor=0.8, schedule="serial"),
            BpDecoder(H_dem, error_channel=priors_list, max_iter=30, bp_method="minimum_sum", ms_scaling_factor=0.0, schedule="serial", random_schedule_seed=11),
            BpDecoder(H_dem, error_channel=priors_list, max_iter=20, bp_method="product_sum", schedule="serial", random_schedule_seed=22),
            BpDecoder(H_dem, error_channel=p_pert1, max_iter=30, bp_method="minimum_sum", ms_scaling_factor=0.0, schedule="serial", random_schedule_seed=33),
            BpDecoder(H_dem, error_channel=p_pert2, max_iter=30, bp_method="minimum_sum", ms_scaling_factor=0.625, schedule="serial", random_schedule_seed=44),
        ]

        # Stage 2: Hard-Syndrome Multi-Start Post-Processors (true-LLR ML selection!)
        # ONE global OSD_CS(4/10) + 3 fast diverse perturbed-prior BpLsdDecoder(LSD_CS, order=4)!
        p_pert3 = np.clip(priors * rng.uniform(0.70, 1.40, n_err), 1e-10, 0.45).tolist()
        p_pert4 = np.clip(priors * rng.uniform(0.70, 1.40, n_err), 1e-10, 0.45).tolist()
        p_pert5 = np.clip(priors * rng.uniform(0.70, 1.40, n_err), 1e-10, 0.45).tolist()
        hard_decs = [
            BpOsdDecoder(H_dem, error_channel=priors_list, max_iter=30, bp_method="minimum_sum", ms_scaling_factor=0.625, schedule="serial", osd_method="OSD_CS", osd_order=osd_ord),
            BpLsdDecoder(H_dem, error_channel=p_pert3, max_iter=30, bp_method="minimum_sum", ms_scaling_factor=0.0, schedule="serial", random_schedule_seed=66, lsd_method="LSD_CS", lsd_order=4),
            BpLsdDecoder(H_dem, error_channel=p_pert4, max_iter=30, bp_method="minimum_sum", ms_scaling_factor=0.75, schedule="serial", random_schedule_seed=77, lsd_method="LSD_CS", lsd_order=4),
            BpLsdDecoder(H_dem, error_channel=p_pert5, max_iter=20, bp_method="product_sum", schedule="parallel", lsd_method="LSD_CS", lsd_order=4),
        ]
        if is_small:
            # On T3 (tiny DEM), also add product_sum serial OSD_CS(10) and perturbed OSD_CS(10)!
            hard_decs.append(
                BpOsdDecoder(H_dem, error_channel=priors_list, max_iter=25, bp_method="product_sum", schedule="serial", osd_method="OSD_CS", osd_order=10)
            )
            hard_decs.append(
                BpOsdDecoder(H_dem, error_channel=p_pert3, max_iter=30, bp_method="minimum_sum", ms_scaling_factor=0.0, schedule="serial", random_schedule_seed=55, osd_method="OSD_CS", osd_order=10)
            )

        for i in range(n_shots):
            s = dets[i]
            if not np.any(s):
                bp_conv += 1
                continue
            best_c = None
            best_cost = 1e18
            # Try fast BP restarts first
            for r_idx, bp in enumerate(bp_restarts):
                cand = bp.decode(s)
                if bp.converge:
                    cost = float(np.dot(cand, llrs))
                    if cost < best_cost:
                        best_cost = cost
                        best_c = cand
                    if r_idx == 0:
                        break  # High-precision MS(0.8) serial BP converged cleanly!
            if best_c is not None:
                bp_conv += 1
            else:
                hard_shots += 1
                for dec in hard_decs:
                    cand = dec.decode(s)
                    cost = float(np.dot(cand, llrs))
                    if cost < best_cost:
                        best_cost = cost
                        best_c = cand
            pred = (L_dem @ best_c) & 1
            diff = pred ^ obs[i]
            if np.any(diff):
                errors += 1
                per_obs += diff
    else:
        raise ValueError(f"Unknown decoder_mode={decoder_mode}")

    return {
        "shots": n_shots,
        "errors": errors,
        "per_obs": per_obs.tolist(),
        "bp_conv": bp_conv,
        "hard_shots": hard_shots,
        "dem_detectors": int(n_det),
        "dem_faults": int(n_err),
        "elapsed_s": time.time() - t0,
    }


def _ablation_chunk_worker(args: Tuple) -> Dict[str, object]:
    """Paired 6-way ablation worker on identical shots for interleaved circuit (plus seq baseline)."""
    seq_str, int_str, n_shots, seed, is_small = args
    t0 = time.time()
    # 1. Sequential baseline
    c_seq, H_s, L_s, p_s = _build_dem_data_from_circuit_str(seq_str)
    dec_seq = BpOsdDecoder(
        H_s, error_channel=p_s.tolist(), max_iter=25,
        bp_method="minimum_sum", ms_scaling_factor=0.625,
        schedule="parallel", osd_method="OSD_0", osd_order=0,
    )
    dets_s, obs_s = c_seq.compile_detector_sampler(seed=seed).sample(n_shots, separate_observables=True)
    dets_s = dets_s.astype(np.uint8); obs_s = obs_s.astype(np.uint8)
    err_seq = 0
    for i in range(n_shots):
        if not np.any(dets_s[i]):
            continue
        corr = dec_seq.decode(dets_s[i])
        if np.any(((L_s @ corr) & 1) ^ obs_s[i]):
            err_seq += 1

    # 2. Five interleaved decoders on IDENTICAL sampled shots
    c_int, H_i, L_i, p_i = _build_dem_data_from_circuit_str(int_str)
    p_list = p_i.tolist()
    n_err = len(p_i)
    llrs = np.log((1.0 - p_i) / p_i)
    osd_ord = 10 if is_small else 4
    osd_ord2 = 10 if is_small else 2

    dets_i, obs_i = c_int.compile_detector_sampler(seed=seed).sample(n_shots, separate_observables=True)
    dets_i = dets_i.astype(np.uint8); obs_i = obs_i.astype(np.uint8)

    d_osd0 = BpOsdDecoder(H_i, error_channel=p_list, max_iter=25, bp_method="minimum_sum", ms_scaling_factor=0.625, schedule="parallel", osd_method="OSD_0", osd_order=0)
    d_lsd4 = BpLsdDecoder(H_i, error_channel=p_list, max_iter=30, bp_method="minimum_sum", ms_scaling_factor=0.0, schedule="serial", lsd_method="LSD_CS", lsd_order=4)
    d_ps_lsd4 = BpLsdDecoder(H_i, error_channel=p_list, max_iter=20, bp_method="product_sum", schedule="serial", lsd_method="LSD_CS", lsd_order=4)
    d_ms_osdcs = BpOsdDecoder(H_i, error_channel=p_list, max_iter=30, bp_method="minimum_sum", ms_scaling_factor=0.625, schedule="serial", osd_method="OSD_CS", osd_order=osd_ord)

    rng = np.random.default_rng(seed + 7777)
    p1 = np.clip(p_i * rng.uniform(0.75, 1.35, n_err), 1e-10, 0.45).tolist()
    p2 = np.clip(p_i * rng.uniform(0.75, 1.35, n_err), 1e-10, 0.45).tolist()
    p3 = np.clip(p_i * rng.uniform(0.70, 1.40, n_err), 1e-10, 0.45).tolist()
    p4 = np.clip(p_i * rng.uniform(0.70, 1.40, n_err), 1e-10, 0.45).tolist()
    bp_rs = [
        BpDecoder(H_i, error_channel=p_list, max_iter=30, bp_method="minimum_sum", ms_scaling_factor=0.0, schedule="serial"),
        BpDecoder(H_i, error_channel=p_list, max_iter=30, bp_method="minimum_sum", ms_scaling_factor=0.8, schedule="serial", random_schedule_seed=11),
        BpDecoder(H_i, error_channel=p_list, max_iter=20, bp_method="product_sum", schedule="serial", random_schedule_seed=22),
        BpDecoder(H_i, error_channel=p1, max_iter=30, bp_method="minimum_sum", ms_scaling_factor=0.0, schedule="serial", random_schedule_seed=33),
        BpDecoder(H_i, error_channel=p2, max_iter=30, bp_method="minimum_sum", ms_scaling_factor=0.625, schedule="serial", random_schedule_seed=44),
    ]
    hard_d = [
        d_ms_osdcs,
        BpLsdDecoder(H_i, error_channel=p3, max_iter=30, bp_method="minimum_sum", ms_scaling_factor=0.0, schedule="serial", random_schedule_seed=55, lsd_method="LSD_CS", lsd_order=4),
        d_lsd4,
        BpLsdDecoder(H_i, error_channel=p4, max_iter=30, bp_method="minimum_sum", ms_scaling_factor=0.75, schedule="serial", random_schedule_seed=77, lsd_method="LSD_CS", lsd_order=4),
        d_ps_lsd4,
    ]

    errs = {
        "seq_MS_OSD0": err_seq,
        "int_MS_OSD0": 0,
        "int_MS00_ser_LSD_CS4": 0,
        "int_PS_ser_LSD_CS4": 0,
        "int_MS0625_ser_OSD_CS": 0,
        "int_ENSEMBLE_ML": 0,
    }
    for i in range(n_shots):
        s = dets_i[i]
        if not np.any(s):
            continue
        o = obs_i[i]
        c_osd0 = d_osd0.decode(s)
        c_lsd4 = d_lsd4.decode(s)
        c_ps = d_ps_lsd4.decode(s)
        c_osdcs = d_ms_osdcs.decode(s)

        if np.any(((L_i @ c_osd0) & 1) ^ o): errs["int_MS_OSD0"] += 1
        if np.any(((L_i @ c_lsd4) & 1) ^ o): errs["int_MS00_ser_LSD_CS4"] += 1
        if np.any(((L_i @ c_ps) & 1) ^ o): errs["int_PS_ser_LSD_CS4"] += 1
        if np.any(((L_i @ c_osdcs) & 1) ^ o): errs["int_MS0625_ser_OSD_CS"] += 1

        # Ensemble ML
        best_c = None; best_cost = 1e18
        for r_idx, bp in enumerate(bp_rs):
            cand = bp.decode(s)
            if bp.converge:
                cost = float(np.dot(cand, llrs))
                if cost < best_cost: best_cost = cost; best_c = cand
                if r_idx == 0: break
        if best_c is None:
            for cand in (c_osdcs, c_lsd4, c_ps):
                cost = float(np.dot(cand, llrs))
                if cost < best_cost: best_cost = cost; best_c = cand
            for dec in (hard_d[1], hard_d[3]):
                cand = dec.decode(s)
                cost = float(np.dot(cand, llrs))
                if cost < best_cost: best_cost = cost; best_c = cand
        if np.any(((L_i @ best_c) & 1) ^ o): errs["int_ENSEMBLE_ML"] += 1

    return {"shots": n_shots, "errors": errs, "elapsed_s": time.time() - t0}


# ---------------------------------------------------------------------------
# Parallel Point Runner
# ---------------------------------------------------------------------------

def run_point_parallel(
    pool: ProcessPoolExecutor,
    circuit: stim.Circuit,
    decoder_mode: str,
    total_shots: int,
    is_small: bool,
    rounds: int,
    base_seed: int = 202600,
) -> Dict[str, object]:
    t0 = time.time()
    c_str = str(circuit)
    n_chunks = min(MAX_WORKERS, max(1, total_shots // 25))
    base_n = total_shots // n_chunks
    rem = total_shots % n_chunks
    tasks = [
        (c_str, decoder_mode, base_n + (1 if k < rem else 0), base_seed + 1009 * k, is_small)
        for k in range(n_chunks)
    ]
    results = list(pool.map(_eval_chunk_worker, tasks))

    tot_s = sum(r["shots"] for r in results)
    tot_e = sum(r["errors"] for r in results)
    tot_conv = sum(r["bp_conv"] for r in results)
    tot_hard = sum(r["hard_shots"] for r in results)
    per_obs = np.sum([np.array(r["per_obs"], dtype=np.int64) for r in results], axis=0)
    pL = tot_e / tot_s
    lo, hi = wilson_ci(tot_e, tot_s)
    return {
        "shots": tot_s,
        "errors": tot_e,
        "p_L": pL,
        "p_L_per_round": per_round_rate(pL, rounds),
        "ci95_lo": lo,
        "ci95_hi": hi,
        "per_obs_p_L_mean": float(np.mean(per_obs / tot_s)),
        "bp_conv_rate": round(tot_conv / tot_s, 4),
        "hard_shot_rate": round(tot_hard / tot_s, 4),
        "dem_detectors": results[0]["dem_detectors"],
        "dem_faults": results[0]["dem_faults"],
        "wall_s": round(time.time() - t0, 2),
    }


def run_ablation_parallel(
    pool: ProcessPoolExecutor,
    c_seq: stim.Circuit,
    c_int: stim.Circuit,
    total_shots: int,
    is_small: bool,
    base_seed: int = 99000,
) -> Dict[str, object]:
    t0 = time.time()
    s_str, i_str = str(c_seq), str(c_int)
    n_chunks = min(MAX_WORKERS, max(1, total_shots // 20))
    base_n = total_shots // n_chunks
    rem = total_shots % n_chunks
    tasks = [
        (s_str, i_str, base_n + (1 if k < rem else 0), base_seed + 773 * k, is_small)
        for k in range(n_chunks)
    ]
    res_list = list(pool.map(_ablation_chunk_worker, tasks))
    tot_s = sum(r["shots"] for r in res_list)
    keys = list(res_list[0]["errors"].keys())
    out_modes = {}
    for k in keys:
        e = sum(r["errors"][k] for r in res_list)
        lo, hi = wilson_ci(e, tot_s)
        out_modes[k] = {"shots": tot_s, "errors": e, "p_L": e / tot_s, "ci95_lo": lo, "ci95_hi": hi}
    return {"shots": tot_s, "wall_s": round(time.time() - t0, 2), "modes": out_modes}


def load_historical_baselines() -> Tuple[Dict[str, object], Dict[str, object]]:
    """Load exact sequential baselines & Surface Code STV references from track_stim JSONs."""
    t3_json = json.loads((TRACK_STIM_DIR / "circuit_noise_results.json").read_text(encoding="utf-8"))
    w66_json = json.loads((TRACK_STIM_DIR / "w66_circuit_noise_results.json").read_text(encoding="utf-8"))
    baselines: Dict[str, object] = {}
    for lbl in ("T3_m12_d4", "T3_m27_d5", "T3_m38_d6"):
        baselines[lbl] = t3_json["qldpc_multiround"][lbl]
    for lbl in ("S4Z2_64_m11_d6", "S4Z2_64_m17_d7", "A5Z2_64_L3_d6", "S5_54_m7_d6"):
        baselines[lbl] = w66_json["qldpc_multiround"][lbl]
    return baselines, t3_json["space_time_volume"]


def _lookup_p(pts: List[Dict[str, object]], p_val: float) -> Optional[Dict[str, object]]:
    for pt in pts:
        if abs(float(pt["p"]) - p_val) < 1e-9:
            return pt
    return None


def main() -> None:
    t0_all = time.time()
    print(f"=== TRACK C: INTERLEAVED D=8 + UPGRADED DECODERS BENCHMARK (workers={MAX_WORKERS}) ===", flush=True)

    champs = load_all_7_champions()
    champ_map = {c.label: (c, fc3, par_ccz) for c, fc3, par_ccz in champs}
    schedules = load_schedules(THIS_DIR / "interleaved_schedules.json")
    schedule_audit = json.loads((THIS_DIR / "schedule_audit.json").read_text(encoding="utf-8"))
    hist_baselines, sc_stv_ref = load_historical_baselines()

    out_path = THIS_DIR / "evolve_qldpc_results.json"
    out: Dict[str, object] = {
        "p_grid": P_GRID,
        "workers": MAX_WORKERS,
        "schedule_audit": schedule_audit,
        "paired_ablation": {},
        "benchmarks": {},
        "suppression_gains": {},
        "thresholds": {},
        "space_time_volume": {},
    }

    with ProcessPoolExecutor(max_workers=MAX_WORKERS) as pool:
        # -------------------------------------------------------------------
        # [1/3] Controlled 6-Way Paired Decoder Ablation (T3_m27, S4Z2_m11, S4Z2_m17)
        # -------------------------------------------------------------------
        print("\n--- [1/3] Controlled 6-Way Paired Decoder Ablation ---", flush=True)
        ablation_targets = [
            ("T3_m27_d5", 1000, [1e-3, 2e-3]),
            ("S4Z2_64_m11_d6", 300, [1e-3, 2e-3]),
            ("S4Z2_64_m17_d7", 250, [1e-3]),
        ]
        for lbl, n_s, ps in ablation_targets:
            spec, fc3, _ = champ_map[lbl]
            is_small = spec.n <= 150
            if fc3 is not None:
                xl = edge_color_bipartite(spec.H_X)
                zl = build_general_hook_safe_z_schedule(spec.H_X, spec.H_Z, fc3)
            else:
                xl, zl = build_cnot_schedule(spec, hook_opt=True)
            out["paired_ablation"][lbl] = {}
            for nm in ("std_stim", "sd_idle"):
                out["paired_ablation"][lbl][nm] = {}
                for p in ps:
                    c_seq = build_css_memory_circuit(
                        spec, rounds=spec.dZ_code, basis="X", p=p, noise_model=nm,
                        hook_opt=True, x_layers=xl, z_layers=zl,
                    )
                    c_int = build_interleaved_memory_circuit(
                        spec, rounds=spec.dZ_code, basis="X", p=p, noise_model=nm,
                        schedule=schedules[lbl],
                    )
                    ab = run_ablation_parallel(pool, c_seq, c_int, total_shots=n_s, is_small=is_small)
                    out["paired_ablation"][lbl][nm][f"p_{p:.0e}"] = ab
                    m = ab["modes"]
                    print(
                        f"  [ABL {lbl:14s} {nm:8s} p={p:.0e} N={n_s:4d} ({ab['wall_s']:5.1f}s)] "
                        f"seq_OSD0={m['seq_MS_OSD0']['p_L']:.4f} -> int_OSD0={m['int_MS_OSD0']['p_L']:.4f} -> "
                        f"int_LSD4={m['int_MS00_ser_LSD_CS4']['p_L']:.4f} | PS_LSD4={m['int_PS_ser_LSD_CS4']['p_L']:.4f} | "
                        f"OSD_CS={m['int_MS0625_ser_OSD_CS']['p_L']:.4f} | ENS_ML={m['int_ENSEMBLE_ML']['p_L']:.4f}",
                        flush=True,
                    )
        out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")

        # -------------------------------------------------------------------
        # [2/3] Full 7-Code x 2-Model x 6-p Stim DEM Sweep (3 Decoder Tiers!)
        # -------------------------------------------------------------------
        print("\n--- [2/3] Full 7-Code x 2-Noise-Model x 6-p Stim DEM Benchmarks ---", flush=True)
        for spec, fc3, par_ccz in champs:
            lbl = spec.label
            is_small = spec.n <= 150
            r_mem = spec.dZ_code
            sched = schedules[lbl]
            out["benchmarks"][lbl] = {"rounds": r_mem, "cnot_depth": sched.depth, "models": {}}

            for nm in ("std_stim", "sd_idle"):
                out["benchmarks"][lbl]["models"][nm] = {
                    "int_MS_OSD0": [],
                    "int_MS00_ser_LSD_CS4": [],
                    "int_ENSEMBLE_ML": [],
                }
                for tier, mode in [
                    ("int_MS_OSD0", "MS_OSD0"),
                    ("int_MS00_ser_LSD_CS4", "MS00_ser_LSD_CS4"),
                    ("int_ENSEMBLE_ML", "ENSEMBLE_ML"),
                ]:
                    pts = []
                    for p in P_GRID:
                        if is_small:
                            n_shots = 4000 if p <= 1e-3 else (2000 if p <= 3e-3 else 1000)
                        elif mode != "ENSEMBLE_ML":
                            n_shots = 2000 if p <= 1e-3 else (600 if p == 2e-3 else 300)
                        else:
                            # ENSEMBLE_ML on large w66 codes (fast at low p via Stage-1 BP!)
                            if p == 5e-4:
                                n_shots = 1500
                            elif p == 1e-3:
                                n_shots = 1000
                            elif p == 2e-3:
                                n_shots = 350
                            elif p == 3e-3:
                                n_shots = 200
                            else:
                                n_shots = 120

                        c_int = build_interleaved_memory_circuit(
                            spec, rounds=r_mem, basis="X", p=p, noise_model=nm, schedule=sched
                        )
                        pt = run_point_parallel(
                            pool, c_int, decoder_mode=mode, total_shots=n_shots,
                            is_small=is_small, rounds=r_mem,
                            base_seed=202600 + int(p * 1e6) + (0 if nm == "std_stim" else 50000),
                        )
                        pt["p"] = p
                        pts.append(pt)
                    out["benchmarks"][lbl]["models"][nm][tier] = pts
                    summary = " | ".join(
                        f"p={pt['p']:.0e}:{pt['p_L']:.2e}({pt['errors']}/{pt['shots']})"
                        for pt in pts
                    )
                    tot_w = sum(pt["wall_s"] for pt in pts)
                    print(f"  [{lbl:14s} {nm:8s} {tier:20s} ({tot_w:5.1f}s)] {summary}", flush=True)

            # Checkpoint after every code!
            out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")

    # -----------------------------------------------------------------------
    # [3/3] Suppression Gains, Exact Thresholds, and Updated STV vs Surface Code
    # -----------------------------------------------------------------------
    print("\n--- [3/3] Computing Suppression Gains, Thresholds & Updated STV ---", flush=True)

    # 3A. Exact before-vs-after p_L suppression ratios at p = 5e-4 and 1e-3
    for nm in ("std_stim", "sd_idle"):
        out["suppression_gains"][nm] = {}
        for spec, _, _ in champs:
            lbl = spec.label
            hist_pts = hist_baselines[lbl]["models"][nm]["X_mem"]
            out["suppression_gains"][nm][lbl] = {}
            for p_eval in (5e-4, 1e-3):
                p_key = f"p_{p_eval:.0e}"
                h_pt = _lookup_p(hist_pts, p_eval)
                h_pL = float(h_pt["p_L"])
                rec = {
                    "seq_baseline_pL": h_pL,
                    "seq_baseline_err_shots": f"{h_pt['errors']}/{h_pt['shots']}",
                }
                for tier in ("int_MS_OSD0", "int_MS00_ser_LSD_CS4", "int_ENSEMBLE_ML"):
                    n_pt = _lookup_p(out["benchmarks"][lbl]["models"][nm][tier], p_eval)
                    n_pL = float(n_pt["p_L"])
                    # Use empirical ratio when n_pL > 0, and ci95_hi lower bound ratio when 0 errors!
                    ratio = (h_pL / n_pL) if n_pL > 0 else None
                    ratio_lb = (h_pL / n_pt["ci95_hi"]) if n_pt["ci95_hi"] > 0 else None
                    rec[tier] = {
                        "p_L": n_pL,
                        "ci95_lo": n_pt["ci95_lo"],
                        "ci95_hi": n_pt["ci95_hi"],
                        "err_shots": f"{n_pt['errors']}/{n_pt['shots']}",
                        "suppression_ratio": round(ratio, 2) if ratio is not None else "inf (0 errors)",
                        "suppression_ratio_ci95_lb": round(ratio_lb, 2) if ratio_lb is not None else None,
                    }
                out["suppression_gains"][nm][lbl][p_key] = rec

    # 3B. Threshold crossings (per-round p_L)
    for nm in ("std_stim", "sd_idle"):
        th = {}
        # Historical baseline thresholds
        def _curve_hist(lbl):
            pts = hist_baselines[lbl]["models"][nm]["X_mem"]
            return [(p, _lookup_p(pts, p)["p_L_per_round"]) for p in P_GRID]

        def _curve_new(lbl, tier):
            pts = out["benchmarks"][lbl]["models"][nm][tier]
            return [(p, _lookup_p(pts, p)["p_L_per_round"]) for p in P_GRID]

        th["seq_baseline"] = {
            "T3_d4_d5": estimate_threshold(_curve_hist("T3_m12_d4"), _curve_hist("T3_m27_d5")),
            "T3_d5_d6": estimate_threshold(_curve_hist("T3_m27_d5"), _curve_hist("T3_m38_d6")),
            "T3_d4_d6": estimate_threshold(_curve_hist("T3_m12_d4"), _curve_hist("T3_m38_d6")),
            "S4Z2_64_d6_d7": estimate_threshold(_curve_hist("S4Z2_64_m11_d6"), _curve_hist("S4Z2_64_m17_d7")),
        }
        for tier in ("int_MS_OSD0", "int_MS00_ser_LSD_CS4", "int_ENSEMBLE_ML"):
            th[tier] = {
                "T3_d4_d5": estimate_threshold(_curve_new("T3_m12_d4", tier), _curve_new("T3_m27_d5", tier)),
                "T3_d5_d6": estimate_threshold(_curve_new("T3_m27_d5", tier), _curve_new("T3_m38_d6", tier)),
                "T3_d4_d6": estimate_threshold(_curve_new("T3_m12_d4", tier), _curve_new("T3_m38_d6", tier)),
                "S4Z2_64_d6_d7": estimate_threshold(_curve_new("S4Z2_64_m11_d6", tier), _curve_new("S4Z2_64_m17_d7", tier)),
            }
        out["thresholds"][nm] = th

    # 3C. Updated Space-Time Volume (STV) vs Rotated Surface Code GF d=5 and Litinski d=7
    for nm in ("std_stim", "sd_idle"):
        out["space_time_volume"][nm] = {}
        for p_eval in (1e-3, 5e-4):
            p_key = f"p_{p_eval:.0e}"
            gf5 = sc_stv_ref[nm][p_key]["surface_code_factories"][1]["GF_8T_to_CCZ"]
            lit7 = sc_stv_ref[nm][p_key]["surface_code_factories"][2]["Litinski_15to1_4T_to_CCZ"]
            entries = []
            for spec, _, par_ccz in champs:
                lbl = spec.label
                au = schedule_audit[lbl]
                q_blk = int(au["total_qubits"])
                q_3blk = 3 * q_blk
                cnot_seq = int(au["seq_cnot_depth"][2])
                cnot_int = int(au["interleaved_cnot_depth"])
                n_par = max(1, int(par_ccz))
                r_ss = spec.dZ_code + 2
                r_cons = 2 * spec.dZ_code + 1

                pt_ens = _lookup_p(out["benchmarks"][lbl]["models"][nm]["int_ENSEMBLE_ML"], p_eval)
                pt_seq = _lookup_p(hist_baselines[lbl]["models"][nm]["X_mem"], p_eval)

                stv_qr_ss = round((q_3blk * r_ss) / n_par, 1)
                stv_qt_ss_seq = round((q_3blk * r_ss * cnot_seq) / n_par, 1)
                stv_qt_ss_int = round((q_3blk * r_ss * cnot_int) / n_par, 1)
                stv_qr_cons = round((q_3blk * r_cons) / n_par, 1)
                stv_qt_cons_int = round((q_3blk * r_cons * cnot_int) / n_par, 1)

                entries.append({
                    "label": lbl,
                    "dZ_code": spec.dZ_code,
                    "dZ_circ_r3": au["dZ_circ_r3"],
                    "q_per_block": q_blk,
                    "q_3blocks": q_3blk,
                    "disjoint_3blk_ccz_lb": n_par,
                    "cnot_depth_seq": cnot_seq,
                    "cnot_depth_int": cnot_int,
                    "stv_qubit_rounds_per_CCZ_ss": stv_qr_ss,
                    "stv_qubit_cnot_ticks_per_CCZ_ss_seq": stv_qt_ss_seq,
                    "stv_qubit_cnot_ticks_per_CCZ_ss_int": stv_qt_ss_int,
                    "stv_qubit_rounds_per_CCZ_cons": stv_qr_cons,
                    "stv_qubit_cnot_ticks_per_CCZ_cons_int": stv_qt_cons_int,
                    "vs_GF_d5_qrounds_ss": round(gf5["stv_qubit_rounds_per_CCZ"] / stv_qr_ss, 2),
                    "vs_GF_d5_qticks_ss": round(gf5["stv_qubit_cnot_ticks_per_CCZ"] / stv_qt_ss_int, 2),
                    "vs_Litinski_d7_qrounds_ss": round(lit7["stv_qubit_rounds_per_CCZ"] / stv_qr_ss, 2),
                    "vs_Litinski_d7_qticks_ss": round(lit7["stv_qubit_cnot_ticks_per_CCZ"] / stv_qt_ss_int, 2),
                    "seq_baseline_pL": pt_seq["p_L"],
                    "int_ENSEMBLE_ML_pL": pt_ens["p_L"],
                    "int_ENSEMBLE_ML_ci95_hi": pt_ens["ci95_hi"],
                })
            out["space_time_volume"][nm][p_key] = {
                "ref_GF_d5": gf5,
                "ref_Litinski_d7": lit7,
                "qldpc_fountains": entries,
            }

    out["total_runtime_s"] = round(time.time() - t0_all, 1)
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== TRACK C BENCHMARK COMPLETE in {out['total_runtime_s']}s! Saved to {out_path} ===", flush=True)
    print("Thresholds:", json.dumps(out["thresholds"], indent=2), flush=True)


if __name__ == "__main__":
    main()
