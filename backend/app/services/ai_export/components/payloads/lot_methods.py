"""The lots of the AI Export in both matching methods, side by side (EX-B1, J-10, release 1.5).

The lots analysis replays an asset's lots once per matching method in one request
(`LotsAnalysisService.get_lots_analysis_methods`). A lot is born the same in both methods (one per opening, with the
same date, price, quantity and cost); only the way outflows consume it changes. So a public lot row gives once the
fields no method can change, and every other field as a pair `{"fifo": …, "lifo": …}`. An amount is
`{"code": …, "fifo": …, "lifo": …}`, so its currency is named once. Each side is `None` when that method cannot value
it (a missing FX rate), as in the single-method rows.

The rows are mapped per method first (`FifoLotRow`, `FifoAssetSummaryRow`, the `asset.lot_detail` fields), and then
paired here. This module never derives a lot figure. A lot closed before the period in both methods stays out; a lot
closed before it in one method only stays in (`eligible_lot_methods`). The prompt renderer writes «=» in a lifo cell
equal to its fifo cell (`templates/snapshot/methodPairs.ts`); the payload always carries both values.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from typing import Any

from backend.app.schemas.common import Currency, CurrencyCode, SafeDecimal, StrictModel
from backend.app.schemas.portfolio.lots import LotAnalysisStatus, LotsAnalysisMethodsResponse, LotsAnalysisResponse, LotSummarySchema
from backend.app.services.financial_math.fifo.models import LotMatchingMethod
from backend.app.services.portfolio.lots_analysis_service import analysis_failure_codes

LOT_MATCHING_METHODS: tuple[LotMatchingMethod, ...] = (LotMatchingMethod.FIFO, LotMatchingMethod.LIFO)
"""The methods every lot table of the export gives, in the order of its columns; the payloads declare them in
`matching_methods`. The method is not part of the request."""

LOT_SET_MISMATCH = "LOT_SET_MISMATCH"
"""The failure code of an asset whose two methods do not return the same lots: a lot is born once per opening in both
methods, so a difference is a reconstruction fault, and no row of the asset can be paired."""

_STATUS_SEVERITY: Mapping[str, int] = {"COMPLETE": 0, "DEGRADED": 1, "FAILED": 2}

ORPHAN_AMOUNTS_SEMANTICS = (
    "orphan_fees, orphan_taxes and orphan_income: amounts recorded on the asset when no lot was open to carry them, over "
    "the asset's whole history as the lot amounts are. They are in no lot row; those dated inside the period are also in "
    "the period's fees and income and in the asset's period row."
)
"""66 M3 (EX-B3): what the orphan amounts of an asset's lot summary are, one sentence for every lot payload that gives
them (`portfolio.fifo_summary`, `broker.fifo_summary`, `asset.lot_detail`)."""

ORPHAN_AMOUNT_FIELDS: Mapping[str, str] = {"orphan_income": "asset_orphan_income", "orphan_fees": "asset_orphan_fees", "orphan_taxes": "asset_orphan_taxes"}
"""66 M3: each public orphan field and the field of the method's analysis it reads (`LotsMethodAnalysis.asset_orphan_*`):
null when its pool has no rate, or when the method FAILED, never 0."""

MethodReadings = Mapping[LotMatchingMethod, LotsAnalysisResponse]
LotByMethod = Mapping[LotMatchingMethod, LotSummarySchema]


def matching_method_names() -> list[str]:
    """`matching_methods` of a lot payload: the methods its pairs give, in column order."""
    return [method.value for method in LOT_MATCHING_METHODS]


class MethodPair[T](StrictModel):
    """One field of a lot in the two matching methods."""

    fifo: T
    lifo: T


class MoneyPair(StrictModel):
    """One amount of a lot in the two matching methods, in one currency; a side is `None` when that method cannot value
    it in the target currency (a missing FX rate)."""

    code: CurrencyCode
    fifo: SafeDecimal | None = None
    lifo: SafeDecimal | None = None


class LotMethodsMismatchError(ValueError):
    """A field the matching method cannot change differs between the two methods: a reconstruction fault."""


def method_readings(response: LotsAnalysisMethodsResponse) -> dict[LotMatchingMethod, LotsAnalysisResponse]:
    """The analysis read flat in each method of `LOT_MATCHING_METHODS` (`LotsAnalysisMethodsResponse.reading`)."""
    return {method: response.reading(method) for method in LOT_MATCHING_METHODS}


def lot_sets_match(readings: MethodReadings) -> bool:
    """Whether the methods return the same lots, by the opening that identifies each."""
    lot_sets = [frozenset(lot.lot_id for lot in readings[method].lots or ()) for method in LOT_MATCHING_METHODS]
    return all(lot_set == lot_sets[0] for lot_set in lot_sets[1:])


def lot_sets_differ(readings: MethodReadings) -> bool:
    """Whether methods that both reconstructed their lots return different lots (`LOT_SET_MISMATCH`).

    A FAILED method withholds its lots (`lots=None`, J-12): its failure is its own codes, never a mismatch.
    """
    if any(readings[method].calculation_status == "FAILED" for method in LOT_MATCHING_METHODS):
        return False
    return not lot_sets_match(readings)


def reconstruction_status(readings: MethodReadings) -> LotAnalysisStatus:
    """The asset's lot reconstruction status: the worst of its methods, FAILED as well when their lots differ."""
    if lot_sets_differ(readings):
        return "FAILED"
    return max((readings[method].calculation_status for method in LOT_MATCHING_METHODS), key=_STATUS_SEVERITY.__getitem__)


def reconstruction_failure_codes(readings: MethodReadings) -> list[str]:
    """The sorted unique codes that failed any method of the asset (`analysis_failure_codes`), and `LOT_SET_MISMATCH`
    when methods that both reconstructed their lots return different ones."""
    codes = {code for method in LOT_MATCHING_METHODS for code in analysis_failure_codes(readings[method])}
    if lot_sets_differ(readings):
        codes.add(LOT_SET_MISMATCH)
    return sorted(codes)


def eligible_lot_methods(readings: MethodReadings, is_eligible: Callable[[LotSummarySchema], bool]) -> list[dict[LotMatchingMethod, LotSummarySchema]]:
    """The lots of the asset that are eligible in at least one method, each in every method, in the FIFO reading's order.

    A lot closed before the period in both methods stays out; closed in one method only, it stays in (EX-B1). The
    caller has checked `lot_sets_match`: a lot missing from one method raises `LotMethodsMismatchError`.
    """
    by_method = {method: {lot.lot_id: lot for lot in readings[method].lots or ()} for method in LOT_MATCHING_METHODS}
    eligible_ids = {lot_id for method in LOT_MATCHING_METHODS for lot_id, lot in by_method[method].items() if is_eligible(lot)}
    lots: list[dict[LotMatchingMethod, LotSummarySchema]] = []
    for lot in readings[LOT_MATCHING_METHODS[0]].lots or ():
        if lot.lot_id not in eligible_ids:
            continue
        if any(lot.lot_id not in by_method[method] for method in LOT_MATCHING_METHODS):
            raise LotMethodsMismatchError(f"lot {lot.lot_id} is missing from a matching method")
        lots.append({method: by_method[method][lot.lot_id] for method in LOT_MATCHING_METHODS})
    return lots


def pair_fields(
    readings: Mapping[LotMatchingMethod, Mapping[str, Any]],
    *,
    common: Collection[str],
    money: Collection[str] = (),
    currency_code: str | None = None,
) -> dict[str, Any]:
    """One public row from the same row read in each method: a `common` field once (it must be equal in both), a
    `money` field as a `MoneyPair` in `currency_code`, every other field as `{"fifo": …, "lifo": …}`.

    `readings` maps each method to its row's fields (`dict(model)` keeps nested models as they are). A money field is a
    `Currency` or `None` on each side.
    """
    fifo, lifo = (readings[method] for method in LOT_MATCHING_METHODS)
    if fifo.keys() != lifo.keys():
        raise LotMethodsMismatchError("the two method readings do not have the same fields")
    if money and currency_code is None:
        raise ValueError("pairing an amount needs its currency code")
    paired: dict[str, Any] = {}
    for name, fifo_value in fifo.items():
        lifo_value = lifo[name]
        if name in common:
            if fifo_value != lifo_value:
                raise LotMethodsMismatchError(f"{name} differs between FIFO and LIFO")
            paired[name] = fifo_value
        elif name in money:
            paired[name] = MoneyPair(code=currency_code, fifo=_amount(fifo_value, currency_code), lifo=_amount(lifo_value, currency_code))
        else:
            paired[name] = {"fifo": fifo_value, "lifo": lifo_value}
    return paired


def _amount(value: Currency | None, currency_code: str | None) -> SafeDecimal | None:
    if value is None:
        return None
    if value.code != currency_code:
        raise LotMethodsMismatchError(f"an amount in {value.code} cannot pair in {currency_code}")
    return value.amount


def any_side_none(values: Sequence[MoneyPair | Any]) -> bool:
    """Whether a paired amount, or a common one, is unknown in some method."""
    for value in values:
        if value is None:
            return True
        if isinstance(value, MoneyPair) and (value.fifo is None or value.lifo is None):
            return True
        if isinstance(value, MethodPair) and (value.fifo is None or value.lifo is None):
            return True
    return False
