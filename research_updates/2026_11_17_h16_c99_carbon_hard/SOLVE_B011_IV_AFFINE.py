#!/usr/bin/env python3
"""Class IV: verify a coarse partition, then refine its exact affine remainder."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from MERGE_B011_III_IV_REPLAYS import merge_remainder
from SOLVE_B011_CLASS3B_CLASS4 import remainder_constraints
from VERIFY_B011_CLASS2_CLASS3A import require, save, validate

ROOT = Path(__file__).resolve().parent


def solve(args, out, minutes, extra=()):
    cmd = ["timeout", "--kill-after=20s", f"{minutes}m", sys.executable, "-u",
           str(ROOT / "SOLVE_B011_CLASS3B_CLASS4.py"), "--e", str(args.e),
           "--profile", args.profile, "--digit", str(args.digit), "--kfix", "8",
           "--workers", "4", "--propagate", "--out", str(out), *extra]
    child = subprocess.run(cmd, check=False)
    if child.returncode:
        print("Solver exit", child.returncode, flush=True)
    if not out.is_file():
        return None
    report = json.loads(out.read_text())
    validate(report)
    return report


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--e", type=int, choices=(19, 45, 51), required=True)
    p.add_argument("--profile", choices=("gamma+", "gamma-"), required=True)
    p.add_argument("--digit", type=int, choices=(0, 1), required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    evidence = args.out / "evidence"
    evidence.mkdir(exist_ok=True)
    initial = args.out / "initial.json"
    prior = solve(args, initial, 38, ["--direct-only"])
    require(prior is not None, "No auditable initial partition")
    report = prior
    if prior["open_survivors"]:
        eqs = remainder_constraints(prior)
        print("INITIAL OPEN", len(prior["open_survivors"]), "AFFINE CUTS", len(eqs), flush=True)
        if eqs:
            follow = solve(args, args.out / "remainder.json", 45,
                           ["--prior", str(initial), "--affine-remainder"])
            if follow is not None:
                report = merge_remainder(prior, [follow], evidence)
    save(args.out / "report.json", report)
    print("COVERAGE", args.e, args.profile, args.digit, len(report["open_survivors"]), flush=True)


if __name__ == "__main__":
    main()
