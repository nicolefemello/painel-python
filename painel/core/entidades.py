from dataclasses import dataclass, field


@dataclass(frozen=True)
class Config:
    media_aprovacao: float
    media_recuperacao: float
    nota_maxima: float


@dataclass(frozen=True)
class Nota:
    matricula: int
    disciplina: str
    avaliacao: str
    valor: float


@dataclass
class Aluno:
    matricula: int
    nome: str
    turma: str
    notas: list = field(default_factory=list)

    def media(self):
        if not self.notas:
            return None
        return sum(n.valor for n in self.notas) / len(self.notas)

    def situacao(self, config):
        media = self.media()
        if media is None:
            return "sem notas"
        if media >= config.media_aprovacao:
            return "aprovado"
        if media >= config.media_recuperacao:
            return "recuperação"
        return "reprovado"


@dataclass(frozen=True)
class Erro:
    arquivo: str
    linha: int
    tipo: str
    mensagem: str


@dataclass(frozen=True)
class ResultadoPainel:
    alunos: list
    erros: list
    notas_validas: int
    notas_invalidas: int
    medias_disciplina: dict
    ranking: dict
    config: Config
