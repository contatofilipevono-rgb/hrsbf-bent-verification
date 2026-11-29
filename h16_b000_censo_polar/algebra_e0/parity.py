"""Parity elimination for diagonal autocorrelations. Optional arguments are saved survivor lists."""
import argparse
from collections import Counter
from functools import reduce
from math import gcd
from operator import xor
from pathlib import Path
import json
import numpy as np
from pencils import HERE, ZS, bits, dot, insert, read_tables, radical_basis

def compile_tables(T):
    # For each (t,z), pack the constant bit and all eight derivatives of D_t g_z.
    polar = np.zeros((48,len(ZS),256),dtype=np.uint16)
    lift = [[0]*256 for _ in ZS]
    for h,t in enumerate(ZS):
        for z in range(256):
            for k,row in enumerate(T):
                g = row[z]
                s = (g ^ (g>>t)) & 1
                if k<48:
                    v = sum((s ^ ((g>>(1<<i) ^ g>>((1<<i)^t))&1))<<(i+1)
                            for i in range(8))
                    polar[k,h,z] = v|s
                elif s:
                    lift[h][z] |= 1<<(k-48)
    return polar,lift

def signs_at(data,p):
    polar,lift = data
    state = np.zeros(polar.shape[1:],dtype=polar.dtype)
    for i in bits(p):
        state ^= polar[i]
    signs = []
    for h,row in enumerate(state):
        coeff = Counter()
        for z in np.flatnonzero(row<2):
            coeff[lift[h][z]] += 1-2*int(row[z])
        signs.append({m:c for m,c in coeff.items() if c})
    return signs

def parity_reduce(signs,*,interval=True,primitive=True,iterate=True):
    """Algebraic decision circuit in p. No candidate lift is tried."""
    piv = {}
    depth = 0
    while True:
        before = len(piv)
        for t,signed in zip(ZS,signs):
            row = Counter()
            for m,c in signed.items():
                for i,(v,b) in sorted(piv.items(),reverse=True):
                    if m>>i&1:
                        m ^= v
                        if b:
                            c = -c
                row[m] += c
            g = gcd(*row.values())
            if not g:
                continue
            if not primitive:
                g = 1
            row = {m:c//g for m,c in row.items() if c}
            total = sum(row.values())
            if total&1:
                return "paridade",depth,len(piv),t,"total_impar"
            target = total//2
            coeff = [v for m,v in row.items() if m]
            if interval and not sum(min(0,c) for c in coeff)<=target<=sum(max(0,c) for c in coeff):
                return "intervalo",depth,len(piv),t,"fora_do_intervalo"
            mask = reduce(xor,(m for m,c in row.items() if c&1),0)
            if not mask and target&1:
                return "paridade",depth,len(piv),t,"linha_incompativel"
            if mask:
                piv[mask.bit_length()-1] = mask,target&1
        depth += 1
        if len(piv)==before or not iterate:
            return "passa",depth,len(piv),0,None

def normalized_first_round(signs):
    """Take mod 2 after the primitive *unrestricted* signed equations, then eliminate a."""
    piv={}
    for t,row in zip(ZS,signs):
        g=gcd(*row.values())
        if not g:
            continue
        N=sum(row.values())//g
        if N&1:
            return False
        A=reduce(xor,(m for m,c in row.items() if (c//g)&1),0)
        rhs=N//2&1
        while A:
            k=A.bit_length()-1
            if k not in piv:
                piv[k]=A,rhs
                break
            B,b=piv[k]
            A ^= B
            rhs ^= b
        if not A and rhs:
            return False
    return True

def sample_report(T,files):
    data=compile_tables(T)
    v={m for row in data[1] for m in row}
    lift_rank={}
    for m in v:
        insert(lift_rank,m)
    counts=Counter()
    examples={}
    polars = [int(s,16) for f in files for s in Path(f).read_text().split()]
    assert len(polars)==len(set(polars))
    for p in polars:
        signs=signs_at(data,p)
        status,depth,r,t,why=parity_reduce(signs)
        initial=normalized_first_round(signs)
        basic=any(sum(row.values())&1 for row in signs)
        counts[(status,why,initial,basic)]+=1
        examples.setdefault(str((status,why,initial,basic)),
                            dict(p=hex(p),t=hex(t),depth=depth,pivots=r))
    return dict(total=len(polars),rank_lift=len(lift_rank),
                counts=[dict(status=s,reason=r,first_round_passes=i,raw_odd=b,n=n)
                        for (s,r,i,b),n in sorted(counts.items())],examples=examples)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("files",nargs="*",type=Path)
    parser.add_argument("--out",type=Path,default=HERE/"parity_audit.json")
    args=parser.parse_args()
    files=args.files or sorted(HERE.parent.glob("sobreviventes*.txt"))
    result=sample_report(read_tables(),files)
    print(json.dumps(result,indent=2))
    args.out.write_text(json.dumps(result,indent=2)+"\n")
