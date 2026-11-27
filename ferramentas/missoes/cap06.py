TITULO = "Arquitetura, desempenho e custo"
MISSAO = (
    "Capítulos 6 e 7: por que o warehouse é rápido e como pagar menos. No BigQuery, o custo é proporcional aos "
    "**bytes lidos**. Você vai medir isso no seu \"lago\":\n"
    "- **poda de colunas** (não use `SELECT *`);\n"
    "- **poda de partições e de blocos** (o *zone map*, com o mínimo e o máximo por bloco);\n"
    "- **clusterização** (ordenar os dados pela coluna mais filtrada);\n"
    "- **funções aproximadas**;\n"
    "- **tabelas de resumo** pré-calculadas, o equivalente às visões materializadas."
)
ENTREGA = "uma tabela de \"custo\" (bytes lidos) por estratégia e o ganho de cada otimização, medido com o profiler do DuckDB."
LEITURA = [("6. High-Level Architecture", 230), ("6. Query Engine (Dremel)", 237), ("6. Storage", 266),
           ("7. Measuring and Troubleshooting", 293), ("7. Increasing Query Speed", 304), ("7. Optimizing How Data Is Stored and Accessed", 327)]

PASSOS = [
    ("pronto", "**Conexão.**", '''con = conectar("PKG")
%load_ext sql
%sql con
%config SqlMagic.displaylimit = 15
%config SqlMagic.feedback = 0'''),

    ("texto",
     "## Ideia em 30 segundos\n"
     "- Os Parquet são divididos em **row groups**. Cada um guarda o **mínimo e o máximo** de cada coluna, e se o "
     "filtro não cabe nesse intervalo o bloco é **pulado** sem ler nada.\n"
     "- Por isso **ordenar** os dados pela coluna mais filtrada (*clustering*) faz os intervalos ficarem estreitos e "
     "os pulos aumentarem.\n"
     "- Funções aproximadas (`approx_count_distinct`, HyperLogLog) trocam um erro pequeno por memória e tempo bem "
     "menores."),

    ("tarefa",
     "**Medir \"bytes lidos\".** Escreva `custo(sql)`, que lê os arquivos Parquet referenciados e devolve o tempo e "
     "a soma do tamanho comprimido das **colunas usadas** (de `parquet_metadata`). Compare `SELECT duracao_s` com "
     "`SELECT *`: é a fatura do BigQuery.",
     r'''meta = con.execute("SELECT path_in_schema AS col, SUM(total_compressed_size) AS b FROM parquet_metadata('viagens.parquet') GROUP BY 1").df()
def bytes_colunas(colunas):
    return int(meta[meta.col.str.split(".").str[0].isin(colunas)].b.sum())
todas = list({c.split(".")[0] for c in meta.col})
for nome, cols in [("SELECT duracao_s", ["duracao_s"]), ("SELECT inicio, valor", ["inicio", "valor"]), ("SELECT *", todas)]:
    print(f"{nome:<22}{bytes_colunas(cols) / 1e6:7.2f} MB lidos")'''),

    ("tarefa",
     "**Zone maps e clusterização.** Grave duas cópias das viagens em Parquet, uma **embaralhada** (`ORDER BY "
     "random()`) e uma **ordenada por `inicio`**, com row groups de 50 mil. Conte as viagens de 1 a 7 de março em "
     "cada uma e compare quantos row groups foram lidos (`EXPLAIN ANALYZE`) e o tempo.",
     r'''lago = RAIZ / "saidas" / "lago"
for nome, ordem in [("embaralhada", "random()"), ("ordenada", "inicio")]:
    con.execute(f"COPY (SELECT * FROM viagens ORDER BY {ordem}) TO '{(lago / f'v_{nome}.parquet').as_posix()}' (FORMAT parquet, ROW_GROUP_SIZE 50000)")
for nome in ["embaralhada", "ordenada"]:
    arq = (lago / f"v_{nome}.parquet").as_posix()
    t = time.perf_counter()
    n = con.execute(f"SELECT COUNT(*) FROM '{arq}' WHERE inicio BETWEEN '2024-03-01' AND '2024-03-07 23:59'").fetchone()[0]
    dt = time.perf_counter() - t
    grupos = con.execute(f"SELECT COUNT(*) FROM parquet_metadata('{arq}') WHERE path_in_schema = 'inicio' AND stats_max >= '2024-03-01' AND stats_min <= '2024-03-07 23:59'").fetchone()[0]
    print(f"{nome:<12} {n:,} viagens | row groups que precisam ser lidos: {grupos} de 24 | {dt:.3f}s")'''),

    ("tarefa",
     "**Aproximado × exato.** Conte as bicicletas distintas por dia em 2024: `COUNT(DISTINCT)` × "
     "`approx_count_distinct`. Meça o tempo e o erro máximo em %.",
     r'''t0 = time.perf_counter(); ex = con.execute("SELECT CAST(inicio AS DATE) d, COUNT(DISTINCT bicicleta_id) n FROM viagens GROUP BY 1 ORDER BY 1").df(); t1 = time.perf_counter()
ap = con.execute("SELECT CAST(inicio AS DATE) d, approx_count_distinct(bicicleta_id) n FROM viagens GROUP BY 1 ORDER BY 1").df(); t2 = time.perf_counter()
erro = abs(ap.n - ex.n) / ex.n
print(f"por dia (centenas de valores): exato {t1 - t0:.3f}s | aproximado {t2 - t1:.3f}s | erro mediano {erro.median():.1%} | máximo {erro.max():.1%}")
grande = con.execute("SELECT COUNT(DISTINCT (bicicleta_id, estacao_ini, estacao_fim)) AS exato, approx_count_distinct((bicicleta_id, estacao_ini, estacao_fim)) AS aprox FROM viagens").fetchone()
print(f"cardinalidade grande: exato {grande[0]:,} | aproximado {grande[1]:,} | erro {abs(grande[1] - grande[0]) / grande[0]:.2%}")
# O HyperLogLog foi feito para cardinalidades grandes: com poucas centenas de valores por grupo, o erro relativo é bem maior.'''),

    ("tarefa",
     "**Tabela de resumo (como uma visão materializada).** O painel consulta \"viagens por estação e dia\" o tempo "
     "todo. Crie a tabela `resumo_estacao_dia` uma vez e compare o tempo de responder \"total de março por estação\" "
     "na tabela completa e no resumo. Quantas linhas tem cada uma?",
     r'''con.execute("CREATE OR REPLACE TABLE resumo_estacao_dia AS SELECT estacao_ini, CAST(inicio AS DATE) AS dia, COUNT(*) AS viagens, SUM(valor) AS receita FROM viagens GROUP BY ALL")
q_full = "SELECT estacao_ini, COUNT(*) FROM viagens WHERE month(inicio) = 3 GROUP BY 1"
q_res = "SELECT estacao_ini, SUM(viagens) FROM resumo_estacao_dia WHERE month(dia) = 3 GROUP BY 1"
for nome, q in [("tabela completa", q_full), ("resumo", q_res)]:
    t = time.perf_counter(); con.execute(q).fetchall(); print(f"{nome:<16}{time.perf_counter() - t:.4f}s")
print(con.execute("SELECT (SELECT COUNT(*) FROM viagens), (SELECT COUNT(*) FROM resumo_estacao_dia)").fetchone())'''),
]
