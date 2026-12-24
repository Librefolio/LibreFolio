"""What the AI Export of a currency pair says of a linked position nobody can value, through ``AiExportSnapshotService``.

One such position, owned or sold short, must not take the whole export away. The rules:

1. the position is in no row of the exposure: it is listed apart, with its asset, broker, currency and linkage, and a text
   (whose wording is not looked at) says why;
2. the two totals of its currency are unknown, never the sum of the other rows. The rows stay, and the other currency of the
   pair keeps its totals;
3. it is a direct exposure: the analysis that needs one comes out also when it is the only link to the pair;
4. it is in no conversion, so it asks for no rate and has no entry in the provenance;
5. with a known value everywhere, every one of these fields is None or empty (the prompt then says nothing of them: the
   renderer's half is in ``snapshotDataRendererUnvaluedFx.test.ts``).

Invented numbers, every expected figure worked out by hand. The pair is USD/EUR, the exports are in euro, and the books have
1.25 USD per EUR on every day. A field that is not in the payload reads as ``ABSENT``, never as None.

Isolation: PURE. No lane database, no server, no network: a private SQLite file per test under ``tmp_path``, with the books,
the emptied caches and the stubbed holidays of ``test_ai_export_short_positions.py``.

Runs in ``./dev.py test services ai-export``.
"""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal

import pytest

from backend.app.schemas.ai_export_runtime import AiExportSnapshotResponse
from backend.app.services.ai_export.runtime_service import AiExportSelectionNotApplicableError, AiExportSnapshotService
from backend.test_scripts.test_services import test_ai_export_short_positions as exports
from backend.test_scripts.test_services.test_ai_export_short_positions import ABSENT, _exported
from backend.test_scripts.test_services.test_portfolio_short_rows import EXPORT_LAST, _export_request, _sold, _units_out
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import _Book, _buy, _deposit, _Row, _Stored

# They run around every test here too
_empty_caches = exports._empty_caches
_no_holiday_build = exports._no_holiday_build
_no_holidays_anywhere = exports._no_holidays_anywhere

D = Decimal
T = exports.T
DATASET, ANALYSIS = "fx.market_and_exposure", "fx.exposure_impact"
EXPOSURE, PROVENANCE = "fx.exposure_base_quote", "fx.exposure_provenance"

#: 10 units of A that leave a broker which owns none, or that come in, on day 1: without a price nor a cost.
SHORT, OWNED = _units_out("A"), _Row(T.ADJUSTMENT, 1, "10", asset="A", name="A in")
short_and_owned = pytest.mark.parametrize("unvalued", [pytest.param(SHORT, id="short"), pytest.param(OWNED, id="owned")])

#: In euro, 5 000 less the 900 paid for 10 of B: 4 100 of cash, and B now worth 1 000. In dollars, 1 000 and the 600 a short
#: sale brought in: 1 600 of cash, 1 280 EUR, and 10 of D to buy back at 62.50, 500 EUR.
VALUED = (_deposit(-30, "5000"), _buy(-20, "B", "10", "900", name="b"), _deposit(-30, "1000", currency="USD"), replace(_sold(-20, "D", "10", "600"), currency="USD"))
CLOSES = {"B": {-20: 90, EXPORT_LAST: 100}, "D": {-20: 60, EXPORT_LAST: 62.5}}
#: currency -> (rows, of cash, of positions), net, gross
COUNTS = {"EUR": (2, 1, 1), "USD": (2, 1, 1)}
TOTALS = {"EUR": (D("5100"), D("5100")), "USD": (D("780"), D("1780"))}


def _book(*unvalued: _Row, valued: tuple[_Row, ...] = VALUED, **currencies: str) -> _Book:
    return _Book([*valued, *unvalued], CLOSES if valued else {}, currencies={"D": "USD", **currencies} if valued else currencies)


async def _export(stored: _Stored, selection: str = DATASET, *, pair: tuple[str, str] = ("USD", "EUR"), target_currency: str = "EUR") -> AiExportSnapshotResponse:
    service = AiExportSnapshotService(stored.db)
    request = _export_request(service, stored, "fx", selection)
    return await service.build_snapshot(stored.user_id, request.model_copy(update={"base_currency": pair[0], "quote_currency": pair[1], "target_currency": target_currency}))


def _payload(response: AiExportSnapshotResponse, component: str) -> dict:
    (payload,) = [section.payload for section in response.sections if section.component_id == component]
    return payload


def _legs(response: AiExportSnapshotResponse) -> dict[str, dict]:
    summary = _payload(response, EXPOSURE)["summary"]
    return {leg["currency"]: leg for leg in (summary["base"], summary["quote"])}


def _counts(leg: dict) -> tuple[int, int, int]:
    return leg["row_count"], leg["cash_row_count"], leg["position_row_count"]


def _totals(leg: dict) -> tuple[Decimal | None, Decimal | None]:
    net, gross = leg["net_target_amount"], leg["gross_target_amount"]
    return None if net is None else D(net), None if gross is None else D(gross)


def _unvalued_count(leg: dict) -> int | str | None:
    return leg.get("unvalued_position_count", ABSENT)


def _item(stored: _Stored, asset: str, currency: str, broker: str = "main") -> dict:
    """An item of ``unvalued_positions``: without a price it has no amount in its own currency either."""
    return {"asset_id": stored.assets[asset], "broker_id": stored.brokers[broker], "linked_currency": currency, "linkage": "trading_currency", "native_amount": None}


def _converted(response: AiExportSnapshotResponse) -> set[str]:
    return {entry["linked_currency"] for entry in _payload(response, PROVENANCE)["conversions"]}


# =============================================================================
# 1. BESIDE POSITIONS WITH A VALUE
# =============================================================================


@pytest.mark.asyncio
class TestBesidePositionsWithAValue:
    @short_and_owned
    async def test_the_export_of_an_all_euro_book_comes_out(self, tmp_path, unvalued):
        book = _Book([_deposit(-30, "5000"), _buy(-20, "B", "10", "900", name="b"), unvalued], {"B": {-20: 90, EXPORT_LAST: 100}})
        async with _exported(tmp_path, book) as stored:
            response = await _export(stored)
            item = _item(stored, "A", "EUR")
        legs = _legs(response)

        assert _payload(response, EXPOSURE).get("unvalued_positions", ABSENT) == [item]
        assert (_counts(legs["EUR"]), _totals(legs["EUR"]), _unvalued_count(legs["EUR"])) == ((2, 1, 1), (None, None), 1)
        assert (_counts(legs["USD"]), _totals(legs["USD"]), _unvalued_count(legs["USD"])) == ((0, 0, 0), (0, 0), None), "nothing in dollars is a computed zero"

    @short_and_owned
    @pytest.mark.parametrize(("currency", "other"), [("EUR", "USD"), ("USD", "EUR")])
    async def test_only_the_totals_of_its_currency_are_unknown(self, tmp_path, unvalued, currency, other):
        async with _exported(tmp_path, _book(unvalued, A=currency)) as stored:
            response = await _export(stored)
            item, a = _item(stored, "A", currency), stored.assets["A"]
        payload, legs = _payload(response, EXPOSURE), _legs(response)

        assert payload.get("unvalued_positions", ABSENT) == [item]
        assert payload["unvalued_positions_semantics"]
        assert a not in {row["asset_id"] for row in payload["rows"]}
        assert (_totals(legs[currency]), _unvalued_count(legs[currency])) == ((None, None), 1)
        assert (_totals(legs[other]), _unvalued_count(legs[other])) == (TOTALS[other], None)
        # What has a value is still there, and counted as before
        assert {code: _counts(leg) for code, leg in legs.items()} == COUNTS
        assert payload["summary"]["total_row_count"] == len(payload["rows"]) == 4
        assert all(leg["has_direct_exposure"] for leg in legs.values())
        # A position of A beside the rows of its currency takes nothing from their provenance
        assert _converted(response) == {"EUR", "USD"}

    async def test_the_reader_can_name_it(self, tmp_path):
        """The prompt speaks of assets and brokers through the directory: the asset must be there, though it is in no row."""
        async with _exported(tmp_path, _book(replace(SHORT, broker="other"))) as stored:
            response = await _export(stored)
            a, other = stored.assets["A"], stored.brokers["other"]
        directory = response.entity_directory

        assert a in {asset.asset_id for asset in directory.assets}
        assert other in {broker.broker_id for broker in directory.brokers}

    async def test_each_position_is_an_item(self, tmp_path):
        """A short at one broker and owned at another, and a second asset in dollars: three items, two of them in euro."""
        rows = (SHORT, replace(OWNED, broker="other"), _Row(T.ADJUSTMENT, 1, "10", asset="C", name="C in"))
        async with _exported(tmp_path, _book(*rows, C="USD")) as stored:
            response = await _export(stored)
            expected = [_item(stored, "A", "EUR"), _item(stored, "A", "EUR", "other"), _item(stored, "C", "USD")]
        listed, legs = _payload(response, EXPOSURE)["unvalued_positions"], _legs(response)

        assert len(listed) == 3
        assert all(item in listed for item in expected)
        assert {code: (_unvalued_count(leg), _totals(leg)) for code, leg in legs.items()} == {"EUR": (2, (None, None)), "USD": (1, (None, None))}


# =============================================================================
# 2. THE ONLY LINK TO THE PAIR
# =============================================================================


@pytest.mark.asyncio
class TestTheOnlyLink:
    @short_and_owned
    @pytest.mark.parametrize("selection", [DATASET, ANALYSIS])
    async def test_the_export_and_the_analysis_come_out(self, tmp_path, unvalued, selection):
        async with _exported(tmp_path, _book(unvalued, valued=(), A="USD")) as stored:
            response = await _export(stored, selection)
            item = _item(stored, "A", "USD")
        payload, legs = _payload(response, EXPOSURE), _legs(response)

        assert payload["rows"] == [], "precondition: nothing else is linked to the pair"
        assert payload["unvalued_positions"] == [item]
        assert (_totals(legs["USD"]), _unvalued_count(legs["USD"]), legs["USD"]["has_direct_exposure"]) == ((None, None), 1, True)
        assert (_totals(legs["EUR"]), _unvalued_count(legs["EUR"]), legs["EUR"]["has_direct_exposure"]) == ((0, 0), None, False)
        assert payload["summary"]["has_any_direct_exposure"] is True
        assert _converted(response) == set()

    async def test_no_rate_towards_the_currency_of_the_export_is_needed(self, tmp_path):
        """In francs, and the book has no rate of any currency to the franc: there is no amount to convert."""
        async with _exported(tmp_path, _book(SHORT, valued=(), A="USD")) as stored:
            response = await _export(stored, target_currency="CHF")
            item = _item(stored, "A", "USD")

        assert _payload(response, EXPOSURE)["target_currency"] == "CHF"
        assert _payload(response, EXPOSURE)["unvalued_positions"] == [item]
        assert _converted(response) == set()

    @short_and_owned
    async def test_without_any_link_the_analysis_is_still_refused(self, tmp_path, unvalued):
        """The same position in pounds: nobody can value it, and it has nothing to do with the pair."""
        async with _exported(tmp_path, _book(unvalued, valued=(), A="GBP")) as stored:
            exposure = _payload(await _export(stored), EXPOSURE)
            with pytest.raises(AiExportSelectionNotApplicableError) as refused:
                await _export(stored, ANALYSIS)

        assert (exposure["rows"], exposure.get("unvalued_positions", [])) == ([], [])
        assert refused.value.reason_code == "no_direct_exposure"


# =============================================================================
# 3. EVERY POSITION HAS A VALUE
# =============================================================================


@pytest.mark.asyncio
async def test_with_every_value_known_the_fields_are_none_or_empty(tmp_path):
    async with _exported(tmp_path, _book()) as stored:
        response = await _export(stored)
    payload, legs = _payload(response, EXPOSURE), _legs(response)

    assert payload.get("unvalued_positions", ABSENT) == []
    assert payload.get("unvalued_positions_semantics", ABSENT) is None
    assert {code: _unvalued_count(leg) for code, leg in legs.items()} == {"EUR": None, "USD": None}, "never 0"
    assert {code: _counts(leg) for code, leg in legs.items()} == COUNTS
    assert {code: _totals(leg) for code, leg in legs.items()} == TOTALS
