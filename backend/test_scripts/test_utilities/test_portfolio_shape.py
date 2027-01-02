"""scripts/portfolio_shape.py — the report a user can send: it counts right, it holds nothing private, it changes nothing.

Every case runs the script as a user does, piped into a Python of its own (``python - < portfolio_shape.py``), on a private
SQLite file under ``tmp_path`` whose every name, code, figure and date is invented and easy to find again in the report.
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlmodel import Session, create_engine

from backend.app.db.base import SQLModel  # every model, for create_all
from backend.app.db.models import Asset, AssetEvent, AssetEventType, AssetType, Broker, BrokerUserAccess, FxRate, PriceHistory, Transaction, TransactionType, User, UserRole

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts" / "portfolio_shape.py"
D = Decimal

FIRST = date.today() - timedelta(days=70)
#: What the database holds and the report must not: names, codes, notes, addresses, figures
PRIVATE = ("Zanzibar", "Quokka", "ZZ0009876543", "QKKA", "secret note", "secret tag", "ada.invented", "1357", "8642", "7.531", "73.19")


def book(folder: Path, *, with_transactions: bool = True) -> Path:
    path = folder / "sqlite" / "app.db"
    path.parent.mkdir(parents=True)
    engine = create_engine(f"sqlite:///{path}")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as db:
        db.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(64))"))
        db.execute(text("INSERT INTO alembic_version VALUES ('000_invented_schema')"))
        if with_transactions:
            user = User(username="ada.invented", email="ada.invented@example.test", hashed_password="x")
            bank, other = Broker(name="Zanzibar Bank"), Broker(name="Zanzibar Two")
            kept = Asset(display_name="Quokka Fund", currency="USD", asset_type=AssetType.ETF_STOCK, identifier_isin="ZZ0009876543", identifier_ticker="QKKA")
            sold = Asset(display_name="Quokka Bond", currency="EUR", asset_type=AssetType.BOND)
            db.add_all([user, bank, other, kept, sold])
            db.flush()
            db.add_all([BrokerUserAccess(user_id=user.id, broker_id=bank.id, role=UserRole.OWNER, share_percentage=D("1")), BrokerUserAccess(user_id=user.id, broker_id=other.id, role=UserRole.OWNER, share_percentage=D("0.5"))])

            def move(kind: TransactionType, on: int, quantity: str, amount: str, asset: Asset | None = None, currency: str = "EUR", broker: Broker = bank) -> Transaction:
                return Transaction(broker_id=broker.id, asset_id=asset.id if asset else None, type=kind, date=FIRST + timedelta(days=on), quantity=D(quantity), amount=D(amount), currency=currency, description="secret note", tags="secret tag")

            db.add_all(
                [
                    move(TransactionType.DEPOSIT, 0, "0", "8642.97"),
                    move(TransactionType.BUY, 7, "7.531", "-1357.24", kept, "USD"),
                    move(TransactionType.BUY, 14, "7.531", "-1357.24", kept, "USD", other),
                    move(TransactionType.BUY, 21, "5", "-365.95", sold),
                    move(TransactionType.SELL, 31, "-5", "365.95", sold),
                    move(TransactionType.DIVIDEND, 40, "0", "13.57", kept, "USD"),
                ]
            )
            db.add_all([PriceHistory(asset_id=asset.id, date=FIRST + timedelta(days=on), close=D("73.19"), currency=asset.currency, source_plugin_key="manual", **({"open": D("73.19"), "high": D("73.19"), "low": D("73.19")} if asset is kept else {})) for asset in (kept, sold) for on in range(70)])
            db.add_all([FxRate(base="EUR", quote="USD", date=FIRST + timedelta(days=on), rate=D("1.2345"), source="ECB") for on in range(70)])
            db.add(AssetEvent(asset_id=kept.id, date=FIRST + timedelta(days=35), type=AssetEventType.DIVIDEND, value=D("0.5"), currency="USD", notes="secret note"))
        db.commit()
    engine.dispose()
    return path


def run(folder: Path, *options: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "LIBREFOLIO_DATA_DIR": str(folder), "LIBREFOLIO_TEST_MODE": "1"}
    with SCRIPT.open() as script:
        return subprocess.run([sys.executable, "-", *options], stdin=script, capture_output=True, text=True, cwd=ROOT, env=env, timeout=120, check=False)


def section(report: str, heading: str) -> list[list[str]]:
    lines = report.split(f"## {heading}", 1)[1].split("\n## ", 1)[0].splitlines()[1:]
    return [line.split() for line in lines if line.strip()]


def test_the_counts(tmp_path: Path) -> None:
    book(tmp_path)
    result = run(tmp_path, "--no-timing")
    assert result.returncode == 0, result.stderr
    report = result.stdout
    facts = dict(line.split(": ", 1) for line in report.splitlines() if re.match(r"^[a-z_, ]+: ", line))
    assert (facts["brokers owned in part"], facts["price_history"], facts["fx_rates"], facts["schema"]) == ("1", "140", "70", "000_invented_schema")
    assert facts["prices with open, high and low"] == "70", "the sold bond has the closes alone"
    assert dict(section(report, "Transactions by kind")[1:]) == {"BUY": "3", "DEPOSIT": "1", "SELL": "1", "DIVIDEND": "1"}
    assert dict(section(report, "Transactions by currency")[1:]) == {"EUR": "3", "USD": "3"}
    header, *rows = section(report, "Assets with a transaction: 2")[1:]
    kept, sold = (dict(zip(header, row, strict=True)) for row in rows)
    # Most transactions first. Held from day 7 to today (63 days); bought on day 21 and all sold on day 31
    assert {key: kept[key] for key in ("type", "currency", "buys", "income", "brokers", "from", "to", "held", "open", "events")} == dict(
        zip(("type", "currency", "buys", "income", "brokers", "from", "to", "held", "open", "events"), ("ETF_STOCK", "USD", "2", "1", "2", "1", "5", "63", "yes", "1"), strict=True)
    )
    assert (sold["buys"], sold["sells"], sold["held"], sold["open"], sold["short"], sold["prices"]) == ("1", "1", "10", "no", "no", "70")
    assert "Seconds" not in report


def test_nothing_private_and_nothing_changed(tmp_path: Path) -> None:
    path = book(tmp_path)
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    result = run(tmp_path)
    assert result.returncode == 0, result.stderr
    everything = result.stdout + result.stderr
    assert [word for word in PRIVATE if word.lower() in everything.lower()] == []
    assert str(tmp_path) not in everything
    assert re.findall(r"\d{4}-\d{2}-\d{2}", everything) == []
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before
    # The times are there: the app's own code answered every question
    header, *rows = section(result.stdout, "Seconds for the Dashboard's questions, one at a time")
    assert header == ["period", "cards", "positions", "candles"]
    assert [row[0] for row in rows] == ["3M", "1Y", "5Y", "3M-again"]
    assert all(re.fullmatch(r"\d+\.\d", cell) for row in rows for cell in row[1:])


@pytest.mark.parametrize("there_is_a_database", [True, False])
def test_nothing_to_describe(tmp_path: Path, there_is_a_database: bool) -> None:
    if there_is_a_database:
        book(tmp_path, with_transactions=False)
    result = run(tmp_path)
    assert result.returncode == (0 if there_is_a_database else 1)
    assert ("No transactions" in result.stdout) is there_is_a_database
    assert ("Nothing was measured" in result.stderr) is not there_is_a_database
