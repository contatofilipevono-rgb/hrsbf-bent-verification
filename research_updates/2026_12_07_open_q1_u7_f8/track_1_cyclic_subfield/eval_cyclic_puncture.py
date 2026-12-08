"""Instantiate top cyclic / extended-cyclic / trace-punctured F_8 even codes,
certify their exact dual distance d_perp via mitm_f8.exe, and run smart greedy + randomized
Prop. 5.2 puncturing to maximize k for each exact target d_Z in {3, 4, 5, 6, 7}!
"""
import json
import os
import random
import time
import numpy as np
from f8_core import (
    f8_rank,
    check_twisted_3orth_f8,
    check_qubit_ccz_binarized,
    mitm_dZ,
    puncture_even_code,
    compressed_footprint_upper,
)
from cyclic_gen import build_cyclic_f8_matrix


def fast_even_verify(C):
    """Verify C is twisted 3-orthogonal even space (all triples sum to 0)."""
    res = check_twisted_3orth_f8(np.zeros((0, C.shape[1]), dtype=np.uint8), C)
    return res["violations"] == 0


def greedy_puncture_for_d(C, d_target, n_restarts=12, seed=42, max_k=None):
    """Find largest puncture set P (with |P| = k) such that punctured code has
    EXACT d_Z >= d_target (verified by mitm_dZ(..., wmax=d_target-1) returning NONE_UP_TO).
    Returns (best_k, best_P, best_G1, best_G0).
    """
    m, L = C.shape
    if max_k is None:
        max_k = m - 1
    rng = random.Random(seed)
    wmax = d_target - 1
    best_P = []
    best_pair = None

    for restart in range(n_restarts):
        order = list(range(L))
        if restart == 0:
            # Start with last coord (infinity for ext) then evenly spaced
            order = [L - 1] + list(range(L - 1))
        elif restart == 1:
            # Strided order (good for cyclic codes to spread punctures!)
            stride = max(2, L // max(2, m))
            order = []
            seen = set()
            for off in range(stride):
                for x in range(off, L, stride):
                    if x not in seen:
                        seen.add(x)
                        order.append(x)
        else:
            rng.shuffle(order)

        P = []
        # Fast rank tracking: maintain current rank on P
        for col in order:
            if len(P) >= max_k:
                break
            cand_P = P + [col]
            # Check rank on cand_P
            if f8_rank(C[:, cand_P]) < len(cand_P):
                continue
            res_p = puncture_even_code(C, len(cand_P), cand_P)
            if res_p is None:
                continue
            G1, G0 = res_p
            if G0.shape[0] == 0:
                continue
            chk = mitm_dZ(G1, G0, wmax=wmax)
            if not chk["found"]:
                P = cand_P
                if len(P) > len(best_P):
                    best_P = list(P)
                    best_pair = (G1, G0)
        # Early exit for slow wmax
        if wmax >= 5 and restart >= 1:
            break
        if wmax == 4 and L > 95 and restart >= 3:
            break
        if wmax == 4 and L <= 95 and restart >= 8:
            break
    if best_pair is None:
        return 0, [], None, None
    return len(best_P), best_P, best_pair[0], best_pair[1]


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "cyclic_coset_scan.json")) as f:
        records = json.load(f)

    # Deduplicate and select promising candidates (ord8 <= 10 so field construction is instant!)
    # Include ALL records with eff_len <= 130 and (bch_run >= 2 or mode in ('tr4','tr3')),
    # plus best large ones with ord8 <= 8.
    seen = set()
    cands = []
    for r in records:
        if r["ord8"] > 10:
            continue
        if r["eff_len"] > 130 and r["bch_run"] < 5:
            continue
        if r["dim"] < 3:
            continue
        key = (r["N"], r["mode"], tuple(r["J"]))
        if key in seen:
            continue
        seen.add(key)
        cands.append(r)

    # Sort by eff_len ascending
    cands.sort(key=lambda r: (r["eff_len"], -r["dim"]))
    print(f"Evaluating {len(cands)} candidate cyclic/extended/trace-punctured even spaces...")

    even_summary = []
    promising_even = []
    for r in cands:
        N, mode, J = r["N"], r["mode"], r["J"]
        try:
            C = build_cyclic_f8_matrix(N, J, mode=mode)
        except Exception as e:
            print(f"  SKIP {mode} N={N}: {e}")
            continue
        m, L = C.shape
        if m < 2 or L < 6 or L > 128:
            continue
        if not fast_even_verify(C):
            print(f"  ERROR: {mode} N={N} failed twisted 3-orth check!")
            continue
        # Compute exact d_perp up to wmax=5 (or 6 only if L <= 94 and bch >= 5)
        wmax = 5 if L <= 128 else 4
        if L <= 94 and r["bch_run"] >= 5:
            wmax = 6
        dp_res = mitm_dZ(None, C, wmax=wmax)
        dp_str = f"={dp_res['weight']}" if dp_res["found"] else f">={dp_res['lower_bound']}"
        dp_lb = dp_res["weight"] if dp_res["found"] else dp_res["lower_bound"]
        if r["mode"] in ("std", "ext") and r["d_perp_bch_lb"] is not None:
            # Note: for ext, if 0 is at end of run, bch_lb is exact; mitm gives true LB up to wmax+1
            pass
        info = {
            "N": N, "mode": mode, "L": L, "m": m, "bch": r["bch_run"],
            "d_perp": dp_res["weight"], "d_perp_lb": dp_lb, "J": J,
        }
        even_summary.append(info)
        if dp_lb >= 4:
            print(f"  EVEN {mode:3s} N={N:3d} L={L:3d} m={m:2d} (rate={m/L:.3f}, fp={3*m:3d}) bch={r['bch_run']} d_perp{dp_str}", flush=True)
            promising_even.append((info, C))

    print(f"\nFound {len(promising_even)} even spaces with d_perp >= 4. Running smart puncturing...\n", flush=True)

    champions = []
    for info, C in promising_even:
        m, L, dp_lb = info["m"], info["L"], info["d_perp_lb"]
        if L > 128:
            continue
        # Targets d_target in [3 .. min(6, dp_lb - 1)] (cap wmax<=5 inside greedy loop for speed!)
        max_d = min(6, dp_lb - 1) if info["d_perp"] is not None else min(6, dp_lb)
        for d_tgt in range(3, max_d + 1):
            n_rest = 20 if d_tgt <= 4 else (6 if d_tgt == 5 else 2)
            if L > 95 and d_tgt >= 5:
                n_rest = 2 if d_tgt == 5 else 1
            k_best, P_best, G1, G0 = greedy_puncture_for_d(C, d_tgt, n_restarts=n_rest, seed=100 + info["N"] + d_tgt)
            if k_best == 0:
                continue
            n_q = L - k_best
            # Verify exact d_Z up to wmax=min(5, d_tgt) (or 6 if L<=94 and d_tgt>=6)
            w_chk = min(5, d_tgt) if L > 94 else min(6, d_tgt)
            dz_res = mitm_dZ(G1, G0, wmax=w_chk)
            dz_exact = dz_res["weight"] if dz_res["found"] else None
            dz_lb = dz_res["weight"] if dz_res["found"] else dz_res["lower_bound"]
            alg = check_twisted_3orth_f8(G1, G0)
            assert alg["ok"], f"Algebraic check failed on {info['mode']} N={info['N']} k={k_best}"
            uncomp_fp, comp_fp, _ = compressed_footprint_upper(G0, k_best)
            rate = k_best / n_q
            beat_note = ""
            if dz_lb >= 5:
                beat_note = " *** FIRST d>=5 RECORD! ***"
            elif dz_lb == 4 and (rate > 1/8 or n_q < 64):
                beat_note = " *** BEATS 64->8 d=4! ***"
            elif dz_lb == 3 and (rate > 1/6 or (n_q <= 16 and k_best >= 2)):
                beat_note = " *** BEATS/TIES d=3 RECORD! ***"
            dz_s = f"={dz_exact}" if dz_exact is not None else f">={dz_lb}"
            print(f"  PUNCT {info['mode']:3s} N={info['N']:3d} -> [[{n_q:3d}, {k_best:2d}, dZ{dz_s}]]_8  rate={rate:.4f} (1/{n_q/k_best:.2f}) fp={uncomp_fp} (comp<={comp_fp}){beat_note}", flush=True)
            champions.append({
                "source": f"{info['mode']}_N{info['N']}",
                "N": info["N"], "mode": info["mode"], "J": info["J"],
                "L_even": L, "m": m, "n": n_q, "k": k_best, "r": int(G0.shape[0]),
                "d_Z_exact": dz_exact, "d_Z_lb": dz_lb,
                "rate": rate, "uncomp_fp": uncomp_fp, "comp_fp_ub": comp_fp,
                "P": P_best,
                "G1": G1.tolist(), "G0": G0.tolist(),
            })

    out_path = os.path.join(base, "cyclic_puncture_results.json")
    with open(out_path, "w") as f:
        json.dump(champions, f, indent=2)
    print(f"\nSaved {len(champions)} punctured codes to {out_path}")


if __name__ == "__main__":
    main()
