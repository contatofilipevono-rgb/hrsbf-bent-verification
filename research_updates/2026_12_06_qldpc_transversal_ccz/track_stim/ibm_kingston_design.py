"""
Track Stim — IBM Kingston (156q Heron R2) Executable OpenQASM 3.0 Hardware Blueprint
and Noisy Stim Sanity-Check Simulator for `T3_m12_d4` ([[36, 3, d_Z=4, d_X=8]], w=(6,4)).

Generates:
  - `track_stim/ibm_kingston_qldpc_experiment.qasm` (84 qubits, 271 CNOTs pre-routing)
  - Full noiseless + realistic Heron R2 noisy Stim verification of:
      (1) 55-CNOT spanning-tree unitary CSS encoder for |000>_L
      (2) 12 weight-6 X-checks + 36 weight-4 hook-safe Z-checks
      (3) 12 weight-6 single-shot metachecks M_Z @ s_Z == 0
      (4) Raw vs Single-Shot Metacheck BP+OSD vs Final-Syndrome Decoded logical Z error rates
"""
from __future__ import annotations

import json
import pathlib
import sys
from collections import deque
from typing import Dict, List, Tuple

import numpy as np
import stim
from ldpc.bposd_decoder import BpOsdDecoder
from scipy import sparse

THIS_DIR = pathlib.Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from qldpc_stim_builder import CSSCodeSpec, build_cnot_schedule, load_champion_codes


def build_spanning_tree_css_encoder(H_X: np.ndarray) -> List[Tuple[int, List[int]]]:
    """
    Construct an EXACT minimal-CNOT unitary CSS encoder for |0...0>_L of any connected
    homological CSS code whose X-checks are vertex stars (every column of H_X has weight 2!).

    Algorithm:
      1. Build the vertex-edge graph from H_X (mX vertices, n edges).
      2. Run BFS from root vertex 0 to obtain a spanning tree T of (mX - 1) tree edges.
      3. Process the (mX - 1) non-root vertices in POST-ORDER (leaves -> root).
         For each vertex v with parent tree edge e_v:
           - Apply H(e_v)
           - Apply CX(e_v, e) for every other incident edge e != e_v of vertex v.
    Proof of exactness:
      - At the moment vertex v is processed, e_v has NEVER been touched (it only connects v
        to parent(v), which is processed strictly AFTER v), so e_v is in |0>.
      - H(e_v) creates stabilizer X_{e_v}; CX(e_v, e) maps X_{e_v} -> X_v = prod_{e in v} X_e.
      - Every subsequent step only touches edges of v (including e_v) as TARGETS of CX gates,
        which commute with X_v and leave all previously created stabilizers X_u invariant!
      - Since all (mX - 1) independent X-checks + all Z-checks (already +1 on |0>^n and
        commuting with X_v) + all logical Zs (commuting with X_v) are stabilized, the output
        state is the EXACT logical |0...0>_L state using ONLY sum_{v!=0} (deg(v)-1) CNOTs!
    """
    mX, n = H_X.shape
    assert np.all(H_X.sum(axis=0) == 2), "Spanning-tree encoder requires weight-2 columns (graph vertices)"

    # Build adjacency list: vertex -> list of (neighbor_vertex, edge_idx)
    adj: List[List[Tuple[int, int]]] = [[] for _ in range(mX)]
    for e in range(n):
        u, v = [int(x) for x in np.flatnonzero(H_X[:, e])]
        adj[u].append((v, e))
        adj[v].append((u, e))

    # BFS spanning tree from root 0
    parent_v = [-1] * mX
    parent_e = [-1] * mX
    order = []
    q = deque([0])
    visited = {0}
    while q:
        u = q.popleft()
        order.append(u)
        for v, e in adj[u]:
            if v not in visited:
                visited.add(v)
                parent_v[v] = u
                parent_e[v] = e
                q.append(v)
    assert len(visited) == mX, "Graph is not connected!"

    # Post-order (reverse BFS order, skipping root 0): children ALWAYS before parents!
    steps: List[Tuple[int, List[int]]] = []
    for v in reversed(order[1:]):
        pe = parent_e[v]
        others = [int(e) for e in np.flatnonzero(H_X[v]) if int(e) != pe]
        steps.append((pe, others))
    return steps


def build_kingston_experiment(code: CSSCodeSpec) -> Tuple[str, stim.Circuit, Dict[str, object]]:
    """
    Build BOTH:
      1. Clean, self-contained OpenQASM 3.0 program (`qasm_str`) for ibm_kingston (156q)
      2. Exact matching noiseless Stim circuit (`stim_nl`) for 100% faithful simulation
      3. Metadata dict with exact gate counts, qubit counts, and bit-register maps.
    """
    n = code.n
    mX = code.H_X.shape[0]
    mZ = code.H_Z.shape[0]
    total_q = n + mX + mZ
    assert total_q <= 156, f"Exceeds ibm_kingston 156q capacity: {total_q}"

    enc_steps = build_spanning_tree_css_encoder(code.H_X)
    x_layers, z_layers = build_cnot_schedule(code, hook_opt=True)

    # Track exact gate counts
    n_h = 0
    n_cx_enc = 0
    n_cx_x = 0
    n_cx_z = 0

    qasm_lines = [
        "OPENQASM 3.0;",
        'include "stdgates.inc";',
        f"// IBM Kingston (156q Heron R2) Single-Shot qLDPC Experiment: {code.label}",
        f"// Code: [[{n}, {code.k}, d_Z={code.dZ_code}, d_X={code.dX_code}]], checks w=({code.wX}, {code.wZ}), weight-{code.meta_w} metachecks",
        f"// Qubit map: q[0..{n-1}] data ({n}q), q[{n}..{n+mX-1}] X-anc ({mX}q), q[{n+mX}..{total_q-1}] Z-anc ({mZ}q)",
        f"// Total qubits: {total_q} / 156 (leaving {156 - total_q} spare heavy-hex routing qubits)",
        f"qubit[{total_q}] q;",
        f"bit[{mX}] c_x;",
        f"bit[{mZ}] c_z;",
        f"bit[{n}] c_d;",
        "",
        "// --- Stage 1: Exact Spanning-Tree Unitary CSS Encoder for |000>_L (55 CNOTs, 0 ancillas) ---",
    ]

    c = stim.Circuit()
    c.append("R", list(range(total_q)))

    # Stage 1: Unitary encoding of |000>_L
    for pivot_e, targets in enc_steps:
        qasm_lines.append(f"h q[{pivot_e}];")
        c.append("TICK")
        c.append("H", [pivot_e])
        n_h += 1
        for tgt in targets:
            qasm_lines.append(f"cx q[{pivot_e}], q[{tgt}];")
            c.append("TICK")
            c.append("CX", [pivot_e, tgt])
            n_cx_enc += 1

    qasm_lines.append("barrier q;")
    qasm_lines.append("")
    qasm_lines.append(f"// --- Stage 2: Weight-{code.wX} X-Check Syndrome Extraction ({len(x_layers)} CNOT layers) ---")

    # Prepare X-ancillas in |+>
    c.append("TICK")
    x_ancs = list(range(n, n + mX))
    c.append("H", x_ancs)
    for a in x_ancs:
        qasm_lines.append(f"h q[{a}];")
        n_h += 1

    for lay_idx, lay in enumerate(x_layers):
        qasm_lines.append(f"// X-check CNOT layer {lay_idx}")
        c.append("TICK")
        pairs = []
        for a, d in lay:
            qasm_lines.append(f"cx q[{n + a}], q[{d}];")
            pairs.extend([n + a, d])
            n_cx_x += 1
        c.append("CX", pairs)

    c.append("TICK")
    c.append("H", x_ancs)
    for a in x_ancs:
        qasm_lines.append(f"h q[{a}];")
        n_h += 1

    qasm_lines.append("barrier q;")
    qasm_lines.append("")
    qasm_lines.append(f"// --- Stage 3: Hook-Safe Opposite-Pair Weight-{code.wZ} Z-Check Extraction ({len(z_layers)} CNOT layers) ---")
    for lay_idx, lay in enumerate(z_layers):
        qasm_lines.append(f"// Z-check CNOT layer {lay_idx}")
        c.append("TICK")
        pairs = []
        for b, d in lay:
            qasm_lines.append(f"cx q[{d}], q[{n + mX + b}];")
            pairs.extend([d, n + mX + b])
            n_cx_z += 1
        c.append("CX", pairs)

    qasm_lines.append("barrier q;")
    qasm_lines.append("")
    qasm_lines.append("// --- Stage 4: Simultaneous Readout (X-checks, Z-checks + Metachecks, Data Z-basis) ---")
    c.append("TICK")
    # Measure order in Stim: X-ancillas (0..mX-1), Z-ancillas (mX..mX+mZ-1), Data (mX+mZ..mX+mZ+n-1)
    c.append("M", list(range(n, n + mX)) + list(range(n + mX, total_q)) + list(range(n)))
    for i in range(mX):
        qasm_lines.append(f"c_x[{i}] = measure q[{n + i}];")
    for i in range(mZ):
        qasm_lines.append(f"c_z[{i}] = measure q[{n + mX + i}];")
    for i in range(n):
        qasm_lines.append(f"c_d[{i}] = measure q[{i}];")

    qasm_str = "\n".join(qasm_lines) + "\n"
    meta = {
        "code_label": code.label,
        "n_data": n,
        "k_logical": code.k,
        "n_x_ancilla": mX,
        "n_z_ancilla": mZ,
        "total_qubits": total_q,
        "kingston_capacity": 156,
        "spare_routing_qubits": 156 - total_q,
        "num_h_gates": n_h,
        "num_cx_encoder": n_cx_enc,
        "num_cx_x_checks": n_cx_x,
        "num_cx_z_checks": n_cx_z,
        "total_2q_gates_prerouting": n_cx_enc + n_cx_x + n_cx_z,
        "x_cnot_depth": len(x_layers),
        "z_cnot_depth": len(z_layers),
        "num_metachecks": int(code.M_Z.shape[0]),
        "metacheck_weight": code.meta_w,
    }
    return qasm_str, c, meta


def parse_qasm3_to_stim(qasm_str: str) -> stim.Circuit:
    """
    Independent OpenQASM 3.0 -> Stim parser (verifies the emitted .qasm file directly
    without trusting the generator!). Supports qubit[], bit[], h, cx, measure, barrier.
    """
    c = stim.Circuit()
    n_q = 0
    meas_order: List[int] = []
    for raw in qasm_str.splitlines():
        line = raw.split("//", 1)[0].strip()
        if not line or line.startswith("OPENQASM") or line.startswith("include") or line.startswith("bit[") or line.startswith("barrier"):
            continue
        if line.startswith("qubit["):
            n_q = int(line.split("[")[1].split("]")[0])
            c.append("R", list(range(n_q)))
        elif line.startswith("h "):
            q_idx = int(line.split("[")[1].split("]")[0])
            c.append("H", [q_idx])
        elif line.startswith("cx "):
            parts = line[3:].rstrip(";").split(",")
            q0 = int(parts[0].split("[")[1].split("]")[0])
            q1 = int(parts[1].split("[")[1].split("]")[0])
            c.append("CX", [q0, q1])
        elif "= measure " in line:
            rhs = line.split("= measure ")[1].rstrip(";")
            q_idx = int(rhs.split("[")[1].split("]")[0])
            meas_order.append(q_idx)
        else:
            raise ValueError(f"Unrecognized OpenQASM 3.0 statement: {line}")
    assert n_q > 0 and len(meas_order) == n_q
    c.append("M", meas_order)
    return c


def add_heron_noise(noiseless: stim.Circuit, p1: float, p2: float, p_meas: float, p_reset: float) -> stim.Circuit:
    """Apply realistic IBM Kingston Heron R2 gate/measurement noise model to a Stim circuit."""
    out = stim.Circuit()
    for inst in noiseless.flattened():
        name = inst.name
        qs = [t.value for t in inst.targets_copy() if t.is_qubit_target]
        if name == "R":
            out.append(inst)
            if p_reset > 0:
                out.append("X_ERROR", qs, p_reset)
        elif name == "H":
            out.append(inst)
            if p1 > 0:
                out.append("DEPOLARIZE1", qs, p1)
        elif name == "CX":
            out.append(inst)
            if p2 > 0:
                out.append("DEPOLARIZE2", qs, p2)
        elif name == "M":
            if p_meas > 0:
                out.append("X_ERROR", qs, p_meas)
            out.append(inst)
        else:
            out.append(inst)
    return out


def simulate_kingston_experiment(code: CSSCodeSpec, qasm_str: str, shots: int = 20000) -> Dict[str, object]:
    """
    Verify the emitted OpenQASM 3.0 file directly via round-trip parsing + Stim simulation:
      1. Noiseless check (1000 shots): verify 100.00% deterministic 0 on all X-checks,
         Z-checks, weight-6 metachecks, final data Z-checks, and all 3 logical Z operators!
      2. Noisy Heron R2 checks at three realistic hardware operating points:
         - Heron R2 native-like (p2=0.002, p1=0.0002, p_meas=0.005)
         - Heron R2 typical     (p2=0.003, p1=0.0003, p_meas=0.010)
         - Heron R2 heavy-hex routed (p2=0.006, p1=0.0005, p_meas=0.015, accounting for ~2x SWAP overhead)
    """
    c_parsed = parse_qasm3_to_stim(qasm_str)
    n = code.n
    mX = code.H_X.shape[0]
    mZ = code.H_Z.shape[0]

    # 1. Noiseless 100% exact verification
    samp0 = c_parsed.compile_sampler(seed=2026).sample(1000).astype(np.uint8)
    cx0 = samp0[:, :mX]
    cz0 = samp0[:, mX:mX + mZ]
    cd0 = samp0[:, mX + mZ:]
    assert np.all(cx0 == 0), "Noiseless X-checks are not all 0!"
    assert np.all(cz0 == 0), "Noiseless Z-checks are not all 0!"
    assert np.all(((cz0 @ code.M_Z.T) & 1) == 0), "Noiseless metachecks failed!"
    assert np.all(((cd0 @ code.H_Z.T) & 1) == 0), "Noiseless data Z-stabilizers failed!"
    assert np.all(((cd0 @ code.L_Z.T) & 1) == 0), "Noiseless logical Z observables failed!"

    # 2. Noisy hardware sanity-check simulations
    H_Z_csc = sparse.csc_matrix(code.H_Z)
    M_Z_csc = sparse.csc_matrix(code.M_Z)

    regimes = [
        ("Heron_R2_optimistic", 0.0002, 0.002, 0.005, 0.002),
        ("Heron_R2_nominal",    0.0003, 0.003, 0.010, 0.003),
        ("Heron_R2_routed_2x",  0.0005, 0.006, 0.015, 0.005),
    ]
    sim_results = []
    for rname, p1, p2, pm, pr in regimes:
        c_noisy = add_heron_noise(c_parsed, p1=p1, p2=p2, p_meas=pm, p_reset=pr)
        samp = c_noisy.compile_sampler(seed=2026).sample(shots).astype(np.uint8)
        cx = samp[:, :mX]
        cz = samp[:, mX:mX + mZ]
        cd = samp[:, mX + mZ:]

        # Raw logical Z failure (any of 3 logicals flipped)
        raw_lz = (cd @ code.L_Z.T) & 1
        raw_fail = float(np.mean(np.any(raw_lz != 0, axis=1)))

        # Syndrome & metacheck statistics
        meta_viol = (cz @ code.M_Z.T) & 1
        meta_pass_rate = float(np.mean(np.all(meta_viol == 0, axis=1)))
        z_chk_pass_rate = float(np.mean(np.all(cz == 0, axis=1)))
        x_chk_pass_rate = float(np.mean(np.all(cx == 0, axis=1)))
        mean_meta_wt = float(np.mean(meta_viol.sum(axis=1)))
        mean_zchk_wt = float(np.mean(cz.sum(axis=1)))

        # Post-selected logical error rate (accept shots with zero Z-check AND zero final H_Z syndrome)
        final_z_syn = (cd @ code.H_Z.T) & 1
        ps_mask = np.all(cz == 0, axis=1) & np.all(final_z_syn == 0, axis=1)
        ps_accept = float(np.mean(ps_mask))
        ps_fail = float(np.mean(np.any(raw_lz[ps_mask] != 0, axis=1))) if np.any(ps_mask) else None

        # Post-processed BP+OSD decoding on final data Z-syndrome (H_Z @ cd)
        dec_Z = BpOsdDecoder(
            H_Z_csc,
            error_rate=max(0.01, 5.0 * p2 + pm),
            max_iter=30,
            bp_method="minimum_sum",
            ms_scaling_factor=0.625,
            osd_method="OSD_CS",
            osd_order=4,
        )
        dec_M = BpOsdDecoder(
            M_Z_csc,
            error_rate=max(0.01, 4.0 * p2 + pm),
            max_iter=30,
            bp_method="minimum_sum",
            ms_scaling_factor=0.625,
            osd_method="OSD_CS",
            osd_order=4,
        )
        # Decode a fast subsample (5000 shots) for BP+OSD decoded logical Z error rate & metacheck repair
        n_dec = min(shots, 5000)
        dec_final_fails = 0
        ss_repair_exact_syn_gain = 0
        raw_syn_mismatch = 0
        rep_syn_mismatch = 0
        for i in range(n_dec):
            syn_f = final_z_syn[i]
            corr = dec_Z.decode(syn_f)
            rem = cd[i] ^ corr.astype(np.uint8)
            if np.any((code.L_Z @ rem) & 1):
                dec_final_fails += 1
            # Single-shot metacheck repair of ancilla Z-syndrome cz[i]
            eta_hat = dec_M.decode(meta_viol[i]).astype(np.uint8)
            cz_rep = cz[i] ^ eta_hat
            # Check how often metacheck repair reduces Hamming distance to true final syndrome!
            d_raw = int(np.sum(cz[i] != syn_f))
            d_rep = int(np.sum(cz_rep != syn_f))
            raw_syn_mismatch += d_raw
            rep_syn_mismatch += d_rep
            if d_rep < d_raw:
                ss_repair_exact_syn_gain += 1

        sim_results.append({
            "regime": rname,
            "p1": p1,
            "p2": p2,
            "p_meas": pm,
            "p_reset": pr,
            "shots": shots,
            "raw_logical_Z_fail": raw_fail,
            "bposd_decoded_logical_Z_fail": dec_final_fails / n_dec,
            "postselected_accept_rate": ps_accept,
            "postselected_logical_Z_fail": ps_fail,
            "all_metachecks_zero_rate": meta_pass_rate,
            "all_z_checks_zero_rate": z_chk_pass_rate,
            "all_x_checks_zero_rate": x_chk_pass_rate,
            "mean_metacheck_violations_out_of_12": mean_meta_wt,
            "mean_z_check_triggers_out_of_36": mean_zchk_wt,
            "mean_syndrome_hamming_err_before_metacheck": raw_syn_mismatch / n_dec,
            "mean_syndrome_hamming_err_after_metacheck": rep_syn_mismatch / n_dec,
        })
    return {
        "noiseless_verified_shots": 1000,
        "noiseless_all_checks_and_logicals_zero": True,
        "noisy_simulations": sim_results,
    }


if __name__ == "__main__":
    codes = load_champion_codes(include_hyp45=False)
    t3 = [c for c in codes if c.label == "T3_m12_d4"][0]
    qasm_str, stim_nl, meta = build_kingston_experiment(t3)

    qasm_path = THIS_DIR / "ibm_kingston_qldpc_experiment.qasm"
    qasm_path.write_text(qasm_str, encoding="utf-8")
    print(f"Wrote OpenQASM 3.0 experiment to {qasm_path}")
    print(json.dumps(meta, indent=2))

    sim = simulate_kingston_experiment(t3, qasm_str, shots=10000)
    print("\n=== IBM KINGSTON NOISY SIMULATION SANITY CHECK ===")
    print(json.dumps(sim, indent=2))

    out_json = THIS_DIR / "ibm_kingston_sanity_check.json"
    out_json.write_text(json.dumps({"metadata": meta, "simulation": sim}, indent=2), encoding="utf-8")
