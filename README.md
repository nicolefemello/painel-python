# Painel de Notas

Consolida notas escolares a partir de CSV com erros: valida cada registro sem interromper, calcula médias e situação dos alunos e gera relatório em texto ou JSON.

## Estrutura

- `painel/core/`: entidades (`Aluno`, `Nota`, `Config`, `Erro`), validação e métricas. Sem `csv`, `json` nem `argparse`.
- `painel/infra/`: leitura de CSV/JSON (`arquivos.py`) e geradores de relatório (`relatorios.py`, ABC `GeradorRelatorio`).
- `painel/services/`: `processar`, a orquestração (valida, acumula erros, calcula).
- `painel/main.py`: CLI (`argparse` + `logging` em arquivo); só recebe argumentos e chama o service.

## Executar

```
python -m painel \
  --alunos data/alunos.csv \
  --notas data/notas.csv \
  --config data/config.json \
  --formato json \
  --output output/
```

No Windows, o comando também pode ser executado com `python3`:

```
python3 -m painel --formato texto
python3 -m painel --formato json --output output/
```

Os relatórios são gerados em UTF-8 com BOM para serem reconhecidos corretamente pelo PowerShell do Windows:

```powershell
Get-Content -Raw output\relatorio.json
Get-Content output\relatorio.txt
```

`--formato` aceita `texto` (padrão) ou `json`. Saídas em `output/` (criada se não existir): `relatorio.txt` ou `relatorio.json`, e `painel.log`.

## Regras

- Erros registrados (não corrigidos): `campo_vazio`, `nota_invalida`, `nota_fora_do_intervalo`, `matricula_inexistente`, `avaliacao_duplicada`, `matricula_invalida`, `matricula_duplicada`. Cada linha rejeitada gera um erro, o primeiro na ordem vazio, formato, intervalo, matrícula. Linha 1 é o cabeçalho; em duplicata vale o primeiro registro.
- Espaços nas pontas dos campos são removidos.
- Média do aluno e da disciplina: média aritmética das notas válidas. Situação: `>= media_aprovacao` aprovado; `>= media_recuperacao` recuperação; senão reprovado, usando a média sem arredondar (relatórios mostram 2 casas).
- Extensão opcional implementada: top 3 alunos por disciplina.

Com os dados fornecidos: 32 alunos, 457 notas válidas, 27 inválidas, 30 erros.

## Testes

```
python -m unittest discover -s tests -v
```

Os testes não dependem de arquivos reais (dados em memória e arquivos temporários).
