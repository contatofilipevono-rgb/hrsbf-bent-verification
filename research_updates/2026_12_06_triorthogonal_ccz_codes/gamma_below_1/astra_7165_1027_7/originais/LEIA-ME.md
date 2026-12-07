# Auditoria dos dois candidatos originais

Os inteiros e os expoentes da solicitação geram exatamente as mesmas órbitas, conferidas por rebuild.py. Todos os índices físicos nos exemplos são inteiros do corpo, na convenção original.

EXT12: 93.093 direções, 23.831.808 planos sobre F4. 1.035 têm interseção 8 e 104 têm interseção 9, que é o máximo. O Z físico [223,757,1553,2658,3166,3244,3700] tem síndrome estabilizador nulo e lógico não nulo. O verificador Five deu 6.754.650 pares distintos e 181.836.306 triplas testadas, zero colisões. Assim 6 <= dZ <= 7. O censo de pesos 16 usa o teorema e a prova em geometria_EXT12.md.

RM(4,13) original: 26.038.936 pares, 1.221.830.801 triplas no teste de pesos <=5, zero colisões. No teste de peso 6, 4.817.203.160 órbitas de triplas físicas, zero colisões entre órbitas e internas. Portanto dZ >= 7. O censo dos 5-planos encontra 1.378 com interseção 21 e 78 com interseção 22. Nenhum acima. Um Z físico de peso 10 tem suporte [104,1376,1496,2268,2830,3436,4470,4558,6824,8096]. Assim 7 <= dZ <= 10. O alvo dZ >= 8 permanece aberto para essa punção. O teste CP-SAT de 90 segundos retornou UNKNOWN.

## Por que o censo dos 5-planos é completo na faixa indicada

Um 5-plano com t >= 21 pontos contém um 4-plano com pelo menos 12 deles. Para t >= 23 isso segue por bissecção; para t = 21 ou 22 use a identidade de Parseval: para um subconjunto de t pontos em F2^j, a média dos quadrados dos coeficientes de Walsh não triviais do indicador é t(2^j-t)/(2^j-1). As duas metades de uma bissecção têm tamanhos (t +/- W)/2. Um 4-plano com pelo menos 12 pontos tem no máximo 4 ausências, que cabem num hiperplano afim; o hiperplano oposto é um 3-plano completo.

Flats.cs enumera todos os 2-planos completos por pares de diferença comum e todos os 3-planos completos por pares de 2-planos paralelos. Os três vetores ordenados mínimos independentes dão a direção sem duplicatas. Entre os conjugados de um 3-plano basta manter um com mínimo coordenado global mínimo; empates são permitidos. O programa estende por cosets paralelos aos 4-planos com pelo menos 12 pontos e destes aos 5-planos com pelo menos 21, reinserindo todos os conjugados. Foram contados 137.761 3-planos completos, 11.157 após o filtro com empates, 99.703 4-planos distintos visitados e 1.456 5-planos densos.

## Palavras duais de peso menor que 64 no RM original

Pela classificação de Kasami–Tokura, as palavras de RM(8,13) com peso estritamente entre 0 e 64 são indicadores de 5-planos, diferenças simétricas de dois 5-planos, ou um produto de seis coordenadas afins independentes por uma forma quadrática hiperbólica em seis das sete coordenadas restantes (posto seis). A última forma tem peso 56 em um 7-plano e uma direção de período não nula.

Cada 5-plano retém pelo menos 10 pontos físicos. Para que a diferença simétrica tenha no máximo 7, a interseção deve conter pelo menos 7 pontos físicos, portanto é de dimensão >=3. Dimensão 4 devolve um 5-plano. Para dimensão 3, a diferença tem peso pai 48 e ao menos um dos dois planos deve ter >=21 pontos puncionados. second.py testa todos esses planos, todas as suas interseções possíveis de dimensão 3, e as três classes paralelas que completam o segundo plano. Só 31 interseções exigem o teste final após as cotas, módulo Frobenius. Nenhuma extensão dá resíduo <=7. Interseções de dimensão <=2 já dão pelo menos 20-8=12 coordenadas físicas.

Para o posto seis, 56 pontos periódicos formam 28 pares. Se sobram <=7 pontos físicos, pelo menos 21 pares estão inteiramente na punção. Para cada direção v do período tome no quociente por <v> os pontos cujas duas pré-imagens pertencem a Gamma. Um 6-plano do quociente teria então pelo menos 21 desses pontos. Parseval na bissecção garante uma cadeia de subespaços de dimensões 5,4,3,2 com ocupações pelo menos 13,8,6,4: para cada dimensão a maior metade é >=(t+ceil_paridade(sqrt(t(2^j-t)/(2^j-1))))/2, usando o próximo inteiro com paridade t. Para aplicar os limiares a conjuntos maiores, basta selecionar exatamente o número mínimo de pontos. Periods.cs enumera cada nível pelo acréscimo de todas as classes paralelas que atinjam o próximo limiar. Inclui classes vazias quando o limiar já foi atingido. Para as 631 direções representantes, os totais visitados das dimensões 2 a 6 são 74.191, 31.047, 45.923, 0, 0. Assim, qualquer obstrução de peso físico 7 no original precisaria de uma palavra pai de peso >=64.

Fonte da classificação: Kasami e Tokura, On the weight structure of Reed-Muller codes, https://cir.nii.ac.jp/crid/1870302167870395904 .

## Reprodução

Em um diretório de trabalho gravável com estes arquivos, execute python rebuild.py 12 e python rebuild.py 13 para reconstruir as matrizes e instâncias OPB. Depois python prep.py 12, python prep.py 13 e python prep6.py geram os dados de síndrome. Em PowerShell 7, fixe [Environment]::CurrentDirectory=(Get-Location).Path. Compile as classes com Add-Type -Path ./Nome.cs -CompilerOptions /optimize. Rode [Five]::Verify('columns12.txt'), [Five]::Verify('columns13.txt'), [Six]::Verify('six_input.txt',0,1024,6), [Flats]::Verify('points13.txt') e [Periods]::Verify('points13.txt'). Depois de Flats, python second.py confere o peso 48 e a testemunha de peso 10. As instâncias OPB geradas não constituem certificados de insatisfatibilidade.

