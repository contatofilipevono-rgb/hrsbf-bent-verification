#!/usr/bin/env python3
"""Exhaustive C5-free branches for B0_11 Class II and Class III alpha."""
import argparse
from collections import Counter
from itertools import combinations
import ctypes
import hashlib
import json
import multiprocessing
from pathlib import Path

import numpy as np

import SOLVE_B011_GAMMA_INJECT as gamma
import SOLVE_B111_B011_POISSON_ALGEBRA as poisson
import SOLVE_B111_S11_DEEP_AND_B011_IB8 as fibred
import SOLVE_STEP45A_B000_PARALLEL_CLOSER as minrank
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as affine
import SOLVE_STEP63A_EXACT_AUTOCORR_PARSEVAL_MOD32_64 as ac

CLASS_II = (2, 8, 34, 40, 87, 93, 119, 125, 15, 27, 47, 59)
CLASS_III_ALPHA = {5: 8, 22: 8, 37: 10, 54: 10}
ALPHA = ((-128, -128), (-128, 128))
BETA = ((128, 0),)
Z_PROFILE = (255, 85)
Z_GAMMA = (255, 85, 51, 17, 119)
ROOT = Path(__file__).parent
BRANCH_CONTEXT = None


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


def gamma_join(origin, basis, variables, targets):
    ps = {z: fibred.CosetProj(origin, basis, variables, z, max_wht_k=24)
          for z in (85, 51, 17, 119)}
    require(all(p.W is not None for p in ps.values()), "Coset projection rank exceeds exact budget")
    joined = fibred.from_proj(ps[85], targets[85])
    if not len(joined.pts):
        return None
    for z in (51, 17):
        joined, _, count = fibred.combine_js(joined, fibred.from_proj(ps[z], targets[z]), variables)
        require(joined is not None, f"Intermediate coset join exceeds budget: {count}")
        if not count:
            return None
    last = fibred.from_proj(ps[119], targets[119])
    if not len(last.pts):
        return None
    coords = fibred.pair_coords(joined, last, variables)
    ya, aa = coords["tr1"](joined.pts)
    yb, ab = coords["tr2"](last.pts)
    shared, ca = np.unique(ya, return_counts=True)
    other, cb = np.unique(yb, return_counts=True)
    _, i, j = np.intersect1d(shared, other, return_indices=True)
    cardinality = int(np.dot(ca[i], cb[j]))
    if not cardinality:
        return None
    return coords, np.stack([ya, aa], axis=1), np.stack([yb, ab], axis=1), cardinality


def exact_gamma_rows(rows, origin, basis, variables, targets, lib9, tbl, *, checked_extra=()):
    """Audit the shipped equations against the exact degree-three fibred-join ideal."""
    joined = gamma_join(origin, basis, variables, targets)
    if joined is None:
        return [], {"admissible": 0, "accepted": 0, "rejected": 0}, None
    coords, left, right, cardinality = joined
    c, ka, kb = (coords[key] for key in ("c", "ka", "kb"))
    k = c + ka + kb
    exe = fibred.compile_gf2id_exe()
    ideal2, log2 = fibred.ideal_fibred(exe, left, right, c, ka, kb, 2)
    ideal3, log3 = fibred.ideal_fibred(exe, left, right, c, ka, kb, 3)
    require(not ideal2["empty"] and not ideal3["empty"] and "verify: pts=" in log2 and "verify: pts=" in log3,
            "Incomplete fibred ideal verification")
    linear, quadratics = fibred.lift_le2_poly_masks_to_psets(ideal2["polys"], coords["forms_111"])
    _, minimum = fibred.filter_minimal_cubics_masks(ideal2["polys"], ideal3["polys"], k)
    compact = fibred.poly_masks_to_compact_cubics(minimum)
    expand = fibred.ssig.compile_compact_expander()
    buffer, count, _ = fibred.ssig.expand_compact_block_to_c_rows(
        coords["forms_111"], compact, {}, expand, lib9, tbl)
    cubics = [set(minrank.s9.row_to_pset(buffer, i, tbl)) for i in range(count)]
    generated = linear + quadratics + cubics
    generated_payload = {"linear_and_quadratic": [sorted(p) for p in linear + quadratics],
                         "projection_forms": coords["forms_111"], "compact_cubics": compact}
    common = {"rank": k, "admissible": cardinality, "degree2": len(ideal2["polys"]),
              "degree3": len(ideal3["polys"]), "verification": [log2, log3]}
    if rows is None and not checked_extra:
        info = {**common, "accepted": len(generated), "rejected": 0}
        print("EXACT_GAMMA_AUDIT", json.dumps(info), flush=True)
        return generated, info, generated_payload
    # Build span of the full degree-three ideal in the physical chart.
    # A shipped row is accepted only when exactly implied by this ideal.
    full_compact = fibred.poly_masks_to_compact_cubics(ideal3["polys"])
    full, n_full, _ = fibred.ssig.expand_compact_block_to_c_rows(
        coords["forms_111"], full_compact, {}, expand, lib9, tbl)
    width = 8 * tbl["n_col_words"]
    pivot_rows = {}
    for i in range(n_full):
        vector = int.from_bytes(ctypes.string_at(ctypes.byref(full, width * i), width), "little")
        while vector:
            p = vector.bit_length() - 1
            if p not in pivot_rows:
                pivot_rows[p] = vector
                break
            vector ^= pivot_rows[p]
    accepted = []
    row_buffer = (ctypes.c_uint64 * tbl["n_col_words"])()
    checks = rows if rows is not None else checked_extra
    for row in checks:
        ctypes.memset(row_buffer, 0, width)
        minrank.s9.pset_to_row(row, row_buffer, 0, tbl)
        vector = int.from_bytes(bytes(row_buffer), "little")
        while vector and (p := vector.bit_length() - 1) in pivot_rows:
            vector ^= pivot_rows[p]
        if not vector:
            accepted.append(row)
    info = {**common, "accepted": len(accepted), "rejected": len(checks) - len(accepted)}
    if rows is None:
        info["source_generated"] = len(generated)
        accepted = generated + accepted
    print("EXACT_GAMMA_AUDIT", json.dumps(info), flush=True)
    return accepted, info, generated_payload


def extra_gamma_equations(origin, basis, variables, targets, lib9, tbl):
    """Pull back exact low-degree vanishing ideals of the remaining γ cosets."""
    exe = fibred.compile_gf2id_exe()
    low, high, trace = [], [], []
    for z in (1, 15, 45):
        proj = fibred.CosetProj(origin, basis, variables, z, max_wht_k=26)
        if proj.W is None:
            trace.append({"z": z, "rank": proj.k, "status": "rank_limit"})
            continue
        points = np.flatnonzero(proj.W == targets[z])
        if not len(points):
            return [{0}], [], [{"z": z, "rank": proj.k, "status": "empty"}]
        ideal, log = fibred.ideal_points(exe, points, proj.k, 2, tag=f"extra_z{z:02x}_d2")
        require(not ideal["empty"] and "verify: pts=" in log, "Invalid coset ideal")
        linear, quads = fibred.lift_le2_poly_masks_to_psets(ideal["polys"], proj.forms)
        low.extend(linear + quads)
        row = {"z": z, "rank": proj.k, "points": len(points), "low": len(linear) + len(quads),
               "degree2_verification": log}
        if proj.k <= 21:
            ideal3, log3 = fibred.ideal_points(exe, points, proj.k, 3, tag=f"extra_z{z:02x}_d3")
            require(not ideal3["empty"] and "verify: pts=" in log3, "Invalid cubic coset ideal")
            _, minimal = fibred.filter_minimal_cubics_masks(ideal["polys"], ideal3["polys"], proj.k)
            compact = fibred.poly_masks_to_compact_cubics(minimal)
            if compact:
                expand = fibred.ssig.compile_compact_expander()
                buf, n, _ = fibred.ssig.expand_compact_block_to_c_rows(
                    proj.forms, compact, {}, expand, lib9, tbl)
                high.extend(set(minrank.s9.row_to_pset(buf, i, tbl)) for i in range(n))
            row["cubic_count"] = len(compact)
            row["degree3_verification"] = log3
        trace.append(row)
        print("EXTRA_GAMMA_IDEAL", json.dumps(row), flush=True)
    return low, high, trace


def cascade(state, extra, lib9, tbl, rounds):
    return minrank.s9.run_branch_cascade(
        lib9, state["_buf"], state["_quad_ids"], state["_cub_ids"], state["_lin_pivs"],
        extra, tbl, max_xl_rounds=rounds, verify_subst=True)


def residual_proof(env, state, targets, joint=False):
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
    if joint:
        # Small joint projections can rule out simultaneous targets even if
        # every individual projected image contains its target.
        candidates = []
        for width in (len(targets), 4, 3, 2):
            if width > len(targets):
                continue
            for zs in combinations(targets, width):
                pivots = coordinates({m for z in zs for m in tables[z][1]})
                if len(pivots) <= 16:
                    candidates.append((zs, pivots))
        for zs, pivots in candidates:
            matching = np.ones(1 << len(pivots), dtype=np.bool_)
            hashes = {}
            for z in zs:
                values = projected_spectrum(tables[z][1], pivots)
                matching &= values == targets[z]
                hashes[z] = hashlib.sha256(values.tobytes()).hexdigest()
            if not np.any(matching):
                return {"method": "empty_gamma_joint_image", "zs": list(zs), "rank": len(pivots),
                        "targets": {z: targets[z] for z in zs}, "admissible": 0, "hashes": hashes}
        origin, basis, variables, _ = image(env, state, ())
        if gamma_join(origin, basis, variables, targets) is None:
            return {"method": "empty_gamma_fibred_join", "zs": [85, 51, 17, 119],
                    "targets": {z: targets[z] for z in (85, 51, 17, 119)}, "admissible": 0}
    return None


def branch_proof(state, env, forms, rb, targets, lib9, tbl, rescue, joint=False, rescue_bits=2):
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
        proof = residual_proof(env, sub, targets, joint=joint)
        if proof:
            return {"rb": rb, **proof}
    red_rescue = minrank.s16.reduce_forms_mod_pivs(rescue, sub["_lin_pivs"])
    depths = [2] if rescue_bits <= 2 else [2, rescue_bits]
    for depth in depths:
        secondary = red_rescue[:depth]
        if not secondary:
            break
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


def solve_assigned_branch(rb):
    state, env, forms, targets, lib9, tbl, rescue, joint, rescue_bits = BRANCH_CONTEXT
    return branch_proof(state, env, forms, rb, targets, lib9, tbl, rescue, joint=joint, rescue_bits=rescue_bits)


def run(args):
    global BRANCH_CONTEXT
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
        rows = None
        if injector.is_file():
            raw = json.loads(injector.read_text(encoding="utf-8"))[str(e)]
            rows = [{1 << v for v in vs} | ({0} if rhs else set()) for vs, rhs in raw["lin"]]
            for generator in raw["polys"]:
                monomials = Counter(sum(1 << v for v in set(m)) for m in generator)
                rows.append({m for m, n in monomials.items() if n % 2})
            require(all(all(m >> 111 == 0 and m.bit_count() <= 3
                            and all(b.bit_length() - 1 in variables for b in bits(m)) for m in row)
                        for row in rows), "Invalid gamma monomial")
        accepted, audit, generated = exact_gamma_rows(rows, origin, basis, variables, targets, lib9, tbl)
        report["gamma_audit"] = {**audit, "source_sha256":
                                 hashlib.sha256(injector.read_bytes()).hexdigest() if rows is not None else None}
        if args.injector_out and generated is not None:
            checkpoint(args.injector_out, {"e": e, "profile": label, "base_pivots_sha256": report["base_pivots_sha256"],
                                          **generated})
        if audit["admissible"] == 0:
            return {**report, "early": {"method": "empty_gamma_joint_image"}, "open_survivors": []}
        if args.prepare_only:
            return {**report, "status": "INJECTOR_GENERATED"}
        low = [p for p in accepted if max(map(int.bit_count, p), default=0) <= 2]
        high = [p for p in accepted if max(map(int.bit_count, p), default=0) == 3]
        if args.extra_gamma:
            extra_low, extra_high, trace = extra_gamma_equations(
                origin, basis, variables, gamma.GAMMA_TARGETS[label], lib9, tbl)
            low.extend(extra_low)
            high.extend(extra_high)
            report["extra_gamma_ideals"] = trace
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
    k = args.kfix or (8 if is_gamma else CLASS_III_ALPHA[e])
    info = minrank.extract_minrank_basis_for_state(
        f"B0_11_e{e}_{label}", state, lib9, lib_sh, tbl, rng_seed=11800 + e if is_gamma else 10600 + e * 100)
    forms, rescue, fix_hash = minrank.build_fix_and_rescue_forms(info, k)
    if args.fix_forms is not None:
        forms = [int(f, 16) for f in args.fix_forms]
        require(len(forms) == k, "Wrong number of pinned forms")
        fix_hash = hashlib.sha256(",".join(map(hex, forms)).encode()).hexdigest()[:16]
    require(len(minrank.s19.strict_rref_masks(forms)) == k, "Dependent branch forms")
    selected = list(range(args.shard, 1 << k, args.shards))
    report.update(k_fix=k, fix_forms=list(map(hex, forms)), fix_sha256=fix_hash, selected=selected,
                  conditioned_state=gamma.state_sig(state))
    report["conditioned_sha256"] = digest([sorted(state["_lin_pivs"].items()),
        [sorted(minrank.s9.row_to_pset(state["_buf"], i, tbl))
         for i in state["_quad_ids"] + state["_cub_ids"]]])
    if args.only_branch is not None:
        require(set(args.only_branch) <= set(selected), "Targeted branch outside shard")
        selected = sorted(set(args.only_branch))
        report.update(selected=selected, diagnostic_only=True)
    if args.joint and is_gamma:
        targets = gamma.GAMMA_TARGETS[label]
    BRANCH_CONTEXT = state, env, forms, targets, lib9, tbl, rescue, args.joint, args.rescue_bits
    results = []

    def collect(stream):
        for r in stream:
            results.append(r)
            print("BRANCH_RESULT", e, label, r["rb"], r["method"], flush=True)
            checkpoint(args.out, {**report, "results": results,
                       "open_survivors": sorted(set(selected) -
                           {x["rb"] for x in results if x["method"] != "open"})})

    if args.workers == 1:
        collect(map(solve_assigned_branch, selected))
    else:
        with multiprocessing.get_context("fork").Pool(args.workers) as pool:
            collect(pool.imap(solve_assigned_branch, selected))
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
    p.add_argument("--injector-out", type=Path)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--prepare-only", action="store_true")
    p.add_argument("--joint", action="store_true")
    p.add_argument("--extra-gamma", action="store_true")
    p.add_argument("--only-branch", type=int, nargs="+")
    p.add_argument("--kfix", type=int, choices=range(8, 15))
    p.add_argument("--fix-forms", nargs="+")
    p.add_argument("--rescue-bits", type=int, default=2, choices=range(2, 7))
    args = p.parse_args()
    require(args.workers > 0, "Invalid worker count")
    require(not args.prepare_only or args.profile in gamma.GAMMA_TARGETS,
            "Only gamma profiles have a standalone injector")
    result = run(args)
    checkpoint(args.out, result)
    print("SUMMARY", json.dumps({k: v for k, v in result.items() if k != "results"}), flush=True)


if __name__ == "__main__":
    main()
