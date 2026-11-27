TITULO = "Data warehouse colunar: o BigQuery em miniatura"
MISSAO = (
    "Você é analista do sistema de **bicicletas compartilhadas de Curitiba**, com 60 estações e 1,2 milhão de "
    "viagens em 2024. O livro usa o Google BigQuery. Aqui o papel é do **DuckDB**, um motor analítico colunar que "
    "roda no seu computador e fala um SQL muito parecido: arrays, STRUCT, `UNNEST`, `QUALIFY` e consulta direta em "
    "arquivos. Hoje você vai:\n"
    "- entender por que um data warehouse é **colunar**;\n"
    "- consultar arquivos sem carregar nada (como as tabelas externas do BigQuery);\n"
    "- medir **quanto dado** cada consulta lê, que é o que o BigQuery cobra."
)
ENTREGA = "a conexão ao \"warehouse\", a comparação CSV × Parquet (tamanho e tempo) e as primeiras contagens."
LEITURA = [("1. Data Processing Architectures", 14), ("1. Working with BigQuery", 21), ("1. What Makes BigQuery Possible?", 32)]

PASSOS = [
    ("texto",
     "## Ideia em 30 segundos\n"
     "**Banco de transações (OLTP)** guarda **linhas** juntas: ótimo para ler e gravar um pedido inteiro.\n\n"
     "**Data warehouse (OLAP)** guarda **colunas** juntas: para \"média da duração de 1 milhão de viagens\", lê só a "
     "coluna `duracao_s`, bem comprimida. O BigQuery soma a isso **separar armazenamento e processamento** e "
     "**milhares de máquinas** (o Dremel). O DuckDB faz a mesma coisa colunar, numa máquina só."),

    ("pronto",
     "**Conexão.** O `conectar` cria (uma vez) os arquivos do \"lago\" em `saidas/lago` e abre o banco DuckDB do "
     "caderno. As células `%%sql` rodam no DuckDB.",
     '''con = conectar("PKG")
%load_ext sql
%sql con
%config SqlMagic.displaylimit = 15
%config SqlMagic.feedback = 0'''),

    ("tarefa",
     "**Consulta direta no arquivo.** Sem criar tabela nenhuma, conte as viagens e mostre a primeira e a última data "
     "e a duração média em minutos, lendo `'viagens.parquet'` direto no `FROM`.",
     r'''%%sql
SELECT COUNT(*) AS viagens, MIN(inicio) AS primeira, MAX(inicio) AS ultima, ROUND(AVG(duracao_s) / 60, 1) AS minutos_medios
FROM 'viagens.parquet';'''),

    ("tarefa",
     "**O esquema colunar.** Use `DESCRIBE SELECT * FROM 'viagens.parquet'` para ver os tipos. Repare no `usuario`, "
     "um **STRUCT**. Depois use `parquet_metadata('viagens.parquet')` para ver os *row groups* e o tamanho "
     "comprimido de cada coluna.",
     r'''%%sql
SELECT path_in_schema AS coluna, SUM(total_compressed_size) / 1024 AS kb_comprimido, COUNT(*) AS row_groups
FROM parquet_metadata('viagens.parquet') GROUP BY 1 ORDER BY 2 DESC;'''),

    ("tarefa",
     "**CSV × Parquet.** O lago tem as primeiras 200 mil viagens também em CSV. Grave as mesmas 200 mil em Parquet "
     "(`COPY (SELECT ...) TO 'viagens_200k.parquet'`), compare o tamanho dos dois arquivos e o tempo de \"duração "
     "média por estação\" em cada formato (`time.perf_counter` + `con.sql`).",
     r'''lago = RAIZ / "saidas" / "lago"
con.execute(f"COPY (SELECT * EXCLUDE (usuario) FROM 'viagens.parquet' LIMIT 200000) TO '{(lago / 'viagens_200k.parquet').as_posix()}' (FORMAT parquet)")
for arq in ["viagens.csv", "viagens_200k.parquet"]:
    t = time.perf_counter()
    con.execute(f"SELECT estacao_ini, AVG(duracao_s) FROM '{arq}' GROUP BY 1").fetchall()
    print(f"{arq:<22}{(lago / arq).stat().st_size / 1e6:6.1f} MB | {time.perf_counter() - t:.3f}s")'''),

    ("tarefa",
     "**Quanto dado cada consulta lê?** Com `EXPLAIN ANALYZE`, compare `SELECT AVG(duracao_s)` com `SELECT *` (que "
     "traz tudo). No BigQuery, a conta é pela quantidade de colunas lidas: **nunca** faça `SELECT *` para explorar. "
     "Meça o tempo de cada uma.",
     r'''for sql in ["SELECT AVG(duracao_s) FROM 'viagens.parquet'", "SELECT * FROM 'viagens.parquet'"]:
    t = time.perf_counter(); con.execute(sql).fetchall() if "AVG" in sql else con.execute(sql).df(); dt = time.perf_counter() - t
    print(f"{sql:<45}{dt:.3f}s")
print(con.execute("EXPLAIN ANALYZE SELECT AVG(duracao_s) FROM 'viagens.parquet'").fetchall()[0][1][-900:])'''),
]
