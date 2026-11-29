"""Construct a common lift for coset balance from affine derivative equations."""
import json
from pencils import (HERE, ZS, bits, dot, linear_combination, make_rows,
                     pencil, radical_basis, read_tables)
from parity import compile_tables, signs_at, normalized_first_round

def canon(m,b,piv):
    for i,(v,c) in sorted(piv.items(),reverse=True):
        if m>>i&1:
            m ^= v
            b ^= c
    return m,b

def constraints(data,p):
    out=[]
    for z,(unit,L,B,TT) in data.items():
        basis=radical_basis(make_rows(B,p),7)
        tt=linear_combination(TT,p)
        row=[]
        for r in basis:
            w=linear_combination(unit,r)
            m=linear_combination(L,r)>>48
            rhs=1^((tt^ (tt>>w))&1)
            row.append((m,rhs,w))
        out.append((len(basis),z,row))
    return sorted(out)

def common_lift(data,p):
    piv={}
    selected={}
    for n,z,row in constraints(data,p):
        options=[(*canon(m,rhs,piv),w) for m,rhs,w in row]
        if any(m==0 and rhs==0 for m,rhs,_ in options):
            w=next(w for m,rhs,w in options if m==0 and rhs==0)
        else:
            fresh=[opt for opt in options if opt[0]]
            if not fresh:
                return None
            m,rhs,w=min(fresh,key=lambda v:(v[0].bit_count(),v))
            piv[m.bit_length()-1]=m,rhs
        selected[z]=w
    a=0
    for i,(m,rhs) in sorted(piv.items()):
        a |= (rhs^dot(m,a))<<i
    return a,selected

def pf_degree(T,p):
    # Complementary 6-Pfaffians in ambient 8 coordinates as a 28-bit value.
    from itertools import combinations
    from pencils import coeffs
    units=[1<<i for i in range(8)]
    pairs=list(combinations(range(8),2))
    values=[]
    for z in range(256):
        tt=linear_combination([row[z] for row in T[:48]],p)
        _,_,upper=coeffs(tt,units)
        rows=[0]*8
        for b,(i,j) in zip(upper,pairs):
            rows[i]|=b<<j
            rows[j]|=b<<i
        rad=radical_basis(rows,8)
        assert len(rad)>=2
        v=0
        if len(rad)==2:
            a,b=rad
            v=sum((((a>>i&b>>j)^(a>>j&b>>i))&1)<<k for k,(i,j) in enumerate(pairs))
        values.append(v)
    for u in units:
        for z in range(256):
            if z&u:
                values[z]^=values[z^u]
    return max((z.bit_count() for z,v in enumerate(values) if v),default=0)

def verify(T,p,a):
    x=p|(a<<48)
    weights=[linear_combination([r[z] for r in T],x).bit_count() for z in range(256)]
    assert weights==[0]+[128]*255
    degree=pf_degree(T,p)
    assert degree<=4
    return degree

if __name__=="__main__":
    T=read_tables()
    data={z:(*pencil(T,z),[r[z] for r in T[:48]]) for z in ZS}
    p=0x20984040131
    a,chosen=common_lift(data,p)
    cert=json.loads((HERE/"balance_witness.json").read_text())
    assert p==int(cert["p"],16) and a==int(cert["a"],16)
    assert {hex(z):hex(w) for z,w in chosen.items()}==cert["radical_directions"]
    assert verify(T,p,a)==0
    for m,rhs in json.loads((HERE/"chart.json").read_text())["equations"]:
        assert dot(p|(a<<48),int(m,16))==rhs
    ranks=[7-n for n,_,_ in constraints(data,p)]
    assert ranks.count(4)==29 and ranks.count(2)==6
    tt=[linear_combination([r[z] for r in T],p|(a<<48)) for z in range(256)]
    ac=sum(1-2*((g>>u ^ g>>(u^3))&1) for g in tt for u in range(256))
    assert ac==256
    print("All 255 balanced, maximal local rank 4, AC(3,3) =", ac)
