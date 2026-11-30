import csv
import json

from ..core.entidades import Config


def ler_csv(caminho):
    """Lê um CSV e devolve pares (numero_da_linha, registro); o cabeçalho é a linha 1."""
    with open(caminho, encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        return [(leitor.line_num, linha) for linha in leitor]


def carregar_config(caminho):
    with open(caminho, encoding="utf-8") as arquivo:
        dados = json.load(arquivo)
    return Config(
        media_aprovacao=float(dados["media_aprovacao"]),
        media_recuperacao=float(dados["media_recuperacao"]),
        nota_maxima=float(dados["nota_maxima"]),
    )
