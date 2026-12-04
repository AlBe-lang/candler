"""Run folders, state.json, and the "inspection in progress" marker."""

from __future__ import annotations

import json
import time
from datetime import date, datetime, timezone
from pathlib import Path

MARKER = ".active"


def run_dir(runs_dir: Path, platform: str, post_id: str, day: date | None = None) -> Path:
    d = (day or date.today()).strftime("%Y%m%d")
    return runs_dir / f"{d}-{platform}-{post_id}"


def set_active(runs_dir: Path, run: Path) -> None:
    runs_dir.mkdir(parents=True, exist_ok=True)
    (runs_dir / MARKER).write_text(f"{int(time.time())}\t{run}\n", encoding="utf-8")


def active(runs_dir: Path, ttl_hours: float) -> Path | None:
    """The run currently being inspected, or None (no marker, or older than the TTL)."""
    m = runs_dir / MARKER
    if not m.is_file():
        return None
    try:
        started, path = m.read_text(encoding="utf-8").strip().split("\t", 1)
        if time.time() - int(started) > ttl_hours * 3600:
            return None
        return Path(path)
    except ValueError:
        return None


def clear_active(runs_dir: Path, run: Path | None = None) -> bool:
    """Remove the marker. If run is given, only when the marker points at that run."""
    m = runs_dir / MARKER
    if not m.is_file():
        return False
    if run is not None and str(run) not in m.read_text(encoding="utf-8"):
        return False
    m.unlink()
    return True


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
