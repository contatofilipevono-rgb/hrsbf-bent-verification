"""Export the shared quartic in local linear/quadratic coefficients, in both coordinate systems."""
from pathlib import Path
import argparse
from itertools import combinations
from functools import reduce
from operator import or_
import gzip
import json
from random import Random
from probe import HERE,CHART,EQ
from pencils import INPUT,ZS,PAIRS,bits,dot,insert,linear_combination,pencil,read_tables

REGULAR=[z for z in ZS if z not in (17,51,85,119,255)]
FREE111=[i for i in range(116) if i not in (0,57,99,113,115)]

def physical_columns():
    data=json.loads(INPUT.read_text())
    return [int(s,16) for s in data["polares_fisicos"]+data["afins_fisicos"]]

def parent_columns():
    return [sum(((x>>j)&1)<<i for i,j in enumerate(FREE111)) for x in physical_columns()]

def inverse_forms(columns):
    # A linear left inverse on the injective map physical chart -> parent chart.
    basis={}
    for j,v in enumerate(columns):
        tag=1<<j
        while v:
            i=v.bit_length()-1
            if i not in basis:
                basis[i]=v,tag
                break
            q,t=basis[i]; v^=q; tag^=t
        assert v
    def decode(v):
        tag=0
        for i,(q,t) in sorted(basis.items(),reverse=True):
            if v>>i&1:
                v^=q; tag^=t
        return tag
    return [sum(((decode(1<<i)>>j)&1)<<i for i in range(111)) for j in range(len(columns))]

def shared_poly():
    mon=[1<<i for i in range(7)]+[(1<<i)|(1<<j) for i,j in PAIRS]
    return [J for k in (3,4) for J in combinations(range(28),k)
            if reduce(or_,(mon[i] for i in J)).bit_count()==k+3]

def build(T):
    cols=parent_columns()
    inv=inverse_forms(cols)
    assert all(sum(dot(v,m)<<i for i,m in enumerate(inv))==1<<j for j,v in enumerate(cols))
    poly=shared_poly()
    assert len(poly)==525
    out=dict(chart102_in_104=list(map(hex,CHART)),parent111_physical_free=FREE111,
             poly=poly,equations={})
    rng=Random(320)
    trials=[linear_combination(CHART,rng.getrandbits(102)) for _ in range(32)]
    for z in REGULAR:
        _,L,B=pencil(T,z)
        masks=L+B
        m111=[linear_combination(inv,m) for m in masks]
        m102=[sum(dot(v,m)<<i for i,v in enumerate(CHART)) for m in masks]
        out['equations'][f'{z:02x}_5']=dict(forms111=list(map(hex,m111)),forms102=list(map(hex,m102)))
        for x in trials:
            xp=linear_combination(cols,x)
            y=[dot(xp,m) for m in m111]
            direct=(linear_combination([row[z] for row in T],x).bit_count()>>4)&1
            assert direct==(sum(all(y[i] for i in J) for J in poly)&1)
    return out

def parsed(data):
    return [(key,int(key.split('_')[0],16),5,[int(m,16) for m in eq['forms111']],data['poly'])
            for key,eq in data['equations'].items()]

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--native',type=Path)
    args=ap.parse_args()
    data=build(read_tables())
    (HERE/'dickson30.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
    if args.native:
        equations={key:dict(formas=[list(bits(m)) for m in forms],poly=poly)
                   for key,z,t,forms,poly in parsed(data)}
        args.native.write_bytes(gzip.compress(json.dumps(dict(equacoes=equations),separators=(',',':')).encode(),mtime=0))
