TITULO = "Tipos, funções e operadores (e um pouco de GIS)"
MISSAO = (
    "O capítulo 3 é o dicionário do dia a dia. Você vai usar:\n"
    "- números e divisões seguras;\n"
    "- **lógica de três valores** com `NULL`;\n"
    "- funções de **texto** e expressões regulares;\n"
    "- **timestamps** com fuso horário;\n"
    "- uma macro de **distância geográfica**: o BigQuery tem `ST_DISTANCE`, e aqui você cria a sua.\n\n"
    "Com isso, calcula a velocidade média de cada viagem e acha viagens \"impossíveis\" (dados ruins)."
)
ENTREGA = "as macros `haversine_km` e `velocidade_kmh`, o relatório de viagens suspeitas e o padrão horário no fuso de Brasília."
LEITURA = [("3. Numeric Types and Functions", 85), ("3. Working with BOOL", 89), ("3. String Functions", 94),
           ("3. Working with TIMESTAMP", 99), ("3. Working with GIS Functions", 102)]

PASSOS = [
    ("pronto", "**Conexão.**", '''con = conectar("PKG")
%load_ext sql
%sql con
%config SqlMagic.displaylimit = 15
%config SqlMagic.feedback = 0'''),

    ("texto",
     "## Ideia em 30 segundos\n"
     "- **Divisão por zero:** no BigQuery se usa `SAFE_DIVIDE`; no DuckDB, `x / NULLIF(y, 0)`.\n"
     "- **Conversão que pode falhar:** `SAFE_CAST` no BigQuery e `TRY_CAST` no DuckDB.\n"
     "- **NULL:** `NULL AND FALSE` é `FALSE`, mas `NULL AND TRUE` é `NULL`.\n"
     "- **Timestamps:** guardados em UTC; mostre no fuso local com `AT TIME ZONE`.\n"
     "- **Macros** (`CREATE MACRO`): são as funções do usuário (UDF) do DuckDB."),

    ("tarefa",
     "**Números seguros e NULL.** Mostre, numa linha:\n"
     "- `10 / NULLIF(0, 0)`;\n"
     "- `TRY_CAST('12,5' AS DOUBLE)` e `TRY_CAST('12.5' AS DOUBLE)`;\n"
     "- `NULL AND FALSE` e `NULL AND TRUE`;\n"
     "- `COALESCE(NULL, 0)`;\n"
     "- `ROUND(2.675, 2)` e `ROUND(2.675::DECIMAL(10,3), 2)` (a diferença entre `float` e `decimal`).",
     r'''%%sql
SELECT 10 / NULLIF(0, 0) AS divisao_segura, TRY_CAST('12,5' AS DOUBLE) AS virgula, TRY_CAST('12.5' AS DOUBLE) AS ponto,
       NULL AND FALSE AS null_and_false, NULL AND TRUE AS null_and_true, COALESCE(NULL, 0) AS coalesce,
       ROUND(2.675, 2) AS arred_float, ROUND(2.675::DECIMAL(10,3), 2) AS arred_decimal;'''),

    ("tarefa",
     "**Macros de distância e velocidade.** Crie `haversine_km(lat1, lon1, lat2, lon2)` e `velocidade_kmh(km, "
     "segundos)` com `CREATE OR REPLACE MACRO`. Teste a distância entre as estações 1 e 2.",
     r'''%%sql
CREATE OR REPLACE MACRO haversine_km(lat1, lon1, lat2, lon2) AS
  2 * 6371 * asin(sqrt(pow(sin(radians(lat2 - lat1) / 2), 2) + cos(radians(lat1)) * cos(radians(lat2)) * pow(sin(radians(lon2 - lon1) / 2), 2)));
CREATE OR REPLACE MACRO velocidade_kmh(km, segundos) AS km / NULLIF(segundos / 3600.0, 0);
SELECT a.nome, b.nome, ROUND(haversine_km(a.lat, a.lon, b.lat, b.lon), 2) AS km
FROM estacoes a, estacoes b WHERE a.estacao_id = 1 AND b.estacao_id = 2;'''),

    ("tarefa",
     "**Viagens impossíveis.** Calcule a velocidade em linha reta de cada viagem entre estações diferentes. Conte "
     "as viagens acima de 30 km/h (suspeitas: é bicicleta compartilhada) e mostre as 5 mais rápidas, com origem, "
     "destino, km e minutos.",
     r'''%%sql
WITH vel AS (
  SELECT v.viagem_id, o.nome AS origem, d.nome AS destino, haversine_km(o.lat, o.lon, d.lat, d.lon) AS km, v.duracao_s
  FROM viagens v JOIN estacoes o ON v.estacao_ini = o.estacao_id JOIN estacoes d ON v.estacao_fim = d.estacao_id
  WHERE v.estacao_ini <> v.estacao_fim)
SELECT viagem_id, origem, destino, ROUND(km, 2) AS km, duracao_s / 60 AS minutos, ROUND(velocidade_kmh(km, duracao_s), 1) AS kmh,
       COUNT(*) FILTER (WHERE velocidade_kmh(km, duracao_s) > 30) OVER () AS total_suspeitas
FROM vel ORDER BY kmh DESC LIMIT 5;'''),

    ("tarefa",
     "**Texto e regex.** Nas estações:\n"
     "- o número no nome (`regexp_extract(nome, '\\d+')`);\n"
     "- o bairro em maiúsculas e sem acento (`strip_accents`);\n"
     "- um código `UPPER(LEFT(bairro, 3)) || '-' || LPAD(...)`;\n"
     "- as estações cujo bairro começa com vogal (`regexp_matches`).",
     r'''%%sql
SELECT nome, regexp_extract(nome, '\d+') AS numero, upper(strip_accents(bairro)) AS bairro_normalizado,
       upper(left(strip_accents(bairro), 3)) || '-' || lpad(CAST(estacao_id AS VARCHAR), 3, '0') AS codigo,
       regexp_matches(strip_accents(bairro), '^[AEIOU]') AS bairro_com_vogal
FROM estacoes ORDER BY estacao_id LIMIT 10;'''),

    ("tarefa",
     "**Timestamps e fuso.** Os horários foram gravados como \"relógio local\". Trate-os como UTC-3: converta para "
     "`TIMESTAMPTZ` com `timezone('America/Sao_Paulo', inicio)` e conte as viagens por hora local e dia da semana "
     "(`dayname`). Onde estão os picos?",
     r'''%%sql
SELECT hour(inicio) AS hora, COUNT(*) AS viagens, ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct,
       repeat('█', CAST(COUNT(*) / 12000 AS INTEGER)) AS barra
FROM viagens GROUP BY 1 ORDER BY 1;'''),
]
