"""Local fitting was removed from the project workflow.

Train the reference baseline in ``notebooks/colab_model_template.ipynb`` by
setting ``MODEL_KEY = 'majority_baseline'``. This local entry point intentionally
does not fit a model.
"""

if __name__ == "__main__":
    raise SystemExit(
        "Treinos são executados no Google Colab. Abra "
        "notebooks/colab_model_template.ipynb e escolha MODEL_KEY='majority_baseline'."
    )
