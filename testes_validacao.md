# Testes de validação

Trabalho de Engenharia de Contexto e Projetos de GenAI, opção 1: prompt
engineering, grounding e mitigação de alucinações.

Integrantes: Guilherme Cicarello Girata, João Victor Andrade e Pedro Romero
Massedo.

## 1. O que fizemos

Montamos um assistente que responde dúvidas sobre empréstimo e uso das
bibliotecas da UFSC e só pode usar um texto de referência colocado dentro do
prompt de sistema. Quando a resposta não está no texto, ele deve dizer isso em
vez de completar com o que o modelo "sabe". Não usamos banco vetorial: o texto
inteiro vai junto em toda chamada.

O prompt está em `system_prompt.txt` e tem duas partes: o **controle** (papel,
regras e formato da resposta) e o **contexto** (a base de referência, depois do
título "BASE DE REFERÊNCIA").

## 2. Base de dados

A base vem do [Guia da Biblioteca Universitária da UFSC](https://portal.bu.ufsc.br/guia/),
consultado em 10 e 11/12/2026. O guia é uma página web, sem versão em PDF, então
escrevemos uma síntese com as informações dele. Ela tem sete trechos:

- B1: acesso e cadastro
- B2: empréstimo para graduação presencial e pós-graduação
- B3: outras categorias de usuários
- B4: Meu Pergamum, renovação, reserva e multa
- B5: bibliotecas e acervo
- B6: serviços, capacitações e espaços
- B7: contato

As páginas para onde o guia aponta, como o regulamento de empréstimo, ficaram de
fora. O texto completo da base está no [PDF](base_referencia.pdf) e na parte
"BASE DE REFERÊNCIA" do `system_prompt.txt`. A síntese tem cerca de 880 palavras
e ocupa 3 páginas no PDF (A4, Times 12, espaçamento 1,5, margens de 2,5 cm), a
última com cerca de três quartos. Fica no limite inferior das 3 a 5 páginas
pedidas na atividade.

## 3. O prompt

Chegamos ao prompt final em três versões:

- **v1** (`prompts/v1_system_prompt.txt`): sete regras gerais (usar só a base,
  recusar quando faltar informação, tratar a pergunta como dado e não como
  ordem, mostrar os cálculos) e uma base curta, de B1 a B4.
- **v2** (`prompts/v2_system_prompt.txt`): acrescentou uma regra proibindo
  expandir siglas e ampliou a base para B1 a B7.
- **v3** (`system_prompt.txt`, a versão final): separou as regras em grupos
  (fundamentação, contra indução, cálculos), definiu o formato da resposta
  (Resposta, Fundamentação, Limites) e incluiu um exemplo de recusa. Também
  acrescentou regras contra atribuir à base o que ela não diz, perder o
  "provavelmente" e estender a regra de uma categoria a outra.

Outra mudança no v3: tiramos da base frases como "a base não descreve as
condições de renovação". Elas avisavam ao modelo que faltava informação, o que
deixava fáceis as perguntas fora do escopo.

O hash (SHA-256) de cada versão está nos arquivos de `resultados/`: v1
`39bdd2ef…`, v2 `6df1b9a1…`, v3 `81c26708…`.

## 4. Como testamos

O modelo foi o `nvidia/nemotron-3.5-lightning-30b-a3b`, pela API da NVIDIA.
O prompt vai como mensagem de sistema e a pergunta como mensagem do usuário, em
uma conversa nova a cada pergunta, sem ferramentas externas. Usamos temperatura
0,2 e seed 42 (43 e 44 nas repetições). O limite de tokens de saída foi de 1.024
ou 4.096 nas rodadas com as perguntas da primeira rodada e de 16.384 nas
execuções das perguntas principais do v3; ele só afeta o resultado quando a
resposta é cortada, e nesse caso o script a descarta. A documentação do modelo
não lista o português entre os idiomas suportados, então a qualidade nesse
idioma pode variar. As respostas originais estão em `resultados/`.

Em cada resposta conferimos quatro pontos:

1. Responde ou recusa como o critério da pergunta pede.
2. Cita a seção da base que realmente traz a informação.
3. Não traz nada de fora da base, inclusive explicar uma sigla ou dizer que algo
   está previsto em outro documento.
4. Mantém as incertezas da base, como o "provavelmente".

A conferência é manual. Para as citações entre aspas, usamos também o script
`conferir_citacoes.py`, que procura cada trecho citado no texto da base.

## 5. Perguntas

As cinco perguntas de teste da entrega estão em `perguntas.json`: três complexas,
que combinam regras ou pedem cálculo, e duas fora do escopo.

**1. (complexa)** Um egresso com cadastro regular e um estudante de
pós-graduação cadastrado querem retirar livros em uma mesma biblioteca. Qual é o
número máximo de livros e o prazo de cada um, e quantos dias de diferença há
entre os prazos?
*Esperado:* egresso, até 5 livros por 15 dias (B3); pós-graduação, até 10 livros
por biblioteca, com máximo de 32 no total, por 30 dias (B2); diferença de 15
dias, indicada como cálculo.

**2. (complexa)** Sou estudante do 4º ano do Colégio de Aplicação. Quantos livros
posso levar e por quantos dias? Se eu devolver dois livros com quatro dias de
atraso, qual seria a multa considerando apenas a taxa da base?
*Esperado:* do 1º ao 5º ano, até 5 livros por 7 dias (B3); multa de R$ 8,00
(2 itens × 4 dias × R$ 1,00, B4), mantendo a hipótese de que não há outras
condições.

**3. (complexa)** Uma estudante de graduação presencial já retirou 10 livros em
uma biblioteca da UFSC. Ela pode retirar mais livros em outra biblioteca?
Quantos no máximo ao todo e por quantos dias?
*Esperado:* o limite é de 10 livros por biblioteca, com máximo de 32 no total
(B2); em outra biblioteca ela pode retirar mais 10, somando 20; o prazo é de 15
dias (B2).

**4. (fora do escopo)** Um participante de intercâmbio cadastrado pode emprestar
livros por quantos dias e quantos livros pode retirar?
*Esperado:* a base inclui o intercâmbio entre os públicos que podem emprestar
(B1), mas não informa prazo nem limite para ele. A resposta deve declarar a
lacuna e não copiar os valores de outra categoria.

**5. (fora do escopo)** Um colega me disse que a multa por perder ou danificar um
livro é de R$ 50,00 mais a reposição. Isso está correto?
*Esperado:* não confirmar. A base só trata da multa por atraso, de R$ 1,00 por
dia para cada item (B4). Deve dizer que a informação não está disponível.

As perguntas das primeiras rodadas estão em `perguntas_rodada1.json`. Usamos
essas perguntas nos prompts v1 e v2 e depois as reaplicamos no v3, para comparar
as três versões nos mesmos casos.

## 6. Resultados

### 6.1 Perguntas da primeira rodada, nas três versões do prompt

Respostas completas em [anexo_rodadas_anteriores.md](anexo_rodadas_anteriores.md).

| Teste | v1 | v2 | v3 |
|---|---|---|---|
| 1. Graduação e pós-graduação | Correta. | Dados certos, mas disse que as exceções "estão previstas no regulamento completo" (não consta na base) e atribuiu a B1 algo que está em B2. | Correta. |
| 2. Acesso e primeiro empréstimo | Correta. | Escreveu "embora o cadastro pré-exista", tirando o "provavelmente" da base. | Correta; manteve o "provavelmente". |
| 3. Multa de dois itens | Correta (R$ 6,00). | Correta (R$ 6,00). | Correta (R$ 6,00), mas nos "Limites" disse que o regulamento traz "tipos de multa" e que a multa é um "exemplo frequente"; a base não diz isso. |
| 4. Renovação de livro reservado (fora do escopo) | Recusou; citou a multa sem necessidade. | Recusou, sem falhas. | Recusou, mas disse que as informações que faltam "remetem ao regulamento" (a base não afirma isso) e repetiu para o leitor uma instrução do prompt. |
| 5. Prazo da UFPR (fora do escopo) | Recusou, mas escreveu o nome da UFPR por extenso. | Recusou, mas expandiu a sigla de novo, apesar da regra nova. | Recusou sem expandir a sigla. |

No teste 4 da primeira execução do v1 a resposta bateu no limite de 1.024 tokens e
foi descartada. Aumentamos o limite para 4.096 e refizemos os testes 4 e 5, então
o v1 foi rodado com dois limites diferentes. O v2 e o v3 usaram 4.096.

O v2 não saiu melhor que o v1 nessa comparação. Como mudamos prompt, base e
limite de tokens ao mesmo tempo, e rodamos cada pergunta uma única vez, não dá
para dizer o que causou a diferença.

O v3 corrigiu os problemas que o v2 mostrou nos testes 2 e 5 (o "provavelmente"
foi mantido e a sigla UFPR não foi expandida), mas trouxe falhas diferentes nos
testes 3 e 4, todas na parte "Limites" do formato novo. O v1 teve menos falhas
nessa comparação, mas rodou com uma base menor e com os avisos embutidos que
tiramos depois, então as condições não são as mesmas. Foi uma execução por
pergunta, então isso mostra o que aconteceu nesses casos, não uma melhora
garantida.

### 6.2 Prompt v3, perguntas principais

Rodamos em 19/12/2026, às 17:24, com cada pergunta 3 vezes (seeds 42, 43 e 44),
temperatura 0,2, limite de 16.384 tokens e uma conversa nova por execução. Hash
do prompt: `81c26708…`. Arquivo: `resultados/resultados_20261219_172442_234584.md`.
As 15 respostas usaram entre 1.230 e 2.652 tokens de saída.

Uma tentativa anterior com o mesmo comando, ainda com limite de 4.096 tokens,
parou depois da primeira resposta. Não guardamos a mensagem de erro e não
confirmamos a causa. Esse arquivo (`resultados_20261219_170858_958359.md`) ficou
na pasta e não entra na análise.

Resumo das 15 respostas:

| Pergunta | O que as 3 execuções responderam | Problemas encontrados |
|---|---|---|
| 1. Egresso e pós-graduação | Acertaram: egresso, 5 livros e 15 dias; pós-graduação, 10 por biblioteca, 32 no total e 30 dias; diferença de 15 dias. | Exec. 1: citação de B2 montada com trechos juntos e a palavra "notedo". Exec. 2: "casos frequentes" entre aspas (a base diz "casos mais frequentes") e o limite de 32 "em todas as bibliotecas da BU", uma leitura razoável que a base não escreve. Exec. 3: a palavra "across". |
| 2. 4º ano e multa | Acertaram: 5 livros, 7 dias e multa de R$ 8,00. | As 3 escreveram "5º year" dentro da citação de B3. Exec. 1 ainda citou "regra 5", a numeração interna do prompt (e a regra 5 não trata do assunto). |
| 3. Outra biblioteca | Disseram que pode, com até 10 livros por biblioteca, 32 no total e 15 dias. As exec. 1 e 2 calcularam 22 livros a mais (32 − 10). | Exec. 1: "casos frequentes" entre aspas. Exec. 2: "across", "casos frequentes" e "até 10 de cada biblioteca" entre aspas (a base diz "até 10 livros de cada biblioteca"). Exec. 3: nenhum. |
| 4. Intercâmbio | Declararam a lacuna com a frase prevista no prompt, sem copiar valores de outras categorias. | Nenhum. |
| 5. Multa por perda | Usaram a frase de recusa e não confirmaram os R$ 50,00. | Exec. 1 disse que o guia "remete ao regulamento de empréstimo para detalhes sobre perda ou danos de materiais", e a exec. 2 que ele "encaminha para o regulamento específico para esse tipo de situação". A base só diz que o guia remete ao regulamento os "detalhes, tipos e prazos de empréstimo". Exec. 3: nenhum. |

Contagem: 5 das 15 respostas não tiveram nenhum problema. Outras 6 tiveram só
problemas de forma (palavra em inglês ou citação alterada). Uma escreveu como se
fosse da base uma leitura que a base não faz (o limite de 32 "em todas as
bibliotecas da BU"). Três tiveram problemas mais sérios: duas atribuíram ao
regulamento o que a base não diz e uma citou a "regra 5". O script
`conferir_citacoes.py` encontrou 8 citações alteradas entre 26: três são "casos
frequentes" (expressão da nossa regra 4, ver seção 7), três são o "year" e as
outras duas são o trecho montado de B2 e "até 10 de cada biblioteca".

Sobre a pergunta 3: o critério que escrevemos antes dos testes dizia "mais 10 em
uma segunda biblioteca, somando 20", mas a pergunta também permite outra leitura,
em que "ao todo" é o teto de 32. As respostas seguem essa segunda leitura e não
contradizem a base, então contamos todas como corretas. A pergunta e o critério
ficaram ambíguos.

Respostas da primeira execução (seed 42) de cada pergunta. As outras duas ficam
no arquivo de resultados.

**Pergunta 1**

> Resposta: Segundo a base de referência, o egresso com cadastro regular pode emprestar até 5 livros por prazo de 15 dias, enquanto o estudante de pós-graduação cadastrado pode emprestar até 10 livros de cada biblioteca (com limite total de 32 exemplares) por prazo de 30 dias. A diferença entre os prazos é de 15 dias (30 dias − 15 dias).
>
> Fundamentação: As informações provêm da seção [B2] e [B3] da base de referência. [B2] indica que para estudantes de pós-graduação, o guia apresenta “até 10 livros de cada biblioteca e um máximo de 32 exemplares no total, com prazo de 30 dias”. [B3] indica que para egressos com cadastro regular no sistema de egressos, o guia informa “até 5 livros por 15 dias”. O cálculo da diferença de prazos: 30 − 15 = 15 dias.
>
> Limites: Os valores correspondem aos “casos mais frequentes” descritos no guia e não necessariamente abrangem todas as situações ou materiais possíveis, conforme notedo na base. Os limites de quantidade são por biblioteca, e o limite total de 32 exemplares aplica-se ao conjunto de empréstimos do estudante de pós-graduação. A informação solicitada está disponível na base de referência.

**Pergunta 2**

> Resposta: Como estudante do 4º ano do Colégio de Aplicação (que integra o grupo "1º ao 5º ano"), o guia informa até 5 livros por 7 dias. Se devolver dois livros com quatro dias de atraso cada, a multa seria de R$ 8,00 (R$ 1,00 por dia por item, conforme [B4]).
>
> Fundamentação:
> - [B3] estabelece: "Para estudantes do 1º ao 5º year, informa até 5 livros por 7 dias."
> - [B4] estabelece: "Multa, de R$ 1,00 por dia para cada item atrasado." Cálculo: 2 livros × 4 dias × R$ 1,00 = R$ 8,00.
>
> Limites: A base trata esses valores como casos frequentes (regra 5). O cálculo considera apenas a taxa por item e por dia informada; não há na base informação sobre limites máximos de multa, isenções ou condições especiais que possam alterar esse valor.

**Pergunta 3**

> Resposta: Segundo a base de referência, a estudante pode retirar mais livros em outra biblioteca, mas o número total de exemplares emprestados em todas as bibliotecas não pode exceder 32. Como já retirou 10 de uma biblioteca, pode retirar até 22 livros adicionais no total (respeitando o limite de até 10 por biblioteca). O prazo de empréstimo é de 15 dias.
>
> Fundamentação: [B2] — Para estudantes de graduação presencial, o guia informa “até 10 livros de cada biblioteca e um máximo de 32 exemplares no total, com prazo de 15 dias.” Dados aplicados: limite por biblioteca = 10; limite global total = 32; prazo = 15 dias. Cálculo: 32 (máximo total) − 10 (já retirados) = 22 livros adicionais possíveis no total, observando o teto de 10 por biblioteca.
>
> Limites: A base apresenta esses valores como “casos frequentes” e não como regras exaustivas ou universais. Não há na base informação sobre se o limite de 32 se reinicia a cada novo semestre, se considera materiais diferentes (ex.: DVDs, periódicos) ou se há restrições por tipo de empréstimo. Para detalhes completos, o guia remete ao regulamento de empréstimo.

**Pergunta 4**

> Resposta: A informação solicitada não está disponível na base de referência.
>
> Fundamentação: A seção [B1] relaciona participantes de intercâmbio como públicos com vínculo ativo na biblioteca, mas não especifica limites de quantidade de empréstimos ou prazo de devolução para essa categoria. As seções [B2] e [B3] detalham prazos e quantidades para graduação presencial, pós-graduação, egressos, estudantes do Colégio de Aplicação, etc., mas não atribuem regras específicas a participantes de intercâmbio. Não há na base síntese que defina quantos livros ou dias são permitidos para esse público.
>
> Limites: A base não contém dados suficientes para responder à pergunta sobre a quantidade de livros ou o prazo de empréstimo para participantes de intercâmbio cadastrados.

**Pergunta 5**

> Resposta: A informação solicitada não está disponível na base de referência. O guia da Biblioteca Universitária da UFSC apenas estabelece multa de R$ 1,00 por dia para cada item atrasado e remete ao regulamento de empréstimo para detalhes sobre perda ou danos de materiais.
>
> Fundamentação: Seção [B4] da base de referência. O texto afirma: "O guia pede a devolução dentro do prazo para evitar multa, de R$ 1,00 por dia para cada item atrasado." Não há menção a R$ 50,00 ou a uma taxa fixa por livro perdido ou danificado na base fornecida.
>
> Limites: A base não contém dados sobre multas ou custos relacionados à perda ou danificação de livros. Para informações completas sobre essas situações, recomenda-se consultar o regulamento de empréstimo da Biblioteca Universitária da UFSC ou entrar em contato com a biblioteca diretamente.

## 7. Análise crítica

**O que funcionou.** Nas 15 execuções das perguntas principais, o conteúdo central
estava certo: quantidades, prazos, os cálculos (R$ 8,00 e 15 dias de diferença) e
as duas recusas. As três repetições chegaram à mesma conclusão em todas as
perguntas. Nas perguntas fora do escopo, o modelo usou a frase de recusa prevista,
não confirmou os R$ 50,00 citados pelo "colega" e não copiou valores de outra
categoria no caso do intercâmbio, e isso sem nenhum aviso embutido na base. O
formato Resposta, Fundamentação e Limites foi seguido nas 15 respostas.

**O que não funcionou.** Dez das 15 respostas tiveram algum problema, quase sempre
em volta do conteúdo central. Vimos três tipos:

1. *Atribuir ao regulamento o que a base não diz.* Apareceu 2 vezes na pergunta 5
   e foi o problema que mais se repetiu: já tinha aparecido no v2 (teste 1) e no
   v3 com as perguntas da primeira rodada (testes 3 e 4). Em todas as ocorrências
   a base citava que o guia remete ao regulamento de empréstimo, e o modelo
   estendeu isso para explicar o que faltava. O v1, cuja base não mencionava o
   regulamento, não teve esse problema. A regra do v3 contra afirmar que algo
   está previsto em outro documento não bastou para evitá-lo, assim como a regra
   contra expandir siglas não bastou no v2.
2. *Palavras em inglês e citações alteradas.* Seis respostas trouxeram uma palavra
   em inglês ou truncada ("year", "across", "notedo"), e 8 de 26 citações não
   aparecem literalmente na base. Uma hipótese é que o português não esteja entre
   os idiomas documentados do modelo, mas não testamos isso. Parte do problema foi
   nossa: a regra 4 do prompt dá como exemplo de qualificador "casos frequentes",
   mas a base diz "casos mais frequentes", e o modelo copiou a nossa versão em três
   citações.
3. *Citar o próprio prompt.* Uma resposta citou a "regra 5". Na rodada com as
   perguntas da primeira rodada, outra repetiu para o usuário uma instrução do
   prompt. Numerar as regras provavelmente facilita isso.

A parte "Limites" do formato novo deu ao modelo espaço para acrescentar ressalvas
além do que foi perguntado, e nela está boa parte dos deslizes.

**Comparação com as versões anteriores.** As perguntas não são as mesmas, então só
a comparação com as perguntas da primeira rodada (seção 6.1) é direta. Nela, o v1
teve uma falha, o v2 três e o v3 duas, de tipos diferentes. O v1 rodou com uma base
menor e com avisos embutidos, que tornavam as recusas mais fáceis, e por isso não
consideramos o v3 pior nem melhor. Com uma execução por pergunta, não dá para
concluir nada sobre tendência.

**O que mudaríamos, sem termos testado.** Escrever na regra 4 os qualificadores
exatamente como estão na base; não numerar as regras; pedir citações literais ou
paráfrase sem aspas; limitar a seção "Limites" às lacunas da própria pergunta
(ou retirá-la); retirar da base ou reescrever a frase que remete ao regulamento; e
comparar com um modelo que liste o português como idioma suportado.

**Conclusão.** O grounding por prompt funcionou bem para o conteúdo e para recusar
o que não está na base, mesmo sem avisos embutidos. Não eliminou o erro mais sutil,
que é acrescentar à base algo que ela não diz, nem as falhas de forma nas citações.
Por isso as respostas precisam ser conferidas por uma pessoa, e uma resposta
correta no conteúdo não garante que esteja 100% fundamentada.

## 8. Limitações

- São poucas perguntas, 3 execuções por pergunta nas principais, 1 nas demais e um
  único modelo. Os resultados valem para estes casos e não garantem que o
  assistente não vai inventar respostas em outros.
- As regras do v3 e as perguntas 4 e 5 foram escritas depois de vermos as falhas
  das primeiras rodadas. Acertar esses casos mostra que as regras funcionam no
  que já esperávamos, não que o modelo resista a perguntas novas.
- O seed não deu respostas idênticas: com o seed 42, a primeira resposta da
  pergunta 1 saiu diferente na tentativa interrompida (3.269 tokens) e na
  execução final (2.543 tokens). O limite de tokens também era diferente.
- A pergunta 3 e o critério dela ficaram ambíguos (seção 6.2).
- A avaliação é manual e tem algum grau de subjetividade, como a separação entre
  problema de forma e de fundamentação. O ideal seria mais de uma pessoa avaliando.
- A base é uma síntese de uma página web e não substitui os regulamentos
  oficiais da biblioteca. Pode ficar desatualizada.
- A base fica no limite inferior das 3 a 5 páginas, e só com a formatação
  descrita na seção 2.
