"""The rate each linked From/To pair of a parse implies (DF-8h-8).

The import wizard shows it beside the pair's two legs. It waits for the parse anyway, so the rate is the backend's
(DEC-4 of release 1.5), computed once by ``financial_math.fx_rates.implied_rate``. A pair is two legs under one
``link_uuid`` in the parsed file, as the wizard pairs them (``frontend/src/lib/features/transactions/import/importPairs.ts``,
``linkedPairs``): «From» is the leg that pays, and when both pay or both receive, the first one.
"""

from __future__ import annotations

from collections.abc import Sequence

from backend.app.schemas.brim import BRIMPairRate
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.financial_math.fx_rates import implied_rate


def pair_rates_of(transactions: Sequence[TXCreateItem]) -> list[BRIMPairRate]:
    """One entry per two-leg pair of two currencies with two non-zero amounts, in the order of its first leg.

    A link with another count of legs, a leg without cash, two legs of one currency or a zero amount gives no entry:
    the wizard then shows no rate for that pair.
    """
    legs_by_link: dict[str, list[TXCreateItem]] = {}
    for item in transactions:
        if item.link_uuid:
            legs_by_link.setdefault(item.link_uuid, []).append(item)
    rates: list[BRIMPairRate] = []
    for link, legs in legs_by_link.items():
        if len(legs) != 2 or legs[0].cash is None or legs[1].cash is None:
            continue
        first, second = legs
        # The paying leg is «From»; when both pay or both receive, the first one (`linkedPairs`).
        paying, receiving = (second, first) if first.cash.amount >= 0 and second.cash.amount < 0 else (first, second)
        if paying.cash.code == receiving.cash.code:
            continue
        rate = implied_rate(paying.cash.amount, receiving.cash.amount)
        if rate is None:
            continue
        rates.append(BRIMPairRate(link_uuid=link, from_currency=paying.cash.code, to_currency=receiving.cash.code, implied_rate=rate))
    return rates
