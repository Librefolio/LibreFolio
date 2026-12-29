"""BRIM duplicate detection: the extracted transactions that already stand in the database."""

from __future__ import annotations

import asyncio
import re
from collections import defaultdict
from collections.abc import Iterable, Sequence
from datetime import date as date_type
from decimal import ROUND_HALF_UP, Decimal
from itertools import batched
from typing import Dict, List, Optional

import structlog
from sqlalchemy import Row, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Transaction, TransactionType
from backend.app.schemas.brim import (
    BRIMAssetMapping,
    BRIMDuplicateLevel,
    BRIMDuplicateMatch,
    BRIMDuplicateReport,
    BRIMTXDuplicateCandidate,
    is_fake_asset_id,
)
from backend.app.schemas.transactions.transactions import TXCreateItem

logger = structlog.get_logger(__name__)


_WHITESPACE_RE = re.compile(r"\s+")

# The value an older import appended to a reward's description, « (Value: 0.12649 EUR)», before its plugin stored it as the
# REWARD's value on receipt (project 79, STK-4a). Between equivalent types it is no part of the text: a Crypto.com row wrote
# it before the transaction hash, so the old text would otherwise never contain the new one.
_REWARD_VALUE_NOTE_RE = re.compile(r"\s*\(Value:[^)]*\)")


def _description_key(description: Optional[str]) -> str:
    """
    Comparison key for a transaction description.

    Bank exports wrap and re-wrap the same text, so the identical movement can come
    back as "DT EMISS." in one file and "DTEMISS." in another. Comparing raw strings
    demotes such a pair to a *possible* duplicate and asks the user to arbitrate a
    difference that is not there. Whitespace and case carry no meaning here.
    """
    if not description:
        return ""
    return _WHITESPACE_RE.sub("", description).upper()


# A deposit or a withdrawal that a promote merged into a pair is stored as one leg of a
# CASH_TRANSFER (two brokers) or of an FX_CONVERSION (two currencies). Exported again — an
# export "since the last one" starts on the last day it covered — the same movement comes back
# as a plain DEPOSIT or WITHDRAWAL and must still be recognised.
_MERGED_LEG_TYPES = (TransactionType.CASH_TRANSFER, TransactionType.FX_CONVERSION)

# A reward in kind was imported as an ADJUSTMENT (crypto staking) or as a BUY (a free share) before its plugin learned the
# REWARD type (project 79, STK-4a). Exported again, the same reward comes back as a REWARD and must still be recognised,
# and the other way round. The level follows the usual rule: the old description holds the new one (the old rows added
# « (Value: …)»), so a re-imported reward is a likely duplicate and starts deselected; the user decides.
_EQUIVALENT_TYPES: Dict[TransactionType, tuple[TransactionType, ...]] = {
    TransactionType.REWARD: (TransactionType.ADJUSTMENT, TransactionType.BUY),
    TransactionType.ADJUSTMENT: (TransactionType.REWARD,),
    TransactionType.BUY: (TransactionType.REWARD,),
}


# The widest gap two quantities of one holding may have (the fixed tolerance before W-B51): the rule below is never looser.
QUANTITY_MATCH_BOUND = Decimal("0.0001")


def _decimal_places(value: Decimal) -> int:
    """The decimals ``value`` states, trailing zeros not counted: a stored ``0.000153000`` (a column pads its reads) states 6."""
    exponent = value.normalize().as_tuple().exponent
    return max(0, -exponent) if isinstance(exponent, int) else 0


def _same_quantity(stored: Optional[Decimal], incoming: Decimal) -> bool:
    """Whether a stored quantity and a report's are the same holding (W-B51, decision D-W51-1).

    Equal once both are rounded half-up to the decimals of the less precise one, and never further apart than
    ``QUANTITY_MATCH_BOUND``: a report that rounds (``0.00015``) still matches the value stored from another
    (``0.000153``), while two recurring crypto buys of one day (``0.00015123``, ``0.00015098``) stay two rows; ``10`` and
    ``10.4`` stay apart as before. A stored quantity that reads back unreadable (``None``, W-B74) matches nothing.
    """
    if stored is None or not stored.is_finite() or not incoming.is_finite():
        return False
    if abs(stored - incoming) > QUANTITY_MATCH_BOUND:
        return False
    unit = Decimal(1).scaleb(-min(_decimal_places(stored), _decimal_places(incoming)))
    return stored.quantize(unit, rounding=ROUND_HALF_UP) == incoming.quantize(unit, rounding=ROUND_HALF_UP)


#: How many days one query asks for: a file of ten years takes eight queries, not one per row.
_DAYS_PER_QUERY = 500


def _types_compared(tx_type: TransactionType) -> tuple[TransactionType, ...]:
    """The types under which a transaction of ``tx_type`` may already be stored."""
    merged_leg_types = _MERGED_LEG_TYPES if tx_type in (TransactionType.DEPOSIT, TransactionType.WITHDRAWAL) else ()
    return (tx_type, *merged_leg_types, *_EQUIVALENT_TYPES.get(tx_type, ()))


async def _stored_by_day(session: AsyncSession, broker_id: int, transactions: Iterable[TXCreateItem]) -> dict[date_type, list[Row]]:
    """The broker's rows on the days of ``transactions``, those of one day in the order they were saved. Values, not
    objects of the session: a thread may read them. Only the types that count: a type unknown to the app cannot be read."""
    days = sorted({tx.date for tx in transactions})
    types = sorted({stored for tx in transactions for stored in _types_compared(tx.type)})
    columns = (Transaction.id, Transaction.type, Transaction.date, Transaction.asset_id, Transaction.quantity, Transaction.amount, Transaction.currency, Transaction.description)
    by_day: dict[date_type, list[Row]] = defaultdict(list)
    for some_days in batched(days, _DAYS_PER_QUERY, strict=False):
        stmt = select(*columns).where(Transaction.broker_id == broker_id, Transaction.date.in_(some_days), Transaction.type.in_(types)).order_by(Transaction.date, Transaction.id)
        for row in await session.execute(stmt):
            by_day[row.date].append(row)
    return by_day


async def detect_tx_duplicates(
    transactions: List[TXCreateItem],
    broker_id: int,
    session,
    asset_mappings: Optional[List[BRIMAssetMapping]] = None,
) -> BRIMDuplicateReport:
    """
    Detect potential duplicate transactions in the database.

    Each parsed transaction is compared with the existing transactions with:
    - Same broker_id (scoped to broker)
    - Same type; a DEPOSIT or WITHDRAWAL also looks at the legs of CASH_TRANSFER and
      FX_CONVERSION pairs, where a promote stored the same movement; a REWARD also looks at
      ADJUSTMENT and BUY rows, where an older plugin stored the same reward, and the other way round
    - Same date
    - Same quantity, at the precision of the less precise of the two (``_same_quantity``, W-B51)
    - Same cash amount and currency (if present)
    - Same asset_id (only if asset was auto-resolved with 1 candidate)

    Match levels (ascending confidence):
    - POSSIBLE: key fields match, asset not resolved
    - POSSIBLE_WITH_ASSET: key fields match, asset auto-resolved and matches
    - LIKELY: key fields + description match, asset not resolved
    - LIKELY_WITH_ASSET: key fields + description match, asset auto-resolved

    On a merged leg the description matches when it contains the incoming one: merging a pair
    joins the descriptions of its two sides. The same holds for an equivalent type: an older import
    wrote the reward's value after its description.

    Args:
        transactions: List of parsed TXCreateItem
        broker_id: Target broker ID
        session: AsyncSession for database queries
        asset_mappings: Optional list of BRIMAssetMapping for asset resolution

    Returns:
        BRIMDuplicateReport with categorized transactions
    """
    stored = await _stored_by_day(session, broker_id, transactions)
    return await asyncio.to_thread(_compare, transactions, stored, asset_mappings)


def _compare(  # noqa: C901 — TODO(P2-refactor): extract per-tx match evaluation from loop
    transactions: Sequence[TXCreateItem],
    stored: dict[date_type, list[Row]],
    asset_mappings: Optional[List[BRIMAssetMapping]],
) -> BRIMDuplicateReport:
    """The verdict on each transaction, by the rules of ``detect_tx_duplicates``. In a thread: a long file takes a second."""
    tx_unique_indices = []
    tx_possible_duplicates = []
    tx_likely_duplicates = []

    # Tolerance for the cash comparison (a currency's cents); quantities go through _same_quantity (W-B51)
    AMOUNT_TOLERANCE = Decimal("0.01")

    # Build fake_id -> real_asset_id mapping from asset_mappings
    # Only includes mappings where exactly 1 candidate was found (auto-resolved)
    resolved_assets: Dict[int, int] = {}
    if asset_mappings:
        for mapping in asset_mappings:
            if mapping.selected_asset_id is not None:
                resolved_assets[mapping.fake_asset_id] = mapping.selected_asset_id

    for idx, tx in enumerate(transactions):
        # Determine if this transaction has a resolved asset
        real_asset_id: Optional[int] = None
        asset_is_resolved = False

        if tx.asset_id is not None:
            if is_fake_asset_id(tx.asset_id):
                # Check if this fake ID was resolved to a real asset
                if tx.asset_id in resolved_assets:
                    real_asset_id = resolved_assets[tx.asset_id]
                    asset_is_resolved = True
            else:
                # Already a real asset ID
                real_asset_id = tx.asset_id
                asset_is_resolved = True

        types = _types_compared(tx.type)
        equivalent_types = _EQUIVALENT_TYPES.get(tx.type, ())

        matches = []
        for existing in stored.get(tx.date, ()):
            if existing.type not in types:
                continue
            # If asset is resolved, filter by asset_id for more precise matching. Rows with no
            # asset at all stay in scope: the same movement imported before a plugin learned to
            # attach its instrument sits in the DB unallocated, and excluding it would hand the
            # user that very row back as "new" on every single re-import.
            if asset_is_resolved and real_asset_id is not None and existing.asset_id not in (real_asset_id, None):
                continue
            if not _same_quantity(existing.quantity, tx.quantity):
                continue

            # Check cash match (if applicable)
            cash_match = True
            if tx.cash:
                if existing.amount is None or existing.currency is None:
                    cash_match = False
                elif existing.currency != tx.cash.code:
                    cash_match = False
                elif abs(existing.amount - tx.cash.amount) > AMOUNT_TOLERANCE:
                    cash_match = False

            if not cash_match:
                continue

            # Determine match level based on:
            # 1. Whether asset is resolved (more confident)
            # 2. Whether description matches (even more confident)
            equivalent_type = existing.type in equivalent_types
            tx_desc = _description_key(_REWARD_VALUE_NOTE_RE.sub("", tx.description or "") if equivalent_type else tx.description)
            existing_desc = _description_key(_REWARD_VALUE_NOTE_RE.sub("", existing.description or "") if equivalent_type else existing.description)
            # A merged leg or an equivalent type (a reward stored with its older type): the old description holds the new one
            merged_leg = existing.type != tx.type
            desc_matches = bool(tx_desc) and (tx_desc == existing_desc or (merged_leg and tx_desc in existing_desc))

            if asset_is_resolved and existing.asset_id is not None:
                # Asset resolved on both sides - use WITH_ASSET levels
                if desc_matches:
                    match_level = BRIMDuplicateLevel.LIKELY_WITH_ASSET
                else:
                    match_level = BRIMDuplicateLevel.POSSIBLE_WITH_ASSET
            else:
                # Asset not resolved - use base levels
                if desc_matches:
                    match_level = BRIMDuplicateLevel.LIKELY
                else:
                    match_level = BRIMDuplicateLevel.POSSIBLE

            matches.append(
                BRIMDuplicateMatch(
                    existing_tx_id=existing.id,
                    tx_type=existing.type,
                    tx_description=existing.description,
                    match_level=match_level,
                )
            )

        if not matches:
            tx_unique_indices.append(idx)
        else:
            # Categorize by highest match level found
            # Priority: LIKELY_WITH_ASSET > LIKELY > POSSIBLE_WITH_ASSET > POSSIBLE
            likely_with_asset = [m for m in matches if m.match_level == BRIMDuplicateLevel.LIKELY_WITH_ASSET]
            likely = [m for m in matches if m.match_level == BRIMDuplicateLevel.LIKELY]

            candidate = BRIMTXDuplicateCandidate(tx_row_index=idx, tx_existing_matches=matches)

            # If any LIKELY level match, put in likely_duplicates
            if likely_with_asset or likely:
                tx_likely_duplicates.append(candidate)
            else:
                tx_possible_duplicates.append(candidate)

    return BRIMDuplicateReport(
        tx_unique_indices=tx_unique_indices,
        tx_possible_duplicates=tx_possible_duplicates,
        tx_likely_duplicates=tx_likely_duplicates,
    )
