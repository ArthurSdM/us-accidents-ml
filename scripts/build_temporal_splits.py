#!/usr/bin/env python3
"""Legacy entry point retained to prevent accidental index regeneration.

Temporal partitions are now applied by the shared Colab notebooks from
prepared/modeling_contract.json and prepared/modeling.parquet. The former
CSV row index with IDs is legacy material and must not be regenerated.
"""

raise SystemExit(
    "Este gerador foi aposentado. Use notebooks/colab_model_template.ipynb "
    "para validação e notebooks/colab_final_test_template.ipynb somente "
    "depois de congelar o modelo."
)
