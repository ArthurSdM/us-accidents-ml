# Guia de colaboração

## Obter o dataset

Baixe o arquivo `US_Accidents_March23.csv` na página do [dataset US Accidents no Kaggle](https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents?resource=download) e copie-o para a raiz do repositório, no mesmo nível de `prepare_accidents.py`. O CSV bruto é ignorado pelo Git e não deve ser enviado ao GitHub. Para compartilhar os dados preparados com a equipe, use apenas `prepared/modeling.parquet` e `prepared/modeling_contract.json` numa pasta dedicada do Drive.

## Preparar e compartilhar

Mantenha o CSV original apenas no computador do responsável pela preparação. Rode as instruções do README e compartilhe com a equipe somente `prepared/modeling.parquet` e `prepared/modeling_contract.json` numa pasta dedicada do Drive. O CSV original, os Parquets completos de auditoria e quaisquer credenciais permanecem fora do Git e fora dos notebooks compartilhados.

## Treino e resultados

Cada integrante pode criar e executar sua cópia de `notebooks/colab_model_template.ipynb` no Google Colab ou localmente. Se o notebook for criado fora do repositório, coloque a versão executada em `notebooks/` antes de rodar o comparador. Selecione um único `MODEL_KEY` e use o mesmo Parquet e contrato. Não altere as partições, as colunas, a amostragem (sempre nenhuma) nem o protocolo sem combinar com o grupo.

Ao terminar, coloque o JSON criado pelo notebook em `colab_results/`. O arquivo guarda métricas agregadas, configuração, partições e versões das bibliotecas, sem linhas individuais do dataset. O comparador lê os JSONs dessa pasta; ele não abre nem executa notebooks. Rode `python scripts/aggregate_colab_results.py` ou abra `streamlit run app.py`.

Fluxo principal: Drive para o Parquet de modelagem e seu contrato; notebooks individuais versionados em `notebooks/` (executados no Colab ou localmente); JSONs em `colab_results/`; comparação no agregador ou painel. Instale as dependências do projeto com `python -m pip install -r requirements.txt` e as dependências específicas do modelo no ambiente de execução escolhido.

## Regras para uma comparação justa

- Use o mesmo `modeling.parquet` e `modeling_contract.json` que o grupo recebeu.
- Use todas as linhas elegíveis em cada partição; não aplique sampling ou balanceamento na comparação inicial.
- Preserve os anos de validação definidos pelo contrato.
- Ajustes de hiperparâmetros devem ser registrados e decididos usando apenas as validações 2019–2021.
- O teste final de 2022 a março de 2023 só pode ser avaliado depois que modelo e parâmetros estiverem congelados, usando `notebooks/colab_final_test_template.ipynb` uma única vez.
- Não envie o CSV bruto, Parquets completos de auditoria, linhas individuais ou credenciais para o Git ou para o notebook compartilhado.

Se um treino exceder os recursos disponíveis no Colab ou localmente, registre o erro e combine com o grupo uma mudança de parâmetros ou de ambiente; não reduza os dados silenciosamente. Consulte `MODEL_COMPARISON.md` e `contrato_dados.md` para o protocolo completo.
