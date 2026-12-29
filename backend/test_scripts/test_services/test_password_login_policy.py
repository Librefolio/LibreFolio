"""Who may use a password, and accounts that have none (lot OD-1, plan 06_oidcAccess of release 1.5).

An account born from an external sign-in provider has no password. Its ``users.hashed_password`` holds the marker
``auth_service.NO_PASSWORD`` instead of a hash. The contract pinned here:

1. **The marker.** ``has_password`` is False for it and True for every hash, the unusable one included (an account
   waiting for its setup, an owner after a restore: they go through their link). No password opens the marker, the marker
   itself neither; checking one costs one bcrypt check, as for any account, and logs nothing: the time and the log do not
   tell which accounts have no password.
2. **The mode in force.** ``password_login_state`` says which mode was chosen, which one counts and why: the variable
   always wins; without a provider the saved setting does not count; a saved ``off`` stays ``off`` whoever can still come
   in, but in the managed profile, where it always counts as ``admins``. A mode that cannot be read is ``admins``.
3. **The API.** A password that is closed for its account is, at the sign-in, a wrong password: same answer, same bcrypt
   check, a failure for the limit. Password change, reset link and registration answer ``PASSWORD_LOGIN_CLOSED``; a
   refused link or invitation is not spent; the password still confirms who changes the email.
   The link of an owner a command created (``backup pending --recover new_owner``) opens a managed instance even there.
4. **The setting.** Hidden without a provider; three choices are refused with a code; an administrator reads what counts
   and who each choice would leave without a way in.

A private database and the server's app in this process (``httpx.ASGITransport``): the variables are this process's.
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator, Awaitable, Iterator
from pathlib import Path
from typing import Any

import bcrypt
import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool
from sqlmodel import SQLModel
from structlog.testing import capture_logs

from backend.app.api.v1.auth import SESSION_COOKIE_NAME
from backend.app.config import API_V1_PREFIX
from backend.app.db.models import GlobalSetting, User, UserIdentity
from backend.app.db.session import get_session_generator
from backend.app.services.accounts import auth_service, instance_owner, login_throttle, password_login, registration_service, settings_service, user_service
from backend.app.services.email import verification
from backend.app.services.email.messages import EmailContent
from backend.app.utils.datetime_utils import utcnow

PASSWORD = "Correct-Horse-9!"
NEW_PASSWORD = "Another-Battery-7!"
KEY = "password_login"
ISSUER = "https://auth.casa.example"


@pytest.fixture(autouse=True)
def cheap_bcrypt(monkeypatch: pytest.MonkeyPatch) -> None:
    """Hashes of the lowest cost: what is pinned is that a check happens, never how long it takes."""
    monkeypatch.setattr(auth_service, "BCRYPT_ROUNDS", 4)
    auth_service._dummy_password_hash.cache_clear()
    yield
    auth_service._dummy_password_hash.cache_clear()


@pytest.fixture
def checks(monkeypatch: pytest.MonkeyPatch) -> list[bytes]:
    """The hashes ``bcrypt.checkpw`` is asked about, in order; the check itself is the real one."""
    asked: list[bytes] = []
    real = bcrypt.checkpw

    def recording(password: bytes, hashed: bytes) -> bool:
        asked.append(hashed)
        return real(password, hashed)

    monkeypatch.setattr(auth_service.bcrypt, "checkpw", recording)
    return asked


# =============================================================================
# 1. THE MARKER
# =============================================================================


def test_has_password_tells_the_marker_from_every_hash() -> None:
    assert auth_service.NO_PASSWORD.startswith("!"), "no bcrypt hash starts with it"
    assert auth_service.has_password(auth_service.NO_PASSWORD) is False
    assert auth_service.has_password(auth_service.hash_password(PASSWORD)) is True
    assert auth_service.has_password(auth_service.unusable_password_hash()) is True, "an account that goes through its link"


@pytest.mark.parametrize("verify", ["verify_password", "verify_password_or_dummy"])
@pytest.mark.parametrize("typed", [PASSWORD, "", "!oidc"], ids=["a-password", "nothing", "the-marker-itself"])
def test_no_password_opens_the_marker_and_the_check_costs_one_bcrypt(checks: list[bytes], verify: str, typed: str) -> None:
    dummy = auth_service._dummy_password_hash().encode()
    with capture_logs() as logs:
        assert getattr(auth_service, verify)(typed, auth_service.NO_PASSWORD) is False
    assert checks == [dummy], f"one check against the dummy hash, as for an unknown account: {checks}"
    assert logs == [], f"nothing in the log tells an account without a password: {logs}"


@pytest.mark.parametrize("stored", ["dummy", "none"])
def test_the_dummy_hash_opens_nothing_even_to_its_own_password(monkeypatch: pytest.MonkeyPatch, stored: str) -> None:
    """The check against the dummy hash is there for its time only: its answer never counts."""
    monkeypatch.setattr(auth_service.bcrypt, "checkpw", lambda password, hashed: True)
    assert auth_service.verify_password_or_dummy(PASSWORD, auth_service.NO_PASSWORD if stored == "dummy" else None) is False


def test_a_real_hash_is_still_checked_as_before(checks: list[bytes]) -> None:
    hashed: Any = auth_service.hash_password(PASSWORD)
    assert auth_service.verify_password(PASSWORD, hashed) is True
    assert auth_service.verify_password("wrong", hashed) is False
    assert checks == [hashed.encode()] * 2


# =============================================================================
# 2. THE MODE IN FORCE
# =============================================================================


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for name in list(os.environ):
        if name.startswith(("LIBREFOLIO_OIDC_", "LIBREFOLIO_ADMIN_")) or name in ("LIBREFOLIO_PASSWORD_LOGIN", "LIBREFOLIO_PROFILE", "LIBREFOLIO_REGISTRATION", "LIBREFOLIO_MAX_USERS", "LIBREFOLIO_BLOCKED", "LIBREFOLIO_AWAIT_RESTORE"):
            monkeypatch.delenv(name)
    monkeypatch.setenv("LIBREFOLIO_TEST_MODE", "1")
    monkeypatch.setenv("LIBREFOLIO_TEST_DATA_DIR", str(tmp_path / "data"))
    password_login._report_invalid.cache_clear()


@pytest_asyncio.fixture
async def engine(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    private = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'policy.db'}", poolclass=NullPool)
    try:
        async with private.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(private) as session:
            await settings_service.initialize_global_settings(session)
        yield private
    finally:
        await private.dispose()


@pytest.fixture
def provider(monkeypatch: pytest.MonkeyPatch) -> None:
    """A provider is configured: ``ISSUER``."""
    for name, value in {"LIBREFOLIO_OIDC_ISSUER": ISSUER, "LIBREFOLIO_OIDC_CLIENT_ID": "librefolio", "LIBREFOLIO_PUBLIC_URL": "https://soldi.casa.example"}.items():
        monkeypatch.setenv(name, value)


async def _add(engine: AsyncEngine, username: str, *, admin: bool = False, active: bool = True, password: str | None = PASSWORD) -> int:
    hashed = auth_service.NO_PASSWORD if password is None else auth_service.hash_password(password)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        user = User(username=username, email=f"{username}@zq-policy.example.com", hashed_password=hashed, is_active=active, is_superuser=admin)
        session.add(user)
        await session.commit()
    return user.id


async def _link(engine: AsyncEngine, user_id: int, *, issuer: str = ISSUER, signed_in: bool = True) -> None:
    async with AsyncSession(engine) as session:
        session.add(UserIdentity(user_id=user_id, issuer=issuer, subject=f"subject-of-{user_id}", last_login_at=utcnow() if signed_in else None))
        await session.commit()


async def _store(engine: AsyncEngine, value: str) -> None:
    """The saved setting, written as a restored backup brings it: past the guards of a save."""
    async with AsyncSession(engine) as session:
        (await session.get(GlobalSetting, KEY)).value = value
        await session.commit()


async def _stored(engine: AsyncEngine) -> str:
    async with AsyncSession(engine) as session:
        return (await session.get(GlobalSetting, KEY)).value


async def _state(engine: AsyncEngine) -> password_login.PasswordLoginState:
    async with AsyncSession(engine) as session:
        return await password_login.password_login_state(session)


def _summary(state: password_login.PasswordLoginState) -> tuple[str, str, str, bool]:
    return state.chosen, state.mode, state.reason, state.locked


@pytest.mark.asyncio
@pytest.mark.parametrize("stored", ["on", "admins", "off"])
async def test_without_a_provider_the_saved_setting_does_not_count(engine: AsyncEngine, stored: str) -> None:
    await _store(engine, stored)
    assert _summary(await _state(engine)) == (stored, "on", "no_provider", False)


@pytest.mark.asyncio
@pytest.mark.parametrize("stored", ["on", "admins"])
async def test_with_a_provider_the_saved_setting_counts(engine: AsyncEngine, provider: None, stored: str) -> None:
    await _store(engine, stored)
    assert _summary(await _state(engine)) == (stored, stored, "setting", False)


@pytest.mark.asyncio
async def test_a_saved_off_stays_off_even_when_no_administrator_can_come_in(engine: AsyncEngine, provider: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """After a restore, or with another address of the provider: nothing reopens a door by itself, the operator does."""
    await _store(engine, "off")
    in_force = ("off", "off", "setting", False)
    assert _summary(await _state(engine)) == in_force, "nobody is linked"

    anna = await _add(engine, "anna", admin=True)
    await _link(engine, anna, issuer="https://old.casa.example")
    assert _summary(await _state(engine)) == in_force, "the only link is to an earlier provider"
    async with AsyncSession(engine) as session:
        assert not await password_login.password_allowed(session, is_superuser=True), "not even an administrator's password"

    monkeypatch.setenv("LIBREFOLIO_PASSWORD_LOGIN", "on")
    assert _summary(await _state(engine)) == ("on", "on", "variable", True), "the way back in"


@pytest.mark.asyncio
async def test_a_saved_off_never_counts_in_the_managed_profile(engine: AsyncEngine, provider: None, monkeypatch: pytest.MonkeyPatch) -> None:
    await _store(engine, "off")
    await _link(engine, await _add(engine, "anna", admin=True))
    assert (await _state(engine)).mode == "off", "barrier: off counts elsewhere"
    monkeypatch.setenv("LIBREFOLIO_PROFILE", "managed")
    assert _summary(await _state(engine)) == ("off", "admins", "managed", False)


@pytest.mark.asyncio
@pytest.mark.parametrize("value", ["on", "admins", "off"])
@pytest.mark.parametrize("issuer", [None, ISSUER], ids=["no-provider", "provider"])
async def test_the_variable_always_wins(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch, issuer: str | None, value: str) -> None:
    if issuer:
        monkeypatch.setenv("LIBREFOLIO_OIDC_ISSUER", issuer)
    await _store(engine, "admins" if value == "on" else "on")
    monkeypatch.setenv("LIBREFOLIO_PASSWORD_LOGIN", value)
    assert _summary(await _state(engine)) == (value, value, "variable", True)


@pytest.mark.asyncio
async def test_what_cannot_be_read_leaves_the_door_to_administrators_only_and_never_raises(engine: AsyncEngine, provider: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """The start stops on these variables: seen later, they close to members and keep a way in."""
    await _store(engine, "maybe")
    assert _summary(await _state(engine)) == ("on", "admins", "invalid", False)
    await _store(engine, "admins")
    monkeypatch.setenv("LIBREFOLIO_OIDC_ISSUER", "not an address")
    assert _summary(await _state(engine)) == ("admins", "admins", "setting", False), "a provider is meant: the saved setting counts"
    monkeypatch.setenv("LIBREFOLIO_PASSWORD_LOGIN", "false")
    password_login._report_invalid.cache_clear()
    with capture_logs() as logs:
        assert _summary(await _state(engine)) == ("on", "admins", "invalid", True)
    assert logs, "the variable is reported"
    assert "password_login=" not in str(logs), "the saved setting is good: only the variable is reported"


def test_who_may_use_a_password_in_each_mode() -> None:
    allowed = {mode: (password_login.may_use_password(mode, is_superuser=True), password_login.may_use_password(mode, is_superuser=False)) for mode in ("on", "admins", "off")}
    assert allowed == {"on": (True, True), "admins": (True, False), "off": (False, False)}


# =============================================================================
# 3. THE API
# =============================================================================


@pytest.fixture
def app(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> Iterator[FastAPI]:
    """The server's own app, in this process, whose every request reads and writes the private database."""
    from backend.app.main import app as main_app  # noqa: PLC0415 — the server's own app, imported by the fixture that needs it

    async def private_session() -> AsyncIterator[AsyncSession]:
        async with AsyncSession(engine, expire_on_commit=False) as session:
            yield session

    monkeypatch.setitem(main_app.dependency_overrides, get_session_generator, private_session)
    yield main_app


async def _request(app: FastAPI, method: str, path: str, *, session: dict[str, str] | None = None, json: object = None) -> httpx.Response:
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://librefolio.test") as client:
        return await client.request(method, f"{API_V1_PREFIX}{path}", headers=session or {}, json=json, timeout=30)


def _login(app: FastAPI, username: str, password: str = PASSWORD) -> Awaitable[httpx.Response]:
    return _request(app, "POST", "/auth/login", json={"username": username, "password": password})


def _session_of(user_id: int) -> dict[str, str]:
    """A session of the account, whichever way it came in."""
    return {"Cookie": f"{SESSION_COOKIE_NAME}={auth_service.create_jwt_token(user_id, 1, 0)}"}


def _code(response: httpx.Response) -> object:
    detail = response.json().get("detail")
    return detail.get("error_code") if isinstance(detail, dict) else detail


@pytest.mark.asyncio
@pytest.mark.parametrize("who", ["no-password", "unknown", "wrong-password"])
async def test_an_account_without_a_password_answers_the_login_as_any_other(app: FastAPI, engine: AsyncEngine, checks: list[bytes], who: str) -> None:
    username = f"zq-{who}"
    if who != "unknown":
        await _add(engine, username, password=None if who == "no-password" else "Another-Horse-9!")
    checks.clear()
    with capture_logs() as logs:
        response = await _login(app, username)
    assert (response.status_code, response.json()["detail"], len(checks)) == (401, "Invalid credentials", 1)
    assert SESSION_COOKIE_NAME not in response.cookies
    assert not [line for line in logs if "verification" in line["event"].lower()], f"no line about a hash that cannot be read: {logs}"


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["admins", "off"])
async def test_a_closed_password_gets_the_answer_and_the_cost_of_a_wrong_one(app: FastAPI, engine: AsyncEngine, provider: None, checks: list[bytes], monkeypatch: pytest.MonkeyPatch, mode: str) -> None:
    bruno = await _add(engine, "bruno")
    await _add(engine, "carla", active=False)
    anna = await _add(engine, "anna", admin=True)
    monkeypatch.setenv("LIBREFOLIO_PASSWORD_LOGIN", mode)
    counted: list[bool] = []
    real = login_throttle.check_password
    monkeypatch.setattr(login_throttle, "check_password", lambda identifier, address, verify: counted.append(real(identifier, address, verify)) or counted[-1])

    checks.clear()
    right, wrong, inactive = await _login(app, "bruno"), await _login(app, "bruno", "wrong"), await _login(app, "carla")
    assert (right.status_code, right.json()) == (wrong.status_code, wrong.json()) == (inactive.status_code, inactive.json()) == (401, {"detail": "Invalid credentials"})
    assert len(checks) == 3 and counted == [False] * 3, "one bcrypt check each, and each a failure for the limit"
    async with AsyncSession(engine) as session:
        assert (await session.get(User, bruno)).login_count == 0
    admin = await _login(app, "anna")
    assert (admin.status_code == 200) is (mode == "admins"), admin.text
    assert (await _request(app, "GET", "/auth/me", session=_session_of(anna))).status_code == 200, "a session already open goes on"


@pytest.mark.asyncio
async def test_the_password_change_is_closed_with_the_door_and_nothing_is_counted(app: FastAPI, engine: AsyncEngine, provider: None, checks: list[bytes], monkeypatch: pytest.MonkeyPatch) -> None:
    bruno, anna = await _add(engine, "bruno"), await _add(engine, "anna", admin=True)
    body = {"current_password": PASSWORD, "new_password": NEW_PASSWORD}
    monkeypatch.setenv("LIBREFOLIO_PASSWORD_LOGIN", "admins")
    checks.clear()
    refused = await _request(app, "POST", "/auth/change-password", session=_session_of(bruno), json=body)
    assert (refused.status_code, _code(refused), checks) == (403, "PASSWORD_LOGIN_CLOSED", [])
    changed = await _request(app, "POST", "/auth/change-password", session=_session_of(anna), json=body)
    assert changed.status_code == 200, changed.text


@pytest.mark.asyncio
async def test_a_closed_password_still_confirms_who_changes_the_email(app: FastAPI, engine: AsyncEngine, provider: None, monkeypatch: pytest.MonkeyPatch) -> None:
    bruno = await _add(engine, "bruno")
    monkeypatch.setenv("LIBREFOLIO_PASSWORD_LOGIN", "off")
    answer = await _request(app, "PUT", "/auth/profile", session=_session_of(bruno), json={"email": "bruno.new@zq-policy.example.com", "current_password": PASSWORD})
    assert answer.status_code == 200, answer.text


@pytest.mark.asyncio
async def test_a_reset_link_is_refused_and_kept_while_the_password_is_closed(app: FastAPI, engine: AsyncEngine, provider: None, monkeypatch: pytest.MonkeyPatch) -> None:
    bruno = await _add(engine, "bruno", password=None)
    async with AsyncSession(engine) as session:
        token = (await user_service.create_password_reset(session, await session.get(User, bruno))).token
        await session.commit()
    body = {"token": token, "new_password": NEW_PASSWORD}

    monkeypatch.setenv("LIBREFOLIO_PASSWORD_LOGIN", "admins")
    refused = await _request(app, "POST", "/auth/password-reset", json=body)
    assert (refused.status_code, _code(refused)) == (403, "PASSWORD_LOGIN_CLOSED")
    unknown = await _request(app, "POST", "/auth/password-reset", json={**body, "token": "x" * len(token)})
    assert (unknown.status_code, _code(unknown)) == (400, "TOKEN_INVALID"), "only a valid link learns the rule"

    monkeypatch.setenv("LIBREFOLIO_PASSWORD_LOGIN", "on")
    assert (await _request(app, "POST", "/auth/password-reset", json=body)).status_code == 200, "the refused link was not spent"
    assert (await _login(app, "bruno", NEW_PASSWORD)).status_code == 200, "a password overwrites the marker"


@pytest.mark.asyncio
async def test_the_link_of_a_new_owner_signs_in_with_the_password_door_closed(app: FastAPI, engine: AsyncEngine, provider: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """A backup brings ``password_login`` saved ``off`` to a managed instance, and ``backup pending --recover new_owner``
    creates the owner: a managed instance reads that ``off`` as administrators only, so its link sets a password, which opens."""
    address = "owner@zq-policy.example.com"
    for name, value in {"LIBREFOLIO_PROFILE": "managed", "LIBREFOLIO_ADMIN_EMAIL": address}.items():
        monkeypatch.setenv(name, value)
    await _store(engine, "off")
    await _add(engine, "bruno")
    state = await _state(engine)
    assert (state.mode, state.reason) == ("admins", "managed"), "barrier: the saved off is read as administrators only"
    assert (await _login(app, "bruno")).status_code == 401, "barrier: the door is closed to the others"
    monkeypatch.setattr(user_service, "_recorded_owner", user_service._recorded_owner)  # put back after the test
    sent: list[str] = []

    async def deliver(content: EmailContent, *, to: str, user_id: int | None = None) -> None:
        sent.append(content.text)

    monkeypatch.setattr(instance_owner, "send_email", deliver)
    for name, value in {"LIBREFOLIO_SMTP_HOST": "smtp.zq-policy.example.com", "LIBREFOLIO_SMTP_FROM": "LibreFolio <noreply@example.com>"}.items():
        monkeypatch.setenv(name, value)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        await instance_owner.create_owner_and_send_reset(session, None)
    token = next(line for line in sent[0].splitlines() if line.startswith("http")).split("token=", 1)[1]

    assert (await _request(app, "POST", "/auth/password-reset", json={"token": token, "new_password": NEW_PASSWORD})).status_code == 200
    assert (await _login(app, address, NEW_PASSWORD)).status_code == 200


def _registration(username: str, invite: str | None = None) -> dict[str, object]:
    return {"username": username, "email": f"{username}@zq-policy.example.com", "password": PASSWORD, "invite_token": invite}


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["admins", "off"])
async def test_a_registration_with_a_password_is_only_for_who_may_use_one(app: FastAPI, engine: AsyncEngine, provider: None, monkeypatch: pytest.MonkeyPatch, mode: str) -> None:
    monkeypatch.setenv("LIBREFOLIO_PASSWORD_LOGIN", mode)
    monkeypatch.setenv("LIBREFOLIO_REGISTRATION", "open")
    first = await _request(app, "POST", "/auth/register", json=_registration("anna"))
    if mode == "off":
        assert (first.status_code, _code(first)) == (403, "PASSWORD_LOGIN_CLOSED"), "the first account comes from the provider"
        await _add(engine, "anna", admin=True)
    else:
        assert first.status_code == 201 and first.json()["user"]["is_superuser"], "the first account is an administrator"

    async with AsyncSession(engine) as session:
        invites = {admin: (await registration_service.create_invite(session, created_by_user_id=None, grants_admin=admin)).token for admin in (False, True)}
        await session.commit()
    for invite in (None, invites[False]):
        member = await _request(app, "POST", "/auth/register", json=_registration("bruno", invite))
        assert (member.status_code, _code(member)) == (403, "PASSWORD_LOGIN_CLOSED")
    admin = await _request(app, "POST", "/auth/register", json=_registration("dario", invites[True]))
    assert admin.status_code == (201 if mode == "admins" else 403), admin.text

    monkeypatch.setenv("LIBREFOLIO_PASSWORD_LOGIN", "on")
    member = await _request(app, "POST", "/auth/register", json=_registration("bruno", invites[False]))
    assert member.status_code == 201, f"the refused invitation was not spent: {member.text}"


@pytest.mark.asyncio
async def test_a_closed_registration_says_so_before_the_password_rule(app: FastAPI, engine: AsyncEngine, provider: None, monkeypatch: pytest.MonkeyPatch) -> None:
    await _add(engine, "anna", admin=True)
    monkeypatch.setenv("LIBREFOLIO_PASSWORD_LOGIN", "admins")
    monkeypatch.setenv("LIBREFOLIO_REGISTRATION", "disabled")
    answer = await _request(app, "POST", "/auth/register", json=_registration("bruno"))
    assert _code(answer) == "REGISTRATION_DISABLED"


@pytest.mark.asyncio
async def test_the_activation_link_is_not_sent_again_to_who_may_not_use_the_password(app: FastAPI, engine: AsyncEngine, provider: None, checks: list[bytes], monkeypatch: pytest.MonkeyPatch) -> None:
    await _add(engine, "bruno", active=False)
    async with AsyncSession(engine) as session:
        with pytest.raises(verification.VerificationAccountDisabledError):
            await verification.resend_verification(session, identifier="bruno", password=PASSWORD, address=None)
        monkeypatch.setenv("LIBREFOLIO_PASSWORD_LOGIN", "admins")
        checks.clear()
        with pytest.raises(verification.VerificationCredentialsError):
            await verification.resend_verification(session, identifier="bruno", password=PASSWORD, address=None)
    assert len(checks) == 1


# =============================================================================
# 4. THE SETTING
# =============================================================================


async def _save(app: FastAPI, admin: int, value: str, **others: str) -> httpx.Response:
    items = [{"key": key, "value": text} for key, text in {**others, KEY: value}.items()]
    return await _request(app, "PATCH", "/settings/global/bulk", session=_session_of(admin), json={"items": items})


async def _listed(app: FastAPI, user: int) -> dict[str, str]:
    answer = await _request(app, "GET", "/settings/global", session=_session_of(user))
    return {item["key"]: item["value"] for item in answer.json()["items"]}


@pytest.mark.asyncio
async def test_the_setting_shows_only_with_a_provider(app: FastAPI, engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> None:
    anna = await _add(engine, "anna", admin=True)
    assert KEY not in await _listed(app, anna)
    hidden = await _save(app, anna, "admins")
    assert hidden.status_code == 404 and await _stored(engine) == "on", hidden.text
    assert (await _request(app, "GET", "/settings/global/password-login", session=_session_of(anna))).status_code == 404

    monkeypatch.setenv("LIBREFOLIO_OIDC_ISSUER", ISSUER)
    assert (await _listed(app, anna))[KEY] == "on"
    assert (await _save(app, anna, "admins")).status_code == 200
    assert await _stored(engine) == "admins"
    assert (await _save(app, anna, "maybe")).status_code == 422


@pytest.mark.asyncio
async def test_admins_needs_an_active_administrator_with_a_password(app: FastAPI, engine: AsyncEngine, provider: None) -> None:
    anna = await _add(engine, "anna", admin=True, password=None)
    await _add(engine, "bruno")
    await _add(engine, "dario", admin=True, active=False)
    refused = await _save(app, anna, "admins", session_ttl_hours="48")
    assert (refused.status_code, _code(refused), await _stored(engine)) == (409, "PASSWORD_LOGIN_NO_ADMIN", "on")
    assert (await _listed(app, anna))["session_ttl_hours"] == "24", "all or nothing"
    await _add(engine, "elena", admin=True)
    assert (await _save(app, anna, "admins")).status_code == 200


@pytest.mark.asyncio
async def test_off_needs_the_administrator_who_chooses_it_to_have_come_in_from_todays_provider(app: FastAPI, engine: AsyncEngine, provider: None) -> None:
    anna, elena = await _add(engine, "anna", admin=True), await _add(engine, "elena", admin=True)
    await _link(engine, elena)
    await _link(engine, anna, issuer="https://old.casa.example")
    await _link(engine, anna, signed_in=False)
    refused = await _save(app, anna, "off")
    assert (refused.status_code, _code(refused), await _stored(engine)) == (409, "PASSWORD_LOGIN_NOT_PROVEN", "on"), "somebody else's proof is not theirs"
    assert (await _save(app, elena, "off")).status_code == 200
    assert (await _save(app, anna, "off", session_ttl_hours="48")).status_code == 200, "off already saved: sending it again saves the rest"


@pytest.mark.asyncio
async def test_off_is_refused_in_the_managed_profile_even_when_proven(app: FastAPI, engine: AsyncEngine, provider: None, monkeypatch: pytest.MonkeyPatch) -> None:
    anna = await _add(engine, "anna", admin=True)
    await _link(engine, anna)
    monkeypatch.setenv("LIBREFOLIO_PROFILE", "managed")
    for stored in ("on", "off"):
        await _store(engine, stored)
        refused = await _save(app, anna, "off")
        assert (refused.status_code, _code(refused)) == (409, "PASSWORD_LOGIN_OFF_MANAGED"), refused.text
    assert (await _save(app, anna, "admins")).status_code == 200


@pytest.mark.asyncio
async def test_the_variable_locks_the_setting(app: FastAPI, engine: AsyncEngine, provider: None, monkeypatch: pytest.MonkeyPatch) -> None:
    anna = await _add(engine, "anna", admin=True)
    monkeypatch.setenv("LIBREFOLIO_PASSWORD_LOGIN", "on")
    refused = await _save(app, anna, "admins")
    assert (refused.status_code, _code(refused), refused.json()["detail"]["variable"]) == (409, "SETTING_LOCKED_BY_ENV", "LIBREFOLIO_PASSWORD_LOGIN")


@pytest.mark.asyncio
async def test_an_administrator_reads_what_counts_why_and_who_each_choice_would_leave_out(app: FastAPI, engine: AsyncEngine, provider: None) -> None:
    anna, bruno = await _add(engine, "anna", admin=True), await _add(engine, "bruno")
    carla, dario = await _add(engine, "carla"), await _add(engine, "dario", admin=True, password=None)
    elena = await _add(engine, "elena", password=None)
    await _add(engine, "fabio", active=False)
    await _link(engine, carla, signed_in=False)
    await _link(engine, bruno, issuer="https://old.casa.example")
    await _store(engine, "off")

    answer = await _request(app, "GET", "/settings/global/password-login", session=_session_of(anna))
    assert answer.status_code == 200, answer.text
    body = answer.json()
    left_out = {choice["mode"]: {user["id"] for user in choice["left_out"]} for choice in body["choices"]}
    refusals = {choice["mode"]: choice["refusal"] for choice in body["choices"]}
    assert (body["chosen"], body["mode"], body["reason"], body["locked"]) == ("off", "off", "setting", False)
    assert left_out == {"on": {dario, elena}, "admins": {bruno, dario, elena}, "off": {anna, bruno, dario, elena}}
    assert refusals == {"on": None, "admins": None, "off": "PASSWORD_LOGIN_NOT_PROVEN"}
    assert {tuple(sorted(user)) for choice in body["choices"] for user in choice["left_out"]} == {("id", "username")}, "names, no address"

    assert (await _request(app, "GET", "/settings/global/password-login", session=_session_of(bruno))).status_code == 403
    assert (await _request(app, "GET", "/settings/global/password-login")).status_code == 401
