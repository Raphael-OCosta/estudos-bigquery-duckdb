TITULO = "Administrar e proteger os dados"
MISSAO = (
    "O último capítulo do livro trata de segurança, acesso, disponibilidade e conformidade. O DuckDB não tem "
    "usuários e papéis como o BigQuery, mas os **padrões** se aplicam a qualquer warehouse, e você vai implementá-los "
    "com views e macros:\n"
    "- **segurança por linha** (cada gestor só vê o seu bairro);\n"
    "- **mascaramento de colunas** (idade em faixa e ID com hash);\n"
    "- um **registro de auditoria** das consultas;\n"
    "- **backup e restauração** do banco (`EXPORT` e `IMPORT DATABASE`)."
)
ENTREGA = "as views `vw_gestor_batel` (linha) e `vw_viagens_anonimas` (coluna), a tabela `auditoria` alimentada por uma função Python e um backup restaurado e conferido."
LEITURA = [("10. Identity and Access Management", 479), ("10. Administering BigQuery", 483),
           ("10. Availability, Disaster Recovery, and Encryption", 490), ("10. Regulatory Compliance", 496)]

PASSOS = [
    ("pronto", "**Conexão.**", '''con = conectar("PKG")
%load_ext sql
%sql con
%config SqlMagic.displaylimit = 15
%config SqlMagic.feedback = 0'''),

    ("texto",
     "## Ideia em 30 segundos\n"
     "- **Menor privilégio:** cada pessoa vê **só** o que precisa.\n"
     "- No BigQuery, isso se faz com papéis (IAM), *row access policies*, *policy tags* nas colunas e *authorized "
     "views*.\n"
     "- O padrão comum é **não dar acesso à tabela bruta**, e sim a views que filtram as linhas e mascaram as colunas "
     "sensíveis.\n"
     "- **LGPD:** dados pessoais minimizados, pseudonimizados e com registro de acesso."),

    ("tarefa",
     "**Segurança por linha.** Crie `vw_gestor_batel`, que mostra apenas as viagens que **saem** de estações do "
     "bairro Batel. Confira que ela não traz nenhuma linha de outro bairro e quantas viagens o gestor enxerga.",
     r'''%%sql
CREATE OR REPLACE VIEW vw_gestor_batel AS
SELECT v.* FROM viagens v JOIN estacoes e ON v.estacao_ini = e.estacao_id WHERE e.bairro = 'Batel';
SELECT COUNT(*) AS viagens_visiveis,
       (SELECT COUNT(*) FROM vw_gestor_batel g JOIN estacoes e ON g.estacao_ini = e.estacao_id WHERE e.bairro <> 'Batel') AS vazamentos
FROM vw_gestor_batel;'''),

    ("tarefa",
     "**Mascaramento de colunas.** Crie `vw_viagens_anonimas`, para o time de ciência de dados, com:\n"
     "- a bicicleta pseudonimizada (`md5(bicicleta_id || 'sal-secreto')`, os 12 primeiros caracteres);\n"
     "- a idade trocada por faixa (`16-24`, `25-39`...);\n"
     "- o horário arredondado para a hora;\n"
     "- sem o app.\n\n"
     "Mostre 5 linhas.",
     r'''%%sql
CREATE OR REPLACE VIEW vw_viagens_anonimas AS
SELECT viagem_id, left(md5(CAST(bicicleta_id AS VARCHAR) || 'sal-secreto'), 12) AS bicicleta_pseudo,
       date_trunc('hour', inicio) AS hora, duracao_s, estacao_ini, estacao_fim, usuario.tipo AS tipo_usuario,
       CASE WHEN usuario.idade < 25 THEN '16-24' WHEN usuario.idade < 40 THEN '25-39' WHEN usuario.idade < 60 THEN '40-59' ELSE '60+' END AS faixa_idade
FROM viagens;
SELECT * FROM vw_viagens_anonimas LIMIT 5;'''),

    ("tarefa",
     "**Auditoria.** Crie a tabela `auditoria (momento, usuario, consulta, linhas)` e a função Python `consultar(sql, "
     "usuario)`, que roda a consulta e **registra** quem consultou o quê e quantas linhas recebeu. Faça três "
     "consultas como usuários diferentes e mostre o log.",
     r'''con.execute("CREATE TABLE IF NOT EXISTS auditoria (momento TIMESTAMP, usuario VARCHAR, consulta VARCHAR, linhas BIGINT)")
def consultar(sql, usuario):
    df = con.execute(sql).df()
    con.execute("INSERT INTO auditoria VALUES (now(), ?, ?, ?)", [usuario, sql, len(df)])
    return df
consultar("SELECT * FROM vw_gestor_batel LIMIT 100", "gestor.batel")
consultar("SELECT faixa_idade, COUNT(*) FROM vw_viagens_anonimas GROUP BY 1", "cientista.dados")
consultar("SELECT COUNT(*) FROM viagens", "admin")
print(con.execute("SELECT usuario, consulta, linhas FROM auditoria ORDER BY momento DESC LIMIT 3").df())'''),

    ("tarefa",
     "**Backup e restauração.** Exporte o banco inteiro para `../saidas/backup` (`EXPORT DATABASE ... (FORMAT "
     "parquet)`), abra um banco novo **em memória**, importe (`IMPORT DATABASE`) e confira que as contagens das "
     "tabelas batem. Um backup que nunca foi restaurado não é backup.",
     r'''import duckdb, shutil
destino = (RAIZ / "saidas" / "backup")
shutil.rmtree(destino, ignore_errors=True)
con.execute(f"EXPORT DATABASE '{destino.as_posix()}' (FORMAT parquet)")
novo = duckdb.connect()
novo.execute(f"IMPORT DATABASE '{destino.as_posix()}'")
for t in ["viagens", "estacoes", "clima", "auditoria"]:
    print(f"{t:<10}", con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0], "=", novo.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])'''),
]
