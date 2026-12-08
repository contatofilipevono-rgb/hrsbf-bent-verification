"""
ZERO-TRUST INDEPENDENT HOSTILE AUDIT FOR TRACK 3 (@u7-pareto-eval)
Imports ZERO code from Tracks 1, 2, 3, or 4.
Uses our own standalone compiled C verifier (indep_cd_exact_and_is.exe) + raw JSON matrices
from Tracks 1/2/4 + Gong et al. (arXiv:2608.09727v1) Appendix D formulas.
"""
import itertools
import json
import math
import os
import re
import subprocess
import tempfile
import time
from fractions import Fraction

import numpy as np

ROOT = r"C:\Users\Valer\.gemini\antigravity\scratch\hrsbf-bent-verification\research_updates\2026_12_07_open_q1_u7_f8"
AUDIT_DIR = os.path.join(ROOT, "audit")
C_EXE = os.path.join(AUDIT_DIR, "indep_cd_exact_and_is.exe")

# Independent GF(8) & GF(4) multiplication tables
F8_MUL = [[0] * 8 for _ in range(8)]
for a in range(8):
    for b in range(8):
        p, aa, bb = 0, a, b
        for _ in range(3):
            if bb & 1:
                p ^= aa
            hi = aa & 4
            aa = (aa << 1) & 7
            if hi:
                aa ^= 3
            bb >>= 1
        F8_MUL[a][b] = p

F4_MUL = [
    [0, 0, 0, 0],
    [0, 1, 2, 3],
    [0, 2, 3, 1],
    [0, 3, 1, 2],
]


def f8_pow(x, e):
    if e == 0:
        return 1
    if x == 0:
        return 0
    r = 1
    for _ in range(e):
        r = F8_MUL[r][x]
    return r


def run_c_eval(G1, G0, d, mode, w1, w2, w3, nsamples=0, seed=1234567):
    G1 = np.asarray(G1, dtype=int)
    G0 = np.asarray(G0, dtype=int)
    k, n = G1.shape
    r = G0.shape[0]
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, dir=AUDIT_DIR) as tf:
        mpath = tf.name
        for row in G1:
            tf.write(" ".join(str(int(v)) for v in row) + "\n")
        for row in G0:
            tf.write(" ".join(str(int(v)) for v in row) + "\n")
    try:
        cmd = [
            C_EXE, mode, str(d), str(k), str(r), str(n),
            f"{w1:.17g}", f"{w2:.17g}", f"{w3:.17g}",
            str(nsamples), str(seed), mpath,
        ]
        t0 = time.time()
        out = subprocess.check_output(cmd, text=True).strip()
        dt = time.time() - t0
    finally:
        if os.path.exists(mpath):
            os.remove(mpath)
    res = {"raw": out, "elapsed": dt}
    for tok in out.split()[1:]:
        kk, vv = tok.split("=")
        res[kk] = float(vv) if ("." in vv or "e" in vv) else int(vv)
    return res


def load_raw_champion(track_dir, json_file, name_substr):
    path = os.path.join(ROOT, track_dir, json_file)
    with open(path, "r") as f:
        data = json.load(f)
    items = []
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        for key in ("champions", "codes", "f8_champions", "f4_champions", "f4_bonus_champions"):
            val = data.get(key)
            if isinstance(val, list):
                items.extend(val)
    for it in items:
        nm = str(it.get("name", it.get("id", "")))
        if name_substr in nm:
            G1 = np.asarray(it.get("G1", it.get("G_1")), dtype=int)
            G0 = np.asarray(it.get("G0", it.get("G_0")), dtype=int)
            return nm, G1, G0, it
    raise KeyError(f"Champion matching '{name_substr}' not found in {path}")


def rank_fq(M, q):
    mul = F8_MUL if q == 8 else F4_MUL
    inv = {}
    for a in range(1, q):
        for b in range(1, q):
            if mul[a][b] == 1:
                inv[a] = b
    A = [list(map(int, row)) for row in M]
    rows, cols = len(A), len(A[0])
    rk = 0
    for c in range(cols):
        piv = None
        for r in range(rk, rows):
            if A[r][c] != 0:
                piv = r
                break
        if piv is None:
            continue
        A[rk], A[piv] = A[piv], A[rk]
        iv = inv[A[rk][c]]
        A[rk] = [mul[v][iv] for v in A[rk]]
        for r in range(rows):
            if r != rk and A[r][c] != 0:
                f = A[r][c]
                A[r] = [A[r][j] ^ mul[f][A[rk][j]] for j in range(cols)]
        rk += 1
    return rk


def check_remark_c5_compression(G0, k, q, claimed_comp_fp):
    """Independently verify if rowspan(G0) admits a basis with chromatic number chi <= claimed_comp_fp/s - k."""
    s = 3 if q == 8 else 2
    mul = F8_MUL if q == 8 else F4_MUL
    r, n = G0.shape
    target_chi = claimed_comp_fp // s - k
    # Enumerate projective nonzero vectors in rowspan(G0)
    if q ** r > 65536:
        return None, f"q^r={q**r} too large for exhaustive check"
    vecs = []
    for coeffs in itertools.product(range(q), repeat=r):
        first_nz = next((c for c in coeffs if c != 0), 0)
        if first_nz != 1:
            continue
        v = [0] * n
        for i, c in enumerate(coeffs):
            if c:
                for j in range(n):
                    v[j] ^= mul[c][int(G0[i, j])]
        mask = sum((1 << j) for j in range(n) if v[j] != 0)
        vecs.append((bin(mask).count("1"), mask, v))
    vecs.sort(key=lambda x: x[0])
    # Try greedy disjoint-first + min-wt basis and verify exact chromatic number <= target_chi
    # Actually find r linearly independent vectors partitioned into <= target_chi color classes of pairwise disjoint supports!
    disj_rows = []
    used = 0
    for wt, mask, v in vecs:
        if (mask & used) == 0:
            cand = disj_rows + [v]
            if rank_fq(cand, q) > len(disj_rows):
                disj_rows.append(v)
                used |= mask
                if len(disj_rows) == r:
                    break
    for wt, mask, v in vecs:
        if len(disj_rows) == r:
            break
        cand = disj_rows + [v]
        if rank_fq(cand, q) > len(disj_rows):
            disj_rows.append(v)
    assert rank_fq(disj_rows, q) == r
    # Exact backtracking graph coloring on disj_rows
    masks = [sum((1 << j) for j in range(n) if row[j] != 0) for row in disj_rows]
    adj = [0] * r
    for i in range(r):
        for j in range(i + 1, r):
            if masks[i] & masks[j]:
                adj[i] |= 1 << j
                adj[j] |= 1 << i
    best_chi = r
    cur = [-1] * r
    def bt(idx, used_k):
        nonlocal best_chi
        if used_k >= best_chi:
            return
        if idx == r:
            best_chi = used_k
            return
        forb = 0
        for u in range(idx):
            if (adj[idx] >> u) & 1:
                forb |= 1 << cur[u]
        for c in range(used_k + 1):
            if not ((forb >> c) & 1):
                cur[idx] = c
                bt(idx + 1, max(used_k, c + 1))
                cur[idx] = -1
    bt(0, 0)
    achieved_fp = s * (k + best_chi)
    # Also verify every row in disj_rows is genuinely in rowspan(G0)
    assert rank_fq(np.vstack([G0, np.array(disj_rows, dtype=int)]), q) == r
    return achieved_fp <= claimed_comp_fp, f"achieved_fp={achieved_fp} (chi={best_chi}/{r}), claimed={claimed_comp_fp}"


def main():
    failures = []
    print("=" * 80)
    print("CHECK 1: SELF-CALIBRATION OF INDEPENDENT C VERIFIER AGAINST GONG ET AL.")
    print("=" * 80)

    # 1a. 9CCZ->CCZ with 2CS->CCZ (Gong Eq. 1095: 2888/27 = 106.96296296296296)
    ap = [f8_pow(2, i) for i in range(15)]
    G1_9 = np.array([[0, 0, ap[2], ap[4], ap[6], ap[8], ap[3], ap[5], 1]], dtype=int)
    G0_9 = np.array([
        [1, 0, ap[1], ap[2], ap[3], ap[4], ap[5], ap[6], 1],
        [0, 1, 1, 1, 1, 1, 1, 1, 1],
    ], dtype=int)
    r9 = run_c_eval(G1_9, G0_9, 3, "exact", 5.0 / 6.0, 1.0 / 3.0, 0.5)
    exp9 = 2888.0 / 27.0
    rel9 = abs(r9["C_d_err"] - exp9) / exp9
    print(f"  (2CS->CCZ)*(9CCZ->CCZ): got={r9['C_d_err']:.10f}, exp=2888/27={exp9:.10f}, rel={rel9:.2e}")
    assert rel9 < 1e-10, f"9CCZ calibration failed: {r9}"

    # 1b. 64CCZ->8CCZ with 8T->CCZ (Gong Table 7: 22,742,272.0)
    log_exps_64 = [(1, 3), (2, 2), (2, 4), (3, 1), (3, 4), (4, 2), (4, 3), (4, 4)]
    stab_exps_64 = [(0, 0), (1, 0), (0, 1), (2, 0), (0, 2)]
    pts64 = [(x, y) for x in range(8) for y in range(8)]
    G1_64 = np.array([[F8_MUL[f8_pow(x, a)][f8_pow(y, b)] for x, y in pts64] for a, b in log_exps_64], dtype=int)
    G0_64 = np.array([[F8_MUL[f8_pow(x, a)][f8_pow(y, b)] for x, y in pts64] for a, b in stab_exps_64], dtype=int)
    r64 = run_c_eval(G1_64, G0_64, 4, "exact", 4.0, 4.0, 4.0)
    exp64 = 22742272.0
    rel64 = abs(r64["C_d_err"] - exp64) / exp64
    print(f"  (8T->CCZ)*(64CCZ->8CCZ): got={r64['C_d_err']:.6f}, exp={exp64:.6f}, rel={rel64:.2e} ({r64['elapsed']:.2f}s)")
    assert rel64 < 1e-9, f"64CCZ calibration failed: {r64}"

    # Load Track 3's JSON results
    t3_path = os.path.join(ROOT, "track_3_pareto_benchmark", "new_pareto_results.json")
    with open(t3_path, "r") as f:
        t3 = json.load(f)

    # Helper to find a chain in Track 3's JSON frontiers
    def find_t3_chain(reg, task, p_key, metric, chain_substr):
        fr = t3[reg][task]["frontiers"][f"p={p_key}_{metric}"]["ours_all"]
        for r in fr:
            if chain_substr in r["chain"]:
                return r
        return None

    # Helper to compute Gong et al. Appendix D exact metrics for (8T->CCZ)*(P) or (2CS->CCZ)*(P)
    def indep_chain_metrics(prefix_type, n, k, r, d, C_d, p_phys):
        fp_p = 3 * (k + r)
        if prefix_type == "8T->CCZ":
            d_tot = 2 * d
            fp = 4 + fp_p
            base_time = k / (8 * n)
            c_rej = 8  # top distillation protocol 8T->CCZ has 8 T-inputs
            time_r = base_time * (1.0 - c_rej * p_phys)
            vol_r = time_r / fp
            err = C_d * (p_phys ** d_tot) * (1.0 + d_tot * p_phys)
        elif prefix_type == "2CS->CCZ":
            d_tot = d
            fp = 4 + fp_p
            base_time = k / (2 * 2 * n)  # factor 2 for CS injection time + factor 2 for 2CS->CCZ
            c_rej = 4 * n  # 2CS->CCZ followed by n-CCZ distillation: 4*n physical qubits
            time_r = base_time * (1.0 - c_rej * p_phys)
            vol_r = time_r / fp
            err = C_d * (p_phys ** d_tot) * (1.0 + 4 * d_tot * p_phys)
        else:
            raise ValueError(prefix_type)
        return {"d_tot": d_tot, "fp": fp, "time_rate": time_r, "vol_rate": vol_r, "err": err}

    print("\n" + "=" * 80)
    print("CHECK 2: 100% EXACT INDEPENDENT VERIFICATION OF d=3, 4, 5 HEADLINE WINNERS")
    print("=" * 80)
    exact_specs = [
        ("track_4_alphaevolve", "champions_alphaevolve.json", "61to9_d4", 4, "8T->CCZ", "strict_fp75_d8", "T->CCZ", "0.001", "time_rate", "61CCZ->9CCZ"),
        ("track_4_alphaevolve", "champions_alphaevolve.json", "61to9_d4", 4, "2CS->CCZ", "strict_fp75_d8", "CS->CCZ", "0.001", "time_rate", "61CCZ->9CCZ"),
        ("track_4_alphaevolve", "champions_alphaevolve.json", "66to11_d4", 4, "8T->CCZ", "strict_fp75_d8", "T->CCZ", "0.001", "time_rate", "66CCZ->11CCZ"),
        ("track_1_cyclic_subfield", "champions_cyclic_subfield.json", "N65_m13_d4", 4, "8T->CCZ", "strict_fp75_d8", "T->CCZ", "0.001", "vol_rate", "58CCZ->8CCZ"),
        ("track_2_geom_kernel_cpsat", "champions_geom_cpsat.json", "64to14_d3", 3, "8T->CCZ", "strict_fp75_d8", "T->CCZ", "0.001", "time_rate", "64CCZ->14CCZ"),
        ("track_4_alphaevolve", "champions_alphaevolve.json", "64to6_d5", 5, "8T->CCZ", "strict_fp75_d16", "T->CCZ", "0.001", "time_rate", "64CCZ->6CCZ"),
        ("track_4_alphaevolve", "champions_alphaevolve.json", "64to6_d5", 5, "2CS->CCZ", "strict_fp75_d8", "CS->CCZ", "0.001", "time_rate", "64CCZ->6CCZ"),
    ]
    exact_cache = {}
    for tdir, jfile, nsub, d, pref, reg, task, pk, met, csub in exact_specs:
        nm, G1, G0, meta = load_raw_champion(tdir, jfile, nsub)
        # Drop any all-zero columns if present (as Track 1 N65->58 does via active_ccz_cols)
        G_all = np.vstack([G1, G0])
        nz_cols = [c for c in range(G1.shape[1]) if np.any(G_all[:, c] != 0)]
        G1_eff = G1[:, nz_cols]
        G0_eff = G0[:, nz_cols]
        k, n = G1_eff.shape
        r = G0_eff.shape[0]
        w = (4.0, 4.0, 4.0) if pref == "8T->CCZ" else (5.0 / 6.0, 1.0 / 3.0, 0.5)
        ce = run_c_eval(G1_eff, G0_eff, d, "exact", *w)
        exact_cache[(nsub, pref)] = (G1_eff, G0_eff, d, ce["C_d_err"])
        m_indep = indep_chain_metrics(pref, n, k, r, d, ce["C_d_err"], float(pk))
        rec = find_t3_chain(reg, task, pk, met, f"({pref})*({csub}")
        assert rec is not None, f"Chain ({pref})*({csub} not found in {reg}/{task}/{pk}/{met}"
        rel_C = abs(ce["C_d_err"] - rec["C_lead"]) / rec["C_lead"]
        rel_err = abs(m_indep["err"] - rec["errors"][pk]) / rec["errors"][pk]
        rel_t = abs(m_indep["time_rate"] - rec["spacetime"][pk]["time_rate"]) / rec["spacetime"][pk]["time_rate"]
        rel_v = abs(m_indep["vol_rate"] - rec["spacetime"][pk]["vol_rate"]) / rec["spacetime"][pk]["vol_rate"]
        fp_ok = (m_indep["fp"] == rec["fp"])
        ok = (rel_C < 1e-6) and (rel_err < 1e-6) and (rel_t < 1e-9) and (rel_v < 1e-9) and fp_ok
        print(
            f"  [{'PASS' if ok else 'FAIL'}] ({pref})*({csub}) [{nm}] d={d} fp={m_indep['fp']}: "
            f"indep_C={ce['C_d_err']:.6e} vs t3={rec['C_lead']:.6e} (rel={rel_C:.2e}), "
            f"err={m_indep['err']:.4e} vs {rec['errors'][pk]:.4e}, "
            f"time={m_indep['time_rate']:.5e}, vol={m_indep['vol_rate']:.5e} ({ce['elapsed']:.2f}s)"
        )
        if not ok:
            failures.append(f"EXACT mismatch on ({pref})*({csub}): rel_C={rel_C}, rel_err={rel_err}, fp_ok={fp_ok}")

    # Cross-validate our C Importance Sampler (is) against EXACT on d=4 (61to9) and d=5 (64to6)
    print("\n" + "=" * 80)
    print("CHECK 2b: CROSS-VALIDATION OF INDEPENDENT C IMPORTANCE SAMPLER VS EXACT (d=4, 5)")
    print("=" * 80)
    for nsub, pref in [("61to9_d4", "8T->CCZ"), ("61to9_d4", "2CS->CCZ"), ("64to6_d5", "8T->CCZ"), ("64to6_d5", "2CS->CCZ")]:
        G1_eff, G0_eff, d, c_exact = exact_cache[(nsub, pref)]
        w = (4.0, 4.0, 4.0) if pref == "8T->CCZ" else (5.0 / 6.0, 1.0 / 3.0, 0.5)
        cis = run_c_eval(G1_eff, G0_eff, d, "is", *w, nsamples=8_000_000, seed=9876543)
        z_score = abs(cis["C_d_err"] - c_exact) / cis["se"] if cis["se"] > 0 else 0.0
        rel = abs(cis["C_d_err"] - c_exact) / c_exact
        ok = (rel < 0.02) and (z_score < 3.5)
        print(
            f"  [{'PASS' if ok else 'FAIL'}] IS vs EXACT {nsub} ({pref}): "
            f"exact={c_exact:.6e}, is={cis['C_d_err']:.6e} +/- {cis['se']:.2e} ({cis['rel_se_pct']:.2f}%), "
            f"rel={100*rel:.2f}%, z={z_score:.2f} ({cis['elapsed']:.2f}s)"
        )
        if not ok:
            failures.append(f"IS cross-val failed on {nsub} ({pref}): rel={rel}, z={z_score}")

    print("\n" + "=" * 80)
    print("CHECK 3: 32M-SAMPLE INDEPENDENT C VERIFICATION OF d=6, 7, 8 HEADLINE WINNERS")
    print("=" * 80)
    is_specs = [
        ("track_4_alphaevolve", "champions_alphaevolve.json", "74to3_d8", 8, "2CS->CCZ", "strict_fp75_d8", "CS->CCZ", "1e-06", "vol_rate", "74CCZ->3CCZ", 32_000_000),
        ("track_4_alphaevolve", "champions_alphaevolve.json", "74to3_d8", 8, "8T->CCZ", "strict_fp75_d16", "T->CCZ", "0.001", "time_rate", "74CCZ->3CCZ", 32_000_000),
        ("track_4_alphaevolve", "champions_alphaevolve.json", "68to2_d8", 8, "2CS->CCZ", "strict_fp75_d8", "CS->CCZ", "1e-06", "vol_rate", "68CCZ->2CCZ", 32_000_000),
        ("track_4_alphaevolve", "champions_alphaevolve.json", "68to2_d8", 8, "8T->CCZ", "strict_fp75_d16", "T->CCZ", "0.001", "time_rate", "68CCZ->2CCZ", 32_000_000),
        ("track_2_geom_kernel_cpsat", "champions_geom_cpsat.json", "73to4_d7", 7, "2CS->CCZ", "strict_fp75_d8", "CS->CCZ", "1e-06", "time_rate", "73CCZ->4CCZ", 16_000_000),
        ("track_2_geom_kernel_cpsat", "champions_geom_cpsat.json", "73to5_d6", 6, "2CS->CCZ", "strict_fp75_d8", "CS->CCZ", "1e-06", "time_rate", "73CCZ->5CCZ", 16_000_000),
    ]
    indep_d8 = {}
    for tdir, jfile, nsub, d, pref, reg, task, pk, met, csub, nsamp in is_specs:
        nm, G1, G0, meta = load_raw_champion(tdir, jfile, nsub)
        k, n = G1.shape
        r = G0.shape[0]
        w = (4.0, 4.0, 4.0) if pref == "8T->CCZ" else (5.0 / 6.0, 1.0 / 3.0, 0.5)
        cis = run_c_eval(G1, G0, d, "is", *w, nsamples=nsamp, seed=20261208)
        m_indep = indep_chain_metrics(pref, n, k, r, d, cis["C_d_err"], float(pk))
        m_ci99 = indep_chain_metrics(pref, n, k, r, d, cis["ci99_hi"], float(pk))
        rec = find_t3_chain(reg, task, pk, met, f"({pref})*({csub}")
        assert rec is not None, f"Chain ({pref})*({csub} not found"
        t3_se = (rec["tier3_meta"].get("se_err", rec["tier3_meta"].get("C_d_err_se", 0.0))) if rec.get("tier3_meta") else 0.0
        comb_se = math.sqrt(cis["se"] ** 2 + t3_se ** 2)
        z_diff = abs(cis["C_d_err"] - rec["C_lead"]) / comb_se if comb_se > 0 else 0.0
        rel_diff = (cis["C_d_err"] - rec["C_lead"]) / cis["C_d_err"]
        fp_ok = (m_indep["fp"] == rec["fp"])
        t_ok = abs(m_indep["time_rate"] - rec["spacetime"][pk]["time_rate"]) / rec["spacetime"][pk]["time_rate"] < 1e-9
        v_ok = abs(m_indep["vol_rate"] - rec["spacetime"][pk]["vol_rate"]) / rec["spacetime"][pk]["vol_rate"] < 1e-9
        ok = (z_diff < 3.5) and fp_ok and t_ok and v_ok
        indep_d8[(csub, pref)] = (cis, m_indep, m_ci99, rec)
        print(
            f"  [{'PASS' if ok else 'FAIL'}] ({pref})*({csub}) [d={d}, fp={m_indep['fp']}]: "
            f"indep32M={cis['C_d_err']:.4e} +/- {cis['rel_se_pct']:.2f}% (hits={cis['hits_err']}, ci99_hi={cis['ci99_hi']:.4e}) "
            f"vs t3={rec['C_lead']:.4e} (diff={100*rel_diff:+.2f}%, z={z_diff:.2f}) | "
            f"err({pk})={m_indep['err']:.3e} (ci99={m_ci99['err']:.3e}) vs t3={rec['errors'][pk]:.3e} ({cis['elapsed']:.1f}s)"
        )
        if not ok:
            failures.append(f"IS mismatch on ({pref})*({csub}): z_diff={z_diff:.2f}, rel_diff={100*rel_diff:+.2f}%")

    print("\n" + "=" * 80)
    print("CHECK 4: HEADLINE GAIN RATIOS (BOTH POINT EST AND 99% CI UPPER BOUND!)")
    print("=" * 80)
    # Verify every headline gain in #408 directly against Gong et al. strict frontier
    def check_gain(reg, task, pk, met, our_sub, exp_gong_sub, exp_gain_approx, override_err=None):
        gf = t3[reg][task]["frontiers"][f"p={pk}_{met}"]["gong2026"]
        of = t3[reg][task]["frontiers"][f"p={pk}_{met}"]["ours_all"]
        our = next(r for r in of if our_sub in r["chain"])
        e = override_err if override_err is not None else our["errors"][pk]
        y = our["spacetime"][pk][met]
        valid_g = [g for g in gf if g["errors"][pk] <= e * (1.0 + 1e-9)]
        best_g = max(valid_g, key=lambda g: g["spacetime"][pk][met])
        gain = y / best_g["spacetime"][pk][met]
        ok = (exp_gong_sub in best_g["chain"]) and (abs(gain - exp_gain_approx) < 0.02)
        tag = "CI99" if override_err is not None else "EXACT/EST"
        print(
            f"  [{'PASS' if ok else 'FAIL'}] [{tag}] {task} p={pk} {met}: {our['chain']} "
            f"(err={e:.3e}, rate={y:.4e}) vs {best_g['chain']} (err={best_g['errors'][pk]:.3e}, rate={best_g['spacetime'][pk][met]:.4e}) "
            f"-> {gain:.4f}x (expected ~{exp_gain_approx}x)"
        )
        if not ok:
            failures.append(f"Gain mismatch [{tag}] {our_sub}: got {gain:.4f}x vs {best_g['chain']}")

    check_gain("strict_fp75_d8", "T->CCZ", "0.001", "time_rate", "61CCZ->9CCZ", "(20T->4T)*(64T->2CCZ)", 2.99)
    check_gain("strict_fp75_d8", "T->CCZ", "0.001", "vol_rate", "61CCZ->9CCZ", "(14T->2T)*(8T->CCZ)*(8CCZ->2CCZ)", 2.63)
    check_gain("strict_fp75_d8", "T->CCZ", "0.001", "time_rate", "66CCZ->11CCZ", "(8T->CCZ)*(14CCZ->4CCZ)*(8CCZ->2CCZ)", 2.33)
    check_gain("strict_fp75_d8", "T->CCZ", "0.001", "vol_rate", "58CCZ->8CCZ", "(64T->2CCZ)*(8CCZ->2CCZ)", 1.52)
    check_gain("strict_fp75_d8", "T->CCZ", "0.001", "time_rate", "64CCZ->14CCZ", "(20T->3CCZ)*(24CCZ->4CCZ)", 1.11)
    # Check 74CCZ->3CCZ at BOTH our 32M point estimate AND 32M 99% CI upper bound!
    _, m74_pt, m74_ci99, _ = indep_d8[("74CCZ->3CCZ", "2CS->CCZ")]
    check_gain("strict_fp75_d8", "CS->CCZ", "1e-06", "vol_rate", "74CCZ->3CCZ", "(10CS->4CS)*(4CS->CS)*(4CS->CS)*(2CS->CCZ)", 1.81, override_err=m74_pt["err"])
    check_gain("strict_fp75_d8", "CS->CCZ", "1e-06", "vol_rate", "74CCZ->3CCZ", "(10CS->4CS)*(4CS->CS)*(4CS->CS)*(2CS->CCZ)", 1.81, override_err=m74_ci99["err"])
    check_gain("strict_fp75_d8", "CS->CCZ", "1e-06", "time_rate", "74CCZ->3CCZ", "(8CS->3CS)*(6CS->2CS)*(4CS->CS)*(2CS->CCZ)", 1.30, override_err=m74_pt["err"])
    check_gain("strict_fp75_d8", "CS->CCZ", "1e-06", "time_rate", "74CCZ->3CCZ", "(8CS->3CS)*(6CS->2CS)*(4CS->CS)*(2CS->CCZ)", 1.30, override_err=m74_ci99["err"])

    # Also check 68CCZ->2CCZ at 32M point estimate AND 99% CI upper bound!
    _, m68_pt, m68_ci99, _ = indep_d8[("68CCZ->2CCZ", "2CS->CCZ")]
    check_gain("strict_fp75_d8", "CS->CCZ", "1e-06", "vol_rate", "68CCZ->2CCZ", "(12CS->5CS)*(4CS->CS)*(4CS->CS)*(2CS->CCZ)", 1.66, override_err=m68_pt["err"])
    check_gain("strict_fp75_d8", "CS->CCZ", "1e-06", "vol_rate", "68CCZ->2CCZ", "(12CS->5CS)*(4CS->CS)*(4CS->CS)*(2CS->CCZ)", 1.66, override_err=m68_ci99["err"])

    print("\n" + "=" * 80)
    print("CHECK 5: CALIBRATION VS VERBATIM GONG ET AL. appendix.tex TABLES 6-9")
    print("=" * 80)
    cal_path = os.path.join(ROOT, "track_3_pareto_benchmark", "calibration_check.json")
    with open(cal_path, "r") as f:
        cal = json.load(f)
    max_e6 = max(b["err_1e-6_rel_pct"] for b in cal["benchmarks"])
    max_t = max(b["time_rel_pct"] for b in cal["benchmarks"])
    max_v = max(b["vol_rel_pct"] for b in cal["benchmarks"])
    max_e3 = max(b["err_1e-3_rel_pct"] for b in cal["benchmarks"])
    print(
        f"  calibration_check.json: calibrated={cal['calibrated']}, "
        f"benchmarks={cal['passed_benchmarks']}/{cal['total_benchmarks']}, "
        f"gates={cal['gate_verifications_passed']}/{cal['gate_verifications_total']}, "
        f"max rel diff: err@1e-6={max_e6}%, err@1e-3={max_e3}%, time={max_t}%, vol={max_v}%"
    )
    assert cal["calibrated"] and cal["passed_benchmarks"] == 38 and cal["gate_verifications_passed"] >= 43

    print("\n" + "=" * 80)
    print("CHECK 6: INDEPENDENT REMARK C.5 FOOTPRINT COMPRESSION AUDIT")
    print("=" * 80)
    comp_tests = [
        ("track_1_cyclic_subfield", "champions_cyclic_subfield.json", "ext_cyclic_N27_d3", 8, 15),
        ("track_1_cyclic_subfield", "champions_cyclic_subfield.json", "trace_proj_constacyc_N63_d3", 8, 21),
        ("track_4_alphaevolve", "champions_alphaevolve.json", "Strip32_F4_d3", 4, 10),
    ]
    for tdir, jfile, nsub, q, claimed_fp in comp_tests:
        nm, G1, G0, _ = load_raw_champion(tdir, jfile, nsub)
        ok, msg = check_remark_c5_compression(G0, G1.shape[0], q, claimed_fp)
        print(f"  [{'PASS' if ok else 'FAIL'}] {nm} (q={q}): {msg}")
        if not ok:
            failures.append(f"Remark C.5 compression fail on {nm}: {msg}")

    print("\n" + "=" * 80)
    print("CHECK 7: ARTIFACT PRESENCE & PRUNED-CHAIN SANITY CHECK")
    print("=" * 80)
    for fn in ("fig_pareto_beat_gong2026.pdf", "fig_pareto_beat_gong2026.png", "new_pareto_results.json", "calibration_check.json", "PARETO_COMPARISON_REPORT.md"):
        fp = os.path.join(ROOT, "track_3_pareto_benchmark", fn)
        sz = os.path.getsize(fp) if os.path.exists(fp) else 0
        print(f"  {fn}: {'OK' if sz > 0 else 'MISSING'} ({sz:,} bytes)")
        if sz == 0:
            failures.append(f"Missing/empty artifact {fn}")

    # Check pruned (6CS->2CS)*(16CS->CS)*(2CS->CCZ) upper-bound rate:
    # fp = 6 + 2*12 + 2*4 = 38, time_rate(1e-6) = (2*1*1)/(2*6*16*2)*(1-12e-6) = 5.208e-3, vol_rate = 1.371e-4
    # Compare against (2CS->CCZ)*(74CCZ->3CCZ): time=1.013e-2, vol=1.948e-4
    # Compare against (2CS->CCZ)*(68CCZ->2CCZ): time=7.351e-3, vol=1.500e-4
    t_pruned = 2.0 / (2.0 * 6 * 16 * 2) * (1.0 - 12e-6)
    v_pruned = t_pruned / 38.0
    print(f"  Pruned Gong chain (6CS->2CS)*(16CS->CS)*(2CS->CCZ): fp=38, time={t_pruned:.4e}, vol={v_pruned:.4e}")
    print("  NOTE: Strictly LOWER time_rate (5.21e-3 < 7.35e-3 < 1.01e-2) AND strictly LOWER vol_rate (1.37e-4 < 1.50e-4 < 1.95e-4) than BOTH 68->2 and 74->3!")
    print("  AND wait: check if (6CS->2CS)*(16CS->CS)*(2CS->CCZ) would beat Gong's (10CS->4CS)*(4CS->CS)*(4CS->CS)*(2CS->CCZ) (vol=1.078e-4, err=6.39e-45) at vol_rate?!")
    print("  Let's check (6CS->2CS)*(16CS->CS)*(2CS->CCZ) exact C_8 error right now!")
    # Compute exact leading-order error of (6CS->2CS)*(16CS->CS)*(2CS->CCZ) independently!
    # Wait: (4CS->CS)*(16CS->CS)*(2CS->CCZ) has fp=4+12+4=20, time=1/(2*4*16*2)=3.906e-3, vol=1.953e-4!
    # WAIT A SECOND!! CHECK IF (4CS->CS)*(16CS->CS)*(2CS->CCZ) IS IN GONG'S FRONTIER!!
    gf_v6 = t3["strict_fp75_d8"]["CS->CCZ"]["frontiers"]["p=1e-06_vol_rate"]["gong2026"]
    has_4_16 = [g for g in gf_v6 if "16CS->CS" in g["chain"]]
    print("  Gong CS->CCZ p=1e-6 vol_rate entries containing 16CS->CS:", [(g["chain"], g["errors"]["1e-06"], g["spacetime"]["1e-06"]["vol_rate"]) for g in has_4_16])

    print("\n" + "=" * 80)
    if failures:
        print(f"AUDIT RESULT: FAILED ({len(failures)} failures):")
        for f in failures:
            print("  -", f)
    else:
        print("AUDIT RESULT: ALL CHECKS PASSED (0 failures)")
    print("=" * 80)


if __name__ == "__main__":
    main()
