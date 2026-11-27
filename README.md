# US Accidents — preparação e análise reproduzível

Este projeto prepara e explora localmente o dataset US Accidents March 2023. O CSV original tem cerca de 3 GB, permanece intacto e não deve ser versionado nem publicado.

## Estrutura

- `prepare_accidents.py`: prepara Parquet tipado e gera relatório completo de qualidade.
- `compare_accident_models.py` / `MODEL_COMPARISON.md`: comparação controlada com busca de hiperparâmetros e teste final reservado.
- `app.py`: painel local Streamlit/Plotly de distribuição, ausências e comparação de modelos.
- `scripts/gerar_relatorio.py`: gráficos PNG estáticos como alternativa ao painel.
- `docs/`: relatório de qualidade, contrato da análise, protocolo de experimentos e conclusão.

## Reproduzir

Use Python 3.14, conforme `pyproject.toml`, e instale as dependências:

```sh
python3 -m pip install -r requirements.txt
```

Coloque uma cópia autorizada do CSV neste diretório com o nome `US_Accidents_March23.csv`, ou defina `US_ACCIDENTS_CSV` para indicar outro caminho local. Não envie o CSV para o Git nem para um serviço de hospedagem.

```sh
# Auditoria completa e preparação tipada
python3 prepare_accidents.py US_Accidents_March23.csv --output-dir prepared

# Painel interativo local
streamlit run app.py

# Gráficos estáticos agregados
python3 scripts/gerar_relatorio.py --saida outputs --amostra 50000

# Busca controlada de modelos; ver protocolo antes da execução
python3 compare_accident_models.py
```

O painel e o gerador de figuras leem o CSV em uma passagem para obter uma amostra uniforme reprodutível (semente padrão 42); essa leitura pode levar alguns minutos. `prepare_accidents.py` gera `prepared/report.json` com contagens exatas e verificações, além dos Parquet locais. A busca comparativa completa pode levar mais tempo; seus resultados ficam em `model_comparison_results/`. Saídas geradas e dados brutos são excluídos do Git.

## Contrato do arquivo de origem

O cabeçalho esperado contém as 46 colunas da edição March 2023 na ordem declarada em `prepare_accidents.py`. Cabeçalho diferente interrompe a preparação. Cada linha de origem é preservada. `source.parquet` mantém valores textuais da fonte e `prepared.parquet` converte os campos tipados; ausências e falhas de conversão são relatadas, não corrigidas silenciosamente. Consulte [docs/contrato_dados.md](docs/contrato_dados.md) e [docs/relatorio_qualidade.md](docs/relatorio_qualidade.md).

Antes de divulgar resultados, revise agregações para evitar detalhamento de locais, descrições, IDs ou coordenadas precisas. Não publique o CSV bruto.
