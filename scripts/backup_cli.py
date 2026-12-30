#!/usr/bin/env python3
# PYTHON_ARGCOMPLETE_OK
"""
Instance backup CLI: ``./dev.py backup …``.

The same archive as Settings › Administration › Backup: the database (a consistent copy, safe while the server runs),
the uploaded files, the broker reports and the risk scenarios, with a manifest. It holds every user's data: keep it
private.

Usage:
    ./dev.py backup create [--output PATH]     Write an archive (default: <data dir>/backups/)
    ./dev.py backup create --encrypt           A secure backup: an .lfbk only its password opens (asked twice)
    ./dev.py backup inspect ARCHIVE            Check an archive and show what it holds
    ./dev.py backup restore ARCHIVE --dry-run  Check an archive for a restore, on a copy: the instance stays as it is
    ./dev.py backup restore ARCHIVE [--yes]    The same check, then the restore: LibreFolio restarts at once to apply it
                                               (stopped, it applies it at its next start)
    ./dev.py backup restore ARCHIVE --instance-key-file FILE
                                               The same, with the instance key of the installation the archive
                                               came from: its saved provider keys are re-encrypted
    ./dev.py backup decrypt ARCHIVE -o ZIP     The archive inside a secure backup, as a plain .zip
    ./dev.py backup keygen --identity-file F   A key pair for sealed backups: F holds the private key (L3)
    ./dev.py backup create --recipient age1…   A sealed backup (.tar): only the private key opens its password
    ./dev.py backup create --sealed            The same, for the recipients of LIBREFOLIO_BACKUP_RECIPIENTS
    ./dev.py backup inspect|restore|decrypt ARCHIVE.tar --identity-file F
                                               A sealed backup, its password opened with the private key in F
    ./dev.py backup pending [--cancel]         The restore waiting for the next start, or the last one; --cancel drops it
    ./dev.py backup pending --allow-removing-backups
                                               Let it delete the kept backups it needs the room of, then restart
    ./dev.py backup pending --json             The same as one JSON line, for a machine (exit 0)
    ./dev.py backup pending --recover CHOICE   Act on it without asking: previous, cancel, owner (exit 0, 3, 4 or 5)
    ./dev.py backup --test-db create           Use the test data directory

A relative PATH or ARCHIVE starts from the project root, like every path given to dev.py. The password of a secure
backup is never an argument (every process sees a command line, the shell keeps it): ``--password-file FILE`` (a Docker
secret works), ``--password-stdin``, or typed at the terminal.

In Docker: ``docker compose exec librefolio python dev.py backup create``. Run as root, the command works as the owner of
the data directory, so every file it writes belongs to the server.
"""

from __future__ import annotations

import argparse
import contextlib
import getpass
import json
import os
import shutil
import stat
import sys
import time
from pathlib import Path

# Make the project importable when run directly (``python scripts/backup_cli.py``).
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.cli_base import text_to_stderr


def _human(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{size} B"


def _safe(text: object) -> str:
    """A value read from an archive or a restore's state, as the terminal may print it: control characters (escape
    sequences included) become ``?``, so an archive cannot drive the operator's terminal."""
    return "".join(char if char.isprintable() else "?" for char in str(text))


def _drop_root_privileges(data_dir: Path) -> str | None:
    """Run as the owner of the data directory when started as root (``docker compose exec`` without a user).

    The archive, the lock and the files SQLite creates beside the database then belong to the server's user, never to
    root. Returns an error message when the drop fails, ``None`` otherwise.
    """
    if not hasattr(os, "geteuid") or os.geteuid() != 0:
        return None
    owner = data_dir.stat()
    if owner.st_uid == 0:
        return None
    try:
        os.setgroups([])
        os.setgid(owner.st_gid)
        os.setuid(owner.st_uid)
    except OSError as exc:
        return f"cannot switch to the owner of {data_dir} ({owner.st_uid}:{owner.st_gid}): {exc}. Run the command as that user."
    return None


def _decrypt_as_owner(args) -> bool:
    """``decrypt`` writes a zip of every user's data: started as root where a data directory is (``docker compose exec``
    without a user), it runs as that directory's owner, as the other commands do, so the zip belongs to the server's
    user (B-19). Not root, or without a data directory (decrypting on another computer), it stays who it is, and never
    reads the data directory's setting. ``False`` after printing why the switch failed."""
    from backend.app.config import get_data_dir, set_test_mode  # noqa: PLC0415 — keep dev.py's start light

    if not hasattr(os, "geteuid") or os.geteuid() != 0:
        return True
    try:
        if args.test_db:
            set_test_mode(True)
        data_dir = get_data_dir()
    except ValueError as exc:
        print(f"❌ {exc}")
        return False
    if not data_dir.is_dir():
        return True
    problem = _drop_root_privileges(data_dir)
    if problem:
        print(f"❌ {problem}")
        return False
    return True


def _password_file_first(args) -> tuple[bool, str | None]:
    """``--password-file``, read before any switch of user, as ``create``, ``inspect`` and ``restore`` read it: a secret
    only root can read (a Docker secret) works for every command. ``(False, None)`` after printing why it gives no
    password; ``(True, None)`` without the option (the terminal and ``--password-stdin`` come later)."""
    if not getattr(args, "password_file", None):
        return True, None
    try:
        return True, _password(args, twice=False)
    except _PasswordProblem as exc:
        print(f"❌ {exc} ({exc.code})")
        return False, None


class _PasswordProblem(Exception):
    """No password could be read: ``code`` says why, in a stable word."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _password(args, *, twice: bool) -> str:
    """The password from ``--password-file``, from ``--password-stdin`` (a pipe), or typed at the terminal without being
    shown, ``--password-stdin`` at a terminal included (``twice`` to choose one). ``_PasswordProblem`` when there is
    none: no source, and no terminal to ask on."""
    from backend.app.config import SecretFileError  # noqa: PLC0415 — keep dev.py's start light

    # A sealed backup (L3): the password its key opened, handed to the command that opens the envelope inside.
    sealed_password = getattr(args, "sealed_password", None)
    if sealed_password is not None:
        return sealed_password
    password_file = getattr(args, "password_file", None)
    if password_file:
        try:
            return _read_secret(args, _requested(password_file), "password file")
        except SecretFileError as exc:
            raise _PasswordProblem("password_unreadable", str(exc)) from None
    # At a terminal, a line read would show the password as it is typed: --password-stdin asks it there as without it.
    if getattr(args, "password_stdin", False) and not sys.stdin.isatty():
        line = sys.stdin.readline().rstrip("\r\n")
        if not line:
            raise _PasswordProblem("password_required", "The standard input carried no password")
        return line
    if not sys.stdin.isatty():
        raise _PasswordProblem("password_required", "A password is needed: give it with --password-file or --password-stdin, or run the command at a terminal")
    try:
        password = getpass.getpass("   Password: ")
        if twice and getpass.getpass("   The same password again: ") != password:
            raise _PasswordProblem("password_mismatch", "The two passwords differ")
    except EOFError:
        raise _PasswordProblem("password_required", "No password was typed") from None
    if not password:
        raise _PasswordProblem("password_required", "No password was typed")
    return password


def _archive_password(args) -> str | None:
    """The password of a new secure backup, once it meets the rules (P12); ``None`` after saying why not."""
    from backend.app.services.platform.instance_backup.secure import ARCHIVE_PASSWORD_MAX_LENGTH, archive_password_problems, archive_password_rules  # noqa: PLC0415

    try:
        password = _password(args, twice=True)
    except _PasswordProblem as exc:
        print(f"❌ {exc} ({exc.code})")
        return None
    if len(password) > ARCHIVE_PASSWORD_MAX_LENGTH:
        print(f"❌ The password is longer than {ARCHIVE_PASSWORD_MAX_LENGTH} characters (password_too_long)")
        return None
    failed = archive_password_problems(password)
    if failed:
        minimum = next((rule.value for rule in archive_password_rules() if rule.code == "min_length"), None)
        print(f"❌ The password of a backup needs at least {minimum} characters, with an uppercase and a lowercase letter, a digit and a symbol (password_too_weak: {', '.join(failed)})")
        return None
    return password


def _unlock(args, path: Path, password: str | None = None):
    """The key of the secure backup at ``path``, from its password (``password``, when already read); ``None`` after
    saying why not."""
    from backend.app.services.platform.instance_backup.envelope import EnvelopeError, unlock  # noqa: PLC0415

    if password is None:
        try:
            password = _password(args, twice=False)
        except _PasswordProblem as exc:
            print(f"❌ {exc} ({exc.code})")
            return None
    try:
        return unlock(path, password)
    except EnvelopeError as exc:
        print(f"❌ {exc} ({exc.code})")
        return None


@contextlib.contextmanager
def _private_folder(data_dir: Path):
    """A new folder of the work folder, outside the data directory, that only its owner reads, removed with everything
    in it at the end. The ones killed runs left are removed first, once an hour old: the rule of ``leftovers.py``, which
    every start of the server applies too."""
    import tempfile  # noqa: PLC0415

    from backend.app.services.platform.instance_backup.leftovers import remove_stale_decrypt_folders  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.paths import INSPECT_WORK_PREFIX, ensure_work_jobs_dir  # noqa: PLC0415

    parent = ensure_work_jobs_dir(data_dir)
    remove_stale_decrypt_folders(parent, prefix=INSPECT_WORK_PREFIX)
    folder = Path(tempfile.mkdtemp(prefix=INSPECT_WORK_PREFIX, dir=parent))
    try:
        yield folder
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _requested(output: str) -> Path:
    """``--output`` as an absolute path: ``~`` is the home folder; a relative path starts from the working directory,
    which ``dev.py`` sets to the project root."""
    path = Path(output).expanduser()
    return path if path.is_absolute() else Path.cwd() / path


def _output_path(output: str | None, data_dir: Path, name: str) -> Path:
    """Where the archive goes: ``--output`` (a file, or a folder for it), or ``<data dir>/backups/<name>``."""
    from backend.app.services.platform.instance_backup.paths import backups_dir  # noqa: PLC0415 — keep dev.py's start light

    if not output:
        return backups_dir(data_dir) / name
    path = _requested(output)
    return path / name if path.is_dir() else path


def _free_path(folder: Path, name: str) -> Path:
    """``folder/name``, or ``<stem>-2``, ``<stem>-3`` … when a file already holds the name: an archive never replaces one."""
    candidate = folder / name
    stem, suffix = Path(name).stem, Path(name).suffix
    index = 2
    while candidate.exists() or candidate.is_symlink():
        candidate = folder / f"{stem}-{index}{suffix}"
        index += 1
    return candidate


def _check_output(output: str) -> str | None:
    """Refuse an ``--output`` the archive could not be written to, before any backup runs; a message, or ``None``.

    An existing folder receives the archive under its own name. Any other path is the archive's file: it must not exist
    yet, and the nearest folder of it that exists must be writable (the missing ones are created with the archive, so a
    backup that fails leaves no empty folder). The space there is checked once the archive's size is known.
    """
    path = _requested(output)
    if path.is_dir():
        folder = path
    else:
        if path.exists() or path.is_symlink():
            return f"{path} already exists: choose another name or folder"
        folder = path.parent
        while not folder.exists():
            folder = folder.parent
        if not folder.is_dir():
            return f"{folder} is not a folder: choose another path"
    if not os.access(folder, os.W_OK | os.X_OK):
        return f"cannot write into {folder}: choose another folder, or run the command as a user who can"
    return None


def _folders_to_create(folder: Path, existing: Path) -> list[Path]:
    """The folders from ``existing`` (excluded) down to ``folder`` (included), outermost first."""
    missing: list[Path] = []
    while folder != existing:
        missing.append(folder)
        folder = folder.parent
    return missing[::-1]


def _move_to(source: Path, target: Path) -> str | None:
    """Move ``source`` to ``target``, creating its missing folders; why it did not get there, or ``None``.

    When ``target`` is on another disk, its free space is checked first. On a failure nothing is left at ``target``, and
    the folders made for it are removed again (deepest first, when still empty).
    """
    created: list[Path] = []
    try:
        existing = target.parent
        while not existing.exists():
            existing = existing.parent
        size = source.stat().st_size
        if os.stat(existing).st_dev != os.stat(source).st_dev and shutil.disk_usage(existing).free < size:
            return f"not enough free space in {existing} for {_human(size)}"
        for folder in _folders_to_create(target.parent, existing):
            folder.mkdir()
            created.append(folder)
        shutil.move(str(source), str(target))
        return None
    except OSError as exc:
        if not source.exists() and target.exists():
            return None  # the archive got there; only the clean-up after the copy failed
        with contextlib.suppress(OSError):
            target.unlink(missing_ok=True)
        for folder in reversed(created):
            with contextlib.suppress(OSError):
                folder.rmdir()
        return f"cannot write {target}: {exc.strerror or exc}"


def _place_archive(source: Path, target: Path, data_dir: Path) -> tuple[Path, str | None]:
    """Move the finished archive to ``target``; when that fails, put it in ``<data dir>/backups/`` instead.

    Returns where the archive is, and why it is not at ``target`` (``None`` when it is). The archive is never lost: a
    move that fails half-way leaves no partial copy at ``target``, and when ``backups/`` cannot take it either, it stays
    in its work folder.
    """
    from backend.app.services.platform.instance_backup import jobs  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.paths import backups_dir  # noqa: PLC0415

    if target.exists() or target.is_symlink():
        problem = f"{target} already exists"
    else:
        problem = _move_to(source, target)
        if problem is None:
            return target, None

    fallback = _free_path(backups_dir(data_dir), source.name)
    if fallback.parent != target.parent:
        try:
            # The work folder may be on another disk: copied, then renamed, and only if the data disk keeps its reserve
            jobs._place_on_volume(source, fallback, source.stat().st_size)
            return fallback, problem
        except (OSError, jobs.BackupNoSpaceError):
            pass
    return source, problem


def _data_dir_for(args, *, need_database: bool = True) -> Path | None:
    """The data directory the command works on, once checked and once this process runs as its owner."""
    from backend.app.config import get_data_dir, set_test_mode  # noqa: PLC0415 — keep dev.py's start light
    from backend.app.services.platform.instance_backup.paths import database_path  # noqa: PLC0415

    if args.test_db:
        set_test_mode(True)
        print("ℹ️  Operating on the TEST data directory")
    data_dir = get_data_dir()
    if not data_dir.is_dir():
        print(f"❌ No data directory at {data_dir}")
        return None
    problem = _drop_root_privileges(data_dir)
    if problem:
        print(f"❌ {problem}")
        return None
    if need_database and not database_path(data_dir).is_file():
        print(f"❌ No database at {database_path(data_dir)}: nothing to back up")
        return None
    _use_sqlite_tmp_dir(data_dir)
    return data_dir


def _use_sqlite_tmp_dir(data_dir: Path) -> None:
    """SQLite's temporary files in ``.sqlite-tmp/`` of the data directory, as the server's: set once this process runs
    as the directory's owner, before anything imports ``sqlite3`` (SQLite reads the variable then). Nothing is
    written: until the server made the folder, SQLite uses the system's temporary folder."""
    from backend.app.config.work_dir import point_sqlite_tmp_dir  # noqa: PLC0415

    point_sqlite_tmp_dir(data_dir)


def _print_warnings(job, *, integrity: bool = True) -> None:
    """What the backup says of itself; ``integrity=False``: the damaged database was already said."""
    if integrity and "database_integrity" in job.warnings:
        print("⚠️  The database failed its integrity check: the archive keeps it as it is (./dev.py backup inspect shows the result)")
    if "foreign_key_violations" in job.warnings:
        print("⚠️  The database has foreign-key violations: the archive keeps it as it is")
    if "instance_key_unusable" in job.warnings:
        print("⚠️  The instance key cannot be used: the secure backup was made without it, so saved provider keys must be entered again after a restore")
    if job.skipped:
        print(f"⚠️  Left out ({len(job.skipped)}{'+' if len(job.skipped) >= 50 else ''}): links, special files, files or folders that could not be read, or files removed during the backup:")
        for entry in job.skipped:
            print(f"     {_safe(entry)}")


def _run_backup(data_dir: Path, password: str | None = None, recipients: tuple[str, ...] | None = None, keep: bool = True):
    """Run the backup in this process, printing its phases: the job's end state and the folder its archive is in, or
    ``None`` when the run could not start (another backup runs, ``backups/`` is not a plain folder, it cannot be written).
    ``password``: a secure backup; ``recipients``: a sealed one (L3). ``keep``: the instance keeps the backup in its own
    folder in ``backups/``; without it the caller moves the archive away (``--output``)."""
    from backend.app.config.work_dir import WorkDirError  # noqa: PLC0415
    from backend.app.services.platform.instance_backup import jobs  # noqa: PLC0415 — keep dev.py's start light
    from backend.app.services.platform.instance_backup.paths import BackupPathError, backups_dir  # noqa: PLC0415

    shown: list[str] = []

    def progress(phase: str, done: int, total: int) -> None:
        if not shown or shown[-1] != phase:
            shown.append(phase)
            print(f"   … {phase}")

    try:
        if recipients:
            return jobs.run_backup(origin="cli", data_dir=data_dir, progress=progress, recipients=recipients, keep=keep)
        return jobs.run_backup(origin="cli", data_dir=data_dir, progress=progress, password=password, keep=keep)
    except jobs.BackupBusyError:
        print("❌ Another backup is running (from the web interface or another command): try again when it ends")
    except BackupPathError as exc:
        if isinstance(exc.__cause__, WorkDirError):
            print(f"❌ {exc.__cause__}")  # the work folder, outside the data directory: the message names its variable
        else:
            print(f"❌ {exc.path} is not a plain folder (a link, or a file): backups are built in a folder of the data directory. Make it a folder; --output puts the archives on another disk.")
    except WorkDirError as exc:
        print(f"❌ {exc}")
    except OSError as exc:
        print(f"❌ The backup could not run in {backups_dir(data_dir)}: {exc.strerror or exc}")
    return None


def cmd_create(args) -> int:
    """Write a backup archive of the instance; with a password, a secure backup (an ``.lfbk`` envelope); with
    recipients, a sealed one (a ``.tar``, L3)."""
    ready, password, recipients = _create_protection(args)
    if not ready:
        return 1
    data_dir = _data_dir_for(args)
    if data_dir is None:
        return 1
    if args.output:
        problem = _check_output(args.output)
        if problem:
            print(f"❌ {problem}")
            return 1

    print(f"💾 Backing up {data_dir}")
    started = time.monotonic()
    result = _run_backup(data_dir, password, recipients, keep=not args.output)
    if result is None:
        return 1
    job, folder = result
    if job.status != "done" or job.file_name is None:
        _print_failed(job.error_code or "")
        _forget_job(job, data_dir)
        return 1
    if not args.output:
        return _kept_in_place(job, folder, data_dir, started)

    target = _output_path(args.output, data_dir, job.file_name)
    if target.name == job.file_name:
        # A folder receives the archive under its own name: another archive of the same second keeps its own.
        target = _free_path(target.parent, target.name)
    placed, problem = _place_archive(folder / job.file_name, target, data_dir)
    if placed.parent == folder:
        print("❌ The archive could not be moved to --output")
        print(f"   Why: {problem}.")
        _print_archive_waits(placed)
        _print_move_it_now()
        return 1
    _forget_job(job, data_dir)
    return _print_written(job, placed, problem, started)


def _forget_job(job, data_dir: Path) -> None:
    """Remove the job of a ``create`` that is over: its state in ``backups/.jobs`` and its work folder, the archive
    moved away first."""
    from backend.app.services.platform.instance_backup import jobs  # noqa: PLC0415

    with contextlib.suppress(jobs.BackupJobNotFoundError, jobs.BackupJobStateError, OSError):
        jobs.delete_job(job.job_id, data_dir=data_dir)


def _print_failed(error_code: str) -> None:
    """Why the build of a backup failed, by the code of its job."""
    if error_code != "backup_database_damaged":
        reason = {"backup_no_space": "not enough free space"}.get(error_code, "the cause is in the log above")
        print(f"❌ Backup failed ({error_code}): {reason}")
        return
    print("❌ Backup failed: the database is damaged (backup_database_damaged)")
    print("   SQLite cannot read it whole, so no copy of it can be made. LibreFolio never repairs it by itself.")
    print('\n👉 Before anything else, read "A Damaged Database" in the guide:')
    print("      https://librefolio.github.io/LibreFolio/admin/backup_restore/damaged_database/")


def _kept_in_place(job, folder: Path, data_dir: Path, started: float) -> int:
    """``create`` without ``--output``: the instance keeps the backup in its own folder of ``backups/`` and nothing is moved,
    unless its database is damaged (``_print_not_kept``).
    When that folder could not be made, the archive is still in its job folder, which expires after an hour: said, exit 1."""
    from backend.app.services.platform.instance_backup.paths import jobs_dir  # noqa: PLC0415

    archive = folder / job.file_name
    if "database_integrity" in job.warnings:
        return _print_not_kept(job, archive)
    if folder.parent == jobs_dir(data_dir):
        print("❌ Backup not kept: its folder in backups/ could not be made")
        _print_archive_waits(archive)
        print()
        print("👉 Move it within the hour: the next backup after that removes it")
        return 1
    return _print_written(job, archive, None, started)


def _print_not_kept(job, archive: Path) -> int:
    """A backup whose database is damaged, without ``--output``: the instance does not keep it (``jobs``), so the command
    says where the archive waits and until when. Exit 1: a script must not count on a backup that is about to go."""
    print("❌ Backup not kept: the database failed its integrity check, three copies out of three")
    print("   The sound backups in backups/ stay.")
    _print_archive_waits(archive)
    print(f"SHA-256: {job.file_sha256}")
    _print_warnings(job, integrity=False)
    _print_move_it_now()
    return 1


def _print_archive_waits(archive: Path) -> None:
    """Where an archive that is not in its place waits, alone on its line."""
    print("   The archive waits here:")
    print(f"      {archive}")


def _print_move_it_now() -> None:
    print()
    print("👉 Move it now if you want it")
    print("   Otherwise the next start of the server removes it, and so does the next backup after an hour.")


def _create_protection(args) -> tuple[bool, str | None, tuple[str, ...] | None]:
    """How ``create`` protects the archive: ``(ready, password, recipients)``, one of the two at most; not ready after
    saying why. A namespace built by hand (a script, a test) may lack the options: no protection, as before lot B4."""
    ready, recipients = _recipients_for(args)
    if not ready:
        return False, None, None
    if recipients is None and (getattr(args, "encrypt", False) or getattr(args, "password_file", None) or getattr(args, "password_stdin", False)):
        password = _archive_password(args)
        return password is not None, password, None
    return True, None, recipients


def _print_written(job, placed: Path, problem: str | None, started: float) -> int:
    """Say where the archive went, what it holds and how to keep it; the exit code of ``create``."""
    if problem:
        print(f"⚠️  {problem}: the archive was written to {placed} instead")
    else:
        print(f"✅ Backup written: {placed}")
    print(f"   {_human(job.file_size or 0)} in {time.monotonic() - started:.1f} s")
    print(f"SHA-256: {job.file_sha256}")
    _print_warnings(job)
    if job.sealed:
        print(f"🔏 Sealed for {len(job.sealed_recipients)} key{'s' if len(job.sealed_recipients) != 1 else ''}: only the matching private key opens its password, and this server cannot.")
    elif job.encrypted:
        print("🔐 Encrypted with your password: only that password opens it, and LibreFolio cannot recover a lost one.")
    else:
        print("🔒 The archive holds every user's data: keep it private.")
    return 1 if problem else 0


def cmd_inspect(args) -> int:
    """Check an archive against its manifest and print what it holds; a secure backup is decrypted first, in a private
    folder of the work folder removed at the end; a sealed one is opened with its key first (L3)."""
    from backend.app.services.platform.instance_backup.archive import ArchiveError, check_archive  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.envelope import is_envelope  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.manifest import ManifestError  # noqa: PLC0415

    sealed = _sealed_first(args, cmd_inspect)
    if sealed is not None:
        return sealed
    path = Path(args.archive).expanduser()
    if not path.is_file():
        print(f"❌ No file at {path}")
        return 1
    if is_envelope(path):
        return _inspect_envelope(args, path)
    try:
        check = check_archive(path, verify=not args.no_verify)
    except (ArchiveError, ManifestError) as exc:
        print(f"❌ {exc} ({exc.code})")
        return 1
    return _print_check(path, check)


def _inspect_envelope(args, path: Path) -> int:
    """``inspect`` of a secure backup: its password, then the archive inside it, decrypted in a private folder."""
    from backend.app.services.platform.instance_backup.archive import ArchiveError, check_archive  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.envelope import EnvelopeError, decrypt_file  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.manifest import ManifestError  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.paths import BackupPathError  # noqa: PLC0415

    key = _unlock(args, path)
    if key is None:
        return 1
    data_dir = _data_dir_for(args, need_database=False)
    if data_dir is None:
        return 1
    try:
        with _private_folder(data_dir) as folder:
            clear = folder / "archive.zip"
            print(f"🔓 Decrypting {path}")
            try:
                decrypt_file(path, clear, key)
                check = check_archive(clear, verify=not args.no_verify)
            except (EnvelopeError, ArchiveError, ManifestError) as exc:
                print(f"❌ {exc} ({exc.code})")
                return 1
            except OSError as exc:
                print(f"❌ The archive could not be decrypted in {folder}: {exc.strerror or exc}")
                return 1
            return _print_check(path, check, encrypted=True)
    except BackupPathError as exc:
        # The work folder, outside the data directory: its own message names the variable that moves it
        print(f"❌ {exc.__cause__ or exc}")
        return 1
    except OSError as exc:
        print(f"❌ The work folder could not be prepared for the decrypted archive: {exc.strerror or exc}")
        return 1


def _print_check(path: Path, check, *, encrypted: bool = False) -> int:
    """Print what ``check_archive`` found; the exit code."""
    manifest = check.manifest
    files = manifest.files[1:]
    print(f"📦 {path}")
    print(f"   Made by LibreFolio {_safe(manifest.app_version)} ({manifest.origin}) on {manifest.created_at:%Y-%m-%d %H:%M:%S} UTC")
    print(f"   Database: revision {_safe(manifest.alembic_revision or 'unknown')}, {_human(manifest.files[0].size)}, integrity {_safe(manifest.database.integrity_check)}")
    print(f"   Rows: {sum(manifest.database.tables.values())} in {len(manifest.database.tables)} tables")
    print(f"   Files: {len(files)}, {_human(sum(entry.size for entry in files))}")
    if encrypted:
        print("   Secure backup: decrypted with its password")
    print(f"   Instance key: {'included' if manifest.instance_key.included else 'not included'}")
    for label, entries in (("missing", check.missing), ("different from the manifest", check.mismatched), ("not in the manifest", check.unexpected)):
        if entries:
            print(f"❌ {len(entries)} entr{'y' if len(entries) == 1 else 'ies'} {label}: {', '.join(_safe(entry) for entry in entries[:5])}{' …' if len(entries) > 5 else ''}")
    if not check.ok:
        return 1
    print("✅ Every entry matches the manifest" if check.verified else "ℹ️  The entry names match the manifest; their contents were not read (--no-verify)")
    return 0


_STAGE_WARNINGS = {
    "rows_changed": "The upgrade changed the rows of some tables (listed above)",
    "foreign_key_violations": "The backup's database has broken references: they are kept as they are",
    "foreign_key_violations_added": "The upgrade added broken references to the copy",
    "control_totals_changed": "The ledger's totals differ from those the backup recorded (listed above)",
    "control_totals_unreadable": "The ledger's totals could not be read on the copy",
    "non_iso_currencies": "Some currency codes in the backup are not ISO 4217 codes, names or numbers an earlier version saved: an edit of their rows is refused until they are corrected (./dev.py db currencies lists them after the restore)",
    "credentials_from_backup": "After a restore you sign in with the backup's credentials; every session open now ends",
    "confirming_account_not_in_backup": "Your account is not among the administrators of this backup: after the restart you cannot sign in with it",
    "users_over_limit": "The backup holds more active accounts than this instance accepts (said above, with the numbers)",
}
#: Said apart, never as a ⚠️ line (L3): the first is the sentence under the administrators; the second comes only from
#: the API, for the administrator who reads the report.
_STAGE_WARNINGS_SAID_APART = frozenset({"credentials_from_backup", "confirming_account_not_in_backup", "users_over_limit"})
_STAGE_BLOCKERS = {
    "no_administrator": "The backup has no active administrator: after a restore nobody could manage the instance",
}


def _blocker_line(report, code: str) -> str:
    """The sentence of a blocker; the space limit's carries the numbers and the way out (C8), or, when only the disk lacks
    room (CLD-3a), how much to free on it."""
    if code != "storage_limit":
        return _STAGE_BLOCKERS.get(code, code)
    if report.storage_reason == "disk":
        from backend.app.services.platform.storage_limit import disk_reserve_bytes  # noqa: PLC0415 — only for this sentence

        return f"The restore would leave the disk with less free than the {_human(disk_reserve_bytes())} LibreFolio always keeps: free at least {_human(report.storage_disk_missing_bytes)} on it, and check again"
    needed = -(-(report.storage_required_bytes or 0) // (1024 * 1024))
    line = f"The data after the restore would take {_human(report.storage_required_bytes or 0)}, past the space limit of {report.storage_limit_mb} MB: " f"set LIBREFOLIO_STORAGE_LIMIT_MB to at least {needed} for this command (0 for no limit), or raise the limit in Files › Advanced, and check again"
    if report.storage_disk_missing_bytes:
        line += f"; the disk also needs at least {_human(report.storage_disk_missing_bytes)} more free"
    return line


def _print_totals(report) -> None:
    """How the ledger's control totals the backup recorded compare with the copy's (lot B-13)."""
    status = report.control_totals
    if status == "same":
        print("   Ledger totals: the same as when the backup was made")
    elif status == "changed":
        count = report.control_totals_differences_count
        print(f"⚠️  Ledger totals differ from the backup's ({count} line{'' if count == 1 else 's'}):")
        for line in report.control_totals_differences:
            what = f"{_safe(line.currency)} cash" if line.kind == "cash" else f"asset {line.asset_id} quantity"
            print(f"     broker {line.broker_id}, {what}: {_safe(line.before or '—')} → {_safe(line.after or '—')}")
        if count > len(report.control_totals_differences):
            print(f"     … and {count - len(report.control_totals_differences)} more")
    elif status == "absent":
        print("   Ledger totals: not recorded in this archive")
    elif status == "other_version":
        print("   Ledger totals: recorded by another version of the method, not compared")
    else:
        print("⚠️  Ledger totals: could not be read on the copy")


def _print_key_and_secrets(report, instance_key_given: bool = False) -> None:
    """The instance key of the archive, and what becomes of the saved provider keys (lot B4): re-encrypted with this
    instance's key, or to enter again. ``instance_key_given``: ``--instance-key-file`` was given (B-18)."""
    if report.encrypted:
        print("   Secure backup: decrypted with its password")
    given = "; given with --instance-key-file" if instance_key_given and not report.instance_key_included else ""
    print(f"   Instance key: {'included' if report.instance_key_included else 'not included'}{given}")
    _print_given_key(report, instance_key_given)
    if report.secrets_rekeyed:
        print(f"   Saved provider keys: {report.secrets_rekeyed} re-encrypted with this instance's key")
    unreadable = report.secrets_unreadable.system + report.secrets_unreadable.user
    if unreadable:
        print(f"⚠️  {unreadable} saved provider key{'s' if unreadable != 1 else ''} cannot be read with this instance's key: enter {'them' if unreadable != 1 else 'it'} again after the restore")


def _print_given_key(report, instance_key_given: bool) -> None:
    """What became of ``--instance-key-file`` (B-18): not used when the archive carries its own key (decision D1); said
    when it re-encrypted none of the saved provider keys, and why (decision D2)."""
    if not instance_key_given:
        return
    if report.instance_key_included:
        print("ℹ️  The archive carries its own instance key: --instance-key-file is not used")
        return
    if report.secrets_rekeyed or not report.secrets_unreadable.system + report.secrets_unreadable.user:
        return
    from backend.app.services.platform.instance_key import instance_key_status  # noqa: PLC0415

    # This instance's own key unusable re-encrypts nothing, whatever the key given: then it is not the given key's fault.
    # Nor when it has none yet: the check, which needed it, could not create it (B-34, H's LOW-1: `secrets/` not writable).
    status = instance_key_status()
    problem = status.problem or (f"{status.path}: there is no instance key yet, and it could not be created" if status.source == "not_created" else None)
    if problem is not None:
        print(f"⚠️  This instance's own key cannot be used, so nothing was re-encrypted with the key given: {_safe(problem)}")
        return
    print("⚠️  The key given with --instance-key-file reads none of the saved provider keys: it is not the key of the instance this backup came from")


def _print_stage_report(report, *, instance_key_given: bool = False) -> None:
    backup = report.backup
    print(f"📦 Made by LibreFolio {_safe(backup.app_version)} ({backup.origin}) on {backup.created_at:%Y-%m-%d %H:%M:%S} UTC")
    if report.action == "same":
        print(f"   Database: revision {_safe(backup.alembic_revision)}, this LibreFolio's own: restored as it is")
    else:
        print(f"   Database: revision {_safe(backup.alembic_revision)}, upgraded on the copy to {report.head_revision} ({len(report.migrations)} migration{'s' if len(report.migrations) != 1 else ''}):")
        for migration in report.migrations:
            print(f"     - {migration.revision}: {migration.message}")
    if report.post_migration_fixes:
        print(f"   Post-migration fixes applied to the copy: {', '.join(report.post_migration_fixes)}")
    changed = [f"{_safe(name)} ({rows.before if rows.before is not None else '—'} → {rows.after if rows.after is not None else '—'})" for name, rows in report.tables.items() if (rows.before or 0) != (rows.after or 0)]
    rows = sum(table.after or 0 for table in report.tables.values())
    print(f"   Rows: {rows} in {sum(1 for table in report.tables.values() if table.after is not None)} tables, {_human(report.database_size)}")
    if changed:
        print(f"   Changed by the upgrade: {', '.join(changed[:10])}{' …' if len(changed) > 10 else ''}")
    print(f"   Files: {report.files}, {_human(report.files_size)}")
    _print_totals(report)
    _print_key_and_secrets(report, instance_key_given)
    if report.administrators:
        print(f"   Administrators: {', '.join(_safe(name) for name in report.administrators)}")
        print("   After a restore you sign in with one of them, with the password of then; every session open now ends.")
        print("   Invitations and links sent before the restore will have expired: send them again if needed.")
    for line in [*_owner_lines(report), *_users_lines(report)]:
        print(line)
    for code in report.warnings:
        if code not in _STAGE_WARNINGS_SAID_APART:
            print(f"⚠️  {_STAGE_WARNINGS.get(code, code)}")
    for code in report.blockers:
        print(f"❌ {_blocker_line(report, code)}")


#: What to do after a restore that found nobody for the owner (B5-1j): ``user reassign-owner`` names one.
_NO_OWNER_LINE = "⚠️  No owner: no account of the backup can be taken for it. The restore goes on; name one afterwards with ./dev.py user reassign-owner <username>"


_NO_OWNER_PENDING_LINE = "⚠️  No owner was assigned at the restore: no account of the backup could be taken for it. Name one with ./dev.py user reassign-owner <username>"


def _users_lines(report) -> list[str]:
    """A backup with more active accounts than ``LIBREFOLIO_MAX_USERS`` allows (B5-1k2): said, never refused. No name or
    address. Nothing when it fits."""
    if report.users_over_limit <= 0:
        return []
    return [f"⚠️  The backup holds {report.users_active} active accounts; this instance accepts {report.users_limit} (LIBREFOLIO_MAX_USERS): at the first sign-in the administrator chooses who keeps access, the others are deactivated (not deleted)"]


def _owner_lines(report) -> list[str]:
    """What a restore confirmed here does about the owner of a managed instance with ``LIBREFOLIO_ADMIN_EMAIL`` set
    (B5-1j): the account it gives the owner, by username (it comes from the archive: ``_safe``), or that there is none; or
    that the backup cannot be restored as it is. Nothing elsewhere. Never an address: the owner's link goes to the
    owner's own, which is not printed."""
    from backend.app.services.platform.instance_backup.apply import owner_plan  # noqa: PLC0415 — keep dev.py's start light

    plan = owner_plan(report)
    if plan is None:
        return []
    if report.owner_conflicts:
        return ["❌ The backup cannot give the owner their account: remove the duplicate account or free the address in the instance the backup comes from, make a new backup, and check it again"]
    if plan.user_id is None:
        return [_NO_OWNER_LINE]
    return [f"👤 The owner's account will be {_safe(plan.username)}: its password is closed at the restore, and a link to choose a new one goes to the owner's address (or the owner uses Forgot password?)"]


_ROLLBACK_REASONS = {
    "first_start_failed": "the first start after it did not complete",
    "swap_interrupted": "the start that applied it was interrupted",
    "swap_failed": "its safety backup could not be made, or its folders could not be put in place",
    "stage_missing": "its checked copy was gone",
    "stage_expired": "it expired 24 hours after its confirmation, before any start applied it, and the data was not touched",
    "allowed_backups_not_enough": "the backups it was allowed to delete were not enough to make room for the safety backup, and the data was not touched",
}


def rollback_words(state) -> str:
    """Why a restore was rolled back, in words."""
    return _ROLLBACK_REASONS.get(state.reason or "", "for a reason this LibreFolio does not know")


def _when(moment) -> str:
    from datetime import UTC  # noqa: PLC0415

    return f"{moment.astimezone(UTC):%Y-%m-%d %H:%M:%S} UTC" if moment is not None else "an unknown date"


def _confirmed(args) -> bool | None:
    """Whether the restore is confirmed: ``--yes``, or the word ``restore`` typed at the terminal. ``None`` without a
    terminal to ask on."""
    if args.yes:
        return True
    if not sys.stdin.isatty():
        return None
    try:
        answer = input('   Type "restore" to restore this archive now (LibreFolio, if it runs, restarts for everybody): ')
    except EOFError:
        return False
    return answer.strip() == "restore"


def _instance_blocked() -> bool:
    """Whether the hosting provider blocks the instance (``LIBREFOLIO_BLOCKED``): a restore confirmed now waits for the
    unblock (developer decision P7). A value that cannot be read counts as blocked, as at the start."""
    from backend.app.config.platform import instance_blocked  # noqa: PLC0415 — keep dev.py's start light

    try:
        return instance_blocked()
    except ValueError:
        return True


def _confirm(args, report, data_dir: Path) -> bool:
    """Ask, then confirm the restore of the checked copy; whether a start applies it now. ``cmd_restore`` says what comes next."""
    from backend.app.services.platform.instance_backup.apply import RestoreBackupsNotRemovableError, RestoreStateError, confirm_restore  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.paths import BackupPathError  # noqa: PLC0415
    from scripts import backup_room  # noqa: PLC0415

    allowed = backup_room.permission(args, report, data_dir)
    if allowed is None:
        return False
    answer = _confirmed(args)
    if answer is None:
        print("❌ No terminal to ask on: add --yes to confirm the restore. Nothing restored: the copy was removed.")
        return False
    if not answer:
        print("Nothing restored: the copy was removed.")
        return False
    try:
        confirm_restore(report.stage_id, confirmed_by="cli", confirmed_via="cli", allow_removing_backups=allowed, data_dir=data_dir)
    except RestoreStateError as exc:
        print(f"❌ {exc} ({exc.code})")
        if isinstance(exc, RestoreBackupsNotRemovableError):
            print("\n👉 Restore the archive again: the list is made anew")
        return False
    except BackupPathError as exc:
        print(f"❌ {exc.path} is not a plain folder (a link, or a file): the restore waits in a folder of the data directory")
        return False
    return True


def _apply_now(data_dir: Path, stage_id: str) -> int:
    """What follows a confirmation: LibreFolio restarts at once and the command waits for the outcome, as in the app; or the
    restore waits for the next start, where a restart would not apply it. The exit code."""
    from backend.app.services.platform.instance_backup.apply import serving_now  # noqa: PLC0415 — keep dev.py's start light
    from scripts import backup_restart  # noqa: PLC0415

    serving = serving_now(data_dir)  # asked once: what follows must not find another answer
    waits = _why_no_restart(serving)
    if waits is None:
        print("✅ The restore is confirmed: LibreFolio restarts now to apply it, and every session ends.")
        _print_owner_of_confirmed(stage_id, data_dir)
        return backup_restart.restart_and_follow(data_dir, stage_id, serving)
    print(f"✅ The restore waits for the next start of the server{waits}")
    print("   That start replaces the database and the files, and ends every session: sign in with an administrator of the backup.")
    _print_owner_of_confirmed(stage_id, data_dir)
    print("   ./dev.py backup pending shows it; ./dev.py backup pending --cancel drops it.")
    if _instance_blocked():
        print(INSTANCE_BLOCKED_LINE)
    return 0


def _why_no_restart(serving: str) -> str | None:
    """Why LibreFolio is not asked to restart for the restore just confirmed, as the end of the sentence that says it waits;
    ``None`` when it is asked. The one place for such a reason: stopping everybody for a start that would only leave the
    restore waiting helps nobody. ``serving``: ``apply.serving_now``."""
    if _instance_blocked():
        return ": restart LibreFolio within 24 hours to apply it."
    if serving == "free":
        return ", which is not running: start LibreFolio within 24 hours to apply it."
    return None


def _print_owner_of_confirmed(stage_id: str, data_dir: Path) -> None:
    """The owner line again, once the restore is confirmed (``_owner_lines`` of the checked copy, still there)."""
    from backend.app.services.platform.instance_backup.staging import read_report  # noqa: PLC0415 — keep dev.py's start light

    try:
        report = read_report(data_dir, stage_id)
    except (FileNotFoundError, OSError):
        return
    for line in _owner_lines(report):
        print(line)


def _restore_already_active(data_dir: Path) -> bool:
    """Whether a restore waits for the next start, or is being applied, or its state cannot be read (B-32): then no other
    one is checked (said once)."""
    from backend.app.services.platform.instance_backup.apply import ACTIVE, RestoreStateUnreadableError, read_restore  # noqa: PLC0415

    try:
        waiting = read_restore(data_dir)
    except RestoreStateUnreadableError as exc:
        print(f"❌ {exc} ({exc.code})")
        return True
    if waiting is None or waiting.status not in ACTIVE:
        return False
    print("❌ A restore already waits for the next start: ./dev.py backup pending --cancel drops it (restore_already_pending)")
    return True


def _check_on_a_copy(path: Path, data_dir: Path, key=None, instance_key: str | None = None):
    """Check the archive on a copy, printing its phases: the report, or ``None`` when it was refused (said why).
    ``key``: the key of a secure backup; ``instance_key``: the one ``--instance-key-file`` gave (B-18)."""
    from backend.app.services.platform.instance_backup.paths import BackupPathError, work_jobs_dir  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.staging import StagingBusyError, StagingError, stage_archive  # noqa: PLC0415

    shown: list[str] = []

    def progress(phase: str, done: int, total: int) -> None:
        if not shown or shown[-1] != phase:
            shown.append(phase)
            print(f"   … {phase}")

    readable, max_unpacked = _restore_limit()
    if not readable:
        return None
    print(f"🔎 Checking {path} on a copy, in {work_jobs_dir(data_dir)}")
    try:
        return stage_archive(path, data_dir, progress=progress, key=key, instance_key=instance_key, max_unpacked=max_unpacked)
    except StagingBusyError:
        print("❌ Another archive is being checked (from the web interface or another command): try again when it ends")
    except StagingError as exc:
        print(f"❌ {exc} ({exc.code})")
    except BackupPathError as exc:
        print(f"❌ {exc.path} is not a plain folder (a link, or a file): the check needs plain folders in the data and work folders")
    return None


def _restore_limit() -> tuple[bool, int | None]:
    """``LIBREFOLIO_BACKUP_MAX_RESTORE_MB`` in bytes (``None``: no limit), the rule of the server's checks (B-35): one
    command overrides it with ``LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0``. ``(False, None)`` after saying why it cannot be
    read."""
    from backend.app.config import ProfileDefaultError  # noqa: PLC0415 — keep dev.py's start light
    from backend.app.config.backup import BackupConfigError, backup_max_restore_mb  # noqa: PLC0415

    try:
        limit_mb = backup_max_restore_mb()
    except (BackupConfigError, ProfileDefaultError) as exc:
        print(f"❌ {exc} (backup_restore_unavailable)")
        return False, None
    return True, (limit_mb * 1024 * 1024 if limit_mb else None)


def cmd_restore(args) -> int:
    """Check an archive for a restore on a copy and say what a restore would do; without ``--dry-run``, then confirm the
    restore and restart LibreFolio to apply it (``_apply_now``): only once the check's own files are gone, the private copy
    of a sealed backup's envelope above all, which would take the room the safety backup needs."""
    confirmed: list[tuple[Path, str]] = []

    def check(given) -> int:
        return _check_and_confirm(given, confirmed)

    sealed = _sealed_first(args, check)
    code = check(args) if sealed is None else sealed
    return _apply_now(*confirmed[0]) if confirmed else code


def _check_and_confirm(args, confirmed: list[tuple[Path, str]]) -> int:
    """The check of ``cmd_restore`` and its confirmation: the data directory and the stage of a restore confirmed are added to
    ``confirmed``; the exit code of everything else."""
    from backend.app.services.platform.instance_backup.staging import remove_stage  # noqa: PLC0415

    path = Path(args.archive).expanduser()
    if not path.is_file():
        print(f"❌ No file at {path}")
        return 1
    ready, key, instance_key = _restore_keys(args, path)
    if not ready:
        return 1
    data_dir = _data_dir_for(args, need_database=False)
    if data_dir is None or (not args.dry_run and _restore_already_active(data_dir)):
        return 1
    report = _check_on_a_copy(path, data_dir, key, instance_key)
    if report is None:
        return 1
    keep = False
    try:
        _print_stage_report(report, instance_key_given=instance_key is not None)
        if not report.restorable:
            return 1
        if args.dry_run:
            print("✅ The archive can be restored. Dry run: the instance was left as it is, and the copy removed.")
            return 0
        keep = _confirm(args, report, data_dir)
        if keep:
            confirmed.append((data_dir, report.stage_id))
        return 0 if keep else 1
    finally:
        if not keep:
            remove_stage(data_dir, report.stage_id)


def _restore_keys(args, path: Path) -> tuple[bool, object, str | None]:
    """What ``restore`` reads before any switch of user, in this order: ``--instance-key-file`` (B-18), then the key of a
    secure backup (its password). ``(ready, key, instance_key)``; not ready after saying why one is missing."""
    from backend.app.services.platform.instance_backup.envelope import is_envelope  # noqa: PLC0415

    found, instance_key = _instance_key_from_file(args)
    if not found:
        return False, None, None
    key = None
    if is_envelope(path):
        key = _unlock(args, path)
        if key is None:
            return False, None, None
    return True, key, instance_key


def _read_secret(args, path: Path, label: str) -> str:
    """The secret in the file ``path`` (B-38, H-47): from a regular file only, so a FIFO never hangs the command nor a
    folder or a device is read; and, started as root, not reached through a link inside the data directory, whose owner,
    LibreFolio's user, could point it at a file only root may read. A link elsewhere is followed, as Kubernetes mounts
    its secrets. The file is opened once, and checked and read through that descriptor (``read_secret_file``).
    ``SecretFileError`` otherwise, the content never read."""
    from backend.app.config import read_secret_file  # noqa: PLC0415 — keep dev.py's start light

    data_dir = _data_dir_setting(args) if hasattr(os, "geteuid") and os.geteuid() == 0 else None
    return read_secret_file(path, label, regular_only=True, no_links_under=data_dir)


def _data_dir_setting(args) -> Path | None:
    """The data directory as set, without creating it; ``None`` when the setting cannot be read (then nothing is
    checked against it)."""
    from backend.app.config import get_data_dir, set_test_mode  # noqa: PLC0415 — keep dev.py's start light

    try:
        if getattr(args, "test_db", False):
            set_test_mode(True)
        return get_data_dir()
    except ValueError:
        return None


def _instance_key_from_file(args) -> tuple[bool, str | None]:
    """``restore --instance-key-file``: the instance key of the installation the archive came from (B-18), read before any
    switch of user, as ``--password-file`` is: a key only root can read (a Docker secret) works. ``(True, None)``
    without the option; ``(False, None)`` after saying why it cannot be read. The key itself is never printed."""
    key_file = getattr(args, "instance_key_file", None)
    if not key_file:
        return True, None
    from backend.app.config import SecretFileError  # noqa: PLC0415 — keep dev.py's start light

    try:
        return True, _read_secret(args, _requested(key_file), "instance key file")
    except SecretFileError as exc:
        print(f"❌ {exc} (instance_key_unreadable)")
        return False, None


#: The hosting provider's block, after a confirmation and in ``dev.py backup pending``.
INSTANCE_BLOCKED_LINE = "⚠️  The hosting provider blocked this instance: the restore waits until it is unblocked (instance_blocked)"
#: Why a restore waits, as ``dev.py backup pending`` says it (``other_data_directory`` names the folder: apart).
_WAITING_LINES = {
    "backup_running": "⚠️  At the last start a backup was running: the next start applies it (backup_running)",
    "server_running": "⚠️  At the last start another server process was serving the data directory: restart the whole server to apply it (server_running)",
    "no_space": "⚠️  At the last start the data disk had no room for the safety backup: free some space, then restart the server (no_space)",
}


#: The instance is closed for the owner of a restore that another one, on top of it, was confirmed over.
_CLOSED_MEANWHILE_LINE = "⚠️  LibreFolio serves no data meanwhile: the owner has no account in the data of now"


def _print_pending(data_dir: Path, state, backup: str) -> None:
    """A restore that waits, and why the last start left it waiting. ``backup``: the backup it restores, in words."""
    from backend.app.services.platform.instance_backup.apply import owner_assignment_problem  # noqa: PLC0415 — keep dev.py's start light
    from scripts import backup_room  # noqa: PLC0415

    print("⏳ A restore waits for the next start of the server")
    print(f"   {backup}; confirmed by {_safe(state.confirmed_by)} on {_when(state.confirmed_at)}")
    if state.waiting == "other_data_directory":
        print(f"⚠️  It was confirmed for another data directory ({_safe(state.data_dir)}): this one does not apply it (other_data_directory)")
    elif state.waiting == "no_space" and backup_room.print_waiting(data_dir, state):
        pass
    elif state.waiting in _WAITING_LINES:
        print(_WAITING_LINES[state.waiting])
    # What the last start found, or the block read now: a restore confirmed on a blocked instance waits for the unblock.
    # A copy of another data directory never applies it, unblocked or not: there the block says nothing.
    if state.waiting == "instance_blocked" or (state.waiting != "other_data_directory" and _instance_blocked()):
        print(INSTANCE_BLOCKED_LINE)
    if owner_assignment_problem(data_dir) is not None:
        print(_CLOSED_MEANWHILE_LINE)
        print("\n👉 To give the owner an account first, drop this restore:\n      ./dev.py backup pending --cancel")


def _print_restore_state(data_dir: Path, state) -> None:
    if state is None:
        print("ℹ️  No restore waits for the next start")
        return
    from backend.app.services.platform.instance_backup.apply import owner_assignment_problem  # noqa: PLC0415 — keep dev.py's start light
    from scripts import backup_room  # noqa: PLC0415

    backup = f"backup made by LibreFolio {_safe(state.backup_app_version)} on {_when(state.backup_created_at)}"
    if state.status == "pending":
        _print_pending(data_dir, state, backup)
    elif state.status == "committed":
        if state.undone is not None:
            _print_restore_state(data_dir, state.undone)
            print()
        print(f"✅ {'The last restore' if state.undone is None else 'The restore before it'} was applied on {_when(state.finished_at)}: {backup}")
        _print_owner_outcome(state, data_dir)
    elif state.status == "rolled_back" and state.reason == "allowed_backups_not_enough":
        backup_room.print_cancelled_itself(data_dir, state, last=True)
    elif state.status == "rolled_back":
        print(f"⚠️  The last restore was rolled back on {_when(state.finished_at)}, the data is as it was before: {rollback_words(state)} ({state.reason})")
        if state.safety_backup_restored:
            print("   The data of before was put back from the safety backup the start made before the restore")
    elif state.mode == "swap":
        print("⛔ A restore made by an earlier version stopped half way, and this version does not start on it")
        print("👉 Start once the version you used before: it puts the data in order. Then update again.")
    else:
        print("⏳ A restore is being applied by the server")
    # Undone, but the restore before it could not be written back (a full disk): the next start does it.
    if state.status == "rolled_back" and state.owner_owed is not None and owner_assignment_problem(data_dir) is not None:
        print(f"\n{_CLOSED_MEANWHILE_LINE}")
        print("\n👉 If the data disk is full, free some space. Then restart the server, which tries again")
        print("👉 After that, this command says what to do for the owner:\n      ./dev.py backup pending")


#: What the first start did with the account the owner chose (B5-1), as ``dev.py backup pending`` says it.
_OWNER_OUTCOMES = {
    "sent": "✉️  The owner's account is set: a link to choose its password went to the owner's address",
    "kept": "🔑 The owner's account kept its password and its open sessions (restore from the hosting panel)",
    "password_kept": "🔑 The owner's account is set: it kept the password of the backup, checked when the restore was confirmed",
}


def _print_owner_outcome(state, data_dir: Path | None = None) -> None:
    """The owner's account of a restore on a managed instance (B5-1, B5-1j); and, where nobody could be picked, the way to
    name one. Nothing for any other. With ``data_dir``, an owner for whom no account can be taken now gets the command that
    creates one."""
    if data_dir is not None and _print_nobody_to_take(data_dir, state):
        return
    if getattr(state, "owner_user_id", None) is None:
        if getattr(state, "owner_outcome", None) == "none":
            print(_NO_OWNER_PENDING_LINE)
        return
    outcome = state.owner_outcome
    if outcome is None:
        print("⏳ The owner's account is set at the next start of the server")
    elif outcome in _OWNER_OUTCOMES:
        print(_OWNER_OUTCOMES[outcome])
    elif outcome == "link_only":
        print("⚠️  The owner's account is set, but no email could be sent: repair the email, then ./dev.py user owner-link sends the link to choose its password")
    else:
        print(f"❌ The owner's account could not be set ({_safe(outcome.removeprefix('error:'))}): the server log has the cause; ./dev.py backup pending --recover owner tries again")


def _print_nobody_to_take(data_dir: Path, state) -> bool:
    """Say that no account can be taken for the owner, and which commands give them one; ``False``, with nothing said, where
    ``--recover new_owner`` is not offered."""
    from backend.app.services.platform.instance_backup.apply import owner_assignment_problem  # noqa: PLC0415 — keep dev.py's start light
    from backend.app.services.platform.instance_backup.owner import owner_to_create  # noqa: PLC0415

    if owner_to_create(data_dir, state) is None:
        return False
    refused = owner_assignment_problem(data_dir)
    print(f"❌ The owner's account could not be set ({_safe(refused)})" if refused is not None else "⚠️  This instance has no owner")
    print("   No account of the restored data can be taken for the owner.")
    print()
    print("👉 If one of the accounts is the owner's, give it the instance:")
    print("      ./dev.py user reassign-owner <username>")
    print("👉 Otherwise create one for the owner:")
    print("      ./dev.py backup pending --recover new_owner")
    return True


def cmd_decrypt(args) -> int:
    """Write the archive inside a secure backup as a plain ``.zip``: to move an instance by hand («Porta a casa»)."""
    from backend.app.services.platform.instance_backup.envelope import EnvelopeError, decrypt_file  # noqa: PLC0415

    sealed = _sealed_first(args, cmd_decrypt)
    if sealed is not None:
        return sealed
    has_password, password = _password_file_first(args)
    if not has_password or not _decrypt_as_owner(args):
        return 1
    path = Path(args.archive).expanduser()
    if not _readable_envelope(path):
        return 1
    target = _requested(args.output)
    if target.exists() or target.is_symlink():
        print(f"❌ {target} already exists: choose another name")
        return 1
    key = _unlock(args, path, password)
    if key is None:
        return 1
    try:
        size = decrypt_file(path, target, key)
    except EnvelopeError as exc:
        print(f"❌ {exc} ({exc.code})")
        return 1
    except FileExistsError:
        print(f"❌ {target} already exists: choose another name")
        return 1
    except OSError as exc:
        print(f"❌ Cannot write {target}: {exc.strerror or exc}")
        return 1
    print(f"✅ Decrypted: {target} ({_human(size)})")
    print("🔒 It holds every user's data in clear: keep it private, and remove it once used.")
    if _carries_instance_key(target):
        print("🔑 It also holds the instance key: with it, every saved provider key can be read.")
    return 0


def _readable_envelope(path: Path) -> bool:
    """Whether ``path`` is a secure backup this command can read; ``False`` after printing why not."""
    from backend.app.services.platform.instance_backup.envelope import is_envelope  # noqa: PLC0415 — keep dev.py's start light

    if not path.is_file():
        print(f"❌ No file at {path}")
        return False
    # is_envelope() answers False for a file it cannot read: say why instead, before a password is asked.
    try:
        with path.open("rb"):
            pass
    except OSError as exc:
        print(f"❌ Cannot read {path}: {exc.strerror or exc} (archive_unreadable)")
        return False
    if not is_envelope(path):
        print(f"❌ {path} is not a secure backup: a plain .zip needs no decrypting (not_an_envelope)")
        return False
    return True


def _carries_instance_key(path: Path) -> bool:
    """Whether the zip at ``path`` announces the instance key in its manifest; ``False`` when it cannot be read."""
    import zipfile  # noqa: PLC0415

    from backend.app.services.platform.instance_backup.archive import read_manifest  # noqa: PLC0415

    try:
        with zipfile.ZipFile(path) as archive:
            return read_manifest(archive).instance_key.included
    except (OSError, ValueError, zipfile.BadZipFile):
        return False


# =============================================================================
# Sealed backups (L3): a .tar whose password only an age private key opens
# =============================================================================


def _recipients_for(args) -> tuple[bool, tuple[str, ...] | None]:
    """The recipients ``create`` seals the backup for: ``--recipient`` (at most two) or ``--sealed``
    (``LIBREFOLIO_BACKUP_RECIPIENTS``). ``(True, None)`` for a backup that is not sealed; ``(False, None)`` after saying
    why the options cannot be used."""
    given = getattr(args, "recipient", None) or []
    from_variable = getattr(args, "sealed", False)
    if not given and not from_variable:
        return True, None
    from backend.app.config.backup import MAX_RECIPIENTS, RECIPIENTS_VARIABLE, BackupConfigError, backup_recipients  # noqa: PLC0415 — keep dev.py's start light

    if getattr(args, "encrypt", False) or getattr(args, "password_file", None) or getattr(args, "password_stdin", False):
        print("❌ A sealed backup draws a password of its own: --sealed and --recipient go without --encrypt, --password-file or --password-stdin")
        return False, None
    if given and from_variable:
        print(f"❌ --sealed reads the recipients from {RECIPIENTS_VARIABLE}: give them there or with --recipient, not both")
        return False, None
    if from_variable:
        try:
            recipients = backup_recipients()
        except BackupConfigError as exc:
            print(f"❌ {exc} ({exc.code})")
            return False, None
        if recipients is None:
            print(f"❌ {RECIPIENTS_VARIABLE} is not set: give the recipients there, or with --recipient age1…")
            return False, None
        return True, recipients
    if len(given) > MAX_RECIPIENTS:
        print(f"❌ At most {MAX_RECIPIENTS} recipients: --recipient twice, while a key is being changed")
        return False, None
    recipients = _given_recipients(given)
    return recipients is not None, recipients


def _given_recipients(given: list[str]) -> tuple[str, ...] | None:
    """The ``--recipient`` values in their canonical form (``age1…``, lower case); ``None`` after saying why not."""
    from pyrage import RecipientError, x25519  # noqa: PLC0415

    canonical: list[str] = []
    for item in given:
        try:
            recipient = str(x25519.Recipient.from_str(item.strip()))
        except RecipientError:
            print("❌ A --recipient is not an age recipient: expected age1…, as keygen or age-keygen prints it")
            return None
        if recipient in canonical:
            print("❌ The same recipient is given twice")
            return None
        canonical.append(recipient)
    return tuple(canonical)


def _sealed_first(args, command) -> int | None:
    """Run ``command`` on the envelope inside a sealed backup, its password opened with ``--identity-file``; its exit
    code, or ``None`` when ``args.archive`` is no sealed backup and the command goes on as it is."""
    from backend.app.services.platform.instance_backup.sealed import is_sealed  # noqa: PLC0415 — keep dev.py's start light

    if getattr(args, "sealed_password", None) is not None:
        return None
    path = Path(args.archive).expanduser()
    identity_file = getattr(args, "identity_file", None)
    if is_sealed(path):
        if not identity_file:
            print("❌ A sealed backup of a hosting panel: its password is encrypted for a key. Give the file of the private key with --identity-file (sealed_backup_needs_key)")
            return 1
        return _run_sealed(args, path, command)
    if identity_file:
        print(f"❌ --identity-file opens a sealed backup (.tar) only: {path} is not one")
        return 1
    return None


def _run_sealed(args, path: Path, command) -> int:
    """Open the password of the sealed backup at ``path`` with the keys of ``--identity-file`` (read before any switch of
    user, as a password file is), check it against the envelope, then run ``command`` on that envelope, copied into a
    private temporary folder removed at the end."""
    import tempfile  # noqa: PLC0415

    from backend.app.services.platform.instance_backup.envelope import EnvelopeError  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.sealed import SealedError, check_password, extract_envelope, open_password, read_identities, read_sealed  # noqa: PLC0415

    identity_path = _requested(args.identity_file)
    _warn_open_key(identity_path)
    try:
        identities = read_identities(identity_path)
        archive = read_sealed(path)
        password = open_password(archive, identities)
        check_password(archive, password)
    except (SealedError, EnvelopeError) as exc:
        print(f"❌ {exc} ({exc.code})")
        return 1
    except OSError as exc:
        print(f"❌ Cannot read {path}: {exc.strerror or exc}")
        return 1
    if not _decrypt_as_owner(args):
        return 1
    print(f"🔏 Sealed backup {path}: its password opened with {identity_path}")
    folder = Path(tempfile.mkdtemp(prefix="librefolio-sealed-"))
    try:
        envelope = folder / "backup.lfbk"
        try:
            extract_envelope(path, archive, envelope)
        except SealedError as exc:
            print(f"❌ {exc} ({exc.code})")
            return 1
        except OSError as exc:
            print(f"❌ The envelope could not be copied into {folder}: {exc.strerror or exc}")
            return 1
        inner = argparse.Namespace(**vars(args))
        inner.archive, inner.identity_file, inner.sealed_password = str(envelope), None, password
        inner.password_file, inner.password_stdin = None, False
        return command(inner)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _publish_new(partial: Path, target: Path) -> None:
    """``partial`` becomes ``target``, never over a file: a hard link where the file system has them, otherwise a rename
    after a last look (``FileExistsError`` when ``target`` is there)."""
    import errno  # noqa: PLC0415

    try:
        os.link(partial, target)
    except FileExistsError:
        raise
    except OSError as exc:
        if exc.errno not in (errno.EPERM, errno.ENOTSUP, errno.EOPNOTSUPP, errno.EXDEV):
            raise
        if os.path.lexists(target):
            raise FileExistsError(errno.EEXIST, "The file already exists", str(target)) from None
        os.rename(partial, target)


def _warn_open_key(path: Path) -> None:
    """A warning when the key file can be read by more than its owner (SEC-5): it opens every backup sealed for it."""
    try:
        mode = stat.S_IMODE(os.stat(path).st_mode)
    except OSError:
        return  # read_identities says why it cannot be read
    if mode & 0o077:
        print(f"⚠️  {path} can be read by others (mode {mode:04o}): it opens every backup sealed for its key. Run chmod 600 {path}")


def cmd_keygen(args) -> int:
    """Write a new age key pair for sealed backups: the private key into ``--identity-file`` (``0600``, never over a
    file), in the format of ``age-keygen``; the public key printed, for ``--recipient`` or ``LIBREFOLIO_BACKUP_RECIPIENTS``."""
    from datetime import UTC, datetime  # noqa: PLC0415

    from pyrage import x25519  # noqa: PLC0415

    from backend.app.services.platform.instance_backup.sealed import identity_file_text  # noqa: PLC0415

    target = _requested(args.identity_file)
    if target.exists() or target.is_symlink():
        print(f"❌ {target} already exists: a key file is never written over")
        return 1
    identity = x25519.Identity.generate()
    # Written whole beside it, then linked into place, which never replaces a file: a failure leaves no half key (SEC-5).
    partial = target.with_name(f".{target.name}.{os.getpid()}.part")
    try:
        fd = os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
        try:
            data = identity_file_text(identity, datetime.now(UTC)).encode("utf-8")
            while data:
                data = data[os.write(fd, data) :]
            os.fsync(fd)
        finally:
            os.close(fd)
        _publish_new(partial, target)
    except FileExistsError:
        print(f"❌ {target} already exists: a key file is never written over")
        return 1
    except OSError as exc:
        print(f"❌ Cannot write {target}: {exc.strerror or exc}")
        return 1
    finally:
        partial.unlink(missing_ok=True)
    print(f"✅ Private key written: {target} (only its owner can read it). Keep it off this server, and a copy of it elsewhere: a lost key opens no backup.")
    print("🔑 Public key, for --recipient or LIBREFOLIO_BACKUP_RECIPIENTS:")
    print(str(identity.to_public()))
    return 0


class _StoreTrueNotWith(argparse.Action):
    """``store_true`` that argparse refuses beside another option, whatever their order: the message is argparse's own
    («argument --json: not allowed with argument --cancel», exit 2). A flag cannot sit in two exclusive groups."""

    def __init__(self, option_strings, dest, not_with: tuple[str, ...], **kwargs):
        super().__init__(option_strings, dest, nargs=0, default=False, **kwargs)
        self.not_with = not_with

    def __call__(self, parser, namespace, values, option_string=None):
        for other in self.not_with:
            if getattr(namespace, other, False):
                parser.error(f"argument {option_string}: not allowed with argument --{other.replace('_', '-')}")
        setattr(namespace, self.dest, True)


#: The exit codes of ``backup pending --recover`` and ``--json`` (for scripts): fixed, documented in
#: ``cli_tools``. 2 is also argparse's own usage error.
EXIT_DONE, EXIT_USAGE, EXIT_NOTHING_TO_RECOVER, EXIT_CHOICE_NOT_VALID, EXIT_FAILED = 0, 2, 3, 4, 5
#: The choices ``--recover`` knows, and the ones each state offers (``_pending_snapshot``).
RECOVER_CHOICES = ("previous", "cancel", "owner", "new_owner")
#: ``owner_link`` in the line of a ``--recover owner`` or ``new_owner`` that gave the account (CL-12): whether the link to
#: choose its password was emailed, by the outcome the restore state records.
_OWNER_LINKS = {"sent": "sent", "link_only": "not_sent"}


def cmd_pending(args) -> int:
    """Show the restore waiting for the next start, or the last one; ``--cancel`` drops the one waiting;
    ``--allow-removing-backups`` lets it delete the kept backups it needs, and restarts LibreFolio; ``--recover`` acts on it
    without asking; ``--json`` says it as one line for a machine."""
    from backend.app.services.platform.instance_backup.apply import RestoreStateUnreadableError, read_restore  # noqa: PLC0415

    as_json = getattr(args, "json", False)
    choice = getattr(args, "recover", None)
    _check_yes(args, choice, as_json)
    if as_json or choice is not None:
        return _pending_for_machines(args, choice, as_json)
    data_dir = _data_dir_for(args, need_database=False)
    if data_dir is None:
        return 1
    if args.cancel:
        return _cancel_pending(data_dir)
    if args.allow_removing_backups:
        from scripts import backup_room  # noqa: PLC0415 — keep dev.py's start light

        return backup_room.allow(data_dir)
    try:
        state = read_restore(data_dir)
    except RestoreStateUnreadableError as exc:
        _print_unreadable_state(data_dir, exc)
        return 1
    _print_restore_state(data_dir, state)
    return 0


# =============================================================================
# For machines: ``backup pending --json`` and ``--recover CHOICE`` (B5-2)
# =============================================================================


def _check_yes(args, choice: str | None, as_json: bool) -> None:
    """Refuse a wrong ``--yes`` as argparse refuses its own errors (exit 2, on standard error), before anything is read: it
    goes with ``--recover new_owner`` only, which cannot do without where nobody reads the question and types the answer."""
    if getattr(args, "yes", False):
        if choice != "new_owner":
            args.usage_error("argument --yes: allowed only with argument --recover new_owner")
    elif choice == "new_owner" and (as_json or not (sys.stdin.isatty() and sys.stdout.isatty())):
        args.usage_error("argument --recover new_owner: add --yes, there is nobody to ask here")


def _iso_z(moment) -> str | None:
    """A moment as ``2026-10-23T03:00:12Z`` (UTC, whole seconds); ``None`` for none."""
    from datetime import UTC  # noqa: PLC0415

    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ") if moment is not None else None


def _safety_copy(data_dir: Path, state) -> dict:
    """The safety backup of the restore the line is about: whether its state names one that is still kept in ``backups/``,
    and when it was made. Another restore's never counts, nor any while the state cannot be read: not known, then."""
    from backend.app.services.platform.instance_backup.retention import list_kept  # noqa: PLC0415

    named = state.safety_backup.folder if state is not None and state.safety_backup is not None else None
    made = next((item.job.created_at for item in list_kept(data_dir) if item.folder.name == named), None) if named else None
    return {"present": made is not None, "at": _iso_z(made)}


def _newest_safety_backup(data_dir: Path) -> dict:
    """The newest safety backup in ``backups/``, of any restore and whatever the state says, so it is there after
    ``--recover previous`` too: whether there is one, and when it was made. ``present`` is ``None``, not known, when none
    was found and something there could not be read. Never its name."""
    from backend.app.services.platform.instance_backup.last_backup import SAFETY_ORIGIN  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.retention import newest_kept  # noqa: PLC0415

    newest, everything_read = newest_kept(data_dir, SAFETY_ORIGIN)
    if newest is not None:
        return {"present": True, "at": _iso_z(newest.job.created_at)}
    return {"present": False if everything_read else None, "at": None}


def _pending_snapshot(data_dir: Path) -> dict:
    """What a machine may know of the restore: its state, why, when its backup was made, its safety backup, and the
    choices ``--recover`` accepts now; while it waits for room, what would make it; the newest safety backup of any
    restore, whether ``--recover previous`` moves data, why the owner has no account, and whether a command gave the owner
    another account than the restore's choice (``None``: not known). Never a name, an email, a path or an id."""
    from backend.app.services.platform.instance_backup.apply import RECOVERY_MOVES_DATA, RestoreStateUnreadableError, read_restore  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.owner import owner_to_create, refusal_now  # noqa: PLC0415
    from scripts import backup_room  # noqa: PLC0415

    state = problem = None
    try:
        state = read_restore(data_dir)
    except RestoreStateUnreadableError as exc:
        problem = exc
    if problem is not None:
        name, reason, choices = "unreadable", problem.reason, ["previous"]
    elif state is None:
        name, reason, choices = "none", None, []
    elif state.status == "pending":
        name, reason, choices = "pending", None, ["cancel"]
    elif state.status == "committed":
        name, reason, choices = "committed", None, []
        # B5-1b: the owner's assignment failed for good (a recorded error): the way out is --recover owner.
        if state.owner_user_id is not None and (state.owner_outcome or "").startswith("error:"):
            reason, choices = "owner_assignment", ["owner"]
        # Closed or open, nobody can be taken for the owner: an account of their own, and nothing else would help.
        if owner_to_create(data_dir, state) is not None:
            choices = ["new_owner"]
    elif state.status == "rolled_back":
        name, reason, choices = "rolled_back", state.reason, []
    else:
        name, reason, choices = "in_progress", None, []
    return {
        "state": name,
        "reason": reason,
        "waiting": state.waiting if state is not None else None,
        "backup_created_at": _iso_z(state.backup_created_at) if state is not None else None,
        "safety_copy": _safety_copy(data_dir, state),
        "choices": choices,
        "space": backup_room.for_machines(data_dir, state),
        "newest_safety_backup": _newest_safety_backup(data_dir),
        "previous_moves_data": RECOVERY_MOVES_DATA,
        "owner_refusal": refusal_now(data_dir, state),
        "owner_changed": None if problem is not None else state.owner_changed if state is not None else False,
    }


def _pending_for_machines(args, choice: str | None, as_json: bool) -> int:
    """``backup pending --json`` and/or ``--recover CHOICE``: fixed exit codes, one JSON line with ``--json``. Its log names
    no account: whoever runs it for the owner may collect it."""
    from backend.app.logging_config import log_names_no_account  # noqa: PLC0415 — keep dev.py's start light

    with log_names_no_account(), text_to_stderr(as_json) as real_stdout:
        data_dir = _data_dir_for(args, need_database=False)
        if data_dir is None:
            return EXIT_FAILED
        code, error = EXIT_DONE, None
        said: dict[str, str] = {}  # what the choice adds to the line
        if choice is not None:
            # A person at a terminal reads who becomes the owner; a program, a file or a pipe never does.
            code, error = _recover_choice(data_dir, choice, said, names=not as_json and sys.stdout.isatty(), ask=not getattr(args, "yes", False))
        snapshot = _pending_snapshot(data_dir)
    if as_json:
        line = dict(snapshot)
        if choice is not None:
            line["recover"] = {"choice": choice, "done": code == EXIT_DONE}
        if error is not None:
            line["error"] = error
        line.update(said)
        print(json.dumps(line, separators=(",", ":")), file=real_stdout, flush=True)
    return code


def _recover_choice(data_dir: Path, choice: str, said: dict[str, str], *, names: bool, ask: bool) -> tuple[int, str | None]:
    """Do what ``--recover CHOICE`` asks, if the state allows it: the exit code and the word that says why not. Nothing
    changes for a word this command does not know or one the state does not offer. What else the line says of the choice
    is added to ``said``. ``names``: whether the text may say a username. ``ask``: whether ``new_owner`` asks first."""
    was = _restore_if_readable(data_dir)
    snapshot = _pending_snapshot(data_dir)
    if choice not in RECOVER_CHOICES:
        print(f"❌ {choice!r} is not a choice: use {' or '.join(RECOVER_CHOICES)} (choice_not_valid)")
        return EXIT_CHOICE_NOT_VALID, "choice_not_valid"
    if snapshot["state"] == "none":
        print("❌ Nothing to recover: there is no restore state. ./dev.py backup pending shows it (restore_nothing_to_recover)")
        return EXIT_NOTHING_TO_RECOVER, "nothing_to_recover"
    if choice not in snapshot["choices"]:
        offered = ", ".join(snapshot["choices"]) or "none"
        print(f"❌ {choice!r} is not valid while the restore is {snapshot['state']}: valid here: {offered} (choice_not_valid)")
        return EXIT_CHOICE_NOT_VALID, "choice_not_valid"
    if choice == "previous":
        return _recover_previous(data_dir)
    if choice == "owner":
        return _recover_owner(data_dir, said, names=names)
    if choice == "new_owner":
        return _recover_new_owner(data_dir, said, ask=ask)
    return _recover_cancel(data_dir, was)


def _restore_if_readable(data_dir: Path):
    """The state of the restore; ``None`` when there is none, or when it cannot be read."""
    from backend.app.services.platform.instance_backup.apply import RestoreStateUnreadableError, read_restore  # noqa: PLC0415

    try:
        return read_restore(data_dir)
    except RestoreStateUnreadableError:
        return None


def _recover_cancel(data_dir: Path, was) -> tuple[int, str | None]:
    """``backup pending --recover cancel``. ``was``: the restore as it waited."""
    if _cancel_pending(data_dir) == 0:
        return EXIT_DONE, None
    # Dropped by someone meanwhile: nothing left to do; anything else failed. Dropped, it left no state, or gave back the
    # one it was confirmed over, with nothing undone in it.
    if _pending_snapshot(data_dir)["state"] == "none":
        return EXIT_NOTHING_TO_RECOVER, "nothing_to_recover"
    now, owed = _restore_if_readable(data_dir), was.owner_owed if was is not None else None
    if now is not None and owed is not None and (now.stage_id, now.undone) == (owed.stage_id, None):
        return EXIT_NOTHING_TO_RECOVER, "nothing_to_recover"
    return EXIT_FAILED, "failed"


def _recover_owner(data_dir: Path, said: dict[str, str], *, names: bool) -> tuple[int, str | None]:
    """``backup pending --recover owner`` (B5-1b): clear the error recorded for the owner's account, and, when no server
    serves the data directory, try again at once; a running server tries at its next start. The exit code and, when it
    is not ``EXIT_DONE``, the stable word that says why. Idempotent: a second run finds nothing to clear. An account set
    by this very run puts ``owner_link`` in ``said``; the exit code is 0 whether the email left or not. When the restore's
    account is gone and another takes its place, a line says so, with its username where ``names`` allows it."""
    import asyncio  # noqa: PLC0415

    from backend.app.services.platform.instance_backup.apply import RestoreInUseError, RestoreOwnerNotFailedError, RestoreStateUnreadableError, read_restore, reset_owner_assignment  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.owner import assign_restored_owner  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.paths import BackupPathError  # noqa: PLC0415

    taken: dict[str, str] = {}
    try:
        served = reset_owner_assignment(data_dir, said=taken)
    except RestoreOwnerNotFailedError:
        print("❌ Nothing to try again: the owner's account has no failed assignment (restore_nothing_to_recover)")
        return EXIT_NOTHING_TO_RECOVER, "nothing_to_recover"
    except RestoreInUseError:
        print("❌ The owner's account is being set right now: run the command again in a moment (restore_in_use)")
        return EXIT_FAILED, "restore_in_use"
    except (RestoreStateUnreadableError, OSError, BackupPathError) as exc:
        print(f"❌ The owner's account could not be tried again: {getattr(exc, 'strerror', None) or type(exc).__name__}")
        return EXIT_FAILED, "failed"
    if taken:
        who = f"'{_safe(taken['username'])}'" if names else "another account"
        print(f"ℹ️  The account chosen at the restore is gone: {who}, which has the owner's address, takes its place")
    if served:
        print("✅ The failed assignment was cleared: the owner's account is set when LibreFolio starts again")
        return EXIT_DONE, None
    recorded = asyncio.run(assign_restored_owner(data_dir))  # ``None``: this run recorded no outcome
    link = _OWNER_LINKS.get(getattr(recorded, "owner_outcome", None))
    if link is not None:
        said["owner_link"] = link
    try:
        state = read_restore(data_dir)
    except RestoreStateUnreadableError:
        state = None
    outcome = getattr(state, "owner_outcome", None)
    if state is None:
        print("⏳ The owner's account is set at the next start of the server")
        return EXIT_DONE, None
    _print_owner_outcome(state, data_dir)
    if outcome is not None and outcome.startswith("error:"):
        return EXIT_FAILED, "owner_assignment_failed"
    return EXIT_DONE, None


def _recover_new_owner(data_dir: Path, said: dict[str, str], *, ask: bool) -> tuple[int, str | None]:
    """``backup pending --recover new_owner``: create the owner's account, at once whether a server runs or not. The exit
    code and, when it is not ``EXIT_DONE``, the stable word that says why. ``ask``: show whom it creates and wait for the
    word ``create``. Only the question says a username or an address: the rest may be collected by a program."""
    import asyncio  # noqa: PLC0415

    from backend.app.services.accounts.instance_owner import OwnerAssignmentError  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.apply import RestoreInUseError, read_restore  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.owner import NewOwnerNotOfferedError, create_owner_by_command, owner_to_create  # noqa: PLC0415

    if ask and not _create_confirmed(owner_to_create(data_dir, read_restore(data_dir))):
        print("\nℹ️  Nothing changed: no account was created")
        return EXIT_FAILED, "failed"
    try:
        done = asyncio.run(create_owner_by_command(data_dir))
    except NewOwnerNotOfferedError:
        print("❌ No account was created: none is needed any more, or the restore changed meanwhile (choice_not_valid)")
        print("\n👉 See where the restore stands:\n      ./dev.py backup pending")
        return EXIT_CHOICE_NOT_VALID, "choice_not_valid"
    except RestoreInUseError:
        print("❌ No account was created: another process is setting the owner's account right now (restore_in_use)")
        print("\n👉 Run the command again in a moment")
        return EXIT_FAILED, "restore_in_use"
    except OwnerAssignmentError:
        print("❌ No account was created: the owner's address was taken meanwhile (owner_assignment_failed)")
        print("\n👉 See what can be done now:\n      ./dev.py backup pending")
        return EXIT_FAILED, "owner_assignment_failed"
    except Exception as exc:  # noqa: BLE001 — said by its type alone: a database error's text holds the values of the row
        print(f"❌ No account was created: {type(exc).__name__}")
        return EXIT_FAILED, "failed"
    if done.not_recorded:
        print(f"⚠️  The owner has a new account, but the restore could not be told ({done.not_recorded})")
        print("   LibreFolio stays closed until it is.")
        print("\n👉 Remove the cause, then finish on the same account:\n      ./dev.py backup pending --recover owner")
        return EXIT_FAILED, "failed"
    said["owner_link"] = _OWNER_LINKS[done.result.outcome.value]
    _print_new_owner(sent=said["owner_link"] == "sent", reopens=done.reopens)
    return EXIT_DONE, None


def _print_new_owner(*, sent: bool, reopens: bool) -> None:
    """The owner's account was created: where its link went, and what is left to do."""
    if sent:
        print("✅ The owner has a new account")
        print("   The link to choose its password went to the address in LIBREFOLIO_ADMIN_EMAIL. It works for 30 minutes.")
    else:
        print("⚠️  The owner has a new account, but the email with the link could not go")
        print("   The account has the address in LIBREFOLIO_ADMIN_EMAIL. The warning above says why the email failed.")
    if reopens or not sent:
        print()
    if reopens:
        print("👉 Restart LibreFolio: it serves again")
    if not sent:
        print("👉 Repair the email, then send the owner a new link:\n      ./dev.py user owner-link")


def _create_confirmed(place) -> bool:
    """Show the account about to be created for the owner and ask for the word ``create``; anything else is a no."""
    if place is None:
        return True  # not there any more: the command finds it out, and says it
    print("⚠️  A new administrator will be created for the owner")
    print("   No account of the restored data can be taken for the owner.")
    print()
    print(f"   Username   {_safe(place.username)}")
    print(f"   Address    {_safe(place.email)}   (LIBREFOLIO_ADMIN_EMAIL)")
    print()
    print("   Whoever reads that mailbox becomes administrator and can reach every portfolio here.")
    print()
    print("👉 Is the address right?")
    try:
        return input('   Type "create" to go on, or press Enter to stop here: ').strip() == "create"
    except EOFError:
        return False


def _print_unreadable_state(data_dir: Path, exc) -> None:
    """What an unreadable state of the restore means, what is on disk, and the way out (B-33): the permissions when the file
    system refuses it, the version used before when an earlier one left data aside, else ``--recover previous``."""
    import shlex  # noqa: PLC0415

    from backend.app.services.platform.instance_backup import earlier_restore  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.paths import is_plain_dir, restore_state_path, stages_dir  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.replace import SAFETY_ORIGIN  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.retention import list_kept  # noqa: PLC0415

    print(f"❌ The state of the restore cannot be read ({exc.code}: {exc.reason})")
    print(f"   Why: {str(exc).partition(': ')[2]}.")
    print("   A restore may have stopped half way: LibreFolio serves no data until you choose.")
    if exc.reason == "io":
        # Nothing says that the state is damaged: setting it aside would lose a restore that may only need its files back.
        path = restore_state_path(data_dir)
        found_owner, expected = _owner_of(path), _owner_of(data_dir)
        print()
        print(f"   This file belongs to {found_owner or 'an owner that cannot be read'}; it must belong to {expected or 'the user that runs LibreFolio'}:")
        print(f"      {path}")
        print()
        print("👉 Give .restore/ back to the user that runs LibreFolio, as root:")
        print(f"      {_give_back_command(data_dir)}")
        print("   Then look again:")
        print("      ./dev.py backup pending")
        print("   If nothing changes, the disk may be failing: read the system's log")
        return
    found = earlier_restore.find(data_dir)
    if found is not None:
        print()
        print(f"👉 {found.message}")
        return
    print()
    safety: list = []
    try:
        copies = sum(1 for _ in stages_dir(data_dir).iterdir()) if is_plain_dir(stages_dir(data_dir)) else 0
        safety = [item for item in list_kept(data_dir) if item.job.origin == SAFETY_ORIGIN]
    except OSError as error:
        print(f"   What .restore/ holds cannot be listed either: {error.strerror or type(error).__name__}")
    else:
        print("   Nothing is removed while the state cannot be read:")
        print(f"     • checked copies: {copies}")
        for item in safety:
            print(f"     • safety backup: backups/{item.folder.name}")
    print()
    print("👉 Stop LibreFolio, then set the state aside (no data moves):")
    print("      ./dev.py backup pending --recover previous")
    if safety:
        print("   If the data is not whole, restore the newest safety backup before you start:")
        print(f"      ./dev.py backup restore {shlex.quote(str(safety[0].folder / safety[0].job.file_name))}")
    print("   Then start LibreFolio as it was, or restore another backup")


def _owner_of(path: Path) -> str | None:
    """The name of the owner of ``path``, its number without a name; ``None`` when neither can be told."""
    try:
        import pwd  # noqa: PLC0415 — not on Windows

        uid = os.lstat(path).st_uid
    except (ImportError, OSError):
        return None
    try:
        return pwd.getpwuid(uid).pw_name
    except KeyError:
        return str(uid)


def _give_back_command(data_dir: Path) -> str:
    """The command that gives ``.restore/`` to the owner of the data directory, who runs LibreFolio, and lets them in."""
    import shlex  # noqa: PLC0415

    from backend.app.services.platform.instance_backup.paths import restore_dir  # noqa: PLC0415

    folder, owner = shlex.quote(str(restore_dir(data_dir))), _owner_of(data_dir)
    return f"chown -R {shlex.quote(owner)} {folder} && chmod -R u+rwX {folder}" if owner else f"chmod -R u+rwX {folder}"


def _recover_previous(data_dir: Path) -> tuple[int, str | None]:
    """``backup pending --recover previous``: set an unreadable state aside, moving no data (B-33). The exit code and, when
    it is not ``EXIT_DONE``, the stable word that says why. A second run finds no unreadable state and changes nothing:
    ``EXIT_NOTHING_TO_RECOVER``."""
    from backend.app.services.platform.instance_backup.apply import RestoreApplyError, RestoreInUseError, RestoreNothingToRecoverError, recover_unreadable_restore  # noqa: PLC0415

    try:
        kept_as = recover_unreadable_restore(data_dir)
    except RestoreNothingToRecoverError:
        print("❌ Nothing to recover: the state of the restore can be read, or there is none. ./dev.py backup pending shows it (restore_nothing_to_recover)")
        return EXIT_NOTHING_TO_RECOVER, "nothing_to_recover"
    except RestoreInUseError:
        print("❌ LibreFolio is running on this data directory: stop it first, then run the command again (restore_in_use)")
        return EXIT_FAILED, "restore_in_use"
    except RestoreApplyError as exc:
        print(f"❌ {exc} ({exc.code})")
        return EXIT_FAILED, "restore_apply_failed"
    except OSError as exc:
        print(f"❌ The restore could not be recovered: {exc.strerror or type(exc).__name__}")
        return EXIT_FAILED, "failed"
    print("✅ The unreadable state was set aside: the data stays as it is")
    print(f"   It is kept as .restore/{kept_as}, for a look; it is never read again")
    print("👉 Start LibreFolio, or restore a backup with ./dev.py backup restore ARCHIVE.")
    return EXIT_DONE, None


def _cancel_pending(data_dir: Path) -> int:
    """``backup pending --cancel``: drop the restore waiting, with its checked copy, and say whether the copy went (B-32)."""
    from backend.app.services.platform.instance_backup.apply import RestoreNotPendingError, RestoreStateUnreadableError, cancel_restore  # noqa: PLC0415

    try:
        state = cancel_restore(data_dir=data_dir, drop_copy=True)
    except RestoreNotPendingError:
        print("❌ No restore waits for the next start: nothing to cancel (restore_not_pending)")
        return 1
    except RestoreStateUnreadableError as exc:
        print(f"❌ {exc} ({exc.code})")
        return 1
    except OSError as exc:
        # Raised before the state is removed: the restore still waits.
        print(f"❌ The restore could not be cancelled: {exc.strerror or type(exc).__name__}. It still waits for the next start (restore_cancel_failed)")
        return 1
    if _copy_left(data_dir, state.stage_id):
        # Its removal failed after the drop: a warning above when it raised (B-31).
        print("✅ The restore waiting for the next start was dropped: the data stays as it is")
        print("⚠️  Its checked copy could not be removed: it goes when its check expires")
    else:
        print("✅ The restore waiting for the next start was dropped, with its copy: the data stays as it is")
    if state.owner_owed is not None:  # the restore of before is there again, and its owner still has no account
        print()
        _print_owner_outcome(state.owner_owed, data_dir)
    return 0


def _copy_left(data_dir: Path, stage_id: str) -> bool:
    """Whether the checked copy of the restore just dropped is still there: its report's folder, or its unpacked data in
    the work folder (CLD-3c). One that cannot even be looked at counts as there: never say that a copy went when it may
    not have."""
    from backend.app.services.platform.instance_backup.paths import stage_dir, stage_work_dir  # noqa: PLC0415

    for place in (stage_dir(data_dir, stage_id), stage_work_dir(data_dir, stage_id)):
        try:
            os.lstat(place)
        except FileNotFoundError:
            continue
        except (OSError, ValueError):
            return True
        return True
    return False


def register_subparser(parent_subparsers):
    """Register ``backup`` as a command group of dev.py."""
    parser = parent_subparsers.add_parser(
        "backup",
        help="💾 Instance backup (create, inspect, restore, decrypt, pending)",
        description="Backup of the whole instance: database, uploaded files, broker reports and risk scenarios",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  ./dev.py backup create                       Write an archive into <data dir>/backups/
  ./dev.py backup create -o /mnt/nas/          Write it into another folder
  ./dev.py backup create --encrypt             A secure backup (.lfbk): the password is asked twice
  ./dev.py backup create --password-file /run/secrets/backup_password
                                               The same, the password read from a file
  ./dev.py backup inspect /mnt/nas/librefolio-backup-20261015-101500.zip
                                               Check an archive and show what it holds
  ./dev.py backup restore /mnt/nas/librefolio-backup-20261015-101500.zip --dry-run
                                               What a restore would do: unpacked, upgraded and checked
                                               on a copy, then removed
  ./dev.py backup restore /mnt/nas/librefolio-backup-20261015-101500.zip
                                               The same check, then, once you type "restore", LibreFolio
                                               restarts and applies it; the command says how it ended
  ./dev.py backup restore /mnt/nas/librefolio-backup-20261015-101500.zip --instance-key-file /mnt/nas/instance.key
                                               The same, the saved provider keys of an archive without
                                               its instance key re-encrypted from the old one
  ./dev.py backup decrypt backup.lfbk -o backup.zip
                                               The archive inside a secure backup, as a plain .zip
  ./dev.py backup pending --cancel             Drop the restore waiting for the next start
  ./dev.py backup pending --allow-removing-backups
                                               Let it delete the kept backups it needs the room of, and
                                               restart LibreFolio to apply it
  ./dev.py backup --test-db create             Use the test data directory

A relative path starts from the project root, like every path given to dev.py. A password is never an argument:
--password-file, --password-stdin, or typed at the terminal.
""",
    )
    parser.add_argument("--test-db", action="store_true", help="Use the test data directory instead of production")
    commands = parser.add_subparsers(dest="backup_cmd", title="Backup commands", metavar="")

    # No abbreviated options: «--password» must never pass for one of the password sources.
    create = commands.add_parser("create", help="Write a backup archive of the instance (safe while the server runs)", allow_abbrev=False)
    create.add_argument("--output", "-o", metavar="PATH", help="Archive file, or an existing folder for it (default: the instance keeps the backup in its own folder of <data dir>/backups/); checked before the backup starts")
    create.add_argument("--encrypt", action="store_true", help="A secure backup: an .lfbk envelope that only its password opens, with the instance key LibreFolio generated (the password is asked twice at the terminal)")
    create.add_argument("--sealed", action="store_true", help="A sealed backup (.tar, L3) for the recipients of LIBREFOLIO_BACKUP_RECIPIENTS: only their private keys open its password")
    create.add_argument("--recipient", action="append", metavar="AGE1…", help="A sealed backup for this age recipient (age1…, as keygen prints it); twice during a change of key")
    _password_options(create)
    create.set_defaults(backup_func=cmd_create)

    inspect = commands.add_parser("inspect", help="Check an archive against its manifest and show what it holds", allow_abbrev=False)
    inspect.add_argument("archive", help="The backup archive (.zip, or .lfbk for a secure backup)")
    inspect.add_argument("--no-verify", action="store_true", help="Compare the entry names with the manifest without reading the entries (faster)")
    _password_options(inspect)
    _identity_option(inspect)
    inspect.set_defaults(backup_func=cmd_inspect)

    restore = commands.add_parser("restore", help="Restore an archive, once checked on a copy: LibreFolio restarts at once to apply it (--dry-run: only the check)", allow_abbrev=False)
    restore.add_argument("archive", help="The backup archive (.zip, or .lfbk for a secure backup)")
    restore.add_argument("--dry-run", action="store_true", help="Unpack the archive into a copy, upgrade and check it, report, then remove the copy; the instance is left as it is")
    restore.add_argument("--yes", "-y", action="store_true", help='Confirm the restore without typing "restore" (needed without a terminal): LibreFolio restarts at once, for everybody')
    restore.add_argument(
        "--allow-removing-backups",
        action="store_true",
        help='Let the restore delete the kept backups the check lists, if its safety backup needs their room, without typing "delete"; without it, --yes restores nothing when it surely needs them',
    )
    restore.add_argument(
        "--instance-key-file",
        metavar="FILE",
        help="The instance key of the installation the archive came from (a copy of its secrets/instance.key, or its LIBREFOLIO_INSTANCE_KEY in a file): the saved provider keys of an archive that does not carry its key are re-encrypted from it. Read before any switch of user: a Docker secret works",
    )
    _password_options(restore)
    _identity_option(restore)
    restore.set_defaults(backup_func=cmd_restore)

    decrypt = commands.add_parser("decrypt", help="Write the archive inside a secure backup (.lfbk) as a plain .zip", allow_abbrev=False)
    decrypt.add_argument("archive", help="The secure backup (.lfbk)")
    decrypt.add_argument("--output", "-o", metavar="PATH", required=True, help="The .zip to write: it must not exist yet")
    _password_options(decrypt)
    _identity_option(decrypt)
    decrypt.set_defaults(backup_func=cmd_decrypt)

    keygen = commands.add_parser("keygen", help="Write a new key pair for sealed backups (L3): the private key into a file, the public key printed", allow_abbrev=False)
    keygen.add_argument("--identity-file", metavar="FILE", required=True, help="The file of the private key, in the format of age-keygen; it must not exist yet. Keep it off the server")
    keygen.set_defaults(backup_func=cmd_keygen)

    pending = commands.add_parser("pending", help="Show the restore waiting for the next start of the server, or the last one")
    pending_actions = pending.add_mutually_exclusive_group()
    pending_actions.add_argument("--cancel", action=_StoreTrueNotWith, not_with=("json",), help="Drop the restore waiting for the next start, and its checked copy (not with --json: use --recover cancel)")
    pending_actions.add_argument(
        "--allow-removing-backups",
        action=_StoreTrueNotWith,
        not_with=("json",),
        help="Let the restore that waits delete the kept backups its safety backup needs the room of, the ones ./dev.py backup pending lists, then restart LibreFolio at once to apply it, for everybody",
    )
    pending_actions.add_argument(
        "--recover",
        metavar="CHOICE",
        help="Act on the restore without asking. previous: when its state cannot be read, set the state aside, moving no data (stop LibreFolio first); cancel: drop the restore waiting; owner: when the owner's account could not be set, clear the error and try again; new_owner: when no account can be taken for the owner, create one with the address in LIBREFOLIO_ADMIN_EMAIL. Exit 0 done, 3 nothing to recover, 4 not valid in this state, 5 failed",
    )
    pending.add_argument("--yes", action="store_true", help="Only for the choice new_owner: create the account without asking. Needed with --json, and where there is no terminal")
    pending.add_argument("--json", action=_StoreTrueNotWith, not_with=("cancel", "allow_removing_backups"), help="Say the state as one JSON line on stdout (nothing else there; the text goes to stderr), for a machine")
    pending.set_defaults(backup_func=cmd_pending, usage_error=pending.error)

    parser.set_defaults(func=_dispatch)
    return parser


def _password_options(command) -> None:
    """Where the password of a secure backup comes from, never the command line."""
    sources = command.add_mutually_exclusive_group()
    sources.add_argument("--password-file", metavar="FILE", help="Read the password from FILE: its whole content, without a byte order mark and the line breaks at its end (a Docker secret works)")
    sources.add_argument("--password-stdin", action="store_true", help="Read the password from the standard input, one line; at a terminal, it is asked without being shown")


def _identity_option(command) -> None:
    """The private key that opens a sealed backup's password (L3)."""
    command.add_argument("--identity-file", metavar="FILE", help="For a sealed backup (.tar): the file of the age private key that opens its password (age-keygen's format)")


def _dispatch(args) -> int:
    func = getattr(args, "backup_func", None)
    if func is None:
        print("Error: backup command required. Use: ./dev.py backup --help")
        return 1
    return func(args)


def main() -> int:
    parser = argparse.ArgumentParser(prog="backup_cli.py")
    register_subparser(parser.add_subparsers(dest="command"))
    args = parser.parse_args(["backup", *sys.argv[1:]])
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
