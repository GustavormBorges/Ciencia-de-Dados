
import pandas as pd
from pathlib import Path

base = Path(__file__).resolve().parents[2]

arquivo_desempenho = base / "data" / "raw" / "transfermarkt" / "player_performances.txt"
arquivo_lesoes = base / "data" / "interim" / "lesoes_distribuidas.csv"
arquivo_saida = base / "data" / "processed" / "relacao_carga_partidas_lesoes_temporada_seguinte.csv"

temporadas = [
    "14/15", "15/16", "16/17", "17/18", "18/19",
    "19/20", "20/21", "21/22", "22/23", "23/24",
    "24/25"
]

temporadas_exposicao = temporadas[:-1]
temporadas_resultado = temporadas[1:]

proxima_temporada = dict(zip(temporadas_exposicao, temporadas_resultado))


def obter_temporada(data):
    if pd.isna(data):
        return None

    if data >= pd.Timestamp("2019-07-01") and data <= pd.Timestamp("2020-08-31"):
        return "19/20"

    if data >= pd.Timestamp("2020-09-01") and data <= pd.Timestamp("2021-06-30"):
        return "20/21"

    if data.month >= 7:
        ano_inicio = data.year
    else:
        ano_inicio = data.year - 1

    return f"{str(ano_inicio)[-2:]}/{str(ano_inicio + 1)[-2:]}"


print("========== LEITURA DAS BASES ==========")

desempenho = pd.read_csv(
    arquivo_desempenho,
    dtype={"player_id": str},
    low_memory=False
)

lesoes = pd.read_csv(
    arquivo_lesoes,
    dtype={"player_id": str, "id_lesao": str},
    low_memory=False
)

desempenho["player_id"] = desempenho["player_id"].str.strip()
lesoes["player_id"] = lesoes["player_id"].str.strip()

desempenho["season_name"] = desempenho["season_name"].astype(str)

desempenho = desempenho[
    desempenho["season_name"].isin(temporadas_exposicao)
].copy()

desempenho["nb_on_pitch"] = pd.to_numeric(
    desempenho["nb_on_pitch"], errors="coerce"
).fillna(0)

desempenho["subed_in"] = pd.to_numeric(
    desempenho["subed_in"], errors="coerce"
).fillna(0)

desempenho["partidas_disputadas"] = (
    desempenho["nb_on_pitch"] + desempenho["subed_in"]
)

print("Registros de desempenho no período:", len(desempenho))


print("\n========== IDENTIFICACAO DOS JOGADORES ==========")

ids_ligas = desempenho[
    desempenho["competition_id"].isin(["GB1", "FR1"])
][["player_id", "season_name"]].drop_duplicates()

print("Combinações jogador-temporada nas ligas:", len(ids_ligas))
print("Jogadores distintos:", ids_ligas["player_id"].nunique())

desempenho_filtrado = desempenho.merge(
    ids_ligas,
    on=["player_id", "season_name"],
    how="inner"
)

carga = desempenho_filtrado.groupby(
    ["player_id", "season_name"],
    as_index=False
).agg(
    partidas_disputadas=("partidas_disputadas", "sum")
)

carga["temporada_seguinte"] = carga["season_name"].map(
    proxima_temporada
)

print("Combinações com carga calculada:", len(carga))
print(
    "Média de partidas por jogador-temporada:",
    round(carga["partidas_disputadas"].mean(), 2)
)


print("\n========== IDENTIFICACAO DAS NOVAS LESOES ==========")

lesoes["from_date"] = pd.to_datetime(
    lesoes["from_date"], errors="coerce"
)

lesoes["from_date_clube"] = pd.to_datetime(
    lesoes["from_date_clube"], errors="coerce"
)

lesoes["end_date_clube"] = pd.to_datetime(
    lesoes["end_date_clube"], errors="coerce"
)

lesoes["days_missed_clube"] = pd.to_numeric(
    lesoes["days_missed_clube"], errors="coerce"
).fillna(0)

lesoes["temporada_inicio"] = lesoes["from_date"].apply(
    obter_temporada
)

inicio_na_liga = (
    lesoes["from_date"].notna()
    & lesoes["from_date_clube"].notna()
    & lesoes["end_date_clube"].notna()
    & (lesoes["from_date"] >= lesoes["from_date_clube"])
    & (lesoes["from_date"] <= lesoes["end_date_clube"])
    & lesoes["liga_identificada"].isin(
        ["Premier League", "Ligue 1"]
    )
    & lesoes["temporada_inicio"].isin(temporadas_resultado)
)

lesoes_inicio = lesoes.loc[
    inicio_na_liga,
    ["player_id", "id_lesao", "temporada_inicio"]
].drop_duplicates()

print("Lesões iniciadas nas ligas do projeto:", len(lesoes_inicio))
print("IDs de lesão distintos:", lesoes_inicio["id_lesao"].nunique())

segmentos = lesoes.merge(
    lesoes_inicio,
    on=["player_id", "id_lesao"],
    how="inner",
    suffixes=("", "_inicio")
)

segmentos = segmentos[
    segmentos["season_name"] == segmentos["temporada_inicio"]
].copy()

dias_por_lesao = segmentos.groupby(
    ["player_id", "temporada_inicio", "id_lesao"],
    as_index=False
).agg(
    dias_ausencia=("days_missed_clube", "sum")
)

lesoes_jogador = dias_por_lesao.groupby(
    ["player_id", "temporada_inicio"],
    as_index=False
).agg(
    quantidade_lesoes=("id_lesao", "nunique"),
    dias_ausencia=("dias_ausencia", "sum")
)

print("Jogadores com lesões iniciadas:", lesoes_jogador["player_id"].nunique())


print("\n========== CRUZAMENTO TEMPORADA N E N+1 ==========")

resultado = carga.merge(
    lesoes_jogador,
    left_on=["player_id", "temporada_seguinte"],
    right_on=["player_id", "temporada_inicio"],
    how="left"
)

resultado["quantidade_lesoes"] = resultado[
    "quantidade_lesoes"
].fillna(0)

resultado["dias_ausencia"] = resultado[
    "dias_ausencia"
].fillna(0)

resultado["quantidade_lesoes"] = resultado[
    "quantidade_lesoes"
].astype(int)

resultado["dias_ausencia"] = resultado[
    "dias_ausencia"
].astype(float)

resultado = resultado.rename(columns={
    "season_name": "temporada_carga",
    "temporada_seguinte": "temporada_lesoes"
})

resultado = resultado[[
    "player_id",
    "temporada_carga",
    "temporada_lesoes",
    "partidas_disputadas",
    "quantidade_lesoes",
    "dias_ausencia"
]]

print("Combinações analisadas:", len(resultado))
print(
    "Combinações sem lesões na temporada seguinte:",
    (resultado["quantidade_lesoes"] == 0).sum()
)
print(
    "Combinações com pelo menos uma lesão:",
    (resultado["quantidade_lesoes"] > 0).sum()
)


print("\n========== CORRELACOES GERAIS ==========")

indicadores = [
    "quantidade_lesoes",
    "dias_ausencia"
]

for indicador in indicadores:
    pearson = resultado["partidas_disputadas"].corr(
        resultado[indicador], method="pearson"
    )

    spearman = resultado["partidas_disputadas"].corr(
        resultado[indicador], method="spearman"
    )

    print(f"\nPartidas na temporada N x {indicador} na temporada N+1")
    print("Pearson:", round(pearson, 4))
    print("Spearman:", round(spearman, 4))


print("\n========== RESULTADOS POR TEMPORADA ==========")

for temporada in temporadas_exposicao:
    grupo = resultado[
        resultado["temporada_carga"] == temporada
    ]

    if len(grupo) == 0:
        continue

    print(f"\nTemporada de carga: {temporada}")
    print("Jogadores:", len(grupo))
    print(
        "Média de partidas:",
        round(grupo["partidas_disputadas"].mean(), 2)
    )
    print(
        "Média de lesões na temporada seguinte:",
        round(grupo["quantidade_lesoes"].mean(), 2)
    )
    print(
        "Média de dias de ausência na temporada seguinte:",
        round(grupo["dias_ausencia"].mean(), 2)
    )

    for indicador in indicadores:
        pearson = grupo["partidas_disputadas"].corr(
            grupo[indicador], method="pearson"
        )

        spearman = grupo["partidas_disputadas"].corr(
            grupo[indicador], method="spearman"
        )

        print(
            f"Partidas x {indicador}: "
            f"Pearson {pearson:.4f} | Spearman {spearman:.4f}"
        )


print("\n========== RESULTADOS POR FAIXA DE PARTIDAS ==========")

resultado["faixa_partidas"] = pd.qcut(
    resultado["partidas_disputadas"],
    q=4,
    duplicates="drop"
)

faixas = resultado.groupby(
    "faixa_partidas",
    observed=False
).agg(
    jogadores=("player_id", "count"),
    media_partidas=("partidas_disputadas", "mean"),
    media_lesoes=("quantidade_lesoes", "mean"),
    media_dias_ausencia=("dias_ausencia", "mean")
).round(2)

print(faixas.to_string())


print("\n========== SALVAMENTO ==========")

arquivo_saida.parent.mkdir(parents=True, exist_ok=True)
resultado.to_csv(arquivo_saida, index=False, encoding="utf-8-sig")

print("Arquivo gerado:", arquivo_saida)
print("Análise concluída.")
