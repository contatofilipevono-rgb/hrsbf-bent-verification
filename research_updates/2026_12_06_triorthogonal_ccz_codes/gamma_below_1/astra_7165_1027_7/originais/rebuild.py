import json,sys
from pathlib import Path
from audit import *
m=int(sys.argv[1])
cfg=json.loads(Path(f'g{m}.json').read_text(encoding='utf-8-sig'))
p,E,L=field(m,cfg['modulus'])
g=sorted(set.union(*(frob_orbit(x,E,L) for x in cfg['representatives'])))
assert g==sorted(set.union(*(frob_orbit(E[x],E,L) for x in cfg['exponents'])))
assert all(min(frob_orbit(x,E,L))==x and len(frob_orbit(x,E,L))==m for x in cfg['representatives'])
assert len(g)==(420 if m==12 else 975)
Path(f'points{m}.txt').write_text(' '.join(map(str,g)))
sys.argv=['audit','--input',f'g{m}.json','--full','--export',f'matrix{m}.json','--opb',f'distance{m}.opb']
if m==12: sys.argv.append('--z8')
main()
