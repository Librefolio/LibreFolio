"""Danske Bank importer: the source rows of the two exports, how they are read, and how a file is told apart."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from backend.app.services.brim import brim_report_set_core as core
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider
from backend.app.services.brim_providers.broker_danske_bank._common import _ACCOUNT, _CASH_HEADERS, _CASH_REQUIRED, _COMBINED_MARKERS, _CUSTODY_HEADERS, _CUSTODY_REQUIRED, _HEADER_SCAN_ROWS, CASH_COLUMNS, CURRENCY, CUSTODY_COLUMNS, _cell_text, _to_date, _to_decimal, logger

# =============================================================================
# SOURCE ROWS
# =============================================================================


@dataclass(eq=False)
class _Outcome:
    kind: str = ""
    zone: str = ""
    reason: str = ""
    checkpoint: Optional[date] = None


@dataclass(eq=False)
class _CustodyRow:
    file_index: int
    file_count: int
    row: int
    cells: Dict[str, str]
    account: str
    trade: Optional[date]
    value: Optional[date]
    name: str
    qty: Optional[Decimal]
    price: Optional[Decimal]
    summa: Optional[Decimal]
    currency: str
    klass: str = ""
    outcome: _Outcome = field(default_factory=_Outcome)

    @property
    def source(self) -> str:
        return core.source("custody", self.file_index, self.file_count, self.row)

    @property
    def signature(self) -> Tuple[str, ...]:
        return tuple(self.cells[column] for column in CUSTODY_COLUMNS)

    @property
    def title(self) -> str:
        return core.norm(self.name)

    @property
    def order_type(self) -> str:
        return self.cells["Toimeksiantotyyppi"]

    @property
    def trade_signature(self) -> Tuple[Any, ...]:
        return (self.title, self.qty, self.price, self.trade, core.norm(self.order_type))

    @property
    def day(self) -> Optional[date]:
        return self.value or self.trade


@dataclass(eq=False)
class _CashRow:
    file_index: int
    file_count: int
    row: int
    cells: Dict[str, str]
    value: Optional[date]
    label: str
    amount: Optional[Decimal]
    saldo: Optional[Decimal]
    status: str
    klass: str = ""
    name: str = ""
    outcome: _Outcome = field(default_factory=_Outcome)

    @property
    def source(self) -> str:
        return core.source("cash", self.file_index, self.file_count, self.row)

    @property
    def signature(self) -> Tuple[str, ...]:
        return tuple(self.cells[column] for column in CASH_COLUMNS)

    @property
    def day(self) -> Optional[date]:
        return self.value


def _custody_layout(header: Sequence[Any]) -> Optional[Dict[str, int]]:
    columns = core.layout(header, _CUSTODY_HEADERS, _CUSTODY_REQUIRED)
    if columns is None:
        return None
    # The currency of Summa sits in the column right after it, with no header.
    after = columns["Summa"] + 1
    if "H" not in columns and after < len(header) and core.norm(header[after]) == "":
        columns["H"] = after
    return columns


def _cash_layout(header: Sequence[Any]) -> Optional[Dict[str, int]]:
    return core.layout(header, _CASH_HEADERS, _CASH_REQUIRED)


def _find_layout(rows: Sequence[Sequence[Any]], layout: Callable[[Sequence[Any]], Optional[Dict[str, int]]]) -> Optional[Tuple[int, Dict[str, int]]]:
    return core.find_layout(rows, layout, _HEADER_SCAN_ROWS)


def _read_custody(path: Path, file_index: int, file_count: int) -> List[_CustodyRow]:
    rows = core.xlsx_rows(path)
    found = _find_layout(rows, _custody_layout)
    if found is None:
        raise BRIMParseError("Not a Danske Bank custody export: the transaction columns are missing", details={"code": "danske_custody_columns_missing"})
    header_index, columns = found
    result = []
    for index in range(header_index + 1, len(rows)):
        raw = rows[index]
        if all(_cell_text(cell) == "" for cell in raw):
            continue
        cells = {name: _cell_text(raw[position]) if position < len(raw) else "" for name, position in columns.items()}
        result.append(_custody_row(cells, file_index, file_count, index + 1))
    return result


def _custody_row(cells: Dict[str, str], file_index: int, file_count: int, row: int) -> _CustodyRow:
    account = cells.pop(_ACCOUNT, "")
    for column in CUSTODY_COLUMNS:
        cells.setdefault(column, "")
    return _CustodyRow(
        file_index=file_index,
        file_count=file_count,
        row=row,
        cells=cells,
        account=account,
        trade=_to_date(cells["Kauppapäivä"]),
        value=_to_date(cells["Arvopäivä"]),
        name=cells["Sijoituskohde"],
        qty=_to_decimal(cells["Määrä"]),
        price=_to_decimal(cells["Kurssi"]),
        summa=_to_decimal(cells["Summa"]),
        currency=(cells["H"] or CURRENCY).upper(),
    )


def _read_cash(path: Path, file_index: int, file_count: int) -> List[_CashRow]:
    rows = core.csv_rows(path)
    found = _find_layout(rows, _cash_layout)
    if found is None:
        raise BRIMParseError("Not a Danske Bank cash statement: the account columns are missing", details={"code": "danske_cash_columns_missing"})
    header_index, columns = found
    result = []
    for index in range(header_index + 1, len(rows)):
        raw = rows[index]
        if all(cell.strip() == "" for cell in raw):
            continue
        cells = {name: raw[position].strip() if position < len(raw) else "" for name, position in columns.items()}
        for column in CASH_COLUMNS:
            cells.setdefault(column, "")
        result.append(
            _CashRow(
                file_index=file_index,
                file_count=file_count,
                row=index + 1,
                cells=cells,
                value=_to_date(cells["Pvm"]),
                label=cells["Saaja/Maksaja"],
                amount=_to_decimal(cells["Määrä"]),
                saldo=_to_decimal(cells["Saldo"]),
                status=cells["Tila"],
            )
        )
    return result


def _csv_kind(path: Path) -> Optional[str]:
    head = BRIMProvider._read_file_head(path, num_lines=_HEADER_SCAN_ROWS)
    rows = list(csv.reader(io.StringIO(head), delimiter=";"))
    if rows and all(marker in [cell.strip().lstrip("\ufeff") for cell in rows[0]] for marker in _COMBINED_MARKERS):
        return "combined"
    return "cash" if _find_layout(rows, _cash_layout) is not None else None


def _file_kind(path: Path) -> Optional[str]:
    """``custody``, ``cash``, ``combined`` or None; an unreadable file is simply not ours."""
    suffix = path.suffix.lower()
    try:
        if suffix in (".xlsx", ".xlsm"):
            return "custody" if _find_layout(core.xlsx_rows(path, limit=_HEADER_SCAN_ROWS), _custody_layout) is not None else None
        if suffix == ".csv":
            return _csv_kind(path)
    except Exception as exc:  # any read error means "not a Danske export"
        logger.debug("Danske Bank detection failed", error=type(exc).__name__)
        return None
    return None
