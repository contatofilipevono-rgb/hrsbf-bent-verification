"""B1_11 A13 parity transport on both certified M9 transversals."""
from collections import Counter
from itertools import combinations
import argparse
import json
from pathlib import Path
from resource import getrusage,RUSAGE_SELF
import sys
from time import perf_counter

import numpy as np
from port_mod32 import h, exact_polynomials, polynomial_vectors

REPS=(1,3,9,11,16,18,21,23,24,26,29,31,53,55,61,63)
L0=h.mask([1,9,15,28])
L4=h.mask([13,21,38,70])
L7=h.mask([18,52,56,81,85,94,98,106])
OUT=Path("gen35")


def audited_profiles():
    _,rows=h.enumerate_duals()
    constraints,bad=h.all_constraints()
    assert not bad and len(rows)==446
    nums=rows.astype(np.int32)@h.matrix.astype(np.int32).T
    assert not np.any(nums%256)
    signs=nums//256
    assert np.all(np.isin(signs,(-1,1)))
    assert np.all(signs[:,[i for i,z in enumerate(h.reps) if (z&15)==(z>>4)]]==signs[:,[0]])
    keep=np.ones(len(rows),dtype=bool)
    for points,rhs in constraints.items():
        counts=[sum(points>>v&1 for v in orbit) for orbit in h.orbit_pts]
        keep &= (signs@counts)%16==rhs[1]
    assert keep.sum()==110
    supports=[0x3f3f,0x5f5f,0x6f6f,0xeeee]
    result=[]
    for w,s in zip(rows[keep],signs[keep]):
        pattern=sum(((int(v)//16)&1)<<i for i,v in enumerate(w[1:]))
        dual=h.mask([v for bit,orbit in zip(s,h.orbit_pts) if bit==-1 for v in orbit])
        cut=[]; nnf=[]
        for u in supports:
            cut.append(16*(sum(dual>>v&1 for v in range(256) if not v&(u&255))%2))
            nnf.append(16*(sum(dual>>v&1 for v in range(256) if v&(u&255)==(u&255))%2))
        result.append({"walsh":list(map(int,w)), "pattern":hex(pattern),"dual_diagonal":hex(dual),
                       "cut_mod32":cut,"nnf_mod32":nnf})
    histogram=Counter(int(r["pattern"],16) for r in result)
    assert sorted(histogram.values())==[16,16,30,48]
    cut=Counter(tuple(r["cut_mod32"]) for r in result)
    nnf=Counter(tuple(r["nnf_mod32"]) for r in result)
    assert cut==nnf and sorted(cut.values())==[8,8,23,23,24,24]
    print("A13",len(rows),len(result),"patterns",[(hex(p),n) for p,n in sorted(histogram.items())],
          "pattern affine rank",h.rank(list(histogram)),flush=True)
    (OUT/"b111_profiles.json").write_text(json.dumps(result,indent=2)+"\n")
    return sorted(histogram)


def symmetry(e,rule):
    origin=h.A^h.T^h.xor_selected(h.lmask,e)
    assert h.dot(h.K_MASK,origin)
    layer=h.layer_value(origin)
    stabilizers=[a for a in h.P if h.layer_value(h.act(origin,a))==layer]
    assert stabilizers==[1,9]
    form=L7 if rule=="universal" else (L0 if e&1 else L4)
    assert h.dot(form,origin^h.act(origin,9))==1
    assert all(not h.dot(form,v^h.act(v,9)) for v in h.V)
    return origin,form


def rank_basis(polys, known=()):
    old=polynomial_vectors(known)
    span=h.pivots(old)
    new=[]
    for i,(p,v) in enumerate(zip(polys,polynomial_vectors(polys))):
        residue=h.reduce(v,span)
        if residue:
            span[residue.bit_length()-1]=residue
            new.append(i)
    return new


def conditions(origin, dirs, active, patterns):
    raw=list(exact_polynomials(origin,dirs,active,dict.fromkeys(h.reps[1:],0)).values())
    checks=h.annihilator(patterns,len(raw))
    common=[]
    for mask in checks:
        polynomial=set()
        for i in h.bits(mask):
            polynomial ^= raw[i]
        common.append(polynomial)
    per_pattern=[[p ^ ({0} if (bit>>i)&1 else set()) for i,p in enumerate(raw)] for bit in patterns]
    return raw,checks,common,per_pattern


def stats(state,s9,lib9,tbl):
    if state["closed_unsat"]:
        return {"status":"cascade_contradiction","mechanism":state.get("closed_by")}
    dim=111-len(state["_lin_pivs"]); hist=Counter()
    for i in state["_quad_ids"]:
        rows=[0]*111
        for mon in s9.row_to_pset(state["_buf"],i,tbl):
            if mon.bit_count()==2:
                a,b=h.bits(mon);rows[a]^=1<<b;rows[b]^=1<<a
        hist[h.rank(rows)]+=1
    radicals=s9.compute_degree3_radicals(lib9,state["_buf"],state["_cub_ids"],state["_quad_ids"],state["_lin_pivs"],tbl)
    return {"dimension":dim,"q":len(state["_quad_ids"]),"c":len(state["_cub_ids"]),
            "polar":dict(hist),"radical_trilinear":radicals["dim_R3_trilinear_radical"],
            "radical_TR_polar_intersection":radicals["dim_R3_cap_Rbil_I2"]}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--repo",type=Path,required=True)
    ap.add_argument("--antigravity",type=Path,required=True)
    ap.add_argument("--rules",nargs="+",choices=("label","universal"),default=["label","universal"])
    ap.add_argument("--e",nargs="+",type=int,default=list(REPS))
    ap.add_argument("--individual",action="store_true")
    ap.add_argument("--native-pilot",action="store_true")
    args=ap.parse_args()
    patterns=audited_profiles()
    # The original Gen32 congruences are along 8-dimensional affine fibers.
    # Their common equations here follow from A13 central Walsh values,
    # independently of the dimension-12 Poisson divisibility theorem.
    src=args.repo.resolve()/"research_updates/2026_11_17_h16_c99_carbon_hard"
    sys.path[:0]=[str(src),str(args.antigravity.resolve())]
    import SOLVE_B111_B011_POISSON_ALGEBRA as spois
    import alphaevolve_gen28_fast_close_e54 as engine
    s9,s60=spois.s9,spois.s60c
    assert [set(o) for o in spois.diag_v2.build_orbits_116()]==h.supports
    libs=spois.compile_c_libs(); lib9=libs[1]
    lib_fast=engine.compile_fast_c_lib()
    env=spois.build_cell_root_sound("B1_11",libs)
    assert env["force_k"]==1
    root,tbl=env["root"],env["tbl"]
    start=env["origin111"]; direct=env["cb111"]
    assert start==h.A^h.T and direct==h.cb
    reports=[]; certificates=[]
    for e in args.e:
        assert e in REPS
        for rule in args.rules:
            begin=perf_counter()
            value,form=symmetry(e,rule)
            extra=[(h.mapv(direct,f),h.dot(f,value^start)) for f in env["a14_forms"]]
            extra.append((h.mapv(direct,form),h.dot(form,start)))
            state=s9.run_branch_cascade(lib9,root["_buf"],root["_quad_ids"],root["_cub_ids"],
                                        root["_lin_pivs"],extra,tbl,max_xl_rounds=25,verify_subst=True)
            before=stats(state,s9,lib9,tbl)
            report={"e":e,"rule":rule,"cut_mask":hex(form),"before":before}
            if not state["closed_unsat"]:
                active=sorted(set(range(111))-state["_lin_pivs"].keys())
                _,_,y,dx=s60.build_affine_tt_basis(env["o_tt_111"],env["b_tt_111"],state["_lin_pivs"],active)
                origin=start^h.xor_selected(direct,y)
                tangent=[h.xor_selected(direct,v) for v in dx]
                assert h.layer_value(origin)==h.layer_value(value) and not h.dot(form,origin)
                assert all(h.layer_value(d)==0 and not h.dot(form,d) for d in tangent)
                raw,checks,common,individual=conditions(origin,tangent,active,patterns)
                known=[s9.row_to_pset(state["_buf"],idx,tbl) for idx in state["_quad_ids"]]
                native=rank_basis(common,known)
                report.update({"parity_bits":len(raw),"common_conditions":len(checks),
                               "common_rank":len(rank_basis(common)),"new_mod_native_q":len(native)})
                report["per_pattern_rank"]=[len(rank_basis(p)) for p in individual]
                cert={"e":e,"rule":rule,"origin":hex(origin),"tangent":list(map(hex,tangent)),"active":active,
                      "common_checks":list(map(hex,checks)),
                      "injected":[[hex(m) for m in sorted(common[k])] for k in native]}
                certificates.append(cert)
                final,*_=s60.inject_psets_into_s9(state,[common[i] for i in native],lib9,tbl)
                report["after"]=stats(final,s9,lib9,tbl)
                if not final["closed_unsat"]:
                    tw=engine.extract_full_tower(final,tbl,lib_fast,verify_zt=True)
                    report["tower"]=[l["stats"] for l in tw["levels"]]
                    leaf=next((l for l in reversed(tw["levels"]) if l["q_mons"] and l["z_dim"]),None)
                    if leaf is not None and leaf["z_dim"] <= 12:
                        dim=leaf["z_dim"]
                        n,pts,_=engine.solve_quad_system_exact(dim,leaf["q_mons"],lib_fast,max_sols=1<<dim)
                        checked=[a for a in range(1<<dim) if all(sum(all(a>>j&1 for j in m)
                                 for m in row)%2==0 for row in leaf["q_mons"])]
                        assert sorted(pts)==checked and n==len(checked)
                        report["exact_census"]={"zdim":dim,"equations":leaf["q_mons"],"roots":checked}
                        if args.native_pilot:
                            layer=[]
                            for a in checked:
                                extra=engine.point_to_extra_lin_eqs(a,dim,leaf["P_proj"],tw["f_act"])
                                result=s9.run_branch_cascade(lib9,final["_buf"],final["_quad_ids"],final["_cub_ids"],
                                                             final["_lin_pivs"],extra,tbl,max_xl_rounds=25,verify_subst=True)
                                row={"z":a,"stats":stats(result,s9,lib9,tbl)}
                                if not result["closed_unsat"]:
                                    child=engine.extract_full_tower(result,tbl,lib_fast,verify_zt=True)
                                    row["tower"]=[x["stats"] for x in child["levels"]]
                                layer.append(row)
                                print("B111 ROOT",e,rule,json.dumps(row),flush=True)
                            report["native_pilot"]=layer

                if args.individual:
                    report["individual"]=[]
                    if not final["closed_unsat"]:
                        for bit,p in zip(patterns,individual):
                            new=rank_basis(p,known+common)
                            sub,*_=s60.inject_psets_into_s9(final,[p[k] for k in new],lib9,tbl)
                            report["individual"].append({"pattern":hex(bit),"injected":len(new),"stats":stats(sub,s9,lib9,tbl)})
            report["seconds"]=round(perf_counter()-begin,3)
            report["peak_rss_kib"]=getrusage(RUSAGE_SELF).ru_maxrss
            reports.append(report)
            print(json.dumps(report),flush=True)
            (OUT/("census_pilot.json" if args.native_pilot else "census_all.json")).write_text(json.dumps(reports,indent=2)+"\n")
            


if __name__=="__main__":
    main()
