# Teorema Infinito: Família Afim de Jordan de Funções RS Bent de Grau $\le 3$ em Todo $n = 2^k$

Data: 2026-12-02 · Status: **`[PROVADO 100% À MÃO PARA TODO k >= 2]`**

---

## Enunciado Principal

Seja $n = 2^k$ ($k \ge 2$), $m = n/2 = 2^{k-1}$, e considere coordenadas $x = (s, s \oplus t)$ com $s, t \in \mathbb{F}_2^m$, diagonal $D = \{t = 0\}$ e antidiagonal $A = \{t = \mathbf{1}\}$. Identifique $\mathbb{F}_2^m \cong R := \mathbb{F}_2[x]/(x^m - 1) = \mathbb{F}_2[u]/(u^m)$ ($u = x + 1$), com operador nilpotente $N := \mathrm{rot}_m + I$ (multiplicação por $u$) e bandeira de Jordan completa $0 = V_0 \subset V_1 \subset \dots \subset V_m = \mathbb{F}_2^m$, onde $V_r = \ker(N^r) = (u^{m-r})$.

**Teorema (Família Afim de Jordan — Prova Completa para Todo $n = 2^k$).**
Para todo $k \ge 2$, seja $\mathcal{A}_{\mathrm{Jordan}}(2^k)$ o conjunto das funções booleanas rotation-symmetric (RS) $f : \mathbb{F}_2^n \to \mathbb{F}_2$ de grau algébrico **no máximo 3** que pertencem ao ramo $T = 0$ ($f(s, s \oplus t) = \lambda(t) \cdot s + c(t)$) com coeficiente antipodal $\mathrm{anti} = 1$ ($\lambda(0) = \mathbf{1}$) e cuja aplicação quadrática $\mathrm{rot}_m$-equivariante $\lambda : \mathbb{F}_2^m \to \mathbb{F}_2^m$ satisfaz a condição de unitriangularidade estrita:
$$\lambda(t \oplus h) \oplus \lambda(t) \oplus h \in V_{r-1} \qquad (\forall\, t \in \mathbb{F}_2^m,\; \forall\, h \in V_r,\; r = 1, \dots, m).$$
Então:
1. **Bentness e propriedades estruturais:** Toda função $f \in \mathcal{A}_{\mathrm{Jordan}}(2^k)$ é **bent** (de grau algébrico $\le 3$, Maiorana–McFarland em relação a $D$), constante na antidiagonal $A$, e satisfaz $f(x, x) = \mathrm{paridade}(x) \oplus f(0)$ em $D$ (igualdade literal à paridade quando $f(0) = 0$).
2. **Estrutura afim e dimensão exata:** $\mathcal{A}_{\mathrm{Jordan}}(2^k)$ é um **único subespaço afim** no espaço de dimensão $K = 2 + m + \frac{(2m-1)(m-1)}{3}$ das funções RS de grau $\le 3$, com dimensão exata:
   $$\dim \mathcal{A}_{\mathrm{Jordan}}(2^k) = \frac{2m^2 + 2m + 7 - (-1)^k}{6} = \frac{n^2 + 2n + 14 - 2(-1)^k}{12}.$$
   Em particular, $|\mathcal{A}_{\mathrm{Jordan}}(2^k)| = 2^{\dim \mathcal{A}_{\mathrm{Jordan}}(2^k)}$ (para $n = 4, 8, 16, 32, 64, 128, 256$: dimensões $3, 8, 25, 92, 353, 1388, 5505$).

**Comparação com construções de inclinação fixa:** A subfamília de inclinação fixa $q_{\mathrm{anti}} + c(t)$ (onde $\lambda$ é fixa e apenas $c(t)$ varia nas funções RS de grau $\le 3$ em $t$) tem dimensão $\frac{m^2+2}{6} + 2 = \frac{n^2 + 56}{24}$ (ex.: $13$ em $n=16$, $45$ em $n=32$, $2.733$ em $n = 256$). Em $\mathcal{A}_{\mathrm{Jordan}}(2^k)$, a própria permutação $\lambda$ varia em um subespaço afim de dimensão quadrática, **mais que dobrando a dimensão para todo $n \ge 32$** (ex.: $92$ vs. $45$ em $n = 32$; $5.505$ vs. $2.733$ em $n = 256$, um fator de $2^{2.772}$ funções bent a mais dentro de um único espaço afim).

---

## Demonstração Completa (6 Passos, 100% Algébrica)

### Passo 1 — Suficiência (Bentness para todo $k \ge 2$)
Para qualquer $h \in \mathbb{F}_2^m \setminus \{0\}$, escolha o menor $r \in \{1, \dots, m\}$ tal que $h \in V_r$ (logo $h \notin V_{r-1}$). Pela condição de unitriangularidade, para todo $t \in \mathbb{F}_2^m$,
$$\lambda(t \oplus h) \oplus \lambda(t) \equiv h \not\equiv 0 \pmod{V_{r-1}}.$$
Portanto $\lambda(t \oplus h) \ne \lambda(t)$, donde $\lambda : \mathbb{F}_2^m \to \mathbb{F}_2^m$ é injetiva, logo bijetiva. Como $f(s, s \oplus t) = \lambda(t) \cdot s + c(t)$ tem forma Maiorana–McFarland com permutação $\lambda$, $f$ é bent. Pela invariância rotacional de $f$, $\lambda(\mathbf{1}) = 0$ (logo $f|_A$ é constante), e $\lambda(0) = \mathbf{1}$ implica $f(s, s) = \mathrm{wt}(s) \oplus c(0) = \mathrm{paridade}(s) \oplus f(0)$. $\square$

---

### Passo 2 — Caracterização do Ramo $T = 0, \mathrm{anti} = 1$
A rotação de 1 bit $\rho$ em $\mathbb{F}_2^{2m}$ age em $(s, t)$ como $t' = \mathrm{rot}_m(t)$ e $s' = \mathrm{rot}_m(s) \oplus t_{m-1} e_0$. Logo $f(s, s \oplus t) = \lambda(t) \cdot s + c(t)$ é RS se e somente se $\lambda$ é $\mathrm{rot}_m$-equivariante ($\lambda(\mathrm{rot}_m(t)) = \mathrm{rot}_m(\lambda(t))$) e:
$$c(\mathrm{rot}_m(t)) \oplus c(t) = t_{m-1} \lambda(t)_{m-1}.$$
Escrevendo $\lambda(t)_0 = 1 \oplus \sum_{a=0}^{m-1} \alpha_a t_a \oplus \sum_{0 \le a < b < m} \beta_{a,b} t_a t_b$, esta equação de co-fronteira sobre polinômios de grau $\le 3$ em $t \in \mathbb{F}_2^m$ admite solução $c(t)$ se e somente se a soma sobre cada órbita de $\mathrm{rot}_m$ em grau $\le 3$ se anula:
- **Grau 1** (`1` órbita): $\alpha_0 = 1$;
- **Grau 2, órbitas longas** ($1 \le d < m/2$, tamanho $m$): $\alpha_d \oplus \alpha_{m-d} \oplus \beta_{0,d} \oplus \beta_{0,m-d} = 0$;
- **Grau 2, órbita curta** ($d = m/2$, tamanho $m/2$): $\alpha_{m/2} \oplus \beta_{0, m/2} = 0$;
- **Grau 3** ($\frac{(m-1)(m-2)}{6}$ órbitas livres, pois $\gcd(3, m) = 1$): $\beta_{a,b} \oplus \beta_{-a, b-a} \oplus \beta_{-b, a-b} = 0$ para cada representante $\{0, a, b\}$ (com índices tomados $\bmod m$ e ordenados).

Quando existem soluções $c(t)$, duas soluções diferem por um polinômio no núcleo de $I + \mathrm{rot}_m$, isto é, qualquer função RS em $t \in \mathbb{F}_2^m$ de grau $\le 3$, cujo espaço tem dimensão exata:
$$\dim \{c \text{ RS em } t,\; \deg c \le 3\} = \underbrace{1}_{\text{const}} + \underbrace{1}_{\mathrm{wt}(t) = \text{lin}} + \underbrace{\frac{m}{2}}_{\text{deg } 2} + \underbrace{\frac{(m-1)(m-2)}{6}}_{\text{deg } 3} = \frac{m^2 + 2}{6} + 2.$$

---

### Passo 3 — Base de Leibniz–Jordan para Aplicações Estritamente Unitriangulares
Defina $\eta(t) := \lambda(t) \oplus (\mathbf{1} \oplus t)$. Como $\eta(0) = 0$ e $\eta$ é $\mathrm{rot}_m$-equivariante de grau $\le 2$, escreve-se como $\eta(t) = L(t) \oplus Q(t)$, onde $L : R \to R$ é circulante (linear $\mathrm{rot}_m$-equivariante) **arbitrário** e $Q$ é homogênea de grau 2. A condição de unitriangularidade equivale a $D_h \eta(t) \in V_{r-1}$ para todo $h \in V_r$ e todo $t \in \mathbb{F}_2^m$ ($r = 1, \dots, m$).

Considere os $\binom{m}{2}$ operadores $\mathrm{rot}_m$-equivariantes:
$$E_{a,b}(t) := N^a(t) \odot N^b(t) \qquad (0 \le a < b < m),$$
onde $\odot$ denota o produto coordenada a coordenada (Hadamard).

- **Base:** Como $E_{a,b}(t)_0 = (N^a t)_0 (N^b t)_0$ e os funcionais linha $r_a(t) := (N^a t)_0$ ($0 \le a < m$) formam uma base de $(\mathbb{F}_2^m)^*$, as partes homogêneas quadráticas de $E_{a,b}(t)_0$ correspondem à base $\{r_a \wedge r_b : 0 \le a < b < m\}$ de $\Lambda^2((\mathbb{F}_2^m)^*)$. Logo todo $\eta$ escreve-se de forma única como
  $$\eta(t) = \widetilde{L}(t) \oplus \sum_{0 \le a < b < m} c_{a,b}\, E_{a,b}(t)$$
  com $\widetilde{L} : R \to R$ circulante arbitrário.
- **Regra de Leibniz discreta (Suficiência):** Para $x \in V_p$ e $y \in V_q$, $N(x \odot y) = N(x)\odot y \oplus x\odot N(y) \oplus N(x)\odot N(y)$; por indução em $p + q$, $V_p \odot V_q \subseteq V_{p+q-1}$. Logo, para $h \in V_r$, cada termo de $D_h E_{a,b}(t) = N^a(h)\odot N^b(t) \oplus N^a(t)\odot N^b(h) \oplus N^a(h)\odot N^b(h)$ pertence a $V_{r + m - 1 - (a+b)}$. Se $a + b \ge m$, então $D_h E_{a,b}(t) \in V_{r-1}$ para todo $r$ e todo $t$.
- **Necessidade (via polarização, sem circularidade):** Como $D_h \eta(t) \in V_{r-1}$ para todo $t$, sua polarização
  $$P_h \eta(t) := D_h \eta(t) \oplus D_h \eta(0) = \sum_{0 \le a < b < m} c_{a,b}\big(N^a(h)\odot N^b(t) \oplus N^a(t)\odot N^b(h)\big)$$
  também pertence a $V_{r-1}$, eliminando automaticamente $\widetilde{L}$ e os termos independentes de $t$. Proceda por indução em $a = 0, 1, \dots, m - 2$, assumindo $c_{a', b'} = 0$ para todo $a' < a$ com $a' + b' < m$. Escolha $h \in V_{a+1} \setminus V_a$ com $N^a(h) = \mathbf{1}$ e $N^{a+1}(h) = 0$. Então:
  - para $a' > a$, $N^{a'}(h) = N^{b'}(h) = 0 \implies P_h E_{a',b'}(t) = 0$;
  - para $a' < a$, $a' + b' \ge m \implies P_h E_{a',b'}(t) \in V_a$;
  - para $a' = a$, $N^b(h) = 0$ ($b > a$) $\implies P_h E_{a,b}(t) = \mathbf{1} \odot N^b(t) = N^b(t)$.
  Logo $P_h \eta(t) \in V_a = \ker(N^a)$ equivale a $\sum_{b > a} c_{a,b} N^{a+b}(t) = 0$ para todo $t$. Pela independência linear de $\{N^j : 0 \le j < m\}$, segue $c_{a,b} = 0$ sempre que $a + b < m$.
- **Restrição sobre $\widetilde{L}$:** Retirando agora a soma dos termos permitidos $E_{a,b}$ ($a + b \ge m$), que já satisfazem $D_h E_{a,b}(t) \in V_{r-1}$ pela suficiência acima, a condição de Jordan reduz-se a $\widetilde{L}(h) = D_h \widetilde{L}(t) \in V_{r-1}$ para todo $h \in V_r$, isto é, $\widetilde{L} \in uR = \mathrm{span}\{N^j : 1 \le j \le m - 1\}$ (dimensão $m - 1$).

**Conclusão do Passo 3:** Sem impor as equações de RS, o espaço afim de mapas $\lambda$ estritamente unitriangulares é exatamente:
$$\lambda(t) = \mathbf{1} \oplus t \oplus L_{\mathrm{stri}}(t) \oplus \sum_{\substack{0 < a < b < m \\ a + b \ge m}} c_{a,b}\, E_{a,b}(t),$$
com $L_{\mathrm{stri}} \in uR$ ($\dim L_{\mathrm{stri}} = m - 1$) e $\dim Q_{\mathrm{stri}} = |\{(a,b) : 0 < a < b < m,\; a + b \ge m\}| = \frac{m(m-2)}{4}$.

---

### Passo 4 — Redundância da Órbita Curta $d = m/2$ e Sobrejetividade de $L_{\mathrm{stri}}$
No espaço $\mathbf{1} \oplus t \oplus L_{\mathrm{stri}} \oplus Q_{\mathrm{stri}}$:
1. **A equação $d = m/2$ é soma das outras $m/2$ equações de grau $\le 2$:** A soma XOR de todas as $\frac{m}{2} + 1$ equações de grau $\le 2$ sobre um desvio $(\alpha, \beta)$ (relativo à base $\mathbf{1} \oplus t$, que já satisfaz todas com $\alpha_0 = 1$ e demais zeros) vale $\sum_{i=0}^{m-1} \alpha_i \oplus \sum_{d=1}^{m-1} \beta_{0,d}$.
   - Para $L_{\mathrm{stri}} = N^j$ ($j \ge 1$): $\beta = 0$ e $\sum_i \alpha_i = N^j(\mathbf{1})_0 = 0$.
   - Para $E_{a,b}$ com $a + b \ge m$ ($1 \le a < b < m$): escrevendo $A_i = (r_a)_i = \binom{a}{i} \bmod 2$ e $B_i = \binom{b}{i} \bmod 2$ (a menos de inversão de índices), temos $A_0 = B_0 = 1$ e $\sum_i A_i = \sum_i B_i = 0$ (pois $a, b \ge 1$). Logo $\sum_{d=1}^{m-1} \beta_{0,d} = \sum_{d=1}^{m-1} (A_0 B_d \oplus B_0 A_d) = 1 \oplus 1 = 0$. Já $\sum_{i=0}^{m-1} \alpha_i = \sum_{i=0}^{m-1} A_i B_i = |\{i : i \preceq a \text{ e } i \preceq b\}| = 2^{\mathrm{wt}(a \mathbin{\&} b)}$ (pelo teorema de Lucas). Como $a + b \ge m = 2^{k-1}$ com $0 < a < b < m$, necessariamente $(a \mathbin{\&} b) \ne 0$, logo $2^{\mathrm{wt}(a \mathbin{\&} b)} \equiv 0 \pmod 2$.
2. **Sobrejetividade de $L_{\mathrm{stri}}$ sobre os $m/2$ vínculos independentes de grau $\le 2$:** Dado qualquer alvo $(s_0, s_1, \dots, s_{m/2-1}) \in \mathbb{F}_2^{m/2}$, escolha $p(x) = \sum_{i=0}^{m-1} \alpha_i x^i \in R$ pondo $\alpha_0 = s_0$, $\alpha_d = s_d$ e $\alpha_{m-d} = 0$ ($1 \le d < m/2$), e $\alpha_{m/2} = s_0 \oplus \bigoplus_{d=1}^{m/2-1} s_d$. Então $p(1) = \sum \alpha_i = 0$, logo $p(x) \in L_{\mathrm{stri}}$, e sua imagem nos $m/2$ vínculos $(\alpha_0, \alpha_1 \oplus \alpha_{m-1}, \dots, \alpha_{m/2-1} \oplus \alpha_{m/2+1})$ é exatamente $(s_0, s_1, \dots, s_{m/2-1})$.

Logo, fixado qualquer $Q \in Q_{\mathrm{stri}}$ que satisfaça os vínculos de **grau 3**, os vínculos de grau $\le 2$ têm sempre um espaço afim de soluções $L_{\mathrm{stri}}$ de dimensão exatamente $(m - 1) - \frac{m}{2} = \frac{m}{2} - 1$.

---

### Passo 5 — Posto Exato dos Vínculos de Grau 3 via Dickson e Dualidade de Frobenius
Considere a álgebra comutativa $B_m := \mathbb{F}_2[X_1, X_2]/(X_1^m - 1, X_2^m - 1)$ (dimensão $m^2$), com a ação de $S_3$ permutando $(X_1, X_2, X_3)$, onde $X_3 := X_1^{-1} X_2^{-1}$. Seja $\mathrm{Alt} : B_m \to B_m$, $\mathrm{Alt}(f) = \sum_{\pi \in S_3} \pi(f)$.

1. **Identificação do mapa cúbico $\Phi$:** Na base de grupo $X_1^i X_2^j$, as órbitas livres de $S_3$ (triplas $\{0, i, j\}$ com $0, i, j$ distintos $\bmod m$; todas livres pois $3 \nmid m$) têm tamanho $6$, donde $\dim \mathrm{im}(\mathrm{Alt}) = \frac{(m-1)(m-2)}{6}$. Na mudança de variáveis $u_1 = 1 + X_1$, $u_2 = 1 + X_2$, temos $B_m \cong \mathbb{F}_2[u_1, u_2]/(u_1^m, u_2^m)$ e a imagem da condição de grau 3 sobre $E_{a,b}$ coincide exatamente com $\mathrm{Alt}(u_1^a u_2^b)$. Como $\mathrm{Alt}(u_1^a u_2^a) = 0$ em característica 2 e $a = 0 \implies a + b < m$, o espaço imagem dos vínculos de grau 3 sobre $Q_{\mathrm{stri}}$ é exatamente $\mathrm{Alt}(I_m)$, onde $I_s := \mathrm{span}\{u_1^a u_2^b : a + b \ge s\}$.
2. **Filtração $S_3$-estável e dualidade de Frobenius:** Como $u_3 := 1 + X_3 = \frac{u_1 + u_2 + u_1 u_2}{(1+u_1)(1+u_2)} \equiv u_1 + u_2 \pmod{I_2}$, cada ideal $I_s$ é $S_3$-estável. Considere o funcional linear $\tau_0 : B_m \to \mathbb{F}_2$ que extrai o coeficiente da identidade $X_1^0 X_2^0$ na base de grupo $\{X_1^i X_2^j\}$. Como $S_3$ permuta o grupo fixando a identidade $(0,0)$, $\tau_0$ é **$S_3$-invariante**. O emparelhamento $\langle f, g \rangle := \tau_0(fg)$ é não-degenerado (cada monômio $X_1^i X_2^j$ emparelha com seu inverso $X_1^{-i} X_2^{-j}$). Como $I_s I_{2m-1-s} \subseteq I_{2m-1} = 0$ e $\dim I_s + \dim I_{2m-1-s} = m^2$, segue exatamente $I_s^\perp = I_{2m-1-s}$. Sendo $\mathrm{Alt}$ auto-adjunto sob $\langle \cdot, \cdot \rangle$:
   $$\mathrm{Alt}(I_s)^\perp = \mathrm{Alt}^{-1}(I_{2m-1-s}) \implies \dim \mathrm{Alt}(I_s) + \dim\big(\mathrm{im}(\mathrm{Alt}) \cap I_{2m-1-s}\big) = \dim \mathrm{im}(\mathrm{Alt}).$$
3. **Graduado associado e Teorema de Dickson:** No graduado associado $\mathrm{gr}(B_m) = Q_m := \mathbb{F}_2[u, v]/(u^m, v^m)$ com $u_3 = u + v$, o grupo $S_3 \cong GL_2(\mathbb{F}_2)$ age linearmente em $(u, v)$ (preservando $(u^m, v^m)$ pois $(u+v)^m = u^m + v^m$). Pelo Teorema de Dickson, o anel de invariantes de $GL_2(\mathbb{F}_2)$ em $\mathbb{F}_2[u, v]$ é $\mathbb{F}_2[c_{2,1}, c_{2,0}]$ com $c_{2,1} = u^2 + uv + v^2$ (grau 2) e $c_{2,0} = uv(u+v)$ (grau 3). Como $\mathrm{Tr}_{GL_2(\mathbb{F}_2)}(f)$ se anula sempre que $u = 0$, $v = 0$ ou $u = v$, e $\mathrm{Tr}(uv^2) = c_{2,0}$, a imagem do operador de transferência em $\mathbb{F}_2[u, v]$ é exatamente $c_{2,0}\mathbb{F}_2[c_{2,1}, c_{2,0}]$, de série de Hilbert $\sum_{s \ge 0} \Delta(s) q^s = \frac{q^3}{(1-q^2)(1-q^3)}$. Como $(u^m, v^m)$ é nulo em graus $s \le m - 1$:
   $$\dim \mathrm{im}\big(\mathrm{gr}_s(\mathrm{Alt})\big) = \Delta(s) \qquad (0 \le s \le m - 1).$$
   Como $\mathrm{gr}(\mathrm{Alt})$ é auto-adjunto na dualidade graduada de $Q_m$ ($s \leftrightarrow 2m - 2 - s$), o posto de um operador linear iguala o do seu adjunto, donde $\dim \mathrm{im}(\mathrm{gr}_{2m-2-s}(\mathrm{Alt})) = \Delta(s)$ para $0 \le s \le m - 2$.
4. **Estritidade e cálculo exato do posto:** De $\frac{1 - q^6}{(1-q^2)(1-q^3)} = 1 + q^2 + q^3 + q^4 + q^5 + \sum_{j \ge 6} q^j$ segue $\Delta(s + 6) = \Delta(s) + 1$ para todo $s \ge 3$, com blocos de 6 valores $(q+1, q, q+1, q+1, q+1, q+1)$ (soma $6q+5$) para $s \in [6q+3, 6q+8]$.
   - Se $k$ é par ($m = 6q + 2$): $\Delta(m-1) = q = \frac{m-2}{6}$ e $\sum_{s=0}^{m-2}\Delta(s) = 3q^2$; logo $2(3q^2) + q = \frac{(6q+1)(6q)}{6} = \frac{(m-1)(m-2)}{6}$.
   - Se $k$ é ímpar ($m = 6q + 4$): $\Delta(m-1) = q + 1 = \frac{m+2}{6}$ e $\sum_{s=0}^{m-2}\Delta(s) = 3q^2 + 2q$; logo $2(3q^2 + 2q) + (q+1) = \frac{(6q+3)(6q+2)}{6} = \frac{(m-1)(m-2)}{6}$.

   Em ambos os casos, $\sum_{s=0}^{2m-2} \dim \mathrm{im}(\mathrm{gr}_s(\mathrm{Alt})) = \frac{(m-1)(m-2)}{6} = \dim \mathrm{im}(\mathrm{Alt})$. Como $\dim \mathrm{im}(\mathrm{gr}_s(\mathrm{Alt})) \le \dim\frac{\mathrm{im}(\mathrm{Alt}) \cap I_s}{\mathrm{im}(\mathrm{Alt}) \cap I_{s+1}}$ para todo $s$, toda desigualdade é uma igualdade, donde $\mathrm{Alt}(I_s) = \mathrm{im}(\mathrm{Alt}) \cap I_s$ para todo $s$. Tomando $s = m$ na identidade de dualidade de Frobenius:
   $$\mathrm{rk}(\Phi) = \dim \mathrm{Alt}(I_m) = \frac{\frac{(m-1)(m-2)}{6} - \Delta(m-1)}{2} = \frac{m^2 - 4m + 2 + 2(-1)^k}{12},$$
   onde $\Delta(m-1) = \frac{m - 2(-1)^k}{6} = J(k-2)$ é o número de Jacobsthal.

---

### Passo 6 — Soma Final da Dimensão
Somando as contribuições exatas dos Passos 2, 3, 4 e 5:
$$\begin{aligned}
\dim \mathcal{A}_{\mathrm{Jordan}}(2^k)
&= \underbrace{\left(\frac{m}{2} - 1\right)}_{\text{linear } L_{\mathrm{stri}}}
 + \underbrace{\frac{m(m - 2)}{4}}_{Q_{\mathrm{stri}}}
 - \underbrace{\frac{m^2 - 4m + 2 + 2(-1)^k}{12}}_{\mathrm{rk}(\Phi)}
 + \underbrace{\frac{m^2 + 2}{6} + 2}_{c(t)\text{ RS em } t} \\[6pt]
&= \frac{6m - 12 + 3m^2 - 6m - m^2 + 4m - 2 - 2(-1)^k + 2m^2 + 4 + 24}{12} \\[6pt]
&= \frac{4m^2 + 4m + 14 - 2(-1)^k}{12} = \frac{2m^2 + 2m + 7 - (-1)^k}{6} = \frac{n^2 + 2n + 14 - 2(-1)^k}{12}. \qquad \blacksquare
\end{aligned}$$
