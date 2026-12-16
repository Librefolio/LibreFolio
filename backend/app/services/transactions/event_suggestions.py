"""Asset events a transaction can link to, for ``TransactionService``."""

from __future__ import annotations

from collections import defaultdict
from datetime import date as date_type
from decimal import Decimal
from typing import List, Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Asset, AssetEvent, AssetEventType, BrokerUserAccess, Transaction, TransactionType, UserRole
from backend.app.schemas.transactions.event_suggest import (
    TXEventReconciliationItem,
    TXEventSuggestCandidate,
    TXEventSuggestRequestItem,
    TXEventSuggestResultItem,
    TXEventValueBasisItem,
    TXEventValueBasisRequestItem,
)
from backend.app.schemas.transactions.type_metadata import event_compatible, event_compatible_types
from backend.app.services.financial_math.holding_window import quantity_at_start_of, quantity_moves
from backend.app.services.financial_math.splits import split_linked_ids
from backend.app.services.financial_math.valuation import normalize_quote_base_quantity


class TransactionEventSuggestionsMixin:
    """The asset events a transaction can link to, near its date (used by ``GET /transactions/event-reconciliation``).

    Mixed into ``TransactionService`` (``transaction_service.py``), which provides ``session``.
    """

    session: AsyncSession

    # =========================================================================
    # EVENTS SUGGEST (Block C.2)
    # =========================================================================

    async def suggest_events_bulk(self, requests: List[TXEventSuggestRequestItem]) -> List[TXEventSuggestResultItem]:
        """
        For each (asset_id, date, type), return candidate AssetEvent rows
        whose type maps to the tx.type and whose date is the same day.

        Mapping (TransactionType → AssetEventType):
        - DIVIDEND  → {DIVIDEND}
        - INTEREST  → {INTEREST}
        - ADJUSTMENT → {PRICE_ADJUSTMENT, SPLIT}
        Any other tx.type → skipped_reason="type_not_event_compatible".

        No side effects. The caller is responsible for auth.
        """
        type_map = {
            TransactionType.DIVIDEND: {AssetEventType.DIVIDEND},
            TransactionType.INTEREST: {AssetEventType.INTEREST},
            TransactionType.ADJUSTMENT: {AssetEventType.PRICE_ADJUSTMENT, AssetEventType.SPLIT},
        }

        results: List[TXEventSuggestResultItem] = []
        for req in requests:
            if not event_compatible(req.type):
                results.append(
                    TXEventSuggestResultItem(
                        asset_id=req.asset_id,
                        date=req.date,
                        type=req.type,
                        candidates=[],
                        skipped_reason="type_not_event_compatible",
                    )
                )
                continue

            event_types = type_map.get(req.type, set())
            stmt = select(AssetEvent).where(AssetEvent.asset_id == req.asset_id).where(AssetEvent.type.in_(event_types)).where(AssetEvent.date == req.date)
            rows = (await self.session.execute(stmt)).scalars().all()

            candidates = [
                TXEventSuggestCandidate(
                    id=ev.id,
                    asset_id=ev.asset_id,
                    date=ev.date,
                    type=str(ev.type),
                    value=ev.value,
                    currency=ev.currency,
                    is_auto=ev.provider_assignment_id is not None,
                    distance_days=abs((ev.date - req.date).days),
                )
                for ev in rows
            ]
            candidates.sort(key=lambda c: c.distance_days)

            results.append(
                TXEventSuggestResultItem(
                    asset_id=req.asset_id,
                    date=req.date,
                    type=req.type,
                    candidates=candidates,
                    skipped_reason=None,
                )
            )

        return results

    # =========================================================================
    # EVENT RECONCILIATION (N68)
    # =========================================================================

    async def event_reconciliation(self, user_id: int, broker_id: Optional[int] = None, asset_id: Optional[int] = None) -> List[TXEventReconciliationItem]:
        """The transactions that could link an asset event and have none, with the events each could be linked to.

        Rows: the caller's transactions with an ``asset_id``, no ``asset_event_id`` and an event-compatible type, on the
        brokers where the caller is at least EDITOR (the ones they can link on). Newest first (date, then id).

        Candidates: ``suggest_events_bulk`` — same asset, same date, the event type that
        corresponds to the transaction type; no window of dates. ``unique`` is one candidate, ``none`` zero, ``several``
        more than one. Nothing is written and nothing is linked: the user does that, one row at a time or all the unique.
        """
        editable = select(BrokerUserAccess.broker_id).where(BrokerUserAccess.user_id == user_id, BrokerUserAccess.role.in_([UserRole.EDITOR, UserRole.OWNER]))
        stmt = select(Transaction).where(
            Transaction.broker_id.in_(editable),
            Transaction.asset_id.is_not(None),
            Transaction.asset_event_id.is_(None),
            Transaction.type.in_([TransactionType(code) for code in event_compatible_types()]),
        )
        if broker_id is not None:
            stmt = stmt.where(Transaction.broker_id == broker_id)
        if asset_id is not None:
            stmt = stmt.where(Transaction.asset_id == asset_id)
        rows = (await self.session.execute(stmt.order_by(Transaction.date.desc(), Transaction.id.desc()))).scalars().all()
        if not rows:
            return []

        # One suggestion per distinct (asset, date, type): a day with several dividends of the asset asks once.
        keys = list(dict.fromkeys((tx.asset_id, tx.date, tx.type) for tx in rows))
        suggested = await self.suggest_events_bulk([TXEventSuggestRequestItem(asset_id=key[0], date=key[1], type=key[2]) for key in keys])
        candidates_by_key = {key: result.candidates for key, result in zip(keys, suggested, strict=True)}

        basis = await self._value_basis([(tx.broker_id, tx.asset_id, tx.date) for tx in rows])

        items: List[TXEventReconciliationItem] = []
        for tx in rows:
            candidates = candidates_by_key[(tx.asset_id, tx.date, tx.type)]
            status = "none" if not candidates else "unique" if len(candidates) == 1 else "several"
            items.append(
                TXEventReconciliationItem(
                    transaction_id=tx.id,
                    broker_id=tx.broker_id,
                    asset_id=tx.asset_id,
                    date=tx.date,
                    type=tx.type,
                    status=status,
                    candidates=candidates,
                    amount=tx.amount,
                    currency=tx.currency,
                    quantity=tx.quantity,
                    held_quantity=basis[(tx.broker_id, tx.asset_id, tx.date)][0],
                    quote_base_quantity=basis[(tx.broker_id, tx.asset_id, tx.date)][1],
                )
            )
        return items

    # =========================================================================
    # EVENT VALUE BASIS (PF-E1)
    # =========================================================================

    async def event_value_basis(self, user_id: int, requests: Sequence[TXEventValueBasisRequestItem]) -> List[TXEventValueBasisItem]:
        """The quantity held at the start of a day and the quote base, for each (broker, asset, day) asked, on the brokers the caller can see.

        What the transaction form needs to propose the value of a new dividend or interest event before its transaction exists
        (PF-D49): the form divides the income by ``held_quantity`` and multiplies by ``quote_base_quantity``. A request on a
        broker the caller cannot see is left out of the answer. Nothing is written.
        """
        visible = await self._get_accessible_broker_ids(user_id)
        keys = list(dict.fromkeys((item.broker_id, item.asset_id, item.date) for item in requests if item.broker_id in visible))
        basis = await self._value_basis(keys)
        return [TXEventValueBasisItem(broker_id=broker_id, asset_id=asset_id, date=day, held_quantity=basis[(broker_id, asset_id, day)][0], quote_base_quantity=basis[(broker_id, asset_id, day)][1]) for broker_id, asset_id, day in keys]

    async def _value_basis(self, keys: Sequence[tuple[int, int, date_type]]) -> dict[tuple[int, int, date_type], tuple[Decimal, int]]:
        """For each (broker, asset, day): the quantity held at that broker at the start of the day (PF-D50, the whole of it, no
        owner's share) and the asset's normalized quote base. One read of the movements of the brokers and assets involved, and one
        of the assets, whatever the number of keys."""
        if not keys:
            return {}
        broker_ids = sorted({key[0] for key in keys})
        asset_ids = sorted({key[1] for key in keys})
        rows = (await self.session.execute(select(Transaction).where(Transaction.broker_id.in_(broker_ids), Transaction.asset_id.in_(asset_ids), Transaction.quantity.is_not(None)))).scalars().all()
        split_ids = await split_linked_ids(self.session, rows)
        by_position: dict[tuple[int, int], list[Transaction]] = defaultdict(list)
        for tx in rows:
            by_position[(tx.broker_id, tx.asset_id)].append(tx)
        moves = {position: quantity_moves(txs, split_ids) for position, txs in by_position.items()}
        bases = dict((await self.session.execute(select(Asset.id, Asset.quote_base_quantity).where(Asset.id.in_(asset_ids)))).tuples().all())
        return {(broker_id, asset_id, day): (quantity_at_start_of(moves.get((broker_id, asset_id), ()), day), normalize_quote_base_quantity(bases.get(asset_id))) for broker_id, asset_id, day in keys}
