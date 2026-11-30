"""First structurally normalized 2-adic energy digit for every H containing Delta."""
from intervals import subgroups8
from families import *
from pencils import ZS,rot,insert
from collections import Counter
def histograms():
    ix=np.empty(256,dtype=np.uint16);ix[0]=0
    for i,z in enumerate(ZS,1):
        for k in range(8):ix[rot(z,k)]=i
    hist=Counter()
    for k,pts in subgroups8():
        size=len(pts)
        counts=np.zeros((size,36),dtype=np.uint8)
        np.add.at(counts,(np.arange(size)[:,None],ix[pts]),1)
        hist.update(row.tobytes() for row in counts)
    keys=list(hist)
    return ix,np.frombuffer(b''.join(keys),dtype=np.uint8).reshape(-1,36),np.array([hist[k] for k in keys],dtype=np.int64)
def audit_all(ix,hists,n,source):
    local=source['local'];ds=[256]+[0 if v is None else v[0] for v in local]
    mons=[(i,) for i in range(1,36)]+[(i,i) for i in range(1,36)]+[(i,j) for i in range(1,36) for j in range(i+1,36)]
    slot={m:k for k,m in enumerate(mons)}
    B=np.zeros((36,len(mons)),dtype=np.int64)
    for u0,u in enumerate([0]+ZS):
        for z in range(256):
            i,j=sorted((int(ix[z]),int(ix[z^u])))
            if j==0:continue
            w=ds[i]*ds[j]
            if i==0:B[u0,slot[(j,)]]+=w
            elif i==j:
                B[u0,slot[(i,)]]+=w
                B[u0,slot[(i,i)]]+=2*w
            else:B[u0,slot[(i,j)]]+=w
    stats=Counter();singles=Counter();ranks={}
    for a in range(0,len(n),256):
        c=hists[a:a+256].astype(np.int64)@B
        v=np.bitwise_or.reduce(c,axis=1);v=v&-v
        t=(c&v[:,None])!=0
        mixed=np.any(t[:,70:],axis=1)
        second=np.any(t[:,35:70],axis=1)
        codes=t[:,:35].astype(np.uint64)@(np.uint64(1)<<np.arange(35,dtype=np.uint64))
        for code,m,b2,g,w in zip(codes,mixed,second,v,n[a:a+256]):
            tag='zero' if g==0 else ('second_digits' if b2 else ('products' if m else 'single_bits_only'))
            stats[tag]+=int(w)
            if tag=='single_bits_only':
                singles[int(code)]+=int(w);insert(ranks,int(code))
    assert sum(stats.values())==417199
    return dict(total=sum(stats.values()),integer_patterns=len(n),counts=dict(stats),
        formal_singleton_rank=len(ranks),singleton_basis=list(map(hex,ranks.values())),unique_singletons=len(singles))
if __name__=='__main__':
    ix,h,n=histograms()
    out={}
    for source in json.loads((HERE/'gram_e0.json').read_text())+[json.loads((HERE/'k1_gram.json').read_text())]:
        out[source['label']]=audit_all(ix,h,n,source)
    for source in json.loads((HERE/'gram_e0.json').read_text()):
        source['local']=[None if v is None else ([2*v[0],None] if z not in (17,51,85,119,255) else v) for z,v in zip(ZS,source['local'])]
        out[source['label']+'_after_Dickson']=audit_all(ix,h,n,source)
    k1=json.loads((HERE/'k1_gram.json').read_text());k1['local']=[None if v is None else [2*v[0],4] for v in k1['local']]
    out['e11_after_leading_zero']=audit_all(ix,h,n,k1)
    (HERE/'all_overgroups.json').write_text(json.dumps(out,indent=2)+'\n')
    print({k:(v['counts'],v['formal_singleton_rank']) for k,v in out.items()})
