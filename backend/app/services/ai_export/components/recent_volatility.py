"""AI Export recent volatility of the portfolio and of its holdings, beside that of a long window (78 R4).

One component, `portfolio.recent_volatility`, in the internal dataset `portfolio.volatility_evidence`, which only the
analysis «Market regime and risk management» reads (78 R2). It computes nothing: every figure is Risk's, annualized
by Risk with the observed factor of its window, so a crypto and a share are never annualized by hand.

Rules, agreed with the AI Export consultant on 01/12/2026 (journal, 78 `R4-analisi-implementazione.md` and
`regime-AIX.md`, «R4: le risposte della corsia e l'accordo») and, for the history, on 22/12/2026 (journal, Phase 1.5
`03_trajectory/notes/analisi-TJ-P3.md`):

- **Two windows.** The long one is the risk evidence's 12 months (`risk_evidence_window`); the recent one is the
  last `RECENT_VOLATILITY_WINDOW_DAYS` calendar days up to the end of the export period. Each states its requested and
  its measured range, its observations and its annualization factor.
- **The portfolio** has one row per `PORTFOLIO_ROWS`, each with its own pair of figures and its own verdict on whether
  the two compare. `todays_holdings` reads Risk `risk_contribution` in both windows, with the same weights: the long
  figure is the one `portfolio.risk_concentration` prints (one memoized request), and a change between the two comes
  from the prices. `portfolio_history` reads Risk `historical_kpi` in historical mode, the time-weighted return the
  portfolio really had: it also moves with purchases, sales and deposits, so it says nothing of the market's phase.
  The holdings are those of the long result on today's holdings.
- **Each holding** reads Risk `asset_set_kpi` (its own series, on the set's joint calendar), and its row carries
  Risk's own eligibility verdict for each window (`RiskService.asset_eligibility`): its real quotes, and the reasons.
  A blocking reason (no price, fewer than `RISK_MIN_OBSERVATIONS` quotes, a missing conversion, a price of zero) withholds that cell;
  a warning (a late start, a stale end) keeps the figure and annotates it. A holding quoted weekly reads carried
  prices on the other days: without this, its figure would look measured on every day of the window.
- **Comparable or not, by length.** A pair is comparable when both windows are measured and the long one spans at
  least `COMPARABLE_LONG_WINDOW_MULTIPLE` times the recent window: the long window contains the recent one, so a
  shorter long window cannot move. A holding whose history starts inside a window shortens it for every holding
  (`window_shortened_by`), as in the risk evidence.
- **The reading threshold travels with the window.** `noise_reading_threshold_ratio` is the consultant's estimate of
  the relative difference under which the two figures read as the same, for this recent window's length: one map
  binds the two, so changing the window changes the threshold.
- **Never a failure.** A Risk refusal or error becomes a status with a `reason_code`, as in `risk_evidence.py`.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date as Date
from datetime import timedelta
from enum import StrEnum
from types import MappingProxyType

from pydantic import Field, model_validator
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.logging_config import get_logger
from backend.app.schemas.common import DateRangeModel, StrictModel
from backend.app.schemas.risk.outputs import RiskAssetSetKpiOutput, RiskContributionOutput, RiskKpiOutput
from backend.app.schemas.risk.results import RiskAnalyticResult, RiskQueryResponse
from backend.app.schemas.risk.scope import (
    AssetSetRiskScope,
    RiskAnalyticRequest,
    RiskEligibilityRequest,
    RiskEligibilityResponse,
    RiskQueryRequest,
)
from backend.app.schemas.risk.vocabulary import RiskCompositionPolicy, RiskEligibilityReason, RiskMode, RiskResultStatus, RiskScopeKind
from backend.app.services.ai_export.components.envelope import SectionEnvelope
from backend.app.services.ai_export.components.payloads.portfolio_broker import export_risk_scope
from backend.app.services.ai_export.components.risk_evidence import (
    PORTFOLIO_ROWS,
    REASON_RISK_ERROR,
    REASON_RISK_MISSING,
    RISK_EVIDENCE_WINDOW_MONTHS,
    PortfolioRow,
    RiskEvidenceExcludedAsset,
    RiskEvidenceShortenedBy,
    RiskEvidenceStatus,
    portfolio_history_volatility_result,
    risk_concentration_result,
    risk_evidence_window,
    shortened_by,
)
from backend.app.services.ai_export.components.spec import ComponentSpec
from backend.app.services.ai_export.components.types import BuildScope, Domain, PeriodBehavior, ResourceKey
from backend.app.services.ai_export.dependencies import BuildContext, ResourceLoadError, require_scope
from backend.app.services.platform.data_quality_thresholds import RISK_MIN_OBSERVATIONS
from backend.app.services.risk.service import RiskService
from backend.app.utils.runtime.errors import traceback_reported, traceback_reporting_request

logger = get_logger(__name__)

NOISE_READING_THRESHOLD_RATIO_BY_RECENT_WINDOW_DAYS: Mapping[int, float] = MappingProxyType({30: 1 / 3, 60: 0.25})
"""The relative difference under which a recent and a long volatility read as the same, by recent window length.

The consultant's estimate (journal, 78 `regime-AIX.md`, section 2), not a measurement: the 95% band of a volatility
estimated on the window's sessions is about ±31% at 30 days and ±22% at 60. A recent window without a threshold here
is refused at import.
"""
RECENT_VOLATILITY_WINDOW_DAYS = 60
"""The recent window, in calendar days up to the end of the export period (78 R4; the developer chose 60, 02/12/2026)."""
NOISE_READING_THRESHOLD_RATIO = NOISE_READING_THRESHOLD_RATIO_BY_RECENT_WINDOW_DAYS[RECENT_VOLATILITY_WINDOW_DAYS]
COMPARABLE_LONG_WINDOW_MULTIPLE = 3
"""A pair is comparable when the measured long window spans at least this many recent windows (the consultant's choice)."""

ASSET_SET_MAX_ASSETS = 100
"""Risk's limit on an asset set (`AssetSetRiskScope.asset_ids`): beyond it, the holdings' figures are unavailable."""

REASON_HOLDINGS_UNKNOWN = "holdings_unknown"
"""The long-window measure on today's holdings is unavailable, so the holdings Risk measures are unknown."""
REASON_TOO_MANY_HOLDINGS = "too_many_holdings"
REASON_LONG_WINDOW_UNAVAILABLE = "long_window_unavailable"
REASON_RECENT_WINDOW_UNAVAILABLE = "recent_window_unavailable"
REASON_LONG_WINDOW_TOO_SHORT = "long_window_too_short"
NOTE_ELIGIBILITY_UNAVAILABLE = "eligibility_unavailable"
"""Risk's eligibility verdict could not be read: the cell keeps its figure, unannotated."""

BLOCKING_ELIGIBILITY_REASONS = frozenset(
    {
        RiskEligibilityReason.NO_PRICE_HISTORY,
        RiskEligibilityReason.NO_PRICES,
        RiskEligibilityReason.TOO_FEW_QUOTES,
        RiskEligibilityReason.MISSING_FX,
        RiskEligibilityReason.ZERO_PRICE,
    }
)

VOLATILITY_SEMANTICS = (
    "Annualized volatility of daily returns, computed by Risk: the sample standard deviation of the window's returns, "
    "annualized with the observed factor of that window (annualization_factor). The portfolio has two rows: "
    "todays_holdings, today's weights over the net worth (cash at zero risk), whose long figure is the one the risk shares "
    "of portfolio.risk_concentration refer to; portfolio_history, the time-weighted return the portfolio really had, which "
    "also moves with purchases, sales and deposits. Each holding's is its own series. Compare a recent figure with the "
    "long one of the same row only. Volatilities do not add up."
)
CELL_SEMANTICS = (
    "A holding's *_quotes are its real quotes in that window; *_notes are Risk's eligibility reasons. A blocking reason "
    "(no_price_history, no_prices, too_few_quotes, missing_fx, zero_price) withholds the figure; starts_late and stale_at_end "
    "keep it. A holding quoted less often than daily reads carried prices on the other days, so its figure rests on its "
    "quotes, not on n_observations. eligibility_unavailable: Risk's check could not be read for that window, so the "
    "figure is kept unchecked and its quotes are null; it may rest on fewer real quotes than the window suggests. "
    "The portfolio's recent figure on todays_holdings includes the holdings whose own recent figure is withheld."
)
NOISE_SEMANTICS = "The noise reading threshold is estimated for this recent window's length; it is a reading threshold, not a measurement: a relative difference between the recent and the long figure below it is within the noise of the recent estimate."

_PORTFOLIO_RECENT_INSTANCE_ID = "ai_export_recent_portfolio_volatility"
_HISTORY_RECENT_INSTANCE_ID = "ai_export_history_recent_volatility"
_HOLDINGS_INSTANCE_ID = "ai_export_holding_volatility"
_PORTFOLIO_RECENT_RESOURCE: ResourceKey[RiskQueryResponse] = ResourceKey("portfolio.recent_volatility_portfolio_result", RiskQueryResponse)
_HISTORY_RECENT_RESOURCE: ResourceKey[RiskQueryResponse] = ResourceKey("portfolio.recent_volatility_history_result", RiskQueryResponse)
_HOLDINGS_LONG_RESOURCE: ResourceKey[RiskQueryResponse] = ResourceKey("portfolio.recent_volatility_holdings_long_result", RiskQueryResponse)
_HOLDINGS_RECENT_RESOURCE: ResourceKey[RiskQueryResponse] = ResourceKey("portfolio.recent_volatility_holdings_recent_result", RiskQueryResponse)
_ELIGIBILITY_LONG_RESOURCE: ResourceKey[RiskEligibilityResponse] = ResourceKey("portfolio.recent_volatility_eligibility_long", RiskEligibilityResponse)
_ELIGIBILITY_RECENT_RESOURCE: ResourceKey[RiskEligibilityResponse] = ResourceKey("portfolio.recent_volatility_eligibility_recent", RiskEligibilityResponse)


class VolatilityWindow(StrEnum):
    LONG = "long"
    RECENT = "recent"


class VolatilityMeasure(StrEnum):
    """What a window was measured for: a row of the portfolio (`PortfolioRow`), or each holding on its own series."""

    PORTFOLIO_HISTORY = PortfolioRow.PORTFOLIO_HISTORY.value
    TODAYS_HOLDINGS = PortfolioRow.TODAYS_HOLDINGS.value
    EACH_HOLDING = "each_holding"


_MEASURE_SUBJECTS: Mapping[VolatilityMeasure, str] = MappingProxyType(
    {
        VolatilityMeasure.PORTFOLIO_HISTORY: "volatility of the portfolio's history",
        VolatilityMeasure.TODAYS_HOLDINGS: "portfolio volatility on today's holdings",
        VolatilityMeasure.EACH_HOLDING: "volatility of each holding",
    }
)


def _require_comparability_reason(comparable: bool, reason: str | None) -> None:
    if comparable == (reason is not None):
        raise ValueError("a comparability flag carries a reason exactly when it is false")


class VolatilityWindowFacts(StrictModel):
    """One Risk measure over one window: its status and what it measured.

    `window_shortened_by` names holdings, so the portfolio's history never carries it: its start is the portfolio's own.
    """

    measured_on: VolatilityMeasure
    window: VolatilityWindow
    status: RiskEvidenceStatus
    reason_code: str | None = None
    message: str | None = None
    requested_start: Date
    requested_end: Date
    analyzed_start: Date | None = None
    analyzed_end: Date | None = None
    n_observations: int | None = Field(default=None, ge=0)
    annualization_factor: float | None = Field(default=None, gt=0)
    window_shortened_by: tuple[RiskEvidenceShortenedBy, ...] = ()

    @model_validator(mode="after")
    def _validate_status(self) -> VolatilityWindowFacts:
        if self.window_shortened_by and self.measured_on is VolatilityMeasure.PORTFOLIO_HISTORY:
            raise ValueError("the portfolio's history has no holding that shortens it")
        measured = (self.analyzed_start, self.analyzed_end, self.n_observations, self.annualization_factor)
        if self.available:
            if self.reason_code is not None or self.message is not None:
                raise ValueError("an available window must not carry reason_code/message")
            if any(value is None for value in measured):
                raise ValueError("an available window states its measured range, observations and annualization factor")
            if self.analyzed_end < self.analyzed_start:
                raise ValueError("analyzed_end must not precede analyzed_start")
        else:
            if not self.reason_code or not self.message:
                raise ValueError("an unavailable window requires reason_code and message")
            if any(value is not None for value in measured):
                raise ValueError("an unavailable window must not carry measured facts")
        return self

    @property
    def available(self) -> bool:
        return self.status in {RiskEvidenceStatus.OK, RiskEvidenceStatus.PARTIAL}

    @property
    def measured_days(self) -> int | None:
        if self.analyzed_start is None or self.analyzed_end is None:
            return None
        return (self.analyzed_end - self.analyzed_start).days + 1


class PortfolioVolatilityRow(StrictModel):
    """The portfolio's long and recent volatility measured on one thing, and whether the two compare."""

    measured_on: PortfolioRow
    long_volatility_ratio: float | None = Field(default=None, ge=0)
    recent_volatility_ratio: float | None = Field(default=None, ge=0)
    windows_comparable: bool
    comparability_reason_code: str | None = None

    @model_validator(mode="after")
    def _validate_comparability(self) -> PortfolioVolatilityRow:
        _require_comparability_reason(self.windows_comparable, self.comparability_reason_code)
        return self


class HoldingVolatilityRow(StrictModel):
    """One holding: its long and recent volatility, each with its real quotes and Risk's eligibility reasons."""

    asset_id: int
    long_volatility_ratio: float | None = Field(default=None, ge=0)
    recent_volatility_ratio: float | None = Field(default=None, ge=0)
    long_quotes: int | None = Field(default=None, ge=0)
    recent_quotes: int | None = Field(default=None, ge=0)
    long_notes: tuple[str, ...] = ()
    recent_notes: tuple[str, ...] = ()


class PortfolioRecentVolatilityPayload(StrictModel):
    """`portfolio.recent_volatility`: the portfolio's and each holding's volatility, recent beside long (78 R4).

    The status of each figure is that of its window (`windows`). `composition_as_of` and `excluded_assets` are facts of
    today's holdings.
    """

    composition_as_of: Date
    calculation_currency: str
    recent_window_days: int = RECENT_VOLATILITY_WINDOW_DAYS
    long_window_months: int = RISK_EVIDENCE_WINDOW_MONTHS
    min_quotes: int = RISK_MIN_OBSERVATIONS
    noise_reading_threshold_ratio: float = NOISE_READING_THRESHOLD_RATIO
    comparable_long_window_multiple: int = COMPARABLE_LONG_WINDOW_MULTIPLE
    windows: tuple[VolatilityWindowFacts, ...]
    portfolio_rows: tuple[PortfolioVolatilityRow, ...]
    holdings_windows_comparable: bool
    holdings_comparability_reason_code: str | None = None
    rows: tuple[HoldingVolatilityRow, ...] = ()
    excluded_assets: tuple[RiskEvidenceExcludedAsset, ...] = ()
    volatility_semantics: str = VOLATILITY_SEMANTICS
    cell_semantics: str = CELL_SEMANTICS
    noise_semantics: str = NOISE_SEMANTICS

    @model_validator(mode="after")
    def _validate_comparability(self) -> PortfolioRecentVolatilityPayload:
        _require_comparability_reason(self.holdings_windows_comparable, self.holdings_comparability_reason_code)
        if tuple(row.measured_on for row in self.portfolio_rows) != PORTFOLIO_ROWS:
            raise ValueError("the portfolio has one row per PORTFOLIO_ROWS, in that order")
        return self


def recent_volatility_window(scope: BuildScope) -> DateRangeModel:
    """The recent window: `RECENT_VOLATILITY_WINDOW_DAYS` calendar days up to the end of the export period, both ends included."""
    return DateRangeModel(start=scope.period_end - timedelta(days=RECENT_VOLATILITY_WINDOW_DAYS - 1), end=scope.period_end)


def _require_portfolio_scope(context: BuildContext) -> BuildScope:
    return require_scope(context, Domain.PORTFOLIO, owner="the recent volatility component")


async def _memoized(context: BuildContext, key: ResourceKey, loader, *, subject: str):
    """One Risk call through the request's resource cache; None, logged once, when it could not be completed."""
    try:
        return await context.db_resource(key, loader)
    except ResourceLoadError as error:
        # Isolation boundary: a Risk failure becomes a status of the section, never a failed snapshot.
        if traceback_reported(error):
            logger.warning("AI Export recent volatility: Risk call not completed", subject=subject, logged_with_request_id=traceback_reporting_request(error))
        else:
            logger.warning("AI Export recent volatility: Risk call not completed", subject=subject, exc_info=error)
        return None


def _first(response: RiskQueryResponse | None, instance_id: str) -> RiskAnalyticResult | None:
    if response is None:
        return None
    return next((item for item in response.items if item.instance_id == instance_id), None)


async def portfolio_history_recent_volatility_result(context: BuildContext, scope: BuildScope) -> RiskAnalyticResult | None:
    """The volatility the portfolio had over the recent window (Risk `historical_kpi`, historical mode)."""

    async def _loader(session: AsyncSession) -> RiskQueryResponse:
        request = RiskQueryRequest(
            scope=export_risk_scope(scope),
            date_range=recent_volatility_window(scope),
            target_currency=scope.target_currency,
            mode=RiskMode.HISTORICAL,
            analytics=[RiskAnalyticRequest(instance_id=_HISTORY_RECENT_INSTANCE_ID, analytic_code="historical_kpi")],
        )
        return await RiskService(session, context.portfolio_reads).execute(user_id=scope.user_id, request=request)

    return _first(await _memoized(context, _HISTORY_RECENT_RESOURCE, _loader, subject="portfolio history recent"), _HISTORY_RECENT_INSTANCE_ID)


def _window_facts(result: RiskAnalyticResult | None, *, window: VolatilityWindow, measured_on: VolatilityMeasure, requested: DateRangeModel, unavailable_reason: str | None = None) -> VolatilityWindowFacts:
    base = {"measured_on": measured_on, "window": window, "requested_start": requested.start, "requested_end": requested.end or requested.start}
    subject = f"{_MEASURE_SUBJECTS[measured_on]} over the {window.value} window"
    if unavailable_reason is not None:
        return VolatilityWindowFacts(**base, status=RiskEvidenceStatus.UNAVAILABLE, reason_code=unavailable_reason, message=f"The {subject} is unavailable.")
    if result is None:
        return VolatilityWindowFacts(**base, status=RiskEvidenceStatus.FAILED, reason_code=REASON_RISK_ERROR, message=f"The {subject} could not be computed.")
    if measured_on is not VolatilityMeasure.PORTFOLIO_HISTORY:
        base["window_shortened_by"] = shortened_by(result)
    if result.status in {RiskResultStatus.OK, RiskResultStatus.PARTIAL} and result.metadata is not None:
        metadata = result.metadata
        return VolatilityWindowFacts(
            **base,
            status=RiskEvidenceStatus(result.status.value),
            analyzed_start=metadata.analyzed_range.start,
            analyzed_end=metadata.analyzed_range.end or metadata.analyzed_range.start,
            n_observations=metadata.n_observations,
            annualization_factor=metadata.annualization_factor,
        )
    reason = result.error.code.value if result.error is not None else REASON_RISK_MISSING
    if result.status == RiskResultStatus.FAILED:
        return VolatilityWindowFacts(**base, status=RiskEvidenceStatus.FAILED, reason_code=reason, message=f"The {subject} could not be computed.")
    return VolatilityWindowFacts(**base, status=RiskEvidenceStatus.UNAVAILABLE, reason_code=reason, message=f"The {subject} is unavailable.")


def _comparability(long: VolatilityWindowFacts, recent: VolatilityWindowFacts) -> tuple[bool, str | None]:
    if not long.available:
        return False, REASON_LONG_WINDOW_UNAVAILABLE
    if not recent.available:
        return False, REASON_RECENT_WINDOW_UNAVAILABLE
    if (long.measured_days or 0) < COMPARABLE_LONG_WINDOW_MULTIPLE * RECENT_VOLATILITY_WINDOW_DAYS:
        return False, REASON_LONG_WINDOW_TOO_SHORT
    return True, None


def _cell(volatility: float | None, verdict, *, eligibility_read: bool) -> tuple[float | None, int | None, tuple[str, ...]]:
    """A holding's figure in one window, with its real quotes and Risk's reasons; a blocking reason withholds it."""
    if not eligibility_read:
        return volatility, None, (NOTE_ELIGIBILITY_UNAVAILABLE,)
    if verdict is None:
        return volatility, None, ()
    reasons = tuple(reason.value for reason in verdict.reasons)
    if any(reason in BLOCKING_ELIGIBILITY_REASONS for reason in verdict.reasons):
        return None, verdict.quotes_in_period, reasons
    return volatility, verdict.quotes_in_period, reasons


def _volatilities(result: RiskAnalyticResult | None) -> dict[int, float]:
    if result is None or result.status not in {RiskResultStatus.OK, RiskResultStatus.PARTIAL} or not isinstance(result.output, RiskAssetSetKpiOutput):
        return {}
    return {item.asset_id: item.volatility for item in result.output.items}


def _portfolio_volatility(result: RiskAnalyticResult | None) -> float | None:
    """The portfolio's figure in an available result: the total of the risk shares, or the history's own."""
    if result is None or result.status not in {RiskResultStatus.OK, RiskResultStatus.PARTIAL}:
        return None
    if isinstance(result.output, RiskContributionOutput):
        return result.output.portfolio_volatility
    return result.output.volatility if isinstance(result.output, RiskKpiOutput) else None


async def _todays_holdings_recent_result(context: BuildContext, scope: BuildScope) -> RiskAnalyticResult | None:
    """The volatility of today's holdings over the recent window, by the analytic of the long one."""

    async def _loader(session: AsyncSession) -> RiskQueryResponse:
        request = RiskQueryRequest(
            scope=export_risk_scope(scope),
            date_range=recent_volatility_window(scope),
            target_currency=scope.target_currency,
            mode=RiskMode.CURRENT_COMPOSITION,
            composition_policy=RiskCompositionPolicy.CURRENT_BUY_AND_HOLD,
            analytics=[RiskAnalyticRequest(instance_id=_PORTFOLIO_RECENT_INSTANCE_ID, analytic_code="risk_contribution")],
        )
        return await RiskService(session, context.portfolio_reads).execute(user_id=scope.user_id, request=request)

    return _first(await _memoized(context, _PORTFOLIO_RECENT_RESOURCE, _loader, subject="portfolio recent"), _PORTFOLIO_RECENT_INSTANCE_ID)


async def _portfolio_results(context: BuildContext, scope: BuildScope, row: PortfolioRow) -> tuple[RiskAnalyticResult | None, RiskAnalyticResult | None]:
    """The long and the recent result of one row of the portfolio."""
    if row is PortfolioRow.PORTFOLIO_HISTORY:
        return await portfolio_history_volatility_result(context, scope), await portfolio_history_recent_volatility_result(context, scope)
    return await risk_concentration_result(context, scope), await _todays_holdings_recent_result(context, scope)


async def _build_recent_volatility(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> PortfolioRecentVolatilityPayload:  # noqa: C901 — one block per measure, each with its own refusal
    del dependencies
    scope = _require_portfolio_scope(context)
    long_range = risk_evidence_window(scope)
    recent_range = recent_volatility_window(scope)

    # The portfolio, one row at a time: two results, their windows and whether they compare.
    portfolio_rows: list[PortfolioVolatilityRow] = []
    windows: list[VolatilityWindowFacts] = []
    for row in PORTFOLIO_ROWS:
        long_figure, recent_figure = await _portfolio_results(context, scope, row)
        measured_on = VolatilityMeasure(row.value)
        long_facts = _window_facts(long_figure, window=VolatilityWindow.LONG, measured_on=measured_on, requested=long_range)
        recent_facts = _window_facts(recent_figure, window=VolatilityWindow.RECENT, measured_on=measured_on, requested=recent_range)
        comparable, reason = _comparability(long_facts, recent_facts)
        windows += (long_facts, recent_facts)
        portfolio_rows.append(
            PortfolioVolatilityRow(
                measured_on=row,
                long_volatility_ratio=_portfolio_volatility(long_figure) if long_facts.available else None,
                recent_volatility_ratio=_portfolio_volatility(recent_figure) if recent_facts.available else None,
                windows_comparable=comparable,
                comparability_reason_code=reason,
            )
        )

    # The holdings: those Risk measured today over the long window, each on its own series.
    long_result = await risk_concentration_result(context, scope)
    long_measured = long_result is not None and long_result.status in {RiskResultStatus.OK, RiskResultStatus.PARTIAL} and long_result.metadata is not None
    long_output = long_result.output if long_measured and isinstance(long_result.output, RiskContributionOutput) else None
    asset_ids = sorted(item.asset_id for item in long_output.items) if long_output is not None else []
    holdings_reason = REASON_HOLDINGS_UNKNOWN if long_output is None else (REASON_TOO_MANY_HOLDINGS if len(asset_ids) > ASSET_SET_MAX_ASSETS else None)
    if holdings_reason is None and not asset_ids:
        holdings_reason = REASON_HOLDINGS_UNKNOWN

    def _holdings(window: DateRangeModel):
        async def _loader(session: AsyncSession) -> RiskQueryResponse:
            request = RiskQueryRequest(
                scope=AssetSetRiskScope(kind=RiskScopeKind.ASSET_SET, asset_ids=asset_ids),
                date_range=window,
                target_currency=scope.target_currency,
                mode=RiskMode.HISTORICAL,
                analytics=[RiskAnalyticRequest(instance_id=_HOLDINGS_INSTANCE_ID, analytic_code="asset_set_kpi")],
            )
            return await RiskService(session, context.portfolio_reads).execute(user_id=scope.user_id, request=request)

        return _loader

    def _eligibility(window: DateRangeModel):
        async def _loader(session: AsyncSession) -> RiskEligibilityResponse:
            return await RiskService(session).asset_eligibility(RiskEligibilityRequest(asset_ids=asset_ids, date_range=window, target_currency=scope.target_currency))

        return _loader

    if holdings_reason is None:
        holdings_long_result = _first(await _memoized(context, _HOLDINGS_LONG_RESOURCE, _holdings(long_range), subject="holdings long"), _HOLDINGS_INSTANCE_ID)
        holdings_recent_result = _first(await _memoized(context, _HOLDINGS_RECENT_RESOURCE, _holdings(recent_range), subject="holdings recent"), _HOLDINGS_INSTANCE_ID)
        eligibility_long = await _memoized(context, _ELIGIBILITY_LONG_RESOURCE, _eligibility(long_range), subject="eligibility long")
        eligibility_recent = await _memoized(context, _ELIGIBILITY_RECENT_RESOURCE, _eligibility(recent_range), subject="eligibility recent")
    else:
        holdings_long_result = holdings_recent_result = None
        eligibility_long = eligibility_recent = None
    holdings_long = _window_facts(holdings_long_result, window=VolatilityWindow.LONG, measured_on=VolatilityMeasure.EACH_HOLDING, requested=long_range, unavailable_reason=holdings_reason)
    holdings_recent = _window_facts(holdings_recent_result, window=VolatilityWindow.RECENT, measured_on=VolatilityMeasure.EACH_HOLDING, requested=recent_range, unavailable_reason=holdings_reason)

    rows: list[HoldingVolatilityRow] = []
    if holdings_reason is None:
        long_volatility = _volatilities(holdings_long_result)
        recent_volatility = _volatilities(holdings_recent_result)
        long_verdicts = {item.asset_id: item for item in eligibility_long.items} if eligibility_long is not None else {}
        recent_verdicts = {item.asset_id: item for item in eligibility_recent.items} if eligibility_recent is not None else {}
        for asset_id in asset_ids:
            long_cell = _cell(long_volatility.get(asset_id), long_verdicts.get(asset_id), eligibility_read=eligibility_long is not None)
            recent_cell = _cell(recent_volatility.get(asset_id), recent_verdicts.get(asset_id), eligibility_read=eligibility_recent is not None)
            rows.append(
                HoldingVolatilityRow(
                    asset_id=asset_id,
                    long_volatility_ratio=long_cell[0],
                    recent_volatility_ratio=recent_cell[0],
                    long_quotes=long_cell[1],
                    recent_quotes=recent_cell[1],
                    long_notes=long_cell[2],
                    recent_notes=recent_cell[2],
                )
            )

    holdings_comparable, holdings_reason_code = _comparability(holdings_long, holdings_recent)
    excluded = ()
    if long_result is not None and long_result.metadata is not None:
        excluded = tuple(RiskEvidenceExcludedAsset(asset_id=item.asset_id, reason=item.reason) for item in long_result.metadata.excluded_assets)
    composition_as_of = long_result.metadata.composition_as_of if long_result is not None and long_result.metadata is not None and long_result.metadata.composition_as_of is not None else scope.period_end
    return PortfolioRecentVolatilityPayload(
        composition_as_of=composition_as_of,
        calculation_currency=scope.target_currency,
        windows=(*windows, holdings_long, holdings_recent),
        portfolio_rows=tuple(portfolio_rows),
        holdings_windows_comparable=holdings_comparable,
        holdings_comparability_reason_code=holdings_reason_code,
        rows=tuple(rows),
        excluded_assets=excluded,
    )


PORTFOLIO_RECENT_VOLATILITY_COMPONENT = ComponentSpec(
    component_id="portfolio.recent_volatility",
    version=2,
    domains=frozenset({Domain.PORTFOLIO}),
    output_model=PortfolioRecentVolatilityPayload,
    builder=_build_recent_volatility,
    period_behavior=PeriodBehavior.AS_OF,
)

PORTFOLIO_VOLATILITY_EVIDENCE_COMPONENTS: tuple[ComponentSpec, ...] = (PORTFOLIO_RECENT_VOLATILITY_COMPONENT,)


__all__ = [
    "ASSET_SET_MAX_ASSETS",
    "BLOCKING_ELIGIBILITY_REASONS",
    "COMPARABLE_LONG_WINDOW_MULTIPLE",
    "NOISE_READING_THRESHOLD_RATIO",
    "NOISE_READING_THRESHOLD_RATIO_BY_RECENT_WINDOW_DAYS",
    "NOTE_ELIGIBILITY_UNAVAILABLE",
    "PORTFOLIO_RECENT_VOLATILITY_COMPONENT",
    "PORTFOLIO_VOLATILITY_EVIDENCE_COMPONENTS",
    "REASON_HOLDINGS_UNKNOWN",
    "REASON_LONG_WINDOW_TOO_SHORT",
    "REASON_LONG_WINDOW_UNAVAILABLE",
    "REASON_RECENT_WINDOW_UNAVAILABLE",
    "REASON_TOO_MANY_HOLDINGS",
    "RECENT_VOLATILITY_WINDOW_DAYS",
    "HoldingVolatilityRow",
    "PortfolioRecentVolatilityPayload",
    "PortfolioVolatilityRow",
    "VolatilityMeasure",
    "VolatilityWindow",
    "VolatilityWindowFacts",
    "portfolio_history_recent_volatility_result",
    "recent_volatility_window",
]
