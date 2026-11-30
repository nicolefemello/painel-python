import argparse
import logging
import sys
from pathlib import Path

from .infra.arquivos import carregar_config, ler_csv
from .infra.relatorios import GERADORES, criar_gerador
from .services.processamento import processar

logger = logging.getLogger("painel")


def criar_parser():
    parser = argparse.ArgumentParser(prog="painel", description="Painel de notas da turma.")
    parser.add_argument("--alunos", default="data/alunos.csv")
    parser.add_argument("--notas", default="data/notas.csv")
    parser.add_argument("--config", default="data/config.json")
    parser.add_argument("--formato", choices=sorted(GERADORES), default="texto")
    parser.add_argument("--output", default="output", help="diretório de saída")
    return parser


def main(argv=None):
    args = criar_parser().parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    saida = Path(args.output)
    saida.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=saida / "painel.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        encoding="utf-8",
        force=True,
    )
    try:
        resultado = processar(
            ler_csv(args.alunos),
            ler_csv(args.notas),
            carregar_config(args.config),
            origem_alunos=Path(args.alunos).name,
            origem_notas=Path(args.notas).name,
        )
        gerador = criar_gerador(args.formato)
        destino = saida / f"relatorio.{gerador.extensao}"
        with destino.open("w", encoding="utf-8-sig", newline="\n") as arquivo:
            arquivo.write(gerador.render(resultado))
    except (OSError, ValueError, KeyError) as erro:
        logger.exception("falha ao processar")
        print(f"[ERRO] {erro}", file=sys.stderr)
        logging.shutdown()
        return 1
    for erro in resultado.erros:
        logger.warning("%s:%s %s", erro.arquivo, erro.linha, erro.mensagem)
    logger.info(
        "%d alunos, %d notas válidas, %d inválidas, relatório em %s",
        len(resultado.alunos), resultado.notas_validas, resultado.notas_invalidas, destino,
    )
    print(f"Relatório salvo em {destino}")
    logging.shutdown()
    return 0
