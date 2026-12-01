# US Accidents: análise colaborativa da gravidade de acidentes

## Resumo

Este repositório contém o desenvolvimento do Projeto 3 da disciplina de Machine Learning. O objetivo principal é investigar o US Accidents March 2023 para responder à questão central:

“É possível prever a gravidade de um acidente a partir das informações disponíveis sobre sua localização, horário, condições meteorológicas e características da via?”

A preparação é feita localmente com DuckDB. A comparação principal analisa JSONs compatíveis de execuções no Google Colab e localmente; o agregador e o painel não treinam modelos.

## Fonte dos dados

Usamos o arquivo `US_Accidents_March23.csv`, do dataset [US Accidents (2016–2023), de Sobhan Moosavi e colaboradores](https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents?resource=download). Baixe o CSV pelo Kaggle e copie `US_Accidents_March23.csv` para a raiz deste repositório, no mesmo nível de `prepare_accidents.py`. O conjunto cobre acidentes registrados nos Estados Unidos entre fevereiro de 2016 e março de 2023. Consulte também o [site do autor](https://smoosavi.org/datasets/us_accidents) e o artigo [A Countrywide Traffic Accident Dataset](https://arxiv.org/abs/1906.05409).

O CSV original fica na máquina de quem prepara os dados e não deve ser enviado ao Git. Para os Colabs, compartilhamos apenas `modeling.parquet` e `modeling_contract.json`.

## Abordagem e metodologia

- **Alvo:** `Severity`, classes de 1 a 4.
- **Atributos:** os definidos no [contrato de dados](docs/contrato_dados.md); campos de identificação, término e texto livre são excluídos.
- **Clima:** uma medição só é usada se `Weather_Timestamp` estiver entre `Start_Time − 60 minutos` e `Start_Time`, inclusive. Fora da janela, os campos meteorológicos ficam nulos e o acidente continua na base.
- **Dados completos:** não fazemos amostragem. O Parquet mantém todas as linhas; exemplos sem `Severity` não entram no treino supervisionado nem nas métricas.
- **Validação temporal:** treinar até 2018 e validar em 2019; até 2019 e validar em 2020; até 2020 e validar em 2021. A métrica principal de comparação é F1 macro médio.
- **Teste final:** 2022 até março de 2023, reservado para uma única avaliação após congelar modelo e parâmetros.

O desempenho estima a gravidade entre acidentes registrados; sem dados de exposição ao tráfego, não estima a probabilidade ou o risco de um acidente ocorrer.

Detalhes: [lista de colunas e regras do contrato](docs/contrato_dados.md), [protocolo de comparação](docs/MODEL_COMPARISON.md) e [registro de experimentos](docs/registro_experimentos.md).

## Estrutura do repositório

```text
prepare_accidents.py                prepara e audita os dados com DuckDB
notebooks/colab_model_template.ipynb template comum de treinamento
notebooks/decision_tree_local.ipynb       execução local da árvore de decisão
notebooks/colab_final_test_template.ipynb avaliação final reservada
scripts/                            valida e agrega os JSONs de resultados
app.py                              painel interativo de comparação
colab_results/                      JSONs das validações enviados pelo grupo
colab_final_test/                   resultado separado do teste final
docs/                               contrato, protocolo e registro de experimentos
prepared/                           Parquet e relatórios gerados; fora do Git
requirements.txt                    dependências do ambiente local
```

## Ambiente local

Requer Python 3.14. Na raiz do repositório:

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

`requirements.txt` instala o projeto e as dependências locais definidas em `pyproject.toml`, sem manter uma segunda lista de versões. Cada JSON precisa identificar seu ambiente em `runtime.platform`.

## Fluxo

1. Obter o CSV original de fonte autorizada e mantê-lo fora do Git.
2. Gerar `prepared/modeling.parquet` e `prepared/modeling_contract.json`.
3. Cada integrante cria ou copia seu notebook, escolhe um modelo e executa as mesmas três validações, sem amostragem, no Colab ou localmente.
4. Salve no repositório a versão do notebook usada em `notebooks/` antes de executar o comparador, para manter o experimento rastreável.
5. Coloque o JSON padronizado produzido pelo notebook em `colab_results/`.
6. Compare os modelos no agregador ou no painel. Ele lê os arquivos `.json` diretamente em `colab_results/`, sem lista fixa de famílias. Arquivos com esquema, protocolo, contrato ou ambiente não identificados/incompatíveis são ignorados com o motivo exibido; as execuções precisam compartilhar contrato e partições.
7. Depois de escolher e congelar o modelo e seus parâmetros, execute o notebook de teste final uma única vez.

## Preparar os dados

Baixe `US_Accidents_March23.csv` pela [página do dataset no Kaggle](https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents?resource=download) e copie-o para a raiz do repositório, ao lado de `prepare_accidents.py`. O CSV é ignorado pelo Git; não o envie ao GitHub. Depois execute:

```bash
python prepare_accidents.py US_Accidents_March23.csv --output-dir prepared
```

O processo cria `modeling.parquet`, `modeling_contract.json` e `report.json`. Também gera `source.parquet` e `prepared.parquet` para auditoria local; não compartilhe esses arquivos de auditoria.

## Treinar os modelos

Use `notebooks/colab_model_template.ipynb` como base e faça uma cópia por integrante. Execute-o no Google Colab ou localmente, usando o mesmo `modeling.parquet` e `modeling_contract.json` compartilhados pelo grupo. O template contém baseline, Regressão Logística, árvores, Random Forest, Extra Trees, HistGradientBoosting, LightGBM e CatBoost. O comparador também aceita outras famílias, como SVM, desde que o JSON siga o mesmo esquema, contrato e partições.

Cada execução usa todas as linhas elegíveis dos períodos definidos pelo contrato e grava um JSON de resultados. Mantenha a versão do notebook executada em `notebooks/` e copie o JSON para `colab_results/` antes de comparar. Se um treino exceder os recursos disponíveis, registre a ocorrência.

## Comparar e visualizar

Com a versão do notebook usada salva em `notebooks/`, copie os JSONs das validações para `colab_results/` e execute:

```bash
python compare_accident_models.py
```

O comando gera tabelas e gráficos em `outputs/`. Para abrir a interface:

```bash
streamlit run app.py
```

O agregador e o app leem os JSONs produzidos pelos notebooks; eles não executam notebooks nem treinam modelos. Resultados incompatíveis de esquema, contrato ou partições são ignorados e listados com o motivo. Colab e execução local são aceitos; se forem misturados, o painel identifica cada ambiente e avisa que tempo e memória dependem do hardware. Use um JSON por configuração avaliada; variações intencionais de parâmetros devem ser identificadas para não confundir versões do mesmo modelo.

## Executar o teste final

Faça esta etapa somente depois de registrar no grupo qual modelo e quais parâmetros foram congelados com base nas validações de 2019–2021. No Google Colab, abra `notebooks/colab_final_test_template.ipynb`, monte o mesmo Drive e confirme que `prepared/modeling.parquet` e `prepared/modeling_contract.json` são os mesmos usados nas validações. Edite `MODEL_KEY` e os parâmetros no notebook para corresponderem exatamente à escolha congelada; depois execute as células em ordem uma única vez.

O notebook treina com os anos anteriores a 2022 e avalia o período de 2022-01-01 a 2023-03-31 (limite superior exclusivo em 2023-04-01). Ele salva `<model_key>_final_test.json` na pasta `colab_final_test/` do Drive. Copie esse arquivo para `colab_final_test/` neste repositório e registre os números no relatório. **Não coloque esse JSON em `colab_results/` e não use o resultado para trocar o modelo ou ajustar parâmetros.**

## Protótipo interativo

Já temos um protótipo em Streamlit para explorar a comparação: F1 macro, métricas por ano, recall por classe e matrizes de confusão. **Ainda não temos uma interface para informar as características de um novo acidente e receber uma previsão.** Depois da seleção, o notebook de teste final avalia o modelo escolhido, mas não salva um artefato pronto para inferência. Essa interface de previsão será uma etapa posterior, após congelar, avaliar e salvar o modelo final.

## Equipe de desenvolvimento

<p align="center">
  <a href="https://github.com/ArthurSdM">
    <img src="assets/team/arthur.jpg" width="120" alt="Foto de perfil de Arthur Sobral de Macêdo"><br>
    Arthur Sobral de Macêdo — <code>ArthurSdM</code>
  </a>
</p>

[Repositório no GitHub](https://github.com/ArthurSdM/us-accidents-ml)

O histórico atual do repositório identifica Arthur como colaborador. Os demais integrantes podem ser adicionados aqui com nome, foto pública e perfil GitHub.
