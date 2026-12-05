import numpy as np
from optimize_F5_margolus import (
    sim_complex, rccx_ops, invert_ops, compose_cnots_matrix, find_min_cnots_5,
    opt_fwd, opt_dual, anf_h5_opt, anf_h0s_opt, anf_C_opt, build_F5_naive
)

# Verify M_mid = M_dual @ M_fwd^T (mod 2) across the middle H^10!
# Recall: H^{\otimes n} CX(c, t) H^{\otimes n} = CX(t, c)!!
# So for a sequence of CNOTs implementing M_fwd^{-1} = reverse(opt_fwd):
#   H^{\otimes 5} M_fwd^{-1} = (M_fwd^{-1})^{-T} H^{\otimes 5} = M_fwd^T H^{\otimes 5}!
# Let's check exact CNOT sequence for H^5 (reverse(opt_fwd)) H^5:
# Each CX(c, t) becomes CX(t, c)!
M_fwd = compose_cnots_matrix(5, opt_fwd)
M_dual = compose_cnots_matrix(5, opt_dual)
# Wait: check what matrix H^5 (reverse(opt_fwd)) H^5 implements!
rev_transp = [(t, c) for (c, t) in reversed(opt_fwd)]
M_after_H = compose_cnots_matrix(5, rev_transp)
M_mid = (M_dual @ M_after_H) % 2
print('M_mid = M_dual @ (H M_fwd^{-1} H):')
opt_mid = find_min_cnots_5(M_mid, 'M_mid (across H^5!)')

# Also check: X^s before H^10 commutes past M_fwd^{-1} as:
#   X^s M_fwd^{-1} = M_fwd^{-1} X^{M_fwd * s}!
# Wait: since we put X^s AFTER M_fwd^{-1} (between M_fwd^{-1} and H^10):
#   H^10 X^s M_fwd^{-1} = Z^s H^10 M_fwd^{-1} = Z^s M_after_H H^10!
#   Then M_dual Z^s M_after_H = (M_dual M_after_H) Z^{(M_after_H^T) s}??
#   Even simpler: put Z^{s'} BEFORE M_mid, where s' = s (right after H^10, before M_after_H)!
#   WAIT: Z^s is BEFORE M_after_H -> H^10 X^s M_fwd^{-1} = Z^s H^10 M_fwd^{-1} = Z^s M_after_H H^10!
#   To push Z^s PAST M_after_H (to sit right before H^10, or right after M_mid):
#   Notice M_dual Z^s M_after_H = Z^{(M_dual^{-T}) s} (M_dual M_after_H)!!
#   Let's compute the exact Z-mask z_mask(s) = (M_dual^{-T}) s so Z^{z_mask} goes AFTER M_mid (ZERO extra CNOTs — pure virtual-Z gates!!)!
M_dual_inv_T = np.round(np.linalg.inv(M_dual.astype(float))).astype(int) % 2
# Compute true F2 inverse of M_dual
def inv_f2(A):
    n = A.shape[0]
    aug = np.hstack([A.copy() % 2, np.eye(n, dtype=np.uint8)])
    for col in range(n):
        piv = next(r for r in range(col, n) if aug[r, col])
        aug[[col, piv]] = aug[[piv, col]]
        for r in range(n):
            if r != col and aug[r, col]:
                aug[r] ^= aug[col]
    return aug[:, n:]

M_dual_inv = inv_f2(M_dual)
assert np.array_equal((M_dual @ M_dual_inv) % 2, np.eye(5, dtype=np.uint8))
M_z_push = M_dual_inv.T % 2 # pushes Z^s from before M_dual to after M_dual!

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

def build_F5_super_ultra(s):
    ops = []
    # 1. H^10 |0> = |+>^10; FIRST opt_fwd VANISHES identically on |+>^10!!
    for q in range(10): ops.append(('h', q))
    # 2. D_{F5} directly in opt_fwd basis!
    ops.append(('cz', 4, 9))
    add_phase_5(ops, 0, anf_h5_opt)
    add_phase_5(ops, 5, anf_h5_opt)
    # 3. Middle H^10!
    for q in range(10): ops.append(('h', q))
    # 4. Collapsed M_mid = M_dual @ (H M_fwd^{-1} H) (ONLY 4 CNOTs per block instead of 14!!)
    for off in (0, 5):
        for c, t in opt_mid: ops.append(('cx', off+c, off+t))
    # 5. Virtual-Z layer encoding the hidden shift s (pushed through M_dual!)
    for off, blk in ((0, s & 31), (5, (s >> 5) & 31)):
        v = np.array([(blk >> i) & 1 for i in range(5)], dtype=np.uint8)
        zv = (M_z_push @ v) % 2
        for i in range(5):
            if zv[i]: ops.append(('z', off+i))
    # 6. D_{F5*} (QUARTIC DUAL, 0 ancillas, Margolus 3-CX!)
    add_phase_5(ops, 0, anf_h0s_opt)
    add_phase_5(ops, 5, anf_h0s_opt)
    add_xor_margolus(ops, 0, 4, anf_C_opt, inverse=False)
    add_xor_margolus(ops, 5, 9, anf_C_opt, inverse=False)
    ops.append(('cz', 4, 9))
    add_xor_margolus(ops, 0, 4, anf_C_opt, inverse=True)
    add_xor_margolus(ops, 5, 9, anf_C_opt, inverse=True)
    # 7. Final uncompute opt_dual + H^10 -> EXACT hidden shift s!
    for off in (0, 5):
        for c, t in reversed(opt_dual): ops.append(('cx', off+c, off+t))
    for q in range(10): ops.append(('h', q))
    return ops

def ops_to_qasm3_full(n, ops):
    lines = ['OPENQASM 3.0;', 'include "stdgates.inc";', f'qubit[{n}] q;', f'bit[{n}] c;']
    for op in ops:
        g = op[0]
        if g in ('h', 'x', 'z'): lines.append(f'{g} q[{op[1]}];')
        elif g == 'ry':
            ang = 'pi/4' if op[1] > 0 else '-pi/4'
            lines.append(f'ry({ang}) q[{op[2]}];')
        elif g in ('cx', 'cz'): lines.append(f'{g} q[{op[1]}], q[{op[2]}];')
        elif g == 'ccx': lines.append(f'ccx q[{op[1]}], q[{op[2]}], q[{op[3]}];')
        elif g == 'ccz': lines.append(f'h q[{op[3]}]; ccx q[{op[1]}], q[{op[2]}], q[{op[3]}]; h q[{op[3]}];')
    lines.append('c = measure q;')
    return '\n'.join(lines)

shifts = [0x2b5, 0x15a, 0x3c9, 0x0e7, 0x21c]
for s in shifts:
    ops = build_F5_super_ultra(s)
    psi = sim_complex(10, ops)
    probs = np.abs(psi)**2
    top = int(np.argmax(probs))
    assert top == s and abs(probs[top] - 1.0) < 1e-12, (hex(s), hex(top), probs[top])
    cx_cz = sum(1 for o in ops if o[0] in ('cx', 'cz'))
    ccz   = sum(1 for o in ops if o[0] == 'ccz')
    print(f'[SUPER-ULTRA 10q F5] s=0x{s:03x} ({s:010b}): prob={probs[top]:.12f} | 2Q={cx_cz}, CCZ={ccz}, total_2Q_equiv={cx_cz + 6*ccz}')
    open(rf'C:\Users\Valer\.gemini\antigravity\brain\9e545712-73e8-45ef-9e6c-78a499e8c489\scratch\f5_super_{s:03x}.qasm', 'w').write(ops_to_qasm3_full(10, ops))

# Also write NAIVE baseline for s=0x2b5!
ops_naive = build_F5_naive(0x2b5)
open(r'C:\Users\Valer\.gemini\antigravity\brain\9e545712-73e8-45ef-9e6c-78a499e8c489\scratch\f5_naive_2b5.qasm', 'w').write(ops_to_qasm3_full(10, ops_naive))
print('Saved all 5 super-ultra QASM files + naive baseline QASM!')
