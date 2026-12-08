"""attack_waveA_fast.py — Fast 60-second AlphaEvolve blitz across ALL new tr4 & ext_cyclic ST3O
parents + targeted d=5 pushes on P2_d6 (fp=45) and P2_d7 (fp=48)!"""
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

    jobs = [
        ("P2_d6_fp45", load_parent("T2", "P2_F8_73to5_d6"), [
            (6, 5, 160, 400),
            (7, 5, 200, 450),
        ]),
        ("P2_d7_fp48", load_parent("T2", "P2_F8_73to4_d7"), [
            (6, 5, 160, 400),
            (7, 5, 200, 450),
        ]),
    ]

    tr4_plan = [
        (35,  [(3, 3, 250, 500), (4, 3, 250, 500)]),
        (63,  [(6, 3, 300, 600), (5, 3, 200, 500), (4, 4, 250, 500)]),
        (77,  [(8, 3, 300, 600), (7, 3, 200, 500), (6, 4, 250, 500), (5, 4, 250, 500)]),
        (91,  [(10, 3, 300, 600), (9, 3, 250, 500), (8, 4, 300, 600), (7, 4, 250, 500)]),
        (105, [(14, 3, 300, 600), (13, 3, 300, 600), (12, 3, 250, 500),
               (10, 4, 300, 600), (9, 4, 250, 500), (6, 5, 120, 300)]),
        (119, [(14, 3, 250, 500), (11, 4, 250, 500), (10, 4, 250, 500)]),
        (133, [(16, 3, 250, 500), (15, 3, 250, 500), (12, 4, 250, 500), (11, 4, 250, 500), (7, 5, 120, 300)]),
    ]
    for N, tgts in tr4_plan:
        if N in tr4_list:
            M = build_cyclic_f8_matrix(N, tr4_list[N]["J"], mode="tr4")
            jobs.append((f"tr4_N{N}_L{M.shape[1]}_m{M.shape[0]}", M, tgts))

    cyc_plan = [
        (45,  [(10, 3, 300, 600), (9, 3, 300, 600), (8, 3, 250, 500), (7, 4, 300, 600), (6, 4, 250, 500)]),
        (85,  [(14, 3, 250, 500), (12, 4, 250, 500), (11, 4, 250, 500), (7, 5, 120, 300)]),
        (105, [(24, 3, 200, 450), (22, 3, 200, 450), (18, 4, 150, 350), (16, 4, 150, 350)]),
        (127, [(22, 3, 200, 450), (18, 4, 150, 350), (16, 4, 150, 350), (12, 5, 80, 200)]),
    ]
    for N, tgts in cyc_plan:
        if N in cyc_best:
            M = build_cyclic_f8_matrix(N, cyc_best[N]["J"], mode="ext")
            jobs.append((f"extCyc_N{N+1}_m{M.shape[0]}_bch{cyc_best[N]['delta']}", M, tgts))

    champions = []
    npz_data = {}
    t_start = time.time()

    for pname, Gt, targets in jobs:
        m, N = Gt.shape
        print(f"\n=== {pname} (N={N}, m={m}, fp={3*m}) ===", flush=True)
        for k, d_tgt, reps, steps in targets:
            if k >= m: continue
            t0 = time.time()
            best_E, best_P, sols = run_c_puncture(Gt, k, d_tgt, threads=12, restarts=reps, steps=steps,
                                                  seed=900 + k * 41 + d_tgt, max_zeros=6)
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

    print(f"\nWAVE A FAST DONE in {time.time()-t_start:.1f}s! Saved {len(champions)} champions!", flush=True)


if __name__ == "__main__":
    main()
