from __future__ import annotations

import asyncio
import re
import sys
import weakref
from collections import defaultdict
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date as date_type
from datetime import timedelta
from decimal import Decimal
from typing import Any, Sequence

from pydantic_core import to_json
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Asset
from backend.app.schemas.common import DateSpan
from backend.app.schemas.portfolio.data_quality import DataQualityIssue, DataQualityReport, IssueCode, IssueDomain, IssueSeverity, StaleFxPair
from backend.app.schemas.portfolio.lots import LotAnalysisType, LotIncomeEventSchema, LotsAnalysisMetadata, LotsAnalysisMethodsResponse, LotsAnalysisResponse, LotsMethodAnalysis, LotTimelineEventSchema
from backend.app.schemas.wac import WACMissingPairInfo
from backend.app.services.financial_math import fx_rates
from backend.app.services.financial_math.average_cost import AverageCost
from backend.app.services.financial_math.fifo.engine import run_fifo_lot_engine
from backend.app.services.financial_math.fifo.models import (
    FifoEngineResult,
    FifoLot,
    FragmentInterval,
    LotClosure,
    LotMatchingMethod,
    RewardAllocation,
    fails_the_replay,
)
from backend.app.services.financial_math.lots.average_cost_lines import build_broker_wac_history, build_cumulative_wac_history
from backend.app.services.financial_math.lots.change_days import DayRange, analysis_event_dates, history_steps, lot_change_days, price_candidate_days
from backend.app.services.financial_math.lots.conversions import FxRateResolver, collect_fx_needs, needs_market_series
from backend.app.services.financial_math.lots.cost_basis import lot_cost_bases
from backend.app.services.financial_math.lots.economic_events import WithheldEconomics, extract_cost_outputs, extract_income_outputs, map_economic_groups, withheld_economics
from backend.app.services.financial_math.lots.histories import (
    build_market_price_history,
    build_return_history,
    build_value_history,
    drawn_average_cost,
    group_closures,
    group_fragments,
    with_change_ratios,
)
from backend.app.services.financial_math.lots.ownership import shared_economic_events, shared_engine_result
from backend.app.services.financial_math.lots.prices import last_day_without_observation
from backend.app.services.financial_math.lots.reward_groups import reward_lot_groups
from backend.app.services.financial_math.portfolio.data_quality import build_data_quality_report, load_configured_fx_pair_sets
from backend.app.services.portfolio.lots_analysis_inputs import LotsAnalysisInputs, LotsAnalysisLoadingMixin
from backend.app.services.portfolio.lots_analysis_rows import LotsAnalysisRowsMixin

# The analyses a FAILED replay still answers (J-12): the average-cost lines come from the transactions, and the market
# price line from the asset's prices (Y-30), not from the lots.
_REPLAY_FREE_ANALYSES = frozenset({LotAnalysisType.BROKER_WAC_HISTORY, LotAnalysisType.CUMULATIVE_WAC_HISTORY, LotAnalysisType.MARKET_PRICE_HISTORY})
# 78 Q: what reads the replay at the owner's share (``financial_math/lots/ownership.py``). The other analyses read pieces or
# rows the share does not reach yet; asked with the share they are refused, never answered whole beside shared figures.
_OWNERSHIP_SHARE_ANALYSES = frozenset({LotAnalysisType.LOT_SUMMARY}) | _REPLAY_FREE_ANALYSES


@dataclass(frozen=True, slots=True)
class _MethodReplay:
    """One matching method's replay of the scope (``LotsAnalysisService._replay``) and what derives from it without a
    rate: the lots, their fragments and closures, the economics withheld."""

    matching_method: LotMatchingMethod
    engine_result: FifoEngineResult
    failed: bool
    #: The analyses this replay answers: on FAILED only the replay-free ones (J-12).
    shown_analyses: list[LotAnalysisType]
    lots_by_id: dict[int, FifoLot]
    selected_ids: list[int]
    fragments_by_lot: dict[int, list[FragmentInterval]]
    closures_by_lot: dict[int, list[LotClosure]]
    withheld: WithheldEconomics
    income_by_lot: dict[int, Decimal]
    income_prefix_by_lot: dict[int, dict[date_type, Decimal]]
    income_events_payload: list[LotIncomeEventSchema]
    fees_by_lot: dict[int, Decimal]
    taxes_by_lot: dict[int, Decimal]
    fees_prefix_by_lot: dict[int, dict[date_type, Decimal]]
    taxes_prefix_by_lot: dict[int, dict[date_type, Decimal]]


#: One long calculation at a time in this process, as when it ran on the event loop: two together end no earlier, and the
#: other pages wait for both. By event loop, since an ``asyncio.Lock`` belongs to one; the app has a single loop.
_turns: weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock] = weakref.WeakKeyDictionary()

#: How long the calculation keeps Python to itself when another thread asks for it. A page asks tens of times, each time a
#: query comes back from the database's thread: at Python's 5 ms it waited 0.25 s, at half a millisecond 0.04 s. It is a
#: setting of the whole process: shortened during the calculation only, one at a time, then put back.
_SHORT_TURNS_S = 0.0005
#: Read once: a value read at each turn could be the short one of another loop's calculation, and would stay for good.
_USUAL_TURNS_S = sys.getswitchinterval()


@asynccontextmanager
async def _calculation_turn() -> AsyncIterator[None]:
    async with _turns.setdefault(asyncio.get_running_loop(), asyncio.Lock()):
        sys.setswitchinterval(min(_USUAL_TURNS_S, _SHORT_TURNS_S))
        try:
            yield
        finally:
            sys.setswitchinterval(_USUAL_TURNS_S)


def _as_rows(rows_of_each_lot: Iterator[list[Any]]) -> list[Any]:
    """A history as the rows of a response."""
    return [row for rows in rows_of_each_lot for row in rows]


class _WrittenHistories:
    """The histories of a response as JSON, each lot's rows written, and dropped, before the next lot's are made.

    A hundred lots make two hundred thousand rows: alive together they take half a gigabyte, and each time Python looks
    for abandoned objects it goes through them all, with every page stopped. The response holds an empty list in the place of
    each history; ``json`` puts the written rows there.
    """

    _EMPTY = re.compile(rb'"(?:value|return)_history":\[(?=\])')

    def __init__(self) -> None:
        self._written: list[bytes] = []

    def __call__(self, rows_of_each_lot: Iterator[list[Any]]) -> list[Any]:
        written = []
        for rows in rows_of_each_lot:
            if rows:
                written.append(to_json(rows, by_alias=True)[1:-1])
            del rows  # or the loop holds them while it makes the next ones
        self._written.append(b",".join(written))
        return []

    def json(self, response: LotsAnalysisMethodsResponse) -> bytes:
        """The bytes FastAPI writes for this response model with every row in it. A quote inside a text is written ``\\"``,
        so only a field can look like an empty history."""
        around = to_json(response, by_alias=True)
        places = list(self._EMPTY.finditer(around))
        if len(places) != len(self._written):
            # Not a ValueError: the endpoint answers that one with a 404
            raise RuntimeError(f"{len(self._written)} histories written, {len(places)} places for them")
        pieces, start = [], 0
        for place, written in zip(places, self._written, strict=True):
            pieces += [around[start : place.end()], written]
            start = place.end()
        return b"".join([*pieces, around[start:]])


class _ConfiguredFxPairs:
    """The configured and real-provider FX pairs a gap report classifies its missing rates with: read at most once per
    request, whatever the number of matching methods with a gap (D1b)."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._pairs: tuple[set[str], set[str]] | None = None

    async def read(self) -> tuple[set[str], set[str]]:
        if self._pairs is None:
            self._pairs = await load_configured_fx_pair_sets(self._db)
        return self._pairs


class LotsCalculation(LotsAnalysisRowsMixin):
    """The analysis once its rows and rates are read: the replays, then the answer. It has no session, so it reads nothing.

    ``LotsAnalysisService`` runs it in a worker thread (``_answer``): on the movements of a monthly plan of eight years
    it takes seconds, and on the event loop every other page would wait for its end (LA-1 of release 1.5). Of the rows it
    reads only the columns, loaded already.
    """

    def _replay(self, inputs: LotsAnalysisInputs, matching_method: LotMatchingMethod) -> _MethodReplay:
        """Replay the scope's lots in ``matching_method`` and derive what needs no rate: the lots, their fragments and
        closures, the economics withheld. Pure: no read, no rate."""
        asset = inputs.asset
        shares = inputs.ownership_shares
        # 78 Q: income and costs at the share of the broker that paid or charged them; the replay of the whole quantities
        # read at the share afterwards, piece by piece (``financial_math/lots/ownership.py``)
        income_events = inputs.income_events_input if shares is None else shared_economic_events(inputs.income_events_input, shares)
        cost_events = inputs.cost_events_input if shares is None else shared_economic_events(inputs.cost_events_input, shares)
        engine_result = run_fifo_lot_engine(
            transactions=[*inputs.engine_transactions, *inputs.late_legs],
            broker_shorting=inputs.broker_shorting,
            split_ratios_by_tx_id=inputs.split_ratios_by_tx_id,
            reference_price_lookup=inputs.reference_price_lookup,
            economic_events=[*income_events, *cost_events],
            target_currency=inputs.target_currency,
            replay_until=inputs.actual_to,
            matching_method=matching_method,
            reward_allocation=inputs.reward_allocation,
        )
        if shares is not None:
            engine_result = shared_engine_result(engine_result, shares)
        # J-12 (N81): a FAILED replay is unreliable as a whole, so no lot figure leaves the analysis: only the failure, the
        # row to fix, the average-cost lines and the market price line (Y-30), which do not come from the replay. From here
        # on only those analyses run.
        failed = engine_result.analysis_status == "FAILED"
        shown_analyses = [analysis for analysis in inputs.normalized_analyses if analysis in _REPLAY_FREE_ANALYSES] if failed else list(inputs.normalized_analyses)

        lots_by_id = {lot.lot_id: lot for lot in engine_result.lots}
        selected_ids = self._resolve_selected_lot_ids(inputs.selected_lot_ids, lots_by_id)
        fragments_by_lot = group_fragments(engine_result.fragment_intervals)
        closures_by_lot = group_closures(engine_result.closures)
        tx_by_id = {tx.id: tx for tx in inputs.transactions if tx.id is not None}
        withheld = withheld_economics(
            engine_result.economic_allocation_groups,
            unconvertible_event_ids=inputs.unconvertible_event_ids,
            unconvertible_trade_ids=inputs.unconvertible_trade_ids,
            trade_currency_by_id={tx_id: tx.currency or asset.currency for tx_id, tx in tx_by_id.items()},
        )

        income_by_lot, income_prefix_by_lot, income_events_payload = extract_income_outputs(engine_result, income_events, withheld)
        fees_by_lot, taxes_by_lot, fees_prefix_by_lot, taxes_prefix_by_lot = extract_cost_outputs(engine_result)
        return _MethodReplay(
            matching_method=matching_method,
            engine_result=engine_result,
            failed=failed,
            shown_analyses=shown_analyses,
            lots_by_id=lots_by_id,
            selected_ids=selected_ids,
            fragments_by_lot=fragments_by_lot,
            closures_by_lot=closures_by_lot,
            withheld=withheld,
            income_by_lot=income_by_lot,
            income_prefix_by_lot=income_prefix_by_lot,
            income_events_payload=income_events_payload,
            fees_by_lot=fees_by_lot,
            taxes_by_lot=taxes_by_lot,
            fees_prefix_by_lot=fees_prefix_by_lot,
            taxes_prefix_by_lot=taxes_prefix_by_lot,
        )

    @staticmethod
    def _event_dates(inputs: LotsAnalysisInputs, replay: _MethodReplay) -> set[date_type]:
        """The dates an input of a daily series changes on in ``replay``, other than the market price (D-P4)."""
        return analysis_event_dates(
            transactions=[*inputs.transactions, *inputs.late_legs, *inputs.income_transactions, *inputs.cost_transactions],
            engine_results=(replay.engine_result,),
            prefixes=(replay.income_prefix_by_lot, replay.fees_prefix_by_lot, replay.taxes_prefix_by_lot),
            withheld=replay.withheld,
            average_cost_lines=inputs.average_cost_lines.values(),
        )

    def _collect_fx_needs(self, inputs: LotsAnalysisInputs, replay: _MethodReplay, *, at_cost_until: date_type | None) -> None:
        """Ask the resolver of ``inputs`` every rate the sections of ``replay`` will convert (loaded at once, after every
        method has asked its own)."""
        fx_resolver = inputs.fx_resolver
        collect_fx_needs(
            fx_resolver=fx_resolver,
            analyses=replay.shown_analyses,
            lots_by_id=replay.lots_by_id,
            selected_ids=replay.selected_ids,
            transactions=inputs.transactions,
            price_series=inputs.price_series,
            prices=inputs.prices,
            fragments=replay.engine_result.fragment_intervals,
            events=replay.engine_result.classified_events,
            closures=replay.engine_result.closures,
            split_ratios_by_tx_id=inputs.split_ratios_by_tx_id,
            actual_to=inputs.actual_to,
            computed_from=inputs.computed_from,
            asset_currency=inputs.asset.currency,
        )
        if inputs.needs_income_alloc and not replay.failed and at_cost_until is not None:
            # Estimated-at-cost values the open portion at converted opening cost -> needs fx@opening.
            for lot in replay.lots_by_id.values():
                fx_resolver.need(lot.currency, lot.opening_date)

    @staticmethod
    def _at_cost_until(inputs: LotsAnalysisInputs) -> date_type | None:
        """A day with no observation on or before it — no quote, no BUY or SELL — values the open lots at cost, as the
        Dashboard values a holding (J-17). Those days run from the first transaction to the day before the first
        observation, or to the end when the asset has none: then the current price too is assumed at cost."""
        return last_day_without_observation(inputs.price_series, DayRange(inputs.computed_from, inputs.actual_to))

    def replays(self, inputs: LotsAnalysisInputs, matching_methods: Sequence[LotMatchingMethod]) -> list[_MethodReplay]:
        """Step 2, «replay»: one replay per matching method; the resolver of ``inputs`` is asked the rates they need."""
        at_cost_until = self._at_cost_until(inputs)
        replays = [self._replay(inputs, method) for method in matching_methods]
        for replay in replays:
            self._collect_fx_needs(inputs, replay, at_cost_until=at_cost_until)
        return replays

    def derive(  # noqa: C901 — TODO(P2-refactor): long orchestrator; extract per-analysis stage helpers
        self,
        inputs: LotsAnalysisInputs,
        replays: Sequence[_MethodReplay],
        keep_history: Callable[[Iterator[list[Any]]], list[Any]] = _as_rows,
    ) -> tuple[LotsAnalysisMethodsResponse, dict[LotMatchingMethod, list[WACMissingPairInfo]]]:
        """Step 3, «derive»: the common parts once and every other section once per method (project 69, D1b, D11;
        consultant's opinion on L3), and what each method could not convert, for the service to report.

        The rates the replays asked are loaded. The market price is converted once, on the base resolver, over the days
        both replays change on; each method then converts through its own read-only copy, which starts with the gaps
        recorded so far and keeps its own: a rate only one method asks degrades that method alone.

        ``keep_history`` takes the rows of a history lot by lot, value before return and method after method, and gives
        what the response holds of them.
        """
        asset_id = inputs.asset_id
        normalized_analyses = inputs.normalized_analyses
        target_currency = inputs.target_currency
        actual_to = inputs.actual_to
        computed_from = inputs.computed_from
        price_series = inputs.price_series
        fx_resolver = inputs.fx_resolver
        average_cost_lines = inputs.average_cost_lines

        display_from = inputs.date_from or computed_from
        # The days the histories cover: no row before the scope's first transaction, none past the end of the window.
        range_start = max(display_from, computed_from)
        at_cost_until = self._at_cost_until(inputs)

        # The common parts follow what the replays show: a FAILED replay shows only the replay-free analyses (J-12), so a
        # market series nobody shows is never valued and the report holds no gap of it. With one method, exactly its own.
        shown_by_any = [analysis for analysis in normalized_analyses if any(analysis in replay.shown_analyses for replay in replays)]
        # D-P4: no series is read on every calendar day. The days one of its inputs can change on are known without
        # walking the window: an observation (``AssetPriceSeries.observation_dates``), a rate step, an event, the end of
        # the days valued at cost, each with the day after it; everything between two of them repeats the day before.
        # The event dates of every replay are one grid: the same set in both methods (L3 test 4).
        event_dates: set[date_type] = set()
        for replay in replays:
            event_dates |= self._event_dates(inputs, replay)
        candidate_days = price_candidate_days(
            first=computed_from,
            last=actual_to,
            observation_dates=price_series.observation_dates,
            rate_days=fx_resolver.rate_change_days(),
            event_dates=event_dates,
            at_cost_until=at_cost_until,
        )
        # The histories read the price on each of them, the summary only the last day: value no other day, so the
        # report never holds the gap of a day nobody reads.
        daily_series = any(analysis in shown_by_any for analysis in (LotAnalysisType.VALUE_HISTORY, LotAnalysisType.RETURN_HISTORY, LotAnalysisType.MARKET_PRICE_HISTORY))
        active_price_dates = candidate_days if daily_series else ([actual_to] if LotAnalysisType.LOT_SUMMARY in shown_by_any else [])
        # Both the open-lot valuation (``market_prices`` -> value / return) and the chart price line
        # (``estimated_market_prices``: the lot-free market line of Y-30)
        # read the series built above. Each native mark is
        # converted to the target currency at *its own valuation date* (per-day FX, never frozen at the
        # observation date); ``None`` marks a day the resolver has no observation for (genuine MISSING),
        # or whose price cannot be converted: that day is not valued, never at the native price.
        # Downstream only a day with no observation on or before it (``at_cost_until``) falls back to cost.
        market_prices: dict[date_type, Decimal | None] = {}
        estimated_market_prices: dict[date_type, tuple[Decimal, bool]] = {}
        for index, current_date in enumerate(active_price_dates):
            mark = price_series.resolve(current_date)
            if mark.is_missing:
                market_prices[current_date] = None
                continue
            # The rate does not move before the next day read: a gap of the pair holds until then.
            held_through = active_price_dates[index + 1] - timedelta(days=1) if index + 1 < len(active_price_dates) else current_date
            converted = fx_resolver.convert_through(mark.unit_price, mark.currency, current_date, held_through)
            market_prices[current_date] = converted
            if converted is not None:
                estimated_market_prices[current_date] = (converted, mark.estimated)

        # L1a: the daily series are computed on the days one of their inputs changes, and each is given as steps
        # (``financial_math/lots/change_days.py``): the same figures, byte for byte, without computing every lot on every
        # day since the first transaction.
        change_days = lot_change_days(
            days=candidate_days,
            market_prices=market_prices,
            estimated_market_prices=estimated_market_prices,
            at_cost_until=at_cost_until,
            event_dates=event_dates,
        )

        market_price_history = None
        if LotAnalysisType.MARKET_PRICE_HISTORY in shown_by_any:
            market_price_history = with_change_ratios(
                history_steps(
                    build_market_price_history(estimated_market_prices=estimated_market_prices, history_dates=change_days, target_currency=target_currency),
                    key=lambda row: None,
                    change_days=change_days,
                    range_start=range_start,
                    range_end=actual_to,
                ),
                value=lambda point: point.market_price,
                key=lambda point: None,
            )

        broker_wac_history = None
        if LotAnalysisType.BROKER_WAC_HISTORY in shown_by_any:
            broker_wac_history = with_change_ratios(
                history_steps(
                    build_broker_wac_history(inputs.scope_broker_ids, average_cost_lines, change_days),
                    key=lambda row: row.broker_id,
                    change_days=change_days,
                    range_start=range_start,
                    range_end=actual_to,
                ),
                value=lambda point: drawn_average_cost(point.wac, point.pool_qty),
                key=lambda point: point.broker_id,
            )

        cumulative_wac_history = None
        if LotAnalysisType.CUMULATIVE_WAC_HISTORY in shown_by_any:
            cumulative_wac_history = with_change_ratios(
                history_steps(
                    build_cumulative_wac_history(average_cost_lines, change_days),
                    key=lambda row: None,
                    change_days=change_days,
                    range_start=range_start,
                    range_end=actual_to,
                ),
                value=lambda point: drawn_average_cost(point.wac, point.pool_qty),
                key=lambda point: None,
            )

        # The rates read on the last day of the analysis that are old: a notice, no value changes (CP-11a); on every
        # currency asked, by either method. The union may list in one block a pair read on the last day only by the other
        # method (opinion on L3, Q4: a copy shares the needs, so a per-method list would read the same union).
        stale_fx_pairs = fx_resolver.stale_pairs(actual_to)
        methods: dict[LotMatchingMethod, LotsMethodAnalysis] = {}
        conversion_gaps: dict[LotMatchingMethod, list[WACMissingPairInfo]] = {}
        for replay in replays:
            methods[replay.matching_method], conversion_gaps[replay.matching_method] = self._method_analysis(
                inputs,
                replay,
                fx_resolver=fx_resolver.read_only_copy(),
                market_prices=market_prices,
                estimated_market_prices=estimated_market_prices,
                change_days=change_days,
                at_cost_until=at_cost_until,
                display_from=display_from,
                range_start=range_start,
                stale_fx_pairs=stale_fx_pairs,
                keep_history=keep_history,
            )

        # The lots are the same in every method (L1): the selection resolved by the first is the selection of all (D12).
        selected_ids = replays[0].selected_ids
        response = LotsAnalysisMethodsResponse(
            asset_id=asset_id,
            target_currency=target_currency,
            quote_base_quantity=inputs.quote_base_quantity,
            calculation_metadata=LotsAnalysisMetadata(
                broker_ids=inputs.scope_broker_ids,
                selected_lot_ids=selected_ids if inputs.selected_lot_ids is not None else None,
                requested_analyses=normalized_analyses,
                matching_methods=[replay.matching_method for replay in replays],
                reward_allocation=inputs.reward_allocation,
                requested_date_from=inputs.date_from,
                requested_date_to=actual_to,
                computed_date_from=computed_from,
                computed_date_to=actual_to,
            ),
            range=DateSpan(start=range_start, end=actual_to) if range_start <= actual_to else None,
            market_price_history=market_price_history,
            broker_wac_history=broker_wac_history,
            cumulative_wac_history=cumulative_wac_history,
            methods=methods,
        )
        return response, conversion_gaps

    def _method_analysis(  # noqa: C901 — one block per analysis the replay shows, each behind its own type
        self,
        inputs: LotsAnalysisInputs,
        replay: _MethodReplay,
        *,
        fx_resolver: FxRateResolver,
        market_prices: dict[date_type, Decimal | None],
        estimated_market_prices: dict[date_type, tuple[Decimal, bool]],
        change_days: list[date_type],
        at_cost_until: date_type | None,
        display_from: date_type,
        range_start: date_type,
        stale_fx_pairs: list[StaleFxPair],
        keep_history: Callable[[Iterator[list[Any]]], list[Any]],
    ) -> tuple[LotsMethodAnalysis, list[WACMissingPairInfo]]:
        """One method's block: every section read from its replay, converted through ``fx_resolver`` (that method's
        read-only copy), its status, its replay's issues; and the conversions it could not make, those of the common
        parts included, which ``LotsAnalysisService._report_gaps`` adds to its data quality."""
        asset = inputs.asset
        asset_id = inputs.asset_id
        actual_to = inputs.actual_to
        computed_from = inputs.computed_from
        quote_base_quantity = inputs.quote_base_quantity
        price_series = inputs.price_series
        average_cost_lines = inputs.average_cost_lines
        engine_result = replay.engine_result
        shown_analyses = replay.shown_analyses
        failed = replay.failed
        lots_by_id = replay.lots_by_id
        selected_ids = replay.selected_ids
        fragments_by_lot = replay.fragments_by_lot
        closures_by_lot = replay.closures_by_lot
        withheld = replay.withheld
        income_prefix_by_lot = replay.income_prefix_by_lot
        fees_prefix_by_lot = replay.fees_prefix_by_lot
        taxes_prefix_by_lot = replay.taxes_prefix_by_lot

        # On FAILED the other engine issues speak of lots and of an eligibility the response withholds (J-12).
        engine_issues = [issue for issue in engine_result.issues if fails_the_replay(issue.code)] if failed else engine_result.issues
        dates_by_id = {tx.id: tx.date for tx in [*inputs.transactions, *inputs.late_legs] if tx.id is not None}
        data_quality = self._build_data_quality_report(engine_issues, engine_result.economic_allocation_groups, withheld, dates_by_id=dates_by_id)
        if at_cost_until is not None and needs_market_series(shown_analyses):
            # [computed_from, at_cost_until] has no observation (no quote, no BUY or SELL), so it is valued at
            # cost: the whole window when the asset has none. Surface it in the message so the user knows which
            # period is uncovered (per user feedback on delisted/matured titles).
            data_quality.issues.append(
                DataQualityIssue(
                    domain=IssueDomain.PORTFOLIO,
                    code=IssueCode.CURRENT_PRICE_ASSUMED_AT_COST,
                    severity=IssueSeverity.WARNING,
                    message_i18n_key="dataQuality.currentPriceAssumedAtCostRange",
                    message_params={"asset_id": asset_id, "date_from": computed_from.isoformat(), "date_to": at_cost_until.isoformat()},
                )
            )

        # EX-L1: what each lot's cost is, read on the rows as stored, for the summary and the histories alike
        cost_bases = lot_cost_bases(engine_result, inputs.transactions, asset_currency=asset.currency, split_linked_ids=inputs.split_ratios_by_tx_id.keys())

        lots = None
        if LotAnalysisType.LOT_SUMMARY in shown_analyses:
            lots = self._build_lot_summaries(
                engine_result=engine_result,
                lots_by_id=lots_by_id,
                selected_ids=selected_ids,
                fx_resolver=fx_resolver,
                market_prices=market_prices,
                price_series=price_series,
                closures_by_lot=closures_by_lot,
                income_by_lot=replay.income_by_lot,
                fees_by_lot=replay.fees_by_lot,
                taxes_by_lot=replay.taxes_by_lot,
                estimated_mode=at_cost_until == actual_to,
                quote_base_quantity=quote_base_quantity,
                analysis_end=actual_to,
                withheld=withheld,
                cost_bases=cost_bases,
            )

        gantt_segments = None
        if LotAnalysisType.GANTT_TOPOLOGY in shown_analyses:
            gantt_segments = self._build_gantt_segments(engine_result.fragment_intervals, selected_ids, lots_by_id, fx_resolver)

        # Event rows are built only when returned: the report holds no gap of a figure nobody asked for.
        lot_events: list[LotTimelineEventSchema] = []
        if LotAnalysisType.EVENT_HISTORY in shown_analyses:
            lot_events = self._build_lot_event_rows(
                engine_result=engine_result,
                selected_ids=selected_ids,
                fx_resolver=fx_resolver,
                lots_by_id=lots_by_id,
                boundary_legs=inputs.boundary.legs,
            )

        event_history = None
        if LotAnalysisType.EVENT_HISTORY in shown_analyses:
            event_history = lot_events

        value_history = None
        if LotAnalysisType.VALUE_HISTORY in shown_analyses:
            value_history = keep_history(
                history_steps(
                    build_value_history(
                        selected_ids=[lot_id],
                        lots_by_id=lots_by_id,
                        fragments_by_lot=fragments_by_lot,
                        closures_by_lot=closures_by_lot,
                        market_prices=market_prices,
                        history_dates=change_days,
                        fx_resolver=fx_resolver,
                        income_prefix_by_lot=income_prefix_by_lot,
                        fees_prefix_by_lot=fees_prefix_by_lot,
                        taxes_prefix_by_lot=taxes_prefix_by_lot,
                        at_cost_until=at_cost_until,
                        quote_base_quantity=quote_base_quantity,
                        withheld=withheld,
                        cost_bases=cost_bases,
                    ),
                    key=lambda row: row.lot_id,
                    change_days=change_days,
                    range_start=range_start,
                    range_end=actual_to,
                )
                for lot_id in selected_ids
            )

        return_history = None
        if LotAnalysisType.RETURN_HISTORY in shown_analyses:
            return_history = keep_history(
                history_steps(
                    build_return_history(
                        selected_ids=[lot_id],
                        lots_by_id=lots_by_id,
                        fragments_by_lot=fragments_by_lot,
                        market_prices=market_prices,
                        price_series=price_series,
                        fx_resolver=fx_resolver,
                        history_dates=change_days,
                        closures_by_lot=closures_by_lot,
                        income_prefix_by_lot=income_prefix_by_lot,
                        fees_prefix_by_lot=fees_prefix_by_lot,
                        taxes_prefix_by_lot=taxes_prefix_by_lot,
                        at_cost_until=at_cost_until,
                        quote_base_quantity=quote_base_quantity,
                        withheld=withheld,
                        cost_bases=cost_bases,
                    ),
                    key=lambda row: row.lot_id,
                    change_days=change_days,
                    range_start=range_start,
                    range_end=actual_to,
                )
                for lot_id in selected_ids
            )

        income_events = None
        if LotAnalysisType.INCOME_EVENTS in shown_analyses:
            # Only markers within the visualized window; events before display_from already
            # contributed to the opening state and would clutter the chart.
            income_events = [event for event in replay.income_events_payload if display_from <= event.date <= actual_to]

        economic_allocation_groups = None
        if LotAnalysisType.LOT_SUMMARY in shown_analyses and engine_result.economic_allocation_groups:
            economic_allocation_groups = map_economic_groups(engine_result.economic_allocation_groups, withheld)

        # Every builder has converted what it needed: what could not be converted is reported once, by the service
        conversion_gaps = fx_resolver.missing_pairs()
        data_quality.stale_fx_pairs = list(stale_fx_pairs)

        block = LotsMethodAnalysis(
            # A gap (a missing rate or cost basis) is isolable: DEGRADED.
            calculation_status=("DEGRADED" if engine_result.analysis_status == "COMPLETE" and (conversion_gaps or any(line.has_missing_report_fx or line.unknown_cost_movement_ids for line in average_cost_lines.values())) else engine_result.analysis_status),
            data_quality=data_quality,
            lots=lots,
            gantt_segments=gantt_segments,
            lot_events=event_history,
            value_history=value_history,
            return_history=return_history,
            income_events=income_events,
            reward_lot_groups=reward_lot_groups(lots) if lots is not None else None,
            economic_allocation_groups=economic_allocation_groups,
            asset_orphan_income=None if failed or "income" in withheld.orphan_unknown else engine_result.asset_orphan_income,
            asset_orphan_fees=None if failed or "fees" in withheld.orphan_unknown else engine_result.asset_orphan_fees,
            asset_orphan_taxes=None if failed or "taxes" in withheld.orphan_unknown else engine_result.asset_orphan_taxes,
        )
        return block, conversion_gaps

    def _resolve_selected_lot_ids(self, selected_lot_ids: list[int] | None, lots_by_id: dict[int, FifoLot]) -> list[int]:
        if selected_lot_ids is None:
            return list(lots_by_id)
        missing = [lot_id for lot_id in selected_lot_ids if lot_id not in lots_by_id]
        if missing:
            raise ValueError(f"Unknown lot ids requested: {missing}")
        return list(dict.fromkeys(selected_lot_ids))


class LotsAnalysisService(LotsAnalysisLoadingMixin, LotsCalculation):
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_lots_analysis(
        self,
        user_id: int,
        asset_id: int,
        broker_ids: list[int] | None,
        date_from: date_type | None,
        date_to: date_type | None,
        target_currency: str | None,
        selected_lot_ids: list[int] | None,
        requested_analyses: list[str | LotAnalysisType],
        matching_method: LotMatchingMethod = LotMatchingMethod.FIFO,
        *,
        apply_ownership_share: bool = False,
    ) -> LotsAnalysisResponse:
        """The analysis in one matching method, read flat (``LotsAnalysisMethodsResponse.reading``): the reading the Python
        callers keep. The AI Export reads it in FIFO (project 69, D7), at the owner's share outside the broker page (78 Q)."""
        response = await self.get_lots_analysis_methods(
            user_id=user_id,
            asset_id=asset_id,
            broker_ids=broker_ids,
            date_from=date_from,
            date_to=date_to,
            target_currency=target_currency,
            selected_lot_ids=selected_lot_ids,
            requested_analyses=requested_analyses,
            matching_methods=[matching_method],
            apply_ownership_share=apply_ownership_share,
        )
        return response.reading(matching_method)

    async def get_lots_analysis_methods(
        self,
        *,
        user_id: int,
        asset_id: int,
        broker_ids: list[int] | None,
        date_from: date_type | None,
        date_to: date_type | None,
        target_currency: str | None,
        selected_lot_ids: list[int] | None,
        requested_analyses: list[str | LotAnalysisType],
        matching_methods: Sequence[LotMatchingMethod] = (LotMatchingMethod.FIFO,),
        reward_allocation: RewardAllocation = RewardAllocation.OWN_LOT,
        apply_ownership_share: bool = False,
    ) -> LotsAnalysisMethodsResponse:
        """The analysis of one asset's lots in a broker scope, in every matching method asked (project 69, D1b, D11).

        ``read_lots_rows`` and ``_build_inputs`` read, once, what does not depend on the order in which outflows are matched
        to lots; ``_answer`` replays the lots once per method and answers the common parts once, each method in its own block.
        One asset is the case of ``get_assets_lots_analysis_methods`` with a single one.

        ``apply_ownership_share`` (78 Q, default False: every broker whole, as the lots page shows it) reads the replay at
        the share an owner counts of each broker, each piece at the share of the broker that holds it, as the positions do
        (J-43). Only the lot summary reads it: asked with another analysis that reads the replay, it is refused.
        """
        answers = await self.get_assets_lots_analysis_methods(
            user_id=user_id,
            asset_ids=[asset_id],
            broker_ids=broker_ids,
            date_from=date_from,
            date_to=date_to,
            target_currency=target_currency,
            selected_lot_ids=selected_lot_ids,
            requested_analyses=requested_analyses,
            matching_methods=matching_methods,
            reward_allocation=reward_allocation,
            apply_ownership_share=apply_ownership_share,
        )
        return answers[asset_id]

    async def get_lots_analysis_json(
        self,
        *,
        user_id: int,
        asset_id: int,
        broker_ids: list[int] | None,
        date_from: date_type | None,
        date_to: date_type | None,
        target_currency: str | None,
        selected_lot_ids: list[int] | None,
        requested_analyses: list[str | LotAnalysisType],
        matching_methods: Sequence[LotMatchingMethod] = (LotMatchingMethod.FIFO,),
        reward_allocation: RewardAllocation = RewardAllocation.OWN_LOT,
    ) -> bytes:
        """``get_lots_analysis_methods`` written as the endpoint sends it, off the event loop too: the histories of a hundred
        lots are tens of megabytes."""
        answers = await self._answers(
            as_json=True,
            user_id=user_id,
            asset_ids=[asset_id],
            broker_ids=broker_ids,
            date_from=date_from,
            date_to=date_to,
            target_currency=target_currency,
            selected_lot_ids=selected_lot_ids,
            requested_analyses=requested_analyses,
            matching_methods=matching_methods,
            reward_allocation=reward_allocation,
        )
        return answers[asset_id]

    async def get_assets_lots_analysis_methods(
        self,
        *,
        user_id: int,
        asset_ids: Sequence[int],
        broker_ids: list[int] | None,
        date_from: date_type | None,
        date_to: date_type | None,
        target_currency: str | None,
        selected_lot_ids: list[int] | None,
        requested_analyses: list[str | LotAnalysisType],
        matching_methods: Sequence[LotMatchingMethod] = (LotMatchingMethod.FIFO,),
        reward_allocation: RewardAllocation = RewardAllocation.OWN_LOT,
        apply_ownership_share: bool = False,
    ) -> dict[int, LotsAnalysisMethodsResponse]:
        """The analysis of each asset, in the order asked, as ``get_lots_analysis_methods`` answers it alone.

        The rows of every asset are read together, one read per kind (EX-P7d of release 1.5); only the rates stay a read of
        each asset that needs them. An asset that does not exist is refused when its turn comes.
        """
        return await self._answers(
            as_json=False,
            user_id=user_id,
            asset_ids=asset_ids,
            broker_ids=broker_ids,
            date_from=date_from,
            date_to=date_to,
            target_currency=target_currency,
            selected_lot_ids=selected_lot_ids,
            requested_analyses=requested_analyses,
            matching_methods=matching_methods,
            reward_allocation=reward_allocation,
            apply_ownership_share=apply_ownership_share,
        )

    async def _answers(
        self,
        *,
        as_json: bool,
        user_id: int,
        asset_ids: Sequence[int],
        broker_ids: list[int] | None,
        date_from: date_type | None,
        date_to: date_type | None,
        target_currency: str | None,
        selected_lot_ids: list[int] | None,
        requested_analyses: list[str | LotAnalysisType],
        matching_methods: Sequence[LotMatchingMethod],
        reward_allocation: RewardAllocation,
        apply_ownership_share: bool = False,
    ) -> dict[int, Any]:
        """The answer of each asset, in the order asked: the response, or its JSON."""
        normalized_analyses = [analysis if isinstance(analysis, LotAnalysisType) else LotAnalysisType(str(analysis)) for analysis in requested_analyses]
        if not normalized_analyses:
            raise ValueError("requested_analyses must not be empty")
        methods = [LotMatchingMethod(method) for method in matching_methods]
        if not methods:
            raise ValueError("matching_methods must not be empty")
        if len(set(methods)) != len(methods):
            raise ValueError("matching_methods must not repeat a method")
        if apply_ownership_share and (unread := sorted(set(normalized_analyses) - _OWNERSHIP_SHARE_ANALYSES)):
            raise ValueError(f"The ownership share is read by the lot summary only, not by {', '.join(unread)}")

        if not asset_ids:
            return {}
        rows = await self.read_lots_rows(
            user_id=user_id,
            asset_ids=asset_ids,
            broker_ids=broker_ids,
            date_to=date_to,
            target_currency=target_currency,
            normalized_analyses=normalized_analyses,
            apply_ownership_share=apply_ownership_share,
        )
        answers = {}
        for asset_id in asset_ids:
            if answers:
                # No read waits between two assets any more: the other requests get their turn here
                await asyncio.sleep(0)
            inputs = await self._build_inputs(
                rows,
                asset_id=asset_id,
                date_from=date_from,
                selected_lot_ids=selected_lot_ids,
                normalized_analyses=normalized_analyses,
                matching_methods=methods,
                reward_allocation=RewardAllocation(reward_allocation),
            )
            if isinstance(inputs, LotsAnalysisMethodsResponse):
                answers[asset_id] = to_json(inputs, by_alias=True) if as_json else inputs
            else:
                answers[asset_id] = await self._answer(inputs, methods, as_json=as_json)
        return answers

    async def _answer(self, inputs: LotsAnalysisInputs, matching_methods: Sequence[LotMatchingMethod], *, as_json: bool) -> LotsAnalysisMethodsResponse | bytes:
        """One asset's answer from its inputs: the reads on the event loop, the calculation in a worker thread.

        ``LotsCalculation`` is handed no session; between its two steps the rates the replays asked are read, after them
        the configured pairs of a conversion gap, at most once. ``to_thread`` copies the context, the Decimal context
        included. A request cancelled meanwhile leaves the thread to its end, its answer to nobody, and its turn to the next.
        """
        calculation, histories = LotsCalculation(), _WrittenHistories()
        replays = await asyncio.to_thread(calculation.replays, inputs, matching_methods)
        await inputs.fx_resolver.load(self.db)
        async with _calculation_turn():
            response, conversion_gaps = await asyncio.to_thread(calculation.derive, inputs, replays, histories if as_json else _as_rows)
            configured_pairs = _ConfiguredFxPairs(self.db)
            for method, block in response.methods.items():
                await self._report_gaps(block.data_quality, inputs.average_cost_lines, conversion_gaps[method], inputs.target_currency, inputs.asset, configured_pairs=configured_pairs)
            return await asyncio.to_thread(histories.json, response) if as_json else response

    async def _report_gaps(
        self,
        data_quality: DataQualityReport,
        lines: dict[int | str, AverageCost],
        conversion_gaps: Sequence[WACMissingPairInfo],
        target_currency: str,
        asset: Asset,
        *,
        configured_pairs: _ConfiguredFxPairs,
    ) -> None:
        """Put what the analysis could not compute in the data quality, as the portfolio banner does.

        Conversions that could not be made — by the average-cost lines and by every other figure of the
        analysis — become ``missing_fx_pairs`` (pair and dates, merged) and their FX issues; an
        acquisition without a known cost becomes a ``MISSING_COST_BASIS`` issue.
        """
        dates_by_pair: dict[str, set[date_type]] = defaultdict(set)
        spans_by_pair: dict[str, list[tuple[date_type, date_type]]] = defaultdict(list)
        for line in lines.values():
            for missing in line.missing:
                if missing.leg == "report":
                    dates_by_pair[missing.pair].update(missing.dates)
        for gap in conversion_gaps:
            dates_by_pair[gap.pair].update(gap.dates)
            spans_by_pair[gap.pair].extend((span.start, span.end) for span in gap.ranges)
        unknown_cost = any(line.unknown_cost_movement_ids for line in lines.values())
        if not dates_by_pair and not spans_by_pair and not unknown_cost:
            return
        # The movements' dates, and the valuation days with no rate as ranges (D-P4)
        missing_pairs = fx_rates.missing_pair_infos(dates_by_pair, spans_by_pair)
        configured_fx_pairs, real_provider_pairs = await configured_pairs.read() if missing_pairs else (set(), set())
        gap_report = build_data_quality_report(
            [],
            missing_fx_pairs_dto=missing_pairs or None,
            missing_cost_basis_assets=[(asset.id, asset.display_name)] if unknown_cost else None,
            configured_fx_pairs=configured_fx_pairs,
            real_provider_fx_pairs=real_provider_pairs,
        )
        data_quality.issues.extend(gap_report.issues)
        data_quality.missing_fx_pairs.extend(missing_pairs)


async def get_lots_analysis(
    session: AsyncSession,
    user_id: int,
    asset_id: int,
    broker_ids: list[int] | None,
    date_from: date_type | None,
    date_to: date_type | None,
    target_currency: str | None,
    selected_lot_ids: list[int] | None,
    requested_analyses: list[str | LotAnalysisType],
) -> LotsAnalysisResponse:
    return await LotsAnalysisService(session).get_lots_analysis(
        user_id=user_id,
        asset_id=asset_id,
        broker_ids=broker_ids,
        date_from=date_from,
        date_to=date_to,
        target_currency=target_currency,
        selected_lot_ids=selected_lot_ids,
        requested_analyses=requested_analyses,
    )


def analysis_failure_codes(response: LotsAnalysisResponse) -> list[str]:
    """The sorted unique codes of the issues that failed the replay of ``response`` (``fails_analysis``, J-12)."""
    issues = response.data_quality.issues if response.data_quality is not None else ()
    return sorted({str(issue.code) for issue in issues if issue.message_params.get("fails_analysis") is True})
