"""Optional local experiment logger, outside the current shared workflow.

The current shared workflow uses aggregated JSON files returned by Colab
notebooks. This JSONL implementation is retained for local/historical use;
it is not the official path for submitting or aggregating team results.
"""

from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import time
from typing import Any, Protocol
from uuid import uuid4


class RunLogger(Protocol):
    """Operations that every experiment backend must provide."""

    run_id: str

    def log_params(self, params: dict[str, Any]) -> None: ...

    def log_metrics(self, metrics: dict[str, float], step: int | None = None) -> None: ...

    def log_artifact(self, path: str | Path) -> None: ...


class Tracker(Protocol):
    def start_run(
        self, name: str, *, tags: dict[str, str] | None = None
    ) -> AbstractContextManager[RunLogger]: ...


@dataclass
class JsonlRun:
    name: str
    output: Path
    tags: dict[str, str] = field(default_factory=dict)
    run_id: str = field(default_factory=lambda: str(uuid4()))
    params: dict[str, Any] = field(default_factory=dict)
    metrics: list[dict[str, Any]] = field(default_factory=list)
    artifacts: list[str] = field(default_factory=list)
    started_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    _started: float = field(default_factory=time.monotonic, repr=False)

    def log_params(self, params: dict[str, Any]) -> None:
        self.params.update(params)

    def log_metrics(self, metrics: dict[str, float], step: int | None = None) -> None:
        self.metrics.append({"step": step, "values": metrics})

    def log_artifact(self, path: str | Path) -> None:
        self.artifacts.append(str(Path(path)))

    def __enter__(self) -> JsonlRun:
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        record = {
            "schema_version": 1,
            "run_id": self.run_id,
            "name": self.name,
            "status": "failed" if exc_type else "finished",
            "started_at": self.started_at,
            "ended_at": datetime.now(timezone.utc).isoformat(),
            "duration_seconds": round(time.monotonic() - self._started, 6),
            "git_commit": _git_commit(),
            "tags": self.tags,
            "params": self.params,
            "metrics": self.metrics,
            "artifacts": self.artifacts,
        }
        if exc is not None:
            record["error"] = f"{exc_type.__name__}: {exc}"
        self.output.parent.mkdir(parents=True, exist_ok=True)
        payload = (json.dumps(record, sort_keys=True, default=str) + "\n").encode()
        fd = os.open(self.output, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o644)
        try:
            os.write(fd, payload)
        finally:
            os.close(fd)


class JsonlTracker:
    def __init__(self, output: str | Path = "experiments.jsonl") -> None:
        self.output = Path(output)

    def start_run(
        self, name: str, *, tags: dict[str, str] | None = None
    ) -> JsonlRun:
        return JsonlRun(name=name, output=self.output, tags=tags or {})


def _git_commit() -> str | None:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
            timeout=1,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
