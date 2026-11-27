"""Majority baseline and reference classifier for US Accidents March 2023.

Run: python3 reference_pipeline.py [path/to/US_Accidents_March23.csv]
Outputs: outputs/reference_metrics.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SEED = 42
TEST_SIZE = 0.20
TARGET = "Severity"
NUMERIC = [
    "Start_Lat", "Start_Lng", "Distance(mi)", "Temperature(F)",
    "Wind_Chill(F)", "Humidity(%)", "Pressure(in)", "Visibility(mi)",
    "Wind_Speed(mph)", "Precipitation(in)",
]
CATEGORICAL = [
    "Source", "State", "Timezone", "Weather_Condition", "Wind_Direction",
    "Sunrise_Sunset", "Civil_Twilight", "Nautical_Twilight",
    "Astronomical_Twilight", "Amenity", "Bump", "Crossing", "Give_Way",
    "Junction", "No_Exit", "Railway", "Roundabout", "Station", "Stop",
    "Traffic_Calming", "Traffic_Signal", "Turning_Loop",
]
RAW_COLUMNS = [TARGET, "Start_Time", *NUMERIC, *CATEGORICAL]


def load_data(path: Path) -> pd.DataFrame:
    # Read only approved predictor fields, with compact dtypes for this large CSV.
    frame = pd.read_csv(path, usecols=RAW_COLUMNS, low_memory=False)
    frame[TARGET] = pd.to_numeric(frame[TARGET], errors="coerce")
    frame = frame.dropna(subset=[TARGET]).copy()
    frame[TARGET] = frame[TARGET].astype("int8")
    start = pd.to_datetime(frame.pop("Start_Time"), errors="coerce")
    frame["Start_Hour"] = start.dt.hour.astype("float32")
    frame["Start_Weekday"] = start.dt.dayofweek.astype("float32")
    frame["Start_Month"] = start.dt.month.astype("float32")
    return frame


def make_pipeline() -> Pipeline:
    numeric = Pipeline([
        ("impute", SimpleImputer(strategy="median", add_indicator=True)),
        ("scale", StandardScaler()),
    ])
    categorical = Pipeline([
        ("impute", SimpleImputer(strategy="most_frequent")),
        ("encode", OneHotEncoder(handle_unknown="ignore", min_frequency=50,
                                 sparse_output=True, dtype=np.float32)),
    ])
    prep = ColumnTransformer([
        ("numeric", numeric, NUMERIC + ["Start_Hour", "Start_Weekday", "Start_Month"]),
        ("categorical", categorical, CATEGORICAL),
    ], sparse_threshold=1.0)
    return Pipeline([
        ("preprocess", prep),
        ("classifier", LogisticRegression(
            class_weight="balanced", max_iter=300, solver="saga",
            random_state=SEED, n_jobs=-1,
        )),
    ])


def main() -> None:
    csv_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("US_Accidents_March23.csv")
    data = load_data(csv_path)
    X = data.drop(columns=TARGET)
    y = data[TARGET]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=SEED, stratify=y,
    )
    labels = sorted(int(v) for v in y.unique())

    # The baseline predicts the most frequent training class for every test row.
    majority = int(y_train.value_counts().idxmax())
    baseline_pred = np.full(len(y_test), majority, dtype=np.int8)
    model = make_pipeline()
    model.fit(X_train, y_train)  # all learned preprocessing is fitted on training rows only
    model_pred = model.predict(X_test)

    def summarize(pred: np.ndarray) -> dict:
        return {
            "accuracy": float(accuracy_score(y_test, pred)),
            "f1_macro": float(f1_score(y_test, pred, labels=labels, average="macro", zero_division=0)),
            "recall_by_class": {
                str(label): float(value) for label, value in zip(
                    labels, recall_score(y_test, pred, labels=labels, average=None, zero_division=0)
                )
            },
            "confusion_matrix": confusion_matrix(y_test, pred, labels=labels).tolist(),
        }

    result = {
        "dataset": str(csv_path),
        "target": TARGET,
        "class_labels": labels,
        "split": {"method": "stratified random holdout", "train_fraction": 1 - TEST_SIZE,
                  "test_fraction": TEST_SIZE, "random_state": SEED},
        "majority_class": majority,
        "baseline": summarize(baseline_pred),
        "reference_pipeline": summarize(model_pred),
    }
    out = Path("outputs")
    out.mkdir(exist_ok=True)
    dest = out / "reference_metrics.json"
    dest.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    print(f"\nSaved metrics to {dest}")


if __name__ == "__main__":
    main()
