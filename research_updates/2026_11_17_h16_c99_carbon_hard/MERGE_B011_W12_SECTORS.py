#!/usr/bin/env python3
"""Combine a W12-compatible remainder and two checked affine sectors."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from MERGE_B011_III_IV_REPLAYS import authenticate
import VERIFY_B011_CLASS3B_CLASS4 as archive
from VERIFY_B011_CLASS2_CLASS3A import digest, require, save, validate


def combine(prior, reports, evidence):
    """Return the archived shard until both sectors are proved closed."""
    authenticate(prior)
    validate(prior)
    sectors = {}
    compatible = None
    for report in reports:
        authenticate(report)
        validate(report)
        require((report["e"], report["profile"], report["digit"], report["shard"], report["shards"])
                == (prior["e"], prior["profile"], prior["digit"], 0, 1), "Wrong sector scope")
        require(report["base_pivots_sha256"] == prior["base_pivots_sha256"],
                "Wrong affine fibre")
        info = report["w12_section"]
        value = info["value"]
        require(value in (0, 1) and value not in sectors, "Wrong or duplicate W12 sector")
        split = {5: 0x0e, 37: 0x4b, 54: 0x80}[prior["e"]]
        if prior["e"] == 54:
            require(info["bit"] == 7, "Wrong e54 selector")
        else:
            require(int(info["split_mask"], 16) == split, "Wrong split mask")
        points = report["w12"]["charts"][-1]["open_after"]
        require(points == sorted(set(points)) and set(points) <= set(prior["open_survivors"]),
                "Wrong W12 chart residual")
        if compatible is None:
            compatible = points
        require(compatible == points, "W12 sector roots disagree")
        subset = [v for v in compatible if (v & split).bit_count() % 2 == value]
        require(info["compatible_assignments"] == subset, "Sector excludes a W12-compatible point")
        if subset:
            require(report["prior_sha256"] == prior["sha256"], "Wrong archived root")
            span = {0: 0}
            for i, form in enumerate(prior["fix_forms"]):
                f = int(form, 16)
                require(f not in span, "Dependent archived partition")
                span.update({x ^ f: a | (1 << i) for x, a in list(span.items())})
            conditions = report["remainder_constraints"]
            require(conditions, "Missing sector equations")
            for form, rhs in conditions:
                mask = span.get(int(form, 16))
                require(mask is not None and rhs in (0, 1) and
                        all((v & mask).bit_count() % 2 == rhs for v in subset),
                        "Sector equation excludes a W12-compatible assignment")
        else:
            require(report["early"]["method"] == "empty W12 sector", "Missing empty-sector witness")
        sectors[value] = report
        save(evidence / f"{report['sha256']}.json", report)
    if sorted(sectors) != [0, 1] or any(r["open_survivors"] for r in sectors.values()):
        return prior
    save(evidence / f"{prior['sha256']}.json", prior)
    result = {k: prior[k] for k in ("cell", "e", "profile", "digit", "force_k", "c99",
                                    "verify_subst", "shard", "shards", "base_pivots_sha256",
                                    "empty_images")}
    result.update(early={"method": "verified exact W12 two-sector cover"},
                  open_survivors=[], w12_sector_evidence={
                      "prior": prior["sha256"], "compatible_assignments": compatible,
                      "sectors": [sectors[0]["sha256"], sectors[1]["sha256"]]})
    result["sha256"] = digest(result)
    validate(result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--downloads", type=Path, required=True)
    parser.add_argument("--certs", type=Path, required=True)
    parser.add_argument("--e", type=int, choices=(5, 37, 54), required=True)
    parser.add_argument("--run-id", type=int, required=True)
    args = parser.parse_args()
    reports = [json.loads(f.read_text()) for f in sorted(args.downloads.glob("*/report.json"))]
    by_case = {}
    for report in reports:
        require(report["e"] == args.e, "Unexpected representative in proof inputs")
        by_case.setdefault((report["profile"], report["digit"]), []).append(report)
    evidence = args.certs / "b011_iii_iv_replay_evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    plan = {str(args.e): [{"profile": name, "digit": digit, "shards": 1}
                          for name in archive.BETA for digit in (0, 1)]}
    with TemporaryDirectory() as temp:
        stage = Path(temp)
        # The baseline certificate stays referenced when its sectors are incomplete.
        for case in plan[str(args.e)]:
            profile, digit = case["profile"], case["digit"]
            name = f"b011_e{args.e:02d}_{profile}_digit{digit}_s00"
            source = args.certs / "b011_iii_iv_shards" / f"{name}.json"
            prior = json.loads(source.read_text())
            selected = by_case.get((profile, digit))
            row = combine(prior, selected, evidence) if selected else prior
            target = stage / name
            target.mkdir()
            save(target / "report.json", row)
        path = stage / "plan.json"
        save(path, plan)
        sys.argv = ["verify", "--downloads", str(stage), "--certs", str(args.certs),
                    "--plan", str(path), "--run-id", str(args.run_id)]
        archive.main()


if __name__ == "__main__":
    main()
