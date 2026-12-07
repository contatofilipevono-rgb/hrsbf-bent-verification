import json,sys
from pathlib import Path
from audit import support,field,rank
m=13
data=json.loads(Path('matrix13.json').read_text())
p,exp,logs=field(m,data['modulus'])
sq=[0]+[exp[2*logs[x]%8191] for x in range(1,8192)]
kept=data['kept']
rows=[int(r,16) for r in data['GS']]
invariant=[]
for row in rows:
    acc=0
    for i in range(13):
        acc^=row
        row=sum(1<<sq[x] for x in support(row))
    if rank(invariant+[acc])>len(invariant): invariant.append(acc)
print('invariant rank',len(invariant),flush=True)
with open('six_input.txt','w') as f:
    for l in Path('columns13.txt').read_text().splitlines():
        x,rep,_,h=map(int,l.split())
        tag=sum(((r>>x)&1)<<i for i,r in enumerate(invariant))
        print(x,rep,sq[x],h,tag,file=f)

