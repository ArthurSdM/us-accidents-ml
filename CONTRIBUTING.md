# Collaboration guide

## Environment

Use Python 3.14 (`.python-version`). From the repository root:

```sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

All direct runtime dependencies are exact-pinned in `requirements.txt` and `pyproject.toml`; update both files together. To use optional MLflow support, install `python -m pip install -e '.[tracking]'` or `python -m pip install -r requirements-mlflow.txt`. Keep local configuration and credentials in an untracked `.env` file.

Keep the original CSV and generated datasets, indexes, figures, model files, and run outputs outside Git. The `.gitignore` covers the known 3 GB source file and common large data/artifact formats. Obtain source data from the agreed shared storage and record its version or checksum with each experiment.

## Branches

- `main` is the stable default branch.
- Name work branches `feat/<short-description>`, `fix/<short-description>`, `exp/<short-description>`, or `docs/<short-description>`.
- Keep changes focused and merge reviewed work into `main` once a remote is configured.

## Experiments

Use the common `Tracker` and `RunLogger` interface in `src/ml_project/tracking.py`. The default `JsonlTracker` appends self-contained run records to `experiments.jsonl`; each record includes parameters, metric history, tags, artifact paths, status, timing, and the current Git commit. The JSONL output is ignored by Git and can be concatenated for aggregation. The local logger is not a concurrent shared database, and it records artifact paths without copying the files.

MLflow is an optional dependency. For early collaboration, local JSONL records keep setup small. If centralized live tracking becomes necessary, deploy an MLflow tracking server with a shared relational backend and shared artifact storage. Avoid sharing one local `mlruns` file store across users: MLflow documents the file-based backend as maintenance-mode and recommends database storage for scale and reliability. Keep model artifacts in the designated shared artifact store, not Git.
