import csv
import shutil
from pathlib import Path
from datetime import datetime, date, timedelta

base = Path(__file__).resolve().parents[2]

pasta_raw = base / "data" / "raw" / "transfermarkt"

arquivo_lesoes = pasta_raw / "player_injuries_updated_20260929.csv"
arquivo_desempenho = pasta_raw / "player_performances.txt"
arquivo_transferencias = pasta_raw / "transfer_history.txt"

pasta_interim = base / "data" / "interim"

temporadas = {
    "15/16", "16/17", "17/18", "18/19", "19/20",
    "20/21", "21/22", "22/23", "23/24", "24/25"
}

ligas = {
    "GB1": "Premier League",
    "FR1": "Ligue 1"
}


def ler(caminho):
    with open(caminho, "r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def converter_data(valor):
    return datetime.strptime(valor[:10], "%Y-%m-%d").date()


def temporada_por_data(data):
    if date(2019, 7, 1) <= data <= date(2020, 8, 31):
        return "19/20"

    if date(2020, 9, 1) <= data <= date(2021, 6, 30):
        return "20/21"

    if data.month >= 7:
        ano_inicio = data.year
    else:
        ano_inicio = data.year - 1

    ano_fim = ano_inicio + 1

    return (
        f"{ano_inicio % 100:02d}/"
        f"{ano_fim % 100:02d}"
    )


def dividir_por_temporada(periodo):
    inicio = periodo["inicio"]
    fim = periodo["fim"]

    limites = []

    for ano in range(2015, 2027):
        if ano == 2020:
            limite = date(2020, 9, 1)
        else:
            limite = date(ano, 7, 1)

        if inicio < limite <= fim:
            limites.append(limite)

    limites.sort()

    periodos = []
    inicio_atual = inicio

    for limite in limites:
        periodos.append({
            "inicio": inicio_atual,
            "fim": limite - timedelta(days=1),
            "clube_id": periodo["clube_id"],
            "clube_nome": periodo["clube_nome"]
        })

        inicio_atual = limite

    periodos.append({
        "inicio": inicio_atual,
        "fim": fim,
        "clube_id": periodo["clube_id"],
        "clube_nome": periodo["clube_nome"]
    })

    return periodos


lesoes = ler(arquivo_lesoes)
desempenho = ler(arquivo_desempenho)
transferencias = ler(arquivo_transferencias)


jogadores_temporada = set()
clubes_temporada = {}

for linha in desempenho:
    temporada = linha["season_name"].strip()
    codigo_liga = linha["competition_id"].strip()

    if temporada in temporadas and codigo_liga in ligas:
        jogador = linha["player_id"].strip()
        id_clube = linha["team_id"].strip()

        jogadores_temporada.add((jogador, temporada))

        chave_clube = (temporada, id_clube)

        clubes_temporada[chave_clube] = {
            "nome": linha["team_name"].strip(),
            "liga": ligas[codigo_liga]
        }


historico = {}

for linha in transferencias:
    try:
        data = converter_data(linha["transfer_date"])
    except (ValueError, TypeError):
        continue

    jogador = linha["player_id"].strip()

    historico.setdefault(jogador, []).append({
        "data": data,
        "origem_id": linha["from_team_id"].strip(),
        "origem_nome": linha["from_team_name"].strip(),
        "destino_id": linha["to_team_id"].strip(),
        "destino_nome": linha["to_team_name"].strip()
    })


for jogador in historico:
    historico[jogador].sort(key=lambda x: x["data"])


def separar_periodos(jogador, inicio, fim):
    movimentos = historico.get(jogador, [])

    anteriores = [
        movimento for movimento in movimentos
        if movimento["data"] <= inicio
    ]

    if anteriores:
        ultimo = anteriores[-1]
        clube_id = ultimo["destino_id"]
        clube_nome = ultimo["destino_nome"]

    elif movimentos:
        primeiro = movimentos[0]
        clube_id = primeiro["origem_id"]
        clube_nome = primeiro["origem_nome"]

    else:
        return [{
            "inicio": inicio,
            "fim": fim,
            "clube_id": "",
            "clube_nome": ""
        }]

    mudancas = {}

    for movimento in movimentos:
        data = movimento["data"]

        if inicio < data <= fim:
            mudancas[data] = {
                "id": movimento["destino_id"],
                "nome": movimento["destino_nome"]
            }

    periodos = []
    inicio_periodo = inicio

    for data in sorted(mudancas):
        fim_periodo = data - timedelta(days=1)

        periodos.append({
            "inicio": inicio_periodo,
            "fim": fim_periodo,
            "clube_id": clube_id,
            "clube_nome": clube_nome
        })

        clube_id = mudancas[data]["id"]
        clube_nome = mudancas[data]["nome"]
        inicio_periodo = data

    periodos.append({
        "inicio": inicio_periodo,
        "fim": fim,
        "clube_id": clube_id,
        "clube_nome": clube_nome
    })

    return periodos


resultado_ligas = []
resultado_fora = []
resultado_invalidas = []

lesoes_processadas = 0
lesoes_divididas = 0
lesoes_sem_data = 0
periodos_divididos_temporada = 0

for numero, lesao in enumerate(lesoes, start=1):
    temporada_original = lesao["season_name"].strip()
    jogador = lesao["player_id"].strip()

    chave_original = (jogador, temporada_original)

    if (
        temporada_original not in temporadas
        or chave_original not in jogadores_temporada
    ):
        continue

    try:
        inicio = converter_data(lesao["from_date"])
        fim = converter_data(lesao["end_date"])

        if fim < inicio:
            raise ValueError

    except (ValueError, TypeError):
        lesoes_sem_data += 1

        novo = lesao.copy()

        if not lesao["from_date"].strip():
            novo["motivo"] = "Data de inicio ausente"

        elif not lesao["end_date"].strip():
            novo["motivo"] = "Data final ausente"

        else:
            novo["motivo"] = "Datas invalidas"

        resultado_invalidas.append(novo)
        continue

    lesoes_processadas += 1

    periodos_transferencia = separar_periodos(
        jogador,
        inicio,
        fim
    )

    if len(periodos_transferencia) > 1:
        lesoes_divididas += 1

    periodos = []

    for periodo in periodos_transferencia:
        partes = dividir_por_temporada(periodo)

        if len(partes) > 1:
            periodos_divididos_temporada += 1

        periodos.extend(partes)

    for periodo in periodos:
        clube_id = periodo["clube_id"]
        clube_nome = periodo["clube_nome"]

        temporada_periodo = temporada_por_data(
            periodo["inicio"]
        )

        dias = (
            periodo["fim"] - periodo["inicio"]
        ).days + 1

        chave_clube = (temporada_periodo, clube_id)

        if (
            temporada_periodo in temporadas
            and chave_clube in clubes_temporada
        ):
            informacoes = clubes_temporada[chave_clube]

            status = "Identificado"
            nome_final = informacoes["nome"]
            liga_final = informacoes["liga"]

            destino = resultado_ligas

        else:
            status = "Fora das ligas analisadas"
            nome_final = clube_nome
            liga_final = ""

            destino = resultado_fora

        novo = lesao.copy()

        novo.pop("days_missed", None)
        novo.pop("games_missed", None)

        novo["season_name_original"] = temporada_original
        novo["season_name"] = temporada_periodo

        novo["id_lesao"] = numero
        novo["from_date_clube"] = periodo["inicio"].isoformat()
        novo["end_date_clube"] = periodo["fim"].isoformat()

        novo["days_missed_original"] = lesao["days_missed"]
        novo["days_missed_clube"] = dias
        novo["games_missed_total_lesao"] = lesao["games_missed"]

        novo["clube_id"] = clube_id
        novo["clube_identificado"] = nome_final
        novo["liga_identificada"] = liga_final
        novo["status_clube"] = status

        destino.append(novo)


arquivos_backup = [
    pasta_interim / "lesoes_distribuidas.csv",
    pasta_interim / "lesoes_fora_das_ligas.csv",
    pasta_interim / "lesoes_datas_invalidas.csv"
]

arquivos_existentes = [
    arquivo for arquivo in arquivos_backup
    if arquivo.exists()
]

if arquivos_existentes:
    nome_backup = (
        "backup_antes_correcao_temporadas_"
        + datetime.now().strftime("%Y%m%d_%H%M%S")
    )

    pasta_backup = pasta_interim / nome_backup
    pasta_backup.mkdir(parents=True, exist_ok=True)

    for arquivo in arquivos_existentes:
        shutil.copy2(
            arquivo,
            pasta_backup / arquivo.name
        )

    print("Backup criado em:", pasta_backup)


campos = [
    "from_date",
    "end_date",
    "id_lesao",
    "player_id",
    "season_name",
    "season_name_original",
    "injury_reason",
    "from_date_clube",
    "end_date_clube",
    "days_missed_original",
    "days_missed_clube",
    "games_missed_total_lesao",
    "clube_id",
    "clube_identificado",
    "liga_identificada",
    "status_clube"
]


with open(
    pasta_interim / "lesoes_distribuidas.csv",
    "w",
    newline="",
    encoding="utf-8-sig"
) as f:
    escritor = csv.DictWriter(f, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(resultado_ligas)


with open(
    pasta_interim / "lesoes_fora_das_ligas.csv",
    "w",
    newline="",
    encoding="utf-8-sig"
) as f:
    escritor = csv.DictWriter(f, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(resultado_fora)


if resultado_invalidas:
    campos_invalidos = list(resultado_invalidas[0].keys())
else:
    campos_invalidos = list(lesoes[0].keys()) + ["motivo"]

with open(
    pasta_interim / "lesoes_datas_invalidas.csv",
    "w",
    newline="",
    encoding="utf-8-sig"
) as f:
    escritor = csv.DictWriter(
        f,
        fieldnames=campos_invalidos,
        extrasaction="ignore"
    )
    escritor.writeheader()
    escritor.writerows(resultado_invalidas)


print("\n========== RESULTADO DO PROCESSAMENTO ==========")
print("Lesões processadas:", lesoes_processadas)
print("Lesões divididas por transferências:", lesoes_divididas)
print("Períodos divididos por mudança de temporada:", periodos_divididos_temporada)
print("Períodos nas ligas do projeto:", len(resultado_ligas))
print("Períodos fora das ligas:", len(resultado_fora))
print("Lesões com datas inválidas:", lesoes_sem_data)

print(
    "Dias de ausência nas ligas:",
    sum(int(linha["days_missed_clube"]) for linha in resultado_ligas)
)

print(
    "Dias de ausência fora das ligas:",
    sum(int(linha["days_missed_clube"]) for linha in resultado_fora)
)

print("\nArquivos gerados:")
print("data/interim/lesoes_distribuidas.csv")
print("data/interim/lesoes_fora_das_ligas.csv")
print("data/interim/lesoes_datas_invalidas.csv")
