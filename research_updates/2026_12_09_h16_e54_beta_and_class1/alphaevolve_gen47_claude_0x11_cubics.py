#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 47 — ZERO-TRUST INJECTION OF CLAUDE'S 7 NEW a=0x11 MOD-32 CUBICS!
Tests all 7 brand-new a=0x11 mod-32 conditions (sum_z y[z] * g_z(0x11) == 0 mod 32) from
mod32_walsh_conditions.json on:
  1. B1_11 (e=1 root dim=100 AND leaf (e=1, Z3=1, Z6=4) dim=91)
  2. B0_11 Class I Group 2 (e=3, 29 beta & gamma)
  3. B0_00, K=1 Type A (e=1)
Every extracted degree-<=3 polynomial is Zero-Trust verified directly against the integer
sum sum_z y[z] * g_z(0x11) mod 32 on 64 random subspace points BEFORE injection into s9!
"""

import json
import random
import sys
import time
from itertools import combinations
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
import port_mod32 as pm32
import b111_census as bc
import audit_profile_and_overlap as apo
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import SOLVE_B111_SIG_INJECT as ssig
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen40_b111_leaf_pilot as g40
import alphaevolve_gen44_rk2_l3_close as g44


def extract_claude_mod32_cubics(o_f, b_f, active, conds, seed=47001):
    """
    Extract exact degree-<=3 Boolean polynomials for each condition:
      ((sum_z y[z] * g_z(a)) // 16) mod 2 == 0
    using direct vectorized Mobius / finite differences on the active basis (deg <= 3!),
    and Zero-Trust verify EVERY extracted polynomial on 64 random subspace points!
    """
    D = len(active)
    # Precompute needed (a, z) truth-table index arrays
    needed_az = sorted({(c["a"], z) for c in conds for z, yv in enumerate(c["y"]) if yv != 0})
    az_to_i = {az: idx for idx, az in enumerate(needed_az)}
    K = len(needed_az)

    # Precompute o_az (K, 256) and b_az (D, K, 256) packed as uint64 (4 words per 256 bits) for blazing speed!
    o_w = np.zeros((K, 4), dtype=np.uint64)
    b_w = np.zeros((D, K, 4), dtype=np.uint64)
    bit_pos = np.arange(64, dtype=np.uint64)
    for k_idx, (a_val, z_val) in enumerate(needed_az):
        lin_a = np.array([((u & a_val).bit_count() & 1) for u in range(256)], dtype=np.uint8)
        idx_u = np.array([u | ((u ^ z_val) << 8) for u in range(256)], dtype=np.int32)
        ok = (o_f[idx_u] ^ lin_a).reshape(4, 64)
        o_w[k_idx] = (ok.astype(np.uint64) << bit_pos[None, :]).sum(axis=1)
        bk = b_f[:, idx_u].reshape(D, 4, 64)
        b_w[:, k_idx] = (bk.astype(np.uint64) << bit_pos[None, None, :]).sum(axis=2)

    # Build sparse condition matrix Y_mat (n_cond, K)
    n_cond = len(conds)
    Y_mat = np.zeros((n_cond, K), dtype=np.int32)
    targets = np.array([c["target"] for c in conds], dtype=np.int32)
    for ci, c in enumerate(conds):
        for z, yv in enumerate(c["y"]):
            if yv != 0:
                Y_mat[ci, az_to_i[(c["a"], z)]] = yv

    def eval_cond_bits_batch(W_batch):
        """W_batch: (B, K, 4) uint64 -> returns (B, n_cond) uint8 bit ((sum y*g_z(a) - target)//16)&1."""
        wts = np.bitwise_count(W_batch).sum(axis=2, dtype=np.int32)  # (B, K)
        g_vals = 256 - 2 * wts  # (B, K)
        sums = g_vals @ Y_mat.T - targets[None, :]  # (B, n_cond)
        assert np.all((sums % 16) == 0), f"ZT FAIL: sum not divisible by 16! min_rem={np.unique(sums % 16)}"
        return ((sums // 16) & 1).astype(np.uint8)

    # 1. Constant term f(0)
    f0 = eval_cond_bits_batch(o_w[None, :, :])[0]  # (n_cond,)

    # 2. Linear terms f(e_i) -> c_i = f(e_i) ^ f0
    W1 = o_w[None, :, :] ^ b_w  # (D, K, 4)
    f1 = eval_cond_bits_batch(W1)  # (D, n_cond)
    c1 = f1 ^ f0[None, :]  # (D, n_cond)

    # 3. Quadratic terms f(e_i ^ e_j) -> c_ij
    c2 = np.zeros((D, D, n_cond), dtype=np.uint8)
    for i in range(D):
        if i + 1 >= D:
            continue
        W2 = W1[i][None, :, :] ^ b_w[i + 1:]  # (D-1-i, K, 4)
        f2 = eval_cond_bits_batch(W2)
        c2[i, i + 1:] = f2 ^ f1[i][None, :] ^ f1[i + 1:] ^ f0[None, :]

    # 4. Cubic terms f(e_i ^ e_j ^ e_k) -> c_ijk (batched over k for each (i, j)!)
    psets = [set() for _ in range(n_cond)]
    for ci in range(n_cond):
        if f0[ci]:
            psets[ci].add(0)
        for i in range(D):
            if c1[i, ci]:
                psets[ci].add(1 << active[i])
            for j in range(i + 1, D):
                if c2[i, j, ci]:
                    psets[ci].add((1 << active[i]) | (1 << active[j]))

    # Vectorize over all k > j for each (i, j)
    for i in range(D):
        for j in range(i + 1, D):
            if j + 1 >= D:
                continue
            base_ij = W1[i] ^ b_w[j]  # (K, 4)
            W3 = base_ij[None, :, :] ^ b_w[j + 1:]  # (D-1-j, K, 4)
            f3 = eval_cond_bits_batch(W3)  # (D-1-j, n_cond)
            # c_ijk = f3 ^ f2(i,j) ^ f2(i,k) ^ f2(j,k) ^ f1(i) ^ f1(j) ^ f1(k) ^ f0
            # Note: f2(i,j) ^ f1(i) ^ f1(j) ^ f0 == c2[i,j]
            # So c_ijk = f3 ^ c2[i,j] ^ c2[i,k] ^ c2[j,k] ^ c1[i] ^ c1[j] ^ c1[k] ^ f0!
            c3 = (
                f3
                ^ c2[i, j][None, :]
                ^ c2[i, j + 1:]
                ^ c2[j, j + 1:]
                ^ c1[i][None, :]
                ^ c1[j][None, :]
                ^ c1[j + 1:]
                ^ f0[None, :]
            )
            nz_k, nz_ci = np.nonzero(c3)
            m_ij = (1 << active[i]) | (1 << active[j])
            for kk, ci in zip(nz_k.tolist(), nz_ci.tolist()):
                psets[ci].add(m_ij | (1 << active[j + 1 + kk]))

    # Zero-Trust verify ALL extracted polynomials on 64 random points!
    rng = random.Random(seed)
    W_rand = np.zeros((64, K, 4), dtype=np.uint64)
    x_masks = []
    for r in range(64):
        sel = [rng.getrandbits(1) for _ in range(D)]
        x_masks.append(sum((1 << active[i]) for i, bit in enumerate(sel) if bit))
        w = o_w.copy()
        for i, bit in enumerate(sel):
            if bit:
                w ^= b_w[i]
        W_rand[r] = w
    true_bits = eval_cond_bits_batch(W_rand)  # (64, n_cond)
    for ci in range(n_cond):
        ps = psets[ci]
        for r in range(64):
            ev = sum((x_masks[r] & m) == m for m in ps) & 1
            assert ev == int(true_bits[r, ci]), f"ZT FAIL on cond {ci} pt {r}: poly={ev} vs true={true_bits[r, ci]} (deg > 3?!)"

    degs = [max((m.bit_count() for m in ps), default=0) for ps in psets]
    print(f"  [CLAUDE 0x11 ZT-64pt PASSED!] n_cond={n_cond}, lens={[len(p) for p in psets]}, degs={degs}", flush=True)
    return [p for p in psets if p]


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 47: CLAUDE'S 7 NEW a=0x11 MOD-32 CUBICS ZERO-TRUST TEST ===", flush=True)
    cdata = json.loads((_HERE / "mod32_walsh_conditions.json").read_text(encoding="utf-8"))
    conds_0x11 = [c for c in cdata["conditions"] if c["set"] == "new_from_0x11"]
    assert len(conds_0x11) == 7

    s9, s60 = spois.s9, spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()
    out = {"generation": "47_CLAUDE_0x11_MOD32_CUBICS", "tests": {}}

    # --- TEST 1: B1_11 (e=1, Z3=1, Z6=4) dim=91 leaf ---
    print("\n--- TEST 1: B1_11 (e=1, Z3=1, Z6=4) dim=91 leaf ---", flush=True)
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
    sig_before = ssig.state_sig(sr_leaf)
    act_l = sorted(set(range(111)) - sr_leaf["_lin_pivs"].keys())
    o_l, b_l, _, _ = s60.build_affine_tt_basis(env1["o_tt_111"], env1["b_tt_111"], sr_leaf["_lin_pivs"], act_l)
    ps_11 = extract_claude_mod32_cubics(o_l, b_l, act_l, conds_0x11, seed=47001)
    sr_after, chg = s60.inject_psets_into_s9(sr_leaf, ps_11, lib9, tbl)
    out["tests"]["B1_11_leaf91"] = {"before": sig_before, "changed": chg, "after": g40.summarize_tower(sr_after, tbl, lib_fast)}
    print(f"  [B1_11 leaf91] before={sig_before} -> chg={chg} -> {out['tests']['B1_11_leaf91']['after']}", flush=True)

    # --- TEST 2: B0_11 Class I e=29 beta & gamma ---
    print("\n--- TEST 2: B0_11 Class I e=29 beta & gamma ---", flush=True)
    beta_rows, gamma_rows, _ = apo.profiles()
    env0 = spois.build_cell_root_sound("B0_11", libs)
    sr_L0, _ = s60.inject_psets_into_s9(env0["root"], [engine.L_B011_PSET], lib9, tbl)
    env_b011 = {**env0, "root": sr_L0}
    cb0, orig0 = env0["cb111"], env0["origin111"]
    ell0_mask = h.mask([1, 9, 15, 28])
    ps_ell0 = {1 << i for i, v in enumerate(cb0) if (v & ell0_mask).bit_count() & 1} | ({0} if (orig0 & ell0_mask).bit_count() & 1 else set())

    for sname, admiss, prof_rows in [("beta", {(128, 0)}, beta_rows), ("gamma", {(0, 64)}, gamma_rows)]:
        sr_e = spois.fix_a14_fiber(env_b011, 29, lib9)
        sr_e, _ = s60.inject_psets_into_s9(sr_e, [ps_ell0], lib9, tbl)
        m32_t = {z: next(iter({(int(r[ci]) // 16) & 1 for r in prof_rows})) for ci, z in enumerate(h.reps[1:], start=1) if len({(int(r[ci]) // 16) & 1 for r in prof_rows}) == 1}
        sr_e, _ = g44.inject_mod32_quads(sr_e, env_b011, m32_t, lib9)
        f_e = sorted(i for i in range(111) if i not in sr_e["_lin_pivs"])
        o_e, b_e, _, _ = s60.build_affine_tt_basis(env_b011["o_tt_111"], env_b011["b_tt_111"], sr_e["_lin_pivs"], f_e)
        pois = spois.extract_poisson_joint_ideal(o_e, b_e, f_e, admiss, max_deg=3, seed=47200)
        sr_e, _ = s60.inject_psets_into_s9(sr_e, pois["psets_le2"] + pois["psets_deg3"], lib9, tbl)
        sig_b = ssig.state_sig(sr_e)
        act_e = sorted(set(range(111)) - sr_e["_lin_pivs"].keys())
        o_c, b_c, _, _ = s60.build_affine_tt_basis(env_b011["o_tt_111"], env_b011["b_tt_111"], sr_e["_lin_pivs"], act_e)
        ps_c = extract_claude_mod32_cubics(o_c, b_c, act_e, conds_0x11, seed=47201)
        sr_a, chg = s60.inject_psets_into_s9(sr_e, ps_c, lib9, tbl)
        out["tests"][f"B0_11_e29_{sname}"] = {"before": sig_b, "changed": chg, "after": g40.summarize_tower(sr_a, tbl, lib_fast)}
        print(f"  [B0_11 e=29 {sname}] before={sig_b} -> chg={chg} -> {out['tests'][f'B0_11_e29_{sname}']['after']}", flush=True)

    # --- TEST 3: B0_00 K=1 e=1 ---
    print("\n--- TEST 3: B0_00 K=1 e=1 ---", flush=True)
    env_b000 = spois.build_cell_root_sound("B0_00", libs)
    d8_ps = g44.build_b000_d8_psets(env_b000, tbl)
    r000, _ = s60.inject_psets_into_s9(env_b000["root"], d8_ps, lib9, tbl)
    env_b000 = {**env_b000, "root": r000}
    sr0 = spois.fix_a14_fiber(env_b000, 1, lib9)
    cb00, orig00 = env_b000["cb111"], env_b000["origin111"]
    ps_ell00 = {1 << i for i, v in enumerate(cb00) if (v & ell0_mask).bit_count() & 1} | ({0} if (orig00 & ell0_mask).bit_count() & 1 else set())
    sr0, _ = s60.inject_psets_into_s9(sr0, [ps_ell00], lib9, tbl)
    sr0, _ = g44.inject_mod32_quads(sr0, env_b000, dict.fromkeys(h.reps[1:], 0), lib9)
    sig_b0 = ssig.state_sig(sr0)
    act_0 = sorted(set(range(111)) - sr0["_lin_pivs"].keys())
    o_0, b_0, _, _ = s60.build_affine_tt_basis(env_b000["o_tt_111"], env_b000["b_tt_111"], sr0["_lin_pivs"], act_0)
    ps_0 = extract_claude_mod32_cubics(o_0, b_0, act_0, conds_0x11, seed=47301)
    sr0_a, chg0 = s60.inject_psets_into_s9(sr0, ps_0, lib9, tbl)
    out["tests"]["B0_00_e1"] = {"before": sig_b0, "changed": chg0, "after": g40.summarize_tower(sr0_a, tbl, lib_fast)}
    print(f"  [B0_00 e=1] before={sig_b0} -> chg={chg0} -> {out['tests']['B0_00_e1']['after']}", flush=True)

    out["elapsed_s"] = round(time.perf_counter() - t0, 2)
    Path("cert_gen47_claude_0x11_cubics.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== GEN 47 DONE in {out['elapsed_s']}s ===", flush=True)


if __name__ == "__main__":
    main()
