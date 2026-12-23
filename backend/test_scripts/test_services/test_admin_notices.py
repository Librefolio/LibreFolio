"""The things an administrator should look at beside the security checks (lot CF-7d): ``services/platform/admin_notices.py``.

Settings shows them as dots and numbers only: on the tab, on the section of its menu and on the row to look at. Each
notice says where it belongs (``tab``, ``section``) and how serious it is; nothing else is sent.

(a) The scheduler: one notice per job (``current_price``, ``history_sync``, ``profile_read``) whose last three runs or more
    all raised (``consecutive_failures``). Two in a row is not a notice. With the scheduler switched off there is none: the
    jobs do not run, so the count could never go back to zero.
(b) The space: one notice when a limit is set and the data directory takes more than 90 % of it. Without a limit the data
    directory is not measured at all (walking it costs).
(c) The restore: one notice while the last restore ended rolled back.
(d) ``read_admin_notices``: the three together, in that order; a source that fails gives no notice and the others stay.
(e) The route ``GET /security/checks`` answers them beside the checks, with the scheduler's switch read from the settings.

How: the state of each source replaced in the module, or given to the pure functions. Isolation: pure. No lane database,
no server, no network.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from backend.app.api.v1 import security as security_api
from backend.app.services.platform import admin_notices
from backend.app.services.platform.scheduler.state import JobState, SchedulerState

JOBS = ("current_price", "history_sync", "profile_read")
MB = 1024 * 1024


def _places(notices: list[admin_notices.AdminNotice]) -> list[tuple[str, str, str | None, str]]:
    return [(notice.notice_id, notice.tab, notice.section, notice.severity) for notice in notices]


def _state(**failures: int) -> SchedulerState:
    return SchedulerState(**{job: JobState(consecutive_failures=count) for job, count in failures.items()})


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
    monkeypatch.setattr(admin_notices, "read_restore", lambda data_dir: None if status is None else SimpleNamespace(status=status))

    notices = admin_notices.restore_notices(tmp_path)

    assert [notice.notice_id for notice in notices] == expected
    assert all((notice.tab, notice.section, notice.severity) == ("backup", None, "warning") for notice in notices)


def _all_three(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(admin_notices, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(admin_notices, "load_state", lambda: _state(history_sync=3))
    monkeypatch.setattr(admin_notices, "read_limit", lambda: (100, False))
    monkeypatch.setattr(admin_notices, "measure_storage", lambda data_dir: SimpleNamespace(data_bytes=95 * MB))
    monkeypatch.setattr(admin_notices, "read_restore", lambda data_dir: SimpleNamespace(status="rolled_back"))


def test_the_three_sources_answer_together(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _all_three(monkeypatch, tmp_path)

    notices = admin_notices.read_admin_notices(scheduler_enabled=True)

    assert [notice.notice_id for notice in notices] == ["scheduler.history_sync", "storage.near_limit", "backup.restore_rolled_back"]


@pytest.mark.parametrize(("source", "left"), [("load_state", ["storage.near_limit", "backup.restore_rolled_back"]), ("measure_storage", ["scheduler.history_sync", "backup.restore_rolled_back"]), ("read_restore", ["scheduler.history_sync", "storage.near_limit"])])
def test_a_source_that_fails_leaves_the_others(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, source: str, left: list[str]) -> None:
    def broken(*args: object) -> None:
        raise OSError("cannot be read")

    _all_three(monkeypatch, tmp_path)
    monkeypatch.setattr(admin_notices, source, broken)

    assert [notice.notice_id for notice in admin_notices.read_admin_notices(scheduler_enabled=True)] == left


@pytest.mark.asyncio
@pytest.mark.parametrize(("switch", "enabled"), [("true", True), ("false", False)])
async def test_the_checks_route_answers_the_notices(monkeypatch: pytest.MonkeyPatch, switch: str, enabled: bool) -> None:
    asked: list[bool] = []

    async def no_check(session: object) -> None:
        return SimpleNamespace(check_id=f"test.check_{len(asked)}", severity="ok", i18n_key="test.key", detail={})

    async def setting(session: object, key: str) -> str:
        assert key == "scheduler_enabled"
        return switch

    def notices(*, scheduler_enabled: bool) -> list[admin_notices.AdminNotice]:
        asked.append(scheduler_enabled)
        return [admin_notices.AdminNotice("storage.near_limit", "admin", "memory")]

    monkeypatch.setattr(security_api, "run_config_checks", lambda: [])
    monkeypatch.setattr(security_api, "check_plugin_secrets", no_check)
    monkeypatch.setattr(security_api, "check_instance_key", no_check)
    monkeypatch.setattr(security_api, "get_setting_value", setting)
    monkeypatch.setattr(security_api, "read_admin_notices", notices)

    answer = await security_api.list_security_checks(SimpleNamespace(), SimpleNamespace())

    assert asked == [enabled]
    assert [notice.model_dump() for notice in answer.notices] == [{"notice_id": "storage.near_limit", "tab": "admin", "section": "memory", "severity": "warning"}]
