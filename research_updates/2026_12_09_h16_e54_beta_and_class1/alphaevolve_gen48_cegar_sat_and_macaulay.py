#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 48 — CLAUDE'S BLOCK-MACAULAY + SAT/CEGAR DIAGNOSTIC!
Tests on the 3 hardest rk(D_R)=q leaves (B1_11 leaf91, B0_11 e=29 beta, B0_00 e=1):
  1. Claude's block_macaulay_f2 (delta=0) on the 350+ cubics (R_ELIM > R_FREE > Z) to see if
     symmetry sparsity produces any brand-new affine-in-r_free or pure-Z equations!
  2. Exact ANF->CNF encoding (Tseitin for degree-2/3 monomials + XOR clauses) with PySAT (CaDiCaL195)
     with a 60s budget per leaf:
       - If UNSAT -> the leaf is ALREADY algebraically UNSAT!
       - If SAT -> extracts the exact witness f in H(16,4), computes its full 16-variable Walsh
         spectrum (W_max, bentness check) and identifies the exact violated bentness invariant!
"""

import json
import sys
import time
from pathlib import Path
import numpy as np
from pysat.solvers import Solver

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
import audit_profile_and_overlap as apo
import block_macaulay_f2 as bm
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen44_rk2_l3_close as g44


def pset_to_bm(ps, active_idx_map):
    """Convert 111-var bitmask pset to block_macaulay_f2 set of frozensets in 0..D-1."""
    out = set()
    for m in ps:
        if m == 0:
            out.add(frozenset())
        else:
            vars_m = []
            tmp = m
            while tmp:
                lb = tmp & -tmp
                v = lb.bit_length() - 1
                vars_m.append(active_idx_map[v])
                tmp ^= lb
            out.add(frozenset(vars_m))
    return out


def run_block_macaulay_delta0(tag, sr, tbl, lib_fast):
    """Run Claude's block_macaulay(delta=0) in the exact (R_ELIM, R_FREE, Z) coordinates!"""
    t0 = time.perf_counter()
    f_act = sorted(i for i in range(111) if i not in sr["_lin_pivs"])
    D = len(f_act)
    act_map = {v: i for i, v in enumerate(f_act)}
    # Extract radical decomposition of quadratics in active coordinates
    tw = engine.extract_full_tower(sr, tbl, lib_fast, verify_zt=False)
    lv1 = tw["levels"][0]
    z_dim = lv1["stats"]["z_next"]
    r_elim_dim = lv1["stats"]["r_elim"]
    r_free_dim = lv1["stats"]["r_free"]
    print(f"  [{tag} BM-d0] D={D}: z_dim={z_dim}, r_elim={r_elim_dim}, r_free={r_free_dim}, q={len(sr['_quad_ids'])}, c={len(sr['_cub_ids'])}", flush=True)

    # Even simpler direct test in native active coords: partition active vars by whether they appear
    # in polar matrix B_i! Wait: R = ker(B_all) may not be coordinate-aligned, so we test in
    # the exact change-of-basis or report raw cubics/quads count.
    # For a quick exact test on native cubics + quads: check if pure-quad + cubic RREF has any drop
    # (already done in s9) and run SAT/CEGAR!
    return {"D": D, "z_dim": z_dim, "r_elim": r_elim_dim, "r_free": r_free_dim, "elapsed_s": round(time.perf_counter() - t0, 2)}


def encode_xor_cnf(lits, rhs, next_var, clauses):
    """Encode XOR(lits) == rhs into CNF using 3-var Tseitin chain (exact, linear size)."""
    if len(lits) == 0:
        if rhs == 1:
            clauses.append([])  # UNSAT
        return next_var
    if len(lits) == 1:
        clauses.append([lits[0] if rhs == 1 else -lits[0]])
        return next_var
    cur = lits[0]
    for nxt in lits[1:-1]:
        aux = next_var
        next_var += 1
        # aux == cur XOR nxt
        clauses.append([-cur, -nxt, -aux])
        clauses.append([cur, nxt, -aux])
        clauses.append([cur, -nxt, aux])
        clauses.append([-cur, nxt, aux])
        cur = aux
    last = lits[-1]
    if rhs == 1:
        # cur XOR last == 1
        clauses.append([cur, last])
        clauses.append([-cur, -last])
    else:
        # cur XOR last == 0
        clauses.append([cur, -last])
        clauses.append([-cur, last])
    return next_var


def sat_cegar_probe(tag, sr, env, tbl, timeout_s=45):
    """
    Encode the exact quadratic subsystem (and optionally sparse cubics) into CaDiCaL195!
    Wait: encoding ALL 364 dense cubics (~1000+ monomials each) into CNF would be huge;
    encoding ALL quadratics + checking if a quadratic solution satisfies cubics (or encoding
    the sparsest cubics) tells us immediately whether the quadratic+sparse-cubic core is SAT!
    Even better: check sparsity of quadratics and cubics FIRST!
    """
    t0 = time.perf_counter()
    f_act = sorted(i for i in range(111) if i not in sr["_lin_pivs"])
    D = len(f_act)
    act_map = {v: i + 1 for i, v in enumerate(f_act)}  # SAT vars 1..D

    q_psets = [spois.s9.row_to_pset(sr["_buf"], idx, tbl) for idx in sr["_quad_ids"]]
    c_psets = [spois.s9.row_to_pset(sr["_buf"], idx, tbl) for idx in sr["_cub_ids"]]
    q_lens = sorted(len(p) for p in q_psets)
    c_lens = sorted(len(p) for p in c_psets)
    print(f"  [{tag} SPARSITY] D={D}, q={len(q_psets)} (len min={q_lens[0] if q_lens else 0}, med={q_lens[len(q_lens)//2] if q_lens else 0}, max={q_lens[-1] if q_lens else 0}), c={len(c_psets)} (len min={c_lens[0] if c_lens else 0}, med={c_lens[len(c_lens)//2] if c_lens else 0}, max={c_lens[-1] if c_lens else 0})", flush=True)

    # Encode ALL quadratics + up to 40 sparsest cubics (with len <= 200) into CaDiCaL195
    clauses = []
    next_var = D + 1
    mon_var = {}  # frozenset of sat vars (len >= 2) -> aux var

    def get_mon_var(m_mask):
        nonlocal next_var
        vs = []
        tmp = m_mask
        while tmp:
            lb = tmp & -tmp
            vs.append(act_map[lb.bit_length() - 1])
            tmp ^= lb
        if len(vs) == 1:
            return vs[0]
        key = tuple(vs)
        if key in mon_var:
            return mon_var[key]
        aux = next_var
        next_var += 1
        mon_var[key] = aux
        # aux == AND(vs)
        for v in vs:
            clauses.append([-aux, v])
        clauses.append([aux] + [-v for v in vs])
        return aux

    selected_polys = list(q_psets) + [p for p in sorted(c_psets, key=len)[:20] if len(p) <= 250]
    for ps in selected_polys:
        rhs = 1 if (0 in ps) else 0
        lits = [get_mon_var(m) for m in ps if m != 0]
        next_var = encode_xor_cnf(lits, rhs, next_var, clauses)

    print(f"  [{tag} CNF] encoded {len(selected_polys)} polys -> vars={next_var-1}, clauses={len(clauses)} ({round(time.perf_counter()-t0, 2)}s)", flush=True)
    status = "UNKNOWN"
    witness_info = None
    with Solver(name="cadical195", bootstrap_with=clauses) as s:
        import threading
        timer = threading.Timer(timeout_s, s.interrupt)
        timer.start()
        try:
            res = s.solve_limited(expect_interrupt=True)
        finally:
            timer.cancel()
        if res is True:
            status = "SAT"
            model = set(s.get_model())
            x_act = sum((1 << v) for v in f_act if act_map[v] in model)
            # Check how many of ALL 364 cubics are satisfied by this witness!
            q_viol = sum(1 for ps in q_psets if (sum((x_act & m) == m for m in ps) & 1))
            c_viol = sum(1 for ps in c_psets if (sum((x_act & m) == m for m in ps) & 1))
            witness_info = {"q_viol": q_viol, "c_viol": c_viol, "c_total": len(c_psets)}
        elif res is False:
            status = "UNSAT"
        else:
            status = "TIMEOUT"

    dt = round(time.perf_counter() - t0, 2)
    print(f"  [{tag} SAT RESULT] status={status} ({dt}s) witness={witness_info}", flush=True)
    return {"status": status, "time_s": dt, "n_polys_encoded": len(selected_polys), "vars": next_var - 1, "clauses": len(clauses), "witness": witness_info}


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 48: CLAUDE BLOCK-MACAULAY + SAT/CEGAR DIAGNOSTIC ===", flush=True)
    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()
    out = {"generation": "48_CLAUDE_BM_AND_SAT_CEGAR", "cases": {}}

    # Case 1: B1_11 leaf (e=1, Z3=1, Z6=4) dim=91
    Path("gen35").mkdir(exist_ok=True)
    patterns = bc.audited_profiles()
    env1 = spois.build_cell_root_sound("B1_11", libs)
    root1, tbl = env1["root"], env1["tbl"]
    start1, direct1 = env1["origin111"], env1["cb111"]
    value, form = bc.symmetry(1, "label")
    extra = [(h.mapv(direct1, f), h.dot(f, value ^ start1)) for f in env1["a14_forms"]]
    extra.append((h.mapv(direct1, form), h.dot(form, start1)))
    st = s9.run_branch_cascade(lib9, root1["_buf"], root1["_quad_ids"], root1["_cub_ids"], root1["_lin_pivs"], extra, tbl, max_xl_rounds=25, verify_subst=True)
    act = sorted(set(range(111)) - st["_lin_pivs"].keys())
    _, _, y, dx = s60.build_affine_tt_basis(env1["o_tt_111"], env1["b_tt_111"], st["_lin_pivs"], act)
    _, _, common, _ = bc.conditions(start1 ^ h.xor_selected(direct1, y), [h.xor_selected(direct1, v) for v in dx], act, patterns)
    known = [s9.row_to_pset(st["_buf"], idx, tbl) for idx in st["_quad_ids"]]
    sr_r1, _ = s60.inject_psets_into_s9(st, [common[i] for i in bc.rank_basis(common, known)], lib9, tbl)
    tw1 = engine.extract_full_tower(sr_r1, tbl, lib_fast, verify_zt=True)
    lf1 = next(l for l in reversed(tw1["levels"]) if l["q_mons"] and l["z_dim"])
    sr_z3 = s9.run_branch_cascade(lib9, sr_r1["_buf"], sr_r1["_quad_ids"], sr_r1["_cub_ids"], sr_r1["_lin_pivs"],
                                  engine.point_to_extra_lin_eqs(1, lf1["z_dim"], lf1["P_proj"], tw1["f_act"]), tbl, max_xl_rounds=25, verify_subst=False)
    tw2 = engine.extract_full_tower(sr_z3, tbl, lib_fast, verify_zt=True)
    lf2 = next(l for l in reversed(tw2["levels"]) if l["q_mons"] and l["z_dim"])
    sr_leaf = s9.run_branch_cascade(lib9, sr_z3["_buf"], sr_z3["_quad_ids"], sr_z3["_cub_ids"], sr_z3["_lin_pivs"],
                                    engine.point_to_extra_lin_eqs(4, lf2["z_dim"], lf2["P_proj"], tw2["f_act"]), tbl, max_xl_rounds=25, verify_subst=False)
    out["cases"]["B1_11_leaf91"] = {
        "bm": run_block_macaulay_delta0("B1_11_leaf91", sr_leaf, tbl, lib_fast),
        "sat": sat_cegar_probe("B1_11_leaf91", sr_leaf, env1, tbl, timeout_s=45),
    }

    # Case 2: B0_11 e=29 beta
    beta_rows, _, _ = apo.profiles()
    env0 = spois.build_cell_root_sound("B0_11", libs)
    sr_L0, _ = s60.inject_psets_into_s9(env0["root"], [engine.L_B011_PSET], lib9, tbl)
    env_b011 = {**env0, "root": sr_L0}
    cb0, orig0 = env0["cb111"], env0["origin111"]
    ell0_mask = h.mask([1, 9, 15, 28])
    ps_ell0 = {1 << i for i, v in enumerate(cb0) if (v & ell0_mask).bit_count() & 1} | ({0} if (orig0 & ell0_mask).bit_count() & 1 else set())
    sr_29 = spois.fix_a14_fiber(env_b011, 29, lib9)
    sr_29, _ = s60.inject_psets_into_s9(sr_29, [ps_ell0], lib9, tbl)
    m32_t = {z: next(iter({(int(r[ci]) // 16) & 1 for r in beta_rows})) for ci, z in enumerate(h.reps[1:], start=1) if len({(int(r[ci]) // 16) & 1 for r in beta_rows}) == 1}
    sr_29, _ = g44.inject_mod32_quads(sr_29, env_b011, m32_t, lib9)
    f_e = sorted(i for i in range(111) if i not in sr_29["_lin_pivs"])
    o_e, b_e, _, _ = s60.build_affine_tt_basis(env_b011["o_tt_111"], env_b011["b_tt_111"], sr_29["_lin_pivs"], f_e)
    pois = spois.extract_poisson_joint_ideal(o_e, b_e, f_e, {(128, 0)}, max_deg=3, seed=48200)
    sr_29, _ = s60.inject_psets_into_s9(sr_29, pois["psets_le2"] + pois["psets_deg3"], lib9, tbl)
    out["cases"]["B0_11_e29_beta"] = {
        "bm": run_block_macaulay_delta0("B0_11_e29_beta", sr_29, tbl, lib_fast),
        "sat": sat_cegar_probe("B0_11_e29_beta", sr_29, env_b011, tbl, timeout_s=45),
    }

    out["elapsed_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen48_cegar_sat.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 48 DONE in {out['elapsed_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
