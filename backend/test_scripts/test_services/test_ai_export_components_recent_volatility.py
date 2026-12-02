"""The AI Export recent volatility of the portfolio and of its holdings, beside a long window (78 R4).

Covers the requests the component sends (the long portfolio measure shared with `portfolio.risk_concentration`, the
recent one over `RECENT_VOLATILITY_WINDOW_DAYS`, each holding's over both windows, Risk's eligibility verdicts), the
copy of the figures, the cells a blocking verdict withholds and the ones a warning annotates (a weekly NAV among
them), the comparability of a pair by the length of its long window, the honest statuses (a Risk refusal is
`unavailable`, a Risk error `failed`, never an exception), the map that binds the recent window to its reading
threshold, and the catalog wiring (an internal dataset no analysis reads yet, so the protection prompt cannot change).
`RiskService` is stubbed: the risk engine is reviewed and tested on its own.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

import backend.app.services.ai_export.components.recent_volatility as recent_volatility_module
import backend.app.services.ai_export.components.risk_evidence as risk_evidence_module
from backend.app.db.session import get_async_engine
from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.portfolio.data_quality import DataQualityReport
from backend.app.schemas.risk.outputs import RiskAssetSetKpiItem, RiskAssetSetKpiOutput, RiskContributionItem, RiskContributionOutput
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
    VolatilityMeasure,
    VolatilityWindow,
    _build_recent_volatility,
)
from backend.app.services.ai_export.components.risk_evidence import RiskEvidenceStatus, _build_risk_concentration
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
HOLDINGS = (1, 2, 3)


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


class _Answers:
    """What the fake Risk answers, set by each test: one factory per request kind, or an exception to raise."""

    long_portfolio = None
    recent_portfolio = None
    long_holdings = None
    recent_holdings = None
    eligibility = None


def _default_answers() -> None:
    _Answers.long_portfolio = lambda request: RiskQueryResponse(items=[_ok(CONTRIBUTION_ID, "risk_contribution", _contribution(0.18), _metadata(start=date(2025, 11, 24)))])
    _Answers.recent_portfolio = lambda request: RiskQueryResponse(items=[_ok(RECENT_ID, "risk_contribution", _contribution(0.30), _metadata(start=RECENT_START, n_observations=42))])
    _Answers.long_holdings = lambda request: RiskQueryResponse(items=[_ok(HOLDINGS_ID, "asset_set_kpi", _kpi({1: 0.20, 2: 0.25, 3: 0.60}), _metadata(start=date(2025, 11, 24)))])
    _Answers.recent_holdings = lambda request: RiskQueryResponse(items=[_ok(HOLDINGS_ID, "asset_set_kpi", _kpi({1: 0.35, 2: 0.24, 3: 0.90}), _metadata(start=RECENT_START, n_observations=42))])
    _Answers.eligibility = lambda request: RiskEligibilityResponse(
        items=[RiskAssetEligibility(asset_id=asset_id, level=RiskEligibilityLevel.ELIGIBLE, reasons=[], quotes_in_period=250 if request.date_range.start == LONG_START else 42) for asset_id in request.asset_ids],
        min_quotes=20,
        stale_days=7,
    )


class _FakeRiskService:
    """Answers by the request's scope and window; records every call."""

    calls: list[tuple[str, object]] = []

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def execute(self, *, user_id: int, request):
        long = request.date_range.start == LONG_START
        if request.scope.kind is RiskScopeKind.PORTFOLIO:
            kind, answer = ("long_portfolio", _Answers.long_portfolio) if long else ("recent_portfolio", _Answers.recent_portfolio)
        else:
            kind, answer = ("long_holdings", _Answers.long_holdings) if long else ("recent_holdings", _Answers.recent_holdings)
        _FakeRiskService.calls.append((kind, request))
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
    _default_answers()
    monkeypatch.setattr(risk_evidence_module, "RiskService", _FakeRiskService)
    monkeypatch.setattr(recent_volatility_module, "RiskService", _FakeRiskService)
    yield


@pytest_asyncio.fixture
async def session():
    async with AsyncSession(get_async_engine(), expire_on_commit=False) as s:
        yield s


def _scope() -> BuildScope:
    return BuildScope(
        request_id="req-portfolio-recent-volatility",
        user_id=42,
        domain=Domain.PORTFOLIO,
        detail_level=DetailLevel.STANDARD,
        period_start=PERIOD_START,
        period_end=PERIOD_END,
        target_currency="EUR",
        broker_scope=(1, 2),
        broker_scope_source=BrokerScopeSource.OWNED,
        owned_broker_ids=(1, 2),
    )


def _context(session: AsyncSession) -> BuildContext:
    scope = _scope()
    return BuildContext(build_component_registry(), request_id=scope.request_id, scope=scope, bucket_plan=build_bucket_plan_for_scope(scope), session=session)


async def _build(session) -> PortfolioRecentVolatilityPayload:
    return await _build_recent_volatility(_context(session), {})


def _window(payload: PortfolioRecentVolatilityPayload, window: VolatilityWindow, measure: VolatilityMeasure):
    return next(item for item in payload.windows if item.window is window and item.measure is measure)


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
        assert payload.portfolio_long_volatility_ratio == concentration.portfolio_volatility_ratio == 0.18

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

        assert payload.status is RiskEvidenceStatus.OK
        assert (payload.portfolio_long_volatility_ratio, payload.portfolio_recent_volatility_ratio) == (0.18, 0.30)
        assert [(row.asset_id, row.long_volatility_ratio, row.recent_volatility_ratio) for row in payload.rows] == [(1, 0.20, 0.35), (2, 0.25, 0.24), (3, 0.60, 0.90)]
        assert all((row.long_quotes, row.recent_quotes, row.long_notes, row.recent_notes) == (250, 42, (), ()) for row in payload.rows)
        assert len(payload.windows) == 4
        recent = _window(payload, VolatilityWindow.RECENT, VolatilityMeasure.PORTFOLIO)
        assert (recent.requested_start, recent.analyzed_start, recent.n_observations, recent.annualization_factor) == (RECENT_START, RECENT_START, 42, 252.0)
        assert payload.portfolio_windows_comparable and payload.holdings_windows_comparable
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
        assert payload.portfolio_recent_volatility_ratio == 0.30, "the portfolio's recent figure still includes it"

    @pytest.mark.asyncio
    @pytest.mark.parametrize("reason", [RiskEligibilityReason.NO_PRICES, RiskEligibilityReason.MISSING_FX, RiskEligibilityReason.NO_PRICE_HISTORY])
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

        long = _window(payload, VolatilityWindow.LONG, VolatilityMeasure.PORTFOLIO)
        assert long.measured_days == 100 < COMPARABLE_LONG_WINDOW_MULTIPLE * RECENT_VOLATILITY_WINDOW_DAYS
        assert [item.asset_id for item in long.window_shortened_by] == [3]
        assert (payload.portfolio_windows_comparable, payload.portfolio_comparability_reason_code) == (False, REASON_LONG_WINDOW_TOO_SHORT)
        assert payload.portfolio_long_volatility_ratio == 0.18, "the figure stays; the pair is marked"

    @pytest.mark.asyncio
    async def test_a_long_window_of_ten_months_is_still_comparable(self, session):
        _Answers.long_portfolio = lambda request: RiskQueryResponse(items=[_ok(CONTRIBUTION_ID, "risk_contribution", _contribution(0.18), _metadata(start=PERIOD_END - timedelta(days=304)))])
        payload = await _build(session)

        assert payload.portfolio_windows_comparable and payload.portfolio_comparability_reason_code is None

    @pytest.mark.asyncio
    async def test_a_recent_window_refused_by_risk_is_unavailable_with_its_reason(self, session):
        _Answers.recent_portfolio = lambda request: RiskQueryResponse(items=[_refused(RECENT_ID, "risk_contribution")])
        _Answers.recent_holdings = lambda request: RiskQueryResponse(items=[_refused(HOLDINGS_ID, "asset_set_kpi")])
        payload = await _build(session)

        recent = _window(payload, VolatilityWindow.RECENT, VolatilityMeasure.PORTFOLIO)
        assert (recent.status, recent.reason_code, recent.n_observations) == (RiskEvidenceStatus.UNAVAILABLE, RiskErrorCode.INSUFFICIENT_HISTORY.value, None)
        assert payload.portfolio_recent_volatility_ratio is None
        assert (payload.portfolio_windows_comparable, payload.portfolio_comparability_reason_code) == (False, REASON_RECENT_WINDOW_UNAVAILABLE)
        assert all(row.recent_volatility_ratio is None and row.long_volatility_ratio is not None for row in payload.rows)


# =============================================================================
# Never a failed snapshot
# =============================================================================


class TestNeverAFailedSnapshot:
    @pytest.mark.asyncio
    async def test_a_risk_error_is_failed_not_an_exception(self, session):
        _Answers.recent_portfolio = RuntimeError("risk down")
        payload = await _build(session)

        recent = _window(payload, VolatilityWindow.RECENT, VolatilityMeasure.PORTFOLIO)
        assert recent.status is RiskEvidenceStatus.FAILED and recent.reason_code
        assert payload.portfolio_long_volatility_ratio == 0.18

    @pytest.mark.asyncio
    async def test_no_long_measure_leaves_the_holdings_unknown(self, session):
        _Answers.long_portfolio = lambda request: RiskQueryResponse(items=[_refused(CONTRIBUTION_ID, "risk_contribution", RiskErrorCode.DATA_UNAVAILABLE)])
        payload = await _build(session)

        assert payload.status is RiskEvidenceStatus.UNAVAILABLE and payload.rows == ()
        holdings = _window(payload, VolatilityWindow.LONG, VolatilityMeasure.HOLDINGS)
        assert (holdings.status, holdings.reason_code) == (RiskEvidenceStatus.UNAVAILABLE, REASON_HOLDINGS_UNKNOWN)
        assert not [kind for kind, _ in _FakeRiskService.calls if kind in {"long_holdings", "recent_holdings", "eligibility"}]

    @pytest.mark.asyncio
    async def test_more_holdings_than_an_asset_set_takes(self, session):
        many = tuple(range(1, 102))
        _Answers.long_portfolio = lambda request: RiskQueryResponse(items=[_ok(CONTRIBUTION_ID, "risk_contribution", _contribution(0.18, many), _metadata(start=date(2025, 11, 24)))])
        payload = await _build(session)

        assert _window(payload, VolatilityWindow.RECENT, VolatilityMeasure.HOLDINGS).reason_code == REASON_TOO_MANY_HOLDINGS
        assert payload.rows == () and payload.portfolio_recent_volatility_ratio == 0.30


# =============================================================================
# The window and its reading threshold; the payload's invariants
# =============================================================================


class TestWindowAndThreshold:
    def test_the_window_has_its_threshold(self):
        assert RECENT_VOLATILITY_WINDOW_DAYS in NOISE_READING_THRESHOLD_RATIO_BY_RECENT_WINDOW_DAYS, "a recent window needs its reading threshold"
        assert NOISE_READING_THRESHOLD_RATIO == NOISE_READING_THRESHOLD_RATIO_BY_RECENT_WINDOW_DAYS[RECENT_VOLATILITY_WINDOW_DAYS]
        assert NOISE_READING_THRESHOLD_RATIO_BY_RECENT_WINDOW_DAYS[60] == 0.25
        assert NOISE_READING_THRESHOLD_RATIO_BY_RECENT_WINDOW_DAYS[30] == pytest.approx(1 / 3)

    def test_a_flag_carries_a_reason_exactly_when_false(self):
        base = {"status": RiskEvidenceStatus.OK, "composition_as_of": PERIOD_END, "calculation_currency": "EUR", "windows": (), "holdings_windows_comparable": True}
        with pytest.raises(ValueError):
            PortfolioRecentVolatilityPayload(**base, portfolio_windows_comparable=False)
        with pytest.raises(ValueError):
            PortfolioRecentVolatilityPayload(**base, portfolio_windows_comparable=True, portfolio_comparability_reason_code="long_window_too_short")


class TestCatalogWiring:
    def test_an_internal_dataset_no_analysis_reads_yet(self):
        components = build_component_registry()
        datasets = build_dataset_registry(components)
        analyses = build_analysis_registry(datasets)

        spec = components.get("portfolio.recent_volatility")
        assert spec.version == 1 and spec.period_behavior is PeriodBehavior.AS_OF
        dataset = datasets.get("portfolio.volatility_evidence")
        assert dataset.version == 2 and dataset.visibility.value == "internal"
        assert dataset.required_component_ids == ("portfolio.recent_volatility",)
        # 78 R4: only «Market regime» (R2) will read it; until then no analysis does, so the protection prompt cannot change.
        assert not [analysis.analysis_id for analysis in analyses if "portfolio.volatility_evidence" in analysis.required_dataset_ids]
        assert "portfolio.volatility_evidence" not in analyses.get("portfolio.protection_strategies").required_dataset_ids
