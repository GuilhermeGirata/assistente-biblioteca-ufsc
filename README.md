# Assistente de biblioteca com grounding

Trabalho de Engenharia de Contexto e Projetos de GenAI, opção 1 (prompt
engineering, grounding e mitigação de alucinações).

Integrantes: Guilherme Cicarello Girata, João Victor Andrade e Pedro Romero
Massedo.

O assistente tira dúvidas sobre empréstimo e uso das bibliotecas da UFSC usando
apenas um texto de referência, que vai dentro do prompt de sistema. Se a
resposta não está no texto, ele deve dizer que a informação não está disponível.
Não há banco vetorial nem busca na web, e o projeto não é um serviço oficial da
UFSC.

## Arquivos

- `system_prompt.txt`: prompt completo (regras e base de referência). É a
  versão final, a v3.
- `base_referencia.pdf`: o texto da base de referência, em 3 páginas.
- `testes_validacao.md`: relatório de validação, com as perguntas, as respostas
  do modelo e a análise.
- `anexo_rodadas_anteriores.md`: respostas completas das duas primeiras rodadas
  de teste, feitas com as versões v1 e v2 do prompt.
- `perguntas.json`: as cinco perguntas dos testes principais.
- `perguntas_rodada1.json`: perguntas das primeiras rodadas, reaplicadas no v3
  para comparar as versões.
- `prompts/`: versões v1 e v2 do prompt.
- `resultados/`: respostas do modelo, como foram geradas. A execução do v3 com as
  perguntas principais está em `resultados_20261219_172442_234584.md`; o arquivo
  `resultados_20261219_170858_958359.md` é de uma tentativa interrompida e não
  entra na análise.
- `main.py` e `test_main.py`: script que chama a API e testes do script.
- `conferir_citacoes.py`: confere se os trechos entre aspas de um arquivo de
  resultados aparecem literalmente na base (usado na análise do relatório).

## Como reproduzir

É preciso ter Python 3.9 ou superior e uma chave da API da NVIDIA
(build.nvidia.com). Não há dependências para instalar. Na pasta do projeto:

```bash
export NVIDIA_API_KEY="sua_chave"
python3 main.py --testes
```

Se a variável não estiver definida, o programa pede a chave no terminal.
A chave não deve ser salva em nenhum arquivo do projeto.

Outras opções:

```bash
python3 main.py                                      # conversa com o assistente
python3 main.py --testes --repeticoes 3              # cada pergunta 3 vezes (seeds 42, 43 e 44)
python3 main.py --testes --perguntas perguntas_rodada1.json
python3 main.py --testes --inicio 4                  # começa no teste 4
python3 main.py --testes --modelo ID_DO_MODELO       # outro modelo de chat
```

Cada execução com `--testes` cria um arquivo em `resultados/` com data, modelo,
parâmetros, hash do prompt, pergunta, critério, tokens usados e resposta. O
modelo padrão é `nvidia/nemotron-3.5-lightning-30b-a3b`, com temperatura 0,2 e
limite de 16.384 tokens de saída. O modelo gasta muitos tokens antes de entregar
a resposta final (respostas curtas chegaram a usar mais de 3.000), então um
limite baixo pode cortá-la. Respostas cortadas são rejeitadas pelo script.

O prompt e as perguntas são enviados à API da NVIDIA, então não coloque dados
pessoais nas perguntas. Verifique também os limites da sua conta.

Para reproduzir sem o script, use qualquer ferramenta que tenha um campo de
mensagem de sistema: cole o conteúdo de `system_prompt.txt` nesse campo, desative
busca na web e envie cada pergunta de `perguntas.json` em uma conversa nova.

## Testes do script

```bash
python3 -m unittest -v
```

Eles só verificam o script e os arquivos de perguntas. Não chamam a API e não
avaliam as respostas do modelo, que são conferidas à mão (ver
`testes_validacao.md`).
