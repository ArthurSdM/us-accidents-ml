Coloque aqui somente os JSONs padronizados de validação temporal exportados
pelos notebooks do Google Colab. Eles devem conter os três períodos (2019,
2020 e 2021), sem amostragem, métricas por classe, matrizes de confusão,
parâmetros, tempos, pico de memória, contrato e versões do ambiente. Não
inclua linhas individuais do dataset.

O agregador e o painel analisam estes arquivos; não treinam modelos. Não
conclua qual modelo venceu antes de receber JSONs reais. O resultado do teste
final pertence à pasta separada `colab_final_test/` e só pode ser gerado uma
vez após registrar o congelamento do modelo e dos parâmetros.
