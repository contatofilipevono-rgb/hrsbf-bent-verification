#!/usr/bin/env python3
"""
SOLVE_B000_K1_PKG11_XL5_CASCADE.py

Tests pkg11's XL4/XL5 consequence cubics on C5-free B0_00, K=1:
  - e=11 (Tipo-A, dim=99, q=20, c=370): 16 cubics from b000_torre_inj/b000_k1_e11_16cubicas_xl45.json.gz
  - e=3  (Tipo-B, dim=101, q=23, c=370): 12 cubics from b000_torre_inj/b000_k1_e3_12cubicas_xl45.json.gz

For each rep (e=11 and e=3):
  1. Expands all compact y_j cubics into exact s9 psets (reducing y_j mod _lin_pivs) and verifies
     0 mismatches vs eval_compact_y_poly_scalar on 64 random fiber points.
  2. Injects into s9.run_branch_cascade (max_xl_rounds=25, verify_subst=True) and logs
     dim, quads, cubs, closed_unsat BEFORE vs AFTER.
  3. Runs s45a.extract_minrank_basis_for_state + s45a.find_kfix_threshold BEFORE vs AFTER.
  4. Runs a 16-cube 4th-diff (d4 == 0, i.e., deg <= 3) check of W_f(z, z) (36 D8 shifts, bits t=6,7)
     and AC_f(z, z) (35 D8 shifts, bits t=7..10) to identify exact z / bits with deg <= 3 directly!
"""

import argparse
import ctypes
import gzip
import json
import random
import sys
import time
from collections import defaultdict
from pathlib import Path
import numpy as np

WORK_DIR = Path(__file__).resolve().parent
TORRE_B000_DIR = WORK_DIR / "b000_torre_inj"
sys.path.insert(0, str(WORK_DIR))

import SOLVE_STEP9_8BRANCH_CUBIC_DROP as s9
import SOLVE_STEP45A_B000_PARALLEL_CLOSER as s45a
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_B000_K1_WESS_PILOT as pilot
import SOLVE_B111_S11_XL4_PROTO as xl4p
import SOLVE_B000_K1_XL4_33QUARTICS as b000_q33
import SOLVE_B000_K1_XL4_YALIGNED_WESS as yw
import SOLVE_H16_SUPER_QUARTICS_XL4 as sqx


def expand_compact_cubic_to_pset(fmasks_111, poly_terms, lin_pivs):
    """
    Exact algebraic expansion of a degree-<=3 compact y_j polynomial into a 111-var pset
    (in active variables after reducing each y_j modulo lin_pivs).
    Uses (a, b) factoring: sum_{(a,b,c)} y_a y_b y_c = sum_a y_a * (sum_b y_b * XOR_c y_c).
    """
    k_y = len(fmasks_111)
    y_red = [yw.reduce_form_mod_lin_pivs(fm, lin_pivs) for fm in fmasks_111]  # [(mask, const), ...]

    def lin_to_list(mask, const):
        out = [0] if (const & 1) else []
        tmp = mask
        while tmp:
            lb = tmp & -tmp
            out.append(lb)
            tmp ^= lb
        return out

    def xor_into_set(ps, m):
        if m in ps:
            ps.remove(m)
        else:
            ps.add(m)

    # Accumulate constant, linear, quadratic, and factored cubic terms in y_j
    c0 = 0
    lin_y = 0
    quad_by_a = defaultdict(int)  # a -> bitmask of b > a
    cub_by_ab = defaultdict(lambda: [0, 0])  # (a, b) -> [xor_mask_111, xor_const]

    for mono in poly_terms:
        d = len(mono)
        if d == 0:
            c0 ^= 1
        elif d == 1:
            lin_y ^= (1 << mono[0])
        elif d == 2:
            a, b = (mono[0], mono[1]) if mono[0] < mono[1] else (mono[1], mono[0])
            quad_by_a[a] ^= (1 << b)
        elif d == 3:
            a, b, c = sorted(mono)
            ym, yc = y_red[c]
            acc = cub_by_ab[(a, b)]
            acc[0] ^= ym
            acc[1] ^= yc
        else:
            raise ValueError(f"Expected deg <= 3 cubic, got deg {d}")

    ps = set()
    if c0:
        xor_into_set(ps, 0)

    # Linear part
    l_mask, l_const = 0, 0
    for j in range(k_y):
        if (lin_y >> j) & 1:
            l_mask ^= y_red[j][0]
            l_const ^= y_red[j][1]
    for m in lin_to_list(l_mask, l_const):
        xor_into_set(ps, m)

    # Group quadratic + cubic by outer factor a: y_a * Q_a
    all_as = sorted(set(quad_by_a.keys()) | {a for (a, _b) in cub_by_ab.keys()})
    for a in all_as:
        qa = set()
        # Quadratic contribution from (a, b): XOR_b y_b
        bm = quad_by_a.get(a, 0)
        if bm:
            q_mask, q_const = 0, 0
            for b in range(k_y):
                if (bm >> b) & 1:
                    q_mask ^= y_red[b][0]
                    q_const ^= y_red[b][1]
            for m in lin_to_list(q_mask, q_const):
                xor_into_set(qa, m)
        # Cubic contribution from (a, b): y_b * L_{a,b}
        for (a2, b), (lm, lc) in cub_by_ab.items():
            if a2 != a or (lm == 0 and lc == 0):
                continue
            b_list = lin_to_list(y_red[b][0], y_red[b][1])
            l_list = lin_to_list(lm, lc)
            for mb in b_list:
                for ml in l_list:
                    xor_into_set(qa, mb | ml)
        if not qa:
            continue
        a_list = lin_to_list(y_red[a][0], y_red[a][1])
        for ma in a_list:
            for mq in qa:
                xor_into_set(ps, ma | mq)
    return ps


def eval_pset_scalar(ps, x111):
    res = 0
    for m in ps:
        if (x111 & m) == m:
            res ^= 1
    return res


def probe_deg3_w_ac_d8(tag, sr_state, o_tt_111, b_tt_111, lib_sq, comb):
    """
    16-cube 4th-diff (d4 == 0 => deg <= 3) check of:
      - W_f(z, z) for all 36 C8-reps, bits t in {6, 7}
      - AC_f(z, z) for all 35 non-zero C8-reps, bits t in {7, 8, 9, 10}
    Also checks non-constancy on the 256 points so we distinguish trivial 0/1 from genuine deg<=3!
    """
    lin_pivs = sr_state["_lin_pivs"]
    f_act = sorted(i for i in range(111) if i not in lin_pivs)
    orig_u8, basis_u8, _, _ = s60c.build_affine_tt_basis(o_tt_111, b_tt_111, lin_pivs, f_act)
    orig_p = sqx.pack_tt_u8_to_u64(orig_u8)
    basis_p = np.vstack([sqx.pack_tt_u8_to_u64(basis_u8[i]) for i in range(len(f_act))])
    dim_f = len(f_act)

    rng = random.Random(91000 + sum(ord(c) for c in tag))
    n_cubes = 16
    tt_cubes = np.empty((n_cubes * 16, 1024), dtype=np.uint64)
    for ci in range(n_cubes):
        base = orig_p.copy()
        for i in range(dim_f):
            if rng.getrandbits(1):
                base ^= basis_p[i]
        dirs = []
        for _ in range(4):
            dv = np.zeros(1024, dtype=np.uint64)
            for i in range(dim_f):
                if rng.getrandbits(1):
                    dv ^= basis_p[i]
            dirs.append(dv)
        for mask in range(16):
            pt = base.copy()
            for j in range(4):
                if (mask >> j) & 1:
                    pt ^= dirs[j]
            tt_cubes[ci * 16 + mask] = pt

    n_cg = len(comb["cg_masks"])
    n_c8 = len(comb["c8_reps"])
    n_c8_nz = len(comb["c8_reps_nz"])
    cg_c = np.zeros((n_cubes * 16, n_cg), dtype=np.uint8)
    w_c = np.zeros((n_cubes * 16, n_c8), dtype=np.int32)
    ac_c = np.zeros((n_cubes * 16, n_c8_nz), dtype=np.int32)
    gz_c = np.zeros((n_cubes * 16, n_c8_nz), dtype=np.int32)
    a5_dummy = np.zeros(n_cubes * 16, dtype=np.uint8)
    null_i = ctypes.POINTER(ctypes.c_int)()

    lib_sq.eval_super_quartics_raw_batch_c(
        n_cubes * 16, tt_cubes.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        n_cg, comb["cg_masks"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        n_c8, comb["c8_reps"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        n_c8_nz, comb["c8_reps_nz"].ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        comb["flats_w"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        0, null_i, null_i,
        cg_c.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        w_c.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        ac_c.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        gz_c.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        a5_dummy.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
    )

    def check_d4(vec_256):
        arr = vec_256.reshape(n_cubes, 16)
        d4_zero = not np.any(np.bitwise_xor.reduce(arr, axis=1))
        is_const = bool(np.all(vec_256 == vec_256[0]))
        const_val = int(vec_256[0]) if is_const else -1
        return d4_zero, is_const, const_val

    w_deg3 = []
    for k, z in enumerate(comb["c8_reps"]):
        for t in (6, 7):
            v = ((w_c[:, k] >> t) & 1).astype(np.uint8)
            d4z, ic, cv = check_d4(v)
            if d4z and not ic:
                w_deg3.append({"z": f"0x{int(z):02x}", "bit": int(t), "non_const": True})
            elif d4z and ic and cv == 1:
                w_deg3.append({"z": f"0x{int(z):02x}", "bit": int(t), "const_one": True})

    ac_deg3 = []
    for k, z in enumerate(comb["c8_reps_nz"]):
        for t in (7, 8, 9, 10):
            v = ((ac_c[:, k] >> t) & 1).astype(np.uint8)
            d4z, ic, cv = check_d4(v)
            if d4z and not ic:
                ac_deg3.append({"z": f"0x{int(z):02x}", "bit": int(t), "non_const": True})
            elif d4z and ic and cv == 1:
                ac_deg3.append({"z": f"0x{int(z):02x}", "bit": int(t), "const_one": True})

    print(f"  [{tag} D4==0 PROBE] W_D8(t=6,7) deg<=3: {w_deg3} | AC_D8(t=7..10) deg<=3: {ac_deg3}", flush=True)
    return {"W_D8_deg_le3": w_deg3, "AC_D8_deg_le3": ac_deg3}


def run_rep_test(e_rep, gz_name, root1, indep_forms, origin111, k_mask, lib9, lib_sh, tbl, o_tt_111, b_tt_111, lib_sq, comb):
    t0 = time.perf_counter()
    lbl = f"K1_e{e_rep:02d}"
    print(f"\n==================== {lbl} ({gz_name}) ====================", flush=True)
    _val_e, sr_before = pilot.get_rep_state(e_rep, root1, indep_forms, origin111, k_mask, lib9, tbl)
    assert not sr_before["closed_unsat"]
    sig_before = {
        "closed_unsat": bool(sr_before["closed_unsat"]),
        "dim": int(111 - len(sr_before["_lin_pivs"])),
        "quads": int(len(sr_before["_quad_ids"])),
        "cubs": int(len(sr_before["_cub_ids"])),
    }
    print(f"  [{lbl} BEFORE] {sig_before}", flush=True)

    # 1. BEFORE W_ess MinRank & k_fix
    info_b = s45a.extract_minrank_basis_for_state(f"{lbl}_BEFORE", sr_before, lib9, lib_sh, tbl, rng_seed=5100 + e_rep)
    th_b = s45a.find_kfix_threshold(f"{lbl}_BEFORE", sr_before, info_b, lib9, tbl, rng_seed=5100 + e_rep) if info_b.get("status") not in ("NO_W", "NO_M1") else None
    wess_before = {
        "status": str(info_b.get("status", "OK")),
        "nW": int(info_b.get("nW", 0)),
        "low_bas_dim": int(info_b.get("low_bas_dim", 0)),
        "k_fix": int(th_b[0]) if th_b is not None else None,
        "avg_branch_s": round(float(th_b[1]), 3) if th_b is not None else None,
    }
    print(f"  [{lbl} W_ess BEFORE] {wess_before}", flush=True)

    # 2. Load & expand compact y_j cubics + 64-pt ZT verification
    with gzip.open(TORRE_B000_DIR / gz_name, "rt", encoding="utf-8") as f:
        cdata = json.load(f)
    eqs = cdata["equacoes"]
    print(f"  [{lbl}] Expanding {len(eqs)} compact cubics...", flush=True)

    f_act = sorted(i for i in range(111) if i not in sr_before["_lin_pivs"])
    rng_zt = random.Random(61000 + e_rep)
    zt_xs = []
    for _ in range(64):
        fb = sum((1 << v) for v in f_act if rng_zt.getrandbits(1))
        zt_xs.append(b000_q33.lift_free_vec(fb, sr_before["_lin_pivs"], True))

    psets = []
    zt_mis = 0
    for idx, rec in enumerate(eqs):
        fmasks = [sum(1 << int(v) for v in fl) for fl in rec["formas"]]
        poly = rec["poly"]
        ps = expand_compact_cubic_to_pset(fmasks, poly, sr_before["_lin_pivs"])
        for x111 in zt_xs:
            if eval_pset_scalar(ps, x111) != xl4p.eval_compact_y_poly_scalar(fmasks, poly, x111):
                zt_mis += 1
        psets.append(ps)
    print(f"  [{lbl} EXPAND ZT] {len(psets)} cubics x 64 pts: mismatches={zt_mis}", flush=True)
    assert zt_mis == 0, f"[{lbl}] CRITICAL: cubic expansion ZT mismatches={zt_mis}!"

    # 3. Inject into s9 cascade (max_xl_rounds=25, verify_subst=True)
    sr_after, inj_meta = s60c.inject_psets_into_s9(sr_before, psets, lib9, tbl, max_xl_rounds=25)
    sig_after = {
        "closed_unsat": bool(sr_after["closed_unsat"]),
        "dim": int(111 - len(sr_after["_lin_pivs"])),
        "quads": int(len(sr_after["_quad_ids"])),
        "cubs": int(len(sr_after["_cub_ids"])),
    }
    print(f"  [{lbl} AFTER] {sig_after}", flush=True)

    # 4. AFTER W_ess MinRank & k_fix
    if sr_after["closed_unsat"]:
        wess_after = {"status": "CLOSED_UNSAT", "k_fix": 0}
    else:
        info_a = s45a.extract_minrank_basis_for_state(f"{lbl}_AFTER", sr_after, lib9, lib_sh, tbl, rng_seed=5100 + e_rep)
        th_a = s45a.find_kfix_threshold(f"{lbl}_AFTER", sr_after, info_a, lib9, tbl, rng_seed=5100 + e_rep) if info_a.get("status") not in ("NO_W", "NO_M1") else None
        wess_after = {
            "status": str(info_a.get("status", "OK")),
            "nW": int(info_a.get("nW", 0)),
            "low_bas_dim": int(info_a.get("low_bas_dim", 0)),
            "k_fix": int(th_a[0]) if th_a is not None else None,
            "avg_branch_s": round(float(th_a[1]), 3) if th_a is not None else None,
        }
    print(f"  [{lbl} W_ess AFTER] {wess_after}", flush=True)

    # 5. Direct 16-cube d4==0 probe of W_f(z,z) and AC_f(z,z) on sr_before
    d4_probe = probe_deg3_w_ac_d8(lbl, sr_before, o_tt_111, b_tt_111, lib_sq, comb)

    return {
        "e_rep": int(e_rep),
        "n_cubics_injected": int(len(psets)),
        "expand_zt_mismatches": int(zt_mis),
        "before": sig_before,
        "after": sig_after,
        "wess_before": wess_before,
        "wess_after": wess_after,
        "d4_deg_le3_probe": d4_probe,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }


def main():
    t0 = time.perf_counter()
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=str, required=True, help="Output JSON path")
    args = ap.parse_args()

    print("==================== B0_00 K=1 (C5-FREE): PKG11 XL4/XL5 CUBICS CASCADE & W_ESS TEST ====================", flush=True)
    root1, indep_forms, origin111, k_mask, lib9, lib_sh, _so_s9, tbl = pilot.setup_k1_root("pkg11_xl5")
    o_tt_111, b_tt_111 = b000_q33.build_b000_tt_111()
    lib_sq = sqx.compile_super_q_kernel("pkg11_d4_sq")
    comb = sqx.build_combinatorial_tables()

    res_e11 = run_rep_test(
        11, "b000_k1_e11_16cubicas_xl45.json.gz",
        root1, indep_forms, origin111, k_mask, lib9, lib_sh, tbl, o_tt_111, b_tt_111, lib_sq, comb
    )
    res_e3 = run_rep_test(
        3, "b000_k1_e3_12cubicas_xl45.json.gz",
        root1, indep_forms, origin111, k_mask, lib9, lib_sh, tbl, o_tt_111, b_tt_111, lib_sq, comb
    )

    out = {
        "cell": "B0_00",
        "K": 1,
        "c5_free": True,
        "e11_tipoA": res_e11,
        "e3_tipoB": res_e3,
        "total_s": round(time.perf_counter() - t0, 2),
    }
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved pkg11 XL4/XL5 cascade report to {args.out} in {out['total_s']}s", flush=True)


if __name__ == "__main__":
    main()
