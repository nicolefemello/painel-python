import json
from abc import ABC, abstractmethod


class GeradorRelatorio(ABC):
    extensao = "txt"

    @abstractmethod
    def render(self, resultado) -> str: ...


def _fmt(media):
    return f"{media:.2f}" if media is not None else "—"


class RelatorioTexto(GeradorRelatorio):
    def render(self, resultado):
        linhas = [
            "PAINEL DE NOTAS — RESUMO",
            f"Alunos processados: {len(resultado.alunos)}",
            f"Registros de nota válidos: {resultado.notas_validas} | inválidos: {resultado.notas_invalidas}",
            "",
            "Situação dos alunos",
        ]
        for aluno in resultado.alunos:
            situacao = aluno.situacao(resultado.config)
            linhas.append(f"  {aluno.nome:<22} {aluno.turma:<3} média {_fmt(aluno.media())}  {situacao}")
        linhas += ["", "Média por disciplina"]
        linhas += [f"  {disciplina:<12} {_fmt(media)}" for disciplina, media in resultado.medias_disciplina.items()]
        linhas += ["", "Top 3 por disciplina"]
        for disciplina, melhores in resultado.ranking.items():
            ranking = ", ".join(f"{pos}. {nome} ({_fmt(media)})" for pos, (nome, media) in enumerate(melhores, 1))
            linhas.append(f"  {disciplina:<12} {ranking}")
        linhas += ["", f"Erros encontrados ({len(resultado.erros)})"]
        linhas += [f"  {e.arquivo}:{e.linha}  {e.mensagem}" for e in resultado.erros]
        return "\n".join(linhas) + "\n"


class RelatorioJson(GeradorRelatorio):
    extensao = "json"

    def render(self, resultado):
        dados = {
            "resumo": {
                "alunos_processados": len(resultado.alunos),
                "notas_validas": resultado.notas_validas,
                "notas_invalidas": resultado.notas_invalidas,
                "total_erros": len(resultado.erros),
            },
            "alunos": [
                {
                    "matricula": a.matricula,
                    "nome": a.nome,
                    "turma": a.turma,
                    "media": round(a.media(), 2) if a.media() is not None else None,
                    "situacao": a.situacao(resultado.config),
                }
                for a in resultado.alunos
            ],
            "medias_disciplina": {d: round(m, 2) for d, m in resultado.medias_disciplina.items()},
            "ranking": {
                d: [{"nome": nome, "media": round(media, 2)} for nome, media in melhores]
                for d, melhores in resultado.ranking.items()
            },
            "erros": [
                {"arquivo": e.arquivo, "linha": e.linha, "tipo": e.tipo, "mensagem": e.mensagem}
                for e in resultado.erros
            ],
        }
        return json.dumps(dados, ensure_ascii=False, indent=2)


GERADORES = {"texto": RelatorioTexto, "json": RelatorioJson}


def criar_gerador(formato):
    try:
        return GERADORES[formato]()
    except KeyError:
        raise ValueError(f"formato desconhecido: '{formato}'") from None
