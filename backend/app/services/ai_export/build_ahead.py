"""While other processes compute the held assets' indicators, the server builds the sections that do not wait for them.

```
server     report ── rows ──┬── the sections that do not wait ──┬── the composition
processes  start ───────────┴── the indicators of each asset ───┘
```

The composition runs inside ``sections_built_ahead``: it asks for the sections in the order of the text, as it always does,
and finds most of them ready. So the text, and the section an error names, are those of an export built in one row.

- Where the export may use no other process, nothing is built ahead: the sections are built as the text asks for them.
  Where it may, but the memory for one is not free, they are built ahead all the same while the server computes.
- What is built ahead stops at the first section the export cannot do without that fails, as the composition would.
- An optional dataset is left to the composition, which may skip it.
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager

from backend.app.logging_config import get_logger
from backend.app.services.ai_export.components.technical_shared.asset_universe import load_held_series, read_held_series
from backend.app.services.ai_export.components.technical_shared.series_processes import MIN_ASSETS, get_the_processes_ready, processes_for
from backend.app.services.ai_export.components.types import DetailLevel
from backend.app.services.ai_export.datasets.spec import DatasetSpec
from backend.app.services.ai_export.dependencies import BuildContext
from backend.app.utils.runtime.errors import root_cause, shown_error

logger = get_logger(__name__)


def _others_may_compute(context: BuildContext, datasets: Sequence[DatasetSpec], detail_level: DetailLevel) -> bool:
    if processes_for(MIN_ASSETS) == 1 or any(detail_level not in dataset.supported_detail_levels for dataset in datasets):
        return False
    return any(context.registry.waits_for_held_series(component_id) for dataset in datasets for component_id in dataset.section_order)


async def _start_the_processes(context: BuildContext) -> list[asyncio.Task[None]]:
    """A head start and no more: when it fails, the series start their processes themselves."""
    try:
        start = await get_the_processes_ready(context)
    except Exception as exc:  # noqa: BLE001 — no section reads what it reads, so nobody else would say it
        logger.warning("AI export could not start its processes early", error_type=type(root_cause(exc)).__name__, exc_info=shown_error(exc))
        return []
    return [start] if start is not None else []


async def _build_the_others(context: BuildContext, datasets: Sequence[DatasetSpec]) -> None:
    for dataset in datasets:
        for component_id in dataset.section_order:
            if context.registry.waits_for_held_series(component_id):
                continue
            await asyncio.sleep(0)  # a section may never give the event loop back, and the series need it to start
            if not await context.built(component_id) and component_id in dataset.required_component_ids:
                return


async def _ended(tasks: Sequence[asyncio.Task[None]]) -> None:
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


@asynccontextmanager
async def sections_built_ahead(context: BuildContext, datasets: Sequence[DatasetSpec], *, detail_level: DetailLevel) -> AsyncIterator[None]:
    """Compose inside this. ``datasets`` are those the export cannot do without, in their order. When the composition ends
    before the series, by an error or because it was cancelled, their processes are ended."""
    if not _others_may_compute(context, datasets, detail_level):
        yield
        return
    at_work = await _start_the_processes(context)
    try:
        shared_out = False
        with contextlib.suppress(Exception):  # kept by the context: the first section that reads these rows fails, with its own name
            shared_out = await read_held_series(context)
        if shared_out:
            at_work.append(asyncio.create_task(load_held_series(context)))
            await _build_the_others(context, datasets)
        else:
            await _ended(at_work)
        yield
    finally:
        await _ended(at_work)
