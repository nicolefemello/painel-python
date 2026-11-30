from ..core.entidades import ResultadoPainel
from ..core.metricas import media_por_disciplina, ranking_por_disciplina
from ..core.validador import validar_aluno, validar_nota


def processar(linhas_alunos, linhas_notas, config, origem_alunos="alunos.csv", origem_notas="notas.csv"):
    """Valida os registros (acumulando erros), calcula médias e monta o resultado.

    As linhas são pares (numero_da_linha, registro) já lidos pela infraestrutura.
    """
    erros = []
    alunos = {}
    vistas = set()
    for linha, registro in linhas_alunos:
        aluno, erro = validar_aluno(registro, linha, origem_alunos, vistas)
        if erro:
            erros.append(erro)
        else:
            alunos[aluno.matricula] = aluno

    notas_validas = notas_invalidas = 0
    avaliacoes = set()
    for linha, registro in linhas_notas:
        nota, erro = validar_nota(registro, linha, origem_notas, alunos.keys(), avaliacoes, config)
        if erro:
            erros.append(erro)
            notas_invalidas += 1
        else:
            alunos[nota.matricula].notas.append(nota)
            notas_validas += 1

    lista = list(alunos.values())
    return ResultadoPainel(
        alunos=lista,
        erros=erros,
        notas_validas=notas_validas,
        notas_invalidas=notas_invalidas,
        medias_disciplina=media_por_disciplina(lista),
        ranking=ranking_por_disciplina(lista),
        config=config,
    )
