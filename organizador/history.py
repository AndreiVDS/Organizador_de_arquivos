"""Run history, so a one-off sort can be undone with `organizar <folder> --undo`.

Stored as `.organizador-historico.json` inside the organised folder; `plan` never moves it.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

from .organizer import HISTORY_FILE

log = logging.getLogger(__name__)

FILE_NAME = HISTORY_FILE
KEEP_RUNS = 20


def _path(folder: Path) -> Path:
    return Path(folder) / FILE_NAME


def _load(folder: Path) -> list[dict]:
    p = _path(folder)
    if not p.exists():
        return []
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        log.warning("history file unreadable (%s), ignoring it", exc)
        return []


def _save(folder: Path, runs: list[dict]) -> None:
    _path(folder).write_text(json.dumps(runs[-KEEP_RUNS:], indent=2, ensure_ascii=False), encoding="utf-8")


def record(folder: Path, pairs: list[tuple[Path, Path]]) -> None:
    """Append one run (if anything moved). Paths are stored relative to the folder."""
    if not pairs:
        return
    folder = Path(folder)
    runs = _load(folder)
    runs.append(
        {
            "when": datetime.now().isoformat(timespec="seconds"),
            "moves": [[str(src.relative_to(folder)), str(dst.relative_to(folder))] for src, dst in pairs],
        }
    )
    _save(folder, runs)


def pop_last(folder: Path) -> list[tuple[Path, Path]] | None:
    """Remove and return the last run as absolute (original, moved_to) pairs; None if empty."""
    folder = Path(folder)
    runs = _load(folder)
    if not runs:
        return None
    last = runs.pop()
    _save(folder, runs)
    return [(folder / src, folder / dst) for src, dst in last["moves"]]
