#!/usr/bin/env python3
"""Merge C5-free repair proofs into their exact archived affine partitions."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from VERIFY_B011_CLASS2_CLASS3A import digest, require, save, validate
import VERIFY_B011_CLASS3B_CLASS4 as archive

BASE = "b011_iii_iv_shards"
EVIDENCE = "b011_iii_iv_replay_evidence"


def authenticate(row):
    require(row["sha256"] == digest({k: v for k, v in row.items() if k != "sha256"}),
            "Invalid replay SHA-256")
    require(row["cell"] == "B0_11" and row["c99"] == 0 and row["force_k"] == -1
            and row["verify_subst"] is True and not row.get("diagnostic_only"), "Invalid replay scope")


def merge(prior, patches, evidence):
    authenticate(prior)
    validate(prior)
    used = {}
    replacements = {}
    sources = []
    for patch in patches:
        authenticate(patch)
        keys = ("cell", "e", "profile", "digit", "shard", "shards")
        require(all(patch[k] == prior[k] for k in keys), "Replay case differs")
        if patch.get("early"):
            validate(patch)
            return patch
        require(patch["prior_sha256"] == prior["sha256"]
                and patch["base_pivots_sha256"] == prior["base_pivots_sha256"]
                and patch["fix_forms"] == prior["fix_forms"] and patch["k_fix"] == prior["k_fix"],
                "Replay affine partition differs")
        part, parts = patch["part"], patch["parts"]
        require(0 <= part < parts and part not in used and all(n == parts for n in used.values()),
                "Overlapping replay part")
        used[part] = parts
        domain = prior["open_survivors"]
        if "prior_parity_filter" in patch:
            filt = patch["prior_parity_filter"]
            mask = filt["mask"]
            require(filt["rhs"] == 0 and 0 < mask < (1 << prior["k_fix"]), "Invalid prior parity filter")
            domain = [v for v in domain if ((v & mask).bit_count() & 1) == 0]
        domain = domain[part::parts]
        rows = patch["results"]
        require(patch["selected"] == domain and [r["rb"] for r in rows] == domain[:len(rows)],
                "Replay assignment mismatch")
        continued = patch.get("continuation_forms", [])
        if continued:
            span = {0}
            for value in prior["fix_forms"] + continued:
                f = int(value, 16)
                require(f not in span, "Dependent continuation")
                span |= {x ^ f for x in span}
            for row in rows:
                if row["method"] == "open":
                    continue
                require(row["method"] == "rescue" and row["forms_hex"] == continued,
                        "Incorrect continuation certificate")
                children = row["continuation_children"]
                expect = [row["rb"] | (i << prior["k_fix"]) for i in range(1 << len(continued))]
                require([x["rb"] for x in children] == expect and
                        all(x["method"] != "open" for x in children), "Incomplete continuation proof")
        closed = {r["rb"]: r for r in rows if r["method"] != "open"}
        require(patch["open_survivors"] == sorted(set(domain) - closed.keys()), "Incorrect replay remainder")
        require(not (replacements.keys() & closed.keys()), "Duplicate replacement")
        replacements.update(closed)
        sources.append(patch["sha256"])
        save(evidence / f"{patch['sha256']}.json", patch)
    if not replacements:
        return prior
    save(evidence / f"{prior['sha256']}.json", prior)
    inherited = {r["rb"]: r for r in prior["results"]}
    rows = [replacements.get(v) or inherited.get(v) or
            {"rb": v, "method": "open", "reason": "unprocessed original assignment"}
            for v in prior["selected"]]
    current = {k: v for k, v in prior.items() if k not in {"sha256", "method_counts"}}
    current.update(results=rows, open_survivors=[r["rb"] for r in rows if r["method"] == "open"],
                   replay_evidence={"prior": prior["sha256"], "sources": sorted(sources)})
    current["sha256"] = digest(current)
    validate(current)
    return current


def merge_remainder(prior, patches, evidence):
    authenticate(prior)
    validate(prior)
    if not patches:
        return prior
    basis = [int(f, 16) for f in prior["fix_forms"]]
    combinations = {0: 0}
    for i, form in enumerate(basis):
        combinations.update({p ^ form: q | (1 << i) for p, q in list(combinations.items())})
    count = patches[0]["shards"]
    common = None
    records, sources = [], []
    seen = set()
    for patch in sorted(patches, key=lambda x: x["shard"]):
        require("w12_section" not in patch, "Sector results require a dedicated cover verifier")
        authenticate(patch)
        validate(patch)
        require(tuple(patch[k] for k in ("e", "profile", "digit"))
                == tuple(prior[k] for k in ("e", "profile", "digit")), "Wrong remainder profile")
        equations = patch.get("remainder_constraints")
        if patch.get("early") and equations is None:
            return {**patch, "shards": 1, "shard": 0, "sha256": digest({
                **{k: v for k, v in patch.items() if k != "sha256"}, "shards": 1, "shard": 0})}
        require(equations and patch["prior_sha256"] == prior["sha256"]
                and patch["base_pivots_sha256"] == prior["base_pivots_sha256"],
                "Remainder lacks its archived root")
        if common is None:
            common = equations
        require(equations == common, "Different remainder domains")
        for form, rhs in equations:
            mask = combinations.get(int(form, 16))
            require(mask is not None and rhs in (0, 1)
                    and all((mask & a).bit_count() % 2 == rhs for a in prior["open_survivors"]),
                    "Remainder condition excludes an unresolved assignment")
        shard = patch["shard"]
        require(patch["shards"] == count and 0 <= shard < count and shard not in seen,
                "Invalid remainder shard")
        seen.add(shard)
        records.append({"fix_forms": patch.get("fix_forms", []), "early": patch.get("early")})
        sources.append(patch["sha256"])
        save(evidence / f"{patch['sha256']}.json", patch)
    prefix = archive.verify_partition_cover(records, count)
    if not prefix["complete"] or any(p["open_survivors"] for p in patches):
        return prior
    save(evidence / f"{prior['sha256']}.json", prior)
    current = {k: prior[k] for k in (
        "cell", "e", "profile", "digit", "force_k", "c99", "verify_subst", "shard", "shards",
        "base_pivots_sha256", "empty_images")}
    current.update(early={"method": "verified remainder partition"},
                   remainder_evidence={"prior": prior["sha256"], "sources": sources,
                                       "conditions": common, "partition_cover": prefix},
                   open_survivors=[])
    current["sha256"] = digest(current)
    validate(current)
    return current


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--certs", type=Path, required=True)
    p.add_argument("--downloads", type=Path, required=True)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--run-id", type=int, required=True)
    p.add_argument("--affine-remainder", action="store_true")
    args = p.parse_args()
    plan = json.loads(args.plan.read_text())
    patches = [json.loads(x.read_text()) for x in args.downloads.glob("*/report.json")]
    evidence = args.certs / EVIDENCE
    evidence.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as temp:
        root = Path(temp)
        for e, cases in plan.items():
            for case in cases:
                profile, digit, shards = case["profile"], case["digit"], case["shards"]
                tag = profile.replace("+", "p").replace("-", "m")
                for shard in range(shards):
                    name = f"b011_e{int(e):02d}_{tag}_digit{digit}_s{shard:02d}"
                    original = args.certs / BASE / (name + ".json")
                    require(original.is_file(), f"Missing archived case {name}")
                    prior = json.loads(original.read_text())
                    matches = [x for x in patches if (x["e"], x["profile"], x["digit"])
                               == (int(e), profile, digit)]
                    if args.affine_remainder:
                        require(shards == 1, "Remainder merge needs one archived parent")
                        row = merge_remainder(prior, matches, evidence)
                    else:
                        row = merge(prior, [x for x in matches if x["shard"] == shard], evidence)
                    out = root / name
                    out.mkdir()
                    save(out / "report.json", row)
        sys.argv = ["verify", "--downloads", temp, "--certs", str(args.certs),
                    "--plan", str(args.plan), "--run-id", str(args.run_id)]
        archive.main()


if __name__ == "__main__":
    main()
