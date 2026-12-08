import json
import os

ROOT = r"C:\Users\Valer\.gemini\antigravity\scratch\hrsbf-bent-verification\research_updates\2026_12_07_open_q1_u7_f8"
p = os.path.join(ROOT, "track_3_pareto_benchmark", "new_pareto_results.json")
with open(p, "r") as f:
    d = json.load(f)

print("verified_new_champions count:", len(d["verified_new_champions"]))
for v in d["verified_new_champions"]:
    if v.get("saved_qubits", 0) > 0:
        print("  COMPRESSED:", v["name"], v["raw_name"], f"fp {v['fp_uncompressed']}->{v['fp_compressed']}")

for reg in ("strict_fp75_d8", "strict_fp75_d16"):
    print(f"\n==================== {reg} ====================")
    for task in ("T->CCZ", "CS->CCZ"):
        for pk in ("0.001", "1e-06"):
            for met in ("time_rate", "vol_rate"):
                fk = f"p={pk}_{met}"
                ws = d["wins_summary"][reg][task][fk]
                if reg == "strict_fp75_d16":
                    ws = [w for w in ws if w["d_total"] > 8]
                if ws:
                    print(f"  [{task} | {fk}] ({len(ws)} wins):")
                    for w in ws:
                        # find full entry in frontier to inspect tier3_meta
                        fr = d[reg][task]["frontiers"][fk]["ours_all"]
                        match = [r for r in fr if r["chain"] == w["our_chain"]]
                        t3 = match[0].get("tier3_meta") if match else None
                        t3s = ""
                        if t3:
                            t3s = f" | T3(hits={t3.get('hits')}, nsamp={t3.get('n_samples')}, rel_se={t3.get('rel_se_pct')}%, est={t3.get('C_d_err_est'):.3e}, ci99={t3.get('C_d_err_ci99_upper'):.3e})"
                        print(
                            f"    * {w['our_chain']} | d={w['d_total']} fp={w['fp']} C={w['C_lead']:.4e} "
                            f"err={w['our_err']:.3e} rate={w['our_rate']:.4e} "
                            f"vs {w['gong_ref_chain']} (g_err={w['gong_ref_err']}, g_rate={w['gong_ref_rate']}) "
                            f"gain={w['rate_speedup_x']} tier={w['tier']}{t3s}"
                        )

print("\n==================== GONG 2026 FRONTIERS (strict_fp75_d8) ====================")
for task in ("T->CCZ", "CS->CCZ"):
    for pk in ("0.001", "1e-06"):
        for met in ("time_rate", "vol_rate"):
            fk = f"p={pk}_{met}"
            gf = d["strict_fp75_d8"][task]["frontiers"][fk]["gong2026"]
            print(f"  [GONG {task} | {fk}] ({len(gf)} pts):")
            for r in gf:
                if r["d_total"] >= 6 or (task == "CS->CCZ" and r["d_total"] >= 4):
                    print(f"    {r['chain']:<48} d={r['d_total']} fp={r['fp']:2d} err={r['errors'][pk]:.3e} rate={r['spacetime'][pk][met]:.4e}")
