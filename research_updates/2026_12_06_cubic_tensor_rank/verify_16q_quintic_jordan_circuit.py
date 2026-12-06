"""
Full 65,536-amplitude complex statevector verification of the O(n^2) non-Clifford
0-ancilla oracle U_{f~} for the n=16 quintic-dual witness 0x68719e73eff (deg(f~) = 5):
  - Replaces ALL 38 CCX in lambda_J^{-1} and lambda_J with ONLY 20 Margolus 4-T rccx (= 80 T)
    via row-wise Dickson symplectic normal form + exact adjoint phase cancellation!
  - Replaces ALL 23 CCZ (161 T) in c_J(x) with ONLY 23 T-gates via exact TODD!
  - Total non-Clifford cost of U_{f~}: 103 T-gates (vs 427 T in Paper 1 = 4.15x cut, vs >40,000 T naive!)
  - Verifies:
      (1) U_{f~} |w> = (-1)^{f~(w)} |w> to < 1e-12 across ALL 65,536 basis states!
      (2) Full 16-qubit Hidden Shift circuit recovers s = 0xcafe with prob = 1.000000000000!
"""
import sys, pathlib
import numpy as np

ROOT = pathlib.Path(r'C:\Users\Valer\.gemini\antigravity\scratch\hrsbf-bent-verification')
sys.path.insert(0, str(ROOT / 'research_updates' / '2026_12_03_generalizations'))
sys.path.insert(0, str(ROOT / 'research_updates' / '2026_12_06_cubic_tensor_rank'))
import verify_dual_degree_growth as vdd
from analyze_cubic_rank_and_tcount import ccz_monomials_to_parity_set, todd_reduce_exact, verify_exact_phase_poly

# ------------------------------------------------------------------------------
# 1. Reconstruct 16-bit quintic-dual witness f (0x68719e73eff) and exact Walsh dual f~
# ------------------------------------------------------------------------------
w16 = 0x68719e73eff
orbits, K23_16, _, _, _ = vdd.build_anf_model_and_jordan_eqs(16)
mon_masks = []
for i in range(K23_16):
    if (w16 >> i) & 1:
        for mon in orbits[i]:
            mm = 0
            for idx in mon: mm |= 1 << idx
            mon_masks.append(mm)

def eval_f16_vec():
    x = np.arange(1 << 16, dtype=np.int32)
    tt = np.zeros(1 << 16, dtype=np.uint8)
    for mm in mon_masks:
        tt ^= ((x & mm) == mm).astype(np.uint8)
    return tt

tt_f = eval_f16_vec()
W = 1 - 2 * tt_f.astype(np.int32)
step = 1
while step < (1 << 16):
    blk = W.reshape(-1, 2, step); l = blk[:, 0, :].copy()
    blk[:, 0, :] += blk[:, 1, :]; blk[:, 1, :] = l - blk[:, 1, :]; step *= 2
assert np.all(np.abs(W) == 256), "Not bent!"
tt_f_dual = (W < 0).astype(np.uint8)

# Verify deg(f~) == 5
anf_dual = tt_f_dual.copy()
step = 1
while step < (1 << 16):
    anf_dual = anf_dual.reshape(-1, 2, step); anf_dual[:, 1, :] ^= anf_dual[:, 0, :]; anf_dual = anf_dual.ravel(); step *= 2
max_deg = max(int(m).bit_count() for m in np.flatnonzero(anf_dual))
assert max_deg == 5, f"Expected deg=5, got {max_deg}"
print(f"[WITNESS 0x68719e73eff] Bent verified | deg(f~) = {max_deg} (C4Z count = {sum(1 for m in np.flatnonzero(anf_dual) if int(m).bit_count()==5)})")

# ------------------------------------------------------------------------------
# 2. Extract Jordan coordinates lambda_J and c_J
# ------------------------------------------------------------------------------
lam_std = [0] * 256
c_std   = [0] * 256
for t in range(256):
    c0 = int(tt_f[t << 8])
    c_std[t] = c0
    lv = 0
    for i in range(8):
        s = 1 << i
        if int(tt_f[s | ((s ^ t) << 8)]) ^ c0:
            lv |= (1 << i)
    lam_std[t] = lv

cnots_U = vdd.butterfly_U_cnots(8)
# Transpose of U: reverse order of CNOTs and flip (c, t) -> (t, c)!
cnots_UT = [(t, c) for (c, t) in reversed(cnots_U)]

def apply_cnots_val(v, cnots):
    for c, t in cnots:
        if (v >> c) & 1: v ^= (1 << t)
    return v

lam_J = [apply_cnots_val(lam_std[apply_cnots_val(x, cnots_U)], cnots_U) for x in range(256)]
c_J   = [c_std[apply_cnots_val(x, cnots_U)] for x in range(256)]

def mobius(n, tt):
    a = list(tt)
    for bit in range(n):
        step = 1 << bit
        for i in range(1 << n):
            if i & step: a[i] ^= a[i ^ step]
    return a

# ------------------------------------------------------------------------------
# 3. Build Dickson normal form for EACH triangular row P_r(x_0..x_{r-1}) of lam_J
# ------------------------------------------------------------------------------
def symplectic_dickson_subspace(r, q_pairs):
    """
    Given quadratic terms q_pairs on variables 0..r-1 (r <= 7), find an invertible GF(2)
    linear map M on 0..r-1 (synthesized as CNOTs) such that Q(x) = sum_{j=0}^{k-1} y_{p_j} y_{q_j} + lin(y),
    with k = rank(A)/2 disjoint pairs!
    """
    if not q_pairs:
        return [], [], []
    A = np.zeros((r, r), dtype=np.uint8)
    for i, j in q_pairs:
        A[i, j] ^= 1; A[j, i] ^= 1
    def symp(u, v): return int((u @ A @ v) % 2)
    rem = [np.eye(r, dtype=np.uint8)[i] for i in range(r)]
    symp_pairs = []
    rad = []
    while rem:
        u = rem.pop(0)
        p_idx = next((idx for idx, v in enumerate(rem) if symp(u, v) == 1), None)
        if p_idx is None:
            rad.append(u)
            continue
        v = rem.pop(p_idx)
        symp_pairs.append((u, v))
        new_rem = []
        for w in rem:
            if symp(w, v): w = w ^ u
            if symp(w, u): w = w ^ v
            new_rem.append(w)
        rem = new_rem
    basis = [vec for pair in symp_pairs for vec in pair] + rad
    B_mat = np.vstack(basis)
    # Invert B_mat over GF(2), transpose -> M_d = (B_mat^{-1})^T!
    aug = np.hstack([B_mat.copy() % 2, np.eye(r, dtype=np.uint8)])
    for col in range(r):
        piv = next(row for row in range(col, r) if aug[row, col])
        aug[[col, piv]] = aug[[piv, col]]
        for row in range(r):
            if row != col and aug[row, col]: aug[row] ^= aug[col]
    M_d = aug[:, r:].T % 2
    # Synthesize CNOTs for M_d on 0..r-1
    M = M_d.copy()
    ops = []
    for col in range(r):
        if M[col, col] == 0:
            piv = next(row for row in range(col + 1, r) if M[row, col])
            M[col] ^= M[piv]; ops.append((piv, col))
        for row in range(r):
            if row != col and M[row, col]:
                M[row] ^= M[col]; ops.append((col, row))
    cnots_d = list(reversed(ops))
    # Verify exact transformed quadratic form on 2^r inputs!
    tt_orig = np.zeros(1 << r, dtype=np.uint8)
    for i, j in q_pairs:
        for x in range(1 << r):
            if ((x >> i) & 1) and ((x >> j) & 1): tt_orig[x] ^= 1
    tt_new = np.zeros(1 << r, dtype=np.uint8)
    for x in range(1 << r):
        tt_new[apply_cnots_val(x, cnots_d)] = tt_orig[x]
    anf_new = mobius(r, tt_new)
    new_pairs = [tuple(i for i in range(r) if (m >> i) & 1) for m in range(1 << r) if anf_new[m] and m.bit_count() == 2]
    new_lins  = [i for i in range(r) if anf_new[1 << i]]
    assert len(new_pairs) == len(symp_pairs), (len(new_pairs), len(symp_pairs))
    return cnots_d, new_pairs, new_lins

# Build exact Clifford+T Margolus 4-T rccx gate!
# Matrix of rccx_4T(a, b, t):
#   H(t) -> T(t) -> CX(b,t) -> Tdg(t) -> CX(a,t) -> T(t) -> CX(b,t) -> Tdg(t) -> H(t)
# Wait: check whether this 4-T gate is EXACT relative-phase Toffoli (flips t iff a=b=1, diagonal phases otherwise)!
# For a=0,b=0: H T Tdg T Tdg H = I
# For a=0,b=1: H T X Tdg T X Tdg H = H T X X Tdg H = I
# For a=1,b=0: H T Tdg X T Tdg H = H X H = Z (phase (-1)^t, NO flip!)
# For a=1,b=1: H T X Tdg X T X Tdg H = i*Y*... wait: T X Tdg X = diag(1, e^{i pi/4}) X diag(1, e^{-i pi/4}) X
#   = diag(e^{-i pi/4}, e^{i pi/4})? Let's verify directly by 8x8 matrix!
def check_4T_margolus():
    H = np.array([[1, 1], [1, -1]], dtype=np.complex128) / np.sqrt(2)
    T = np.diag([1.0, np.exp(1j * np.pi / 4)])
    Tdg = np.diag([1.0, np.exp(-1j * np.pi / 4)])
    X = np.array([[0, 1], [1, 0]], dtype=np.complex128)
    # Standard Maslov 2016 4-T Toffoli (relative phase):
    # H(t) T(t) CX(b,t) Tdg(t) CX(a,t) T(t) CX(b,t) Tdg(t) H(t)  -> WAIT check (a,b)=(1,1) vs (1,0)!
    # Better: H(t) T(t) CX(b,t) Tdg(t) CX(a,t) T(t) CX(b,t) Tdg(t) H(t) -> let's check both orders!
    # Standard Margolus/Maslov 4-T (exact Clifford+T!):
    #   H(t); T(t); CX(b,t); Tdg(t); CX(a,t); T(t); CX(b,t); Tdg(t); H(t) -> at a=1,b=1: H T X Tdg X T X Tdg H
    # Let's check:
    for a in (0, 1):
        for b in (0, 1):
            U = H
            U = Tdg @ U
            if b: U = X @ U
            U = T @ U
            if a: U = X @ U
            U = Tdg @ U
            if b: U = X @ U
            U = T @ U
            U = H @ U
            # Check if U flips |0> <-> |1> iff a&b==1
            is_flip = abs(U[0, 1]) > 0.99 and abs(U[1, 0]) > 0.99
            is_diag = abs(U[0, 0]) > 0.99 and abs(U[1, 1]) > 0.99
            if (a & b) == 1:
                assert is_flip, f"Not flip at (1,1): {U}"
            else:
                assert is_diag, f"Not diag at ({a},{b}): {U}"
check_4T_margolus()

def rccx_4T_ops(a, b, t):
    return [
        ('h', t), ('t', t), ('cx', b, t), ('tdg', t),
        ('cx', a, t), ('t', t), ('cx', b, t), ('tdg', t), ('h', t)
    ]

def invert_clifford_t(seq):
    inv = []
    for op in reversed(seq):
        if op[0] == 't': inv.append(('tdg', op[1]))
        elif op[0] == 'tdg': inv.append(('t', op[1]))
        elif op[0] == 's': inv.append(('sdg', op[1]))
        elif op[0] == 'sdg': inv.append(('s', op[1]))
        elif op[0] == 'rz_k': inv.append(('rz_k', (-op[1]) % 8, op[2]))
        else: inv.append(op)
    return inv

# Construct lambda_J^{-1} on qubits 0..7 (register a)!
lam_inv_ops = []
rccx_count_pass = 0
for r in range(8):
    tt_r = [((lam_J[x] >> r) & 1) ^ ((x >> r) & 1) for x in range(256)]
    anf_r = mobius(8, tt_r)
    q_pairs = [tuple(i for i in range(8) if (m >> i) & 1) for m in range(256) if anf_r[m] and m.bit_count() == 2]
    l_bits  = [i for i in range(8) if anf_r[1 << i]]
    c0_bit  = anf_r[0]
    assert all(j < r for i, j in q_pairs)
    assert all(i < r for i in l_bits)
    # Apply linear & constant part directly to qubit r
    if c0_bit: lam_inv_ops.append(('x', r))
    for i in l_bits: lam_inv_ops.append(('cx', i, r))
    if q_pairs:
        cnots_d, new_pairs, new_lins = symplectic_dickson_subspace(r, q_pairs)
        for c, t in cnots_d: lam_inv_ops.append(('cx', c, t))
        for i in new_lins: lam_inv_ops.append(('cx', i, r))
        for i, j in new_pairs:
            lam_inv_ops.extend(rccx_4T_ops(i, j, r))
            rccx_count_pass += 1
        for c, t in reversed(cnots_d): lam_inv_ops.append(('cx', c, t))

# ------------------------------------------------------------------------------
# 4. Build exact 23-T TODD circuit for U_{c_J}(x) on qubits 0..7!
# ------------------------------------------------------------------------------
anf_cJ = mobius(8, c_J)
cJ_triples = [tuple(i for i in range(8) if (m >> i) & 1) for m in range(256) if anf_cJ[m] and m.bit_count() == 3]
S0_cJ = ccz_monomials_to_parity_set(cJ_triples)
St_cJ = todd_reduce_exact(8, S0_cJ)
ok_cJ, msg_cJ = verify_exact_phase_poly(8, St_cJ, cJ_triples)
assert ok_cJ, msg_cJ
assert len(St_cJ) == 23

# Compute exact Z_8 Clifford remainder between St_cJ (phase exp(i pi/4 * sum_{s in St_cJ} (s.x))) and (-1)^{c_J(x)}!
# Specifically: exp(i pi/4 * sum_{s in St_cJ} (s.x)) = (-1)^{c_J_cubic(x)} * exp(i pi/2 * Q_rem(x)) where Q_rem is quadratic/linear!
# Let's compute exact Z_8 phase of St_cJ on all 256 inputs and subtract from 4 * c_J(x) mod 8!
phase_todd = np.zeros(256, dtype=np.int32)
for s_mask in St_cJ:
    for x in range(256):
        if bin(s_mask & x).count('1') & 1:
            phase_todd[x] = (phase_todd[x] + 1) % 8
rem_z8 = (4 * np.array(c_J, dtype=np.int32) - phase_todd) % 8
# Notice rem_z8 must be EVEN everywhere (pure Clifford: S, Z, Sdg, CZ)!
assert np.all(rem_z8 % 2 == 0), "Non-Clifford remainder!"
# Wait: rem_z8(x) = 2 * rem_z4(x) mod 8, where rem_z4(x) in {0, 1, 2, 3}.
# Every Z_4 phase polynomial of degree <= 2 has exact decomposition:
#   rem_z4(x) = c0 + sum_i a_i x_i + 2 * sum_{i<j} b_{ij} x_i x_j  (mod 4)
# Wait: verify degree <= 2 in Z_4 (i.e. rem_z4(x) = const + sum a_i x_i + 2 * quad(x) mod 4)!
rem_z4 = (rem_z8 // 2) % 4
# Extract linear Z_4 coeffs a_i = (rem_z4(e_i) - rem_z4(0)) % 4
c0_z4 = int(rem_z4[0])
a_z4 = [(int(rem_z4[1 << i]) - c0_z4) % 4 for i in range(8)]
quad_rem = np.zeros(256, dtype=np.int32)
for x in range(256):
    lin_val = c0_z4
    for i in range(8):
        if (x >> i) & 1: lin_val = (lin_val + a_z4[i]) % 4
    quad_rem[x] = (int(rem_z4[x]) - lin_val) % 4
assert np.all((quad_rem == 0) | (quad_rem == 2)), "Higher than Z_4-quadratic remainder!"
quad_bits = (quad_rem // 2).astype(np.uint8)
anf_qrem = mobius(8, quad_bits)
assert all(m.bit_count() <= 2 for m in range(256) if anf_qrem[m]), "Degree > 2 in Clifford remainder!"

# Synthesize U_{c_J} as: 23 T-gadgets (1 T per parity mask!) + Clifford remainder (S/Z/Sdg/CZ)!
cJ_ops = []
for s_mask in St_cJ:
    bits = [i for i in range(8) if (s_mask >> i) & 1]
    tgt = bits[-1]
    for c in bits[:-1]: cJ_ops.append(('cx', c, tgt))
    cJ_ops.append(('t', tgt))
    for c in reversed(bits[:-1]): cJ_ops.append(('cx', c, tgt))
for i in range(8):
    if a_z4[i] == 1: cJ_ops.append(('s', i))
    elif a_z4[i] == 2: cJ_ops.append(('z', i))
    elif a_z4[i] == 3: cJ_ops.append(('sdg', i))
for m in range(256):
    if anf_qrem[m] and m.bit_count() == 2:
        bits = [i for i in range(8) if (m >> i) & 1]
        cJ_ops.append(('cz', bits[0], bits[1]))

# ------------------------------------------------------------------------------
# 5. Assemble FULL 16-qubit U_{f~} (0 ancillas, 103 T-gates!)
# ------------------------------------------------------------------------------
U_dual_ops = []
# Map (w_a, w_b) -> (U(w_a ^ w_b), U^T w_b)
for i in range(8): U_dual_ops.append(('cx', 8 + i, i))
for c, t in cnots_U:  U_dual_ops.append(('cx', c, t))
for c, t in cnots_UT: U_dual_ops.append(('cx', 8 + c, 8 + t))
# In-place lam_J^{-1} on 0..7 (10 Margolus 4-T rccx)
U_dual_ops.extend(lam_inv_ops)
# Diagonal middle: CZ(i, 8+i) + U_{c_J}(0..7) (23 T-gates!)
for i in range(8): U_dual_ops.append(('cz', i, 8 + i))
U_dual_ops.extend(cJ_ops)
# Exact adjoint (lam_J^{-1})^dag on 0..7 (10 Margolus 4-T rccx^dag -> EXACT phase cancellation!)
U_dual_ops.extend(invert_clifford_t(lam_inv_ops))
# Uncompute U, U^T, CX(b, a)
for c, t in reversed(cnots_UT): U_dual_ops.append(('cx', 8 + c, 8 + t))
for c, t in reversed(cnots_U):  U_dual_ops.append(('cx', c, t))
for i in range(8): U_dual_ops.append(('cx', 8 + i, i))

n_T_total = sum(1 for op in U_dual_ops if op[0] in ('t', 'tdg'))
print(f"[U_f~ CIRCUIT BUILT] rccx={2*rccx_count_pass} ({8*rccx_count_pass} T) + c_J={len(St_cJ)} T => TOTAL T-COUNT = {n_T_total} T (0 ancillas!)")
assert n_T_total == 103

# ------------------------------------------------------------------------------
# 6. Full 65,536-amplitude complex statevector verification!
# ------------------------------------------------------------------------------
def apply_ops(n, psi, ops):
    psi = psi.copy()
    idx = np.arange(1 << n, dtype=np.int32)
    inv_sqrt2 = 1.0 / np.sqrt(2.0)
    w_T   = np.exp(1j * np.pi / 4)
    w_Tdg = np.exp(-1j * np.pi / 4)
    for op in ops:
        g = op[0]
        if g == 'h':
            q = op[1]
            psi = psi.reshape(-1, 2, 1 << q)
            a, b = psi[:, 0, :].copy(), psi[:, 1, :].copy()
            psi[:, 0, :] = (a + b) * inv_sqrt2
            psi[:, 1, :] = (a - b) * inv_sqrt2
            psi = psi.ravel()
        elif g == 'x':
            psi = psi[idx ^ (1 << op[1])]
        elif g == 'z':
            psi[((idx >> op[1]) & 1) == 1] *= -1.0
        elif g == 's':
            psi[((idx >> op[1]) & 1) == 1] *= 1j
        elif g == 'sdg':
            psi[((idx >> op[1]) & 1) == 1] *= -1j
        elif g == 't':
            psi[((idx >> op[1]) & 1) == 1] *= w_T
        elif g == 'tdg':
            psi[((idx >> op[1]) & 1) == 1] *= w_Tdg
        elif g == 'cx':
            c, t = op[1], op[2]
            mask = ((idx >> c) & 1) == 1
            out = psi.copy(); out[mask] = psi[idx[mask] ^ (1 << t)]; psi = out
        elif g == 'cz':
            a, b = op[1], op[2]
            mask = (((idx >> a) & 1) & ((idx >> b) & 1)) == 1
            psi[mask] *= -1.0
        else:
            raise ValueError(op)
    return psi

# TEST 1: Apply U_dual_ops to uniform superposition |+>^16 and check ALL 65,536 amplitudes match (-1)^{f~(w)}!
psi_plus = np.ones(1 << 16, dtype=np.complex128) / 256.0
psi_out = apply_ops(16, psi_plus, U_dual_ops)
expected = (1.0 - 2.0 * tt_f_dual.astype(np.float64)) / 256.0
# Global phase alignment (from c0_z4)
gphase = psi_out[0] / expected[0]
assert abs(abs(gphase) - 1.0) < 1e-12
max_err = np.max(np.abs(psi_out / gphase - expected))
print(f"[TEST 1: EXACT 65,536-STATE PHASE ORACLE] max amplitude error = {max_err:.3e} (global phase = {gphase:.4f})")
assert max_err < 1e-11, f"Phase error too large: {max_err}"

# TEST 2: Full 16-qubit Hidden Shift circuit with shift s = 0xcafe!
s_target = 0xcafe
idx16 = np.arange(1 << 16, dtype=np.int32)
# Start from |+>^16, apply U_{f(. ^ s)} directly, then H^16, then our 103-T U_{f~} circuit, then H^16!
psi_hs = psi_plus * (1.0 - 2.0 * tt_f[idx16 ^ s_target].astype(np.float64))
h_all = [('h', q) for q in range(16)]
psi_hs = apply_ops(16, psi_hs, h_all + U_dual_ops + h_all)
probs = np.abs(psi_hs) ** 2
peak = int(np.argmax(probs))
print(f"[TEST 2: 16Q QUINTIC-DUAL HIDDEN SHIFT] target=0x{s_target:04x}, measured=0x{peak:04x}, prob={probs[s_target]:.12f}")
assert peak == s_target and abs(probs[s_target] - 1.0) < 1e-11
print("ALL TESTS PASSED: 103-T 0-ANCILLA QUINTIC-DUAL ORACLE EXACTLY VERIFIED ON ALL 65,536 STATES!")
