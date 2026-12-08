"""evolve_st3o_v2.py — Run 20x-faster v2 ae_puncture_evolve.exe across top ST3O parents
covering EVERY k from d=3 up to d=8/9, saving all verified champions immediately!
"""
import os, sys, json, time, math, subprocess
import numpy as np

T4_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(T4_DIR)
T1_DIR = os.path.join(ROOT_DIR, "track_1_cyclic_subfield")
T2_DIR = os.path.join(ROOT_DIR, "track_2_geom_kernel_cpsat")
sys.path.insert(0, T4_DIR)
sys.path.insert(0, T1_DIR)
sys.path.insert(0, T2_DIR)

from gf import F8, check_valid, twisted_triples
from verify import verify_qubit_ccz_f8
from f8_core import mitm_dZ

PUNC_EXE = os.path.join(T4_DIR, "ae_puncture_evolve.exe")


def unpuncture(G1, G0):
    G1 = np.asarray(G1, dtype=np.uint8)
    G0 = np.asarray(G0, dtype=np.uint8)
    k, n = G1.shape
    r = G0.shape[0]
    G = np.zeros((k + r, k + n), dtype=np.uint8)
    for i in range(k):
        G[i, i] = 1
    G[:k, k:] = G1
    G[k:, k:] = G0
    return G


def repuncture(G_st3o, P):
    m, N = G_st3o.shape
    P = list(P)
    k = len(P)
    Pset = set(P)
    rest = [j for j in range(N) if j not in Pset]
    M = np.hstack([G_st3o[:, P], G_st3o[:, rest]]).copy()
    for c in range(k):
        nz = np.nonzero(M[c:, c])[0]
        if len(nz) == 0:
            return None, None
        p = c + int(nz[0])
        if p != c:
            M[[c, p]] = M[[p, c]]
        M[c] = F8.mul[F8.inv[int(M[c, c])], M[c]]
        for i in range(m):
            if i != c and M[i, c]:
                M[i] ^= F8.mul[int(M[i, c]), M[c]]
    return M[:k, k:], M[k:, k:]


def run_c_puncture(G_st3o, k, d_target, threads=12, restarts=600, steps=1500, seed=42, max_zeros=12):
    m, N = G_st3o.shape
    lines = [f"{m} {N}"]
    for row in G_st3o:
        lines.append(" ".join(str(int(x)) for x in row))
    inp = "\n".join(lines) + "\n"
    cmd = [PUNC_EXE, str(k), str(d_target), str(threads), str(restarts), str(steps), str(seed), str(max_zeros)]
    res = subprocess.run(cmd, input=inp, text=True, capture_output=True, check=True)
    best_E = 10**9
    best_P = None
    sols = []
    for ln in res.stdout.strip().splitlines():
        parts = ln.split()
        if parts[0] == "BEST_ENERGY":
            best_E = int(parts[1])
        elif parts[0] == "P":
            best_P = [int(x) for x in parts[1:]]
        elif parts[0] == "SOL":
            sols.append([int(x) for x in parts[1:]])
    return best_E, best_P, sols


def exact_certify(G1, G0, wmax=8):
    ok_a, taus, msg_a = check_valid(F8, G1, G0)
    if not ok_a:
        return dict(ok=False, stage="alg", msg=msg_a)
    ok_b, msg_b = verify_qubit_ccz_f8(G1, G0)
    if not ok_b:
        return dict(ok=False, stage="bin", msg=msg_b)
    mitm = mitm_dZ(G1, G0, wmax=wmax)
    dZ = mitm["weight"] if mitm["found"] else f">{wmax}"
    k, n = G1.shape
    r = G0.shape[0]
    m = k + r
    gamma = math.log(n / k) / math.log(dZ) if isinstance(dZ, int) and dZ > 1 else None
    return dict(ok=True, n=n, k=k, r=r, m=m, fp=3 * m, rate=k / n, dZ=dZ,
                gamma=gamma, witness=mitm["witness"], lb=mitm["lower_bound"])


def load_parent(tag, name):
    fn = os.path.join(T1_DIR, "champions_cyclic_subfield.json") if tag == "T1" else os.path.join(T2_DIR, "champions_geom_cpsat.json")
    d = json.load(open(fn))
    items = d["champions"] if isinstance(d, dict) and "champions" in d else d
    for x in items:
        if x.get("name", x.get("id", "")) == name:
            G1 = np.array(x["G1"] if "G1" in x else x["G_1"], dtype=np.uint8)
            G0 = np.array(x["G0"] if "G0" in x else x["G_0"], dtype=np.uint8)
            Gt = unpuncture(G1, G0)
            assert not twisted_triples(F8, Gt).any()
            return Gt
    raise KeyError(f"Not found: {tag}:{name}")


def main():
    jobs = [
        # 1. P2_F8_73to4_d7 (N=77, m=16, fp=48) — ALREADY GAVE [[66,11,4]]! Sweep EVERY k=1..15!
        ("T2", "P2_F8_73to4_d7", [
            (15, 3, 1200, 2000, 4, 8),
            (14, 3, 1200, 2000, 4, 8),
            (13, 3, 1200, 2000, 4, 8),
            (12, 4, 1500, 2500, 5, 8),
            (11, 4,  800, 1500, 5, 8),
            (10, 4,  400, 1000, 5, 8),
            (9,  5,  400,  800, 6, 8),
            (8,  5,  600, 1200, 6, 8),
            (7,  5,  600, 1200, 6, 8),
            (6,  6,  400,  800, 7, 12),
            (5,  6,  400,  800, 8, 12),
            (4,  6,  200,  500, 8, 12),
            (3,  6,  200,  500, 9, 16),
            (2,  6,  200,  400, 9, 16),
            (1,  6,  100,  200, 9, 16),
        ]),
        # 2. P2_F8_73to5_d6 (N=78, m=15, fp=45) — lower fp=45!
        ("T2", "P2_F8_73to5_d6", [
            (14, 3, 1200, 2000, 4, 8),
            (13, 3, 1200, 2000, 4, 8),
            (11, 4, 1200, 2000, 5, 8),
            (10, 4,  800, 1500, 5, 8),
            (9,  4,  600, 1200, 5, 8),
            (8,  5,  500, 1000, 6, 8),
            (7,  5,  500, 1000, 6, 8),
            (6,  6,  400,  800, 7, 12),
            (5,  6,  300,  600, 8, 12),
            (3,  6,  200,  400, 8, 12),
            (1,  6,  100,  200, 9, 16),
        ]),
        # 3. ext_cyclic_N73_m13 (N=74, m=13, fp=39) — ultra-low fp=39!
        ("T1", "ext_cyclic_N73_m13_v1_d7", [
            (9,  4, 1000, 2000, 5, 8),
            (8,  4,  800, 1500, 5, 8),
            (6,  5,  500, 1000, 6, 8),
            (5,  5,  500, 1000, 6, 8),
            (4,  6,  300,  600, 7, 12),
            (3,  6,  200,  500, 8, 12),
            (2,  6,  200,  400, 8, 16),
        ]),
        # 4. P2_F8_73to5_d5 (N=78, m=13, fp=39)
        ("T2", "P2_F8_73to5_d5", [
            (11, 3, 1000, 1800, 4, 8),
            (9,  4, 1000, 1800, 5, 8),
            (8,  4,  800, 1500, 5, 8),
            (6,  5,  500, 1000, 6, 8),
        ]),
        # 5. ext_cyclic_N127_m29 (N=128, m=29, fp=87) — high-rate d=4,5,6!
        ("T1", "ext_cyclic_N127_m29_bch7_d3", [
            (22, 3, 600, 1500, 4, 4),
            (21, 3, 600, 1500, 4, 4),
            (20, 3, 600, 1500, 4, 4),
            (18, 4, 400, 1000, 5, 4),
            (17, 4, 400, 1000, 5, 4),
            (16, 4, 400, 1000, 5, 4),
            (12, 5, 250,  500, 6, 4),
            (10, 5, 250,  500, 6, 4),
        ]),
    ]

    champions = []
    npz_data = {}

    for tag, pname, targets in jobs:
        Gt = load_parent(tag, pname)
        m, N = Gt.shape
        print(f"\n================ ST3O PARENT {tag}:{pname} (N={N}, m={m}, fp={3*m}) ================", flush=True)
        for k, d_tgt, reps, steps, wmax_c, mzeros in targets:
            if k >= m:
                continue
            t0 = time.time()
            best_E, best_P, sols = run_c_puncture(Gt, k, d_tgt, threads=12, restarts=reps, steps=steps,
                                                  seed=700 + k * 37 + d_tgt, max_zeros=mzeros)
            dt = time.time() - t0
            cand_Ps = sols[:min(12, len(sols))] if sols else ([best_P] if best_P else [])
            best_cert = None
            best_mats = None
            for P in cand_Ps:
                g1, g0 = repuncture(Gt, P)
                if g1 is None:
                    continue
                cert = exact_certify(g1, g0, wmax=wmax_c)
                if cert["ok"]:
                    dv = cert["dZ"] if isinstance(cert["dZ"], int) else wmax_c + 1
                    cur_dv = (best_cert["dZ"] if isinstance(best_cert["dZ"], int) else wmax_c + 1) if best_cert else -1
                    if dv > cur_dv:
                        best_cert = cert
                        best_mats = (g1, g0, P)
            if best_cert:
                n = best_cert["n"]; dZ = best_cert["dZ"]; rate = best_cert["rate"]; fp = best_cert["fp"]; gam = best_cert["gamma"]
                gam_s = f"{gam:.4f}" if gam is not None else "N/A"
                print(f"  k={k:2d} (tgt d>={d_tgt}) E={best_E:5d} z={len(sols):2d} ({dt:4.1f}s) -> [[{n:3d},{k:2d}, dZ={str(dZ):2s}]] rate={rate:.4f} fp={fp:2d} gamma={gam_s}", flush=True)
                dv = dZ if isinstance(dZ, int) else wmax_c + 1
                if dv >= d_tgt or dv >= 7:
                    cid = f"ST3O_{pname}_n{n}_k{k}_d{dZ}"
                    npz_data[cid + "_G1"] = best_mats[0]
                    npz_data[cid + "_G0"] = best_mats[1]
                    champions.append(dict(
                        id=cid, parent=f"{tag}:{pname}", P=best_mats[2],
                        n=n, k=k, r=best_cert["r"], m=best_cert["m"], fp=fp,
                        rate=rate, dZ=dZ, gamma=gam, witness=best_cert["witness"]
                    ))
                    # Incremental save after every hit!
                    np.savez(os.path.join(T4_DIR, "st3o_evolved_v2.npz"), **npz_data)
                    with open(os.path.join(T4_DIR, "st3o_evolved_v2.json"), "w") as f:
                        json.dump(champions, f, indent=2)

    print(f"\nDONE! Saved {len(champions)} evolved ST3O champions to st3o_evolved_v2.json/.npz!", flush=True)


if __name__ == "__main__":
    main()
