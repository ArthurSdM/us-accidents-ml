#!/usr/bin/env python3
"""Prepare US_Accidents_March23.csv into reproducible Parquet outputs.

The source is read-only. Every source row is retained; uncertain values are
reported rather than removed or silently repaired.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import duckdb


SOURCE_COLUMNS = [
    "ID", "Source", "Severity", "Start_Time", "End_Time", "Start_Lat",
    "Start_Lng", "End_Lat", "End_Lng", "Distance(mi)", "Description",
    "Street", "City", "County", "State", "Zipcode", "Country", "Timezone",
    "Airport_Code", "Weather_Timestamp", "Temperature(F)", "Wind_Chill(F)",
    "Humidity(%)", "Pressure(in)", "Visibility(mi)", "Wind_Direction",
    "Wind_Speed(mph)", "Precipitation(in)", "Weather_Condition", "Amenity",
    "Bump", "Crossing", "Give_Way", "Junction", "No_Exit", "Railway",
    "Roundabout", "Station", "Stop", "Traffic_Calming", "Traffic_Signal",
    "Turning_Loop", "Sunrise_Sunset", "Civil_Twilight", "Nautical_Twilight",
    "Astronomical_Twilight",
]

TYPES = {
    "Severity": "TINYINT",
    "Start_Time": "TIMESTAMP", "End_Time": "TIMESTAMP",
    "Start_Lat": "DOUBLE", "Start_Lng": "DOUBLE", "End_Lat": "DOUBLE",
    "End_Lng": "DOUBLE", "Distance(mi)": "DOUBLE",
    "Weather_Timestamp": "TIMESTAMP", "Temperature(F)": "DOUBLE",
    "Wind_Chill(F)": "DOUBLE", "Humidity(%)": "DOUBLE",
    "Pressure(in)": "DOUBLE", "Visibility(mi)": "DOUBLE",
    "Wind_Speed(mph)": "DOUBLE", "Precipitation(in)": "DOUBLE",
}
BOOLEAN_COLUMNS = [
    "Amenity", "Bump", "Crossing", "Give_Way", "Junction", "No_Exit",
    "Railway", "Roundabout", "Station", "Stop", "Traffic_Calming",
    "Traffic_Signal", "Turning_Loop",
]

TARGET = "Severity"
MODEL_NUMERIC_COLUMNS = [
    "start_year", "start_month", "start_weekday", "start_hour",
    "Start_Lat", "Start_Lng", "Temperature(F)", "Wind_Chill(F)",
    "Humidity(%)", "Pressure(in)", "Visibility(mi)", "Wind_Speed(mph)",
    "Precipitation(in)",
]
MODEL_CATEGORICAL_COLUMNS = [
    "State", "Wind_Direction", "Weather_Condition", "Sunrise_Sunset",
]
MODEL_BOOLEAN_COLUMNS = BOOLEAN_COLUMNS
MODEL_FEATURE_COLUMNS = (
    MODEL_NUMERIC_COLUMNS + MODEL_CATEGORICAL_COLUMNS + MODEL_BOOLEAN_COLUMNS
)
WEATHER_COLUMNS = [
    "Temperature(F)", "Wind_Chill(F)", "Humidity(%)", "Pressure(in)",
    "Visibility(mi)", "Wind_Direction", "Wind_Speed(mph)",
    "Precipitation(in)", "Weather_Condition",
]
WEATHER_MAX_AGE_MINUTES = 60
TEMPORAL_FOLDS = [
    {"name": "validation_2019", "train_end_year_exclusive": 2019, "validation_year": 2019},
    {"name": "validation_2020", "train_end_year_exclusive": 2020, "validation_year": 2020},
    {"name": "validation_2021", "train_end_year_exclusive": 2021, "validation_year": 2021},
]
FINAL_TEST = {"train_end_year_exclusive": 2022, "start": "2022-01-01", "end_exclusive": "2023-04-01"}


def qi(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def lit(path: Path) -> str:
    return "'" + str(path.resolve()).replace("'", "''") + "'"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?", default="US_Accidents_March23.csv", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("prepared"))
    parser.add_argument("--threads", type=int, default=None)
    args = parser.parse_args()
    source = args.csv.resolve()
    out = args.output_dir.resolve()
    if not source.is_file():
        parser.error(f"CSV not found: {source}")
    if source == (out / "source.parquet").resolve():
        parser.error("output directory cannot overwrite the input")
    out.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect()
    if args.threads:
        con.execute(f"SET threads = {args.threads}")
    con.execute("SET preserve_insertion_order = false")
    # all_varchar preserves original spellings and avoids sampling-driven type
    # inference. force_not_null keeps empty CSV fields as empty strings.
    force_not_null = ", ".join(repr(c) for c in SOURCE_COLUMNS)
    con.execute(f"""
        CREATE TEMP VIEW incoming AS
        SELECT * FROM read_csv({lit(source)}, header=true, all_varchar=true,
          force_not_null=[{force_not_null}], strict_mode=true,
          ignore_errors=false, auto_detect=false,
          columns={{{', '.join(repr(c) + ': \'VARCHAR\'' for c in SOURCE_COLUMNS)}}})
    """)
    actual = [r[0] for r in con.execute("DESCRIBE incoming").fetchall()]
    if actual != SOURCE_COLUMNS:
        raise RuntimeError(f"CSV header does not match expected 46-column contract: {actual}")

    source_parquet = out / "source.parquet"
    prepared_parquet = out / "prepared.parquet"
    con.execute(f"COPY incoming TO {lit(source_parquet)} (FORMAT PARQUET, COMPRESSION ZSTD)")
    con.execute("CREATE TEMP VIEW source_file AS SELECT * FROM read_parquet(" + lit(source_parquet) + ")")

    exprs = []
    for col in SOURCE_COLUMNS:
        raw = f"i.{qi(col)}"
        if col in TYPES:
            exprs.append(f"TRY_CAST(NULLIF(trim({raw}), '') AS {TYPES[col]}) AS {qi(col)}")
        elif col in BOOLEAN_COLUMNS:
            # Canonical values are case-insensitive true/false strings. Unknown
            # tokens become NULL in the typed field and are counted below.
            exprs.append(f"CASE WHEN lower(trim({raw})) = 'true' THEN true WHEN lower(trim({raw})) = 'false' THEN false ELSE NULL END AS {qi(col)}")
        else:
            exprs.append(f"NULLIF({raw}, '') AS {qi(col)}")
    con.execute("CREATE TEMP VIEW prepared_view AS SELECT " + ", ".join(exprs) + " FROM source_file i")
    con.execute(f"COPY prepared_view TO {lit(prepared_parquet)} (FORMAT PARQUET, COMPRESSION ZSTD)")
    con.execute("CREATE TEMP VIEW prepared_file AS SELECT * FROM read_parquet(" + lit(prepared_parquet) + ")")

    modeling_parquet = out / "modeling.parquet"
    model_expressions = [f"{qi(TARGET)}"]
    for col in MODEL_NUMERIC_COLUMNS + MODEL_CATEGORICAL_COLUMNS + MODEL_BOOLEAN_COLUMNS:
        if col == "start_year":
            expression = 'CAST(EXTRACT(YEAR FROM "Start_Time") AS SMALLINT)'
        elif col == "start_month":
            expression = 'CAST(EXTRACT(MONTH FROM "Start_Time") AS TINYINT)'
        elif col == "start_weekday":
            expression = 'CAST(EXTRACT(ISODOW FROM "Start_Time") AS TINYINT)'
        elif col == "start_hour":
            expression = 'CAST(EXTRACT(HOUR FROM "Start_Time") AS TINYINT)'
        elif col in WEATHER_COLUMNS:
            expression = (
                f"CASE WHEN {qi('Weather_Timestamp')} IS NOT NULL "
                f"AND {qi('Start_Time')} IS NOT NULL "
                f"AND {qi('Weather_Timestamp')} <= {qi('Start_Time')} "
                f"AND {qi('Weather_Timestamp')} >= {qi('Start_Time')} - INTERVAL '{WEATHER_MAX_AGE_MINUTES} minutes' "
                f"THEN {qi(col)} ELSE NULL END"
            )
        else:
            expression = qi(col)
        model_expressions.append(f"{expression} AS {qi(col)}")
    con.execute(
        "COPY (SELECT " + ", ".join(model_expressions) + " FROM prepared_file) "
        f"TO {lit(modeling_parquet)} (FORMAT PARQUET, COMPRESSION ZSTD)"
    )
    con.execute("CREATE TEMP VIEW modeling_file AS SELECT * FROM read_parquet(" + lit(modeling_parquet) + ")")

    row_count = con.execute("SELECT count(*) FROM source_file").fetchone()[0]
    prepared_row_count = con.execute("SELECT count(*) FROM prepared_file").fetchone()[0]
    if prepared_row_count != row_count:
        raise RuntimeError(f"row count changed during preparation: {row_count} -> {prepared_row_count}")
    id_count, distinct_id_count = con.execute(
        "SELECT count(NULLIF(trim(\"ID\"), '')), "
        "count(DISTINCT NULLIF(trim(\"ID\"), '')) FROM source_file"
    ).fetchone()
    schema = [
        {"column": row[0], "source_type": "VARCHAR", "prepared_type": row[1]}
        for row in con.execute("DESCRIBE prepared_file").fetchall()
    ]
    missing = []
    conversion_issues = []
    extrema = []
    aggregate_exprs = ["count(*)"]
    for col in SOURCE_COLUMNS:
        raw = f"i.{qi(col)}"
        aggregate_exprs.append(f"count(*) FILTER (WHERE {raw} IS NULL OR trim({raw}) = '')")
        if col in TYPES or col in BOOLEAN_COLUMNS:
            cast = f"TRY_CAST(NULLIF(trim({raw}), '') AS {TYPES[col]})" if col in TYPES else (
                f"CASE WHEN lower(trim({raw})) = 'true' THEN true "
                f"WHEN lower(trim({raw})) = 'false' THEN false ELSE NULL END"
            )
            aggregate_exprs.append(f"count(*) FILTER (WHERE trim({raw}) <> '' AND ({cast}) IS NULL)")
        if col in TYPES:
            aggregate_exprs.extend([f"min({qi(col)})", f"max({qi(col)})"])
    values = iter(con.execute("SELECT " + ", ".join(aggregate_exprs) + " FROM source_file i").fetchone())
    next(values)
    for col in SOURCE_COLUMNS:
        missing_count = next(values)
        missing.append({"column": col, "missing_count": missing_count,
                        "missing_fraction": missing_count / row_count if row_count else None})
        if col in TYPES or col in BOOLEAN_COLUMNS:
            conversion_issues.append({"column": col, "nonempty_unparsed_count": next(values)})
        if col in TYPES:
            mn, mx = next(values), next(values)
            extrema.append({"column": col, "min": mn.isoformat(sep=" ") if isinstance(mn, datetime) else mn,
                            "max": mx.isoformat(sep=" ") if isinstance(mx, datetime) else mx})

    group_cols = ", ".join(qi(c) for c in SOURCE_COLUMNS)
    duplicate_rows = con.execute(
        f"SELECT coalesce(sum(n - 1), 0) FROM "
        f"(SELECT count(*) n FROM source_file GROUP BY {group_cols} HAVING count(*) > 1)"
    ).fetchone()[0]
    weather_masked_rows = con.execute(
        'SELECT count(*) FROM prepared_file WHERE "Weather_Timestamp" IS NULL '
        'OR "Start_Time" IS NULL OR "Weather_Timestamp" > "Start_Time" '
        f'OR "Weather_Timestamp" < "Start_Time" - INTERVAL \'{WEATHER_MAX_AGE_MINUTES} minutes\''
    ).fetchone()[0]
    modeling_row_count = con.execute("SELECT count(*) FROM modeling_file").fetchone()[0]
    if modeling_row_count != row_count:
        raise RuntimeError(f"row count changed in modeling output: {row_count} -> {modeling_row_count}")

    contract = {
        "contract_version": 2,
        "dataset_rows": row_count,
        "source_file_name": source.name,
        "source_file_size_bytes": source.stat().st_size,
        "target": TARGET,
        "feature_columns": MODEL_FEATURE_COLUMNS,
        "numeric_columns": MODEL_NUMERIC_COLUMNS,
        "categorical_columns": MODEL_CATEGORICAL_COLUMNS,
        "boolean_columns": MODEL_BOOLEAN_COLUMNS,
        "all_rows_retained": True,
        "sampling": "none",
        "weather_policy": (
            "Weather predictors are retained only when Weather_Timestamp is between "
            "Start_Time minus 60 minutes and Start_Time, inclusive; otherwise they are "
            "set to null. Weather_Timestamp itself is not a feature."
        ),
        "weather_max_age_minutes": WEATHER_MAX_AGE_MINUTES,
        "time_features": {
            "start_year": "calendar year from Start_Time; also used to assign temporal folds",
            "start_month": "calendar month from Start_Time",
            "start_weekday": "ISO weekday from Start_Time (Monday=1, Sunday=7)",
            "start_hour": "hour from Start_Time",
        },
        "excluded_columns": [
            "ID", "End_Time", "End_Lat", "End_Lng", "Description", "Source",
            "Weather_Timestamp", "Distance(mi)", "City", "County",
        ],
        "temporal_validation": {
            "strategy": "expanding window, no random split, no resampling",
            "folds": TEMPORAL_FOLDS,
            "final_test": FINAL_TEST,
        },
        "primary_metric": "macro_f1",
        "metrics": [
            "macro_f1", "balanced_accuracy", "accuracy", "precision_recall_f1_by_class",
            "confusion_matrix", "fit_seconds", "predict_seconds",
        ],
    }
    contract_path = out / "modeling_contract.json"
    contract_path.write_text(json.dumps(contract, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    # Exact duplicate rows and repeated IDs are reported; neither is removed.
    report = {
        "contract_version": 2,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "input": str(source), "input_size_bytes": source.stat().st_size,
        "row_count": row_count, "column_count": len(SOURCE_COLUMNS),
        "id_count": id_count, "distinct_id_count": distinct_id_count,
        "repeated_id_count": id_count - distinct_id_count,
        "exact_duplicate_excess_rows": duplicate_rows,
        "weather_rows_masked_for_temporal_availability": weather_masked_rows,
        "schema": schema, "missingness": missing,
        "nonempty_unparsed_values": conversion_issues, "extrema": extrema,
        "outputs": {"source_parquet": str(source_parquet),
                    "prepared_parquet": str(prepared_parquet),
                    "modeling_parquet": str(modeling_parquet),
                    "modeling_contract": str(contract_path)},
        "policy": "All input rows retained; source values preserved as strings in source.parquet. Prepared typed casts use TRY_CAST; unparsed values are NULL and counted.",
    }
    (out / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"rows": row_count, "source_parquet": str(source_parquet),
                      "prepared_parquet": str(prepared_parquet),
                      "modeling_parquet": str(modeling_parquet),
                      "modeling_contract": str(contract_path),
                      "report": str(out / "report.json")}, indent=2))
    con.close()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"prepare_accidents: {exc}", file=sys.stderr)
        raise
