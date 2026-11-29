"""Certify independence after Q4 and any further affine hyperplane, by exterior algebra."""
from itertools import combinations
from random import Random
import json
from pencils import HERE, ZS, read_tables, dot, insert, linear_combination, bits

Q4 = (1<<22)|(1<<29)

def q4_tangent(T):
    # Actual Q4 seed in the upstream 116-orbit numbering.
    d = json.loads((HERE.parent/"entrada.json").read_text())
    cols = [int(s,16) for s in d["polares_fisicos"]+d["afins_fisicos"]]
    I = [[0,4,8,18,42,52,56,94],[1,9,15,28,53,67,76,103],
         [2,10,25,37,54,68,83,104],[13,21,38,70,74,93,97,109]]
    J = [[14,22,46,71,81,85,98,106],[3,11,34,45,55,69,78,89],
         [12,20,29,33,41,48,96,110],[24,32,47,72,80,86,91,107]]
    def pull(ids):
        v = sum(1<<j for j in ids)
        return sum(dot(c,v)<<k for k,c in enumerate(cols))
    assert all(pull(x)==0 for x in I+J)
    assert pull([23,31,39,112])==Q4
    return [1<<i | (1<<29 if i==22 else 0) for i in range(104) if i!=29]

def sector_columns(T,z):
    # Each translate pair contributes twice to full weight. For the top
    # symbol of wt/16 it suffices to count on a section modulo two.
    section = sum(1<<u for u in range(256) if not u & (1<<(z.bit_length()-1)))
    return [row[z]&section for row in T]

def run(T,n=16):
    tangent = q4_tangent(T)
    rng = Random(450)
    W = [linear_combination(tangent,rng.getrandbits(len(tangent))) for _ in range(n)]
    piv={}
    assert all(insert(piv,w) for w in W)
    slots = list(combinations(range(n),4))
    by_slot = [0]*len(slots)
    independent = []
    syms = {}
    zero = []
    for z in ZS:
        cols = sector_columns(T,z)
        v = [linear_combination(cols,w) for w in W]
        F = sum(((v[i]&v[j]&v[k]&v[l]).bit_count()&1)<<b
                for b,(i,j,k,l) in enumerate(slots))
        if insert(syms,F):
            j = len(independent)
            independent.append(z)
            for i in bits(F):
                by_slot[i] |= 1<<j
        elif not F:
            zero.append(z)
    # On a hyperplane defined by h, a 4-form vanishes iff h wedges it to zero.
    # Linearize c_z h_i as independent unknowns and certify full column rank.
    num = len(independent)
    fourth = dict(zip(slots,by_slot))
    piv = {}
    for J in combinations(range(n),5):
        row = sum(fourth[J[:k]+J[k+1:]]<<(num*i) for k,i in enumerate(J))
        insert(piv,row)
    print("quartic rank",num,"independent",list(map(hex,independent)),
          "zero",list(map(hex,zero)),"wedge rank",len(piv),"of",n*num,flush=True)
    return dict(W=list(map(hex,W)),independent=list(map(hex,independent)),
                wedge_rank=len(piv),wedge_columns=n*num,zero_on_test=list(map(hex,zero)))

if __name__=="__main__":
    T=read_tables()
    result=run(T)
    (HERE/"symbol_rank.json").write_text(json.dumps(result,indent=2)+"\n")
