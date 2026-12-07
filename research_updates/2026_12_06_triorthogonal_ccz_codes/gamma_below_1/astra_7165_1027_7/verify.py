"""Reconstruct the 7165-qubit code from puncture.json and verify its certificate.
Python >=3.10 and NumPy. The fast distance backend additionally uses PowerShell 7.
"""
import argparse
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys

import numpy as np
from audit import field, frob_orbit, pack, parent, rank, support, systematic, z8


def build(case, dest):
    cfg=json.loads((case/'puncture.json').read_text(encoding='utf-8-sig'))
    p,exp,logs=field(13,cfg['modulus'])
    reps=cfg['representatives']
    assert len(reps)==79 and p==8219
    for a in reps:
        o=frob_orbit(a,exp,logs)
        assert len(o)==13 and min(o)==a
    gamma=sorted(set.union(*(frob_orbit(a,exp,logs) for a in reps)))
    excluded=set(gamma)
    kept=[x for x in range(8192) if x not in excluded]
    n,k=len(kept),len(gamma)
    assert (n,k)==(7165,1027)
    original=parent(13,exp,logs)
    assert rank(original)==len(original)==1093
    rows=systematic(original,gamma)
    assert rank(rows)==1093
    w=json.loads((case/'witness7.json').read_text())
    A=w['parent_plane']
    assert len(A)==len(set(A))==32 and rank(x^A[0] for x in A)==5
    physical=sorted(set(A)-excluded)
    assert physical==w['physical'] and len(physical)==7
    s=[(r&pack(physical)).bit_count()%2 for r in rows]
    assert [i for i in range(k) if s[i]]==[i for i,x in enumerate(gamma) if x in A]
    assert sum(s[:k])==25 and not any(s[k:])
    dest.mkdir(parents=True,exist_ok=True)
    bits=np.vstack([np.unpackbits(np.frombuffer(r.to_bytes(1024,'little'),dtype=np.uint8),bitorder='little')[kept] for r in rows])
    compressed=np.packbits(bits,axis=1,bitorder='little')
    payload=dict(GL_packed=compressed[:k],GS_packed=compressed[k:],n=n,k=k,
                 keep=np.array(kept,dtype=np.uint16),gamma=np.array(gamma,dtype=np.uint16),
                 sigma=np.full(n,7,np.uint8))
    np.savez_compressed(dest/'matrix.npz',**payload)
    if (case/'matrix.npz').is_file():
        with np.load(case/'matrix.npz') as old:
            assert set(old.files)==set(payload)
            assert all(np.array_equal(old[t],payload[t]) for t in payload)
    # Linear trace over the group, applied to complete binary check rows.
    sq=[0]+[exp[2*logs[x]%8191] for x in range(1,8192)]
    stab=rows[k:]
    fixed=[]
    for r in stab:
        x=r; trace=0
        for _ in range(13):
            trace^=x
            x=pack(sq[j] for j in support(x))
        if rank(fixed+[trace])>len(fixed):fixed.append(trace)
    assert len(fixed)==6 and rank(stab+fixed)==66
    rng=random.Random(7351)
    while True:
        coeff=[rng.getrandbits(64) for _ in stab]
        checks=[]
        for i in range(64):
            r=0
            for c,t in zip(coeff,stab):
                if (c>>i)&1:r^=t
            checks.append(r)
        if rank(fixed+checks)==66:break
    orbs=sorted({min(frob_orbit(x,exp,logs)) for x in kept})
    with (dest/'six_input.txt').open('w') as full,(dest/'columns13.txt').open('w') as small:
        for j,a in enumerate(orbs):
            for x in sorted(frob_orbit(a,exp,logs)):
                h=sum(((r>>x)&1)<<i for i,r in enumerate(checks))
                t=sum(((r>>x)&1)<<i for i,r in enumerate(fixed))
                print(x,a,sq[x],h,t,file=full)
                print(x,a,j%2,h,file=small)
    print('parent rank, restriction rank, physical rank, stabilizers = 1093, 1027, 1093, 66')
    print('logical witness',physical,'logical syndrome weight',sum(s),flush=True)
    return rows


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--backend',choices=['fast','numpy','prepare'],default='fast')
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--out',type=Path,default=Path('verification_output'))
    args=parser.parse_args()
    if not __debug__:raise RuntimeError('Assertions must be enabled')
    if not 1<=args.workers<=16:raise ValueError('workers must be between 1 and 16')
    case=Path(__file__).resolve().parent
    dest=args.out.resolve()
    rows=build(case,dest)
    z8(rows,1027)
    print('all single, pair and triple Z8 identities verified',flush=True)
    if args.backend=='prepare':
        print('Matrices prepared; no distance-lower-bound test requested.')
        return
    if args.backend=='numpy':
        from numpy_distance import verify
        verify(dest/'six_input.txt')
    else:
        env=dict(os.environ,TRIO_DIR=str(case),TRIO_RUN=str(dest),TRIO_WORKERS=str(args.workers))
        commands="""$ErrorActionPreference='Stop'
Add-Type -Path (Join-Path $env:TRIO_DIR Five.cs) -CompilerOptions /optimize
Add-Type -Path (Join-Path $env:TRIO_DIR NewSix.cs) -CompilerOptions /optimize
[Five]::Verify((Join-Path $env:TRIO_RUN columns13.txt))
[NewSix]::Verify((Join-Path $env:TRIO_RUN six_input.txt),0,256,[int]$env:TRIO_WORKERS)
"""
        subprocess.run(['pwsh','-NoLogo','-Command',commands],check=True,env=env)
    assert 1027*7>7165
    print('[[7165,1027,7]]; gamma =',math.log(7165/1027)/math.log(7))


if __name__=='__main__': main()

