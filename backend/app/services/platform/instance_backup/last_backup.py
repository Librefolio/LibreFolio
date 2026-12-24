"""When the last sound backup was completed, on disk for as long as the instance: ``backups/last-backup.json``.

A job's state says when it ended, but goes with the job: a backup of the hosting panel expires after an hour, the command
line's with ``--output`` is deleted at once, a kept one goes with the clean-up or when the administrator deletes it. This
file keeps the date after the archive is gone. ``jobs._end_run`` writes it, once, right before the state that says ``done``:
who reads that state finds the date. From the app, the command line or the hosting panel, kept or not. Two backups do not count, and leave the file as it is:

- a damaged one, whose database failed its integrity check (the warning ``database_integrity``): not one to rely on;
- a restore's safety backup: it holds the data the restore replaced, and goes when the restore succeeds.

Beside that date is the one the count starts from while there is no backup yet: the first start that finds no file writes
now (the startup step ``last-backup``), on a new instance as on one just upgraded, whatever backups it keeps.

A third date is there while a restore left the instance without a sound backup (lot L10): it removed the others to make
room for its safety backup. The next sound backup takes it away.

The file is in ``backups/``, which is never archived and which a restore never replaces: a restore on the same machine
does not take the date back. On a new machine there is none, and the count starts there.

Writing never fails the backup, nor stops the start: what goes wrong is logged. No lock: backups run one at a time, and a
first start that writes over the date of a backup ended at that very moment moves the count by that moment.
"""

from __future__ import annotations

import contextlib
import json
import os
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path

from backend.app.logging_config import get_logger
from backend.app.services.platform.instance_backup.archive import BuildWarning
from backend.app.services.platform.instance_backup.manifest import BackupOrigin
from backend.app.services.platform.instance_backup.paths import backups_dir, ensure_private_dir, read_regular_file
from backend.app.utils.runtime.durable_files import write_private_atomic

logger = get_logger(__name__)

LAST_BACKUP_FILE = "last-backup.json"
#: Past this, the file is not ours: what is read of it is no whole document.
_MAX_FILE_BYTES = 64 * 1024
#: The warning of a backup whose database failed its integrity check: the only one that makes it not sound.
DAMAGED: BuildWarning = "database_integrity"
#: The origin of a restore's safety backup.
SAFETY_ORIGIN: BackupOrigin = "pre-restore"


@dataclass(frozen=True)
class LastBackup:
    """What the file says: a reminder counts from ``sound_at``, or from ``counting_since`` when there is none."""

    #: When this instance started counting: its first start with this file, or its first sound backup if that came before.
    counting_since: datetime
    #: When the last sound backup was completed; ``None``: never since then.
    sound_at: datetime | None
    #: L10: when a restore removed kept backups and left no sound one; ``None``: none did since the last sound backup, and in
    #: a file written before.
    removed_by_restore_at: datetime | None = None


def is_sound(origin: BackupOrigin, warnings: Sequence[str]) -> bool:
    """Whether a backup is one to rely on: its database passed the integrity check, and it is no restore's safety backup.
    The date counts only those, and the clean-up never removes the latest of them (``retention.py``)."""
    return origin != SAFETY_ORIGIN and DAMAGED not in warnings


def last_backup_path(data_dir: Path) -> Path:
    return backups_dir(data_dir) / LAST_BACKUP_FILE


def start_counting(data_dir: Path) -> None:
    """At the start of the server: without a file, write now as the start of the count. A file that is there stays as it
    is; one that cannot be read is said in the log, and the next sound backup writes it again. Never raises."""
    if os.path.lexists(last_backup_path(data_dir)):
        read(data_dir)
        return
    _write(data_dir, LastBackup(counting_since=datetime.now(UTC), sound_at=None))


@contextlib.contextmanager
def recorded(data_dir: Path, origin: BackupOrigin, finished_at: datetime, warnings: Sequence[str]) -> Iterator[None]:
    """Record a backup of ``origin`` completed at ``finished_at`` with ``warnings``, unless it does not count, then run the
    block, which writes the job's end. When the block raises, nobody can read that backup: the date goes back to what it
    was. A file that is missing or cannot be read is written again, its count starting with this backup. The record itself
    never raises."""
    if not is_sound(origin, warnings):
        yield
        return
    known = read(data_dir) or LastBackup(counting_since=finished_at, sound_at=None)
    _write(data_dir, replace(known, sound_at=finished_at, removed_by_restore_at=None))
    try:
        yield
    except BaseException:
        _write(data_dir, known)
        raise


def removed_by_restore(data_dir: Path, at: datetime) -> None:
    """Record that a restore removed kept backups at ``at`` and left no sound one (L10): once, until the next sound backup.
    Never raises."""
    known = read(data_dir) or LastBackup(counting_since=at, sound_at=None)
    if known.removed_by_restore_at is None:
        _write(data_dir, replace(known, removed_by_restore_at=at))


def read(data_dir: Path) -> LastBackup | None:
    """What the file says. ``None``: nothing is known, because the file cannot be read, which is logged, or is not there
    (the first start could not write it, or did not run yet). ``None`` is not «never»: that is ``sound_at``. Never raises."""
    try:
        return _read_file(data_dir)
    except FileNotFoundError:
        return None
    except Exception as exc:  # noqa: BLE001 — isolation boundary: who asks for the date never fails on it
        logger.warning("The date of the last backup cannot be read", exc_info=exc)
        return None


def _write(data_dir: Path, last: LastBackup) -> None:
    document = {"counting_since": last.counting_since.isoformat(), "sound_at": last.sound_at.isoformat() if last.sound_at else None, "removed_by_restore_at": last.removed_by_restore_at.isoformat() if last.removed_by_restore_at else None}
    try:
        ensure_private_dir(backups_dir(data_dir), data_dir)
        write_private_atomic(last_backup_path(data_dir), json.dumps(document))
    except Exception as exc:  # noqa: BLE001 — isolation boundary: the date never fails the backup, nor stops the start
        logger.warning("The date of the last backup could not be written", exc_info=exc)


def _read_file(data_dir: Path) -> LastBackup:
    """``FileNotFoundError`` without a file, ``ValueError`` or ``KeyError`` for a content that is not ours, any other ``OSError`` as
    ``read_regular_file`` raises it."""
    document = json.loads(read_regular_file(last_backup_path(data_dir), limit=_MAX_FILE_BYTES).decode("utf-8"))
    if not isinstance(document, dict):
        raise ValueError("the date of the last backup is not a JSON object")
    sound_at, removed_at = document["sound_at"], document.get("removed_by_restore_at")
    return LastBackup(
        counting_since=_moment(document["counting_since"]),
        sound_at=None if sound_at is None else _moment(sound_at),
        removed_by_restore_at=None if removed_at is None else _moment(removed_at),
    )


def _moment(text: object) -> datetime:
    if not isinstance(text, str):
        raise ValueError("a date of the last backup is not a text")
    at = datetime.fromisoformat(text)
    if at.tzinfo is None:
        raise ValueError("a date of the last backup has no time zone")
    return at
