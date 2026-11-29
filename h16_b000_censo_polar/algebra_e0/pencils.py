from pathlib import Path
import json
from itertools import combinations
from functools import reduce
from operator import xor
import hashlib
import random

HERE = Path(__file__).resolve().parent
INPUT = HERE.parent / "entrada.json"
PAIRS = list(combinations(range(7), 2))
FULL = (1 << 256) - 1

def parity(n):
    return n.bit_count() & 1

def bits(n):
    while n:
        low = n & -n
        yield low.bit_length()-1
        n ^= low

def dot(x, y):
    return parity(x & y)

def insert(piv, row):
    while row:
        k = row.bit_length()-1
        if k not in piv:
            piv[k] = row
            return True
        row ^= piv[k]
    return False

def rot(z,k):
    return ((z << k) | (z >> (8-k))) & 255

ZS = [z for z in range(1,256) if z == min(rot(z,k) for k in range(8))]

def weight_vectors(n):
    return [sum(1 << x for x in range(1 << n) if (x >> i) & 1) for i in range(n)]

def linear_combination(rows, x):
    return reduce(xor, (rows[i] for i in bits(x)), 0)

def coeffs(tt, units):
    c = tt & 1
    l = [(tt >> u & 1) ^ c for u in units]
    b = [c ^ l[i] ^ l[j] ^ (tt >> (units[i]|units[j]) & 1)
         for i,j in combinations(range(len(units)),2)]
    return c,l,b

def read_tables():
    raw = INPUT.read_bytes()
    assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == "19aecebe53a348bd3d75b79e07b98c468faa69b9"
    return [[int(s,16) for s in row] for row in json.loads(raw)["tabelas"]]

def validate(T):
    units = [1 << i for i in range(8)]
    X = weight_vectors(8)
    prod = [x&y for x,y in combinations(X,2)]
    for k,row in enumerate(T):
        assert len(row)==256 and row[0]==0
        for z,tt in enumerate(row):
            c,l,b = coeffs(tt, units)
            assert k<48 or not any(b)
            assert (FULL*c ^ reduce(xor,(x for x,y in zip(X+prod,l+b) if y),0)) == tt
            # Translation invariance follows from checking the constant and 8 first differences.
            assert ((tt >> z) ^ tt) & 1 == 0
            assert all(((tt >> u) ^ (tt >> (u^z))) & 1 == 0 for u in units)
    assert len(T)==104

def pencil(T,z):
    omit = z.bit_length()-1
    units = [1<<i for i in range(8) if i != omit]
    coeff = [coeffs(row[z],units) for row in T]
    pack = lambda col: sum(v<<i for i,v in enumerate(col))
    return (units,[pack(col) for col in zip(*(v[1] for v in coeff))],
            [pack(col) for col in zip(*(v[2] for v in coeff))])

def product(a,b):
    out = set()
    for x in a:
        for y in b:
            out.symmetric_difference_update((x|y,))
    return out

def pfaffian(B, indices):
    if not indices:
        return {0}
    out = set()
    i = indices[0]
    for pos,j in enumerate(indices[1:],1):
        m = B[PAIRS.index((i,j))]
        if m:
            sub = indices[1:pos] + indices[pos+1:]
            out ^= product({1<<k for k in bits(m)},pfaffian(B,sub))
    return out

def eval_pf(B, indices, p):
    if not indices:
        return 1
    i = indices[0]
    return reduce(xor,(eval_pf(B,indices[1:k]+indices[k+1:],p)
                       for k,j in enumerate(indices[1:],1) if dot(B[PAIRS.index((i,j))],p)),0)

def max_rank(B):
    # A least-degree nonzero ANF monomial is itself a witness at its support.
    for r in (6,4,2):
        for J in combinations(range(7),r):
            polynomial = pfaffian(B,J)
            if polynomial:
                p = min(polynomial,key=lambda x:(x.bit_count(),x))
                assert eval_pf(B,J,p)
                return r,p,J
    return 0,0,()

def radical_basis(rows,n):
    piv = {}
    for row in rows:
        insert(piv,row)
    basis = []
    for i in range(n):
        if i not in piv:
            w = 1<<i
            for j,row in sorted(piv.items()):
                w |= dot(w,row)<<j
            basis.append(w)
    return basis

def make_rows(B,p):
    rows = [0]*7
    for (i,j),b in zip(PAIRS,B):
        if dot(b,p):
            rows[i] |= 1<<j
            rows[j] |= 1<<i
    return rows

def report(T):
    result = {}
    rng = random.Random(74826)
    for z in ZS:
        units,L,B = pencil(T,z)
        r,p,J = max_rank(B)
        Ts = [row[z] for row in T]
        bad = None
        for x in [0,p]+[rng.getrandbits(104) for _ in range(64)]:
            tt = linear_combination(Ts,x)
            rows = make_rows(B,x)
            rad = radical_basis(rows,7)
            balanced = any(((tt >> linear_combination(units,w)) ^ tt)&1 for w in rad)
            assert balanced == (tt.bit_count()==128)
            assert (tt.bit_count()//16 & 1) == (len(rad)==1 and not balanced)
            if len(rad)==1:
                w = sum(eval_pf(B,tuple(i for i in range(7) if i!=j),x)<<j for j in range(7))
                assert w==rad[0]
                ell = reduce(xor,(dot(L[i],x) for i in bits(w)),0)
                if ell != balanced and bad is None:
                    bad = dict(x=hex(x),v=hex(w),weight=tt.bit_count(),linear=ell)
        result[hex(z)] = dict(section_units=units,upper_triangle=list(map(hex,B)),
            linear=list(map(hex,L)),rank_max=r,witness_p=hex(p),minor=J,
            counterexample_linear_only=bad)
    return result

if __name__ == "__main__":
    T = read_tables()
    validate(T)
    R = report(T)
    (HERE/"pencils.json").write_text(json.dumps(R,indent=2)+"\n")
    print({r:[z for z,v in R.items() if v["rank_max"]==r] for r in (0,2,4,6)})
