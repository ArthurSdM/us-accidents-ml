# Registro de experimentos

## Protocolo padrão

- Amostragem: reservatório uniforme, semente `42`; tamanho padrão do painel 10.000 e do relatório estático 50.000.
- Preditores: latitude, longitude, distância, temperatura, umidade, condição climática, estado e período nascer/pôr do sol.
- Alvo: `Severity`.
- Divisão: 75% treino / 25% validação, estratificada, `random_state=42`.
- Pré-processamento: mediana + padronização em numéricas; moda + one-hot (categorias com frequência inferior a 10 agrupadas) em categóricas. Etapas são ajustadas no treino pelo pipeline.
- Modelos: regressão logística balanceada; floresta aleatória balanceada (100 árvores, folha mínima 2).
- Métricas exibidas: acurácia e F1 macro.

## Resultados

Nenhum resultado foi medido e verificado na criação deste projeto. Após executar `python scripts/gerar_relatorio.py`, registre cada execução e arquive a tabela local de métricas se necessário. Não preencha valores estimados ou inventados.

| Data | Amostra | Semente | Python/pacotes | Modelo | Acurácia | F1 macro | Observações |
|---|---:|---:|---|---|---:|---:|---|
| A preencher | 50.000 | 42 | A preencher | A preencher | — | — | Execução local pendente |

## Próximas comparações recomendadas

Avaliar separação temporal (treino em períodos anteriores, validação em período posterior), separação por região e matriz de confusão por classe. Registrar também o tempo e a máquina de execução; o conjunto é grande e o experimento é amostral.

Para a busca controlada existente, consulte `MODEL_COMPARISON.md` e rode `python compare_accident_models.py`. Ela usa amostra estratificada limitada por classe, partições compartilhadas 70/15/15, busca 12 configurações por família e consulta o teste somente para o modelo escolhido pela validação. Registre seus resultados separadamente deste protocolo rápido do painel; não misture métricas de desenhos experimentais diferentes.
