"""
The owner of a restored managed instance chosen with their password, through the administrators' routes (release 1.5, lot
161-H1). Selector: ``api backup-owner-password``. The service-level contract is in
``test_services/test_backup_owner_password.py``.

1. ``POST /backup/restore/stage/{id}/confirm`` takes ``owner_password`` beside ``owner_user_id``. The right one: 202, the same
   ``RestoreStatus`` as ever, ``restore.json`` records ``owner_password_proved``. A wrong one 400 ``owner_password_wrong``; an
   account without one 409 ``owner_no_password``; an administrator who is not the instance's owner now 403
   ``owner_password_not_owner``, whatever they typed. Neither the answers nor the log repeat the password, a 422 included.
2. The limit on guessing: ten wrong passwords in fifteen minutes for one signed-in account from one address, then 429
   ``TOO_MANY_ATTEMPTS`` with ``Retry-After``, the right password included, until the oldest leaves the window. One count for the
   confirmation and, on a managed instance, for ``verify-password``: both compare the same hashes. **Nothing empties it
   before**: not a right password for another account of the backup, not a sign-in of whoever is guessing, not a new name of
   theirs. Each wrong one also counts in the sign-in's limit per address, never in the one per identifier: guessing here does
   not close the sign-in of whoever does it. What is refused for another reason is not an attempt.
3. A self-hosted instance: ``verify-password`` counts nothing, as before this lot.
4. The report's ``owner_choice`` says for each account whether it has a password (``has_password``), and whether the
   administrator who reads it may use one (``may_use_password``): the instance's owner now, nobody else. On an instance that
   records no owner, nobody: the link is the only way.

How. The fixtures of ``test_backup_restore_apply.py`` and ``test_backup_restore.py`` are imported (an app of each test holds
``backup_router``, ``get_current_user`` overridden; the data directory of the routes under ``tmp_path``; fake check threads).
The module's limiters are replaced by fresh ones of the same size on a clock only the test moves; the opened copy gets real
bcrypt hashes (cost 4) after its check. Pure; no lane server, database or network.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any

import httpx
import pytest

from backend.app.services.accounts import auth_service, login_throttle
from backend.app.services.platform.instance_backup.paths import DATABASE_ENTRY, stage_data_dir
from backend.app.utils.runtime.rate_window import SlidingWindowLimiter
from backend.test_scripts.test_api import test_backup_restore as api
from backend.test_scripts.test_api import test_backup_restore_apply as apply_api
from backend.test_scripts.test_services import test_backup_apply as base
from backend.test_scripts.test_services import test_backup_staging as cases
from backend.test_scripts.test_utils import print_section, print_success

# The fixtures of the neighbours, re-exported: ``instance`` (autouse), the real databases and archives.
instance = api.instance
databases = api.databases
head_archive = api.head_archive

LIMIT = 10
ADDRESS_LIMIT = 50
WINDOW = 15 * 60
#: The address every request of ``httpx.ASGITransport`` comes from.
ADDRESS = "127.0.0.1"
RIGHT = base.BACKUP_PASSWORD
WRONG = "161h-not-the-password-of-the-backup"
PROVED = "owner_password_proved"
#: Nobody in the backup holds this address: any of its active administrators may be chosen.
OWNER_EMAIL = "owner.161h@example.com"
#: Who confirms: the instance's owner now, and another administrator.
OWNER = SimpleNamespace(id=7, username="h1-owner", is_superuser=True, is_instance_owner=True)
OTHER_ADMIN = SimpleNamespace(id=8, username="h1-admin", is_superuser=True, is_instance_owner=False)
#: On an instance that records no owner: the administrator who holds the owner's address.
UNRECORDED = SimpleNamespace(id=9, username="h1-unrecorded", email=OWNER_EMAIL, is_superuser=True, is_instance_owner=False)


class Clock:
    def __init__(self) -> None:
        self.now = 1_000.0

    def __call__(self) -> float:
        return self.now


@dataclass
class Limits:
    """The module's limiters of one test: the password of a restore, the sign-in's two."""

    clock: Clock
    restore: SlidingWindowLimiter
    by_identifier: SlidingWindowLimiter
    by_address: SlidingWindowLimiter

    def counted(self) -> tuple[int, int]:
        """The wrong passwords counted for the owner from ``ADDRESS``, and for the address."""
        return self.restore.count((OWNER.id, ADDRESS)), self.by_address.count(ADDRESS)


@pytest.fixture(autouse=True)
def limits(monkeypatch: pytest.MonkeyPatch) -> Limits:
    monkeypatch.setenv("LIBREFOLIO_LOGIN_LIMIT", "on")
    monkeypatch.setattr(auth_service, "BCRYPT_ROUNDS", 4)
    clock = Clock()
    found = Limits(clock, *(SlidingWindowLimiter(size, WINDOW, clock=clock) for size in (LIMIT, LIMIT, ADDRESS_LIMIT)))
    monkeypatch.setattr(login_throttle, "LOGIN_BY_IDENTIFIER", found.by_identifier)
    monkeypatch.setattr(login_throttle, "LOGIN_BY_ADDRESS", found.by_address)
    # Before the lot the module has no such limiter: the case then fails on what the routes answer, not here.
    monkeypatch.setattr(login_throttle, "RESTORE_BY_ACCOUNT", found.restore, raising=False)
    return found


@dataclass
class Check:
    """A finished check of a backup whose accounts all have the password ``RIGHT``."""

    root: Any
    stage_id: str
    ids: dict[str, int]
    hashes: dict[str, str]

    @property
    def copy(self) -> Any:
        return stage_data_dir(self.root, self.stage_id) / DATABASE_ENTRY

    async def confirm(self, password: str | None = RIGHT, *, name: str = "ada_admin", user: SimpleNamespace = OWNER, **body: Any) -> httpx.Response:
        sent = {"owner_user_id": self.ids[name], **({} if password is None else {"owner_password": password}), **body}
        return await api.call("POST", apply_api.CONFIRM.format(stage_id=self.stage_id), user=user, json=sent)

    async def verify(self, password: str, *, name: str = "ada_admin", user: SimpleNamespace = OWNER) -> httpx.Response:
        return await api.call("POST", f"{api.STAGE}/{self.stage_id}/verify-password", user=user, json={"username": name, "password": password})

    def record(self) -> dict[str, Any] | None:
        path = apply_api.state_path(self.root)
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


async def a_check(instance: api.Instance, archive: Any, monkeypatch: pytest.MonkeyPatch, profile: str = "managed") -> Check:
    apply_api.owner_setting(monkeypatch, profile, OWNER_EMAIL)
    stage_id = await apply_api.checked(archive)
    copy = stage_data_dir(instance.root, stage_id) / DATABASE_ENTRY
    hashes = base.with_backup_passwords(copy)
    return Check(root=instance.root, stage_id=stage_id, ids={name: row["id"] for name, row in base.accounts_of(copy).items()}, hashes=hashes)


def code_of(response: httpx.Response) -> tuple[int, Any]:
    detail = response.json().get("detail")
    return response.status_code, detail.get("code") if isinstance(detail, dict) else detail


# =============================================================================
# 1. The confirmation
# =============================================================================


@pytest.mark.asyncio
async def test_the_owner_confirms_with_the_password_of_the_account_they_choose(instance, head_archive, monkeypatch, limits):
    print_section("161-H1: the right password")
    check = await a_check(instance, head_archive, monkeypatch)
    with base.logs() as events:
        response = await check.confirm()
    assert response.status_code == 202, f"[new] 161-H1: confirmed: {api.shown(response)}"
    assert set(response.json()) == apply_api.STATUS_FIELDS, f"the answer gains nothing: {sorted(response.json())}"
    record = check.record()
    assert (record["owner_user_id"], record["owner_outcome"], record[PROVED]) == (check.ids["ada_admin"], None, True), f"{record}"
    written = apply_api.state_path(instance.root).read_text(encoding="utf-8")
    for text in (RIGHT, check.hashes["ada_admin"]):
        assert not [where for where, said in (("the state", written), ("the answer", response.text), ("the log", repr(events))) if text in said], "neither the password nor its hash is anywhere"
    assert limits.counted() == (0, 0), "a right password is no attempt"
    print_success("202, proved")


@pytest.mark.asyncio
async def test_a_wrong_password_is_400_confirms_nothing_and_the_next_try_may_be_right(instance, head_archive, monkeypatch, limits):
    print_section("161-H1: a wrong password")
    check = await a_check(instance, head_archive, monkeypatch)
    with base.logs() as events:
        response = await check.confirm(WRONG)
    assert code_of(response) == (400, "owner_password_wrong"), f"[new] 161-H1: {api.shown(response)}"
    assert check.record() is None, "nothing is confirmed"
    assert WRONG not in response.text + repr(events), "what was typed is not repeated"
    assert limits.counted() == (1, 1), f"one attempt, for the person and for the address: {limits.counted()}"
    assert (await check.confirm()).status_code == 202, "the check still stands: the right password confirms"
    print_success("400 owner_password_wrong, then 202")


@pytest.mark.asyncio
async def test_an_account_that_signs_in_only_from_a_provider_is_409(instance, head_archive, monkeypatch, limits):
    check = await a_check(instance, head_archive, monkeypatch)
    cases.execute(check.copy, f"UPDATE users SET hashed_password = '{auth_service.NO_PASSWORD}' WHERE username = 'ada_admin'")
    response = await check.confirm()
    assert (code_of(response), check.record(), limits.counted()) == ((409, "owner_no_password"), None, (0, 0)), f"[new] 161-H1: {api.shown(response)}, {limits.counted()}"
    print_success("409 owner_no_password")


@pytest.mark.asyncio
async def test_another_administrator_is_403_with_any_password_and_confirms_without(instance, head_archive, monkeypatch, limits):
    print_section("161-H1: not the owner now")
    check = await a_check(instance, head_archive, monkeypatch)
    answers = [await check.confirm(password, user=OTHER_ADMIN) for password in (RIGHT, WRONG)]
    assert [code_of(answer) for answer in answers] == [(403, "owner_password_not_owner")] * 2, f"[new] 161-H1: {[api.shown(answer) for answer in answers]}"
    assert answers[0].text == answers[1].text, "the answer does not tell a right password from a wrong one"
    assert (check.record(), limits.restore.count((OTHER_ADMIN.id, ADDRESS)), limits.by_address.count(ADDRESS)) == (None, 0, 0), "nothing confirmed, no attempt counted"
    response = await check.confirm(None, user=OTHER_ADMIN)
    assert response.status_code == 202 and check.record()[PROVED] is False, f"without a password, the confirmation of before: {api.shown(response)}"
    print_success("403 owner_password_not_owner; without, 202")


@pytest.mark.asyncio
@pytest.mark.parametrize("password", ["", "x" * 1025, 5], ids=["empty", "too-long", "not-a-text"])
async def test_a_password_out_of_shape_is_422_and_is_not_repeated(instance, head_archive, monkeypatch, limits, password):
    check = await a_check(instance, head_archive, monkeypatch)
    response = await check.confirm(password)
    assert response.status_code == 422 and "x" * 40 not in response.text, f"{response.status_code}"
    assert [tuple(error["loc"]) for error in response.json()["detail"]] == [("body", "owner_password")], f"[new] 161-H1: about the password alone: {response.text[:400]}"
    assert (check.record(), limits.counted()) == (None, (0, 0))
    print_success("422")


# =============================================================================
# 2. The limit on guessing
# =============================================================================


@pytest.mark.asyncio
async def test_the_eleventh_attempt_is_429_the_right_password_included_until_the_window_ends(instance, head_archive, monkeypatch, limits):
    print_section("161-H1: ten wrong passwords")
    check = await a_check(instance, head_archive, monkeypatch)
    answers = [code_of(await check.confirm(WRONG)) for _ in range(LIMIT)]
    assert answers == [(400, "owner_password_wrong")] * LIMIT, f"[new] 161-H1: {answers}"
    limits.clock.now += 60
    for password in (WRONG, RIGHT):
        response = await check.confirm(password)
        assert (code_of(response), response.headers.get("retry-after")) == ((429, "TOO_MANY_ATTEMPTS"), str(WINDOW - 60)), f"{api.shown(response)} {response.headers.get('retry-after')}"
    assert (limits.counted(), check.record()) == ((LIMIT, LIMIT), None), "a refused attempt is not counted, nothing confirmed"
    limits.clock.now += WINDOW - 60
    assert (await check.confirm()).status_code == 202, "the window over, the right password confirms"
    print_success("429 with Retry-After, then 202")


@pytest.mark.asyncio
async def test_a_right_password_for_another_account_gives_no_fresh_tries(instance, head_archive, monkeypatch, limits):
    """Who knows one password of the backup cannot use it between guesses at another account's."""
    print_section("161-H1: nothing empties the count")
    check = await a_check(instance, head_archive, monkeypatch)
    assert [code_of(await check.confirm(WRONG))[0] for _ in range(LIMIT - 1)] == [400] * (LIMIT - 1), "[new] 161-H1: nine wrong ones"
    known = await check.verify(RIGHT, name="zoe_admin")
    assert (known.status_code, known.json()) == (200, {"matches": True, "reason": None}), f"{api.shown(known)}"
    assert limits.counted() == (LIMIT - 1, LIMIT - 1), f"the nine still count: {limits.counted()}"
    assert code_of(await check.confirm(WRONG)) == (400, "owner_password_wrong"), "the tenth is still looked at"
    assert code_of(await check.confirm(WRONG)) == (429, "TOO_MANY_ATTEMPTS"), "and it was the last one"
    print_success("nine, a right one elsewhere, one more, 429")


@pytest.mark.asyncio
async def test_the_confirmation_and_the_check_of_a_password_share_one_count(instance, head_archive, monkeypatch, limits):
    check = await a_check(instance, head_archive, monkeypatch)
    for turn in range(LIMIT):
        response = await (check.verify(WRONG) if turn % 2 else check.confirm(WRONG))
        assert response.status_code == (200 if turn % 2 else 400), f"{turn}: {api.shown(response)}"
    assert limits.counted() == (LIMIT, LIMIT), f"[new] 161-H1: every wrong one counts, wherever it was typed: {limits.counted()}"
    confirmed, verified = await check.confirm(RIGHT), await check.verify(RIGHT)
    assert [code_of(answer) for answer in (confirmed, verified)] == [(429, "TOO_MANY_ATTEMPTS")] * 2, f"{api.shown(confirmed)}, {api.shown(verified)}"
    assert verified.headers.get("retry-after") == str(WINDOW), "with the wait"
    print_success("five and five, then 429 on both")


@pytest.mark.asyncio
async def test_a_sign_in_or_a_new_name_of_whoever_guesses_gives_no_fresh_tries_and_guessing_does_not_close_the_sign_in(instance, head_archive, monkeypatch, limits):
    check = await a_check(instance, head_archive, monkeypatch)
    for _ in range(LIMIT):
        assert (await check.confirm(WRONG)).status_code == 400, "[new] 161-H1"
    assert login_throttle.refusal(OWNER.username, ADDRESS) is None, "their own sign-in is not refused"
    # What a sign-in that succeeds does (``auth.py``): its attempt given back, the failures of the name forgotten.
    assert login_throttle.check_password(OWNER.username, ADDRESS, lambda: True) is True
    login_throttle.record_success(OWNER.username, ADDRESS)
    renamed = SimpleNamespace(**{**vars(OWNER), "username": "h1-owner-renamed"})
    assert [code_of(await check.confirm(RIGHT, user=user)) for user in (OWNER, renamed)] == [(429, "TOO_MANY_ATTEMPTS")] * 2, "still refused after a sign-in, and under a new name"
    print_success("429 all the same; the sign-in stays open")


@pytest.mark.asyncio
async def test_the_limit_of_the_address_counts_here_too(instance, head_archive, monkeypatch, limits):
    """Fifty failures from one address, whoever made them: the attempt is refused before any password is compared."""
    check = await a_check(instance, head_archive, monkeypatch)
    for _ in range(ADDRESS_LIMIT):
        limits.by_address.hit(ADDRESS)
    response = await check.confirm()
    assert (code_of(response), limits.restore.count((OWNER.id, ADDRESS)), check.record()) == ((429, "TOO_MANY_ATTEMPTS"), 0, None), f"[new] 161-H1: {api.shown(response)}"
    print_success("429 of the address")


@pytest.mark.asyncio
async def test_what_is_refused_for_another_reason_is_no_attempt(instance, head_archive, monkeypatch, limits):
    check = await a_check(instance, head_archive, monkeypatch)
    cases.execute(check.copy, f"UPDATE users SET hashed_password = '{auth_service.NO_PASSWORD}' WHERE username = 'zoe_admin'")
    answers = {
        "nobody chosen": await check.confirm(WRONG, owner_user_id=None),
        "not offered": await check.confirm(WRONG, name="bob_user"),
        "verify: no such administrator": await check.verify(WRONG, name="nobody_here"),
        "verify: no password": await check.verify(WRONG, name="zoe_admin"),
    }
    assert {why: code_of(answer) if answer.status_code != 200 else answer.json()["reason"] for why, answer in answers.items()} == {
        "nobody chosen": (409, "owner_choice_required"),
        "not offered": (409, "owner_choice_invalid"),
        "verify: no such administrator": (404, "restore_admin_not_found"),
        "verify: no password": "no_password",
    }, f"[new] 161-H1: {({why: api.shown(answer) for why, answer in answers.items()})}"
    assert limits.counted() == (0, 0), f"nothing was guessed: {limits.counted()}"
    print_success("no attempt counted")


@pytest.mark.asyncio
async def test_with_the_limit_off_a_password_is_only_compared(instance, head_archive, monkeypatch, limits):
    monkeypatch.setenv("LIBREFOLIO_LOGIN_LIMIT", "off")
    check = await a_check(instance, head_archive, monkeypatch)
    assert {code_of(await check.confirm(WRONG)) for _ in range(LIMIT + 2)} == {(400, "owner_password_wrong")}, "[new] 161-H1"
    assert limits.counted() == (0, 0) and (await check.confirm()).status_code == 202
    print_success("off: nothing counted")


# =============================================================================
# 3. A self-hosted instance, as before
# =============================================================================


@pytest.mark.asyncio
async def test_a_self_hosted_instance_checks_a_password_without_a_limit_and_refuses_one_at_the_confirmation(instance, head_archive, monkeypatch, limits):
    check = await a_check(instance, head_archive, monkeypatch, "selfhosted")
    answers = [await check.verify(WRONG) for _ in range(LIMIT + 2)]
    assert [(answer.status_code, answer.json()["matches"]) for answer in answers] == [(200, False)] * (LIMIT + 2), "a guard: as before this lot"
    for body in ({}, {"owner_user_id": None}):
        response = await check.confirm(RIGHT, **body)
        assert code_of(response) == (400, "owner_choice_not_applicable"), f"[new] 161-H1: refused, not ignored: {api.shown(response)}"
    assert (limits.counted(), check.record()) == ((0, 0), None), f"{limits.counted()}"
    assert (await apply_api.confirm(check.stage_id, user=OWNER)).status_code == 202, "without a body, confirmed as ever"
    print_success("selfhosted: as before")


# =============================================================================
# 4. The report
# =============================================================================


@pytest.mark.asyncio
async def test_the_report_says_who_has_a_password_and_who_may_use_it(instance, databases, tmp_path, monkeypatch):
    print_section("161-H1: the owner's choice in the report")
    archive, _described = cases.backup_with_accounts(tmp_path / "backup", databases, cases.OWNER_ACCOUNTS)
    apply_api.owner_setting(monkeypatch, "managed", cases.OWNER_EMAIL)
    stage_id = await apply_api.checked(archive)
    found = {}
    for user in (OWNER, OTHER_ADMIN):
        response = await api.poll(stage_id, user=user)
        assert response.status_code == 200, api.shown(response)
        choice = response.json()["report"]["owner_choice"]
        found[user.username] = choice.get("may_use_password", "<missing>")
        assert {candidate["username"]: candidate.get("has_password", "<missing>") for candidate in choice["candidates"]} == dict.fromkeys(cases.CANDIDATES_WITH_OWNER, True), f"[new] 161-H1: {choice['candidates']}"
    assert found == {OWNER.username: True, OTHER_ADMIN.username: False}, f"[new] 161-H1: the owner now, nobody else: {found}"
    print_success(f"{found}")


@pytest.mark.asyncio
async def test_with_no_owner_recorded_the_link_is_the_only_way(instance, head_archive, monkeypatch, limits):
    """An instance that records no owner: to hold the owner's address is not enough to use a password of the backup. The report
    does not offer it, the confirmation refuses it, and without it the confirmation goes on as before, with the link."""
    print_section("161-H6: no owner recorded")
    check = await a_check(instance, head_archive, monkeypatch)
    choice = (await api.poll(check.stage_id, user=UNRECORDED)).json()["report"]["owner_choice"]
    assert (choice["owner_email"], choice["may_use_password"]) == (OWNER_EMAIL, False), f"the owner is chosen, without a password: {choice}"
    answers = [await check.confirm(password, user=UNRECORDED) for password in (RIGHT, WRONG)]
    assert [code_of(answer) for answer in answers] == [(403, "owner_password_not_owner")] * 2, f"{[api.shown(answer) for answer in answers]}"
    assert (check.record(), limits.restore.count((UNRECORDED.id, ADDRESS)), limits.by_address.count(ADDRESS)) == (None, 0, 0), "nothing confirmed, no attempt counted"
    response = await check.confirm(None, user=UNRECORDED)
    assert response.status_code == 202, f"without a password, confirmed: {api.shown(response)}"
    record = check.record()
    assert (record["owner_user_id"], record[PROVED]) == (check.ids["ada_admin"], False), f"the account chosen, by the link: {record}"
    print_success("not offered, 403, then 202 by the link")


def test_the_contract_names_the_password_and_the_new_refusals():
    schema = api.restore_app(OWNER).openapi()
    body = schema["components"]["schemas"]["RestoreConfirmRequest"]["properties"]
    assert "owner_password" in body, f"[new] 161-H1: {sorted(body)}"
    responses = schema["paths"][apply_api.CONFIRM]["post"]["responses"]
    codes = {"400": "owner_password_wrong", "403": "owner_password_not_owner", "409": "owner_no_password", "429": "TOO_MANY_ATTEMPTS"}
    missing = {status: code for status, code in codes.items() if code not in responses.get(status, {}).get("description", "")}
    assert missing == {}, f"[new] 161-H1: the confirmation does not name {missing}"
    verify = schema["paths"][f"{api.STAGE}/{{stage_id}}/verify-password"]["post"]["responses"]
    assert "TOO_MANY_ATTEMPTS" in verify.get("429", {}).get("description", ""), f"[new] 161-H1: {sorted(verify)}"
    print_success("the schema names them")
