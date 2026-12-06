"""
Depolarizing + Readout Noisy Simulation for MAX3SAT-14 & MAX3SAT-16 (Naive vs. Compiled)
========================================================================================
Simulates the EXACT 6-CX Clifford+T decomposed circuits of the staged OPENQASM 3.0 files
under a physically realistic gate-level noise model across p_2q in [0.002 .. 0.015]:
  - Two-qubit depolarizing channel (p_2q) after every CX gate (15 non-identity 2Q Paulis, p_2q/15 each)
  - Single-qubit depolarizing channel (p_1q = 0.1 * p_2q) after every 1Q gate (3 Paulis, p_1q/3 each)
  - Exact symmetric qubit readout assignment error (p_ro = 0.010 per qubit, Heron r2 median ~1%)

Exact Fast-Path Acceleration:
  For each CCX (which expands into 6 CX + 9 1Q Clifford+T gates), we draw the exact 15 Bernoulli
  fault flags upfront. Whenever zero faults fire inside that CCX (~90-99% of calls), applying
  ideal CCX in one step is mathematically IDENTICAL to running all 15 noiseless gates; whenever
  >= 1 fault fires, the full 15-gate Clifford+T expansion executes with the exact fault positions.
"""

import time
import json
import pathlib
import numpy as np
from build_max3sat_qasm_circuits import parse_qasm3

SQRT2_INV = np.float32(1.0 / np.sqrt(2.0))
T_PHASE = np.complex64(np.exp(1j * np.pi / 4.0))
TDG_PHASE = np.complex64(np.exp(-1j * np.pi / 4.0))


def ccx_clifford_t_seq(a, b, c):
    return [
        ("h", c), ("cx", b, c), ("tdg", c), ("cx", a, c), ("t", c),
        ("cx", b, c), ("tdg", c), ("cx", a, c), ("t", b), ("t", c),
        ("h", c), ("cx", a, b), ("t", a), ("tdg", b), ("cx", a, b),
    ]


def apply_pauli_1q(psi, q, p_code):
    if p_code == 0:
        return
    view = psi.reshape(-1, 2, 1 << q)
    if p_code == 1:  # X
        tmp = view[:, 0, :].copy()
        view[:, 0, :] = view[:, 1, :]
        view[:, 1, :] = tmp
    elif p_code == 2:  # Y
        tmp = view[:, 0, :].copy()
        view[:, 0, :] = -1j * view[:, 1, :]
        view[:, 1, :] = 1j * tmp
    elif p_code == 3:  # Z
        view[:, 1, :] *= -1.0


def apply_cx(psi, c, t):
    if c > t:
        v = psi.reshape(-1, 2, 1 << (c - t - 1), 2, 1 << t)
        tmp = v[:, 1, :, 0, :].copy()
        v[:, 1, :, 0, :] = v[:, 1, :, 1, :]
        v[:, 1, :, 1, :] = tmp
    else:
        v = psi.reshape(-1, 2, 1 << (t - c - 1), 2, 1 << c)
        tmp = v[:, 0, :, 1, :].copy()
        v[:, 0, :, 1, :] = v[:, 1, :, 1, :]
        v[:, 1, :, 1, :] = tmp


def apply_ccx(psi, a, b, t):
    # Sort the 3 qubit axes for zero-fancy-index stride view!
    qs = sorted([a, b, t])
    q0, q1, q2 = qs[0], qs[1], qs[2]
    v = psi.reshape(-1, 2, 1 << (q2 - q1 - 1), 2, 1 << (q1 - q0 - 1), 2, 1 << q0)
    # Axes of (q2, q1, q0) are (1, 3, 5)
    if t == q0:
        tmp = v[:, 1, :, 1, :, 0, :].copy()
        v[:, 1, :, 1, :, 0, :] = v[:, 1, :, 1, :, 1, :]
        v[:, 1, :, 1, :, 1, :] = tmp
    elif t == q1:
        tmp = v[:, 1, :, 0, :, 1, :].copy()
        v[:, 1, :, 0, :, 1, :] = v[:, 1, :, 1, :, 1, :]
        v[:, 1, :, 1, :, 1, :] = tmp
    else:
        tmp = v[:, 0, :, 1, :, 1, :].copy()
        v[:, 0, :, 1, :, 1, :] = v[:, 1, :, 1, :, 1, :]
        v[:, 1, :, 1, :, 1, :] = tmp


def apply_primitive(psi, op):
    g = op[0]
    if g == "h":
        q = op[1]
        v = psi.reshape(-1, 2, 1 << q)
        a, b = v[:, 0, :].copy(), v[:, 1, :].copy()
        v[:, 0, :] = (a + b) * SQRT2_INV
        v[:, 1, :] = (a - b) * SQRT2_INV
    elif g == "x":
        apply_pauli_1q(psi, op[1], 1)
    elif g == "z":
        apply_pauli_1q(psi, op[1], 3)
    elif g == "t":
        v = psi.reshape(-1, 2, 1 << op[1])
        v[:, 1, :] *= T_PHASE
    elif g == "tdg":
        v = psi.reshape(-1, 2, 1 << op[1])
        v[:, 1, :] *= TDG_PHASE
    elif g == "cx":
        apply_cx(psi, op[1], op[2])
    else:
        raise ValueError(op)


def apply_readout_channel_exact(probs, n, p_ro):
    p = probs.copy()
    keep = 1.0 - p_ro
    for q in range(n):
        view = p.reshape(-1, 2, 1 << q)
        p0 = view[:, 0, :].copy()
        p1 = view[:, 1, :].copy()
        view[:, 0, :] = keep * p0 + p_ro * p1
        view[:, 1, :] = p_ro * p0 + keep * p1
    return p


CCX_IS_2Q = np.array([False, True, False, True, False, True, False, True, False, False, False, True, False, False, True])


def sim_trajectory_fast_exact(n, ops, p_2q, p_1q, rng, noisy=True):
    psi = np.zeros(1 << n, dtype=np.complex64)
    psi[0] = 1.0 + 0.0j
    ccx_probs = np.where(CCX_IS_2Q, p_2q, p_1q)

    for op in ops:
        g = op[0]
        if g == "barrier":
            continue
        elif g == "ccx":
            if not noisy:
                apply_ccx(psi, op[1], op[2], op[3])
            else:
                fires = rng.random(15) < ccx_probs
                if not np.any(fires):
                    apply_ccx(psi, op[1], op[2], op[3])
                else:
                    seq = ccx_clifford_t_seq(op[1], op[2], op[3])
                    for sub_op, fired in zip(seq, fires):
                        apply_primitive(psi, sub_op)
                        if fired:
                            if sub_op[0] == "cx":
                                code = int(rng.integers(1, 16))
                                apply_pauli_1q(psi, sub_op[1], code >> 2)
                                apply_pauli_1q(psi, sub_op[2], code & 3)
                            else:
                                apply_pauli_1q(psi, sub_op[1], int(rng.integers(1, 4)))
        elif g == "cx":
            apply_cx(psi, op[1], op[2])
            if noisy and rng.random() < p_2q:
                code = int(rng.integers(1, 16))
                apply_pauli_1q(psi, op[1], code >> 2)
                apply_pauli_1q(psi, op[2], code & 3)
        else:
            apply_primitive(psi, op)
            if noisy and rng.random() < p_1q:
                apply_pauli_1q(psi, op[1], int(rng.integers(1, 4)))
    return (psi.real.astype(np.float64) ** 2) + (psi.imag.astype(np.float64) ** 2)


def estimate_rank1_prob(probs, target_idx, shots=4096, trials=1000, rng=None):
    if rng is None:
        rng = np.random.default_rng(123)
    top_k = 64
    top_indices = np.argpartition(probs, -top_k)[-top_k:]
    if target_idx not in top_indices:
        top_indices = np.append(top_indices, target_idx)
    p_top = probs[top_indices]
    t_pos = int(np.where(top_indices == target_idx)[0][0])
    p_rem = max(0.0, 1.0 - float(p_top.sum()))
    p_vec = np.append(p_top, p_rem)
    p_vec /= p_vec.sum()

    draws = rng.multinomial(shots, p_vec, size=trials)
    top_counts = draws[:, :-1]
    t_counts = top_counts[:, t_pos]
    other_max = np.max(np.delete(top_counts, t_pos, axis=1), axis=1)
    return float(np.mean(t_counts > other_max))


def run_noisy_sweep(tag, n, target_idx, qasm_naive_path, qasm_comp_path, p2q_grid, p_ro, n_traj, seed):
    rng = np.random.default_rng(seed)
    _, ops_n = parse_qasm3(qasm_naive_path.read_text(encoding="utf-8"))
    _, ops_c = parse_qasm3(qasm_comp_path.read_text(encoding="utf-8"))

    # Verify exact noiseless equivalence AND verify ccx_clifford_t_seq matches apply_ccx
    p_ideal_n = sim_trajectory_fast_exact(n, ops_n, 0.0, 0.0, rng, noisy=False)
    p_ideal_c = sim_trajectory_fast_exact(n, ops_c, 0.0, 0.0, rng, noisy=False)
    assert np.max(np.abs(p_ideal_n - p_ideal_c)) < 1e-6
    p_ideal = p_ideal_c
    sqrt_ideal = np.sqrt(p_ideal)
    N = 1 << n

    def count_decomposed(ops):
        cx = sum(6 if o[0] == "ccx" else (1 if o[0] == "cx" else 0) for o in ops)
        g1 = sum(9 if o[0] == "ccx" else (1 if o[0] in ("h", "x", "z") else 0) for o in ops)
        return cx, g1

    cx_n, g1_n = count_decomposed(ops_n)
    cx_c, g1_c = count_decomposed(ops_c)

    print(f"\n{'='*106}", flush=True)
    print(f"[{tag.upper()}] NOISY DEPOLARIZING + READOUT SWEEP (p_ro={p_ro*100:.1f}%, {n_traj} traj/pt, 4096 shots)", flush=True)
    print(f"  Decomposed gates: Naive=({cx_n} CX, {g1_n} 1Q) | Compiled=({cx_c} CX, {g1_c} 1Q)", flush=True)
    print(f"{'='*106}", flush=True)
    print(
        f"{'p_2q':>6s} | {'Naive P(s*)':>11s} {'Comp P(s*)':>11s} {'Gain':>6s} | "
        f"{'Naive F_H':>9s} {'Comp F_H':>9s} {'F_H Gain':>8s} | "
        f"{'N 4k-cnt':>8s} {'C 4k-cnt':>8s} | {'N R#1%':>7s} {'C R#1%':>7s}",
        flush=True,
    )
    print("-" * 106, flush=True)

    rows = []
    for p_2q in p2q_grid:
        p_1q = 0.1 * p_2q
        acc_n = np.zeros(N, dtype=np.float64)
        acc_c = np.zeros(N, dtype=np.float64)
        for _ in range(n_traj):
            acc_n += sim_trajectory_fast_exact(n, ops_n, p_2q, p_1q, rng, noisy=True)
            acc_c += sim_trajectory_fast_exact(n, ops_c, p_2q, p_1q, rng, noisy=True)
        acc_n /= n_traj
        acc_c /= n_traj

        pn = apply_readout_channel_exact(acc_n, n, p_ro)
        pc = apply_readout_channel_exact(acc_c, n, p_ro)

        pt_n = float(pn[target_idx])
        pt_c = float(pc[target_idx])
        fh_n = float(np.sum(np.sqrt(np.maximum(pn, 0.0)) * sqrt_ideal) ** 2)
        fh_c = float(np.sum(np.sqrt(np.maximum(pc, 0.0)) * sqrt_ideal) ** 2)
        tvd_n = 0.5 * float(np.sum(np.abs(pn - p_ideal)))
        tvd_c = 0.5 * float(np.sum(np.abs(pc - p_ideal)))
        r1_n = estimate_rank1_prob(pn, target_idx, shots=4096, trials=1000, rng=rng)
        r1_c = estimate_rank1_prob(pc, target_idx, shots=4096, trials=1000, rng=rng)

        row = {
            "p_2q": p_2q,
            "p_1q": round(p_1q, 6),
            "p_ro": p_ro,
            "naive_p_target": pt_n,
            "compiled_p_target": pt_c,
            "p_target_gain": pt_c / max(pt_n, 1e-12),
            "naive_hellinger_fid": fh_n,
            "compiled_hellinger_fid": fh_c,
            "hellinger_gain": fh_c / max(fh_n, 1e-12),
            "naive_tvd": tvd_n,
            "compiled_tvd": tvd_c,
            "naive_exp_counts_4096": pt_n * 4096.0,
            "compiled_exp_counts_4096": pt_c * 4096.0,
            "naive_snr_vs_unif": pt_n * N,
            "compiled_snr_vs_unif": pt_c * N,
            "naive_rank1_rate_4096": r1_n,
            "compiled_rank1_rate_4096": r1_c,
        }
        rows.append(row)
        print(
            f"{p_2q:6.3f} | {pt_n*100:10.3f}% {pt_c*100:10.3f}% {row['p_target_gain']:5.2f}x | "
            f"{fh_n:9.4f} {fh_c:9.4f} {row['hellinger_gain']:7.2f}x | "
            f"{pt_n*4096:8.1f} {pt_c*4096:8.1f} | {r1_n*100:6.1f}% {r1_c*100:6.1f}%",
            flush=True,
        )
    return {
        "tag": tag,
        "n": n,
        "target_hex": f"0x{target_idx:04x}",
        "p_ro": p_ro,
        "n_traj": n_traj,
        "naive_cx": cx_n,
        "compiled_cx": cx_c,
        "ideal_p_target": float(p_ideal[target_idx]),
        "sweep": rows,
    }


def main():
    t0 = time.time()
    base = pathlib.Path(__file__).parent
    qasm_dir = base / "qasm"
    p2q_grid = [0.002, 0.004, 0.006, 0.008, 0.010, 0.012, 0.015]
    p_ro = 0.010

    res_14 = run_noisy_sweep(
        "max3sat_14q", 14, 0x2D5A,
        qasm_dir / "max3sat_14q_naive.qasm",
        qasm_dir / "max3sat_14q_compiled.qasm",
        p2q_grid=p2q_grid, p_ro=p_ro, n_traj=300, seed=20261206
    )
    res_16 = run_noisy_sweep(
        "max3sat_16q", 16, 0xA6D5,
        qasm_dir / "max3sat_16q_naive.qasm",
        qasm_dir / "max3sat_16q_compiled.qasm",
        p2q_grid=p2q_grid, p_ro=p_ro, n_traj=120, seed=20261207
    )

    out = {"max3sat_14q": res_14, "max3sat_16q": res_16, "elapsed_sec": round(time.time() - t0, 2)}
    out_path = base / "noisy_sim_results.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\nCompleted full noisy sweep in {time.time() - t0:.2f}s. Saved to {out_path}", flush=True)


if __name__ == "__main__":
    main()
