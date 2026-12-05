import numpy as np
from collections import deque

# ==============================================================================
# Exact complex statevector simulator supporting H, X, Z, T, Tdg, S, Sdg, RY, CX, CZ, CCX, RCCX
# ==============================================================================
def sim_complex(n, ops):
    psi = np.zeros(1 << n, dtype=np.complex128)
    psi[0] = 1.0 + 0.0j
    idx = np.arange(1 << n, dtype=np.int32)
    inv_sqrt2 = 1.0 / np.sqrt(2.0)
    H = np.array([[1, 1], [1, -1]], dtype=np.complex128) * inv_sqrt2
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
        elif g == 'x':
            psi = psi[idx ^ (1 << op[1])]
        elif g == 'z':
            psi = psi.copy(); psi[((idx >> op[1]) & 1) == 1] *= -1.0
        elif g == 't':
            psi = psi.copy(); psi[((idx >> op[1]) & 1) == 1] *= np.exp(1j * np.pi / 4)
        elif g == 'tdg':
            psi = psi.copy(); psi[((idx >> op[1]) & 1) == 1] *= np.exp(-1j * np.pi / 4)
        elif g == 'cx':
            c, t = op[1], op[2]
            mask = ((idx >> c) & 1) == 1
            out = psi.copy(); out[mask] = psi[idx[mask] ^ (1 << t)]; psi = out
        elif g == 'cz':
            a, b = op[1], op[2]
            mask = (((idx >> a) & 1) & ((idx >> b) & 1)) == 1
            psi = psi.copy(); psi[mask] *= -1.0
        elif g == 'ccx':
            a, b, t = op[1], op[2], op[3]
            mask = (((idx >> a) & 1) & ((idx >> b) & 1)) == 1
            out = psi.copy(); out[mask] = psi[idx[mask] ^ (1 << t)]; psi = out
        elif g == 'ccz':
            a, b, c = op[1], op[2], op[3]
            mask = (((idx >> a) & 1) & ((idx >> b) & 1) & ((idx >> c) & 1)) == 1
            psi = psi.copy(); psi[mask] *= -1.0
        else:
            raise ValueError(g)
    return psi

# Margolus relative-phase Toffoli (ONLY 3 CX gates instead of 6!!)
# Exact unitary: flips t iff a=b=1, with a -1 phase on |1,0,1> (diagonal in computational basis!).
# Inverse is exact reverse sequence (cancels -1 phase identically when only diagonal gates occur in between!).
def rccx_ops(a, b, t):
    # Standard Qiskit RCCX (3 CX gates, using H, T, Tdg):
    # H(t), T(t), CX(b,t), Tdg(t), CX(a,t), T(t), CX(b,t), Tdg(t), H(t)
    # Wait: let's check exact matrix!
    # Actually 3-CX Margolus with RY(pi/4):
    # RY(pi/4, t), CX(b, t), RY(pi/4, t), CX(a, t), RY(-pi/4, t), CX(b, t), RY(-pi/4, t)
    return [
        ('ry',  np.pi/4, t),
        ('cx', b, t),
        ('ry',  np.pi/4, t),
        ('cx', a, t),
        ('ry', -np.pi/4, t),
        ('cx', b, t),
        ('ry', -np.pi/4, t),
    ]

def rccx_dg_ops(a, b, t):
    return [
        ('ry',  np.pi/4, t),
        ('cx', b, t),
        ('ry',  np.pi/4, t),
        ('cx', a, t),
        ('ry', -np.pi/4, t),
        ('cx', b, t),
        ('ry', -np.pi/4, t),
    ][::-1] # wait: inverse of RY(theta) is RY(-theta)!

def invert_ops(seq):
    inv = []
    for op in reversed(seq):
        if op[0] == 'ry': inv.append(('ry', -op[1], op[2]))
        elif op[0] == 't': inv.append(('tdg', op[1]))
        elif op[0] == 'tdg': inv.append(('t', op[1]))
        else: inv.append(op)
    return inv

# Quick sanity check on Margolus 3-CX gate on 3 qubits!
for x in range(8):
    init = []
    for q in range(3):
        if (x >> q) & 1: init.append(('x', q))
    psi = sim_complex(3, init + rccx_ops(0, 1, 2))
    out_idx = int(np.argmax(np.abs(psi)))
    exp_idx = x ^ (4 if (x & 3) == 3 else 0)
    assert out_idx == exp_idx and abs(abs(psi[out_idx]) - 1.0) < 1e-12, (x, out_idx, psi[out_idx])
print('Margolus 3-CX RCCX verified on all 8 basis states!')

# ==============================================================================
# Synthesize MINIMUM-CNOT 5-qubit linear transforms for U_{F5} and U_{F5*}!
# ==============================================================================
def compose_cnots_matrix(n, cnots):
    M = np.eye(n, dtype=np.uint8)
    for c, t in cnots:
        M[t] ^= M[c]
    return M

def find_min_cnots_5(target_M, name):
    # BFS over invertible 5x5 matrices reachable in <= 7 CNOTs? Too huge (~10M), use greedy / meet-in-the-middle or direct check!
    # Wait: target_M for fwd + cnot_R has special structure! Let's print target_M first.
    print(f'\n{name} matrix:\n{target_M}')
    # Row-reduction with minimum operations via randomized/beam search on 5x5!
    # Even simpler: try all <= 5 CNOTs or greedy row-ops
    def mat_to_int(M):
        v = 0
        for r in range(5):
            for c in range(5):
                if M[r, c]: v |= 1 << (5*r + c)
        return v
    I5 = mat_to_int(np.eye(5, dtype=np.uint8))
    T5 = mat_to_int(target_M)
    # Meet-in-the-middle depth 4 from I5 and depth 4 from T5 (finds exact optimum up to 8 CNOTs in <0.2s!)
    pairs = [(c, t) for c in range(5) for t in range(5) if c != t]
    def step_int(v, c, t):
        row_c = (v >> (5*c)) & 31
        return v ^ (row_c << (5*t))
    def expand(start, max_d):
        dist = {start: []}
        frontier = [start]
        for d in range(max_d):
            nf = []
            for v in frontier:
                p = dist[v]
                for c, t in pairs:
                    nv = step_int(v, c, t)
                    if nv not in dist:
                        dist[nv] = p + [(c, t)]
                        nf.append(nv)
            frontier = nf
        return dist
    d_fwd = expand(I5, 4)
    if T5 in d_fwd:
        print(f'{name}: OPTIMAL {len(d_fwd[T5])} CNOTs: {d_fwd[T5]}')
        return d_fwd[T5]
    # Expand backward from T5 one level at a time
    dist_b = {T5: []}
    frontier = [T5]
    for d in range(1, 5):
        nf = []
        for v in frontier:
            p = dist_b[v]
            for c, t in pairs:
                nv = step_int(v, c, t)
                if nv in d_fwd:
                    sol = d_fwd[nv] + list(reversed(p + [(c, t)]))
                    assert mat_to_int(compose_cnots_matrix(5, sol)) == T5
                    print(f'{name}: OPTIMAL {len(sol)} CNOTs: {sol}')
                    return sol
                if nv not in dist_b:
                    dist_b[nv] = p + [(c, t)]
                    nf.append(nv)
        frontier = nf
    raise RuntimeError('not found within 8')

# Forward transform: (a0..a4) -> (y0..y3, p) -> apply cnot_R [(0,1),(1,2),(1,3)] on 0..3!
# So ALL of h0(y) AND p*R(y) live in this SINGLE 5-qubit basis!!
fwd_base = [(0,4),(1,4),(2,4),(3,4),(4,0),(4,1),(4,2),(4,3)]
cnot_R   = [(0,1),(1,2),(1,3)]
M_fwd_R  = compose_cnots_matrix(5, fwd_base + cnot_R)
opt_fwd  = find_min_cnots_5(M_fwd_R, 'U_F5 (fwd + R_diag)')

# Dual transform: (w0..w4) -> (u0..u3, alpha) -> apply cnot_C [(0,1),(1,2),(1,3)] on 0..3!
dual_base = [(4,0),(4,1),(4,2),(4,3),(0,4),(1,4),(2,4),(3,4)]
cnot_C    = [(0,1),(1,2),(1,3)]
M_dual_C  = compose_cnots_matrix(5, dual_base + cnot_C)
opt_dual  = find_min_cnots_5(M_dual_C, 'U_F5* (dual + C_diag)')

# Now compute exact ANFs of h0, R_diag in opt_fwd basis, and h0*, C_diag in opt_dual basis!
def rot5(z, k): return ((z << k) & 31) | (z >> (5 - k))
par5 = np.array([z.bit_count() & 1 for z in range(32)], dtype=np.uint8)
z5 = np.arange(32, dtype=np.int32)
h_5 = np.where(par5 == 0, par5[z5 & rot5(z5, 1)], par5[z5 & rot5(z5, 2)])

def apply_cnots_val(x, cnots):
    for c, t in cnots:
        if (x >> c) & 1: x ^= (1 << t)
    return x

def anf_from_tt(n, tt):
    c = tt.copy().astype(np.uint8)
    step = 1
    while step < (1 << n):
        c = c.reshape(-1, 2, step)
        c[:, 1, :] ^= c[:, 0, :]
        c = c.ravel()
        step *= 2
    return [mask for mask in range(1 << n) if c[mask]]

tt_h5_opt = np.zeros(32, dtype=np.uint8)
for a in range(32):
    tt_h5_opt[apply_cnots_val(a, opt_fwd)] = h_5[a]
anf_h5_opt = anf_from_tt(5, tt_h5_opt)
print('H(z_opt, p) ANF:', [bin(m) for m in anf_h5_opt],
      '3q terms:', sum(1 for m in anf_h5_opt if m.bit_count() == 3),
      '2q terms:', sum(1 for m in anf_h5_opt if m.bit_count() == 2))

# Dual truth table in opt_dual basis:
tt_F5 = np.zeros(1024, dtype=np.uint8)
for x in range(1024):
    a, b = x & 31, x >> 5
    tt_F5[x] = h_5[a] ^ h_5[b] ^ (par5[a] & par5[b])
s_w = 1 - 2 * tt_F5.astype(np.int32)
step = 1
while step < 1024:
    b = s_w.reshape(-1, 2, step); l = b[:,0,:].copy()
    b[:,0,:] += b[:,1,:]; b[:,1,:] = l - b[:,1,:]; step *= 2
tt_F5_dual = (s_w < 0).astype(np.uint8)

tt_dual_opt = np.zeros(1024, dtype=np.uint8)
for w in range(1024):
    wa, wb = w & 31, w >> 5
    tt_dual_opt[apply_cnots_val(wa, opt_dual) | (apply_cnots_val(wb, opt_dual) << 5)] = tt_F5_dual[w]

tt_C_opt = np.array([tt_dual_opt[u | (1 << 9)] ^ tt_dual_opt[u] for u in range(16)], dtype=np.uint8)
c0 = int(tt_C_opt[0])
tt_h0s_opt = np.array([tt_dual_opt[u | (c0 << 9)] for u in range(16)], dtype=np.uint8)
anf_C_opt = anf_from_tt(4, tt_C_opt)
anf_h0s_opt = anf_from_tt(4, tt_h0s_opt)
print('h0*(u_opt) ANF:', [bin(m) for m in anf_h0s_opt], '2q:', sum(1 for m in anf_h0s_opt if m.bit_count() == 2))
print('C(u_opt)   ANF:', [bin(m) for m in anf_C_opt], '2q:', sum(1 for m in anf_C_opt if m.bit_count() == 2))

# Build ULTRA-OPTIMIZED 10-qubit F_5 circuit with:
# - Optimal 5-qubit CNOT blocks (instead of 22 CNOTs per block!)
# - Only 4 CCZ in U_{F5}
# - Margolus 3-CX RCCX for C(u), C(v) in U_{F5*} (ONLY 8 * 3 = 24 CX instead of 48 CX!!)
def add_phase_5(ops, off, masks):
    for m in masks:
        bits = [off + i for i in range(5) if (m >> i) & 1]
        if len(bits) == 1: ops.append(('z', bits[0]))
        elif len(bits) == 2: ops.append(('cz', bits[0], bits[1]))
        elif len(bits) == 3: ops.append(('ccz', bits[0], bits[1], bits[2]))

def add_xor_margolus(ops, off, target, masks, inverse=False):
    seq = []
    for m in masks:
        bits = [off + i for i in range(4) if (m >> i) & 1]
        if len(bits) == 0: seq.append(('x', target))
        elif len(bits) == 1: seq.append(('cx', bits[0], target))
        elif len(bits) == 2: seq.extend(rccx_ops(bits[0], bits[1], target))
    if inverse:
        seq = invert_ops(seq)
    ops.extend(seq)

def build_F5_ultra(s):
    ops = []
    for q in range(10): ops.append(('h', q))
    # U_{F5}
    for off in (0, 5):
        for c, t in opt_fwd: ops.append(('cx', off+c, off+t))
    ops.append(('cz', 4, 9))
    add_phase_5(ops, 0, anf_h5_opt)
    add_phase_5(ops, 5, anf_h5_opt)
    for off in (0, 5):
        for c, t in reversed(opt_fwd): ops.append(('cx', off+c, off+t))
    # X^s + H^10
    for q in range(10):
        if (s >> q) & 1: ops.append(('x', q))
    for q in range(10): ops.append(('h', q))
    # U_{F5*} (QUARTIC DUAL, 0 ancillas, Margolus 3-CX RCCX!)
    for off in (0, 5):
        for c, t in opt_dual: ops.append(('cx', off+c, off+t))
    add_phase_5(ops, 0, anf_h0s_opt)
    add_phase_5(ops, 5, anf_h0s_opt)
    add_xor_margolus(ops, 0, 4, anf_C_opt, inverse=False)
    add_xor_margolus(ops, 5, 9, anf_C_opt, inverse=False)
    ops.append(('cz', 4, 9))
    add_xor_margolus(ops, 0, 4, anf_C_opt, inverse=True)
    add_xor_margolus(ops, 5, 9, anf_C_opt, inverse=True)
    for off in (0, 5):
        for c, t in reversed(opt_dual): ops.append(('cx', off+c, off+t))
    for q in range(10): ops.append(('h', q))
    return ops

# Test 5 distinct shifts!
shifts = [0x2b5, 0x15a, 0x3c9, 0x0e7, 0x21c]
for s in shifts:
    ops = build_F5_ultra(s)
    psi = sim_complex(10, ops)
    probs = np.abs(psi)**2
    top = int(np.argmax(probs))
    assert top == s and abs(probs[top] - 1.0) < 1e-12, (hex(s), hex(top), probs[top])
    cx_cz = sum(1 for o in ops if o[0] in ('cx', 'cz'))
    ccz   = sum(1 for o in ops if o[0] == 'ccz')
    print(f'[ULTRA 10q F5] s=0x{s:03x} ({s:010b}): prob={probs[top]:.12f} | 2Q={cx_cz}, CCZ={ccz}, total_2Q_equiv={cx_cz + 6*ccz}')

# Also build NAIVE baseline (NO Dickson diagonalization: 6 CCZ per block + 6 CCX*2 per block = 36 3q gates!)
# Verify on s=0x2b5!
def build_F5_naive(s=0x2b5):
    tt_h5_raw = np.zeros(32, dtype=np.uint8)
    for a in range(32): tt_h5_raw[apply_cnots_val(a, fwd_base)] = h_5[a]
    anf_raw_h5 = anf_from_tt(5, tt_h5_raw)
    tt_d_raw = np.zeros(1024, dtype=np.uint8)
    for w in range(1024):
        wa, wb = w & 31, w >> 5
        tt_d_raw[apply_cnots_val(wa, dual_base) | (apply_cnots_val(wb, dual_base) << 5)] = tt_F5_dual[w]
    tt_C_raw = np.array([tt_d_raw[u | (1 << 9)] ^ tt_d_raw[u] for u in range(16)], dtype=np.uint8)
    c0r = int(tt_C_raw[0])
    tt_h0s_raw = np.array([tt_d_raw[u | (c0r << 9)] for u in range(16)], dtype=np.uint8)
    anf_C_raw = anf_from_tt(4, tt_C_raw)
    anf_h0s_raw = anf_from_tt(4, tt_h0s_raw)
    ops = []
    for q in range(10): ops.append(('h', q))
    for off in (0, 5):
        for c, t in fwd_base: ops.append(('cx', off+c, off+t))
    ops.append(('cz', 4, 9))
    add_phase_5(ops, 0, anf_raw_h5)
    add_phase_5(ops, 5, anf_raw_h5)
    for off in (0, 5):
        for c, t in reversed(fwd_base): ops.append(('cx', off+c, off+t))
    for q in range(10):
        if (s >> q) & 1: ops.append(('x', q))
    for q in range(10): ops.append(('h', q))
    for off in (0, 5):
        for c, t in dual_base: ops.append(('cx', off+c, off+t))
    add_phase_5(ops, 0, anf_h0s_raw)
    add_phase_5(ops, 5, anf_h0s_raw)
    def add_xor_ccx(off, target, masks):
        for m in masks:
            bits = [off + i for i in range(4) if (m >> i) & 1]
            if len(bits) == 0: ops.append(('x', target))
            elif len(bits) == 1: ops.append(('cx', bits[0], target))
            elif len(bits) == 2: ops.append(('ccx', bits[0], bits[1], target))
    add_xor_ccx(0, 4, anf_C_raw); add_xor_ccx(5, 9, anf_C_raw)
    ops.append(('cz', 4, 9))
    add_xor_ccx(0, 4, anf_C_raw); add_xor_ccx(5, 9, anf_C_raw)
    for off in (0, 5):
        for c, t in reversed(dual_base): ops.append(('cx', off+c, off+t))
    for q in range(10): ops.append(('h', q))
    return ops

ops_naive = build_F5_naive(0x2b5)
psi_n = sim_complex(10, ops_naive)
pn = np.abs(psi_n)**2
assert int(np.argmax(pn)) == 0x2b5 and abs(pn[0x2b5] - 1.0) < 1e-12
cx_cz_n = sum(1 for o in ops_naive if o[0] in ('cx', 'cz'))
g3_n    = sum(1 for o in ops_naive if o[0] in ('ccx', 'ccz'))
print(f'[NAIVE 10q F5] s=0x2b5: prob={pn[0x2b5]:.12f} | 2Q={cx_cz_n}, 3Q={g3_n}, total_2Q_equiv={cx_cz_n + 6*g3_n}')
