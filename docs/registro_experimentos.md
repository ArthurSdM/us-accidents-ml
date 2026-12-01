# Registro de experimentos

## Fluxo vigente

Os modelos podem ser executados no Google Colab ou localmente. A análise local
recebe somente JSONs padronizados; não executa treinamento nem gera previsões.
Os resultados precisam usar o mesmo contrato e partições, e registrar o
ambiente de execução. Custos de computação de ambientes diferentes são
observações, não uma comparação controlada.

## Protocolo padrão

- Dados: `prepared/modeling.parquet`, todas as linhas e somente as colunas do contrato.
- Alvo: `Severity`, classes de 1 a 4.
- Validações progressivas: treino até 2018 / validação 2019; treino até 2019 / validação 2020; treino até 2020 / validação 2021.
- Execução: Colab ou local, sem amostragem, pesos de classe ou reamostragem na comparação principal.
- Seleção: média do F1 macro nas três validações.
- Congelamento: registrar modelo, parâmetros, critério, data e justificativa antes de abrir o teste final.
- Teste final: avaliação única de 2022-01-01 a 2023-04-01, salva em `colab_final_test/` e nunca usada na seleção.
- Fontes: JSONs de validação em `colab_results/`; teste final em pasta separada.

## Resumo das validações recebidas

| Configuração | Ambiente | F1 macro médio | DP entre anos | 2019 | 2020 | 2021 | Treino médio | Pico de memória reportado |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| CatBoost | Local VS Code | 0,3468 | 0,0291 | 0,3870 | 0,3343 | 0,3191 | 64,1 min | 3,5 GB |
| LightGBM | Local VS Code | 0,3384 | 0,0274 | 0,3754 | 0,3299 | 0,3099 | 1,5 min | 1,5 GB |
| Árvore de Decisão | Local VS Code | 0,3375 | 0,0336 | 0,3798 | 0,3348 | 0,2977 | 8,8 min | 1,2 GB |
| HistGradientBoosting | Local VS Code | 0,3281 | 0,0320 | 0,3678 | 0,3270 | 0,2895 | 1,4 min | 1,2 GB |
| Regressão Logística — maxabs | Local VS Code | 0,2825 | 0,0101 | 0,2958 | 0,2805 | 0,2712 | 10,6 min | 1,6 GB |
| Regressão Logística — standard | Local VS Code | 0,2744 | 0,0035 | 0,2700 | 0,2747 | 0,2786 | 15,6 min | 1,6 GB |
| Random Forest | Local VS Code | 0,2736 | 0,0161 | 0,2944 | 0,2714 | 0,2550 | 15,0 min | 1,9 GB |
| Extra Trees | Local VS Code | 0,2727 | 0,0077 | 0,2835 | 0,2659 | 0,2687 | 10,7 min | 1,6 GB |
| SVM (LinearSVC) | Google Colab | 0,2650 | 0,0053 | 0,2577 | 0,2703 | 0,2669 | 1,9 min | 6,1 GB |

O agregador foi executado durante a revisão e encontrou nove JSONs compatíveis
(oito execuções locais e uma no Colab). As duas regressões logísticas são
configurações distintas, mantidas como linhas separadas. O resumo completo,
incluindo acurácia e acurácia balanceada, está em
`outputs/colab_model_comparison.csv`; as linhas por ano estão em
`outputs/colab_fold_metrics.csv`. As métricas por classe e matrizes de
confusão permanecem nos JSONs de origem e também são exibidas no painel.

## Resultado do teste final

Pendente: `colab_final_test/` ainda não contém um JSON de teste. Depois do
congelamento, registrar em seção própria métricas gerais e por classe, matriz
de confusão, tempos, memória, ambiente e a configuração avaliada. Não agregar
esse resultado ao ranking de validação.

As classes são desbalanceadas, e a classe 1 tem F1 próximo de zero nos
resultados recebidos. Os erros mais comuns envolvem confusão entre as classes
2 e 3. `Severity` mede gravidade entre acidentes registrados; sem dados de
exposição, os resultados não estimam risco de acidente. Consulte
[o protocolo de análise](MODEL_COMPARISON.md).
