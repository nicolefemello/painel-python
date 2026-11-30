import math

from .entidades import Aluno, Erro, Nota

CAMPOS_ALUNO = ("matricula", "nome", "turma")
CAMPOS_NOTA = ("matricula", "disciplina", "avaliacao", "nota")


def _limpar(registro):
    return {chave: (valor or "").strip() for chave, valor in registro.items() if chave is not None}


def _primeiro_vazio(registro, campos):
    for campo in campos:
        if not registro.get(campo):
            return campo
    return None


def _para_int(texto):
    try:
        return int(texto)
    except ValueError:
        return None


def _para_nota(texto):
    try:
        valor = float(texto)
    except ValueError:
        return None
    return valor if math.isfinite(valor) else None


def validar_aluno(registro, linha, origem, matriculas_vistas):
    """Valida uma linha de alunos. Devolve (Aluno, None) ou (None, Erro)."""
    dados = _limpar(registro)
    vazio = _primeiro_vazio(dados, CAMPOS_ALUNO)
    if vazio:
        return None, Erro(origem, linha, "campo_vazio", f"campo obrigatório vazio ({vazio})")
    matricula = _para_int(dados["matricula"])
    if matricula is None:
        return None, Erro(origem, linha, "matricula_invalida", f"matrícula inválida ('{dados['matricula']}')")
    if matricula in matriculas_vistas:
        return None, Erro(origem, linha, "matricula_duplicada", f"matrícula {matricula} já cadastrada")
    matriculas_vistas.add(matricula)
    return Aluno(matricula, dados["nome"], dados["turma"]), None


def validar_nota(registro, linha, origem, matriculas_validas, avaliacoes_vistas, config):
    """Valida uma linha de notas. Devolve (Nota, None) ou (None, Erro).

    Ordem de verificação: vazio, formato, intervalo, matrícula, duplicidade.
    """
    dados = _limpar(registro)
    vazio = _primeiro_vazio(dados, CAMPOS_NOTA)
    if vazio:
        return None, Erro(origem, linha, "campo_vazio", f"campo obrigatório vazio ({vazio})")
    valor = _para_nota(dados["nota"])
    if valor is None:
        return None, Erro(origem, linha, "nota_invalida", f"nota inválida ('{dados['nota']}')")
    if not 0 <= valor <= config.nota_maxima:
        return None, Erro(origem, linha, "nota_fora_do_intervalo", f"nota fora do intervalo ({valor:g})")
    matricula = _para_int(dados["matricula"])
    if matricula not in matriculas_validas:
        return None, Erro(origem, linha, "matricula_inexistente", f"matrícula inexistente ({dados['matricula']})")
    chave = (matricula, dados["disciplina"], dados["avaliacao"])
    if chave in avaliacoes_vistas:
        return None, Erro(
            origem, linha, "avaliacao_duplicada",
            f"avaliação duplicada ({matricula}, {dados['disciplina']}, {dados['avaliacao']})",
        )
    avaliacoes_vistas.add(chave)
    return Nota(matricula, dados["disciplina"], dados["avaliacao"], valor), None
