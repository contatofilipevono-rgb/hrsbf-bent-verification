import itertools, json, sys
from pathlib import Path
from collections import Counter
from audit import field,pack

def basis(vectors):
    b=[]
    for v in vectors:
        for u in b: v=min(v,v^u)
        if v:
            b=[min(t,t^v) for t in b]+[v]
            b.sort(reverse=True)
    return tuple(b)

def array(b):
    ans=[0]
    for x in b: ans += [t^x for t in ans]
    return ans

def red(x,b):
    for v in b:x=min(x,x^v)
    return x

def main():
    allflats=[tuple(map(int,l.split(','))) for l in Path('planes21.txt').read_text().splitlines()]
    gamma=set(map(int,Path('points13.txt').read_text().split()))
    _,exp,log=field(13,8219)
    square=[0]+[exp[2*log[x]%8191] for x in range(1,8192)]
    mat=json.loads(Path('matrix13.json').read_text())
    def verify(z):
        mask=pack(z)
        assert all((int(r,16)&mask).bit_count()%2==0 for r in mat['GS'])
        assert any((int(r,16)&mask).bit_count()%2 for r in mat['GL'])
    best=max(allflats,key=lambda f:len(set(f)&gamma))
    verify(set(best)-gamma)
    print('intersection histogram at >=21',dict(Counter(len(set(f)&gamma) for f in allflats)))
    print('weight-10 witness independently verified',sorted(set(best)-gamma))
    assert all(len(f)==32 and len(basis([x^f[0] for x in f]))==5 for f in allflats)
    seen=set()
    count=0
    templates=set()
    for t in itertools.combinations(range(1,32),3):
        b=basis(t)
        if len(b)==3:templates.add(b)
    assert len(templates)==155
    for A in allflats:
        if A in seen:continue
        f=A
        for i in range(13):
            seen.add(f);f=tuple(sorted(square[x] for x in f))
        off=A[0]; points=[off^x for x in array(basis([x^off for x in A]))]
        ra=32-len(set(A)&gamma)
        for shape in templates:
            h=basis([points[0]^points[i] for i in shape])
            cosets={red(x,h) for x in A}
            for o in cosets:
                g=sum((x^o) in gamma for x in array(h))
                if ra+10-2*(8-g)>7:continue
                budget=7-(ra-(8-g))
                counts=Counter(red(x,h) for x in gamma)
                assert budget<8
                candidates={p for p,n in counts.items() if p not in cosets and n>=8-budget}
                for p,q in itertools.combinations(candidates,2):
                    r=o^p^q
                    if r not in candidates or r<=max(p,q):continue
                    if 24-counts[p]-counts[q]-counts[r]<=budget:
                        raise RuntimeError(('weight48 obstruction',A,h,o,p,q,r))
                count+=1
    assert seen==set(allflats)
    print('weight48 eligible intersections tested',count,'obstructions at residual <=7: 0')

if __name__=='__main__': main()

