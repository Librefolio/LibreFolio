"""What the AI Export of a currency pair says when LibreFolio has no rate towards the currency of the export, through
``AiExportSnapshotService``.

An amount known in its own currency, with no rate to convert it, must not take the whole export away. The rules:

1. a cash balance without a rate is in no row: ``unconverted_cash`` lists it in its own currency, below zero for an overdraft;
2. a position whose price is known and whose rate is missing is an unvalued position that carries its amount in its own
   currency, below zero for a short. Without a price it carries none;
3. the totals of that currency are unknown, those of the other currency of the pair are not. A text (whose wording is not
   looked at) speaks of the missing rate, only where an amount is known;
4. a position valued in the currency of the export keeps its row, though its own currency has no rate: no rate is claimed;
5. unconverted cash is a direct exposure: the analysis that needs one comes out also when it is the only link to the pair;
6. nothing converted, no provenance.

Invented numbers, every expected figure worked out by hand. The pair is GBP/USD and the exports are in euro. On every day the
books have 1.25 USD per EUR and 1.50 USD per GBP, and no rate between pound and euro: 1.20 EUR per GBP could be made up out of
the two, and must not be. A field that is not in the payload reads as ``ABSENT``, never as None.

Isolation: PURE. No lane database, no server, no network: a private SQLite file per test under ``tmp_path``, with the books,
the emptied caches and the stubbed holidays of ``test_ai_export_short_positions.py``.

Runs in ``./dev.py test services ai-export``.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest

from backend.app.db.models import FxRate
from backend.app.schemas.ai_export_runtime import AiExportSnapshotResponse
from backend.app.services.ai_export.runtime_service import AiExportSelectionNotApplicableError
from backend.test_scripts.test_services import test_ai_export_fx_unvalued_positions as exports
from backend.test_scripts.test_services.test_ai_export_fx_unvalued_positions import ANALYSIS, DATASET, EXPOSURE, OWNED, SHORT, _converted, _counts, _export, _legs, _payload, _totals, _unvalued_count
from backend.test_scripts.test_services.test_ai_export_short_positions import ABSENT, _exported
from backend.test_scripts.test_services.test_portfolio_short_rows import EXPORT_LAST, _sold
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import _Book, _buy, _day, _deposit, _Row, _Stored

# They run around every test here too
_empty_caches = exports._empty_caches
_no_holiday_build = exports._no_holiday_build
_no_holidays_anywhere = exports._no_holidays_anywhere

D = Decimal
T = exports.T
PAIR = ("GBP", "USD")
UNKNOWN = (None, None)

#: 1 000 in dollars and the 600 a short sale brought in: 1 600 of cash, 1 280 EUR, and 10 of D to buy back at 62.50 USD, 500 EUR.
IN_DOLLARS = (_deposit(-30, "1000", currency="USD"), replace(_sold(-20, "D", "10", "600"), currency="USD"))
DOLLARS = {"counts": (2, 1, 1), "totals": (D("780"), D("1780"))}
#: 10 of P, traded in pounds and paid (or sold short) in euro, so that no pound moves; now 20 GBP each.
P_OWNED, P_SHORT = _buy(-20, "P", "10", "250", name="p"), _sold(-20, "P", "10", "250", name="p")
CLOSES = {"D": {-20: 60, EXPORT_LAST: 62.5}, "P": {-20: 19, EXPORT_LAST: 20}}


def _pounds(amount: str, broker: str = "main") -> _Row:
    return _deposit(-30, amount, currency="GBP", broker=broker)


def _book(*rows: _Row, **currencies: str) -> _Book:
    """The rows, with the closes of the assets they move. P and D trade in their own currencies, the others in euro unless told."""
    moved = {row.asset for row in rows}
    return _Book([*rows], {asset: closes for asset, closes in CLOSES.items() if asset in moved}, currencies={"D": "USD", "P": "GBP", **currencies})


@asynccontextmanager
async def _with_the_pair(tmp_path: Path, book: _Book, *extra: FxRate) -> AsyncIterator[_Stored]:
    async with _exported(tmp_path, book) as stored:
        stored.db.add_all(FxRate(date=_day(day), base="GBP", quote="USD", rate=D("1.5"), source="TEST") for day in range(-400, EXPORT_LAST + 1))
        stored.db.add_all(extra)
        await stored.db.commit()
        yield stored


async def _of_the_pair(stored: _Stored, selection: str = DATASET) -> AiExportSnapshotResponse:
    return await _export(stored, selection, pair=PAIR)


def _cash(response: AiExportSnapshotResponse) -> dict[tuple[int, str], Decimal]:
    """``unconverted_cash`` as (broker, currency) -> amount in that currency."""
    items = _payload(response, EXPOSURE)["unconverted_cash"]
    amounts = {(item["broker_id"], item["linked_currency"]): D(item["native_amount"]) for item in items}
    assert len(amounts) == len(items), "one item for each balance"
    return amounts


def _unvalued(stored: _Stored, response: AiExportSnapshotResponse) -> dict[str, tuple[str, Decimal | None]]:
    """``unvalued_positions`` as asset -> (currency, amount in it)."""
    names = {asset_id: name for name, asset_id in stored.assets.items()}
    items = _payload(response, EXPOSURE)["unvalued_positions"]
    return {names[item["asset_id"]]: (item["linked_currency"], None if item["native_amount"] is None else D(item["native_amount"])) for item in items}


def _texts(response: AiExportSnapshotResponse) -> tuple[bool, bool]:
    """Whether the text of the unvalued positions and the one of the missing rate are there."""
    payload = _payload(response, EXPOSURE)
    return payload["unvalued_positions_semantics"] is not None, payload["missing_rate_semantics"] is not None


def _cash_count(leg: dict) -> int | str | None:
    return leg.get("unconverted_cash_count", ABSENT)


# =============================================================================
# 1. CASH WITHOUT A RATE
# =============================================================================


@pytest.mark.asyncio
class TestCashWithoutARate:
    @pytest.mark.parametrize("selection", [DATASET, ANALYSIS])
    async def test_as_the_only_link_the_export_and_the_analysis_come_out(self, tmp_path, selection):
        async with _with_the_pair(tmp_path, _book(_pounds("300"))) as stored:
            response = await _of_the_pair(stored, selection)
            main = stored.brokers["main"]
        payload, legs = _payload(response, EXPOSURE), _legs(response)

        assert payload["rows"] == []
        assert _cash(response) == {(main, "GBP"): D("300")}
        assert _texts(response) == (False, True)
        assert (_counts(legs["GBP"]), _totals(legs["GBP"]), _cash_count(legs["GBP"]), legs["GBP"]["has_direct_exposure"]) == ((0, 0, 0), UNKNOWN, 1, True)
        assert (_counts(legs["USD"]), _totals(legs["USD"]), _cash_count(legs["USD"]), legs["USD"]["has_direct_exposure"]) == ((0, 0, 0), (0, 0), None, False)
        assert payload["summary"]["has_any_direct_exposure"] is True
        assert _converted(response) == set()

    async def test_at_several_brokers_and_beside_dollars_that_have_a_rate(self, tmp_path):
        """300 at one broker, and 200 less the 260 withdrawn at the other: an overdraft of 60."""
        withdrawn = _Row(T.WITHDRAWAL, -10, amount="-260", currency="GBP", broker="other")
        async with _with_the_pair(tmp_path, _book(*IN_DOLLARS, _pounds("300"), _pounds("200", "other"), withdrawn)) as stored:
            response = await _of_the_pair(stored)
            main, other = stored.brokers["main"], stored.brokers["other"]
        payload, legs = _payload(response, EXPOSURE), _legs(response)

        assert _cash(response) == {(main, "GBP"): D("300"), (other, "GBP"): D("-60")}
        assert (_counts(legs["GBP"]), _totals(legs["GBP"]), _cash_count(legs["GBP"])) == ((0, 0, 0), UNKNOWN, 2)
        assert (_counts(legs["USD"]), _totals(legs["USD"]), _cash_count(legs["USD"])) == (DOLLARS["counts"], DOLLARS["totals"], None)
        assert payload["summary"]["total_row_count"] == len(payload["rows"]) == 2
        assert _converted(response) == {"USD"}, "the pound was not converted"
        assert {main, other} <= {broker.broker_id for broker in response.entity_directory.brokers}

    async def test_a_balance_that_came_back_to_zero_is_no_exposure(self, tmp_path):
        async with _with_the_pair(tmp_path, _book(*IN_DOLLARS, _pounds("300"), _Row(T.WITHDRAWAL, -10, amount="-300", currency="GBP"))) as stored:
            response = await _of_the_pair(stored)
        leg = _legs(response)["GBP"]

        assert (_cash(response), _texts(response)) == ({}, (False, False))
        assert (_totals(leg), _cash_count(leg), leg["has_direct_exposure"]) == ((0, 0), None, False)

    async def test_a_rate_stored_for_a_later_day_is_none_for_this_export(self, tmp_path):
        later = FxRate(date=_day(EXPORT_LAST + 1), base="EUR", quote="GBP", rate=D("0.8"), source="TEST")
        async with _with_the_pair(tmp_path, _book(_pounds("300")), later) as stored:
            response = await _of_the_pair(stored)
            main = stored.brokers["main"]

        assert _cash(response) == {(main, "GBP"): D("300")}

    async def test_a_rate_stored_for_an_earlier_day_converts_it(self, tmp_path):
        """0.80 GBP per EUR from 40 days before the end: 375 EUR, as before, and nothing is missing."""
        earlier = FxRate(date=_day(EXPORT_LAST - 40), base="EUR", quote="GBP", rate=D("0.8"), source="TEST")
        async with _with_the_pair(tmp_path, _book(_pounds("300")), earlier) as stored:
            response = await _of_the_pair(stored)
        leg = _legs(response)["GBP"]

        assert (_payload(response, EXPOSURE).get("unconverted_cash", ABSENT), _payload(response, EXPOSURE).get("missing_rate_semantics", ABSENT)) == ([], None)
        assert (_counts(leg), _totals(leg), _cash_count(leg), _unvalued_count(leg)) == ((1, 1, 0), (D("375"), D("375")), None, None)
        assert _converted(response) == {"GBP"}


# =============================================================================
# 2. A POSITION WITH A PRICE AND WITHOUT A RATE
# =============================================================================


@pytest.mark.asyncio
class TestAPositionWithoutARate:
    @pytest.mark.parametrize(("position", "native"), [pytest.param(P_OWNED, "200", id="owned"), pytest.param(P_SHORT, "-200", id="short")])
    async def test_it_carries_its_amount_and_one_without_a_price_does_not(self, tmp_path, position, native):
        """10 of P at 20 GBP; 10 of A, also in pounds, that nobody ever priced."""
        async with _with_the_pair(tmp_path, _book(*IN_DOLLARS, position, OWNED, A="GBP")) as stored:
            response = await _of_the_pair(stored)
            unvalued = _unvalued(stored, response)
        legs = _legs(response)

        assert unvalued == {"P": ("GBP", D(native)), "A": ("GBP", None)}
        assert _texts(response) == (True, True)
        assert (_counts(legs["GBP"]), _totals(legs["GBP"]), _unvalued_count(legs["GBP"]), _cash_count(legs["GBP"])) == ((0, 0, 0), UNKNOWN, 2, None)
        assert (_counts(legs["USD"]), _totals(legs["USD"])) == (DOLLARS["counts"], DOLLARS["totals"])

    @pytest.mark.parametrize("unpriced", [pytest.param(SHORT, id="short"), pytest.param(OWNED, id="owned")])
    async def test_without_a_price_no_rate_is_said_to_be_missing(self, tmp_path, unpriced):
        async with _with_the_pair(tmp_path, _book(*IN_DOLLARS, unpriced, A="GBP")) as stored:
            response = await _of_the_pair(stored)
            unvalued = _unvalued(stored, response)

        assert unvalued == {"A": ("GBP", None)}
        assert _texts(response) == (True, False)

    async def test_bought_on_credit_the_cash_and_the_position_are_both_told(self, tmp_path):
        """10 of A for 180 GBP that were not there: owed 180, and the last price paid, 18 each, is the only one known."""
        async with _with_the_pair(tmp_path, _book(_buy(-20, "A", "10", "180", currency="GBP"), A="GBP")) as stored:
            response = await _of_the_pair(stored)
            main, unvalued = stored.brokers["main"], _unvalued(stored, response)
        leg = _legs(response)["GBP"]

        assert _cash(response) == {(main, "GBP"): D("-180")}
        assert unvalued == {"A": ("GBP", D("180"))}
        assert (_counts(leg), _totals(leg), _unvalued_count(leg), _cash_count(leg)) == ((0, 0, 0), UNKNOWN, 1, 1)


# =============================================================================
# 3. A POSITION VALUED IN THE CURRENCY OF THE EXPORT
# =============================================================================

#: Traded in pounds, but the only price known is what was paid, or received, for it: 90 EUR each.
PAID_IN_EUROS, SOLD_FOR_EUROS = _buy(-20, "A", "10", "900"), _sold(-20, "A", "10", "900")


@pytest.mark.asyncio
class TestAPositionValuedInTheCurrencyOfTheExport:
    @pytest.mark.parametrize(("position", "value"), [pytest.param(PAID_IN_EUROS, "900", id="owned"), pytest.param(SOLD_FOR_EUROS, "-900", id="short")])
    async def test_its_row_stays_and_claims_no_rate(self, tmp_path, position, value):
        async with _with_the_pair(tmp_path, _book(position, A="GBP")) as stored:
            response = await _of_the_pair(stored)
            a = stored.assets["A"]
        payload, leg = _payload(response, EXPOSURE), _legs(response)["GBP"]
        (row,) = payload["rows"]

        assert (row["asset_id"], row["linked_currency"], D(row["target_amount"]), row["native_amount"]) == (a, "GBP", D(value), None)
        assert (row["conversion"]["basis"], row["conversion"]["direction"]) == ("engine_valuation", None)
        assert (_counts(leg), _totals(leg)) == ((1, 0, 1), (D(value), D("900"))), "a known value is in the totals"
        assert (_unvalued_count(leg), _cash_count(leg), _texts(response)) == (None, None, (False, False))
        assert _converted(response) == set()

    async def test_beside_cash_in_the_same_currency_only_the_cash_is_missing(self, tmp_path):
        async with _with_the_pair(tmp_path, _book(PAID_IN_EUROS, _pounds("300"), A="GBP")) as stored:
            response = await _of_the_pair(stored)
            a, main = stored.assets["A"], stored.brokers["main"]
        payload, leg = _payload(response, EXPOSURE), _legs(response)["GBP"]

        assert [(row["asset_id"], D(row["target_amount"])) for row in payload["rows"]] == [(a, D("900"))]
        assert (_cash(response), payload["unvalued_positions"]) == ({(main, "GBP"): D("300")}, [])
        assert (_counts(leg), _totals(leg), _cash_count(leg)) == ((1, 0, 1), UNKNOWN, 1)


# =============================================================================
# 4. NOTHING LINKED TO THE PAIR
# =============================================================================


@pytest.mark.asyncio
async def test_cash_of_a_third_currency_is_no_link(tmp_path):
    """Francs, which have no rate either: neither the pound nor the dollar, so not listed, and the analysis is refused."""
    async with _with_the_pair(tmp_path, _book(_deposit(-30, "300", currency="CHF"))) as stored:
        exposure = _payload(await _of_the_pair(stored), EXPOSURE)
        with pytest.raises(AiExportSelectionNotApplicableError) as refused:
            await _of_the_pair(stored, ANALYSIS)

    assert (exposure["rows"], exposure.get("unvalued_positions", []), exposure.get("unconverted_cash", [])) == ([], [], [])
    assert refused.value.reason_code == "no_direct_exposure"
