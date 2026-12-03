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

## 3. Reprodução

```powershell
python verify_n16_pure_algebraic.py
python verify_jordan_formula_and_n32.py
```
