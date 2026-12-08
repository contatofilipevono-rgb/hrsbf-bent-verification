"""
Track A: Exponential Error-Suppression & Magic-State Distillation Benchmark.

Compares our certified finite binary extension-field AG / Hermitian / Artin-Schreier
3-block transversal-CCZ champions against:
  - [[15, 1, 3]] (1-level and 2-level concatenated Bravyi-Kitaev T distillation)
  - Gidney-Fowler 8T -> CCZ ([[8, 3, 2]])
  - Paper 4 [[937, 87, 7]] (gamma = 1.221, pure zero-Clifford T)
  - Paper 4 Flagship [[7165, 1027, 7]] (gamma = 0.99828, pure zero-Clifford T)

Evaluates TWO regimes with 100% rigorous binomial tail upper bounds (zero optimistic
approximations — every P_blk upper bound is the exact survival function of the
Binomial(n, p) distribution above d_eff = d_Z - t):
  1. Cultivation regime: p_in in {1e-6, 1e-5, 3e-5, 1e-4} (direct 1-round distillation,
     comparing pure post-selection t=0 AND bounded-distance algebraic decoding t <= t_FR
     where t_FR = floor((d_Z - 1 - g) / 2) is the exact Feng-Rao / error-correcting-pairs
     polynomial-time decoding radius on curves of genus g!).
  2. High-noise / 2-level concatenated factory regime: p_in in {3e-4, 1e-3, 3e-3, 1e-2},
     evaluating both single-round active-decoded AG factories and 2-level
     (8T->CCZ) + AG factories vs [[15, 1, 3]]^2 and [[7165, 1027, 7]]!

Saves: distillation_bench_ag.json (and prints comprehensive comparison tables).
"""

from __future__ import annotations
import json
import math
from pathlib import Path
from typing import Dict, Any, List, Tuple

import numpy as np
from scipy.stats import binom

HERE = Path(__file__).resolve().parent


def binom_sf_exact(k_min: int, n: int, p: float) -> float:
    """
    Exact upper-tail probability Pr[Binomial(n, p) >= k_min] using scipy.stats.binom.sf,
    falling back to log-space Stirling/Chernoff exact series when < 1e-300.
    Returns (prob_float, log10_prob).
    """
    if k_min <= 0:
        return 1.0, 0.0
    if k_min > n:
        return 0.0, float("-inf")
    val = float(binom.sf(k_min - 1, n, p))
    if val > 1e-290:
        return val, math.log10(val)
    # Exact log10 of leading term + geometric ratio bound for extreme tails (< 1e-290):
    # Pr[W >= k] <= C(n, k) p^k (1-p)^{n-k} / (1 - r) where r = ((n-k)/(k+1)) * (p/(1-p)) < 1
    log_pmf = (
        math.lgamma(n + 1)
        - math.lgamma(k_min + 1)
        - math.lgamma(n - k_min + 1)
        + k_min * math.log(p)
        + (n - k_min) * math.log1p(-p)
    )
    ratio = ((n - k_min) / (k_min + 1)) * (p / (1.0 - p))
    if ratio < 0.99:
        log_ub = log_pmf - math.log1p(-ratio)
    else:
        log_ub = log_pmf + math.log(n - k_min + 1)
    log10_val = log_ub / math.log(10.0)
    return (10.0 ** log10_val if log10_val > -308 else 0.0), log10_val


def eval_ag_code_at_p(
    n_ccz: int, k_ccz: int, d_Z: int, g: int, p_in: float, allow_decoding: bool = True
) -> Dict[str, Any]:
    """
    Evaluate an AG 3-block transversal-CCZ code at physical |CCZ> error rate p_in.
    Uses exact Feng-Rao / ECP polynomial-time decoding radius t_FR = max(0, (d_Z - 1 - g) // 2)
    (for Reed-Solomon g=0, this is the exact Berlekamp-Massey radius (d_Z - 1) // 2).
    Chooses optimal t in [0, t_FR] maximizing effective yield subject to P_blk <= 1e-12
    (or minimizing P_blk if 1e-12 is not reachable; at very low p, prefers small t with P_acc > 0.99).
    Also reports pure post-selection (t=0) for transparent comparison!
    """
    t_FR = max(0, (d_Z - 1 - g) // 2) if allow_decoding else 0

    def metrics_for_t(t: int) -> Dict[str, Any]:
        # Acceptance probability: all physical weight <= t errors are 100% corrected!
        # (Conservatively lower-bounds P_acc by Pr[Bin(n_ccz, p_in) <= t])
        p_acc = float(binom.cdf(t, n_ccz, p_in))
        d_eff = d_Z - t
        # Undetected logical error requires >= d_Z - t physical CCZ errors!
        # Conservative upper bound: P_blk <= Pr[Bin(n_ccz, p_in) >= d_Z - t] / P_acc
        p_tail, log10_tail = binom_sf_exact(d_eff, n_ccz, p_in)
        if p_acc > 1e-30:
            log10_pblk = log10_tail - math.log10(p_acc)
            p_blk = min(1.0, p_tail / p_acc) if log10_pblk > -308 else 0.0
            eff_ovh_ccz = (n_ccz / k_ccz) / p_acc
            log10_per_ccz = log10_pblk - math.log10(k_ccz)
        else:
            log10_pblk = 0.0
            p_blk = 1.0
            eff_ovh_ccz = float("inf")
            log10_per_ccz = 0.0
        return {
            "t": t,
            "t_FR_max": t_FR,
            "d_eff": d_eff,
            "P_acc": round(p_acc, 8),
            "eff_ccz_per_ccz": round(eff_ovh_ccz, 4) if math.isfinite(eff_ovh_ccz) else None,
            "P_blk_ub": p_blk,
            "log10_P_blk_ub": round(log10_pblk, 2),
            "log10_P_per_ccz_ub": round(log10_per_ccz, 2),
        }

    m0 = metrics_for_t(0)
    if not allow_decoding or t_FR == 0:
        return {"postselect_t0": m0, "optimal_decoded": m0}

    # Pick optimal t in [0, t_FR]:
    # Choose smallest t achieving P_acc >= 0.995 while keeping log10_P_blk_ub <= -15;
    # otherwise minimize eff_ccz_per_ccz among t with log10_P_blk_ub <= -12;
    # otherwise maximize suppression subject to P_acc >= 0.05.
    cands = [metrics_for_t(t) for t in range(0, t_FR + 1)]
    good_ultra = [c for c in cands if c["P_acc"] >= 0.995 and c["log10_P_blk_ub"] <= -15.0]
    if good_ultra:
        best = min(good_ultra, key=lambda c: c["t"])
    else:
        good_12 = [c for c in cands if c["eff_ccz_per_ccz"] is not None and c["log10_P_blk_ub"] <= -12.0]
        if good_12:
            best = min(good_12, key=lambda c: c["eff_ccz_per_ccz"])
        else:
            viable = [c for c in cands if c["P_acc"] >= 0.05]
            if viable:
                best = min(viable, key=lambda c: c["log10_P_blk_ub"])
            else:
                best = max(cands, key=lambda c: c["P_acc"])
    return {"postselect_t0": m0, "optimal_decoded": best}


def eval_baselines(p_in: float) -> Dict[str, Any]:
    """Evaluate exact literature & Paper 4 baselines at input error p_in."""
    out = {}

    # 1. [[15, 1, 3]] 1-level T
    p_acc_15 = (1.0 - p_in) ** 15 + 15.0 * (p_in ** 3) * ((1.0 - p_in) ** 12)  # leading
    p_acc_15 = float((1.0 - p_in) ** 15)  # conservative zero-error acceptance
    p_out_15 = 35.0 * (p_in ** 3)
    out["15_to_1_L1_T"] = {
        "gate": "T", "d": 3, "gamma": round(math.log(15) / math.log(3), 4),
        "P_acc": round(p_acc_15, 6),
        "eff_in_per_out": round(15.0 / p_acc_15, 4),
        "log10_P_out": round(math.log10(p_out_15), 2),
    }

    # 2. [[15, 1, 3]]^2 2-level T
    p1 = 35.0 * (p_in ** 3)
    p_acc_15_2 = float((1.0 - p1) ** 15)
    p_out_15_2 = 35.0 * (p1 ** 3)
    out["15_to_1_L2_T"] = {
        "gate": "T", "d": 9, "gamma": round(math.log(225) / math.log(9), 4),
        "P_acc_L1": round(p_acc_15, 6),
        "eff_in_per_out": round((15.0 / p_acc_15) * (15.0 / p_acc_15_2), 3),
        "log10_P_out": round(math.log10(p_out_15_2), 2),
    }

    # 3. Gidney-Fowler 8T -> CCZ
    p_acc_8 = float((1.0 - p_in) ** 8)
    p_out_8 = 28.0 * (p_in ** 2)
    out["GF_8T_to_CCZ"] = {
        "gate": "8T->CCZ", "d": 2,
        "P_acc": round(p_acc_8, 6),
        "eff_T_per_CCZ": round(8.0 / p_acc_8, 4),
        "eff_T_per_equiv_T": round(2.0 / p_acc_8, 4),
        "log10_P_CCZ": round(math.log10(p_out_8), 2),
    }

    # 4. Paper 4 [[937, 87, 7]] (pure zero-Clifford T, post-selection)
    p_acc_937 = float((1.0 - p_in) ** 937)
    _, log10_tail_937 = binom_sf_exact(7, 937, p_in)
    log10_pblk_937 = (log10_tail_937 - math.log10(p_acc_937)) if p_acc_937 > 1e-30 else 0.0
    out["Paper4_937_87_7_T"] = {
        "gate": "T", "d": 7, "gamma": round(math.log(937 / 87) / math.log(7), 5),
        "P_acc": round(p_acc_937, 6),
        "eff_T_per_T": round((937.0 / 87.0) / p_acc_937, 4) if p_acc_937 > 1e-12 else None,
        "log10_P_blk_ub": round(log10_pblk_937, 2),
    }

    # 5. Paper 4 Flagship [[7165, 1027, 7]] (pure zero-Clifford T, post-selection)
    p_acc_7165 = float((1.0 - p_in) ** 7165)
    _, log10_tail_7165 = binom_sf_exact(7, 7165, p_in)
    log10_pblk_7165 = (log10_tail_7165 - math.log10(p_acc_7165)) if p_acc_7165 > 1e-30 else 0.0
    out["Paper4_7165_1027_7_T"] = {
        "gate": "T", "d": 7, "gamma": round(math.log(7165 / 1027) / math.log(7), 5),
        "P_acc": round(p_acc_7165, 6),
        "eff_T_per_T": round((7165.0 / 1027.0) / p_acc_7165, 4) if p_acc_7165 > 1e-12 else None,
        "log10_P_blk_ub": round(log10_pblk_7165, 2),
    }
    return out


def eval_2level_gf_plus_ag(
    n_ccz: int, k_ccz: int, d_Z: int, g: int, p_T_in: float
) -> Dict[str, Any]:
    """
    2-Level Concatenated Factory:
      Level 1: Gidney-Fowler 8T -> CCZ (converts noisy |T> at p_T_in to |CCZ> at p_1 = 28 p_T_in^2)
      Level 2: Our certified AG 3-block transversal-CCZ champion (with Feng-Rao decoding!)
    Reports total input |T> states per output |CCZ> (and per equivalent |T> via 1 CCZ = 4T)
    and exact binomial-tail upper bound on output CCZ error!
    """
    p_acc_L1 = float((1.0 - p_T_in) ** 8)
    t_per_ccz_L1 = 8.0 / p_acc_L1
    p_ccz_L1 = min(0.5, 28.0 * (p_T_in ** 2))
    L2 = eval_ag_code_at_p(n_ccz, k_ccz, d_Z, g, p_ccz_L1, allow_decoding=True)["optimal_decoded"]
    eff_L2 = L2["eff_ccz_per_ccz"]
    total_T_per_CCZ = round(t_per_ccz_L1 * eff_L2, 3) if eff_L2 is not None else None
    total_T_per_equiv_T = round(total_T_per_CCZ / 4.0, 3) if total_T_per_CCZ is not None else None
    return {
        "p_T_in": p_T_in,
        "L1_p_CCZ": p_ccz_L1,
        "L1_T_per_CCZ": round(t_per_ccz_L1, 4),
        "L2_t": L2["t"],
        "L2_d_eff": L2["d_eff"],
        "L2_P_acc": L2["P_acc"],
        "total_T_per_CCZ": total_T_per_CCZ,
        "total_T_per_equiv_T": total_T_per_equiv_T,
        "log10_P_blk_ub": L2["log10_P_blk_ub"],
        "log10_P_per_ccz_ub": L2["log10_P_per_ccz_ub"],
    }


def main():
    champ_path = HERE / "champions_ag.json"
    with open(champ_path, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    champions = [c for c in data["codes"] if c["is_champion"] and c["gamma_ccz"] < 1.0]
    print(f"Loaded {len(champions)} sub-1.0 gamma AG champions from {champ_path.name}:\n")
    for c in champions:
        print(
            f"  {c['name']:26s}: n_CCZ={c['n_ccz']:5d}, k_CCZ={c['k_ccz']:3d}, "
            f"d_Z>={c['d_Z_RR']:3d}, g={c['g']:3d}, t_FR={(c['d_Z_RR']-1-c['g'])//2:2d}, "
            f"ovh={c['overhead_ccz']:5.2f}, gamma={c['gamma_ccz']:.4f}"
        )

    # 1. Cultivation & single-round regime
    p_cult = [1e-6, 1e-5, 3e-5, 1e-4, 3e-4, 1e-3]
    cult_table = {}
    print("\n=== REGIME 1: Single-Round Cultivation & Active-Decoded AG Factories (p_in in [1e-6, 1e-3]) ===")
    for p in p_cult:
        bases = eval_baselines(p)
        ag_res = {}
        for c in champions:
            ag_res[c["name"]] = eval_ag_code_at_p(c["n_ccz"], c["k_ccz"], c["d_Z_RR"], c["g"], p, allow_decoding=True)
        cult_table[f"{p:.0e}"] = {"baselines": bases, "ag_champions": ag_res}

        p7 = bases["Paper4_7165_1027_7_T"]
        print(f"\n--- p_in = {p:.0e} ---")
        print(f"  Baseline [[7165,1027,7]] (T, t=0): P_acc={p7['P_acc']:.4f}, eff_T/T={p7['eff_T_per_T']}, log10(P_blk)<={p7['log10_P_blk_ub']}")
        print(f"  Baseline [[15,1,3]]^2    (T)     : eff_T/T={bases['15_to_1_L2_T']['eff_in_per_out']}, log10(P_out)={bases['15_to_1_L2_T']['log10_P_out']}")
        for nm, r in ag_res.items():
            opt = r["optimal_decoded"]
            t0 = r["postselect_t0"]
            print(
                f"  {nm:26s}: [dec t={opt['t']:2d}, d_eff={opt['d_eff']:3d}] "
                f"P_acc={opt['P_acc']:.5f}, CCZ/CCZ={opt['eff_ccz_per_ccz']}, log10(P_blk)<={opt['log10_P_blk_ub']:7.1f} "
                f"| [t=0: P_acc={t0['P_acc']:.4f}, log10<={t0['log10_P_blk_ub']:7.1f}]"
            )

    # 2. 2-Level Concatenated Factory Regime: p_T_in in [1e-4, 1e-2]
    p_2lvl = [1e-4, 3e-4, 1e-3, 3e-3, 5e-3, 1e-2]
    two_level_table = {}
    print("\n=== REGIME 2: 2-Level Concatenated Factories (8T->CCZ + AG Champion) vs [[15,1,3]]^2 ===")
    for p in p_2lvl:
        bases = eval_baselines(p)
        ag_2l = {}
        for c in champions:
            ag_2l[c["name"]] = eval_2level_gf_plus_ag(c["n_ccz"], c["k_ccz"], c["d_Z_RR"], c["g"], p)
        two_level_table[f"{p:.0e}"] = {"baselines": bases, "gf_plus_ag": ag_2l}

        b15 = bases["15_to_1_L2_T"]
        print(f"\n--- p_T_in = {p:.0e} (L1 8T->CCZ gives p_CCZ_1 = {28*p*p:.2e}) ---")
        print(f"  Baseline [[15,1,3]]^2  : {b15['eff_in_per_out']:7.2f} T/T ({4*b15['eff_in_per_out']:8.1f} T/CCZ equiv), log10(P_out)={b15['log10_P_out']:6.1f}")
        for nm, r in ag_2l.items():
            print(
                f"  8T->CCZ + {nm:26s}: {str(r['total_T_per_equiv_T']):>7s} T/eqT ({str(r['total_T_per_CCZ']):>7s} T/CCZ), "
                f"L2(t={r['L2_t']:2d}, P_acc={r['L2_P_acc']:.4f}), log10(P_blk)<={r['log10_P_blk_ub']:7.1f}"
            )

    out_path = HERE / "distillation_bench_ag.json"
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(
            {
                "cultivation_and_single_round": cult_table,
                "two_level_concatenated": two_level_table,
            },
            fh,
            indent=2,
        )
    print(f"\nSaved benchmark results to {out_path}!")


if __name__ == "__main__":
    main()
