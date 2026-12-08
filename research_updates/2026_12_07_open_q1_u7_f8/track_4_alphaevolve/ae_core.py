"""ae_core.py — Core AlphaEvolve Python driver wrapping compiled C bit-sliced nonlinear kernel solver
+ OR-Tools CP-SAT Hypergraph-MIS + exact algebraic & qubit-CCZ verification.
"""
import os
import sys
import time
import json
import math
import subprocess
import numpy as np

T4_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(T4_DIR)
T2_DIR = os.path.join(ROOT_DIR, "track_2_geom_kernel_cpsat")
T1_DIR = os.path.join(ROOT_DIR, "track_1_cyclic_subfield")
if T2_DIR not in sys.path:
    sys.path.insert(0, T2_DIR)

from gf import F8, F4, twisted_triples, check_valid
from verify import full_verify, exact_dz, verify_qubit_ccz_f8, verify_qubit_cs_f4
from mis import solve_mis, mis_with_rank

AE_EXE = os.path.join(T4_DIR, "ae_kernel_solver.exe")


def normalize_rows(V):
    """Normalize each nonzero row so its first nonzero entry is 1, and deduplicate."""
    if V is None or len(V) == 0:
        return np.zeros((0, 0), dtype=np.uint8)
    V = np.asarray(V, dtype=np.uint8)
    seen = set()
    out = []
    for v in V:
        nz = np.nonzero(v)[0]
        if len(nz) == 0:
            continue
        vn = F8.mul[F8.inv[int(v[nz[0]])], v]
        key = vn.tobytes()
        if key not in seen:
            seen.add(key)
            out.append(vn)
    if not out:
        return np.zeros((0, V.shape[1]), dtype=np.uint8)
    return np.array(out, dtype=np.uint8)


def harvest_c(M, threads=12, max_sol=400, sa_restarts=4000, sa_steps=3000,
              want_even=0, max_wt=0, seed=1):
    """Call compiled ae_kernel_solver.exe to harvest valid extensions in K_lin(M)."""
    M = np.asarray(M, dtype=np.uint8)
    m, n = M.shape
    lines = [f"{m} {n}"]
    for row in M:
        lines.append(" ".join(str(int(x)) for x in row))
    inp = "\n".join(lines) + "\n"
    cmd = [
        AE_EXE, "harvest",
        str(threads), str(max_sol), str(sa_restarts), str(sa_steps),
        str(want_even), str(max_wt), str(seed)
    ]
    res = subprocess.run(cmd, input=inp, text=True, capture_output=True, check=True)
    out_lines = res.stdout.strip().splitlines()
    hdr = out_lines[0].split()
    dim_k = int(hdr[1])
    exhaustive = bool(int(hdr[3]))
    found = int(hdr[5])
    if found == 0:
        return np.zeros((0, n), dtype=np.uint8), dim_k, exhaustive
    arr = np.array([[int(x) for x in line.split()] for line in out_lines[1:1 + found]], dtype=np.uint8)
    return arr, dim_k, exhaustive


def build_conflict_hypergraph(M, ext_pool):
    """Build exact pairwise and triple twisted-3-orthogonality conflicts among ext_pool w.r.t. M."""
    M = np.asarray(M, dtype=np.uint8)
    ext_pool = np.asarray(ext_pool, dtype=np.uint8)
    m, n = M.shape
    N = len(ext_pool)
    if N == 0:
        return np.zeros(0, dtype=bool), set(), []
    G_all = np.vstack([M, ext_pool])
    T = twisted_triples(F8, G_all)
    single_ok = np.ones(N, dtype=bool)
    pairs = set()
    triples = []
    for i in range(N):
        a = m + i
        if T[a, a, a] == 0:
            single_ok[i] = False
            continue
        # Verify orthogonality to M (safety check)
        if (T[a, :m, :m].any() or T[:m, a, :m].any() or T[:m, :m, a].any()
                or T[a, a, :m].any() or T[a, :m, a].any() or T[:m, a, a].any()):
            single_ok[i] = False
            continue
    idx = [i for i in range(N) if single_ok[i]]
    for ii, i in enumerate(idx):
        a = m + i
        for jj in range(ii + 1, len(idx)):
            j = idx[jj]
            b = m + j
            bad = (T[a, a, b] or T[a, b, b] or T[a, b, a] or T[b, a, b] or T[b, a, a] or T[b, b, a]
                   or T[a, b, :m].any() or T[b, a, :m].any() or T[a, :m, b].any() or T[b, :m, a].any()
                   or T[:m, a, b].any() or T[:m, b, a].any())
            if bad:
                pairs.add((i, j))
    for ii, i in enumerate(idx):
        a = m + i
        for jj in range(ii + 1, len(idx)):
            j = idx[jj]
            if (i, j) in pairs:
                continue
            b = m + j
            for ll in range(jj + 1, len(idx)):
                l = idx[ll]
                if (i, l) in pairs or (j, l) in pairs:
                    continue
                c = m + l
                if T[a, b, c] or T[a, c, b] or T[b, a, c] or T[b, c, a] or T[c, a, b] or T[c, b, a]:
                    triples.append((i, j, l))
    return single_ok, pairs, triples


def extend_with_cpsat(G1_base, G0, ext_pool, time_limit=20, workers=12, max_pool=280):
    """Find maximum valid subset of ext_pool mutually twisted-3-orthogonal and orthogonal to [G1_base; G0]."""
    G1_base = np.asarray(G1_base, dtype=np.uint8).reshape(-1, G0.shape[1])
    G0 = np.asarray(G0, dtype=np.uint8)
    if ext_pool is None or len(ext_pool) == 0:
        return G1_base
    ext_pool = normalize_rows(ext_pool)
    if len(ext_pool) == 0:
        return G1_base
    # If pool is huge, prioritize lowest-weight vectors (highest packing density!) + diverse slice
    if len(ext_pool) > max_pool:
        wts = np.count_nonzero(ext_pool, axis=1)
        order = np.argsort(wts)
        keep_low = order[:max_pool // 2]
        rest = order[max_pool // 2:]
        step = max(1, len(rest) // (max_pool - len(keep_low)))
        keep_div = rest[::step][:max_pool - len(keep_low)]
        ext_pool = ext_pool[np.concatenate([keep_low, keep_div])]

    M = np.vstack([G1_base, G0])
    single_ok, pairs, triples = build_conflict_hypergraph(M, ext_pool)
    if not single_ok.any():
        return G1_base
    N = len(ext_pool)
    cuts = []
    for _ in range(25):
        sel, opt, bnd = solve_mis(N, single_ok, pairs, triples, time_limit=time_limit, workers=workers, extra_cuts=cuts)
        if not sel:
            return G1_base
        G_new = np.vstack([G1_base, ext_pool[sel], G0])
        if F8.rank(G_new) == G_new.shape[0]:
            return np.vstack([G1_base, ext_pool[sel]])
        R = M.copy()
        chosen = []
        for s in sel:
            row = ext_pool[[s]]
            if F8.rank(np.vstack([R, row])) > len(R):
                R = np.vstack([R, row])
                chosen.append(s)
            else:
                cuts.append(chosen + [s])
                break
    return G1_base


def exact_dx_f8(G1, G0, wmax=6):
    """Exact X-distance d_X = min{ wt(c) : c in rowspace(G) \ rowspace(G0) }.
    Wait: for CSS code with X-stabilizers G0 and X-logicals G1, Z-distance is min wt in G0^perp \ G^perp,
    and X-distance is min wt of a Z-logical = min wt in rowspace(G) \ rowspace(G0)!
    Equivalently, since G0^perp is dual to G0, calling dz.exe on dual matrices computes d_X!
    Let H_G = nullspace(G) (so H_G^perp = rowspace(G)) and H_G0 = nullspace(G0) (so H_G0^perp = rowspace(G0)).
    Wait: rowspace(G0) subset rowspace(G) <=> H_G subset H_G0!
    So c in rowspace(G) \ rowspace(G0) <=> c in H_G^perp \ H_G0^perp!
    Therefore calling exact_dz(F8, G1=H_G0_extra, G0=H_G) gives EXACT d_X!!"""
    G1 = np.asarray(G1, dtype=np.uint8)
    G0 = np.asarray(G0, dtype=np.uint8)
    n = G0.shape[1]
    G = np.vstack([G1, G0])
    H_G = F8.nullspace(G, n=n)        # rows: n - m
    H_G0 = F8.nullspace(G0, n=n)      # rows: n - r  (contains H_G)
    # Extract k rows of H_G0 independent of H_G
    R = H_G.copy()
    rk = F8.rank(R)
    extra = []
    for row in H_G0:
        cand = np.vstack([R, row[None, :]]) if len(R) else row[None, :]
        if F8.rank(cand) > rk:
            R = cand
            rk += 1
            extra.append(row)
            if len(extra) == len(G1):
                break
    extra = np.array(extra, dtype=np.uint8)
    dX, supp, cnt = exact_dz(F8, extra, H_G, wmax=wmax)
    return dX, supp


def island_alphaevolve_lns(name, G1_init, G0, target_dZ, n_gens=20, n_islands=4,
                           drop_schedule=(2, 2, 3, 3, 4), sa_restarts=3000, sa_steps=2500,
                           cpsat_time=12, wmax=7, seed=100, log_path=None):
    """Multi-island AlphaEvolve LNS with adaptive destroy, weight-biased C kernel harvesting,
    and island crossover! Returns (best_G1, best_res, history)."""
    rng = np.random.default_rng(seed)
    n = G0.shape[1]
    r = len(G0)
    best_G1 = np.asarray(G1_init, dtype=np.uint8).copy()
    best_res = full_verify(F8, best_G1, G0, wmax=wmax)
    assert best_res["ok"], f"Invalid init for {name}: {best_res}"

    islands = [best_G1.copy() for _ in range(n_islands)]
    history = [dict(gen=0, event="init", k=len(best_G1), r=r, n=n, dZ=best_res["dZ"],
                    rate=best_res["rate"], fp=best_res["fp"], gamma=best_res["gamma"])]
    print(f"\n[AlphaEvolve:{name}] GEN 0 INIT: n={n}, k={len(best_G1)}, r={r}, dZ={best_res['dZ']}, "
          f"rate={best_res['rate']:.4f}, fp={best_res['fp']}, gamma={best_res['gamma']:.4f}")

    # Gen 0b: Immediate pure extension on init (no drop!)
    ext0, dimk0, exh0 = harvest_c(np.vstack([best_G1, G0]), threads=12, max_sol=350,
                                  sa_restarts=sa_restarts * 2, sa_steps=sa_steps, seed=seed + 1)
    print(f"  [pure-ext init] dimK={dimk0}, exh={exh0}, harvested={len(ext0)}")
    if len(ext0) > 0:
        cand = extend_with_cpsat(best_G1, G0, ext0, time_limit=cpsat_time)
        if len(cand) > len(best_G1):
            res = full_verify(F8, cand, G0, wmax=wmax)
            if res["ok"] and isinstance(res["dZ"], int) and res["dZ"] >= target_dZ:
                best_G1, best_res = cand, res
                islands = [best_G1.copy() for _ in range(n_islands)]
                print(f"  *** PURE-EXT BREAKTHROUGH -> {n}->{len(best_G1)} (dZ={res['dZ']}, rate={res['rate']:.4f}, fp={res['fp']}, gamma={res['gamma']:.4f}) ***")
                history.append(dict(gen=0, event="pure_ext", k=len(best_G1), dZ=res["dZ"], rate=res["rate"], fp=res["fp"], gamma=res["gamma"]))

    stagnation = 0
    for gen in range(1, n_gens + 1):
        t0 = time.time()
        improved_gen = False
        # Adaptive destroy size when stagnating
        base_dk = drop_schedule[(gen - 1) % len(drop_schedule)]
        if stagnation >= 4:
            base_dk = min(len(best_G1) - 1, base_dk + 1)

        for isl in range(n_islands):
            cur = islands[isl]
            k = len(cur)
            dk = min(max(1, base_dk + (isl % 2)), max(1, k - 1))
            # Operator diversity across islands:
            # isl 0: drop highest-weight logicals (replace dense with sparse!)
            # isl 1..: random drop
            if isl == 0 and gen % 2 == 1 and k > dk:
                wts = np.count_nonzero(cur, axis=1)
                # probabilistic bias toward heavier rows
                probs = (wts + 1.0) / np.sum(wts + 1.0)
                drop_idx = sorted(rng.choice(k, size=dk, replace=False, p=probs).tolist())
            else:
                drop_idx = sorted(rng.choice(k, size=dk, replace=False).tolist())
            keep_idx = [i for i in range(k) if i not in drop_idx]
            G1_sub = cur[keep_idx]
            M_sub = np.vstack([G1_sub, G0])

            # Harvest extensions via C solver (mix unrestricted + low-wt capped on alternate islands!)
            mw = 0 if (isl % 2 == 0) else max(15, n // 2)
            ext, dimk, exh = harvest_c(M_sub, threads=12, max_sol=320,
                                       sa_restarts=sa_restarts, sa_steps=sa_steps,
                                       want_even=0, max_wt=mw, seed=int(seed + gen * 97 + isl * 13))
            if len(ext) == 0 and mw > 0:
                ext, dimk, exh = harvest_c(M_sub, threads=12, max_sol=320,
                                           sa_restarts=sa_restarts, sa_steps=sa_steps,
                                           want_even=0, max_wt=0, seed=int(seed + gen * 97 + isl * 13 + 7))

            pool = np.vstack([cur[drop_idx], ext]) if len(ext) else cur[drop_idx]
            cand = extend_with_cpsat(G1_sub, G0, pool, time_limit=cpsat_time)

            if len(cand) > len(best_G1):
                res = full_verify(F8, cand, G0, wmax=wmax)
                if res["ok"] and isinstance(res["dZ"], int) and res["dZ"] >= target_dZ:
                    best_G1, best_res = cand, res
                    islands[isl] = cand.copy()
                    improved_gen = True
                    stagnation = 0
                    print(f"  [GEN {gen:2d} isl={isl} dk={dk} dimK={dimk} exh={int(exh)} ext={len(ext)}] "
                          f"*** NEW RECORD {n}->{len(best_G1)}! dZ={res['dZ']} rate={res['rate']:.4f} fp={res['fp']} gamma={res['gamma']:.4f} ***")
                    history.append(dict(gen=gen, isl=isl, event="record", dk=dk, dimK=dimk, ext=len(ext),
                                        k=len(best_G1), dZ=res["dZ"], rate=res["rate"], fp=res["fp"], gamma=res["gamma"]))
                    # Immediate pure extension on new champion!
                    ext2, dk2, ex2 = harvest_c(np.vstack([best_G1, G0]), threads=12, max_sol=320,
                                               sa_restarts=sa_restarts * 2, sa_steps=sa_steps, seed=int(seed + gen * 1009))
                    if len(ext2) > 0:
                        c2 = extend_with_cpsat(best_G1, G0, ext2, time_limit=cpsat_time)
                        if len(c2) > len(best_G1):
                            r2 = full_verify(F8, c2, G0, wmax=wmax)
                            if r2["ok"] and isinstance(r2["dZ"], int) and r2["dZ"] >= target_dZ:
                                best_G1, best_res = c2, r2
                                islands[isl] = c2.copy()
                                print(f"    +PURE-EXT -> {n}->{len(best_G1)}! dZ={r2['dZ']} rate={r2['rate']:.4f} fp={r2['fp']} gamma={r2['gamma']:.4f}")
                                history.append(dict(gen=gen, isl=isl, event="pure_ext_chain", k=len(best_G1),
                                                    dZ=r2["dZ"], rate=r2["rate"], fp=r2["fp"], gamma=r2["gamma"]))
            elif len(cand) >= len(cur) and not np.array_equal(cand, cur):
                # Sideways diversification move (prefer lower average row weight!)
                islands[isl] = cand.copy()

        # Every 3 generations: CROSSOVER between all islands' pools via exact CP-SAT MIS!
        if gen % 3 == 0 and n_islands >= 2:
            union_pool = normalize_rows(np.vstack(islands))
            if len(union_pool) > len(best_G1):
                cand_x = extend_with_cpsat(np.zeros((0, n), dtype=np.uint8), G0, union_pool, time_limit=cpsat_time * 2)
                if len(cand_x) > len(best_G1):
                    rx = full_verify(F8, cand_x, G0, wmax=wmax)
                    if rx["ok"] and isinstance(rx["dZ"], int) and rx["dZ"] >= target_dZ:
                        best_G1, best_res = cand_x, rx
                        islands[0] = cand_x.copy()
                        improved_gen = True
                        stagnation = 0
                        print(f"  [GEN {gen:2d} CROSSOVER pool={len(union_pool)}] *** NEW RECORD {n}->{len(best_G1)}! "
                              f"dZ={rx['dZ']} rate={rx['rate']:.4f} fp={rx['fp']} gamma={rx['gamma']:.4f} ***")
                        history.append(dict(gen=gen, event="crossover", pool=len(union_pool),
                                            k=len(best_G1), dZ=rx["dZ"], rate=rx["rate"], fp=rx["fp"], gamma=rx["gamma"]))

        if not improved_gen:
            stagnation += 1
            if gen % 2 == 0:
                avg_wts = [round(float(np.mean(np.count_nonzero(x, axis=1))), 1) for x in islands]
                ks = [len(x) for x in islands]
                print(f"  [GEN {gen:2d}] best={n}->{len(best_G1)} isl_k={ks} avg_wt={avg_wts} ({time.time()-t0:.1f}s)")
            # Sync worst island back to best if it fell behind
            for isl in range(n_islands):
                if len(islands[isl]) < len(best_G1):
                    islands[isl] = best_G1.copy()

    if log_path:
        with open(log_path, "w") as f:
            json.dump(history, f, indent=2)
    return best_G1, best_res, history
