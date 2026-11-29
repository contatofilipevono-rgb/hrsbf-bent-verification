"""Recover the physical equations of the 102-flat from the canonical K=0 root."""
import json
import sys
from pencils import HERE, bits, dot, insert, linear_combination

def main():
    scripts = HERE.parents[1]/"research_updates"/"2026_11_17_h16_c99_carbon_hard"
    sys.path.insert(0,str(scripts))
    from SOLVE_B000_K0_RECERT_GAPS import build_k0_canonical_root, s9, b09
    root,forms,sha,lib,_,_,tbl=build_k0_canonical_root("dickson_e0")
    assert sha=="71e50178f909fd6749333ca043eb96b4514a6d77d6dc0c6d0bcf2ea4b8e0c655"
    entry=json.loads((HERE.parent/"entrada.json").read_text())
    physical=[int(s,16) for s in entry["polares_fisicos"]+entry["afins_fisicos"]]
    free,origin,cb=b09.build_pure_111_basis(0,0,0)
    assert origin==0
    chart=[sum(((v>>j)&1)<<i for i,j in enumerate(free)) for v in physical]
    assert all(linear_combination(cb,x)==v for x,v in zip(chart,physical))
    def pull(expr):
        return sum(dot(expr,v)<<j for j,v in enumerate(chart))
    # The historical eta coordinates are reduced modulo the root. Compare
    # the defining affine equations jointly, including their constants.
    state=s9.run_branch_cascade(lib,root["_buf"],root["_quad_ids"],root["_cub_ids"],
        root["_lin_pivs"],[(m,0) for m in forms],tbl,max_xl_rounds=25,verify_subst=True)
    eqs={}
    for _,(m,rhs) in state["_lin_pivs"].items():
        insert(eqs,pull(m)<<1 | rhs)
    assert not (0 in eqs)
    print("E0 CASCADE", json.dumps(dict(dim=111-len(state["_lin_pivs"]),
          q=len(state["_quad_ids"]),c=len(state["_cub_ids"]),root_sha=sha,
          equations=[[hex(e>>1),e&1] for e in eqs.values()]),sort_keys=True),flush=True)

if __name__=="__main__":
    main()
