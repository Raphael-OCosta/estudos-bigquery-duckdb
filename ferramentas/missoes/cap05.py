TITULO = "Desenvolver com o warehouse: Python, parâmetros e UDFs"
MISSAO = (
    "O capítulo 5 mostra o BigQuery usado **de dentro de programas**. Você vai:\n"
    "- rodar consultas pela API Python;\n"
    "- usar **parâmetros** (nunca concatenar texto: é o caminho da injeção de SQL);\n"
    "- trocar dados com o pandas pelo Arrow, sem cópia;\n"
    "- registrar uma **UDF em Python**;\n"
    "- escrever um pequeno \"script\" que roda a mesma análise para várias estações e salva um relatório."
)
ENTREGA = "o módulo `PKG/relatorio_estacao.py`, que gera o resumo de uma estação com consultas parametrizadas, e a comparação SQL × pandas."
LEITURA = [("5. Developing Programmatically", 160), ("5. Accessing BigQuery from Data Science Tools", 195), ("5. Bash Scripting with BigQuery", 217)]

PASSOS = [
    ("pronto", "**Conexão.**", '''con = conectar("PKG")
%load_ext sql
%sql con
%config SqlMagic.displaylimit = 15
%config SqlMagic.feedback = 0'''),

    ("texto",
     "## Ideia em 30 segundos\n"
     "- **Parâmetros:** `con.execute(\"... WHERE estacao_ini = ?\", [42])` deixa o banco tratar o valor como **dado**, "
     "não como código. Concatenar o texto do usuário abre a porta para a injeção de SQL.\n"
     "- **Arrow:** o formato colunar em memória que DuckDB, pandas, Polars e o cliente do BigQuery compartilham. Por "
     "isso o `.df()` é instantâneo."),

    ("tarefa",
     "**Parâmetro × concatenação.** Busque as viagens de uma estação com `?`. Depois mostre o perigo: monte a "
     "consulta concatenando o texto `\"1 OR 1=1\"` e veja que ela devolve **todas** as viagens; com parâmetro, a "
     "mesma entrada dá erro de tipo (seguro).",
     r'''print(con.execute("SELECT COUNT(*) FROM viagens WHERE estacao_ini = ?", [1]).fetchone())
entrada = "1 OR 1=1"
print("concatenado:", con.execute(f"SELECT COUNT(*) FROM viagens WHERE estacao_ini = {entrada}").fetchone())
try:
    con.execute("SELECT COUNT(*) FROM viagens WHERE estacao_ini = ?", [entrada]).fetchone()
except Exception as e:
    print("com parâmetro:", type(e).__name__)'''),

    ("tarefa",
     "**SQL × pandas.** Calcule a duração média por estação de origem (a) no DuckDB e (b) trazendo a tabela inteira "
     "para o pandas e fazendo `groupby`. Meça os dois tempos e confira que os resultados batem.",
     r'''t0 = time.perf_counter(); a = con.execute("SELECT estacao_ini, AVG(duracao_s) AS m FROM viagens GROUP BY 1 ORDER BY 1").df(); t1 = time.perf_counter()
tudo = con.execute("SELECT estacao_ini, duracao_s FROM viagens").df(); b = tudo.groupby("estacao_ini")["duracao_s"].mean(); t2 = time.perf_counter()
print(f"DuckDB {t1 - t0:.3f}s | pandas (com transferência) {t2 - t1:.3f}s | bate: {np.allclose(a.m.values, b.values)}")'''),

    ("tarefa",
     "**UDF em Python.** Registre com `con.create_function` a função `faixa_etaria(idade) -> str` (\"jovem\" < 25, "
     "\"adulto\" < 60, \"sênior\") e use-a no SQL para contar as viagens por faixa e tipo de usuário. Compare o tempo "
     "com a mesma lógica num `CASE` nativo.",
     r'''def faixa_etaria(idade: int) -> str:              # os tipos vêm das anotações
    return "jovem" if idade < 25 else ("adulto" if idade < 60 else "sênior")
try:
    con.remove_function("faixa_etaria")
except Exception:
    pass
con.create_function("faixa_etaria", faixa_etaria)
t0 = time.perf_counter(); r1 = con.execute("SELECT faixa_etaria(usuario.idade) f, COUNT(*) n FROM viagens GROUP BY 1 ORDER BY 1").fetchall(); t1 = time.perf_counter()
r2 = con.execute("SELECT CASE WHEN usuario.idade < 25 THEN 'jovem' WHEN usuario.idade < 60 THEN 'adulto' ELSE 'sênior' END f, COUNT(*) n FROM viagens GROUP BY 1 ORDER BY 1").fetchall(); t2 = time.perf_counter()
print(r1, "| iguais:", r1 == r2); print(f"UDF Python {t1 - t0:.2f}s | CASE nativo {t2 - t1:.3f}s")'''),

    ("arquivo",
     "**O relatório por estação.** Crie `relatorio_estacao.py` com `resumo(con, estacao_id)`: um dicionário com o "
     "nome, o bairro, as viagens que saem, as que chegam, o saldo, o destino mais comum e a hora de pico. Use "
     "**apenas** consultas parametrizadas.",
     "relatorio_estacao.py",
     r'''"""Resumo de uma estação, sempre com consultas parametrizadas."""


def resumo(con, estacao_id):
    nome, bairro = con.execute("SELECT nome, bairro FROM estacoes WHERE estacao_id = ?", [estacao_id]).fetchone()
    saem = con.execute("SELECT COUNT(*) FROM viagens WHERE estacao_ini = ?", [estacao_id]).fetchone()[0]
    chegam = con.execute("SELECT COUNT(*) FROM viagens WHERE estacao_fim = ?", [estacao_id]).fetchone()[0]
    destino = con.execute("""SELECT e.nome FROM viagens v JOIN estacoes e ON v.estacao_fim = e.estacao_id
                             WHERE v.estacao_ini = ? AND v.estacao_fim <> ? GROUP BY e.nome ORDER BY COUNT(*) DESC LIMIT 1""",
                          [estacao_id, estacao_id]).fetchone()[0]
    pico = con.execute("SELECT hour(inicio) FROM viagens WHERE estacao_ini = ? GROUP BY 1 ORDER BY COUNT(*) DESC LIMIT 1",
                       [estacao_id]).fetchone()[0]
    return {"estacao": nome, "bairro": bairro, "saem": saem, "chegam": chegam, "saldo": chegam - saem,
            "destino_mais_comum": destino, "hora_pico": pico}'''),

    ("tarefa",
     "**O script.** Rode o `resumo` para as 5 estações com mais saídas, monte um DataFrame e salve em "
     "`../saidas/relatorio_estacoes.csv`. As estações com saldo muito negativo precisam de **rebalanceamento** "
     "(caminhão levando bicicletas).",
     r'''from PKG.relatorio_estacao import resumo
top = [r[0] for r in con.execute("SELECT estacao_ini FROM viagens GROUP BY 1 ORDER BY COUNT(*) DESC LIMIT 5").fetchall()]
rel = pd.DataFrame([resumo(con, e) for e in top]); rel.to_csv("../saidas/relatorio_estacoes.csv", index=False)
display(rel)'''),
]
