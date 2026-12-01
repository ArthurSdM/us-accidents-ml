# Roteiro de apresentação e decisões do projeto

## 1. Pergunta e escopo

O projeto investiga se informações disponíveis no reporte — localização inicial, horário, clima disponível antes do incidente e características da via — ajudam a prever `Severity`, em quatro classes. A unidade de análise são acidentes que já foram registrados. Como não temos volume de tráfego nem viagens sem acidente, o modelo não estima a chance de um acidente acontecer nem o risco por local.

## 2. Fluxo de ponta a ponta

1. O responsável mantém o CSV original local e fora do Git.
2. `prepare_accidents.py` usa DuckDB para validar o cabeçalho, auditar as 46 colunas, preservar os arquivos de auditoria e gerar `prepared/modeling.parquet` mais `modeling_contract.json` (contrato v2).
3. O Parquet de modelagem contém todas as linhas, sem amostragem, mas só o alvo e os atributos autorizados pelo contrato. A equipe compartilha apenas esse Parquet e o contrato com quem vai treinar.
4. Cada execução de modelo usa as mesmas partições temporais progressivas: treina até 2018 e valida em 2019; treina até 2019 e valida em 2020; treina até 2020 e valida em 2021. Os notebooks podem rodar no Colab ou localmente; cada um registra modelo, parâmetros, ambiente, tempo, memória e métricas em JSON.
5. `compare_accident_models.py` valida e agrega os JSONs, gera tabelas CSV e gráficos PNG em `outputs/`. `app.py` mostra o ranking, os resultados por ano, métricas por classe e matrizes de confusão. Nenhum dos dois treina ou prevê.
6. Só depois de congelar por escrito modelo, parâmetros e justificativa, o responsável executa `notebooks/colab_final_test_template.ipynb` uma vez. O teste de 2022 até março de 2023 fica em `colab_final_test/`, separado dos JSONs de comparação.

## 3. Decisões metodológicas e por que foram tomadas

| Decisão | Motivo |
|---|---|
| Prever gravidade entre acidentes observados | É o alvo que o conjunto permite estudar. Sem dados de exposição, não é válido chamar a saída de probabilidade ou risco de acidente. |
| Preservar todas as linhas e não amostrar | Mantém a prevalência real das classes e evita que cada integrante treine em subconjuntos diferentes. O tamanho maior exige planejar memória e tempo. |
| Usar cortes temporais em expansão | Treinar em anos anteriores e validar em um ano posterior aproxima uma situação de uso futuro e reduz vazamento temporal que uma divisão aleatória poderia permitir. |
| Guardar 2022–março/2023 como teste final | Evita usar o mesmo período para escolher e avaliar o modelo. A avaliação só deve acontecer depois de congelar a escolha, uma vez. |
| Usar somente clima anterior ao início, até 60 minutos | Evita usar medições posteriores ao evento. Quando não há medida dentro da janela, os campos de clima ficam ausentes; a linha do acidente continua. |
| Excluir ID, texto livre, tempos e coordenadas finais | IDs não generalizam; descrição livre pode revelar o rótulo ou conter informação posterior; campos de término não estão disponíveis no cenário de reporte. |
| Manter ausências no Parquet e tratar dentro do pipeline | Cada algoritmo pode lidar com nulos de forma apropriada, e qualquer imputação/codificação é ajustada no treino de cada corte, sem aprender da validação. |
| Escolher pelo F1 macro médio nas três validações e olhar métricas por classe | F1 macro pesa igualmente as quatro classes; recall, F1 por classe e matrizes de confusão revelam falhas que a acurácia geral pode esconder. |
| Sem pesos de classe ou reamostragem na comparação inicial | Preserva o cenário e a distribuição originais como linha de base. Balanceamento pode ser uma nova experiência, sempre reportada separadamente. |
| Usar JSON padronizado e validar contrato/partições | Permite receber notebooks executados por pessoas e máquinas diferentes sem misturar resultados incompatíveis ou incluir o teste final no ranking. |

## 4. Tecnologias

- **Python**: linguagem comum aos scripts, notebooks, pipelines de ML e painel.
- **DuckDB**: lê e transforma o CSV grande em fluxo SQL local, gera auditoria e Parquet sem exigir carregar o conjunto inteiro como uma tabela pandas.
- **Parquet**: formato colunar comprimido para os dados de treino; facilita ler colunas e janelas necessárias, mantendo os dados locais controláveis.
- **scikit-learn**: pré-processamento em pipelines, modelos clássicos, divisão metodológica e métricas comuns.
- **LightGBM e CatBoost**: bibliotecas de boosting de árvores incluídas para comparar abordagens de alto desempenho com variáveis categóricas e dados tabulares.
- **Google Colab**: ambiente acessível para distribuir os treinos pesados entre integrantes. A execução local também é aceita; por isso o JSON registra o ambiente, e tempo/memória não são comparados como benchmark entre máquinas.
- **JSON**: formato simples e portátil para trocar métricas agregadas, parâmetros e metadados sem transportar linhas do dataset.
- **pandas e Matplotlib**: consolidação das métricas e produção de tabelas e gráficos estáticos.
- **Streamlit**: interface local rápida para explorar os resultados sem criar uma aplicação web separada. O painel lê JSONs; não carrega nem publica o CSV.

## Como cada modelo funciona e por que entrou na comparação

- **Regressão logística multinomial:** combina atributos linearmente e estima probabilidades para as quatro classes. É uma referência linear; as versões standard e MaxAbs comparam duas formas de escalar os dados, algo que afeta modelos lineares.
- **Árvore de decisão:** cria uma sequência de regras com cortes nos atributos. É fácil de explicar e capta relações não lineares, mas uma árvore isolada pode se ajustar demais ao treino.
- **Random Forest:** agrega muitas árvores treinadas em amostras bootstrap e subconjuntos de atributos. Isso busca reduzir a instabilidade de uma árvore única; a configuração local usou pesos balanceados por árvore.
- **HistGradientBoosting:** constrói árvores em sequência, agrupando valores em histogramas; cada etapa tenta corrigir erros anteriores com uma representação compacta.
- **LightGBM:** boosting de árvores eficiente para tabelas grandes; aceita categorias pandas e valores numéricos ausentes, sem one-hot nem imputação neste pipeline.
- **CatBoost:** boosting de árvores com tratamento nativo de categorias, incluído como alternativa forte para dados tabulares.
- **SVM linear (LinearSVC):** procura uma fronteira linear com margem ampla no espaço de atributos codificados. Compara outra família de modelos, com comportamento diferente das árvores.

Essas famílias permitem comparar uma referência simples, um modelo linear, uma árvore única, conjuntos de árvores e métodos de boosting/margem, mantendo dados e cortes temporais comuns.

## 5. Resultados de validação disponíveis

O agregador foi executado durante a revisão e encontrou nove JSONs compatíveis: oito execuções locais e uma no Colab. F1 macro médio é a média aritmética dos três anos de validação.

| Configuração | F1 macro médio | 2019 | 2020 | 2021 |
|---|---:|---:|---:|---:|
| CatBoost | 0,3468 | 0,3870 | 0,3343 | 0,3191 |
| LightGBM | 0,3384 | 0,3754 | 0,3299 | 0,3099 |
| Árvore de decisão | 0,3375 | 0,3798 | 0,3348 | 0,2977 |
| HistGradientBoosting | 0,3281 | 0,3678 | 0,3270 | 0,2895 |
| Regressão logística — maxabs | 0,2825 | 0,2958 | 0,2805 | 0,2712 |
| Regressão logística — standard | 0,2744 | 0,2700 | 0,2747 | 0,2786 |
| Random Forest | 0,2736 | 0,2944 | 0,2714 | 0,2550 |
| SVM (LinearSVC) | 0,2650 | 0,2577 | 0,2703 | 0,2669 |

CatBoost lidera por F1 macro médio nas validações disponíveis; isso **não** significa que a escolha esteja congelada nem antecipa o resultado do teste final. Os escores de CatBoost, LightGBM, árvore e HistGradientBoosting caem de 2019 a 2021. A classe 1 tem F1 próximo de zero em todos os modelos e há confusão frequente entre as classes 2 e 3. Portanto, deve-se apresentar o desempenho por classe, não apenas a média. Tempo e memória são observações de execuções locais/Colab com hardwares diferentes, não uma comparação controlada.

## 6. Como executar a avaliação final

1. Leia o ranking e as métricas por classe/ano; decida com o grupo qual configuração será levada adiante.
2. Registre o congelamento: modelo, parâmetros exatos, critério, data e justificativa. Não consulte o teste final para essa decisão.
3. Abra no Google Colab `notebooks/colab_final_test_template.ipynb` e monte o mesmo Drive que contém `prepared/modeling.parquet` e `prepared/modeling_contract.json`. Confira que não há avaliação anterior em `colab_final_test/`; o template bloqueia uma segunda execução se já encontrar um JSON final.
4. Na célula **Escolha do modelo**, defina `MODEL_KEY` de forma explícita e ajuste `PARAMETERS` e `build_estimator` para reproduzirem a configuração congelada. Confira novamente antes de continuar.
5. Execute as células de cima para baixo uma única vez. O notebook treina usando todos os registros rotulados anteriores a 2022 e avalia de 2022-01-01 até 2023-04-01 (limite exclusivo).
6. Copie o JSON produzido na pasta do Drive `colab_final_test/` para a pasta local `colab_final_test/` do projeto. Não o copie para `colab_results/`; o ranking da validação deve permanecer intacto.
7. Atualize a seção de teste final do relatório com F1 macro, acurácia balanceada, métricas por classe, matriz de confusão, contagens de treino/teste, ambiente e custo computacional. Apresente-o separado das validações e não volte a ajustar/selecionar com base nele.

O template foi revisado e corrigido para filtrar o teste pelas colunas `start_year` e `start_month` do Parquet de modelagem (o campo de origem `Start_Time` não é exportado para esse arquivo). Também agora exige escolha explícita do modelo e inclui suporte a SVM. A avaliação final ainda não foi executada.

## 7. Limites para declarar na apresentação

- A comparação atual é de validação temporal; ainda não há resultado final de teste.
- As classes são desbalanceadas e a classe 1 tem desempenho muito fraco.
- Mudanças de distribuição entre anos afetam a comparação; a média deve ser vista junto dos cortes individuais.
- Modelos e parâmetros foram testados sob recursos de execução distintos. Tempo e memória não são benchmarks justos entre Colab e VS Code local.
- `Severity` não mede probabilidade de acidente. O escopo é a gravidade condicionada a um acidente registrado.

## Revisão técnica desta entrega

- A agregação local terminou sem erro e encontrou nove JSONs compatíveis. Foram gerados o CSV de resumo, o CSV por corte temporal e os dois gráficos em `outputs/`.
- A inspeção do notebook de teste final encontrou uma consulta que filtrava por `Start_Time`, coluna que não existe no Parquet de modelagem. A consulta foi corrigida para usar `start_year` e `start_month`, que fazem parte do contrato e preservam o intervalo de teste.
- O template agora exige que alguém defina `MODEL_KEY` explicitamente antes de executar, inclui SVM (presente entre os resultados de validação) e bloqueia sobrescrever ou repetir uma avaliação final já registrada.
- A avaliação final não foi executada nesta revisão para manter o holdout reservado. Antes da execução real, confirme que o modelo e os parâmetros correspondem ao registro de congelamento do grupo.
