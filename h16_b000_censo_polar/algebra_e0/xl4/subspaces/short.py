"""Symbolic small-image coset projectors using integer group-ring convolution."""
from collections import Counter
import json
from math import gcd,prod
from functools import reduce
from itertools import combinations
from families import *
from energy import pure_generators

def image(o,b):
    piv={}; dirs=[]; forms=[]; lifts=[]
    for j,col in enumerate(b):
        word=int.from_bytes(np.packbits(col^col[0],bitorder='little').tobytes(),'little')
        rem=word;y=0
        for i,(v,t) in sorted(piv.items(),reverse=True):
            if rem>>i&1: rem^=v;y^=t
        if rem:
            t=1<<len(dirs);dirs.append(word);piv[rem.bit_length()-1]=(rem,y^t);y=t
        lifts.append(y)
    forms=[sum(((v>>i)&1)<<j for j,v in enumerate(lifts)) for i in range(len(dirs))]
    off=int.from_bytes(np.packbits(o^o[0],bitorder='little').tobytes(),'little')
    return off,dirs,forms

def projector(o,dirs):
    # Determine a rigorous weight divisor by Ward's integer expansion.
    n=len(dirs);g=gcd(256,o.bit_count())
    for k in range(1,n+1):
        if (1<<(k-1))%g==0:break
        for vs in combinations(dirs,k):
            v=reduce(int.__and__,vs)
            g=gcd(g,(v.bit_count()-2*(o&v).bit_count())<<(k-1))
    counts=Counter()
    for u in range(256):
        counts[sum((v>>u&1)<<i for i,v in enumerate(dirs))]+=1-2*(o>>u&1)
    idx=np.arange(1<<n);c=np.zeros(1<<n,dtype=object);c[0]=1
    def times(a):
        out=np.zeros_like(a)
        for m,w in counts.items():
            if w:out+=w*a[idx^m]
        return out
    svals=sorted({abs(256-2*w) for w in range(0,257,g)}-{0})
    den=1
    for s in svals:
        c=c*s*s-times(times(c));den*=s*s
    for i in range(n):
        b=c.reshape(-1,2,1<<i);b[:,0]+=b[:,1]
    poly=0
    for m,v in enumerate(c):
        q,r=divmod(v*(-2)**m.bit_count(),den);assert not r;poly|=(q&1)<<m
    return poly

def extract(label,o,b):
    output={}
    for z in [255,85,17,51,119,1]:
        u=np.arange(256);idx=u|((u^z)<<8)
        off,dirs,forms=image(o[idx],b[:,idx])
        if len(dirs)>15:
            output[str(z)]={'dimension':len(dirs),'extracted':False};continue
        indicator=projector(off,dirs)
        # Only degrees 0..2 are needed here. Direct linear map h -> h * balanced.
        from energy import variable_masks,times_x
        masks=variable_masks(len(dirs));piv={};gens=[];images={0:indicator}
        for k in range(3):
            for I in combinations(range(len(dirs)),k):
                m=sum(1<<i for i in I)
                if I:images[m]=times_x(images[m^(1<<I[-1])],I[-1],masks[I[-1]])
                val=images[m];rel=1<<m
                while val:
                    j=val.bit_length()-1
                    if j not in piv:piv[j]=(val,rel);break
                    v,h=piv[j];val^=v;rel^=h
                if not val:gens.append([list(bits(m)) for m in bits(rel)])
        for y in (0,(1<<len(dirs))-1,Random(31).getrandbits(len(dirs))):
            assert (sum((m&y)==m for m in bits(indicator))&1)==((off^linear_combination(dirs,y)).bit_count()==128)
        output[str(z)]=dict(dimension=len(dirs),extracted=True,forms=list(map(hex,forms)),relations=gens)
    return output

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('sector',choices=['e0','k1']);args=ap.parse_args()
    if args.sector=='e0': charts=e0charts()
    else:
        o,b,sr,tbl,active=k1chart(); charts=[('e11',o,b)]
    for label,o,b in charts:
        a=audit(label,o,b);g=extract(label,o,b)
        a['short']=g
        if args.sector=='k1':a['active111']=active
        print('ENERGY_JSON '+json.dumps(a,separators=(',',':')),flush=True)
