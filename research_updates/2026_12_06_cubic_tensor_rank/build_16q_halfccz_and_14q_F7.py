"""
Build and exact-statevector verify:
  1. Compressed 16-qubit c8 (Half-CCZ algebraic factorization: 8 CCZ total instead of 16 CCZ,
     depth-2 CCZ per oracle, 104 2Q-equiv with strict black-box barrier, target 0xb5ca = 1011010111001010)
  2. 14-qubit F_7 (non-M# cubic RS bent, quartic dual deg=4, 0 ancillas, 0 C^3Z,
     Dickson normal form (3 pairs/block) + Margolus 3-CX rccx, target 0x2b5a = 10101101011010)!
"""
import numpy as np
import pathlib
from itertools import combinations
from collections import deque

# ==============================================================================
# Exact Complex Statevector Simulator
# ==============================================================================
def sim_complex(n, ops):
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
        elif g == 'x':
            psi = psi[idx ^ (1 << op[1])]
        elif g == 'z':
            psi = psi.copy(); psi[((idx >> op[1]) & 1) == 1] *= -1.0
        elif g == 'cx':
            c, t = op[1], op[2]
            mask = ((idx >> c) & 1) == 1
            out = psi.copy(); out[mask] = psi[idx[mask] ^ (1 << t)]; psi = out
        elif g == 'cz':
            a, b = op[1], op[2]
            mask = (((idx >> a) & 1) & ((idx >> b) & 1)) == 1
            psi = psi.copy(); psi[mask] *= -1.0
        elif g == 'ccz':
            a, b, c = op[1], op[2], op[3]
            mask = (((idx >> a) & 1) & ((idx >> b) & 1) & ((idx >> c) & 1)) == 1
            psi = psi.copy(); psi[mask] *= -1.0
        else:
            raise ValueError(op)
    return psi

def rccx_ops(a, b, t):
    return [
        ('ry',  np.pi/4, t), ('cx', b, t), ('ry',  np.pi/4, t),
        ('cx', a, t), ('ry', -np.pi/4, t), ('cx', b, t), ('ry', -np.pi/4, t),
    ]

def invert_ops(seq):
    inv = []
    for op in reversed(seq):
        if op[0] == 'ry': inv.append(('ry', -op[1], op[2]))
        else: inv.append(op)
    return inv

def ops_to_qasm3(n, ops, barrier_at_mid_h=True):
    lines = ['OPENQASM 3.0;', 'include "stdgates.inc";', f'qubit[{n}] q;', f'bit[{n}] c;']
    h_cnt = 0
    for op in ops:
        g = op[0]
        if g == 'h':
            if barrier_at_mid_h and h_cnt == n:
                lines.append('barrier q;')
            h_cnt += 1
        if g in ('h', 'x', 'z'): lines.append(f'{g} q[{op[1]}];')
        elif g == 'ry':
            ang = 'pi/4' if op[1] > 0 else '-pi/4'
            lines.append(f'ry({ang}) q[{op[2]}];')
        elif g in ('cx', 'cz'): lines.append(f'{g} q[{op[1]}], q[{op[2]}];')
        elif g == 'ccz': lines.append(f'h q[{op[3]}]; ccx q[{op[1]}], q[{op[2]}], q[{op[3]}]; h q[{op[3]}];')
    lines.append('c = measure q;')
    return '\n'.join(lines) + '\n'

# ==============================================================================
# 1. COMPRESSED 16-QUBIT c8 (HALF-CCZ = 8 CCZ total, 104 2Q-equiv!)
# ==============================================================================
def build_16q_c8_halfccz(s=0xb5ca):
    ops = []
    for q in range(16): ops.append(('h', q))
    # U_f in (a, t=a^b) coords: initial CX(i, i+8) acts as identity on |+>^16!
    # In (a, t) coords: a.b = wt(a) ^ a.t -> Z(0..7) + CZ(i, i+8) + c8(t) + CX(i, i+8)!
    for i in range(8): ops.append(('z', i))
    for i in range(8): ops.append(('cz', i, i+8))
    # Parallel layer 1 (j=0, 2) then layer 2 (j=1, 3): ONLY 4 CCZ!
    for j in (0, 2, 1, 3):
        a, b, c, d = 8 + (2*j)%8, 8 + (2*j+1)%8, 8 + (2*j+2)%8, 8 + (2*j+3)%8
        ops.append(('cx', d, a)); ops.append(('ccz', a, b, c)); ops.append(('cx', d, a))
    for i in range(8): ops.append(('cx', i, i+8))
    # Shift X^s + middle H^16
    for q in range(16):
        if (s >> q) & 1: ops.append(('x', q))
    for q in range(16): ops.append(('h', q))
    # U_{f_tilde}: CZ(i, i+8) + CX(i, i+8) + X(8..15) + 4-CCZ c8 + X(8..15) + CX(i, i+8)
    for i in range(8): ops.append(('cz', i, i+8))
    for i in range(8): ops.append(('cx', i, i+8))
    for i in range(8): ops.append(('x', i+8))
    for j in (0, 2, 1, 3):
        a, b, c, d = 8 + (2*j)%8, 8 + (2*j+1)%8, 8 + (2*j+2)%8, 8 + (2*j+3)%8
        ops.append(('cx', d, a)); ops.append(('ccz', a, b, c)); ops.append(('cx', d, a))
    for i in range(8): ops.append(('x', i+8))
    for i in range(8): ops.append(('cx', i, i+8))
    for q in range(16): ops.append(('h', q))
    return ops

ops16 = build_16q_c8_halfccz(0xb5ca)
p16 = np.abs(sim_complex(16, ops16))**2
assert int(np.argmax(p16)) == 0xb5ca and abs(p16[0xb5ca] - 1.0) < 1e-11
n2q_16 = sum(1 for o in ops16 if o[0] in ('cx', 'cz'))
nccz_16 = sum(1 for o in ops16 if o[0] == 'ccz')
print(f"[16q c8 HALF-CCZ] prob={p16[0xb5ca]:.12f} | 2Q={n2q_16}, CCZ={nccz_16}, TOTAL 2Q-equiv={n2q_16 + 6*nccz_16} (vs 144 old!)")

# ==============================================================================
# 2. 14-QUBIT F_7 (m=7, N=14, NON-M# CUBIC RS BENT, QUARTIC DUAL deg=4!)
# ==============================================================================
def rot7(z, k): return ((z << k) & 127) | (z >> (7 - k))
par7 = np.array([z.bit_count() & 1 for z in range(128)], dtype=np.uint8)
z7 = np.arange(128, dtype=np.int32)
h7 = np.where(par7 == 0, par7[z7 & rot7(z7, 1)], par7[z7 & rot7(z7, 2)])

# Exact 14-bit F_7 truth table & Walsh dual
tt_F7 = np.zeros(1 << 14, dtype=np.uint8)
for x in range(1 << 14):
    a, b = x & 127, x >> 7
    tt_F7[x] = h7[a] ^ h7[b] ^ (par7[a] & par7[b])
W7 = 1 - 2 * tt_F7.astype(np.int32)
step = 1
while step < (1 << 14):
    blk = W7.reshape(-1, 2, step); l = blk[:, 0, :].copy()
    blk[:, 0, :] += blk[:, 1, :]; blk[:, 1, :] = l - blk[:, 1, :]; step *= 2
assert np.all(np.abs(W7) == 128)
tt_F7_dual = (W7 < 0).astype(np.uint8)

def anf_from_tt(n, tt):
    c = tt.copy().astype(np.uint8)
    step = 1
    while step < (1 << n):
        c = c.reshape(-1, 2, step); c[:, 1, :] ^= c[:, 0, :]; c = c.ravel(); step *= 2
    return [mask for mask in range(1 << n) if c[mask]]

def apply_cnots_val(x, cnots):
    for c, t in cnots:
        if (x >> c) & 1: x ^= (1 << t)
    return x

def compose_cnots_mat(n, cnots):
    M = np.eye(n, dtype=np.uint8)
    for c, t in cnots: M[t] ^= M[c]
    return M

# Symplectic Gram-Schmidt (exact Dickson normal form!) for ANY nondegenerate 6x6 polar matrix on E_6!
def symplectic_dickson_no_perm(n_e, tt_quad, order=None):
    """
    Symplectic Gram-Schmidt WITHOUT forcing row permutations: places each symplectic pair
    at its own natural qubit indices so M_d stays as close to Identity as possible!
    """
    anf = anf_from_tt(n_e, tt_quad)
    A = np.zeros((n_e, n_e), dtype=np.uint8)
    for m in anf:
        if m.bit_count() == 2:
            bits = [i for i in range(n_e) if (m >> i) & 1]
            A[bits[0], bits[1]] = 1; A[bits[1], bits[0]] = 1
    def symp(u, v): return int((u @ A @ v) % 2)
    ord_idx = list(range(n_e)) if order is None else list(order)
    rem = [(i, np.eye(n_e, dtype=np.uint8)[i]) for i in ord_idx]
    B_rows = [None] * n_e
    while rem:
        iu, u = rem.pop(0)
        p_pos = next(k for k, (_, v) in enumerate(rem) if symp(u, v) == 1)
        iv, v = rem.pop(p_pos)
        B_rows[iu] = u
        B_rows[iv] = v
        new_rem = []
        for iw, w in rem:
            if symp(w, v): w = (w ^ u)
            if symp(w, u): w = (w ^ v)
            new_rem.append((iw, w))
        rem = new_rem
    B_mat = np.vstack(B_rows)
    # Verify B_mat A B_mat^T has weight 1 in every row (exact disjoint pairs!)
    J = (B_mat @ A @ B_mat.T) % 2
    assert np.all(J.sum(axis=1) == 1)
    def inv_f2(M):
        k = M.shape[0]
        aug = np.hstack([M.copy() % 2, np.eye(k, dtype=np.uint8)])
        for col in range(k):
            piv = next(r for r in range(col, k) if aug[r, col])
            aug[[col, piv]] = aug[[piv, col]]
            for r in range(k):
                if r != col and aug[r, col]: aug[r] ^= aug[col]
        return aug[:, k:]
    return inv_f2(B_mat).T % 2

def synthesize_cnots_gf2(M_target, col_order=None):
    """Synthesize a low-CNOT circuit implementing x -> M_target x."""
    n = M_target.shape[0]
    M = M_target.copy() % 2
    ops = []
    order = list(range(n)) if col_order is None else list(col_order)
    done = set()
    for col in order:
        if M[col, col] == 0:
            cands = [r for r in range(n) if r not in done and M[r, col]]
            piv = min(cands, key=lambda r: int(M[r].sum()))
            M[col] ^= M[piv]; ops.append((piv, col))
        for r in range(n):
            if r != col and M[r, col]:
                M[r] ^= M[col]; ops.append((col, r))
        done.add(col)
    cnots = list(reversed(ops))
    assert np.array_equal(compose_cnots_mat(n, cnots), M_target)
    return cnots

def optimize_cnots_gf2(M_target, trials=300, seed=42):
    rng = np.random.default_rng(seed)
    best = synthesize_cnots_gf2(M_target)
    n = M_target.shape[0]
    for _ in range(trials):
        order = rng.permutation(n)
        cand = synthesize_cnots_gf2(M_target, col_order=order)
        if len(cand) < len(best):
            best = cand
    # Also synthesize M_target^{-1} and reverse
    aug = np.hstack([M_target.copy() % 2, np.eye(n, dtype=np.uint8)])
    for col in range(n):
        piv = next(r for r in range(col, n) if aug[r, col])
        aug[[col, piv]] = aug[[piv, col]]
        for r in range(n):
            if r != col and aug[r, col]: aug[r] ^= aug[col]
    M_inv = aug[:, n:]
    for _ in range(trials):
        order = rng.permutation(n)
        cand_inv = synthesize_cnots_gf2(M_inv, col_order=order)
        cand = list(reversed(cand_inv))
        if len(cand) < len(best):
            assert np.array_equal(compose_cnots_mat(n, cand), M_target)
            best = cand
    return best

# Forward & Dual 7-qubit base transforms:
fwd7_base = [(i, 6) for i in range(6)] + [(6, i) for i in range(6)]
dual7_base = [(6, i) for i in range(6)] + [(i, 6) for i in range(6)]

from itertools import permutations

def apply_mat6(M, u):
    out = 0
    for r in range(6):
        acc = 0
        for c in range(6):
            if M[r, c] and ((u >> c) & 1): acc ^= 1
        out |= (acc << r)
    return out

tt_R7 = np.zeros(64, dtype=np.uint8)
for y in range(64):
    a0 = y | ((y.bit_count() & 1) << 6)
    a1 = a0 ^ 127
    tt_R7[y] = h7[a0] ^ h7[a1]

M_fwd7_base = compose_cnots_mat(7, fwd7_base)
best_fwd = None
seen_fwd = set()
for perm in permutations(range(6)):
    M_d = symplectic_dickson_no_perm(6, tt_R7, order=perm)
    key = M_d.tobytes()
    if key in seen_fwd: continue
    seen_fwd.add(key)
    M_pad = np.eye(7, dtype=np.uint8); M_pad[:6, :6] = M_d
    M_tot = (M_pad @ M_fwd7_base) % 2
    cnots = optimize_cnots_gf2(M_tot, trials=50, seed=7)
    tt_tmp = np.zeros(128, dtype=np.uint8)
    for a in range(128): tt_tmp[apply_cnots_val(a, cnots)] = h7[a]
    anf_tmp = anf_from_tt(7, tt_tmp)
    n_cz = sum(1 for m in anf_tmp if m.bit_count() == 2)
    cost = 2 * (len(cnots) + n_cz)
    if best_fwd is None or cost < best_fwd[0]:
        best_fwd = (cost, cnots, anf_tmp, M_tot)
# Polish winning opt_fwd7 with 500 trials
_, opt_fwd7, anf_h7_opt, M_fwd_win = best_fwd
opt_fwd7 = optimize_cnots_gf2(M_fwd_win, trials=500, seed=101)
print(f"[14q F7 U_F7] tested {len(seen_fwd)} unique Dickson bases | opt_fwd7={len(opt_fwd7)} CNOTs | H(z_opt, p): 3q={sum(1 for m in anf_h7_opt if m.bit_count()==3)} CCZ, 2q={sum(1 for m in anf_h7_opt if m.bit_count()==2)} CZ")

# Dual C(u) and h0*(u) on 6 bits!
tt_dual7_base = np.zeros(1 << 14, dtype=np.uint8)
for w in range(1 << 14):
    wa, wb = w & 127, w >> 7
    tt_dual7_base[apply_cnots_val(wa, dual7_base) | (apply_cnots_val(wb, dual7_base) << 7)] = tt_F7_dual[w]
tt_C7 = np.array([tt_dual7_base[u | (1 << 13)] ^ tt_dual7_base[u] for u in range(64)], dtype=np.uint8)
M_dual7_base = compose_cnots_mat(7, dual7_base)

best_dual = None
seen_dual = set()
c0_b = int(tt_C7[0])
for perm in permutations(range(6)):
    M_d = symplectic_dickson_no_perm(6, tt_C7, order=perm)
    key = M_d.tobytes()
    if key in seen_dual: continue
    seen_dual.add(key)
    tt_C_tmp = np.zeros(64, dtype=np.uint8)
    tt_h0s_tmp = np.zeros(64, dtype=np.uint8)
    for u in range(64):
        v = apply_mat6(M_d, u)
        tt_C_tmp[v] = tt_C7[u]
        tt_h0s_tmp[v] = tt_dual7_base[u | (c0_b << 13)]
    anf_C_tmp = anf_from_tt(6, tt_C_tmp)
    anf_h0s_tmp = anf_from_tt(6, tt_h0s_tmp)
    # Option A: keep L(u) separate; Option B: absorb linear part of C(u) into row 6 of M_tot!
    lin_mask = 0
    for m in anf_C_tmp:
        if m.bit_count() == 1: lin_mask |= m
    for absorb in (False, True):
        M_pad = np.eye(7, dtype=np.uint8); M_pad[:6, :6] = M_d
        if absorb:
            for i in range(6):
                if (lin_mask >> i) & 1:
                    M_pad[6, :6] ^= M_d[i, :6]
        M_tot = (M_pad @ M_dual7_base) % 2
        cnots = optimize_cnots_gf2(M_tot, trials=50, seed=13)
        n_c_lin = 0 if absorb else lin_mask.bit_count()
        n_h0s_cz = sum(1 for m in anf_h0s_tmp if m.bit_count() == 2)
        cost = 4 * len(cnots) + 4 * n_c_lin + 2 * n_h0s_cz
        if best_dual is None or cost < best_dual[0]:
            best_dual = (cost, cnots, M_tot, absorb)

_, opt_dual7, M_dual_win, win_absorb = best_dual
opt_dual7 = optimize_cnots_gf2(M_dual_win, trials=500, seed=202)
tt_dual7_opt = np.zeros(1 << 14, dtype=np.uint8)
for w in range(1 << 14):
    wa, wb = w & 127, w >> 7
    tt_dual7_opt[apply_cnots_val(wa, opt_dual7) | (apply_cnots_val(wb, opt_dual7) << 7)] = tt_F7_dual[w]
tt_C7_opt = np.array([tt_dual7_opt[u | (1 << 13)] ^ tt_dual7_opt[u] for u in range(64)], dtype=np.uint8)
c0_7 = int(tt_C7_opt[0])
tt_h0s7_opt = np.array([tt_dual7_opt[u | (c0_7 << 13)] for u in range(64)], dtype=np.uint8)
anf_C7_opt = anf_from_tt(6, tt_C7_opt)
anf_h0s7_opt = anf_from_tt(6, tt_h0s7_opt)
print(f"[14q F7 U_F7*] tested {len(seen_dual)} unique Dickson bases (absorb_lin={win_absorb}) | opt_dual7={len(opt_dual7)} CNOTs | C(u_opt): 2q={sum(1 for m in anf_C7_opt if m.bit_count()==2)} Margolus rccx, 1q={sum(1 for m in anf_C7_opt if m.bit_count()==1)} CX | h0*: 2q={sum(1 for m in anf_h0s7_opt if m.bit_count()==2)} CZ")

def add_phase_7(ops, off, masks):
    for m in masks:
        bits = [off + i for i in range(7) if (m >> i) & 1]
        if len(bits) == 1: ops.append(('z', bits[0]))
        elif len(bits) == 2: ops.append(('cz', bits[0], bits[1]))
        elif len(bits) == 3: ops.append(('ccz', bits[0], bits[1], bits[2]))

def add_xor_margolus_6(ops, off, target, masks, inverse=False):
    seq = []
    for m in masks:
        bits = [off + i for i in range(6) if (m >> i) & 1]
        if len(bits) == 0: seq.append(('x', target))
        elif len(bits) == 1: seq.append(('cx', bits[0], target))
        elif len(bits) == 2: seq.extend(rccx_ops(bits[0], bits[1], target))
    if inverse: seq = invert_ops(seq)
    ops.extend(seq)

def build_14q_F7_bb(s=0x2b5a):
    ops = []
    for q in range(14): ops.append(('h', q))
    # First opt_fwd7 acts as identity on |+>^14! (Saves 2*len(opt_fwd7) CNOTs for free!)
    ops.append(('cz', 6, 13))
    add_phase_7(ops, 0, anf_h7_opt)
    add_phase_7(ops, 7, anf_h7_opt)
    for off in (0, 7):
        for c, t in reversed(opt_fwd7): ops.append(('cx', off+c, off+t))
    for q in range(14):
        if (s >> q) & 1: ops.append(('x', q))
    for q in range(14): ops.append(('h', q))
    # U_{F7*} (QUARTIC DUAL, 0 ancillas, 0 C^3Z!)
    for off in (0, 7):
        for c, t in opt_dual7: ops.append(('cx', off+c, off+t))
    add_phase_7(ops, 0, anf_h0s7_opt)
    add_phase_7(ops, 7, anf_h0s7_opt)
    add_xor_margolus_6(ops, 0, 6, anf_C7_opt, inverse=False)
    add_xor_margolus_6(ops, 7, 13, anf_C7_opt, inverse=False)
    ops.append(('cz', 6, 13))
    add_xor_margolus_6(ops, 0, 6, anf_C7_opt, inverse=True)
    add_xor_margolus_6(ops, 7, 13, anf_C7_opt, inverse=True)
    for off in (0, 7):
        for c, t in reversed(opt_dual7): ops.append(('cx', off+c, off+t))
    for q in range(14): ops.append(('h', q))
    return ops

ops14 = build_14q_F7_bb(0x2b5a)
p14 = np.abs(sim_complex(14, ops14))**2
assert int(np.argmax(p14)) == 0x2b5a and abs(p14[0x2b5a] - 1.0) < 1e-11
n2q_14 = sum(1 for o in ops14 if o[0] in ('cx', 'cz'))
nccz_14 = sum(1 for o in ops14 if o[0] == 'ccz')
print(f"[14q F7 NON-M# QUARTIC DUAL] prob={p14[0x2b5a]:.12f} | 2Q={n2q_14}, CCZ={nccz_14}, TOTAL 2Q-equiv={n2q_14 + 6*nccz_14}")

# Stage both verified QASM 3.0 circuits!
ref_dir  = pathlib.Path(r'C:\Users\Valer\.gemini\antigravity\brain\9e545712-73e8-45ef-9e6c-78a499e8c489\browser_sandbox\references')
repo_dir = pathlib.Path(r'C:\Users\Valer\.gemini\antigravity\scratch\hrsbf-bent-verification\research_updates\2026_12_06_cubic_tensor_rank\qasm')
for d in (ref_dir, repo_dir):
    d.mkdir(parents=True, exist_ok=True)
    (d / 'c8_16q_halfccz_b5ca.qasm').write_text(ops_to_qasm3(16, ops16, barrier_at_mid_h=True), encoding='utf-8')
    (d / 'f7_14q_bb_2b5a.qasm').write_text(ops_to_qasm3(14, ops14, barrier_at_mid_h=True), encoding='utf-8')
print("STAGED BOTH c8_16q_halfccz_b5ca.qasm AND f7_14q_bb_2b5a.qasm!")
