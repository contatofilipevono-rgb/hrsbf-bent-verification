#!/usr/bin/env python3
"""
SOLVE_PKG16_LOWBITS_AND_E54BETA.py

Executes the two exact remaining tests identified by Claude's pkg16 on GCP 12-vCPU:
  PART 1: Untruncated C/OpenMP FWHT16 Low-Bits Bi-Dual Scanner (bits 6 & 7 of S_2 [A_7]
          + bit 7 of S_4 [A_6_coord, A_6_struct, W4_Delta] = 40,085 universal equations!)
          - Mandatory ZT #1: 0 / 40,085 nonzero on Maiorana-McFarland degree-4 bent!
          - Zero truncation: 16-cube d5==0 filter FIRST, dedup on n_disc=1,024, 8-pt B4 ZT.
          - Exact incremental novelty across ALL 5 hard nuclei mod (FULL-XL4 + Tower + CG13..16
            + AC_D8 + W_D8 + A_5 + A6c_0_4_a01 + A7_g11_a55 + A7_g19_aff) + 3 rounds feedback!
  PART 2: Injection of Claude's pkg16 genuine local quartics into FULL-XL4:
          - B0_11 e=54 beta (post-pkg15+AC180) + 10 local quartics (lq4_B0_11_e54_beta.json) at N_s=28, 32
          - B0_00 e=0 (base) + 1 local quartic (0x55,0xff) (lq4_B0_00_e0_e0.json) at N_s=28
"""

import argparse
import ctypes
import gzip
import json
import random
import sys
import time
from itertools import combinations
from pathlib import Path
import numpy as np

WORK_DIR = Path(__file__).resolve().parent
TORRE_B000_DIR = WORK_DIR / "b000_torre_inj"
TORRE_B111_DIR = WORK_DIR / "b111_torre_inj"
sys.path.insert(0, str(WORK_DIR))

import SOLVE_STEP9_8BRANCH_CUBIC_DROP as s9
import SOLVE_STEP60C_DEG4_V13_WALSH_XL as s60c
import SOLVE_B000_K1_CASCADE as k1c
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import SOLVE_B111_TORRE_2ADICA as storre
import SOLVE_B111_S11_XL4_PROTO as xl4p
import SOLVE_B000_K1_XL4_33QUARTICS as b000_q33
import SOLVE_B000_K1_PKG11_XL5_CASCADE as pkg11
import SOLVE_H16_SUPER_QUARTICS_XL4 as sqx
import SOLVE_H16_OVERNIGHT_ALGEBRA_SUITE as ovn


def build_lowbits_a6_a7_catalog(comb):
    """
    40,085 universal Walsh-tuple low-bit equations (all vanish on bent since S == 0 mod 512):
      - A_7 bits 6 & 7: 35 C_8-reps x 256 alpha x {bit 6, bit 7} = 17,920 eqs
      - A_6_coord bit 7: 28 coord pairs x 256 alpha = 7,168 eqs
      - A_6_struct bit 7: 45 structured pairs (non-coord, C_8-reps_nz) x 256 alpha (Wait: use exact same
        35 reps pairs with rank 2 -> build C_8-canonical non-coord pairs up to 14,040 or all 55 pairs)
      - W4_Delta bit 7: 957 2-dim flats in Delta
    """
    lens, shifts, idx16, names, fams = [], [], [], [], []

    def add2(fam, name, a, b, sh):
        row = [a, b] + [0] * 14
        lens.append(2); shifts.append(sh); idx16.append(row); names.append(name); fams.append(fam)

    def add4(fam, name, a, b, c, d, sh):
        row = [a, b, c, d] + [0] * 12
        lens.append(4); shifts.append(sh); idx16.append(row); names.append(name); fams.append(fam)

    # 1) A_7 bits 6 & 7 (all 35 nonzero C_8 reps x 256 alpha)
    for g in [int(x) for x in comb["c8_reps_nz"]]:
        for a in range(256):
            w0 = a
            w1 = (g << 8) | (a ^ g)
            add2("A7_b6", f"A7_g{g:02x}_a{a:02x}_b6", w0, w1, 6)
            add2("A7_b7", f"A7_g{g:02x}_a{a:02x}_b7", w0, w1, 7)

    # 2) A_6_coord bit 7 (all 28 coordinate pairs x 256 alpha)
    for i, j in combinations(range(8), 2):
        g1, g2 = (1 << i), (1 << j)
        g12 = g1 ^ g2
        for a in range(256):
            add4("A6c_b7", f"A6c_{i}_{j}_a{a:02x}_b7",
                 a, (g1 << 8) | (a ^ g1), (g2 << 8) | (a ^ g2), (g12 << 8) | (a ^ g12), 7)

    # 3) A_6_struct bit 7 (structured nonzero pairs (g1, g2) from {0x11,0x33,0x55,0x77,0xff,0x0f,0x2d,0x01,0x03,0x07,0x19,0x25} x 256 alpha)
    struct_gs = [0x01, 0x03, 0x05, 0x07, 0x0F, 0x11, 0x15, 0x19, 0x25, 0x2D, 0x33, 0x55, 0x77, 0xFF]
    seen_sp = set()
    for g1, g2 in combinations(struct_gs, 2):
        sp = frozenset({0, g1, g2, g1 ^ g2})
        if len(sp) != 4 or sp in seen_sp:
            continue
        seen_sp.add(sp)
        g12 = g1 ^ g2
        for a in range(256):
            add4("A6s_b7", f"A6s_{g1:02x}_{g2:02x}_a{a:02x}_b7",
                 a, (g1 << 8) | (a ^ g1), (g2 << 8) | (a ^ g2), (g12 << 8) | (a ^ g12), 7)

    # 4) W4_Delta bit 7 (all C_8-rep 2-dim flats in Delta = {(z,z)})
    c8_nz = [int(x) for x in comb["c8_reps_nz"]]
    seen_d = set()
    for z1 in c8_nz:
        for z2 in range(1, 256):
            if z2 == z1:
                continue
            z3 = z1 ^ z2
            key = tuple(sorted((z1, z2, z3)))
            if key in seen_d:
                continue
            seen_d.add(key)
            add4("W4D_b7", f"W4D_{z1:02x}_{z2:02x}_b7",
                 0, (z1 << 8) | z1, (z2 << 8) | z2, (z3 << 8) | z3, 7)

    return {
        "lens": np.array(lens, dtype=np.uint8),
        "shifts": np.array(shifts, dtype=np.uint8),
        "idx16": np.ascontiguousarray(np.array(idx16, dtype=np.uint16)),
        "names": names,
        "fams": fams,
    }


def load_lq4_polys(lq4_json_path):
    raw = json.loads(Path(lq4_json_path).read_text(encoding="utf-8"))
    out = []
    for g in raw["grupos"]:
        fms = [sum(1 << int(v) for v in fl) for fl in g["formas"]]
        gname = "+".join(g["grupo"])
        for idx, poly in enumerate(g.get("equacoes", [])):
            out.append((f"{gname}_q{idx}", fms, poly))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg13-h15", required=True)
    ap.add_argument("--pkg15-e54-beta", required=True)
    ap.add_argument("--lq4-e54-beta", required=True)
    ap.add_argument("--lq4-e0-base", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    t_all = time.perf_counter()
    out_path = Path(args.out)
    results = {"part1_lowbits": {}, "part2_pkg16_lq4": {}}

    def save():
        results["elapsed_s"] = round(time.perf_counter() - t_all, 2)
        out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    spois_libs = spois.compile_c_libs()
    lib9_sp = spois_libs[1]
    lib_xl4 = xl4p.compile_xl4_kernel("pkg16_xl4")
    lib_sq = sqx.compile_super_q_kernel("pkg16_sq")
    lib_kt = ovn.compile_ktuple_kernel("pkg16_kt")
    comb = sqx.build_combinatorial_tables()
    a67_known = ovn.build_a67_known_tuples()

    # =========================================================================
    # PART 1: Untruncated Low-Bits Bi-Dual Scanner (A_7 bit 6/7 + A_6 bit 7 + W4D bit 7)
    # =========================================================================
    print("\n==================== PART 1: UNTRUNCATED A6/A7 LOW-BITS SCANNER (BITS 6 & 7) ====================", flush=True)
    cat = build_lowbits_a6_a7_catalog(comb)
    n_eq = len(cat["names"])
    fam_counts = {}
    for fm in cat["fams"]:
        fam_counts[fm] = fam_counts.get(fm, 0) + 1
    print(f"  [CATALOG] {n_eq} universal equations | {fam_counts}", flush=True)

    # Mandatory ZT #1: Maiorana-McFarland degree-4 bent!
    mm_tt = ovn.make_mm_deg4_bent_tt_u64().reshape(1, 1024)
    mm_v = np.zeros((1, n_eq), dtype=np.uint8)
    lib_kt.eval_ktuples_explicit_c(1, ovn.ptr_u64(mm_tt), n_eq, ovn.ptr_u8(cat["lens"]), ovn.ptr_u8(cat["shifts"]), ovn.ptr_u16(cat["idx16"]), ovn.ptr_u8(mm_v))
    mm_nz = int(np.sum(mm_v))
    print(f"  [ZT #1 MAIORANA-MCFARLAND BENT] nonzero = {mm_nz} / {n_eq}", flush=True)
    assert mm_nz == 0, f"CRITICAL ZT FAIL on MM bent: {mm_nz}/{n_eq} nonzero!"
    results["part1_lowbits"]["catalog_total"] = n_eq
    results["part1_lowbits"]["catalog_by_fam"] = fam_counts
    results["part1_lowbits"]["zt_mm_bent_nz"] = mm_nz
    results["part1_lowbits"]["nuclei"] = {}

    # Shared B0_00 setup
    b000_ctx = sqx.setup_b000_shared("pkg16_b000")
    lib_diag, lib9_b, lib_cg, lib_d8, shared, indep_forms, origin111, k_mask, tbl_b0, o_tt_b0, b_tt_b0 = b000_ctx
    root1, _ = k1c.build_root(1, lib_diag, lib9_b, lib_cg, lib_d8, shared)
    for e_val, sd in ((11, 71001), (3, 71002)):
        val_e = k1c.xor_selected(k1c.A14_LMASK, e_val)
        ex_e = [(xm, ((val_e & fm).bit_count() ^ (origin111 & fm).bit_count()) & 1) for fm, xm in indep_forms]
        sr_k1 = s9.run_branch_cascade(lib9_b, root1["_buf"], root1["_quad_ids"], root1["_cub_ids"], root1["_lin_pivs"], ex_e, tbl_b0, max_xl_rounds=25, verify_subst=True)
        with gzip.open(TORRE_B000_DIR / f"b000_k1_e{e_val}_33quarticas.json.gz", "rt", encoding="utf-8") as f:
            eqs33 = json.load(f)["equacoes"]
        p33 = [(k, [sum(1 << int(v) for v in fl) for fl in eqs33[k]["formas"]], eqs33[k]["poly"]) for k in sorted(eqs33.keys())]
        def make_tw(p33_loc):
            return lambda xc, dx, d4t: [xl4p.restrict_compact_poly_to_anf(fm, poly, 0, xc, dx, d4t, lib_xl4) for _k, fm, poly in p33_loc]
        r = ovn.scan_higher_tuples_on_nucleus(
            f"B000_K1_E{e_val}", sr_k1, o_tt_b0, b_tt_b0, 28, sd,
            cat, a67_known, lib_kt, lib_sq, lib_xl4, comb, tbl_b0,
            include_auto_gz=False, tower_builder=make_tw(p33),
        )
        results["part1_lowbits"]["nuclei"][f"b000_k1_e{e_val}"] = r
        save()

    # B0_00 e=0
    root0, _ = k1c.build_root(0, lib_diag, lib9_b, lib_cg, lib_d8, shared)
    ex_0 = [(xm, (origin111 & fm).bit_count() & 1) for fm, xm in indep_forms]
    sr_e0 = s9.run_branch_cascade(lib9_b, root0["_buf"], root0["_quad_ids"], root0["_cub_ids"], root0["_lin_pivs"], ex_0, tbl_b0, max_xl_rounds=25, verify_subst=True)
    r = ovn.scan_higher_tuples_on_nucleus(
        "B000_E0", sr_e0, o_tt_b0, b_tt_b0, 28, 71003,
        cat, a67_known, lib_kt, lib_sq, lib_xl4, comb, tbl_b0,
        include_auto_gz=True, tower_builder=None,
    )
    results["part1_lowbits"]["nuclei"]["b000_e0"] = r
    save()

    # B0_11 e=3 h15
    env_b011 = spois.build_cell_root_sound("B0_11", spois_libs)
    tbl_sp = env_b011["tbl"]
    sr_h15 = spois.fix_a14_fiber(env_b011, 3, lib9_sp)
    eqs_h15 = json.loads(Path(args.pkg13_h15).read_text(encoding="utf-8"))["equacoes"]
    ps_h15 = ovn.expand_and_zt("B011_e3_h15", eqs_h15, sr_h15, seed=91900)
    sr_h15 = s60c.inject_psets_into_s9(sr_h15, ps_h15, lib9_sp, tbl_sp)[0]
    r = ovn.scan_higher_tuples_on_nucleus(
        "B011_E3_H15", sr_h15, env_b011["o_tt_111"], env_b011["b_tt_111"], 30, 71004,
        cat, a67_known, lib_kt, lib_sq, lib_xl4, comb, tbl_sp,
        include_auto_gz=False, tower_builder=None,
    )
    results["part1_lowbits"]["nuclei"]["b011_e3_h15"] = r
    save()

    # B1_11 e=1 S11
    lib_exp = ssig.compile_compact_expander()
    env_b111 = spois.build_cell_root_sound("B1_11", spois_libs)
    sr_base_b111, sr_pkg5 = storre.build_pkg5_sig_post_ac180("S11_E0_0", env_b111, spois_libs, lib_exp)
    f_act_b111 = set(i for i in range(111) if i not in sr_base_b111["_lin_pivs"])
    ps_univ, _, _ = storre.load_digito_psets(TORRE_B111_DIR / "inj_b111_e1_digito_universal.json", f_act_b111)
    ps_dig, _, _ = storre.load_digito_psets(TORRE_B111_DIR / "inj_b111_e1_s11_e0+0_digito.json", f_act_b111)
    sr_s11, _ = s60c.inject_psets_into_s9(sr_pkg5, ps_dig + ps_univ, lib9_sp, env_b111["tbl"])
    with gzip.open(TORRE_B111_DIR / "s11_torre_quarticas_compacta.json.gz", "rt", encoding="utf-8") as f:
        torre_data = json.load(f)
    def tw_b111(xc, dx, d4t):
        h0_c = torre_data["constantes_h0"]
        d16, d32 = {}, {}
        for z_hex, cinfo in sorted(torre_data["classes"].items()):
            fms = [sum(1 << int(v) for v in fl) for fl in cinfo["formas"]]
            d16[z_hex] = xl4p.restrict_compact_poly_to_anf(fms, cinfo["digito16"]["poly"], int(h0_c[z_hex][0]), xc, dx, d4t, lib_xl4)
            d32[z_hex] = xl4p.restrict_compact_poly_to_anf(fms, cinfo["digito32"]["poly"], int(h0_c[z_hex][1]), xc, dx, d4t, lib_xl4)
        rows = []
        for eq in torre_data["universais_21"]:
            acc = np.zeros(d4t["n_cw"], dtype=np.uint64)
            for z_hex, td in eq["termos"]:
                acc ^= d16[z_hex] if td == 16 else d32[z_hex]
            rows.append(acc)
        for z_hex in sorted(d32.keys()):
            rows.append(d32[z_hex])
        return rows
    r = ovn.scan_higher_tuples_on_nucleus(
        "B111_S11", sr_s11, env_b111["o_tt_111"], env_b111["b_tt_111"], 32, 71005,
        cat, a67_known, lib_kt, lib_sq, lib_xl4, comb, env_b111["tbl"],
        include_auto_gz=False, tower_builder=tw_b111,
    )
    results["part1_lowbits"]["nuclei"]["b111_s11"] = r
    save()

    # =========================================================================
    # PART 2: Claude's pkg16 Local Quartics in FULL-XL4 (e=54 beta + e=0 base)
    # =========================================================================
    print("\n==================== PART 2: PKG16 LOCAL QUARTICS IN FULL-XL4 ====================", flush=True)
    # 2A: B0_11 e=54 beta (post-pkg15 + AC180) + 10 local quartics at N_s = 28, 32
    sr_54b = spois.fix_a14_fiber(env_b011, 54, lib9_sp)
    eqs_54b = json.loads(Path(args.pkg15_e54_beta).read_text(encoding="utf-8"))["equacoes"]
    ps_54b = ovn.expand_and_zt("e54_beta_p15", eqs_54b, sr_54b, seed=91540)
    sr_54b = s60c.inject_psets_into_s9(sr_54b, ps_54b, lib9_sp, tbl_sp)[0]
    sr_54b = ovn.run_ac180_on_state("e54_beta_ac", sr_54b, env_b011, spois_libs, seed=95540)
    lq_54b = load_lq4_polys(args.lq4_e54_beta)
    print(f"  [e54_beta] state={ovn.state_sig(sr_54b)} | loaded {len(lq_54b)} pkg16 local quartics", flush=True)
    sel_54b = sqx.discover_and_verify_super_quartics("E54_BETA_LQ4", sr_54b, env_b011["o_tt_111"], env_b011["b_tt_111"], lib_sq, comb, include_auto_gz=False)

    def make_lq_builder(lq_list):
        def builder(xc, dx, d4t, _test_us=None):
            return [xl4p.restrict_compact_poly_to_anf(fms, poly, 0, xc, dx, d4t, lib_xl4) for _nm, fms, poly in lq_list]
        return builder

    results["part2_pkg16_lq4"]["b011_e54_beta"] = {}
    for ns in (28, 32):
        r_no = sqx.run_super_xl4_slice(f"E54_BETA_NO_LQ4_NS{ns}", sr_54b, env_b011["o_tt_111"], env_b011["b_tt_111"], ns, 88100 + ns, sel_54b, comb, tbl_sp, lib_xl4, lib_sq, tower_builder=None)
        r_yes = sqx.run_super_xl4_slice(f"E54_BETA_WITH_10LQ4_NS{ns}", sr_54b, env_b011["o_tt_111"], env_b011["b_tt_111"], ns, 88100 + ns, sel_54b, comb, tbl_sp, lib_xl4, lib_sq, tower_builder=make_lq_builder(lq_54b))
        results["part2_pkg16_lq4"]["b011_e54_beta"][f"Ns_{ns}"] = {"without_lq4": r_no, "with_10_lq4": r_yes}
        save()

    # 2B: B0_00 e=0 base + 1 local quartic (0x55,0xff) at N_s = 28
    lq_e0 = load_lq4_polys(args.lq4_e0_base)
    print(f"  [e0_base] loaded {len(lq_e0)} pkg16 local quartics", flush=True)
    sel_e0 = sqx.discover_and_verify_super_quartics("E0_BASE_LQ4", sr_e0, o_tt_b0, b_tt_b0, lib_sq, comb, include_auto_gz=True)
    r_e0_no = sqx.run_super_xl4_slice("E0_BASE_NO_LQ4_NS28", sr_e0, o_tt_b0, b_tt_b0, 28, 88228, sel_e0, comb, tbl_b0, lib_xl4, lib_sq, tower_builder=None)
    r_e0_yes = sqx.run_super_xl4_slice("E0_BASE_WITH_LQ4_NS28", sr_e0, o_tt_b0, b_tt_b0, 28, 88228, sel_e0, comb, tbl_b0, lib_xl4, lib_sq, tower_builder=make_lq_builder(lq_e0))
    results["part2_pkg16_lq4"]["b000_e0_base"] = {"n_lq4": len(lq_e0), "without_lq4": r_e0_no, "with_lq4": r_e0_yes}
    save()

    print(f"\n[ALL DONE] Saved {args.out} in {results['elapsed_s']}s", flush=True)


if __name__ == "__main__":
    main()
