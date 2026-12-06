"""
Build, Exact-Verify, and Export Hardware-Ready OPENQASM 3.0 A/B Benchmark Pairs
for Non-Bent Cubic MAX-3-SAT / 3-XOR-PUBO Phase Oracles (14-qubit & 16-qubit).

Instances (Matched Scaling Family S_d, n = 2d + 4):
  1. MAX3SAT-14 (d=5, n=14, M=24 clauses):
     - Module A: Conditional K_5 AMO clique on q[0] * Q_{K_5}(q[1..5])   (10 CCZ -> 2 CCZ + 12 CX)
     - Module B: Conditional K_5 AMO clique on q[6] * Q_{K_5}(q[7..11])  (10 CCZ -> 2 CCZ + 12 CX)
     - Bridge  : Shared-pair coupling q[12]*q[13]*(q[0]^q[6]^q[1]^q[7])  ( 4 CCZ -> 1 CCZ +  6 CX)
     - Target  : s* = 0x2d5a (10110101011010, wt=8), Ideal Peak = 8.5831% (1,406.25x uniform, 2.78x over Rank #2)
     - Naive   : 24 CCZ, 0 CX = 144 2Q-equiv
     - Compiled:  5 CCZ, 30 CX =  60 2Q-equiv (-79.2% CCZ, -58.3% 2Q-equiv, 0 ancillas)

  2. MAX3SAT-16 (d=6, n=16, M=34 clauses):
     - Module A: Conditional K_6 AMO clique on q[0] * Q_{K_6}(q[1..6])   (15 CCZ -> 3 CCZ + 16 CX)
     - Module B: Conditional K_6 AMO clique on q[7] * Q_{K_6}(q[8..13])  (15 CCZ -> 3 CCZ + 16 CX)
     - Bridge  : Shared-pair coupling q[14]*q[15]*(q[0]^q[7]^q[1]^q[8])  ( 4 CCZ -> 1 CCZ +  6 CX)
     - Target  : s* = 0xa6d5 (1010011011010101, wt=9), Ideal Peak = 5.6778% (3,721.0x uniform, 1.68x over Rank #2)
     - Naive   : 34 CCZ, 0 CX = 204 2Q-equiv
     - Compiled:  7 CCZ, 38 CX =  80 2Q-equiv (-79.4% CCZ, -60.8% 2Q-equiv, 0 ancillas)

Verification:
  (A) Exhaustive 2^n unitary matrix identity U_compiled == U_naive on ALL 2^n computational basis states.
  (B) Exact complex128 statevector simulation DIRECTLY FROM THE EXPORTED OPENQASM 3.0 FILES,
      verifying max |psi_naive - psi_compiled| < 1e-13 across all 2^n amplitudes (global phase +1.0).
  (C) Also verifies exact QAOA p=1 drop-in equivalence (R_X mixer after U_C(pi)) to < 1e-13!
"""

import re
import json
import pathlib
import numpy as np
from itertools import combinations


# ==============================================================================
# 1. Exact Complex128 Statevector Simulator + Independent OPENQASM 3.0 Parser
# ==============================================================================
def sim_ops_complex(n, ops):
    psi = np.zeros(1 << n, dtype=np.complex128)
    psi[0] = 1.0 + 0.0j
    idx = np.arange(1 << n, dtype=np.int32)
    inv_sqrt2 = 1.0 / np.sqrt(2.0)
    for op in ops:
        g = op[0]
        if g == "h":
            q = op[1]
            psi = psi.reshape(-1, 2, 1 << q)
            a, b = psi[:, 0, :].copy(), psi[:, 1, :].copy()
            psi[:, 0, :] = (a + b) * inv_sqrt2
            psi[:, 1, :] = (a - b) * inv_sqrt2
            psi = psi.ravel()
        elif g == "x":
            psi = psi[idx ^ (1 << op[1])]
        elif g == "z":
            psi = psi.copy()
            psi[((idx >> op[1]) & 1) == 1] *= -1.0
        elif g == "rx":
            theta, q = op[1], op[2]
            c, s = np.cos(theta / 2.0), -1j * np.sin(theta / 2.0)
            psi = psi.reshape(-1, 2, 1 << q)
            a, b = psi[:, 0, :].copy(), psi[:, 1, :].copy()
            psi[:, 0, :] = c * a + s * b
            psi[:, 1, :] = s * a + c * b
            psi = psi.ravel()
        elif g == "cx":
            c, t = op[1], op[2]
            mask = ((idx >> c) & 1) == 1
            out = psi.copy()
            out[mask] = psi[idx[mask] ^ (1 << t)]
            psi = out
        elif g == "cz":
            a, b = op[1], op[2]
            mask = (((idx >> a) & 1) & ((idx >> b) & 1)) == 1
            psi = psi.copy()
            psi[mask] *= -1.0
        elif g == "ccx":
            a, b, t = op[1], op[2], op[3]
            mask = (((idx >> a) & 1) & ((idx >> b) & 1)) == 1
            out = psi.copy()
            out[mask] = psi[idx[mask] ^ (1 << t)]
            psi = out
        elif g == "ccz":
            a, b, c = op[1], op[2], op[3]
            mask = (((idx >> a) & 1) & ((idx >> b) & 1) & ((idx >> c) & 1)) == 1
            psi = psi.copy()
            psi[mask] *= -1.0
        elif g == "barrier":
            pass
        else:
            raise ValueError(f"Unknown gate: {op}")
    return psi


def verify_oracle_unitary_exhaustive(n, oracle_ops, triples, lin_mask):
    """
    Exhaustively verify that oracle_ops implements the EXACT diagonal unitary
        U |x> = (-1)^{f(x)} |x>
    on ALL 2^n computational basis states |x>, with zero permutation error and
    exact phase +1 / -1 matching f(x) = (lin_mask . x) ^ sum_{(a,b,c) in triples} x_a x_b x_c!
    """
    N = 1 << n
    state = np.arange(N, dtype=np.int32)
    phase = np.ones(N, dtype=np.int8)

    for op in oracle_ops:
        g = op[0]
        if g == "x":
            state ^= 1 << op[1]
        elif g == "z":
            phase[((state >> op[1]) & 1) == 1] *= -1
        elif g == "cx":
            c, t = op[1], op[2]
            mask = ((state >> c) & 1) == 1
            state[mask] ^= 1 << t
        elif g == "cz":
            a, b = op[1], op[2]
            mask = (((state >> a) & 1) & ((state >> b) & 1)) == 1
            phase[mask] *= -1
        elif g == "ccz":
            a, b, c = op[1], op[2], op[3]
            mask = (((state >> a) & 1) & ((state >> b) & 1) & ((state >> c) & 1)) == 1
            phase[mask] *= -1
        elif g == "barrier":
            pass
        else:
            raise ValueError(f"Non-classical/non-diagonal oracle gate: {op}")

    # Must return every basis state |x> to itself (exact diagonal unitary!)
    if not np.array_equal(state, np.arange(N, dtype=np.int32)):
        raise AssertionError("Oracle is NOT diagonal (basis permutation not uncomputed)!")

    # Compute ground-truth f(x)
    x = np.arange(N, dtype=np.int32)
    f = np.zeros(N, dtype=np.int32)
    for (a, b, c) in triples:
        f ^= ((x >> a) & 1) & ((x >> b) & 1) & ((x >> c) & 1)
    for i in range(n):
        if (lin_mask >> i) & 1:
            f ^= (x >> i) & 1
    expected_phase = np.where((f & 1) == 0, 1, -1).astype(np.int8)
    if not np.array_equal(phase, expected_phase):
        bad = int(np.argmax(phase != expected_phase))
        raise AssertionError(f"Oracle phase mismatch at x={bad:0{n}b}: got {phase[bad]}, exp {expected_phase[bad]}")
    return True


def ops_to_qasm3(n, ops):
    lines = [
        "OPENQASM 3.0;",
        'include "stdgates.inc";',
        f"qubit[{n}] q;",
        f"bit[{n}] c;",
    ]
    for op in ops:
        g = op[0]
        if g == "barrier":
            lines.append("barrier q;")
        elif g in ("h", "x", "z"):
            lines.append(f"{g} q[{op[1]}];")
        elif g in ("cx", "cz"):
            lines.append(f"{g} q[{op[1]}], q[{op[2]}];")
        elif g == "ccz":
            lines.append(f"h q[{op[3]}];")
            lines.append(f"ccx q[{op[1]}], q[{op[2]}], q[{op[3]}];")
            lines.append(f"h q[{op[3]}];")
        else:
            raise ValueError(f"Unsupported QASM3 gate: {op}")
    lines.append("c = measure q;")
    return "\n".join(lines) + "\n"


def parse_qasm3(qasm_text):
    """Independent OPENQASM 3.0 parser to verify the EXACT exported QASM files."""
    n = None
    ops = []
    for raw in qasm_text.splitlines():
        line = raw.split("//")[0].strip()
        if not line or line.startswith("OPENQASM") or line.startswith("include") or line.startswith("bit["):
            continue
        if line.startswith("qubit["):
            n = int(re.match(r"qubit\[(\d+)\]\s+q;", line).group(1))
        elif line == "barrier q;":
            ops.append(("barrier",))
        elif line == "c = measure q;":
            continue
        else:
            m1 = re.match(r"^(h|x|z)\s+q\[(\d+)\];$", line)
            if m1:
                ops.append((m1.group(1), int(m1.group(2))))
                continue
            m2 = re.match(r"^(cx|cz)\s+q\[(\d+)\],\s*q\[(\d+)\];$", line)
            if m2:
                ops.append((m2.group(1), int(m2.group(2)), int(m2.group(3))))
                continue
            m3 = re.match(r"^ccx\s+q\[(\d+)\],\s*q\[(\d+)\],\s*q\[(\d+)\];$", line)
            if m3:
                ops.append(("ccx", int(m3.group(1)), int(m3.group(2)), int(m3.group(3))))
                continue
            raise ValueError(f"Unparsed QASM3 line: {line}")
    assert n is not None
    return n, ops


# ==============================================================================
# 2. Exact Zero-Ancilla Algebraic Oracle Compilers (K_5, K_6, Shared-Pair Star)
# ==============================================================================
def add_dickson_k5_oracle(ops, hub, qs):
    """
    Exact unitary for (-1)^{hub * Q_{K_5}(qs)}, where Q_{K_5} = sum_{0<=i<j<=4} x_i x_j.
    Naive:    10 CCZ (60 2Q-equiv)
    Compiled:  2 CCZ + 12 CX + 0 CZ = 24 2Q-equiv (0 ancillas, exact on all 2^6 states!)
    """
    assert len(qs) == 5
    # Dickson symplectic basis CNOTs on local indices 0..4:
    local_cnots = [(3, 1), (3, 0), (4, 3), (4, 2), (2, 1), (2, 0)]
    for c, t in local_cnots:
        ops.append(("cx", qs[c], qs[t]))
    # In transformed basis y: Q_{K_5} = y0*y1 ^ y2*y3 ^ y2 ^ y3 = y0*y1 ^ ((y2^1)*(y3^1) ^ 1)
    ops.append(("ccz", hub, qs[0], qs[1]))
    ops.append(("x", qs[2]))
    ops.append(("x", qs[3]))
    ops.append(("ccz", hub, qs[2], qs[3]))
    ops.append(("x", qs[2]))
    ops.append(("x", qs[3]))
    ops.append(("z", hub))
    for c, t in reversed(local_cnots):
        ops.append(("cx", qs[c], qs[t]))


def add_dickson_k6_oracle(ops, hub, qs):
    """
    Exact unitary for (-1)^{hub * Q_{K_6}(qs)}, where Q_{K_6} = sum_{0<=i<j<=5} x_i x_j.
    Naive:    15 CCZ (90 2Q-equiv)
    Compiled:  3 CCZ + 16 CX + 0 CZ = 34 2Q-equiv (0 ancillas, exact on all 2^7 states!)
    """
    assert len(qs) == 6
    local_cnots = [(2, 1), (2, 0), (4, 3), (4, 2), (5, 3), (5, 2), (3, 1), (3, 0)]
    for c, t in local_cnots:
        ops.append(("cx", qs[c], qs[t]))
    # In transformed basis y: Q_{K_6} = y0*y1 ^ ((y2^1)*(y3^1) ^ 1) ^ y4*y5
    ops.append(("ccz", hub, qs[0], qs[1]))
    ops.append(("x", qs[2]))
    ops.append(("x", qs[3]))
    ops.append(("ccz", hub, qs[2], qs[3]))
    ops.append(("x", qs[2]))
    ops.append(("x", qs[3]))
    ops.append(("z", hub))
    ops.append(("ccz", hub, qs[4], qs[5]))
    for c, t in reversed(local_cnots):
        ops.append(("cx", qs[c], qs[t]))


def add_shared_pair_star_oracle(ops, p1, p2, targets):
    """
    Exact unitary for (-1)^{x_{p1} * x_{p2} * (x_{t_0} ^ x_{t_1} ^ ... ^ x_{t_{k-1}})}.
    Naive:    k CCZ (6k 2Q-equiv)
    Compiled: 1 CCZ + 2*(k-1) CX = (2k + 4) 2Q-equiv (0 ancillas, exact on all states!)
    """
    acc = targets[0]
    for u in targets[1:]:
        ops.append(("cx", u, acc))
    ops.append(("ccz", p1, p2, acc))
    for u in reversed(targets[1:]):
        ops.append(("cx", u, acc))


def build_instance(d, s_target):
    """
    Build Naive and Compiled circuits for MAX3SAT-(2d+4) (d=5 -> 14q; d=6 -> 16q).
    """
    n = 2 * d + 4
    hub_a = 0
    mod_a = list(range(1, d + 1))
    hub_b = d + 1
    mod_b = list(range(d + 2, 2 * d + 2))
    bus0, bus1 = 2 * d + 2, 2 * d + 3
    bridge_targets = [hub_a, hub_b, mod_a[0], mod_b[0]]

    triples = (
        [(hub_a, i, j) for i, j in combinations(mod_a, 2)]
        + [(hub_b, i, j) for i, j in combinations(mod_b, 2)]
        + [(bus0, bus1, u) for u in bridge_targets]
    )
    # Pure cubic Walsh peak is at (1 << hub_a) | (1 << hub_b)
    w_peak = (1 << hub_a) | (1 << hub_b)
    lin_mask = s_target ^ w_peak

    # Build Naive Oracle
    naive_oracle = []
    for i in range(n):
        if (lin_mask >> i) & 1:
            naive_oracle.append(("z", i))
    for (a, b, c) in triples:
        naive_oracle.append(("ccz", a, b, c))

    # Build Compiled Oracle
    comp_oracle = []
    for i in range(n):
        if (lin_mask >> i) & 1:
            comp_oracle.append(("z", i))
    if d == 5:
        add_dickson_k5_oracle(comp_oracle, hub_a, mod_a)
        add_dickson_k5_oracle(comp_oracle, hub_b, mod_b)
    elif d == 6:
        add_dickson_k6_oracle(comp_oracle, hub_a, mod_a)
        add_dickson_k6_oracle(comp_oracle, hub_b, mod_b)
    else:
        raise ValueError(d)
    add_shared_pair_star_oracle(comp_oracle, bus0, bus1, bridge_targets)

    # Full Single-Query BV-over-Cubic MAX-3-SAT Circuits with strict black-box barriers
    def wrap_bv_circuit(oracle_ops):
        ops = [("h", q) for q in range(n)]
        ops.append(("barrier",))
        ops.extend(oracle_ops)
        ops.append(("barrier",))
        ops.extend([("h", q) for q in range(n)])
        return ops

    return {
        "n": n,
        "d": d,
        "s_target": s_target,
        "lin_mask": lin_mask,
        "triples": triples,
        "naive_oracle": naive_oracle,
        "comp_oracle": comp_oracle,
        "naive_circ": wrap_bv_circuit(naive_oracle),
        "comp_circ": wrap_bv_circuit(comp_oracle),
    }


def count_metrics(ops):
    n_cx = sum(1 for o in ops if o[0] == "cx")
    n_cz = sum(1 for o in ops if o[0] == "cz")
    n_ccz = sum(1 for o in ops if o[0] in ("ccz", "ccx"))
    n_1q = sum(1 for o in ops if o[0] in ("h", "x", "z"))
    return {
        "cx": n_cx,
        "cz": n_cz,
        "ccz": n_ccz,
        "1q": n_1q,
        "2q_raw": n_cx + n_cz,
        "2q_equiv": n_cx + n_cz + 6 * n_ccz,
    }


def main():
    out_dir = pathlib.Path(__file__).parent
    qasm_dir = out_dir / "qasm"
    qasm_dir.mkdir(parents=True, exist_ok=True)
    ref_dir = pathlib.Path(r"C:\Users\Valer\.gemini\antigravity\brain\9e545712-73e8-45ef-9e6c-78a499e8c489\browser_sandbox\references")
    ref_dir.mkdir(parents=True, exist_ok=True)

    configs = [
        ("max3sat_14q", 5, 0x2D5A),  # 10110101011010 (wt=8)
        ("max3sat_16q", 6, 0xA6D5),  # 1010011011010101 (wt=9)
    ]

    summary = {}
    print("=" * 100)
    print("EXACT UNITARY & QASM 3.0 COMPLEX STATEVECTOR VERIFICATION (MAX3SAT-14 & MAX3SAT-16)")
    print("=" * 100)

    for tag, d, s_target in configs:
        inst = build_instance(d, s_target)
        n = inst["n"]
        N = 1 << n

        # 1. Exhaustive 2^n unitary matrix verification of BOTH Naive and Compiled oracles!
        verify_oracle_unitary_exhaustive(n, inst["naive_oracle"], inst["triples"], inst["lin_mask"])
        verify_oracle_unitary_exhaustive(n, inst["comp_oracle"], inst["triples"], inst["lin_mask"])

        # 2. Export OPENQASM 3.0 files (both local and staged in browser_sandbox/references/)
        qasm_naive = ops_to_qasm3(n, inst["naive_circ"])
        qasm_comp = ops_to_qasm3(n, inst["comp_circ"])
        for folder in (qasm_dir, ref_dir):
            (folder / f"{tag}_naive.qasm").write_text(qasm_naive, encoding="utf-8")
            (folder / f"{tag}_compiled.qasm").write_text(qasm_comp, encoding="utf-8")

        # 3. Parse back the ACTUAL EXPORTED QASM 3.0 files and simulate in complex128!
        n_n, ops_n = parse_qasm3((ref_dir / f"{tag}_naive.qasm").read_text(encoding="utf-8"))
        n_c, ops_c = parse_qasm3((ref_dir / f"{tag}_compiled.qasm").read_text(encoding="utf-8"))
        assert n_n == n and n_c == n

        psi_n = sim_ops_complex(n, ops_n)
        psi_c = sim_ops_complex(n, ops_c)
        max_amp_err = float(np.max(np.abs(psi_n - psi_c)))
        assert max_amp_err < 1e-13, f"Statevector mismatch: {max_amp_err}"

        # 4. Also verify QAOA p=1 drop-in equivalence (R_X(pi/2) mixer after U_C(pi))!
        qaoa_n = [("h", q) for q in range(n)] + inst["naive_oracle"] + [("rx", np.pi / 2.0, q) for q in range(n)]
        qaoa_c = [("h", q) for q in range(n)] + inst["comp_oracle"] + [("rx", np.pi / 2.0, q) for q in range(n)]
        psi_qn = sim_ops_complex(n, qaoa_n)
        psi_qc = sim_ops_complex(n, qaoa_c)
        qaoa_err = float(np.max(np.abs(psi_qn - psi_qc)))
        assert qaoa_err < 1e-13, f"QAOA p=1 mismatch: {qaoa_err}"

        # 5. Readout distribution checks
        probs = np.abs(psi_c) ** 2
        order = np.argsort(probs)[::-1]
        top1, top2 = int(order[0]), int(order[1])
        assert top1 == s_target, f"Top bitstring 0x{top1:x} != target 0x{s_target:x}"

        m_naive = count_metrics(ops_n)
        m_comp = count_metrics(ops_c)
        ccz_cut = (1.0 - m_comp["ccz"] / m_naive["ccz"]) * 100.0
        eq2_cut = (1.0 - m_comp["2q_equiv"] / m_naive["2q_equiv"]) * 100.0

        summary[tag] = {
            "n": n,
            "clauses": len(inst["triples"]),
            "target_hex": f"0x{s_target:04x}",
            "target_bin": format(s_target, f"0{n}b"),
            "target_hw": s_target.bit_count(),
            "lin_mask_hex": f"0x{inst['lin_mask']:04x}",
            "naive_metrics": m_naive,
            "compiled_metrics": m_comp,
            "ccz_cut_pct": round(ccz_cut, 2),
            "ccz_factor": round(m_naive["ccz"] / m_comp["ccz"], 3),
            "2q_equiv_cut_pct": round(eq2_cut, 2),
            "2q_equiv_factor": round(m_naive["2q_equiv"] / m_comp["2q_equiv"], 3),
            "ideal_p_target": float(probs[top1]),
            "ideal_snr_vs_uniform": float(probs[top1] * N),
            "ideal_p_rank2": float(probs[top2]),
            "rank2_bin": format(top2, f"0{n}b"),
            "peak_to_rank2_ratio": float(probs[top1] / probs[top2]),
            "max_statevector_err": max_amp_err,
            "qaoa_p1_max_err": qaoa_err,
            "unitary_verified_states": N,
        }

        print(f"[{tag.upper()}] n={n}q | M={len(inst['triples'])} clauses | Target={format(s_target, f'0{n}b')} (0x{s_target:04x})")
        print(f"  Naive   : {m_naive['ccz']:2d} CCZ, {m_naive['cx']:2d} CX -> {m_naive['2q_equiv']:3d} 2Q-equiv")
        print(f"  Compiled: {m_comp['ccz']:2d} CCZ, {m_comp['cx']:2d} CX -> {m_comp['2q_equiv']:3d} 2Q-equiv  (CCZ: -{ccz_cut:.1f}% / {m_naive['ccz']/m_comp['ccz']:.2f}x | 2Q-eq: -{eq2_cut:.1f}% / {m_naive['2q_equiv']/m_comp['2q_equiv']:.2f}x)")
        print(f"  Ideal   : p(target)={probs[top1]*100:.4f}% ({probs[top1]*N:.1f}x unif) | Rank #2={probs[top2]*100:.4f}% ({probs[top1]/probs[top2]:.2f}x margin)")
        print(f"  Verify  : Exact U on all {N:,} basis states OK | QASM3 max_err={max_amp_err:.3e} | QAOA p=1 err={qaoa_err:.3e}")

    (out_dir / "circuit_verification_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nStaged verified OPENQASM 3.0 pairs to:\n  - {qasm_dir}\n  - {ref_dir}")


if __name__ == "__main__":
    main()
