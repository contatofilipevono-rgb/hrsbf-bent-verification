# B0_00, e=0: 30 quárticas de balanceamento e 26 sêxticas polares

Base física de 104 coordenadas no blob Git `19aecebe53a348bd3d75b79e07b98c468faa69b9`. Todos os índices de bits começam em zero. O inteiro de parâmetros é (x=p+2^{48}a). A cascata canônica reproduziu dimensão 102, zero quadráticas e 371 cúbicas. Na carta física seus dois vínculos lineares têm máscaras polares `0xe130000700e0` e `0x20400000`, ambas com lado direito zero. A segunda é Q4. [Execução da cascata e do replay dos arquivos](https://github.com/contatofilipevono-rgb/hrsbf-bent-verification/actions/runs/46260713622).

## 1. Os 35 lápis e o caráter do radical

Para cada representante mínimo da rotação de 8 bits, tomamos a seção que zera o bit mais alto de $z$. O arquivo [pencils.json](pencils.json) contém a base da seção, as 21 máscaras polares do triângulo superior (ordem lexicográfica) e as sete máscaras de $L$ em 104 bits. O produto escalar binário de uma máscara com os parâmetros dá a entrada da matriz ou do vetor. Com $T=g_z$, a entrada $ij$ é $T(0)+T(e_i)+T(e_j)+T(e_i+e_j)$ e $L_i=T(0)+T(e_i)$. A reconstrução foi conferida para as 104 direções geradoras, nos 256 cosets e nos 256 valores de $u$. Por linearidade nos parâmetros, essa verificação cobre toda a carta.

**Todos os 35 lápis atingem posto 6 na fibra física de dimensão 104.** Cada linha do JSON traz um polar e um menor principal invertível de ordem seis. O script obtém o polar de um monômio de grau mínimo do Pfaffiano booleano. Isso evita procurar por valores de $p$. O limite superior vem da alternância em dimensão sete. Os sete Pfaffianos são especificados exatamente por `pfaffian(B,J)` em [pencils.py](pencils.py) com $J$ igual ao complemento de um índice; o resultado é o conjunto dos monômios da ANF. Antes da redução pelas equações de corpo, cada expressão de ordem seis é homogênea de grau três. Na ANF podem aparecer graus inferiores.

No radical, $D_rg_z=g_z(r)+g_z(0)=q_z(r)+L_zr$ é um caráter linear em $r$. Somar sobre as classes do radical dá zero se o caráter for não trivial. Se for trivial, a soma de Gauss da forma não degenerada no quociente tem módulo não nulo. Equivalentemente, o quadrado da soma de Gauss é o tamanho do espaço vezes a soma desse caráter no radical. No posto 6, o vetor dos sete Pfaffianos gera o radical da seção, logo a equação correta é $q_z(v)+L_zv=1$. Em posto menor, basta que uma direção de uma base do radical tenha derivada 1.

**Contraexemplo dentro da fibra.** Para $z=1$, $p=$ `0x9138f4bf43e7`, $a=0$, o gerador na seção é `0x6e`. A tabela tem peso 128 e $L_zv=0$. Nesse coset $L_z=0$ em toda a carta: tanto a origem quanto os vetores unitários da seção correspondem a entradas físicas de peso inferior a quatro. Descartar $q_z(v)$ perderia soluções locais balanceadas.

## 2. A equação quártica sem condição de posto

Seja $w_z$ o peso na seção de 128 pontos. Uma quadrática balanceada tem peso 64; uma desbalanceada de posto $r$ tem peso $64\pm 2^{6-r/2}$. Portanto
$$F_z=(w_z/8)\bmod 2$$
é exatamente o indicador de **posto 6 e desbalanceamento**. A equação $F_z=0$ vale necessariamente para toda bent. Ela impõe Dickson exatamente no estrato de posto seis e vale automaticamente nos estratos inferiores.

Para as 104 tabelas de base $h_j$ restritas à seção, o coeficiente do monômio com suporte não vazio $S$ é
$$[x_S]F_z=\frac{(-2)^{|S|-1}}8\;\mathrm{wt}\!\left(\bigwedge_{j\in S}h_j\right)\pmod 2.$$
A fórmula vem da expansão inteira do peso de um XOR. A divisibilidade por oito também vale para as diferenças finitas dos pesos. Para $|S|\ge5$ o coeficiente é zero. [weights.py](weights.py) fornece o coeficiente exato sob demanda. Para $z=1$ a equação depende apenas de $p$, porque toda direção de levantamento tem tabela zero nesse coset.

**Comparação exata com o span linear da cascata.** Há 30 representantes de período oito. Suas 30 quárticas têm símbolos superiores independentes em dimensão 102. Entre os cinco representantes restantes, `11,33,77` (hex) correspondem ao próprio bit 4 do D8. Verificamos que esse bit tem grau até três na carta ancestral de 111 variáveis, onde o extrator D8 obtém sua ANF por diferenças até ordem três. A verificação usa o fato de o peso ser quatro vezes o peso nos ciclos, de modo que o bit testado é $e_4$ nas avaliações nos ciclos e tem grau no máximo quatro. As quartas diferenças nas bases das três imagens locais são todas zero. Em `55,ff` o bit 4 é identicamente zero na fibra física, por divisibilidade dos pesos. **Incremento exato desta família: 30.**

A comparação usa o símbolo multilinear de ordem quatro. [symbols.py](symbols.py) restringe-o a um espaço $W$ de dimensão 16 no núcleo de Q4. O posto da família é 30. O mapa com colunas $F_z^{(4)}\wedge e_i$ tem posto 480 em 480. Se uma combinação perdesse o grau ao cortar por mais um hiperplano, seu símbolo seria divisível pela forma definidora $h$ e satisfaria $F^{(4)}\wedge h=0$. Quando $h|_W=0$, todo $W$ já está no espaço tangente; quando $h|_W\ne0$, a injetividade descarta a relação. A escolha determinística de $W$ fornece um certificado por menor, independente de hipóteses probabilísticas. Isto prova independência módulo **todo** o espaço de grau até três, inclusive as 371 cúbicas. Pertinência ao ideal fechado por multiplicações é uma pergunta diferente.

## 3. Eliminação de levantamento e as 26 equações puras

Para cada direção diagonal $t$, escreva $I_{zt}(p)=\mathbf1[B_z(p)t=0]$ em coordenadas ambientes de dimensão oito. Seja $s_{zt}=g_{z,p,0}(t)+g_{z,p,0}(0)$ e seja $m_{zt}$ a máscara fixa da derivada das 56 direções de levantamento. A autocorrelação na direção $(t,t)$ dividida por 256 é
$$\sum_m c_{tm}(p)(-1)^{m\cdot a},\qquad c_{tm}=\sum_{z:m_{zt}=m}I_{zt}(-1)^{s_{zt}}.$$
Isso decorre da soma, em $u$, de uma fase afim. As máscaras $m$ têm posto conjunto 46.

**Paridade bruta.** As 35 equações $P_t(p)=\sum_z I_{zt}(p)=0$ têm span de dimensão **exatamente 26**, todas as 26 direções independentes de grau seis. Para cada par $(z,t)$ toma-se uma base $H$ das formas em $p$ dadas pelas oito coordenadas de $B_z(p)t$. Então $I_{zt}=\prod_{h\in H}(1+h)$. Para $z,t$ independentes, as coordenadas de saída obedecem às duas relações vindas de $z,t$, logo $|H|\le6$. Nos pares dependentes a condição é automática. [raw_parity.py](raw_parity.py) constrói as equações fatoradas. A lista `basis_t` em [raw_parity_rank.json](raw_parity_rank.json) seleciona 26 equações independentes. As cinco direções curtas são polinômios nulos, conferidos por ANF.

Para as quatro relações entre as 30 restantes, use $h(t)=t_0,t_0t_1,t_0t_2,t_0t_3$. Em $\sum_t h(t)P_t$, os termos curtos não contribuem (também $P_0=0$). Em cada órbita longa o coeficiente é a soma de $h$ sobre essa órbita. Ao inverter a soma, obtemos $\sum_z\sum_{t\in\ker B_z}h(t)$. Para $h$ linear, cada soma interna é zero porque todo radical ambiente tem dimensão pelo menos dois. Para $h=t_0t_j$, somente radicais de dimensão dois podem contribuir. Neles a soma é a coordenada $0j$ do bivetor do radical, isto é, o Pfaffiano complementar de ordem seis. Nos demais postos esse Pfaffiano é zero. Cada entrada de $B_z$ tem grau no máximo dois em $z$, verificado nas 48 tabelas geradoras. O Pfaffiano tem grau até seis em oito bits, portanto sua soma em $z$ é zero. As quatro relações resultantes são independentes.

O limite inferior vem de menores exteriores de ordem seis num espaço polar de dimensão 14 dentro de Q4. O posto dos símbolos é 26 e a multiplicação exterior por uma forma de grau um tem posto $364=14\times26$ depois de descontar as quatro relações. O mesmo argumento do hiperplano preserva os 26 graus seis na carta de dimensão 102. Assim as duas famílias fornecem juntas **56 equações independentes módulo o span cúbico**. Esse número mede equações, não queda de dimensão do conjunto de soluções.

**Paridade normalizada.** Para cada linha não nula, divida todos os pesos pelo seu MDC positivo e chame os quocientes $d_m$. Se $N=\sum_m d_m$ é ímpar, há contradição. Caso contrário,
$$\left(\bigoplus_{m:d_m\ {\rm ímpar}}m\right)\cdot a=N/2\pmod 2.$$
Isso segue de $(-1)^x=1-2x$ para o representante inteiro de um bit. Empilhar as linhas produz $M(p)a=b(p)$. Um único escalonamento testa a compatibilidade de todas as 35 direções. Ele é feito **depois** de normalizar todas as linhas originais. O precheck histórico pode encontrar intervalo ou uma nova linha primitiva durante a substituição progressiva.

Há um eliminante booleano fechado para esta rodada. Faça $H_k(X)$ ser o OU dos menores $k\times k$ de $X$, e $u_t$ indicar total primitivo ímpar. Use linha nula para a equação vazia, e tome a parte inteira de $N/2$ nas linhas ímpares, já rejeitadas por $u_t$. O indicador de rejeição é o OU dos $u_t$ e dos produtos $H_k([M|b])(1+H_k(M))$, para $1\le k\le35$. OU traduz-se por $1+\prod(1+x_i)$. Os bits dos coeficientes inteiros são funções apenas de $p$; é suficiente dividir pela potência de dois comum antes de extrair os bits de paridade, pois a parte ímpar do MDC preserva a paridade de $N/2$ quando $N$ é par. Obtém-se **uma** equação pura em $p$ em representação de circuito, de grau booleano no máximo 48. O grau exato dessa ANF composta não foi determinado. O grau seis e a dimensão 26 acima pertencem à família explícita de paridade bruta. O circuito por escalonamento em [parity.py](parity.py) dispensa construir os menores.

**Reprodução dos 3.409 certificados.** Nos arquivos já publicados para pesos 0 a 13, uma única rodada normalizada rejeitou **3.409/3.409**, inclusive os 616 primeiros diagnósticos históricos de intervalo. O precheck histórico voltou a dar 2.793 por paridade e 616 por intervalo. A paridade bruta sozinha rejeitou 1.463; a normalização e a compatibilidade linear cobriram os 1.946 restantes. Não houve enumeração de polares por peso, de levantamentos ou chamada a solver. [Contagens completas](parity_all.json) · [Job de reprodução](https://github.com/contatofilipevono-rgb/hrsbf-bent-verification/actions/runs/46260713622).

## 4. Teste global e limite do método proposto

O polar `0x20984040131` (peso 10) e o levantamento `0x62abb500408800` estão na carta linear de dimensão 102. Nos 35 representantes, 29 formas têm posto 4 e seis têm posto 2. A tabela tem peso 128 em **todos os 255** cosets não nulos, com esse mesmo levantamento. Todos os Pfaffianos locais de ordem seis são nulos e o corte do censo sobre o grau em $z$ dos Pfaffianos também passa. Mas $\mathrm{AC}_f(3,3)=256$, por soma direta nos 65.536 pontos. A paridade bruta nessa direção é ímpar e exclui **todos os levantamentos** desse polar. [Testemunha](balance_witness.json) · [Verificador](balance.py).

Assim, balanceamento de Dickson e até o teto uniforme de posto **local** quatro podem coexistir. Uma hipótese adicional sobre uma matriz global diferente precisa especificar essa matriz e a ligação com as tabelas. O verificador do censo testa o grau em $z$ dos Pfaffianos; esse teste difere de impor posto local quatro. A testemunha não certifica satisfação das 371 cúbicas. As novas equações fornecem restrições válidas para todos os pesos; o replay dos 3.409 casos não prova exaustão em peso maior.

Há uma conclusão histórica separada. A identidade física $K=0=c_{57}$ vale em cada uma das 104 direções, verificada em [weights.py](weights.py). O manifesto em `certs/k0_orbit_cover.json` registra cobertura de todo o setor $K=0$ sob C5 e inclui $\eta=0$. Sua condição $K=c_{57}$ está satisfeita nesta fibra. A cobertura registrada, se aceita, já alcança todos os pesos. Esta entrega verifica a ligação da carta e o replay da raiz. Uma nova prova algébrica independente de UNSAT pelos dois critérios propostos continua em aberto.

## Reprodução

A partir da raiz, entre em `h16_b000_censo_polar/algebra_e0` e execute com Python 3.12 e NumPy:

```sh
python pencils.py
python weights.py
python symbols.py
python raw_parity.py
python balance.py
python parity.py
```

O último comando usa as três listas presentes em main (1.049 máscaras até peso 11). Para os pesos 12 e 13, acrescente as listas dos 32 shards arquivados, como no workflow desta branch. `cascade_chart.py` usa o ambiente Linux da cascata ancestral. Nenhuma frente fora de B0_00 e=0 é executada.

