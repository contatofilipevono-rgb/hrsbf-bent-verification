# Código CSS binário zero-Clifford de parâmetros [[7165,1027,7]]

A punção parte do código binário de avaliação RM(4,13) de comprimento 8192. As 79 órbitas de Frobenius de tamanho 13 estão em puncture.json; a máscara polinomial é 8219 e a classe de t é o elemento primitivo. Os índices físicos são os pontos não puncionados em ordem numérica. As quatro órbitas acrescentadas à seleção original de 75 são as geradas pelos inteiros **2, 33, 448, 819**. O novo conjunto tem 1027 pontos.

## Matriz e ação transversal

Avaliam-se todos os monômios booleanos quadrado-livres de grau até 4, incluindo 1. O escalonamento na punção põe as primeiras 1027 linhas em forma identidade naquelas colunas e zera as últimas 66. As restrições às 7165 posições físicas são GL e GS, respectivamente. Os postos verificados do pai, da restrição à punção e das linhas físicas são 1093, 1027 e 1093. Os estabilizadores X são gerados por GS, e os estabilizadores Z são o ortogonal de todas as linhas físicas.

matrix.npz contém as duas matrizes em GL_packed e GS_packed, com 1027 e 66 linhas. Para obter cada matriz binária física: np.unpackbits(arquivo['GL_packed'],axis=1,bitorder='little')[:,:7165] e analogamente para GS_packed. keep mapeia cada posição física ao inteiro do corpo; gamma ordena os qubits lógicos; sigma contém 7165 entradas iguais a 7, que representa -1 em Z/8Z.

Na matriz pai, cada linha monomial tem peso 2^(13-r), r<=4. O produto de duas linhas tem grau <=8 e peso divisível por 4; o produto de três tem grau <=12 e peso par. A expansão inteira do peso de uma soma binária prova 8-divisibilidade pelo critério das interseções. Com a identidade na punção, o peso físico de qualquer combinação de linhas é congruente ao negativo do peso do rótulo lógico módulo 8. Logo T-dagger aplicado fisicamente implementa T em cada qubit lógico, sem correção de Clifford.

Na própria matriz física, conferiram-se diretamente 1093 equações de linha, 596778 de pares distintos e 217028266 de trincas distintas. Os pesos são 7 módulo 8 nas linhas lógicas e 0 nas estabilizadoras. As interseções têm peso 0 módulo 4 nos pares e 0 módulo 2 nas trincas.

## Testemunha para a cota superior

O 5-plano em witness7.json contém 25 pontos puncionados e sete físicos. Esses sete inteiros são 104, 1376, 1496, 3436, 4558, 6824, 8096. Seu indicador tem síndrome zero nas 66 linhas GS e síndrome de peso 25 nas 1027 linhas GL. Assim é um Z lógico não trivial. Isto certifica dZ <= 7.

## Prova de exclusão de pesos até 6

Se h(x) é a coluna de GS no ponto físico x, qualquer Z lógico exige soma nula das colunas em seu suporte. O teste certifica a propriedade mais forte de que o núcleo inteiro não tem vetores não nulos até peso 6. O Frobenius permuta as coordenadas físicas e preserva o núcleo porque é F2-linear, preserva RM(4,13) e preserva o conjunto da punção. Pode-se portanto testar qualquer conjugado de uma relação. Projeções lineares dos síndromes são usadas somente como testes exatos de igualdade. Se um teste projetado dá ausência de colisões, a ausência no espaço completo segue imediatamente. As seis linhas invariantes e as 64 linhas de projeção juntas têm posto exatamente 66.

**Pesos 1 a 4.** Nenhuma coluna projetada é zero; as colunas são distintas. Nenhuma coluna é igual a uma soma de par, e os 25.665.030 pares não ordenados têm somas distintas. Five.cs usa uma tabela completa e uma consulta exata: o filtro de bits pode antecipar uma resposta negativa, mas toda resposta positiva passa ainda por busca binária.

**Peso 5.** Uma relação implicaria igualdade entre uma soma tripla e uma soma de par. Dê a cada órbita uma de duas cores, alternando as órbitas ordenadas. Entre cinco pontos há três de mesma cor. Escolha a órbita de menor representante desses três e gire um de seus pontos ao representante pelo Frobenius. Enumeram-se todos os pares de outros pontos de mesma cor nas órbitas permitidas, inclusive na órbita da âncora. Foram feitas 1.195.730.944 consultas sem nenhuma igualdade.

**Peso 6.** Uma relação implica que duas triplas disjuntas têm a mesma soma de colunas. Enumeram-se todas as órbitas de triplas não ordenadas. Apenas os pontos 0 e 1 são fixos; como a ordem do grupo é o primo 13, toda tripla tem órbita de tamanho 13. Existem exatamente C(7165,3)/13 = 4.713.810.510 órbitas, que representam 61.279.536.630 triplas.

Para escolher um representante da tripla, leva-se à posição mínima um ponto da menor órbita não fixa presente. Quando há mais de uma escolha, usa-se a menor tripla ordenada entre as escolhas. Uma contagem final confirma a cardinalidade exata. Cada síndrome tem seis bits invariantes, que permitem uma partição em 64 classes. Para orientar o restante, lê-se um bit da projeção nos 13 conjugados. Quando essa sequência é aperiódica, sua menor rotação é única. Quando é constante, toma-se a menor projeção de 64 bits nas 13 rotações e compara-se também o primeiro conjugado aos demais. Assim uma igualdade de síndromes entre triplas distintas produziria uma colisão entre órbitas ou uma colisão interna. Para economizar memória, cada classe é dividida em quatro por dois bits da chave canônica. A sondagem linear da tabela compara a chave inteira, inclusive no tratamento separado da chave zero.

A versão independente em numpy_distance.py usa uma coluna fictícia zero além das 7165 reais e compara as somas de todas as triplas aumentadas. Uma relação real de peso ímpar até 5 pode ser completada pela coluna zero; uma relação de peso par até 6 não precisa dela. Um suporte par de tamanho 2, 4 ou 6 pode ser repartido em duas metades e completado dos dois lados por índices comuns até obter triplas distintas. Ao contrário do caminho rápido, a versão NumPy usa diretamente o mínimo das 13 projeções e ordena as chaves em disco. A única tripla fixa é a dos três pontos fixos aumentados. Se uma tripla não fixa tiver síndrome igual ao seu conjugado por alguma potência não trivial, a primalidade de 13 implica invariância por uma rotação simples, que o teste detecta.

## Distância quântica e expoente

Cada linha lógica tem produto interno 1 consigo mesma; todos os produtos internos entre linhas distintas e os autoprodutos das linhas estabilizadoras são zero. Por isso cada representante de um X lógico, na soma das linhas de GL e GS com pelo menos um coeficiente lógico não nulo, também pertence ao conjunto de Z lógicos. Assim dX >= dZ, e a distância CSS é dZ. O valor exato de dX não foi calculado.

O produto 1027 x 7 é 7189, excedendo 7165 por 24. O expoente exato é log(7165/1027)/log(7) = 0,9982815143221168... .

## Reprodução

Extraia o ZIP antes de executar. Python 3.10 ou mais recente, com NumPy. O caminho rápido requer também o executável pwsh (PowerShell 7). Não use python -O.

```text
python verify.py --backend fast
python verify.py --backend numpy
```

Escolha uma das linhas. A segunda usa somente Python e NumPy e requer mais tempo. O verificador reconstrói as matrizes, compara com o arquivo entregue, testa diretamente Z8, verifica a testemunha e executa a enumeração. A opção --workers 2 reduz a memória do caminho rápido. O diretório originais contém os dois candidatos anteriores e suas auditorias. Este resultado não afirma minimalidade de comprimento ou ineditismo bibliográfico.


## Execução registrada

As 256 partições do caminho rápido terminaram sem colisões internas ou entre órbitas. A verificação independente NumPy foi executada na classe invariante 0, onde cobriu 957.735.870 triplas aumentadas, sem colisão. O comando NumPy completo está disponível para reprodução independente. Os contadores e os hashes das matrizes estão em resultado.json.
