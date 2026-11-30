# Energia inteira em B0_00

Foram usadas a carta física e=0 (102 dimensões após a cascata), suas três restrições de dimensão 100, e a carta C5-free K=1, e=11 de dimensão 99. Em cada carta o valor de f na diagonal é zero para a origem e para todas as direções. Todos os cálculos de energia somam inteiros antes da redução modular. Os controles em pontos afins validam implementações. As afirmações universais sobre uma carta vêm das identidades e da álgebra de coeficientes.

## Quais subespaços estão cobertos

Seja $V=\mathbb F_2^{16}$ e $\pi(x,y)=x+y$. Para todo $H$ vale

$$ E_H=\sum_{C\in V/H}\left(\sum_{x\in C}(-1)^{f(x)}\right)^2-65536
=\frac1{|H^\perp|}\sum_{u\in H^\perp}W_f(u)^2-65536. $$

A primeira igualdade conta pares ordenados de pontos na mesma classe. A segunda vem da ortogonalidade dos caracteres. [families.py](families.py) contém o avaliador exato para qualquer lista de geradores, inclusive redundante. A cadeia $W_k=\ker(1+\rho)^k$, para $0\le k\le16$, esgota os subespaços invariantes pela rotação de uma posição: o módulo regular é $\mathbb F_2[t]/(t+1)^{16}$ e seus submódulos são os ideais da cadeia. $W_8=\Delta$. $W_9,W_{10},W_{12}$ incluem shifts fora da diagonal.

* **Acima de Delta.** Cada $H$ é a pré-imagem de um dos 417.199 subespaços do quociente de dimensão oito. O programa [overgroups.py](overgroups.py) visita todos por bases em forma escalonada reduzida. Obtém 50.394 histogramas distintos de interseção com as órbitas. Estes histogramas bastam porque a autocorrelação de $z\mapsto G_z$ é invariante por rotação. Cada histograma é ponderado por sua multiplicidade exata.
* **Dentro de Delta.** As linhas geram sobre os inteiros todas as somas de energia deste intervalo. Para p fixo, [saturation.py](saturation.py) satura sobre os inteiros 2-ádicos a matriz das 35 linhas em caracteres do levantamento, antes de tirar a paridade. Um pivô ímpar é uma unidade; eliminar pelo pivô e dividir a linha pelo seu MDC preserva a equação e, ao fim, as linhas têm posto completo módulo dois. Isso trata todas as combinações racionais normalizáveis nessas coordenadas de caracteres. Não é uma eliminação simbólica universal em p.
* **Fora dos dois intervalos.** Há controles inteiros para cada extensão $W_d+\langle b\rangle$ com $b\notin W_d$, 131.054 subespaços para $0\le d<16$. A cadeia e as extensões foram verificadas nas quatro cartas. Uma quinta diferença não nula no registro certifica grau pelo menos cinco. Uma quinta diferença que zera nos controles não certifica grau baixo. O verificador não classifica todas as consequências polinomiais de cada subespaço misto.

## Dígito de energia para os 417.199 superespaços

Para H contendo Delta, cada soma de classe é uma soma dos $G_z$, com $G_0=256$. Em particular, o balanceamento de todos os cosets não nulos implica simultaneamente $E_H=0$ para **todo** H que contém Delta. Um superespaço pode encurtar a representação de uma consequência dos $G_z$, mas não refuta uma testemunha que já balanceia todos os cosets.

Para preservar os cancelamentos inteiros, escrevemos $G_i=d_i g_i$ para cada representante não nulo, com $d_i$ a potência de dois comum máxima na carta afim. O extrator a calcula por expansão do XOR com sinal, incluindo a origem. Para cada coset de H, multiplicamos o vetor de multiplicidades pelos $d_i$ e formamos a matriz de Gram inteira. As coordenadas inteiras usadas para extrair o primeiro dígito são $g_i$, $\binom{g_i}{2}$ e $g_i g_j$: a identidade $g_i^2=g_i+2\binom{g_i}{2}$ é necessária antes de normalizar.

Nos três ramos de e=0 e em e=11, em **37.263** subespaços a primeira linha normalizada usa apenas bits locais individuais; em **379.936** usa também produtos desses bits. Nenhuma usa a coordenada binomial de ordem dois nessa primeira camada. O posto das combinações somente aditivas é sete no espaço **formal** dos bits locais; não é o número de novas equações da cascata. A normalização formal pode preceder um cancelamento adicional após a substituição da carta. [Registro completo da classificação](all_overgroups.json)

Nos três ramos de e=0, os dígitos de $W_9,W_{10},W_{12}$ estão respectivamente nas posições 13,13,14 de $E_H$, contando da posição zero. São XORs de respectivamente 28,24,24 cortes entre as 30 quárticas de Dickson; o incremento sobre as 30 é zero para esses três dígitos. [Resultados por ramo e nível](gram_e0.json)

Em e=11 as posições correspondentes são 11,11,12, e os bits normalizados locais que aparecem têm grau no máximo dois. Portanto todas as 417.199 primeiras linhas formais têm representantes de grau no máximo quatro nessa carta. A comparação com o span e os limites da segunda camada estão descritos em [verdict.md](verdict.md). Para a segunda normalização condicional, dobramos os divisores depois de impor os bits líderes locais. Os próximos bits locais correspondem aos cortes universais bit 5 (período oito) e bit 6 (período quatro) onde $G_z$ não é identicamente zero. Uma expressão com produtos desses novos bits não tem, por esse argumento, grau no máximo quatro.

## Ramos de e=0 e paridade

A cascata em cada perfil do par de formas de ff tem dimensão 100, zero quadráticas e 371 cúbicas. Depois de restringir as 30 de Dickson e o corte puro 55, a fatia FULL-XL4 de dimensão 26 deu os incrementos a seguir.

| Perfil | Pivôs quárticos | Pivôs cúbicos | Pivôs lineares/quadráticos | Novos pivôs quárticos no feedback |
|---|---:|---:|---:|---:|
| 01 | 30 | 1 | 0 | 23 |
| 10 | 30 | 0 | 0 | 0 |
| 11 | 30 | 1 | 0 | 23 |

A queda da relação 55 é global no respectivo ramo: sua ANF local tem seis monômios em 01, doze em 11 e é identicamente zero em 10. [Polinômios exportados, origem e base dos 100 parâmetros](restricted55.json) · [Resultados do motor](branches.json)

Nos seis cosets curtos auditados, a busca exata de anuladores locais de grau até dois não acrescentou relação em nenhum dos três ramos. Para o acoplamento com a paridade, reusamos os 1.049 sobreviventes arquivados até peso 11: um está fora da carta 102; 152, 842 e 54 caem em 01, 10 e 11. Todos os 1.048 falham já na paridade normalizada. A saturação e a injeção dos cortes de Dickson e 55 mantêm a exclusão. Esse controle não reabre nem amplia o censo histórico de 3.409 máscaras. O ensaio não certifica UNSAT para os 100 parâmetros livres de qualquer ramo. [Contagens](parity_branches.json)

## Controle negativo com compatibilidade entre cosets

Na testemunha arquivada $p=$ `0x20984040131`, $a=$ `0x62abb500408800`, nenhum dos 417.199 superespaços de Delta acusa energia não nula. Em contraste, **395.260 dos 417.199 subespaços contidos em Delta** e **56.944 dos 65.535 hiperplanos** rejeitam essa mesma tabela. Estes últimos necessariamente não contêm Delta. Para um hiperplano $v^\perp$, verificamos $(W_f(0)^2+W_f(v)^2)/2-65536$. [Certificado por dimensão](intervals.json) · [Reprodutor](intervals.py)

A matriz de Gram, as somas sobre todos os subespaços e a saturação fixa não enumeram levantamentos. A classificação de dígitos superiores para todos os subespaços mistos e um certificado algébrico novo de fechamento para e=0 permanecem em aberto.
