"""Exact coefficient oracle for the quartics and checks of the five short orbits."""
from functools import reduce
from itertools import combinations
from operator import and_, xor
from pencils import HERE, INPUT, ZS, bits, dot, insert, linear_combination, read_tables
from symbols import sector_columns
import json

def coefficient(cols, indices):
    """Boolean ANF coefficient of wt(g on the section)/8 mod 2."""
    if not indices or len(indices)>4:
        return 0
    num=(-2)**(len(indices)-1)*reduce(and_,(cols[i] for i in indices)).bit_count()
    assert num%8==0
    return (num//8)&1

def rot16(x,k):
    return ((x<<k)|(x>>(16-k)))&65535

def upstream_d8(T):
    data=json.loads(INPUT.read_text())
    cols=[int(s,16) for s in data["polares_fisicos"]+data["afins_fisicos"]]
    orbits=list(dict.fromkeys(min(rot16(sum(1<<j for j in I),k) for k in range(16))
                              for I in combinations(range(16),4)))
    assert all(all(((col>>i)&1)==((T[j][(x>>8)^(x&255)]>>(x&255))&1)
                   for i,x in enumerate(orbits)) for j,col in enumerate(cols))
    K=[1,3,9,11,13,15,21,24,28,32,34,38,45,47,53,55,
       67,69,70,72,74,76,78,80,86,89,91,93,97,103,107,109]
    assert all(not dot(c,sum(1<<i for i in K)) and not (c>>57&1) for c in cols)
    for z in [0x11,0x33,0x77,0x55,0xff]:
        piv={}
        for r in T:
            insert(piv,r[z])
        vs=list(piv.values())
        # Ward's weight expansion on the local code. Stabilizer size is
        # at least four, hence intersections are multiples of four.
        for k in range(1,min(5,len(vs))+1):
            for J in combinations(vs,k):
                n=reduce(and_,J).bit_count()*(-2)**(k-1)
                if z in (0x55,0xff):
                    assert n%32==0
                elif k>=4:
                    assert n%32==0
                else:
                    assert n%16==0
    coupling={0,4,8,14,18,22,42,46,52,56,71,81,85,94,98,106}
    free=[i for i in range(116) if i not in (0,57,99,113,115)]
    for z in (0x11,0x33,0x77):
        points=[u|((u^z)<<8) for u in range(256)]
        orb_tables=[]
        for m in orbits:
            orbit={rot16(m,k) for k in range(16)}
            orb_tables.append(sum((sum((x&b)==b for b in orbit)%2)<<u
                                  for u,x in enumerate(points)))
        piv={}
        for i in free:
            insert(piv,orb_tables[i]^(orb_tables[0] if i in coupling else 0))
        # Physical weight is 4 times the weight on free rotation cycles.
        # Its bit 4 is e4 on cycle representatives, hence degree <=4.
        # Its fourth derivatives vanish on a basis of the exact parent image.
        for J in combinations(piv.values(),4):
            assert reduce(xor,((linear_combination(J,x).bit_count()>>4)&1
                              for x in range(16)),0)==0
    return cols,orbits

if __name__=="__main__":
    T=read_tables()
    upstream_d8(T)
    for z in ZS:
        cols=sector_columns(T,z)
        # Polarize the direct truth-table weight for each local certificate.
        for ix in [(1,), (1,3), (0,3,7), (2,5,12,19)]:
            c=0
            for sel in range(1<<len(ix)):
                v=reduce(xor,(cols[i] for j,i in enumerate(ix) if sel>>j&1),0)
                c^=(v.bit_count()//8)&1
            assert c==coefficient(cols,ix)
    print("Weight coefficient oracle, five short cosets and physical K=0 verified.")
