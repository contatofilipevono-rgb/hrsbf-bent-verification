"""Bit-packed certificates for affine-pencil and polar one-bit cuts."""
import ctypes
import time
from itertools import combinations


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def basis(rows, rank_limit=None):
    pivots = {}
    for row in rows:
        while row:
            pivot = row.bit_length() - 1
            if pivot not in pivots:
                pivots[pivot] = row
                if rank_limit is not None and len(pivots) > rank_limit:
                    return pivots
                break
            row ^= pivots[pivot]
    return pivots


def reduce_mask(mask, pivots):
    for pivot in sorted(pivots, reverse=True):
        if (mask >> pivot) & 1:
            mask ^= pivots[pivot]
    return mask


def polar_matrices(sr, tbl):
    """Read only the degree-two slice of each S9 quadratic."""
    active = [v for v in range(tbl["n"]) if v not in sr["_lin_pivs"]]
    pos = {v: i for i, v in enumerate(active)}
    pairs = [tuple(pos.get(v) for v in bits(mon)) for mon in tbl["pair2_list"]]
    offset = tbl["off2"]
    start = offset // 8
    n_bytes = (tbl["off1"] + 7) // 8 - start
    mask = (1 << len(pairs)) - 1
    base = ctypes.addressof(sr["_buf"])
    stride = 8 * tbl["n_col_words"]
    matrices = []
    for pid in sr["_quad_ids"]:
        data = ctypes.string_at(base + pid * stride + start, n_bytes)
        support = (int.from_bytes(data, "little") >> (offset % 8)) & mask
        rows = [0] * len(active)
        for col in bits(support):
            i, j = pairs[col]
            if i is None or j is None:
                raise ValueError("S9 quadratic still references a pivot variable")
            rows[i] ^= 1 << j
            rows[j] ^= 1 << i
        matrices.append(rows)
    return active, matrices


def polar_cuts(matrices, deadline, max_weight=2):
    """Yield (local normal, quadratic-combination witness) for polar rank four."""
    if not matrices:
        return
    dim = len(matrices[0])
    row_mask = (1 << dim) - 1
    packed = [sum(row << (i * dim) for i, row in enumerate(matrix)) for matrix in matrices]

    def unpack(value):
        while value:
            yield value & row_mask
            value >>= dim

    seen = set()
    for weight in range(1, max_weight + 1):
        for combo in combinations(range(len(matrices)), weight):
            if time.perf_counter() >= deadline:
                return
            matrix = packed[combo[0]]
            for i in combo[1:]:
                matrix ^= packed[i]
            image = basis(unpack(matrix), 4)
            if len(image) != 4:
                continue
            span = [0]
            for row in image.values():
                span += [x ^ row for x in span]
            for normal in span[1:]:
                if normal not in seen:
                    seen.add(normal)
                    yield normal, combo


def exact_pencil_witness(normal, forbidden, columns, z_dim, u_dim):
    """Find a row whose UZ tensor is nonzero and factors with the given Z normal."""
    z_indices = list(bits(normal))
    if not z_indices:
        return None
    pivot = z_indices[0]
    constraints = list(forbidden)
    for u in range(u_dim):
        anchor = columns[pivot][u]
        constraints.extend(
            columns[z][u] ^ (anchor if (normal >> z) & 1 else 0)
            for z in range(z_dim) if z != pivot
        )
    pivots = basis(constraints)
    for u in range(u_dim):
        residual = reduce_mask(columns[pivot][u], pivots)
        if residual:
            w = residual & -residual
            for i in sorted(pivots):
                if (pivots[i] & w).bit_count() & 1:
                    w ^= 1 << i
            assert (w & columns[pivot][u]).bit_count() & 1
            return w
    return None


def pencil_columns(monomials, coefficients, split, nq):
    """Build restrictions and the coefficient columns of the UZ bilinear block."""
    z, y, u = split
    groups = "Z" * z + "Y" * y + "U" * u
    columns = [[0] * u for _ in range(z)]
    forbidden = []
    y_terms = []
    for monomial, value in zip(monomials, coefficients):
        value >>= nq
        if not value or monomial.bit_count() < 2:
            continue
        indices = tuple(bits(monomial))
        kind = "".join(sorted(groups[i] for i in indices))
        if kind == "UZ":
            zi, ui = indices
            columns[zi][ui - z - y] = value
        elif kind == "UY":
            y_terms.append(value)
        elif kind in ("UUU", "UUY", "UYY", "YYY", "UUZ", "UU", "UZZ", "UYZ"):
            forbidden.append(value)
    return forbidden, y_terms, columns


def pencil_cuts(columns, row_masks, deadline, max_weight=2):
    """Yield rank-one Z normals from basis rows and short XORs."""
    if not columns or not columns[0]:
        return
    encoded = []
    z_dim = len(columns)
    u_dim = len(columns[0])
    if time.perf_counter() >= deadline:
        return
    for w in row_masks:
        if time.perf_counter() >= deadline:
            return
        encoded.append(sum(((w & col).bit_count() & 1) << (i * u_dim + j)
                           for i, row in enumerate(columns) for j, col in enumerate(row)))
    seen = set()
    u_mask = (1 << u_dim) - 1
    for weight in range(1, max_weight + 1):
        for combo in combinations(range(len(encoded)), weight):
            if time.perf_counter() >= deadline:
                return
            matrix = 0
            for i in combo:
                matrix ^= encoded[i]
            if not matrix:
                continue
            pivot = (matrix & -matrix).bit_length() - 1
            beta = (matrix >> (pivot // u_dim * u_dim)) & u_mask
            alpha = 0
            for i in range(z_dim):
                row = (matrix >> (i * u_dim)) & u_mask
                if row and row != beta:
                    break
                if row:
                    alpha |= 1 << i
            else:
                if alpha not in seen:
                    seen.add(alpha)
                    w = 0
                    for i in combo:
                        w ^= row_masks[i]
                    yield alpha, w


def pack_pencil_rows(columns, row_masks):
    """Pack the UZ tensor corresponding to each cubic-combination certificate."""
    u_dim = len(columns[0])
    return [
        sum(((w & col).bit_count() & 1) << (i * u_dim + j)
            for i, row in enumerate(columns) for j, col in enumerate(row))
        for w in row_masks
    ]


def small_u_pencil_cuts(matrices, z_dim, u_dim, deadline, max_kernel_dim=12):
    """Return (Z normal, rank gain) pairs and whether rank-one search was complete.

    Matrices are packed by Z row, with u_dim bits per row. A large kernel
    contributes its basis and marks the enumeration as incomplete.
    """
    space = basis(matrices)
    if not space or not z_dim or not u_dim:
        return [], True
    lane = sum(1 << (i * u_dim) for i in range(z_dim))
    normals = set()
    complete = True
    for beta in range(1, 1 << u_dim):
        if time.perf_counter() >= deadline:
            complete = False
            break
        anchor = (beta & -beta).bit_length() - 1
        reduced = {}
        kernel = []
        for matrix in space.values():
            original = matrix
            projection = matrix ^ (((matrix >> anchor) & lane) * beta)
            while projection:
                pivot = projection.bit_length() - 1
                if pivot not in reduced:
                    reduced[pivot] = (projection, original)
                    break
                row, representative = reduced[pivot]
                projection ^= row
                original ^= representative
            else:
                packed_alpha = (original >> anchor) & lane
                kernel.append(sum(1 << (i // u_dim) for i in bits(packed_alpha)))
        if len(kernel) > max_kernel_dim:
            complete = False
            normals.update(kernel)
            continue
        span = [0]
        for alpha in kernel:
            span += [a ^ alpha for a in span]
        normals.update(span[1:])
    ranked = []
    for alpha in sorted(normals):
        if time.perf_counter() >= deadline:
            complete = False
            break
        packed_alpha = sum(1 << (i * u_dim) for i in bits(alpha))
        gain = u_dim - len(basis(reduce_mask(packed_alpha << j, space) for j in range(u_dim)))
        ranked.append((alpha, gain))
    ranked.sort(key=lambda p: (-p[1], p[0].bit_count(), p[0]))
    return ranked, complete


def ambient_pencil_cuts(candidates, zyu_basis, active):
    """Convert normals in the Z/Y/U basis to the original S9 variable IDs."""
    forms = [sum(((vector >> i) & 1) << j for j, vector in enumerate(zyu_basis))
             for i in range(len(active))]
    inverse = {}
    for form, v in zip(forms, active):
        mask = 1 << v
        while form:
            pivot = form.bit_length() - 1
            if pivot not in inverse:
                inverse[pivot] = (form, mask)
                break
            prev_form, prev_mask = inverse[pivot]
            form ^= prev_form
            mask ^= prev_mask
    if len(inverse) != len(active):
        raise ValueError("Expected a complete Z/Y/U basis")
    for alpha, witness in candidates:
        absolute_mask = 0
        while alpha:
            normal, mask = inverse[alpha.bit_length() - 1]
            alpha ^= normal
            absolute_mask ^= mask
        yield absolute_mask, witness


def probe_small_split(candidates, specialize, pick_tower, deadline, max_candidates=8):
    """Accept a one-bit split only after checking both complete branches."""
    seen = set()
    for normal, witness in candidates:
        if time.perf_counter() >= deadline or len(seen) >= max_candidates:
            return None
        if not normal or normal in seen:
            continue
        seen.add(normal)
        children = []
        for value in (0, 1):
            if time.perf_counter() >= deadline:
                return None
            child = specialize(normal, value)
            if child["closed_unsat"] or not child["_cub_ids"]:
                children.append(child)
                continue
            tower = pick_tower(child)
            if not tower or not (
                0 < tower["z_dim"] <= 6
                and tower["n_roots"] <= 32
                and len(tower["roots"]) == tower["n_roots"]
            ):
                break
            children.append(child)
        if len(children) == 2:
            return normal, witness, children
    return None
