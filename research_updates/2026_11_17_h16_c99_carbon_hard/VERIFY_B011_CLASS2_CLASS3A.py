#!/usr/bin/env python3
"""Validate shard coverage and publish C5-free B0_11 certificates."""
import argparse
import hashlib
import json
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def save(path, x):
    path.write_text(json.dumps(x, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def validate(row):
    unsigned = {key: value for key, value in row.items() if key != "sha256"}
    require(digest(unsigned) == row["sha256"], "Shard digest mismatch")
    require(row["cell"] == "B0_11" and row["c99"] == 0 and row["force_k"] == -1
            and row["verify_subst"] is True, "Shard scope or substitution audit mismatch")
    if "early" in row:
        require(not row["open_survivors"], "Invalid early result")
        return []
    selected = list(range(row["shard"], 1 << row["k_fix"], row["shards"]))
    require(selected == row["selected"], "Expected a complete prefix partition")
    forms = [int(f, 16) for f in row["fix_forms"]]
    span = {0}
    for f in forms:
        require(f not in span, "Dependent partition form")
        span |= {f ^ v for v in span}
    require(len(forms) == row["k_fix"]
            and hashlib.sha256(",".join(map(hex, forms)).encode()).hexdigest()[:16] == row["fix_sha256"],
            "Wrong branch form hash")
    checked = [r["rb"] for r in row["results"]]
    require(checked == selected[:len(checked)], "Missing or duplicated results")
    closed = []
    for entry in row["results"]:
        method = entry["method"]
        require(method in {"cascade", "rescue", "coset", "empty_joint_image", "empty_gamma_joint_image", "empty_gamma_fibred_join", "open"}, "Unknown leaf method")
        if method == "cascade":
            require(entry["reason"], "Missing cascade reason")
        if method == "rescue":
            require(len(entry["reasons"]) == 1 << len(entry["forms_hex"]) and all(entry["reasons"]),
                    "Incomplete rescue partition")
        if method == "coset":
            require(sum(n for _, n in entry["histogram"]) == 1 << entry["rank"]
                    and all(v != entry["target"] for v, _ in entry["histogram"]),
                    "Coset image contains target")
        if method in {"empty_joint_image", "empty_gamma_joint_image", "empty_gamma_fibred_join"}:
            require(entry["admissible"] == 0, "Nonempty target image")
        if method != "open":
            closed.append(entry["rb"])
    require(sorted(set(selected) - set(closed)) == row["open_survivors"], "Invalid open list")
    return closed


def verify_partition_cover(records, n):
    """Check the actual affine prefix domains, even when MinRank tails vary."""
    if not records or len(records) != n:
        return {"complete": False, "proof": "missing shard"}
    if any(record.get("early") for record in records):
        return {"complete": True, "proof": "whole-profile contradiction"}
    require(n > 0 and n & (n - 1) == 0, "Expected power-of-two shard count")
    width = n.bit_length() - 1
    prefixes = [[int(f, 16) for f in r["fix_forms"][:width]] for r in records]
    if all(forms == prefixes[0] for forms in prefixes):
        return {"complete": True, "proof": "shared prefix forms",
                "prefix_forms": list(map(hex, prefixes[0]))}

    # It suffices to cover all assignments on the span of those forms.
    rows = {}
    for form in sorted(set(f for fs in prefixes for f in fs)):
        while form:
            p = form.bit_length() - 1
            if p not in rows:
                rows[p] = form
                break
            form ^= rows[p]
    if len(rows) > 16:
        return {"complete": False, "proof": "joint prefix dimension exceeds limit", "rank": len(rows)}
    masks = [1 << p for p in sorted(rows)]
    covered = 0
    for y in range(1 << len(masks)):
        x = sum(bit for i, bit in enumerate(masks) if y >> i & 1)
        covered += any(sum(((form & x).bit_count() % 2) << i
                           for i, form in enumerate(fs)) == shard
                       for shard, fs in enumerate(prefixes))
    return {"complete": covered == 1 << len(masks), "proof": "exact affine prefix union",
            "rank": len(masks), "covered": covered, "domain": 1 << len(masks)}


def summarize(e, profile, n, source, folder, suffix=""):
    found = [r for r in source if r["e"] == e and r["profile"] == profile]
    require(len({r["shard"] for r in found}) == len(found), "Duplicate shard")
    records = []
    common = None
    for row in sorted(found, key=lambda r: r["shard"]):
        require(row["shards"] == n and 0 <= row["shard"] < n, "Invalid shard index")
        closed = validate(row)
        keys = ("empty_images", "base_pivots_sha256")
        signature = {key: row[key] for key in keys if key in row}
        if common is None:
            common = signature
        require(common == signature, "Shards disagree on the conditioned system")
        label = profile.replace("+", "p").replace("-", "m")
        filename = f"b011_e{e:02d}_{label}{suffix}_s{row['shard']:02d}.json"
        save(folder / filename, row)
        records.append({"shard": row["shard"], "file": f"b011_shards/{filename}",
                        "sha256": row["sha256"], "covered": len(closed),
                        "conditioned_sha256": row.get("conditioned_sha256"),
                        "fix_forms": row.get("fix_forms", []), "fix_sha256": row.get("fix_sha256"),
                        "early": row.get("early"), "open_survivors": row["open_survivors"]})
    missing = sorted(set(range(n)) - {r["shard"] for r in records})
    survivors = sorted(set(y for r in records for y in r["open_survivors"]))
    result = {"profile": profile, "shards": records, "missing_shards": missing,
              "open_survivors": survivors, "partition_cover": verify_partition_cover(records, n),
              **(common or {})}
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--downloads", type=Path, required=True)
    p.add_argument("--certs", type=Path, required=True)
    p.add_argument("--run-id", type=int, required=True)
    p.add_argument("--alpha-downloads", type=Path)
    p.add_argument("--alpha-run", type=int)
    p.add_argument("--scale-class-II", action="store_true")
    p.add_argument("--injectors", type=Path)
    p.add_argument("--e8-refined", action="store_true")
    p.add_argument("--e40-refined", action="store_true")
    args = p.parse_args()
    source = [json.loads(p.read_text()) for p in sorted(args.downloads.glob("*/report.json"))]
    if args.alpha_downloads:
        source = [r for r in source if r["profile"] != "alpha"]
        source.extend(r for r in (json.loads(p.read_text()) for p in
                                  sorted(args.alpha_downloads.glob("*/report.json")))
                      if r["profile"] == "alpha")
    require(source, "No proof artifacts")
    folder = args.certs / "b011_shards"
    folder.mkdir(parents=True, exist_ok=True)
    scope = {2: {"gamma+": 8, "gamma-": 8}, 5: {"alpha": 4}, 22: {"alpha": 8},
             37: {"alpha": 16}, 54: {"alpha": 16}}
    manifest = {"cell": "B0_11", "force_k": -1, "c99": 0, "github_run": args.run_id,
                "source_commit": "0c43ac73874eac14037ca74be2ee019951d711a5",
                "class_III_alpha_run": args.alpha_run or args.run_id, "records": {}}
    path = args.certs / "b011_closure_manifest.json"
    if args.scale_class_II or args.e8_refined or args.e40_refined:
        scope = {8: {"gamma+": 4, "gamma-": 4}} if args.e8_refined else {
            e: {"gamma+": 2, "gamma-": 2} for e in (8, 34, 40, 87, 93, 119, 125, 15, 27, 47, 59)}
        if args.e40_refined:
            scope = {40: {"gamma+": 2, "gamma-": 2}}
        if path.exists():
            manifest = json.loads(path.read_text())
            manifest.pop("sha256", None)
            key = ("e8_refined_run" if args.e8_refined else
                   "e40_refined_run" if args.e40_refined else "class_II_scale_run")
            manifest[key] = args.run_id
    if args.injectors:
        args.injectors.mkdir(parents=True, exist_ok=True)
        by_profile = {}
        for artifact in sorted(args.downloads.glob("*/injector.json")):
            x = json.loads(artifact.read_text())
            sha = x.pop("sha256")
            require(digest(x) == sha, "Injector hash mismatch")
            key = x["e"], x["profile"]
            require(key not in by_profile or by_profile[key] == sha, "Generated injectors disagree")
            by_profile[key] = sha
            save(args.injectors / f"inj_e{x['e']}_{x['profile']}_compact.json", {**x, "sha256": sha})
    for e, profiles in scope.items():
        if args.scale_class_II and manifest["records"].get(str(e), {}).get("verdict") == "UNSAT":
            continue
        suffix = "_extra" if args.e8_refined else "_pinned" if args.e40_refined else ""
        rows = [summarize(e, profile, n, source, folder, suffix)
                for profile, n in profiles.items()]
        done = all(r["partition_cover"]["complete"] and not r["open_survivors"] for r in rows)
        full = "gamma+" in profiles
        if full and done:
            require(all(all(p["admissible"] == 0 and p["domain"] == 512
                            for p in row.get("empty_images", {}).values())
                        and set(row.get("empty_images", {})) == {"alpha", "beta"}
                        for row in rows), "Class II requires both empty projected profile images")
        record = {"e": e, "scope": "all_profiles" if full else "class_III_alpha",
                  "force_k": -1, "c99": 0, "verify_subst": True,
                  "github_run": args.run_id if full else (args.alpha_run or args.run_id), "profiles": rows,
                  "verdict": "UNSAT" if done else "PARTIAL"}
        stem = f"b011_e{e:02d}" if full else f"b011_class3_alpha_e{e:02d}"
        name = f"cert_{stem}_unsat.json" if done else f"progress_{stem}.json"
        save(args.certs / name, {**record, "sha256": digest(record)})
        manifest["records"][str(e)] = {"file": name, "verdict": record["verdict"], "scope": record["scope"]}
    save(args.certs / "b011_closure_manifest.json", {**manifest, "sha256": digest(manifest)})
    print(json.dumps(manifest["records"], sort_keys=True))


if __name__ == "__main__":
    main()
