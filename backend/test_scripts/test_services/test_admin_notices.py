"""The things an administrator should look at beside the security checks (lot CF-7d): ``services/platform/admin_notices.py``.

Settings shows them as dots and numbers only: on the tab, on the section of its menu and on the row to look at. Each
notice says where it belongs (``tab``, ``section``) and how serious it is; nothing else is sent.

(a) The scheduler: one notice per job (``current_price``, ``history_sync``, ``profile_read``) whose last three runs or more
    all raised (``consecutive_failures``). Two in a row is not a notice. With the scheduler switched off there is none: the
    jobs do not run, so the count could never go back to zero.
(b) The space: one notice when a limit is set and the data directory takes more than 90 % of it. Without a limit the data
    directory is not measured at all (walking it costs).
(c) The restore: one notice while the last restore ended rolled back.
(d) ``read_admin_notices``: the sources together, in this order; a source that fails gives no notice and the others stay.
(e) The route ``GET /security/checks`` answers them beside the checks, with the scheduler's switch read from the settings.

Lot CF-7e: a notice goes off for an administrator once they opened the place that shows it.

(f) Each notice names its occurrence (``event``): the same while the failure streak, the rolled-back restore or the space
    above its share last, another one for the next.
(g) What an administrator saw is stored on their account (``users.seen_admin_notices``). Another administrator keeps
    theirs; a value that cannot be read leaves every notice on. Storing it does not move the «data changed» mark.
(h) The space has no date: when it is read back under its share, what anyone saw of it is forgotten.
(i) ``POST /security/notices/seen``, administrators only, and the checks answer what the asking administrator has not seen.

The monthly reminder to back up (lot L7): ``services/platform/backup_reminder.py``.

(j) Overdue is more than 30 days since the last sound backup, or since the count started while there is none; each
    further 30 days is another event, so the dot comes back every month. A date that cannot be read says nothing.

How: the state of each source replaced in the module, or given to the pure functions; accounts in a private database
under ``tmp_path``. Isolation: pure. No lane database, no server, no network.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import get_args

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import create_engine, select, update
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession

from backend.app.api.v1 import security as security_api
from backend.app.api.v1.auth import get_current_user
from backend.app.db.models import User
from backend.app.db.session import get_session_generator
from backend.app.schemas.security import NoticeIdRead
from backend.app.services.platform import admin_notices, backup_reminder, data_mark
from backend.app.services.platform.instance_backup import last_backup
from backend.app.services.platform.scheduler.state import JobState, SchedulerState

JOBS = ("current_price", "history_sync", "profile_read")
MB = 1024 * 1024
ENDED = datetime(2026, 12, 1, 8, 30, tzinfo=UTC)
ENDED_AGAIN = datetime(2026, 12, 2, 9, 45, tzinfo=UTC)


def _places(notices: list[admin_notices.AdminNotice]) -> list[tuple[str, str, str | None, str]]:
    return [(notice.notice_id, notice.tab, notice.section, notice.severity) for notice in notices]


def _state(**failures: int) -> SchedulerState:
    return SchedulerState(**{job: JobState(consecutive_failures=count) for job, count in failures.items()})


def _restore(status: str, finished_at: datetime | None = ENDED) -> SimpleNamespace:
    state = SimpleNamespace(status=status, finished_at=finished_at, stage_id="stage-1")
    state.latest = state  # none was undone over it
    return state


def _ids(notices: list[admin_notices.AdminNotice]) -> list[str]:
    return [notice.notice_id for notice in notices]


@pytest.mark.parametrize("job", JOBS)
def test_a_job_that_failed_three_times_in_a_row_is_a_notice(job: str) -> None:
    assert _places(admin_notices.scheduler_notices(_state(**{job: 3}), enabled=True)) == [(f"scheduler.{job}", "admin", "sync", "warning")]


def test_each_failing_job_has_its_own_notice() -> None:
    notices = admin_notices.scheduler_notices(_state(current_price=5, history_sync=2, profile_read=3), enabled=True)

    assert [notice.notice_id for notice in notices] == ["scheduler.current_price", "scheduler.profile_read"]


def test_two_failures_in_a_row_are_not_a_notice() -> None:
    assert admin_notices.scheduler_notices(_state(current_price=2, history_sync=1), enabled=True) == []


def test_a_switched_off_scheduler_has_no_notice() -> None:
    assert admin_notices.scheduler_notices(_state(current_price=9, history_sync=9, profile_read=9), enabled=False) == []


@pytest.mark.parametrize(("used_bytes", "expected"), [(90 * MB, []), (90 * MB + 1, ["storage.near_limit"]), (130 * MB, ["storage.near_limit"])])
def test_the_space_is_a_notice_above_ninety_per_cent_of_the_limit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, used_bytes: int, expected: list[str]) -> None:
    monkeypatch.setattr(admin_notices, "measure_storage", lambda data_dir: SimpleNamespace(data_bytes=used_bytes))

    notices = admin_notices.storage_notices(tmp_path, 100)

    assert [notice.notice_id for notice in notices] == expected
    assert all((notice.tab, notice.section, notice.severity) == ("admin", "memory", "warning") for notice in notices)


def test_without_a_limit_the_data_directory_is_not_measured(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def never(data_dir: Path) -> None:
        raise AssertionError("measured without a limit")

    monkeypatch.setattr(admin_notices, "measure_storage", never)

    assert admin_notices.storage_notices(tmp_path, None) == []


@pytest.mark.parametrize(("status", "expected"), [("rolled_back", ["backup.restore_rolled_back"]), ("committed", []), ("pending", []), (None, [])])
def test_a_rolled_back_restore_is_a_notice(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, status: str | None, expected: list[str]) -> None:
    monkeypatch.setattr(admin_notices, "read_restore", lambda data_dir: None if status is None else _restore(status))

    notices = admin_notices.restore_notices(tmp_path)

    assert [notice.notice_id for notice in notices] == expected
    assert all((notice.tab, notice.section, notice.severity) == ("backup", None, "warning") for notice in notices)


def _all_three(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(admin_notices, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(admin_notices, "load_state", lambda: _state(history_sync=3))
    monkeypatch.setattr(admin_notices, "read_limit", lambda: (100, False))
    monkeypatch.setattr(admin_notices, "measure_storage", lambda data_dir: SimpleNamespace(data_bytes=95 * MB))
    monkeypatch.setattr(admin_notices, "read_restore", lambda data_dir: _restore("rolled_back"))


def test_the_sources_answer_together(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _all_three(monkeypatch, tmp_path)

    notices = admin_notices.read_admin_notices(scheduler_enabled=True).notices

    assert [notice.notice_id for notice in notices] == ["scheduler.history_sync", "storage.near_limit", "backup.restore_rolled_back"]


@pytest.mark.parametrize(("source", "left"), [("load_state", ["storage.near_limit", "backup.restore_rolled_back"]), ("measure_storage", ["scheduler.history_sync", "backup.restore_rolled_back"]), ("read_restore", ["scheduler.history_sync", "storage.near_limit"])])
def test_a_source_that_fails_leaves_the_others(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, source: str, left: list[str]) -> None:
    def broken(*args: object) -> None:
        raise OSError("cannot be read")

    _all_three(monkeypatch, tmp_path)
    monkeypatch.setattr(admin_notices, source, broken)

    assert _ids(admin_notices.read_admin_notices(scheduler_enabled=True).notices) == left


# ------------------------------------------------------------------------------------------- L7, the backup reminder

PERIOD = timedelta(days=30)
SECOND = timedelta(seconds=1)


@pytest.mark.parametrize(("late", "overdue", "periods"), [(timedelta(0), False, None), (PERIOD, False, None), (PERIOD + SECOND, True, 1), (2 * PERIOD, True, 1), (2 * PERIOD + SECOND, True, 2)])
@pytest.mark.parametrize("backed_up", [True, False])
def test_overdue_is_more_than_thirty_days_and_each_further_thirty_another_event(late: timedelta, overdue: bool, periods: int | None, backed_up: bool) -> None:
    # With a backup, the count starts from it, however long ago the instance started counting.
    last = last_backup.LastBackup(counting_since=ENDED - timedelta(days=400) if backed_up else ENDED, sound_at=ENDED if backed_up else None)

    due = backup_reminder.reminder(last, ENDED + late)

    assert due.overdue is overdue
    assert due.last_backup_at == (ENDED if backed_up else None)
    assert due.days_ago == (late.days if backed_up else None)
    if overdue:
        assert due.event == f"{ENDED.isoformat()}:{periods}"


def test_a_clock_behind_the_last_backup_is_no_reminder_and_no_negative_age() -> None:
    due = backup_reminder.reminder(last_backup.LastBackup(counting_since=ENDED, sound_at=ENDED), ENDED - timedelta(days=2))

    assert (due.overdue, due.days_ago) == (False, 0)


def _backed_up(data_dir: Path, days_ago: float) -> datetime:
    """A sound backup completed ``days_ago`` days before now, written as a finished backup writes it."""
    finished = datetime.now(UTC) - timedelta(days=days_ago)
    with last_backup.recorded(data_dir, "ui", finished, []):
        pass
    return finished


def test_the_real_clock_reads_the_file_a_backup_writes(tmp_path: Path) -> None:
    last_backup.start_counting(tmp_path)
    started = backup_reminder.read_reminder(tmp_path)
    finished = _backed_up(tmp_path, 40.5)
    old = backup_reminder.read_reminder(tmp_path)

    assert (started.overdue, started.last_backup_at, started.days_ago) == (False, None, None)
    assert (old.overdue, old.last_backup_at, old.days_ago) == (True, finished, 40)


@pytest.mark.parametrize("content", [None, "not json"])
def test_a_date_that_cannot_be_read_says_nothing(tmp_path: Path, content: str | None) -> None:
    if content is not None:
        last_backup.last_backup_path(tmp_path).parent.mkdir()
        last_backup.last_backup_path(tmp_path).write_text(content)

    assert backup_reminder.read_reminder(tmp_path) is None
    assert admin_notices.backup_notices(tmp_path) == []


def test_an_overdue_backup_is_a_notice_of_the_backup_tab_until_the_next_one(tmp_path: Path) -> None:
    finished = _backed_up(tmp_path, 31)

    notices = admin_notices.backup_notices(tmp_path)

    assert _places(notices) == [("backup.stale", "backup", None, "warning")]
    assert notices[0].event == f"{finished.isoformat()}:1"
    assert len(notices[0].event) <= 64, "the route that stores what was seen takes 64 characters"
    _backed_up(tmp_path, 0)
    assert admin_notices.backup_notices(tmp_path) == []


def test_a_restore_that_removed_every_backup_is_a_notice_at_once(tmp_path: Path) -> None:
    _backed_up(tmp_path, 2)
    assert admin_notices.backup_notices(tmp_path) == []

    last_backup.removed_by_restore(tmp_path, datetime.now(UTC))

    notices = admin_notices.backup_notices(tmp_path)
    assert _places(notices) == [("backup.stale", "backup", None, "warning")]
    assert len(notices[0].event) <= 64, "the route that stores what was seen takes 64 characters"
    _backed_up(tmp_path, 0)
    assert admin_notices.backup_notices(tmp_path) == []


def test_the_reminder_is_the_last_source(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _all_three(monkeypatch, tmp_path)
    _backed_up(tmp_path, 31)

    assert _ids(admin_notices.read_admin_notices(scheduler_enabled=True).notices) == ["scheduler.history_sync", "storage.near_limit", "backup.restore_rolled_back", "backup.stale"]


def test_the_contract_names_every_notice() -> None:
    assert set(get_args(NoticeIdRead)) == set(get_args(admin_notices.NoticeId))


# --------------------------------------------------------------------------------------------------------------- CF-7e


@pytest.mark.parametrize("job", JOBS)
def test_a_failure_streak_keeps_its_event_and_the_next_one_has_another(job: str) -> None:
    def event(failures: int, last_run_at: str | None) -> str:
        state = SchedulerState(**{job: JobState(consecutive_failures=failures, last_run_at=last_run_at)})
        (notice,) = admin_notices.scheduler_notices(state, enabled=True)
        return notice.event

    # A run that raises leaves last_run_at alone; a run that ends moves it and clears the count.
    assert event(3, "2026-12-01T08:00:00+00:00") == event(9, "2026-12-01T08:00:00+00:00")
    assert event(3, "2026-12-01T08:00:00+00:00") != event(3, "2026-12-02T08:00:00+00:00")
    assert event(3, None) and event(3, None) != event(3, "2026-12-01T08:00:00+00:00")


def test_each_rolled_back_restore_is_its_own_event(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def event(finished_at: datetime | None) -> str:
        monkeypatch.setattr(admin_notices, "read_restore", lambda data_dir: _restore("rolled_back", finished_at))
        (notice,) = admin_notices.restore_notices(tmp_path)
        return notice.event

    assert event(ENDED) == event(ENDED) != event(ENDED_AGAIN)
    assert event(None), "a state without an end still names its restore"


@pytest.mark.parametrize(("used_bytes", "rearmed"), [(95 * MB, ()), (90 * MB, ("storage.near_limit",))])
def test_the_space_read_back_under_its_share_is_rearmed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, used_bytes: int, rearmed: tuple[str, ...]) -> None:
    _all_three(monkeypatch, tmp_path)
    monkeypatch.setattr(admin_notices, "measure_storage", lambda data_dir: SimpleNamespace(data_bytes=used_bytes))

    assert admin_notices.read_admin_notices(scheduler_enabled=True).rearmed == rearmed


def test_without_a_limit_the_space_is_rearmed_and_an_unreadable_one_is_not(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _all_three(monkeypatch, tmp_path)
    monkeypatch.setattr(admin_notices, "read_limit", lambda: (None, False))
    assert admin_notices.read_admin_notices(scheduler_enabled=True).rearmed == ("storage.near_limit",)

    def broken(data_dir: Path) -> None:
        raise OSError("cannot be measured")

    monkeypatch.setattr(admin_notices, "read_limit", lambda: (100, False))
    monkeypatch.setattr(admin_notices, "measure_storage", broken)
    assert admin_notices.read_admin_notices(scheduler_enabled=True).rearmed == ()


def _notice(notice_id: admin_notices.NoticeId = "backup.restore_rolled_back", event: str = "first") -> admin_notices.AdminNotice:
    return admin_notices.AdminNotice(notice_id, "backup", event=event)


def test_a_seen_event_is_off_and_a_new_one_is_on() -> None:
    stored = admin_notices.with_seen(None, {"backup.restore_rolled_back": "first"})

    assert admin_notices.unseen([_notice(event="first")], stored) == []
    assert admin_notices.unseen([_notice(event="second")], stored) == [_notice(event="second")]
    assert admin_notices.unseen([_notice("storage.near_limit", "first")], stored) == [_notice("storage.near_limit", "first")]


@pytest.mark.parametrize("stored", [None, "", "not json", "[1]", '"text"', '{"backup.restore_rolled_back": 1}', '{"backup.restore_rolled_back": null}'])
def test_an_unreadable_value_leaves_the_notice_on_and_is_replaced(stored: str | None) -> None:
    assert admin_notices.unseen([_notice(event="1")], stored) == [_notice(event="1")]
    assert admin_notices.unseen([_notice(event="1")], admin_notices.with_seen(stored, {"backup.restore_rolled_back": "1"})) == []


def test_seeing_one_notice_keeps_what_was_seen_of_the_others() -> None:
    stored = admin_notices.with_seen(admin_notices.with_seen(None, {"storage.near_limit": "over"}), {"backup.restore_rolled_back": "first"})

    assert json.loads(stored) == {"storage.near_limit": "over", "backup.restore_rolled_back": "first"}


def test_forgetting_a_notice_changes_only_a_value_that_held_it() -> None:
    stored = admin_notices.with_seen(None, {"storage.near_limit": "over", "backup.restore_rolled_back": "first"})

    changed = admin_notices.without_seen(stored, ("storage.near_limit",))

    assert changed is not None and json.loads(changed) == {"backup.restore_rolled_back": "first"}
    assert admin_notices.without_seen(changed, ("storage.near_limit",)) is None, "nothing to forget: nothing to write"
    assert admin_notices.without_seen(None, ("storage.near_limit",)) is None


@pytest_asyncio.fixture
async def accounts(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    """Two administrators (ids 1 and 2) in a private database, ``<tmp_path>/sqlite/app.db``: its «data changed» mark is
    ``tmp_path``'s."""
    database = tmp_path / "sqlite" / "app.db"
    database.parent.mkdir()
    sync_engine = create_engine(f"sqlite:///{database}")
    SQLModel.metadata.create_all(sync_engine)
    sync_engine.dispose()
    engine = create_async_engine(f"sqlite+aiosqlite:///{database}")
    try:
        async with AsyncSession(engine) as session:
            session.add_all([User(id=key, username=f"admin{key}", email=f"admin{key}@example.com", hashed_password="hash", is_superuser=True) for key in (1, 2)])
            await session.commit()
        yield engine
    finally:
        await engine.dispose()


async def _stored(engine: AsyncEngine, user_id: int) -> dict[str, str]:
    async with AsyncSession(engine) as session:
        value = (await session.execute(select(User.__table__.c.seen_admin_notices).where(User.__table__.c.id == user_id))).scalar_one()
    return json.loads(value) if value else {}


async def _on_for(engine: AsyncEngine, user_id: int, *notices: admin_notices.AdminNotice, rearmed: tuple[admin_notices.NoticeId, ...] = ()) -> list[str]:
    async with AsyncSession(engine) as session:
        return _ids(await admin_notices.unseen_by(session, user_id, admin_notices.NoticeReading(list(notices), rearmed)))


@pytest.mark.asyncio
async def test_what_one_administrator_saw_stays_on_for_the_others(accounts: AsyncEngine) -> None:
    async with AsyncSession(accounts) as session:
        await admin_notices.mark_seen(session, 1, {"backup.restore_rolled_back": "first"})

    assert await _on_for(accounts, 1, _notice()) == []
    assert await _on_for(accounts, 2, _notice()) == ["backup.restore_rolled_back"]


@pytest.mark.asyncio
async def test_storing_what_was_seen_is_no_data_change(accounts: AsyncEngine, tmp_path: Path) -> None:
    async def moved(statement) -> bool:
        before = data_mark.read_mark(tmp_path)
        async with AsyncSession(accounts) as session:
            await statement(session)
        return data_mark.read_mark(tmp_path) != before

    async def rename(session: AsyncSession) -> None:
        await session.execute(update(User).where(User.id == 2).values(username="renamed"))
        await session.commit()

    async def see(session: AsyncSession) -> None:
        await admin_notices.mark_seen(session, 1, {"storage.near_limit": "over"})

    async def rearm(session: AsyncSession) -> None:
        await admin_notices.unseen_by(session, 1, admin_notices.NoticeReading([], ("storage.near_limit",)))

    assert await moved(rename), "barrier: the listeners of the mark see this database"
    assert not await moved(see)
    assert await _stored(accounts, 1) == {"storage.near_limit": "over"}, "barrier: it was written"
    assert not await moved(rearm)
    assert await _stored(accounts, 1) == {}, "barrier: it was forgotten"


@pytest.mark.asyncio
async def test_the_space_back_under_its_share_is_forgotten_for_every_administrator(accounts: AsyncEngine) -> None:
    over = admin_notices.AdminNotice("storage.near_limit", "admin", "memory", event="over")
    async with AsyncSession(accounts) as session:
        await admin_notices.mark_seen(session, 1, {"storage.near_limit": "over", "backup.restore_rolled_back": "first"})
        await admin_notices.mark_seen(session, 2, {"storage.near_limit": "over"})
    assert await _on_for(accounts, 1, over) == [] and await _on_for(accounts, 2, over) == []

    # One administrator reads it under the share: both see it again when it is above.
    assert await _on_for(accounts, 1, rearmed=("storage.near_limit",)) == []

    assert await _on_for(accounts, 1, over) == ["storage.near_limit"] and await _on_for(accounts, 2, over) == ["storage.near_limit"]
    assert await _stored(accounts, 1) == {"backup.restore_rolled_back": "first"}, "the other notices stay seen"


@pytest.mark.asyncio
async def test_a_rearm_that_cannot_be_written_still_answers(accounts: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(*args: object) -> None:
        raise ValueError("cannot be forgotten")

    async with AsyncSession(accounts) as session:
        await admin_notices.mark_seen(session, 1, {"backup.restore_rolled_back": "first"})
    monkeypatch.setattr(admin_notices, "without_seen", broken)

    assert await _on_for(accounts, 1, _notice(), _notice("storage.near_limit", "over"), rearmed=("storage.near_limit",)) == ["storage.near_limit"]


@pytest.mark.asyncio
@pytest.mark.parametrize(("switch", "enabled"), [("true", True), ("false", False)])
async def test_the_checks_route_answers_the_notices(monkeypatch: pytest.MonkeyPatch, switch: str, enabled: bool) -> None:
    asked: list[object] = []
    on = admin_notices.AdminNotice("storage.near_limit", "admin", "memory", event="over")
    reading = admin_notices.NoticeReading([on, _notice()], ())

    async def no_check(session: object) -> None:
        return SimpleNamespace(check_id=f"test.check_{len(asked)}", severity="ok", i18n_key="test.key", detail={})

    async def setting(session: object, key: str) -> str:
        assert key == "scheduler_enabled"
        return switch

    def notices(*, scheduler_enabled: bool) -> admin_notices.NoticeReading:
        asked.append(scheduler_enabled)
        return reading

    async def unseen_by(session: object, user_id: int, given: admin_notices.NoticeReading) -> list[admin_notices.AdminNotice]:
        asked.extend([user_id, given])
        return [on]

    monkeypatch.setattr(security_api, "run_config_checks", lambda: [])
    monkeypatch.setattr(security_api, "check_plugin_secrets", no_check)
    monkeypatch.setattr(security_api, "check_instance_key", no_check)
    monkeypatch.setattr(security_api, "get_setting_value", setting)
    monkeypatch.setattr(security_api, "read_admin_notices", notices)
    monkeypatch.setattr(security_api, "unseen_by", unseen_by)

    answer = await security_api.list_security_checks(SimpleNamespace(id=7), SimpleNamespace())

    assert asked == [enabled, 7, reading]
    assert [notice.model_dump() for notice in answer.notices] == [{"notice_id": "storage.near_limit", "tab": "admin", "section": "memory", "severity": "warning", "event": "over"}]


async def _post_seen(engine: AsyncEngine, body: object, *, superuser: bool = True) -> httpx.Response:
    """``POST /security/notices/seen`` of account 1, in this process, on the private database."""
    app = FastAPI()
    app.include_router(security_api.router)

    async def session() -> AsyncIterator[AsyncSession]:
        async with AsyncSession(engine, expire_on_commit=False) as current:
            yield current

    app.dependency_overrides[get_session_generator] = session
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=1, is_superuser=superuser)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        return await client.post("/security/notices/seen", json=body)


@pytest.mark.asyncio
async def test_the_seen_route_stores_what_the_page_showed(accounts: AsyncEngine) -> None:
    response = await _post_seen(accounts, {"notices": [{"notice_id": "backup.restore_rolled_back", "event": "first"}]})

    assert response.status_code == 204, response.text
    assert await _stored(accounts, 1) == {"backup.restore_rolled_back": "first"}
    assert await _stored(accounts, 2) == {}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "body",
    [{}, {"notices": []}, {"notices": [{"notice_id": "no.such_notice", "event": "x"}]}, {"notices": [{"notice_id": "storage.near_limit", "event": ""}]}, {"notices": [{"notice_id": "storage.near_limit", "event": "x" * 65}]}],
)
async def test_the_seen_route_refuses_anything_else(accounts: AsyncEngine, body: object) -> None:
    response = await _post_seen(accounts, body)

    assert response.status_code == 422, response.text
    assert await _stored(accounts, 1) == {}


@pytest.mark.asyncio
async def test_the_seen_route_is_for_administrators(accounts: AsyncEngine) -> None:
    response = await _post_seen(accounts, {"notices": [{"notice_id": "storage.near_limit", "event": "over"}]}, superuser=False)

    assert response.status_code == 403, response.text
    assert await _stored(accounts, 1) == {}
