"""Independent NumPy verifier of d>=7. One bucket uses ~0.6 GB temporary disk.
Input comes from verify.py. --first/--stop select disjoint invariant buckets.
Full runs check all 64 buckets. Requires NumPy >= 1.24.
"""
import argparse
import itertools
import math
import tempfile
from pathlib import Path
import numpy as np


def verify(path, first=0, stop=64):
    rows=[tuple(map(int,line.split())) for line in Path(path).read_text().splitlines()]
    rows.append((-1,-1,-1,0,0))  # zero column, so even and odd weights are both covered
    rows.sort(key=lambda x:(x[0]==x[2],x[1],x[0]))
    n=len(rows)
    index={r[0]:i for i,r in enumerate(rows)}
    assert n==7166 and len(index)==n
    fixed=[i for i,r in enumerate(rows) if r[2]==r[0]]
    assert len(fixed)==3
    anchor=[i for i,r in enumerate(rows) if r[0]==r[1] and i not in fixed]
    rot=np.zeros((13,n),np.int32)
    rot[0]=np.arange(n)
    adv=np.array([index[r[2]] for r in rows],np.int32)
    for t in range(1,13):
        rot[t]=adv[rot[t-1]]
    assert np.array_equal(adv[rot[12]],rot[0])
    h=np.array([r[3] for r in rows],np.uint64)[rot]
    tags=np.array([r[4] for r in rows],np.int32)
    assert np.array_equal(tags,tags[adv])
    label=np.array([r[1] for r in rows],np.int32)
    groups=[np.flatnonzero(tags==b).astype(np.int32) for b in range(64)]
    total=0
    with tempfile.TemporaryDirectory() as tmp:
        file=Path(tmp)/'keys.bin'
        for bucket in range(first,stop):
            fixed_here=0
            with file.open('wb') as out:
                a,b,c=fixed
                if tags[a]^tags[b]^tags[c]==bucket:
                    out.write((h[0,a]^h[0,b]^h[0,c]).tobytes())
                    fixed_here=1
                for i in anchor:
                    avail=[g[g>i] for g in groups]
                    for u,left in enumerate(avail):
                        v=bucket^int(tags[i])^u
                        if v<u: continue
                        right=avail[v]
                        if u==v:
                            p,q=np.triu_indices(len(left),1)
                            j,k=left[p],left[q]
                        else:
                            p=np.repeat(left,len(right));q=np.tile(right,len(left))
                            j,k=np.minimum(p,q),np.maximum(p,q)
                        if not len(j):continue
                        same=np.flatnonzero(label[j]==label[i])
                        if len(same):
                            sj,sk=j[same],k[same]
                            reject=np.zeros(len(same),dtype=bool)
                            for t in range(1,13):
                                x,y,z=rot[t,i],rot[t,sj],rot[t,sk]
                                other=np.where(y==i,z,y)
                                lo,hi=np.minimum(x,other),np.maximum(x,other)
                                reject |= ((y==i)|(z==i)) & ((lo<sj)|((lo==sj)&(hi<sk)))
                            keep=np.ones(len(j),dtype=bool)
                            keep[same[reject]]=False
                            j,k=j[keep],k[keep]
                        orig=h[0,i]^h[0,j]^h[0,k]
                        nxt=h[1,i]^h[1,j]^h[1,k]
                        if np.any(orig==nxt):
                            raise ValueError('nontrivial triple orbit has invariant syndrome')
                        canon=np.minimum(orig,nxt)
                        for t in range(2,13):
                            np.minimum(canon,h[t,i]^h[t,j]^h[t,k],out=canon)
                        out.write(canon.tobytes())
            keys=np.memmap(file,mode='r+',dtype=np.uint64)
            keys.sort(kind='quicksort')
            for a in range(1,len(keys),1000000):
                b=min(len(keys),a+1000000)
                if np.any(keys[a:b]==keys[a-1:b-1]):
                    raise ValueError('two different triple orbits share a syndrome orbit')
            represented=13*(len(keys)-fixed_here)+fixed_here
            total+=represented
            print('bucket',bucket,'triple orbits',len(keys),'triples',represented,flush=True)
            del keys
    if first==0 and stop==64:
        assert total==math.comb(n,3)
        print('verified d >= 7; all augmented triples',total)
    return total


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('input')
    parser.add_argument('--first',type=int,default=0)
    parser.add_argument('--stop',type=int,default=64)
    args=parser.parse_args()
    assert 0<=args.first<args.stop<=64
    verify(args.input,args.first,args.stop)

