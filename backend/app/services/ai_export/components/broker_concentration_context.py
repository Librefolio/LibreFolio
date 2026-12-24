"""Broker concentration adequacy evidence `ComponentSpec` builders (Phase 0 AI Export adequacy remediation).

Two standalone, broker-owned components that expose *already-computed*
deterministic concentration evidence inside the public Broker general snapshot,
without touching shared catalog/registry wiring:

- ``broker.concentration_context``: surfaces the existing broker report
  ``allocation_by_type``/``allocation_by_sector``/``allocation_by_geography``
  slices verbatim (mapped 1:1 through the shared ``map_allocation_slice``
  helper), plus a backend-owned ``allocation_by_currency`` breakdown computed
  from the very same ``PortfolioReportResponse`` holdings (native valuation
  currency + snapshot ``current_value``), and preserves the HHI-points /
  largest-position-weight concentration metrics already produced by
  ``broker.allocation_concentration``. Every dimension carries an explicit
  coverage/unknown bucket so an undetermined native currency or an
  unpriced position degrades honestly instead of being silently dropped or
  coerced.

- ``broker.concentration_comparison``: an optional broker-vs-portfolio
  comparator. The portfolio is the brokers the user owns, each whole (R11),
  resolved once by ``prepare_request`` (78 L10b, D13 (c1); until version 2 it
  was every broker the user could access). A broker the user does not own has
  no comparison (``broker_not_owned``). The portfolio report is memoized under
  a distinct broker-owned resource key, so it is loaded at most once and never
  duplicates the broker-filtered report load. It emits broker/portfolio HHI points,
  largest position weight, position counts and market-value totals with deltas
  only when both sides are comparable, and an explicit typed ``unavailable``
  reason otherwise. It never exposes asset/lot/transaction row identifiers.

No financial formula is reimplemented here: allocation slices and HHI/largest
metrics come straight off the engine report, and the currency breakdown is a
pure deterministic regrouping of holding snapshot values already in the report.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date as Date
from decimal import Decimal
from enum import StrEnum
from typing import Literal

from pydantic import Field, model_validator

from backend.app.schemas.common import Currency, CurrencyCode, SafeDecimal, StrictModel
from backend.app.schemas.portfolio.report import PortfolioReportResponse
from backend.app.schemas.portfolio.summary import PortfolioHolding, PortfolioSummary
from backend.app.services.ai_export.components.envelope import SectionEnvelope
from backend.app.services.ai_export.components.payloads.portfolio_broker import (
    ALLOCATION_DIMENSION_SEMANTICS,
    AllocationSlice,
    load_portfolio_report,
    map_allocation_slice,
)
from backend.app.services.ai_export.components.payloads.short_positions import ShortPositionsBlock, report_rows, short_positions_block, short_positions_semantics
from backend.app.services.ai_export.components.resources import BROKER_REPORT_RESOURCE
from backend.app.services.ai_export.components.spec import ComponentSpec
from backend.app.services.ai_export.components.types import BrokerScopeSource, BuildScope, Domain, PeriodBehavior, ResourceKey
from backend.app.services.ai_export.dependencies import BuildContext, BuildContextScopeError, ResourceLoadError, require_scope
from backend.app.services.financial_math.portfolio.short_positions import base_with_shorts
from backend.app.services.financial_math.weights import concentration, percent_of, slice_percents

# Whole-portfolio (unfiltered) report resource used only by the comparator. It is
# a *different* cache slot from `broker.report` (the broker-filtered load), so the
# two loads never collide and each is memoized exactly once per request.
_BROKER_WHOLE_PORTFOLIO_REPORT_RESOURCE: ResourceKey[PortfolioReportResponse] = ResourceKey("broker.whole_portfolio_report", PortfolioReportResponse)

# Machine-readable reasons the comparator carries no comparison metrics.
REASON_BROKER_EMPTY = "broker_summary_unavailable"
REASON_BROKER_NO_POSITIONS = "broker_has_no_positions"
REASON_PORTFOLIO_EMPTY = "portfolio_summary_unavailable"
REASON_PORTFOLIO_NO_POSITIONS = "portfolio_has_no_positions"
REASON_PORTFOLIO_LOAD_FAILED = "portfolio_report_load_failed"
REASON_BROKER_NOT_OWNED = "broker_not_owned"
"""78 L10b (D13 (c1)): the user does not own this broker, so it is no part of the user's portfolio to compare with."""


def _require_broker_scope(context: BuildContext) -> BuildScope:
    scope = require_scope(context, Domain.BROKER, owner="broker concentration components")
    if scope.broker_id is None:
        raise BuildContextScopeError("broker concentration components require BuildScope.broker_id")
    return scope


# =============================================================================
# Shared deterministic concentration math (read straight off the engine report)
# =============================================================================


def concentration_metrics(summary: PortfolioSummary | None) -> tuple[Decimal | None, Decimal | None, int]:
    """Largest position weight and Herfindahl points over the *entire* holding set.

    The same function as `broker_financial._concentration_metrics`,
    `financial_math.weights.concentration` (no top-N truncation), so the
    context/comparator numbers reconcile 1:1 with the frozen
    `broker.allocation_concentration` section.
    """
    if summary is None:
        return None, None, 0
    largest, herfindahl = concentration(holding.nav_weight_percent for holding in summary.holdings if holding.nav_weight_percent is not None)
    return largest, herfindahl, len(summary.holdings)


def _holding_native_currency(holding: PortfolioHolding) -> str | None:
    """The holding's native valuation currency, or ``None`` when undetermined.

    Uses the currency the engine actually valued the position in
    (``valuation_effective_currency``), falling back to the reference-price
    currency. ``None`` (e.g. an unpriced ``MISSING`` valuation) routes the
    position into the explicit unknown bucket rather than being dropped.
    """
    return holding.valuation_effective_currency or holding.valuation_reference_currency


# =============================================================================
# broker.concentration_context
# =============================================================================


class CurrencyAllocationSlice(StrictModel):
    """One native-currency allocation slice of the broker's snapshot market value.

    ``currency == None`` is the explicit *unknown* bucket (positions whose native
    valuation currency could not be determined, or which carry no snapshot
    value). ``amount`` is always expressed in the report ``target_currency``;
    ``percent`` is the slice's share of the total *valued* market value, shorts
    included, and is ``None`` only when there is none above zero to divide by.
    Only what is owned is in a slice.
    """

    currency: CurrencyCode | None = Field(None, description="Native valuation currency; None == undetermined/unknown bucket.")
    amount: Currency
    percent: SafeDecimal | None = None
    position_count: int = Field(ge=0)


class ConcentrationCoverage(StrictModel):
    """Explicit covered/unknown split so undetermined-currency positions stay visible.

    Every count and value is of the owned positions; ``short_position_count`` counts the others, ``None`` without one.
    """

    valued_market_value: Currency
    covered_market_value: Currency
    unknown_market_value: Currency
    position_count: int = Field(ge=0)
    covered_position_count: int = Field(ge=0)
    unknown_position_count: int = Field(ge=0)
    short_position_count: int | None = Field(None, ge=1, description="The positions sold short, one for each asset and broker, in no other count or value of this block; None without a short")


class BrokerConcentrationContextPayload(StrictModel):
    """Renderer-neutral concentration evidence: existing dimensions + currency breakdown + preserved HHI."""

    broker_id: int
    as_of: Date
    target_currency: CurrencyCode
    position_count: int = Field(ge=0)
    market_value: Currency | None = None
    largest_position_weight_percent: SafeDecimal | None = None
    herfindahl_index_points: SafeDecimal | None = Field(
        None,
        description="Sum of squared nav_weight_percent across ALL positions (no top-N truncation); higher = more concentrated. 10000 == fully concentrated in one position.",
    )
    allocation_by_type: list[AllocationSlice] = Field(default_factory=list)
    allocation_by_sector: list[AllocationSlice] = Field(default_factory=list)
    allocation_by_geography: list[AllocationSlice] = Field(default_factory=list)
    allocation_by_currency: list[CurrencyAllocationSlice] = Field(default_factory=list)
    currency_coverage: ConcentrationCoverage
    short_positions: ShortPositionsBlock | None = None
    short_positions_semantics: str | None = None
    allocation_dimension_semantics: str
    currency_allocation_semantics: str
    concentration_semantics: str


def _map_slices(items: Sequence, *, currency_code: str) -> list[AllocationSlice]:
    """Maps engine allocation items 1:1 and sorts deterministically (desc percent, then name; a slice without a percent
    — a sum at or below zero — sorts as 0)."""
    slices = [map_allocation_slice(item, currency_code=currency_code) for item in items]
    return sorted(slices, key=lambda slice_: (-(slice_.percent if slice_.percent is not None else Decimal("0")), slice_.name))


def build_currency_allocation(summary: PortfolioSummary | None, *, currency_code: str) -> tuple[list[CurrencyAllocationSlice], ConcentrationCoverage]:
    """Backend-owned native-currency allocation with an explicit unknown bucket.

    Groups every owned holding's snapshot ``current_value`` (already in
    ``target_currency``) by its native valuation currency. Positions with an
    undetermined native currency, or with no snapshot value, are aggregated into
    a single ``currency == None`` unknown slice. Percentages are the slice share
    of the total *valued* market value (covered + unknown-but-valued), so they
    sum to 100 whenever any position carries value. A short is in no slice, also
    when it has no value, but what it is worth is taken off the total they
    divide by, so with one they sum to more than 100.
    """
    zero = Currency(code=currency_code, amount=Decimal("0"))
    if summary is None:
        empty_coverage = ConcentrationCoverage(valued_market_value=zero, covered_market_value=zero, unknown_market_value=zero, position_count=0, covered_position_count=0, unknown_position_count=0)
        return [], empty_coverage

    covered_amounts: dict[str, Decimal] = {}
    covered_counts: dict[str, int] = {}
    unknown_amount = Decimal("0")
    unknown_count = 0
    owned = [holding for holding in summary.holdings if holding.direction == "LONG"]
    shorts = [holding for holding in summary.holdings if holding.direction == "SHORT"]
    for holding in owned:
        native = _holding_native_currency(holding)
        value = holding.current_value
        if native is None or value is None:
            unknown_count += 1
            if value is not None:
                unknown_amount += value
            continue
        covered_amounts[native] = covered_amounts.get(native, Decimal("0")) + value
        covered_counts[native] = covered_counts.get(native, 0) + 1

    covered_total = sum(covered_amounts.values(), Decimal("0"))
    valued_total = covered_total + unknown_amount

    # One rule for every allocation (MF-C2): the slices, the unknown bucket included, as shares of their sum.
    amounts = {**covered_amounts, None: unknown_amount}
    percents = slice_percents(amounts, base=base_with_shorts(amounts.values(), {index: holding.current_value for index, holding in enumerate(shorts) if holding.current_value is not None}))

    slices: list[CurrencyAllocationSlice] = [
        CurrencyAllocationSlice(
            currency=code,
            amount=Currency(code=currency_code, amount=amount),
            percent=percents[code],
            position_count=covered_counts[code],
        )
        for code, amount in covered_amounts.items()
    ]
    # Deterministic order: known currencies by descending share then code; unknown last.
    slices.sort(key=lambda slice_: (-(slice_.percent if slice_.percent is not None else Decimal("0")), slice_.currency or ""))
    if unknown_count:
        slices.append(
            CurrencyAllocationSlice(
                currency=None,
                amount=Currency(code=currency_code, amount=unknown_amount),
                percent=percents[None],
                position_count=unknown_count,
            )
        )

    covered_count_total = sum(covered_counts.values())
    coverage = ConcentrationCoverage(
        valued_market_value=Currency(code=currency_code, amount=valued_total),
        covered_market_value=Currency(code=currency_code, amount=covered_total),
        unknown_market_value=Currency(code=currency_code, amount=unknown_amount),
        position_count=len(owned),
        covered_position_count=covered_count_total,
        unknown_position_count=unknown_count,
        short_position_count=len(shorts) or None,
    )
    return slices, coverage


async def _build_broker_concentration_context(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> BrokerConcentrationContextPayload:
    scope = _require_broker_scope(context)
    # Loaded from the same shared (memoized) `broker.report` resource every other
    # broker financial component uses - no extra `get_report` call is triggered.
    report = await load_portfolio_report(context, scope, BROKER_REPORT_RESOURCE)
    summary = report.summary
    currency_code = scope.target_currency
    largest, herfindahl, position_count = concentration_metrics(summary)
    currency_slices, coverage = build_currency_allocation(summary, currency_code=currency_code)
    return BrokerConcentrationContextPayload(
        broker_id=scope.broker_id,
        as_of=scope.snapshot_as_of,
        target_currency=currency_code,
        position_count=position_count,
        market_value=summary.market_value if summary else None,
        largest_position_weight_percent=largest,
        herfindahl_index_points=herfindahl,
        allocation_by_type=_map_slices(summary.allocation_by_type if summary else (), currency_code=currency_code),
        allocation_by_sector=_map_slices(summary.allocation_by_sector if summary else (), currency_code=currency_code),
        allocation_by_geography=_map_slices(summary.allocation_by_geography if summary else (), currency_code=currency_code),
        allocation_by_currency=currency_slices,
        currency_coverage=coverage,
        short_positions=short_positions_block(summary.short_positions if summary else None, currency_code=currency_code),
        short_positions_semantics=short_positions_semantics(report_rows(report)),
        allocation_dimension_semantics=ALLOCATION_DIMENSION_SEMANTICS,
        currency_allocation_semantics="Currency allocation groups current position market value by native valuation currency. Cash is excluded and remains in broker cash fields.",
        concentration_semantics="Largest-position weight and HHI use position nav_weight_percent: current position value / total NAV. Cash is included in the denominator but is not itself an HHI term.",
    )


# =============================================================================
# broker.concentration_comparison (broker vs whole portfolio)
# =============================================================================


class ConcentrationComparisonStatus(StrEnum):
    """Honest lifecycle status of the broker-vs-portfolio concentration comparison."""

    OK = "ok"
    UNAVAILABLE = "unavailable"


class BrokerConcentrationComparisonPayload(StrictModel):
    """Broker-vs-whole-portfolio concentration comparison, or an explicit unavailable reason.

    On ``ok`` every ``broker_*``/``portfolio_*`` metric and its ``*_delta`` is
    present (delta == broker - portfolio); on ``unavailable`` every metric is
    ``None`` and ``reason_code``/``message`` explain why, so an optional analysis
    section degrades honestly. Only the scoped ``broker_id`` entity identifier is
    exposed - never any asset/lot/transaction row identifier.
    """

    status: ConcentrationComparisonStatus
    reason_code: str | None = None
    message: str | None = None

    broker_id: int
    target_currency: CurrencyCode
    amounts_basis: Literal["owned_brokers_whole"] = Field(
        "owned_brokers_whole",
        description="Both sides count each broker whole, as the broker page does (R11). The portfolio side is the brokers the user owns (78 L10b), each whole: not the Dashboard's portfolio, where an owner's share reduces each broker.",
    )

    broker_position_count: int | None = Field(None, ge=0)
    portfolio_position_count: int | None = Field(None, ge=0)

    broker_herfindahl_index_points: SafeDecimal | None = None
    portfolio_herfindahl_index_points: SafeDecimal | None = None
    herfindahl_index_delta_points: SafeDecimal | None = None

    broker_largest_position_weight_percent: SafeDecimal | None = None
    portfolio_largest_position_weight_percent: SafeDecimal | None = None
    largest_position_weight_delta_percent: SafeDecimal | None = None

    broker_market_value: Currency | None = None
    portfolio_market_value: Currency | None = None
    broker_share_of_portfolio_market_value_percent: SafeDecimal | None = None

    _METRIC_FIELDS = (
        "broker_position_count",
        "portfolio_position_count",
        "broker_herfindahl_index_points",
        "portfolio_herfindahl_index_points",
        "herfindahl_index_delta_points",
        "broker_largest_position_weight_percent",
        "portfolio_largest_position_weight_percent",
        "largest_position_weight_delta_percent",
        "broker_market_value",
        "portfolio_market_value",
        "broker_share_of_portfolio_market_value_percent",
    )
    _REQUIRED_ON_OK = (
        "broker_position_count",
        "portfolio_position_count",
    )

    @model_validator(mode="after")
    def _validate_status_invariants(self) -> BrokerConcentrationComparisonPayload:
        if self.status is ConcentrationComparisonStatus.OK:
            if self.reason_code is not None or self.message is not None:
                raise ValueError("ok concentration comparison must not carry reason_code/message")
            missing = [name for name in self._REQUIRED_ON_OK if getattr(self, name) is None]
            if missing:
                raise ValueError(f"ok concentration comparison requires fields: {missing}")
        else:
            if not self.reason_code or not self.message:
                raise ValueError("unavailable concentration comparison requires reason_code and message")
            populated = [name for name in self._METRIC_FIELDS if getattr(self, name) is not None]
            if populated:
                raise ValueError(f"unavailable concentration comparison must not carry metrics: {populated}")
        return self


def _whole_portfolio_scope(scope: BuildScope) -> BuildScope:
    """The user's portfolio the broker is compared with: the brokers the user owns (78 L10b, D13 (c1)).

    Until version 2 it was an empty scope, which the services read as every broker the user can access, the ones only
    shared with the user included. `owned_broker_ids` are resolved once by `prepare_request`.
    """
    return BuildScope(
        request_id=scope.request_id,
        user_id=scope.user_id,
        domain=Domain.PORTFOLIO,
        detail_level=scope.detail_level,
        period_start=scope.period_start,
        period_end=scope.period_end,
        target_currency=scope.target_currency,
        broker_scope=scope.owned_broker_ids,
        broker_scope_source=BrokerScopeSource.OWNED,
        owned_broker_ids=scope.owned_broker_ids,
    )


def _unavailable_comparison(scope: BuildScope, *, reason_code: str, message: str) -> BrokerConcentrationComparisonPayload:
    return BrokerConcentrationComparisonPayload(
        status=ConcentrationComparisonStatus.UNAVAILABLE,
        reason_code=reason_code,
        message=message,
        broker_id=scope.broker_id,
        target_currency=scope.target_currency,
    )


def _delta(broker_value: Decimal | None, portfolio_value: Decimal | None) -> Decimal | None:
    if broker_value is None or portfolio_value is None:
        return None
    return broker_value - portfolio_value


async def _build_broker_concentration_comparison(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> BrokerConcentrationComparisonPayload:
    scope = _require_broker_scope(context)
    broker_report = await load_portfolio_report(context, scope, BROKER_REPORT_RESOURCE)
    broker_summary = broker_report.summary
    if broker_summary is None:
        return _unavailable_comparison(scope, reason_code=REASON_BROKER_EMPTY, message="The broker report carries no summary for the selected period, so there is nothing to compare against the whole portfolio.")
    if not broker_summary.holdings:
        return _unavailable_comparison(scope, reason_code=REASON_BROKER_NO_POSITIONS, message="This broker has no valued positions in the selected period, so there is nothing to compare against the whole portfolio.")

    if scope.broker_id not in scope.owned_broker_ids:
        return _unavailable_comparison(scope, reason_code=REASON_BROKER_NOT_OWNED, message="The user does not own this broker, so it is no part of the user's portfolio and there is nothing to compare it with.")
    portfolio_scope = _whole_portfolio_scope(scope)
    try:
        # R11: the broker is whole, so the portfolio it is compared with counts every broker whole too (one basis for the share).
        portfolio_report = await load_portfolio_report(context, portfolio_scope, _BROKER_WHOLE_PORTFOLIO_REPORT_RESOURCE, apply_ownership_share=False)
    except ResourceLoadError:
        return _unavailable_comparison(scope, reason_code=REASON_PORTFOLIO_LOAD_FAILED, message="The whole-portfolio report could not be loaded for the selected period, so the concentration comparison is unavailable.")
    portfolio_summary = portfolio_report.summary
    if portfolio_summary is None:
        return _unavailable_comparison(scope, reason_code=REASON_PORTFOLIO_EMPTY, message="The whole-portfolio report carries no summary for the selected period, so the concentration comparison is unavailable.")
    if not portfolio_summary.holdings:
        return _unavailable_comparison(scope, reason_code=REASON_PORTFOLIO_NO_POSITIONS, message="The whole portfolio has no valued positions in the selected period, so the concentration comparison is unavailable.")

    broker_largest, broker_hhi, broker_count = concentration_metrics(broker_summary)
    portfolio_largest, portfolio_hhi, portfolio_count = concentration_metrics(portfolio_summary)
    currency_code = scope.target_currency
    broker_market_value = broker_summary.market_value
    portfolio_market_value = portfolio_summary.market_value
    broker_share: Decimal | None = None
    if broker_market_value is not None and portfolio_market_value is not None:
        broker_share = percent_of(broker_market_value.amount, portfolio_market_value.amount)

    return BrokerConcentrationComparisonPayload(
        status=ConcentrationComparisonStatus.OK,
        broker_id=scope.broker_id,
        target_currency=currency_code,
        broker_position_count=broker_count,
        portfolio_position_count=portfolio_count,
        broker_herfindahl_index_points=broker_hhi,
        portfolio_herfindahl_index_points=portfolio_hhi,
        herfindahl_index_delta_points=_delta(broker_hhi, portfolio_hhi),
        broker_largest_position_weight_percent=broker_largest,
        portfolio_largest_position_weight_percent=portfolio_largest,
        largest_position_weight_delta_percent=_delta(broker_largest, portfolio_largest),
        broker_market_value=broker_market_value,
        portfolio_market_value=portfolio_market_value,
        broker_share_of_portfolio_market_value_percent=broker_share,
    )


# =============================================================================
# Component specs (real builders ready for the coordinator integration gate)
# =============================================================================


BROKER_CONCENTRATION_CONTEXT_COMPONENT = ComponentSpec(
    component_id="broker.concentration_context",
    version=3,  # v2 (MF-C2, T-U9): null slice percents; currency shares through slice_percents; v3 (R7, EX-B3): the Liquidity slice is said; v3 too (SH-6): owned-only currency slices, short positions
    domains=frozenset({Domain.BROKER}),
    output_model=BrokerConcentrationContextPayload,
    builder=_build_broker_concentration_context,
    dependencies=("broker.allocation_concentration",),
    period_behavior=PeriodBehavior.AS_OF,
)

BROKER_CONCENTRATION_COMPARISON_COMPONENT = ComponentSpec(
    component_id="broker.concentration_comparison",
    version=3,  # v2 (T-U9): the share through percent_of; distinct reason_code for a summary without positions. v3 (78 L10b): the portfolio is the owned brokers, whole; a broker the user does not own has no comparison
    domains=frozenset({Domain.BROKER}),
    output_model=BrokerConcentrationComparisonPayload,
    builder=_build_broker_concentration_comparison,
    period_behavior=PeriodBehavior.AS_OF,
)

BROKER_CONCENTRATION_COMPONENTS: tuple[ComponentSpec, ...] = (
    BROKER_CONCENTRATION_CONTEXT_COMPONENT,
    BROKER_CONCENTRATION_COMPARISON_COMPONENT,
)


__all__ = [
    "BROKER_CONCENTRATION_COMPARISON_COMPONENT",
    "BROKER_CONCENTRATION_COMPONENTS",
    "BROKER_CONCENTRATION_CONTEXT_COMPONENT",
    "REASON_BROKER_EMPTY",
    "REASON_BROKER_NO_POSITIONS",
    "REASON_PORTFOLIO_EMPTY",
    "REASON_PORTFOLIO_LOAD_FAILED",
    "REASON_PORTFOLIO_NO_POSITIONS",
    "BrokerConcentrationComparisonPayload",
    "BrokerConcentrationContextPayload",
    "ConcentrationComparisonStatus",
    "ConcentrationCoverage",
    "CurrencyAllocationSlice",
    "build_currency_allocation",
    "concentration_metrics",
]
