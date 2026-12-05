import numpy as np
from optimize_F5_margolus import (
    sim_complex, build_F5_ultra, build_F5_naive
)
from build_F5_super_ultra import build_F5_super_ultra

def ops_to_qasm3(n, ops, barrier_before_mid_h=True):
    lines = ['OPENQASM 3.0;', 'include "stdgates.inc";', f'qubit[{n}] q;', f'bit[{n}] c;']
    # Track middle H layer to insert barrier strictly separating O_{f_s} from U_{f*}
    h_count = 0
    for idx_op, op in enumerate(ops):
        g = op[0]
        if g == 'h':
            if barrier_before_mid_h and h_count == n:
                lines.append('barrier q;')
            h_count += 1
        if g in ('h', 'x', 'z'): lines.append(f'{g} q[{op[1]}];')
        elif g == 'ry':
            ang = 'pi/4' if op[1] > 0 else '-pi/4'
            lines.append(f'ry({ang}) q[{op[2]}];')
        elif g in ('cx', 'cz'): lines.append(f'{g} q[{op[1]}], q[{op[2]}];')
        elif g == 'ccx': lines.append(f'ccx q[{op[1]}], q[{op[2]}], q[{op[3]}];')
        elif g == 'ccz': lines.append(f'h q[{op[3]}]; ccx q[{op[1]}], q[{op[2]}], q[{op[3]}]; h q[{op[3]}];')
    lines.append('c = measure q;')
    return '\n'.join(lines)

out_dir = r'C:\Users\Valer\.gemini\antigravity\brain\9e545712-73e8-45ef-9e6c-78a499e8c489\scratch\ibm_suite'
import os; os.makedirs(out_dir, exist_ok=True)

# 1. Five distinct shifts for 100% black-box Dickson+Margolus 10q F5 (134 2Q-equiv)
shifts = [0x2b5, 0x15a, 0x3c9, 0x0e7, 0x21c]
for s in shifts:
    ops = build_F5_ultra(s)
    probs = np.abs(sim_complex(10, ops))**2
    assert int(np.argmax(probs)) == s and abs(probs[s] - 1.0) < 1e-12
    qasm = ops_to_qasm3(10, ops, barrier_before_mid_h=True)
    open(os.path.join(out_dir, f'f5_bb_{s:03x}.qasm'), 'w').write(qasm)

# 2. Naive baseline (302 2Q-equiv, s=0x2b5, black-box barrier)
ops_n = build_F5_naive(0x2b5)
probs_n = np.abs(sim_complex(10, ops_n))**2
assert int(np.argmax(probs_n)) == 0x2b5 and abs(probs_n[0x2b5] - 1.0) < 1e-12
open(os.path.join(out_dir, 'f5_naive_2b5.qasm'), 'w').write(ops_to_qasm3(10, ops_n, barrier_before_mid_h=True))

# 3. Fused global-optimized 10q F5 (104 2Q-equiv, s=0x2b5)
ops_su = build_F5_super_ultra(0x2b5)
probs_su = np.abs(sim_complex(10, ops_su))**2
assert int(np.argmax(probs_su)) == 0x2b5 and abs(probs_su[0x2b5] - 1.0) < 1e-12
open(os.path.join(out_dir, 'f5_fused_2b5.qasm'), 'w').write(ops_to_qasm3(10, ops_su, barrier_before_mid_h=False))

print('ALL 7 RESEARCH-SUITE QASM FILES GENERATED & VERIFIED (prob=1.000000000000)!')
for f in sorted(os.listdir(out_dir)):
    sz = os.path.getsize(os.path.join(out_dir, f))
    print(f'  {f:20s}: {sz} bytes')
