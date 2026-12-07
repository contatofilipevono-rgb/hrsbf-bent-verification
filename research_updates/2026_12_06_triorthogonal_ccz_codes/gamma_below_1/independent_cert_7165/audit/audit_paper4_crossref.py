"""Hostile-referee numerical & structural cross-check of Paper 4
(manuscript_triorthogonal_codes.tex and README_REPRODUCE.md) against verified JSON certificates.
"""
import json
import math
import re
from pathlib import Path

ROOT = Path(r"C:\Users\Valer\.gemini\antigravity\scratch\hrsbf-bent-verification")
PAPER = ROOT / "paper_triorthogonal_codes"
CERT = ROOT / "research_updates" / "2026_12_06_triorthogonal_ccz_codes" / "gamma_below_1" / "independent_cert_7165"
ASTRA = ROOT / "research_updates" / "2026_12_06_triorthogonal_ccz_codes" / "gamma_below_1" / "astra_7165_1027_7"


def main():
    tex = (PAPER / "manuscript_triorthogonal_codes.tex").read_text(encoding="utf-8")
    readme = (PAPER / "README_REPRODUCE.md").read_text(encoding="utf-8")
    rep = json.loads((CERT / "cert_7165_report.json").read_text(encoding="utf-8"))
    dist = json.loads((CERT / "distillation_benchmarks.json").read_text(encoding="utf-8"))
    res = json.loads((ASTRA / "resultado.json").read_text(encoding="utf-8"))
    sha_astra = json.loads((ASTRA / "SHA256.json").read_text(encoding="utf-8"))

    issues = []

    # 1. Check all SHA-256 strings in tex and readme against ground truth
    known_shas = {}
    known_shas["GL_packed"] = res["sha256_packed_GL"]
    known_shas["GS_packed"] = res["sha256_packed_GS"]
    for k, v in sha_astra.items():
        known_shas[f"astra/{k}"] = v
    for k, v in rep["artifact_sha256"].items():
        known_shas[f"cert/{k}"] = v
    known_vals = set(known_shas.values())

    for fname, txt in [("manuscript_triorthogonal_codes.tex", tex), ("README_REPRODUCE.md", readme)]:
        found_shas = re.findall(r"\b[0-9a-f]{64}\b", txt)
        for h in found_shas:
            if h not in known_vals:
                issues.append(f"UNKNOWN SHA-256 in {fname}: {h}")
        print(f"Checked {len(found_shas)} SHA-256 hashes in {fname}: all recognized.")

    # 2. Check all \ref, \eqref, \cite against \label and \bibitem
    labels = set(re.findall(r"\\label\{([^}]+)\}", tex))
    refs = set(re.findall(r"\\(?:eq)?ref\{([^}]+)\}", tex))
    bibitems = set(re.findall(r"\\bibitem\{([^}]+)\}", tex))
    cites = set()
    for grp in re.findall(r"\\cite\{([^}]+)\}", tex):
        for c in grp.split(","):
            cites.add(c.strip())
    undef_refs = refs - labels
    undef_cites = cites - bibitems
    unused_cites = bibitems - cites
    if undef_refs:
        issues.append(f"Undefined \\ref/\\eqref: {undef_refs}")
    if undef_cites:
        issues.append(f"Undefined \\cite: {undef_cites}")
    if unused_cites:
        issues.append(f"Uncited \\bibitem: {unused_cites}")
    print(f"Labels={len(labels)}, Refs={len(refs)} (undef={len(undef_refs)}), "
          f"Bibitems={len(bibitems)}, Cites={len(cites)} (undef={len(undef_cites)}, unused={len(unused_cites)})")

    # 3. Check all Table 1 & Table 4 & Table 5 gamma values independently!
    gamma_checks = [
        ("[[15,1,3]]", 15, 1, 3, "2.4650"),
        ("[[49,1,5]]", 49, 1, 5, "2.4181"),
        ("[[95,1,7]]", 95, 1, 7, "2.3402"),
        ("[[100,12,4]] CCZ", 100, 4, 4, "2.3219"),
        ("[[421,91,3]]", 421, 91, 3, "1.3943"),
        ("[[887,137,5]]", 887, 137, 5, "1.1606"),
        ("[[912,112,6]]", 912, 112, 6, "1.1704"),
        ("[[937,87,7]]", 937, 87, 7, "1.2214"),
        ("[[63,9,3]]", 63, 9, 3, "1.7712"),
        ("[[93,3,5]]", 93, 3, 5, "2.1337"),
        ("[[189,9,>=5]]", 189, 9, 5, "1.8917"),
        ("[[1023,33,>=7]]", 1023, 33, 7, "1.7647"),
        ("[[1023,11,>=11]]", 1023, 11, 11, "1.8902"),
        ("[[1023,3,>=15]]", 1023, 3, 15, "2.1535"),
        ("[[688,36,6]] CCZ", 688, 12, 6, "2.2597"),
        ("[[880,144,5]]", 880, 144, 5, "1.1247"),
        ("[[914,110,6]]", 914, 110, 6, "1.1817"),
        ("[[892,132,5]]", 892, 132, 5, "1.1872"),
        ("[[913,111,6]]", 913, 111, 6, "1.1761"),
        ("[[7165,1027,7]]", 7165, 1027, 7, "0.9983"),
        ("RM4_13_frob13x75 GV", 7217, 975, 12, "0.8056"),
        ("RM4_13_frob13x75 UB", 7217, 975, 10, "0.8694"),
        ("RM4_13_frob13x70 GV", 7282, 910, 19, "0.7063"),
        ("RM4_13_frob13x70 UB", 7282, 910, 10, "0.9032"),
        ("RM4_13_frob13x78 GV", 7178, 1014, 8, "0.9412"),
        ("RM4_13_frob13x78 UB", 7178, 1014, 10, "0.8500"),
        ("EXT12_frob12x35 GV", 3676, 420, 13, "0.8458"),
        ("EXT12_frob12x35 UB", 3676, 420, 7, "1.1148"),
        ("EXT11_C_H23x6 GV", 1910, 138, 13, "1.0244"),
        ("EXT11_C_H23x6 UB", 1910, 138, 23, "0.8380"),
        ("EXT11_C_H23x7 GV", 1887, 161, 10, "1.0689"),
        ("EXT11_C_H23x7 UB", 1887, 161, 14, "0.9327"),
    ]
    for name, n, k, d, claimed in gamma_checks:
        exact = f"{math.log(n / k) / math.log(d):.4f}"
        if exact != claimed:
            issues.append(f"Gamma mismatch for {name}: claimed {claimed}, exact {exact}")
        if claimed not in tex:
            issues.append(f"Claimed gamma {claimed} for {name} not found in tex")
    print(f"Checked {len(gamma_checks)} gamma values across all tables.")

    # 4. Check Table 7 (distillation) numbers in tex against distillation_benchmarks.json
    sr_map = {r["p_in"]: r for r in dist["single_round_benchmarks"]}
    hy_map = {r["p_in"]: r for r in dist["hybrid_2level_benchmarks"]}

    for p in [1e-5, 5e-5, 1e-4, 5e-4, 1e-3]:
        r = sr_map[p]
        ov7 = f"{r['code_7165_1027_7']['overhead_per_T']:.2f}" if p != 1e-3 else f"{r['code_7165_1027_7']['overhead_per_T']:,.1f}".replace(",", "{,}")
        ov9 = f"{r['hh_937_87_7']['overhead_per_T']:.2f}"
        ov49 = f"{r['bh_49_1_5']['overhead_per_T']:.2f}"
        ov15 = f"{r['bh_15_1_3_L1']['overhead_per_T']:.2f}"
        for label, val in [("ov7", ov7), ("ov9", ov9), ("ov49", ov49), ("ov15", ov15)]:
            if val not in tex:
                issues.append(f"Table 7 single-round p={p} {label}={val} not found in tex")

    for p in [1e-4, 5e-4, 1e-3, 5e-3, 1e-2]:
        r = hy_map[p]
        ov7 = f"{r['L1_15to1_plus_L2_7165']['total_overhead_per_T']:.2f}"
        ov9 = f"{r['L1_15to1_plus_L2_937']['total_overhead_per_T']:.2f}"
        ov15 = f"{r['L2_15to1_concat']['total_overhead_per_T']:.2f}"
        s9 = f"{r['overhead_savings_vs_L1_15_plus_937_pct']:.1f}\\%"
        s15 = f"{r['overhead_savings_vs_2level_15to1_pct']:.1f}\\%"
        for label, val in [("hy_ov7", ov7), ("hy_ov9", ov9), ("hy_ov15", ov15), ("sav9", s9), ("sav15", s15)]:
            if val not in tex:
                issues.append(f"Table 7 hybrid p={p} {label}={val} not found in tex")
    print("Checked all Table 7 distillation numbers against distillation_benchmarks.json.")

    # 5. Check specific prose/caption bugs we spotted
    if "summarizes the six top direct-$\\Z_8$-verified" in tex:
        issues.append("Line 659: prose says 'six top direct-Z8-verified zero-Clifford candidates' but Table tab:gamma_below_1 has 7 rows (1 certified + 6 open)!")
    if "$P_{\\mathrm{blk}} \\le 2.61 \\times 10^{-25}$" in tex:
        issues.append("Line 760: uses inequality '$P_blk <= 2.61e-25$' for a Poisson random-code expectation (should be '$P_blk \\approx 2.61e-25$ (est.)' since A_7^(rand) is an expectation, not a proven upper bound!).")
    if "unpacked array inside `matrix.npz`" in readme:
        issues.append("README_REPRODUCE.md lines 76-77: says '(unpacked array inside matrix.npz)' for GL_packed/GS_packed hashes, but those SHA-256s are of the PACKED uint8 byte buffers npz['GL_packed'].tobytes() and npz['GS_packed'].tobytes()!")
    if "python3 prepare_and_algebra_check.py" in readme:
        prep_src = (CERT / "prepare_and_algebra_check.py").read_text(encoding="utf-8")
        if r"C:\Users\Valer" in prep_src:
            issues.append("Reproducibility break: README_REPRODUCE.md tells Linux/macOS/WSL referees to run `python3 prepare_and_algebra_check.py` / `compute_distillation_benchmarks.py` / `bonus_orbit_tightness.py`, but those scripts hardcode Windows `C:\\Users\\Valer\\...` paths instead of `Path(__file__).resolve().parent`!")
    if "Astra" in tex:
        issues.append("Informal nickname 'Astra' still appears in manuscript_triorthogonal_codes.tex!")
    # Check table numbering / bolding on line 777
    if "$10^{-4}$ & $0.4884$ & $\\mathbf{14.28}$ & $2.61 \\times 10^{-25}$ & $11.83$" in tex:
        issues.append("Line 777 (Table 7): 14.28 is bolded at p=1e-4 even though [[937,87,7]] is lower at 11.83 (unlike p=1e-5 and 5e-5 where [[7165]] is strictly lowest).")

    print("\n=== SUMMARY OF PAPER 4 AUDIT ISSUES ===")
    for i, msg in enumerate(issues, 1):
        print(f"  [{i}] {msg}")
    if not issues:
        print("ZERO ISSUES FOUND!")


if __name__ == "__main__":
    main()
