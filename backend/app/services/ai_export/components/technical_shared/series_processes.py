"""The prices and indicators of the held assets: in the server, or shared out among processes when they are many.

For many assets the export reads what they need, gives the database back, and shares the calculation out
(``platform/calculation_pool.py``). The answers are the same, in the same order.
"""

from __future__ import annotations

import asyncio
import math
import pickle
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config import platform as platform_config
from backend.app.schemas.prices import FAPriceQueryItem, FAPriceQueryResult
from backend.app.services.ai_export.components.payloads.portfolio_broker import default_transaction_asset_ids_loader
from backend.app.services.ai_export.components.resources import PriceResultsResource
from backend.app.services.ai_export.components.types import ResourceKey
from backend.app.services.ai_export.dependencies import BuildContext, ResourceLoadError
from backend.app.services.assets.asset_series import AssetSeriesTask
from backend.app.services.assets.manager import AssetSourceManager
from backend.app.services.platform import calculation_pool

#: What each process runs. Importing its module loads the indicators, so it is named here, never imported.
SERIES_JOB = "backend.app.services.assets.asset_series_job:compute"
#: With fewer assets, starting a process costs more than it gives back.
MIN_ASSETS = 5
#: One helper for so many assets, within these limits: a fifth one gains nothing.
ASSETS_PER_HELPER = 5
MIN_HELPERS, MAX_HELPERS = 2, 4


def processes_for(assets: int) -> int:
    """The most processes that compute so many assets, the server included; the pool uses fewer when the machine is short
    of CPUs or memory. 1 is the server alone."""
    allowed = platform_config.ai_export_processes()
    if assets < MIN_ASSETS or allowed == 1 or not calculation_pool.can_share_out():
        return 1
    processes = 1 + min(MAX_HELPERS, max(MIN_HELPERS, math.ceil(assets / ASSETS_PER_HELPER)))
    return processes if allowed is None else min(processes, allowed)


async def get_the_processes_ready(context: BuildContext) -> asyncio.Task[None] | None:
    """Start them now, before the report says which assets are held: the two take about as long. None when it is certain
    that they will not be needed, because the brokers have moved too few assets.

    That count only decides whether to start: which assets are computed, and by how many processes, comes from the report."""
    scope = context.scope
    assert scope is not None

    async def _moved(session: AsyncSession) -> int:
        return len(await default_transaction_asset_ids_loader(session, scope.broker_scope, scope.period_end))

    processes = processes_for(await context.db_resource(ResourceKey("held_series.assets_moved", int), _moved))
    return asyncio.create_task(calculation_pool.get_ready(SERIES_JOB, max_processes=processes)) if processes > 1 else None


@dataclass(slots=True)
class _Read:
    """What the database gave: the tasks to share out, or the results already, when an item needed more than its own rows."""

    tasks: list[AssetSeriesTask]
    results: list[FAPriceQueryResult] | None = None


async def _read_once(context: BuildContext, key: ResourceKey[PriceResultsResource], items: list[FAPriceQueryItem]) -> _Read:
    async def _read(session: AsyncSession) -> _Read:
        tasks = await AssetSourceManager.read_series_tasks(items, session)
        return _Read(tasks) if tasks is not None else _Read([], await AssetSourceManager.get_prices_bulk(items, session))

    try:
        return await context.db_resource(ResourceKey(f"{key.name}.read", _Read), _read)
    except ResourceLoadError as error:
        cause = error.cause
    # Out of the block, where Python would give the cause its own wrapper as a cause, and hide what it really came from
    raise cause


async def read_what_is_shared_out(context: BuildContext, key: ResourceKey[PriceResultsResource], items: list[FAPriceQueryItem]) -> bool:
    """Read now what ``load_price_results`` gives to other processes, and say whether it will: when it does, it does not
    need the database any more."""
    if processes_for(len(items)) == 1:
        return False
    await _read_once(context, key, items)
    return True


async def load_price_results(context: BuildContext, key: ResourceKey[PriceResultsResource], items: list[FAPriceQueryItem]) -> PriceResultsResource:
    """The results of ``items``, once for this request, under ``key``."""
    processes = processes_for(len(items))

    async def _in_the_server(session: AsyncSession) -> PriceResultsResource:
        return PriceResultsResource.from_results(await AssetSourceManager.get_prices_bulk(items, session) if items else [])

    async def _shared_out() -> PriceResultsResource:
        read = await _read_once(context, key, items)
        if read.results is not None:
            return PriceResultsResource.from_results(read.results)

        def _pack() -> list[bytes]:
            packed = [pickle.dumps(task, pickle.HIGHEST_PROTOCOL) for task in read.tasks]
            read.tasks.clear()  # the request keeps what it reads until its end, and these rows are not read again
            return packed

        answers = await calculation_pool.run_tasks(SERIES_JOB, await asyncio.to_thread(_pack), max_processes=processes)
        return PriceResultsResource.from_results(answers)

    if processes == 1:
        return await context.db_resource(key, _in_the_server)
    return await context.resource(key, _shared_out)
