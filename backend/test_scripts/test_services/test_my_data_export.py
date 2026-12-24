"""
«Download my data»: the ZIP itself (lot PV-X1, release 1.5; ``services/my_data/``, ``api/v1/my_data.py``).

What is pinned here; the round trip of ``transactions.csv`` is in ``test_my_data_transactions.py``:

- ``TestTheTree``: every file of the contract at its place, and nothing else; the reports and the uploads byte by byte;
- ``TestWhoseData``: nothing of a broker the user cannot see, no report of one they do not own, no file of someone else;
  an administrator gets their own data, like everyone;
- ``TestSecrets``: a plugin's secret is only «set» or not. Its text, its ciphertext and its key id, the password's hash
  and the session counter are looked for in every entry, opened, the nested archive's too;
- ``TestNames``: names that are paths, devices or twins;
- ``TestTheStream``: a first piece before any read, no silence over 10 s, a file that vanished, an error, a browser that
  leaves, entries that may pass 4 GiB;
- ``TestTheEditors``: prices, events and rates as the golden file the frontend's import editors read
  (``frontend/src/lib/components/ui/data-editor/myDataImport.test.ts``);
- ``TestTheImportWizard``: ``transactions.csv`` is recognised as a generic CSV by itself;
- ``TestTheReadme``: four languages, every link a page of the guide;
- ``TestTheLimit`` and ``TestTheResponse``: one at a time, one every five minutes after a success, the place given back
  however the download ends.

A private SQLite file and a private data folder for each test: nothing of this lane's database or files is read or
written. No server.
"""

from __future__ import annotations

import asyncio
import inspect
import io
import json
import re
import sys
import zipfile
import zlib
from collections.abc import AsyncIterator
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace as Fake
from typing import Any, Optional

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool
from sqlmodel import SQLModel

from backend.app.config import PROJECT_ROOT

sys.path.insert(0, str(PROJECT_ROOT))

from backend.test_scripts.test_db_config import setup_test_database

setup_test_database()

from backend.app.api.v1.my_data import MyDataResponse, export_my_data, get_my_data_export_status
from backend.app.db.models import (
    Asset,
    AssetEvent,
    AssetEventType,
    AssetProfileUpdate,
    Broker,
    BrokerUserAccess,
    FxConversionRoute,
    FxRate,
    PluginUserSetting,
    PriceHistory,
    Transaction,
    TransactionType,
    User,
    UserIdentity,
    UserRole,
    UserSettings,
)
from backend.app.schemas.plugin_settings import PluginSettingWriteItem
from backend.app.services.brim import storage
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.files import static_uploads
from backend.app.services.my_data import account
from backend.app.services.my_data import export as export_module
from backend.app.services.my_data.export import BEAT_SECONDS, ExportOwner, MyDataExport
from backend.app.services.my_data.limits import EXPORT_WINDOW_SECONDS, ExportGate
from backend.app.services.my_data.names import MAX_NAME_BYTES, NameBook, safe_name
from backend.app.services.my_data.readme import LANGUAGES, readme_text
from backend.app.services.plugin_settings.service import write_settings

MOMENT = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
DAY = date(2025, 3, 4)
ROOT = "librefolio-anna-2026-01-02"
#: The contract: never more than this without a byte.
LONGEST_SILENCE = 10.0
GOLDEN = PROJECT_ROOT / "frontend" / "src" / "__tests__" / "fixtures" / "myDataSeries.json"
INSTANCE_KEY = "a-test-instance-key-of-more-than-32-characters-0001"
PERSONAL_SECRET = "my-personal-token-9f8e7d"
PASSWORD_HASH = "$argon2id$hash-of-anna"
SESSION_VERSION = 918273


# ============================================================================
# FIXTURES
# ============================================================================


@pytest.fixture(autouse=True)
def private_data(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("LIBREFOLIO_TEST_MODE", "1")
    monkeypatch.setenv("LIBREFOLIO_TEST_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.delenv("LIBREFOLIO_INSTANCE_KEY_FILE", raising=False)
    monkeypatch.setenv("LIBREFOLIO_INSTANCE_KEY", INSTANCE_KEY)


@pytest_asyncio.fixture
async def engine(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[AsyncEngine]:
    private = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'my-data.db'}", poolclass=NullPool)
    monkeypatch.setattr(export_module, "get_async_engine", lambda: private)
    try:
        async with private.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        yield private
    finally:
        await private.dispose()


async def save(engine: AsyncEngine, *rows: Any) -> None:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        session.add_all(rows)
        await session.commit()


def tx(broker: Broker, tx_type: TransactionType, **fields: Any) -> Transaction:
    return Transaction(broker_id=broker.id, type=tx_type, date=DAY, **fields)


class People:
    """Anna owns ``Home``, reads ``Shared`` and knows nothing of ``Hidden``; Bruno owns the other two and is the administrator."""

    anna: User
    bruno: User
    home: Broker
    shared: Broker
    hidden: Broker


@pytest_asyncio.fixture
async def people(engine: AsyncEngine) -> People:
    world = People()
    world.anna = User(username="anna", email="anna@example.test", hashed_password=PASSWORD_HASH, session_version=SESSION_VERSION)
    world.bruno = User(username="bruno", email="bruno@example.test", hashed_password="$argon2id$hash-of-bruno", is_superuser=True)
    world.home, world.shared, world.hidden = (Broker(name=name) for name in ("Home", "Shared", "Hidden"))
    await save(engine, world.anna, world.bruno, world.home, world.shared, world.hidden)
    owner, viewer = UserRole.OWNER, UserRole.VIEWER
    etf = Asset(display_name="World ETF", currency="USD", identifier_isin="IE00B4L5Y983")
    secret_asset = Asset(display_name="Hidden asset", currency="GBP")
    await save(
        engine,
        UserSettings(user_id=world.anna.id, base_currency="EUR", language="it"),
        BrokerUserAccess(user_id=world.anna.id, broker_id=world.home.id, role=owner, share_percentage=Decimal("1")),
        BrokerUserAccess(user_id=world.anna.id, broker_id=world.shared.id, role=viewer, share_percentage=Decimal("0")),
        BrokerUserAccess(user_id=world.bruno.id, broker_id=world.shared.id, role=owner, share_percentage=Decimal("1")),
        BrokerUserAccess(user_id=world.bruno.id, broker_id=world.hidden.id, role=owner, share_percentage=Decimal("1")),
        etf,
        secret_asset,
    )
    await save(
        engine,
        tx(world.home, TransactionType.BUY, asset_id=etf.id, quantity=Decimal("2"), amount=Decimal("-10"), currency="USD", description="bought at home"),
        tx(world.shared, TransactionType.DEPOSIT, amount=Decimal("7"), currency="CHF", description="paid into shared"),
        tx(world.hidden, TransactionType.BUY, asset_id=secret_asset.id, quantity=Decimal("1"), amount=Decimal("-1"), currency="GBP", description="nobody's business"),
        PriceHistory(asset_id=etf.id, date=DAY, close=Decimal("5.25"), currency="USD", source_plugin_key="manual"),
        PriceHistory(asset_id=secret_asset.id, date=DAY, close=Decimal("1"), currency="GBP", source_plugin_key="manual"),
        AssetEvent(asset_id=etf.id, date=DAY, type=AssetEventType.DIVIDEND, value=Decimal("0.5"), currency="USD", notes="first line\nsecond line"),
        # EUR/USD is kept by hand, without a route; CHF/EUR is derived through NOK; GBP is of the hidden broker alone.
        FxRate(date=DAY, base="EUR", quote="USD", rate=Decimal("1.0912"), source="MANUAL"),
        FxConversionRoute(base="CHF", quote="EUR", chain_steps=json.dumps([{"from": "CHF", "to": "NOK", "provider": "SNB"}, {"from": "NOK", "to": "EUR", "provider": "ECB"}])),
        FxRate(date=DAY, base="CHF", quote="EUR", rate=Decimal("1.05"), source="SNB"),
        FxRate(date=DAY, base="CHF", quote="NOK", rate=Decimal("12.5"), source="SNB"),
        FxRate(date=DAY, base="EUR", quote="NOK", rate=Decimal("11.9"), source="ECB"),
        FxRate(date=DAY, base="EUR", quote="GBP", rate=Decimal("0.85"), source="ECB"),
        AssetProfileUpdate(asset_id=etf.id, key="ter", value='"0.2"', source="user", user_id=world.anna.id, read_on=DAY),
        AssetProfileUpdate(asset_id=etf.id, key="issuer", value='"written by bruno"', source="user", user_id=world.bruno.id, read_on=DAY),
    )
    return world


# ============================================================================
# HELPERS
# ============================================================================


def exporting(user: User, language: str = "it", **options: Any) -> MyDataExport:
    return MyDataExport(ExportOwner(user_id=user.id, username=user.username, language=language), MOMENT, **options)


async def collect(export: MyDataExport) -> bytes:
    return b"".join([piece async for piece in export.stream()])


def unzip(data: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.testzip() is None
        names = archive.namelist()
        assert len(names) == len({name.casefold() for name in names}), "two entries with one name"
        return {name: archive.read(name) for name in names}


async def files_of(user: User) -> dict[str, bytes]:
    """The entries of the user's ZIP, without the top folder."""
    export = exporting(user)
    entries = unzip(await collect(export))
    assert export.finished
    assert all(name.startswith(f"{export.name}/") for name in entries)
    return {name.removeprefix(f"{export.name}/"): data for name, data in entries.items()}


def every_byte(entries: dict[str, bytes]) -> dict[str, bytes]:
    """The entries, the ones of ``reports.zip`` opened too."""
    opened = dict(entries)
    for name, data in entries.items():
        if name.endswith("reports.zip"):
            opened |= {f"{name}/{inner}": content for inner, content in unzip(data).items()}
    return opened


def found_in(entries: dict[str, bytes], text: str | bytes) -> list[str]:
    needle = text.encode() if isinstance(text, str) else text
    return [name for name, data in every_byte(entries).items() if needle in data or needle in name.encode()]


# ============================================================================
# THE TESTS
# ============================================================================


class TestTheTree:
    @pytest.mark.asyncio
    async def test_every_file_is_at_its_place(self, people):
        report = b"date,type,amount,currency\r\n2025-01-01,DEPOSIT,1,EUR\r\n"
        storage.save_uploaded_file(report, "January.csv", people.anna.id, people.home.id)
        storage.save_uploaded_file(b"other\n", "january.CSV", people.bruno.id, people.home.id)
        storage.save_uploaded_file(b"old report", "before brokers.csv", people.anna.id)
        note = b"a note" * 50_000  # several pieces
        static_uploads.save_upload(note, "note.txt", people.anna.id, mime_type="text/plain")

        entries = await files_of(people.anna)
        assert list(entries)[0] == "README.md"
        assert set(entries) == {
            "README.md",
            "account/account.json",
            "account/settings.json",
            "account/plugin_settings.json",
            "account/asset_corrections.json",
            "brokers/Home/transactions.csv",
            "brokers/Home/reports.zip",
            "brokers/Shared/transactions.csv",
            "assets/World ETF/prices.csv",
            "assets/World ETF/events.csv",
            "fx/CHF-EUR/rates.csv",
            "fx/CHF-NOK/rates.csv",
            "fx/EUR-NOK/rates.csv",
            "fx/EUR-USD/rates.csv",
            "files/note.txt",
            "files/before brokers.csv",
        }
        assert entries["files/note.txt"] == note
        reports = unzip(entries["brokers/Home/reports.zip"])
        assert sorted(reports.values()) == sorted([report, b"other\n"])
        assert all(name.casefold().endswith(".csv") for name in reports)

    @pytest.mark.asyncio
    async def test_the_series_have_the_columns_their_editors_read(self, people):
        entries = await files_of(people.anna)
        prices = entries["assets/World ETF/prices.csv"].decode().splitlines()
        assert prices[0] == "date;open;high;low;close;volume;currency;source_plugin_key;fetched_at"
        assert prices[1].startswith("2025-03-04;;;;5.250000;;USD;manual;")
        events = entries["assets/World ETF/events.csv"].decode().splitlines()
        assert len(events) == 2, "a note on two lines stays on one row"
        assert events[1].startswith("2025-03-04;DIVIDEND;0.500000;USD;MANUAL;;first line second line;")
        rates = entries["fx/EUR-USD/rates.csv"].decode().splitlines()
        assert rates[0] == "date;base;quote;EUR>USD;source;fetched_at"
        assert rates[1].startswith("2025-03-04;EUR;USD;1.091200;MANUAL;")

    @pytest.mark.asyncio
    async def test_the_account_files_say_what_is_kept_of_the_user(self, people):
        entries = await files_of(people.anna)
        profile = json.loads(entries["account/account.json"])
        assert (profile["username"], profile["email"], profile["administrator"]) == ("anna", "anna@example.test", False)
        assert [(row["broker"], row["role"]) for row in profile["brokers"]] == [("Home", "OWNER"), ("Shared", "VIEWER")]
        assert profile["sign_in_providers"] == []
        settings = json.loads(entries["account/settings.json"])
        assert (settings["language"], settings["base_currency"], settings["guides"]) == ("it", "EUR", [])
        corrections = json.loads(entries["account/asset_corrections.json"])
        assert [(row["asset"], row["field"], row["value"], row["valid_from"]) for row in corrections] == [("World ETF", "ter", "0.2", "2025-03-04")]

    @pytest.mark.asyncio
    async def test_the_links_to_a_sign_in_provider_are_there(self, engine, people):
        """What the instance keeps of the person at the provider, an earlier provider included, and nobody else's."""
        await save(
            engine,
            UserIdentity(user_id=people.anna.id, issuer="https://old.example.test", subject="anna-before", created_at=datetime(2026, 3, 3, tzinfo=UTC)),
            UserIdentity(user_id=people.anna.id, issuer="https://id.example.test", subject="anna-there", created_at=datetime(2026, 4, 1, tzinfo=UTC), last_login_at=datetime(2026, 5, 2, tzinfo=UTC)),
            UserIdentity(user_id=people.bruno.id, issuer="https://id.example.test", subject="bruno-there"),
        )
        entries = await files_of(people.anna)
        assert json.loads(entries["account/account.json"])["sign_in_providers"] == [
            {"provider": "https://old.example.test", "identifier": "anna-before", "linked_at": "2026-03-03T00:00:00+00:00", "last_login_at": None},
            {"provider": "https://id.example.test", "identifier": "anna-there", "linked_at": "2026-04-01T00:00:00+00:00", "last_login_at": "2026-05-02T00:00:00+00:00"},
        ]
        assert found_in(entries, "bruno-there") == []

    @pytest.mark.asyncio
    @pytest.mark.parametrize("avatar", ["https://site.example/me.png?size=64", "/api/v1/uploads/file/3", None])
    async def test_the_avatar_is_the_address_the_user_gave(self, engine, avatar):
        """PV-I3 (Privacy): the ZIP is read outside this instance, where an address signed by it leads nowhere."""
        pictured = User(username="pictured", email="pictured@example.test", hashed_password="x")
        await save(engine, pictured)
        await save(engine, UserSettings(user_id=pictured.id, base_currency="EUR", language="it", avatar_url=avatar))
        entries = await files_of(pictured)
        assert json.loads(entries["account/settings.json"])["avatar_url"] == avatar
        assert found_in(entries, "/api/v1/icons/") == []

    @pytest.mark.asyncio
    async def test_a_new_user_gets_a_zip_too(self, engine):
        newcomer = User(username="new", email="new@example.test", hashed_password="x")
        await save(engine, newcomer)
        assert set(await files_of(newcomer)) == {"README.md", *(f"account/{name}.json" for name in ("account", "settings", "plugin_settings", "asset_corrections"))}


class TestWhoseData:
    @pytest.mark.asyncio
    async def test_nothing_of_a_broker_the_user_cannot_see(self, people):
        storage.save_uploaded_file(b"hidden report", "hidden.csv", people.bruno.id, people.hidden.id)
        entries = await files_of(people.anna)
        for text in ("Hidden", "nobody's business", "hidden report", "GBP", "bruno"):
            assert found_in(entries, text) == [], text

    @pytest.mark.asyncio
    async def test_a_viewer_gets_the_transactions_and_not_the_reports(self, people):
        storage.save_uploaded_file(b"the owner's report", "shared.csv", people.bruno.id, people.shared.id)
        entries = await files_of(people.anna)
        assert found_in(entries, "paid into shared") == ["brokers/Shared/transactions.csv"]
        assert found_in(entries, "the owner's report") == []

    @pytest.mark.asyncio
    async def test_no_file_of_someone_else(self, people):
        """Even one everyone sees, and a report from before files had a broker, which the storage lists to everybody."""
        static_uploads.save_upload(b"a common picture of bruno", "logo.txt", people.bruno.id, mime_type="text/plain", scope="common")
        storage.save_uploaded_file(b"a loose report of bruno", "loose.csv", people.bruno.id)
        entries = await files_of(people.anna)
        assert [name for name in entries if name.startswith("files/")] == []
        assert found_in(entries, "of bruno") == []

    @pytest.mark.asyncio
    async def test_an_administrator_gets_only_their_own(self, people):
        entries = await files_of(people.bruno)
        assert {name.split("/")[1] for name in entries if name.startswith("brokers/")} == {"Shared", "Hidden"}
        assert found_in(entries, "bought at home") == []
        assert found_in(entries, "anna") == []

    def test_the_routes_take_no_user(self):
        for route in (export_my_data, get_my_data_export_status):
            assert set(inspect.signature(route).parameters) <= {"session", "user"}


class TestSecrets:
    @pytest.mark.asyncio
    async def test_a_secret_is_only_set_or_not(self, engine, people):
        async with AsyncSession(engine, expire_on_commit=False) as session:
            await write_settings(
                session,
                people.anna,
                [
                    PluginSettingWriteItem(family="asset", plugin_code="mockprov", field_key="personal_token", scope="user", secret_value=PERSONAL_SECRET),
                    PluginSettingWriteItem(family="asset", plugin_code="mockprov", field_key="results_limit", scope="user", value=7),
                ],
            )
            await session.commit()
            rows = {row.field_key: row for row in (await session.execute(PluginUserSetting.__table__.select())).all()}
        stored = rows["personal_token"]
        assert stored.secret_ciphertext and stored.key_id, "the test would look for nothing"

        entries = await files_of(people.anna)
        listed = {row["setting"]: row for row in json.loads(entries["account/plugin_settings.json"]) if row["plugin"] == "mockprov"}
        assert listed["personal_token"]["is_set"] is True
        assert "value" not in listed["personal_token"]
        assert listed["results_limit"]["value"] == 7
        for secret in (PERSONAL_SECRET, stored.secret_ciphertext, stored.secret_ciphertext.hex(), stored.key_id, INSTANCE_KEY):
            assert found_in(entries, secret) == []

    @pytest.mark.asyncio
    async def test_a_secret_never_given_is_not_set(self, people, monkeypatch):
        """Every personal secret a plugin asks for is listed. No plugin of the app has one today, so the catalogue is made up."""

        async def catalogue(_session, _user):
            return Fake(plugins=[Fake(family="asset", plugin_code="made_up", fields=[Fake(key="token", secret=True, scope="user"), Fake(key="limit", secret=False, scope="user"), Fake(key="api_key", secret=True, scope="system")])])

        monkeypatch.setattr(account, "read_catalogue", catalogue)
        entries = await files_of(people.anna)
        assert json.loads(entries["account/plugin_settings.json"]) == [{"family": "asset", "plugin": "made_up", "setting": "token", "is_set": False, "updated_at": None}]

    @pytest.mark.asyncio
    async def test_nor_the_password_and_the_session(self, people):
        entries = await files_of(people.anna)
        for text in (PASSWORD_HASH, "hashed_password", "session_version", str(SESSION_VERSION)):
            assert found_in(entries, text) == [], text


class TestNames:
    @pytest.mark.parametrize(
        ("name", "expected"),
        [
            ("../../etc/passwd", "__.._etc_passwd"),
            ("..", "item"),
            (".", "item"),
            ("...", "item"),
            ("", "item"),
            ("  ", "item"),
            ("///", "item"),
            ("C:\\Users\\x", "C__Users_x"),
            ("CON", "_CON"),
            ("con.txt", "_con.txt"),
            ("LPT1.tar.gz", "_LPT1.tar.gz"),
            ("Console", "Console"),
            ("trailing. ", "trailing"),
            ('a<b>:"|?*c', "a_b______c"),
            ("line\nbreak\x00\x7f", "linebreak"),
            ("invoice\u202egpj.exe", "invoicegpj.exe"),
            ("Società è 株式 🚀", "Società è 株式 🚀"),
            ("e\u0300", "è"),
            (".hidden", "_hidden"),
        ],
    )
    def test_a_name_is_one_safe_component(self, name, expected):
        assert safe_name(name, "item") == expected

    @pytest.mark.parametrize("name", ["x" * 400 + ".csv", "株" * 200 + ".csv", "🚀" * 90 + ".csv"])
    def test_a_long_name_keeps_its_extension(self, name):
        book = NameBook()
        given = [book.take(name, "12345678") for _ in range(3)]
        assert len({one.casefold() for one in given}) == 3
        assert all(one.endswith(".csv") and len(one.encode()) <= MAX_NAME_BYTES for one in given)

    def test_twins_take_their_id(self):
        book = NameBook()
        assert [book.take("Report.csv", 1), book.take("report.CSV", 2), book.take("Report (3).csv", 9), book.take("Report.csv", 3)] == ["Report.csv", "report (2).CSV", "Report (3).csv", "Report (3-2).csv"]

    @pytest.mark.asyncio
    async def test_hostile_names_stay_inside_the_zip(self, engine, people, tmp_path):
        names = ["../../escape", "CON", "Twin", "twin", "a/b\\c"]
        brokers = [Broker(name=name) for name in names]
        await save(engine, *brokers)
        await save(engine, *(BrokerUserAccess(user_id=people.anna.id, broker_id=broker.id, role=UserRole.OWNER, share_percentage=Decimal("1")) for broker in brokers))
        for original in ("../../../up.txt", "NUL.txt", "same.txt", "SAME.txt"):
            static_uploads.save_upload(b"text", original, people.anna.id, mime_type="text/plain")
        storage.save_uploaded_file(b"x\n", "..\\..\\evil.csv", people.anna.id, people.home.id)
        entries = every_byte(await files_of(people.anna))
        assert len([name for name in entries if name.endswith("transactions.csv")]) == len(names) + 2
        assert len([name for name in entries if name.startswith("files/")]) == 4
        for name in entries:
            for part in name.split("/"):
                assert part.strip(".") and "\\" not in part and part.split(".")[0].upper() not in ("CON", "NUL"), name

    def test_the_top_folder_is_safe_too(self):
        owner = ExportOwner(user_id=1, username="../o:o", language="en")
        assert "/" not in MyDataExport(owner, MOMENT).name and ":" not in MyDataExport(owner, MOMENT).name


class TestTheStream:
    @pytest.mark.asyncio
    async def test_the_first_piece_comes_before_any_read(self, people, monkeypatch):
        reads: list[int] = []

        async def read(user_id: int):
            reads.append(user_id)
            raise AssertionError("not yet")

        monkeypatch.setattr(export_module, "_read_ledger", read)
        stream = exporting(people.anna).stream()
        first = await anext(stream)
        assert reads == []
        header = 30 + int.from_bytes(first[26:28], "little") + int.from_bytes(first[28:30], "little")
        assert zlib.decompressobj(-zlib.MAX_WBITS).decompress(first[header:]).decode() == readme_text("it", "anna", MOMENT.date())
        await stream.aclose()

    @pytest.mark.asyncio
    async def test_a_long_read_is_never_silent(self, people, monkeypatch):
        """A clock that only the waits move: two minutes of reading, and a piece at least every ten seconds."""
        clock = 0.0
        gate = asyncio.Event()
        real_read = export_module._read_ledger

        async def slow_read(user_id: int):
            await gate.wait()
            return await real_read(user_id)

        async def pause(work: asyncio.Future, seconds: float) -> None:
            nonlocal clock
            clock += seconds
            if clock >= 120:
                gate.set()
                await asyncio.wait({work})

        monkeypatch.setattr(export_module, "_read_ledger", slow_read)
        moments, pieces = [], []
        async for piece in exporting(people.anna, pause=pause).stream():
            assert piece
            moments.append(clock)
            pieces.append(piece)
        assert clock >= 120
        assert max(later - earlier for earlier, later in zip(moments, moments[1:], strict=False)) <= LONGEST_SILENCE
        assert BEAT_SECONDS < LONGEST_SILENCE
        readme = unzip(b"".join(pieces))[f"{ROOT}/README.md"].decode()
        assert readme.rstrip("\n") == readme_text("it", "anna", MOMENT.date()).rstrip("\n")

    @pytest.mark.asyncio
    async def test_a_file_that_vanished_is_said_at_the_end(self, people, monkeypatch):
        gone = static_uploads.save_upload(b"gone", "gone.txt", people.anna.id, mime_type="text/plain")
        static_uploads.save_upload(b"kept", "kept.txt", people.anna.id, mime_type="text/plain")
        report = storage.save_uploaded_file(b"gone too\n", "gone.csv", people.anna.id, people.home.id)
        kept = storage.save_uploaded_file(b"kept too\n", "kept.csv", people.anna.id, people.home.id)
        listed = export_module._list_files

        def list_then_delete(*args: Any) -> None:
            listed(*args)
            static_uploads.delete_upload(gone.id)
            storage.delete_file(report.file_id)

        monkeypatch.setattr(export_module, "_list_files", list_then_delete)
        entries = await files_of(people.anna)
        assert list(entries)[-1] == "MISSING.txt"
        assert entries["MISSING.txt"].decode().splitlines() == ["brokers/Home/reports.zip/gone.csv", "files/gone.txt"]
        assert entries["files/kept.txt"] == b"kept"
        assert list(unzip(entries["brokers/Home/reports.zip"])) == ["kept.csv"]
        assert kept.file_id

    @pytest.mark.asyncio
    async def test_all_the_reports_vanished(self, people, monkeypatch):
        """No ``reports.zip`` rather than an empty one."""
        storage.save_uploaded_file(b"gone\n", "gone.csv", people.anna.id, people.home.id)
        monkeypatch.setattr(storage, "get_file_path", lambda _file_id: None)
        entries = await files_of(people.anna)
        assert "brokers/Home/reports.zip" not in entries
        assert entries["MISSING.txt"].decode().splitlines() == ["brokers/Home/reports.zip/gone.csv"]

    @pytest.mark.asyncio
    @pytest.mark.parametrize("failing", ["_read_ledger", "price_rows", "transaction_csv"])
    async def test_an_error_leaves_no_valid_zip(self, people, monkeypatch, failing):
        def fail(*_args: Any):
            raise RuntimeError("the disk is on fire")

        monkeypatch.setattr(export_module, failing, fail)
        export = exporting(people.anna)
        pieces: list[bytes] = []
        with pytest.raises(RuntimeError, match="on fire"):
            async for piece in export.stream():
                pieces.append(piece)
        assert pieces and not export.finished
        with pytest.raises(zipfile.BadZipFile):
            zipfile.ZipFile(io.BytesIO(b"".join(pieces)))

    @pytest.mark.asyncio
    async def test_a_download_stopped_midway_leaves_no_file_open(self, people, monkeypatch):
        static_uploads.save_upload(bytes(range(256)) * 4096, "big.bin", people.anna.id)
        opened = []
        real_open = export_module._open_file

        def spy(path: Optional[Path]):
            opened.append(real_open(path))
            return opened[-1]

        monkeypatch.setattr(export_module, "_open_file", spy)
        export = exporting(people.anna)
        stream = export.stream()
        async for _piece in stream:
            if opened:
                break
        assert not opened[0].closed, "the test stopped too late"
        await stream.aclose()
        assert opened[0].closed
        assert not export.finished

    @pytest.mark.asyncio
    async def test_every_entry_may_pass_four_gigabytes(self, people, monkeypatch):
        storage.save_uploaded_file(b"x\n", "report.csv", people.anna.id, people.home.id)
        static_uploads.save_upload(b"text", "note.txt", people.anna.id, mime_type="text/plain")
        opened: dict[str, bool] = {}
        real_open = zipfile.ZipFile.open

        def spy(archive, info, mode="r", *args, force_zip64=False, **kwargs):
            if mode == "w":
                opened[info.filename] = force_zip64
            return real_open(archive, info, mode, *args, force_zip64=force_zip64, **kwargs)

        monkeypatch.setattr(zipfile.ZipFile, "open", spy)
        await collect(exporting(people.anna))
        assert {f"{ROOT}/brokers/Home/reports.zip", "report.csv", f"{ROOT}/files/note.txt"} <= set(opened)
        assert all(opened.values())


class TestTheEditors:
    @pytest.mark.asyncio
    async def test_the_series_are_the_golden_ones_the_frontend_reads(self, engine):
        """When a format changes on purpose, write the new text in ``GOLDEN``: the frontend's test then says whether its editors read it."""
        user = User(username="golden", email="golden@example.test", hashed_password="x")
        broker, asset = Broker(name="Golden"), Asset(display_name="Golden", currency="EUR")
        await save(engine, user, broker, asset)
        common = {"asset_id": asset.id, "currency": "EUR"}
        await save(
            engine,
            BrokerUserAccess(user_id=user.id, broker_id=broker.id, role=UserRole.OWNER, share_percentage=Decimal("1")),
            tx(broker, TransactionType.BUY, asset_id=asset.id, quantity=Decimal("1"), amount=Decimal("-1"), currency="USD"),
            PriceHistory(**common, date=date(2025, 1, 2), open=Decimal("10.5"), high=Decimal("11"), low=Decimal("10"), close=Decimal("10.75"), volume=Decimal("1500000"), source_plugin_key="manual", fetched_at=MOMENT),
            PriceHistory(**common, date=date(2025, 1, 3), close=Decimal("0.000000012345"), source_plugin_key="yfinance", fetched_at=MOMENT),
            AssetEvent(**common, date=date(2025, 1, 2), type=AssetEventType.DIVIDEND, value=Decimal("1.25"), notes='first; "quoted"\nsecond', updated_at=MOMENT, created_at=MOMENT),
            AssetEvent(**common, date=date(2025, 1, 3), type=AssetEventType.PRICE_ADJUSTMENT, value=Decimal("-2.5"), notes="=1+1", updated_at=MOMENT, created_at=MOMENT),
            FxRate(date=date(2025, 1, 2), base="EUR", quote="USD", rate=Decimal("1.0912"), source="ECB", fetched_at=MOMENT),
            FxRate(date=date(2025, 1, 3), base="EUR", quote="USD", rate=Decimal("0.000098765"), source="MANUAL", fetched_at=MOMENT),
        )
        entries = await files_of(user)
        made = {kind: entries[name].decode() for kind, name in (("prices", "assets/Golden/prices.csv"), ("events", "assets/Golden/events.csv"), ("rates", "fx/EUR-USD/rates.csv"))}
        assert made == json.loads(GOLDEN.read_text(encoding="utf-8"))


class TestTheImportWizard:
    @pytest.mark.asyncio
    async def test_an_exported_file_is_offered_the_generic_csv(self, people):
        """What the README tells the user to choose, and what the wizard proposes by itself."""
        for broker in ("Home", "Shared"):
            content = (await files_of(people.anna))[f"brokers/{broker}/transactions.csv"]
            uploaded = storage.save_uploaded_file(content, "transactions.csv", people.anna.id, people.home.id)
            assert "broker_generic_csv" in uploaded.compatible_plugins
            assert BRIMProviderRegistry.auto_detect_plugin(storage.get_file_path(uploaded.file_id)) == "broker_generic_csv"


class TestTheReadme:
    @pytest.mark.parametrize("language", LANGUAGES)
    def test_each_language_has_its_own(self, language):
        text = readme_text(language, "anna", MOMENT.date())
        assert "anna" in text and "2026-01-02" in text and "$" not in text
        assert language == "en" or text != readme_text("en", "anna", MOMENT.date())
        links = re.findall(r"https://\S+", text)
        assert len(links) == 6
        prefix = "https://librefolio.github.io/LibreFolio/" + ("" if language == "en" else f"{language}/")
        for link in links:
            page = link.removeprefix(prefix).strip("/")
            docs = PROJECT_ROOT / "mkdocs_src" / "docs"
            assert link.startswith(prefix)
            assert (docs / f"{page}.{language}.md").is_file() or (docs / page / f"index.{language}.md").is_file(), link

    @pytest.mark.parametrize("language", LANGUAGES)
    def test_every_file_of_the_zip_is_explained(self, language):
        text = readme_text(language, "anna", MOMENT.date())
        for name in ("account/", "transactions.csv", "reports.zip", "prices.csv", "events.csv", "rates.csv", "files/", "MISSING.txt", "plugin_settings.json", "asset_symbol", "asset_name"):
            assert name in text

    def test_an_unknown_language_reads_english(self):
        assert readme_text("de", "anna", MOMENT.date()) == readme_text("en", "anna", MOMENT.date())


class TestTheLimit:
    def test_one_at_a_time_and_one_every_five_minutes(self):
        now = [1000.0]
        gate = ExportGate(clock=lambda: now[0])
        _, lease = gate.enter(1)
        refused, second = gate.enter(1)
        assert second is None and refused.reason == "running" and refused.retry_after > 0
        assert gate.enter(2)[1] is not None, "another user is not held up"
        lease.release(succeeded=True)
        lease.release()
        refused, second = gate.enter(1)
        assert second is None and (refused.reason, refused.retry_after) == ("recent", EXPORT_WINDOW_SECONDS)
        now[0] += EXPORT_WINDOW_SECONDS - 0.5
        assert gate.availability(1).retry_after == 1
        now[0] += 0.5
        assert gate.availability(1).available and gate.enter(1)[1] is not None

    def test_after_a_failure_at_once(self):
        gate = ExportGate(clock=lambda: 0.0)
        gate.enter(1)[1].release(succeeded=False)
        assert gate.enter(1)[1] is not None


class TestTheResponse:
    """``MyDataResponse`` driven as the server drives it, without a server."""

    SCOPE = {"type": "http", "asgi": {"spec_version": "2.3"}, "method": "GET", "path": "/", "headers": []}

    @staticmethod
    async def nothing_received() -> dict:
        await asyncio.Event().wait()
        return {}

    @pytest.mark.asyncio
    async def test_a_whole_download_counts(self, people):
        gate = ExportGate(clock=lambda: 0.0)
        sent: list[dict] = []

        async def send(message: dict) -> None:
            sent.append(message)

        await MyDataResponse(exporting(people.anna), gate.enter(1)[1])(self.SCOPE, self.nothing_received, send)
        headers = {name.decode(): value.decode() for name, value in sent[0]["headers"]}
        assert headers["content-type"] == "application/zip"
        assert headers["cache-control"] == "no-store"
        assert f'filename="{ROOT}.zip"' in headers["content-disposition"]
        assert "content-length" not in headers
        assert unzip(b"".join(message.get("body", b"") for message in sent[1:]))
        assert gate.availability(1).reason == "recent"

    @pytest.mark.asyncio
    async def test_a_browser_that_leaves_frees_the_place(self, people):
        gate = ExportGate(clock=lambda: 0.0)
        left = asyncio.Event()

        async def receive() -> dict:
            await left.wait()
            return {"type": "http.disconnect"}

        async def send(message: dict) -> None:
            if message["type"] == "http.response.body":
                left.set()
                await asyncio.Event().wait()  # nobody reads any more

        export = exporting(people.anna)
        await asyncio.wait_for(MyDataResponse(export, gate.enter(1)[1])(self.SCOPE, receive, send), timeout=30)
        assert not export.finished
        assert gate.availability(1).available

    @pytest.mark.asyncio
    async def test_an_error_frees_the_place(self, people, monkeypatch):
        async def fail(_user_id: int):
            raise RuntimeError("on fire")

        async def send(_message: dict) -> None:
            return None

        monkeypatch.setattr(export_module, "_read_ledger", fail)
        gate = ExportGate(clock=lambda: 0.0)
        with pytest.raises((RuntimeError, ExceptionGroup)):
            await MyDataResponse(exporting(people.anna), gate.enter(1)[1])(self.SCOPE, self.nothing_received, send)
        assert gate.availability(1).available

    @pytest.mark.asyncio
    async def test_a_response_never_sent_frees_the_place(self, people):
        gate = ExportGate(clock=lambda: 0.0)
        response = MyDataResponse(exporting(people.anna), gate.enter(1)[1])
        assert gate.availability(1).reason == "running"
        del response
        assert gate.availability(1).available
