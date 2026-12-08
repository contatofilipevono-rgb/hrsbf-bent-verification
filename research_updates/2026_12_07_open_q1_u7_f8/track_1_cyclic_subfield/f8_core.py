"""Core F_8 linear algebra, twisted 3-orthogonality, binarized qubit CCZ verification,
and exact minimum distance via compiled bz_f8.exe (Brouwer-Zimmermann over F_8).
"""
import ctypes
import os
import subprocess
import numpy as np

# F_8 = F_2[a] / (a^3 + a + 1), represented as ints 0..7 (bit i = coeff of a^i).
MUL = np.zeros((8, 8), dtype=np.uint8)
for _a in range(8):
    for _b in range(8):
        _r = 0
        for _i in range(3):
            if (_b >> _i) & 1:
                _r ^= (_a << _i)
        for _i in (4, 3):
            if (_r >> _i) & 1:
                _r ^= (0xB << (_i - 3))
        MUL[_a, _b] = _r

INV = np.zeros(8, dtype=np.uint8)
for _a in range(1, 8):
    for _b in range(1, 8):
        if MUL[_a, _b] == 1:
            INV[_a] = _b

POW = np.zeros((8, 8), dtype=np.uint8)
for _a in range(8):
    _p = 1
    for _e in range(8):
        POW[_a, _e] = _p
        _p = int(MUL[_p, _a])

SQ = POW[:, 2].copy()   # x^2
P4 = POW[:, 4].copy()   # x^4
# tr_{F_8/F_2}(x) = x + x^2 + x^4
TR = np.array([x ^ int(SQ[x]) ^ int(P4[x]) for x in range(8)], dtype=np.uint8)
assert list(TR) == [x & 1 for x in range(8)]

# Self-dual normal basis (Eq. 46-47 of arXiv:2608.09727v1):
# alpha_0 = a^2 + a + 1 (7), alpha_1 = a + 1 (3), alpha_2 = a^2 + 1 (5)
SDNB = [7, 3, 5]
for _i in range(3):
    for _j in range(3):
        assert int(TR[MUL[SDNB[_i], SDNB[_j]]]) == (1 if _i == _j else 0)

# Precompute binarization table: for x in F_8, BIN_COORD[x] = (tr(x*a_0), tr(x*a_1), tr(x*a_2))
BIN_COORD = np.zeros((8, 3), dtype=np.uint8)
for _x in range(8):
    for _u in range(3):
        BIN_COORD[_x, _u] = TR[MUL[_x, SDNB[_u]]]

# Binarization matrix M(x)_{u, v} = tr(x * alpha_u * alpha_v)
BIN_MAT = np.zeros((8, 3, 3), dtype=np.uint8)
for _x in range(8):
    for _u in range(3):
        for _v in range(3):
            BIN_MAT[_x, _u, _v] = TR[MUL[MUL[_x, SDNB[_u]], SDNB[_v]]]

BZ_EXE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bz_f8.exe")
MITM_EXE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mitm_f8.exe")
MITM_DLL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "libmitm_f8.dll")

_MITM_LIB = None
if os.path.exists(MITM_DLL_PATH):
    _MITM_LIB = ctypes.CDLL(MITM_DLL_PATH)
    _MITM_LIB.mitm_check_f8.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint8),
    ]
    _MITM_LIB.mitm_check_f8.restype = ctypes.c_int


def mitm_dZ(G1, G0, wmax=6, timeout=60):
    """Exact minimum-weight logical Z solver up to weight wmax via compiled libmitm_f8.dll.
    If G1 is None or has 0 rows, computes exact min nonzero weight of G0^perp up to wmax.
    Returns dict: found (bool), weight (int or None), lower_bound (int), witness (list[(idx, val)] or None).
    """
    G0 = np.ascontiguousarray(G0, dtype=np.uint8)
    r, n = G0.shape
    if G1 is None or len(G1) == 0:
        G1 = np.zeros((0, n), dtype=np.uint8)
        k = 0
    else:
        G1 = np.ascontiguousarray(G1, dtype=np.uint8)
        k = G1.shape[0]
    if _MITM_LIB is not None:
        out_idx = (ctypes.c_int * 16)()
        out_val = (ctypes.c_uint8 * 16)()
        p0 = G0.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8))
        p1 = G1.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)) if k > 0 else ctypes.POINTER(ctypes.c_uint8)()
        w = _MITM_LIB.mitm_check_f8(n, r, k, wmax, p0, p1, out_idx, out_val)
        if w < 0:
            raise RuntimeError(f"libmitm_f8.dll error {w} (n={n}, r={r}, k={k}, wmax={wmax})")
        if w > 0:
            wit = [(int(out_idx[i]), int(out_val[i])) for i in range(w)]
            return {"found": True, "weight": w, "lower_bound": w, "witness": wit}
        return {"found": False, "weight": None, "lower_bound": wmax + 1, "witness": None}
    lines = [f"{n} {r} {k} {wmax}"]
    for row in G0:
        lines.append(" ".join(str(int(x)) for x in row))
    for row in G1:
        lines.append(" ".join(str(int(x)) for x in row))
    inp = "\n".join(lines) + "\n"
    proc = subprocess.run([MITM_EXE], input=inp, text=True, capture_output=True, timeout=timeout)
    if proc.returncode != 0:
        raise RuntimeError(f"mitm_f8.exe failed ({proc.returncode}): {proc.stderr}")
    out_lines = [ln.strip() for ln in proc.stdout.strip().splitlines() if ln.strip()]
    parts = out_lines[0].split()
    if parts[0] == "FOUND":
        w = int(parts[1])
        toks = [int(x) for x in out_lines[1].split()]
        wit = [(toks[2*i], toks[2*i+1]) for i in range(w)]
        return {"found": True, "weight": w, "lower_bound": w, "witness": wit}
    else:
        assert parts[0] == "NONE_UP_TO"
        wm = int(parts[1])
        return {"found": False, "weight": None, "lower_bound": wm + 1, "witness": None}


def f8_add(A, B):
    return np.bitwise_xor(A, B)


def f8_mul(A, B):
    return MUL[A, B]


def f8_matmul(A, B):
    """Exact matrix multiplication over F_8 for uint8 arrays (m, k) x (k, n)."""
    A = np.asarray(A, dtype=np.uint8)
    B = np.asarray(B, dtype=np.uint8)
    m, k = A.shape
    k2, n = B.shape
    assert k == k2
    C = np.zeros((m, n), dtype=np.uint8)
    for t in range(k):
        C ^= MUL[A[:, t:t+1], B[t:t+1, :]]
    return C


def f8_rref(M):
    """Row-reduced echelon form over F_8. Returns (R, pivots)."""
    A = np.array(M, dtype=np.uint8, copy=True)
    if A.size == 0:
        return A, []
    m, n = A.shape
    pivots = []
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
        inv = INV[A[r, c]]
        if inv != 1:
            A[r] = MUL[inv, A[r]]
        for i in range(m):
            if i != r and A[i, c]:
                A[i] ^= MUL[A[i, c], A[r]]
        pivots.append(c)
        r += 1
    return A[:r], pivots


def f8_rank(M):
    _, pivs = f8_rref(M)
    return len(pivs)


def f8_nullspace(M):
    """Basis of right nullspace {x in F_8^n : M x^T = 0} as (n-rank, n) uint8 array."""
    R, pivs = f8_rref(M)
    m, n = M.shape
    piv_set = set(pivs)
    free = [c for c in range(n) if c not in piv_set]
    K = np.zeros((len(free), n), dtype=np.uint8)
    for idx, fc in enumerate(free):
        K[idx, fc] = 1
        for row_i, pc in enumerate(pivs):
            K[idx, pc] = R[row_i, fc]  # char 2: -a = a
    return K


def f8_binarize(G):
    """Binarize m x n matrix G over F_8 to 3m x 3n binary matrix in self-dual normal basis.
    Row block (3a + u) represents alpha_u * g_a; col block (3i + v) represents alpha_v coord of col i.
    """
    G = np.asarray(G, dtype=np.uint8)
    m, n = G.shape
    B = np.zeros((3 * m, 3 * n), dtype=np.uint8)
    for a in range(m):
        for i in range(n):
            B[3*a:3*a+3, 3*i:3*i+3] = BIN_MAT[G[a, i]]
    return B


def check_twisted_3orth_f8(G1, G0, Gamma=None, beta=1):
    """Exact algebraic check over F_8 of Eq. (41/42) AND F_8 trace condition.
    G1: (k, n), G0: (r, n), Gamma: (n,) in F_8^* (defaults to all-1s).
    Returns dict with ok, tau, violations, trace_ok, rank_ok.
    """
    G1 = np.asarray(G1, dtype=np.uint8)
    G0 = np.asarray(G0, dtype=np.uint8)
    k, n = G1.shape
    r, n0 = G0.shape
    assert n == n0
    G = np.vstack([G1, G0]) if r > 0 else G1.copy()
    m = k + r
    if Gamma is None:
        Gamma = np.ones(n, dtype=np.uint8)
    else:
        Gamma = np.asarray(Gamma, dtype=np.uint8)

    rank_ok = (f8_rank(G) == m) and (f8_rank(G0) == r)
    trace_gamma_ok = all(int(TR[MUL[beta, g]]) == 1 for g in Gamma)

    # Compute T[a, b, c] = sum_i Gamma_i * G[a,i]^4 * G[b,i]^2 * G[c,i]
    G4 = P4[G]
    G2 = SQ[G]
    tau = np.zeros(k, dtype=np.uint8)
    violations = 0
    for a in range(m):
        # Multiply Gamma by G4[a]
        w_a = MUL[Gamma, G4[a]]  # (n,)
        for b in range(m):
            w_ab = MUL[w_a, G2[b]]  # (n,)
            # dot with G[c] for all c
            # shape (m, n) -> xor reduce over n
            prods = MUL[w_ab[None, :], G]
            sums = np.bitwise_xor.reduce(prods, axis=1)
            for c in range(m):
                val = int(sums[c])
                if a == b == c and a < k:
                    tau[a] = val
                    if val == 0:
                        violations += 1
                else:
                    if val != 0:
                        violations += 1
    trace_tau_ok = all(int(TR[MUL[beta, t]]) == 1 for t in tau)
    return {
        "ok": bool(rank_ok and trace_gamma_ok and trace_tau_ok and violations == 0),
        "rank_ok": rank_ok,
        "trace_gamma_ok": trace_gamma_ok,
        "trace_tau_ok": trace_tau_ok,
        "violations": violations,
        "tau": [int(t) for t in tau],
    }


def check_qubit_ccz_binarized(G1, G0):
    """Independent qubit-level transversal CCZ check on the binarized (3m x 3n) matrix
    with uniform physical U_7^1 = (local Clifford) * CCZ on every triplet (3i, 3i+1, 3i+2).
    Checks:
    1) Exact cubic tensor T(p,q,r) (mod 2) equals 1 iff {p,q,r} = {3a,3a+1,3a+2} for a<k.
    2) Exact quadratic & linear parts of sum_i (1 - (1-y_{3i})(1-y_{3i+1})(1-y_{3i+2}))
       equals sum_{a<k} (v_{3a} + v_{3a+1} + v_{3a+2} + v_{3a}v_{3a+1} + v_{3a}v_{3a+2} + v_{3a+1}v_{3a+2} + v_{3a}v_{3a+1}v_{3a+2})
       (i.e. ZERO stabilizer terms at degrees 1, 2, AND 3!).
    """
    G1 = np.asarray(G1, dtype=np.uint8)
    G0 = np.asarray(G0, dtype=np.uint8)
    k, n = G1.shape
    r = G0.shape[0]
    G = np.vstack([G1, G0]) if r > 0 else G1.copy()
    B = f8_binarize(G)  # (3m, 3n)
    M = 3 * (k + r)
    # Split B into B0, B1, B2 of shape (M, n)
    b0 = B[:, 0::3]
    b1 = B[:, 1::3]
    b2 = B[:, 2::3]
    # Indicator f(y0,y1,y2) = y0 + y1 + y2 + y0*y1 + y0*y2 + y1*y2 + y0*y1*y2 (mod 2)
    # For a binary vector v in F_2^M, y_u = sum_p v_p b_u[p] (mod 2).
    # Degree 1 coeff of v_p:
    # sum_i (b0[p,i] + b1[p,i] + b2[p,i] + b0[p,i]b1[p,i] + b0[p,i]b2[p,i] + b1[p,i]b2[p,i] + b0[p,i]b1[p,i]b2[p,i]) mod 2
    deg1_ok = True
    for p in range(M):
        c1 = int(np.sum((b0[p] | b1[p] | b2[p])) & 1)
        expected = 1 if p < 3 * k else 0
        if c1 != expected:
            deg1_ok = False
            break

    # Degree 2 coeff of v_p v_q (p < q):
    # Note: y0 y1 = sum_p v_p b0[p]b1[p] + sum_{p<q} v_p v_q (b0[p]b1[q] + b0[q]b1[p])
    # y0 y1 y2 contributes to v_p v_q via terms with two p's and one q, or one p and two q's!
    # Easier: f(y(e_p + e_q)) + f(y(e_p)) + f(y(e_q)) mod 2 = coeff of v_p v_q!
    deg2_ok = True
    # Precompute bitsets of (b0|b1|b2) for single vectors? Just use vectorized numpy!
    # Weight of OR of 3 bits is just ((x0|x1|x2)).
    for p in range(M):
        p0, p1, p2 = b0[p], b1[p], b2[p]
        fp = (p0 | p1 | p2)
        for q in range(p + 1, M):
            q0, q1, q2 = b0[q], b1[q], b2[q]
            fq = (q0 | q1 | q2)
            fpq = ((p0 ^ q0) | (p1 ^ q1) | (p2 ^ q2))
            c2 = int(np.sum(fpq ^ fp ^ fq) & 1)
            expected = 1 if (p < 3 * k and (p // 3) == (q // 3)) else 0
            if c2 != expected:
                deg2_ok = False
                break
        if not deg2_ok:
            break

    # Degree 3 coeff of v_p v_q v_r (p < q < r):
    # = sum_i [f(e_p+e_q+e_r) + f(e_p+e_q) + f(e_p+e_r) + f(e_q+e_r) + f(e_p) + f(e_q) + f(e_r)] mod 2
    # Equivalently, permanent mod 2 of [[b0[p], b1[p], b2[p]], [b0[q],...], [b0[r],...]] summed over i!
    # Vectorize over r for speed using uint64 packing!
    nw = (n + 63) // 64
    def pack_rows(mat):
        res = np.zeros((M, nw), dtype=np.uint64)
        for col in range(n):
            word = col >> 6
            bit = np.uint64(1) << np.uint64(col & 63)
            res[:, word] |= mat[:, col].astype(np.uint64) * bit
        return res
    P0, P1, P2 = pack_rows(b0), pack_rows(b1), pack_rows(b2)
    # popcount table for 16-bit chunks
    POP16 = np.array([bin(i).count("1") for i in range(65536)], dtype=np.uint8)
    def parity_words(arr):
        # arr shape (..., nw) uint64 -> parity mod 2
        x = np.bitwise_xor.reduce(arr, axis=-1) if arr.shape[-1] > 1 else arr[..., 0]
        # xor-fold 64 -> 16
        x = x ^ (x >> np.uint64(32))
        x = x ^ (x >> np.uint64(16))
        return POP16[x & np.uint64(0xFFFF)] & 1

    deg3_ok = True
    bad_triples = 0
    for p in range(M):
        p0, p1, p2 = P0[p], P1[p], P2[p]
        for q in range(p + 1, M):
            # cofactors of (p, q) against r > q:
            c0 = (p1 & P2[q]) ^ (p2 & P1[q])
            c1 = (p0 & P2[q]) ^ (p2 & P0[q])
            c2 = (p0 & P1[q]) ^ (p1 & P0[q])
            if q + 1 >= M:
                continue
            r_slice = slice(q + 1, M)
            det_bits = (c0[None, :] & P0[r_slice]) ^ (c1[None, :] & P1[r_slice]) ^ (c2[None, :] & P2[r_slice])
            par = parity_words(det_bits)
            # Check against expected
            for idx, val in enumerate(par):
                r_idx = q + 1 + idx
                expected = 1 if (p < 3 * k and (p % 3 == 0) and q == p + 1 and r_idx == p + 2) else 0
                if int(val) != expected:
                    deg3_ok = False
                    bad_triples += 1
    return {
        "ok": bool(deg1_ok and deg2_ok and deg3_ok),
        "deg1_ok": deg1_ok,
        "deg2_ok": deg2_ok,
        "deg3_ok": deg3_ok,
        "bad_triples": bad_triples,
    }


def exact_min_weight_diff(D_gen, H_exclude=None, target=0, pmax=0, timeout=60):
    """Exact minimum weight of {z in rowspace(D_gen) : H_exclude z^T != 0}
    (or min nonzero weight of rowspace(D_gen) if H_exclude is None or has 0 rows)
    using compiled bz_f8.exe (Brouwer-Zimmermann over F_8).
    Returns dict: U, L, status ('EXACT'|'BELOW_T'|'CAPPED'), witness (list[int] or None).
    """
    D_gen = np.asarray(D_gen, dtype=np.uint8)
    R_D, _ = f8_rref(D_gen)
    K, n = R_D.shape
    if H_exclude is None or len(H_exclude) == 0:
        H = np.zeros((0, n), dtype=np.uint8)
        kk = 0
    else:
        H = np.asarray(H_exclude, dtype=np.uint8)
        kk = H.shape[0]
    lines = [f"{n} {K} {kk} {target} {pmax}"]
    for row in R_D:
        lines.append(" ".join(str(int(x)) for x in row))
    for row in H:
        lines.append(" ".join(str(int(x)) for x in row))
    inp = "\n".join(lines) + "\n"
    proc = subprocess.run([BZ_EXE], input=inp, text=True, capture_output=True, timeout=timeout)
    if proc.returncode != 0:
        raise RuntimeError(f"bz_f8.exe failed ({proc.returncode}): {proc.stderr}")
    out_lines = [ln.strip() for ln in proc.stdout.strip().splitlines() if ln.strip()]
    parts = out_lines[0].split()
    U = None if parts[0] == "INF" else int(parts[0])
    L = int(parts[1])
    status = parts[2]
    wit = [int(x) for x in out_lines[1].split()] if (U is not None and len(out_lines) > 1) else None
    return {"U": U, "L": L, "status": status, "witness": wit}


def compute_exact_dZ(G1, G0, target=0, pmax=0, timeout=60):
    """Exact qudit Z-distance d_Z = min { wt_{F_8}(z) : z in G0^perp \\ G^perp }.
    Here D = G0^perp, H_exclude = G1 (since z in G0^perp is in G^perp iff G1 z^T = 0).
    """
    G1 = np.asarray(G1, dtype=np.uint8)
    G0 = np.asarray(G0, dtype=np.uint8)
    D = f8_nullspace(G0) if G0.shape[0] > 0 else np.eye(G1.shape[1], dtype=np.uint8)
    return exact_min_weight_diff(D, G1, target=target, pmax=pmax, timeout=timeout)


def compute_exact_dX(G1, G0, target=0, pmax=0, timeout=60):
    """Exact qudit X-distance d_X = min { wt_{F_8}(x) : x in rowspace(G) \\ rowspace(G0) }."""
    G1 = np.asarray(G1, dtype=np.uint8)
    G0 = np.asarray(G0, dtype=np.uint8)
    G = np.vstack([G1, G0]) if G0.shape[0] > 0 else G1.copy()
    H_excl = f8_nullspace(G0) if G0.shape[0] > 0 else np.eye(G1.shape[1], dtype=np.uint8)
    # Wait: x in rowspace(G0) iff H_excl x^T = 0!
    # Wait: H_excl might have > 64 rows for large n! Check bz_f8 MAX k=64.
    if H_excl.shape[0] <= 64:
        return exact_min_weight_diff(G, H_excl, target=target, pmax=pmax, timeout=timeout)
    # Fallback: use G_perp check? No, min nonzero weight of rowspace(G) is a lower bound,
    # or just check dual of G0. For now return min weight of rowspace(G) as LB if k>64.
    res = exact_min_weight_diff(G, None, target=target, pmax=pmax, timeout=timeout)
    res["note"] = "lower_bound_min_wt_G"
    return res


def check_dual_weight_leq3(G0):
    """Fast exact check of dual distance of G0 up to weight 3:
    Returns 1 if zero col, 2 if proportional cols, 3 if 3 F_8-dependent cols, else >=4.
    """
    G0 = np.asarray(G0, dtype=np.uint8)
    r, n = G0.shape
    # Normalize each nonzero column so first nonzero entry is 1
    seen = {}
    cols = []
    for j in range(n):
        col = G0[:, j]
        nz = np.nonzero(col)[0]
        if len(nz) == 0:
            return 1
        inv = INV[col[nz[0]]]
        ncol = tuple(int(MUL[inv, x]) for x in col)
        if ncol in seen:
            return 2
        seen[ncol] = j
        cols.append(col)
    # Check weight 3: col_i + a * col_j = b * col_k  <=> normalized(col_i + a * col_j) in seen
    for i in range(n):
        ci = cols[i]
        for j in range(i + 1, n):
            cj = cols[j]
            for a in range(1, 8):
                s = ci ^ MUL[a, cj]
                nz = np.nonzero(s)[0]
                if len(nz) == 0:
                    return 2
                inv = INV[s[nz[0]]]
                ns = tuple(int(MUL[inv, x]) for x in s)
                if ns in seen and seen[ns] != i and seen[ns] != j:
                    return 3
    return 4


def puncture_even_code(C_gen, k_punct, punct_indices=None):
    """Prop. 5.2 puncturing of an F_8 twisted-3-orthogonal EVEN space C (rowspace of C_gen, shape m x N,
    satisfying sum_{i=0}^{N-1} c1_i^4 c2_i^2 c3_i = 0 for all c1,c2,c3 in C).
    Given k = len(punct_indices) linearly independent columns of C_gen:
    Row-reduce C_gen so those k columns form [I_k; 0] on the punctured coordinates.
    Delete those k coordinates -> remaining n = N - k columns give:
      G1 (top k rows, n cols), G0 (bottom m-k rows, n cols)
    satisfying sum_{i=0}^{n-1} g_{a,i}^4 g_{b,i}^2 g_{c,i} = 1 if a=b=c<k else 0! (char 2: -1 = +1!)
    Returns (G1, G0) or None if the chosen columns don't have rank k.
    """
    C = np.array(C_gen, dtype=np.uint8, copy=True)
    m, N = C.shape
    if punct_indices is None:
        # Take first k pivot columns
        _, pivs = f8_rref(C)
        if len(pivs) < k_punct:
            return None
        punct_indices = pivs[:k_punct]
    k = len(punct_indices)
    if k > m:
        return None
    # Gauss-Jordan eliminate on punct_indices
    for row_i, col in enumerate(punct_indices):
        piv = -1
        for r in range(row_i, m):
            if C[r, col]:
                piv = r
                break
        if piv < 0:
            return None
        if piv != row_i:
            C[[row_i, piv]] = C[[piv, row_i]]
        inv = INV[C[row_i, col]]
        if inv != 1:
            C[row_i] = MUL[inv, C[row_i]]
        for r in range(m):
            if r != row_i and C[r, col]:
                C[r] ^= MUL[C[r, col], C[row_i]]
    keep = [c for c in range(N) if c not in set(punct_indices)]
    G1 = C[:k, keep]
    G0 = C[k:, keep]
    # Note: G0 might lose rank if some row was supported only on punct_indices;
    # wait - if a row of C had support only inside punct_indices, its remaining part is 0,
    # which can be dropped! Let's check full rank of G = [G1; G0].
    G0_rref, _ = f8_rref(G0)
    if f8_rank(np.vstack([G1, G0_rref])) < k + G0_rref.shape[0]:
        return None
    return G1, G0_rref


def compressed_footprint_upper(G0, k):
    """Find an upper bound on Remark C.5 compressed footprint over F_8.
    If we find a basis of rowspace(G0) with greedy low-weight/disjoint rows, pack into
    minimum number of pairwise-disjoint groups (each group uses 1 ancilla qudit = 3 qubits).
    Returns (uncompressed_fp, compressed_fp, num_disjoint_groups).
    """
    G0 = np.asarray(G0, dtype=np.uint8)
    r, n = G0.shape
    uncomp = 3 * (k + r)
    if r == 0:
        return uncomp, uncomp, 0
    # Compute RREF and try finding disjoint pairs/sets in rowspace for small r, or greedy on RREF
    R, _ = f8_rref(G0)
    # Build conflict graph on rows of R: two rows conflict iff supports intersect
    supps = [set(np.nonzero(row)[0].tolist()) for row in R]
    # Greedy coloring of conflict graph (order by decreasing degree)
    adj = [set() for _ in range(r)]
    for i in range(r):
        for j in range(i + 1, r):
            if supps[i] & supps[j]:
                adj[i].add(j)
                adj[j].add(i)
    order = sorted(range(r), key=lambda i: -len(adj[i]))
    colors = {}
    for u in order:
        used = {colors[v] for v in adj[u] if v in colors}
        c = 0
        while c in used:
            c += 1
        colors[u] = c
    n_groups = (max(colors.values()) + 1) if colors else 0
    return uncomp, 3 * (k + n_groups), n_groups


if __name__ == "__main__":
    # Self-test 1: Classic 8->2 d=2 F_8 code (Reed-Solomon eval on F_8, deg <= 1 + puncture?
    # Wait: for RS on F_8 (len 8), sum_{x in F_8} x^d = 0 for 0 <= d <= 6, and = 1 for d = 7!
    # Wait: deg <= 1 => max deg of f^4 g^2 h is 4+2+1 = 7! If f,g,h have deg <= 1, lead coeff is c1^4 c2^2 c3.
    # For 10->2 d=2: let's test the Reed-Solomon / punctured code on F_8^2 (64->8 d=4) and 9->1 d=3!
    # Wait: on F_8 (8 pts), deg <= 0 (just constant 1): sum 1 = 8 = 0! No, that's dim 1.
    # On F_8^* (7 pts) + 0 = 8 pts: take G = [1, x] on F_8 (2 x 8):
    # Wait: sum_{x in F_8} 1^4 1^2 1 = 0, sum x^7 = 7 = 1! Wait: for x != 0, x^7 = 1, so sum_{x in F_8} x^7 = 7 = 1 (in F_2)!
    # So G1 = [x], G0 = [1] on F_8 gives 8 -> 1 d=2! Wait: let's check!
    xs = np.arange(8, dtype=np.uint8)
    G1 = xs[None, :]
    G0 = np.ones((1, 8), dtype=np.uint8)
    res_alg = check_twisted_3orth_f8(G1, G0)
    res_q = check_qubit_ccz_binarized(G1, G0)
    dz = compute_exact_dZ(G1, G0)
    print("8->1 test:", res_alg, res_q, dz)
    assert res_alg["ok"] and res_q["ok"] and dz["U"] == 2 and dz["status"] == "EXACT"

    # Self-test 2: Gong et al. 64->8 d=4 (affine monomials on F_8^2, wait: F_8^2 has 64 points,
    # Wait: 64->8 is length 64 + 8 punctured? Let's test affine space F_8^2 = 64 points!
    # On F_8^2 (64 pts): monomials x^a y^b with a,b in 0..7. Sum x^a y^b = 1 iff a=7 and b=7, else 0!
    # So total degree of x^(4a1+2a2+a3) y^(4b1+2b2+b3) must NEVER hit (7,7) for even code!
    # Wait: if a+b <= 2, max (4a1+2a2+a3)+(4b1+2b2+b3) <= 7*2 = 14! Hits (7,7) ONLY when a1+b1=a2+b2=a3+b3=2!
    # Actually 64->8 is the Reed-Muller code of deg <= 2 on F_8^2? Let's test!
    pts = [(x, y) for x in range(8) for y in range(8)]
    # Wait: 64+8 = 72 points! In Gong et al., 64->8 comes from F_8^2 (64 points) with 8 natural logicals OR 72 points punctured 8 times!
    # Wait: on F_8^2, monomials of deg <= 1 have dim 3: {1, x, y}. Max deg of 7*1 = 7 < 14 -> even!
    # Monomials of max deg (a <= 2, b <= 2, a+b <= 3)? No, let's test the Trace Projection Theorem on a random non-uniform Gamma!
    # Take C = {1, x} on F_8 (8 pts): sum x^7 = 1, NOT even.
    # Take C = {1, x, x^2} on F_8? No, take F_8^* (7 pts) with C = {1} -> sum Gamma_i = 0.
    # Better: take F_8^2 (64 pts), C = span{1, x, y, x^2, xy, y^2} (6 rows).
    # For any monomial x^a y^b in C, a+b <= 2. Wait: for x^2, y^2: (x^2)^4 (y^2)^2 (y^2)^1 = x^8 y^6 = x y^6 != x^7 y^7.
    # What about (xy)^4 (xy)^2 (xy) = x^7 y^7 -> sum = 1!
    # What about (x^2)^4 (y^2)^2 (xy) = x^9 y^5 = x^2 y^5 != x^7 y^7.
    # Wait: let's check {xy} as logical, {1, x, y, x^2, y^2} as stabilizers on F_8^2!
    rows_64 = []
    for a, b in [(1, 1), (0, 0), (1, 0), (0, 1), (2, 0), (0, 2)]:
        rows_64.append([MUL[POW[x, a], POW[y, b]] for x, y in pts])
    M64 = np.array(rows_64, dtype=np.uint8)
    print("64->1 (RM2-like) test:", check_twisted_3orth_f8(M64[:1], M64[1:]), check_qubit_ccz_binarized(M64[:1], M64[1:]))
    print("64->1 dZ:", compute_exact_dZ(M64[:1], M64[1:]))

    # Self-test 3: Trace Projection Theorem!
    # Take C = {1, x} on F_8^* (7 pts) with weight Gamma_i = x_i (so sum x_i * f^4 g^2 h has max deg 1 + 7 = 8;
    # wait: on F_8^*, x^8 = x, and sum_{x in F_8^*} x^d = 0 unless 7 | d (and d > 0) or d = 0!
    # For d in {1, 2, 3, 4, 5, 6}: sum x^d = 0!
    # Wait: take Gamma_i = x_i^2 on F_8^* and C = {1, x}: exponents of f^4 g^2 h are in {0..7}, plus 2 -> {2..9}.
    #Wait: 7 is hit! Take C = {x} (1 row): exp = 7+2 = 9 = 2 mod 7 -> sum = 0!
    # Better: take F_64^* or N=9 cyclic over F_8! Let's test with N=15 or F_8^2 with Gamma(x,y) = x!
    # On F_8^2, C = {1, y, y^2}: sum_{x,y} x * f(y)^4 g(y)^2 h(y) = (sum_x x) * (...) = 0!
    # Restrict to S_1(beta) = {(x,y) : tr(beta * x) = 1} (32 points): check all-ones twisted 3-orthogonality!
    C_test = np.array([[POW[y, a] for x, y in pts] for a in (0, 1, 2)], dtype=np.uint8)
    Gamma_test = np.array([x for x, y in pts], dtype=np.uint8)
    for beta in range(1, 8):
        S1 = [i for i in range(64) if TR[MUL[beta, Gamma_test[i]]] == 1]
        C_sub = C_test[:, S1]
        res = check_twisted_3orth_f8(np.zeros((0, len(S1)), dtype=np.uint8), C_sub)
        assert res["violations"] == 0, f"Failed for beta={beta}"
    print("Trace Projection Theorem self-test PASSED for all 7 betas!")
