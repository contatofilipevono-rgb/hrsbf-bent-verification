"""gen0_probe.py — Generation 0 compiled C bit-sliced kernel probe on ALL Track 1 & Track 2 seeds + P^2 deg=2."""
import os
import sys
import json
import time
import numpy as np

T4_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, T4_DIR)
from ae_core import harvest_c, extend_with_cpsat, full_verify, F8, T2_DIR, T1_DIR
from baselines import projective_points
from attack_p2_and_ovoids import eval_proj_monomials_fast
from mis import mis_with_rank

saved = {}

def probe(name, G1, G0, wmax=7, restarts=10000, steps=4000):
    t0 = time.time()
    M = np.vstack([G1, G0])
    ext, dimk, exh = harvest_c(M, threads=12, max_sol=400, sa_restarts=restarts, sa_steps=steps, seed=42)
    dt = time.time() - t0
    msg = f"{name:24s} n={G0.shape[1]:2d} k={len(G1):2d} r={len(G0):2d} | dimK={dimk:2d} exh={int(exh)} found={len(ext):3d} ({dt:.2f}s)"
    if len(ext) > 0:
        cand = extend_with_cpsat(G1, G0, ext, time_limit=15)
        if len(cand) > len(G1):
            res = full_verify(F8, cand, G0, wmax=wmax)
            dZ = res.get("dZ")
            rate = res.get("rate", 0.0)
            fp = res.get("fp")
            gam = res.get("gamma") or 0.0
            ok = res.get("ok")
            msg += f"  ==> EXTENDED {len(G1)}->{len(cand)}! dZ={dZ} rate={rate:.4f} fp={fp} gamma={gam:.4f} ok={ok}"
            if ok:
                saved[name + "_G1"] = cand
                saved[name + "_G0"] = G0
    print(msg, flush=True)


def main():
    d3 = np.load(os.path.join(T2_DIR, "d3_champions.npz"))
    ov = np.load(os.path.join(T2_DIR, "lns_best_ovoids.npz"))
    r1 = np.load(os.path.join(T2_DIR, "lns_best_round1.npz"))

    probe("T2_p2_d3", d3["p2_G1"], d3["p2_G0"], wmax=5)
    probe("T2_a2_d3", d3["a2_G1"], d3["a2_G0"], wmax=5)
    probe("T2_qm_d4", ov["qm_d4_G1"], ov["qm_d4_G0"], wmax=5)
    probe("T2_tits_d4", ov["tits_d4_G1"], ov["tits_d4_G0"], wmax=5)
    probe("T2_a2_d4", r1["a2_d4_G1"], r1["a2_d4_G0"], wmax=5)
    probe("T2_p2_d5", ov["p2_d5_G1"], ov["p2_d5_G0"], wmax=6)
    probe("T2_p2_d6", r1["p2_d6_G1"], r1["p2_d6_G0"], wmax=7)
    probe("T2_qm_d5", ov["qm_d5_G1"], ov["qm_d5_G0"], wmax=6)

    with open(os.path.join(T1_DIR, "cyclic_puncture_results.json")) as f:
        cj = json.load(f)
    for d, tgt_n in [(4, 59), (4, 67), (4, 112), (5, 62), (5, 70), (6, 71), (3, 57), (3, 109)]:
        sub = [x for x in cj if x.get("d_Z_exact") == d and x["n"] == tgt_n]
        sub.sort(key=lambda x: -x["k"])
        if sub:
            x = sub[0]
            G1 = np.array(x["G1"], dtype=np.uint8)
            G0 = np.array(x["G0"], dtype=np.uint8)
            probe(f"T1_d{d}_n{x['n']}_k{x['k']}", G1, G0, wmax=d + 1)

    p2 = projective_points(F8, 2)
    exps2, V2 = eval_proj_monomials_fast(F8, p2, deg_mod=2)
    idx2 = {e: i for i, e in enumerate(exps2)}
    low2 = [e for e in exps2 if sum(e) == 2]
    S2 = V2[[idx2[e] for e in low2]]
    cand = [i for e, i in idx2.items() if e not in set(low2)]
    sel, _ = mis_with_rank(F8, S2, V2[cand], time_limit=15, verbose=False)
    G1_p2d4 = V2[[cand[i] for i in sel]]
    probe("NEW_p2_deg2_d4", G1_p2d4, S2, wmax=5, restarts=15000, steps=5000)

    if saved:
        np.savez(os.path.join(T4_DIR, "gen0_extensions.npz"), **saved)
        print("Saved gen0_extensions.npz with keys:", list(saved.keys()))


if __name__ == "__main__":
    main()
