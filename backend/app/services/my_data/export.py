"""The ZIP of «Download my data»: its folders, filled one at a time while the browser receives them.

    librefolio-<username>-<date>/
    ├── README.md            first, before anything is read
    ├── account/             four JSON files to read
    ├── brokers/<broker>/    transactions.csv; reports.zip for the brokers the user owns
    ├── assets/<asset>/      prices.csv, events.csv
    ├── fx/<BASE>-<QUOTE>/   rates.csv
    ├── files/               what the user uploaded
    └── MISSING.txt          last, only when a file vanished meanwhile

Only the user's own data: the transactions of the brokers they can see, the reports of those they own, the files they
uploaded. Prices, events and rates are everyone's on the instance: those of the assets and currencies found in the
transactions.

Memory stays flat: the transactions are read once, together, so that the files agree with each other; everything else is
read one asset, one pair and one file at a time, and sent in pieces. While the first read lasts the README stays open and
takes an empty line now and then, so that no proxy takes the silence for a dead connection.

A file deleted meanwhile is listed in ``MISSING.txt``. Any other error stops the download without the archive's list, so
what arrived is no valid ZIP and nobody keeps half a copy for a whole one.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
from collections.abc import AsyncIterator, Awaitable, Callable, Generator, Iterable, Iterator
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, BinaryIO, Optional

import anyio.to_thread
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Asset, Broker, FxConversionRoute, FxRate, Transaction, UserRole
from backend.app.db.session import get_async_engine
from backend.app.schemas.brim import BRIMFileInfo
from backend.app.schemas.uploads import UploadFileInfo
from backend.app.services.accounts.settings_service import get_effective_base_currency
from backend.app.services.brim import storage
from backend.app.services.brokers.broker_service import BrokerService
from backend.app.services.files import static_uploads
from backend.app.services.my_data.account import account_files
from backend.app.services.my_data.names import NameBook, safe_name
from backend.app.services.my_data.readme import readme_text
from backend.app.services.my_data.transactions_csv import transaction_csv
from backend.app.services.my_data.zip_stream import ZipStream
from backend.app.services.platform.series_export import EVENT_COLUMNS, FX_RATE_COLUMNS, PRICE_COLUMNS, event_rows, fx_rate_rows, price_rows, stream_rows_as_csv

#: How much of a file or of a text goes into the archive at a time.
PIECE_BYTES = 64 * 1024
#: How long the first read may last in silence before the README takes an empty line. Well under the 10 s of the contract.
BEAT_SECONDS = 5.0

Pause = Callable[[asyncio.Future, float], Awaitable[Any]]


async def _pause(work: asyncio.Future, seconds: float) -> None:
    """Wait for ``work``, ``seconds`` at most."""
    await asyncio.wait({work}, timeout=seconds)


@dataclass(frozen=True)
class ExportOwner:
    """Whose data it is, and the language of the README."""

    user_id: int
    username: str
    language: str


@dataclass
class _Ledger:
    """What the first read found: enough to write every folder, but for the series and the files themselves."""

    account: dict[str, str]
    brokers: list[Broker]
    owned: set[int]
    transactions: dict[int, list[Transaction]]
    assets: dict[int, Asset]
    pairs: list[tuple[str, str]]
    reports: dict[int, list[BRIMFileInfo]] = field(default_factory=dict)
    loose_reports: list[BRIMFileInfo] = field(default_factory=list)
    uploads: list[UploadFileInfo] = field(default_factory=list)


def archive_name(username: str, moment: datetime) -> str:
    """The name of the ZIP without its extension, which is also its only top folder."""
    return safe_name(f"librefolio-{username}-{moment.date().isoformat()}", "librefolio")


def _session() -> AsyncSession:
    return AsyncSession(get_async_engine(), expire_on_commit=False)


# =============================================================================
# The first read
# =============================================================================


async def _fx_pairs(session: AsyncSession, currencies: set[str]) -> list[tuple[str, str]]:
    """The pairs the instance keeps between two of ``currencies``, and the steps of those it derives through a third one."""
    between = (FxConversionRoute.base.in_(currencies), FxConversionRoute.quote.in_(currencies))
    routes = list((await session.execute(select(FxConversionRoute).where(*between))).scalars())
    rated = (await session.execute(select(FxRate.base, FxRate.quote).where(FxRate.base.in_(currencies), FxRate.quote.in_(currencies)).distinct())).all()
    pairs = {(route.base, route.quote) for route in routes} | {(base, quote) for base, quote in rated}
    for route in routes:
        for step in json.loads(route.chain_steps):
            pairs.add(tuple(sorted((step["from"], step["to"]))))
    return sorted(pairs)


async def _read_database(user_id: int) -> _Ledger:
    """The account and every transaction. One statement reads them all: a pair saved meanwhile is in both files or in neither."""
    async with _session() as session:
        service = BrokerService(session)
        visible = await service.get_accessible_broker_ids(user_id)
        owned = set(await service.get_accessible_broker_ids(user_id, UserRole.OWNER))
        brokers = list((await session.execute(select(Broker).where(Broker.id.in_(visible)).order_by(Broker.name, Broker.id))).scalars())
        transactions: dict[int, list[Transaction]] = {broker.id: [] for broker in brokers}
        currencies = {await get_effective_base_currency(session, user_id)}
        for tx in (await session.execute(select(Transaction).where(Transaction.broker_id.in_(visible)).order_by(Transaction.date, Transaction.id))).scalars():
            transactions[tx.broker_id].append(tx)
            currencies |= {tx.currency, tx.cost_basis_currency}
        # The ids by subquery, not as a list: an SQL statement takes a limited number of values.
        used = select(Transaction.asset_id).where(Transaction.broker_id.in_(visible))
        assets = {asset.id: asset for asset in (await session.execute(select(Asset).where(Asset.id.in_(used)).order_by(Asset.display_name, Asset.id))).scalars()}
        currencies |= {asset.currency for asset in assets.values()}
        return _Ledger(
            account=await account_files(session, user_id),
            brokers=brokers,
            owned=owned,
            transactions=transactions,
            assets=assets,
            pairs=await _fx_pairs(session, {code for code in currencies if code}),
        )


def _list_files(ledger: _Ledger, user_id: int) -> None:
    """Add the user's files to ``ledger``. In a thread: it reads one small file per report and per upload."""
    for report in storage.list_files(broker_ids=sorted(ledger.owned)):
        if report.target_broker_id in ledger.owned:
            ledger.reports.setdefault(report.target_broker_id, []).append(report)
        elif report.target_broker_id is None and report.uploaded_by_user_id == user_id:
            # A report from before files had a broker. The list above holds everyone's: only the user's own are taken.
            ledger.loose_reports.append(report)
    ledger.uploads = static_uploads.list_uploads(user_id)[0]


async def _read_ledger(user_id: int) -> _Ledger:
    ledger = await _read_database(user_id)
    await asyncio.to_thread(_list_files, ledger, user_id)
    return ledger


# =============================================================================
# The archive
# =============================================================================


def _open_file(path: Optional[Path]) -> Optional[BinaryIO]:
    """The file open to be read, or ``None`` when it is no longer there. Any other failure is an error, and stays one."""
    if path is None:
        return None
    try:
        return path.open("rb")
    except FileNotFoundError:
        return None


_END = object()


def _advance(steps: Iterator[None]) -> bool:
    """Do the next step; whether there was one."""
    return next(steps, _END) is not _END


class MyDataExport:
    """One download: iterate ``stream`` for the bytes of the ZIP. ``finished`` once the last one was taken.

    The archive is written by *steps*: plain generators that write one piece at each ``next``, run in a thread. Between
    two steps the bytes made so far are sent. Closing a generator closes the file it was reading, so a download that stops
    midway leaves nothing open.
    """

    def __init__(self, owner: ExportOwner, moment: datetime, *, pause: Pause = _pause) -> None:
        self._owner = owner
        self._moment = moment
        self._pause = pause
        self._archive = ZipStream(moment)
        self._missing: list[str] = []
        self.name = archive_name(owner.username, moment)
        self.finished = False

    async def stream(self) -> AsyncIterator[bytes]:
        """The ZIP, piece by piece. Closed before the end, or stopped by an error, it leaves an archive without its list."""
        archive = self._archive
        try:
            archive.open(self._path("README.md"))
            archive.write(readme_text(self._owner.language, self._owner.username, self._moment.date()).encode("utf-8"))
            archive.push()
            yield archive.take()

            work = asyncio.ensure_future(_read_ledger(self._owner.user_id))
            try:
                while not work.done():
                    await self._pause(work, BEAT_SECONDS)
                    if not work.done():
                        archive.write(b"\n")
                        archive.push()
                        yield archive.take()
            finally:
                if not work.done():
                    work.cancel()
                    await asyncio.gather(work, return_exceptions=True)
            ledger = work.result()
            archive.close()

            async for steps in self._parts(ledger):
                try:
                    while await anyio.to_thread.run_sync(_advance, steps):
                        if piece := archive.take():
                            yield piece
                finally:
                    with contextlib.suppress(ValueError):  # the server is stopping, and the step still runs in its thread
                        steps.close()
            archive.finish()
            yield archive.take()
            self.finished = True
        finally:
            if not self.finished:
                archive.abandon()

    async def _parts(self, ledger: _Ledger) -> AsyncIterator[Generator[None]]:
        """The steps of every folder, in the order of the archive. A series is read only when its turn comes."""
        yield self._account(ledger)
        yield self._brokers(ledger)
        folders = NameBook()
        for asset in ledger.assets.values():
            async with _session() as session:
                prices = await price_rows(session, asset.id)
                events = await event_rows(session, asset.id)
            yield self._asset(f"assets/{folders.take(asset.display_name, asset.id, 'asset')}", prices, events)
        for base, quote in ledger.pairs:
            async with _session() as session:
                rates = await fx_rate_rows(session, base, quote)
            yield self._rates(base, quote, rates)
        yield self._files(ledger)
        yield self._missing_list()

    def _path(self, relative: str) -> str:
        return f"{self.name}/{relative}"

    # --- one entry -----------------------------------------------------------

    def _text(self, relative: str, lines: Iterable[str]) -> Generator[None]:
        """One text entry; ``lines`` is computed while it is written."""
        self._archive.open(self._path(relative))
        size = 0
        for line in lines:
            data = line.encode("utf-8")
            self._archive.write(data)
            size += len(data)
            if size >= PIECE_BYTES:
                size = 0
                yield
        self._archive.close()
        yield

    def _series(self, relative: str, columns: list[str], rows: list[dict[str, Any]]) -> Generator[None]:
        """The CSV of one series; no file for one without a row."""
        if rows:
            yield from self._text(relative, stream_rows_as_csv(columns, rows))

    # --- the folders ---------------------------------------------------------

    def _account(self, ledger: _Ledger) -> Generator[None]:
        for name, text in ledger.account.items():
            yield from self._text(f"account/{name}", (text,))

    def _brokers(self, ledger: _Ledger) -> Generator[None]:
        folders = NameBook()
        for broker in ledger.brokers:
            folder = f"brokers/{folders.take(broker.name, broker.id, 'broker')}"
            yield from self._text(f"{folder}/transactions.csv", transaction_csv(ledger.transactions[broker.id], ledger.assets))
            yield from self._reports(f"{folder}/reports.zip", ledger.reports.get(broker.id, []))

    def _reports(self, relative: str, reports: list[BRIMFileInfo]) -> Generator[None]:
        """``reports.zip``: the original reports of one broker, an archive inside the archive, to be extracted before importing one."""
        names = NameBook()
        inner: Optional[ZipStream] = None
        for report in reports:
            name = names.take(report.filename, report.file_id[:8], "report")
            source = _open_file(storage.get_file_path(report.file_id))
            if source is None:
                self._missing.append(f"{relative}/{name}")
                continue
            with source:
                if inner is None:
                    self._archive.open(self._path(relative))
                    inner = ZipStream(self._moment)
                inner.open(name)
                while data := source.read(PIECE_BYTES):
                    inner.write(data)
                    self._archive.write(inner.take())
                    yield
                inner.close()
        if inner is not None:
            inner.finish()
            self._archive.write(inner.take())
            self._archive.close()
            yield

    def _asset(self, folder: str, prices: list[dict[str, Any]], events: list[dict[str, Any]]) -> Generator[None]:
        # The events editor reads one line per event: a note on two lines would break its row in two.
        one_line = [event | {"notes": " ".join(event["notes"].splitlines()) if event["notes"] else event["notes"]} for event in events]
        yield from self._series(f"{folder}/prices.csv", PRICE_COLUMNS, prices)
        yield from self._series(f"{folder}/events.csv", EVENT_COLUMNS, one_line)

    def _rates(self, base: str, quote: str, rates: list[dict[str, Any]]) -> Generator[None]:
        # The rates editor finds the rate under the pair's own name, which also says its direction.
        column = f"{base}>{quote}"
        columns = [column if name == "rate" else name for name in FX_RATE_COLUMNS]
        yield from self._series(f"fx/{base}-{quote}/rates.csv", columns, [row | {column: row["rate"]} for row in rates])

    def _files(self, ledger: _Ledger) -> Generator[None]:
        names = NameBook()
        found = [
            *((upload.original_name, upload.id, static_uploads.get_upload_path) for upload in ledger.uploads),
            *((report.filename, report.file_id, storage.get_file_path) for report in ledger.loose_reports),
        ]
        for original, file_id, path_of in found:
            relative = f"files/{names.take(original, file_id[:8], 'file')}"
            source = _open_file(path_of(file_id))
            if source is None:
                self._missing.append(relative)
                continue
            with source:
                self._archive.open(self._path(relative))
                while data := source.read(PIECE_BYTES):
                    self._archive.write(data)
                    yield
                self._archive.close()
            yield

    def _missing_list(self) -> Generator[None]:
        if self._missing:
            yield from self._text("MISSING.txt", [f"{path}\n" for path in self._missing])
