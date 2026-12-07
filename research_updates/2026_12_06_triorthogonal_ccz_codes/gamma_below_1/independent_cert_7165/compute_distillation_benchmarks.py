"""Exact Magic-State Distillation & Weight-7 Error Analysis for [[7165, 1027, 7]].

Ingests:
  - flats_1027.json (exhaustive 5-flat & Kasami-Tokura wt-48 census)
  - verify_d7_result.json (exhaustive lossless 66-bit d >= 7 certificate)
  - matrix.npz (to directly verify every wt-7 5-flat orbit representative)

Outputs:
  - distillation_benchmarks.json
"""
import json
import math
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent
SRC = OUT.parent / "astra_7165_1027_7"


def bh15_exact(p: float):
    """Exact Bravyi-Kitaev / Bravyi-Haah [[15, 1, 3]] distillation formulas.
    Uses exact positive weight enumerator of [15, 11, 3] Hamming code (zero float64 cancellation!).
    """
    q = 1.0 - p
    p_err = (
        35.0 * (p ** 3) * (q ** 12)
        + 168.0 * (p ** 5) * (q ** 10)
        + 435.0 * (p ** 7) * (q ** 8)
        + 280.0 * (p ** 9) * (q ** 6)
        + 105.0 * (p ** 11) * (q ** 4)
        + (p ** 15)
    )
    p_no_err = (
        (q ** 15)
        + 105.0 * (p ** 4) * (q ** 11)
        + 280.0 * (p ** 6) * (q ** 9)
        + 435.0 * (p ** 8) * (q ** 7)
        + 168.0 * (p ** 10) * (q ** 5)
        + 35.0 * (p ** 12) * (q ** 3)
    )
    p_acc = p_no_err + p_err
    p_out = p_err / p_acc
    overhead = 15.0 / p_acc
    return p_acc, p_out, overhead


def bh15_2level_exact(p: float):
    """Exact 2-level concatenated [[15, 1, 3]] distillation."""
    acc1, p1, ov1 = bh15_exact(p)
    acc2, p2, ov2 = bh15_exact(p1)
    return acc1 * acc2, p2, ov1 * ov2


def bh15_3level_exact(p: float):
    """Exact 3-level concatenated [[15, 1, 3]] distillation."""
    acc1, p1, ov1 = bh15_exact(p)
    acc2, p2, ov2 = bh15_exact(p1)
    acc3, p3, ov3 = bh15_exact(p2)
    return acc1 * acc2 * acc3, p3, ov1 * ov2 * ov3


def bh49_leading(p: float):
    """Bravyi-Haah [[49, 1, 5]] (PRA 2012 App. B): p_out = 1411 p^5 + O(p^6)."""
    # Exact zero-error + leading weight-5 undetectable error term (A_5 = 1411)
    p0 = (1.0 - p) ** 49
    p5 = 1411.0 * (p ** 5) * ((1.0 - p) ** 44)
    p_acc = p0 + p5
    p_out = p5 / p_acc
    overhead = 49.0 / p_acc
    return p_acc, p_out, overhead


def hh937_leading(p: float):
    """Haah-Hastings [[937, 87, 7]] (Quantum 2018): n=937, k=87, d=7, s=89."""
    p0 = (1.0 - p) ** 937
    # Note: exact A_7 is not published in closed form in Haah-Hastings 2018;
    # we report exact P_acc lower bound (1-p)^937 and overhead 937/(87*(1-p)^937),
    # plus leading-order scaling p^7 (unit prefactor reference).
    p_acc_lb = p0
    overhead = 937.0 / (87.0 * p_acc_lb) if p_acc_lb > 0 else float("inf")
    return p_acc_lb, p ** 7, overhead


def code7165_model(p: float, A7_5flat: int, A7_rand: float, mean_wL_5flat: float):
    """[[7165, 1027, 7]] exact zero-error + leading wt-7 model (and threshold check).
    Returns dict with acceptance prob, block error (lower bound from 5-flats & total with GV/random),
    marginal per-qubit error, overhead, and validity flag (below single-round threshold).
    """
    n, k, s = 7165, 1027, 66
    p0 = (1.0 - p) ** n
    bg_floor = 2.0 ** (-s)  # 2^-66 = 1.355e-20 MacWilliams high-weight background
    ratio_p = p / (1.0 - p) if p < 1.0 else float("inf")

    # Above single-round threshold when (1-p)^n <= 2^-s (p_th ~ 6.385e-3)
    below_threshold = (p0 > 100.0 * bg_floor)

    if below_threshold:
        err_5flat = A7_5flat * (ratio_p ** 7)
        A7_tot = A7_5flat + A7_rand
        err_tot = A7_tot * (ratio_p ** 7)
        # Conditional block error probability (given post-selection)
        p_block_5flat = err_5flat / (1.0 + err_5flat)
        p_block_total = err_tot / (1.0 + err_tot)
        # Marginal per-output-qubit error rate:
        # 5-flat wt-7 codewords have exact logical syndrome weight 25/1027;
        # random higher-weight wt-7 codewords have expected logical weight ~ 0.5
        p_marg_5flat = (mean_wL_5flat / k) * p_block_5flat
        p_marg_total = ((A7_5flat * (mean_wL_5flat / k) + A7_rand * 0.5) * (ratio_p ** 7)) / (1.0 + err_tot)
        p_acc = p0 * (1.0 + err_tot)
        overhead = (n / k) / p_acc
    else:
        p_acc = max(p0, bg_floor)
        p_block_5flat = 1.0
        p_block_total = 1.0
        p_marg_5flat = 0.5
        p_marg_total = 0.5
        overhead = (n / k) / p_acc

    return {
        "p_in": p,
        "below_single_round_threshold": below_threshold,
        "p_acc": p_acc,
        "p_block_5flat_lb": p_block_5flat,
        "p_block_total_est": p_block_total,
        "p_marginal_5flat_lb": p_marg_5flat,
        "p_marginal_total_est": p_marg_total,
        "overhead_per_T": overhead,
    }


def main():
    flats = json.loads((OUT / "flats_1027.json").read_text(encoding="utf-8"))
    d7 = json.loads((OUT / "verify_d7_result.json").read_text(encoding="utf-8"))
    assert d7["certified_d_ge_7"] is True

    # Verify EVERY wt-7 5-flat orbit representative directly against matrix.npz
    with np.load(SRC / "matrix.npz") as npz:
        GL = np.unpackbits(npz["GL_packed"], axis=1, bitorder="little")[:, :7165]
        GS = np.unpackbits(npz["GS_packed"], axis=1, bitorder="little")[:, :7165]
        keep = npz["keep"].astype(int)
    keep_pos = {int(a): i for i, a in enumerate(keep)}

    wt7_reps = flats["wt7_orbit_representatives"]
    gl_weights = []
    for rep in wt7_reps:
        cols = [keep_pos[a] for a in rep]
        gs_s = np.bitwise_xor.reduce(GS[:, cols], axis=1)
        gl_s = np.bitwise_xor.reduce(GL[:, cols], axis=1)
        assert int(gs_s.sum()) == 0, f"Nonzero GS syndrome for wt7 rep {rep}"
        wL = int(gl_s.sum())
        assert wL > 0, f"Trivial Z-stabilizer wt7 rep {rep}"
        gl_weights.append(wL)

    A7_5flat = int(flats["wt7_5flat_total"])
    A7_5flat_orbits = int(flats["wt7_5flat_orbits"])
    assert A7_5flat == 13 * A7_5flat_orbits
    mean_wL = float(np.mean(gl_weights)) if gl_weights else 25.0
    assert all(w == 25 for w in gl_weights), f"Unexpected GL weights: {set(gl_weights)}"

    # Random / Gilbert-Varshamov expectation for C(7165, 7) / 2^66
    A7_poisson_bg = math.comb(7165, 7) / (2.0 ** 66)
    A7_total_est = A7_5flat + A7_poisson_bg

    # Exact single-round threshold where (1-p)^7165 = 2^-66
    p_th_single = 1.0 - (2.0 ** (-66.0 / 7165.0))
    # Exact overhead crossover between single-round [[7165,1027,7]] and [[937,87,7]]
    p_cross_937 = 1.0 - ((7165.0 / 1027.0) / (937.0 / 87.0)) ** (1.0 / (7165 - 937))

    p_grid = [1e-5, 3e-5, 5e-5, 1e-4, 2e-4, 3e-4, 5e-4, 1e-3, 2e-3, 5e-3, 1e-2]

    single_round = []
    hybrid_2level = []

    for p in p_grid:
        c7165 = code7165_model(p, A7_5flat, A7_poisson_bg, mean_wL)
        acc15, pout15, ov15 = bh15_exact(p)
        acc15_2, pout15_2, ov15_2 = bh15_2level_exact(p)
        acc15_3, pout15_3, ov15_3 = bh15_3level_exact(p)
        acc49, pout49, ov49 = bh49_leading(p)
        acc937, p7_937, ov937 = hh937_leading(p)

        single_round.append({
            "p_in": p,
            "code_7165_1027_7": c7165,
            "bh_15_1_3_L1": {"p_acc": acc15, "p_out": pout15, "overhead_per_T": ov15},
            "bh_15_1_3_L2": {"p_acc": acc15_2, "p_out": pout15_2, "overhead_per_T": ov15_2},
            "bh_49_1_5": {"p_acc": acc49, "p_out": pout49, "overhead_per_T": ov49},
            "hh_937_87_7": {"p_acc_lb": acc937, "p_in_pow7_ref": p7_937, "overhead_per_T": ov937},
        })

        # 2-level hybrid: Level 1 = 15-to-1 -> Level 2 = [[7165, 1027, 7]] vs [[937, 87, 7]] vs 15-to-1 (L2/L3)
        c7165_L2 = code7165_model(pout15, A7_5flat, A7_poisson_bg, mean_wL)
        acc937_L2, p7_937_L2, ov937_L2 = hh937_leading(pout15)
        hybrid_2level.append({
            "p_in": p,
            "p_after_L1_15to1": pout15,
            "L1_15to1_plus_L2_7165": {
                "d_eff": 21,
                "p_acc_L2": c7165_L2["p_acc"],
                "p_block_5flat_lb": c7165_L2["p_block_5flat_lb"],
                "p_block_total_est": c7165_L2["p_block_total_est"],
                "p_marginal_total_est": c7165_L2["p_marginal_total_est"],
                "total_overhead_per_T": ov15 * c7165_L2["overhead_per_T"],
            },
            "L1_15to1_plus_L2_937": {
                "d_eff": 21,
                "p_acc_L2": acc937_L2,
                "p_in_L2_pow7_ref": p7_937_L2,
                "total_overhead_per_T": ov15 * ov937_L2,
            },
            "L2_15to1_concat": {
                "d_eff": 9,
                "p_out": pout15_2,
                "total_overhead_per_T": ov15_2,
            },
            "L3_15to1_concat": {
                "d_eff": 27,
                "p_out": pout15_3,
                "total_overhead_per_T": ov15_3,
            },
            "overhead_savings_vs_L1_15_plus_937_pct": round(100.0 * (1.0 - (ov15 * c7165_L2["overhead_per_T"]) / (ov15 * ov937_L2)), 2),
            "overhead_savings_vs_2level_15to1_pct": round(100.0 * (1.0 - (ov15 * c7165_L2["overhead_per_T"]) / ov15_2), 2),
        })

    out = {
        "code_parameters": {
            "n": 7165, "k": 1027, "d": 7, "s": 66,
            "n_over_k": 7165.0 / 1027.0,
            "gamma": math.log(7165.0 / 1027.0) / math.log(7.0),
            "zero_clifford": True,
        },
        "weight_7_structure": {
            "A7_5flat_exact": A7_5flat,
            "A7_5flat_frob13_orbits": A7_5flat_orbits,
            "A7_5flat_logical_syndrome_weight": 25,
            "A7_5flat_marginal_qubit_fraction": 25.0 / 1027.0,
            "A7_kasami_tokura_wt48_ordered_hits": int(flats["wt48_phys_eq7_ordered_hits"]),
            "A7_poisson_random_code_expectation": round(A7_poisson_bg, 2),
            "A7_conservative_total_estimate": round(A7_total_est, 2),
            "dense_5flat_histogram_by_intersection": flats["histogram_by_intersection"],
            "all_wt7_5flats_verified_against_matrix_npz": True,
        },
        "key_regimes": {
            "single_round_threshold_p_th": p_th_single,
            "single_round_overhead_crossover_vs_937_p": p_cross_937,
            "asymptotic_gamma_comparison": {
                "ours_7165_1027_7": round(math.log(7165 / 1027) / math.log(7), 6),
                "haah_hastings_937_87_7": round(math.log(937 / 87) / math.log(7), 6),
                "bravyi_haah_49_1_5": round(math.log(49) / math.log(5), 6),
                "bravyi_haah_15_1_3": round(math.log(15) / math.log(3), 6),
                "bravyi_haah_3k8_asymptotic": round(math.log(3) / math.log(2), 6),
            },
        },
        "single_round_benchmarks": single_round,
        "hybrid_2level_benchmarks": hybrid_2level,
    }

    (OUT / "distillation_benchmarks.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("Wrote distillation_benchmarks.json successfully!")
    print(f"A7_5flat = {A7_5flat} ({A7_5flat_orbits} Frob-13 orbits), A7_poisson_bg = {A7_poisson_bg:.1f}, A7_total_est = {A7_total_est:.1f}")
    print(f"p_th_single = {p_th_single:.5e}, p_cross_937 = {p_cross_937:.5e}")
    for row in hybrid_2level:
        if row["p_in"] in (1e-4, 1e-3, 1e-2):
            h7 = row["L1_15to1_plus_L2_7165"]
            h9 = row["L1_15to1_plus_L2_937"]
            h15 = row["L2_15to1_concat"]
            print(f"  2-level @ p_in={row['p_in']:.0e}: 15+7165 ov={h7['total_overhead_per_T']:.2f} (p_blk={h7['p_block_total_est']:.2e}) | 15+937 ov={h9['total_overhead_per_T']:.2f} | 15+15 ov={h15['total_overhead_per_T']:.2f} (p_out={h15['p_out']:.2e})")


if __name__ == "__main__":
    main()
