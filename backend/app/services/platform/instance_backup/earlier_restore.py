"""A restore LibreFolio 1.3 or 1.4 left half way: found before anything of the data directory is touched.

Those versions moved the live folders to ``.restore/previous/`` and the restored ones into their place. This version
replaces the folders in place, behind a safety backup (``replace.py``), and does not undo the moves of before. A start on
such a data directory would migrate, or create, a database that is not whole, which the version of before may then not
open. So the start stops, with ``EXIT_STATUS``, and says to start once the version used before.

``find`` stops a start in three cases:

- ``half_way``: the state is one of those versions, ``applying``, ``applied`` or ``rolling_back``;
- ``unreadable``: the state cannot be read and ``.restore/previous/`` holds a folder of the data;
- ``not_listable``: neither can be read, so data of before cannot be ruled out.

An unreadable state without data of before does not stop the start: LibreFolio starts and serves no data
(``restore_guard.py``). A readable state that waits or has ended does not either: what is in ``previous/`` is then a
leftover, which the next restore or the end of the last one removes.

The launcher asks (``backend/app/launcher.py``): it only reads, and prints on the standard error, since the log is a file
of the data directory. The startup step ``pending-restore`` and ``recover_unreadable_restore`` ask again.
"""

from __future__ import annotations

import json
import os
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from backend.app.services.platform.instance_backup.paths import SWAPPED_FOLDERS, is_plain_dir, previous_dir, read_regular_file, restore_dir, restore_state_path

#: The exit status of a server that stopped for it: ``EX_CONFIG`` of ``sysexits.h``. Used for nothing else, so whoever
#: supervises the server tells it from a crash (3, 1) and from a slow stop, which only needs a new start (75).
EXIT_STATUS = 78

Why = Literal["half_way", "unreadable", "not_listable"]

_NOTHING_CHANGED = "LibreFolio did not start, and changed nothing."


@dataclass(frozen=True)
class EarlierRestore:
    """Why this version must not start on the data directory, and what to do, for the administrator."""

    why: Why
    message: str


def find(data_dir: Path) -> EarlierRestore | None:
    """The restore of an earlier version that must stop a start on ``data_dir``, or ``None``. It writes nothing."""
    if not is_plain_dir(restore_dir(data_dir)):
        return None
    try:
        document = json.loads(read_regular_file(restore_state_path(data_dir)))
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        document = None
    before = _data_of_before(data_dir)
    if before is False and not _moved_folders(document):
        return None  # every ordinary start ends here
    state, readable = _checked_state(data_dir)
    if readable:
        return EarlierRestore("half_way", _half_way()) if state is not None and _moved_folders(state.model_dump()) else None
    if before is None:
        return EarlierRestore("not_listable", _not_listable(data_dir))
    return EarlierRestore("unreadable", _unreadable(data_dir)) if before else None


def _moved_folders(document: object) -> bool:
    """Whether a state says that a restore of an earlier version began and did not end: those wrote no ``mode``."""
    return isinstance(document, dict) and document.get("status") in ("applying", "applied", "rolling_back") and document.get("mode", "swap") == "swap"


def _data_of_before(data_dir: Path) -> bool | None:
    """Whether ``.restore/previous/`` holds a folder of the data; ``None`` when it cannot be looked into. A link or a file
    in its place holds none: those versions never followed one either."""
    previous = previous_dir(data_dir)
    try:
        if not stat.S_ISDIR(previous.lstat().st_mode):
            return False
        return any(name in SWAPPED_FOLDERS for name in os.listdir(previous))
    except FileNotFoundError:
        return False
    except OSError:
        return None


def _checked_state(data_dir: Path):
    """``(state, True)`` as every reader of the state gets it, or ``(None, False)`` when it cannot be read. Only the rare
    start that may have to stop comes here."""
    from backend.app.services.platform.instance_backup import apply  # noqa: PLC0415 — apply reads this module, and loads far more

    try:
        return apply.read_restore(data_dir), True
    except apply.RestoreStateUnreadableError:
        return None, False


def _half_way() -> str:
    return f"{_NOTHING_CHANGED} A restore made by an earlier version stopped half way, and only that version can end it. Start once the version you used before: it puts the data in order. Then update again."


def _unreadable(data_dir: Path) -> str:
    return (
        f"{_NOTHING_CHANGED} The state of a restore cannot be read ({restore_state_path(data_dir)}), and {previous_dir(data_dir)} holds data that an earlier version set aside. "
        "Go back to the version you used before and, with LibreFolio stopped, run its ./dev.py backup pending --recover previous. Start it once, then update again."
    )


def _not_listable(data_dir: Path) -> str:
    return (
        f"{_NOTHING_CHANGED} The state of a restore cannot be read ({restore_state_path(data_dir)}), nor can {previous_dir(data_dir)}, which may hold data that an earlier version set aside. "
        f"Check the permissions of {restore_dir(data_dir)}: the user that runs LibreFolio must read and write it and all it holds. Then start again."
    )
