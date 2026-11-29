"""Linear ranks at fixed polar. Inhomogeneous contradictions are tracked separately."""
from functools import reduce
from math import gcd
from operator import xor
from export import HERE,REGULAR,CHART
from pencils import bits,linear_combination,read_tables,insert
from parity import signs_at,compile_tables
import json

def system(T,planes,p):
    C=[];D=[]
    for row in signs_at(planes,p):
        g=gcd(*row.values())
        if not g:continue
        n=sum(row.values())//g
        if n&1: C.append(1)
        else: C.append((reduce(xor,(m for m,c in row.items() if c//g&1),0)<<1)|(n//2&1))
    for z in REGULAR:
        base=linear_combination([r[z] for r in T[:48]],p)
        rhs=base.bit_count()>>4&1
        mask=sum((rhs^((base^r[z]).bit_count()>>4&1))<<j for j,r in enumerate(T[48:]))
        D.append(mask<<1|rhs)
    def stats(rows):
        lhs={};aug={}
        for v in rows:
            insert(lhs,v>>1);insert(aug,v)
        return dict(rank=len(lhs),consistent=len(lhs)==len(aug))
    return dict(normalized=stats(C),dickson=stats(D),joint=stats(C+D))

if __name__=='__main__':
    T=read_tables();A=compile_tables(T)
    ps=[0,0x20984040131,linear_combination(CHART[:46],0x16396daa1301)]
    result={hex(p):system(T,A,p) for p in ps}
    print(result)
    (HERE/'joint_lift.json').write_text(json.dumps(result,indent=2)+'\n')
