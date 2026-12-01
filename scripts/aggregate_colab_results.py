"""Create central comparison tables and charts from notebook result JSONs."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

try:
    from .colab_results import load_result_files, summarize_results
except ImportError:
    from colab_results import load_result_files, summarize_results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("colab_results"))
    parser.add_argument("--output", type=Path, default=Path("outputs"))
    args = parser.parse_args()

    rejected: list[dict[str, str]] = []
    results = load_result_files(args.results, rejected=rejected)
    for item in rejected:
        print(f"Ignorado {item['file']}: {item['reason']}")
    if not results:
        raise SystemExit(f"Nenhum JSON compatível encontrado em {args.results.resolve()}")
    summary, folds = summarize_results(results)
    args.output.mkdir(parents=True, exist_ok=True)
    summary_frame = pd.DataFrame(summary)
    fold_frame = pd.DataFrame(folds)
    summary_frame.to_csv(args.output / "colab_model_comparison.csv", index=False)
    fold_frame.drop(columns=["confusion_matrix", "per_class"]).to_csv(
        args.output / "colab_fold_metrics.csv", index=False
    )

    fig, ax = plt.subplots(figsize=(10, max(4, 0.55 * len(summary_frame))))
    plot = summary_frame.sort_values("macro_f1_mean")
    ax.barh(plot["model"], plot["macro_f1_mean"], color="#3569a8")
    ax.set_xlim(0, 1)
    ax.set_xlabel("F1 macro médio nas validações temporais")
    ax.set_title("Comparação dos modelos")
    ax.grid(axis="x", alpha=0.2)
    fig.tight_layout()
    fig.savefig(args.output / "colab_macro_f1_comparison.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5))
    for model, group in fold_frame.groupby("model", sort=False):
        group = group.sort_values("validation_year")
        ax.plot(group["validation_year"], group["macro_f1"], marker="o", label=model)
    ax.set_ylim(0, 1)
    ax.set_xticks([2019, 2020, 2021])
    ax.set_xlabel("Ano de validação")
    ax.set_ylabel("F1 macro")
    ax.set_title("Estabilidade do F1 macro entre períodos")
    ax.legend(loc="best", fontsize="small")
    ax.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig(args.output / "colab_macro_f1_by_year.png", dpi=160)
    plt.close(fig)

    print(f"Modelos comparados: {len(summary_frame)}")
    print(f"Tabelas e gráficos salvos em {args.output.resolve()}")
    print(summary_frame[["model", "macro_f1_mean", "macro_f1_std", "balanced_accuracy_mean"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
