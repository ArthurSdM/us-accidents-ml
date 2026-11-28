# Guia de colaboração

## Preparar e compartilhar

Mantenha o CSV original apenas no computador do responsável pela preparação. Rode as instruções do README e compartilhe com a equipe somente `prepared/modeling.parquet` e `prepared/modeling_contract.json` numa pasta dedicada do Drive. O CSV original, os Parquets completos de auditoria e quaisquer credenciais permanecem fora do Git e fora dos notebooks compartilhados.

## Treino e resultados

Cada integrante deve criar sua própria cópia de `notebooks/colab_model_template.ipynb`, selecionar um único `MODEL_KEY` e rodar o notebook com o mesmo Parquet e contrato. Não altere as partições, as colunas, a amostragem (sempre nenhuma) nem o protocolo sem combinar com o grupo. O treino ocorre no Colab; o repositório local não executa modelos.

Ao terminar, envie o JSON criado em `colab_results/`. O arquivo guarda métricas agregadas, configuração, partições e versões das bibliotecas, sem linhas individuais do dataset. O responsável copia os JSONs para a pasta local homônima e roda `python scripts/aggregate_colab_results.py` ou abre `streamlit run app.py`.

Este é o fluxo principal vigente: Drive para o Parquet de modelagem e seu contrato; cópia individual do notebook comum para cada integrante; JSONs agregados para o painel central. MLflow e o registrador JSONL local não são usados nessa etapa. Seus arquivos existentes permanecem preservados como recursos opcionais/históricos; não envie métricas por esses meios.

## Regras para uma comparação justa

- Use o mesmo `modeling.parquet` e `modeling_contract.json` que o grupo recebeu.
- Use todas as linhas elegíveis em cada partição; não aplique sampling ou balanceamento na comparação inicial.
- Preserve os anos de validação definidos pelo contrato.
- Ajustes de hiperparâmetros devem ser registrados e decididos usando apenas as validações 2019–2021.
- O teste final de 2022 a março de 2023 só pode ser avaliado depois que modelo e parâmetros estiverem congelados, usando `notebooks/colab_final_test_template.ipynb` uma única vez.
- Não envie o CSV bruto, Parquets completos de auditoria, linhas individuais ou credenciais para o Git ou para o notebook compartilhado.

Se um treino exceder o limite do Colab, registre o erro e combine com o grupo uma mudança de parâmetros ou de ambiente; não reduza os dados silenciosamente. Consulte `MODEL_COMPARISON.md` e `docs/contrato_dados.md` para o protocolo completo.
