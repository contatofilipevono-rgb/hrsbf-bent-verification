"""Non-monomial twisted-orthogonality linear kernel search over F_8 (Gamma = 1).

Key exact reduction (all Gamma_i = 1):
Given M = [L; S] in F_8^{m x n}:
  v in F_8^n is a valid additional logical (orthogonal to M, tau(v)=1) iff:
  (1) LINEAR:  sum_i (g_{a,i}^4 g_{b,i}^2) v_i = 0   for all a, b in [m]   ->  v in K_lin(M)
  (2) DEGREE-6: sum_i g_{a,i} v_i^6 = 0             for all a in [m]
  (3) WEIGHT:  wt(v) is odd  (sum_i v_i^7 = 1)
  (4) RANK:    v not in rowspace(M)
(And for a stabilizer candidate s: same (1), (2), (4) except wt(s) is EVEN!)
"""
import numpy as np
from gf import F8


def linear_kernel(M, Gamma=None):
    """Basis (d_K x n) of K_lin(M) = {v : sum Gamma_i g_a^4 g_b^2 v_i = 0, etc.}."""
    M = np.asarray(M, dtype=np.uint8)
    m, n = M.shape
    if Gamma is None:
        Gamma = np.ones(n, dtype=np.uint8)
    Gamma = np.asarray(Gamma, dtype=np.uint8)
    G4 = F8.pw(M, 4)
    G2 = F8.pw(M, 2)
    rows = []
    # When Gamma = 1, all 3 Frobenius conjugates collapse to {g_a^4 g_b^2}.
    # For general Gamma: (g_a^4 g_b^2 Gamma), (g_a^2 g_b^4 Gamma^4), (g_a^4 g_b^2 Gamma^2).
    gams = [Gamma] if np.all(Gamma == 1) else [Gamma, F8.pw(Gamma, 4), F8.pw(Gamma, 2)]
    for gam in gams:
        for a in range(m):
            ga4_gam = F8.vmul(G4[a], gam)
            for b in range(m):
                rows.append(F8.vmul(ga4_gam, G2[b]))
    H = np.array(rows, dtype=np.uint8)
    # Reduce H to RREF first for speed
    R, _ = F8.rref(H)
    return F8.nullspace(R, n=n)


def filter_valid_extensions(M, K_basis, max_enum=500000, want_even=False, rng=None, n_samples=200000):
    """Find vectors v in span(K_basis) satisfying sum_i g_{a,i} v_i^6 = 0 for all a,
    and wt(v) odd (or even if want_even=True), and v not in rowspace(M).
    If (8^d - 1)/7 <= max_enum: EXHAUSTIVE over ALL projective lines in K_lin(M)!
    Otherwise: vectorized random sampling + sparse low-weight combinations of basis vectors."""
    M = np.asarray(M, dtype=np.uint8)
    m, n = M.shape
    d = K_basis.shape[0]
    if d == 0:
        return np.zeros((0, n), dtype=np.uint8), True

    # Projective representatives of F_8^d: first nonzero coord = 1
    total_proj = (8 ** d - 1) // 7
    exhaustive = total_proj <= max_enum

    found = []
    seen = set()

    def test_batch(V):
        # V: (B, n) uint8
        if len(V) == 0:
            return
        # Weight parity check first (fastest!)
        wts = np.count_nonzero(V, axis=1)
        mask = (wts > 0) & ((wts & 1) == (0 if want_even else 1))
        V = V[mask]
        if len(V) == 0:
            return
        # Check sum_i g_{a,i} v_i^6 = 0 for all a in [m]
        V6 = F8.powt[V, 6]  # (B', n)
        ok = np.ones(len(V6), dtype=bool)
        for a in range(m):
            prod = F8.mul[V6, M[a][None, :]]
            s = np.bitwise_xor.reduce(prod, axis=1)
            ok &= (s == 0)
            if not ok.any():
                return
        for v in V[ok]:
            # normalize first nonzero entry to 1
            nz = np.nonzero(v)[0][0]
            vn = F8.mul[F8.inv[int(v[nz])], v]
            key = vn.tobytes()
            if key not in seen:
                seen.add(key)
                found.append(vn)

    if exhaustive:
        # Enumerate all projective vectors in F_8^d in batches of 8192
        BATCH = 8192
        for lead in range(d):
            rem = d - 1 - lead
            cnt = 8 ** rem
            for start in range(0, cnt, BATCH):
                end = min(cnt, start + BATCH)
                idx = np.arange(start, end, dtype=np.int64)
                V = np.broadcast_to(K_basis[lead], (end - start, n)).copy()
                for j in range(rem):
                    c = (idx >> (3 * j)) & 7
                    # XOR F8.mul[c[:, None], K_basis[lead + 1 + j][None, :]]
                    V ^= F8.mul[c[:, None], K_basis[lead + 1 + j][None, :]]
                test_batch(V)
    else:
        if rng is None:
            rng = np.random.default_rng(42)
        # 1. All 1-sparse and 2-sparse combinations of K_basis
        test_batch(K_basis)
        if d <= 40:
            pairs = []
            for i in range(d):
                for j in range(i + 1, d):
                    for c in range(1, 8):
                        pairs.append(K_basis[i] ^ F8.mul[c, K_basis[j]])
            if pairs:
                test_batch(np.array(pairs, dtype=np.uint8))
        # 2. Random dense + sparse (wt 3, 4) combinations
        BATCH = 8192
        done = 0
        while done < n_samples:
            b = min(BATCH, n_samples - done)
            # Mix of dense and sparse
            coeffs = rng.integers(0, 8, size=(b, d), dtype=np.uint8)
            V = np.zeros((b, n), dtype=np.uint8)
            for j in range(d):
                V ^= F8.mul[coeffs[:, j:j + 1], K_basis[j:j + 1, :]]
            test_batch(V)
            done += b

    if not found:
        return np.zeros((0, n), dtype=np.uint8), exhaustive

    # Filter out any v already in rowspace(M)
    rkM = F8.rank(M)
    out = []
    for v in found:
        if F8.rank(np.vstack([M, v[None, :]])) > rkM:
            out.append(v)
    return (np.array(out, dtype=np.uint8) if out else np.zeros((0, n), dtype=np.uint8)), exhaustive
