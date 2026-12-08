"""check_exact_d8.py — Exact Brouwer-Zimmermann (bz_f8.exe) certification for d_Z = 7, 8, 9, 10
on P2_F8_73to4_d7 (k=1..4), P2_F8_73to5_d6 (k=1..2), and N_ext=128 (BCH_d=8) + search for
higher BCH_d (9, 10, 11) ST3O parents!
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
from f8_core import exact_min_weight_diff, f8_nullspace, mitm_dZ
from cyclic_gen import build_cyclic_f8_matrix
from evolve_st3o_v2 import load_parent, repuncture


def bz_exact_dz(G1, G0, target=0, pmax=4, timeout=45):
    """Exact d_Z = min{ wt(z) : z in G0^perp, G1 z^T != 0 } using compiled bz_f8.exe!"""
    D_gen = f8_nullspace(G0)
    return exact_min_weight_diff(D_gen, H_exclude=G1, target=target, pmax=pmax, timeout=timeout)


def main():
    print("=== 1. EXACT BZ CERTIFICATION ON P2_73to4_d7 (k=1..4) & P2_73to5_d6 (k=1..2) ===", flush=True)
    for pname, ks in [("P2_F8_73to4_d7", [4, 3, 2, 1]), ("P2_F8_73to5_d6", [2, 1])]:
        Gt = load_parent("T2", pname)
        for kp in ks:
            g1, g0 = repuncture(Gt, list(range(kp)))
            t0 = time.time()
            # Quick mitm check up to 6 first
            m6 = mitm_dZ(g1, g0, wmax=6)
            if m6["found"]:
                print(f"  {pname} k={kp}: MITM exact dZ={m6['weight']} ({time.time()-t0:.2f}s)", flush=True)
                continue
            # BZ exact!
            res = bz_exact_dz(g1, g0, target=0, pmax=3, timeout=30)
            print(f"  {pname} k={kp} [[{g0.shape[1]},{kp}]] fp={3*Gt.shape[0]}: BZ U={res['U']} L={res['L']} status={res['status']} ({time.time()-t0:.2f}s)", flush=True)

    # Also check ALL saved d>=7 solutions in st3o_evolved_v2.json if present!
    v2p = os.path.join(T4_DIR, "st3o_evolved_v2.json")
    v2z = os.path.join(T4_DIR, "st3o_evolved_v2.npz")
    if os.path.exists(v2p) and os.path.exists(v2z):
        print("\n=== 2. EXACT BZ CHECK ON st3o_evolved_v2.json (d>=7 hits) ===", flush=True)
        d = json.load(open(v2p))
        z = np.load(v2z)
        for x in d:
            if isinstance(x["dZ"], str) or (isinstance(x["dZ"], int) and x["dZ"] >= 7):
                g1, g0 = z[x["id"] + "_G1"], z[x["id"] + "_G0"]
                t0 = time.time()
                res = bz_exact_dz(g1, g0, target=0, pmax=3, timeout=25)
                print(f"  {x['id']:44s} [[{x['n']},{x['k']}]] fp={x['fp']}: BZ U={res['U']} L={res['L']} status={res['status']} ({time.time()-t0:.2f}s)", flush=True)

    # 3. Check N_ext=128 (N=127, m=29, BCH_d=8) at k=1,2,3!
    print("\n=== 3. EXACT BZ CHECK ON N_ext=128 (m=29, BCH_d=8) ===", flush=True)
    cp = json.load(open(os.path.join(T4_DIR, "cyclic_st3o_parents.json")))
    c127 = [r for r in cp if r["N"] == 127 and r["delta"] == 8][0]
    C128 = build_cyclic_f8_matrix(127, c127["J"], mode="ext")
    for kp, P in [(1, [127]), (1, [0]), (2, [0, 127]), (3, [0, 1, 127])]:
        g1, g0 = repuncture(C128, P)
        t0 = time.time()
        res = bz_exact_dz(g1, g0, target=0, pmax=2, timeout=25)
        print(f"  N_ext=128 k={kp} P={P}: BZ U={res['U']} L={res['L']} status={res['status']} ({time.time()-t0:.2f}s)", flush=True)


if __name__ == "__main__":
    main()
