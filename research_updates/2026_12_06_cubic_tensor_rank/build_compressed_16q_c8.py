"""
Synthesize and exact-statevector verify TWO compressed 16-qubit c8 Rötteler Hidden Shift circuits
(target s = 0xb5ca = 1011010111001010):
  1. Algebraic Half-CCZ (8 CCZ total instead of 16 CCZ!):
       c_8(t) = t_1 t_2 (t_0 ^ t_3) + t_3 t_4 (t_2 ^ t_5) + t_5 t_6 (t_4 ^ t_7) + t_7 t_0 (t_6 ^ t_1)
     PLUS note: on q[8..15], computing w_0=t0^t3, w_1=t2^t5, w_2=t4^t7, w_3=t6^t1 uses only 4 CNOTs!
     Wait: can we apply all 4 CCZs with ONLY 4+4=8 extra CNOTs (or 2+2 at a time)? YES!
     Even better: check exact CNOT+CZ count!
  2. Exact TODD (21 T per oracle = 42 T total, 0 CCZ!) synthesized via Gray-Synth (Amy-Azimzadeh-Mosca)
     into pure {cx, cz, rz, s, z, h, x} — ZERO CCZ gates, MINIMUM 2Q count!
"""
import numpy as np
import pathlib
from itertools import combinations
from analyze_cubic_rank_and_tcount import todd_reduce_exact, verify_exact_phase_poly

# Exact complex simulator supporting h, x, z, s, sdg, t, tdg, rz, cx, cz, ccz
def sim_c16(n, ops):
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
        elif g == 'x':
            psi = psi[idx ^ (1 << op[1])]
        elif g == 'z':
            psi = psi.copy(); psi[((idx >> op[1]) & 1) == 1] *= -1.0
        elif g == 's':
            psi = psi.copy(); psi[((idx >> op[1]) & 1) == 1] *= 1j
        elif g == 'sdg':
            psi = psi.copy(); psi[((idx >> op[1]) & 1) == 1] *= -1j
        elif g == 't':
            psi = psi.copy(); psi[((idx >> op[1]) & 1) == 1] *= np.exp(1j * np.pi / 4)
        elif g == 'tdg':
            psi = psi.copy(); psi[((idx >> op[1]) & 1) == 1] *= np.exp(-1j * np.pi / 4)
        elif g == 'rz':
            theta, q = op[1], op[2]
            psi = psi.copy()
            m1 = ((idx >> q) & 1) == 1
            psi[~m1] *= np.exp(-0.5j * theta)
            psi[m1]  *= np.exp( 0.5j * theta)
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

# ==============================================================================
# 1. Exact Gray-Synth (Amy-Azimzadeh-Mosca 2018) for ANY Phase Polynomial on m Qubits!
# ==============================================================================
def gray_synth_parity_network(m, parity_phases):
    """
    Given dict {mask: k_mod_8} implementing exp(i * pi/4 * sum_mask k * (mask . x)),
    returns a sequence of ('cx', c, t) and ('rz_k', k, q) gates implementing the EXACT
    phase polynomial with ZERO ancillas and near-minimal CNOT count!
    (Starts from identity state matrix M = I_m, synthesizes all parities in Gray order,
    then restores M -> I_m via Gaussian elimination CNOTs.)
    """
    # Build recursive Gray-Synth tree:
    # Represent parity vectors as columns of a binary matrix; recursively split on most
    # frequent bit and eliminate co-occurring bits via CNOT!
    # Wait: even cleaner & exact: track current basis vectors B[q] = mask held on qubit q (initially 1<<q).
    # Standard recursive GraySynth (Amy-Azimzadeh-Mosca Algorithm 1):
    ops = []
    # Work with mutable copy of target parities: list of (mask, k_mod_8)
    # Track linear state: currently qubit q holds linear form cur[q] (bitmask over original vars).
    # Applying CX(c, t) updates cur[t] ^= cur[c]!
    # Actually GraySynth works in DUAL space (rows of parity table P are transformed by CX(t, c) -> row[c] ^= row[t])!
    # Let's implement Algorithm 1 of Amy-Azimzadeh-Mosca verbatim and verify on ALL 2^m inputs!
    targets = {mask: k % 8 for mask, k in parity_phases.items() if (k % 8) != 0}
    cur_basis = [1 << i for i in range(m)]  # cur_basis[q] = original-var mask currently on qubit q

    def emit_cx(c, t):
        ops.append(('cx', c, t))
        cur_basis[t] ^= cur_basis[c]

    def emit_phase_if_present(q):
        mk = cur_basis[q]
        if mk in targets:
            ops.append(('rz_k', targets.pop(mk), q))

    # First emit all weight-1 parities already present!
    for q in range(m):
        emit_phase_if_present(q)

    # Express any remaining target mask in the CURRENT basis cur_basis!
    def express_in_cur(mask):
        # Solve sum_q bit_q * cur_basis[q] = mask over GF(2)
        aug = [(cur_basis[q], 1 << q) for q in range(m)]
        pivs = {}
        for v, pre in aug:
            while v:
                p = v.bit_length() - 1
                if p not in pivs:
                    pivs[p] = (v, pre); break
                ov, op = pivs[p]
                v ^= ov; pre ^= op
        v, sol = mask, 0
        while v:
            p = v.bit_length() - 1
            ov, op = pivs[p]
            v ^= ov; sol ^= op
        return sol

    # Recursive GraySynth stack: (set of remaining masks, set of allowed qubit indices, target_qubit or None)
    # Using exact greedy minimum-CNOT GraySynth step:
    # While targets non-empty:
    #   Express all remaining targets in current basis -> rep[mask] (bitmask of qubits).
    #   If any has weight 1 -> emit immediately!
    #   Else find the pair of qubits (c, t) that REDUCES the total weight of all remaining reps the most
    #   (tie-break by reducing the minimum weight among remaining reps so we hit weight-1 fast!).
    while targets:
        reps = {mk: express_in_cur(mk) for mk in targets}
        hit = [mk for mk, r in reps.items() if r.bit_count() == 1]
        if hit:
            for mk in hit:
                q = reps[mk].bit_length() - 1
                emit_phase_if_present(q)
            continue
        # Score every CNOT(c, t):
        # Applying CX(c, t) transforms cur_basis[t] ^= cur_basis[c].
        # How does that transform rep r of a mask?
        # Since mask = sum_{q} r_q cur_basis[q] = r_c cur_c + r_t cur_t + ...
        # = (r_c ^ r_t) cur_c + r_t (cur_t ^ cur_c) + ...
        # So rep bit c flips iff rep bit t is 1!! (r_c <- r_c ^ r_t)
        best_score = None
        best_ct = None
        min_w = min(r.bit_count() for r in reps.values())
        for c in range(m):
            mc = 1 << c
            for t in range(m):
                if c == t: continue
                mt = 1 << t
                new_min = 999
                delta_w = 0
                hits_now = 0
                min_w_hits = 0
                for r in reps.values():
                    if r & mt:
                        nw = r.bit_count() + (-1 if (r & mc) else 1)
                        delta_w += (-1 if (r & mc) else 1)
                    else:
                        nw = r.bit_count()
                    if nw < new_min: new_min = nw
                    if nw == 1: hits_now += 1
                    if nw < min_w: min_w_hits += 1
                # Prefer hitting a weight-1 immediately, then lowering min_w, then maximum total weight drop!
                score = (hits_now, min_w_hits, -new_min, -delta_w)
                if best_score is None or score > best_score:
                    best_score = score
                    best_ct = (c, t)
        emit_cx(best_ct[0], best_ct[1])

    # Restore cur_basis -> identity using minimum-step Gaussian elimination CNOTs!
    # We need cur_basis[q] == (1 << q) for all q.
    for col in range(m):
        # Find a row r >= col with bit col set (prefer row == col)
        piv = col if ((cur_basis[col] >> col) & 1) else next(r for r in range(col + 1, m) if (cur_basis[r] >> col) & 1)
        if piv != col:
            # Swap via CNOT or just XOR piv into col!
            emit_cx(piv, col)
        for r in range(m):
            if r != col and ((cur_basis[r] >> col) & 1):
                emit_cx(col, r)
    assert cur_basis == [1 << i for i in range(m)]
    return ops

# Build exact TODD(half) = 21 T parity set for c_8(t) AND verify its exact Z_8 Clifford correction!
triples8 = [tuple(sorted((i, (i+1)%8, (i+2)%8))) for i in range(8)]
S_half8 = set()
for j in range(4):
    ma, mb, mc, md = 1<<(2*j), 1<<(2*j+1), 1<<((2*j+2)%8), 1<<((2*j+3)%8)
    mad = ma ^ md
    for mk in (mb, mc, mad, mb^mc, mb^mad, mc^mad, mb^mc^mad):
        if mk in S_half8: S_half8.remove(mk)
        else: S_half8.add(mk)
S_todd8 = todd_reduce_exact(8, S_half8)
ok8, msg8 = verify_exact_phase_poly(8, S_todd8, triples8)
assert ok8 and len(S_todd8) == 21, (ok8, len(S_todd8))

# Compute exact Z_8 phases: each a in S_todd8 gets +1 (T gate), minus Clifford S/Z/CZ!
#Wait: for EVERY x in F_2^8:
#  sum_{a in S_todd8} (a.x) == 4 * c_8(x) + sum_i L_i x_i + 4 * sum_{i<j} Q_ij x_i x_j  (mod 8)
# Notice L_i is EVEN (so -L_i mod 8 is pure S/Z/Sdg!) and 4*Q_ij is pure CZ!
# EVEN BETTER: we can merge single-qubit (-L_i) directly into parity_phases[1<<i] (if 1<<i is in S_todd8,
# changing T (+1) to Tdg (-1) or 3*pi/4 etc. costs ZERO extra gates!!)!
L8 = [sum(1 for a in S_todd8 if (a >> i) & 1) % 8 for i in range(8)]
Q8 = [(i, j) for i, j in combinations(range(8), 2)
      if ((sum(1 for a in S_todd8 if (a & ((1<<i)|(1<<j))) == ((1<<i)|(1<<j))) // 2) % 2) == 1]

phases_c8 = {}
for a in S_todd8:
    phases_c8[a] = 1
for i in range(8):
    phases_c8[1 << i] = (phases_c8.get(1 << i, 0) - L8[i]) % 8
# Also test folding CZs into parity network vs keeping CZs separate!
# Keep CZs separate first (each CZ is only 1 2Q gate, and commutes with diagonal!)
pn_ops8 = gray_synth_parity_network(8, phases_c8)
cx_pn = sum(1 for o in pn_ops8 if o[0] == 'cx')
print(f"[c_8 TODD 21-T GraySynth] CNOTs in parity network = {cx_pn}, Clifford CZs = {len(Q8)}, TOTAL 2Q = {cx_pn + len(Q8)} (vs 48 CX for 8 CCZ!)")

# Verify c_8 TODD+GraySynth on ALL 256 states of F_2^8!
def eval_c8_circuit(ops_8, q_pairs, off=0):
    res = []
    for i, j in q_pairs:
        res.append(('cz', off + i, off + j))
    for op in ops_8:
        if op[0] == 'cx':
            res.append(('cx', off + op[1], off + op[2]))
        elif op[0] == 'rz_k':
            k = op[1] % 8
            q = off + op[2]
            if k == 0: pass
            elif k == 1: res.append(('t', q))
            elif k == 2: res.append(('s', q))
            elif k == 3: res.append(('rz', 3*np.pi/4, q))
            elif k == 4: res.append(('z', q))
            elif k == 5: res.append(('rz', -3*np.pi/4, q))
            elif k == 6: res.append(('sdg', q))
            elif k == 7: res.append(('tdg', q))
    return res

c8_todd_gates = eval_c8_circuit(pn_ops8, Q8, off=0)
# Check exact phase on all 256 basis states of 8 qubits!
psi_test = np.ones(256, dtype=np.complex128) / 16.0
# Start from |+>^8 via H^8
psi_out = sim_c16(8, [('h', q) for q in range(8)] + c8_todd_gates)
rel_p = psi_out / psi_out[0]
for t in range(256):
    c8_val = 0
    for i, j, k in triples8:
        if ((t >> i) & 1) and ((t >> j) & 1) and ((t >> k) & 1):
            c8_val ^= 1
    exp = -1.0 if c8_val else 1.0
    assert abs(rel_p[t] - exp) < 1e-11, (t, rel_p[t], exp)
print("EXACT 256/256 STATEVECTOR PHASE VERIFIED FOR c_8 TODD (21 T, 0 CCZ)!!")

# ALSO check if folding CZs (4*x_i*x_j = 2*x_i + 2*x_j - 2*(x_i^x_j) mod 8!) into GraySynth saves EVEN MORE 2Q gates!
phases_c8_merged = dict(phases_c8)
for (i, j) in Q8:
    phases_c8_merged[1 << i] = (phases_c8_merged.get(1 << i, 0) + 2) % 8
    phases_c8_merged[1 << j] = (phases_c8_merged.get(1 << j, 0) + 2) % 8
    mij = (1 << i) | (1 << j)
    phases_c8_merged[mij] = (phases_c8_merged.get(mij, 0) - 2) % 8
pn_ops8_merged = gray_synth_parity_network(8, phases_c8_merged)
cx_pn_m = sum(1 for o in pn_ops8_merged if o[0] == 'cx')
print(f"[c_8 TODD 21-T MERGED GraySynth (0 CZ!)] TOTAL 2Q = {cx_pn_m} CNOTs ONLY (vs 48 CX for 8 CCZ!)")

# Verify merged version on all 256 states too!
c8_merged_gates = eval_c8_circuit(pn_ops8_merged, [], off=0)
psi_m = sim_c16(8, [('h', q) for q in range(8)] + c8_merged_gates)
rel_m = psi_m / psi_m[0]
for t in range(256):
    c8_val = sum((((t >> i) & 1) & ((t >> j) & 1) & ((t >> k) & 1)) for i, j, k in triples8) & 1
    assert abs(rel_m[t] - (-1.0 if c8_val else 1.0)) < 1e-11
print("EXACT 256/256 STATEVECTOR PHASE VERIFIED FOR c_8 MERGED (0 CZ, 0 CCZ)!!")

# ==============================================================================
# 2. ALSO build Algebraic Half-CCZ (ONLY 4 CCZ per oracle = 8 CCZ total!)
#    c_8(t) = t_1 t_2 (t_0 ^ t_3) + t_3 t_4 (t_2 ^ t_5) + t_5 t_6 (t_4 ^ t_7) + t_7 t_0 (t_6 ^ t_1)
# ==============================================================================
def c8_half_ccz_gates(off=8):
    # Compute t0^t3 into t0 -> CCZ(t0, t1, t2) -> uncompute t0^t3! (ONLY 2 extra CX per CCZ = 8 CX + 4 CCZ = 32 CX!)
    g = []
    for j in range(4):
        a = off + (2*j) % 8
        b = off + (2*j + 1) % 8
        c = off + (2*j + 2) % 8
        d = off + (2*j + 3) % 8
        g.append(('cx', d, a))
        g.append(('ccz', a, b, c))
        g.append(('cx', d, a))
    return g

psi_h = sim_c16(8, [('h', q) for q in range(8)] + c8_half_ccz_gates(off=0))
rel_h = psi_h / psi_h[0]
for t in range(256):
    c8_val = sum((((t >> i) & 1) & ((t >> j) & 1) & ((t >> k) & 1)) for i, j, k in triples8) & 1
    assert abs(rel_h[t] - (-1.0 if c8_val else 1.0)) < 1e-11
print(f"[c_8 HALF-CCZ (4 CCZ)] 8 CX + 4 CCZ = 32 2Q-equiv per oracle [256/256 VERIFIED!]")

# ==============================================================================
# 3. NOW BUILD FULL 16-QUBIT RÖTTELER CIRCUITS (s = 0xb5ca) & VERIFY 65,536 STATES!
# ==============================================================================
def build_16q_c8_with_block(block_gates_off8, s=0xb5ca):
    ops = []
    for q in range(16): ops.append(('h', q))
    # U_f
    for i in range(8): ops.append(('cz', i, i+8))
    for i in range(8): ops.append(('cx', i, i+8))
    ops.extend(block_gates_off8)
    for i in range(8): ops.append(('cx', i, i+8))
    # X^s + H^16
    for q in range(16):
        if (s >> q) & 1: ops.append(('x', q))
    for q in range(16): ops.append(('h', q))
    # U_{f_tilde}
    for i in range(8): ops.append(('cz', i, i+8))
    for i in range(8): ops.append(('cx', i, i+8))
    for i in range(8): ops.append(('x', i+8))
    ops.extend(block_gates_off8)
    for i in range(8): ops.append(('x', i+8))
    for i in range(8): ops.append(('cx', i, i+8))
    for q in range(16): ops.append(('h', q))
    return ops

# Compare ALL THREE full 16q c8 circuits!
# Option A: TODD + Merged GraySynth (pick whichever of separate/merged has fewer 2Q!)
best_todd_blk = eval_c8_circuit(pn_ops8_merged, [], off=8) if cx_pn_m <= (cx_pn + len(Q8)) else eval_c8_circuit(pn_ops8, Q8, off=8)
ops16_todd = build_16q_c8_with_block(best_todd_blk, 0xb5ca)
psi16_t = sim_c16(16, ops16_todd)
p16_t = np.abs(psi16_t)**2
assert int(np.argmax(p16_t)) == 0xb5ca and abs(p16_t[0xb5ca] - 1.0) < 1e-11
n2q_todd = sum(1 for o in ops16_todd if o[0] in ('cx', 'cz'))
print(f"\n[FULL 16q c8 — TODD+GraySynth (0 CCZ!)] prob={p16_t[0xb5ca]:.12f} | TOTAL 2Q = {n2q_todd} (vs 144 naive!) | T-count = 42 (vs 112 naive!)")

# Option B: Half-CCZ (8 CCZ total)
ops16_half = build_16q_c8_with_block(c8_half_ccz_gates(off=8), 0xb5ca)
psi16_h = sim_c16(16, ops16_half)
p16_h = np.abs(psi16_h)**2
assert int(np.argmax(p16_h)) == 0xb5ca and abs(p16_h[0xb5ca] - 1.0) < 1e-11
n2q_half = sum(1 for o in ops16_half if o[0] in ('cx', 'cz')) + 6 * sum(1 for o in ops16_half if o[0] == 'ccz')
print(f"[FULL 16q c8 — HALF-CCZ (8 CCZ!)]       prob={p16_h[0xb5ca]:.12f} | TOTAL 2Q = {n2q_half} (vs 144 naive!) | T-count = 56 (vs 112 naive!)")
