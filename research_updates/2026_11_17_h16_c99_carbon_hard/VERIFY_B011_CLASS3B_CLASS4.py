#!/usr/bin/env python3
"""Validate and archive C5-free Class III and IV results."""
import argparse
import json
from pathlib import Path

from VERIFY_B011_CLASS2_CLASS3A import digest, require, save, validate, verify_partition_cover

III = (5, 22, 37, 54)
IV = (13, 19, 45, 51)
BETA = ("h8", "h4", "h5", "h14", "h15")
GAMMA = ("gamma+", "gamma-")


def gather(target, rows, e, profile, digit, n):
    selected = sorted((r for r in rows if (r["e"], r["profile"], r["digit"]) ==
                       (e, profile, digit)), key=lambda r: r["shard"])
    require(len({r["shard"] for r in selected}) == len(selected), "Duplicate shard")
    covered, records = [], []
    tag = profile.replace("+", "p").replace("-", "m")
    for row in selected:
        require(not row.get("diagnostic_only") and "w12_section" not in row,
                "A pilot or individual W12 sector cannot certify a full case")
        require(row["shards"] == n and 0 <= row["shard"] < n, "Unexpected shard manifest")
        proved = validate(row)
        if row.get("early", {}).get("method") != "base":
            expected = {"gamma"} if profile in BETA else {"alpha", "beta"}
            images = row.get("empty_images", {})
            require(set(images) == expected and all(p["admissible"] == 0 for p in images.values()),
                    "Missing empty-profile witness")
        name = f"b011_e{e:02d}_{tag}_digit{digit}_s{row['shard']:02d}.json"
        save(target / name, row)
        record = {"shard": row["shard"], "fix_forms": row.get("fix_forms", []),
                  "fix_sha256": row.get("fix_sha256"), "early": row.get("early"),
                  "file": f"{target.name}/{name}", "sha256": row["sha256"],
                  "covered": len(proved), "open_survivors": row["open_survivors"]}
        records.append(record)
        covered.extend(proved)
    prefix = verify_partition_cover(records, n)
    early = any(r["early"] and not r["open_survivors"] for r in records)
    missing = sorted(set(range(n)) - {r["shard"] for r in records})
    opens = [r["open_survivors"] for r in records]
    complete = early or (prefix["complete"] and not any(opens))
    return {"profile": profile, "digit": digit, "partition_cover": prefix,
            "missing_shards": missing, "shards": records, "complete": complete}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--downloads", type=Path, required=True)
    p.add_argument("--certs", type=Path, required=True)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--run-id", type=int, required=True)
    args = p.parse_args()
    source = [json.loads(f.read_text()) for f in sorted(args.downloads.glob("*/report.json"))]
    plan = json.loads(args.plan.read_text())
    target = args.certs / "b011_iii_iv_shards"
    target.mkdir(parents=True, exist_ok=True)
    mf = args.certs / "b011_closure_manifest.json"
    manifest = json.loads(mf.read_text())
    manifest.pop("sha256", None)
    progress = {e: entry for e, entry in manifest.get("class3b_class4", {}).items()
                if entry["verdict"] == "UNSAT"}
    manifest["class3b_class4"] = progress
    for e_text, cases in plan.items():
        e = int(e_text)
        require(e in III or e in IV, "Invalid class")
        names = BETA if e in III else GAMMA
        require(len(cases) == 2 * len(names)
                and {(x["profile"], x["digit"]) for x in cases} == {(n, d) for n in names for d in (0, 1)},
                "Plan must include both digit values of all profiles")
        reports = [gather(target, source, e, x["profile"], x["digit"], x["shards"]) for x in cases]
        complete = all(r["complete"] for r in reports)
        out = {"e": e, "cell": "B0_11", "force_k": -1, "c99": 0, "verify_subst": True,
               "class": "III" if e in III else "IV", "github_run": args.run_id, "cases": reports,
               "verdict": "UNSAT" if complete else "PARTIAL"}
        if e in III:
            alpha = f"cert_b011_class3_alpha_e{e:02d}_unsat.json"
            cert = json.loads((args.certs / alpha).read_text())
            h = cert.pop("sha256")
            require(digest(cert) == h and cert["verdict"] == "UNSAT" and cert["force_k"] == -1,
                    "Missing independent alpha closure")
            out["alpha_certificate"] = {"file": alpha, "sha256": h}
        stem = f"b011_class{3 if e in III else 4}_e{e:02d}"
        filename = f"cert_{stem}_unsat.json" if complete else f"progress_{stem}.json"
        save(args.certs / filename, {**out, "sha256": digest(out)})
        entry = {"file": filename, "scope": "all_profiles", "verdict": out["verdict"]}
        if complete:
            progress[e_text] = entry
            manifest["records"][e_text] = entry
        print(e, filename, sum(r["complete"] for r in reports), "/", len(reports))
    save(mf, {**manifest, "sha256": digest(manifest)})


if __name__ == "__main__":
    main()
