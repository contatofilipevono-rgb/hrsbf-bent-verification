"""Exact central Walsh mod 32 portability test on the 24 H16 representatives."""
import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import sys
from time import perf_counter

import verify_gen29_m9 as h
from audit_profile_and_overlap import CLASS_I, K1, profiles

ELL0 = h.mask([1, 9, 15, 28])
UPPER = [sum(1 << u for u in range(128) if u >> j & 1) for j in range(7)]
EXPONENTS = [0, *(1 << i for i in range(111)),
             *(1 << i | 1 << j for i, j in combinations(range(111), 2))]
COLUMN = {mon: 1 << i for i, mon in enumerate(EXPONENTS)}


def anf_degree(word):
    for j, upper in enumerate(UPPER):
        word ^= (word << (1 << j)) & upper
    return max((m.bit_count() for m in h.bits(word)), default=0)


def polynomial_vectors(polynomials):
    return [sum(COLUMN[mon] for mon in poly) for poly in polynomials]


def exact_polynomials(anchor, directions, active, targets):
    base = h.diagonal_rows(h.xor_selected(h.orb, anchor))
    tangent = [h.diagonal_rows(h.xor_selected(h.orb, v)) for v in directions]
    mon1 = [1 << i for i in active]
    polynomials = {}
    for z, bit in targets.items():
        section = [u for u in range(256) if not u & (z & -z)]

        def fold(word):
            assert all((word >> u ^ word >> (u ^ z)) & 1 == 0 for u in section)
            return sum((word >> u & 1) << j for j, u in enumerate(section))

        truth = fold(base[z])
        delta = [fold(row[z]) for row in tangent]
        assert anf_degree(truth) <= 3 and all(anf_degree(w) <= 2 for w in delta)
        wt = truth.bit_count()
        assert wt % 4 == 0
        poly = {0} if ((wt >> 2) & 1) ^ bit else set()
        for i, w in enumerate(delta):
            difference = w.bit_count() - 2 * (truth & w).bit_count()
            assert difference % 4 == 0
            if difference & 4:
                poly.add(mon1[i])
        for i, j in combinations(range(len(delta)), 2):
            pt = delta[i] & delta[j]
            assert pt.bit_count() % 2 == 0
            integer_coefficient = -2 * (pt.bit_count() - 2 * (truth & pt).bit_count())
            if integer_coefficient & 4:
                poly.add(mon1[i] | mon1[j])
        # Independently test the pulled-back equation with direct weights.
        for seed in (0, 1, 3, 101, 1000003-z, 3000001+z, (1 << len(delta))-1):
            select = seed & ((1 << len(delta))-1)
            ambient = h.xor_selected(mon1, select)
            local = truth ^ h.xor_selected(delta, select)
            assert (sum((ambient & mon) == mon for mon in poly) & 1) == ((local.bit_count() >> 2) & 1) ^ bit
        polynomials[z] = poly
    return polynomials


def basic_slice(side, e):
    anchor = (h.A if side else 0) ^ h.xor_selected(h.lmask, e)
    solution = h.affine_restriction([h.mapv(h.V, ELL0)], [h.dot(anchor, ELL0)], len(h.V))
    assert solution is not None and len(solution[1]) == 103
    offset, basis = solution
    origin = anchor ^ h.xor_selected(h.V, offset)
    tangent = [h.xor_selected(h.V, d) for d in basis]
    assert not h.dot(origin, ELL0) and all(not h.dot(v, ELL0) for v in tangent)
    return origin, tangent


def verify_sector_a13():
    # On B0_00 the primal diagonal is identically zero on all 111 directions.
    assert all(h.diagonal_rows(h.xor_selected(h.orb, c))[0] == 0 for c in h.cb)
    _, gamma, _ = profiles()
    assert len(gamma) == 8
    assert set(int(v) for row in gamma for v in row) <= set(range(-256, 257, 16))
    patterns = {tuple((int(value) // 16) & 1 for value in row[1:]) for row in gamma}
    pattern, = patterns
    assert [z for z, bit in zip(h.reps[1:], pattern) if bit] == [3,9,23,29,43,53,63,111]
    return dict(zip(h.reps[1:], pattern))


def run_native(repo, specifications, gamma_targets):
    source = repo.resolve() / "research_updates/2026_11_17_h16_c99_carbon_hard"
    sys.path.insert(0, str(source))
    import SOLVE_B111_B011_POISSON_ALGEBRA as spois
    s9, s60 = spois.s9, spois.s60c
    assert [set(group) for group in spois.diag_v2.build_orbits_116()] == h.supports
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    reports = []

    def stats(state):
        if state["closed_unsat"]:
            return {"status":"cascade_contradiction","stage":state.get("closed_by")}
        return {"status":"open","dimension":111-len(state["_lin_pivs"]),
                "quadratics":len(state["_quad_ids"]), "cubics":len(state["_cub_ids"])}

    for side in (1, 0):
        env = spois.build_cell_root_sound("B0_11" if side else "B0_00", libs)
        assert env["force_k"] == -1
        tbl, root = env["tbl"], env["root"]
        assert not root["closed_unsat"]
        directions = env["cb111"]
        origin = env["origin111"]
        anchor_sign = h.A if side else 0
        assert origin == anchor_sign and directions == h.cb
        for item in specifications:
            if item["c57"] != side:
                continue
            start = perf_counter()
            e = item["e"]
            value = origin ^ h.xor_selected(h.lmask, e)
            forms = env["a14_forms"] + ([ELL0] if ELL0 not in env["a14_forms"] else [])
            extras = [(h.mapv(directions, f), h.dot(f, (value ^ origin) if f != ELL0 else origin))
                      for f in forms]
            state = s9.run_branch_cascade(lib9, root["_buf"], root["_quad_ids"], root["_cub_ids"],
                                         root["_lin_pivs"], extras, tbl, max_xl_rounds=25, verify_subst=True)
            before = stats(state)
            result = {"e":e,"c57":side,"before":before}
            if not state["closed_unsat"]:
                active = sorted(set(range(111))-state["_lin_pivs"].keys())
                _, _, affine, tangent = s60.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"],
                                                                 state["_lin_pivs"], active)
                coeff_origin = origin ^ h.xor_selected(directions, affine)
                coeff_basis = [h.xor_selected(directions, v) for v in tangent]
                assert h.layer_value(coeff_origin) == h.layer_value(value)
                assert not h.dot(ELL0, coeff_origin) and all(not h.dot(ELL0,v) for v in coeff_basis)
                rows = exact_polynomials(coeff_origin, coeff_basis, active, gamma_targets if side else
                                         dict.fromkeys(h.reps[1:],0))
                native = [s9.row_to_pset(state["_buf"], idx, tbl) for idx in state["_quad_ids"]]
                baseline = polynomial_vectors(native)
                span = h.pivots(baseline)
                additions = []
                for z, poly in rows.items():
                    reduced = h.reduce(polynomial_vectors([poly])[0], span)
                    if reduced:
                        span[reduced.bit_length() - 1] = reduced
                        additions.append(z)
                assert len(additions) == h.rank(baseline + polynomial_vectors(rows.values())) - h.rank(baseline)
                closed, *_ = s60.inject_psets_into_s9(state, [rows[z] for z in additions], lib9, tbl)
                result.update({"independent_added":len(additions),"selected_labels":additions,"after":stats(closed)})
            result["seconds"] = round(perf_counter()-start, 3)
            reports.append(result)
            print(json.dumps(result), flush=True)
            Path("gen32/native_results.json").write_text(json.dumps(reports,indent=2)+"\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path)
    args = parser.parse_args()
    gamma_targets = verify_sector_a13()
    found = []
    for side, labels in ((1,CLASS_I),(0,K1)):
        target = gamma_targets if side else dict.fromkeys(h.reps[1:],0)
        for e in labels:
            assert e & 1
            origin, tangent = basic_slice(side, e)
            polynomials = exact_polynomials(origin, tangent, list(range(len(tangent))), target)
            vectors = polynomial_vectors(polynomials.values())
            item = {"c57":side,"e":e,"dimension":len(tangent),"rank":h.rank(vectors),
                    "origin":hex(origin),"directions":list(map(hex,tangent)),
                    "poly_by_z":{hex(z):list(map(hex,sorted(p))) for z,p in polynomials.items()}}
            found.append(item)
            print(side,e,"rank",item["rank"],flush=True)
    print("rank counts",Counter((x["c57"],x["rank"]) for x in found),flush=True)
    Path("gen32/port_certificate.json").write_text(json.dumps({"gamma_targets":gamma_targets,"records":found},
                                                              separators=(",",":"))+"\n")
    if args.repo:
        run_native(args.repo, found, gamma_targets)


if __name__ == "__main__":
    main()
