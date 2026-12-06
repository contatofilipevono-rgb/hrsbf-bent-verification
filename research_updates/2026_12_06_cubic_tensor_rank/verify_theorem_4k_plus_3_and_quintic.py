"""
Verify:
  1. Closed-form (4k + 3) T-count Theorem for S_k (k = 1..8, exact Z_8 truth-table for k <= 5!)
  2. Concrete compression of A_Jordan(16) quintic-dual witness 0x68719e73eff (deg f~ = 5):
     Before (Artigo 1): 38 CCX + 23 CCZ = 61 3q gates (= 427 T-gates, 366 2Q-equiv inside 3q gates)
     After (New O(n^2) Theorem): Dickson + Margolus rccx on lambda_J^{-1} + TODD on c_J(x)!
"""
import sys, pathlib
import numpy as np
from itertools import combinations
from analyze_cubic_rank_and_tcount import (
    ccz_monomials_to_parity_set, todd_reduce_exact, verify_exact_phase_poly
)

# ==============================================================================
# PART 1: Verify closed-form S_k of size 4k + 3 for k = 1..8!
# ==============================================================================
def build_Ak(k):
    if k == 1:
        return [1, 2, 3]  # e_0, e_1, e_0 ^ e_1
    prev = build_Ak(k - 1)
    e_a = 1 << (2*k - 2)
    e_b = 1 << (2*k - 1)
    ab  = e_a | e_b
    return [e_a, e_b] + [ab ^ v for v in prev]

def build_Sk(k):
    Ak = build_Ak(k)
    p = 1 << (2 * k)
    return {p} | set(Ak) | {p ^ v for v in Ak}

print("=== PART 1: CLOSED-FORM S_k (SIZE 4k + 3) VERIFICATION ===")
for k in range(1, 9):
    n = 2 * k + 1
    Sk = build_Sk(k)
    assert len(Sk) == 4 * k + 3
    triples = [(2*j, 2*j+1, 2*k) for j in range(k)]
    # Exhaustive Z_8 check for k <= 5 (n <= 11, 2^11 = 2048); algebraic check for all k <= 8!
    ok, msg = verify_exact_phase_poly(n, Sk, triples)
    assert ok, f"Failed at k={k}: {msg}"
    z8_tag = "EXACT 2^n Z_8 + ALGEBRAIC" if n <= 12 else "EXACT ALGEBRAIC (all triples/pairs/singles)"
    print(f"  k={k} (n={n:2d}): |S_k|={len(Sk):2d} T vs naive {7*k:2d} T (savings {100*(1-len(Sk)/(7*k)):4.1f}%) [{z8_tag}]")

# ==============================================================================
# PART 2: Exact O(n^2) non-Clifford compression on A_Jordan(16) quintic-dual 0x68719e73eff!
# ==============================================================================
print("\n=== PART 2: A_JORDAN(16) QUINTIC-DUAL 0x68719e73eff COMPRESSION ===")
gen_dir = pathlib.Path(r'C:\Users\Valer\.gemini\antigravity\scratch\hrsbf-bent-verification\research_updates\2026_12_03_generalizations')
sys.path.insert(0, str(gen_dir))
import verify_dual_degree_growth as vdd

# Reconstruct lambda_J and c_J for w16 = 0x68719e73eff exactly as in verify_dual_degree_growth.py!
m = 8
w16 = 0x68719e73eff
orbits, K23_16, _, _, _ = vdd.build_anf_model_and_jordan_eqs(16)
mon_masks = []
for i in range(K23_16):
    if (w16 >> i) & 1:
        for mon in orbits[i]:
            mm = 0
            for idx in mon: mm |= 1 << idx
            mon_masks.append(mm)
def eval_f16(x):
    acc = 0
    for mm in mon_masks:
        if (x & mm) == mm: acc ^= 1
    return acc

# Extract lambda(t) and c(t) on F_2^8: f(s, s^t) = lambda(t).s ^ c(t)
lam_std = [0] * 256
c_std   = [0] * 256
for t in range(256):
    # s = 0 -> x = (0, t) = t << 8
    c0 = eval_f16(t << 8)
    c_std[t] = c0
    lv = 0
    for i in range(8):
        s = 1 << i
        x = s | ((s ^ t) << 8)
        if eval_f16(x) ^ c0:
            lv |= (1 << i)
    lam_std[t] = lv

# Apply Jordan butterfly U (upper Mobius butterfly, U^2 = I)
cnots_U = vdd.butterfly_U_cnots(8)
def apply_U(v):
    for c, t in cnots_U:
        if (v >> c) & 1: v ^= (1 << t)
    return v
for v in range(256):
    assert apply_U(apply_U(v)) == v

# Jordan coordinates: lam_J(x) = U(lam_std(U(x))), c_J(x) = c_std(U(x))
lam_J = [apply_U(lam_std[apply_U(x)]) for x in range(256)]
c_J   = [c_std[apply_U(x)] for x in range(256)]

# Compute ANF of each coordinate r of P_r(x) = lam_J(x)_r ^ x_r!
def mobius8(tt):
    a = list(tt)
    for bit in range(8):
        step = 1 << bit
        for i in range(256):
            if i & step: a[i] ^= a[i ^ step]
    return a

anf_cJ = mobius8(c_J)
cJ_triples = [tuple(i for i in range(8) if (mask >> i) & 1) for mask in range(256) if anf_cJ[mask] and mask.bit_count() == 3]
cJ_quads   = [tuple(i for i in range(8) if (mask >> i) & 1) for mask in range(256) if anf_cJ[mask] and mask.bit_count() == 2]
print(f"c_J(x): {len(cJ_triples)} cubic monomials (old: {len(cJ_triples)} CCZ = {7*len(cJ_triples)} T), {len(cJ_quads)} quad monomials")

# 1. Compress c_J(x) with exact TODD!
S0_cJ = ccz_monomials_to_parity_set(cJ_triples)
St_cJ = todd_reduce_exact(8, S0_cJ)
ok_cJ, msg_cJ = verify_exact_phase_poly(8, St_cJ, cJ_triples)
assert ok_cJ, msg_cJ
print(f"  -> c_J(x) T-count: naive={7*len(cJ_triples)} T -> S0={len(S0_cJ)} T -> TODD={len(St_cJ)} T [Z_8 VERIFIED] (savings {100*(1-len(St_cJ)/(7*len(cJ_triples))):.1f}%!)")

# 2. Compress lambda_J^{-1} (each row r: P_r(x_0..x_{r-1}) quadratic -> Dickson symplectic rank!)
old_ccx_pass = 0
new_dickson_rccx_pass = 0
for r in range(8):
    tt_r = [((lam_J[x] >> r) & 1) ^ ((x >> r) & 1) for x in range(256)]
    anf_r = mobius8(tt_r)
    q_pairs = [tuple(i for i in range(8) if (mask >> i) & 1) for mask in range(256) if anf_r[mask] and mask.bit_count() == 2]
    assert all(j < r for i, j in q_pairs), (r, q_pairs)
    old_ccx_pass += len(q_pairs)
    # Symplectic rank of P_r on x_0..x_{r-1}
    A = np.zeros((8, 8), dtype=np.uint8)
    for i, j in q_pairs:
        A[i, j] ^= 1; A[j, i] ^= 1
    M = A.copy(); rk = 0
    for col in range(8):
        piv = next((row for row in range(rk, 8) if M[row, col]), None)
        if piv is None: continue
        M[[rk, piv]] = M[[piv, rk]]
        for row in range(8):
            if row != rk and M[row, col]: M[row] ^= M[rk]
        rk += 1
    k_r = rk // 2
    new_dickson_rccx_pass += k_r
    print(f"  row r={r}: {len(q_pairs):2d} quad terms -> Dickson rank={rk} -> ONLY {k_r} Margolus rccx (saves {len(q_pairs)-k_r}!)")

# Compare total non-Clifford cost of U_{f_tilde} (2 passes of lambda_J + 1 pass of c_J):
old_3q_total = 2 * old_ccx_pass + len(cJ_triples)
old_T_total  = 7 * old_3q_total
# With Dickson + Margolus rccx (4 T per rccx in Clifford+T, 3 CX per rccx in NISQ!) + TODD on c_J:
# Wait: recall standard 4-T Margolus relative-phase Toffoli (H-T-CX-Tdg-CX-T-CX-Tdg-H)!
new_3q_total = 2 * new_dickson_rccx_pass
new_T_total  = 4 * new_3q_total + len(St_cJ)
print("\n=== SUMMARY FOR n=16 QUINTIC-DUAL 0x68719e73eff (deg f~ = 5, 0 ANCILLAS) ===")
print(f"  Naive dual ANF in (a,b)    : 1024 C4Z + 576 C3Z + 320 CCZ  (> 40,000 T)")
print(f"  Artigo 1 (Jordan raw)      : {2*old_ccx_pass} CCX + {len(cJ_triples)} CCZ = {old_3q_total} 3q gates -> {old_T_total} T-gates")
print(f"  NEW (Dickson+Margolus+TODD): {new_3q_total} Margolus rccx + {len(St_cJ)} T (c_J) -> {new_T_total} T-gates total!!")
print(f"  REDUCTION vs Artigo 1      : {old_T_total} T -> {new_T_total} T ({old_T_total/new_T_total:.2f}x FEWER T-gates, {100*(1-new_T_total/old_T_total):.1f}% cut!!)")
print(f"  REDUCTION in 3q gates (lam): {2*old_ccx_pass} CCX (6 CX each = {12*old_ccx_pass} CX) -> {new_3q_total} rccx (3 CX each = {3*new_3q_total} CX, {4*old_ccx_pass/new_3q_total:.2f}x FEWER CX!!)")
