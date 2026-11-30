from families import *
from pencils import product
def expand(forms,poly,o=0):
    out=set()
    for mon in poly:
        s={0}
        for i in mon:
            m=forms[i];v={1<<j for j in bits(m)}
            if o>>i&1:v.add(0)
            s=product(s,v)
        out^=s
    return out
def restrict55():
    rec=json.loads((HERE.parent/'energy_pure.json').read_text())['equations']['55_pure_000']
    f=[int(m,16) for m in rec['forms102']]
    masks=[0x2049e8a111,0x10028905d12];K=radical_basis(masks,102)
    for s in ('01','10','11'):
        o=1<<next(i for i in range(102) if tuple(v>>i&1 for v in masks)==tuple(map(int,s)))
        zero=sum(dot(o,m)<<i for i,m in enumerate(f))
        form=[sum(dot(x,m)<<i for i,x in enumerate(K)) for m in f]
        # Verify degree in the small independent image rather than expand 100-var quartics.
        from raw_parity import canonical
        base=canonical(form);coords=[sum((m>>(b.bit_length()-1)&1)<<j for j,b in enumerate(base)) for m in form]
        ps=expand(coords,rec['poly'],zero)
        print(s,max([i.bit_count() for i in ps],default=-1),len(ps))
if __name__=='__main__':restrict55()
