# Exact $\Theta(\sqrt{n})$ Dual Algebraic Degree Scaling in $\mathcal{A}_{\mathrm{Jordan}}(2^k)$ and Ancilla-Free Quantum Hidden-Shift Oracles

**Date:** 2026-12-03  
**Verifier:** [verify_dual_degree_growth.py](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_03_generalizations/verify_dual_degree_growth.py) (pure Python 3, zero external dependencies — all assertions pass in `23.82 s`)  
**Conventions:** Aligned with [THEOREM_INFINITE_PROOF.md](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_02_cubic_jordan_flag/THEOREM_INFINITE_PROOF.md) and [verify_jordan_formula_and_n32.py](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_02_cubic_jordan_flag/verify_jordan_formula_and_n32.py).

---

## 1. Executive Summary & Main Theorem

Let $n = 2^k$ ($k \ge 2$), $m = n/2 = 2^{k-1}$, and identify $\mathbb{F}_2^m \cong R := \mathbb{F}_2[x]/(x^m - 1) \cong \mathbb{F}_2[u]/(u^m)$ via $u = x + 1$, with cyclic shift $S = \mathrm{rot}_m$ ($(St)_i = t_{i-1 \bmod m}$), nilpotent operator $N = S + I$, and Jordan flag $V_r = \ker(N^r) = \mathrm{im}(N^{m-r})$ ($0 \le r \le m$). Every function $f \in \mathcal{A}_{\mathrm{Jordan}}(2^k)$ is a rotation-symmetric (RS) cubic bent function of Maiorana–McFarland form
$$f(s, s \oplus t) = \lambda(t) \cdot s \oplus c(t), \qquad \lambda(t) = \mathbf{1} \oplus t \oplus L(t) \oplus \sum_{\substack{0 < a < b < m \\ a + b \ge m}} c_{a,b}\, E_{a,b}(t),$$
where $E_{a,b}(t) = N^a(t) \odot N^b(t)$ (coordinatewise AND), $L \in uR = \mathrm{span}\{N^j : 1 \le j \le m - 1\}$, and $c(t)$ is a degree-$\le 3$ polynomial solving the RS coboundary equation $c(St) \oplus c(t) = t_{m-1}\lambda(t)_{m-1}$.

Because $t \cdot \lambda(t) = \sum_{r=0}^{m-1} (c(S^{r+1}t) \oplus c(S^r t)) \equiv 0$ identically on $\mathbb{F}_2^m$, we have $v \cdot \lambda^{-1}(v) \equiv 0$, and the Walsh dual $\tilde{f}$ simplifies in diagonal–antidiagonal coordinates $(a, b) = (u, u \oplus v)$ to:
$$\tilde{f}(a, b) = b \cdot \lambda^{-1}(a \oplus b) \oplus c\big(\lambda^{-1}(a \oplus b)\big) = a \cdot \lambda^{-1}(a \oplus b) \oplus c\big(\lambda^{-1}(a \oplus b)\big),$$
$$\tilde{f}(u, u \oplus v) = u \cdot \lambda^{-1}(v) \oplus c\big(\lambda^{-1}(v)\big),$$
whence (since $u$ and $v$ are independent linear coordinates and $\lambda^{-1}$ is $\mathrm{rot}_m$-equivariant):
$$\deg(\tilde{f}) = \max\Big(\deg(\lambda^{-1}) + 1,\;\; \deg\big(c \circ \lambda^{-1}\big)\Big).$$

### Main Theorem (Exact $\Theta(\sqrt{n})$ Dual-Degree Scaling in $\mathcal{A}_{\mathrm{Jordan}}(2^k)$)

For every $k \ge 2$ ($n = 2^k$, $m = 2^{k-1}$):

1. **(Universal $O(\sqrt{n})$ Upper Bound — Jordan-Weight Barrier).** Every $f \in \mathcal{A}_{\mathrm{Jordan}}(2^k)$ satisfies:
   $$\deg(\lambda^{-1}) \le \left\lfloor \frac{\sqrt{8m + 1} - 1}{2} \right\rfloor = \left\lfloor \frac{\sqrt{4n + 1} - 1}{2} \right\rfloor,$$
   and its Walsh dual satisfies both the elementary weighted-degree bound ($\mathrm{wdeg}(c) \le 3m - 3$) and the **sharpened Dickson–coboundary bound** ($\mathrm{wdeg}(c) \le 2m + 1$):
   $$\deg(\tilde{f}) \le \left\lfloor \frac{\sqrt{16m + 9} - 1}{2} \right\rfloor = \left\lfloor \frac{\sqrt{8n + 9} - 1}{2} \right\rfloor \le \left\lfloor \frac{\sqrt{24m - 23} - 1}{2} \right\rfloor.$$
   In particular, $\deg(\tilde{f}) = O(\sqrt{n})$ for **every** $f \in \mathcal{A}_{\mathrm{Jordan}}(2^k)$, strictly below the linear Canteaut–Videau / Ax–McEliece ceiling $\lfloor (m + 3)/2 \rfloor = \lfloor (n + 6)/4 \rfloor = \Theta(n)$ of unrestricted cubic bent functions for all $n \ge 32$ ($7 < 9$ at $n = 32$; $10 < 17$ at $n = 64$; $15 < 33$ at $n = 128$).

2. **(Explicit $\Omega(\sqrt{n})$ Lower Bound).** For every $k \ge 4$ and any power-of-2 factorization $m = h\ell$ ($h \ge 2, \ell \ge 4$), define $L := (I + S^h) S$, $p(t) := N^{m-h} t$,
   $$\eta_{m, h}(t) := \big(M_{p(t)} L + L^T M_{p(t)}\big) t = p(t) \odot L(t) \oplus L^T\big(p(t) \odot t\big), \qquad \lambda_{m, h}(t) := \mathbf{1} \oplus t \oplus \eta_{m, h}(t),$$
   and the explicit closed-form cubic phase
   $$c_{m, h}(t) := p_0(t)\, t_0\, t_{m-1} \oplus \sum_{r=0}^{h} p_{-r}(t)\, t_{h-r}\, t_{-1-r}.$$
   Then $f_{m, h}(s, s \oplus t) := \lambda_{m, h}(t) \cdot s \oplus c_{m, h}(t) \in \mathcal{A}_{\mathrm{Jordan}}(2^k)$, and for every integer $d \ge 1$ satisfying **$h \ge d + 1$ and $\ell \ge d + 2$** (sharpening the condition $h > 2d$ by a factor of $2$),
   $$\deg(\lambda_{m, h}^{-1}) \ge d + 1, \qquad \deg(\tilde{f}_{m, h}) \ge d + 2.$$
   Choosing $h = 2^{\lfloor (k-1)/2 \rfloor}$, $\ell = 2^{\lceil (k-1)/2 \rceil}$ gives uniformly for all $k \ge 4$:
   $$\deg(\lambda_k^{-1}) \ge 2^{\lfloor (k-1)/2 \rfloor} - \mathbf{1}_{k\text{ odd}} \ge \frac{1}{2}\sqrt{n} - 1, \qquad \deg(\tilde{f}_k) \ge 2^{\lfloor (k-1)/2 \rfloor} + \mathbf{1}_{k\text{ even}} \ge \frac{1}{2}\sqrt{n}.$$
   Combining Parts 1 and 2 establishes the exact asymptotic law:
   $$\max_{f \in \mathcal{A}_{\mathrm{Jordan}}(2^k)} \deg(\lambda^{-1}) = \Theta(\sqrt{n}), \qquad \max_{f \in \mathcal{A}_{\mathrm{Jordan}}(2^k)} \deg(\tilde{f}) = \Theta(\sqrt{n}).$$

3. **(Corollary — Exact Maxima at $n = 16$ and $n = 32$).**
   - At $n = 16$ ($m = 8$), $\max_{f \in \mathcal{A}_{\mathrm{Jordan}}(16)} \deg(\lambda^{-1}) = 3$ (exhaustively over all $4{,}096$ admissible slopes) and **$\max_{f \in \mathcal{A}_{\mathrm{Jordan}}(16)} \deg(\tilde{f}) = 5$**, attained by the explicit witness mask `0x68719e73eff` (verified by exact $65{,}536$-point FWHT: RS, bent, $\deg(f) = 3$, $\deg(\tilde{f}) = 5$, $\deg(\lambda^{-1}) = 2$, $\deg(c \circ \lambda^{-1}) = 5$). Thus $\mathcal{A}_{\mathrm{Jordan}}(16)$ attains the general cubic-bent upper bound $\lfloor(8+3)/2\rfloor = 5$ as well as our sharpened Jordan-flag bound $\lfloor(\sqrt{137}-1)/2\rfloor = 5$.
   - At $n = 32$ ($m = 16$), **both** sharpened bounds are simultaneously attained with equality by witness `0x6fede906e845031c19e9d8a282aec84f3ef05ca8a6a`: $\deg(\lambda^{-1}) = 5 = \lfloor(\sqrt{129}-1)/2\rfloor$ and $\deg(\tilde{f}) = 7 = \lfloor(\sqrt{265}-1)/2\rfloor$ (exact $65{,}536$-point Möbius transform).

4. **(Ancilla-Free Quantum Hidden-Shift Oracles).** Despite $\deg(\tilde{f})$ growing as $\Theta(\sqrt{n})$ (which forces naive ANF synthesis to use multi-controlled $C^{\Theta(\sqrt{n})}Z$ gates), **every** $f \in \mathcal{A}_{\mathrm{Jordan}}(2^k)$ admits exact **ancilla-free** reversible phase oracles $U_f$ and $U_{\tilde{f}}$ using exclusively gates of arity $\le 3$ and $O(m^3) = O(n^3)$ gates total via in-place Jordan-basis triangular inversion. For the $n = 16$ quintic-dual witness `0x68719e73eff` (whose dual ANF contains $1{,}024$ degree-5, $576$ degree-4, and $320$ degree-3 monomials), both $U_f$ and $U_{\tilde{f}}$ compile with **$0$ ancillas**, **$0$ gates of arity $> 3$**, and only **$38$ CCX + $23$ CCZ = $61$ three-qubit non-Clifford gates** ($198$ gates total).

---

## 2. Complete Proof of Part 1: The $O(\sqrt{n})$ Upper Bound

### Lemma 2.1 (Jordan-Basis Hadamard Product & Involution)
Let $m = 2^{k-1}$ and define the Jordan basis $u^r := N^r(e_0) \in \mathbb{F}_2^m$ ($0 \le r < m$). Write $s \preceq r$ to mean $(s \mathbin{\&} r) = s$ in binary. Then:
1. $(u^r)_s = \binom{r}{s} \bmod 2 = \mathbf{1}_{s \preceq r}$ for all $0 \le r, s < m$.
2. The change-of-basis matrix $U$ with columns $u^0, \dots, u^{m-1}$ is an involution ($U^2 = I$) over $\mathbb{F}_2$.
3. For all $0 \le A, B < m$, the coordinatewise (Hadamard) product satisfies the exact bitwise identity:
   $$u^A \odot u^B = u^{A \mathbin{\&} B}.$$

**Proof.** Since $S e_i = e_{i+1 \bmod m}$ and $N = S + I$, we have $u^r = (S + I)^r e_0 = \sum_{s=0}^r \binom{r}{s} e_s$. By Lucas's theorem modulo $2$, $\binom{r}{s} \equiv 1 \pmod 2 \iff s \preceq r$, giving (1). For (2), $(U^2)_{s, r} = \sum_{s \preceq j \preceq r} 1 = 2^{\mathrm{wt}(r) - \mathrm{wt}(s)} \equiv \delta_{s, r} \pmod 2$ for $s \preceq r$ (and $0$ otherwise). For (3), at every coordinate $s \in \{0, \dots, m - 1\}$,
$$(u^A \odot u^B)_s = \mathbf{1}_{s \preceq A} \cdot \mathbf{1}_{s \preceq B} = \mathbf{1}_{s \preceq (A \mathbin{\&} B)} = (u^{A \mathbin{\&} B})_s. \qquad \square$$

### Lemma 2.2 (Weighted-Degree Grading & Inversion Stability)
Expand $t = \sum_{i=0}^{m-1} x_i u^i$ and $y = \lambda(t) = \sum_{r=0}^{m-1} y_r u^r$ in the Jordan basis, and assign weights $\mathrm{wt}(x_i) := i + 1$ and $\mathrm{wt}(y_i) := i + 1$. Define the weighted degree of any nonzero square-free monomial $\prod_{i \in I} z_i$ as $\mathrm{wdeg}(\prod_{i \in I} z_i) := \sum_{i \in I} (i + 1)$ (with $\mathrm{wdeg}(1) = 0$). Then for every strictly Jordan-flag unitriangular quadratic equivariant map $\lambda(t) = \mathbf{1} \oplus t \oplus L(t) \oplus \sum_{a<b,\,a+b\ge m} c_{a,b} E_{a,b}(t)$:
1. For each $r \in \{0, \dots, m - 1\}$,
   $$y_r = x_r \oplus P_r(x_0, \dots, x_{r-1}),$$
   where every monomial appearing in $P_r$ has weighted degree $\le r + 1$.
2. Under triangular inversion $x = \lambda^{-1}(y)$, each coordinate $x_r$ is a polynomial in $y_0, \dots, y_r$ of weighted degree $\le r + 1$.
3. Consequently,
   $$\deg(\lambda^{-1}) \le \left\lfloor \frac{\sqrt{8m + 1} - 1}{2} \right\rfloor = \left\lfloor \frac{\sqrt{4n + 1} - 1}{2} \right\rfloor.$$

**Proof.**
1. Look at each summand of $\lambda(t)$ in the Jordan basis:
   - Constant $\mathbf{1} = \sum_{s=0}^{m-1} e_s = u^{m-1}$ (since $m - 1 = 2^{k-1} - 1$ has all bits $1$): contributes constant $1$ (weight $0 \le m$) only to $y_{m-1}$.
   - Linear strictly triangular term $N^s(t) = \sum_{i=0}^{m-1-s} x_i u^{i+s}$ ($s \ge 1$): contributes $x_i$ to coordinate $r = i + s > i$, with weight $i + 1 < r + 1$.
   - Quadratic Leibniz–Jordan term $E_{a, b}(t) = N^a(t) \odot N^b(t)$ ($0 < a < b < m$, $a + b \ge m$): by Lemma 2.1(3),
     $$E_{a, b}(t) = \left(\sum_{i=0}^{m-1-a} x_i u^{i+a}\right) \odot \left(\sum_{j=0}^{m-1-b} x_j u^{j+b}\right) = \sum_{\substack{0 \le i < m-a \\ 0 \le j < m-b}} x_i x_j \, u^{(i+a) \mathbin{\&} (j+b)}.$$
     Set $A := i + a < m$ and $B := j + b < m$. Since $m = 2^{k-1}$, every integer $< m$ is at most $m - 1$, so $(A \mathbin{|} B) \le m - 1$. Using the elementary bitwise identity $(A \mathbin{\&} B) + (A \mathbin{|} B) = A + B$, the output coordinate index $r := A \mathbin{\&} B$ satisfies:
     $$r = (i + a) + (j + b) - \big((i + a) \mathbin{|} (j + b)\big) \ge i + j + (a + b) - (m - 1) \ge i + j + 1.$$
     Equivalently, $r + 1 \ge (i + 1) + (j + 1)$.
     - For $i \ne j$: $x_i x_j$ has $\max(i, j) \le i + j < r$ and $\mathrm{wdeg}(x_i x_j) = (i + 1) + (j + 1) \le r + 1$.
     - For $i = j$: $x_i^2 = x_i$ in $\mathbb{F}_2[x]/(x_i^2 - x_i)$, landing in coordinate $r \ge 2i + 1 > i$ with $\mathrm{wdeg}(x_i) = i + 1 < 2i + 2 \le r + 1$.
   This proves (1).

2. Proceed by induction on $r = 0, 1, \dots, m - 1$. For $r = 0$, $P_0$ has no variables of index $< 0$ (and $\mathbf{1} = u^{m-1}$ does not affect $r = 0$ for $m \ge 2$), so $x_0 = y_0$ has weighted degree $1 = 0 + 1$. For $r \ge 1$, $x_r = y_r \oplus P_r(x_0(y), \dots, x_{r-1}(y))$. Note that in the Boolean ring $\mathbb{F}_2[y_0, \dots, y_{m-1}]/(y_j^2 - y_j)$, multiplying two polynomials $F, G$ satisfies $\mathrm{wdeg}(FG) \le \mathrm{wdeg}(F) + \mathrm{wdeg}(G)$, because reducing any repeated factor $y_j^2 \mapsto y_j$ strictly lowers weight from $2(j + 1)$ to $j + 1$. Hence for every linear term $x_i$ in $P_r$, $\mathrm{wdeg}(x_i(y)) \le i + 1 < r + 1$, and for every quadratic term $x_i x_j$ in $P_r$, $\mathrm{wdeg}(x_i(y) x_j(y)) \le (i + 1) + (j + 1) \le r + 1$. This proves (2).

3. Since $U$ is an invertible linear map, $\deg(\lambda^{-1})$ is the same in standard and Jordan coordinates. Any square-free monomial $\prod_{j \in J} y_j$ of ordinary degree $d = |J|$ appearing in $x_r(y)$ ($0 \le r \le m - 1$) satisfies:
   $$\frac{d(d + 1)}{2} = \sum_{s=1}^{d} s \le \sum_{j \in J} (j + 1) \le r + 1 \le m \implies d^2 + d - 2m \le 0 \implies d \le \left\lfloor \frac{\sqrt{8m + 1} - 1}{2} \right\rfloor. \qquad \square$$

### Corollary 2.3 (Unconditional $3m - 3$ Bound on $\deg(\tilde{f})$)
Since $v \cdot \lambda^{-1}(v) \equiv 0$, $\tilde{f}(u, u \oplus v) = u \cdot \lambda^{-1}(v) \oplus c(\lambda^{-1}(v))$. Every cubic monomial $x_{r_1} x_{r_2} x_{r_3}$ ($0 \le r_1 < r_2 < r_3 \le m - 1$) in $c(x)$ has weighted degree $(r_1 + 1) + (r_2 + 1) + (r_3 + 1) \le (m - 2) + (m - 1) + m = 3m - 3$. By Lemma 2.2(2), $\mathrm{wdeg}(c \circ \lambda^{-1}) \le 3m - 3$, so every degree-$d$ monomial in $c \circ \lambda^{-1}$ satisfies $\frac{d(d+1)}{2} \le 3m - 3$, yielding
$$\deg(c \circ \lambda^{-1}) \le \left\lfloor \frac{\sqrt{24m - 23} - 1}{2} \right\rfloor = \left\lfloor \frac{\sqrt{12n - 23} - 1}{2} \right\rfloor.$$
Since $\deg(u \cdot \lambda^{-1}(v)) = \deg(\lambda^{-1}) + 1 \le \lfloor (\sqrt{8m+1} + 1)/2 \rfloor \le \lfloor (\sqrt{24m-23} - 1)/2 \rfloor$ for all $m \ge 4$, we immediately obtain $\deg(\tilde{f}) \le \lfloor (\sqrt{12n - 23} - 1)/2 \rfloor = O(\sqrt{n})$.

### Lemma 2.4 (Sharpened Dickson–Coboundary Bound: $\mathrm{wdeg}(c) \le 2m + 1$)
For every $k \ge 2$ ($m = 2^{k-1}$) and every $f \in \mathcal{A}_{\mathrm{Jordan}}(2^k)$, the phase polynomial $c(t)$ written in Jordan coordinates $x = (x_0, \dots, x_{m-1})$ satisfies $\mathrm{wdeg}(c) \le 2m + 1$ (and for $k \ge 3$, every RS function $c_{\mathrm{free}}(t)$ of degree $\le 3$ satisfies $\mathrm{wdeg}(c_{\mathrm{free}}) \le 2m - 2$). Consequently, for **all** $k \ge 2$:
$$\deg(\tilde{f}) \le \left\lfloor \frac{\sqrt{16m + 9} - 1}{2} \right\rfloor = \left\lfloor \frac{\sqrt{8n + 9} - 1}{2} \right\rfloor.$$

**Proof.**
1. *Action of $\mathrm{rot}_m$ on Jordan coordinates:* For $t = \sum_{i=0}^{m-1} x_i u^i$, $\mathrm{rot}_m(t) = (I + N) t = \sum_{i=0}^{m-1} x_i (u^i + u^{i+1}) = x_0 u^0 + \sum_{r=1}^{m-1} (x_r \oplus x_{r-1}) u^r$. Thus the pullback $\mathrm{rot}_m^*$ acts on Jordan coordinate variables by $\mathrm{rot}_m^*(x_r) = x_r \oplus x_{r-1}$ (with $x_{-1} := 0$).
2. *Weight of the coboundary RHS:* By Lemma 2.1(1), $(u^i)_{m-1} = \mathbf{1}_{(m-1) \preceq i} = \delta_{i, m-1}$ (since $m - 1 = 2^{k-1} - 1$). Therefore $t_{m-1} = x_{m-1}$ (weight $m$) and $\lambda(t)_{m-1} = y_{m-1}$ (weighted degree $\le m$ by Lemma 2.2(1)). Hence the RS coboundary operator $\delta := \mathrm{rot}_m^* + I$ satisfies:
   $$\mathrm{wdeg}\big(\delta(c)\big) = \mathrm{wdeg}\big(t_{m-1} \lambda(t)_{m-1}\big) = \mathrm{wdeg}(x_{m-1} y_{m-1}) \le m + m = 2m.$$
3. *Leading-weight derivation on $\Lambda^3(\mathbb{F}_2^m)$:* For any sorted triple $0 \le i < j < \ell < m$ of weight $W = (i+1)+(j+1)+(\ell+1)$,
   $$\delta(x_i x_j x_\ell) = (x_i + x_{i-1})(x_j + x_{j-1})(x_\ell + x_{\ell-1}) + x_i x_j x_\ell = \partial(x_i x_j x_\ell) + (\text{weight} \le W - 2),$$
   where $\partial(x_i x_j x_\ell) := x_{i-1} x_j x_\ell + x_i x_{j-1} x_\ell + x_i x_j x_{\ell-1}$ with any term containing $x_{-1}$ or a repeated variable $x_s^2$ dropped (since $x_s^2 = x_s$ drops weight by $s + 1$, and $x_s^2 x_r$ drops weight by $s + 2 \ge 2$ relative to $x_s x_{s+1} x_r$!). Thus on the top-weight cubic component $c_W$, the weight-$(W - 1)$ component of $\delta(c)$ is **exact** and coincides with the exterior-algebra derivation $\partial$ on $\Lambda^3(\mathbb{F}_2^m)$ defined by $\partial(x_r) = x_{r-1}$.
4. *Jordan block size of $\partial$ on $\Lambda^3(\mathbb{F}_2^m)$ via Theorem 3.2 (Dickson transfer):* Reversing indices $a := m - 1 - r$ identifies $\Lambda^3(\mathbb{F}_2^m)$ with $\Lambda^3(R) = \mathrm{Alt}_3(W) \subset W := \mathbb{F}_2[u_1, u_2, u_3]/(u_1^m, u_2^m, u_3^m)$, where $\partial$ becomes multiplication by $D := u_1 + u_2 + u_3$. Under the ring automorphism $(w_1, w_2, w_3) := (u_1 + u_2 + u_3, u_2, u_3)$ of $W$ (valid since $m = 2^{k-1} \implies (u_1 + u_2 + u_3)^m = 0$), $D$ is multiplication by $w_1$, so $W$ is a free $\mathbb{F}_2[D]/(D^m)$-module. Therefore $D^{m-1} : W / D W \xrightarrow{\sim} D^{m-1} W$ is an $S_3$-equivariant linear isomorphism. Identifying $W / D W \cong Q_m := \mathbb{F}_2[u, v]/(u^m, v^m)$ via $(u_1, u_2, u_3) \mapsto (u, v, u + v)$ and applying $\mathrm{Alt}_3$ (which commutes with $D$), we obtain:
   $$\dim D^{m-1}\big(\Lambda^3(R)\big) = \dim \mathrm{Alt}_3(D^{m-1} W) = \dim \mathrm{Alt}_3(Q_m) = \frac{(m - 1)(m - 2)}{6} = \frac{\dim \Lambda^3(R)}{m},$$
   where the dimension $\dim \mathrm{Alt}_3(Q_m) = \frac{(m-1)(m-2)}{6}$ was proved via Dickson's invariant theorem in Step 5 of Theorem 3.2 ([THEOREM_INFINITE_PROOF.md](file:///C:/Users/Valer/.gemini/antigravity/scratch/hrsbf-bent-verification/research_updates/2026_12_02_cubic_jordan_flag/THEOREM_INFINITE_PROOF.md)). Since $D^m = 0$ on $\Lambda^3(R)$, every Jordan block of $D$ has size $\le m$, and $\mathrm{rk}(D^{m-1}) = \frac{1}{m}\dim \Lambda^3(R)$ forces **every** Jordan block of $\partial$ on $\Lambda^3(\mathbb{F}_2^m)$ to have size **exactly $m$**. Hence $\ker(\partial|_{\Lambda^3}) = \mathrm{im}(\partial^{m-1}|_{\Lambda^3})$. Since $\partial$ lowers weight by $1$ and the maximum weight in $\Lambda^3(\mathbb{F}_2^m)$ is $3m - 3$, every element of $\ker(\partial|_{\Lambda^3})$ has weight at most $(3m - 3) - (m - 1) = 2m - 2$.
5. *Conclusion:* Suppose $W := \mathrm{wdeg}(c) \ge 2m + 2$. Since degree-$1$ terms have weight $\le m$ and degree-$2$ terms have weight $\le 2m - 1 < 2m + 2$, the weight-$W$ component $c_W$ lies purely in $\Lambda^3(\mathbb{F}_2^m)$, and no lower-weight or lower-degree term of $c$ can contribute to weight $W - 1 \ge 2m + 1$ in $\delta(c)$. Because $\mathrm{wdeg}(\delta(c)) \le 2m < W - 1$, we must have $\partial(c_W) = 0$, forcing $W \le 2m - 2$ by Step 4 — a contradiction. Thus $\mathrm{wdeg}(c) \le 2m + 1$. For an RS polynomial $c_{\mathrm{free}}$ of degree $\le 3$ ($\delta(c_{\mathrm{free}}) = 0$) with $k \ge 3$ ($m \ge 4$), the same argument rules out all cubic monomials of weight $\ge 2m - 1$; moreover, the unique degree-$2$ monomial of weight $2m - 1$, namely $x_{m-2} x_{m-1}$, cannot appear because $\delta(x_{m-2} x_{m-1}) = x_{m-3} x_{m-1} + x_{m-3} x_{m-2} + x_{m-2}$ produces the weight-$(2m - 2)$ quadratic term $x_{m-3} x_{m-1}$ (nonzero as $m \ge 4$), which cannot be canceled by degree-$1$ terms (since $\delta$ does not increase algebraic degree), by lower-weight degree-$2$ terms (whose $\delta$-images have weight $\le 2m - 3$), or by cubic terms of weight $\le 2m - 2$ (whose quadratic collision terms via $x_s^2 = x_s$ have weight $\le (2m - 2) - 2 = 2m - 4$); hence $\mathrm{wdeg}(c_{\mathrm{free}}) \le 2m - 2$ for all $k \ge 3$. *(At $k = 2$, $m = 2$, $t_0 t_1 = x_0 x_1 + x_1$ has $\mathrm{wdeg} = 3 = 2m - 1 \le 2m + 1$.)* By Lemma 2.2(2), $\mathrm{wdeg}(c \circ \lambda^{-1}) \le 2m + 1$, giving $\frac{d(d+1)}{2} \le 2m + 1 \implies d \le \lfloor(\sqrt{16m+9}-1)/2\rfloor$. Checking $k = 2$ ($m = 2$, bound $2$) and $k \ge 3$ ($\lfloor(\sqrt{8m+1}+1)/2\rfloor \le \lfloor(\sqrt{16m+9}-1)/2\rfloor$ for all $m \ge 4$) completes the proof. $\blacksquare$

*Zero-Trust Computational Confirmation:* Verified exhaustively in `verify_dual_degree_growth.py` Section 1: $\max \mathrm{wdeg}(\ker \partial|_{\Lambda^3}) = 2m - 2$ at $m = 4, 8, 16$ ($6, 14, 30$), and exact $\max_{f \in \mathcal{A}_{\mathrm{Jordan}}(n)} \mathrm{wdeg}(c) = 2m + 1$ over the entire affine space at $n = 16$ ($17$) and $n = 32$ ($33$).

---

## 3. Complete Proof of Part 2: The Explicit $\Omega(\sqrt{n})$ Infinite Family

Let $k \ge 4$, $m = 2^{k-1} = h\ell$ with $h = 2^a \ge 2$ and $\ell = 2^b \ge 4$. Set $S := \mathrm{rot}_m$ ($(St)_i = t_{i-1 \bmod m}$, $(S^T t)_i = (S^{-1} t)_i = t_{i+1 \bmod m}$), $N := S + I$, $\Delta := N^h = S^h + I$ (as $h = 2^a$), $L := (I + S^h) S = S\Delta$, $L^T = S^{-1}(I + S^{-h}) = S^{-1-h}\Delta$, and $p(t) := N^{m-h} t = \Delta^{\ell - 1} t$.

### Step 3.1 (Column-Parity Interpretation & $h$-Periodicity)
Write indices $i \in \mathbb{Z}_m$ as $(q, r) \in \mathbb{Z}_\ell \times \mathbb{Z}_h$ via $i = qh + r$. Because $\ell = 2^b$, $\binom{\ell-1}{j} \equiv 1 \pmod 2$ for all $0 \le j < \ell$, so
$$p(t)_{qh + r} = (\Delta^{\ell - 1} t)_{qh + r} = \bigoplus_{q' = 0}^{\ell - 1} t_{q'h + r} =: p_r(t).$$
Thus $p(t)$ is the vector of **column parities** on the $\ell \times h$ grid; it is $h$-periodic ($S^h p(t) = p(t)$, equivalently $\Delta p(t) = N^h p(t) = 0$) and lies in $V_h = \ker(N^h)$. Since $M_{p(t)}$ commutes with $S^h$ and $\Delta$, our quadratic perturbation
$$\eta(t) := M_{p(t)} L(t) \oplus L^T M_{p(t)} t$$
has explicit coordinate formula (using $p_{i+1+h}(t) = p_{i+1}(t)$):
$$\eta(t)_i = p_i(t)\, (t_{i-1} \oplus t_{i-1-h}) \oplus p_{i+1}(t)\, (t_{i+1} \oplus t_{i+1+h}).$$
Clearly $\eta$ is quadratic, $S$-equivariant ($\eta(St) = S\eta(t)$), satisfies $\eta(0) = 0$, and $\eta(\mathbf{1}) = 0$ (since $p(\mathbf{1}) = N^{m-h}\mathbf{1} = 0$ as $m - h \ge 1$).

### Step 3.2 (Strict Jordan-Flag Unitriangularity via Discrete Leibniz Rule)
Let $v \in V_r$ ($1 \le r \le m$) and $t \in \mathbb{F}_2^m$. We have $p(t) \in V_h$, $p(v) \in V_{\max(0, r - m + h)}$, $L(t) \in V_{m-h}$, and $L(v) \in V_{\max(0, r - h)}$ (since $L = S N^h$). Recall the discrete Leibniz rule $V_\alpha \odot V_\beta \subseteq V_{\alpha + \beta - 1}$ (with $V_0 = \{0\}$).
- For $A(t) := p(t) \odot L(t)$:
  $$D_v A(t) = p(v) \odot L(t) \oplus p(t) \odot L(v) \oplus p(v) \odot L(v).$$
  - $p(v) \odot L(t)$: vanishes if $r \le m - h$; if $r > m - h$, lies in $V_{(r-m+h)+(m-h)-1} = V_{r-1}$.
  - $p(t) \odot L(v)$: vanishes if $r \le h$; if $r > h$, lies in $V_{h+(r-h)-1} = V_{r-1}$.
  - $p(v) \odot L(v)$: since $L(v) \in V_{m-h}$, lies in $V_{r-1}$ by the first case.
- For $B(t) := L^T(p(t) \odot t) = S^{-1-h} N^h(p(t) \odot t)$:
  $$D_v B(t) = S^{-1-h} N^h\big(p(v) \odot t \oplus p(t) \odot v \oplus p(v) \odot v\big).$$
  - $p(v) \odot t$ (and $p(v) \odot v$): vanishes if $r \le m - h$; if $r > m - h$, lies in $V_{(r-m+h)+m-1} = V_{r+h-1}$, and $N^h$ maps $V_{r+h-1} \to V_{r-1}$.
  - $p(t) \odot v \in V_h \odot V_r \subseteq V_{r+h-1}$, and $N^h$ maps $V_{r+h-1} \to V_{r-1}$.
  Since $S^{-1-h}$ preserves $V_{r-1}$, $D_v B(t) \in V_{r-1}$.

Hence $D_v \eta(t) = D_v A(t) \oplus D_v B(t) \in V_{r-1}$ for all $v \in V_r$, proving that $\lambda = \mathbf{1} \oplus t \oplus \eta$ is **strictly Jordan-flag unitriangular** (hence bijective). $\square$

### Step 3.3 (All RS Coboundary Equations & Explicit Closed-Form Cubic Phase $c_{m, h}(t)$)
First, $t \cdot \eta(t) = t \cdot (M_{p(t)} L t) \oplus t \cdot (L^T M_{p(t)} t) = (M_{p(t)} t) \cdot (L t) \oplus (L t) \cdot (M_{p(t)} t) = 0$ identically as a polynomial over $\mathbb{F}_2$. This immediately implies all degree-$1$, degree-$2$ long-orbit, and degree-$3$ RS coboundary equations; moreover, by Step 4 of Theorem 3.2 (Lucas redundancy on $L_{\mathrm{stri}} \oplus Q_{\mathrm{stri}}$), the short-orbit equation $d = m/2$ follows automatically from strict unitriangularity (and $\eta(\mathbf{1}) = 0$).

Even more directly, we exhibit an **explicit closed-form degree-$\le 3$ phase** $c_{m, h}(t)$:
$$c_{m, h}(t) := p_0(t)\, t_0\, t_{m-1} \oplus \sum_{r=0}^{h} p_{-r}(t)\, t_{h-r}\, t_{-1-r},$$
with indices taken modulo $m$. Since $p_j(t)$ is linear in $t$, $\deg(c_{m, h}) \le 3$. Applying $S$ (which maps $t_j \mapsto t_{j-1}$ and $p_j \mapsto p_{j-1}$):
- First term: $p_0(St)(St)_0(St)_{m-1} \oplus p_0(t) t_0 t_{m-1} = p_{m-1} t_{m-1} t_{m-2} \oplus p_0 t_0 t_{m-1}$.
- Second term (telescoping sum over $r = 0, \dots, h$, using $p_{-h-1} = p_{m-1}$ by $h$-periodicity):
  $$\bigoplus_{r=0}^{h} p_{-r-1} t_{h-r-1} t_{-2-r} \oplus \bigoplus_{r=0}^{h} p_{-r} t_{h-r} t_{-1-r} = p_{-h-1} t_{-1} t_{-2-h} \oplus p_0 t_h t_{-1} = p_{m-1} t_{m-1} t_{m-2-h} \oplus p_0 t_h t_{m-1}.$$
Summing both parts yields:
$$c_{m, h}(St) \oplus c_{m, h}(t) = p_{m-1} t_{m-1}(t_{m-2} \oplus t_{m-2-h}) \oplus p_0 t_{m-1}(t_0 \oplus t_h) = t_{m-1}\, \eta(t)_{m-1} = t_{m-1}\, \lambda(t)_{m-1}$$
(since $t_{m-1}(1 \oplus t_{m-1}) = 0$). Therefore $f_{m, h}(s, s \oplus t) = \lambda_{m, h}(t) \cdot s \oplus c_{m, h}(t)$ is a rotation-symmetric cubic bent function in $\mathcal{A}_{\mathrm{Jordan}}(2^k)$. $\square$

### Step 3.4 (Exact Neumann-Series Inversion & $(d+1)$-Subspace Lower Bound for $h \ge d + 1$, $\ell \ge d + 2$)
Let $w := v \oplus \mathbf{1}$, so $\lambda(t) = v \iff t \oplus \eta(t) = w$.
1. **Column-parity invariance:** For every column $r \in \mathbb{Z}_h$, summing $\eta(t)_{qh + r}$ over $q \in \mathbb{Z}_\ell$ cancels identically (each term in $\bigoplus_q (t_{qh+r-1} \oplus t_{(q-1)h+r-1})$ and $\bigoplus_q (t_{qh+r+1} \oplus t_{(q+1)h+r+1})$ appears twice, while $p_r(t)$ and $p_{r+1}(t)$ are independent of $q$). Thus $p(\eta(t)) = 0$, whence:
   $$p(t) = p(w).$$
2. **Exact finite Neumann series:** Fixing $p := p(w)$, we have $\eta(t) = A_p t$, where $A_p = M_p L + L^T M_p = B_p \Delta$ with
   $$B_p := M_p S + S^{-1-h} M_p, \qquad (B_p u)_i = p_i\, u_{i-1} \oplus p_{i+1}\, u_{i+1+h}.$$
   Since $p$ is $h$-periodic, $M_p$ commutes with $S^h$ and hence $B_p$ commutes with $\Delta = I + S^h$. Therefore $A_p^k = B_p^k \Delta^k$ for all $k \ge 0$. Because $\Delta^\ell = (I + S^h)^\ell = I + S^m = 0$, we have $A_p^\ell = 0$, and the exact inverse is:
   $$t = \lambda^{-1}(w \oplus \mathbf{1}) = (I + A_{p(w)})^{-1} w = \sum_{k=0}^{\ell - 1} B_{p(w)}^k \Delta^k w.$$
3. **Exact $(d+1)$-dimensional subspace witness:** Let $d \ge 1$ satisfy **$h \ge d + 1$** and **$\ell \ge d + 2$**. Define
   $$v_d := \Delta^{\ell - 1 - d}(e_d), \qquad w(\alpha_1, \dots, \alpha_d, z) := \left(\bigoplus_{r=1}^{d} \alpha_r e_r\right) \oplus z \cdot v_d \qquad (\alpha_1, \dots, \alpha_d, z \in \mathbb{F}_2).$$
   - Because $\ell \ge d + 2$, we have $\ell - 1 - d \ge 1$, so $p(v_d) = \Delta^{\ell-1} v_d = \Delta^{2\ell - 2 - d}(e_d) = 0$ (as $2\ell - 2 - d \ge \ell$).
   - Because $1 \le d \le h - 1$, the indices $1, \dots, d$ lie in distinct nonzero columns $\{1, \dots, d\} \subset \mathbb{Z}_h$, so $p(w)$ is independent of $z$ with $p_r(w) = \alpha_r$ for $1 \le r \le d$ and $p_r(w) = 0$ for $r = 0$ and $d + 1 \le r \le h - 1$.
   - Consequently, the $z$-dependent part of coordinate $0$ of $\lambda^{-1}(w(\alpha, z) \oplus \mathbf{1})$ is **exact**:
     $$z \cdot \sum_{k=0}^{\ell - 1} \big(B_p^k \Delta^k v_d\big)_0.$$
   - Evaluate each $k \in \{0, \dots, \ell - 1\}$:
     - **$k > d$:** $\Delta^k v_d = \Delta^{\ell - 1 - d + k}(e_d) = 0$ since $\ell - 1 - d + k \ge \ell$.
     - **$k < d$:** Because $p_0 = 0$ and $p_{d+1 \bmod h} = 0$ (noting $d + 1 \equiv 0 \pmod h$ when $d = h - 1$, where $p_0 = 0$ still holds), $B_p$ acts only along the **disconnected path graph** $0 \xleftrightarrow{p_1} 1 \xleftrightarrow{p_2} \cdots \xleftrightarrow{p_d} d$ on column indices modulo $h$, with no wraparound. Since $\Delta^k v_d$ is supported solely in column $d$ and the graph distance from column $0$ to column $d$ is $d$, $(B_p^k \Delta^k v_d)_0 = 0$.
     - **$k = d$:** $\Delta^d v_d = \Delta^{\ell - 1}(e_d) = \bigoplus_{q=0}^{\ell-1} e_{qh + d}$ (identically $1$ on every entry of column $d$). There is a **unique** path of length $d$ from column $0$ to column $d$ on $0 - 1 - \dots - d$, namely $0 \to 1 \to \dots \to d$, taking the $p_{r+1} u_{i+1+h}$ step at every $r = 0, \dots, d - 1$. It lands at index $d(1 + h) \equiv d \pmod h$ (where $\Delta^d v_d$ equals $1$), with product of edge weights $p_1 p_2 \cdots p_d = \alpha_1 \alpha_2 \cdots \alpha_d$.
   - Hence the $z$-dependent part of $(\lambda^{-1}(w(\alpha, z) \oplus \mathbf{1}))_0$ is identically the single degree-$(d+1)$ monomial $\alpha_1 \alpha_2 \cdots \alpha_d \cdot z$, so the sum over the $(d+1)$-dimensional affine subspace $\{w(\alpha, z) \oplus \mathbf{1}\}$ equals $1$. Thus $\deg(\lambda^{-1}) \ge d + 1$ and $\deg(\tilde{f}_{m, h}) \ge \deg(\lambda^{-1}) + 1 \ge d + 2$. $\blacksquare$

*Remark on the tightened threshold:* Using $h \ge d + 1$ instead of $h > 2d$ doubles the achievable $d$ whenever $h \le \ell$ (e.g., at $n = 512$, $m = 256$, $h = \ell = 16$: $h > 2d$ yields $d = 7$, whereas $h \ge d + 1$ yields $d = 14$, giving $\deg(\lambda^{-1}) \ge 15$ and $\deg(\tilde{f}) \ge 16$; at $n = 1024$, $h = 16, \ell = 32$ yields $d = 15$, giving $\deg(\lambda^{-1}) \ge 16$ and $\deg(\tilde{f}) \ge 17$). Both the user's $(h=32, \ell=16, d=14)$ configuration and our sharpened $(h=16, \ell=32, d=15)$ configuration at $n = 1024$ are verified by exact cube summation in `verify_dual_degree_growth.py` Section 3.

---

## 4. Growth-Rate Table & Exact Finite Witnesses ($n = 4$ to $n = 1024$)

| $k$ | $n = 2^k$ | $m = 2^{k-1}$ | $\max\deg(\lambda^{-1})$ upper $\lfloor\frac{\sqrt{8m+1}-1}{2}\rfloor$ | Verified $\deg(\lambda^{-1})$ in $\mathcal{A}_{\mathrm{Jordan}}(n)$ | Sharpened $\deg(\tilde{f})$ upper $\lfloor\frac{\sqrt{16m+9}-1}{2}\rfloor$ | Canteaut–Videau cubic-bent upper $\lfloor\frac{m+3}{2}\rfloor$ | Verified $\deg(\tilde{f})$ in $\mathcal{A}_{\mathrm{Jordan}}(n)$ | Explicit $\Omega(\sqrt{n})$ family $(h, \ell, d)$: $\deg(\lambda^{-1}) \ge$ / $\deg(\tilde{f}) \ge$ |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 2 | 4 | 2 | 1 | **1** (exact) | 2 | 2 | **2** (exact) | — |
| 3 | 8 | 4 | 2 | **2** (exact) | 3 | 3 | **3** (exact) | — |
| 4 | 16 | 8 | 3 | **3** (exact, 1024/4096) | 5 | 5 | **5** (exact! `0x68719e73eff`) | $(2, 4, 1)$: $2$ / $3$ |
| 5 | 32 | 16 | 5 | **5** (exact! `0x6fede...a6a`) | 7 | 9 | **7** (exact! `0x6fede...a6a`) | $(4, 4, 2)$: $3$ / $4$ |
| 6 | 64 | 32 | 7 | **7** (exact! $S_3$-coboundary `(11,21)`) | 10 | 17 | **$\ge 8$** | $(4, 8, 3)$: $4$ / $5$ |
| 7 | 128 | 64 | 10 | **$\ge 8$** ($S_3$-coboundary `(27,39)`) | 15 | 33 | **$\ge 9$** | $(8, 8, 6)$: $7$ / $8$ |
| 8 | 256 | 128 | 15 | **$\ge 8$** | 22 | 65 | **$\ge 9$** | $(8, 16, 7)$: $8$ / $9$ |
| 9 | 512 | 256 | 22 | **$\ge 15$** | 31 | 129 | **$\ge 16$** | $(16, 16, 14)$: $15$ / $16$ |
| 10 | 1024 | 512 | 31 | **$\ge 16$** | 44 | 257 | **$\ge 17$** | $(16, 32, 15)$: $16$ / $17$ *(also $(32, 16, 14)$: $15$/$16$)* |

### 4.1 Exact $n = 16$ Census & Quintic-Dual Witness (`0x68719e73eff`)
- **Exhaustive Slope Census ($2^{12} = 4{,}096$ slopes in $\mathcal{A}_{\mathrm{Jordan}}(16)$):**
  - $\deg(\lambda^{-1}) = 1$: $8$ slopes (linear $\lambda$);
  - $\deg(\lambda^{-1}) = 2$: $3{,}064$ slopes;
  - $\deg(\lambda^{-1}) = 3$: $1{,}024$ slopes (e.g., $Q = E_{1,7} \oplus E_{2,6} \oplus E_{3,6} \oplus E_{5,6}$, $L = 0$, giving $\deg(\tilde{f}) \ge 4$ for every choice of $c$).
- **Exact Maximum $\deg(\tilde{f}) = 5$ at $n = 16$ — Witness `0x68719e73eff`:**
  - In the 43-orbit quadratic+cubic ordering of `verify_jordan_formula_and_n32.py`, `0x68719e73eff` activates 28 orbits ($440$ ANF monomials: $120$ quadratic, $320$ cubic) and satisfies all $20$ defining linear equations of $\mathcal{A}_{\mathrm{Jordan}}(16)$ (`anti = 1`, $7$ $T=0$ equations, $12$ strict Jordan-flag equations).
  - Exact $65{,}536$-point verification: rotation-symmetric (`True`), bent with $|W_f(a)| = 256$ for all $a \in \mathbb{F}_2^{16}$ (`True`), $\deg(f) = 3$, and exact dual ANF monomial counts:
    $$\text{deg } 0: 1,\quad \text{deg } 2: 24,\quad \text{deg } 3: 320,\quad \text{deg } 4: 576,\quad \text{deg } 5: 1{,}024 \implies \deg(\tilde{f}) = \mathbf{5}.$$
  - Mechanism: $\deg(\lambda^{-1}) = 2$, $v \cdot \lambda^{-1}(v) \equiv 0$, $\mathrm{wdeg}(c) = 17 = 2m + 1$ (top monomial $x_1 x_6 x_7$ in Jordan coordinates), and $\deg(c \circ \lambda^{-1}) = 5$.
  - **Two independent proofs of the upper bound $\deg(\tilde{f}) \le 5$ at $n = 16$:**
    1. *General Canteaut–Videau / Ax–McEliece bound (and Boura–Canteaut–De Cannière 2011 degree-composition bound on $m = 8$ fiber variables):* For any bent function $f$ in $n = 2m$ variables of degree $d = 3$ and any $k$-dimensional affine subspace $A = v_0 + V \subset \mathbb{F}_2^n$, $\sum_{a \in A} (-1)^{\tilde{f}(a)} = 2^{k-m} \sum_{x \in V^\perp} (-1)^{f(x) + v_0 \cdot x}$. By Ax's / McEliece's theorem on $RM(3, 2m - k)$, this sum is divisible by $2^{k - m + \lceil(2m - k)/3\rceil}$, forcing $\mathrm{wt}(\tilde{f}|_A)$ even whenever $k - m + \lceil(2m-k)/3\rceil \ge 2$, i.e. $k \ge \lfloor(m+3)/2\rfloor + 1$. At $m = 8$, $\deg(\tilde{f}) \le 5$.
    2. *Jordan-flag weight barrier (Lemma 2.4):* $\mathrm{wdeg}(c \circ \lambda^{-1}) \le 2m + 1 = 17 < 21 = \binom{7}{2}$, forcing $\deg(c \circ \lambda^{-1}) \le 5$, while $\deg(u \cdot \lambda^{-1}(v)) \le 3 + 1 = 4$.

### 4.2 Exact $n = 32$ Tightness (`0x6fede906e845031c19e9d8a282aec84f3ef05ca8a6a`)
- Passes all $81$ defining equations of $\mathcal{A}_{\mathrm{Jordan}}(32)$ (`anti = 1`, $35$ $T=0$ equations, $45$ strict Jordan-flag equations).
- Exact $65{,}536$-point evaluation on $\mathbb{F}_2^{16}$ confirms $\lambda$ is bijective ($65{,}536 / 65{,}536$ images), $t \cdot \lambda(t) \equiv 0$, $\deg(\lambda^{-1}) = 5 = \lfloor(\sqrt{8 \cdot 16 + 1} - 1)/2\rfloor$, and $\deg(c \circ \lambda^{-1}) = 7 = \lfloor(\sqrt{16 \cdot 16 + 9} - 1)/2\rfloor$, hence $\deg(\tilde{f}) = \mathbf{7}$ (simultaneously matching both sharpened upper bounds!).

---

## 5. Ancilla-Free Quantum Hidden-Shift Oracles & Rötteler Benchmarks

In Rötteler's (2010) quantum hidden-shift algorithm for a bent function $f : \mathbb{F}_2^n \to \mathbb{F}_2$, given phase oracle access to the shifted function $O_{f_s}|x\rangle = (-1)^{f(x \oplus s)}|x\rangle$ and a circuit implementing the dual phase oracle $U_{\tilde{f}}|y\rangle = (-1)^{\tilde{f}(y)}|y\rangle$, the single-query circuit
$$H^{\otimes n}\, U_{\tilde{f}}\, H^{\otimes n}\, O_{f_s}\, H^{\otimes n}\, |0^n\rangle = |s\rangle$$
recovers the hidden shift $s \in \mathbb{F}_2^n$ with probability $1$.

### 5.1 General Ancilla-Free Jordan-Basis Inversion Architecture ($O(m^3)$ Gates, Arity $\le 3$)
For **any** $f \in \mathcal{A}_{\mathrm{Jordan}}(2^k)$ ($n = 2m$ qubits split into two $m$-qubit registers $|a\rangle|b\rangle$, **zero ancillas**), using $\tilde{f}(a, b) = a \cdot \lambda^{-1}(a \oplus b) \oplus c(\lambda^{-1}(a \oplus b))$ (recall $v \cdot \lambda^{-1}(v) \equiv 0$):
1. **Diagonal–antidiagonal transform ($m$ CNOTs):** $|a\rangle|b\rangle \mapsto |a\rangle|a \oplus b\rangle = |a\rangle|v\rangle$.
2. **Jordan butterfly $U$ ($\frac{m}{2}\log_2 m$ CNOTs):** The upper Möbius butterfly implements $|v\rangle \mapsto |Uv\rangle = |y\rangle$ in-place ($U^2 = I$).
3. **In-place triangular inversion $\lambda_J^{-1}$ (ascending pass $r = 0, 1, \dots, m - 1$):** By Lemma 2.2(1), $x_r = y_r \oplus P_r(x_0, \dots, x_{r-1})$ where $\deg(P_r) \le 2$ and every quadratic term $x_i x_j$ satisfies $i + j + 1 \le r$. Processing qubits in ascending order $r = 0, \dots, m - 1$ replaces $|y_r\rangle \mapsto |x_r\rangle$ **completely in-place** using only `X`, `CNOT`, and `CCX` (Toffoli) gates — at most $\sum_{0 \le i < j < m} (m - 1 - i - j)_+ = \frac{m(m-2)(2m+1)}{24} < \frac{m^3}{12}$ Toffolis per pass (compare with fixed-point iteration $F_w^{\circ m}(0)$, which needs $m$ passes unless done in Jordan coordinates!).
4. **Cubic phase $c_J(x)$ on register 2:** Apply `Z`, `CZ`, `CCZ` for the linear, quadratic, and cubic monomials of $c_J(x) = c(Ux)$ ($\le \binom{m}{3}$ CCZ gates).
5. **Inner-product phase $(-1)^{a \cdot t}$:** Apply butterfly $U$ on register 2 ($|x\rangle \mapsto |t\rangle$), apply $m$ parallel `CZ(a_i, t_i)` gates, and uncompute $U$ ($|t\rangle \mapsto |x\rangle$). *(Alternatively, apply $c(t)$ in standard basis while in $|t\rangle$, choosing whichever of $c_J(x)$ or $c(t)$ has fewer CCZ gates.)*
6. **Uncomputation:** Apply $\lambda_J$ in-place in descending order $r = m - 1, \dots, 0$, uncompute $U$, and uncompute the $m$ CNOTs, restoring $|a\rangle|b\rangle$ with exact phase $(-1)^{\tilde{f}(a, b)}$ (and global phase $(-1)^{c(0)}$).

The forward oracle $U_f$ has the **exact same symmetric gate count** (apply $c_J(x)$ before the descending $\lambda_J$ pass, then $U$, $m$ CZs, and uncompute). Thus for $\deg(\tilde{f}) = \Theta(\sqrt{n})$, naive ANF phase synthesis requires multi-controlled $C^{\Theta(\sqrt{n})}Z$ gates, whereas Jordan-basis triangular inversion implements $U_{\tilde{f}}$ with **$0$ ancillas, $0$ gates of arity $> 3$, and $O(m^3) = O(n^3)$ Toffoli/CCZ gates**.

### 5.2 Verified Concrete Benchmarks ($n = 8$ and $n = 16$)

| Benchmark Instance | $n$ | $\deg(f)$ / $\deg(\tilde{f})$ | Ancillas | Naive Dual ANF Non-Clifford Terms (in $(a,b)$) | Ancilla-Free Oracle Gate Count | Exact Verification |
|---|---:|---:|---:|---|---|---|
| **(a) Linear-slope** $f(x,y) = x\cdot y + c_4(x+y)$ | 8 | $3$ / $3$ | **0** | $32$ CCZ | $U_f$: **$4$ CCZ + $4$ CZ + $8$ CNOT** ($U_{\tilde{f}}$: $+8$ X) | 256/256 FWHT + Rötteler $s=\text{0xb5}$ |
| **(a) Linear-slope** $f(x,y) = x\cdot y + c_8(x+y)$ | 16 | $3$ / $3$ | **0** | $64$ CCZ | $U_f$: **$8$ CCZ + $8$ CZ + $16$ CNOT** ($U_{\tilde{f}}$: $+16$ X) | 65,536/65,536 FWHT + Rötteler $s=\text{0xb5ca}$ |
| **(b) Quintic-dual** `0x68719e73eff` *(Jordan $c_J$)* | 16 | $3$ / **$5$** | **0** | **$1{,}024\, C^4Z + 576\, C^3Z + 320\, \text{CCZ}$** | **$38$ CCX + $23$ CCZ** ($61$ 3-qubit) + $30$ CZ + $98$ CNOT + $2$ X + $7$ Z = **$198$ gates** | 65,536/65,536 exact for $U_f$ & $U_{\tilde{f}}$ + Rötteler $s=\text{0xcafe}$ |
| **(b) Quintic-dual** `0x68719e73eff` *(Standard $c(t)$)* | 16 | $3$ / **$5$** | **0** | $1{,}024\, C^4Z + 576\, C^3Z + 320\, \text{CCZ}$ | **$38$ CCX + $33$ CCZ** ($71$ 3-qubit) + $36$ CZ + $98$ CNOT + $2$ X = **$207$ gates** | 65,536/65,536 exact for $U_f$ & $U_{\tilde{f}}$ |

*Exact Jordan ANF of $\lambda$ for `0x68719e73eff` (one triangular pass = $1$ X, $17$ CNOT, $19$ CCX):*
- $y_0 = x_0$
- $y_1 = x_1 \oplus x_0$
- $y_2 = x_2 \oplus x_0 \oplus x_0 x_1$
- $y_3 = x_3 \oplus x_0 x_1 \oplus x_0 x_2$
- $y_4 = x_4 \oplus x_0 \oplus x_1 \oplus x_2 \oplus x_0 x_1 \oplus x_1 x_2$
- $y_5 = x_5 \oplus x_0 \oplus x_1 \oplus x_2 \oplus x_3 \oplus x_0 x_2 \oplus x_0 x_3 \oplus x_1 x_3 \oplus x_0 x_4$
- $y_6 = x_6 \oplus x_1 \oplus x_2 \oplus x_3 \oplus x_4 \oplus x_0 x_3 \oplus x_1 x_4$
- $y_7 = x_7 \oplus 1 \oplus x_1 \oplus x_2 \oplus x_4 \oplus x_5 \oplus x_0 x_1 \oplus x_0 x_3 \oplus x_1 x_3 \oplus x_2 x_3 \oplus x_0 x_4 \oplus x_1 x_4 \oplus x_1 x_5 \oplus x_0 x_6$

---

## 6. Literature Context & Open Questions

1. **General Bounds on the Dual Degree of Bent Functions:**
   - **Rothaus (1976)** proved $\deg(f), \deg(\tilde{f}) \le n/2$ for all bent functions in $n \ge 4$ variables.
   - **Hou (1998)** (*"Cubic bent functions"*) initiated the structural classification of cubic bent functions, proving in particular that every cubic bent function in $n = 8$ variables has $\deg(\tilde{f}) \le 3$.
   - **Canteaut & Videau (2002/2005)** and **Carlet** (via Ax's / McEliece's Reed–Muller weight divisibility theorem) established the general trade-off between $\deg(f)$ and $\deg(\tilde{f})$:
     $$\deg(\tilde{f}) \le \frac{n}{2} - \left\lceil \frac{n/2 - \deg(f)}{\deg(f) - 1} \right\rceil \quad \stackrel{\deg(f)=3}{\Longrightarrow} \quad \deg(\tilde{f}) \le \left\lfloor \frac{n + 6}{4} \right\rfloor = \left\lfloor \frac{m + 3}{2} \right\rfloor.$$
   - **Boura, Canteaut & De Cannière (FSE 2011)** and **Boura & Canteaut (IEEE IT 2013)** proved that the algebraic degree of a composition $G \circ F$ is controlled by $\deg(F^{-1})$: for a quadratic permutation $\lambda$ on $\mathbb{F}_2^m$, $\deg(\lambda^{-1}) \le \lfloor (m+1)/2 \rfloor$ and $\deg(c \circ \lambda^{-1}) \le \lfloor (m+3)/2 \rfloor$ (both tight for general quadratic permutations on $\mathbb{F}_2^m$).
   - **Langevin & Leander (2011)** classified bent functions in $8$ variables and analyzed dual-degree distributions across EA-equivalence classes.
2. **Rotation-Symmetric (RS) Cubic Bent Functions:**
   - **Gao, Zhang, Liu & Carlet (2012)** constructed infinite families of cubic RS bent functions, **Wang, Liu, Zhao & Lin (2015)** resolved the power-of-two case left open by Gao et al., and **Su & Tang (2015/2017)** constructed RS bent functions of arbitrary degrees via fixed-slope Maiorana–McFarland / generalized constructions. In fixed-slope constructions ($\lambda$ affine), $\deg(\tilde{f}) = \deg(f)$ identically (hence equal to $3$ on cubic members)!
   - **Novelty of the present theorem:** Our Main Theorem resolves two phenomena simultaneously within cubic RS bent functions:
     1. It provides an **explicit infinite family of cubic RS bent functions with rigorously proved unbounded dual algebraic degree**, growing as $\Omega(\sqrt{n})$ (verified up to $n = 1024$ with $\deg(\tilde{f}) \ge 17$).
     2. Surprisingly, it proves a **strict sublinear barrier** $\deg(\tilde{f}) = O(\sqrt{n})$ across the *entire* Jordan-flag affine family $\mathcal{A}_{\mathrm{Jordan}}(2^k)$, showing that strict Jordan-flag unitriangularity enforces a quadratic weighted-degree conservation law that caps $\deg(\tilde{f})$ far below the linear $\lfloor(n+6)/4\rfloor$ ceiling of general cubic bent functions (and strictly below it for every $n \ge 32$).
3. **Quantum Hidden-Shift Problem (Rötteler 2010):**
   - Rötteler's two-oracle circuit recovers any hidden shift $s \in \mathbb{F}_2^n$ with probability $1$ using a single query to $O_{f_s}$ and one call to $U_{\tilde{f}}$. (Note: Rötteler's exponential query separation—Theorem 9 of Rötteler 2010—holds in the black-box oracle model where the underlying bent permutation is random and oracle-accessed; for any *public* Maiorana–McFarland instance with efficiently computable inverse $\lambda^{-1}$ and efficiently evaluable $c$, $n + 1$ deterministic classical queries recover $s$ in polynomial time.) Our Jordan-basis architecture yields scalable, fully explicit, **ancilla-free, arity-$\le 3$, $O(n^3)$-gate** dual phase oracles $U_{\tilde{f}}$ even when $\deg(\tilde{f}) = \Theta(\sqrt{n})$.
4. **Open Question:**
   - Does *every* cubic RS bent function in $n = 2^k$ variables (including any potential functions in the $T \ne 0$ branch for $n \ge 32$) satisfy $\deg(\tilde{f}) = O(\sqrt{n})$, or can non-Jordan-flag cubic RS bent functions (e.g., outside $\mathcal{M}^{\#}$ for $n$ not a power of $2$, or $T \ne 0$ for $n \ge 32$) break the $O(\sqrt{n})$ barrier toward the linear Canteaut–Videau ceiling $\Theta(n)$?
