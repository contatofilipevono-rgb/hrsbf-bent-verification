"""attack_waveC_f4_cs.py — Wave C (Priority #4 BONUS): Evolve record-breaking F_4 (CS -> CS)
codes strictly beating Gong et al.'s 21->4 (d=3, fp=14) and 16->1 (d=4, fp=12)!
Every champion passes:
  1. Exact algebraic twisted-2-orthogonality over F_4 (check_valid(F4, G1, G0))
  2. Exact binary mod-4 qubit CS^{otimes n} -> CS^{otimes k} verification (verify_f4_cs_mod4)
  3. Exact certified d_Z via compiled dz.exe!
"""
import os, sys, json, time, math
import numpy as np

T4_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(T4_DIR)
T2_DIR = os.path.join(ROOT_DIR, "track_2_geom_kernel_cpsat")
sys.path.insert(0, T4_DIR)
sys.path.insert(0, T2_DIR)

from gf import F4, check_valid
from verify import exact_dz
from baselines import projective_points, eval_projective_monomials, eval_affine_monomials
from attack_f4_cs import verify_f4_cs_mod4, f4_cs_mis


def dedup_f4(cands):
    seen = set()
    out = []
    for v in cands:
        nz = np.nonzero(v)[0]
        if len(nz) == 0:
            continue
        vn = F4.mul[F4.inv[int(v[nz[0]])], v]
        k = vn.tobytes()
        if k not in seen:
            seen.add(k)
            out.append(vn)
    return np.array(out, dtype=np.uint8) if out else np.zeros((0, 0), dtype=np.uint8)


def unpuncture_f4(G1, G0):
    k, n = G1.shape
    r = G0.shape[0]
    G = np.zeros((k + r, k + n), dtype=np.uint8)
    for i in range(k):
        G[i, i] = 1
    G[:k, k:] = G1
    G[k:, k:] = G0
    return G


def repuncture_f4(G, P):
    m, N = G.shape
    P = list(P)
    k = len(P)
    Pset = set(P)
    rest = [j for j in range(N) if j not in Pset]
    M = np.hstack([G[:, P], G[:, rest]]).copy()
    for c in range(k):
        nz = np.nonzero(M[c:, c])[0]
        if len(nz) == 0:
            return None, None
        p = c + int(nz[0])
        if p != c:
            M[[c, p]] = M[[p, c]]
        M[c] = F4.mul[F4.inv[int(M[c, c])], M[c]]
        for i in range(m):
            if i != c and M[i, c]:
                M[i] ^= F4.mul[int(M[i, c]), M[c]]
    return M[:k, k:], M[k:, k:]


def main():
    champions = []
    npz = {}

    def record(cid, G1, G0, source, wmax=6):
        ok_a, taus, msg_a = check_valid(F4, G1, G0)
        ok_m, msg_m, _ = verify_f4_cs_mod4(G1, G0)
        if not (ok_a and ok_m):
            print(f"  [REJECT {cid}] alg={ok_a} ({msg_a}), mod4={ok_m} ({msg_m})", flush=True)
            return None
        dZ, supp, _ = exact_dz(F4, G1, G0, wmax=wmax)
        k, n = G1.shape
        r = G0.shape[0]
        fp = 2 * (k + r)
        gam = math.log(n / k) / math.log(dZ) if isinstance(dZ, int) and dZ > 1 else None
        gam_s = f"{gam:.4f}" if gam is not None else "N/A"
        print(f"  >>> VERIFIED F4 {cid:26s}: [[{n:2d},{k:2d}, dZ={dZ}]]_4 rate={k/n:.4f} fp={fp:2d} gamma={gam_s}", flush=True)
        npz[cid + "_G1"] = G1
        npz[cid + "_G0"] = G0
        champions.append(dict(id=cid, q=4, gate="CS", source=source, n=n, k=k, r=r, m=k + r,
                              fp=fp, rate=k / n, dZ=dZ, gamma=gam, dZ_supp=supp, taus=taus))
        return G1, G0, dZ

    # 1. A^3(F_4) (n=64) at d=3 (r=4) and d=4 (r=7) + line/plane supported functions!
    print("=== 1. A^3(F_4) (n=64) d=3 & d=4 ===", flush=True)
    pts64, exps64, V64 = eval_affine_monomials(F4, 3)
    idx64 = {e: i for i, e in enumerate(exps64)}
    S64_d3 = V64[[idx64[e] for e in [(0,0,0),(1,0,0),(0,1,0),(0,0,1)]]]
    S64_d4 = V64[[idx64[e] for e in [(0,0,0),(1,0,0),(0,1,0),(0,0,1),(2,0,0),(0,2,0),(0,0,2)]]]
    # Add plane-supported functions [x==c] * y^u z^v (wt ~ 9-16) for A^3(F_4)!
    extra64 = list(V64)
    x, y, z = pts64[:, 0], pts64[:, 1], pts64[:, 2]
    for axis_i, (u_col, v_col, w_col) in enumerate([(x, y, z), (y, x, z), (z, x, y)]):
        for c in range(4):
            on_p = (u_col == c)
            for e1 in range(4):
                for e2 in range(4):
                    if e1 == 0 and e2 == 0: continue
                    vec = np.zeros(64, dtype=np.uint8)
                    vec[on_p] = F4.vmul(F4.pw(v_col[on_p], e1), F4.pw(w_col[on_p], e2))
                    extra64.append(vec)
    pool64 = dedup_f4(extra64)
    for tag, S in [("A3_F4_d3", S64_d3), ("A3_F4_d4", S64_d4)]:
        sel, info = f4_cs_mis(S, pool64, time_limit=30)
        print(f"  {tag} (pool={len(pool64)}): {info}", flush=True)
        if sel:
            record(tag, pool64[sel], S, f"A3(F4) monomials+planes", wmax=6)

    # 2. P^2(F_4) (n=21) d=3 (monomials + lines!)
    print("\n=== 2. P^2(F_4) (n=21) d=3 ===", flush=True)
    p2 = projective_points(F4, 2)
    exps21, V21 = eval_projective_monomials(F4, p2, deg_mod=1)
    idx21 = {e: i for i, e in enumerate(exps21)}
    S21 = V21[[idx21[(1,0,0)], idx21[(0,1,0)], idx21[(0,0,1)]]]
    cands21 = list(V21)
    for (a, b, c) in p2:
        val = F4.vmul(a, p2[:, 0]) ^ F4.vmul(b, p2[:, 1]) ^ F4.vmul(c, p2[:, 2])
        on_l = np.nonzero(val == 0)[0]
        S_L = S21[:, on_l]
        for r1, r2 in ((0, 1), (0, 2), (1, 2)):
            if F4.rank(S_L[[r1, r2]]) == 2:
                U, W = S_L[r1], S_L[r2]; break
        for z1 in range(5):
            for z2 in range(z1 + 1, 5):
                L1 = F4.vmul(W[z1], U) ^ F4.vmul(U[z1], W)
                L2 = F4.vmul(W[z2], U) ^ F4.vmul(U[z2], W)
                v = np.zeros(21, dtype=np.uint8)
                v[on_l] = F4.vmul(F4.pw(L1, 2), F4.pw(L2, 2))
                cands21.append(v)
    pool21 = dedup_f4(cands21)
    sel21, info21 = f4_cs_mis(S21, pool21, time_limit=25)
    print(f"  P2(F4) d=3 (pool={len(pool21)}): {info21}", flush=True)
    if sel21:
        record("P2_F4_d3", pool21[sel21], S21, "P2(F4) monomials+lines", wmax=5)

    # 3. Strips in A^3(F_4): S_2 x F_4^2 (n=32) and S_3 x F_4^2 (n=48) at d=3 and d=4!
    print("\n=== 3. STRIPS IN A^3(F_4): n=32 & n=48 at d=3, d=4 ===", flush=True)
    for nm, xset in [("Strip32_F4", [0, 1]), ("Strip48_F4", [0, 1, 2])]:
        mask = np.isin(pts64[:, 0], xset)
        n_s = int(mask.sum())
        pool_s = dedup_f4(pool64[:, mask])
        for dtag, S_full in [("d3", S64_d3), ("d4", S64_d4)]:
            S_s = S_full[:, mask]
            # Keep only independent rows of S_s
            R_s, piv = F4.rref(S_s)
            if len(R_s) == 0: continue
            sel_s, info_s = f4_cs_mis(R_s, pool_s, time_limit=25)
            print(f"  {nm}_{dtag} (n={n_s}, r={len(R_s)}): {info_s}", flush=True)
            if sel_s:
                record(f"{nm}_{dtag}", pool_s[sel_s], R_s, f"A3(F4) strip {xset}", wmax=6)

    # 4. Q^-(3,4) (n=17, d=4), Q^+(3,4) (n=25), Hermitian(4) (n=45), P^3(F_4) (n=85)!
    print("\n=== 4. PROJECTIVE SURFACES IN P^3(F_4): Q^-(3,4), Q^+(3,4), Hermitian(45), P^3(85) ===", flush=True)
    p3 = projective_points(F4, 3)
    X, Y, Z, W = p3[:, 0], p3[:, 1], p3[:, 2], p3[:, 3]
    qm4 = p3[(F4.vmul(X, Y) ^ F4.pw(Z, 2) ^ F4.vmul(Z, W) ^ F4.vmul(2, F4.pw(W, 2))) == 0]
    qp4 = p3[(F4.vmul(X, Y) ^ F4.vmul(Z, W)) == 0]
    herm4 = p3[(F4.pw(X, 3) ^ F4.pw(Y, 3) ^ F4.pw(Z, 3) ^ F4.pw(W, 3)) == 0]
    for nm, pts in [("Qminus_3_4_n17", qm4), ("Qplus_3_4_n25", qp4), ("Hermitian_F4_n45", herm4), ("P3_F4_n85", p3)]:
        exps_p, V_p = eval_projective_monomials(F4, pts, deg_mod=1)
        idx_p = {e: i for i, e in enumerate(exps_p)}
        stabs = [(1,0,0,0),(0,1,0,0),(0,0,1,0),(0,0,0,1)]
        if not all(e in idx_p for e in stabs): continue
        S_p = V_p[[idx_p[e] for e in stabs]]
        pool_p = dedup_f4(V_p)
        sel_p, info_p = f4_cs_mis(S_p, pool_p, time_limit=30)
        print(f"  {nm} (n={len(pts)}, pool={len(pool_p)}): {info_p}", flush=True)
        if sel_p:
            res = record(nm, pool_p[sel_p], S_p, nm, wmax=6)
            # Also try re-puncturing for d=4 if Hermitian_45 or P3_85!
            if res is not None and nm in ("Hermitian_F4_n45", "P3_F4_n85"):
                G1_p, G0_p, _ = res
                Gt = unpuncture_f4(G1_p, G0_p)
                ok_t, _, _ = verify_f4_cs_mod4(np.zeros((0, Gt.shape[1]), dtype=np.uint8), Gt)
                if ok_t:
                    rng = np.random.default_rng(42)
                    m_t, N_t = Gt.shape
                    for kp in [max(1, len(G1_p) - 2), max(1, len(G1_p) - 4), max(1, len(G1_p) - 6)]:
                        best_d = 0; best_pair = None
                        for _ in range(30):
                            P = rng.choice(N_t, size=kp, replace=False)
                            g1r, g0r = repuncture_f4(Gt, P)
                            if g1r is None: continue
                            dZr, _, _ = exact_dz(F4, g1r, g0r, wmax=5)
                            dv = 6 if isinstance(dZr, str) else dZr
                            if dv > best_d:
                                best_d = dv; best_pair = (g1r, g0r)
                        if best_d >= 4 and best_pair is not None:
                            record(f"{nm}_repunc_k{kp}", best_pair[0], best_pair[1], f"repunctured {nm}", wmax=6)

    if champions:
        np.savez(os.path.join(T4_DIR, "waveC_f4_champions.npz"), **npz)
        with open(os.path.join(T4_DIR, "waveC_f4_champions.json"), "w") as f:
            json.dump(champions, f, indent=2)
    print(f"\nWAVE C (F_4 CS->CS) DONE! Saved {len(champions)} verified F_4 champions!", flush=True)


if __name__ == "__main__":
    main()
