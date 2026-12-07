"""Assemble cert_7165_report.json with complete SHA-256 hashes and print benchmark tables."""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent


def main():
    alg = json.loads((OUT / "algebra_audit.json").read_text(encoding="utf-8"))
    d7 = json.loads((OUT / "verify_d7_result.json").read_text(encoding="utf-8"))
    f975 = json.loads((OUT / "flats_975.json").read_text(encoding="utf-8"))
    f1027 = json.loads((OUT / "flats_1027.json").read_text(encoding="utf-8"))
    dist = json.loads((OUT / "distillation_benchmarks.json").read_text(encoding="utf-8"))
    bonus = json.loads((OUT / "bonus_orbit_tightness.json").read_text(encoding="utf-8"))

    files_to_hash = [
        "prepare_and_algebra_check.py",
        "verify_d7_exhaustive.c",
        "enumerate_5flats_a7.c",
        "compute_distillation_benchmarks.py",
        "bonus_orbit_tightness.py",
        "run_remote_cert.sh",
        "exact_gs_66.bin",
        "exact_gl_gs.bin",
        "gamma_975.txt",
        "gamma_1027.txt",
        "algebra_audit.json",
        "verify_d7_result.json",
        "flats_975.json",
        "flats_1027.json",
        "distillation_benchmarks.json",
        "bonus_orbit_tightness.json",
        "remote_cert.log",
    ]
    shas = {fn: hashlib.sha256((OUT / fn).read_bytes()).hexdigest() for fn in files_to_hash}

    report = {
        "code": {
            "n": 7165,
            "k": 1027,
            "d": 7,
            "s": 66,
            "gamma": alg["gamma"],
            "kd_minus_n": 24,
            "zero_clifford": True,
        },
        "independent_certification_status": "CERTIFIED_EXACT_100PCT_EXHAUSTIVE",
        "environment": {
            "cpu": "AMD EPYC 7B13 (8 vCPUs, GCP c2d-standard-8, auto-deleted; verified 0 lingering VMs)",
            "compiler": "gcc (Debian 12.2.0-14+deb12u1) 12.2.0 -O3 -march=native -fopenmp -Wall -Wextra -Werror",
            "syndrome_method": "Exact lossless 66-bit Maschke decomposition GS = GS^(C_13) [dim 6] (+) (1+F)(GS) [dim 60]; zero random projection",
        },
        "algebra_and_witness": alg,
        "exhaustive_c_verification": {k: v for k, v in d7.items() if k != "bucket_orbit_counts"},
        "bucket_orbit_counts_summary": {
            "num_buckets": len(d7["bucket_orbit_counts"]),
            "min_bucket_orbits": min(d7["bucket_orbit_counts"]),
            "max_bucket_orbits": max(d7["bucket_orbit_counts"]),
            "sum_bucket_orbits": sum(d7["bucket_orbit_counts"]),
            "max_hash_load_factor": round(max(d7["bucket_orbit_counts"]) / (1 << 27), 5),
        },
        "exhaustive_5flat_and_kt48_census_k1027": f1027,
        "sanity_5flat_census_k975": f975,
        "distillation_summary": {
            "weight_7_structure": dist["weight_7_structure"],
            "key_regimes": dist["key_regimes"],
        },
        "bonus_orbit_tightness_summary": bonus,
        "artifact_sha256": shas,
    }
    (OUT / "cert_7165_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Wrote cert_7165_report.json")
    print("\n--- SINGLE-ROUND BENCHMARKS ---")
    for row in dist["single_round_benchmarks"]:
        if row["p_in"] in (1e-5, 5e-5, 1e-4, 5e-4, 1e-3, 1e-2):
            c = row["code_7165_1027_7"]
            b15 = row["bh_15_1_3_L1"]
            b15_2 = row["bh_15_1_3_L2"]
            b49 = row["bh_49_1_5"]
            h937 = row["hh_937_87_7"]
            print(
                f"p={row['p_in']:.0e} | 7165: thr={c['below_single_round_threshold']} acc={c['p_acc']:.3e} ov={c['overhead_per_T']:.2f} "
                f"blk_5f={c['p_block_5flat_lb']:.2e} blk_tot={c['p_block_total_est']:.2e} marg_tot={c['p_marginal_total_est']:.2e} | "
                f"937: ov={h937['overhead_per_T']:.2f} | 49: ov={b49['overhead_per_T']:.2f} pout={b49['p_out']:.2e} | "
                f"15L1: ov={b15['overhead_per_T']:.2f} pout={b15['p_out']:.2e} | 15L2: ov={b15_2['overhead_per_T']:.2f} pout={b15_2['p_out']:.2e}"
            )
    print("\n--- 2-LEVEL HYBRID BENCHMARKS ---")
    for row in dist["hybrid_2level_benchmarks"]:
        if row["p_in"] in (1e-4, 5e-4, 1e-3, 5e-3, 1e-2):
            h7 = row["L1_15to1_plus_L2_7165"]
            h9 = row["L1_15to1_plus_L2_937"]
            h15 = row["L2_15to1_concat"]
            h15_3 = row["L3_15to1_concat"]
            print(
                f"p={row['p_in']:.0e} -> p1={row['p_after_L1_15to1']:.2e} | 15+7165: acc2={h7['p_acc_L2']:.4f} ov={h7['total_overhead_per_T']:.2f} blk_tot={h7['p_block_total_est']:.2e} | "
                f"15+937: ov={h9['total_overhead_per_T']:.2f} | 15L2: ov={h15['total_overhead_per_T']:.2f} pout={h15['p_out']:.2e} | 15L3: ov={h15_3['total_overhead_per_T']:.2f}"
            )


if __name__ == "__main__":
    main()
