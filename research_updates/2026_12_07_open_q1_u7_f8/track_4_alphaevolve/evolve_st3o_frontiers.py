"""evolve_st3o_frontiers.py — Unleash compiled C evolutionary ST3O puncture optimizer
(ae_puncture_evolve.exe) across ALL Track 1 & Track 2 ST3O parents to SMASH records at d=3,4,5,6,7,8!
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


def run_c_puncture(G_st3o, k, d_target, threads=12, restarts=600, steps=1500, seed=42):
    m, N = G_st3o.shape
    lines = [f"{m} {N}"]
    for row in G_st3o:
        lines.append(" ".join(str(int(x)) for x in row))
    inp = "\n".join(lines) + "\n"
    cmd = [PUNC_EXE, str(k), str(d_target), str(threads), str(restarts), str(steps), str(seed)]
    res = subprocess.run(cmd, input=inp, text=True, capture_output=True, check=True)
    best_E = 10**9
    nzeros = 0
    best_P = None
    sols = []
    for ln in res.stdout.strip().splitlines():
        parts = ln.split()
        if parts[0] == "BEST_ENERGY":
            best_E = int(parts[1])
            nzeros = int(parts[3])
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
    # Define attack matrix: (tag, parent_name, list of (k_target, d_target, restarts, steps, wmax_cert))
    jobs = [
        # 1. PRIORITY #1 (d=4) & #2 (d=3) on A2_64to14 (N=78, m=17, fp=51)
        ("T2", "A2_F8_64to14_d3", [
            (15, 3, 800, 2000, 4),
            (16, 3, 800, 2000, 4),
            (10, 4, 600, 1200, 5),
            (11, 4, 600, 1200, 5),
            (12, 4, 600, 1200, 5),
            (6,  5, 240,  400, 6),
            (7,  5, 240,  400, 6),
        ]),
        # 2. P2_73to15 (N=88, m=18, fp=54)
        ("T2", "P2_F8_73to15_d3", [
            (16, 3, 800, 2000, 4),
            (17, 3, 800, 2000, 4),
            (11, 4, 500, 1000, 5),
            (12, 4, 500, 1000, 5),
            (13, 4, 500, 1000, 5),
        ]),
        # 3. ext_cyclic_N65_m13 (N=66, m=13, fp=39) — TRY TO PUSH 58->8 TO 57->9 (d=4) & 61->5 (d=5)!
        ("T1", "ext_cyclic_N65_m13_d4", [
            (9,  4, 1200, 2000, 5),
            (5,  5,  360,  600, 6),
            (6,  5,  360,  600, 6),
            (10, 3,  800, 2000, 4),
        ]),
        # 4. P2_73to4_d7 (N=77, m=16, fp=48) — PUSH d=4, 5, 6, 7, AND CHECK d=8!!
        ("T2", "P2_F8_73to4_d7", [
            (10, 4, 600, 1200, 5),
            (11, 4, 600, 1200, 5),
            (7,  5, 300,  500, 6),
            (8,  5, 300,  500, 6),
            (6,  6, 200,  400, 7),
            (5,  6, 200,  400, 8),
            (3,  6, 120,  250, 8),
            (2,  6, 120,  250, 9),
            (1,  6,  80,  150, 9),
        ]),
        # 5. P2_73to5_d6 (N=78, m=15, fp=45) — PUSH d=4, 5, 6, 7, 8!
        ("T2", "P2_F8_73to5_d6", [
            (10, 4, 600, 1200, 5),
            (11, 4, 600, 1200, 5),
            (7,  5, 300,  500, 6),
            (8,  5, 300,  500, 6),
            (6,  6, 200,  400, 7),
            (3,  6, 120,  250, 8),
            (1,  6,  80,  150, 9),
        ]),
        # 6. Qminus_65to7_d4 (N=72, m=11, fp=33) — ultra-low fp=33!
        ("T2", "Qminus_3_8_65to7_d4", [
            (8,  4, 1000, 2000, 5),
            (9,  4, 1000, 2000, 5),
            (9,  3,  600, 1500, 4),
            (10, 3,  600, 1500, 4),
        ]),
        # 7. Compact d=3 parents (N=29, 37, 56)!
        ("T2", "P2_3lines_25to4_d3", [
            (5, 3, 1500, 2500, 4),
        ]),
        ("T2", "S4xF8_32to5_d3", [
            (6, 3, 1500, 2500, 4),
        ]),
        ("T2", "S6xF8_48to8_d3", [
            (9, 3, 1500, 2500, 4),
            (6, 4,  800, 1500, 5),
        ]),
        # 8. ext_cyclic_N127_m29 (N=128, m=29, fp=87) — high-rate d=4, 5, 6, 7, 8!
        ("T1", "ext_cyclic_N127_m29_bch7_d3", [
            (20, 3, 400, 1000, 4),
            (21, 3, 400, 1000, 4),
            (16, 4, 240,  600, 5),
            (17, 4, 240,  600, 5),
            (18, 4, 240,  600, 5),
            (12, 5, 120,  200, 6),
        ]),
    ]

    champions = []
    npz_data = {}

    for tag, pname, targets in jobs:
        Gt = load_parent(tag, pname)
        m, N = Gt.shape
        print(f"\n================ ST3O PARENT {tag}:{pname} (N={N}, m={m}, fp={3*m}) ================", flush=True)
        for k, d_tgt, reps, steps, wmax_c in targets:
            if k >= m:
                continue
            t0 = time.time()
            best_E, best_P, sols = run_c_puncture(Gt, k, d_tgt, threads=12, restarts=reps, steps=steps, seed=100 + k * 31 + d_tgt)
            dt = time.time() - t0
            cand_Ps = sols[:4] if sols else ([best_P] if best_P else [])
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
                print(f"  k={k:2d} (tgt d>={d_tgt}) E={best_E:4d} z={len(sols)} ({dt:4.1f}s) -> [[{n:3d},{k:2d}, dZ={str(dZ):2s}]] rate={rate:.4f} fp={fp:2d} gamma={gam_s}", flush=True)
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
            else:
                print(f"  k={k:2d} (tgt d>={d_tgt}) E={best_E:4d} ({dt:4.1f}s) -> no valid cert", flush=True)

    np.savez(os.path.join(T4_DIR, "st3o_evolved_round1.npz"), **npz_data)
    with open(os.path.join(T4_DIR, "st3o_evolved_round1.json"), "w") as f:
        json.dump(champions, f, indent=2)
    print(f"\nDONE! Saved {len(champions)} evolved ST3O champions to st3o_evolved_round1.json/.npz!", flush=True)


if __name__ == "__main__":
    main()
