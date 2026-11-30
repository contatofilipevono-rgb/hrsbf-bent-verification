from relations import *
from gram import gram_audit
def main():
    o,b,sr,tbl,active=k1chart()
    from SOLVE_B000_K0_RECERT_GAPS import s9
    rec=json.loads((HERE/'k1_energy.json').read_text())['short']
    piv={}
    def add(poly):
        q=set(poly)
        while q:
            k=max(q)
            if k not in piv:piv[k]=q;return True
            q^=piv[k]
        return False
    for idx in sr['_quad_ids']:
        assert add(s9.row_to_pset(sr['_buf'],idx,tbl))
    before=len(piv);novel=[]
    for z,row in rec.items():
        if not row['extracted']:continue
        forms=[sum(1<<active[i] for i in bits(int(m,16))) for m in row['forms']]
        for poly in row['relations']:novel.append([z,add(expand(forms,poly))])
    print('SPAN_JSON '+json.dumps(dict(base=before,rank=len(piv),novel=novel)),flush=True)
    grams=gram_audit(o,b,'e11')
    from gram import compressed_phase
    from pencils import ZS
    gramrows={}
    for k,row in grams.items():
        forms=[sum(1<<active[j] for j in bits(int(mask,16))) for mask in row['forms']]
        eq=expand(forms,row['poly'])
        assert max((m.bit_count() for m in eq),default=0)<=2
        gramrows[k]=(len(eq),add(eq))
    print('GRAM_SPAN '+json.dumps(dict(rank=len(piv),rows=gramrows)),flush=True)
    results={}
    for z in ZS:
        L=compressed_phase(z,o,b)
        if L is None:continue
        forms=[sum(1<<active[j] for j in bits(mask)) for mask in L['forms']]
        ps=expand(forms,L['poly'])
        results[z]=[max((m.bit_count() for m in ps),default=0),add(ps)]
    print('LOCAL_SPAN '+json.dumps(dict(rank=len(piv),rows=results)),flush=True)
if __name__=='__main__':main()
