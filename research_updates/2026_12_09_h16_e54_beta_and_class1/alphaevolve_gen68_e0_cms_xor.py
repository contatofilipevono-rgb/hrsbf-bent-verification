#!/usr/bin/env python3
"""
AlphaEvolve-H16 Generation 68 — CRYPTOMINISAT5 NATIVE XOR-GAUSS SOLVER FOR B0_00 e=0 (L_0, dim 104)!
Tests Claude's exact 35-orbit balancedness system in L_0 = {f in H(16,4) : deg_u g_z <= 2, g_0 = 0}:
  For each of the 35 rotation-orbit representatives z in F_2^8 \\ {0}:
    exists w_z in F_2^8 such that:
      (1) B_z(p) * w_z = 0   (w_z in radical of polar form B_z)
      (2) g_z(w_z) + g_z(0) = 1   (g_z is balanced!)
Uses CryptoMiniSat5 (pycryptosat) with NATIVE XOR clauses + Gauss-Jordan elimination (threads=4),
which is orders of magnitude faster than pure-CNF CaDiCaL on dense linear XOR constraints!
Zero-Trust self-audited against direct evaluation of f(u, u^z) on random p in F_2^104.
"""

import json
import sys
import time
from itertools import combinations
from pathlib import Path
import numpy as np
from pycryptosat import Solver


def rot16(m, k):
    k &= 15
    return ((m << k) | (m >> (16 - k))) & 0xFFFF


def rot8(x, k):
    k &= 7
    return ((x << k) | (x >> (8 - k))) & 0xFF


def build_116_orbits():
    seen = set()
    orbits = []
    for comb in combinations(range(16), 4):
        m = sum(1 << i for i in comb)
        if m in seen:
            continue
        orb = []
        cur = m
        for _ in range(16):
            if cur not in seen:
                seen.add(cur)
                orb.append(cur)
            cur = rot16(cur, 1)
        orbits.append(orb)
    assert len(orbits) == 116
    return orbits


def expand_orbit_antipodal(orb):
    """Expand f_orb(u, u^z) as dict (u_mask, z_mask) -> 1 mod 2."""
    terms = {}
    for m in orb:
        lo = m & 0xFF
        hi = (m >> 8) & 0xFF
        # x_i for i<8 is u_i; x_{i+8} is u_i ^ z_i
        # Expand prod_{i in lo} u_i * prod_{j in hi} (u_j ^ z_j)
        hi_bits = [j for j in range(8) if (hi >> j) & 1]
        for sub in range(1 << len(hi_bits)):
            um = lo
            zm = 0
            for idx, j in enumerate(hi_bits):
                if (sub >> idx) & 1:
                    zm |= (1 << j)
                else:
                    um |= (1 << j)
            key = (um, zm)
            if key in terms:
                del terms[key]
            else:
                terms[key] = 1
    return terms


def rref_nullspace_f2(rows, n_vars):
    """Given list of int bitmasks of length n_vars, return basis of right nullspace (list of int bitmasks)."""
    piv = {}
    for r in rows:
        v = r
        while v:
            p = v.bit_length() - 1
            if p in piv:
                v ^= piv[p]
            else:
                # Back-eliminate existing pivots
                for kp in list(piv.keys()):
                    if (piv[kp] >> p) & 1:
                        piv[kp] ^= v
                piv[p] = v
                break
    piv_cols = set(piv.keys())
    free_cols = [c for c in range(n_vars) if c not in piv_cols]
    basis = []
    for fc in free_cols:
        vec = 1 << fc
        for pc, prow in piv.items():
            if (prow >> fc) & 1:
                vec |= (1 << pc)
        basis.append(vec)
    # Zero-Trust verify nullspace
    for vec in basis:
        for r in rows:
            assert ((r & vec).bit_count() & 1) == 0
    return basis


def build_L0_system():
    orbits = build_116_orbits()
    expansions = [expand_orbit_antipodal(orb) for orb in orbits]

    # ZT Check P1: deg_u <= 3 for all 116 orbits
    for k, terms in enumerate(expansions):
        for um, zm in terms:
            assert um.bit_count() <= 3, f"Orbit {k} has deg_u={um.bit_count()}!"

    # Collect cubic-in-u constraints (deg_u == 3) -> should have rank 8 -> dim(L) = 108
    cub_map = {}
    for k, terms in enumerate(expansions):
        for um, zm in terms:
            if um.bit_count() == 3:
                cub_map[(um, zm)] = cub_map.get((um, zm), 0) ^ (1 << k)
    cub_rows = [v for v in cub_map.values() if v]
    L_basis = rref_nullspace_f2(cub_rows, 116)
    assert len(L_basis) == 108, f"Expected dim(L)=108, got {len(L_basis)}"

    # Collect g_0 = f(u, u) constraints (zm == 0, um != 0) on L -> should have rank 4 -> dim(L_0) = 104
    g0_map = {}
    for k, terms in enumerate(expansions):
        for um, zm in terms:
            if zm == 0 and um != 0:
                g0_map[um] = g0_map.get(um, 0) ^ (1 << k)
    all_rows = cub_rows + [v for v in g0_map.values() if v]
    L0_basis = rref_nullspace_f2(all_rows, 116)
    assert len(L0_basis) == 104, f"Expected dim(L_0)=104, got {len(L0_basis)}"
    print(f"  [ZT L_0] 116 orbits -> deg_u<=3 PASS | dim(L)={len(L_basis)} | dim(L_0)={len(L0_basis)}", flush=True)

    # For each basis vector p in 0..103, precompute its (um, zm) terms with deg_u in {1, 2}
    # Map (um, zm) -> 104-bit mask of which p-variables contribute
    # First map (um, zm) -> 116-bit mask, then project onto L0_basis
    pair_zm_116 = {}
    for k, terms in enumerate(expansions):
        for um, zm in terms:
            du = um.bit_count()
            if du in (1, 2) and zm != 0:
                pair_zm_116[(um, zm)] = pair_zm_116.get((um, zm), 0) ^ (1 << k)

    # Project to 104-bit masks
    pair_zm_104 = {}
    for key, m116 in pair_zm_116.items():
        m104 = 0
        for p_idx, bvec in enumerate(L0_basis):
            if ((m116 & bvec).bit_count() & 1):
                m104 |= (1 << p_idx)
        if m104:
            pair_zm_104[key] = m104

    # 35 rotation-orbit representatives of z in 1..255
    seen_z = set()
    z_reps = []
    for z in range(1, 256):
        if z in seen_z:
            continue
        orb_z = {rot8(z, k) for k in range(8)}
        seen_z |= orb_z
        z_reps.append((len(orb_z), min(orb_z)))
    z_reps.sort()  # periodic orbits (size 1, 2, 4) FIRST, then size 8!
    assert len(z_reps) == 35
    reps = [z for _, z in z_reps]

    # For each z in reps, compute exact 104-bit masks for B_z[i][j] (i<j) and ell_z[i]
    z_forms = {}
    for z in reps:
        B = [[0] * 8 for _ in range(8)]
        ell = [0] * 8
        for (um, zm), m104 in pair_zm_104.items():
            if (zm & z) == zm:
                du = um.bit_count()
                if du == 1:
                    i = um.bit_length() - 1
                    ell[i] ^= m104
                elif du == 2:
                    i = (um & -um).bit_length() - 1
                    j = (um ^ (1 << i)).bit_length() - 1
                    B[i][j] ^= m104
                    B[j][i] ^= m104
        z_forms[z] = (B, ell)

    # Zero-Trust verification on 10 random p in F_2^104!
    rng = np.random.default_rng(6800)
    for _ in range(10):
        p_bits = [int(rng.integers(0, 2)) for _ in range(104)]
        p_mask = sum(b << i for i, b in enumerate(p_bits))
        c116 = 0
        for i, b in enumerate(p_bits):
            if b:
                c116 ^= L0_basis[i]
        # Build full ANF of f_c116
        anf = []
        for k in range(116):
            if (c116 >> k) & 1:
                anf.extend(orbits[k])
        for z in reps[:10]:
            B, ell = z_forms[z]
            # Check B*z == 0 and g_z(z) == g_z(0)
            for i in range(8):
                acc = 0
                for j in range(8):
                    if (z >> j) & 1:
                        acc ^= ((B[i][j] & p_mask).bit_count() & 1)
                assert acc == 0, f"B*z != 0 for z={hex(z)}"
            # Check direct evaluation at 5 random u
            f0 = sum(1 for m in anf if (m & (z << 8)) == m) & 1
            for _u in range(5):
                u = int(rng.integers(0, 256))
                x = u | ((u ^ z) << 8)
                fu = sum(1 for m in anf if (m & x) == m) & 1
                gv = 0
                for i in range(8):
                    if (u >> i) & 1:
                        gv ^= ((ell[i] & p_mask).bit_count() & 1)
                        for j in range(i + 1, 8):
                            if (u >> j) & 1:
                                gv ^= ((B[i][j] & p_mask).bit_count() & 1)
                assert (fu ^ f0) == gv, f"ZT mismatch at z={hex(z)}, u={hex(u)}"
    print("  [ZT SELF-AUDIT] B_z, ell_z vs direct f(u, u^z) PASSED (0 mismatches, B_z*z=0)!", flush=True)
    return orbits, L0_basis, z_reps, z_forms


def add_and_gate(solver, a, b, out):
    """Tseitin CNF for out = a AND b."""
    solver.add_clause([-out, a])
    solver.add_clause([-out, b])
    solver.add_clause([out, -a, -b])


def add_z_orbit_to_cms(solver, next_var, z, B, ell):
    """Add native XOR-Gauss + Tseitin AND constraints for g_z balanced."""
    def alloc():
        nonlocal next_var
        v = next_var
        next_var += 1
        return v

    # w_z[0..7]
    w = [alloc() for _ in range(8)]

    # b_var[i][j] for i<j (only if B[i][j] != 0)
    b_var = {}
    for i in range(8):
        for j in range(i + 1, 8):
            m = B[i][j]
            if m != 0:
                bv = alloc()
                b_var[(i, j)] = bv
                b_var[(j, i)] = bv
                lits = [bv] + [p + 1 for p in range(104) if (m >> p) & 1]
                solver.add_xor_clause(lits, False)

    # l_var[i] (only if ell[i] != 0)
    l_var = {}
    for i in range(8):
        m = ell[i]
        if m != 0:
            lv = alloc()
            l_var[i] = lv
            lits = [lv] + [p + 1 for p in range(104) if (m >> p) & 1]
            solver.add_xor_clause(lits, False)

    # t[i][j] = b_var[(i,j)] AND w[j] for i != j
    t_var = {}
    for i in range(8):
        row_lits = []
        for j in range(8):
            if i == j or (i, j) not in b_var:
                continue
            tv = alloc()
            add_and_gate(solver, b_var[(i, j)], w[j], tv)
            t_var[(i, j)] = tv
            row_lits.append(tv)
        if row_lits:
            solver.add_xor_clause(row_lits, False)

    # g_z(w) + g_z(0) = sum_{i<j} b[i][j]*w[i]*w[j] + sum_i l[i]*w[i] = 1
    # Note: since t_var[(i,j)] = b[i][j] & w[j], s = t_var[(i,j)] & w[i] = b[i][j]*w[i]*w[j]!
    g_lits = []
    for i in range(8):
        if i in l_var:
            rv = alloc()
            add_and_gate(solver, l_var[i], w[i], rv)
            g_lits.append(rv)
        for j in range(i + 1, 8):
            if (i, j) in t_var:
                sv = alloc()
                add_and_gate(solver, t_var[(i, j)], w[i], sv)
                g_lits.append(sv)
    assert len(g_lits) > 0, f"z={hex(z)} has identically zero g_z!"
    solver.add_xor_clause(g_lits, True)
    return next_var


def main():
    t0 = time.perf_counter()
    print("=== AlphaEvolve-H16 GEN 68: CRYPTOMINISAT5 NATIVE XOR-GAUSS ON B0_00 e=0 (L_0, dim 104) ===", flush=True)
    orbits, L0_basis, z_reps, z_forms = build_L0_system()

    # Step 1: Incremental solve from 5 periodic orbits up to 35 orbits (with 4 threads)
    solver = Solver(threads=4)
    next_var = 105  # vars 1..104 are p_0..p_103
    steps = []
    for idx, (osize, z) in enumerate(z_reps, start=1):
        B, ell = z_forms[z]
        next_var = add_z_orbit_to_cms(solver, next_var, z, B, ell)
        if idx >= 5:
            ts = time.perf_counter()
            sat, sol = solver.solve()
            dt = round(time.perf_counter() - ts, 3)
            print(f"  [CMS-XOR step {idx:2d}/35] added z=0x{z:02x} (|O|={osize}) -> sat={sat} in {dt}s (vars={next_var-1})", flush=True)
            steps.append({"step": idx, "z": hex(z), "orb_size": osize, "sat": bool(sat), "time_s": dt})
            if not sat:
                print(f"\n*** UNSAT AT STEP {idx}/35 (z=0x{z:02x})!! B0_00 e=0 (g_0=0) IS PROVED EMPTY WITHOUT C5!! ***", flush=True)
                out = {"verdict": "UNSAT", "unsat_step": idx, "unsat_z": hex(z), "steps": steps, "total_s": round(time.perf_counter() - t0, 2)}
                Path("cert_gen68_e0_cms_xor.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
                return

    # If SAT at 35/35: verify candidate against ALL 255 g_z AND R3(b) AND full Walsh!
    print("\n*** SAT AT 35/35! Verifying candidate against all 255 g_z and R3(b)... ***", flush=True)
    p_bits = [1 if sol[i + 1] else 0 for i in range(104)]
    c116 = 0
    for i, b in enumerate(p_bits):
        if b:
            c116 ^= L0_basis[i]
    # Verify all 255 g_z balanced + compute R3(b)
    anf = [m for k in range(116) if (c116 >> k) & 1 for m in orbits[k]]
    # Fast truth table of f on 2^16
    tt = np.zeros(65536, dtype=np.uint8)
    idx_arr = np.arange(65536, dtype=np.uint16)
    for m in anf:
        tt ^= ((idx_arr & m) == m).astype(np.uint8)
    # Check Walsh of g_z(u) for all z
    u_arr = np.arange(256, dtype=np.uint16)
    bal_cnt = 0
    for z in range(1, 256):
        x_idx = u_arr | ((u_arr ^ z) << 8)
        if int(tt[x_idx].sum()) == 128:
            bal_cnt += 1
    # Full FWHT of f
    w = 1 - 2 * tt.astype(np.int32)
    h = 1
    while h < 65536:
        w = w.reshape(-1, 2 * h)
        a, b = w[:, :h].copy(), w[:, h:].copy()
        w[:, :h] = a + b
        w[:, h:] = a - b
        w = w.reshape(-1)
        h <<= 1
    max_abs_w = int(np.max(np.abs(w)))
    min_abs_w = int(np.min(np.abs(w)))
    print(f"  [CANDIDATE AUDIT] balanced_g_z={bal_cnt}/255 | Walsh |W| in [{min_abs_w}, {max_abs_w}] (bent=256)", flush=True)
    out = {
        "verdict": "SAT_35_ORBITS",
        "c116_hex": hex(c116),
        "balanced_g_z": bal_cnt,
        "walsh_min_abs": min_abs_w,
        "walsh_max_abs": max_abs_w,
        "steps": steps,
        "total_s": round(time.perf_counter() - t0, 2),
    }
    Path("cert_gen68_e0_cms_xor.json").write_text(json.dumps(out, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
