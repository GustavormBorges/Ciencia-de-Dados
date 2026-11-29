import csv
from pathlib import Path
from collections import defaultdict, Counter

base = Path(__file__).resolve().parents[2]

arquivo = base / "data" / "interim" / "lesoes_distribuidas.csv"

temporadas = [
    "15/16", "16/17", "17/18", "18/19", "19/20",
    "20/21", "21/22", "22/23", "23/24", "24/25"
]

with open(arquivo, "r", encoding="utf-8-sig") as f:
    dados = list(csv.DictReader(f))

dados = [
    linha for linha in dados
    if linha["liga_identificada"] in ["Premier League", "Ligue 1"]
    and linha["season_name"] in temporadas
]

por_liga = defaultdict(lambda: {
    "lesoes": set(),
    "dias": 0
})

por_temporada = defaultdict(lambda: {
    "lesoes": set(),
    "dias": 0
})

por_clube = defaultdict(lambda: {
    "lesoes": set(),
    "dias": 0
})

por_motivo = defaultdict(lambda: {
    "lesoes": set(),
    "dias": 0
})

for linha in dados:
    liga = linha["liga_identificada"]
    temporada = linha["season_name"]
    clube = linha["clube_identificado"]
    motivo = linha["injury_reason"]
    identificador = linha["id_lesao"]
    dias = int(float(linha["days_missed_clube"]))

    por_liga[liga]["lesoes"].add(identificador)
    por_liga[liga]["dias"] += dias

    por_temporada[(liga, temporada)]["lesoes"].add(identificador)
    por_temporada[(liga, temporada)]["dias"] += dias

    por_clube[(liga, temporada, clube)]["lesoes"].add(identificador)
    por_clube[(liga, temporada, clube)]["dias"] += dias

    por_motivo[motivo]["lesoes"].add(identificador)
    por_motivo[motivo]["dias"] += dias

print("\n========== RESULTADO GERAL ==========")
print("Periodos distribuidos:", len(dados))
print("Lesoes distintas:", len(set(linha["id_lesao"] for linha in dados)))
print("Dias de ausencia:", sum(
    int(float(linha["days_missed_clube"]))
    for linha in dados
))

print("\n========== RESULTADO POR LIGA ==========")

for liga, valores in sorted(por_liga.items()):
    quantidade = len(valores["lesoes"])
    dias = valores["dias"]

    print("\nLiga:", liga)
    print("Lesoes:", quantidade)
    print("Dias de ausencia:", dias)

    if quantidade > 0:
        print("Media de dias por lesao:", round(dias / quantidade, 2))

print("\n========== RESULTADO POR TEMPORADA ==========")

for (liga, temporada), valores in sorted(por_temporada.items()):
    quantidade = len(valores["lesoes"])

    print(
        liga,
        "|", temporada,
        "| Lesoes:", quantidade,
        "| Dias:", valores["dias"],
        "| Media:", round(valores["dias"] / quantidade, 2)
    )

print("\n========== 20 CLUBES COM MAIS LESOES ==========")

for (liga, temporada, clube), valores in sorted(
    por_clube.items(),
    key=lambda item: len(item[1]["lesoes"]),
    reverse=True
)[:20]:
    print(
        clube,
        "|", liga,
        "|", temporada,
        "| Lesoes:", len(valores["lesoes"]),
        "| Dias:", valores["dias"]
    )

print("\n========== 20 CLUBES COM MAIS DIAS DE AUSENCIA ==========")

for (liga, temporada, clube), valores in sorted(
    por_clube.items(),
    key=lambda item: item[1]["dias"],
    reverse=True
)[:20]:
    print(
        clube,
        "|", liga,
        "|", temporada,
        "| Dias:", valores["dias"],
        "| Lesoes:", len(valores["lesoes"])
    )

print("\n========== 20 MOTIVOS MAIS FREQUENTES ==========")

for motivo, valores in sorted(
    por_motivo.items(),
    key=lambda item: len(item[1]["lesoes"]),
    reverse=True
)[:20]:
    print(
        motivo,
        "| Lesoes:", len(valores["lesoes"]),
        "| Dias:", valores["dias"]
    )

print("\n========== 20 MOTIVOS COM MAIS DIAS DE AUSENCIA ==========")

for motivo, valores in sorted(
    por_motivo.items(),
    key=lambda item: item[1]["dias"],
    reverse=True
)[:20]:
    print(
        motivo,
        "| Dias:", valores["dias"],
        "| Lesoes:", len(valores["lesoes"])
    )

print("\nAnalise concluida!")
