# Escopo e protocolo da análise

## Escopo e entregáveis

A análise usa exclusivamente JSONs reais exportados por execuções compatíveis
nos notebooks, tanto no Google Colab quanto localmente. Não executa treino ou
previsão local, não estima métricas ausentes e não conclui qual modelo é melhor
antes de os JSONs serem recebidos.

A seleção usa exclusivamente a média do F1 macro nas validações de 2019, 2020 e
2021. O teste final de 2022-01-01 a 2023-04-01 (limite exclusivo) é um
entregável separado: só ocorre uma vez, após registrar o modelo e os parâmetros
congelados, e não pode orientar a seleção.

Quando os arquivos estiverem disponíveis, a análise entregará:

1. Ranking de validação por F1 macro médio, com os resultados anuais e a
   variação entre anos para discutir estabilidade temporal.
2. Métricas por classe (precisão, recall, F1 e suporte) e matrizes de confusão
   para descrever erros frequentes e classes raras.
3. Comparação de tempo de ajuste/previsão e memória reportada por cada
   execução, acompanhada das versões e do ambiente. Com ambientes diferentes,
   esses custos são observações, não um benchmark controlado.
4. Registro de congelamento com modelo, parâmetros, critério, data e
   justificativa, anterior ao teste final.
5. Análise única do teste final em seção e arquivo separados, com métricas por
   classe, matriz de confusão e custo computacional. Ela não altera o ranking
   de validação.
6. Limitações: `Severity` representa a gravidade/impacto no trânsito entre
   acidentes registrados. Sem medidas de exposição, como volume de tráfego ou
   viagens sem acidente, os resultados não permitem estimar risco ou
   probabilidade de acidente.

## Entradas e validações

- `prepared/modeling.parquet`: dados comuns de modelagem, sem amostragem.
- `prepared/modeling_contract.json`: versão do contrato e lista ordenada de
  atributos usados.
- Um JSON de validação por modelo, exportado pelo notebook e guardado em
  `colab_results/`. Deve identificar modelo e parâmetros, registrar contrato,
  atributos, ambiente e resultados completos das três validações, incluindo
  métricas por classe, matrizes de confusão, tempo e memória. `runtime.platform`
  deve identificar o ambiente, que pode ser Google Colab ou local.
- Um JSON de teste final em `colab_final_test/`, separado dos resultados de
  validação, exportado somente após o congelamento.

As validações progressivas são:

- `validation_2019`: treino em todos os anos anteriores a 2019; validação em 2019.
- `validation_2020`: treino em todos os anos anteriores a 2020; validação em 2020.
- `validation_2021`: treino em todos os anos anteriores a 2021; validação em 2021.

Cada treino ajusta as transformações somente na partição de treino. A seleção
ordena os modelos pela média aritmética dos três F1 macro. Também apresenta
F1 por ano, desvio padrão, acurácia, acurácia balanceada, métricas por classe,
matrizes de confusão, tempos e memória. As condições de execução do Colab
podem variar; os custos são observações daquele ambiente, não garantias de
desempenho em outro hardware.

## Saídas locais

Depois de copiar JSONs reais de validação para `colab_results/`, execute:

```bash
python compare_accident_models.py
```

O comando valida compatibilidade e agrega esses resultados em `outputs/`:

- `colab_model_comparison.csv`: resumo por modelo.
- `colab_fold_metrics.csv`: métricas e contagens por modelo e ano.
- `colab_macro_f1_comparison.png`: gráfico do F1 macro médio.
- `colab_macro_f1_by_year.png`: gráfico do F1 macro por período.

O painel `streamlit run app.py` apresenta os JSONs de validação. Nenhuma dessas
saídas inclui o teste final. Guarde o JSON final em `colab_final_test/` para a
análise separada. O teste será apresentado em seção própria no relatório,
sempre separado da seleção baseada na validação. Se os arquivos não existirem,
registre a etapa como pendente; nunca substitua resultados por estimativas.

## Critérios de aceite

1. O agregador lê todos os arquivos `.json` diretamente em `colab_results/`,
   sem limite de quantidade ou lista fixa de modelos. JSONs incompatíveis em
   ambiente, contrato, colunas, protocolo ou períodos são ignorados com o
  motivo listado, nunca misturados à comparação. Resultados locais e do Colab
  podem ser comparados nas métricas se contrato e partições coincidirem; os
  recursos computacionais devem ser interpretados considerando os ambientes.
2. A média de validação corresponde à média dos F1 macro de 2019, 2020 e 2021;
   cada resultado anual e as métricas por classe continuam disponíveis.
3. A análise local apenas valida, agrega e apresenta os JSONs recebidos. Ela
   não carrega dados para ajuste, não treina modelos e não prevê rótulos.
4. O congelamento precede a avaliação final e identifica exatamente a
   configuração testada.
5. O teste final aparece uma única vez, separado da seleção, e não é usado
   para ajustar ou escolher modelos.
6. Não há conclusões empíricas antes de receber os JSONs reais de validação e,
   para a etapa final, o JSON real do teste.
7. A conclusão explica que a base contém acidentes registrados e não possui
   dados de exposição para inferir risco de acidente.

Para preparar os dados compartilháveis, consulte o [README](README.md) e o
[contrato de dados](docs/contrato_dados.md). Compartilhe com o Colab somente
`prepared/modeling.parquet` e `prepared/modeling_contract.json`.
