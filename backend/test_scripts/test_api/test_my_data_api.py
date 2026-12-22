"""
API tests of «Download my data» (lot PV-X1, release 1.5): ``GET /my-data/export`` and ``GET /my-data/export/status``.

In-process, as ``test_profile_email_change_api.py``: the real routers on a private SQLite file and a private data folder,
a browser signed in with its cookie, the limiter of this test. The lane's backend, database and files are never touched.
What the ZIP holds and how it streams are pinned by ``test_services/test_my_data_export.py``; here only what HTTP adds.

- MDA-001: signed out, both routes are 401.
- MDA-002: the ZIP and its headers; then «recent» in the status and a 429 with its wait; another user is not held up.
- MDA-003: asked for as a script, 403, and the user's place is not taken.
- MDA-004: a download that fails halfway breaks, and the next one starts at once.
- MDA-005: no parameter names a user; an administrator gets their own data.
- MDA-006: the whole circle over HTTP: a broker's ``transactions.csv`` uploaded to a new broker, parsed by the generic CSV
  and committed gives the same transactions, the linked charge included.
- MDA-007: the README speaks the user's language.
"""

from __future__ import annotations

import io
import sys
import zipfile
from collections.abc import AsyncIterator
from decimal import Decimal
from pathlib import Path

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool
from sqlmodel import SQLModel

from backend.app.config import PROJECT_ROOT

sys.path.insert(0, str(PROJECT_ROOT))

from backend.test_scripts.test_db_config import setup_test_database

setup_test_database()

from backend.app.api.v1 import auth as auth_api
from backend.app.api.v1 import my_data as my_data_api
from backend.app.api.v1.router import router as api_v1_router
from backend.app.db.models import User, UserSettings
from backend.app.db.session import get_session_generator
from backend.app.services.accounts import auth_service
from backend.app.services.accounts.settings_service import initialize_global_settings
from backend.app.services.brim import brim_parse_pool
from backend.app.services.my_data import export as export_module
from backend.app.services.my_data.limits import EXPORT_WINDOW_SECONDS, ExportGate
from backend.app.services.my_data.readme import readme_text
from backend.app.services.plugin_settings import runtime as settings_runtime
from backend.app.utils.datetime_utils import utcnow
from backend.test_scripts.test_utils import unique_id

BASE = "http://my-data.test"
API = "/api/v1"
EXPORT = f"{API}/my-data/export"
STATUS = f"{EXPORT}/status"
PASSWORD = "TestPass123!"


class Site:
    engine: AsyncEngine
    app: FastAPI


@pytest_asyncio.fixture
async def site(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Site]:
    monkeypatch.setenv("LIBREFOLIO_TEST_MODE", "1")
    monkeypatch.setenv("LIBREFOLIO_TEST_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setattr(auth_service, "BCRYPT_ROUNDS", 4)
    monkeypatch.setattr(auth_api, "SESSION_COOKIE_SECURE_MODE", "auto")
    monkeypatch.setattr(my_data_api, "export_gate", ExportGate())
    private = Site()
    private.engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'my-data-api.db'}", poolclass=NullPool)
    monkeypatch.setattr(export_module, "get_async_engine", lambda: private.engine)
    monkeypatch.setattr(settings_runtime, "get_async_engine", lambda: private.engine)
    # A worker process would keep the data folder of the first test that started it: the reports are parsed on a thread.
    monkeypatch.setattr(brim_parse_pool, "_get_pool", lambda: None)

    async def private_session() -> AsyncIterator[AsyncSession]:
        async with AsyncSession(private.engine, expire_on_commit=False) as session:
            yield session

    private.app = FastAPI()
    private.app.include_router(api_v1_router, prefix=API)
    private.app.dependency_overrides[get_session_generator] = private_session
    try:
        async with private.engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(private.engine) as session:
            await initialize_global_settings(session)
        yield private
    finally:
        await private.engine.dispose()


def browser(site: Site) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=site.app), base_url=BASE, timeout=30)


async def add_user(site: Site, *, language: str = "en", administrator: bool = False) -> User:
    name = f"mda_{unique_id()}"
    async with AsyncSession(site.engine, expire_on_commit=False) as session:
        user = User(username=name, email=f"{name}@example.test", hashed_password=auth_service.hash_password(PASSWORD), is_superuser=administrator)
        session.add(user)
        await session.flush()
        session.add(UserSettings(user_id=user.id, base_currency="EUR", language=language))
        await session.commit()
    return user


async def sign_in(client: httpx.AsyncClient, user: User) -> None:
    answer = await client.post(f"{API}/auth/login", json={"username": user.username, "password": PASSWORD})
    assert answer.status_code == 200, answer.text


async def add_broker(client: httpx.AsyncClient, name: str) -> int:
    answer = await client.post(f"{API}/brokers", json=[{"name": name, "allow_cash_overdraft": True}])
    assert answer.status_code == 200, answer.text
    return answer.json()["results"][0]["broker_id"]


async def import_csv(client: httpx.AsyncClient, broker_id: int, content: bytes) -> dict:
    uploaded = await client.post(f"{API}/brokers/import/upload", files={"file": ("transactions.csv", io.BytesIO(content), "text/csv")}, data={"broker_id": broker_id})
    assert uploaded.status_code == 200, uploaded.text
    parsed = await client.post(f"{API}/brokers/import/files/{uploaded.json()['file_id']}/parse", json={"plugin_code": "broker_generic_csv", "broker_id": broker_id})
    assert parsed.status_code == 200, parsed.text
    committed = await client.post(f"{API}/transactions/commit", json={"creates": parsed.json()["transactions"]})
    assert committed.status_code == 200 and committed.json()["committed"] is True, committed.text
    return parsed.json()


def unzip(answer: httpx.Response) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(answer.content)) as archive:
        assert archive.testzip() is None
        return {name.split("/", 1)[1]: archive.read(name) for name in archive.namelist()}


@pytest.mark.asyncio
async def test_signed_out_is_401(site):
    async with browser(site) as client:
        assert [(await client.get(path)).status_code for path in (EXPORT, STATUS)] == [401, 401]


@pytest.mark.asyncio
async def test_the_zip_then_the_wait(site):
    user, other = await add_user(site), await add_user(site)
    async with browser(site) as client:
        await sign_in(client, user)
        assert (await client.get(STATUS)).json() == {"available": True, "retry_after": 0, "reason": None}
        answer = await client.get(EXPORT)
        assert answer.status_code == 200
        assert answer.headers["content-type"] == "application/zip"
        assert answer.headers["cache-control"] == "no-store"
        assert answer.headers["content-disposition"].startswith(f'attachment; filename="librefolio-{user.username}-')
        assert {"README.md", "account/account.json"} <= set(unzip(answer))

        status = (await client.get(STATUS)).json()
        assert (status["available"], status["reason"]) == (False, "recent")
        assert 0 < status["retry_after"] <= EXPORT_WINDOW_SECONDS
        refused = await client.get(EXPORT)
        assert refused.status_code == 429
        assert refused.json()["detail"]["code"] == "my_data_export_recent"
        assert refused.headers["retry-after"] == str(refused.json()["detail"]["retry_after"])
        assert refused.headers["cache-control"] == "no-store"
    async with browser(site) as client:
        await sign_in(client, other)
        assert (await client.get(EXPORT)).status_code == 200


@pytest.mark.asyncio
async def test_never_as_a_script(site):
    user = await add_user(site)
    async with browser(site) as client:
        await sign_in(client, user)
        assert (await client.get(EXPORT, headers={"Sec-Fetch-Dest": "script"})).status_code == 403
        assert (await client.get(STATUS)).json()["available"] is True


@pytest.mark.asyncio
async def test_after_a_failure_the_next_starts_at_once(site, monkeypatch):
    user = await add_user(site)

    async def fail(_user_id: int):
        raise RuntimeError("on fire")

    async with browser(site) as client:
        await sign_in(client, user)
        with monkeypatch.context() as broken:
            broken.setattr(export_module, "_read_ledger", fail)
            with pytest.raises((RuntimeError, ExceptionGroup)):
                await client.get(EXPORT)
        assert (await client.get(EXPORT)).status_code == 200


@pytest.mark.asyncio
async def test_no_parameter_names_a_user(site):
    paths = site.app.openapi()["paths"]
    for path in (EXPORT, STATUS):
        assert [parameter["name"] for parameter in paths[path]["get"].get("parameters", []) if parameter["in"] != "cookie"] == []
    user, administrator = await add_user(site), await add_user(site, administrator=True)
    async with browser(site) as client:
        await sign_in(client, user)
        await import_csv(client, await add_broker(client, "Private"), b"date,type,quantity,amount,currency,description\n2025-01-01,DEPOSIT,0,1.00,EUR,x\n")
    async with browser(site) as client:
        await sign_in(client, administrator)
        entries = unzip(await client.get(EXPORT, params={"user_id": user.id}))
        assert [name for name in entries if name.startswith("brokers/")] == []
        assert user.username.encode() not in b"".join(entries.values())


@pytest.mark.asyncio
async def test_a_broker_goes_round(site):
    csv = b"date;type;quantity;amount;currency;description;ref;parent_ref\n" b"2025-01-01;DEPOSIT;0;1000.00;EUR;=start;;\n" b"2025-01-02;WITHDRAWAL;0;-100.00;EUR;out;w1;\n" b"2025-01-02;FEE;0;-1.50;EUR;fee of out;;w1\n"

    def seen(rows: list[dict], broker_id: int) -> list[tuple]:
        mine = {row["id"]: row for row in rows if row["broker_id"] == broker_id}

        def text(row: dict) -> tuple:
            return row["date"], row["type"], str(row["cash"]), str(row["quantity"]), row["description"]

        return sorted((*text(row), text(mine[row["parent_transaction_id"]]) if row.get("parent_transaction_id") else ()) for row in mine.values())

    user = await add_user(site)
    async with browser(site) as client:
        await sign_in(client, user)
        first = await add_broker(client, "First")
        await import_csv(client, first, csv)
        entries = unzip(await client.get(EXPORT))
        assert list(zipfile.ZipFile(io.BytesIO(entries["brokers/First/reports.zip"])).namelist()) == ["transactions.csv"]
        second = await add_broker(client, "Second")
        parsed = await import_csv(client, second, entries["brokers/First/transactions.csv"])
        assert not parsed["warnings"]
        assert sorted((row["date"], row["type"], row["cash"]["code"], Decimal(row["cash"]["amount"]), row["description"]) for row in parsed["transactions"]) == [
            ("2025-01-01", "DEPOSIT", "EUR", Decimal("1000"), "=start"),
            ("2025-01-02", "FEE", "EUR", Decimal("-1.5"), "fee of out"),
            ("2025-01-02", "WITHDRAWAL", "EUR", Decimal("-100"), "out"),
        ]
        listed = await client.get(f"{API}/transactions")
        assert listed.status_code == 200, listed.text
        rows = listed.json() if isinstance(listed.json(), list) else listed.json()["items"]
        assert len(seen(rows, first)) == 3
        assert any(row[-1] for row in seen(rows, first)), "the fee is linked"
        assert seen(rows, second) == seen(rows, first)


@pytest.mark.asyncio
@pytest.mark.parametrize("language", ["en", "it", "fr", "es"])
async def test_the_readme_speaks_the_users_language(site, language):
    user = await add_user(site, language=language)
    async with browser(site) as client:
        await sign_in(client, user)
        readme = unzip(await client.get(EXPORT))["README.md"].decode()
    assert readme == readme_text(language, user.username, utcnow().date())
