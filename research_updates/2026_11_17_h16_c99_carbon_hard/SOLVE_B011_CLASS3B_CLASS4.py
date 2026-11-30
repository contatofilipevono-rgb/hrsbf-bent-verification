#!/usr/bin/env python3
"""C5-free exact profile preparation and branch replay for B0_11 Classes III and IV."""
import argparse
from collections import Counter
import hashlib
from itertools import combinations
import json
import multiprocessing
from pathlib import Path

import numpy as np

import SOLVE_B011_CLASS2_CLASS3A as engine
from VERIFY_B011_CLASS2_CLASS3A import validate as validate_shard
from SOLVE_B011_CLASS3_BETA_PILOT import BETA_GROUPS, BETA_INJ_DIR, load_beta_quad_psets, poly_json_to_pset

III = {5, 22, 37, 54}
IV = {13, 19, 45, 51}
BETA = dict(BETA_GROUPS)
ROOT = Path(__file__).parent
CONTEXT = None
NESTED_LIB_SH = None
require = engine.require


def spectrum(orig, basis, active, z):
    return engine.fibred.CosetProj(orig, basis, active, z, max_wht_k=27)


def projected_equations(proj, z, target, lib9, tbl, exe, mode):
    """Extract necessary equations of an exactly enumerated projected target."""
    if proj.W is None:
        return [], [], {"z": z, "rank": proj.k, "status": "rank limit"}
    values = proj.W
    if mode == "digit":
        valid = ((values >> 4) & 1) == target
        coeffs = np.logical_not(valid).astype(np.uint8)
        for bit in range(proj.k):
            n = 1 << bit
            row = coeffs.reshape(-1, 2 * n)
            row[:, n:] ^= row[:, :n]
        polys = [int(m) for m in np.flatnonzero(coeffs)]
        degree = max((m.bit_count() for m in polys), default=0)
        trace = {"z": z, "rank": proj.k, "mode": mode, "target": target,
                 "admissible": int(np.count_nonzero(valid)), "anf_degree": degree,
                 "spectrum_sha256": hashlib.sha256(values.tobytes()).hexdigest()}
        if degree <= 3:
            if not polys:
                return [], [], trace
            expand = engine.fibred.ssig.compile_compact_expander()
            compact = engine.fibred.poly_masks_to_compact_cubics([polys])
            buf, count, _ = engine.fibred.ssig.expand_compact_block_to_c_rows(
                proj.forms, compact, {}, expand, lib9, tbl)
            require(count == 1, "Expected one digit polynomial")
            row = set(engine.minrank.s9.row_to_pset(buf, 0, tbl))
            return ([row], [], trace) if degree <= 2 else ([], [row], trace)
    elif mode == "mod16":
        valid = values % 16 == target
    else:
        valid = values == target
    points = np.flatnonzero(valid)
    trace = {"z": z, "rank": proj.k, "mode": mode, "target": target, "admissible": len(points)}
    if not len(points):
        return [{0}], [], trace
    if len(points) == len(values):
        return [], [], trace
    ideal, log = engine.fibred.ideal_points(exe, points, proj.k, 2, tag=f"z{z:02x}_d2")
    require(not ideal["empty"] and "verify: pts=" in log, "Incomplete projected ideal")
    linear, quadratics = engine.fibred.lift_le2_poly_masks_to_psets(ideal["polys"], proj.forms)
    trace.update(degree2=len(ideal["polys"]), verification=log)
    high = []
    if proj.k <= 17:
        ideal3, log3 = engine.fibred.ideal_points(exe, points, proj.k, 3, tag=f"z{z:02x}_d3")
        require(not ideal3["empty"] and "verify: pts=" in log3, "Incomplete cubic ideal")
        _, cubics = engine.fibred.filter_minimal_cubics_masks(ideal["polys"], ideal3["polys"], proj.k)
        if cubics:
            compact = engine.fibred.poly_masks_to_compact_cubics(cubics)
            expander = engine.fibred.ssig.compile_compact_expander()
            buf, count, _ = engine.fibred.ssig.expand_compact_block_to_c_rows(
                proj.forms, compact, {}, expander, lib9, tbl)
            high = [set(engine.minrank.s9.row_to_pset(buf, i, tbl)) for i in range(count)]
        trace.update(degree3=len(ideal3["polys"]), verification3=log3)
    return linear + quadratics, high, trace


def modular_rows(weights, z, target, mode, lib9, tbl):
    """Recover low bits exactly from characters without allocating a Walsh cube."""
    pivots = engine.coordinates(weights)
    physical = sorted(pivots)
    modulus = 32 if mode == "digit" else 16
    power = 4 if mode == "digit" else 3
    coeff = Counter()
    for mask, weight in weights.items():
        coords = [1 << i for i, p in enumerate(physical) if mask >> p & 1]
        check = mask
        for i, p in enumerate(physical):
            if mask >> p & 1:
                check ^= pivots[p]
        require(not check, "Character outside projected linear span")
        for degree in range(power + 1):
            scale = weight * (-2)**degree
            for monomial in combinations(coords, degree):
                coeff[sum(monomial)] += scale
    coeff = {m: c % modulus for m, c in coeff.items() if c % modulus}
    if mode == "digit":
        if any(c % 16 for c in coeff.values()):
            return None
        bit = 16
    else:
        bit = min((c & -c for c in coeff.values()), default=16)
    poly = {m for m, c in coeff.items() if c & bit}
    if target:
        poly ^= {0}
    degree = max((m.bit_count() for m in poly), default=0)
    if degree > 3:
        return None
    trace = {"z": z, "rank": len(physical), "mode": mode, "method": "integer_character_expansion",
             "modulus": modulus, "bit_weight": bit, "target": target, "degree": degree,
             "coeff_sha256": engine.digest(sorted(coeff.items()))}
    if not poly:
        return [], [], trace
    forms = [[b.bit_length() - 1 for b in engine.bits(pivots[p])] for p in physical]
    expand = engine.fibred.ssig.compile_compact_expander()
    compact = engine.fibred.poly_masks_to_compact_cubics([sorted(poly)])
    buf, count, _ = engine.fibred.ssig.expand_compact_block_to_c_rows(forms, compact, {}, expand, lib9, tbl)
    require(count == 1, "Expected one modular polynomial")
    row = set(engine.minrank.s9.row_to_pset(buf, 0, tbl))
    return ([row], [], trace) if degree <= 2 else ([], [row], trace)


def audited_beta_injector(e, name, active, consequences):
    source = BETA_INJ_DIR / f"inj_b011_e{e}_beta_{name}_quad.json"
    if not source.is_file():
        return [], None
    _, rows, _, _, _ = load_beta_quad_psets(e, name, set(active))
    proven = [set(row) for row in consequences]
    for row in consequences:
        if row and max(m.bit_count() for m in row) == 1:
            for pos in active:
                multiplied = {m | (1 << pos) for m in row}
                if len(multiplied) < len(row):
                    # Boolean reduction can merge two terms at this variable.
                    multiplied = {m for m, n in Counter(m | (1 << pos) for m in row).items() if n & 1}
                proven.append(multiplied)
    monomials = sorted({m for row in proven + rows for m in row})
    coords = {m: 1 << i for i, m in enumerate(monomials)}
    space = {}
    for row in proven:
        v = sum(coords[m] for m in row)
        while v:
            p = v.bit_length() - 1
            if p not in space:
                space[p] = v
                break
            v ^= space[p]
    accepted = []
    for row in rows:
        v = sum(coords[m] for m in row)
        while v and (p := v.bit_length() - 1) in space:
            v ^= space[p]
        if not v:
            accepted.append(row)
    return accepted, {"sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                      "accepted": len(accepted), "rejected": len(rows) - len(accepted),
                      "method": "span of independently derived projected consequences"}


def affine_profile_propagation(env, state, targets, lib9, tbl, digit=None):
    """Pull back affine equations containing every exact projected target point."""
    trace = []
    for iteration in range(4):
        zs = tuple(targets) + ((3,) if digit is not None else ())
        _, _, _, tables = engine.image(env, state, zs)
        extra = []
        groups = [(z,) for z in zs]
        groups += [(255, 85), (51, 17, 119), (85, 1)]
        for group in groups:
            pivots = engine.coordinates({m for z in group for m in tables[z][1]})
            if len(pivots) > 16:
                continue
            mask = np.ones(1 << len(pivots), dtype=np.bool_)
            checks = {}
            for z in group:
                w = engine.projected_spectrum(tables[z][1], pivots)
                mask &= (((w >> 4) & 1) == digit) if z == 3 else (w == targets[z])
                checks[z] = hashlib.sha256(w.tobytes()).hexdigest()
            points = np.flatnonzero(mask)
            if not len(points):
                trace.append({"zs": list(group), "rank": len(pivots), "admissible": 0,
                              "spectrum_sha256": checks})
                return state, trace, True
            origin = int(points[0])
            quotient = {}
            for pt in points[1:]:
                v = int(pt) ^ origin
                while v:
                    p = v.bit_length() - 1
                    if p not in quotient:
                        quotient[p] = v
                        break
                    v ^= quotient[p]
                if len(quotient) == len(pivots):
                    break
            if len(quotient) == len(pivots):
                continue
            basis = engine.coordinates(quotient.values())
            forms = [pivots[p] for p in sorted(pivots)]
            before = len(extra)
            for j in range(len(forms)):
                if j in basis:
                    continue
                ann = (1 << j) | sum(1 << p for p, row in basis.items() if row >> j & 1)
                form = 0
                for k, f in enumerate(forms):
                    if ann >> k & 1:
                        form ^= f
                extra.append((form, (ann & origin).bit_count() % 2))
            trace.append({"iteration": iteration, "zs": list(group), "rank": len(forms),
                          "admissible": len(points), "spectrum_sha256": checks,
                          "equations": [[hex(f), b] for f, b in extra[before:]]})
        if not extra:
            break
        child = engine.cascade(state, extra, lib9, tbl, 40)
        if child["closed_unsat"]:
            trace.append({"reason": child["closed_by"]})
            return state, trace, True
        if "_lin_pivs" not in child or len(child["_lin_pivs"]) == len(state["_lin_pivs"]):
            break
        state = child
    return state, trace, False


def remainder_constraints(prior):
    points = prior["open_survivors"]
    require(bool(points), "No open assignments to replay")
    origin = points[0]
    rows = engine.coordinates({x ^ origin for x in points})
    fixed = [int(f, 16) for f in prior["fix_forms"]]
    equations = []
    for j in range(len(fixed)):
        if j in rows:
            continue
        parity = (1 << j) | sum(1 << p for p, row in rows.items() if row >> j & 1)
        form = 0
        for i, f in enumerate(fixed):
            if parity >> i & 1:
                form ^= f
        rhs = (parity & origin).bit_count() & 1
        require(all((parity & v).bit_count() % 2 == rhs for v in points), "Remainder excludes a prior leaf")
        equations.append((form, rhs))
    return equations


def solve_leaf(rb):
    state, env, forms, targets, lib9, tbl, rescue, digit, depth, continuation, direct, leaf_w12, leaf_ac = CONTEXT
    if direct:
        assigned = [(f, (rb >> i) & 1) for i, f in enumerate(forms)]
        sub = engine.cascade(state, assigned, lib9, tbl, 25)
        if sub["closed_unsat"]:
            return {"rb": rb, "method": "cascade", "reason": sub["closed_by"]}
        return {"rb": rb, "method": "open", "reason": "direct cascade inconclusive"}
    if continuation:
        children = []
        reasons = []
        for point in range(1 << len(continuation)):
            value = rb | (point << len(forms))
            proof = engine.branch_proof(state, env, forms + continuation, value, targets, lib9, tbl,
                                        rescue, joint=False, rescue_bits=4)
            children.append(proof)
            if proof["method"] == "open":
                return {"rb": rb, "method": "open", "continuation_children": children}
            reasons.append(proof.get("reason") or proof["method"])
        return {"rb": rb, "method": "rescue", "forms_hex": list(map(hex, continuation)),
                "reasons": reasons, "continuation_children": children}
    if not depth:
        return engine.branch_proof(state, env, forms, rb, targets, lib9, tbl, rescue, joint=False, rescue_bits=4)

    eqs = [(f, (rb >> i) & 1) for i, f in enumerate(forms)]
    sub = engine.cascade(state, eqs, lib9, tbl, 25)
    if not sub["closed_unsat"] and "_lin_pivs" not in sub:
        sub = engine.cascade(state, eqs, lib9, tbl, 80)
    if sub["closed_unsat"]:
        return {"rb": rb, "method": "cascade", "reason": sub["closed_by"]}
    if "_lin_pivs" not in sub:
        return {"rb": rb, "method": "open", "reason": "cascade rounds exhausted"}

    sub, trace, contradiction = affine_profile_propagation(env, sub, targets, lib9, tbl, digit)
    if contradiction:
        return {"rb": rb, "method": "cascade", "reason": "exact affine profile", "propagation": trace}

    if leaf_ac:
        lib_ac, lib_d4 = leaf_ac
        origin, basis, active, _ = engine.image(env, sub, ())
        out = {}
        before = engine.gamma.state_sig(sub)
        engine.ac.run_autocorr_and_parseval_suite(
            origin, basis, active, sub, env["all_shifts_u16"], env["all_shifts_py"],
            env["d8_shifts"], env["struct_set"], env["struct_indices"], env["c8_idx_256"],
            env["z_reps_36"], env["z_reps_py"], lib_ac, lib_d4, lib9, tbl, env["coord_subs"],
            tag=f"residual_rb{rb}", seed=23900 + rb, vq_ctx=None, do_deg4_compare=False, out_states=out)
        sub = out.get("sub_ac", sub)
        after = engine.gamma.state_sig(sub)
        print("LEAF_AC180", rb, json.dumps({"before": before, "after": after}), flush=True)
        trace.append({"leaf_ac180": {"before": before, "after": after}})
        if sub["closed_unsat"]:
            return {"rb": rb, "method": "cascade", "reason": "exact AC180 in the residual leaf",
                    "propagation": trace}
    if leaf_w12:
        from SOLVE_B011_BETA_W12 import exact_pilot, ff_interpolation

        sub, charts, empty = exact_pilot(env, sub, targets, lib9, tbl, NESTED_LIB_SH, digit=digit)
        trace.append({"leaf_w12": charts, "empty": empty})
        if empty is not None or sub["closed_unsat"]:
            return {"rb": rb, "method": "cascade", "reason": "exact W12 on the residual leaf",
                    "propagation": trace}
        sub, sections = ff_interpolation(env, sub, lib9, tbl)
        trace.append({"leaf_selectors": sections})
        if sub["closed_unsat"] or sections.get("exact_empty"):
            return {"rb": rb, "method": "cascade", "reason": "exact W_ff residual interpolation",
                    "propagation": trace}
        try:
            proof = engine.residual_proof(env, sub, targets, joint=True)
        except ValueError as exc:
            if "exceeds" not in str(exc):
                raise
            trace.append({"leaf_joint_budget": str(exc)})
            proof = None
        if proof:
            return {"rb": rb, **proof, "propagation": trace}
    qps = [engine.minrank.s9.row_to_pset(sub["_buf"], i, tbl) for i in sub["_quad_ids"]]
    w = engine.minrank.s16.analyze_quad_system(qps)["W_piv"] if qps else {}
    # Keep the low-rank directions free in the new residual, then extend
    # with independent parent rescue directions if the residual has no quadratics.
    choices = list(rescue)
    if w:
        if 1 < len(w) <= 48:
            lib_sh = NESTED_LIB_SH
            m = engine.minrank.extract_minrank_basis_for_state(
                f"rb{rb}", sub, lib9, lib_sh, tbl, rng_seed=21019 + rb)
            width = min(depth, m["nW"] - 1)
            if width > 0:
                fixed, _, _ = engine.minrank.build_fix_and_rescue_forms(m, width)
                choices = fixed + choices
        else:
            choices = list(w.values()) + choices
    secondary = engine.minrank.s16.reduce_forms_mod_pivs(choices, sub["_lin_pivs"])[:depth]
    if not secondary:
        return {"rb": rb, "method": "open", "reason": "no independent residual forms", "propagation": trace}
    reasons, evidence = [], []
    for point in range(1 << len(secondary)):
        child = engine.cascade(sub, [(f, (point >> i) & 1) for i, f in enumerate(secondary)],
                                lib9, tbl, 25)
        if child["closed_unsat"]:
            reasons.append(child["closed_by"])
            evidence.append([])
            continue
        if "_lin_pivs" not in child:
            break
        _, child_trace, contradiction = affine_profile_propagation(env, child, targets, lib9, tbl, digit)
        if not contradiction:
            break
        reasons.append("exact affine profile")
        evidence.append(child_trace)
    if len(reasons) == 1 << len(secondary):
        return {"rb": rb, "method": "rescue", "forms_hex": list(map(hex, secondary)),
                "reasons": reasons, "propagation": trace, "child_propagation": evidence}
    return {"rb": rb, "method": "open", "dim": 111 - len(sub["_lin_pivs"]), "quads": len(qps),
            "nested_width": len(secondary), "nested_closed_prefix": len(reasons), "propagation": trace}


def run(args):
    global CONTEXT, NESTED_LIB_SH
    e, name = args.e, args.profile
    is_beta = e in III and name in BETA
    require(not args.w12_pilot or (is_beta and not args.prior), "W12 pilot requires a fresh beta root")
    require(not args.w12_cut or (is_beta and args.affine_remainder and not args.w12_pilot),
            "Verified W12 cuts require a beta affine-remainder replay")
    require(is_beta or (e in IV and name in engine.gamma.GAMMA_TARGETS), "Outside III-beta and IV")
    require(0 <= args.shard < args.shards and args.workers > 0, "Invalid shard or worker count")
    prior = None
    if args.prior:
        prior = json.loads(args.prior.read_text())
        require((prior["e"], prior["profile"], prior["digit"]) == (e, name, args.digit)
                and not prior.get("diagnostic_only") and not prior.get("early"), "Wrong checkpoint scope")
        expected = (0, 1) if args.affine_remainder else (args.shard, args.shards)
        require((prior["shard"], prior["shards"]) == expected, "Wrong checkpoint shard")
        validate_shard(prior)
        if not args.affine_remainder:
            args.kfix, args.fix_forms = prior["k_fix"], prior["fix_forms"]
    checkpoint = None
    if args.resume_affine:
        require(args.affine_remainder and not args.pilot, "Resume requires an affine-remainder proof")
        checkpoint = json.loads(args.resume_affine.read_text())
        validate_shard(checkpoint)
        require((checkpoint["e"], checkpoint["profile"], checkpoint["digit"],
                 checkpoint["shard"], checkpoint["shards"]) ==
                (e, name, args.digit, args.shard, args.shards)
                and not checkpoint.get("early") and not checkpoint.get("diagnostic_only")
                and checkpoint["prior_sha256"] == prior["sha256"], "Wrong archived remainder")
        section = checkpoint.get("w12_section")
        require((section is None and args.w12_section is None) or
                (section is not None and section["value"] == args.w12_section),
                "Wrong archived W12 sector")
        args.kfix, args.fix_forms = checkpoint["k_fix"], checkpoint["fix_forms"]
    targets = BETA[name] if is_beta else engine.gamma.GAMMA_TARGETS[name]
    libs = engine.poisson.compile_c_libs()
    _, lib9, _, lib_sh, lib_ac, lib_d4, _ = libs
    env = engine.poisson.build_cell_root_sound("B0_11", libs)
    require(env["c99"] == 0 and env["force_k"] == -1, "Root must be C5-free")
    tbl = env["tbl"]
    state = engine.poisson.fix_a14_fiber(env, e, lib9)
    report = {"e": e, "profile": name, "shard": args.shard, "shards": args.shards,
              "verify_subst": True, "force_k": -1, "c99": 0, "cell": "B0_11", "digit": args.digit}
    if state["closed_unsat"]:
        return {**report, "early": {"method": "base", "reason": state["closed_by"]}, "open_survivors": []}
    report["base_pivots_sha256"] = engine.digest(sorted(state["_lin_pivs"].items()))
    if prior:
        require(report["base_pivots_sha256"] == prior["base_pivots_sha256"], "Checkpoint affine fibre differs")
    o, b, active, im = engine.image(env, state, engine.Z_PROFILE)
    opposite = {"gamma": ((0, 64),)} if is_beta else {"alpha": engine.ALPHA, "beta": engine.BETA}
    report["empty_images"] = {name: engine.short_profile(im, pairs) for name, pairs in opposite.items()}
    require(all(p["admissible"] == 0 for p in report["empty_images"].values()), "Expected profile exclusion")
    if args.w12_pilot or args.w12_cut:
        from SOLVE_B011_BETA_W12 import ff_linear
        state, report["wff_linear"] = ff_linear(env, state, lib9, tbl)
        print("WFF_LINEAR", json.dumps(report["wff_linear"]), flush=True)
        if state["closed_unsat"] or report["wff_linear"].get("admissible") == 0:
            return {**report, "diagnostic_only": args.w12_pilot, "w12": {"closed": True, "stage": "W_ff"},
                    "early": {"method": "exact W_ff affine image"}, "open_survivors": []}
        o, b, active, _ = engine.image(env, state, ())
    admissible = {(targets[255], targets[85])}
    ideal = engine.poisson.extract_poisson_joint_ideal(o, b, active, admissible, max_deg=3, seed=18300 + e)
    if ideal.get("closed_directly"):
        return {**report, "early": engine.short_profile(im, admissible), "open_survivors": []}
    low, high = list(ideal["psets_le2"]), list(ideal["psets_deg3"])
    pkg_rows = []
    if args.pkg15:
        from SOLVE_B011_BETA_PKG15 import load_cuts
        local, pkg_rows, report["pkg15"] = load_cuts(e, name, env, state, targets)
        for row in local:
            (high if any(m.bit_count() == 3 for m in row) else low).append(row)
    if not args.no_fibred:
        try:
            injector = ROOT / "gamma_inj" / f"inj_e{e}_{name}.json"
            known = None
            if not is_beta and injector.is_file():
                raw = json.loads(injector.read_text())[str(e)]
                known = [poly_json_to_pset(p) for p in raw["polys"]]
                known += [{1 << v for v in vs} | ({0} if rhs else set()) for vs, rhs in raw["lin"]]
                require(all(all(bit.bit_length()-1 in active for m in row for bit in engine.bits(m))
                            for row in known), "Injected row references inactive variable")
                report["injector_sha256"] = hashlib.sha256(injector.read_bytes()).hexdigest()
            rows, audit, _ = engine.exact_gamma_rows(known, o, b, active, targets, lib9, tbl, checked_extra=pkg_rows)
        except ValueError as exc:
            if "exceeds budget" not in str(exc):
                raise
            rows, audit = [], {"status": str(exc)}
        report["fibred"] = audit
        if args.pkg15:
            print("PKG15_AUDIT", json.dumps({**report["pkg15"], "fibred": audit}), flush=True)
        if audit.get("admissible") == 0:
            return {**report, "early": {"method": "empty fibred image"}, "open_survivors": []}
        for row in rows:
            (high if any(m.bit_count() == 3 for m in row) else low).append(row)
    exe = engine.fibred.compile_gf2id_exe()
    # All other nonzero cosets have G_z divisible by 16 under Theorem B.
    # Keep 0x0f and 0x2d at that universal bound when no signed beta target is given.
    specs = [(z, targets[z], "exact") for z in (51, 17, 119, 1)]
    specs += [(z, targets.get(z, 0), "exact" if z in targets else "mod16") for z in (15, 45)]
    if args.digit is not None or is_beta:
        specs.append((3, 0 if args.digit is None else args.digit, "digit"))
    trace = []
    _, _, _, modulus_tables = engine.image(env, state, (3, 15, 45))
    for z, target, mode in specs:
        proof = modular_rows(modulus_tables[z][1], z, target, mode, lib9, tbl) if mode != "exact" else None
        p2, p3, info = proof if proof is not None else projected_equations(
            spectrum(o, b, active, z), z, target, lib9, tbl, exe, mode)
        low.extend(p2)
        high.extend(p3)
        trace.append(info)
        print("PROJECTION", json.dumps(info), flush=True)
    if is_beta and not (args.w12_pilot or args.w12_cut):
        accepted, audit = audited_beta_injector(e, name, active, low)
        if audit is not None:
            low = accepted + low
            report["shipped_beta_audit"] = audit
    report["coset_ideals"] = trace
    report["injected_sha256"] = engine.digest([sorted(map(sorted, low)), sorted(map(sorted, high))])
    for phase, equations in (("degree2", low), ("degree3", high)):
        state, _ = engine.affine.inject_psets_into_s9(state, equations, lib9, tbl, verify_subst=args.pkg15)
        if state["closed_unsat"]:
            return {**report, "early": {"method": phase, "reason": state["closed_by"]}, "open_survivors": []}
    orig, bf, vs, _ = engine.image(env, state, ())
    out = {}
    engine.ac.run_autocorr_and_parseval_suite(
        orig, bf, vs, state, env["all_shifts_u16"], env["all_shifts_py"], env["d8_shifts"],
        env["struct_set"], env["struct_indices"], env["c8_idx_256"], env["z_reps_36"], env["z_reps_py"],
        lib_ac, lib_d4, lib9, tbl, env["coord_subs"], tag=f"b011_e{e}_{name}",
        seed=18300 + e, vq_ctx=None, do_deg4_compare=False, out_states=out)
    state = out.get("sub_ac", state)
    if state["closed_unsat"]:
        return {**report, "early": {"method": "AC180", "reason": state["closed_by"]}, "open_survivors": []}
    if args.propagate:
        state, trace, contradicted = affine_profile_propagation(
            env, state, targets, lib9, tbl, args.digit)
        report["affine_propagation"] = trace
        print("AFFINE_PROPAGATION", len(trace), contradicted, flush=True)
        if contradicted:
            return {**report, "early": {"method": "exact_projected_affine_propagation"}, "open_survivors": []}
    if args.w12_pilot or args.w12_cut:
        from SOLVE_B011_BETA_W12 import exact_pilot
        before = engine.gamma.state_sig(state)
        archived = json.loads(args.w12_archived.read_text()) if args.w12_archived else prior
        if archived:
            validate_shard(archived)
            require((archived["e"], archived["profile"], archived["digit"], archived["base_pivots_sha256"])
                    == (e, name, args.digit, report["base_pivots_sha256"]), "Wrong W12 baseline")
        state, charts, empty = exact_pilot(env, state, targets, lib9, tbl, lib_sh, archived, args.digit)
        closed = empty is not None or state["closed_unsat"]
        if args.w12_selectors and not closed:
            from SOLVE_B011_BETA_W12 import ff_interpolation, project_partition
            def sector_ac(child, value):
                source, affine_basis, variables, _ = engine.image(env, child, ())
                out = {}
                engine.ac.run_autocorr_and_parseval_suite(
                    source, affine_basis, variables, child, env["all_shifts_u16"],
                    env["all_shifts_py"], env["d8_shifts"], env["struct_set"], env["struct_indices"],
                    env["c8_idx_256"], env["z_reps_36"], env["z_reps_py"], lib_ac, lib_d4, lib9,
                    tbl, env["coord_subs"], tag=f"b011_e{e}_{name}_Wff{value}",
                    seed=22100 + 10 * e + value, vq_ctx=None, do_deg4_compare=False, out_states=out)
                return out.get("sub_ac", child)

            state, selected = ff_interpolation(
                env, state, lib9, tbl, sector_ac if args.w12_sector_ac else None)
            closed = state["closed_unsat"] or selected.get("exact_empty", False)
            charts[-1]["ff_interpolation"] = selected
            if archived and charts[-1].get("open_after") is not None:
                remaining = [] if closed else project_partition(archived, state, [([], np.array([0]))])
                charts[-1]["open_after"] = sorted(set(charts[-1]["open_after"]) & set(remaining))
        after = None if closed else engine.gamma.state_sig(state)
        print("W12_OUTER_SCREEN", json.dumps([chart["s9_coupled"]["linear_screen"]
            for group in charts for chart in group.get("charts", [])
            if "linear_screen" in chart.get("s9_coupled", {})]), flush=True)
        print("W12_PILOT", json.dumps({"e": e, "profile": name, "digit": args.digit,
                                     "before": before, "after": after, "closed": closed,
                                     "empty_cosets": empty, "cuts": charts[-1] if not empty else None}), flush=True)
        report["w12"] = {"before": before, "after": after, "closed": closed,
                         "exact_empty_cosets": empty, "charts": charts}
        if args.w12_pilot:
            return {**report, "diagnostic_only": True}
        if closed:
            return {**report, "early": {"method": "exact W12 algebraic cuts"}, "open_survivors": []}
    if args.affine_remainder:
        if args.w12_section is None:
            eqs = remainder_constraints(prior)
        elif e in (5, 37):
            compatible = report["w12"]["charts"][-1]["open_after"]
            section = args.w12_section
            mask = 0x0e if e == 5 else 0x4b
            subset = [v for v in compatible if (v & mask).bit_count() % 2 == section]
            report["w12_section"] = {"split_mask": hex(mask), "value": section,
                                     "compatible_assignments": subset}
            if not subset:
                return {**report, "early": {"method": "empty W12 sector"}, "open_survivors": []}
            eqs = remainder_constraints({**prior, "open_survivors": subset})
            require(bool(eqs), "The beta sector must supply a proper affine hull")
        else:
            compatible = report["w12"]["charts"][-1]["open_after"]
            section = args.w12_section
            mask = 0x76 if section else 0x6c
            fixed = [int(f, 16) for f in prior["fix_forms"]]
            require(len(fixed) == 8, "Wrong e54 W12 partition width")
            subset = [v for v in compatible if (v >> 7) == section]
            require(all((v & mask).bit_count() % 2 == section for v in subset),
                    "A W12 point violates the proposed quadratic cover")
            cut = 0
            for i, f in enumerate(fixed):
                if mask >> i & 1:
                    cut ^= f
            eqs = [(fixed[7], section), (cut, section)]
            report["w12_section"] = {"bit": 7, "value": section, "parity_mask": hex(mask),
                                     "compatible_assignments": subset}
            if not subset:
                return {**report, "early": {"method": "empty W12 sector"}, "open_survivors": []}
        require(bool(eqs), "Prior remainder spans the entire partition")
        report.update(prior_sha256=prior["sha256"], remainder_constraints=[[hex(f), r] for f, r in eqs])
        print("AFFINE_REMAINDER", json.dumps(report["remainder_constraints"]), flush=True)
        state = engine.cascade(state, eqs, lib9, tbl, 60)
        if state["closed_unsat"]:
            return {**report, "early": {"method": "verified affine remainder", "reason": state["closed_by"]},
                    "open_survivors": []}
        require("_lin_pivs" in state, "Remainder cascade exceeded round limit")
    info = engine.minrank.extract_minrank_basis_for_state(
        f"b011_e{e}_{name}", state, lib9, lib_sh, tbl, rng_seed=18400 + e)
    k = args.kfix
    require(info["nW"] >= k, "Fix width exceeds W_ess dimension")
    forms, rescue, _ = engine.minrank.build_fix_and_rescue_forms(info, k)
    if args.fix_forms:
        forms = [int(f, 16) for f in args.fix_forms]
    require(len(forms) == len(engine.coordinates(forms)) == k, "Invalid branch partition")
    report.update(k_fix=k, fix_forms=list(map(hex, forms)), fix_sha256=hashlib.sha256(
        ",".join(map(hex, forms)).encode()).hexdigest()[:16],
        state=engine.gamma.state_sig(state), nW=info["nW"], low_bas_dim=info["low_bas_dim"])
    selection = list(range(args.shard, 1 << k, args.shards))
    pending = selection
    if prior and not args.affine_remainder:
        require(prior["selected"] == selection and prior["fix_forms"] == report["fix_forms"], "Checkpoint partition differs")
        pending = prior["open_survivors"]
        if args.prior_parity_mask is not None:
            mask = int(args.prior_parity_mask, 0)
            require(0 < mask < (1 << prior["k_fix"]), "Invalid parity filter")
            pending = [v for v in pending if ((v & mask).bit_count() & 1) == 0]
            report["prior_parity_filter"] = {"mask": mask, "rhs": 0}
        pending = pending[args.part::args.parts]
        report.update(prior_sha256=prior["sha256"], part=args.part, parts=args.parts)
    if args.pilot and pending:
        pending = list(dict.fromkeys(pending[i * (len(pending) - 1) // 7] for i in range(8)))
    report.update(selected=pending, diagnostic_only=args.pilot)
    if checkpoint:
        fields = ["base_pivots_sha256", "fix_forms", "remainder_constraints", "selected"]
        if args.w12_section is not None:
            fields.append("w12_section")
        for key in fields:
            require(report[key] == checkpoint[key], f"Resume differs at {key}")
        report["resume_affine_sha256"] = checkpoint["sha256"]
        pending = checkpoint["open_survivors"]
    continued = [int(f, 16) for f in args.pin_extension]
    require(len(engine.coordinates(forms + continued)) == len(forms) + len(continued),
            "Dependent continuation forms")
    if continued:
        report["continuation_forms"] = list(map(hex, continued))
    CONTEXT = state, env, forms, targets, lib9, tbl, rescue, args.digit, args.nested, continued, args.direct_only, args.leaf_w12, (lib_ac, lib_d4) if args.leaf_ac180 else None
    NESTED_LIB_SH = lib_sh
    results = {r["rb"]: r for r in checkpoint["results"]} if checkpoint else {}
    def snapshot():
        ordered = [results[rb] for rb in report["selected"] if rb in results]
        return {**report, "results": ordered,
                "open_survivors": sorted(set(report["selected"]) -
                                         {r["rb"] for r in ordered if r["method"] != "open"}),
                "method_counts": dict(Counter(r["method"] for r in ordered))}
    with multiprocessing.get_context("fork").Pool(args.workers) as pool:
        for row in pool.imap(solve_leaf, pending):
            results[row["rb"]] = row
            print("BRANCH", e, name, row["rb"], row["method"], flush=True)
            engine.checkpoint(args.out, snapshot())
    return snapshot()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--e", type=int, required=True)
    p.add_argument("--profile", required=True)
    p.add_argument("--digit", type=int, choices=(0, 1))
    p.add_argument("--no-fibred", action="store_true")
    p.add_argument("--propagate", action="store_true")
    p.add_argument("--w12-pilot", action="store_true")
    p.add_argument("--w12-cut", action="store_true")
    p.add_argument("--leaf-w12", action="store_true")
    p.add_argument("--leaf-ac180", action="store_true")
    p.add_argument("--w12-section", type=int, choices=(0, 1))
    p.add_argument("--pkg15", action="store_true")
    p.add_argument("--w12-archived", type=Path)
    p.add_argument("--w12-selectors", action="store_true")
    p.add_argument("--w12-sector-ac", action="store_true")
    p.add_argument("--direct-only", action="store_true")
    p.add_argument("--prior", type=Path)
    p.add_argument("--resume-affine", type=Path)
    p.add_argument("--prior-parity-mask")
    p.add_argument("--affine-remainder", action="store_true")
    p.add_argument("--part", type=int, default=0)
    p.add_argument("--parts", type=int, default=1)
    p.add_argument("--nested", type=int, choices=(0, 2, 3, 4), default=0)
    p.add_argument("--kfix", type=int, default=8)
    p.add_argument("--shard", type=int, default=0)
    p.add_argument("--shards", type=int, default=1)
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--pilot", action="store_true")
    p.add_argument("--fix-forms", nargs="+")
    p.add_argument("--pin-extension", nargs="+", default=[])
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    require(args.w12_section is None or (args.w12_cut and
            ((args.e == 5 and args.profile == "h8") or
             (args.e == 37 and args.profile in {"h14", "h15"}) or
             (args.e == 54 and args.profile in {"h4", "h5", "h8"}))),
            "W12 sectors require an audited beta chart")
    require(not args.leaf_ac180 or args.leaf_w12, "Residual AC180 requires the exact W12 pass")
    require(not args.leaf_w12 or (args.w12_cut and args.resume_affine and args.nested),
            "Leaf W12 requires a checked residual checkpoint")
    require(not args.pkg15 or (args.w12_pilot and not args.no_fibred),
            "pkg15 requires exact beta pilot with fibred membership checks")
    require(not args.w12_sector_ac or (args.w12_selectors and args.w12_pilot),
            "Sector AC requires diagnostic affine-selector mode")
    require(0 <= args.part < args.parts, "Invalid recovery partition")
    require(args.prior or args.parts == 1, "Partial replay needs a prior checkpoint")
    require(args.prior or args.prior_parity_mask is None, "Parity filter requires archived assignments")
    require(not args.affine_remainder or (args.prior and args.parts == 1), "Remainder requires a complete checkpoint")
    result = run(args)
    engine.checkpoint(args.out, result)
    print("SUMMARY", json.dumps({k: v for k, v in result.items() if k not in {"results", "w12"}}), flush=True)


if __name__ == "__main__":
    main()
