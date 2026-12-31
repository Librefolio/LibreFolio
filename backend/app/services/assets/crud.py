"""Asset CRUD: ``AssetCRUDService``, the one entry point of the asset create, list, patch, delete and merge.

The create and the delete live here; the list, the patch and the merge are mixins beside it (``crud_list.py``,
``crud_patch.py``, ``crud_merge.py``), and the profile and enricher bindings a create or a patch writes are in
``crud_profile.py``. Import the service from here.
"""

from __future__ import annotations

from typing import List, Optional

import structlog
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import (
    Asset,
    AssetType,
    Transaction,
)
from backend.app.schemas.assets.assets import (
    FAAssetCreateItem,
    FAAssetCreateResult,
    FAAssetDeleteResult,
    FABulkAssetCreateResponse,
    FABulkAssetDeleteResponse,
)
from backend.app.services.assets.crud_list import AssetListMixin
from backend.app.services.assets.crud_merge import AssetMergeMixin
from backend.app.services.assets.crud_patch import AssetPatchMixin
from backend.app.services.assets.crud_profile import _create_profile_writes, _write_created_profile
from backend.app.services.assets.profile.store import profile_today

logger = structlog.get_logger(__name__)


class AssetCRUDService(AssetListMixin, AssetPatchMixin, AssetMergeMixin):
    """Service for asset CRUD operations."""

    @staticmethod
    async def create_assets_bulk(assets: List[FAAssetCreateItem], session: AsyncSession, user_id: Optional[int] = None) -> FABulkAssetCreateResponse:
        """
        Create multiple assets in bulk (partial success allowed).

        Args:
            assets: List of assets to create
            session: Database session
            user_id: The author of the request: the ``profile`` values of an item are written in this user's name
                (plan 68, B3)

        Returns:
            FABulkAssetCreateResponse with per-item results
        """
        results: list[FAAssetCreateResult] = []
        today = await profile_today(session) if any(item.profile or item.profile_since for item in assets) else None

        for item in assets:
            try:
                # Check if display_name already exists (UNIQUE constraint)
                stmt = select(Asset).where(Asset.display_name == item.display_name)
                existing = await session.execute(stmt)
                if existing.scalar_one_or_none():
                    results.append(
                        FAAssetCreateResult(
                            asset_id=None,
                            success=False,
                            message=f"Asset with display_name '{item.display_name}' already exists",
                            display_name=item.display_name,
                        )
                    )
                    continue

                # Create asset record
                asset = Asset(
                    display_name=item.display_name,
                    currency=item.currency,
                    asset_type=item.asset_type or AssetType.OTHER,
                    icon_url=item.icon_url,
                    quote_base_quantity=item.quote_base_quantity,
                    active=item.active,
                    is_benchmark=item.is_benchmark,
                    user_url=item.user_url,
                    # Identifier fields
                    identifier_isin=item.identifier_isin,
                    identifier_ticker=item.identifier_ticker,
                    identifier_cusip=item.identifier_cusip,
                    identifier_sedol=item.identifier_sedol,
                    identifier_figi=item.identifier_figi,
                    identifier_uuid=item.identifier_uuid,
                    identifier_other=item.identifier_other,
                )

                # The profile, checked first: a refused value never leaves an asset half written
                profile_writes = await _create_profile_writes(item, user_id, today)

                session.add(asset)
                await session.flush()  # Get ID without committing
                await _write_created_profile(session, asset.id, profile_writes, item, today)

                results.append(
                    FAAssetCreateResult(
                        asset_id=asset.id,
                        success=True,
                        message="Asset created successfully",
                        display_name=item.display_name,
                    )
                )

                logger.info(f"Asset created: id={asset.id}, display_name={item.display_name}")

            except Exception as e:
                logger.exception(f"Error creating asset {item.display_name}: {e}")
                results.append(
                    FAAssetCreateResult(
                        asset_id=None,
                        success=False,
                        message=f"Error: {e!s}",
                        display_name=item.display_name,
                    )
                )

        # Commit all successful creates
        try:
            await session.commit()
        except Exception as e:
            logger.exception(f"Error committing asset creation: {e}")
            await session.rollback()
            # Mark all as failed
            for result in results:
                if result.success:
                    result.success = False
                    result.message = f"Transaction failed: {e!s}"
                    result.asset_id = None

        success_count = sum(1 for r in results if r.success)
        return FABulkAssetCreateResponse(results=results, success_count=success_count, errors=[])

    @staticmethod
    async def delete_assets_bulk(asset_ids: List[int], session: AsyncSession) -> FABulkAssetDeleteResponse:
        """
        Delete multiple assets (partial success allowed).

        Blocks deletion if asset has transactions (FK constraint).
        CASCADE deletes provider_assignments and price_history.

        Args:
            asset_ids: List of asset IDs to delete
            session: Database session

        Returns:
            FABulkAssetDeleteResponse with per-item results
        """
        unique_ids = list(dict.fromkeys(asset_ids))
        asset_rows = await session.execute(select(Asset).where(Asset.id.in_(unique_ids)))
        assets_by_id = {asset.id: asset for asset in asset_rows.scalars().all()}
        count_rows = await session.execute(select(Transaction.asset_id, func.count(Transaction.id)).where(Transaction.asset_id.in_(unique_ids)).group_by(Transaction.asset_id))
        transaction_counts = dict(count_rows.all())

        # SQLite defers BEGIN across reads; without a write, releasing the first
        # SAVEPOINT commits it and a later outer rollback cannot undo the delete.
        await session.execute(update(Asset).where(Asset.id.in_([])).values(active=Asset.active))

        results: list[FAAssetDeleteResult] = []
        prior_results: dict[int, FAAssetDeleteResult] = {}
        for asset_id in asset_ids:
            prior = prior_results.get(asset_id)
            if prior is not None and not prior.success:
                results.append(prior.model_copy(deep=True))
                continue
            asset = assets_by_id.get(asset_id) if prior is None else None
            if asset is None:
                item_result = FAAssetDeleteResult(
                    asset_id=asset_id,
                    success=False,
                    deleted_count=0,
                    display_name=None,
                    error_code="NOT_FOUND",
                    message=f"Asset with ID {asset_id} not found",
                )
                results.append(item_result)
                prior_results[asset_id] = item_result
                continue

            asset_name = asset.display_name
            transaction_count = transaction_counts.get(asset_id, 0)
            if transaction_count:
                item_result = FAAssetDeleteResult(
                    asset_id=asset_id,
                    success=False,
                    deleted_count=0,
                    display_name=asset_name,
                    error_code="HAS_TRANSACTIONS",
                    transaction_count=transaction_count,
                    message=f"Cannot delete asset {asset_id}: has {transaction_count} existing transactions",
                )
                results.append(item_result)
                prior_results[asset_id] = item_result
                continue

            try:
                async with session.begin_nested():
                    await session.delete(asset)
                    await session.flush()

                item_result = FAAssetDeleteResult(
                    asset_id=asset_id,
                    success=True,
                    deleted_count=1,
                    display_name=asset_name,
                    message="Asset deleted successfully",
                )
                results.append(item_result)
                prior_results[asset_id] = item_result

                logger.info(f"Asset deleted: id={asset_id}")

            except IntegrityError as e:
                race_count = await session.scalar(select(func.count(Transaction.id)).where(Transaction.asset_id == asset_id))
                transaction_count = int(race_count or 0)
                blocked = transaction_count > 0
                item_result = FAAssetDeleteResult(
                    asset_id=asset_id,
                    success=False,
                    deleted_count=0,
                    display_name=asset_name,
                    error_code="HAS_TRANSACTIONS" if blocked else None,
                    transaction_count=transaction_count or None,
                    message=(f"Cannot delete asset {asset_id}: has {transaction_count} existing transactions" if blocked else f"Error deleting asset {asset_id}: {e}"),
                )
                results.append(item_result)
                prior_results[asset_id] = item_result
                logger.warning("Asset deletion blocked by integrity constraint", asset_id=asset_id, error=str(e))
            except Exception as e:
                item_result = FAAssetDeleteResult(
                    asset_id=asset_id,
                    success=False,
                    deleted_count=0,
                    display_name=asset_name,
                    message=f"Error deleting asset {asset_id}: {e}",
                )
                results.append(item_result)
                prior_results[asset_id] = item_result
                logger.exception(f"Error deleting asset {asset_id}: {e}")

        try:
            await session.commit()
        except Exception as e:
            logger.exception(f"Error committing asset deletion: {e}")
            await session.rollback()
            raise

        success_count = sum(1 for r in results if r.success)
        return FABulkAssetDeleteResponse(
            results=results,
            success_count=success_count,
            errors=[],  # Operation-level errors (none for now)
        )
