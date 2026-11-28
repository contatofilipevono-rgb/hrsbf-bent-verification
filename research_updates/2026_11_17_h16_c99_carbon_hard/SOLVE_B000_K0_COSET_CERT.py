#!/usr/bin/env python3
"""Certify K=0 exclusions by exact diagonal-coset balance projections.

Write x=(u,u+z) and G_z=sum_u (-1)^f(x). Summing AC over all
diagonal shifts gives sum_z G_z**2. Bentness gives 65536 for
that sum. The zero diagonal is checked on the physical chart;
G_0=256 uses up the full sum, so G_z=0 for every nonzero z.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import time

from SOLVE_B000_K0_RECERT_GAPS import b09, diag_v2
from SOLVE_B000_K0_COSET_PROJECTION import project
from SOLVE_B000_K0_WESS_REPLAY import ROOT_SHA, Replay, assignments, digest, require, s19
from k0_balance_fallback import make_fibers


def direct_histogram(terms, pivots, max_rank=12):
    affine = Counter()
    for mask, weight in terms.items():
        constant = 0
        for p, (form, rhs) in pivots.items():
            if mask & (1 << p):
                mask ^= form
                constant ^= rhs
        affine[mask] += -weight if constant else weight
    support = {m: coeff for m, coeff in affine.items() if coeff}
    reduced = s19.strict_rref_masks(list(support))
    free = sorted(reduced)
    if len(free) > max_rank:
        return None
    # Set nonpivots to zero. RREF makes each quotient coordinate
    # equal to the corresponding free variable at this lift.
    require(all(sum(row >> q & 1 for q in free) == 1 and row >> p & 1
                for p, row in reduced.items()), "Invalid projected RREF")
    hist = []
    for point in range(1 << len(free)):
        x = sum(1 << q for j, q in enumerate(free) if point >> j & 1)
        for p, (form, rhs) in pivots.items():
            require(all(not (form >> q & 1) for q in pivots if q != p)
                    and form >> p & 1, "Invalid cascade RREF")
            x |= ((form & x).bit_count() % 2 ^ rhs) << p
        hist.append(sum(-weight if (mask & x).bit_count() % 2 else weight
                        for mask, weight in terms.items()))
    return {"forms_hex": [hex(reduced[p]) for p in free], "signed_sums": hist,
            "signed_characters": {hex(m): c for m, c in sorted(support.items())}}


def prove(replay, fibers, rb):
    state = replay.cascade(replay.eta_state, assignments(replay.fix, rb))
    if state["closed_unsat"]:
        return {"rb": rb, "method": "cascade_contradiction", "reason": state["closed_by"]}
    if "_lin_pivs" not in state:
        return {"rb": rb, "method": "open", "reason": "cascade_round_limit"}
    profiles = {}
    for z in (255, 85, 51, 17, 119, 1):
        terms = fibers[z]
        candidate = project(terms, state["_lin_pivs"], 12)
        profiles[z] = candidate
        if candidate.get("balanced_assignments") == 0:
            witness = direct_histogram(terms, state["_lin_pivs"])
            require(witness is not None and len(witness["forms_hex"]) == candidate["rank"]
                    and all(witness["signed_sums"])
                    and min(map(abs, witness["signed_sums"])) == candidate["min_absolute"],
                    "Direct lifting and FWHT disagree")
            return {"rb": rb, "method": "coset_balance_impossible", "z": z, "profile": candidate,
                    "projection": witness, "affine_pivots": [[p, hex(m), b]
                    for p, (m, b) in sorted(state["_lin_pivs"].items())]}
    return {"rb": rb, "method": "open", "profiles": profiles}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--eta", type=int, required=True)
    p.add_argument("--shard", type=int, required=True)
    p.add_argument("--shards", type=int, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    require(0 <= args.shard < args.shards, "Invalid shard")
    replay = Replay(args.eta, deadline=time.monotonic() + 1800, max_depth=1)
    _, origin, basis = b09.build_pure_111_basis(0, 0, 0)
    require(origin == 0, "Expected linear physical chart")
    fibers = make_fibers(diag_v2.build_orbits_116(), basis, lambda c:
                         sum(((v & c).bit_count() % 2) << j for j, v in enumerate(basis)))
    selected = sorted(replay.opened)[args.shard::args.shards]
    require(selected, "Empty shard")
    results = []
    for rb in selected:
        result = prove(replay, fibers, rb)
        results.append(result)
        print("COSET_LEAF", args.eta, rb, result["method"], result.get("z"), flush=True)
    report = {"eta_rep": args.eta, "root_sha256": ROOT_SHA, "fix_sha256": replay.fix_sha,
              "shard": args.shard, "shards": args.shards, "selected": selected, "results": results,
              "open_survivors": [r["rb"] for r in results if r["method"] == "open"],
              "conditional_on": "C5", "verify_subst": True}
    report["sha256"] = digest(report)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("COSET_SUMMARY", json.dumps({k: v for k, v in report.items() if k != "results"}), flush=True)


if __name__ == "__main__":
    main()
