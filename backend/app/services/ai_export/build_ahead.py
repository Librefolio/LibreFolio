"""While other processes compute the held assets' indicators, the server builds the sections that do not wait for them.

``sections_built_ahead`` starts the two together, and the composition runs inside it: it asks for the sections in the order
of the text, as it always does, and finds most of them ready. So the text, and the section an error names, are those of an
export built in one row.

- Where the export may use no other process, nothing is built ahead: the sections are built as the text asks for them.
  Where it may, but the memory for one is not free, they are built ahead all the same while the server computes.
- What is built ahead stops at the first section the export cannot do without that fails, as the composition would.
- An optional dataset is left to the composition, which may skip it.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager

from backend.app.services.ai_export.components.technical_shared.asset_universe import load_held_series, read_held_series
from backend.app.services.ai_export.components.technical_shared.series_processes import MIN_ASSETS, processes_for
from backend.app.services.ai_export.components.types import DetailLevel
from backend.app.services.ai_export.datasets.spec import DatasetSpec
from backend.app.services.ai_export.dependencies import BuildContext


async def _start_the_series(context: BuildContext, datasets: Sequence[DatasetSpec], detail_level: DetailLevel) -> asyncio.Task[None] | None:
    """The series being computed, their rows already read; None when the server computes by itself, or when nobody asks."""
    if processes_for(MIN_ASSETS) == 1 or any(detail_level not in dataset.supported_detail_levels for dataset in datasets):
        return None
    if not any(context.registry.waits_for_held_series(component_id) for dataset in datasets for component_id in dataset.section_order):
        return None
    try:
        if not await read_held_series(context):
            return None
    except Exception:  # noqa: BLE001 — kept by the context: the first section that reads it fails, with its own name
        return None
    return asyncio.create_task(load_held_series(context))


async def _build_the_others(context: BuildContext, datasets: Sequence[DatasetSpec]) -> None:
    for dataset in datasets:
        for component_id in dataset.section_order:
            if context.registry.waits_for_held_series(component_id):
                continue
            await asyncio.sleep(0)  # a section may never give the event loop back, and the series need it to start
            if not await context.built(component_id) and component_id in dataset.required_component_ids:
                return


@asynccontextmanager
async def sections_built_ahead(context: BuildContext, datasets: Sequence[DatasetSpec], *, detail_level: DetailLevel) -> AsyncIterator[None]:
    """Compose inside this. ``datasets`` are those the export cannot do without, in their order. When the composition ends
    before the series, by an error or because it was cancelled, their processes are ended."""
    series = await _start_the_series(context, datasets, detail_level)
    try:
        if series is not None:
            await _build_the_others(context, datasets)
        yield
    finally:
        if series is not None:
            series.cancel()
            await asyncio.gather(series, return_exceptions=True)
