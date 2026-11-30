"""Exact audit of both complete intervals [0,Delta] and [Delta,V] on the archived witness."""
from families import *
from itertools import combinations
def subgroups8():
    for k in range(9):
        for piv in combinations(range(8),k):
            # Unique reduced rows with leading bit at the highest index.
            opts=[(j,i) for j,h in enumerate(piv) for i in range(h) if i not in piv]
            rows=np.tile(np.array([1<<v for v in piv],dtype=np.uint16),(1<<len(opts),1))
            a=np.arange(len(rows),dtype=np.uint16)
            for b,(j,i) in enumerate(opts):rows[:,j]|=((a>>b)&1)<<i
            pts=np.zeros((len(rows),1),dtype=np.uint16)
            for j in range(k):pts=np.concatenate((pts,pts^rows[:,j,None]),axis=1)
            yield k,pts
def report():
    T=read_tables();p=0x20984040131;a=0x62abb500408800
    tt=[linear_combination([r[z] for r in T],p|(a<<48)) for z in range(256)]
    u=np.arange(65536); z=(u>>8)^(u&255)
    allbits=np.unpackbits(np.frombuffer(b''.join(v.to_bytes(32,'little') for v in tt),dtype=np.uint8),bitorder='little')
    s=1-2*allbits[z*256+(u&255)].astype(np.int64)
    ac=walsh(walsh(s)**2)//65536
    for g in ([],[1],[0x303],[1,0x303],[1,0x303,0x40],[1,1,0x303]):
        pts={0}
        for v in g:pts|={x^v for x in pts}
        assert subgroup_energy(s,g)==sum(int(ac[x]) for x in pts)-65536
    lo=ac[np.arange(256)*257]
    cos=np.array([sum(ac[(np.arange(256)^z)*256+np.arange(256)]) for z in range(256)])
    assert lo[3]==256 and cos.tolist()==[65536]+[0]*255
    count=np.zeros((9,3),dtype=np.int64)
    for k,v in subgroups8():
        count[k]+=[len(v),np.count_nonzero(lo[v].sum(axis=1)!=65536),np.count_nonzero(cos[v].sum(axis=1)!=65536)]
    assert count[:,0].tolist()==[1,255,10795,97155,200787,97155,10795,255,1]
    ext=all_energies(s,power_order())
    spectrum=walsh(s); hyper=(spectrum[0]**2+spectrum[1:]**2)//2-65536
    assert int(spectrum[0])==256 and not np.any(hyper[np.arange(1,256)*257-1])
    out=dict(hyperplanes=65535,hyperplanes_reject=int(np.count_nonzero(hyper)),columns=['subgroups','nonzero_E_inside_Delta','nonzero_E_above_Delta'],by_dimension=count.tolist(),
             witness_extension_nonzero=[int(np.count_nonzero(v)) for v in ext])
    print(out)
    (HERE/'intervals.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':report()
