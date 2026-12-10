#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 81 — B1_11 leaf91 Z_2 root=3 CLOSURE ATTACK!
Combines ALL our proven Zero-Trust weapons on B1_11 leaf91 (e=1, Z_3=1, Z_6=4):
  1. Astra Gen-44 signed A13 couplings (`reference_plus_new`: 8 polys) -> Z_2 root=3 (dim=89, q=22 -> Z_14(1)).
  2. Exact Zero-Trust 128-slice Hyperbolic Z_14 partition (8,256 -> 128 disjoint affine slices, dim 89 -> 81).
  3. On each slice:
       - Direct `s9.run_branch_cascade` (4 OpenMP threads in-process, zero fork deadlock).
       - If subtower (n_roots <= 512) opens -> `g67.recurse_close_fast` (`amortized_macaulay_fast.cpp --no-qxl3`, D_free <= 72).
       - If plateau (no subtower) -> Polar-Rank Sieve (`g59.sift_polar_ranks`) + Symplectic Linearizing Cut
         (A*D_R*r + h symplectic a-forms for lowest polar rank 2h <= 4, guaranteeing a FREE linear equation in every
         branch and dropping dim by 3..4 in a single 4- or 8-way split!) -> recursive `recurse_close_fast`!
Supports `--shard 0..7 --num-shards 8` for 8-way parallel GitHub Actions execution across all 128 slices.
"""

import argparse
import gzip
import json
import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
import numpy as np

if not hasattr(np, "bitwise_count"):
    _PC_LUT = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)
    def _bw_count(arr):
        a = np.ascontiguousarray(np.asarray(arr))
        b = a.view(np.uint8).reshape(a.shape + (a.dtype.itemsize,))
        return _PC_LUT[b].sum(axis=-1, dtype=np.uint8)
    np.bitwise_count = _bw_count

_HERE = Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parent.parent
sys.path[:0] = [
    str(_HERE),
    str(_REPO_ROOT / "research_updates" / "2026_12_09_h16_gen40_b111_pilot"),
    str(_REPO_ROOT / "research_updates" / "2026_11_17_h16_c99_carbon_hard"),
    str(_REPO_ROOT / "research_updates" / "2026_11_24_h16_diagonal_orbits"),
    "/tmp",
]

import verify_gen29_m9 as h
import b111_census as bc
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen44_rk2_l3_close as g44
import alphaevolve_gen59_claude_adr_leaf91_sieve as g59
import alphaevolve_gen60_hyperbolic_z14_e3_beta as g60
import alphaevolve_gen67_fast_class1_closer as g67


def load_psets(entries):
    return [{int(hx, 16) for hx in item["terms_111"]} for item in entries if item.get("terms_111")]


def symplectic_a_forms_general(B_rows, D, h_pairs):
    """Return h_pairs symplectic linear forms a_1..a_h (D-bit ints) that annihilate a polar matrix of rank 2*h_pairs."""
    vecs = [1 << i for i in range(D) if B_rows[i]]

    def b_dot(u, v):
        val = 0
        tmp = u
        while tmp:
            lb = tmp & -tmp
            idx = lb.bit_length() - 1
            tmp ^= lb
            val ^= (B_rows[idx] & v).bit_count() & 1
        return val

    def B_mul(v):
        res = 0
        for i in range(D):
            if (B_rows[i] & v).bit_count() & 1:
                res |= (1 << i)
        return res

    pool = list(vecs)
    F_list = []
    for _ in range(h_pairs):
        found = None
        for i in range(len(pool)):
            for j in range(i + 1, len(pool)):
                if b_dot(pool[i], pool[j]):
                    found = (i, j)
                    break
            if found is not None:
                break
        if found is None:
            break
        e_v, f_v = pool[found[0]], pool[found[1]]
        F_list.append(f_v)
        nxt = []
        for idx, w in enumerate(pool):
            if idx == found[0] or idx == found[1]:
                continue
            cf = b_dot(w, f_v)
            ce = b_dot(w, e_v)
            if cf:
                w ^= e_v
            if ce:
                w ^= f_v
            if w:
                nxt.append(w)
        pool = nxt
    return [B_mul(fv) for fv in F_list]


def dmask_to_111mask(dmask, f_act):
    m111 = 0
    tmp = dmask
    while tmp:
        lb = tmp & -tmp
        pos = lb.bit_length() - 1
        tmp ^= lb
        m111 |= (1 << f_act[pos])
    return m111


def lin_indep_subset(forms):
    out = []
    piv = {}
    for fm in forms:
        x = fm
        while x:
            p = x.bit_length() - 1
            pv = piv.get(p)
            if pv is not None:
                x ^= pv
            else:
                piv[p] = x
                out.append(fm)
                break
    return out


def combo_polar_and_dr(cm, B_list, dr_forms, D):
    rows = [0] * D
    dr_m = 0
    tmp = cm
    while tmp:
        lb = tmp & -tmp
        qi = lb.bit_length() - 1
        tmp ^= lb
        Bq = B_list[qi]
        for r in range(D):
            rows[r] ^= Bq[r]
        dr_m ^= dr_forms[qi]
    return rows, dr_m


def polar_linearize_and_close(tag, sr, env, libs, lib_fast, cpp_bin, workers, deadline, polar_depth=0, max_polar_depth=2):
    """
    Close a state `sr` using:
      1. Direct subtower -> `g67.recurse_close_fast` if n_roots <= 512.
      2. Otherwise, polar-rank sieve + symplectic linearizing cut (A*D_R*r + h symplectic a-forms),
         recursing up to `max_polar_depth` levels!
    """
    tbl, lib9 = env["tbl"], libs[1]
    if sr["closed_unsat"]:
        return {"closed_unsat": True, "reason": f"P{polar_depth}:s9_direct"}
    if time.perf_counter() > deadline:
        return {"closed_unsat": False, "stopped_deadline": True, "sig": ssig.state_sig(sr)}
    xl3_res = g67.xl3_quad_close_node(tag, sr, tbl)
    if xl3_res is not None:
        print(f"  [{tag} P{polar_depth} XL3-QUAD] q={len(sr['_quad_ids'])}, unsat={xl3_res['unsat']}, rk={xl3_res['rank']}/{xl3_res['n_cols']} in {xl3_res['time_s']}s", flush=True)
        if xl3_res["unsat"]:
            return {"closed_unsat": True, "reason": f"P{polar_depth}_XL3_QUAD_DIRECT", "xl3_s": xl3_res["time_s"]}

    sig = ssig.state_sig(sr)
    tw, bt = g44.pick_best_branching_subtower(sr, tbl, lib_fast)
    if bt:
        if bt["n_roots"] == 0:
            return {"closed_unsat": True, "reason": f"P{polar_depth}:ZERO_ROOTS"}
        if bt["n_roots"] <= 512:
            D_free = len(bt["f_act"]) - bt["z_dim"]
            print(f"  [{tag} P{polar_depth}] Subtower OPEN: {bt['mode']}:Z_{bt['z_dim']}(q={bt['q']},r={bt['n_roots']},D_free={D_free}) at {sig}", flush=True)
            if D_free <= 63 and bt["n_roots"] >= 4 and len(sr["_cub_ids"]) > 0 and len(sr["_quad_ids"]) < 300:
                unsat_cpp, surv_roots, cpp_res = g67.cpp_amortized_filter(tag, sr, bt, tbl, cpp_bin)
                print(f"  [{tag} P{polar_depth} C++FAST] Z_{bt['z_dim']} ({bt['n_roots']} roots, D_free={D_free}) -> "
                      f"UNSAT={unsat_cpp}/{bt['n_roots']}, surv={len(surv_roots)} in {cpp_res['cpp_total_s']}s", flush=True)
                if len(surv_roots) == 0:
                    return {"closed_unsat": True, "reason": f"P{polar_depth}_CPP_FAST_ALL_{bt['n_roots']}", "cpp_s": cpp_res["cpp_total_s"]}
                rem_roots = surv_roots
            else:
                rem_roots = bt["roots"]

            closed_r = 0
            for z_pt in rem_roots:
                if time.perf_counter() > deadline:
                    return {"closed_unsat": False, "stopped_deadline": True, "reason": f"P{polar_depth}_ST_DEADLINE"}
                eqs_r = engine.point_to_extra_lin_eqs(z_pt, bt["z_dim"], bt["P_proj"], bt["f_act"])
                sr_r = spois.s9.run_branch_cascade(
                    lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"],
                    eqs_r, tbl, max_xl_rounds=80, verify_subst=False
                )
                if sr_r["closed_unsat"]:
                    closed_r += 1
                    del sr_r
                    continue
                res_r = polar_linearize_and_close(
                    f"{tag}_z{z_pt}", sr_r, env, libs, lib_fast, cpp_bin, workers, deadline,
                    polar_depth=polar_depth, max_polar_depth=max_polar_depth
                )
                del sr_r
                if res_r.get("closed_unsat"):
                    closed_r += 1
                else:
                    return {"closed_unsat": False, "reason": f"P{polar_depth}_ST_OPEN_r{z_pt}:{res_r.get('reason')}", "sig": res_r.get("sig")}
            return {"closed_unsat": True, "reason": f"P{polar_depth}_ST_ALL_{bt['n_roots']}_CLOSED"}

    if polar_depth >= max_polar_depth:
        bt_s = f"{bt['mode']}:Z_{bt['z_dim']}(r={bt['n_roots']})" if bt else "NONE"
        return {"closed_unsat": False, "reason": f"P{polar_depth}:MAX_POLAR_DEPTH", "sig": sig, "bt": bt_s}

    # Sift polar ranks on this plateau!
    f_act, D, n_q, B_list, R_basis, dr_forms, rk_dr = g59.extract_polar_and_dr(sr, tbl)
    if n_q == 0:
        return {"closed_unsat": False, "reason": f"P{polar_depth}:NO_QUADS", "sig": sig}

    _, hist, best_by_rank = g59.sift_polar_ranks(tag, D, n_q, B_list, n_rand=1000, seed=81000 + polar_depth)
    min_rk = min(rk for rk in best_by_rank if rk > 0)
    cm = best_by_rank[min_rk][0]
    B_cm, dr_cm = combo_polar_and_dr(cm, B_list, dr_forms, D)

    # Build linearizing cut forms:
    # - If min_rk <= 4 (h = 1 or 2): cut [dr_cm (if nonzero)] + h symplectic a-forms -> 2^2=4 or 2^3=8 branches,
    #   each GUARANTEED to linearize the quadratic combo `cm`!
    # - If min_rk >= 6: pick 2 independent lowest-rank dr_forms (4 branches) to force 2 pure-Z quadratics!
    cut_d_forms = []
    if min_rk <= 4:
        if dr_cm:
            cut_d_forms.append(dr_cm)
        a_forms = symplectic_a_forms_general(B_cm, D, min_rk // 2)
        cut_d_forms.extend(a_forms)
        cut_d_forms = lin_indep_subset(cut_d_forms)
        cut_kind = f"symp_rk{min_rk}_k{len(cut_d_forms)}"
    else:
        for rk in sorted(best_by_rank):
            for cm_i in best_by_rank[rk]:
                _, dm = combo_polar_and_dr(cm_i, B_list, dr_forms, D)
                if dm:
                    cand = lin_indep_subset(cut_d_forms + [dm])
                    if len(cand) > len(cut_d_forms):
                        cut_d_forms = cand
                        if len(cut_d_forms) >= 2:
                            break
            if len(cut_d_forms) >= 2:
                break
        cut_kind = f"adr_minrk{min_rk}_k{len(cut_d_forms)}"

    k_cut = len(cut_d_forms)
    if k_cut == 0:
        return {"closed_unsat": False, "reason": f"P{polar_depth}:EMPTY_CUT", "sig": sig}

    cut_111 = [dmask_to_111mask(fm, f_act) for fm in cut_d_forms]
    print(f"  [{tag} P{polar_depth}] Plateau {sig} (dim_R={len(R_basis)}, rk_dr={rk_dr}, min_polar_rk={min_rk}) -> "
          f"cut={cut_kind} ({1 << k_cut} branches)", flush=True)

    closed_b = 0
    child_summaries = []
    for eps in range(1 << k_cut):
        if time.perf_counter() > deadline:
            return {"closed_unsat": False, "stopped_deadline": True, "cut": cut_kind, "closed_b": closed_b, "total_b": 1 << k_cut}
        eqs = [(cut_111[i], (eps >> i) & 1) for i in range(k_cut)]
        sr_b = spois.s9.run_branch_cascade(
            lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"],
            eqs, tbl, max_xl_rounds=80, verify_subst=False
        )
        if sr_b["closed_unsat"]:
            closed_b += 1
            child_summaries.append({"eps": eps, "closed": True, "reason": "s9_direct"})
            continue
        res_b = polar_linearize_and_close(
            f"{tag}_p{polar_depth}e{eps}", sr_b, env, libs, lib_fast, cpp_bin, workers, deadline,
            polar_depth=polar_depth + 1, max_polar_depth=max_polar_depth
        )
        if res_b.get("closed_unsat"):
            closed_b += 1
            child_summaries.append({"eps": eps, "closed": True, "reason": res_b.get("reason")})
        else:
            child_summaries.append({"eps": eps, "closed": False, "reason": res_b.get("reason"), "sig": res_b.get("sig")})
            # Continue checking remaining siblings only if time permits? Stop early on first open child to save budget,
            # OR inspect all siblings at P0 so we get exact closure fraction!
            if polar_depth > 0:
                return {"closed_unsat": False, "reason": f"P{polar_depth}_OPEN_e{eps}", "cut": cut_kind,
                        "closed_b": closed_b, "total_b": 1 << k_cut, "children": child_summaries}

    all_ok = (closed_b == (1 << k_cut))
    return {
        "closed_unsat": all_ok,
        "reason": f"P{polar_depth}_{cut_kind}_{closed_b}/{1 << k_cut}",
        "cut": cut_kind,
        "min_polar_rk": int(min_rk),
        "closed_b": closed_b,
        "total_b": 1 << k_cut,
        "children": child_summaries,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--num-shards", type=int, default=8)
    ap.add_argument("--max-slices", type=int, default=16, help="Max slices per shard (16 covers all 128 across 8 shards)")
    ap.add_argument("--max-polar-depth", type=int, default=2)
    ap.add_argument("--deadline-s", type=int, default=1800)
    ap.add_argument("--out", type=str, default="cert_gen81_b111_root3.json")
    args = ap.parse_args()

    t0 = time.perf_counter()
    deadline = t0 + args.deadline_s
    workers = os.cpu_count() or 4
    print(f"=== AlphaEvolve-H16 GEN 81: B1_11 leaf91 Z_2 root=3 ATTACK (shard={args.shard}/{args.num_shards}, "
          f"max_polar_depth={args.max_polar_depth}, workers={workers}) ===", flush=True)

    cpp_bin = Path(f"/tmp/amortized_macaulay_g81_{os.getpid()}")
    subprocess.run(
        ["g++", "-O3", "-march=native", "-fopenmp", str(_HERE / "amortized_macaulay_fast.cpp"), "-o", str(cpp_bin)],
        check=True,
    )

    with gzip.open(_HERE / "astra_gen44_inject.json.gz", "rt", encoding="utf-8") as fp:
        inj_data = json.load(fp)

    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()

    # Build B1_11 leaf91 (e=1, Z_3=1, Z_6=4) + Astra 8 signed polys -> Z_2 root=3 -> Z_14(1)
    Path("gen35").mkdir(exist_ok=True)
    patterns = bc.audited_profiles()
    env1 = spois.build_cell_root_sound("B1_11", libs)
    root1, tbl1 = env1["root"], env1["tbl"]
    start1, direct1 = env1["origin111"], env1["cb111"]
    value, form = bc.symmetry(1, "label")
    extra = [(h.mapv(direct1, f), h.dot(f, value ^ start1)) for f in env1["a14_forms"]]
    extra.append((h.mapv(direct1, form), h.dot(form, start1)))
    st = s9.run_branch_cascade(lib9, root1["_buf"], root1["_quad_ids"], root1["_cub_ids"], root1["_lin_pivs"],
                               extra, tbl1, max_xl_rounds=25, verify_subst=True)
    act = sorted(set(range(111)) - st["_lin_pivs"].keys())
    _, _, y, dx = s60.build_affine_tt_basis(env1["o_tt_111"], env1["b_tt_111"], st["_lin_pivs"], act)
    _, _, common, _ = bc.conditions(start1 ^ h.xor_selected(direct1, y), [h.xor_selected(direct1, v) for v in dx], act, patterns)
    known = [s9.row_to_pset(st["_buf"], idx, tbl1) for idx in st["_quad_ids"]]
    sr_r1, _ = s60.inject_psets_into_s9(st, [common[i] for i in bc.rank_basis(common, known)], lib9, tbl1)

    tw1 = engine.extract_full_tower(sr_r1, tbl1, lib_fast, verify_zt=True)
    lf1 = next(l for l in reversed(tw1["levels"]) if l["q_mons"] and l["z_dim"])
    sr_z3 = s9.run_branch_cascade(lib9, sr_r1["_buf"], sr_r1["_quad_ids"], sr_r1["_cub_ids"], sr_r1["_lin_pivs"],
                                  engine.point_to_extra_lin_eqs(1, lf1["z_dim"], lf1["P_proj"], tw1["f_act"]),
                                  tbl1, max_xl_rounds=25, verify_subst=False)
    tw2 = engine.extract_full_tower(sr_z3, tbl1, lib_fast, verify_zt=True)
    lf2 = next(l for l in reversed(tw2["levels"]) if l["q_mons"] and l["z_dim"])
    sr_leaf91 = s9.run_branch_cascade(lib9, sr_z3["_buf"], sr_z3["_quad_ids"], sr_z3["_cub_ids"], sr_z3["_lin_pivs"],
                                      engine.point_to_extra_lin_eqs(4, lf2["z_dim"], lf2["P_proj"], tw2["f_act"]),
                                      tbl1, max_xl_rounds=25, verify_subst=False)

    ps_b1 = load_psets(inj_data["B1_e1_Z3_1_Z6_4"]["reference_plus_new"])
    sr_b1, chg_b1 = s60.inject_psets_into_s9(sr_leaf91, ps_b1, lib9, tbl1)
    print(f"  [B1_11 leaf91 + Astra 8 polys] chg={chg_b1} -> sig={ssig.state_sig(sr_b1)}", flush=True)

    _, bt_z2 = g44.pick_best_branching_subtower(sr_b1, tbl1, lib_fast)
    assert bt_z2 and 3 in bt_z2["roots"], f"Expected Z_2 root=3, got {bt_z2}"
    eqs2 = engine.point_to_extra_lin_eqs(3, bt_z2["z_dim"], bt_z2["P_proj"], bt_z2["f_act"])
    sr_r3 = s9.run_branch_cascade(lib9, sr_b1["_buf"], sr_b1["_quad_ids"], sr_b1["_cub_ids"], sr_b1["_lin_pivs"],
                                  eqs2, tbl1, max_xl_rounds=80, verify_subst=False)
    tw14 = engine.extract_full_tower(sr_r3, tbl1, lib_fast, verify_zt=True)
    lf14 = next(l for l in reversed(tw14["levels"]) if l["q_mons"] and l["z_dim"])
    assert lf14["z_dim"] == 14 and len(lf14["q_mons"]) == 1, f"Expected Z_14(1), got {lf14}"
    print(f"  [B1_11 Z_2 root=3] sig={ssig.state_sig(sr_r3)} | Z_14(q=1) verified!", flush=True)

    q_mons_int = [
        sum(1 << v for v in mon) if isinstance(mon, (tuple, list, set, frozenset)) else int(mon)
        for mon in lf14["q_mons"][0]
    ]
    slices = g60.symplectic_hyperbolic_slices_z14(q_mons_int, z_dim=14)

    # Select this shard's slices
    my_slices = [s for idx, s in enumerate(slices) if idx % args.num_shards == args.shard][:args.max_slices]
    print(f"  [Shard {args.shard}/{args.num_shards}] Assigned {len(my_slices)} slices: {[s[0] for s in my_slices]}", flush=True)

    P_proj = lf14["P_proj"]
    f_act14 = tw14["f_act"]

    results = []
    n_closed = 0
    for a_val, eqs_z in my_slices:
        if time.perf_counter() > deadline:
            print(f"  [DEADLINE] Stopping before slice a_val={a_val}", flush=True)
            break
        t_sl = time.perf_counter()
        eqs_111 = []
        for mz, rhs in eqs_z:
            m111 = 0
            tmp = mz
            while tmp:
                lb = tmp & -tmp
                row_i = lb.bit_length() - 1
                tmp ^= lb
                prow = P_proj[row_i]
                for j, v in enumerate(f_act14):
                    if int(prow[j]) & 1:
                        m111 ^= (1 << v)
            eqs_111.append((m111, rhs))

        sr_sl = s9.run_branch_cascade(
            lib9, sr_r3["_buf"], sr_r3["_quad_ids"], sr_r3["_cub_ids"], sr_r3["_lin_pivs"],
            eqs_111, tbl1, max_xl_rounds=80, verify_subst=False
        )
        if sr_sl["closed_unsat"]:
            dt_sl = round(time.perf_counter() - t_sl, 2)
            n_closed += 1
            results.append({"a_val": int(a_val), "closed_unsat": True, "reason": "SLICE_DIRECT_UNSAT", "time_s": dt_sl})
            print(f"*** [Slice a_val={a_val}] CLOSED DIRECT UNSAT in {dt_sl}s ***", flush=True)
        else:
            sig_sl = ssig.state_sig(sr_sl)
            print(f"\n--- [Slice a_val={a_val}] sig={sig_sl} ---", flush=True)
            res = polar_linearize_and_close(
                f"b1r3_a{a_val}", sr_sl, env1, libs, lib_fast, cpp_bin, workers, deadline,
                polar_depth=0, max_polar_depth=args.max_polar_depth
            )
            dt_sl = round(time.perf_counter() - t_sl, 2)
            closed = bool(res.get("closed_unsat"))
            if closed:
                n_closed += 1
            results.append({"a_val": int(a_val), "closed_unsat": closed, "sig": sig_sl, "time_s": dt_sl, "result": res})
            print(f"=== [Slice a_val={a_val} DONE in {dt_sl}s]: closed={closed}, reason={res.get('reason')} ===", flush=True)

        out = {
            "shard": args.shard,
            "num_shards": args.num_shards,
            "closed_slices": n_closed,
            "attempted_slices": len(results),
            "assigned_slices": len(my_slices),
            "all_closed": (n_closed == len(my_slices)),
            "results": results,
            "total_s": round(time.perf_counter() - t0, 2),
        }
        Path(args.out).write_text(json.dumps(out, indent=2), encoding="utf-8")

    print(f"\n=== GEN 81 SHARD {args.shard} SUMMARY: closed={n_closed}/{len(results)} (assigned {len(my_slices)}), "
          f"total_s={round(time.perf_counter()-t0, 2)}s ===", flush=True)


if __name__ == "__main__":
    main()
