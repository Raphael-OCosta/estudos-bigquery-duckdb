TITULO = "O essencial das consultas: agregados, arrays, structs e joins"
MISSAO = (
    "O capítulo 2 tem a parte que mais distingue o SQL do BigQuery: os **tipos aninhados**. O `usuario` de cada "
    "viagem é um STRUCT (tipo, idade, app), e você vai montar **arrays** de viagens por bicicleta e desdobrá-los "
    "com `UNNEST`. Também vai juntar com as estações e com o clima e salvar resultados como tabelas e views."
)
ENTREGA = "as tabelas `viagens` e `estacoes` no warehouse, a view `vw_viagens_dia` e uma consulta com ARRAY_AGG de STRUCTs desdobrada com UNNEST."
LEITURA = [("2. Simple Queries", 45), ("2. Aggregates", 56), ("2. A Brief Primer on Arrays and Structs", 60), ("2. Joining Tables", 69),
           ("2. Saving and Sharing", 79)]

PASSOS = [
    ("pronto", "**Conexão.**", '''con = conectar("PKG")
%load_ext sql
%sql con
%config SqlMagic.displaylimit = 15
%config SqlMagic.feedback = 0'''),

    ("texto",
     "## Ideia em 30 segundos\n"
     "- **STRUCT:** várias colunas dentro de uma, acessadas com `usuario.idade`.\n"
     "- **ARRAY** (*LIST* no DuckDB): uma lista dentro de uma célula.\n"
     "- `ARRAY_AGG` junta linhas numa lista e `UNNEST` desfaz.\n\n"
     "No BigQuery, guardar os dados filhos **dentro** do pai (pedido com itens, bicicleta com viagens) evita joins "
     "caros. É a **desnormalização** típica de um warehouse."),

    ("tarefa",
     "**Carregar no warehouse.** Crie as tabelas `viagens` e `estacoes` a partir dos Parquet (`CREATE OR REPLACE "
     "TABLE ... AS SELECT * FROM 'arquivo'`) e a `clima` a partir do CSV (`read_csv_auto`). Mostre as contagens.",
     r'''%%sql
CREATE OR REPLACE TABLE viagens AS SELECT * FROM 'viagens.parquet';
CREATE OR REPLACE TABLE estacoes AS SELECT * FROM 'estacoes.parquet';
CREATE OR REPLACE TABLE clima AS SELECT * FROM read_csv_auto('clima.csv');
SELECT (SELECT COUNT(*) FROM viagens) AS viagens, (SELECT COUNT(*) FROM estacoes) AS estacoes, (SELECT COUNT(*) FROM clima) AS dias;'''),

    ("tarefa",
     "**STRUCT.** Agregue por `usuario.tipo` e `usuario.app`: número de viagens, idade média e duração média em "
     "minutos. Depois monte um STRUCT novo no resultado (`{'viagens': ..., 'minutos': ...}`).",
     r'''%%sql
SELECT usuario.tipo AS tipo, usuario.app AS app, COUNT(*) AS viagens, ROUND(AVG(usuario.idade), 1) AS idade_media,
       {'minutos_medios': ROUND(AVG(duracao_s) / 60, 1), 'receita': ROUND(SUM(valor))} AS resumo
FROM viagens GROUP BY ALL ORDER BY viagens DESC;'''),

    ("tarefa",
     "**ARRAY_AGG e UNNEST.** Para 5 bicicletas, monte a lista das 3 **últimas** viagens como STRUCTs "
     "(`ARRAY_AGG({'inicio': inicio, 'min': duracao_s // 60} ORDER BY inicio DESC)[1:3]`). Em seguida desdobre essa "
     "lista com `UNNEST` numa linha por viagem.",
     r'''%%sql
WITH ultimas AS (
  SELECT bicicleta_id, ARRAY_AGG({'inicio': inicio, 'min': duracao_s // 60} ORDER BY inicio DESC)[1:3] AS ultimas_viagens
  FROM viagens WHERE bicicleta_id <= 5 GROUP BY bicicleta_id)
SELECT bicicleta_id, v.inicio, v.min FROM ultimas, UNNEST(ultimas_viagens) AS t(v) ORDER BY bicicleta_id, v.inicio DESC;'''),

    ("tarefa",
     "**Joins.** As 10 rotas (estação de origem → destino) mais usadas, com os **nomes e bairros** das estações "
     "(join com `estacoes` duas vezes, com aliases) e a duração mediana (`MEDIAN`).",
     r'''%%sql
SELECT o.nome AS origem, o.bairro AS bairro_origem, d.nome AS destino, COUNT(*) AS viagens, MEDIAN(v.duracao_s) / 60 AS min_mediano
FROM viagens v JOIN estacoes o ON v.estacao_ini = o.estacao_id JOIN estacoes d ON v.estacao_fim = d.estacao_id
WHERE v.estacao_ini <> v.estacao_fim GROUP BY ALL ORDER BY viagens DESC LIMIT 10;'''),

    ("tarefa",
     "**Salvar e compartilhar.** Crie a view `vw_viagens_dia` (viagens e receita por dia, junto com o clima) e "
     "exporte o resultado para `saidas/viagens_dia.csv` com `COPY ... TO`. Mostre os 5 dias com mais viagens.",
     r'''%%sql
CREATE OR REPLACE VIEW vw_viagens_dia AS
SELECT CAST(v.inicio AS DATE) AS dia, COUNT(*) AS viagens, ROUND(SUM(v.valor), 2) AS receita, ANY_VALUE(c.temp_media) AS temp, ANY_VALUE(c.chuva_mm) AS chuva
FROM viagens v JOIN clima c ON CAST(v.inicio AS DATE) = c.dia GROUP BY 1;
COPY (SELECT * FROM vw_viagens_dia ORDER BY dia) TO '../saidas/viagens_dia.csv' (HEADER);
SELECT * FROM vw_viagens_dia ORDER BY viagens DESC LIMIT 5;'''),
]
