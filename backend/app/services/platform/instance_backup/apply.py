"""A checked restore, applied at the next start of the server (lot B3).

A restore confirmed from Settings › Administration › Backup or from ``dev.py backup restore`` waits in
``.restore/restore.json``, the state of the one restore of a data directory, until a start applies it: the startup
step ``pending-restore`` (``app_lifespan.py``) runs before any step reads the data. The confirmation is valid 24 hours
(``CONFIRMATION_LIFETIME``): later the restore reads as rolled back (``stage_expired``) and no start applies it.

- **The safety backup, then the replacement** (CLD-3c, ``replace.py``). The start first makes a safety backup of the
  data as it is (origin ``pre-restore``, kept in ``backups/``, read back entry by entry); none is made when there is
  nothing to protect (no database, or an instance waiting for its restore without accounts), and a data disk without
  room for it leaves the restore waiting (``no_space``). Then a journal (``mode: "replace"``, naming the safety backup)
  and, folder by folder of ``SWAPPED_FOLDERS``, the checked copy takes the live folder's place: a rename on the same
  file system, otherwise a copy through ``.restore/incoming/``, synced, then a rename. ``secrets/``, ``logs/``,
  ``scheduler_state.json``, ``backups/`` and ``.restore`` itself stay as they are, so the one-time ticket of the outcome
  (``.restore/outcome-ticket.json``, ``outcome.py``) outlives the replacement, the commit and a rollback; a new
  confirmation and a cancel remove it. A start that dies during the replacement is undone by the next one, from the
  safety backup (``rolled_back``, ``safety_backup_restored``). A restore LibreFolio 1.3 or 1.4 left half way (``mode:
  "swap"``: the live folders moved to ``.restore/previous/``) stops the start before anything is touched
  (``earlier_restore.py``); one they only confirmed is applied as any other.
- **The first start must complete.** Its step ``restore-commit`` ends every session (decision 40: each account's
  session version becomes the restore time in milliseconds), revokes every one-time link the backup still held live
  (invitations, password resets, email verifications, the admin setup: a link used or revoked on the instance after the
  backup was taken must not work again), removes the data of before, the safety backup (decision 41: it only served to go back) and
  records the restore as committed. A start that dies before it — a migration that fails, a damaged file —
  leaves the restore applied by a boot that no longer runs: the next start puts the data of before back and records the
  restore as rolled back, with why.

A **boot** is the server's root process: uvicorn's master when it runs workers, otherwise the server's own process
(``restart.server_pid``), known by its pid and its creation time, so that a reused pid is never taken for it. Each
process reads it once: a clock step between two steps of one start does not make it another boot. The workers of one
server each run the start: they take turns on ``.restore/apply.lock``, the first swaps, the others find the restore
applied by their own boot.

**Never under a running server.** From the moment its data directories exist, before any step reads the data, until it
exits, every server process holds a shared ``flock`` on the data directory itself (the step ``serving-lock``, right
after ``data-directories``; ``hold_serving_lock``; no file is created). A swap, or the undo of a dead start, happens
only where nobody holds it, and holds it exclusively while the folders move, so that a process reaching ``serving-lock``
meanwhile waits until they have: a worker uvicorn starts again under its running siblings (after a crash, ``SIGHUP``,
``SIGTTIN``), or a second server on the same data directory, leaves a pending restore waiting (``server_running``) and
never undoes one under a process that may have read the restored data. A restore found applied by another server that
still runs, or by another boot at the commit, stops the start (``RestoreInUseError``) rather than serve uncommitted
data.

**Never on a blocked instance** (developer decision P7). While the hosting provider blocks the instance
(``LIBREFOLIO_BLOCKED``), a pending restore is not applied: it waits for the first start after the unblock
(``instance_blocked``). The undo of a swap a start left half done, and the commit of the restore this start applied,
still run: the first repairs the data directory, and the block cannot change during one start.

An ordinary start, with no restore, only finds that ``.restore/restore.json`` does not exist: it creates no folder and
no lock file.
"""

from __future__ import annotations

import contextlib
import functools
import os
import shutil
import sqlite3
import stat
import threading
import time
from collections.abc import Callable, Iterator, Sequence
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Literal

import psutil
from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError, field_validator, model_validator

try:
    import fcntl
except ImportError:  # pragma: no cover - not POSIX: the restores of one process take turns, no more
    fcntl = None  # type: ignore[assignment]

from backend.app.config import get_data_dir
from backend.app.config.platform import boot_generation, instance_blocked
from backend.app.logging_config import get_logger
from backend.app.schemas.backup import OwnerRefusal
from backend.app.services.platform import data_mark
from backend.app.services.platform.instance_backup import earlier_restore, jobs, replace, restart, restore_room, retention, space_needed
from backend.app.services.platform.instance_backup.jobs import _lock_held
from backend.app.services.platform.instance_backup.outcome import drop_ticket, issue_ticket
from backend.app.services.platform.instance_backup.paths import (
    DATABASE_ENTRY,
    SWAPPED_FOLDERS,
    BackupPathError,
    NotRegularFileError,
    apply_lock_path,
    check_state_path,
    checks_dir,
    database_path,
    ensure_private_dir,
    failed_dir,
    is_job_id,
    is_plain_dir,
    lock_path,
    previous_dir,
    read_regular_file,
    restore_dir,
    restore_state_path,
    stage_data_dir,
    stage_dir,
    stages_dir,
)
from backend.app.services.platform.instance_backup.staging import read_report, remove_stage
from backend.app.services.platform.readiness import alembic_head_revision
from backend.app.services.platform.storage_limit import problem_at_confirmation
from backend.app.utils.runtime.durable_files import fsync_dir, write_private_atomic

logger = get_logger(__name__)

RestorePhase = Literal["pending", "applying", "applied", "rolling_back", "committed", "rolled_back"]
#: Why a restore was rolled back: the first start on the restored data did not complete; a start died during the swap;
#: a folder could not be moved; the checked copy was gone or changed; no start applied it within ``CONFIRMATION_LIFETIME``;
#: the backups the administrator let go are not enough for the safety backup (L10, ``restore_room.ALLOWED_NOT_ENOUGH``).
RollbackReason = Literal["first_start_failed", "swap_interrupted", "swap_failed", "stage_missing", "stage_expired", "allowed_backups_not_enough"]
#: Why a pending restore was not applied at a start, and still waits: a backup was running; the data directory is not
#: the one the restore was confirmed for (a copy of it); another server process was serving it (a worker started again
#: under its running siblings, or a second server); the hosting provider blocked the instance (developer decision P7).
#: CLD-3c: the safety backup of the data of now does not fit on the disk (``no_space``).
WaitReason = Literal["backup_running", "other_data_directory", "server_running", "instance_blocked", "no_space"]
#: How a restore is applied: ``swap`` (until 1.4: the live folders renamed into ``.restore/previous/``), what a state
#: without this field means, never undone here (``earlier_restore.py``); ``replace`` (CLD-3c, ``replace.py``): a safety
#: backup, then each live folder removed and the restored one put in its place.
ApplyMode = Literal["swap", "replace"]
#: How long a confirmed restore waits for a start: later, it would replace data written since on a decision nobody
#: remembers (a container recreated days after, an instance unblocked weeks after).
CONFIRMATION_LIFETIME = timedelta(hours=24)
#: How much longer its copy and the safety backups stay protected: a start that began just before the end may still be
#: applying it, and its journal is not written yet.
_EXPIRY_GRACE = timedelta(hours=1)
#: The phases of a restore not finished yet: its copy is kept, and no other restore can be confirmed.
ACTIVE: frozenset[str] = frozenset({"pending", "applying", "applied", "rolling_back"})

_PROCESS_LOCKS: dict[str, threading.Lock] = {}
_PROCESS_LOCKS_GUARD = threading.Lock()
#: The descriptors this process holds its shared serving lock on, by data directory: kept open until it exits.
_SERVING: dict[str, int] = {}
_STAGE_ID_PATTERN = r"^[0-9a-f]{32}$"


class Boot(BaseModel):
    """A start of the server: its root process, and that process's creation time (a reused pid is another boot)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    pid: int
    started: float
    #: CLD-3c: how many times the launcher started the server again in this process (``boot_generation``): a restart in
    #: place keeps the pid and its creation time. 0 in a state written before.
    generation: int = 0


class SwapEntry(BaseModel):
    """One folder of the swap, as it was when the swap began: whether the live one and the copy's existed."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    live: bool
    staged: bool
    #: CLD-3c: the mode of the live folder, which the restored one takes and the way back gives back.
    mode: int | None = None

    @field_validator("name")
    @classmethod
    def _a_swapped_folder(cls, value: str) -> str:
        # The state file lives in the data directory: a name read from it never becomes a path outside the swap.
        if value not in SWAPPED_FOLDERS:
            raise ValueError("not a folder a restore swaps")
        return value


#: Through what a restore was confirmed (L3): ``confirmed_by`` alone cannot tell, an administrator may be named ``cli``.
ConfirmedVia = Literal["admin", "cli", "panel"]


class RestoreState(BaseModel):
    """The state of the restore of a data directory, kept in ``.restore/restore.json``."""

    model_config = ConfigDict(frozen=True, extra="ignore")

    @model_validator(mode="before")
    @classmethod
    def _confirmed_via_of_before(cls, data: Any) -> Any:
        # A state written before L3 has no confirmed_via: the command line wrote ``cli``, the API a username.
        if isinstance(data, dict) and "confirmed_via" not in data:
            return {**data, "confirmed_via": "cli" if data.get("confirmed_by") == "cli" else "admin"}
        return data

    format: Literal[1] = 1
    status: RestorePhase
    stage_id: str = Field(pattern=_STAGE_ID_PATTERN)
    #: The data directory's real path when the restore was confirmed: a copy of the data directory does not apply it.
    data_dir: str
    confirmed_at: datetime
    #: The username of the administrator who confirmed it, or ``cli``, or what a hosting panel names itself.
    confirmed_by: str
    confirmed_via: ConfirmedVia
    backup_created_at: datetime
    backup_app_version: str
    action: Literal["same", "upgrade"]
    #: The journal of the swap, written before its first move.
    swap: list[SwapEntry] = []
    #: CLD-3c: how the restore is applied; the safety backup of the data it replaces (``None``: nothing to protect); the
    #: folders the run replaced so far (for the log: the way back starts from the safety backup whatever it reached);
    #: whether a rollback put the data back from the safety backup.
    mode: ApplyMode = "swap"
    safety_backup: replace.SafetyBackupRef | None = None
    replaced: list[str] = []
    safety_backup_restored: bool = False
    #: CLD-3c: the largest session version of the database the restore replaced, read before the run removed it: the
    #: commit puts every account above it (``_close_the_way_in``). ``None`` until the run.
    session_version_before: int | None = None

    #: L10: the kept backup the restore started from, never removed until it ends; ``None``: another archive.
    source_backup: str | None = None
    #: L10: the kept backups the administrator let the start remove for the safety backup, and when they did (``None``: no
    #: yes, and in a state written before); the room the last start found the restore needs on the data's volume, and what
    #: it lacked of it even without the backups that may go (``None``: enough, or the work folder's disk); how many backups
    #: its starts removed; the allowed ones that could not be removed, when the restore was rolled back for that.
    allow_removing_backups: list[str] | None = None
    allowed_at: datetime | None = None
    needed_bytes: int | None = None
    missing_bytes: int | None = None
    removed_backups: int = 0
    stuck_backups: list[str] = []

    @field_validator("replaced")
    @classmethod
    def _swapped_folders(cls, value: list[str]) -> list[str]:
        if any(name not in SWAPPED_FOLDERS for name in value):
            raise ValueError("not a folder a restore replaces")
        return value

    boot: Boot | None = None
    applied_at: datetime | None = None
    finished_at: datetime | None = None
    reason: RollbackReason | None = None
    waiting: WaitReason | None = None
    #: The session version every account got at the commit: the restore time in milliseconds (decision 40).
    session_version: int | None = None
    #: B5-1: the account of the backup the owner chose (a restore confirmed from the app of a managed instance), or that
    #: B5-1j picked (confirmed on the command line or by the hosting panel); what the first start did with it (``sent``,
    #: ``link_only``, ``password_kept`` or ``error:<CODE>``), or ``none`` recorded at the confirmation when nobody could
    #: be picked. The owner's link is never kept nor logged: after ``link_only`` ``./dev.py user owner-link`` sends a new one.
    owner_user_id: int | None = None
    owner_outcome: str | None = None
    #: Whether, while the restore waited for its owner, a command put in ``owner_user_id`` another account than the one the
    #: restore chose. It does not say that the owner has it. ``None`` in a state written before.
    owner_changed: bool | None = None
    #: Whether the owner of now typed the password of ``owner_user_id`` when they confirmed, and it was right: the commit
    #: then keeps it, and drops this yes when the account no longer fits (``_proof_stands``). Never the password, its hash
    #: or anything made from them. A command that gives the instance to an owner drops it too.
    owner_password_proved: bool = False
    #: B5-1d: the largest id of the one-time links the restored database held right after the swap, taken by this
    #: process. The commit revokes the links up to it; a link with a greater id was issued by this start (the first
    #: administrator's setup link, for data without an account) and is kept. ``None``: not known, every link is revoked.
    #: Never a date of the database: whoever prepared the backup writes those.
    token_watermark: int | None = None
    #: The committed restore this one was confirmed over, whole, when its owner still had no account (``_owner_owed_by``):
    #: until this one commits, its data may come back, and with it an instance that must not open without its owner. Then
    #: ``_given_back`` puts it in the place of this state. Never two deep.
    owner_owed: RestoreState | None = None
    #: In a state given back so: the restore that was undone over it, for whoever asks about that one (``latest``).
    undone: RestoreState | None = None

    @property
    def latest(self) -> RestoreState:
        """The restore tried last: this one, or the one undone over it."""
        return self.undone or self


class RestoreStateError(RuntimeError):
    """A restore cannot be confirmed, cancelled or applied; ``code`` says why, in a stable word."""

    code = "restore_failed"


class RestoreStageMissingError(RestoreStateError):
    """No checked copy has this id, or its copy is gone or changed."""

    code = "restore_stage_not_found"


class RestoreNotRestorableError(RestoreStateError):
    """The check refused the archive, or found what forbids a restore (no administrator)."""

    code = "restore_not_restorable"


class RestoreBackupsNotRemovableError(RestoreStateError):
    """The yes to remove kept backups names what may not go, or too few for the room of now, or comes with a restore of a
    hosting panel (L10)."""

    code = "backups_not_removable"


class RestoreStageExpiredError(RestoreStateError):
    """The check is older than its lifetime: the archive must be checked again."""

    code = "restore_stage_expired"


class RestoreStageOutdatedError(RestoreStateError):
    """LibreFolio was updated since the check: its copy is not at this LibreFolio's revision."""

    code = "restore_stage_outdated"


class RestoreAlreadyPendingError(RestoreStateError):
    """Another restore waits for the next start, or is being applied."""

    code = "restore_already_pending"


class RestoreOwnerChoiceRequiredError(RestoreStateError):
    """A restore confirmed from the app of a managed instance must name the owner's account (B5-1)."""

    code = "owner_choice_required"


class RestoreOwnerEmailNotSetError(RestoreStateError):
    """A managed instance without ``LIBREFOLIO_ADMIN_EMAIL``: no owner to give an account to (B5-1)."""

    code = "owner_email_not_set"


class RestoreOwnerChoiceInvalidError(RestoreStateError):
    """The account named is not one the owner may choose: not an active administrator of the backup, or another one than
    the account that already holds the owner's address (B5-1)."""

    code = "owner_choice_invalid"


class RestoreOwnerConflictError(RestoreStateError):
    """The backup holds what would defeat the owner's assignment: two accounts on one address or one name, or the owner's
    address as another account's name (B5-1). Its restore to a managed instance that has the owner's address is refused,
    from the app, the command line or the hosting panel (B5-1j), with what to do."""

    code = "owner_conflict"


class RestoreOwnerChoiceNotApplicableError(RestoreStateError):
    """An owner's account named where none is chosen: an instance that is not managed (B5-1)."""

    code = "owner_choice_not_applicable"


class RestoreOwnerPasswordNotOwnerError(RestoreStateError):
    """A password for the owner's account from an administrator who is not the instance's owner now: only the owner may keep
    a password of the backup. Without one, the same administrator confirms as ever."""

    code = "owner_password_not_owner"


class RestoreOwnerNoPasswordError(RestoreStateError):
    """The account chosen as the owner's has no password: it signs in only from a provider."""

    code = "owner_no_password"


class RestoreOwnerPasswordWrongError(RestoreStateError):
    """The password is not the one of the account chosen as the owner's."""

    code = "owner_password_wrong"


class RestoreNotPendingError(RestoreStateError):
    """No restore waits for the next start."""

    code = "restore_not_pending"


#: Why a state file that is there cannot be used (B-33): the file system refuses it (B-32), it is no file (a link, a
#: folder, a FIFO: never followed nor opened), or it holds no state this LibreFolio reads.
UnreadableReason = Literal["io", "not_a_file", "invalid"]


class RestoreStateUnreadableError(RestoreStateError):
    """The state file of the restore is there, but cannot be used (B-32, B-33): whether a restore waits, or is being
    applied, is not known, so nothing may write over it nor take its copy. ``reason``: ``io``, ``not_a_file`` or
    ``invalid``; ``detail``: what the file system said, never a path."""

    code = "restore_state_unreadable"

    def __init__(self, reason: UnreadableReason, detail: str = "") -> None:
        said = {"io": detail or "the file system refuses it", "not_a_file": "it is not a file", "invalid": "it holds no state this LibreFolio reads"}[reason]
        super().__init__(f"The state of the restore cannot be read: {said}")
        self.reason: UnreadableReason = reason
        self.detail = detail


class RestoreNothingToRecoverError(RestoreStateError):
    """``recover_unreadable_restore`` found a state it can read, or none: there is nothing to recover (B-33)."""

    code = "restore_nothing_to_recover"


class RestoreApplyError(RestoreStateError):
    """The data of before could not be put back: the data directory is not whole, and the server must not start on it."""

    code = "restore_apply_failed"


class RestoreOfEarlierVersionError(RestoreApplyError):
    """An earlier version left a restore half way (``earlier_restore.py``): only that version can end it, nothing is touched."""


class RestoreInUseError(RestoreStateError):
    """Another server uses the data directory, or applied the restore found there: this start must not touch it, nor
    serve data whose restore is not committed."""

    code = "restore_in_use"


class RestoreOwnerNotFailedError(RestoreStateError):
    """There is no failed assignment of the owner's account to try again (B5-1b): the last restore from the app has no
    owner named, or its assignment is not in error."""

    code = "owner_not_failed"


def _now() -> datetime:
    return datetime.now(UTC)


# =============================================================================
# Boots
# =============================================================================


def current_boot() -> Boot:
    """This start of the server: its root process (``restart.server_pid``, looked up at each call), that process's
    creation time, read once per process (``_boot_of``), and the launcher's generation (CLD-3c)."""
    return _boot_of(restart.server_pid()).model_copy(update={"generation": boot_generation()})


@functools.cache
def _boot_of(pid: int) -> Boot:
    """The boot of the root process ``pid``, read once per process: on Linux psutil derives a creation time from the
    system's boot time, which a clock step moves, and the two steps of one start must find the same boot."""
    try:
        started = round(psutil.Process(pid).create_time(), 3)
    except psutil.Error:
        started = 0.0
    return Boot(pid=pid, started=started)


def boot_alive(boot: Boot) -> bool:
    """Whether the root process of ``boot`` still runs: its pid exists, with the same creation time, and, when it is
    this server's own root process, the same generation (CLD-3c: after a restart in place the earlier start is gone)."""
    try:
        alive = round(psutil.Process(boot.pid).create_time(), 3) == boot.started
    except psutil.Error:
        return False
    return alive and not (boot.pid == restart.server_pid() and boot.generation != boot_generation())


# =============================================================================
# The state, its lock, its files
# =============================================================================


def _restore_folder(data_dir: Path) -> bool | None:
    """``None`` when there is no ``.restore``; ``False`` when it is a link or a file (never followed); ``True`` otherwise."""
    folder = restore_dir(data_dir)
    if not os.path.lexists(folder):
        return None
    return is_plain_dir(folder)


def _has_state(data_dir: Path) -> bool:
    """Whether ``.restore`` is a plain folder holding a state file: found without creating anything, never through a
    link."""
    return _restore_folder(data_dir) is True and os.path.lexists(restore_state_path(data_dir))


def _state_present(data_dir: Path, step: str) -> bool:
    """Whether a startup step has a restore to look at; a ``.restore`` that is a link or a file is logged and ignored."""
    if _restore_folder(data_dir) is False:
        logger.error("The restore folder of the data directory is not a plain folder: a restore waiting in it is ignored", step=step)
        return False
    return _has_state(data_dir)


@contextlib.contextmanager
def _apply_lock(data_dir: Path) -> Iterator[None]:
    """The exclusive lock of the restore of a data directory, waited for: the workers of one server take turns."""
    path = apply_lock_path(data_dir)
    if fcntl is None:
        with _PROCESS_LOCKS_GUARD:
            local = _PROCESS_LOCKS.setdefault(str(path), threading.Lock())
        with local:
            yield
        return
    fd = os.open(path, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def _read_state(data_dir: Path, now: datetime | None = None) -> RestoreState | None:
    """The state of the restore at ``now``: the state file (``_stored_state``), a confirmation older than
    ``CONFIRMATION_LIFETIME`` read as ended (``_unless_expired``). Every reader goes through here, so that they agree
    before a start writes that end."""
    return _unless_expired(_stored_state(data_dir), now or _now())


def _unless_expired(state: RestoreState | None, now: datetime) -> RestoreState | None:
    """``state``, or, when it still waits ``CONFIRMATION_LIFETIME`` after its confirmation, the restore as rolled back
    (``stage_expired``): nothing was replaced, and the restore it was confirmed over is given back (``_given_back``). It
    ended when its time was over, not when somebody looked: the same at every read, so a notice about it is one event."""
    if state is None or state.status != "pending":
        return state
    confirmed_at = state.confirmed_at if state.confirmed_at.tzinfo is not None else state.confirmed_at.replace(tzinfo=UTC)
    if now - confirmed_at < CONFIRMATION_LIFETIME:
        return state
    return _given_back(state.model_copy(update={"status": "rolled_back", "reason": "stage_expired", "finished_at": confirmed_at + CONFIRMATION_LIFETIME, "waiting": None}))


def _given_back(ended: RestoreState) -> RestoreState:
    """What the state is once ``ended``, rolled back, left nothing behind: the restore it was confirmed over, when that one
    still owes its owner an account (its data is there again), with ``ended`` kept in ``undone``; else ``ended`` itself."""
    if ended.owner_owed is None:
        return ended
    return ended.owner_owed.model_copy(update={"undone": ended.model_copy(update={"owner_owed": None})})


def _stored_state(data_dir: Path) -> RestoreState | None:
    """The state file, read without following a link; ``None`` only when there is none. ``RestoreStateUnreadableError``
    (logged) when it is there but cannot be used: the file system refuses it (``io``, B-32), it is no file (``not_a_file``:
    a link, a folder, a FIFO, never followed nor opened) or no state this LibreFolio reads (``invalid``). Whether a restore
    waits is then not known (B-33: before, the last two read as «none»)."""
    path = restore_state_path(data_dir)
    try:
        if not stat.S_ISREG(os.lstat(path).st_mode):
            logger.error("The state of the restore is not a file: whether a restore waits is not known")
            raise RestoreStateUnreadableError("not_a_file")
        raw = read_regular_file(path)
    except FileNotFoundError:
        return None
    except NotRegularFileError:
        logger.error("The state of the restore is not a file: whether a restore waits is not known")
        raise RestoreStateUnreadableError("not_a_file") from None
    except OSError as exc:
        logger.error("The state of the restore cannot be read", error=f"{type(exc).__name__}: {exc.strerror or exc}")
        raise RestoreStateUnreadableError("io", exc.strerror or type(exc).__name__) from None
    try:
        return RestoreState.model_validate_json(raw)
    except ValidationError:
        logger.error("The state of the restore is not one this LibreFolio can read: whether a restore waits is not known")
        raise RestoreStateUnreadableError("invalid") from None


def _state_at_start(data_dir: Path, now: datetime | None = None) -> RestoreState | None:
    """The state, for a startup step, a confirmation whose time is over written as ended: one the file system does not
    let be read is logged by the reader and left as it is, and the start goes on with the data as it is, as for a state
    no restore can hold (§10, B-32)."""
    try:
        stored = _stored_state(data_dir)
    except RestoreStateUnreadableError:
        return None
    state = _unless_expired(stored, now or _now())
    if state is not None and state is not stored:
        logger.warning("The confirmation of a restore is older than 24 hours: it is not applied, the data was not touched", stage_id=stored.stage_id)
        return _record(data_dir, state)
    return state


def _write_state(data_dir: Path, state: RestoreState) -> None:
    """Write the state atomically: a reader, or the next start, finds the old state or the new one, never half of one."""
    folder = restore_dir(data_dir)
    if not is_plain_dir(folder):
        raise BackupPathError(folder)
    write_private_atomic(restore_state_path(data_dir), state.model_dump_json(indent=2) + "\n")


def _record(data_dir: Path, state: RestoreState) -> RestoreState:
    """Write the state where failing to must not stop what follows (an undo): the failure is logged."""
    try:
        _write_state(data_dir, state)
    except (OSError, BackupPathError) as exc:
        logger.error("The state of the restore could not be written", status=state.status, error=str(exc))
    return state


def _remove_path(path: Path) -> None:
    """Remove a folder with its content, or a file; a link is removed, never followed."""
    if is_plain_dir(path):
        shutil.rmtree(path, ignore_errors=True)
    elif os.path.lexists(path):
        with contextlib.suppress(OSError):
            path.unlink()


def read_restore(data_dir: Path | None = None) -> RestoreState | None:
    """The restore of the data directory: waiting, being applied, or the last one that ended. ``None`` when there is
    none, when ``.restore`` or the state file is a link (never followed), or when the state is not one this LibreFolio
    can read. A confirmation older than ``CONFIRMATION_LIFETIME`` no longer waits: rolled back, ``stage_expired``.
    ``RestoreStateUnreadableError`` when the file system does not let the state be read (B-32)."""
    return _restore_at(data_dir or get_data_dir(), _now())


def _restore_at(data_dir: Path, now: datetime) -> RestoreState | None:
    return _read_state(data_dir, now) if _restore_folder(data_dir) else None


#: Every checked copy is protected: the state of the restore cannot be read, so which copy a restore needs is not
#: known (B-33). No stage id equals it.
EVERY_STAGE = "*"


def protected_stage(data_dir: Path) -> str | None:
    """The stage of a restore not finished yet: its copy must be neither pruned nor dropped. ``EVERY_STAGE`` when the
    state cannot be read (logged by the reader): no copy is touched until the administrator recovers (B-33). One whose
    confirmation expired keeps its copy ``_EXPIRY_GRACE`` more."""
    try:
        state = _restore_at(data_dir, _now() - _EXPIRY_GRACE)
    except RestoreStateUnreadableError:
        return EVERY_STAGE
    return state.stage_id if state is not None and state.status in ACTIVE else None


#: ``protected_backup`` when the state of the restore cannot be read: every safety backup may be the way back.
EVERY_SAFETY_BACKUP = "*"


def protected_backup(data_dir: Path) -> str | None:
    """The kept folder of the safety backup of a restore not finished yet (CLD-3c): the clean-up of the kept backups
    never removes it, it is the way back. ``None`` when there is none. ``EVERY_SAFETY_BACKUP`` when the state cannot be
    read (logged by the reader), or when there is no state at all (a cancel, or an unreadable state set aside by
    ``--recover previous``): then a safety backup may be the only copy of the data of before, and none is removed. Also
    for a restore not finished whose journal names none yet: a start may be making it, ``_EXPIRY_GRACE`` after its
    confirmation expired too."""
    try:
        state = _restore_at(data_dir, _now() - _EXPIRY_GRACE)
    except RestoreStateUnreadableError:
        return EVERY_SAFETY_BACKUP
    if state is None:
        return EVERY_SAFETY_BACKUP
    if state.status not in ACTIVE:
        return None
    # A restore not finished whose journal names no safety backup yet may be making it in another process: every one.
    return state.safety_backup.folder if state.safety_backup is not None else EVERY_SAFETY_BACKUP


def protected_source(data_dir: Path) -> str | None:
    """The id of the kept backup a restore not finished yet started from (L10): rolled back, it is what the administrator
    starts again from. ``None``: of none, or the state cannot be read (logged by the reader)."""
    try:
        state = _restore_at(data_dir, _now() - _EXPIRY_GRACE)
    except RestoreStateUnreadableError:
        return None
    return state.source_backup if state is not None and state.status in ACTIVE else None


def restore_state_problem(data_dir: Path | None = None) -> RestoreStateUnreadableError | None:
    """Why the state of the restore cannot be read, or ``None`` when it can or when there is none; never raises. The
    hook of the start (H-62): an instance whose restore state is unreadable serves no data until the administrator runs
    ``dev.py backup pending --recover`` (B-33)."""
    try:
        read_restore(data_dir)
    except RestoreStateUnreadableError as exc:
        return exc
    except Exception as exc:  # noqa: BLE001 — a probe: the start asks it, and an unexpected error says «cannot read»
        logger.error("The state of the restore could not be probed", error=type(exc).__name__)
        return RestoreStateUnreadableError("io", type(exc).__name__)
    return None


#: Whether ``recover_unreadable_restore`` moves data. ``backup pending --json`` says it (``previous_moves_data``) to the
#: hosting panel, which reads it before it runs ``--recover previous``. It becomes true only if that function ever moves
#: data: a test compares the two.
RECOVERY_MOVES_DATA = False


def recover_unreadable_restore(data_dir: Path | None = None, *, now: datetime | None = None) -> str:
    """Set aside a state of the restore that cannot be read (B-33), so that LibreFolio serves the data again and another
    restore can be confirmed; the name it is kept under, ``restore.json.unreadable-<UTC time>``, never read again. No folder
    moves: the data is whole, or its safety backup is in ``backups/``, where ``protected_backup`` keeps it.

    ``RestoreNothingToRecoverError`` when the state can be read or there is none; ``RestoreOfEarlierVersionError`` when an
    earlier version may have left data in ``.restore/previous/``; ``RestoreInUseError`` while a server serves the data
    directory. Nothing changes in any of them.
    """
    data_dir = data_dir or get_data_dir()
    now = now or _now()
    if _restore_folder(data_dir) is not True or restore_state_problem(data_dir) is None:
        raise RestoreNothingToRecoverError("The state of the restore can be read, or there is none: nothing to recover")
    _refuse_an_earlier_restore(data_dir)
    with _apply_lock(data_dir), _exclusive_serving_lock(data_dir) as served:
        if served:
            raise RestoreInUseError("A server serves the data directory: stop it first")
        problem = restore_state_problem(data_dir)
        if problem is None:
            raise RestoreNothingToRecoverError("The state of the restore can be read, or there is none: nothing to recover")
        kept = f"{restore_state_path(data_dir).name}.unreadable-{now.astimezone(UTC):%Y%m%dT%H%M%SZ}"
        os.rename(restore_state_path(data_dir), restore_state_path(data_dir).with_name(kept))
        fsync_dir(restore_dir(data_dir))
    logger.warning("The unreadable state of a restore was set aside: the data stays as it is", reason=problem.reason)
    return kept


def _refuse_an_earlier_restore(data_dir: Path) -> None:
    """``RestoreOfEarlierVersionError`` when an earlier version left a restore half way: nothing may be touched."""
    found = earlier_restore.find(data_dir)
    if found is not None:
        logger.critical("An earlier version left a restore half way: LibreFolio touches nothing", why=found.why)
        raise RestoreOfEarlierVersionError(found.message)


def _copy_usable(data_dir: Path, stage_id: str) -> bool:
    """Whether the checked copy can be moved into place: plain folders down to it, its database a file."""
    copy = stage_data_dir(data_dir, stage_id)
    folders = (restore_dir(data_dir), stages_dir(data_dir), stage_dir(data_dir, stage_id), copy, copy / "sqlite")
    if not all(is_plain_dir(folder) for folder in folders):
        return False
    if any(os.path.lexists(copy / name) and not is_plain_dir(copy / name) for name in SWAPPED_FOLDERS):
        return False
    try:
        return stat.S_ISREG((copy / DATABASE_ENTRY).lstat().st_mode)
    except OSError:
        return False


def _remove_leftovers(data_dir: Path, stage_id: str | None, safety_backup: replace.SafetyBackupRef | None = None) -> None:
    """Remove what a finished restore leaves: what an earlier version left in ``previous/`` and
    ``failed/`` (a whole copy of the data), a folder copied halfway, its safety backup (CLD-3c), its copy."""
    for path in (previous_dir(data_dir), failed_dir(data_dir), replace.incoming_dir(data_dir)):
        _remove_path(path)
    replace.remove_safety_backup(data_dir, safety_backup)
    if stage_id is None or not is_job_id(stage_id):
        return
    remove_stage(data_dir, stage_id)
    if is_plain_dir(restore_dir(data_dir)) and is_plain_dir(checks_dir(data_dir)):
        with contextlib.suppress(OSError):
            check_state_path(data_dir, stage_id).unlink(missing_ok=True)


# =============================================================================
# Confirming and cancelling
# =============================================================================


def owner_choices(candidates, owner_email: str) -> tuple[frozenset[int], int | None]:
    """The accounts the owner may choose among a report's candidates, and the one they must choose: the account that
    already holds their address, when the backup has it (no other account can take it); otherwise any active
    administrator."""
    from backend.app.services.accounts.user_service import same_email  # noqa: PLC0415

    forced = next((candidate.user_id for candidate in candidates if candidate.email is not None and same_email(candidate.email, owner_email)), None)
    if forced is not None:
        return frozenset({forced}), forced
    return frozenset(candidate.user_id for candidate in candidates if candidate.is_superuser and candidate.is_active), None


@dataclass(frozen=True)
class OwnerPick:
    """The account a restore with nobody to ask gives the owner (B5-1j): ``how`` is ``holds_address`` (it already has the
    owner's address), ``marked`` (the one active administrator the backup marks as its owner) or ``none``."""

    user_id: int | None
    username: str | None
    how: Literal["holds_address", "marked", "none"]


def pick_owner(candidates, owner_email: str) -> OwnerPick:
    """The owner's account of a restore confirmed on the command line or by the hosting panel of a managed instance, from
    the report's candidates, in this order: (1) the account that holds the owner's address, whatever its role (the
    comparison ``owner_choices`` makes); (2) the one active administrator the backup marks as its owner; (3) nobody. Two
    marked, or a marked account that is not an active administrator, is nobody: never the first by id. The mark is written
    by whoever prepared the backup, so it only suggests which account; the restore closes that account's password whatever
    the choice, and the owner's link goes to ``LIBREFOLIO_ADMIN_EMAIL``, never to an address of the backup."""
    from backend.app.services.accounts.user_service import same_email  # noqa: PLC0415

    holder = next((candidate for candidate in candidates if candidate.email is not None and same_email(candidate.email, owner_email)), None)
    if holder is not None:
        return OwnerPick(holder.user_id, holder.username, "holds_address")
    marked = [candidate for candidate in candidates if candidate.is_instance_owner and candidate.is_superuser and candidate.is_active]
    if len(marked) == 1:
        return OwnerPick(marked[0].user_id, marked[0].username, "marked")
    return OwnerPick(None, None, "none")


def owner_plan(report) -> OwnerPick | None:
    """What a restore with nobody to ask does about the owner, for the command line's report: ``None`` where it does
    nothing (not a managed instance, or no ``LIBREFOLIO_ADMIN_EMAIL``)."""
    from backend.app.services.platform.instance_backup.owner import configured_owner_email, owner_choice_required  # noqa: PLC0415 — owner imports this module

    owner_email = configured_owner_email() if owner_choice_required() else None
    return None if owner_email is None else pick_owner(report.owner_candidates, owner_email)


#: The outcome recorded at the confirmation of a restore that found nobody for the owner: ``backup pending`` says so.
OWNER_OUTCOME_NONE = "none"

#: The outcome recorded at the confirmation by the hosting panel of a managed instance whose backup has one owner, an active
#: administrator with the owner's address (B5-1l): the commit keeps their password and sessions and nothing is sent.
OWNER_OUTCOME_KEPT = "kept"


def keeps_owner(candidates, owner_marks: int, owner_email: str) -> int | None:
    """The account whose password and sessions a restore from the hosting panel keeps (B5-1l), or ``None``: exactly one
    account of the backup is marked as the instance's owner (``owner_marks``, counted over every account), it is an
    active administrator, and it holds the owner's address (``LIBREFOLIO_ADMIN_EMAIL``). The mark and the address are
    written by whoever prepared the backup: the developer accepted that a copy fabricated in the provider's depository
    would pass (an automatic restore of the same instance must be transparent). Anywhere else, B5-1j applies."""
    from backend.app.services.accounts.user_service import same_email  # noqa: PLC0415

    if owner_marks != 1:
        return None
    match = [candidate for candidate in candidates if candidate.is_instance_owner and candidate.is_superuser and candidate.is_active and candidate.email is not None and same_email(candidate.email, owner_email)]
    return match[0].user_id if len(match) == 1 else None


#: What to do about a backup the owner's assignment would refuse: said in the refusal.
_OWNER_CONFLICT_ADVICE = "remove the duplicate account or free the address in the instance the backup comes from, make a new backup, and check it again"


def _check_owner_report(report, owner_email: str) -> None:
    """The report must have been read for this owner's address (the candidates depend on it) and hold nothing that would
    defeat the owner's assignment; a refusal says what to do."""
    from backend.app.services.accounts.user_service import email_fold  # noqa: PLC0415

    if report.owner_email_checked is None or email_fold(report.owner_email_checked) != email_fold(owner_email):
        raise RestoreStageOutdatedError("The owner's address changed since the check: check the archive again")
    if report.owner_conflicts:
        raise RestoreOwnerConflictError(f"The backup cannot give the owner their account: {', '.join(report.owner_conflicts)}. To restore it: {_OWNER_CONFLICT_ADVICE}")


@dataclass(frozen=True)
class OwnerPassword:
    """The password typed for the account chosen as the owner's: ``by_the_owner``, whether whoever confirms is the
    instance's owner now; ``counted`` runs the comparison under a limit on guessing, whose refusal goes out as it is
    (``login_throttle.check_restored_password``)."""

    value: SecretStr
    by_the_owner: bool
    counted: Callable[[Callable[[], bool]], bool]


def _prove_owner_password(data_dir: Path, stage_id: str, user_id: int, password: OwnerPassword) -> None:
    """Refuse a password that is not the one of the account ``user_id`` of the checked copy. The last question of a
    confirmation, so that one refused for another reason is no attempt; slow (bcrypt), so never under the apply lock."""
    from backend.app.services.accounts.auth_service import has_password, verify_password_or_dummy  # noqa: PLC0415 — accounts import the platform services
    from backend.app.services.platform.instance_backup import stage_peek  # noqa: PLC0415 — it imports the accounts

    if not password.by_the_owner:
        raise RestoreOwnerPasswordNotOwnerError("Only the owner of this instance can keep a password of the backup")
    try:
        hashed = stage_peek.account_hash(data_dir, stage_id, user_id)
    except stage_peek.StageCopyGoneError:
        raise RestoreStageMissingError("No checked copy has this id") from None
    if hashed is None:
        raise RestoreOwnerChoiceInvalidError("This account cannot become the owner's: choose one the report offers")
    if not has_password(hashed):
        raise RestoreOwnerNoPasswordError("This account has no password: it signs in only from a provider")
    if not password.counted(lambda: verify_password_or_dummy(password.value.get_secret_value(), hashed)):
        raise RestoreOwnerPasswordWrongError("This is not the password of the account in the backup")


def _check_owner_choice(report, confirmed_via: str, owner_user_id: int | None, *, with_password: bool = False) -> tuple[int | None, str | None]:
    """The owner's account of a confirmation, and the outcome to record at once (B5-1, B5-1j).

    From the app of a managed instance (``admin``): the owner's choice, mandatory and one of the report's. By the hosting
    panel or on the command line of a managed instance with ``LIBREFOLIO_ADMIN_EMAIL`` set: nobody chooses, so the
    account is picked from the report (``pick_owner``); ``none`` is recorded when nobody can be. Elsewhere none, and a
    choice named, or a password for it, is refused. Where the account is chosen or picked, the report must have been read
    for this owner's address, and must hold no conflict."""
    from backend.app.services.platform.instance_backup.owner import configured_owner_email, owner_choice_required  # noqa: PLC0415 — owner imports this module

    by_the_app = confirmed_via == "admin"
    if (owner_user_id is not None or with_password) and (not owner_choice_required() or not by_the_app):
        raise RestoreOwnerChoiceNotApplicableError("No owner's account is chosen for this restore")
    if not owner_choice_required():
        return None, None
    owner_email = configured_owner_email()
    if owner_email is None:
        if by_the_app:
            raise RestoreOwnerEmailNotSetError("LIBREFOLIO_ADMIN_EMAIL is not set: no owner to give an account to")
        return None, None  # nobody to ask and no trusted address: as before, no owner is named
    _check_owner_report(report, owner_email)
    if confirmed_via == "panel" and (kept := keeps_owner(report.owner_candidates, report.owner_marks, owner_email)) is not None:
        return kept, OWNER_OUTCOME_KEPT
    if not by_the_app:
        picked = pick_owner(report.owner_candidates, owner_email)
        if picked.user_id is None:
            logger.warning("No account of the backup can be taken for the owner: the restore goes on without one; name one afterwards with ./dev.py user reassign-owner <username>")
            return None, OWNER_OUTCOME_NONE
        return picked.user_id, None
    if owner_user_id is None:
        raise RestoreOwnerChoiceRequiredError("Choose the account of the backup that becomes the owner's")
    allowed, _forced = owner_choices(report.owner_candidates, owner_email)
    if owner_user_id not in allowed:
        raise RestoreOwnerChoiceInvalidError("This account cannot become the owner's: choose one the report offers")
    return owner_user_id, None


def owner_assignment_problem(data_dir: Path | None = None) -> str | None:
    """What still keeps the owner from their account after a restore that names one (B5-1, B5-1j), for the restore guard (H):
    ``pending`` until the first start gave it, the code of the refusal when it could not; ``None`` when there is nothing
    to give (no such restore, done, a state that cannot be read: ``restore_state_problem`` says that one). Never raises.

    Until a restore commits, the one it was confirmed over answers (``owner_owed``): an instance closed for its owner never
    opens because another restore waits, is under way or was undone."""
    try:
        state = read_restore(data_dir or get_data_dir())
    except Exception:  # noqa: BLE001 — a probe: an unreadable state is restore_state_problem's to report
        return None
    return _owner_problem(state if state is None or state.status == "committed" else state.owner_owed)


def _owner_problem(state: RestoreState | None) -> str | None:
    """``owner_assignment_problem`` of a state already read, and of nothing it carries."""
    if state is None or state.status != "committed" or state.owner_user_id is None:
        return None
    if state.owner_outcome is None:
        return "pending"
    if state.owner_outcome.startswith("error:"):
        return state.owner_outcome.removeprefix("error:")
    return None


#: The word a program reads for each answer of ``owner_assignment_problem``; any other code is ``unknown``.
_OWNER_REFUSALS: dict[str, OwnerRefusal] = {
    "pending": "pending",
    "EMAIL_TAKEN": "email_taken",
    "USER_NOT_FOUND": "user_not_found",
    "NOT_MANAGED": "not_managed",
    "OWNER_EMAIL_NOT_SET": "owner_email_not_set",
}


def owner_refusal(state: RestoreState | None, *, without_owner: bool) -> OwnerRefusal | None:
    """Why the owner has no account after the restore ``state``, in one word for a program (``backup pending --json``, the
    panel's status): the refusal, ``pending`` until a start gives it, or ``no_account`` when the restore is committed and
    the instance serves ``without_owner``. ``None`` when there is nothing to say. Never a name, an address or an id.

    ``without_owner``: whether this is a managed instance whose database records no owner now. It is the caller's to
    read, and never told from the outcome ``none``, which stays in the state after an owner is named."""
    problem = _owner_problem(state)
    if problem is not None:
        return _OWNER_REFUSALS.get(problem, "unknown")
    return "no_account" if without_owner and state is not None and state.status == "committed" else None


def _awaits_owner(state: RestoreState | None) -> bool:
    """Whether the restore still waits for its owner: not given yet, refused, or nobody could be picked."""
    return _owner_problem(state) is not None or (state is not None and state.status == "committed" and state.owner_outcome == OWNER_OUTCOME_NONE)


def _owner_owed_by(data_dir: Path, state: RestoreState | None) -> RestoreState | None:
    """The committed restore whose owner still has no account, for one confirmed over ``state`` to carry: ``state`` itself,
    also when the account it gave is gone and the instance has no owner; or the one it carries already, when it was itself
    confirmed over it and is not given back yet."""
    from backend.app.services.platform.instance_backup.owner import no_owner_recorded  # noqa: PLC0415 — owner imports this module

    if state is None or state.status != "committed":
        return state.owner_owed if state is not None else None
    return state.model_copy(update={"undone": None}) if _awaits_owner(state) or no_owner_recorded(data_dir) else None


def restore_owing_owner(data_dir: Path) -> RestoreState | None:
    """The restore whoever names the owner by hand must reckon with: the committed one that still waits for its owner, or,
    with ``owner_owed``, one not ended yet that was confirmed over it, until whose end nobody can be named. One read for
    both, since a restore may be confirmed at any moment. ``None`` when there is none, or when the state cannot be read.
    Never raises."""
    try:
        state = read_restore(data_dir)
    except Exception:  # noqa: BLE001 — a probe: an unreadable state is restore_state_problem's to report
        return None
    return state if state is not None and (state.owner_owed is not None or _awaits_owner(state)) else None


def _restore_in(state: RestoreState | None, stage_id: str) -> RestoreState | None:
    """The restore ``stage_id``: ``state`` itself, or the one it carries (a restore may be confirmed over it while its owner
    is being set: ``confirm_restore`` does not wait for the owner's lock)."""
    for found in (state, state.owner_owed if state is not None else None):
        if found is not None and found.stage_id == stage_id:
            return found
    return None


def _write_in(data_dir: Path, state: RestoreState, changed: RestoreState) -> None:
    """Write ``changed``, a restore ``_restore_in`` found in ``state``, where it was, in one write."""
    _write_state(data_dir, changed if changed.stage_id == state.stage_id else state.model_copy(update={"owner_owed": changed}))


def _owner_becomes(state: RestoreState, user_id: int) -> dict[str, Any]:
    """The fields of ``state`` that name ``user_id`` as the owner's account; ``owner_changed`` once it was another, for good."""
    return {"owner_user_id": user_id, "owner_changed": True if user_id != state.owner_user_id else state.owner_changed}


def record_owner_by_hand(data_dir: Path, stage_id: str, user_id: int, outcome: str, *, settled_too: bool = False) -> bool:
    """Record in the restore ``stage_id`` the account the operator made the owner's (``user reassign-owner``, ``backup
    pending --recover new_owner``), and that it is done: no start gives it to another account nor keeps the instance closed.
    Whether it kept the instance closed until now. Nothing is written when the restore no longer waits for its owner, unless
    ``settled_too``: the account it gave is gone, and this one is in its place. One confirmed over it meanwhile carries it,
    and holds the record."""
    with _apply_lock(data_dir):
        top = _read_state(data_dir)
        state = _restore_in(top, stage_id)
        if state is None or not (_awaits_owner(state) or (settled_too and state.status == "committed")):
            return False
        _write_in(data_dir, top, state.model_copy(update={**_owner_becomes(state, user_id), "owner_outcome": outcome, "owner_password_proved": False}))
    logger.warning("The owner of the restored data was set by hand", stage_id=stage_id, user_id=user_id, outcome=outcome)
    return _owner_problem(state) is not None


def owner_pending(data_dir: Path) -> tuple[str, int] | None:
    """The committed restore whose owner is still to be set: its stage and the chosen account; ``None`` otherwise."""
    if not _state_present(data_dir, "restore-owner"):
        return None
    state = _state_at_start(data_dir)
    if state is None or state.status != "committed" or state.owner_user_id is None or state.owner_outcome is not None:
        return None
    return state.stage_id, state.owner_user_id


def owner_keeps_password(data_dir: Path, stage_id: str) -> bool:
    """Whether the first start gives the owner's account of the restore ``stage_id`` with the password it has: proved when
    the restore was confirmed, and still that one at the commit. ``False`` when it cannot be told: a link then goes out."""
    state = _restore_in(_state_at_start(data_dir), stage_id)
    return state is not None and state.owner_password_proved


def record_owner_outcome(data_dir: Path, stage_id: str, outcome: str) -> RestoreState | None:
    """Record what the start did with the owner's account, once: a later record of the same restore changes nothing. One
    confirmed over it meanwhile carries it, and holds the record. Returns the restore ``stage_id``, else the last one."""
    with _apply_lock(data_dir):
        top = _read_state(data_dir)
        state = _restore_in(top, stage_id)
        if state is None or state.owner_outcome is not None:
            return state or top
        state = state.model_copy(update={"owner_outcome": outcome})
        _write_in(data_dir, top, state)
        return state


def reset_owner_assignment(data_dir: Path | None = None, *, said: dict[str, str] | None = None) -> bool:
    """Clear the recorded error of the owner's assignment so it is tried again (B5-1b): ``backup pending --recover owner``.

    An outcome of ``error:<CODE>`` is terminal (``owner_pending`` does not retry it), and the restore guard serves no data
    while it stands. That outcome is cleared, in one write with the account it is tried on: the restore's choice while it is
    in the database, else the one that holds the owner's address (``instance_owner.owner_seat``), whose username goes in
    ``said`` as ``username``. With nobody to take, or a database that cannot tell, the account stays: a state that names
    none would open the instance. Only a command picks, never a start. A password proved at the confirmation counts no
    more, even for the same account. Whether a server serves the data directory: it only retries at its start, so then
    nothing is called here.

    ``RestoreOwnerNotFailedError`` when there is nothing to clear (nothing is written); ``RestoreInUseError`` while
    another process is setting the owner now. Lock order: the owner's lock, then the apply lock.
    """
    from backend.app.services.platform.instance_backup.owner import held_owner_lock, seat_of_the_owner  # noqa: PLC0415 — owner imports this module

    data_dir = data_dir or get_data_dir()
    if _restore_folder(data_dir) is not True:
        raise RestoreOwnerNotFailedError("There is no restore here: nothing to try again")
    with held_owner_lock(data_dir) as held:
        if not held:
            raise RestoreInUseError("The owner's account is being set by another process: run the command again in a moment")
        with _apply_lock(data_dir), _exclusive_serving_lock(data_dir) as served:
            state = _read_state(data_dir)
            if state is None or state.status != "committed" or state.owner_user_id is None or state.owner_outcome is None or not state.owner_outcome.startswith("error:"):
                raise RestoreOwnerNotFailedError("The owner's account has no failed assignment: nothing to try again")
            code = state.owner_outcome.removeprefix("error:")
            seat = seat_of_the_owner(data_dir, state.owner_user_id)
            other = seat.account if seat is not None and seat.account is not None and seat.account.id != state.owner_user_id else None
            _write_state(data_dir, state.model_copy(update={**(_owner_becomes(state, other.id) if other is not None else {}), "owner_outcome": None, "owner_password_proved": False}))
    if other is not None and said is not None:
        said["username"] = other.username
    logger.warning("The failed assignment of the owner's account was cleared: it is tried again", stage_id=state.stage_id, code=code, another_account=other is not None)
    return served


def confirm_restore(
    stage_id: str,
    *,
    confirmed_by: str,
    confirmed_via: ConfirmedVia = "admin",
    owner_user_id: int | None = None,
    owner_password: OwnerPassword | None = None,
    allow_removing_backups: Sequence[str] | None = None,
    data_dir: Path | None = None,
    now: datetime | None = None,
) -> RestoreState:
    """Confirm the restore of a checked copy: it waits for the next start of the server, which applies it.

    ``BackupPathError`` when ``.restore`` is a link or a file; then ``RestoreStageMissingError``,
    ``RestoreNotRestorableError``, ``RestoreStageExpiredError``, ``RestoreStageOutdatedError``, in this order; then
    ``RestoreAlreadyPendingError``, or ``RestoreStateUnreadableError`` when the state there cannot be read: a restore
    half applied may be behind it, and its journal is never written over (B-32).

    ``allow_removing_backups`` (L10): the ids of the kept backups the administrator was shown and lets the start remove for
    the safety backup; none or empty: no yes. ``RestoreBackupsNotRemovableError`` when one is not a kept backup that may
    go, when the disk filled up meanwhile and another would have to go too, or with a restore of a hosting panel: nothing is
    confirmed, and the check still stands.

    ``owner_password``: the password of ``owner_user_id`` in the backup. When it is right the account keeps it, and the
    state records that yes alone. It is asked about last, after every other refusal but one: another confirmation that comes
    first while it is compared. ``RestoreOwnerPasswordNotOwnerError``, ``RestoreOwnerNoPasswordError``,
    ``RestoreOwnerPasswordWrongError``, or what its ``counted`` raises: nothing is confirmed.

    The copy of the very restore that waits is ``RestoreAlreadyPendingError`` before all the others: its check expires
    before its confirmation does, and whoever confirms it again must not hear that the restore is lost.
    """
    data_dir = data_dir or get_data_dir()
    now = now or _now()
    if _restore_folder(data_dir) is False:
        raise BackupPathError(restore_dir(data_dir))
    waiting = _read_state(data_dir, now)
    if waiting is not None and waiting.status in ACTIVE and waiting.stage_id == stage_id:
        raise RestoreAlreadyPendingError("This restore already waits for the next start")
    if not is_job_id(stage_id) or not _copy_usable(data_dir, stage_id):
        raise RestoreStageMissingError("No checked copy has this id")
    try:
        report = read_report(data_dir, stage_id)
    except FileNotFoundError:
        # No report it can read (B-53). A transient error of the disk is no missing copy: it reaches the caller, an error
        # to try again, never a «not found» that makes the tab forget the check (B-55).
        raise RestoreStageMissingError("No checked copy has this id") from None
    _check_report(data_dir, stage_id, report, confirmed_via, now)
    owner_user_id, owner_outcome = _check_owner_choice(report, confirmed_via, owner_user_id, with_password=owner_password is not None)
    allowed = _check_allowed(data_dir, allow_removing_backups, confirmed_via, report.source_backup, lambda: restore_room.missing_by_report(data_dir, report), now)
    proved = False
    if owner_password is not None and owner_user_id is not None:
        if waiting is not None and waiting.status in ACTIVE:
            raise RestoreAlreadyPendingError("A restore already waits for the next start")
        _prove_owner_password(data_dir, stage_id, owner_user_id, owner_password)
        proved = True
    ensure_private_dir(restore_dir(data_dir), data_dir)
    with _apply_lock(data_dir):
        current = _read_state(data_dir, now)
        if current is not None and current.status in ACTIVE:
            raise RestoreAlreadyPendingError("A restore already waits for the next start")
        # A finished restore's safety backup a start did not get to remove: its data is settled, it protects nothing.
        _remove_leftovers(data_dir, None, current.safety_backup if current is not None else None)
        state = RestoreState(
            status="pending",
            stage_id=stage_id,
            data_dir=str(data_dir.resolve()),
            confirmed_at=now,
            confirmed_by=confirmed_by,
            confirmed_via=confirmed_via,
            backup_created_at=report.backup.created_at,
            backup_app_version=report.backup.app_version,
            action=report.action,
            owner_user_id=owner_user_id,
            owner_outcome=owner_outcome,
            owner_changed=False,
            owner_password_proved=proved,
            source_backup=report.source_backup,
            allow_removing_backups=allowed,
            allowed_at=now if allowed else None,
            owner_owed=_owner_owed_by(data_dir, current),
        )
        _write_state(data_dir, state)
        # A new restore: no ticket of an older one reads it.
        drop_ticket(data_dir=data_dir)
    # The room of the volume for this restore is judged enough: a need of a check on the volume is gone.
    space_needed.clear(data_dir, "restore_check", ("volume",))
    logger.warning("Restore confirmed: the next start of the server applies it", stage_id=stage_id, confirmed_by=confirmed_by, confirmed_via=confirmed_via, action=report.action, may_remove_backups=len(allowed or ()))
    if state.owner_password_proved:
        logger.warning("The password of the owner's account was proved: the restore keeps it", stage_id=stage_id, user_id=owner_user_id, confirmed_by=confirmed_by)
    return state


def _check_report(data_dir: Path, stage_id: str, report, confirmed_via: ConfirmedVia, now: datetime) -> None:
    """Refuse a check that found what forbids a restore, or that no longer holds now: the room, its age, LibreFolio's revision."""
    if report.blockers:
        raise RestoreNotRestorableError(f"The archive cannot be restored: {', '.join(report.blockers)}")
    # C8: data grown since the check, or a limit its hosting provider lowered: asked again here with the numbers of now, from the
    # limit the check recorded, never the setting in the database; the check is made again.
    problem = problem_at_confirmation(report.database_size + report.files_size, report.storage_limit_mb, report.storage_limit_locked, data_dir=data_dir, restored_database_bytes=report.database_size)
    # L10: a disk the kept backups can make room on refuses nothing; without a yes the start then waits (``no_space``).
    problem, _to_allow = restore_room.settle(problem, data_dir, may_remove=confirmed_via != "panel", source=report.source_backup, now=now)
    if problem is not None:
        # CLD-3d: what the volume lacks is the room the hosting panel can give (``space_needed``).
        space_needed.record(data_dir, "restore_check", "volume", problem.disk_missing_bytes, job_id=stage_id)
        raise RestoreNotRestorableError("The archive cannot be restored: storage_limit")
    if report.expires_at <= now:
        raise RestoreStageExpiredError("The check of the archive expired: check it again")
    head = alembic_head_revision()
    if head is not None and head != report.head_revision:
        raise RestoreStageOutdatedError("LibreFolio was updated since the check: check the archive again")


def _check_allowed(data_dir: Path, job_ids: Sequence[str] | None, confirmed_via: ConfirmedVia, source: str | None, missing: Callable[[], int | None], now: datetime) -> list[str] | None:
    """The kept backups a confirmation lets the start remove, each once; ``None`` without a yes. ``missing``: the bytes that lack
    now, asked only for a yes: one the disk outgrew since the list was shown is refused."""
    if not job_ids:
        return None
    if confirmed_via == "panel":
        raise RestoreBackupsNotRemovableError("A restore of a hosting panel removes no backup")
    refused = restore_room.not_removable(data_dir, job_ids, source=source)
    if refused:
        raise RestoreBackupsNotRemovableError(f"Not kept backups a restore may remove: {len(refused)}")
    if restore_room.outgrown(data_dir, job_ids, missing, source=source, now=now):
        raise RestoreBackupsNotRemovableError("Nothing confirmed: the backups allowed are no longer enough for the safety backup")
    return list(dict.fromkeys(job_ids))


def cancel_restore(*, data_dir: Path | None = None, drop_copy: bool = False) -> RestoreState:
    """Drop the restore waiting for the next start; the state it had. ``RestoreNotPendingError`` when none waits. The one it
    was confirmed over, when its owner still has no account, is written back in its place, in one write.

    ``drop_copy`` also removes its checked copy; otherwise the copy stays until it expires, and can be confirmed again.
    A copy that cannot be removed is logged, never raised: the restore is cancelled already, and the copy goes when its
    check expires (``restore_jobs.prune``).
    The one-time ticket of its outcome goes too. Without a restore nothing is created, not even the lock.
    ``RestoreStateUnreadableError`` when the state cannot be read: nothing is dropped (B-32).
    """
    data_dir = data_dir or get_data_dir()
    # Read first without the lock, as prepare_restart does: a state that cannot be read is said, never taken for none.
    waiting = read_restore(data_dir)
    if waiting is None or waiting.status != "pending":
        raise RestoreNotPendingError("No restore waits for the next start")
    with _apply_lock(data_dir):
        state = _read_state(data_dir)
        if state is None or state.status != "pending":
            raise RestoreNotPendingError("No restore waits for the next start")
        if state.owner_owed is not None:
            _write_state(data_dir, state.owner_owed)
        else:
            restore_state_path(data_dir).unlink()
            fsync_dir(restore_dir(data_dir))
        drop_ticket(data_dir=data_dir)
        copy_dropped = drop_copy
        if drop_copy:
            # Inside the lock: a confirmation of the same copy, from another page, cannot come in between.
            try:
                _remove_leftovers(data_dir, state.stage_id)
            except OSError as exc:
                copy_dropped = False
                logger.warning("The copy of a cancelled restore could not be removed: it goes when its check expires", stage_id=state.stage_id, error=f"{type(exc).__name__}: {exc.strerror or exc}")
    logger.info("Pending restore cancelled", stage_id=state.stage_id, copy_dropped=copy_dropped)
    return state


def prepare_restart(*, data_dir: Path | None = None) -> tuple[RestoreState, str]:
    """The restore waiting for the next start, and a new one-time ticket of its outcome (``outcome.issue_ticket``),
    issued under the restore's lock: a cancel or a confirmation cannot come in between, and two restart requests take
    turns on the ticket's file. ``RestoreNotPendingError`` when none waits; then nothing is written, not even the lock.
    ``RestoreStateUnreadableError`` when the state cannot be read (B-32); ``BackupPathError`` or an ``OSError`` when the
    ticket cannot be written.
    """
    data_dir = data_dir or get_data_dir()
    # Read first without the lock, as a refused restart writes nothing (not even the lock); then again under it.
    waiting = read_restore(data_dir)
    if waiting is None or waiting.status != "pending":
        raise RestoreNotPendingError("No restore waits for the next start")
    with _apply_lock(data_dir):
        state = _read_state(data_dir)
        if state is None or state.status != "pending":
            raise RestoreNotPendingError("No restore waits for the next start")
        return state, issue_ticket(state.stage_id, data_dir=data_dir)


# =============================================================================
# The serving lock
# =============================================================================


def _open_directory(data_dir: Path) -> int | None:
    try:
        return os.open(data_dir, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    except OSError as exc:
        logger.warning("The data directory cannot be opened for its serving lock", error=f"{type(exc).__name__}: {exc.strerror or exc}")
        return None


@contextlib.contextmanager
def _exclusive_serving_lock(data_dir: Path) -> Iterator[bool]:
    """Whether a server process serves the data directory now (holds its serving lock). When none does, this process
    holds that lock exclusively until the block ends: a process reaching its step ``serving-lock`` meanwhile waits until
    the folders have moved, and never reads them half moved. ``False`` where it cannot be known (no ``fcntl``, a file
    system without ``flock``): the restore then behaves as before the lock existed, and a warning says so."""
    if fcntl is None:
        yield False
        return
    fd = _open_directory(data_dir)
    if fd is None:
        yield False
        return
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            served = False
        except BlockingIOError:
            served = True
        except OSError as exc:
            logger.warning("The serving lock of the data directory cannot be probed: a restore is applied without it", error=f"{type(exc).__name__}: {exc.strerror or exc}")
            served = False
        yield served
    finally:
        # Closing the descriptor releases the lock, however the block ended.
        os.close(fd)


def hold_serving_lock(data_dir: Path | None = None) -> bool:
    """The startup step ``serving-lock``, right after ``data-directories`` and before any step reads the data: this
    process serves the data directory from now until it exits, and holds a shared ``flock`` on the directory itself to
    say so (no file is created); the system releases it with the process, however it ends. While a restore moves the
    folders, it waits until they have moved. Whether it is held; once per data directory and process."""
    data_dir = data_dir or get_data_dir()
    key = str(data_dir.resolve())
    if fcntl is None or key in _SERVING:
        return key in _SERVING
    fd = _open_directory(data_dir)
    if fd is None:
        return False
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            logger.warning("The data directory is locked, by a restore that moves its folders or by a command that asks whether a server runs: this start waits until it is free")
            fcntl.flock(fd, fcntl.LOCK_SH)
    except OSError as exc:
        os.close(fd)
        logger.warning("The serving lock of the data directory cannot be taken: a restore cannot tell that this server runs", error=f"{type(exc).__name__}: {exc.strerror or exc}")
        return False
    _SERVING[key] = fd
    return True


#: What ``serving_now`` finds: a server that serves the data directory; none; a start at work on the restore; or that it
#: cannot be known (no ``fcntl``, a file system without ``flock``).
Serving = Literal["served", "free", "starting", "unknown"]


def serving_now(data_dir: Path) -> Serving:
    """Whether a server serves the data directory now, for the command line that asks it to restart. Asked under the lock of the
    restore, which a start holds while it asks the same: the serving lock taken here for an instant would otherwise make that
    start find «a server serves» and leave its restore waiting (``server_running``). Never waits: a start that holds the lock
    of the restore is the answer."""
    if fcntl is None:
        return "unknown"
    try:
        turn = os.open(apply_lock_path(data_dir), os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    except OSError:  # the restore's folder cannot be written: the command that asks says so when it writes its request
        return "unknown"
    try:
        fcntl.flock(turn, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fd = os.open(data_dir, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    except BlockingIOError:
        os.close(turn)
        return "starting"
    except OSError:  # a file system without flock, or a directory that cannot be opened
        os.close(turn)
        return "unknown"
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return "served"
    except OSError:
        return "unknown"
    finally:
        # Closing a descriptor releases its lock: the serving lock first, then the turn.
        os.close(fd)
        os.close(turn)
    return "free"


#: Why the server does not restart when the command line asks (``restart_request.py``): no restore of the command line waits
#: for a start; it was confirmed for another data directory; the hosting provider blocks the instance; this server does not
#: see the checked copy.
RestartRefusal = Literal["not_applicable", "other_data_directory", "instance_blocked", "copy_missing"]


def allow_removing_backups(job_ids: Sequence[str], *, data_dir: Path | None = None, now: datetime | None = None) -> RestoreState:
    """Let the next start remove the kept backups ``job_ids``, shown to the administrator just now, for the safety backup of the
    restore that waits (L10): the state saved. ``RestoreNotPendingError`` when none waits; ``RestoreBackupsNotRemovableError``
    as at a confirmation, always for a restore a hosting panel confirmed; ``RestoreStateUnreadableError``. Restarts nothing."""
    data_dir, now = data_dir or get_data_dir(), now or _now()
    waiting = read_restore(data_dir)  # without the lock first: a refusal writes nothing
    if waiting is None or waiting.status != "pending":
        raise RestoreNotPendingError("No restore waits for the next start")
    with _apply_lock(data_dir):
        state = _read_state(data_dir, now)
        if state is None or state.status != "pending":
            raise RestoreNotPendingError("No restore waits for the next start")
        allowed = _check_allowed(data_dir, job_ids, state.confirmed_via, state.source_backup, lambda: restore_room.missing_now(data_dir, state, True), now)
        state = state.model_copy(update={"allow_removing_backups": allowed, "allowed_at": now if allowed else None})
        _write_state(data_dir, state)
    logger.warning("A waiting restore may remove kept backups for its safety backup", stage_id=state.stage_id, backups=len(allowed or ()))
    return state


def _restarted_from_the_command_line(state: RestoreState) -> bool:
    """Whether the command line may ask a restart for ``state``: a restore it confirmed that no start left waiting, but for
    ``server_running``, which asks for a restart of the whole server; or, once somebody let its backups go (L10), one of the
    command line or of the app that a start left waiting for a reason a new start may find gone."""
    if state.confirmed_via != "panel" and state.allow_removing_backups is not None:
        return state.waiting in (None, "server_running", "backup_running", "no_space")
    return state.confirmed_via == "cli" and state.waiting in (None, "server_running")


def restart_refusal(data_dir: Path, stage_id: str, *, now: datetime | None = None) -> RestartRefusal | None:
    """Why a restart the command line asks now would not apply the restore of ``stage_id``: everybody would be stopped for
    nothing. ``None`` when it would. Never one the hosting panel confirmed: it waits for the panel's own restart."""
    try:
        state = _restore_at(data_dir, now or _now())
    except RestoreStateUnreadableError:
        return "not_applicable"
    if state is None or state.status != "pending" or state.stage_id != stage_id or not _restarted_from_the_command_line(state):
        return "not_applicable"
    if str(data_dir.resolve()) != state.data_dir:
        return "other_data_directory"
    if _blocked():
        return "instance_blocked"
    return None if _copy_usable(data_dir, stage_id) else "copy_missing"


# =============================================================================
# The startup steps
# =============================================================================


def apply_pending_restore(data_dir: Path | None = None, *, boot: Boot | None = None, now: datetime | None = None) -> RestoreState | None:
    """The startup step ``pending-restore``: apply the restore waiting, or undo the one a dead start left half done. One
    confirmed more than ``CONFIRMATION_LIFETIME`` ago is not applied, whatever it waited for.

    Returns the state after the step, ``None`` when there is no restore. ``RestoreApplyError`` when an undo fails: the
    data directory is half restored, and the start must stop. ``RestoreOfEarlierVersionError`` before anything is touched
    when an earlier version left a restore half way; the launcher stops such a start earlier still.
    """
    data_dir = data_dir or get_data_dir()
    _refuse_an_earlier_restore(data_dir)
    if not _state_present(data_dir, "pending-restore"):
        return None
    boot = boot or current_boot()
    with _apply_lock(data_dir):
        state = _state_at_start(data_dir, now)
        if state is None:
            return None
        if state.status == "pending":
            return _swap(data_dir, state, boot, now or _now())
        if state.status in ("applying", "rolling_back"):
            # A start died during the run or its undo: the data directory is half replaced, and only the undo makes it
            # whole again, whoever serves it.
            with _exclusive_serving_lock(data_dir) as served:
                if served:
                    logger.error("A server serves a data directory that a restore left half swapped: it is put back all the same, and that server must be restarted", stage_id=state.stage_id)
                return _undo(data_dir, state, state.reason or "swap_interrupted", now or _now())
        if state.status == "applied" and state.boot != boot:
            if state.boot is not None and boot_alive(state.boot):
                logger.error("A restore was applied by another server still running on this data directory: this start stops", stage_id=state.stage_id, pid=state.boot.pid)
                raise RestoreInUseError("Another LibreFolio server applied a restore on this data directory and still runs")
            with _exclusive_serving_lock(data_dir) as served:
                if served:
                    logger.error("A server serves this data directory: the restore a start before it applied is not undone under it, and this start stops", stage_id=state.stage_id)
                    raise RestoreInUseError("A LibreFolio server serves this data directory")
                return _undo(data_dir, state, "first_start_failed", now or _now())
        return state


def _swap(data_dir: Path, state: RestoreState, boot: Boot, now: datetime) -> RestoreState:
    """Apply a pending restore in place (CLD-3c, ``replace.py``): the safety backup of the data of now, the journal, then
    each live folder removed and the restored one put in its place. The serving lock is held exclusively from the checks
    to the last move."""
    with _exclusive_serving_lock(data_dir) as served:
        refused = _not_applicable(data_dir, state, now, served=served)
        if refused is not None:
            return refused
        _remove_leftovers(data_dir, None)
        # A start killed after its safety backup was kept and before the journal named it left that backup: none of it
        # is needed, this start makes its own. Only those made since this restore was confirmed.
        retention.remove_safety_backups_since(data_dir, state.confirmed_at)
        copy = stage_data_dir(data_dir, state.stage_id)
        swap = [_entry(data_dir, copy, name) for name in SWAPPED_FOLDERS]
        room = restore_room.StartRoom(data_dir, state, now, lambda removed: _record(data_dir, state.model_copy(update={"removed_backups": state.removed_backups + removed})))
        safety = _safety_backup(data_dir, state, now, room)
        if isinstance(safety, RestoreState):
            return safety
        state = _with_room(state, room)
        try:
            replace.sync_copy(data_dir, copy, [entry.name for entry in swap if entry.staged])
        except OSError as exc:
            logger.error("The checked copy could not be put on the disk: nothing is restored, the restore still waits", exc_info=exc)
            replace.remove_safety_backup(data_dir, safety)
            return state
        before = _largest_session_version(database_path(data_dir))
        journal = state.model_copy(update={"status": "applying", "mode": "replace", "swap": swap, "boot": boot, "waiting": None, "reason": None, "safety_backup": safety, "replaced": [], "session_version_before": before})
        try:
            _write_state(data_dir, journal)
        except (OSError, BackupPathError) as exc:
            logger.error("The journal of the restore could not be written: nothing is restored, the restore still waits", error=str(exc))
            replace.remove_safety_backup(data_dir, safety)
            return state
        started = time.monotonic()
        try:
            for entry in swap:
                replace.replace_folder(data_dir, copy, entry.name, live=entry.live, staged=entry.staged, mode=entry.mode)
                journal = _record(data_dir, journal.model_copy(update={"replaced": [*journal.replaced, entry.name]}))
            applied = journal.model_copy(update={"status": "applied", "applied_at": now, "token_watermark": _largest_token_id(database_path(data_dir))})
            _write_state(data_dir, applied)
        except (OSError, BackupPathError) as exc:
            logger.error("The restore could not put the folders in place: the data of before is put back from the safety backup", error=str(exc), replaced=journal.replaced)
            return _undo(data_dir, journal, "swap_failed", now)
        data_mark.mark_changed(data_dir)  # the data is the backup's from here: a copy made before this is another data's
        logger.warning("Restore applied: this start must complete for it to be kept", stage_id=state.stage_id, action=state.action, pid=boot.pid, seconds=round(time.monotonic() - started, 1))
        return applied


def _entry(data_dir: Path, copy: Path, name: str) -> SwapEntry:
    """One folder of the run as it is before it: whether the live one and the restored one exist, the live one's mode."""
    live = data_dir / name
    exists = os.path.lexists(live)
    return SwapEntry(name=name, live=exists, staged=os.path.lexists(copy / name), mode=stat.S_IMODE(live.lstat().st_mode) if exists else None)


def _with_room(state: RestoreState, room: restore_room.StartRoom) -> RestoreState:
    """``state`` with what this start found and did for the room of the safety backup."""
    return state.model_copy(update={"needed_bytes": room.needed, "missing_bytes": room.missing, "removed_backups": state.removed_backups + room.removed})


def _without_room(data_dir: Path, state: RestoreState, now: datetime, room: restore_room.StartRoom) -> RestoreState:
    """The state recorded when the safety backup does not fit (L10): with a yes for backups that are not enough, rolled back,
    the administrator starts again from the file; without one, or when no room was asked of the backups (the
    work folder's own disk is full), still waiting. The data is unchanged either way."""
    state = _with_room(state, room)
    if state.allow_removing_backups is not None and room.asked:
        stuck = [job_id for job_id in room.stuck if job_id in state.allow_removing_backups]
        logger.error(
            "The backups the restore may remove are not enough for the safety backup: it is rolled back, the data is unchanged",
            stage_id=state.stage_id,
            missing_bytes=room.missing,
            removed=state.removed_backups,
            not_removable=stuck,
        )
        return _record(data_dir, state.model_copy(update={"status": "rolled_back", "reason": restore_room.ALLOWED_NOT_ENOUGH, "finished_at": now, "waiting": None, "stuck_backups": stuck}))
    logger.error("The safety backup of the data does not fit on the disk: the restore waits, the data is unchanged", stage_id=state.stage_id, missing_bytes=room.missing)
    return _record(data_dir, state.model_copy(update={"waiting": "no_space"}))


def _made_with_room(data_dir: Path, room: restore_room.StartRoom) -> replace.SafetyBackupRef:
    """The safety backup; one that stopped for want of room on the data's own disk is tried once more, when kept backups could
    give it theirs (``StartRoom.by_estimate``)."""
    try:
        return replace.make_safety_backup(data_dir, make_room=room)
    except (replace.SafetyBackupError, OSError) as exc:
        full = exc.reason == "no_space" if isinstance(exc, replace.SafetyBackupError) else jobs.out_of_space(exc)
        if not full or not room.by_estimate():
            raise
    logger.warning("The safety backup is tried again: by the estimate the disk has room for it now", backups_removed=room.removed)
    return replace.make_safety_backup(data_dir, make_room=room)


def _safety_backup(data_dir: Path, state: RestoreState, now: datetime, room: restore_room.StartRoom) -> replace.SafetyBackupRef | RestoreState | None:
    """The safety backup of the data of now (``None``: nothing to protect), or the state recorded when it cannot be made:
    still waiting when a backup runs, waiting or rolled back when the disk lacks the space (``_without_room``), rolled back
    when the data holds what a backup cannot carry or the backup fails. Nothing of the data changes in either case; the
    kept backups that went for its room stay counted (L10)."""
    if replace.nothing_to_protect(data_dir, warn=True):
        logger.info("Nothing to protect (no database, or an instance waiting for its restore without accounts): no safety backup", stage_id=state.stage_id)
        return None
    started = time.monotonic()
    try:
        safety = _made_with_room(data_dir, room)
    except jobs.BackupBusyError:
        logger.error("A backup runs on the data directory: the restore waits for the next start", stage_id=state.stage_id)
        return _record(data_dir, state.model_copy(update={"waiting": "backup_running"}))
    except replace.SafetyBackupError as exc:
        if exc.reason == "no_space":
            return _without_room(data_dir, state, now, room)
        return _record(data_dir, _with_room(state, room).model_copy(update={"status": "rolled_back", "reason": "swap_failed", "finished_at": now, "waiting": None}))
    except (OSError, BackupPathError) as exc:
        if jobs.out_of_space(exc):
            # A full disk before the backup's run even started (its work folder, its first state): as one during its run.
            logger.error("The safety backup of the data could not start on a full disk", stage_id=state.stage_id, exc_info=exc)
            return _without_room(data_dir, state, now, room)
        logger.error("The safety backup of the data could not be made: nothing is restored", stage_id=state.stage_id, exc_info=exc)
        return _record(data_dir, _with_room(state, room).model_copy(update={"status": "rolled_back", "reason": "swap_failed", "finished_at": now, "waiting": None}))
    logger.info("Safety backup checked", stage_id=state.stage_id, seconds=round(time.monotonic() - started, 1))
    return safety


def _blocked() -> bool:
    """Whether the hosting provider blocks the instance (``LIBREFOLIO_BLOCKED``). A value that cannot be read counts as
    blocked: the startup checks stop the server on it anyway, and a restore is never applied on a guess."""
    try:
        return instance_blocked()
    except ValueError:
        logger.error("LIBREFOLIO_BLOCKED cannot be read: the restore waits, as on a blocked instance")
        return True


def _not_applicable(data_dir: Path, state: RestoreState, now: datetime, *, served: bool) -> RestoreState | None:
    """Why a pending restore is not applied at this start, as the state then recorded; ``None`` when it can be."""
    if str(data_dir.resolve()) != state.data_dir:
        logger.warning("A restore waits for another data directory: it is not applied here", stage_id=state.stage_id)
        return _record(data_dir, state.model_copy(update={"waiting": "other_data_directory"}))
    if _blocked():
        logger.warning("The hosting provider blocked the instance: the restore waits until it is unblocked", stage_id=state.stage_id)
        return _record(data_dir, state.model_copy(update={"waiting": "instance_blocked"}))
    if served:
        logger.error("A server serves the data directory: the restore waits for a start of the whole server", stage_id=state.stage_id)
        return _record(data_dir, state.model_copy(update={"waiting": "server_running"}))
    if _lock_held(lock_path(data_dir)):
        logger.error("A backup runs on the data directory: the restore waits for the next start", stage_id=state.stage_id)
        return _record(data_dir, state.model_copy(update={"waiting": "backup_running"}))
    if not _copy_usable(data_dir, state.stage_id):
        logger.error("The checked copy of the restore is gone or changed: nothing is restored", stage_id=state.stage_id)
        return _record(data_dir, state.model_copy(update={"status": "rolled_back", "reason": "stage_missing", "finished_at": now, "waiting": None}))
    unmovable = [name for name in SWAPPED_FOLDERS if os.path.lexists(data_dir / name) and not is_plain_dir(data_dir / name)]
    if unmovable:
        logger.error("A folder of the data directory is a link or a file: the restore cannot move it, nothing is restored", folders=unmovable)
        return _record(data_dir, state.model_copy(update={"status": "rolled_back", "reason": "swap_failed", "finished_at": now, "waiting": None}))
    return None


def _undo(data_dir: Path, state: RestoreState, reason: RollbackReason, now: datetime) -> RestoreState:
    """The way back of a restore applied in place: every folder put back from its safety backup (``replace.py``), or left
    empty when there was nothing to protect. ``RestoreApplyError`` when the safety backup cannot be put back: the start
    stops, and mixed data is never served."""
    state = _record(data_dir, state.model_copy(update={"status": "rolling_back", "reason": reason}))
    live = {entry.name: entry.mode for entry in state.swap if entry.live}
    try:
        replace.restore_from_safety_backup(data_dir, state.safety_backup, live)
    except replace.SafetyRestoreError as exc:
        logger.critical("The data could not be put back from the safety backup, and LibreFolio does not start on it", reason=reason, stage_id=state.stage_id, folder=state.safety_backup.folder if state.safety_backup else None, exc_info=exc)
        data_mark.mark_changed(data_dir)
        raise RestoreApplyError("The data could not be put back from the safety backup: the data directory is not whole") from exc
    data_mark.mark_changed(data_dir)
    restored = state.safety_backup is not None
    logger.error("Restore rolled back: the data of before is back", reason=reason, stage_id=state.stage_id, safety_backup_restored=restored)
    return _record(data_dir, state.model_copy(update={"status": "rolled_back", "finished_at": now, "safety_backup_restored": restored}))


def finish_pending_restore(data_dir: Path | None = None, *, boot: Boot | None = None, now: datetime | None = None) -> RestoreState | None:
    """The startup step ``restore-commit``: the first start on the restored data completed; end every session, keep the
    restore, remove the data of before. Then, and at every later start, remove what a finished restore leaves. One rolled
    back over a restore whose owner still has no account gives it back last (``_given_back``)."""
    data_dir = data_dir or get_data_dir()
    if not _state_present(data_dir, "restore-commit"):
        return None
    boot = boot or current_boot()
    with _apply_lock(data_dir):
        state = _state_at_start(data_dir, now)
        if state is None:
            return None
        if state.status == "applied" and state.boot != boot:
            logger.error("A restore applied by another start reaches this start's commit: it stops rather than serve uncommitted data", stage_id=state.stage_id)
            raise RestoreInUseError("The restore found here was applied by another start of LibreFolio")
        if state.status == "applied" and state.boot == boot:
            now = now or _now()
            kept, to_close = _owner_at_commit(data_dir, state)
            proved = state.owner_password_proved and to_close is not None and _proof_stands(database_path(data_dir), to_close)
            if state.owner_password_proved and not proved:
                logger.warning("The password proved for the owner's account no longer counts at the commit: the account is closed like any chosen owner's", stage_id=state.stage_id, user_id=state.owner_user_id)
            value, revoked = _close_the_way_in(data_dir, now, to_close, stage_id=state.stage_id, token_watermark=state.token_watermark, kept_owner_user_id=kept, before=state.session_version_before, password_proved=proved)
            # Its data replaced the other's: from here only its own owner counts.
            update = {"status": "committed", "finished_at": now, "session_version": value, "owner_owed": None, "owner_password_proved": proved}
            if state.owner_outcome == OWNER_OUTCOME_KEPT and kept is None:
                update["owner_outcome"] = None  # the account no longer fits the rule: treated as B5-1j, the first start gives the link
            state = state.model_copy(update=update)
            _write_state(data_dir, state)
            data_mark.mark_changed(data_dir)  # accounts and links were rewritten with sqlite3, which no listener sees
            if kept is None:
                logger.warning("Restore committed: every session ended, the backup's one-time links revoked", stage_id=state.stage_id, session_version=value, links_revoked=revoked)
            else:
                logger.warning("Restore committed: every session ended but the owner's, the backup's one-time links revoked", stage_id=state.stage_id, session_version=value, links_revoked=revoked)
        return _clear_ended(data_dir, state) if state.status in ("committed", "rolled_back") else state


def _clear_ended(data_dir: Path, state: RestoreState) -> RestoreState:
    """Remove what ``state``, a restore that ended, leaves behind, then give back the one it was confirmed over
    (``_given_back``): in this order, so that a start killed in between does both again."""
    for ended in (state, state.undone):
        if ended is not None:
            _remove_leftovers(data_dir, ended.stage_id, ended.safety_backup)
    if state.owner_owed is None:
        return state
    logger.warning("The restore undone was confirmed over one whose owner has no account yet: that one is the last restore again", stage_id=state.stage_id, given_back=state.owner_owed.stage_id)
    return _record(data_dir, _given_back(state))


def _owner_at_commit(data_dir: Path, state: RestoreState) -> tuple[int | None, int | None]:
    """``(kept, to_close)`` for the commit: the account whose password and sessions are kept (B5-1l), and the account
    the commit closes (B5-1, B5-1j). An outcome ``kept`` is checked again on the restored database, which is not served yet:
    the account must still be the one marked owner, an active administrator, with the owner's address; else it is closed
    like any chosen owner."""
    if state.owner_outcome != OWNER_OUTCOME_KEPT or state.owner_user_id is None:
        return None, state.owner_user_id
    if _kept_owner_valid(database_path(data_dir), state.owner_user_id):
        return state.owner_user_id, None
    logger.warning("The owner kept by a panel restore no longer fits the rule at the commit: it is treated as any chosen owner", stage_id=state.stage_id, user_id=state.owner_user_id)
    return None, state.owner_user_id


def _kept_owner_valid(database: Path, user_id: int) -> bool:
    """Whether the account is still, in the restored database, the one marked owner, an active administrator holding
    ``LIBREFOLIO_ADMIN_EMAIL`` (B5-1l). Read-only; ``False`` when the address is not set or the database cannot be read."""
    from backend.app.services.platform.instance_backup.owner import configured_owner_email  # noqa: PLC0415 — owner imports this module

    owner_email = configured_owner_email()
    if owner_email is None:
        return False
    try:
        with closing(sqlite3.connect(f"{database.resolve().as_uri()}?mode=ro", uri=True)) as conn:
            conn.execute("PRAGMA trusted_schema = OFF")
            if "is_instance_owner" not in {row[1] for row in conn.execute("PRAGMA table_info(users)")}:
                return False
            marked = [row[0] for row in conn.execute("SELECT id FROM users WHERE is_instance_owner = 1")]
            return marked == [user_id] and conn.execute("SELECT 1 FROM users WHERE id = ? AND is_active = 1 AND is_superuser = 1 AND lower(email) = lower(?)", (user_id, owner_email)).fetchone() is not None
    except sqlite3.Error:
        return False


def _proof_stands(database: Path, user_id: int) -> bool:
    """Whether the account, whose password was proved at the confirmation, still has one in the restored database and can
    really become the owner's: ``LIBREFOLIO_ADMIN_EMAIL`` is set and no other account holds it. Read-only; ``False`` when
    the database cannot be read."""
    from backend.app.services.accounts.auth_service import has_password  # noqa: PLC0415 — accounts import the platform services
    from backend.app.services.platform.instance_backup.owner import configured_owner_email  # noqa: PLC0415 — owner imports this module

    owner_email = configured_owner_email()
    if owner_email is None:
        return False
    try:
        with closing(sqlite3.connect(f"{database.resolve().as_uri()}?mode=ro", uri=True)) as conn:
            conn.execute("PRAGMA trusted_schema = OFF")
            row = conn.execute("SELECT hashed_password FROM users WHERE id = ?", (user_id,)).fetchone()
            return row is not None and has_password(str(row[0])) and not _held_by_another(conn, owner_email, user_id)
    except sqlite3.Error:
        return False


def _held_by_another(conn: sqlite3.Connection, address: str, user_id: int) -> bool:
    return conn.execute("SELECT 1 FROM users WHERE id != ? AND lower(email) = lower(?) LIMIT 1", (user_id, address)).fetchone() is not None


def _close_the_way_in(
    data_dir: Path,
    now: datetime,
    owner_user_id: int | None = None,
    *,
    stage_id: str | None = None,
    token_watermark: int | None = None,
    kept_owner_user_id: int | None = None,
    before: int | None = None,
    password_proved: bool = False,
) -> tuple[int, int]:
    """Close in the restored database every way in that was open before the restore, in one transaction; the session
    version given to every account, and how many one-time links were revoked.

    - Every account's session version becomes the restore time in milliseconds, or one past the largest value either
      database holds when the clock is behind it: every session token issued before, by either database, is refused
      (decision 40). A time, not a counter: a password change afterwards still adds one.
    - Every one-time link still live in the backup (not consumed, not revoked: invitation, password reset, email
      verification, admin setup) is revoked at the restore time, as ``token_service.revoke_tokens`` revokes one. Those
      are the links up to ``token_watermark``, the largest id the database held at the swap (B5-1d): a link with a
      greater id was issued by this start, before the commit, and stays (the setup link of the first administrator of
      data without an account). Without a watermark every live link is revoked.
    - Among the same links, those that vouch for an owner's address once opened (``instance_owner.owner_email_confirmed``)
      are deleted, of any account (the mark of the owner is cleared here, and the one recorded later may be another): the
      backup's author wrote them. They are the opened ones the host issued, and any opened one marked as emailed
      (``sent_at``), whoever made it.
    - The account the owner chose (a restore confirmed from the app of a managed instance, B5-1) is closed:
      ``_close_owner_account``, which with ``password_proved`` (``_proof_stands``) leaves it its password.
    - ``kept_owner_user_id`` (B5-1l, a restore from the hosting panel whose backup has one owner holding the owner's
      address): that account keeps its session version, its password, its owner flag and its opened links; every other
      account is as above.
    """
    unusable = _unusable_hash() if owner_user_id is not None else None
    owner_email = None
    if owner_user_id is not None:
        from backend.app.services.platform.instance_backup.owner import configured_owner_email  # noqa: PLC0415 — owner imports this module

        owner_email = configured_owner_email()
    restore_ms = int(now.timestamp() * 1000)
    # As SQLAlchemy stores a datetime in SQLite: UTC, without offset.
    revoked_at = now.astimezone(UTC).replace(tzinfo=None).isoformat(sep=" ", timespec="microseconds")
    database = database_path(data_dir)
    with closing(sqlite3.connect(f"{database.resolve().as_uri()}?mode=rw", uri=True, timeout=30)) as conn:
        conn.execute("PRAGMA trusted_schema = OFF")
        conn.execute("PRAGMA busy_timeout = 30000")
        restored = int(conn.execute("SELECT COALESCE(MAX(session_version), 0) FROM users").fetchone()[0])
        value = max(restore_ms, restored + 1, (before or 0) + 1)
        with conn:
            if kept_owner_user_id is None:
                conn.execute("UPDATE users SET session_version = ?", (value,))
            else:
                conn.execute("UPDATE users SET session_version = ? WHERE id != ?", (value, kept_owner_user_id))
            # An id that is not an integer is never one this start issued: it goes with the rest.
            came_with_the_backup = "(:watermark IS NULL OR NOT (typeof(id) = 'integer' AND id > :watermark))"
            values = {"watermark": token_watermark, "revoked_at": revoked_at, "kept": kept_owner_user_id}
            revoked = conn.execute(f"UPDATE account_tokens SET revoked_at = :revoked_at WHERE consumed_at IS NULL AND revoked_at IS NULL AND {came_with_the_backup}", values).rowcount
            conn.execute(
                f"DELETE FROM account_tokens WHERE purpose IN ('email_change', 'password_reset') AND (sent_at IS NOT NULL OR (created_by_user_id IS NULL AND email IS NOT NULL)) AND consumed_at IS NOT NULL AND user_id IS NOT :kept AND {came_with_the_backup}",
                values,
            )
            _clear_owner_flag(conn, keep=kept_owner_user_id)
            if owner_user_id is not None:
                _close_owner_account(conn, owner_user_id, unusable, owner_email, stage_id, password_proved=password_proved)
    if kept_owner_user_id is not None:
        logger.warning("Panel restore: the owner's password and sessions are kept", stage_id=stage_id, user_id=kept_owner_user_id)
    return value, revoked


def _unusable_hash() -> str:
    """The hash that no password produces, workstream A's (``auth_service.unusable_password_hash``): one home for it."""
    from backend.app.services.accounts import auth_service  # noqa: PLC0415 — accounts import the platform services

    return auth_service.unusable_password_hash()


def _clear_owner_flag(conn: sqlite3.Connection, keep: int | None = None) -> None:
    """Nobody is the instance's owner at the restore: the flag ``users.is_instance_owner`` (workstream A's migration) is
    written by whoever prepared the backup, so it is cleared on every account. The owner is then the account this restore
    assigns (``_close_owner_account``) or, without one, the one the first start derives from ``LIBREFOLIO_ADMIN_EMAIL``
    (A's owner sync): otherwise an owner-change link could go to the real owner's address for an account the backup's
    author flagged."""
    if "is_instance_owner" in {row[1] for row in conn.execute("PRAGMA table_info(users)")}:
        conn.execute("UPDATE users SET is_instance_owner = 0 WHERE is_instance_owner != 0 AND id IS NOT ?", (keep,))


def _close_owner_account(conn: sqlite3.Connection, user_id: int, unusable: str, owner_email: str | None, stage_id: str | None, *, password_proved: bool = False) -> None:
    """The account the owner chose, in the commit's transaction (B5-1): from the first request on the restored data,
    whoever prepared the backup cannot sign in as it. Its password becomes unusable; when the owner's address is set and
    no other account holds it, the account takes it and becomes an active administrator (and the instance's owner, where
    the column exists). The first start then sends the owner the link (``owner.assign_restored_owner``). Never violates
    the unique index on the address: checked first, in the same transaction. No address in a log line.

    Its links to a sign-in provider go, whatever happens to the password and to the address: they open an account as a
    password does, and whoever prepared the backup may have linked it to themselves. A database without them passes.

    ``password_proved``: the owner typed its password when they confirmed the restore, so it stays, provided the account
    really takes the owner's address."""
    if conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone() is None:
        logger.warning("The account the owner chose is not in the restored data: nothing to close", stage_id=stage_id, user_id=user_id)
        return
    if conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'user_identities'").fetchone() is not None:
        conn.execute("DELETE FROM user_identities WHERE user_id = ?", (user_id,))
    assigned = False
    if owner_email is not None:
        if _held_by_another(conn, owner_email, user_id):
            logger.warning("Another account of the restored data holds the owner's address: only the chosen account's password is closed", stage_id=stage_id, user_id=user_id)
        else:
            conn.execute("UPDATE users SET email = ?, is_superuser = 1, is_active = 1 WHERE id = ?", (owner_email, user_id))
            # The column of workstream A's migration: one owner per instance, the configured one (cleared on all before).
            if "is_instance_owner" in {row[1] for row in conn.execute("PRAGMA table_info(users)")}:
                conn.execute("UPDATE users SET is_instance_owner = 1 WHERE id = ?", (user_id,))
            assigned = True
    if password_proved and assigned:
        logger.warning("The account the owner chose keeps its password, proved when the restore was confirmed", stage_id=stage_id, user_id=user_id, assigned=assigned)
        return
    conn.execute("UPDATE users SET hashed_password = ? WHERE id = ?", (unusable, user_id))
    logger.warning("The account the owner chose is closed: its password unusable until the owner's link", stage_id=stage_id, user_id=user_id, assigned=assigned)


def _largest_token_id(database: Path) -> int | None:
    """The largest id of the one-time links of a database, read-only: 0 when it has none or no such table; ``None`` when it
    cannot be read or an id is not an integer (the commit then revokes every link)."""
    try:
        if not stat.S_ISREG(database.lstat().st_mode):
            return None
        with closing(sqlite3.connect(f"{database.resolve().as_uri()}?mode=ro", uri=True)) as conn:
            conn.execute("PRAGMA trusted_schema = OFF")
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'account_tokens'").fetchone() is None:
                return 0
            if conn.execute("SELECT 1 FROM account_tokens WHERE typeof(id) != 'integer' LIMIT 1").fetchone() is not None:
                return None
            return int(conn.execute("SELECT COALESCE(MAX(id), 0) FROM account_tokens").fetchone()[0])
    except (OSError, sqlite3.Error, TypeError, ValueError):
        return None


def _largest_session_version(database: Path) -> int:
    """The largest session version of a database, read-only; 0 when it cannot be read."""
    try:
        if not stat.S_ISREG(database.lstat().st_mode):
            return 0
        with closing(sqlite3.connect(f"{database.resolve().as_uri()}?mode=ro", uri=True)) as conn:
            conn.execute("PRAGMA trusted_schema = OFF")
            return int(conn.execute("SELECT COALESCE(MAX(session_version), 0) FROM users").fetchone()[0])
    except (OSError, sqlite3.Error, TypeError, ValueError):
        return 0
