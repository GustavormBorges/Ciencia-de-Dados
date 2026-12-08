# Tratamento e integração dos dados de lesões

## Tratamento dos dados

O tratamento dos dados de lesões foi realizado utilizando o arquivo `player_injuries_updated_20260929.csv`, com o auxílio dos arquivos `player_performances.txt` e `transfer_history.txt`.

O processamento foi realizado pelo script `gerar_base_lesoes.py`, seguindo as etapas:

1. Identificação dos jogadores com registros de desempenho nas competições estudadas.
2. Filtragem das competições pelos códigos `GB1` (Premier League da Inglaterra) e `FR1` (Ligue 1 da França).
3. Associação dos jogadores aos clubes de acordo com os registros de desempenho e histórico de transferências.
4. Divisão dos períodos de lesão quando havia transferência de clube durante o afastamento.
5. Divisão dos períodos que atravessam a virada de temporada (1º de julho; a 2019/20 vai até 31/08/2020 e a 2020/21 começa em 01/09/2020). A temporada original da fonte fica na coluna `season_name_original`.
6. Separação dos períodos associados a clubes das ligas estudadas daqueles relacionados a clubes de outras competições.
7. Identificação e separação dos registros com datas incompletas.

Partindo de 10.212 lesões com período válido, o script gera 11.080 períodos: 9.846 em clubes das ligas (9.359 lesões distintas) e 1.234 em clubes de fora delas. Os arquivos de origem ficam em `data/raw/transfermarkt/`.

## Tratamento das transferências

Quando um jogador mudou de clube durante um período de lesão, o período foi dividido de acordo com a data da transferência. Dessa forma, os dias de ausência puderam ser associados ao clube correspondente em cada intervalo.

Os períodos relacionados a clubes fora da Premier League e da Ligue 1 foram mantidos separadamente e não foram utilizados na base integrada.

## Tratamento das datas inválidas

Foram identificados três registros com datas incompletas:

- Um registro sem data de início.
- Dois registros sem data final.

Esses registros foram separados no arquivo `data/interim/lesoes_datas_invalidas.csv` e não foram utilizados no cálculo dos dias de ausência, pois não havia informações suficientes para determinar seus períodos corretamente.

## Padronização dos clubes e temporadas

Os nomes dos clubes apresentavam diferenças entre as fontes de lesões e partidas. Para permitir a integração, foram criadas correspondências entre os nomes utilizados nas duas bases.

Também foi necessário padronizar as temporadas. Por exemplo, o formato `15/16`, utilizado nos registros de lesões, foi convertido para `2015/2016`, utilizado na base de partidas.

Após a padronização, as 396 combinações de liga, temporada e clube apresentaram correspondência entre as duas bases.

## Integração das bases

A integração foi realizada pelo script `integrar_bases.py`, utilizando os arquivos `data/interim/lesoes_distribuidas.csv` e `data/processed/partidas_por_clube.csv`.

Os registros de lesões foram agrupados por liga, temporada e clube. Para cada combinação, foram calculados:

- **Quantidade de lesões:** número de lesões distintas (`id_lesao`) associadas ao clube em cada temporada. Uma lesão dividida entre duas temporadas conta uma vez em cada uma.
- **Dias de ausência:** soma dos dias de ausência dos jogadores associados ao clube.

Essas informações foram combinadas com a quantidade de partidas disputadas por cada clube na respectiva temporada.

O resultado foi salvo em `data/processed/base_integrada.csv`, contendo 396 linhas e as seguintes colunas:

| Coluna | Descrição |
|---|---|
| `liga` | Campeonato disputado |
| `temporada` | Temporada no formato ano inicial/ano final |
| `clube` | Nome padronizado do clube |
| `partidas` | Quantidade de partidas disputadas na temporada |
| `quantidade_lesoes` | Quantidade de registros distintos de lesões |
| `dias_ausencia` | Soma dos dias de ausência dos jogadores |

## Validação da integração

Após a integração, foi executado o script `validar_integracao.py` para verificar a consistência dos dados.

Os resultados obtidos foram:

| Verificação | Resultado |
|---|---:|
| Combinações de partidas | 396 |
| Combinações de lesões | 396 |
| Linhas na base integrada | 396 |
| Combinações sem correspondência | 0 |
| Combinações duplicadas | 0 |
| Dias na base de lesões utilizada na integração | 355.761 |
| Dias na base integrada | 355.761 |
| Diferença entre os totais | 0 |
| Linhas sem partidas válidas | 0 |
| Valores negativos | 0 |

A validação demonstrou que os dias de ausência foram preservados durante a integração e que não foram encontradas combinações duplicadas ou sem correspondência.

## Limitações do tratamento

- **Temporadas:** períodos que atravessam a virada de temporada são divididos entre as duas (485 períodos têm temporada diferente da original). `games_missed_total_lesao` continua sendo o valor da lesão inteira e não é dividido.
- **Dias simultâneos:** os dias de ausência são somados individualmente por jogador. Portanto, quando dois jogadores ficam afastados simultaneamente por dez dias, são contabilizados vinte dias de ausência.
- **Datas incompletas:** os três registros com datas inválidas foram separados e não participaram do cálculo dos dias de ausência.
- **Partidas perdidas:** a quantidade de partidas perdidas informada na base original não foi distribuída entre clubes quando uma lesão atravessava uma transferência, pois não havia informação suficiente para atribuir essas partidas com precisão.

## Arquivos principais do tratamento

| Arquivo | Finalidade |
|---|---|
| `scripts/04_lesoes/gerar_base_lesoes.py` | Processamento e distribuição dos períodos de lesão |
| `data/interim/lesoes_distribuidas.csv` | Períodos associados a clubes das ligas estudadas |
| `data/interim/lesoes_fora_das_ligas.csv` | Períodos associados a clubes fora das ligas estudadas |
| `data/interim/lesoes_datas_invalidas.csv` | Registros com datas incompletas |
| `scripts/05_integracao/comparar_clubes.py` | Comparação das combinações entre as bases |
| `scripts/05_integracao/integrar_bases.py` | Integração dos dados de partidas e lesões |
| `scripts/05_integracao/validar_integracao.py` | Verificação da consistência da base integrada |
| `data/processed/base_integrada.csv` | Base final integrada |
## Como reproduzir o tratamento e a integração

## Requisitos

É necessário ter o Python instalado e utilizar o terminal na pasta principal do repositório.

Instale as dependências com:

```bash
pip install -r requirements.txt
```

## Arquivos de origem

Antes de executar os scripts, baixe os seguintes arquivos na pasta do Google Drive do projeto:

- `player_injuries_updated_20260929.csv`
- `player_performances.txt`
- `transfer_history.txt`

Coloque os três arquivos na pasta `data/raw/transfermarkt/` (crie a pasta se ela não existir).

## Ordem de execução

Execute os comandos abaixo, na raiz do repositório:

**1. Gerar a quantidade de partidas por clube:**

```bash
python scripts/01_partidas_liga/contar_partidas.py
```

**2. Processar os dados de lesões e distribuir os períodos entre os clubes:**

```bash
python scripts/04_lesoes/gerar_base_lesoes.py
```

Esse processamento gera:
- `data/interim/lesoes_distribuidas.csv`
- `data/interim/lesoes_fora_das_ligas.csv`
- `data/interim/lesoes_datas_invalidas.csv`

**3. Validar a base de lesões:**

```bash
python scripts/04_lesoes/validar_base_lesoes.py
```

**4. Comparar os clubes presentes nas bases:**

```bash
python scripts/05_integracao/comparar_clubes.py
```

**5. Integrar os dados de partidas e lesões:**

```bash
python scripts/05_integracao/integrar_bases.py
```

O resultado será salvo em:

`data/processed/base_integrada.csv`

**6. Validar a integração:**

```bash
python scripts/05_integracao/validar_integracao.py
```

**7. Gerar a base final com todas as competições:**

```bash
python scripts/05_integracao/consolidar_base_completa.py
```

## Resultado esperado

Ao final, `data/processed/base_integrada_completa.csv` tem 396 linhas, 17.961 participações em partidas (`total_partidas`), 9.840 lesões e 355.761 dias de ausência. O script `gerar_base_lesoes.py` cria, a cada execução, uma pasta de cópia de segurança em `data/interim/backup_*/`; ela é ignorada pelo Git.
