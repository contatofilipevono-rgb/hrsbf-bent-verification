"""Attack A^2(F_8) (n=64) and P^2(F_8) (n=73) across d=3, 4, 5, 6 using CP-SAT MIS."""
import numpy as np
from gf import F8
from mis import mis_with_rank, forbidden_structure
from verify import full_verify
from baselines import eval_affine_monomials, projective_points, eval_projective_monomials


def attack_a2_d3():
    print("\n================ 1. A^2(F_8) (n=64), d=3, G_0={1,x,y} ================")
    pts, exps, V = eval_affine_monomials(F8, 2)
    idx_map = {e: i for i, e in enumerate(exps)}
    stab_e = [(0, 0), (1, 0), (0, 1)]
    S = V[[idx_map[e] for e in stab_e]]
    cand = [i for e, i in idx_map.items() if e not in set(stab_e)]
    sel, info = mis_with_rank(F8, S, V[cand], time_limit=60)
    print("  MIS info:", info)
    if sel is not None:
        G1 = V[[cand[i] for i in sel]]
        res = full_verify(F8, G1, S, wmax=5)
        print("  Result:", res)
        print("  exps:", [exps[cand[i]] for i in sel])
        return G1, S, res
    return None


def attack_p2_deg(deg_mod, stab_exps, name, time_limit=60, wmax=6):
    print(f"\n================ {name} (P^2(F_8), n=73, deg={deg_mod} mod 7) ================")
    p2 = projective_points(F8, 2)
    exps, V = eval_projective_monomials(F8, p2, deg_mod=deg_mod)
    idx_map = {e: i for i, e in enumerate(exps)}
    missing = [e for e in stab_exps if e not in idx_map]
    if missing:
        print("  Missing stab exps:", missing)
        return None
    S = V[[idx_map[e] for e in stab_exps]]
    cand = [i for e, i in idx_map.items() if e not in set(stab_exps)]
    sel, info = mis_with_rank(F8, S, V[cand], time_limit=time_limit)
    print("  MIS info:", info)
    if sel is not None:
        G1 = V[[cand[i] for i in sel]]
        res = full_verify(F8, G1, S, wmax=wmax)
        print("  Result:", res)
        print("  exps:", [exps[cand[i]] for i in sel])
        return G1, S, res
    return None


def attack_p2_d5_search():
    """Search degree-3 / degree-4 stabilizer subsets on P^2(F_8) for d_Z >= 5!
    In P^2(F_8), all degree-3 monomials have 10 monomials:
      X^3, Y^3, Z^3, X^2Y, X^2Z, Y^2X, Y^2Z, Z^2X, Z^2Y, XYZ.
    Only XYZ has odd weight (49)! The other 9 all have even weight (64 or 56)!
    Wait: check if ALL 9 two-var/one-var cubic monomials are mutually twisted 3-orthogonal!
    Wait: (X^2 Y)^4 (Y^2 Z)^2 (Z^2 X) = X^9 Y^8 Z^4 (not all 0 mod 7).
    What about (X^2 Y)^4 (Y^2 Z)^2 (X Z^2)? Let's check directly!"""
    print("\n================ P^2(F_8) degree-3 and degree-4 stabilizer exploration ================")
    p2 = projective_points(F8, 2)
    for deg in (3, 4, 5):
        exps, V = eval_projective_monomials(F8, p2, deg_mod=deg)
        idx_map = {e: i for i, e in enumerate(exps)}
        low = [e for e in exps if sum(e) == deg]
        # Even-weight ones (at least one 0 exponent)
        low_even = [e for e in low if 0 in e]
        S_all = V[[idx_map[e] for e in low_even]]
        from gf import twisted_triples
        T = twisted_triples(F8, S_all)
        nz = int(np.count_nonzero(T))
        print(f"  deg={deg}: total low={len(low)}, even-wt low={len(low_even)}, T_nz={nz}")
        if nz == 0:
            # Test d_Z of S_all directly using a dummy logical or check MIS!
            cand = [i for e, i in idx_map.items() if e not in set(low_even)]
            sel, info = mis_with_rank(F8, S_all, V[cand], time_limit=60)
            print(f"    MIS for all {len(low_even)} even-wt deg-{deg} stabs:", info)
            if sel is not None and len(sel) > 0:
                G1 = V[[cand[i] for i in sel]]
                res = full_verify(F8, G1, S_all, wmax=7)
                print("    Result:", res)
        else:
            # Find which triples violate in low_even
            bad_triples = []
            for a in range(len(low_even)):
                for b in range(len(low_even)):
                    for c in range(len(low_even)):
                        if T[a, b, c]:
                            bad_triples.append((low_even[a], low_even[b], low_even[c]))
            print(f"    sample bad triples ({len(bad_triples)} total):", bad_triples[:4])


if __name__ == "__main__":
    attack_a2_d3()
    attack_p2_deg(1, [(1, 0, 0), (0, 1, 0), (0, 0, 1)], "2. P^2(F_8) d=3, G_0={X,Y,Z}", time_limit=60, wmax=5)
    attack_p2_deg(2, [(2, 0, 0), (0, 2, 0), (0, 0, 2), (1, 1, 0), (1, 0, 1), (0, 1, 1)],
                  "3. P^2(F_8) d=4, G_0=all 6 deg-2", time_limit=60, wmax=6)
    attack_p2_d5_search()
