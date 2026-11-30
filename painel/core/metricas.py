def media_aritmetica(valores):
    valores = list(valores)
    return sum(valores) / len(valores) if valores else None


def _notas_por_disciplina(alunos):
    por_disciplina = {}
    for aluno in alunos:
        for nota in aluno.notas:
            por_disciplina.setdefault(nota.disciplina, []).append(nota)
    return por_disciplina


def media_por_disciplina(alunos):
    return {
        disciplina: media_aritmetica(n.valor for n in notas)
        for disciplina, notas in sorted(_notas_por_disciplina(alunos).items())
    }


def ranking_por_disciplina(alunos, limite=3):
    """Os `limite` melhores alunos de cada disciplina, pela média nela."""
    ranking = {}
    for disciplina in sorted(_notas_por_disciplina(alunos)):
        medias = []
        for aluno in alunos:
            valores = [n.valor for n in aluno.notas if n.disciplina == disciplina]
            if valores:
                medias.append((aluno.nome, media_aritmetica(valores)))
        medias.sort(key=lambda item: (-item[1], item[0]))
        ranking[disciplina] = medias[:limite]
    return ranking
