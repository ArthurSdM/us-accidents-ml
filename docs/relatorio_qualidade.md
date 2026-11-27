# Relatório de qualidade e visualização

## Escopo

Este projeto oferece uma inspeção exploratória e uma comparação didática de modelos para o dataset US Accidents (March 2023). O arquivo disponível no diretório de trabalho chama-se `US_Accidents_March23.csv`, tem aproximadamente 3,06 GB e apresenta 46 colunas. O painel e os gráficos usam uma amostra aleatória por reservatório, configurável e reprodutível. Os valores mostrados são estimativas da amostra, não uma auditoria exaustiva do arquivo.

## Verificações implementadas

- Presença das dez colunas necessárias para a análise; o processo falha com indicação das colunas faltantes.
- Conversão numérica tolerante a valores inválidos para severidade, coordenadas, distância, temperatura e umidade.
- Contagem de ausências na amostra para os campos selecionados.
- Distribuição observada de `Severity` na amostra.
- Imputação de variáveis numéricas e categóricas ajustada apenas no conjunto de treino, dentro de um pipeline.
- Comparação com divisão estratificada treino/validação (75/25), semente 42 e métricas de acurácia e F1 macro.

## Leitura dos gráficos

O modo interativo é `streamlit run app.py`. Para relatório ou ambiente sem servidor, rode `python scripts/gerar_relatorio.py --saida outputs --amostra 50000`; depois insira os gráficos abaixo em um editor Markdown que suporte imagens locais ou anexe os PNGs ao relatório:

![Distribuição da severidade](../outputs/distribuicao_severidade.png)

![Ausências por campo](../outputs/ausencias.png)

![Comparação exploratória de modelos](../outputs/comparacao_modelos.png)

Os arquivos são gerados localmente e ignorados pelo Git. A execução também registra `metricas_modelos.csv`, que deve ser revisado antes de citar resultados.

## Limitações e controles

- Ausências, proporções e métricas dependem da amostra e da edição exata do CSV. Para relatório formal, registre contagens, semente, tamanho amostral e versões das bibliotecas.
- A validação aleatória pode misturar períodos, locais e eventos correlacionados entre treino e validação; os resultados não estimam desempenho futuro nem causalidade. Uma avaliação robusta exigiria separação temporal ou geográfica e análise de desbalanceamento.
- Acurácia pode mascarar desempenho fraco nas classes minoritárias; F1 macro dá peso igual às classes observadas, mas não elimina viés de amostragem ou de rótulo.
- Algumas categorias raras são agrupadas pelo `OneHotEncoder` (`min_frequency=10`); valores de predição fora do treino são tolerados.
- Não há validação externa do significado dos campos nem deduplicação/checagem de consistência temporal ou espacial nesta demonstração.
- Para auditoria completa, execute `python prepare_accidents.py US_Accidents_March23.csv --output-dir prepared`. Esse fluxo gera `prepared/report.json` com contagem total, esquema tipado, ausências, problemas de conversão e verificações adicionais; conserva as linhas e não corrige silenciosamente valores incertos.
- O CSV contém coordenadas, localidades, descrições e identificadores. Não exporte linhas nem publique o CSV. Reveja saídas agregadas para evitar detalhamento excessivo ou reidentificação.

## Resultado desta versão

Não há métricas de amostra registradas nesta versão. Gere os gráficos localmente e transcreva os números observados no registro de experimentos antes de apresentar conclusões quantitativas. O relatório JSON da preparação completa também não foi gerado aqui.
