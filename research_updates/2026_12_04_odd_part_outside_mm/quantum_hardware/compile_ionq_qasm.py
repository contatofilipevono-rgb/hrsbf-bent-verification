import numpy as np
import pathlib, re
from optimize_F5_margolus import build_F5_ultra, sim_complex
from verify_ibm_circuits import build_c8

# Add rz support to complex verifier!
def sim_complex_full(n, ops):
    psi = np.zeros(1 << n, dtype=np.complex128)
    psi[0] = 1.0 + 0.0j
    idx = np.arange(1 << n, dtype=np.int32)
    inv_sqrt2 = 1.0 / np.sqrt(2.0)
    for op in ops:
        g = op[0]
        if g == 'h':
            q = op[1]
            psi = psi.reshape(-1, 2, 1 << q)
            a, b = psi[:, 0, :].copy(), psi[:, 1, :].copy()
            psi[:, 0, :] = (a + b) * inv_sqrt2
            psi[:, 1, :] = (a - b) * inv_sqrt2
            psi = psi.ravel()
        elif g == 'ry':
            theta, q = op[1], op[2]
            c, s = np.cos(theta / 2.0), np.sin(theta / 2.0)
            psi = psi.reshape(-1, 2, 1 << q)
            a, b = psi[:, 0, :].copy(), psi[:, 1, :].copy()
            psi[:, 0, :] = c * a - s * b
            psi[:, 1, :] = s * a + c * b
            psi = psi.ravel()
        elif g == 'rz':
            theta, q = op[1], op[2]
            psi = psi.copy()
            m1 = ((idx >> q) & 1) == 1
            psi[~m1] *= np.exp(-0.5j * theta)
            psi[m1]  *= np.exp( 0.5j * theta)
        elif g == 'x':
            psi = psi[idx ^ (1 << op[1])]
        elif g == 'z':
            psi = psi.copy(); psi[((idx >> op[1]) & 1) == 1] *= -1.0
        elif g == 'cx':
            c, t = op[1], op[2]
            mask = ((idx >> c) & 1) == 1
            out = psi.copy(); out[mask] = psi[idx[mask] ^ (1 << t)]; psi = out
        else:
            raise ValueError(f'Unsupported IonQ gate: {op}')
    return psi

def decompose_to_ionq(ops):
    """Decompose all CZ and CCZ strictly into {h, x, z, ry, rz, cx} (0 unsupported gates!)."""
    out = []
    p4 = np.pi / 4.0
    for op in ops:
        g = op[0]
        if g in ('h', 'x', 'z', 'ry', 'rz', 'cx'):
            out.append(op)
        elif g == 'cz':
            a, b = op[1], op[2]
            out.extend([('h', b), ('cx', a, b), ('h', b)])
        elif g == 'ccz':
            a, b, c = op[1], op[2], op[3]
            # Exact diagonal CCZ: 6 CX + 7 RZ (virtual-Z on IonQ!), 0 H gates!
            # Check phase: diag(1,1,1,1,1,1,1,-1) up to global phase exp(-i*pi/8)!
            out.extend([
                ('cx', b, c),
                ('rz', -p4, c),
                ('cx', a, c),
                ('rz',  p4, c),
                ('cx', b, c),
                ('rz', -p4, c),
                ('cx', a, c),
                ('rz',  p4, b),
                ('rz',  p4, c),
                ('cx', a, b),
                ('rz',  p4, a),
                ('rz', -p4, b),
                ('cx', a, b),
            ])
        else:
            raise ValueError(f'Unexpected gate {op}')
    # Simple peephole pass: cancel consecutive identical self-inverse gates on same qubit(s)
    # and merge consecutive ry/rz on same qubit!
    changed = True
    cur = out
    while changed:
        changed = False
        nxt = []
        i = 0
        while i < len(cur):
            if i + 1 < len(cur):
                a, b = cur[i], cur[i+1]
                if a == b and a[0] in ('h', 'x', 'z', 'cx'):
                    i += 2; changed = True; continue
                if a[0] == b[0] and a[0] in ('ry', 'rz') and a[2] == b[2]:
                    ang = a[1] + b[1]
                    if abs(ang) < 1e-12:
                        i += 2; changed = True; continue
                    nxt.append((a[0], ang, a[2]))
                    i += 2; changed = True; continue
            nxt.append(cur[i])
            i += 1
        cur = nxt
    return cur

def fmt_angle(ang):
    # Exact symbolic multiples of pi/4 for clean OpenQASM!
    k = round(ang / (np.pi / 4.0))
    assert abs(ang - k * np.pi / 4.0) < 1e-9, ang
    k = ((k + 4) % 8) - 4 # normalize to [-4, 3]
    if k == 0: return None
    table = {
        -4: '-pi', -3: '-3*pi/4', -2: '-pi/2', -1: '-pi/4',
         1: 'pi/4', 2: 'pi/2', 3: '3*pi/4', 4: 'pi'
    }
    return table[k]

def to_ionq_qasm2(n, ops):
    Q = chr(34)
    lines = ['OPENQASM 2.0;', f'include {Q}qelib1.inc{Q};', f'qreg q[{n}];', f'creg c[{n}];']
    for op in ops:
        g = op[0]
        if g in ('h', 'x', 'z'):
            lines.append(f'{g} q[{op[1]}];')
        elif g in ('ry', 'rz'):
            s = fmt_angle(op[1])
            if s is not None:
                lines.append(f'{g}({s}) q[{op[2]}];')
        elif g == 'cx':
            lines.append(f'cx q[{op[1]}], q[{op[2]}];')
        else:
            raise ValueError(op)
    lines.append('measure q -> c;')
    return '\n'.join(lines) + '\n'

# First verify CCZ decomposition on all 8 basis states!
ccz_dec = decompose_to_ionq([('ccz', 0, 1, 2)])
phases = []
for x in range(8):
    init = [('x', q) for q in range(3) if (x >> q) & 1]
    psi = sim_complex_full(3, init + ccz_dec)
    phases.append(psi[x])
rel = [phases[x] / phases[0] for x in range(8)]
for x in range(8):
    exp = -1.0 if x == 7 else 1.0
    assert abs(rel[x] - exp) < 1e-12, (x, rel[x])
print('Pure-{cx,rz} diagonal CCZ verified on all 8 basis states!')

# 1. Compile & verify 10-qubit F5 (s=0x2b5 = 1010110101)
ops10_ionq = decompose_to_ionq(build_F5_ultra(0x2b5))
psi10 = sim_complex_full(10, ops10_ionq)
p10 = np.abs(psi10)**2
assert int(np.argmax(p10)) == 0x2b5 and abs(p10[0x2b5] - 1.0) < 1e-12
cx10 = sum(1 for o in ops10_ionq if o[0] == 'cx')
print(f'[IonQ 10q F5] prob={p10[0x2b5]:.12f} | total_gates={len(ops10_ionq)} (<2000!) | cx={cx10}')

# 2. Compile & verify 16-qubit c8 (s=0xb5ca = 1011010111001010)
ops16_ionq = decompose_to_ionq(build_c8(0xb5ca))
psi16 = sim_complex_full(16, ops16_ionq)
p16 = np.abs(psi16)**2
assert int(np.argmax(p16)) == 0xb5ca and abs(p16[0xb5ca] - 1.0) < 1e-12
cx16 = sum(1 for o in ops16_ionq if o[0] == 'cx')
print(f'[IonQ 16q c8] prob={p16[0xb5ca]:.12f} | total_gates={len(ops16_ionq)} (<2000!) | cx={cx16}')

# Write to BOTH browser_sandbox/references/ and browser_sandbox/uploads/ AND repo qasm/!
q10 = to_ionq_qasm2(10, ops10_ionq)
q16 = to_ionq_qasm2(16, ops16_ionq)
for d in [
    pathlib.Path(r'C:\Users\Valer\.gemini\antigravity\brain\9e545712-73e8-45ef-9e6c-78a499e8c489\browser_sandbox\references'),
    pathlib.Path(r'C:\Users\Valer\.gemini\antigravity\brain\9e545712-73e8-45ef-9e6c-78a499e8c489\browser_sandbox\uploads'),
    pathlib.Path(r'C:\Users\Valer\.gemini\antigravity\scratch\hrsbf-bent-verification\research_updates\2026_12_04_odd_part_outside_mm\quantum_hardware\qasm'),
]:
    d.mkdir(parents=True, exist_ok=True)
    (d / 'f5_bb_2b5_ionq.qasm').write_text(q10, encoding='utf-8')
    (d / 'rotteler_16q_c8_ionq.qasm').write_text(q16, encoding='utf-8')

# Confirm ONLY allowed gates appear!
allowed = {'OPENQASM', 'include', 'qreg', 'creg', 'h', 'x', 'z', 'ry', 'rz', 'cx', 'measure'}
for name, txt in [('f5_bb_2b5_ionq.qasm', q10), ('rotteler_16q_c8_ionq.qasm', q16)]:
    tokens = {re.split(r'[\s(]', l.strip())[0] for l in txt.splitlines() if l.strip()}
    assert tokens <= allowed, (name, tokens - allowed)
    print(f'Verified allowed-only IonQ gates in {name}: {sorted(tokens)}')
