"""Eliminate the lift algebraically from short-coset balance via character convolution."""
from collections import Counter
from itertools import combinations
from math import prod
import json
import numpy as np
from export import HERE,CHART,inverse_forms,parent_columns
from pencils import read_tables,bits,dot,insert,linear_combination

def local_chart(T,z):
    all1=(1<<256)-1
    directions=[linear_combination([r[z] for r in T],w) for w in CHART]
    directions=[v^(all1 if v&1 else 0) for v in directions]
    basis={}
    vectors=[]
    def reduce(v):
        word=0
        for i,(r,tag) in sorted(basis.items(),reverse=True):
            if v>>i&1:
                v^=r
                word^=tag
        return v,word
    for j in list(range(46,102))+list(range(46)):
        v,tag=reduce(directions[j])
        if v:
            code=1<<len(vectors)
            vectors.append(directions[j])
            basis[v.bit_length()-1]=v,tag^code
        if j==101:
            na=len(vectors)
    coeff=[reduce(v)[1] for v in directions]
    forms=[sum(((c>>k)&1)<<j for j,c in enumerate(coeff)) for k in range(len(vectors))]
    return vectors,forms,na

def balanced_anf(vectors):
    # G is a sum of characters. Indexes below label Fourier coefficients.
    d=len(vectors); n=1<<d
    frequencies=Counter(sum((v>>u&1)<<i for i,v in enumerate(vectors)) for u in range(256))
    idx=np.arange(n)
    def times_G(c):
        out=np.zeros(n,dtype=object)
        for m,w in frequencies.items():
            out+=w*c[idx^m]
        return out
    c=np.zeros(n,dtype=object);c[0]=1
    sq=[s*s for s in (32,64,128,256)]
    for s in sq:
        c=s*c-times_G(times_G(c))
    for i in range(d):
        blocks=c.reshape(-1,2,1<<i)
        blocks[:,0,:]+=blocks[:,1,:]
    den=prod(sq); anf=0
    for m,v in enumerate(c):
        coef,rem=divmod(((-2)**m.bit_count())*v,den)
        assert rem==0
        anf|=(coef&1)<<m
    return anf

def variable_masks(n):
    return [int.from_bytes(np.packbits(((np.arange(1<<n)>>i)&1).astype('uint8'),bitorder='little').tobytes(),'little') for i in range(n)]

def times_x(poly,i,mask):
    return (poly&mask)^((poly&~mask)<<(1<<i))

def quotient_remainder(poly,piv):
    while poly:
        k=poly.bit_length()-1
        if k not in piv: break
        poly^=piv[k]
    return poly

def pure_generators(indicator,d,na):
    # Kernel of multiplication by the balanced projector, restricted to pure
    # polar polynomials up to each degree. Quotient by lower-degree multiples.
    cols=list(range(na,d))
    varmask=variable_masks(d)
    images={0:indicator}
    piv={};ideal={};generators=[];counts=[]
    for k in range(5):
        if k:
            # Close previous relations under one multiplication, retaining all rows.
            old=list(ideal.values())
            for h in old:
                for i in cols: insert(ideal,times_x(h,i,varmask[i]))
        rejected=0;nullity=0
        for I in combinations(cols,k):
            m=sum(1<<i for i in I)
            if I:
                i=I[-1];images[m]=times_x(images[m^(1<<i)],i,varmask[i])
            v=images[m];h=1<<m
            while v:
                j=v.bit_length()-1
                if j not in piv:
                    piv[j]=(v,h);break
                g,f=piv[j];v^=g;h^=f
            if not v:
                nullity+=1
                h=quotient_remainder(h,ideal)
                if h:
                    assert insert(ideal,h)
                    generators.append((k,h));rejected+=1
        counts.append(dict(degree=k,new_kernel=nullity,primitive=rejected))
    return generators,counts

def main():
    from export import parsed
    T=read_tables()
    # Left inverse of the 102 independent physical directions inside parent111.
    physical=parent_columns()
    inv=inverse_forms([linear_combination(physical,x) for x in CHART])
    out={};profiles={}
    for z in (255,85,17,51,119,1):
        vs,forms,na=local_chart(T,z)
        beta=balanced_anf(vs)
        generators,counts=pure_generators(beta,len(vs),na)
        profiles[hex(z)]=dict(local_dim=len(vs),lift_dim=na,counts=counts)
        print(hex(z),profiles[hex(z)],flush=True)
        # h is an ANF bitset. Its monomials index the monomial basis, not points.
        used=[i for i in range(na,len(forms))]
        for j,(k,h) in enumerate(generators):
            key=f'{z:02x}_pure_{j:03d}'
            support=list(bits(h))
            actual=sorted({i for m in support for i in bits(m)})
            assert all(i in used and forms[i]>>46==0 for i in actual)
            out[key]=dict(forms102=[hex(forms[i]) for i in actual],
                          forms111=[hex(linear_combination(inv,forms[i])) for i in actual],
                          poly=[[actual.index(i) for i in bits(m)] for m in support],degree=k)
        # Compare the symbolic indicator to truth-table weight on deterministic controls.
        from random import Random
        rng=Random(25+z)
        for j in range(32):
            y=rng.getrandbits(len(vs))
            assert (sum((i&y)==i for i in bits(beta))&1)==(linear_combination(vs,y).bit_count()==128)
    (HERE/'energy_pure.json').write_text(json.dumps(dict(profiles=profiles,equations=out),separators=(',',':'))+'\n')

if __name__=='__main__': main()
