"""
Track A: Explicit Finite Binary Extension-Field Hermitian & Algebraic-Geometry
Magic-State Distillation Code Engine.

Implements:
1. Exact arithmetic in GF(2^m) for m in {2, 3, 4, 5, 6, 8}, including
   self-dual (trace-orthogonal) bases Tr(e_i e_j) = delta_{ij}.
2. Exact minimal-rank bilinear multiplication tensors (A, B, C) of GF(2^m)
   over GF(2):
     m=2 (F_4):   mu = 3  (Karatsuba / symmetric)
     m=3 (F_8):   mu = 6  (degree-2 Karatsuba mod t^3 + t + 1)
     m=4 (F_16):  mu = 9  (nested F_16 / F_4 / F_2: 3 x 3)
     m=5 (F_32):  mu = 13 (exact Montgomery 5-term degree-4 mod t^5 + t^2 + 1)
     m=6 (F_64):  mu = 15 (exact Lagrange/CRT on P^1(F_4): 5 x 3)
     m=8 (F_256): mu = 24 (exact CRT on P^1(F_4) + deg-2 place: 8 x 3)
3. Exact maximal disjoint-CCZ subrank bases (U, V, W) of size
   p(m) = floor((m + 1) / 2) satisfying Tr(u_a v_b w_c) = delta_{a=b=c}:
     p(2)=1, p(3)=2, p(4)=2, p(5)=3, p(6)=3, p(8)=4.
4. Explicit algebraic curves with exact rational points, Riemann-Roch bases
   L(r P_inf), and exact zero-gap canonical residue weights lambda_P:
     - Reed-Solomon (P^1, g=0) over F_8, F_16, F_32, F_64, F_256
     - Hermitian curves H_{q0}: y^{q0} + y = x^{q0+1} over F_4, F_16, F_64
     - Artin-Schreier maximal/quotient curves y^{d_y} + y = x^{d_x}
       (e.g., z^2+z=x^9 and y^8+y=x^3 over F_64; z^2+z=x^17 and z^4+z=x^17
       over F_256, with exact fiber-subset puncturing L <= |X_max|)
     - Suzuki curves S_8 (over F_8, N=64, g=14) and S_32 (over F_32, N=1024, g=124)
5. Exact binary 3-block transversal-CCZ CSS code builder (H_X, H_Z, L_X, L_Z)
   per block with analytically proven Riemann-Roch/Goppa distance lower bounds
   d_Z >= r - K - 2g + 2 and d_X >= d_min(Im A) * (N - r).
"""

from __future__ import annotations
import numpy as np
from dataclasses import dataclass
from typing import List, Tuple, Optional, Dict

# Primitive irreducible polynomials over GF(2)
IRRED_POLY = {
    2: 0b111,        # t^2 + t + 1
    3: 0b1011,       # t^3 + t + 1
    4: 0b10011,      # t^4 + t + 1
    5: 0b100101,     # t^5 + t^2 + 1
    6: 0b1000011,    # t^6 + t + 1
    8: 0b100011101,  # t^8 + t^4 + t^3 + t^2 + 1
}

# Verified maximal symmetric disjoint-CCZ subrank bases U (=V=W) in GF(2^m)
# satisfying Tr(u_a u_b u_c) = delta_{a=b=c}, achieving exact upper bound floor((m+1)/2).
# For m=2, Tr(x^3)=0 identically so asymmetric (U, V, W) = ([1], [3], [1]) is used.
MAX_SUBRANK_BASES: Dict[int, Tuple[List[int], List[int], List[int]]] = {
    2: ([1], [3], [1]),
    3: ([1, 6], [1, 6], [1, 6]),
    4: ([15, 9], [15, 9], [15, 9]),
    5: ([1, 4, 22], [1, 4, 22], [1, 4, 22]),
    6: ([10, 49, 6], [10, 49, 6], [10, 49, 6]),
    8: ([200, 131, 229, 84], [200, 131, 229, 84], [200, 131, 229, 84]),
}


def gf2_inv(M: np.ndarray) -> np.ndarray:
    """Exact inverse of an invertible square binary matrix over GF(2)."""
    n = M.shape[0]
    aug = np.hstack([(M.astype(np.uint8) & 1).copy(), np.eye(n, dtype=np.uint8)])
    for col in range(n):
        piv = None
        for r in range(col, n):
            if aug[r, col]:
                piv = r
                break
        if piv is None:
            raise ValueError("Singular matrix over GF(2)")
        if piv != col:
            aug[[col, piv]] = aug[[piv, col]]
        for r in range(n):
            if r != col and aug[r, col]:
                aug[r] ^= aug[col]
    return aug[:, n:]


def gf2_rref(M: np.ndarray) -> Tuple[np.ndarray, List[int]]:
    """Reduced row echelon form over GF(2), returning (R, pivot_cols)."""
    R = (M.astype(np.uint8) & 1).copy()
    rows, cols = R.shape
    pivs: List[int] = []
    r = 0
    for c in range(cols):
        if r >= rows:
            break
        nz = np.flatnonzero(R[r:, c])
        if nz.size == 0:
            continue
        piv = r + int(nz[0])
        if piv != r:
            R[[r, piv]] = R[[piv, r]]
        # Eliminate other rows
        others = np.flatnonzero(R[:, c])
        for rr in others:
            if rr != r:
                R[rr] ^= R[r]
        pivs.append(c)
        r += 1
    return R, pivs


def gf2_nullspace(M: np.ndarray) -> np.ndarray:
    """Basis of right kernel {x : M x = 0} over GF(2) as rows."""
    R, pivs = gf2_rref(M)
    cols = M.shape[1]
    piv_set = set(pivs)
    free_cols = [c for c in range(cols) if c not in piv_set]
    basis = np.zeros((len(free_cols), cols), dtype=np.uint8)
    for idx, fc in enumerate(free_cols):
        basis[idx, fc] = 1
        for r_idx, pc in enumerate(pivs):
            if R[r_idx, fc]:
                basis[idx, pc] = 1
    return basis


def gf2_left_inverse(A: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """
    Given A (mu x m) of full column rank m over GF(2):
    Returns (A_dag (m x mu), P_A ((mu - m) x mu)) such that:
      A_dag @ A = I_m (mod 2),
      P_A @ A = 0 (mod 2),  rank(P_A) = mu - m,  ker(P_A) = Im(A).
    """
    mu, m = A.shape
    R, pivs = gf2_rref(A.T)  # m x mu, rank m
    assert len(pivs) == m, f"A does not have full column rank {m}"
    # Wait: R = E @ A.T where pivs are m linearly independent rows of A!
    # Simpler: row-reduce [A | I_mu] to [I_m ; 0 | T]
    aug = np.hstack([(A.astype(np.uint8) & 1).copy(), np.eye(mu, dtype=np.uint8)])
    r = 0
    for c in range(m):
        nz = np.flatnonzero(aug[r:, c])
        assert nz.size > 0, "A not full column rank"
        piv = r + int(nz[0])
        if piv != r:
            aug[[r, piv]] = aug[[piv, r]]
        for rr in range(mu):
            if rr != r and aug[rr, c]:
                aug[rr] ^= aug[r]
        r += 1
    A_dag = aug[:m, m:].copy()
    P_A = aug[m:, m:].copy()
    assert np.array_equal((A_dag @ A) % 2, np.eye(m, dtype=np.uint8))
    assert not np.any((P_A @ A) % 2)
    return A_dag, P_A


class GF:
    """Exact finite field GF(2^m) with self-dual basis and fast table arithmetic."""

    _cache: Dict[int, "GF"] = {}

    def __new__(cls, m: int):
        if m in cls._cache:
            return cls._cache[m]
        obj = super().__new__(cls)
        obj._init_field(m)
        cls._cache[m] = obj
        return obj

    def _init_field(self, m: int):
        if m not in IRRED_POLY:
            raise ValueError(f"Unsupported m={m}")
        self.m = m
        self.q = 1 << m
        self.poly = IRRED_POLY[m]

        # Multiplication table
        mul = np.zeros((self.q, self.q), dtype=np.int32)
        for a in range(self.q):
            for b in range(self.q):
                p, aa, bb = 0, a, b
                while bb:
                    if bb & 1:
                        p ^= aa
                    aa <<= 1
                    if aa & self.q:
                        aa ^= self.poly
                    bb >>= 1
                mul[a, b] = p
        self.mul = mul

        # Inverse table
        inv = np.zeros(self.q, dtype=np.int32)
        for a in range(1, self.q):
            for b in range(1, self.q):
                if mul[a, b] == 1:
                    inv[a] = b
                    break
        self.inv = inv

        # Power table (a^e for small/arbitrary e)
        self.sq = np.array([mul[a, a] for a in range(self.q)], dtype=np.int32)

        # Trace Tr_{GF(2^m)/GF(2)}
        tr = np.zeros(self.q, dtype=np.uint8)
        for a in range(self.q):
            t, cur = 0, a
            for _ in range(m):
                t ^= cur
                cur = mul[cur, cur]
            assert t in (0, 1)
            tr[a] = t
        self.tr = tr

        # Self-dual basis: Tr(e_i e_j) = delta_{ij}
        cur_space = list(range(1, self.q))
        basis: List[int] = []
        for step in range(m):
            found = None
            for v in cur_space:
                if tr[mul[v, v]] != 1:
                    continue
                if step == m - 1:
                    found = v
                    break
                rem = [w for w in cur_space if tr[mul[v, w]] == 0 and w != v]
                if any(tr[mul[w, w]] == 1 for w in rem):
                    found = v
                    cur_space = rem
                    break
            assert found is not None
            basis.append(found)
        self.sd_basis = basis
        for i in range(m):
            for j in range(m):
                assert tr[mul[basis[i], basis[j]]] == (1 if i == j else 0)

        # Coordinate map phi: x -> [Tr(x e_0), ..., Tr(x e_{m-1})]
        phi = np.zeros((self.q, m), dtype=np.uint8)
        for x in range(self.q):
            for i in range(m):
                phi[x, i] = tr[mul[x, basis[i]]]
        self.phi = phi

        # Change of basis matrix M: sd_coords(x) = M @ poly_coords(x)
        M = np.zeros((m, m), dtype=np.uint8)
        for j in range(m):
            M[:, j] = phi[1 << j]
        self.poly_to_sd = M
        self.sd_to_poly = gf2_inv(M)

        # Trilinear trace tensor T[i, j, k] = Tr(e_i e_j e_k)
        T = np.zeros((m, m, m), dtype=np.uint8)
        for i in range(m):
            for j in range(m):
                for k in range(m):
                    T[i, j, k] = tr[mul[mul[basis[i], basis[j]], basis[k]]]
        self.T = T

    def pow(self, a: int, e: int) -> int:
        res = 1
        base = int(a)
        exp = int(e)
        while exp > 0:
            if exp & 1:
                res = int(self.mul[res, base])
            base = int(self.mul[base, base])
            exp >>= 1
        return res

    def pow_vec(self, arr: np.ndarray, e: int) -> np.ndarray:
        res = np.ones_like(arr, dtype=np.int32)
        base = arr.astype(np.int32).copy()
        exp = int(e)
        while exp > 0:
            if exp & 1:
                res = self.mul[res, base]
            base = self.mul[base, base]
            exp >>= 1
        return res

    def rref_fq(self, M: np.ndarray) -> Tuple[np.ndarray, List[int]]:
        """Exact RREF over GF(2^m)."""
        R = M.astype(np.int32).copy()
        rows, cols = R.shape
        pivs: List[int] = []
        r = 0
        mul = self.mul
        inv = self.inv
        for c in range(cols):
            if r >= rows:
                break
            nz = np.flatnonzero(R[r:, c])
            if nz.size == 0:
                continue
            piv = r + int(nz[0])
            if piv != r:
                R[[r, piv]] = R[[piv, r]]
            inv_p = int(inv[R[r, c]])
            if inv_p != 1:
                R[r] = mul[R[r], inv_p]
            # Eliminate all other rows
            col_vals = R[:, c]
            nz_all = np.flatnonzero(col_vals)
            for rr in nz_all:
                if rr != r:
                    fac = int(col_vals[rr])
                    R[rr] ^= mul[R[r], fac]
            pivs.append(c)
            r += 1
        return R, pivs

    def nullspace_fq(self, M: np.ndarray) -> np.ndarray:
        """Right nullspace of M over GF(2^m) as rows (char 2 so -1 == +1)."""
        R, pivs = self.rref_fq(M)
        cols = M.shape[1]
        piv_set = set(pivs)
        free_cols = [c for c in range(cols) if c not in piv_set]
        basis = np.zeros((len(free_cols), cols), dtype=np.int32)
        for idx, fc in enumerate(free_cols):
            basis[idx, fc] = 1
            for r_idx, pc in enumerate(pivs):
                val = R[r_idx, fc]
                if val:
                    basis[idx, pc] = val
        return basis

    def matmul_fq(self, A: np.ndarray, B: np.ndarray) -> np.ndarray:
        """Exact matrix product A @ B over GF(2^m) using bit-exact Kronecker-BLAS."""
        rA, N = A.shape
        N2, cB = B.shape
        assert N == N2
        if N <= 2048 and rA * cB >= 1024:
            # Bit-exact 2-bit-chunk float64 Kronecker substitution:
            # Max sum of 2*N <= 4096 < 2^13 = 8192; 3 coeffs x 13 bits = 39 bits << 53-bit float64 mantissa!
            m = self.m
            n_chunks = (m + 1) // 2
            BASE = float(1 << 13)
            Ac = np.vstack([
                ((A >> (2 * i)) & 1).astype(np.float64) + BASE * ((A >> (2 * i + 1)) & 1).astype(np.float64)
                for i in range(n_chunks)
            ])
            Bc = np.hstack([
                ((B >> (2 * j)) & 1).astype(np.float64) + BASE * ((B >> (2 * j + 1)) & 1).astype(np.float64)
                for j in range(n_chunks)
            ])
            P_all = np.rint(Ac @ Bc).astype(np.int64)
            planes = [np.zeros((rA, cB), dtype=np.uint8) for _ in range(2 * m)]
            for i in range(n_chunks):
                r0, r1 = i * rA, (i + 1) * rA
                for j in range(n_chunks):
                    c0, c1 = j * cB, (j + 1) * cB
                    P = P_all[r0:r1, c0:c1]
                    s = 2 * (i + j)
                    planes[s] ^= (P & 1).astype(np.uint8)
                    planes[s + 1] ^= ((P >> 13) & 1).astype(np.uint8)
                    if s + 2 < 2 * m:
                        planes[s + 2] ^= ((P >> 26) & 1).astype(np.uint8)
            rem = [1]
            for _ in range(1, 2 * m):
                v = rem[-1] << 1
                if v & self.q:
                    v ^= self.poly
                rem.append(v)
            out = np.zeros((rA, cB), dtype=np.int32)
            for k in range(2 * m - 1):
                if rem[k]:
                    out ^= np.where(planes[k], rem[k], 0)
            return out

        out = np.zeros((rA, cB), dtype=np.int32)
        mul = self.mul
        for k in range(N):
            colA = A[:, k]
            rowB = B[k, :]
            nzA = np.flatnonzero(colA)
            nzB = np.flatnonzero(rowB)
            if nzA.size == 0 or nzB.size == 0:
                continue
            out[np.ix_(nzA, nzB)] ^= mul[colA[nzA][:, None], rowB[nzB][None, :]]
        return out

    def expand_code_to_binary(self, G_fq: np.ndarray) -> np.ndarray:
        """
        Given an F_q-linear basis G_fq (K x N) over GF(2^m), return the exact
        m*K x m*N binary basis of phi(rowsp_{F_q}(G_fq)) in the self-dual basis!
        Rows are phi(e_a * g_i) for i in 0..K-1, a in 0..m-1.
        """
        K, N = G_fq.shape
        m = self.m
        out = np.zeros((K * m, N * m), dtype=np.uint8)
        for a, e_a in enumerate(self.sd_basis):
            scaled = self.mul[G_fq, e_a]  # K x N
            # phi[scaled] has shape (K, N, m) -> reshape to (K, N*m)
            out[a::m, :] = self.phi[scaled].reshape(K, N * m)
        return out

    def subrank_bases(self) -> Tuple[List[int], List[int], List[int]]:
        """Verified maximal disjoint-CCZ subrank bases (U, V, W) in GF(2^m)."""
        U, V, W = MAX_SUBRANK_BASES[self.m]
        p = len(U)
        for a in range(p):
            for b in range(p):
                for c in range(p):
                    val = int(self.tr[self.mul[self.mul[U[a], V[b]], W[c]]])
                    expected = 1 if (a == b == c) else 0
                    assert val == expected, f"Subrank check failed for m={self.m}"
        return U, V, W


def _poly_mult_to_abc(F: GF, U_poly: np.ndarray, V_poly: np.ndarray,
                      W_poly_recon: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Convert polynomial multiplication algorithm (U, V, W_recon) to (A, B, C) in self-dual basis."""
    A = (U_poly @ F.sd_to_poly) % 2
    B = (V_poly @ F.sd_to_poly) % 2
    C = (F.poly_to_sd @ W_poly_recon).T % 2
    T_check = np.einsum("ri,rj,rk->ijk", A, B, C) % 2
    assert np.array_equal(T_check, F.T), f"Multiplication tensor mismatch for m={F.m}"
    # Check full column rank
    for X in (A, B, C):
        _, pivs = gf2_rref(X.T)
        assert len(pivs) == F.m, f"Matrix not full column rank {F.m}"
    return A.astype(np.uint8), B.astype(np.uint8), C.astype(np.uint8)


def _find_f4_subfield(F: GF) -> Tuple[int, int]:
    """Find nontrivial F_4 subfield elements (omega, omega^2) inside GF(2^m) for even m."""
    assert F.m % 2 == 0
    for x in range(2, F.q):
        if (F.mul[x, x] ^ x) == 1:
            return x, x ^ 1
    raise RuntimeError(f"No F_4 subfield in GF(2^{F.m})")


def _build_f4_extension_tensor(m: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Construct exact minimal-rank bilinear multiplication tensor for:
      - m=4 (F_16 / F_4, deg 2): 3 F_4-mults x 3 F_2-mults = 9!
      - m=6 (F_64 / F_4, deg 3): 5 F_4-mults (P^1(F_4)) x 3 = 15!
      - m=8 (F_256 / F_4, deg 4): 8 F_4-mults (5 pts P^1(F_4) + 1 deg-2 place) x 3 = 24!
    All constructed algebraically over F_4 and expanded using F_4's exact rank-3 tensor.
    """
    F = GF(m)
    F4 = GF(2)
    d = m // 2  # degree of F_{2^m} over F_4
    w, w2 = _find_f4_subfield(F)
    f4_elems = [0, 1, w, w2]  # map index 0,1,2,3 (matching F4: 0,1,2,3 where 2^2=3, 2+1=3)
    # Verify isomorphism F4 -> f4_elems
    for i in range(4):
        for j in range(4):
            assert f4_elems[i ^ j] == (f4_elems[i] ^ f4_elems[j])
            assert f4_elems[int(F4.mul[i, j])] == int(F.mul[f4_elems[i], f4_elems[j]])
    f4_to_idx = {el: idx for idx, el in enumerate(f4_elems)}

    # Find an element alpha in F of degree d over F_4 (so 1, alpha, ..., alpha^{d-1} is an F_4-basis of F)
    alpha = None
    min_poly_f4 = None  # coeffs c_0..c_{d-1} in F4 indices so alpha^d = sum c_i alpha^i
    for cand in range(2, F.q):
        if cand in f4_to_idx:
            continue
        pows = [1]
        for _ in range(d):
            pows.append(int(F.mul[pows[-1], cand]))
        # Check if 1, cand, ..., cand^{d-1} are F_4-linearly independent (i.e. span F over F_2 with F_4 basis)
        vecs_f2 = []
        for k in range(d):
            for s in (1, w):
                vecs_f2.append(int(F.mul[pows[k], s]))
        # rank over F_2
        mat = np.array([[(v >> b) & 1 for b in range(m)] for v in vecs_f2], dtype=np.uint8)
        _, pivs = gf2_rref(mat)
        if len(pivs) == m:
            alpha = cand
            # Express alpha^d in F_4-basis {1, alpha, ..., alpha^{d-1}}
            # Solve mat.T @ bits = alpha^d_bits over F_2
            rhs = np.array([(pows[d] >> b) & 1 for b in range(m)], dtype=np.uint8)
            sol = (gf2_inv(mat.T) @ rhs) % 2
            # Pair bits (c0_1, c0_w) -> F4 index (c0_1 * 1 ^ c0_w * 2)
            min_poly_f4 = [int(sol[2 * k] + 2 * sol[2 * k + 1]) for k in range(d)]
            # Verify!
            acc = 0
            for k in range(d):
                acc ^= int(F.mul[f4_elems[min_poly_f4[k]], pows[k]])
            assert acc == pows[d]
            break
    assert alpha is not None

    # Build F_4 multiplication algorithm for degree-(d-1) polynomials a(X), b(X) over F_4:
    # Product c(X) = a(X)*b(X) has degree <= 2d - 2 (length 2d - 1 coeffs over F_4).
    deg_prod = 2 * d - 2
    n_coeff = 2 * d - 1

    # Polynomial evaluation / CRT points over F_4:
    # Each evaluation channel produces an F_4-bilinear product (u_r @ a)(v_r @ b) -> coeff contribution.
    U_f4_rows: List[List[int]] = []
    V_f4_rows: List[List[int]] = []

    if d == 2:
        # 3 points on P^1(F_4): X=0, X=1, X=inf
        pts = [0, 1, "inf"]
        for pt in pts:
            if pt == "inf":
                row = [0, 1]
            else:
                row = [1, pt]
            U_f4_rows.append(row)
            V_f4_rows.append(row)
        # Product values at (0, 1, inf) = (c0, c0+c1+c2, c2)
        eval_mat = np.array([
            [1, 0, 0],
            [1, 1, 1],
            [0, 0, 1],
        ], dtype=np.int32)
    elif d == 3:
        # 5 points on P^1(F_4): X in {0, 1, 2, 3, inf} -> determines degree <= 4!
        pts = [0, 1, 2, 3, "inf"]
        eval_rows = []
        for pt in pts:
            if pt == "inf":
                U_f4_rows.append([0, 0, 1])
                V_f4_rows.append([0, 0, 1])
                eval_rows.append([0, 0, 0, 0, 1])
            else:
                U_f4_rows.append([F4.pow(pt, k) for k in range(3)])
                V_f4_rows.append([F4.pow(pt, k) for k in range(3)])
                eval_rows.append([F4.pow(pt, k) for k in range(5)])
        eval_mat = np.array(eval_rows, dtype=np.int32)
    elif d == 4:
        # 5 points on P^1(F_4) + 1 irreducible quadratic Q(X) = X^2 + X + 2 (mod Q, F_16/F_4 uses 3 F_4-mults!)
        # Verify Q(X) = X^2 + X + 2 has no root in F_4:
        for x in range(4):
            assert (int(F4.mul[x, x]) ^ x ^ 2) != 0
        # 5 degree-1 evaluations: X in {0, 1, 2, 3, inf}
        # 3 Karatsuba evaluations mod Q(X) = X^2 + X + 2:
        # If a(X) mod Q = r0 + r1 X, b(X) mod Q = s0 + s1 X,
        # then a(X)*b(X) mod Q = (r0*s0 + 2*r1*s1) + (r0*s1 + r1*s0 + r1*s1) X!
        # Let m0 = r0*s0, m1 = r1*s1, m2 = (r0+r1)*(s0+s1):
        # c(X) mod Q = (m0 + 2*m1) + (m2 + m0) X!
        # Compute X^k mod Q(X) = [q0_k, q1_k] for k=0..6
        modQ = [(1, 0), (0, 1)]
        for k in range(2, 7):
            p0, p1 = modQ[-1]
            # X*(p0 + p1 X) = p0 X + p1*(X + 2) = (2*p1) + (p0 + p1) X
            modQ.append((int(F4.mul[2, p1]), p0 ^ p1))
        eval_rows = []
        for pt in [0, 1, 2, 3, "inf"]:
            if pt == "inf":
                U_f4_rows.append([0, 0, 0, 1])
                V_f4_rows.append([0, 0, 0, 1])
                eval_rows.append([0, 0, 0, 0, 0, 0, 1])
            else:
                U_f4_rows.append([F4.pow(pt, k) for k in range(4)])
                V_f4_rows.append([F4.pow(pt, k) for k in range(4)])
                eval_rows.append([F4.pow(pt, k) for k in range(7)])
        # Now the 3 Karatsuba rows for mod Q: r0, r1, r0+r1
        r0_u = [modQ[k][0] for k in range(4)]
        r1_u = [modQ[k][1] for k in range(4)]
        r01_u = [r0_u[k] ^ r1_u[k] for k in range(4)]
        U_f4_rows.extend([r0_u, r1_u, r01_u])
        V_f4_rows.extend([r0_u, r1_u, r01_u])
        # Reconstruction from 8 products (p0..p4, m0, m1, m2) to 7 linear functionals of c(X):
        # First 5 are c(0), c(1), c(2), c(3), c_6; next 2 are c_modQ_0 = m0 + 2*m1, c_modQ_1 = m2 + m0!
        eval_rows.append([modQ[k][0] for k in range(7)])
        eval_rows.append([modQ[k][1] for k in range(7)])
        eval_mat = np.array(eval_rows, dtype=np.int32)  # 7 x 7 invertible over F_4!
    else:
        raise ValueError(f"Unsupported d={d}")

    # Invert eval_mat over F_4 to get reconstruction of c_0..c_{2d-2}
    # Augment [eval_mat | I] and run rref_fq
    aug = np.hstack([eval_mat, np.eye(n_coeff, dtype=np.int32)])
    R_aug, pivs = F4.rref_fq(aug)
    assert len(pivs) == n_coeff, "eval_mat not invertible over F_4"
    inv_eval = R_aug[:, n_coeff:]  # n_coeff x n_coeff over F_4

    if d in (2, 3):
        # Products map directly to eval vector (identity)
        W_prod_to_c = inv_eval  # n_coeff x mu_f4
    else:
        # Map 8 products -> 7 eval values
        P8_to_7 = np.zeros((7, 8), dtype=np.int32)
        for i in range(5):
            P8_to_7[i, i] = 1
        P8_to_7[5, 5] = 1
        P8_to_7[5, 6] = 2  # m0 + 2*m1
        P8_to_7[6, 5] = 1
        P8_to_7[6, 7] = 1  # m0 + m2
        W_prod_to_c = F4.matmul_fq(inv_eval, P8_to_7)  # 7 x 8 over F_4

    # Reduction matrix mod (X^d + sum min_poly_f4[k] X^k): d x (2d-1) over F_4
    Red = np.zeros((d, n_coeff), dtype=np.int32)
    for k in range(d):
        Red[k, k] = 1
    # X^k mod min_poly
    cur = min_poly_f4.copy()
    for k in range(d, n_coeff):
        Red[:, k] = cur
        # shift by X and reduce top coeff
        top = cur[d - 1]
        nxt = [0] + cur[:-1]
        if top:
            for j in range(d):
                nxt[j] ^= int(F4.mul[top, min_poly_f4[j]])
        cur = nxt

    W_f4_recon = F4.matmul_fq(Red, W_prod_to_c)  # d x mu_f4 over F_4
    U_f4 = np.array(U_f4_rows, dtype=np.int32)   # mu_f4 x d
    V_f4 = np.array(V_f4_rows, dtype=np.int32)   # mu_f4 x d
    mu_f4 = U_f4.shape[0]

    # Verify F_4-level multiplication algorithm on all basis pairs!
    for i in range(d):
        for j in range(d):
            a_v = np.zeros(d, dtype=np.int32); a_v[i] = 1
            b_v = np.zeros(d, dtype=np.int32); b_v[j] = 1
            ua = F4.matmul_fq(U_f4, a_v[:, None])[:, 0]
            vb = F4.matmul_fq(V_f4, b_v[:, None])[:, 0]
            prod_v = F4.mul[ua, vb]
            res = F4.matmul_fq(W_f4_recon, prod_v[:, None])[:, 0]
            expected = Red[:, i + j]
            assert np.array_equal(res, expected), f"F_4 mult check failed at ({i},{j})"

    # Now expand each F_4 multiplication into 3 GF(2) multiplications!
    # Basis of F over F_2: B_F = [f4_elems[s] * alpha^k for k=0..d-1 for s in (1, 2)] (here F4 poly basis 1, w)
    # Wait: use F4's self-dual basis e4_0, e4_1 (F4.sd_basis = [2, 3])!
    # In F4's self-dual basis, F4 mult is symmetric rank-3: A4 = [[1,0],[0,1],[1,1]]
    # Tr_{F_4/F_2}(x y z) = sum_{r=0}^2 (A4 x_sd)_r (A4 y_sd)_r (A4 z_sd)_r!
    # For our F_4-level algorithm: (a * b) in F_4-basis = W_f4_recon @ ((U_f4 a) * (V_f4 b)).
    # For any x, y, z in F (represented in F_4-basis {1, alpha, ..., alpha^{d-1}}):
    # Compute F_4-valued trace matrix G_tr[k, l] = Tr_{F / F_4}(alpha^k * alpha^l) in F_4!
    #Wait: even simpler! Expand W_f4_recon directly into F_2 coordinates in the standard poly basis of F!
    # Let basis_F = [f4_elems[e] * alpha^k for k in 0..d-1 for e in F4.sd_basis] (length m = 2d).
    # Express each basis element of F in F_4 self-dual coordinates (2 bits per k).
    # For each of the mu_f4 channels r = 0..mu_f4-1:
    #   u_r = sum_{k=0}^{d-1} U_f4[r, k] * a_k  in F_4
    #   v_r = sum_{k=0}^{d-1} V_f4[r, k] * b_k  in F_4
    #   p_r = u_r * v_r in F_4  (expanded via F_4's 3 binary products!)
    #   product in F = sum_{r=0}^{mu_f4-1} (sum_{k=0}^{d-1} W_f4_recon[k, r] alpha^k) * p_r!
    # Look how clean:
    # Let p_r (in F_4 poly basis {1, w}) = p_r0 + p_r1 * w, where:
    #   u_r = u0 + u1 w, v_r = v0 + v1 w
    #   m0 = u0*v0, m1 = u1*v1, m2 = (u0+u1)*(v0+v1)
    #   p_r0 = m0 + m1,  p_r1 = m2 + m0!
    # Build U_bin (3*mu_f4 x m), V_bin (3*mu_f4 x m), W_bin_recon (m x 3*mu_f4) in the alpha-F4 basis,
    # then conjugate to F's self-dual basis!

    # Map between alpha-F4-poly basis {alpha^k, w*alpha^k} and F's standard poly basis:
    pows_alpha = [1]
    for _ in range(d - 1):
        pows_alpha.append(int(F.mul[pows_alpha[-1], alpha]))
    B_alpha_to_poly = np.zeros((m, m), dtype=np.uint8)
    for k in range(d):
        e0 = pows_alpha[k]
        e1 = int(F.mul[w, pows_alpha[k]])
        for bit in range(m):
            B_alpha_to_poly[bit, 2 * k] = (e0 >> bit) & 1
            B_alpha_to_poly[bit, 2 * k + 1] = (e1 >> bit) & 1
    B_poly_to_alpha = gf2_inv(B_alpha_to_poly)

    # Helper: 2x2 F_2 matrix for multiplication by c in F_4 (index 0..3) in F_4 poly basis {1, w}
    def f4_mul_mat(c_idx: int) -> np.ndarray:
        M2 = np.zeros((2, 2), dtype=np.uint8)
        for j, b_idx in enumerate([1, 2]):  # 1, w
            p = int(F4.mul[c_idx, b_idx])
            M2[0, j] = p & 1
            M2[1, j] = (p >> 1) & 1
        return M2

    mu = 3 * mu_f4
    U_alpha = np.zeros((mu, m), dtype=np.uint8)
    V_alpha = np.zeros((mu, m), dtype=np.uint8)
    W_alpha = np.zeros((m, mu), dtype=np.uint8)

    # Karatsuba on F_4: (u0+u1 w)(v0+v1 w) = (m0+m1) + (m0+m2) w
    # m0 = u0*v0, m1 = u1*v1, m2 = (u0+u1)*(v0+v1)
    K_in = np.array([[1, 0], [0, 1], [1, 1]], dtype=np.uint8)  # 3 x 2
    K_out = np.array([[1, 1, 0], [1, 0, 1]], dtype=np.uint8)   # 2 x 3

    for r in range(mu_f4):
        # 2 x m linear map extracting u_r in F_4 from alpha-basis vector
        Lu = np.zeros((2, m), dtype=np.uint8)
        Lv = np.zeros((2, m), dtype=np.uint8)
        for k in range(d):
            Lu[:, 2 * k:2 * k + 2] = f4_mul_mat(int(U_f4[r, k]))
            Lv[:, 2 * k:2 * k + 2] = f4_mul_mat(int(V_f4[r, k]))
        U_alpha[3 * r:3 * r + 3, :] = (K_in @ Lu) % 2
        V_alpha[3 * r:3 * r + 3, :] = (K_in @ Lv) % 2
        for k in range(d):
            W_alpha[2 * k:2 * k + 2, 3 * r:3 * r + 3] = (f4_mul_mat(int(W_f4_recon[k, r])) @ K_out) % 2

    # Convert from alpha-basis to standard poly basis of F, then to self-dual basis!
    U_poly = (U_alpha @ B_poly_to_alpha) % 2
    V_poly = (V_alpha @ B_poly_to_alpha) % 2
    W_poly_recon = (B_alpha_to_poly @ W_alpha) % 2
    return _poly_mult_to_abc(F, U_poly, V_poly, W_poly_recon)


_TENSOR_CACHE: Dict[int, Tuple[np.ndarray, np.ndarray, np.ndarray]] = {}


def get_mult_tensor(m: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Return exact minimal-rank bilinear multiplication tensor (A, B, C) of
    shape (mu, m) each, in GF(2^m)'s self-dual basis, satisfying:
      Tr(x y z) = sum_{r=0}^{mu-1} (A phi(x))_r (B phi(y))_r (C phi(z))_r (mod 2).
    """
    if m in _TENSOR_CACHE:
        return _TENSOR_CACHE[m]
    F = GF(m)
    if m == 2:
        # Exact symmetric rank 3!
        A = np.array([[1, 0], [0, 1], [1, 1]], dtype=np.uint8)
        T_check = np.einsum("ri,rj,rk->ijk", A, A, A) % 2
        assert np.array_equal(T_check, F.T)
        res = (A, A.copy(), A.copy())
    elif m == 3:
        # Degree-2 Karatsuba mod t^3 + t + 1 (rank 6)
        # Products: a0b0, a1b1, a2b2, (a0+a1)(b0+b1), (a0+a2)(b0+b2), (a1+a2)(b1+b2)
        U = np.array([
            [1, 0, 0], [0, 1, 0], [0, 0, 1],
            [1, 1, 0], [1, 0, 1], [0, 1, 1],
        ], dtype=np.uint8)
        # c0 = p0, c1 = p3+p0+p1, c2 = p4+p0+p2+p1, c3 = p5+p1+p2, c4 = p2
        W5 = np.array([
            [1, 0, 0, 0, 0, 0],
            [1, 1, 0, 1, 0, 0],
            [1, 1, 1, 0, 1, 0],
            [0, 1, 1, 0, 0, 1],
            [0, 0, 1, 0, 0, 0],
        ], dtype=np.uint8)
        # Reduce mod t^3 + t + 1: t^3 = t + 1, t^4 = t^2 + t
        Red = np.array([
            [1, 0, 0, 1, 0],
            [0, 1, 0, 1, 1],
            [0, 0, 1, 0, 1],
        ], dtype=np.uint8)
        res = _poly_mult_to_abc(F, U, U, (Red @ W5) % 2)
    elif m == 5:
        # Exact Montgomery 5-term degree-4 poly mult mod t^5 + t^2 + 1 (rank 13)
        cands = [
            (2,), (1, 2, 3), (0, 1, 2, 3, 4),
            (0,), (4,), (1,), (3,),
            (0, 1), (3, 4), (0, 2), (2, 4), (0, 1, 2, 4), (0, 2, 3, 4)
        ]
        pairs = [(i, j) for i in range(5) for j in range(i, 5)]
        p_idx = {p: idx for idx, p in enumerate(pairs)}
        B_forms = np.zeros((13, 15), dtype=np.uint8)
        for r_i, S in enumerate(cands):
            for i in S:
                for j in S:
                    if i <= j:
                        B_forms[r_i, p_idx[(i, j)]] ^= 1
        T_mat = np.zeros((9, 15), dtype=np.uint8)
        for k in range(9):
            for i in range(5):
                j = k - i
                if 0 <= j < 5 and i <= j:
                    T_mat[k, p_idx[(i, j)]] ^= 1
        aug = np.hstack([B_forms.T.copy(), T_mat.T.copy()])
        R_aug, pivs = gf2_rref(aug)
        # Back-read solution W9 (9 x 13)
        assert not np.any(R_aug[len(pivs):, 13:])
        W9 = np.zeros((9, 13), dtype=np.uint8)
        for r_idx, c_idx in enumerate(pivs):
            W9[:, c_idx] = R_aug[r_idx, 13:]
        assert np.array_equal((W9 @ B_forms) % 2, T_mat)
        # Reduce mod t^5 + t^2 + 1
        Red = np.zeros((5, 9), dtype=np.uint8)
        for k in range(5):
            Red[k, k] = 1
        Red[:, 5] = [1, 0, 1, 0, 0]
        Red[:, 6] = [0, 1, 0, 1, 0]
        Red[:, 7] = [0, 0, 1, 0, 1]
        Red[:, 8] = [1, 0, 1, 1, 0]
        U = np.zeros((13, 5), dtype=np.uint8)
        for r_i, S in enumerate(cands):
            for bit in S:
                U[r_i, bit] = 1
        res = _poly_mult_to_abc(F, U, U, (Red @ W9) % 2)
    elif m in (4, 6, 8):
        res = _build_f4_extension_tensor(m)
    else:
        raise ValueError(f"Unsupported m={m}")

    _TENSOR_CACHE[m] = res
    return res


@dataclass
class AGCurve:
    """Explicit algebraic curve over GF(2^m) with zero-gap canonical residues."""
    name: str
    m: int
    g: int
    M: int                  # Total rational points used (N + K)
    R_max: int              # Exact sum-zero threshold: M + 2g - 2
    lambdas: np.ndarray     # Length M, all nonzero in GF(2^m)*
    eval_fn_cache: Dict[int, np.ndarray]  # r -> basis evaluation matrix (dim x M)
    curve_type: str
    params: dict

    def eval_L(self, r: int) -> np.ndarray:
        """Return evaluation matrix of L(r P_inf) at all M points, shape (dim, M)."""
        raise NotImplementedError


class ReedSolomonCurve(AGCurve):
    """P^1 over GF(2^m), genus g=0, M <= 2^m points."""
    def __init__(self, m: int, M: Optional[int] = None):
        F = GF(m)
        if M is None:
            M = F.q
        assert 4 <= M <= F.q
        xs = np.arange(M, dtype=np.int32)
        # Exact canonical residues: lambda_i = prod_{j != i} (x_i - x_j)^{-1}
        lambdas = np.ones(M, dtype=np.int32)
        for i in range(M):
            prod = 1
            xi = int(xs[i])
            for j in range(M):
                if i != j:
                    prod = int(F.mul[prod, xi ^ int(xs[j])])
            lambdas[i] = int(F.inv[prod])
        self.F = F
        self.xs = xs
        super().__init__(
            name=f"RS_F{F.q}_M{M}",
            m=m, g=0, M=M, R_max=M - 2,
            lambdas=lambdas, eval_fn_cache={},
            curve_type="Reed-Solomon",
            params={"q": F.q, "M": M},
        )

    def eval_L(self, r: int) -> np.ndarray:
        if r in self.eval_fn_cache:
            return self.eval_fn_cache[r]
        F = self.F
        mat = np.zeros((r + 1, self.M), dtype=np.int32)
        cur = np.ones(self.M, dtype=np.int32)
        for a in range(r + 1):
            mat[a] = cur
            cur = F.mul[cur, self.xs]
        self.eval_fn_cache[r] = mat
        return mat


class ArtinSchreierCurve(AGCurve):
    """
    Smooth plane Artin-Schreier / Hermitian curve:
      y^{d_y} + y = x^{d_x}  over GF(2^m),
    with d_y = 2^a, gcd(d_y, d_x) = 1, genus g = (d_y - 1)(d_x - 1) / 2.
    Uses all d_y points above L chosen splitting x-values (M = d_y * L),
    with exact zero-gap differential omega = dx / prod_{a in X} (x - a)
    having ord_inf(omega) = M + 2g - 2.
    """
    def __init__(self, m: int, d_y: int, d_x: int, L: Optional[int] = None, label: Optional[str] = None):
        F = GF(m)
        assert (d_y & (d_y - 1)) == 0 and d_y >= 2
        assert np.gcd(d_y, d_x) == 1
        g = (d_y - 1) * (d_x - 1) // 2

        # Precompute y^{d_y} + y for all y in GF(2^m)
        y_map: Dict[int, List[int]] = {}
        for y in range(F.q):
            val = F.pow(y, d_y) ^ y
            y_map.setdefault(val, []).append(y)

        # Find all x in GF(2^m) where y^{d_y} + y = x^{d_x} splits into d_y distinct roots
        valid_x = []
        for x in range(F.q):
            rhs = F.pow(x, d_x)
            roots = y_map.get(rhs, [])
            if len(roots) == d_y:
                valid_x.append((x, roots))
        assert len(valid_x) > 0, f"No splitting points for y^{d_y}+y=x^{d_x} over F_{F.q}"

        if L is None:
            L = len(valid_x)
        assert 1 <= L <= len(valid_x), f"Requested L={L} > max {len(valid_x)}"
        chosen = valid_x[:L]
        xs_unique = [x for x, _ in chosen]

        # Residues lambda(x) = prod_{a in X \ {x}} (x - a)^{-1}
        x_res: Dict[int, int] = {}
        for i, xi in enumerate(xs_unique):
            prod = 1
            for j, xj in enumerate(xs_unique):
                if i != j:
                    prod = int(F.mul[prod, xi ^ xj])
            x_res[xi] = int(F.inv[prod])

        pts_x = []
        pts_y = []
        lambdas = []
        for xi, roots in chosen:
            lam = x_res[xi]
            for yi in roots:
                pts_x.append(xi)
                pts_y.append(yi)
                lambdas.append(lam)

        M = len(pts_x)
        self.F = F
        self.d_y = d_y
        self.d_x = d_x
        self.pts_x = np.array(pts_x, dtype=np.int32)
        self.pts_y = np.array(pts_y, dtype=np.int32)
        nm = label if label else f"AS_F{F.q}_y{d_y}_x{d_x}_L{L}"
        super().__init__(
            name=nm,
            m=m, g=g, M=M, R_max=M + 2 * g - 2,
            lambdas=np.array(lambdas, dtype=np.int32),
            eval_fn_cache={},
            curve_type="Artin-Schreier/Hermitian",
            params={"q": F.q, "d_y": d_y, "d_x": d_x, "L": L, "L_max": len(valid_x), "M": M, "g": g},
        )

    def eval_L(self, r: int) -> np.ndarray:
        if r in self.eval_fn_cache:
            return self.eval_fn_cache[r]
        F = self.F
        # Monomials x^a y^b with 0 <= b < d_y, a*d_y + b*d_x <= r
        monoms = []
        for b in range(self.d_y):
            max_a = (r - b * self.d_x) // self.d_y
            for a in range(max_a + 1):
                if a * self.d_y + b * self.d_x <= r:
                    monoms.append((a * self.d_y + b * self.d_x, a, b))
        monoms.sort()
        # Precompute x^a and y^b
        max_a_all = max((a for _, a, _ in monoms), default=0)
        xpows = [np.ones(self.M, dtype=np.int32)]
        for _ in range(max_a_all):
            xpows.append(F.mul[xpows[-1], self.pts_x])
        ypows = [np.ones(self.M, dtype=np.int32)]
        for _ in range(self.d_y - 1):
            ypows.append(F.mul[ypows[-1], self.pts_y])

        mat = np.zeros((len(monoms), self.M), dtype=np.int32)
        for idx, (_, a, b) in enumerate(monoms):
            mat[idx] = F.mul[xpows[a], ypows[b]]
        self.eval_fn_cache[r] = mat
        return mat


class SuzukiCurve(AGCurve):
    """
    Suzuki curve S_q over GF(q), q = 2*q_0^2 (m = 3 -> q=8, q0=2, M=64, g=14;
    m = 5 -> q=32, q0=4, M=1024, g=124).
    Equation: y^q + y = x^{q_0}(x^q + x).
    All q^2 pairs (x, y) in GF(q)^2 lie on S_q!
    Hansen-Stichtenoth (1990) generators of L(r P_inf):
      x (ord -q), y (ord -(q+q0)), z = x^{2q0+1} + y^{2q0} (ord -(q+2q0)),
      w = x y^{2q0} + z^{2q0} (ord -(q+2q0+1)).
    """
    def __init__(self, m: int):
        assert m in (3, 5), "Suzuki curve implemented for m=3 (F_8) and m=5 (F_32)"
        F = GF(m)
        q = F.q
        q0 = 1 << ((m - 1) // 2)
        assert 2 * q0 * q0 == q
        g = q0 * (q - 1)
        M = q * q

        pts_x = np.repeat(np.arange(q, dtype=np.int32), q)
        pts_y = np.tile(np.arange(q, dtype=np.int32), q)
        # z = x^{2q0+1} + y^{2q0}, w = x y^{2q0} + z^{2q0}
        pts_z = F.pow_vec(pts_x, 2 * q0 + 1) ^ F.pow_vec(pts_y, 2 * q0)
        pts_w = F.mul[pts_x, F.pow_vec(pts_y, 2 * q0)] ^ F.pow_vec(pts_z, 2 * q0)

        self.F = F
        self.q0 = q0
        self.pts_x = pts_x
        self.pts_y = pts_y
        self.pts_z = pts_z
        self.pts_w = pts_w
        # On Suzuki curve over GF(q), unweighted sum over all q^2 affine points is 0 for all f in L((q^2+2g-2) P_inf)!
        super().__init__(
            name=f"Suzuki_F{q}",
            m=m, g=g, M=M, R_max=M + 2 * g - 2,
            lambdas=np.ones(M, dtype=np.int32),
            eval_fn_cache={},
            curve_type="Suzuki",
            params={"q": q, "q0": q0, "M": M, "g": g},
        )

    def eval_L(self, r: int) -> np.ndarray:
        if r in self.eval_fn_cache:
            return self.eval_fn_cache[r]
        F = self.F
        q = F.q
        q0 = self.q0
        # Pole orders: o_x = q, o_y = q+q0, o_z = q+2q0, o_w = q+2q0+1
        # Collect unique pole orders <= r via (a, b, c, d) with minimal exponents
        # Wait: every pole order in Weierstrass semigroup <q, q+q0, q+2q0, q+2q0+1>
        # has a unique basis element of that exact pole order!
        # Since all pole orders are distinct, ANY set of monomials x^a y^b z^c w^d
        # realizing distinct pole orders <= r is linearly independent!
        ox, oy, oz, ow = q, q + q0, q + 2 * q0, q + 2 * q0 + 1
        # BFS / DP over semigroup <= r to get exact minimal (a,b,c,d) for every achievable pole order <= r
        rep: Dict[int, Tuple[int, int, int, int]] = {0: (0, 0, 0, 0)}
        # Iterate d, c, b, a bounded carefully:
        # Actually b < 2q0? Let's bound d < q, c < q, b < q using simple DP!
        for step_ord, idx in [(ox, 0), (oy, 1), (oz, 2), (ow, 3)]:
            cur_ords = sorted(rep.keys())
            for o in cur_ords:
                base = rep[o]
                k = 1
                while o + k * step_ord <= r:
                    no = o + k * step_ord
                    if no not in rep:
                        t = list(base)
                        t[idx] += k
                        rep[no] = tuple(t)
                    k += 1
        ords = sorted(rep.keys())
        # Verify dimension equals r + 1 - g when r >= 2g - 1!
        if r >= 2 * self.g - 1:
            assert len(ords) == r + 1 - self.g, (
                f"Suzuki L({r} P_inf) dim {len(ords)} != {r + 1 - self.g}"
            )
        max_a = max(rep[o][0] for o in ords)
        max_b = max(rep[o][1] for o in ords)
        max_c = max(rep[o][2] for o in ords)
        max_d = max(rep[o][3] for o in ords)
        def make_pows(arr, mx):
            ps = [np.ones(self.M, dtype=np.int32)]
            for _ in range(mx):
                ps.append(F.mul[ps[-1], arr])
            return ps
        xp = make_pows(self.pts_x, max_a)
        yp = make_pows(self.pts_y, max_b)
        zp = make_pows(self.pts_z, max_c)
        wp = make_pows(self.pts_w, max_d)
        mat = np.zeros((len(ords), self.M), dtype=np.int32)
        for i, o in enumerate(ords):
            a, b, c, d = rep[o]
            v = F.mul[xp[a], yp[b]]
            if c:
                v = F.mul[v, zp[c]]
            if d:
                v = F.mul[v, wp[d]]
            mat[i] = v
        self.eval_fn_cache[r] = mat
        return mat


def verify_curve_residue_theorem(curve: AGCurve) -> None:
    """Exhaustively verify sum_P lambda_P f(P) = 0 for EVERY basis function f in L(R_max P_inf)."""
    F = GF(curve.m)
    E = curve.eval_L(curve.R_max)
    # Weighted sum of each row over GF(2^m)
    weighted = F.mul[E, curve.lambdas[None, :]]
    sums = np.bitwise_xor.reduce(weighted, axis=1)
    assert not np.any(sums), f"Residue theorem FAILED on {curve.name}! nonzero rows: {np.flatnonzero(sums)[:5]}"
    assert not np.any(curve.lambdas == 0), "Zero residue weight!"


@dataclass
class BinaryCSSBlock:
    H_X: np.ndarray   # (r_X, n) uint8
    H_Z: np.ndarray   # (r_Z, n) uint8
    L_X: np.ndarray   # (k, n) uint8
    L_Z: np.ndarray   # (k, n) uint8
    n: int
    k: int
    d_Z_RR: int
    d_X_RR: int


@dataclass
class ThreeBlockCCZCode:
    name: str
    curve_name: str
    curve_type: str
    m: int
    q: int
    mu: int
    p_subrank: int
    g: int
    M: int
    N: int
    K: int
    r: int
    R_max: int
    n_ccz: int              # mu * N (physical CCZs = qubits per block)
    k_ccz: int              # p * K (disjoint parallel logical CCZs)
    n_qubits_3blk: int      # 3 * mu * N
    n_qubits_compact: int   # 3 * m * N (self-dual-basis layout with local CNOT+mu CCZs)
    d_Z_RR: int             # Proven analytic Riemann-Roch lower bound on binary d_Z
    d_X_RR: int             # Proven analytic Riemann-Roch lower bound on binary d_X
    gamma_ccz: float        # log(n_ccz / k_ccz) / log(d_Z_RR)
    overhead_ccz: float     # n_ccz / k_ccz
    gamma_mult_packed: float  # Bonus: native MULT_{F_{2^m}} gamma = log(N / K) / log(d_Z_RR)
    blocks: Tuple[BinaryCSSBlock, BinaryCSSBlock, BinaryCSSBlock]


def build_3block_ccz_code(
    curve: AGCurve,
    K: int,
    r: Optional[int] = None,
    code_name: Optional[str] = None,
    verify_residue: bool = False,
) -> ThreeBlockCCZCode:
    """
    Construct a 100% explicit 3-block binary CSS code with depth-1 transversal
    CCZ^{otimes n_ccz} implementing k_ccz = p(m)*K strictly disjoint parallel
    logical CCZ gates, and analytically proven binary distance:
      d_Z >= r - K - 2g + 2.
    """
    if verify_residue:
        verify_curve_residue_theorem(curve)

    F = GF(curve.m)
    m = F.m
    g = curve.g
    M = curve.M
    R_max = curve.R_max
    if r is None:
        r = R_max // 3
    assert 3 * r <= R_max, f"3r={3*r} > R_max={R_max}"

    N = M - K
    d_Z_RR = r - K - 2 * g + 2
    assert d_Z_RR >= 1, f"Non-positive Goppa distance bound d_Z_RR={d_Z_RR}"
    assert r < N, f"r={r} >= N={N}"

    # Multiplication tensor (A, B, C) of rank mu
    A, B, C = get_mult_tensor(m)
    mu = A.shape[0]
    tensors = [A, B, C]
    left_invs = [gf2_left_inverse(X) for X in tensors]  # (X_dag, P_X)

    # Minimum binary distance of Im(X) for X_distance bound
    d_min_im = []
    for X in tensors:
        # Check all 2^m - 1 nonzero codewords in Im(X)
        d_im = mu
        for mask in range(1, 1 << m):
            v = np.array([(mask >> b) & 1 for b in range(m)], dtype=np.uint8)
            w = int(np.sum((X @ v) & 1))
            if w < d_im:
                d_im = w
        d_min_im.append(d_im)
    d_X_RR = min(d_min_im) * (N - r)

    # Subrank disjoint-CCZ bases (U, V, W) of size p
    U_sub, V_sub, W_sub = F.subrank_bases()
    p = len(U_sub)
    sub_bases = [U_sub, V_sub, W_sub]

    # Evaluate L(r P_inf) on all M = K + N points: first K are message points Q, last N are code points P
    E_all = curve.eval_L(r)  # (dim_L, M)
    dim_L = E_all.shape[0]
    assert dim_L == r + 1 - g, f"dim_L={dim_L} != r+1-g={r+1-g}"

    # Row-reduce E_all on the first K columns (message points Q_0..Q_{K-1}) over GF(2^m)!
    # Because r - K > 2g - 2, rank on Q is GUARANTEED to be K!
    R_q, pivs_q = F.rref_fq(E_all)
    assert pivs_q[:K] == list(range(K)), "Evaluation at Q not surjective! (Check r - K > 2g - 2)"

    # Split R_q into:
    # - First K rows: L_base_P (K x N) with ev_Q(L_base) = I_K!
    # - Remaining K_S = dim_L - K rows: S_base_P (K_S x N) with ev_Q(S_base) = 0!
    K_S = dim_L - K
    L_base_P = R_q[:K, K:].copy()       # K x N over GF(2^m)
    S_base_P = R_q[K:, K:].copy()       # K_S x N over GF(2^m)
    assert not np.any(R_q[K:, :K])
    assert np.array_equal(R_q[:K, :K], np.eye(K, dtype=np.int32))

    # Residues: first K are nu_0..nu_{K-1}, last N are lam_0..lam_{N-1}
    nu = curve.lambdas[:K]
    lam = curve.lambdas[K:]
    nu_inv = F.inv[nu]

    # Verify sum_j lam_j f1(P_j) f2(P_j) f3(P_j) = sum_i nu_i f1(Q_i) f2(Q_i) f3(Q_i)
    # Absorb lam into Block 1 code coordinates, and nu^{-1} into Block 1 logicals!
    # Compute dual checks over GF(2^m) ONCE for unscaled C_base = [L_base_P ; S_base_P]:
    # Stack [L_base_P ; S_base_P] (dim_L x N)
    C_unscaled = np.vstack([L_base_P, S_base_P])  # (K + K_S, N)

    # H_C_unscaled: basis of C_unscaled^perp, shape (N - dim_L, N)
    H_C_unscaled = F.nullspace_fq(C_unscaled)
    assert H_C_unscaled.shape == (N - dim_L, N)

    # Dual message-extraction matrix R_unscaled (K x N) over GF(2^m) satisfying:
    #   R_unscaled @ S_base_P^T = 0,  R_unscaled @ L_base_P^T = I_K!
    # Solve C_unscaled @ X = [I_K ; 0] (N x K), i.e. find right inverse of C_unscaled for first K rows!
    R_C, pivs_C = F.rref_fq(C_unscaled)
    assert len(pivs_C) == dim_L
    # Notice C_unscaled is already full row rank dim_L; solve C_unscaled @ X = [I_K ; 0]
    # by augmenting [C_unscaled | [I_K; 0]]? Wait: R_C = E @ C_unscaled!
    # Easier: augment [C_unscaled^T | I_N] -> no, augment [C_unscaled | eye(dim_L)] -> gives E!
    # Actually: let P_cols = pivs_C (length dim_L). C_unscaled[:, P_cols] is dim_L x dim_L invertible!
    # Compute inverse of C_unscaled[:, P_cols] over GF(2^m)!
    sub_sq = C_unscaled[:, pivs_C]
    aug_sq = np.hstack([sub_sq, np.eye(dim_L, dtype=np.int32)])
    R_sq, piv_sq = F.rref_fq(aug_sq)
    assert len(piv_sq) == dim_L
    inv_sub = R_sq[:, dim_L:]  # dim_L x dim_L
    # First K columns of inv_sub placed at rows pivs_C give R_unscaled^T!
    R_unscaled = np.zeros((K, N), dtype=np.int32)
    R_unscaled[:, pivs_C] = inv_sub[:, :K].T
    # Verify exact duality over GF(2^m)!
    assert np.array_equal(F.matmul_fq(R_unscaled, L_base_P.T), np.eye(K, dtype=np.int32))
    assert not np.any(F.matmul_fq(R_unscaled, S_base_P.T))

    # Build the 3 binary CSS blocks!
    blocks_list: List[BinaryCSSBlock] = []
    n_blk = mu * N
    k_blk = p * K
    lam_inv = F.inv[lam]

    for b in range(3):
        X_mat = tensors[b]         # (mu, m)
        X_dag, P_X = left_invs[b]  # (m, mu), (mu - m, mu)
        sub_b = sub_bases[b]       # length p in GF(2^m)

        # Scaling of coordinates and messages for block b:
        # Block 0 (Block 1): c_{1,j} = lam_j * f_1(P_j), msg scaled by nu_i^{-1}
        # Blocks 1, 2: unscaled
        if b == 0:
            S_fq = F.mul[S_base_P, lam[None, :]]
            L_fq_base = F.mul[F.mul[L_base_P, lam[None, :]], nu_inv[:, None]]
            H_C_fq = F.mul[H_C_unscaled, lam_inv[None, :]]
            # Since L_1 = diag(nu^{-1}) L_base diag(lam), dual extraction is diag(nu) R_unscaled diag(lam^{-1})!
            R_fq = F.mul[F.mul[R_unscaled, lam_inv[None, :]], nu[:, None]]
        else:
            S_fq = S_base_P
            L_fq_base = L_base_P
            H_C_fq = H_C_unscaled
            R_fq = R_unscaled

        # Helper to apply block-diagonal (I_N kron M_blk) to rows of shape (rows, N*c_in) -> (rows, N*c_out)
        def apply_kron_right(mat: np.ndarray, M_blk: np.ndarray) -> np.ndarray:
            # mat: (R, N * c_in), M_blk: (c_in, c_out) -> (R, N * c_out)
            R_cnt = mat.shape[0]
            c_in, c_out = M_blk.shape
            return ((mat.reshape(R_cnt, N, c_in) @ M_blk) & 1).reshape(R_cnt, N * c_out).astype(np.uint8)

        # 1. H_X: binary expansion of S_fq mapped via X_mat (rows: phi(s)^T (I_N kron X_mat^T))
        G_S_phi = F.expand_code_to_binary(S_fq)  # (m*K_S, m*N)
        H_X = apply_kron_right(G_S_phi, X_mat.T)  # (m*K_S, mu*N)

        # 2. L_X: p*K logical X rows: phi(u_t * L_fq_base[i])^T (I_N kron X_mat^T)
        L_X_phi = np.zeros((p * K, m * N), dtype=np.uint8)
        for t, u_t in enumerate(sub_b):
            scaled = F.mul[L_fq_base, u_t]  # K x N
            L_X_phi[t::p, :] = F.phi[scaled].reshape(K, m * N)
        L_X = apply_kron_right(L_X_phi, X_mat.T)  # (p*K, mu*N)

        # 3. Trace-dual basis and orthogonal complement of sub_b in GF(2^m)
        # Rows of B_sub: phi(u_t) for t=0..p-1 (shape p x m)
        B_sub = F.phi[np.array(sub_b, dtype=np.int32)]  # (p, m)
        # Complement W_perp: nullspace of B_sub (shape (m-p) x m)
        W_perp_bits = gf2_nullspace(B_sub)  # (m-p, m)
        # Dual vectors W_dual (shape p x m): B_sub @ W_dual^T = I_p
        # Complete B_sub to an m x m basis by stacking any rows independent of B_sub, then invert!
        # Simpler: solve B_sub @ x = e_t via gf2_left_inverse(B_sub.T)!
        W_dual_bits, _ = gf2_left_inverse(B_sub.T)  # (p, m), satisfies W_dual_bits @ B_sub.T = I_p!
        assert np.array_equal((B_sub @ W_dual_bits.T) % 2, np.eye(p, dtype=np.uint8))

        # Convert bit vectors in self-dual basis back to GF(2^m) elements:
        # Since sd_coords(x) = bits, x = sum_j bits[j] * sd_basis[j]!
        def bits_to_fq(bits_mat: np.ndarray) -> List[int]:
            out = []
            for row in bits_mat:
                val = 0
                for j in range(m):
                    if row[j]:
                        val ^= F.sd_basis[j]
                out.append(val)
            return out

        W_perp_fq = bits_to_fq(W_perp_bits)
        W_dual_fq = bits_to_fq(W_dual_bits)

        # 4. H_Z: preallocate in-place (avoid 2x vstack memory spike at n=19,776!)
        #   (a) Local checks: I_N kron P_X  (N*(mu - m) rows)
        #   (b) Global C^perp checks: expand(H_C_fq) @ (I_N kron X_dag)  (m*(N - dim_L) rows)
        #   (c) Gauge-fixing checks: phi(w * R_fq[i]) @ (I_N kron X_dag)  ((m - p)*K rows)
        n_loc = N * (mu - m)
        n_glob = m * (N - dim_L)
        n_gauge = (m - p) * K
        H_Z = np.zeros((n_loc + n_glob + n_gauge, n_blk), dtype=np.uint8)
        d_loc = mu - m
        for j in range(N):
            H_Z[j * d_loc:(j + 1) * d_loc, j * mu:(j + 1) * mu] = P_X

        H_C_phi = F.expand_code_to_binary(H_C_fq)  # (m*(N - dim_L), m*N)
        H_Z[n_loc:n_loc + n_glob, :] = apply_kron_right(H_C_phi, X_dag)
        del H_C_phi

        H_Z_gauge_phi = np.zeros((n_gauge, m * N), dtype=np.uint8)
        for t, w_t in enumerate(W_perp_fq):
            scaled = F.mul[R_fq, w_t]
            H_Z_gauge_phi[t::(m - p), :] = F.phi[scaled].reshape(K, m * N)
        H_Z[n_loc + n_glob:, :] = apply_kron_right(H_Z_gauge_phi, X_dag)
        del H_Z_gauge_phi

        # 5. L_Z: p*K logical Z rows: phi(w_dual_t * R_fq[i]) @ (I_N kron X_dag)
        L_Z_phi = np.zeros((p * K, m * N), dtype=np.uint8)
        for t, w_t in enumerate(W_dual_fq):
            scaled = F.mul[R_fq, w_t]
            L_Z_phi[t::p, :] = F.phi[scaled].reshape(K, m * N)
        L_Z = apply_kron_right(L_Z_phi, X_dag)

        blocks_list.append(BinaryCSSBlock(
            H_X=H_X, H_Z=H_Z, L_X=L_X, L_Z=L_Z,
            n=n_blk, k=k_blk, d_Z_RR=d_Z_RR, d_X_RR=d_X_RR,
        ))

    overhead_ccz = n_blk / k_blk
    gamma_ccz = float(np.log(overhead_ccz) / np.log(d_Z_RR)) if d_Z_RR > 1 else float("inf")
    gamma_mult = float(np.log(N / K) / np.log(d_Z_RR)) if d_Z_RR > 1 else float("inf")

    nm = code_name if code_name else f"{curve.name}_K{K}_d{d_Z_RR}"
    return ThreeBlockCCZCode(
        name=nm,
        curve_name=curve.name,
        curve_type=curve.curve_type,
        m=m, q=F.q, mu=mu, p_subrank=p,
        g=g, M=M, N=N, K=K, r=r, R_max=R_max,
        n_ccz=n_blk, k_ccz=k_blk,
        n_qubits_3blk=3 * n_blk,
        n_qubits_compact=3 * m * N,
        d_Z_RR=d_Z_RR, d_X_RR=d_X_RR,
        gamma_ccz=gamma_ccz,
        overhead_ccz=overhead_ccz,
        gamma_mult_packed=gamma_mult,
        blocks=(blocks_list[0], blocks_list[1], blocks_list[2]),
    )


def build_f4_1block_triorthogonal_demo() -> dict:
    """
    Method 2 verification: Over F_4 (m=2), the multiplication tensor A = [[1,0],[0,1],[1,1]]
    is TOTALLY SYMMETRIC (A = B = C) because Tr_{F_4/F_2}(x^3) = 0 identically (linear!).
    Expanding any F_4-code C with C*C*C orthogonal to 1 gives a binary triorthogonal-even
    matrix where EVERY weight, pair overlap, and triple overlap is EVEN!
    Puncturing binary coordinates yields a 1-block triorthogonal T-code.
    (Also proves algebraically why m >= 3 cannot have A = B = C: Tr(x^3) is quadratic!)
    """
    F4 = GF(2)
    A, B, C = get_mult_tensor(2)
    assert np.array_equal(A, B) and np.array_equal(A, C)
    # Hermitian H_2 over F_4: y^2 + y = x^3, N_aff = 8, g = 1, R_max = 8
    H2 = ArtinSchreierCurve(m=2, d_y=2, d_x=3, label="Herm_F4_H2")
    verify_curve_residue_theorem(H2)
    # L(2 P_inf) has basis {1, x} (pole orders 0, 2; dim 2), 3*2 = 6 <= 8!
    E = H2.eval_L(2)  # 2 x 8 over F_4
    G_phi = F4.expand_code_to_binary(E)  # 4 x 16
    G_bin = ((G_phi.reshape(4, 8, 2) @ A.T) & 1).reshape(4, 24).astype(np.uint8)
    # Check EVERY weight, pair, and triple is EVEN!
    for i in range(4):
        assert int(np.sum(G_bin[i])) % 2 == 0
        for j in range(i + 1, 4):
            assert int(np.sum(G_bin[i] & G_bin[j])) % 2 == 0
            for k in range(j + 1, 4):
                assert int(np.sum(G_bin[i] & G_bin[j] & G_bin[k])) % 2 == 0
    return {
        "curve": "Hermitian H_2 over F_4 (y^2 + y = x^3, N=8, g=1)",
        "binary_matrix_shape": list(G_bin.shape),
        "all_weights_pairs_triples_even": True,
        "m_ge_3_symmetric_no_go": "Tr_{F_{2^m}/F_2}(x^3) has algebraic degree 2 (nonlinear) for all m >= 3, whereas sum_r (A x)_r^3 = sum_r (A x)_r is linear mod 2.",
    }


if __name__ == "__main__":
    print("=== Verifying all GF(2^m) multiplication tensors & subranks ===")
    for m in [2, 3, 4, 5, 6, 8]:
        F = GF(m)
        A, B, C = get_mult_tensor(m)
        U, V, W = F.subrank_bases()
        print(f"GF(2^{m:d}) = F_{F.q:3d}: mu={A.shape[0]:2d}, p={len(U)}, mu/p={A.shape[0]/len(U):.3f}, sd_basis={F.sd_basis}")

    print("\n=== Verifying curves & Residue Theorem ===")
    curves = [
        ReedSolomonCurve(4, M=16),
        ArtinSchreierCurve(2, 2, 3, label="Herm_F4_H2"),
        ArtinSchreierCurve(4, 4, 5, label="Herm_F16_H4"),
        ArtinSchreierCurve(6, 2, 9, label="AS_F64_z2"),
        ArtinSchreierCurve(6, 8, 3, label="AS_F64_y8x3"),
        ArtinSchreierCurve(6, 8, 9, label="Herm_F64_H8"),
        SuzukiCurve(3),
        SuzukiCurve(5),
        ReedSolomonCurve(8, M=256),
        ArtinSchreierCurve(8, 2, 17, label="AS_F256_z2"),
        ArtinSchreierCurve(8, 4, 17, L=196, label="AS_F256_z4_L196"),
        ArtinSchreierCurve(8, 4, 17, L=256, label="AS_F256_z4_full"),
    ]
    for cv in curves:
        verify_curve_residue_theorem(cv)
        r = cv.R_max // 3
        K_plus_d = r - 2 * cv.g + 2
        print(f"  {cv.name:20s}: F_{1<<cv.m:3d}, M={cv.M:4d}, g={cv.g:3d}, R_max={cv.R_max:4d}, r={r:3d}, K+d={K_plus_d:3d}  [RESIDUE PASS]")

    print("\n=== Method 2 (F_4 symmetric triorthogonal check) ===")
    print(build_f4_1block_triorthogonal_demo())
