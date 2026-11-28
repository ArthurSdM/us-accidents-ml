# Qualidade dos dados e apresentação dos resultados

## Escopo

O projeto lê o CSV original localmente com DuckDB, valida e converte os campos, e gera um Parquet de modelagem não amostrado contendo apenas o alvo e os atributos do contrato. O CSV fica fora do Git. Somente `modeling.parquet` e `modeling_contract.json` são compartilhados com a equipe pelo Drive.

Os colegas treinam modelos individualmente em Google Colab usando o notebook comum. O projeto local recebe os JSONs agregados, compara os modelos e apresenta gráficos e tabelas no painel Streamlit. O painel não treina modelos.

## Validação e comparação

As validações usam períodos progressivos: treino até 2018 e validação em 2019; treino até 2019 e validação em 2020; treino até 2020 e validação em 2021. Cada partição usa todas as linhas elegíveis daquele intervalo, sem amostragem. A seleção usa F1 macro médio e também observa desempenho por classe, acurácia balanceada, matrizes de confusão, tempo e memória.

O período de 2022-01-01 a 2023-03-31 é um teste final reservado. Ele não deve influenciar ajuste ou escolha de modelo. Depois de congelada a escolha, uma execução separada pode treinar até 2021 e avaliar esse período uma única vez.

## Limitações

- O desempenho depende da qualidade dos rótulos e do contrato; métricas não demonstram causalidade nem garantem o mesmo resultado em outros lugares ou períodos.
- Os recursos gratuitos do Colab variam. Se um modelo não couber ou exceder o limite de tempo, registre a falha e combine ajustes de parâmetros ou de ambiente; não reduza silenciosamente o conjunto de linhas.
- A comparação principal não aplica balanceamento de classes nem reamostragem; mudanças desse tipo devem ser registradas como outro protocolo.
- O Parquet compartilhado contém apenas os campos acordados, mas continua sendo um conjunto de dados de acidentes. Mantenha-o na pasta de equipe autorizada.

Não há resultados de modelos registrados até que os JSONs de Colab sejam recebidos. Gere as tabelas com `python scripts/aggregate_colab_results.py` e abra o painel com `streamlit run app.py`.
