"""attack_waveA_tr4_and_d56.py — Wave A AlphaEvolve sweep across ALL newly discovered
tr4 (L=20..76) and ext_cyclic (N_ext=46, 86, 106, 128) ST3O parents + targeted d=4,5,6 pushes
on P2_F8_73to4_d7 and P2_F8_73to5_d6!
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
from cyclic_gen import build_cyclic_f8_matrix
from evolve_st3o_v2 import load_parent, repuncture, run_c_puncture, exact_certify

def main():
    tr4_list = {r["N"]: r for r in json.load(open(os.path.join(T4_DIR, "tr4_st3o_parents.json")))}
    cyc_raw = json.load(open(os.path.join(T4_DIR, "cyclic_st3o_parents.json")))
    cyc_best = {}
    for r in cyc_raw:
        if r["N"] not in cyc_best or r["delta"] > cyc_best[r["N"]]["delta"]:
            cyc_best[r["N"]] = r

    # Build (parent_label, G_st3o, list of (k, d_tgt, restarts, steps))
    jobs = []

    # 1. Targeted d=4, 5, 6 pushes on P2_F8_73to5_d6 (fp=45) and P2_F8_73to4_d7 (fp=48)
    jobs.append(("P2_d6_fp45", load_parent("T2", "P2_F8_73to5_d6"), [
        (10, 4, 2400, 3000),  # had E=17 -> push to [[68,10,4]] fp=45!
        (7,  5, 1000, 1500),  # had E=15 -> push to [[71,7,5]] fp=45!
        (6,  5,  400,  800),  # get clean [[72,6,5]] fp=45!
    ]))
    jobs.append(("P2_d7_fp48", load_parent("T2", "P2_F8_73to4_d7"), [
        (7,  5,  800, 1200),  # push to [[70,7,5]] fp=48!
        (6,  5,  400,  800),  # push to [[71,6,5]] fp=48 (and check if any hits d=6)!
    ]))

    # 2. Brand-new tr4 ST3O parents (L=20, 36, 44, 52, 60, 68, 76)!
    tr4_plan = [
        (35,  [(3, 3, 800, 1200), (4, 3, 800, 1200)]),
        (63,  [(6, 3, 1000, 1500), (5, 3, 600, 1000), (4, 4, 800, 1500)]),
        (77,  [(8, 3, 1000, 1500), (7, 3, 600, 1000), (5, 4, 800, 1500), (6, 4, 800, 1500)]),
        (91,  [(10, 3, 1000, 1500), (9, 3, 800, 1500), (8, 4, 1000, 1500), (7, 4, 800, 1500), (5, 5, 400, 700)]),
        (105, [(14, 3, 1000, 1500), (13, 3, 1000, 1500), (12, 3, 800, 1500),
               (11, 4, 1000, 1500), (10, 4, 1000, 1500), (9, 4, 800, 1500), (7, 5, 400, 700), (6, 5, 400, 700)]),
        (119, [(14, 3, 800, 1500), (13, 3, 800, 1500), (11, 4, 800, 1500), (10, 4, 800, 1500), (7, 5, 400, 700)]),
        (133, [(16, 3, 800, 1500), (15, 3, 800, 1500), (12, 4, 800, 1500), (11, 4, 800, 1500), (8, 5, 400, 700), (7, 5, 400, 700)]),
    ]
    for N, tgts in tr4_plan:
        if N in tr4_list:
            M = build_cyclic_f8_matrix(N, tr4_list[N]["J"], mode="tr4")
            assert not twisted_triples(F8, M).any()
            jobs.append((f"tr4_N{N}_L{M.shape[1]}_m{M.shape[0]}", M, tgts))

    # 3. Brand-new ext_cyclic ST3O parents (N_ext=46, 86, 106, 128)!
    cyc_plan = [
        (45,  [(10, 3, 1000, 1500), (9, 3, 1000, 1500), (8, 3, 800, 1200), (7, 4, 1000, 1500), (6, 4, 800, 1200)]),
        (85,  [(14, 3, 800, 1500), (13, 3, 800, 1500), (12, 4, 800, 1500), (11, 4, 800, 1500), (10, 4, 600, 1200), (8, 5, 400, 700), (7, 5, 400, 700)]),
        (105, [(24, 3, 600, 1200), (22, 3, 600, 1200), (20, 3, 600, 1200), (18, 4, 400, 800), (16, 4, 400, 800)]),
        (127, [(22, 3, 500, 1000), (20, 3, 500, 1000), (18, 4, 400, 800), (16, 4, 400, 800), (12, 5, 250, 500), (10, 5, 250, 500)]),
    ]
    for N, tgts in cyc_plan:
        if N in cyc_best:
            M = build_cyclic_f8_matrix(N, cyc_best[N]["J"], mode="ext")
            assert not twisted_triples(F8, M).any()
            jobs.append((f"extCyc_N{N+1}_m{M.shape[0]}_bch{cyc_best[N]['delta']}", M, tgts))

    champions = []
    npz_data = {}

    for pname, Gt, targets in jobs:
        m, N = Gt.shape
        print(f"\n================ {pname} (N={N}, m={m}, fp={3*m}) ================", flush=True)
        for k, d_tgt, reps, steps in targets:
            if k >= m:
                continue
            t0 = time.time()
            best_E, best_P, sols = run_c_puncture(Gt, k, d_tgt, threads=12, restarts=reps, steps=steps,
                                                  seed=900 + k * 41 + d_tgt, max_zeros=12)
            dt = time.time() - t0
            cand_Ps = sols[:min(8, len(sols))] if sols else ([best_P] if best_P else [])
            best_cert = None
            best_mats = None
            for P in cand_Ps:
                g1, g0 = repuncture(Gt, P)
                if g1 is None: continue
                cert = exact_certify(g1, g0, wmax=6)
                if cert["ok"]:
                    dv = cert["dZ"] if isinstance(cert["dZ"], int) else 7
                    cur_dv = (best_cert["dZ"] if isinstance(best_cert["dZ"], int) else 7) if best_cert else -1
                    if dv > cur_dv:
                        best_cert = cert
                        best_mats = (g1, g0, P)
            if best_cert:
                n = best_cert["n"]; dZ = best_cert["dZ"]; rate = best_cert["rate"]; fp = best_cert["fp"]; gam = best_cert["gamma"]
                gam_s = f"{gam:.4f}" if gam is not None else "N/A"
                dv = dZ if isinstance(dZ, int) else 7
                flag = ""
                if (dv == 3 and ((n <= 40 and rate > 1/6) or rate > 0.2188)) or \
                   (dv == 4 and rate > 0.1379) or \
                   (dv == 5 and rate > 0.0685) or \
                   (dv == 6 and rate > 0.0685) or \
                   (dv >= 7):
                    flag = "  <=== RECORD!!!"
                print(f"  k={k:2d} (d>={d_tgt}) E={best_E:5d} z={len(sols):2d} ({dt:4.1f}s) -> [[{n:3d},{k:2d}, dZ={str(dZ):2s}]] rate={rate:.4f} fp={fp:2d} gamma={gam_s}{flag}", flush=True)
                if dv >= d_tgt or flag:
                    cid = f"W2_{pname}_n{n}_k{k}_d{dZ}"
                    npz_data[cid + "_G1"] = best_mats[0]
                    npz_data[cid + "_G0"] = best_mats[1]
                    champions.append(dict(
                        id=cid, parent=pname, P=best_mats[2],
                        n=n, k=k, r=best_cert["r"], m=best_cert["m"], fp=fp,
                        rate=rate, dZ=dZ, gamma=gam, witness=best_cert["witness"]
                    ))
                    np.savez(os.path.join(T4_DIR, "waveA_champions.npz"), **npz_data)
                    with open(os.path.join(T4_DIR, "waveA_champions.json"), "w") as f:
                        json.dump(champions, f, indent=2)

    print(f"\nWAVE A DONE! Saved {len(champions)} champions to waveA_champions.json/.npz!", flush=True)


if __name__ == "__main__":
    main()
