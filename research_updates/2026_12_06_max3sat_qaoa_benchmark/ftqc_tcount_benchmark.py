"""
FTQC T-Count Benchmark for Real-World Non-Bent Cubic MAX-3-SAT / 3-XOR-PUBO Instances
=====================================================================================
Benchmarks 0-ancilla algebraic cubic compilation across:
  1. MAX3SAT-14 (14q, 24 clauses): Dual Conditional-K5 AMO Cliques + 4-Clause Shared-Pair Bridge
  2. MAX3SAT-16 (16q, 34 clauses): Dual Conditional-K6 AMO Cliques + 4-Clause Shared-Pair Bridge
  3. 3XOR-Ring-14 (14q, 14 clauses): Cyclic 3-XOR-SAT chain c_14(x)
  4. 3XOR-Ring-16 (16q, 16 clauses): Cyclic 3-XOR-SAT chain c_16(x)

Compares four 0-ancilla synthesis stages:
  (i)   Naive clause-by-clause CCZ (7*M T-gates)
  (ii)  Algebraic Dickson + Half-CCZ / Shared-Pair Factoring (7*M_comp T-gates)
  (iii) Theorem 1 Closed-Form (4k+3) Controlled-Symplectic Synthesis
  (iv)  Exact Z_8 Heyfron-Campbell TODD Optimization (preserving linear, quad, cubic mod 2)

EVERY parity set S is verified BOTH algebraically AND exhaustively over ALL 2^n inputs
in exact Z_8 (mod 8) arithmetic (16,384 states for n=14; 65,536 states for n=16).
"""

import time
import json
import pathlib
import numpy as np
from itertools import combinations
from collections import Counter


# ==============================================================================
# 1. Exact Vectorized Z_8 Phase-Polynomial Verifier (Exhaustive on ALL 2^n Inputs!)
# ==============================================================================
def verify_exact_z8_exhaustive(n, S, triples):
    """
    Verify BOTH algebraically (linear=0, quad=0, cubic=triples mod 2) AND exhaustively
    across all 2^n inputs x in F_2^n that:
        sum_{a in S} (a . x) - Clifford_diag(x)  ==  4 * f_cubic(x)   (mod 8)
    where Clifford_diag(x) consists purely of S/Z (linear) and CZ (quadratic) gates.
    """
    target = {tuple(sorted(t)) for t in triples}
    # 1. Algebraic verification over GF(2)
    for i in range(n):
        if (sum(1 for a in S if (a >> i) & 1) & 1) != 0:
            return False, f"linear parity fail at bit {i}"
    for i, j in combinations(range(n), 2):
        m = (1 << i) | (1 << j)
        if (sum(1 for a in S if (a & m) == m) & 1) != 0:
            return False, f"quadratic parity fail at {(i, j)}"
    for i, j, k in combinations(range(n), 3):
        m = (1 << i) | (1 << j) | (1 << k)
        cnt = sum(1 for a in S if (a & m) == m) & 1
        exp = 1 if (i, j, k) in target else 0
        if cnt != exp:
            return False, f"cubic parity fail at {(i, j, k)}: got {cnt}, exp {exp}"

    # 2. Vectorized exhaustive Z_8 truth-table check across all 2^n states!
    N = 1 << n
    x = np.arange(N, dtype=np.uint32)
    p_val = np.zeros(N, dtype=np.int32)
    for a in S:
        # Compute parity of (a & x) vectorized via XOR-folding
        v = x & np.uint32(a)
        v ^= v >> np.uint32(8)
        v ^= v >> np.uint32(4)
        v ^= v >> np.uint32(2)
        v ^= v >> np.uint32(1)
        p_val += (v & np.uint32(1)).astype(np.int32)
    p_val %= 8

    # Exact Clifford diagonal correction (only S, Z, CZ!)
    cliff = np.zeros(N, dtype=np.int32)
    for i in range(n):
        L_i = sum(1 for a in S if (a >> i) & 1) % 8  # even -> multiple of 2 (S/Z)
        if L_i:
            cliff += L_i * ((x >> np.uint32(i)) & np.uint32(1)).astype(np.int32)
    for i, j in combinations(range(n), 2):
        m = (1 << i) | (1 << j)
        Q_ij = (sum(1 for a in S if (a & m) == m) // 2) % 2  # 4 * Q_ij -> CZ
        if Q_ij:
            cliff += 4 * (((x >> np.uint32(i)) & np.uint32(1)) & ((x >> np.uint32(j)) & np.uint32(1))).astype(np.int32)

    f_cub = np.zeros(N, dtype=np.int32)
    for (i, j, k) in target:
        f_cub ^= (
            ((x >> np.uint32(i)) & np.uint32(1))
            & ((x >> np.uint32(j)) & np.uint32(1))
            & ((x >> np.uint32(k)) & np.uint32(1))
        ).astype(np.int32)

    rem = (p_val - cliff) % 8
    ok = bool(np.array_equal(rem, 4 * f_cub))
    if not ok:
        bad = int(np.argmax(rem != 4 * f_cub))
        return False, f"Z_8 truth-table fail at x={bad}: rem={rem[bad]}, exp={4*f_cub[bad]}"
    return True, f"EXACT Z_8 VERIFIED on all {N:,} states"


# ==============================================================================
# 2. Algebraic Parity-Set Builders (Naive, Dickson+Half-CCZ, Theorem 1 (4k+3))
# ==============================================================================
def add_ccz_masks(S, m1, m2, m3):
    """Add the 7 T-phase parities of linear_form(m1) * linear_form(m2) * linear_form(m3)."""
    for mask in (m1, m2, m3, m1 ^ m2, m1 ^ m3, m2 ^ m3, m1 ^ m2 ^ m3):
        if mask != 0:
            if mask in S:
                S.remove(mask)
            else:
                S.add(mask)


def naive_ccz_parity_set(triples):
    S = set()
    for (i, j, k) in triples:
        add_ccz_masks(S, 1 << i, 1 << j, 1 << k)
    return S


def theorem1_4k_plus_3_masks(hub_mask, pair_masks):
    """
    Theorem 1 (4k+3) exact zero-ancilla T-phase parity set for:
        hub * sum_{j=0}^{k-1} (a_j . x)(b_j . x)
    Recursive construction:
        A_1 = {a_0, b_0, a_0 ^ b_0}
        A_k = {a_{k-1}, b_{k-1}} U ((a_{k-1} ^ b_{k-1}) ^ A_{k-1})
        S_k = {hub} U A_k U (hub ^ A_k)   -> |S_k| = 4k + 3 T-gates!
    """
    a0, b0 = pair_masks[0]
    A = [a0, b0, a0 ^ b0]
    for (aj, bj) in pair_masks[1:]:
        ab = aj ^ bj
        A = [aj, bj] + [ab ^ v for v in A]
    S = set()
    for mask in [hub_mask] + A + [hub_mask ^ v for v in A]:
        if mask != 0:
            if mask in S:
                S.remove(mask)
            else:
                S.add(mask)
    return S


def xor_merge_sets(sets):
    S = set()
    for s in sets:
        for mask in s:
            if mask in S:
                S.remove(mask)
            else:
                S.add(mask)
    return S


def dickson_clique_pairs(qubits):
    """
    Exact Dickson symplectic decomposition of Q_{K_d}(qubits) = sum_{i<j} x_i x_j
    into k = floor(d/2) disjoint linear-form pairs [(m_a, m_b), ...],
    such that sum_{(m_a, m_b)} (m_a . x)(m_b . x) == Q_{K_d}(x) + (linear terms) (mod 2).
    For K_5 (d=5): k=2 pairs!
    For K_6 (d=6): k=3 pairs!
    """
    d = len(qubits)
    A = np.ones((d, d), dtype=np.uint8) ^ np.eye(d, dtype=np.uint8)
    rem = [np.eye(d, dtype=np.uint8)[i] for i in range(d)]
    basis_pairs = []
    while rem:
        u = rem.pop(0)
        p_pos = next((idx for idx, v in enumerate(rem) if int((u @ A @ v) % 2) == 1), None)
        if p_pos is None:
            continue
        v = rem.pop(p_pos)
        basis_pairs.append((u, v))
        new_rem = []
        for w in rem:
            if int((w @ A @ v) % 2):
                w = w ^ u
            if int((w @ A @ u) % 2):
                w = w ^ v
            new_rem.append(w)
        rem = new_rem

    # Dual linear forms: if x = sum c_r u_r + d_r v_r, then c_r = v_r^T A x and d_r = u_r^T A x!
    pair_masks = []
    for (u, v) in basis_pairs:
        lf_u = (A @ v) % 2
        lf_v = (A @ u) % 2
        mu = 0
        mv = 0
        for idx, q in enumerate(qubits):
            if lf_u[idx]:
                mu |= 1 << q
            if lf_v[idx]:
                mv |= 1 << q
        pair_masks.append((mu, mv))
    return pair_masks


# ==============================================================================
# 3. Exact Heyfron-Campbell TODD Optimizer (Bit-Packed, Preserving Linear+Quad+Cubic mod 2)
# ==============================================================================
def todd_reduce_exact(n, S_init, max_passes=200, top_z=80):
    S = sorted(S_init)
    triples_all = list(combinations(range(n), 3))
    pairs_all = list(combinations(range(n), 2))
    pair_idx = {p: idx for idx, p in enumerate(pairs_all)}

    def find_z_reduction(cols):
        m = len(cols)
        z_counts = Counter()
        for a in range(m):
            ca = cols[a]
            for b in range(a + 1, m):
                z_counts[ca ^ cols[b]] += 1

        # Bit-packed rows P_i and Q_{ij} directly as Python ints (blazing fast!)
        P_bits = [0] * n
        for r, c in enumerate(cols):
            bit = 1 << r
            tmp = c
            while tmp:
                lsb = tmp & -tmp
                P_bits[lsb.bit_length() - 1] |= bit
                tmp ^= lsb

        Q_bits = [0] * len(pairs_all)
        for p_i, (i, j) in enumerate(pairs_all):
            Q_bits[p_i] = P_bits[i] & P_bits[j]

        for z, _ in z_counts.most_common(top_z):
            z_bits = [i for i in range(n) if (z >> i) & 1]
            z_set = set(z_bits)
            pivots = {}

            def insert_row(v):
                while v:
                    p = v.bit_length() - 1
                    if p not in pivots:
                        pivots[p] = v
                        return
                    v ^= pivots[p]

            # Quadratic-preservation rows: z_i P_j ^ z_j P_i
            for i in z_bits:
                Pi = P_bits[i]
                for j in range(n):
                    if j == i:
                        continue
                    if j in z_set:
                        if i < j:
                            v = P_bits[j] ^ Pi
                            if v:
                                insert_row(v)
                    else:
                        v = P_bits[j]
                        if v:
                            insert_row(v)

            # Cubic-preservation rows: only triples intersecting z_bits!
            for (i, j, k) in triples_all:
                zi = (z >> i) & 1
                zj = (z >> j) & 1
                zk = (z >> k) & 1
                if not (zi | zj | zk):
                    continue
                v = 0
                if zi:
                    v ^= Q_bits[pair_idx[(j, k)]]
                if zj:
                    v ^= Q_bits[pair_idx[(i, k)]]
                if zk:
                    v ^= Q_bits[pair_idx[(i, j)]]
                if zi and zj:
                    v ^= P_bits[k]
                if zi and zk:
                    v ^= P_bits[j]
                if zj and zk:
                    v ^= P_bits[i]
                if v:
                    insert_row(v)
                    if len(pivots) == m:
                        break

            if len(pivots) == m:
                continue

            # Reduced row echelon form
            for p in sorted(pivots.keys()):
                vp = pivots[p]
                for p2 in list(pivots.keys()):
                    if p2 != p and ((pivots[p2] >> p) & 1):
                        pivots[p2] ^= vp

            free_cols = [c for c in range(m) if c not in pivots]
            kvecs = []
            for fc in free_cols:
                vec = 1 << fc
                for p, vp in pivots.items():
                    if (vp >> fc) & 1:
                        vec |= 1 << p
                kvecs.append(vec)

            cands = list(kvecs)
            if len(kvecs) <= 14:
                for u_i in range(len(kvecs)):
                    for v_i in range(u_i + 1, len(kvecs)):
                        cands.append(kvecs[u_i] ^ kvecs[v_i])

            best_S = None
            best_gain = 0
            for vec in cands:
                new_S = set()
                wt_y = 0
                for r in range(m):
                    val = cols[r]
                    if (vec >> r) & 1:
                        val ^= z
                        wt_y ^= 1
                    if val != 0:
                        if val in new_S:
                            new_S.remove(val)
                        else:
                            new_S.add(val)
                if wt_y == 1:
                    if z in new_S:
                        new_S.remove(z)
                    else:
                        new_S.add(z)
                gain = m - len(new_S)
                if gain > best_gain:
                    best_gain = gain
                    best_S = new_S
            if best_gain > 0:
                return z, best_S
        return None, None

    for _ in range(max_passes):
        z, new_S = find_z_reduction(S)
        if new_S is None:
            break
        S = sorted(new_S)
    return set(S)


# ==============================================================================
# 4. Run Complete Verified FTQC T-Count Benchmark Suite
# ==============================================================================
def run_benchmark():
    results = []

    # --- Benchmark 1: MAX3SAT-14 (K5 + K5 + 4-clause shared-pair bridge) ---
    triples_14 = (
        [(0, i, j) for i, j in combinations(range(1, 6), 2)]
        + [(6, i, j) for i, j in combinations(range(7, 12), 2)]
        + [(12, 13, u) for u in (0, 6, 1, 7)]
    )
    pairs_A14 = dickson_clique_pairs(list(range(1, 6)))
    pairs_B14 = dickson_clique_pairs(list(range(7, 12)))
    bridge_14_mask = (1 << 0) | (1 << 6) | (1 << 1) | (1 << 7)

    S_alg_14 = set()
    for (ma, mb) in pairs_A14:
        add_ccz_masks(S_alg_14, 1 << 0, ma, mb)
    for (ma, mb) in pairs_B14:
        add_ccz_masks(S_alg_14, 1 << 6, ma, mb)
    add_ccz_masks(S_alg_14, 1 << 12, 1 << 13, bridge_14_mask)

    S_thm1_14 = xor_merge_sets([
        theorem1_4k_plus_3_masks(1 << 0, pairs_A14),
        theorem1_4k_plus_3_masks(1 << 6, pairs_B14),
        naive_ccz_parity_set([])  # placeholder
    ])
    add_ccz_masks(S_thm1_14, 1 << 12, 1 << 13, bridge_14_mask)

    # --- Benchmark 2: MAX3SAT-16 (K6 + K6 + 4-clause shared-pair bridge) ---
    triples_16 = (
        [(0, i, j) for i, j in combinations(range(1, 7), 2)]
        + [(7, i, j) for i, j in combinations(range(8, 14), 2)]
        + [(14, 15, u) for u in (0, 7, 1, 8)]
    )
    pairs_A16 = dickson_clique_pairs(list(range(1, 7)))
    pairs_B16 = dickson_clique_pairs(list(range(8, 14)))
    bridge_16_mask = (1 << 0) | (1 << 7) | (1 << 1) | (1 << 8)

    S_alg_16 = set()
    for (ma, mb) in pairs_A16:
        add_ccz_masks(S_alg_16, 1 << 0, ma, mb)
    for (ma, mb) in pairs_B16:
        add_ccz_masks(S_alg_16, 1 << 7, ma, mb)
    add_ccz_masks(S_alg_16, 1 << 14, 1 << 15, bridge_16_mask)

    S_thm1_16 = xor_merge_sets([
        theorem1_4k_plus_3_masks(1 << 0, pairs_A16),
        theorem1_4k_plus_3_masks(1 << 7, pairs_B16),
    ])
    add_ccz_masks(S_thm1_16, 1 << 14, 1 << 15, bridge_16_mask)

    # --- Benchmark 3: 3XOR-Ring-14 (Cyclic c_14) ---
    triples_r14 = [tuple(sorted((i, (i + 1) % 14, (i + 2) % 14))) for i in range(14)]
    S_half_r14 = set()
    for j in range(7):
        ma = 1 << ((2 * j) % 14)
        mb = 1 << ((2 * j + 1) % 14)
        mc = 1 << ((2 * j + 2) % 14)
        md = 1 << ((2 * j + 3) % 14)
        add_ccz_masks(S_half_r14, mb, mc, ma ^ md)

    # --- Benchmark 4: 3XOR-Ring-16 (Cyclic c_16) ---
    triples_r16 = [tuple(sorted((i, (i + 1) % 16, (i + 2) % 16))) for i in range(16)]
    S_half_r16 = set()
    for j in range(8):
        ma = 1 << ((2 * j) % 16)
        mb = 1 << ((2 * j + 1) % 16)
        mc = 1 << ((2 * j + 2) % 16)
        md = 1 << ((2 * j + 3) % 16)
        add_ccz_masks(S_half_r16, mb, mc, ma ^ md)

    benchmarks = [
        ("MAX3SAT-14 (Dual K5 + Bridge4)", 14, triples_14, 5, S_alg_14, S_thm1_14),
        ("MAX3SAT-16 (Dual K6 + Bridge4)", 16, triples_16, 7, S_alg_16, S_thm1_16),
        ("3XOR-Ring-14 (Cyclic c_14)",     14, triples_r14, 7, S_half_r14, None),
        ("3XOR-Ring-16 (Cyclic c_16)",     16, triples_r16, 8, S_half_r16, None),
    ]

    print("=" * 105)
    print("EXACT Z_8-VERIFIED FTQC T-COUNT BENCHMARK (0 ANCILLAS, EXHAUSTIVE 2^n VERIFICATION)")
    print("=" * 105)

    for name, n, triples, comp_ccz, S_alg, S_thm1 in benchmarks:
        t0 = time.time()
        M = len(triples)
        naive_T = 7 * M
        S_naive_merged = naive_ccz_parity_set(triples)
        ok_n, msg_n = verify_exact_z8_exhaustive(n, S_naive_merged, triples)
        assert ok_n, f"{name} naive merged failed: {msg_n}"

        ok_a, msg_a = verify_exact_z8_exhaustive(n, S_alg, triples)
        assert ok_a, f"{name} alg failed: {msg_a}"

        if S_thm1 is not None:
            ok_1, msg_1 = verify_exact_z8_exhaustive(n, S_thm1, triples)
            assert ok_1, f"{name} thm1 failed: {msg_1}"
            thm1_T = len(S_thm1)
            S_start = S_thm1
        else:
            thm1_T = None
            S_start = S_alg

        # Run exact TODD from both S_start and S_alg (and S_naive_merged if small enough)
        S_todd_1 = todd_reduce_exact(n, S_start, max_passes=200, top_z=80)
        ok_t1, msg_t1 = verify_exact_z8_exhaustive(n, S_todd_1, triples)
        assert ok_t1, f"{name} TODD(start) failed: {msg_t1}"

        S_todd_2 = todd_reduce_exact(n, S_alg, max_passes=200, top_z=80)
        ok_t2, msg_t2 = verify_exact_z8_exhaustive(n, S_todd_2, triples)
        assert ok_t2, f"{name} TODD(alg) failed: {msg_t2}"

        S_best = S_todd_1 if len(S_todd_1) <= len(S_todd_2) else S_todd_2
        todd_T = len(S_best)
        dt = time.time() - t0

        rec = {
            "name": name,
            "n": n,
            "clauses_M": M,
            "naive_ccz": M,
            "compiled_ccz": comp_ccz,
            "naive_T": naive_T,
            "naive_merged_T": len(S_naive_merged),
            "alg_ccz_T": 7 * comp_ccz,
            "alg_merged_T": len(S_alg),
            "thm1_4k3_T": thm1_T,
            "todd_exact_T": todd_T,
            "t_reduction_factor": round(naive_T / todd_T, 3),
            "t_reduction_pct": round((1.0 - todd_T / naive_T) * 100.0, 2),
            "verified_states": 1 << n,
            "elapsed_sec": round(dt, 2),
            "todd_parities_hex": [hex(v) for v in sorted(S_best)],
        }
        results.append(rec)
        thm1_str = f"{thm1_T:3d} T" if thm1_T is not None else "  N/A"
        print(
            f"{name:32s} | M={M:2d} ({comp_ccz:2d} CCZ) | "
            f"Naive={naive_T:3d} T (merged={len(S_naive_merged):3d}) | "
            f"Alg={len(S_alg):2d} T | Thm1={thm1_str} | "
            f"TODD={todd_T:2d} T ({naive_T/todd_T:.2f}x, -{rec['t_reduction_pct']:.1f}%) | "
            f"[{msg_t1}] ({dt:.2f}s)"
        )

    out_path = pathlib.Path(__file__).parent / "ftqc_tcount_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved verified FTQC T-count results to: {out_path}")


if __name__ == "__main__":
    run_benchmark()
