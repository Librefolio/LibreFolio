"""Linking an account to the sign-in provider, and what follows from it (lot OD-3, plan 06_oidcAccess of release 1.5).

Whole rounds in this process, on the harness of ``fixtures/oidc/rounds.py``. Pinned:

1. **Link from Profile**: the current password, wrong ones counted by the sign-in's own limit, a closed password too; the
   session that began the round is the one that ends it; a person belongs to one account; linking is not a sign-in.
2. **Unlink**: never the last way in, and a link to an earlier provider is not one; every link of the account goes.
3. **Synchronise**: the address of an account without a password, and nothing else; never another account.
4. **An administrator's link**: it replaces every link, ends the sessions and is spent only when it works; who may use it.
5. **Emails**: forgot password makes no link for an account that cannot use a password, and tells the one linked to the
   provider to sign in there; every link is told to the account's mailbox.
6. **What the screens read**: the state for Profile, the Users tab, the page of a link.
7. **Where a round ends**: on the page it began from for Profile, on the login page otherwise, a round out of time included.
"""

# ruff: noqa: F811 — a test asks for the imported fixtures by name

from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession
from structlog.testing import capture_logs

from backend.app.api.v1.auth import SESSION_COOKIE_NAME
from backend.app.api.v1.auth_oidc import AUTH_ERROR_CODES, PROFILE_ERROR_CODES
from backend.app.config import API_V1_PREFIX
from backend.app.db.models import AccountToken, AccountTokenPurpose, GlobalSetting, User, UserIdentity
from backend.app.main import app
from backend.app.services.accounts import auth_service, instance_owner, login_throttle, oidc_flow, token_service, user_service
from backend.app.services.accounts.oidc_client import OidcProtocolError
from backend.app.services.email import delivery, flows
from backend.app.services.email.messages import EmailContent, EmailKind
from backend.app.utils.datetime_utils import utcnow
from backend.app.utils.runtime.rate_window import SlidingWindowLimiter
from backend.test_scripts.fixtures.oidc.rounds import CALLBACK, CARLA, HOME, ISSUER, START, at_the_provider, browser, cookies_set, engine, environment, provider  # noqa: F401 — the fixtures are used by name

PASSWORD = "Correct-Horse-9!"
LINK, SYNC, RESET_LINK = (f"{API_V1_PREFIX}/auth/oidc/{name}" for name in ("link", "sync", "reset-link"))
OLD_ISSUER = "https://old.example.com"
BRUNO = {"as_sub": "subject-of-bruno", "as_email": "bruno@casa.example", "as_email_verified": "true", "as_preferred_username": "bruno"}


# =============================================================================
# HELPERS
# =============================================================================


async def _account(engine: AsyncEngine, username: str = "anna", *, password: bool = True, links: dict[str, str] | None = None, **fields: Any) -> int:
    """An active account, linked to ``links`` (provider → person there); its id."""
    async with AsyncSession(engine) as session:
        user = User(username=username, email=fields.pop("email", f"{username}@casa.example"), hashed_password=auth_service.hash_password(PASSWORD) if password else auth_service.NO_PASSWORD, **fields)
        session.add(user)
        await session.flush()
        user_id = user.id
        for issuer, subject in (links or {}).items():
            session.add(UserIdentity(user_id=user_id, issuer=issuer, subject=subject))
        await session.commit()
        return user_id


async def _signed_in(browser: httpx.AsyncClient, engine: AsyncEngine, user_id: int) -> None:
    async with AsyncSession(engine) as session:
        user = (await session.execute(select(User).where(User.id == user_id))).scalar_one()
        browser.cookies.set(SESSION_COOKIE_NAME, auth_service.create_jwt_token(user.id, 1, user.session_version), domain="librefolio.test")


async def _links(engine: AsyncEngine, user_id: int) -> dict[str, str]:
    async with AsyncSession(engine) as session:
        return {row.issuer: row.subject for row in (await session.execute(select(UserIdentity).where(UserIdentity.user_id == user_id))).scalars()}


async def _user(engine: AsyncEngine, user_id: int) -> User:
    async with AsyncSession(engine) as session:
        return (await session.execute(select(User).where(User.id == user_id))).scalar_one()


async def _set(engine: AsyncEngine, key: str, value: str) -> None:
    async with AsyncSession(engine) as session:
        await session.execute(update(GlobalSetting).where(GlobalSetting.key == key).values(value=value))
        await session.commit()


async def _through(browser: httpx.AsyncClient, provider: httpx.ASGITransport, begun: httpx.Response, person: dict[str, str]) -> httpx.Response:
    assert begun.status_code == 200, begun.text
    assert begun.headers["cache-control"] == "no-store"
    return await browser.get(await at_the_provider(provider, begun.json()["authorization_url"], person))


async def _link(browser: httpx.AsyncClient, provider: httpx.ASGITransport, person: dict[str, str] = CARLA, redirect: str = "/settings?tab=profile") -> httpx.Response:
    return await _through(browser, provider, await browser.post(LINK, json={"current_password": PASSWORD, "redirect": redirect}), person)


async def _sync(browser: httpx.AsyncClient, provider: httpx.ASGITransport, person: dict[str, str] = CARLA) -> httpx.Response:
    return await _through(browser, provider, await browser.post(SYNC, json={"redirect": "/settings"}), person)


def _ended(response: httpx.Response) -> tuple[str, str]:
    """Where a round ended: the page, and what it says there."""
    assert (response.status_code, response.headers["cache-control"]) == (302, "no-store")
    where = urlsplit(response.headers["location"])
    assert (where.scheme, where.netloc) == ("", "")
    said = parse_qs(where.query)
    if "auth_error" in said:
        assert said["auth_error"][0] in (AUTH_ERROR_CODES if where.path == "/" else PROFILE_ERROR_CODES)
    return where.path, (said.get("auth_error") or said.get("auth_done") or [""])[0]


def _refused(response: httpx.Response) -> tuple[int, str]:
    return response.status_code, response.json()["detail"]["error_code"]


# =============================================================================
# 1. LINK FROM PROFILE
# =============================================================================


@pytest_asyncio.fixture
async def anna(browser: httpx.AsyncClient, engine: AsyncEngine) -> int:
    """An account with a password, signed in, linked to nobody."""
    user_id = await _account(engine)
    await _signed_in(browser, engine, user_id)
    return user_id


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["on", "admins", "off"], ids=["open", "closed-for-her", "closed-for-all"])
async def test_a_link_opens_the_account_from_then_on(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, anna: int, mode: str) -> None:
    """A password that no longer signs in still says who somebody is."""
    await _set(engine, "password_login", mode)
    back = await _link(browser, provider)
    assert back.headers["location"] == "/settings?tab=profile&auth_done=linked"
    assert SESSION_COOKIE_NAME not in cookies_set(back), "the session goes on as it is"
    async with AsyncSession(engine) as session:
        link = (await session.execute(select(UserIdentity))).scalar_one()
        assert (link.user_id, link.issuer, link.subject, link.last_login_at) == (anna, ISSUER, CARLA["as_sub"], None), "linking is not a sign-in"
    assert (await _user(engine, anna)).email == "anna@casa.example", "an account with a password keeps its own address"

    browser.cookies.clear()
    begun = await browser.get(START)
    assert (await browser.get(await at_the_provider(provider, begun.headers["location"], CARLA))).headers["location"] == "/dashboard"
    assert (await browser.get(f"{API_V1_PREFIX}/auth/me")).json()["user"]["id"] == anna


@pytest.mark.asyncio
async def test_a_link_starts_from_the_password(browser: httpx.AsyncClient, engine: AsyncEngine, anna: int, monkeypatch: pytest.MonkeyPatch) -> None:
    assert (await browser.post(LINK, json={})).status_code == 422
    counted: list[str] = []
    real = login_throttle.check_password

    def check(identifier: str, address: str | None, verify: Any) -> bool:
        counted.append(identifier)
        return real(identifier, address, verify)

    monkeypatch.setattr(login_throttle, "check_password", check)
    wrong = await browser.post(LINK, json={"current_password": "wrong"})
    assert _refused(wrong) == (400, "CURRENT_PASSWORD_INVALID")
    assert oidc_flow.FLOW_COOKIE not in cookies_set(wrong)
    assert counted == ["anna"], "a guess here counts as one at the sign-in"
    browser.cookies.clear()
    assert (await browser.post(LINK, json={"current_password": PASSWORD})).status_code == 401


@pytest.mark.asyncio
async def test_a_link_starts_from_the_public_address(browser: httpx.AsyncClient, anna: int) -> None:
    refused = await browser.post(LINK, json={"current_password": PASSWORD}, headers={"Origin": "http://192.0.2.7:6040"})
    assert (_refused(refused), refused.json()["detail"]["address"]) == ((409, "OIDC_WRONG_ADDRESS"), HOME)


@pytest.mark.asyncio
async def test_a_second_link_is_refused_at_the_start(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, anna: int) -> None:
    assert _ended(await _link(browser, provider)) == ("/settings", "linked")
    assert _refused(await browser.post(LINK, json={"current_password": PASSWORD})) == (409, "OIDC_ALREADY_LINKED")


@pytest.mark.asyncio
async def test_a_person_belongs_to_one_account(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, anna: int) -> None:
    other = await _account(engine, "carla", password=False, links={ISSUER: CARLA["as_sub"]})
    assert _ended(await _link(browser, provider)) == ("/settings", "OIDC_IDENTITY_IN_USE")
    assert (await _links(engine, anna), await _links(engine, other)) == ({}, {ISSUER: CARLA["as_sub"]})


@pytest.mark.asyncio
async def test_a_link_needs_the_group_too(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, anna: int, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LIBREFOLIO_OIDC_ALLOWED_GROUP", "libre")
    assert _ended(await _link(browser, provider)) == ("/settings", "OIDC_GROUP_REQUIRED")
    assert await _links(engine, anna) == {}


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["another-account", "signed-out", "sessions-ended", "deactivated"])
async def test_the_session_that_began_is_the_one_that_ends(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, anna: int, change: str) -> None:
    begun = await browser.post(LINK, json={"current_password": PASSWORD, "redirect": "/settings"})
    if change == "another-account":
        await _signed_in(browser, engine, await _account(engine, "bruno"))
    elif change == "signed-out":
        browser.cookies.delete(SESSION_COOKIE_NAME)
    else:
        async with AsyncSession(engine) as session:
            user = (await session.execute(select(User).where(User.id == anna))).scalar_one()
            user.is_active = change != "deactivated"
            await user_service.end_sessions(session, user)
            await session.commit()
        if change == "sessions-ended":
            await _signed_in(browser, engine, anna)  # her again, after the password was changed: not the same session
    assert _ended(await _through(browser, provider, begun, CARLA)) == ("/settings", "OIDC_SESSION_CHANGED")
    async with AsyncSession(engine) as session:
        assert (await session.execute(select(UserIdentity))).first() is None


# =============================================================================
# 2. UNLINK
# =============================================================================


@pytest.mark.asyncio
async def test_unlinking_takes_every_link_away(browser: httpx.AsyncClient, engine: AsyncEngine) -> None:
    user_id = await _account(engine, links={ISSUER: "one", OLD_ISSUER: "two"})
    await _signed_in(browser, engine, user_id)
    assert (await browser.delete(LINK)).status_code == 204
    assert await _links(engine, user_id) == {}
    assert (await browser.delete(LINK)).status_code == 204, "nothing left to take away"
    assert (await browser.get(f"{API_V1_PREFIX}/auth/me")).status_code == 200


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("password", "superuser", "mode", "allowed"),
    [(False, False, "on", False), (True, False, "admins", False), (True, True, "admins", True), (True, True, "off", False)],
    ids=["no-password", "closed-for-her", "administrator", "closed-for-all"],
)
async def test_the_last_way_in_stays(browser: httpx.AsyncClient, engine: AsyncEngine, password: bool, superuser: bool, mode: str, allowed: bool) -> None:
    await _set(engine, "password_login", mode)
    user_id = await _account(engine, password=password, is_superuser=superuser, links={ISSUER: "one"})
    await _signed_in(browser, engine, user_id)
    state = (await browser.get(LINK)).json()
    answer = await browser.delete(LINK)
    assert state["can_unlink"] is allowed
    if allowed:
        assert (answer.status_code, await _links(engine, user_id)) == (204, {})
    else:
        assert (_refused(answer), await _links(engine, user_id)) == ((409, "OIDC_LAST_WAY_IN"), {ISSUER: "one"})


# =============================================================================
# 3. SYNCHRONISE
# =============================================================================


@pytest_asyncio.fixture
async def carla(browser: httpx.AsyncClient, engine: AsyncEngine) -> int:
    """An account without a password, linked and signed in."""
    user_id = await _account(engine, "carla", password=False, links={ISSUER: CARLA["as_sub"]})
    await _signed_in(browser, engine, user_id)
    return user_id


@pytest.mark.asyncio
async def test_the_new_address_arrives_and_she_stays_in(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, carla: int) -> None:
    before = await _user(engine, carla)
    assert _ended(await _sync(browser, provider)) == ("/settings", "email_unchanged")
    back = await _sync(browser, provider, {**CARLA, "as_email": "carla@nuova.example"})
    assert _ended(back) == ("/settings", "email_updated")
    assert "nuova" not in back.headers["location"], "no address in an address"
    after = await _user(engine, carla)
    assert (after.email, after.session_version, after.login_count) == ("carla@nuova.example", before.session_version + 1, before.login_count)
    me = await browser.get(f"{API_V1_PREFIX}/auth/me")
    assert (me.status_code, me.json()["user"]["email"]) == (200, "carla@nuova.example"), "the other sessions ended, this one goes on"
    async with AsyncSession(engine) as session:
        assert (await session.execute(select(UserIdentity.last_login_at))).scalar_one() is None, "not a sign-in"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("person", "code"),
    [
        (BRUNO, "OIDC_OTHER_IDENTITY"),
        ({**CARLA, "as_email": "zq-admin@zq.example.com"}, "OIDC_EMAIL_TAKEN"),
        ({**CARLA, "as_email": "carla@nuova.example", "as_email_verified": ""}, "OIDC_EMAIL_UNVERIFIED"),
        ({key: value for key, value in CARLA.items() if key != "as_email"}, "OIDC_EMAIL_MISSING"),
    ],
    ids=["another-person", "taken", "not-verified", "no-address"],
)
async def test_a_synchronisation_that_changes_nothing(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, carla: int, person: dict[str, str], code: str) -> None:
    before = await _user(engine, carla)
    back = await _sync(browser, provider, {key: value for key, value in person.items() if value})
    assert _ended(back) == ("/settings", code)
    assert SESSION_COOKIE_NAME not in cookies_set(back)
    after = await _user(engine, carla)
    assert (after.email, after.session_version) == (before.email, before.session_version)
    async with AsyncSession(engine) as session:
        assert len((await session.execute(select(User))).scalars().all()) == 2, "nobody was created"


@pytest.mark.asyncio
async def test_an_address_that_stops_following_the_provider_during_the_round(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, carla: int) -> None:
    """She becomes the owner of a managed instance meanwhile: her address is no longer the provider's, nor «taken»."""
    begun = await browser.post(SYNC, json={"redirect": "/settings"})
    async with AsyncSession(engine) as session:
        await session.execute(update(User).where(User.id == carla).values(is_instance_owner=True))
        await session.commit()
    assert _ended(await _through(browser, provider, begun, {**CARLA, "as_email": "carla@nuova.example"})) == ("/settings", "OIDC_SESSION_CHANGED")
    assert (await _user(engine, carla)).email == "carla@casa.example"


@pytest.mark.asyncio
@pytest.mark.parametrize("fields", [{"password": True, "links": {ISSUER: "one"}}, {"password": False, "links": {OLD_ISSUER: "one"}}, {"password": False, "links": {ISSUER: "one"}, "is_instance_owner": True}], ids=["has-a-password", "not-linked", "owner"])
async def test_only_an_address_that_follows_the_provider_is_synchronised(browser: httpx.AsyncClient, engine: AsyncEngine, fields: dict[str, Any]) -> None:
    await _signed_in(browser, engine, await _account(engine, **fields))
    assert (await browser.get(LINK)).json()["can_sync"] is False
    assert _refused(await browser.post(SYNC, json={})) == (409, "OIDC_SYNC_UNAVAILABLE")


# =============================================================================
# 4. AN ADMINISTRATOR'S LINK
# =============================================================================


async def _reset_token(engine: AsyncEngine, user_id: int, *, by_admin: bool = True) -> str:
    async with AsyncSession(engine) as session:
        admin_id = (await session.execute(select(User.id).where(User.username == "zq-admin"))).scalar_one()
        user = (await session.execute(select(User).where(User.id == user_id))).scalar_one()
        issued = await user_service.create_password_reset(session, user, created_by_user_id=admin_id if by_admin else None)
        await session.commit()
        return issued.token


async def _token_status(engine: AsyncEngine, token: str) -> str:
    async with AsyncSession(engine) as session:
        return (await token_service.inspect_token(session, token, AccountTokenPurpose.PASSWORD_RESET)).status.value


@pytest.mark.asyncio
async def test_the_link_of_an_administrator_brings_somebody_back(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine) -> None:
    """The person was deleted and made again at the provider: another identifier, the same account and its data."""
    user_id = await _account(engine, "carla", password=False, links={ISSUER: "her-earlier-self", OLD_ISSUER: "older"})
    await _signed_in(browser, engine, user_id)
    before = await _user(engine, user_id)
    token = await _reset_token(engine, user_id)
    begun = await browser.post(RESET_LINK, json={"token": token})
    assert token not in begun.text
    back = await _through(browser, provider, begun, CARLA)
    assert token not in back.headers["location"]
    assert _ended(back) == ("/", "linked")
    assert SESSION_COOKIE_NAME not in cookies_set(back), "as a new password does: then one signs in"
    assert (await _links(engine, user_id), (await _user(engine, user_id)).session_version) == ({ISSUER: CARLA["as_sub"]}, before.session_version + 1)
    assert await _token_status(engine, token) == "consumed"
    assert _refused(await browser.post(RESET_LINK, json={"token": token})) == (400, "TOKEN_INVALID")

    begun = await browser.get(START)
    await browser.get(await at_the_provider(provider, begun.headers["location"], CARLA))
    assert (await browser.get(f"{API_V1_PREFIX}/auth/me")).json()["user"]["id"] == user_id


@pytest.mark.asyncio
async def test_it_does_what_a_new_password_does(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine) -> None:
    user_id = await _account(engine)
    token = await _reset_token(engine, user_id)
    async with AsyncSession(engine) as session:
        await token_service.issue_token(session, AccountTokenPurpose.EMAIL_CHANGE, user_id=user_id, email="new@casa.example", created_by_user_id=user_id)
        await token_service.issue_token(session, AccountTokenPurpose.ADMIN_SETUP, user_id=user_id)
        await token_service.issue_token(session, AccountTokenPurpose.PASSWORD_RESET, user_id=user_id)
        await session.commit()
    password = (await _user(engine, user_id)).hashed_password
    assert _ended(await _through(browser, provider, await browser.post(RESET_LINK, json={"token": token}), CARLA)) == ("/", "linked")
    async with AsyncSession(engine) as session:
        rows = (await session.execute(select(AccountToken).where(AccountToken.user_id == user_id))).scalars().all()
        assert all(row.consumed_at is not None or row.revoked_at is not None for row in rows)
    assert (await _user(engine, user_id)).hashed_password == password, "the password stays: this adds a way in"


@pytest.mark.asyncio
@pytest.mark.parametrize("trouble", ["another-account", "group", "used-meanwhile", "expired-meanwhile"])
async def test_a_link_that_does_not_work_is_not_spent(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch, trouble: str) -> None:
    user_id = await _account(engine, "bruno", password=False, links={ISSUER: "bruno-before"})
    token = await _reset_token(engine, user_id)
    begun = await browser.post(RESET_LINK, json={"token": token})
    code, status = "TOKEN_INVALID", "revoked"
    if trouble == "another-account":
        await _account(engine, "carla", password=False, links={ISSUER: CARLA["as_sub"]})
        code, status = "OIDC_IDENTITY_IN_USE", "valid"
    elif trouble == "group":
        monkeypatch.setenv("LIBREFOLIO_OIDC_ALLOWED_GROUP", "libre")
        code, status = "OIDC_GROUP_REQUIRED", "valid"
    elif trouble == "used-meanwhile":
        await _reset_token(engine, user_id)  # a newer link revokes this one
    else:
        async with AsyncSession(engine) as session:
            await session.execute(update(AccountToken).where(AccountToken.user_id == user_id).values(expires_at=utcnow() - timedelta(seconds=1)))
            await session.commit()
        status = "expired"
    before = await _user(engine, user_id)
    back = await _through(browser, provider, begun, CARLA)
    assert back.headers["location"] == f"/?auth_error={code}&auth_from=reset_link", "the login page has to know which link to open again"
    assert _ended(back) == ("/", code)
    assert (await _token_status(engine, token), await _links(engine, user_id)) == (status, {ISSUER: "bruno-before"})
    assert (await _user(engine, user_id)).session_version == before.session_version


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("password", "by_admin", "mode", "offered"),
    [(True, True, "on", True), (True, False, "on", False), (True, False, "admins", True), (False, False, "on", True)],
    ids=["from-an-administrator", "asked-alone", "asked-alone-password-closed", "from-the-server-without-a-password"],
)
async def test_who_may_link_with_a_reset_link(browser: httpx.AsyncClient, engine: AsyncEngine, password: bool, by_admin: bool, mode: str, offered: bool) -> None:
    token = await _reset_token(engine, await _account(engine, password=password), by_admin=by_admin)
    await _set(engine, "password_login", mode)
    seen = (await browser.post(f"{API_V1_PREFIX}/auth/tokens/inspect", json={"token": token, "purpose": "password_reset"})).json()
    assert (seen["provider_link"], seen["password_allowed"]) == (offered, mode == "on")
    begun = await browser.post(RESET_LINK, json={"token": token})
    if offered:
        assert begun.status_code == 200
    else:
        assert _refused(begun) == (403, "OIDC_LINK_NOT_OFFERED")


@pytest.mark.asyncio
async def test_the_offer_is_read_again_at_the_return(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine) -> None:
    """The password was closed at the start and is open again at the return: a link asked alone links nothing."""
    user_id = await _account(engine)
    await _set(engine, "password_login", "off")
    token = await _reset_token(engine, user_id, by_admin=False)
    begun = await browser.post(RESET_LINK, json={"token": token})
    await _set(engine, "password_login", "on")
    assert _ended(await _through(browser, provider, begun, CARLA)) == ("/", "TOKEN_INVALID")
    assert (await _links(engine, user_id), await _token_status(engine, token)) == ({}, "valid")


# =============================================================================
# 5. EMAILS
# =============================================================================


@pytest.fixture
def mailed(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, EmailContent]]:
    """Email configured; what goes out, and to whom."""
    monkeypatch.setenv("LIBREFOLIO_SMTP_HOST", "smtp.zq-host.example.com")
    monkeypatch.setenv("LIBREFOLIO_SMTP_FROM", "LibreFolio <noreply@example.com>")
    sent: list[tuple[str, EmailContent]] = []

    async def send(content: EmailContent, *, to: str, user_id: int) -> None:
        sent.append((to, content))

    monkeypatch.setattr(flows, "send_email", send)
    for name in ("FORGOT_BY_MAILBOX", "LINK_NOTICES_BY_MAILBOX", "EMAIL_CHANGE_NOTICES_BY_ACCOUNT", "EMAIL_CHANGE_NOTICES_BY_MAILBOX"):
        monkeypatch.setattr(flows, name, SlidingWindowLimiter(3, 3600))
    return sent


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("password", "superuser", "mode", "sent"),
    [(True, False, "on", 1), (True, False, "admins", 0), (True, True, "admins", 1), (True, True, "off", 0)],
    ids=["as-today", "closed-for-her", "administrator", "closed-for-all"],
)
async def test_no_reset_link_for_a_password_that_cannot_be_used(engine: AsyncEngine, mailed: list[tuple[str, EmailContent]], password: bool, superuser: bool, mode: str, sent: int) -> None:
    await _set(engine, "password_login", mode)
    user_id = await _account(engine, password=password, is_superuser=superuser)
    await flows.forgotten_password_work("anna", engine=engine)
    async with AsyncSession(engine) as session:
        made = (await session.execute(select(AccountToken).where(AccountToken.user_id == user_id))).scalars().all()
    assert ([content.kind for _, content in mailed], len(made)) == ([EmailKind.PASSWORD_RESET] * sent, sent)


@pytest.mark.asyncio
async def test_the_owner_who_links_with_the_link_of_a_forgotten_password_confirms_the_address(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, mailed: list[tuple[str, EmailContent]], monkeypatch: pytest.MonkeyPatch) -> None:
    """The account has no password left when the owner clicks: the link opens the provider instead, and says as much of the
    mailbox as a new password would."""
    owner_id = await _account(engine, is_superuser=True, is_instance_owner=True)
    monkeypatch.setenv("LIBREFOLIO_PROFILE", "managed")
    monkeypatch.setenv("LIBREFOLIO_ADMIN_EMAIL", "anna@casa.example")

    async def confirmed() -> bool | None:
        async with AsyncSession(engine) as session:
            return await instance_owner.owner_email_confirmed(session)

    await flows.forgotten_password_work("anna", engine=engine)
    assert [to for to, _content in mailed] == ["anna@casa.example"], "precondition: the email went"
    token = next(line for line in mailed[0][1].text.splitlines() if line.startswith("http")).split("token=", 1)[1].strip()
    async with AsyncSession(engine) as session:
        await session.execute(update(User).where(User.id == owner_id).values(hashed_password=auth_service.NO_PASSWORD))
        await session.commit()
    begun = await browser.post(RESET_LINK, json={"token": token})
    assert await confirmed() is None, "not used yet"
    assert _ended(await _through(browser, provider, begun, CARLA)) == ("/", "linked")
    assert await _links(engine, owner_id) == {ISSUER: CARLA["as_sub"]}
    assert await confirmed() is True


@pytest.mark.asyncio
@pytest.mark.parametrize(("password", "mode"), [(False, "on"), (True, "admins"), (True, "off")])
async def test_forgot_password_sends_a_linked_account_to_the_provider(engine: AsyncEngine, mailed: list[tuple[str, EmailContent]], password: bool, mode: str) -> None:
    await _set(engine, "password_login", mode)
    user_id = await _account(engine, password=password, links={ISSUER: "her-self"})
    for _ in range(4):
        await flows.forgotten_password_work("anna", engine=engine)
    async with AsyncSession(engine) as session:
        assert (await session.execute(select(AccountToken).where(AccountToken.user_id == user_id))).first() is None
    assert [(to, content.kind) for to, content in mailed] == [("anna@casa.example", EmailKind.PROVIDER_SIGN_IN)] * 3, "three an hour, as a reset link"
    text = mailed[0][1].text
    assert "Casa" in text and f"{HOME}/\n" in text and "anna" not in text


@pytest.mark.asyncio
@pytest.mark.parametrize("links", [{}, {OLD_ISSUER: "her-self"}], ids=["never-linked", "earlier-provider"])
async def test_forgot_password_tells_an_account_with_no_way_in_whom_to_ask(engine: AsyncEngine, mailed: list[tuple[str, EmailContent]], links: dict[str, str]) -> None:
    user_id = await _account(engine, password=False, links=links)
    for _ in range(4):
        await flows.forgotten_password_work("anna", engine=engine)
    async with AsyncSession(engine) as session:
        assert (await session.execute(select(AccountToken).where(AccountToken.user_id == user_id))).first() is None
    assert [(to, content.kind) for to, content in mailed] == [("anna@casa.example", EmailKind.NO_WAY_IN)] * 3
    assert "Casa" not in mailed[0][1].text and "anna" not in mailed[0][1].text


@pytest.mark.asyncio
@pytest.mark.parametrize("linked", [True, False], ids=["linked", "no-way-in"])
@pytest.mark.parametrize("why", ["address-counter", "instance-budget", "no-public-address"])
async def test_forgot_password_stays_silent(engine: AsyncEngine, mailed: list[tuple[str, EmailContent]], monkeypatch: pytest.MonkeyPatch, linked: bool, why: str) -> None:
    await _account(engine, password=False, links={ISSUER if linked else OLD_ISSUER: "her-self"})
    if why == "address-counter":
        monkeypatch.setenv("LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS", "1")
        delivery.address_budget_hit("203.0.113.7")
    if why == "instance-budget":
        monkeypatch.setattr(delivery, "budget_status", lambda _limit: SimpleNamespace(allowed=False))
    if why == "no-public-address":
        monkeypatch.delenv("LIBREFOLIO_PUBLIC_URL")
    await flows.forgotten_password_work("anna", engine=engine, address="203.0.113.7")
    assert mailed == []


@pytest.mark.asyncio
async def test_a_link_is_told_to_the_mailbox(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, anna: int, mailed: list[tuple[str, EmailContent]]) -> None:
    """From Profile and from an administrator's link: to the account's own address, not the provider's; a refused link says nothing."""
    assert _ended(await _link(browser, provider)) == ("/settings", "linked")
    assert [(to, content.kind) for to, content in mailed] == [("anna@casa.example", EmailKind.PROVIDER_LINKED)]
    assert "Casa" in mailed[0][1].text and "carla" not in mailed[0][1].text

    token = await _reset_token(engine, anna)
    begun = await browser.post(RESET_LINK, json={"token": token})
    assert _ended(await _through(browser, provider, begun, {**CARLA, "as_sub": "another-self"})) == ("/", "linked")
    assert [to for to, _ in mailed] == ["anna@casa.example"] * 2

    other = await _account(engine, "bruno")
    begun = await browser.post(RESET_LINK, json={"token": await _reset_token(engine, other)})
    assert _ended(await _through(browser, provider, begun, {**CARLA, "as_sub": "another-self"})) == ("/", "OIDC_IDENTITY_IN_USE")
    assert len(mailed) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("trouble", ["email-off", "server-down", "mailbox-full"])
async def test_a_link_stands_without_its_email(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, anna: int, mailed: list[tuple[str, EmailContent]], monkeypatch: pytest.MonkeyPatch, trouble: str) -> None:
    if trouble == "email-off":
        monkeypatch.delenv("LIBREFOLIO_SMTP_HOST")
    if trouble == "mailbox-full":
        monkeypatch.setattr(flows, "LINK_NOTICES_BY_MAILBOX", SlidingWindowLimiter(1, 3600))
        flows.LINK_NOTICES_BY_MAILBOX.hit(delivery.mailbox_budget_key("anna@casa.example"))
    if trouble == "server-down":

        async def down(*_: object, **__: object) -> None:
            raise RuntimeError("down for anna@casa.example")

        monkeypatch.setattr(flows, "send_email", down)
    with capture_logs() as events:
        assert _ended(await _link(browser, provider)) == ("/settings", "linked")
    assert (mailed, await _links(engine, anna)) == ([], {ISSUER: CARLA["as_sub"]})
    assert "anna@casa.example" not in str(events)


@pytest.mark.asyncio
async def test_the_mailbox_an_account_leaves_is_told(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, carla: int, mailed: list[tuple[str, EmailContent]]) -> None:
    """From Profile and at the next sign-in: only there, with no address in it; an address that stays says nothing."""
    assert _ended(await _sync(browser, provider)) == ("/settings", "email_unchanged")
    assert mailed == []

    assert _ended(await _sync(browser, provider, {**CARLA, "as_email": "carla@nuova.example"})) == ("/settings", "email_updated")
    assert [(to, content.kind) for to, content in mailed] == [("carla@casa.example", EmailKind.PROVIDER_EMAIL_CHANGED)]

    begun = await browser.get(f"{API_V1_PREFIX}/auth/oidc/start")
    assert _ended(await browser.get(await at_the_provider(provider, begun.headers["location"], {**CARLA, "as_email": "carla@terza.example"}))) == ("/dashboard", "")
    assert [to for to, _ in mailed] == ["carla@casa.example", "carla@nuova.example"]
    assert all("Casa" in content.text and "@" not in content.text for _, content in mailed)


@pytest.mark.asyncio
@pytest.mark.parametrize("trouble", ["email-off", "server-down"])
async def test_an_address_follows_the_provider_without_its_email(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, carla: int, mailed: list[tuple[str, EmailContent]], monkeypatch: pytest.MonkeyPatch, trouble: str) -> None:
    if trouble == "email-off":
        monkeypatch.delenv("LIBREFOLIO_SMTP_HOST")
    else:

        async def down(*_: object, **__: object) -> None:
            raise RuntimeError("down for carla@casa.example")

        monkeypatch.setattr(flows, "send_email", down)
    with capture_logs() as events:
        assert _ended(await _sync(browser, provider, {**CARLA, "as_email": "carla@nuova.example"})) == ("/settings", "email_updated")
    assert (mailed, (await _user(engine, carla)).email) == ([], "carla@nuova.example")
    assert "@" not in str(events)


# =============================================================================
# 6. WHAT THE SCREENS READ
# =============================================================================


@pytest.mark.asyncio
async def test_the_state_for_profile(browser: httpx.AsyncClient, engine: AsyncEngine, anna: int, monkeypatch: pytest.MonkeyPatch) -> None:
    assert (await browser.get(LINK)).json() == {"linked": False, "linked_at": None, "last_login_at": None, "has_password": True, "password_allowed": True, "can_unlink": False, "can_sync": False}
    async with AsyncSession(engine) as session:
        session.add(UserIdentity(user_id=anna, issuer=OLD_ISSUER, subject="older"))
        await session.commit()
    assert (await browser.get(LINK)).json()["linked"] is False, "a link to an earlier provider opens nothing"
    monkeypatch.setenv("LIBREFOLIO_OIDC_ISSUER", OLD_ISSUER)
    state = (await browser.get(LINK)).json()
    assert (state["linked"], state["linked_at"] is not None, state["last_login_at"], state["can_unlink"]) == (True, True, None, True)
    browser.cookies.clear()
    assert (await browser.get(LINK)).status_code == 401


@pytest.mark.asyncio
async def test_the_users_tab_says_who_has_no_way_in(browser: httpx.AsyncClient, engine: AsyncEngine) -> None:
    await _set(engine, "password_login", "admins")
    await _account(engine, "anna")
    carla = await _account(engine, "carla", password=False, links={ISSUER: "one"})
    await _account(engine, "dario", password=False, links={OLD_ISSUER: "two"})
    async with AsyncSession(engine) as session:
        await session.execute(update(UserIdentity).values(last_login_at=utcnow()))
        admin_id = (await session.execute(select(User.id).where(User.username == "zq-admin"))).scalar_one()
        await session.commit()
    await _signed_in(browser, engine, admin_id)
    rows = {row["username"]: row for row in (await browser.get(f"{API_V1_PREFIX}/users")).json()["items"]}
    seen = {name: (row["has_password"], row["password_allowed"], row["provider_linked"], row["provider_last_login_at"] is not None, row["has_way_in"]) for name, row in rows.items()}
    assert seen == {
        "zq-admin": (True, True, False, False, True),
        "anna": (True, False, False, False, False),
        "carla": (False, False, True, True, True),
        "dario": (False, False, False, False, False),
    }
    changed = (await browser.patch(f"{API_V1_PREFIX}/users/{carla}", json={"is_superuser": True})).json()
    assert (changed["has_password"], changed["password_allowed"], changed["provider_linked"], changed["has_way_in"]) == (False, True, True, True), "the answer replaces the row"


@pytest.mark.asyncio
async def test_without_a_provider(browser: httpx.AsyncClient, engine: AsyncEngine, anna: int, monkeypatch: pytest.MonkeyPatch) -> None:
    token = await _reset_token(engine, anna)
    monkeypatch.delenv("LIBREFOLIO_OIDC_ISSUER")
    for path, body in ((LINK, {"current_password": PASSWORD}), (SYNC, {}), (RESET_LINK, {"token": token})):
        assert (await browser.post(path, json=body)).status_code == 404
    assert (await browser.get(LINK)).json()["linked"] is False
    seen = (await browser.post(f"{API_V1_PREFIX}/auth/tokens/inspect", json={"token": token, "purpose": "password_reset"})).json()
    assert (seen["provider_link"], seen["password_allowed"]) == (False, True)


# =============================================================================
# 7. WHERE A ROUND ENDS
# =============================================================================


@pytest.mark.asyncio
async def test_a_round_of_profile_out_of_time_ends_there(browser: httpx.AsyncClient, provider: httpx.ASGITransport, anna: int, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(oidc_flow, "FLOW_TTL", timedelta(seconds=-1))
    assert _ended(await _link(browser, provider)) == ("/settings", "OIDC_FLOW_EXPIRED")
    begun = await browser.get(START)
    assert _ended(await browser.get(await at_the_provider(provider, begun.headers["location"], CARLA))) == ("/", "OIDC_FLOW_EXPIRED")


@pytest.mark.asyncio
@pytest.mark.parametrize("redirect", [None, "", "//evil.example", "https://evil.example/settings"])
async def test_a_page_that_is_not_ours_is_the_settings(browser: httpx.AsyncClient, provider: httpx.ASGITransport, anna: int, redirect: str | None) -> None:
    begun = await browser.post(LINK, json={"current_password": PASSWORD, "redirect": redirect})
    assert (await _through(browser, provider, begun, CARLA)).headers["location"] == "/settings?auth_done=linked"


def test_the_new_fields_are_optional_for_the_clients_there_are() -> None:
    """A client of before still reads the answers: nothing it does not know is required."""
    schemas = app.openapi()["components"]["schemas"]
    new = {"AdminUserRead": {"has_password", "password_allowed", "provider_linked", "provider_last_login_at", "has_way_in"}, "TokenInspectResponse": {"password_allowed", "provider_link"}}
    for name, fields in new.items():
        assert fields <= set(schemas[name]["properties"])
        assert not fields & set(schemas[name].get("required", [])), name


@pytest.mark.asyncio
async def test_too_many_failed_returns_end_there_too(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, anna: int) -> None:
    """Whoever shares the address with somebody who failed reads why on the page they left, and may still finish."""
    browser.cookies.clear()
    for _ in range(3):
        assert _ended(await browser.get(CALLBACK, params={"state": "x"}, headers={"Cookie": f"{oidc_flow.FLOW_COOKIE}=forged"})) == ("/", "OIDC_FAILED")
    await _signed_in(browser, engine, anna)
    back = await _link(browser, provider)
    assert _ended(back) == ("/settings", "OIDC_TOO_MANY_ATTEMPTS")
    assert oidc_flow.FLOW_COOKIE not in cookies_set(back), "the round is not over"
    assert await _links(engine, anna) == {}


@pytest.mark.asyncio
async def test_a_no_at_the_provider_ends_there_too(browser: httpx.AsyncClient, provider: httpx.ASGITransport, anna: int) -> None:
    begun = await browser.post(LINK, json={"current_password": PASSWORD, "redirect": "/settings#security"})
    back = await browser.get(await at_the_provider(provider, begun.json()["authorization_url"], CARLA, "deny"))
    assert back.headers["location"] == "/settings?auth_error=OIDC_DENIED#security"


@pytest.mark.asyncio
async def test_a_round_nobody_knows_does_nothing(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> None:
    """A cookie of a later version: never a sign-in, never a new account."""
    begun = await browser.get(START)
    flow = oidc_flow.unpack(browser.cookies.get(oidc_flow.FLOW_COOKIE))
    object.__setattr__(flow, "kind", "tomorrow")
    browser.cookies.clear()
    address = await at_the_provider(provider, begun.headers["location"], CARLA)
    assert _ended(await browser.get(address, headers={"Cookie": f"{oidc_flow.FLOW_COOKIE}={oidc_flow.pack(flow)}"})) == ("/", "OIDC_FAILED")
    async with AsyncSession(engine) as session:
        assert len((await session.execute(select(User))).scalars().all()) == 1
    assert CALLBACK in address
    with pytest.raises(OidcProtocolError):
        oidc_flow.unpack(oidc_flow.pack(flow))
