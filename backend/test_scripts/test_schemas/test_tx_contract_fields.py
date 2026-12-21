"""
CF-3: the transaction contract publishes no field nobody reads, and keeps the ones the views show.

Fields off the wire (``Field(exclude=True)``): the calculation keeps them on the objects, the response does not carry them.
Read from ``app.openapi()`` (what a client can meet) and from the serialised objects (what a response holds). No row,
no server, no network.
"""

from __future__ import annotations

from datetime import date

import pytest

from backend.app.db.models import AssetEventType, TransactionType
from backend.app.schemas.transactions.event_suggest import TXEventSuggestCandidate
from backend.app.schemas.transactions.type_metadata import EVENT_TYPE_METADATA, TX_TYPE_METADATA, EventTypeMetadata, TXTypeMetadata, TXTypesResponse, event_compatible, event_type_codes_for_tx
from backend.app.schemas.wac import WACMissingPairInfo, WACPreviewResultItem
from backend.app.services.financial_math.average_cost import MissingConversion
from backend.app.services.portfolio.wac import report_missing_pairs

OFF_THE_WIRE = {
    TXTypesResponse: ("validation_codes",),
    TXTypeMetadata: ("split_into", "pair_field_constraints"),
    WACPreviewResultItem: ("asset_price", "asset_price_stale", "asset_price_missing"),
}
# Fields the model itself no longer has: nothing reads them, not even the calculation.
GONE = {
    TXEventSuggestCandidate: ("distance_days",),
}
KEPT = {
    EventTypeMetadata: ("compatible_tx_types",),
    WACMissingPairInfo: ("ranges",),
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


def test_the_fields_nobody_reads_are_not_in_the_document(components):
    for model, fields in OFF_THE_WIRE.items():
        published = components[model.__name__].get("properties", {})
        for field in fields:
            assert field in model.model_fields, (model.__name__, field)
            assert field not in published, (model.__name__, field)


def test_the_fields_the_views_show_stay_in_the_document(components):
    for model, fields in KEPT.items():
        assert set(fields) <= set(components[model.__name__]["properties"]), model.__name__


def test_split_rules_have_no_type_left_in_the_document(components):
    assert "SplitMeta" not in components


def test_the_types_answer_carries_no_validation_codes_and_no_pair_rules():
    answer = TXTypesResponse(transaction_types=list(TX_TYPE_METADATA.values()), event_types=EVENT_TYPE_METADATA).model_dump(mode="json")
    assert "validation_codes" not in answer
    assert answer["transaction_types"], "the types are still listed"
    for item in answer["transaction_types"]:
        assert "split_into" not in item and "pair_field_constraints" not in item, item["code"]
    assert all("compatible_tx_types" in event for event in answer["event_types"])


def test_the_calculation_keeps_what_the_answer_drops():
    # The backend reads these by attribute: the split and pair rules validate a pair, the validation codes document it.
    assert TX_TYPE_METADATA["TRANSFER"].pair_field_constraints
    assert TX_TYPE_METADATA["FX_CONVERSION"].split_into is not None
    assert TXTypesResponse(transaction_types=[], event_types=[]).validation_codes


def test_a_cost_preview_answer_drops_the_asset_price_but_keeps_it_in_memory():
    item = WACPreviewResultItem(wac=None, asset_price_missing=True, operation="create", index=0)
    assert item.asset_price_missing is True
    wire = item.model_dump(mode="json")
    for field in OFF_THE_WIRE[WACPreviewResultItem]:
        assert field not in wire, field
    assert wire["operation"] == "create" and wire["index"] == 0


def test_a_missing_pair_keeps_its_ranges_on_the_wire():
    pair = WACMissingPairInfo(pair="USD/EUR", dates=[date(2026, 3, 3)], ranges=[{"start": date(2026, 3, 3), "end": date(2026, 3, 5)}])
    assert pair.model_dump(mode="json")["ranges"] == [{"start": "2026-03-03", "end": "2026-03-05"}]


def test_the_cost_preview_fills_the_ranges_of_the_days_without_a_rate():
    missing = [
        MissingConversion(pair="USD/EUR", dates=(date(2026, 3, 3), date(2026, 3, 4), date(2026, 3, 5), date(2026, 3, 9)), leg="report"),
        MissingConversion(pair="GBP/EUR", dates=(date(2026, 3, 3),), leg="asset"),
    ]
    infos = report_missing_pairs(missing)
    assert [info.pair for info in infos] == ["USD/EUR"], "only the report leg is a reason the average cost cannot be given"
    assert [(span.start, span.end) for span in infos[0].ranges] == [(date(2026, 3, 3), date(2026, 3, 5)), (date(2026, 3, 9), date(2026, 3, 9))]
    assert infos[0].dates == [date(2026, 3, 3), date(2026, 3, 4), date(2026, 3, 5), date(2026, 3, 9)]


def test_a_field_that_cannot_change_is_gone_from_the_model_and_the_document(components):
    for model, fields in GONE.items():
        for field in fields:
            assert field not in model.model_fields, (model.__name__, field)
            assert field not in components[model.__name__].get("properties", {}), (model.__name__, field)


def test_the_event_types_a_transaction_type_can_link_are_the_event_table_read_the_other_way():
    """One table says which events a transaction type links (``EVENT_TYPE_METADATA``); the suggestions read it, never a copy."""
    inverted = {tx_type.value: [event.code for event in EVENT_TYPE_METADATA if tx_type.value in event.compatible_tx_types] for tx_type in TransactionType}
    for tx_type in TransactionType:
        assert event_type_codes_for_tx(tx_type) == inverted[tx_type.value], tx_type
    assert event_type_codes_for_tx(TransactionType.INTEREST) == ["INTEREST", "MATURITY_SETTLEMENT"]
    assert event_type_codes_for_tx(TransactionType.DIVIDEND) == ["DIVIDEND"]
    assert event_type_codes_for_tx(TransactionType.ADJUSTMENT) == ["SPLIT", "PRICE_ADJUSTMENT"]


def test_a_transaction_type_links_an_event_exactly_when_the_event_table_names_it():
    for tx_type in TransactionType:
        assert event_compatible(tx_type) == bool(event_type_codes_for_tx(tx_type)), tx_type


def test_the_event_table_names_only_event_types_the_database_knows():
    assert {event.code for event in EVENT_TYPE_METADATA} <= {event_type.value for event_type in AssetEventType}
