from families import *
from export import parsed
sys.path.insert(0,str(HERE.parents[3]/'research_updates'/'2026_11_17_h16_c99_carbon_hard'))
from SOLVE_B000_K0_RECERT_GAPS import build_k0_canonical_root,s9
from SOLVE_B000_K1_XL4_33QUARTICS import run_xl4_on_slice_b000
from SOLVE_B111_S11_XL4_PROTO import compile_xl4_kernel

def main():
    root,eta,sha,lib,_,_,tbl=build_k0_canonical_root('energy_branch')
    assert sha==json.loads((HERE.parents[1]/'chart.json').read_text())['root_sha']
    def cascade(r,eq):
        return s9.run_branch_cascade(lib,r['_buf'],r['_quad_ids'],r['_cub_ids'],r['_lin_pivs'],eq,tbl,
                                     max_xl_rounds=50,verify_subst=True)
    sr=cascade(root,[(v,0) for v in eta])
    q=json.loads((HERE.parent/'energy_pure.json').read_text())['equations']
    masks=[int(x,16) for x in q['ff_pure_000']['forms111']]
    joint=parsed(json.loads((HERE.parent/'dickson30.json').read_text()))
    rec=q['55_pure_000'];joint.append(('55_pure',85,0,[int(x,16) for x in rec['forms111']],rec['poly']))
    kern=compile_xl4_kernel('energy_branch')
    for label in ['01','10','11']:
        st=cascade(sr,list(zip(masks,map(int,label))))
        out=dict(label=label,closed=bool(st['closed_unsat']))
        if not out['closed']:
            res=run_xl4_on_slice_b000('W_'+label,st,26,79501,joint,tbl,kern)
            out.update(dim=111-len(st['_lin_pivs']),q=len(st['_quad_ids']),c=len(st['_cub_ids']),
                       xl4=res['plus_33_univ']['new_by_deg'],feedback=res['xl4_feedback_from_drops'],
                       mismatches=res['zt_slice_anf_mismatches'],slice_unsat=res['final_unsat'])
        print('BRANCH_JSON '+json.dumps(out),flush=True)
if __name__=='__main__':main()
