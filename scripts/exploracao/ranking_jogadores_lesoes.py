
import pandas as pd
from pathlib import Path

base = Path(__file__).resolve().parents[2]

arquivo_lesoes = base / "data" / "interim" / "lesoes_distribuidas.csv"
arquivo_jogadores = base / "data" / "raw" / "transfermarkt" / "player_profiles.csv"
pasta_saida = base / "data" / "processed"

pasta_saida.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(arquivo_lesoes, dtype={"player_id": str})
jogadores = pd.read_csv(
    arquivo_jogadores,
    encoding="utf-8-sig",
    dtype={"player_id": str}
)

temporadas = [
    "15/16", "16/17", "17/18", "18/19", "19/20",
    "20/21", "21/22", "22/23", "23/24", "24/25"
]

df["player_id"] = df["player_id"].str.strip()
jogadores["player_id"] = jogadores["player_id"].str.strip()

df = df[df["season_name"].isin(temporadas)].copy()

df["id_lesao"] = df["id_lesao"].astype(str)
df["days_missed_clube"] = pd.to_numeric(
    df["days_missed_clube"], errors="coerce"
).fillna(0)

jogadores = jogadores[
    ["player_id", "player_name"]
].dropna(subset=["player_id"])

jogadores = jogadores.drop_duplicates(
    subset=["player_id"],
    keep="first"
)

# Ranking geral de jogadores
ranking_geral = (
    df.groupby("player_id")
    .agg(
        quantidade_lesoes=("id_lesao", "nunique"),
        dias_ausencia=("days_missed_clube", "sum"),
        temporadas_com_lesao=("season_name", "nunique")
    )
    .reset_index()
)

ranking_geral = ranking_geral.merge(
    jogadores,
    on="player_id",
    how="left"
)

ranking_geral["player_name"] = ranking_geral[
    "player_name"
].fillna("Nome não encontrado")

ranking_geral = ranking_geral.sort_values(
    ["quantidade_lesoes", "dias_ausencia"],
    ascending=[False, False]
).reset_index(drop=True)

ranking_geral.insert(
    0, "posicao",
    range(1, len(ranking_geral) + 1)
)

ranking_geral.to_csv(
    pasta_saida / "ranking_jogadores_lesoes.csv",
    index=False,
    encoding="utf-8-sig"
)

# Ranking por dias de ausência
ranking_dias = ranking_geral.sort_values(
    ["dias_ausencia", "quantidade_lesoes"],
    ascending=[False, False]
).reset_index(drop=True)

ranking_dias["posicao"] = range(1, len(ranking_dias) + 1)

ranking_dias.to_csv(
    pasta_saida / "ranking_jogadores_dias_ausencia.csv",
    index=False,
    encoding="utf-8-sig"
)

# Ranking por temporada
ranking_temporadas = (
    df.groupby(["season_name", "player_id"])
    .agg(
        quantidade_lesoes=("id_lesao", "nunique"),
        dias_ausencia=("days_missed_clube", "sum")
    )
    .reset_index()
)

ranking_temporadas = ranking_temporadas.merge(
    jogadores,
    on="player_id",
    how="left"
)

ranking_temporadas["player_name"] = ranking_temporadas[
    "player_name"
].fillna("Nome não encontrado")

ranking_temporadas = ranking_temporadas.sort_values(
    ["season_name", "quantidade_lesoes", "dias_ausencia"],
    ascending=[True, False, False]
).reset_index(drop=True)

ranking_temporadas["posicao"] = (
    ranking_temporadas.groupby("season_name")
    .cumcount() + 1
)

ranking_temporadas = ranking_temporadas[
    [
        "season_name",
        "posicao",
        "player_id",
        "player_name",
        "quantidade_lesoes",
        "dias_ausencia"
    ]
]

ranking_temporadas.to_csv(
    pasta_saida / "ranking_jogadores_por_temporada.csv",
    index=False,
    encoding="utf-8-sig"
)

# Exibição dos resultados
colunas = [
    "posicao",
    "player_id",
    "player_name",
    "quantidade_lesoes",
    "dias_ausencia",
    "temporadas_com_lesao"
]

print("\n========== TOP 20 JOGADORES COM MAIS LESOES ==========")
print(ranking_geral[colunas].head(20).to_string(index=False))

print("\n========== TOP 20 JOGADORES COM MAIS DIAS DE AUSENCIA ==========")
print(ranking_dias[colunas].head(20).to_string(index=False))

print("\n========== PRIMEIROS 10 DE CADA TEMPORADA ==========")

for temporada in temporadas:
    resultado = ranking_temporadas[
        ranking_temporadas["season_name"] == temporada
    ].head(10)

    print(f"\n--- TEMPORADA {temporada} ---")
    print(resultado.to_string(index=False))

# Verificação da associação dos nomes
ids_lesoes = set(df["player_id"])
ids_jogadores = set(jogadores["player_id"])

ids_sem_nome = ids_lesoes - ids_jogadores

print("\n========== VALIDACAO DOS NOMES ==========")
print("Jogadores nos dados de lesões:", len(ids_lesoes))
print("Jogadores encontrados na base de perfis:", len(ids_lesoes & ids_jogadores))
print("Jogadores sem correspondência:", len(ids_sem_nome))

print("\n========== RESUMO ==========")
print("Lesões distintas:", df["id_lesao"].nunique())
print("Dias de ausência:", int(df["days_missed_clube"].sum()))

print("\nArquivos gerados:")
print(pasta_saida / "ranking_jogadores_lesoes.csv")
print(pasta_saida / "ranking_jogadores_dias_ausencia.csv")
print(pasta_saida / "ranking_jogadores_por_temporada.csv")

