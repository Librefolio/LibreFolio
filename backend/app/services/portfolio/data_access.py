"""Data access and shared helpers of ``PortfolioService``: base currency, the engine run, brokers, transactions, assets and the data-quality lookups."""

from __future__ import annotations

import copy
import functools
from collections import defaultdict
from collections.abc import Awaitable, Callable, Mapping, Sequence
from datetime import date as date_type
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import (
    Asset,
    Broker,
    BrokerUserAccess,
    Transaction,
    TransactionType,
)
from backend.app.schemas.common import is_canonical_iso_currency
from backend.app.schemas.wac import WACMissingPairInfo
from backend.app.services.financial_math import fx_rates
from backend.app.services.financial_math.holding_window import closing_move
from backend.app.services.financial_math.portfolio.scope_reads import PortfolioReads
from backend.app.services.financial_math.portfolio.short_positions import is_open
from backend.app.services.portfolio import engine_facts


def one_set_of_reads[Method: Callable[..., Awaitable[Any]]](method: Method) -> Method:
    """A public method of ``PortfolioService`` reads each row once (EX-P7d): everything it calls shares one ``PortfolioReads``.

    A service that was given its caller's reads uses those. Otherwise the call runs on a copy of the service with reads of
    its own, which end with it: the service itself keeps nothing, so its next call sees what was written in between.
    """

    @functools.wraps(method)
    async def with_reads(self, *args, **kwargs):
        if self.reads is None:
            self = copy.copy(self)  # the copy stands for the service during this call
            self.reads = PortfolioReads(self.db)
        return await method(self, *args, **kwargs)

    return with_reads  # type: ignore[return-value]


class PortfolioDataMixin:
    """Data access and shared helpers of ``PortfolioService``: base currency, the engine run, brokers, transactions, assets and the data-quality lookups.

    Mixed into ``PortfolioService`` (``portfolio_service.py``), which provides ``db`` and ``reads``.
    """

    db: AsyncSession
    reads: PortfolioReads | None

    async def _engine_run(
        self,
        *,
        user_id: int,
        broker_ids: list[int] | None,
        date_to: date_type | None,
        target_currency: str,
        include_candles: bool = False,
        apply_ownership_share: bool = True,
    ):
        """The one engine run of the report, the Performance table, the positions chart, the «Allocazione» tab and the risk (FB-14).

        Every caller asks the same run — the replay from t=0, with the position frames and the BUY funding split — so the
        requests of one page share the engine's blob-cache key: the first builds the run, the others read it, or wait on it
        (single-flight). Each caller serializes only what its query asks.
        It takes no start of the period (EX-P2): the run is the same whatever the period starts on, so another period, or
        an AI export that reads both the period and the whole history, builds nothing more. Who needs the positions of a
        day reads them from the frames (``held_spans.positions_held_on``).
        The candles stay a flag of their own: their OHLC work is kept off the ordinary reports. ``apply_ownership_share``
        False counts every broker whole (the broker page, MF6-3): a run of its own, under its own key.
        """
        from backend.app.services.financial_math.portfolio.engine import PortfolioCalculationEngine  # noqa: PLC0415

        return await PortfolioCalculationEngine(self.db, self.reads).calculate(
            user_id=user_id,
            broker_ids=broker_ids,
            date_from=None,  # always from t=0 for correct cumulative values
            date_to=date_to,
            target_currency=target_currency,
            include_candles=include_candles,
            include_acquisition_funding=True,
            include_positions=True,
            apply_ownership_share=apply_ownership_share,
        )

    async def _closing_transactions(
        self,
        user_id: int,
        lot_txns_by_key: Mapping[tuple[int, int], Sequence[Transaction]],
        lot_moves: Mapping[tuple[int, int], Sequence],
    ) -> dict[tuple[int, int], engine_facts.PositionClosing]:
        """How each position that ever closed last closed (MF-CB), by position.

        The closing movement is ``holding_window.closing_move``'s; its type is the row's ``closed_by``. A TRANSFER names
        the broker of its paired leg (both legs carry ``related_transaction_id``) when the user can read that broker,
        whether or not the report asked for it; an orphan leg, or another user's broker, names none. A short is closed by
        what comes in: a purchase, or the arrival of a transfer, which names no broker (its units went nowhere). A reward
        that closes one has no word of its own: the type is None.
        """
        closing_txs: dict[tuple[int, int], Transaction] = {}
        for key, moves in lot_moves.items():
            move = closing_move(moves)
            if move is not None:
                closing_txs[key] = next(tx for tx in lot_txns_by_key[key] if (tx.id or 0) == move.order)
        partner_ids = {tx.related_transaction_id for tx in closing_txs.values() if tx.type == TransactionType.TRANSFER and tx.related_transaction_id is not None}
        partner_brokers: dict[int, int] = {}
        if partner_ids:
            readable = {access.broker_id for access in await self._get_user_broker_access(user_id, None)}
            rows = await self.db.execute(select(Transaction.id, Transaction.broker_id).where(Transaction.id.in_(partner_ids)))
            partner_brokers = {tx_id: broker_id for tx_id, broker_id in rows.all() if broker_id in readable}
        return {
            key: engine_facts.PositionClosing(
                closed_by=str(getattr(tx.type, "value", tx.type)) if tx.type != TransactionType.REWARD else None,
                to_broker_id=partner_brokers.get(tx.related_transaction_id) if tx.type == TransactionType.TRANSFER and tx.quantity < 0 and tx.related_transaction_id is not None else None,
                direction="LONG" if tx.quantity < 0 else "SHORT",
            )
            for key, tx in closing_txs.items()
        }

    async def _get_user_broker_access(
        self,
        user_id: int,
        broker_ids: list[int] | None = None,
    ) -> list[BrokerUserAccess]:
        """Return BrokerUserAccess rows for a user, optionally filtered by broker_ids."""
        return await (self.reads or PortfolioReads(self.db)).rights(user_id, broker_ids)

    async def _get_broker(self, broker_id: int) -> Broker | None:
        return await self.db.get(Broker, broker_id)

    async def _get_brokers_map(self, broker_ids: set[int]) -> dict[int, Broker]:
        if not broker_ids:
            return {}
        stmt = select(Broker).where(Broker.id.in_(broker_ids))
        result = await self.db.execute(stmt)
        return {broker.id: broker for broker in result.scalars().all()}

    async def _get_transactions(
        self,
        broker_id: int,
        tx_types: set[TransactionType] | None = None,
        date_from: date_type | None = None,
        date_to: date_type | None = None,
    ) -> list[Transaction]:
        """The broker's movements by date then id, of the given types and period when asked."""
        rows = await (self.reads or PortfolioReads(self.db)).movements({broker_id})
        return [tx for tx in rows if (not tx_types or tx.type in tx_types) and (not date_from or tx.date >= date_from) and (not date_to or tx.date <= date_to)]

    async def _get_asset(self, asset_id: int) -> Asset | None:
        return await self.db.get(Asset, asset_id)

    async def _get_assets_map(self, asset_ids: set[int]) -> dict[int, Asset]:
        if not asset_ids:
            return {}
        stmt = select(Asset).where(Asset.id.in_(asset_ids))
        result = await self.db.execute(stmt)
        return {asset.id: asset for asset in result.scalars().all()}

    async def _missing_cost_basis_assets(self, engine_result: Any) -> list[tuple[int, str]]:
        """(asset_id, name) of the assets with an acquisition of unknown cost in the engine's replay."""
        asset_ids = sorted({asset_id for (asset_id, _broker_id), average_cost in getattr(engine_result, "average_costs", {}).items() if average_cost.unknown_cost_movement_ids})
        if not asset_ids:
            return []
        assets = await self._get_assets_map(set(asset_ids))
        return [(asset_id, assets[asset_id].display_name if asset_id in assets else f"Asset {asset_id}") for asset_id in asset_ids]

    async def _invalid_split_assets(self, engine_result: Any) -> list[tuple[int, str]]:
        """(asset_id, name) of the assets with a SPLIT event whose stored ratio the engine counted as missing (MF-D4)."""
        asset_ids = sorted({event.asset_id for event in getattr(engine_result, "invalid_split_events", [])})
        if not asset_ids:
            return []
        assets = await self._get_assets_map(set(asset_ids))
        return [(asset_id, assets[asset_id].display_name if asset_id in assets else f"Asset {asset_id}") for asset_id in asset_ids]

    async def _held_asset_quote_facts(self, engine_result: Any) -> list[engine_facts.HeldAssetQuoteFacts]:
        """The assets held at the end of the period (a position past the dust threshold, owned or sold short), each with its stored
        currency, read in one query: what the data-quality report's asset quote check needs (E-19b's NON_ISO_CURRENCY)."""
        asset_ids = sorted({ps.asset_id for ps in engine_result.position_states_end if is_open(ps.quantity)})
        if not asset_ids:
            return []
        assets = (await self.db.execute(select(Asset).where(Asset.id.in_(asset_ids)).order_by(Asset.id))).scalars().all()
        return [engine_facts.HeldAssetQuoteFacts(asset_id=asset.id, name=asset.display_name, currency=asset.currency) for asset in assets]

    @staticmethod
    def _non_iso_currency_assets(facts: Sequence[engine_facts.HeldAssetQuoteFacts]) -> list[tuple[int, str, str]]:
        """(asset_id, name, stored currency) of the held assets whose currency is not an ISO 4217 code as stored (E-19b):
        ``978``, ``EURO`` or ``eur``, which an earlier version saved as written."""
        return [(fact.asset_id, fact.name, fact.currency) for fact in facts if not is_canonical_iso_currency(fact.currency)]

    @staticmethod
    def _merge_missing_pairs(items: list[WACMissingPairInfo]) -> list[WACMissingPairInfo]:
        merged: dict[str, set[date_type]] = defaultdict(set)
        spans: dict[str, list[tuple[date_type, date_type]]] = defaultdict(list)
        for item in items:
            merged[item.pair].update(item.dates)
            spans[item.pair].extend((span.start, span.end) for span in item.ranges)
        return fx_rates.missing_pair_infos(merged, spans)

    async def _get_configured_fx_pair_sets(self) -> tuple[set[str], set[str]]:
        from backend.app.services.financial_math.portfolio.data_quality import load_configured_fx_pair_sets  # noqa: PLC0415 — same lazy engine import as the methods below

        return await load_configured_fx_pair_sets(self.db)
