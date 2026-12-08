"""attack_waveD_rm_parents.py — Wave D: Maximum-dimension high-degree Reed-Muller / Projective
Reed-Muller ST3O parents on A^2(F_8) (n=64) and P^2(F_8) (n=73, deg_mod=3,4,5,6) + C puncture evolution!
"""
import os, sys, json, time, math
import numpy as np

T4_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(T4_DIR)
T1_DIR = os.path.join(ROOT_DIR, "track_1_cyclic_subfield")
T2_DIR = os.path.join(ROOT_DIR, "track_2_geom_kernel_cpsat")
sys.path.insert(0, T4_DIR)
sys.path.insert(0, T1_DIR)
sys.path.insert(0, T2_DIR)

from gf import F8, twisted_triples
from baselines import projective_points, eval_affine_monomials
from attack_p2_and_ovoids import eval_proj_monomials_fast
from mis import solve_mis
from ae_core import harvest_c
from evolve_st3o_v2 import unpuncture, repuncture, run_c_puncture, exact_certify
from cyclic_gen import build_cyclic_f8_matrix


def max_st3o_subset(V, must_include=None, time_limit=15):
    """Find MAXIMUM ST3O subset of rows of V (all T[a,b,c] == 0, including a=b=c even weight!)
    via exact CP-SAT MIS!"""
    N = len(V)
    T = twisted_triples(F8, V)
    single_ok = np.array([T[i, i, i] == 0 for i in range(N)], dtype=bool)
    idx = [i for i in range(N) if single_ok[i]]
    pairs = set()
    for ii, i in enumerate(idx):
        for jj in range(ii + 1, len(idx)):
            j = idx[jj]
            if T[i, i, j] or T[i, j, j] or T[i, j, i] or T[j, i, j] or T[j, i, i] or T[j, j, i]:
                pairs.add((i, j))
    triples = []
    for ii, i in enumerate(idx):
        for jj in range(ii + 1, len(idx)):
            j = idx[jj]
            if (i, j) in pairs: continue
            for kk in range(jj + 1, len(idx)):
                l = idx[kk]
                if (i, l) in pairs or (j, l) in pairs: continue
                if T[i, j, l] or T[i, l, j] or T[j, i, l] or T[j, l, i] or T[l, i, j] or T[l, j, i]:
                    triples.append((i, j, l))
    # Build forced singletons if must_include given
    from ortools.sat.python import cp_model
    model = cp_model.CpModel()
    x = [model.NewBoolVar(f"x{i}") for i in range(N)]
    for i in range(N):
        if not single_ok[i]:
            model.Add(x[i] == 0)
    if must_include:
        for i in must_include:
            if not single_ok[i]:
                return None
            model.Add(x[i] == 1)
    for (i, j) in pairs:
        model.Add(x[i] + x[j] <= 1)
    for (i, j, l) in triples:
        model.Add(x[i] + x[j] + x[l] <= 2)
    model.Maximize(sum(x))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_search_workers = 12
    st = solver.Solve(model)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    sel = [i for i in range(N) if solver.Value(x[i]) == 1]
    return V[sel], sel


def main():
    champions = []
    npz = {}
    parents = []

    print("=== 1. DISCOVER MAX HIGH-DEGREE RM / PRM ST3O PARENTS ON P^2(F_8) & A^2(F_8) ===", flush=True)
    # 1a. P^2(F_8) deg_mod = 5, 6 (with full degree-d boundary monomials forced!)
    p2 = projective_points(F8, 2)
    for deg in [5, 6]:
        exps, V = eval_proj_monomials_fast(F8, p2, deg_mod=deg)
        # First find ALL maximal ST3O monomial sets with maximum count of degree==deg monomials!
        T = twisted_triples(F8, V)
        low = [i for i, e in enumerate(exps) if sum(e) == deg and T[i, i, i] == 0]
        # Find max ST3O subset of low alone!
        res_low = max_st3o_subset(V[low], time_limit=15)
        if res_low is None:
            continue
        S_low, sel_low = res_low
        print(f"  P^2(F_8) deg={deg}: total_mon={len(V)}, even_low={len(low)}, max_ST3O_low={len(S_low)}", flush=True)
        # Now ALSO find max odd-weight logicals (T[i,i,i]=1) orthogonal to S_low and unpuncture!
        # Wait: find max ST3O subset of ALL V containing S_low (even-weight only), AND also test unpuncturing logicals!
        low_orig = [low[i] for i in sel_low]
        res_full = max_st3o_subset(V, must_include=low_orig, time_limit=15)
        if res_full is not None:
            G_st, sel_full = res_full
            assert not twisted_triples(F8, G_st).any()
            print(f"    -> full ST3O parent (N=73, m={len(G_st)}, fp={3*len(G_st)})", flush=True)
            parents.append((f"P2_deg{deg}_st3o_m{len(G_st)}", G_st))
        # Also find odd-weight monomials orthogonal to S_low (like Track 2 did for deg=5!) and unpuncture!
        from mis import mis_with_rank
        rest_idx = [i for i in range(len(V)) if i not in set(low_orig)]
        sel_log, info_log = mis_with_rank(F8, S_low, V[rest_idx], time_limit=20, verbose=False)
        if sel_log:
            G1_l = V[[rest_idx[i] for i in sel_log]]
            Gt = unpuncture(G1_l, S_low)
            assert not twisted_triples(F8, Gt).any()
            cert = exact_certify(G1_l, S_low, wmax=6)
            print(f"    -> logical-packed + unpunctured: orig [[73,{len(G1_l)}, dZ={cert.get('dZ')}]] => ST3O N={Gt.shape[1]}, m={Gt.shape[0]}, fp={3*Gt.shape[0]}", flush=True)
            parents.append((f"P2_deg{deg}_unp_N{Gt.shape[1]}_m{Gt.shape[0]}", Gt))

    # 1b. A^2(F_8) (n=64) high-degree RM ST3O parents!
    pts64, exps64, V64 = eval_affine_monomials(F8, 2)
    for D in [3, 4, 5]:
        low_idx = [i for i, (a, b) in enumerate(exps64) if a + b <= D]
        res_l = max_st3o_subset(V64[low_idx], time_limit=15)
        if res_l is None: continue
        S_l, sel_l = res_l
        orig_l = [low_idx[i] for i in sel_l]
        print(f"  A^2(F_8) deg<={D}: low={len(low_idx)}, max_ST3O_low={len(S_l)}", flush=True)
        rest_idx = [i for i in range(len(V64)) if i not in set(orig_l)]
        from mis import mis_with_rank
        sel_log, _ = mis_with_rank(F8, S_l, V64[rest_idx], time_limit=20, verbose=False)
        if sel_log:
            G1_l = V64[[rest_idx[i] for i in sel_log]]
            Gt = unpuncture(G1_l, S_l)
            assert not twisted_triples(F8, Gt).any()
            cert = exact_certify(G1_l, S_l, wmax=6)
            print(f"    -> orig [[64,{len(G1_l)}, dZ={cert.get('dZ')}]] => ST3O N={Gt.shape[1]}, m={Gt.shape[0]}, fp={3*Gt.shape[0]}", flush=True)
            parents.append((f"A2_deg{D}_unp_N{Gt.shape[1]}_m{Gt.shape[0]}", Gt))

    # 1c. Also add extCyc_N128_m29_bch8 for k=20,21 (d=3), k=14,15 (d=4), k=9,10 (d=5)!
    cyc_raw = json.load(open(os.path.join(T4_DIR, "cyclic_st3o_parents.json")))
    c127 = [r for r in cyc_raw if r["N"] == 127 and r["delta"] == 8][0]
    C128 = build_cyclic_f8_matrix(127, c127["J"], mode="ext")
    parents.append(("extCyc_N128_m29_bch8", C128))

    print(f"\n=== 2. EVOLUTIONARY PUNCTURE SWEEP ON {len(parents)} RM/PRM/BCH PARENTS ===", flush=True)
    for pname, Gt in parents:
        m, N = Gt.shape
        print(f"\n--- {pname} (N={N}, m={m}, fp={3*m}) ---", flush=True)
        if N > 100:
            tgts = [(21, 3, 250, 500), (20, 3, 250, 500), (15, 4, 250, 500), (14, 4, 250, 500), (10, 5, 100, 250)]
        else:
            # Sweep high-rate d=3, d=4, d=5, and check k=1..4 for d=7,8!
            tgts = []
            for k in [m - 3, m - 4]:
                if k >= 8: tgts.append((k, 3, 300, 600))
            for k in [m - 4, m - 5, m - 6]:
                if k >= 6: tgts.append((k, 4, 350, 700))
            for k in [m - 7, m - 8, m - 9]:
                if k >= 5: tgts.append((k, 5, 150, 350))
            for k in [1, 2, 3, 4, 5]:
                if k < m: tgts.append((k, 6, 60, 150))
            # dedup preserving order
            seen_t = set(); uniq = []
            for t in tgts:
                if (t[0], t[1]) not in seen_t:
                    seen_t.add((t[0], t[1])); uniq.append(t)
            tgts = uniq

        for k, d_tgt, reps, steps in tgts:
            t0 = time.time()
            best_E, best_P, sols = run_c_puncture(Gt, k, d_tgt, threads=12, restarts=reps, steps=steps,
                                                  seed=400 + k * 29 + d_tgt, max_zeros=6)
            dt = time.time() - t0
            cand_Ps = sols[:min(4, len(sols))] if sols else ([best_P] if best_P else [])
            best_cert = None; best_mats = None
            for P in cand_Ps:
                g1, g0 = repuncture(Gt, P)
                if g1 is None: continue
                cert = exact_certify(g1, g0, wmax=6)
                if cert["ok"]:
                    dv = cert["dZ"] if isinstance(cert["dZ"], int) else 7
                    cur_dv = (best_cert["dZ"] if isinstance(best_cert["dZ"], int) else 7) if best_cert else -1
                    if dv > cur_dv:
                        best_cert = cert; best_mats = (g1, g0, P)
            if best_cert:
                n = best_cert["n"]; dZ = best_cert["dZ"]; rate = best_cert["rate"]; fp = best_cert["fp"]; gam = best_cert["gamma"]
                gam_s = f"{gam:.4f}" if gam is not None else "N/A"
                dv = dZ if isinstance(dZ, int) else 7
                flag = ""
                if (dv == 3 and rate > 0.2188) or (dv == 4 and rate > 0.1379) or \
                   (dv == 5 and rate > 0.0685) or (dv == 6 and rate > 0.0685) or (dv >= 7):
                    flag = "  <=== RECORD!!!"
                print(f"  k={k:2d} (d>={d_tgt}) E={best_E:5d} z={len(sols):2d} ({dt:4.1f}s) -> [[{n:3d},{k:2d}, dZ={str(dZ):2s}]] rate={rate:.4f} fp={fp:2d} gamma={gam_s}{flag}", flush=True)
                if dv >= d_tgt or flag:
                    cid = f"W4_{pname}_n{n}_k{k}_d{dZ}"
                    npz[cid + "_G1"] = best_mats[0]
                    npz[cid + "_G0"] = best_mats[1]
                    champions.append(dict(id=cid, parent=pname, P=best_mats[2], **best_cert))
                    np.savez(os.path.join(T4_DIR, "waveD_rm_champions.npz"), **npz)
                    with open(os.path.join(T4_DIR, "waveD_rm_champions.json"), "w") as f:
                        json.dump(champions, f, indent=2)

    print(f"\nWAVE D DONE! Saved {len(champions)} champions to waveD_rm_champions.json!", flush=True)


if __name__ == "__main__":
    main()
