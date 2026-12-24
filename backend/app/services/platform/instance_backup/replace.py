"""A restore that replaces the data in place, with a safety backup as its way back (CLD-3c).

The disk of the data directory never holds the data of before and the restored data at once: the step
``pending-restore`` first makes a **safety backup** of the data of now, then replaces the four folders an archive
carries (``SWAPPED_FOLDERS``) one at a time, removing the live folder before it puts the restored one in its place.

1. **The safety backup.** A backup like any other kept one (``jobs.run_backup``), origin ``pre-restore``, without a
   password: the disk holds the same data in clear already, and a restore never changes the instance key. Made at the
   start, before anything serves, so no write falls between it and the run. Before it is made, every file of the four
   folders must be one it carries (``_unprotected``): a link, a special file, a file in ``sqlite/`` that is not the
   database's own. After it, the archive is read back and every entry compared with its manifest
   (``archive.check_archive``), and the manifest must hold exactly the files of now. It is the only way back: nothing
   is removed until it holds.
2. **The critical run** (``replace_folders``), the journal in ``.restore/restore.json`` first (``mode = "replace"``):
   for each folder, in the order of ``SWAPPED_FOLDERS``, the live one is removed, then the restored one moved into its
   place. A ``rename`` where the copy is on the same file system; otherwise a copy into ``.restore/incoming/<name>``,
   every file and folder synced, then a ``rename``. The journal records each folder done, for the log: the run starts
   over from the safety backup whatever it reached.
3. **The way back** (``restore_from_safety_backup``): each folder removed, then unpacked from the safety backup, every
   entry compared with the manifest's SHA-256, synced. A safety backup that cannot be read raises: the start stops, and
   mixed data is never served.

An instance that waits for its first restore and has no account yet (``LIBREFOLIO_AWAIT_RESTORE``, a new instance of a
hosting provider) holds no data to protect: no safety backup is made, and the way back leaves the four folders empty,
as the next steps of the start then find a new instance.

The safety backup goes once the restore is settled: after the commit of a restore that the first start on its data
completed, and after a way back put the data of before back (``remove_safety_backup``).
"""

from __future__ import annotations

import contextlib
import errno
import hashlib
import os
import shutil
import sqlite3
import stat
import zipfile
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator

from backend.app.config.platform import awaiting_restore
from backend.app.logging_config import get_logger
from backend.app.services.platform.instance_backup import jobs
from backend.app.services.platform.instance_backup.archive import ArchiveError, check_archive, collect_files, read_manifest
from backend.app.services.platform.instance_backup.manifest import ManifestError
from backend.app.services.platform.instance_backup.paths import (
    DATABASE_ENTRY,
    SWAPPED_FOLDERS,
    database_path,
    ensure_private_dir,
    is_kept_name,
    is_plain_dir,
    kept_dir,
    restore_dir,
)
from backend.app.utils.runtime.durable_files import fsync_dir

logger = get_logger(__name__)

#: The origin of the backup a restore makes of the data it replaces.
SAFETY_ORIGIN = "pre-restore"
#: Where a folder copied from another file system is written before its ``rename`` into place.
INCOMING_FOLDER = "incoming"
_CHUNK = 1024 * 1024
#: The files ``sqlite/`` may hold besides the database: SQLite's own (``-wal``, ``-shm``, ``-journal``) and the locks of
#: the migrations (``.migrate.lock``, ``.post-migration.lock``), which a start makes again. Nothing else is LibreFolio's.
_DATABASE_NAME = Path(DATABASE_ENTRY).name


class SafetyBackupRef(BaseModel):
    """The safety backup of a restore, as its journal names it: the kept folder, the archive in it, its SHA-256."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    folder: str
    file_name: str
    sha256: str

    @field_validator("folder")
    @classmethod
    def _a_kept_name(cls, value: str) -> str:
        # The journal lives in the data directory: a name read from it never becomes a path outside backups/.
        if not is_kept_name(value):
            raise ValueError("not a kept backup folder name")
        return value

    @field_validator("file_name")
    @classmethod
    def _a_plain_zip(cls, value: str) -> str:
        if Path(value).name != value or not value.endswith(".zip") or value.startswith("."):
            raise ValueError("not an archive name")
        return value

    @field_validator("sha256")
    @classmethod
    def _a_digest(cls, value: str) -> str:
        if len(value) != 64 or any(char not in "0123456789abcdef" for char in value):
            raise ValueError("not a SHA-256")
        return value


SafetyFailure = Literal["no_space", "unprotected", "failed"]


class SafetyBackupError(RuntimeError):
    """The safety backup could not be made, or does not hold: ``reason`` says why. Nothing was removed."""

    def __init__(self, reason: SafetyFailure, message: str, *, needed: int | None = None, free: int | None = None) -> None:
        super().__init__(message)
        self.reason: SafetyFailure = reason
        self.needed = needed
        self.free = free


class SafetyRestoreError(RuntimeError):
    """The way back from the safety backup failed: the data directory is not whole, and the server must not start."""


# =============================================================================
# The safety backup
# =============================================================================


def nothing_to_protect(data_dir: Path, *, warn: bool = False) -> bool:
    """Whether the data of now need no safety backup: no database (a data directory that never served, or one whose
    database is gone: the safety backup protects the data there is, and without the database there is none to put back
    — the coordinator's decision of 22/12/2026, with a warning when ``warn`` and files are left), or an instance waiting
    for its first restore (``LIBREFOLIO_AWAIT_RESTORE``) whose database holds no account. A value of the variable that
    cannot be read, or a database that cannot be read, protects."""
    if not os.path.lexists(database_path(data_dir)):
        if warn and (_unprotected(data_dir) or collect_files(data_dir)[0]):
            logger.warning("The data directory has files but no database: the restore replaces them without a safety backup", files=len(collect_files(data_dir)[0]))
        return True
    try:
        if not awaiting_restore():
            return False
    except ValueError:
        return False
    database = database_path(data_dir)
    try:
        with contextlib.closing(sqlite3.connect(f"file:{database}?mode=ro", uri=True)) as conn:
            tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            if "users" not in tables:
                return True
            return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
    except sqlite3.Error as exc:
        logger.warning("The database of an instance awaiting its restore cannot be read: its data is protected all the same", error=f"{type(exc).__name__}: {exc}")
        return False


def _unprotected(data_dir: Path) -> list[str]:
    """What of the four folders a safety backup would not carry, by path relative to the data directory: a folder that
    is a link or a file, a file in ``sqlite/`` that is not the database's own, and what ``collect_files`` leaves out."""
    found: list[str] = []
    for name in SWAPPED_FOLDERS:
        folder = data_dir / name
        if os.path.lexists(folder) and not is_plain_dir(folder):
            found.append(name)
    sqlite_folder = data_dir / "sqlite"
    if is_plain_dir(sqlite_folder):
        for entry in sorted(sqlite_folder.iterdir()):
            if not entry.name.startswith(_DATABASE_NAME) or not stat.S_ISREG(entry.lstat().st_mode):
                found.append(f"sqlite/{entry.name}")
    _files, skipped = collect_files(data_dir)
    found.extend(skipped)
    return found


def make_safety_backup(data_dir: Path, *, make_room: jobs.MakeRoom | None = None) -> SafetyBackupRef:
    """Make the safety backup of the data of now, kept in ``backups/``, and check it entry by entry. ``SafetyBackupError``
    when a file would be left out (``unprotected``), when the space is short (``no_space``) or when the backup fails or
    does not hold (``failed``): a backup made that does not hold is removed, and nothing else changes. ``make_room``
    (``restore_room.StartRoom``) may remove kept backups for it once it is weighed."""
    unprotected = _unprotected(data_dir)
    if unprotected:
        logger.error("The data holds what a safety backup cannot carry: the restore is not applied", paths=unprotected[:20])
        raise SafetyBackupError("unprotected", "The data directory holds links or files a backup cannot carry")
    expected = {DATABASE_ENTRY} | {file.entry for file in collect_files(data_dir)[0]}
    job, folder = jobs.run_backup(origin=SAFETY_ORIGIN, data_dir=data_dir, keep=True, clean_up=False, make_room=make_room)
    if job.status != "done" or not job.file_name or not job.file_sha256:
        reason: SafetyFailure = "no_space" if job.error_code == "backup_no_space" else "failed"
        logger.error("The safety backup of a restore could not be made: the restore is not applied", reason=reason, job_id=job.job_id, error_code=job.error_code)
        _forget_job(data_dir, job.job_id)
        raise SafetyBackupError(reason, "The safety backup could not be made")
    if not is_kept_name(folder.name) or folder.parent != kept_dir(data_dir, folder.name).parent:
        logger.error("The safety backup of a restore could not be kept: the restore is not applied", job_id=job.job_id)
        jobs.delete_job(job.job_id, data_dir=data_dir)
        raise SafetyBackupError("failed", "The safety backup could not be kept")
    ref = SafetyBackupRef(folder=folder.name, file_name=job.file_name, sha256=job.file_sha256)
    _sync_kept(folder / job.file_name)
    problem = _check_safety_backup(data_dir, ref, expected)
    if problem is not None:
        logger.error("The safety backup of a restore does not hold: it is removed, and the restore is not applied", problem=problem, folder=ref.folder)
        remove_safety_backup(data_dir, ref)
        raise SafetyBackupError("failed", "The safety backup does not hold")
    logger.warning("Safety backup made before a restore", folder=ref.folder, size_bytes=job.file_size, files=len(expected))
    return ref


def _sync_kept(archive: Path) -> None:
    """Put the safety backup on the disk before anything is removed: its file, its folder and ``backups/``, whose
    renames (``.jobs/<id>`` to the kept folder) a power cut could otherwise undo after the first removal."""
    with archive.open("rb") as handle:
        os.fsync(handle.fileno())
    fsync_dir(archive.parent)
    fsync_dir(archive.parent.parent)


def sync_copy(data_dir: Path, copy: Path, names: list[str]) -> None:
    """Put the checked copy's folders ``names`` on the disk before the first live folder is removed, when they will be
    renamed into place (the same file system): the check wrote them without a sync, and once the restore is committed
    its safety backup is removed. A copy on another disk is synced as it is copied (``place_folder``)."""
    if not names or not _same_file_system(copy, data_dir):
        return
    for name in names:
        folder = copy / name
        for current, _dirs, files in os.walk(folder):
            for file_name in files:
                path = Path(current) / file_name
                if stat.S_ISREG(path.lstat().st_mode):
                    with path.open("rb") as handle:
                        os.fsync(handle.fileno())
        _sync_tree(folder)


def _forget_job(data_dir: Path, job_id: str) -> None:
    """Remove the record of a safety backup that failed: it is no backup of the user's, and the list of backups has no
    use for it. Never raises."""
    try:
        jobs.delete_job(job_id, data_dir=data_dir)
    except Exception as exc:  # noqa: BLE001 — isolation boundary: a record left behind changes nothing of the data
        logger.warning("The record of a failed safety backup could not be removed", job_id=job_id, exc_info=exc)


def _check_safety_backup(data_dir: Path, ref: SafetyBackupRef, expected: set[str] | None = None, *, folders: set[str] | None = None) -> str | None:
    """Why the safety backup does not hold, or ``None``: every entry read back and compared with its manifest, the file
    the one its job recorded; the manifest holding exactly ``expected`` (when it is made), or only entries of
    ``folders`` (at the way back)."""
    path = kept_dir(data_dir, ref.folder) / ref.file_name
    try:
        with path.open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != ref.sha256:
                return "sha256"
        check = check_archive(path, verify=True)
    except (ArchiveError, ManifestError, OSError) as exc:
        return type(exc).__name__
    if check.missing or check.unexpected or check.mismatched:
        return "entries"
    found = {entry.path for entry in check.manifest.files}
    if expected is not None and found != expected:
        return "manifest"
    if folders is not None and any(path.split("/", 1)[0] not in folders for path in found):
        return "folders"
    return None


def remove_safety_backup(data_dir: Path, ref: SafetyBackupRef | None) -> None:
    """Remove the safety backup ``ref`` names, a plain folder in ``backups/`` only; never raises."""
    if ref is None:
        return
    folder = kept_dir(data_dir, ref.folder)
    if not is_plain_dir(folder):
        return
    try:
        shutil.rmtree(folder)
    except OSError as exc:
        logger.warning("The safety backup of a restore could not be removed: it stays among the kept backups", folder=ref.folder, exc_info=exc)
        return
    logger.info("Safety backup of a restore removed: the restore is settled", folder=ref.folder)


# =============================================================================
# The critical run
# =============================================================================


def incoming_dir(data_dir: Path) -> Path:
    """Where a folder copied from another file system waits for its ``rename``: ``.restore/incoming``."""
    return restore_dir(data_dir) / INCOMING_FOLDER


def _remove(path: Path) -> None:
    """Remove a folder with its content, or a file or a link (never followed); nothing when it is not there."""
    if is_plain_dir(path):
        shutil.rmtree(path)
    elif os.path.lexists(path):
        path.unlink()


def _same_file_system(source: Path, data_dir: Path) -> bool:
    return source.lstat().st_dev == data_dir.stat().st_dev


def _copy_tree(source: Path, target: Path) -> None:
    """Copy the plain folder ``source`` to the new ``target``: folders ``0700``, files ``0600``, each synced; a link or a
    special file is refused (``OSError``), never followed."""
    os.mkdir(target, 0o700)
    for entry in sorted(source.iterdir()):
        info = entry.lstat()
        if stat.S_ISDIR(info.st_mode):
            _copy_tree(entry, target / entry.name)
        elif stat.S_ISREG(info.st_mode):
            _copy_file(entry, target / entry.name)
        else:
            raise OSError(f"not a file nor a folder: {entry.name}")
    fsync_dir(target)


def _copy_file(source: Path, target: Path) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    with source.open("rb") as reader, os.fdopen(os.open(target, flags, 0o600), "wb") as writer:
        while chunk := reader.read(_CHUNK):
            writer.write(chunk)
        writer.flush()
        os.fsync(writer.fileno())


def _renamed(source: Path, target: Path) -> bool:
    """``rename`` ``source`` to ``target``: ``False`` when they lie on two mounts (``EXDEV``), any other error raised."""
    try:
        os.rename(source, target)
    except OSError as exc:
        if exc.errno != errno.EXDEV:
            raise
        return False
    return True


def place_folder(data_dir: Path, source: Path, name: str, mode: int | None) -> None:
    """Put the restored folder ``source`` at ``<data dir>/<name>``, where nothing stands: a ``rename`` on the same file
    system, otherwise a synced copy in ``.restore/incoming/`` renamed into place. Two mounts of one file system (bind
    mounts of one host disk) share their device yet refuse the ``rename`` (``EXDEV``): the copy then. ``mode``: the mode
    of the folder it replaces, when there was one."""
    target = data_dir / name
    if not (_same_file_system(source, data_dir) and _renamed(source, target)):
        incoming = ensure_private_dir(incoming_dir(data_dir), data_dir)
        staged = incoming / name
        _remove(staged)
        _copy_tree(source, staged)
        os.rename(staged, target)
        fsync_dir(incoming)
    if mode is not None:
        with contextlib.suppress(OSError):
            os.chmod(target, mode)
    fsync_dir(data_dir)


def replace_folder(data_dir: Path, copy: Path, name: str, *, live: bool, staged: bool, mode: int | None) -> None:
    """One folder of the run: the live one removed, then the restored one, if the archive has it, in its place."""
    if live:
        _remove(data_dir / name)
        fsync_dir(data_dir)
    if staged:
        place_folder(data_dir, copy / name, name, mode)


# =============================================================================
# The way back
# =============================================================================


def restore_from_safety_backup(data_dir: Path, ref: SafetyBackupRef | None, live: dict[str, int | None]) -> None:
    """Put the data of before back: each of the four folders removed, then, for those that existed (``live``: name →
    mode), unpacked from the safety backup. Without a safety backup (``ref`` ``None``: nothing was protected) the folders
    stay empty. ``SafetyRestoreError`` when the archive cannot be read or an entry differs from its manifest: the whole
    archive is read back first, so that a safety backup that does not hold leaves every folder as it is (one a killed
    run never reached still holds the data of before)."""
    if ref is not None:
        problem = _check_safety_backup(data_dir, ref, folders=set(live))
        if problem is not None:
            raise SafetyRestoreError(f"The safety backup does not hold ({problem}): nothing was removed")
    try:
        for name in SWAPPED_FOLDERS:
            _remove(data_dir / name)
        with contextlib.suppress(OSError):
            _remove(incoming_dir(data_dir))
        fsync_dir(data_dir)
        if ref is None:
            for name, mode in live.items():
                os.mkdir(data_dir / name, 0o700 if mode is None else mode)
        else:
            _unpack_safety_backup(data_dir, ref, live)
        fsync_dir(data_dir)
    except SafetyRestoreError:
        raise
    except (OSError, zipfile.BadZipFile, ManifestError, EOFError, ValueError) as exc:
        raise SafetyRestoreError(f"The safety backup could not be put back: {type(exc).__name__}") from exc


def _unpack_safety_backup(data_dir: Path, ref: SafetyBackupRef, live: dict[str, int | None]) -> None:
    """Unpack the safety backup ``ref`` into the folders ``live`` names, empty, each with its mode at the end."""
    path = kept_dir(data_dir, ref.folder) / ref.file_name
    with path.open("rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != ref.sha256:
            raise SafetyRestoreError("The safety backup changed since the restore made it")
    with zipfile.ZipFile(path) as archive:
        manifest = read_manifest(archive)
        for name in live:
            os.mkdir(data_dir / name, 0o700)
        for entry in manifest.files:
            if entry.path.split("/", 1)[0] not in live:
                raise SafetyRestoreError("The safety backup holds a folder the data did not have")
            _unpack(archive, entry.path, entry.size, entry.sha256, data_dir / entry.path)
    for name, mode in live.items():
        _sync_tree(data_dir / name)
        if mode is not None:
            os.chmod(data_dir / name, mode)


def _unpack(archive: zipfile.ZipFile, entry: str, size: int, sha256: str, target: Path) -> None:
    """Write one entry of the safety backup at ``target``, never beyond its manifest size, its SHA-256 compared."""
    target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    digest = hashlib.sha256()
    written = 0
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    with archive.open(entry) as reader, os.fdopen(os.open(target, flags, 0o600), "wb") as writer:
        while written <= size and (chunk := reader.read(min(_CHUNK, size + 1 - written))):
            writer.write(chunk)
            digest.update(chunk)
            written += len(chunk)
        writer.flush()
        os.fsync(writer.fileno())
    if written != size or digest.hexdigest() != sha256:
        raise SafetyRestoreError("An entry of the safety backup differs from its manifest")


def _sync_tree(folder: Path) -> None:
    """Sync every folder below ``folder``, itself included: the files were synced when they were written."""
    for current, _dirs, _files in os.walk(folder):
        fsync_dir(Path(current))
