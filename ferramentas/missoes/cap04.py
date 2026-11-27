TITULO = "Carregar dados e consultar fontes externas"
MISSAO = (
    "O capítulo 4 cobre as formas de pôr dados no warehouse:\n"
    "- **carga** com esquema detectado ou declarado;\n"
    "- **consultas federadas**, que leem os arquivos onde eles estão;\n"
    "- **exportações particionadas** no padrão Hive (`ano=.../mes=...`), o mesmo usado por BigQuery, Spark e "
    "Fabric.\n\n"
    "Você também vai lidar com o problema real: um CSV com linhas ruins."
)
ENTREGA = "o lago particionado em `saidas/lago/particionado/`, uma tabela externa (view sobre os arquivos) e a carga tolerante a erros de um CSV sujo."
LEITURA = [("4. The Basics (loading)", 106), ("4. Federated Queries and External Data Sources", 120), ("4. Transfers and Exports", 144)]

PASSOS = [
    ("pronto", "**Conexão.**", '''con = conectar("PKG")
%load_ext sql
%sql con
%config SqlMagic.displaylimit = 15
%config SqlMagic.feedback = 0'''),

    ("texto",
     "## Ideia em 30 segundos\n"
     "- **Carregar** copia os dados para o armazenamento do warehouse: é rápido de consultar e tem custo de "
     "armazenamento.\n"
     "- **Consulta federada (tabela externa)** lê os arquivos no lugar: os dados ficam sempre atualizados, mas cada "
     "consulta é mais lenta.\n"
     "- **Particionar** por data (`ano=2024/mes=03/`) deixa o motor **pular** pastas inteiras quando o filtro é por "
     "data: é o *partition pruning*."),

    ("tarefa",
     "**Esquema declarado × detectado.** Leia `clima.csv` com `read_csv_auto` e veja os tipos (`DESCRIBE`). Depois "
     "leia com `read_csv('clima.csv', columns={...})` declarando `dia DATE`, `temp_media DECIMAL(4,1)` e `chuva_mm "
     "DECIMAL(5,1)`.",
     r'''%%sql
DESCRIBE SELECT * FROM read_csv('clima.csv', header = true, columns = {'dia': 'DATE', 'temp_media': 'DECIMAL(4,1)', 'chuva_mm': 'DECIMAL(5,1)'});'''),

    ("tarefa",
     "**Exportar particionado.** Grave as viagens em Parquet particionado por mês: `COPY (SELECT *, month(inicio) "
     "AS mes FROM viagens) TO '<lago>/particionado' (FORMAT parquet, PARTITION_BY (mes), OVERWRITE_OR_IGNORE)`. "
     "Liste as pastas criadas.",
     r'''lago = RAIZ / "saidas" / "lago"
con.execute(f"COPY (SELECT *, month(inicio) AS mes FROM viagens) TO '{(lago / 'particionado').as_posix()}' (FORMAT parquet, PARTITION_BY (mes), OVERWRITE_OR_IGNORE)")
print(sorted(p.name for p in (lago / "particionado").iterdir()))'''),

    ("tarefa",
     "**Tabela externa e poda de partições.** Crie a view `ext_viagens` sobre `read_parquet('<lago>/particionado/*/*.parquet', "
     "hive_partitioning = true)`. Compare o tempo de contar as viagens de março (`WHERE mes = 3`) na view externa e "
     "a quantidade de arquivos lidos (`EXPLAIN ANALYZE`, procure \"File Filters\" e \"Scanning Files\").",
     r'''con.execute(f"CREATE OR REPLACE VIEW ext_viagens AS SELECT * FROM read_parquet('{(lago / 'particionado').as_posix()}/*/*.parquet', hive_partitioning = true)")
t = time.perf_counter(); n = con.execute("SELECT COUNT(*) FROM ext_viagens WHERE mes = 3").fetchone()[0]
print(f"março: {n:,} viagens em {time.perf_counter() - t:.3f}s")
plano = con.execute("EXPLAIN ANALYZE SELECT COUNT(*) FROM ext_viagens WHERE mes = 3").fetchall()[0][1]
print("\n".join(l for l in plano.splitlines() if "File" in l or "Scanning" in l or "Filters" in l))'''),

    ("tarefa",
     "**CSV sujo.** Gere um CSV com 5 linhas boas e 2 ruins (uma com texto no lugar do número, outra com colunas a "
     "menos). Tente ler normalmente (dá erro) e depois com `ignore_errors = true` e com `store_rejects = true`, "
     "consultando a tabela `reject_errors` para saber **o que** foi rejeitado.",
     r'''sujo = lago / "sujo.csv"
sujo.write_text("viagem_id,duracao_s,estacao\n1,300,5\n2,abc,7\n3,420,9\n4,510\n5,600,1\n6,90,2\n7,120,3\n", encoding="utf-8")
try:
    con.execute(f"SELECT * FROM read_csv('{sujo.as_posix()}', header=true, columns={{'viagem_id':'INT','duracao_s':'INT','estacao':'INT'}})").fetchall()
except Exception as e:
    print("ERRO:", str(e).splitlines()[0][:120])
print(con.execute(f"SELECT * FROM read_csv('{sujo.as_posix()}', header=true, columns={{'viagem_id':'INT','duracao_s':'INT','estacao':'INT'}}, store_rejects=true)").fetchall())
print(con.execute("SELECT line, column_name, error_type FROM reject_errors").fetchall())'''),
]
