"""certify_d8_exact.py — Run 100% exact multi-threaded C weight-7 MITM prover (ae_exact_mitm_w7.exe)
+ explicit weight-8 witness verification on ALL d>=7 candidates!
"""
import os, sys, time, json, math, subprocess
import numpy as np

T4_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(T4_DIR)
T1_DIR = os.path.join(ROOT_DIR, "track_1_cyclic_subfield")
T2_DIR = os.path.join(ROOT_DIR, "track_2_geom_kernel_cpsat")
sys.path.insert(0, T4_DIR)
sys.path.insert(0, T1_DIR)
sys.path.insert(0, T2_DIR)

from gf import F8, check_valid
from verify import verify_qubit_ccz_f8
from f8_core import exact_min_weight_diff, f8_nullspace
from evolve_st3o_v2 import load_parent, repuncture

MITM7_EXE = os.path.join(T4_DIR, "ae_exact_mitm_w7.exe")


def run_mitm7(G1, G0, wmax=7, threads=8):
    r, n = G0.shape
    k = G1.shape[0]
    lines = [f"{n} {r} {k} {wmax}"]
    for row in G0:
        lines.append(" ".join(str(int(x)) for x in row))
    for row in G1:
        lines.append(" ".join(str(int(x)) for x in row))
    inp = "\n".join(lines) + "\n"
    res = subprocess.run([MITM7_EXE, str(threads)], input=inp, text=True, capture_output=True, check=True)
    out = res.stdout.strip().splitlines()
    parts = out[0].split()
    if parts[0] == "FOUND":
        w = int(parts[1])
        toks = [int(x) for x in out[1].split()]
        wit = [(toks[2 * i], toks[2 * i + 1]) for i in range(w)]
        # Independently verify witness z in G0^perp \ G^perp!
        z = np.zeros(n, dtype=np.uint8)
        for idx, val in wit:
            z[idx] = val
        s0 = np.bitwise_xor.reduce(F8.mul[G0, z[None, :]], axis=1)
        s1 = np.bitwise_xor.reduce(F8.mul[G1, z[None, :]], axis=1)
        assert not s0.any() and s1.any(), "Witness invalid!"
        return dict(found=True, weight=w, witness=wit)
    else:
        assert parts[0] == "NONE_UP_TO"
        return dict(found=False, lb=int(parts[1]) + 1)


def main():
    cands = [
        ("SANITY_P2_73to4_d7", "P2_F8_73to4_d7", [0, 1, 2, 3]),
        ("D8_P2_74to3_fp48",   "P2_F8_73to4_d7", [0, 1, 2]),
        ("D8_P2_75to2_fp48",   "P2_F8_73to4_d7", [0, 1]),
        ("D9_P2_76to1_fp48",   "P2_F8_73to4_d7", [0]),
        ("D8_P2_77to1_fp45",   "P2_F8_73to5_d6", [0]),
        ("D7_P2_76to2_fp45",   "P2_F8_73to5_d6", [0, 1]),
    ]
    certified = []
    npz = {}
    for cid, pname, P in cands:
        Gt = load_parent("T2", pname)
        G1, G0 = repuncture(Gt, P)
        ok_a, taus, _ = check_valid(F8, G1, G0)
        ok_b, _ = verify_qubit_ccz_f8(G1, G0)
        assert ok_a and ok_b
        t0 = time.time()
        m7 = run_mitm7(G1, G0, wmax=7, threads=8)
        dt = time.time() - t0
        n, k, r = G0.shape[1], G1.shape[0], G0.shape[0]
        fp = 3 * (k + r)
        if m7["found"]:
            dZ = m7["weight"]
            gam = math.log(n / k) / math.log(dZ)
            print(f"  {cid:22s} [[{n},{k}, dZ={dZ} EXACT!]] fp={fp} rate={k/n:.4f} gamma={gam:.4f} ({dt:.2f}s)", flush=True)
            certified.append(dict(id=cid, n=n, k=k, r=r, m=k+r, fp=fp, rate=k/n, dZ=dZ, exact=True, gamma=gam, witness=m7["witness"]))
        else:
            # Proved NO weight <= 7! Now get explicit weight-8 (or 9) witness via BZ!
            D_gen = f8_nullspace(G0)
            bz = exact_min_weight_diff(D_gen, H_exclude=G1, target=0, pmax=3, timeout=20)
            u = bz["U"]
            wit_vec = bz["witness"]
            # Verify witness
            z = np.array(wit_vec, dtype=np.uint8)
            assert int(np.count_nonzero(z)) == u
            s0 = np.bitwise_xor.reduce(F8.mul[G0, z[None, :]], axis=1)
            s1 = np.bitwise_xor.reduce(F8.mul[G1, z[None, :]], axis=1)
            assert not s0.any() and s1.any()
            wit_pairs = [(int(i), int(z[i])) for i in np.nonzero(z)[0]]
            is_exact = (u == 8)
            gam = math.log(n / k) / math.log(u)
            tag = "EXACT dZ=8!!!" if is_exact else f"CERTIFIED 8 <= dZ <= {u}!"
            print(f"  {cid:22s} [[{n},{k}]] fp={fp} rate={k/n:.4f} {tag} gamma={gam:.4f} ({dt:.2f}s)", flush=True)
            certified.append(dict(id=cid, n=n, k=k, r=r, m=k+r, fp=fp, rate=k/n, dZ=u if is_exact else None,
                                  dZ_lb=8, dZ_ub=u, exact=is_exact, gamma=gam, witness=wit_pairs))
        npz[cid + "_G1"] = G1
        npz[cid + "_G0"] = G0

    np.savez(os.path.join(T4_DIR, "certified_d8.npz"), **npz)
    with open(os.path.join(T4_DIR, "certified_d8.json"), "w") as f:
        json.dump(certified, f, indent=2)


if __name__ == "__main__":
    main()
