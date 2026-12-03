# Rigidez na Bandeira de Jordan e Classificação 100% Algébrica das Cúbicas RS Bent em $n = 2^k$

Data: 2026-12-02 · Verificadores zero-dependência (Python 3 puro):
- [verify_n16_pure_algebraic.py](verify_n16_pure_algebraic.py)
- [verify_jordan_formula_and_n32.py](verify_jordan_formula_and_n32.py)

---

## 1. Teorema Principal em $n = 16$ (`[PROVADO + VERIFICADO ALGEBRICAMENTE]`, 0 enumerações, 0 DFS)

Seja $n = 2m = 16$, com coordenadas $x = (s, s \oplus t)$ ($s, t \in \mathbb{F}_2^8$), diagonal $D = \{t = 0\}$, antidiagonal $A = \{t = \mathbf{1}\}$, e operador nilpotente $N = \mathrm{rot}_8 + I$ sobre $\mathbb{F}_2^8 \cong \mathbb{F}_2[x]/(x+1)^8$, com bandeira de Jordan completa $0 = V_0 \subset V_1 \subset \dots \subset V_8 = \mathbb{F}_2^8$, onde $V_r = \ker(N^r) = \mathrm{im}(N^{8-r})$.

Uma função booleana rotation-symmetric (RS) $f$ de grau algébrico $\le 3$ em $n = 16$ variáveis (espaço de dimensão $K = 45$) é **bent se e somente se**:
1. $T = 0$ (`7` equações lineares) e $\mathrm{anti} = 1$ (`1` equação linear), de modo que $f(s, s \oplus t) = \lambda(t) \cdot s + c(t)$ é **Maiorana–McFarland em relação a $D$**, constante em $A$ e igual à paridade em $D$ (provando a conjectura **P2** para todas as cúbicas em $n = 16$, em qualquer dimensão $d = \dim L_f$); e
2. A aplicação quadrática equivariante $\lambda : \mathbb{F}_2^8 \to \mathbb{F}_2^8$ é **estritamente unitriangular na bandeira de Jordan** (`12` equações lineares sobre $\mathbb{F}_2$):
   $$N^r\big(\lambda(t \oplus v) \oplus \lambda(t)\big) = 0 \;\; (\forall v \in V_r,\; r = 1,\dots,7), \qquad N^{r-1}\big(\lambda(t \oplus v_r) \oplus \lambda(t)\big) = \mathbf{1} \;\; (v_r \in V_r \setminus V_{r-1},\; r = 1,\dots,8).$$

**Corolário (Estrutura Afim Única):** O conjunto de **todas** as cúbicas RS bent em $n = 16$ é **um único subespaço afim** $\mathcal{A}_{\mathrm{Jordan}}(16) \subset \mathbb{F}_2^{45}$ de dimensão $45 - (1 + 7 + 12) = \mathbf{25}$ (contagem exata: $2^{25} = 33.554.432$ funções; $2^{23} = 8.388.608$ com $\mathrm{const} = \mathrm{lin} = 0$).

### Estrutura da prova 100% algébrica (`verify_n16_pure_algebraic.py`)

- **Parte 1 ($T \ne 0$ impossível nas 254 classes / 55 órbitas $\mathbb{Z}_{16}^\times$, `0` pontos enumerados):**
  - **Tier 1 (`224 / 254` classes):** $|K_a| \le 4 \implies$ contradição linear direta $1 = 0$ sobre $\mathbb{F}_2$.
  - **Tier 2 (`24 / 254` classes):** cancelamento complementar $(-1)^L + (-1)^{L+1} = 0$ em $a \in \{17, 51\} \implies$ soma identicamente constante $= 4$ ou $= 8 \ne 0$.
  - **Tier 3A (`4 / 254` classes, $T \in \{30, 77\}$):** em $a = 85$, duas formas lineares são forçadas por cancelamento complementar ($\equiv 16$) e pela identidade bent de 2 variáveis $16(1 + (-1)^u \pm (-1)^v \mp (-1)^{u \oplus v}) = \pm 32 \ne 0$; substituindo em $a = 17$, resta soma constante $= 8 \ne 0$.
  - **Tier 3B (`2 / 254` classes, $T = 83$):** mesmas 2 equações de $a = 85$ $\implies$ em $a = 17$, mais 2 equações lineares forçadas por cancelamento complementar ($\equiv 16$) $\implies$ em $a = 5$, resta soma constante $= 8 \ne 0$.
- **Parte 2 ($T = 0$, classificação e contagem exata $2^{25}$, `0` nós DFS):**
  - `anti = 0`: $\lambda(0) = \lambda(\mathbf{1}) = 0 \implies 0$ bijeções.
  - `anti = 1` (Necessidade): indução descendente na bandeira de Jordan ($k = 8, 7, 6, 5, 4, 3$):
    - $k = 8$ ($w = \text{0xff}$): termo antipodal $d = 4$ é nulo $\implies$ pelo lema do radical RS, $B = 0$ e $L(e_0) = 1$ (`+4` eqs) $\implies$ preserva $V_7$.
    - $k = 7$ ($w = \text{0x55}$): ANF exata $(p_0 \oplus 1) y_0 \oplus p_1 y_1(1 \oplus y_0) \oplus p_2(y_2(1 \oplus y_0 \oplus y_1) \oplus y_0 y_3)$ $\implies$ balanceamento força $p_2 = p_1 = p_0 = 0$ (`+3` eqs, total `7`) $\implies$ preserva $V_6$.
    - $k = 6, 5, 4, 3$ (`5` cosets explícitos): $B \equiv 0$ e único termo linear $L[0] y_0 \implies L[0] = 1$ (`+5` eqs, total `12`) $\implies$ preserva $V_5, \dots, V_1$.
  - `anti = 1` (Suficiência): unitriangularidade estrita verificada simbolicamente nas 8 camadas $V_r / V_{r-1}$ $\implies$ bijetividade automática.
- **Auditoria adversarial & Zero-Trust:**
  - Controle positivo em $n = 10$ preserva intactas as 3 classes não-MM (`96` bent).
  - Tabela-verdade completa de $2^{16}$: `0/20` discrepâncias de autocorrelação + `5/5` amostras aleatórias do subespaço afim de dimensão 25 passam em FWHT bent + constante em $A$ + paridade em $D$.

---

## 2. Extensão para $n = 32$ e Fórmula Fechada até $n = 256$ (`verify_jordan_formula_and_n32.py`)

### Fechamento exato do ramo $T = 0$ em $n = 32$ (`[VERIFICADO ALGEBRICAMENTE]`)

Em $n = 32$ ($m = 16$, $\dim(\ker_{T=0}) = 135$), a indução descendente na bandeira de Jordan fecha **45 / 45** equações lineares em `1,28 s`, provando que **todas as cúbicas RS bent com $T = 0$ (MM rel. $D$) em $n = 32$ formam um único subespaço afim de dimensão 92 ($2^{92}$ funções)**. Verificação Zero-Trust em todos os `65.536` pontos de $\mathbb{F}_2^{16}$: `5/5` amostras aleatórias dentro do subespaço são bijetivas (`65536/65536`), e `5/5` perturbações de 1 bit fora das 45 equações deixam de ser bijetivas. (O ramo $T \ne 0$ em $n = 32$, com $\dim T = 35$, permanece `[ABERTO]`.)

### Fórmula fechada com números de Jacobsthal ($n = 2^k$, $m = 2^{k-1}$)

Para $n \in \{4, 8, 16, 32, 64, 128, 256\}$ (`7/7` conferidos exatamente):
- $K = 2 + m + \frac{(2m-1)(m-1)}{3}$, $\quad \dim T = \frac{(m-1)(m-2)}{6}$, $\quad \mathrm{free\_ct} = \frac{m^2+2}{6}$
- Número de Jacobsthal: $J(k - 1) = \frac{m + (-1)^k}{3}$ (`1, 1, 3, 5, 11, 21, 43`)
- $\mathrm{unit\_eqs} = \frac{m^2 + m - 1 + (-1)^k}{6}$, $\quad \mathrm{tri\_eqs} = \mathrm{unit\_eqs} - J(k - 1)$
- **Dimensão total do subespaço afim unitriangular de Jordan $\mathcal{A}_{\mathrm{Jordan}}(n)$:**
  $$\dim \mathcal{A}_{\mathrm{Jordan}}(2^k) = \frac{2m^2 + 2m + 7 - (-1)^k}{6} = \frac{n^2 + 2n + 14 - 2(-1)^k}{12}$$

| $k$ | $n = 2^k$ | $K$ | $\dim T$ | `tri_eqs` | `unit_eqs` | $J(k-1)$ | $\dim \mathcal{A}_{\mathrm{Jordan}}(n)$ |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | 4 | 5 | 0 | 0 | 1 | 1 | **3** |
| 3 | 8 | 13 | 1 | 2 | 3 | 1 | **8** |
| 4 | 16 | 45 | 7 | 9 | 12 | 3 | **25** |
| 5 | 32 | 173 | 35 | 40 | 45 | 5 | **92** |
| 6 | 64 | 685 | 155 | 165 | 176 | 11 | **353** |
| 7 | 128 | 2.733 | 651 | 672 | 693 | 21 | **1.388** |
| 8 | 256 | 10.925 | 2.667 | 2.709 | 2.752 | 43 | **5.505** |

## 3. Derivação Algébrica da Fórmula de Jacobsthal (Base de Leibniz–Jordan e Série de Hilbert)

No anel $R = \mathbb{F}_2[x]/(x^m - 1) \cong \mathbb{F}_2[u]/(u^m)$ ($u = x + 1$, $N = \text{mult. por } u$, $V_r = \ker(N^r) = (u^{m-r})$):

1. **`[PROVADO À MÃO]` Caracterização intrínseca de $\lambda$:** O espaço afim das aplicações $\lambda : R \to R$ oriundas de cúbicas RS com $T = 0, \mathrm{anti} = 1$ coincide exatamente com as aplicações quadráticas $\mathrm{rot}_m$-equivariantes satisfazendo $\lambda(0) = \mathbf{1}$ e as equações de soma nula por órbita de $t_{m-1}\lambda(t)_{m-1}$ — isto é, $\lambda(t) \cdot t \equiv 0$ **mais** o vínculo da órbita curta antipodal $d = m/2$ ($\alpha_{m/2} + \beta_{0,m/2} = 0$, pois fora do setor unitriangular $\lambda(t) = \mathbf{1} + t + S^{m/2}t$ satisfaz $\lambda(t)\cdot t = 0$ sem levantamento RS; dentro do setor unitriangular, a equação $d = m/2$ torna-se automaticamente redundante pelo Teorema de Lucas). Dimensão exata: $R_\lambda = \frac{2m^2 + 3m - 8}{6}$.
2. **`[PROVADO À MÃO]` Base de Leibniz–Jordan:** Os $\binom{m}{2}$ operadores $E_{a,b}(t) := N^a(t) \odot N^b(t)$ ($0 \le a < b < m$) formam uma base de todas as aplicações quadráticas homogêneas equivariantes. Pela regra de Leibniz discreta ($V_p \odot V_q \subseteq V_{p+q-1}$), o subespaço triangular na bandeira de Jordan é exatamente $\mathrm{span}\{E_{a,b} : a + b \ge m - 1\}$ (dimensão $\frac{m^2}{4}$), e o estritamente triangular é $\mathrm{span}\{E_{a,b} : a + b \ge m\}$ (dimensão $\frac{m(m-2)}{4}$).
3. **`[PROVADO À MÃO]` Desacoplamento linear/cúbico:** Os operadores lineares estritamente triangulares $\{N^j : 1 \le j \le m - 1\}$ mapeiam sobrejetivamente nos $m/2$ constrangimentos independentes de grau $\le 2$, deixando $\frac{m}{2} - 1$ parâmetros lineares livres e reduzindo a dimensão exata ao posto $\mathrm{rk}(Q_{\mathrm{stri}, d_3})$ das formas cúbicas $\Phi(0, a, b) = \mathbf{1} \cdot (t \odot N^a(t) \odot N^b(t))$ ($a + b \ge m$) no espaço $\mathcal{C}_3$ de 3-formas RS ($\dim \mathcal{C}_3 = \frac{(m-1)(m-2)}{6}$).
4. **`[PROVADO À MÃO — DUAS DEMONSTRAÇÕES INDEPENDENTES]` Série de Hilbert completa e número de Jacobsthal:** Ver prova completa em [THEOREM_INFINITE_PROOF.md](THEOREM_INFINITE_PROOF.md) (via Teorema de Dickson + Dualidade de Frobenius em $B_m$, ou equivalentemente pelo automorfismo $u_i \mapsto u_i + e_2 + e_3$ em $\Lambda^3(R)$ levando $e_1 \mapsto e_1 + e_2 + e_3$). A série de Hilbert completa do quociente cúbico é:
   $$H_m(q) = \frac{q^3(1 - q^{m-1})(1 - q^{m-2})}{(1 - q^2)(1 - q^3)},$$
   palindrômica em torno de $s = m - 1$ com $H_m(1) = \frac{(m-1)(m-2)}{6} = \dim \mathcal{C}_3$ e coeficiente central $[q^{m-1}] H_m(q) = \frac{m - 2(-1)^k}{6} = J(k - 2)$. Logo $\mathrm{rk}(Q_{\mathrm{stri}, d_3}) = \frac{\dim \mathcal{C}_3 - J(k-2)}{2} = \frac{m^2 - 4m + 2 + 2(-1)^k}{12}$, resultando diretamente em:
   $$\dim \mathcal{A}_{\mathrm{Jordan}}(2^k) = \left(\frac{m}{2} - 1\right) + \frac{m(m-2)}{4} - \mathrm{rk}(Q_{\mathrm{stri}, d_3}) + \frac{m^2+2}{6} + 2 = \frac{n^2 + 2n + 14 - 2(-1)^k}{12}.$$

## 4. Formalização Completa em Lean 4 (`[VERIFICADO NO KERNEL — ZERO SORRY, ZERO LACUNAS]`)

O diretório [lean/](lean/) contém uma formalização autossuficiente em **Lean `v4.19.0`** (zero dependências de Mathlib, zero `sorry`, zero `native_decide` / `Lean.ofReduceBool`), compilada e auditada em máquina limpa (log integral em [lean/LEAN_AUDIT_LOG.txt](lean/LEAN_AUDIT_LOG.txt)), formalizando **de ponta a ponta tanto o Teorema 3.2(1) quanto o Teorema 3.2(2)** sobre funções booleanas reais em $\mathbb{F}_2^{2^k}$ para todo $k \ge 2$:

- **10 módulos e 44 teoremas principais verificados pelo kernel**, cobrindo:
  - `JordanFlag/Basic.lean` & `JordanFlag/Bentness.lean`: $N^{2^r} = 0$, Regra de Leibniz discreta, triangularidade estrita de $E_{a,b}$, injetividade/bijetividade unitriangular, ortogonalidade de caracteres, teorema geral Maiorana–McFarland bent e constância antidiagonal ($\lambda(\mathbf{1}) = 0$).
  - `JordanFlag/DimensionFormula.lean` & `JordanFlag/DicksonTransfer.lean`: redundância de Lucas, série de Hilbert $\Delta(s) = \mathrm{count23}(s-3)$, coeficiente central Jacobsthal $\Delta(m-1) = J(k-2)$, montagem fechada de $\dim \mathcal{A}_{\mathrm{Jordan}}(2^k)$, gap $J(k-1)$, limiar $> 2\,d_{\mathrm{fix}}(2^k) \iff k \ge 5$, identidades de Dickson e automorfismo em característica 2.
  - `JordanFlag/F2LinAlg.lean`, `JordanFlag/LeibnizBasis.lean`, `JordanFlag/DicksonHom.lean`, `JordanFlag/FrobeniusSqueeze.lean`: álgebra linear sobre $\mathbb{F}_2$ (posto-nulidade, adjunto, cobordo cíclico), Teorema de Lucas mod 2 e Lema 3.4 completo na base de Leibniz–Jordan, Teorema dos Invariantes de Dickson graduado sobre $\mathbb{F}_2[u,v]$, e dualidade de Frobenius $\tau_0$ / Proposição 3.7 completa (`frobenius_squeeze_alt_Im_card`).
  - `JordanFlag/RSCoboundary.lean` & `JordanFlag/Theorem32.lean`: injetividade da avaliação ANF de grau $\le 3$ e de `mmFunc`, Lema 2.1 completo (`rs_coboundary_iff_and_card`), Lema 3.5 completo (`short_orbit_redundant_and_linear_surj`), posto cúbico em $Q_{\mathrm{stri}}$ (`quad_admissible_card`), e **`theorem_3_2_complete`** provando simetria de rotação, bentness, constância na antidiagonal, paridade na diagonal, distinção em nível de função e cardinalidade exata $|\mathcal{A}_{\mathrm{Jordan}}(2^k)| = 2^{(n^2 + 2n + 14 - 2(-1)^k)/12}$ para todo $k \ge 2$.
- **Auditoria de axiomas (`JordanFlag/Audit.lean`):** 44/44 teoremas verificados — 10 sem nenhum axioma e 34 usando exclusivamente axiomas padrão do Lean (`propext`, `Quot.sound`, `Classical.choice`).

## 5. Reprodução

```powershell
python verify_n16_pure_algebraic.py
python verify_jordan_formula_and_n32.py
cd lean && lake build && lake env lean JordanFlag/Audit.lean
```
