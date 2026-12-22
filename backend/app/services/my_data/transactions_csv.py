"""One broker's transactions as the CSV file the Generic CSV plugin imports back.

The columns are the plugin's own (version 1.2.0, ``brim_providers/broker_generic_csv``). One file is one broker, so:

- a TRANSFER leaves as an ADJUSTMENT and a CASH_TRANSFER as a WITHDRAWAL or a DEPOSIT, the split the app itself makes
  (``SPLIT_TYPE_MAP``): the plugin refuses a pair between two brokers, and its other half is in the other broker's file;
- an FX_CONVERSION whose two legs are both here keeps its type, the same ``link`` on both; a leg alone leaves like the
  half of a pair;
- a linked FEE or TAX is a row of its own that names its operation (``ref``, ``parent_ref``). The ``fee`` and ``tax``
  columns are never written: a charge would come back twice.

Nothing is computed: a cost is written as it is saved, with ``cost_basis_mode`` ``manual`` so the import keeps it, and
only where the type written may carry one. A missing cost is an empty cell.
"""

from __future__ import annotations

import csv
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Optional

from backend.app.db.models import Asset, Transaction, TransactionType
from backend.app.schemas.transactions.type_metadata import charge_parent_types, charge_types, cost_basis_allowed, get_tx_type_metadata
from backend.app.services.platform.series_export import stream_rows_as_csv
from backend.app.services.transactions.promotion import TransactionPromotionMixin

#: The header of ``transactions.csv``: columns the Generic CSV plugin reads under these very names.
TRANSACTION_COLUMNS = [
    "date",
    "type",
    "quantity",
    "amount",
    "currency",
    "description",
    "tags",
    "asset_isin",
    "asset_symbol",
    "asset_name",
    "ref",
    "parent_ref",
    "link",
    "cost_basis",
    "cost_basis_currency",
    "cost_basis_mode",
]


def plain_number(value: Decimal) -> str:
    """``value`` with a decimal point and no exponent, without the zeros a column pads it with: ``1E-7`` is ``0.0000001``."""
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def _one_line_ending(text: Optional[str]) -> Optional[str]:
    """``text`` with ``\\n`` line endings, the one form the plugin reads back as written."""
    return text.replace("\r\n", "\n").replace("\r", "\n") if text else text


@dataclass(frozen=True)
class _AssetCells:
    """The three identifying cells of an asset, the same on each of its rows."""

    isin: Optional[str]
    symbol: Optional[str]
    name: str


def _asset_cells(assets: Iterable[Asset]) -> dict[int, _AssetCells]:
    """The cells of each asset of one file, such that the plugin tells any two of them apart.

    The plugin takes an asset by its ISIN, else its symbol, else its name, and two assets may share the first two: the
    first one here (in the order given) keeps the code and a later one leaves it empty, known by what follows. Codes are
    compared in capitals and names without the spaces around them, as the plugin reads them.
    """
    isins: set[str] = set()
    symbols: set[str] = set()
    names: set[str] = set()
    cells: dict[int, _AssetCells] = {}
    for asset in assets:
        isin = (asset.identifier_isin or "").strip().upper()
        symbol = (asset.identifier_ticker or "").strip().upper()
        name = (asset.display_name or "").strip()
        if isin in isins:
            isin = ""
        if symbol in symbols:
            symbol = ""
        if not name or name in names:
            name = f"{name} ({asset.id})".strip()
        isins.add(isin)
        symbols.add(symbol)
        names.add(name)
        cells[asset.id] = _AssetCells(isin=isin or None, symbol=symbol or None, name=name)
    return cells


def _fx_links(transactions: Sequence[Transaction]) -> dict[int, str]:
    """The ``link`` of each FX_CONVERSION leg whose other leg is in the same file and points back at it, by transaction id."""
    legs = {tx.id: tx for tx in transactions if tx.type == TransactionType.FX_CONVERSION}
    links: dict[int, str] = {}
    pairs = 0
    for tx in transactions:
        partner = legs.get(tx.related_transaction_id)
        if tx.id not in legs or tx.id in links or partner is None or partner is tx or partner.related_transaction_id != tx.id:
            continue
        pairs += 1
        links[tx.id] = links[partner.id] = f"fx-{pairs}"
    return links


def _operation_refs(transactions: Sequence[Transaction]) -> dict[int, str]:
    """The ``ref`` of each operation of the file that a charge of the file is linked to, by transaction id."""
    parents = {tx.id for tx in transactions if tx.type in charge_parent_types()}
    refs: dict[int, str] = {}
    for tx in transactions:
        if tx.type in charge_types() and tx.parent_transaction_id in parents and tx.parent_transaction_id not in refs:
            refs[tx.parent_transaction_id] = f"op-{len(refs) + 1}"
    return refs


def _written_type(tx: Transaction, fx_links: Mapping[int, str]) -> TransactionType:
    """The type ``tx`` has in the file: its own, or the single one of its side when its pair does not fit in one file."""
    halves = TransactionPromotionMixin.SPLIT_TYPE_MAP.get(tx.type)
    if halves is None or tx.id in fx_links:
        return tx.type
    giving, receiving = halves
    gives = tx.quantity < 0 or tx.amount < 0
    return giving if gives else receiving


def _transaction_row(tx: Transaction, assets: Mapping[int, _AssetCells], fx_links: Mapping[int, str], refs: Mapping[int, str]) -> dict[str, Any]:
    """The cells of ``tx``; a value the database cannot read as a number (it reads ``None``) is an empty cell."""
    written = _written_type(tx, fx_links)
    metadata = get_tx_type_metadata(written)
    quantity = tx.quantity if tx.quantity is not None else Decimal("0")
    row: dict[str, Any] = {
        "date": tx.date,
        "type": written.value,
        "description": _one_line_ending(tx.description),
        "tags": "|".join(tag.strip() for tag in _one_line_ending(tx.tags or "").split(",") if tag.strip()),
        "ref": refs.get(tx.id),
        "parent_ref": refs.get(tx.parent_transaction_id) if tx.type in charge_types() else None,
        "link": fx_links.get(tx.id),
    }
    if quantity:
        row["quantity"] = plain_number(quantity)
    # An amount of 0 in a currency is a cash movement of nothing (a free BUY), which a type with cash must state.
    if tx.amount or (tx.amount is not None and tx.currency and metadata is not None and metadata.cash_mode != "forbidden"):
        row |= {"amount": plain_number(tx.amount), "currency": tx.currency}
    asset = assets.get(tx.asset_id) if tx.asset_id is not None else None
    if asset is not None and not (metadata is not None and metadata.asset_mode == "forbidden"):
        row |= {"asset_isin": asset.isin, "asset_symbol": asset.symbol, "asset_name": asset.name}
    if tx.cost_basis_override is not None and cost_basis_allowed(written, quantity):
        row |= {"cost_basis": plain_number(tx.cost_basis_override), "cost_basis_currency": tx.cost_basis_currency, "cost_basis_mode": "manual"}
    return row


def transaction_csv(transactions: Sequence[Transaction], assets: Mapping[int, Asset]) -> Iterator[str]:
    """The ``transactions.csv`` of one broker: the header, then one line per transaction, in the order given.

    ``assets`` holds, by id, at least the assets of the transactions. Every cell is quoted: the plugin guesses the
    delimiter on the first lines, and a description full of commas must not pass for it. Texts a spreadsheet would run as
    a formula take one apostrophe (``series_export``), which the plugin takes away.
    """
    used = {tx.asset_id for tx in transactions}
    cells = _asset_cells(assets[asset_id] for asset_id in sorted(used & assets.keys()))
    fx_links = _fx_links(transactions)
    refs = _operation_refs(transactions)
    return stream_rows_as_csv(TRANSACTION_COLUMNS, (_transaction_row(tx, cells, fx_links, refs) for tx in transactions), quoting=csv.QUOTE_ALL)
