# Registro de experimentos

## Fluxo vigente

Os modelos são treinados nos Google Colabs dos integrantes. A análise local
recebe somente os JSONs padronizados; não executa treinamento nem gera
previsões. O contrato e as versões de ambiente devem acompanhar os resultados.

## Protocolo padrão

- Dados: `prepared/modeling.parquet`, todas as linhas e somente as colunas do contrato.
- Alvo: `Severity`, classes de 1 a 4.
- Validações progressivas: treino até 2018 / validação 2019; treino até 2019 / validação 2020; treino até 2020 / validação 2021.
- Execução: Google Colab, sem amostragem, pesos de classe ou reamostragem na comparação principal.
- Seleção: média do F1 macro nas três validações.
- Congelamento: registrar modelo, parâmetros, critério, data e justificativa antes de abrir o teste final.
- Teste final: avaliação única de 2022-01-01 a 2023-04-01, salva em `colab_final_test/` e nunca usada na seleção.
- Fontes: JSONs de validação em `colab_results/`; teste final em pasta separada.

## Resumo das validações

| Data | Modelo | F1 macro médio | Variação entre anos | F1 2019 | F1 2020 | F1 2021 | Treino médio | Pico de memória reportado | Observações |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| A preencher com JSONs reais | — | — | — | — | — | — | — | — | Nenhum resultado recebido |

Para cada ano, registrar também precisão, recall, F1, suporte por classe e
matriz de confusão. Não preencher métricas ausentes com estimativas.

## Resultado do teste final

Pendente do congelamento e do JSON real exportado pelo Colab. Quando disponível,
registrar em seção própria métricas gerais e por classe, matriz de confusão,
tempos, memória, ambiente e a configuração congelada que foi avaliada. Não
agregar esse resultado ao ranking de validação.

Os custos são observações do ambiente Colab reportado e podem variar entre
execuções. `Severity` mede gravidade entre acidentes registrados; sem dados de
exposição, os resultados não estimam risco de acidente. Para partições,
métricas e critérios, consulte [MODEL_COMPARISON.md](../MODEL_COMPARISON.md).
