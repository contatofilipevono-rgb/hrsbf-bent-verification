"""Exact M5 profile transport and extension from six fibers to z=0x15."""
import json
from pathlib import Path
from time import perf_counter

import numpy as np

import verify_gen29_m9 as h

CLASS_I = (1, 3, 11, 29, 33, 35, 43, 61)
K1 = (1, 3, 9, 11, 21, 23, 29, 31, 33, 35, 41, 43, 53, 55, 61, 63)
Z = 0x15
SHORT = h.ZZ[:6]


def profiles():
    perm = [h.reps.index(min(h.orbit8(sum(1 << (5*j % 8) for j in h.bits(z))))) for z in h.reps]
    assert all(perm[h.reps.index(z)] == h.reps.index(z) for z in (*SHORT, Z))
    # Independent check of the labeled quotient action on all inputs.
    for x in range(65536):
        y = sum(1 << (5*j % 16) for j in h.bits(x))
        z = (x & 255) ^ (x >> 8)
        assert ((y & 255) ^ (y >> 8)) == sum(1 << (5*j % 8) for j in h.bits(z))
    data = h.enumerate_duals()[0]
    constraints, disagreements = h.all_constraints()
    assert not disagreements
    numerators = data.astype(np.int32) @ h.matrix.astype(np.int32).T
    assert not np.any(numerators % 256)
    signs = numerators // 256
    keep = np.ones(len(data), dtype=bool)
    for points, rhs in constraints.items():
        multiplicity = [sum(int(points >> v & 1) for v in orbit) for orbit in h.orbit_pts]
        keep &= (signs @ multiplicity) % 16 == rhs[0]
    survivors = data[keep]
    i, j = (h.reps.index(z) for z in (255, 85))
    beta = survivors[(survivors[:, i] == 128) & (survivors[:, j] == 0)]
    gamma = survivors[(survivors[:, i] == 0) & (survivors[:, j] == 64)]
    assert len(survivors) == 16 and len(beta) == 6
    assert np.array_equal(beta[:, perm], beta)
    assert not np.any(beta[:, h.reps.index(Z)])
    return beta, gamma, perm


def extension_system(forms, z=Z, observed=SHORT):
    """Split z=0x15 into coordinates shared with the first six and private directions."""
    sliced = h.annihilator([h.mapv(h.V, form) for form in forms], len(h.V))
    directions = [h.xor_selected(h.V, v) for v in sliced]
    rows = [h.diagonal_rows(h.xor_selected(h.orb, v)) for v in directions]
    short_forms = sum([h.local_map(point, rows)[1] for point in observed], [])
    local_basis, local_forms = h.local_map(z, rows)
    d = len(local_basis)
    private = h.pivots(h.mapv(local_forms, v) for v in h.annihilator(short_forms, len(rows)))
    shared = [1 << i for i in range(d) if i not in private]
    assert h.rank(list(private.values()) + shared) == d
    # R^8 translates u by z and leaves g_z unchanged. One bit chooses a transversal.
    section = [u for u in range(256) if not (u & (z & -z))]

    def fold(word):
        result = 0
        for i, u in enumerate(section):
            assert (word >> u ^ word >> (u ^ z)) & 1 == 0
            result |= (word >> u & 1) << i
        return result

    table = []
    for tags in (shared, list(private.values())):
        words = [fold(h.xor_selected(local_basis, t)) for t in h.span(tags)]
        table.append(np.frombuffer(b"".join(w.to_bytes(16, "little") for w in words), dtype="<u8").reshape(-1, 2))
    coordinate_rows = [h.normal(h.mapv(local_forms, 1 << i), private) for i in range(len(directions))]
    lifted_forms = [sum(1 << i for i, v in enumerate(coordinate_rows) if v & t) for t in shared]
    assert h.rank(lifted_forms) == len(shared)
    assert h.rank(short_forms + lifted_forms) == h.rank(short_forms)
    return directions, fold, table, [h.rank(short_forms), d, len(shared), len(private)], lifted_forms


def hits(anchor, shared, private, target):
    """For each shared class, find one lift with the requested signed Walsh value."""
    words = shared ^ np.frombuffer(anchor.to_bytes(16, "little"), dtype="<u8")
    wanted = (256 - target) // 4
    chosen = np.full(len(words), -1, dtype=np.int32)
    outstanding = np.arange(len(words))
    for key, delta in enumerate(private):
        match = np.bitwise_count(words[outstanding] ^ delta).sum(axis=1) == wanted
        chosen[outstanding[match]] = key
        outstanding = outstanding[~match]
        if not len(outstanding):
            break
    assert np.all(np.bitwise_count(words[chosen >= 0] ^ private[chosen[chosen >= 0]]).sum(axis=1) == wanted)
    return chosen


def main():
    start = perf_counter()
    beta, gamma, perm = profiles()
    gamma_targets = sorted(set(map(int, gamma[:, h.reps.index(Z)])))
    zero_form = h.mask([1, 9, 15, 28])
    forms54 = [h.mask([13, 21, 38, 70]), h.mask([3, 34, 45, 78])]
    cases = [(0, e, [zero_form], [0]) for e in K1]
    cases += [(1, e, [zero_form], gamma_targets) for e in CLASS_I]
    cases += [(1, 54, forms54, [0])]
    records, systems = [], {}
    for side, e, forms, targets in cases:
        if tuple(forms) not in systems:
            systems[tuple(forms)] = extension_system(forms)
        directions, fold, (shared, private), ranks, _ = systems[tuple(forms)]
        origin = h.A * side ^ h.xor_selected(h.lmask, e)
        solution = h.affine_restriction([h.mapv(h.V, f) for f in forms], [h.dot(f, origin) for f in forms], len(h.V))
        assert solution is not None and len(solution[1]) == len(directions)
        sliced_origin = origin ^ h.xor_selected(h.V, solution[0])
        anchor = fold(h.diagonal_rows(h.xor_selected(h.orb, sliced_origin))[Z])
        results = {}
        for target in targets:
            chosen = hits(anchor, shared, private, target)
            results[target] = int(np.count_nonzero(chosen >= 0))
        result = {"c57": side, "e": e, "affine_dim": len(directions), "ranks_short_local_shared_private": ranks,
                  "shared_classes": len(shared), "extendible_by_W15": results}
        records.append(result)
        print(result, flush=True)
    z = 0x05
    directions, fold, (shared, private), ranks, forms = extension_system(forms54, z, (*SHORT, Z))
    origin = h.A ^ h.xor_selected(h.lmask, 54)
    solution = h.affine_restriction([h.mapv(h.V, f) for f in forms54], [h.dot(f, origin) for f in forms54], len(h.V))
    anchor = fold(h.diagonal_rows(h.xor_selected(h.orb, origin ^ h.xor_selected(h.V, solution[0])))[z])
    targets = sorted(set(map(int, beta[:, h.reps.index(z)])))
    allowed = {target: hits(anchor, shared, private, target) >= 0 for target in targets}
    def anf(truth):
        coefs = truth.copy()
        for j in range(len(forms)):
            block = coefs.reshape(-1, 2, 1 << j)
            block[:, 1] ^= block[:, 0]
        return list(map(int, np.flatnonzero(coefs)))

    union = np.logical_or.reduce(list(allowed.values()))
    assert np.array_equal(union, allowed[0])
    common = anf(~union)
    cubic_terms = [term for term in common if term.bit_count() == 3]
    assert cubic_terms and max(term.bit_count() for term in common) == 3
    wedge_rows = {}
    for term in cubic_terms:
        for j in range(len(forms)):
            mask = 1 << j
            if not term & mask:
                wedge_rows[term | mask] = wedge_rows.get(term | mask, 0) ^ mask
    divisors = h.annihilator(list(wedge_rows.values()), len(forms))
    assert len(divisors) == 1
    ell = divisors[0]
    pivot = ell & -ell
    quadratic = set()
    for term in common:
        if term & pivot:
            for j in h.bits(ell ^ pivot):
                quadratic ^= {(term ^ pivot) | (1 << j)}
        else:
            quadratic ^= {term}
    product = set(quadratic)
    for term in quadratic:
        for j in h.bits(ell):
            product ^= {term | (1 << j)}
    assert product == set(common)
    polar = [0] * len(forms)
    for term in quadratic:
        if term.bit_count() == 2:
            i, j = h.bits(term)
            polar[i] ^= 1 << j
            polar[j] ^= 1 << i
    assert h.rank(polar) == 14
    assert any(sum((v & term) == term for term in quadratic) & 1 for v in h.annihilator(polar, len(forms)))
    obstructions = {}
    for target, values in [*allowed.items(), ("union", union)]:
        monomials = anf(~values)
        degree_hist = h.Counter(t.bit_count() for t in monomials)
        obstructions[target] = {"admissible": int(np.count_nonzero(values)),
                                "forbidden_anf_degrees": dict(degree_hist),
                                "forbidden_anf_if_sparse": monomials if len(monomials) < 100 else None}
    followup = {"z": z, "ranks_observed_local_shared_private": ranks, "shared_classes": len(shared),
                "sliced_origin": hex(origin ^ h.xor_selected(h.V, solution[0])),
                "sliced_directions": list(map(hex, directions)), "linear_coordinates_on_slice": list(map(hex, forms)),
                "obstructions": obstructions, "common_forbidden_anf": common, "cubic_wedge_kernel": divisors, "factor_linear": ell,
                "factor_quadratic": sorted(quadratic), "factor_quadratic_polar_rank": h.rank(polar)}
    print("beta followup", obstructions, "cubic wedge kernel", divisors, flush=True)
    report = {"z_reps": h.reps, "M5_permutation": perm, "beta_full_local_signed_walsh_profiles": beta.tolist(),
              "gamma_plus_W15": gamma_targets, "records": records, "beta_followup": followup}
    Path("profile_overlap_results.json").write_text(json.dumps(report, indent=2) + "\n")
    print("seconds", round(perf_counter() - start, 3), flush=True)


if __name__ == "__main__":
    main()
