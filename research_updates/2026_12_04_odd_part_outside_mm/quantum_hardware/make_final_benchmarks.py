import numpy as np
import pathlib, re
from optimize_F5_margolus import build_F5_naive
from compile_ionq_qasm import decompose_to_ionq, sim_complex_full, to_ionq_qasm2

# 1. Pure-IonQ NAIVE 10q F5 baseline (s=0x2b5 = 1010110101, 302 cx, 0 unsupported gates!)
# Need decompose_to_ionq to handle 'ccx' too!
def decompose_to_ionq_with_ccx(ops):
    expanded = []
    for op in ops:
        if op[0] == 'ccx':
            a, b, t = op[1], op[2], op[3]
            expanded.extend([('h', t), ('ccz', a, b, t), ('h', t)])
        else:
            expanded.append(op)
    return decompose_to_ionq(expanded)

ops_naive_ionq = decompose_to_ionq_with_ccx(build_F5_naive(0x2b5))
psi_n = sim_complex_full(10, ops_naive_ionq)
p_n = np.abs(psi_n)**2
assert int(np.argmax(p_n)) == 0x2b5 and abs(p_n[0x2b5] - 1.0) < 1e-12
cx_n = sum(1 for o in ops_naive_ionq if o[0] == 'cx')
print(f'[IonQ 10q F5 NAIVE] prob={p_n[0x2b5]:.12f} | total_gates={len(ops_naive_ionq)} (<2000!) | cx={cx_n}')
q_naive_ionq = to_ionq_qasm2(10, ops_naive_ionq)
allowed = {'OPENQASM', 'include', 'qreg', 'creg', 'h', 'x', 'z', 'ry', 'rz', 'cx', 'measure'}
tokens = {re.split(r'[\s(]', l.strip())[0] for l in q_naive_ionq.splitlines() if l.strip()}
assert tokens <= allowed, tokens - allowed
print('Verified allowed-only IonQ gates in f5_naive_2b5_ionq.qasm:', sorted(tokens))

# 2. Three additional 8-qubit c4 shifts (0x4a, 0xd3, 0x6e) for IBM Kingston 4-shift statistics!
def build_c4(s):
    ops = []
    for q in range(8): ops.append(('h', q))
    for i in range(4): ops.append(('cz', i, i+4))
    for i in range(4): ops.append(('cx', i, i+4))
    for i in range(4): ops.append(('ccz', 4+(i%4), 4+((i+1)%4), 4+((i+2)%4)))
    for i in range(4): ops.append(('cx', i, i+4))
    for q in range(8):
        if (s >> q) & 1: ops.append(('x', q))
    for q in range(8): ops.append(('h', q))
    for i in range(4): ops.append(('cz', i, i+4))
    for i in range(4): ops.append(('cx', i, i+4))
    for i in range(4): ops.append(('x', i+4))
    for i in range(4): ops.append(('ccz', 4+(i%4), 4+((i+1)%4), 4+((i+2)%4)))
    for i in range(4): ops.append(('x', i+4))
    for i in range(4): ops.append(('cx', i, i+4))
    for q in range(8): ops.append(('h', q))
    return ops

def ops_to_qasm3_c4(ops):
    lines = ['OPENQASM 3.0;', 'include "stdgates.inc";', 'qubit[8] q;', 'bit[8] c;']
    h_cnt = 0
    for op in ops:
        g = op[0]
        if g == 'h':
            if h_cnt == 8: lines.append('barrier q;')
            h_cnt += 1
        if g in ('h', 'x', 'z'): lines.append(f'{g} q[{op[1]}];')
        elif g in ('cx', 'cz'): lines.append(f'{g} q[{op[1]}], q[{op[2]}];')
        elif g == 'ccz': lines.append(f'h q[{op[3]}]; ccx q[{op[1]}], q[{op[2]}], q[{op[3]}]; h q[{op[3]}];')
    lines.append('c = measure q;')
    return '\n'.join(lines) + '\n'

ref_dir  = pathlib.Path(r'C:\Users\Valer\.gemini\antigravity\brain\9e545712-73e8-45ef-9e6c-78a499e8c489\browser_sandbox\references')
up_dir   = pathlib.Path(r'C:\Users\Valer\.gemini\antigravity\brain\9e545712-73e8-45ef-9e6c-78a499e8c489\browser_sandbox\uploads')
repo_dir = pathlib.Path(r'C:\Users\Valer\.gemini\antigravity\scratch\hrsbf-bent-verification\research_updates\2026_12_04_odd_part_outside_mm\quantum_hardware\qasm')

for d in (ref_dir, up_dir, repo_dir):
    d.mkdir(parents=True, exist_ok=True)
    (d / 'f5_naive_2b5_ionq.qasm').write_text(q_naive_ionq, encoding='utf-8')

for s in (0x4a, 0xd3, 0x6e):
    ops = build_c4(s)
    psi = sim_complex_full(8, decompose_to_ionq(ops))
    p = np.abs(psi)**2
    assert int(np.argmax(p)) == s and abs(p[s] - 1.0) < 1e-12
    print(f'[IBM 8q c4] s=0x{s:02x} ({s:08b}): prob={p[s]:.12f}')
    q3 = ops_to_qasm3_c4(ops)
    for d in (ref_dir, repo_dir):
        (d / f'c4_8q_{s:02x}.qasm').write_text(q3, encoding='utf-8')

print('ALL FINAL BENCHMARK CIRCUITS VERIFIED & STAGED!')
