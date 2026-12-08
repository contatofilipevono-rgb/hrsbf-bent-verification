"""Finite field GF(4) / GF(8) arithmetic + exact twisted-orthogonality checks.

Conventions (match Gong-Pattison-Rall-Wills arXiv:2608.09727, Eq. 46-47):
  GF(8): alpha^3 = alpha + 1, element int b2b1b0 = b0 + b1*alpha + b2*alpha^2
  GF(4): omega^2 = omega + 1, element int b1b0 = b0 + b1*omega
Addition = XOR.
"""
import numpy as np

class GF:
    def __init__(self, q):
        assert q in (2, 4, 8)
        self.q = q
        self.r = {2: 1, 4: 2, 8: 3}[q]
        poly = {2: 0b11, 4: 0b111, 8: 0b1011}[q]
        exp = [0] * (2 * (q - 1))
        log = [0] * q
        x = 1
        for i in range(q - 1):
            exp[i] = x
            log[x] = i
            x <<= 1
            if x & q:
                x ^= poly
        for i in range(q - 1, 2 * (q - 1)):
            exp[i] = exp[i - (q - 1)]
        self.exp = exp
        self.log = log
        M = np.zeros((q, q), dtype=np.uint8)
        for a in range(1, q):
            for b in range(1, q):
                M[a, b] = exp[log[a] + log[b]]
        self.mul = M
        P = np.zeros((q, 2 * q), dtype=np.uint8)  # P[a,e] = a^e, 0^0 = 1
        for a in range(q):
            for e in range(2 * q):
                if e == 0:
                    P[a, e] = 1
                elif a == 0:
                    P[a, e] = 0
                else:
                    P[a, e] = exp[(log[a] * e) % (q - 1)]
        self.powt = P
        self.inv = [0] + [exp[(q - 1 - log[a]) % (q - 1)] for a in range(1, q)]

    def pw(self, a, e):
        a = np.asarray(a, dtype=np.uint8)
        if e == 0:
            return np.ones_like(a)
        e = ((e - 1) % (self.q - 1)) + 1
        return self.powt[a, e]

    def vmul(self, a, b):
        return self.mul[np.asarray(a, dtype=np.uint8), np.asarray(b, dtype=np.uint8)]

    def xsum(self, a, axis=-1):
        return np.bitwise_xor.reduce(np.asarray(a, dtype=np.uint8), axis=axis)

    def tr(self, a):
        t = 0
        x = a
        for _ in range(self.r):
            t ^= x
            x = self.mul[x, x]
        return int(t)

    # ---------- linear algebra ----------
    def rref(self, A):
        A = np.array(A, dtype=np.uint8, copy=True)
        rows, cols = A.shape
        piv = []
        r = 0
        for c in range(cols):
            if r >= rows:
                break
            nz = np.nonzero(A[r:, c])[0]
            if len(nz) == 0:
                continue
            p = r + nz[0]
            if p != r:
                A[[r, p]] = A[[p, r]]
            A[r] = self.mul[self.inv[A[r, c]], A[r]]
            for i in range(rows):
                if i != r and A[i, c]:
                    A[i] ^= self.mul[A[i, c], A[r]]
            piv.append(c)
            r += 1
        return A[:r], piv

    def rank(self, A):
        if len(A) == 0:
            return 0
        return len(self.rref(A)[1])

    def nullspace(self, A, n=None):
        """basis of {x : A x = 0} (rows)."""
        A = np.asarray(A, dtype=np.uint8)
        if A.size == 0:
            return np.eye(n, dtype=np.uint8)
        n = A.shape[1]
        R, piv = self.rref(A)
        free = [c for c in range(n) if c not in piv]
        B = np.zeros((len(free), n), dtype=np.uint8)
        for t, f in enumerate(free):
            B[t, f] = 1
            for i, p in enumerate(piv):
                B[t, p] = R[i, f]  # char 2: -x = x
        return B


F8 = GF(8)
F4 = GF(4)


def twisted_triples(F, G, Gamma=None):
    """Return tensor T[a,b,c] = sum_i Gamma_i g_a^{e1} g_b^{e2} g_c^{e3}.
    F_8: (e1,e2,e3) = (4,2,1)  (U_7, CCZ).  F_4: 2-tensor T[a,b] = sum Gamma g_a^2 g_b (U_3, CS)."""
    G = np.asarray(G, dtype=np.uint8)
    m, n = G.shape
    if Gamma is None:
        Gamma = np.ones(n, dtype=np.uint8)
    Gamma = np.asarray(Gamma, dtype=np.uint8)
    if F.q == 8:
        G4 = F.pw(G, 4)
        G2 = F.pw(G, 2)
        AB = F.mul[F.mul[G4[:, None, :], G2[None, :, :]], Gamma[None, None, :]]  # m,m,n
        T = np.zeros((m, m, m), dtype=np.uint8)
        for c in range(m):
            T[:, :, c] = F.xsum(F.mul[AB, G[c][None, None, :]], axis=-1)
        return T
    elif F.q == 4:
        G2 = F.pw(G, 2)
        A = F.mul[G2, Gamma[None, :]]
        T = np.zeros((m, m), dtype=np.uint8)
        for b in range(m):
            T[:, b] = F.xsum(F.mul[A, G[b][None, :]], axis=-1)
        return T
    raise ValueError


def check_valid(F, G1, G0, Gamma=None, verbose=False):
    """Exact validity of (G1 logical, G0 stabilizer) for U_{q-1}^{Gamma}.
    Returns (ok, taus, msg)."""
    G1 = np.asarray(G1, dtype=np.uint8).reshape(-1, np.asarray(G0).shape[1] if len(G0) else np.asarray(G1).shape[1])
    G0 = np.asarray(G0, dtype=np.uint8).reshape(-1, G1.shape[1])
    G = np.vstack([G1, G0])
    k = G1.shape[0]
    m, n = G.shape
    if F.rank(G) != m:
        return False, None, "not full rank"
    T = twisted_triples(F, G, Gamma)
    taus = []
    if F.q == 8:
        for a in range(m):
            for b in range(m):
                for c in range(m):
                    v = T[a, b, c]
                    if a == b == c and a < k:
                        if v == 0:
                            return False, None, f"logical {a} has tau=0"
                        if a == b == c:
                            taus.append(int(v))
                    elif v != 0:
                        return False, None, f"violation at {(a,b,c)}"
    else:
        for a in range(m):
            for b in range(m):
                v = T[a, b]
                if a == b and a < k:
                    if v == 0:
                        return False, None, f"logical {a} has tau=0"
                    taus.append(int(v))
                elif v != 0:
                    return False, None, f"violation at {(a,b)}"
    return True, taus, "ok"
