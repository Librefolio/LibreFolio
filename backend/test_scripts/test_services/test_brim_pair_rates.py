"""The implied rate of each linked From/To pair of a parse (DF-8h-8): ``pair_rates_of`` in ``services/brim/pair_rates.py``.

The import wizard shows the rate a currency conversion implies beside its two legs. It waits for the parse anyway, so
the rate comes from the backend (DEC-4 of release 1.5): one entry per pair, ``{link_uuid, from_currency, to_currency,
implied_rate}``, the rate at 15 significant digits (``fx_rates.implied_rate``). A pair is two legs under one
``link_uuid``, as the wizard pairs them (``import/importPairs.ts``, ``linkedPairs``); «From» is the leg that pays, and
when both pay or both receive, the first one. No entry for a link with another count of legs, a leg without cash, two
legs of one currency or a zero amount. The model refuses a conversion leg without cash or with a zero amount, so
those two guards are covered by ``implied_rate``'s own tests and by the code, not here.

PURE for the runner: built items only; no database, no server.
"""

from __future__ import annotations

from decimal import Decimal

from backend.app.schemas.brim import BRIMPairRate
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim.pair_rates import pair_rates_of


def _leg(link: str | None, code: str, amount: str, tx_type: str = "FX_CONVERSION") -> TXCreateItem:
    return TXCreateItem(broker_id=1, type=tx_type, date="2025-09-15", cash={"code": code, "amount": amount}, link_uuid=link)


def test_a_conversion_gives_the_rate_from_the_paying_leg_to_the_receiving_one():
    # The receiving leg first, as DEGIRO writes «FX Credit» above «FX Debit»: From is still the leg that pays.
    rates = pair_rates_of([_leg("a", "EUR", "3.49"), _leg("a", "USD", "-4.08")])
    assert rates == [BRIMPairRate(link_uuid="a", from_currency="USD", to_currency="EUR", implied_rate=Decimal("0.855392156862745"))]


def test_the_rate_stops_at_15_significant_digits_half_even():
    (rate,) = pair_rates_of([_leg("b", "EUR", "-770.16"), _leg("b", "USD", "901.25")])
    assert format(rate.implied_rate, "f") == "1.17021138464735"


def test_when_both_legs_pay_or_both_receive_the_first_one_is_from():
    assert [(r.from_currency, r.to_currency) for r in pair_rates_of([_leg("c", "CHF", "10"), _leg("c", "EUR", "9")])] == [("CHF", "EUR")]
    assert [(r.from_currency, r.to_currency) for r in pair_rates_of([_leg("d", "CHF", "-10"), _leg("d", "EUR", "-9")])] == [("CHF", "EUR")]


def test_no_entry_without_a_two_leg_pair_of_two_currencies():
    items = [
        _leg(None, "USD", "5", "DEPOSIT"),  # no link
        _leg("one", "USD", "-5"),  # one leg only
        _leg("three", "USD", "-5"),
        _leg("three", "EUR", "4"),
        _leg("three", "EUR", "1"),  # three legs
        _leg("same", "EUR", "-5"),
        _leg("same", "EUR", "5"),  # one currency
    ]
    assert pair_rates_of(items) == []


def test_one_entry_per_pair_in_the_order_of_their_first_leg():
    items = [_leg("x", "USD", "-2"), _leg("y", "CHF", "-1"), _leg("x", "EUR", "1.8"), _leg("y", "EUR", "1.05")]
    assert [r.link_uuid for r in pair_rates_of(items)] == ["x", "y"]


def test_the_rate_is_sent_as_plain_decimal_text():
    (rate,) = pair_rates_of([_leg("a", "EUR", "3.49"), _leg("a", "USD", "-4.08")])
    assert rate.model_dump(mode="json")["implied_rate"] == "0.855392156862745"
