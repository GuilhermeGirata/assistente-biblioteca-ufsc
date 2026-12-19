import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MIN_CARACTERES = 8


def normalizar(texto):
    texto = texto.lower().replace("“", '"').replace("”", '"').replace("—", "-").replace("–", "-")
    return re.sub(r"\s+", " ", texto).strip(" .,;:!?")


def carregar_base():
    prompt = (ROOT / "system_prompt.txt").read_text(encoding="utf-8")
    return normalizar(prompt[prompt.index("BASE DE REFERÊNCIA\n\nFonte"):])


def conferir(caminho):
    base = carregar_base()
    texto = Path(caminho).read_text(encoding="utf-8")
    padrao = r"[“\"]([^”\"]{%d,})[”\"]" % MIN_CARACTERES
    total = nao_literais = 0
    for bloco in re.split(r"\n## Teste ", texto)[1:]:
        titulo = bloco.split("\n")[0]
        resposta = bloco.split("**Resposta:**", 1)[1]
        for citacao in re.findall(padrao, resposta):
            total += 1
            if normalizar(citacao) not in base:
                nao_literais += 1
                print(f"{titulo}: {citacao.strip()}")
    print(f"{nao_literais} de {total} citações não aparecem literalmente na base.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: python3 conferir_citacoes.py resultados/ARQUIVO.md")
    conferir(sys.argv[1])
