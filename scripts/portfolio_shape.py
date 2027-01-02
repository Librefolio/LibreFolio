"""Describe the shape of a portfolio, never its content: how many assets, transactions, currencies and prices it has, and
how long the Dashboard's calculation takes on this machine.

For a user whose Dashboard is slow (GitHub issue 115): the report lets us build an invented portfolio of the same shape and
measure on it. One file, the standard library alone for the counts, so it also runs on an installation that does not have it:

    docker compose exec -T librefolio python - < portfolio_shape.py > librefolio-shape.txt

- The database is opened read-only. Run as root (``docker compose exec``), it first becomes the owner of the database file.
- It writes no name, identifier, amount, quantity, price, date, address, note or path: days are counted from the first
  transaction, assets and brokers are numbered by this report. ``test_portfolio_shape.py`` holds the promise.
- The times come from the app's own code, in this process: ``--no-timing`` leaves them out.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

FORMAT = 1
#: No new measure starts after this many seconds; the one running ends
TIMING_BUDGET = 300
#: What ``speed_test`` takes on the computer the app is developed on, to compare
REFERENCE_SPEED = 0.23
DUST = 1e-9


def out(line: str = "") -> None:
    print(line)


def title(text: str) -> None:
    out(f"\n## {text}")


def table(header: list[str], rows: list[list]) -> None:
    """Columns aligned with spaces: read by a person, split on spaces by a script."""
    cells = [header, *[[str(cell) for cell in row] for row in rows]]
    widths = [max(len(row[index]) for row in cells) for index in range(len(header))]
    for row in cells:
        out("  ".join(cell.rjust(width) for cell, width in zip(row, widths, strict=True)))


def first_line(path: str) -> str | None:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").strip("\x00\n ").split("\n")[0] or None
    except OSError:
        return None


# ── The machine ──────────────────────────────────────────────────────────────


def cpu_name() -> str:
    board = first_line("/proc/device-tree/model")  # a Raspberry Pi and its like
    if board:
        return board
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace").splitlines():
            if line.lower().startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return "unknown"


def memory_mib() -> str:
    line = first_line("/proc/meminfo") or ""
    parts = line.split()
    return str(int(parts[1]) // 1024) if len(parts) > 1 and parts[1].isdigit() else "unknown"


def speed_test() -> float:
    """Seconds for a fixed piece of work of the same kind as the calculation (decimals and dictionaries, one core)."""
    start = time.perf_counter()
    totals: dict[int, Decimal] = {}
    step = Decimal("1.000137")
    value = Decimal("100.25")
    for index in range(400_000):
        value = (value * step).quantize(Decimal("0.000001")) if index % 97 else Decimal("100.25")
        totals[index % 500] = totals.get(index % 500, Decimal(0)) + value
    return time.perf_counter() - start


def machine() -> None:
    title("Machine")
    out(f"cpu: {cpu_name()}")
    out(f"cores: {os.cpu_count()} (usable here: {len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else os.cpu_count()})")
    out(f"container cpu limit: {first_line('/sys/fs/cgroup/cpu.max') or 'unknown'}")
    out(f"memory MiB: {memory_mib()}")
    out(f"container memory limit, bytes: {first_line('/sys/fs/cgroup/memory.max') or 'unknown'}")
    out(f"python: {sys.version.split()[0]}")
    out(f"speed test, seconds: {speed_test():.2f} (our computer: {REFERENCE_SPEED:.2f})")


# ── The shape ────────────────────────────────────────────────────────────────


def day(text: str) -> date:
    return date.fromisoformat(str(text)[:10])


def largest_user(db: sqlite3.Connection) -> int | None:
    row = db.execute("SELECT a.user_id, COUNT(*) AS n FROM broker_user_access a JOIN transactions t ON t.broker_id = a.broker_id GROUP BY a.user_id ORDER BY n DESC, a.user_id LIMIT 1").fetchone()
    return row[0] if row else None


def installation(db: sqlite3.Connection, path: Path) -> None:
    title("Installation")
    out(f"version: {first_line('VERSION') or 'unknown'}")
    out(f"schema: {db.execute('SELECT version_num FROM alembic_version').fetchone()[0]}")
    out(f"database MB: {path.stat().st_size / 1e6:.1f}")
    for name in ("users", "brokers", "assets", "transactions", "price_history", "asset_events", "fx_rates"):
        out(f"{name}: {db.execute(f'SELECT COUNT(*) FROM {name}').fetchone()[0]}")  # noqa: S608 — the fixed names above
    out(f"prices with open, high and low: {db.execute('SELECT COUNT(*) FROM price_history WHERE open IS NOT NULL AND high IS NOT NULL AND low IS NOT NULL').fetchone()[0]}")


def days_held(moves: list[tuple[date, float]], today: date) -> tuple[int, bool, bool]:
    """Days with units in hand, whether some are left today, and whether the position was ever below zero."""
    held, units, short, previous = 0, 0.0, False, None
    for when, quantity in sorted(moves):
        if previous is not None and abs(units) > DUST:
            held += (when - previous).days
        units += quantity
        short = short or units < -DUST
        previous = when
    still = abs(units) > DUST
    if previous is not None and still:
        held += max((today - previous).days, 0)
    return held, still, short


def portfolio(db: sqlite3.Connection, user_id: int) -> None:
    today = date.today()
    shares = [row[0] for row in db.execute("SELECT share_percentage FROM broker_user_access WHERE user_id = ?", (user_id,))]
    rows = db.execute(
        "SELECT t.broker_id, t.asset_id, t.type, t.date, t.quantity, t.currency, t.related_transaction_id IS NOT NULL, t.parent_transaction_id IS NOT NULL FROM transactions t JOIN broker_user_access a ON a.broker_id = t.broker_id WHERE a.user_id = ? ORDER BY t.date, t.id",
        (user_id,),
    ).fetchall()
    first = day(rows[0][3])

    title("Portfolio (the user with the most transactions)")
    out(f"brokers: {len(shares)}")
    out(f"brokers owned in part: {sum(1 for share in shares if float(share) < 1)}")
    out(f"transactions: {len(rows)}")
    out(f"years since the first: {(today - first).days / 365.25:.1f}")
    out(f"linked in pairs: {sum(1 for row in rows if row[6])}")
    out(f"charges linked to another: {sum(1 for row in rows if row[7])}")
    base = db.execute("SELECT base_currency FROM user_settings WHERE user_id = ?", (user_id,)).fetchone()
    out(f"main currency: {base[0] if base else 'unknown'}")

    title("Transactions by kind")
    table(["kind", "count"], [[kind, count] for kind, count in Counter(row[2] for row in rows).most_common()])
    title("Transactions by currency")
    table(["currency", "count"], [[code or "none", count] for code, count in Counter(row[5] for row in rows).most_common()])
    title("Transactions by quarter, from the first")
    quarters = Counter((day(row[3]) - first).days // 91 for row in rows)
    out(" ".join(str(quarters.get(index, 0)) for index in range(max(quarters) + 1)))

    by_asset: dict[int, list] = defaultdict(list)
    for row in rows:
        if row[1] is not None:
            by_asset[row[1]].append(row)
    kinds = dict(db.execute("SELECT id, asset_type FROM assets"))
    currencies = dict(db.execute("SELECT id, currency FROM assets"))
    prices = dict(db.execute("SELECT asset_id, COUNT(*) FROM price_history GROUP BY asset_id"))
    events = Counter()
    for asset_id, kind in db.execute("SELECT asset_id, type FROM asset_events"):
        events[asset_id, kind == "SPLIT"] += 1
    title(f"Assets with a transaction: {len(by_asset)}")
    out("from and to: weeks after the first transaction. held: days with units in hand. prices: days with a price.")
    lines = []
    for number, (asset_id, moves) in enumerate(sorted(by_asset.items(), key=lambda item: -len(item[1])), 1):
        held, still, short = days_held([(day(move[3]), float(move[4] or 0)) for move in moves], today)
        count = Counter(move[2] for move in moves)
        other = len(moves) - count["BUY"] - count["SELL"] - count["DIVIDEND"] - count["INTEREST"]
        weeks = [(day(move[3]) - first).days // 7 for move in moves]
        lines.append(
            [number, kinds.get(asset_id, "?"), currencies.get(asset_id, "?"), count["BUY"], count["SELL"], count["DIVIDEND"] + count["INTEREST"], other, len({move[0] for move in moves})]
            + [weeks[0], weeks[-1], held, "yes" if still else "no", "yes" if short else "no", prices.get(asset_id, 0), events[asset_id, True], events[asset_id, False]]
        )
    table(["n", "type", "currency", "buys", "sells", "income", "other", "brokers", "from", "to", "held", "open", "short", "prices", "splits", "events"], lines)

    title("Exchange rates")
    table(["pair", "days"], [[f"{base}/{quote}", count] for base, quote, count in db.execute("SELECT base, quote, COUNT(*) FROM fx_rates GROUP BY base, quote ORDER BY 3 DESC, 1, 2")])


# ── The times ────────────────────────────────────────────────────────────────


async def timing(path: Path, user_id: int) -> None:
    """The Dashboard's own questions, asked to the app's code on a read-only connection, one after the other."""
    import logging  # noqa: PLC0415

    logging.disable(logging.CRITICAL)
    sys.path.insert(0, os.getcwd())
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine  # noqa: PLC0415
    from sqlalchemy.pool import NullPool  # noqa: PLC0415

    from backend.app.schemas.common import OpenDateRangeModel  # noqa: PLC0415
    from backend.app.services.portfolio import report  # noqa: PLC0415
    from backend.app.services.portfolio.portfolio_service import PortfolioService  # noqa: PLC0415

    engine = create_async_engine(f"sqlite+aiosqlite:///file:{path}?mode=ro&uri=true", poolclass=NullPool)
    cards = {"include_history": True, "include_allocation_history": True, "include_income_history": True, "include_cost_history": True, "include_deposit_history": True, "include_acquisition_funding": True}
    off = {"include_history": False, "include_allocation_history": False}
    questions = {"cards": cards, "positions": {**off, "include_positions_contribution": True}, "candles": {**off, "include_pnl_candles": True}}
    began = time.perf_counter()
    today = date.today()
    rows = []
    for label, days in (("3M", 91), ("1Y", 365), ("5Y", 1826), ("3M again", 91)):
        row = [label.replace(" ", "-")]
        for flags in questions.values():
            if time.perf_counter() - began > TIMING_BUDGET:
                row.append("skipped")
                continue
            query = report.PortfolioReportQuery(include_summary=True, date_range=OpenDateRangeModel(start=today - timedelta(days=days), end=today), **flags)
            start = time.perf_counter()
            async with AsyncSession(engine, expire_on_commit=False) as session:
                (await PortfolioService(session).get_report(user_id=user_id, query=query)).model_dump_json()
            row.append(f"{time.perf_counter() - start:.1f}")
        print(f"measured {label}", file=sys.stderr)
        rows.append(row)
    await engine.dispose()
    table(["period", *questions], rows)


# ── Main ─────────────────────────────────────────────────────────────────────


def become_owner_of(path: Path) -> None:
    """Root becomes the user the database belongs to: nothing this run could touch ends up owned by root."""
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        owner = path.stat()
        os.setgroups([])
        os.setgid(owner.st_gid)
        os.setuid(owner.st_uid)


def main() -> int:
    parser = argparse.ArgumentParser(description="The shape of a portfolio, without its content, and how long its calculation takes.")
    parser.add_argument("--db", type=Path, help="the database file (default: sqlite/app.db of the data directory)")
    parser.add_argument("--no-timing", action="store_true", help="only the counts, not the times")
    args = parser.parse_args()
    path = args.db or Path(os.environ.get("LIBREFOLIO_DATA_DIR", "backend/data/prod")) / "sqlite" / "app.db"
    if not path.is_file():
        print("Nothing was measured: there is no database there.\n👉 Say where it is with --db <file>", file=sys.stderr)
        return 1
    path = path.resolve()
    become_owner_of(path)
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)

    out(f"LibreFolio portfolio shape, format {FORMAT}")
    out("No names, identifiers, amounts, quantities, prices, dates or notes. It is plain text: read it before you send it.")
    machine()
    installation(db, path)
    user_id = largest_user(db)
    if user_id is None:
        out("\nNo transactions: there is no portfolio to describe.")
        return 0
    portfolio(db, user_id)
    db.close()
    if not args.no_timing:
        title("Seconds for the Dashboard's questions, one at a time")
        try:
            asyncio.run(timing(path, user_id))
        except Exception as error:  # noqa: BLE001 — the counts above are useful without the times
            out(f"not measured: {type(error).__name__}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
