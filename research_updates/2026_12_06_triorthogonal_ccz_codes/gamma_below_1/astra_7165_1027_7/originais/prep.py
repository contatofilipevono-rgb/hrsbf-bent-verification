import json,random,sys
from pathlib import Path
from audit import field,frob_orbit,support
m=int(sys.argv[1])
data=json.loads(Path(f'matrix{m}.json').read_text())
p,exp,logs=field(m,data['modulus'])
kept=set(data['kept'])
rng=random.Random(45197)
syndrome=[0]*(1<<m)
for h in data['GS']:
    coeff=rng.getrandbits(64)
    for x in support(int(h,16)): syndrome[x]^=coeff
orbits=[]
while kept:
    x=min(kept)
    orb=sorted(frob_orbit(x,exp,logs))
    assert set(orb)<=kept
    kept.difference_update(orb)
    orbits.append(orb)
with open(f'columns{m}.txt','w') as f:
    for j,orb in enumerate(orbits):
        for x in orb: print(x,orb[0],j%2,syndrome[x],file=f)

