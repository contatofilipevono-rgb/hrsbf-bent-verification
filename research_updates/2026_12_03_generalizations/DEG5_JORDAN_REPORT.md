# Generalization of the Jordan-Flag Affine Family to Degree-5 and Arbitrary Odd-Degree Rotation-Symmetric Bent Functions in $n = 2^k$

**Date:** 2026-12-03 · **Status:** `[PROVED ALGEBRAICALLY FOR ALL ODD DEGREES 2r+1 AND ALL n = 2^k; ZERO-TRUST VERIFIED FOR n = 16, 32, 64, 128]`  
**Verification Script:** [`verify_deg5_jordan_family.py`](verify_deg5_jordan_family.py) (pure Python 3, zero external dependencies)

---

## Executive Summary

We generalize the cubic Jordan-flag affine family $\mathcal{A}_{\mathrm{Jordan}}(2^k)$ of [`THEOREM_INFINITE_PROOF.md`](../2026_12_02_cubic_jordan_flag/THEOREM_INFINITE_PROOF.md) to **degree-5** (and **arbitrary odd-degree $D = 2r + 1$**) rotation-symmetric (RS) bent Boolean functions with **variable nonlinear Maiorana–McFarland permutations** $\lambda(t) = \mathbf{1} \oplus t \oplus \eta(t)$ in every power-of-two dimension $n = 2^k$ ($m = n/2 = 2^{k-1}$).

Key results proved and computationally verified:

1. **Exact Discrete Leibniz Threshold & Lucas Bitwise-OR Tightening (§2):** For $d$-fold Hadamard products $E_A(t) = \bigodot_{a \in A} N^a(t)$ ($|A| = d$, $0 \le a_1 < \dots < a_d < m$), the linear-sum condition
   $$\sum_{a \in A} a \;\ge\; (d - 1)m - (d - 2) \;=\; (d - 1)(m - 1) + 1$$
   is **sufficient** for strict Jordan-flag unitriangularity ($\lambda(t \oplus h) \oplus \lambda(t) \oplus h \in V_{r-1}$ for all $h \in V_r$) for every $d \ge 1$ and $m = 2^{k-1}$, and is **sharp** as a linear-sum threshold for every $m = 2^{k-1} \ge 8$ (for $d = 4$, $A = (3, m - 3, m - 2, m - 1)$ has sum $3m - 3$ and violates unitriangularity at $r = 4$, $h = b_3$, $t = b_{m - 1}$). However, unlike $d = 2$ (where $a + b \ge m$ is both necessary and sufficient), for $d \ge 3$ the exact Hadamard layer theorem
   $$V_{p_1} \odot \cdots \odot V_{p_d} \;=\; V_{1 + \max_{0 \le j_\ell < p_\ell}(j_1 \mathbin{|} \dots \mathbin{|} j_d)}$$
   allows additional strictly unitriangular $E_A$ below $3m - 2$ inside power-of-two subalgebras $V_{2^s}$ (e.g., $91$ vs. $53$ operators at $m = 16$, such as $A = (8, 9, 10, 11)$ in $V_8$).

2. **Exact Homogeneous Decoupling Theorem (§3–§4):** Within the full Leibniz–Jordan space $\mathcal{L}_{\le d} = \bigoplus_{j=1}^d \mathcal{L}_j$ ($\mathcal{L}_j = \mathrm{span}\{E_A : |A| = j, \sum A \ge (j-1)m - (j-2)\}$), Lucas's theorem yields an explicit lower-degree correction $\widehat{E}_A \in \mathcal{L}_{\le j}$ (with $\widehat{E}_A \equiv E_A \pmod{\mathcal{L}_{\le j-1}}$) such that **$t_0 \cdot \widehat{E}_A(t)_0$ is identically purely $t$-homogeneous of degree $j + 1$** (all degree-$1, \dots, j$ terms cancel identically as polynomials). Consequently:
   - The full RS coboundary constraint map on $\mathcal{L}_{\le d}$ is **strictly block-diagonal** across degrees $1\dots 2, 3, \dots, d + 1$.
   - Even for the **pure-$\mathcal{L}_4$** subspace (without lower-degree corrections), every degree-$1\dots 4$ obstruction lies in the $O(m^3)$-dimensional image $\mathrm{im}(\mathcal{L}_{\le 3})$, immediately tightening the $n = 128$ pure-$\mathcal{L}_4$ lower bound from $\ge 9{,}796$ (counting all $10{,}620$ degree-$\le 4$ orbits) to $\ge 18{,}489$, and enabling exact rank computation at $n = 128$: **exact pure-$\mathcal{L}_4$ admissible dimension $= 18{,}916$**.

3. **Exact Odd-Degree Coboundary Rank & Partition-Function Closed Forms (§5):** For **every odd degree $D = d + 1 = 2r + 1 \ge 3$** and every $m = 2^{k-1}$, a filtration-preserving $S_D$-equivariant ring automorphism $\Psi(u_i) = u_i + (e_2 + \cdots + e_D)$ on $A_D = \mathbb{F}_2[u_1, \dots, u_D]/(u_i^m)$ (valid precisely when $D$ is odd in $\mathbb{F}_2$) proves that $\Lambda^D(R)$ is graded-free over $\mathbb{F}_2[e_1]/(e_1^m)$ with palindromic Hilbert series
   $$H_{m, D}(q) \;=\; q^{\binom{D}{2}} \frac{\binom{m}{D}_q}{[m]_q},$$
   and that the exact degree-$D$ coboundary rank on $\mathcal{L}_d$ equals the palindromic tail—which collapses identically to a **partition function**:
   $$\mathrm{rk}_D(m) \;=\; \sum_{s \ge (d-1)m - (d-2)} [q^s]\, H_{m, D}(q) \;=\; p_{\le D}\!\left(m - 2 - \binom{D}{2}\right),$$
   $$N_d(m) - \mathrm{rk}_D(m) \;=\; [q^{m - 2 - \binom{d}{2}}]\, \frac{1}{(1 - q)^2 (1 - q^2)\cdots(1 - q^{d - 1})(1 - q^{d + 1})} \;=\; \frac{m^d}{(d - 1)!\,(d + 1)!} + O(m^{d - 1}).$$
   For $D = 5$ ($d = 4$), this reproduces every computational number to the exact integer:
   - $N_4(m) = 1,\; 53,\; 1{,}292,\; 24{,}735$ ($m = 8, 16, 32, 64$);
   - $\mathrm{rk}_5(m) = p_{\le 5}(m - 12) = 0,\; 5,\; 192,\; 4{,}319$;
   - Free quartic perturbation directions scale as $\frac{m^4}{3!\,5!} = \frac{m^4}{720} + O(m^3)$ (both for pure $\mathcal{L}_4$ and for corrected $\widehat{\mathcal{L}}_4$, since lower-degree obstructions have rank $O(m^3)$).

4. **Asymptotic Comparison with Fixed-Slope Constructions (§7):** Fixed-slope RS bent functions $q_{\mathrm{anti}}(x) \oplus c(t)$ of degree $\le D = 2r + 1$ have affine dimension $\dim \mathcal{RS}_{\le D}(\mathbb{F}_2^m) = \frac{m^{2r}}{(2r+1)!} + O(m^{2r-1})$ ($\frac{m^4}{120}$ for $D = 5$). Allowing the Maiorana–McFarland permutation $\lambda$ to vary across $\mathcal{L}_{\le 2r}^{\mathrm{RS}}(2^k)$ multiplies the leading affine dimension by the exact factor
   $$1 + \frac{1}{(2r - 1)!}$$
   ($2\times$ at degree $3$, $\frac{7}{6}\times$ at degree $5$, $\frac{121}{120}\times$ at degree $7$), yielding $2^{\frac{m^{2r}}{(2r-1)!(2r+1)!} + O(m^{2r-1})}$ times more bent functions inside a single affine space (e.g., $2^{26{,}319}$ times more degree-$\le 5$ RS bent functions at $n = 128$).

5. **Zero-Trust Explicit Witnesses (§6):**
   - **$n = 32$ ($m = 16$) user witness** $\eta(t) = E_{(8,11,12,15)}(t) \oplus E_{(11,13,14,15)}(t)$: verified exact ANF ($\deg \lambda = 4$, $954$ terms in $\lambda_0$), explicit degree-$5$ RS coboundary phase $c(t)$ ($2{,}502$ terms), exact algebraic degree $5$, exhaustive $65{,}536 / 65{,}536$ bijectivity of $\lambda$, diagonal $\lambda(0) = \mathbf{1}$, antidiagonal $\lambda(\mathbf{1}) = 0$, and $2{,}000$-point direct rotation-symmetry check in $\mathbb{F}_2^{32}$.
   - **$n = 16$ ($m = 8$) minimal witness** $\eta(t) = \widehat{E}_{(4,5,6,7)}(t) = E_{(4,5,6,7)}(t) \oplus E_{(5,6,7)}(t)$: $26$-term $\lambda_0$, $16$-term purely degree-$5$ phase $c(t)$, exhaustive $256/256$ bijectivity, and **exhaustive $65{,}536$-point RS & Walsh–Hadamard transform** verifying $|W_f(u)| = 256$ for every $u \in \mathbb{F}_2^{16}$.

---

## 1. Conventions and Diagonal–Antidiagonal Setup

Following [`THEOREM_INFINITE_PROOF.md`](../2026_12_02_cubic_jordan_flag/THEOREM_INFINITE_PROOF.md), let $n = 2^k$ ($k \ge 2$) and $m = n/2 = 2^{k-1}$. Identify $\mathbb{F}_2^n \cong \mathbb{F}_2^m \times \mathbb{F}_2^m$ via $x = (s, s \oplus t)$ ($s, t \in \mathbb{F}_2^m$), with diagonal $D = \{t = 0\}$ and antidiagonal $A = \{t = \mathbf{1}\}$. Identify $\mathbb{F}_2^m$ with the local uniserial ring
$$R \;:=\; \mathbb{F}_2[x]/(x^m - 1) \;=\; \mathbb{F}_2[u]/(u^m), \qquad u := x + 1,$$
where the cyclic shift $\mathrm{rot}_m(v_0, \dots, v_{m-1}) = (v_{m-1}, v_0, \dots, v_{m-2})$ acts as multiplication by $x$ and the nilpotent operator $N := \mathrm{rot}_m + I$ acts as multiplication by $u$. The unique complete $\mathrm{rot}_m$-invariant Jordan flag is
$$0 = V_0 \subset V_1 \subset V_2 \subset \cdots \subset V_m = \mathbb{F}_2^m, \qquad V_r := \ker(N^r) = \mathrm{im}(N^{m - r}) = u^{m - r} R.$$

Consider a diagonal Maiorana–McFarland function of algebraic degree at most $D$:
$$f(s, s \oplus t) \;=\; \lambda(t) \cdot s \oplus c(t),$$
where $\lambda : \mathbb{F}_2^m \to \mathbb{F}_2^m$ has algebraic degree $\le d := D - 1$ with $\lambda(0) = \mathbf{1}$, and $c : \mathbb{F}_2^m \to \mathbb{F}_2$ has algebraic degree $\le D$. Since $(s, t) \leftrightarrow (s, s \oplus t)$ is invertible linear over $\mathbb{F}_2$, the algebraic degree of $f(x)$ equals the algebraic degree of $\lambda(t) \cdot s \oplus c(t)$ in $(s, t)$; because $\lambda(t) \cdot s$ is linear in $s$ and $c(t)$ is independent of $s$, no top-degree cancellation between them can occur:
$$\deg f \;=\; \max\big(\deg_t \lambda + 1,\; \deg_t c\big).$$

Writing $\lambda(t) = \mathbf{1} \oplus t \oplus \eta(t)$ with $\eta(0) = 0$, strict Jordan-flag unitriangularity
$$\lambda(t \oplus h) \oplus \lambda(t) \oplus h \in V_{r-1} \iff D_h \eta(t) := \eta(t \oplus h) \oplus \eta(t) \in V_{r-1} \qquad (\forall\, t \in \mathbb{F}_2^m,\;\forall\, h \in V_r,\; r = 1, \dots, m)$$
guarantees injectivity (hence bijectivity) of $\lambda$, and thus **bentness** of $f$, for all $k \ge 2$ and all degrees $D$: if $h \ne 0$ and $r \ge 1$ is minimal with $h \in V_r$, then $\lambda(t \oplus h) \oplus \lambda(t) \equiv h \not\equiv 0 \pmod{V_{r-1}}$, so $\lambda(t \oplus h) \ne \lambda(t)$.

---

## 2. Discrete Leibniz Condition and Exact Lucas Bitwise-OR Layer Theorem

For a strictly increasing $d$-tuple $A = (a_1, \dots, a_d)$ with $0 \le a_1 < a_2 < \dots < a_d < m$, define the $\mathrm{rot}_m$-equivariant $d$-fold Leibniz–Jordan operator
$$E_A(t) \;:=\; \bigodot_{a \in A} N^a(t),$$
where $\odot$ denotes the coordinate-wise (Hadamard) product on $\mathbb{F}_2^m$.

### Proposition 2.1 (Exact Hadamard Layer Theorem & Discrete Leibniz Bound)
For $m = 2^{k-1}$ and any $1 \le p_1, \dots, p_d \le m$:
1. **Exact Lucas bitwise-OR formula:** Let $b_j \in \mathbb{F}_2^m$ ($0 \le j < m$) be the vector $(b_j)_i := \binom{i}{j} \bmod 2$. Then $V_p = \mathrm{span}_{\mathbb{F}_2}\{b_j : 0 \le j < p\}$ and $b_j \odot b_{j'} = b_{j \mathbin{|} j'}$. Hence
   $$V_{p_1} \odot V_{p_2} \odot \cdots \odot V_{p_d} \;=\; V_{1 + \max\{j_1 \mathbin{|} \dots \mathbin{|} j_d \;:\; 0 \le j_\ell < p_\ell\}}.$$
2. **Discrete Leibniz bound:** In particular, since $j_1 \mathbin{|} \dots \mathbin{|} j_d \le j_1 + \dots + j_d \le \sum_{\ell=1}^d (p_\ell - 1)$,
   $$V_{p_1} \odot V_{p_2} \odot \cdots \odot V_{p_d} \;\subseteq\; V_{\min\big(m,\; \sum_{\ell=1}^d p_\ell - (d - 1)\big)}.$$

*Proof.* For $m = 2^{k-1}$, Pascal's identity mod $2$ gives $N(b_j)_i = \binom{(i-1)\bmod m}{j} + \binom{i}{j} \equiv \binom{(i-1)\bmod m}{j-1} \pmod 2$ for $j \ge 1$ (using $\binom{m-1}{j} \equiv 1 \equiv \binom{-1}{j} \pmod 2$ for $0 \le j < m$), and $N(b_0) = N(\mathbf{1}) = 0$. Hence $N^r(b_j) = 0 \iff r > j$, so $\{b_0, \dots, b_{p-1}\}$ is a basis of $V_p = \ker(N^p)$. By Lucas's theorem, $\binom{i}{j} \equiv 1 \pmod 2$ iff every binary bit of $j$ is set in $i$, so $\binom{i}{j}\binom{i}{j'} \equiv \binom{i}{j \mathbin{|} j'} \pmod 2$, i.e. $b_j \odot b_{j'} = b_{j \mathbin{|} j'}$. Both claims follow immediately. $\square$

### Theorem 2.2 (Sufficiency, Sharpness, and Non-Necessity of the Leibniz Threshold)
Let $d \ge 1$, $m = 2^{k-1}$, and $A = \{a_1 < \dots < a_d\} \subset \{0, \dots, m - 1\}$.
1. **Sufficiency:** If
   $$\sum_{a \in A} a \;\ge\; (d - 1)m - (d - 2) \;=\; (d - 1)(m - 1) + 1,$$
   then $E_A$ is strictly unitriangular along the Jordan flag: $D_h E_A(t) \in V_{r-1}$ for all $h \in V_r$, $t \in \mathbb{F}_2^m$, $r \in \{1, \dots, m\}$.
2. **Sharpness as a linear-sum threshold:** For $d = 4$ and every $m = 2^{k-1} \ge 8$, the $4$-tuple $A = (3, m - 3, m - 2, m - 1)$ has $\sum_{a \in A} a = 3m - 3$ and violates strict unitriangularity (proved explicitly below at $r = 4$, $h = b_3 \in V_4$, and $t = b_{m - 1}$).
3. **Non-necessity for $d \ge 3$ (contrast with $d = 2$):** Whereas $a + b \ge m$ is both necessary and sufficient for $d = 2$ (because the polarization $P_h E_{a,b}(t) = \mathbf{1} \odot N^b(t) = N^b(t)$ involves only one non-trivial factor, with no bitwise-OR collision), for $d \ge 3$ individual operators with $\sum A < (d - 1)m - (d - 2)$ can still be strictly unitriangular via bitwise-OR containment in power-of-two subalgebras $V_{2^s} \odot V_{2^s} = V_{2^s}$. For $d = 4, m = 16$:
   - Leibniz threshold ($\sum A \ge 46$): **$53$** operators.
   - Exact bitwise-OR unitriangularity: **$91$** operators ($+38$ additional operators, such as $A = (8, 9, 10, 11)$ with sum $38 < 46$, where $N^a(t) \in V_8$ for all $a \in A$ and $V_8$ is closed under $\odot$).

*Proof of (1) and (2).*
(1) Expand $D_h E_A(t) = \bigoplus_{\emptyset \ne S \subseteq A} \big(\bigodot_{a \in S} N^a(h)\big) \odot \big(\bigodot_{b \in A \setminus S} N^b(t)\big)$ for $h \in V_r$. Any term with $\max(S) \ge r$ vanishes identically. For $\max(S) < r$ with $s := |S| \ge 1$, we have $N^a(h) \in V_{r - a}$ ($a \in S$) and $N^b(t) \in V_{m - b}$ ($b \in A \setminus S$). By Proposition 2.1(2), the $S$-term lies in $V_P$ with
$$P \;=\; \sum_{a \in S} (r - a) + \sum_{b \in A \setminus S} (m - b) - (d - 1) \;=\; s r + (d - s) m - \sum_{a \in A} a - (d - 1).$$
Since $r \le m$ and $s \ge 1$, $s r + (d - s) m = d m - s(m - r)$ is maximized at $s = 1$, giving
$$P \;\le\; r + (d - 1)m - \sum_{a \in A} a - (d - 1) \;\le\; r - 1 \iff \sum_{a \in A} a \;\ge\; (d - 1)m - (d - 2).$$

(2) Let $m = 2^{k-1} \ge 8$ and $A = (3, m - 3, m - 2, m - 1)$ (strictly increasing since $m - 3 \ge 5 > 3$, with $\sum A = 3m - 3$). From Proposition 2.1, $N(b_j) = \mathrm{rot}_m(b_{j - 1}) = b_{j - 1} \oplus N(b_{j - 1}) \in b_{j - 1} + V_{j - 1}$ for $1 \le j < m$, hence by induction $N^a(b_j) \in b_{j - a} + V_{j - a}$ for $0 \le a \le j$. Take $r = 4$, $h = b_3 \in V_4$, and $t = b_{m - 1} \in V_m$. Then $N^3(h) = b_0 = \mathbf{1}$ while $N^{m - 3}(h) = N^{m - 2}(h) = N^{m - 1}(h) = 0$ (as $m - 3 \ge 5 > 3$), so only the singleton subset $S = \{3\}$ survives in $D_h E_A(b_{m - 1})$:
$$D_h E_A(b_{m - 1}) \;=\; \mathbf{1} \odot N^{m - 3}(b_{m - 1}) \odot N^{m - 2}(b_{m - 1}) \odot N^{m - 1}(b_{m - 1}) \;=\; (b_2 \oplus v_2) \odot (b_1 \oplus v_1) \odot b_0,$$
with $v_2 \in V_2 = \mathrm{span}\{b_0, b_1\}$ and $v_1 \in V_1 = \mathrm{span}\{b_0\}$. By Proposition 2.1(1), $b_2 \odot b_1 = b_{2 \mathbin{|} 1} = b_3$, whereas $b_2 \odot v_1 \in V_3$, $v_2 \odot b_1 \in V_2 \odot V_2 = V_2 \subset V_3$, and $v_2 \odot v_1 \in V_2 \subset V_3$. Thus $D_h E_A(b_{m - 1}) \in b_3 + V_3 \not\subseteq V_3 = V_{r - 1}$, violating strict unitriangularity. $\square$

### Corollary 2.3 (Exact Operator Count $N_d(m)$)
Let $\mathrm{ops}_d(m) := \{0 \le a_1 < \dots < a_d < m : \sum_{i=1}^d a_i \ge (d - 1)m - (d - 2)\}$ and $N_d(m) := |\mathrm{ops}_d(m)|$. Substituting $b_i := m - 1 - a_{d + 1 - i}$ gives $0 \le b_1 < \dots < b_d$ with $\sum_{i=1}^d b_i \le m - 2$; further setting $c_i := b_i - (i - 1)$ gives $0 \le c_1 \le \dots \le c_d$ with $\sum_{i=1}^d c_i \le m - 2 - \binom{d}{2}$. Hence
$$N_d(m) \;=\; [q^{m - 2 - \binom{d}{2}}]\, \frac{1}{(1 - q) \prod_{j = 1}^d (1 - q^j)} \;=\; \frac{m^d}{(d!)^2} + O(m^{d - 1}).$$
For $d = 4$: $N_4(8) = 1$, $N_4(16) = 53$, $N_4(32) = 1{,}292$, $N_4(64) = 24{,}735$, with leading asymptotic $\frac{m^4}{576}$.

---

## 3. Full RS Coboundary Equations for Degree $\le 5$ (Including Short Orbits)

Just as in Lemma 2.1 of the cubic paper, $f(s, s \oplus t) = \lambda(t) \cdot s \oplus c(t)$ (with $\lambda(0) = \mathbf{1}$, $\deg \lambda \le 4$, $\deg c \le 5$) is rotation-symmetric if and only if $\lambda$ is $\mathrm{rot}_m$-equivariant and $c(t)$ solves the coboundary equation
$$c(\mathrm{rot}_m(t)) \oplus c(t) \;=\; t_{m-1}\, \lambda(t)_{m-1} \;=\; g(\mathrm{rot}_m(t)), \qquad g(t) \;:=\; t_0\, \lambda(t)_0.$$
Write the ANF of $\lambda(t)_0$ in the standard $t$-basis as $\lambda(t)_0 = \bigoplus_{|U| \le 4} \gamma_U t^U$ (with $\gamma_\emptyset = 1$). Because $t_0^2 = t_0$, we have $[t^S] g(t) = \gamma_S \oplus \gamma_{S \setminus \{0\}}$ if $0 \in S$ (taking $\gamma_S = 0$ for $|S| = 5$) and $0$ if $0 \notin S$. A degree-$\le 5$ solution $c(t)$ exists **if and only if** the orbit sum vanishes on every $\mathbb{Z}_m$-orbit $\mathcal{O}$ of subsets $S \subseteq \mathbb{Z}_m$ of size $w \in \{1, 2, 3, 4, 5\}$:
$$\bigoplus_{\substack{S \in \mathcal{O} \\ 0 \in S}} \big(\gamma_S \oplus \gamma_{S \setminus \{0\}}\big) \;=\; 0.$$

Because $m = 2^{k-1}$ ($m \ge 4$), Burnside's lemma classifies all orbits of degrees $1 \le w \le 5$ (including all short orbits when $\gcd(w, m) > 1$):

| Degree $w$ | Stabilizer sizes $p \mid \gcd(w, m)$ | Orbit lengths $L = m/p$ | Orbit count $O_w(m)$ ($m \ge 8$) | Terms with $0 \in S$ per orbit |
| :---: | :---: | :---: | :--- | :---: |
| $w = 1$ | $p = 1$ | $m$ | $1$ | $1$: $\gamma_{\{0\}} = 1$ |
| $w = 2$ | $p = 1, 2$ | $m$ ($\frac{m}{2}-1$ orbs), $m/2$ ($1$ orb) | $\frac{m}{2}$ | $2$ (long), $1$ (short $\{0, m/2\}$) |
| $w = 3$ | $p = 1$ (free) | $m$ | $\frac{(m-1)(m-2)}{6}$ | $3$ |
| $w = 4$ | $p = 1, 2, 4$ | $m$, $m/2$ ($\frac{m}{4}-1$ orbs), $m/4$ ($1$ orb) | $\frac{(m-1)(m-2)(m-3)}{24} + \frac{m-2}{8} + \frac{1}{2}$ | $4$ (long), $2$ ($p=2$), $1$ ($p=4$: $\{0, \frac{m}{4}, \frac{m}{2}, \frac{3m}{4}\}$) |
| $w = 5$ | $p = 1$ (free) | $m$ | $\frac{(m-1)(m-2)(m-3)(m-4)}{120}$ | $5$ (purely quartic: $\bigoplus_{j=1}^5 \gamma_{S_j \setminus \{0\}} = 0$) |

Whenever all orbit sums vanish, the set of solutions $c(t)$ is an affine space modeled on $\mathcal{RS}_{\le 5}(\mathbb{F}_2^m)$, of exact dimension
$$\dim \mathcal{RS}_{\le 5}(\mathbb{F}_2^m) \;=\; 1 + \sum_{w=1}^5 O_w(m) \;=\; \frac{m^4}{120} + O(m^3)$$
(specifically: $30$ at $m = 8$, $434$ at $m = 16$, $7{,}594$ at $m = 32$, $129{,}754$ at $m = 64$).

**Crucial subtlety of $E_A(t)$ in the $t$-basis:** Each linear form $L_a(t) := (N^a t)_0 = \sum_{i=0}^{m-1} M_{a, i} t_i$ ($M_{a, i} := \binom{a}{(-i)\bmod m} \bmod 2$) satisfies $t_i^2 = t_i$ in $\mathbb{F}_2$. Consequently, the 4-fold product $E_A(t)_0 = L_{a_1}(t) L_{a_2}(t) L_{a_3}(t) L_{a_4}(t)$ is **not** $t$-homogeneous of degree $4$: its ANF contains terms of degrees $1, 2, 3$, and $4$, so $t_0 E_A(t)_0$ produces nontrivial coboundary obstructions across **all five degrees $w = 1, 2, 3, 4, 5$** (including short orbits at $w = 2$ and $w = 4$).

---

## 4. Exact Homogeneous Decoupling of the Full Leibniz–Jordan Space $\mathcal{L}_{\le d}$

Define the strictly unitriangular Leibniz–Jordan space of degree $\le d$:
$$\mathcal{L}_j \;:=\; \mathrm{span}_{\mathbb{F}_2}\{E_A : A \in \mathrm{ops}_j(m)\}, \qquad \mathcal{L}_{\le d} \;:=\; \bigoplus_{j = 1}^d \mathcal{L}_j.$$
(The sum is direct because $y_a := (N^a t)_0$ form a basis of $(\mathbb{F}_2^m)^*$, in which $E_A(t)_0 = \prod_{a \in A} y_a$ are distinct squarefree monomials.)

### Theorem 4.1 (Exact Homogeneous Decoupling Theorem)
For every $k \ge 2$ ($m = 2^{k-1}$), every $d \ge 2$, and every $A \in \mathrm{ops}_d(m)$:
1. **Lucas partition-collapse closure:** The pure $t$-degree $d$ homogeneous component $\widetilde{E}_A := \mathrm{Hom}_d(E_A)$ belongs to $\mathcal{L}_{\le d}$ and satisfies $\widetilde{E}_A \equiv E_A \pmod{\mathcal{L}_{\le d - 1}}$, via the exact recursion
   $$E_A \;=\; \widetilde{E}_A \;\oplus\; \bigoplus_{k = 1}^{d - 1} \bigoplus_{\substack{\pi = \{B_1, \dots, B_k\} \in \Pi_k(A) \\ |A_\pi| = k}} \widetilde{E}_{A_\pi}, \qquad A_\pi := \Big\{\bigwedge_{a \in B_r} a \;:\; 1 \le r \le k\Big\},$$
   where $\Pi_k(A)$ is the set of partitions of $A$ into $k$ nonempty blocks and $\bigwedge$ denotes bitwise AND.
2. **Exact $t_0$-cancellation:** Every $(d - 1)$-subset $A \setminus \{a\}$ ($a \in A$) belongs to $\mathrm{ops}_{d - 1}(m)$, and the corrected operator
   $$\widehat{E}_A \;:=\; \widetilde{E}_A \;\oplus\; \bigoplus_{a \in A} \widetilde{E}_{A \setminus \{a\}} \;\in\; \mathcal{L}_{\le d}$$
   satisfies $\widehat{E}_A \equiv E_A \pmod{\mathcal{L}_{\le d - 1}}$ and has **$t_0 \cdot \widehat{E}_A(t)_0$ identically purely $t$-homogeneous of degree $d + 1$** (zero monomials of degree $1, \dots, d$, and identical degree-$(d + 1)$ part to $t_0 \cdot E_A(t)_0$).

*Proof.*
(1) Expand $E_A(t)_0 = \prod_{a \in A} \big(\sum_{i=0}^{m-1} M_{a, i} t_i\big)$. Grouping functions $\phi : A \to \mathbb{Z}_m$ by their image $I = \phi(A)$ ($|I| = k \in \{1, \dots, d\}$) and fiber partition $\pi = \{B_1, \dots, B_k\} \in \Pi_k(A)$, Lucas's theorem gives $\prod_{a \in B_r} M_{a, i} = M_{a_{B_r}, i}$ where $a_{B_r} := \bigwedge_{a \in B_r} a$. If two blocks have equal $a_{B_r}$, swapping them pairs all bijections $\{1, \dots, k\} \to I$ into identical pairs and cancels mod $2$. If all $a_{B_r}$ are distinct, then from $x \mathbin{\&} y = x + y - (x \mathbin{|} y) \ge x + y - (m - 1)$ we get by induction $a_{B_r} \ge \sum_{a \in B_r} a - (|B_r| - 1)(m - 1)$. Summing over $r = 1, \dots, k$:
$$\sum_{r = 1}^k a_{B_r} \;\ge\; \sum_{a \in A} a - (d - k)(m - 1) \;\ge\; (d - 1)(m - 1) + 1 - (d - k)(m - 1) \;=\; (k - 1)(m - 1) + 1,$$
so $A_\pi \in \mathrm{ops}_k(m)$ (in particular, for $k = 1$, $a_A \ge 1$). Induction on $d$ proves $\widetilde{E}_A \in \mathcal{L}_{\le d}$.

(2) For any $a \in A$, $a \le m - 1$ implies $\sum_{b \in A \setminus \{a\}} b \ge (d - 1)(m - 1) + 1 - (m - 1) = (d - 2)(m - 1) + 1$, so $A \setminus \{a\} \in \mathrm{ops}_{d - 1}(m)$. Now inspect $t_0 \cdot \widehat{E}_A(t)_0$: its monomials all contain $t_0$ and have degree $d - 1$, $d$, or $d + 1$. Since $M_{b, 0} = \binom{b}{0} = 1$ for every $b$:
- **Degree $d - 1$ ($S = \{0, i_1, \dots, i_{d-2}\}$):** $[t^S](t_0 \widehat{E}_A(t)_0) = \bigoplus_{a \in A} \bigoplus_{b \in A \setminus \{a\}} \mathrm{perm}_2([M_{c, i_r}]_{c \in A \setminus \{a, b\}}) = 0$, as every unordered pair $\{a, b\} \subset A$ appears twice.
- **Degree $d$ ($S = \{0, i_1, \dots, i_{d-1}\}$):** From $t_0 \widetilde{E}_A(t)_0$ we obtain $\bigoplus_{a \in A} M_{a, 0}\, \mathrm{perm}_2([M_{c, i_r}]_{c \in A \setminus \{a\}})$, which matches $\bigoplus_{a \in A} [t^{S \setminus \{0\}}] \widetilde{E}_{A \setminus \{a\}}(t)_0$ term-for-term and cancels mod $2$.
- **Degree $d + 1$:** Only $t_0 \widetilde{E}_A(t)_0$ contributes, matching the degree-$(d + 1)$ part of $t_0 E_A(t)_0$. $\square$

### Corollary 4.2 (Block-Diagonal Coboundary Decomposition & Exact Dimension of $\mathcal{L}_{\le d}^{\mathrm{RS}}$)
In the basis $\mathcal{L}_1 \cup \bigcup_{j = 2}^d \{\widehat{E}_A : A \in \mathrm{ops}_j(m)\}$ of $\mathcal{L}_{\le d}$, the full RS coboundary constraint map $\Phi : \mathcal{L}_{\le d} \to \bigoplus_{w = 1}^{d + 1} \mathcal{C}_w$ is **strictly block-diagonal**:
- $\mathcal{L}_1 \to \mathcal{C}_1 \oplus \mathcal{C}_2$ has exact rank $\frac{m}{2}$ (redundancy of the $d = m/2$ short orbit; Lemma 3.3 of the cubic paper), leaving $\frac{m}{2} - 1$ free linear directions;
- Each block $\widehat{\mathcal{L}}_j \to \mathcal{C}_{j + 1}$ ($2 \le j \le d$) maps purely into degree-$(j + 1)$ orbits, with rank $\mathrm{rk}_{j + 1}(m)$.

Hence the exact dimension of RS-admissible perturbations in $\mathcal{L}_{\le d}$ is
$$\dim \mathcal{L}_{\le d}^{\mathrm{RS}}(2^k) \;=\; \left(\frac{m}{2} - 1\right) + \sum_{j = 2}^d \big(N_j(m) - \mathrm{rk}_{j + 1}(m)\big).$$
Moreover, for **pure $\mathcal{L}_4$** (restricting $\eta \in \mathcal{L}_4$ without lower-degree corrections), expanding $E_A$ in the $\{\widehat{E}\}$ basis proves that the entire degree-$1\dots 4$ obstruction of $\mathcal{L}_4$ lies inside $\mathrm{im}(\Phi|_{\mathcal{L}_{\le 3}})$ of dimension $\frac{m}{2} + \mathrm{rk}_3(m) + \mathrm{rk}_4(m)$, giving the **unconditional block lower bound**:
$$\dim \mathcal{L}_4^{\mathrm{RS}}(2^k) \;\ge\; N_4(m) - \mathrm{rk}_5(m) - \left(\frac{m}{2} + \mathrm{rk}_3(m) + \mathrm{rk}_4(m)\right).$$

---

## 5. Exact Odd-Degree Coboundary Rank via $\Lambda^D(R)$ Automorphism and Hilbert Series

We now prove the exact closed-form rank $\mathrm{rk}_D(m)$ for **every odd degree $D = d + 1 = 2r + 1 \ge 3$** and every $m = 2^{k-1}$.

### Theorem 5.1 (Exact Odd-Degree Coboundary Rank & Partition Identity)
For every $k \ge 2$ ($m = 2^{k-1}$) and every odd integer $D = d + 1 \ge 3$ ($D \le m$):
1. The top-degree coboundary rank on $\mathcal{L}_d$ (equivalently on $\widehat{\mathcal{L}}_d$) equals the tail of the palindromic $\Lambda^D(R)$ Hilbert series $H_{m, D}(q) := q^{\binom{D}{2}} \frac{\binom{m}{D}_q}{[m]_q}$:
   $$\mathrm{rk}_D(m) \;=\; \sum_{s \ge (d - 1)m - (d - 2)} [q^s]\, H_{m, D}(q) \;=\; \sum_{s' = 0}^{m - 2} [q^{s'}]\, H_{m, D}(q).$$
2. Every numerator factor $(1 - q^{m - j})$ ($1 \le j \le d$) in $H_{m, D}(q)$ multiplied by $q^{\binom{D}{2}}$ has degree $\ge m + \frac{(D-1)(D-2)}{2} > m - 2$, so the tail collapses identically to the partition function into parts $\le D$:
   $$\mathrm{rk}_D(m) \;=\; p_{\le D}\!\left(m - 2 - \binom{D}{2}\right) \;=\; [q^{m - 2 - \binom{D}{2}}]\, \frac{1}{\prod_{j = 1}^D (1 - q^j)}.$$
3. Subtracting from Corollary 2.3 cancels the $(1 - q^d)$ factor identically:
   $$N_d(m) - \mathrm{rk}_D(m) \;=\; [q^{m - 2 - \binom{d}{2}}]\, \frac{1}{(1 - q)^2 (1 - q^2)\cdots(1 - q^{d - 1})(1 - q^{d + 1})} \;=\; \frac{m^d}{(d - 1)!\,(d + 1)!} + O(m^{d - 1}).$$

*Proof.*
**Step 1 (Identification with $W / E \cdot W$).** Note first that every $A = (a_1 < \dots < a_d) \in \mathrm{ops}_d(m)$ ($d \ge 2$) automatically satisfies $a_1 \ge 1$: indeed $a_2 + \dots + a_d \le \sum_{j=1}^{d-1}(m - j) = (d - 1)m - \binom{d}{2}$, so $a_1 \ge (d - 1)m - (d - 2) - \big((d - 1)m - \binom{d}{2}\big) = \binom{d - 1}{2} + 1 \ge 1$. In the dual basis $y_a(t) := (N^a t)_0$ ($0 \le a < m$) of $(\mathbb{F}_2^m)^*$, pullback by $\mathrm{rot}_m$ acts as $y_a \mapsto y_a \oplus y_{a + 1}$ (with $y_m := 0$), matching multiplication by $1 + u$ on $R = \mathbb{F}_2[u]/(u^m)$. On the top-degree quotient $\mathcal{B}_D / \mathcal{B}_{< D} \cong \Lambda^D(R)$, the degree-$D$ part of $t_0 E_A(t)_0 = y_0 \prod_{a \in A} y_a$ (distinct indices since $a_1 \ge 1$) is the wedge product $y_0 \wedge y_{a_1} \wedge \cdots \wedge y_{a_d}$. Embed $\Lambda^D(R)$ into $A_D := R^{\otimes D} = \mathbb{F}_2[u_1, \dots, u_D]/(u_1^m, \dots, u_D^m)$ as the $S_D$-alternating subspace $W := \mathrm{Alt}_{S_D}(A_D)$ (in characteristic $2$, $\mathrm{Alt}_{S_D}(u_1^{a_0}\cdots u_D^{a_d})$ is nonzero iff $a_0, \dots, a_d$ are distinct, giving a graded isomorphism $\Lambda^D(R) \xrightarrow{\sim} W$ of Hilbert series $q^{\binom{D}{2}} \binom{m}{D}_q$). Simultaneous rotation acts on $W$ as multiplication by $X = \prod_{i=1}^D (1 + u_i) = 1 + E$, where $E := e_1 + e_2 + \cdots + e_D$ is the sum of the elementary symmetric polynomials in $(u_1, \dots, u_D)$. Thus $\mathrm{rk}_D(m) = \dim_{\mathbb{F}_2} \frac{U_{\ge S} + E \cdot W}{E \cdot W}$, where $S := (d - 1)m - (d - 2)$ and $U_{\ge S} := \mathrm{span}\{y_0 \wedge y_{a_1} \wedge \cdots \wedge y_{a_d} : 0 < a_1 < \dots < a_d < m,\; \sum a_i \ge S\}$.

**Step 2 (Elimination of $a_0 > 0$ modulo $E \cdot W$).** Let $I_s \subset A_D$ be the ideal spanned by monomials of total $u$-degree $\ge s$. Clearly $U_{\ge S} \subseteq W \cap I_S$. Conversely, for any basis element $v = y_{a_0} \wedge y_{a_1} \wedge \cdots \wedge y_{a_d} \in W_s$ with $s \ge S$ and $a_0 \ge 1$, let $w := y_{a_0 - 1} \wedge y_{a_1} \wedge \cdots \wedge y_{a_d} \in W_{s - 1}$. Then
$$E \cdot w \;=\; e_1 \cdot w \oplus (e_2 + \cdots + e_D) \cdot w \;=\; v \oplus \bigoplus_{j = 1}^d \big(y_{a_0 - 1} \wedge \cdots \wedge y_{a_j + 1} \wedge \cdots \wedge y_{a_d}\big) \;\oplus\; (\text{terms in } W \cap I_{s + 1}).$$
Every term in the degree-$s$ sum has strictly smaller minimum index $a_0 - 1$. By descending induction on $s$ and ascending induction on $a_0$, $W \cap I_S \subseteq U_{\ge S} + E \cdot W$, whence $\mathrm{rk}_D(m) = \dim_{\mathbb{F}_2} \frac{(W \cap I_S) + E \cdot W}{E \cdot W}$.

**Step 3 (Freeness over $\mathbb{F}_2[E]/(E^m)$ and the odd-$D$ automorphism $\Psi$).** In the group basis $X_i = 1 + u_i$, $X = 1 + E$ shifts $D$-subsets of $\mathbb{Z}_m$ cyclically. Because $D$ is odd and $m = 2^{k-1}$, $\gcd(D, m) = 1$, so every $D$-orbit is free of length $m$; hence $W$ is a **free** $\mathbb{F}_2[E]/(E^m)$-module of rank $\frac{1}{m}\binom{m}{D}$.

Now define $\sigma := e_2 + e_3 + \cdots + e_D \in \mathfrak{m}^2$ and the algebra endomorphism $\Psi : A_D \to A_D$ by $\Psi(u_i) := u_i + \sigma$.
- *Well-defined:* In characteristic $2$ with $m = 2^{k-1}$, $(u_i + \sigma)^m = u_i^m + \sigma^m = 0$ since every monomial in $\sigma$ has positive degree and its $m$-th power vanishes in $A_D$.
- *Filtration-preserving automorphism:* $\Psi(u_i) \equiv u_i \pmod{\mathfrak{m}^2}$ implies $\operatorname{gr}(\Psi) = \mathrm{id}$, so $\Psi$ is bijective and $\Psi(I_s) = I_s$ for all $s \ge 0$.
- *$S_D$-equivariance:* Since $\sigma$ is symmetric, $\Psi$ commutes with every $\pi \in S_D$, hence $\Psi \circ \mathrm{Alt}_{S_D} = \mathrm{Alt}_{S_D} \circ \Psi$. Because $\Psi$ is a filtration-preserving bijection on $A_D$, it preserves $W = \mathrm{Alt}_{S_D}(A_D)$ (strictly distinct from $S_D$-invariants in characteristic $2$) and preserves $W \cap I_s$ for all $s$.
- *Intertwining $e_1 \mapsto E$:* Because $D$ is **odd** in $\mathbb{F}_2$,
  $$\Psi(e_1) \;=\; \sum_{i = 1}^D (u_i + \sigma) \;=\; e_1 + D\sigma \;=\; e_1 + \sigma \;=\; E.$$

Pulling back via $\Psi^{-1}$ proves that $W$ is a free module over $\mathbb{F}_2[e_1]/(e_1^m)$, and because $W$ is finite-dimensional graded and $e_1$ is homogeneous of degree $1$, $W$ is **graded-free** (any homogeneous lift of a basis of $W / e_1 W$ generates $W$ by graded Nakayama and has cardinality matching $\dim W = m \dim(W / e_1 W)$). Therefore
$$\mathrm{Hilb}(W / e_1 W) \;=\; \frac{\mathrm{Hilb}(W)}{[m]_q} \;=\; q^{\binom{D}{2}} \frac{\binom{m}{D}_q}{[m]_q} \;=\; H_{m, D}(q).$$
Since $\Psi^{-1}$ preserves $W \cap I_S$ and sends $E \cdot W \to e_1 \cdot W$, and both $W \cap I_S = \bigoplus_{s \ge S} W_s$ and $e_1 \cdot W$ are homogeneous:
$$\mathrm{rk}_D(m) \;=\; \dim_{\mathbb{F}_2} \frac{(W \cap I_S) + e_1 \cdot W}{e_1 \cdot W} \;=\; \sum_{s \ge S} \dim_{\mathbb{F}_2} (W / e_1 W)_s \;=\; \sum_{s \ge S} [q^s]\, H_{m, D}(q).$$

**Step 4 (Palindromic reflection & cancellation).** The minimum degree of $H_{m, D}(q)$ is $\binom{D}{2}$ and the maximum degree is $\binom{D}{2} + \sum_{j=1}^d (m - j) - \sum_{j=2}^D j = d m - \frac{D(D+1)}{2} + 1$, so their sum is $d(m - 1)$. Since $H_{m, D}(q)$ is palindromic, reflecting $s \mapsto s' := d(m - 1) - s$ maps $s \ge (d - 1)m - (d - 2)$ bijectively to $0 \le s' \le m - 2$. In $H_{m, D}(q) = q^{\binom{D}{2}} \frac{\prod_{j=1}^d (1 - q^{m-j})}{\prod_{j=2}^D (1 - q^j)}$, every non-constant numerator term has degree $\ge \binom{D}{2} + (m - d) = m + \frac{(D-1)(D-2)}{2} > m - 2$, so
$$\sum_{s' = 0}^{m - 2} [q^{s'}]\, H_{m, D}(q) \;=\; [q^{m - 2}]\, \frac{q^{\binom{D}{2}}}{(1 - q) \prod_{j=2}^D (1 - q^j)} \;=\; [q^{m - 2 - \binom{D}{2}}]\, \frac{1}{\prod_{j=1}^D (1 - q^j)} \;=\; p_{\le D}\!\left(m - 2 - \binom{D}{2}\right).$$
Finally, noting $\binom{D}{2} - \binom{d}{2} = d$, subtracting $\mathrm{rk}_D(m)$ from $N_d(m)$ gives the generating function
$$\frac{(1 - q^{d + 1}) - q^d (1 - q)}{(1 - q) \prod_{j = 1}^{d + 1} (1 - q^j)} \;=\; \frac{1 - q^d}{(1 - q) \prod_{j = 1}^{d + 1} (1 - q^j)} \;=\; \frac{1}{(1 - q)^2 (1 - q^2)\cdots(1 - q^{d - 1})(1 - q^{d + 1})},$$
whose pole of order $d + 1$ at $q = 1$ yields $\frac{m^d}{d!\,(d - 1)!\,(d + 1)} + O(m^{d - 1}) = \frac{m^d}{(d - 1)!\,(d + 1)!} + O(m^{d - 1})$. $\blacksquare$

**Remark (Recovery of the cubic formula & even degree $D = 4$).**
- For $D = 3$ ($d = 2$): $\mathrm{rk}_3(m) = p_{\le 3}(m - 5) = \frac{m^2 - 4m + 2 + 2(-1)^k}{12}$, recovering Proposition 3.5 of the cubic paper in one line, and $N_2(m) - \mathrm{rk}_3(m) = [q^{m-3}]\frac{1}{(1-q)^2(1-q^3)} = \frac{m^2}{6} + O(m)$.
- For $D = 5$ ($d = 4$): $\mathrm{rk}_5(m) = p_{\le 5}(m - 12)$ and $N_4(m) - \mathrm{rk}_5(m) = [q^{m-8}]\frac{1}{(1-q)^2(1-q^2)(1-q^3)(1-q^5)} = \frac{m^4}{720} + O(m^3)$.
- For **even** $D = 4$ ($d = 3$): $\Psi(e_1) = e_1 + 4\sigma = e_1$ does not apply directly because of short orbits ($\gcd(4, m) = 4$), and $E$ is not conjugate to $e_1$ on $\Lambda^4(R)$. Remarkably, direct computation in `verify_deg5_jordan_family.py` shows that $\mathrm{rk}_4(m) = p_{\le 4}(m - 8)$ holds **empirically** for all $m \in \{8, 16, 32, 64\}$ ($1, 15, 169, 1{,}575$); proving $\mathrm{rk}_{2r}(m) = p_{\le 2r}(m - 2 - \binom{2r}{2})$ for all $k$ remains an open problem. Notice, however, that our general odd-degree Theorem 5.1 and Theorem 7.1 do **not** depend on even layers at all, since $\mathcal{L}_1 \oplus \bigoplus_{j=1}^r \widehat{\mathcal{L}}_{2j}$ is already unconditionally block-diagonal!

---

## 6. Complete Verified Tables and Explicit Zero-Trust Witnesses

All numbers below are independently verified by [`verify_deg5_jordan_family.py`](verify_deg5_jordan_family.py) via **both** direct Möbius $t$-orbit evaluation ($n = 16, 32, 64$) and exact Lucas block-diagonal decoupling ($n = 16, 32, 64, 128$).

### Table 1: Degree-5 Jordan-Flag Family Dimensions ($n = 16, 32, 64, 128$)

| $n$ | $m$ | $N_4(m)$ | $\mathrm{rk}_5(m) = p_{\le 5}(m-12)$ | Pure-$\mathcal{L}_4$ $\mathrm{rk}_{1..4}$ | Pure-$\mathcal{L}_4$ $\mathrm{rk}_{1..5}$ | **Pure-$\mathcal{L}_4$ Exact Dim** | **Corrected $\widehat{\mathcal{L}}_4$ Dim** ($N_4 - \mathrm{rk}_5$) | Full $\mathcal{L}_{\le 4}^{\mathrm{RS}}$ Dim | Fixed-Slope $\mathcal{RS}_{\le 5}(t)$ | **Full Affine Dim $\mathcal{A}_{\mathrm{Jordan}}^{(5)}$** | Ratio vs. Fixed-Slope |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| $16$ | $8$ | $1$ | $0$ | $1$ | $1$ | **$0$** | **$1$** | $19$ | $30$ | **$49$** | $1.633\times$ |
| $32$ | $16$ | $53$ | $5$ | $24$ | $28$ | **$25$** | **$48$** | $163$ | $434$ | **$597$** | $1.376\times$ |
| $64$ | $32$ | $1{,}292$ | $192$ | $220$ | $387$ | **$905$** | **$1{,}100$** | $1{,}896$ | $7{,}594$ | **$9{,}490$** | $1.250\times$ |
| $128$ | $64$ | $24{,}735$ | $4{,}319$ | $1{,}820$ | $5{,}819$ | **$18{,}916$** | **$20{,}416$** | $26{,}319$ | $129{,}754$ | **$156{,}073$** | $1.203\times$ |

*Breakdown of $\mathcal{L}_{\le 4}^{\mathrm{RS}}(2^k)$ by layer:*
- $m = 8$: $(7 - 4) + (12 - 3) + (7 - 1) + (1 - 0) = 3 + 9 + 6 + 1 = 19$.
- $m = 16$: $(15 - 8) + (56 - 16) + (83 - 15) + (53 - 5) = 7 + 40 + 68 + 48 = 163$.
- $m = 32$: $(31 - 16) + (240 - 75) + (785 - 169) + (1292 - 192) = 15 + 165 + 616 + 1100 = 1{,}896$.
- $m = 64$: $(63 - 32) + (992 - 320) + (6775 - 1575) + (24735 - 4319) = 31 + 672 + 5200 + 20416 = 26{,}319$.

*Resolution of the $n = 128$ ($m = 64$) pure-$\mathcal{L}_4$ lower bound:*
- **Naive orbit-count bound** (subtracting all $1 + 32 + 651 + 9{,}936 = 10{,}620$ degree-$\le 4$ orbits): $24{,}735 - 4{,}319 - 10{,}620 = \mathbf{9{,}796}$ (reproducing the user's $\ge 9{,}796$ bound).
- **Block-decoupling algebraic bound** (Corollary 4.2, subtracting $\frac{m}{2} + \mathrm{rk}_3 + \mathrm{rk}_4 = 32 + 320 + 1{,}575 = 1{,}927$): $24{,}735 - 4{,}319 - 1{,}927 = \mathbf{18{,}489}$.
- **Exact pure-$\mathcal{L}_4$ dimension** (computed in $< 30\text{s}$ by `verify_deg5_jordan_family.py`, with overlap $320$ between $\mathrm{rk}_{1..4} = 1{,}820$ and $\mathrm{rk}_5 = 4{,}319$): $24{,}735 - 5{,}819 = \mathbf{18{,}916}$.

### Table 2: Degree-7 Verification ($d = 6, D = 7$)

| $n$ | $m$ | $N_6(m)$ | $\mathrm{rk}_7(m) = p_{\le 7}(m - 23)$ | Free $\widehat{\mathcal{L}}_6$ Dim ($N_6 - \mathrm{rk}_7$) | Direct $6 \times 6$ Det Check |
| :---: | :---: | :---: | :---: | :---: | :---: |
| $64$ | $32$ | $498$ | $28$ | $470$ | **PASS** ($28/28$ in $0.36\text{s}$) |
| $128$ | $64$ | $70{,}941$ | $7{,}190$ | $63{,}751$ | Exact by Theorem 5.1 |

### Explicit Zero-Trust Witnesses

1. **$n = 32$ ($m = 16$) Pure-$\mathcal{L}_4$ Witness:** $\eta(t) = E_{(8, 11, 12, 15)}(t) \oplus E_{(11, 13, 14, 15)}(t)$ ($\sum A_1 = 46$, $\sum A_2 = 53$).
   - $\lambda(t)_0 = 1 \oplus t_0 \oplus \eta(t)_0$ has $954$ ANF terms (deg $0$: $1$, deg $1$: $1$, deg $3$: $104$, deg $4$: $848$).
   - Explicit RS coboundary phase $c(t)$ solving $c(\mathrm{rot}_{16}(t)) \oplus c(t) = t_{15}\lambda(t)_{15}$ has $2{,}502$ ANF terms (deg $3$: $98$, deg $4$: $676$, deg $5$: $1{,}728$).
   - Exact algebraic degree of $f(x)$: **$5$** ($\deg_t \lambda = 4$, $\deg_t c = 5$).
   - Exhaustive bijectivity of $\lambda : \mathbb{F}_2^{16} \to \mathbb{F}_2^{16}$: **$65{,}536 / 65{,}536$ distinct images** (hence $f$ is bent).
   - Direct rotation-symmetry check $f(\rho(x)) = f(x)$ on $2{,}000$ random inputs in $\mathbb{F}_2^{32}$, plus $\lambda(0) = \mathbf{1}$ and $\lambda(\mathbf{1}) = 0$: **PASS**.

2. **$n = 16$ ($m = 8$) Minimal Corrected Witness:** $\eta(t) = \widehat{E}_{(4, 5, 6, 7)}(t) = E_{(4, 5, 6, 7)}(t) \oplus E_{(5, 6, 7)}(t)$.
   - $\lambda(t)_0$ has only $26$ ANF terms (deg $0$: $1$, deg $1$: $1$, deg $3$: $8$, deg $4$: $16$).
   - Explicit RS coboundary phase $c(t)$ has only $16$ ANF terms, **all purely of degree $5$** (confirming Theorem 4.1).
   - Exhaustive $256 / 256$ bijectivity of $\lambda$, **exhaustive $65{,}536$-point rotation symmetry**, and **exhaustive $65{,}536$-point Walsh–Hadamard transform** verifying $|W_f(u)| = 256$ for all $u \in \mathbb{F}_2^{16}$: **PASS**.

---

## 7. General Odd-Degree Theorem, Asymptotics, and Literature Comparison

### Theorem 7.1 (Infinite Affine Families of Odd-Degree $2r + 1$ Variable-Permutation RS Bent Functions)
For every integer $r \ge 1$ and every $k \ge 2$ with $m = 2^{k - 1} \ge 2 + \binom{2r}{2}$, let
$$\mathcal{L}_{\mathrm{odd}, \le 2r}^{\mathrm{RS}}(2^k) \;:=\; \mathcal{L}_1^{\mathrm{RS}} \oplus \bigoplus_{j = 1}^r \widehat{\mathcal{L}}_{2j}^{\mathrm{RS}}(2^k) \;\subset\; \mathcal{L}_{\le 2r}^{\mathrm{RS}}(2^k).$$
Then the affine set
$$\mathcal{A}_{\mathrm{Jordan}}^{\mathrm{odd}, (2r + 1)}(2^k) \;:=\; \Big\{f(s, s \oplus t) = (\mathbf{1} \oplus t \oplus \eta(t)) \cdot s \oplus c(t) \;:\; \eta \in \mathcal{L}_{\mathrm{odd}, \le 2r}^{\mathrm{RS}}(2^k),\; c(\mathrm{rot}_m t) \oplus c(t) = t_{m-1}\lambda(t)_{m-1},\; \deg c \le 2r + 1\Big\}$$
is a **single affine subspace** of RS bent functions on $\mathbb{F}_2^{2^k}$ of algebraic degree at most $2r + 1$, every function with nonzero $\widehat{\mathcal{L}}_{2r}$-component has **exact algebraic degree $2r + 1$**, every function is constant on the antidiagonal $A$ and equals $\mathrm{wt}(s) \oplus f(0)$ on the diagonal $D$, and its exact dimension over $\mathbb{F}_2$ is
$$\dim \mathcal{A}_{\mathrm{Jordan}}^{\mathrm{odd}, (2r + 1)}(2^k) \;=\; \dim \mathcal{RS}_{\le 2r + 1}(\mathbb{F}_2^m) \;+\; \left(\frac{m}{2} - 1\right) \;+\; \sum_{j = 1}^r [q^{m - 2 - \binom{2j}{2}}]\, \frac{1}{(1 - q)^2 (1 - q^2)\cdots(1 - q^{2j - 1})(1 - q^{2j + 1})}.$$
As $m \to \infty$ (with $r$ fixed), this yields:
$$\dim \mathcal{A}_{\mathrm{Jordan}}^{\mathrm{odd}, (2r + 1)}(2^k) \;=\; \left(1 + \frac{1}{(2r - 1)!}\right) \frac{m^{2r}}{(2r + 1)!} + O(m^{2r - 1}).$$

### Asymptotic Comparison with Fixed-Slope Constructions & Literature

| Odd Degree $D = 2r + 1$ | Fixed-Slope $\dim \mathcal{RS}_{\le D}(\mathbb{F}_2^m)$ | Variable-Permutation Gain $\widehat{\mathcal{L}}_{2r}^{\mathrm{RS}}$ | Total Leading Coefficient | Dimension Multiplier vs. Fixed-Slope |
| :---: | :---: | :---: | :---: | :---: |
| $D = 3$ ($r = 1$) | $\frac{m^2}{6}$ | $\frac{m^2}{6}$ | $\frac{m^2}{3}$ | **$2\times$** ($+100\%$) |
| $D = 5$ ($r = 2$) | $\frac{m^4}{120}$ | $\frac{m^4}{720}$ | $\frac{7 m^4}{720}$ | **$\frac{7}{6}\times$** ($+16.67\%$) |
| $D = 7$ ($r = 3$) | $\frac{m^6}{5{,}040}$ | $\frac{m^6}{604{,}800}$ | $\frac{121 m^6}{604{,}800}$ | **$\frac{121}{120}\times$** ($+0.83\%$) |
| General $2r + 1$ | $\frac{m^{2r}}{(2r + 1)!}$ | $\frac{m^{2r}}{(2r - 1)!\,(2r + 1)!}$ | $\left(1 + \frac{1}{(2r - 1)!}\right)\frac{m^{2r}}{(2r + 1)!}$ | **$1 + \frac{1}{(2r - 1)!}$** |

**Comparison with Prior Literature:**
- **Gao, Zhang, Liu, and Carlet (2012, 2014, 2015)** and **Wang, Liu, Zhao, and Lin (2015)** constructed infinite families of cubic and quartic RS bent functions (including power-of-two variable families), primarily via fixed or low-parameter algebraic templates without producing a high-dimensional affine space of nonlinear Maiorana–McFarland permutations.
- **Su and Tang (2015, Cryptology ePrint 2015/451 / arXiv:1505.02875; *IEEE Trans. Inf. Theory* 2017)** gave the first systematic constructions of $n$-variable RS bent functions achieving **every possible algebraic degree** $2 \le D \le m$ by combining the antipodal quadratic core $q_{\mathrm{anti}}(x) = \bigoplus_{i=0}^{m-1} x_i x_{i+m}$ with RS functions of the antipodal differences $t_i = x_i \oplus x_{i+m}$ (the fixed-slope Maiorana–McFarland template $q_{\mathrm{anti}}(x) \oplus c(t)$, whose degree-$\le D$ affine dimension is $\dim \mathcal{RS}_{\le D}(\mathbb{F}_2^m) \sim \frac{m^{D-1}}{D!}$), as well as secondary modifications on affine subspaces (later shown by **Polujan, Kudin, and Pašalić, 2026** to reach outside the completed Maiorana–McFarland class $\mathcal{M}^\#$).
- **Distinctive contribution of the Jordan-flag Leibniz hierarchy:** Inside the diagonal Maiorana–McFarland class $\mathcal{M}$ for $n = 2^k$, our construction is the first to vary the **nonlinear permutation $\lambda : \mathbb{F}_2^m \to \mathbb{F}_2^m$ itself** across a provably high-dimensional affine subspace of algebraic degree $2r$ ($\dim \sim \frac{m^{2r}}{(2r-1)!(2r+1)!}$). Even in degree $5$ where the relative dimension multiplier is $\frac{7}{6}$, the multiplicative increase in the *number* of bent functions inside a single affine space is super-exponential in $m$: $2^{\frac{m^4}{720} + O(m^3)}$ (e.g., $2^{163}$ at $n = 32$, $2^{1{,}896}$ at $n = 64$, and $2^{26{,}319}$ at $n = 128$ more functions than fixed-slope $q_{\mathrm{anti}} \oplus c(t)$).
- **Further upside beyond the Leibniz ideal:** By Proposition 2.1(1) and Theorem 2.2(3), replacing the linear-sum Leibniz cutoff $\sum A \ge (d-1)m - (d-2)$ by the exact Lucas bitwise-OR unitriangularity condition enlarges the operator space strictly for $d \ge 3$ (e.g., $91$ vs. $53$ quartic operators at $m = 16$). Determining the exact asymptotic dimension of the full bitwise-OR unitriangular sector, as well as proving the empirically exact even-degree rank identity $\mathrm{rk}_4(m) = p_{\le 4}(m - 8)$, remain natural next directions.
