# Contrato de dados para treino no Colab

## Objetivo e alvo

O experimento estima `Severity` (classes 1–4), que representa o impacto do incidente no trânsito. O cenário é prever a classe no momento do reporte. O CSV original contém 46 colunas e aproximadamente 7,7 milhões de registros.

O contrato versão 2 usa todas as linhas, sem amostragem. A variável-alvo é `Severity`; cada integrante usa as mesmas colunas de entrada e as mesmas divisões temporais. A preparação mantém ausências e não faz imputação, reamostragem, balanceamento ou correção de valores extremos. Para clima, mantém somente medições coletadas de 0 a 60 minutos antes do início do acidente, inclusive.

## Colunas autorizadas na comparação principal

O arquivo `prepared/modeling.parquet` contém apenas estas entradas, as quatro classes-alvo e as variáveis de calendário derivadas de `Start_Time`:

| Grupo | Colunas |
|---|---|
| Calendário derivado | `start_year`, `start_month`, `start_weekday`, `start_hour` |
| Localização inicial | `Start_Lat`, `Start_Lng`, `State` |
| Clima | `Temperature(F)`, `Wind_Chill(F)`, `Humidity(%)`, `Pressure(in)`, `Visibility(mi)`, `Wind_Speed(mph)`, `Precipitation(in)`, `Wind_Direction`, `Weather_Condition` |
| Período do dia | `Sunrise_Sunset` |
| Características da via | `Amenity`, `Bump`, `Crossing`, `Give_Way`, `Junction`, `No_Exit`, `Railway`, `Roundabout`, `Station`, `Stop`, `Traffic_Calming`, `Traffic_Signal`, `Turning_Loop` |

`Severity` é a coluna-alvo e não entra em `X`. `start_year` também seleciona as partições; todas as transformações de treino devem remover o alvo do conjunto de atributos e usar apenas as colunas descritas acima.

## Colunas fora da comparação principal

- `ID`: identificador, não é atributo de treino.
- `End_Time`, `End_Lat`, `End_Lng`: dados do término/extensão do incidente, que não estão disponíveis no cenário de reporte inicial.
- `Description`: texto livre com risco de conter informação posterior ou pistas sobre o rótulo.
- `Source`: pode permitir que o modelo aprenda diferenças de fornecedor.
- `Weather_Timestamp`: é usado somente para verificar disponibilidade do clima, nunca como atributo.
- `Distance(mi)`, `City` e `County`: reservados para experiências secundárias, fora da comparação principal.
- As demais colunas da origem não aparecem no arquivo de modelagem.

## Disponibilidade do clima

As medições meteorológicas só permanecem no Parquet se `Weather_Timestamp` estiver entre `Start_Time - 60 minutos` e `Start_Time`, inclusive. Assim, a medição precisa ter sido coletada no máximo uma hora antes do início do acidente e nunca depois dele. Se o horário estiver ausente, fora dessa janela ou se `Start_Time` estiver ausente, os nove campos do grupo de clima ficam nulos naquele registro; a linha do acidente é mantida. `Weather_Timestamp` não é exportado para o arquivo de modelagem.

## Tratamento por modelo

Todos recebem os mesmos registros, alvo, colunas e partições. O Parquet preserva valores nulos. Imputação, codificação de categorias e escala, quando necessárias, são ajustadas apenas no treino de cada corte e aplicadas à respectiva validação. A comparação não faz reamostragem. O uso de pesos de classe é específico da configuração e fica registrado em cada JSON; por exemplo, o LightGBM testado não usou pesos, enquanto o Random Forest local usou `balanced_subsample`.

## Partições temporais padrão

Todos os intervalos usam `Start_Time` e o ano derivado `start_year`.

| Corte | Treino completo usado naquele corte | Validação |
|---|---|---|
| `validation_2019` | 2016–2018 | 2019 |
| `validation_2020` | 2016–2019 | 2020 |
| `validation_2021` | 2016–2020 | 2021 |
| `test_final` | 2016–2021 | 2022 até março de 2023 |

As três primeiras rodadas selecionam modelos e parâmetros. O teste final não deve ser consultado nessas rodadas. Depois de congelar a escolha, ajusta-se o modelo escolhido com todos os dados até 2021 e mede-se o teste final uma vez. A comparação principal não faz amostragem: cada corte usa todas as linhas designadas a treino e validação.

## Arquivos de preparação e compartilhamento

`prepare_accidents.py` mantém artefatos de auditoria local (`source.parquet`, `prepared.parquet` e `report.json`) e cria `modeling.parquet` mais `modeling_contract.json`. **Somente `modeling.parquet` e o contrato JSON são compartilhados com a pasta do Colab.** O CSV original e os Parquets de auditoria permanecem locais e fora do Git.
