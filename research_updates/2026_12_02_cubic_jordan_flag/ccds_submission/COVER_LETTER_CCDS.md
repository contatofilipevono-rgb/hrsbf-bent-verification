# Cover Letter — *Cryptography and Communications* (Springer Nature)

**To:** Prof. Claude Carlet, Editor-in-Chief, and the Editorial Board of *Cryptography and Communications: Discrete Structures, Boolean Functions and Sequences*

**Manuscript Title:** *Affine Families of Rotation-Symmetric Bent Functions via Jordan Flags: Exact Dimensions and Dual Degrees*

**Authors:** Filipe Martins Vono$^{1}$, André Oliveira Naufel de Toledo$^{1}$, and Valéria Gonzaga Santos$^{2}$
- $^{1}$ Centro Universitário de Belo Horizonte (UniBH), Belo Horizonte, Brazil
- $^{2}$ American Global Tech University (AGTU)
- **Corresponding Author:** Filipe Martins Vono (`contatofilipevono@gmail.com`, ORCID: `0009-0009-4994-8533`)

---

Dear Prof. Carlet and Editors,

We are pleased to submit our manuscript entitled **"Affine Families of Rotation-Symmetric Bent Functions via Jordan Flags: Exact Dimensions and Dual Degrees"** for consideration for publication in *Cryptography and Communications: Discrete Structures, Boolean Functions and Sequences*.

Rotation-symmetric (RS) bent Boolean functions sit at the core of symmetric cryptography and discrete structures, yet beyond small dimensions ($n \le 12$) both their global affine structure and the algebraic degree of their Walsh duals have remained largely open even in degree at most three. In this paper, we uncover an algebraic Jordan-flag rigidity phenomenon specific to power-of-two dimensions $n = 2^k$ ($k \ge 2$) and establish two main structural theorems:

1. **Exact affine dimension (Theorem 3.2):** Passing to diagonal--antidiagonal coordinates $x = (s, s \oplus t)$ ($m = n/2 = 2^{k-1}$), we define the strictly Jordan-flag unitriangular Maiorana--McFarland family $\mathcal{A}_{\mathrm{Jordan}}(2^k)$ and prove purely algebraically for all $k \ge 2$ that it forms a single affine space of RS bent functions of degree at most three with exact dimension
   $$\dim_{\mathbb{F}_2} \mathcal{A}_{\mathrm{Jordan}}(2^k) = \frac{n^2 + 2n + 14 - 2(-1)^k}{12}.$$
   The proof introduces a Leibniz--Jordan basis, resolves short-orbit redundancy via Lucas's theorem, and determines the exact cubic coboundary rank via $\mathrm{GL}_2(\mathbb{F}_2)$ Dickson invariants and $S_3$-invariant Frobenius duality, revealing the Jacobsthal numbers $J(k-2)$ as the central Hilbert-series coefficient. Unlike fixed-slope constructions, the Maiorana--McFarland permutation $\lambda$ itself varies over a quadratic-dimensional affine space, more than doubling the affine dimension for every $n \ge 32$. Moreover, all bentness, rotation-symmetry, antipodal, injectivity, and exact cardinality statements of Theorem 3.2 have been formally machine-checked in Lean 4.19.0 (zero Mathlib dependencies, zero `sorry`, zero `native_decide`, with public GitHub Actions CI).

2. **Exact $\Theta(\sqrt{n})$ Walsh dual algebraic degree scaling (Theorem 4.2):** Using a Jordan-basis Hadamard-product identity $u^A \odot u^B = u^{A \,\&\, B}$ and a sharpened Dickson--coboundary weighted-degree bound $\mathrm{wdeg}(c) \le 2m + 1$, we prove the universal upper bound $\deg(\tilde{f}) \le \lfloor(\sqrt{8n+9}-1)/2\rfloor$ for all $f \in \mathcal{A}_{\mathrm{Jordan}}(2^k)$ (strictly below the general Walsh-divisibility linear ceiling $\lfloor(m+3)/2\rfloor$ for every $n \ge 32$), and construct an explicit infinite family $f_{m,h} \in \mathcal{A}_{\mathrm{Jordan}}(2^k)$ achieving $\deg(\tilde{f}_{m,h}) \ge \frac{1}{2}\sqrt{n}$ for all $k \ge 4$. Together with verified witnesses, this closes the exact finite maxima $\max \deg(\tilde{f}) = 5$ at $n = 16$ and $\max \deg(\tilde{f}) = 7$ at $n = 32$ and refutes closure under Walsh duality for all $n \ge 16$.

Complementing these infinite theorems, we establish complete algebraic classification for $n \in \{4, 8, 16\}$ and for the $T=0$ sector of $n = 32$, show that every $f \in \mathcal{A}_{\mathrm{Jordan}}(2^k)$ admits an ancilla-free, arity-$\le 3$, $O(n^3)$-gate reversible dual phase oracle for Rötteler's hidden-shift circuit despite $\Theta(\sqrt{n})$ dual degree, and prove an odd-degree ($D = 2r+1$) variable-permutation extension whose exact coboundary rank collapses to $p_{\le D}(m - 2 - \binom{D}{2})$.

We confirm that this manuscript is original, has not been published elsewhere, and is not under consideration by any other journal. A preprint version has been submitted to the IACR Cryptology ePrint Archive (submission ID `xxxx/113827`, pending final archive number), in accordance with Springer Nature's preprint policy. All authors have read and approved the manuscript and declare no competing interests. All Lean 4 formalization files and zero-dependency Python verification scripts are publicly available at `https://github.com/contatofilipevono-rgb/hrsbf-bent-verification`.

Thank you for your time and consideration.

Sincerely,

Filipe Martins Vono (on behalf of all authors)
Corresponding Author — `contatofilipevono@gmail.com`

---

## Suggested Reviewers (Optional Portal Field — Zero Conflict of Interest)

1. **Prof. Sihem Mesnager** — University of Paris VIII & Télécom Paris, France (`smesnager@univ-paris8.fr`)
   *Expertise:* Bent functions, Walsh duals, Maiorana--McFarland class, rotation-symmetric Boolean functions.
2. **Prof. Pantelimon Stănică** — Naval Postgraduate School, Monterey, CA, USA (`pstanica@nps.edu`)
   *Expertise:* Rotation-symmetric Boolean and bent functions, algebraic degree, cryptographic properties.
3. **Prof. Enes Pašalić** — University of Primorska (FAMNIT), Koper, Slovenia (`enes.pasalic6@gmail.com`)
   *Expertise:* Rotation-symmetric bent functions, completed Maiorana--McFarland class $\mathcal{M}^\#$, algebraic classifications.
4. **Prof. Anne Canteaut** — Inria Paris, France (`anne.canteaut@inria.fr`)
   *Expertise:* Algebraic degree of Boolean functions, Walsh-spectrum divisibility, degree of compositions and inverses.
5. **Prof. Christina Boura** — IRIF, Université Paris Cité, France (`christina.boura@irif.fr`)
   *Expertise:* Algebraic degree bounds for compositions $G \circ F$ and permutations over $\mathbb{F}_2^m$.
