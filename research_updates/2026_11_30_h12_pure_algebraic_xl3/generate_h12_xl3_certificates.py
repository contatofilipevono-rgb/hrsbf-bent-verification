#!/usr/bin/env python3
"""
generate_h12_xl3_certificates.py (100% standalone, repo-portable)

Generates compact, pruned, ZERO-BRANCHING, ZERO-INTERPOLATION XL3 polynomial refutation
certificates (proving 1 = 0 in F_2[u_0..u_35]/(u_i^2 + u_i)) for ALL THREE remaining
36-dimensional affine families of H(12,4) (Charts 0, 1, 2 = periodic codes 2, 3, 8):

  - Chart 0 (code 2): 80 closed-form weight-congruence equations
      (43 coord-8 mod-4 Q_j + 19 coord-9 mod-8 C_j + 16 P4-coset mod-8 + 2 P4-coset mod-16 z in {0,15})
  - Chart 1 (code 3): 80 closed-form weight-congruence equations (same)
  - Chart 2 (code 8): 82 closed-form weight-congruence equations
      (43 coord-8 mod-4 Q_j + 19 coord-9 mod-8 C_j + 16 P4-coset mod-8 + 4 P4-coset mod-16 z in {0,5,10,15})

Outputs (written in the same directory as this script):
  - h12_xl3_cert_chart0_code2.json.gz
  - h12_xl3_cert_chart1_code3.json.gz
  - h12_xl3_cert_chart2_code8.json.gz
  - h12_xl3_certificates_summary.json
"""

import gzip
import json
import time
from itertools import combinations
from pathlib import Path
import numpy as np

OUT_DIR = Path(__file__).resolve().parent
REPO_ROOT = OUT_DIR.parents[1]
MODEL_PATH = REPO_ROOT / "quartic_audit_2026_10_17" / "cpu_replay" / "model.json"

ORBIT_REPS = [
    (0,1,2,3), (0,1,2,4), (0,1,2,5), (0,1,2,6), (0,1,2,7),
    (0,4,5,6), (0,3,4,5), (0,2,3,4), (0,1,3,4), (0,1,3,5),
    (0,1,3,6), (0,1,3,7), (0,4,5,7), (0,3,4,6), (0,2,3,5),
    (0,1,4,5), (0,1,4,6), (0,1,4,7), (0,1,4,8), (0,3,4,7),
    (0,2,3,6), (0,1,5,6), (0,1,5,7), (0,1,5,8), (0,3,4,8),
    (0,2,3,7), (0,1,6,7), (0,2,6,7), (0,3,6,7), (0,4,6,7),
    (0,2,5,6), (0,3,5,6), (0,2,4,5), (0,2,4,6), (0,2,4,7),
    (0,2,4,8), (0,3,5,7), (0,2,5,7), (0,2,5,8), (0,3,5,8),
    (0,2,6,8), (0,3,6,8), (0,3,6,9),
]

FILTER_MASKS = [
    255,383,639,509,447,703,765,831,1013,507,479,
    735,893,863,1375,763,927,1003,1005,503,495,751,
    957,879,1391,891,943,1455,1403,759,975,983,987,
    989,887,1399,955,951,1463,1467,1495,1499,1755,
]

FREE_I = [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,25,27,28,29,30,31,32,33,34,35,38,39]
J_GAMMA = [1,2,3,5,6,7,8,9,11,12,13,16,17,20,21,22,25,27,28,29,30,32,34,36,38,39,41]

def build_phi_from_main_tex(alpha, beta, gamma, delta):
    def eval_phi(u_vec):
        c = [0] * 43
        for idx, ci in enumerate(FREE_I):
            c[ci] = u_vec[idx]
        c[24] = alpha ^ c[15] ^ c[18] ^ c[19] ^ c[23]
        c[40] = beta
        c[42] = delta
        c[26] = beta ^ delta
        c[36] = c[1] ^ c[7] ^ c[9] ^ c[18] ^ c[24] ^ c[32] ^ c[34]
        c[37] = c[0] ^ c[1] ^ c[2] ^ c[6] ^ c[7] ^ c[9] ^ c[12] ^ c[15] ^ c[18] ^ c[23] ^ c[24] ^ c[25] ^ c[32] ^ c[34] ^ c[36]
        c[41] = gamma
        for j in J_GAMMA:
            if j != 41:
                c[41] ^= c[j]
        return sum(c[j] << j for j in range(43))
    off = eval_phi([0] * 36)
    bas = [eval_phi([1 if k == i else 0 for k in range(36)]) ^ off for i in range(36)]
    return off, bas

def build_tt43():
    xs = np.arange(4096, dtype=np.uint32)
    tt = np.zeros((43, 4096), dtype=np.uint8)
    seen = set()
    for j, rep in enumerate(ORBIT_REPS):
        s = set()
        for r in range(12):
            m = sum(1 << ((i + r) % 12) for i in rep)
            if m not in s:
                s.add(m)
                assert m not in seen
                seen.add(m)
                tt[j] ^= ((xs & m) == m).astype(np.uint8)
    assert len(seen) == 495
    return tt

def build_deg3_bit_table(n=36):
    monoms = []
    bit_of = {}
    bounds = {}
    for d in (0, 1, 2, 3):
        lo = len(monoms)
        for comb in combinations(range(n), d):
            bit_of[comb] = len(monoms)
            monoms.append(comb)
        bounds[d] = (lo, len(monoms))
    lo3 = bounds[3][0]
    mul_bit = []
    for v in range(n):
        arr = [0] * lo3
        for b in range(lo3):
            t = monoms[b]
            nt = t if v in t else tuple(sorted(t + (v,)))
            arr[b] = 1 << bit_of[nt]
        mul_bit.append(arr)
    return monoms, bit_of, bounds, mul_bit

def mul_deg2_int_by_var(r, mul_v):
    out = 0
    tmp = r
    while tmp:
        lb = tmp & -tmp
        out ^= mul_v[lb.bit_length() - 1]
        tmp ^= lb
    return out

def build_exact_mod4_poly(off_tt, bas_tt, pts, bit_of):
    v0 = off_tt[pts].astype(np.int32)
    B = bas_tt[:, pts].astype(np.int32)
    w0 = int(v0.sum())
    ws = B.sum(axis=1)
    assert (w0 & 1) == 0 and np.all((ws & 1) == 0)
    v0B = (B @ v0) & 1
    G = (B @ B.T) & 1
    r = 1 if ((w0 >> 1) & 1) else 0
    for i in range(36):
        if (((int(ws[i]) >> 1) ^ int(v0B[i])) & 1):
            r |= 1 << bit_of[(i,)]
    for i in range(36):
        for j in range(i + 1, 36):
            if int(G[i, j]) & 1:
                r |= 1 << bit_of[(i, j)]
    return r

def build_exact_mod8_poly(off_tt, bas_tt, pts, target_bit2, bit_of, add_const_mod8=0):
    v0 = off_tt[pts].astype(np.int32)
    B = bas_tt[:, pts].astype(np.int32)
    w0 = int(v0.sum())
    ws = B.sum(axis=1)
    assert (add_const_mod8 & 1) == 0 and (w0 & 1) == 0 and np.all((ws & 1) == 0)
    v0B = B @ v0
    assert np.all((v0B & 1) == 0)
    G = B @ B.T
    for i in range(36):
        for j in range(i + 1, 36):
            assert (int(G[i, j]) & 1) == 0
    a0 = (w0 + add_const_mod8) & 7
    a1 = ((ws - 2 * v0B) & 7).astype(np.int32)
    s0 = (a0 >> 1) & 1
    s1 = (a1 >> 1) & 1
    b_ints = [sum(1 << int(p) for p in np.flatnonzero(B[i])) for i in range(36)]
    v0_int = sum(1 << int(p) for p in np.flatnonzero(v0))
    r = 1 if (((a0 >> 2) & 1) ^ (int(target_bit2) & 1)) else 0
    for i in range(36):
        if (((int(a1[i]) >> 2) ^ (s0 & int(s1[i]))) & 1):
            r |= 1 << bit_of[(i,)]
    for i in range(36):
        bi = b_ints[i]
        for j in range(i + 1, 36):
            bij = bi & b_ints[j]
            a_ij = (2 * bij.bit_count() + 4 * (bij & v0_int).bit_count()) & 7
            assert (a_ij & 3) == 0
            if (((a_ij >> 2) ^ (int(s1[i]) & int(s1[j]))) & 1):
                r |= 1 << bit_of[(i, j)]
            for k in range(j + 1, 36):
                if (bij & b_ints[k]).bit_count() & 1:
                    r |= 1 << bit_of[(i, j, k)]
    return r

def build_xl3_proof_dag(init_rows, bounds, mul_bit):
    nodes = []
    pivs = {}
    def insert_one(r, base_node_id):
        used = [base_node_id]
        while r:
            b = r.bit_length() - 1
            entry = pivs.get(b)
            if entry is not None:
                p_poly, p_nid = entry
                r ^= p_poly
                used.append(p_nid)
            else:
                if len(used) == 1:
                    nid = base_node_id
                else:
                    nid = len(nodes)
                    nodes.append(("XOR", used))
                pivs[b] = (r, nid)
                return b, nid
        return None, None
    for idx, r in enumerate(init_rows):
        nid = len(nodes)
        nodes.append(("IN", idx))
        b, _ = insert_one(r, nid)
        if b == 0:
            return pivs[0][1], nodes, {"rounds": 0, "rank": len(pivs)}
    lo3 = bounds[3][0]
    expanded = set()
    rnd = 0
    while 0 not in pivs:
        to_expand = [b for b in sorted(pivs) if b < lo3 and b not in expanded]
        if not to_expand:
            break
        rnd += 1
        for b in to_expand:
            expanded.add(b)
            p_poly, p_nid = pivs[b]
            for v in range(36):
                mr = mul_deg2_int_by_var(p_poly, mul_bit[v])
                if not mr:
                    continue
                mul_nid = len(nodes)
                nodes.append(("MUL", p_nid, v))
                nb, _ = insert_one(mr, mul_nid)
                if nb == 0:
                    return pivs[0][1], nodes, {"rounds": rnd, "rank": len(pivs)}
    raise RuntimeError("Did not derive 1 = 0!")

def prune_dag(root_id, nodes):
    reachable = set()
    stack = [root_id]
    while stack:
        nid = stack.pop()
        if nid in reachable:
            continue
        reachable.add(nid)
        op = nodes[nid]
        if op[0] == "MUL":
            stack.append(op[1])
        elif op[0] == "XOR":
            for c in op[1]:
                stack.append(c)
    order = sorted(reachable)
    remap = {old: new for new, old in enumerate(order)}
    pruned = []
    n_in = n_mul = n_xor = 0
    used_inputs = set()
    for old in order:
        op = nodes[old]
        if op[0] == "IN":
            pruned.append(["IN", op[1]])
            n_in += 1
            used_inputs.add(op[1])
        elif op[0] == "MUL":
            pruned.append(["MUL", remap[op[1]], op[2]])
            n_mul += 1
        else:
            pruned.append(["XOR", [remap[c] for c in op[1]]])
            n_xor += 1
    assert remap[root_id] == len(pruned) - 1
    return pruned, {
        "raw_nodes": len(nodes),
        "pruned_nodes": len(pruned),
        "n_in_used": n_in,
        "n_mul": n_mul,
        "n_xor": n_xor,
        "used_input_indices": sorted(used_inputs),
    }

def main():
    t0 = time.time()
    tt43 = build_tt43()
    model = json.loads(MODEL_PATH.read_text(encoding="utf-8")) if MODEL_PATH.exists() else None

    coord8 = []
    for mask in FILTER_MASKS:
        bits = [i for i in range(12) if (mask >> i) & 1]
        pts = np.zeros(256, dtype=np.uint32)
        for bi, b in enumerate(bits): pts |= (((np.arange(256, dtype=np.uint32) >> bi) & 1) << b)
        coord8.append(pts)

    coord9 = []
    seen9 = set()
    for comb in combinations(range(12), 9):
        m = sum(1 << i for i in comb)
        if m in seen9: continue
        y = m
        while y not in seen9:
            seen9.add(y); y = ((y << 1) & 0xFFF) | (y >> 11)
        bits = [i for i in range(12) if (m >> i) & 1]
        pts = np.zeros(512, dtype=np.uint32)
        for bi, b in enumerate(bits): pts |= (((np.arange(512, dtype=np.uint32) >> bi) & 1) << b)
        coord9.append(pts)

    xs = np.arange(4096, dtype=np.uint32)
    z_of_x = (xs & 0xF) ^ ((xs >> 4) & 0xF) ^ ((xs >> 8) & 0xF)
    p4_cosets = [np.flatnonzero(z_of_x == z).astype(np.uint32) for z in range(16)]

    _, bit_of3, bounds3, mul_bit3 = build_deg3_bit_table(36)
    summary = {}

    specs = [
        (0, 2, (0, 1, 0, 0), [0, 15]),
        (1, 3, (1, 1, 0, 0), [0, 15]),
        (2, 8, (0, 0, 0, 1), [0, 5, 10, 15]),
    ]
    for ch_idx, code, (al, be, ga, de), z_p3 in specs:
        t_c = time.time()
        off, bas = build_phi_from_main_tex(al, be, ga, de)
        if model is not None:
            assert off == model["charts"][ch_idx]["offset"]
            assert bas == model["charts"][ch_idx]["basis"]
        off_tt = np.zeros(4096, dtype=np.uint8)
        for j in range(43):
            if (off >> j) & 1: off_tt ^= tt43[j]
        bas_tt = np.zeros((36, 4096), dtype=np.uint8)
        for i, bm in enumerate(bas):
            for j in range(43):
                if (bm >> j) & 1: bas_tt[i] ^= tt43[j]

        g = np.array([int(off_tt[y | (y << 4) | (y << 8)]) for y in range(16)], dtype=np.int64)
        sb = [1 if sum((-1 if (g[y] ^ (bin(b & y).count("1") & 1)) else 1) for y in range(16)) % 3 == 1 else -1 for b in range(16)]
        K4 = [128 - 2 * sum((-sb[b] if (bin(b & z).count("1") & 1) else sb[b]) for b in range(16)) for z in range(16)]

        q_rows = [build_exact_mod4_poly(off_tt, bas_tt, pts, bit_of3) for pts in coord8]
        c9_rows = [build_exact_mod8_poly(off_tt, bas_tt, pts, 0, bit_of3) for pts in coord9]
        p4_2_rows = [build_exact_mod8_poly(off_tt, bas_tt, p4_cosets[z], (K4[z] >> 2) & 1, bit_of3) for z in range(16)]
        p4_3_rows = []
        for z in z_p3:
            pts = p4_cosets[z].tolist()
            F_z = np.array([x for x in pts if (((x << 6) & 0xFFF) | (x >> 6)) == x], dtype=np.uint32)
            seen = set(); H_z = []
            for x in pts:
                rx = ((x << 6) & 0xFFF) | (x >> 6)
                if rx != x and x not in seen:
                    seen.add(x); seen.add(rx); H_z.append(x)
            H_z = np.array(H_z, dtype=np.uint32)
            assert not np.any(bas_tt[:, F_z])
            wF = int(off_tt[F_z].sum())
            assert (wF & 3) == 0
            p4_3_rows.append(build_exact_mod8_poly(off_tt, bas_tt, H_z, (K4[z] >> 3) & 1, bit_of3, add_const_mod8=(wF >> 1) & 7))

        init_rows = q_rows + c9_rows + p4_2_rows + p4_3_rows
        root_id, raw_nodes, solve_stats = build_xl3_proof_dag(init_rows, bounds3, mul_bit3)
        pruned, prune_stats = prune_dag(root_id, raw_nodes)

        cert_obj = {
            "chart_index": ch_idx,
            "periodic_code": code,
            "n_vars": 36,
            "n_inputs": len(init_rows),
            "input_layout": {
                "Q_coord8_mod4": [0, 43],
                "C9_coord9_mod8": [43, 62],
                "P4_coset_mod8": [62, 78],
                "P4_coset_mod16_z": z_p3,
                "P4_coset_mod16_range": [78, 78 + len(z_p3)],
            },
            "K4": K4,
            "solve_stats": solve_stats,
            "prune_stats": prune_stats,
            "dag": pruned,
        }
        cert_path = OUT_DIR / f"h12_xl3_cert_chart{ch_idx}_code{code}.json.gz"
        with gzip.open(cert_path, "wt", encoding="utf-8") as f:
            json.dump(cert_obj, f, separators=(",", ":"))
        sz_kb = cert_path.stat().st_size / 1024.0
        print(
            f"Chart {ch_idx} (code {code}): n_inputs={len(init_rows)}, rounds={solve_stats['rounds']}, "
            f"pruned_nodes={prune_stats['pruned_nodes']} (IN={prune_stats['n_in_used']}, MUL={prune_stats['n_mul']}, XOR={prune_stats['n_xor']}), "
            f"file={cert_path.name} ({sz_kb:.1f} KB, {time.time()-t_c:.2f}s)",
            flush=True,
        )
        summary[f"chart_{ch_idx}_code_{code}"] = {
            "cert_file": cert_path.name,
            "size_kb": round(sz_kb, 2),
            "n_inputs": len(init_rows),
            "p4_mod16_z": z_p3,
            "solve_stats": solve_stats,
            "prune_stats": prune_stats,
        }

    sum_path = OUT_DIR / "h12_xl3_certificates_summary.json"
    sum_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nSaved {sum_path}. Total elapsed: {time.time() - t0:.2f}s", flush=True)

if __name__ == "__main__":
    main()
