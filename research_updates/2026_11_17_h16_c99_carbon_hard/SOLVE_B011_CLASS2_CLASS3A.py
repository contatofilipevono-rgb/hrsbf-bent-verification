#!/usr/bin/env python3
"""Exhaustive C5-free branches for B0_11 Class II and Class III alpha."""
import argparse
from collections import Counter, defaultdict
import ctypes
import hashlib
import json
from pathlib import Path

import numpy as np

import SOLVE_B011_GAMMA_INJECT as gamma
import SOLVE_B111_B011_POISSON_ALGEBRA as poisson
import SOLVE_STEP45A_B000_PARALLEL_CLOSER as minrank
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as affine
import SOLVE_STEP63A_EXACT_AUTOCORR_PARSEVAL_MOD32_64 as ac

CLASS_II = (2, 8, 34, 40, 87, 93, 119, 125, 15, 27, 47, 59)
CLASS_III_ALPHA = {5: 8, 22: 8, 37: 10, 54: 10}
ALPHA = ((-128, -128), (-128, 128))
BETA = ((128, 0),)
Z_PROFILE = (255, 85)
Z_GAMMA = (255, 85, 51, 17, 119)
MASK64 = (1 << 64) - 1
ROOT = Path(__file__).parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit
        mask ^= bit


def image(env, state, zs):
    """Return all truth-table evaluation characters in the affine chart."""
    variables = [i for i in range(111) if i not in state["_lin_pivs"]]
    origin, basis, _, _ = affine.build_affine_tt_basis(
        env["o_tt_111"], env["b_tt_111"], state["_lin_pivs"], variables)
    result = {}
    for z in zs:
        points = [u | ((u ^ z) << 8) for u in range(256)]
        weights = Counter()
        raw = []
        for word, value in zip(basis[:, points].T, origin[points]):
            mask = sum(1 << variables[int(i)] for i in np.flatnonzero(word))
            weights[mask] += 1 if value == 0 else -1
            raw.append(mask)
        result[z] = (raw, {mask: count for mask, count in weights.items() if count})
    return origin, basis, variables, result


def coordinates(chars):
    return minrank.s19.strict_rref_masks(list(chars))


def projected_spectrum(weights, pivots):
    free = sorted(pivots)
    hist = np.zeros(1 << len(free), dtype="<i2")
    for mask, weight in weights.items():
        positions = [i for i, p in enumerate(free) if mask >> p & 1]
        change = mask
        for i in positions:
            change ^= pivots[free[i]]
        require(change == 0, "Projection does not span character")
        hist[sum(1 << i for i in positions)] = weight
    for bit in range(len(free)):
        n = 1 << bit
        view = hist.reshape(-1, 2 * n)
        left, right = view[:, :n].copy(), view[:, n:].copy()
        view[:, :n], view[:, n:] = left + right, left - right
    return hist


def short_profile(tables, targets):
    pivots = coordinates({m for z in Z_PROFILE for m in tables[z][0]})
    require(len(pivots) <= 14, "Unexpected profile image dimension")
    a, b = (projected_spectrum(tables[z][1], pivots) for z in Z_PROFILE)
    counts = Counter(zip(map(int, a), map(int, b)))
    return {"rank": len(pivots), "domain": len(a),
            "image": [[*pair, n] for pair, n in sorted(counts.items())],
            "admissible": sum(counts[t] for t in targets)}


def exact_gamma_rows(rows, tables, targets, lib9, tbl):
    """Check generators on every target point, including the whole projection kernel."""
    pivots = coordinates({m for z in Z_GAMMA for m in tables[z][1]})
    require(len(pivots) <= 24, f"Gamma target joint rank {len(pivots)} exceeds exact audit budget")
    free = sorted(pivots)
    allowed = np.ones(1 << len(free), dtype=np.bool_)
    for z in Z_GAMMA:
        allowed &= projected_spectrum(tables[z][1], pivots) == targets[z]
    points = np.flatnonzero(allowed).astype(np.uint32)
    if not len(points):
        return [], {"rank": len(pivots), "admissible": 0, "accepted": 0, "rejected": 0}

    nwords = tbl["n_col_words"]
    buffer = (ctypes.c_uint64 * (len(rows) * nwords))()
    for i, row in enumerate(rows):
        minrank.s9.pset_to_row(row, buffer, i, tbl)
    for p, form in pivots.items():
        mask = form ^ (1 << p)
        if mask:
            lib9.subst_one_linear_var_batch(
                buffer, len(rows), nwords, tbl["n"], tbl["off2"], tbl["off1"], tbl["off0"],
                tbl["col2_base"], tbl["col3_base"], tbl["col_deg"], tbl["col_v0"], tbl["col_v1"],
                p, mask & MASK64, mask >> 64, 0)
    qmask = sum(1 << p for p in free)
    flags = {1 << p: 1 << i for i, p in enumerate(free)}
    monomial_values = {}
    accepted = []
    for i, row in enumerate(rows):
        by_kernel = defaultdict(int)
        for term in minrank.s9.row_to_pset(buffer, i, tbl):
            coord = sum(flags[b] for b in bits(term & qmask))
            if coord not in monomial_values:
                word = np.packbits((points & coord) == coord, bitorder="little").tobytes()
                monomial_values[coord] = int.from_bytes(word, "little")
            by_kernel[term & ~qmask] ^= monomial_values[coord]
        # Distinct squarefree kernel monomials are independent as Boolean functions.
        if not any(by_kernel.values()):
            accepted.append(row)
    return accepted, {"rank": len(free), "admissible": len(points), "accepted": len(accepted),
                      "rejected": len(rows) - len(accepted)}


def cascade(state, extra, lib9, tbl, rounds):
    return minrank.s9.run_branch_cascade(
        lib9, state["_buf"], state["_quad_ids"], state["_cub_ids"], state["_lin_pivs"],
        extra, tbl, max_xl_rounds=rounds, verify_subst=True)


def residual_proof(env, state, targets):
    _, _, _, tables = image(env, state, targets)
    for z, target in targets.items():
        _, weights = tables[z]
        pivots = coordinates(weights)
        if len(pivots) > 18:
            continue
        hist = projected_spectrum(weights, pivots)
        if not np.any(hist == target):
            return {"method": "coset", "z": z, "target": target, "rank": len(pivots),
                    "basis_hex": [hex(pivots[p]) for p in sorted(pivots)],
                    "characters": sorted((hex(mask), w) for mask, w in weights.items()),
                    "histogram": [[int(v), int(n)] for v, n in zip(*np.unique(hist, return_counts=True))],
                    "spectrum_sha256": hashlib.sha256(hist.tobytes()).hexdigest()}
    return None


def branch_proof(state, env, forms, rb, targets, lib9, tbl, rescue):
    sub = cascade(state, [(f, rb >> i & 1) for i, f in enumerate(forms)], lib9, tbl, 25)
    if not sub["closed_unsat"] and "_quad_ids" not in sub:
        sub = cascade(state, [(f, rb >> i & 1) for i, f in enumerate(forms)], lib9, tbl, 80)
    if sub["closed_unsat"]:
        return {"rb": rb, "method": "cascade", "reason": sub["closed_by"]}
    if "_quad_ids" not in sub:
        return {"rb": rb, "method": "open", "reason": "cascade rounds exhausted"}
    # A cheap affine projection can dispatch cubic-only residues.
    if "joint" in targets:
        _, _, _, tables = image(env, sub, Z_PROFILE)
        joint = short_profile(tables, set(targets["joint"]))
        if not joint["admissible"]:
            return {"rb": rb, "method": "empty_joint_image", **joint}
    else:
        proof = residual_proof(env, sub, targets)
        if proof:
            return {"rb": rb, **proof}
    secondary = minrank.s16.reduce_forms_mod_pivs(rescue, sub["_lin_pivs"])[:2]
    if secondary:
        leaves = []
        for j in range(1 << len(secondary)):
            child = cascade(sub, [(f, j >> i & 1) for i, f in enumerate(secondary)], lib9, tbl, 25)
            if not child["closed_unsat"]:
                break
            leaves.append(child["closed_by"])
        if len(leaves) == 1 << len(secondary):
            return {"rb": rb, "method": "rescue", "forms_hex": list(map(hex, secondary)), "reasons": leaves}
    return {"rb": rb, "method": "open", "dim": 111 - len(sub["_lin_pivs"]),
            "quadratics": len(sub["_quad_ids"]), "cubics": len(sub["_cub_ids"])}


def run(args):
    e, label = args.e, args.profile
    is_gamma = label in gamma.GAMMA_TARGETS
    require((e in CLASS_II and is_gamma) or (e in CLASS_III_ALPHA and label == "alpha"),
            "Representative outside assigned scope")
    require(0 <= args.shard < args.shards, "Invalid shard")
    libs = poisson.compile_c_libs()
    _, lib9, _, lib_sh, lib_ac, lib_d4, _ = libs
    env = poisson.build_cell_root_sound("B0_11", libs)
    require(env["c99"] == 0 and env["force_k"] == -1, "Incorrect C5-free root")
    tbl = env["tbl"]
    base = poisson.fix_a14_fiber(env, e, lib9)
    report = {"cell": "B0_11", "e": e, "profile": label, "c99": 0, "force_k": -1,
              "verify_subst": True, "shard": args.shard, "shards": args.shards}
    if base["closed_unsat"]:
        return {**report, "early": {"method": "base", "reason": base["closed_by"]}, "open_survivors": []}
    origin, basis, variables, tables = image(env, base, Z_GAMMA if is_gamma else Z_PROFILE)
    report["base_pivots_sha256"] = digest(sorted(base["_lin_pivs"].items()))
    admissible = {(0, 64)} if is_gamma else set(ALPHA)
    if is_gamma:
        report["empty_images"] = {"alpha": short_profile(tables, ALPHA), "beta": short_profile(tables, BETA)}
        require(all(p["admissible"] == 0 for p in report["empty_images"].values()), "Nonempty alpha or beta image")
    ideal = poisson.extract_poisson_joint_ideal(origin, basis, variables, admissible, max_deg=3, seed=10400 + e)
    if ideal.get("closed_directly"):
        return {**report, "early": short_profile(tables, admissible), "open_survivors": []}
    low, high = [], []
    if is_gamma:
        targets = {z: gamma.GAMMA_TARGETS[label][z] for z in Z_GAMMA}
        injector = ROOT / "gamma_inj" / f"inj_e{e}_{label}.json"
        require(injector.is_file(), f"Missing injector {injector.name}")
        raw = json.loads(injector.read_text(encoding="utf-8"))[str(e)]
        rows = [{1 << v for v in vs} | ({0} if rhs else set()) for vs, rhs in raw["lin"]]
        for generator in raw["polys"]:
            monomials = Counter(sum(1 << v for v in set(m)) for m in generator)
            rows.append({m for m, n in monomials.items() if n % 2})
        require(all(all(m >> 111 == 0 and m.bit_count() <= 3
                        and all(b.bit_length() - 1 in variables for b in bits(m)) for m in row)
                    for row in rows), "Invalid gamma monomial")
        accepted, audit = exact_gamma_rows(rows, tables, targets, lib9, tbl)
        report["gamma_audit"] = {**audit, "source_sha256": hashlib.sha256(injector.read_bytes()).hexdigest()}
        if audit["admissible"] == 0:
            return {**report, "early": {"method": "empty_gamma_joint_image"}, "open_survivors": []}
        low = [p for p in accepted if max(map(int.bit_count, p), default=0) <= 2]
        high = [p for p in accepted if max(map(int.bit_count, p), default=0) == 3]
    else:
        targets = {"joint": ALPHA}
    state = base
    for name, equations in (("degree2", low + ideal["psets_le2"]), ("degree3", high + ideal["psets_deg3"])):
        state, _ = affine.inject_psets_into_s9(state, equations, lib9, tbl)
        if state["closed_unsat"]:
            return {**report, "early": {"method": name, "reason": state["closed_by"]}, "open_survivors": []}
    orig, bf, active, _ = image(env, state, ())
    out = {}
    ac.run_autocorr_and_parseval_suite(
        orig, bf, active, state, env["all_shifts_u16"], env["all_shifts_py"], env["d8_shifts"],
        env["struct_set"], env["struct_indices"], env["c8_idx_256"], env["z_reps_36"], env["z_reps_py"],
        lib_ac, lib_d4, lib9, tbl, env["coord_subs"], tag=f"B0_11_e{e}_{label}",
        seed=11700 + e, vq_ctx=None, do_deg4_compare=False, out_states=out)
    state = out.get("sub_ac", state)
    if state["closed_unsat"]:
        return {**report, "early": {"method": "AC180", "reason": state["closed_by"]}, "open_survivors": []}
    k = 8 if is_gamma else CLASS_III_ALPHA[e]
    info = minrank.extract_minrank_basis_for_state(
        f"B0_11_e{e}_{label}", state, lib9, lib_sh, tbl, rng_seed=11800 + e if is_gamma else 10600 + e * 100)
    forms, rescue, fix_hash = minrank.build_fix_and_rescue_forms(info, k)
    require(len(minrank.s19.strict_rref_masks(forms)) == k, "Dependent branch forms")
    selected = list(range(args.shard, 1 << k, args.shards))
    report.update(k_fix=k, fix_forms=list(map(hex, forms)), fix_sha256=fix_hash, selected=selected,
                  conditioned_state=gamma.state_sig(state))
    report["conditioned_sha256"] = digest([sorted(state["_lin_pivs"].items()),
        [sorted(minrank.s9.row_to_pset(state["_buf"], i, tbl))
         for i in state["_quad_ids"] + state["_cub_ids"]]])
    results = []
    for rb in selected:
        r = branch_proof(state, env, forms, rb, targets, lib9, tbl, rescue)
        results.append(r)
        print("BRANCH_RESULT", e, label, rb, r["method"], flush=True)
        checkpoint(args.out, {**report, "results": results,
                   "open_survivors": sorted(set(selected) - {x["rb"] for x in results if x["method"] != "open"})})
    return {**report, "results": results, "open_survivors": [x["rb"] for x in results if x["method"] == "open"]}


def checkpoint(path, report):
    payload = {**report, "sha256": digest(report)}
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--e", type=int, required=True)
    p.add_argument("--profile", required=True)
    p.add_argument("--shard", type=int, required=True)
    p.add_argument("--shards", type=int, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    result = run(args)
    checkpoint(args.out, result)
    print("SUMMARY", json.dumps({k: v for k, v in result.items() if k != "results"}), flush=True)


if __name__ == "__main__":
    main()
