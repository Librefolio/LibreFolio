"""How long a session lasts (lot OD-S, plan 06_oidcAccess of release 1.5), on the harness of ``fixtures/oidc/rounds.py``.

1. **Born from the provider**: never longer than 24 hours, whatever the instance's own duration: whoever is removed there
   comes back through it, and is refused, within a day.
2. **Born from a password**: as long as the instance says, and closing the password ends none that is open: the next sign-in
   is refused. A cookie of before this release says nothing: a password.
3. **A cookie renewed** by a change of password or of address says where the sign-in came from, and lasts as long as the
   instance says only while a password may open the account again. Otherwise it ends when the one before did: a change would
   put off for ever the return through the provider.
4. **``GET /auth/me``** says where the session came from.
"""

# ruff: noqa: F811 — a test asks for the imported fixtures by name

from __future__ import annotations

import time
from typing import Any

import httpx
import jwt
import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from backend.app.api.v1.auth import SESSION_COOKIE_NAME
from backend.app.config import API_V1_PREFIX
from backend.app.db.models import AccountTokenPurpose, GlobalSetting, User, UserIdentity
from backend.app.main import app
from backend.app.services.accounts import auth_service, token_service
from backend.test_scripts.fixtures.oidc.rounds import CARLA, ISSUER, START, at_the_provider, browser, cookies_set, engine, environment, provider  # noqa: F401 — the fixtures are used by name

PASSWORD, NEW_PASSWORD = "Correct-Horse-9!", "Another-Horse-7!"
HOUR = 3600
DAY = 24 * HOUR
MONTH = 720
ME = f"{API_V1_PREFIX}/auth/me"


async def _set(engine: AsyncEngine, key: str, value: object) -> None:
    async with AsyncSession(engine) as session:
        await session.execute(update(GlobalSetting).where(GlobalSetting.key == key).values(value=str(value)))
        await session.commit()


async def _account(engine: AsyncEngine, *, password: bool = True, admin: bool = False) -> int:
    """Carla's account, linked to her at the provider; its id."""
    async with AsyncSession(engine) as session:
        user = User(username="carla", email=CARLA["as_email"], hashed_password=auth_service.hash_password(PASSWORD) if password else auth_service.NO_PASSWORD, is_superuser=admin)
        session.add(user)
        await session.flush()
        user_id = user.id
        session.add(UserIdentity(user_id=user_id, issuer=ISSUER, subject=CARLA["as_sub"]))
        await session.commit()
        return user_id


def _signed_in(browser: httpx.AsyncClient, user_id: int, *, hours_ago: float, lasts: float = MONTH, **said: Any) -> int:
    """A session of the account that signed in ``hours_ago`` and ``lasts`` so many hours from then; when it ends."""
    moment = int(time.time() - hours_ago * HOUR)
    ends = int(moment + lasts * HOUR)
    token = jwt.encode({"sub": str(user_id), "sv": 0, "iat": moment, "exp": ends, **said}, auth_service._JWT_SECRET, algorithm="HS256")
    browser.cookies.set(SESSION_COOKIE_NAME, token, domain="librefolio.test")
    return ends


def _session(response: httpx.Response) -> tuple[dict[str, Any], int]:
    """The session a response gives: what its token says, and how long the browser keeps it."""
    line = next(line for line in response.headers.get_list("set-cookie") if line.startswith(f"{SESSION_COOKIE_NAME}="))
    token = line.split(";")[0].partition("=")[2]
    kept = next(part for part in line.lower().split("; ") if part.startswith("max-age="))
    return jwt.decode(token, options={"verify_signature": False}), int(kept.partition("=")[2])


# =============================================================================
# 1. BORN FROM THE PROVIDER
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize(("hours", "expected"), [(MONTH, DAY), (24, DAY), (5, 5 * HOUR)])
async def test_a_session_from_the_provider_lasts_a_day_at_most(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine, hours: int, expected: int) -> None:
    await _set(engine, "session_ttl_hours", hours)
    begun = await browser.get(START)
    said, kept = _session(await browser.get(await at_the_provider(provider, begun.headers["location"], CARLA)))
    assert said["exp"] - said["iat"] == expected
    assert kept == expected, "the browser drops it with the token"
    assert (await browser.get(ME)).json()["session_origin"] == "provider"


@pytest.mark.asyncio
async def test_a_session_from_a_password_lasts_as_the_instance_says(browser: httpx.AsyncClient, engine: AsyncEngine) -> None:
    await _set(engine, "session_ttl_hours", MONTH)
    await _account(engine)
    said, kept = _session(await browser.post(f"{API_V1_PREFIX}/auth/login", json={"username": "carla", "password": PASSWORD}))
    assert (said["exp"] - said["iat"], kept) == (MONTH * HOUR, MONTH * HOUR)
    assert (await browser.get(ME)).json()["session_origin"] == "password"


# =============================================================================
# 2. BORN FROM A PASSWORD
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["admins", "off"])
@pytest.mark.parametrize(("hours_ago", "status"), [(25, 200), (29 * 24, 200), (MONTH + 1, 401)])
async def test_closing_the_password_ends_no_open_session(browser: httpx.AsyncClient, engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch, mode: str, hours_ago: int, status: int) -> None:
    """It stands until its token ends; the next sign-in is refused. A cookie of before this release is one of them."""
    _signed_in(browser, await _account(engine), hours_ago=hours_ago)
    monkeypatch.setenv("LIBREFOLIO_PASSWORD_LOGIN", mode)
    answer = await browser.get(ME)
    assert answer.status_code == status
    if status == 200:
        assert answer.json()["session_origin"] == "password"
    browser.cookies.clear()
    assert (await browser.post(f"{API_V1_PREFIX}/auth/login", json={"username": "carla", "password": PASSWORD})).status_code == 401


# =============================================================================
# 3. A COOKIE RENEWED
# =============================================================================


def _ends(ends: int, response: httpx.Response) -> None:
    """The renewed cookie, of the next session version, ends at ``ends``, in its token and in the browser."""
    said, kept = _session(response)
    assert (said["exp"], said["sv"]) == (ends, 1)
    assert abs(kept - (ends - time.time())) <= 60


async def _change_password(browser: httpx.AsyncClient, engine: AsyncEngine, user_id: int) -> httpx.Response:
    return await browser.post(f"{API_V1_PREFIX}/auth/change-password", json={"current_password": PASSWORD, "new_password": NEW_PASSWORD})


async def _change_email(browser: httpx.AsyncClient, engine: AsyncEngine, user_id: int) -> httpx.Response:
    return await browser.put(f"{API_V1_PREFIX}/auth/profile", json={"email": "carla@nuova.example", "current_password": PASSWORD})


async def _confirm_email(browser: httpx.AsyncClient, engine: AsyncEngine, user_id: int) -> httpx.Response:
    async with AsyncSession(engine) as session:
        issued = await token_service.issue_token(session, AccountTokenPurpose.EMAIL_CHANGE, user_id=user_id, email="carla@nuova.example", created_by_user_id=user_id)
        await session.commit()
    return await browser.post(f"{API_V1_PREFIX}/email/email-change/confirm", json={"token": issued.token})


@pytest.mark.asyncio
@pytest.mark.parametrize("change", [_change_password, _change_email, _confirm_email])
@pytest.mark.parametrize("lasts", [24, 5])
async def test_a_change_puts_off_no_return_through_the_provider(browser: httpx.AsyncClient, engine: AsyncEngine, change: Any, lasts: int) -> None:
    await _set(engine, "session_ttl_hours", MONTH if lasts == 24 else lasts)
    user_id = await _account(engine)
    ends = _signed_in(browser, user_id, hours_ago=3, lasts=lasts, origin="provider")
    answer = await change(browser, engine, user_id)
    assert answer.status_code == 200, answer.text
    _ends(ends, answer)
    assert (await browser.get(ME)).json()["session_origin"] == "provider"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("change", "mode", "admin", "whole"),
    [
        # A closed password cannot be changed, so nothing is renewed there
        pytest.param(_change_password, "on", False, True, id="open-change_password"),
        pytest.param(_change_email, "on", False, True, id="open-change_email"),
        pytest.param(_confirm_email, "on", False, True, id="open-confirm_email"),
        pytest.param(_change_password, "admins", True, True, id="administrator-change_password"),
        pytest.param(_change_email, "admins", True, True, id="administrator-change_email"),
        pytest.param(_confirm_email, "admins", True, True, id="administrator-confirm_email"),
        pytest.param(_change_email, "admins", False, False, id="closed-for-her-change_email"),
        pytest.param(_confirm_email, "admins", False, False, id="closed-for-her-confirm_email"),
        pytest.param(_change_email, "off", True, False, id="closed-for-all-change_email"),
        pytest.param(_confirm_email, "off", True, False, id="closed-for-all-confirm_email"),
    ],
)
async def test_a_change_gives_the_whole_duration_only_while_the_password_opens_the_account(browser: httpx.AsyncClient, engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch, change: Any, mode: str, admin: bool, whole: bool) -> None:
    await _set(engine, "session_ttl_hours", MONTH)
    monkeypatch.setenv("LIBREFOLIO_PASSWORD_LOGIN", mode)
    user_id = await _account(engine, admin=admin)
    ends = _signed_in(browser, user_id, hours_ago=100)
    answer = await change(browser, engine, user_id)
    assert answer.status_code == 200, answer.text
    if whole:
        said, kept = _session(answer)
        assert (kept, said["exp"] - said["iat"]) == (MONTH * HOUR, MONTH * HOUR)
    else:
        _ends(ends, answer)
    assert (await browser.get(ME)).json()["session_origin"] == "password"


@pytest.mark.asyncio
async def test_a_synchronised_address_puts_nothing_off_either(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine) -> None:
    await _set(engine, "session_ttl_hours", MONTH)
    ends = _signed_in(browser, await _account(engine, password=False), hours_ago=10, lasts=24, origin="provider")
    begun = await browser.post(f"{API_V1_PREFIX}/auth/oidc/sync", json={})
    back = await browser.get(await at_the_provider(provider, begun.json()["authorization_url"], {**CARLA, "as_email": "carla@nuova.example"}))
    assert back.headers["location"] == "/settings?auth_done=email_updated"
    _ends(ends, back)
    async with AsyncSession(engine) as session:
        assert (await session.execute(select(User.email).where(User.username == "carla"))).scalar_one() == "carla@nuova.example"


# =============================================================================
# 4. THE TOKEN AND THE API
# =============================================================================


def test_the_end_and_the_origin_come_back_from_the_token() -> None:
    ends = int(time.time()) + HOUR
    claims = auth_service.decode_jwt_token(auth_service.create_jwt_token(7, 24, 3, origin="provider", expires_at=ends))
    assert (claims.user_id, claims.session_version, claims.origin, claims.expires_at) == (7, 3, "provider", ends)
    fresh = auth_service.decode_jwt_token(auth_service.create_jwt_token(7, 48, 3))
    assert fresh.origin == "password" and abs(fresh.expires_at - time.time() - 2 * DAY) <= 2


def test_the_new_field_is_optional_for_the_clients_there_are() -> None:
    schema = app.openapi()["components"]["schemas"]["AuthMeResponse"]
    assert "session_origin" in schema["properties"] and "session_origin" not in schema.get("required", [])
