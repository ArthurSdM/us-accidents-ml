# Partições temporais comuns

O contrato compartilhado em `prepared/modeling_contract.json` define os cortes, e o código comum dos notebooks aplica as partições em `prepared/modeling.parquet`. Os integrantes executam os modelos no Google Colab; não é necessário gerar CSVs de partição ou índices com `ID`.

## Fluxo de execução

- `notebooks/colab_model_template.ipynb`: cada integrante escolhe seu modelo e roda as três validações progressivas, usando todas as linhas elegíveis, sem amostragem.
- `notebooks/colab_final_test_template.ipynb`: usar somente depois de congelar a escolha do modelo e seus parâmetros. Executa uma avaliação final no período reservado.
- `prepared/modeling_contract.json`: fonte comum para alvo, atributos, cortes e política de teste.
- `prepared/modeling.parquet`: base comum usada pelos notebooks.

Os cortes são definidos em anos completos e intervalos com fim exclusivo:

| Rodada | Treino | Avaliação |
|---|---|---|
| Validação 2019 | até 2018 | 2019 |
| Validação 2020 | até 2019 | 2020 |
| Validação 2021 | até 2020 | 2021 |
| Teste final | até 2021 | 2022-01-01 a 2023-04-01 |

As validações aumentam a janela de treino. Não se reequilibram partições. Ajustes de modelo usam somente as validações 2019–2021. O teste final é executado uma única vez após congelar o modelo, sem usar o resultado para voltar a ajustar ou escolher modelos.

## Auditoria e materiais legados

`temporal_split_manifest.json` preserva a auditoria já calculada: contagens e prevalências de `Severity` por janela, mais contagens por ano e mês. O período final tem 2.009.085 registros: 1.762.452 em 2022 e 246.633 entre janeiro e março de 2023. A variação de classes entre os anos deve ser considerada na interpretação dos resultados.

O antigo índice CSV com `ID` é material legado e não participa da execução atual. `scripts/build_temporal_splits.py` e `requirements-splits.txt` também ficam identificados como artefatos da rota antiga; não os execute para preparar os Colabs e não crie novas cópias do índice. O código de divisão já está no contrato e nos notebooks comuns.

Para usar os notebooks, coloque o Parquet e o contrato na pasta compartilhada do Google Drive indicada no próprio notebook e execute as células no Colab. Não rode o teste final durante as comparações de validação.
