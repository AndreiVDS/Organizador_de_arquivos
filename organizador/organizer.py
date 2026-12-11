"""Planning and moving. `plan()` has no side effects; `apply()` does the moves."""

from __future__ import annotations

import logging
import shutil
import time
from dataclasses import dataclass
from pathlib import Path

from .categories import Categories

log = logging.getLogger(__name__)

HISTORY_FILE = ".organizador-historico.json"  # written by history.py, never sorted


@dataclass(frozen=True)
class Move:
    src: Path
    dest_dir: Path

    @property
    def dest(self) -> Path:
        return self.dest_dir / self.src.name


def plan(folder: Path, categories: Categories, *, recursive: bool = False) -> list[Move]:
    """What would move, without touching anything."""
    folder = Path(folder)
    managed = {folder / name for name in categories.folder_names}
    files = folder.rglob("*") if recursive else folder.iterdir()

    moves: list[Move] = []
    for entry in sorted(files):
        if not entry.is_file() or entry.name == HISTORY_FILE:
            continue
        if any(parent in managed for parent in entry.parents):
            dest_dir = folder / categories.folder_for(entry.name)
            if entry.parent == dest_dir:
                continue  # already in the right place
        moves.append(Move(entry, folder / categories.folder_for(entry.name)))
    return moves


def apply(
    moves: list[Move],
    *,
    dry_run: bool = False,
    retries: int = 5,
    journal: list[tuple[Path, Path]] | None = None,
) -> int:
    """Do the moves. If `journal` is given, each (original, new) path pair is appended to it,
    so the run can be undone later (see `undo`)."""
    done = 0
    for mv in moves:
        if dry_run:
            log.info("[dry-run] %s -> %s/", mv.src.name, mv.dest_dir.name)
            done += 1
            continue
        target = _move_one(mv, retries)
        if target is not None:
            done += 1
            if journal is not None:
                journal.append((mv.src, target))
    return done


def undo(pairs: list[tuple[Path, Path]]) -> int:
    """Move files back to where they were. Skips files that were moved or deleted since;
    never overwrites (a name clash becomes 'file (1).ext')."""
    restored = 0
    for original, moved_to in reversed(pairs):
        if not moved_to.is_file():
            log.warning("%s is no longer there, skipping", moved_to)
            continue
        original.parent.mkdir(parents=True, exist_ok=True)
        target = _unique(original)
        shutil.move(str(moved_to), str(target))
        log.info("%s <- %s/", target.name, moved_to.parent.name)
        restored += 1
    return restored


def _move_one(mv: Move, retries: int) -> Path | None:
    """Returns where the file ended up, or None if it wasn't moved."""
    if mv.src.parent == mv.dest_dir:
        return None
    mv.dest_dir.mkdir(parents=True, exist_ok=True)
    target = _unique(mv.dest)
    for attempt in range(1, retries + 1):
        try:
            shutil.move(str(mv.src), str(target))
            log.info("%s -> %s/", mv.src.name, mv.dest_dir.name)
            return target
        except PermissionError:
            log.warning("%s in use, retry %d/%d", mv.src.name, attempt, retries)
            time.sleep(1)
        except FileNotFoundError:
            log.warning("%s vanished before it could be moved", mv.src.name)
            return None
        except OSError as exc:
            log.error("could not move %s: %s", mv.src.name, exc)
            return None
    log.error("gave up on %s after %d tries", mv.src.name, retries)
    return None


def _unique(path: Path) -> Path:
    """file.pdf -> 'file (1).pdf' if the destination is taken."""
    if not path.exists():
        return path
    stem, suffix, i = path.stem, path.suffix, 1
    while path.with_name(f"{stem} ({i}){suffix}").exists():
        i += 1
    return path.with_name(f"{stem} ({i}){suffix}")
