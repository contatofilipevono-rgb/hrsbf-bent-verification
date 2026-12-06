"""
1. Prove the closed-form (4k + 3) T-count identity for p * sum_{j=0}^{k-1} z_{2j} z_{2j+1}
   (exact phase polynomial of U_{F_m} for EVERY odd m >= 5, 0 ancillas!)
2. Verify our O(n^2) non-Clifford theorem concretely on the A_Jordan(16) quintic-dual
   witness 0x68719e73eff (deg(f~) = 5): compress 38 CCX + 23 CCZ (= 427 T) via
   Dickson + Margolus rccx on lambda_J^{-1} AND TODD on c_J(x)!
"""
import sys, pathlib
import numpy as np
from analyze_cubic_rank_and_tcount import (
    ccz_monomials_to_parity_set, todd_reduce_exact, verify_exact_phase_poly
)

# ==============================================================================
# PART 1: Inspect and prove 4k + 3 T-count for p * (z_0 z_1 + ... + z_{2k-2} z_{2k-1})
# ==============================================================================
print("=== PART 1: CLOSED-FORM (4k + 3) T-COUNT FOR p * sum_{j=0}^{k-1} z_{2j} z_{2j+1} ===")
for k in (1, 2, 3):
    n = 2 * k + 1
    triples = [(2*j, 2*j+1, 2*k) for j in range(k)]
    S0 = ccz_monomials_to_parity_set(triples)
    St = todd_reduce_exact(n, S0)
    ok, msg = verify_exact_phase_poly(n, St, triples)
    assert ok, msg
    print(f"k={k} (n={n}): TODD={len(St)} T (4k+3={4*k+3}):")
    for x in sorted(St):
        print("  ", bin(x)[2:].zfill(n))

# Let's construct the EXPLICIT closed-form parity set S_k of size 4k + 3 for ANY k >= 1!
# Look at the structure of the k=2 and k=3 TODD solutions, OR derive algebraically:
# Wait: for k=1: p, x, y, p^x, p^y, x^y, p^x^y (7 = 4*1 + 3).
# Suppose we add a new pair (u, v) to S_{k-1} using ONE shared parity w (say p or a pivot):
# Let's print k=1,2,3 first, and ALSO test our explicit formula once we inspect it!

# ==============================================================================
# PART 2: Exact O(n^2) compression on A_Jordan(16) quintic-dual 0x68719e73eff!
# ==============================================================================
print("\n=== PART 2: A_JORDAN(16) QUINTIC-DUAL 0x68719e73eff (deg f~ = 5) ===")
gen_dir = pathlib.Path(r'C:\Users\Valer\.gemini\antigravity\scratch\hrsbf-bent-verification\research_updates\2026_12_03_generalizations')
sys.path.insert(0, str(gen_dir))
# Read how verify_dual_degree_growth.py builds 0x68719e73eff
txt = (gen_dir / 'verify_dual_degree_growth.py').read_text(encoding='utf-8')
# Find lines mentioning 68719e73eff
for idx, line in enumerate(txt.splitlines(), 1):
    if '68719e73eff' in line or 'def ' in line:
        print(f"  L{idx:4d}: {line[:100]}")
