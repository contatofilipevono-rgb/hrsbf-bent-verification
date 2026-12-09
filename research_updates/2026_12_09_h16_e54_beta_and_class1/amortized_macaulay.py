"""amortized_macaulay.py -- XL3 parametrico: UMA RREF para todas as folhas irmas.
Folha = sistema em x (79 vars) obtido de equacoes-base por x_k = l_k(x) + eps_k.
Mantemos eps como variaveis simbolicas P. Partes de x-grau 3 das linhas-base NAO contem eps
(so as 312 cubicas e x_j*q_i para as quadraticas ORIGINAIS; nunca as derivadas por folha).
Polinomio = set de frozensets (monomios multilineares sobre indices de x U P)."""
from itertools import product

def pmul(p, q):
    out = set()
    for a, b in product(p, q): out ^= {a | b}
    return out

def amortized_falls(cubics, quads, X, P):
    xdeg = lambda m: len(m - P)
    rows, orig = [], []
    for k, c in enumerate(cubics): rows.append(c); orig.append(('c', k, None))
    for i, q in enumerate(quads):
        for j in [None] + sorted(X):
            r = q if j is None else pmul(q, {frozenset([j])})
            rows.append(r); orig.append(('q', i, j))
    for r in rows:  # pre-condicao da amortizacao
        assert all(xdeg(m) < 3 or not (m & P) for m in r), "topo depende de eps"
    key = lambda m: (xdeg(m), len(m), tuple(sorted(m)))
    cols = sorted({m for r in rows for m in r}, key=key)
    pos = {m: i for i, m in enumerate(cols)}
    top = 1 << max((pos[m] for m in cols if xdeg(m) <= 2), default=-1) + 1  # bits >= top: x-grau 3
    piv, falls = {}, []
    for i, r in enumerate(rows):
        v, c = sum(1 << pos[m] for m in r), 1 << i
        while v >= top:                      # ainda tem x-grau 3: reduz
            l = v.bit_length() - 1
            if l not in piv: piv[l] = (v, c); break
            v ^= piv[l][0]; c ^= piv[l][1]
        if v < top and v:                    # queda: x-grau <= 2, coef. em F2[eps]
            falls.append(({cols[b] for b in range(v.bit_length()) if v >> b & 1},
                          [orig[j] for j in range(c.bit_length()) if c >> j & 1]))
    n_trivial = len(quads)                   # q_i*1 ja tem x-grau <= 2
    return falls, dict(rows=len(rows), rank_top=len(piv), useful=len(falls) - n_trivial)

def specialize(poly, eps):                   # eps: dict P-var -> 0/1
    out = set()
    for m in poly:
        if all(eps[p] for p in m if p in eps): out ^= {frozenset(v for v in m if v not in eps)}
    return out
