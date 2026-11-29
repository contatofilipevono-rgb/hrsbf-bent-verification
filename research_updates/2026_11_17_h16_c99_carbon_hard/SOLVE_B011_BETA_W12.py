"""Exact degree-five vanishing spaces on W12 charts of the B0_11 beta profiles."""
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
    quadrics, quartics, dimensions = [], [], []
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
                if degree <= 2:
                    quadrics.append([monomials[i.bit_length() - 1] for i in engine.bits(relation)])
                elif degree == 4:
                    quartics.append([monomials[i.bit_length() - 1] for i in engine.bits(relation)])
        dimensions.append(count - len(pivots))
    return quadrics, quartics, dimensions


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


def exact_pilot(env, state, targets, lib9, tbl):
    """Use joint exact targets; project out extra dimensions existentially."""
    _, _, _, tables = engine.image(env, state, COSETS)
    trace = []
    polys = set()
    # Keep W_ff first so its possible linear consequences are separately auditable.
    groups = [(z,) for z in COSETS]
    groups.extend(group for size in range(2, 6) for group in combinations(COSETS, size))
    evaluated = set()
    for group in groups:
        pivots = engine.coordinates({m for z in group for m in tables[z][1]})
        width = len(pivots)
        if width > MAX_JOINT_RANK:
            trace.append({"cosets": group, "joint_rank": width, "skipped": True})
            continue
        forms = [pivots[p] for p in sorted(pivots)]
        valid = np.ones(1 << width, dtype=np.bool_)
        for z in group:
            valid &= engine.projected_spectrum(tables[z][1], pivots) == targets[z]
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
            linear, quadratic = engine.fibred.lift_le2_poly_masks_to_psets(
                low, [[b.bit_length() - 1 for b in engine.bits(mask)] for mask in chart])
            polys.update(frozenset(p) for p in linear + quadratic)
            entry["charts"].append({
                "forms": list(map(hex, chart)), "points_sha256": chart_id,
                "projected_points": len(projected), "kernel_dim_d0_to_d5": dimensions,
                "linears": [sorted(map(hex, row)) for row in linear],
                "quadratic_basis_sha256": engine.digest(sorted(map(sorted, quadratic))),
                "quartic_basis_sha256": engine.digest(quartics),
            })
    rows = [set(row) for row in sorted(tuple(sorted(p)) for p in polys)]
    if rows:
        state, _ = engine.affine.inject_psets_into_s9(state, rows, lib9, tbl)
    trace.append({"degree_le2_rows": len(rows), "rows_sha256": engine.digest([sorted(r) for r in rows])})
    return state, trace, None
