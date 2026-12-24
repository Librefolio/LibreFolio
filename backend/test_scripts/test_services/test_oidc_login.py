"""The sign-in through a provider, from the button to the page to land on (lot OD-2, plan 06_oidcAccess of release 1.5).

The server's own app in this process on a private database, and the test lane's fake provider in an app of its own, which
LibreFolio reaches through ``oidc_client.http_client``: a whole round with real tickets, no network. Pinned:

1. **A round**: the start sends to the provider and keeps the round in its cookie; the return opens the same session a
   password does, lands on the page asked for, and clears the cookie. Nothing may cache either answer.
2. **What can go wrong** is a code in ``/?auth_error=``, never JSON: before the ticket is checked there is one code for
   every fault of the round, and a return is never used twice nor by another browser.
3. **The limit** of the failed returns per address; the good ones do not count.
4. **The invitation** starts with a POST, so its token is in no address; the app must be open at its public address.
5. **The public configuration**: what the login page shows, and nothing when the variables cannot be used.
6. **The fake provider** has no route outside a test lane, in the server's app and in any other.
7. **Today's rule of a blocked instance**, and of one over its user limit: the round does not answer (lot OD-B opens it).
"""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import AsyncIterator
from pathlib import Path
from urllib.parse import parse_qs, parse_qsl, urlencode, urlsplit

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool
from sqlmodel import SQLModel
from structlog.testing import capture_logs

from backend.app.api.fake_oidc_provider import FAKE_PROVIDER_PATH, install_fake_provider
from backend.app.api.v1.auth import SESSION_COOKIE_NAME
from backend.app.api.v1.auth_oidc import AUTH_ERROR_CODES
from backend.app.config import API_V1_PREFIX
from backend.app.db.models import AccountTokenPurpose, GlobalSetting, User, UserIdentity
from backend.app.db.session import get_session_generator
from backend.app.services.accounts import auth_service, oidc_client, oidc_flow, oidc_identity, password_login, registration_service, settings_service, token_service
from backend.app.services.email import delivery, verification
from backend.app.services.platform.attempt_store import StoredWindowLimiter
from backend.app.utils.runtime.rate_window import SlidingWindowLimiter

HOME = "http://librefolio.test"
ISSUER = f"{HOME}{FAKE_PROVIDER_PATH}"
START, CALLBACK, INVITE = (f"{API_V1_PREFIX}/auth/oidc/{name}" for name in ("start", "callback", "invite"))
CARLA = {"as_sub": "subject-of-carla", "as_email": "carla@casa.example", "as_email_verified": "true", "as_preferred_username": "carla"}


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for name in list(os.environ):
        if name.startswith("LIBREFOLIO_"):
            monkeypatch.delenv(name)
    for name, value in {
        "LIBREFOLIO_TEST_MODE": "1",
        "LIBREFOLIO_TEST_LANE_ID": "oidc-login-tests",
        "LIBREFOLIO_TEST_DATA_DIR": str(tmp_path / "data"),
        "LIBREFOLIO_PUBLIC_URL": HOME,
        "LIBREFOLIO_OIDC_ISSUER": ISSUER,
        "LIBREFOLIO_OIDC_CLIENT_ID": "librefolio",
        "LIBREFOLIO_OIDC_BUTTON_LABEL": "Casa",
    }.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(auth_service, "BCRYPT_ROUNDS", 4)
    monkeypatch.setattr(oidc_identity, "CALLBACK_BY_ADDRESS", StoredWindowLimiter("oidc.callback", 3, 900))
    monkeypatch.setattr(delivery, "ADDRESS_BUDGET", SlidingWindowLimiter(20, 3600))
    monkeypatch.setattr(delivery, "INSTANCE_BUDGET", SlidingWindowLimiter(50, 3600, max_keys=1))
    password_login._report_invalid.cache_clear()
    oidc_client.forget_providers()


@pytest.fixture(autouse=True)
def provider(environment: None, monkeypatch: pytest.MonkeyPatch) -> httpx.ASGITransport:
    """The fake provider, reached by LibreFolio and by the browser of a test."""
    provider_app = FastAPI()
    install_fake_provider(provider_app)
    transport = httpx.ASGITransport(app=provider_app)
    monkeypatch.setattr(oidc_client, "http_client", lambda: httpx.AsyncClient(transport=transport))
    return transport


@pytest_asyncio.fixture
async def engine(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    """A database with one administrator and the registration open."""
    private = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'login.db'}", poolclass=NullPool)
    try:
        async with private.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(private) as session:
            await settings_service.initialize_global_settings(session)
            session.add(User(username="zq-admin", email="zq-admin@zq.example.com", hashed_password=auth_service.hash_password("Correct-Horse-9!"), is_superuser=True))
            await session.execute(update(GlobalSetting).where(GlobalSetting.key == "registration_mode").values(value="open"))
            await session.commit()
        yield private
    finally:
        await private.dispose()


@pytest_asyncio.fixture
async def browser(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[httpx.AsyncClient]:
    """A browser on the server's own app: it keeps cookies and follows no redirect by itself."""
    from backend.app.main import app  # noqa: PLC0415 — the server's own app, imported by the fixture that needs it

    async def private_session() -> AsyncIterator[AsyncSession]:
        async with AsyncSession(engine, expire_on_commit=False) as session:
            yield session

    monkeypatch.setitem(app.dependency_overrides, get_session_generator, private_session)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=HOME) as client:
        yield client


async def _at_the_provider(provider: httpx.ASGITransport, address: str, person: dict[str, str], decision: str = "enter") -> str:
    """The person decides on the provider's page ``address``; where the provider sends the browser back."""
    async with httpx.AsyncClient(transport=provider, base_url=HOME) as client:
        page = await client.get(address)
        assert (page.status_code, "fake-provider-enter" in page.text) == (200, True)
        answer = await client.get(f"{FAKE_PROVIDER_PATH}/decide", params={**dict(parse_qsl(urlsplit(address).query)), **person, "decision": decision})
    assert answer.status_code == 302, answer.text
    return answer.headers["location"]


async def _round(browser: httpx.AsyncClient, provider: httpx.ASGITransport, person: dict[str, str] | None = None, *, decision: str = "enter", redirect: str | None = None) -> httpx.Response:
    begun = await browser.get(START, params={"redirect": redirect} if redirect else None)
    assert begun.status_code == 302
    return await browser.get(await _at_the_provider(provider, begun.headers["location"], person or CARLA, decision))


def _error(response: httpx.Response) -> str:
    """The code of a refused round, whose answer has the shape every one of them has."""
    assert (response.status_code, response.headers["cache-control"]) == (302, "no-store")
    assert SESSION_COOKIE_NAME not in response.cookies
    where = urlsplit(response.headers["location"])
    assert (where.scheme, where.netloc, where.path) == ("", "", "/")
    code = parse_qs(where.query)["auth_error"][0]
    assert code in AUTH_ERROR_CODES
    return code


def _cookies_set(response: httpx.Response) -> dict[str, str]:
    return {line.partition("=")[0]: line.lower() for line in response.headers.get_list("set-cookie")}


# =============================================================================
# 1. A ROUND
# =============================================================================


@pytest.mark.asyncio
async def test_a_round_opens_the_session_and_lands_on_the_page(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine) -> None:
    begun = await browser.get(START, params={"redirect": "/assets/34?tab=risk"})
    assert (begun.status_code, begun.headers["cache-control"]) == (302, "no-store")
    assert begun.headers["location"].startswith(f"{ISSUER}/authorize?")
    kept = _cookies_set(begun)[oidc_flow.FLOW_COOKIE]
    for part in ("httponly", "samesite=lax", "path=/api/v1/auth/oidc", "max-age=3600"):
        assert part in kept
    assert "secure" not in kept, "http here; as the session cookie on https"

    back = await browser.get(await _at_the_provider(provider, begun.headers["location"], CARLA))
    assert (back.status_code, back.headers["location"], back.headers["cache-control"]) == (302, "/assets/34?tab=risk", "no-store")
    cookies = _cookies_set(back)
    assert "httponly" in cookies[SESSION_COOKIE_NAME]
    assert "max-age=0" in cookies[oidc_flow.FLOW_COOKIE], "the round is over"
    me = await browser.get(f"{API_V1_PREFIX}/auth/me")
    assert (me.status_code, me.json()["user"]["username"]) == (200, "carla")

    async with AsyncSession(engine) as session:
        first = (await session.execute(select(UserIdentity.user_id, UserIdentity.last_login_at))).one()
        assert first.last_login_at is not None


@pytest.mark.asyncio
@pytest.mark.parametrize("redirect", [None, "//evil.example", "https://evil.example"])
async def test_any_other_page_is_the_dashboard(browser: httpx.AsyncClient, provider: httpx.ASGITransport, redirect: str | None) -> None:
    assert (await _round(browser, provider, redirect=redirect)).headers["location"] == "/dashboard"


@pytest.mark.asyncio
async def test_the_verification_link_goes_after_the_answer(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> None:
    async with AsyncSession(engine) as session:
        await session.execute(update(GlobalSetting).where(GlobalSetting.key == "require_email_verification").values(value="true"))
        await session.commit()
    monkeypatch.setenv("LIBREFOLIO_SMTP_HOST", "smtp.zq-host.example.com")
    monkeypatch.setenv("LIBREFOLIO_SMTP_FROM", "LibreFolio <noreply@example.com>")
    sent: list[int] = []

    async def work(user_id: int, *, engine: object) -> None:
        sent.append(user_id)

    monkeypatch.setattr(verification, "registration_email_work", work)
    assert _error(await _round(browser, provider, {key: value for key, value in CARLA.items() if key != "as_email_verified"})) == "EMAIL_NOT_VERIFIED"
    assert len(sent) == 1


# =============================================================================
# 2. WHAT CAN GO WRONG
# =============================================================================


@pytest.mark.asyncio
async def test_a_person_who_says_no(browser: httpx.AsyncClient, provider: httpx.ASGITransport) -> None:
    refused = await _round(browser, provider, decision="deny")
    assert _error(refused) == "OIDC_DENIED"
    assert "max-age=0" in _cookies_set(refused)[oidc_flow.FLOW_COOKIE]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"state": "another"}, "OIDC_FAILED"),
        ({"state": None}, "OIDC_FAILED"),
        ({"state": "\u00e8"}, "OIDC_FAILED"),
        ({"iss": "https://other.example"}, "OIDC_FAILED"),
        ({"iss": None}, "OIDC_FAILED"),
        ({"code": None}, "OIDC_FAILED"),
        ({"code": "invented"}, "OIDC_FAILED"),
        ({"code": None, "error": "temporarily_unavailable"}, "OIDC_UNAVAILABLE"),
        ({"code": None, "error": "login_required"}, "OIDC_DENIED"),
        ({"code": None, "error": "invalid_scope"}, "OIDC_FAILED"),
        ({"state": "another", "error": "access_denied"}, "OIDC_FAILED"),
    ],
)
async def test_a_return_that_is_not_the_one_expected(browser: httpx.AsyncClient, provider: httpx.ASGITransport, change: dict[str, str | None], code: str) -> None:
    begun = await browser.get(START)
    back = await _at_the_provider(provider, begun.headers["location"], CARLA)
    query = {**dict(parse_qsl(urlsplit(back).query)), **change}
    answer = await browser.get(f"{CALLBACK}?{urlencode({name: value for name, value in query.items() if value is not None})}")
    assert _error(answer) == code
    assert _error(await browser.get(back)) == "OIDC_FLOW_EXPIRED", "one return, one round"


@pytest.mark.asyncio
async def test_a_return_is_of_the_browser_that_began_and_of_one_time(browser: httpx.AsyncClient, provider: httpx.ASGITransport) -> None:
    begun = await browser.get(START)
    cookie = begun.cookies[oidc_flow.FLOW_COOKIE]
    back = await _at_the_provider(provider, begun.headers["location"], CARLA)
    browser.cookies.clear()
    assert _error(await browser.get(back)) == "OIDC_FLOW_EXPIRED", "another browser has no round: nobody is signed in to somebody else's account"
    again = {"Cookie": f"{oidc_flow.FLOW_COOKIE}={cookie}"}
    assert (await browser.get(back, headers=again)).headers["location"] == "/dashboard"
    browser.cookies.clear()
    assert _error(await browser.get(back, headers=again)) == "OIDC_FAILED", "the code is spent"


@pytest.mark.asyncio
async def test_a_provider_that_cannot_be_used(browser: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    monkeypatch.setattr(oidc_client, "http_client", lambda: httpx.AsyncClient(transport=httpx.MockTransport(refuse)))
    down = await browser.get(START)
    assert (_error(down), oidc_flow.FLOW_COOKIE in down.cookies) == ("OIDC_UNAVAILABLE", False)
    for variable in ("LIBREFOLIO_OIDC_CLIENT_ID", "LIBREFOLIO_OIDC_ISSUER"):
        monkeypatch.delenv(variable)
        assert _error(await browser.get(START)) == "OIDC_FAILED"
        assert _error(await browser.get(CALLBACK)) == "OIDC_FAILED"
    assert (await browser.post(INVITE, json={"invite_token": "x"})).status_code == 404


@pytest.mark.asyncio
async def test_an_error_nobody_expected_is_a_code_and_a_line_without_the_person(browser: httpx.AsyncClient, provider: httpx.ASGITransport, monkeypatch: pytest.MonkeyPatch) -> None:
    from sqlalchemy.exc import OperationalError  # noqa: PLC0415 — this case alone

    async def broken(*_args: object, **_more: object) -> None:
        raise OperationalError("SELECT 1", {"email": CARLA["as_email"]}, Exception("disk I/O error"))

    monkeypatch.setattr(oidc_identity, "sign_in", broken)
    with capture_logs() as logs:
        assert _error(await _round(browser, provider)) == "OIDC_FAILED"
    lines = [line for line in logs if line.get("reason") == "OperationalError"]
    assert len(lines) == 1 and lines[0]["log_level"] == "error"
    assert CARLA["as_email"] not in repr(logs)


@pytest.mark.asyncio
@pytest.mark.parametrize("raised", [registration_service.RegistrationError("USERNAME_INVALID", "too short"), oidc_identity.SignInRefusedError("SOMETHING_NEW")], ids=["of-the-registration", "of-the-sign-in"])
async def test_a_code_the_login_page_does_not_know_never_leaves(browser: httpx.AsyncClient, provider: httpx.ASGITransport, monkeypatch: pytest.MonkeyPatch, raised: Exception) -> None:
    async def refuse(*_args: object, **_more: object) -> None:
        raise raised

    monkeypatch.setattr(registration_service, "open_account", refuse)
    with capture_logs() as logs:
        assert _error(await _round(browser, provider)) == "OIDC_FAILED"
    assert [line for line in logs if line["log_level"] == "error"], "a fault of ours is an error in the log"


# =============================================================================
# 3. THE LIMIT
# =============================================================================


@pytest.mark.asyncio
async def test_failed_returns_are_limited_per_address_and_good_ones_are_not_counted(browser: httpx.AsyncClient, provider: httpx.ASGITransport, monkeypatch: pytest.MonkeyPatch) -> None:
    for _ in range(4):
        assert (await _round(browser, provider)).headers["location"] == "/dashboard"
        assert _error(await browser.get(CALLBACK)) == "OIDC_FLOW_EXPIRED", "not a guess: not counted"
    browser.cookies.clear()
    forged = {"Cookie": f"{oidc_flow.FLOW_COOKIE}=forged"}
    codes = [_error(await browser.get(CALLBACK, params={"state": "x"}, headers=forged)) for _ in range(4)]
    assert codes == ["OIDC_FAILED"] * 3 + ["OIDC_TOO_MANY_ATTEMPTS"]
    monkeypatch.setenv("LIBREFOLIO_LOGIN_LIMIT", "off")
    assert _error(await browser.get(CALLBACK, params={"state": "x"}, headers=forged)) == "OIDC_FAILED"


# =============================================================================
# 4. THE INVITATION
# =============================================================================


@pytest_asyncio.fixture
async def invitation(engine: AsyncEngine) -> str:
    async with AsyncSession(engine) as session:
        await session.execute(update(GlobalSetting).where(GlobalSetting.key == "registration_mode").values(value="invite"))
        issued = await registration_service.create_invite(session, created_by_user_id=None, grants_admin=True)
        await session.commit()
        return issued.token


@pytest.mark.asyncio
async def test_an_invitation_opens_the_account_and_its_token_is_in_no_address(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, invitation: str) -> None:
    assert _error(await _round(browser, provider)) == "OIDC_NO_ACCOUNT"
    begun = await browser.post(INVITE, json={"invite_token": invitation, "redirect": "/assets"}, headers={"Origin": HOME})
    assert (begun.status_code, begun.headers["cache-control"]) == (200, "no-store")
    address = begun.json()["authorization_url"]
    assert invitation not in address
    back = await browser.get(await _at_the_provider(provider, address, CARLA))
    assert back.headers["location"] == "/assets"
    async with AsyncSession(engine) as session:
        assert (await session.execute(select(User.is_superuser).where(User.username == "carla"))).scalar_one() is True
        assert (await token_service.inspect_token(session, invitation, AccountTokenPurpose.INVITE)).status == token_service.TokenStatus.CONSUMED


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("origin", "status"),
    [(None, 200), ("null", 200), (HOME, 200), ("http://LIBREFOLIO.test:80", 200), ("http://192.0.2.5:6040", 409), ("https://librefolio.test", 409), ("http://librefolio.test:99999", 409)],
)
async def test_the_app_must_be_open_at_its_public_address(browser: httpx.AsyncClient, invitation: str, origin: str | None, status: int) -> None:
    answer = await browser.post(INVITE, json={"invite_token": invitation}, headers={"Origin": origin} if origin else {})
    assert answer.status_code == status
    if status == 409:
        assert (answer.json()["detail"]["error_code"], answer.json()["detail"]["address"]) == ("OIDC_WRONG_ADDRESS", HOME)


@pytest.mark.asyncio
async def test_an_invitation_that_is_not_one(browser: httpx.AsyncClient) -> None:
    answer = await browser.post(INVITE, json={"invite_token": "not-an-invitation"})
    assert (answer.status_code, answer.json()["detail"]["error_code"]) == (400, "INVITE_INVALID")
    assert oidc_flow.FLOW_COOKIE not in answer.cookies


# =============================================================================
# 5. THE PUBLIC CONFIGURATION
# =============================================================================


@pytest.mark.asyncio
async def test_what_the_login_page_reads(browser: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def accounts() -> dict[str, object]:
        answer = await browser.get(f"{API_V1_PREFIX}/system/instance")
        assert answer.status_code == 200
        return answer.json()["accounts"]

    shown = await accounts()
    assert (shown["provider"], shown["password_login"]) == ({"label": "Casa", "start_url": f"{HOME}{START}"}, "on")
    monkeypatch.setenv("LIBREFOLIO_PASSWORD_LOGIN", "admins")
    assert (await accounts())["password_login"] == "admins"
    monkeypatch.delenv("LIBREFOLIO_OIDC_CLIENT_ID")
    assert (await accounts())["provider"] is None, "variables that cannot be used: no button, and an answer all the same"
    monkeypatch.delenv("LIBREFOLIO_OIDC_ISSUER")
    monkeypatch.delenv("LIBREFOLIO_PASSWORD_LOGIN")
    shown = await accounts()
    assert (shown["provider"], shown["password_login"]) == (None, "on")


# =============================================================================
# 6. THE FAKE PROVIDER
# =============================================================================


DISCOVERY = f"{FAKE_PROVIDER_PATH}/.well-known/openid-configuration"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("variables", "status"),
    [
        pytest.param({}, 404, id="an-install"),
        pytest.param({"LIBREFOLIO_TEST_MODE": "1"}, 404, id="test-mode-alone"),
        pytest.param({"LIBREFOLIO_TEST_LANE_ID": "oidc-login-tests"}, 404, id="a-lane-id-alone"),
        pytest.param({"LIBREFOLIO_TEST_MODE": "1", "LIBREFOLIO_TEST_LANE_ID": "oidc-login-tests"}, 200, id="a-test-lane"),
    ],
)
async def test_only_a_test_lane_has_the_fake_provider(monkeypatch: pytest.MonkeyPatch, variables: dict[str, str], status: int) -> None:
    for name in ("LIBREFOLIO_TEST_MODE", "LIBREFOLIO_TEST_LANE_ID"):
        monkeypatch.delenv(name)
    for name, value in variables.items():
        monkeypatch.setenv(name, value)
    app = FastAPI()
    install_fake_provider(app)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=HOME) as client:
        assert (await client.get(DISCOVERY)).status_code == status


#: Asked by a request: ``app.routes`` does not list the routes of an included router.
_ASK_THE_SERVERS_APP = f"""
import asyncio, httpx
from backend.app.main import app

async def ask():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="{HOME}") as client:
        answer = await client.get("{DISCOVERY}")
        print("PROVIDER", '"token_endpoint"' in answer.text)

asyncio.run(ask())
"""


@pytest.mark.parametrize("lane", [False, True], ids=["an-install", "a-test-lane"])
def test_the_servers_app_has_the_fake_provider_only_in_a_test_lane(tmp_path: Path, lane: bool) -> None:
    """In a process of its own: the app is built when it is imported."""
    variables = {name: value for name, value in os.environ.items() if not name.startswith("LIBREFOLIO_")} | {"LIBREFOLIO_DATA_DIR": str(tmp_path / "prod"), "LIBREFOLIO_TEST_DATA_DIR": str(tmp_path / "test")}
    if lane:
        variables |= {"LIBREFOLIO_TEST_MODE": "1", "LIBREFOLIO_TEST_LANE_ID": "oidc-login-tests"}
    done = subprocess.run([sys.executable, "-c", _ASK_THE_SERVERS_APP], env=variables, capture_output=True, text=True, timeout=120, check=False)  # noqa: S603 — this interpreter, a fixed line
    assert done.returncode == 0, done.stderr[-2000:]
    assert f"PROVIDER {lane}" in done.stdout


# =============================================================================
# 7. A BLOCKED INSTANCE, TODAY
# =============================================================================


@pytest_asyncio.fixture(params=["blocked", "over-the-limit"])
async def closed(request: pytest.FixtureRequest, engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> None:
    if request.param == "blocked":
        monkeypatch.setenv("LIBREFOLIO_BLOCKED", "1")
        return
    monkeypatch.setenv("LIBREFOLIO_MAX_USERS", "1")
    async with AsyncSession(engine) as session:
        session.add(User(username="zq-second", email="zq-second@zq.example.com", hashed_password=auth_service.NO_PASSWORD))
        await session.commit()


@pytest.mark.asyncio
async def test_a_closed_instance_answers_no_round_until_od_b(browser: httpx.AsyncClient, closed: None) -> None:
    """Lot OD-B lets a linked account in here; until then nobody goes through, and nothing is written."""
    for method, path in (("GET", START), ("GET", CALLBACK), ("POST", INVITE)):
        answer = await browser.request(method, path, json={"invite_token": "x"} if method == "POST" else None)
        assert (answer.status_code, answer.json()["detail"]) == (401, "Not authenticated"), "the answer of every closed route without a session"
        assert oidc_flow.FLOW_COOKIE not in answer.cookies
