"""
Experiment 6 (track_algebra_d8):
  1. Compute EXACT integral homology H_1(M_3; Z) and H^1(M_3; Z_m) for PGL(2,11) {5,3,4}
     (and verify whether 4-cycles and 5-cycles truly vanish or what their classes are!).
  2. Test Z_3 (n=495), Z_4 (n=660), Z_5 (n=825) unramified covers of PGL(2,11) {5,3,4}
     to kill ALL 55 triangles -> jumping d_Z from 3 to 6..9 at w=(6, 5)!!
  3. Also test OTHER compact hyperbolic 3-manifolds / regular honeycombs:
     - {5, 3, 4} on PSL(2,11) x Z_2, PSL(2,19), PGL(2,19), A_7 (fast conjugacy search!),
       and 2-fold / 3-fold non-abelian extensions!
     - {5, 3, 5} (Seifert-Weber dodecahedral space and finite quotients of [5,3,5]+)!
     - {3, 5, 3} (icosahedral honeycomb: w_X=12, w_Z=3 -> skip, too low w_Z).
"""
import os
import sys
import time
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from stage1_koszul_ccz_probe import gf2_rref, css_logicals
from track_algebra_d8.exp1_hyperbolic_pq_sweep import build_pgl2_p, element_orders
from track_algebra_d8.exp2_honeycomb_534_and_tricycle import find_534_quotients
from track_algebra_d8.exp3_534_covers_and_cup import (
    build_534_full,
    build_matrices_from_complex,
    exact_1systole_all_verts,
    verify_polyhedral_cup_3d,
    count_connectivity,
    max_disjoint_ccz_greedy,
)


def oriented_boundaries(V, E, F, edge_verts, face_cycle):
    """Build ORIENTED integer boundary matrices d1 (V x E) and d2 (E x F)."""
    d1 = np.zeros((V, E), dtype=np.int64)
    for ei, (u, v) in enumerate(edge_verts):
        d1[u, ei] = -1
        d1[v, ei] = +1
    d2 = np.zeros((E, F), dtype=np.int64)
    for fi, (vs, es) in enumerate(face_cycle):
        p = len(vs)
        for i in range(p):
            u = vs[i]
            v = vs[(i + 1) % p]
            ei = es[i]
            if edge_verts[ei] == (u, v):
                d2[ei, fi] += 1
            elif edge_verts[ei] == (v, u):
                d2[ei, fi] -= 1
            else:
                raise RuntimeError("Face edge mismatch!")
    assert np.all(d1 @ d2 == 0), "Oriented d1 @ d2 != 0!"
    return d1, d2


def mod_p_nullspace(M, p):
    """Exact nullspace of integer matrix M over Z_p (p prime)."""
    A = (M.copy() % p).astype(np.int64)
    rows, cols = A.shape
    pivs = []
    r = 0
    for c in range(cols):
        piv = None
        for i in range(r, rows):
            if A[i, c] % p != 0:
                piv = i
                break
        if piv is None:
            continue
        A[[r, piv]] = A[[piv, r]]
        inv_v = pow(int(A[r, c]), p - 2, p)
        A[r] = (A[r] * inv_v) % p
        for i in range(rows):
            if i != r and A[i, c] != 0:
                A[i] = (A[i] - A[i, c] * A[r]) % p
        pivs.append(c)
        r += 1
    piv_set = set(pivs)
    free = [c for c in range(cols) if c not in piv_set]
    basis = []
    for fc in free:
        vec = np.zeros(cols, dtype=np.int64)
        vec[fc] = 1
        for i, pc in enumerate(pivs):
            vec[pc] = (-A[i, fc]) % p
        basis.append(vec)
    return np.array(basis, dtype=np.int64) if basis else np.zeros((0, cols), dtype=np.int64)


def voltage_lift_zm(V, E, F, C, edge_verts, face_cycle, cell_faces, alpha, mod_m):
    """Build m-fold unramified cyclic Z_m cover from an oriented Z_m 1-cocycle alpha (shape (E,))."""
    V2, E2, F2, C2 = V * mod_m, E * mod_m, F * mod_m, C * mod_m
    def vid(v, s): return v * mod_m + s
    def eid(e, s): return e * mod_m + s
    def fid(f, s): return f * mod_m + s

    ev2 = [None] * E2
    for ei, (u, v) in enumerate(edge_verts):
        dv = int(alpha[ei]) % mod_m
        for s in range(mod_m):
            ev2[eid(ei, s)] = (vid(u, s), vid(v, (s + dv) % mod_m))

    fc2 = [None] * F2
    for fi, (vs, es) in enumerate(face_cycle):
        p = len(vs)
        for s0 in range(mod_m):
            cur_s = s0
            lvs, les = [], []
            for i in range(p):
                u = vs[i]
                v = vs[(i + 1) % p]
                ei = es[i]
                lvs.append(vid(u, cur_s))
                dv = int(alpha[ei]) % mod_m
                if edge_verts[ei] == (u, v):
                    les.append(eid(ei, cur_s))
                    cur_s = (cur_s + dv) % mod_m
                else:
                    cur_s = (cur_s - dv) % mod_m
                    les.append(eid(ei, cur_s))
            assert cur_s == s0, f"Z_{mod_m} cocycle failed on face {fi}: {cur_s} != {s0}"
            fc2[fid(fi, s0)] = (tuple(lvs), tuple(les))

    cf2 = []
    for ci, fs in enumerate(cell_faces):
        c_verts = set()
        c_edges = set()
        for fi in fs:
            vs, es = face_cycle[fi]
            c_verts.update(vs)
            c_edges.update(es)
        ladj = {v: [] for v in c_verts}
        for ei in c_edges:
            u, v = edge_verts[ei]
            dv = int(alpha[ei]) % mod_m
            ladj[u].append((v, dv))
            ladj[v].append((u, (-dv) % mod_m))
        v_root = min(c_verts)
        rel = {v_root: 0}
        q = [v_root]
        while q:
            u = q.pop()
            for nb, dv in ladj[u]:
                if nb not in rel:
                    rel[nb] = (rel[u] + dv) % mod_m
                    q.append(nb)
        for s0 in range(mod_m):
            lifted_fs = [fid(fi, (s0 + rel[face_cycle[fi][0][0]]) % mod_m) for fi in fs]
            cf2.append(tuple(sorted(lifted_fs)))
    return V2, E2, F2, C2, ev2, fc2, cf2


if __name__ == "__main__":
    m, mul, inv, _ = build_pgl2_p(11)
    ords = element_orders(mul)
    hits = find_534_quotients(mul, ords, max_hits=1)
    a, b, c = hits[0]
    V, E, F, C, evs, fcyc, cfac = build_534_full(mul, a, b, c)
    d1, d2 = oriented_boundaries(V, E, F, evs, fcyc)

    print("=== INTEGRAL & MOD-p COHOMOLOGY OF PGL(2,11) {5, 3, 4} ===", flush=True)
    # Compute rank over Q and mod p for p = 2, 3, 5, 7, 11!
    for p in (2, 3, 5, 7, 11):
        # dim H^1(M_3; F_p) = dim ker_p(d2^T) - rank_p(d1^T)
        ker_d2T = mod_p_nullspace(d2.T, p)
        rk_d1T = E - mod_p_nullspace(d1.T, p).shape[0]
        # Wait: d1 is V x E, so d1^T is E x V; rank_p(d1^T) = V - dim ker_p(d1^T) = V - 1!
        h1_dim = ker_d2T.shape[0] - (V - 1)
        print(f"  p={p:2d}: dim H^1(M_3; F_{p}) = {h1_dim} (dim ker d2^T = {ker_d2T.shape[0]}, coboundaries = {V-1})", flush=True)

    # Also inspect ALL short cycles (len 3, 4, 5, 6) in the 1-skeleton via exact BFS/DFS!
    adj = [[] for _ in range(V)]
    for ei, (u, v) in enumerate(evs):
        adj[u].append((v, ei, +1))
        adj[v].append((u, ei, -1))
    # Count triangles, 4-cycles, 5-cycles through vertex 0!
    tri_vecs = []
    # Find ALL oriented triangles in M_3
    e_dir = {}
    for ei, (u, v) in enumerate(evs):
        e_dir[(u, v)] = (ei, +1)
        e_dir[(v, u)] = (ei, -1)
    all_tris = []
    for u in range(V):
        for v, e1, s1 in adj[u]:
            if v <= u: continue
            for w, e2, s2 in adj[v]:
                if w <= v: continue
                if (w, u) in e_dir:
                    e3, s3 = e_dir[(w, u)]
                    vec = np.zeros(E, dtype=np.int64)
                    vec[e1] = s1; vec[e2] = s2; vec[e3] = s3
                    all_tris.append(vec)
    print(f"  Total triangles in 1-skeleton: {len(all_tris)}", flush=True)

    # Check if ANY mod-3 or mod-5 cocycle kills ALL triangles!
    for p in (3, 5):
        ker_d2T = mod_p_nullspace(d2.T, p)
        # Project out coboundaries? Better: get quotient basis of H^1(M_3; F_p) directly!
        # Coboundaries are rows of d1 (V x E), rank V-1.
        # Just check if random/targeted linear combos in ker_d2T are nonzero mod p on ALL triangles!
        Tmat = np.array(all_tris, dtype=np.int64)  # (55, E)
        # Evaluate all basis vectors of ker_d2T on Tmat: B_eval = (ker_d2T @ Tmat.T) % p
        B_eval = (ker_d2T @ Tmat.T) % p  # (dim_Z1, 55)
        # Remove zero rows (coboundaries evaluate to 0 on all cycles!)
        nz_rows = [i for i in range(B_eval.shape[0]) if np.any(B_eval[i])]
        print(f"  mod {p}: {len(nz_rows)} basis cocycles act nontrivially on triangles!", flush=True)
        if nz_rows:
            B_sub = B_eval[nz_rows]
            C_sub = ker_d2T[nz_rows]
            rng = np.random.default_rng(77)
            best_killed = 0
            best_alpha = None
            for trial in range(5000):
                w = rng.integers(0, p, size=len(nz_rows))
                if not np.any(w): continue
                vals = (w @ B_sub) % p
                killed = int(np.count_nonzero(vals))
                if killed > best_killed:
                    best_killed = killed
                    best_alpha = (w @ C_sub) % p
                    if killed == len(all_tris):
                        break
            print(f"    Best mod-{p} cocycle kills {best_killed}/{len(all_tris)} triangles!", flush=True)
            if best_killed == len(all_tris):
                print(f"    *** JACKPOT!! ALL {len(all_tris)} TRIANGLES KILLED BY A Z_{p} COVER (n={E*p})!! ***", flush=True)
                Vp, Ep, Fp, Cp, evp, fcp, cfp = voltage_lift_zm(V, E, F, C, evs, fcyc, cfac, best_alpha, p)
                print(f"    Connected components: {count_connectivity(Vp, evp)}", flush=True)
                HXp, HZp, MZp = build_matrices_from_complex(Vp, Ep, Fp, Cp, evp, fcp, cfp)
                kp, GXp, GZp, LXp, LZp = css_logicals(HXp, HZp)
                dZp = exact_1systole_all_verts(Vp, evp, LXp)
                print(f"    -> [[{Ep}, {kp}, EXACT dZ={dZp}]] w=(6,5)!!", flush=True)
                cupp = verify_polyhedral_cup_3d(Vp, evp, fcp, cfp, GXp, LXp, full_stab=False)
                if cupp[0] == "OK":
                    Tp = cupp[3]
                    ndp, _ = max_disjoint_ccz_greedy(Tp)
                    print(f"    -> CUP=OK phys={cupp[1]} deg={cupp[2]} T_nnz={int(Tp.sum())} disj>={ndp}!!", flush=True)
