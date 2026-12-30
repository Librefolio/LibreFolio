"""The owner of a managed instance after a restore from the app (B5-1): the account the owner chose gets their address.

On an instance a hosting provider runs (profile ``managed``), the owner is the person whose address is
``LIBREFOLIO_ADMIN_EMAIL``. A backup an administrator uploads may come from anywhere: in it the owner may be missing,
demoted, or hold a password someone else knows. So a restore confirmed from the app names the account of the backup
that becomes the owner's (``apply.confirm_restore``: mandatory in ``managed``), and the first start on the restored data
gives that account the owner's address, makes it a protected administrator, makes its password unusable, and sends the
owner a link to choose a new one: workstream A's ``assign_owner_and_send_reset``. Whoever prepared the backup cannot sign
in as the owner.

When the owner of now confirmed with the password of that account, checked on the copy, the account keeps it and no link
goes out: ``assign_owner_keeping_password``, everything else the same. Only this step calls it
(``apply.owner_keeps_password``).

A restore confirmed on the command line or by the hosting panel has nobody to ask (B5-1j): the confirmation picks the
account itself from the checked copy (``apply.pick_owner``: the account that holds the owner's address, else the one
active administrator the backup marks as its owner), and everything else is the same. The link goes to
``LIBREFOLIO_ADMIN_EMAIL``, never to an address of the backup. When nobody can be picked the restore goes on without an
owner (``owner_outcome`` ``none``) and the operator names one with ``./dev.py user reassign-owner <username>``: it also
records its account in the state of the restore (``assign_owner_by_hand``), whatever the restore still waited for.

When the account chosen is no longer in the database, ``backup pending --recover owner`` picks again, and only then: the
account that holds the owner's address (``apply.reset_owner_assignment``). When there is nobody to take,
``backup pending --recover new_owner`` creates the owner's account (``create_owner_by_command``). A start gives the account
the state names; it never picks nor creates one.

The step ``restore-owner`` runs right after ``restore-commit``; it never raises. What it did (``sent``, ``link_only``,
``password_kept``, or ``error:<CODE>``) is kept in the state of the restore (``owner_outcome``). A does the whole treatment
at every call and repeating it is harmless (it revokes the old link and sends a new one, or sends its notice again), so a
start that dies after the call and before the record simply calls again. ``link_only`` means that the email did not go: ``./dev.py user owner-link`` sends a new link. The
link is never kept here, logged, shown in the report or answered by the API: every administrator reads the report, the one
who prepared the backup included. A restore
confirmed by the hosting panel or on the command line names it through ``apply.pick_owner``.
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from backend.app.config import get_data_dir, get_settings
from backend.app.logging_config import get_logger

logger = get_logger(__name__)


def owner_choice_required() -> bool:
    """Whether a restore confirmed from the app must name the owner's account: on a managed instance only."""
    return get_settings().LIBREFOLIO_PROFILE == "managed"


def configured_owner_email() -> str | None:
    """The owner's address (``LIBREFOLIO_ADMIN_EMAIL``), or ``None`` when it is not set or cannot be read. Never raises:
    a value that cannot be used stops the server at its start already (F02)."""
    from backend.app.config.accounts import admin_bootstrap_config  # noqa: PLC0415 — config imports nothing of this

    try:
        config = admin_bootstrap_config()
    except Exception:  # noqa: BLE001 — a probe: an unusable value means no address here, the startup audit says why
        return None
    return config.email if config is not None else None


def no_owner_recorded(data_dir: Path) -> bool:
    """Whether this is a managed instance whose database records no owner now, read directly, for the command line.
    ``False`` elsewhere, and when the database cannot tell: not known is never said as «no owner». Never raises.

    Opened as the check of the stored currencies opens it: the last writes of a server that runs (WAL) are seen, and
    nothing is left beside the database."""
    from backend.app.services.platform.instance_backup.paths import database_path  # noqa: PLC0415
    from backend.app.services.platform.stored_currencies import _read_only  # noqa: PLC0415

    try:
        database = database_path(data_dir).resolve()
        if not owner_choice_required() or not database.is_file():
            return False
        with closing(_read_only(database)) as connection:
            return connection.execute("SELECT 1 FROM users WHERE is_instance_owner = 1 LIMIT 1").fetchone() is None
    except Exception as exc:  # noqa: BLE001 — a probe: a database that cannot be read says nothing of the owner
        logger.warning("Whether the instance has an owner cannot be told", error=type(exc).__name__)
        return False


def _asked_of_the_accounts(data_dir: Path, rule):
    """``rule`` (one of ``instance_owner``'s) on the accounts of the database now, the owner's address and username given
    after them. Read as ``no_owner_recorded`` reads it; ``None`` outside a managed instance, without the owner's address, and
    when the database cannot tell. Never raises."""
    from backend.app.services.accounts.instance_owner import AccountNames, wanted_owner  # noqa: PLC0415 — keeps the commands' start light
    from backend.app.services.platform.instance_backup.paths import database_path  # noqa: PLC0415
    from backend.app.services.platform.stored_currencies import _read_only  # noqa: PLC0415

    try:
        wanted = wanted_owner()
        database = database_path(data_dir).resolve()
        if wanted is None or not database.is_file():
            return None
        with closing(_read_only(database)) as connection:
            return rule([AccountNames(*row) for row in connection.execute("SELECT id, username, email FROM users ORDER BY id")], wanted.email, wanted.username)
    except Exception as exc:  # noqa: BLE001 — a probe: a database that cannot be read names nobody
        logger.warning("Who can become the owner cannot be told", error=type(exc).__name__)
        return None


def seat_of_the_owner(data_dir: Path, chosen_id: int | None):
    """Who can take the owner's place in the database now (``instance_owner.owner_seat``); ``None``: it cannot be told."""
    from backend.app.services.accounts.instance_owner import owner_seat  # noqa: PLC0415 — keeps the commands' start light

    return _asked_of_the_accounts(data_dir, lambda accounts, email, _username: owner_seat(accounts, chosen_id, email))


def refusal_now(data_dir: Path, state) -> str | None:
    """Why the owner has no account after the restore ``state``, its database read now (``apply.owner_refusal``)."""
    from backend.app.services.platform.instance_backup.apply import owner_refusal  # noqa: PLC0415 — apply imports this module

    return owner_refusal(state, without_owner=state is not None and state.status == "committed" and no_owner_recorded(data_dir))


def owner_to_create(data_dir: Path, state):
    """The account ``backup pending --recover new_owner`` would create now (``instance_owner.new_owner``), or ``None``: the
    owner has an account or may get one from ``--recover owner``, somebody can be taken or holds the address, or it cannot be
    told. What ``choices`` offers and what the command does both come from here. Never raises."""
    if refusal_now(data_dir, state) not in ("user_not_found", "no_account"):
        return None
    from backend.app.services.accounts.instance_owner import new_owner  # noqa: PLC0415 — keeps the commands' start light

    return _asked_of_the_accounts(data_dir, lambda accounts, email, username: new_owner(accounts, state.owner_user_id, email, username))


#: A's call is tried this many times when the database is locked by another writer (the other workers of the start, a
#: backup running), with this pause between two tries; any other failure is not retried. Repeating the call is harmless.
_ATTEMPTS = 4
_RETRY_PAUSE_SECONDS = 1.0
#: How long a connection waits for a lock before SQLite gives up, in seconds (the busy timeout).
_BUSY_TIMEOUT_SECONDS = 30


#: Held by the worker that gives the owner their account: the others of the same start leave it to that one.
OWNER_LOCK_FILE = "owner.lock"


def _take_owner_lock(data_dir: Path) -> int | None:
    """The exclusive lock of the owner's assignment, not waited for: its descriptor, or ``None`` when another worker
    holds it (or the lock cannot be had at all: that worker, or the next start, does it)."""
    import fcntl  # noqa: PLC0415 — POSIX; the managed profile runs on Linux

    from backend.app.services.platform.instance_backup.paths import restore_dir  # noqa: PLC0415

    fd = os.open(restore_dir(data_dir) / OWNER_LOCK_FILE, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        return None
    return fd


@contextlib.contextmanager
def held_owner_lock(data_dir: Path):
    """The owner's lock for a block, not waited for: yields whether this process holds it. Taken before the apply lock,
    as the startup step does."""
    fd = _take_owner_lock(data_dir)
    try:
        yield fd is not None
    finally:
        if fd is not None:
            with contextlib.suppress(OSError):
                os.close(fd)


def _assign_owner():
    """Workstream A's ``assign_owner_and_send_reset`` and its ``OwnerAssignmentError``, looked up at each call."""
    from backend.app.services.accounts.instance_owner import OwnerAssignmentError, assign_owner_and_send_reset  # noqa: PLC0415

    return assign_owner_and_send_reset, OwnerAssignmentError


def _assign_owner_keeping_password():
    """Its sister for an account whose password was proved, looked up at each call; its refusals are the same."""
    from backend.app.services.accounts.instance_owner import assign_owner_keeping_password  # noqa: PLC0415

    return assign_owner_keeping_password


async def assign_restored_owner(data_dir: Path | None = None):
    """The startup step ``restore-owner``: give the owner the account they chose, once the restore is committed.

    Nothing (``None``) unless the restore is committed, was confirmed from the app with an owner named, and has no
    recorded outcome yet. Otherwise the recorded state. Never raises: a failure is logged, and a failure that is not
    A's own refusal leaves the call for the next start.
    """
    from backend.app.services.platform.instance_backup.apply import owner_pending  # noqa: PLC0415

    data_dir = data_dir or get_data_dir()
    try:
        pending = await asyncio.to_thread(owner_pending, data_dir)
    except Exception as exc:  # noqa: BLE001 — a startup step after restore-commit never stops the start
        logger.error("The owner of the restored data could not be looked up", error=type(exc).__name__)
        return None
    if pending is None:
        return None
    try:
        lock = await asyncio.to_thread(_take_owner_lock, data_dir)
    except OSError as exc:
        logger.error("The owner of the restored data cannot be set now: the next start tries again", error=type(exc).__name__)
        return None
    if lock is None:
        return None  # another worker of this start gives it
    try:
        return await _assign_locked(data_dir)
    finally:
        with contextlib.suppress(OSError):
            os.close(lock)


def _is_lock_error(exc: BaseException) -> bool:
    """Whether ``exc`` is SQLite saying the database or a table is locked or busy: the one failure that is waited out."""
    cause = getattr(exc, "orig", None) or exc
    return isinstance(cause, sqlite3.OperationalError) and any(word in str(cause).lower() for word in ("locked", "busy"))


async def _assign_with_retries(assign, engine, user_id: int | None):
    """A's call on a fresh session, tried again (a few times, after a pause) while the database is locked."""
    from sqlalchemy.ext.asyncio import AsyncSession  # noqa: PLC0415

    for attempt in range(1, _ATTEMPTS + 1):
        try:
            async with AsyncSession(engine, expire_on_commit=False) as session:
                return await assign(session, user_id)
        except Exception as exc:  # noqa: BLE001 — only a lock error is waited out; the rest is re-raised unchanged
            if not _is_lock_error(exc) or attempt == _ATTEMPTS:
                raise
            logger.warning("The database is locked: the owner's assignment is tried again", attempt=attempt, attempts=_ATTEMPTS)
            await asyncio.sleep(_RETRY_PAUSE_SECONDS)
    raise AssertionError("unreachable")  # pragma: no cover — the loop returns or raises


def _own_engine(data_dir: Path):
    """An engine of its own on the data directory's database, which waits for another writer: the caller disposes of it."""
    from sqlalchemy.ext.asyncio import create_async_engine  # noqa: PLC0415
    from sqlalchemy.pool import NullPool  # noqa: PLC0415

    from backend.app.services.platform.instance_backup.paths import database_path  # noqa: PLC0415

    return create_async_engine(f"sqlite+aiosqlite:///{database_path(data_dir)}", poolclass=NullPool, connect_args={"timeout": _BUSY_TIMEOUT_SECONDS})


async def _assign_locked(data_dir: Path):
    """``assign_restored_owner`` once its lock is held: the pending owner read again, A called, its outcome recorded."""
    from backend.app.services.platform.instance_backup.apply import owner_keeps_password, owner_pending, record_owner_outcome  # noqa: PLC0415

    pending = await asyncio.to_thread(owner_pending, data_dir)
    if pending is None:
        return None
    stage_id, user_id = pending
    try:
        assign, refusal = _assign_owner()
        if await asyncio.to_thread(owner_keeps_password, data_dir, stage_id):
            assign = _assign_owner_keeping_password()
    except ImportError as exc:
        logger.error("The owner of the restored data cannot be set: this LibreFolio lacks the function", stage_id=stage_id, error=type(exc).__name__)
        return None
    engine = _own_engine(data_dir)
    try:
        result = await _assign_with_retries(assign, engine, user_id)
    except refusal as exc:
        outcome = f"error:{getattr(exc, 'code', 'UNKNOWN')}"
        logger.error("The owner of the restored data could not be set", stage_id=stage_id, user_id=user_id, code=getattr(exc, "code", None))
    except Exception as exc:  # noqa: BLE001 — the next start calls again; the start goes on
        logger.error("The owner of the restored data could not be set: the next start tries again", stage_id=stage_id, user_id=user_id, error=type(exc).__name__)
        return None
    else:
        outcome = str(getattr(result.outcome, "value", result.outcome))
        logger.warning("The owner of the restored data is set", stage_id=stage_id, user_id=user_id, outcome=outcome)
    finally:
        await engine.dispose()
    try:
        return await asyncio.to_thread(record_owner_outcome, data_dir, stage_id, outcome)
    except Exception as exc:  # noqa: BLE001 — not recorded: the next start calls again, which is harmless
        logger.error("The outcome of the owner could not be recorded: the next start tries again", stage_id=stage_id, error=type(exc).__name__)
        return None


# =============================================================================
# An owner named by the operator (``user reassign-owner``), or created (``backup pending --recover new_owner``)
# =============================================================================


class SecondRestoreHalfWayError(RuntimeError):
    """The owner cannot be named by hand: a restore confirmed over the one that still waits for its owner is past its
    confirmation, and only a start of the server ends it."""


class RestoreNotWritableError(RuntimeError):
    """The owner cannot be named by hand: the restore that waits for one cannot be written, and the text says why."""


@dataclass(frozen=True)
class AssignmentByHand:
    """What naming the owner by hand did. ``result`` is A's; ``reopens``: a restore waited for its owner and kept the
    instance closed, which serves again from its next start; ``not_recorded``: why the restore still waits, when its
    state could not be written."""

    result: Any
    reopens: bool = False
    not_recorded: str | None = None


async def assign_owner_by_hand(session, user_id: int, data_dir: Path | None = None) -> AssignmentByHand:
    """Make ``user_id`` the owner's account (A's ``assign_owner_and_send_reset``) and, when the last restore still waits for
    its owner, record it there: otherwise the instance would stay closed, or its next start would give the owner another
    account.

    A's ``OwnerAssignmentError`` as it is, with nothing changed. ``RestoreInUseError``, nothing changed either, while a start
    or another command sets the owner; ``RestoreNotWritableError``, the same, when the restore's folder keeps it out. The
    account is given before it is recorded: a command that dies between the two leaves the restore waiting, and run again it
    finishes.

    While another restore, confirmed over the one that still waits for its owner, has not ended, the data of now may be
    replaced, or a start may give the instance to somebody else once that one is cancelled: ``RestoreAlreadyPendingError``
    while it can be cancelled, ``SecondRestoreHalfWayError`` after, nothing changed."""
    from backend.app.services.platform.instance_backup.apply import (  # noqa: PLC0415
        RestoreAlreadyPendingError,
        RestoreInUseError,
        RestoreStateUnreadableError,
        record_owner_by_hand,
        restore_owing_owner,
    )
    from backend.app.services.platform.instance_backup.paths import BackupPathError  # noqa: PLC0415

    data_dir = data_dir or get_data_dir()
    assign, _refusal = _assign_owner()
    restore = restore_owing_owner(data_dir)
    if restore is None:
        return AssignmentByHand(await assign(session, user_id))
    if restore.owner_owed is not None:
        if restore.status == "pending":
            raise RestoreAlreadyPendingError("another restore waits for the next start")
        raise SecondRestoreHalfWayError("another restore has not ended yet")
    stage_id = restore.stage_id
    try:
        lock = _take_owner_lock(data_dir)
    except OSError as exc:
        raise RestoreNotWritableError(f"the last restore waits for its owner and cannot be written ({exc.strerror or type(exc).__name__})") from exc
    if lock is None:
        raise RestoreInUseError("the owner's account is being set by another process")
    try:
        result = await assign(session, user_id)
        try:
            reopens = record_owner_by_hand(data_dir, stage_id, user_id, str(getattr(result.outcome, "value", result.outcome)))
        except (OSError, BackupPathError, RestoreStateUnreadableError) as exc:
            logger.error("The owner set by hand could not be recorded in the restore", stage_id=stage_id, user_id=user_id, error=type(exc).__name__)
            return AssignmentByHand(result, not_recorded=getattr(exc, "strerror", None) or type(exc).__name__)
        return AssignmentByHand(result, reopens=reopens)
    finally:
        with contextlib.suppress(OSError):
            os.close(lock)


class NewOwnerNotOfferedError(RuntimeError):
    """No account is to be created for the owner now (``owner_to_create``); nothing changed."""


async def create_owner_by_command(data_dir: Path | None = None) -> AssignmentByHand:
    """``backup pending --recover new_owner``: create the owner's account (``instance_owner.create_owner_and_send_reset``) and
    record it in the restore, which is then closed. Only that command calls it, never a start or a route.

    Whether there is one to create is asked again once the lock is held: ``NewOwnerNotOfferedError`` when there is not,
    ``RestoreInUseError`` while a start or another command sets the owner, A's ``OwnerAssignmentError`` when somebody took the
    address at the last moment; nothing changed in the three cases. The account is there before it is recorded: a closed
    instance whose state could not be written says so (``not_recorded``), and ``--recover owner`` finishes on that account;
    an open one waits for nothing, so there it is only logged."""
    from backend.app.services.accounts.instance_owner import create_owner_and_send_reset  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.apply import RestoreInUseError, RestoreStateUnreadableError, owner_assignment_problem, read_restore, record_owner_by_hand  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.paths import BackupPathError  # noqa: PLC0415

    data_dir = data_dir or get_data_dir()
    with held_owner_lock(data_dir) as held:
        if not held:
            raise RestoreInUseError("the owner's account is being set by another process")
        state = read_restore(data_dir)
        if state is None or owner_to_create(data_dir, state) is None:
            raise NewOwnerNotOfferedError("no account is to be created for the owner now")
        engine = _own_engine(data_dir)
        try:
            result = await _assign_with_retries(create_owner_and_send_reset, engine, state.owner_user_id)
        except Exception as exc:
            logger.error("The owner's account could not be created: nothing changed", stage_id=state.stage_id, code=getattr(exc, "code", None), error=type(exc).__name__)
            raise
        finally:
            await engine.dispose()
        try:
            return AssignmentByHand(result, reopens=record_owner_by_hand(data_dir, state.stage_id, result.user_id, result.outcome.value, settled_too=True))
        except (OSError, BackupPathError, RestoreStateUnreadableError) as exc:
            logger.error("The owner created could not be recorded in the restore", stage_id=state.stage_id, user_id=result.user_id, error=type(exc).__name__)
            closed = owner_assignment_problem(data_dir) is not None
            return AssignmentByHand(result, not_recorded=(getattr(exc, "strerror", None) or type(exc).__name__) if closed else None)
