# Estudos — *Google BigQuery: The Definitive Guide* (Lakshmanan e Tigani) · trilha prática com DuckDB

> **A melhor forma de estudar um livro técnico é ler e praticar ao mesmo tempo.**
> Aqui a prática vem primeiro. Cada capítulo é uma **missão** curta: você lê só o essencial e escreve SQL de data warehouse.

O livro ensina a pensar como um data warehouse colunar e sem servidor: SQL com arrays e STRUCTs, carga e tabelas externas, arquitetura (Dremel), desempenho e custo, consultas avançadas, ML no warehouse e segurança. Para estudar **sem conta no Google Cloud e sem custo**, o papel do BigQuery fica com o **DuckDB**, também colunar e com um SQL muito parecido. Os dados são 1,2 milhão de viagens fictícias de **bicicletas compartilhadas em Curitiba**.

## A trilha (42 passos)

| Cap. | Missão | Você constrói |
|---|---|---|
| 1 | Warehouse colunar | consulta direta em arquivo, `parquet_metadata`, CSV × Parquet, `SELECT *` × colunas |
| 2 | Essencial das consultas | tabelas e views, **STRUCT**, **ARRAY_AGG + UNNEST**, joins, `COPY TO` |
| 3 | Tipos e funções | divisão segura, `TRY_CAST`, NULL, macros `haversine_km`/`velocidade_kmh`, regex, horários |
| 4 | Carga e fontes externas | esquema declarado, **Parquet particionado (Hive)**, tabela externa e poda, CSV sujo com `reject_errors` |
| 5 | Desenvolvimento | consultas **parametrizadas** × injeção, SQL × pandas, UDF Python, relatório por estação |
| 6 | Desempenho e custo | bytes lidos por coluna, **zone maps e clusterização**, HyperLogLog, tabela de resumo |
| 7 | Consultas avançadas | macro de tabela, **QUALIFY**, CTE recursiva, PIVOT/UNPIVOT, lambdas em listas, GROUPING SETS |
| 8 | ML no warehouse | **regressão pelas equações normais em SQL** (R² 0,95), previsão, **k-means em SQL**, recomendação por lift |
| 9 | Administração e segurança | segurança por linha, mascaramento, auditoria, backup e restauração testados |

## Correspondência BigQuery → DuckDB

| BigQuery | DuckDB |
|---|---|
| `SAFE_DIVIDE`, `SAFE_CAST` | `x / NULLIF(y, 0)`, `TRY_CAST` |
| `ARRAY`, `STRUCT`, `UNNEST` | `LIST`, `STRUCT`, `UNNEST` |
| tabela externa | consulta direta em arquivos (`'arquivo.parquet'`, `read_parquet`) |
| partição / *clustering* | pastas Hive + ordenação com zone maps |
| `CREATE MODEL` (BigQuery ML) | o mesmo cálculo feito em SQL (equações normais, k-means iterado) |
| IAM, *row access policy*, *policy tag* | views que filtram linhas e mascaram colunas |

## Como usar

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-estudos.txt
.venv\Scripts\python.exe ferramentas\testar_cadernos.py   # opcional: roda o gabarito (0 erros)
```

Abra `praticar/cap01_*.ipynb` no VS Code e escolha o kernel `.venv`. A primeira execução gera o "lago" em `saidas/lago` (cerca de 40 MB). O [Guia de Estudos (PDF)](Guia_de_Estudos.pdf) mostra o mapa e a rotina.

## Direitos autorais

O livro **não** está neste repositório. Use a sua própria cópia.
As missões, os cadernos, os dados fictícios, os scripts e o guia são autorais, sob licença [MIT](LICENSE).
