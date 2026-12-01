# US Accidents — preparação e comparação colaborativa

O projeto prepara o dataset US Accidents March 2023 localmente com DuckDB. O treino dos modelos acontece nos Google Colabs dos integrantes, usando o mesmo Parquet, contrato e validações temporais. O painel e os gráficos centrais leem os resultados devolvidos; não treinam modelos localmente.

## Fluxo

1. Obtenha o CSV de fonte autorizada e mantenha-o local, fora do Git.
2. Rode `prepare_accidents.py`. Ele audita a origem, preserva os artefatos completos de auditoria local e cria `prepared/modeling.parquet` com todas as linhas e apenas as colunas da comparação acordada.
3. Compartilhe com o grupo somente `modeling.parquet` e `modeling_contract.json` por uma pasta compartilhada dedicada do Drive. Não envie o CSV nem os Parquets completos de auditoria.
4. Cada integrante executa um notebook Colab dedicado em `notebooks/`: `colab_logistic_regression.ipynb` ou `colab_lightgbm.ipynb`. Cada notebook executa todas as três validações progressivas sem amostragem.
5. Cada notebook salva um JSON padronizado com modelo, parâmetros, métricas, partições, tempos e memória. Copie os JSONs para `colab_results/` neste projeto.
6. Valide e agregue os JSONs localmente em tabelas e gráficos ou abra o painel Streamlit. A seleção é pela média do F1 macro das validações 2019–2021. O teste de 2022–março de 2023 fica fora desta comparação; só após congelar a escolha, o responsável pode executá-lo uma vez pelo notebook separado de teste final.

## Ambiente local

O ambiente definido pelo projeto usa Python 3.14. Nesta pasta, o `.venv` atual pode ser ativado assim:

```sh
source .venv/bin/activate
```

Em uma instalação nova:

```sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Preparar os dados

Coloque `US_Accidents_March23.csv` na raiz do projeto. Em seguida:

```sh
python prepare_accidents.py US_Accidents_March23.csv --output-dir prepared
```

O fluxo cria `prepared/modeling.parquet` (todas as linhas, sem amostragem), `prepared/modeling_contract.json` e `prepared/report.json`. `prepared/source.parquet` e `prepared/prepared.parquet` são cópias completas para auditoria local; não os compartilhe com os Colabs. O Parquet de modelagem mantém ausências e só mantém clima coletado nos 60 minutos anteriores ao início do incidente, incluindo os limites.

## Treinar nos Colabs

Abra no Colab um notebook dedicado ao modelo. Para novos candidatos, use `notebooks/colab_model_template.ipynb` e altere `MODEL_KEY`. Os notebooks disponíveis são:

- `notebooks/colab_logistic_regression.ipynb` — Regressão Logística multinomial.
- `notebooks/colab_lightgbm.ipynb` — LightGBM com categorias nativas.

O template comum aceita estes modelos:

`majority_baseline`, `logistic_regression`, `decision_tree`, `random_forest`, `extra_trees`, `hist_gradient_boosting`, `lightgbm` ou `catboost`.

O notebook treina todas as linhas dos cortes temporais acordados; não faz amostragem. Cada notebook devolve um JSON em `colab_results/`. A disponibilidade de memória e tempo no Colab varia. Se um modelo pesado exceder os recursos, registre a falha e combinem a configuração ou o ambiente; não reduza os dados silenciosamente.

## Comparar e visualizar

Coloque os resultados JSON recebidos na pasta local `colab_results/`. O agregador valida a compatibilidade do contrato e das partições, rejeitando resultados incompatíveis. Gere tabelas CSV e gráficos PNG com:

```sh
python compare_accident_models.py
```

Ou abra o painel:

```sh
streamlit run app.py
```

O painel lê os mesmos resultados JSON e mostra F1 macro médio e por ano, recall por classe e matrizes de confusão. Tanto o painel quanto o agregador são apenas para validação, agregação e apresentação: não treinam candidatos. O teste final não alimenta a comparação. Consulte [o contrato de dados](docs/contrato_dados.md), [o protocolo, entradas, saídas e critérios de aceite](MODEL_COMPARISON.md) e [as instruções para colaboradores](CONTRIBUTING.md).

O fluxo principal de colaboração usa a pasta dedicada do Drive para `modeling.parquet` e `modeling_contract.json`, notebooks individuais derivados do template comum e JSONs agregados em `colab_results/`. O painel central lê esses JSONs. MLflow e o registro JSONL local não fazem parte do fluxo atual; os arquivos de suporte existentes são mantidos como recursos opcionais/históricos e não devem receber os resultados desta comparação.

Esta etapa não treina modelos localmente e só deve publicar conclusões baseadas nos JSONs reais recebidos em `colab_results/` e, depois do congelamento, em `colab_final_test/`. Até esses arquivos serem entregues, não há resultados empíricos para comparar. `Severity` representa gravidade/impacto entre acidentes registrados; sem dados de exposição ao tráfego, o projeto não estima risco ou probabilidade de acidente.
