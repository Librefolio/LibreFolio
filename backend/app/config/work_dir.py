"""The folders an instance keeps outside its data directory: the work folder and the cache folder.

The data directory (on a hosting service, the customer's volume) holds only the customer's data. Whatever a job needs
only while it runs — a backup's copy of the database and its archive before it is kept, an archive uploaded for a
restore, a secure archive decrypted to be read — is written in the **work folder**; what can be fetched again but is
better kept — the fonts of the PDF viewer — in the **cache folder**. Neither holds anything the instance cannot lose.

- **Work folder**: ``LIBREFOLIO_WORK_DIR``, else ``<temporary folder>/librefolio-<user id>``, then one folder per instance,
  ``/<instance id>``. Its ``jobs/`` folder is emptied at every start, the jobs still running skipped.
- **Cache folder**: ``LIBREFOLIO_CACHE_DIR``, else ``<temporary folder>/librefolio-cache-<user id>``, then ``/<instance id>``. Never
  emptied at a start: each cache writes a temporary file and renames it, so a file is whole or absent.

The instance id is eight hexadecimal digits of the SHA-256 of the data directory's real path: two instances on one
machine, or two test lanes, never share a folder.

Both follow the same rules, checked every time a folder is asked for (``ensure_work_dir``, ``ensure_cache_dir``):

1. never inside the data directory, nor a folder that holds it;
2. the base folder and the instance's folder are created readable by their owner only (``0700``); when they exist they
   must be folders themselves (not links), owned by the user the app runs as, with no permission for group and others.

Otherwise ``WorkDirError``, which names the folder and the variable that moves it: the server does not start.

``SQLITE_TMPDIR`` (``sqlite_tmp_dir``) is the other way round: SQLite's temporary files hold the instance's data, so they
stay in the data directory, in ``.sqlite-tmp/``, emptied at every start (``prepare_sqlite_tmp_dir``). SQLite reads the
variable once per process, when ``sqlite3`` is imported: it is set before that (``point_sqlite_tmp_dir``).
"""

from __future__ import annotations

import hashlib
import os
import shutil
import stat
import tempfile
from pathlib import Path

from backend.app.config import _paths_overlap

#: The variable that moves the work folder.
WORK_DIR_VARIABLE = "LIBREFOLIO_WORK_DIR"
#: The variable that moves the cache folder.
CACHE_DIR_VARIABLE = "LIBREFOLIO_CACHE_DIR"
#: The base folders in the temporary folder, when the variables are not set.
WORK_BASE_NAME = "librefolio"
CACHE_BASE_NAME = "librefolio-cache"
#: Inside the work folder: the folders of the jobs, emptied at every start.
JOBS_FOLDER = "jobs"
#: The variable SQLite reads for its temporary files, and its folder inside the data directory.
SQLITE_TMPDIR_VARIABLE = "SQLITE_TMPDIR"
SQLITE_TMP_FOLDER = ".sqlite-tmp"
#: The permissions a folder of this module may have: none for group and others.
_FOREIGN_BITS = 0o077


class WorkDirError(RuntimeError):
    """A work or cache folder that breaks the rules: ``path`` the folder, ``variable`` the one that moves it."""

    def __init__(self, path: Path, variable: str, why: str):
        super().__init__(f"{path} {why}: set {variable} to a folder of the user LibreFolio runs as, outside the data directory and readable by its owner only")
        self.path = path
        self.variable = variable


def instance_id(data_dir: Path) -> str:
    """Eight hexadecimal digits of the SHA-256 of the data directory's real path: one folder per instance."""
    return hashlib.sha256(str(Path(data_dir).resolve()).encode("utf-8")).hexdigest()[:8]


def _default_name(name: str) -> str:
    """``name`` followed by the process's user id (``librefolio-1000``): on a machine several users share, each has a
    base folder of its own in the temporary folder, so a folder another user created first never stops the start.
    Where there are no user ids (Windows), the name alone: the temporary folder is the user's own there."""
    return f"{name}-{os.geteuid()}" if hasattr(os, "geteuid") else name


def _base(variable: str, default_name: str) -> Path:
    """The base folder: the variable when set (an absolute path), else ``default_name`` and the user id in the
    temporary folder."""
    raw = os.environ.get(variable, "").strip()
    if not raw:
        return Path(tempfile.gettempdir()) / _default_name(default_name)
    path = Path(raw).expanduser()
    if not path.is_absolute():
        raise WorkDirError(path, variable, "is not an absolute path")
    return path


def work_dir(data_dir: Path) -> Path:
    """The work folder of the instance of ``data_dir``, not checked nor created: ``ensure_work_dir`` does both."""
    return _base(WORK_DIR_VARIABLE, WORK_BASE_NAME) / instance_id(data_dir)


def cache_dir(data_dir: Path) -> Path:
    """The cache folder of the instance of ``data_dir``, not checked nor created: ``ensure_cache_dir`` does both."""
    return _base(CACHE_DIR_VARIABLE, CACHE_BASE_NAME) / instance_id(data_dir)


def _private_folder(path: Path, variable: str, *, parents: bool = False) -> None:
    """Create ``path`` readable by its owner only, or check the one there: a folder itself, the process's user's, nothing
    for group and others. ``WorkDirError`` otherwise."""
    try:
        path.mkdir(mode=0o700, parents=parents)
    except FileExistsError:
        pass
    except FileNotFoundError:
        raise WorkDirError(path, variable, "cannot be created: its parent folder is missing") from None
    except OSError as exc:
        raise WorkDirError(path, variable, f"cannot be created ({exc.strerror or type(exc).__name__})") from exc
    try:
        info = path.lstat()
    except OSError as exc:
        raise WorkDirError(path, variable, f"cannot be read ({exc.strerror or type(exc).__name__})") from exc
    if stat.S_ISLNK(info.st_mode):
        raise WorkDirError(path, variable, "is a link, not a folder")
    if not stat.S_ISDIR(info.st_mode):
        raise WorkDirError(path, variable, "is not a folder")
    if hasattr(os, "geteuid") and info.st_uid != os.geteuid():
        raise WorkDirError(path, variable, "belongs to another user")
    if info.st_mode & _FOREIGN_BITS:
        raise WorkDirError(path, variable, f"can be read by other users (permissions {stat.S_IMODE(info.st_mode):04o}, 0700 expected)")


def _ensure(data_dir: Path, folder: Path, variable: str) -> Path:
    """Check ``folder`` (base and instance) against the rules of the module, creating what is missing."""
    data = Path(data_dir).resolve()
    if _paths_overlap(folder.parent.resolve(), data) or _paths_overlap(folder.resolve(), data):
        raise WorkDirError(folder.parent, variable, "is inside the data directory, or holds it")
    _private_folder(folder.parent, variable, parents=True)
    _private_folder(folder, variable)
    return folder


def ensure_work_dir(data_dir: Path) -> Path:
    """The work folder of ``data_dir``'s instance, checked and created: ``WorkDirError`` when it breaks the rules."""
    return _ensure(data_dir, work_dir(data_dir), WORK_DIR_VARIABLE)


def ensure_cache_dir(data_dir: Path) -> Path:
    """The cache folder of ``data_dir``'s instance, checked and created: ``WorkDirError`` when it breaks the rules."""
    return _ensure(data_dir, cache_dir(data_dir), CACHE_DIR_VARIABLE)


def ensure_work_subdir(data_dir: Path, *parts: str) -> Path:
    """A folder inside the work folder (``jobs``, ``jobs/upload`` …), checked and created as the work folder is."""
    folder = ensure_work_dir(data_dir)
    for part in parts:
        folder = folder / part
        _private_folder(folder, WORK_DIR_VARIABLE)
    return folder


def ensure_cache_subdir(data_dir: Path, *parts: str) -> Path:
    """A folder inside the cache folder (``pdf-fonts`` …), checked and created as the cache folder is."""
    folder = ensure_cache_dir(data_dir)
    for part in parts:
        folder = folder / part
        _private_folder(folder, CACHE_DIR_VARIABLE)
    return folder


def sqlite_tmp_dir(data_dir: Path) -> Path:
    """Where SQLite writes its temporary files: ``<data dir>/.sqlite-tmp``."""
    return Path(data_dir) / SQLITE_TMP_FOLDER


def _operator_sqlite_tmpdir(own: Path) -> bool:
    """Whether ``SQLITE_TMPDIR`` is the operator's: set, and not a ``.sqlite-tmp`` folder, which only LibreFolio sets (a
    process inherits the one its parent set for its own data directory, replaced here)."""
    current = os.environ.get(SQLITE_TMPDIR_VARIABLE, "").strip()
    return bool(current) and Path(current) != own and Path(current).name != SQLITE_TMP_FOLDER


def point_sqlite_tmp_dir(data_dir: Path) -> Path | None:
    """Set ``SQLITE_TMPDIR`` to ``.sqlite-tmp/`` of the data directory, writing nothing: the folder, or ``None`` when the
    operator set their own. SQLite reads the variable once, when the ``sqlite3`` module is imported: so this runs
    before anything imports it (the top of ``backend/app/main.py``; the command line once it runs as the data
    directory's owner). Until the folder exists SQLite uses the system's temporary folder."""
    own = sqlite_tmp_dir(data_dir)
    if _operator_sqlite_tmpdir(own):
        return None
    os.environ[SQLITE_TMPDIR_VARIABLE] = str(own)
    return own


def prepare_sqlite_tmp_dir(data_dir: Path) -> Path | None:
    """Create ``.sqlite-tmp/`` of the data directory (0700) and empty it, at the server's start: the folder, or ``None``
    when the operator set their own ``SQLITE_TMPDIR`` (kept, and not emptied). The variable itself is set by
    ``point_sqlite_tmp_dir``, before ``sqlite3`` is imported. SQLite removes its files as soon as it opens them, so
    emptying the folder never takes one from a running process."""
    own = sqlite_tmp_dir(data_dir)
    if _operator_sqlite_tmpdir(own):
        return None
    own.mkdir(mode=0o700, exist_ok=True)
    info = own.lstat()
    if not stat.S_ISDIR(info.st_mode):
        raise WorkDirError(own, SQLITE_TMPDIR_VARIABLE, "is not a folder")
    own.chmod(0o700)
    for entry in own.iterdir():
        if entry.is_dir() and not entry.is_symlink():
            shutil.rmtree(entry, ignore_errors=True)
        else:
            entry.unlink(missing_ok=True)
    os.environ[SQLITE_TMPDIR_VARIABLE] = str(own)
    return own
