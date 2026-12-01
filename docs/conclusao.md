# Conclusão

## Resultados de validação disponíveis

O comparador encontrou nove JSONs compatíveis com o mesmo contrato e as três
validações temporais: oito execuções locais e uma execução no Google Colab.
Arquivos incompatíveis foram deixados de fora pelo validador. As duas
regressões logísticas representam configurações diferentes. Os resultados
abaixo são de validação, não do teste final.

| Modelo | Ambiente | F1 macro médio | 2019 | 2020 | 2021 | Treino médio |
|---|---|---:|---:|---:|---:|---:|
| CatBoost | Local VS Code | 0,3468 | 0,3870 | 0,3343 | 0,3191 | 64,1 min |
| LightGBM | Local VS Code | 0,3384 | 0,3754 | 0,3299 | 0,3099 | 1,5 min |
| Árvore de Decisão | Local VS Code | 0,3375 | 0,3798 | 0,3348 | 0,2977 | 8,8 min |
| HistGradientBoosting | Local VS Code | 0,3281 | 0,3678 | 0,3270 | 0,2895 | 1,4 min |
| Regressão Logística — maxabs | Local VS Code | 0,2825 | 0,2958 | 0,2805 | 0,2712 | 10,6 min |
| Regressão Logística — standard | Local VS Code | 0,2744 | 0,2700 | 0,2747 | 0,2786 | 15,6 min |
| Random Forest | Local VS Code | 0,2736 | 0,2944 | 0,2714 | 0,2550 | 15,0 min |
| Extra Trees | Local VS Code | 0,2727 | 0,2835 | 0,2659 | 0,2687 | 10,7 min |
| SVM (LinearSVC) | Google Colab | 0,2650 | 0,2577 | 0,2703 | 0,2669 | 1,9 min |

CatBoost tem o maior F1 macro médio observado nas validações, mas isso não
constitui escolha congelada nem resultado final. CatBoost, LightGBM e as
árvores caem entre 2019 e 2021; o SVM varia menos entre os três anos, mas tem
F1 macro médio menor. Há mudanças grandes na distribuição das classes entre
anos, então a média deve ser lida junto com cada resultado anual.

As classes são muito desbalanceadas. Nos resultados disponíveis, a classe 1
tem F1 próximo de zero em todos os modelos, e o desempenho da classe 4 também
é fraco. Os erros mais frequentes envolvem confusão entre as classes 2 e 3.
Assim, a acurácia geral isolada esconderia falhas relevantes por classe.

Os custos variam: o CatBoost teve o maior tempo médio de ajuste (cerca de 64
minutos); LightGBM e HistGradientBoosting ficaram perto de 1,5 minuto. O pico
de memória reportado variou de aproximadamente 1,2 GB a 6,1 GB. Como as
execuções misturam VS Code local e Colab, tempo e memória descrevem as sessões
observadas e não são um benchmark controlado entre hardwares.

## Teste temporal final

Após o usuário congelar LightGBM e os parâmetros da validação, executamos a
avaliação local uma única vez. O treino usou 5.719.309 linhas rotuladas até
2021 e o teste usou 2.009.085 linhas entre 2022-01-01 e 2023-04-01 (fim
exclusivo). Resultado: acurácia 0,9046, acurácia balanceada 0,2752, F1 macro
0,2758 e F1 ponderado 0,8775. O treino levou 158,0 segundos, previsão 39,8
segundos e o pico de memória do processo foi 1.744 MB. Métricas por classe e
matriz de confusão estão em `colab_final_test/lightgbm_final_test.json`.

A classe 2 foi 91,7% dos casos e recebeu 97,7% das previsões. O LightGBM teve
F1 0,9502 para a classe 2, 0,1516 para a classe 3 e praticamente zero para as
classes 1 e 4. A acurácia geral parece alta porque a classe dominante é muito
frequente; F1 macro e acurácia balanceada revelam que as classes minoritárias
quase não são reconhecidas. O teste final é uma avaliação isolada e não será
usado para ajustar ou escolher modelos.

## Limites de interpretação

`Severity` representa a gravidade/impacto no trânsito entre acidentes
registrados. A base não contém medidas de exposição, como volume de tráfego ou
viagens sem acidente; portanto, estes resultados não permitem inferir risco
ou probabilidade de acidente.
