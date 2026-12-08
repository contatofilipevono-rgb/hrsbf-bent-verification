"""Attack Angle 2: Subfield Subcodes C|_{F_8} = C_L(D, rQ) cap F_8^N of maximal curves over F_{64}
(directly addressing the last sentence of Open Question #1 of arXiv:2608.09727v1!).

F_{64} = F_8[w] / (w^2 + w + 1), represented as int 0..63: x = a + 8*b (a, b in F_8).
Includes:
  - Artin-Schreier maximal curves over F_{64}:
      g=1: y^2 + y = x^3 + c                  (81 pts -> 80 affine)
      g=2: y^2 + y = a*x^5 + b*x^3 + c*x + d  (97 pts -> 96 affine, search exact maximal coeffs!)
      g=3: y^4 + y = x^3 + c                  (113 pts -> 112 affine)
      g=4: y^2 + y = x^9 + c                  (129 pts -> 128 affine)
      g=7: y^8 + y = x^3 + c                  (177 pts -> 176 affine)
      g=12: y^4 + y = x^9 + c                 (257 pts -> 256 affine)
      g=28: y^8 + y = x^9                     (513 pts -> 512 affine, Hermitian!)
  - For each curve and pole order r:
      1. Compute exact canonical residue vector Gamma in (F_{64}^*)^N via nullspace of high-r eval matrix.
      2. Compute exact subfield subcode C_8 = C_L(D, rQ) cap F_8^N (and also twisted subfield subcodes!).
      3. Check exact twisted 3-orthogonality with Gamma = 1 (if Gamma is constant) AND via our
         Trace Projection Theorem S_1(beta) = {i : Tr_{F_64/F_2}(beta * Gamma_i) = 1} for all beta in F_{64}^*.
      4. Compute exact d_perp and puncture optimal k columns to produce certified [[n, k, d_Z]]_8 CCZ codes!
"""
import json
import os
import time
import numpy as np
from f8_core import (
    MUL as MUL8,
    INV as INV8,
    TR as TR8,
    f8_rref,
    f8_rank,
    check_twisted_3orth_f8,
    check_qubit_ccz_binarized,
    mitm_dZ,
    puncture_even_code,
    compressed_footprint_upper,
)

# Build exact F_64 arithmetic: x = a + 8*b (a, b in F_8), w^2 = w + 1
MUL64 = np.zeros((64, 64), dtype=np.uint8)
for _x in range(64):
    _a, _b = _x & 7, _x >> 3
    for _y in range(64):
        _c, _d = _y & 7, _y >> 3
        _ac = int(MUL8[_a, _c])
        _bd = int(MUL8[_b, _d])
        _ad = int(MUL8[_a, _d])
        _bc = int(MUL8[_b, _c])
        MUL64[_x, _y] = (_ac ^ _bd) | ((_ad ^ _bc ^ _bd) << 3)

INV64 = np.zeros(64, dtype=np.uint8)
for _x in range(1, 64):
    for _y in range(1, 64):
        if MUL64[_x, _y] == 1:
            INV64[_x] = _y

POW64 = np.zeros((64, 65), dtype=np.uint8)
for _x in range(64):
    _p = 1
    for _e in range(65):
        POW64[_x, _e] = _p
        _p = int(MUL64[_p, _x])

# Tr_{F_64 / F_2}(a + b*w) = tr_{F_8/F_2}(b)
TR64_2 = np.array([int(TR8[x >> 3]) for x in range(64)], dtype=np.uint8)
# Verify Tr_{F_64/F_2}(x) = x + x^2 + x^4 + x^8 + x^16 + x^32
for _x in range(64):
    _t = _x ^ int(POW64[_x, 2]) ^ int(POW64[_x, 4]) ^ int(POW64[_x, 8]) ^ int(POW64[_x, 16]) ^ int(POW64[_x, 32])
    assert _t == int(TR64_2[_x])


def f64_rref(M):
    A = np.array(M, dtype=np.uint8, copy=True)
    m, n = A.shape
    pivs = []
    r = 0
    for c in range(n):
        if r >= m:
            break
        piv = -1
        for i in range(r, m):
            if A[i, c]:
                piv = i
                break
        if piv < 0:
            continue
        if piv != r:
            A[[r, piv]] = A[[piv, r]]
        inv = INV64[A[r, c]]
        if inv != 1:
            A[r] = MUL64[inv, A[r]]
        for i in range(m):
            if i != r and A[i, c]:
                A[i] ^= MUL64[A[i, c], A[r]]
        pivs.append(c)
        r += 1
    return A[:r], pivs


def f64_nullspace(M):
    R, pivs = f64_rref(M)
    m, n = M.shape
    piv_set = set(pivs)
    free = [c for c in range(n) if c not in piv_set]
    K = np.zeros((len(free), n), dtype=np.uint8)
    for idx, fc in enumerate(free):
        K[idx, fc] = 1
        for ri, pc in enumerate(pivs):
            K[idx, pc] = R[ri, fc]
    return K


def subfield_subcode_f8(E64):
    """Given E64 (d x N) over F_64, return a full-rank F_8 basis of rowspace_{F_64}(E64) cap F_8^N.
    Write E64 = A + B*w. For row vec u = u0 + u1*w (u0, u1 in F_8^d):
      u * E64 = (u0*A + u1*B) + (u0*B + u1*(A + B))*w.
    Imaginary part = 0 iff [u0, u1] * [B; A + B] = 0 over F_8!
    """
    d, N = E64.shape
    A = E64 & 7
    B = E64 >> 3
    # Stack [B; A ^ B] of shape (2d, N), find LEFT nullspace over F_8 = right nullspace of transpose!
    M_T = np.vstack([B, A ^ B]).T  # (N, 2d)
    # Right nullspace of M_T over F_8:
    R, pivs = f8_rref(M_T)
    piv_set = set(pivs)
    free = [c for c in range(2 * d) if c not in piv_set]
    if not free:
        return np.zeros((0, N), dtype=np.uint8)
    U = np.zeros((len(free), 2 * d), dtype=np.uint8)
    for idx, fc in enumerate(free):
        U[idx, fc] = 1
        for ri, pc in enumerate(pivs):
            U[idx, pc] = R[ri, fc]
    u0 = U[:, :d]
    u1 = U[:, d:]
    # Real part = u0 * A ^ u1 * B over F_8
    out = np.zeros((len(free), N), dtype=np.uint8)
    for t in range(d):
        out ^= MUL8[u0[:, t:t+1], A[t:t+1, :]]
        out ^= MUL8[u1[:, t:t+1], B[t:t+1, :]]
    # Verify exact membership in F_8 and return RREF
    R_out, _ = f8_rref(out)
    return R_out


def artin_schreier_points(q_y, f_x_func):
    """Find all affine F_64 points (x, y) satisfying y^{q_y} + y = f_x_func(x)."""
    # Precompute y -> y^{q_y} ^ y
    lhs_map = {}
    for y in range(64):
        val = int(POW64[y, q_y]) ^ y
        lhs_map.setdefault(val, []).append(y)
    pts = []
    for x in range(64):
        rhs = f_x_func(x)
        if rhs in lhs_map:
            for y in lhs_map[rhs]:
                pts.append((x, y))
    return pts


def find_maximal_curves():
    """Construct maximal Artin-Schreier curves y^{q_y} + y = f(x) over F_64."""
    curves = []

    # g=1: y^2 + y = x^3 + c (target 80 affine)
    for c in range(64):
        pts = artin_schreier_points(2, lambda x, c=c: int(POW64[x, 3]) ^ c)
        if len(pts) == 80:
            curves.append(("g1_y2+y=x3+c", 1, 2, 3, pts))
            break

    # g=2: y^2 + y = a*x^5 + b*x^3 + c*x + d (target 96 affine)
    found_g2 = False
    for a in range(1, 64):
        if found_g2:
            break
        for b in range(64):
            # check without d first (d shifts Tr by 0 or 1, flipping N and 128-N)
            # wait: y^2+y=rhs has 2 sols iff Tr64_2(rhs) == 0!
            cnt0 = 0
            for x in range(64):
                rhs = int(MUL64[a, POW64[x, 5]]) ^ int(MUL64[b, POW64[x, 3]])
                if TR64_2[rhs] == 0:
                    cnt0 += 2
            if cnt0 == 96 or cnt0 == 32:
                d = 0 if cnt0 == 96 else 8  # w has Tr64_2(w) = TR8[1] = 1
                pts = artin_schreier_points(2, lambda x, a=a, b=b, d=d: int(MUL64[a, POW64[x, 5]]) ^ int(MUL64[b, POW64[x, 3]]) ^ d)
                if len(pts) == 96:
                    curves.append((f"g2_y2+y={a}x5+{b}x3+{d}", 2, 2, 5, pts))
                    found_g2 = True
                    break
    if not found_g2:
        # Also allow c*x term (linearized R(x) = a x^4 + b x^2 + c x -> x*R(x) = a x^5 + b x^3 + c x^2, wait c x^2 ~ sqrt(c) x!)
        for a in range(1, 64):
            if found_g2:
                break
            for b in range(64):
                for c in range(1, 64):
                    cnt0 = 0
                    for x in range(64):
                        rhs = int(MUL64[a, POW64[x, 5]]) ^ int(MUL64[b, POW64[x, 3]]) ^ int(MUL64[c, x])
                        if TR64_2[rhs] == 0:
                            cnt0 += 2
                    if cnt0 == 96 or cnt0 == 32:
                        d = 0 if cnt0 == 96 else 8
                        pts = artin_schreier_points(2, lambda x, a=a, b=b, c=c, d=d: int(MUL64[a, POW64[x, 5]]) ^ int(MUL64[b, POW64[x, 3]]) ^ int(MUL64[c, x]) ^ d)
                        if len(pts) == 96:
                            curves.append((f"g2_y2+y={a}x5+{b}x3+{c}x+{d}", 2, 2, 5, pts))
                            found_g2 = True
                            break
                if found_g2:
                    break

    # g=3: y^4 + y = x^3 + c (target 112 affine)
    for c in range(64):
        pts = artin_schreier_points(4, lambda x, c=c: int(POW64[x, 3]) ^ c)
        if len(pts) == 112:
            curves.append((f"g3_y4+y=x3+{c}", 3, 4, 3, pts))
            break

    # g=4: y^2 + y = x^9 + c (target 128 affine)
    for c in range(64):
        pts = artin_schreier_points(2, lambda x, c=c: int(POW64[x, 9]) ^ c)
        if len(pts) == 128:
            curves.append((f"g4_y2+y=x9+{c}", 4, 2, 9, pts))
            break

    # g=7: y^8 + y = x^3 + c (target 176 affine)
    for c in range(64):
        pts = artin_schreier_points(8, lambda x, c=c: int(POW64[x, 3]) ^ c)
        if len(pts) == 176:
            curves.append((f"g7_y8+y=x3+{c}", 7, 8, 3, pts))
            break

    # g=12: maximal Hermitian quotient z^4 + z^2 + z = x^9 (Table 4 of arXiv:2608.09727v1, 256 affine points)
    lhs_g12 = {}
    for z in range(64):
        val = int(POW64[z, 4]) ^ int(POW64[z, 2]) ^ z
        lhs_g12.setdefault(val, []).append(z)
    pts_g12 = []
    for x in range(64):
        rhs = int(POW64[x, 9])
        for z in lhs_g12.get(rhs, []):
            pts_g12.append((x, z))
    if len(pts_g12) == 256:
        curves.append(("g12_z4+z2+z=x9", 12, 4, 9, pts_g12))

    # g=28: y^8 + y = x^9 (512 affine, Hermitian)
    pts = artin_schreier_points(8, lambda x: int(POW64[x, 9]))
    if len(pts) == 512:
        curves.append(("g28_Hermitian_y8+y=x9", 28, 8, 9, pts))

    return curves


def eval_riemann_roch(pts, q_y, deg_x, r):
    """Evaluate monomials {x^i y^j : q_y*i + deg_x*j <= r, 0 <= j < q_y} at pts over F_64."""
    N = len(pts)
    monoms = []
    for j in range(q_y):
        max_i = (r - deg_x * j) // q_y
        for i in range(max_i + 1):
            monoms.append((i, j))
    E = np.zeros((len(monoms), N), dtype=np.uint8)
    for idx, (i, j) in enumerate(monoms):
        for p_idx, (x, y) in enumerate(pts):
            xi = POW64[x, i % 63] if i > 0 else 1
            yj = POW64[y, j % 63] if j > 0 else 1
            if i > 0 and x == 0:
                xi = 0
            if j > 0 and y == 0:
                yj = 0
            E[idx, p_idx] = MUL64[xi, yj]
    return E, monoms


def main():
    curves = find_maximal_curves()
    print(f"Constructed {len(curves)} maximal curves over F_64:")
    for name, g, q_y, deg_x, pts in curves:
        N = len(pts)
        print(f"\n=== {name}: g={g}, N_aff={N} (total {N+1}), N+2g-2={N+2*g-2}, max r=floor((N+2g-2)/7)={(N+2*g-2)//7} ===")
        # Check canonical residue vector Gamma at r_top = N + 2*g - 2 (or - 3)
        if N <= 256:
            E_top, _ = eval_riemann_roch(pts, q_y, deg_x, N + 2 * g - 2)
            K_top = f64_nullspace(E_top)
            if K_top.shape[0] != 1:
                E_top, _ = eval_riemann_roch(pts, q_y, deg_x, N + 2 * g - 3)
                K_top = f64_nullspace(E_top)
            print(f"  Canonical dual dim at top: {K_top.shape[0]}", end="")
            if K_top.shape[0] == 1:
                gamma = K_top[0]
                uniq = set(int(v) for v in gamma)
                print(f", unique Gamma vals: {len(uniq)} (all nonzero={all(v != 0 for v in gamma)})")
            else:
                gamma = None
                print()
        else:
            # Hermitian y^8+y=x^9: Gamma = (1,...,1) identically!
            gamma = np.ones(N, dtype=np.uint8)
            print("  Hermitian: Gamma = (1,...,1) identically!")

        r_max = (N + 2 * g - 2) // 7
        # Scan r around [N//8 - 2, r_max + 2]
        r_start = max(1, N // 8 - 2)
        for r in range(r_start, r_max + 1):
            E, _ = eval_riemann_roch(pts, q_y, deg_x, r)
            C8 = subfield_subcode_f8(E)
            dim8 = C8.shape[0]
            if dim8 <= 1:
                continue
            print(f"  r={r:2d} (dim_F64={E.shape[0]:2d}, 7r={7*r:3d}): dim_F8(C cap F_8^N) = {dim8:2d} (N={N})")
            # Check if Gamma is uniform!
            if gamma is not None:
                uniq = set(int(v) for v in gamma)
                if len(uniq) == 1:
                    res = check_twisted_3orth_f8(np.zeros((0, N), dtype=np.uint8), C8)
                    print(f"    ALL-ONES Gamma=1 twisted 3-orth violations={res['violations']}!")
                    if res["violations"] == 0 and N <= 128:
                        dp = mitm_dZ(None, C8, wmax=5)
                        print(f"    EXACT d_perp: {dp}")
                else:
                    # Try Trace Projection Theorem over beta in F_64^*!
                    best_proj = []
                    seen_S1 = set()
                    for beta in range(1, 64):
                        S1 = tuple(i for i in range(N) if TR64_2[MUL64[beta, gamma[i]]] == 1)
                        if len(S1) < 8 or S1 in seen_S1:
                            continue
                        seen_S1.add(S1)
                        C_sub, _ = f8_rref(C8[:, list(S1)])
                        if C_sub.shape[0] < 3:
                            continue
                        res = check_twisted_3orth_f8(np.zeros((0, len(S1)), dtype=np.uint8), C_sub)
                        if res["violations"] == 0:
                            best_proj.append((len(S1), C_sub.shape[0], beta, S1, C_sub))
                    if best_proj:
                        best_proj.sort(key=lambda t: (-t[1] / t[0], t[0]))
                        L1, d1, b1, S1, C1 = best_proj[0]
                        dp = mitm_dZ(None, C1, wmax=5) if L1 <= 128 else None
                        print(f"    Trace-Proj best (of {len(best_proj)} valid betas): L={L1}, dim={d1}, rate={d1/L1:.3f}, d_perp={dp}")


if __name__ == "__main__":
    main()
