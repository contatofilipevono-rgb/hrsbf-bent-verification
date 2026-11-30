#!/usr/bin/env python3
"""
Sharded C5-free formal closure runner for B0_11 orbits & profiles:
  - gamma+ / gamma- via 8-coset Poisson + AC180 + W_ess minrank sharded closure (e=27, e=59)
  - alpha_union via (0xff, 0x55) Poisson + AC180 + W_ess minrank sharded closure (e=22, e=54)
Strictly C5-free (c99=0, force_k=-1), deterministic under PYTHONHASHSEED=0.
"""
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

WORK_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(WORK_DIR))

import SOLVE_STEP45A_B000_PARALLEL_CLOSER as s45a
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_STEP63A_EXACT_AUTOCORR_PARSEVAL_MOD32_64 as s63a
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import SOLVE_B111_S11_DEEP_AND_B011_IB8 as sib8
import SOLVE_B011_CLASS1_DIG16 as sb011d16


def install_pinned_fix_forms(pin_hex_csv: str):
    if not pin_hex_csv:
        return
    pinned = [int(tok.strip(), 16) for tok in pin_hex_csv.split(",") if tok.strip()]
    pin_sha = hashlib.sha256(",".join(hex(f) for f in pinned).encode()).hexdigest()[:16]
    orig_fn = s45a.build_fix_and_rescue_forms

    def _pinned_builder(info, k_fix):
        assert len(pinned) == int(k_fix), f"Pinned len {len(pinned)} != k_fix {k_fix}"
        _, rescue_forms, _ = orig_fn(info, k_fix)
        return list(pinned), rescue_forms, pin_sha

    s45a.build_fix_and_rescue_forms = _pinned_builder
    print(f"  [PINNED FIX_FORMS] k_fix={len(pinned)}, fix_sha256={pin_sha}", flush=True)


def run_gamma_shard(libs, rep: int, profile: str, shard_idx: int, n_shards: int, max_seconds: float, max_kfix: int, force_kfix: int = 0):
    t0 = time.perf_counter()
    lib_diag, lib9, lib_cg, lib_sh, lib_ac, lib_d4, lib63 = libs
    lib_exp = ssig.compile_compact_expander()
    exe_gf2id = sib8.compile_gf2id_exe()

    env = spois.build_cell_root_sound("B0_11", libs)
    tbl = env["tbl"]
    tag = f"B011_e{rep}_{profile}"
    _, sr_g, gmeta = sb011d16.build_b011_gamma8_post_ac180(
        tag, rep, profile, env, libs, lib_exp, exe_gf2id
    )
    sig_g = ssig.state_sig(sr_g)
    print(f"  [{tag} POST-AC180] {sig_g}", flush=True)

    cert = None
    k_fix = None
    verdict = "OPEN"
    if sr_g["closed_unsat"]:
        verdict = "SHARD_FORMALLY_CLOSED_UNSAT_100%"
    else:
        seed = 30030 + rep * 100
        info = s45a.extract_minrank_basis_for_state(tag, sr_g, lib9, lib_sh, tbl, rng_seed=seed)
        if force_kfix > 0:
            k_fix = int(force_kfix)
            print(f"  [{tag}] forced k_fix={k_fix}", flush=True)
        else:
            th = s45a.find_kfix_threshold(tag, sr_g, info, lib9, tbl, rng_seed=seed)
            k_fix = int(th[0]) if th is not None else 8
            print(f"  [{tag}] k_fix={k_fix}, th={th}", flush=True)
        if k_fix <= max_kfix:
            so_s9_path = WORK_DIR / "libspois_s9.so"
            cert_dir = Path(f"cert_b011_e{rep}_{profile.replace('+', 'p').replace('-', 'm')}_s{shard_idx}of{n_shards}")
            cert_dir.mkdir(exist_ok=True)
            workers = min(4, os.cpu_count() or 4)
            cert = s45a.run_parallel_shard(
                tag, rep, sr_g, info, k_fix, shard_idx, n_shards, workers,
                str(so_s9_path), tbl["n_col_words"], time.perf_counter() + max_seconds, cert_dir,
            )
            cert["cell"] = "B0_11"
            if (
                cert.get("branches_checked") == cert.get("total_branches_in_shard")
                and len(cert.get("open_survivors", [])) == 0
            ):
                verdict = "SHARD_FORMALLY_CLOSED_UNSAT_100%"

    payload = {
        "cell": "B0_11",
        "rep": rep,
        "profile": profile,
        "c5_free": True,
        "shard_idx": shard_idx,
        "n_shards": n_shards,
        "post_ac180": sig_g,
        "gamma8_meta": gmeta,
        "k_fix": k_fix,
        "cert": cert,
        "verdict": verdict,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    payload["sha256"] = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    return payload


def run_alpha_union_shard(libs, rep: int, shard_idx: int, n_shards: int, max_seconds: float, max_kfix: int, force_kfix: int = 0):
    t0 = time.perf_counter()
    lib_diag, lib9, lib_cg, lib_sh, lib_ac, lib_d4, lib63 = libs
    env = spois.build_cell_root_sound("B0_11", libs)
    tbl = env["tbl"]
    sr_base = spois.fix_a14_fiber(env, rep, lib9)
    f_act = sorted(i for i in range(111) if i not in sr_base["_lin_pivs"])
    orig_f, basis_f, _, _ = s60c.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_base["_lin_pivs"], f_act)

    seed_base = 30000 + rep * 100
    pois = spois.extract_poisson_joint_ideal(
        orig_f, basis_f, f_act, {(-128, 128), (-128, -128)}, max_deg=3, seed=seed_base + 1
    )
    sr_p2, _ = s60c.inject_psets_into_s9(sr_base, pois["psets_le2"], lib9, tbl)
    sr_p3, _ = s60c.inject_psets_into_s9(sr_p2, pois["psets_deg3"], lib9, tbl)

    f_act3 = sorted(i for i in range(111) if i not in sr_p3["_lin_pivs"])
    orig_f3, basis_f3, _, _ = s60c.build_affine_tt_basis(env["o_tt_111"], env["b_tt_111"], sr_p3["_lin_pivs"], f_act3)
    tag = f"B011_e{rep}_alpha_u"
    out_st = {}
    s63a.run_autocorr_and_parseval_suite(
        orig_f3, basis_f3, f_act3, sr_p3,
        env["all_shifts_u16"], env["all_shifts_py"], env["d8_shifts"], env["struct_set"], env["struct_indices"],
        env["c8_idx_256"], env["z_reps_36"], env["z_reps_py"],
        lib_ac, lib_d4, lib9, tbl, env["coord_subs"],
        tag=tag, seed=seed_base + 2, vq_ctx=None, do_deg4_compare=False, out_states=out_st,
    )
    sr_ac = out_st.get("sub_ac", sr_p3)
    ac_sig = ssig.state_sig(sr_ac)
    print(f"  [{tag} POST-AC180] {ac_sig}", flush=True)

    cert = None
    k_fix = None
    verdict = "OPEN"
    if sr_ac["closed_unsat"]:
        verdict = "SHARD_FORMALLY_CLOSED_UNSAT_100%"
    else:
        info = s45a.extract_minrank_basis_for_state(tag, sr_ac, lib9, lib_sh, tbl, rng_seed=seed_base + 3)
        if force_kfix > 0:
            k_fix = int(force_kfix)
            print(f"  [{tag}] forced k_fix={k_fix}", flush=True)
        else:
            th = s45a.find_kfix_threshold(tag, sr_ac, info, lib9, tbl, rng_seed=seed_base + 3)
            k_fix = int(th[0]) if th is not None else 10
            print(f"  [{tag}] k_fix={k_fix}, th={th}", flush=True)
        if k_fix <= max_kfix:
            so_s9_path = WORK_DIR / "libspois_s9.so"
            cert_dir = Path(f"cert_b011_e{rep}_alpha_u_s{shard_idx}of{n_shards}")
            cert_dir.mkdir(exist_ok=True)
            workers = min(4, os.cpu_count() or 4)
            cert = s45a.run_parallel_shard(
                tag, rep, sr_ac, info, k_fix, shard_idx, n_shards, workers,
                str(so_s9_path), tbl["n_col_words"], time.perf_counter() + max_seconds, cert_dir,
            )
            cert["cell"] = "B0_11"
            if (
                cert.get("branches_checked") == cert.get("total_branches_in_shard")
                and len(cert.get("open_survivors", [])) == 0
            ):
                verdict = "SHARD_FORMALLY_CLOSED_UNSAT_100%"

    payload = {
        "cell": "B0_11",
        "rep": rep,
        "profile": "alpha_union",
        "c5_free": True,
        "shard_idx": shard_idx,
        "n_shards": n_shards,
        "poisson_zt": pois["zt_10k"],
        "post_ac180": ac_sig,
        "k_fix": k_fix,
        "cert": cert,
        "verdict": verdict,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    payload["sha256"] = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    return payload


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rep", type=int, required=True)
    ap.add_argument("--profile", choices=["gamma+", "gamma-", "alpha_union"], required=True)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=2)
    ap.add_argument("--max-seconds", type=float, default=2700.0)
    ap.add_argument("--max-kfix", type=int, default=10)
    ap.add_argument("--force-kfix", type=int, default=0)
    ap.add_argument("--pin-fix-forms", type=str, default="")
    ap.add_argument("--out-json", required=True)
    args = ap.parse_args()

    install_pinned_fix_forms(args.pin_fix_forms)
    libs = spois.compile_c_libs()
    if args.profile in ("gamma+", "gamma-"):
        res = run_gamma_shard(libs, args.rep, args.profile, args.shard, args.n_shards, args.max_seconds, args.max_kfix, args.force_kfix)
    else:
        res = run_alpha_union_shard(libs, args.rep, args.shard, args.n_shards, args.max_seconds, args.max_kfix, args.force_kfix)

    Path(args.out_json).write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(f"\n=== WRITTEN TO {args.out_json} (verdict={res['verdict']}) ===", flush=True)


if __name__ == "__main__":
    main()
