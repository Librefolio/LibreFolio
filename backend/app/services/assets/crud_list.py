"""The asset list: ``list_assets`` and its filters.

A mixin of :class:`~backend.app.services.assets.crud.AssetCRUDService` (lane K8 of 1.5 cut it out of ``crud.py``,
bodies unchanged).
"""

from __future__ import annotations

from typing import List

from sqlalchemy import String, and_, cast, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import (
    Asset,
    AssetProviderAssignment,
    BrokerUserAccess,
    Transaction,
    UserRole,
)
from backend.app.schemas.assets.assets import (
    FAAinfoFiltersRequest,
    FAinfoResponse,
)
from backend.app.services.assets.base import AssetSourceProvider
from backend.app.services.financial_math.ledger_totals import position_quantities
from backend.app.services.platform.data_quality_thresholds import QUANTITY_DUST_THRESHOLD


class AssetListMixin:
    """The asset list (``list_assets``)."""

    @staticmethod
    async def list_assets(filters: FAAinfoFiltersRequest, session: AsyncSession, user_id: int | None = None) -> List[FAinfoResponse]:  # noqa: C901 — flat filter-chain query builder
        """
        List assets with optional filters - enhanced for BRIM asset matching.

        Supports filtering by:
        - currency, asset_type, active (existing)
        - search: partial match in display_name
        - Exact match on identifier columns: isin, ticker, cusip, sedol, figi, uuid
        - identifier_other: partial match (LIKE)
        - identifier_contains: partial match across ALL identifier columns

        Args:
            filters: Query filters (see FAAinfoFiltersRequest)
            session: Database session

        Returns:
            List of assets matching filters, with identifier info
        """
        # Build base query with LEFT JOIN to get provider assignment data
        stmt = select(
            Asset,
            AssetProviderAssignment.id.label("provider_id"),
            AssetProviderAssignment.provider_code.label("provider_code_col"),
            AssetProviderAssignment.identifier.label("provider_identifier"),
            AssetProviderAssignment.identifier_type.label("provider_identifier_type"),
        ).outerjoin(AssetProviderAssignment, Asset.id == AssetProviderAssignment.asset_id)

        # Apply filters
        conditions = []

        if filters.currency:
            conditions.append(Asset.currency == filters.currency)

        if filters.asset_type:
            conditions.append(Asset.asset_type == filters.asset_type)

        # Tri-state active filter: None = no filter, True/False = exact match
        if filters.active is not None:
            conditions.append(Asset.active == filters.active)

        # Tri-state benchmark filter: None = no filter, True/False = exact match
        if filters.is_benchmark is not None:
            conditions.append(Asset.is_benchmark == filters.is_benchmark)

        if filters.search:
            search_pattern = f"%{filters.search}%"
            conditions.append(Asset.display_name.ilike(search_pattern))

        # Exact match on identifier columns (one per IdentifierType)
        if filters.isin:
            conditions.append(Asset.identifier_isin == filters.isin.upper())

        if filters.ticker:
            conditions.append(Asset.identifier_ticker == filters.ticker.upper())

        if filters.cusip:
            conditions.append(Asset.identifier_cusip == filters.cusip.upper())

        if filters.sedol:
            conditions.append(Asset.identifier_sedol == filters.sedol.upper())

        if filters.figi:
            conditions.append(Asset.identifier_figi == filters.figi.upper())

        if filters.uuid:
            conditions.append(Asset.identifier_uuid == filters.uuid)

        # identifier_other is a JSON list of soft identifiers: cast the column to text
        # and substring-match, so any element of the list can match.
        # NOTE: SQLite LIKE is case-insensitive for ASCII; on Postgres switch to .ilike().
        if filters.identifier_other:
            conditions.append(cast(Asset.identifier_other, String).like(f"%{filters.identifier_other}%"))

        # Partial identifier match (across all identifier columns)
        if filters.identifier_contains:
            pattern = f"%{filters.identifier_contains}%"
            conditions.append(
                or_(
                    Asset.identifier_isin.ilike(pattern),
                    Asset.identifier_ticker.ilike(pattern),
                    Asset.identifier_cusip.ilike(pattern),
                    Asset.identifier_sedol.ilike(pattern),
                    Asset.identifier_figi.ilike(pattern),
                    Asset.identifier_uuid.ilike(pattern),
                    cast(Asset.identifier_other, String).like(pattern),
                )
            )

        if conditions:
            stmt = stmt.where(and_(*conditions))

        # Order by display_name
        stmt = stmt.order_by(Asset.display_name.asc())

        # Execute query
        result = await session.execute(stmt)
        rows = result.all()

        # F15 usage counters: per-asset transaction totals (global), "own" totals
        # (brokers the current user OWNs with a positive share; a NULL share is
        # the legacy unset value and counts as full ownership), and "visible"
        # totals (every broker the user has access to, Seg.2).
        tx_total_by_asset: dict[int, int] = {}
        tx_own_by_asset: dict[int, int] = {}
        tx_visible_by_asset: dict[int, int] = {}
        if rows:
            total_stmt = select(Transaction.asset_id, func.count()).group_by(Transaction.asset_id)
            tx_total_by_asset = {asset_id: count for asset_id, count in (await session.execute(total_stmt)).all() if asset_id is not None}
        if rows and user_id is not None:
            own_brokers_sq = (
                select(BrokerUserAccess.broker_id)
                .where(
                    BrokerUserAccess.user_id == user_id,
                    BrokerUserAccess.role == UserRole.OWNER,
                    or_(BrokerUserAccess.share_percentage.is_(None), BrokerUserAccess.share_percentage > 0),
                )
                .scalar_subquery()
            )
            own_stmt = select(Transaction.asset_id, func.count()).where(Transaction.broker_id.in_(own_brokers_sq)).group_by(Transaction.asset_id)
            tx_own_by_asset = {asset_id: count for asset_id, count in (await session.execute(own_stmt)).all() if asset_id is not None}
            # The transactions the user can see: every broker with an access row, as the transaction list reads them (Seg.2).
            visible_brokers_sq = select(BrokerUserAccess.broker_id).where(BrokerUserAccess.user_id == user_id).scalar_subquery()
            visible_stmt = select(Transaction.asset_id, func.count()).where(Transaction.broker_id.in_(visible_brokers_sq)).group_by(Transaction.asset_id)
            tx_visible_by_asset = {asset_id: count for asset_id, count in (await session.execute(visible_stmt)).all() if asset_id is not None}

        # Open positions now: the signed quantities summed per broker and asset, the same reading
        # as the broker balances, through the portfolio's dust threshold, so a position closed but
        # for a redemption residue is not "held".
        held_own: set[int] = set()
        held_others: set[int] = set()
        if rows:
            own_broker_ids: set[int] = set()
            if user_id is not None:
                own_brokers_stmt = select(BrokerUserAccess.broker_id).where(
                    BrokerUserAccess.user_id == user_id,
                    BrokerUserAccess.role == UserRole.OWNER,
                    or_(BrokerUserAccess.share_percentage.is_(None), BrokerUserAccess.share_percentage > 0),
                )
                own_broker_ids = set((await session.execute(own_brokers_stmt)).scalars().all())
            # Summed by the layer, exactly (C-97), never with an SQL SUM of the stored doubles.
            holdings_stmt = select(Transaction.broker_id, Transaction.asset_id, Transaction.quantity).where(Transaction.asset_id.is_not(None))
            for broker_id, quantities in position_quantities((await session.execute(holdings_stmt)).all()).items():
                for asset_id, quantity in quantities.items():
                    if quantity > QUANTITY_DUST_THRESHOLD:
                        (held_own if broker_id in own_broker_ids else held_others).add(asset_id)

        # Build response with identifier info
        assets = []
        for row in rows:
            asset = row[0]  # Asset object
            _provider_id = row[1]  # provider_id from join (unused, kept for positional access)
            provider_code = row[2]  # provider_code from join
            provider_identifier = row[3]  # identifier from provider assignment
            provider_identifier_type = row[4]  # identifier_type from provider assignment

            assets.append(
                FAinfoResponse(
                    id=asset.id,
                    display_name=asset.display_name,
                    currency=asset.currency,
                    icon_url=asset.icon_url,
                    asset_type=asset.asset_type,
                    quote_base_quantity=asset.quote_base_quantity,
                    active=asset.active,
                    is_benchmark=asset.is_benchmark,
                    user_url=asset.user_url,
                    provider_code=provider_code,
                    tx_count=tx_total_by_asset.get(asset.id, 0),
                    tx_count_own=tx_own_by_asset.get(asset.id, 0),
                    tx_count_visible=tx_visible_by_asset.get(asset.id, 0),
                    held_by_me=asset.id in held_own,
                    held_by_others=asset.id in held_others,
                    # Identifier columns from Asset
                    identifier_isin=asset.identifier_isin,
                    identifier_ticker=asset.identifier_ticker,
                    identifier_cusip=asset.identifier_cusip,
                    identifier_sedol=asset.identifier_sedol,
                    identifier_figi=asset.identifier_figi,
                    identifier_uuid=asset.identifier_uuid,
                    identifier_other=asset.identifier_other,
                    # Legacy fields from provider assignment
                    identifier=provider_identifier,
                    identifier_type=(AssetSourceProvider.map_input_type_to_identifier_type(provider_identifier_type) if provider_identifier_type else None),
                )
            )

        return assets
