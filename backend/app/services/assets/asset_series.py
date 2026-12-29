"""One asset's series of the price query, from plain values to the answer (EX-P7b).

``compute_asset_series`` builds it for an item with no conversion, event, comparison or sampling: the daily points, the
prepared series, the currency check, the stored carries, the indicators, then the cut to the asked range. It is a plain
function: no session, no database object, nothing global written, and nothing it takes or returns that cannot be pickled,
so it runs in a worker thread today and can run in a worker process. What it needs from the server (the rows, the holiday
table, the source capability) comes in its task.

The steps from the currency check to the cut, and the prepared series, are functions of their own: ``get_prices_bulk``
calls the same ones for the other items.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from datetime import date as date_type

from backend.app.schemas import SignalCadence, SignalDomain, SignalEventPoint, SignalExecutionContext, SignalPricePoint, SignalSourceCapability
from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.prices import FAPricePoint, FAPriceQueryItem, FAPriceQueryResult
from backend.app.services.assets.observed_prices import observe_native
from backend.app.services.assets.price_rows import PriceRow
from backend.app.services.fx.conversion_issues import split_fx_issues
from backend.app.services.market_series import mark_market_closed_carries, prepare_asset_series_set
from backend.app.services.signals.execution import SignalPreparedSeriesBundle, execute_signal_plan
from backend.app.services.signals.planning import SignalExecutionPlan
from backend.app.services.signals.service import SignalService


@dataclass(frozen=True, slots=True)
class AssetSeriesTask:
    """What ``compute_asset_series`` computes one asset's answer from: plain values only.

    ``request`` as the server resolved and cut it, ``load_start`` … ``load_end`` the days it loads, ``rows`` the stored
    rows of those days and ``seed`` the last one before them. ``source_capability`` is derived by the server, which holds
    the source plugins; it is read by the signals only.
    """

    request: FAPriceQueryItem
    load_start: date_type
    load_end: date_type
    rows: tuple[PriceRow, ...]
    seed: PriceRow | None
    market_holidays: frozenset[date_type]
    source_capability: SignalSourceCapability


def signal_context(request: FAPriceQueryItem) -> SignalExecutionContext:
    """The context a plan of ``request``'s signals is prepared in."""
    return SignalExecutionContext(
        domain=SignalDomain.ASSET,
        requested_range=request.date_range,
        cadence=SignalCadence.DAILY,
        source_reference=f"asset:{request.asset_id}",
        target_currency=request.target_currency,
    )


def series_target(request: FAPriceQueryItem, result: FAPriceQueryResult) -> str | None:
    """The currency a prepared series is in: the asked one, else the first one a point of the series has."""
    return request.target_currency or next((point.currency for point in result.prices if point.currency is not None), None)


def prepared_series_bundle(
    request: FAPriceQueryItem,
    result: FAPriceQueryResult,
    comparisons: Mapping[int, FAPriceQueryResult],
    plan: SignalExecutionPlan,
    load_range: tuple[date_type, date_type],
    target: str,
    market_holidays: AbstractSet[date_type],
) -> SignalPreparedSeriesBundle:
    """The series the signals of ``plan`` compute on: the asset's own, and one with each comparison asset."""
    prepared_range = DateRangeModel(start=load_range[0], end=load_range[1])
    primary_set = prepare_asset_series_set([result], requested_range=prepared_range, target_currency=target, market_holidays=market_holidays)
    series_sets = {None: primary_set}
    for comparison_asset_id in plan.comparison_asset_ids:
        if comparison_asset_id == request.asset_id:
            series_sets[comparison_asset_id] = primary_set
            continue
        series_sets[comparison_asset_id] = prepare_asset_series_set([result, comparisons[comparison_asset_id]], requested_range=prepared_range, target_currency=target, market_holidays=market_holidays)
    return SignalPreparedSeriesBundle(primary_asset_id=request.asset_id, series_sets=series_sets)


def signal_inputs(
    request: FAPriceQueryItem,
    result: FAPriceQueryResult,
    plan: SignalExecutionPlan,
    market_holidays: AbstractSet[date_type],
) -> tuple[list[SignalPricePoint], list[SignalEventPoint], bool]:
    """What the signals of ``result`` read: its prices and events, and whether the events the plan needs are loaded.

    A series of mixed currencies says so in ``result.errors``, and only its points in the asked currency are read.
    """
    target = request.target_currency
    price_currencies = {point.currency for point in result.prices if point.currency}
    currency_coherent = len(price_currencies) <= 1 and (not target or not price_currencies or price_currencies == {target})
    event_conversion_complete = not target or all(event.value.code == target for event in result.events)
    if not currency_coherent:
        currencies = ", ".join(sorted(price_currencies))
        result.errors.append("Technical signal computation excluded unconverted price dates because the series contains mixed currencies: " f"{currencies}")
    price_points: Iterable[FAPricePoint] = result.prices if currency_coherent else [point for point in result.prices if target and point.currency == target]
    # A stored weekend or holiday row repeating the close before it is a carry, not a quote: marked as
    # carried, it leaves the sessions the indicators compute on, exactly as it leaves the risk series.
    price_points = mark_market_closed_carries({point.date: point for point in price_points}, market_holidays).values()
    neutral_prices = [
        SignalPricePoint(
            date=point.date,
            open=point.open,
            high=point.high,
            low=point.low,
            close=point.close,
            volume=point.volume,
            backward_fill_info=point.backward_fill_info,
        )
        for point in price_points
    ]
    neutral_events = (
        [
            SignalEventPoint(
                date=event.date,
                type=event.type,
                value=event.value.amount,
                metadata={
                    "currency": event.value.code,
                    "notes": event.notes,
                    "id": event.id,
                    "is_auto": event.is_auto,
                },
            )
            for event in result.events
        ]
        if event_conversion_complete
        else []
    )
    return neutral_prices, neutral_events, plan.requires_events and event_conversion_complete


def cut_to_request(request: FAPriceQueryItem, result: FAPriceQueryResult) -> None:
    """Keep what the request asked for: its range of prices and events, or none of them."""
    start, end = request.date_range.start, request.date_range.end or request.date_range.start
    result.prices = [point for point in result.prices if start <= point.date <= end] if request.include_price else []
    if not request.include_price:
        result.sample_bounds = None
    result.events = [event for event in result.events if start <= event.date <= end] if request.include_events else []


def compute_asset_series(task: AssetSeriesTask) -> FAPriceQueryResult:
    """The answer of ``task.request``, computed from the task alone, in the thread that calls it."""
    request = task.request
    observed = observe_native(request.asset_id, task.rows, task.seed, task.load_start, task.load_end)
    plain_errors, fx_issues = split_fx_issues(observed.errors)
    result = FAPriceQueryResult(asset_id=request.asset_id, prices=observed.points(), errors=plain_errors, fx_issues=fx_issues)

    signal_service = SignalService()
    plan = signal_service.prepare_plan(request.signals, signal_context(request), request.annotation_requests)
    bundle = None
    target = series_target(request, result)
    if plan.requires_prepared_asset_series and target is not None:
        bundle = prepared_series_bundle(request, result, {}, plan, (task.load_start, task.load_end), target, task.market_holidays)
    if request.signals:
        prices, events, events_loaded = signal_inputs(request, result, plan, task.market_holidays)
        result.signals = execute_signal_plan(signal_service.annotation_service, plan, tuple(prices), tuple(events), events_loaded, bundle, task.source_capability)
    cut_to_request(request, result)
    return result
