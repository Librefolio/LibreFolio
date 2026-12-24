"""Whole rounds to a sign-in provider in this process: the server's own app on a private database, and the test lane's fake
provider in an app of its own, which LibreFolio reaches through ``oidc_client.http_client``. Real tickets, no network.

A test file imports the fixtures it asks for by name, ``environment`` and ``provider`` always (they are ``autouse``).
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool
from sqlmodel import SQLModel

from backend.app.api.fake_oidc_provider import FAKE_PROVIDER_PATH, install_fake_provider
from backend.app.config import API_V1_PREFIX
from backend.app.db.models import GlobalSetting, User
from backend.app.db.session import get_session_generator
from backend.app.services.accounts import auth_service, oidc_client, oidc_identity, password_login, settings_service
from backend.app.services.email import delivery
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


async def at_the_provider(provider: httpx.ASGITransport, address: str, person: dict[str, str], decision: str = "enter") -> str:
    """The person decides on the provider's page ``address``; where the provider sends the browser back."""
    async with httpx.AsyncClient(transport=provider, base_url=HOME) as client:
        page = await client.get(address)
        assert (page.status_code, "fake-provider-enter" in page.text) == (200, True)
        answer = await client.get(f"{FAKE_PROVIDER_PATH}/decide", params={**dict(parse_qsl(urlsplit(address).query)), **person, "decision": decision})
    assert answer.status_code == 302, answer.text
    return answer.headers["location"]


def cookies_set(response: httpx.Response) -> dict[str, str]:
    return {line.partition("=")[0]: line.lower() for line in response.headers.get_list("set-cookie")}
