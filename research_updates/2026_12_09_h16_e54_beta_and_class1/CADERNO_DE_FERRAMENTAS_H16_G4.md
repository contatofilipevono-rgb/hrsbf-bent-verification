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
