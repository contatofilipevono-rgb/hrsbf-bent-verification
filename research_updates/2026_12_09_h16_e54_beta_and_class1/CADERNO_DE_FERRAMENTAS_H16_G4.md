# Caderno de Ferramentas — Ataque Puramente Algébrico a $H(16,4)$ (`16 g4`)

Última atualização: **2026-12-09 (Gen 51)** | Repositório: `contatofilipevono-rgb/hrsbf-bent-verification` | Compute: **GitHub Actions** (até 20 runners paralelos de 4 vCPU / 16 GB gratuitos) + **GCP Compute Engine** (`startodonto7@gmail.com`, `project-737a3d64-794c-4030-8b7`, `CPUS_ALL_REGIONS = 12`, `$300` créditos, `n2-custom-12-24576` sem `--spot`, sempre verificar `Compute Engine VMs : 0`).

> **Princípios Inegociáveis (Zero-Trust Algébrico):**
> - **ZERO** uso de `C5` não provada em `c_99 = 0` (`B0_00`, `B0_11`).
> - **ZERO** uso das 6 quadráticas fatiadas da Gen 15 sem derivação global (tudo fechado em `e = 54 beta` é 100% Gen-15-free).
> - **Característica 2 rigorosa:** toda redução em $\mathbb{F}_2[\lambda]/(\lambda_i^2 + \lambda_i)$; todo fechamento `1 = 0` certificado por `s9` ou `xl3_proof.cpp` + verificador independente `xl3_certificate.py`.

---

## 1. Placar Atual de $H(16,4)$ (Gen 51)

| Célula | Status | Detalhe Certificado |
|---|---|---|
| **`B0_11` (36 reps)** | **28 / 36 FECHADOS (77,8%)** | **`e = 54 beta` 100% FECHADO UNSAT Gen-15-FREE** (Gens 37–39: `2.176/2.176` folhas, `cert_gen38` + `cert_gen39`). Nos 8 reps da **Classe I** `{1, 3, 11, 29, 33, 35, 43, 61}`: **`alpha` 8/8 FECHADOS UNSAT** (Gen 41); **`beta` 4/8 FECHADOS UNSAT** (`{1, 11, 33, 43}`, Gen 41); **`gamma` em `{1, 11, 33, 43}` quebrado em `D0: Z_3(4) -> D1: Z_8(32) -> D2: Z_6(16)` (`2.048` folhas/rep com `dim=79, q=80`, `q > D`!)** e **`D3..D5` provado `SURV = 0`** na sonda `e = 43` (Gen 46)! `{3, 35, 61}` saíram de `deep = None` via mod-32 (`Z_14`, Gen 43). |
| **`B0_00, K = 1` (16 reps, 100% C5-free)** | **QUEBRADO (Gen 42 + 44)** | **8 Tipo B** `{3, 21, 29, 31, 35, 53, 61, 63}`: todos quebram em `Z_3(4) -> Z_5(8)` ou `Z_8(32)` (`dim=89..91, q=26`). **8 Tipo A** `{1, 9, 11, 23, 33, 41, 43, 55}`: 7/8 saíram de `deep = None` (`Z_12`/`Z_14`); apenas `e = 1` segue `L1 = None`. |
| **`B1_11` (16 reps, `c_99 = 1`)** | **Censo `Z_3 -> Z_6` aberto** | Raiz `Z_3` dá 64 raízes (4/rep); `Z_6` dá 16 raízes/ramo (`dim=91, q=20, c=364`). Sonda em `(e=1, Z_3=1, Z_6=4)` + $\ell_{ff}\epsilon_{05}=0$ cai para `dim=89, q=20, c=369` (3 raízes `Z_2`), voltando ao platô `rk(D_R) = q`. |
| **`B0_00, K = 0`** | **ABERTO (sem C5)** | Aguardando fechamento de `B0_11` Classe I e quebra do platô `rk(D_R) = q`. |

---

## 2. Mapa de Ferramentas Ativas (Ordem de Poder Algébrico)

| # | Ferramenta / Arquivo | Ambiente | O que faz | Status / Resultado |
|---|---|---|---|---|
| **1** | **Quebra de Simetria Certificada `M_9` (2×) & `M_5` (4×) + Camada A14 posto 8** (`verify_gen29_m9.py`, `gen29_symmetry_slices.json`) | CPU | Teorema $\operatorname{Fix}(M_9) \subseteq \ker\Theta$: toda fibra básica não-nula admite `ell_b = 0` (`2×`). Em `e = 54 beta`: `G_54 = <M_5>` dá corte `4×` certificado (`ell_A = ell_B = 0`). Em toda Classe I e `B0_00 K=1` (todos ímpares): `ell_0 = c1+c9+c15+c28 = 0` (`2×`). | **PROVADO & EM PRODUÇÃO.** Cortou `e = 54 beta` em 75% e todos os 24 reps ímpares em 50%. |
| **2** | **Injeção A13 Mod-32 Central (`port_mod32.exact_polynomials`) + Poisson `(0xff, 0x55)` + `AC180` + `s9.run_branch_cascade`** (`SOLVE_B111_B011_POISSON_ALGEBRA.py`, `alphaevolve_gen28_fast_close_e54.py`) | GitHub Actions / GCP | Injeta todas as quadráticas exatas de Walsh central mod 32 + ideal conjunto de Poisson + `AC180` + cascata nativa `s9` em C. | **COMPROVADO (Gen 43):** `+3` quadráticas novas em toda Classe I (`q: 17→20` em `beta`, `18→21` em `gamma`, `21→24` em `{1,11,33,43}`). |
| **3** | **Torre Radical Recursiva `rk<=2`-First + Subtorre Adaptativa** (`alphaevolve_gen44_rk2_l3_close.py`) | GitHub Actions / GCP | Isola **primeiro** quadráticas de `polar_rank <= 2` (`rk<=2`) para explodir o sistema sem abrir ramos gigantes; desce recursivamente `D0 -> D1 -> D2 -> D3 -> D4 -> D5`. | **RUPTURA (Gens 44 & 46):** Quebrou `{1,11,33,43} gamma` em `4 × 32 × 16 = 2.048` folhas (`dim=79, q=80`), e em `e=43` (`D0=0, D1=8, D2=5`) implodiu até **`D5: SURV = 0` (`1 = 0`)**! |
| **4** | **Provador C++ `XL3` com Certificado Independente** (`xl3_proof.cpp`, `xl3_certificate.py`) | CPU (C++ `-O3`) | Gera prova explícita de Nullstellensatz em grau 3 (`1 = 0`) verificável independentemente por `xl3_certificate.check()`. | **COMPROVADO (Gens 38–39 & 46):** Fechou todas as folhas resistentes de `e = 54 beta` (incluindo folha 50) e `r34` em `e = 43 D4`. **Nota (Gen 49):** rodar só com quadráticas (sem cúbicas) dá `OPEN` em `(79,80)` e `(68,203)`. |
| **5** | **Macaulay em Blocos `F_2` (`block_macaulay_f2.py`) + Amortização / Cobertura $(\rho, \tau)$** (`alphaevolve_gen52_rho_tau_and_amortized.py`) | GitHub Actions / GCP | Mede posto quadrático $\rho$ (ElimLin) e cobertura mínima de vértices $\tau$ em folhas `(79,80,312)` + Macaulay amortizado entre folhas irmãs que compartilham `M_top`. | **EM TESTE (Gen 52):** Alvo de 10–100× de aceleração para fechar as 2.048 folhas de `{1,11,33,43}`. |
| **6** | **Bilinear XL / Syzygies / CUDA `XL5`** (`alphaevolve_gen21_bilinear_xl_syzygy.py`, `a100_cuda_xl5_pure_algebra.py`) | GCP / Colab GPU | Eliminação em bloco `(R_act > Z)` e `XL5` GPU em grau 5. | Útil apenas se surgir platô que precise de grau 5 denso; para `s9`/Torre/`xl3_proof`, 44–52 vCPUs superam GPU. |

---

## 3. Barreiras & Teoremas Negativos Provados (O que NÃO repetir!)

1. **Involução `e <-> e ^ 32` via levantamento natural $T(u,z) = (u, z \oplus \operatorname{par}(z)\mathbf{1})$:** **REFUTADA** (posto 87 → só preserva `e = 0` em `B0`). Manter os 8 reps da Classe I e os 16 de `B0_00 K=1` separados!
2. **NNF de baixa ordem (`0x3f3f, 0x5f5f, 0x6f6f, 0xeeee`):** produz apenas $c_{99}(K + c_{57}) = 0$, que zera identicamente em $c_{99} = 0$.
3. **Congruências Walsh-Smith mod 32 em TODAS as 36 camadas `a` (Gen 47 + prova do Claude):**
   - Todas as 1.132 congruências mod 32 têm posto 17 no espaço global (10 de `a = 0` + 7 novas de `a = 0x11`).
   - Em fibra A14 fixa, todas caem para **grau 2** (`degs=[2]*7`, ZT-64pt PASS) e são **100% implicadas** pelas nossas 20–21 quadráticas (`chg = False` em `B1_11 leaf91`, `B0_11 e=29`, `B0_00 e=1`). **Frente mod 32 encerrada.**
4. **Congruências Walsh-Smith mod 64 de grau $\le 3$ (Gens 50 & 51 + JSON do Claude):**
   - Claude achou 172 condições mod 64 em 9 camadas → 95 combinações cúbicas novas na fibra (`61` globais + `34` genuinamente *fiber-only* de grau 4 global → grau 3 na fibra).
   - **Gen 50 (20 globais)** e **Gen 51 (9 *fiber-only*)**: **29/29 ZT-64pt PASS (`degs=[3]*29`)**, mas **`chg = False`** em `B1_11 leaf91` e `B0_11 e=29 beta`! Ou seja, **`CG12 + CG11 + AC180 + A13` já implicam a sombra cúbica mod 64 inteira!**
5. **Identidades isoladas em `a = 0xff` (`W_z(0xff) = 0` para 11 fibras) & fase de $M_9$:** **PROVADO VAZIO** (são identidades rotacionais / permutação de órbitas; `n_le2 = 0` na Gen 45).
6. **Platô `rk(D_R) = q` (ex.: `B1_11 leaf91`, `dim=91, q=20, c=364`):**
   - Com `rk(D_R) = q`, $D_R$ é sobrejetiva, logo **todo** $z$ levanta para satisfazer todas as quadráticas (o subsistema quadrático é SAT, confirmado na Gen 48).
   - Contagem corrigida do Claude: matar o bloco quadrático em $r_{\text{free}}$ exige $N = \binom{d_r}{2}(1+d_z) + \binom{d_r}{3} \gg c$ a menos que $d_r \le 4$.

---

## 4. Próxima Ofensiva (Gen 52+)
1. **Fechar `B0_11` Classe I `{1, 11, 33, 43}` (`B0_11: 28/36 → 32/36`):**
   - **Gen 52 (GitHub Actions):** medir $\rho$ (ElimLin) e $\tau$ (cobertura de vértices) em `e = 43` `D2 (79, 80)` e `D3 (76, 84)`, + cronometrar 1 fatia `D1` completa (`16` folhas `D2`) com `alphaevolve_gen44_rk2_l3_close.py` já corrigido.
   - **Gen 53 (GitHub Actions matriz 16–20 runners + GCP 12-vCPU):** fechar em paralelo os 4 representantes `{1, 11, 33, 43}` com certificados JSON por ramo.
2. **Quebrar o platô `rk(D_R) = q` (`B1_11 leaf91` e `B0_11 {3, 29, 35, 61}`):**
   - Já que mod 32 e a sombra cúbica mod 64 estão dentro do ideal atual, a próxima fonte genuinamente nova tem que ser: **(a)** desigualdades/identidades assinadas não-lineares de Walsh (Parseval/autocorrelação de grau 4 em blocos ou acoplamento com a dual $f^*$), **(b)** eliminação estrutural com CaDiCaL+LRAT (`cake_lpr`) após redução de variáveis, ou **(c)** `block_macaulay_f2` com fixação de $d_r - 4$ variáveis de $r_{\text{free}}$ onde a queda cúbica é matematicamente garantida.


---

## Atualização Gens 52–66 (2026-12-09) — Estado da Arte Consolidado

### 1. Fronteira Linear Walsh–Smith em Grau $\le 3$: `[PROVADO — 100% ESGOTADA]` (Gens 47, 50, 51, 53)
- **Gen 51 (`48347069033`)**: 9/9 cúbicas puramente de fibra (`mod 64`, grau 4 global $\to$ grau 3 na fibra) passaram Zero-Trust 64-pt (`degs=[3]*9`) e deram `chg = False` em `B1_11 leaf91` e `B0_11 e=29 beta`.
- **Gen 53 (`48352979945`)**: 3/3 cúbicas `mod 128` (`[20], [15,23], [15,35]`) passaram Zero-Trust 64-pt e deram `chg = False` em ambas as folhas.
- **Conclusão:** `CG12 + CG11 + AC180 + A13` já implicam **toda** a sombra de grau $\le 3$ das congruências lineares de Walsh–Smith até `mod 128`.

### 2. Motor C++ OpenMP de Macaulay Amortizado (`amortized_macaulay_fast.cpp`, Gens 55–58, 61, 67)
- **Princípio `[PROVADO]`:** Em ramos irmãos que diferem apenas pelas constantes $\varepsilon$, a matriz de grau máximo `M_top` é idêntica. Eliminamos `M_top` **uma única vez** e aplicamos o núcleo à esquerda $\{\lambda_k\}$ em paralelo (`#pragma omp parallel for`) em todas as folhas.
- **Marcos validados:**
  - `e=43 D1->D2` (16 folhas): `8.28s` C++ (`222 ms/folha`) vs `212.5s` `s9` (**25,6× mais rápido**).
  - `e=43 D4->D5` (64 folhas, `D_free=58`, run `48392505506`): **`64/64 UNSAT (SURV=0)` em `9.40s`** (`75 ms/folha`) vs `62.93s` `s9` (**6,7× mais rápido**).
- **Regra de ouro operacional (Gen 61 $\to$ Gen 67):** Rodar o C++ com `--no-qxl3` (Round 1 + cascata linear apenas, `~0.15s/folha`, fecha 50–98%) e enviar apenas os sobreviventes para `s9` paralelo em `mp.get_context("fork").Pool`.

### 3. Partição Hiperbólica de $Z_{14}$ em 128 Fatias (`8.256 -> 128`, redução `64,5×`, Gens 60 e 65)
- **Teorema `[PROVADO]`:** Toda quadrática em 14 variáveis com 8.256 zeros tem soma de caracteres $+128 \implies$ posto polar $r = 14$ e forma normal hiperbólica $Q(a', b') = \sum_{i=1}^7 a'_i b'_i = 0$.
- Fixando apenas $a' \in \mathbb{F}_2^7$, as 8.256 raízes particionam-se exatamente em **128 fatias afins disjuntas** ($a'=0$ livre + 127 hiperplanos $a'\cdot b'=0$).
- **Validado Zero-Trust 16.384/16.384 pontos:**
  - **Gen 60 v2 (`48394549121`)**: `B0_11 e=3 beta` cai `(97,20,372) -> 128 fatias (89..90, 19, 372)` em `91.8s`.
  - **Gen 65 v2 (`48405172747`)**: Após injetar os 8 polinômios assinados A13 do Astra (`H16_Gen44_A13_acoplamentos`) na `B1_11 leaf91`, `root=3` cai **`dim=91 -> dim=81` (127 fatias) / `82` (1 fatia)** em `77.71s`.

### 4. Cortes de Posto Polar Baixo $A D_R r = \varepsilon$ (Gens 59 e 62)
- **Descoberta `[PROVADO]`:** Peneira sobre `span(q_1..q_20)` encontrou **2 quadráticas independentes de posto polar 4** tanto em `B1_11 leaf91` quanto em `B0_11 e=29 beta`.
- **Gen 59 v2 (`48394394224`)**: Corte $k=4$ (`rks=[4,4,12,12]`) fechou **`8/16 (50%) UNSAT` em `14.5s`** na `B0_11 e=29 beta` (vs `0/16` controle).
- **Gen 62 (`48396440011`)**: Split simplético de 2 bits nas duas `rk=4` fechou **`32/64 (50%) UNSAT` em `43.8s`** na `B1_11 leaf91`, descendo os sobreviventes de `91 -> 84`.

### 5. Colapso de $R^3$ (`rk = 18 / 7`) e Lápis Bilinear Universal $L_{\text{aff}}(Z) \cdot U = b(Z, Y)$ (Gens 62–64, 66 + Astra Gen 63)
- **Origem provada (Astra `H16_Gen63_radical_CG11`):** Na base adaptada ao radical $V = Z \oplus Y \oplus U$, `CG12` anula-se identicamente em $R^3$; `CG11` contribui `7` (7 órbitas livres de $\binom{8}{3}$ na camada `(3,8)`) + `11` da direção excepcional `(2,2)` presente apenas em `B1_11` (logo `rk(R^3) = 18` em `B1_11` e **`7`** em `B0_11` e `B0_00`).
- **Gen 66 v2 (`48412860942`, usando `change_basis.cpp`):** Dentro das `138 / 149` equações lineares em $U$, extraímos um **lápis 100% puramente bilinear em $(Z, U)$** (ZERO dependência em $Y$ na matriz $L$):
  - **`B1_11 leaf91` `(41, 20, 30)`:** `L_aff(Z)` é **`54 × 30`**, `eval rk(L_aff(Z)) = [30, 30]/30`, `syz_deg0 = syz_deg1 = 0`.
  - **`B0_11 e=29 beta` `(43, 19, 35)`:** `L_aff(Z)` é **`102 × 35`** (quase **3× sobredeterminado!**), `eval rk(L_aff(Z)) = [35, 35]/35`, `syz_deg0 = syz_deg1 = 0`.
  - **Significado:** Não há sizígia livre de grau $\le 1$ em $Z_{43}$, mas qualquer ponto $Z$ produz um sistema linear `102 × 35` em $U$ (probabilidade de consistência $2^{-67}$).

### 6. Fibra $e = 0$ ($L$, $\dim 108$, $\deg_u g_z \le 2$ para todo $z$ — Teoremas Puros do Claude, 100% independentes de `C5`)
- **Subcaso afim (`dim 56`) `[PROVADO — VAZIO]`:** $\pi(0) = \pi(e_0) = \dots = \pi(e_7) = 0 \implies \pi$ nunca é bijetora.
- **Identidade de cobertura ponderada $R_3$ `[PROVADO]`:**
  - $c_{115} = 0$, $c_{57} = c_{113}$, $g_{ff}$ não constante e balanceada, $g_{55}$ não constante;
  - $c_{99} = 1 \iff \operatorname{wt}(g_{33}) \in \{112, 144\}$;
  - $\operatorname{wt}(g_{11}) \in \{112, 144\} \iff \operatorname{wt}(g_{77}) \in \{112, 144\}$;
  - Em **`B0_00, e = 0`** ($g_0 = 0$, $\dim 104$): **todas as 255 fibras quadráticas $g_z$ ($z \ne 0$) devem ser estritamente balanceadas**.

### 7. Teoria 2-Ádica Completa em $\mathbb{F}_2[C_{16}]$, Matriz de Zak e Fechamento de `e = 0` em `B0_11` / `B1_11` (Teoremas do Claude + Gens 75–80)
- **Teorema do Perfil 2-Ádico `[PROVADO]`:** Para toda $f$ RotS homogênea de grau 4 em 16 variáveis, todo $z \ne 0$ e todo $b$, ou $M_f(z, b) = W_{g_z}(b) \equiv 0$ (caractere torcido) ou $v_2(M_f(z, b)) \ge 4 + \min(2, \delta)$ onde $2^\delta = |\operatorname{Stab}(z) \cap \operatorname{Stab}(b)|$ em $C_8$. Provado via códigos de órbita duplamente pares + Lema do Índice ($I_T/|G| \equiv 0 \pmod{2^r}$); generaliza para $n = 32$ ($v_2 \ge 4$).
- **Teorema Z (Transposição de Zak) `[PROVADO]`:** Para toda bent RotS, $M_{\tilde{f}} = M_f^\top$ exatamente.
- **Quadrática Global `Q6` e Fechamento Sem Busca de `e = 0` em `B0_11` e `B1_11` `[PROVADO]`:**
  - Qualquer bent em $L$ (`e = 0`) satisfaz $f|_D \equiv 0$, fechando **`B0_11, e = 0`** e **`B1_11, e = 0`** sem busca; resta apenas **`L_0` (`B0_00, e = 0`, $\dim 103$)** em `e = 0` (com a nova linear `c23+c31+c39+c112 = 0` do radical de `Q6`).
  - **Gen 77 (`48433627646`)**: `Q6` auditada Zero-Trust (`0 mismatches`), já contida no ideal raiz de `B1_11` e `B0_11`.
- **Encerramento Exaustivo de Simetrias (`e <-> e ^ 32`) `[PROVADO]`:**
  - Nenhuma das 32.768 unidades $p(\rho) \in \mathbb{F}_2[C_{16}]^\times$ (fora $\langle \rho \rangle$) preserva o espaço homogêneo de grau 4 RotS, nem módulo termos afins. Os **8 setores cúbicos abertos** (`{1, 3, 11, 29, 33, 35, 43, 61}`) são 8 casos genuínos; $\Delta = c_0 + c_{14}$ age como torção por paridade apenas nas 16 órbitas de $z$ de peso ímpar.
- **Restrições Exatas nas Linhas `ff` e `55` nos 8 Setores Cúbicos `[PROVADO]`:**
  - $v_2(M(\texttt{ff}, b)) \ge 5$ (`|W| ∈ {0, 32, 64, 128}`) e $v_2(M(\texttt{55}, b)) \ge 5$ + **teto $|M(\texttt{55}, b)| \le 64$** (`|W| ∈ {0, 32, 64}`) para todo $b$.
- **Censos de Colunas de Zak (`Gens 75–76, 80`):**
  - `b = 0xff` (`2^{15}`): `100%` satisfazem regra P; 11 quadráticas `A13_ff` já contidas em `CG12 + CG11 + A13_0`.
  - `b = 0x55` (`2^{30}` em `7,635s` C++ OpenMP, **Gen 80 v3 `48454343447`**): `536.903.680` sobreviventes (`50,003%`).

### 8. Shatter Rank-1 em `B0_11` Classe I e Exclusão de Posto $\le 4$ em `B1_11` (Gens 69–74, 78–79 + Astra Gen 80)
- **Quebra de Platô em 1 Bit (`Gens 69–74`):**
  - Em `B0_11 e=29 beta` e `e=3 / 35 gamma`, o lápis bilinear `L_aff(Z)` tem linhas de **posto 1** compartilhando **uma única forma linear $\alpha_Z$**.
  - Cortar $\alpha_Z \in \{0, 1\}$ **elimina completamente `Z_14 (8.256)`** em `e=3 / 35 gamma`: salta `quads -> 33`, abre `2 × Z_8 (32)` e derruba todas as 64 folhas para `(dim=88, quads=39)` com subtorres de apenas 16 raízes!
- **Exclusão Exaustiva de Posto $\le 4$ em `B1_11 leaf91` (Astra `H16_Pos_Gen80_B1_L0` `[PROVADO]`):**
  - `6.291.425` verificações provaram ausência total de matriz não nula de posto $\le 4$ no lápis `54 × 30` de `B1_11` (nativo e nos 3 ramos assinados).
  - Em `L_0` (`C5`-free): equilíbrio de $g_{ff}$ fornece quadrática fatorada exata em 3 ramos disjuntos `(100, 0, 371)` + `3.951` alternativas afins nas 35 órbitas (`l0_balance.json`).

### 9. Primeiros Fechamentos Certificados em `B0_11 e=3 gamma` e `B1_11 leaf91` + Fix OOM `< 2 GB` (Gens 79 e 81)
- **Fix Crítico de Engenharia (`689995b`):**
  - **Bug 1 (Deadlock `libgomp + fork()`):** Nunca chamar `fork()` após inicialização OpenMP do `lib9`; rodar `s9` in-process com OpenMP nativo.
  - **Bug 2 (OOM 15 GB em `recurse_close_fast`):** Guardar 32 buffers `sr_c["_buf"]` (456 MB cada) simultaneamente estourava 16 GB RAM. Streaming de 1 filho por vez reduz pico de RAM para **`< 2 GB`**.
  - **Tuning `C++FAST (--no-qxl3)`:** Limiar ótimo **`D_free <= 63`** (fecha `512/512` em `119s` em `D_free=61` e `336/336` em `D_free=52`, evitando desperdício em `D_free >= 64`).
- **Gen 79 (`48452750685`, `B0_11 e=3 gamma`):** 1º fechamento completo certificado de folha D2 (`z8_idx=7, d2_r=0`: **`512/512` UNSAT**) + `2.688` folhas D5 fechadas UNSAT em `z8_idx=4`.
- **Gen 81 (`48457874155`, `B1_11 leaf91 Z_2 root=3`):** 128 fatias hiperbólicas `Z_14` (`dim=81`) + corte simplético de posto polar 4 (`dim=77`) reabrem `Z_3(q=3, r=4)` em 100% das fatias; no **shard 5 (`a_val=5`)**, a torre encadeou até `D_free = 51..56` e produziu a **1ª avalanche UNSAT massiva em `B1_11 leaf91` (`530+` folhas fechadas 100% UNSAT, 0 sobreviventes)**!
