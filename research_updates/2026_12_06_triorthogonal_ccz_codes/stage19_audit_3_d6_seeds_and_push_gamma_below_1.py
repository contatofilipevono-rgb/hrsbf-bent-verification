"""
Stage 19:
  1. Heavy ISD audit of ALL THREE exhaustively-proven [[914, 110, d_Z >= 6]] seeds
     (size10[3], size10[4], 5+5[13]) to see their TRUE d_Z (6, 7, 8, or 9?!)!
  2. Test adding +1, +2, +3, +4 H_11 cosets (out of ALL 83 remaining cosets, NOT just
     size1/size2!) to our 3 proven d_Z >= 6 seeds while preserving d_Z >= 6 (targeting
     k = 121 -> 132 -> 143 -> 154 => [[870, 154, >=6]] -> gamma = 0.966 < 1.000!!).
  3. Also try adding +1, +2, +3 cosets at EXACT d_Z >= 5 (trying top cosets, not just
     first-fit!) to reach [[881, 143, 5]] (gamma = 1.130) or [[870, 154, 5]] (gamma = 1.076)!
"""
import numpy as np
import math
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from stage15_rm3_10_gamma_below_1 import M_RM, cosets_11, extract_punctured_code, pows, mul10
from stage16_audit_914_110_and_optimize_H11_rm3_10 import real_isd_dZ
from stage18_exact_w5_all_frobenius_and_grow_d5_d6 import exact_check_dZ_sym, size10, size5

# The 3 exhaustively-proven d_Z >= 6 seeds at k = 110 (n = 914, s = 66):
seeds = [
    ("size10[3]", list(size10[3])),
    ("size10[4]", list(size10[4])),
    ("5+5[13]",   list(size5[3]) + list(size5[5])),  # verify exact index below!
]
# Recover exact 5+5[13] from combinations(size5, 2)
from itertools import combinations
s5_pairs = list(combinations(size5, 2))
seeds[2] = ("5+5[13]", list(s5_pairs[13][0]) + list(s5_pairs[13][1]))

rng = np.random.default_rng(202606)

print("=== PART 1: HEAVY ISD AUDIT OF THE 3 EXHAUSTIVELY-PROVEN [[914, 110, d_Z >= 6]] SEEDS ===", flush=True)
for name, clist in seeds:
    Gamma = [p for c in clist for p in cosets_11[c]]
    G_L, G_S, keep = extract_punctured_code(Gamma)
    d_est, wit = real_isd_dZ(G_S, G_L, trials=250, n_pairs=70, rng=rng)
    gam = math.log(914 / 110) / math.log(d_est)
    print(f"  [{name:10s}] c={clist} -> PROVEN >=6, ISD d_Z <= {d_est} | F={110*d_est/914:.4f} | gamma ~ {gam:.4f} | wit={wit}", flush=True)

print("\n=== PART 2: EXTEND PROVEN d_Z >= 6 SEEDS BY +1, +2, +3, +4 H_11 COSETS (KEEPING d_Z >= 6!) ===", flush=True)
for name, clist in seeds:
    rem = [c for c in range(93) if c not in set(clist)]
    # Exploit Frobenius symmetry: only need 1 representative per Frobenius orbit of remaining cosets!
    seen_r = set(); rem_reps = []
    for c in rem:
        if c in seen_r: continue
        rem_reps.append(c)
        cur = c
        while cur not in seen_r:
            seen_r.add(cur); cur = (2 * cur) % 93
    print(f"\n  Testing {len(rem_reps)} Frobenius-distinct +1 cosets on {name} (k=110 -> 121):", flush=True)
    d6_ext1 = []
    for c_add in rem_reps:
        cand = clist + [c_add]
        Gamma = [p for c in cand for p in cosets_11[c]]
        # First fast rank + ISD filter (stop_at=5):
        G_L, G_S, _ = extract_punctured_code(Gamma)
        if G_L is None: continue
        d_isd, _ = real_isd_dZ(G_S, G_L, trials=40, n_pairs=40, rng=rng, stop_at=5)
        if d_isd >= 6:
            # Verify 100% EXHAUSTIVELY weight <= 5 (H_11 symmetry: 82 reps -> ~6s)!
            d_ex, wit_ex, _ = exact_check_dZ_sym(Gamma, max_w=5, use_frob=False)
            print(f"    {name} + coset {c_add:2d} -> [[903, 121, EXACT d_Z={d_ex}]] (ISD<={d_isd}, gamma<={math.log(903/121)/math.log(6):.4f})!", flush=True)
            if d_ex == ">=6":
                d6_ext1.append(c_add)
    if d6_ext1:
        print(f"  *** {name} HAS {len(d6_ext1)} PROVEN d_Z >= 6 EXTENSIONS TO k=121 ([[903, 121, >=6]], gamma<=1.1218)!! ***", flush=True)
        # Immediately test +2 cosets (k=132, n=892, s=44 -> gamma <= 1.0658 at d=6, 0.982 at d=7!)
        # Collect ALL cosets in the Frobenius orbits of d6_ext1!
        good_all = set()
        for c0 in d6_ext1:
            cur = c0
            while cur not in good_all:
                good_all.add(cur); cur = (2 * cur) % 93
        good_list = sorted(good_all)
        c1 = d6_ext1[0]
        print(f"  Testing +2 cosets ({c1} + c2 from {len(good_list)} good cosets) -> k=132:", flush=True)
        d6_ext2 = []
        for c2 in good_list:
            if c2 == c1: continue
            cand = clist + [c1, c2]
            Gamma = [p for c in cand for p in cosets_11[c]]
            G_L, G_S, _ = extract_punctured_code(Gamma)
            if G_L is None: continue
            d_isd, _ = real_isd_dZ(G_S, G_L, trials=40, n_pairs=40, rng=rng, stop_at=5)
            if d_isd >= 6:
                d_ex, _, _ = exact_check_dZ_sym(Gamma, max_w=5, use_frob=False)
                print(f"    +2 ({c1},{c2}) -> [[892, 132, EXACT d_Z={d_ex}]] (ISD<={d_isd}, gamma<={math.log(892/132)/math.log(6):.4f})!", flush=True)
                if d_ex == ">=6": d6_ext2.append(c2)
                if len(d6_ext2) >= 5: break
        if d6_ext2:
            c2 = d6_ext2[0]
            print(f"  Testing +3 cosets ({c1},{c2},c3) -> k=143 ([[881, 143, >=6]], gamma<=1.015!):", flush=True)
            for c3 in good_list:
                if c3 in (c1, c2): continue
                cand = clist + [c1, c2, c3]
                Gamma = [p for c in cand for p in cosets_11[c]]
                G_L, G_S, _ = extract_punctured_code(Gamma)
                if G_L is None: continue
                d_isd, _ = real_isd_dZ(G_S, G_L, trials=50, n_pairs=45, rng=rng, stop_at=5)
                if d_isd >= 6:
                    d_ex, _, _ = exact_check_dZ_sym(Gamma, max_w=5, use_frob=False)
                    print(f"    *** +3 ({c1},{c2},{c3}) -> [[881, 143, EXACT d_Z={d_ex}]] (ISD<={d_isd}, gamma<={math.log(881/143)/math.log(6):.4f})! ***", flush=True)
