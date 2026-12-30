"""
The owner of a restored managed instance chosen with their password (release 1.5, lot 161-H1). Selector:
``services backup-owner-password``. The routes are in ``test_api/test_backup_owner_password_api.py``.

Today the account chosen as the owner's loses its password at the commit, because whoever prepared the backup may know it.
From this lot, when whoever confirms the restore from the app is the instance's owner now and types the password of the
account they choose, and it is right, that password stays valid. Everything else stays as it was. The contract:

(a) ``apply.confirm_restore(..., owner_password=apply.OwnerPassword(value, by_the_owner, counted))``.

    - The right password: the restore is confirmed and its state records ``owner_password_proved`` true: a yes, never the
      password, its hash or anything made from them; no log line holds them either.
    - ``RestoreOwnerPasswordNotOwnerError`` (``owner_password_not_owner``) when whoever confirms is not the owner now;
      ``RestoreOwnerNoPasswordError`` (``owner_no_password``) when the account has none; both before the password is
      compared and without an attempt counted. ``RestoreOwnerPasswordWrongError`` (``owner_password_wrong``) after an attempt
      counted by ``counted``. What ``counted`` raises goes out as it is. Nothing is written in any of these cases.
    - The account is looked up by its id in the checked copy: the one that holds the owner's address is offered whatever its
      role, so it may be a plain user, disabled.
    - Every refusal that existed keeps its code and comes first: no attempt is counted for a restore refused for another
      reason. A password where no owner is chosen is refused (``owner_choice_not_applicable``), never ignored.

(b) The commit. The proved account keeps its password; it still takes the owner's address and the mark, loses its links to a
    sign-in provider, and every session and one-time link is closed as ever. The proof is checked again on the restored data:
    the account gone or without a password, another account on the owner's address, or no address configured any more, and the
    account is treated as before this lot; the state then says ``owner_password_proved`` false. A state an earlier version
    wrote has no such key: as before this lot.

(c) The proof is about that account and that restore. A command that gives the instance to an owner (``backup pending
    --recover owner`` or ``new_owner``, ``user reassign-owner``) drops it: the account is treated as before this lot.

(d) The report says for each account offered whether it has a password (``OwnerCandidate.has_password``); a report written
    before reads true, since the confirmation looks at the copy anyway.

What the first start then does with the account: ``test_backup_owner_real.py``, (k), and ``test_owner_assignment.py`` (161-H2).

Pure: every data directory under ``tmp_path`` (the helpers of ``test_backup_apply.py``), real databases at the head made once
by alembic in a process of their own, real bcrypt hashes (cost 4). No lane database, no server, no network.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from datetime import timedelta
from typing import Any

import pytest
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from backend.app.api import account_protection
from backend.app.db.models import User
from backend.app.services.accounts import auth_service
from backend.app.services.accounts.login_throttle import TooManyAttemptsError
from backend.app.services.platform.instance_backup import staging
from backend.app.services.platform.instance_backup.paths import DATABASE_ENTRY
from backend.test_scripts.test_services import test_backup_apply as base
from backend.test_scripts.test_services import test_backup_staging as cases
from backend.test_scripts.test_utils import print_section, print_success

pytestmark = base.pytestmark

# The module fixtures of the neighbours, re-exported (the autouse ones are autouse here too).
databases = cases.databases
head_archive = cases.head_archive
checked = base.checked
configured_data_dir = cases.configured_data_dir
fresh_boots = base.fresh_boots
no_inherited_block = base.no_inherited_block

ADA_ID = base.ADA["user_id"]
ZOE_ID = base.ZOE["user_id"]
RIGHT = base.BACKUP_PASSWORD
WRONG = "161h-not-the-password-of-the-backup"
#: What an account that signs in only through a provider holds in place of a hash.
NO_PASSWORD = auth_service.NO_PASSWORD
PROVED = "owner_password_proved"
#: The line of a confirmation that keeps the password: who, which account, which restore.
PROVED_LINE = "The password of the owner's account was proved: the restore keeps it"
KEPT_LINE = "The account the owner chose keeps its password, proved when the restore was confirmed"


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """The variables of the owner a developer's shell may carry are removed: each case sets its own."""
    for name in list(os.environ):
        if name.startswith("LIBREFOLIO_ADMIN_") or name in ("LIBREFOLIO_PROFILE", "LIBREFOLIO_MAX_USERS"):
            monkeypatch.delenv(name, raising=False)


@pytest.fixture(autouse=True)
def cheap_bcrypt(monkeypatch: pytest.MonkeyPatch) -> None:
    """Real bcrypt hashes, at the cheapest cost."""
    monkeypatch.setattr(auth_service, "BCRYPT_ROUNDS", 4)


class Counted:
    """The limit on guessing as the route gives it: ``answers`` what each attempt found; with ``refusing``, every attempt is
    refused before its password is looked at."""

    def __init__(self, refusing: Exception | None = None) -> None:
        self.answers: list[bool] = []
        self.refusing = refusing

    def __call__(self, verify: Callable[[], bool]) -> bool:
        if self.refusing is not None:
            raise self.refusing
        self.answers.append(verify())
        return self.answers[-1]


def typed(value: str, counted: Counted, *, by_the_owner: bool = True) -> Any:
    kind = getattr(base.apply_module(), "OwnerPassword", None)
    if kind is None:
        pytest.fail("[new] 161-H1: apply.OwnerPassword does not exist yet", pytrace=False)
    return kind(value=SecretStr(value), by_the_owner=by_the_owner, counted=counted)


def scene(tmp_path, databases, checked, monkeypatch, *, candidates=None, holder=None, **report) -> tuple[base.Instance, dict[str, str]]:
    """A managed instance whose checked copy offers ``candidates``, every account of the copy with a real hash of ``RIGHT``;
    with ``holder``, bob holds the owner's address in the copy, disabled. The instance and the hashes by username."""
    instance = base.owner_case(tmp_path, databases, checked, monkeypatch, profile="managed", owner_email=base.OWNER_EMAIL, candidates=candidates or [base.ADA, base.ZOE], **report)
    copy = instance.copy / DATABASE_ENTRY
    if holder is not None:
        cases.execute(copy, f"UPDATE users SET email = '{holder['email']}', is_active = 0 WHERE id = {holder['user_id']}")
    return instance, base.with_backup_passwords(copy)


def confirm(instance: base.Instance, password: Any = None, *, owner_user_id: int | None = ADA_ID, via: str = "admin", now: Any = None) -> Any:
    extra = {} if password is None else {"owner_password": password}
    return base.apply_module().confirm_restore(instance.stage_id, confirmed_by=base.CONFIRMED_BY if via == "admin" else via, confirmed_via=via, owner_user_id=owner_user_id, data_dir=instance.root, now=now or instance.confirm_at, **extra)


def refused(instance: base.Instance, password: Any, **how: Any) -> Any:
    """The confirmation, expected refused: its error, once checked that nothing was written."""
    apply = base.apply_module()
    state = base.state_file(instance.root)
    written = state.read_bytes() if base.lexists(state) else None
    before = base.but_the_apply_lock(instance.root)
    with pytest.raises(apply.RestoreStateError) as raised:
        confirm(instance, password, **how)
    assert (state.read_bytes() if base.lexists(state) else None) == written, f"({raised.value.code}) a refused confirmation writes no state"
    assert base.but_the_apply_lock(instance.root) == before, f"({raised.value.code}) nothing of .restore changed"
    return raised.value


def record_of(instance: base.Instance) -> dict[str, Any]:
    return json.loads(base.state_file(instance.root).read_text(encoding="utf-8"))


def started(instance: base.Instance, before_commit: Callable[[], None] | None = None) -> tuple[Any, list[dict[str, Any]]]:
    """The restore that waits applied and committed as a start does; the state and what the commit logged."""
    apply = base.apply_module()
    boot = base.never_ran(apply)
    apply.apply_pending_restore(instance.root, boot=boot, now=instance.applied_at)
    if before_commit is not None:
        before_commit()
    with base.logs() as events:
        state = apply.finish_pending_restore(instance.root, boot=boot, now=instance.committed_at)
    return state, [event for event in events if event.get("event") != base.LOG_CANARY]


# =============================================================================
# (a) The confirmation
# =============================================================================


@pytest.mark.parametrize(("candidates", "holder", "name"), [pytest.param([base.ADA, base.ZOE], None, "ada_admin", id="an-active-administrator"), pytest.param([base.ADA, base.BOB_HOLDER, base.ZOE], base.BOB_HOLDER, "bob_user", id="the-address-holder-a-disabled-plain-user")])
def test_the_right_password_confirms_the_restore_and_its_state_records_a_yes_and_nothing_of_the_password(tmp_path, databases, checked, monkeypatch, candidates, holder, name):
    print_section("(a) 161-H1 the right password")
    instance, hashes = scene(tmp_path, databases, checked, monkeypatch, candidates=candidates, holder=holder)
    chosen = base.accounts_of(instance.copy / DATABASE_ENTRY)[name]["id"]
    counted = Counted()
    with base.logs() as events:
        state = confirm(instance, typed(RIGHT, counted), owner_user_id=chosen)
    assert (state.status, state.owner_user_id, state.owner_outcome, state.owner_password_proved) == ("pending", chosen, None, True), f"confirmed, the password proved: {state}"
    assert counted.answers == [True], "one attempt, through the limit it was given"
    record = record_of(instance)
    assert record[PROVED] is True, f"restore.json records the yes: {record.get(PROVED, '<missing>')}"
    for text in (RIGHT, hashes[name]):
        assert text not in base.state_file(instance.root).read_text(encoding="utf-8"), "neither the password nor its hash is in the state"
        assert text not in repr(events), "nor in a log line"
    lines = [event for event in events if event.get("event") == PROVED_LINE]
    assert [(line["log_level"], line["stage_id"], line["user_id"], line["confirmed_by"]) for line in lines] == [("warning", instance.stage_id, chosen, base.CONFIRMED_BY)], f"one warning: who, which account, which restore: {lines}"
    print_success(f"{name}: confirmed, {PROVED} true")


def test_a_confirmation_without_a_password_is_the_one_of_before(tmp_path, databases, checked, monkeypatch):
    instance, _hashes = scene(tmp_path, databases, checked, monkeypatch)
    with base.logs() as events:
        state = confirm(instance)
    assert (state.status, state.owner_user_id, state.owner_password_proved) == ("pending", ADA_ID, False), f"confirmed as before, nothing proved: {state}"
    assert base.said(events, PROVED_LINE) == [], "no line about a password"
    print_success("no password: nothing proved")


def test_a_wrong_password_confirms_nothing_and_counts_one_attempt(tmp_path, databases, checked, monkeypatch):
    print_section("(a) 161-H1 a wrong password")
    instance, hashes = scene(tmp_path, databases, checked, monkeypatch)
    counted = Counted()
    with base.logs() as events:
        error = refused(instance, typed(WRONG, counted))
    assert (type(error).__name__, error.code) == ("RestoreOwnerPasswordWrongError", "owner_password_wrong"), repr(error)
    assert counted.answers == [False], f"one attempt, wrong: {counted.answers}"
    assert not [text for text in (WRONG, hashes["ada_admin"]) if text in repr(events) or text in str(error)], "neither the password typed nor the hash is said"
    print_success("owner_password_wrong, one attempt")


def test_an_account_without_a_password_is_refused_before_an_attempt_is_counted(tmp_path, databases, checked, monkeypatch):
    instance, _hashes = scene(tmp_path, databases, checked, monkeypatch)
    cases.execute(instance.copy / DATABASE_ENTRY, f"UPDATE users SET hashed_password = '{NO_PASSWORD}' WHERE id = {ADA_ID}")
    counted = Counted()
    error = refused(instance, typed(RIGHT, counted))
    assert (type(error).__name__, error.code) == ("RestoreOwnerNoPasswordError", "owner_no_password"), repr(error)
    assert counted.answers == [], "nothing was tried"
    print_success("owner_no_password")


@pytest.mark.parametrize("value", [RIGHT, WRONG], ids=["the-right-one", "a-wrong-one"])
def test_whoever_is_not_the_owner_now_cannot_use_a_password_and_still_confirms_without(tmp_path, databases, checked, monkeypatch, value):
    """The same answer for the right password and for a wrong one: the account's password is not looked at."""
    print_section("(a) 161-H1 another administrator")
    instance, _hashes = scene(tmp_path, databases, checked, monkeypatch)
    counted = Counted()
    error = refused(instance, typed(value, counted, by_the_owner=False))
    assert (type(error).__name__, error.code) == ("RestoreOwnerPasswordNotOwnerError", "owner_password_not_owner"), repr(error)
    assert counted.answers == [], "no attempt counted"
    state = confirm(instance)
    assert (state.status, state.owner_password_proved) == ("pending", False), f"without a password, confirmed as before: {state}"
    print_success("owner_password_not_owner; without a password, confirmed")


def test_too_many_attempts_goes_out_as_it_is_and_confirms_nothing(tmp_path, databases, checked, monkeypatch):
    instance, _hashes = scene(tmp_path, databases, checked, monkeypatch)
    password = typed(RIGHT, Counted(refusing=TooManyAttemptsError(321.0)))
    before = base.but_the_apply_lock(instance.root)
    with pytest.raises(TooManyAttemptsError) as raised:
        confirm(instance, password)
    assert raised.value.retry_after == 321.0 and not base.lexists(base.state_file(instance.root)), "the wait goes out, no state is written"
    assert base.but_the_apply_lock(instance.root) == before, "nothing of .restore changed"
    print_success("the limit's refusal goes out")


#: (how the scene differs, how the confirmation does, the code): the refusals of before this lot.
REFUSED_FOR_ANOTHER_REASON = [
    pytest.param({}, {"owner_user_id": None}, "owner_choice_required", id="nobody-chosen"),
    pytest.param({}, {"owner_user_id": base.NO_SUCH_USER}, "owner_choice_invalid", id="an-account-the-report-does-not-offer"),
    pytest.param({"owner_conflicts": ["duplicate_email"]}, {}, "owner_conflict", id="a-conflict-in-the-copy"),
    pytest.param({"owner_email_checked": "someone.else.161h@example.com"}, {}, "restore_stage_outdated", id="checked-for-another-address"),
    pytest.param({"blockers": ["storage_limit"]}, {}, "restore_not_restorable", id="not-restorable"),
    pytest.param({}, {"now": "late"}, "restore_stage_expired", id="the-check-expired"),
    pytest.param({}, {"via": "cli"}, "owner_choice_not_applicable", id="the-command-line"),
    pytest.param({}, {"via": "panel", "owner_user_id": None}, "owner_choice_not_applicable", id="the-hosting-panel"),
]


@pytest.mark.parametrize(("report", "how", "code"), REFUSED_FOR_ANOTHER_REASON)
def test_a_confirmation_refused_for_another_reason_keeps_its_code_and_counts_no_attempt(tmp_path, databases, checked, monkeypatch, report, how, code):
    print_section("(a) 161-H1 the password comes last")
    instance, _hashes = scene(tmp_path, databases, checked, monkeypatch, **report)
    if how.get("now") == "late":
        how = {**how, "now": base.apply_module().read_report(instance.root, instance.stage_id).expires_at + timedelta(seconds=1)}
    counted = Counted()
    error = refused(instance, typed(WRONG, counted), **how)
    assert (error.code, counted.answers) == (code, []), f"{code} and no attempt, not {error.code} and {counted.answers}: {error}"
    print_success(code)


@pytest.mark.parametrize("chosen", [None, ADA_ID], ids=["nobody-named", "an-account-named"])
def test_a_self_hosted_instance_refuses_a_password_instead_of_ignoring_it(tmp_path, databases, checked, monkeypatch, chosen):
    instance, _hashes = scene(tmp_path, databases, checked, monkeypatch)
    base.use_profile(monkeypatch, "selfhosted")
    counted = Counted()
    error = refused(instance, typed(RIGHT, counted), owner_user_id=chosen)
    assert (error.code, counted.answers) == ("owner_choice_not_applicable", []), f"{error.code}, {counted.answers}: {error}"
    print_success("selfhosted: owner_choice_not_applicable")


def test_no_attempt_is_counted_while_another_restore_waits(tmp_path, databases, checked, monkeypatch):
    instance, _hashes = scene(tmp_path, databases, checked, monkeypatch)
    apply = base.apply_module()
    confirm(instance)
    waiting = record_of(instance)
    other = {**waiting, "stage_id": "f" * 32}
    base.state_file(instance.root).write_text(json.dumps(other), encoding="utf-8")
    counted = Counted()
    error = refused(instance, typed(WRONG, counted))
    assert isinstance(error, apply.RestoreAlreadyPendingError) and counted.answers == [], f"{error.code}, {counted.answers}"
    print_success("restore_already_pending, no attempt")


# =============================================================================
# (b) The commit
# =============================================================================


@pytest.mark.parametrize(("candidates", "holder", "name"), [pytest.param([base.ADA, base.ZOE], None, "ada_admin", id="an-active-administrator"), pytest.param([base.ADA, base.BOB_HOLDER, base.ZOE], base.BOB_HOLDER, "bob_user", id="the-address-holder-a-disabled-plain-user")])
def test_the_commit_keeps_the_proved_password_and_closes_every_other_way_in(tmp_path, databases, checked, monkeypatch, candidates, holder, name):
    print_section("(b) 161-H1 the password stays")
    instance, hashes = scene(tmp_path, databases, checked, monkeypatch, candidates=candidates, holder=holder)
    copy = instance.copy / DATABASE_ENTRY
    linked = base.link_to_providers(copy)
    before = base.accounts_of(copy)
    chosen_id = before[name]["id"]
    confirm(instance, typed(RIGHT, Counted()), owner_user_id=chosen_id)
    state, events = started(instance)
    assert (state.status, state.owner_user_id, state.owner_password_proved) == ("committed", chosen_id, True), f"committed, the password still proved: {state}"
    database = instance.root / DATABASE_ENTRY
    after = base.accounts_of(database)
    chosen = after[name]
    assert chosen["hashed_password"] == hashes[name], "the account keeps the very hash of the backup"
    assert auth_service.verify_password(RIGHT, chosen["hashed_password"]), "and its password opens it"
    address = base.configured_address()
    assert (chosen["email"] == address, chosen["is_superuser"], chosen["is_active"], chosen[base.OWNER_COLUMN]) == (True, 1, 1, 1), "the owner's address and mark, an active administrator"
    assert {row["session_version"] for row in after.values()} == {state.session_version}, "every session ended, the owner's too"
    assert cases.rows_of(database, "SELECT count(*) FROM account_tokens WHERE consumed_at IS NULL AND revoked_at IS NULL") == [(0,)], "no one-time link of the backup is live"
    assert base.links_of(database) == {**linked, name: set()}, "the owner's links to a provider are gone, the others stay"
    base.untouched_but(before, after, name)
    assert base.owner_line(events, instance.stage_id, chosen_id) == [True] and base.said(events, KEPT_LINE) == ["warning"], f"one line about the account: {base.logged(events)}"
    base.nothing_secret_logged(events, base.OWNER_EMAIL, address, RIGHT, *hashes.values(), *before, *(row["email"] for row in before.values()))
    print_success(f"{name}: the password stays, the rest is closed")


@pytest.mark.asyncio
async def test_the_promoted_account_cannot_move_its_address(tmp_path, databases, checked, monkeypatch):
    """A guard: whoever signs in with that password cannot take «forgot password» away from the owner's address. What the
    profile route answers (``test_profile_email_change_api.py``, PEC-007), on the account as this restore leaves it."""
    instance, _hashes = scene(tmp_path, databases, checked, monkeypatch)
    confirm(instance, typed(RIGHT, Counted()))
    started(instance)

    engine = create_async_engine(f"sqlite+aiosqlite:///{instance.root / DATABASE_ENTRY}", poolclass=NullPool)
    try:
        async with AsyncSession(engine) as session:
            refusal = account_protection.protection_refusal(await session.get(User, ADA_ID), account_protection.EMAIL_CHANGE_MESSAGE)
    finally:
        await engine.dispose()
    assert refusal is not None and (refusal.status_code, refusal.detail["error_code"]) == (409, "ACCOUNT_PROTECTED"), repr(refusal)
    print_success("409 ACCOUNT_PROTECTED")


#: What may have become of the restored data between the swap and the commit, and the hash the account then has.
FALLEN = [
    pytest.param([f"UPDATE users SET hashed_password = '{NO_PASSWORD}' WHERE id = {ADA_ID}"], None, id="the-account-has-no-password-any-more"),
    pytest.param([f"UPDATE users SET email = '{base.OWNER_EMAIL.lower()}' WHERE id = {ZOE_ID}"], None, id="another-account-holds-the-owner-s-address"),
    pytest.param([], "unset", id="the-owner-s-address-is-not-configured-any-more"),
]


@pytest.mark.parametrize(("statements", "address"), FALLEN)
def test_a_proof_that_no_longer_stands_at_the_commit_closes_the_password(tmp_path, databases, checked, monkeypatch, statements, address):
    print_section("(b) 161-H1 the proof falls")
    instance, hashes = scene(tmp_path, databases, checked, monkeypatch)
    confirm(instance, typed(RIGHT, Counted()))

    def change() -> None:
        if statements:
            cases.execute(instance.root / DATABASE_ENTRY, *statements)
        if address == "unset":
            base.owner_email_is(monkeypatch, None)

    state, events = started(instance, before_commit=change)
    assert (state.status, state.owner_user_id, state.owner_password_proved, record_of(instance)[PROVED]) == ("committed", ADA_ID, False, False), f"committed, nothing proved any more: {state}"
    base.closed(base.accounts_of(instance.root / DATABASE_ENTRY)["ada_admin"], hashes["ada_admin"])
    assert base.said(events, KEPT_LINE) == [], f"no line says that the password stays: {base.logged(events)}"
    print_success("closed, as before this lot")


def test_a_proved_account_gone_at_the_commit_stops_nothing(tmp_path, databases, checked, monkeypatch):
    instance, _hashes = scene(tmp_path, databases, checked, monkeypatch)
    confirm(instance, typed(RIGHT, Counted()))
    state, _events = started(instance, before_commit=lambda: cases.execute(instance.root / DATABASE_ENTRY, f"DELETE FROM users WHERE id = {ADA_ID}"))
    assert (state.status, state.owner_password_proved) == ("committed", False), f"committed, nothing proved: {state}"
    print_success("committed, the proof dropped")


@pytest.mark.parametrize("written", ["no-key", "false"])
def test_a_state_that_proves_nothing_closes_the_password(tmp_path, databases, checked, monkeypatch, written):
    """An earlier version wrote no such key, and a confirmation without a password writes false: the account is closed."""
    instance, hashes = scene(tmp_path, databases, checked, monkeypatch)
    confirm(instance)
    if written == "no-key":
        record = record_of(instance)
        del record[PROVED]
        base.state_file(instance.root).write_text(json.dumps(record), encoding="utf-8")
    state, _events = started(instance)
    assert (state.status, state.owner_password_proved) == ("committed", False), f"{state}"
    base.closed(base.accounts_of(instance.root / DATABASE_ENTRY)["ada_admin"], hashes["ada_admin"])
    print_success(f"{written}: closed")


# =============================================================================
# (c) A command that gives the instance to an owner drops the proof
# =============================================================================


def committed_with_a_proof(tmp_path, databases, checked, monkeypatch, outcome: str | None) -> base.Instance:
    instance, _hashes = scene(tmp_path, databases, checked, monkeypatch)
    confirm(instance, typed(RIGHT, Counted()))
    state, _events = started(instance)
    assert state.owner_password_proved is True, "precondition: committed with the password kept"
    record = {**record_of(instance), "owner_outcome": outcome}
    base.state_file(instance.root).write_text(json.dumps(record), encoding="utf-8")
    return instance


def test_recover_owner_drops_the_proof_even_for_the_same_account(tmp_path, databases, checked, monkeypatch):
    instance = committed_with_a_proof(tmp_path, databases, checked, monkeypatch, "error:EMAIL_TAKEN")
    base.apply_module().reset_owner_assignment(instance.root)
    record = record_of(instance)
    assert (record["owner_user_id"], record["owner_outcome"], record["owner_changed"], record[PROVED]) == (ADA_ID, None, False, False), f"the same account, to be tried again, nothing proved: {record}"
    print_success("--recover owner: the proof is dropped")


@pytest.mark.parametrize("user_id", [ADA_ID, ZOE_ID], ids=["the-same-account", "another-one"])
def test_an_owner_named_by_hand_drops_the_proof(tmp_path, databases, checked, monkeypatch, user_id):
    instance = committed_with_a_proof(tmp_path, databases, checked, monkeypatch, None)
    assert base.apply_module().record_owner_by_hand(instance.root, instance.stage_id, user_id, "sent") is True, "precondition: the restore waited for its owner"
    record = record_of(instance)
    assert (record["owner_user_id"], record["owner_outcome"], record[PROVED]) == (user_id, "sent", False), f"named by hand, nothing proved: {record}"
    print_success("by hand: the proof is dropped")


def keeps(instance: base.Instance, stage_id: str | None = None) -> bool:
    """Whether the first start would leave the owner's account its password (161-H2)."""
    ask = getattr(base.apply_module(), "owner_keeps_password", None)
    assert ask is not None, "[new] 161-H2: apply has no owner_keeps_password"
    return ask(instance.root, stage_id or instance.stage_id)


def test_the_first_start_keeps_the_password_of_the_restore_it_was_proved_for_alone(tmp_path, databases, checked, monkeypatch):
    instance = committed_with_a_proof(tmp_path, databases, checked, monkeypatch, "error:EMAIL_TAKEN")
    assert (keeps(instance), keeps(instance, base.OTHER_STAGE)) == (True, False), "that restore, no other"
    base.apply_module().reset_owner_assignment(instance.root)
    assert keeps(instance) is False, "--recover owner: a link goes out"
    print_success("its own restore, until a command")


@pytest.mark.parametrize("state", ["not-json", "not-readable", "gone"])
def test_when_the_state_cannot_tell_the_first_start_sends_the_link(tmp_path, databases, checked, monkeypatch, state):
    instance = committed_with_a_proof(tmp_path, databases, checked, monkeypatch, None)
    assert keeps(instance) is True, "precondition"
    if state == "not-json":
        base.state_file(instance.root).write_text('{"status": "comm', encoding="utf-8")
    elif state == "gone":
        base.state_file(instance.root).unlink()
    else:
        apply = base.apply_module()

        def refused_by_the_disk(*_args: Any, **_keywords: Any) -> Any:
            raise apply.RestoreStateUnreadableError("io")

        monkeypatch.setattr(apply, "_stored_state", refused_by_the_disk)
    assert keeps(instance) is False
    print_success(f"{state}: the link")


# =============================================================================
# (d) The report: which accounts have a password
# =============================================================================


def test_the_check_says_which_accounts_offered_have_a_password(tmp_path, databases, monkeypatch):
    print_section("(d) 161-H1 has_password")
    cases.owner_email_is(monkeypatch, cases.OWNER_EMAIL)
    database = cases.owner_check_copy(tmp_path, databases)
    cases.execute(database, f"UPDATE users SET hashed_password = '{NO_PASSWORD}' WHERE username = 'ada_admin'")
    _address, candidates, _conflicts = staging._owner_check(database)
    found = {candidate.username: getattr(candidate, "has_password", "<missing>") for candidate in candidates}
    assert found == {"ada_admin": False, "owen_user": True, "zoe_admin": True}, f"[new] 161-H1: {found}"
    print_success(f"{found}")


def test_a_candidate_of_a_report_written_before_reads_as_having_a_password():
    candidate = staging.OwnerCandidate(**base.ADA)
    assert getattr(candidate, "has_password", "<missing>") is True, "[new] 161-H1: the confirmation looks at the copy anyway"
    print_success("no key: true")
