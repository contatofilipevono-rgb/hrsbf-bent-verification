import numpy as np
from gf import F8
from mis import mis_with_rank
from verify import full_verify
from baselines import projective_points
from attack_p2_and_ovoids import eval_proj_monomials_fast

p2 = projective_points(F8, 2)
exps5, V5 = eval_proj_monomials_fast(F8, p2, deg_mod=5)
idx5 = {e: i for i, e in enumerate(exps5)}
low5 = [e for e in exps5 if sum(e) == 5 and 0 in e]
base12 = [e for e in low5 if e not in {(0, 2, 3), (0, 3, 2), (2, 0, 3)}]
best = None
for extra in base12:
    stabs = [e for e in base12 if e != extra]
    S = V5[[idx5[e] for e in stabs]]
    cand = [i for e, i in idx5.items() if e not in set(stabs)]
    sel, _ = mis_with_rank(F8, S, V5[cand], time_limit=10, verbose=False)
    if sel and len(sel) >= 4:
        G1 = V5[[cand[i] for i in sel]]
        res = full_verify(F8, G1, S, wmax=8)
        print(f"r=11 drop+{extra}: k={len(sel)}, dZ={res['dZ']}, fp={res['fp']}, gamma={res['gamma']:.4f}")
        if res["ok"] and res["dZ"] >= 7:
            best = (extra, G1, S, res)
if best:
    np.savez("p2_d7_r11.npz", G1=best[1], G0=best[2])
    print("Saved p2_d7_r11.npz!")
