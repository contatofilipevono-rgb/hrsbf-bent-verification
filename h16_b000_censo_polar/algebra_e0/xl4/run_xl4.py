"""Run the existing FULL-XL4 C engine solely on the canonical B0_00 e=0 state."""
import json
import sys
from export import HERE,parsed
sys.path.insert(0,str(HERE.parents[2]/'research_updates'/'2026_11_17_h16_c99_carbon_hard'))
from SOLVE_B000_K0_RECERT_GAPS import build_k0_canonical_root,s9
from SOLVE_B000_K1_XL4_33QUARTICS import run_xl4_on_slice_b000
from SOLVE_B111_S11_XL4_PROTO import compile_xl4_kernel

def main():
    root,eta,sha,lib,_,_,tbl=build_k0_canonical_root('ac_e0_xl4')
    assert sha==json.loads((HERE.parent/'chart.json').read_text())['root_sha']
    sr=s9.run_branch_cascade(lib,root['_buf'],root['_quad_ids'],root['_cub_ids'],root['_lin_pivs'],
                             [(m,0) for m in eta],tbl,max_xl_rounds=25,verify_subst=True)
    assert (111-len(sr['_lin_pivs']),len(sr['_quad_ids']),len(sr['_cub_ids']))==(102,0,371)
    ob=json.loads((HERE/'dickson30.json').read_text())
    extra=json.loads((HERE/'energy_pure.json').read_text())['equations']
    joint=parsed(ob)
    for key,q in extra.items():
        if key.startswith(('55_', 'ff_')):
            joint.append((key,0,0,[int(x,16) for x in q['forms111']],q['poly']))
    kernel=compile_xl4_kernel('b000_e0_xl4')
    for n,seed in ((26,45261),(28,45281)):
        res=run_xl4_on_slice_b000(f'E0_{n}',sr,n,seed,joint,tbl,kernel)
        # Generic routine retains the legacy output key of its original driver.
        row=res.pop('plus_33_univ')
        print('E0_RESULT '+json.dumps(dict(n=n,seed=seed,base=res['xl4_base'],new=row['new_rank'],
              details=row['new_details'],feedback=res['xl4_feedback_from_drops'],degree=row['new_by_deg'],drops=row['n_deg_le3_drops'],mismatches=res['zt_slice_anf_mismatches'],
              unsat=res['final_unsat'],n_input=res['n_base_rows'],n_cols=res['N_col'])),flush=True)
if __name__=='__main__':main()
