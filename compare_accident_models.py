"""Controlled model comparison for US_Accidents_March23.csv.

Run from this directory with: python3 compare_accident_models.py
Requires pandas, numpy, scikit-learn, and lightgbm.
"""

from __future__ import annotations

import json
import resource
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.base import clone
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
from sklearn.model_selection import ParameterGrid, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

try:
    from lightgbm import LGBMClassifier
except ImportError as exc:
    raise SystemExit("Install LightGBM first: python3 -m pip install lightgbm") from exc


DATA = Path(__file__).with_name("US_Accidents_March23.csv")
OUT = Path(__file__).with_name("model_comparison_results")
SEED = 2026
SAMPLE_PER_CLASS = 30_000  # bounded, seeded reservoir sample from the 3 GB source
CHUNK_SIZE = 250_000

NUMERIC = [
    "Start_Lat", "Start_Lng", "Distance(mi)", "Temperature(F)", "Wind_Chill(F)",
    "Humidity(%)", "Pressure(in)", "Visibility(mi)", "Wind_Speed(mph)", "Precipitation(in)",
    "start_hour", "start_weekday", "start_month",
]
CATEGORICAL = ["State", "Weather_Condition", "Wind_Direction", "Sunrise_Sunset"]
FLAGS = [
    "Amenity", "Bump", "Crossing", "Give_Way", "Junction", "No_Exit", "Railway",
    "Roundabout", "Station", "Stop", "Traffic_Calming", "Traffic_Signal", "Turning_Loop",
]
USECOLS = ["Severity", "Start_Time", *NUMERIC[:10], *CATEGORICAL, *FLAGS]
METRICS = {
    "macro_f1": lambda y, p: f1_score(y, p, average="macro", zero_division=0),
    "balanced_accuracy": balanced_accuracy_score,
    "accuracy": accuracy_score,
}


def load_stratified_sample(path: Path) -> pd.DataFrame:
    """Reservoir sample each class while scanning the source once in chunks."""
    rng = np.random.default_rng(SEED)
    reservoirs: dict[int, pd.DataFrame] = {}
    for chunk in pd.read_csv(path, usecols=USECOLS, chunksize=CHUNK_SIZE, low_memory=False):
        chunk = chunk.dropna(subset=["Severity", "Start_Time"])
        for label, group in chunk.groupby("Severity", sort=False):
            label = int(label)
            # Random priorities make the retained smallest keys a uniform reservoir.
            group = group.copy()
            group["__sample_key"] = rng.random(len(group))
            pool = reservoirs.get(label)
            reservoirs[label] = (
                group if pool is None else pd.concat([pool, group], ignore_index=True)
            ).nsmallest(SAMPLE_PER_CLASS, "__sample_key")
    if not reservoirs:
        raise ValueError(f"No usable rows found in {path}")
    sample = pd.concat(reservoirs.values(), ignore_index=True).drop(columns="__sample_key")
    sample["Start_Time"] = pd.to_datetime(sample["Start_Time"], errors="coerce")
    sample = sample.dropna(subset=["Start_Time", "Severity"])
    sample["start_hour"] = sample.Start_Time.dt.hour
    sample["start_weekday"] = sample.Start_Time.dt.dayofweek
    sample["start_month"] = sample.Start_Time.dt.month
    sample = sample.drop(columns="Start_Time")
    for col in FLAGS:
        sample[col] = sample[col].map({True: 1, False: 0, "True": 1, "False": 0}).astype("float32")
    for col in CATEGORICAL:
        sample[col] = sample[col].fillna("Missing").astype(str)
    for col in NUMERIC:
        sample[col] = pd.to_numeric(sample[col], errors="coerce")
    sample["Severity"] = sample["Severity"].astype(int)
    print("Sample counts:", sample.Severity.value_counts().sort_index().to_dict())
    return sample


def make_preprocessor(scale: bool) -> ColumnTransformer:
    numeric_steps = [("impute", SimpleImputer(strategy="median"))]
    if scale:
        numeric_steps.append(("scale", StandardScaler()))
    numeric_pipe = Pipeline(numeric_steps)
    categorical_pipe = Pipeline([
        ("impute", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", min_frequency=10)),
    ])
    return ColumnTransformer([
        ("numeric", numeric_pipe, NUMERIC + FLAGS),
        ("categorical", categorical_pipe, CATEGORICAL),
    ])


def candidate_models():
    # Equal 12-candidate search budget and a fixed cap on boosting iterations/forest size.
    grids = {
        "logistic_regression": (LogisticRegression(max_iter=500, solver="saga", random_state=SEED), {
            "model__C": [0.03, 0.3, 3.0], "model__class_weight": [None, "balanced"],
            "model__fit_intercept": [True, False],
        }, True),
        "random_forest": (RandomForestClassifier(n_jobs=-1, random_state=SEED), {
            "model__n_estimators": [150, 300], "model__max_depth": [12, None],
            "model__min_samples_leaf": [1, 5, 15],
        }, False),
        "lightgbm": (LGBMClassifier(
            objective="multiclass", n_jobs=-1, random_state=SEED, verbosity=-1,
            n_estimators=250,
        ), {
            "model__num_leaves": [15, 31, 63], "model__learning_rate": [0.03, 0.08],
            "model__min_child_samples": [20, 80],
        }, False),
    }
    for family, (estimator, grid, scale) in grids.items():
        for params in ParameterGrid(grid):
            yield family, params, Pipeline([
                ("preprocess", make_preprocessor(scale)), ("model", clone(estimator).set_params(**{
                    k.removeprefix("model__"): v for k, v in params.items()
                })),
            ])


def main():
    if not DATA.exists():
        raise SystemExit(f"Dataset not found: {DATA}")
    OUT.mkdir(exist_ok=True)
    sample = load_stratified_sample(DATA)
    X = sample.drop(columns="Severity")
    y = sample["Severity"]
    # One stratified split definition is shared by every candidate; test is held back.
    all_idx = np.arange(len(sample))
    train_val_idx, test_idx = train_test_split(
        all_idx, test_size=0.15, random_state=SEED, stratify=y
    )
    train_idx, val_idx = train_test_split(
        train_val_idx, test_size=0.1764705882, random_state=SEED, stratify=y.iloc[train_val_idx]
    )  # 70/15/15 overall
    X_train, y_train = X.iloc[train_idx], y.iloc[train_idx]
    X_val, y_val = X.iloc[val_idx], y.iloc[val_idx]
    X_test, y_test = X.iloc[test_idx], y.iloc[test_idx]

    records = []
    best = None
    for family, params, pipeline in candidate_models():
        started = time.perf_counter()
        pipeline.fit(X_train, y_train)
        fit_seconds = time.perf_counter() - started
        started = time.perf_counter()
        pred = pipeline.predict(X_val)
        predict_seconds = time.perf_counter() - started
        result = {
            "family": family, "params": {k.removeprefix("model__"): v for k, v in params.items()},
            "fit_seconds": fit_seconds, "validation_predict_seconds": predict_seconds,
            "peak_process_memory_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
            "validation_macro_f1": METRICS["macro_f1"](y_val, pred),
            "validation_balanced_accuracy": METRICS["balanced_accuracy"](y_val, pred),
            "validation_accuracy": METRICS["accuracy"](y_val, pred),
        }
        records.append(result)
        if best is None or result["validation_macro_f1"] > best[0]["validation_macro_f1"]:
            best = (result, pipeline)
        print(json.dumps(result, ensure_ascii=False))

    pd.DataFrame(records).sort_values("validation_macro_f1", ascending=False).to_csv(
        OUT / "validation_results.csv", index=False
    )
    chosen, chosen_pipeline = best
    (OUT / "frozen_selection.json").write_text(json.dumps({
        "selection_metric": "validation_macro_f1", "selected": chosen,
        "sample_per_class_cap": SAMPLE_PER_CLASS, "seed": SEED,
    }, indent=2))

    # Freeze family and parameters above; refit that exact choice on train+validation.
    final = chosen_pipeline
    X_trainval = pd.concat([X_train, X_val])
    y_trainval = pd.concat([y_train, y_val])
    started = time.perf_counter()
    final.fit(X_trainval, y_trainval)
    final_fit_seconds = time.perf_counter() - started
    started = time.perf_counter()
    test_pred = final.predict(X_test)  # the only test-set evaluation
    test_predict_seconds = time.perf_counter() - started
    test_result = {
        "selected_family": chosen["family"], "selected_params": chosen["params"],
        "selection_metric": "validation_macro_f1", "final_fit_seconds": final_fit_seconds,
        "test_predict_seconds": test_predict_seconds,
        "test_macro_f1": METRICS["macro_f1"](y_test, test_pred),
        "test_balanced_accuracy": METRICS["balanced_accuracy"](y_test, test_pred),
        "test_accuracy": METRICS["accuracy"](y_test, test_pred),
    }
    (OUT / "final_test_once.json").write_text(json.dumps(test_result, indent=2))
    print("Final test result:", json.dumps(test_result))


if __name__ == "__main__":
    main()
