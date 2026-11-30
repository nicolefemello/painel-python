import json
import tempfile
import unittest
from pathlib import Path

from painel.core.entidades import Aluno, Config, Nota
from painel.core.validador import validar_aluno, validar_nota
from painel.infra.arquivos import carregar_config, ler_csv
from painel.infra.relatorios import GeradorRelatorio, RelatorioJson, RelatorioTexto, criar_gerador
from painel.main import main
from painel.services.processamento import processar

CONFIG = Config(media_aprovacao=6.0, media_recuperacao=4.0, nota_maxima=10.0)

ALUNOS = [
    (2, {"matricula": "1", "nome": " Ana ", "turma": "3A"}),
    (3, {"matricula": "2", "nome": "Bruno", "turma": "3A"}),
    (4, {"matricula": "1", "nome": "Repetida", "turma": "3A"}),
    (5, {"matricula": "x", "nome": "Carla", "turma": "3B"}),
]
NOTAS = [
    (2, {"matricula": "1", "disciplina": "Matemática", "avaliacao": "P1", "nota": "8"}),
    (3, {"matricula": "1", "disciplina": "Matemática", "avaliacao": "P2", "nota": "6"}),
    (4, {"matricula": "2", "disciplina": "Matemática", "avaliacao": "P1", "nota": "4.5"}),
    (5, {"matricula": "2", "disciplina": "Matemática", "avaliacao": "P1", "nota": "9"}),
    (6, {"matricula": "2", "disciplina": "Física", "avaliacao": "P1", "nota": "oito"}),
    (7, {"matricula": "2", "disciplina": "Física", "avaliacao": "P1", "nota": "11"}),
    (8, {"matricula": "9", "disciplina": "Física", "avaliacao": "P1", "nota": "5"}),
    (9, {"matricula": "2", "disciplina": "Física", "avaliacao": "P1", "nota": ""}),
]


class TestEntidades(unittest.TestCase):
    def test_media_e_situacao(self):
        aluno = Aluno(1, "Ana", "3A", [Nota(1, "M", "P1", 8.0), Nota(1, "M", "P2", 6.0)])
        self.assertEqual(aluno.media(), 7.0)
        self.assertEqual(aluno.situacao(CONFIG), "aprovado")

    def test_situacao_usa_media_sem_arredondar(self):
        # 5.999 aparece como 6.00 no relatório, mas continua em recuperação
        aluno = Aluno(1, "Ana", "3A", [Nota(1, "M", "P1", 5.999)])
        self.assertEqual(aluno.situacao(CONFIG), "recuperação")

    def test_limites_e_sem_notas(self):
        self.assertEqual(Aluno(1, "A", "T", [Nota(1, "M", "P1", 4.0)]).situacao(CONFIG), "recuperação")
        self.assertEqual(Aluno(1, "A", "T", [Nota(1, "M", "P1", 3.9)]).situacao(CONFIG), "reprovado")
        self.assertEqual(Aluno(1, "A", "T").situacao(CONFIG), "sem notas")


class TestValidador(unittest.TestCase):
    def test_aluno_com_espacos_e_aceito_e_limpo(self):
        aluno, erro = validar_aluno(ALUNOS[0][1], 2, "alunos.csv", set())
        self.assertIsNone(erro)
        self.assertEqual(aluno.nome, "Ana")

    def test_erros_de_aluno(self):
        vistas = {1}
        tipos = [
            validar_aluno(registro, 2, "a.csv", vistas)[1].tipo
            for registro in (
                {"matricula": "1", "nome": "X", "turma": "3A"},
                {"matricula": "abc", "nome": "X", "turma": "3A"},
                {"matricula": "5", "nome": "", "turma": "3A"},
            )
        ]
        self.assertEqual(tipos, ["matricula_duplicada", "matricula_invalida", "campo_vazio"])

    def test_erros_de_nota(self):
        def tipo(nota, matricula="1", vistas=None):
            registro = {"matricula": matricula, "disciplina": "M", "avaliacao": "P1", "nota": nota}
            return validar_nota(registro, 2, "n.csv", {1}, vistas or set(), CONFIG)[1].tipo

        self.assertEqual(tipo("oito"), "nota_invalida")
        self.assertEqual(tipo("-1"), "nota_fora_do_intervalo")
        self.assertEqual(tipo("10.5"), "nota_fora_do_intervalo")
        self.assertEqual(tipo("5", matricula="7"), "matricula_inexistente")
        self.assertEqual(tipo("", matricula="7"), "campo_vazio")  # vazio vem antes de matrícula
        self.assertEqual(tipo("5", vistas={(1, "M", "P1")}), "avaliacao_duplicada")


class TestProcessamento(unittest.TestCase):
    def setUp(self):
        self.res = processar(ALUNOS, NOTAS, CONFIG)

    def test_contagens(self):
        self.assertEqual(len(self.res.alunos), 2)
        self.assertEqual((self.res.notas_validas, self.res.notas_invalidas), (3, 5))
        self.assertEqual(len(self.res.erros), 2 + 5)

    def test_primeiro_registro_vale_na_duplicata(self):
        self.assertEqual(self.res.alunos[0].nome, "Ana")
        bruno = self.res.alunos[1]
        self.assertEqual(bruno.media(), 4.5)

    def test_medias_e_ranking(self):
        self.assertAlmostEqual(self.res.medias_disciplina["Matemática"], 6.1666, places=3)
        self.assertEqual(self.res.ranking["Matemática"][0][0], "Ana")

    def test_erros_com_linha_de_origem(self):
        self.assertEqual((self.res.erros[0].arquivo, self.res.erros[0].linha), ("alunos.csv", 4))


class TestRelatorios(unittest.TestCase):
    def setUp(self):
        self.res = processar(ALUNOS, NOTAS, CONFIG)

    def test_polimorfismo(self):
        for formato in ("texto", "json"):
            self.assertIsInstance(criar_gerador(formato), GeradorRelatorio)
        with self.assertRaises(ValueError):
            criar_gerador("xml")
        with self.assertRaises(TypeError):
            GeradorRelatorio()

    def test_texto(self):
        texto = RelatorioTexto().render(self.res)
        self.assertIn("Alunos processados: 2", texto)
        self.assertIn("média 7.00  aprovado", texto)
        self.assertIn("alunos.csv:4  matrícula 1 já cadastrada", texto)
        self.assertIn("Matemática", texto)

    def test_texto_renderizado_retorna_unicode_utf8(self):
        texto = RelatorioTexto().render(self.res)
        texto.encode("utf-8")
        self.assertIn("Matemática", texto)

    def test_json(self):
        dados = json.loads(RelatorioJson().render(self.res))
        self.assertEqual(dados["resumo"]["notas_invalidas"], 5)
        self.assertEqual(dados["alunos"][0]["situacao"], "aprovado")
        self.assertEqual(dados["erros"][0]["tipo"], "matricula_duplicada")


class TestCli(unittest.TestCase):
    def test_roda_do_inicio_ao_fim_e_recria_a_pasta(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "alunos.csv").write_text("matricula,nome,turma\n1,Ana,3A\n", encoding="utf-8")
            (base / "notas.csv").write_text(
                "matricula,disciplina,avaliacao,nota\n1,Matemática,P1,8\n1,Matemática,P2,abc\n", encoding="utf-8"
            )
            (base / "config.json").write_text(
                '{"media_aprovacao": 6.0, "media_recuperacao": 4.0, "nota_maxima": 10.0}', encoding="utf-8"
            )
            saida = base / "novo" / "output"
            argv = ["--alunos", str(base / "alunos.csv"), "--notas", str(base / "notas.csv"),
                    "--config", str(base / "config.json"), "--formato", "json", "--output", str(saida)]
            self.assertEqual(main(argv), 0)
            dados = json.loads((saida / "relatorio.json").read_text(encoding="utf-8-sig"))
            self.assertEqual(dados["resumo"]["notas_invalidas"], 1)
            self.assertEqual(dados["erros"][0]["linha"], 3)
            self.assertTrue((saida / "painel.log").exists())

    def test_arquivo_inexistente_retorna_erro(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(main(["--alunos", "nao_existe.csv", "--output", tmp]), 1)


class TestInfra(unittest.TestCase):
    def test_leitura_numera_linhas_com_cabecalho_na_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "a.csv"
            caminho.write_text("matricula,nome,turma\n1,Ana,3A\n2,Bia,3B\n", encoding="utf-8")
            self.assertEqual([linha for linha, _ in ler_csv(caminho)], [2, 3])
            config = Path(tmp) / "c.json"
            config.write_text('{"media_aprovacao": 7, "media_recuperacao": 5, "nota_maxima": 10}')
            self.assertEqual(carregar_config(config).media_aprovacao, 7.0)


if __name__ == "__main__":
    unittest.main()
