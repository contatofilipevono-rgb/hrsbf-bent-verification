"""test_st3o_repuncture.py — Unpuncture Track 1 & Track 2 champions into exact ST3O parent codes
G_tilde = [[I_k, G1], [0, G0]] (m x (n+k)), verify exact ST3O, check dimK(G_tilde) for even-weight
growth, and test immediate re-puncturing across k' = 1..m-1!
"""
import os, sys, json, time
import numpy as np

T4_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, T4_DIR)
from ae_core import F8, T1_DIR, T2_DIR, harvest_c, full_verify, exact_dz, twisted_triples
from kernel_search import linear_kernel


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
    """Puncture ST3O matrix G_st3o (m x N) at column indices P (size k', full rank).
    Returns (G1, G0) or (None, None) if rank(G[:, P]) < k'."""
    m, N = G_st3o.shape
    P = list(P)
    k = len(P)
    rest = [j for j in range(N) if j not in set(P)]
    # Reorder columns: P first, then rest
    M = np.hstack([G_st3o[:, P], G_st3o[:, rest]]).copy()
    # Put first k columns in RREF
    r = 0
    for c in range(k):
        nz = np.nonzero(M[r:, c])[0]
        if len(nz) == 0:
            return None, None
        p = r + int(nz[0])
        if p != r:
            M[[r, p]] = M[[p, r]]
        M[r] = F8.mul[F8.inv[int(M[r, c])], M[r]]
        for i in range(m):
            if i != r and M[i, c]:
                M[i] ^= F8.mul[int(M[i, c]), M[r]]
        r += 1
    G1 = M[:k, k:]
    G0 = M[k:, k:]
    return G1, G0


def load_seeds():
    seeds = []
    for tag, fn in [("T1", os.path.join(T1_DIR, "champions_cyclic_subfield.json")),
                    ("T2", os.path.join(T2_DIR, "champions_geom_cpsat.json"))]:
        d = json.load(open(fn))
        items = d["champions"] if isinstance(d, dict) and "champions" in d else d
        for x in items:
            nm = x.get("name", x.get("id", ""))
            if nm in {
                "ext_cyclic_N65_m13_d4", "ext_cyclic_N73_m13_v1_d7", "ext_N73_k3_d6",
                "A2_F8_64to14_d3", "P2_F8_73to15_d3", "P2_F8_73to5_d6", "P2_F8_73to4_d7",
                "P2_F8_73to5_d5", "Qminus_3_8_65to7_d4", "S6xF8_48to8_d3", "P2_3lines_25to4_d3",
                "S4xF8_32to5_d3",
            }:
                G1 = np.array(x["G1"] if "G1" in x else x["G_1"], dtype=np.uint8)
                G0 = np.array(x["G0"] if "G0" in x else x["G_0"], dtype=np.uint8)
                seeds.append((f"{tag}:{nm}", G1, G0))
    return seeds


def main():
    seeds = load_seeds()
    print(f"Loaded {len(seeds)} ST3O parent seeds!", flush=True)
    rng = np.random.default_rng(42)

    for nm, G1, G0 in seeds:
        Gt = unpuncture(G1, G0)
        m, N = Gt.shape
        T = twisted_triples(F8, Gt)
        assert not T.any(), f"ST3O check failed on {nm}!"
        dimK = len(linear_kernel(Gt))
        # Check if we can extend Gt with an even-weight vector (grow m -> m+1)!
        ext_even, _, exh = harvest_c(Gt, threads=12, max_sol=20, sa_restarts=2000, sa_steps=2000, want_even=1, seed=7)
        print(f"\n=== {nm} (orig {G0.shape[1]}->{len(G1)}, m={m}, N={N}, fp={3*m}, dimK={dimK}, even_ext={len(ext_even)} [exh={int(exh)}]) ===", flush=True)

        # Quick scan of k' = 1..m-1 with 15 random full-rank puncture sets each (fast!)
        # For high d_Z (small k'), check wmax=9!
        interesting_ks = sorted(set(
            [1, 2, 3, max(1, len(G1) - 2), max(1, len(G1) - 1), len(G1), min(m - 1, len(G1) + 1), min(m - 1, len(G1) + 2)]
        ))
        for kp in interesting_ks:
            if kp < 1 or kp >= m:
                continue
            best_d = 0
            best_P = None
            wmax = 9 if kp <= 3 else (7 if kp <= 6 else (5 if kp <= 10 else 4))
            # For small k' <= 2, check deterministic + random
            n_try = 25 if kp >= len(G1) else 15
            for _ in range(n_try):
                P = rng.choice(N, size=kp, replace=False)
                g1p, g0p = repuncture(Gt, P)
                if g1p is None:
                    continue
                dZ, _, _ = exact_dz(F8, g1p, g0p, wmax=wmax)
                dv = wmax + 1 if isinstance(dZ, str) else dZ
                if dv > best_d:
                    best_d = dv
                    best_P = P
            if best_d >= 3:
                np_len = N - kp
                mark = ""
                if (best_d == 3 and kp / np_len > 0.2188) or \
                   (best_d == 3 and np_len <= 36 and kp / np_len > 1/6) or \
                   (best_d == 4 and kp / np_len > 0.1379) or \
                   (best_d == 5 and kp / np_len > 0.0685) or \
                   (best_d == 6 and kp / np_len > 0.0685) or \
                   (best_d == 7 and kp / np_len > 0.0548) or \
                   (best_d >= 8):
                    mark = "  <=== RECORD!!!"
                print(f"  k'={kp:2d} -> [[{np_len:3d},{kp:2d}, d={best_d}{'+' if best_d>wmax else ''}]] rate={kp/np_len:.4f} fp={3*m}{mark}", flush=True)


if __name__ == "__main__":
    main()
