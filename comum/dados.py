"""O "BigQuery local": DuckDB + arquivos Parquet com as viagens das bicicletas compartilhadas de Curitiba (fictícias).

Use nos cadernos com `from dados import *` (a Preparação já faz isso) e depois:

    con = conectar("PKG")            # banco DuckDB do caderno (praticar e gabarito separados)
    %load_ext sql
    %sql con --alias bq

Arquivos gerados uma vez em saidas/lago/ (como um data lake):
  viagens.parquet     1,2 milhão de viagens (2024), com STRUCT do usuário e lista de estações do trajeto
  viagens.csv         as mesmas 200 mil primeiras viagens em CSV (para comparar formatos)
  estacoes.parquet    60 estações com latitude e longitude
  clima.csv           clima diário (temperatura, chuva)
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
LAGO = RAIZ / "saidas" / "lago"
LAGO.mkdir(parents=True, exist_ok=True)


def gerar_lago(n=1_200_000, semente=3, forcar=False):
    arqs = {"viagens": LAGO / "viagens.parquet", "viagens_csv": LAGO / "viagens.csv", "estacoes": LAGO / "estacoes.parquet",
            "clima": LAGO / "clima.csv"}
    if not forcar and all(p.exists() for p in arqs.values()):
        return arqs
    r = np.random.default_rng(semente)
    bairros = ["Centro", "Batel", "Água Verde", "Rebouças", "Juvevê", "Cabral", "Portão", "Bigorrilho", "Mercês", "Alto da XV"]
    est = pd.DataFrame({"estacao_id": np.arange(1, 61), "nome": [f"Estação {i:02d}" for i in range(1, 61)],
                        "bairro": r.choice(bairros, 60), "lat": np.round(-25.43 + r.normal(0, .02, 60), 5),
                        "lon": np.round(-49.27 + r.normal(0, .02, 60), 5), "vagas": r.integers(10, 40, 60)})
    est.to_parquet(arqs["estacoes"], index=False)
    dias = pd.date_range("2024-01-01", "2024-12-31", freq="D")
    temp = 18 + 6 * np.sin((dias.dayofyear - 30) / 365 * 2 * np.pi) + r.normal(0, 2.5, len(dias))
    chuva = np.where(r.random(len(dias)) < .35, r.gamma(1.5, 8, len(dias)), 0)
    clima = pd.DataFrame({"dia": dias.date, "temp_media": np.round(temp, 1), "chuva_mm": np.round(chuva, 1)})
    clima.to_csv(arqs["clima"], index=False)
    # demanda diária depende do clima e do dia da semana
    fim_semana = dias.dayofweek >= 5
    demanda = np.clip(np.asarray(1.0 + 0.04 * (temp - 18) - 0.025 * chuva - 0.25 * fim_semana, dtype=float), 0.2, None)
    dia_idx = r.choice(len(dias), n, p=demanda / demanda.sum())
    hora = np.where(r.random(n) < .5, r.normal(8, 1.2, n), r.normal(18, 1.5, n)) % 24
    inicio = pd.to_datetime(dias[dia_idx]) + pd.to_timedelta(hora * 3600, unit="s")
    pop = r.dirichlet(np.ones(60) * .7)
    e_ini = r.choice(est.estacao_id, n, p=pop)
    e_fim = r.choice(est.estacao_id, n, p=pop)
    tipo = r.choice(["assinante", "avulso"], n, p=[.7, .3])
    dur = np.round(np.clip(r.lognormal(6.6, .55, n) * np.where(tipo == "avulso", 1.6, 1.0), 60, 4 * 3600)).astype(int)
    idade = np.clip(r.normal(34, 11, n), 16, 80).astype(int)
    viagens = pd.DataFrame({
        "viagem_id": np.arange(1, n + 1), "bicicleta_id": r.integers(1, 801, n), "inicio": inicio,
        "duracao_s": dur, "estacao_ini": e_ini, "estacao_fim": e_fim,
        "usuario": [{"tipo": t, "idade": int(i), "app": a} for t, i, a in zip(tipo, idade, r.choice(["android", "ios", "web"], n, p=[.6, .3, .1]))],
        "valor": np.round(np.where(tipo == "avulso", 3 + dur / 600 * 1.5, 0), 2)})
    viagens = viagens.sort_values("inicio").reset_index(drop=True)
    viagens["viagem_id"] = np.arange(1, n + 1)
    viagens.to_parquet(arqs["viagens"], index=False, row_group_size=100_000)
    plano = viagens.head(200_000).copy()
    plano["tipo_usuario"] = [u["tipo"] for u in plano.usuario]
    plano.drop(columns="usuario").to_csv(arqs["viagens_csv"], index=False)
    return arqs


def conectar(pacote):
    import duckdb
    nome = "gabarito.duckdb" if pacote.startswith("gabarito") else "pratica.duckdb"
    con = duckdb.connect(str(RAIZ / "saidas" / nome))
    gerar_lago()
    con.execute(f"SET GLOBAL file_search_path = '{LAGO.as_posix()}'")
    return con
