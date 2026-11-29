"""Eliminate lift-dependence in the constant span of the Dickson generators."""
from random import Random
import json
from probe import CHART,HERE
from pencils import ZS,bits,dot,linear_combination,insert,read_tables
from parity import compile_tables,signs_at,normalized_first_round
from export import REGULAR
def main():
    T=read_tables()
    piv={};samples=[];rng=Random(51)
    for _ in range(40):
        p=linear_combination(CHART[:46],rng.getrandbits(46))
        cols=[]
        for z in REGULAR:
            g=linear_combination([r[z] for r in T[:48]],p)
            f=g.bit_count()>>4&1
            row=sum((f^((g^r[z]).bit_count()>>4&1))<<j for j,r in enumerate(T[48:]))
            cols.append(row)
        for j in range(56):
            insert(piv,sum((v>>j&1)<<i for i,v in enumerate(cols)))
        samples.append(hex(p))
        if len(piv)==29:break
    assert len(piv)==29 and all(not r[1] for r in T[48:])
    # p=a=0 belongs to the 30 + normalized parity subsystem.
    signs=signs_at(compile_tables(T),0)
    from math import gcd
    for row in signs:
        if row: assert sum(row.values())//gcd(*row.values())%4==0
    assert normalized_first_round(signs)
    energy=json.loads((HERE/'energy_pure.json').read_text())['equations']
    print('polar-only dimension = 1; normalized parity and 30 Dickson vanish at origin;',
          'energy residuals at origin:',{k:[] in v['poly'] for k,v in energy.items()})
    (HERE/'lift_rank.json').write_text(json.dumps(dict(sample_polars=samples,rank=len(piv),
        pure_basis=['01_5'],origin_energy={k:int([] in v['poly']) for k,v in energy.items()}))+'\n')
if __name__=='__main__':main()
