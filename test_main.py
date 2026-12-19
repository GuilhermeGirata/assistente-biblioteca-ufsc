import contextlib
import io
import json
import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import main

PASTA_DO_PROJETO = main.ROOT
USO = {"prompt_tokens": 1, "completion_tokens": 2, "total_tokens": 3}


def resposta_api(conteudo="Resposta", motivo="stop"):
    dados = {
        "model": "modelo-retornado",
        "choices": [{"message": {"content": conteudo}, "finish_reason": motivo}],
        "usage": USO,
    }
    return io.BytesIO(json.dumps(dados).encode())


class CenariosTest(unittest.TestCase):
    def test_arquivos_de_perguntas_do_projeto_sao_validos(self):
        for nome in ("perguntas.json", "perguntas_rodada1.json"):
            with self.subTest(nome=nome):
                cenarios = main.carregar_cenarios(PASTA_DO_PROJETO / nome)
                tipos = [cenario["tipo"] for cenario in cenarios]
                self.assertEqual(tipos.count("complexa"), 3)
                self.assertEqual(tipos.count("fora_do_escopo"), 2)

    def test_rejeita_cenarios_incompletos(self):
        incompleto = [{"id": numero, "tipo": "complexa", "pergunta": "p"} for numero in range(1, 6)]
        for conteudo in ({"cenarios": [{"id": 1}]}, {"cenarios": incompleto}):
            with self.subTest(conteudo=conteudo), tempfile.TemporaryDirectory() as pasta:
                caminho = Path(pasta) / "perguntas.json"
                caminho.write_text(json.dumps(conteudo), encoding="utf-8")
                with self.assertRaises(ValueError):
                    main.carregar_cenarios(caminho)


class ConsultaTest(unittest.TestCase):
    @patch("main.urllib.request.urlopen")
    def test_envia_system_e_user_separadamente_com_seed(self, urlopen):
        urlopen.return_value.__enter__.return_value = resposta_api()
        resultado = main.consultar("chave-teste", "modelo", "regras", "pergunta", seed=43)
        corpo = json.loads(urlopen.call_args.args[0].data)
        self.assertEqual(corpo["messages"], [
            {"role": "system", "content": "regras"},
            {"role": "user", "content": "pergunta"},
        ])
        self.assertEqual((corpo["max_tokens"], corpo["seed"]), (main.MAX_TOKENS, 43))
        self.assertEqual(resultado, ("Resposta", "modelo-retornado", USO))

    @patch("main.urllib.request.urlopen")
    def test_rejeita_resposta_truncada(self, urlopen):
        urlopen.return_value.__enter__.return_value = resposta_api("Parcial", "length")
        with self.assertRaisesRegex(RuntimeError, "atingiu o limite"):
            main.consultar("chave-teste", "modelo", "regras", "pergunta")

    @patch("main.urllib.request.urlopen", side_effect=socket.timeout("timed out"))
    def test_converte_timeout_em_erro_legivel(self, _urlopen):
        with self.assertRaisesRegex(RuntimeError, "Falha na comunicação"):
            main.consultar("chave-teste", "modelo", "regras", "pergunta")


class ExecucaoTest(unittest.TestCase):
    def setUp(self):
        self.cenarios = main.carregar_cenarios(PASTA_DO_PROJETO / "perguntas.json")
        self.pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        self.raiz = Path(self.pasta.name)
        patcher = patch.object(main, "ROOT", self.raiz)
        patcher.start()
        self.addCleanup(patcher.stop)

    @patch("main.consultar", return_value=("Resposta", "modelo", USO))
    def test_executa_a_partir_do_inicio_com_repeticoes_e_seeds_distintas(self, consultar):
        with contextlib.redirect_stdout(io.StringIO()):
            main.executar_testes("chave", "modelo", "prompt", self.cenarios, "perguntas.json", inicio=4, repeticoes=2)
        self.assertEqual([chamada.args[4] for chamada in consultar.call_args_list], [42, 43, 42, 43])
        arquivos = list((self.raiz / "resultados").glob("resultados_*.md"))
        self.assertEqual(len(arquivos), 1)
        texto = arquivos[0].read_text(encoding="utf-8")
        self.assertIn("## Teste 4 — execução 1 (seed 42)", texto)
        self.assertIn("## Teste 5 — execução 2 (seed 43)", texto)
        self.assertNotIn("## Teste 3", texto)
        self.assertIn("**Tokens (prompt/resposta/total):** 1/2/3", texto)
        self.assertIn(f"máximo de tokens: {main.MAX_TOKENS}", texto)

    @patch("main.consultar", side_effect=RuntimeError("falha"))
    def test_nao_cria_arquivo_quando_a_primeira_chamada_falha(self, _consultar):
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError):
            main.executar_testes("chave", "modelo", "prompt", self.cenarios, "perguntas.json")
        self.assertFalse((self.raiz / "resultados").exists())


if __name__ == "__main__":
    unittest.main()
