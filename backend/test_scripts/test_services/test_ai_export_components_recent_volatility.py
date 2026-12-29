"""The AI Export recent volatility of the portfolio and of its holdings, beside a long window (78 R4).

Covers the requests the component sends (the long measure on today's holdings shared with `portfolio.risk_concentration`,
the recent one over `RECENT_VOLATILITY_WINDOW_DAYS`, the two on the portfolio's own history, each holding's over both windows, Risk's eligibility verdicts), the
copy of the figures, the cells a blocking verdict withholds and the ones a warning annotates (a weekly NAV among
them), the two rows of the portfolio, neither of which stands in for the other (TJ-P3), the comparability of a pair by the
length of its long window, the honest statuses (a Risk refusal is
`unavailable`, a Risk error `failed`, never an exception), what an error of one measure leaves alone, the map that binds the recent window to its reading
threshold, and the catalog wiring (an internal dataset no analysis reads yet, so the protection prompt cannot change).
`RiskService` is stubbed: the risk engine is reviewed and tested on its own.
"""

from __future__ import annotations

from collections import Counter
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from structlog.testing import capture_logs

import backend.app.services.ai_export.components.recent_volatility as recent_volatility_module
import backend.app.services.ai_export.components.risk_evidence as risk_evidence_module
from backend.app.db.session import get_async_engine
from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.portfolio.data_quality import DataQualityReport
from backend.app.schemas.risk.outputs import RiskAssetSetKpiItem, RiskAssetSetKpiOutput, RiskContributionItem, RiskContributionOutput, RiskKpiOutput
from backend.app.schemas.risk.results import RiskAnalyticResult, RiskError, RiskQueryResponse, RiskResultMetadata, RiskWarning
from backend.app.schemas.risk.scope import RiskAssetEligibility, RiskEligibilityResponse
from backend.app.schemas.risk.vocabulary import RiskEligibilityLevel, RiskEligibilityReason, RiskErrorCode, RiskMode, RiskResultStatus, RiskReturnBasis, RiskScopeKind
from backend.app.services.ai_export.analyses.catalog import build_analysis_registry
from backend.app.services.ai_export.components.catalog import build_component_registry
from backend.app.services.ai_export.components.recent_volatility import (
    COMPARABLE_LONG_WINDOW_MULTIPLE,
    NOISE_READING_THRESHOLD_RATIO,
    NOISE_READING_THRESHOLD_RATIO_BY_RECENT_WINDOW_DAYS,
    NOTE_ELIGIBILITY_UNAVAILABLE,
    REASON_HOLDINGS_UNKNOWN,
    REASON_LONG_WINDOW_TOO_SHORT,
    REASON_RECENT_WINDOW_UNAVAILABLE,
    REASON_TOO_MANY_HOLDINGS,
    RECENT_VOLATILITY_WINDOW_DAYS,
    PortfolioRecentVolatilityPayload,
    PortfolioVolatilityRow,
    VolatilityMeasure,
    VolatilityWindow,
    VolatilityWindowFacts,
    _build_recent_volatility,
)
from backend.app.services.ai_export.components.risk_evidence import PORTFOLIO_ROWS, REASON_RISK_ERROR, PortfolioRow, RiskEvidenceShortenedBy, RiskEvidenceStatus, _build_correlated_pairs, _build_risk_concentration, _build_tail_risk, risk_concentration_result
from backend.app.services.ai_export.components.types import BrokerScopeSource, BuildScope, DetailLevel, Domain, PeriodBehavior
from backend.app.services.ai_export.datasets.catalog import build_dataset_registry
from backend.app.services.ai_export.dependencies import BuildContext, build_bucket_plan_for_scope

PERIOD_START = date(2026, 8, 23)
PERIOD_END = date(2026, 11, 23)
LONG_START = date(2025, 11, 23)
RECENT_START = PERIOD_END - timedelta(days=RECENT_VOLATILITY_WINDOW_DAYS - 1)
CONTRIBUTION_ID = "ai_export_risk_concentration"
RECENT_ID = "ai_export_recent_portfolio_volatility"
HOLDINGS_ID = "ai_export_holding_volatility"
HISTORY_LONG_ID = "ai_export_history_volatility"
HISTORY_RECENT_ID = "ai_export_history_recent_volatility"
HOLDINGS = (1, 2, 3)
HISTORY_START = date(2026, 2, 2)
"""The portfolio of the default answers is younger than the long window: its history starts here."""


# =============================================================================
# Test doubles
# =============================================================================


def _metadata(*, start: date, end: date = PERIOD_END, n_observations: int = 250, factor: float = 252.0) -> RiskResultMetadata:
    # model_construct: the component reads only these fields; the metadata validator is the Risk engine's concern.
    return RiskResultMetadata.model_construct(
        analyzed_range=DateRangeModel(start=start, end=end),
        n_observations=n_observations,
        calendar_days=(end - start).days,
        annualization_factor=factor,
        coverage=0.98,
        currency="EUR",
        composition_as_of=PERIOD_END,
        mode=RiskMode.CURRENT_COMPOSITION,
        return_basis=RiskReturnBasis.CURRENT_COMPOSITION_BACKTEST,
        excluded_assets=[],
        algorithm_version="test",
        computed_at=datetime(2026, 11, 23, tzinfo=UTC),
    )


def _ok(instance_id: str, code: str, output, metadata: RiskResultMetadata, warnings: list[RiskWarning] | None = None) -> RiskAnalyticResult:
    return RiskAnalyticResult.model_construct(instance_id=instance_id, analytic_code=code, status=RiskResultStatus.OK, output=output, metadata=metadata, data_quality=DataQualityReport(), warnings=list(warnings or []), error=None)


def _refused(instance_id: str, code: str, error_code: RiskErrorCode = RiskErrorCode.INSUFFICIENT_HISTORY) -> RiskAnalyticResult:
    return RiskAnalyticResult(instance_id=instance_id, analytic_code=code, status=RiskResultStatus.UNAVAILABLE, error=RiskError(code=error_code, message="refused"))


def _contribution(volatility: float, asset_ids: tuple[int, ...] = HOLDINGS) -> RiskContributionOutput:
    return RiskContributionOutput(
        portfolio_volatility=volatility,
        cash_weight=0.40,
        excluded_weight=0.0,
        effective_number_of_assets=2.6,
        diversification_ratio=1.3,
        items=[RiskContributionItem(asset_id=asset_id, weight=0.2, marginal_contribution=0.1, component_contribution=0.02, percentage_contribution=1 / len(asset_ids)) for asset_id in asset_ids],
    )


def _kpi(volatilities: dict[int, float]) -> RiskAssetSetKpiOutput:
    return RiskAssetSetKpiOutput.model_construct(items=[RiskAssetSetKpiItem.model_construct(asset_id=asset_id, volatility=volatility) for asset_id, volatility in volatilities.items()])


def _lived(volatility: float) -> RiskKpiOutput:
    return RiskKpiOutput(volatility=volatility, max_drawdown=-0.08, max_drawdown_duration_days=40)


class _Answers:
    """What the fake Risk answers, set by each test: one factory per request kind, or an exception to raise."""

    long_portfolio = None
    recent_portfolio = None
    long_history = None
    recent_history = None
    long_holdings = None
    recent_holdings = None
    eligibility = None


def _default_answers() -> None:
    _Answers.long_portfolio = lambda request: RiskQueryResponse(items=[_ok(CONTRIBUTION_ID, "risk_contribution", _contribution(0.18), _metadata(start=date(2025, 11, 24)))])
    _Answers.recent_portfolio = lambda request: RiskQueryResponse(items=[_ok(RECENT_ID, "risk_contribution", _contribution(0.30), _metadata(start=RECENT_START, n_observations=42))])
    _Answers.long_history = lambda request: RiskQueryResponse(items=[_ok(HISTORY_LONG_ID, "historical_kpi", _lived(0.11), _metadata(start=HISTORY_START, n_observations=200, factor=251.0))])
    _Answers.recent_history = lambda request: RiskQueryResponse(items=[_ok(HISTORY_RECENT_ID, "historical_kpi", _lived(0.13), _metadata(start=RECENT_START, n_observations=41, factor=250.0))])
    _Answers.long_holdings = lambda request: RiskQueryResponse(items=[_ok(HOLDINGS_ID, "asset_set_kpi", _kpi({1: 0.20, 2: 0.25, 3: 0.60}), _metadata(start=date(2025, 11, 24)))])
    _Answers.recent_holdings = lambda request: RiskQueryResponse(items=[_ok(HOLDINGS_ID, "asset_set_kpi", _kpi({1: 0.35, 2: 0.24, 3: 0.90}), _metadata(start=RECENT_START, n_observations=42))])
    _Answers.eligibility = lambda request: RiskEligibilityResponse(
        items=[RiskAssetEligibility(asset_id=asset_id, level=RiskEligibilityLevel.ELIGIBLE, reasons=[], quotes_in_period=250 if request.date_range.start == LONG_START else 42) for asset_id in request.asset_ids],
        min_quotes=20,
        stale_days=7,
    )


class _FakeRiskService:
    """Answers by the request's scope, mode and window; records every call."""

    calls: list[tuple[str, object]] = []
    users: list[int] = []

    def __init__(self, session: AsyncSession, reads: object = None) -> None:
        self.session = session

    async def execute(self, *, user_id: int, request):
        long = request.date_range.start == LONG_START
        if request.scope.kind is RiskScopeKind.PORTFOLIO and request.mode is RiskMode.HISTORICAL:
            kind, answer = ("long_history", _Answers.long_history) if long else ("recent_history", _Answers.recent_history)
        elif request.scope.kind is RiskScopeKind.PORTFOLIO:
            kind, answer = ("long_portfolio", _Answers.long_portfolio) if long else ("recent_portfolio", _Answers.recent_portfolio)
        else:
            kind, answer = ("long_holdings", _Answers.long_holdings) if long else ("recent_holdings", _Answers.recent_holdings)
        _FakeRiskService.calls.append((kind, request))
        _FakeRiskService.users.append(user_id)
        if isinstance(answer, BaseException):
            raise answer
        return answer(request)

    async def asset_eligibility(self, request):
        _FakeRiskService.calls.append(("eligibility", request))
        if isinstance(_Answers.eligibility, BaseException):
            raise _Answers.eligibility
        return _Answers.eligibility(request)


@pytest.fixture(autouse=True)
def _stub_risk_service(monkeypatch):
    _FakeRiskService.calls = []
    _FakeRiskService.users = []
    _default_answers()
    monkeypatch.setattr(risk_evidence_module, "RiskService", _FakeRiskService)
    monkeypatch.setattr(recent_volatility_module, "RiskService", _FakeRiskService)
    yield


@pytest_asyncio.fixture
async def session():
    async with AsyncSession(get_async_engine(), expire_on_commit=False) as s:
        yield s


def _scope(*, broker_filter: tuple[int, ...] | None = None, currency: str = "EUR") -> BuildScope:
    return BuildScope(
        request_id="req-portfolio-recent-volatility",
        user_id=42,
        domain=Domain.PORTFOLIO,
        detail_level=DetailLevel.STANDARD,
        period_start=PERIOD_START,
        period_end=PERIOD_END,
        target_currency=currency,
        broker_scope=broker_filter or (1, 2),
        broker_scope_source=BrokerScopeSource.REQUESTED if broker_filter else BrokerScopeSource.OWNED,
        owned_broker_ids=(1, 2),
    )


def _context(session: AsyncSession, scope: BuildScope | None = None) -> BuildContext:
    scope = scope or _scope()
    return BuildContext(build_component_registry(), request_id=scope.request_id, scope=scope, bucket_plan=build_bucket_plan_for_scope(scope), session=session)


async def _build(session) -> PortfolioRecentVolatilityPayload:
    return await _build_recent_volatility(_context(session), {})


def _window(payload: PortfolioRecentVolatilityPayload, window: VolatilityWindow, measure: VolatilityMeasure):
    return next(item for item in payload.windows if item.window is window and item.measured_on is measure)


def _portfolio(payload: PortfolioRecentVolatilityPayload, measured_on: PortfolioRow) -> PortfolioVolatilityRow:
    return next(row for row in payload.portfolio_rows if row.measured_on is measured_on)


def _figures(payload: PortfolioRecentVolatilityPayload) -> dict[str, float | None]:
    """The four figures of the portfolio, by the answer each is read from."""
    history, today = (_portfolio(payload, row) for row in (PortfolioRow.PORTFOLIO_HISTORY, PortfolioRow.TODAYS_HOLDINGS))
    return {"long_history": history.long_volatility_ratio, "recent_history": history.recent_volatility_ratio, "long_portfolio": today.long_volatility_ratio, "recent_portfolio": today.recent_volatility_ratio}


def _row(payload: PortfolioRecentVolatilityPayload, asset_id: int):
    return next(row for row in payload.rows if row.asset_id == asset_id)


# =============================================================================
# The requests
# =============================================================================


class TestRequests:
    @pytest.mark.asyncio
    async def test_the_long_portfolio_measure_is_the_risk_concentrations_one_call(self, session, monkeypatch):
        async def _report(context, scope, resource_key, *, apply_ownership_share=None):
            # The concentration also reads the cash share from the scope's report (78 L8c): any positive net worth.
            return SimpleNamespace(summary=SimpleNamespace(cash_total=SimpleNamespace(amount=Decimal("400")), net_worth=SimpleNamespace(amount=Decimal("1000"))))

        monkeypatch.setattr(risk_evidence_module, "load_portfolio_report", _report)
        context = _context(session)
        concentration = await _build_risk_concentration(context, {})
        payload = await _build_recent_volatility(context, {})

        assert [kind for kind, _ in _FakeRiskService.calls].count("long_portfolio") == 1, "one long portfolio request for both sections"
        assert _portfolio(payload, PortfolioRow.TODAYS_HOLDINGS).long_volatility_ratio == concentration.todays_holdings_volatility_ratio == 0.18

    @pytest.mark.asyncio
    async def test_the_four_sections_of_one_export_repeat_no_request(self, session, monkeypatch):
        """The three of the risk evidence and this one: one twelve-month request per side, one recent one per side."""

        async def _report(context, scope, resource_key, *, apply_ownership_share=None):
            return SimpleNamespace(summary=SimpleNamespace(cash_total=SimpleNamespace(amount=Decimal("400")), net_worth=SimpleNamespace(amount=Decimal("1000"))))

        monkeypatch.setattr(risk_evidence_module, "load_portfolio_report", _report)
        context = _context(session)
        for build in (_build_risk_concentration, _build_tail_risk, _build_correlated_pairs, _build_recent_volatility):
            await build(context, {})

        assert Counter(kind for kind, _ in _FakeRiskService.calls) == {
            "long_portfolio": 1,
            "long_history": 1,
            "recent_portfolio": 1,
            "recent_history": 1,
            "long_holdings": 1,
            "recent_holdings": 1,
            "eligibility": 2,
        }

    @pytest.mark.asyncio
    async def test_windows_scopes_and_modes(self, session):
        await _build(session)
        requests = {kind: request for kind, request in _FakeRiskService.calls if kind != "eligibility"}

        recent = requests["recent_portfolio"]
        assert (recent.date_range.start, recent.date_range.end) == (RECENT_START, PERIOD_END)
        assert (PERIOD_END - recent.date_range.start).days + 1 == RECENT_VOLATILITY_WINDOW_DAYS
        assert recent.mode is RiskMode.CURRENT_COMPOSITION and recent.scope.kind is RiskScopeKind.PORTFOLIO
        assert [analytic.analytic_code for analytic in recent.analytics] == ["risk_contribution"]
        assert recent.scope == requests["long_portfolio"].scope, "the same brokers in both windows"

        for kind, start in (("long_holdings", LONG_START), ("recent_holdings", RECENT_START)):
            request = requests[kind]
            assert request.scope.kind is RiskScopeKind.ASSET_SET and request.scope.asset_ids == list(HOLDINGS)
            assert request.mode is RiskMode.HISTORICAL and request.date_range.start == start
            assert [analytic.analytic_code for analytic in request.analytics] == ["asset_set_kpi"]

        eligibility = [request for kind, request in _FakeRiskService.calls if kind == "eligibility"]
        assert sorted(request.date_range.start for request in eligibility) == [LONG_START, RECENT_START]
        assert all(request.asset_ids == list(HOLDINGS) for request in eligibility)


# =============================================================================
# The figures
# =============================================================================


class TestFigures:
    @pytest.mark.asyncio
    async def test_copies_every_figure_and_states_each_window(self, session):
        payload = await _build(session)

        assert [row.model_dump(mode="json") for row in payload.portfolio_rows] == [
            {"measured_on": "portfolio_history", "long_volatility_ratio": 0.11, "recent_volatility_ratio": 0.13, "windows_comparable": True, "comparability_reason_code": None},
            {"measured_on": "todays_holdings", "long_volatility_ratio": 0.18, "recent_volatility_ratio": 0.30, "windows_comparable": True, "comparability_reason_code": None},
        ]
        assert [(row.asset_id, row.long_volatility_ratio, row.recent_volatility_ratio) for row in payload.rows] == [(1, 0.20, 0.35), (2, 0.25, 0.24), (3, 0.60, 0.90)]
        assert all((row.long_quotes, row.recent_quotes, row.long_notes, row.recent_notes) == (250, 42, (), ()) for row in payload.rows)
        assert [(item.measured_on.value, item.window.value, item.status.value, item.requested_start, item.analyzed_start, item.n_observations, item.annualization_factor) for item in payload.windows] == [
            ("portfolio_history", "long", "ok", LONG_START, HISTORY_START, 200, 251.0),
            ("portfolio_history", "recent", "ok", RECENT_START, RECENT_START, 41, 250.0),
            ("todays_holdings", "long", "ok", LONG_START, date(2025, 11, 24), 250, 252.0),
            ("todays_holdings", "recent", "ok", RECENT_START, RECENT_START, 42, 252.0),
            ("each_holding", "long", "ok", LONG_START, date(2025, 11, 24), 250, 252.0),
            ("each_holding", "recent", "ok", RECENT_START, RECENT_START, 42, 252.0),
        ]
        assert {(item.requested_end, item.analyzed_end) for item in payload.windows} == {(PERIOD_END, PERIOD_END)}
        assert payload.holdings_windows_comparable
        assert payload.recent_window_days == RECENT_VOLATILITY_WINDOW_DAYS
        assert payload.noise_reading_threshold_ratio == NOISE_READING_THRESHOLD_RATIO


# =============================================================================
# The cells: Risk's eligibility verdicts
# =============================================================================


def _verdicts(by_asset: dict[int, tuple[RiskEligibilityLevel, list[RiskEligibilityReason], int]], *, window_start: date):
    base = _Answers.eligibility

    def answer(request):
        if request.date_range.start != window_start:
            return base(request)
        return RiskEligibilityResponse(
            items=[
                RiskAssetEligibility(asset_id=asset_id, level=by_asset[asset_id][0], reasons=by_asset[asset_id][1], quotes_in_period=by_asset[asset_id][2]) if asset_id in by_asset else RiskAssetEligibility(asset_id=asset_id, level=RiskEligibilityLevel.ELIGIBLE, reasons=[], quotes_in_period=42)
                for asset_id in request.asset_ids
            ],
            min_quotes=20,
            stale_days=7,
        )

    return answer


class TestCells:
    @pytest.mark.asyncio
    async def test_a_weekly_nav_has_its_recent_figure_withheld_with_its_quotes(self, session):
        # A fund quoted weekly: 9 quotes in the recent window, carried prices on the other days.
        _Answers.eligibility = _verdicts({3: (RiskEligibilityLevel.INELIGIBLE, [RiskEligibilityReason.TOO_FEW_QUOTES], 9)}, window_start=RECENT_START)
        payload = await _build(session)

        row = _row(payload, 3)
        assert (row.recent_volatility_ratio, row.recent_quotes, row.recent_notes) == (None, 9, ("too_few_quotes",))
        assert row.long_volatility_ratio == 0.60, "the long window keeps its figure"
        assert _portfolio(payload, PortfolioRow.TODAYS_HOLDINGS).recent_volatility_ratio == 0.30, "the portfolio's recent figure still includes it"

    @pytest.mark.asyncio
    @pytest.mark.parametrize("reason", [RiskEligibilityReason.NO_PRICES, RiskEligibilityReason.MISSING_FX, RiskEligibilityReason.NO_PRICE_HISTORY, RiskEligibilityReason.ZERO_PRICE])
    async def test_every_blocking_reason_withholds_the_cell(self, session, reason):
        _Answers.eligibility = _verdicts({2: (RiskEligibilityLevel.INELIGIBLE, [reason], 0)}, window_start=LONG_START)
        payload = await _build(session)

        assert (_row(payload, 2).long_volatility_ratio, _row(payload, 2).long_notes) == (None, (reason.value,))

    @pytest.mark.asyncio
    @pytest.mark.parametrize("reason", [RiskEligibilityReason.STARTS_LATE, RiskEligibilityReason.STALE_AT_END])
    async def test_a_warning_keeps_the_figure_and_annotates_it(self, session, reason):
        _Answers.eligibility = _verdicts({1: (RiskEligibilityLevel.WARNING, [reason], 30)}, window_start=RECENT_START)
        payload = await _build(session)

        assert (_row(payload, 1).recent_volatility_ratio, _row(payload, 1).recent_notes) == (0.35, (reason.value,))

    @pytest.mark.asyncio
    async def test_an_unreadable_verdict_keeps_the_figures_and_says_so(self, session):
        _Answers.eligibility = RuntimeError("eligibility down")
        payload = await _build(session)

        assert [row.recent_volatility_ratio for row in payload.rows] == [0.35, 0.24, 0.90]
        assert all(row.recent_notes == (NOTE_ELIGIBILITY_UNAVAILABLE,) and row.recent_quotes is None for row in payload.rows)


# =============================================================================
# Comparable or not
# =============================================================================


class TestComparability:
    @pytest.mark.asyncio
    async def test_a_long_window_shortened_below_the_multiple_is_not_comparable(self, session):
        # A holding quoted only since 100 days ago shortens the long window for every holding.
        late = PERIOD_END - timedelta(days=99)
        warning = RiskWarning(code="short_history", message="late", details={"asset_ids": [3]}, degrades_result=False)
        _Answers.long_portfolio = lambda request: RiskQueryResponse(items=[_ok(CONTRIBUTION_ID, "risk_contribution", _contribution(0.18), _metadata(start=late, n_observations=70), [warning])])
        payload = await _build(session)

        long = _window(payload, VolatilityWindow.LONG, VolatilityMeasure.TODAYS_HOLDINGS)
        assert long.measured_days == 100 < COMPARABLE_LONG_WINDOW_MULTIPLE * RECENT_VOLATILITY_WINDOW_DAYS
        assert [item.asset_id for item in long.window_shortened_by] == [3]
        today, history = (_portfolio(payload, row) for row in (PortfolioRow.TODAYS_HOLDINGS, PortfolioRow.PORTFOLIO_HISTORY))
        assert (today.windows_comparable, today.comparability_reason_code) == (False, REASON_LONG_WINDOW_TOO_SHORT)
        assert today.long_volatility_ratio == 0.18, "the figure stays; the pair is marked"
        assert (history.windows_comparable, history.comparability_reason_code) == (True, None), "each row has its own verdict"

    @pytest.mark.asyncio
    async def test_a_portfolio_open_since_a_hundred_days_compares_on_todays_holdings_alone(self, session):
        """Its history is short; today's holdings are measured on their prices, which go back twelve months. A warning on the
        history names no holding: the start is the portfolio's own."""
        opened = PERIOD_END - timedelta(days=99)
        warning = RiskWarning(code="short_history", message="late", details={"asset_ids": [3]}, degrades_result=False)
        _Answers.long_history = lambda request: RiskQueryResponse(items=[_ok(HISTORY_LONG_ID, "historical_kpi", _lived(0.11), _metadata(start=opened, n_observations=70), [warning])])
        payload = await _build(session)

        today, history = (_portfolio(payload, row) for row in (PortfolioRow.TODAYS_HOLDINGS, PortfolioRow.PORTFOLIO_HISTORY))
        assert (history.windows_comparable, history.comparability_reason_code, history.long_volatility_ratio) == (False, REASON_LONG_WINDOW_TOO_SHORT, 0.11)
        assert (today.windows_comparable, today.comparability_reason_code) == (True, None)
        long = _window(payload, VolatilityWindow.LONG, VolatilityMeasure.PORTFOLIO_HISTORY)
        assert (long.analyzed_start, long.window_shortened_by) == (opened, ())

    @pytest.mark.asyncio
    async def test_a_long_window_of_ten_months_is_still_comparable(self, session):
        _Answers.long_portfolio = lambda request: RiskQueryResponse(items=[_ok(CONTRIBUTION_ID, "risk_contribution", _contribution(0.18), _metadata(start=PERIOD_END - timedelta(days=304)))])
        payload = await _build(session)

        today = _portfolio(payload, PortfolioRow.TODAYS_HOLDINGS)
        assert (today.windows_comparable, today.comparability_reason_code) == (True, None)

    @pytest.mark.asyncio
    async def test_a_recent_window_refused_by_risk_is_unavailable_with_its_reason(self, session):
        _Answers.recent_portfolio = lambda request: RiskQueryResponse(items=[_refused(RECENT_ID, "risk_contribution")])
        _Answers.recent_holdings = lambda request: RiskQueryResponse(items=[_refused(HOLDINGS_ID, "asset_set_kpi")])
        payload = await _build(session)

        recent = _window(payload, VolatilityWindow.RECENT, VolatilityMeasure.TODAYS_HOLDINGS)
        assert (recent.status, recent.reason_code, recent.n_observations) == (RiskEvidenceStatus.UNAVAILABLE, RiskErrorCode.INSUFFICIENT_HISTORY.value, None)
        today = _portfolio(payload, PortfolioRow.TODAYS_HOLDINGS)
        assert (today.recent_volatility_ratio, today.windows_comparable, today.comparability_reason_code) == (None, False, REASON_RECENT_WINDOW_UNAVAILABLE)
        assert all(row.recent_volatility_ratio is None and row.long_volatility_ratio is not None for row in payload.rows)


# =============================================================================
# Never a failed snapshot
# =============================================================================


class TestNeverAFailedSnapshot:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("raised", [True, False], ids=["Risk raises", "Risk refuses"])
    @pytest.mark.parametrize("missing", ["long_portfolio", "recent_portfolio", "long_history", "recent_history"])
    async def test_a_missing_measure_says_why_and_no_other_figure_stands_in(self, session, missing, raised):
        whole = await _build(session)
        code = "historical_kpi" if missing.endswith("history") else "risk_contribution"
        instance_id = {"long_portfolio": CONTRIBUTION_ID, "recent_portfolio": RECENT_ID, "long_history": HISTORY_LONG_ID, "recent_history": HISTORY_RECENT_ID}[missing]
        setattr(_Answers, missing, RuntimeError("risk down") if raised else lambda request: RiskQueryResponse(items=[_refused(instance_id, code)]))
        payload = await _build(session)

        assert _figures(payload) == {**_figures(whole), missing: None}
        row = PortfolioRow.PORTFOLIO_HISTORY if missing.endswith("history") else PortfolioRow.TODAYS_HOLDINGS
        window = VolatilityWindow.LONG if missing.startswith("long") else VolatilityWindow.RECENT
        facts = _window(payload, window, VolatilityMeasure(row.value))
        assert (facts.status, facts.reason_code) == ((RiskEvidenceStatus.FAILED, REASON_RISK_ERROR) if raised else (RiskEvidenceStatus.UNAVAILABLE, "insufficient_history"))
        assert facts.message
        assert (_portfolio(payload, row).windows_comparable, _portfolio(payload, row).comparability_reason_code) == (False, f"{window.value}_window_unavailable")
        (other,) = (item for item in PORTFOLIO_ROWS if item is not row)
        assert _portfolio(payload, other) == _portfolio(whole, other)

    @pytest.mark.asyncio
    async def test_no_long_measure_leaves_the_holdings_unknown(self, session):
        _Answers.long_portfolio = lambda request: RiskQueryResponse(items=[_refused(CONTRIBUTION_ID, "risk_contribution", RiskErrorCode.DATA_UNAVAILABLE)])
        payload = await _build(session)

        assert payload.rows == ()
        holdings = _window(payload, VolatilityWindow.LONG, VolatilityMeasure.EACH_HOLDING)
        assert (holdings.status, holdings.reason_code) == (RiskEvidenceStatus.UNAVAILABLE, REASON_HOLDINGS_UNKNOWN)
        assert not [kind for kind, _ in _FakeRiskService.calls if kind in {"long_holdings", "recent_holdings", "eligibility"}]

    @pytest.mark.asyncio
    async def test_more_holdings_than_an_asset_set_takes(self, session):
        many = tuple(range(1, 102))
        _Answers.long_portfolio = lambda request: RiskQueryResponse(items=[_ok(CONTRIBUTION_ID, "risk_contribution", _contribution(0.18, many), _metadata(start=date(2025, 11, 24)))])
        payload = await _build(session)

        assert _window(payload, VolatilityWindow.RECENT, VolatilityMeasure.EACH_HOLDING).reason_code == REASON_TOO_MANY_HOLDINGS
        assert payload.rows == () and _figures(payload) == {"long_history": 0.11, "recent_history": 0.13, "long_portfolio": 0.18, "recent_portfolio": 0.30}


# =============================================================================
# The portfolio's own recent history (TJ-P3)
# =============================================================================


class TestPortfolioHistory:
    """The recent volatility the portfolio went through: a request of its own, beside the one on today's weights."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(("broker_filter", "asked", "currency"), [(None, [1, 2], "EUR"), ((7, 3), [3, 7], "USD")], ids=["the owned brokers", "a broker filter in dollars"])
    async def test_one_request_over_the_recent_window(self, session, broker_filter, asked, currency):
        scope = _scope(broker_filter=broker_filter, currency=currency)
        context = _context(session, scope)

        results = [await recent_volatility_module.portfolio_history_recent_volatility_result(context, scope) for _ in range(2)]

        assert [(result.instance_id, result.output.volatility) for result in results] == [(HISTORY_RECENT_ID, 0.13)] * 2
        assert [kind for kind, _ in _FakeRiskService.calls] == ["recent_history"], "one Risk call, however many readers"
        assert _FakeRiskService.users == [42]
        request = _FakeRiskService.calls[0][1]
        assert (request.mode, request.composition_policy) == (RiskMode.HISTORICAL, None)
        assert request.date_range == DateRangeModel(start=RECENT_START, end=PERIOD_END)
        assert request.target_currency == currency
        assert (request.scope.broker_ids, request.scope.apply_ownership_share, request.scope.asset_ids) == (asked, True, None)
        assert [(item.instance_id, item.analytic_code, item.parameters) for item in request.analytics] == [(HISTORY_RECENT_ID, "historical_kpi", {})]

    @pytest.mark.asyncio
    @pytest.mark.parametrize("failing", ["long_portfolio", "recent_portfolio", "long_history", "recent_history"])
    async def test_a_failed_measure_is_none_logged_and_leaves_the_other_three_alone(self, session, failing):
        setattr(_Answers, failing, RuntimeError("risk down"))
        scope = _scope()
        context = _context(session, scope)

        with capture_logs() as lines:
            lived = {
                "long_history": await risk_evidence_module.portfolio_history_volatility_result(context, scope),
                "recent_history": await recent_volatility_module.portfolio_history_recent_volatility_result(context, scope),
            }
            today = await risk_concentration_result(context, scope)
            recent_today = _window(await _build_recent_volatility(context, {}), VolatilityWindow.RECENT, VolatilityMeasure.TODAYS_HOLDINGS)

        measured = {**{name: result is not None for name, result in lived.items()}, "long_portfolio": today is not None, "recent_portfolio": recent_today.available}
        assert measured == {name: name != failing for name in ("long_history", "recent_history", "long_portfolio", "recent_portfolio")}
        assert [kind for kind, _ in _FakeRiskService.calls].count(failing) == 1, "the failed call is memoized, not retried"
        assert any(line["log_level"] == "warning" for line in lines), f"the error must be logged: {lines}"


# =============================================================================
# The window and its reading threshold; the payload's invariants
# =============================================================================


def _payload(rows: tuple[PortfolioRow, ...], **extra) -> PortfolioRecentVolatilityPayload:
    base = {"composition_as_of": PERIOD_END, "calculation_currency": "EUR", "windows": (), "holdings_windows_comparable": True}
    return PortfolioRecentVolatilityPayload(**{**base, **extra}, portfolio_rows=tuple(PortfolioVolatilityRow(measured_on=row, windows_comparable=True) for row in rows))


class TestWindowAndThreshold:
    def test_the_window_has_its_threshold(self):
        assert RECENT_VOLATILITY_WINDOW_DAYS in NOISE_READING_THRESHOLD_RATIO_BY_RECENT_WINDOW_DAYS, "a recent window needs its reading threshold"
        assert NOISE_READING_THRESHOLD_RATIO == NOISE_READING_THRESHOLD_RATIO_BY_RECENT_WINDOW_DAYS[RECENT_VOLATILITY_WINDOW_DAYS]
        assert NOISE_READING_THRESHOLD_RATIO_BY_RECENT_WINDOW_DAYS[60] == 0.25
        assert NOISE_READING_THRESHOLD_RATIO_BY_RECENT_WINDOW_DAYS[30] == pytest.approx(1 / 3)

    @pytest.mark.parametrize("wrong", [{"windows_comparable": False}, {"windows_comparable": True, "comparability_reason_code": "long_window_too_short"}], ids=["no reason", "a reason too many"])
    def test_a_flag_carries_a_reason_exactly_when_false(self, wrong):
        with pytest.raises(ValueError, match="comparability flag"):
            PortfolioVolatilityRow(measured_on=PortfolioRow.TODAYS_HOLDINGS, **wrong)
        with pytest.raises(ValueError, match="comparability flag"):
            _payload(PORTFOLIO_ROWS, **{f"holdings_{name}": value for name, value in wrong.items()})

    @pytest.mark.parametrize("wrong", [PORTFOLIO_ROWS[:1], PORTFOLIO_ROWS[1:], (PORTFOLIO_ROWS[0],) * 2, (*PORTFOLIO_ROWS, PORTFOLIO_ROWS[1]), PORTFOLIO_ROWS[::-1], ()], ids=["history alone", "today alone", "doubled", "one too many", "swapped", "none"])
    def test_the_portfolio_has_its_two_rows_in_order(self, wrong):
        assert tuple(row.measured_on for row in _payload(PORTFOLIO_ROWS).portfolio_rows) == PORTFOLIO_ROWS, "precondition: the right rows are accepted"
        with pytest.raises(ValueError, match="PORTFOLIO_ROWS"):
            _payload(wrong)

    def test_no_holding_shortens_the_history(self):
        facts = {"window": VolatilityWindow.LONG, "status": RiskEvidenceStatus.UNAVAILABLE, "reason_code": "r", "message": "m", "requested_start": LONG_START, "requested_end": PERIOD_END, "window_shortened_by": (RiskEvidenceShortenedBy(asset_id=3),)}
        assert VolatilityWindowFacts(measured_on=VolatilityMeasure.TODAYS_HOLDINGS, **facts).window_shortened_by, "precondition: today's holdings carry it"
        with pytest.raises(ValueError, match="no holding that shortens"):
            VolatilityWindowFacts(measured_on=VolatilityMeasure.PORTFOLIO_HISTORY, **facts)


class TestCatalogWiring:
    def test_an_internal_dataset_only_market_regime_reads(self):
        components = build_component_registry()
        datasets = build_dataset_registry(components)
        analyses = build_analysis_registry(datasets)

        spec = components.get("portfolio.recent_volatility")
        assert spec.version == 2 and spec.period_behavior is PeriodBehavior.AS_OF
        dataset = datasets.get("portfolio.volatility_evidence")
        assert dataset.version == 2 and dataset.visibility.value == "internal"
        assert dataset.required_component_ids == ("portfolio.recent_volatility",)
        # 78 R4, R2: only «Market regime» reads it, so the protection prompt cannot change.
        assert [analysis.analysis_id for analysis in analyses if "portfolio.volatility_evidence" in analysis.required_dataset_ids] == ["portfolio.market_regime"]
