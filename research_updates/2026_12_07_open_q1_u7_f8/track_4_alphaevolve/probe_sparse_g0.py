"""probe_sparse_g0.py — Discover minimum-weight valid logicals in K_lin(G_0) for d=4, 5, 6 geometries!"""
import os, sys, json, time
import numpy as np

T4_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, T4_DIR)
from ae_core import harvest_c, extend_with_cpsat, full_verify, F8, T2_DIR, T1_DIR, normalize_rows
from baselines import projective_points, eval_affine_monomials
from attack_p2_and_ovoids import eval_proj_monomials_fast

def scan_g0(name, G0, wt_caps, wmax=6):
    print(f"\n=== SPARSE HARVEST ON {name} (n={G0.shape[1]}, r={len(G0)}) ===", flush=True)
    all_found = []
    for cap in wt_caps:
        t0 = time.time()
        ext, dimk, exh = harvest_c(G0, threads=12, max_sol=400, sa_restarts=12000, sa_steps=4000,
                                   want_even=0, max_wt=cap, seed=100 + cap)
        dt = time.time() - t0
        if len(ext) > 0:
            wts = np.count_nonzero(ext, axis=1)
            print(f"  cap={cap:2d}: dimK={dimk} found={len(ext):3d} min_wt={int(wts.min()):2d} med_wt={int(np.median(wts)):2d} ({dt:.2f}s)", flush=True)
            all_found.append(ext)
        else:
            print(f"  cap={cap:2d}: dimK={dimk} found=  0 ({dt:.2f}s)", flush=True)
    if all_found:
        pool = normalize_rows(np.vstack(all_found))
        wts = np.count_nonzero(pool, axis=1)
        order = np.argsort(wts)
        print(f"  TOTAL UNIQUE: {len(pool)}, top-15 lowest weights: {wts[order[:15]].tolist()}", flush=True)
        # Quick CP-SAT MIS on lowest-weight 250!
        cand = extend_with_cpsat(np.zeros((0, G0.shape[1]), dtype=np.uint8), G0, pool[order[:250]], time_limit=25)
        if len(cand) > 0:
            res = full_verify(F8, cand, G0, wmax=wmax)
            print(f"  >>> QUICK MIS PACKING: {G0.shape[1]}->{len(cand)} (dZ={res['dZ']}, rate={res['rate']:.4f}, fp={res['fp']}, gamma={res['gamma']:.4f}, ok={res['ok']})", flush=True)
        return pool
    return np.zeros((0, G0.shape[1]), dtype=np.uint8)

def main():
    ov = np.load(os.path.join(T2_DIR, "lns_best_ovoids.npz"))
    r1 = np.load(os.path.join(T2_DIR, "lns_best_round1.npz"))

    # 1. Q^-(3,8) d=4 (n=65, r=4)
    p_qm = scan_g0("Q^-(3,8)_d4", ov["qm_d4_G0"], [15, 19, 25, 35, 0], wmax=5)
    # 2. Tits ovoid d=4 (n=65, r=4)
    p_tits = scan_g0("Tits_d4", ov["tits_d4_G0"], [15, 19, 25, 35, 0], wmax=5)
    # 3. A^2(F_8) d=4 (n=64, r=5)
    p_a2 = scan_g0("A^2(F_8)_d4", r1["a2_d4_G0"], [15, 19, 25, 35, 0], wmax=5)
    # 4. P^2(F_8) deg=2 d=4 (n=73, r=6)
    p2 = projective_points(F8, 2)
    exps2, V2 = eval_proj_monomials_fast(F8, p2, deg_mod=2)
    idx2 = {e: i for i, e in enumerate(exps2)}
    S_p2_d4 = V2[[idx2[e] for e in exps2 if sum(e) == 2]]
    p_p2d4 = scan_g0("P^2(F_8)_deg2_d4", S_p2_d4, [15, 19, 25, 35, 0], wmax=5)
    # 5. Track 1 ext_N65 (n=59, r=6, d=4)
    with open(os.path.join(T1_DIR, "cyclic_puncture_results.json")) as f:
        cj = json.load(f)
    sub59 = [x for x in cj if x.get("d_Z_exact") == 4 and x["n"] == 59]
    sub59.sort(key=lambda x: -x["k"])
    S_59 = np.array(sub59[0]["G0"], dtype=np.uint8)
    p_59 = scan_g0("T1_extN65_n59_d4", S_59, [15, 21, 31, 0], wmax=5)
    # 6. P^2(F_8) d=5 (n=73, r=8) and d=6 (n=73, r=10)
    p_p2d5 = scan_g0("P^2(F_8)_d5", ov["p2_d5_G0"], [25, 35, 0], wmax=6)
    p_p2d6 = scan_g0("P^2(F_8)_d6", r1["p2_d6_G0"], [35, 0], wmax=7)

    np.savez(os.path.join(T4_DIR, "sparse_g0_pools.npz"),
             qm_d4=p_qm, tits_d4=p_tits, a2_d4=p_a2, p2_d4=p_p2d4, t1_59=p_59, p2_d5=p_p2d5, p2_d6=p_p2d6)

if __name__ == "__main__":
    main()
