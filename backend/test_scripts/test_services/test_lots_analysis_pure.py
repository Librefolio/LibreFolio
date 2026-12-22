"""Pure-calculation tests for the lots analysis builders.

Isolation: PURE. The pure builders of the lots analysis live as plain functions
in ``backend/app/services/financial_math/lots/`` and are called directly. The
sync DTO builders that remain on ``LotsAnalysisService`` receive all of their
inputs as arguments and never touch ``self.db``, so they are still called on a
session-less ``LotsAnalysisService(db=None)``: no session, no server, no shared
row is read or written, so this unit can run beside anything.

Why these tests exist. The public entry point ``get_lots_analysis`` is covered
by the API/e2e suites, but only over the mock dataset, which contains a single
shape of portfolio: LONG lots, a dense daily price series, and plain BUY/SELL
transactions. Everything the builders do for the *other* shapes a real user
produces -- a SHORT position, an unlisted asset with no price history at all
(valued at cost), a gap in the price series, a manual ADJUSTMENT carrying a
cost-basis override, a share grant bought for zero -- was never executed. These are the branches pinned below.

Data doubles are built by hand from the FIFO engine's frozen dataclasses rather
than by running the engine, so each test states exactly the one situation it is
about and nothing else can drift into it.
"""

from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest

import backend.app.schemas.portfolio.lots as portfolio_module
import backend.app.services.financial_math.lots.conversions as conversions_module
import backend.app.services.financial_math.lots.histories as histories_module
import backend.app.services.financial_math.lots.prices as prices_module
import backend.app.services.portfolio.lots_analysis_service as lots_service_module
from backend.app.db.models import PriceHistory, Transaction, TransactionType
from backend.app.schemas.common import Currency
from backend.app.schemas.portfolio.data_quality import IssueCode, IssueSeverity
from backend.app.schemas.portfolio.lots import BrokerWACHistoryPoint, CumulativeWACHistoryPoint, LotAnalysisType, LotsAnalysisCommon, LotsAnalysisResponse, LotsMethodAnalysis, LotTimelineEventKind
from backend.app.schemas.wac import WACMissingPairInfo
from backend.app.services.financial_math.average_cost import (
    AverageCost,
    CostMovement,
    CostMovementKind,
    CostPosition,
    _ConversionRequest,
    _fold_average_costs,
    _ResolvedConversion,
)
from backend.app.services.financial_math.fifo import models as fifo_models
from backend.app.services.financial_math.fifo.engine import run_fifo_lot_engine
from backend.app.services.financial_math.fifo.models import EconomicAllocationGroup, FifoDataQualityIssue, FifoEngineResult, FifoEvent, FifoInputTransaction, FifoLot, FragmentInterval, LotClosure, LotMatchingMethod, RewardAllocation, RewardMerge
from backend.app.services.financial_math.lots.average_cost_lines import ALL_BROKERS, average_cost_points, build_broker_wac_history, build_cumulative_wac_history
from backend.app.services.financial_math.lots.conversions import FxRateResolver, collect_fx_needs
from backend.app.services.financial_math.lots.economic_events import build_cost_economic_events, build_engine_transactions, build_income_economic_events, withheld_economics
from backend.app.services.financial_math.lots.histories import (
    build_return_history,
    build_value_history,
    group_closures,
    group_fragments,
    known_cumulative_proceeds,
    known_realized_pnl,
    lot_history_end_date,
)
from backend.app.services.financial_math.lots.prices import opening_reference_price
from backend.app.services.financial_math.price_marks import AssetPriceSeries, ObservationKind, PriceObservation, build_asset_price_series
from backend.app.services.portfolio.lots_analysis_inputs import _rewards_at_no_cost
from backend.app.services.portfolio.lots_analysis_rows import _lot_opening_kinds, _parse_transfer_pair_id
from backend.app.services.portfolio.lots_analysis_service import LotsAnalysisService

# --------------------------------------------------------------------------- #
# Builders
# --------------------------------------------------------------------------- #

D = Decimal


def _svc() -> LotsAnalysisService:
    """The service with no session: only sync, argument-driven helpers are used."""
    return LotsAnalysisService(db=None)


def _resolver(target: str = "EUR", rates: dict | None = None) -> FxRateResolver:
    """An FxRateResolver with its rate table already populated.

    ``load()`` is the only async part of the resolver and the only part that
    needs a session; it merely fills ``_rates`` with one converted unit per
    (currency, date). Filling that table directly is what keeps this unit PURE.
    """
    resolver = FxRateResolver(target)
    for key, rate in (rates or {}).items():
        resolver._rates[key] = rate
    return resolver


def _lot(
    lot_id: int = 1,
    *,
    direction: str = "LONG",
    opening_date: date = date(2024, 1, 10),
    original_quantity: Decimal = D("100"),
    opening_unit_price: Decimal = D("10"),
    original_cost: Decimal = D("1000"),
    currency: str | None = "EUR",
    open_quantity: Decimal = D("100"),
    **kwargs,
) -> FifoLot:
    return FifoLot(
        lot_id=lot_id,
        asset_id=kwargs.pop("asset_id", 7),
        direction=direction,
        opening_transaction_id=kwargs.pop("opening_transaction_id", 100 + lot_id),
        opening_broker_id=kwargs.pop("opening_broker_id", 1),
        opening_date=opening_date,
        original_quantity=original_quantity,
        opening_unit_price=opening_unit_price,
        original_cost=original_cost,
        currency=currency,
        open_quantity=open_quantity,
        **kwargs,
    )


def _fragment(
    lot_id: int = 1,
    *,
    fragment_id: str = "frag-1",
    direction: str = "LONG",
    custody_type: str = "BROKER",
    quantity: Decimal = D("100"),
    unit_price: Decimal = D("10"),
    start_date: date = date(2024, 1, 10),
    broker_id: int | None = 1,
    end_date: date | None = None,
    **kwargs,
) -> FragmentInterval:
    return FragmentInterval(
        fragment_id=fragment_id,
        lot_id=lot_id,
        direction=direction,
        custody_type=custody_type,
        quantity=quantity,
        unit_price=unit_price,
        start_date=start_date,
        broker_id=broker_id,
        end_date=end_date,
        **kwargs,
    )


def _closure(
    lot_id: int = 1,
    *,
    transaction_id: int = 500,
    quantity: Decimal = D("40"),
    close_date: date = date(2024, 2, 1),
    close_reason: str = "SELL",
    fragment_id: str = "frag-1",
    open_unit_price: Decimal = D("10"),
    close_unit_price: Decimal = D("12"),
    realized_pnl: Decimal = D("80"),
    proceeds: Decimal = D("480"),
    close_currency: str | None = None,
) -> LotClosure:
    """A closure double; ``close_currency`` (CP-7a) is the currency of its close leg, None for the report currency.

    It is set only when named, so a double in the report currency builds the same LotClosure as before CP-7a.
    """
    closure = LotClosure(
        lot_id=lot_id,
        transaction_id=transaction_id,
        quantity=quantity,
        close_date=close_date,
        close_reason=close_reason,
        fragment_id=fragment_id,
        open_unit_price=open_unit_price,
        close_unit_price=close_unit_price,
        realized_pnl=realized_pnl,
        proceeds=proceeds,
    )
    return closure if close_currency is None else replace(closure, close_currency=close_currency)


def _tx(
    tx_id: int = 1,
    *,
    tx_type: TransactionType = TransactionType.BUY,
    tx_date: date = date(2024, 1, 10),
    quantity: Decimal = D("100"),
    amount: Decimal = D("-1000"),
    currency: str | None = "EUR",
    broker_id: int = 1,
    asset_id: int | None = 7,
    cost_basis_override: Decimal | None = None,
    cost_basis_currency: str | None = None,
) -> Transaction:
    """An in-memory Transaction row. Never added to a session."""
    return Transaction(
        id=tx_id,
        broker_id=broker_id,
        asset_id=asset_id,
        type=tx_type,
        date=tx_date,
        quantity=quantity,
        amount=amount,
        currency=currency,
        cost_basis_override=cost_basis_override,
        cost_basis_currency=cost_basis_currency,
    )


def _price(day: date, close: Decimal | None = D("11"), currency: str = "EUR") -> PriceHistory:
    return PriceHistory(asset_id=7, date=day, close=close, currency=currency)


def _quote(day: date, close: Decimal, currency: str = "EUR") -> PriceObservation:
    """A market close in the home's daily price series (financial_math.price_marks): what ``price_history`` holds that day."""
    return PriceObservation(date=day, unit_price=close, currency=currency, kind=ObservationKind.MARKET)


def _trade(day: date, unit_price: Decimal, currency: str = "EUR") -> PriceObservation:
    """A BUY or SELL price in the home's daily price series: the trade's amount over its quantity, in the trade's currency."""
    return PriceObservation(date=day, unit_price=unit_price, currency=currency, kind=ObservationKind.TRADE)


def _series(*observations: PriceObservation) -> AssetPriceSeries:
    """The asset's daily price series, which the lots read their prices and references from since CP-7b."""
    return AssetPriceSeries(list(observations))


def _engine_result(
    *,
    lots: list[FifoLot] | None = None,
    fragments: list[FragmentInterval] | None = None,
    closures: list[LotClosure] | None = None,
    events: list[FifoEvent] | None = None,
) -> FifoEngineResult:
    return FifoEngineResult(
        asset_id=7,
        classified_events=events or [],
        lots=lots or [],
        fragment_intervals=fragments or [],
        closures=closures or [],
        issues=[],
    )


def _days(start: date, count: int) -> list[date]:
    return [start + timedelta(days=offset) for offset in range(count)]


# --------------------------------------------------------------------------- #
# L1b — the resolver reads its rates as steps: the reader stubbed where ``conversions`` reads it
# --------------------------------------------------------------------------- #
#
# ``FxRateResolver.load`` asks ``unit_rate_steps`` (``fx/conversion.py``, imported by name into ``conversions``) for the
# windows of days its pending currencies need, once per load, and no longer asks ``convert_bulk``. The new names are
# read through ``conversions_module`` while a test runs (``raising=False`` when patched: before L1b the module does not
# read ``unit_rate_steps``), never imported at module level, so only the tests that use them fail and the file still
# collects. Each docstring says what HEAD does today.


class _FlatSteps:
    """A unit-rate reader in the shape of ``fx.conversion.UnitRateSteps`` with one rate from the first day of the calendar on:
    ``at`` answers it on any day (the resolver, not the reader, keeps to the days asked); None for no rate at all."""

    def __init__(self, rate: Decimal | None) -> None:
        self.rate = rate
        self.days = (date(1, 1, 1),) if rate is not None else ()
        self.values = (rate,) if rate is not None else ()

    def at(self, day: date) -> Decimal | None:
        return self.rate


def _stub_unit_rate_steps(monkeypatch, rates: dict[str, Decimal | None] | None = None, default: Decimal | None = D("1.25")) -> list[dict[tuple[str, str], list[tuple[date, date]]]]:
    """``conversions.unit_rate_steps`` replaced by a reader of one flat rate per source currency (``rates[source]``, else
    ``default``; None: no step), and the list it fills with the requests of each call, ``{(source, destination): windows}``.
    ``conversions.convert_bulk``, which ``load`` no longer asks, is replaced by a stub that refuses the call, so a ``load`` that
    still asks it fails on the spot instead of reaching a session. Both ``raising=False``: the first name is new in
    ``conversions`` and the second is dropped by the cure."""
    calls: list[dict[tuple[str, str], list[tuple[date, date]]]] = []

    async def unit_rate_steps(_session, requests):
        calls.append({pair: list(windows) for pair, windows in requests.items()})
        return {pair: _FlatSteps((rates or {}).get(pair[0], default)) for pair in requests}

    async def convert_bulk_refused(*_args, **_kwargs):
        raise AssertionError("FxRateResolver.load asked convert_bulk: it must read unit_rate_steps")

    monkeypatch.setattr(conversions_module, "unit_rate_steps", unit_rate_steps, raising=False)
    monkeypatch.setattr(conversions_module, "convert_bulk", convert_bulk_refused, raising=False)
    return calls


def _need_days(resolver: FxRateResolver):
    """``resolver.need_days``, read by name: before L1b it does not exist, and only the tests that call it fail."""
    need_days = getattr(resolver, "need_days", None)
    assert need_days is not None, "FxRateResolver has no need_days"
    return need_days


def _covered_days(windows: list[tuple[date, date]]) -> set[date]:
    """The days of ``windows`` (both ends included); a window that ends before it starts is a defect."""
    assert all(first <= last for first, last in windows), f"a window ends before it starts: {windows}"
    return {first + timedelta(days=offset) for first, last in windows for offset in range((last - first).days + 1)}


def _merged_windows(windows: list[tuple[date, date]]) -> list[tuple[date, date]]:
    """Ascending windows with the overlapping and touching ones joined: what they cover, without a set of days."""
    merged: list[tuple[date, date]] = []
    for first, last in sorted(windows):
        if merged and first <= merged[-1][1] + timedelta(days=1):
            merged[-1] = (merged[-1][0], max(merged[-1][1], last))
        else:
            merged.append((first, last))
    return merged


class _Asked:
    """What a resolver was asked, as single days (``need``: its ``_needs``) or as windows (``need_days``, L1b): a test of what
    ``collect_fx_needs`` asks reads it the same before and after the cure. Wrap the resolver before the call."""

    def __init__(self, resolver: FxRateResolver, monkeypatch) -> None:
        self.resolver = resolver
        self.windows: list[tuple[str, date, date]] = []
        original = getattr(resolver, "need_days", None)
        if original is not None:

            def recording(currency, first, last):
                self.windows.append((currency, first, last))
                return original(currency, first, last)

            monkeypatch.setattr(resolver, "need_days", recording)

    def covers(self, currency: str, day: date) -> bool:
        return (currency, day) in set(self.resolver._needs) or any(asked == currency and first <= day <= last for asked, first, last in self.windows)

    def currencies(self) -> set[str]:
        return {currency for currency, _day in self.resolver._needs} | {currency for currency, _first, _last in self.windows}


# --------------------------------------------------------------------------- #
# FxRateResolver
# --------------------------------------------------------------------------- #


class TestFxRateResolver:
    def test_convert_passes_none_through(self):
        """Callers hand it optional amounts (e.g. lot.original_cost may be absent)."""
        assert _resolver().convert(None, "USD", date(2024, 1, 1)) is None

    def test_convert_returns_none_when_no_rate_was_loaded_for_that_day(self):
        """FX for that date was never published, so the value is unknown, not zero."""
        assert _resolver("EUR").convert(D("100"), "USD", date(2024, 1, 1)) is None

    def test_convert_is_identity_for_the_target_currency(self):
        assert _resolver("EUR").convert(D("100"), "EUR", date(2024, 1, 1)) == D("100")

    def test_convert_is_identity_when_the_currency_is_unknown(self):
        assert _resolver("EUR").convert(D("100"), None, date(2024, 1, 1)) == D("100")

    def test_convert_applies_the_loaded_rate(self):
        resolver = _resolver("EUR", {("USD", date(2024, 1, 1)): D("0.9")})
        assert resolver.convert(D("100"), "USD", date(2024, 1, 1)) == D("90.0")

    def test_need_ignores_the_target_currency_and_deduplicates(self):
        resolver = _resolver("EUR")
        resolver.need("EUR", date(2024, 1, 1))
        resolver.need(None, date(2024, 1, 1))
        resolver.need("USD", date(2024, 1, 1))
        resolver.need("USD", date(2024, 1, 1))
        assert resolver._needs == [("USD", date(2024, 1, 1))]

    # -- CP-11a: a rate read from an old stored row is listed, the value stays ---- #

    @pytest.mark.asyncio
    async def test_stale_pairs_lists_a_rate_older_than_the_threshold_and_leaves_the_value(self, monkeypatch):
        """USD's last stored row is 8 days before the last day (stale, threshold 7), GBP's is 7 days before (not stale): only USD is listed,
        with its row and its age, and the amount converts as it did."""
        from backend.test_scripts.fx_steps_double import steps_double

        last = date(2026, 10, 28)
        row_of = {"USD": date(2026, 10, 20), "GBP": date(2026, 10, 21)}
        monkeypatch.setattr(conversions_module, "unit_rate_steps", steps_double(lambda source, _destination, day: min(day, row_of[source]), lambda _s, _d, _day: Decimal("0.9")))
        resolver = FxRateResolver("EUR")
        for currency in ("USD", "GBP", "EUR"):
            resolver.need_days(currency, last - timedelta(days=3), last)
        await resolver.load(None)

        stale = resolver.stale_pairs(last)

        assert [(item.pair, item.last_rate_date, item.stale_days) for item in stale] == [("USD/EUR", date(2026, 10, 20), 8)]
        assert resolver.convert(D("100"), "USD", last) == D("90.0")
        assert resolver.stale_pairs(date(2026, 10, 27)) == []  # USD is 7 days old on the 27th: not yet stale

    # -- B3a: a conversion that fails is recorded, never replaced ------------ #

    def test_missing_pairs_reports_each_failed_conversion_once_per_pair_and_date(self):
        """B3a: no USD or GBP rate was loaded, so these four conversions fail; each (pair, day) is reported once.

        Same "FROM/TO" pair as the average-cost gaps, dates ascending, entries ordered by pair:
        this is what the analysis merges into ``data_quality.missing_fx_pairs``.
        """
        resolver = _resolver("EUR")

        resolver.convert(D("100"), "USD", date(2024, 1, 12))
        resolver.convert(D("5"), "GBP", date(2024, 1, 11))
        resolver.convert(D("50"), "USD", date(2024, 1, 10))
        resolver.convert(D("7"), "USD", date(2024, 1, 12))  # same pair, same day: one date

        assert resolver.missing_pairs() == [
            WACMissingPairInfo(pair="GBP/EUR", dates=[date(2024, 1, 11)]),
            WACMissingPairInfo(pair="USD/EUR", dates=[date(2024, 1, 10), date(2024, 1, 12)]),
        ]

    def test_missing_pairs_ignores_identities_absent_amounts_and_successful_conversions(self):
        """B3a: only a conversion that was needed and could not be made is a gap.

        The target currency and an unknown or empty currency are identities, a None amount has
        nothing to convert, a loaded rate converts. The final miss, on a day the None amount
        already asked about, proves the resolver was recording all along.
        """
        resolver = _resolver("EUR", {("USD", date(2024, 1, 10)): D("0.9")})

        resolver.convert(D("100"), "EUR", date(2024, 1, 11))
        resolver.convert(D("100"), None, date(2024, 1, 11))
        resolver.convert(D("100"), "", date(2024, 1, 11))
        resolver.convert(None, "USD", date(2024, 1, 11))
        resolver.convert(D("100"), "USD", date(2024, 1, 10))
        assert resolver.missing_pairs() == []

        resolver.convert(D("100"), "USD", date(2024, 1, 11))
        assert resolver.missing_pairs() == [WACMissingPairInfo(pair="USD/EUR", dates=[date(2024, 1, 11)])]


# --------------------------------------------------------------------------- #
# _resolve_selected_lot_ids
# --------------------------------------------------------------------------- #


class TestResolveSelectedLotIds:
    def test_rejects_a_lot_id_that_does_not_exist(self):
        """The UI can hold a stale selection after the lots were recomputed."""
        with pytest.raises(ValueError, match="Unknown lot ids requested"):
            _svc()._resolve_selected_lot_ids([1, 99], {1: _lot(1)})

    def test_returns_every_lot_when_nothing_is_selected(self):
        """Insertion order is kept: the engine already yields lots oldest-first."""
        assert _svc()._resolve_selected_lot_ids(None, {2: _lot(2), 1: _lot(1)}) == [2, 1]

    def test_a_repeated_selection_is_deduplicated(self):
        assert _svc()._resolve_selected_lot_ids([1, 1, 2], {1: _lot(1), 2: _lot(2)}) == [1, 2]

    def test_keeps_only_the_selected_lots(self):
        assert _svc()._resolve_selected_lot_ids([2], {1: _lot(1), 2: _lot(2)}) == [2]


# --------------------------------------------------------------------------- #
# collect_fx_needs
# --------------------------------------------------------------------------- #


class TestCollectFxNeeds:
    def _call(self, resolver, **overrides):
        kwargs = {
            "fx_resolver": resolver,
            "analyses": [],
            "lots_by_id": {},
            "selected_ids": [],
            "transactions": [],
            "price_series": AssetPriceSeries([]),
            "prices": [],
            "fragments": [],
            "events": [],
            "closures": [],
            "split_ratios_by_tx_id": {},
            "actual_to": date(2024, 6, 1),
            "computed_from": date(2024, 1, 1),
            "asset_currency": "EUR",
        }
        kwargs.update(overrides)
        collect_fx_needs(**kwargs)

    def test_wac_analyses_ask_the_lots_resolver_for_no_rate(self):
        """The WAC lines convert through financial_math.average_cost, each acquisition at its own date.

        A BUY paid in USD and an ADJUSTMENT-in costed in USD both need a USD rate for the WAC
        lines; neither reaches this resolver, so it loads no rate the WAC lines never read. (Which
        currency an ADJUSTMENT-in is costed in is pinned by test_average_cost.py, U13/U16.)
        """
        resolver = _resolver("EUR")
        self._call(
            resolver,
            analyses=[LotAnalysisType.BROKER_WAC_HISTORY, LotAnalysisType.CUMULATIVE_WAC_HISTORY],
            transactions=[
                _tx(1, tx_type=TransactionType.BUY, quantity=D("10"), amount=D("-100"), currency="USD"),
                _tx(
                    2,
                    tx_type=TransactionType.ADJUSTMENT,
                    quantity=D("10"),
                    amount=D("0"),
                    currency="GBP",
                    cost_basis_override=D("5"),
                    cost_basis_currency="USD",
                ),
                _tx(3, tx_type=TransactionType.SELL, quantity=D("-5"), amount=D("60"), currency="USD"),
            ],
        )
        assert resolver._needs == []

    def test_lot_summary_skips_the_reference_price_when_none_can_be_resolved(self):
        """The lot carries a reference price but the asset's series has no observation at all."""
        resolver = _resolver("EUR")
        lot = _lot(1, currency="EUR", reference_unit_price=D("9"))
        self._call(
            resolver,
            analyses=[LotAnalysisType.LOT_SUMMARY],
            lots_by_id={1: lot},
            selected_ids=[1],
            price_series=AssetPriceSeries([]),
        )
        assert resolver._needs == []

    def test_gantt_ignores_a_fragment_of_an_unselected_lot(self):
        """The user narrowed the Gantt to one lot; the other lot's FX is not fetched."""
        resolver = _resolver("EUR")
        self._call(
            resolver,
            analyses=[LotAnalysisType.GANTT_TOPOLOGY],
            lots_by_id={1: _lot(1, currency="USD"), 2: _lot(2, currency="GBP")},
            selected_ids=[1],
            fragments=[_fragment(2, fragment_id="frag-2")],
        )
        assert resolver._needs == []

    def test_event_history_ignores_an_event_with_no_matching_transaction(self):
        """Engine-synthesised events (e.g. a split leg) carry an id with no Transaction row.

        Two events go in and only the one backed by a real transaction registers
        an FX need, which is what makes the skip observable rather than assumed.
        """
        resolver = _resolver("EUR")
        self._call(
            resolver,
            analyses=[LotAnalysisType.EVENT_HISTORY],
            events=[
                FifoEvent(kind="SPLIT", date=date(2024, 3, 1), transaction_id=999),
                FifoEvent(kind="BUY", date=date(2024, 3, 2), transaction_id=1),
            ],
            transactions=[_tx(1, currency="USD")],
        )
        assert resolver._needs == [("USD", date(2024, 3, 2))]

    def test_event_history_asks_the_opening_rate_of_a_lot_with_only_moves(self):
        """L4 (lane K8 of 1.5): each event row carries the lot's unit cost at the rate of its opening date. A selected lot
        whose rows are only a transfer or a split (no opening event, no closure in view) still asks that rate, or every
        row of it would report a rate the analysis never asked for as missing. An unselected lot asks nothing."""
        resolver = _resolver("EUR")
        self._call(
            resolver,
            analyses=[LotAnalysisType.EVENT_HISTORY],
            lots_by_id={1: _lot(1, currency="USD", opening_date=date(2024, 1, 10)), 2: _lot(2, currency="GBP")},
            selected_ids=[1],
            fragments=[_fragment(1, fragment_id="lot:1/transfer:5/transit", custody_type="IN_TRANSIT", broker_id=None), _fragment(2, fragment_id="frag-2")],
        )
        assert resolver._needs == [("USD", date(2024, 1, 10))]

    def test_event_history_ignores_a_closure_of_an_unselected_lot(self):
        resolver = _resolver("EUR")
        self._call(
            resolver,
            analyses=[LotAnalysisType.EVENT_HISTORY],
            lots_by_id={1: _lot(1, currency="USD"), 2: _lot(2, currency="GBP")},
            selected_ids=[1],
            closures=[_closure(2)],
        )
        assert resolver._needs == []

    def test_a_priced_adjustment_is_no_rate_the_market_series_reads(self, monkeypatch):
        """J-17: only BUY and SELL mark the asset, so the market series needs the currency a BUY was
        paid in on every day of the window, and never the cost-basis currency of an ADJUSTMENT — the
        adjustment carries a WAC, not a price, and leaves no mark to convert.

        Before J-17: the series also registered the ADJUSTMENT's cost-basis currency (GBP) on every day
        from 2024-01-01 to 2024-06-01, to convert the adjustment's mark.

        Read through ``_Asked``: the days are asked one by one (``need``) or as a window (``need_days``, L1b), the same.
        """
        resolver = _resolver("EUR")
        asked = _Asked(resolver, monkeypatch)
        self._call(
            resolver,
            analyses=[LotAnalysisType.MARKET_PRICE_HISTORY],
            transactions=[
                _tx(1, tx_type=TransactionType.BUY, quantity=D("10"), amount=D("-100"), currency="USD"),
                _tx(2, tx_type=TransactionType.ADJUSTMENT, tx_date=date(2024, 2, 1), quantity=D("10"), amount=D("0"), currency=None, cost_basis_override=D("5"), cost_basis_currency="GBP"),
            ],
        )
        assert all(asked.covers("USD", day) for day in (date(2024, 1, 1), date(2024, 3, 15), date(2024, 6, 1))), "guard: a BUY's currency is read on every day of the window"
        assert asked.currencies() == {"USD"}, f"currencies the market series asks: {sorted(asked.currencies())}"

    @pytest.mark.asyncio
    async def test_the_market_series_asks_its_currencies_as_windows_not_day_by_day(self, monkeypatch):
        """L1b: the market price line reads each mark's currency on every day from ``computed_from`` to ``actual_to``; over a
        ~20 000-day range (1950-01-01, 20 000 days) a BUY in USD and a close in GBP are two currencies, asked as two windows —
        ``need`` called at most 40 times, not one per day — and the next ``load`` hands ``unit_rate_steps`` those two
        currencies over exactly [computed_from, actual_to] (the reader stubbed).

        Today: ``need`` is called 40 000 times, one per currency per day; the windows are never asked.
        """
        computed_from = date(1950, 1, 1)
        actual_to = computed_from + timedelta(days=19_999)
        resolver = _resolver("EUR")
        needs: list[str] = []
        original_need = resolver.need

        def counting_need(currency, day):
            needs.append(currency)
            original_need(currency, day)

        monkeypatch.setattr(resolver, "need", counting_need)
        self._call(
            resolver,
            analyses=[LotAnalysisType.MARKET_PRICE_HISTORY],
            transactions=[_tx(1, tx_type=TransactionType.BUY, tx_date=computed_from, quantity=D("10"), amount=D("-100"), currency="USD")],
            prices=[_price(date(1950, 3, 1), D("11"), "GBP")],
            computed_from=computed_from,
            actual_to=actual_to,
        )
        assert len(needs) <= 40, f"{len(needs)} need() calls for 2 market currencies over {(actual_to - computed_from).days + 1} days; the cure asks them as windows"

        calls = _stub_unit_rate_steps(monkeypatch)
        await resolver.load(None)

        assert len(calls) == 1, f"one load, one unit_rate_steps call; got {len(calls)}"
        assert {pair: _merged_windows(windows) for pair, windows in calls[0].items()} == {("USD", "EUR"): [(computed_from, actual_to)], ("GBP", "EUR"): [(computed_from, actual_to)]}


# --------------------------------------------------------------------------- #
# Average-cost lines -> WAC history points
# --------------------------------------------------------------------------- #
#
# The WAC lines are financial_math.average_cost lines: one per broker and one for every broker
# together (keyed ALL_BROKERS), built by _compute_average_cost_lines with a single
# compute_average_costs call. Here the lines come from the same pure fold, _fold_average_costs,
# with the conversions it would have received already resolved -- which keeps this unit PURE.


def _acquired(day: date, quantity: str, paid: str, currency: str = "EUR") -> CostMovement:
    return CostMovement(movement_id=None, transaction_type="BUY", date=day, kind=CostMovementKind.ACQUISITION, quantity=D(quantity), cost_amount=D(paid), cost_currency=currency)


def _sold(day: date, quantity: str) -> CostMovement:
    return CostMovement(movement_id=None, transaction_type="SELL", date=day, kind=CostMovementKind.REDUCTION, quantity=D(quantity))


def _line(key, *movements: CostMovement, resolved: dict | None = None) -> AverageCost:
    """The EUR line of an EUR asset folded from ``movements`` (in this order), as the lots page builds it.

    ``resolved`` answers the conversion requests; a request it lacks is a missing conversion, as
    a convert_bulk without that rate would report it -- never a zero.
    """
    position = CostPosition(key=key, asset_currency="EUR", movements=movements)
    return _fold_average_costs([position], report_currency="EUR", asset_leg=False, resolved=resolved or {})[key]


class TestAverageCostPoints:
    """``average_cost_points``: (date, WAC, pool quantity) for each history date, read off one line."""

    def test_a_line_without_movements_has_no_point(self):
        """A broker in scope that never traded this asset must not emit flat-zero points."""
        assert average_cost_points(_line(1), _days(date(2024, 1, 1), 3)) == []

    def test_dates_before_the_first_movement_have_no_point(self):
        """The pool does not exist yet, so there is no average cost to report."""
        line = _line(1, _acquired(date(2024, 1, 3), "10", "50"))

        points = average_cost_points(line, _days(date(2024, 1, 1), 4))

        assert points == [(date(2024, 1, 3), D("5"), D("10")), (date(2024, 1, 4), D("5"), D("10"))]

    def test_each_point_is_the_pool_after_the_last_movement_on_or_before_its_date(self):
        """10 for 50, then on one day 10 for 150 and a sale of 5 (purchase first): 5 → 10 per unit, 10 → 15 units."""
        line = _line(1, _acquired(date(2024, 1, 1), "10", "50"), _sold(date(2024, 1, 3), "-5"), _acquired(date(2024, 1, 3), "10", "150"))

        points = average_cost_points(line, _days(date(2024, 1, 1), 4))

        assert points == [
            (date(2024, 1, 1), D("5"), D("10")),
            (date(2024, 1, 2), D("5"), D("10")),
            (date(2024, 1, 3), D("10"), D("15")),
            (date(2024, 1, 4), D("10"), D("15")),
        ]

    def test_an_acquisition_counts_at_its_cost_in_the_report_currency(self):
        """10 for 110 EUR, then 10 paid 100 USD that the FX service turned into 90 EUR on that day: 200 EUR for 20."""
        paid_in_usd = _acquired(date(2024, 1, 2), "10", "100", "USD")
        resolved = {_ConversionRequest("USD", "EUR", date(2024, 1, 2), D("100")): _ResolvedConversion(amount=D("90"), rate_date=date(2024, 1, 2))}
        line = _line(1, _acquired(date(2024, 1, 1), "10", "110"), paid_in_usd, resolved=resolved)

        points = average_cost_points(line, _days(date(2024, 1, 1), 2))

        assert points == [(date(2024, 1, 1), D("11"), D("10")), (date(2024, 1, 2), D("10"), D("20"))]

    def test_a_day_whose_pool_lacks_part_of_its_cost_has_no_point_until_the_pool_empties(self):
        """No rate for the MGA purchase: from it until the pool empties the line draws nothing, not a wrong average."""
        line = _line(
            1,
            _acquired(date(2024, 1, 1), "10", "100"),
            _acquired(date(2024, 1, 3), "10", "5000", "MGA"),  # nothing resolves it: a missing conversion
            _sold(date(2024, 1, 5), "-20"),
            _acquired(date(2024, 1, 7), "4", "60"),
        )
        assert line.has_missing_report_fx, "precondition: the fold reports the MGA purchase as unconverted"

        points = average_cost_points(line, _days(date(2024, 1, 1), 8))

        assert points == [
            (date(2024, 1, 1), D("10"), D("10")),
            (date(2024, 1, 2), D("10"), D("10")),
            (date(2024, 1, 5), D("0"), D("0")),
            (date(2024, 1, 6), D("0"), D("0")),
            (date(2024, 1, 7), D("15"), D("4")),
            (date(2024, 1, 8), D("15"), D("4")),
        ]


# --------------------------------------------------------------------------- #
# _build_lot_summaries
# --------------------------------------------------------------------------- #


class TestBuildLotSummaries:
    def _call(self, **overrides):
        lot = overrides.pop("lot", _lot(1))
        kwargs = {
            "engine_result": _engine_result(lots=[lot], fragments=[_fragment(1)]),
            "lots_by_id": {1: lot},
            "selected_ids": [1],
            "fx_resolver": _resolver("EUR"),
            "market_prices": {date(2024, 2, 1): D("12")},
            "price_series": _series(_quote(date(2024, 1, 10), D("10"))),
            "closures_by_lot": {},
            "income_by_lot": {},
            "fees_by_lot": {},
            "taxes_by_lot": {},
            "estimated_mode": False,
            "quote_base_quantity": 1,
            "analysis_end": date(2024, 3, 1),
        }
        kwargs.update(overrides)
        return _svc()._build_lot_summaries(**kwargs)[0]

    def test_a_short_lot_values_its_proceeds_less_its_buy_backs_and_its_open_position(self):
        """Shorting: the money came in first, the buy-backs paid part of it out, and the open leg is a liability.

        100 sold short at 15: 1500 of proceeds, the lot's own (the sale happened at opening). 40 bought back at 12: 480,
        the cover's cost — its proceeds field, 900 here, is never read. 60 still open at 12: 720. Total value = pnl =
        1500 − 480 − 720 = 300, i.e. 100 × (15 − 12). R10 (CP-7a). Before it the buy-back was never subtracted: total
        value and pnl 1500 − 720 = 780. (The double used to keep its open quantity at 100 beside a cover of 40, which
        that formula could not see.)
        """
        lot = _lot(1, direction="SHORT", opening_unit_price=D("15"), original_cost=D("1500"), open_quantity=D("60"), cumulative_proceeds=D("1500"))
        cover = _closure(1, quantity=D("40"), close_reason="BUY", open_unit_price=D("15"), close_unit_price=D("12"), realized_pnl=D("120"), proceeds=D("900"))
        row = self._call(lot=lot, closures_by_lot={1: [cover]})
        # open_value = 60 * 12 = 720; 1500 of proceeds less 480 paid for the cover -> total 300, and pnl == total.
        assert (row.open_value, row.total_value, row.pnl) == (D("720"), D("300"), D("300"))

    def test_a_lot_opened_at_zero_reports_no_relative_return(self):
        """A free grant has no reference price, so "x% versus entry" is undefined."""
        row = self._call(lot=_lot(1, opening_unit_price=D("0"), original_cost=D("0")))
        assert row.relative_return is None

    def test_an_unpriced_asset_falls_back_to_valuing_the_lot_at_cost(self):
        row = self._call(market_prices={}, estimated_mode=True)
        assert (row.value_source, row.open_value, row.market_pnl) == ("ESTIMATED_AT_COST", D("1000"), D("0"))

    def test_an_unpriced_short_lot_reports_no_value_at_all(self):
        """Valuing a short at cost would invert the sign, so the service refuses to guess."""
        row = self._call(lot=_lot(1, direction="SHORT"), market_prices={}, estimated_mode=True)
        assert (row.value_source, row.open_value, row.total_value, row.pnl) == (None, None, None, None)

    def test_an_unvalued_lot_reports_no_total_pnl_and_no_returns(self):
        row = self._call(market_prices={}, estimated_mode=False)
        assert (row.total_pnl, row.total_return, row.net_total_pnl, row.net_total_return, row.annualized_return) == (None, None, None, None, None)

    def test_an_unvalued_lot_still_reports_its_cash_yield(self):
        """Income actually landed in the account; it does not depend on a market price."""
        row = self._call(market_prices={}, estimated_mode=False, income_by_lot={1: D("50")})
        assert row.cash_yield == D("0.05")

    def test_a_lot_with_a_zero_opening_value_reports_no_cash_yield(self):
        row = self._call(lot=_lot(1, original_cost=D("0"), opening_unit_price=D("0")), income_by_lot={1: D("50")})
        assert (row.cash_yield, row.total_return) == (None, None)

    def test_a_closed_lot_reports_its_last_closure_date(self):
        row = self._call(
            lot=_lot(1, open_quantity=D("0")),
            closures_by_lot={1: [_closure(1, close_date=date(2024, 2, 1)), _closure(1, close_date=date(2024, 2, 20))]},
        )
        assert row.closing_date == date(2024, 2, 20)

    def test_a_lot_with_no_open_quantity_and_no_closures_has_no_closing_date(self):
        """Defensive shape of the same branch: nothing to take a max() over."""
        assert self._call(lot=_lot(1, open_quantity=D("0")), closures_by_lot={}).closing_date is None

    def test_a_priced_long_lot_reports_market_value_and_relative_return(self):
        row = self._call()
        assert (row.value_source, row.open_value, row.pnl, row.relative_return) == ("MARKET_PRICE", D("1200"), D("200"), D("0.2"))

    def test_fees_and_taxes_are_subtracted_from_the_net_figures(self):
        row = self._call(fees_by_lot={1: D("10")}, taxes_by_lot={1: D("15")})
        assert row.net_total_pnl == row.total_pnl - D("25")

    # -- B3a: a figure that needs a missing conversion is None --------------- #

    def test_a_lot_whose_cost_cannot_be_converted_keeps_its_market_value_but_reports_no_pnl_or_return(self):
        """B3a: a USD lot with no USD rate at its opening date; the latest price is known in EUR.

        What the lot is worth today is known (100 × 12 EUR); what it cost in EUR is not, so every
        figure measured against that cost is unknown. The native fallback took 1000 USD for the
        opening value and 0 for the cost in the P&L: pnl 1200, return 125%, yield 5%.
        """
        row = self._call(lot=_lot(1, currency="USD"), income_by_lot={1: D("50")})

        assert (row.value_source, row.open_value) == ("MARKET_PRICE", D("1200"))
        derived = ("pnl", "market_pnl", "total_pnl", "total_return", "cash_yield", "net_total_pnl", "net_total_return", "annualized_return")
        assert {name: getattr(row, name) for name in derived} == dict.fromkeys(derived)

    def test_an_unpriced_lot_whose_cost_cannot_be_converted_is_not_valued_at_cost(self):
        """B3a: ESTIMATED_AT_COST values the open quantity at its cost in EUR; without a USD rate there is none.

        With the rate the same lot is valued at cost (the control, 1000 USD at 0.5); without it the
        native fallback valued it at 1000 "EUR".
        """
        lot = _lot(1, currency="USD")
        with_rate = self._call(lot=lot, market_prices={}, estimated_mode=True, fx_resolver=_resolver("EUR", {("USD", date(2024, 1, 10)): D("0.5")}))
        assert (with_rate.value_source, with_rate.open_value) == ("ESTIMATED_AT_COST", D("500"))

        row = self._call(lot=lot, market_prices={}, estimated_mode=True)

        assert (row.value_source, row.open_value, row.pnl) == (None, None, None)

    # -- B3b: a base field is its conversion, or nothing ---------------------- #

    @staticmethod
    def _sold_twice() -> list[LotClosure]:
        """40 of the 100 units sold in two halves, in USD, 20 on 20 Jan and 20 on 1 Feb: 240 USD of proceeds and 40 of native gain each."""
        return [
            _closure(1, transaction_id=500, quantity=D("20"), close_date=date(2024, 1, 20), realized_pnl=D("40"), proceeds=D("240"), close_currency="USD"),
            _closure(1, transaction_id=501, quantity=D("20"), close_date=date(2024, 2, 1), realized_pnl=D("40"), proceeds=D("240"), close_currency="USD"),
        ]

    def test_with_every_rate_the_base_fields_are_the_converted_amounts(self):
        """B3b control: a USD lot whose opening and both sales have a USD rate (0.5, 0.5, 0.6).

        The cost and unit price at the opening rate (1000 × 0.5, 10 × 0.5), the proceeds each at their sale's rate
        (240 × 0.5 + 240 × 0.6). The realized P&L since CP-7a (decision 26): each sale's proceeds at its rate less the cost
        of its 20 units at the opening rate, (120 − 100) + (144 − 100) = 64. Before CP-7a: 44 = 40 × 0.5 + 40 × 0.6, each
        sale's native gain at the sale's rate.
        """
        rates = {("USD", date(2024, 1, 10)): D("0.5"), ("USD", date(2024, 1, 20)): D("0.5"), ("USD", date(2024, 2, 1)): D("0.6")}
        row = self._call(lot=_lot(1, currency="USD", open_quantity=D("60")), closures_by_lot={1: self._sold_twice()}, fx_resolver=_resolver("EUR", rates))

        assert (row.original_cost, row.opening_unit_price, row.realized_pnl, row.cumulative_proceeds) == (D("500"), D("5"), D("64"), D("264"))

    def test_the_cost_of_a_lot_without_a_rate_at_its_opening_is_unknown(self):
        """B3b: a USD lot with no USD rate at its opening date, analysed in EUR.

        original_cost and opening_unit_price are the cost in EUR at the opening date; without that rate
        they are unknown. Today the required fields carry the native 1000 and 10 USD as if they were euros.
        """
        row = self._call(lot=_lot(1, currency="USD"))

        assert (row.original_cost, row.opening_unit_price) == (None, None)

    def test_the_realized_figures_of_a_long_lot_with_a_sale_without_a_rate_are_unknown(self):
        """B3b: the same USD lot, costed at 0.5; its first sale (20 Jan) has a rate, its second (1 Feb) has none.

        realized_pnl and cumulative_proceeds need every sale in EUR, so they are unknown -- neither the
        known half alone nor, as today, the known half plus the native USD of the other (20 + 40, 120 + 240).
        """
        rates = {("USD", date(2024, 1, 10)): D("0.5"), ("USD", date(2024, 1, 20)): D("0.5")}
        row = self._call(lot=_lot(1, currency="USD", open_quantity=D("60")), closures_by_lot={1: self._sold_twice()}, fx_resolver=_resolver("EUR", rates))

        assert (row.original_cost, row.opening_unit_price) == (D("500"), D("5"))
        assert (row.realized_pnl, row.cumulative_proceeds) == (None, None)

    def test_the_proceeds_of_a_short_lot_without_a_rate_at_its_opening_are_unknown(self):
        """B3b: a USD short that sold 1500 USD at its opening, a day without a USD rate; its cover (1 Feb, in USD) has one.

        A short's proceeds arrived at its opening, so they are converted there: unknown, never 1500 "EUR".
        Its realized P&L is unknown too since CP-7a: the opening sale is one of its legs (40 × 10 at the opening
        rate, less the cover's 40 × 12 at 0.5). Before CP-7a: −40 = −80 × 0.5, the cover's rate only.
        """
        lot = _lot(1, direction="SHORT", currency="USD", open_quantity=D("60"), cumulative_proceeds=D("1500"))
        cover = _closure(1, quantity=D("40"), close_reason="BUY", realized_pnl=D("-80"), proceeds=D("0"), close_currency="USD")
        row = self._call(lot=lot, closures_by_lot={1: [cover]}, fx_resolver=_resolver("EUR", {("USD", date(2024, 2, 1)): D("0.5")}))

        assert (row.realized_pnl, row.cumulative_proceeds) == (None, None)

    # -- CP-7a, T-B6: a reference price that cannot be converted has no source -- #

    @pytest.mark.parametrize(
        ("lot_currency", "quote", "expected"),
        [
            pytest.param("USD", None, (None, None), id="its-own-price-in-USD-without-a-rate"),
            pytest.param("EUR", ("9", "USD"), (None, None), id="a-quote-in-USD-without-a-rate"),
            pytest.param("EUR", None, (D("10"), "exact"), id="GUARD-its-own-price-in-EUR"),
        ],
    )
    def test_a_reference_price_without_a_rate_has_no_source(self, lot_currency, quote, expected):
        """R8, T-B6: (reference_unit_price, reference_price_source) of the summary, no USD rate anywhere: no price, no source.

        The return history already reads it so (histories.py, build_return_history). Before CP-7a the source stayed beside
        the missing price: (None, "exact") for the lot's own USD price, (None, "fallback") for a quote in USD found on 8 Jan.
        GUARD: a reference that converts keeps its source. CP-7b moved it to the asset's price series (the quote of 8 Jan
        is now a market observation, the reference dated the opening day, 10 Jan): without any USD rate, the same values.
        """
        if quote is None:
            lot, series = _lot(1, currency=lot_currency), AssetPriceSeries([])
        else:
            lot = _lot(1, currency=lot_currency, reference_unit_price=D(quote[0]), reference_price_source="fallback")
            series = _series(_quote(date(2024, 1, 8), D(quote[0]), quote[1]))

        row = self._call(lot=lot, price_series=series)

        assert (row.reference_unit_price, row.reference_price_source) == expected


# --------------------------------------------------------------------------- #
# build_value_history / build_return_history
# --------------------------------------------------------------------------- #


class TestBuildValueAndReturnHistory:
    """Both builders share the same market_price-is-None ladder, so both are pinned.

    CP-7b: ``estimated_mode`` (one flag for the whole window) became ``at_cost_until``, the last day with no observation on
    or before it; every day up to it is valued at cost. ``_LAST_DAY`` puts the whole window at cost, as the flag did.
    """

    _LAST_DAY = date(2024, 1, 12)  # the last of the three history days the helpers use by default

    def _value(self, **overrides):
        lot = overrides.pop("lot", _lot(1))
        kwargs = {
            "selected_ids": [1],
            "lots_by_id": {1: lot},
            "fragments_by_lot": {1: [_fragment(1)]},
            "closures_by_lot": {},
            "market_prices": {},
            "history_dates": _days(date(2024, 1, 10), 3),
            "fx_resolver": _resolver("EUR"),
            "income_prefix_by_lot": {},
            "fees_prefix_by_lot": {},
            "taxes_prefix_by_lot": {},
            "at_cost_until": None,
            "quote_base_quantity": 1,
        }
        kwargs.update(overrides)
        return build_value_history(**kwargs)

    def _returns(self, **overrides):
        lot = overrides.pop("lot", _lot(1))
        kwargs = {
            "selected_ids": [1],
            "lots_by_id": {1: lot},
            "fragments_by_lot": {1: [_fragment(1)]},
            "market_prices": {},
            "price_series": _series(_quote(date(2024, 1, 10), D("10"))),
            "fx_resolver": _resolver("EUR"),
            "history_dates": _days(date(2024, 1, 10), 3),
            "closures_by_lot": {},
            "income_prefix_by_lot": {},
            "fees_prefix_by_lot": {},
            "taxes_prefix_by_lot": {},
            "at_cost_until": None,
            "quote_base_quantity": 1,
        }
        kwargs.update(overrides)
        return build_return_history(**kwargs)

    # -- market price missing, position already closed ----------------------- #

    def test_value_of_a_closed_long_lot_on_an_unpriced_day_is_its_proceeds(self):
        """No open quantity left, so no quote is needed to state what the lot is worth."""
        lot = _lot(1, open_quantity=D("0"))
        closure = _closure(1, close_date=date(2024, 1, 10), proceeds=D("1200"))
        points = self._value(
            lot=lot,
            fragments_by_lot={1: [_fragment(1, end_date=date(2024, 1, 10))]},
            closures_by_lot={1: [closure]},
        )
        last = next(point for point in points if point.date == date(2024, 1, 12))
        assert (last.open_value, last.proceeds, last.total_value, last.pnl) == (D("0"), D("1200"), D("1200"), D("200"))

    def test_value_of_a_closed_short_lot_on_an_unpriced_day_is_its_proceeds_less_its_buy_backs(self):
        """A covered short is worth the money it took in less what buying it back cost, whatever the market does next.

        100 sold short for 1500 and all bought back at 12 on 10 Jan (1200, the cover's cost — its proceeds field, 900 here,
        is never read): 300 on the unpriced 12th, total value and pnl alike. The proceeds field stays the opening sale's,
        1500 (GUARD). R10 (CP-7a). Before it the buy-back was never subtracted: total value and pnl 1500. (The cover used to
        be of 40 units only, on a lot closed whole.)
        """
        lot = _lot(1, direction="SHORT", open_quantity=D("0"), cumulative_proceeds=D("1500"))
        points = self._value(
            lot=lot,
            fragments_by_lot={1: [_fragment(1, direction="SHORT", end_date=date(2024, 1, 10))]},
            closures_by_lot={1: [_closure(1, quantity=D("100"), close_date=date(2024, 1, 10), close_reason="BUY", proceeds=D("900"))]},
        )
        last = next(point for point in points if point.date == date(2024, 1, 12))
        assert (last.open_value, last.proceeds, last.total_value, last.pnl) == (D("0"), D("1500"), D("300"), D("300"))

    def test_return_of_a_closed_long_lot_on_an_unpriced_day_is_computed(self):
        lot = _lot(1, open_quantity=D("0"))
        points = self._returns(
            lot=lot,
            fragments_by_lot={1: [_fragment(1, end_date=date(2024, 1, 10))]},
            closures_by_lot={1: [_closure(1, close_date=date(2024, 1, 10), proceeds=D("1200"))]},
        )
        last = next(point for point in points if point.date == date(2024, 1, 12))
        assert last.total_return == D("0.2")

    @pytest.mark.parametrize("original_cost", [D("0"), D("-1000")], ids=["zero-cost", "negative-cost"])
    def test_a_lot_whose_cost_is_not_positive_has_no_return(self, original_cost):
        """A cost at or below zero has no meaningful return, as the lot summary says (``gain_loss_ratio``, positive base).

        A negative cost can no longer be written, but a row an earlier version saved may still hold one. Closed for 1200 on
        a cost of −1000, the history used to give (1200 / −1000) − 1 = −2.2; now no return, total or net, on any day.
        """
        lot = _lot(1, original_cost=original_cost, open_quantity=D("0"))
        points = self._returns(
            lot=lot,
            fragments_by_lot={1: [_fragment(1, end_date=date(2024, 1, 10))]},
            closures_by_lot={1: [_closure(1, close_date=date(2024, 1, 10), proceeds=D("1200"))]},
        )
        assert points, "precondition: the lot has days in the history"
        assert {(point.total_return, point.net_total_return) for point in points} == {(None, None)}

    def test_return_of_a_closed_short_lot_on_an_unpriced_day_is_computed(self):
        """A covered short's return is its P&L after its buy-backs over its notional, on an unpriced day too: 0.2.

        100 sold short at 15 — a notional of 1500, its proceeds — and all bought back at 12 on 10 Jan, 1200: P&L 300, so
        (1500 + 300) / 1500 − 1 = 0.2, the lot summary's total P&L / opening value (CP-7a: R10 subtracts the buy-back, and a
        short's return reads against its notional). Before CP-7a: 0 = 1500 / 1500 − 1, a short read like a long — its
        proceeds taken for its value, its buy-back never subtracted.
        """
        lot = _lot(1, direction="SHORT", opening_unit_price=D("15"), original_cost=D("1500"), open_quantity=D("0"), cumulative_proceeds=D("1500"))
        cover = _closure(1, quantity=D("100"), close_date=date(2024, 1, 10), close_reason="BUY", open_unit_price=D("15"), close_unit_price=D("12"), realized_pnl=D("300"), proceeds=D("0"))
        points = self._returns(
            lot=lot,
            fragments_by_lot={1: [_fragment(1, direction="SHORT", unit_price=D("15"), end_date=date(2024, 1, 10))]},
            closures_by_lot={1: [cover]},
        )
        last = next(point for point in points if point.date == date(2024, 1, 12))
        assert last.total_return == D("0.2")

    # -- market price missing, position still open --------------------------- #

    def test_an_open_lot_on_an_unpriced_day_is_valued_at_cost_in_estimated_mode(self):
        """An unlisted holding: the only defensible mark is what it cost. No day of the window has an observation."""
        points = self._value(at_cost_until=self._LAST_DAY)
        assert {point.open_value for point in points} == {D("1000")}

    def test_an_open_lot_on_an_unpriced_day_emits_nothing_when_not_estimating(self):
        """A gap in a normally-quoted series must leave a hole, not a fabricated value."""
        assert self._value(at_cost_until=None) == []

    def test_an_open_short_lot_is_never_valued_at_cost(self):
        """The days at cost only rescue LONG lots; a short at cost would flip the sign."""
        assert self._value(lot=_lot(1, direction="SHORT"), at_cost_until=self._LAST_DAY) == []

    def test_return_of_an_open_lot_on_an_unpriced_day_uses_the_cost_mark(self):
        points = self._returns(at_cost_until=self._LAST_DAY)
        assert {point.total_return for point in points} == {D("0")}

    def test_return_of_an_open_lot_emits_nothing_when_not_estimating(self):
        assert self._returns(at_cost_until=None) == []

    def test_the_days_up_to_at_cost_until_are_at_cost_and_a_later_unpriced_day_is_a_gap(self):
        """CP-7b, the Dashboard's per-day rule in the lots (J-17): ``at_cost_until`` 11 Jan, a window of 10–14 Jan, X priced 12 EUR on the 13th only.

        (date, open value, P&L): 10 and 11 Jan have no observation on or before them, so the lot is worth its cost, 1000,
        P&L 0; the 13th is priced, 1200. The 12th and the 14th come after the cut without a market price — in the service a
        mark without a rate, since every day after the first observation has one — so they stay a gap, never at cost.
        Before CP-7b ``estimated_mode`` was one flag for the whole window and there was no cut to pass (TypeError).
        """
        points = self._value(history_dates=_days(date(2024, 1, 10), 5), market_prices={date(2024, 1, 13): D("12")}, at_cost_until=date(2024, 1, 11))

        assert [(point.date, point.open_value, point.pnl) for point in points] == [
            (date(2024, 1, 10), D("1000"), D("0")),
            (date(2024, 1, 11), D("1000"), D("0")),
            (date(2024, 1, 13), D("1200"), D("200")),
        ]

    # -- priced days --------------------------------------------------------- #

    def test_a_priced_day_reports_the_market_value(self):
        points = self._value(market_prices={date(2024, 1, 11): D("12")})
        point = next(p for p in points if p.date == date(2024, 1, 11))
        assert (point.open_value, point.pnl) == (D("1200"), D("200"))

    def test_a_priced_day_reports_the_relative_return_against_the_reference(self):
        points = self._returns(market_prices={date(2024, 1, 11): D("12")})
        assert next(p for p in points if p.date == date(2024, 1, 11)).relative_return == D("0.2")

    def test_no_reference_price_leaves_the_relative_return_undefined(self):
        """The asset had no quote at the opening date and the lot was booked at zero."""
        points = self._returns(
            lot=_lot(1, opening_unit_price=D("0"), original_cost=D("1000")),
            price_series=AssetPriceSeries([]),
            market_prices={date(2024, 1, 11): D("12")},
        )
        assert next(p for p in points if p.date == date(2024, 1, 11)).relative_return is None

    def test_fees_and_taxes_lower_the_net_pnl_of_a_value_point(self):
        points = self._value(
            market_prices={date(2024, 1, 11): D("12")},
            fees_prefix_by_lot={1: {date(2024, 1, 10): D("5")}},
            taxes_prefix_by_lot={1: {date(2024, 1, 10): D("3")}},
        )
        point = next(p for p in points if p.date == date(2024, 1, 11))
        assert point.net_pnl == point.pnl - D("8")

    # -- B3a: an amount that cannot be converted is never read as target ----- #

    def test_a_lot_whose_cost_cannot_be_converted_has_no_value_point(self):
        """B3a: a USD lot with no USD rate at its opening date, next to an EUR lot, both priced 12 EUR.

        The USD lot's cost in EUR is unknown, so no day can state its P&L: no point at all. The
        native fallback put 1000 USD in original_cost and drew a pnl of 200 from it. The EUR lot of
        the same call keeps all of its points.
        """
        days = _days(date(2024, 1, 10), 3)
        points = self._value(
            selected_ids=[1, 2],
            lots_by_id={1: _lot(1, currency="USD"), 2: _lot(2)},
            fragments_by_lot={1: [_fragment(1)], 2: [_fragment(2, fragment_id="frag-2")]},
            market_prices=dict.fromkeys(days, D("12")),
        )

        assert [(p.date, p.open_value, p.pnl) for p in points if p.lot_id == 2] == [(day, D("1200"), D("200")) for day in days]
        assert [(p.date, p.original_cost, p.pnl) for p in points if p.lot_id == 1] == []

    def test_a_closure_whose_proceeds_cannot_be_converted_ends_the_value_series_on_its_date(self):
        """B3a: a USD lot costed at 0.5 on its opening day; 40 sold on the 12th for 960 USD, no USD rate that day.

        The 10th and the 11th are fully known (100 × 12 EUR against a cost of 500 EUR) and stay.
        From the sale on its proceeds are unknown in EUR, so there is no point -- the native
        fallback added 960 USD to the EUR value. Since CP-7a the proceeds convert from the sale's
        own currency (close_currency, USD), no longer from the lot's: the same here.
        """
        days = _days(date(2024, 1, 10), 5)
        points = self._value(
            lot=_lot(1, currency="USD", open_quantity=D("60")),
            fragments_by_lot={1: [_fragment(1, end_date=date(2024, 1, 12)), _fragment(1, fragment_id="frag-1b", quantity=D("60"), start_date=date(2024, 1, 12))]},
            closures_by_lot={1: [_closure(1, close_date=date(2024, 1, 12), quantity=D("40"), proceeds=D("960"), close_currency="USD")]},
            market_prices=dict.fromkeys(days, D("12")),
            history_dates=days,
            fx_resolver=_resolver("EUR", {("USD", date(2024, 1, 10)): D("0.5")}),
        )

        assert [(p.date, p.open_value, p.proceeds, p.original_cost, p.pnl) for p in points] == [
            (date(2024, 1, 10), D("1200"), D("0"), D("500"), D("700")),
            (date(2024, 1, 11), D("1200"), D("0"), D("500"), D("700")),
        ]

    def test_a_lot_whose_cost_cannot_be_converted_has_no_return_point(self):
        """B3a: the same USD and EUR lots: a return measured against an unknown cost cannot be stated.

        The native fallback divided the EUR value by 1000 USD and reported +20% for the USD lot.
        """
        days = _days(date(2024, 1, 10), 3)
        points = self._returns(
            selected_ids=[1, 2],
            lots_by_id={1: _lot(1, currency="USD"), 2: _lot(2)},
            fragments_by_lot={1: [_fragment(1)], 2: [_fragment(2, fragment_id="frag-2")]},
            market_prices=dict.fromkeys(days, D("12")),
        )

        assert [(p.date, p.total_return) for p in points if p.lot_id == 2] == [(day, D("0.2")) for day in days]
        assert [(p.date, p.total_return) for p in points if p.lot_id == 1] == []


# --------------------------------------------------------------------------- #
# Small builders
# --------------------------------------------------------------------------- #


def _s29_moved_lot(*, transit: bool = False) -> list[FragmentInterval]:
    """§29 point 2: the fragments of lot 1, opened at broker 1 on 10 Jan 2024 — ``frag-1`` at broker 1 until 20 Jan, then
    ``frag-1b`` at broker 2. With ``transit``, ``frag-1b`` ends on 25 Jan and the units are in transit from broker 2 to
    broker 3 since then (``frag-1c``: IN_TRANSIT, no broker)."""
    fragments = [
        _fragment(1, fragment_id="frag-1", broker_id=1, end_date=date(2024, 1, 20)),
        _fragment(1, fragment_id="frag-1b", broker_id=2, start_date=date(2024, 1, 20), end_date=date(2024, 1, 25) if transit else None),
    ]
    if transit:
        fragments.append(_fragment(1, fragment_id="frag-1c", custody_type="IN_TRANSIT", broker_id=None, start_date=date(2024, 1, 25), source_broker_id=2, destination_broker_id=3))
    return fragments


def _s29_closure_rows(closure: LotClosure, fragments: list[FragmentInterval]) -> list[dict]:
    """§29 point 2: (kind, fragment, broker) of the lot history's rows of ``closure``'s transaction, as
    ``_build_lot_event_rows`` builds them from a replay double — lot 1, opened at broker 1, its ``fragments`` and that one
    closure. Through the builder the service calls, never ``_build_closure_rows``, whose private signature the cure
    extends."""
    lot = _lot(1, opening_broker_id=1)
    result = _engine_result(lots=[lot], fragments=fragments, closures=[closure])
    rows = _svc()._build_lot_event_rows(engine_result=result, selected_ids=[1], fx_resolver=_resolver("EUR"), lots_by_id={1: lot})
    return [{"kind": str(row.kind), "fragment_id": row.fragment_id, "broker_id": row.broker_id} for row in rows if row.transaction_id == closure.transaction_id]


_J68_DAY = date(2024, 1, 12)
_J68_PAIR = 42


def _j68_transfer_events(pair_id: int = _J68_PAIR, *, source: int = 1, destination: int = 2, arrival: date = _J68_DAY) -> list[FifoEvent]:
    """The two events the engine classifies a TRANSFER pair into: the departure on ``_J68_DAY`` and the arrival on ``arrival``,
    both naming the brokers of the pair (``FifoLotEngine._classify_events``)."""
    common = {"transaction_id": pair_id, "pair_id": pair_id, "source_broker_id": source, "destination_broker_id": destination, "quantity": D("4")}
    return [FifoEvent(kind="TRANSFER_DEPART", date=_J68_DAY, **common), FifoEvent(kind="TRANSFER_ARRIVE", date=arrival, **common)]


def _j68_same_day_fragments(lot_id: int = 1, *, pair_id: int = _J68_PAIR) -> list[FragmentInterval]:
    """What the replay leaves of a TRANSFER that departs and arrives on ``_J68_DAY``: the source piece, closed that day, and the
    destination piece ``lot:{lot}/transfer:{pair}/to:{broker}``; no IN_TRANSIT fragment, since ``transfer_date < arrival_date`` is false."""
    return [
        _fragment(lot_id, fragment_id=f"lot:{lot_id}/start", broker_id=1, quantity=D("4"), end_date=_J68_DAY),
        _fragment(lot_id, fragment_id=f"lot:{lot_id}/transfer:{pair_id}/to:2", broker_id=2, quantity=D("4"), start_date=_J68_DAY),
    ]


def _j68_transfer_rows(fragments: list[FragmentInterval], events: list[FifoEvent], *, lot_ids: tuple[int, ...] = (1,)) -> list[dict]:
    """(kind, lot, date, broker, source, destination, fragment, transaction) of the transfer rows ``_build_lot_event_rows`` writes, in the
    order it returns them."""
    lots = {lot_id: _lot(lot_id, opening_broker_id=1, original_quantity=D("4"), open_quantity=D("4")) for lot_id in lot_ids}
    result = _engine_result(lots=list(lots.values()), fragments=fragments, events=events)
    rows = _svc()._build_lot_event_rows(engine_result=result, selected_ids=list(lot_ids), fx_resolver=_resolver("EUR"), lots_by_id=lots)
    return [
        {"kind": str(row.kind), "lot": row.lot_id, "date": row.date, "broker": row.broker_id, "source": row.source_broker_id, "destination": row.destination_broker_id, "fragment": row.fragment_id, "transaction": row.transaction_id}
        for row in rows
        if str(row.kind) in {"TRANSFER_DEPART", "TRANSFER_ARRIVE"}
    ]


class TestTheTransferRowsOfASameDayMove:
    """J-68: a TRANSFER that leaves and arrives on one day names its origin, as one that takes days does.

    The replay keeps no IN_TRANSIT fragment for it (``transfer_date < arrival_date`` is false), so its only piece is the destination
    one, ``lot:{lot}/transfer:{pair}/to:{broker}``, which carries no source and no destination. The pair's brokers are in the
    engine's classified TRANSFER events, which ``_build_transfer_rows`` did not read. Read on 21/10/2026 (base ``19c37e2d7``):
    the one row is a TRANSFER_ARRIVE at the destination broker with neither id, and no TRANSFER_DEPART at all.
    """

    def test_a_same_day_move_writes_a_departure_and_an_arrival_that_name_both_brokers(self):
        """RED today: one row, TRANSFER_ARRIVE, broker 2, source and destination None."""
        fragment_id = f"lot:1/transfer:{_J68_PAIR}/to:2"
        rows = _j68_transfer_rows(_j68_same_day_fragments(), _j68_transfer_events())
        assert rows == [
            {"kind": "TRANSFER_DEPART", "lot": 1, "date": _J68_DAY, "broker": None, "source": 1, "destination": 2, "fragment": fragment_id, "transaction": _J68_PAIR},
            {"kind": "TRANSFER_ARRIVE", "lot": 1, "date": _J68_DAY, "broker": 2, "source": 1, "destination": 2, "fragment": fragment_id, "transaction": _J68_PAIR},
        ]

    def test_the_departure_comes_before_the_arrival(self):
        """RED today. Both rows share the pair id as ``transaction_id`` and the day, so the history reads them in the order the
        service returns them (a stable sort by date and transaction id): the sort key falls to the kind's name, and
        ``TRANSFER_ARRIVE`` < ``TRANSFER_DEPART`` would put the arrival first."""
        rows = _j68_transfer_rows(_j68_same_day_fragments(), _j68_transfer_events())
        assert [row["kind"] for row in rows] == ["TRANSFER_DEPART", "TRANSFER_ARRIVE"]

    def test_the_quantity_and_the_price_are_those_of_the_piece(self):
        """RED today (no departure row): both rows carry the piece's 4 units at 10."""
        lots = {1: _lot(1, opening_broker_id=1)}
        result = _engine_result(lots=list(lots.values()), fragments=_j68_same_day_fragments(), events=_j68_transfer_events())
        rows = _svc()._build_lot_event_rows(engine_result=result, selected_ids=[1], fx_resolver=_resolver("EUR"), lots_by_id=lots)
        assert [(str(row.kind), row.quantity, row.unit_price) for row in rows if str(row.kind).startswith("TRANSFER")] == [("TRANSFER_DEPART", D("4"), D("10")), ("TRANSFER_ARRIVE", D("4"), D("10"))]

    def test_each_lot_the_pair_moves_gets_its_own_two_rows(self):
        """RED today (one row per lot). Two lots move in the same pair, as one TRANSFER of 8 units takes the 4 of each."""
        fragments = [*_j68_same_day_fragments(1), *_j68_same_day_fragments(2)]
        rows = _j68_transfer_rows(fragments, _j68_transfer_events(), lot_ids=(1, 2))
        assert [(row["lot"], row["kind"], row["source"], row["destination"]) for row in rows] == [
            (1, "TRANSFER_DEPART", 1, 2),
            (1, "TRANSFER_ARRIVE", 1, 2),
            (2, "TRANSFER_DEPART", 1, 2),
            (2, "TRANSFER_ARRIVE", 1, 2),
        ]

    def test_guard_a_move_that_takes_days_keeps_its_two_rows_unchanged(self):
        """GUARD, green before and after: the departure and the arrival come off the IN_TRANSIT fragment, on their own days, with no
        broker of their own and both ids."""
        transit_id = f"lot:1/transfer:{_J68_PAIR}/transit"
        fragments = [
            _fragment(1, fragment_id="lot:1/start", broker_id=1, quantity=D("4"), end_date=_J68_DAY),
            _fragment(1, fragment_id=transit_id, custody_type="IN_TRANSIT", broker_id=None, quantity=D("4"), start_date=_J68_DAY, end_date=date(2024, 1, 13), source_broker_id=1, destination_broker_id=2),
            _fragment(1, fragment_id=f"lot:1/transfer:{_J68_PAIR}/to:2", broker_id=2, quantity=D("4"), start_date=date(2024, 1, 13)),
        ]
        rows = _j68_transfer_rows(fragments, _j68_transfer_events(arrival=date(2024, 1, 13)))
        assert rows == [
            {"kind": "TRANSFER_DEPART", "lot": 1, "date": _J68_DAY, "broker": None, "source": 1, "destination": 2, "fragment": transit_id, "transaction": _J68_PAIR},
            {"kind": "TRANSFER_ARRIVE", "lot": 1, "date": date(2024, 1, 13), "broker": None, "source": 1, "destination": 2, "fragment": transit_id, "transaction": _J68_PAIR},
        ]

    def test_guard_a_piece_whose_pair_the_replay_never_classified_keeps_its_one_row_and_names_no_partner(self):
        """GUARD, green before and after: a transfer leg read at the scope's edge has no pair in the classified events (its partner
        sits outside the scope, J-10): its one TRANSFER_ARRIVE names the broker it landed at and invents no origin (J-48)."""
        rows = _j68_transfer_rows(_j68_same_day_fragments(), [])
        assert rows == [{"kind": "TRANSFER_ARRIVE", "lot": 1, "date": _J68_DAY, "broker": 2, "source": None, "destination": None, "fragment": f"lot:1/transfer:{_J68_PAIR}/to:2", "transaction": _J68_PAIR}]


class TestTheOpeningRowOfARewardInKind:
    """STK-2b (project 79): a REWARD opens its lot under its own timeline kind, no longer as the BUY it stands for.

    The opening row (``_build_opening_and_split_rows``) takes the engine event's kind; ``REWARD`` is a member of
    ``LotTimelineEventKind``, so the reward's row reaches the event history. Before STK-2b the row was a BUY (STK-1): the frontend had no REWARD marker yet.
    """

    _DAY = date(2024, 3, 15)

    def test_the_kind_exists_in_the_timeline_enum(self):
        assert LotTimelineEventKind("REWARD") is LotTimelineEventKind.REWARD
        assert str(LotTimelineEventKind.REWARD) == "REWARD"

    def test_the_opening_row_of_a_reward_event_is_kind_reward(self):
        """A hand-built engine result: one REWARD event of 3 units at 10 EUR, its lot 1. Its one row is REWARD, with the
        event's quantity, price and broker."""
        lot = _lot(1, opening_date=self._DAY, original_quantity=D("3"), opening_unit_price=D("10"), original_cost=D("30"), open_quantity=D("3"))
        event = FifoEvent(kind="REWARD", date=self._DAY, transaction_id=1, broker_id=1, quantity=D("3"), unit_price=D("10"))
        result = _engine_result(lots=[lot], events=[event])

        rows = _svc()._build_lot_event_rows(engine_result=result, selected_ids=[1], fx_resolver=_resolver("EUR"), lots_by_id={1: lot})

        assert [(row.kind, row.lot_id, row.transaction_id, row.date, row.quantity, row.unit_price, row.broker_id) for row in rows] == [
            (LotTimelineEventKind.REWARD, 1, 1, self._DAY, D("3"), D("10"), 1),
        ]

    def test_guard_a_buy_event_still_opens_as_buy(self):
        """GUARD: the kind is the event's own — a BUY on the same lot reads BUY, so the REWARD above is not a blanket rename."""
        lot = _lot(1, opening_date=self._DAY, original_quantity=D("3"), opening_unit_price=D("10"), original_cost=D("30"), open_quantity=D("3"))
        event = FifoEvent(kind="BUY", date=self._DAY, transaction_id=1, broker_id=1, quantity=D("3"), unit_price=D("10"))

        rows = _svc()._build_lot_event_rows(engine_result=_engine_result(lots=[lot], events=[event]), selected_ids=[1], fx_resolver=_resolver("EUR"), lots_by_id={1: lot})

        assert [row.kind for row in rows] == [LotTimelineEventKind.BUY]

    def test_through_the_engine_a_reward_transaction_opens_its_lot_with_a_reward_row(self):
        """The engine as the service runs it: a REWARD row of 3 units valued 10 EUR each (cost_basis_override) opens lot 1,
        and the lot history's opening row of that lot is REWARD."""
        reward = _tx(1, tx_type=TransactionType.REWARD, tx_date=self._DAY, quantity=D("3"), amount=D("0"), currency="EUR", cost_basis_override=D("10"), cost_basis_currency="EUR")
        result = _engine_run(reward)
        # Precondition: the engine classified it as a REWARD and opened its lot.
        assert [event.kind for event in result.classified_events] == ["REWARD"]
        assert [lot.lot_id for lot in result.lots] == [1]

        rows = _svc()._build_lot_event_rows(engine_result=result, selected_ids=[1], fx_resolver=_resolver("EUR"), lots_by_id={lot.lot_id: lot for lot in result.lots})

        assert [(row.kind, row.transaction_id, row.quantity, row.unit_price) for row in rows if row.lot_id == 1] == [(LotTimelineEventKind.REWARD, 1, D("3"), D("10"))]


class TestSmallBuilders:
    def test_known_cumulative_proceeds_of_a_short_lot_uses_the_lot_total(self):
        """A short's proceeds arrived at opening, not at each closure."""
        lot = _lot(1, direction="SHORT", cumulative_proceeds=D("1500"), currency="USD")
        value = known_cumulative_proceeds(lot, [], _resolver("EUR", {("USD", date(2024, 1, 10)): D("0.5")}))
        assert value == D("750.0")

    def test_known_cumulative_proceeds_of_a_short_lot_without_a_rate_are_unknown(self):
        """B3b: no rate at the opening date leaves them unknown, never the native 1500 USD read as euros."""
        lot = _lot(1, direction="SHORT", cumulative_proceeds=D("1500"), currency="USD")
        assert known_cumulative_proceeds(lot, [], _resolver("EUR")) is None

    def test_known_cumulative_proceeds_of_a_long_lot_sums_its_closures(self):
        lot = _lot(1)
        value = known_cumulative_proceeds(lot, [_closure(1, proceeds=D("300")), _closure(1, proceeds=D("200"))], _resolver("EUR"))
        assert value == D("500")

    def test_gantt_ignores_fragments_of_unselected_lots(self):
        segments = _svc()._build_gantt_segments(
            [_fragment(1), _fragment(2, fragment_id="frag-2")],
            [1],
            {1: _lot(1), 2: _lot(2)},
            _resolver("EUR"),
        )
        assert {segment.lot_id for segment in segments} == {1}

    def test_a_gantt_fragment_without_a_rate_at_its_start_has_no_unit_price(self):
        """B3b: a USD lot, 40 of it sold on 1 Feb, a day without a USD rate; it opened on a day with one (0.5).

        Each fragment's unit_price is its price in EUR at the fragment's start: 5 for the original
        fragment; unknown for the 60 left from 1 Feb -- today it carries the native 10 USD as euros.
        """
        segments = _svc()._build_gantt_segments(
            [_fragment(1, end_date=date(2024, 2, 1)), _fragment(1, fragment_id="frag-1b", quantity=D("60"), start_date=date(2024, 2, 1))],
            [1],
            {1: _lot(1, currency="USD", open_quantity=D("60"))},
            _resolver("EUR", {("USD", date(2024, 1, 10)): D("0.5")}),
        )

        assert {segment.fragment_id: segment.unit_price for segment in segments} == {"frag-1": D("5"), "frag-1b": None}

    def test_closure_rows_ignore_closures_of_unselected_lots(self):
        rows = _svc()._build_closure_rows([_closure(1), _closure(2)], {1}, {1: _lot(1), 2: _lot(2)}, _resolver("EUR"))
        assert {row.lot_id for row in rows} == {1}

    # -- §29 point 2: the broker a closure row names ------------------------- #
    # The rule (developer, 19/10): a closure row names the broker its units leave, the broker of the fragment it closes
    # (LotClosure.fragment_id -> FragmentInterval.broker_id); a fragment without a broker, or one the replay does not
    # hold, keeps the lot's opening broker. The service-level reds and guards: test_financial/test_lots_closure_broker.py.

    def test_s29_p1_a_closure_row_names_the_broker_of_the_fragment_it_closes(self):
        """§29 point 2, P1 — RED until the cure. Lot 1 opened at broker 1 and sits at broker 2 from 20 Jan (``frag-1b``). A
        SELL of 40 on 1 Feb closes ``frag-1b``: its row names broker 2, the broker the units leave.

        Today: broker 1, the lot's opening broker (``_build_closure_rows`` writes ``lot.opening_broker_id``).
        """
        rows = _s29_closure_rows(_closure(1, fragment_id="frag-1b"), _s29_moved_lot())

        assert rows == [{"kind": "SELL", "fragment_id": "frag-1b", "broker_id": 2}]

    def test_s29_p2_guard_a_closure_of_the_opening_fragment_names_the_opening_broker(self):
        """§29 point 2, P2 — GUARD (green today and after). The same lot; a SELL of 40 on 15 Jan closes ``frag-1``, at
        broker 1: its row names broker 1 — the broker of the fragment it closes, not broker 2, where the lot sits
        afterwards."""
        rows = _s29_closure_rows(_closure(1, close_date=date(2024, 1, 15), fragment_id="frag-1"), _s29_moved_lot())

        assert rows == [{"kind": "SELL", "fragment_id": "frag-1", "broker_id": 1}]

    @pytest.mark.parametrize("transit", [False, True], ids=["fragment-not-in-the-replay", "fragment-in-transit"])
    def test_s29_p3_guard_a_closure_without_a_broker_to_read_keeps_the_opening_broker(self, transit):
        """§29 point 2, P3 — GUARD (green today and after): the cure's fallback. A SELL of 40 on 1 Feb closes ``frag-1c``,
        which is either not in the replay (lot 1's fragments are ``frag-1`` at broker 1 and ``frag-1b`` at broker 2) or the
        lot in transit from broker 2 to broker 3 since 25 Jan, a fragment without a broker (the engine closes no transit
        fragment: this is the safety net). Its row keeps the lot's opening broker, 1 — not 2, the last broker the lot was
        held at and the transit's source, nor 3, its destination."""
        rows = _s29_closure_rows(_closure(1, fragment_id="frag-1c"), _s29_moved_lot(transit=transit))

        assert rows == [{"kind": "SELL", "fragment_id": "frag-1c", "broker_id": 1}]

    def test_income_events_skip_a_transaction_with_no_asset(self):
        """A broker-level dividend not attributed to an asset cannot be allocated to a lot."""
        events = build_income_economic_events(
            income_transactions=[
                _tx(1, tx_type=TransactionType.DIVIDEND, asset_id=None, amount=D("50")),
                _tx(2, tx_type=TransactionType.DIVIDEND, amount=D("50")),
            ],
            fx_resolver=_resolver("EUR"),
            asset_currency="EUR",
            target_currency="EUR",
        )
        assert [event.transaction_id for event in events] == [2]

    def test_cost_events_skip_a_transaction_with_no_amount(self):
        """A FEE row with a null amount carries nothing to allocate."""
        events = build_cost_economic_events(
            cost_transactions=[
                _tx(1, tx_type=TransactionType.FEE, amount=None),
                _tx(2, tx_type=TransactionType.FEE, amount=D("-10")),
            ],
            fx_resolver=_resolver("EUR"),
            asset_currency="EUR",
            target_currency="EUR",
        )
        assert [event.transaction_id for event in events] == [2]

    def test_engine_transactions_leave_a_non_trade_unconverted(self):
        """Only BUY/SELL carry a controvalue the engine needs pre-converted."""
        rows = build_engine_transactions(
            [_tx(1, tx_type=TransactionType.ADJUSTMENT, quantity=D("10"), amount=D("-100"), currency="USD")],
            _resolver("EUR", {("USD", date(2024, 1, 10)): D("0.5")}),
            "EUR",
            "EUR",
        )
        assert rows[0].target_amount is None

    def test_engine_transactions_convert_a_trade_controvalue(self):
        """The sign of the controvalue is preserved: a BUY stays negative."""
        rows = build_engine_transactions(
            [_tx(1, amount=D("-1000"), currency="USD")],
            _resolver("EUR", {("USD", date(2024, 1, 10)): D("0.5")}),
            "EUR",
            "EUR",
        )
        assert rows[0].target_amount == D("-500.0")

    def test_opening_reference_price_returns_nothing_when_no_quote_exists(self):
        """The lot knows its reference price but the asset's price series is empty."""
        lot = _lot(1, reference_unit_price=D("9"), reference_price_source="fallback")
        price, currency, reference_date, source = opening_reference_price(lot, AssetPriceSeries([]))
        assert (price, currency, reference_date, source) == (None, None, lot.opening_date, "fallback")

    def test_opening_reference_price_uses_the_resolved_quote_currency(self):
        """A USD close of 8 Jan carried onto the lot's opening, 10 Jan: the reference is in USD, dated 10 Jan.

        CP-7b (P21, every amount at the rate of its day): the reference is dated its opening day, so it converts at that
        day's rate. Before CP-7b it was dated the close's own day, 8 Jan.
        """
        lot = _lot(1, reference_unit_price=D("9"))
        series = _series(_quote(date(2024, 1, 8), D("9"), "USD"))
        price, currency, reference_date, _source = opening_reference_price(lot, series)
        assert (price, currency, reference_date) == (D("9"), "USD", date(2024, 1, 10))

    def test_opening_reference_price_scales_the_buy_price_by_the_quote_base(self):
        """A bond quoted per 100 units: the entry price must land on the same axis."""
        price, _currency, _resolved, source = opening_reference_price(_lot(1, opening_unit_price=D("0.98")), AssetPriceSeries([]), 100)
        assert (price, source) == (D("98.00"), "exact")

    def test_a_split_impacts_a_lot_that_is_in_transit_through_the_broker(self):
        """Shares in flight on the split date still belong to the departing broker's pool."""
        event = FifoEvent(kind="SPLIT", date=date(2024, 2, 1), transaction_id=900, broker_id=1, ratio=D("2"))
        fragment = _fragment(
            5,
            fragment_id="frag-transit",
            custody_type="IN_TRANSIT",
            broker_id=None,
            start_date=date(2024, 1, 20),
            source_broker_id=1,
            destination_broker_id=2,
        )
        assert _svc()._impacted_lot_ids_for_split(event, [fragment]) == {5}

    def test_a_split_ignores_a_fragment_held_at_another_broker(self):
        event = FifoEvent(kind="SPLIT", date=date(2024, 2, 1), transaction_id=900, broker_id=1, ratio=D("2"))
        assert _svc()._impacted_lot_ids_for_split(event, [_fragment(5, broker_id=99)]) == set()

    def test_a_closed_lot_with_no_closures_ends_on_its_opening_date(self):
        assert lot_history_end_date(_lot(1, open_quantity=D("0")), [], date(2024, 6, 1)) == date(2024, 1, 10)

    def test_a_closed_lot_ends_on_its_last_closure(self):
        end = lot_history_end_date(_lot(1, open_quantity=D("0")), [_closure(1, close_date=date(2024, 2, 5))], date(2024, 6, 1))
        assert end == date(2024, 2, 5)

    def test_an_open_lot_runs_to_the_end_of_the_window(self):
        assert lot_history_end_date(_lot(1), [], date(2024, 6, 1)) == date(2024, 6, 1)

    def test_extend_closed_runs_a_closed_lot_to_the_end_of_the_window(self):
        end = lot_history_end_date(_lot(1, open_quantity=D("0")), [_closure(1)], date(2024, 6, 1), extend_closed=True)
        assert end == date(2024, 6, 1)


class TestWacHistoryBuilders:
    """Broker and cumulative WAC histories: one series per line, nothing for a broker without one."""

    def test_a_broker_in_scope_without_a_line_is_skipped(self):
        """Broker 2 is in the analysis scope but never traded this asset: it has no line, so no series at all."""
        lines = {1: _line(1, _acquired(date(2024, 1, 10), "10", "50"))}

        points = build_broker_wac_history([1, 2], lines, _days(date(2024, 1, 10), 2))

        assert points == [
            BrokerWACHistoryPoint(date=date(2024, 1, 10), through=date(2024, 1, 10), broker_id=1, wac=D("5"), pool_qty=D("10")),
            BrokerWACHistoryPoint(date=date(2024, 1, 11), through=date(2024, 1, 11), broker_id=1, wac=D("5"), pool_qty=D("10")),
        ]

    def test_each_broker_gets_its_own_line_in_scope_order(self):
        """Broker 2 listed first, its line starting a day later; the all-brokers line is not a broker's."""
        lines = {
            1: _line(1, _acquired(date(2024, 1, 10), "10", "50")),
            2: _line(2, _acquired(date(2024, 1, 11), "5", "100")),
            ALL_BROKERS: _line(ALL_BROKERS, _acquired(date(2024, 1, 10), "10", "50"), _acquired(date(2024, 1, 11), "5", "100")),
        }

        points = build_broker_wac_history([2, 1], lines, _days(date(2024, 1, 10), 2))

        assert [(point.broker_id, point.date, point.wac, point.pool_qty) for point in points] == [
            (2, date(2024, 1, 11), D("20"), D("5")),
            (1, date(2024, 1, 10), D("5"), D("10")),
            (1, date(2024, 1, 11), D("5"), D("10")),
        ]

    def test_the_cumulative_history_is_the_all_brokers_line(self):
        """10 for 50 at one broker, 5 for 100 at another: together 15 for 150, 10 per unit."""
        lines = {
            1: _line(1, _acquired(date(2024, 1, 10), "10", "50")),
            2: _line(2, _acquired(date(2024, 1, 11), "5", "100")),
            ALL_BROKERS: _line(ALL_BROKERS, _acquired(date(2024, 1, 10), "10", "50"), _acquired(date(2024, 1, 11), "5", "100")),
        }

        points = build_cumulative_wac_history(lines, _days(date(2024, 1, 10), 2))

        assert points == [
            CumulativeWACHistoryPoint(date=date(2024, 1, 10), through=date(2024, 1, 10), wac=D("5"), pool_qty=D("10")),
            CumulativeWACHistoryPoint(date=date(2024, 1, 11), through=date(2024, 1, 11), wac=D("10"), pool_qty=D("15")),
        ]

    def test_an_asset_without_an_all_brokers_line_has_no_cumulative_history(self):
        assert build_cumulative_wac_history({}, _days(date(2024, 1, 10), 2)) == []
        assert build_cumulative_wac_history({1: _line(1, _acquired(date(2024, 1, 10), "10", "50"))}, _days(date(2024, 1, 10), 2)) == []


class TestEmptyResponse:
    def test_an_empty_response_still_carries_the_request_metadata(self):
        """Returned when the user has no brokers in scope, or the asset was never traded."""
        empty = _svc()._empty_response(
            asset_id=7,
            target_currency="EUR",
            requested_analyses=[LotAnalysisType.LOT_SUMMARY],
            broker_ids=[],
            selected_lot_ids=None,
            requested_date_from=None,
            requested_date_to=date(2024, 6, 1),
            computed_date_from=None,
            computed_date_to=date(2024, 6, 1),
            status="COMPLETE",
        )
        response = empty.reading(LotMatchingMethod.FIFO)
        assert (response.asset_id, response.calculation_status, response.calculation_metadata.broker_ids) == (7, "COMPLETE", [])
        assert response.data_quality.issues == []


class TestGetLotsAnalysisArgumentGuard:
    @pytest.mark.asyncio
    async def test_an_empty_analysis_list_is_rejected_before_any_query(self):
        """The guard runs before the first DB access, which is why db=None suffices here."""
        with pytest.raises(ValueError, match="requested_analyses must not be empty"):
            await _svc().get_lots_analysis(
                user_id=1,
                asset_id=7,
                broker_ids=None,
                date_from=None,
                date_to=None,
                target_currency="EUR",
                selected_lot_ids=None,
                requested_analyses=[],
            )


class TestFxRateResolverLoad:
    """``load`` is the resolver's only async step; ``unit_rate_steps`` is stubbed where ``conversions`` reads it (and
    ``convert_bulk``, which ``load`` no longer asks, refuses the call), so no session.

    Today both cases fail the same way: ``load`` asks ``convert_bulk`` — refused, «FxRateResolver.load asked convert_bulk: it
    must read unit_rate_steps» — and ``unit_rate_steps`` is never called.
    """

    @pytest.mark.asyncio
    async def test_a_day_with_no_published_rate_is_left_unresolved(self, monkeypatch):
        """The reader has no step for that pair: the amount stays unknown, not zero — and the reader was asked for exactly the
        pair and the day."""
        calls = _stub_unit_rate_steps(monkeypatch, default=None)
        resolver = FxRateResolver("EUR")
        resolver.need("USD", date(2024, 1, 10))
        await resolver.load(None)
        assert [{pair: _covered_days(windows) for pair, windows in call.items()} for call in calls] == [{("USD", "EUR"): {date(2024, 1, 10)}}]
        assert resolver.convert(D("100"), "USD", date(2024, 1, 10)) is None

    @pytest.mark.asyncio
    async def test_a_resolved_rate_is_stored_and_reused(self, monkeypatch):
        calls = _stub_unit_rate_steps(monkeypatch, {"USD": D("0.9")})
        resolver = FxRateResolver("EUR")
        resolver.need("USD", date(2024, 1, 10))
        await resolver.load(None)
        await resolver.load(None)  # nothing pending the second time
        assert (resolver.convert(D("100"), "USD", date(2024, 1, 10)), len(calls)) == (D("90.0"), 1)
        assert {pair: _covered_days(windows) for pair, windows in calls[0].items()} == {("USD", "EUR"): {date(2024, 1, 10)}}

    @pytest.mark.asyncio
    async def test_an_invalid_code_raises_at_load(self, monkeypatch):
        """GUARD (green today and after): a code pycountry rejects raises a ``ValueError`` at ``load`` — each pending currency is
        validated through ``Currency(code=…, amount=1)`` — whatever the reader would have said."""
        _stub_unit_rate_steps(monkeypatch)
        resolver = FxRateResolver("EUR")
        resolver.need("Z1", date(2024, 1, 10))
        with pytest.raises(ValueError):
            await resolver.load(None)


class TestFxRateResolverNeedDays:
    """L1b: ``need_days(currency, first, last)`` asks every day of a window; ``load`` hands the reader the pending windows of each
    pending currency, once per load. The reader is stubbed (a flat rate per currency): the cases read what ``load`` handed it
    by the days its windows cover — however the cure splits or joins them — and what ``convert`` then answers.

    Today: ``FxRateResolver`` has no ``need_days`` — «FxRateResolver has no need_days».
    """

    _FIRST, _LAST = date(2024, 1, 10), date(2024, 1, 20)

    @pytest.mark.asyncio
    async def test_a_window_answers_on_each_of_its_days_and_not_around_it(self, monkeypatch):
        """Two windows (one a single day) and a single-day ``need``: one reader call with one entry per currency, its windows
        covering exactly the days asked; ``convert`` answers on each of them with the reader's rate and on the day before and
        the day after a window with nothing."""
        resolver = FxRateResolver("EUR")
        need_days = _need_days(resolver)
        calls = _stub_unit_rate_steps(monkeypatch, {"USD": D("1.25"), "GBP": D("0.5"), "JPY": D("0.01")})
        need_days("USD", self._FIRST, self._LAST)
        need_days("GBP", self._FIRST, self._FIRST)
        resolver.need("JPY", date(2024, 2, 1))
        await resolver.load(None)

        assert len(calls) == 1, f"one load, one unit_rate_steps call; got {len(calls)}"
        assert set(calls[0]) == {("USD", "EUR"), ("GBP", "EUR"), ("JPY", "EUR")}, f"one entry per pending currency: {sorted(calls[0])}"
        assert _covered_days(calls[0][("USD", "EUR")]) == set(_days(self._FIRST, 11))
        assert _covered_days(calls[0][("GBP", "EUR")]) == {self._FIRST}
        assert _covered_days(calls[0][("JPY", "EUR")]) == {date(2024, 2, 1)}
        around = _days(self._FIRST - timedelta(days=1), 13)
        assert {day: resolver.convert(D("100"), "USD", day) for day in around} == {around[0]: None, **{day: D("125.00") for day in around[1:-1]}, around[-1]: None}
        assert [resolver.convert(D("100"), "GBP", day) for day in (self._FIRST - timedelta(days=1), self._FIRST, self._FIRST + timedelta(days=1))] == [None, D("50.0"), None]
        assert [resolver.convert(D("100"), "JPY", date(2024, 2, offset)) for offset in (1, 2)] == [D("1.00"), None]

    @pytest.mark.asyncio
    async def test_a_window_that_asks_nothing(self, monkeypatch):
        """A window that ends before it starts, a missing or blank code and the target's own code ask nothing: ``load`` does not
        call the reader, and the days of the reversed window stay unresolved (the target and the blanks convert as themselves)."""
        resolver = FxRateResolver("EUR")
        need_days = _need_days(resolver)
        calls = _stub_unit_rate_steps(monkeypatch)
        need_days("USD", self._LAST, self._FIRST)
        for currency in (None, "", "EUR"):
            need_days(currency, self._FIRST, self._LAST)
        await resolver.load(None)

        assert calls == [], f"nothing was asked, yet the reader was called with {calls}"
        assert resolver.convert(D("100"), "USD", date(2024, 1, 15)) is None
        assert [resolver.convert(D("100"), currency, date(2024, 1, 15)) for currency in ("EUR", None, "")] == [D("100")] * 3

    @pytest.mark.asyncio
    async def test_a_need_inside_a_loaded_window_is_already_answered(self, monkeypatch):
        """A ``need`` on a day a loaded window covers is not pending: the second ``load``, with nothing new, does not call the
        reader again, and the day answers."""
        resolver = FxRateResolver("EUR")
        need_days = _need_days(resolver)
        calls = _stub_unit_rate_steps(monkeypatch, {"USD": D("1.25")})
        need_days("USD", self._FIRST, self._LAST)
        await resolver.load(None)
        resolver.need("USD", date(2024, 1, 15))
        await resolver.load(None)

        assert len(calls) == 1, f"the reader was called {len(calls)} times, the second for a day the first window covers"
        assert resolver.convert(D("100"), "USD", date(2024, 1, 15)) == D("125.00")

    @pytest.mark.asyncio
    async def test_several_loads_accumulate(self, monkeypatch):
        """A second ``load`` hands the reader only what became pending — a new currency's window and a single day of the first
        currency outside its window — and the first load's days still answer beside the second's."""
        resolver = FxRateResolver("EUR")
        need_days = _need_days(resolver)
        calls = _stub_unit_rate_steps(monkeypatch, {"USD": D("1.25"), "GBP": D("0.5")})
        need_days("USD", self._FIRST, self._LAST)
        await resolver.load(None)
        need_days("GBP", self._FIRST, self._FIRST + timedelta(days=2))
        resolver.need("USD", date(2024, 2, 1))
        await resolver.load(None)

        assert len(calls) == 2, f"two loads, two reader calls; got {len(calls)}"
        assert {pair: _covered_days(windows) for pair, windows in calls[1].items()} == {("GBP", "EUR"): set(_days(self._FIRST, 3)), ("USD", "EUR"): {date(2024, 2, 1)}}
        assert [resolver.convert(D("100"), "USD", day) for day in (self._FIRST, self._LAST, date(2024, 2, 1), date(2024, 1, 25))] == [D("125.00"), D("125.00"), D("125.00"), None]
        assert [resolver.convert(D("100"), "GBP", day) for day in (self._FIRST, self._FIRST + timedelta(days=2), self._FIRST + timedelta(days=3))] == [D("50.0"), D("50.0"), None]

    @pytest.mark.asyncio
    async def test_a_code_is_read_normalised_and_the_target_by_another_spelling_is_the_target(self, monkeypatch):
        """'usd' and 'huf' read the USD and HUF rates (the reader is asked for ("USD", "EUR") and ("HUF", "EUR"), upper case);
        'eur' normalises to the target 'EUR': no entry for it (``unit_rate_steps`` refuses a pair of one currency) and it
        converts at exactly Decimal('1'), as ``convert_bulk``'s identity did. Each answer is read under the code as asked."""
        resolver = FxRateResolver("EUR")
        need_days = _need_days(resolver)
        calls = _stub_unit_rate_steps(monkeypatch, {"USD": D("1.25"), "HUF": D("0.0025")})
        day = date(2024, 1, 10)
        resolver.need("usd", day)
        resolver.need("eur", day)
        need_days("huf", day, day + timedelta(days=2))
        await resolver.load(None)

        assert [set(call) for call in calls] == [{("USD", "EUR"), ("HUF", "EUR")}], f"the reader was asked for {[sorted(call) for call in calls]}"
        assert resolver.convert(D("100"), "usd", day) == D("125.00")
        assert resolver.convert(D("100"), "huf", day + timedelta(days=1)) == D("0.2500")
        identity = resolver.convert(D("5"), "eur", day)
        assert identity is not None and identity.as_tuple() == D("5").as_tuple(), f"'eur' converts at exactly 1, not {identity!r}"


class TestParseTransferPairId:
    def test_rejects_a_fragment_id_that_is_not_a_transfer_leg(self):
        """Guards the split/transfer bookkeeping against being fed an ordinary fragment."""
        with pytest.raises(ValueError, match="does not contain transfer pair marker"):
            _parse_transfer_pair_id("lot:1/frag:0")

    def test_extracts_the_pair_id_from_a_transfer_fragment(self):
        assert _parse_transfer_pair_id("lot:1/transfer:42/leg:in") == 42


# =========================================================================== #
# CP-16 — decision 47 and J-9 in the lots builders
# =========================================================================== #
#
# Workstream J «Numeri e analisi», release 1.3. N78-1 (the developer's decision, 21/10/2026) replaced decision 47's
# reading: a negative ADJUSTMENT read from the database has no value, whatever cost_basis_override it stores — its
# units leave at 0. J-9: a lot opened by an ADJUSTMENT-in priced by its override is in
# cost_basis_currency, so every builder that converts that lot — the summary, the lot history's opening row and the
# FX needs of that history — converts from that currency, not from the row's (usually None, which the FX resolver
# reads as already in the report currency). The engine side is pinned in
# test_financial/test_fifo_adjustment_out_with_cost.py, the end-to-end example in
# test_financial/test_adjustment_out_with_cost_numbers.py.
#
# Unlike the doubles above, these tests take their lots, fragments, closures and events from the real engine
# (run_fifo_lot_engine, pure as well): what changed is precisely what the engine hands to the builders, so a
# hand-built double would restate the expected engine output instead of testing it.
# Each docstring keeps the values its test read before CP-16; GUARD marks a test whose values CP-16 left as they were.


def _engine_run(*transactions: Transaction, shorting: bool = False) -> FifoEngineResult:
    """The engine as the service runs it on these in-memory rows: report currency EUR, broker 1 without shorting unless asked."""
    return run_fifo_lot_engine(list(transactions), {1: shorting}, target_currency="EUR")


class TestPricedAdjustmentInLotCurrency:
    """J-9 in the lots builders: the lot opened by an ADJUSTMENT +5 at 90 USD a unit, row currency None, report EUR.

    The engine gives that lot the currency its price is in, USD (J-9), and each builder that converts the lot reads it:
    with USD→EUR at 0.9 on the opening day, a cost of 5 × 90 = 450 USD is 405 EUR and a unit price of 90 USD is 81 EUR.
    Before CP-16 the lot was in None, which the FX resolver reads as already EUR: 450 and 90, a USD price shown as euros.
    """

    _OPENED = date(2024, 1, 10)

    def _priced_adjustment_in(self) -> Transaction:
        return _tx(
            1,
            tx_type=TransactionType.ADJUSTMENT,
            tx_date=self._OPENED,
            quantity=D("5"),
            amount=D("0"),
            currency=None,
            cost_basis_override=D("90"),
            cost_basis_currency="USD",
        )

    def _usd_at_090(self) -> FxRateResolver:
        return _resolver("EUR", {("USD", self._OPENED): D("0.9")})

    def _opening_rows(self, opening: Transaction) -> list[tuple[LotTimelineEventKind, Decimal | None]]:
        """(kind, unit price) of the lot history's opening row of ``opening``'s lot."""
        result = _engine_run(opening)
        rows = _svc()._build_lot_event_rows(
            engine_result=result,
            selected_ids=[opening.id],
            fx_resolver=self._usd_at_090(),
            lots_by_id={lot.lot_id: lot for lot in result.lots},
        )
        opening_kinds = (LotTimelineEventKind.BUY, LotTimelineEventKind.ADJUSTMENT_IN)
        return [(row.kind, row.unit_price) for row in rows if row.transaction_id == opening.id and row.kind in opening_kinds]

    def test_the_summary_converts_the_lots_cost_from_the_currency_it_is_in(self):
        """The lot summary (``_build_lot_summaries``): currency USD, original cost 405 EUR, opening unit price 81 EUR.

        Before CP-16: currency None, original cost 450, opening unit price 90 — the USD amounts read as euros.
        """
        result = _engine_run(self._priced_adjustment_in())

        rows = _svc()._build_lot_summaries(
            engine_result=result,
            lots_by_id={lot.lot_id: lot for lot in result.lots},
            selected_ids=[1],
            fx_resolver=self._usd_at_090(),
            market_prices={},
            price_series=AssetPriceSeries([]),
            closures_by_lot={},
            income_by_lot={},
            fees_by_lot={},
            taxes_by_lot={},
            estimated_mode=False,
            quote_base_quantity=1,
            analysis_end=date(2024, 3, 1),
        )
        row = next(row for row in rows if row.lot_id == 1)
        observed = {"currency": row.currency, "original_cost": row.original_cost, "opening_unit_price": row.opening_unit_price}

        assert observed == {"currency": "USD", "original_cost": D("405"), "opening_unit_price": D("81")}

    def test_the_opening_row_of_the_lot_history_converts_its_price_from_the_lots_currency(self):
        """The lot history's ADJUSTMENT_IN row (``_build_opening_and_split_rows``): unit price 90 USD × 0.9 = 81 EUR.

        An opening row converts its price from the lot's currency — the cost basis's for a priced ADJUSTMENT, the BUY's
        own for a BUY. Before CP-16 it converted with the row's currency (``tx.currency``, None): 90, a USD price shown
        as euros — the J-9 defect again, in the history.
        """
        assert self._opening_rows(self._priced_adjustment_in()) == [(LotTimelineEventKind.ADJUSTMENT_IN, D("81"))]

    def test_a_buys_opening_row_still_converts_from_its_own_currency(self):
        """GUARD: 10 bought at 20 USD — a BUY's lot is in the BUY's currency, so its row reads 20 × 0.9 = 18 EUR, as before CP-16."""
        buy = _tx(1, tx_date=self._OPENED, quantity=D("10"), amount=D("-200"), currency="USD")

        assert self._opening_rows(buy) == [(LotTimelineEventKind.BUY, D("18"))]

    def test_the_event_history_needs_the_lots_currency_on_its_opening_date(self):
        """``collect_fx_needs`` for EVENT_HISTORY alone, the lot selected: ("USD", the opening date), the rate its opening row needs.

        Before CP-16 the history registered only each event's row currency — None for this ADJUSTMENT — so nothing was asked.
        """
        adjustment = self._priced_adjustment_in()
        result = _engine_run(adjustment)
        resolver = _resolver("EUR")

        collect_fx_needs(
            fx_resolver=resolver,
            analyses=[LotAnalysisType.EVENT_HISTORY],
            lots_by_id={lot.lot_id: lot for lot in result.lots},
            selected_ids=[1],
            transactions=[adjustment],
            price_series=AssetPriceSeries([]),
            prices=[],
            fragments=result.fragment_intervals,
            events=result.classified_events,
            closures=result.closures,
            split_ratios_by_tx_id={},
            actual_to=date(2024, 3, 1),
            computed_from=self._OPENED,
            asset_currency="EUR",
        )

        assert resolver._needs == [("USD", self._OPENED)]


# =========================================================================== #
# CP-7a — developer's decision 26 (D-J1, option B): each leg of a closure at its own date
# =========================================================================== #
#
# Workstream J «Numeri e analisi», release 1.3. A FIFO lot's legs convert to the report currency each in its own currency
# at its own date: the cost in the lot's currency at the lot's opening date (the purchase rate), the proceeds in the
# closing transaction's currency (LotClosure.close_currency) at the close date (the sale rate). One conversion point,
# lots/conversions.py convert_closure; need_closure_rates asks for both rates. So a fully closed lot keeps no market P&L,
# its realized P&L is the Dashboard's, and a lot sold in another currency than it was bought in gets its proceeds in the
# right one. Before CP-7a every reader converted every figure in the lot's currency at the close date — the cost
# included — and the engine subtracted a sale's USD from a lot's EUR.
#
# The D-J1 example, R1: 1 unit bought at 100 USD on 2 Jan 2025 (USD→EUR 1.00), sold at 110 USD on 2 Jun 2025 (0.90).
# Proceeds 110 × 0.90 = 99 EUR, cost 100 × 1.00 = 100 EUR: realized −1 and, the lot being closed, market 0 — where the
# native gain of 10 USD at the sale's rate read +9 of realized P&L and −10 of market P&L.
#
# R10, in the same lot: a short lot's P&L — its total value — is its opening proceeds (at the opening rate) less the cost
# of every buy-back to date (ConvertedClosure.cost, in the BUY's currency at its date) less its open value. Before it a
# buy-back paid money out and nothing subtracted it.
#
# As in the CP-16 section, lots and closures come from the real engine (broker 1 allowing shorting, which only the short
# books use): what changed is what the engine hands over (close_currency; no native realized P&L across two currencies)
# and how the builders convert it. The two new names are read through the module while a test runs
# (conversions_module.convert_closure, conversions_module.need_closure_rates), never imported at module level: before
# CP-7a only the tests that call them fail, on the missing attribute, and the rest of the file still collects. Every
# other test here fails before CP-7a on its values. Each docstring says what its test read before CP-7a; GUARD marks a
# value CP-7a leaves as it was.

_JAN_2 = date(2025, 1, 2)  # every book opens on 2 Jan 2025...
_JUN_2 = date(2025, 6, 2)  # ...and closes, wholly or in part, on 2 Jun 2025
_SEP_1 = date(2025, 9, 1)  # the reading day of the summaries
_USD_1_THEN_090 = {("USD", _JAN_2): D("1.00"), ("USD", _JUN_2): D("0.90")}  # the D-J1 example's rates (R1, R2)
_USD_110_THEN_090 = {("USD", _JAN_2): D("1.10"), ("USD", _JUN_2): D("0.90")}  # the USD short's
_USD_090_ON_JUN_2 = {("USD", _JUN_2): D("0.90")}  # R3's: its lot is in EUR
_CONVERTED_FIGURES = ("open_unit_price", "close_unit_price", "proceeds", "cost", "realized_pnl")


def _cp7a_run(rows: list[Transaction]) -> FifoEngineResult:
    """The engine on a CP-7a book: report currency EUR, broker 1 allowing shorting (only the short books sell what they do not hold)."""
    return _engine_run(*rows, shorting=True)


def _bought_on_jan_2(quantity: str, unit_price: str, currency: str) -> Transaction:
    """Transaction 1: ``quantity`` bought at ``unit_price`` on 2 Jan."""
    return _tx(1, tx_date=_JAN_2, quantity=D(quantity), amount=-D(quantity) * D(unit_price), currency=currency)


def _sold_on_jun_2(quantity: str, unit_price: str, currency: str) -> Transaction:
    """Transaction 2: ``quantity`` sold at ``unit_price`` on 2 Jun."""
    return _tx(2, tx_type=TransactionType.SELL, tx_date=_JUN_2, quantity=-D(quantity), amount=D(quantity) * D(unit_price), currency=currency)


def _shorted_on_jan_2(quantity: str, unit_price: str, currency: str) -> Transaction:
    """Transaction 1: ``quantity`` sold short at ``unit_price`` on 2 Jan."""
    return _tx(1, tx_type=TransactionType.SELL, tx_date=_JAN_2, quantity=-D(quantity), amount=D(quantity) * D(unit_price), currency=currency)


def _bought_back_on_jun_2(quantity: str, unit_price: str, currency: str) -> Transaction:
    """Transaction 2: ``quantity`` bought back at ``unit_price`` on 2 Jun."""
    return _tx(2, tx_date=_JUN_2, quantity=D(quantity), amount=-D(quantity) * D(unit_price), currency=currency)


def _r1() -> list[Transaction]:
    """R1, the D-J1 example: 1 bought at 100 USD, sold at 110 USD."""
    return [_bought_on_jan_2("1", "100", "USD"), _sold_on_jun_2("1", "110", "USD")]


def _r2() -> list[Transaction]:
    """R2: 10 bought at 100 USD, 4 of them sold at 110 USD."""
    return [_bought_on_jan_2("10", "100", "USD"), _sold_on_jun_2("4", "110", "USD")]


def _r3() -> list[Transaction]:
    """R3: 1 bought at 100 EUR, sold at 110 USD — in another currency than it was bought in; the engine never asks which a broker trades in."""
    return [_bought_on_jan_2("1", "100", "EUR"), _sold_on_jun_2("1", "110", "USD")]


def _usd_short() -> list[Transaction]:
    """A short in USD: 1 sold at 50 USD (USD→EUR 1.10 on 2 Jan), bought back at 40 USD (0.90 on 2 Jun)."""
    return [_shorted_on_jan_2("1", "50", "USD"), _bought_back_on_jun_2("1", "40", "USD")]


def _short_half_bought_back() -> list[Transaction]:
    """R10: 10 sold short at 100 EUR, 5 of them bought back at 90 EUR."""
    return [_shorted_on_jan_2("10", "100", "EUR"), _bought_back_on_jun_2("5", "90", "EUR")]


def _short_bought_back_whole() -> list[Transaction]:
    """R10: the same short bought back whole, 10 at 90 EUR."""
    return [_shorted_on_jan_2("10", "100", "EUR"), _bought_back_on_jun_2("10", "90", "EUR")]


def _gbp_lot_sold_in_usd() -> list[Transaction]:
    """1 bought at 100 GBP, sold at 110 USD: each leg needs a rate of its own."""
    return [_bought_on_jan_2("1", "100", "GBP"), _sold_on_jun_2("1", "110", "USD")]


def _gbp_lot_handed_over_at_a_usd_cost() -> list[Transaction]:
    """10 bought at 20 GBP; on 2 Jun an ADJUSTMENT −4 storing 18 USD a unit (decision 47 before N78-1; ignored since), its own currency None."""
    handover = _tx(2, tx_type=TransactionType.ADJUSTMENT, tx_date=_JUN_2, quantity=D("-4"), amount=D("0"), currency=None, cost_basis_override=D("18"), cost_basis_currency="USD")
    return [_bought_on_jan_2("10", "20", "GBP"), handover]


def _lot_1_and_the_closure_of_transaction_2(result: FifoEngineResult) -> tuple[FifoLot, LotClosure]:
    """Lot 1 — every book opens one — and the closure transaction 2 made of it, both found by their ids."""
    closures = [closure for closure in result.closures if closure.lot_id == 1 and closure.transaction_id == 2]
    assert len(closures) == 1, f"precondition: transaction 2 closes lot 1 once, got {result.closures}"
    return result.get_lot(1), closures[0]


def _converted(rows: list[Transaction], resolver: FxRateResolver) -> dict:
    """``convert_closure`` (CP-7a, read through the module) of lot 1's closure by transaction 2, figure by figure."""
    lot, closure = _lot_1_and_the_closure_of_transaction_2(_cp7a_run(rows))
    converted = conversions_module.convert_closure(closure, lot, resolver)
    return {name: getattr(converted, name) for name in _CONVERTED_FIGURES}


def _summary_row(rows: list[Transaction], rates: dict, market_price: Decimal):
    """Lot 1's summary row (``_build_lot_summaries``) in EUR, X quoted ``market_price`` EUR on 1 Sep, the reading day."""
    result = _cp7a_run(rows)
    summaries = _svc()._build_lot_summaries(
        engine_result=result,
        lots_by_id={lot.lot_id: lot for lot in result.lots},
        selected_ids=[1],
        fx_resolver=_resolver("EUR", rates),
        market_prices={_SEP_1: market_price},
        price_series=AssetPriceSeries([]),
        closures_by_lot=group_closures(result.closures),
        income_by_lot={},
        fees_by_lot={},
        taxes_by_lot={},
        estimated_mode=False,
        quote_base_quantity=1,
        analysis_end=_SEP_1,
    )
    return next(summary for summary in summaries if summary.lot_id == 1)


def _needs_of_the_lot_analysis(analysis: LotAnalysisType, rows: list[Transaction]) -> set[tuple[str, date]]:
    """What ``collect_fx_needs`` asks for lot 1, the window reduced to 1 Sep: no market day asks for 2 Jan or 2 Jun."""
    result = _cp7a_run(rows)
    resolver = _resolver("EUR")
    collect_fx_needs(
        fx_resolver=resolver,
        analyses=[analysis],
        lots_by_id={lot.lot_id: lot for lot in result.lots},
        selected_ids=[1],
        transactions=rows,
        price_series=AssetPriceSeries([]),
        prices=[],
        fragments=result.fragment_intervals,
        events=result.classified_events,
        closures=result.closures,
        split_ratios_by_tx_id={},
        actual_to=_SEP_1,
        computed_from=_SEP_1,
        asset_currency="EUR",
    )
    return set(resolver._needs)


class TestConvertClosure:
    """``convert_closure`` (lots/conversions.py), the one conversion point of a closure: each leg in its currency at its date."""

    @pytest.mark.parametrize(
        ("book", "rates", "expected"),
        [
            pytest.param(_r1, _USD_1_THEN_090, ("100", "99", "99", "100", "-1"), id="R1-the-D-J1-example"),
            pytest.param(_r2, _USD_1_THEN_090, ("100", "99", "396", "400", "-4"), id="R2-four-of-ten-sold"),
            pytest.param(_r3, _USD_090_ON_JUN_2, ("100", "99", "99", "100", "-1"), id="R3-bought-in-EUR-sold-in-USD"),
            pytest.param(_usd_short, _USD_110_THEN_090, ("55", "36", "0", "36", "19"), id="a-USD-short-bought-back"),
        ],
    )
    def test_each_leg_converts_in_its_own_currency_at_its_own_date(self, book, rates, expected):
        """(open price, close price, proceeds, cost, realized) in EUR: the lot's leg at its opening rate, the closing leg at the close's.

        R1: 110 × 0.90 − 100 × 1.00 = −1. R2: 4 × 110 × 0.90 − 4 × 100 × 1.00 = 396 − 400 = −4. R3: 110 USD × 0.90 − 100 EUR = −1.
        The short: its opening sale, 50 × 1.10 = 55, less its buy-back, 40 × 0.90 = 36, which is its cost: 19; a short's
        closure has no proceeds. Before CP-7a: no convert_closure (AttributeError); the readers converted every figure in the
        lot's currency at the close date — R1 open price 90, realized +9; R2 +36; R3 close price and proceeds 110, realized +10;
        the short open price 45, realized +9.
        """
        assert _converted(book(), _resolver("EUR", rates)) == dict(zip(_CONVERTED_FIGURES, map(D, expected), strict=True))

    def test_without_the_sales_rate_the_closing_leg_and_the_realized_pnl_are_unknown(self):
        """R6: R1 without a USD rate on 2 Jun — close price, proceeds and realized None, never the native 110; USD/EUR on 2 Jun reported.

        The lot's leg keeps its purchase rate: open price and cost 100. Before CP-7a: no convert_closure (AttributeError); the
        readers already read this realized P&L as None, the sale's rate being the only one it needed.
        """
        resolver = _resolver("EUR", {("USD", _JAN_2): D("1.00")})

        assert _converted(_r1(), resolver) == {"open_unit_price": D("100"), "close_unit_price": None, "proceeds": None, "cost": D("100"), "realized_pnl": None}
        assert resolver.missing_pairs() == [WACMissingPairInfo(pair="USD/EUR", dates=[_JUN_2])]

    def test_without_the_purchase_rate_the_lots_leg_and_the_realized_pnl_are_unknown(self):
        """R6: R1 without a USD rate on 2 Jan — open price, cost and realized None; the proceeds, 99, stay known; USD/EUR on 2 Jan reported.

        Before CP-7a: no convert_closure (AttributeError); the realized P&L read +9 without ever asking for the purchase rate.
        """
        resolver = _resolver("EUR", {("USD", _JUN_2): D("0.90")})

        assert _converted(_r1(), resolver) == {"open_unit_price": None, "close_unit_price": D("99"), "proceeds": D("99"), "cost": None, "realized_pnl": None}
        assert resolver.missing_pairs() == [WACMissingPairInfo(pair="USD/EUR", dates=[_JAN_2])]


class TestTheLotsRealizedPnlAndProceeds:
    """``known_realized_pnl`` and ``known_cumulative_proceeds`` (lots/histories.py): the lot summary's sums, through convert_closure."""

    @pytest.mark.parametrize(
        ("book", "rates", "expected"),
        [
            pytest.param(_r1, _USD_1_THEN_090, (D("-1"), D("99")), id="R1"),
            pytest.param(_r2, _USD_1_THEN_090, (D("-4"), D("396")), id="R2"),
            pytest.param(_r3, _USD_090_ON_JUN_2, (D("-1"), D("99")), id="R3"),
            pytest.param(_usd_short, _USD_110_THEN_090, (D("19"), D("55")), id="USD-short"),
            pytest.param(_r1, {("USD", _JUN_2): D("0.90")}, (None, D("99")), id="R6-R1-without-the-purchase-rate"),
            pytest.param(_r1, {("USD", _JAN_2): D("1.00")}, (None, None), id="GUARD-R6-R1-without-the-sales-rate"),
        ],
    )
    def test_each_closure_counts_its_legs_at_their_own_dates(self, book, rates, expected):
        """(known_realized_pnl, known_cumulative_proceeds) of lot 1, in EUR.

        Before CP-7a: R1 (+9, 99), R2 (+36, 396), R3 (+10, 110 — the USD read as EUR), the USD short (+9, 55) and R1 without
        the purchase rate (+9, 99): the realized P&L was the native gain at the sale's rate. GUARDs: the proceeds of R1, R2, the
        short (its opening sale, 50 × 1.10) and R6, and R1 without the sale's rate, unknown before as after.
        """
        result = _cp7a_run(book())
        lot = result.get_lot(1)
        closures = [closure for closure in result.closures if closure.lot_id == 1]
        resolver = _resolver("EUR", rates)

        assert (known_realized_pnl(lot, closures, resolver), known_cumulative_proceeds(lot, closures, resolver)) == expected


class TestTheLotSummaryOfASoldLot:
    """``_build_lot_summaries``: market P&L = pnl − realized, the realized P&L now each leg at its own date."""

    @pytest.mark.parametrize(
        ("book", "rates", "expected"),
        [
            pytest.param(_r1, _USD_1_THEN_090, ("99", "-1", "-1", "0", "-1"), id="R1-closed"),
            pytest.param(_r2, _USD_1_THEN_090, ("396", "80", "-4", "84", "80"), id="R2-partly-sold"),
            pytest.param(_r3, _USD_090_ON_JUN_2, ("99", "-1", "-1", "0", "-1"), id="R3-closed-sold-in-USD"),
        ],
    )
    def test_the_split_between_realized_and_market_pnl(self, book, rates, expected):
        """(cumulative proceeds, pnl, realized, market, total P&L) in EUR, X quoted 114 EUR on 1 Sep (120 USD at 0.95).

        R1: closed, so market 0 and realized = pnl = 99 − 100 = −1. R2: 6 open worth 6 × 114 = 684, proceeds 396, cost 1000:
        pnl 80, realized −4, market 84 = 6 × 114 − 6 × 100 × 1.00, the open part's gain at today's price. R3: 99 − 100 = −1.
        Before CP-7a: R1 (99, −1, +9, −10, −1) and R2 (396, 80, +36, +44, 80) — the same total, split otherwise — and R3
        (110, +10, +10, 0, +10), the sale's 110 USD read as euros.
        """
        row = _summary_row(book(), rates, D("114"))

        assert (row.cumulative_proceeds, row.pnl, row.realized_pnl, row.market_pnl, row.total_pnl) == tuple(map(D, expected))


class TestShortLotsSubtractTheirBuyBacks:
    """R10 (CP-7a): a short lot's P&L — its total value — is its opening proceeds less every buy-back's cost to date less its open value.

    Each buy-back costs its ConvertedClosure.cost: the BUY's price, in its currency at its date. Before R10 a short read its
    opening proceeds less its open value only: what a buy-back paid out was never subtracted, so covering a short at the
    market price added the price paid to its P&L.
    """

    @pytest.mark.parametrize(
        ("book", "rates", "expected"),
        [
            pytest.param(_short_half_bought_back, {}, ("450", "100", "100", "50", "50"), id="half-bought-back"),
            pytest.param(_short_bought_back_whole, {}, ("0", "100", "100", "100", "0"), id="bought-back-whole"),
            pytest.param(_usd_short, _USD_110_THEN_090, ("0", "19", "19", "19", "0"), id="a-USD-short-bought-back-whole"),
        ],
    )
    def test_the_summary_subtracts_the_buy_backs(self, book, rates, expected):
        """(open value, total value, pnl, realized, market) of the short in EUR, X quoted 90 EUR on 1 Sep.

        Half bought back: 1000 − 5 × 90 paid − 5 × 90 still owed = 100; realized 5 × (100 − 90) = 50, market 50 on the 5 still
        open. Whole: 1000 − 900 = 100, all of it realized, market 0. The USD short: 55 − 36 = 19, all realized, market 0 —
        each leg at its own date. Before R10 (and CP-7a): (450, 550, 550, 50, 500), (0, 1000, 1000, 100, 900) and
        (0, 55, 55, +9, 46).
        """
        row = _summary_row(book(), rates, D("90"))

        assert (row.open_value, row.total_value, row.pnl, row.realized_pnl, row.market_pnl) == tuple(map(D, expected))

    def test_a_buy_back_at_the_market_price_does_not_move_the_value_history(self):
        """R10 on the value history of the half-bought-back short, X at 90 EUR from 1 to 3 Jun: (date, open value, total value, pnl).

        At 90 the short is worth 10 × (100 − 90) = 100 before the buy-back and after it: buying 5 back at 90 on 2 Jun pays 450
        out and removes 450 of liability. Before R10 the 450 paid out was never subtracted: 100 on 1 Jun (GUARD), then 550.
        """
        result = _cp7a_run(_short_half_bought_back())
        days = _days(date(2025, 6, 1), 3)

        points = build_value_history(
            selected_ids=[1],
            lots_by_id={lot.lot_id: lot for lot in result.lots},
            fragments_by_lot=group_fragments(result.fragment_intervals),
            closures_by_lot=group_closures(result.closures),
            market_prices=dict.fromkeys(days, D("90")),
            history_dates=days,
            fx_resolver=_resolver("EUR"),
            income_prefix_by_lot={},
            fees_prefix_by_lot={},
            taxes_prefix_by_lot={},
            at_cost_until=None,
            quote_base_quantity=1,
        )

        assert [(point.date, point.open_value, point.total_value, point.pnl) for point in points if point.lot_id == 1] == [
            (date(2025, 6, 1), D("900"), D("100"), D("100")),
            (date(2025, 6, 2), D("450"), D("100"), D("100")),
            (date(2025, 6, 3), D("450"), D("100"), D("100")),
        ]


class TestTheClosureRowsOfTheLotHistory:
    """``_build_closure_rows``: a closure row's open price at the lot's opening rate, its close price and proceeds at the close's."""

    @pytest.mark.parametrize(
        ("book", "rates", "expected"),
        [
            pytest.param(_r1, _USD_1_THEN_090, (LotTimelineEventKind.SELL, D("100"), D("99"), D("-1"), D("99")), id="R1"),
            pytest.param(_r3, _USD_090_ON_JUN_2, (LotTimelineEventKind.SELL, D("100"), D("99"), D("-1"), D("99")), id="R3-sold-in-USD"),
            pytest.param(_usd_short, _USD_110_THEN_090, (LotTimelineEventKind.BUY, D("55"), D("36"), D("19"), D("0")), id="USD-short-bought-back"),
        ],
    )
    def test_a_closure_row_converts_each_leg_at_its_own_date(self, book, rates, expected):
        """(kind, open price, close price, realized, proceeds) of transaction 2's row, in EUR.

        Before CP-7a every figure converted in the lot's currency at the close date: R1 (SELL, 90, 99, +9, 99), R3 (SELL, 100,
        110, +10, 110), the USD short (BUY, 45, 36, +9, 0).
        """
        result = _cp7a_run(book())
        rows = _svc()._build_closure_rows(result.closures, {1}, {lot.lot_id: lot for lot in result.lots}, _resolver("EUR", rates))

        assert [(row.kind, row.open_unit_price, row.close_unit_price, row.realized_pnl, row.proceeds) for row in rows if row.transaction_id == 2] == [expected]


class TestTheRatesAClosureNeeds:
    """The rates a closure needs: its own currency at its close date, its lot's at the lot's opening — need_closure_rates."""

    def test_need_closure_rates_asks_for_both_legs(self):
        """need_closure_rates (CP-7a, read through the module) alone: R1 asks for USD on 2 Jan and on 2 Jun; R3, whose lot is in EUR, on 2 Jun only.

        Before CP-7a: no need_closure_rates (AttributeError).
        """
        needs = {}
        for name, book in (("R1", _r1), ("R3", _r3)):
            lot, closure = _lot_1_and_the_closure_of_transaction_2(_cp7a_run(book()))
            resolver = _resolver("EUR")
            conversions_module.need_closure_rates(resolver, closure, lot)
            needs[name] = sorted(resolver._needs)

        assert needs == {"R1": [("USD", _JAN_2), ("USD", _JUN_2)], "R3": [("USD", _JUN_2)]}

    @pytest.mark.parametrize("analysis", [LotAnalysisType.LOT_SUMMARY, LotAnalysisType.RETURN_HISTORY])
    def test_the_lot_summary_asks_for_the_sales_currency_on_the_sales_date(self, analysis):
        """collect_fx_needs for 1 bought in GBP and sold in USD, read from 1 Sep: ("USD", 2 Jun) and ("GBP", 2 Jan) among the needs.

        The window starts after the sale, so no market day asks for 2 Jun: the closure must. Before CP-7a it asked for the lot's
        GBP on 2 Jun instead, and the sale's USD was never loaded.
        """
        assert {("USD", _JUN_2), ("GBP", _JAN_2)} <= _needs_of_the_lot_analysis(analysis, _gbp_lot_sold_in_usd())

    def test_the_lot_history_asks_no_rate_for_the_value_an_adjustment_out_stores(self):
        """collect_fx_needs for 10 bought in GBP, 4 taken out on 2 Jun by an ADJUSTMENT (an in-memory database row) storing
        18 USD a unit: ("GBP", 2 Jan) among the needs, ("USD", 2 Jun) not — N78-1: the units leave at 0, in the lot's
        currency, and nothing of the stored value is converted. No row is in USD, so only a closure in USD could ask.

        Before N78-1 (CP-7a): the closure carried the stored 18 USD and asked ("USD", 2 Jun).
        """
        needs = _needs_of_the_lot_analysis(LotAnalysisType.EVENT_HISTORY, _gbp_lot_handed_over_at_a_usd_cost())
        assert ("GBP", _JAN_2) in needs and ("USD", _JUN_2) not in needs, f"N78-1: no USD rate for the value an ADJUSTMENT-out stores; needs: {sorted(needs)}"


# =========================================================================== #
# CP-7b — the lots read their prices from the asset's daily price series (V1, with J-28)
# =========================================================================== #
#
# Workstream J «Numeri e analisi», release 1.3. The developer's decisions P2/J-17 («trades are prices, an adjustment
# isn't») and P21 («every amount at the rate of its day»), then option (a) of the CP-7b amendment («the Dashboard's
# per-day rule in the lots too: one rule in the whole app»). The lots read every price from the asset's daily price
# series (financial_math.price_marks.AssetPriceSeries, built by build_asset_price_series): the last observation on or
# before a day — a market close, or the average of that day's BUY/SELL prices, never an ADJUSTMENT — carried forward.
#
# * A lot opened by an ADJUSTMENT takes the series' mark on its opening day as its reference: ``exact`` for a close of
#   that day, ``fallback`` for anything else (a close carried forward, a trade price, carried or not). No mark, no
#   reference: the lot falls back to its own price, as before. A lot opened by a BUY keeps its own price.
# * opening_reference_price(lot, price_series) hands that reference over in the currency of the opening day's mark,
#   dated the opening day, so it converts at that day's rate; collect_fx_needs asks for that rate.
# * The days with no observation on or before them — the run before the asset's first close, BUY or SELL — are valued
#   at cost (last_day_without_observation gives the last of them); a later day without a market price stays a gap.
#
# Before CP-7b a PriceHistoryLookup read the stored closes alone: an ADJUSTMENT's lot took the last close however old,
# dated (and so converted) at that close's own day, and the lots were at cost only when the asset had no close at all.
#
# The reference is decided inside get_lots_analysis, before the FIFO engine runs, so the first class drives the whole
# service on in-memory rows: its loaders are doubles returning the test's rows, its session a double that hands over
# the asset. Everything is in EUR, so no rate is ever asked and nothing reaches a database: the unit stays PURE. The new
# name, last_day_without_observation, is read through its module while a test runs (prices_module), never imported at
# module level: before CP-7b only the tests that call it fail, and the rest of the file still collects. Each docstring
# says what its test read before CP-7b; GUARD marks a value CP-7b leaves as it was.

_MAR_10 = date(2024, 3, 10)  # five days before the opening
_MAR_12 = date(2024, 3, 12)  # three days before
_MAR_13 = date(2024, 3, 13)  # two days before
_MAR_15 = date(2024, 3, 15)  # transaction 2, an ADJUSTMENT +5 at 90 EUR a unit, opens the lot under test
_MAR_17 = date(2024, 3, 17)  # two days after
_MAR_18 = date(2024, 3, 18)  # three days after
_MAR_20 = date(2024, 3, 20)  # the reading day of every analysis of this section
_REFERENCE_ISSUES = {IssueCode.REFERENCE_PRICE_FALLBACK, IssueCode.REFERENCE_PRICE_UNAVAILABLE}


def _adjustment_in_at_90(day: date = _MAR_15) -> Transaction:
    """Transaction 2: 5 units received by an ADJUSTMENT at a cost basis of 90 EUR a unit — an inherited position."""
    return _tx(2, tx_type=TransactionType.ADJUSTMENT, tx_date=day, quantity=D("5"), amount=D("0"), currency=None, cost_basis_override=D("90"), cost_basis_currency="EUR")


def _bought_at_120(day: date) -> Transaction:
    """Transaction 1: 10 bought for 1200 EUR, 120 a unit."""
    return _tx(1, tx_date=day, quantity=D("10"), amount=D("-1200"), currency="EUR")


def _series_of(*rows: Transaction, closes: dict[date, str] | None = None) -> AssetPriceSeries:
    """The asset's series as the service builds it (build_asset_price_series), from EUR closes and transaction rows, quoted per unit."""
    return build_asset_price_series(
        price_rows=[(day, D(close), "EUR") for day, close in (closes or {}).items()],
        transactions=list(rows),
        split_linked_tx_ids=set(),
        asset_currency="EUR",
        quote_base_quantity=1,
    )


def _loader_returning(value):
    """A double of one of the service's async loaders: whatever it is asked, ``value``."""

    async def loader(*_args, **_kwargs):
        return value

    return loader


class _SessionWithTheAsset:
    """The session double: get_lots_analysis asks its session for the asset directly, for everything else through a loader."""

    def __init__(self, asset) -> None:
        self._asset = asset

    async def get(self, _model, _key):
        return self._asset


async def _analysis_on_rows(monkeypatch, *rows: Transaction, quotes: tuple[PriceHistory, ...] = ()) -> LotsAnalysisResponse:
    """get_lots_analysis (LOT_SUMMARY, in EUR, up to 20 Mar) on in-memory rows: asset 7 in EUR quoted per unit, broker 1 alone in scope.

    Each loader hands over what the database would for these rows — the transactions by date then id, the closes by
    date (the caller passes those up to the reading day), no split, no income, no cost — and monkeypatch fails on a
    loader the service no longer has, rather than letting the call reach the session double.
    """
    service = LotsAnalysisService(db=_SessionWithTheAsset(SimpleNamespace(id=7, display_name="X", currency="EUR", quote_base_quantity=1)))
    loaded = {
        "_get_scope_broker_ids": [1],
        "_load_transactions": sorted(rows, key=lambda row: (row.date, row.id)),
        "_load_split_ratios": {},
        "_load_broker_shorting": {1: False},
        "_load_prices": sorted(quotes, key=lambda row: row.date),
        "_load_income_transactions": [],
        "_load_cost_transactions": [],
    }
    for name, value in loaded.items():
        monkeypatch.setattr(service, name, _loader_returning(value))
    return await service.get_lots_analysis(
        user_id=1,
        asset_id=7,
        broker_ids=[1],
        date_from=None,
        date_to=_MAR_20,
        target_currency="EUR",
        selected_lot_ids=None,
        requested_analyses=[LotAnalysisType.LOT_SUMMARY],
    )


def _reference_of(response: LotsAnalysisResponse, transaction_id: int) -> tuple:
    """(reference unit price, its source, the engine's reference issues) of the lot ``transaction_id`` opened, found by that id."""
    lots = [lot for lot in response.lots or [] if lot.opening_transaction_id == transaction_id]
    assert len(lots) == 1, f"precondition: transaction {transaction_id} opens one lot, got {response.lots}"
    assert response.data_quality is not None
    issues = [str(issue.code) for issue in response.data_quality.issues if issue.code in _REFERENCE_ISSUES and issue.message_params.get("lot_id") == lots[0].lot_id]
    return lots[0].reference_unit_price, lots[0].reference_price_source, issues


class TestTheReferenceOfALotOpenedByAnAdjustment:
    """The reference get_lots_analysis gives the lot transaction 2 opens — an ADJUSTMENT +5 at 90 EUR on 15 Mar — and a BUY's lot."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("closes", "buy_day", "expected"),
        [
            pytest.param({_MAR_15: "100"}, _MAR_15, (D("100"), "exact", []), id="GUARD-a-close-on-the-opening-day-wins-over-a-same-day-BUY"),
            pytest.param({_MAR_12: "100"}, None, (D("100"), "fallback", ["REFERENCE_PRICE_FALLBACK"]), id="GUARD-a-close-three-days-before-nothing-after"),
            pytest.param({_MAR_10: "100"}, _MAR_13, (D("120"), "fallback", ["REFERENCE_PRICE_FALLBACK"]), id="a-BUY-newer-than-the-last-close"),
            pytest.param({_MAR_10: "100"}, _MAR_15, (D("120"), "fallback", ["REFERENCE_PRICE_FALLBACK"]), id="a-BUY-on-the-opening-day-after-an-older-close"),
            pytest.param({}, _MAR_13, (D("120"), "fallback", ["REFERENCE_PRICE_FALLBACK"]), id="no-close-a-BUY-before"),
            pytest.param({_MAR_18: "100"}, _MAR_17, (D("90"), "exact", ["REFERENCE_PRICE_UNAVAILABLE"]), id="GUARD-nothing-on-or-before-the-opening-day"),
        ],
    )
    async def test_the_reference_is_the_mark_of_the_opening_day(self, monkeypatch, closes, buy_day, expected):
        """(reference unit price, source, the engine's reference issue) of the ADJUSTMENT's lot in EUR; the BUY, when there is one, is 10 at 120 EUR.

        (a) A close on the opening day is the reference, ``exact`` — over a BUY of the same day too: a close wins its day.
        (b) A close three days before, nothing after: that close, ``fallback``. (c) A BUY newer than the last close, before
        the opening day or on it: the BUY's 120, ``fallback``; before CP-7b the older close, 100, ``fallback``. (d) No close,
        a BUY before: the BUY's 120, ``fallback``; before CP-7b no reference (REFERENCE_PRICE_UNAVAILABLE), so the lot's own
        90, ``exact``. GUARD: with nothing on or before the opening day (a BUY and a close after it) there is still no
        reference, and the lot keeps its own 90.
        """
        rows = [_adjustment_in_at_90()] if buy_day is None else [_adjustment_in_at_90(), _bought_at_120(buy_day)]
        response = await _analysis_on_rows(monkeypatch, *rows, quotes=tuple(_price(day, D(close)) for day, close in closes.items()))

        assert _reference_of(response, 2) == expected

    @pytest.mark.asyncio
    async def test_a_lot_opened_by_a_buy_keeps_its_own_price(self, monkeypatch):
        """GUARD: 10 bought at 120 EUR on 13 Mar, a day X closed at 100 — the BUY's lot is referenced to its own price, exact, with no issue."""
        response = await _analysis_on_rows(monkeypatch, _bought_at_120(_MAR_13), quotes=(_price(_MAR_13, D("100")),))

        assert _reference_of(response, 1) == (D("120"), "exact", [])


class TestOpeningReferencePriceReadsTheSeries:
    """opening_reference_price(lot, price_series): the engine's reference, in the currency of the day's mark, dated the opening day.

    The price and its source are the ones the FIFO engine put on the lot, from the same series (the class above); what the
    function adds is the currency of the opening day's mark and the date the reference converts at. Before CP-7b it read a
    PriceHistoryLookup: handed a series, it fails on the mark, which has no ``resolved_date``.
    """

    def test_a_reference_carried_from_an_older_close_is_dated_the_opening_day(self):
        """(e) A lot opened on 15 Mar whose reference, 64, is a USD close of 10 Mar carried forward: (64, "USD", 15 Mar, "fallback").

        Dated its opening day, the reference converts at that day's rate (P21). Before CP-7b: 10 Mar, the close's own day.
        """
        lot = _lot(1, opening_date=_MAR_15, reference_unit_price=D("64"), reference_price_source="fallback")

        assert opening_reference_price(lot, _series(_quote(_MAR_10, D("64"), "USD"))) == (D("64"), "USD", _MAR_15, "fallback")

    def test_the_reference_is_in_the_currency_of_the_days_mark_a_trade_too(self):
        """(c) X closed at 120 USD on 10 Mar, then was bought at 96 GBP on 13 Mar: on 15 Mar the mark is the BUY's, so the reference is in GBP.

        The engine took the BUY's 96 as the lot's reference; the function names its currency, GBP — not the last close's
        USD, which the lookup of the closes alone gave before CP-7b, with that close's day, 10 Mar.
        """
        lot = _lot(1, opening_date=_MAR_15, reference_unit_price=D("96"), reference_price_source="fallback")
        series = _series(_quote(_MAR_10, D("120"), "USD"), _trade(_MAR_13, D("96"), "GBP"))

        assert opening_reference_price(lot, series) == (D("96"), "GBP", _MAR_15, "fallback")

    @pytest.mark.parametrize(
        "series",
        [
            pytest.param(_series(_quote(_MAR_17, D("100"))), id="a-first-close-after-the-opening-day"),
            pytest.param(
                build_asset_price_series(price_rows=[(_MAR_15, None, "EUR")], transactions=[], split_linked_tx_ids=set(), asset_currency="EUR", quote_base_quantity=1),
                id="a-price-row-without-a-close",
            ),
        ],
    )
    def test_no_mark_on_or_before_the_opening_day_hands_no_reference_over(self, series):
        """No mark on the opening day: the first observation comes after it, or the only row has no close (volume or open only),
        which is no quote. The reference the lot carries is not handed over: (None, None, 15 Mar, its source).

        The two cases of the old closes' lookup — nothing before the first close, a null close ignored — on the series.
        """
        lot = _lot(1, opening_date=_MAR_15, reference_unit_price=D("9"), reference_price_source="fallback")

        assert opening_reference_price(lot, series) == (None, None, _MAR_15, "fallback")


class TestTheReferenceAsksForTheRateOfItsOpeningDay:
    """collect_fx_needs (lots/conversions.py): the reference's rate is its mark's currency on the lot's opening day."""

    @pytest.mark.parametrize("analysis", [LotAnalysisType.LOT_SUMMARY, LotAnalysisType.RETURN_HISTORY])
    def test_the_reference_needs_the_marks_currency_on_the_opening_day(self, analysis):
        """(f) The EUR lot of 15 Mar referenced to a USD close of 10 Mar, read from 20 Mar: one need, ("USD", 15 Mar).

        No market day asks for anything (no close row, no trade) and the lot's own EUR needs no rate, so the one rate asked
        is the reference's. Before CP-7b: ("USD", 10 Mar), the close's day.
        """
        lot = _lot(1, opening_date=_MAR_15, currency="EUR", reference_unit_price=D("64"), reference_price_source="fallback")
        resolver = _resolver("EUR")

        collect_fx_needs(
            fx_resolver=resolver,
            analyses=[analysis],
            lots_by_id={1: lot},
            selected_ids=[1],
            transactions=[],
            price_series=_series(_quote(_MAR_10, D("64"), "USD")),
            prices=[],
            fragments=[],
            events=[],
            closures=[],
            split_ratios_by_tx_id={},
            actual_to=_MAR_20,
            computed_from=_MAR_20,
            asset_currency="USD",
        )

        assert resolver._needs == [("USD", _MAR_15)]


class TestLastDayWithoutObservation:
    """last_day_without_observation (lots/prices.py, read through the module) over 15–19 Mar: the last day valued at cost, or None.

    The last of the ascending days with no observation on or before it — no close, no BUY or SELL — which the lots value at
    cost, as the Dashboard values a holding (J-17); None when the first day already has one. Before CP-7b: no such function
    (AttributeError), and the lots were at cost only when the asset had no close at all, then on every day.
    """

    _DAYS = _days(_MAR_15, 5)

    @pytest.mark.parametrize(
        ("build_series", "expected"),
        [
            pytest.param(lambda: _series_of(), date(2024, 3, 19), id="no-observation-at-all-the-last-day"),
            pytest.param(lambda: _series_of(closes={_MAR_15: "100"}), None, id="the-first-day-observed-None"),
            pytest.param(lambda: _series_of(closes={_MAR_10: "100"}), None, id="an-older-close-carried-onto-the-first-day-None"),
            pytest.param(lambda: _series_of(closes={_MAR_17: "100"}), date(2024, 3, 16), id="a-first-close-mid-run-the-day-before-it"),
            pytest.param(lambda: _series_of(_bought_at_120(_MAR_17)), date(2024, 3, 16), id="a-first-BUY-mid-run-counts-like-a-close"),
            pytest.param(lambda: _series_of(_adjustment_in_at_90(_MAR_17)), date(2024, 3, 19), id="an-ADJUSTMENT-is-no-observation-the-last-day"),
        ],
    )
    def test_the_last_day_valued_at_cost(self, build_series, expected):
        """The series is the service's, built from rows (closes in EUR, transactions): a BUY observes like a close, an
        ADJUSTMENT at a cost never does (J-17), and a close older than the first day is carried onto it."""
        assert prices_module.last_day_without_observation(build_series(), self._DAYS) == expected


# =========================================================================== #
# R13-SEC8-2, then L2 (D-P4) — a lot opened long ago: the analysis starts on its first transaction
# =========================================================================== #
#
# MF-SEC8-2 (MEDIUM, DoS). get_lots_analysis started its window at the first transaction and walked every day since: a lot
# stored in 1890 (or in year 1) cost a day per day since. R13-SEC8 cut the window at EARLIEST_RANGE_START (1900-01-01).
# Since the histories are STEPS (J5-5) the cost follows the changes, not the days, and L2 takes the floor away: the window
# starts on the scope's first transaction, whatever its year — computed_date_from, the price load, the first step of every
# history, the income marker of the 1890 dividend, the first rate asked for a foreign asset. The FIFO engine opens the lot
# on its own date, with its own quantity, cost and income, as before. Driven like the CP-7b class above:
# get_lots_analysis on loader doubles and a session double; in EUR no rate is asked, and the USD case replaces the rates'
# reader where conversions reads it (convert_bulk; unit_rate_steps since L1b). The cost of year 1 is pinned in
# test_financial/test_lots_change_days_parity.py (test_red_a_year_one_typo_costs_steps_not_days). Each docstring says what the
# floor gave; GUARD marks a value the cure leaves as it was.

_SEC8_FLOOR = date(1900, 1, 1)  # the floor L2 took away: the analysis' days around it are plain days now
_SEC8_OPENED = date(1890, 1, 1)  # transaction 1, a BUY of 10 at 120 a unit
_SEC8_DIVIDEND_DAY = date(1890, 6, 1)  # transaction 2, a DIVIDEND of 50 on the lot
_SEC8_QUOTED = date(1900, 1, 5)  # the asset's only close, 150
_SEC8_END = date(1900, 1, 10)  # the reading day
_SEC8_HISTORIES = (LotAnalysisType.VALUE_HISTORY, LotAnalysisType.RETURN_HISTORY, LotAnalysisType.MARKET_PRICE_HISTORY)


async def _sec8_analysis(
    monkeypatch,
    *,
    date_from: date | None,
    currency: str = "EUR",
    opening: Transaction | None = None,
    analyses: list[LotAnalysisType | str] | None = None,
) -> tuple[LotsAnalysisResponse, list[dict]]:
    """get_lots_analysis up to 10 Jan 1900 of asset 7 (in ``currency``, quoted per unit) for broker 1 alone: the summary,
    the four histories and the income markers, or ``analyses`` when given (Y-30's market price line). Returns the
    response and the arguments of every price load.

    The rows: 10 units bought for 1200 on 1890-01-01 (or ``opening`` in their place, Y-30), a DIVIDEND of 50 on
    1890-06-01, a close of 150 on 5 Jan 1900 — all in ``currency``. No split, no cost transaction.
    """
    service = LotsAnalysisService(db=_SessionWithTheAsset(SimpleNamespace(id=7, display_name="X", currency=currency, quote_base_quantity=1)))
    price_loads: list[dict] = []

    async def load_prices(*_args, **kwargs):
        price_loads.append(kwargs)
        return [_price(_SEC8_QUOTED, D("150"), currency)]

    loaded = {
        "_get_scope_broker_ids": [1],
        "_load_transactions": [opening if opening is not None else _tx(1, tx_date=_SEC8_OPENED, quantity=D("10"), amount=D("-1200"), currency=currency)],
        "_load_split_ratios": {},
        "_load_broker_shorting": {1: False},
        "_load_income_transactions": [_tx(2, tx_type=TransactionType.DIVIDEND, tx_date=_SEC8_DIVIDEND_DAY, quantity=D("0"), amount=D("50"), currency=currency)],
        "_load_cost_transactions": [],
    }
    for name, value in loaded.items():
        monkeypatch.setattr(service, name, _loader_returning(value))
    monkeypatch.setattr(service, "_load_prices", load_prices)
    response = await service.get_lots_analysis(
        user_id=1,
        asset_id=7,
        broker_ids=[1],
        date_from=date_from,
        date_to=_SEC8_END,
        target_currency="EUR",
        selected_lot_ids=None,
        requested_analyses=[LotAnalysisType.LOT_SUMMARY, *_SEC8_HISTORIES, LotAnalysisType.INCOME_EVENTS] if analyses is None else list(analyses),
    )
    return response, price_loads


def _sec8_history_spans(response: LotsAnalysisResponse) -> dict[str, list[tuple[date, date]]]:
    """The (date, through) of every step of the three histories, by history."""
    return {name: [(point.date, point.through) for point in getattr(response, name)] for name in ("value_history", "return_history", "market_price_history")}


def _step_on(points, day: date, **same):
    """The step of ``points`` that holds on ``day`` (and whose fields equal ``same``)."""
    return next(point for point in points if point.date <= day <= point.through and all(getattr(point, name) == value for name, value in same.items()))


class TestALotOpenedLongAgo:
    """get_lots_analysis on a lot bought on 1890-01-01: the window starts on that day, nothing is cut at 1900-01-01."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("date_from", [pytest.param(None, id="no-date_from"), pytest.param(date(1, 1, 1), id="date_from-day-one")])
    async def test_the_window_starts_on_the_first_transaction(self, monkeypatch, date_from):
        """computed_date_from 1890-01-01, the prices loaded from it, the first step of every history starting on it and
        the last ending on the reading day, the 1890 dividend's income marker there. With the floor: computed_date_from
        1900-01-01, no step before it, no marker."""
        response, price_loads = await _sec8_analysis(monkeypatch, date_from=date_from)

        assert response.calculation_metadata.computed_date_from == _SEC8_OPENED
        assert [load.get("date_from") for load in price_loads] == [_SEC8_OPENED], f"price loads: {price_loads}"
        spans = _sec8_history_spans(response)
        assert all(spans.values()), f"precondition: every history has steps, got {[name for name, rows in spans.items() if not rows]} empty"
        assert {name: (min(first for first, _last in rows), max(last for _first, last in rows)) for name, rows in spans.items()} == dict.fromkeys(spans, (_SEC8_OPENED, _SEC8_END))
        assert response.range is not None and (response.range.start, response.range.end) == (_SEC8_OPENED, _SEC8_END)
        assert [event.date for event in response.income_events or []] == [_SEC8_DIVIDEND_DAY]

    @pytest.mark.asyncio
    async def test_the_days_of_ten_years_are_a_few_steps(self, monkeypatch):
        """The ten years from the BUY to the reading day are steps, not days: each history holds a handful of rows (the
        BUY at cost, the dividend, the close of 5 Jan 1900), never one per day (3 662)."""
        response, _ = await _sec8_analysis(monkeypatch, date_from=None)

        sizes = {name: len(rows) for name, rows in _sec8_history_spans(response).items()}
        assert max(sizes.values()) <= 10, f"rows by history: {sizes}"

    @pytest.mark.asyncio
    async def test_the_lot_keeps_its_own_date_and_numbers(self, monkeypatch):
        """GUARD: the lot opens on 1890-01-01 with its 10 units for 1200 and its 50 of income; on its opening day it is
        worth 1200 (the BUY's 120, at cost), on the dividend's day its income is 50, on 10 Jan 1900 it is worth 1500
        (10 x 150)."""
        response, _ = await _sec8_analysis(monkeypatch, date_from=None)

        lots = [lot for lot in response.lots or [] if lot.opening_transaction_id == 1]
        assert len(lots) == 1, f"precondition: transaction 1 opens one lot, got {response.lots}"
        lot = lots[0]
        assert (lot.opening_date, lot.original_quantity, lot.open_quantity, lot.original_cost, lot.asset_income, lot.open_value) == (_SEC8_OPENED, D("10"), D("10"), D("1200"), D("50"), D("1500"))
        opened = _step_on(response.value_history, _SEC8_OPENED, lot_id=lot.lot_id)
        assert (opened.open_value, opened.original_cost, opened.income) == (D("1200"), D("1200"), D("0"))
        assert _step_on(response.value_history, _SEC8_DIVIDEND_DAY, lot_id=lot.lot_id).income == D("50")
        assert _step_on(response.value_history, _SEC8_END, lot_id=lot.lot_id).open_value == D("1500")

    @pytest.mark.asyncio
    async def test_a_foreign_lot_asks_its_rates_from_the_first_transaction(self, monkeypatch):
        """The same rows in USD, read in EUR: the rates are asked from the BUY's 1890-01-01 — the rows' own days
        (1890-01-01, 1890-06-01) and the price line's — and never before it. With the floor only the rows' own days were
        asked before 1900."""
        requested: set[tuple[str, date]] = set()

        async def recording_convert_bulk(_session, conversions, raise_on_error=False):
            requested.update((amount.code, day) for amount, _to, day in conversions)
            return [(Currency(code="EUR", amount=amount.amount * D("0.9")), day, False) for amount, _to, day in conversions], []

        async def recording_unit_rate_steps(_session, requests):
            for (source, _destination), windows in requests.items():
                requested.update((source, day) for day in _covered_days(list(windows)))
            return {pair: _FlatSteps(D("0.9")) for pair in requests}

        # The rates are read through whichever reader the resolver loads from: ``convert_bulk`` before L1b, ``unit_rate_steps``
        # after (``raising=False``: each name is absent from ``conversions`` on the other side of the cure).
        monkeypatch.setattr(conversions_module, "convert_bulk", recording_convert_bulk, raising=False)
        monkeypatch.setattr(conversions_module, "unit_rate_steps", recording_unit_rate_steps, raising=False)

        await _sec8_analysis(monkeypatch, date_from=None, currency="USD")

        days = sorted(day for _currency, day in requested)
        assert days[0] == _SEC8_OPENED, f"the first day asked is {days[:1]}"
        assert {("USD", _SEC8_OPENED), ("USD", _SEC8_DIVIDEND_DAY), ("USD", _SEC8_FLOOR)} <= requested, "the rows' own days and the days around the old floor are asked like any other"


# =========================================================================== #
# Y-30 — the market price line, independent of the lots
# =========================================================================== #
#
# The price/WAC chart drew its price line from a per-lot price history: with a FAILED replay (J-12) every lot section is
# None, so the chart lost the line, and on a day with no lot open it had a hole. Y-30 (N89) adds MARKET_PRICE_HISTORY:
# one point per day of the analysis' window that has a mark convertible to the target currency
# (build_market_price_history in financial_math/lots/histories.py), whatever lot is open.
# The new names are read through their modules while a test runs (histories_module, portfolio_module) and the analysis
# is asked for by its string: before Y-30 only these tests fail — AttributeError, ValueError ('MARKET_PRICE_HISTORY' is
# not a valid LotAnalysisType) — and the rest of the file still collects. Each docstring says what it reads today. The
# service-level contract is in test_financial/test_lots_market_price_history.py.

_MARKET_PRICE_HISTORY = "MARKET_PRICE_HISTORY"


class TestTheMarketPriceLineBuilder:
    """build_market_price_history(estimated_market_prices, history_dates, target_currency) and the point it builds."""

    def test_build_market_price_history_one_point_per_history_date_with_a_mark(self):
        """Five history days, 10–14 Jan 2024; marks on 13, 10 and 11 Jan (given in that order) and on 20 Jan, outside the
        history. One point per history day with a mark, in the history's order: 10 Jan (10, estimated), 11 Jan (11,
        estimated), 13 Jan (12.5, not estimated). 12 and 14 Jan have no mark, so no point; 20 Jan is no history day, so no
        point either. Every point is in the target currency given — USD here, never the response's default —, its
        ``estimated`` the mark's.

        Today: AttributeError — lots/histories.py has no build_market_price_history.
        """
        points = histories_module.build_market_price_history(
            estimated_market_prices={
                date(2024, 1, 13): (D("12.5"), False),
                date(2024, 1, 10): (D("10"), True),
                date(2024, 1, 20): (D("99"), False),
                date(2024, 1, 11): (D("11"), True),
            },
            history_dates=_days(date(2024, 1, 10), 5),
            target_currency="USD",
        )

        assert [(point.date, point.market_price, point.currency, point.estimated) for point in points] == [
            (date(2024, 1, 10), D("10"), "USD", True),
            (date(2024, 1, 11), D("11"), "USD", True),
            (date(2024, 1, 13), D("12.5"), "USD", False),
        ]

    def test_build_market_price_history_without_a_mark_has_no_point(self):
        """No mark on any history day: an empty line, not an error.

        Today: AttributeError — lots/histories.py has no build_market_price_history.
        """
        points = histories_module.build_market_price_history(estimated_market_prices={}, history_dates=_days(date(2024, 1, 10), 3), target_currency="EUR")

        assert points == []

    def test_market_price_history_point_has_no_lot_id(self):
        """MarketPriceHistoryPoint, a market price with no lot: ``date``, ``market_price``, ``currency``,
        ``estimated`` — False unless said —, plus its ``change_ratio`` (the line's percentage view, None unless set), a strict model (an extra field, ``lot_id`` included, is refused) whose
        ``currency`` must be an ISO code.

        Today: AttributeError — schemas/portfolio.py has no MarketPriceHistoryPoint.
        """
        point_type = portfolio_module.MarketPriceHistoryPoint

        assert set(point_type.model_fields) == {"date", "through", "market_price", "currency", "estimated", "change_ratio"}
        point = point_type(date=date(2024, 1, 10), through=date(2024, 1, 10), market_price=D("10"), currency="USD")
        assert (point.date, point.market_price, point.currency, point.estimated, point.change_ratio) == (date(2024, 1, 10), D("10"), "USD", False, None)
        with pytest.raises(ValueError):
            point_type(date=date(2024, 1, 10), through=date(2024, 1, 10), market_price=D("10"), currency="USD", lot_id=1)
        with pytest.raises(ValueError):
            point_type(date=date(2024, 1, 10), through=date(2024, 1, 10), market_price=D("10"), currency="NOT-A-CODE")


class TestTheMarketPriceLineOfALongOpenedLot:
    """get_lots_analysis on the rows of R13-SEC8-2 (``_sec8_analysis``: a lot opened on 1890-01-01, a close of 150 on
    5 Jan 1900, read on 10 Jan 1900), the market price line alone: in EUR no rate is asked, nothing reaches a database."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("date_from", [pytest.param(None, id="no-date_from"), pytest.param(date(1, 1, 1), id="date_from-day-one")])
    async def test_the_market_price_history_starts_on_the_first_transaction(self, monkeypatch, date_from):
        """Two steps: from the BUY's day to 4 Jan 1900 the BUY's 120 a unit, carried (a trade's mark: estimated); from the
        close's day, 5 Jan 1900, to the reading day, 150 (not estimated). With the floor the line started on 1900-01-01."""
        response, _ = await _sec8_analysis(monkeypatch, date_from=date_from, analyses=[_MARKET_PRICE_HISTORY])

        assert [(point.date, point.through, point.market_price, point.estimated) for point in response.market_price_history] == [
            (_SEC8_OPENED, date(1900, 1, 4), D("120"), True),
            (_SEC8_QUOTED, _SEC8_END, D("150"), False),
        ]

    @pytest.mark.asyncio
    async def test_the_market_price_history_starts_on_the_first_mark(self, monkeypatch):
        """The same rows, the lot opened by an ADJUSTMENT of 10 at a cost of 120 EUR a unit instead of the BUY — a cost,
        never a price —, so nothing marks a day before the close of 5 Jan 1900: one step, from 5 Jan to 10 Jan, 150 (not
        estimated)."""
        adjustment = _tx(1, tx_type=TransactionType.ADJUSTMENT, tx_date=_SEC8_OPENED, quantity=D("10"), amount=D("0"), currency=None, cost_basis_override=D("120"), cost_basis_currency="EUR")

        response, _ = await _sec8_analysis(monkeypatch, date_from=None, opening=adjustment, analyses=[_MARKET_PRICE_HISTORY])

        assert [(point.date, point.through, point.market_price, point.estimated) for point in response.market_price_history] == [(_SEC8_QUOTED, _SEC8_END, D("150"), False)]


# --------------------------------------------------------------------------- #
# Project 69, L3a — both matching methods in one request (D1b, D11)
# --------------------------------------------------------------------------- #


class _StepsWithAHole:
    """A unit-rate reader with one flat rate from the first day of the calendar on, except on ``hole``: no rate that day.

    A stored rate is carried forward from its first row (``unit_rate_steps``), so a day with no rate after a day with one
    cannot come from the database: there, «one method COMPLETE, the other DEGRADED» does not happen. Different gaps per
    method do, when a pair has no row before the dates the methods ask: both are DEGRADED, with different dates. The hole
    stands for a conversion one method asks and the other never does."""

    def __init__(self, rate: Decimal, hole: date | None = None) -> None:
        self.rate = rate
        self.hole = hole
        self.days = (date(1, 1, 1),)
        self.values = (rate,)

    def at(self, day: date) -> Decimal | None:
        return None if day == self.hole else self.rate


def _stub_rate_readers(monkeypatch, readers: dict[str, _StepsWithAHole]) -> list[dict[tuple[str, str], list[tuple[date, date]]]]:
    """``conversions.unit_rate_steps`` replaced by the readers given, by source currency; the list it fills with each call."""
    calls: list[dict[tuple[str, str], list[tuple[date, date]]]] = []

    async def unit_rate_steps(_session, requests):
        calls.append({pair: list(windows) for pair, windows in requests.items()})
        return {pair: readers[pair[0]] for pair in requests if pair[0] in readers}

    monkeypatch.setattr(conversions_module, "unit_rate_steps", unit_rate_steps)
    return calls


def _gap_dates(resolver: FxRateResolver) -> list[tuple[str, list[date]]]:
    return [(gap.pair, sorted(gap.dates)) for gap in resolver.missing_pairs()]


class TestFxRateResolverReadOnlyCopy:
    """L3a (consultant's opinion on L3, (c)): one load on the union of what the methods ask, then one read-only copy per
    method. The copy reads the rates already loaded, starts with the gaps already recorded and keeps its own; it asks and
    loads nothing. ``need_days`` reads an identical window once: the market series asks it once per method."""

    _DAY = date(2024, 1, 10)

    @pytest.mark.asyncio
    async def test_an_identical_window_asked_twice_is_read_once(self, monkeypatch):
        calls = _stub_unit_rate_steps(monkeypatch, {"USD": D("1.25")})
        resolver = FxRateResolver("EUR")
        resolver.need_days("USD", self._DAY, self._DAY + timedelta(days=9))
        resolver.need_days("USD", self._DAY, self._DAY + timedelta(days=9))
        resolver.need_days("USD", self._DAY, self._DAY + timedelta(days=10))
        await resolver.load(None)
        assert calls == [{("USD", "EUR"): [(self._DAY, self._DAY + timedelta(days=9)), (self._DAY, self._DAY + timedelta(days=10))]}]

    @pytest.mark.asyncio
    async def test_a_copy_reads_the_loaded_rates_and_keeps_its_own_gaps(self, monkeypatch):
        """The base resolver loads USD and GBP (GBP has no rate) and records the GBP gap of the 10th: both copies start with
        it. One copy converts on a day nobody asked: its gap is its own, the other copy and the base never see it."""
        _stub_unit_rate_steps(monkeypatch, {"USD": D("1.25"), "GBP": None})
        base = FxRateResolver("EUR")
        base.need("USD", self._DAY)
        base.need("GBP", self._DAY)
        await base.load(None)
        assert base.convert(D("1"), "GBP", self._DAY) is None, "precondition: GBP has no rate"
        first, second = base.read_only_copy(), base.read_only_copy()

        assert first.convert(D("100"), "USD", self._DAY) == D("125.00")
        assert first.convert(D("100"), "USD", self._DAY + timedelta(days=1)) is None
        assert _gap_dates(first) == [("GBP/EUR", [self._DAY]), ("USD/EUR", [self._DAY + timedelta(days=1)])]
        assert _gap_dates(second) == [("GBP/EUR", [self._DAY])]
        assert _gap_dates(base) == [("GBP/EUR", [self._DAY])]

    @pytest.mark.asyncio
    async def test_a_copy_asks_and_loads_nothing(self, monkeypatch):
        _stub_unit_rate_steps(monkeypatch, {"USD": D("1.25")})
        base = FxRateResolver("EUR")
        base.need("USD", self._DAY)
        await base.load(None)
        copy = base.read_only_copy()
        with pytest.raises(RuntimeError):
            copy.need("USD", self._DAY + timedelta(days=1))
        with pytest.raises(RuntimeError):
            copy.need_days("USD", self._DAY, self._DAY + timedelta(days=1))
        with pytest.raises(RuntimeError):
            await copy.load(None)

    def test_a_copy_is_made_after_the_load(self):
        """A rate asked and not loaded yet would be missing in every copy: the copy is refused until the load."""
        base = FxRateResolver("EUR")
        base.need("USD", self._DAY)
        with pytest.raises(RuntimeError):
            base.read_only_copy()


def _service_on_rows(monkeypatch, rows: list[Transaction], *, shorting: bool = False) -> LotsAnalysisService:
    """The service on in-memory rows: asset 7 in EUR, broker 1 alone in scope, no price, split, income or cost."""
    service = LotsAnalysisService(db=_SessionWithTheAsset(SimpleNamespace(id=7, display_name="X", currency="EUR", quote_base_quantity=1)))
    loaded = {
        "_get_scope_broker_ids": [1],
        "_load_transactions": sorted(rows, key=lambda row: (row.date, row.id)),
        "_load_split_ratios": {},
        "_load_broker_shorting": {1: shorting},
        "_load_prices": [],
        "_load_income_transactions": [],
        "_load_cost_transactions": [],
    }
    for name, value in loaded.items():
        monkeypatch.setattr(service, name, _loader_returning(value))
    # Project 66, M1b: the facts of the loaded charges' parents, read by id (none here). Not strict until the loader
    # exists — TestALinkedFeeWhoseTradeIsAfterTheEnd stubs it strictly.
    monkeypatch.setattr(service, "_load_linked_parents", _loader_returning({}), raising=False)
    # The gap report classifies a missing rate by the configured pairs: none here (a read of the session otherwise).
    monkeypatch.setattr(lots_service_module, "load_configured_fx_pair_sets", _loader_returning((set(), set())))
    return service


class TestBothMatchingMethods:
    """L3a: one request computes the methods asked for (D1b) and answers them side by side (D11): the common parts once,
    ``methods[method]`` with everything the replay decides, each with its own status and data quality."""

    _JAN_10, _FEB_10, _MAR_1 = date(2024, 1, 10), date(2024, 2, 10), date(2024, 3, 1)

    @pytest.mark.asyncio
    async def test_a_rate_only_one_method_asks_degrades_that_method_only(self, monkeypatch):
        """Lot 1 is bought in USD, lot 2 in GBP; 5 units are sold on 1 Mar. FIFO closes part of lot 1, LIFO part of lot 2, so
        the Gantt asks the USD rate of 1 Mar in FIFO only. With no USD rate that day FIFO is DEGRADED with that gap, and
        LIFO, which never asked it, stays COMPLETE (opinion on L3, (b): the conversion gaps are per method). A reader with
        a hole stands in for the database, where a later day always carries an earlier rate: there the gaps can differ by
        method only before a pair's first row, and then both methods are DEGRADED (see ``_StepsWithAHole``)."""
        rows = [
            _tx(1, tx_date=self._JAN_10, quantity=D("10"), amount=D("-1000"), currency="USD"),
            _tx(2, tx_date=self._FEB_10, quantity=D("10"), amount=D("-900"), currency="GBP"),
            _tx(3, tx_type=TransactionType.SELL, tx_date=self._MAR_1, quantity=D("-5"), amount=D("600"), currency="EUR"),
        ]
        _stub_rate_readers(monkeypatch, {"USD": _StepsWithAHole(D("0.9"), hole=self._MAR_1), "GBP": _StepsWithAHole(D("1.1"))})
        response = await _service_on_rows(monkeypatch, rows).get_lots_analysis_methods(
            user_id=1,
            asset_id=7,
            broker_ids=[1],
            date_from=None,
            date_to=_MAR_20,
            target_currency="EUR",
            selected_lot_ids=None,
            requested_analyses=[LotAnalysisType.GANTT_TOPOLOGY],
            matching_methods=[LotMatchingMethod.FIFO, LotMatchingMethod.LIFO],
        )

        fifo, lifo = response.methods[LotMatchingMethod.FIFO], response.methods[LotMatchingMethod.LIFO]
        fifo_starts = {(segment.lot_id, segment.start_date) for segment in fifo.gantt_segments or []}
        lifo_starts = {(segment.lot_id, segment.start_date) for segment in lifo.gantt_segments or []}
        assert (1, self._MAR_1) in fifo_starts and (1, self._MAR_1) not in lifo_starts, f"precondition: only FIFO splits lot 1 on 1 Mar: {fifo_starts} / {lifo_starts}"
        assert (fifo.calculation_status, [(gap.pair, sorted(gap.dates)) for gap in fifo.data_quality.missing_fx_pairs]) == ("DEGRADED", [("USD/EUR", [self._MAR_1])])
        assert (lifo.calculation_status, lifo.data_quality.missing_fx_pairs) == ("COMPLETE", [])

    def test_an_empty_scope_answers_every_method_asked(self):
        """No broker in scope or no transaction: each method asked has its block, COMPLETE with an empty report, in the order
        asked; the common parts carry the methods in the metadata."""
        response = _svc()._empty_response(
            asset_id=7,
            target_currency="EUR",
            requested_analyses=[LotAnalysisType.LOT_SUMMARY],
            broker_ids=[],
            selected_lot_ids=None,
            requested_date_from=None,
            requested_date_to=date(2024, 6, 1),
            computed_date_from=None,
            computed_date_to=date(2024, 6, 1),
            status="COMPLETE",
            matching_methods=[LotMatchingMethod.LIFO, LotMatchingMethod.FIFO],
        )
        assert list(response.methods) == [LotMatchingMethod.LIFO, LotMatchingMethod.FIFO]
        assert response.calculation_metadata.matching_methods == [LotMatchingMethod.LIFO, LotMatchingMethod.FIFO]
        for block in response.methods.values():
            assert (block.calculation_status, block.data_quality.issues, block.lots, block.asset_orphan_income) == ("COMPLETE", [], None, D("0"))

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("methods", "message"),
        [
            pytest.param([], "matching_methods must not be empty", id="empty"),
            pytest.param([LotMatchingMethod.FIFO, LotMatchingMethod.FIFO], "matching_methods must not repeat a method", id="repeated"),
        ],
    )
    async def test_an_empty_or_repeated_method_list_is_rejected_before_any_query(self, methods, message):
        with pytest.raises(ValueError, match=message):
            await _svc().get_lots_analysis_methods(
                user_id=1,
                asset_id=7,
                broker_ids=None,
                date_from=None,
                date_to=None,
                target_currency="EUR",
                selected_lot_ids=None,
                requested_analyses=[LotAnalysisType.LOT_SUMMARY],
                matching_methods=methods,
            )

    def test_the_single_method_reading_is_the_common_parts_and_one_block(self):
        """The flat reading the Python callers keep (AI Export stays FIFO, D7) is derived, never a second model kept by
        hand: its fields are the common ones and a block's, each once, and ``reading`` fills them from the two."""
        common, block = set(LotsAnalysisCommon.model_fields), set(LotsMethodAnalysis.model_fields)
        assert not common & block
        assert set(LotsAnalysisResponse.model_fields) == common | block
        response = _svc()._empty_response(
            asset_id=7,
            target_currency="EUR",
            requested_analyses=[LotAnalysisType.LOT_SUMMARY],
            broker_ids=[3],
            selected_lot_ids=None,
            requested_date_from=None,
            requested_date_to=date(2024, 6, 1),
            computed_date_from=None,
            computed_date_to=date(2024, 6, 1),
            status="COMPLETE",
            matching_methods=[LotMatchingMethod.FIFO, LotMatchingMethod.LIFO],
        )
        reading = response.reading(LotMatchingMethod.LIFO)
        assert isinstance(reading, LotsAnalysisResponse)
        assert (reading.asset_id, reading.calculation_metadata.broker_ids, reading.calculation_status) == (7, [3], "COMPLETE")
        with pytest.raises(KeyError):
            _svc()._empty_response(
                asset_id=7,
                target_currency="EUR",
                requested_analyses=[LotAnalysisType.LOT_SUMMARY],
                broker_ids=[],
                selected_lot_ids=None,
                requested_date_from=None,
                requested_date_to=None,
                computed_date_from=None,
                computed_date_to=None,
                status="COMPLETE",
                matching_methods=[LotMatchingMethod.FIFO],
            ).reading(LotMatchingMethod.LIFO)


# --------------------------------------------------------------------------- #
# Project 66, M1 — a charge linked to a trade goes on that trade's lots
# --------------------------------------------------------------------------- #


class TestTheCostEventsCarryTheirParent:
    def test_build_cost_economic_events_copies_the_parent_transaction(self):
        """The engine finds a charge's trade through the event: the builder copies ``parent_transaction_id`` as it is."""
        linked = _tx(2, tx_type=TransactionType.FEE, quantity=D("0"), amount=D("-5"))
        linked.parent_transaction_id = 1
        unlinked = _tx(3, tx_type=TransactionType.TAX, quantity=D("0"), amount=D("-2"))
        events = build_cost_economic_events(cost_transactions=[linked, unlinked], fx_resolver=_resolver("EUR"), asset_currency="EUR", target_currency="EUR")

        assert [(event.transaction_id, event.parent_transaction_id) for event in events] == [(2, 1), (3, None)]

    def test_income_events_carry_no_parent(self):
        """An income is never a charge, so its event has no parent. A charge linked to it carries the link (M2, LINKED_INCOME:
        ``TestALinkedFeeOnItsIncome``), never the income."""
        [event] = build_income_economic_events(
            income_transactions=[_tx(1, tx_type=TransactionType.DIVIDEND, quantity=D("0"), amount=D("50"))],
            fx_resolver=_resolver("EUR"),
            asset_currency="EUR",
            target_currency="EUR",
        )

        assert event.parent_transaction_id is None


class TestALinkedFeeInBothMatchingMethods:
    """get_lots_analysis_methods on in-memory rows: a FEE linked to a SELL lands on the lots each method's SELL closed."""

    _JAN_10, _FEB_10, _MAR_1, _MAR_5 = date(2024, 1, 10), date(2024, 2, 10), date(2024, 3, 1), date(2024, 3, 5)

    @pytest.mark.asyncio
    async def test_the_fee_follows_the_closures_of_each_method(self, monkeypatch):
        """Lots 1 (10 Jan) and 2 (10 Feb), 10 units sold on 1 Mar: FIFO closes lot 1, LIFO lot 2. The FEE of 5 Mar is linked
        to the SELL. Today it takes OPEN_LOTS_FALLBACK and lands on the lot each method left open — the other one."""
        rows = [
            _tx(1, tx_date=self._JAN_10, quantity=D("10"), amount=D("-1000")),
            _tx(2, tx_date=self._FEB_10, quantity=D("10"), amount=D("-900")),
            _tx(3, tx_type=TransactionType.SELL, tx_date=self._MAR_1, quantity=D("-10"), amount=D("1200")),
        ]
        fee = _tx(4, tx_type=TransactionType.FEE, tx_date=self._MAR_5, quantity=D("0"), amount=D("-5"))
        fee.parent_transaction_id = 3
        service = _service_on_rows(monkeypatch, rows)
        monkeypatch.setattr(service, "_load_cost_transactions", _loader_returning([fee]))

        response = await service.get_lots_analysis_methods(
            user_id=1,
            asset_id=7,
            broker_ids=[1],
            date_from=None,
            date_to=_MAR_20,
            target_currency="EUR",
            selected_lot_ids=None,
            requested_analyses=[LotAnalysisType.LOT_SUMMARY],
            matching_methods=[LotMatchingMethod.FIFO, LotMatchingMethod.LIFO],
        )

        for method, closed_lot, open_lot in ((LotMatchingMethod.FIFO, 1, 2), (LotMatchingMethod.LIFO, 2, 1)):
            block = response.methods[method]
            fees = {lot.lot_id: lot.allocated_fees for lot in block.lots or []}
            assert (fees.get(closed_lot), fees.get(open_lot)) == (D("5"), D("0")), method
            assert [(group.rule, group.source_transaction_ids) for group in block.economic_allocation_groups or []] == [("LINKED_TRADE", [4])], method
            assert block.asset_orphan_fees == D("0"), method


# --------------------------------------------------------------------------- #
# Project 66, M1b — a charge linked to a trade after the end of the analysis waits, orphan
# --------------------------------------------------------------------------- #

_AFTER_RANGE = "ASSET_COST_LINKED_PARENT_AFTER_RANGE"


def _linked_parent(day: date, tx_type: str = "BUY", broker_id: int = 1):
    """The facts of a charge's parent the service reads (M1b): resolved on the module when called, so this file collects
    before ``LinkedParent`` exists and only the tests that need it are red."""
    return fifo_models.LinkedParent(date=day, type=tx_type, broker_id=broker_id)


class TestTheCostEventsCarryTheirParentFacts:
    def test_build_cost_economic_events_copies_the_parent_facts(self):
        """The service hands the builder the parents it read (id → facts); the builder copies each charge's onto its event:
        none for an unlinked charge, none for a parent the map does not hold. ``parent_transaction_id`` stays as it is."""
        facts = _linked_parent(date(2024, 3, 12))
        linked = _tx(2, tx_type=TransactionType.FEE, quantity=D("0"), amount=D("-5"))
        linked.parent_transaction_id = 1
        unknown = _tx(3, tx_type=TransactionType.TAX, quantity=D("0"), amount=D("-2"))
        unknown.parent_transaction_id = 9
        unlinked = _tx(4, tx_type=TransactionType.FEE, quantity=D("0"), amount=D("-1"))
        events = build_cost_economic_events(cost_transactions=[linked, unknown, unlinked], fx_resolver=_resolver("EUR"), asset_currency="EUR", target_currency="EUR", parents={1: facts})

        assert [(event.transaction_id, event.parent_transaction_id, event.parent) for event in events] == [(2, 1, facts), (3, 9, None), (4, None, None)]

    def test_without_a_map_no_cost_event_knows_its_parent(self):
        linked = _tx(2, tx_type=TransactionType.FEE, quantity=D("0"), amount=D("-5"))
        linked.parent_transaction_id = 1
        [event] = build_cost_economic_events(cost_transactions=[linked], fx_resolver=_resolver("EUR"), asset_currency="EUR", target_currency="EUR")

        assert (event.parent_transaction_id, event.parent) == (1, None)


class TestTheAfterRangeIssueIsAnOrphanWarning:
    """``_build_data_quality_report`` on the engine's issue: a WARNING with its message key, and — as an orphan code — its
    amount stated in its own currency when the charge has no rate (the real ``withheld_economics`` marks the group)."""

    def _group(self) -> EconomicAllocationGroup:
        # The waiting group of a FEE of 9 VND: no rate, so the engine was handed the native placeholder as target.
        return EconomicAllocationGroup(
            economic_type="FEE",
            asset_id=7,
            broker_id=1,
            date=date(2024, 3, 10),
            native_currency="VND",
            target_currency="EUR",
            rule="LINKED_TRADE",
            source_transaction_ids=(4,),
            native_pool_total=D("9"),
            target_pool_total=D("9"),
            operation_allocations=(),
            native_orphan=D("9"),
            target_orphan=D("9"),
        )

    def _issue(self) -> FifoDataQualityIssue:
        return FifoDataQualityIssue(
            code=_AFTER_RANGE,
            transaction_id=4,
            broker_id=1,
            params={"economic_type": "FEE", "as_of_date": "2024-03-10", "target_amount": D("9"), "target_currency": "EUR", "parent_transaction_id": 2, "parent_date": "2024-03-12"},
        )

    @pytest.mark.parametrize(("unconvertible", "stated"), [pytest.param({4}, (D("9"), "VND"), id="without-rate"), pytest.param(set(), (D("9"), "EUR"), id="with-rate")])
    def test_the_issue_is_a_warning_with_its_key_and_its_amount_in_a_known_currency(self, unconvertible, stated):
        groups = [self._group()]
        withheld = withheld_economics(groups, unconvertible_event_ids=unconvertible, unconvertible_trade_ids=set(), trade_currency_by_id={})
        [issue] = _svc()._build_data_quality_report([self._issue()], groups, withheld).issues

        assert (issue.code, issue.severity, issue.message_i18n_key) == (_AFTER_RANGE, IssueSeverity.WARNING, "dataQuality.assetCostLinkedParentAfterRange")
        params = issue.message_params
        assert (params["transaction_id"], params["broker_id"], params["economic_type"], params["as_of_date"]) == (4, 1, "FEE", "2024-03-10")
        assert (params["target_amount"], params["target_currency"]) == stated
        assert (params["parent_transaction_id"], params["parent_date"]) == (2, "2024-03-12")


class TestALinkedFeeWhoseTradeIsAfterTheEnd:
    """get_lots_analysis_methods on in-memory rows: the service reads the parent the trades loader never returns (it stops at
    the end) and hands its facts to the engine, which leaves the FEE waiting in both matching methods."""

    _JAN_10, _MAR_10, _MAR_11, _MAR_12 = date(2024, 1, 10), date(2024, 3, 10), date(2024, 3, 11), date(2024, 3, 12)

    @pytest.mark.asyncio
    async def test_the_parent_facts_reach_the_engine_and_the_wait_is_reported(self, monkeypatch):
        """Lot 1 of 10 Jan is open; FEE 4 of 10 Mar is linked to BUY 2 of 12 Mar; the analysis ends on 11 Mar, so the trades
        loader returns lot 1 only. Without the parent's facts the FEE would take OPEN_LOTS_FALLBACK onto lot 1 (M1)."""
        fee = _tx(4, tx_type=TransactionType.FEE, tx_date=self._MAR_10, quantity=D("0"), amount=D("-5"))
        fee.parent_transaction_id = 2
        service = _service_on_rows(monkeypatch, [_tx(1, tx_date=self._JAN_10, quantity=D("10"), amount=D("-1000"))])
        monkeypatch.setattr(service, "_load_cost_transactions", _loader_returning([fee]))
        # Strict: the loader of the parents' facts must exist (M1b), and it answers with BUY 2's.
        monkeypatch.setattr(service, "_load_linked_parents", _loader_returning({2: _linked_parent(self._MAR_12)}))

        response = await service.get_lots_analysis_methods(
            user_id=1,
            asset_id=7,
            broker_ids=[1],
            date_from=None,
            date_to=self._MAR_11,
            target_currency="EUR",
            selected_lot_ids=None,
            requested_analyses=[LotAnalysisType.LOT_SUMMARY],
            matching_methods=[LotMatchingMethod.FIFO, LotMatchingMethod.LIFO],
        )

        for method in (LotMatchingMethod.FIFO, LotMatchingMethod.LIFO):
            block = response.methods[method]
            assert {lot.lot_id: lot.allocated_fees for lot in block.lots or []} == {1: D("0")}, method
            groups = [(group.rule, group.source_transaction_ids, group.operation_allocations, group.native_orphan, group.target_orphan) for group in block.economic_allocation_groups or []]
            assert groups == [("LINKED_TRADE", [4], [], D("5"), D("5"))], method
            assert block.asset_orphan_fees == D("5"), method
            assert block.data_quality is not None, method
            issues = [issue for issue in block.data_quality.issues if issue.code == _AFTER_RANGE]
            assert len(issues) == 1, (method, block.data_quality.issues)
            assert (issues[0].severity, issues[0].message_i18n_key) == (IssueSeverity.WARNING, "dataQuality.assetCostLinkedParentAfterRange"), method
            expected = {"transaction_id": 4, "broker_id": 1, "economic_type": "FEE", "as_of_date": "2024-03-10", "target_amount": D("5"), "target_currency": "EUR", "parent_transaction_id": 2, "parent_date": "2024-03-12"}
            assert {name: issues[0].message_params.get(name) for name in expected} == expected, method
            assert "ASSET_COST_NO_ELIGIBLE_LOTS" not in {issue.code for issue in block.data_quality.issues}, method


# --------------------------------------------------------------------------- #
# Project 66, M2 — a charge linked to an income goes on the lots that earned it
# --------------------------------------------------------------------------- #
# The rule and the code are strings: the file collects before the service knows them.

_LINKED_INCOME = "LINKED_INCOME"
_INCOME_ORPHAN = "ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS"


def _lot_weights(group) -> list[tuple[int, Decimal]]:
    """(lot id, weight) of every lot allocation of an audit group of the response, in its order."""
    return [(allocation.lot_id, allocation.weight) for operation in group.operation_allocations for allocation in operation.lot_allocations]


class TestALinkedFeeOnItsIncome:
    """get_lots_analysis_methods on in-memory rows: the income loader, the charges loader and the parents' read hand the
    engine a FEE linked to a DIVIDEND; in both matching methods it lands on the lots each method left holding the day
    before the dividend, as the dividend does."""

    _JAN_10, _FEB_10, _MAR_1, _MAR_10, _MAR_11, _MAR_12, _MAR_13 = date(2024, 1, 10), date(2024, 2, 10), date(2024, 3, 1), date(2024, 3, 10), date(2024, 3, 11), date(2024, 3, 12), date(2024, 3, 13)

    def _held(self) -> list[Transaction]:
        """Lots 1 (10 Jan) and 2 (10 Feb), 10 units each; 5 units sold on 1 Mar: FIFO leaves 5 + 10, LIFO 10 + 5."""
        return [
            _tx(1, tx_date=self._JAN_10, quantity=D("10"), amount=D("-1000")),
            _tx(2, tx_date=self._FEB_10, quantity=D("10"), amount=D("-900")),
            _tx(3, tx_type=TransactionType.SELL, tx_date=self._MAR_1, quantity=D("-5"), amount=D("600")),
        ]

    async def _analysis(self, monkeypatch, rows: list[Transaction], *, income: list[Transaction], fee: Transaction, parents: dict, date_to: date):
        service = _service_on_rows(monkeypatch, rows)
        monkeypatch.setattr(service, "_load_income_transactions", _loader_returning(income))
        monkeypatch.setattr(service, "_load_cost_transactions", _loader_returning([fee]))
        monkeypatch.setattr(service, "_load_linked_parents", _loader_returning(parents))
        return await service.get_lots_analysis_methods(
            user_id=1,
            asset_id=7,
            broker_ids=[1],
            date_from=None,
            date_to=date_to,
            target_currency="EUR",
            selected_lot_ids=None,
            requested_analyses=[LotAnalysisType.LOT_SUMMARY],
            matching_methods=[LotMatchingMethod.FIFO, LotMatchingMethod.LIFO],
        )

    def _fee(self, day: date, amount: Decimal = D("-3")) -> Transaction:
        fee = _tx(4, tx_type=TransactionType.FEE, tx_date=day, quantity=D("0"), amount=amount)
        fee.parent_transaction_id = 5
        return fee

    @pytest.mark.asyncio
    async def test_the_fee_follows_the_lots_that_earned_the_dividend_in_each_method(self, monkeypatch):
        """Dividend 5 of 30 € on 10 Mar; BUY 6 opens lot 6 on 12 Mar; FEE 4 of 3 € on 13 Mar is linked to the dividend.
        Before M2 the FEE took PREVIOUS_DAY_TRADES onto lot 6; now FIFO 1 / 2 and LIFO 2 / 1, lot 6 nothing — the shares
        and the lots of the dividend's own ASSET_INCOME_HOLDINGS group, in one INCOME operation naming it."""
        dividend = _tx(5, tx_type=TransactionType.DIVIDEND, tx_date=self._MAR_10, quantity=D("0"), amount=D("30"))
        rows = [*self._held(), _tx(6, tx_date=self._MAR_12, quantity=D("10"), amount=D("-1000"))]
        response = await self._analysis(monkeypatch, rows, income=[dividend], fee=self._fee(self._MAR_13), parents={5: _linked_parent(self._MAR_10, "DIVIDEND")}, date_to=_MAR_20)

        for method, expected in ((LotMatchingMethod.FIFO, {1: D("1"), 2: D("2"), 6: D("0")}), (LotMatchingMethod.LIFO, {1: D("2"), 2: D("1"), 6: D("0")})):
            block = response.methods[method]
            fees = {lot.lot_id: lot.allocated_fees for lot in block.lots or []}
            assert {lot: fees.get(lot) for lot in expected} == expected, method
            groups = block.economic_allocation_groups or []
            [income] = [group for group in groups if 5 in group.source_transaction_ids]
            [linked] = [group for group in groups if 4 in group.source_transaction_ids]
            assert income.rule == "ASSET_INCOME_HOLDINGS", method
            assert (linked.rule, linked.source_transaction_ids, linked.date) == (_LINKED_INCOME, [4], self._MAR_13), method
            assert [(operation.context, operation.operation_transaction_id) for operation in linked.operation_allocations] == [("INCOME", 5)], method
            assert _lot_weights(linked) == _lot_weights(income), method
            assert (linked.target_orphan, block.asset_orphan_fees) == (D("0"), D("0")), method

    @pytest.mark.asyncio
    async def test_a_fee_whose_dividend_is_after_the_end_waits(self, monkeypatch):
        """Dividend 5 of 12 Mar, after the end (11 Mar): the income loader stops at the end and never returns it, the parents'
        read does. FEE 4 of 10 Mar waits, as M1b: an empty LINKED_INCOME group and the after-range warning, in both
        methods. Before M2: OPEN_LOTS_FALLBACK onto the lots left open."""
        response = await self._analysis(monkeypatch, self._held(), income=[], fee=self._fee(self._MAR_10), parents={5: _linked_parent(self._MAR_12, "DIVIDEND")}, date_to=self._MAR_11)

        for method in (LotMatchingMethod.FIFO, LotMatchingMethod.LIFO):
            block = response.methods[method]
            assert {lot.lot_id: lot.allocated_fees for lot in block.lots or []} == {1: D("0"), 2: D("0")}, method
            groups = [(group.rule, group.source_transaction_ids, group.operation_allocations, group.native_orphan, group.target_orphan) for group in block.economic_allocation_groups or []]
            assert groups == [(_LINKED_INCOME, [4], [], D("3"), D("3"))], method
            assert block.asset_orphan_fees == D("3"), method
            assert block.data_quality is not None, method
            issues = [issue for issue in block.data_quality.issues if issue.code == _AFTER_RANGE]
            assert len(issues) == 1, (method, block.data_quality.issues)
            assert (issues[0].severity, issues[0].message_i18n_key) == (IssueSeverity.WARNING, "dataQuality.assetCostLinkedParentAfterRange"), method
            expected = {"transaction_id": 4, "broker_id": 1, "economic_type": "FEE", "as_of_date": "2024-03-10", "target_amount": D("3"), "target_currency": "EUR", "parent_transaction_id": 5, "parent_date": "2024-03-12"}
            assert {name: issues[0].message_params.get(name) for name in expected} == expected, method

    @pytest.mark.asyncio
    async def test_a_fee_linked_to_an_orphan_dividend_is_an_orphan_warning(self, monkeypatch):
        """Lot 1 is bought on the dividend's day (10 Mar): nothing was held on 9 Mar, so the dividend is orphan, and so is
        FEE 4 of 13 Mar linked to it (D12) — with its own warning, dated on the FEE and naming the dividend (§8). Before M2
        the FEE took OPEN_LOTS_FALLBACK onto lot 1."""
        dividend = _tx(5, tx_type=TransactionType.DIVIDEND, tx_date=self._MAR_10, quantity=D("0"), amount=D("30"))
        rows = [_tx(1, tx_date=self._MAR_10, quantity=D("10"), amount=D("-1000"))]
        response = await self._analysis(monkeypatch, rows, income=[dividend], fee=self._fee(self._MAR_13), parents={5: _linked_parent(self._MAR_10, "DIVIDEND")}, date_to=_MAR_20)

        for method in (LotMatchingMethod.FIFO, LotMatchingMethod.LIFO):
            block = response.methods[method]
            assert {lot.lot_id: lot.allocated_fees for lot in block.lots or []} == {1: D("0")}, method
            [linked] = [group for group in block.economic_allocation_groups or [] if 4 in group.source_transaction_ids]
            assert (linked.rule, linked.operation_allocations, linked.native_orphan, linked.target_orphan) == (_LINKED_INCOME, [], D("3"), D("3")), method
            assert (block.asset_orphan_fees, block.asset_orphan_income) == (D("3"), D("30")), method
            assert block.data_quality is not None, method
            codes = {issue.code for issue in block.data_quality.issues}
            assert "ASSET_COST_NO_ELIGIBLE_LOTS" not in codes, method
            issues = [issue for issue in block.data_quality.issues if issue.code == _INCOME_ORPHAN]
            assert len(issues) == 1, (method, block.data_quality.issues)
            assert (issues[0].severity, issues[0].message_i18n_key) == (IssueSeverity.WARNING, "dataQuality.assetCostLinkedIncomeNoEligibleLots"), method
            expected = {"transaction_id": 4, "broker_id": 1, "economic_type": "FEE", "as_of_date": "2024-03-13", "target_amount": D("3"), "target_currency": "EUR", "parent_transaction_id": 5, "parent_date": "2024-03-10"}
            assert {name: issues[0].message_params.get(name) for name in expected} == expected, method


class TestTheLinkedIncomeOrphanIssueIsAnOrphanWarning:
    """``_build_data_quality_report`` on the engine's new issue (§8): a WARNING with its message key, and — as an orphan
    code — its amount stated in its own currency when the charge has no rate (the real ``withheld_economics`` marks it)."""

    def _group(self) -> EconomicAllocationGroup:
        # The orphan group of a FEE of 9 VND linked to an orphan dividend: no rate, so the engine was handed the native
        # placeholder as target.
        return EconomicAllocationGroup(
            economic_type="FEE",
            asset_id=7,
            broker_id=1,
            date=date(2024, 3, 13),
            native_currency="VND",
            target_currency="EUR",
            rule=_LINKED_INCOME,
            source_transaction_ids=(4,),
            native_pool_total=D("9"),
            target_pool_total=D("9"),
            operation_allocations=(),
            native_orphan=D("9"),
            target_orphan=D("9"),
        )

    def _issue(self) -> FifoDataQualityIssue:
        return FifoDataQualityIssue(
            code=_INCOME_ORPHAN,
            transaction_id=4,
            broker_id=1,
            params={"economic_type": "FEE", "as_of_date": "2024-03-13", "target_amount": D("9"), "target_currency": "EUR", "parent_transaction_id": 5, "parent_date": "2024-03-10"},
        )

    @pytest.mark.parametrize(("unconvertible", "stated"), [pytest.param({4}, (D("9"), "VND"), id="without-rate"), pytest.param(set(), (D("9"), "EUR"), id="with-rate")])
    def test_the_issue_is_a_warning_with_its_key_and_its_amount_in_a_known_currency(self, unconvertible, stated):
        groups = [self._group()]
        withheld = withheld_economics(groups, unconvertible_event_ids=unconvertible, unconvertible_trade_ids=set(), trade_currency_by_id={})
        [issue] = _svc()._build_data_quality_report([self._issue()], groups, withheld).issues

        assert (issue.code, issue.severity, issue.message_i18n_key) == (_INCOME_ORPHAN, IssueSeverity.WARNING, "dataQuality.assetCostLinkedIncomeNoEligibleLots")
        params = issue.message_params
        assert (params["transaction_id"], params["broker_id"], params["economic_type"], params["as_of_date"]) == (4, 1, "FEE", "2024-03-13")
        assert (params["target_amount"], params["target_currency"]) == stated
        assert (params["parent_transaction_id"], params["parent_date"]) == (5, "2024-03-10")


# --------------------------------------------------------------------------- #
# Project 79, STK-3 — «spread rewards across lots» (reward_allocation MERGED)
# --------------------------------------------------------------------------- #

_STK3_REWARD_DAY = date(2024, 3, 1)
_STK3_ANALYSES = [
    LotAnalysisType.LOT_SUMMARY,
    LotAnalysisType.EVENT_HISTORY,
    LotAnalysisType.INCOME_EVENTS,
    LotAnalysisType.BROKER_WAC_HISTORY,
    LotAnalysisType.CUMULATIVE_WAC_HISTORY,
]


def _stk3_reward(tx_id: int = 3, *, quantity: str = "20", unit_value: str = "0.50", currency: str = "EUR") -> Transaction:
    """A REWARD as stored: units in, amount 0, no cash currency, its value a unit in cost_basis_*."""
    return _tx(tx_id, tx_type=TransactionType.REWARD, tx_date=_STK3_REWARD_DAY, quantity=D(quantity), amount=D("0"), currency=None, cost_basis_override=D(unit_value), cost_basis_currency=currency)


def _stk3_golden() -> list[Transaction]:
    """Plan §5 in 2024: lot 1, 500 @0.30 (150 EUR); lot 2, 500 @0.60 (300 EUR); REWARD 3 of 20 units at 0.50 on 1 Mar."""
    return [
        _tx(1, tx_date=date(2024, 1, 10), quantity=D("500"), amount=D("-150"), currency="EUR"),
        _tx(2, tx_date=date(2024, 2, 10), quantity=D("500"), amount=D("-300"), currency="EUR"),
        _stk3_reward(),
    ]


async def _stk3_analysis(monkeypatch, rows: list[Transaction], allocation: RewardAllocation):
    """get_lots_analysis_methods on the rows (FIFO, EUR, up to 20 Mar, no price): the common parts and the FIFO block."""
    response = await _service_on_rows(monkeypatch, rows).get_lots_analysis_methods(
        user_id=1,
        asset_id=7,
        broker_ids=[1],
        date_from=None,
        date_to=_MAR_20,
        target_currency="EUR",
        selected_lot_ids=None,
        requested_analyses=_STK3_ANALYSES,
        matching_methods=[LotMatchingMethod.FIFO],
        reward_allocation=allocation,
    )
    return response, response.methods[LotMatchingMethod.FIFO]


def _stk3_last_wac(points) -> tuple[Decimal, Decimal]:
    """(wac, pool quantity) of the step holding the reading day."""
    [last] = [point for point in points if point.date <= _MAR_20 <= point.through]
    return last.wac, last.pool_qty


class TestRewardAllocationMergedService:
    """STK-3 through the whole service on in-memory rows (``_service_on_rows``): each MERGED reading is set beside its
    OWN_LOT twin on the same rows, so an absence in MERGED (no income, no capital flow) is one OWN_LOT shows present."""

    @pytest.mark.asyncio
    async def test_the_allocation_is_echoed_in_the_metadata(self, monkeypatch):
        merged, _ = await _stk3_analysis(monkeypatch, _stk3_golden(), RewardAllocation.MERGED)
        own, _ = await _stk3_analysis(monkeypatch, _stk3_golden(), RewardAllocation.OWN_LOT)
        assert (merged.calculation_metadata.reward_allocation, own.calculation_metadata.reward_allocation) == (RewardAllocation.MERGED, RewardAllocation.OWN_LOT)

    @pytest.mark.asyncio
    async def test_the_empty_scope_echoes_it_too(self, monkeypatch):
        response = await _service_on_rows(monkeypatch, []).get_lots_analysis_methods(
            user_id=1,
            asset_id=7,
            broker_ids=[1],
            date_from=None,
            date_to=_MAR_20,
            target_currency="EUR",
            selected_lot_ids=None,
            requested_analyses=[LotAnalysisType.LOT_SUMMARY],
            matching_methods=[LotMatchingMethod.FIFO],
            reward_allocation=RewardAllocation.MERGED,
        )
        assert response.calculation_metadata.reward_allocation is RewardAllocation.MERGED

    def test_the_default_is_own_lot(self):
        response = _svc()._empty_response(
            asset_id=7,
            target_currency="EUR",
            requested_analyses=[LotAnalysisType.LOT_SUMMARY],
            broker_ids=[],
            selected_lot_ids=None,
            requested_date_from=None,
            requested_date_to=_MAR_20,
            computed_date_from=None,
            computed_date_to=_MAR_20,
            status="COMPLETE",
        )
        assert response.calculation_metadata.reward_allocation is RewardAllocation.OWN_LOT

    @pytest.mark.asyncio
    async def test_the_lots_grow_at_their_cost_and_the_reward_opens_none(self, monkeypatch):
        _, block = await _stk3_analysis(monkeypatch, _stk3_golden(), RewardAllocation.MERGED)
        assert block.calculation_status == "COMPLETE", block.data_quality
        lots = {lot.lot_id: lot for lot in block.lots}
        assert set(lots) == {1, 2}, "the reward opened a lot of its own"
        assert (lots[1].original_quantity, lots[1].open_quantity, lots[1].original_cost) == (D("510"), D("510"), D("150"))
        assert (lots[2].original_quantity, lots[2].open_quantity, lots[2].original_cost) == (D("510"), D("510"), D("300"))
        assert abs(lots[1].opening_unit_price - D("150") / D("510")) < D("1e-18")
        assert abs(lots[2].opening_unit_price - D("300") / D("510")) < D("1e-18")

    @pytest.mark.asyncio
    async def test_one_reward_merge_row_per_lot_and_no_reward_opening_row(self, monkeypatch):
        _, block = await _stk3_analysis(monkeypatch, _stk3_golden(), RewardAllocation.MERGED)
        rows = [(row.lot_id, row.kind, row.date, row.quantity, row.unit_price, row.ratio, row.broker_id) for row in block.lot_events if row.transaction_id == 3]
        assert sorted(rows) == [
            (1, LotTimelineEventKind.REWARD_MERGE, _STK3_REWARD_DAY, D("10"), None, D("1.02"), 1),
            (2, LotTimelineEventKind.REWARD_MERGE, _STK3_REWARD_DAY, D("10"), None, D("1.02"), 1),
        ]

    @pytest.mark.asyncio
    async def test_no_reward_income_in_merged_where_own_lot_books_it(self, monkeypatch):
        _, merged = await _stk3_analysis(monkeypatch, _stk3_golden(), RewardAllocation.MERGED)
        _, own = await _stk3_analysis(monkeypatch, _stk3_golden(), RewardAllocation.OWN_LOT)
        # Presence barrier: the same rows in OWN_LOT book the 10 EUR, 5 on each lot held the day before
        assert [(event.type, event.transaction_id, event.amount) for event in own.income_events] == [("REWARD", 3, D("10.00"))]
        assert {lot.lot_id: lot.asset_income for lot in own.lots if lot.lot_id in (1, 2)} == {1: D("5.00"), 2: D("5.00")}
        assert [event for event in merged.income_events if event.type == "REWARD"] == []
        assert {lot.lot_id: lot.asset_income for lot in merged.lots} == {1: D("0"), 2: D("0")}
        assert not [group for group in merged.economic_allocation_groups or [] if 3 in group.source_transaction_ids]

    @pytest.mark.asyncio
    async def test_the_average_cost_lines_count_the_reward_at_no_cost(self, monkeypatch):
        """MERGED: 450 EUR over 1 020 units; OWN_LOT: 460 over 1 020 (the reward's 10 EUR is a cost there)."""
        merged, _ = await _stk3_analysis(monkeypatch, _stk3_golden(), RewardAllocation.MERGED)
        own, _ = await _stk3_analysis(monkeypatch, _stk3_golden(), RewardAllocation.OWN_LOT)
        for name in ("broker_wac_history", "cumulative_wac_history"):
            merged_wac, merged_qty = _stk3_last_wac(getattr(merged, name))
            own_wac, own_qty = _stk3_last_wac(getattr(own, name))
            assert merged_qty == own_qty == D("1020"), name
            assert abs(merged_wac - D("450") / D("1020")) < D("1e-18"), (name, merged_wac)
            assert abs(own_wac - D("460") / D("1020")) < D("1e-18"), (name, own_wac)

    @pytest.mark.asyncio
    async def test_an_airdrop_keeps_a_lot_of_its_own_at_no_cost_with_an_info_issue(self, monkeypatch):
        _, block = await _stk3_analysis(monkeypatch, [_stk3_reward()], RewardAllocation.MERGED)
        [lot] = block.lots
        assert (lot.lot_id, lot.original_quantity, lot.original_cost, lot.opening_unit_price, lot.asset_income) == (3, D("20"), D("0"), D("0"), D("0"))
        [opening] = [row for row in block.lot_events if row.lot_id == 3]
        assert (opening.kind, opening.transaction_id, opening.quantity, opening.unit_price) == (LotTimelineEventKind.REWARD, 3, D("20"), D("0"))
        [issue] = [issue for issue in block.data_quality.issues if issue.code == IssueCode.REWARD_NOT_MERGED_NO_OPEN_LOT]
        assert (issue.severity, issue.message_i18n_key, issue.message_params["transaction_id"]) == (IssueSeverity.INFO, "dataQuality.rewardNotMergedNoOpenLot", 3)
        assert block.calculation_status == "COMPLETE"
        assert block.income_events == []

    @pytest.mark.asyncio
    async def test_guard_the_own_lot_airdrop_raises_no_such_issue(self, monkeypatch):
        _, block = await _stk3_analysis(monkeypatch, [_stk3_reward()], RewardAllocation.OWN_LOT)
        assert IssueCode.REWARD_NOT_MERGED_NO_OPEN_LOT not in {issue.code for issue in block.data_quality.issues}
        [lot] = block.lots
        assert lot.original_cost == D("10.00")


class TestTheTimelineRowsOfAMergedReward:
    """``_build_lot_event_rows`` on a hand-built MERGED result: reward 3 merged into lots 1 and 2 (lot 2 not selected),
    reward 4 found no lot and opened lot 4 — its REWARD_MERGE event reads as the opening row of kind REWARD."""

    def _result(self) -> tuple[FifoEngineResult, dict[int, FifoLot]]:
        day, airdrop_day = date(2024, 3, 1), date(2024, 3, 5)
        lots = [
            _lot(1, original_quantity=D("110"), opening_unit_price=D("1000") / D("110"), original_cost=D("1000"), open_quantity=D("110")),
            _lot(2, original_quantity=D("110"), opening_unit_price=D("1000") / D("110"), original_cost=D("1000"), open_quantity=D("110")),
            _lot(4, opening_date=airdrop_day, original_quantity=D("7"), opening_unit_price=D("0"), original_cost=D("0"), open_quantity=D("7")),
        ]
        events = [
            FifoEvent(kind="REWARD_MERGE", date=day, transaction_id=3, broker_id=1, quantity=D("20"), unit_price=D("0")),
            FifoEvent(kind="REWARD_MERGE", date=airdrop_day, transaction_id=4, broker_id=1, quantity=D("7"), unit_price=D("0")),
        ]
        merges = [
            RewardMerge(transaction_id=3, date=day, broker_id=1, lot_id=1, added_quantity=D("10"), ratio=D("1.1")),
            RewardMerge(transaction_id=3, date=day, broker_id=1, lot_id=2, added_quantity=D("10"), ratio=D("1.1")),
        ]
        result = replace(_engine_result(lots=lots, events=events), reward_allocation=RewardAllocation.MERGED, reward_merges=merges)
        return result, {lot.lot_id: lot for lot in lots}

    def test_merge_rows_for_the_selected_lots_and_the_fallback_opening_row(self):
        result, lots_by_id = self._result()
        rows = _svc()._build_lot_event_rows(engine_result=result, selected_ids=[1, 4], fx_resolver=_resolver("EUR"), lots_by_id=lots_by_id)
        got = sorted((row.lot_id, row.kind, row.transaction_id, row.quantity, row.unit_price, row.ratio) for row in rows)
        assert got == [
            (1, LotTimelineEventKind.REWARD_MERGE, 3, D("10"), None, D("1.1")),
            (4, LotTimelineEventKind.REWARD, 4, D("7"), D("0"), None),
        ]

    def test_a_merged_reward_opens_no_row_of_its_own(self):
        """Reward 3's event is not a lot: no opening row under its id, only the merge rows on the lots it joined."""
        result, lots_by_id = self._result()
        rows = _svc()._build_lot_event_rows(engine_result=result, selected_ids=[1, 2, 4], fx_resolver=_resolver("EUR"), lots_by_id=lots_by_id)
        assert {row.lot_id for row in rows if row.transaction_id == 3} == {1, 2}
        assert all(row.kind is LotTimelineEventKind.REWARD_MERGE for row in rows if row.transaction_id == 3)


class TestRewardsAtNoCost:
    """``_rewards_at_no_cost``: the MERGED view's average-cost lines read every REWARD at no cost; the other rows go on as
    they are, and the rows handed in are not changed."""

    def test_only_the_rewards_are_zeroed(self):
        buy = _tx(1, tx_date=date(2024, 1, 10), quantity=D("500"), amount=D("-150"))
        adjustment = _tx(2, tx_type=TransactionType.ADJUSTMENT, quantity=D("5"), amount=D("0"), currency=None, cost_basis_override=D("90"), cost_basis_currency="EUR")
        reward = _stk3_reward()
        out = _rewards_at_no_cost([buy, adjustment, reward])
        assert out[0] is buy and out[1] is adjustment
        assert isinstance(out[2], FifoInputTransaction)
        assert (out[2].id, out[2].type, out[2].quantity, out[2].cost_basis_override, out[2].cost_basis_currency) == (3, "REWARD", D("20"), D("0"), "EUR")
        assert reward.cost_basis_override == D("0.50"), "the stored row was changed"

    def test_a_reward_already_an_engine_input_is_zeroed_too(self):
        engine_input = FifoInputTransaction.from_transaction(_stk3_reward())
        [out] = _rewards_at_no_cost([engine_input])
        assert (out.cost_basis_override, engine_input.cost_basis_override) == (D("0"), D("0.50"))


class TestTheRewardNotMergedIssueIsInfo:
    def test_info_severity_and_its_key(self):
        issue = FifoDataQualityIssue(code="REWARD_NOT_MERGED_NO_OPEN_LOT", transaction_id=4, lot_id=4, broker_id=1)
        withheld = withheld_economics([], unconvertible_event_ids=set(), unconvertible_trade_ids=set(), trade_currency_by_id={})
        [report_issue] = _svc()._build_data_quality_report([issue], [], withheld).issues
        assert (report_issue.code, report_issue.severity, report_issue.message_i18n_key) == (IssueCode.REWARD_NOT_MERGED_NO_OPEN_LOT, IssueSeverity.INFO, "dataQuality.rewardNotMergedNoOpenLot")
        assert (report_issue.message_params["transaction_id"], report_issue.message_params["broker_id"]) == (4, 1)

    def test_the_engine_status_ignores_it(self):
        info = FifoDataQualityIssue(code="REWARD_NOT_MERGED_NO_OPEN_LOT", transaction_id=4)
        degrading = FifoDataQualityIssue(code="ASSET_INCOME_NO_ELIGIBLE_LOTS", transaction_id=5)
        assert replace(_engine_result(), issues=[info]).analysis_status == "COMPLETE"
        assert replace(_engine_result(), issues=[info, degrading]).analysis_status == "DEGRADED"


class TestTheFallbackLotOfAMergedRewardAsksItsRate:
    """``collect_fx_needs`` (EVENT_HISTORY): the opening row of the lot a REWARD_MERGE opened is in that lot's currency, so
    its rate is asked; a REWARD_MERGE that joined other lots opened none, and asks none."""

    def test_the_fallback_lot_in_usd_asks_the_usd_rate_of_its_day(self):
        day = date(2024, 3, 5)
        resolver = _resolver("EUR")
        TestCollectFxNeeds()._call(
            resolver,
            analyses=[LotAnalysisType.EVENT_HISTORY],
            lots_by_id={4: _lot(4, opening_date=day, currency="USD", original_cost=D("0"), opening_unit_price=D("0"))},
            selected_ids=[4],
            events=[FifoEvent(kind="REWARD_MERGE", date=day, transaction_id=4, broker_id=1, quantity=D("7"), unit_price=D("0"))],
        )
        assert ("USD", day) in resolver._needs

    def test_guard_a_merged_reward_asks_no_lot_rate(self):
        day = date(2024, 3, 5)
        resolver = _resolver("EUR")
        TestCollectFxNeeds()._call(
            resolver,
            analyses=[LotAnalysisType.EVENT_HISTORY],
            lots_by_id={1: _lot(1, currency="USD")},
            selected_ids=[1],
            events=[FifoEvent(kind="REWARD_MERGE", date=day, transaction_id=3, broker_id=1, quantity=D("7"), unit_price=D("0"))],
        )
        assert ("USD", day) not in resolver._needs


# --------------------------------------------------------------------------- #
# Project 79, STK-2c — the kind of the event that opened each lot (LotSummarySchema.opening_kind)
# --------------------------------------------------------------------------- #


async def _stk2c_lots(monkeypatch, rows: list[Transaction], allocation: RewardAllocation = RewardAllocation.OWN_LOT, *, shorting: bool = False) -> dict[int, object]:
    """The FIFO block's lot summaries, by lot id, of the whole service on in-memory rows (LOT_SUMMARY only, up to 20 Mar)."""
    response = await _service_on_rows(monkeypatch, rows, shorting=shorting).get_lots_analysis_methods(
        user_id=1,
        asset_id=7,
        broker_ids=[1],
        date_from=None,
        date_to=_MAR_20,
        target_currency="EUR",
        selected_lot_ids=None,
        requested_analyses=[LotAnalysisType.LOT_SUMMARY],
        matching_methods=[LotMatchingMethod.FIFO],
        reward_allocation=allocation,
    )
    block = response.methods[LotMatchingMethod.FIFO]
    return {lot.lot_id: lot for lot in block.lots}


class TestTheOpeningKindOfALot:
    """STK-2c (project 79): every lot summary carries the kind of the event that opened it, ``opening_kind``.

    The Lots table groups the lots a REWARD opened at one broker (``opening_kind == REWARD``), so the field must name the
    reward and nothing else: a BUY lot reads BUY, an ADJUSTMENT +qty ADJUSTMENT_IN, a short lot SELL. In the MERGED view a
    reward that found a lot opened none; one that found no lot held the day before opened a lot of its own, which reads
    REWARD although its engine event is a REWARD_MERGE. Source: ``_lot_opening_kinds``, the first classified event of the
    lot's opening transaction — the same source as the timeline's opening row (``TestTheOpeningRowOfARewardInKind``).
    """

    @pytest.mark.asyncio
    async def test_a_buy_an_adjustment_in_and_a_reward_each_open_their_lot_under_their_own_kind(self, monkeypatch):
        """OWN_LOT: BUY 1 on 10 Jan, ADJUSTMENT +5 (2) on 15 Mar, REWARD 3 on 1 Mar — three lots, three kinds."""
        lots = await _stk2c_lots(monkeypatch, [_tx(1), _adjustment_in_at_90(), _stk3_reward()])
        assert {lot_id: lot.opening_kind for lot_id, lot in lots.items()} == {
            1: LotTimelineEventKind.BUY,
            2: LotTimelineEventKind.ADJUSTMENT_IN,
            3: LotTimelineEventKind.REWARD,
        }

    @pytest.mark.asyncio
    async def test_a_short_lot_reads_sell(self, monkeypatch):
        """Broker 1 allows shorting: 10 sold short on 10 Jan open a SHORT lot, whose opening event is the SELL."""
        short = _tx(1, tx_type=TransactionType.SELL, quantity=D("-10"), amount=D("1000"))
        lots = await _stk2c_lots(monkeypatch, [short], shorting=True)
        [lot] = lots.values()
        # Precondition: the engine opened a short lot, not a refused sale
        assert lot.direction == "SHORT"
        assert lot.opening_kind is LotTimelineEventKind.SELL

    @pytest.mark.asyncio
    async def test_merged_the_lots_the_reward_joined_stay_buy_and_it_opens_none(self, monkeypatch):
        """MERGED on the STK-3 golden book: the reward joined lots 1 and 2, which keep their BUY; there is no lot 3."""
        lots = await _stk2c_lots(monkeypatch, _stk3_golden(), RewardAllocation.MERGED)
        assert {lot_id: lot.opening_kind for lot_id, lot in lots.items()} == {1: LotTimelineEventKind.BUY, 2: LotTimelineEventKind.BUY}

    @pytest.mark.asyncio
    async def test_guard_own_lot_on_the_same_book_the_reward_is_a_lot_of_kind_reward(self, monkeypatch):
        """GUARD for the test above: the same rows in OWN_LOT give the reward its lot, of kind REWARD."""
        lots = await _stk2c_lots(monkeypatch, _stk3_golden(), RewardAllocation.OWN_LOT)
        assert {lot_id: lot.opening_kind for lot_id, lot in lots.items()} == {
            1: LotTimelineEventKind.BUY,
            2: LotTimelineEventKind.BUY,
            3: LotTimelineEventKind.REWARD,
        }

    @pytest.mark.asyncio
    async def test_merged_a_reward_with_no_lot_held_the_day_before_opens_a_lot_of_kind_reward(self, monkeypatch):
        """MERGED, an airdrop alone: its event is a REWARD_MERGE, its fallback lot reads REWARD, never REWARD_MERGE."""
        lots = await _stk2c_lots(monkeypatch, [_stk3_reward()], RewardAllocation.MERGED)
        [lot] = lots.values()
        assert (lot.lot_id, lot.opening_kind) == (3, LotTimelineEventKind.REWARD)

    def test_the_hand_built_merged_fallback_through_the_lot_summaries(self):
        """``_build_lot_summaries`` on a hand-built MERGED result: lot 4 opened by REWARD_MERGE 4 reads REWARD, lot 1 opened
        by BUY 1 reads BUY; the merge of reward 3 into lot 1 does not change lot 1's kind."""
        day, airdrop_day = date(2024, 3, 1), date(2024, 3, 5)
        lots = [
            _lot(1, opening_transaction_id=1),
            _lot(4, opening_transaction_id=4, opening_date=airdrop_day, original_quantity=D("7"), opening_unit_price=D("0"), original_cost=D("0"), open_quantity=D("7")),
        ]
        events = [
            FifoEvent(kind="BUY", date=date(2024, 1, 10), transaction_id=1, broker_id=1, quantity=D("100"), unit_price=D("10")),
            FifoEvent(kind="REWARD_MERGE", date=day, transaction_id=3, broker_id=1, quantity=D("20"), unit_price=D("0")),
            FifoEvent(kind="REWARD_MERGE", date=airdrop_day, transaction_id=4, broker_id=1, quantity=D("7"), unit_price=D("0")),
        ]
        result = replace(_engine_result(lots=lots, fragments=[_fragment(1), _fragment(4, fragment_id="frag-4", start_date=airdrop_day, quantity=D("7"))], events=events), reward_allocation=RewardAllocation.MERGED)
        summaries = _svc()._build_lot_summaries(
            engine_result=result,
            lots_by_id={lot.lot_id: lot for lot in lots},
            selected_ids=[1, 4],
            fx_resolver=_resolver("EUR"),
            market_prices={date(2024, 3, 10): D("12")},
            price_series=_series(_quote(date(2024, 1, 10), D("10"))),
            closures_by_lot={},
            income_by_lot={},
            fees_by_lot={},
            taxes_by_lot={},
            estimated_mode=False,
            quote_base_quantity=1,
            analysis_end=_MAR_20,
        )
        assert {row.lot_id: row.opening_kind for row in summaries} == {1: LotTimelineEventKind.BUY, 4: LotTimelineEventKind.REWARD}

    def test_a_lot_whose_opening_transaction_has_no_event_reads_none(self):
        """No classified event for the lot's opening transaction (the hand-built default): unknown, not a guess."""
        row = TestBuildLotSummaries()._call()
        assert row.opening_kind is None


class TestLotOpeningKinds:
    """``_lot_opening_kinds`` alone: the first classified event of each transaction, REWARD_MERGE read as REWARD."""

    def _event(self, kind: str, transaction_id: int) -> FifoEvent:
        return FifoEvent(kind=kind, date=date(2024, 3, 1), transaction_id=transaction_id, broker_id=1, quantity=D("1"), unit_price=D("1"))

    def test_the_first_event_of_a_transaction_wins(self):
        result = _engine_result(events=[self._event("SELL", 5), self._event("BUY", 5)])
        assert _lot_opening_kinds(result) == {5: LotTimelineEventKind.SELL}

    def test_reward_merge_reads_as_reward(self):
        result = _engine_result(events=[self._event("REWARD_MERGE", 4), self._event("REWARD", 6), self._event("ADJUSTMENT_IN", 7)])
        assert _lot_opening_kinds(result) == {4: LotTimelineEventKind.REWARD, 6: LotTimelineEventKind.REWARD, 7: LotTimelineEventKind.ADJUSTMENT_IN}

    def test_no_events_no_kinds(self):
        assert _lot_opening_kinds(_engine_result()) == {}


class TestTheLinesChangeRatios:
    """DEC-8.1 (lane K8 of 1.5): ``histories.with_change_ratios`` gives each step of a chart line its ``change_ratio``, one
    base per line (a broker's WAC line has its own), and ``drawn_average_cost`` leaves an empty pool out of a WAC line,
    as the chart's ``nullifyZeroWac`` did. Red by absence before DEC-8.1."""

    @staticmethod
    def _wac(broker_id: int, day: int, wac: str, pool_qty: str) -> BrokerWACHistoryPoint:
        return BrokerWACHistoryPoint(date=date(2025, 3, day), through=date(2025, 3, day), broker_id=broker_id, wac=D(wac), pool_qty=D(pool_qty))

    def test_each_broker_line_has_its_own_base_and_an_empty_pool_has_no_ratio(self):
        points = [self._wac(1, 1, "0", "0"), self._wac(2, 1, "50", "2"), self._wac(1, 2, "10", "1"), self._wac(2, 2, "60", "3"), self._wac(1, 3, "12", "0"), self._wac(1, 4, "15", "2")]
        rated = histories_module.with_change_ratios(points, value=lambda point: histories_module.drawn_average_cost(point.wac, point.pool_qty), key=lambda point: point.broker_id)
        assert [(point.broker_id, point.date.day, point.change_ratio) for point in rated] == [(1, 1, None), (2, 1, D("0")), (1, 2, D("0")), (2, 2, D("0.2")), (1, 3, None), (1, 4, D("0.5"))]

    def test_the_points_are_otherwise_untouched(self):
        points = [self._wac(1, 1, "10.00", "1")]
        rated = histories_module.with_change_ratios(points, value=lambda point: point.wac, key=lambda point: None)
        assert rated[0].model_dump(exclude={"change_ratio"}) == points[0].model_dump(exclude={"change_ratio"})
        assert str(rated[0].wac) == "10.00"

    def test_the_ratio_crosses_the_json_unrounded(self):
        """``model_copy`` skips the validators: the ratio must still reach the client as written, every digit, in fixed
        point (``SafeDecimal``), and read back the same."""
        rated = histories_module.with_change_ratios([self._wac(1, 1, "3", "1"), self._wac(1, 2, "4", "1")], value=lambda point: point.wac, key=lambda point: None)
        wire = rated[1].model_dump(mode="json")
        assert wire["change_ratio"] == format(D("4") / D("3") - 1, "f")
        assert BrokerWACHistoryPoint.model_validate(wire).change_ratio == D("4") / D("3") - 1

    @pytest.mark.parametrize(("wac", "pool_qty", "drawn"), [("10", "2", D("10")), ("0", "2", None), ("10", "0", None)])
    def test_drawn_average_cost(self, wac, pool_qty, drawn):
        assert histories_module.drawn_average_cost(D(wac), D(pool_qty)) == drawn
