#!/usr/bin/env python3
"""
SOLVE_B111_S11_QUAD62_CLOSER.py

Track 2: Fast benchmark of algebraic & SAT leaf closers on B1_11, e=1, S11_E0_0 + DIG16
at k_fix = 16, 18, 20 (8 random W_ess MinRank branches per k_fix).

Motivation:
  In Run 46198099715, at k_fix = 18..20, XL3 already shattered all cubics to c = 0,
  leaving 270..467 pure quadratics in dim = 62 variables (massively overdetermined).

For each branch (8 per k_fix in [16, 18, 20]):
  1. Run s9 XL3 cascade (verify_subst=True) -> record (closed_xl3, dim, quads, cubs).
  2. If OPEN and dim <= 75:
     - Closer A: Step 64A Iterative Deep IR6 MAC_D3 <-> s9 (s64a.run_mac_on_substate,
       built-in Zero-Trust planted-solution audit; optional MAC_D4 if --do-d4).
     - Closer B: CaDiCaL195 (pysat) encoding of the pure-quadratic subsystem (with 10s
       interrupt timeout + 1-trial planted-solution SAT sanity check on the encoder).
  3. Reports exact closure rates (x/8) and avg time/branch for XL3, MAC_D3, and CaDiCaL
     at k_fix = 16, 18, 20.
"""

import argparse
import json
import random
import sys
import threading
import time
from pathlib import Path

from pysat.solvers import Solver

WORK_DIR = Path(__file__).resolve().parent
TORRE_INJ_DIR = WORK_DIR / "b111_torre_inj"
sys.path.insert(0, str(WORK_DIR))

import SOLVE_STEP9_8BRANCH_CUBIC_DROP as s9
import SOLVE_STEP45A_B000_PARALLEL_CLOSER as s45a
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_STEP64A_AC180_MAC3_FUSION as s64a
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import SOLVE_B111_TORRE_2ADICA as storre


def encode_and_solve_quads_cadical(q_psets, f_act, timeout_s=10.0, plant_x=None):
    """
    Encode pure-quadratic GF(2) system q_psets (in active vars f_act) into CNF for CaDiCaL195.
    If plant_x is provided (dict v -> 0/1), flips each equation's constant so plant_x is a model
    (Zero-Trust encoder sanity check: MUST return SAT!).
    Returns (status_str, elapsed_s, n_vars, n_clauses).
    """
    t0 = time.perf_counter()
    var_id = {v: i + 1 for i, v in enumerate(f_act)}
    next_var = len(f_act) + 1
    pair_var = {}
    clauses = []

    def get_pair(a, b):
        nonlocal next_var
        if a > b:
            a, b = b, a
        key = (a, b)
        if key not in pair_var:
            y = next_var
            next_var += 1
            pair_var[key] = y
            va, vb = var_id[a], var_id[b]
            clauses.append([-y, va])
            clauses.append([-y, vb])
            clauses.append([y, -va, -vb])
        return pair_var[key]

    def add_xor_eq(lits, rhs):
        """Encode XOR(lits) == rhs (rhs in {0, 1}) using Tseitin 3-XOR decomposition."""
        nonlocal next_var
        if not lits:
            if rhs:
                clauses.append([])  # immediate 1 = 0
            return
        if len(lits) == 1:
            clauses.append([lits[0] if rhs else -lits[0]])
            return
        if len(lits) == 2:
            a, b = lits
            if rhs:
                clauses.append([a, b])
                clauses.append([-a, -b])
            else:
                clauses.append([a, -b])
                clauses.append([-a, b])
            return
        # Chain 3-XORs: t = a ^ b (4 clauses), then reduce list
        cur = list(lits)
        while len(cur) > 3:
            a, b = cur.pop(), cur.pop()
            t = next_var
            next_var += 1
            # t == a ^ b
            clauses.append([-t, a, b])
            clauses.append([-t, -a, -b])
            clauses.append([t, -a, b])
            clauses.append([t, a, -b])
            cur.append(t)
        a, b, c = cur
        if rhs:
            # a ^ b ^ c == 1 (odd number of true)
            clauses.append([a, b, c])
            clauses.append([a, -b, -c])
            clauses.append([-a, b, -c])
            clauses.append([-a, -b, c])
        else:
            # a ^ b ^ c == 0 (even number of true)
            clauses.append([-a, -b, -c])
            clauses.append([-a, b, c])
            clauses.append([a, -b, c])
            clauses.append([a, b, -c])

    for ps in q_psets:
        c0 = 0
        lits = []
        val_plant = 0
        for m in ps:
            if m == 0:
                c0 ^= 1
                val_plant ^= 1
            else:
                bc = m.bit_count()
                if bc == 1:
                    v = m.bit_length() - 1
                    lits.append(var_id[v])
                    if plant_x is not None:
                        val_plant ^= plant_x[v]
                elif bc == 2:
                    lb = m & -m
                    a = lb.bit_length() - 1
                    b = (m ^ lb).bit_length() - 1
                    lits.append(get_pair(a, b))
                    if plant_x is not None:
                        val_plant ^= (plant_x[a] & plant_x[b])
                else:
                    raise ValueError(f"Non-quadratic monomial deg={bc} in pure-quad encoder")
        if plant_x is not None and val_plant:
            c0 ^= 1
        # Equation is c0 ^ XOR(lits) == 0  <=>  XOR(lits) == c0
        add_xor_eq(lits, c0)

    n_vars_cnf = next_var - 1
    n_clauses_cnf = len(clauses)
    with Solver(name="cadical195", bootstrap_with=clauses) as solver:
        timer = threading.Timer(timeout_s, solver.interrupt)
        timer.start()
        try:
            res = solver.solve_limited(expect_interrupt=True)
        finally:
            timer.cancel()

    dt = time.perf_counter() - t0
    if res is False:
        return "UNSAT", round(dt, 3), n_vars_cnf, n_clauses_cnf
    elif res is True:
        return "SAT", round(dt, 3), n_vars_cnf, n_clauses_cnf
    else:
        return "TIMEOUT", round(dt, 3), n_vars_cnf, n_clauses_cnf


def main():
    t0 = time.perf_counter()
    ap = argparse.ArgumentParser()
    ap.add_argument("--kfixes", type=str, default="20,18,16", help="Comma-separated k_fix values to test")
    ap.add_argument("--n-branches", type=int, default=8, help="Random W_ess branches per k_fix")
    ap.add_argument("--sat-timeout", type=float, default=10.0, help="CaDiCaL timeout per branch (seconds)")
    ap.add_argument("--max-mac-dim", type=int, default=66, help="Max dim for MAC_D3 Closer A (skip if dim > max_mac_dim)")
    ap.add_argument("--do-d4", action="store_true", help="Also allow targeted MAC_D4 in Closer A")
    ap.add_argument("--out", type=str, required=True, help="Output JSON path")
    args = ap.parse_args()

    kfix_list = [int(x.strip()) for x in args.kfixes.split(",") if x.strip()]
    print(
        f"==================== B1_11 e=1 S11_E0_0 + DIG16: 62-VAR PURE-QUAD CLOSER BENCH "
        f"(k_fix={kfix_list}, {args.n_branches} branches each) ====================",
        flush=True,
    )

    libs = spois.compile_c_libs()
    lib_diag, lib9, lib_cg, lib_sh, lib_ac, lib_d4, lib63 = libs
    lib_exp = ssig.compile_compact_expander()

    env = spois.build_cell_root_sound("B1_11", libs)
    tbl = env["tbl"]
    sr_base, sr_pkg5 = storre.build_pkg5_sig_post_ac180("S11_E0_0", env, libs, lib_exp)

    f_act_base = sorted(i for i in range(111) if i not in sr_base["_lin_pivs"])
    f_act_base_set = set(f_act_base)
    ps_univ, _, _ = storre.load_digito_psets(TORRE_INJ_DIR / "inj_b111_e1_digito_universal.json", f_act_base_set)
    ps_dig, _, _ = storre.load_digito_psets(TORRE_INJ_DIR / "inj_b111_e1_s11_e0+0_digito.json", f_act_base_set)
    sr_s11, _ = s60c.inject_psets_into_s9(sr_pkg5, ps_dig + ps_univ, lib9, tbl)
    print(f"  [S11_E0_0 + DIG16] Ready in {time.perf_counter()-t0:.1f}s: {ssig.state_sig(sr_s11)}", flush=True)

    info = s45a.extract_minrank_basis_for_state("S11_QUAD62", sr_s11, lib9, lib_sh, tbl, rng_seed=16200)
    print(f"  [W_ess] status={info.get('status')}, nW={info.get('nW')}, low_bas_dim={info.get('low_bas_dim')}", flush=True)

    all_summaries = {}
    sat_zt_checked = False

    for k_fix in kfix_list:
        print(f"\n==================== TESTING k_fix = {k_fix} ({args.n_branches} random branches) ====================", flush=True)
        fix_forms = s45a.build_fix_and_rescue_forms(info, k_fix)[0]
        rng = random.Random(62000 + k_fix * 101)
        branches = []

        n_xl3_closed = 0
        n_mac_closed = 0
        n_sat_closed = 0
        n_any_closed = 0

        for b_idx in range(args.n_branches):
            br_bits = rng.getrandbits(k_fix)
            ex = [(fix_forms[j], (br_bits >> j) & 1) for j in range(k_fix)]

            print(f"  [k={k_fix} #{b_idx}] Running XL3 (bits={hex(br_bits)})...", flush=True)
            t_xl = time.perf_counter()
            sub = s9.run_branch_cascade(
                lib9, sr_s11["_buf"], sr_s11["_quad_ids"], sr_s11["_cub_ids"], sr_s11["_lin_pivs"],
                ex, tbl, max_xl_rounds=25, verify_subst=True
            )
            dt_xl = round(time.perf_counter() - t_xl, 3)

            if sub["closed_unsat"]:
                n_xl3_closed += 1
                n_mac_closed += 1
                n_sat_closed += 1
                n_any_closed += 1
                rec = {
                    "b_idx": b_idx, "bits_hex": hex(br_bits),
                    "xl3_closed": True, "xl3_s": dt_xl,
                    "dim": 0, "quads": 0, "cubs": 0,
                    "mac_status": "XL3_CLOSED", "mac_s": 0.0,
                    "sat_status": "XL3_CLOSED", "sat_s": 0.0,
                    "closed_any": True,
                }
                print(f"  [k={k_fix} #{b_idx}] XL3 CLOSED ({dt_xl}s)", flush=True)
                branches.append(rec)
                continue

            dim = 111 - len(sub["_lin_pivs"])
            n_q = len(sub["_quad_ids"])
            n_c = len(sub["_cub_ids"])
            print(f"  [k={k_fix} #{b_idx}] XL3=OPEN(dim={dim}, q={n_q}, c={n_c}, {dt_xl}s)", flush=True)
            rec = {
                "b_idx": b_idx, "bits_hex": hex(br_bits),
                "xl3_closed": False, "xl3_s": dt_xl,
                "dim": dim, "quads": n_q, "cubs": n_c,
                "mac_status": f"SKIPPED_DIM_GT_{args.max_mac_dim}", "mac_s": 0.0, "mac_trace": "",
                "sat_status": "SKIPPED_DIM_GT_75", "sat_s": 0.0,
                "closed_any": False,
            }

            mac_closed = False
            sat_closed = False

            # Closer A FIRST: Bounded Step 64A Iterative MAC_D3 <-> s9 (dim <= max_mac_dim, built-in planted ZT!)
            if dim <= args.max_mac_dim:
                print(f"    [Closer A MAC_D3] running (dim={dim}, q={n_q}, c={n_c}, max_outer=2, max_ir=2)...", flush=True)
                t_m = time.perf_counter()
                mac_st, mac_tr = s64a.run_mac_on_substate(
                    sub, tbl, lib9, lib63,
                    max_outer=2, max_ir=2, do_d4=args.do_d4, d4_k=8, d4_max_pivs=40000,
                    tag=f"k{k_fix}_b{b_idx}",
                )
                dt_m = round(time.perf_counter() - t_m, 3)
                mac_closed = ("1EQ0" in mac_st) or ("CLOSED" in mac_st) or ("UNSAT" in mac_st)
                rec["mac_status"] = mac_st
                rec["mac_s"] = dt_m
                rec["mac_trace"] = mac_tr
                print(f"    [Closer A MAC_D3] -> {mac_st} ({dt_m}s) {mac_tr}", flush=True)

            # Closer B (CaDiCaL195) ONLY if MAC_D3 did NOT already close it, capped to sparsest <=80 quads & <=4000 total terms!
            if mac_closed:
                rec["sat_status"] = "SKIPPED_MAC_CLOSED"
            elif dim <= 75:
                f_act = sorted(i for i in range(111) if i not in sub["_lin_pivs"])
                q_psets_all = sorted((s9.row_to_pset(sub["_buf"], qr, tbl) for qr in sub["_quad_ids"]), key=len)
                q_sparse = []
                tot_mons = 0
                for ps in q_psets_all:
                    if len(q_sparse) >= 80 or tot_mons + len(ps) > 4000:
                        break
                    q_sparse.append(ps)
                    tot_mons += len(ps)
                if not q_sparse:
                    rec["sat_status"] = "SKIPPED_DENSE"
                    print(f"    [Closer B CaDiCaL] skipped (sparsest quad has {len(q_psets_all[0]) if q_psets_all else 0} mons > 4000)", flush=True)
                else:
                    if not sat_zt_checked:
                        plant_x = {v: rng.getrandbits(1) for v in f_act}
                        zt_st, zt_dt, _, _ = encode_and_solve_quads_cadical(q_sparse, f_act, timeout_s=5.0, plant_x=plant_x)
                        assert zt_st == "SAT", f"CRITICAL: CaDiCaL planted-solution sanity check failed ({zt_st})!"
                        print(f"    [SAT ZT] Planted-solution check on {len(q_sparse)} sparse quads ({tot_mons} mons) / {dim} vars: {zt_st} ({zt_dt}s)", flush=True)
                        sat_zt_checked = True
                    print(f"    [Closer B CaDiCaL] solving {len(q_sparse)}/{len(q_psets_all)} sparsest quads ({tot_mons} mons, timeout={args.sat_timeout}s)...", flush=True)
                    sat_st, dt_s, cnf_v, cnf_c = encode_and_solve_quads_cadical(q_sparse, f_act, timeout_s=args.sat_timeout)
                    sat_closed = (sat_st == "UNSAT")
                    rec["sat_status"] = sat_st
                    rec["sat_s"] = dt_s
                    rec["sat_cnf"] = {"vars": cnf_v, "clauses": cnf_c, "quads_used": len(q_sparse), "mons_used": tot_mons}
                    print(f"    [Closer B CaDiCaL] -> {sat_st} ({dt_s}s, cnf={cnf_v}v/{cnf_c}c)", flush=True)

            if mac_closed:
                n_mac_closed += 1
            if sat_closed:
                n_sat_closed += 1
            if mac_closed or sat_closed:
                n_any_closed += 1
                rec["closed_any"] = True

            branches.append(rec)

        avg_xl = round(sum(b["xl3_s"] for b in branches) / len(branches), 3)
        avg_mac = round(sum(b["xl3_s"] + b["mac_s"] for b in branches) / len(branches), 3)
        avg_sat = round(sum(b["xl3_s"] + b["sat_s"] for b in branches) / len(branches), 3)
        all_summaries[str(k_fix)] = {
            "k_fix": k_fix,
            "n_branches": len(branches),
            "xl3_closed": n_xl3_closed,
            "mac_d3_closed": n_mac_closed,
            "cadical_closed": n_sat_closed,
            "any_closed": n_any_closed,
            "avg_xl3_s": avg_xl,
            "avg_xl3_plus_mac_s": avg_mac,
            "avg_xl3_plus_sat_s": avg_sat,
            "branches": branches,
        }
        print(
            f"  ==> SUMMARY k_fix={k_fix}: XL3={n_xl3_closed}/{len(branches)}, "
            f"MAC_D3={n_mac_closed}/{len(branches)} (avg {avg_mac}s), "
            f"CaDiCaL={n_sat_closed}/{len(branches)} (avg {avg_sat}s), "
            f"ANY={n_any_closed}/{len(branches)}",
            flush=True,
        )
        # Checkpoint partial JSON after every k_fix completes
        Path(args.out).write_text(json.dumps({
            "cell": "B1_11", "rep": 1, "branch": "S11_E0_0 + DIG16",
            "s11_state": ssig.state_sig(sr_s11),
            "sat_timeout_s": args.sat_timeout,
            "max_mac_dim": args.max_mac_dim,
            "do_d4": args.do_d4,
            "results_by_kfix": all_summaries,
            "total_s": round(time.perf_counter() - t0, 2),
        }, indent=2) + "\n", encoding="utf-8")

    out = {
        "cell": "B1_11", "rep": 1, "branch": "S11_E0_0 + DIG16",
        "s11_state": ssig.state_sig(sr_s11),
        "sat_timeout_s": args.sat_timeout,
        "do_d4": args.do_d4,
        "results_by_kfix": all_summaries,
        "total_s": round(time.perf_counter() - t0, 2),
    }
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved Quad62 closer report to {args.out} in {out['total_s']}s", flush=True)


if __name__ == "__main__":
    main()
