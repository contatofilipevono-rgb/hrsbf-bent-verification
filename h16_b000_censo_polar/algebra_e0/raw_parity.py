"""ANF of the raw lift-independent parity and exterior certificates of its degree."""
from collections import Counter
from functools import reduce
from itertools import combinations
from operator import xor
from random import Random
import json
from pencils import HERE, ZS, bits, dot, insert, linear_combination, read_tables
from symbols import q4_tangent
from parity import compile_tables, signs_at
from pencils import product, rot, radical_basis, coeffs

def canonical(rows):
    piv={}
    for r in rows:
        insert(piv,r)
    for k in sorted(piv):
        for h in piv:
            if h>k and piv[h]>>k&1:
                piv[h] ^= piv[k]
    return tuple(piv[k] for k in sorted(piv))

def factored_parities(polar):
    out={}
    for h,t in enumerate(ZS):
        groups=set()
        for z in range(256):
            coef=polar[:,h,z].tolist()
            forms=[sum(((v>>(i+1))&1)<<j for j,v in enumerate(coef)) for i in range(8)]
            I=canonical(forms)
            groups.symmetric_difference_update([I])
        out[t]=sorted(groups)
    return out

def leading(data,W,k,chosen):
    # Bit b of a plane denotes the b-th indicator in the sum over z,t.
    factors=[[] for _ in range(k)]
    groups=[]
    for t in chosen:
        start=len(factors[0])
        for f in data[t]:
            if len(f)==k:
                for row,m in zip(factors,f):
                    row.append(m)
        groups.append(((1<<(len(factors[0])-start))-1)<<start)
    planes=[[sum(dot(m,w)<<i for i,m in enumerate(row)) for w in W] for row in factors]
    minor={():-1}
    for j,plane in enumerate(planes,1):
        minor={J:reduce(xor,(plane[i]&minor[J[:h]+J[h+1:]] for h,i in enumerate(J)),0)
               for J in combinations(range(len(W)),j)}
    return {J:sum(((v&g).bit_count()%2)<<j for j,g in enumerate(groups)) for J,v in minor.items()}

def verify(T):
    polar,_=compile_tables(T)
    data=factored_parities(polar)
    assert max((len(f) for groups in data.values() for f in groups),default=0)<=6
    print("raw degree bounds",[(hex(t),max(map(len,g),default=0),len(g)) for t,g in data.items()],flush=True)
    dims={}
    rng=Random(9812)
    W=[linear_combination(q4_tangent(T)[:47],rng.getrandbits(47)) for _ in range(14)]
    for k in sorted({max(map(len,g),default=0) for g in data.values()}-{0}):
        chosen=[t for t,g in data.items() if max(map(len,g),default=0)==k]
        F=leading(data,W,k,chosen)
        piv={}
        for v in F.values():
            insert(piv,v)
        wedge={}
        for J in combinations(range(len(W)),k+1):
            row=sum(F[J[:a]+J[a+1:]]<<(len(chosen)*i) for a,i in enumerate(J))
            insert(wedge,row)
        dims[k]=dict(cosets=list(map(hex,chosen)),rank=len(piv),wedge_rank=len(wedge),
                     wedge_columns=len(W)*len(chosen))
        print(k,dims[k],flush=True)
    short=[17,51,85,119,255]
    for t in short:
        f=set()
        for forms in data[t]:
            term={0}
            for m in forms:
                term=product(term,{0}|{1<<i for i in bits(m)})
            f ^= term
        assert not f
    regular=[t for t in ZS if t not in short]
    relations=[]
    for mon in (1,3,5,9):
        relations.append(sum((sum((rot(t,k)&mon)==mon for k in range(8))%2)<<i
                             for i,t in enumerate(regular)))
    rel_piv={}
    assert all(insert(rel_piv,r) for r in relations)
    assert dims[6]["rank"]==26 and dims[6]["wedge_rank"]==14*26
    index_piv={}
    basis_t=[]
    for i,t in enumerate(regular):
        column=sum(((v>>i)&1)<<j for j,v in enumerate(F.values()))
        if insert(index_piv,column):
            basis_t.append(t)
    assert len(basis_t)==26
    for v in F.values():
        assert all(not dot(v,r) for r in relations)
    # Every ambient entry is quadratic or lower in z. This supplies the
    # upper bound in the four global orbit relations proved in README.
    units=[1<<i for i in range(8)]
    for row in T[:48]:
        upper=[sum(v<<k for k,v in enumerate(coeffs(tt,units)[2])) for tt in row]
        for u in units:
            for z in range(256):
                if z&u:
                    upper[z]^=upper[z^u]
        assert all(not v for z,v in enumerate(upper) if z.bit_count()>2)
    compiled=compile_tables(T)
    for p in (0,1,0x20984040131,0x38493baaae):
        raw=[sum(r.values())%2 for r in signs_at(compiled,p)]
        factored=[sum(all(not dot(m,p) for m in forms) for forms in data[t])%2 for t in ZS]
        assert raw==factored
    return data,dict(degrees=dims,short_zero=list(map(hex,short)),
                     basis_t=list(map(hex,basis_t)),relations=list(map(hex,relations)),regular=list(map(hex,regular)),W=list(map(hex,W)),
                     identically_zero=[hex(t) for t,g in data.items() if not g])

if __name__=="__main__":
    data,summary=verify(read_tables())
    (HERE/"raw_parity_rank.json").write_text(json.dumps(summary,indent=2)+"\n")
