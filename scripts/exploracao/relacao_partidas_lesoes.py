
import pandas as pd
from pathlib import Path

base = Path(__file__).resolve().parents[2]

arquivo_lesoes = base / "data" / "interim" / "lesoes_distribuidas.csv"
arquivo_partidas = base / "data" / "processed" / "base_integrada_completa.csv"

lesoes = pd.read_csv(arquivo_lesoes, encoding="utf-8-sig")
partidas = pd.read_csv(arquivo_partidas, encoding="utf-8-sig")

mapa_clubes = {
    "Ligue 1": {
        "AC Ajaccio": "Ajaccio",
        "AJ Auxerre": "Auxerre",
        "AS Monaco": "Monaco",
        "AS Nancy-Lorraine": "Nancy",
        "AS Saint-Étienne": "St Etienne",
        "Amiens SC": "Amiens",
        "Angers SCO": "Angers",
        "Clermont Foot 63": "Clermont",
        "Dijon FCO": "Dijon",
        "EA Guingamp": "Guingamp",
        "ESTAC Troyes": "Troyes",
        "FC Girondins Bordeaux": "Bordeaux",
        "FC Lorient": "Lorient",
        "FC Metz": "Metz",
        "FC Nantes": "Nantes",
        "FC Toulouse": "Toulouse",
        "GFC Ajaccio": "Ajaccio GFCO",
        "LOSC Lille": "Lille",
        "Le Havre AC": "Le Havre",
        "Montpellier HSC": "Montpellier",
        "Nîmes Olympique": "Nimes",
        "OGC Nice": "Nice",
        "Olympique Lyon": "Lyon",
        "Olympique Marseille": "Marseille",
        "Paris Saint-Germain": "Paris SG",
        "RC Lens": "Lens",
        "RC Strasbourg Alsace": "Strasbourg",
        "SC Bastia": "Bastia",
        "SM Caen": "Caen",
        "Stade Brestois 29": "Brest",
        "Stade Reims": "Reims",
        "Stade Rennais FC": "Rennes"
    },
    "Premier League": {
        "AFC Bournemouth": "Bournemouth",
        "Arsenal FC": "Arsenal",
        "Aston Villa": "Aston Villa",
        "Brentford FC": "Brentford",
        "Brighton & Hove Albion": "Brighton",
        "Burnley FC": "Burnley",
        "Cardiff City": "Cardiff",
        "Chelsea FC": "Chelsea",
        "Crystal Palace": "Crystal Palace",
        "Everton FC": "Everton",
        "Fulham FC": "Fulham",
        "Huddersfield Town": "Huddersfield",
        "Hull City": "Hull",
        "Ipswich Town": "Ipswich",
        "Leeds United": "Leeds",
        "Leicester City": "Leicester",
        "Liverpool FC": "Liverpool",
        "Luton Town": "Luton",
        "Manchester City": "Man City",
        "Manchester United": "Man United",
        "Middlesbrough FC": "Middlesbrough",
        "Newcastle United": "Newcastle",
        "Norwich City": "Norwich",
        "Nottingham Forest": "Nott'm Forest",
        "Sheffield United": "Sheffield United",
        "Southampton FC": "Southampton",
        "Stoke City": "Stoke",
        "Sunderland AFC": "Sunderland",
        "Swansea City": "Swansea",
        "Tottenham Hotspur": "Tottenham",
        "Watford FC": "Watford",
        "West Bromwich Albion": "West Brom",
        "West Ham United": "West Ham",
        "Wolverhampton Wanderers": "Wolves"
    }
}

lesoes = lesoes[
    lesoes["liga_identificada"].isin(["Premier League", "Ligue 1"])
].copy()

lesoes["clube_partidas"] = lesoes.apply(
    lambda linha: mapa_clubes.get(
        linha["liga_identificada"], {}
    ).get(linha["clube_identificado"]),
    axis=1
)

sem_mapeamento = lesoes[
    lesoes["clube_partidas"].isna()
][
    ["liga_identificada", "clube_identificado"]
].drop_duplicates()

if len(sem_mapeamento) > 0:
    print("\n========== CLUBES SEM MAPEAMENTO ==========")
    print(sem_mapeamento.to_string(index=False))
    raise ValueError("Existem clubes sem mapeamento.")

partidas = partidas.rename(
    columns={
        "liga": "liga_identificada",
        "clube": "clube_partidas"
    }
)

partidas["season_name"] = (
    partidas["temporada"].astype(str).str[2:4]
    + "/"
    + partidas["temporada"].astype(str).str[-2:]
)

lesoes["days_missed_clube"] = pd.to_numeric(
    lesoes["days_missed_clube"],
    errors="coerce"
).fillna(0)

lesoes["id_lesao"] = lesoes["id_lesao"].astype(str)

partidas["season_name"] = partidas["season_name"].astype(str)
lesoes["season_name"] = lesoes["season_name"].astype(str)

lesoes_por_id_clube_temporada = (
    lesoes.groupby(
        [
            "liga_identificada",
            "season_name",
            "clube_partidas",
            "id_lesao"
        ]
    )
    .agg(
        dias_ausencia_lesao=("days_missed_clube", "sum")
    )
    .reset_index()
)

resumo_lesoes = (
    lesoes_por_id_clube_temporada.groupby(
        [
            "liga_identificada",
            "season_name",
            "clube_partidas"
        ]
    )
    .agg(
        lesoes_identificadas=("id_lesao", "nunique"),
        dias_ausencia_calculados=("dias_ausencia_lesao", "sum"),
        duracao_media_lesao=("dias_ausencia_lesao", "mean"),
        lesoes_acima_7_dias=(
            "dias_ausencia_lesao",
            lambda valores: (valores > 7).sum()
        ),
        lesoes_acima_30_dias=(
            "dias_ausencia_lesao",
            lambda valores: (valores > 30).sum()
        ),
        lesoes_acima_90_dias=(
            "dias_ausencia_lesao",
            lambda valores: (valores > 90).sum()
        )
    )
    .reset_index()
)

base_final = partidas.merge(
    resumo_lesoes,
    on=[
        "liga_identificada",
        "season_name",
        "clube_partidas"
    ],
    how="left",
    indicator=True
)

correspondencias = (base_final["_merge"] == "both").sum()
sem_lesoes = (base_final["_merge"] == "left_only").sum()

base_final = base_final.drop(columns=["_merge"])

colunas_numericas = [
    "lesoes_identificadas",
    "dias_ausencia_calculados",
    "duracao_media_lesao",
    "lesoes_acima_7_dias",
    "lesoes_acima_30_dias",
    "lesoes_acima_90_dias"
]

base_final[colunas_numericas] = (
    base_final[colunas_numericas].fillna(0)
)

base_final["total_partidas"] = pd.to_numeric(
    base_final["total_partidas"],
    errors="coerce"
).fillna(0)

base_final["lesoes_por_100_partidas"] = 0.0
base_final["dias_por_100_partidas"] = 0.0
base_final["percentual_acima_30_dias"] = 0.0
base_final["percentual_acima_90_dias"] = 0.0

mascara_partidas = base_final["total_partidas"] > 0
mascara_lesoes = base_final["lesoes_identificadas"] > 0

base_final.loc[mascara_partidas, "lesoes_por_100_partidas"] = (
    base_final.loc[mascara_partidas, "lesoes_identificadas"]
    / base_final.loc[mascara_partidas, "total_partidas"]
    * 100
)

base_final.loc[mascara_partidas, "dias_por_100_partidas"] = (
    base_final.loc[mascara_partidas, "dias_ausencia_calculados"]
    / base_final.loc[mascara_partidas, "total_partidas"]
    * 100
)

base_final.loc[mascara_lesoes, "percentual_acima_30_dias"] = (
    base_final.loc[mascara_lesoes, "lesoes_acima_30_dias"]
    / base_final.loc[mascara_lesoes, "lesoes_identificadas"]
    * 100
)

base_final.loc[mascara_lesoes, "percentual_acima_90_dias"] = (
    base_final.loc[mascara_lesoes, "lesoes_acima_90_dias"]
    / base_final.loc[mascara_lesoes, "lesoes_identificadas"]
    * 100
)

print("\n========== VALIDAÇÃO DA INTEGRAÇÃO ==========")
print("Combinações na base de partidas:", len(partidas))
print("Combinações com correspondência:", correspondencias)
print("Combinações sem lesões correspondentes:", sem_lesoes)

print("\n========== CONFERÊNCIA DOS DIAS ==========")
print(
    "Dias na base de lesões:",
    int(lesoes["days_missed_clube"].sum())
)
print(
    "Dias após integração:",
    int(base_final["dias_ausencia_calculados"].sum())
)

def calcular_correlacao(dados, coluna, nome):
    dados_validos = dados[
        ["total_partidas", coluna]
    ].dropna()

    if (
        len(dados_validos) < 3
        or dados_validos["total_partidas"].nunique() < 2
        or dados_validos[coluna].nunique() < 2
    ):
        print(nome + ": dados insuficientes")
        return

    pearson = dados_validos["total_partidas"].corr(
        dados_validos[coluna],
        method="pearson"
    )

    spearman = dados_validos["total_partidas"].corr(
        dados_validos[coluna],
        method="spearman"
    )

    print(
        nome
        + " | Pearson: "
        + str(round(pearson, 4))
        + " | Spearman: "
        + str(round(spearman, 4))
    )

colunas_analise = [
    ("quantidade_lesoes", "Quantidade de lesões da base integrada"),
    ("dias_ausencia_calculados", "Dias de ausência"),
    ("duracao_media_lesao", "Duração média atribuída por lesão"),
    ("lesoes_acima_7_dias", "Períodos acima de 7 dias"),
    ("lesoes_acima_30_dias", "Períodos acima de 30 dias"),
    ("lesoes_acima_90_dias", "Períodos acima de 90 dias"),
    ("lesoes_por_100_partidas", "Períodos por 100 partidas"),
    ("dias_por_100_partidas", "Dias de ausência por 100 partidas"),
    ("percentual_acima_30_dias", "Percentual acima de 30 dias"),
    ("percentual_acima_90_dias", "Percentual acima de 90 dias")
]

print("\n========== CORRELAÇÃO GERAL ==========")

for coluna, nome in colunas_analise:
    if coluna in base_final.columns:
        calcular_correlacao(base_final, coluna, nome)

print("\n========== CORRELAÇÃO POR LIGA ==========")

for liga in sorted(base_final["liga_identificada"].dropna().unique()):
    dados_liga = base_final[
        base_final["liga_identificada"] == liga
    ]

    print("\n", liga)

    for coluna, nome in colunas_analise:
        if coluna in dados_liga.columns:
            calcular_correlacao(dados_liga, coluna, nome)

print("\n========== CORRELAÇÃO POR LIGA E TEMPORADA ==========")

resultados = []

for (liga, temporada), grupo in base_final.groupby(
    ["liga_identificada", "season_name"]
):
    for coluna, nome in colunas_analise:
        if coluna not in grupo.columns:
            continue

        dados_validos = grupo[
            ["total_partidas", coluna]
        ].dropna()

        if (
            len(dados_validos) >= 3
            and dados_validos["total_partidas"].nunique() >= 2
            and dados_validos[coluna].nunique() >= 2
        ):
            resultados.append({
                "liga": liga,
                "temporada": temporada,
                "indicador": nome,
                "pearson": dados_validos["total_partidas"].corr(
                    dados_validos[coluna],
                    method="pearson"
                ),
                "spearman": dados_validos["total_partidas"].corr(
                    dados_validos[coluna],
                    method="spearman"
                )
            })

if resultados:
    tabela_correlacoes = pd.DataFrame(resultados)

    print(
        tabela_correlacoes.round(4).to_string(index=False)
    )

    print("\n========== MÉDIA DAS CORRELAÇÕES POR LIGA ==========")

    medias = (
        tabela_correlacoes.groupby(
            ["liga", "indicador"]
        )[["pearson", "spearman"]]
        .mean()
        .reset_index()
    )

    print(medias.round(4).to_string(index=False))

def calcular_indicadores_consolidados(dados, agrupamento):
    resumo = (
        dados.groupby(agrupamento)
        .agg(
            partidas=("total_partidas", "sum"),
            lesoes=("lesoes_identificadas", "sum"),
            dias_ausencia=("dias_ausencia_calculados", "sum"),
            periodos_acima_30=("lesoes_acima_30_dias", "sum"),
            periodos_acima_90=("lesoes_acima_90_dias", "sum")
        )
        .reset_index()
    )

    resumo["lesoes_por_100_partidas"] = (
        resumo["lesoes"] / resumo["partidas"] * 100
    )

    resumo["dias_por_100_partidas"] = (
        resumo["dias_ausencia"] / resumo["partidas"] * 100
    )

    resumo["percentual_acima_30_dias"] = (
        resumo["periodos_acima_30"] / resumo["lesoes"] * 100
    )

    resumo["percentual_acima_90_dias"] = (
        resumo["periodos_acima_90"] / resumo["lesoes"] * 100
    )

    return resumo

print("\n========== INDICADORES CONSOLIDADOS POR LIGA ==========")

consolidado_liga = calcular_indicadores_consolidados(
    base_final,
    ["liga_identificada"]
)

print(
    consolidado_liga.round(2).to_string(index=False)
)

print("\n========== INDICADORES POR LIGA E TEMPORADA ==========")

consolidado_temporada = calcular_indicadores_consolidados(
    base_final,
    ["liga_identificada", "season_name"]
)

print(
    consolidado_temporada.round(2).to_string(index=False)
)

print("\n========== MAIORES MÉDIAS DE DURAÇÃO ==========")

print(
    base_final.sort_values(
        "duracao_media_lesao",
        ascending=False
    )[
        [
            "liga_identificada",
            "season_name",
            "clube_partidas",
            "duracao_media_lesao",
            "lesoes_acima_30_dias",
            "lesoes_acima_90_dias"
        ]
    ].head(20).round(2).to_string(index=False)
)

print("\n========== MAIORES TAXAS DE LESÕES POR 100 PARTIDAS ==========")

print(
    base_final.sort_values(
        "lesoes_por_100_partidas",
        ascending=False
    )[
        [
            "liga_identificada",
            "season_name",
            "clube_partidas",
            "total_partidas",
            "lesoes_identificadas",
            "lesoes_por_100_partidas"
        ]
    ].head(20).round(2).to_string(index=False)
)

print("\n========== MAIORES TAXAS DE AUSÊNCIA POR 100 PARTIDAS ==========")

print(
    base_final.sort_values(
        "dias_por_100_partidas",
        ascending=False
    )[
        [
            "liga_identificada",
            "season_name",
            "clube_partidas",
            "total_partidas",
            "dias_ausencia_calculados",
            "dias_por_100_partidas"
        ]
    ].head(20).round(2).to_string(index=False)
)

print("\nAnálise concluída!")



