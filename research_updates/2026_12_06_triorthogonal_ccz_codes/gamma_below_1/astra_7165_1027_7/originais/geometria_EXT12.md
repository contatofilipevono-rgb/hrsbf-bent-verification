# Auditoria finita de punções triortogonais

Python 3.10+ sem dependências. Resultado parcial. Nenhum certificado de gamma < 1 é fornecido. demo.txt é a saída de uma punção independente de controle. O repositório odontológico não participa desta construção.

## Reprodução e formatos

```
python audit.py --demo --full --z8
python audit.py --input gamma.json --full --z8 --export matriz.json --opb distancia.opb
```

JSON admite {"m":12,"modulus":4179,"representatives":[...],"format":"field_elements"} ou {"m":13,"modulus":...,"points":[...]}. No primeiro formato, cada representante é expandido por x -> x². "format":"exponents" interpreta cada índice i como alfa^i. Na lista "points", 0 é sempre o zero do campo. Todos os elementos do campo são inteiros cujos bits codificam coeficientes na base polinomial; alfa é a classe de X, que deve ser primitiva. O polinômio primitivo 0x1053 = 4179 é usado no controle EXT12. Converta previamente se o gerador primitivo usado na sua tabela de exponenciais for diferente. O programa procura o primeiro polinômio primitivo se o campo não for indicado. Use a convenção original para identificar uma punção publicada.

O controle usa as primeiras 35 órbitas completas numa permutação reprodutível dos elementos não triviais do campo. O argumento --full percorre todas as direções da geometria sobre F4 no caso EXT12. Sem --full, o teste para quando uma interseção com pelo menos 8 pontos é encontrada. A busca de planos só se aplica ao EXT12. A geração de matrizes e da instância de decisão vale para ambos os códigos.

As linhas exportadas em hexadecimal usam o índice do ponto como posição do bit. Leia somente as posições físicas listadas em kept, na ordem indicada, para obter uma matriz literal com n colunas. A lista gamma está na ordem dos qubits lógicos. sigma=7 especifica o expoente físico uniforme de T. A opção --z8 testa todas as linhas, todos os pares distintos e todas as trincas distintas na matriz pós-punção. Não execute com python -O.

## Classificação das palavras de peso 16

Considere a convenção por funções de avaliação, com RM(3,12) e todas as componentes binárias de x^e nos 20 expoentes fornecidos. Uma palavra dual de peso 16 está em RM(8,12), portanto seu suporte é um 4-plano afim binário pelo teorema dos pesos mínimos de Reed–Muller. Seja U seu espaço de direções com base u_1,...,u_4 e ponha v_i=(u_j^(2^i))_j. Para um expoente com bits distintos i,j,h,l, a soma de x^e sobre a+U é det(v_i,v_j,v_h,v_l). Ao expandir em quatro variáveis booleanas, só a parte que envolve as quatro variáveis sobrevive à soma; os seus termos são as permutações dos quatro fatores. A identidade independe de a. Testar as componentes binárias é equivalente a testar a soma no corpo.

v_0,...,v_3 são independentes, pois uma relação daria um polinômio linearizado não nulo de grau no máximo 8 com as 16 raízes de U. Escreva v_4=c_0 v_0+c_1 v_1+c_2 v_2+c_3 v_3. Os expoentes 23 (bits 0,1,2,4) e 29 (bits 0,2,3,4) impõem c_3=c_1=0. Logo U é o conjunto completo das raízes de X^16+c_2 X^4+c_0 X. Este polinômio é F4-linear, de modo que U tem dimensão 2 sobre F4.

Reciprocamente, se U tem dimensão 2 sobre F4, escolha sua base binária (a,wa,b,wb), com w de ordem 3. Para cada índice par, v_i pertence ao espaço de dimensão 2 dado por (A,wA,B,wB). Para índices ímpares vale o mesmo com w². Cada um dos 20 expoentes tem três índices de uma paridade e um da outra. O mesmo vale para as rotações binárias. O determinante se anula em todos eles. Os graus até 3 já se anulam sobre U. Assim os suportes são exatamente os planos afins de dimensão 2 sobre F4.

Cada direção tem (16-1)(16-4) bases ordenadas sobre F4. Existem (4096-1)(4096-4) pares independentes no espaço ambiente. Cada direção admite 256 translações distintas. Total: 93.093 direções e 23.831.808 suportes. A enumeração usa as duas linhas da matriz escalonada reduzida sobre F4, o que representa cada direção uma única vez.

Para uma punção de posto pleno, a palavra dual 1_A dá, se A encontra gamma, um Z lógico de peso 16-|A inter gamma|. De fato, a parte física é ortogonal às linhas estabilizadoras e seu síndrome nas linhas lógicas é o indicador da interseção. Assim uma interseção de pelo menos 8 impede dZ >= 9. Uma interseção de 16 impediria o próprio posto pleno. O argumento sobre planos decide apenas a contribuição de palavras duais de peso 16.

## Obstrução por posto em RM(4,13)

Se gamma tem 975 pontos e a restrição tem posto 975, o núcleo de avaliação nos graus até 4 tem dimensão 1093-975=118. O espaço das quadráticas booleanas de grau no máximo 2 que se anulam em gamma tem dimensão no máximo 1. Para provar isso, escalone dois polinômios independentes por uma ordem monomial graduada. Um termo líder de grau 1 sozinho tem 299 múltiplos quadrado-livres de grau até 4. Um termo líder de grau 2 tem 1+11+55=67 múltiplos. Dois termos distintos de grau 2 têm no máximo 11 múltiplos comuns nessa faixa: se compartilham uma variável, sua união tem grau 3; caso contrário a união tem grau 4. Para todo múltiplo quadrado-livre produzido basta multiplicar o polinômio pela parte complementar do monômio; a redução booleana de outros termos não altera esse líder. Termos líderes distintos dão polinômios independentes no núcleo. Dois líderes dariam pelo menos 123 dimensões, impossível. Um termo líder constante corresponderia ao polinômio 1, que não se anula em gamma.

Em particular, gamma não pode ser o conjunto exato de zeros comuns de quaisquer quadráticas binárias. Sem equações não triviais o conjunto seria todo o espaço. Com uma equação independente Q, se o conjunto de zeros for não vazio, o indicador 1+Q tem peso no mínimo 2048 pela distância de RM(2,13). A obstrução não exclui um subconjunto dos zeros nem localizadores de grau superior.

## Instância de distância relativa

Para cada coordenada física use um bit z. Impõe-se soma(z) <= floor(n/k). Cada linha estabilizadora R impõe soma(R_i z_i)=2h_R. Cada linha lógica impõe soma(R_i z_i)=2h_R+l_R, com soma dos l_R >= 1. Cada h_R tem expansão binária com bits suficientes pelo limite de peso. O arquivo OPB contém exatamente essas restrições. Uma solução é uma testemunha de dZ <= floor(n/k). Uma prova verificável de insatisfatibilidade para o arquivo específico prova gamma < 1. O pacote não inclui tal prova nem atribui valor numérico exato a gamma a partir de uma cota unilateral. Para provar dZ exato também é necessária uma testemunha no peso atingido.

Referência para os suportes de peso mínimo: Claude Carlet, Boolean Functions for Cryptography and Coding Theory, seção 4.1, teorema 8, https://www.math.univ-paris13.fr/~carlet/book-fcts-Bool-vect-crypt-codes.pdf .

