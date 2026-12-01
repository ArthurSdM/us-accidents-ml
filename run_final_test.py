"""Run the one-time reserved LightGBM test locally from the v2 modeling contract."""

from __future__ import annotations

import json
import platform
import resource
import sys
import time
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from statistics import mean
from typing import Any

import duckdb
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
)

from scripts.colab_results import validate_result


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "prepared" / "modeling.parquet"
CONTRACT_PATH = ROOT / "prepared" / "modeling_contract.json"
VALIDATION_PATH = ROOT / "colab_results" / "lightgbm_local.json"
OUTPUT_DIR = ROOT / "colab_final_test"
FREEZE_PATH = OUTPUT_DIR / "lightgbm_freeze.json"
FINAL_PATH = OUTPUT_DIR / "lightgbm_final_test.json"
LABELS = [1, 2, 3, 4]


def peak_rss_mb() -> float:
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # macOS reports bytes; Linux reports KiB.
    return round(value / (1024 * 1024) if platform.system() == "Darwin" else value / 1024, 1)


def package_version(name: str) -> str:
    try:
        return version(name)
    except PackageNotFoundError:
        return "not installed"


def prepare_features(train: pd.DataFrame, test: pd.DataFrame, contract: dict[str, Any]):
    features = contract["feature_columns"]
    numeric = contract["numeric_columns"]
    categorical = contract["categorical_columns"]
    boolean = contract["boolean_columns"]
    train = train[features].copy()
    test = test[features].copy()

    # Match the LightGBM validation pipeline: native pandas categories, no one-hot encoding.
    for column in numeric:
        train[column] = pd.to_numeric(train[column], errors="coerce").astype("float32")
        test[column] = pd.to_numeric(test[column], errors="coerce").astype("float32")
    for column in boolean:
        train[column] = train[column].astype("float32")
        test[column] = test[column].astype("float32")
    for column in categorical:
        categories = pd.Index(train[column].dropna().astype(str).unique())
        train_values = train[column].astype("string")
        test_values = test[column].astype("string")
        # Categories absent from training become NaN, as they did in validation.
        test_values = test_values.where(test_values.isna() | test_values.isin(categories))
        train[column] = pd.Categorical(train_values, categories=categories)
        test[column] = pd.Categorical(test_values, categories=categories)
    return train, test


def evaluate(y_true: pd.Series, y_pred: np.ndarray) -> dict[str, Any]:
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=LABELS, zero_division=0
    )
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, labels=LABELS, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(y_true, y_pred, labels=LABELS, average="weighted", zero_division=0)),
        "per_class": {
            str(label): {
                "precision": float(p), "recall": float(r), "f1": float(score), "support": int(n)
            }
            for label, p, r, score, n in zip(LABELS, precision, recall, f1, support)
        },
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=LABELS).tolist(),
    }


def main() -> int:
    for path in (DATA_PATH, CONTRACT_PATH, VALIDATION_PATH):
        if not path.is_file():
            raise SystemExit(f"Required input not found: {path}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    existing = sorted(OUTPUT_DIR.glob("*_final_test.json"))
    if existing:
        names = ", ".join(path.name for path in existing)
        raise SystemExit(f"Final test already recorded ({names}); refusing to evaluate the holdout again.")

    contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    validation = json.loads(VALIDATION_PATH.read_text(encoding="utf-8"))
    validate_result(
        validation,
        VALIDATION_PATH,
        expected_contract_version=contract["contract_version"],
        expected_features=tuple(contract["feature_columns"]),
    )
    if validation["model_key"] != "lightgbm":
        raise SystemExit("Validation JSON is not the LightGBM run.")

    params = validation["parameters"]
    allowed = {"objective", "n_estimators", "learning_rate", "num_leaves", "class_weight", "random_state", "n_jobs"}
    if set(params) != allowed:
        raise SystemExit(f"Unexpected LightGBM parameter set: {sorted(params)}")
    fold_scores = [float(fold["metrics"]["macro_f1"]) for fold in validation["fold_results"]]
    freeze = {
        "record_type": "model_freeze_before_single_final_test",
        "model_key": "lightgbm",
        "model_name": validation["model_name"],
        "contract_version": contract["contract_version"],
        "feature_columns": contract["feature_columns"],
        "parameters": params,
        "preprocessing": validation["preprocessing"],
        "selection_basis": "User selected LightGBM before opening the final holdout; parameters and preprocessing copied from the compatible validation JSON.",
        "validation_macro_f1": {
            "2019": fold_scores[0], "2020": fold_scores[1], "2021": fold_scores[2],
            "mean": mean(fold_scores),
        },
        "frozen_at_local": datetime.now().astimezone().isoformat(),
        "final_test_period": contract["temporal_validation"]["final_test"],
    }
    if FREEZE_PATH.exists():
        previous = json.loads(FREEZE_PATH.read_text(encoding="utf-8"))
        comparable_keys = ("model_key", "contract_version", "feature_columns", "parameters", "preprocessing")
        if any(previous.get(key) != freeze.get(key) for key in comparable_keys):
            raise SystemExit(f"Existing freeze record differs from the requested LightGBM configuration: {FREEZE_PATH}")
    else:
        FREEZE_PATH.write_text(json.dumps(freeze, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    final_spec = contract["temporal_validation"]["final_test"]
    train_end = int(final_spec["train_end_year_exclusive"])
    start_yyyymm = int(final_spec["start"][:4] + final_spec["start"][5:7])
    end_yyyymm = int(final_spec["end_exclusive"][:4] + final_spec["end_exclusive"][5:7])
    target = contract["target"]
    features = contract["feature_columns"]
    columns_sql = ", ".join('"' + col.replace('"', '""') + '"' for col in [target, *features])
    parquet_sql = str(DATA_PATH).replace("'", "''")
    train_sql = (
        f"SELECT {columns_sql} FROM read_parquet('{parquet_sql}') "
        f"WHERE start_year < {train_end} AND {target} IS NOT NULL"
    )
    test_sql = (
        f"SELECT {columns_sql} FROM read_parquet('{parquet_sql}') "
        f"WHERE (CAST(start_year AS INTEGER) * 100 + CAST(start_month AS INTEGER)) >= {start_yyyymm} "
        f"AND (CAST(start_year AS INTEGER) * 100 + CAST(start_month AS INTEGER)) < {end_yyyymm} "
        f"AND {target} IS NOT NULL"
    )

    print("Frozen configuration recorded before test.", flush=True)
    print("Loading all labeled training and final-test rows from the Parquet…", flush=True)
    con = duckdb.connect()
    train = con.execute(train_sql).df()
    test = con.execute(test_sql).df()
    con.close()
    if train.empty or test.empty:
        raise SystemExit("Training or final test partition is empty; check the Parquet and contract.")
    y_train = train.pop(target).astype("int8")
    y_test = test.pop(target).astype("int8")
    print(f"Rows: train={len(y_train):,}; final test={len(y_test):,}.", flush=True)
    x_train, x_test = prepare_features(train, test, contract)
    del train, test

    model = lgb.LGBMClassifier(**params, verbosity=-1)
    started = time.perf_counter()
    model.fit(x_train, y_train, categorical_feature=contract["categorical_columns"])
    fit_seconds = time.perf_counter() - started
    print(f"Fit complete in {fit_seconds / 60:.1f} min; predicting reserved period…", flush=True)
    started = time.perf_counter()
    predictions = np.asarray(model.predict(x_test)).reshape(-1).astype("int8")
    predict_seconds = time.perf_counter() - started
    metrics = evaluate(y_test, predictions)

    result = {
        "schema_version": 1,
        "result_type": "single_final_test_after_model_freeze",
        "model_key": "lightgbm",
        "model_name": validation["model_name"],
        "contract_version": contract["contract_version"],
        "dataset_rows": contract["dataset_rows"],
        "split_strategy": "train_before_2022_then_test_2022_to_2023_03",
        "sampling": "none",
        "primary_metric": "macro_f1",
        "feature_columns": features,
        "parameters": params,
        "preprocessing": validation["preprocessing"],
        "train_rows": int(len(y_train)),
        "test_rows": int(len(y_test)),
        "test_period": {"start_inclusive": final_spec["start"], "end_exclusive": final_spec["end_exclusive"]},
        "fit_seconds": round(fit_seconds, 3),
        "predict_seconds": round(predict_seconds, 3),
        "peak_rss_mb": peak_rss_mb(),
        "metrics": metrics,
        "runtime": {
            "platform": f"Local {platform.system()}",
            "python": platform.python_version(),
            "duckdb": package_version("duckdb"),
            "pandas": package_version("pandas"),
            "lightgbm": package_version("lightgbm"),
            "numpy": package_version("numpy"),
            "scikit_learn": package_version("scikit-learn"),
        },
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    # Write atomically so a partial JSON cannot be mistaken for a completed final test.
    temp_path = FINAL_PATH.with_suffix(".json.tmp")
    temp_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp_path.replace(FINAL_PATH)
    print(f"Final test complete. Macro F1: {metrics['macro_f1']:.4f}", flush=True)
    print(f"Result: {FINAL_PATH}", flush=True)
    print(f"Freeze record: {FREEZE_PATH}", flush=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Final test failed: {exc}", file=sys.stderr)
        raise
