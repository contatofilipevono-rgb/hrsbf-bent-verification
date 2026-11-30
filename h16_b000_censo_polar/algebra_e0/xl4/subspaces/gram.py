"""Exact leading integer-energy digit of W8..W16 using local orbit character sums."""
from families import *
from pencils import ZS,rot
from raw_parity import canonical
from itertools import combinations
from collections import Counter
from functools import reduce
from math import gcd

def compressed_phase(z,O,B):
    r=next(k for k in range(1,9) if rot(z,k)==z)
    def rot16(x,k):
        return ((x<<k)|(x>>(16-k)))&65535
    points=[u|((u^z)<<8) for u in range(256)]
    pts=[x for x in points if x==min(rot16(x,k) for k in range(0,16,r))]
    mult=16//r
    assert len(pts)*mult==256
    def pack(v):return int.from_bytes(np.packbits(v,bitorder='little').tobytes(),'little')
    raw=[pack(v) for v in B[:,pts]]
    dirs=canonical(raw)
    forms=[sum(((w>>(v.bit_length()-1))&1)<<j for j,w in enumerate(raw)) for v in dirs]
    o=pack(O[pts])
    freqs=Counter()
    for u in range(len(pts)):
        freqs[sum((w>>u&1)<<j for j,w in enumerate(dirs))]+=1-2*(o>>u&1)
    if not any(freqs.values()):return None
    best=None
    terms=[]
    for k in range(len(dirs)+1):
        if best is not None and k>best:break
        for I in combinations(range(len(dirs)),k):
            support=reduce(int.__and__,(dirs[i] for i in I),(1<<len(pts))-1)
            w=support.bit_count()-2*(o&support).bit_count()
            if not w:continue
            v=(abs(w)&-abs(w)).bit_length()-1+k
            if best is None or v<best:best=v;terms=[]
            if v==best:terms.append(I)
    return dict(div=mult<<best,forms=forms,poly=terms,degree=max(map(len,terms)))

def expansion(local,counts):
    D=np.array([0 if a is None else a['div'] for a in local],dtype=np.int64)
    n=counts*D
    gram=n.T@n
    # g_i^2 = g_i + 2*binom(g_i,2). Counts[0] is the coset through zero.
    linear=np.diag(gram)+512*n[0];second=2*np.diag(gram)
    raw=[(('g',i),int(v)) for i,v in enumerate(linear) if v]
    raw += [(('b',i),int(v)) for i,v in enumerate(second) if v]
    raw += [(('p',i,j),2*int(gram[i,j])) for i,j in combinations(range(len(local)),2) if gram[i,j]]
    if not raw:return None
    val=min((abs(v)&-abs(v)).bit_length()-1 for _,v in raw)
    top=[m for m,v in raw if (v>>val)&1]
    return val,top

def gram_audit(O,B,label):
    local=[compressed_phase(z,O,B) for z in ZS]
    orbs=[{rot(z,k) for k in range(8)} for z in ZS]
    order=power_order()
    # Quotient by Delta ordered by nested W8..W16.
    q=np.array([int(x>>8)^int(x&255) for x in order[::256]])
    assert len(set(q))==256
    out={};inj={}
    for k in range(8,17):
        cl={int(z):i>>(k-8) for i,z in enumerate(q)}
        counts=np.zeros((1<<(16-k),35),dtype=np.int64)
        for i,orb in enumerate(orbs):
            for z in orb:counts[cl[z],i]+=1
        res=expansion(local,counts)
        if res is None:out[k]=dict(zero=True);continue
        val,top=res
        entry=dict(shift=val,terms=top)
        if all(m[0]=='g' for m in top):
            deg=max(local[i]['degree'] for _,i in top)
            entry['degree_upper']=deg
            if deg<=4:
                forms=[];poly=[]
                for _,i in top:
                    le=local[i];off=len(forms);forms+=le['forms'];poly += [[off+j for j in I] for I in le['poly']]
                inj[k]=dict(forms=list(map(hex,forms)),poly=poly)
        out[k]=entry
    # Check extracted digits against all physical subgroup coset sums on independent controls.
    rng=Random(792)
    for _ in range(12):
        x=rng.getrandbits(len(B));tt=O^np.bitwise_xor.reduce(B[list(bits(x))],axis=0)
        E=chain(1-2*tt.astype(np.int64),order)
        for k,v in inj.items():
            vals=[dot(x,int(m,16)) for m in v['forms']]
            assert sum(all(vals[j] for j in I) for I in v['poly'])%2==((int(E[k])>>out[k]['shift'])&1)
    print('GRAM_JSON '+json.dumps(dict(label=label,levels=out,local=[None if a is None else [a['div'],a['degree']] for a in local]),separators=(',',':')),flush=True)
    return inj

if __name__=='__main__':
    for label,o,b in e0charts():gram_audit(o,b,label)
