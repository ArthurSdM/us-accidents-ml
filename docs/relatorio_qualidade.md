# Qualidade dos dados e apresentação dos resultados

## Escopo

O projeto lê o CSV original localmente com DuckDB, valida e converte os campos, e gera um Parquet de modelagem não amostrado contendo apenas o alvo e os atributos do contrato. O CSV fica fora do Git. Somente `modeling.parquet` e `modeling_contract.json` são compartilhados com a equipe pelo Drive.

Os modelos podem ser treinados em Google Colab ou localmente com o mesmo contrato e partições. O projeto local valida os JSONs padronizados, compara os modelos e apresenta gráficos e tabelas no painel Streamlit. O painel não treina modelos. O teste final do LightGBM foi executado localmente uma vez e está separado das validações.

## Validação e comparação

As validações usam períodos progressivos: treino até 2018 e validação em 2019; treino até 2019 e validação em 2020; treino até 2020 e validação em 2021. Cada partição usa todas as linhas elegíveis daquele intervalo, sem amostragem. A seleção usa F1 macro médio e também observa desempenho por classe, acurácia balanceada, matrizes de confusão, tempo e memória.

O período de 2022-01-01 a 2023-03-31 é um teste final reservado. Ele não deve influenciar ajuste ou escolha de modelo. Depois de congelada a escolha, uma execução separada pode treinar até 2021 e avaliar esse período uma única vez.

## Limitações

- O desempenho depende da qualidade dos rótulos e do contrato; métricas não demonstram causalidade nem garantem o mesmo resultado em outros lugares ou períodos.
- Os recursos gratuitos do Colab variam. Se um modelo não couber ou exceder o limite de tempo, registre a falha e combine ajustes de parâmetros ou de ambiente; não reduza silenciosamente o conjunto de linhas.
- A comparação principal não aplica balanceamento de classes nem reamostragem; mudanças desse tipo devem ser registradas como outro protocolo.
- O Parquet compartilhado contém apenas os campos acordados, mas continua sendo um conjunto de dados de acidentes. Mantenha-o na pasta de equipe autorizada.

Há nove JSONs de validação compatíveis (oito execuções locais e uma no Colab), e o agregador gerou tabelas e gráficos. O teste final LightGBM tem F1 macro 0,2758, acurácia 0,9046 e acurácia balanceada 0,2752; métricas por classe estão no [registro de experimentos](registro_experimentos.md) e no JSON final. Consulte também o [roteiro de apresentação](roteiro_apresentacao.md). Para atualizar as saídas de validação, rode `python compare_accident_models.py`; para abrir o painel, rode `streamlit run app.py`. O resultado final não entra no ranking.
