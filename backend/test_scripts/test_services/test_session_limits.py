"""The two 24-hour limits of a session (lot OD-S, plan 06_oidcAccess of release 1.5), on the harness of ``fixtures/oidc/rounds.py``.

1. **Born from the provider**: never longer than 24 hours, whatever the instance's own duration: whoever is removed there
   comes back through it, and is refused, within a day.
2. **Born from a password the account may no longer use**: refused 24 hours after its sign-in, read at each request, so a
   mode that comes from the variable counts too. A cookie of before this release says nothing: a password.
3. **A cookie renewed** by a change of password or of address keeps the moment of the sign-in and where it came from: a
   change is not a new sign-in.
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


def _signed_in(browser: httpx.AsyncClient, user_id: int, *, hours_ago: float, **said: Any) -> int:
    """A session of the account that signed in ``hours_ago``, on an instance whose sessions last a month; its moment."""
    moment = int(time.time() - hours_ago * HOUR)
    browser.cookies.set(SESSION_COOKIE_NAME, auth_service.create_jwt_token(user_id, MONTH, 0, signed_in_at=moment, **said), domain="librefolio.test")
    return moment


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
# 2. BORN FROM A PASSWORD THAT NO LONGER SIGNS IN
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("mode", "admin", "hours_ago", "status"),
    [("on", False, 25, 200), ("admins", False, 23, 200), ("admins", False, 25, 401), ("admins", True, 25, 200), ("off", False, 23, 200), ("off", False, 25, 401), ("off", True, 25, 401)],
)
async def test_a_day_after_the_sign_in_a_closed_password_lets_nobody_in(browser: httpx.AsyncClient, engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch, mode: str, admin: bool, hours_ago: int, status: int) -> None:
    _signed_in(browser, await _account(engine, admin=admin), hours_ago=hours_ago)
    assert (await browser.get(ME)).status_code == 200, "nothing is closed yet"
    monkeypatch.setenv("LIBREFOLIO_PASSWORD_LOGIN", mode)
    answer = await browser.get(ME)
    assert answer.status_code == status, answer.text
    if status == 401:
        assert answer.json()["detail"] == "Session expired or invalid"


@pytest.mark.asyncio
async def test_a_cookie_of_before_counts_as_a_password(browser: httpx.AsyncClient, engine: AsyncEngine) -> None:
    user_id, now = await _account(engine), int(time.time())
    for hours_ago, status in ((23, 200), (25, 401)):
        await _set(engine, "password_login", "on")
        token = jwt.encode({"sub": str(user_id), "sv": 0, "iat": now - hours_ago * HOUR, "exp": now + DAY}, auth_service._JWT_SECRET, algorithm="HS256")
        browser.cookies.set(SESSION_COOKIE_NAME, token, domain="librefolio.test")
        assert (await browser.get(ME)).json()["session_origin"] == "password"
        await _set(engine, "password_login", "off")
        assert (await browser.get(ME)).status_code == status


# =============================================================================
# 3. A COOKIE RENEWED
# =============================================================================


def _ends_a_day_after(moment: int, said: dict[str, Any], kept: int) -> None:
    """The token ends exactly a day after the sign-in, and the browser drops the cookie about then."""
    assert said["exp"] == moment + DAY
    assert abs(kept - (said["exp"] - time.time())) <= 60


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
@pytest.mark.parametrize("origin", ["password", "provider"])
async def test_a_change_is_not_a_new_sign_in(browser: httpx.AsyncClient, engine: AsyncEngine, change: Any, origin: str) -> None:
    """Ten hours after a sign-in: one from the provider has fourteen left, one from a password the instance's duration."""
    await _set(engine, "session_ttl_hours", MONTH)
    user_id = await _account(engine)
    moment = _signed_in(browser, user_id, hours_ago=10, origin=origin)
    answer = await change(browser, engine, user_id)
    assert answer.status_code == 200, answer.text
    said, kept = _session(answer)
    assert (said["iat"], said["sv"]) == (moment, 1)
    if origin == "provider":
        _ends_a_day_after(moment, said, kept)
    else:
        assert kept == MONTH * HOUR and said["exp"] > moment + MONTH * HOUR, "the instance's duration, from now"
    assert (await browser.get(ME)).json()["session_origin"] == origin


@pytest.mark.asyncio
async def test_a_synchronised_address_is_not_one_either(browser: httpx.AsyncClient, provider: httpx.ASGITransport, engine: AsyncEngine) -> None:
    await _set(engine, "session_ttl_hours", MONTH)
    moment = _signed_in(browser, await _account(engine, password=False), hours_ago=10, origin="provider")
    begun = await browser.post(f"{API_V1_PREFIX}/auth/oidc/sync", json={})
    back = await browser.get(await at_the_provider(provider, begun.json()["authorization_url"], {**CARLA, "as_email": "carla@nuova.example"}))
    assert back.headers["location"] == "/settings?auth_done=email_updated"
    said, kept = _session(back)
    assert said["iat"] == moment
    _ends_a_day_after(moment, said, kept)
    async with AsyncSession(engine) as session:
        assert (await session.execute(select(User.email).where(User.username == "carla"))).scalar_one() == "carla@nuova.example"


# =============================================================================
# 4. THE TOKEN AND THE API
# =============================================================================


def test_the_moment_and_the_origin_come_back_from_the_token() -> None:
    moment = int(time.time()) - HOUR
    claims = auth_service.decode_jwt_token(auth_service.create_jwt_token(7, 24, 3, origin="provider", signed_in_at=moment))
    assert (claims.user_id, claims.session_version, claims.origin, claims.signed_in_at) == (7, 3, "provider", moment)
    fresh = auth_service.decode_jwt_token(auth_service.create_jwt_token(7, 24, 3))
    assert fresh.origin == "password" and abs(fresh.signed_in_at - time.time()) <= 2


def test_the_new_field_is_optional_for_the_clients_there_are() -> None:
    schema = app.openapi()["components"]["schemas"]["AuthMeResponse"]
    assert "session_origin" in schema["properties"] and "session_origin" not in schema.get("required", [])
