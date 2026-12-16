"""EX-S1 L10b — the catalog says which selections read the user's brokers, by the one rule the refusal applies.

WHAT. Every dataset and analysis of the public catalog carries `reads_brokers`: true when an export that names no
broker needs brokers the user owns (every Portfolio selection; an Asset or FX one through its components), false for a
Broker selection, which always has its broker, and for an Asset or FX one of market data only. The panel turns off a
choice with `reads_brokers` for a user who owns no broker, and says why before the click.

WHY. The rule lived only in the refusal (422 `no_owned_brokers`), so the user learned it after the click. The rule goes
in the catalog; the fact — whether the user owns a broker — stays out of it, because the frontend keeps the catalog
for the whole session (EX, EX-S1).

The cases:
- RB-01: each entry's flag is the refusal's own rule, `_selection_reads_brokers`.
- RB-02: fixed anchors, so a rule that drifts on both sides still fails: the market-only selections are false, those
  that read positions or exposure are true, every Portfolio entry is true, every Broker entry is false.
- RB-03: the flag is required: a catalog entry without it is refused (the frontend fails closed on a missing field).

Isolation: PURE. Registries in process, no database, no server, no network.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from backend.app.schemas.ai_export_runtime import AiExportDatasetCatalogEntry
from backend.app.services.ai_export.components.types import Domain
from backend.app.services.ai_export.runtime_service import AiExportSnapshotService

_MARKET_ONLY = ("asset.market_history", "asset.market_analysis", "fx.market_history", "fx.pair_analysis")
_BROKER_READING = ("asset.position_and_history", "asset.position_review", "fx.market_and_exposure", "fx.exposure_impact")


def _entries():
    catalog = AiExportSnapshotService.get_catalog()
    return [*catalog.datasets, *catalog.analyses]


def test_rb01_each_entry_carries_the_refusal_s_own_rule():
    service = AiExportSnapshotService(db=None)  # type: ignore[arg-type]  # the rule reads the registries only
    entries = _entries()
    assert entries, "premise: the catalog lists selections"
    for entry in entries:
        domain = Domain(entry.domain.value)
        dataset = service.dataset_registry.get(entry.id) if entry.kind == "dataset" else None
        analysis = service.analysis_registry.get(entry.id) if entry.kind == "analysis" else None
        assert entry.reads_brokers is service._selection_reads_brokers(domain, dataset, analysis), entry.id


def test_rb02_fixed_anchors():
    flags = {entry.id: entry.reads_brokers for entry in _entries()}
    for selection_id in _MARKET_ONLY:
        assert flags[selection_id] is False, selection_id
    for selection_id in _BROKER_READING:
        assert flags[selection_id] is True, selection_id
    portfolio = [selection_id for selection_id in flags if selection_id.startswith("portfolio.")]
    broker = [selection_id for selection_id in flags if selection_id.startswith("broker.")]
    assert portfolio and broker, "premise: the catalog has Portfolio and Broker selections"
    assert all(flags[selection_id] for selection_id in portfolio)
    assert not any(flags[selection_id] for selection_id in broker)


def test_rb03_the_flag_is_required():
    entry = next(entry for entry in AiExportSnapshotService.get_catalog().datasets if entry.id == "asset.market_history")
    payload = entry.model_dump(mode="json")
    payload.pop("reads_brokers")
    with pytest.raises(ValidationError):
        AiExportDatasetCatalogEntry.model_validate(payload)
