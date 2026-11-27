# Partições temporais comuns

Este diretório define a divisão temporal compartilhada do projeto. O CSV bruto permanece intacto. `split_index.csv.gz` contém, para cada linha original, `ID`, `Start_Time`, `Severity` e ano, para auditar e reconstruir as partições sem copiar os 3 GB de atributos.

## Cortes

Todos os intervalos são semiabertos: início incluído, fim excluído. Use `Start_Time` como registrado na base.

| Rodada | Treino | Avaliação |
|---|---|---|
| Validação 2019 | antes de 2019-01-01 | 2019-01-01 a 2020-01-01 |
| Validação 2020 | antes de 2020-01-01 | 2020-01-01 a 2021-01-01 |
| Validação 2021 | antes de 2021-01-01 | 2021-01-01 a 2022-01-01 |
| Teste final | antes de 2022-01-01 | 2022-01-01 a 2023-04-01 |

As validações são progressivas: o treino cresce a cada rodada. A seleção de modelos e qualquer ajuste ficam restritos às três validações. O teste recebe somente uma auditoria de contagem e prevalência neste manifesto; não deve orientar treino, pré-processamento, hiperparâmetros, limiares ou seleção de modelo. Não reequilibre validação ou teste.

## Auditoria calculada

O arquivo `temporal_split_manifest.json` traz contagens e prevalência das classes `Severity` em cada janela, além das contagens por ano e mês. O CSV tem **7.728.394 linhas**, sem `Start_Time` ausente ou inválido. O período final contém 2.009.085 casos: 1.762.452 em 2022 e 246.633 entre janeiro e março de 2023. A distribuição de classes muda bastante entre anos; mantenha as métricas por classe e reporte essa mudança ao comparar resultados.

## Recriar

Com o CSV original neste diretório raiz e Python 3.12+, instale a dependência fixada e execute:

```bash
python -m pip install -r requirements-splits.txt
python scripts/build_temporal_splits.py
```

O script faz leitura em blocos e recria o índice comprimido e o manifesto. Não faça imputação, codificação, seleção de atributos nem reamostragem nesta etapa; essas operações pertencem ao pipeline de cada modelo e devem ser ajustadas somente no treino da rodada correspondente.
