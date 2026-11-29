"""Certify individual two-adic digit degrees and exact zero-predicate lower bounds."""
from itertools import combinations
from collections import Counter
from random import Random
import json
import numpy as np
from probe import HERE,CHART,state_tables
from pencils import ZS,rot,bits,linear_combination,read_tables,dot
from raw_parity import canonical

def prove_zero_low(T,t,b):
    if not b:return
    period=next(j for j in range(1,9) if rot(t,j)==t)
    seen=set(); terms=[]
    for z in range(256):
        if z in seen:continue
        orb={rot(z,k) for k in range(0,8,period)}; seen|=orb
        if len(orb)>=1<<b:continue
        forms=[sum(((int(v)>>i)&1)<<j for j,v in enumerate(T[:,ZS.index(t),z])) for i in range(9)]
        forms=[sum(dot(m,w)<<j for j,w in enumerate(CHART)) for m in forms]
        H=canonical(forms[1:])
        terms.append((len(orb),forms[0],H))
    R=max(len(H) for _,_,H in terms)
    chars=Counter()
    for mult,phase,H in terms:
        for c in range(1<<len(H)):
            chars[phase^linear_combination(H,c)]+=mult<<(R-len(H))
    basis=canonical(chars)
    coords=[(sum((m>>(v.bit_length()-1)&1)<<j for j,v in enumerate(basis)),w) for m,w in chars.items()]
    for (m,w),(u,_) in zip(chars.items(),coords):
        assert linear_combination(basis,u)==m
    for k in range(b+R):
        for I in combinations(range(len(basis)),k):
            v=sum(1<<i for i in I)
            assert (sum(w for m,w in coords if m&v==v)<<k)%(1<<(b+R))==0,(t,b,k,v)

def main():
    T=read_tables(); planes=state_tables(T)
    rng=Random(9); high=np.zeros(35,dtype=int); zero=0; witnesses=[]
    expected=np.array([511^((1<<({17:1,51:1,119:1,85:2,255:3}.get(t,0)))-1) for t in ZS])
    for t,b in ((17,1),(51,1),(119,1),(85,2),(255,3)): prove_zero_low(planes,t,b)
    for n in range(150):
        xs=[linear_combination(CHART,rng.getrandbits(102)) for _ in range(6)]
        states=[np.bitwise_xor.reduce(planes[list(bits(x))],axis=0) for x in xs]
        pts=states[:1]
        for v in states[1:]:pts += [p^v for p in pts]
        parity=np.zeros(35,dtype=int);eq=0
        for v in pts:
            S=(v==0).sum(axis=1)-(v==1).sum(axis=1)
            parity^=S&511
            eq^=sum(int(s==0)<<i for i,s in enumerate(S))
        if np.any(parity&~high) or eq&~zero:
            witnesses.append(dict(x104=list(map(hex,xs)),fifth_digits=list(map(int,parity)),fifth_zero=hex(eq)))
        high|=parity;zero|=eq
        if np.all(high==expected) and zero==(1<<35)-1:break
    assert np.array_equal(high,expected) and zero==(1<<35)-1
    # Verify the compiled diagonal sums against the physical truth tables.
    for x in [0,0x20984040131|(0x62abb500408800<<48),xs[0]]:
        V=np.bitwise_xor.reduce(planes[list(bits(x))],axis=0) if x else np.zeros_like(planes[0])
        S=(V==0).sum(axis=1)-(V==1).sum(axis=1)
        tables=[linear_combination([r[z] for r in T],x) for z in range(256)]
        for t,v in zip(ZS,S):
            ac=sum(1-2*((g>>u ^ g>>(u^t))&1) for g in tables for u in range(256))
            assert ac==256*int(v)
    ans=dict(shifts=list(map(hex,ZS)),nonconstant_digits=list(map(int,high)),all_zero_predicates_degree_gt4=True,
             nonconstant_count=sum(int(v).bit_count() for v in high),witnesses=witnesses)
    (HERE/'ac_digits.json').write_text(json.dumps(ans,separators=(',',':'))+'\n')
    print('digits of degree >=5:',ans['nonconstant_count'],'witness cubes:',len(witnesses))
if __name__=='__main__': main()
