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
7. **A closed instance**, blocked or over its user limit: a linked and active account comes in, nobody else gets an account or a
   link, and a round begun before writes nothing.
"""

# ruff: noqa: F811 — a test asks for the imported fixtures by name

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, parse_qsl, urlencode, urlsplit

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession
from structlog.testing import capture_logs

from backend.app.api.fake_oidc_provider import FAKE_PROVIDER_PATH, install_fake_provider
from backend.app.api.v1.auth import SESSION_COOKIE_NAME
from backend.app.api.v1.auth_oidc import AUTH_ERROR_CODES
from backend.app.api.v1.instance_block import INSTANCE_BLOCKED_CODE
from backend.app.config import API_V1_PREFIX
from backend.app.db.models import AccountToken, AccountTokenPurpose, GlobalSetting, User, UserIdentity
from backend.app.services.accounts import auth_service, oidc_client, oidc_flow, oidc_identity, registration_service, token_service, user_service
from backend.app.services.email import verification
from backend.test_scripts.fixtures.oidc.rounds import CALLBACK, CARLA, HOME, INVITE, ISSUER, START, at_the_provider, browser, cookies_set, engine, environment, provider  # noqa: F401 — the fixtures are used by name


async def _round(browser: httpx.AsyncClient, provider: httpx.ASGITransport, person: dict[str, str] | None = None, *, decision: str = "enter", redirect: str | None = None) -> httpx.Response:
    begun = await browser.get(START, params={"redirect": redirect} if redirect else None)
    assert begun.status_code == 302
    return await browser.get(await at_the_provider(provider, begun.headers["location"], person or CARLA, decision))


def _error(response: httpx.Response) -> str:
    """The code of a refused round, whose answer has the shape every one of them has."""
    assert (response.status_code, response.headers["cache-control"]) == (302, "no-store")
    assert SESSION_COOKIE_NAME not in response.cookies
    where = urlsplit(response.headers["location"])
    assert (where.scheme, where.netloc, where.path) == ("", "", "/")
    code = parse_qs(where.query)["auth_error"][0]
    assert code in AUTH_ERROR_CODES
    return code


# =============================================================================
# 1. A ROUND
# =============================================================================


@pytest.mark.asyncio
async def test_a_round_opens_the_session_and_lands_on_the_page(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine) -> None:
    begun = await browser.get(START, params={"redirect": "/assets/34?tab=risk"})
    assert (begun.status_code, begun.headers["cache-control"]) == (302, "no-store")
    assert begun.headers["location"].startswith(f"{ISSUER}/authorize?")
    kept = cookies_set(begun)[oidc_flow.FLOW_COOKIE]
    for part in ("httponly", "samesite=lax", "path=/api/v1/auth/oidc", "max-age=3600"):
        assert part in kept
    assert "secure" not in kept, "http here; as the session cookie on https"

    back = await browser.get(await at_the_provider(provider, begun.headers["location"], CARLA))
    assert (back.status_code, back.headers["location"], back.headers["cache-control"]) == (302, "/assets/34?tab=risk", "no-store")
    cookies = cookies_set(back)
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
    assert "max-age=0" in cookies_set(refused)[oidc_flow.FLOW_COOKIE]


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
    back = await at_the_provider(provider, begun.headers["location"], CARLA)
    query = {**dict(parse_qsl(urlsplit(back).query)), **change}
    answer = await browser.get(f"{CALLBACK}?{urlencode({name: value for name, value in query.items() if value is not None})}")
    assert _error(answer) == code
    assert _error(await browser.get(back)) == "OIDC_FLOW_EXPIRED", "one return, one round"


@pytest.mark.asyncio
async def test_a_return_is_of_the_browser_that_began_and_of_one_time(browser: httpx.AsyncClient, provider: httpx.ASGITransport) -> None:
    begun = await browser.get(START)
    cookie = begun.cookies[oidc_flow.FLOW_COOKIE]
    back = await at_the_provider(provider, begun.headers["location"], CARLA)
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
    back = await browser.get(await at_the_provider(provider, address, CARLA))
    assert back.headers["location"] == "/assets"
    async with AsyncSession(engine) as session:
        assert (await session.execute(select(User.is_superuser).where(User.username == "carla"))).scalar_one() is True
        assert (await token_service.inspect_token(session, invitation, AccountTokenPurpose.INVITE)).status == token_service.TokenStatus.CONSUMED


@pytest.mark.asyncio
async def test_a_failed_round_says_it_came_from_an_invitation(browser: httpx.AsyncClient, provider: httpx.ASGITransport, invitation: str) -> None:
    """«Try again» on the login page would not use the invitation: the page has to know. A plain sign-in says nothing."""
    begun = await browser.post(INVITE, json={"invite_token": invitation})
    back = await browser.get(await at_the_provider(provider, begun.json()["authorization_url"], CARLA, "deny"))
    assert back.headers["location"] == "/?auth_error=OIDC_DENIED&auth_from=invite"
    assert (await _round(browser, provider, decision="deny")).headers["location"] == "/?auth_error=OIDC_DENIED"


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
# 7. AN INSTANCE THAT IS BLOCKED, OR OVER ITS USER LIMIT
# =============================================================================

LINK, SYNC, RESET_LINK = (f"{API_V1_PREFIX}/auth/oidc/{name}" for name in ("link", "sync", "reset-link"))
PASSWORD = "Correct-Horse-9!"
Close = Callable[[], Awaitable[str]]


@pytest.fixture(params=["blocked", "over-the-limit"])
def close(request: pytest.FixtureRequest, engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> Close:
    """Closes the instance when called; the code whoever has no way in reads then."""

    async def block() -> str:
        monkeypatch.setenv("LIBREFOLIO_BLOCKED", "1")
        return INSTANCE_BLOCKED_CODE

    async def go_over() -> str:
        await _account(engine, "zq-second")
        monkeypatch.setenv("LIBREFOLIO_MAX_USERS", "1")
        return "USER_LIMIT_REACHED"

    return block if request.param == "blocked" else go_over


async def _account(engine: AsyncEngine, username: str, *, subject: str | None = None, password: bool = False, **fields: Any) -> int:
    """An account of the app, linked to ``subject`` at the provider; its id."""
    async with AsyncSession(engine) as session:
        user = User(username=username, email=f"{username}@zq.example.com", hashed_password=auth_service.hash_password(PASSWORD) if password else auth_service.NO_PASSWORD, **fields)
        session.add(user)
        await session.flush()
        user_id = user.id
        if subject:
            session.add(UserIdentity(user_id=user_id, issuer=ISSUER, subject=subject))
        await session.commit()
    return user_id


async def _everything(engine: AsyncEngine) -> list[dict[str, Any]]:
    """Every account, link and token there is, to see that nothing moved."""
    async with AsyncSession(engine) as session:
        return [row.model_dump(warnings=False) for model in (User, UserIdentity, AccountToken) for row in (await session.execute(select(model).order_by(model.id))).scalars()]


@pytest.mark.asyncio
@pytest.mark.parametrize("admin", [False, True], ids=["ordinary", "administrator"])
async def test_a_closed_instance_lets_a_linked_account_in(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, close: Close, admin: bool) -> None:
    """The provider may be the only way in there is: to the page that says why, the backup, the deletion of the account and,
    over the limit, the choice of who stays. The sign-in is counted; the address of the provider waits for the reopening."""
    user_id = await _account(engine, "zq-carla", subject=CARLA["as_sub"], is_superuser=admin)
    code = await close()
    back = await _round(browser, provider)
    assert (back.status_code, back.headers["location"]) == (302, "/dashboard")
    assert SESSION_COOKIE_NAME in cookies_set(back)

    async with AsyncSession(engine) as session:
        user = (await session.execute(select(User).where(User.id == user_id))).scalar_one()
        used = (await session.execute(select(UserIdentity.last_login_at).where(UserIdentity.user_id == user_id))).scalar_one()
    assert (user.login_count, used is not None) == (1, True)
    assert (user.email, user.email_verified_at, user.session_version) == ("zq-carla@zq.example.com", None, 0)

    async def status(path: str) -> int:
        return (await browser.get(f"{API_V1_PREFIX}{path}")).status_code

    assert (await status("/auth/me"), await status("/auth/users/me/deletion-preview"), await status("/brokers")) == (200, 200, 423)
    over = code == "USER_LIMIT_REACHED"
    assert await status("/backup/instance/options") == (200 if admin else 423 if over else 403)
    assert await status("/users/over-limit") == (200 if admin and over else 423)


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["open", "invite", "disabled"])
@pytest.mark.parametrize("taken", [False, True], ids=["a-new-address", "an-address-of-an-account"])
async def test_a_closed_instance_opens_no_account(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, close: Close, mode: str, taken: bool) -> None:
    """One answer whatever the registration rule: an invitation, or another address, would not help."""
    async with AsyncSession(engine) as session:
        await session.execute(update(GlobalSetting).where(GlobalSetting.key == "registration_mode").values(value=mode))
        await session.commit()
    code = await close()
    before = await _everything(engine)
    person = CARLA | {"as_email": "zq-admin@zq.example.com"} if taken else CARLA
    assert _error(await _round(browser, provider, person)) == code
    assert await _everything(engine) == before


@pytest.mark.asyncio
@pytest.mark.parametrize("verified", ["true", "false"])
@pytest.mark.parametrize("waiting", [True, False], ids=["waits-for-its-email", "deactivated"])
async def test_a_closed_instance_wakes_nobody_up(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, close: Close, monkeypatch: pytest.MonkeyPatch, waiting: bool, verified: str) -> None:
    """An account that waits for its verification would be one more on an instance that has too many: it keeps waiting, and no
    email goes. A deactivated one reads what it always does."""
    user_id = await _account(engine, "zq-carla", subject=CARLA["as_sub"], is_active=False)
    if waiting:
        async with AsyncSession(engine) as session:
            await token_service.issue_token(session, AccountTokenPurpose.EMAIL_VERIFICATION, user_id=user_id, email="zq-carla@zq.example.com")
            await session.commit()
    sent: list[int] = []

    async def resend(_session: AsyncSession, user: User, **_details: object) -> None:
        sent.append(user.id)

    monkeypatch.setattr(verification, "resend_to_waiting", resend)
    code = await close()
    before = await _everything(engine)
    person = CARLA | {"as_email": "zq-carla@zq.example.com", "as_email_verified": verified}
    assert _error(await _round(browser, provider, person)) == (code if waiting else "ACCOUNT_DISABLED")
    assert (await _everything(engine), sent) == (before, [])


@pytest.mark.asyncio
@pytest.mark.parametrize("linked", [False, True], ids=["nobody-linked", "already-linked"])
async def test_an_invitation_begun_before_the_closing(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, close: Close, invitation: str, linked: bool) -> None:
    """It opens no account and stays valid. Whoever turns out to have one already comes in with it, as always."""
    if linked:
        await _account(engine, "zq-carla", subject=CARLA["as_sub"])
    begun = await browser.post(INVITE, json={"invite_token": invitation})
    code = await close()
    back = await browser.get(await at_the_provider(provider, begun.json()["authorization_url"], CARLA))
    assert back.headers["location"] == ("/dashboard" if linked else f"/?auth_error={code}&auth_from=invite")
    async with AsyncSession(engine) as session:
        assert (await token_service.inspect_token(session, invitation, AccountTokenPurpose.INVITE)).status == token_service.TokenStatus.VALID
        assert (await session.execute(select(User.id).where(User.username == "carla"))).scalar_one_or_none() is None


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["link", "sync", "reset_link"])
async def test_a_change_of_the_link_begun_before_the_closing(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, close: Close, kind: str) -> None:
    """Nothing is written and the administrator's link is not spent; Profile reads the code on its own page."""
    user_id = await _account(engine, "zq-carla", subject=CARLA["as_sub"] if kind == "sync" else None, password=kind == "link")
    async with AsyncSession(engine) as session:
        user = (await session.execute(select(User).where(User.id == user_id))).scalar_one()
        browser.cookies.set(SESSION_COOKIE_NAME, auth_service.create_jwt_token(user_id, 1, user.session_version), domain="librefolio.test")
        token = (await user_service.create_password_reset(session, user, created_by_user_id=user_id)).token
        await session.commit()
    path, body = {"link": (LINK, {"current_password": PASSWORD}), "sync": (SYNC, {}), "reset_link": (RESET_LINK, {"token": token})}[kind]
    begun = await browser.post(path, json=body)
    assert begun.status_code == 200, begun.text
    code = await close()
    before = await _everything(engine)
    back = await browser.get(await at_the_provider(provider, begun.json()["authorization_url"], CARLA))
    assert back.headers["location"] == (f"/?auth_error={code}&auth_from=reset_link" if kind == "reset_link" else f"/settings?auth_error={code}")
    assert await _everything(engine) == before
    refused = await browser.post(path, json=body)
    assert (refused.status_code, refused.json()["detail"]["code"]) == (423, INSTANCE_BLOCKED_CODE if code == INSTANCE_BLOCKED_CODE else "user_limit_exceeded"), "and none begins now"


@pytest.mark.asyncio
async def test_the_group_comes_before_the_closing(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, close: Close, monkeypatch: pytest.MonkeyPatch) -> None:
    """Whoever left the group reads that, and not the state of an instance that is no longer theirs."""
    await _account(engine, "zq-carla", subject=CARLA["as_sub"])
    monkeypatch.setenv("LIBREFOLIO_OIDC_ALLOWED_GROUP", "libre")
    await close()
    assert _error(await _round(browser, provider)) == "OIDC_GROUP_REQUIRED"


@pytest.mark.asyncio
async def test_the_block_wins_over_the_limit(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> None:
    await _account(engine, "zq-second")
    monkeypatch.setenv("LIBREFOLIO_MAX_USERS", "1")
    monkeypatch.setenv("LIBREFOLIO_BLOCKED", "1")
    assert _error(await _round(browser, provider)) == INSTANCE_BLOCKED_CODE


@pytest.mark.asyncio
async def test_a_closed_instance_begins_no_invitation(browser: httpx.AsyncClient, invitation: str, close: Close) -> None:
    """The answer of every closed route without a session."""
    await close()
    answer = await browser.post(INVITE, json={"invite_token": invitation})
    assert (answer.status_code, answer.json()["detail"]) == (401, "Not authenticated")
    assert oidc_flow.FLOW_COOKIE not in answer.cookies
