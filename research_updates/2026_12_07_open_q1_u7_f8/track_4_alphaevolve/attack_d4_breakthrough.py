"""attack_d4_breakthrough.py — Attack #1 (v2 with EXACT projective scaling lambda_i!) to SHATTER d=4 rate 1/8!

Math check for projective action M * p_i = lam_i * p_{perm[i]}:
  - deg_mod = 1 (Q^-(3,8), Tits): (M G0)_{a,i} = lam_i * G0_{a, perm[i]}
      => v'[perm[i]] = lam_i^6 * v[i] = lam_i^{-1} * v[i]!
  - deg_mod = 2 (P^2 deg=2): (M G0)_{a,i} = lam_i^2 * G0_{a, perm[i]}
      => v'[perm[i]] = lam_i^5 * v[i]!
  - Affine A^2(F_8): lam_i = 1 everywhere => v'[perm[i]] = v[i]!
"""
import os, sys, time, json, itertools
import numpy as np

T4_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, T4_DIR)
from ae_core import (harvest_c, extend_with_cpsat, full_verify, F8, T2_DIR,
                     normalize_rows, check_valid)
from baselines import projective_points, eval_affine_monomials
from attack_p2_and_ovoids import eval_proj_monomials_fast
from kernel_search import linear_kernel


def normalize_proj_pt_with_scale(p):
    """Return (norm_tuple, scale) such that p = scale * norm_tuple."""
    for x in p:
        if x:
            s = int(x)
            inv = F8.inv[s]
            return tuple(int(F8.mul[inv, int(y)]) for y in p), s
    return None, 0


def make_perm_map(pts):
    """Map normalized projective point -> (index, rep_scale_of_stored_pt)."""
    mp = {}
    for i, p in enumerate(pts):
        key, sc = normalize_proj_pt_with_scale(p)
        mp[key] = (i, sc)
    return mp


def apply_gl_action(pts, pt_map, M):
    """Apply M in GL(d, 8) to pts; return (perm, lam) where M * pts[i] = lam[i] * pts[perm[i]], else None."""
    n, d = pts.shape
    perm = np.empty(n, dtype=np.int32)
    lam = np.empty(n, dtype=np.uint8)
    for i in range(n):
        q = [0] * d
        for r in range(d):
            s = 0
            for c in range(d):
                s ^= int(F8.mul[M[r, c], pts[i, c]])
            q[r] = s
        key, sc_q = normalize_proj_pt_with_scale(q)
        hit = pt_map.get(key)
        if hit is None:
            return None
        j, sc_j = hit
        # q = sc_q * key, pts[j] = sc_j * key  =>  q = (sc_q / sc_j) * pts[j]
        perm[i] = j
        lam[i] = F8.mul[sc_q, F8.inv[sc_j]]
    return perm, lam


def transform_vectors(V, perm, lam, deg_mod=1):
    """Map V (K x n) under (perm, lam): v'[perm[i]] = lam[i]^(-deg_mod mod 7) * v[i]."""
    exp = (-deg_mod) % 7
    scale = F8.pw(lam, exp)  # length n
    out = np.empty_like(V)
    out[:, perm] = F8.mul[V, scale[None, :]]
    return out


def mmul_f8(A, B):
    d = A.shape[0]
    C = np.zeros((d, d), dtype=np.uint8)
    for i in range(d):
        for j in range(d):
            s = 0
            for k in range(d):
                s ^= int(F8.mul[A[i, k], B[k, j]])
            C[i, j] = s
    return C


def qminus_actions(qm_pts, n_rand=500):
    pt_map = make_perm_map(qm_pts)
    trans_M = []
    for a in range(8):
        for b in range(8):
            c0 = int(F8.mul[a, a]) ^ int(F8.mul[a, b]) ^ int(F8.mul[b, b])
            M = np.array([[1,0,0,0],[c0,1,b,a],[a,0,1,0],[b,0,0,1]], dtype=np.uint8)
            if apply_gl_action(qm_pts, pt_map, M) is not None:
                trans_M.append(M)
    swap_M = np.array([[0,1,0,0],[1,0,0,0],[0,0,1,0],[0,0,0,1]], dtype=np.uint8)
    dil_M = [np.diag([c, F8.inv[c], 1, 1]).astype(np.uint8) for c in range(1, 8)]
    rot_M = []
    for a in range(8):
        for b in range(8):
            for c in range(8):
                for d in range(8):
                    if (int(F8.mul[a, d]) ^ int(F8.mul[b, c])) == 0: continue
                    if (int(F8.mul[a, a]) ^ int(F8.mul[a, c]) ^ int(F8.mul[c, c])) == 1 and \
                       (int(F8.mul[b, b]) ^ int(F8.mul[b, d]) ^ int(F8.mul[d, d])) == 1 and \
                       (int(F8.mul[a, d]) ^ int(F8.mul[b, c])) == 1:
                        rot_M.append(np.array([[1,0,0,0],[0,1,0,0],[0,0,a,b],[0,0,c,d]], dtype=np.uint8))
    acts = [apply_gl_action(qm_pts, pt_map, M) for M in trans_M]
    rng = np.random.default_rng(11)
    for _ in range(n_rand):
        M1 = trans_M[int(rng.integers(len(trans_M)))]
        M2 = trans_M[int(rng.integers(len(trans_M)))]
        Md = dil_M[int(rng.integers(len(dil_M)))]
        Mr = rot_M[int(rng.integers(len(rot_M)))]
        M = mmul_f8(mmul_f8(M1, swap_M), mmul_f8(M2, mmul_f8(Md, Mr)))
        a = apply_gl_action(qm_pts, pt_map, M)
        if a is not None:
            acts.append(a)
    return acts


def sz8_actions(tits_pts, n_rand=500):
    pt_map = make_perm_map(tits_pts)
    trans_M = []
    for a in range(8):
        for b in range(8):
            a4, a5, a6, b4 = F8.powt[a, 4], F8.powt[a, 5], F8.powt[a, 6], F8.powt[b, 4]
            c0 = int(F8.mul[a, b]) ^ int(a6) ^ int(b4)
            cx = int(b) ^ int(a5)
            M = np.array([[1,0,0,0],[a,1,0,0],[b,a4,1,0],[c0,cx,a,1]], dtype=np.uint8)
            if apply_gl_action(tits_pts, pt_map, M) is not None:
                trans_M.append(M)
    dil_M = [np.diag([1, c, int(F8.powt[c, 5]), int(F8.powt[c, 6])]).astype(np.uint8) for c in range(1, 8)]
    tau_M = None
    for perm4 in itertools.permutations(range(4)):
        if perm4[0] == 0: continue
        M = np.zeros((4, 4), dtype=np.uint8)
        for r, c in enumerate(perm4): M[r, c] = 1
        if apply_gl_action(tits_pts, pt_map, M) is not None:
            tau_M = M; break
    acts = [apply_gl_action(tits_pts, pt_map, M) for M in trans_M]
    rng = np.random.default_rng(7)
    if tau_M is not None:
        for _ in range(n_rand):
            M1 = trans_M[int(rng.integers(len(trans_M)))]
            M2 = trans_M[int(rng.integers(len(trans_M)))]
            Md = dil_M[int(rng.integers(len(dil_M)))]
            M = mmul_f8(mmul_f8(M1, tau_M), mmul_f8(M2, Md))
            a = apply_gl_action(tits_pts, pt_map, M)
            if a is not None:
                acts.append(a)
    return acts


def agl2_actions(n_rand=600):
    pts, _, _ = eval_affine_monomials(F8, 2)
    pt_map = {(int(p[0]), int(p[1])): i for i, p in enumerate(pts)}
    rng = np.random.default_rng(19)
    acts = []
    # All 64 translations
    for a in range(8):
        for b in range(8):
            perm = np.array([pt_map[(int(p[0]) ^ a, int(p[1]) ^ b)] for p in pts], dtype=np.int32)
            acts.append((perm, np.ones(64, dtype=np.uint8)))
    for _ in range(n_rand):
        while True:
            M = rng.integers(0, 8, size=(2, 2), dtype=np.uint8)
            if (int(F8.mul[M[0, 0], M[1, 1]]) ^ int(F8.mul[M[0, 1], M[1, 0]])) != 0:
                break
        t = rng.integers(0, 8, size=2, dtype=np.uint8)
        perm = np.empty(64, dtype=np.int32)
        for i, (x, y) in enumerate(pts):
            nx = int(F8.mul[M[0, 0], x]) ^ int(F8.mul[M[0, 1], y]) ^ int(t[0])
            ny = int(F8.mul[M[1, 0], x]) ^ int(F8.mul[M[1, 1], y]) ^ int(t[1])
            perm[i] = pt_map[(nx, ny)]
        acts.append((perm, np.ones(64, dtype=np.uint8)))
    return acts


def pgl3_actions(p2_pts, n_rand=600):
    pt_map = make_perm_map(p2_pts)
    rng = np.random.default_rng(23)
    acts = []
    for _ in range(n_rand):
        while True:
            M = rng.integers(0, 8, size=(3, 3), dtype=np.uint8)
            if F8.rank(M) == 3:
                break
        a = apply_gl_action(p2_pts, pt_map, M)
        if a is not None:
            acts.append(a)
    return acts


def test_orbit_mis(name, G0, seeds, actions, deg_mod, mon_G1, wmax=5):
    print(f"\n=== ORBIT MIS: {name} (n={G0.shape[1]}, r={len(G0)}, seeds={len(seeds)}, actions={len(actions)}) ===", flush=True)
    # Verify scaling on first 5 actions!
    ok_check = 0
    for perm, lam in actions[:5]:
        tv = transform_vectors(seeds[:1], perm, lam, deg_mod=deg_mod)
        ok, _, _ = check_valid(F8, tv, G0)
        if ok: ok_check += 1
    print(f"  Projective scaling sanity check: {ok_check}/5 valid", flush=True)
    assert ok_check == 5, f"Scaling failed on {name}!"

    orb = [seeds]
    for perm, lam in actions:
        orb.append(transform_vectors(seeds, perm, lam, deg_mod=deg_mod))
    if mon_G1 is not None and len(mon_G1):
        orb.append(mon_G1)
    all_v = normalize_rows(np.vstack(orb))
    wts = np.count_nonzero(all_v, axis=1)
    uw, cnts = np.unique(wts, return_counts=True)
    print(f"  Total unique orbit vectors: {len(all_v)} | wt dist: {list(zip(uw[:6].tolist(), cnts[:6].tolist()))}", flush=True)

    best_G1 = mon_G1 if mon_G1 is not None else np.zeros((0, G0.shape[1]), dtype=np.uint8)
    min_w = int(uw[0])
    wmin_v = all_v[wts == min_w]
    order = np.argsort(wts)

    for label, sub in [
        (f"min_wt({min_w})_260", wmin_v[:260]),
        (f"min_wt({min_w})+mon", np.vstack([wmin_v[:240], mon_G1]) if mon_G1 is not None else wmin_v[:240]),
        ("lowest280_mix", all_v[order[:280]]),
    ]:
        if len(sub) == 0: continue
        t0 = time.time()
        cand = extend_with_cpsat(np.zeros((0, G0.shape[1]), dtype=np.uint8), G0, sub, time_limit=35, max_pool=280)
        res = full_verify(F8, cand, G0, wmax=wmax)
        print(f"    [{label:18s}] -> {G0.shape[1]}->{len(cand):2d} dZ={res.get('dZ')} rate={res.get('rate',0):.4f} "
              f"fp={res.get('fp')} gamma={res.get('gamma') or 0:.4f} ok={res.get('ok')} ({time.time()-t0:.1f}s)", flush=True)
        if res.get("ok") and isinstance(res.get("dZ"), int) and res["dZ"] >= 4 and len(cand) > len(best_G1):
            best_G1 = cand.copy()
    return best_G1


def beam_search_d4(name, G0, target_dZ=4, beam_w=4, max_k=12, sa_restarts=5000, sa_steps=3000, seed=1):
    n = G0.shape[1]
    r = len(G0)
    print(f"\n=== ALPHAEVOLVE MAX-DIMK BEAM SEARCH: {name} (n={n}, r={r}, beam={beam_w}) ===", flush=True)
    beam = [np.zeros((0, n), dtype=np.uint8)]
    best_G1 = np.zeros((0, n), dtype=np.uint8)

    for step in range(1, max_k + 1):
        t0 = time.time()
        next_cands = []
        seen_keys = set()
        for bi, G1 in enumerate(beam):
            M = np.vstack([G1, G0]) if len(G1) else G0
            ext1, dk, exh = harvest_c(M, threads=12, max_sol=200, sa_restarts=sa_restarts, sa_steps=sa_steps,
                                      want_even=0, max_wt=23 if step <= 4 else 0, seed=seed + step * 100 + bi * 7)
            ext2, _, _ = harvest_c(M, threads=12, max_sol=200, sa_restarts=sa_restarts // 2, sa_steps=sa_steps,
                                   want_even=0, max_wt=0, seed=seed + step * 100 + bi * 7 + 1)
            ext = normalize_rows(np.vstack([ext1, ext2])) if (len(ext1) and len(ext2)) else (ext1 if len(ext1) else ext2)
            if len(ext) == 0:
                continue
            if len(ext) >= 2:
                jumped = extend_with_cpsat(G1, G0, ext[:160], time_limit=10)
                if len(jumped) > len(best_G1):
                    res = full_verify(F8, jumped, G0, wmax=target_dZ + 1)
                    if res["ok"] and isinstance(res["dZ"], int) and res["dZ"] >= target_dZ:
                        best_G1 = jumped.copy()
                        print(f"  [step {step} bi={bi} CPSAT-JUMP] *** {n}->{len(best_G1)} dZ={res['dZ']} rate={res['rate']:.4f} fp={res['fp']} gamma={res['gamma']:.4f} ***", flush=True)
            wts = np.count_nonzero(ext, axis=1)
            order = np.argsort(wts)
            for idx_e in order[:min(30, len(order))]:
                v = ext[idx_e]
                G1_new = np.vstack([G1, v[None, :]]) if len(G1) else v[None, :]
                key = tuple(sorted(row.tobytes() for row in G1_new))
                if key in seen_keys: continue
                seen_keys.add(key)
                dim_rem = len(linear_kernel(np.vstack([G1_new, G0])))
                next_cands.append(((dim_rem, -int(wts[idx_e])), G1_new))
        if not next_cands:
            print(f"  [step {step}] Beam exhausted!", flush=True)
            break
        next_cands.sort(key=lambda x: x[0], reverse=True)
        beam = [x[1] for x in next_cands[:beam_w]]
        top_scores = [x[0] for x in next_cands[:min(4, len(next_cands))]]
        if len(beam[0]) > len(best_G1):
            res = full_verify(F8, beam[0], G0, wmax=target_dZ + 1)
            if res["ok"] and isinstance(res["dZ"], int) and res["dZ"] >= target_dZ:
                best_G1 = beam[0].copy()
        print(f"  [step {step:2d}] cands={len(next_cands):3d} top(dimK,-wt)={top_scores} best_k={len(best_G1)} ({time.time()-t0:.1f}s)", flush=True)
    return best_G1


def main():
    ov = np.load(os.path.join(T2_DIR, "lns_best_ovoids.npz"))
    r1 = np.load(os.path.join(T2_DIR, "lns_best_round1.npz"))
    pools = np.load(os.path.join(T4_DIR, "sparse_g0_pools.npz"))

    # 1. Q^-(3,8) d=4
    qm_pool = pools["qm_d4"]
    qm_seeds = qm_pool[np.count_nonzero(qm_pool, axis=1) <= 17][:8]
    qm_acts = qminus_actions(ov["qm_d4_G0"].T, n_rand=500)
    best_qm = test_orbit_mis("Q^-(3,8)_d4", ov["qm_d4_G0"], qm_seeds, qm_acts, 1, ov["qm_d4_G1"])

    # 2. Tits ovoid d=4
    tits_pool = pools["tits_d4"]
    tits_seeds = tits_pool[np.count_nonzero(tits_pool, axis=1) <= 15][:8]
    tits_acts = sz8_actions(ov["tits_d4_G0"].T, n_rand=500)
    best_tits = test_orbit_mis("Tits_d4", ov["tits_d4_G0"], tits_seeds, tits_acts, 1, ov["tits_d4_G1"])

    # 3. A^2(F_8) d=4
    a2_pool = pools["a2_d4"]
    a2_seeds = a2_pool[np.count_nonzero(a2_pool, axis=1) <= 23][:10]
    a2_acts = agl2_actions(n_rand=500)
    best_a2 = test_orbit_mis("A^2(F_8)_d4", r1["a2_d4_G0"], a2_seeds, a2_acts, 1, r1["a2_d4_G1"])

    # 4. P^2(F_8) deg=2 d=4
    p2 = projective_points(F8, 2)
    exps2, V2 = eval_proj_monomials_fast(F8, p2, deg_mod=2)
    idx2 = {e: i for i, e in enumerate(exps2)}
    S_p2_d4 = V2[[idx2[e] for e in exps2 if sum(e) == 2]]
    p2_pool = pools["p2_d4"]
    p2_seeds = p2_pool[np.count_nonzero(p2_pool, axis=1) == 19][:10]
    p2_acts = pgl3_actions(p2, n_rand=500)
    best_p2 = test_orbit_mis("P^2(F_8)_deg2_d4", S_p2_d4, p2_seeds, p2_acts, 2, None)

    # Save orbit breakthroughs immediately!
    np.savez(os.path.join(T4_DIR, "d4_orbit_round1.npz"),
             qm_G1=best_qm, qm_G0=ov["qm_d4_G0"],
             tits_G1=best_tits, tits_G0=ov["tits_d4_G0"],
             a2_G1=best_a2, a2_G0=r1["a2_d4_G0"],
             p2_G1=best_p2, p2_G0=S_p2_d4)
    print("\nSaved d4_orbit_round1.npz!", flush=True)

    # 5. Beam search on Q^-(3,8) and P^2_deg2_d4
    b_qm = beam_search_d4("Q^-(3,8)_d4", ov["qm_d4_G0"], target_dZ=4, beam_w=4, max_k=11, sa_restarts=5000, sa_steps=3000, seed=201)
    b_p2 = beam_search_d4("P^2(F_8)_deg2_d4", S_p2_d4, target_dZ=4, beam_w=4, max_k=12, sa_restarts=5000, sa_steps=3000, seed=203)
    np.savez(os.path.join(T4_DIR, "d4_beam_round1.npz"),
             qm_G1=b_qm, qm_G0=ov["qm_d4_G0"],
             p2_G1=b_p2, p2_G0=S_p2_d4)


if __name__ == "__main__":
    main()
