"""Load and summarize standardized results produced by training notebooks."""

from __future__ import annotations

import json
from pathlib import Path
from statistics import mean, pstdev
from typing import Any


EXPECTED_FOLDS = ["validation_2019", "validation_2020", "validation_2021"]
RESULT_SCHEMA_VERSION = 1


def load_result_files(
    directory: str | Path,
    *,
    rejected: list[dict[str, str]] | None = None,
) -> list[dict[str, Any]]:
    """Read every compatible JSON and collect incompatible files for review."""
    root = Path(directory)
    if not root.exists():
        return []
    local_contract_path = root.parent / "prepared" / "modeling_contract.json"
    expected_contract_version = None
    expected_features = None
    if local_contract_path.is_file():
        local_contract = json.loads(local_contract_path.read_text(encoding="utf-8"))
        expected_contract_version = local_contract["contract_version"]
        expected_features = tuple(local_contract["feature_columns"])
    results = []
    for path in sorted(root.glob("*.json")):
        try:
            result = json.loads(path.read_text(encoding="utf-8"))
            validate_result(
                result,
                path,
                expected_contract_version=expected_contract_version,
                expected_features=expected_features,
            )
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            if rejected is None:
                raise
            rejected.append({"file": path.name, "reason": str(exc)})
            continue
        result["_filename"] = path.name
        results.append(result)
    return results


def validate_result(
    result: dict[str, Any],
    source: Path | str = "result",
    *,
    expected_contract_version: int | None = None,
    expected_features: tuple[str, ...] | None = None,
) -> None:
    if not isinstance(result, dict):
        raise ValueError(f"{source}: o JSON deve conter um objeto na raiz")
    required = {
        "schema_version", "model_name", "model_key", "contract_version",
        "split_strategy", "sampling", "feature_columns", "fold_results", "runtime",
    }
    missing = required - set(result)
    if missing:
        raise ValueError(f"{source}: campos ausentes no resultado: {', '.join(sorted(missing))}")
    if result["schema_version"] != RESULT_SCHEMA_VERSION:
        raise ValueError(f"{source}: schema_version incompatível ({result['schema_version']})")
    if not isinstance(result["runtime"], dict):
        raise ValueError(f"{source}: runtime deve ser um objeto com informações do ambiente")
    platform = result["runtime"].get("platform")
    if not isinstance(platform, str) or not platform.strip():
        raise ValueError(f"{source}: runtime.platform deve identificar o ambiente de execução")
    if expected_contract_version is not None and result["contract_version"] != expected_contract_version:
        raise ValueError(
            f"{source}: contrato v{result['contract_version']} não corresponde ao contrato local v{expected_contract_version}"
        )
    if expected_features is not None and tuple(result["feature_columns"]) != expected_features:
        raise ValueError(f"{source}: colunas não correspondem ao contrato local")
    if result["split_strategy"] != "expanding_temporal_validation":
        raise ValueError(f"{source}: estratégia de partição incompatível")
    if result["sampling"] != "none":
        raise ValueError(f"{source}: a comparação principal exige todos os registros")
    folds = [fold.get("name") for fold in result["fold_results"]]
    if folds != EXPECTED_FOLDS:
        raise ValueError(f"{source}: esperado {EXPECTED_FOLDS}, encontrado {folds}")
    for fold in result["fold_results"]:
        metrics = fold.get("metrics", {})
        if "macro_f1" not in metrics or "per_class" not in metrics or "confusion_matrix" not in metrics:
            raise ValueError(f"{source}: métricas incompletas em {fold.get('name')}")


def summarize_results(results: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return mean/std summary by model and one row per temporal validation fold."""
    if not results:
        return [], []
    contract_versions = {result["contract_version"] for result in results}
    features = {tuple(result["feature_columns"]) for result in results}
    if len(contract_versions) != 1 or len(features) != 1:
        raise ValueError("Os resultados usam contratos ou listas de colunas diferentes.")

    summary_rows = []
    fold_rows = []
    for result in results:
        model = result["model_name"]
        fold_metrics = [fold["metrics"] for fold in result["fold_results"]]
        macro = [float(metric["macro_f1"]) for metric in fold_metrics]
        summary = {
            "model_key": result["model_key"],
            "model": model,
            "execution_platform": result["runtime"]["platform"],
            "macro_f1_mean": mean(macro),
            "macro_f1_std": pstdev(macro),
            "accuracy_mean": mean(float(m["accuracy"]) for m in fold_metrics),
            "balanced_accuracy_mean": mean(float(m["balanced_accuracy"]) for m in fold_metrics),
            "fit_seconds_mean": mean(float(f["fit_seconds"]) for f in result["fold_results"]),
            "predict_seconds_mean": mean(float(f["predict_seconds"]) for f in result["fold_results"]),
            "peak_rss_mb_mean": mean(float(f["peak_rss_mb"]) for f in result["fold_results"]),
            "peak_rss_mb_max": max(float(f["peak_rss_mb"]) for f in result["fold_results"]),
            "contract_version": result["contract_version"],
        }
        for label in ("1", "2", "3", "4"):
            recalls = [float(m["per_class"][label]["recall"]) for m in fold_metrics]
            summary[f"recall_class_{label}_mean"] = mean(recalls)
        summary_rows.append(summary)
        for fold, metrics in zip(result["fold_results"], fold_metrics):
            fold_rows.append({
                "model_key": result["model_key"], "model": model,
                "fold": fold["name"], "validation_year": fold["validation_year"],
                "train_rows": fold["train_rows"], "validation_rows": fold["validation_rows"],
                "macro_f1": metrics["macro_f1"], "accuracy": metrics["accuracy"],
                "balanced_accuracy": metrics["balanced_accuracy"],
                "fit_seconds": fold["fit_seconds"], "predict_seconds": fold["predict_seconds"],
                "confusion_matrix": metrics["confusion_matrix"],
                "per_class": metrics["per_class"],
            })
    summary_rows.sort(key=lambda row: row["macro_f1_mean"], reverse=True)
    return summary_rows, fold_rows
