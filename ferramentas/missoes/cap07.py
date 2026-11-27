TITULO = "Consultas avançadas"
MISSAO = (
    "O capítulo 8 traz as ferramentas de quem escreve SQL analítico todo dia. Você vai usar:\n"
    "- **funções reutilizáveis** (macros de tabela);\n"
    "- janelas com **`QUALIFY`**, o filtro sobre a janela que o BigQuery popularizou;\n"
    "- **CTEs recursivas**;\n"
    "- **PIVOT** e **UNPIVOT**;\n"
    "- **funções de lista com lambda**;\n"
    "- `GROUPING SETS`.\n\n"
    "As perguntas são de operação: a viagem mais longa de cada bicicleta, a cadeia de viagens de uma bicicleta e as "
    "matrizes estação × hora."
)
ENTREGA = "a macro de tabela `viagens_da_estacao(id)`, consultas com QUALIFY, um percurso recursivo e a matriz estação × período com PIVOT."
LEITURA = [("8. Reusable Queries", 352), ("8. Advanced SQL", 366), ("8. Beyond SQL", 393), ("8. Advanced Functions", 402)]

PASSOS = [
    ("pronto", "**Conexão.**", '''con = conectar("PKG")
%load_ext sql
%sql con
%config SqlMagic.displaylimit = 15
%config SqlMagic.feedback = 0'''),

    ("texto",
     "## Ideia em 30 segundos\n"
     "- **`QUALIFY`:** filtra pelo resultado de uma função de janela sem subconsulta, por exemplo `QUALIFY "
     "ROW_NUMBER() OVER (PARTITION BY x ORDER BY y DESC) = 1`.\n"
     "- **CTE recursiva:** um caso inicial `UNION ALL` um passo que se refere à própria CTE, ótimo para cadeias e "
     "hierarquias.\n"
     "- **Lambda em listas:** `list_transform(lista, lambda x: x * 2)` e `list_filter(lista, lambda x: x > 5)`."),

    ("tarefa",
     "**Macro de tabela.** Crie `viagens_da_estacao(eid)` com `CREATE OR REPLACE MACRO ... AS TABLE SELECT ...`, que "
     "devolve as viagens que saem da estação. Use-a como se fosse tabela para a duração média da estação 10.",
     r'''%%sql
CREATE OR REPLACE MACRO viagens_da_estacao(eid) AS TABLE SELECT * FROM viagens WHERE estacao_ini = eid;
SELECT COUNT(*) AS viagens, ROUND(AVG(duracao_s) / 60, 1) AS minutos FROM viagens_da_estacao(10);'''),

    ("tarefa",
     "**QUALIFY.** A viagem mais longa de cada bicicleta, para as bicicletas 1 a 8, sem subconsulta.",
     r'''%%sql
SELECT bicicleta_id, viagem_id, inicio, duracao_s / 60 AS minutos
FROM viagens WHERE bicicleta_id <= 8
QUALIFY ROW_NUMBER() OVER (PARTITION BY bicicleta_id ORDER BY duracao_s DESC) = 1 ORDER BY bicicleta_id;'''),

    ("tarefa",
     "**CTE recursiva: o percurso de uma bicicleta.** Para a bicicleta 7, comece na primeira viagem de 2024 e siga "
     "as 6 viagens seguintes **em ordem** (numere com `ROW_NUMBER` e faça a recursão `n + 1`). Mostre a cadeia de "
     "estações e sinalize quando a viagem seguinte **não** começa onde a anterior terminou: foi um "
     "rebalanceamento.",
     r'''%%sql
WITH RECURSIVE ordenadas AS (
  SELECT ROW_NUMBER() OVER (ORDER BY inicio) AS n, estacao_ini, estacao_fim, inicio FROM viagens WHERE bicicleta_id = 7),
cadeia AS (
  SELECT n, estacao_ini, estacao_fim, inicio, FALSE AS rebalanceada FROM ordenadas WHERE n = 1
  UNION ALL
  SELECT o.n, o.estacao_ini, o.estacao_fim, o.inicio, o.estacao_ini <> c.estacao_fim
  FROM cadeia c JOIN ordenadas o ON o.n = c.n + 1 WHERE c.n < 7)
SELECT * FROM cadeia ORDER BY n;'''),

    ("tarefa",
     "**PIVOT e UNPIVOT.** Monte a matriz \"estação × período do dia\" (madrugada, manhã, tarde, noite) para as 6 "
     "estações mais movimentadas, com `PIVOT ... ON periodo USING COUNT(*)`. Depois volte para o formato longo com "
     "`UNPIVOT`.",
     r'''%%sql
CREATE OR REPLACE TABLE matriz AS
PIVOT (SELECT estacao_ini, CASE WHEN hour(inicio) < 6 THEN 'madrugada' WHEN hour(inicio) < 12 THEN 'manha'
                                 WHEN hour(inicio) < 18 THEN 'tarde' ELSE 'noite' END AS periodo
       FROM viagens WHERE estacao_ini IN (SELECT estacao_ini FROM viagens GROUP BY 1 ORDER BY COUNT(*) DESC LIMIT 6))
ON periodo USING COUNT(*);
SELECT * FROM matriz ORDER BY estacao_ini;'''),

    ("tarefa",
     "**Listas com lambda.** Para cada estação, monte a lista das durações (em minutos) das suas 20 primeiras viagens "
     "e calcule com lambdas: a lista dos que passaram de 30 minutos (`list_filter`), a lista arredondada para "
     "múltiplos de 5 (`list_transform`) e a média (`list_avg`). Mostre 5 estações.",
     r'''%%sql
WITH l AS (SELECT estacao_ini, list(duracao_s // 60 ORDER BY inicio)[1:20] AS minutos FROM viagens GROUP BY 1)
SELECT estacao_ini, list_filter(minutos, lambda x: x > 30) AS acima_30, list_transform(minutos, lambda x: 5 * round(x / 5))[1:6] AS arredondados,
       round(list_avg(minutos), 1) AS media
FROM l ORDER BY estacao_ini LIMIT 5;'''),

    ("tarefa",
     "**GROUPING SETS.** Numa consulta só, a receita por tipo de usuário, por app e o total geral, com uma coluna "
     "que diz o nível (`GROUPING(...)`).",
     r'''%%sql
SELECT usuario.tipo AS tipo, usuario.app AS app, ROUND(SUM(valor)) AS receita, GROUPING(usuario.tipo, usuario.app) AS nivel
FROM viagens GROUP BY GROUPING SETS ((usuario.tipo), (usuario.app), ()) ORDER BY nivel, receita DESC;'''),
]
