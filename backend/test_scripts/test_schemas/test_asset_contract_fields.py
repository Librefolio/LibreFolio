"""
CF-2: the asset contract publishes no field nobody reads, and keeps the ones the views show.

Fields off the wire (``Field(exclude=True)``): the calculation keeps them on the objects, the response does not carry them.
Removed fields: the response model has no such field.
Read from ``app.openapi()`` (what a client can meet) and from the serialised objects (what a response holds). No row,
no server, no network.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from backend.app.schemas.assets.assets import FAAssetMergeResponse, FAAssetPatchResult
from backend.app.schemas.assets.enrichers import FAEnricherInfo
from backend.app.schemas.assets.profile import FAProfileChange, FAProfileChangesPage, FAProfileForgetResult
from backend.app.schemas.prices import FAPriceDeleteResult, FAPricePoint, FARangeChange
from backend.app.schemas.provider import FAProviderAssignmentReadItem, FAProviderImpactSplit, FAProviderInfo, FAProviderRemovalResult, FAProviderSearchResponse

OFF_THE_WIRE = {
    FAProfileChange: ("previous_user_id", "user_id"),
    FAProfileForgetResult: ("deleted_count",),
    FAProviderInfo: ("supports_meaningful_volume", "volume_kind"),
    FAProviderRemovalResult: ("deleted_count",),
    FAProviderImpactSplit: ("event_id",),
    FAPricePoint: ("original_open", "original_high", "original_low"),
}
# Gone from the response model (developer decision, 16/12); an enricher still declares its ``terms``.
REMOVED = {
    FAEnricherInfo: ("terms",),
    # CF-7a-bis: off the wire since CF-2, and nothing in the process read them.
    FAProviderSearchResponse: ("total_results",),
    FAAssetMergeResponse: ("source_asset_id", "target_asset_id"),
}
# What the views show, or keep reading.
KEPT = {
    # The only content of the PATCH /assets/validate preview (designer CF, 16/12).
    FAAssetPatchResult: ("updated_fields",),
    FAPriceDeleteResult: ("deleted_count",),
    FARangeChange: ("reference_date",),
    FAProviderAssignmentReadItem: ("last_fetch_at",),
    FAProfileChangesPage: ("page_size",),
    # The «written by … on …» note of a hand row.
    FAProfileChange: ("created_at",),
    FAPricePoint: ("original_close", "original_currency"),
}


@pytest.fixture(scope="module")
def components() -> dict:
    from backend.app.main import app  # noqa: PLC0415 - the real document, read as api sync reads it; imported when first needed

    document = app.openapi()
    reachable: set[str] = set()
    pending: list = [document["paths"]]
    schemas = document["components"]["schemas"]
    while pending:
        node = pending.pop()
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str) and ref.startswith("#/components/schemas/"):
                name = ref.rsplit("/", 1)[1]
                if name not in reachable:
                    reachable.add(name)
                    pending.append(schemas[name])
            pending.extend(node.values())
        elif isinstance(node, list):
            pending.extend(node)
    return {name: schemas[name] for name in reachable}


def _published(components: dict, model: type) -> list[dict]:
    """The properties of every reachable component of ``model`` (FastAPI may split one into ``-Input`` and ``-Output``)."""
    name = model.__name__
    found = [components[key].get("properties", {}) for key in (name, f"{name}-Output") if key in components]
    assert found, f"{name} is not reachable from any path"
    return found


def test_the_fields_nobody_reads_are_not_in_the_document(components):
    for model, fields in OFF_THE_WIRE.items():
        for field in fields:
            assert field in model.model_fields, (model.__name__, field)
            for published in _published(components, model):
                assert field not in published, (model.__name__, field)


def test_the_removed_fields_are_neither_in_the_model_nor_in_the_document(components):
    for model, fields in REMOVED.items():
        for field in fields:
            assert field not in model.model_fields, (model.__name__, field)
            for published in _published(components, model):
                assert field not in published, (model.__name__, field)


def test_the_fields_the_views_show_stay_in_the_document(components):
    for model, fields in KEPT.items():
        for published in _published(components, model):
            assert set(fields) <= set(published), model.__name__


def test_a_forgotten_asset_answers_no_count_but_the_total_still_sums_it():
    result = FAProfileForgetResult(asset_id=1, success=True, deleted_count=2)
    assert result.deleted_count == 2
    assert "deleted_count" not in result.model_dump(mode="json")


def test_a_removed_provider_answers_no_count():
    result = FAProviderRemovalResult(asset_id=1, success=True, deleted_count=1)
    assert result.deleted_count == 1
    assert "deleted_count" not in result.model_dump(mode="json")


def test_a_deleted_price_range_still_answers_how_many_rows_it_removed():
    assert FAPriceDeleteResult(asset_id=1, success=True, deleted_count=3).model_dump(mode="json")["deleted_count"] == 3


def test_a_price_point_keeps_the_original_values_in_memory_but_answers_only_the_close():
    point = FAPricePoint(date=date(2026, 3, 3), close=Decimal("1.5"), currency="EUR", original_currency="USD", original_close=Decimal("1.7"), original_open=Decimal("1.6"), original_high=Decimal("1.8"), original_low=Decimal("1.4"))
    assert (point.original_open, point.original_high, point.original_low) == (Decimal("1.6"), Decimal("1.8"), Decimal("1.4"))
    wire = point.model_dump(mode="json")
    assert wire["original_close"] is not None and wire["original_currency"] == "USD"
    for field in OFF_THE_WIRE[FAPricePoint]:
        assert field not in wire, field
