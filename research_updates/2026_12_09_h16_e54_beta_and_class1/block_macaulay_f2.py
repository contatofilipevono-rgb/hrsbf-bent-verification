"""
block_macaulay_f2.py -- Macaulay/XL em ordem de blocos sobre F_2[x]/(x_i^2+x_i),
com multiplicadores SOMENTE em z (nao aumentam o grau em r) e certificado verificavel.
"""
from itertools import combinations


def pmul(p, q):
    out = set()
    for a in p:
        for b in q:
            out ^= {a | b}
    return out


def substitute(poly, var, repl):
    out = set()
    for m in poly:
        if var in m:
            out ^= pmul({m - {var}}, repl)
        else:
            out ^= {m}
    return out


def zmonomials(Z, delta):
    Z = sorted(Z)
    for d in range(delta + 1):
        for c in combinations(Z, d):
            yield frozenset(c)


def block_macaulay(eqs, R_ELIM, R_FREE, Z, delta=1, max_total_deg=None):
    def key(m):
        return (len(m & R_ELIM), len(m & R_FREE), len(m), tuple(sorted(m)))

    rows, origin = [], []
    for k, E in enumerate(eqs):
        for mu in zmonomials(Z, delta):
            P = pmul({mu}, E)
            if P and (max_total_deg is None or max(len(m) for m in P) <= max_total_deg):
                rows.append(P)
                origin.append((k, mu))
    cols = sorted({m for P in rows for m in P}, key=key)
    pos = {m: i for i, m in enumerate(cols)}
    vecs = [sum(1 << pos[m] for m in P) for P in rows]
    certs = [1 << i for i in range(len(rows))]
    pivots = {}
    for i in range(len(vecs)):
        v, c = vecs[i], certs[i]
        while v:
            lead = v.bit_length() - 1
            if lead not in pivots:
                pivots[lead] = (v, c)
                break
            pv, pc = pivots[lead]
            v ^= pv
            c ^= pc

    def decode(v):
        return {cols[b] for b in range(v.bit_length()) if (v >> b) & 1}

    pureZ, affine_r = [], []
    for lead, (v, c) in pivots.items():
        m = cols[lead]
        cert = [origin[j] for j in range(c.bit_length()) if (c >> j) & 1]
        if not (m & (R_ELIM | R_FREE)):
            pureZ.append((decode(v), cert))
        elif not (m & R_ELIM) and len(m & R_FREE) <= 1:
            affine_r.append((decode(v), cert))
    stats = dict(
        rows=len(rows),
        cols=len(cols),
        rank=len(pivots),
        cols_rdeg_ge2=sum(1 for m in cols if len(m & (R_ELIM | R_FREE)) >= 2),
    )
    return pureZ, affine_r, stats


def verify(poly, cert, eqs):
    acc = set()
    for k, mu in cert:
        acc ^= pmul({mu}, eqs[k])
    return acc == poly
