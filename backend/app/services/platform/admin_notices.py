"""The things an administrator should look at, beside the security checks (lot CF-7d).

Settings shows them as dots and numbers only: on a tab, on a section of its menu and on the row to look at. So a notice
carries no text: which one it is, where it belongs and how serious it is. Each source is on its own: one that cannot
be read gives no notice, and the others stay.

A notice goes off for an administrator once they opened the place that shows it (lot CF-7e). Each one names its
occurrence, ``event``; what an account saw is kept on it (``users.seen_admin_notices``), so it holds across devices, and
the next occurrence is on again. A value that cannot be read leaves every notice on.
"""

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from sqlalchemy import select, update
from sqlmodel.ext.asyncio.session import AsyncSession

from backend.app.config import get_data_dir
from backend.app.db.models import User
from backend.app.logging_config import get_logger
from backend.app.services.platform.backup_reminder import read_reminder
from backend.app.services.platform.instance_backup.apply import read_restore
from backend.app.services.platform.scheduler.state import JobState, SchedulerState, load_state
from backend.app.services.platform.storage_limit import BYTES_PER_MB
from backend.app.services.platform.storage_usage import measure_storage, read_limit

logger = get_logger(__name__)

#: ``users`` as a table: the column of what an account saw is not mapped on ``User`` (db/models/users.py says why).
_USERS = User.__table__  # type: ignore[attr-defined]

#: A scheduler job is a notice from this many runs in a row that raised.
SCHEDULER_FAILURES_IN_A_ROW = 3
#: The space is a notice above this share of the limit.
STORAGE_NEAR_LIMIT_PERCENT = 90

NoticeId = Literal["scheduler.current_price", "scheduler.history_sync", "scheduler.profile_read", "storage.near_limit", "backup.restore_rolled_back", "backup.stale"]


@dataclass(frozen=True)
class AdminNotice:
    notice_id: NoticeId
    tab: Literal["admin", "backup"]
    section: Literal["sync", "memory"] | None = None
    severity: Literal["warning", "error"] = "warning"
    #: Which occurrence this is: the same while it lasts, another one for the next.
    event: str = field(kw_only=True)


@dataclass(frozen=True)
class NoticeReading:
    notices: list[AdminNotice]
    #: Notices whose source was read and found back to normal, and whose next occurrence has the same ``event``: what was
    #: seen of them is forgotten, for every account.
    rearmed: tuple[NoticeId, ...] = ()


def scheduler_notices(state: SchedulerState, *, enabled: bool) -> list[AdminNotice]:
    """One notice per job that keeps failing. A switched-off scheduler has none: its counts can no longer go back to zero."""
    if not enabled:
        return []
    jobs: tuple[tuple[NoticeId, JobState], ...] = (
        ("scheduler.current_price", state.current_price),
        ("scheduler.history_sync", state.history_sync),
        ("scheduler.profile_read", state.profile_read),
    )
    # A run that raises leaves last_run_at alone and a run that ends moves it: it names the streak.
    return [AdminNotice(notice_id, "admin", "sync", event=job.last_run_at or "never") for notice_id, job in jobs if job.consecutive_failures >= SCHEDULER_FAILURES_IN_A_ROW]


def storage_notices(data_dir: Path, limit_mb: int | None) -> list[AdminNotice]:
    """The space above its share of the limit. Without a limit the data directory is not walked at all."""
    if not limit_mb:
        return []
    used = measure_storage(data_dir).data_bytes
    # The space has no date: one event, forgotten once it is read back under the share (NoticeReading.rearmed).
    return [AdminNotice("storage.near_limit", "admin", "memory", event="over")] if used * 100 > limit_mb * BYTES_PER_MB * STORAGE_NEAR_LIMIT_PERCENT else []


def restore_notices(data_dir: Path) -> list[AdminNotice]:
    """The last restore was rolled back. The one place that says when this notice is on (the Restore card shows the same)."""
    state = read_restore(data_dir)
    state = state.latest if state is not None else None
    if state is None or state.status != "rolled_back":
        return []
    return [AdminNotice("backup.restore_rolled_back", "backup", event=state.finished_at.isoformat() if state.finished_at else state.stage_id)]


def backup_notices(data_dir: Path) -> list[AdminNotice]:
    """More than a month without a backup (services/platform/backup_reminder.py says when, and names each month)."""
    due = read_reminder(data_dir)
    if due is None or not due.overdue:
        return []
    return [AdminNotice("backup.stale", "backup", event=due.event)]


def read_admin_notices(*, scheduler_enabled: bool) -> NoticeReading:
    """Every notice, in the order of the sources. Reads files, and the limit from the database: run it off the event loop."""
    data_dir = get_data_dir()
    sources: tuple[tuple[str, Callable[[], list[AdminNotice]]], ...] = (
        ("scheduler", lambda: scheduler_notices(load_state(), enabled=scheduler_enabled)),
        ("storage", lambda: storage_notices(data_dir, read_limit()[0])),
        ("restore", lambda: restore_notices(data_dir)),
        ("backup", lambda: backup_notices(data_dir)),
    )
    notices: list[AdminNotice] = []
    rearmed: tuple[NoticeId, ...] = ()
    for source, read in sources:
        try:
            found = read()
        except Exception as exc:  # noqa: BLE001 — isolation boundary: a notice is a hint, and no source may cost the security checks
            logger.warning("The administrator's notices of one source could not be read", source=source, exc_info=exc)
            continue
        notices.extend(found)
        if source == "storage" and not found:
            rearmed = ("storage.near_limit",)
    return NoticeReading(notices, rearmed)


def _seen(stored: str | None) -> dict[str, str]:
    """What the stored value says was seen; nothing when it cannot be read."""
    try:
        value = json.loads(stored) if stored else {}
    except ValueError:
        return {}
    return {key: event for key, event in value.items() if isinstance(event, str)} if isinstance(value, dict) else {}


def unseen(notices: list[AdminNotice], stored: str | None) -> list[AdminNotice]:
    seen = _seen(stored)
    return [notice for notice in notices if seen.get(notice.notice_id) != notice.event]


def with_seen(stored: str | None, seen: Mapping[str, str]) -> str:
    return json.dumps({**_seen(stored), **seen})


def without_seen(stored: str | None, notice_ids: tuple[str, ...]) -> str | None:
    """The value without these notices, or ``None`` when it holds none of them: nothing to write."""
    seen = _seen(stored)
    kept = {key: event for key, event in seen.items() if key not in notice_ids}
    return json.dumps(kept) if len(kept) != len(seen) else None


async def _stored(session: AsyncSession, user_id: int) -> str | None:
    return (await session.execute(select(_USERS.c.seen_admin_notices).where(_USERS.c.id == user_id))).scalar_one_or_none()


async def _store(session: AsyncSession, user_id: int, value: str) -> None:
    # This column alone: the «data changed» mark ignores it (services/platform/data_mark.py).
    await session.execute(update(_USERS).where(_USERS.c.id == user_id).values(seen_admin_notices=value))


async def _forget(session: AsyncSession, notice_ids: tuple[str, ...]) -> None:
    rows = (await session.execute(select(_USERS.c.id, _USERS.c.seen_admin_notices).where(_USERS.c.seen_admin_notices.is_not(None)))).all()
    changed = [(user_id, value) for user_id, stored in rows if (value := without_seen(stored, notice_ids)) is not None]
    for user_id, value in changed:
        await _store(session, user_id, value)
    if changed:
        await session.commit()


async def unseen_by(session: AsyncSession, user_id: int, reading: NoticeReading) -> list[AdminNotice]:
    """The notices of a reading that this account has not seen, after forgetting what was seen of the rearmed ones."""
    if reading.rearmed:
        try:
            await _forget(session, reading.rearmed)
        except Exception as exc:  # noqa: BLE001 — isolation boundary: what stays seen is forgotten at a later reading; the checks are answered
            logger.warning("The seen notices could not be forgotten", notices=list(reading.rearmed), exc_info=exc)
            await session.rollback()
    return unseen(reading.notices, await _stored(session, user_id))


async def mark_seen(session: AsyncSession, user_id: int, seen: Mapping[str, str]) -> None:
    """This account saw these occurrences: they stay off for it."""
    await _store(session, user_id, with_seen(await _stored(session, user_id), seen))
    await session.commit()
