"""Exact degree-five vanishing spaces on W12 charts of the B0_11 beta profiles."""
import ctypes
from itertools import combinations

import numpy as np

import SOLVE_B011_CLASS2_CLASS3A as engine

COSETS = (0xff, 0x55, 0x33, 0x11, 0x77)
MAX_JOINT_RANK = 18


def boolean_vanishing(points, width):
    """Ordered elimination gives a kernel basis at every degree from 0 through 5."""
    evaluations = [
        int.from_bytes(np.packbits(((points >> bit) & 1).astype(np.uint8),
                                   bitorder="little").tobytes(), "little")
        for bit in range(width)
    ]
    all_points = (1 << len(points)) - 1
    pivots = {}
    monomials = []
    count = 0
    low, quartics, dimensions = [], [], []
    for degree in range(6):
        for indices in combinations(range(width), degree):
            ev = all_points
            for bit in indices:
                ev &= evaluations[bit]
            monomials.append(sum(1 << bit for bit in indices))
            relation = 1 << count
            count += 1
            while ev:
                lead = ev.bit_length() - 1
                row = pivots.get(lead)
                if row is None:
                    pivots[lead] = ev, relation
                    break
                ev ^= row[0]
                relation ^= row[1]
            else:
                if degree <= 3:
                    low.append([monomials[i.bit_length() - 1] for i in engine.bits(relation)])
                elif degree == 4:
                    quartics.append([monomials[i.bit_length() - 1] for i in engine.bits(relation)])
        dimensions.append(count - len(pivots))
    return low, quartics, dimensions


def ff_linear(env, state, lib9, tbl):
    _, _, _, tables = engine.image(env, state, (0xff,))
    pivots = engine.coordinates(tables[0xff][1])
    if len(pivots) > MAX_JOINT_RANK:
        return state, {"rank": len(pivots), "skipped": True}
    w = engine.projected_spectrum(tables[0xff][1], pivots)
    points = np.flatnonzero(w == 128)
    forms = [pivots[p] for p in sorted(pivots)]
    eqs = []
    if len(points):
        origin = int(points[0])
        direction = engine.coordinates({int(x) ^ origin for x in points if int(x) != origin})
        for j in range(len(forms)):
            if j in direction:
                continue
            ann = (1 << j) | sum(1 << k for k, row in direction.items() if row & (1 << j))
            f = 0
            for k, form in enumerate(forms):
                if ann & (1 << k):
                    f ^= form
            eqs.append((f, (ann & origin).bit_count() & 1))
    before = len(state["_lin_pivs"])
    if eqs:
        state = engine.cascade(state, eqs, lib9, tbl, 50)
        engine.require(state.get("closed_unsat") or "_lin_pivs" in state, "W_ff cascade unresolved")
    return state, {"rank": len(pivots), "admissible": len(points),
                   "equations": [[hex(m), rhs] for m, rhs in eqs],
                   "pivot_gain": None if state.get("closed_unsat") else len(state["_lin_pivs"]) - before}


def shear_state(state, forms, lib_sh, tbl):
    """Rewrite reduced s9 equations in the chart and the remaining variables."""
    coords = engine.coordinates(forms)
    engine.require([coords[k] for k in sorted(coords)] == forms, "Chart basis is not RREF")
    keys = sorted(coords)
    n, size = tbl["n"], tbl["n_col_words"] * 8
    ids = list(state["_quad_ids"]) + list(state["_cub_ids"])
    ary = (ctypes.c_uint64 * (len(ids) * tbl["n_col_words"]))()
    for i, rid in enumerate(ids):
        ctypes.memmove(ctypes.byref(ary, i * size), ctypes.byref(state["_buf"], rid * size), size)
    mask64 = (1 << 64) - 1
    for p, form in coords.items():
        tail = form ^ (1 << p)
        if tail:
            lib_sh.shear_subst_var_batch(
                ary, len(ids), tbl["n_col_words"], n, tbl["off2"], tbl["off1"], tbl["off0"],
                tbl["col2_base"], tbl["col3_base"], tbl["col_deg"], tbl["col_v0"],
                tbl["col_v1"], tbl["col_v2"], p, tail & mask64, tail >> 64)
    return ary, len(ids), keys


def chart_equations(ary, count, keys, tbl):
    """Intersect the exact reduced s9 row space with polynomials in a chart."""
    n, size = tbl["n"], tbl["n_col_words"] * 8
    mono = {}
    for degree in range(4):
        for indices in combinations(range(len(keys)), degree):
            chart_m = sum(1 << i for i in indices)
            vs = [keys[i] for i in indices]
            if degree == 0:
                col = tbl["off0"]
            elif degree == 1:
                col = tbl["off1"] + vs[0]
            elif degree == 2:
                col = tbl["pair2_col"][sum(1 << v for v in vs)]
            else:
                col = tbl["col3_base_py"][vs[0] * n + vs[1]] + vs[2] - vs[1] - 1
            mono[1 << col] = chart_m
    outside = ~sum(mono)
    pivots = {}
    local = []
    for i in range(count):
        row = int.from_bytes(ctypes.string_at(ctypes.byref(ary, i * size), size), "little")
        while v := row & outside:
            lead = v.bit_length()
            if lead not in pivots:
                pivots[lead] = row
                break
            row ^= pivots[lead]
        else:
            if row:
                local.append([mono[b] for b in engine.bits(row)])
    return local


def reject_inconsistent_points(rows, points):
    """Keep points where the specialized s9 row span does not contain one."""
    static_basis, variable = {}, []

    def insert(row, pivots):
        while row:
            if row == 1:
                return False
            lead = row.bit_length()
            if lead not in pivots:
                pivots[lead] = row
                break
            row ^= pivots[lead]
        return True

    for coefficients in rows:
        if len(coefficients) != 1 or 0 not in coefficients:
            variable.append(tuple(coefficients.items()))
        elif not insert(coefficients[0], static_basis):
            return points[:0]
    accepted = []
    for value in points:
        point = int(value)
        pivots = dict(static_basis)
        for coefficients in variable:
            row = 0
            for monomial, vector in coefficients:
                if point & monomial == monomial:
                    row ^= vector
            if not insert(row, pivots):
                break
        else:
            accepted.append(point)
    return np.array(accepted, dtype=points.dtype)


def coefficient_rows(ary, count, keys, tbl):
    """Encode local monomials with an independent symbol for each outer monomial."""
    local = {1 << p: 1 << i for i, p in enumerate(keys)}
    local_mask = sum(local)
    outer = {0: 1}
    blocks = []
    s9 = engine.minrank.s9
    for i in range(count):
        coefficients = {}
        for m in sorted(s9.row_to_pset(ary, i, tbl)):
            inner = sum(local[b] for b in engine.bits(m & local_mask))
            external = m & ~local_mask
            vector = outer.get(external)
            if vector is None:
                vector = 1 << len(outer)
                outer[external] = vector
            coefficients[inner] = coefficients.get(inner, 0) ^ vector
        blocks.append(coefficients)
    return blocks


def lift_low(engine_rows, forms, offset=0):
    """Lift local degree at most three to the current affine variables."""
    def multiply(left, right):
        product = set()
        for p in left:
            for q in right:
                product.symmetric_difference_update((p | q,))
        return product

    terms = {0: {0}}
    for i, form in enumerate(forms):
        terms[1 << i] = set(engine.bits(form)) ^ ({0} if (offset >> i) & 1 else set())
    rows = []
    for poly in engine_rows:
        result = set()
        for monomial in poly:
            if monomial not in terms:
                lead = monomial & -monomial
                result_term = terms[lead]
                rest = monomial ^ lead
                for bit in engine.bits(rest):
                    result_term = multiply(result_term, terms[bit])
                terms[monomial] = result_term
            result ^= terms[monomial]
        if result:
            rows.append(frozenset(result))
    return rows


def exact_pilot(env, state, targets, lib9, tbl, lib_sh=None, archived=None, digit=None):
    """Use joint exact targets; project out extra dimensions existentially."""
    cosets = COSETS + (1,) + ((3,) if digit is not None else ())
    _, _, _, tables = engine.image(env, state, cosets)
    trace = []
    polys = set()
    # Keep W_ff first so its possible linear consequences are separately auditable.
    groups = [(z,) for z in cosets]
    groups.extend(group for size in range(2, 6) for group in combinations(COSETS, size))
    groups.extend((z, extra) for extra in cosets[len(COSETS):] for z in COSETS)
    evaluated = set()
    local_candidates = []
    images = []
    for group in groups:
        pivots = engine.coordinates({m for z in group for m in tables[z][1]})
        width = len(pivots)
        if width > MAX_JOINT_RANK:
            trace.append({"cosets": group, "joint_rank": width, "skipped": True})
            continue
        forms = [pivots[p] for p in sorted(pivots)]
        valid = np.ones(1 << width, dtype=np.bool_)
        for z in group:
            values = engine.projected_spectrum(tables[z][1], pivots)
            valid &= ((values >> 4) & 1) == digit if z == 3 else values == targets[z]
        points = np.flatnonzero(valid)
        entry = {"cosets": group, "joint_rank": width, "admissible": len(points), "charts": []}
        trace.append(entry)
        if not len(points):
            return state, trace, group
        for start in sorted({0, max(0, width - 12)}):
            chart = forms[start:start + 12]
            projected = np.unique((points >> start) & ((1 << len(chart)) - 1))
            chart_id = engine.digest([chart, projected.tolist()])
            if chart_id in evaluated:
                continue
            evaluated.add(chart_id)
            low, quartics, dimensions = boolean_vanishing(projected, len(chart))
            images.append((chart, projected))
            local_candidates.append((len(projected) / (1 << len(chart)), chart, projected, entry["charts"], dimensions))
            linear, quadratic = engine.fibred.lift_le2_poly_masks_to_psets(
                [p for p in low if all(m.bit_count() <= 2 for m in p)], [[b.bit_length() - 1 for b in engine.bits(mask)] for mask in chart])
            polys.update(frozenset(p) for p in linear + quadratic)
            entry["charts"].append({
                "forms": list(map(hex, chart)), "points_sha256": chart_id,
                "projected_points": len(projected), "kernel_dim_d0_to_d5": dimensions,
                "linears": [sorted(map(hex, row)) for row in linear],
                "quadratic_basis_sha256": engine.digest(sorted(map(sorted, quadratic))),
                "quartic_basis_sha256": engine.digest(quartics),
            })
    if lib_sh is not None:
        tested = 0
        for _, forms, candidates, entries, prev_dims in sorted(
                local_candidates, key=lambda x: (x[0], len(x[1])))[:6]:
            ary, count, keys = shear_state(state, forms, lib_sh, tbl)
            local = chart_equations(ary, count, keys, tbl)
            keep = np.ones(len(candidates), dtype=np.bool_)
            for poly in local:
                value = np.zeros(len(candidates), dtype=np.bool_)
                for m in poly:
                    value ^= (candidates & m) == m
                keep &= ~value
            filtered = candidates[keep]
            linear_screen = None
            if tested < 2 and 0 < len(filtered) <= 256 and len(keys) >= 6:
                blocks = coefficient_rows(ary, count, keys, tbl)
                screened = reject_inconsistent_points(blocks, filtered)
                linear_screen = {"checked": len(filtered), "survived": len(screened),
                                 "coefficient_sha256": engine.digest([{m: hex(row) for m, row in block.items()}
                                                                      for block in blocks])}
                filtered = screened
                tested += 1
            local_info = {"forms": list(map(hex, forms)), "projected_s9_rows": len(local),
                          "s9_rows_sha256": engine.digest(local),
                          "projected_points_before": len(candidates), "projected_points_after": len(filtered)}
            if linear_screen is not None:
                local_info["linear_screen"] = linear_screen
            entries.append({"s9_coupled": local_info})
            images.append((forms, filtered))
            if not len(filtered):
                return state, trace, ("s9",)
            if len(filtered) == len(candidates):
                continue
            low, quartics, dimensions = boolean_vanishing(filtered, len(forms))
            local_info["kernel_gain_d0_to_d5"] = [after - before for before, after in zip(prev_dims, dimensions)]
            local_info["quartic_basis_sha256"] = engine.digest(quartics)
            polys.update(lift_low(low, forms))
    before_injection = state
    rows = [set(row) for row in sorted(tuple(sorted(p)) for p in polys)]
    if rows:
        state, _ = engine.affine.inject_psets_into_s9(state, rows, lib9, tbl, verify_subst=True)
    summary = {"injected_rows": len(rows), "rows_sha256": engine.digest([sorted(r) for r in rows])}
    if archived is not None:
        summary["archived_open"] = len(archived["open_survivors"])
        summary["open_after"] = ([] if state["closed_unsat"] else
                                 project_partition(archived, state, [([], np.array([0]))]))
        if "_lin_pivs" in state and not state["closed_unsat"]:
            # Affine charts were built before the new pivots, so use that original chart below.
            summary["open_after_charts"] = project_partition(archived, before_injection, images)
            summary["open_after"] = sorted(set(summary["open_after"]) & set(summary["open_after_charts"]))
    trace.append(summary)
    return state, trace, None

def project_partition(case, state, tables):
    """Reject archived leaves using linear compatibility with each exact chart image."""
    fix = [int(f, 16) for f in case["fix_forms"]]
    translated, shifts = [], 0
    for i, f in enumerate(fix):
        rhs = 0
        for p, (mask, b) in state["_lin_pivs"].items():
            if f >> p & 1:
                f ^= mask
                rhs ^= b
        translated.append(f)
        shifts |= rhs << i
    pending = set(case["open_survivors"])
    for forms, candidates in tables:
        pivots, rels = {}, []
        for i, f in enumerate(translated + forms):
            row = 1 << i
            while f:
                lead = f.bit_length()
                if lead not in pivots:
                    pivots[lead] = f, row
                    break
                other, relation = pivots[lead]
                f ^= other
                row ^= relation
            else:
                rels.append(row)
        if not rels:
            continue
        k = len(fix)
        chart_mask = (1 << k) - 1
        def signature(word, masks):
            return sum(((word & m).bit_count() & 1) << i for i, m in enumerate(masks))
        right = [row >> k for row in rels]
        left = [row & chart_mask for row in rels]
        values = {signature(int(point), right) for point in candidates}
        pending = {branch for branch in pending if signature(branch ^ shifts, left) in values}
        if not pending:
            break
    return sorted(pending)

def affine_selectors(points, width):
    """Find an affine basis dual to every point of the exact four-point image."""
    dual = {}
    for coefs in range(1 << (width + 1)):
        image = [((coefs & (y | (1 << width))).bit_count() & 1) for y in points]
        if sum(image) == 1:
            dual.setdefault(image.index(1), coefs)
    return [dual[i] for i in range(len(points))] if len(dual) == len(points) else []


def ff_interpolation(env, state, lib9, tbl, refine_child=None):
    """Pull back sectionwise s9 consequences using affine selectors on W_ff=128."""
    _, _, _, tables = engine.image(env, state, (0xff,))
    pivots = engine.coordinates(tables[0xff][1])
    width = len(pivots)
    if width > 3:
        return state, {"rank": width, "skipped": True}
    forms = [pivots[p] for p in sorted(pivots)]
    points = np.flatnonzero(engine.projected_spectrum(tables[0xff][1], pivots) == 128).tolist()
    dual = affine_selectors(points, width)
    info = {"rank": width, "ff_target_points": points, "sections": []}
    if not points:
        return state, {**info, "exact_empty": True}
    if not dual:
        return state, {**info, "skipped": True}
    s9 = engine.minrank.s9
    old_pivots = set(state["_lin_pivs"])
    lifted = set()
    for value, gate in zip(points, dual):
        local = {0} if gate >> width else set()
        for j, form in enumerate(forms):
            if (gate >> j) & 1:
                local ^= set(engine.bits(form))
        constraints = [(form, (value >> j) & 1) for j, form in enumerate(forms)]
        child = engine.cascade(state, constraints, lib9, tbl, 40)
        section = {"value": value, "selector": sorted(map(hex, local)),
                   "state": engine.gamma.state_sig(child)}
        info["sections"].append(section)
        if refine_child is not None and not child["closed_unsat"]:
            child = refine_child(child, value)
            section["after_sector_ac"] = engine.gamma.state_sig(child)
        if child["closed_unsat"]:
            lifted.add(frozenset(local))
            section["reason"] = child["closed_by"]
            continue
        engine.require("_lin_pivs" in child, "Section cascade did not settle")
        implications = [
            set(engine.bits(mask)) ^ ({0} if rhs else set())
            for i, (mask, rhs) in child["_lin_pivs"].items() if i not in old_pivots
        ]
        implications += [s9.row_to_pset(child["_buf"], i, tbl) for i in child["_quad_ids"]]
        kept = set()
        for row in implications:
            product = set()
            for m in local:
                for term in row:
                    product.symmetric_difference_update((m | term,))
            if product:
                kept.add(frozenset(product))
        section["lifted"] = len(kept)
        section["sha256"] = engine.digest(sorted(sorted(p) for p in kept))
        lifted.update(kept)
    if lifted:
        rows = [set(p) for p in sorted(tuple(sorted(row)) for row in lifted)]
        state, _ = engine.affine.inject_psets_into_s9(state, rows, lib9, tbl, verify_subst=True)
    return state, {**info, "lifted": len(lifted)}
