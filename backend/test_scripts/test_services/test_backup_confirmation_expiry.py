"""
A confirmed restore is valid for 24 hours: ``instance_backup/apply.py`` (``CONFIRMATION_LIFETIME``, reason
``stage_expired``). Selector: ``services backup-confirmation-expiry``.

A restore confirmed and never applied (a container recreated days later, a blocked instance, a full disk) must not
replace the data of a later day. The one reader of the state gives it as rolled back once its time is over, so every
part of LibreFolio agrees; the next start writes it.

(a) At a start: applied until the last second of the 24 hours; from then on nothing is replaced, the end is the
    confirmation plus 24 hours whenever the start comes, the state is written once and the copy goes. Before the block of
    the hosting provider, for a restore that waited (``no_space``, ``instance_blocked``) as for one that never did.
(b) Read between the starts: the same answer the start writes, nothing written; the notice of the administrators has
    the same event before and after the start writes it.
(c) What the other readers do: a new confirmation is accepted, a cancel and a restart find nothing waiting, the room a
    restore asked for is no longer needed.
(d) Only a restore that waits: one a start is applying, or applied, is undone as before, however old.
(e) The copy and the safety backups stay protected for an hour more: a start that began just before the end may still
    be applying it.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from backend.app.services.platform import admin_notices
from backend.app.services.platform.instance_backup import apply, space_needed
from backend.app.services.platform.instance_backup.paths import restore_state_path, stage_work_dir
from backend.test_scripts.test_services import test_backup_apply as base
from backend.test_scripts.test_services import test_backup_staging as cases
from backend.test_scripts.test_utils import print_success

# The fixtures of the restore's own tests, re-exported, and their autouse ones.
databases = cases.databases
head_archive = cases.head_archive
configured_data_dir = cases.configured_data_dir
checked = base.checked
fresh_boots = base.fresh_boots
no_inherited_block = base.no_inherited_block

DAY = timedelta(hours=24)
SECOND = timedelta(seconds=1)
CONFIRMED_AT = base.B33_CONFIRMED_AT
EXPIRED = ("rolled_back", "stage_expired", None, CONFIRMED_AT + DAY)
#: What a start logs when it writes the end of a restore whose confirmation is over.
EXPIRED_LINE = "The confirmation of a restore is older than 24 hours: it is not applied, the data was not touched"


def outcome(state) -> tuple:
    return (state.status, state.reason, state.waiting, state.finished_at)


def on_disk(root) -> apply.RestoreState:
    return apply.RestoreState.model_validate_json(restore_state_path(root).read_bytes())


@pytest.fixture
def at(monkeypatch):
    """Set the clock of the restore to a moment."""

    def set_clock(moment: datetime) -> None:
        monkeypatch.setattr(apply, "_now", lambda: moment)

    return set_clock


# (a) -----------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("real_clock", [False, True], ids=["now-given", "clock"])
def test_a_start_applies_the_restore_until_the_last_second(tmp_path, databases, checked, at, real_clock):
    instance = base.build(tmp_path / "instance", databases, checked)
    base.confirm(apply, instance)
    last = instance.confirm_at + DAY - SECOND
    at(last if real_clock else last + 9 * DAY)  # a moment given rules over the clock
    state = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=None if real_clock else last)
    assert (state.status, state.reason) == ("applied", None), f"one second before the end: {state.status}, {state.reason}"
    base.assert_replaced(instance)
    print_success("23:59:59 after the confirmation: applied")


@pytest.mark.parametrize("late", [timedelta(0), timedelta(days=9)], ids=["at-24-hours", "days-later"])
@pytest.mark.parametrize("waiting", [None, "no_space", "instance_blocked"])
def test_a_start_from_24_hours_on_replaces_nothing_and_writes_the_end(tmp_path, databases, checked, monkeypatch, at, waiting, late):
    """Blocked too: the expiry comes before the block, or an unblock months later would apply it."""
    instance = base.build(tmp_path / "instance", databases, checked)
    base.confirm(apply, instance)
    if waiting is not None:
        apply._write_state(instance.root, on_disk(instance.root).model_copy(update={"waiting": waiting}))
    if waiting == "instance_blocked":
        monkeypatch.setenv(base.BLOCKED_VARIABLE, "true")
    data, end = cases.fingerprint(instance.root), instance.confirm_at + DAY
    at(end + late)
    with base.running(apply) as runner, base.logs() as events:
        state = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=end + late)
    assert outcome(state) == ("rolled_back", "stage_expired", None, end), f"the end is the confirmation plus 24 hours, whenever the start comes: {outcome(state)}"
    assert state.safety_backup_restored is False
    assert on_disk(instance.root) == state, "the start writes it"
    assert (runner.calls, cases.changed(data, cases.fingerprint(instance.root))) == (0, []), "nothing replaced, no safety backup made"
    assert base.said(events, EXPIRED_LINE) == ["warning"] and not base.an_error(events), f"one warning says why: {base.logged(events)}"

    written = restore_state_path(instance.root).stat().st_mtime_ns
    apply.finish_pending_restore(instance.root, boot=base.never_ran(apply), now=end + late)
    assert not stage_work_dir(instance.root, instance.stage_id).exists(), "its copy goes, as after any restore that ended"
    with base.logs() as events:
        again = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=end + late + DAY)
    assert (again, restore_state_path(instance.root).stat().st_mtime_ns) == (state, written), "a later start writes nothing more"
    assert base.said(events, EXPIRED_LINE) == [], "nor says it again"
    print_success(f"waiting {waiting}, {late} late: rolled back, stage_expired")


# (b) -----------------------------------------------------------------------------------------------------------------


def test_read_between_the_starts_it_is_what_the_start_will_write_and_nothing_is_written(tmp_path, at):
    raw = base.bare_restore(apply, tmp_path / "data", waiting="no_space")
    root = tmp_path / "data"
    at(CONFIRMED_AT + DAY - SECOND)
    assert outcome(apply.read_restore(root)) == ("pending", None, "no_space", None)
    assert admin_notices.restore_notices(root) == []
    at(CONFIRMED_AT + DAY)
    read = apply.read_restore(root)
    assert outcome(read) == EXPIRED, f"{outcome(read)}"
    assert restore_state_path(root).read_bytes() == raw, "a reader writes nothing"
    notice = admin_notices.restore_notices(root)
    assert [item.notice_id for item in notice] == ["backup.restore_rolled_back"], "the administrators are told"
    at(CONFIRMED_AT + 3 * DAY)
    assert apply.apply_pending_restore(root, boot=base.never_ran(apply)) == read == apply.read_restore(root)
    assert admin_notices.restore_notices(root) == notice, "the same event: seen once, it does not light again when the start writes it"
    print_success("read = written, the notice's event stable")


@pytest.mark.parametrize("zone", ["Z", ""], ids=["utc", "no-time-zone"])
def test_a_confirmation_in_the_future_or_without_a_time_zone_is_read(tmp_path, at, zone):
    root = tmp_path / "data"
    raw = base.bare_restore(apply, root).decode()
    assert '"2026-10-15T22:00:00Z"' in raw, "precondition: the date as the model writes it"
    restore_state_path(root).write_text(raw.replace('"2026-10-15T22:00:00Z"', f'"2026-10-15T22:00:00{zone}"'), encoding="utf-8")
    at(CONFIRMED_AT - 5 * DAY)
    assert apply.read_restore(root).status == "pending", "a clock that went back: still waiting"
    at(CONFIRMED_AT + DAY)
    assert outcome(apply.read_restore(root)) == EXPIRED
    print_success(f"zone {zone!r}")


# (c) -----------------------------------------------------------------------------------------------------------------


def test_a_new_confirmation_is_accepted_and_a_cancel_or_a_restart_finds_nothing(tmp_path, databases, checked, at):
    instance = base.build(tmp_path / "instance", databases, checked)
    base.confirm(apply, instance)
    late = instance.confirm_at + DAY
    base.add_stage(instance, checked, base.OTHER_STAGE, expires_at=late + DAY)
    at(late - SECOND)
    with pytest.raises(apply.RestoreAlreadyPendingError):
        base.confirm(apply, instance, base.OTHER_STAGE, now=late - SECOND)
    at(late)
    raw = restore_state_path(instance.root).read_bytes()
    for refused in (apply.cancel_restore, apply.prepare_restart):
        with pytest.raises(apply.RestoreNotPendingError):
            refused(data_dir=instance.root)
    assert restore_state_path(instance.root).read_bytes() == raw
    state = base.confirm(apply, instance, base.OTHER_STAGE, now=late)
    assert (state.status, state.stage_id, apply.read_restore(instance.root)) == ("pending", base.OTHER_STAGE, state)
    print_success("the way is free for another restore")


def test_the_room_it_asked_for_is_no_longer_needed(tmp_path, at, monkeypatch):
    root = tmp_path / "data"
    base.bare_restore(apply, root, waiting="no_space")
    monkeypatch.setattr(space_needed, "_free", lambda *_: 0)
    space_needed.record(root, "restore_apply", "volume", 9_000_000, now=CONFIRMED_AT)
    at(CONFIRMED_AT + DAY - SECOND)
    assert space_needed.read(root) is not None, "precondition: the restore waits for room"
    at(CONFIRMED_AT + DAY)
    assert space_needed.read(root) is None
    print_success("no room asked for a restore that ended")


# (d) -----------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("status", ["applying", "applied", "rolling_back", "committed", "rolled_back"])
def test_a_restore_a_start_took_is_read_as_it_is_however_old(tmp_path, at, status):
    root = tmp_path / "data"
    base.bare_restore(apply, root, status, **base.journal_of(apply))
    at(CONFIRMED_AT + 30 * DAY)
    assert apply.read_restore(root) == on_disk(root)
    print_success(f"{status}: as written")


def test_a_run_killed_long_ago_is_still_undone(tmp_path, databases, checked, at):
    instance = base.build(tmp_path / "instance", databases, checked)
    base.confirm(apply, instance)
    base.killed(apply, instance, 2, boot=base.never_ran(apply), now=instance.applied_at)
    at(instance.confirm_at + 9 * DAY)
    state = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply))
    assert (state.status, state.reason, state.safety_backup_restored) == ("rolled_back", "swap_interrupted", True)
    assert base.data_of(instance.root) == instance.data_before, "the data of before is back"
    print_success("killed half way, nine days later: put back")


# (e) -----------------------------------------------------------------------------------------------------------------


def test_the_copy_and_the_safety_backups_stay_protected_for_an_hour_more(tmp_path, at):
    """Another process (the command line) cleans up while a start that began a moment before the end applies the restore."""
    root = tmp_path / "data"
    base.bare_restore(apply, root)
    at(CONFIRMED_AT + DAY + timedelta(minutes=59))
    assert (apply.protected_stage(root), apply.protected_backup(root)) == (cases.VALID_ID, apply.EVERY_SAFETY_BACKUP)
    at(CONFIRMED_AT + DAY + timedelta(hours=1))
    assert (apply.protected_stage(root), apply.protected_backup(root)) == (None, None)
    print_success("protected for an hour, then free")
