import argparse
import datetime
import getpass
import hashlib
import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.request


ROOT = Path(__file__).resolve().parent
URL = "https://integrate.api.nvidia.com/v1/chat/completions"
MODELO_PADRAO = "nvidia/nemotron-3.5-lightning-30b-a3b"
PERGUNTAS_PADRAO = "perguntas.json"
MAX_TOKENS = 16384
TIMEOUT = 300
TEMPERATURA = 0.2
SEED_INICIAL = 42
MAX_REPETICOES = 5


def carregar_cenarios(caminho):
    dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
    cenarios = dados.get("cenarios") if isinstance(dados, dict) else None
    if not isinstance(cenarios, list) or len(cenarios) != 5:
        raise ValueError("O arquivo de perguntas deve conter exatamente 5 cenários.")
    for posicao, cenario in enumerate(cenarios, 1):
        campos_validos = isinstance(cenario, dict) and all(
            isinstance(cenario.get(campo), str) and cenario[campo].strip()
            for campo in ("tipo", "pergunta", "criterio")
        )
        if not campos_validos or cenario.get("id") != posicao:
            raise ValueError(f"Cenário {posicao} inválido: informe id, tipo, pergunta e criterio.")
    return cenarios


def consultar(chave, modelo, prompt, pergunta, seed=SEED_INICIAL):
    corpo = {
        "model": modelo,
        "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": pergunta},
        ],
        "temperature": TEMPERATURA,
        "max_tokens": MAX_TOKENS,
        "seed": seed,
        "stream": False,
    }
    requisicao = urllib.request.Request(
        URL,
        data=json.dumps(corpo).encode("utf-8"),
        headers={"Authorization": f"Bearer {chave}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(requisicao, timeout=TIMEOUT) as resposta:
            dados = json.load(resposta)
    except urllib.error.HTTPError as erro:
        raise RuntimeError(f"A API NVIDIA retornou HTTP {erro.code}. Verifique a chave, o modelo e os limites da conta.") from erro
    except urllib.error.URLError as erro:
        raise RuntimeError(f"Falha de conexão com a API NVIDIA: {erro.reason}") from erro
    except OSError as erro:
        raise RuntimeError(f"Falha na comunicação com a API NVIDIA: {erro}") from erro
    except (ValueError, UnicodeDecodeError) as erro:
        raise RuntimeError("A API NVIDIA retornou uma resposta JSON inválida.") from erro

    try:
        escolha = dados["choices"][0]
        conteudo = escolha["message"]["content"]
        motivo = escolha["finish_reason"]
    except (KeyError, IndexError, TypeError) as erro:
        raise RuntimeError("A resposta da API não contém o conteúdo esperado.") from erro
    if motivo == "length":
        raise RuntimeError(
            f"A resposta atingiu o limite de {MAX_TOKENS} tokens e pode estar incompleta."
        )
    if motivo != "stop":
        raise RuntimeError(f"A resposta não terminou normalmente (finish_reason: {motivo}).")
    if not isinstance(conteudo, str) or not conteudo.strip():
        raise RuntimeError("A API retornou uma resposta vazia.")
    uso = dados.get("usage")
    return conteudo, dados.get("model", modelo), uso if isinstance(uso, dict) else {}


def formatar_tokens(uso):
    return "/".join(str(uso.get(campo, "?")) for campo in ("prompt_tokens", "completion_tokens", "total_tokens"))


def executar_testes(chave, modelo, prompt, cenarios, origem, inicio=1, repeticoes=1):
    instante = datetime.datetime.now().astimezone()
    seeds = [SEED_INICIAL + posicao for posicao in range(repeticoes)]
    cabecalho = (
        "# Respostas dos testes\n\n"
        f"- Data: {instante.isoformat(timespec='seconds')}\n"
        f"- Modelo solicitado: {modelo}\n"
        f"- Perguntas: {origem}\n"
        f"- Temperatura: {TEMPERATURA}; máximo de tokens: {MAX_TOKENS}; stream: false.\n"
        f"- Repetições por cenário: {repeticoes}; seeds: {', '.join(map(str, seeds))}.\n"
        f"- SHA-256 do prompt: {hashlib.sha256(prompt.encode('utf-8')).hexdigest()}\n"
        "- Cada execução foi enviada em uma conversa independente.\n\n"
    )
    caminho = ROOT / "resultados" / instante.strftime("resultados_%Y%m%d_%H%M%S_%f.md")
    total = len(cenarios) - inicio + 1
    for cenario in cenarios[inicio - 1:]:
        for posicao, seed in enumerate(seeds, 1):
            print(f"Executando teste {cenario['id']}/{len(cenarios)} (execução {posicao}/{repeticoes}, seed {seed})...", flush=True)
            resposta, modelo_retornado, uso = consultar(chave, modelo, prompt, cenario["pergunta"], seed)
            bloco = (
                f"## Teste {cenario['id']} — execução {posicao} (seed {seed})\n\n"
                f"**Tipo:** {cenario['tipo']}\n\n"
                f"**Pergunta:** {cenario['pergunta']}\n\n"
                f"**Critério esperado:** {cenario['criterio']}\n\n"
                f"**Modelo informado pela API:** {modelo_retornado}\n\n"
                f"**Tokens (prompt/resposta/total):** {formatar_tokens(uso)}\n\n"
                f"**Resposta:**\n\n{resposta}\n\n"
            )
            if not caminho.exists():
                caminho.parent.mkdir(exist_ok=True)
                modo, texto = "x", cabecalho + bloco
            else:
                modo, texto = "a", bloco
            with caminho.open(modo, encoding="utf-8") as arquivo:
                arquivo.write(texto)
    print(f"{total * repeticoes} resposta(s) salva(s) em: {caminho}")
    print("Compare-as com os critérios e registre a análise em testes_validacao.md.")


def main():
    parser = argparse.ArgumentParser(description="Assistente de biblioteca com API NVIDIA.")
    parser.add_argument("--testes", action="store_true", help="Executa os cinco cenários do arquivo de perguntas.")
    parser.add_argument("--inicio", type=int, choices=range(1, 6), help="Executa os testes a partir do número informado.")
    parser.add_argument("--repeticoes", type=int, choices=range(1, MAX_REPETICOES + 1), help="Repete cada cenário com seeds diferentes (padrão: 1).")
    parser.add_argument("--perguntas", help=f"Arquivo JSON com os cenários, relativo à pasta do projeto (padrão: {PERGUNTAS_PADRAO}).")
    parser.add_argument("--modelo", default=MODELO_PADRAO, help="Identificador de um modelo disponível na NVIDIA.")
    args = parser.parse_args()
    if not args.testes and (args.inicio or args.repeticoes or args.perguntas):
        parser.error("--inicio, --repeticoes e --perguntas exigem --testes")
    try:
        prompt = (ROOT / "system_prompt.txt").read_text(encoding="utf-8")
        cenarios = None
        origem = args.perguntas or PERGUNTAS_PADRAO
        if args.testes:
            cenarios = carregar_cenarios(ROOT / origem)
        chave = os.environ.get("NVIDIA_API_KEY") or getpass.getpass("Chave da API NVIDIA (não será exibida): ")
        if not chave.strip():
            raise ValueError("É necessário fornecer uma chave da API NVIDIA.")
        if args.testes:
            executar_testes(chave, args.modelo, prompt, cenarios, Path(origem).name, args.inicio or 1, args.repeticoes or 1)
        else:
            print("Digite uma pergunta, ou pressione Enter para sair.")
            while True:
                pergunta = input("> ").strip()
                if not pergunta:
                    break
                resposta, _, _ = consultar(chave, args.modelo, prompt, pergunta)
                print(f"\n{resposta}\n")
    except (OSError, EOFError, ValueError, RuntimeError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
