TITULO = "Machine learning dentro do warehouse"
MISSAO = (
    "O BigQuery ML treina modelos com `CREATE MODEL` sem tirar os dados do warehouse. O DuckDB não tem isso, então "
    "você vai fazer o que o BigQuery ML faz por baixo, **em SQL**:\n"
    "- uma **regressão linear** de viagens por dia, com clima e fim de semana, resolvida pelas equações normais "
    "calculadas com agregados;\n"
    "- **k-means** das estações, iterado em SQL;\n"
    "- uma **recomendação** de destinos por co-ocorrência.\n\n"
    "Assim fica claro o que é treinar e o que é só agregar."
)
ENTREGA = "o modelo de demanda (coeficientes e R² calculados no SQL e conferidos com NumPy), os grupos de estações e as recomendações de destino."
LEITURA = [("9. What Is Machine Learning?", 420), ("9. Building a Regression Model", 425), ("9. Building a Classification Model", 440),
           ("9. k-Means Clustering", 449), ("9. Recommender Systems", 454)]

PASSOS = [
    ("pronto", "**Conexão.**", '''con = conectar("PKG")
%load_ext sql
%sql con
%config SqlMagic.displaylimit = 15
%config SqlMagic.feedback = 0'''),

    ("texto",
     "## Ideia em 30 segundos\n"
     "A regressão linear `y = Xw` tem solução fechada: `w = (XᵀX)⁻¹ Xᵀy`. As matrizes `XᵀX` e `Xᵀy` são **somas de "
     "produtos**, ou seja, agregados de SQL. O warehouse calcula as somas sobre bilhões de linhas, e a inversão é de "
     "uma matriz pequena (4×4). É exatamente assim que o treino escala."),

    ("tarefa",
     "**A base de treino.** Crie `treino_dia` com uma linha por dia: as viagens, a temperatura, a chuva e "
     "`fim_semana` (`dayofweek` em 0 ou 6), a partir da `vw_viagens_dia` do cap. 2 (ou da junção com `clima`).",
     r'''%%sql
CREATE OR REPLACE TABLE treino_dia AS
SELECT CAST(v.inicio AS DATE) AS dia, COUNT(*) AS viagens, ANY_VALUE(c.temp_media) AS temp, ANY_VALUE(c.chuva_mm) AS chuva,
       CAST(dayofweek(CAST(v.inicio AS DATE)) IN (0, 6) AS INTEGER) AS fim_semana
FROM viagens v JOIN clima c ON CAST(v.inicio AS DATE) = c.dia GROUP BY 1;
SELECT COUNT(*) AS dias, ROUND(AVG(viagens)) AS media, MIN(viagens) AS minimo, MAX(viagens) AS maximo FROM treino_dia;'''),

    ("tarefa",
     "**Treinar com SQL.** Calcule em **uma consulta** as somas que formam `XᵀX` e `Xᵀy` (com X = [1, temp, chuva, "
     "fim_semana]), traga os 14 números para o Python, resolva com `np.linalg.solve` e compare com `np.linalg.lstsq` "
     "nos dados brutos. Calcule o R² com outra consulta.",
     r'''cols = ["1", "temp", "chuva", "fim_semana"]
somas = ", ".join(f"SUM(({a}) * ({b})) AS \"{a}*{b}\"" for i, a in enumerate(cols) for b in cols[i:]) + ", " + ", ".join(f"SUM(({a}) * viagens) AS \"{a}*y\"" for a in cols)
s = con.execute(f"SELECT {somas} FROM treino_dia").df().iloc[0]
XtX = np.array([[s[f"{a}*{b}"] if f"{a}*{b}" in s else s[f"{b}*{a}"] for b in cols] for a in cols], float)
Xty = np.array([s[f"{a}*y"] for a in cols], float)
w = np.linalg.solve(XtX, Xty)
bruto = con.execute("SELECT temp, chuva, fim_semana, viagens FROM treino_dia").df()
w_np = np.linalg.lstsq(np.column_stack([np.ones(len(bruto)), bruto[["temp", "chuva", "fim_semana"]]]), bruto.viagens, rcond=None)[0]
print(dict(zip(["intercepto", "temp", "chuva", "fim_semana"], w.round(2))), "| NumPy igual:", np.allclose(w, w_np))
r2 = con.execute(f"SELECT 1 - SUM(pow(viagens - ({w[0]} + {w[1]} * temp + {w[2]} * chuva + {w[3]} * fim_semana), 2)) / SUM(pow(viagens - (SELECT AVG(viagens) FROM treino_dia), 2)) FROM treino_dia").fetchone()[0]
print("R²:", round(r2, 3))'''),

    ("tarefa",
     "**Prever (`ML.PREDICT`).** Use os coeficientes para prever, em SQL, as viagens de três dias hipotéticos: 26 °C "
     "sem chuva num dia útil, 15 °C com 30 mm num sábado e 20 °C com 5 mm num dia útil.",
     r'''hip = pd.DataFrame({"cenario": ["calor seco, dia útil", "frio chuvoso, sábado", "ameno, garoa, dia útil"], "temp": [26, 15, 20], "chuva": [0, 30, 5], "fim_semana": [0, 1, 0]})
con.register("hipoteses", hip)
print(con.execute(f"SELECT cenario, ROUND({w[0]} + {w[1]} * temp + {w[2]} * chuva + {w[3]} * fim_semana) AS viagens_previstas FROM hipoteses").df())'''),

    ("tarefa",
     "**k-means em SQL.** Agrupe as 60 estações em 4 grupos pela posição (lat e lon padronizadas). Comece com 4 "
     "estações como centróides e repita 10 vezes:\n"
     "1. atribua cada estação ao centróide mais próximo (`arg_min`);\n"
     "2. recalcule os centróides como a média do grupo.\n\n"
     "Tudo em SQL, num laço Python. Mostre o tamanho e o bairro mais comum de cada grupo.",
     r'''con.execute("CREATE OR REPLACE TABLE pts AS SELECT estacao_id, bairro, (lat - AVG(lat) OVER ()) / STDDEV(lat) OVER () AS x, (lon - AVG(lon) OVER ()) / STDDEV(lon) OVER () AS y FROM estacoes")
con.execute("CREATE OR REPLACE TABLE cent AS SELECT ROW_NUMBER() OVER () AS k, x, y FROM pts WHERE estacao_id IN (1, 15, 30, 45)")
for _ in range(10):
    con.execute("CREATE OR REPLACE TABLE atrib AS SELECT p.estacao_id, p.bairro, p.x, p.y, arg_min(c.k, pow(p.x - c.x, 2) + pow(p.y - c.y, 2)) AS k FROM pts p, cent c GROUP BY ALL")
    con.execute("CREATE OR REPLACE TABLE cent AS SELECT k, AVG(x) AS x, AVG(y) AS y FROM atrib GROUP BY k")
print(con.execute("SELECT k, COUNT(*) AS estacoes, mode(bairro) AS bairro_mais_comum FROM atrib GROUP BY k ORDER BY k").df())'''),

    ("tarefa",
     "**Recomendação de destino.** \"Quem sai da estação X costuma ir para...\": para cada origem, os 3 destinos com "
     "maior **lift** (fração dos que saem de X e vão para Y, dividida pela fração geral de quem vai para Y), com "
     "pelo menos 200 viagens. Mostre para as estações 1 e 2.",
     r'''%%sql
WITH pares AS (SELECT estacao_ini AS o, estacao_fim AS d, COUNT(*) AS n FROM viagens WHERE estacao_ini <> estacao_fim GROUP BY ALL),
tot_o AS (SELECT o, SUM(n) AS no FROM pares GROUP BY o), tot_d AS (SELECT d, SUM(n) AS nd FROM pares GROUP BY d),
total AS (SELECT SUM(n) AS t FROM pares)
SELECT p.o AS origem, p.d AS destino, p.n AS viagens, ROUND((p.n / tot_o.no) / (tot_d.nd / total.t), 2) AS lift
FROM pares p JOIN tot_o USING (o) JOIN tot_d USING (d), total
WHERE p.n >= 200 AND p.o IN (1, 2)
QUALIFY ROW_NUMBER() OVER (PARTITION BY p.o ORDER BY lift DESC) <= 3 ORDER BY origem, lift DESC;'''),
]
