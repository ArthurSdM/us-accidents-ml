# Contrato de dados

## Fonte e expectativa

- Arquivo local esperado: `US_Accidents_March23.csv` (ou caminho configurado em `US_ACCIDENTS_CSV`).
- Formato: CSV UTF-8, cabeçalho presente, vírgula como separador; campos vazios são tratados como ausentes.
- Origem esperada: edição US Accidents March 2023. O projeto não redistribui o arquivo; obtenha-o por fonte autorizada e valide os termos aplicáveis.
- O código seleciona dez entre as 46 colunas disponíveis. Coluna ausente causa erro explícito.

## Campos usados

| Campo | Papel | Tipo esperado | Tratamento |
|---|---|---|---|
| `Severity` | Alvo | Inteiro categórico (classes observadas) | Conversão numérica; linhas sem alvo são removidas do ajuste |
| `Start_Lat`, `Start_Lng` | Preditores | Decimal | Conversão numérica; mediana imputada no treino |
| `Distance(mi)` | Preditor | Decimal, milhas | Conversão numérica; mediana imputada no treino |
| `Temperature(F)`, `Humidity(%)` | Preditores | Decimal | Conversão numérica; mediana imputada no treino |
| `Weather_Condition` | Preditor | Texto/categoria | Ausências imputadas pela categoria mais frequente no treino; one-hot |
| `State` | Preditor | Código/abreviação textual | Ausências imputadas pela categoria mais frequente no treino; one-hot |
| `Sunrise_Sunset` | Preditor | Categoria textual | Ausências imputadas pela categoria mais frequente no treino; one-hot |
| `Start_Time` | Selecionado para exploração de tipo, atualmente não usado no modelo | Data/hora textual | Sem parsing nesta demonstração |

## Qualidade, segurança e limites

O carregador faz amostragem uniforme por reservatório de uma passagem e converte strings vazias em ausentes. A taxa de ausências é estimada nessa amostra. Não são impostas regras de intervalo para coordenadas, distância, clima ou horário, nem garantidas unicidade de `ID`, validade de timezone, consistência entre início/fim ou representatividade da amostra. Essas verificações devem ser acrescentadas antes de uso operacional.

O CSV pode conter informação potencialmente identificável ou sensível em combinação, inclusive geolocalização precisa e texto descritivo. O alvo e as colunas de texto livre/ID não são exibidos nem exportados. Mantenha o CSV local e fora do controle de versão; publique apenas agregados revisados.

## Preparação integral com DuckDB (versão 1)

O utilitário `prepare_accidents.py` implementa uma preparação integral do CSV
para Parquet, separada da amostragem usada na análise exploratória. O cabeçalho
deve corresponder às 46 colunas conhecidas, em sua ordem original; divergências
interrompem a execução. Cada campo é lido primeiro como texto para evitar
inferência por amostragem e preservar os valores originais. A saída
`source.parquet` mantém inclusive as células vazias; `prepared.parquet` contém
campos tipados segundo o mapa explícito do utilitário. Datas e números usam
conversão tolerante: campos vazios ficam NULL, valores não conversíveis também
ficam NULL e são contados em `report.json`. Indicadores aceitam os literais
true/false sem distinção de caixa; outros valores não vazios são reportados.

Nenhuma linha é filtrada. IDs repetidos, linhas exatamente duplicadas,
ausências, falhas de conversão e extremos são apenas registrados. Não se
declaram intervalos válidos nem se corrigem outliers por não haver evidência
de domínio suficiente. Para executar, instale `duckdb>=1.2,<2` e rode:

```sh
python3 prepare_accidents.py US_Accidents_March23.csv --output-dir prepared
```

O caminho de entrada pode ser substituído pelo primeiro argumento. CSV e
Parquet gerados são excluídos do Git. Consulte `README.md` para os artefatos
criados e a opção de limitar o número de threads.
