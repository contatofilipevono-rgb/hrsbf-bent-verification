"""
Generate, noiselessly verify, noisy-simulate, and stage the two single-register
OpenQASM 3.0 jobs for live IBM `ibm_kingston` (156q Heron R2) execution:
  - Job A (`kingston_jobA_36q_encoder.qasm`): 36q pure CSS |000>_L encoder (55 CNOTs)
  - Job B (`kingston_jobB_84q_singleshot.qasm`): 84q full single-shot X/Z checks + weight-6 metachecks (271 CNOTs)
"""
from __future__ import annotations

import json
import pathlib
import shutil
import sys
from typing import Dict, List, Tuple

import numpy as np
import stim
from ldpc.bposd_decoder import BpOsdDecoder
from scipy import sparse

THIS_DIR = pathlib.Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from ibm_kingston_design import (
    add_heron_noise,
    build_spanning_tree_css_encoder,
    parse_qasm3_to_stim,
)
from qldpc_stim_builder import CSSCodeSpec, build_cnot_schedule, load_champion_codes

SANDBOX_REFS = pathlib.Path(
    r"C:\Users\Valer\.gemini\antigravity\brain\9e545712-73e8-45ef-9e6c-78a499e8c489\browser_sandbox\references"
)


def build_job_a_qasm(code: CSSCodeSpec) -> Tuple[str, Dict[str, int]]:
    n = code.n
    enc_steps = build_spanning_tree_css_encoder(code.H_X)
    lines = [
        "OPENQASM 3.0;",
        'include "stdgates.inc";',
        f"// IBM Kingston Job A: {code.label} [[{n},{code.k},dZ={code.dZ_code},dX={code.dX_code}]] 36q CSS |000>_L Encoder",
        f"qubit[{n}] q;",
        f"bit[{n}] c;",
    ]
    n_h = 0
    n_cx = 0
    for pivot_e, targets in enc_steps:
        lines.append(f"h q[{pivot_e}];")
        n_h += 1
        for tgt in targets:
            lines.append(f"cx q[{pivot_e}], q[{tgt}];")
            n_cx += 1
    lines.append("barrier q;")
    for i in range(n):
        lines.append(f"c[{i}] = measure q[{i}];")
    return "\n".join(lines) + "\n", {"qubits": n, "h": n_h, "cx": n_cx}


def build_job_b_qasm(code: CSSCodeSpec) -> Tuple[str, Dict[str, int]]:
    n = code.n
    mX = code.H_X.shape[0]
    mZ = code.H_Z.shape[0]
    total_q = n + mX + mZ
    enc_steps = build_spanning_tree_css_encoder(code.H_X)
    x_layers, z_layers = build_cnot_schedule(code, hook_opt=True)

    lines = [
        "OPENQASM 3.0;",
        'include "stdgates.inc";',
        f"// IBM Kingston Job B: {code.label} [[{n},{code.k},dZ={code.dZ_code},dX={code.dX_code}]] 84q Single-Shot QEC + Metachecks",
        f"// Single register map: c[0..{n-1}] data, c[{n}..{n+mX-1}] X-checks, c[{n+mX}..{total_q-1}] Z-checks",
        f"qubit[{total_q}] q;",
        f"bit[{total_q}] c;",
    ]
    n_h = 0
    n_cx = 0
    for pivot_e, targets in enc_steps:
        lines.append(f"h q[{pivot_e}];")
        n_h += 1
        for tgt in targets:
            lines.append(f"cx q[{pivot_e}], q[{tgt}];")
            n_cx += 1
    lines.append("barrier q;")
    for a in range(mX):
        lines.append(f"h q[{n + a}];")
        n_h += 1
    for lay in x_layers:
        for a, d in lay:
            lines.append(f"cx q[{n + a}], q[{d}];")
            n_cx += 1
    for a in range(mX):
        lines.append(f"h q[{n + a}];")
        n_h += 1
    lines.append("barrier q;")
    for lay in z_layers:
        for b, d in lay:
            lines.append(f"cx q[{d}], q[{n + mX + b}];")
            n_cx += 1
    lines.append("barrier q;")
    for i in range(total_q):
        lines.append(f"c[{i}] = measure q[{i}];")
    return "\n".join(lines) + "\n", {"qubits": total_q, "h": n_h, "cx": n_cx}


def verify_and_sim_job_a(code: CSSCodeSpec, qasm_str: str, shots: int = 8000) -> Dict[str, object]:
    c_nl = parse_qasm3_to_stim(qasm_str)
    s0 = c_nl.compile_sampler(seed=2026).sample(1000).astype(np.uint8)
    assert np.all(((s0 @ code.H_Z.T) & 1) == 0), "Job A noiseless H_Z failed!"
    assert np.all(((s0 @ code.L_Z.T) & 1) == 0), "Job A noiseless L_Z failed!"

    H_Z_csc = sparse.csc_matrix(code.H_Z)
    regimes = [
        ("Heron_R2_nominal", 0.0003, 0.003, 0.010, 0.003),
        ("Heron_R2_routed_3x", 0.0005, 0.009, 0.015, 0.005),
        ("Heron_R2_routed_5x", 0.0010, 0.015, 0.020, 0.008),
    ]
    out = []
    for rname, p1, p2, pm, pr in regimes:
        cn = add_heron_noise(c_nl, p1=p1, p2=p2, p_meas=pm, p_reset=pr)
        samp = cn.compile_sampler(seed=2026).sample(shots).astype(np.uint8)
        raw_lz = (samp @ code.L_Z.T) & 1
        raw_fail = float(np.mean(np.any(raw_lz != 0, axis=1)))
        syn = (samp @ code.H_Z.T) & 1
        ps_mask = np.all(syn == 0, axis=1)
        ps_acc = float(np.mean(ps_mask))
        ps_fail = float(np.mean(np.any(raw_lz[ps_mask] != 0, axis=1))) if np.any(ps_mask) else None
        dec = BpOsdDecoder(
            H_Z_csc,
            error_rate=min(0.25, max(0.01, 4.0 * p2 + pm)),
            max_iter=30,
            bp_method="minimum_sum",
            ms_scaling_factor=0.625,
            osd_method="OSD_CS",
            osd_order=4,
        )
        n_dec = min(shots, 4096)
        fails = 0
        for i in range(n_dec):
            corr = dec.decode(syn[i]).astype(np.uint8)
            if np.any((code.L_Z @ (samp[i] ^ corr)) & 1):
                fails += 1
        out.append({
            "regime": rname,
            "raw_logical_Z_fail": raw_fail,
            "bposd_decoded_logical_Z_fail": fails / n_dec,
            "suppression_factor": (raw_fail / (fails / n_dec)) if fails > 0 else float("inf"),
            "postselected_accept_rate": ps_acc,
            "postselected_logical_Z_fail": ps_fail,
            "mean_z_stab_violations_out_of_36": float(np.mean(syn.sum(axis=1))),
        })
    return {"noiseless_verified_1000_shots": True, "noisy_benchmarks": out}


def verify_job_b_noiseless(code: CSSCodeSpec, qasm_str: str) -> Dict[str, object]:
    c_nl = parse_qasm3_to_stim(qasm_str)
    n, mX, mZ = code.n, code.H_X.shape[0], code.H_Z.shape[0]
    s0 = c_nl.compile_sampler(seed=2026).sample(1000).astype(np.uint8)
    cd = s0[:, :n]
    cx = s0[:, n:n + mX]
    cz = s0[:, n + mX:n + mX + mZ]
    assert np.all(cx == 0), "Job B noiseless X-checks failed!"
    assert np.all(cz == 0), "Job B noiseless Z-checks failed!"
    assert np.all(((cz @ code.M_Z.T) & 1) == 0), "Job B noiseless metachecks failed!"
    assert np.all(((cd @ code.H_Z.T) & 1) == 0), "Job B noiseless data H_Z failed!"
    assert np.all(((cd @ code.L_Z.T) & 1) == 0), "Job B noiseless data L_Z failed!"
    return {"noiseless_verified_1000_shots": True}


if __name__ == "__main__":
    codes = load_champion_codes(include_hyp45=False)
    t3 = [c for c in codes if c.label == "T3_m12_d4"][0]

    qasm_a, meta_a = build_job_a_qasm(t3)
    qasm_b, meta_b = build_job_b_qasm(t3)

    path_a = THIS_DIR / "kingston_jobA_36q_encoder.qasm"
    path_b = THIS_DIR / "kingston_jobB_84q_singleshot.qasm"
    path_a.write_text(qasm_a, encoding="utf-8")
    path_b.write_text(qasm_b, encoding="utf-8")

    sim_a = verify_and_sim_job_a(t3, qasm_a)
    ver_b = verify_job_b_noiseless(t3, qasm_b)

    SANDBOX_REFS.mkdir(parents=True, exist_ok=True)
    ref_a = SANDBOX_REFS / "kingston_jobA_36q_encoder.qasm"
    ref_b = SANDBOX_REFS / "kingston_jobB_84q_singleshot.qasm"
    shutil.copy2(path_a, ref_a)
    shutil.copy2(path_b, ref_b)

    summary = {
        "jobA": {"path": str(path_a), "staged_ref": str(ref_a), "meta": meta_a, "sim": sim_a},
        "jobB": {"path": str(path_b), "staged_ref": str(ref_b), "meta": meta_b, "ver": ver_b},
    }
    (THIS_DIR / "kingston_jobs_manifest.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
