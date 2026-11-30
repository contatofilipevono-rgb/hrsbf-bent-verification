"""2-saturate all diagonal integer energy rows at a fixed polar before linearizing the lift."""
from families import *
from functools import reduce
from math import gcd
from operator import xor
from collections import Counter
from parity import compile_tables,signs_at
from pencils import insert
from export import REGULAR
def primitive(row):
    g=gcd(*row.values())
    return {m:v//g for m,v in row.items() if v} if g else {}
def saturation(rows):
    piv=[]
    for row in rows:
        v=primitive(row)
        for m,b in piv:
            if not v:break
            k=v.get(m,0)
            if k:
                scale=b[m]
                v=primitive({j:scale*v.get(j,0)-k*b.get(j,0) for j in (v.keys()|b.keys())})
        if v:
            m=min(j for j,w in v.items() if w&1)
            piv.append((m,v))
    return [b for _,b in piv]
def affine(rows):
    out=[]
    for row in rows:
        v=primitive(row)
        N=sum(v.values())
        if N&1:out.append(1)
        else:out.append(2*reduce(xor,(m for m,w in v.items() if w&1),0)+(N//2&1))
    return out
def stats(rows):
    p={};q={}
    for r in rows:
        insert(p,r>>1);insert(q,r)
    return len(p),len(p)==len(q)
def audit():
    T=read_tables();data=compile_tables(T)
    short=json.loads((HERE.parent/'energy_pure.json').read_text())['equations']
    def evalp(rec,x):
        y=[dot(x,int(m,16)) for m in rec['forms102']]
        return sum(all(y[i] for i in I) for I in rec['poly'])&1
    # solve chart compression by the free bit in each echelon nullspace vector
    pivots={v.bit_length()-1 for v in canonical_eq()}
    free=[i for i in range(104) if i not in pivots]
    counts=Counter()
    paths=sorted(HERE.parents[2].glob('sobreviventes*.txt'))
    polars=[int(s,16) for f in paths for s in f.read_text().split()]
    for p in polars:
        if any(dot(p,v) for v in canonical_eq()):counts['outside102']+=1;continue
        x=sum((p>>i&1)<<j for j,i in enumerate(free));assert linear_combination(CHART,x)==p
        prof=''.join(str(dot(x,int(m,16))) for m in short['ff_pure_000']['forms102'])
        counts['profile_'+prof]+=1
        if prof=='00':continue
        C=signs_at(data,p)
        r,ok=stats(affine(C));r2,ok2=stats(affine(saturation(C)))
        assert r2>=r or not ok2
        D=[]
        for z in REGULAR:
            g=linear_combination([t[z] for t in T[:48]],p);f=g.bit_count()>>4&1
            A=sum((f^(g^row[z]).bit_count()>>4&1)<<j for j,row in enumerate(T[48:]))
            D.append(2*A+f)
        extra=[evalp(short['55_pure_000'],x)]
        r3,ok3=stats(affine(saturation(C))+D+extra)
        counts['normalized_fails_'+prof]+=not ok
        counts['saturated_fails_'+prof]+=not ok2
        counts['joint_fails_'+prof]+=not ok3
    assert len(polars)==1049
    print(counts)
    (HERE/'parity_branches.json').write_text(json.dumps(dict(counts),indent=2)+'\n')
def canonical_eq():return (0xe130000700e0,0x20400000)
if __name__=='__main__':audit()
