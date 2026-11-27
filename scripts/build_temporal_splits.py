#!/usr/bin/env python3
"""Build the shared temporal split index and class-count manifest.

Reads the untouched US_Accidents_March23.csv in streaming mode. It writes a
compact row index (ID, Start_Time, Severity, temporal bucket) rather than
duplicating the 3 GB source. Modelers filter the agreed date ranges below;
all preprocessing is fit on the corresponding training window only.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "US_Accidents_March23.csv"
OUT_DIR = ROOT / "data" / "splits"
INDEX = OUT_DIR / "split_index.csv.gz"
MANIFEST = OUT_DIR / "temporal_split_manifest.json"

SPLITS = {
    "validation_2019": {"train_start": None, "train_end": "2019-01-01", "eval_start": "2019-01-01", "eval_end": "2020-01-01"},
    "validation_2020": {"train_start": None, "train_end": "2020-01-01", "eval_start": "2020-01-01", "eval_end": "2021-01-01"},
    "validation_2021": {"train_start": None, "train_end": "2021-01-01", "eval_start": "2021-01-01", "eval_end": "2022-01-01"},
    "test_final": {"train_start": None, "train_end": "2022-01-01", "eval_start": "2022-01-01", "eval_end": "2023-04-01"},
}


def main() -> None:
    if not SOURCE.is_file():
        raise FileNotFoundError(f"Expected source CSV at {SOURCE}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    yearly = Counter()
    monthly = Counter()
    class_by_month: dict[str, Counter] = {}
    bad_dates = 0
    row_count = 0
    INDEX.unlink(missing_ok=True)
    for chunk in pd.read_csv(
        SOURCE, usecols=["ID", "Start_Time", "Severity"], chunksize=250_000,
        dtype={"ID": "string", "Start_Time": "string", "Severity": "Int8"},
        low_memory=False,
    ):
        row_count += len(chunk)
        dates = pd.to_datetime(chunk["Start_Time"], errors="coerce")
        valid = dates.notna()
        bad_dates += int((~valid).sum())
        year = dates.dt.year.astype("Int64").astype("string").fillna("INVALID_OR_MISSING")
        month = dates.dt.strftime("%Y-%m")
        for y, n in year[valid].value_counts().items():
            yearly[str(y)] += int(n)
        grouped = pd.DataFrame({"month": month[valid], "severity": chunk.loc[valid, "Severity"]}).groupby(["month", "severity"], dropna=False).size()
        for (m, severity), n in grouped.items():
            monthly[str(m)] += int(n)
            class_by_month.setdefault(str(m), Counter())[str(int(severity))] += int(n)
        out = chunk[["ID", "Start_Time", "Severity"]].copy()
        out["year"] = year
        out.to_csv(INDEX, mode="a", index=False, header=not INDEX.exists(), compression="gzip")
        if row_count % 1_000_000 < 250_000:
            print(f"Indexed {row_count:,} rows", flush=True)

    classes = sorted({c for counts in class_by_month.values() for c in counts}, key=int)
    def stats(start: str | None, end: str | None) -> dict:
        counts = Counter()
        for month, month_counts in class_by_month.items():
            # A monthly bin wholly inside these year-boundary ranges is exact.
            month_start = month + "-01"
            if (start is None or month_start >= start) and (end is None or month_start < end):
                counts.update(month_counts)
        total = sum(counts.values())
        return {
            "start_inclusive": start,
            "end_exclusive": end,
            "rows": total,
            "class_counts": {c: counts.get(c, 0) for c in classes},
            "class_prevalence": {c: (counts.get(c, 0) / total if total else None) for c in classes},
        }

    split_results = {}
    for name, spec in SPLITS.items():
        split_results[name] = {
            "train": stats(spec["train_start"], spec["train_end"]),
            "evaluation": stats(spec["eval_start"], spec["eval_end"]),
        }
    manifest = {
        "manifest_version": 1,
        "source_file": SOURCE.name,
        "source_rows": row_count,
        "index_file": str(INDEX.relative_to(ROOT)),
        "index_contains": ["ID", "Start_Time", "Severity", "year"],
        "target": "Severity",
        "time_column": "Start_Time",
        "interval_convention": "[start_inclusive, end_exclusive); all dates interpreted as recorded in Start_Time",
        "validation_design": "expanding-window progressive validation; each evaluation year is scored only against earlier years",
        "test_policy": "2022-01-01 through 2023-03-31; count-only audit performed, no balancing, tuning, preprocessing fit, or model selection on test rows",
        "class_labels": classes,
        "invalid_or_missing_start_time_rows": bad_dates,
        "year_counts": {year: yearly[year] for year in sorted(yearly, key=int)},
        "month_counts": {month: monthly[month] for month in sorted(monthly)},
        "splits": split_results,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"indexed_rows": row_count, "invalid_or_missing_start_time_rows": bad_dates,
                      "year_counts": manifest["year_counts"],
                      "split_rows": {name: {part: val["rows"] for part, val in result.items()} for name, result in split_results.items()},
                      "index": str(INDEX), "manifest": str(MANIFEST)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
